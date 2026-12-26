"""Extract REAL documentary evidence photos & contact sheets straight from a source video.

Supports two modes:
  1. Auto scene-change mode: detects sharp visual transitions (articles, portraits, machines,
     charts, real footage) and exports crisp full-res JPG stills + index.json + contact sheets.
  2. Explicit timestamp mode: extract exact moments (`--timestamps 12.5,45.0,118.2`).

Usage:
  python3 scripts/extract_evidence_frames.py --video source.mp4 --out assets/evidence_photos --max-frames 36
  python3 scripts/extract_evidence_frames.py --video source.mp4 --out assets/evidence_photos --timestamps 10,30,190
"""
import argparse
import json
import math
import os
import re
import subprocess


def ffprobe_duration(path: str) -> float:
    return float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path,
    ], text=True).strip())


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--video", required=True)
    p.add_argument("--out", default="assets/evidence_photos")
    p.add_argument("--max-frames", type=int, default=36)
    p.add_argument("--scene-thresh", type=float, default=0.32)
    p.add_argument("--timestamps", default="", help="Optional comma-separated seconds")
    args = p.parse_args()

    photos_dir = os.path.join(args.out, "photos")
    os.makedirs(photos_dir, exist_ok=True)
    dur = ffprobe_duration(args.video)

    if args.timestamps.strip():
        times = [max(0.0, min(dur - 0.1, float(x))) for x in args.timestamps.split(",") if x.strip()]
    else:
        # Detect real scene cuts across full documentary
        proc = subprocess.run([
            "ffmpeg", "-v", "info", "-i", args.video,
            "-vf", f"select='gt(scene,{args.scene_thresh})',showinfo",
            "-f", "null", "-",
        ], capture_output=True, text=True)
        raw_times = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", proc.stderr)]
        # Deduplicate close timestamps (keep >= 2.0s apart)
        filtered = []
        for t in raw_times:
            if not filtered or t - filtered[-1] >= 2.0:
                filtered.append(round(t, 2))
        if len(filtered) < 6:
            # Fallback: evenly spaced snapshots spanning the whole documentary
            step = dur / max(args.max_frames, 1)
            filtered = [round(i * step + step * 0.5, 2) for i in range(args.max_frames)]
        if len(filtered) > args.max_frames:
            stride = len(filtered) / args.max_frames
            filtered = [filtered[int(i * stride)] for i in range(args.max_frames)]
        times = filtered

    index = []
    for i, ts in enumerate(times):
        mm = int(ts // 60)
        ss = int(ts % 60)
        fname = f"ev_{i:03d}_{mm:02d}m{ss:02d}s.jpg"
        out_p = os.path.join(photos_dir, fname)
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.2f}",
            "-i", args.video, "-frames:v", "1", "-q:v", "2", out_p,
        ])
        index.append({"id": i, "time_sec": ts, "timestamp": f"{mm:02d}:{ss:02d}", "file": f"photos/{fname}"})

    # Build overview contact sheet grid
    cols = 6
    rows = max(1, math.ceil(len(index) / cols))
    cs_path = os.path.join(args.out, "evidence_contact_sheet.jpg")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-pattern_type", "glob", "-i", os.path.join(photos_dir, "ev_*.jpg"),
        "-vf", f"scale=320:-1,tile={cols}x{rows}:margin=4:padding=4:color=0x0d1117",
        "-frames:v", "1", "-q:v", "2", cs_path,
    ])

    meta = {"source": os.path.basename(args.video), "duration_sec": round(dur, 2), "count": len(index), "frames": index}
    with open(os.path.join(args.out, "evidence_index.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    print(f"DONE! Extracted {len(index)} real evidence photos -> {photos_dir}")
    print(f"Contact sheet: {cs_path}")


if __name__ == "__main__":
    main()
