"""Extract the exact `1:23` voice from ch01_v2, clone it into a private Fish Audio voice_id,
synthesize the ENTIRE v3 Hindi script in ONE continuous `s3-pro-free` call (100% SAME VOICE!),
and run `faster-whisper` word-level forced alignment -> `words_v3.json`!

STRICT POLICY:
  - Fish Audio FREE models ONLY: `s3-pro-free` (default) -> `s2.1-pro-free` (backup) -> `edge-tts:hi-IN-MadhurNeural`
  - NEVER uses paid Fish models!
"""
import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
import uuid

FISH_MODEL_URL = "https://api.fish.audio/model"
FISH_TTS_URL = "https://api.fish.audio/v1/tts"
ALLOWED_FREE_MODELS = ("s3-pro-free", "s2.1-pro-free")


def extract_voice_sample(src_mp4: str, out_mp3: str, start_sec: float = 74.0, dur_sec: float = 19.0) -> None:
    """Slice 1:14–1:33 around 1:23, lightly band-limiting & denoising background drone for crisp cloning."""
    os.makedirs(os.path.dirname(os.path.abspath(out_mp3)), exist_ok=True)
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{start_sec:.2f}", "-t", f"{dur_sec:.2f}",
        "-i", src_mp4,
        "-vn", "-ac", "1", "-ar", "44100",
        "-af", "highpass=f=90,lowpass=f=9500,afftdn=nf=-22,loudnorm=I=-16:TP=-1.5:LRA=9",
        "-c:a", "libmp3lame", "-b:a", "192k",
        out_mp3,
    ])
    print(f"[SAMPLE OK] {out_mp3} ({os.path.getsize(out_mp3)//1024} KB, {start_sec:.0f}s..{start_sec+dur_sec:.0f}s)", flush=True)


def multipart_create_voice(sample_mp3: str, api_key: str, title: str = "RelateFiles_Hindi_1m23") -> str:
    """Upload sample MP3 to POST https://api.fish.audio/model and return private reusable _id."""
    boundary = "----RFBoundary" + uuid.uuid4().hex
    parts = []

    def add_field(name: str, val: str):
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{val}\r\n".encode("utf-8")
        )

    add_field("type", "tts")
    add_field("title", title)
    add_field("visibility", "private")
    add_field("train_mode", "fast")
    add_field("description", "Locked RelateFiles Hindi documentary narrator cloned from ch01_v2 1:23")

    with open(sample_mp3, "rb") as f:
        audio_bytes = f.read()
    parts.append(
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="voices"; filename="sample_1m23.mp3"\r\n'
        f"Content-Type: audio/mpeg\r\n\r\n".encode("utf-8")
        + audio_bytes
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)

    req = urllib.request.Request(
        FISH_MODEL_URL,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "User-Agent": "relatefiles-v3/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    data = json.loads(raw)
    vid = data.get("_id") or data.get("id") or ""
    if not vid:
        raise RuntimeError(f"Fish /model returned no _id: {raw[:300]}")
    print(f"[VOICE CLONED] Private 1:23 voice_id = {vid}", flush=True)
    return vid


def fish_tts_single_take(text: str, out_mp3: str, api_key: str, model: str, voice_id: str) -> None:
    if model not in ALLOWED_FREE_MODELS:
        raise ValueError(f"Refusing non-free model: {model}")
    payload = {"text": text, "format": "mp3"}
    if voice_id:
        payload["reference_id"] = voice_id
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        FISH_TTS_URL,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "model": model,
            "User-Agent": "relatefiles-v3/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        audio = resp.read()
    if len(audio) < 8192:
        raise RuntimeError(f"Tiny audio response: {len(audio)} B")
    with open(out_mp3, "wb") as f:
        f.write(audio)
    print(f"[SINGLE-TAKE VO OK] model={model} locked_voice={bool(voice_id)} bytes={len(audio):,}", flush=True)


def run_whisper_words(vo_mp3: str, out_json: str) -> dict:
    """Extract exact millisecond Hindi word timestamps via faster-whisper (CPU int8)."""
    from faster_whisper import WhisperModel
    print("[WHISPER] Loading faster-whisper 'small' (cpu int8)...", flush=True)
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, info = model.transcribe(vo_mp3, language="hi", word_timestamps=True, vad_filter=True)
    words = []
    segs_out = []
    for seg in segments:
        segs_out.append({"start": round(seg.start, 3), "end": round(seg.end, 3), "text": seg.text.strip()})
        for w in (seg.words or []):
            words.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})
    payload = {"language": info.language, "duration": round(info.duration, 3), "segments": segs_out, "words": words}
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print(f"[WHISPER OK] {len(words)} words across {len(segs_out)} segments ({info.duration:.2f}s) -> {out_json}", flush=True)
    return payload


def ffprobe_dur(path: str) -> float:
    return float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path
    ], text=True).strip())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--src-mp4", default="", help="Source ch01_v2 MP4 to clone exact 1:23 voice from")
    p.add_argument("--text-file", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--voice-id", default="", help="Optional existing Fish voice_id")
    p.add_argument("--sample-start", type=float, default=74.0)
    p.add_argument("--sample-dur", type=float, default=19.0)
    args = p.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    text = open(args.text_file, "r", encoding="utf-8").read().strip()
    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
    voice_id = args.voice_id.strip()
    cloned_status = "provided" if voice_id else "none"

    sample_mp3 = os.path.join(args.out_dir, "voice_sample_1m23.mp3")
    if not voice_id and args.src_mp4 and os.path.isfile(args.src_mp4):
        try:
            extract_voice_sample(args.src_mp4, sample_mp3, args.sample_start, args.sample_dur)
            if api_key:
                voice_id = multipart_create_voice(sample_mp3, api_key)
                cloned_status = "cloned_1m23"
        except Exception as e:
            print(f"[CLONE WARN] Could not clone 1:23 voice via /model ({e}) — continuing with SINGLE-TAKE uniform voice!", flush=True)
            cloned_status = f"clone_failed:{str(e)[:120]}"

    vo_mp3 = os.path.join(args.out_dir, "vo_v3_single_take.mp3")
    used_engine = None
    if api_key:
        for model in ALLOWED_FREE_MODELS:
            try:
                fish_tts_single_take(text, vo_mp3, api_key, model, voice_id)
                used_engine = f"fish:{model}"
                break
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", errors="replace")[:260]
                print(f"[TTS WARN] {model} HTTP {e.code}: {body}", flush=True)
                # If custom voice_id rejected on free model, retry ONCE cleanly without it (still single-take!)
                if voice_id and e.code in (400, 403, 404, 422):
                    try:
                        fish_tts_single_take(text, vo_mp3, api_key, model, "")
                        used_engine = f"fish:{model}"
                        cloned_status += "|fallback_default_single_take"
                        break
                    except Exception as e2:
                        print(f"[TTS WARN] retry no-id failed: {e2}", flush=True)
            except Exception as e:
                print(f"[TTS WARN] {model} err: {e}", flush=True)

    if not used_engine:
        print("[TTS] Falling back cleanly to edge-tts hi-IN-MadhurNeural...", flush=True)
        subprocess.check_call([sys.executable, "-m", "edge_tts", "--voice", "hi-IN-MadhurNeural", "--rate", "+4%", "--file", args.text_file, "--write-media", vo_mp3])
        used_engine = "edge-tts:hi-IN-MadhurNeural"

    dur = ffprobe_dur(vo_mp3)
    words_json = os.path.join(args.out_dir, "words_v3.json")
    try:
        wdata = run_whisper_words(vo_mp3, words_json)
        wcount = len(wdata["words"])
    except Exception as e:
        print(f"[WHISPER WARN] word alignment skipped ({e})", flush=True)
        wcount = 0

    meta = {
        "engine": used_engine,
        "voice_id": voice_id or "(default single-take)",
        "clone_status": cloned_status,
        "duration_sec": round(dur, 2),
        "words_script": len(text.split()),
        "words_aligned": wcount,
        "single_take": True,
    }
    with open(os.path.join(args.out_dir, "vo_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print(f"[VO V3 META] {json.dumps(meta)}", flush=True)


if __name__ == "__main__":
    main()
