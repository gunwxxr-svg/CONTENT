"""Episode 05 — Brain Freeze Science (Blender 5.2+ MPFB2 Forward-Arm Seated Character + Palate/Artery/Trigeminal Nerve Cutaway + TRACK_TO)."""
import argparse
import glob
import json
import math
import os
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
        if os.path.isdir(c):
            return c
    return os.path.expanduser(f"~/.config/blender/{ver}/extensions/user_default/mpfb/data")


def find_mh_asset(subdir, keywords):
    base = os.path.join(mpfb_data_dir(), subdir)
    if not os.path.isdir(base):
        return None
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

for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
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
    scn.view_settings.exposure = 0.0
except Exception:
    scn.view_settings.view_transform = "Standard"

world = bpy.data.worlds.new("CafeWorld")
scn.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.07, 0.11, 0.17, 1.0)
    bg.inputs[1].default_value = 0.30


def tint_clothes(obj, col):
    for slot in obj.material_slots:
        m = slot.material
        if not m or not m.use_nodes:
            continue
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        if bsdf.inputs["Base Color"].is_linked:
            src = bsdf.inputs["Base Color"].links[0].from_socket
            mix = m.node_tree.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 0.88; mix.inputs["B"].default_value = (*col, 1.0)
            m.node_tree.links.new(src, mix.inputs["A"]); m.node_tree.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.78


def build_mpfb_human(name):
    hs_mod = __import__(f"{MPFB_NAME}.services.humanservice", fromlist=["HumanService"])
    HumanService = hs_mod.HumanService
    info = HumanService._create_default_human_info_dict()
    info["phenotype"].update(gender=1.0, age=0.28, weight=0.45, muscle=0.55, height=0.5)
    info["name"] = name; info["rig"] = "game_engine"
    skin = find_mh_asset("skins", ["young_caucasian_male", "caucasian_male", "male"])
    hair = find_mh_asset("hair", ["short02", "short01", "short"])
    eyes = find_mh_asset("eyes", ["low-poly", "high-poly"])
    brows = find_mh_asset("eyebrows", ["eyebrow001", "eyebrow"])
    teeth = find_mh_asset("teeth", ["teeth_base", "teeth"])
    shirt = find_mh_asset("clothes", ["shirt", "tshirt", "male_casualsuit", "top"])
    pants = find_mh_asset("clothes", ["pants", "jeans", "trouser", "short"])
    for k, v in (("eyes", eyes), ("eyebrows", brows), ("teeth", teeth), ("hair", hair), ("skin_mhmat", skin)):
        if v: info[k] = v
    info["skin_material_type"] = "ENHANCED_SSS"
    info["clothes"] = list(dict.fromkeys([c for c in (shirt, pants) if c]))
    settings = HumanService.get_default_deserialization_settings()
    settings["subdiv_levels"] = 0
    body = HumanService.deserialize_from_dict(info, settings)
    rig = body.parent; rig.name = f"{name}_Rig"; body.name = f"{name}_Body"
    for ch in [o for o in bpy.data.objects if o.parent == rig and o is not body]:
        nl = ch.name.lower()
        if hair and os.path.basename(hair).split(".")[0].lower() in nl: tint_clothes(ch, (0.07, 0.045, 0.025))
        elif shirt and os.path.basename(shirt).split(".")[0].lower() in nl: tint_clothes(ch, (0.10, 0.34, 0.56))  # Cool cobalt-teal tee!
        elif pants and os.path.basename(pants).split(".")[0].lower() in nl: tint_clothes(ch, (0.05, 0.06, 0.09))
    return rig, body


# 1. Build MPFB2 Character FIRST (seated at bright cozy cafe table with arms FORWARD!)
char_rig, char_body = build_mpfb_human("Subject")
char_rig.location = (-0.04, 0.42, -0.05)
char_rig.rotation_euler = (0, 0, math.radians(-8))

B, PB = char_rig.data.bones, char_rig.pose.bones


def set_arm(frame, side, fwd=0.0, spread=0.0, wrap=0.0, elbow=0.0):
    s, sx = ("_r", -1) if side == "L" else ("_l", 1)
    sp = 0.14 + spread
    def rest(b): return (B[b].tail_local - B[b].head_local).normalized()
    Du = Quaternion(X_AXIS, fwd) @ rest("upperarm" + s).rotation_difference(Vector((sx * sp, 0, -1)).normalized())
    Dl = Quaternion(X_AXIS, fwd + elbow) @ rest("lowerarm" + s).rotation_difference(Vector((sx * (sp + wrap), 0, -1)).normalized())
    for b, D, Dp in (("upperarm" + s, Du, Quaternion()), ("lowerarm" + s, Dl, Du)):
        if b not in PB:
            continue
        R = B[b].matrix_local.to_quaternion()
        PB[b].rotation_mode = "QUATERNION"
        PB[b].rotation_quaternion = R.inverted() @ Dp.inverted() @ D @ R
        PB[b].keyframe_insert("rotation_quaternion", frame=frame)


# NEGATIVE fwd + elbow puts hands naturally FORWARD resting on the table / reaching toward cup & later rising to head!
set_arm(1, "R", fwd=-0.52, spread=0.04, wrap=-0.16, elbow=-1.18)
set_arm(1, "L", fwd=-0.48, spread=0.04, wrap=-0.14, elbow=-1.12)
set_arm(F(f4_s), "R", fwd=-0.52, spread=0.04, wrap=-0.16, elbow=-1.18)
set_arm(F(f4_s + 0.35), "R", fwd=-1.18, spread=0.06, wrap=-0.22, elbow=-1.62)  # Right hand clutches forehead during brain freeze!
set_arm(F(f5_s), "R", fwd=-1.18, spread=0.06, wrap=-0.22, elbow=-1.62)
set_arm(F(f5_e), "R", fwd=-0.52, spread=0.04, wrap=-0.16, elbow=-1.18)

for fr in range(1, TOTAL_FRAMES + 1, max(8, FPS // 2)):
    t = fr / FPS
    pb = PB.get("spine_01")
    if pb:
        R = B["spine_01"].matrix_local.to_quaternion()
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = R.inverted() @ Euler((0.02 * math.sin(t * 2.1), 0, 0.018 * math.sin(t * 1.1))).to_quaternion() @ R
        pb.keyframe_insert("rotation_quaternion", frame=fr)


# 2. Custom Materials AFTER MPFB2 Deserialize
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
        ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = noise_scale; ns.inputs["Detail"].default_value = 7.0
        bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = bump_str
        nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def key_alpha(mat, frame, val):
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Alpha"].default_value = val; bsdf.inputs["Alpha"].keyframe_insert("default_value", frame=frame)


def key_emit(mat, frame, strength):
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = strength
        bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=frame)


def key_vis(obj, frame, vis):
    obj.hide_render = not vis; obj.hide_viewport = not vis
    obj.keyframe_insert("hide_render", frame=frame); obj.keyframe_insert("hide_viewport", frame=frame)


mat_desk = make_mat("WoodTable", (0.16, 0.085, 0.040), rough=0.38, noise_scale=24.0, bump_str=0.07)
mat_wall = make_mat("WarmWall", (0.09, 0.13, 0.21), rough=0.80, noise_scale=30.0, bump_str=0.03)
mat_cup = make_mat("ClearCup", (0.85, 0.94, 1.0), rough=0.08, alpha=0.35, coat=0.9)
mat_slush = make_mat("BlueSlush", (0.06, 0.72, 0.98), rough=0.20, emit=(0.04, 0.65, 0.98), emit_str=1.6, coat=0.6)
mat_straw = make_mat("PinkStraw", (0.98, 0.22, 0.48), rough=0.32, coat=0.5)

# Macro Anatomy Clinic Rig (positioned cleanly inside transparent Head Shell above cup at Z_CUT = 1.06, X = 0.34 beside Subject!)
# Wait: better yet, place the macro Palate + Cranial Cutaway cleanly inside/foreground beside desk so dive transition from Subject mouth -> Macro Cutaway is seamless!
ZC = 1.15
MX = 0.24  # macro zone offset on right edge of desk mat, out of Subject torso!
MY = -0.18

mat_head_shell = make_mat("CraniumShell", (0.78, 0.56, 0.44), rough=0.45, alpha=0.22, coat=0.4)
mat_palate = make_mat("PalateTissue", (0.86, 0.38, 0.42), rough=0.48, noise_scale=34.0, bump_str=0.08)
mat_bone_cut = make_mat("SkullCutBone", (0.92, 0.88, 0.78), rough=0.40, alpha=0.55)
mat_vessel = make_mat("PalatineArtery", (0.88, 0.08, 0.12), rough=0.28, emit=(0.95, 0.12, 0.14), emit_str=0.6, coat=0.8)
mat_nerve = make_mat("TrigeminalNerve", (0.98, 0.72, 0.10), rough=0.22, emit=(1.0, 0.68, 0.08), emit_str=2.4)
mat_pulse = make_mat("NervePulse", (0.20, 0.95, 1.0), rough=0.05, emit=(0.25, 0.98, 1.0), emit_str=11.0)
mat_ice = make_mat("IcyColdDrop", (0.38, 0.92, 1.0), rough=0.08, alpha=0.86, emit=(0.22, 0.86, 1.0), emit_str=2.2)
mat_pain_lobe = make_mat("BrainPainZone", (0.98, 0.28, 0.10), rough=0.35, alpha=0.68, emit=(1.0, 0.22, 0.06), emit_str=1.2)
mat_tongue = make_mat("WarmTongue", (0.92, 0.32, 0.38), rough=0.38, emit=(0.95, 0.38, 0.18), emit_str=0.4, coat=0.6)

# Room & Cozy Table Setup
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.02, 0.78)); dsk = bpy.context.active_object; dsk.scale = (2.6, 1.05, 0.08); dsk.data.materials.append(mat_desk)
bpy.ops.mesh.primitive_plane_add(size=6.5, location=(0, 1.35, 1.2), rotation=(math.pi/2, 0, 0)); wl = bpy.context.active_object; wl.data.materials.append(mat_wall)

# Colorful Blue Slushie Cup on table right in front of Subject!
bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.042, radius2=0.054, depth=0.145, location=(0.04, -0.10, 0.895))
cup = bpy.context.active_object; cup.data.materials.append(mat_cup)
bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=0.039, radius2=0.050, depth=0.118, location=(0.04, -0.10, 0.885))
slush = bpy.context.active_object; slush.data.materials.append(mat_slush)
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.0055, depth=0.22, location=(0.05, -0.10, 0.99), rotation=(0.12, -0.14, 0))
straw = bpy.context.active_object; straw.data.materials.append(mat_straw)


def add_area(name, loc, tgt_p, energy, size, col):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.size = size; ld.color = col
    lo = bpy.data.objects.new(name, ld); scn.collection.objects.link(lo); lo.location = loc
    lo.rotation_euler = (Vector(tgt_p) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


add_area("KeyLight", (-0.95, -1.15, 1.85), (0, 0.1, 1.10), 46.0, 1.0, (1.0, 0.94, 0.86))
add_area("CoolIceRim", (0.85, 0.60, 1.55), (0, 0.0, 1.05), 32.0, 0.9, (0.28, 0.84, 1.0))
add_area("MacroSpot", (MX - 0.18, MY - 0.35, ZC + 0.12), (MX, MY, ZC), 14.0, 0.35, (1.0, 0.96, 0.92))

# Build Detailed Cranial/Palate Anatomical Cutaway Model (kept hidden during wide open/close, revealed cleanly during macro Beat 1..5!)
macro_objs = []


def add_macro_part(obj, mat):
    obj.data.materials.append(mat)
    for p in obj.data.polygons: p.use_smooth = True
    macro_objs.append(obj)
    return obj


# Cranium semi-transparent shell + Frontal Brain Lobe (pain flashes orange!)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.095, segments=32, ring_count=20, location=(MX, MY, ZC + 0.02))
cranium = add_macro_part(bpy.context.active_object, mat_head_shell); cranium.scale = (1.0, 1.12, 1.18)

bpy.ops.mesh.primitive_uv_sphere_add(radius=0.056, segments=28, ring_count=18, location=(MX + 0.005, MY - 0.015, ZC + 0.055))
brain = add_macro_part(bpy.context.active_object, mat_pain_lobe); brain.scale = (1.1, 1.15, 0.82)

# Hard Palate Arch (roof of mouth) at ZC - 0.055
bpy.ops.mesh.primitive_cube_add(size=1, location=(MX + 0.015, MY - 0.025, ZC - 0.052))
palate = add_macro_part(bpy.context.active_object, mat_palate); palate.scale = (0.095, 0.082, 0.018)
subp = palate.modifiers.new("Sub", "SUBSURF"); subp.levels = 2; subp.render_levels = 2

# Upper Skull Bone Ridge
bpy.ops.mesh.primitive_torus_add(major_radius=0.058, minor_radius=0.010, location=(MX + 0.01, MY - 0.018, ZC + 0.015), rotation=(math.pi/2, 0, 0))
brow_bone = add_macro_part(bpy.context.active_object, mat_bone_cut)

# Palatine Artery Vessel Tube (constricts tight on cold, then SUDDENLY DILATION-SWELLS BRIGHT CRIMSON!)
curve_data = bpy.data.curves.new("ArteryCurve", type="CURVE"); curve_data.dimensions = "3D"; curve_data.bevel_depth = 0.0055
sp_a = curve_data.splines.new("NURBS")
pts_a = [(MX - 0.032, MY - 0.018, ZC - 0.038), (MX + 0.005, MY - 0.026, ZC - 0.034), (MX + 0.038, MY - 0.022, ZC - 0.038), (MX + 0.052, MY - 0.012, ZC - 0.025)]
sp_a.points.add(len(pts_a) - 1)
for idx_pt, pt in enumerate(pts_a): sp_a.points[idx_pt].co = (*pt, 1.0)
sp_a.use_endpoint_u = True
artery_obj = bpy.data.objects.new("PalatineArtery", curve_data); scn.collection.objects.link(artery_obj)
artery_obj.data.materials.append(mat_vessel); macro_objs.append(artery_obj)

# Animate artery dilation + crimson glow!
curve_data.bevel_depth = 0.0055; curve_data.keyframe_insert("bevel_depth", frame=1)
curve_data.bevel_depth = 0.0030; curve_data.keyframe_insert("bevel_depth", frame=F(f1_e))        # cold constriction
curve_data.bevel_depth = 0.0115; curve_data.keyframe_insert("bevel_depth", frame=F(f2_s + 0.7))  # sudden wide dilation!
curve_data.bevel_depth = 0.0105; curve_data.keyframe_insert("bevel_depth", frame=F(f4_e))
curve_data.bevel_depth = 0.0055; curve_data.keyframe_insert("bevel_depth", frame=F(f5_e))
key_emit(mat_vessel, 1, 0.5); key_emit(mat_vessel, F(f2_s + 0.6), 4.8); key_emit(mat_vessel, F(f5_e), 0.7)

# Trigeminal Nerve Trunk curving up from palate behind eye -> frontal brain lobe!
nerve_data = bpy.data.curves.new("NerveCurve", type="CURVE"); nerve_data.dimensions = "3D"; nerve_data.bevel_depth = 0.0042
sp_n = nerve_data.splines.new("BEZIER")
pts_n = [(MX + 0.012, MY - 0.024, ZC - 0.032), (MX - 0.012, MY - 0.028, ZC + 0.002), (MX - 0.005, MY - 0.024, ZC + 0.035), (MX + 0.015, MY - 0.018, ZC + 0.062)]
sp_n.bezier_points.add(len(pts_n) - 1)
for idx_pt, pt in enumerate(pts_n):
    bp = sp_n.bezier_points[idx_pt]; bp.co = pt; bp.handle_left_type = "AUTO"; bp.handle_right_type = "AUTO"
nerve_obj = bpy.data.objects.new("TrigeminalNerve", nerve_data); scn.collection.objects.link(nerve_obj)
nerve_obj.data.materials.append(mat_nerve); macro_objs.append(nerve_obj)

# Animated Cyan Electrical Action-Potential Pulses shooting along nerve path in Beat 3 & Beat 4!
for p_idx in range(3):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0075, location=pts_n[0])
    pulse = add_macro_part(bpy.context.active_object, mat_pulse)
    t_base = f3_s + p_idx * 0.65
    key_vis(pulse, 1, False); key_vis(pulse, F(t_base), True)
    for step_i, pt in enumerate(pts_n):
        pulse.location = pt; pulse.keyframe_insert("location", frame=F(t_base + step_i * 0.35))
    key_vis(pulse, F(t_base + 1.15), False)

key_emit(mat_pain_lobe, 1, 0.4); key_emit(mat_pain_lobe, F(f4_s + 0.2), 4.5); key_emit(mat_pain_lobe, F(f5_e), 0.5)

# Frost / Ice Particles hitting palate from below in Beat 1
for ci in range(8):
    ang = ci * 0.785
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.0055, subdivisions=1, location=(MX + 0.01 + math.cos(ang)*0.024, MY - 0.025 + math.sin(ang)*0.018, ZC - 0.088))
    ice = add_macro_part(bpy.context.active_object, mat_ice)
    key_vis(ice, 1, False); key_vis(ice, F(f1_s + 0.2), True)
    ice.location = (MX + 0.01 + math.cos(ang)*0.024, MY - 0.025 + math.sin(ang)*0.018, ZC - 0.095); ice.keyframe_insert("location", frame=F(f1_s + 0.2))
    ice.location = (MX + 0.01 + math.cos(ang)*0.015, MY - 0.025 + math.sin(ang)*0.012, ZC - 0.056); ice.keyframe_insert("location", frame=F(f1_e))
    key_vis(ice, F(f3_s), False)

# Warm Tongue pressing UP cleanly against roof of mouth in Beat 5!
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.036, segments=24, ring_count=14, location=(MX + 0.012, MY - 0.026, ZC - 0.095))
tongue = add_macro_part(bpy.context.active_object, mat_tongue); tongue.scale = (1.15, 0.95, 0.48)
tongue.location = (MX + 0.012, MY - 0.026, ZC - 0.102); tongue.keyframe_insert("location", frame=1)
tongue.location = (MX + 0.012, MY - 0.026, ZC - 0.102); tongue.keyframe_insert("location", frame=F(f5_s))
tongue.location = (MX + 0.012, MY - 0.026, ZC - 0.068); tongue.keyframe_insert("location", frame=F(f5_s + 0.9))
tongue.location = (MX + 0.012, MY - 0.026, ZC - 0.068); tongue.keyframe_insert("location", frame=F(f5_e))

# Hide all anatomical cutaway objects when MainCam is framed on Subject wide shot (Beat 0 & end of Beat 5) so they never clip beside his head!
for mo in macro_objs:
    key_vis(mo, 1, False)
    key_vis(mo, F(f1_s - 0.15), True)
    key_vis(mo, F(f5_e - 0.75), False)

# TRACK_TO Multi-Angle Camera: Cafe Subject + Cup -> Dive Into Palate Cutaway -> Pull Out To Forehead Relief!
cam_data = bpy.data.cameras.new("MainCam")
cam_obj = bpy.data.objects.new("MainCam", cam_data)
scn.collection.objects.link(cam_obj); scn.camera = cam_obj
tgt = bpy.data.objects.new("CamTarget", None); tgt.empty_display_type = "PLAIN_AXES"; scn.collection.objects.link(tgt)
trk = cam_obj.constraints.new(type="TRACK_TO"); trk.target = tgt; trk.track_axis = "TRACK_NEGATIVE_Z"; trk.up_axis = "UP_Y"
cam_data.dof.use_dof = True; cam_data.dof.focus_object = tgt; cam_data.dof.aperture_fstop = 2.8


def key_cam(sec, pos, target, lens=40.0):
    fr = F(sec)
    cam_obj.location = Vector(pos); cam_data.lens = lens; tgt.location = Vector(target)
    cam_obj.keyframe_insert("location", frame=fr); cam_data.keyframe_insert("lens", frame=fr); tgt.keyframe_insert("location", frame=fr)


OPEN_POS = (-0.18, -1.58, 1.38)
OPEN_TGT = (-0.02, 0.14, 1.12)
key_cam(0.0, OPEN_POS, OPEN_TGT, 38)
key_cam(f0_e - 0.2, (-0.10, -1.10, 1.28), (0.0, 0.10, 1.15), 42)
key_cam(f1_s + 0.3, (MX - 0.08, MY - 0.30, ZC - 0.04), (MX + 0.008, MY - 0.024, ZC - 0.042), 46)
key_cam(f2_e, (MX + 0.08, MY - 0.26, ZC - 0.02), (MX + 0.01, MY - 0.022, ZC - 0.032), 50)
key_cam(f3_e, (MX - 0.10, MY - 0.31, ZC + 0.02), (MX + 0.005, MY - 0.022, ZC + 0.018), 46)
key_cam(f4_e, (MX + 0.09, MY - 0.32, ZC + 0.05), (MX + 0.005, MY - 0.015, ZC + 0.045), 44)
key_cam(f5_s + 0.8, (MX - 0.05, MY - 0.27, ZC - 0.04), (MX + 0.01, MY - 0.024, ZC - 0.056), 46)
key_cam(f5_e - 0.5, OPEN_POS, OPEN_TGT, 38)
key_cam(f5_e, OPEN_POS, OPEN_TGT, 38)

os.makedirs(ARGS.out, exist_ok=True)
bpy.ops.file.pack_all()
blend_p = os.path.join(ARGS.out, "ep01_broken_bone.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_p)
print("SAVED ep05 brain freeze master ->", blend_p, TOTAL_FRAMES, "frames")
