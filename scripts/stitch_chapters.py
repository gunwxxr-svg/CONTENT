"""Stitch all rendered RelateFiles chapter MP4s into ONE complete full-length documentary."""
import argparse
import glob
import json
import os
import subprocess


def ffprobe_duration(path: str) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path
    ], text=True).strip()
    return float(out)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--chapters-dir", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--sheet", required=True)
    p.add_argument("--summary", default="")
    args = p.parse_args()

    mp4s = sorted(glob.glob(os.path.join(args.chapters_dir, "**", "ch*.mp4"), recursive=True))
    mp4s = [m for m in mp4s if not m.endswith("_contact_sheet.jpg") and "joined_" not in os.path.basename(m)]
    if not mp4s:
        raise SystemExit(f"No chapter MP4s found in {args.chapters_dir}!")

    print(f"[STITCH] Found {len(mp4s)} chapters:", flush=True)
    ch_stats = []
    for m in mp4s:
        d = ffprobe_duration(m)
        mb = os.path.getsize(m) / 1024 / 1024
        print(f"  - {os.path.basename(m)}: {d:.1f}s ({d/60:.2f} min), {mb:.2f} MB", flush=True)
        ch_stats.append({"file": os.path.basename(m), "duration_sec": round(d, 2), "size_mb": round(mb, 2)})

    concat_p = os.path.join(args.chapters_dir, "full_concat.txt")
    with open(concat_p, "w", encoding="utf-8") as f:
        for m in mp4s:
            f.write(f"file '{os.path.abspath(m)}'\n")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    # Re-mux with stream copy first; fallback to uniform encode if any codec param drifts
    try:
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", concat_p,
            "-c", "copy", "-movflags", "+faststart", args.out,
        ])
    except subprocess.CalledProcessError:
        print("[STITCH WARN] stream-copy failed, doing uniform H.264/AAC stitch...", flush=True)
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", concat_p,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", args.out,
        ])

    total_dur = ffprobe_duration(args.out)
    total_mb = os.path.getsize(args.out) / 1024 / 1024
    # Build 4x5 overview contact sheet spanning the ENTIRE documentary
    sample_fps = max(0.005, 20.0 / max(1.0, total_dur))
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", args.out,
        "-vf", f"fps={sample_fps:.5f},scale=480:-1,tile=4x5:margin=6:padding=6:color=0x161616",
        "-frames:v", "1", "-q:v", "2", args.sheet,
    ])

    summary = {
        "output": args.out,
        "chapters": ch_stats,
        "chapter_count": len(mp4s),
        "total_duration_sec": round(total_dur, 2),
        "total_duration_min": round(total_dur / 60.0, 2),
        "size_mb": round(total_mb, 2),
        "captions_burned": False,
    }
    print(f"[FULL DOC READY] {json.dumps(summary, indent=2)}", flush=True)
    if args.summary:
        with open(args.summary, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)


if __name__ == "__main__":
    main()
