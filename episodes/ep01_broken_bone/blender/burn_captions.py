"""Generate crisp Zack D Films style ASS subtitles (lower-third captions + upper stage badge).

Usage:
  python3 episodes/ep01_broken_bone/blender/burn_captions.py \
    --timing out/ep01/audio/timing.json --out out/ep01/captions.ass --w 1080 --h 1920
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
    end_cap = segs[-1]["end"] - 0.05

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {args.w}
PlayResY: {args.h}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,64,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3.2,2.5,2,60,60,360,1
Style: Badge,DejaVu Sans,30,&H00FFF4D6,&H00FFFFFF,&H00122030,&H99081422,-1,0,0,0,100,100,3,0,3,10,0,8,40,40,145,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    # Lower-third Zack D captions (last 0.5s kept caption-free)
    for start, text, end in caps:
        if start >= end_cap:
            continue
        clean = str(text).replace("{", "").replace("}", "")
        events.append(f"Dialogue: 1,{fmt_ts(start)},{fmt_ts(min(end, end_cap))},Cap,,0,0,0,,{clean}")

    # Subtle upper-third stage pill badges
    badges = [
        (segs[1]["start"], segs[2]["start"], "DAY 1  ·  STABILIZED"),
        (segs[2]["start"], segs[3]["start"], "WEEK 1  ·  BLOOD CLOT"),
        (segs[3]["start"], segs[4]["start"], "WEEK 2–3  ·  CARTILAGE"),
        (segs[4]["start"], segs[5]["start"], "WEEK 4–5  ·  MINERALIZING"),
        (segs[5]["start"], t["duration"] - 0.5, "WEEK 6+  ·  HEALED"),
    ]
    for s, e, label in badges:
        if e > s:
            events.append(f"Dialogue: 2,{fmt_ts(s)},{fmt_ts(e)},Badge,,0,0,0,,{label}")

    with open(args.out, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(events) + "\n")
    print(f"Wrote {len(events)} ASS events -> {args.out}")


if __name__ == "__main__":
    main()
