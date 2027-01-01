"""Episode 04 — What Happens When You Crack Your Knuckles (Blender 5.2+ MPFB2 + TRACK_TO + EEVEE)."""
import argparse
import glob
import gzip
import json
import math
import os
import random
import sys
import bpy
from mathutils import Vector, Euler, Quaternion

def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--timing", required=True)
    p.add_argument("--mode", choices=("stills", "video", "blend_only"), default="blend_only")
    p.add_argument("--out", default="out/ep/blender")
    p.add_argument("--fps", type=int, default=20)
    p.add_argument("--res-x", type=int, default=720)
    p.add_argument("--res-y", type=int, default=1280)
    p.add_argument("--samples", type=int, default=4)
    return p.parse_args(argv)

ARGS = parse_args()
TIMING = json.load(open(ARGS.timing, "r", encoding="utf-8"))
SEGS = TIMING["segments"]
DUR = float(TIMING["duration"])
FPS = ARGS.fps
TOTAL_FRAMES = max(24, int(round(DUR * FPS)))
X_AXIS = Vector((1, 0, 0))

def F(sec):
    return max(1, min(TOTAL_FRAMES, int(round(sec * FPS)) + 1))

def sr(i):
    return float(SEGS[i]["start"]), float(SEGS[i]["end"])

f0_s, f0_e = sr(0); f1_s, f1_e = sr(1); f2_s, f2_e = sr(2)
f3_s, f3_e = sr(3); f4_s, f4_e = sr(4); f5_s, f5_e = sr(5)

MPFB_MOD = None
MPFB_NAME = None
for mod_name in ("bl_ext.user_default.mpfb", "bl_ext.blender_org.mpfb", "mpfb"):
    try:
        MPFB_MOD = __import__(mod_name, fromlist=["services"])
        MPFB_NAME = mod_name
        break
    except Exception:
        pass
if MPFB_MOD is None:
    raise RuntimeError("MPFB2 extension missing!")

def mpfb_data_dir():
    ver = f"{bpy.app.version[0]}.{bpy.app.version[1]}"
    for c in (
        os.path.expanduser(f"~/.config/blender/{ver}/extensions/user_default/mpfb/data"),
        os.path.expanduser(f"~/.config/blender/{ver}/extensions/blender_org/mpfb/data"),
    ):
        if os.path.isdir(c): return c
    return os.path.expanduser(f"~/.config/blender/{ver}/extensions/user_default/mpfb/data")

def find_mh_asset(subdir, keywords):
    base = os.path.join(mpfb_data_dir(), subdir)
    if not os.path.isdir(base): return None
    ext = ".mhmat" if "skins" in subdir else ".mhclo"
    all_files = sorted(glob.glob(os.path.join(base, "**", f"*{ext}"), recursive=True))
    for kw in keywords:
        for fp in all_files:
            if kw.lower() in os.path.basename(fp).lower():
                return os.path.relpath(fp, base).replace("\\", "/")
    return os.path.relpath(all_files[0], base).replace("\\", "/") if all_files else None

for obj in list(bpy.data.objects): bpy.data.objects.remove(obj, do_unlink=True)
for me in list(bpy.data.meshes): bpy.data.meshes.remove(me, do_unlink=True)
for mat in list(bpy.data.materials): bpy.data.materials.remove(mat, do_unlink=True)

scn = bpy.context.scene
scn.frame_start = 1; scn.frame_end = TOTAL_FRAMES; scn.render.fps = FPS
scn.render.resolution_x = ARGS.res_x; scn.render.resolution_y = ARGS.res_y
scn.render.resolution_percentage = 100

for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scn.render.engine = eng; break
    except Exception:
        pass
if hasattr(scn, "eevee"):
    if hasattr(scn.eevee, "taa_render_samples"): scn.eevee.taa_render_samples = ARGS.samples
    if hasattr(scn.eevee, "use_shadows"): scn.eevee.use_shadows = True

try:
    scn.view_settings.view_transform = "AgX"
    try: scn.view_settings.look = "AgX - Medium High Contrast"
    except Exception: pass
    scn.view_settings.exposure = 0.15
except Exception:
    scn.view_settings.view_transform = "Standard"

world = bpy.data.worlds.new("StudyWorld")
scn.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.08, 0.12, 0.19, 1.0)
    bg.inputs[1].default_value = 0.35

def make_mat(name, col, rough=0.45, metallic=0.0, alpha=1.0, emit=(0,0,0), emit_str=0.0, coat=0.0, noise_scale=0.0, bump_str=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Alpha" in bsdf.inputs: bsdf.inputs["Alpha"].default_value = alpha
    if "Coat Weight" in bsdf.inputs and coat > 0: bsdf.inputs["Coat Weight"].default_value = coat
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    if noise_scale > 0:
        ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = noise_scale; ns.inputs["Detail"].default_value = 8.0
        bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = bump_str
        nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def key_alpha(mat, frame, val):
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Alpha"].default_value = val
    bsdf.inputs["Alpha"].keyframe_insert("default_value", frame=frame)

def key_vis(obj, frame, vis):
    obj.hide_render = not vis; obj.hide_viewport = not vis
    obj.keyframe_insert("hide_render", frame=frame); obj.keyframe_insert("hide_viewport", frame=frame)

def tint_clothes(obj, col):
    for slot in obj.material_slots:
        m = slot.material
        if not m or not m.use_nodes: continue
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf: continue
        if bsdf.inputs["Base Color"].is_linked:
            src = bsdf.inputs["Base Color"].links[0].from_socket
            mix = m.node_tree.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 0.9; mix.inputs["B"].default_value = (*col, 1.0)
            m.node_tree.links.new(src, mix.inputs["A"]); m.node_tree.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.80

def build_mpfb_human(name):
    hs_mod = __import__(f"{MPFB_NAME}.services.humanservice", fromlist=["HumanService"])
    HumanService = hs_mod.HumanService
    info = HumanService._create_default_human_info_dict()
    info["phenotype"].update(gender=1.0, age=0.30, weight=0.45, muscle=0.58, height=0.5)
    info["name"] = name; info["rig"] = "game_engine"
    skin = find_mh_asset("skins", ["young_caucasian_male", "caucasian_male", "male"])
    hair = find_mh_asset("hair", ["short02", "short01", "short"])
    eyes = find_mh_asset("eyes", ["low-poly", "high-poly"])
    brows = find_mh_asset("eyebrows", ["eyebrow001", "eyebrow"])
    teeth = find_mh_asset("teeth", ["teeth_base", "teeth"])
    shirt = find_mh_asset("clothes", ["shirt", "tshirt", "male_casualsuit", "top"])
    pants = find_mh_asset("clothes", ["pants", "jeans", "trouser", "short"])
    if eyes: info["eyes"] = eyes
    if brows: info["eyebrows"] = brows
    if teeth: info["teeth"] = teeth
    if hair: info["hair"] = hair
    if skin: info["skin_mhmat"] = skin
    info["skin_material_type"] = "ENHANCED_SSS"
    info["clothes"] = list(dict.fromkeys([c for c in (shirt, pants) if c]))
    settings = HumanService.get_default_deserialization_settings()
    settings["subdiv_levels"] = 0
    body = HumanService.deserialize_from_dict(info, settings)
    rig = body.parent; rig.name = f"{name}_Rig"; body.name = f"{name}_Body"
    for ch in [o for o in bpy.data.objects if o.parent == rig and o is not body]:
        nl = ch.name.lower()
        if hair and os.path.basename(hair).split(".")[0].lower() in nl: tint_clothes(ch, (0.09, 0.05, 0.03))
        elif shirt and os.path.basename(shirt).split(".")[0].lower() in nl: tint_clothes(ch, (0.14, 0.34, 0.56))
        elif pants and os.path.basename(pants).split(".")[0].lower() in nl: tint_clothes(ch, (0.07, 0.09, 0.14))
    return rig, body

# Real MPFB2 Character seated behind the study desk (subtle breathing + blink)
char_rig, char_body = build_mpfb_human("Subject")
char_rig.location = (-0.08, 0.55, -0.68)
char_rig.rotation_euler = (0, 0, math.radians(-12))
for fr in range(1, TOTAL_FRAMES + 1, max(8, FPS // 2)):
    t = fr / FPS
    pb = char_rig.pose.bones.get("spine_01")
    if pb:
        R = char_rig.data.bones["spine_01"].matrix_local.to_quaternion()
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = R.inverted() @ Euler((0.015 * math.sin(t * 2.0), 0, 0.018 * math.sin(t * 0.9))).to_quaternion() @ R
        pb.keyframe_insert("rotation_quaternion", frame=fr)

# Warm lit study/lab room
mat_desk = make_mat("OakDesk", (0.28, 0.16, 0.08), rough=0.36, noise_scale=22.0, bump_str=0.06)
mat_wall = make_mat("StudyWall", (0.14, 0.18, 0.27), rough=0.78, noise_scale=35.0, bump_str=0.04)
mat_lamp = make_mat("DeskLamp", (1.0, 0.85, 0.58), rough=0.2, emit=(1.0, 0.82, 0.50), emit_str=5.5)
mat_metal = make_mat("BrushedSteel", (0.58, 0.62, 0.66), rough=0.24, metallic=0.92)
mat_book = make_mat("NotebookBlue", (0.12, 0.30, 0.52), rough=0.65)
mat_skin = make_mat("HandSkinXray", (0.85, 0.62, 0.50), rough=0.42, alpha=1.0)
mat_bone = make_mat("CorticalBone", (0.91, 0.87, 0.77), rough=0.36, noise_scale=38.0, bump_str=0.09)
mat_cartilage = make_mat("Cartilage", (0.58, 0.88, 0.96), rough=0.14, alpha=0.88, coat=0.7)
mat_capsule = make_mat("JointCapsule", (0.25, 0.78, 0.66), rough=0.12, alpha=0.26, coat=0.8)
mat_fluid = make_mat("SynovialFluid", (0.08, 0.88, 0.95), rough=0.05, alpha=0.32, emit=(0.05, 0.85, 0.95), emit_str=0.8)
mat_bubble = make_mat("GasBubble", (0.92, 0.99, 1.00), rough=0.02, alpha=0.92, emit=(0.55, 0.95, 1.0), emit_str=2.6)
mat_shock = make_mat("ShockRing", (1.0, 0.55, 0.12), rough=0.1, alpha=0.0, emit=(1.0, 0.45, 0.08), emit_str=9.0)

bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.25, -0.14)); dsk = bpy.context.active_object; dsk.scale = (2.6, 1.3, 0.06); dsk.data.materials.append(mat_desk)
bpy.ops.mesh.primitive_plane_add(size=5.5, location=(0, 1.25, 0.5), rotation=(math.pi/2, 0, 0)); wl = bpy.context.active_object; wl.data.materials.append(mat_wall)
bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.38, 0.38, -0.09)); bk = bpy.context.active_object; bk.scale = (0.24, 0.32, 0.03); bk.data.materials.append(mat_book)
bpy.ops.mesh.primitive_cylinder_add(radius=0.08, depth=0.02, location=(-0.55, 0.46, -0.10)); lb = bpy.context.active_object; lb.data.materials.append(mat_metal)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(-0.45, 0.40, 0.36)); lbulb = bpy.context.active_object; lbulb.data.materials.append(mat_lamp)

def add_area(name, loc, tgt_p, energy, size, col):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld); scn.collection.objects.link(lo); lo.location = loc
    lo.rotation_euler = (Vector(tgt_p) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

add_area("KeyLight", (-0.85, -0.95, 0.92), (0, 0.1, 0.08), 55.0, 0.9, (1.0, 0.94, 0.86))
add_area("CyanRim", (0.72, 0.48, 0.52), (0, 0.0, 0.04), 38.0, 0.7, (0.35, 0.88, 1.0))
add_area("WarmFill", (0.55, -0.85, 0.30), (0, 0.1, 0.08), 18.0, 0.8, (1.0, 0.78, 0.60))


# Detailed Hero Hand & Anatomical Cutaway at (0, 0, 0.02)
def add_smooth_cyl(name, r1, r2, depth, loc, rot, mat):
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    for p in o.data.polygons: p.use_smooth = True
    sub = o.modifiers.new("Sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
    o.data.materials.append(mat)
    return o

hand_skin = add_smooth_cyl("SkinSleeve", 0.024, 0.019, 0.24, (0, 0, 0.02), (0, math.pi/2, 0), mat_skin)
add_smooth_cyl("PalmBase", 0.055, 0.048, 0.14, (-0.11, 0, 0.01), (0, math.pi/2, 0), make_mat("PalmSolid", (0.85, 0.62, 0.50), rough=0.45))
for idx_f, (fy, fz, fl) in enumerate([(-0.036, -0.008, 0.11), (0.034, -0.006, 0.115), (0.062, -0.014, 0.095)]):
    add_smooth_cyl(f"Neighbor_{idx_f}", 0.011, 0.0085, fl, (0.02, fy, fz), (0, math.pi/2, 0), make_mat(f"Finger_{idx_f}", (0.84, 0.60, 0.48), rough=0.44))

pull_brace = add_smooth_cyl("PullHandFinger", 0.012, 0.009, 0.085, (0.085, -0.028, 0.035), (0.6, 0.3, 0.2), make_mat("BraceSkin", (0.82, 0.58, 0.46), rough=0.44))
key_vis(pull_brace, 1, True); key_vis(pull_brace, F(f1_s + 0.4), False); key_vis(pull_brace, F(f5_s + 0.8), True)

def build_bone_end(name, length, loc, facing_x=1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0155, segments=28, ring_count=18, location=(0,0,0))
    head = bpy.context.active_object; head.scale = (1.15, 0.92, 0.85); bpy.ops.object.transform_apply(scale=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.0092, depth=length, location=(-facing_x*length*0.5, 0, 0), rotation=(0, math.pi/2, 0))
    shaft = bpy.context.active_object; bpy.context.view_layer.objects.active = head
    shaft.select_set(True); head.select_set(True); bpy.ops.object.join()
    head.name = name
    for p in head.data.polygons: p.use_smooth = True
    head.location = loc; head.data.materials.append(mat_bone)
    return head

metacarpal = build_bone_end("MetacarpalBone", 0.085, (-0.011, 0, 0.02), 1)
phalanx = build_bone_end("PhalanxBone", 0.075, (0.011, 0, 0.02), -1)

bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0158, location=(-0.0095, 0, 0.02))
cart_L = bpy.context.active_object; cart_L.scale = (0.35, 0.94, 0.88); cart_L.data.materials.append(mat_cartilage)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0156, location=(0.0095, 0, 0.02))
cart_R = bpy.context.active_object; cart_R.scale = (0.35, 0.94, 0.88); cart_R.data.materials.append(mat_cartilage)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.021, segments=32, ring_count=20, location=(0, 0, 0.02))
capsule = bpy.context.active_object; capsule.scale = (1.35, 1.0, 0.95); capsule.data.materials.append(mat_capsule)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0175, segments=28, ring_count=16, location=(0, 0, 0.02))
fluid_core = bpy.context.active_object; fluid_core.scale = (1.2, 0.88, 0.84); fluid_core.data.materials.append(mat_fluid)

key_alpha(mat_skin, 1, 1.0); key_alpha(mat_skin, F(f0_e - 0.5), 1.0)
key_alpha(mat_skin, F(f1_s + 0.6), 0.14); key_alpha(mat_skin, F(f4_e), 0.14)
key_alpha(mat_skin, F(f5_s + 1.2), 1.0); key_alpha(mat_skin, F(f5_e), 1.0)

def key_phalanx(frame, x, ry=0.0):
    phalanx.location = (x, 0, 0.02); phalanx.rotation_euler = (0, ry, 0)
    phalanx.keyframe_insert("location", frame=frame); phalanx.keyframe_insert("rotation_euler", frame=frame)
    cart_R.location = (x - 0.0015, 0, 0.02); cart_R.keyframe_insert("location", frame=frame)

key_phalanx(1, 0.011, 0.0); key_phalanx(F(f1_s), 0.011, 0.0); key_phalanx(F(f1_e), 0.0185, math.radians(-5))
key_phalanx(F(f2_e), 0.0225, math.radians(-7)); key_phalanx(F(f3_s + 0.55), 0.0155, math.radians(-2))
key_phalanx(F(f4_e), 0.0125, 0.0); key_phalanx(F(f5_e), 0.011, 0.0)

bpy.ops.mesh.primitive_uv_sphere_add(radius=0.009, segments=28, ring_count=18, location=(0, 0, 0.02))
main_bubble = bpy.context.active_object; main_bubble.data.materials.append(mat_bubble)
key_vis(main_bubble, 1, False); key_vis(main_bubble, F(f2_s + 0.2), True)
main_bubble.scale = (0.05, 0.05, 0.05); main_bubble.keyframe_insert("scale", frame=F(f2_s + 0.2))
main_bubble.scale = (1.35, 1.05, 1.05); main_bubble.keyframe_insert("scale", frame=F(f2_e))
main_bubble.scale = (1.42, 1.10, 1.10); main_bubble.keyframe_insert("scale", frame=F(f3_s + 0.35))
main_bubble.scale = (0.04, 0.04, 0.04); main_bubble.keyframe_insert("scale", frame=F(f3_s + 0.72))
key_vis(main_bubble, F(f3_s + 0.75), False)

for i in range(10):
    ang = i * 0.628
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0022, location=(math.cos(ang)*0.007, math.sin(ang)*0.007, 0.02 + ((i%3)-1)*0.004))
    mb = bpy.context.active_object; mb.data.materials.append(mat_bubble)
    key_vis(mb, 1, False); key_vis(mb, F(f2_s + 0.05), True)
    mb.scale = (0.1, 0.1, 0.1); mb.keyframe_insert("scale", frame=F(f2_s + 0.05))
    mb.scale = (1.0, 1.0, 1.0); mb.keyframe_insert("scale", frame=F(f2_s + 0.9))
    mb.scale = (0.1, 0.1, 0.1); mb.keyframe_insert("scale", frame=F(f4_e))
    key_vis(mb, F(f4_e + 0.05), False)

for ri in range(3):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.022, minor_radius=0.0018, location=(0, 0, 0.02), rotation=(0, math.pi/2, 0))
    ring = bpy.context.active_object; rmat = mat_shock.copy(); ring.data.materials.append(rmat)
    tp = f3_s + 0.42 + ri * 0.14
    key_vis(ring, 1, False); key_vis(ring, F(tp), True); key_alpha(rmat, F(tp), 0.95)
    ring.scale = (0.3, 0.3, 0.3); ring.keyframe_insert("scale", frame=F(tp))
    key_alpha(rmat, F(tp + 0.55), 0.0)
    ring.scale = (3.4, 3.4, 3.4); ring.keyframe_insert("scale", frame=F(tp + 0.55))
    key_vis(ring, F(tp + 0.6), False)

# TRACK_TO Multi-Angle Camera: Study room character -> Cutaway Macro Orbit -> Pull out!
cam_data = bpy.data.cameras.new("MainCam")
cam_obj = bpy.data.objects.new("MainCam", cam_data)
scn.collection.objects.link(cam_obj); scn.camera = cam_obj
tgt = bpy.data.objects.new("CamTarget", None); tgt.empty_display_type = "PLAIN_AXES"; scn.collection.objects.link(tgt)
trk = cam_obj.constraints.new(type="TRACK_TO"); trk.target = tgt; trk.track_axis = "TRACK_NEGATIVE_Z"; trk.up_axis = "UP_Y"
cam_data.dof.use_dof = True; cam_data.dof.focus_object = tgt; cam_data.dof.aperture_fstop = 2.8

def key_cam(sec, pos, target, lens=42.0):
    fr = F(sec)
    cam_obj.location = Vector(pos); cam_data.lens = lens; tgt.location = Vector(target)
    cam_obj.keyframe_insert("location", frame=fr); cam_data.keyframe_insert("lens", frame=fr); tgt.keyframe_insert("location", frame=fr)

OPEN_POS = (-0.18, -0.78, 0.38)
OPEN_TGT = (-0.02, 0.14, 0.12)
key_cam(0.0, OPEN_POS, OPEN_TGT, 36)
key_cam(f0_e, (0.04, -0.24, 0.10), (0.0, 0.0, 0.02), 44)
key_cam(f1_e, (0.05, -0.14, 0.07), (0.005, 0.0, 0.02), 50)
key_cam(f2_e, (-0.05, -0.095, 0.048), (0.004, 0.0, 0.02), 56)
key_cam(f3_s + 0.5, (0.05, -0.092, 0.050), (0.002, 0.0, 0.02), 55)
key_cam(f4_e, (-0.04, -0.14, 0.068), (0.0, 0.0, 0.02), 48)
key_cam(f5_e, OPEN_POS, OPEN_TGT, 36)

os.makedirs(ARGS.out, exist_ok=True)
bpy.ops.file.pack_all()
blend_p = os.path.join(ARGS.out, "ep01_broken_bone.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_p)
print("SAVED ep04 master ->", blend_p, TOTAL_FRAMES, "frames")
