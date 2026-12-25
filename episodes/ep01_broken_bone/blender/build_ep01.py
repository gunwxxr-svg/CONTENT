"""Episode 01 — How a Broken Bone Heals (REAL Blender 5.2.6 + MPFB2 Zack D Films Pipeline).

Builds the full Zack D story arc in ONE continuous 3D world:
  1. Lit modern orthopedic clinic room (walls, floor, exam table, overhead LED lights, X-ray lightbox)
  2. Two real MPFB2 humans (Patient seated on exam table + Doctor in white coat/gloves)
  3. Opening: patient holds injured arm (wincing) -> bone snap X-ray flash + shake -> doctor aligns -> cast wraps
  4. Camera DIVES INTO the patient's arm -> X-ray window opens -> microscopic fracture healing cutaway
     (blood pool/clot -> cyan-outlined immune cells clearing debris -> golden collagen -> blue cartilage ->
      mineral osteoblasts sweeping left-to-right into solid ivory bone)
  5. Camera PULLS BACK OUT to the clinic room -> cast splits & lifts off -> patient smiles & flexes healed arm!

Usage:
  blender -b --python-exit-code 1 --python episodes/ep01_broken_bone/blender/build_ep01.py -- \
    --timing out/ep01/audio/timing.json --mode stills --out out/ep01/stills
"""
import argparse
import glob
import json
import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

# ---------------------------------------------------------------------------
# Parse CLI args after `--`
# ---------------------------------------------------------------------------
def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--timing", required=True)
    p.add_argument("--mode", choices=("stills", "video", "blend_only"), default="stills")
    p.add_argument("--out", default="out/ep01/renders")
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--res-x", type=int, default=540)
    p.add_argument("--res-y", type=int, default=960)
    p.add_argument("--samples", type=int, default=24)
    return p.parse_args(argv)

ARGS = parse_args()
TIMING = json.load(open(ARGS.timing, "r", encoding="utf-8"))
SEGS = TIMING["segments"]
DUR = float(TIMING["duration"])
FPS = ARGS.fps
TOTAL_FRAMES = max(24, int(round(DUR * FPS)))

def F(sec):
    return max(1, min(TOTAL_FRAMES, int(round(sec * FPS)) + 1))

def seg_range(idx):
    s = SEGS[idx]
    return float(s["start"]), float(s["end"])

# ---------------------------------------------------------------------------
# Import MPFB2 cleanly (supports user_default on Linux CI and blender_org)
# ---------------------------------------------------------------------------
MPFB_MOD = None
for mod_name in ("bl_ext.user_default.mpfb", "bl_ext.blender_org.mpfb", "mpfb"):
    try:
        MPFB_MOD = __import__(mod_name, fromlist=["services"])
        MPFB_NAME = mod_name
        print(f"[MPFB] Loaded {mod_name}", flush=True)
        break
    except Exception:
        pass

if MPFB_MOD is None:
    print("[MPFB] WARNING: MPFB module not found! Checking enabled addons...", flush=True)
    print([k for k in bpy.context.preferences.addons.keys()], flush=True)

def mpfb_data_dir():
    ver = f"{bpy.app.version[0]}.{bpy.app.version[1]}"
    candidates = [
        os.path.expanduser(f"~/.config/blender/{ver}/extensions/user_default/mpfb/data"),
        os.path.expanduser(f"~/.config/blender/{ver}/extensions/blender_org/mpfb/data"),
    ]
    for c in candidates:
        if os.path.isdir(c):
            return c
    return candidates[0]

def find_mh_asset(subdir, keywords):
    """Auto-discover a real .mhclo/.mhmat inside MPFB data matching any keyword."""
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

# ---------------------------------------------------------------------------
# Clear scene & configure Blender 5.2 render engine (EEVEE software GL fast!)
# ---------------------------------------------------------------------------
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for me in list(bpy.data.meshes):
    bpy.data.meshes.remove(me, do_unlink=True)
for mat in list(bpy.data.materials):
    bpy.data.materials.remove(mat, do_unlink=True)

scn = bpy.context.scene
scn.frame_start = 1
scn.frame_end = TOTAL_FRAMES
scn.render.fps = FPS
scn.render.resolution_x = ARGS.res_x
scn.render.resolution_y = ARGS.res_y
scn.render.resolution_percentage = 100
scn.render.image_settings.file_format = "PNG"

# Prefer EEVEE Next/5.2 on CPU (fast + clean glow + soft shadows); fallback to Cycles CPU if unavailable
eevee_ok = False
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scn.render.engine = eng
        eevee_ok = True
        print(f"[RENDER] Engine = {eng}", flush=True)
        break
    except Exception:
        pass
if not eevee_ok:
    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.cycles.samples = ARGS.samples
    scn.cycles.use_denoising = False
    print("[RENDER] Engine = CYCLES (CPU)", flush=True)

if hasattr(scn, "eevee"):
    if hasattr(scn.eevee, "taa_render_samples"):
        scn.eevee.taa_render_samples = ARGS.samples
    if hasattr(scn.eevee, "use_shadows"):
        scn.eevee.use_shadows = True

# Color management (AgX / Filmic gives Zack D crisp dynamic range)
try:
    scn.view_settings.view_transform = "AgX"
except Exception:
    scn.view_settings.view_transform = "Filmic"
scn.view_settings.exposure = 0.0

# Soft blue-white ambient clinic world
world = bpy.data.worlds.new("ClinicWorld")
scn.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.14, 0.22, 0.34, 1.0)
    bg.inputs[1].default_value = 0.7

# ---------------------------------------------------------------------------
# Material & Keyframe helpers (Blender 5.2 slotted-action safe!)
# ---------------------------------------------------------------------------
def make_mat(name, color, rough=0.5, metallic=0.0, emission=None, em_strength=0.0, alpha=1.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_strength
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
    return m

def make_xray_mat(name, color=(0.25, 0.78, 1.0), base_alpha=0.18, rim_alpha=0.72):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    n = nt.nodes.new
    out = n("ShaderNodeOutputMaterial")
    mix = n("ShaderNodeMixShader")
    tr = n("ShaderNodeBsdfTransparent")
    em = n("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = 2.0
    lw = n("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    mr = n("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = base_alpha
    mr.inputs["To Max"].default_value = rim_alpha
    mul = n("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 1.0
    mul.name = "AlphaScale"
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    return m

def key_alpha(mat, frame, val):
    node = mat.node_tree.nodes.get("AlphaScale")
    if node:
        node.inputs[1].default_value = val
        node.inputs[1].keyframe_insert("default_value", frame=frame)
        return
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf:
        bsdf.inputs["Alpha"].default_value = val
        bsdf.inputs["Alpha"].keyframe_insert("default_value", frame=frame)

def kf(obj, attr, val, frame):
    setattr(obj, attr, val)
    obj.keyframe_insert(attr, frame=frame)

def key_vis(obj, frame, visible):
    obj.hide_render = not visible
    obj.hide_viewport = not visible
    obj.keyframe_insert("hide_render", frame=frame)
    obj.keyframe_insert("hide_viewport", frame=frame)

def add_box(name, loc, size, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    o.data.materials.append(mat)
    return o

def add_area(name, loc, target, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scn.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return lo

# ---------------------------------------------------------------------------
# Procedural Bone & X-ray Texture Helpers
# ---------------------------------------------------------------------------
def make_bone_mat():
    m = bpy.data.materials.new("CorticalBone")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.44
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.25
        bsdf.inputs["Subsurface Scale"].default_value = 0.015
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.76, 0.68, 0.54, 1.0)
    ramp.color_ramp.elements[1].color = (0.94, 0.89, 0.78, 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def make_xray_poster_mat():
    """Creates a crisp glowing medical X-ray lightbox wall image procedurally via numpy."""
    import numpy as np
    w, h = 512, 512
    img_arr = np.zeros((h, w, 4), dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx - w / 2) / (w / 2)
    ny = (yy - h / 2) / (h / 2)
    # Dark cyan X-ray plate background + vignette
    vign = np.clip(1.0 - 0.55 * (nx * nx + ny * ny), 0.15, 1.0)
    img_arr[:, :, 0] = 0.03 * vign
    img_arr[:, :, 1] = 0.16 * vign
    img_arr[:, :, 2] = 0.25 * vign
    img_arr[:, :, 3] = 1.0
    # Draw forearm silhouette + glowing fractured bone silhouette
    arm_mask = (np.abs(nx) < 0.24) & (np.abs(ny) < 0.82)
    img_arr[arm_mask, 1] += 0.12
    img_arr[arm_mask, 2] += 0.16
    top_bone = (np.abs(nx - 0.025) < 0.06) & (ny > 0.06) & (ny < 0.72)
    bot_bone = (np.abs(nx + 0.02) < 0.06) & (ny < -0.04) & (ny > -0.72)
    ulna = (np.abs(nx + 0.11) < 0.032) & (np.abs(ny) < 0.68)
    for msk, bright in ((top_bone, 0.85), (bot_bone, 0.85), (ulna, 0.62)):
        img_arr[msk, 0] = bright * 0.72
        img_arr[msk, 1] = bright * 0.94
        img_arr[msk, 2] = bright
    # Red glowing fracture highlight ring
    ring = np.abs(np.sqrt(nx * nx + (ny - 0.01) ** 2) - 0.16) < 0.016
    img_arr[ring, 0] = 1.0
    img_arr[ring, 1] = 0.25
    img_arr[ring, 2] = 0.22

    img = bpy.data.images.new("XRayPoster", width=w, height=h)
    img.pixels.foreach_set(img_arr.ravel())
    img.pack()

    m = bpy.data.materials.new("XRayLightbox")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 2.8
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m

# ---------------------------------------------------------------------------
# 1. Build Modern Orthopedic Clinic Room
# ---------------------------------------------------------------------------
floor_mat = make_mat("ClinicFloor", (0.68, 0.72, 0.76), rough=0.32, coat=0.35)
wall_mat = make_mat("ClinicWall", (0.76, 0.84, 0.90), rough=0.78)
trim_mat = make_mat("ClinicTrim", (0.18, 0.36, 0.52), rough=0.45)
metal_mat = make_mat("Steel", (0.72, 0.75, 0.78), rough=0.25, metallic=0.92)
bed_mat = make_mat("ExamBedPad", (0.12, 0.38, 0.62), rough=0.48)
paper_mat = make_mat("ExamPaper", (0.94, 0.96, 0.97), rough=0.85)
cabinet_mat = make_mat("Cabinet", (0.86, 0.89, 0.92), rough=0.4)

add_box("Floor", (0, 0, -0.05), (9.0, 9.0, 0.1), floor_mat)
add_box("Ceiling", (0, 0, 3.25), (9.0, 9.0, 0.1), make_mat("Ceil", (0.92, 0.94, 0.96), rough=0.85))
add_box("BackWall", (0, 2.35, 1.6), (9.0, 0.15, 3.3), wall_mat)
add_box("BackStripe", (0, 2.26, 0.95), (9.0, 0.04, 0.12), trim_mat)
add_box("LeftWall", (-3.8, 0, 1.6), (0.15, 9.0, 3.3), wall_mat)
add_box("RightWall", (3.8, 0, 1.6), (0.15, 9.0, 3.3), wall_mat)

# Exam table (patient sits facing -Y toward camera)
add_box("ExamTableBase", (0.0, 0.35, 0.25), (1.35, 0.62, 0.50), metal_mat)
add_box("ExamTablePad", (0.0, 0.35, 0.58), (1.75, 0.78, 0.16), bed_mat)
add_box("ExamTablePaper", (0.0, 0.35, 0.665), (1.65, 0.68, 0.015), paper_mat)

# Clinic cabinet + glowing X-ray lightbox mounted on back wall behind patient & doctor
add_box("CabinetBody", (-1.55, 1.98, 0.45), (1.2, 0.55, 0.90), cabinet_mat)
add_box("CabinetTop", (-1.55, 1.96, 0.92), (1.28, 0.62, 0.05), trim_mat)
add_box("XRayFrame", (0.95, 2.23, 1.72), (1.05, 0.06, 1.05), metal_mat)
add_box("XRayScreen", (0.95, 2.19, 1.72), (0.92, 0.02, 0.92), make_xray_poster_mat())

# Ceiling LED panel
led_mat = make_mat("CeilingLED", (1, 1, 1), emission=(0.94, 0.97, 1.0), em_strength=4.0)
add_box("LED_Main", (0.0, 0.0, 3.16), (2.2, 0.75, 0.04), led_mat)

# Crisp Zack D 3-point clinic lighting
add_area("KeyLight", (-2.2, -2.4, 2.7), (0.0, 0.2, 1.15), 240.0, 1.8, (1.0, 0.95, 0.88))
add_area("RimLight", (2.4, 1.3, 2.2), (0.0, 0.2, 1.15), 170.0, 1.4, (0.62, 0.84, 1.0))
add_area("FillLight", (1.8, -2.6, 1.5), (0.0, 0.2, 1.1), 75.0, 2.2, (0.86, 0.92, 1.0))

# ---------------------------------------------------------------------------
# 2. Build REAL MPFB2 Humans (Patient & Doctor)
# ---------------------------------------------------------------------------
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
            mix = m.node_tree.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 0.85
            mix.inputs["B"].default_value = (*col, 1.0)
            m.node_tree.links.new(src, mix.inputs["A"])
            m.node_tree.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.82

def build_mpfb_human(name, gender, age, weight, skin_kws, hair_kws, shirt_col, pants_col, hair_col):
    hs_mod = __import__(f"{MPFB_NAME}.services.humanservice", fromlist=["HumanService"])
    HumanService = hs_mod.HumanService
    info = HumanService._create_default_human_info_dict()
    info["phenotype"].update(gender=gender, age=age, weight=weight, muscle=0.55, height=0.5)
    info["name"] = name
    info["rig"] = "game_engine"

    # Discover verified assets inside cached packs
    skin = find_mh_asset("skins", skin_kws)
    hair = find_mh_asset("hair", hair_kws)
    eyes = find_mh_asset("eyes", ["low-poly", "high-poly"])
    brows = find_mh_asset("eyebrows", ["eyebrow001", "eyebrow"])
    lashes = find_mh_asset("eyelashes", ["eyelashes01", "eyelash"])
    teeth = find_mh_asset("teeth", ["teeth_base", "teeth"])
    shirt = find_mh_asset("clothes", ["shirt", "tshirt", "t-shirt", "male_casualsuit", "top"])
    pants = find_mh_asset("clothes", ["pants", "jeans", "trouser", "short"])
    shoes = find_mh_asset("clothes", ["shoes", "sneaker", "boot"])

    if eyes: info["eyes"] = eyes
    if brows: info["eyebrows"] = brows
    if lashes: info["eyelashes"] = lashes
    if teeth: info["teeth"] = teeth
    if hair: info["hair"] = hair
    if skin: info["skin_mhmat"] = skin
    info["skin_material_type"] = "ENHANCED_SSS"
    clothes = [c for c in (shirt, pants, shoes) if c]
    # Deduplicate preserving order
    info["clothes"] = list(dict.fromkeys(clothes))
    print(f"[MPFB] Building {name}: skin={skin} hair={hair} clothes={info['clothes']}", flush=True)

    settings = HumanService.get_default_deserialization_settings()
    settings["subdiv_levels"] = 0
    body = HumanService.deserialize_from_dict(info, settings)
    rig = body.parent
    rig.name = f"{name}_Rig"
    body.name = f"{name}_Body"

    for ch in [o for o in bpy.data.objects if o.parent == rig and o is not body]:
        nl = ch.name.lower()
        if hair and os.path.basename(hair).split(".")[0].lower() in nl:
            tint_clothes(ch, hair_col)
        elif shirt and os.path.basename(shirt).split(".")[0].lower() in nl:
            tint_clothes(ch, shirt_col)
        elif pants and os.path.basename(pants).split(".")[0].lower() in nl:
            tint_clothes(ch, pants_col)
    return rig, body

def pose_bone(rig, bone_name, euler_deg, frame):
    pb = rig.pose.bones.get(bone_name)
    if not pb:
        return
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = tuple(math.radians(a) for a in euler_deg)
    pb.keyframe_insert("rotation_euler", frame=frame)

patient_rig, patient_body = build_mpfb_human(
    "Patient", gender=1.0, age=0.35, weight=0.48,
    skin_kws=["young_caucasian_male", "caucasian_male", "male"],
    hair_kws=["short02", "short01", "short"],
    shirt_col=(0.88, 0.24, 0.20),   # Zack D signature red tee cameo!
    pants_col=(0.14, 0.22, 0.36),
    hair_col=(0.14, 0.08, 0.04),
)
# Patient seated cleanly on exam table facing camera (-Y)
patient_rig.location = (-0.18, 0.22, 0.08)
patient_rig.rotation_euler = (0, 0, math.radians(-10))

doctor_rig, doctor_body = build_mpfb_human(
    "Doctor", gender=1.0, age=0.68, weight=0.52,
    skin_kws=["middleage_caucasian_male", "old_caucasian_male", "male"],
    hair_kws=["short03", "short04", "short"],
    shirt_col=(0.94, 0.96, 0.99),   # crisp white doctor coat
    pants_col=(0.10, 0.14, 0.20),
    hair_col=(0.45, 0.45, 0.46),
)
# Doctor standing to patient's left (camera right), angled toward patient's forearm
doctor_rig.location = (0.72, -0.05, 0.0)
doctor_rig.rotation_euler = (0, 0, math.radians(52))

# Blue surgical glove overlay tint on doctor hands (clean visual cue)
f0_s, f0_e = seg_range(0)
f1_s, f1_e = seg_range(1)
f2_s, f2_e = seg_range(2)
f3_s, f3_e = seg_range(3)
f4_s, f4_e = seg_range(4)
f5_s, f5_e = seg_range(5)

# Key Patient seated posture + holding right forearm forward + happy flexed payoff at Week 6!
for fr in (1, F(f1_e), F(f5_s)):
    pose_bone(patient_rig, "thigh_l", (-72, 0, 0), fr)
    pose_bone(patient_rig, "thigh_r", (-72, 0, 0), fr)
    pose_bone(patient_rig, "calf_l", (76, 0, 0), fr)
    pose_bone(patient_rig, "calf_r", (76, 0, 0), fr)

# Right arm held out toward center/camera (injured -> casted -> healed flex!)
pose_bone(patient_rig, "upperarm_r", (-45, 18, -18), 1)
pose_bone(patient_rig, "lowerarm_r", (-58, 0, -25), 1)
pose_bone(patient_rig, "head", (-6, 0, -8), 1)           # wincing down at injured arm
pose_bone(patient_rig, "upperarm_l", (-22, -10, 12), 1)
pose_bone(patient_rig, "lowerarm_l", (-45, 0, 15), 1)

# Hold arm steady inside cast during healing
pose_bone(patient_rig, "upperarm_r", (-48, 16, -15), F(f0_e))
pose_bone(patient_rig, "lowerarm_r", (-62, 0, -20), F(f0_e))
pose_bone(patient_rig, "head", (0, 0, -5), F(f1_s + 0.6))

# Week 6 Payoff: Patient raises & flexes healed forearm happily, looking toward camera!
f_flex_a = F(f5_s + (f5_e - f5_s) * 0.48)
f_flex_b = F(f5_s + (f5_e - f5_s) * 0.78)
pose_bone(patient_rig, "upperarm_r", (-55, 22, -12), f_flex_a)
pose_bone(patient_rig, "lowerarm_r", (-42, 0, -10), f_flex_a)
pose_bone(patient_rig, "upperarm_r", (-72, 18, -18), f_flex_b)
pose_bone(patient_rig, "lowerarm_r", (-98, 0, -12), f_flex_b)
pose_bone(patient_rig, "head", (6, 0, 4), f_flex_b)

# Doctor reaches in to align arm & wrap cast (Beat 0), steps back & nods happily at Week 6!
pose_bone(doctor_rig, "upperarm_l", (-35, 10, 10), 1)
pose_bone(doctor_rig, "lowerarm_l", (-45, 0, 0), 1)
pose_bone(doctor_rig, "upperarm_r", (-35, -10, -10), 1)
pose_bone(doctor_rig, "lowerarm_r", (-45, 0, 0), 1)
pose_bone(doctor_rig, "upperarm_l", (-62, 12, 18), F(f0_s + 1.5))
pose_bone(doctor_rig, "lowerarm_l", (-38, 0, 8), F(f0_s + 1.5))
pose_bone(doctor_rig, "upperarm_r", (-62, -12, -18), F(f0_s + 1.5))
pose_bone(doctor_rig, "lowerarm_r", (-38, 0, -8), F(f0_s + 1.5))
pose_bone(doctor_rig, "spine_02", (14, 0, 0), F(f0_s + 1.5))
# Doctor stands upright & pleased during Week 6 payoff
pose_bone(doctor_rig, "spine_02", (0, 0, 0), F(f5_s + 0.5))
pose_bone(doctor_rig, "upperarm_l", (-12, 0, 14), F(f5_s + 1.0))
pose_bone(doctor_rig, "lowerarm_l", (-18, 0, 0), F(f5_s + 1.0))
pose_bone(doctor_rig, "upperarm_r", (-28, 0, -16), f_flex_b)
pose_bone(doctor_rig, "lowerarm_r", (-65, 0, 0), f_flex_b)
pose_bone(doctor_rig, "head", (-6, 0, 10), f_flex_a)
pose_bone(doctor_rig, "head", (4, 0, 10), f_flex_b)

# ---------------------------------------------------------------------------
# 3. Hero Forearm Cutaway + Plaster Cast + Bone Healing Assembly
#    Anchored right in front of patient's right forearm area!
# ---------------------------------------------------------------------------
HERO_POS = Vector((0.06, -0.18, 1.02))
hero_root = bpy.data.objects.new("HeroBoneRoot", None)
scn.collection.objects.link(hero_root)
hero_root.location = HERO_POS
hero_root.rotation_euler = (0.0, 0.0, math.radians(-8))

def link_hero(obj):
    obj.parent = hero_root
    return obj

bone_mat = make_bone_mat()
marrow_mat = make_mat("BoneMarrow", (0.55, 0.06, 0.08), rough=0.55, emission=(0.45, 0.04, 0.05), em_strength=0.45)
snap_glow_mat = make_mat("SnapGlow", (1.0, 0.14, 0.10), emission=(1.0, 0.18, 0.12), em_strength=6.5, alpha=0.0)
cast_mat = make_mat("PlasterCast", (0.93, 0.95, 0.97), rough=0.92, alpha=1.0)
xray_sleeve_mat = make_xray_mat("XRayArmSleeve", (0.28, 0.80, 1.0), base_alpha=0.14, rim_alpha=0.68)
blood_mat = make_mat("BloodClot", (0.52, 0.02, 0.04), rough=0.14, coat=0.9, emission=(0.35, 0.01, 0.02), em_strength=0.5)
debris_mat = make_mat("NecroticDebris", (0.22, 0.14, 0.12), rough=0.88)
immune_mat = make_mat("ImmuneCell", (0.72, 0.97, 1.0), rough=0.2, emission=(0.15, 0.85, 1.0), em_strength=5.5)
collagen_mat = make_mat("CollagenFiber", (1.0, 0.78, 0.34), rough=0.45, emission=(0.95, 0.62, 0.15), em_strength=1.2)
cartilage_mat = make_mat("CartilageBridge", (0.48, 0.84, 1.0), rough=0.35, emission=(0.32, 0.74, 1.0), em_strength=0.9, alpha=0.0)
mineral_mat = make_mat("OsteoblastMineral", (1.0, 0.84, 0.35), rough=0.25, metallic=0.35, emission=(1.0, 0.72, 0.18), em_strength=3.8)
heal_aura_mat = make_mat("HealedAura", (0.22, 1.0, 0.56), emission=(0.22, 1.0, 0.56), em_strength=3.2, alpha=0.0)

def make_bone_half(name, side):
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.042, depth=0.34, location=(side * 0.175, 0, 0), rotation=(0, math.pi / 2, 0))
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(bone_mat)
    # Flare joint end slightly for realistic silhouette
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for v in bm.verts:
        # In local cylinder coords, z goes -0.17..+0.17
        u = (v.co.z + 0.17) / 0.34
        end_k = u if side > 0 else (1.0 - u)
        if end_k > 0.72:
            flare = 1.0 + 0.48 * ((end_k - 0.72) / 0.28)
            v.co.x *= flare
            v.co.y *= flare
    bm.to_mesh(o.data)
    bm.free()
    bpy.ops.object.shade_smooth()
    # Marrow cap inside fracture face
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.028, depth=0.015, location=(side * 0.012, 0, 0), rotation=(0, math.pi / 2, 0))
    marrow = bpy.context.active_object
    marrow.name = f"{name}_Marrow"
    marrow.data.materials.append(marrow_mat)
    marrow.parent = o
    return link_hero(o)

bone_L = make_bone_half("Radius_L", -1)
bone_R = make_bone_half("Radius_R", 1)

# Ulna underneath for anatomical richness
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.022, depth=0.66, location=(0, -0.02, -0.068), rotation=(0, math.pi / 2, 0))
ulna = link_hero(bpy.context.active_object)
ulna.name = "Ulna"
ulna.data.materials.append(bone_mat)

# Glowing fracture snap ring
bpy.ops.mesh.primitive_torus_add(major_radius=0.056, minor_radius=0.008, location=(0, 0, 0), rotation=(0, math.pi / 2, 0))
snap_ring = link_hero(bpy.context.active_object)
snap_ring.name = "SnapRing"
snap_ring.data.materials.append(snap_glow_mat)

# Translucent X-ray cutaway sleeve (on patient's arm during dive-in!)
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.115, depth=0.62, location=(0, 0, 0), rotation=(0, math.pi / 2, 0))
xray_sleeve = link_hero(bpy.context.active_object)
xray_sleeve.name = "XRaySleeve"
xray_sleeve.data.materials.append(xray_sleeve_mat)

# Molded split plaster cast (top + bottom halves for Week 6 lift-off!)
def make_cast_half(name, upper=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.128, depth=0.44, location=(0, 0, 0), rotation=(0, math.pi / 2, 0))
    o = bpy.context.active_object
    o.name = name
    bm = bmesh.new()
    bm.from_mesh(o.data)
    del_verts = [v for v in bm.verts if (v.co.y < -0.005 if upper else v.co.y > 0.005)]
    bmesh.ops.delete(bm, geom=del_verts, context="VERTS")
    bm.to_mesh(o.data)
    bm.free()
    sol = o.modifiers.new("Solid", "SOLIDIFY")
    sol.thickness = 0.018
    o.data.materials.append(cast_mat)
    bpy.ops.object.shade_smooth()
    return link_hero(o)

cast_top = make_cast_half("CastTop", True)
cast_bot = make_cast_half("CastBot", False)

# Blood clot spheres inside fracture gap
rng = random.Random(42)
blood_objs = []
for i in range(26):
    r = rng.uniform(0.014, 0.028)
    ang = (i / 26) * math.tau + rng.uniform(-0.2, 0.2)
    rad = rng.uniform(0.008, 0.048)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=r,
                                         location=(rng.uniform(-0.03, 0.03), math.cos(ang) * rad, math.sin(ang) * rad))
    b = link_hero(bpy.context.active_object)
    b.name = f"Blood_{i}"
    b.data.materials.append(blood_mat)
    blood_objs.append(b)

# Necrotic damaged tissue shards
debris_objs = []
for i in range(12):
    ang = rng.uniform(0, math.tau)
    rad = rng.uniform(0.028, 0.056)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(0.010, 0.018),
                                          location=(rng.uniform(-0.035, 0.035), math.cos(ang) * rad, math.sin(ang) * rad))
    d = link_hero(bpy.context.active_object)
    d.name = f"Debris_{i}"
    d.data.materials.append(debris_mat)
    debris_objs.append(d)

# Glowing cyan immune cells (macrophages)
immune_objs = []
for i in range(12):
    ang = (i / 12) * math.tau
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.016,
                                          location=(rng.uniform(-0.08, 0.08), math.cos(ang) * 0.095, math.sin(ang) * 0.095))
    im = link_hero(bpy.context.active_object)
    im.name = f"Immune_{i}"
    im.data.materials.append(immune_mat)
    immune_objs.append((im, ang, rng.uniform(-0.05, 0.05)))

# Golden collagen fiber strands bridging the fracture
collagen_objs = []
for i in range(14):
    ang = (i / 14) * math.tau
    r = rng.uniform(0.036, 0.054)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.0045, depth=0.14,
                                        location=(0, math.cos(ang) * r, math.sin(ang) * r),
                                        rotation=(0, math.pi / 2, rng.uniform(-0.14, 0.14)))
    cf = link_hero(bpy.context.active_object)
    cf.name = f"Collagen_{i}"
    cf.data.materials.append(collagen_mat)
    collagen_objs.append(cf)

# Soft cartilage callus cuff -> morphs visually into solid bone!
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.068, location=(0, 0, 0))
callus = link_hero(bpy.context.active_object)
callus.name = "CartilageCallus"
callus.scale = (1.55, 0.92, 0.92)
callus.data.materials.append(cartilage_mat)
bpy.ops.object.shade_smooth()

# Solidified bone bridge replacement
bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.048, depth=0.16, location=(0, 0, 0), rotation=(0, math.pi / 2, 0))
healed_bridge = link_hero(bpy.context.active_object)
healed_bridge.name = "HealedBridge"
healed_bridge.data.materials.append(bone_mat)
bpy.ops.object.shade_smooth()

# Osteoblast mineral crystals rushing into the soft bridge
mineral_objs = []
for i in range(28):
    ang = rng.uniform(0, math.tau)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.011,
                                          location=(rng.uniform(-0.11, 0.11), math.cos(ang) * 0.12, math.sin(ang) * 0.12))
    mn = link_hero(bpy.context.active_object)
    mn.name = f"Mineral_{i}"
    mn.data.materials.append(mineral_mat)
    mineral_objs.append((mn, ang, rng.uniform(-0.08, 0.08)))

# Week 6 green healed glow cuff
bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.066, depth=0.22, location=(0, 0, 0), rotation=(0, math.pi / 2, 0))
heal_aura = link_hero(bpy.context.active_object)
heal_aura.name = "HealAura"
heal_aura.data.materials.append(heal_aura_mat)

# ---------------------------------------------------------------------------
# 4. Animate Hero Cutaway Timeline (Synced to EXACT Fish Audio timing.json!)
# ---------------------------------------------------------------------------
# Bone fracture snap -> doctor aligns -> fuse!
bone_L.location = (-0.175, 0, 0); bone_L.keyframe_insert("location", frame=1)
bone_R.location = (0.175, 0, 0); bone_R.keyframe_insert("location", frame=1)
bone_L.location = (-0.215, -0.025, 0); bone_L.rotation_euler = (0, 0.18, 0)
bone_L.keyframe_insert("location", frame=F(0.45)); bone_L.keyframe_insert("rotation_euler", frame=F(0.45))
bone_R.location = (0.215, 0.025, 0); bone_R.rotation_euler = (0, -0.18, 0)
bone_R.keyframe_insert("location", frame=F(0.45)); bone_R.keyframe_insert("rotation_euler", frame=F(0.45))
# Doctor aligns ends back cleanly
for b, tx in ((bone_L, -0.178), (bone_R, 0.178)):
    b.location = (tx, 0, 0); b.rotation_euler = (0, 0, 0)
    b.keyframe_insert("location", frame=F(f0_s + 2.2))
    b.keyframe_insert("rotation_euler", frame=F(f0_s + 2.2))

# Red snap glow flash
key_alpha(snap_glow_mat, 1, 0.0)
key_alpha(snap_glow_mat, F(0.35), 1.0)
key_alpha(snap_glow_mat, F(1.4), 0.0)
key_vis(snap_ring, 1, True)
key_vis(snap_ring, F(1.6), False)

# X-ray cutaway sleeve visible from Beat 0 snap -> Beat 5 pull-out
key_vis(xray_sleeve, 1, False)
key_vis(xray_sleeve, F(0.15), True)
key_vis(xray_sleeve, F(f5_e - 0.6), False)
key_alpha(xray_sleeve_mat, F(0.15), 0.9)
key_alpha(xray_sleeve_mat, F(f1_s + 1.0), 0.55)
key_alpha(xray_sleeve_mat, F(f5_s + 0.8), 0.0)

# Cast appears at end of Beat 0 -> hides cleanly inside macro cutaway -> reappears & lifts off at Beat 5!
for c_obj in (cast_top, cast_bot):
    key_vis(c_obj, 1, False)
    key_vis(c_obj, F(f0_s + 3.0), True)
    key_vis(c_obj, F(f1_s + 2.4), False)
    key_vis(c_obj, F(f5_s), True)
    key_vis(c_obj, F(f5_s + 3.2), False)
cast_top.location = (0, 0, 0); cast_top.keyframe_insert("location", frame=F(f5_s + 0.6))
cast_top.location = (0, 0, 0.42); cast_top.keyframe_insert("location", frame=F(f5_s + 3.0))
cast_bot.location = (0, 0, 0); cast_bot.keyframe_insert("location", frame=F(f5_s + 0.6))
cast_bot.location = (0, 0, -0.42); cast_bot.keyframe_insert("location", frame=F(f5_s + 3.0))

# Blood clot visibility (Beat 2 -> early Beat 3)
for b in blood_objs:
    key_vis(b, 1, False)
    key_vis(b, F(f2_s), True)
    key_vis(b, F(f3_s + 2.2), False)

# Necrotic debris shrinks as immune cells clear (Beat 2)
for d in debris_objs:
    key_vis(d, 1, False)
    key_vis(d, F(f2_s), True)
    d.scale = (1, 1, 1); d.keyframe_insert("scale", frame=F(f2_s + 1.5))
    d.scale = (0.01, 0.01, 0.01); d.keyframe_insert("scale", frame=F(f2_e - 0.2))
    key_vis(d, F(f2_e), False)

# Immune cells swarm inward (Beat 2)
for im, ang, xoff in immune_objs:
    key_vis(im, 1, False)
    key_vis(im, F(f2_s + 1.4), True)
    im.location = (xoff, math.cos(ang) * 0.14, math.sin(ang) * 0.14)
    im.keyframe_insert("location", frame=F(f2_s + 1.4))
    im.location = (xoff * 0.4, math.cos(ang + 1.4) * 0.048, math.sin(ang + 1.4) * 0.048)
    im.keyframe_insert("location", frame=F(f2_e))
    key_vis(im, F(f3_s + 1.0), False)

# Collagen fibers weave across gap (Beat 3)
for cf in collagen_objs:
    key_vis(cf, 1, False)
    key_vis(cf, F(f3_s), True)
    cf.scale = (1, 1, 0.05); cf.keyframe_insert("scale", frame=F(f3_s))
    cf.scale = (1, 1, 1.0); cf.keyframe_insert("scale", frame=F(f3_s + 2.2))
    key_vis(cf, F(f4_s + 2.5), False)

# Soft blue cartilage bridge -> morphs into solid healed ivory bridge (Beats 3-4)
key_vis(callus, 1, False)
key_vis(callus, F(f3_s + 1.4), True)
key_alpha(cartilage_mat, F(f3_s + 1.4), 0.72)
key_alpha(cartilage_mat, F(f4_s + 3.8), 0.0)
key_vis(callus, F(f4_e), False)

key_vis(healed_bridge, 1, False)
key_vis(healed_bridge, F(f4_s + 1.2), True)
healed_bridge.scale = (0.05, 1, 1); healed_bridge.keyframe_insert("scale", frame=F(f4_s + 1.2))
healed_bridge.scale = (1.0, 1, 1); healed_bridge.keyframe_insert("scale", frame=F(f4_e - 0.5))

# Golden osteoblast mineral crystals rush in (Beat 4)
for mn, ang, xoff in mineral_objs:
    key_vis(mn, 1, False)
    key_vis(mn, F(f4_s), True)
    mn.location = (xoff, math.cos(ang) * 0.14, math.sin(ang) * 0.14)
    mn.keyframe_insert("location", frame=F(f4_s))
    mn.location = (xoff * 0.45, math.cos(ang + 1.8) * 0.044, math.sin(ang + 1.8) * 0.044)
    mn.keyframe_insert("location", frame=F(f4_e - 0.3))
    key_vis(mn, F(f4_e + 0.1), False)

# Week 6 green healed glow cuff
key_vis(heal_aura, 1, False)
key_vis(heal_aura, F(f5_s + 1.2), True)
key_alpha(heal_aura_mat, F(f5_s + 1.2), 0.0)
key_alpha(heal_aura_mat, F(f5_s + 2.2), 0.45)
key_alpha(heal_aura_mat, F(f5_e), 0.0)

# ---------------------------------------------------------------------------
# 5. TRUE Zack D Camera Journey:
#    CLINIC ROOM -> DIVE INTO ARM -> INSIDE BONE -> PULL BACK OUT -> CHARACTER PAYOFF!
# ---------------------------------------------------------------------------
cam_data = bpy.data.cameras.new("MainCam")
cam_data.lens = 36.0
cam_obj = bpy.data.objects.new("MainCam", cam_data)
scn.collection.objects.link(cam_obj)
scn.camera = cam_obj

def key_cam(sec, pos, target, lens=36.0):
    fr = F(sec)
    cam_obj.location = Vector(pos)
    cam_obj.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = lens
    cam_obj.keyframe_insert("location", frame=fr)
    cam_obj.keyframe_insert("rotation_euler", frame=fr)
    cam_data.keyframe_insert("lens", frame=fr)

# Beat 0: Wide clinic room showing BOTH Patient + Doctor -> push in to injured forearm
key_cam(0.0, (-0.35, -3.15, 1.48), (0.18, 0.15, 1.12), lens=34)
key_cam(f0_s + 2.2, (-0.08, -1.65, 1.18), (0.12, -0.05, 1.04), lens=38)
key_cam(f0_e, (0.04, -1.18, 1.08), (0.06, -0.18, 1.02), lens=42)

# Beat 1: Smooth DIVE-IN straight through the X-ray arm into the fracture gap!
key_cam(f1_s + 1.8, (0.06, -0.82, 1.04), (0.06, -0.18, 1.02), lens=45)
key_cam(f1_e, (0.06, -0.52, 1.03), (0.06, -0.18, 1.02), lens=48)

# Beat 2: Macro orbit inside blood clot + glowing cyan immune cells
key_cam(f2_s + 2.8, (-0.08, -0.46, 1.08), (0.06, -0.18, 1.02), lens=48)
key_cam(f2_e, (0.18, -0.46, 1.05), (0.06, -0.18, 1.02), lens=48)

# Beat 3: Smooth horizontal tracking glide along golden collagen & blue cartilage bridge
key_cam(f3_s + 2.6, (-0.12, -0.48, 1.06), (0.06, -0.18, 1.02), lens=46)
key_cam(f3_e, (0.16, -0.52, 1.09), (0.06, -0.18, 1.02), lens=46)

# Beat 4: Rising orbit watching mineral osteoblasts turn bridge into solid ivory bone
key_cam(f4_s + 2.8, (0.18, -0.56, 1.14), (0.06, -0.18, 1.02), lens=44)
key_cam(f4_e, (-0.14, -0.85, 1.12), (0.06, -0.15, 1.02), lens=40)

# Beat 5: PULL BACK OUT to full clinic room! Cast removed -> Patient smiles & flexes healed arm!
key_cam(f5_s + 1.6, (-0.28, -2.55, 1.38), (0.15, 0.15, 1.12), lens=35)
key_cam(f5_e, (-0.22, -2.85, 1.42), (0.16, 0.18, 1.16), lens=34)

# Save .blend file for inspection or re-rendering anytime
os.makedirs(ARGS.out, exist_ok=True)
blend_path = os.path.join(ARGS.out, "ep01_broken_bone.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print(f"[SAVED] {blend_path} ({TOTAL_FRAMES} frames @ {FPS}fps)", flush=True)

# ---------------------------------------------------------------------------
# 6. Render stills contact sheet OR full animation
# ---------------------------------------------------------------------------
if ARGS.mode == "stills":
    stills_dir = os.path.join(ARGS.out, "stills")
    os.makedirs(stills_dir, exist_ok=True)
    sample_secs = [0.2, 1.8, f0_e - 0.3, f1_s + 2.5, f2_s + 2.2, f2_e - 0.4, f3_s + 2.5, f3_e - 0.4, f4_s + 2.8, f4_e - 0.5, f5_s + 2.0, DUR - 0.4]
    for i, sec in enumerate(sample_secs):
        fr = F(sec)
        scn.frame_set(fr)
        scn.render.filepath = os.path.join(stills_dir, f"still_{i:02d}_f{fr:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[STILL] {i+1}/{len(sample_secs)} f={fr} ({sec:.2f}s)", flush=True)
elif ARGS.mode == "video":
    vid_path = os.path.join(ARGS.out, "blender_silent.mp4")
    scn.render.image_settings.file_format = "FFMPEG"
    scn.render.ffmpeg.format = "MPEG4"
    scn.render.ffmpeg.codec = "H264"
    scn.render.ffmpeg.constant_rate_crf = "HIGH"
    scn.render.filepath = vid_path
    bpy.ops.render.render(animation=True)
    print(f"[VIDEO] Rendered -> {vid_path}", flush=True)
