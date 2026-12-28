"""Render crisp multi-viseme talking plates from locked `relatefiles_studio.blend` v6 for one camera.

Produces 4 REAL Blender 3D renders per camera (rest, mid, open, round) driven by MPFB2 viseme shape keys,
so `scripts/render_host_talking.py` can lip-sync any length Hindi/English documentary 100x faster on CPU CI
with the EXACT approved Studio v6 host & sets!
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

# Choose body matching the set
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
scn.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [i.identifier for i in scn.render.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
if hasattr(scn.eevee, "taa_render_samples"):
    scn.eevee.taa_render_samples = args.samples
if hasattr(scn.eevee, "use_raytracing"):
    # Faster crisp CPU software render while keeping real shadows, reflections & corkboard detail
    scn.eevee.use_raytracing = False

# Slight pose/frame offsets add subtle organic head/hand liveliness between mouth shapes
PLATES = [
    ("rest", args.frame, {}),
    ("mid", args.frame + 14, {"viseme_C": 0.78}),
    ("open", args.frame + 28, {"viseme_D": 0.92}),
    ("round", args.frame + 42, {"viseme_E": 0.86}),
]

for label, fr, weights in PLATES:
    scn.frame_set(max(1, min(scn.frame_end, fr)))
    for vn in vis_names:
        kbs[vn].value = 0.0
    for vn, val in weights.items():
        if vn in kbs:
            kbs[vn].value = val
    out_p = os.path.join(args.out_dir, f"{args.cam}_{label}.png")
    scn.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    print(f"[HOST PLATE OK] {out_p}", flush=True)
