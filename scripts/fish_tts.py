"""Fish Audio TTS generator for X D Films (with optional free edge-tts fallback).

Reads narration lines from lines.json and generates audio/vo.mp3 using Fish Audio API.
API docs: POST https://api.fish.audio/v1/tts

Environment variables (set as GitHub Actions Repository Secrets):
  FISH_AUDIO_API_KEY   Required for Fish Audio (never commit to git!)
  FISH_VOICE_ID        Optional reference_id for your chosen/licensed narrator voice
  FISH_MODEL           Optional model header (default: s3-pro; e.g. s2.1-pro-free)

Usage:
  python3 scripts/fish_tts.py --lines lines.json --out audio/vo.mp3
  python3 scripts/fish_tts.py --lines lines.json --out audio/vo.mp3 --model s2.1-pro-free --fallback-free
"""
import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request


FISH_TTS_URL = "https://api.fish.audio/v1/tts"


def synthesize_fish(text: str, out_path: str, api_key: str, model: str, voice_id: str, audio_format: str) -> None:
    payload = {
        "text": text,
        "format": audio_format,
    }
    if voice_id:
        payload["reference_id"] = voice_id

    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        FISH_TTS_URL,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "model": model,
            "User-Agent": "x-d-films-pipeline/1.0",
        },
    )

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = resp.read()
    if not data:
        raise RuntimeError("Fish Audio returned empty audio response")
    with open(out_path, "wb") as f:
        f.write(data)


def fallback_edge_tts(lines_path: str, out_path: str) -> None:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    free_tts = os.path.join(script_dir, "free_tts.py")
    print("Falling back to free edge-tts (scripts/free_tts.py)...", flush=True)
    subprocess.check_call([sys.executable, free_tts, "--lines", lines_path, "--out", out_path])


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate narration via Fish Audio API (s3-pro / free models)")
    parser.add_argument("--lines", default="lines.json", help="Path to lines.json (list of strings)")
    parser.add_argument("--out", default="audio/vo.mp3", help="Output audio path")
    parser.add_argument("--model", default=os.environ.get("FISH_MODEL", "s3-pro"), help="Fish Audio model header")
    parser.add_argument("--voice-id", default=os.environ.get("FISH_VOICE_ID", ""), help="Fish Audio reference_id")
    parser.add_argument("--format", default="mp3", choices=("mp3", "wav", "pcm", "opus"), help="Output format")
    parser.add_argument("--fallback-free", action="store_true", help="Fallback to edge-tts if Fish Audio fails/unset")
    args = parser.parse_args()

    with open(args.lines, "r", encoding="utf-8") as f:
        lines = json.load(f)
    if not isinstance(lines, list) or not lines:
        raise SystemExit("lines.json must be a non-empty JSON list of narration strings.")

    text = " ".join(str(x).strip() for x in lines if str(x).strip())
    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()

    if not api_key:
        if args.fallback_free:
            fallback_edge_tts(args.lines, args.out)
            return
        raise SystemExit("FISH_AUDIO_API_KEY is not set. Add it as a GitHub Actions Secret (or pass --fallback-free).")

    print(f"Generating Fish Audio VO ({len(text.split())} words, model={args.model}, custom_voice={bool(args.voice_id)})...", flush=True)
    try:
        synthesize_fish(text, args.out, api_key, args.model, args.voice_id.strip(), args.format)
        print(f"Saved: {args.out} ({os.path.getsize(args.out):,} bytes)", flush=True)
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")[:400]
        print(f"Fish Audio HTTP {e.code}: {err_body}", file=sys.stderr, flush=True)
        # Auto-try free model if s3-pro fails due to quota/plan and user didn't already pick free
        if args.model != "s2.1-pro-free":
            print("Retrying with Fish Audio model=s2.1-pro-free...", flush=True)
            try:
                synthesize_fish(text, args.out, api_key, "s2.1-pro-free", args.voice_id.strip(), args.format)
                print(f"Saved (s2.1-pro-free): {args.out} ({os.path.getsize(args.out):,} bytes)", flush=True)
                return
            except Exception as e2:
                print(f"s2.1-pro-free retry failed: {e2}", file=sys.stderr, flush=True)
        if args.fallback_free:
            fallback_edge_tts(args.lines, args.out)
            return
        raise
    except Exception as e:
        print(f"Fish Audio error: {e}", file=sys.stderr, flush=True)
        if args.fallback_free:
            fallback_edge_tts(args.lines, args.out)
            return
        raise


if __name__ == "__main__":
    main()
