"""Episode 01 — How a Broken Bone Heals (REAL Blender 5.2.6 + MPFB2 Zack D Films v3).

v3 Upgrades (requested by user):
  - Fixed leftover red marrow dot on final frame (hides ALL bone children including marrow!).
  - Full dressed modern orthopedic clinic (floor tiles, baseboards, IV stand + saline bag,
    rolling doctor stool, sink + chrome faucet, medicine bottles, exam paper roll, X-ray poster).
  - Real procedural PBR clinic materials (grout tiles, painted plaster walls, brushed steel,
    cortical bone bumps + jagged interlocking fracture teeth + ribbed bandaged plaster cast).
  - Natural MPFB2 character life: idle breathing sway, relaxed curled fingers, blinks,
    wince/smile facial expressions (defensive faceunits01 loader — zero crashes if unit missing).
  - Zack D color & polish: AgX Medium High Contrast (fallback Filmic/Standard), balanced warm key
    vs cool cyan rim, shallow DoF focused smoothly on active subject/cutaway, pack_all() for shards.
"""
import argparse
import glob
import gzip
import json
import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Euler, Quaternion, Matrix

def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--timing", required=True)
    p.add_argument("--mode", choices=("stills", "video", "blend_only"), default="blend_only")
    p.add_argument("--out", default="out/ep01/blender")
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

def seg_range(idx):
    s = SEGS[idx]
    return float(s["start"]), float(s["end"])

# ---------------------------------------------------------------------------
# Import MPFB2 cleanly
# ---------------------------------------------------------------------------
MPFB_MOD = None
MPFB_NAME = None
for mod_name in ("bl_ext.user_default.mpfb", "bl_ext.blender_org.mpfb", "mpfb"):
    try:
        MPFB_MOD = __import__(mod_name, fromlist=["services"])
        MPFB_NAME = mod_name
        print(f"[MPFB] Loaded {mod_name}", flush=True)
        break
    except Exception:
        pass
if MPFB_MOD is None:
    raise RuntimeError("MPFB2 extension not found in headless Blender!")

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

# ---------------------------------------------------------------------------
# Reset & Configure Blender 5.2 EEVEE + AgX Zack D Color Grade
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

for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scn.render.engine = eng
        break
    except Exception:
        pass
if hasattr(scn, "eevee"):
    if hasattr(scn.eevee, "taa_render_samples"):
        scn.eevee.taa_render_samples = ARGS.samples
    if hasattr(scn.eevee, "use_shadows"):
        scn.eevee.use_shadows = True

# AgX Medium High Contrast (crisp rich Zack D skin/color separation without clipping!)
try:
    scn.view_settings.view_transform = "AgX"
    try:
        scn.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scn.view_settings.exposure = 0.15
except Exception:
    scn.view_settings.view_transform = "Standard"
    scn.view_settings.exposure = -0.10

world = bpy.data.worlds.new("ClinicWorld")
scn.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.09, 0.15, 0.24, 1.0)
    bg.inputs[1].default_value = 0.26

# ---------------------------------------------------------------------------
# Material Helpers (Procedural PBR Detail — Zero Flat Plastic!)
# ---------------------------------------------------------------------------
def make_mat(name, color, rough=0.5, metallic=0.0, emission=None, em_strength=0.0, alpha=1.0, coat=0.0, bump_scale=0.0, bump_str=0.0):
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
    if bump_scale > 0 and bump_str > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = bump_scale
        ns.inputs["Detail"].default_value = 6.0
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump_str
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
        nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def make_tile_floor_mat():
    m = bpy.data.materials.new("ClinicTileFloor")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.28
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.40
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 3.2
    brick.inputs["Mortar Size"].default_value = 0.015
    brick.inputs["Brick Width"].default_value = 0.5
    brick.inputs["Row Height"].default_value = 0.5
    brick.inputs["Color1"].default_value = (0.48, 0.52, 0.57, 1.0)
    brick.inputs["Color2"].default_value = (0.43, 0.47, 0.52, 1.0)
    brick.inputs["Mortar"].default_value = (0.22, 0.25, 0.29, 1.0)
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.16
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(brick.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def make_xray_mat(name, color=(0.22, 0.78, 1.0), base_alpha=0.08, rim_alpha=0.58):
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
    em.inputs["Strength"].default_value = 1.65
    lw = n("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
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

def make_bone_mat():
    m = bpy.data.materials.new("CorticalBone")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.40
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.25
        bsdf.inputs["Subsurface Scale"].default_value = 0.012
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 26.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.62
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.68, 0.56, 0.40, 1.0)
    ramp.color_ramp.elements[1].color = (0.94, 0.88, 0.75, 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def make_xray_poster_mat():
    import numpy as np
    w, h = 512, 512
    arr = np.zeros((h, w, 4), dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx - w / 2) / (w / 2)
    ny = (yy - h / 2) / (h / 2)
    vign = np.clip(1.0 - 0.50 * (nx * nx + ny * ny), 0.18, 1.0)
    arr[:, :, 0] = 0.02 * vign
    arr[:, :, 1] = 0.12 * vign
    arr[:, :, 2] = 0.22 * vign
    arr[:, :, 3] = 1.0
    arm = (np.abs(nx) < 0.22) & (np.abs(ny) < 0.80)
    arr[arm, 1] += 0.10; arr[arm, 2] += 0.14
    top_b = (np.abs(nx - 0.03) < 0.055) & (ny > 0.05) & (ny < 0.72)
    bot_b = (np.abs(nx + 0.025) < 0.055) & (ny < -0.04) & (ny > -0.72)
    ulna_b = (np.abs(nx + 0.115) < 0.030) & (np.abs(ny) < 0.68)
    for msk, br in ((top_b, 0.88), (bot_b, 0.88), (ulna_b, 0.62)):
        arr[msk, 0] = br * 0.72; arr[msk, 1] = br * 0.94; arr[msk, 2] = br
    ring = np.abs(np.sqrt(nx * nx + (ny - 0.005) ** 2) - 0.16) < 0.018
    arr[ring, 0] = 1.0; arr[ring, 1] = 0.20; arr[ring, 2] = 0.18
    bdr = (np.abs(nx) > 0.94) | (np.abs(ny) > 0.94)
    arr[bdr, :3] = 0.85

    img = bpy.data.images.new("XRayPoster", width=w, height=h)
    img.pixels.foreach_set(arr.ravel())
    img.pack()
    m = bpy.data.materials.new("XRayLightbox")
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 2.4
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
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

def key_vis(obj, frame, visible):
    obj.hide_render = not visible
    obj.hide_viewport = not visible
    obj.keyframe_insert("hide_render", frame=frame)
    obj.keyframe_insert("hide_viewport", frame=frame)

def add_box(name, loc, size, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name; o.scale = size; o.data.materials.append(mat)
    return o

def add_cyl(name, loc, r, depth, mat, rot=(0, 0, 0), seg=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name; o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o

def add_area(name, loc, target, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy; ld.size = size; ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scn.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return lo

# ---------------------------------------------------------------------------
# 1. Dressed Modern Orthopedic Clinic Room (Rich Zack D Props & PBR Depth!)
# ---------------------------------------------------------------------------
floor_mat = make_tile_floor_mat()
wall_mat = make_mat("ClinicWall", (0.55, 0.65, 0.75), rough=0.82, bump_scale=40.0, bump_str=0.06)
trim_mat = make_mat("ClinicTrim", (0.09, 0.24, 0.39), rough=0.40)
baseboard_mat = make_mat("Baseboard", (0.18, 0.22, 0.28), rough=0.42)
metal_mat = make_mat("BrushedSteel", (0.68, 0.72, 0.76), rough=0.22, metallic=0.92, bump_scale=60.0, bump_str=0.05)
bed_mat = make_mat("ExamBedPad", (0.06, 0.24, 0.45), rough=0.48, bump_scale=80.0, bump_str=0.08)
paper_mat = make_mat("ExamPaper", (0.92, 0.94, 0.97), rough=0.88, bump_scale=90.0, bump_str=0.04)
cabinet_mat = make_mat("Cabinet", (0.76, 0.80, 0.84), rough=0.38)
saline_mat = make_mat("SalineBag", (0.72, 0.90, 1.0), rough=0.14, alpha=0.55, coat=0.8)
bottle_amber = make_mat("BottleAmber", (0.55, 0.22, 0.04), rough=0.16, coat=0.9)
bottle_blue = make_mat("BottleBlue", (0.08, 0.34, 0.68), rough=0.16, coat=0.9)
dark_rubber = make_mat("Rubber", (0.08, 0.09, 0.11), rough=0.72)

# Room shell + baseboards + wall stripe
add_box("Floor", (0, 0, -0.05), (9.0, 9.0, 0.1), floor_mat)
add_box("Ceiling", (0, 0, 3.25), (9.0, 9.0, 0.1), make_mat("Ceil", (0.82, 0.85, 0.89), rough=0.86))
add_box("BackWall", (0, 2.35, 1.6), (9.0, 0.15, 3.3), wall_mat)
add_box("BackBaseboard", (0, 2.25, 0.07), (9.0, 0.04, 0.14), baseboard_mat)
add_box("BackStripe", (0, 2.25, 0.95), (9.0, 0.04, 0.12), trim_mat)
add_box("LeftWall", (-3.8, 0, 1.6), (0.15, 9.0, 3.3), wall_mat)
add_box("RightWall", (3.8, 0, 1.6), (0.15, 9.0, 3.3), wall_mat)

# Exam table + paper roll + step stool
add_box("ExamTableBase", (-0.15, 0.42, 0.26), (1.15, 0.56, 0.52), metal_mat)
add_box("ExamTablePad", (-0.15, 0.42, 0.60), (1.45, 0.72, 0.16), bed_mat)
add_box("ExamTablePaper", (-0.15, 0.42, 0.685), (1.35, 0.62, 0.015), paper_mat)
add_cyl("PaperRoll", (-0.88, 0.42, 0.66), 0.055, 0.64, paper_mat, rot=(math.pi / 2, 0, 0))
add_box("StepStoolTop", (-0.18, -0.18, 0.22), (0.48, 0.28, 0.04), dark_rubber)
for sx in (-0.38, 0.02):
    for sy in (-0.28, -0.08):
        add_cyl(f"StepLeg_{sx}_{sy}", (sx, sy, 0.11), 0.015, 0.22, metal_mat)

# Glowing medical X-ray poster on FLAT plane
add_box("XRayFrame", (0.22, 2.22, 1.72), (0.98, 0.06, 0.98), metal_mat)
bpy.ops.mesh.primitive_plane_add(size=0.88, location=(0.22, 2.18, 1.72), rotation=(math.pi / 2, 0, 0))
xp = bpy.context.active_object; xp.name = "XRayPosterPlane"; xp.data.materials.append(make_xray_poster_mat())

# Cabinet + sink counter + faucet + medicine bottles (background depth!)
add_box("CabinetBody", (-1.55, 1.98, 0.45), (1.25, 0.52, 0.90), cabinet_mat)
add_box("CabinetTop", (-1.55, 1.96, 0.92), (1.32, 0.58, 0.05), trim_mat)
add_box("CabinetDrawerLine", (-1.55, 1.71, 0.62), (1.16, 0.01, 0.015), metal_mat)
add_box("SinkBasin", (-1.85, 1.95, 0.95), (0.44, 0.34, 0.04), metal_mat)
add_cyl("FaucetStem", (-1.85, 2.10, 1.08), 0.018, 0.26, metal_mat)
add_cyl("FaucetSpout", (-1.85, 2.02, 1.20), 0.014, 0.18, metal_mat, rot=(math.pi / 2, 0, 0))
add_cyl("MedBottle1", (-1.22, 1.92, 1.02), 0.036, 0.16, bottle_amber)
add_cyl("MedBottle2", (-1.12, 1.95, 1.00), 0.032, 0.12, bottle_blue)
add_cyl("MedBottle3", (-1.30, 1.98, 0.99), 0.028, 0.10, paper_mat)

# Wall upper medicine cabinet
add_box("WallCab", (-1.55, 2.16, 1.92), (0.95, 0.28, 0.62), cabinet_mat)
add_box("WallCabTrim", (-1.55, 2.01, 1.92), (0.015, 0.02, 0.56), metal_mat)

# IV Stand with hanging saline drip bag (right background)
add_cyl("IVPole", (1.28, 1.35, 1.05), 0.016, 2.10, metal_mat)
for i in range(4):
    a = i * math.pi / 2 + math.pi / 4
    add_cyl(f"IVLeg_{i}", (1.28 + math.cos(a) * 0.18, 1.35 + math.sin(a) * 0.18, 0.06), 0.014, 0.36, metal_mat, rot=(math.pi / 2, 0, a))
add_box("IVBag", (1.16, 1.35, 1.88), (0.10, 0.04, 0.22), saline_mat)
add_cyl("IVHook", (1.22, 1.35, 2.06), 0.008, 0.18, metal_mat, rot=(0, math.pi / 2, 0))

# Rolling doctor stool (foreground right background)
add_cyl("StoolPole", (1.05, 0.68, 0.26), 0.028, 0.48, metal_mat)
add_cyl("StoolSeat", (1.05, 0.68, 0.52), 0.20, 0.07, bed_mat)
add_cyl("StoolRing", (1.05, 0.68, 0.14), 0.16, 0.02, metal_mat)

# Ceiling recessed LED panel
add_box("LED_Main", (0.0, 0.0, 3.16), (2.2, 0.75, 0.04),
        make_mat("CeilingLED", (1, 1, 1), emission=(0.94, 0.97, 1.0), em_strength=3.0))

# Crisp Zack D 3-point lighting (balanced warm key vs cool cyan rim!)
add_area("KeyLight", (-2.1, -2.5, 2.65), (0.08, 0.25, 1.15), 220.0, 1.6, (1.0, 0.92, 0.80))
add_area("RimLight", (2.3, 1.35, 2.15), (0.08, 0.25, 1.15), 195.0, 1.2, (0.48, 0.82, 1.0))
add_area("FillLight", (1.8, -2.6, 1.45), (0.08, 0.25, 1.10), 48.0, 2.2, (0.78, 0.88, 1.0))

# ---------------------------------------------------------------------------
# 2. REAL MPFB2 Humans + Facial Shape Keys + Breathing + Blinks + Finger Curl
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
            mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 0.92
            mix.inputs["B"].default_value = (*col, 1.0)
            m.node_tree.links.new(src, mix.inputs["A"])
            m.node_tree.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.80

def build_mpfb_human(name, gender, age, weight, skin_kws, hair_kws, shirt_col, pants_col, hair_col):
    hs_mod = __import__(f"{MPFB_NAME}.services.humanservice", fromlist=["HumanService"])
    HumanService = hs_mod.HumanService
    info = HumanService._create_default_human_info_dict()
    info["phenotype"].update(gender=gender, age=age, weight=weight, muscle=0.55, height=0.5)
    info["name"] = name
    info["rig"] = "game_engine"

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
    info["clothes"] = list(dict.fromkeys([c for c in (shirt, pants, shoes) if c]))

    settings = HumanService.get_default_deserialization_settings()
    settings["subdiv_levels"] = 0
    body = HumanService.deserialize_from_dict(info, settings)
    rig = body.parent
    rig.name = f"{name}_Rig"; body.name = f"{name}_Body"

    for ch in [o for o in bpy.data.objects if o.parent == rig and o is not body]:
        nl = ch.name.lower()
        if hair and os.path.basename(hair).split(".")[0].lower() in nl:
            tint_clothes(ch, hair_col)
        elif shirt and os.path.basename(shirt).split(".")[0].lower() in nl:
            tint_clothes(ch, shirt_col)
        elif pants and os.path.basename(pants).split(".")[0].lower() in nl:
            tint_clothes(ch, pants_col)
    return rig, body

def try_add_face_keys(body):
    """Add defensive MPFB2 faceunits01 smile/frown/blink shape keys (skips gracefully if pack missing)."""
    try:
        import numpy as np
        units_dir = os.path.join(mpfb_data_dir(), "targets", "expression", "units")
        race_dirs = glob.glob(os.path.join(units_dir, "*"))
        if not race_dirs:
            return False
        race_dir = race_dirs[0]
        me = body.data
        n = len(me.vertices)
        if me.shape_keys is None:
            body.shape_key_add(name="Basis", from_mix=False)
        ref = np.empty(n * 3, np.float32)
        me.shape_keys.reference_key.data.foreach_get("co", ref)
        ref = ref.reshape(-1, 3)

        recipes = {
            "smile": [("mouth-corner-puller", 1.2)],
            "frown": [("mouth-depression", 1.2), ("eyebrows-left-inner-up", 0.9), ("eyebrows-right-inner-up", 0.9)],
            "blink": [("eye-left-closure", 1.0), ("eye-right-closure", 1.0)],
        }
        added = 0
        for key_name, items in recipes.items():
            delta = np.zeros((n, 3), np.float32)
            found_any = False
            for uname, w in items:
                fp = os.path.join(race_dir, f"{uname}.target.gz")
                if not os.path.exists(fp):
                    continue
                found_any = True
                for line in gzip.open(fp, "rt"):
                    p = line.split()
                    if p and not p[0].startswith("#") and int(p[0]) < n:
                        delta[int(p[0])] += w * np.array([float(p[1]), -float(p[3]), float(p[2])], np.float32)
            if found_any:
                kb = body.shape_key_add(name=key_name, from_mix=False)
                kb.slider_max = 2.0; kb.value = 0.0
                kb.data.foreach_set("co", (ref + delta * 0.1).ravel())
                added += 1
        print(f"[FACE] Added {added} shape keys to {body.name}", flush=True)
        return added > 0
    except Exception as e:
        print(f"[FACE] Skipped shape keys ({e})", flush=True)
        return False

def key_face(body, key_name, frame, val):
    if not body.data.shape_keys or key_name not in body.data.shape_keys.key_blocks:
        return
    kb = body.data.shape_keys.key_blocks[key_name]
    kb.value = val
    kb.keyframe_insert("value", frame=frame)

def set_bone_world(rig, frame, name, x=0.0, y=0.0, z=0.0):
    pb = rig.pose.bones.get(name)
    if not pb:
        return
    R = rig.data.bones[name].matrix_local.to_quaternion()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = R.inverted() @ Euler((x, y, z)).to_quaternion() @ R
    pb.keyframe_insert("rotation_quaternion", frame=frame)

def relax_fingers(rig, amt=0.38):
    for side in ("_l", "_r"):
        for fn, mult in (("index", 0.85), ("middle", 1.0), ("ring", 1.15), ("pinky", 1.28)):
            for idx, k in ((1, 1.0), (2, 1.25), (3, 0.85)):
                pb = rig.pose.bones.get(f"{fn}_0{idx}{side}")
                if not pb:
                    continue
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = Quaternion(X_AXIS, amt * mult * k * 0.72)
                pb.keyframe_insert("rotation_quaternion", frame=1)

def add_breathing_idle(rig, seed=0):
    rng = random.Random(seed)
    ph = rng.uniform(0, 6.28)
    step = max(8, FPS // 2)
    for fr in range(1, TOTAL_FRAMES + 1, step):
        t = fr / FPS
        br = math.sin(t * 2.1 + ph)
        sw = math.sin(t * 0.85 + ph)
        set_bone_world(rig, fr, "spine_01", x=0.014 * br, y=-0.012 * sw, z=0.016 * sw)
        set_bone_world(rig, fr, "clavicle_l", y=-0.024 * br)
        set_bone_world(rig, fr, "clavicle_r", y=0.024 * br)

def set_arm(rig, frame, side, fwd=0.0, spread=0.0, wrap=0.0, elbow=0.0):
    B, PB = rig.data.bones, rig.pose.bones
    s, sx = ("_r", -1) if side == "L" else ("_l", 1)
    sp = 0.14 + spread
    def rest(b):
        return (B[b].tail_local - B[b].head_local).normalized()
    Du = Quaternion(X_AXIS, fwd) @ rest("upperarm" + s).rotation_difference(Vector((sx * sp, 0, -1)).normalized())
    Dl = Quaternion(X_AXIS, fwd + elbow) @ rest("lowerarm" + s).rotation_difference(Vector((sx * (sp + wrap), 0, -1)).normalized())
    for b, D, Dp in (("upperarm" + s, Du, Quaternion()), ("lowerarm" + s, Dl, Du)):
        if b not in PB:
            continue
        R = B[b].matrix_local.to_quaternion()
        PB[b].rotation_mode = "QUATERNION"
        PB[b].rotation_quaternion = R.inverted() @ Dp.inverted() @ D @ R
        PB[b].keyframe_insert("rotation_quaternion", frame=frame)

def set_leg_seated(rig, frame):
    B, PB = rig.data.bones, rig.pose.bones
    def rest(b):
        return (B[b].tail_local - B[b].head_local).normalized()
    for s, sx in (("_l", 1), ("_r", -1)):
        Du = Quaternion(X_AXIS, -1.35) @ rest("thigh" + s).rotation_difference(Vector((sx * 0.08, 0, -1)).normalized())
        Dl = rest("calf" + s).rotation_difference(Vector((sx * 0.04, 0, -1)).normalized())
        for b, D, Dp in (("thigh" + s, Du, Quaternion()), ("calf" + s, Dl, Du)):
            if b not in PB:
                continue
            R = B[b].matrix_local.to_quaternion()
            PB[b].rotation_mode = "QUATERNION"
            PB[b].rotation_quaternion = R.inverted() @ Dp.inverted() @ D @ R
            PB[b].keyframe_insert("rotation_quaternion", frame=frame)

patient_rig, patient_body = build_mpfb_human(
    "Patient", gender=1.0, age=0.32, weight=0.46,
    skin_kws=["young_caucasian_male", "caucasian_male", "male"],
    hair_kws=["short02", "short01", "short"],
    shirt_col=(0.56, 0.04, 0.04),
    pants_col=(0.06, 0.10, 0.22),
    hair_col=(0.10, 0.05, 0.03),
)
patient_rig.location = (-0.22, 0.34, 0.12)
patient_rig.rotation_euler = (0, 0, math.radians(-8))

doctor_rig, doctor_body = build_mpfb_human(
    "Doctor", gender=1.0, age=0.66, weight=0.52,
    skin_kws=["middleage_caucasian_male", "old_caucasian_male", "male"],
    hair_kws=["short03", "short04", "short"],
    shirt_col=(0.88, 0.91, 0.95),
    pants_col=(0.05, 0.07, 0.12),
    hair_col=(0.24, 0.23, 0.24),
)
doctor_rig.location = (0.58, 0.06, 0.0)
doctor_rig.rotation_euler = (0, 0, math.radians(48))

f0_s, f0_e = seg_range(0); f1_s, f1_e = seg_range(1); f2_s, f2_e = seg_range(2)
f3_s, f3_e = seg_range(3); f4_s, f4_e = seg_range(4); f5_s, f5_e = seg_range(5)

# Natural breathing, relaxed fingers & blinks on BOTH characters!
for rig, body, sd in ((patient_rig, patient_body, 1), (doctor_rig, doctor_body, 7)):
    relax_fingers(rig, 0.38)
    add_breathing_idle(rig, seed=sd)
    if try_add_face_keys(body):
        key_face(body, "blink", 1, 0.0)
        for bf in range(F(1.8 + sd * 0.4), TOTAL_FRAMES - 8, int(FPS * 3.2)):
            key_face(body, "blink", bf, 0.0)
            key_face(body, "blink", bf + 2, 1.0)
            key_face(body, "blink", bf + 5, 0.0)

# Patient winces during fracture -> smiles warmly at Week 6 healed payoff!
key_face(patient_body, "frown", 1, 0.85)
key_face(patient_body, "frown", F(f0_e), 0.3)
key_face(patient_body, "frown", F(f5_s), 0.0)
key_face(patient_body, "smile", F(f5_s + 1.0), 0.0)
key_face(patient_body, "smile", F(f5_e - 0.8), 1.35)
key_face(doctor_body, "smile", F(f5_s + 1.2), 0.85)

for fr in (1, F(f1_e), F(f5_s), TOTAL_FRAMES):
    set_leg_seated(patient_rig, fr)

set_arm(patient_rig, 1, "L", fwd=0.15, spread=0.04, wrap=0.0, elbow=-0.45)
set_arm(patient_rig, 1, "R", fwd=-0.45, spread=0.02, wrap=0.08, elbow=-0.85)
set_bone_world(patient_rig, 1, "neck_01", x=0.22, z=0.16)
set_arm(patient_rig, F(f0_e), "R", fwd=-0.52, spread=0.02, wrap=0.05, elbow=-0.92)

f_flex_a = F(f5_s + (f5_e - f5_s) * 0.45)
f_flex_b = F(f5_s + (f5_e - f5_s) * 0.80)
set_arm(patient_rig, f_flex_a, "R", fwd=-0.85, spread=0.06, wrap=0.0, elbow=-0.65)
set_arm(patient_rig, f_flex_b, "R", fwd=-1.15, spread=0.10, wrap=-0.04, elbow=-1.35)
set_bone_world(patient_rig, f_flex_b, "neck_01", x=-0.05, z=0.0)

set_arm(doctor_rig, 1, "L", fwd=-0.48, spread=0.02, wrap=-0.08, elbow=-0.55)
set_arm(doctor_rig, 1, "R", fwd=-0.42, spread=0.02, wrap=0.06, elbow=-0.62)
set_bone_world(doctor_rig, 1, "spine_02", x=0.16)
set_bone_world(doctor_rig, 1, "neck_01", x=0.16, z=-0.10)
set_arm(doctor_rig, F(f0_s + 2.0), "L", fwd=-0.68, spread=0.0, wrap=-0.12, elbow=-0.58)
set_arm(doctor_rig, F(f0_s + 2.0), "R", fwd=-0.64, spread=0.0, wrap=0.10, elbow=-0.58)
set_bone_world(doctor_rig, F(f0_s + 2.0), "spine_02", x=0.20)
set_arm(doctor_rig, F(f5_s + 0.8), "L", fwd=0.05, spread=0.04, wrap=0.0, elbow=-0.22)
set_arm(doctor_rig, F(f5_s + 0.8), "R", fwd=0.05, spread=0.04, wrap=0.0, elbow=-0.22)
set_bone_world(doctor_rig, F(f5_s + 0.8), "spine_02", x=0.0)
set_bone_world(doctor_rig, f_flex_a, "neck_01", x=0.12, z=-0.08)
set_bone_world(doctor_rig, f_flex_b, "neck_01", x=-0.04, z=-0.06)

# ---------------------------------------------------------------------------
# 3. Hero Forearm Cutaway (Jagged Organic Fracture + Ribbed Cast!)
# ---------------------------------------------------------------------------
HERO_POS = Vector((0.06, -0.14, 1.04))
hero_root = bpy.data.objects.new("HeroBoneRoot", None)
scn.collection.objects.link(hero_root)
hero_root.location = HERO_POS
hero_root.rotation_euler = (0.0, 0.0, math.radians(-6))

def link_hero(obj):
    obj.parent = hero_root
    return obj

bone_mat = make_bone_mat()
marrow_mat = make_mat("BoneMarrow", (0.50, 0.04, 0.06), rough=0.52, emission=(0.45, 0.04, 0.05), em_strength=0.45, bump_scale=45.0, bump_str=0.25)
snap_glow_mat = make_mat("SnapGlow", (1.0, 0.14, 0.10), emission=(1.0, 0.16, 0.10), em_strength=6.5, alpha=0.0)
cast_mat = make_mat("PlasterCast", (0.90, 0.93, 0.96), rough=0.92, alpha=1.0, bump_scale=55.0, bump_str=0.18)
xray_sleeve_mat = make_xray_mat("XRayArmSleeve", (0.20, 0.78, 1.0), base_alpha=0.08, rim_alpha=0.55)
blood_mat = make_mat("BloodClot", (0.46, 0.015, 0.03), rough=0.08, coat=1.0, emission=(0.24, 0.01, 0.02), em_strength=0.28)
debris_mat = make_mat("NecroticDebris", (0.20, 0.13, 0.11), rough=0.88)
immune_mat = make_mat("ImmuneCell", (0.68, 0.97, 1.0), rough=0.18, emission=(0.12, 0.85, 1.0), em_strength=4.2)
collagen_mat = make_mat("CollagenFiber", (1.0, 0.76, 0.28), rough=0.42, emission=(0.95, 0.58, 0.12), em_strength=1.2)
cartilage_mat = make_mat("CartilageBridge", (0.38, 0.80, 1.0), rough=0.30, emission=(0.26, 0.72, 1.0), em_strength=0.75, alpha=0.0)
mineral_mat = make_mat("OsteoblastMineral", (1.0, 0.82, 0.30), rough=0.22, metallic=0.35, emission=(1.0, 0.70, 0.15), em_strength=3.0)
heal_aura_mat = make_mat("HealedAura", (0.18, 1.0, 0.52), emission=(0.18, 1.0, 0.52), em_strength=3.0, alpha=0.0)

# Dark-blue macro dome (balanced exposure with shadows ON so ONLY soft macro lights illuminate bone)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.25, location=HERO_POS)
macro_dome = bpy.context.active_object
macro_dome.name = "MacroBackdropDome"
macro_dome.data.materials.append(make_mat("MacroDomeMat", (0.015, 0.045, 0.095), rough=1.0, emission=(0.015, 0.055, 0.12), em_strength=1.0))
macro_dome.visible_shadow = True
bm = bmesh.new(); bm.from_mesh(macro_dome.data); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(macro_dome.data); bm.free()

macro_key = add_area("MacroKey", (-0.18, -0.52, 1.32), HERO_POS, 1.35, 0.45, (1.0, 0.96, 0.90))
macro_rim = add_area("MacroRim", (0.34, 0.16, 1.24), HERO_POS, 0.95, 0.38, (0.55, 0.85, 1.0))

def make_bone_half(name, side):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=36, radius1=0.040, radius2=0.040, depth=0.34)
    for v in bm.verts:
        u = (v.co.z + 0.17) / 0.34
        end_k = u if side > 0 else (1.0 - u)
        frac_k = (1.0 - u) if side > 0 else u
        ang = math.atan2(v.co.y, v.co.x)
        if end_k > 0.72:
            flare = 1.0 + 0.46 * ((end_k - 0.72) / 0.28)
            v.co.x *= flare; v.co.y *= flare
        if frac_k > 0.88:
            # Interlocking jagged fracture teeth!
            tooth = math.sin(ang * 3.0) * 0.016 + math.cos(ang * 5.0 + 0.5) * 0.008
            v.co.z += tooth * (side * -1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.pi / 2, 4, "Y"), verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    o = bpy.data.objects.new(name, me)
    o.location = (side * 0.175, 0, 0); o.data.materials.append(bone_mat)
    scn.collection.objects.link(o)

    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.025, depth=0.014,
                                        location=(side * -0.162, 0, 0), rotation=(0, math.pi / 2, 0))
    marrow = bpy.context.active_object
    marrow.name = f"{name}_Marrow"; marrow.data.materials.append(marrow_mat)
    bpy.ops.object.shade_smooth(); marrow.parent = o
    return link_hero(o), marrow

bone_L, marrow_L = make_bone_half("Radius_L", -1)
bone_R, marrow_R = make_bone_half("Radius_R", 1)

ulna = link_hero(add_cyl("Ulna", (0, -0.02, -0.068), 0.021, 0.66, bone_mat, rot=(0, math.pi / 2, 0)))

bpy.ops.mesh.primitive_torus_add(major_radius=0.056, minor_radius=0.008, location=(0, 0, 0), rotation=(0, math.pi / 2, 0))
snap_ring = link_hero(bpy.context.active_object); snap_ring.name = "SnapRing"; snap_ring.data.materials.append(snap_glow_mat)

xray_sleeve = link_hero(add_cyl("XRaySleeve", (0, 0, 0), 0.112, 0.62, xray_sleeve_mat, rot=(0, math.pi / 2, 0), seg=36))

def make_cast_half(name, upper=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.128, depth=0.44, location=(0, 0, 0), rotation=(0, math.pi / 2, 0))
    o = bpy.context.active_object; o.name = name
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.y < -0.004 if upper else v.co.y > 0.004)], context="VERTS")
    bm.to_mesh(o.data); bm.free()
    o.modifiers.new("Solid", "SOLIDIFY").thickness = 0.018
    o.data.materials.append(cast_mat); bpy.ops.object.shade_smooth()
    return link_hero(o)

cast_top = make_cast_half("CastTop", True)
cast_bot = make_cast_half("CastBot", False)

rng = random.Random(42)
blood_objs = []
for i in range(28):
    r = rng.uniform(0.013, 0.026); ang = (i / 28) * math.tau + rng.uniform(-0.2, 0.2); rad = rng.uniform(0.008, 0.044)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=22, ring_count=14, radius=r,
                                         location=(rng.uniform(-0.028, 0.028), math.cos(ang) * rad, math.sin(ang) * rad))
    b = link_hero(bpy.context.active_object); b.name = f"Blood_{i}"; b.data.materials.append(blood_mat); bpy.ops.object.shade_smooth()
    blood_objs.append(b)

debris_objs = []
for i in range(12):
    ang = rng.uniform(0, math.tau); rad = rng.uniform(0.028, 0.056)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(0.010, 0.017),
                                          location=(rng.uniform(-0.035, 0.035), math.cos(ang) * rad, math.sin(ang) * rad))
    d = link_hero(bpy.context.active_object); d.name = f"Debris_{i}"; d.data.materials.append(debris_mat)
    debris_objs.append(d)

immune_objs = []
for i in range(12):
    ang = (i / 12) * math.tau
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=0.015,
                                         location=(rng.uniform(-0.08, 0.08), math.cos(ang) * 0.095, math.sin(ang) * 0.095))
    im = link_hero(bpy.context.active_object); im.name = f"Immune_{i}"; im.data.materials.append(immune_mat); bpy.ops.object.shade_smooth()
    immune_objs.append((im, ang, rng.uniform(-0.05, 0.05)))

collagen_objs = []
for i in range(16):
    ang = (i / 16) * math.tau; r = rng.uniform(0.034, 0.052)
    cf = link_hero(add_cyl(f"Collagen_{i}", (0, math.cos(ang) * r, math.sin(ang) * r), 0.0042, 0.145,
                           collagen_mat, rot=(0, math.pi / 2, rng.uniform(-0.14, 0.14)), seg=12))
    collagen_objs.append(cf)

bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=0.068, location=(0, 0, 0))
callus = link_hero(bpy.context.active_object); callus.name = "CartilageCallus"
callus.scale = (1.55, 0.90, 0.90); callus.data.materials.append(cartilage_mat); bpy.ops.object.shade_smooth()

healed_bridge = link_hero(add_cyl("HealedBridge", (0, 0, 0), 0.045, 0.16, bone_mat, rot=(0, math.pi / 2, 0), seg=32))

mineral_objs = []
for i in range(28):
    ang = rng.uniform(0, math.tau)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.010,
                                          location=(rng.uniform(-0.10, 0.10), math.cos(ang) * 0.12, math.sin(ang) * 0.12))
    mn = link_hero(bpy.context.active_object); mn.name = f"Mineral_{i}"; mn.data.materials.append(mineral_mat); bpy.ops.object.shade_smooth()
    mineral_objs.append((mn, ang, rng.uniform(-0.075, 0.075)))

heal_aura = link_hero(add_cyl("HealAura", (0, 0, 0), 0.062, 0.22, heal_aura_mat, rot=(0, math.pi / 2, 0), seg=32))

# ---------------------------------------------------------------------------
# 4. Animate Hero Timeline (FIXED: marrow_L/R + heal_aura ALL hide cleanly!)
# ---------------------------------------------------------------------------
for mo in (macro_dome, macro_key, macro_rim):
    key_vis(mo, 1, False); key_vis(mo, F(f2_s - 0.15), True); key_vis(mo, F(f5_s - 0.05), False)

bone_L.location = (-0.175, 0, 0); bone_L.rotation_euler = (0, 0, 0)
bone_L.keyframe_insert("location", frame=1); bone_L.keyframe_insert("rotation_euler", frame=1)
bone_R.location = (0.175, 0, 0); bone_R.rotation_euler = (0, 0, 0)
bone_R.keyframe_insert("location", frame=1); bone_R.keyframe_insert("rotation_euler", frame=1)
bone_L.location = (-0.215, 0, -0.022); bone_L.rotation_euler = (0, -0.14, 0)
bone_L.keyframe_insert("location", frame=F(0.45)); bone_L.keyframe_insert("rotation_euler", frame=F(0.45))
bone_R.location = (0.215, 0, 0.022); bone_R.rotation_euler = (0, 0.14, 0)
bone_R.keyframe_insert("location", frame=F(0.45)); bone_R.keyframe_insert("rotation_euler", frame=F(0.45))
for b, tx in ((bone_L, -0.175), (bone_R, 0.175)):
    b.location = (tx, 0, 0); b.rotation_euler = (0, 0, 0)
    b.keyframe_insert("location", frame=F(f0_s + 2.2)); b.keyframe_insert("rotation_euler", frame=F(f0_s + 2.2))

key_alpha(snap_glow_mat, 1, 0.0); key_alpha(snap_glow_mat, F(0.35), 1.0); key_alpha(snap_glow_mat, F(1.4), 0.0)
key_vis(snap_ring, 1, False); key_vis(snap_ring, F(0.18), True); key_vis(snap_ring, F(1.6), False)

key_vis(xray_sleeve, 1, False); key_vis(xray_sleeve, F(0.15), True); key_vis(xray_sleeve, F(f5_e - 0.6), False)
key_alpha(xray_sleeve_mat, F(0.15), 0.90); key_alpha(xray_sleeve_mat, F(f1_s + 1.0), 0.45); key_alpha(xray_sleeve_mat, F(f5_s + 0.8), 0.0)

for c_obj in (cast_top, cast_bot):
    key_vis(c_obj, 1, False); key_vis(c_obj, F(f0_s + 2.8), True); key_vis(c_obj, F(f1_s + 2.2), False)
    key_vis(c_obj, F(f5_s), True); key_vis(c_obj, F(f5_s + 3.0), False)
cast_top.location = (0, 0, 0); cast_top.keyframe_insert("location", frame=F(f5_s + 0.5))
cast_top.location = (0, 0, 0.36); cast_top.keyframe_insert("location", frame=F(f5_s + 2.8))
cast_bot.location = (0, 0, 0); cast_bot.keyframe_insert("location", frame=F(f5_s + 0.5))
cast_bot.location = (0, 0, -0.36); cast_bot.keyframe_insert("location", frame=F(f5_s + 2.8))

for b in blood_objs:
    key_vis(b, 1, False); key_vis(b, F(f2_s), True); key_vis(b, F(f3_s + 2.0), False)
for d in debris_objs:
    key_vis(d, 1, False); key_vis(d, F(f2_s), True)
    d.scale = (1, 1, 1); d.keyframe_insert("scale", frame=F(f2_s + 1.4))
    d.scale = (0.01, 0.01, 0.01); d.keyframe_insert("scale", frame=F(f2_e - 0.2))
    key_vis(d, F(f2_e), False)
for im, ang, xoff in immune_objs:
    key_vis(im, 1, False); key_vis(im, F(f2_s + 1.2), True)
    im.location = (xoff, math.cos(ang) * 0.14, math.sin(ang) * 0.14); im.keyframe_insert("location", frame=F(f2_s + 1.2))
    im.location = (xoff * 0.35, math.cos(ang + 1.3) * 0.044, math.sin(ang + 1.3) * 0.044); im.keyframe_insert("location", frame=F(f2_e))
    key_vis(im, F(f3_s + 0.8), False)
for cf in collagen_objs:
    key_vis(cf, 1, False); key_vis(cf, F(f3_s), True)
    cf.scale = (1, 1, 0.05); cf.keyframe_insert("scale", frame=F(f3_s))
    cf.scale = (1, 1, 1.0); cf.keyframe_insert("scale", frame=F(f3_s + 2.0))
    key_vis(cf, F(f4_s + 2.2), False)

key_vis(callus, 1, False); key_vis(callus, F(f3_s + 1.3), True)
key_alpha(cartilage_mat, F(f3_s + 1.3), 0.72); key_alpha(cartilage_mat, F(f4_s + 3.6), 0.0)
key_vis(callus, F(f4_e), False)

key_vis(healed_bridge, 1, False); key_vis(healed_bridge, F(f4_s + 1.0), True)
healed_bridge.scale = (0.05, 1, 1); healed_bridge.keyframe_insert("scale", frame=F(f4_s + 1.0))
healed_bridge.scale = (1.0, 1, 1); healed_bridge.keyframe_insert("scale", frame=F(f4_e - 0.4))

for mn, ang, xoff in mineral_objs:
    key_vis(mn, 1, False); key_vis(mn, F(f4_s), True)
    mn.location = (xoff, math.cos(ang) * 0.14, math.sin(ang) * 0.14); mn.keyframe_insert("location", frame=F(f4_s))
    mn.location = (xoff * 0.42, math.cos(ang + 1.8) * 0.044, math.sin(ang + 1.8) * 0.044); mn.keyframe_insert("location", frame=F(f4_e - 0.3))
    key_vis(mn, F(f4_e + 0.1), False)

key_vis(heal_aura, 1, False); key_vis(heal_aura, F(f5_s + 1.0), True)
key_alpha(heal_aura_mat, F(f5_s + 1.0), 0.0); key_alpha(heal_aura_mat, F(f5_s + 2.0), 0.45); key_alpha(heal_aura_mat, F(f5_e), 0.0)

# Cleanly hide ALL bone cutaway parts (INCLUDING marrow_L, marrow_R & heal_aura!) for final arm flex!
for hb in (bone_L, bone_R, marrow_L, marrow_R, ulna):
    key_vis(hb, 1, True)
    key_vis(hb, F(f5_s + 2.6), False)
key_vis(healed_bridge, F(f5_s + 2.6), False)
key_vis(heal_aura, F(f5_s + 2.6), False)

# ---------------------------------------------------------------------------
# 5. Zack D Camera Journey + Shallow DoF Focus Tracking!
# ---------------------------------------------------------------------------
cam_data = bpy.data.cameras.new("MainCam")
cam_data.lens = 36.0
cam_obj = bpy.data.objects.new("MainCam", cam_data)
scn.collection.objects.link(cam_obj)
scn.camera = cam_obj

tgt = bpy.data.objects.new("CamTarget", None)
scn.collection.objects.link(tgt)
cam_data.dof.use_dof = True
cam_data.dof.focus_object = tgt
cam_data.dof.aperture_fstop = 3.2

def key_cam(sec, pos, target, lens=36.0):
    fr = F(sec)
    cam_obj.location = Vector(pos)
    cam_obj.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = lens
    tgt.location = Vector(target)
    cam_obj.keyframe_insert("location", frame=fr)
    cam_obj.keyframe_insert("rotation_euler", frame=fr)
    cam_data.keyframe_insert("lens", frame=fr)
    tgt.keyframe_insert("location", frame=fr)

key_cam(0.0, (-0.18, -2.55, 1.38), (0.12, 0.22, 1.15), lens=36)
key_cam(f0_s + 2.1, (-0.04, -1.45, 1.16), (0.08, -0.04, 1.05), lens=40)
key_cam(f0_e, (0.06, -1.05, 1.08), (0.06, -0.14, 1.04), lens=44)
key_cam(f1_s + 1.8, (0.06, -0.72, 1.05), (0.06, -0.14, 1.04), lens=46)
key_cam(f1_e, (0.06, -0.45, 1.04), (0.06, -0.14, 1.04), lens=48)
key_cam(f2_s + 2.6, (-0.08, -0.42, 1.08), (0.06, -0.14, 1.04), lens=48)
key_cam(f2_e, (0.18, -0.42, 1.06), (0.06, -0.14, 1.04), lens=48)
key_cam(f3_s + 2.6, (-0.10, -0.44, 1.07), (0.06, -0.14, 1.04), lens=46)
key_cam(f3_e, (0.16, -0.46, 1.09), (0.06, -0.14, 1.04), lens=46)
key_cam(f4_s + 2.8, (0.16, -0.48, 1.12), (0.06, -0.14, 1.04), lens=44)
key_cam(f4_e, (-0.12, -0.76, 1.10), (0.06, -0.14, 1.04), lens=40)
key_cam(f5_s + 1.5, (-0.16, -2.35, 1.36), (0.12, 0.20, 1.16), lens=36)
key_cam(f5_e, (-0.12, -2.50, 1.38), (0.12, 0.22, 1.18), lens=36)

os.makedirs(ARGS.out, exist_ok=True)
bpy.ops.file.pack_all()
blend_path = os.path.join(ARGS.out, "ep01_broken_bone.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print(f"[SAVED v3] {blend_path} ({TOTAL_FRAMES} frames @ {FPS}fps)", flush=True)
