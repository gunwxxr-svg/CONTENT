"""Render a narrator host shot from the reusable `relatefiles_studio.blend` using any of the 4 built-in cameras.

Cameras:
  Cam_A_Desk_Front     (Set A front medium)
  Cam_B_Desk_Side34    (Set A angled tight 3/4)
  Cam_C_Couch_Front    (Set B red couch medium)
  Cam_D_Couch_Side34   (Set B red couch angled tight 3/4)

Usage:
  blender -b studio/relatefiles_studio.blend --python studio/render_studio_shots.py -- \
    --cam Cam_A_Desk_Front --start 1 --end 180 --out out/host_shot_01.mp4 --res-x 1920 --res-y 1080 --samples 24
"""
import argparse
import os
import sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--cam", default="Cam_A_Desk_Front")
p.add_argument("--start", type=int, default=1)
p.add_argument("--end", type=int, default=150)
p.add_argument("--out", required=True)
p.add_argument("--res-x", type=int, default=1920)
p.add_argument("--res-y", type=int, default=1080)
p.add_argument("--samples", type=int, default=24)
p.add_argument("--fps", type=int, default=0, help="Override scene FPS if > 0")
p.add_argument("--engine", choices=("eevee", "cycles"), default="eevee")
args = p.parse_args(argv)

scn = bpy.context.scene
cam = bpy.data.objects.get(args.cam)
if not cam:
    raise SystemExit(f"Camera '{args.cam}' not found. Available: {[o.name for o in bpy.data.objects if o.type=='CAMERA']}")

scn.camera = cam
if args.fps > 0:
    scn.render.fps = args.fps
scn.frame_start = max(1, args.start)
scn.frame_end = max(scn.frame_start, args.end)
scn.render.resolution_x = args.res_x
scn.render.resolution_y = args.res_y
scn.render.resolution_percentage = 100

if args.engine == "cycles":
    scn.render.engine = "CYCLES"
    scn.cycles.samples = args.samples
    scn.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for ct in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = ct
                prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == ct]
                if devs:
                    for d in prefs.devices:
                        d.use = d.type == ct
                    scn.cycles.device = "GPU"
                    break
            except Exception:
                continue
    except Exception:
        pass
else:
    if hasattr(scn, "eevee") and hasattr(scn.eevee, "taa_render_samples"):
        scn.eevee.taa_render_samples = args.samples

os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
scn.render.image_settings.media_type = "VIDEO"
scn.render.image_settings.file_format = "FFMPEG"
scn.render.ffmpeg.format = "MPEG4"
scn.render.ffmpeg.codec = "H264"
scn.render.ffmpeg.constant_rate_factor = "HIGH"
scn.render.ffmpeg.audio_codec = "NONE"
scn.render.filepath = os.path.abspath(args.out)

print(f"[STUDIO SHOT] cam={args.cam} f{scn.frame_start}..f{scn.frame_end} {args.res_x}x{args.res_y} -> {args.out}", flush=True)
bpy.ops.render.render(animation=True)
print(f"[STUDIO SHOT] DONE -> {args.out}", flush=True)
