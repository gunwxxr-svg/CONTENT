"""Generate crisp Zack D Films style ASS subtitles — PURE lower-third captions ONLY (NO top badge!).

Uses clean bold white DejaVu Sans Romanized Hinglish captions guaranteed to render on any Linux runner
with zero missing-glyph boxes.
"""
import argparse
import json


def fmt_ts(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--timing", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--w", type=int, default=1080)
    p.add_argument("--h", type=int, default=1920)
    args = p.parse_args()

    t = json.load(open(args.timing, "r", encoding="utf-8"))
    segs = t["segments"]
    caps = t["captions"]
    end_cap = segs[-1]["end"] - 0.15

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {args.w}
PlayResY: {args.h}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,64,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3.8,2.8,2,60,60,370,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for start, text, end in caps:
        if start >= end_cap:
            continue
        clean = str(text).replace("{", "").replace("}", "")
        events.append(f"Dialogue: 1,{fmt_ts(start)},{fmt_ts(min(end, end_cap))},Cap,,0,0,0,,{clean}")

    with open(args.out, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(events) + "\n")
    print(f"Wrote {len(events)} clean Hinglish lower-third captions (NO top badge) -> {args.out}")


if __name__ == "__main__":
    main()
