"""Build the RelateFiles Dual-Set 3D Documentary Studio v4 (Blender 5.2+ + MPFB2).

Major v4 upgrades:
  - Set A (x =  0): REAL 3D Mysterious Investigation Corkboard (aged dark cork texture,
                    walnut outer frame, 26 overlapping angled archival photos/Polaroids/
                    redacted memos/charts/sticky notes, 3D brass pushpins, curved 3D
                    crimson red Bezier strings casting real shadows), walnut desk,
                    coaxial Shure SM7B boom mic, water glass.
  - Set B (x = 12): Preserved approved crimson sofa + walnut acoustic slats + warm amber
                    LED tubes + burgundy curtain + lamp + blue neon accent.
  - Upgraded Host:  CC0 glasses01 + bodyparts05 beard/stubble (auto-detected with clean
                    fallback), clean short hair, eyebrows01, eyelashes01, subdiv=1,
                    16 MPFB2 faceunits01 shape keys (emotions + Rhubarb visemes A..H),
                    10 reusable RF_Gesture_* Blender Actions (use_fake_user=True).
  - Exports (--export-char): Standalone upright rest-pose Mixamo-ready character:
      exports/relatefiles_host.glb
      exports/relatefiles_host_mixamo.fbx
      exports/relatefiles_host.blend

Usage:
  blender -b --python-exit-code 1 --python studio/build_studio.py -- \
    --out out/studio --mode stills --res-x 960 --res-y 540 --samples 24 --export-char
"""
import argparse
import glob
import gzip
import math
import os
import random
import sys
import bpy
from mathutils import Vector, Euler, Quaternion, Matrix

def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="out/studio")
    p.add_argument("--mode", choices=("stills", "blend_only"), default="stills")
    p.add_argument("--res-x", type=int, default=960)
    p.add_argument("--res-y", type=int, default=540)
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--duration", type=float, default=12.0)
    p.add_argument("--export-char", action="store_true")
    return p.parse_args(argv)

ARGS = parse_args()
FPS = ARGS.fps
TOTAL_FRAMES = max(60, int(round(ARGS.duration * FPS)))
HERO_FRAME = max(1, min(TOTAL_FRAMES, int(FPS * 2.5)))
X_AXIS = Vector((1, 0, 0))

# ---------------------------------------------------------------------------
# Import MPFB2 cleanly
# ---------------------------------------------------------------------------
MPFB_NAME = None
for mod_name in ("bl_ext.user_default.mpfb", "bl_ext.blender_org.mpfb", "mpfb"):
    try:
        __import__(mod_name, fromlist=["services"])
        MPFB_NAME = mod_name
        print(f"[MPFB] Loaded {mod_name}", flush=True)
        break
    except Exception:
        pass
if MPFB_NAME is None:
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

def list_mh_assets(subdir):
    base = os.path.join(mpfb_data_dir(), subdir)
    if not os.path.isdir(base):
        return []
    ext = ".mhmat" if "skins" in subdir else ".mhclo"
    return sorted(
        os.path.relpath(fp, base).replace("\\", "/")
        for fp in glob.glob(os.path.join(base, "**", f"*{ext}"), recursive=True)
    )

def find_all_mhclo_matching(keywords, exclude=()):
    base = mpfb_data_dir()
    hits = []
    for fp in sorted(glob.glob(os.path.join(base, "**", "*.mhclo"), recursive=True)):
        rel = os.path.relpath(fp, base).replace("\\", "/")
        low = rel.lower()
        if any(ex.lower() in low for ex in exclude):
            continue
        if any(kw.lower() in low for kw in keywords):
            hits.append((rel, fp))
    return hits

def find_mh_asset(subdir, keywords, exclude=()):
    all_files = list_mh_assets(subdir)
    filtered = [f for f in all_files if not any(ex.lower() in f.lower() for ex in exclude)]
    pool = filtered if filtered else all_files
    for kw in keywords:
        for rel in pool:
            if kw.lower() in os.path.basename(rel).lower():
                return rel
    return pool[0] if pool else None

print("[ASSETS] subdirs:", sorted(os.listdir(mpfb_data_dir())) if os.path.isdir(mpfb_data_dir()) else [], flush=True)
print("[ASSETS] skins:", list_mh_assets("skins")[:20], flush=True)
print("[ASSETS] hair:", list_mh_assets("hair")[:25], flush=True)
print("[ASSETS] glasses_hits:", [r for r, _ in find_all_mhclo_matching(["glass", "spectacle"], exclude=("sunglass", "goggle", "sci"))][:15], flush=True)
print("[ASSETS] beard_hits:", [r for r, _ in find_all_mhclo_matching(["beard", "stubble", "goatee", "moustache", "mustache"])][:15], flush=True)
print("[ASSETS] clothes_suits:", [c for c in list_mh_assets("clothes") if any(k in c.lower() for k in ("suit", "shirt", "polo", "blazer"))][:20], flush=True)

# ---------------------------------------------------------------------------
# Reset & Configure Blender 5.2 EEVEE + Moody AgX Documentary Look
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

for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scn.render.engine = eng
        break
    except Exception:
        pass
if hasattr(scn, "eevee"):
    if hasattr(scn.eevee, "taa_render_samples"):
        scn.eevee.taa_render_samples = max(24, ARGS.samples)
    if hasattr(scn.eevee, "use_shadows"):
        scn.eevee.use_shadows = True

try:
    scn.view_settings.view_transform = "AgX"
    try:
        scn.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scn.view_settings.exposure = -0.20
except Exception:
    scn.view_settings.view_transform = "Standard"
    scn.view_settings.exposure = -0.15

world = bpy.data.worlds.new("StudioWorld")
scn.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.025, 0.032, 0.052, 1.0)
    bg.inputs[1].default_value = 0.14

# ---------------------------------------------------------------------------
# Material & Geometry Helpers
# ---------------------------------------------------------------------------
def make_mat(name, color, rough=0.5, metallic=0.0, emission=None, em_strength=0.0, alpha=1.0, coat=0.0, spec=0.5, bump_scale=0.0, bump_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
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

def make_image_mat(name, arr, rough=0.92, spec=0.04, bump_str=0.0):
    h, w, _ = arr.shape
    img = bpy.data.images.new(name, width=w, height=h)
    img.pixels.foreach_set(arr.ravel())
    img.pack()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if bump_str > 0:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump_str
        nt.links.new(tex.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def make_cork_mat():
    import numpy as np
    rng = np.random.default_rng(42)
    w, h = 1024, 576
    base = np.zeros((h, w, 4), dtype=np.float32)
    base[:, :, 3] = 1.0
    # Rich dark-aged investigation corkboard palette
    n1 = rng.normal(0.0, 0.045, (h, w)).astype(np.float32)
    n2 = rng.uniform(-0.025, 0.025, (h // 4, w // 4)).astype(np.float32)
    n2 = np.repeat(np.repeat(n2, 4, axis=0), 4, axis=1)
    n3 = rng.uniform(-0.03, 0.03, (h // 16, w // 16)).astype(np.float32)
    n3 = np.repeat(np.repeat(n3, 16, axis=0), 16, axis=1)
    fleck = n1 + n2 + n3

    yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    vig = np.clip(1.0 - 0.52 * (xx ** 2 * 0.85 + (yy - 0.05) ** 2), 0.30, 1.0)

    base[:, :, 0] = np.clip((0.18 + fleck) * vig, 0.03, 0.36)
    base[:, :, 1] = np.clip((0.115 + fleck * 0.72) * vig, 0.02, 0.24)
    base[:, :, 2] = np.clip((0.068 + fleck * 0.48) * vig, 0.01, 0.16)
    return make_image_mat("MysteryCorkMat", base, rough=0.96, spec=0.02, bump_str=0.22)

_COLLAGE_CACHE = {}

def load_source_collage():
    """Load user-provided mystery wall collage once into a float32 RGBA numpy array (Blender bottom-up)."""
    if "arr" in _COLLAGE_CACHE:
        return _COLLAGE_CACHE["arr"]
    import numpy as np
    candidates = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "mystery_source_collage.jpg"),
        os.path.join(os.getcwd(), "studio", "assets", "mystery_source_collage.jpg"),
    ]
    for cp in candidates:
        if os.path.isfile(cp):
            img = bpy.data.images.load(cp, check_existing=True)
            w, h = img.size[0], img.size[1]
            arr = np.empty(w * h * 4, dtype=np.float32)
            img.pixels.foreach_get(arr)
            arr = arr.reshape((h, w, 4)).copy()
            _COLLAGE_CACHE["arr"] = arr
            print(f"[COLLAGE] Loaded real mystery collage {w}x{h} from {cp}", flush=True)
            return arr
    _COLLAGE_CACHE["arr"] = None
    print("[COLLAGE WARN] mystery_source_collage.jpg not found, falling back to procedural cards", flush=True)
    return None

# Exact top-down normalized (x0, y0, x1, y1) crops from studio/assets/mystery_source_collage.jpg (1280x720)
REAL_MYSTERY_CROPS = [
    (0.388, 0.035, 0.478, 0.155),  # 00 Giant All-Seeing Eye
    (0.478, 0.018, 0.556, 0.145),  # 01 Dark Eclipse Moon
    (0.558, 0.022, 0.625, 0.165),  # 02 Blue Light-Beam Sky Portal
    (0.685, 0.020, 0.770, 0.165),  # 03 Dark Silhouette Hooded Figure
    (0.244, 0.155, 0.326, 0.300),  # 04 Vintage Star Wheel / Compass
    (0.326, 0.142, 0.398, 0.310),  # 05 Sepia Historical Portrait
    (0.398, 0.158, 0.472, 0.305),  # 06 Hand-drawn Occult Geometry Sketch
    (0.475, 0.145, 0.546, 0.325),  # 07 Red & Teal Distressed Poster
    (0.618, 0.148, 0.696, 0.312),  # 08 Red Occult Pyramid Poster
    (0.696, 0.162, 0.772, 0.308),  # 09 Vintage Orange Magic Poster
    (0.162, 0.295, 0.252, 0.435),  # 10 Dark Eclipse Planet Orb
    (0.424, 0.315, 0.514, 0.450),  # 11 White Card w/ Human Silhouettes
    (0.612, 0.310, 0.694, 0.460),  # 12 Deep Crimson Film-Strip Grid
    (0.772, 0.295, 0.840, 0.440),  # 13 Glowing Angel/Beam Silhouette
    (0.420, 0.565, 0.510, 0.680),  # 14 Glowing Red Eye in Darkness
    (0.514, 0.465, 0.598, 0.588),  # 15 White Glowing UFO/Diamond Beam
    (0.688, 0.438, 0.815, 0.560),  # 16 Blue Radar Disc + Silhouette
    (0.422, 0.452, 0.512, 0.565),  # 17 Blue Cosmic Nebula
    (0.514, 0.588, 0.604, 0.695),  # 18 Purple/Blue Tech UI Grid
    (0.684, 0.560, 0.778, 0.665),  # 19 Night Horizon Blue Lights
    (0.715, 0.665, 0.786, 0.768),  # 20 Eerie Orange Glowing Face
    (0.162, 0.438, 0.244, 0.562),  # 21 Dark Group Silhouette Photo
    (0.254, 0.295, 0.334, 0.422),  # 22 Purple/Orange Surreal Landscape
    (0.548, 0.162, 0.616, 0.335),  # 23 Vintage Cloaked Figure Sketch
]

def make_evidence_card_mat(idx, kind, crop_cursor=None):
    import numpy as np
    rng = np.random.default_rng(100 + idx * 17)
    w, h = 256, 300 if kind == "polaroid" else 220

    # Preserve ALL cream redacted dossier memo cards with red stamp/lines + keep bottom-right red-ring Polaroid!
    if kind == "memo":
        arr = np.ones((h, w, 4), dtype=np.float32)
        arr[:, :, :3] = (0.76, 0.71, 0.60)
        arr[h-28:h-16, 18:135, :3] = (0.16, 0.14, 0.13)
        arr[h-34:h-14, w-86:w-18, :3] = (0.64, 0.10, 0.09)
        arr[h-44:h-40, 18:w-18, :3] = (0.60, 0.11, 0.10)
        for row_y in range(28, h - 52, 18):
            x_end = int(rng.uniform(0.58, 0.90) * w)
            arr[row_y:row_y+6, 18:x_end, :3] = (0.24, 0.22, 0.19)
            if rng.random() > 0.45:
                rx0 = int(rng.uniform(22, max(26, x_end - 52)))
                arr[row_y-2:row_y+8, rx0:rx0+int(rng.uniform(28, 62)), :3] = (0.04, 0.04, 0.045)
        arr[:4, :, :3] *= 0.62
        arr[-4:, :, :3] *= 0.62
        arr[:, :4, :3] *= 0.62
        arr[:, -4:, :3] *= 0.62
        return make_image_mat(f"EvCard_{idx}_memo", arr, rough=0.92, spec=0.03)

    if idx == 29:
        # Keep the iconic white Polaroid with red ring/lines right beside the water glass!
        arr = np.ones((h, w, 4), dtype=np.float32)
        arr[:, :, :3] = (0.80, 0.77, 0.71)
        px0, px1, py0, py1 = 16, w - 16, 48, h - 18
        ph, pw_ = py1 - py0, px1 - px0
        yy = np.linspace(0.0, 1.0, ph, dtype=np.float32)[:, None]
        xx = np.linspace(0.0, 1.0, pw_, dtype=np.float32)[None, :]
        img = (0.22 * (1.0 - 0.35 * yy[:, :, None]) + 0.03 * np.sin(xx[:, :, None] * 6.0)) * np.array([1.0, 0.92, 0.80], dtype=np.float32)[None, None, :]
        ring = np.abs(((xx - 0.5) ** 2 + (yy - 0.52) ** 2) - 0.065) < 0.013
        img[ring] = (0.86, 0.16, 0.14)
        arr[py0:py1, px0:px1, :3] = np.clip(img, 0.02, 0.95)
        # Twin crimson marker lines in white margin
        arr[26:30, 26:w-32, :3] = (0.72, 0.12, 0.11)
        arr[15:19, 26:w-76, :3] = (0.72, 0.12, 0.11)
        arr[:4, :, :3] *= 0.65
        arr[-4:, :, :3] *= 0.65
        arr[:, :4, :3] *= 0.65
        arr[:, -4:, :3] *= 0.65
        return make_image_mat(f"EvCard_{idx}_redring", arr, rough=0.92, spec=0.03)

    # Crop REAL mystery photograph directly from user's uploaded collage!
    src = load_source_collage()
    if src is not None and crop_cursor is not None:
        H, W, _ = src.shape
        x0, y0_top, x1, y1_bot = REAL_MYSTERY_CROPS[crop_cursor % len(REAL_MYSTERY_CROPS)]
        r0 = max(0, min(H - 8, int(round((1.0 - y1_bot) * H))))
        r1 = max(r0 + 8, min(H, int(round((1.0 - y0_top) * H))))
        c0 = max(0, min(W - 8, int(round(x0 * W))))
        c1 = max(c0 + 8, min(W, int(round(x1 * W))))
        patch = np.ascontiguousarray(src[r0:r1, c0:c1, :3], dtype=np.float32)

        if kind == "polaroid":
            ph_s, pw_s, _ = patch.shape
            margin_side = max(6, int(pw_s * 0.07))
            margin_top = max(6, int(ph_s * 0.07))
            margin_bot = max(14, int(ph_s * 0.22))
            arr = np.ones((ph_s + margin_top + margin_bot, pw_s + margin_side * 2, 4), dtype=np.float32)
            arr[:, :, :3] = (0.78, 0.74, 0.66)
            arr[margin_bot:margin_bot + ph_s, margin_side:margin_side + pw_s, :3] = patch
            # Subtle caption mark in white Polaroid bottom strip
            ch_b = max(2, margin_bot // 6)
            arr[margin_bot // 3:margin_bot // 3 + ch_b, margin_side + 4:margin_side + int(pw_s * rng.uniform(0.45, 0.78)), :3] = (0.20, 0.18, 0.16)
        else:
            arr = np.ones((patch.shape[0], patch.shape[1], 4), dtype=np.float32)
            arr[:, :, :3] = patch

        arr[:3, :, :3] *= 0.60
        arr[-3:, :, :3] *= 0.60
        arr[:, :3, :3] *= 0.60
        arr[:, -3:, :3] *= 0.60
        return make_image_mat(f"EvCard_{idx}_real_{crop_cursor}", np.ascontiguousarray(arr, dtype=np.float32), rough=0.90, spec=0.04)

    # Fallback if source collage missing
    arr = np.ones((h, w, 4), dtype=np.float32)
    arr[:, :, :3] = (0.20, 0.18, 0.16)
    return make_image_mat(f"EvCard_{idx}_{kind}", arr, rough=0.92, spec=0.03)

def add_box(name, loc, size, mat, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    o.data.materials.append(mat)
    if bevel > 0:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
    return o

def add_cyl(name, loc, r, depth, mat, rot=(0, 0, 0), seg=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o

def add_cyl_between(name, p1, p2, r, mat, seg=18):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    if diff.length < 1e-4:
        return None
    mid = (v1 + v2) * 0.5
    rot = diff.normalized().to_track_quat("Z", "Y").to_euler()
    return add_cyl(name, mid, r, diff.length, mat, rot=rot, seg=seg)

def add_red_string(name, p1, p2, mat, sag=0.045):
    v1, v2 = Vector(p1), Vector(p2)
    mid = (v1 + v2) * 0.5 + Vector((0.0, -0.014, -sag))
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = 0.0034
    cd.bevel_resolution = 3
    cd.resolution_u = 12
    sp = cd.splines.new("BEZIER")
    sp.bezier_points.add(2)
    pts = (v1, mid, v2)
    for bp, co in zip(sp.bezier_points, pts):
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    ob = bpy.data.objects.new(name, cd)
    scn.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob

def build_mystery_corkboard(center_x=0.0, wall_y=1.38, center_z=1.28):
    """Build a true 3D physical mysterious detective pin-and-red-string evidence wall!"""
    board_w, board_h = 4.10, 2.08
    cork_mat = make_cork_mat()
    frame_mat = make_mat("CorkFrame", (0.09, 0.048, 0.025), rough=0.45, coat=0.18, bump_scale=28.0, bump_str=0.08)
    brass_mat = make_mat("PushpinBrass", (0.86, 0.62, 0.18), rough=0.22, metallic=0.92)
    red_pin_mat = make_mat("PushpinRed", (0.72, 0.06, 0.06), rough=0.30, metallic=0.12)
    string_mat = make_mat("CrimsonYarn", (0.62, 0.028, 0.032), rough=0.88, spec=0.10)

    # Cork slab + dark walnut perimeter frame
    add_box("SetA_CorkBoard", (center_x, wall_y, center_z), (board_w, 0.026, board_h), cork_mat)
    # Use a UV-clean plane flush in front so the cork texture maps 1:1 nicely
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(center_x, wall_y - 0.015, center_z), rotation=(math.pi / 2, 0, 0))
    cp = bpy.context.active_object
    cp.name = "SetA_CorkFace"
    cp.scale = (board_w, board_h, 1.0)
    cp.data.materials.append(cork_mat)

    fw = 0.065
    add_box("SetA_CorkFrameT", (center_x, wall_y - 0.015, center_z + board_h * 0.5 + fw * 0.4), (board_w + fw * 2, 0.055, fw), frame_mat, bevel=0.008)
    add_box("SetA_CorkFrameB", (center_x, wall_y - 0.015, center_z - board_h * 0.5 - fw * 0.4), (board_w + fw * 2, 0.055, fw), frame_mat, bevel=0.008)
    add_box("SetA_CorkFrameL", (center_x - board_w * 0.5 - fw * 0.4, wall_y - 0.015, center_z), (fw, 0.055, board_h), frame_mat, bevel=0.008)
    add_box("SetA_CorkFrameR", (center_x + board_w * 0.5 + fw * 0.4, wall_y - 0.015, center_z), (fw, 0.055, board_h), frame_mat, bevel=0.008)

    rng = random.Random(2026)
    # Curated grid with organic overlap so pins/strings frame cleanly on both sides of the host!
    kinds = ["polaroid", "memo", "chart", "sticky"]
    layout = [
        (-1.78, 0.66, "chart"),    (-1.42, 0.66, "polaroid"), (-0.98, 0.70, "memo"),     (-0.56, 0.64, "chart"),
        ( 0.58, 0.66, "polaroid"), ( 1.02, 0.70, "memo"),     ( 1.44, 0.62, "polaroid"), ( 1.80, 0.64, "chart"),
        (-1.82, 0.20, "polaroid"), (-1.46, 0.24, "memo"),     (-1.04, 0.26, "polaroid"), (-0.64, 0.22, "sticky"),
        (-0.22, 0.58, "memo"),     ( 0.20, 0.60, "chart"),
        ( 0.66, 0.24, "chart"),    ( 1.08, 0.22, "polaroid"), ( 1.46, 0.20, "memo"),     ( 1.82, 0.22, "sticky"),
        (-1.76,-0.24, "memo"),     (-1.38,-0.18, "chart"),    (-0.96,-0.22, "sticky"),   (-0.56,-0.18, "polaroid"),
        ( 0.60,-0.20, "memo"),     ( 1.02,-0.18, "sticky"),   ( 1.42,-0.22, "chart"),    ( 1.78,-0.20, "polaroid"),
        (-1.60,-0.62, "sticky"),   (-1.26,-0.60, "polaroid"), (-0.82,-0.62, "memo"),     ( 0.84,-0.62, "polaroid"), ( 1.28,-0.58, "memo"),
    ]
    pins = []
    real_cursor = 0
    for idx, (ox, oz, kind) in enumerate(layout):
        cw = 0.21 if kind == "sticky" else (0.31 if kind == "polaroid" else 0.34)
        ch = 0.21 if kind == "sticky" else (0.36 if kind == "polaroid" else 0.27)
        layer = idx % 3
        py = wall_y - 0.024 - layer * 0.007
        cx = center_x + ox + rng.uniform(-0.04, 0.04)
        cz = center_z + oz + rng.uniform(-0.03, 0.03)
        tilt = math.radians(rng.uniform(-8.5, 8.5))

        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(cx, py, cz), rotation=(math.pi / 2, tilt, 0))
        card = bpy.context.active_object
        card.name = f"SetA_EvCard_{idx:02d}"
        card.scale = (cw, ch, 1.0)
        use_crop = (kind != "memo" and idx != 29)
        card.data.materials.append(make_evidence_card_mat(idx, kind, crop_cursor=real_cursor if use_crop else None))
        if use_crop:
            real_cursor += 1

        # 3D brass/crimson pushpin near top center of each card
        pin_x = cx + math.sin(tilt) * (ch * 0.39)
        pin_z = cz + math.cos(tilt) * (ch * 0.39)
        pin_y = py - 0.014
        pmat = red_pin_mat if idx % 3 == 0 else brass_mat
        add_cyl(f"SetA_PinShaft_{idx:02d}", (pin_x, py - 0.006, pin_z), 0.003, 0.014, brass_mat, rot=(math.pi / 2, 0, 0), seg=10)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.0115, location=(pin_x, pin_y, pin_z))
        head = bpy.context.active_object
        head.name = f"SetA_PinHead_{idx:02d}"
        head.data.materials.append(pmat)
        bpy.ops.object.shade_smooth()
        pins.append(Vector((pin_x, pin_y - 0.004, pin_z)))

    # Mysterious intersecting crimson red string web connecting clues across BOTH wings + overhead!
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 12), (12, 13), (13, 4), (4, 5), (5, 6), (6, 7),
        (0, 8), (8, 9), (9, 10), (10, 11), (1, 9), (1, 10), (2, 11), (3, 11),
        (8, 18), (9, 19), (10, 19), (10, 21), (11, 20), (18, 26), (19, 27), (21, 28), (26, 27), (27, 28),
        (4, 14), (5, 15), (6, 16), (7, 17), (14, 15), (15, 16), (16, 17),
        (14, 22), (15, 23), (16, 24), (17, 25), (22, 29), (24, 30), (29, 30),
        (3, 10), (12, 14), (13, 15), (11, 21), (14, 23), (2, 9), (5, 16), (0, 9), (6, 17), (18, 19), (24, 25),
    ]
    for ei, (a, b) in enumerate(edges):
        sag = 0.028 + 0.028 * ((pins[a] - pins[b]).length)
        add_red_string(f"SetA_RedString_{ei:02d}", pins[a], pins[b], string_mat, sag=min(0.085, sag))
    print(f"[CORKBOARD] Built {len(layout)} 3D cards, {len(pins)} pushpins, {len(edges)} red strings", flush=True)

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

def add_camera(name, loc, target, focus_obj=None, lens=42.0, fstop=2.8):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cam = bpy.data.objects.new(name, cd)
    scn.collection.objects.link(cam)
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if focus_obj is None:
        focus_obj = bpy.data.objects.new(f"{name}_Tgt", None)
        scn.collection.objects.link(focus_obj)
        focus_obj.location = Vector(target)
    cd.dof.use_dof = True
    cd.dof.focus_object = focus_obj
    cd.dof.aperture_fstop = fstop
    return cam

def add_sm7b_boom_mic(prefix, head_w, anchor_p, cam_side=-1.0):
    metal_blk = make_mat(f"{prefix}_MicBlk", (0.045, 0.048, 0.055), rough=0.32, metallic=0.85)
    trim_slv = make_mat(f"{prefix}_MicTrim", (0.34, 0.36, 0.40), rough=0.25, metallic=0.92)
    foam = make_mat(f"{prefix}_MicFoam", (0.032, 0.032, 0.036), rough=0.96, bump_scale=130.0, bump_str=0.22)

    mouth_target = head_w + Vector((0.0, -0.05, -0.075))
    mic_origin = head_w + Vector((0.075 * cam_side, -0.32, -0.245))
    aim_dir = (mouth_target - mic_origin).normalized()

    piv = bpy.data.objects.new(f"{prefix}_MicPivot", None)
    scn.collection.objects.link(piv)
    piv.location = mic_origin
    piv.rotation_euler = aim_dir.to_track_quat("Z", "Y").to_euler()

    def attach(obj):
        obj.parent = piv
        return obj

    attach(add_cyl(f"{prefix}_MicBackCap", (0, 0, -0.076), 0.024, 0.016, trim_slv, seg=28))
    attach(add_cyl(f"{prefix}_MicBody", (0, 0, -0.012), 0.025, 0.115, metal_blk, seg=28))
    attach(add_cyl(f"{prefix}_MicTrimRing", (0, 0, 0.040), 0.0265, 0.009, trim_slv, seg=28))
    attach(add_cyl(f"{prefix}_MicFoam", (0, 0, 0.078), 0.0295, 0.072, foam, seg=28))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.0295, location=(0, 0, 0.114))
    cap = bpy.context.active_object
    cap.name = f"{prefix}_MicFoamCap"
    cap.data.materials.append(foam)
    bpy.ops.object.shade_smooth()
    attach(cap)

    for sx in (-0.036, 0.036):
        attach(add_box(f"{prefix}_YokeSide_{sx:.2f}", (sx, 0, -0.040), (0.008, 0.018, 0.088), metal_blk))
    attach(add_box(f"{prefix}_YokeBottom", (0, 0, -0.084), (0.080, 0.020, 0.010), metal_blk))
    attach(add_cyl(f"{prefix}_YokePost", (0, 0, -0.105), 0.010, 0.040, metal_blk, seg=16))

    bpy.context.view_layer.update()
    mount_w = piv.matrix_world @ Vector((0, 0, -0.122))
    elbow_w = Vector((
        anchor_p.x * 0.62 + mount_w.x * 0.38,
        min(anchor_p.y, mount_w.y) - 0.05,
        anchor_p.z * 0.35 + mount_w.z * 0.65 - 0.08,
    ))
    add_cyl_between(f"{prefix}_BoomBasePost", anchor_p - Vector((0, 0, 0.04)), anchor_p + Vector((0, 0, 0.06)), 0.018, metal_blk, seg=20)
    add_cyl_between(f"{prefix}_BoomSeg1", anchor_p + Vector((0, 0, 0.05)), elbow_w, 0.011, metal_blk, seg=18)
    add_cyl_between(f"{prefix}_BoomSeg2", elbow_w, mount_w, 0.0095, metal_blk, seg=18)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.016, location=elbow_w)
    j = bpy.context.active_object
    j.name = f"{prefix}_BoomJoint"
    j.data.materials.append(metal_blk)

# ---------------------------------------------------------------------------
# MPFB2 Helpers: Materials, Asset Attachment, Full Shape Keys & Gesture Library
# ---------------------------------------------------------------------------
def eval_bone_head_w(rig, bone_name):
    dg = bpy.context.evaluated_depsgraph_get()
    er = rig.evaluated_get(dg)
    pb = er.pose.bones.get(bone_name)
    return (er.matrix_world @ pb.head) if pb else None

def tint_material_multiply(obj, col, factor=1.0, rough=None, sss_weight=None, spec=None):
    for slot in obj.material_slots:
        m = slot.material
        if not m or not m.use_nodes:
            continue
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        if bsdf.inputs["Base Color"].is_linked:
            src = bsdf.inputs["Base Color"].links[0].from_socket
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = factor
            mix.inputs["B"].default_value = (*col, 1.0)
            nt.links.new(src, mix.inputs["A"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        if rough is not None:
            bsdf.inputs["Roughness"].default_value = rough
        if spec is not None and "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec
        if sss_weight is not None and "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = sss_weight

def add_displace(obj, strength):
    mod = obj.modifiers.new("AntiClipDisplace", "DISPLACE")
    mod.strength = strength
    mod.mid_level = 0.0
    mod.direction = "NORMAL"

def try_attach_mhclo(body, mhclo_abs_path, asset_type="Clothes"):
    """Safely attach an extra MakeHuman .mhclo asset (e.g. glasses01 or bodyparts05 beard)."""
    try:
        hs_mod = __import__(f"{MPFB_NAME}.services.humanservice", fromlist=["HumanService"])
        HumanService = hs_mod.HumanService
        before = set(bpy.data.objects)
        HumanService.add_mhclo_asset(
            mhclo_abs_path, body, asset_type=asset_type, subdiv_levels=0, material_type="MAKESKIN"
        )
        added = [o for o in bpy.data.objects if o not in before]
        print(f"[ATTACH] {os.path.basename(mhclo_abs_path)} -> {[o.name for o in added]}", flush=True)
        return added
    except Exception as e:
        print(f"[ATTACH WARN] {os.path.basename(mhclo_abs_path)}: {e}", flush=True)
        return []

def attach_fallback_glasses(prefix, rig):
    frame_mat = make_mat(f"{prefix}_GlassFrame", (0.022, 0.022, 0.026), rough=0.20, metallic=0.25)
    lens_mat = make_mat(f"{prefix}_GlassLens", (0.86, 0.93, 1.0), rough=0.04, alpha=0.04, coat=1.0)
    bpy.context.view_layer.update()
    hc = eval_bone_head_w(rig, "head")
    g_pos = hc + Vector((0.0, -0.111, 0.049))
    g = bpy.data.objects.new(f"{prefix}_Glasses", None)
    scn.collection.objects.link(g)
    g.location = g_pos

    lens_w, lens_h, half_gap, bar, dep = 0.040, 0.024, 0.010, 0.0044, 0.0052
    def child(o):
        o.parent = g
        return o
    for side in (-1, 1):
        cx = side * (half_gap + lens_w * 0.5)
        child(add_box(f"{prefix}_RimT_{side}", (cx, 0, lens_h * 0.5), (lens_w + bar, dep, bar), frame_mat))
        child(add_box(f"{prefix}_RimB_{side}", (cx, 0, -lens_h * 0.5), (lens_w + bar, dep, bar), frame_mat))
        child(add_box(f"{prefix}_RimL_{side}", (cx - lens_w * 0.5, 0, 0), (bar, dep, lens_h + bar), frame_mat))
        child(add_box(f"{prefix}_RimR_{side}", (cx + lens_w * 0.5, 0, 0), (bar, dep, lens_h + bar), frame_mat))
        child(add_box(f"{prefix}_Lens_{side}", (cx, 0.001, 0), (lens_w - 0.002, 0.002, lens_h - 0.002), lens_mat))
        tx = side * (half_gap + lens_w + bar * 0.4)
        child(add_box(f"{prefix}_Arm_{side}", (tx, 0.068, 0.006), (0.0042, 0.135, 0.0058), frame_mat))
    child(add_box(f"{prefix}_Bridge", (0, -0.001, 0.006), (half_gap * 2.15, dep, bar * 1.1), frame_mat))

    bpy.context.view_layer.update()
    mw_before = g.matrix_world.copy()
    dg = bpy.context.evaluated_depsgraph_get()
    er = rig.evaluated_get(dg)
    if "head" in er.pose.bones:
        c = g.constraints.new("CHILD_OF")
        c.target = rig
        c.subtarget = "head"
        c.inverse_matrix = (er.matrix_world @ er.pose.bones["head"].matrix).inverted()
        g.matrix_world = mw_before

def set_bone_world(rig, frame, name, x=0.0, y=0.0, z=0.0):
    pb = rig.pose.bones.get(name)
    if not pb:
        return
    R = rig.data.bones[name].matrix_local.to_quaternion()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = R.inverted() @ Euler((x, y, z)).to_quaternion() @ R
    pb.keyframe_insert("rotation_quaternion", frame=frame)

def set_arm(rig, frame, side, fwd=0.0, spread=0.0, wrap=0.0, elbow=0.0):
    B, PB = rig.data.bones, rig.pose.bones
    s, sx = ("_r", -1) if side == "L" else ("_l", 1)
    sp_u = 0.14 + spread
    sp_l = max(-0.08, sp_u + wrap)
    def rest(b):
        return (B[b].tail_local - B[b].head_local).normalized()
    Du = Quaternion(X_AXIS, fwd) @ rest("upperarm" + s).rotation_difference(Vector((sx * sp_u, 0, -1)).normalized())
    Dl = Quaternion(X_AXIS, fwd + elbow) @ rest("lowerarm" + s).rotation_difference(Vector((sx * sp_l, 0, -1)).normalized())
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
        Du = Quaternion(X_AXIS, -1.42) @ rest("thigh" + s).rotation_difference(Vector((sx * 0.08, 0, -1)).normalized())
        Dl = Quaternion(X_AXIS, 0.05) @ rest("calf" + s).rotation_difference(Vector((sx * 0.05, 0, -1)).normalized())
        for b, D, Dp in (("thigh" + s, Du, Quaternion()), ("calf" + s, Dl, Du)):
            if b not in PB:
                continue
            R = B[b].matrix_local.to_quaternion()
            PB[b].rotation_mode = "QUATERNION"
            PB[b].rotation_quaternion = R.inverted() @ Dp.inverted() @ D @ R
            PB[b].keyframe_insert("rotation_quaternion", frame=frame)

def set_hand_pose(rig, frame, side, preset="relaxed"):
    """Key all finger joints for expressive pointing, counting 1-2-3, open palm, or relaxed grip."""
    s = "_r" if side == "L" else "_l"
    curls = {
        "relaxed": {"index": 0.28, "middle": 0.36, "ring": 0.44, "pinky": 0.50},
        "open":    {"index": 0.06, "middle": 0.08, "ring": 0.12, "pinky": 0.16},
        "point":   {"index": 0.02, "middle": 1.15, "ring": 1.25, "pinky": 1.32},
        "count1":  {"index": 0.02, "middle": 1.20, "ring": 1.28, "pinky": 1.35},
        "count2":  {"index": 0.02, "middle": 0.04, "ring": 1.25, "pinky": 1.32},
        "count3":  {"index": 0.02, "middle": 0.04, "ring": 0.08, "pinky": 1.25},
        "chop":    {"index": 0.12, "middle": 0.14, "ring": 0.16, "pinky": 0.18},
    }.get(preset, {"index": 0.3, "middle": 0.4, "ring": 0.45, "pinky": 0.5})
    for fn, amt in curls.items():
        for idx, k in ((1, 1.0), (2, 1.15), (3, 0.85)):
            pb = rig.pose.bones.get(f"{fn}_0{idx}{s}")
            if not pb:
                continue
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = Quaternion(X_AXIS, amt * k * 0.72)
            pb.keyframe_insert("rotation_quaternion", frame=frame)

# 10 Reusable Documentary Explainer Gestures (arm + hand + spine/head attitude)
GESTURE_LIBRARY = {
    "RF_Gesture_Neutral":      dict(L=(-0.34, 0.00, -0.14, -1.24, "relaxed"), R=(-0.34, 0.00, -0.14, -1.24, "relaxed"), spine=(0.00, 0.00), neck=(-0.02, 0.00)),
    "RF_Gesture_ExplainOpen":  dict(L=(-0.58, 0.04, -0.10, -1.16, "open"),    R=(-0.56, 0.04, -0.10, -1.18, "open"),    spine=(0.02, 0.00), neck=(-0.02, 0.02)),
    "RF_Gesture_PointRight":   dict(L=(-0.38, 0.00, -0.14, -1.26, "relaxed"), R=(-0.82, 0.06, -0.06, -1.02, "point"),   spine=(0.03, -0.05), neck=(-0.01, -0.08)),
    "RF_Gesture_Count1":       dict(L=(-0.38, 0.00, -0.14, -1.26, "relaxed"), R=(-0.74, 0.02, -0.10, -1.22, "count1"),  spine=(0.01, 0.02), neck=(-0.02, 0.04)),
    "RF_Gesture_Count2":       dict(L=(-0.38, 0.00, -0.14, -1.26, "relaxed"), R=(-0.76, 0.02, -0.10, -1.20, "count2"),  spine=(0.01, 0.02), neck=(-0.02, 0.04)),
    "RF_Gesture_Count3":       dict(L=(-0.38, 0.00, -0.14, -1.26, "relaxed"), R=(-0.78, 0.02, -0.10, -1.18, "count3"),  spine=(0.02, 0.03), neck=(-0.02, 0.05)),
    "RF_Gesture_EmphasisChop": dict(L=(-0.48, 0.02, -0.12, -1.14, "chop"),    R=(-0.56, 0.02, -0.12, -1.08, "chop"),    spine=(0.04, 0.00), neck=(0.01, 0.00)),
    "RF_Gesture_Shrug":        dict(L=(-0.44, 0.12, -0.04, -1.04, "open"),    R=(-0.44, 0.12, -0.04, -1.04, "open"),    spine=(-0.02, 0.00), neck=(-0.03, 0.04)),
    "RF_Gesture_ThinkChin":    dict(L=(-0.36, 0.00, -0.14, -1.24, "relaxed"), R=(-0.82, -0.02, -0.18, -1.32, "count1"), spine=(0.02, -0.03), neck=(0.03, -0.06)),
    "RF_Gesture_LeanIn":       dict(L=(-0.46, 0.03, -0.12, -1.10, "open"),    R=(-0.46, 0.03, -0.12, -1.10, "open"),    spine=(0.11, 0.00), neck=(-0.08, 0.00)),
}

def apply_gesture(rig, frame, gname):
    g = GESTURE_LIBRARY[gname]
    set_leg_seated(rig, frame)
    lf, ls, lw, le, lhand = g["L"]
    rf, rs, rw, re_, rhand = g["R"]
    set_arm(rig, frame, "L", fwd=lf, spread=ls, wrap=lw, elbow=le)
    set_arm(rig, frame, "R", fwd=rf, spread=rs, wrap=rw, elbow=re_)
    set_hand_pose(rig, frame, "L", lhand)
    set_hand_pose(rig, frame, "R", rhand)
    set_bone_world(rig, frame, "spine_01", x=g["spine"][0], z=g["spine"][1])
    set_bone_world(rig, frame, "neck_01", x=g["neck"][0], z=g["neck"][1])
    sh = 0.05 if "Shrug" in gname else 0.0
    set_bone_world(rig, frame, "clavicle_l", y=-sh)
    set_bone_world(rig, frame, "clavicle_r", y=sh)

def save_gesture_actions_library(rig):
    """Store all 10 reusable documentary gestures as fake_user Actions inside the .blend."""
    if not rig.animation_data:
        rig.animation_data_create()
    saved = 0
    for gname in GESTURE_LIBRARY:
        act = bpy.data.actions.get(gname)
        if act is None:
            act = bpy.data.actions.new(gname)
        act.use_fake_user = True
        rig.animation_data.action = act
        apply_gesture(rig, 1, gname)
        saved += 1
    rig.animation_data.action = None
    print(f"[ACTIONS] Saved {saved} reusable RF_Gesture_* Actions", flush=True)

def bake_full_faceunits_shapekeys(body):
    """Bake full MPFB2 expression + Rhubarb lip-sync viseme shape keys (A..H + emotions)."""
    try:
        import numpy as np
        units_dir = os.path.join(mpfb_data_dir(), "targets", "expression", "units")
        rdirs = glob.glob(os.path.join(units_dir, "*"))
        if not rdirs:
            print("[FACE] No faceunits01 targets directory found", flush=True)
            return
        rdir = rdirs[0]
        me = body.data
        n = len(me.vertices)
        if me.shape_keys is None:
            body.shape_key_add(name="Basis", from_mix=False)
        ref = np.empty(n * 3, np.float32)
        me.shape_keys.reference_key.data.foreach_get("co", ref)
        ref = ref.reshape(-1, 3)

        recipes = {
            "blink":       [("eye-left-closure", 1.0), ("eye-right-closure", 1.0)],
            "smile":       [("mouth-corner-puller", 0.85), ("cheek-raiser", 0.35)],
            "smirk":       [("mouth-corner-puller-left", 0.85), ("brow-outer-raiser-right", 0.35)],
            "brow_up":     [("brow-inner-raiser", 0.90), ("brow-outer-raiser", 0.75)],
            "brow_furrow": [("brow-lowerer", 0.95)],
            "serious":     [("brow-lowerer", 0.65), ("lip-tightener", 0.45)],
            "surprise":    [("brow-inner-raiser", 0.95), ("mouth-open", 0.50)],
            "talk":        [("mouth-open", 0.48)],
            # Rhubarb Lip Sync visemes (used directly by scripts/lip_sync_rhubarb.py!)
            "viseme_A":    [("lips-pressed-together", 0.70)],
            "viseme_B":    [("mouth-open", 0.16), ("mouth-stretcher", 0.35)],
            "viseme_C":    [("mouth-open", 0.42), ("mouth-stretcher", 0.25)],
            "viseme_D":    [("mouth-open", 0.85), ("jaw-drop", 0.65)],
            "viseme_E":    [("mouth-open", 0.46), ("lip-funneler", 0.65)],
            "viseme_F":    [("lip-puckerer", 0.85), ("mouth-open", 0.20)],
            "viseme_G":    [("lip-suck-bottom", 0.75), ("upper-lip-raiser", 0.30)],
            "viseme_H":    [("mouth-open", 0.32), ("tongue-out", 0.20)],
        }
        created = []
        for kn, items in recipes.items():
            d = np.zeros((n, 3), np.float32)
            ok = False
            for uname, w in items:
                fp = os.path.join(rdir, f"{uname}.target.gz")
                if not os.path.exists(fp):
                    continue
                ok = True
                for line in gzip.open(fp, "rt"):
                    p = line.split()
                    if p and not p[0].startswith("#") and int(p[0]) < n:
                        d[int(p[0])] += w * np.array([float(p[1]), -float(p[3]), float(p[2])], np.float32)
            if ok:
                kb = body.shape_key_add(name=kn, from_mix=False)
                kb.slider_max = 2.0
                kb.value = 0.0
                kb.data.foreach_set("co", (ref + d * 0.1).ravel())
                created.append(kn)
        print(f"[FACE] Baked {len(created)} shape keys: {created}", flush=True)
    except Exception as e:
        print(f"[FACE] skipped: {e}", flush=True)

def add_host_life(rig, body, seed=1):
    """Expressive 12-sec hero timeline showcasing gestures, brow acting, blinks & visemes."""
    rng = random.Random(seed)
    save_gesture_actions_library(rig)

    if not rig.animation_data:
        rig.animation_data_create()
    hero_act = bpy.data.actions.new(f"{rig.name}_HeroTimeline")
    hero_act.use_fake_user = True
    rig.animation_data.action = hero_act

    timeline = [
        (1,                  "RF_Gesture_Neutral"),
        (HERO_FRAME,         "RF_Gesture_ExplainOpen"),
        (int(FPS * 4.5),     "RF_Gesture_PointRight"),
        (int(FPS * 6.5),     "RF_Gesture_Count1"),
        (int(FPS * 7.8),     "RF_Gesture_Count2"),
        (int(FPS * 9.0),     "RF_Gesture_Count3"),
        (int(FPS * 10.4),    "RF_Gesture_ThinkChin"),
        (TOTAL_FRAMES,       "RF_Gesture_Neutral"),
    ]
    for fr, gname in timeline:
        apply_gesture(rig, max(1, min(TOTAL_FRAMES, fr)), gname)

    # Gentle living breathing + head micro-motion
    for fr in range(1, TOTAL_FRAMES + 1, max(12, FPS // 2)):
        t = fr / FPS
        br = math.sin(t * 2.0 + seed)
        set_bone_world(rig, fr, "clavicle_l", y=-0.015 * br)
        set_bone_world(rig, fr, "clavicle_r", y=0.015 * br)

    bake_full_faceunits_shapekeys(body)
    if body.data.shape_keys:
        kbs = body.data.shape_keys.key_blocks
        if "smile" in kbs:
            kbs["smile"].value = 0.25
            kbs["smile"].keyframe_insert("value", frame=1)
        if "blink" in kbs:
            kbs["blink"].value = 0.0
            kbs["blink"].keyframe_insert("value", frame=1)
            for bf in range(int(FPS * 2.2), TOTAL_FRAMES - 6, int(FPS * 3.1)):
                for df, val in ((0, 0.0), (2, 1.0), (5, 0.0)):
                    kbs["blink"].value = val
                    kbs["blink"].keyframe_insert("value", frame=bf + df)
        if "brow_up" in kbs:
            for fr, val in ((1, 0.0), (HERO_FRAME, 0.45), (int(FPS * 4.5), 0.15), (int(FPS * 9.0), 0.55), (int(FPS * 10.4), 0.0)):
                kbs["brow_up"].value = val
                kbs["brow_up"].keyframe_insert("value", frame=fr)
        if "brow_furrow" in kbs:
            for fr, val in ((1, 0.0), (int(FPS * 9.2), 0.0), (int(FPS * 10.4), 0.65), (TOTAL_FRAMES, 0.0)):
                kbs["brow_furrow"].value = val
                kbs["brow_furrow"].keyframe_insert("value", frame=fr)
        # Subtle varied visemes on hero timeline (overwritten cleanly by lip_sync_rhubarb.py for real episodes!)
        vis = [k for k in ("viseme_A", "viseme_B", "viseme_C", "viseme_D", "viseme_E", "viseme_F") if k in kbs]
        if vis:
            for tf in range(1, TOTAL_FRAMES, 8):
                chosen = rng.choice(vis)
                for vn in vis:
                    kbs[vn].value = rng.uniform(0.32, 0.68) if vn == chosen else 0.0
                    kbs[vn].keyframe_insert("value", frame=tf)
        elif "talk" in kbs:
            for tf in range(1, TOTAL_FRAMES, 6):
                kbs["talk"].value = rng.choice((0.05, 0.25, 0.45, 0.15))
                kbs["talk"].keyframe_insert("value", frame=tf)

def select_host_assets():
    skin = find_mh_asset("skins", ["middleage_indian", "south_asian", "middleage_asian_male", "young_asian_male", "young_caucasian_male", "male"])
    # Prefer cleaner short haircut over messy spiky hair
    hair = find_mh_asset(
        "hair",
        ["short02", "short01", "short03", "short04", "culturalibre_hair_01", "short"],
        exclude=("female", "ponytail", "long", "braid", "bob", "afro", "shaggy", "cloud", "messy"),
    )
    eyes = find_mh_asset("eyes", ["low-poly", "high-poly"])
    brows = find_mh_asset("eyebrows", ["eyebrow001", "eyebrow002", "eyebrow"])
    lashes = find_mh_asset("eyelashes", ["eyelashes01", "eyelash"])
    teeth = find_mh_asset("teeth", ["teeth_base", "teeth"])
    shirt = find_mh_asset(
        "clothes",
        ["male_casualsuit01", "male_casualsuit02", "male_casualsuit", "polo", "short_sleeve_shirt", "male_elegantsuit01", "shirt"],
        exclude=("female", "dress", "skirt", "bra", "bikini", "corset", "worksuit_f", "wedding"),
    )
    is_full_suit = bool(shirt and ("casualsuit" in shirt.lower() or "elegantsuit" in shirt.lower()))
    pants = None if is_full_suit else find_mh_asset("clothes", ["pants", "jeans", "trouser", "slack"], exclude=("female", "skirt"))
    shoes = find_mh_asset("clothes", ["shoes01", "shoes02", "sneaker", "shoes", "boot"], exclude=("heel", "female", "overknee"))

    # Prefer clean optical documentary glasses (avoid Doc Ock / 3D / leopard sunglasses!)
    glasses_hits = find_all_mhclo_matching(
        ["optical_glasses", "glasses_library_male", "glasses_frames"],
        exclude=("sunglass", "goggle", "sci", "doc_ock", "3d_glasses", "leopard"),
    )
    if not glasses_hits:
        glasses_hits = find_all_mhclo_matching(["glasses"], exclude=("sunglass", "goggle", "doc_ock", "3d_glasses", "leopard"))
    # Clean-shaven face per user preference ("dadhi beard hta clean face shi tha")
    beard_hits = []
    return dict(
        skin=skin, hair=hair, eyes=eyes, brows=brows, lashes=lashes, teeth=teeth,
        shirt=shirt, is_full_suit=is_full_suit, pants=pants, shoes=shoes,
        glasses_path=glasses_hits[0][1] if glasses_hits else None,
        beard_path=beard_hits[0][1] if beard_hits else None,
    )

def build_host(name, loc, seat_top_z=None, rot_z_deg=0.0, shirt_col=(0.48, 0.25, 0.17), animate=True, subdiv=1):
    hs_mod = __import__(f"{MPFB_NAME}.services.humanservice", fromlist=["HumanService"])
    HumanService = hs_mod.HumanService
    assets = select_host_assets()
    print(f"[HOST {name}] {assets}", flush=True)

    info = HumanService._create_default_human_info_dict()
    info["phenotype"].update(gender=1.0, age=0.40, weight=0.52, muscle=0.58, height=0.52)
    info["name"] = name
    info["rig"] = "game_engine"
    if assets["eyes"]: info["eyes"] = assets["eyes"]
    if assets["brows"]: info["eyebrows"] = assets["brows"]
    if assets["lashes"]: info["eyelashes"] = assets["lashes"]
    if assets["teeth"]: info["teeth"] = assets["teeth"]
    if assets["hair"]: info["hair"] = assets["hair"]
    if assets["skin"]: info["skin_mhmat"] = assets["skin"]
    info["skin_material_type"] = "ENHANCED_SSS"
    info["clothes"] = list(dict.fromkeys([c for c in (assets["shirt"], assets["pants"], assets["shoes"]) if c]))

    st = HumanService.get_default_deserialization_settings()
    st["subdiv_levels"] = subdiv
    body = HumanService.deserialize_from_dict(info, st)
    rig = body.parent
    rig.name = f"{name}_Rig"
    body.name = f"{name}_Body"
    rig.location = loc
    rig.rotation_euler = (0, 0, math.radians(rot_z_deg))

    # Warm natural South Asian skin tone + gentle SSS (zero cyan blotches in EEVEE!)
    tint_material_multiply(body, (0.78, 0.57, 0.44), factor=0.86, rough=0.52, sss_weight=0.14)

    # Attach real CC0 beard/stubble (bodyparts05) and fitted eyeglasses (glasses01)!
    if assets["beard_path"]:
        for o in try_attach_mhclo(body, assets["beard_path"], asset_type="Clothes"):
            tint_material_multiply(o, (0.04, 0.03, 0.025), factor=1.0, rough=0.88, spec=0.10)
    glasses_loaded = False
    if assets["glasses_path"]:
        added = try_attach_mhclo(body, assets["glasses_path"], asset_type="Clothes")
        if added:
            glasses_loaded = True
            for o in added:
                print(f"[GLASSES MATS] {o.name}: {[s.material.name for s in o.material_slots if s.material]}", flush=True)
                for slot in o.material_slots:
                    m = slot.material
                    if not m or not m.use_nodes:
                        continue
                    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if not bsdf:
                        continue
                    nm = m.name.lower()
                    if any(k in nm for k in ("lens", "lense", "glass_clear", "glazing")):
                        if not bsdf.inputs["Alpha"].is_linked:
                            bsdf.inputs["Alpha"].default_value = 0.05
                        if hasattr(m, "surface_render_method"):
                            m.surface_render_method = "BLENDED"
                    elif not bsdf.inputs["Base Color"].is_linked:
                        bsdf.inputs["Base Color"].default_value = (0.025, 0.025, 0.03, 1.0)
                        bsdf.inputs["Roughness"].default_value = 0.22

    for ch in [o for o in bpy.data.objects if o.parent == rig and o is not body]:
        nl = ch.name.lower()
        if assets["hair"] and os.path.basename(assets["hair"]).split(".")[0].lower() in nl:
            tint_material_multiply(ch, (0.035, 0.025, 0.02), factor=1.0, rough=0.84, spec=0.14)
        elif assets["shirt"] and os.path.basename(assets["shirt"]).split(".")[0].lower() in nl:
            tint_material_multiply(ch, shirt_col, factor=0.82 if assets["is_full_suit"] else 1.0, rough=0.84)
            add_displace(ch, 0.008 if assets["is_full_suit"] else 0.014)
        elif assets["pants"] and os.path.basename(assets["pants"]).split(".")[0].lower() in nl:
            tint_material_multiply(ch, (0.035, 0.04, 0.055), factor=1.0, rough=0.88)
            add_displace(ch, 0.008)

    if animate:
        add_host_life(rig, body, seed=1 if name == "Host_Desk" else 9)
    else:
        bake_full_faceunits_shapekeys(body)

    if seat_top_z is not None:
        scn.frame_set(HERO_FRAME)
        bpy.context.view_layer.update()
        pelvis_w = eval_bone_head_w(rig, "pelvis")
        if pelvis_w is not None:
            dz = (seat_top_z + 0.135) - pelvis_w.z
            rig.location.z += dz
            bpy.context.view_layer.update()
            print(f"[SNAP] {name} seat_top={seat_top_z:.3f} dz={dz:.3f}", flush=True)

    if not glasses_loaded and "head" in rig.pose.bones:
        attach_fallback_glasses(name, rig)

    head_w = eval_bone_head_w(rig, "head") or (Vector(loc) + Vector((0, 0, 1.50)))
    eye_w = head_w + Vector((0.0, -0.095, 0.068))
    return rig, body, head_w, eye_w

def export_standalone_character(out_dir):
    """Build upright rest-pose Mixamo-ready copy of the RelateFiles host and export .glb/.fbx/.blend."""
    exp_dir = os.path.join(out_dir, "exports")
    os.makedirs(exp_dir, exist_ok=True)
    rig, body, _, _ = build_host("RF_Host_Export", (0.0, 0.0, 0.0), seat_top_z=None, animate=False, subdiv=0)
    save_gesture_actions_library(rig)
    bpy.context.view_layer.update()

    # Collect rig + all its children (body, hair, beard, glasses, suit, shoes, eyes, brows, teeth)
    char_objs = [rig] + [o for o in bpy.data.objects if o.parent == rig]
    # Also include fallback glasses empty + children if attached via CHILD_OF
    for o in list(bpy.data.objects):
        if o.name.startswith("RF_Host_Export_") and o not in char_objs:
            char_objs.append(o)

    bpy.ops.object.select_all(action="DESELECT")
    for o in char_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig

    glb_p = os.path.join(exp_dir, "relatefiles_host.glb")
    try:
        bpy.ops.export_scene.gltf(
            filepath=glb_p, export_format="GLB", use_selection=True, export_yup=True, export_texcoords=True, export_materials="EXPORT"
        )
        print(f"[EXPORT] GLB saved ({os.path.getsize(glb_p)/1024/1024:.2f} MB) -> {glb_p}", flush=True)
    except Exception as e:
        print(f"[EXPORT WARN] GLB failed: {e}", flush=True)

    fbx_p = os.path.join(exp_dir, "relatefiles_host_mixamo.fbx")
    try:
        bpy.ops.export_scene.fbx(
            filepath=fbx_p, use_selection=True, path_mode="COPY", embed_textures=True,
            add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y",
        )
        print(f"[EXPORT] FBX saved ({os.path.getsize(fbx_p)/1024/1024:.2f} MB) -> {fbx_p}", flush=True)
    except Exception as e:
        print(f"[EXPORT WARN] FBX failed: {e}", flush=True)

    blend_p = os.path.join(exp_dir, "relatefiles_host.blend")
    try:
        bpy.ops.file.pack_all()
        blocks = set(char_objs) | {a for a in bpy.data.actions if a.name.startswith("RF_Gesture_")}
        bpy.data.libraries.write(blend_p, blocks, fake_user=True)
        print(f"[EXPORT] BLEND saved ({os.path.getsize(blend_p)/1024/1024:.2f} MB) -> {blend_p}", flush=True)
    except Exception as e:
        print(f"[EXPORT WARN] BLEND failed: {e}", flush=True)

    # Clean up temporary upright export objects so relatefiles_studio.blend stays spotless!
    for o in list(char_objs):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.object.select_all(action="DESELECT")

# ---------------------------------------------------------------------------
# Optionally export upright Mixamo-ready standalone character first
# ---------------------------------------------------------------------------
if ARGS.export_char:
    export_standalone_character(ARGS.out)

# ---------------------------------------------------------------------------
# BUILD SET A (x = 0): Dark Walnut Desk + REAL 3D Mysterious Corkboard
# ---------------------------------------------------------------------------
walnut_mat = make_mat("WalnutDesk", (0.11, 0.058, 0.030), rough=0.38, coat=0.28, bump_scale=28.0, bump_str=0.08)
steel_dark = make_mat("SteelDark", (0.075, 0.08, 0.095), rough=0.34, metallic=0.88)
floor_dark = make_mat("FloorDark", (0.055, 0.06, 0.075), rough=0.45, coat=0.20)
glass_mat = make_mat("WaterGlass", (0.78, 0.90, 0.98), rough=0.06, alpha=0.30, coat=1.0)
wall_dark = make_mat("WallDark", (0.035, 0.04, 0.058), rough=0.92, spec=0.04)

add_box("SetA_Floor", (0, 0, -0.05), (7.5, 6.5, 0.1), floor_dark)
add_box("SetA_BackWall", (0, 1.48, 1.55), (7.5, 0.12, 3.4), wall_dark)
build_mystery_corkboard(center_x=0.0, wall_y=1.39, center_z=1.34)

add_box("SetA_DeskTop", (0, -0.38, 0.74), (1.95, 0.72, 0.055), walnut_mat, bevel=0.008)
add_box("SetA_DeskLegL", (-0.86, -0.38, 0.36), (0.06, 0.60, 0.72), steel_dark)
add_box("SetA_DeskLegR", (0.86, -0.38, 0.36), (0.06, 0.60, 0.72), steel_dark)
add_cyl("SetA_WaterGlass", (0.44, -0.26, 0.84), 0.040, 0.135, glass_mat)
add_box("SetA_ChairSeat", (0, 0.16, 0.46), (0.54, 0.52, 0.08), steel_dark, bevel=0.015)
add_box("SetA_ChairBack", (0, 0.42, 0.82), (0.50, 0.08, 0.70), steel_dark, bevel=0.02)

host_a_rig, host_a_body, head_a, eye_a = build_host("Host_Desk", (0.0, 0.18, 0.0), seat_top_z=0.50, animate=True, subdiv=1)
add_sm7b_boom_mic("SetA", head_a, Vector((-0.56, -0.36, 0.77)), cam_side=-1.0)

add_area("SetA_Key", (-1.55, -1.75, 2.02), eye_a, 72.0, 1.35, (1.0, 0.86, 0.68))
add_area("SetA_RimCool", (1.65, 0.62, 1.98), eye_a, 32.0, 1.35, (0.50, 0.64, 1.0))
add_area("SetA_BoardSpot", (0.0, -0.15, 2.38), (0, 1.38, 1.34), 22.0, 2.2, (1.0, 0.86, 0.66))
add_area("SetA_FillSoft", (1.40, -1.65, 1.35), eye_a, 16.0, 1.8, (0.86, 0.90, 1.0))

focus_a = bpy.data.objects.new("SetA_FocusEye", None)
scn.collection.objects.link(focus_a)
focus_a.location = eye_a
cam_a = add_camera("Cam_A_Desk_Front", eye_a + Vector((0.04, -1.86, -0.02)), eye_a + Vector((0.0, 0.0, -0.14)), focus_a, lens=35.0, fstop=2.8)
cam_b = add_camera("Cam_B_Desk_Side34", eye_a + Vector((-0.98, -1.32, 0.02)), eye_a + Vector((0.0, 0.0, -0.10)), focus_a, lens=50.0, fstop=2.6)

# ---------------------------------------------------------------------------
# BUILD SET B (x = 12): Preserved Approved Red Couch + Slats + Amber LEDs
# ---------------------------------------------------------------------------
BX = 12.0
sofa_mat = make_mat("CrimsonSofa", (0.30, 0.014, 0.016), rough=0.90, bump_scale=95.0, bump_str=0.14)
slat_mat = make_mat("AcousticWalnut", (0.14, 0.072, 0.036), rough=0.60, bump_scale=35.0, bump_str=0.08)
felt_dark = make_mat("AcousticFelt", (0.022, 0.022, 0.026), rough=0.96)
curtain_mat = make_mat("BurgundyCurtain", (0.18, 0.016, 0.024), rough=0.92, bump_scale=40.0, bump_str=0.12)
orange_led = make_mat("WarmAmberTube", (1.0, 0.40, 0.08), emission=(1.0, 0.34, 0.05), em_strength=7.5)
blue_neon = make_mat("BlueNeonAccent", (0.14, 0.55, 1.0), emission=(0.14, 0.58, 1.0), em_strength=5.5)
lamp_shade = make_mat("LampShade", (1.0, 0.68, 0.28), emission=(1.0, 0.62, 0.22), em_strength=3.8)

add_box("SetB_Floor", (BX, 0, -0.05), (7.5, 6.5, 0.1), floor_dark)
add_box("SetB_BackWall", (BX, 1.50, 1.55), (7.5, 0.12, 3.4), felt_dark)

for i in range(-19, 20):
    add_box(f"SetB_Slat_{i}", (BX + i * 0.11, 1.42, 1.45), (0.052, 0.038, 3.0), slat_mat)
for lx in (BX - 0.88, BX - 0.22, BX + 0.44, BX + 1.10):
    add_cyl(f"SetB_LED_{lx:.1f}", (lx, 1.40, 1.45), 0.014, 2.45, orange_led)
for i in range(6):
    add_cyl(f"SetB_Curtain_{i}", (BX - 1.75 + i * 0.11, 1.18 + (i % 2) * 0.04, 1.45), 0.075, 3.0, curtain_mat, seg=16)

add_box("SetB_SofaBase", (BX, 0.28, 0.22), (2.15, 0.84, 0.34), sofa_mat, bevel=0.04)
add_box("SetB_SofaSeat", (BX, 0.24, 0.43), (2.00, 0.76, 0.18), sofa_mat, bevel=0.05)
add_box("SetB_SofaBack", (BX, 0.64, 0.78), (2.10, 0.24, 0.68), sofa_mat, bevel=0.06)
add_box("SetB_SofaArmL", (BX - 1.04, 0.26, 0.54), (0.20, 0.80, 0.48), sofa_mat, bevel=0.05)
add_box("SetB_SofaArmR", (BX + 1.04, 0.26, 0.54), (0.20, 0.80, 0.48), sofa_mat, bevel=0.05)

add_cyl("SetB_SideTable", (BX + 1.38, 0.62, 0.34), 0.22, 0.68, walnut_mat)
add_cyl("SetB_LampStem", (BX + 1.38, 0.62, 0.84), 0.018, 0.34, steel_dark)
add_cyl("SetB_LampShade", (BX + 1.38, 0.62, 1.08), 0.16, 0.22, lamp_shade)
add_box("SetB_BlueNeon", (BX + 1.85, 1.36, 1.50), (0.04, 0.04, 1.15), blue_neon)

host_b_rig, host_b_body, head_b, eye_b = build_host("Host_Couch", (BX, 0.22, 0.0), seat_top_z=0.52, animate=True, subdiv=1)
add_sm7b_boom_mic("SetB", head_b, Vector((BX - 0.56, -0.34, 0.36)), cam_side=-1.0)

add_area("SetB_Key", (BX + 1.45, -1.72, 2.02), eye_b, 68.0, 1.35, (1.0, 0.83, 0.62))
add_area("SetB_RimCool", (BX - 1.55, 0.72, 1.92), eye_b, 30.0, 1.50, (0.38, 0.72, 1.0))
add_area("SetB_LampGlow", (BX + 1.38, 0.62, 1.08), (BX, 0.25, 1.05), 28.0, 0.6, (1.0, 0.62, 0.24))
add_area("SetB_FillSoft", (BX - 1.45, -1.65, 1.35), eye_b, 16.0, 1.8, (0.85, 0.88, 1.0))

focus_b = bpy.data.objects.new("SetB_FocusEye", None)
scn.collection.objects.link(focus_b)
focus_b.location = eye_b
cam_c = add_camera("Cam_C_Couch_Front", eye_b + Vector((-0.06, -1.80, -0.02)), eye_b + Vector((0.0, 0.0, -0.12)), focus_b, lens=38.0, fstop=2.6)
cam_d = add_camera("Cam_D_Couch_Side34", eye_b + Vector((1.02, -1.38, 0.02)), eye_b + Vector((0.0, 0.0, -0.10)), focus_b, lens=48.0, fstop=2.6)

# Pack all textures cleanly inside relatefiles_studio.blend
scn.camera = cam_a
os.makedirs(ARGS.out, exist_ok=True)
bpy.ops.file.pack_all()
blend_path = os.path.join(ARGS.out, "relatefiles_studio.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print(f"[STUDIO SAVED] {blend_path}", flush=True)

# Render 4-camera verification stills + 4-pose expression showcase sheet!
if ARGS.mode == "stills":
    stills_dir = os.path.join(ARGS.out, "stills")
    expr_dir = os.path.join(ARGS.out, "expressions")
    os.makedirs(stills_dir, exist_ok=True)
    os.makedirs(expr_dir, exist_ok=True)

    scn.frame_set(HERO_FRAME)
    for cam in (cam_a, cam_b, cam_c, cam_d):
        scn.camera = cam
        out_p = os.path.join(stills_dir, f"{cam.name}.png")
        scn.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[STILL] Rendered {cam.name}", flush=True)

    # Render 4 distinct expression + gesture showcase shots on Set A!
    scn.camera = cam_a
    expr_shots = [
        ("Expr_1_ExplainOpen", HERO_FRAME),
        ("Expr_2_PointRight",  int(FPS * 4.5)),
        ("Expr_3_Count3",      int(FPS * 9.0)),
        ("Expr_4_ThinkChin",   int(FPS * 10.4)),
    ]
    for label, fr in expr_shots:
        scn.frame_set(max(1, min(TOTAL_FRAMES, fr)))
        out_p = os.path.join(expr_dir, f"{label}.png")
        scn.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[EXPR] Rendered {label} (f{fr})", flush=True)
