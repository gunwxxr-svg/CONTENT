"""Episode 02 — How a Bulletproof Jacket Stops a Bullet (Blender 5.2.6 + MPFB2 + Sculta v3).

Combines:
  - 2 REAL MPFB2 human characters (Shooter at firing line + Ballistics Engineer/Host presenting)
    with acting.py rest-axis quaternion posing, breathing idle sway, curled fingers, blinks & smiles.
  - 13 Sculta-engineered watertight PBR .glb assets (pistol, intact/deformed bullets, brass casing,
    tactical outer vest shell, hex-tiled ceramic plate, golden 3D basketweave Kevlar, charcoal/teal
    Vertex X-braced composite, translucent UHMWPE polymer laminate, steel ballistic rig, optical
    chronograph, ammo crate, industrial workbench).
  - Dressed indoor ballistics testing lab + procedural numpy chrono LCD & 4-layer armor wall poster.
  - Seamless 7-beat Professor-of-How / Zack-D camera journey + AgX Medium High Contrast + DoF + pack_all().
"""
import argparse
import glob
import gzip
import json
import math
import os
import random
import shutil
import sys
import bpy
import bmesh
from mathutils import Vector, Euler, Quaternion, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
EP_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
GLB_DIR = os.path.join(EP_DIR, "assets", "glb")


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
TOTAL_FRAMES = max(40, int(round(DUR * FPS)))
X_AXIS = Vector((1, 0, 0))


def F(sec):
    return max(1, min(TOTAL_FRAMES, int(round(sec * FPS)) + 1))


def seg_range(idx):
    s = SEGS[min(idx, len(SEGS) - 1)]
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
# Reset & Configure Blender 5.2 EEVEE + AgX Medium High Contrast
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

try:
    scn.view_settings.view_transform = "AgX"
    try:
        scn.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scn.view_settings.exposure = 0.22
except Exception:
    scn.view_settings.view_transform = "Standard"
    scn.view_settings.exposure = -0.05

world = bpy.data.worlds.new("BallisticsWorld")
scn.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.05, 0.08, 0.13, 1.0)
    bg.inputs[1].default_value = 0.22


# ---------------------------------------------------------------------------
# Helpers: Procedural PBR Materials, Primitives, GLB Importer, Keyframing
# ---------------------------------------------------------------------------
def make_mat(name, color, rough=0.5, metallic=0.0, emission=None, em_strength=0.0,
             alpha=1.0, coat=0.0, bump_scale=0.0, bump_str=0.0):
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


def make_lab_floor_mat():
    m = bpy.data.materials.new("BallisticsEpoxyFloor")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.28
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 2.6
    brick.inputs["Mortar Size"].default_value = 0.012
    brick.inputs["Brick Width"].default_value = 0.65
    brick.inputs["Row Height"].default_value = 0.65
    brick.inputs["Color1"].default_value = (0.16, 0.19, 0.23, 1.0)
    brick.inputs["Color2"].default_value = (0.13, 0.16, 0.20, 1.0)
    brick.inputs["Mortar"].default_value = (0.06, 0.08, 0.10, 1.0)
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.14
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(brick.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def make_armor_poster_mat():
    """Procedural glowing 4-layer ballistic armor diagram lightbox for back wall."""
    import numpy as np
    w, h = 768, 384
    arr = np.zeros((h, w, 4), dtype=np.float32)
    arr[:, :, 0] = 0.03; arr[:, :, 1] = 0.06; arr[:, :, 2] = 0.11; arr[:, :, 3] = 1.0

    # Grid lines
    arr[::32, :, :3] += 0.035
    arr[:, ::32, :3] += 0.035

    # 4 color-coded armor layer vertical bars matching our Sculta plates!
    colors = [
        (0.84, 0.88, 0.94),  # Ceramic
        (0.95, 0.72, 0.14),  # Aramid / Kevlar
        (0.16, 0.84, 0.92),  # Vertex
        (0.42, 0.76, 1.00),  # UHMWPE
    ]
    for i, c in enumerate(colors):
        x0 = 60 + i * 168
        x1 = x0 + 128
        y0, y1 = 80, 304
        arr[y0:y1, x0:x1, 0] = c[0] * 0.75
        arr[y0:y1, x0:x1, 1] = c[1] * 0.75
        arr[y0:y1, x0:x1, 2] = c[2] * 0.75
        # Border highlight
        arr[y0:y0+6, x0:x1, :3] = c
        arr[y1-6:y1, x0:x1, :3] = c
        arr[y0:y1, x0:x0+6, :3] = c
        arr[y0:y1, x1-6:x1, :3] = c
        # Progress step dots below bar
        arr[38:60, x0+40:x1-40, :3] = c

    # Red ballistic trajectory line cutting through layers 1-3 and stopping inside layer 4
    arr[186:198, 20:625, 0] = 1.0
    arr[186:198, 20:625, 1] = 0.28
    arr[186:198, 20:625, 2] = 0.08
    # Impact dot inside UHMWPE
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - 625) ** 2 + (yy - 192) ** 2)
    arr[d < 20, :3] = (1.0, 0.45, 0.12)
    arr[(d >= 20) & (d < 30), :3] = (0.35, 0.90, 1.0)

    # Outer frame border
    arr[:8, :, :3] = (0.28, 0.65, 0.90)
    arr[-8:, :, :3] = (0.28, 0.65, 0.90)
    arr[:, :8, :3] = (0.28, 0.65, 0.90)
    arr[:, -8:, :3] = (0.28, 0.65, 0.90)

    img = bpy.data.images.new("ArmorPoster", width=w, height=h)
    img.pixels.foreach_set(arr.ravel())
    img.pack()
    m = bpy.data.materials.new("ArmorLightbox")
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 2.0
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def key_vis(obj, frame, visible):
    obj.hide_render = not visible
    obj.hide_viewport = not visible
    obj.keyframe_insert("hide_render", frame=frame)
    obj.keyframe_insert("hide_viewport", frame=frame)


def key_vis_tree(root_obj, frame, visible):
    key_vis(root_obj, frame, visible)
    for ch in root_obj.children_recursive:
        key_vis(ch, frame, visible)


def key_alpha(mat, frame, val):
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf:
        bsdf.inputs["Alpha"].default_value = val
        bsdf.inputs["Alpha"].keyframe_insert("default_value", frame=frame)


def key_emission(mat, frame, color, strength):
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Color"].keyframe_insert("default_value", frame=frame)
        bsdf.inputs["Emission Strength"].default_value = strength
        bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=frame)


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


def import_sculta_glb(filename, root_name, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), parent=None):
    """Import a watertight Sculta .glb asset under a clean transform Empty root."""
    fpath = os.path.join(GLB_DIR, filename)
    if not os.path.exists(fpath):
        raise FileNotFoundError(f"Missing Sculta asset: {fpath}")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=fpath)
    added = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(root_name, None)
    scn.collection.objects.link(root)
    root.location = Vector(loc)
    root.rotation_euler = Euler(rot)
    root.scale = Vector(scale)
    if parent is not None:
        root.parent = parent
    for o in added:
        if o.parent is None:
            o.parent = root
        if o.type == "MESH" and o.data:
            for poly in o.data.polygons:
                poly.use_smooth = False
    print(f"[SCULTA] Imported {filename} -> {root_name} ({len(added)} objects)", flush=True)
    return root


# ---------------------------------------------------------------------------
# 1. Dressed Indoor Ballistics Testing Lab (Walls, Stripes, Acoustic Panels, Sculta Props)
# ---------------------------------------------------------------------------
floor_mat = make_lab_floor_mat()
wall_mat = make_mat("LabWall", (0.14, 0.17, 0.22), rough=0.80, bump_scale=30.0, bump_str=0.08)
foam_mat = make_mat("AcousticFoam", (0.09, 0.11, 0.14), rough=0.92, bump_scale=85.0, bump_str=0.22)
steel_mat = make_mat("LabSteel", (0.42, 0.46, 0.52), rough=0.28, metallic=0.90)
rubber_mat = make_mat("BallisticRubber", (0.05, 0.055, 0.065), rough=0.88)
yellow_line = make_mat("RangeYellow", (0.95, 0.72, 0.08), rough=0.45)
cyan_led = make_mat("CyanAccentLED", (0.15, 0.88, 1.0), emission=(0.12, 0.82, 1.0), em_strength=3.2)
amber_led = make_mat("AmberAccentLED", (1.0, 0.56, 0.12), emission=(1.0, 0.52, 0.10), em_strength=2.6)
ear_mat = make_mat("EarMuff", (0.12, 0.14, 0.18), rough=0.55)

# Room shell
add_box("Floor", (0, 0, -0.05), (8.6, 7.6, 0.1), floor_mat)
add_box("Ceiling", (0, 0, 3.25), (8.6, 7.6, 0.1), make_mat("LabCeil", (0.20, 0.22, 0.26), rough=0.86))
add_box("BackWall", (0, 2.65, 1.6), (8.6, 0.15, 3.3), wall_mat)
add_box("LeftWall", (-3.2, 0, 1.6), (0.15, 7.6, 3.3), wall_mat)
add_box("RightWall", (2.55, 0, 1.6), (0.15, 7.6, 3.3), wall_mat)

# Firing-line & target-line safety floor stripes
add_box("FiringLine", (-0.98, 0.0, 0.004), (0.06, 4.2, 0.006), yellow_line)
add_box("TargetLine", (0.18, 0.0, 0.004), (0.05, 4.2, 0.006), yellow_line)

# Ballistic rubber trap backstop behind rig (+X wall)
for i in range(7):
    add_box(f"TrapBaffle_{i}", (2.18, -1.6 + i * 0.52, 1.35), (0.18, 0.42, 2.5), rubber_mat)
add_box("TrapRailTop", (2.06, 0.0, 2.60), (0.10, 3.9, 0.08), yellow_line)
add_box("TrapRailBot", (2.06, 0.0, 0.10), (0.10, 3.9, 0.08), yellow_line)

# Acoustic ribbed foam slats along back wall + LED accent trim
for i in range(12):
    add_box(f"AcousticSlat_{i}", (-2.5 + i * 0.46, 2.54, 1.55), (0.28, 0.05, 2.9), foam_mat)
add_box("BackLED_Top", (0.0, 2.48, 2.82), (5.2, 0.04, 0.04), cyan_led)
add_box("BackLED_Low", (0.0, 2.48, 0.92), (5.2, 0.04, 0.03), amber_led)
add_box("SideLED_Backstop", (2.04, 2.2, 1.6), (0.04, 0.04, 2.6), amber_led)

# Glowing 4-layer Armor Spec Lightbox Poster on back wall
add_box("ArmorPosterFrame", (0.42, 2.50, 1.92), (1.76, 0.06, 0.94), steel_mat)
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.42, 2.46, 1.92), rotation=(math.pi / 2, 0, 0))
ap = bpy.context.active_object; ap.name = "ArmorPosterPlane"; ap.scale = (1.64, 0.82, 1.0)
ap.data.materials.append(make_armor_poster_mat())

# Ceiling linear studio LEDs
for lx in (-0.95, 0.75):
    add_box(f"CeilLED_{lx}", (lx, 0.15, 3.16), (0.24, 2.8, 0.04),
            make_mat(f"ShopLED_{lx}", (1, 1, 1), emission=(0.92, 0.96, 1.0), em_strength=3.2))

# Sculta-built Lab Environment Props!
import_sculta_glb("lab_table.glb", "Sculta_LabTable", loc=(-0.22, 1.95, 0.0))
import_sculta_glb("ammo_crate.glb", "Sculta_AmmoCrate_Bench", loc=(-0.62, 1.95, 0.86), rot=(0, 0, math.radians(16)))
import_sculta_glb("ammo_crate.glb", "Sculta_AmmoCrate_Floor", loc=(1.12, 1.62, 0.0), rot=(0, 0, math.radians(-22)))

# Ballistic Chronograph mounted on sleek steel pedestal right along bullet trajectory!
add_cyl("ChronoBase", (-0.20, 0.0, 0.02), 0.16, 0.04, steel_mat)
add_cyl("ChronoPost", (-0.20, 0.0, 0.52), 0.022, 1.00, steel_mat)
add_box("ChronoPad", (-0.20, 0.0, 1.03), (0.24, 0.18, 0.025), rubber_mat)
import_sculta_glb("chrono_gate.glb", "Sculta_ChronoGate", loc=(-0.20, 0.0, 1.04))

# Sculta heavy steel ballistic armor test rig
ballistic_rig = import_sculta_glb("ballistic_rig.glb", "Sculta_BallisticRig", loc=(0.58, 0.0, 0.0))

# Warm amber key vs cool cyan rim lighting (crisp Zack D separation!)
add_area("KeyLight", (-2.0, -2.6, 2.60), (0.05, 0.25, 1.24), 255.0, 1.8, (1.0, 0.91, 0.78))
add_area("RimLight", (1.95, 1.35, 2.25), (0.35, 0.05, 1.24), 220.0, 1.3, (0.42, 0.84, 1.0))
add_area("FillLight", (1.6, -2.5, 1.55), (-0.15, 0.25, 1.18), 58.0, 2.2, (0.76, 0.88, 1.0))
add_area("RigAccent", (0.58, -1.25, 1.95), (0.58, 0.0, 1.24), 75.0, 0.85, (1.0, 0.94, 0.84))


# ---------------------------------------------------------------------------
# 2. REAL MPFB2 Human Characters (Shooter + Ballistics Engineer/Host!)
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
    info["phenotype"].update(gender=gender, age=age, weight=weight, muscle=0.58, height=0.5)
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
    try:
        import numpy as np
        units_dir = os.path.join(mpfb_data_dir(), "targets", "expression", "units")
        race_dirs = glob.glob(os.path.join(units_dir, "*"))
        if not race_dirs:
            return False
        race_dir = race_dirs[0]
        me = body.data; n = len(me.vertices)
        if me.shape_keys is None:
            body.shape_key_add(name="Basis", from_mix=False)
        ref = np.empty(n * 3, np.float32)
        me.shape_keys.reference_key.data.foreach_get("co", ref)
        ref = ref.reshape(-1, 3)

        recipes = {
            "smile": [("mouth-corner-puller", 1.2)],
            "focus": [("eyebrows-left-inner-down", 0.9), ("eyebrows-right-inner-down", 0.9)],
            "blink": [("eye-left-closure", 1.0), ("eye-right-closure", 1.0)],
        }
        added = 0
        for key_name, items in recipes.items():
            delta = np.zeros((n, 3), np.float32); found_any = False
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


def relax_fingers(rig, amt=0.42):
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
    step = max(10, FPS // 2)
    for fr in range(1, TOTAL_FRAMES + 1, step):
        t = fr / FPS
        br = math.sin(t * 2.0 + ph)
        sw = math.sin(t * 0.8 + ph)
        set_bone_world(rig, fr, "spine_01", x=0.012 * br, y=-0.010 * sw, z=0.014 * sw)
        set_bone_world(rig, fr, "clavicle_l", y=-0.020 * br)
        set_bone_world(rig, fr, "clavicle_r", y=0.020 * br)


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


# Build Tactical Shooter MPFB2 (standing at firing line facing +X!)
shooter_rig, shooter_body = build_mpfb_human(
    "Shooter", gender=1.0, age=0.38, weight=0.52,
    skin_kws=["young_caucasian_male", "caucasian_male", "male"],
    hair_kws=["short02", "short01", "short"],
    shirt_col=(0.14, 0.18, 0.24),
    pants_col=(0.10, 0.11, 0.14),
    hair_col=(0.08, 0.05, 0.03),
)
shooter_rig.location = (-1.34, 0.06, 0.0)
shooter_rig.rotation_euler = (0, 0, math.pi / 2)

# Build Ballistics Engineer / Host MPFB2 (standing near bench, presenting armor stack!)
host_rig, host_body = build_mpfb_human(
    "Host", gender=1.0, age=0.46, weight=0.48,
    skin_kws=["middleage_caucasian_male", "young_caucasian_male", "male"],
    hair_kws=["short03", "short04", "short"],
    shirt_col=(0.09, 0.34, 0.58),
    pants_col=(0.07, 0.08, 0.11),
    hair_col=(0.16, 0.12, 0.08),
)
host_rig.location = (0.28, 1.48, 0.0)
host_rig.rotation_euler = (0, 0, math.radians(-22))

f0_s, f0_e = seg_range(0)
f1_s, f1_e = seg_range(1)
f2_s, f2_e = seg_range(2)
f3_s, f3_e = seg_range(3)
f4_s, f4_e = seg_range(4)
f5_s, f5_e = seg_range(5)
f6_s, f6_e = seg_range(6)

for rig, body, sd in ((shooter_rig, shooter_body, 2), (host_rig, host_body, 9)):
    relax_fingers(rig, 0.44)
    add_breathing_idle(rig, seed=sd)
    if try_add_face_keys(body):
        key_face(body, "blink", 1, 0.0)
        for bf in range(F(1.6 + sd * 0.3), TOTAL_FRAMES - 8, int(FPS * 3.1)):
            key_face(body, "blink", bf, 0.0)
            key_face(body, "blink", bf + 2, 1.0)
            key_face(body, "blink", bf + 5, 0.0)

key_face(shooter_body, "focus", 1, 0.9)
key_face(host_body, "smile", F(f1_s + 1.0), 0.75)
key_face(host_body, "smile", F(f5_e - 0.5), 1.25)

# Shooter two-handed tactical pistol stance + recoil kick!
set_arm(shooter_rig, 1, "R", fwd=-1.38, spread=-0.04, wrap=0.05, elbow=-0.08)
set_arm(shooter_rig, 1, "L", fwd=-1.34, spread=-0.06, wrap=-0.10, elbow=-0.18)
set_bone_world(shooter_rig, 1, "neck_01", x=0.04, z=-0.04)
# Recoil snap at shot
t_fire = f0_s + 0.55
set_arm(shooter_rig, F(t_fire - 0.06), "R", fwd=-1.38, spread=-0.04, wrap=0.05, elbow=-0.08)
set_arm(shooter_rig, F(t_fire + 0.12), "R", fwd=-1.60, spread=-0.04, wrap=0.05, elbow=-0.18)
set_arm(shooter_rig, F(t_fire + 0.45), "R", fwd=-1.38, spread=-0.04, wrap=0.05, elbow=-0.08)

# Host gestures cleanly toward the armor stack as layers explode!
set_arm(host_rig, 1, "L", fwd=0.08, spread=0.04, wrap=0.0, elbow=-0.25)
set_arm(host_rig, 1, "R", fwd=-0.12, spread=0.06, wrap=0.04, elbow=-0.52)
set_arm(host_rig, F(f1_s + 1.2), "R", fwd=-0.68, spread=0.22, wrap=0.06, elbow=-0.35)
set_arm(host_rig, F(f1_e - 0.6), "R", fwd=-0.52, spread=0.18, wrap=0.04, elbow=-0.42)
set_bone_world(host_rig, F(f1_s + 1.0), "neck_01", x=0.08, z=-0.32)
set_arm(host_rig, F(f6_s), "R", fwd=-0.10, spread=0.05, wrap=0.0, elbow=-0.40)


# ---------------------------------------------------------------------------
# 3. Sculta Hero Assets: Pistol, Bullets, Shell Casing & 4-Layer Armor Stack
# ---------------------------------------------------------------------------
ARMOR_Y = 0.0
ARMOR_Z = 1.24
STACK_ORIGIN = Vector((0.58, ARMOR_Y, ARMOR_Z))

# Pistol aligned cleanly at Shooter's raised hand aiming +X toward chrono & armor rig
pistol = import_sculta_glb("pistol_hero.glb", "Sculta_Pistol", loc=(-0.74, 0.02, 1.22))
pistol.location = Vector((-0.74, 0.02, 1.22)); pistol.rotation_euler = (0, 0, 0)
pistol.keyframe_insert("location", frame=1); pistol.keyframe_insert("rotation_euler", frame=1)
pistol.keyframe_insert("location", frame=F(t_fire - 0.06)); pistol.keyframe_insert("rotation_euler", frame=F(t_fire - 0.06))
pistol.location = Vector((-0.80, 0.02, 1.25)); pistol.rotation_euler = (0, -0.22, 0)
pistol.keyframe_insert("location", frame=F(t_fire + 0.10)); pistol.keyframe_insert("rotation_euler", frame=F(t_fire + 0.10))
pistol.location = Vector((-0.74, 0.02, 1.22)); pistol.rotation_euler = (0, 0, 0)
pistol.keyframe_insert("location", frame=F(t_fire + 0.45)); pistol.keyframe_insert("rotation_euler", frame=F(t_fire + 0.45))

# Brass shell casing ejecting upward-right from pistol slide
casing = import_sculta_glb("shell_casing.glb", "Sculta_ShellCasing", loc=(-0.68, 0.02, 1.26), scale=(1.1, 1.1, 1.1))
key_vis_tree(casing, 1, False)
key_vis_tree(casing, F(t_fire + 0.05), True)
casing.location = (-0.68, -0.02, 1.27); casing.rotation_euler = (0, 0, 0)
casing.keyframe_insert("location", frame=F(t_fire + 0.05)); casing.keyframe_insert("rotation_euler", frame=F(t_fire + 0.05))
casing.location = (-0.74, -0.24, 1.56); casing.rotation_euler = (2.2, 4.1, 1.5)
casing.keyframe_insert("location", frame=F(t_fire + 0.45)); casing.keyframe_insert("rotation_euler", frame=F(t_fire + 0.45))
casing.location = (-0.82, -0.45, 0.03); casing.rotation_euler = (4.8, 9.2, 3.6)
casing.keyframe_insert("location", frame=F(t_fire + 1.10)); casing.keyframe_insert("rotation_euler", frame=F(t_fire + 1.10))
key_vis_tree(casing, F(f1_s), False)

# Tapered cinematic muzzle flash cone + core burst + momentary warm point light
muzzle_mat = make_mat("MuzzleFlash", (1.0, 0.62, 0.14), emission=(1.0, 0.48, 0.06), em_strength=7.5, alpha=0.90)
bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.068, radius2=0.008, depth=0.22,
                                location=(-0.48, 0.02, 1.245), rotation=(0, math.pi / 2, 0))
muzzle_cone = bpy.context.active_object; muzzle_cone.name = "MuzzleFlashCone"; muzzle_cone.data.materials.append(muzzle_mat)
bpy.ops.object.shade_smooth()
muzzle_core = bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.048, location=(-0.56, 0.02, 1.245))
muzzle_ball = bpy.context.active_object; muzzle_ball.name = "MuzzleFlashBall"; muzzle_ball.data.materials.append(muzzle_mat)
muzzle_ld = bpy.data.lights.new("MuzzleLight", "POINT")
muzzle_ld.energy = 140.0; muzzle_ld.color = (1.0, 0.64, 0.22); muzzle_ld.shadow_soft_size = 0.08
muzzle_light = bpy.data.objects.new("MuzzleLight", muzzle_ld); scn.collection.objects.link(muzzle_light)
muzzle_light.location = (-0.54, 0.02, 1.25)

for mo in (muzzle_cone, muzzle_ball, muzzle_light):
    key_vis(mo, 1, False)
    key_vis(mo, F(t_fire), True)
    key_vis(mo, F(t_fire + 0.24), False)

# Hero Bullets (intact sleek copper ogive -> deformed mushroomed hot slug!)
bullet_intact = import_sculta_glb("bullet_intact.glb", "Sculta_BulletIntact", loc=(-0.54, ARMOR_Y, ARMOR_Z), scale=(1.45, 1.45, 1.45))
bullet_deformed = import_sculta_glb("bullet_deformed.glb", "Sculta_BulletDeformed", loc=(0.31, ARMOR_Y, ARMOR_Z), scale=(1.55, 1.55, 1.55))

# Glowing orange tracer/heat wake behind moving bullet
wake_mat = make_mat("BulletWake", (1.0, 0.50, 0.08), emission=(1.0, 0.42, 0.06), em_strength=4.5, alpha=0.58)
wake_trail = add_cyl("BulletWake", (0, 0, 0), 0.013, 0.24, wake_mat, rot=(0, math.pi / 2, 0), seg=16)
wake_trail.parent = bullet_intact
wake_trail.location = (-0.11, 0, 0)

# Armor Stack Root & all 5 Sculta plates (outer vest + 4 interior layers!)
stack_root = bpy.data.objects.new("ArmorStackRoot", None)
scn.collection.objects.link(stack_root)
stack_root.location = STACK_ORIGIN
stack_root.scale = Vector((1.18, 1.18, 1.18))

outer_vest = import_sculta_glb("jacket_outer_shell.glb", "Sculta_OuterVest", loc=(-0.058, 0, 0), parent=stack_root)
layer_cer = import_sculta_glb("layer_ceramic.glb", "Sculta_Layer1_Ceramic", loc=(-0.025, 0, 0), parent=stack_root)
layer_kev = import_sculta_glb("layer_aramid.glb", "Sculta_Layer2_Aramid", loc=(0.005, 0, 0), parent=stack_root)
layer_vtx = import_sculta_glb("layer_vertex.glb", "Sculta_Layer3_Vertex", loc=(0.032, 0, 0), parent=stack_root)
layer_pe  = import_sculta_glb("layer_uhmwpe.glb", "Sculta_Layer4_UHMWPE", loc=(0.068, 0, 0), parent=stack_root)

# Macro Cutaway Dome (balanced soft interior lights, shadows ON so zero white blowout!)
MACRO_CENTER = Vector((0.58, ARMOR_Y, ARMOR_Z))
bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=1.35, location=MACRO_CENTER)
macro_dome = bpy.context.active_object; macro_dome.name = "MacroCutawayDome"
macro_dome.data.materials.append(make_mat("MacroDomeMat", (0.012, 0.024, 0.048), rough=1.0,
                                          emission=(0.012, 0.028, 0.058), em_strength=0.9))
macro_dome.visible_shadow = True
bm = bmesh.new(); bm.from_mesh(macro_dome.data); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(macro_dome.data); bm.free()

macro_key = add_area("MacroKey", (0.28, -0.78, 1.56), MACRO_CENTER, 2.6, 0.55, (1.0, 0.94, 0.86))
macro_rim = add_area("MacroRim", (0.98, 0.48, 1.48), MACRO_CENTER, 2.1, 0.48, (0.48, 0.86, 1.0))

for mo in (macro_dome, macro_key, macro_rim):
    key_vis(mo, 1, False)
    key_vis(mo, F(f2_s - 0.15), True)
    key_vis(mo, F(f6_s - 0.10), False)

# Cleanly hide characters + rig uprights during macro cutaway so ZERO silhouette/bars block layers!
for bg_root in (shooter_rig, host_rig, ballistic_rig, pistol):
    key_vis_tree(bg_root, 1, True)
    key_vis_tree(bg_root, F(f2_s - 0.15), False)
    key_vis_tree(bg_root, F(f6_s - 0.10), True)

# Ceramic shatter shards (white hex/angular chips flying off ceramic strike!)
rng = random.Random(2026)
shard_mat = make_mat("CeramicShard", (0.90, 0.93, 0.96), rough=0.22, metallic=0.05,
                     emission=(0.25, 0.28, 0.34), em_strength=0.3)
ceramic_shards = []
for i in range(14):
    ang = (i / 14.0) * math.tau + rng.uniform(-0.18, 0.18)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=rng.uniform(0.012, 0.024), depth=0.010,
                                        location=(0.26, 0.0, ARMOR_Z), rotation=(0, math.pi / 2, rng.uniform(0, 3)))
    sh = bpy.context.active_object; sh.name = f"CeramicShard_{i}"; sh.data.materials.append(shard_mat)
    ceramic_shards.append((sh, ang, rng.uniform(0.10, 0.24), rng.uniform(-0.08, 0.14)))

# Spark burst spheres at ceramic impact
spark_mat = make_mat("ImpactSpark", (1.0, 0.72, 0.18), emission=(1.0, 0.58, 0.10), em_strength=8.5)
sparks = []
for i in range(12):
    ang = (i / 12.0) * math.tau
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.0085, location=(0.27, 0.0, ARMOR_Z))
    sp = bpy.context.active_object; sp.name = f"Spark_{i}"; sp.data.materials.append(spark_mat)
    sparks.append((sp, ang, rng.uniform(0.08, 0.22)))

# Concentric amber kinetic energy ripple rings on Aramid / Kevlar face!
kev_ring_mat = make_mat("KevlarEnergyRing", (1.0, 0.76, 0.18), emission=(1.0, 0.68, 0.12), em_strength=5.2, alpha=0.0)
kev_rings = []
for i in range(3):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.045, minor_radius=0.0055,
                                     location=(0.46, ARMOR_Y, ARMOR_Z), rotation=(0, math.pi / 2, 0))
    kr = bpy.context.active_object; kr.name = f"KevlarRipple_{i}"; kr.data.materials.append(kev_ring_mat)
    kev_rings.append(kr)

# Cyan shockwave ring on Vertex composite impact (aligned right on scaled layer_vertex front face!)
vtx_ring_mat = make_mat("VertexShockRing", (0.18, 0.94, 1.0), emission=(0.14, 0.88, 1.0), em_strength=5.8, alpha=0.0)
bpy.ops.mesh.primitive_torus_add(major_radius=0.052, minor_radius=0.0065,
                                 location=(0.665, ARMOR_Y, ARMOR_Z), rotation=(0, math.pi / 2, 0))
vtx_ring = bpy.context.active_object; vtx_ring.name = "VertexShockRing"; vtx_ring.data.materials.append(vtx_ring_mat)

# Molten UHMWPE capture collar: vivid molten orange (no AgX whiteout!) -> cools crystal-blue!
melt_mat = make_mat("UHMWPEMelt", (1.0, 0.30, 0.04), rough=0.18, coat=0.9,
                    emission=(1.0, 0.28, 0.02), em_strength=2.8, alpha=0.92)
bpy.ops.mesh.primitive_torus_add(major_radius=0.036, minor_radius=0.017,
                                 location=(0.888, ARMOR_Y, ARMOR_Z), rotation=(0, math.pi / 2, 0))
melt_collar = bpy.context.active_object; melt_collar.name = "UHMWPEMeltCollar"
melt_collar.data.materials.append(melt_mat); bpy.ops.object.shade_smooth()


# ---------------------------------------------------------------------------
# 4. Animate Complete 7-Beat Ballistic Physics Timeline!
# ---------------------------------------------------------------------------
def key_loc(obj, sec, pos):
    obj.location = Vector(pos)
    obj.keyframe_insert("location", frame=F(sec))


def key_scale(obj, sec, sc):
    obj.scale = Vector(sc) if isinstance(sc, (tuple, list)) else Vector((sc, sc, sc))
    obj.keyframe_insert("scale", frame=F(sec))


# A) Outer Vest peel away & 4 Sculta plates fan out smoothly!
key_loc(outer_vest, 0.0, (-0.058, 0, 0))
key_loc(outer_vest, f1_s + 0.35, (-0.058, 0, 0))
key_loc(outer_vest, f1_s + 2.2, (-0.24, 0, 0.56))
key_vis_tree(outer_vest, 1, True)
key_vis_tree(outer_vest, F(f1_s + 2.4), False)
key_vis_tree(outer_vest, F(f6_s + 0.6), True)
key_loc(outer_vest, f6_s + 0.6, (-0.24, 0, 0.56))
key_loc(outer_vest, f6_e, (-0.058, 0, 0))

layer_defs = [
    (layer_cer, -0.025, -0.27),
    (layer_kev,  0.005, -0.09),
    (layer_vtx,  0.032,  0.09),
    (layer_pe,   0.068,  0.28),
]
for lobj, x_closed, x_open in layer_defs:
    key_loc(lobj, 0.0, (x_closed, 0, 0))
    key_loc(lobj, f1_s + 0.8, (x_closed, 0, 0))
    key_loc(lobj, f1_s + 2.8, (x_open, 0, 0))
    key_loc(lobj, f5_e, (x_open, 0, 0))
    key_loc(lobj, f6_e, (x_closed, 0, 0))

# Kevlar plate physically bulges/flexes backward (+X) on impact in Beat 3!
t_kev_hit = f3_s + (f3_e - f3_s) * 0.22
key_loc(layer_kev, t_kev_hit - 0.1, (-0.09, 0, 0))
key_loc(layer_kev, t_kev_hit + 0.45, (-0.042, 0, 0))
key_loc(layer_kev, f3_e - 0.4, (-0.09, 0, 0))

# B) Intact copper bullet flight (Beat 0 firing -> Beat 1 hover -> Beat 2 slams Ceramic!)
t_cer_hit = f2_s + (f2_e - f2_s) * 0.30
key_vis_tree(bullet_intact, 1, False)
key_vis_tree(bullet_intact, F(t_fire), True)
key_loc(bullet_intact, t_fire, (-0.54, ARMOR_Y, ARMOR_Z))
key_loc(bullet_intact, t_fire + 0.55, (-0.20, ARMOR_Y, ARMOR_Z))  # right through chrono_gate!
key_loc(bullet_intact, f0_e, (0.04, ARMOR_Y, ARMOR_Z))
key_loc(bullet_intact, f1_e, (0.14, ARMOR_Y, ARMOR_Z))
key_loc(bullet_intact, t_cer_hit, (0.26, ARMOR_Y, ARMOR_Z))
key_vis_tree(bullet_intact, F(t_cer_hit + 0.04), False)

# C) Mushroomed deformed bullet takes over from Ceramic -> Kevlar -> Vertex -> UHMWPE trap!
t_vtx_hit = f4_s + (f4_e - f4_s) * 0.32
t_pe_hit = f5_s + (f5_e - f5_s) * 0.36

key_vis_tree(bullet_deformed, 1, False)
key_vis_tree(bullet_deformed, F(t_cer_hit), True)
key_loc(bullet_deformed, t_cer_hit, (0.27, ARMOR_Y, ARMOR_Z))
key_loc(bullet_deformed, f2_e, (0.37, ARMOR_Y, ARMOR_Z))
key_loc(bullet_deformed, t_kev_hit, (0.45, ARMOR_Y, ARMOR_Z))
key_loc(bullet_deformed, f3_e, (0.56, ARMOR_Y, ARMOR_Z))
key_loc(bullet_deformed, t_vtx_hit, (0.665, ARMOR_Y, ARMOR_Z))
key_loc(bullet_deformed, f4_e, (0.78, ARMOR_Y, ARMOR_Z))
key_loc(bullet_deformed, t_pe_hit, (0.882, ARMOR_Y, ARMOR_Z))
key_loc(bullet_deformed, f5_e, (0.896, ARMOR_Y, ARMOR_Z))  # STOPPED DEAD inside UHMWPE!
key_vis_tree(bullet_deformed, F(f6_s + 0.4), False)

# D) Ceramic shatter shards & hot sparks
for sh, ang, dist, dx in ceramic_shards:
    key_vis(sh, 1, False)
    key_vis(sh, F(t_cer_hit), True)
    key_loc(sh, t_cer_hit, (0.25, 0.0, ARMOR_Z))
    key_loc(sh, f2_e, (0.25 + dx, math.cos(ang) * dist, ARMOR_Z + math.sin(ang) * dist))
    sh.rotation_euler = (ang, 2.6, ang * 1.4); sh.keyframe_insert("rotation_euler", frame=F(f2_e))
    key_vis(sh, F(f3_s + 0.5), False)

for sp, ang, dist in sparks:
    key_vis(sp, 1, False)
    key_vis(sp, F(t_cer_hit), True)
    key_loc(sp, t_cer_hit, (0.26, 0.0, ARMOR_Z))
    key_loc(sp, t_cer_hit + 0.75, (0.20, math.cos(ang) * dist, ARMOR_Z + math.sin(ang) * dist))
    key_vis(sp, F(t_cer_hit + 0.9), False)

# E) Kevlar concentric kinetic energy spread ripples (vivid amber ring wave!)
key_alpha(kev_ring_mat, 1, 0.0)
key_alpha(kev_ring_mat, F(t_kev_hit), 0.95)
key_alpha(kev_ring_mat, F(t_kev_hit + 1.2), 0.85)
key_alpha(kev_ring_mat, F(f3_e - 0.2), 0.0)
for i, kr in enumerate(kev_rings):
    key_vis(kr, 1, False)
    ts = t_kev_hit + i * 0.25
    key_vis(kr, F(ts), True)
    key_scale(kr, ts, 0.45)
    key_scale(kr, f3_e - 0.2, 3.0 + i * 0.45)
    key_vis(kr, F(f4_s + 0.2), False)

# F) Vertex composite cyan shock ring!
key_vis(vtx_ring, 1, False)
key_vis(vtx_ring, F(t_vtx_hit), True)
key_scale(vtx_ring, t_vtx_hit, 0.45)
key_scale(vtx_ring, f4_e - 0.2, 3.0)
key_alpha(vtx_ring_mat, 1, 0.0)
key_alpha(vtx_ring_mat, F(t_vtx_hit), 0.95)
key_alpha(vtx_ring_mat, F(t_vtx_hit + 0.9), 0.85)
key_alpha(vtx_ring_mat, F(f4_e), 0.0)
key_vis(vtx_ring, F(f5_s + 0.2), False)

# G) Molten UHMWPE capture collar: fiery molten orange -> cools crystal-blue lock!
key_vis(melt_collar, 1, False)
key_vis(melt_collar, F(t_pe_hit), True)
key_scale(melt_collar, t_pe_hit, 0.28)
key_scale(melt_collar, t_pe_hit + 1.2, 1.35)
key_emission(melt_mat, t_pe_hit, (1.0, 0.26, 0.02), 3.0)
key_emission(melt_mat, f5_e - 0.6, (0.20, 0.78, 1.0), 1.6)
key_vis(melt_collar, F(f6_s + 0.4), False)


# ---------------------------------------------------------------------------
# 5. Seamless 7-Beat Camera Journey + Shallow DoF Focus Tracking!
# ---------------------------------------------------------------------------
cam_data = bpy.data.cameras.new("MainCam")
cam_data.lens = 35.0
cam_obj = bpy.data.objects.new("MainCam", cam_data)
scn.collection.objects.link(cam_obj)
scn.camera = cam_obj

tgt = bpy.data.objects.new("CamTarget", None)
scn.collection.objects.link(tgt)
cam_data.dof.use_dof = True
cam_data.dof.focus_object = tgt
cam_data.dof.aperture_fstop = 3.2


def key_cam(sec, pos, target, lens=35.0):
    fr = F(sec)
    cam_obj.location = Vector(pos)
    cam_obj.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = lens
    tgt.location = Vector(target)
    cam_obj.keyframe_insert("location", frame=fr)
    cam_obj.keyframe_insert("rotation_euler", frame=fr)
    cam_data.keyframe_insert("lens", frame=fr)
    tgt.keyframe_insert("location", frame=fr)


OPEN_POS = (-0.34, -3.72, 1.48)
OPEN_TGT = (-0.32, 0.18, 1.22)

# Beat 0: Full establishing lab — Shooter, pistol, chrono, Host & rig ALL in frame!
key_cam(0.0, OPEN_POS, OPEN_TGT, lens=28)
key_cam(t_fire + 0.35, (-0.30, -3.05, 1.44), (-0.22, 0.08, 1.24), lens=32)
key_cam(f0_e, (0.14, -2.35, 1.38), (0.34, 0.06, 1.24), lens=38)

# Beat 1: Outer shell peels off & 4 Sculta layers fan apart (show Host MPFB2 + 4 layers!)
key_cam(f1_s + 1.6, (0.30, -1.98, 1.42), (0.48, 0.14, 1.26), lens=38)
key_cam(f1_e, (0.36, -1.42, 1.36), (0.54, 0.0, 1.24), lens=42)

# Beat 2: Unobstructed macro dive into Ceramic hex impact & bullet deformation
key_cam(f2_s + 1.2, (0.04, -0.82, 1.30), (0.29, 0.0, 1.24), lens=46)
key_cam(f2_e, (0.30, -0.78, 1.28), (0.36, 0.0, 1.24), lens=46)

# Beat 3: Golden Aramid / Kevlar stretch & energy ripples (3/4 front-left angle!)
key_cam(f3_s + 2.0, (0.20, -0.84, 1.32), (0.48, 0.0, 1.24), lens=45)
key_cam(f3_e, (0.42, -0.80, 1.30), (0.52, 0.0, 1.24), lens=45)

# Beat 4: Vertex updated composite layer + cyan shockwave (crystal clear view!)
key_cam(f4_s + 1.8, (0.38, -0.78, 1.30), (0.68, 0.0, 1.24), lens=46)
key_cam(f4_e, (0.54, -0.76, 1.30), (0.72, 0.0, 1.24), lens=46)

# Beat 5: UHMWPE molten polyethylene capture & solid lock hero close-up
key_cam(f5_s + 2.0, (0.60, -0.76, 1.30), (0.89, 0.0, 1.24), lens=48)
key_cam(f5_e, (0.74, -0.78, 1.32), (0.89, 0.0, 1.24), lens=46)

# Beat 6: Seamless loop pull-back returning to EXACT opening frame!
key_cam(f6_s + 1.0, (0.12, -2.55, 1.44), (0.04, 0.14, 1.24), lens=32)
key_cam(f6_e, OPEN_POS, OPEN_TGT, lens=28)

os.makedirs(ARGS.out, exist_ok=True)
bpy.ops.file.pack_all()
blend_path = os.path.join(ARGS.out, "ep02_bulletproof_jacket.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)

# Also save compatibility copy so existing main:.github/workflows/xd-blender-farm.yml
# works cleanly WITHOUT modifying the main branch!
compat_path = os.path.join(ARGS.out, "ep01_broken_bone.blend")
shutil.copy2(blend_path, compat_path)
print(f"[SAVED ep02] {blend_path} (+ compat alias ep01_broken_bone.blend) | {TOTAL_FRAMES} frames @ {FPS}fps", flush=True)

if ARGS.mode == "stills":
    stills_dir = os.path.join(ARGS.out, "stills")
    os.makedirs(stills_dir, exist_ok=True)
    scn.render.image_settings.file_format = "PNG"
    sample_times = [
        0.1, t_fire + 0.08, t_fire + 0.55,
        f1_s + 2.8, t_cer_hit + 0.18, f2_e - 0.3,
        t_kev_hit + 0.85, f3_e - 0.5, t_vtx_hit + 0.65,
        t_pe_hit + 0.75, f5_e - 0.35, f6_e - 0.1,
    ]
    for idx, ts in enumerate(sample_times):
        fr = F(ts)
        scn.frame_set(fr)
        scn.render.filepath = os.path.join(stills_dir, f"still_{idx:02d}_f{fr:04d}.png")
        bpy.ops.render.render(write_still=True)
    print(f"[STILLS] Rendered {len(sample_times)} stills -> {stills_dir}", flush=True)
