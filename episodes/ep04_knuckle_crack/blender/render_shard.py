"""Render a frame range shard as LOSSLESS PNG frames from a pre-built .blend file.

Eliminates H.264 double-encode fuzziness! The stitch job encodes all PNGs once into crisp 1080x1920 MP4.

Usage:
  blender -b ep01_broken_bone.blend --python render_shard.py -- \
    --start 1 --end 40 --out-dir frames_out --res-x 720 --res-y 1280 --samples 4
"""
import argparse
import os
import sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--start", type=int, required=True)
p.add_argument("--end", type=int, required=True)
p.add_argument("--out-dir", required=True)
p.add_argument("--res-x", type=int, default=720)
p.add_argument("--res-y", type=int, default=1280)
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

scn.render.image_settings.media_type = "IMAGE"
scn.render.image_settings.file_format = "PNG"
scn.render.image_settings.color_mode = "RGB"
scn.render.image_settings.compression = 15

os.makedirs(args.out_dir, exist_ok=True)
scn.render.filepath = os.path.join(os.path.abspath(args.out_dir), "frame_")

if scn.frame_start > scn.frame_end:
    print(f"[SHARD] Empty range {scn.frame_start}..{scn.frame_end}, skipping", flush=True)
    sys.exit(0)

print(f"[SHARD] Rendering lossless PNGs f{scn.frame_start}..f{scn.frame_end} ({args.res_x}x{args.res_y}, samples={args.samples})", flush=True)
bpy.ops.render.render(animation=True)
print(f"[SHARD] DONE -> {args.out_dir}", flush=True)
