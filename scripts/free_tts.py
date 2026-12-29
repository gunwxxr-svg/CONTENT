"""Free drop-in TTS alternative to ElevenLabs (uses edge-tts).

Generates audio/vo.mp3 from lines.json without any paid API key.
Install once: pip install edge-tts

Usage:
  python3 scripts/free_tts.py --lines lines.json --out audio/vo.mp3
  python3 scripts/free_tts.py --lines lines.json --out audio/vo.mp3 --voice en-US-ChristopherNeural --rate +8%
"""
import argparse
import asyncio
import json
import os
import sys


async def generate(text: str, out_path: str, voice: str, rate: str) -> None:
    try:
        import edge_tts
    except ImportError as exc:
        raise SystemExit("edge-tts not installed. Run: pip install edge-tts") from exc

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await communicate.save(out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate free Zack D style narration from lines.json")
    parser.add_argument("--lines", default="lines.json", help="Path to lines.json (list of strings)")
    parser.add_argument("--out", default="audio/vo.mp3", help="Output MP3 path")
    parser.add_argument("--voice", default="en-US-ChristopherNeural", help="edge-tts voice name")
    parser.add_argument("--rate", default="+6%", help="Speech rate adjustment (e.g. +6%%, +0%%)")
    args = parser.parse_args()

    with open(args.lines, "r", encoding="utf-8") as f:
        lines = json.load(f)

    if not isinstance(lines, list) or not lines:
        print("lines.json must be a non-empty JSON list of narration strings.", file=sys.stderr)
        sys.exit(1)

    text = " ".join(str(x).strip() for x in lines if str(x).strip())
    print(f"Generating narration ({len(text.split())} words) with voice={args.voice} rate={args.rate}...")
    asyncio.run(generate(text, args.out, args.voice, args.rate))
    print(f"Saved: {args.out}")


if __name__ == "__main__":
    main()
