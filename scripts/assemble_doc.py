"""Assemble a hybrid RelateFiles documentary (3D Studio + 2D Animation + Real Evidence Photos).

Reads an `edit_plan.json` describing alternating beats:
  - {"type": "video", "src": "out/host_01.mp4", "duration": 6.5}
  - {"type": "photo", "src": "assets/evidence_photos/photos/ev_003.jpg", "duration": 5.0, "zoom": "in"}

Renders smooth Ken Burns zoom + dark vignette on evidence photo cards, normalizes every segment
to exact resolution/FPS, concatenates seamlessly, burns clean lower-third captions (NO top bar!),
and muxes the single-take uncut Fish Audio VO + SFX mix at -14 LUFS.

Usage:
  python3 scripts/assemble_doc.py --plan episodes/ep01/edit_plan.json --audio out/audio/final_mix.m4a --timing out/audio/timing.json --out out/final_doc.mp4
"""
import argparse
import json
import os
import subprocess
import sys


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--plan", required=True)
    p.add_argument("--audio", required=True)
    p.add_argument("--timing", required=True)
    p.add_argument("--out", default="out/relatefiles_final.mp4")
    p.add_argument("--w", type=int, default=1920)
    p.add_argument("--h", type=int, default=1080)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--captions", action="store_true", help="Burn clean lower-third ASS captions")
    args = p.parse_args()

    plan = json.load(open(args.plan, "r", encoding="utf-8"))
    segs = plan.get("segments", [])
    if not segs:
        raise SystemExit("edit_plan.json has no segments!")

    work_dir = os.path.join(os.path.dirname(os.path.abspath(args.out)), "_doc_segs")
    os.makedirs(work_dir, exist_ok=True)

    rendered = []
    for i, s in enumerate(segs):
        dur = float(s["duration"])
        src = s["src"]
        seg_out = os.path.join(work_dir, f"seg_{i:03d}.mp4")

        if s["type"] == "photo":
            n_frames = max(1, int(round(dur * args.fps)))
            z_expr = "min(zoom+0.0012,1.10)" if s.get("zoom", "in") == "in" else "if(eq(on,1),1.10,max(1.0,zoom-0.0012))"
            vf = (
                f"scale={args.w * 2}:{args.h * 2}:force_original_aspect_ratio=increase,"
                f"crop={args.w * 2}:{args.h * 2},"
                f"zoompan=z='{z_expr}':d={n_frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={args.w}x{args.h}:fps={args.fps},"
                f"vignette=PI/5.2"
            )
            subprocess.check_call([
                "ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", src,
                "-t", f"{dur:.3f}", "-an", "-vf", vf,
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
                seg_out,
            ])
        else:
            vf = f"scale={args.w}:{args.h}:force_original_aspect_ratio=increase,crop={args.w}:{args.h},fps={args.fps}"
            subprocess.check_call([
                "ffmpeg", "-y", "-v", "error", "-i", src,
                "-t", f"{dur:.3f}", "-an", "-vf", vf,
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
                seg_out,
            ])
        rendered.append(seg_out)
        print(f"[SEG] {i+1}/{len(segs)} ({s['type']}, {dur:.2f}s) -> {seg_out}")

    concat_txt = os.path.join(work_dir, "concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for r in rendered:
            f.write(f"file '{r}'\n")
    stitched = os.path.join(work_dir, "stitched.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", stitched])

    vf_final = []
    if args.captions:
        ass_path = os.path.join(work_dir, "captions.ass")
        burn_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "burn_captions.py")
        subprocess.check_call([sys.executable, burn_py, "--timing", args.timing, "--out", ass_path, "--w", str(args.w), "--h", str(args.h)])
        vf_final.append(f"ass={ass_path}")

    cmd = ["ffmpeg", "-y", "-v", "error", "-i", stitched, "-i", args.audio, "-map", "0:v", "-map", "1:a"]
    if vf_final:
        cmd.extend(["-vf", ",".join(vf_final)])
    cmd.extend([
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
        args.out,
    ])
    subprocess.check_call(cmd)
    print(f"DONE! Hybrid RelateFiles documentary -> {args.out}")


if __name__ == "__main__":
    main()
