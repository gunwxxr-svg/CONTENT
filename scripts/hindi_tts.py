"""Chunked SINGLE-VOICE FREE-ONLY Hindi TTS generator for RelateFiles long documentaries.

STRICT POLICY:
  - Fish Audio FREE models ONLY: `s3-pro-free` (default) -> `s2.1-pro-free` (backup)
  - Final free fallback: `edge-tts` with `hi-IN-MadhurNeural` (deep Hindi male documentary voice)
  - NEVER calls any paid Fish Audio model!
  - NEVER passes an English voice ID (e.g. Zack D) unless `--voice-id` is explicitly supplied!
  - NEVER mixes two different voices inside the same chapter: if a provider fails mid-chapter,
    it cleanly retries the WHOLE chapter on the next FREE provider so voice tone stays 100% uniform.

Usage:
  python3 scripts/hindi_tts.py --text-file ch01.txt --out out/vo_ch01.mp3
"""
import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

FISH_TTS_URL = "https://api.fish.audio/v1/tts"
ALLOWED_FREE_MODELS = ("s3-pro-free", "s2.1-pro-free")
DEFAULT_EDGE_VOICE = "hi-IN-MadhurNeural"


def split_chunks(text: str, max_words: int = 125) -> list[str]:
    """Split Hindi/Hinglish script at natural sentence boundaries without dropping a single word."""
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return []
    # Split after Hindi danda, ?, !, or period followed by whitespace (avoid breaking initials/numbers)
    parts = re.split(r"(?<=[।?!])\s+|(?<=[.])\s+(?=[A-Z\u0900-\u097F])", clean)
    chunks: list[str] = []
    cur: list[str] = []
    cur_words = 0
    for p in parts:
        p = p.strip()
        if not p:
            continue
        pw = len(p.split())
        if cur and cur_words + pw > max_words:
            chunks.append(" ".join(cur))
            cur = [p]
            cur_words = pw
        else:
            cur.append(p)
            cur_words += pw
    if cur:
        chunks.append(" ".join(cur))
    # Safety guard: if any single chunk is still huge (no punctuation), hard-split by words
    final: list[str] = []
    for ch in chunks:
        ws = ch.split()
        if len(ws) <= max_words + 40:
            final.append(ch)
        else:
            for i in range(0, len(ws), max_words):
                final.append(" ".join(ws[i:i + max_words]))
    return final


def ffprobe_duration(path: str) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path
    ], text=True).strip()
    return float(out)


def fish_synth_chunk(text: str, out_path: str, api_key: str, model: str, voice_id: str, retries: int = 3) -> None:
    if model not in ALLOWED_FREE_MODELS:
        raise ValueError(f"Refusing non-free model '{model}'. Allowed FREE only: {ALLOWED_FREE_MODELS}")
    payload = {"text": text, "format": "mp3"}
    if voice_id:
        payload["reference_id"] = voice_id
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    last_err = None
    for attempt in range(1, retries + 1):
        req = urllib.request.Request(
            FISH_TTS_URL,
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "model": model,
                "User-Agent": "relatefiles-hindi-doc/1.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=150) as resp:
                data = resp.read()
            if not data or len(data) < 2048:
                raise RuntimeError(f"Fish ({model}) returned tiny/empty audio ({len(data)} bytes)")
            with open(out_path, "wb") as f:
                f.write(data)
            return
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", errors="replace")[:320]
            last_err = RuntimeError(f"HTTP {e.code}: {msg}")
            print(f"  [FISH {model}] chunk attempt {attempt}/{retries} failed: {last_err}", flush=True)
            # Don't waste retries on auth/quota/bad-request codes that won't change
            if e.code in (400, 401, 402, 403, 404):
                raise last_err
            time.sleep(2.5 * attempt)
        except Exception as e:
            last_err = e
            print(f"  [FISH {model}] chunk attempt {attempt}/{retries} error: {e}", flush=True)
            time.sleep(2.5 * attempt)
    raise last_err if last_err else RuntimeError(f"Fish ({model}) chunk failed")


def concat_with_breath(chunk_files: list[str], out_mp3: str, gap_sec: float = 0.22) -> None:
    """Normalize every chunk to uniform 44.1kHz stereo MP3 with subtle natural breath gap."""
    with tempfile.TemporaryDirectory() as td:
        silence = os.path.join(td, "gap.wav")
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
            "-t", f"{gap_sec:.3f}", silence,
        ])
        norm_files = []
        for idx, cf in enumerate(chunk_files):
            nf = os.path.join(td, f"c_{idx:03d}.wav")
            subprocess.check_call([
                "ffmpeg", "-y", "-v", "error", "-i", cf,
                "-ac", "1", "-ar", "44100", "-sample_fmt", "s16", nf,
            ])
            norm_files.append(nf)
        list_p = os.path.join(td, "concat.txt")
        with open(list_p, "w", encoding="utf-8") as f:
            for i, nf in enumerate(norm_files):
                f.write(f"file '{nf}'\n")
                if i < len(norm_files) - 1 and gap_sec > 0:
                    f.write(f"file '{silence}'\n")
        os.makedirs(os.path.dirname(os.path.abspath(out_mp3)), exist_ok=True)
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", list_p,
            "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "44100", "-ac", "1",
            out_mp3,
        ])


async def edge_synth_full(text: str, out_mp3: str, voice: str, rate: str) -> None:
    import edge_tts
    chunks = split_chunks(text, max_words=240)
    with tempfile.TemporaryDirectory() as td:
        c_paths = []
        for i, ch in enumerate(chunks, 1):
            cp = os.path.join(td, f"e_{i:03d}.mp3")
            for attempt in range(1, 4):
                try:
                    comm = edge_tts.Communicate(text=ch, voice=voice, rate=rate)
                    await comm.save(cp)
                    if os.path.getsize(cp) < 1024:
                        raise RuntimeError("tiny edge-tts chunk")
                    break
                except Exception as exc:
                    print(f"  [EDGE {voice}] chunk {i}/{len(chunks)} attempt {attempt} failed: {exc}", flush=True)
                    if attempt == 3:
                        raise
                    await asyncio.sleep(2.0 * attempt)
            c_paths.append(cp)
            print(f"  [EDGE {voice}] chunk {i}/{len(chunks)} ok ({os.path.getsize(cp):,} B)", flush=True)
        concat_with_breath(c_paths, out_mp3, gap_sec=0.18)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--text-file", required=True, help="UTF-8 Hindi script text file")
    p.add_argument("--out", required=True, help="Output MP3 path")
    p.add_argument("--meta-out", default="", help="Optional JSON report path")
    p.add_argument("--voice-id", default="", help="Optional Hindi Fish Audio reference_id (EMPTY by default for auto-Hindi!)")
    p.add_argument("--edge-voice", default=DEFAULT_EDGE_VOICE)
    p.add_argument("--edge-rate", default="+5%")
    p.add_argument("--force-edge", action="store_true", help="Skip Fish Audio and use free edge-tts directly")
    p.add_argument("--max-words", type=int, default=120)
    args = p.parse_args()

    text = open(args.text_file, "r", encoding="utf-8").read().strip()
    if not text:
        raise SystemExit("Empty Hindi narration text!")
    chunks = split_chunks(text, max_words=args.max_words)
    total_words = len(text.split())
    print(f"[HINDI TTS] {total_words} words -> {len(chunks)} natural sentence chunks", flush=True)

    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
    used_engine = None
    last_err = None

    if api_key and not args.force_edge:
        for model in ALLOWED_FREE_MODELS:
            print(f"[HINDI TTS] Trying Fish Audio FREE model '{model}' (custom_hindi_voice={bool(args.voice_id)})...", flush=True)
            try:
                with tempfile.TemporaryDirectory() as td:
                    c_files = []
                    for i, ch in enumerate(chunks, 1):
                        cp = os.path.join(td, f"f_{i:03d}.mp3")
                        fish_synth_chunk(ch, cp, api_key, model, args.voice_id.strip(), retries=3)
                        print(f"  [FISH {model}] chunk {i}/{len(chunks)} ok ({os.path.getsize(cp):,} B)", flush=True)
                        c_files.append(cp)
                        if i < len(chunks):
                            time.sleep(0.35)
                    concat_with_breath(c_files, args.out, gap_sec=0.22)
                used_engine = f"fish:{model}"
                break
            except Exception as e:
                print(f"[HINDI TTS WARN] '{model}' failed for chapter: {e}", file=sys.stderr, flush=True)
                last_err = e
    elif not api_key:
        print("[HINDI TTS] FISH_AUDIO_API_KEY not set — using free edge-tts Hindi voice.", flush=True)

    if not used_engine:
        print(f"[HINDI TTS] Falling back cleanly to free edge-tts ({args.edge_voice}, rate={args.edge_rate})...", flush=True)
        try:
            asyncio.run(edge_synth_full(text, args.out, args.edge_voice, args.edge_rate))
            used_engine = f"edge-tts:{args.edge_voice}"
        except Exception as e:
            raise SystemExit(f"All free Hindi TTS engines failed! last_fish={last_err}, edge={e}")

    dur = ffprobe_duration(args.out)
    report = {
        "engine": used_engine,
        "words": total_words,
        "chunks": len(chunks),
        "duration_sec": round(dur, 2),
        "bytes": os.path.getsize(args.out),
        "out": args.out,
    }
    print(f"[HINDI TTS DONE] {json.dumps(report, ensure_ascii=False)}", flush=True)
    if args.meta_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.meta_out)), exist_ok=True)
        with open(args.meta_out, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
