"""Single-Take FREE Hindi TTS (`s3-pro-free`) + BUG-FREE `faster-whisper` Word Alignment!

FIXES v3 BUG: Decodes audio via ffmpeg -> 16kHz mono PCM s16le -> float32 numpy array
before passing straight into `faster-whisper` (100% immune to pyav `metadata_errors` crash!).
"""
import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
import numpy as np

FISH_TTS_URL = "https://api.fish.audio/v1/tts"
ALLOWED_FREE_MODELS = ("s3-pro-free", "s2.1-pro-free")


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
            "User-Agent": "relatefiles-v4/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        audio = resp.read()
    if len(audio) < 8192:
        raise RuntimeError(f"Tiny audio response: {len(audio)} B")
    with open(out_mp3, "wb") as f:
        f.write(audio)
    print(f"[SINGLE-TAKE VO OK] model={model} custom_voice={bool(voice_id)} bytes={len(audio):,}", flush=True)


def decode_16k_float32(audio_path: str) -> np.ndarray:
    """Bypass pyav completely by decoding via ffmpeg -> raw 16kHz mono s16le PCM -> numpy float32."""
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", audio_path,
        "-f", "s16le", "-ac", "1", "-ar", "16000", "-"
    ])
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def ffprobe_dur(path: str) -> float:
    return float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path
    ], text=True).strip())


def run_whisper_np(vo_mp3: str, out_json: str) -> dict:
    from faster_whisper import WhisperModel
    audio_np = decode_16k_float32(vo_mp3)
    print(f"[WHISPER] Decoded {len(audio_np)/16000:.2f}s PCM -> loading faster-whisper 'small' (cpu int8)...", flush=True)
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, info = model.transcribe(audio_np, language="hi", word_timestamps=True, vad_filter=True)
    words, segs = [], []
    for seg in segments:
        segs.append({"start": round(seg.start, 3), "end": round(seg.end, 3), "text": seg.text.strip()})
        for w in (seg.words or []):
            words.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})
    data = {"language": info.language, "duration": round(len(audio_np) / 16000.0, 3), "segments": segs, "words": words}
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"[WHISPER OK] {len(words)} words across {len(segs)} segments!", flush=True)
    return data


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--text-file", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--voice-id", default="")
    args = p.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    text = open(args.text_file, "r", encoding="utf-8").read().strip()
    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
    vo_mp3 = os.path.join(args.out_dir, "vo_v4_single_take.mp3")
    used = None
    if api_key:
        for model in ALLOWED_FREE_MODELS:
            try:
                fish_tts_single_take(text, vo_mp3, api_key, model, args.voice_id.strip())
                used = f"fish:{model}"
                break
            except urllib.error.HTTPError as e:
                print(f"[TTS WARN] {model} HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:200]}", flush=True)
            except Exception as e:
                print(f"[TTS WARN] {model}: {e}", flush=True)
    if not used:
        subprocess.check_call([sys.executable, "-m", "edge_tts", "--voice", "hi-IN-MadhurNeural", "--rate", "+4%", "--file", args.text_file, "--write-media", vo_mp3])
        used = "edge-tts:hi-IN-MadhurNeural"

    dur = ffprobe_dur(vo_mp3)
    w_json = os.path.join(args.out_dir, "words_v4.json")
    wdata = run_whisper_np(vo_mp3, w_json)
    meta = {
        "engine": used,
        "voice_id": args.voice_id.strip() or "(default single-take)",
        "duration_sec": round(dur, 2),
        "words_script": len(text.split()),
        "words_aligned": len(wdata["words"]),
        "segments": len(wdata["segments"]),
        "single_take": True,
    }
    with open(os.path.join(args.out_dir, "vo_v4_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print(f"[VO V4 META] {json.dumps(meta)}", flush=True)


if __name__ == "__main__":
    main()
