"""Episode 03 — How a Car Airbag Actually Saves You (Blender 5.2.6 + MPFB2 + Sculta v3).

Combines:
  - REAL MPFB2 Driver seated naturally inside a detailed Sculta crimson cutaway sedan
    with seatbelt strap, breathing sway, blinks, crash shock frown -> safe relief smile!
  - 7 Sculta-engineered watertight PBR .glb assets: car_body_cutaway, crash_barrier,
    crash_sensor, steering_wheel, inflator_module, airbag_cushion (with orange-rimmed rear Vents!),
    and horn_cover (split-flap burst open).
  - Dressed automotive crash-test lab + procedural numpy telemetry poster + 2 clean isolated
    macro cutaway studios (Crash Sensor accelerometer + Inflator pellets & Nitrogen gas burst!).
  - Exact seamless 6-beat YouTube Shorts loop + AgX Medium High Contrast + DoF + pack_all().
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
from mathutils import Vector, Euler, Quaternion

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
    scn.view_settings.exposure = 0.08
except Exception:
    scn.view_settings.view_transform = "Standard"
    scn.view_settings.exposure = -0.05

world = bpy.data.worlds.new("CrashLabWorld")
scn.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.72, 0.82, 0.92, 1.0)
    bg.inputs[1].default_value = 0.65


# ---------------------------------------------------------------------------
# Helpers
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


def make_concrete_floor_mat():
    m = bpy.data.materials.new("CrashLabFloor")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.34
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.25
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 2.0
    brick.inputs["Mortar Size"].default_value = 0.012
    brick.inputs["Brick Width"].default_value = 0.8
    brick.inputs["Row Height"].default_value = 0.8
    brick.inputs["Color1"].default_value = (0.64, 0.67, 0.72, 1.0)
    brick.inputs["Color2"].default_value = (0.58, 0.61, 0.66, 1.0)
    brick.inputs["Mortar"].default_value = (0.40, 0.43, 0.48, 1.0)
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.12
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(brick.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def make_telemetry_poster_mat():
    import numpy as np
    w, h = 768, 384
    arr = np.zeros((h, w, 4), dtype=np.float32)
    arr[:, :, 0] = 0.02; arr[:, :, 1] = 0.05; arr[:, :, 2] = 0.10; arr[:, :, 3] = 1.0
    arr[::32, :, :3] += 0.03
    arr[:, ::32, :3] += 0.03

    # Glowing airbag deployment curve (rapid spike -> soft vented cushion plateau!)
    xs = np.arange(48, w - 48)
    u = (xs - 48) / float(w - 96)
    curve_y = 64 + 240 * np.where(u < 0.25, (u / 0.25) ** 0.55,
                                  np.where(u < 0.58, 1.0 - 0.18 * (u - 0.25) / 0.33,
                                           0.82 * np.exp(-2.8 * (u - 0.58))))
    for x, cy in zip(xs, curve_y.astype(int)):
        y0 = max(0, cy - 6); y1 = min(h, cy + 6)
        arr[y0:y1, x, 0] = 0.18
        arr[y0:y1, x, 1] = 0.90
        arr[y0:y1, x, 2] = 1.0
        arr[64:cy, x, 1] += 0.12
        arr[64:cy, x, 2] += 0.20

    # Vertical timing milestone lines (Sensor -> Inflator -> 200km/h Deploy -> Vent)
    for frac, col in ((0.14, (1.0, 0.72, 0.10)), (0.28, (1.0, 0.36, 0.08)), (0.58, (0.20, 1.0, 0.55))):
        px = int(48 + frac * (w - 96))
        arr[40:344, px - 3:px + 3, :3] = col

    arr[:8, :, :3] = (0.96, 0.72, 0.08)
    arr[-8:, :, :3] = (0.96, 0.72, 0.08)
    arr[:, :8, :3] = (0.96, 0.72, 0.08)
    arr[:, -8:, :3] = (0.96, 0.72, 0.08)

    img = bpy.data.images.new("TelemetryPoster", width=w, height=h)
    img.pixels.foreach_set(arr.ravel())
    img.pack()
    m = bpy.data.materials.new("TelemetryLightbox")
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


def key_loc(obj, sec, pos):
    obj.location = Vector(pos)
    obj.keyframe_insert("location", frame=F(sec))


def key_rot(obj, sec, rot):
    obj.rotation_euler = Euler(rot)
    obj.keyframe_insert("rotation_euler", frame=F(sec))


def key_scale(obj, sec, sc):
    obj.scale = Vector(sc) if isinstance(sc, (tuple, list)) else Vector((sc, sc, sc))
    obj.keyframe_insert("scale", frame=F(sec))


def key_emission(mat, frame, color, strength):
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Color"].keyframe_insert("default_value", frame=frame)
        bsdf.inputs["Emission Strength"].default_value = strength
        bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=frame)


def add_box(name, loc, size, mat, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name; o.scale = size; o.data.materials.append(mat)
    if parent is not None:
        o.parent = parent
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
# 1. Dressed Bright Modern Crash-Test Bay Lab (Clean Light Studio!)
# ---------------------------------------------------------------------------
floor_mat = make_concrete_floor_mat()
wall_mat = make_mat("BayWall", (0.76, 0.81, 0.86), rough=0.80, bump_scale=28.0, bump_str=0.05)
rib_mat = make_mat("BayRib", (0.56, 0.61, 0.68), rough=0.62, metallic=0.30)
steel_mat = make_mat("BaySteel", (0.58, 0.62, 0.68), rough=0.26, metallic=0.88)
yellow_mat = make_mat("SafetyYellow", (0.96, 0.72, 0.08), rough=0.42)
cyan_led = make_mat("BayCyanLED", (0.14, 0.82, 0.98), emission=(0.12, 0.78, 0.98), em_strength=2.4)
amber_led = make_mat("BayAmberLED", (1.0, 0.56, 0.10), emission=(1.0, 0.50, 0.08), em_strength=2.2)

add_box("Floor", (0, 0, -0.05), (14.0, 12.0, 0.1), floor_mat)
add_box("Ceiling", (0, 0, 3.85), (14.0, 12.0, 0.1), make_mat("BayCeil", (0.88, 0.90, 0.93), rough=0.86))
add_box("BackWall", (0, 3.10, 1.9), (14.0, 0.15, 3.9), wall_mat)
add_box("LeftWall", (-5.8, 0, 1.9), (0.15, 12.0, 3.9), wall_mat)
add_box("RightWall", (4.2, 0, 1.9), (0.15, 12.0, 3.9), wall_mat)

# Crash track guide rails & hazard stripes on floor
add_box("TrackRail_L", (-0.6, 1.02, 0.008), (5.8, 0.08, 0.012), yellow_mat)
add_box("TrackRail_R", (-0.6, -1.02, 0.008), (5.8, 0.08, 0.012), yellow_mat)
for i in range(10):
    add_box(f"TrackTick_{i}", (-2.8 + i * 0.48, 0.0, 0.005), (0.14, 1.85, 0.008),
            yellow_mat if i % 2 == 0 else rib_mat)

# Ribbed industrial back wall panels + LED strips
for i in range(14):
    add_box(f"WallRib_{i}", (-3.4 + i * 0.52, 2.98, 1.8), (0.16, 0.08, 3.4), rib_mat)
add_box("BackLED_Top", (0.0, 2.92, 3.15), (7.0, 0.04, 0.04), cyan_led)
add_box("BackLED_Low", (0.0, 2.92, 0.92), (7.0, 0.04, 0.03), amber_led)

# Glowing Telemetry Lightbox Poster on back wall
add_box("TelemetryFrame", (-0.15, 2.95, 2.15), (2.36, 0.07, 1.18), steel_mat)
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(-0.15, 2.90, 2.15), rotation=(math.pi / 2, 0, 0))
tp = bpy.context.active_object; tp.name = "TelemetryPlane"; tp.scale = (2.22, 1.08, 1.0)
tp.data.materials.append(make_telemetry_poster_mat())

# Ceiling linear studio LEDs
for lx in (-1.4, 0.5):
    add_box(f"CeilLED_{lx}", (lx, 0.10, 3.55), (0.28, 3.4, 0.04),
            make_mat(f"BayShopLED_{lx}", (1, 1, 1), emission=(0.94, 0.97, 1.0), em_strength=3.2))

# Sculta Crash Barrier Wall (honeycomb face pointing -X at X = +1.37!)
barrier = import_sculta_glb("crash_barrier.glb", "Sculta_CrashBarrier", loc=(1.85, 0.0, 0.0))

# Bright studio Lab Lighting (warm key vs soft sky fill & rim)
add_area("KeyLight", (-2.4, -4.0, 3.10), (0.0, 0.1, 1.05), 290.0, 2.6, (1.0, 0.95, 0.88))
add_area("RimLight", (2.2, 1.8, 2.65), (0.2, 0.0, 1.05), 210.0, 1.8, (0.68, 0.88, 1.0))
add_area("FillLight", (1.8, -3.8, 1.85), (-0.2, 0.1, 1.05), 140.0, 2.8, (0.90, 0.94, 1.0))


# ---------------------------------------------------------------------------
# 2. Cutaway Car Assembly + REAL MPFB2 Driver + Airbag Cushion!
# ---------------------------------------------------------------------------
car_root = bpy.data.objects.new("CarRoot", None)
scn.collection.objects.link(car_root)

car_body = import_sculta_glb("car_body_cutaway.glb", "Sculta_CarBody", loc=(0, 0, 0), parent=car_root)
steering = import_sculta_glb("steering_wheel.glb", "Sculta_SteeringWheel",
                             loc=(0.04, -0.24, 0.92), rot=(0, math.radians(-18), 0), parent=car_root)

# Split horn cover flaps (top & bottom rip open cleanly on airbag eruption!)
horn_top = import_sculta_glb("horn_cover.glb", "Sculta_HornTop",
                             loc=(-0.02, -0.24, 0.955), scale=(1.0, 1.0, 0.52), parent=car_root)
horn_bot = import_sculta_glb("horn_cover.glb", "Sculta_HornBot",
                             loc=(-0.02, -0.24, 0.885), scale=(1.0, 1.0, 0.52), parent=car_root)

# Sculpted Nylon Airbag Cushion (driver hits -X face; orange-rimmed rear vents clearly visible!)
airbag = import_sculta_glb("airbag_cushion.glb", "Sculta_AirbagCushion",
                           loc=(-0.21, -0.24, 1.07), scale=(0.86, 0.86, 0.86), parent=car_root)
# Smooth-shade the white nylon cushion surface so it reads silky & pillowy!
for ch in airbag.children_recursive:
    if ch.type == "MESH" and ch.data and "cushion" in ch.name.lower():
        for poly in ch.data.polygons:
            poly.use_smooth = True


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
    info["phenotype"].update(gender=gender, age=age, weight=weight, muscle=0.52, height=0.5)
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
            "shock": [("eyebrows-left-inner-up", 1.1), ("eyebrows-right-inner-up", 1.1), ("mouth-open", 0.9)],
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


def relax_fingers(rig, amt=0.45):
    for side in ("_l", "_r"):
        for fn, mult in (("index", 0.85), ("middle", 1.0), ("ring", 1.15), ("pinky", 1.28)):
            for idx, k in ((1, 1.0), (2, 1.25), (3, 0.85)):
                pb = rig.pose.bones.get(f"{fn}_0{idx}{side}")
                if not pb:
                    continue
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = Quaternion(X_AXIS, amt * mult * k * 0.72)
                pb.keyframe_insert("rotation_quaternion", frame=1)


def set_leg_seated(rig, frame):
    B, PB = rig.data.bones, rig.pose.bones
    def rest(b):
        return (B[b].tail_local - B[b].head_local).normalized()
    for s, sx in (("_l", 1), ("_r", -1)):
        Du = Quaternion(X_AXIS, -1.42) @ rest("thigh" + s).rotation_difference(Vector((sx * 0.08, 0, -1)).normalized())
        Dl = rest("calf" + s).rotation_difference(Vector((sx * 0.04, 0, -1)).normalized())
        for b, D, Dp in (("thigh" + s, Du, Quaternion()), ("calf" + s, Dl, Du)):
            if b not in PB:
                continue
            R = B[b].matrix_local.to_quaternion()
            PB[b].rotation_mode = "QUATERNION"
            PB[b].rotation_quaternion = R.inverted() @ Dp.inverted() @ D @ R
            PB[b].keyframe_insert("rotation_quaternion", frame=frame)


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


driver_rig, driver_body = build_mpfb_human(
    "Driver", gender=1.0, age=0.35, weight=0.46,
    skin_kws=["young_caucasian_male", "caucasian_male", "male"],
    hair_kws=["short02", "short01", "short"],
    shirt_col=(0.08, 0.34, 0.62),
    pants_col=(0.09, 0.10, 0.14),
    hair_col=(0.10, 0.06, 0.04),
)
driver_rig.parent = car_root
driver_rig.location = (-0.50, -0.24, -0.34)
driver_rig.rotation_euler = (0, 0, math.pi / 2)

relax_fingers(driver_rig, 0.45)
has_face = try_add_face_keys(driver_body)

f0_s, f0_e = seg_range(0)
f1_s, f1_e = seg_range(1)
f2_s, f2_e = seg_range(2)
f3_s, f3_e = seg_range(3)
f4_s, f4_e = seg_range(4)
f5_s, f5_e = seg_range(5)

t_crash = f1_s + (f1_e - f1_s) * 0.24
t_sensor_macro = f1_s + (f1_e - f1_s) * 0.44
t_inflator_macro = f2_s
t_explode = f2_s + (f2_e - f2_s) * 0.54
t_deploy = f3_s + (f3_e - f3_s) * 0.28
t_cushion = f4_s + (f4_e - f4_s) * 0.22

if has_face:
    key_face(driver_body, "blink", 1, 0.0)
    for bf in range(F(2.0), TOTAL_FRAMES - 8, int(FPS * 3.0)):
        key_face(driver_body, "blink", bf, 0.0)
        key_face(driver_body, "blink", bf + 2, 1.0)
        key_face(driver_body, "blink", bf + 5, 0.0)
    key_face(driver_body, "shock", F(t_crash), 1.2)
    key_face(driver_body, "shock", F(t_cushion + 1.0), 0.3)
    key_face(driver_body, "shock", F(f4_e), 0.0)
    key_face(driver_body, "smile", F(f4_e - 0.8), 1.1)

for fr in (1, F(f1_s), F(f3_s), F(f4_s), TOTAL_FRAMES):
    set_leg_seated(driver_rig, fr)
    set_arm(driver_rig, fr, "L", fwd=-0.95, spread=0.06, wrap=0.08, elbow=-0.42)
    set_arm(driver_rig, fr, "R", fwd=-0.95, spread=0.06, wrap=-0.08, elbow=-0.42)

# Driver torso pitches forward softly into cushion on impact -> rests back safely!
set_bone_world(driver_rig, 1, "spine_02", x=0.14)
set_bone_world(driver_rig, F(f1_s), "spine_02", x=0.0)
set_bone_world(driver_rig, F(t_deploy), "spine_02", x=0.08)
set_bone_world(driver_rig, F(t_cushion + 0.6), "spine_02", x=0.30)
set_bone_world(driver_rig, F(f4_e - 0.4), "spine_02", x=0.16)
set_bone_world(driver_rig, TOTAL_FRAMES, "spine_02", x=0.14)


# ---------------------------------------------------------------------------
# 3. Clean Bright Isolated Macro Cutaway Studio (Sensor + Inflator!)
# ---------------------------------------------------------------------------
MACRO_POS = Vector((0.0, 0.0, 1.30))
bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=2.60, location=MACRO_POS)
macro_dome = bpy.context.active_object; macro_dome.name = "MacroCutawayDome"
macro_dome.data.materials.append(make_mat("MacroDomeMat", (0.58, 0.72, 0.86), rough=1.0,
                                          emission=(0.56, 0.70, 0.84), em_strength=0.95))
macro_dome.visible_shadow = True
bm = bmesh.new(); bm.from_mesh(macro_dome.data); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(macro_dome.data); bm.free()

macro_key = add_area("MacroKey", (-0.52, -1.18, 1.92), MACRO_POS, 4.6, 0.85, (1.0, 0.96, 0.90))
macro_rim = add_area("MacroRim", (0.78, 0.62, 1.78), MACRO_POS, 3.6, 0.75, (0.78, 0.92, 1.0))

for mo in (macro_dome, macro_key, macro_rim):
    key_vis(mo, 1, False)
    key_vis(mo, F(t_sensor_macro - 0.12), True)
    key_vis(mo, F(f3_s - 0.12), False)

# Hide main bay car, driver & barrier during macro dome cutaways!
for bg_root in (car_root, barrier):
    key_vis_tree(bg_root, 1, True)
    key_vis_tree(bg_root, F(t_sensor_macro - 0.12), False)
    key_vis_tree(bg_root, F(f3_s - 0.12), True)

# --- Macro A: Sculta Crash Sensor + Accelerometer Ball + Electric Pulse ---
sensor_macro = import_sculta_glb("crash_sensor.glb", "Sculta_MacroSensor",
                                 loc=(0.0, 0.0, 1.24), scale=(1.55, 1.55, 1.55))
ball_mat = make_mat("AccelSteelBall", (0.86, 0.89, 0.94), rough=0.14, metallic=0.96)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.044, location=(-0.06, -0.02, 1.345))
accel_ball = bpy.context.active_object; accel_ball.name = "AccelBall"; accel_ball.data.materials.append(ball_mat)

pulse_mat = make_mat("ElectricPulse", (0.18, 0.95, 1.0), emission=(0.15, 0.90, 1.0), em_strength=6.5)
pulses = []
for i in range(6):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.022, location=(-0.22, 0.0, 1.33))
    p = bpy.context.active_object; p.name = f"SignalPulse_{i}"; p.data.materials.append(pulse_mat)
    pulses.append(p)

# --- Macro B: Sculta Inflator Cutaway + Solid Pellets + Nitrogen Gas Burst! ---
inflator_macro = import_sculta_glb("inflator_module.glb", "Sculta_MacroInflator",
                                   loc=(0.0, 0.0, 1.30), scale=(1.35, 1.35, 1.35))

rng = random.Random(303)
pellet_mat = make_mat("ChemicalPellet", (0.76, 0.72, 0.64), rough=0.58,
                      emission=(1.0, 0.28, 0.02), em_strength=0.0)
pellets = []
for i in range(22):
    ang = rng.uniform(0, math.pi)  # inside rear cutaway half (Y >= 0)!
    rad = rng.uniform(0.052, 0.128)
    pz = rng.uniform(1.22, 1.37)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.019, depth=0.014,
                                        location=(math.cos(ang) * rad, math.sin(ang) * rad, pz),
                                        rotation=(rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3)))
    pl = bpy.context.active_object; pl.name = f"Pellet_{i}"; pl.data.materials.append(pellet_mat)
    pellets.append(pl)

# Micro-explosion core flash (rich fiery orange, zero AgX peach whiteout!)
exp_mat = make_mat("MicroExplosion", (1.0, 0.24, 0.02), emission=(1.0, 0.22, 0.01), em_strength=2.2, alpha=0.82)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.072, location=(0.0, 0.02, 1.31))
exp_ball = bpy.context.active_object; exp_ball.name = "InflatorFlash"; exp_ball.data.materials.append(exp_mat)

# Nitrogen Gas cloud spheres (vivid sky-teal so crisp against bright studio background!)
gas_mat = make_mat("NitrogenGas", (0.14, 0.66, 0.95), rough=0.22,
                   emission=(0.08, 0.48, 0.86), em_strength=1.15, alpha=0.78)
n2_spheres = []
for i in range(28):
    ang = rng.uniform(0, math.tau)
    elev = rng.uniform(-0.15, 0.95)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=rng.uniform(0.024, 0.042),
                                         location=(0.0, 0.0, 1.30))
    gs = bpy.context.active_object; gs.name = f"N2Gas_{i}"; gs.data.materials.append(gas_mat); bpy.ops.object.shade_smooth()
    n2_spheres.append((gs, ang, elev, rng.uniform(0.28, 0.62)))

# Rear Vent escaping gas puffs (parented to car_root right behind orange-rimmed vent ports!)
vent_puffs = []
vent_origins = [
    (-0.04, -0.13, 1.04),
    (-0.04, -0.35, 1.04),
    (-0.04, -0.13, 0.87),
    (-0.04, -0.35, 0.87),
]
for v_idx, vo in enumerate(vent_origins):
    for k in range(4):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.032, location=vo)
        pf = bpy.context.active_object; pf.name = f"VentPuff_{v_idx}_{k}"
        pf.data.materials.append(gas_mat); pf.parent = car_root; bpy.ops.object.shade_smooth()
        vent_puffs.append((pf, Vector(vo), v_idx, k))


# ---------------------------------------------------------------------------
# 4. Animate Full 6-Beat Seamless Loop Timeline!
# ---------------------------------------------------------------------------
# Car impact motion (Beat 0 hook already crashed -> rewind Beat 1 start -> slam barrier!)
key_loc(car_root, 0.0, (-0.02, 0, 0))
key_loc(car_root, f0_e, (-0.02, 0, 0))
key_loc(car_root, f1_s + 0.05, (-0.88, 0, 0))
key_loc(car_root, t_crash, (-0.01, 0, 0))
key_loc(car_root, t_crash + 0.16, (-0.06, 0, 0))
key_loc(car_root, t_crash + 0.40, (-0.02, 0, 0))
key_loc(car_root, f5_e, (-0.02, 0, 0))

# Horn cover flaps (closed before deploy, rip open & hide cleanly so ZERO clip on airbag!)
key_vis_tree(horn_top, 1, False)
key_vis_tree(horn_bot, 1, False)
key_vis_tree(horn_top, F(f1_s + 0.05), True)
key_vis_tree(horn_bot, F(f1_s + 0.05), True)
key_rot(horn_top, f1_s + 0.05, (0, 0, 0))
key_rot(horn_bot, f1_s + 0.05, (0, 0, 0))
key_rot(horn_top, t_deploy - 0.10, (0, 0, 0))
key_rot(horn_bot, t_deploy - 0.10, (0, 0, 0))
key_rot(horn_top, t_deploy + 0.30, (0, math.radians(-115), 0))
key_rot(horn_bot, t_deploy + 0.30, (0, math.radians(115), 0))
key_vis_tree(horn_top, F(t_deploy + 0.35), False)
key_vis_tree(horn_bot, F(t_deploy + 0.35), False)

# Airbag cushion (Beat 0 hook inflated -> Beat 1 hidden -> Beat 3 explosive inflate -> Beat 4 soft squish!)
key_scale(airbag, 0.0, (0.86, 0.86, 0.86))
key_vis_tree(airbag, 1, True)
key_vis_tree(airbag, F(f1_s + 0.05), False)
key_vis_tree(airbag, F(t_deploy - 0.05), True)
key_scale(airbag, t_deploy - 0.05, (0.06, 0.06, 0.06))
key_scale(airbag, t_deploy + 0.45, (0.90, 0.90, 0.90))
key_scale(airbag, t_cushion + 0.65, (0.64, 0.98, 0.98))  # soft pillow compression!
key_scale(airbag, f4_e - 0.4, (0.76, 0.92, 0.92))
key_scale(airbag, f5_e, (0.86, 0.86, 0.86))

# Macro A: Crash Sensor visibility & accelerometer snap + signal pulses
for o in (sensor_macro, accel_ball):
    key_vis_tree(o, 1, False)
    key_vis_tree(o, F(t_sensor_macro - 0.10), True)
    key_vis_tree(o, F(f2_s - 0.08), False)

key_loc(accel_ball, t_sensor_macro, (-0.06, -0.02, 1.345))
key_loc(accel_ball, t_sensor_macro + 0.70, (0.09, -0.02, 1.345))  # slams gold contact plate!
key_loc(accel_ball, f1_e, (0.09, -0.02, 1.345))

for i, p in enumerate(pulses):
    key_vis(p, 1, False)
    ts = t_sensor_macro + 0.72 + i * 0.28
    key_vis(p, F(ts), True)
    key_loc(p, ts, (-0.22, 0.0, 1.33))
    key_loc(p, ts + 1.10, (-0.85, 0.0, 1.33 + math.sin(i) * 0.08))
    key_vis(p, F(f2_s - 0.05), False)

# Macro B: Inflator canister + glowing pellets + micro-explosion + Nitrogen burst!
for o in [inflator_macro] + pellets:
    key_vis_tree(o, 1, False)
    key_vis_tree(o, F(t_inflator_macro - 0.05), True)
    key_vis_tree(o, F(f3_s - 0.05), False)

key_emission(pellet_mat, F(t_inflator_macro), (1.0, 0.28, 0.02), 0.0)
key_emission(pellet_mat, F(t_explode - 0.25), (1.0, 0.30, 0.02), 2.8)
key_emission(pellet_mat, F(t_explode + 1.10), (1.0, 0.22, 0.01), 0.8)

key_vis(exp_ball, 1, False)
key_vis(exp_ball, F(t_explode - 0.05), True)
key_scale(exp_ball, t_explode - 0.05, 0.15)
key_scale(exp_ball, t_explode + 0.45, 2.2)
key_scale(exp_ball, t_explode + 1.10, 0.05)
key_vis(exp_ball, F(t_explode + 1.15), False)

for gs, ang, elev, dist in n2_spheres:
    key_vis(gs, 1, False)
    key_vis(gs, F(t_explode), True)
    key_loc(gs, t_explode, (0.0, 0.0, 1.31))
    key_loc(gs, f2_e - 0.2, (math.cos(ang) * dist, math.sin(ang) * dist * 0.4, 1.31 + elev * dist))
    key_scale(gs, t_explode, 0.3)
    key_scale(gs, f2_e - 0.2, 1.45)
    key_vis(gs, F(f3_s - 0.04), False)

# Beat 4: Escaping gas puffs streaming out the 4 rear Vent holes!
for pf, orig, v_idx, k in vent_puffs:
    key_vis(pf, 1, False)
    ts = t_cushion + 0.20 + k * 0.55 + v_idx * 0.08
    if ts < f4_e - 0.6:
        key_vis(pf, F(ts), True)
        key_loc(pf, ts, orig)
        key_loc(pf, ts + 1.8, orig + Vector((0.36, rng.uniform(-0.08, 0.08), rng.uniform(0.02, 0.14))))
        key_scale(pf, ts, 0.55)
        key_scale(pf, ts + 1.8, 2.0)
        key_vis(pf, F(min(ts + 1.85, f5_s)), False)


# ---------------------------------------------------------------------------
# 5. Seamless 6-Beat Camera Journey + Shallow DoF
# ---------------------------------------------------------------------------
cam_data = bpy.data.cameras.new("MainCam")
cam_data.lens = 30.0
cam_obj = bpy.data.objects.new("MainCam", cam_data)
scn.collection.objects.link(cam_obj)
scn.camera = cam_obj

tgt = bpy.data.objects.new("CamTarget", None)
scn.collection.objects.link(tgt)
cam_data.dof.use_dof = True
cam_data.dof.focus_object = tgt
cam_data.dof.aperture_fstop = 3.2


def key_cam(sec, pos, target, lens=30.0):
    fr = F(sec)
    cam_obj.location = Vector(pos)
    cam_obj.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = lens
    tgt.location = Vector(target)
    cam_obj.keyframe_insert("location", frame=fr)
    cam_obj.keyframe_insert("rotation_euler", frame=fr)
    cam_data.keyframe_insert("lens", frame=fr)
    tgt.keyframe_insert("location", frame=fr)


OPEN_POS = (-0.42, -4.55, 1.64)
OPEN_TGT = (0.08, 0.12, 1.02)

# Beat 0: Wide dramatic 0.03s airbag hook (full car, barrier, driver & bright bay!)
key_cam(0.0, OPEN_POS, OPEN_TGT, lens=28)
key_cam(f0_e, (-0.30, -4.35, 1.60), (0.08, 0.12, 1.02), lens=29)

# Beat 1a: Wide crash impact into barrier -> Beat 1b: Macro Crash Sensor cutaway
key_cam(f1_s + 0.15, (-0.45, -4.75, 1.68), (0.25, 0.0, 0.92), lens=26)
key_cam(t_crash + 0.25, (0.42, -3.55, 1.40), (1.00, 0.0, 0.74), lens=30)
key_cam(t_sensor_macro + 0.35, (-0.18, -1.32, 1.68), (0.0, 0.0, 1.32), lens=38)
key_cam(f1_e, (-0.30, -1.36, 1.64), (-0.12, 0.0, 1.32), lens=36)

# Beat 2: Macro Inflator canister cutaway + glowing pellets + Nitrogen explosion!
key_cam(f2_s + 0.8, (0.10, -1.34, 1.66), (0.0, 0.02, 1.30), lens=36)
key_cam(t_explode + 0.6, (-0.14, -1.48, 1.72), (0.0, 0.02, 1.34), lens=34)
key_cam(f2_e, (0.16, -1.52, 1.74), (0.0, 0.02, 1.36), lens=33)

# Beat 3: Return to car cabin -> horn flaps pop & airbag explodes outward at 200 km/h!
key_cam(f3_s + 0.4, (-0.32, -2.55, 1.40), (-0.22, -0.22, 0.98), lens=34)
key_cam(t_deploy + 0.8, (-0.36, -2.42, 1.38), (-0.24, -0.22, 1.00), lens=35)
key_cam(f3_e, (-0.24, -2.35, 1.36), (-0.20, -0.22, 1.00), lens=35)

# Beat 4: Soft head cushion + rear orange-rimmed Vents venting Nitrogen gas (wide clear view!)
key_cam(f4_s + 1.2, (0.10, -2.28, 1.38), (-0.18, -0.24, 1.04), lens=36)
key_cam(f4_e, (0.02, -2.42, 1.40), (-0.20, -0.24, 1.04), lens=35)

# Beat 5: Exact seamless loop pull-back to Beat 0!
key_cam(f5_e, OPEN_POS, OPEN_TGT, lens=28)

os.makedirs(ARGS.out, exist_ok=True)
bpy.ops.file.pack_all()
blend_path = os.path.join(ARGS.out, "ep03_car_airbag.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
compat_path = os.path.join(ARGS.out, "ep01_broken_bone.blend")
shutil.copy2(blend_path, compat_path)
print(f"[SAVED ep03] {blend_path} (+ compat alias) | {TOTAL_FRAMES} frames @ {FPS}fps", flush=True)

if ARGS.mode == "stills":
    stills_dir = os.path.join(ARGS.out, "stills")
    os.makedirs(stills_dir, exist_ok=True)
    scn.render.image_settings.file_format = "PNG"
    sample_times = [
        0.1, t_crash + 0.1, t_sensor_macro + 0.5, t_sensor_macro + 1.4,
        f2_s + 1.2, t_explode + 0.2, t_explode + 1.0, f3_s + 0.6,
        t_deploy + 0.6, t_cushion + 0.9, t_cushion + 2.2, f5_e - 0.1,
    ]
    for idx, ts in enumerate(sample_times):
        fr = F(ts)
        scn.frame_set(fr)
        scn.render.filepath = os.path.join(stills_dir, f"still_{idx:02d}_f{fr:04d}.png")
        bpy.ops.render.render(write_still=True)
    print(f"[STILLS] Rendered {len(sample_times)} stills -> {stills_dir}", flush=True)
