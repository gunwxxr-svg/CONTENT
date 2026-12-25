"""Render a frame range shard from a pre-built .blend file (for GitHub Actions parallel farm).

Usage:
  blender -b ep01_broken_bone.blend --python render_shard.py -- \
    --start 1 --end 45 --out chunk_00.mp4 --res-x 540 --res-y 960 --samples 4
"""
import argparse
import os
import sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--start", type=int, required=True)
p.add_argument("--end", type=int, required=True)
p.add_argument("--out", required=True)
p.add_argument("--res-x", type=int, default=540)
p.add_argument("--res-y", type=int, default=960)
p.add_argument("--samples", type=int, default=4)
args = p.parse_args(argv)

scn = bpy.context.scene
scn.frame_start = max(1, args.start)
scn.frame_end = min(scn.frame_end, args.end)
scn.render.resolution_x = args.res_x
scn.render.resolution_y = args.res_y
scn.render.resolution_percentage = 100
if hasattr(scn, "eevee") and hasattr(scn.eevee, "taa_render_samples"):
    scn.eevee.taa_render_samples = args.samples
scn.render.image_settings.media_type = "VIDEO"
scn.render.image_settings.file_format = "FFMPEG"
scn.render.ffmpeg.format = "MPEG4"
scn.render.ffmpeg.codec = "H264"
scn.render.ffmpeg.constant_rate_factor = "HIGH"
scn.render.ffmpeg.audio_codec = "NONE"

os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
scn.render.filepath = os.path.abspath(args.out)

if scn.frame_start > scn.frame_end:
    print(f"[SHARD] Empty range {scn.frame_start}..{scn.frame_end}, skipping", flush=True)
    sys.exit(0)

print(f"[SHARD] Rendering f{scn.frame_start}..f{scn.frame_end} ({scn.render.resolution_x}x{scn.render.resolution_y}, samples={args.samples}) -> {args.out}", flush=True)
bpy.ops.render.render(animation=True)
print(f"[SHARD] DONE -> {args.out}", flush=True)
