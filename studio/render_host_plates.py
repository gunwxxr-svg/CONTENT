"""Render 5 LOCKED-BODY multi-viseme + blink plates from `relatefiles_studio.blend` v6 for ONE camera.

KEY FIX (v2): ALL 5 plates use the EXACT SAME body/head/hand frame (`args.frame`) so the host NEVER
teleports or lags when switching mouth shapes — only the lips and eyelids move smoothly!
"""
import argparse
import os
import sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--cam", required=True)
p.add_argument("--out-dir", required=True)
p.add_argument("--res-x", type=int, default=1280)
p.add_argument("--res-y", type=int, default=720)
p.add_argument("--samples", type=int, default=10)
p.add_argument("--frame", type=int, default=55)
args = p.parse_args(argv)

os.makedirs(args.out_dir, exist_ok=True)
scn = bpy.context.scene
cam = bpy.data.objects.get(args.cam)
if not cam:
    raise SystemExit(f"Camera not found: {args.cam}")

body_name = "Host_Couch_Body" if "Couch" in args.cam else "Host_Desk_Body"
body = bpy.data.objects.get(body_name)
if not body or not body.data.shape_keys:
    raise SystemExit(f"Host body or shape_keys missing: {body_name}")

kbs = body.data.shape_keys.key_blocks
vis_names = [k for k in kbs.keys() if k.startswith("viseme_")]

scn.camera = cam
scn.render.resolution_x = args.res_x
scn.render.resolution_y = args.res_y
scn.render.resolution_percentage = 100
scn.render.image_settings.file_format = "PNG"
scn.render.engine = (
    "BLENDER_EEVEE_NEXT"
    if "BLENDER_EEVEE_NEXT" in [i.identifier for i in scn.render.bl_rna.properties["engine"].enum_items]
    else "BLENDER_EEVEE"
)
if hasattr(scn.eevee, "taa_render_samples"):
    scn.eevee.taa_render_samples = args.samples
if hasattr(scn.eevee, "use_raytracing"):
    scn.eevee.use_raytracing = False

# LOCK EXACT SAME BODY FRAME FOR ALL 5 PLATES -> ZERO body/hand jump!
locked_fr = max(1, min(scn.frame_end, args.frame))
scn.frame_set(locked_fr)

PLATES = [
    ("rest",  {}),
    ("mid",   {"viseme_C": 0.78}),
    ("open",  {"viseme_D": 0.90}),
    ("round", {"viseme_E": 0.84}),
    ("blink", {"blink": 1.0}),
]

for label, weights in PLATES:
    # Re-lock frame cleanly and zero all visemes + blink first
    scn.frame_set(locked_fr)
    for vn in vis_names:
        kbs[vn].value = 0.0
    if "blink" in kbs:
        kbs["blink"].value = 0.0
    for kn, val in weights.items():
        if kn in kbs:
            kbs[kn].value = val
    out_p = os.path.join(args.out_dir, f"{args.cam}_{label}.png")
    scn.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    print(f"[HOST PLATE V2 OK] frame={locked_fr} {out_p}", flush=True)
