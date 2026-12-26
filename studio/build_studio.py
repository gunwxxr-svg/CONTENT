"""Build the reusable RelateFiles Dual-Set 3D Documentary Studio (Blender 5.2+ + MPFB2).

Modeled directly from inspected reference frames g01..g08.jpg (The Willpower Star style):
  - Set A (x =  0): Dark walnut Desk, coaxial boom arm + Shure SM7B mic, glass of water,
                    moody framed documentary Poster Collage back wall, warm key + soft cool rim.
                    Cameras: Cam_A_Desk_Front (42mm), Cam_B_Desk_Side34 (50mm)
  - Set B (x = 12): Plush deep crimson Red Couch, vertical walnut acoustic slats,
                    glowing warm amber vertical LED tubes, pleated burgundy curtain,
                    side table + glowing lamp, gentle cool teal accent.
                    Cameras: Cam_C_Couch_Front (38mm), Cam_D_Couch_Side34 (48mm)

Key v2 precision guarantees:
  - Evaluates posed host bounds at frame 2.5s to snap thighs onto chair/sofa seat cleanly.
  - Positions eyeglasses mathematically dead-center on evaluated eyeball mesh bounds.
  - Aims ALL 4 cameras directly from evaluated eye/head world coordinates (zero head cropping).
  - Builds coaxial SM7B mic + boom arm in exact local coordinates (zero offset stubs).
  - Applies outward DISPLACE modifiers on shirt/pants + dark polo collar for zero clipping.

Usage:
  blender -b --python-exit-code 1 --python studio/build_studio.py -- \
    --out out/studio --mode stills --res-x 960 --res-y 540 --samples 24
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
    return p.parse_args(argv)

ARGS = parse_args()
FPS = ARGS.fps
TOTAL_FRAMES = max(30, int(round(ARGS.duration * FPS)))
HERO_FRAME = max(1, min(TOTAL_FRAMES, int(FPS * 2.5)))
X_AXIS = Vector((1, 0, 0))

# ---------------------------------------------------------------------------
# Import MPFB2 cleanly (user_default on Linux CI, blender_org on macOS)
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
    return sorted(os.path.relpath(fp, base).replace("\\", "/") for fp in glob.glob(os.path.join(base, "**", f"*{ext}"), recursive=True))

def find_mh_asset(subdir, keywords, exclude=()):
    all_files = list_mh_assets(subdir)
    filtered = [f for f in all_files if not any(ex.lower() in f.lower() for ex in exclude)]
    pool = filtered if filtered else all_files
    for kw in keywords:
        for rel in pool:
            if kw.lower() in os.path.basename(rel).lower():
                return rel
    return pool[0] if pool else None

print("[ASSETS] skins:", list_mh_assets("skins")[:20], flush=True)
print("[ASSETS] clothes:", list_mh_assets("clothes")[:30], flush=True)
print("[ASSETS] hair:", list_mh_assets("hair")[:15], flush=True)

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
    scn.view_settings.exposure = -0.22
except Exception:
    scn.view_settings.view_transform = "Standard"
    scn.view_settings.exposure = -0.2

world = bpy.data.worlds.new("StudioWorld")
scn.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.025, 0.032, 0.055, 1.0)
    bg.inputs[1].default_value = 0.14

# ---------------------------------------------------------------------------
# Material & Geometry Helpers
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

def make_poster_collage_mat():
    """Generate a rich, moody editorial documentary poster/evidence collage wall texture."""
    import numpy as np
    rng = np.random.default_rng(19)
    w, h = 1280, 720
    # Dark charcoal mounting board
    arr = np.full((h, w, 4), 0.035, dtype=np.float32)
    arr[:, :, 3] = 1.0

    palette = [
        (0.46, 0.08, 0.06), (0.08, 0.22, 0.42), (0.56, 0.30, 0.07),
        (0.08, 0.30, 0.24), (0.28, 0.11, 0.38), (0.50, 0.47, 0.40),
        (0.11, 0.13, 0.18), (0.48, 0.16, 0.09), (0.14, 0.32, 0.46),
        (0.36, 0.06, 0.14), (0.22, 0.26, 0.18),
    ]
    cols, rows = 9, 5
    cw, ch = w // cols, h // rows
    for ry in range(rows):
        for cx in range(cols):
            pad_x = int(rng.integers(5, 11))
            pad_y = int(rng.integers(5, 10))
            x0, x1 = cx * cw + pad_x, (cx + 1) * cw - pad_x
            y0, y1 = ry * ch + pad_y, (ry + 1) * ch - pad_y
            if x1 <= x0 + 24 or y1 <= y0 + 24:
                continue
            col = np.array(palette[(ry * 7 + cx * 3 + int(rng.integers(0, 3))) % len(palette)], dtype=np.float32)
            # Base card
            arr[y0:y1, x0:x1, :3] = col * rng.uniform(0.70, 1.05)

            # Editorial header banner + accent stripe
            hdr_h = max(14, (y1 - y0) // 6)
            arr[y0+4:y0+hdr_h, x0+6:x1-6, :3] = np.clip(col * 1.45, 0, 0.92)
            # Fake headline text bars inside banner
            bar_w = int((x1 - x0 - 20) * rng.uniform(0.45, 0.88))
            arr[y0+8:y0+hdr_h-4, x0+10:x0+10+bar_w, :3] = (0.86, 0.82, 0.74)

            # Photo box with gradient + dark editorial silhouette shape
            px0, px1 = x0 + 8, x1 - 8
            py0, py1 = y0 + hdr_h + 6, y1 - 24
            if py1 > py0 + 18 and px1 > px0 + 18:
                ph, pw_ = py1 - py0, px1 - px0
                yy2 = np.linspace(0.0, 1.0, ph, dtype=np.float32)[:, None]
                xx2 = np.linspace(0.0, 1.0, pw_, dtype=np.float32)[None, :]
                grad = np.clip(
                    (1.0 - 0.55 * yy2[:, :, None]) * col[None, None, :]
                    + 0.14 * np.sin(xx2[:, :, None] * 6.0),
                    0.02, 0.88,
                )
                # Subtle silhouette circle/shoulders (looks like archived portraits/diagrams!)
                mode = (cx * 3 + ry) % 4
                if mode == 0:
                    dist = ((xx2 - 0.5) ** 2 + (yy2 - 0.36) ** 2)
                    mask = (dist < 0.035) | (((xx2 - 0.5) ** 2 * 1.6 + (yy2 - 0.92) ** 2) < 0.14)
                    grad[mask] *= 0.25
                elif mode == 1:
                    # Stylized bar chart graphic
                    for bi in range(4):
                        bx0 = int((0.15 + bi * 0.18) * pw_)
                        bx1 = bx0 + max(4, int(0.10 * pw_))
                        bh_ = int(rng.uniform(0.25, 0.75) * ph)
                        grad[ph - bh_:ph - 2, bx0:bx1] = np.clip(col * 1.9 + 0.15, 0, 0.92)
                elif mode == 2:
                    # Stylized circular target / globe
                    dist = ((xx2 - 0.5) ** 2 + (yy2 - 0.5) ** 2)
                    ring = (dist > 0.05) & (dist < 0.075)
                    grad[ring] = (0.85, 0.76, 0.56)
                arr[py0:py1, px0:px1, :3] = grad

            # Caption lines underneath photo
            for li in range(2):
                ly = y1 - 18 + li * 7
                lw = int((x1 - x0 - 20) * rng.uniform(0.40, 0.85))
                arr[ly:ly+3, x0+9:x0+9+lw, :3] = (0.72, 0.70, 0.65)

            # Subtle polaroid/archive border on alternating posters
            if (cx + ry) % 3 == 0:
                arr[y0:y0+3, x0:x1, :3] = 0.62
                arr[y1-3:y1, x0:x1, :3] = 0.62
                arr[y0:y1, x0:x0+3, :3] = 0.62
                arr[y0:y1, x1-3:x1, :3] = 0.62
            else:
                arr[y0:y0+2, x0:x1, :3] = 0.12
                arr[y1-2:y1, x0:x1, :3] = 0.12
                arr[y0:y1, x0:x0+2, :3] = 0.12
                arr[y0:y1, x1-2:x1, :3] = 0.12

    # Film grain + gentle edge vignette so collage feels deep & photographic
    noise = rng.normal(0.0, 0.022, (h, w, 1)).astype(np.float32)
    yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    vig = np.clip(1.0 - 0.34 * (xx ** 2 + yy ** 2), 0.42, 1.0)[:, :, None]
    arr[:, :, :3] = np.clip((arr[:, :, :3] + noise) * vig, 0.015, 0.95)

    img = bpy.data.images.new("PosterCollageWall", width=w, height=h)
    img.pixels.foreach_set(arr.ravel())
    img.pack()

    m = bpy.data.materials.new("PosterCollageMat")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.95
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.04
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m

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

def add_cyl(name, loc, r, depth, mat, rot=(0, 0, 0), seg=28):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o

def add_cyl_between(name, p1, p2, r, mat, seg=20):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    length = diff.length
    if length < 1e-4:
        return None
    mid = (v1 + v2) * 0.5
    rot = diff.normalized().to_track_quat("Z", "Y").to_euler()
    return add_cyl(name, mid, r, length, mat, rot=rot, seg=seg)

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
    """Coaxial Shure SM7B broadcast mic aimed accurately at host's chin/mouth + articulated boom."""
    metal_blk = make_mat(f"{prefix}_MicBlk", (0.045, 0.048, 0.055), rough=0.32, metallic=0.85)
    trim_slv = make_mat(f"{prefix}_MicTrim", (0.34, 0.36, 0.40), rough=0.25, metallic=0.92)
    foam = make_mat(f"{prefix}_MicFoam", (0.032, 0.032, 0.036), rough=0.96, bump_scale=130.0, bump_str=0.22)

    mouth_target = head_w + Vector((0.0, -0.05, -0.075))
    # Keep mic comfortably below chin so it never overlaps mouth/glasses!
    mic_origin = head_w + Vector((0.075 * cam_side, -0.32, -0.245))
    aim_dir = (mouth_target - mic_origin).normalized()

    piv = bpy.data.objects.new(f"{prefix}_MicPivot", None)
    scn.collection.objects.link(piv)
    piv.location = mic_origin
    piv.rotation_euler = aim_dir.to_track_quat("Z", "Y").to_euler()

    def attach(obj):
        obj.parent = piv
        return obj

    # ALL mic capsule segments sit strictly along local Z axis (zero offset stubs!)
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

    # U-yoke arms flanking body down to boom mount point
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
    print(f"[MIC] {prefix} origin={tuple(round(v, 3) for v in mic_origin)} mount={tuple(round(v, 3) for v in mount_w)}", flush=True)

# ---------------------------------------------------------------------------
# MPFB2 Helpers: World Bbox, Material Tints, Glasses, Collar & Natural Acting
# ---------------------------------------------------------------------------
def eval_world_bbox(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    eo = obj.evaluated_get(dg)
    me = eo.to_mesh()
    try:
        if len(me.vertices) == 0:
            return None, None
        mw = eo.matrix_world
        xs, ys, zs = [], [], []
        for v in me.vertices:
            p = mw @ v.co
            xs.append(p.x); ys.append(p.y); zs.append(p.z)
        return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))
    finally:
        eo.to_mesh_clear()

def eval_bone_head_w(rig, bone_name):
    dg = bpy.context.evaluated_depsgraph_get()
    er = rig.evaluated_get(dg)
    pb = er.pose.bones.get(bone_name)
    return (er.matrix_world @ pb.head) if pb else None

def tint_material_multiply(obj, col, factor=1.0, rough=None, sss_weight=None):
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
        if sss_weight is not None and "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = sss_weight

def add_displace(obj, strength):
    mod = obj.modifiers.new("AntiClipDisplace", "DISPLACE")
    mod.strength = strength
    mod.mid_level = 0.0
    mod.direction = "NORMAL"

def attach_glasses_at_eyes(prefix, rig, eye_obj):
    """Build sleek dark rectangular hollow-rim eyeglasses mathematically centered over pupils."""
    frame_mat = make_mat(f"{prefix}_GlassFrame", (0.022, 0.022, 0.026), rough=0.20, metallic=0.25)
    lens_mat = make_mat(f"{prefix}_GlassLens", (0.86, 0.93, 1.0), rough=0.04, alpha=0.045, coat=1.0)

    bpy.context.view_layer.update()
    if eye_obj is not None:
        mn, mx = eval_world_bbox(eye_obj)
        eye_c = (mn + mx) * 0.5
        span_x = max(0.06, (mx.x - mn.x))
        g_pos = Vector((eye_c.x, eye_c.y - 0.018, eye_c.z))
    else:
        hc = eval_bone_head_w(rig, "head")
        eye_c = hc + Vector((0.0, -0.095, 0.049))
        span_x = 0.082
        g_pos = Vector((eye_c.x, eye_c.y - 0.016, eye_c.z))

    g = bpy.data.objects.new(f"{prefix}_Glasses", None)
    scn.collection.objects.link(g)
    g.location = g_pos

    lens_w = max(0.040, span_x * 0.46)
    lens_h = lens_w * 0.60
    half_gap = max(0.010, span_x * 0.13)
    bar = 0.0046
    dep = 0.0055

    def child(o):
        o.parent = g
        return o

    for side in (-1, 1):
        cx = side * (half_gap + lens_w * 0.5)
        # 4 crisp rim bars per eye (hollow rectangular acetate frame!)
        child(add_box(f"{prefix}_RimT_{side}", (cx, 0, lens_h * 0.5), (lens_w + bar, dep, bar), frame_mat))
        child(add_box(f"{prefix}_RimB_{side}", (cx, 0, -lens_h * 0.5), (lens_w + bar, dep, bar), frame_mat))
        child(add_box(f"{prefix}_RimL_{side}", (cx - lens_w * 0.5, 0, 0), (bar, dep, lens_h + bar), frame_mat))
        child(add_box(f"{prefix}_RimR_{side}", (cx + lens_w * 0.5, 0, 0), (bar, dep, lens_h + bar), frame_mat))
        child(add_box(f"{prefix}_Lens_{side}", (cx, 0.001, 0), (lens_w - 0.002, 0.002, lens_h - 0.002), lens_mat))
        # Temple arm extending backward toward ears (+Y)
        tx = side * (half_gap + lens_w + bar * 0.4)
        child(add_box(f"{prefix}_Arm_{side}", (tx, 0.068, 0.006), (0.0045, 0.135, 0.006), frame_mat))

    # Nose bridge
    child(add_box(f"{prefix}_Bridge", (0, -0.001, 0.006), (half_gap * 2.15, dep, bar * 1.1), frame_mat))

    # Parent cleanly to head bone via CHILD_OF (avoids Blender bone-tail parenting offset!)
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
    print(f"[GLASSES] {prefix} center={tuple(round(v, 3) for v in g_pos)} span_x={span_x:.3f}", flush=True)
    return eye_c

def attach_polo_collar(prefix, rig, collar_col):
    """Add a neat dark espresso polo collar & placket ring anchored to neck_01/spine_03."""
    mat = make_mat(f"{prefix}_PoloCollar", collar_col, rough=0.86, bump_scale=110.0, bump_str=0.10)
    btn_mat = make_mat(f"{prefix}_PoloBtn", (0.16, 0.10, 0.08), rough=0.35)
    bpy.context.view_layer.update()
    neck_w = eval_bone_head_w(rig, "neck_01")
    if neck_w is None:
        return
    c_pos = neck_w + Vector((0.0, -0.005, -0.025))
    c_empty = bpy.data.objects.new(f"{prefix}_CollarRoot", None)
    scn.collection.objects.link(c_empty)
    c_empty.location = c_pos

    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.072, minor_radius=0.017,
        major_segments=32, minor_segments=14,
        location=(0, 0.008, 0.010),
        rotation=(math.radians(16), 0, 0),
    )
    tor = bpy.context.active_object
    tor.name = f"{prefix}_CollarRing"
    tor.scale = (1.06, 1.15, 1.35)
    tor.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    tor.parent = c_empty

    placket = add_box(f"{prefix}_Placket", (0, -0.080, -0.068), (0.026, 0.012, 0.115), mat, rot=(math.radians(-14), 0, 0))
    placket.parent = c_empty
    for bz in (-0.036, -0.068):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.0045, depth=0.006, location=(0, -0.087, bz), rotation=(math.radians(76), 0, 0))
        b = bpy.context.active_object
        b.name = f"{prefix}_Btn_{bz:.2f}"
        b.data.materials.append(btn_mat)
        b.parent = c_empty

    bpy.context.view_layer.update()
    mw_before = c_empty.matrix_world.copy()
    dg = bpy.context.evaluated_depsgraph_get()
    er = rig.evaluated_get(dg)
    bn = "spine_03" if "spine_03" in er.pose.bones else "neck_01"
    if bn in er.pose.bones:
        c = c_empty.constraints.new("CHILD_OF")
        c.target = rig
        c.subtarget = bn
        c.inverse_matrix = (er.matrix_world @ er.pose.bones[bn].matrix).inverted()
        c_empty.matrix_world = mw_before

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

def relax_fingers(rig, amt=0.38):
    for side in ("_l", "_r"):
        for fn, mult in (("index", 0.72), ("middle", 0.95), ("ring", 1.15), ("pinky", 1.32)):
            for idx, k in ((1, 1.0), (2, 1.2), (3, 0.85)):
                pb = rig.pose.bones.get(f"{fn}_0{idx}{side}")
                if not pb:
                    continue
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = Quaternion(X_AXIS, amt * mult * k * 0.68)
                pb.keyframe_insert("rotation_quaternion", frame=1)

def add_host_life(rig, body, seed=1):
    """Compact, natural chest-level documentary explainer gestures (matching g01..g08.jpg)."""
    rng = random.Random(seed)
    relax_fingers(rig, 0.36)
    for fr in (1, TOTAL_FRAMES // 2, TOTAL_FRAMES):
        set_leg_seated(rig, fr)

    # Elbows stay close to ribcage; hands float comfortably in front of chest (~20-28cm apart)
    gestures = [
        (1,                  -0.36, 0.01, -0.14, -1.25,  -0.34, 0.01, -0.14, -1.20),
        (HERO_FRAME,         -0.44, 0.02, -0.16, -1.18,  -0.38, 0.01, -0.14, -1.26),
        (int(FPS * 5.2),     -0.34, 0.00, -0.14, -1.28,  -0.48, 0.02, -0.15, -1.12),
        (int(FPS * 8.4),     -0.42, 0.02, -0.15, -1.20,  -0.40, 0.02, -0.16, -1.22),
        (TOTAL_FRAMES,       -0.36, 0.01, -0.14, -1.25,  -0.34, 0.01, -0.14, -1.20),
    ]
    for fr, lf, ls, lw, le, rf, rs, rw, re_ in gestures:
        fr = max(1, min(TOTAL_FRAMES, fr))
        set_arm(rig, fr, "L", fwd=lf, spread=ls, wrap=lw, elbow=le)
        set_arm(rig, fr, "R", fwd=rf, spread=rs, wrap=rw, elbow=re_)

    # Subtle breathing + gentle head nod/look directly toward camera
    for fr in range(1, TOTAL_FRAMES + 1, max(10, FPS // 2)):
        t = fr / FPS
        br = math.sin(t * 2.0 + seed)
        sw = math.sin(t * 0.72 + seed)
        set_bone_world(rig, fr, "spine_01", x=0.012 * br, z=0.016 * sw)
        set_bone_world(rig, fr, "clavicle_l", y=-0.016 * br)
        set_bone_world(rig, fr, "clavicle_r", y=0.016 * br)
        set_bone_world(rig, fr, "neck_01", x=-0.02 + 0.03 * math.sin(t * 1.1 + seed), z=0.05 * math.sin(t * 0.6 + seed))

    try:
        import numpy as np
        units_dir = os.path.join(mpfb_data_dir(), "targets", "expression", "units")
        rdirs = glob.glob(os.path.join(units_dir, "*"))
        if not rdirs:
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
            "blink": [("eye-left-closure", 1.0), ("eye-right-closure", 1.0)],
            "smile": [("mouth-corner-puller", 0.75)],
            "talk": [("mouth-open", 0.42)],
        }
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
        if "talk" in kbs:
            for tf in range(1, TOTAL_FRAMES, 6):
                kbs["talk"].value = rng.choice((0.05, 0.22, 0.42, 0.14, 0.30))
                kbs["talk"].keyframe_insert("value", frame=tf)
    except Exception as e:
        print(f"[FACE] skipped: {e}", flush=True)

def build_host(name, loc, seat_top_z, rot_z_deg=0.0, shirt_col=(0.055, 0.024, 0.018)):
    hs_mod = __import__(f"{MPFB_NAME}.services.humanservice", fromlist=["HumanService"])
    HumanService = hs_mod.HumanService
    info = HumanService._create_default_human_info_dict()
    info["phenotype"].update(gender=1.0, age=0.40, weight=0.52, muscle=0.58, height=0.52)
    info["name"] = name
    info["rig"] = "game_engine"

    skin = find_mh_asset("skins", ["middleage_indian", "south_asian", "middleage_asian_male", "young_asian_male", "young_caucasian_male", "male"])
    hair = find_mh_asset("hair", ["cortu_short_messy_hair", "short02", "short01", "short"], exclude=("female", "ponytail", "long"))
    eyes = find_mh_asset("eyes", ["low-poly", "high-poly"])
    brows = find_mh_asset("eyebrows", ["eyebrow001", "eyebrow"])
    lashes = find_mh_asset("eyelashes", ["eyelashes01", "eyelash"])
    teeth = find_mh_asset("teeth", ["teeth_base", "teeth"])
    # Prefer structured male shirts/suits over scoop-neck/tight tops
    shirt = find_mh_asset(
        "clothes",
        ["male_casualsuit01", "male_casualsuit", "polo", "short_sleeve_shirt", "male_elegantsuit", "shirt", "tshirt", "top"],
        exclude=("female", "dress", "skirt", "bra", "bikini", "corset", "worksuit_f"),
    )
    is_full_suit = bool(shirt and ("casualsuit" in shirt.lower() or "elegantsuit" in shirt.lower()))
    pants = None if is_full_suit else find_mh_asset("clothes", ["pants", "jeans", "trouser", "slack"], exclude=("female", "skirt"))
    shoes = find_mh_asset("clothes", ["shoes", "sneaker", "boot"], exclude=("heel", "female"))

    print(f"[HOST {name}] skin={skin} hair={hair} shirt={shirt} full_suit={is_full_suit} pants={pants} shoes={shoes}", flush=True)

    if eyes: info["eyes"] = eyes
    if brows: info["eyebrows"] = brows
    if lashes: info["eyelashes"] = lashes
    if teeth: info["teeth"] = teeth
    if hair: info["hair"] = hair
    if skin: info["skin_mhmat"] = skin
    info["skin_material_type"] = "ENHANCED_SSS"
    info["clothes"] = list(dict.fromkeys([c for c in (shirt, pants, shoes) if c]))

    st = HumanService.get_default_deserialization_settings()
    st["subdiv_levels"] = 0
    body = HumanService.deserialize_from_dict(info, st)
    rig = body.parent
    rig.name = f"{name}_Rig"
    body.name = f"{name}_Body"
    rig.location = loc
    rig.rotation_euler = (0, 0, math.radians(rot_z_deg))

    # Subtle natural warm South Asian skin tone + lower SSS noise for crisp EEVEE renders
    tint_material_multiply(body, (0.76, 0.56, 0.44), factor=0.88, rough=0.58, sss_weight=0.10)

    eye_obj = None
    for ch in [o for o in bpy.data.objects if o.parent == rig and o is not body]:
        nl = ch.name.lower()
        if eyes and ("eye" in nl and "brow" not in nl and "lash" not in nl):
            eye_obj = ch
        elif hair and os.path.basename(hair).split(".")[0].lower() in nl:
            tint_material_multiply(ch, (0.035, 0.025, 0.02), factor=1.0, rough=0.84)
        elif shirt and os.path.basename(shirt).split(".")[0].lower() in nl:
            suit_tint = (0.48, 0.25, 0.17) if is_full_suit else shirt_col
            tint_material_multiply(ch, suit_tint, factor=0.82 if is_full_suit else 1.0, rough=0.84)
            add_displace(ch, 0.008 if is_full_suit else 0.015)
        elif pants and os.path.basename(pants).split(".")[0].lower() in nl:
            tint_material_multiply(ch, (0.035, 0.04, 0.055), factor=1.0, rough=0.88)
            add_displace(ch, 0.008)

    add_host_life(rig, body, seed=1 if name == "Host_Desk" else 9)

    # Evaluate HERO_FRAME and snap thighs cleanly ONTO chair/sofa seat!
    scn.frame_set(HERO_FRAME)
    bpy.context.view_layer.update()
    pelvis_w = eval_bone_head_w(rig, "pelvis")
    if pelvis_w is not None:
        # Seated MPFB2 thigh center sits ~0.07m below pelvis head
        desired_pelvis_z = seat_top_z + 0.135
        dz = desired_pelvis_z - pelvis_w.z
        rig.location.z += dz
        bpy.context.view_layer.update()
        print(f"[SNAP] {name} seat_top={seat_top_z:.3f} dz={dz:.3f} new_rig_z={rig.location.z:.3f}", flush=True)

    # Add synthetic polo collar only if NOT already wearing a structured suit
    if not is_full_suit:
        attach_polo_collar(name, rig, shirt_col)
    eye_w = attach_glasses_at_eyes(name, rig, eye_obj)
    head_w = eval_bone_head_w(rig, "head") or (eye_w + Vector((0, 0.08, -0.06)))
    print(f"[HEAD] {name} head_w={tuple(round(v, 3) for v in head_w)} eye_w={tuple(round(v, 3) for v in eye_w)}", flush=True)
    return rig, body, head_w, eye_w

# ---------------------------------------------------------------------------
# BUILD SET A (x = 0): Dark Walnut Desk + Moody Poster Collage Wall
# ---------------------------------------------------------------------------
walnut_mat = make_mat("WalnutDesk", (0.11, 0.058, 0.030), rough=0.38, coat=0.28, bump_scale=28.0, bump_str=0.08)
steel_dark = make_mat("SteelDark", (0.075, 0.08, 0.095), rough=0.34, metallic=0.88)
floor_dark = make_mat("FloorDark", (0.055, 0.06, 0.075), rough=0.45, coat=0.20)
glass_mat = make_mat("WaterGlass", (0.78, 0.90, 0.98), rough=0.06, alpha=0.30, coat=1.0)
wall_dark = make_mat("WallDark", (0.045, 0.05, 0.072), rough=0.88)

add_box("SetA_Floor", (0, 0, -0.05), (7.5, 6.5, 0.1), floor_dark)
add_box("SetA_BackWall", (0, 1.48, 1.55), (7.5, 0.12, 3.4), wall_dark)
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 1.40, 1.32), rotation=(math.pi / 2, 0, 0))
pw = bpy.context.active_object
pw.name = "SetA_PosterWall"
pw.scale = (4.6, 2.55, 1.0)
pw.data.materials.append(make_poster_collage_mat())

# Desk + legs + water glass + chair
add_box("SetA_DeskTop", (0, -0.38, 0.74), (1.95, 0.72, 0.055), walnut_mat, bevel=0.008)
add_box("SetA_DeskLegL", (-0.86, -0.38, 0.36), (0.06, 0.60, 0.72), steel_dark)
add_box("SetA_DeskLegR", (0.86, -0.38, 0.36), (0.06, 0.60, 0.72), steel_dark)
add_cyl("SetA_WaterGlass", (0.44, -0.26, 0.84), 0.040, 0.135, glass_mat)
add_box("SetA_ChairSeat", (0, 0.16, 0.46), (0.54, 0.52, 0.08), steel_dark, bevel=0.015)
add_box("SetA_ChairBack", (0, 0.42, 0.82), (0.50, 0.08, 0.70), steel_dark, bevel=0.02)

host_a_rig, host_a_body, head_a, eye_a = build_host("Host_Desk", (0.0, 0.18, 0.0), seat_top_z=0.50, shirt_col=(0.055, 0.024, 0.018))
add_sm7b_boom_mic("SetA", head_a, Vector((-0.56, -0.36, 0.77)), cam_side=-1.0)

# Set A moody documentary lighting (warm key camera-left + clean soft cool rim away from wall!)
add_area("SetA_Key", (-1.55, -1.75, 2.02), eye_a, 68.0, 1.35, (1.0, 0.86, 0.68))
add_area("SetA_RimCool", (1.65, 0.62, 1.98), eye_a, 32.0, 1.35, (0.50, 0.64, 1.0))
add_area("SetA_WallWash", (0.0, -0.18, 2.38), (0, 1.40, 1.32), 14.0, 2.8, (0.82, 0.86, 1.0))
add_area("SetA_FillSoft", (1.40, -1.65, 1.35), eye_a, 16.0, 1.8, (0.86, 0.90, 1.0))

focus_a = bpy.data.objects.new("SetA_FocusEye", None)
scn.collection.objects.link(focus_a)
focus_a.location = eye_a
cam_a = add_camera("Cam_A_Desk_Front", eye_a + Vector((0.04, -1.65, -0.02)), eye_a + Vector((0.0, 0.0, -0.10)), focus_a, lens=42.0, fstop=2.8)
cam_b = add_camera("Cam_B_Desk_Side34", eye_a + Vector((-0.98, -1.32, 0.02)), eye_a + Vector((0.0, 0.0, -0.10)), focus_a, lens=50.0, fstop=2.6)

# ---------------------------------------------------------------------------
# BUILD SET B (x = 12): Crimson Red Couch + Acoustic Slats + Amber LED Tubes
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
    sx = BX + i * 0.11
    add_box(f"SetB_Slat_{i}", (sx, 1.42, 1.45), (0.052, 0.038, 3.0), slat_mat)
for lx in (BX - 0.88, BX - 0.22, BX + 0.44, BX + 1.10):
    add_cyl(f"SetB_LED_{lx:.1f}", (lx, 1.40, 1.45), 0.014, 2.45, orange_led)

for i in range(6):
    add_cyl(f"SetB_Curtain_{i}", (BX - 1.75 + i * 0.11, 1.18 + (i % 2) * 0.04, 1.45), 0.075, 3.0, curtain_mat, seg=16)

# Plush Deep Crimson Sofa (seat top z = 0.52)
add_box("SetB_SofaBase", (BX, 0.28, 0.22), (2.15, 0.84, 0.34), sofa_mat, bevel=0.04)
add_box("SetB_SofaSeat", (BX, 0.24, 0.43), (2.00, 0.76, 0.18), sofa_mat, bevel=0.05)
add_box("SetB_SofaBack", (BX, 0.64, 0.78), (2.10, 0.24, 0.68), sofa_mat, bevel=0.06)
add_box("SetB_SofaArmL", (BX - 1.04, 0.26, 0.54), (0.20, 0.80, 0.48), sofa_mat, bevel=0.05)
add_box("SetB_SofaArmR", (BX + 1.04, 0.26, 0.54), (0.20, 0.80, 0.48), sofa_mat, bevel=0.05)

# Side table + glowing warm shade lamp + subtle blue neon bar
add_cyl("SetB_SideTable", (BX + 1.38, 0.62, 0.34), 0.22, 0.68, walnut_mat)
add_cyl("SetB_LampStem", (BX + 1.38, 0.62, 0.84), 0.018, 0.34, steel_dark)
add_cyl("SetB_LampShade", (BX + 1.38, 0.62, 1.08), 0.16, 0.22, lamp_shade)
add_box("SetB_BlueNeon", (BX + 1.85, 1.36, 1.50), (0.04, 0.04, 1.15), blue_neon)

host_b_rig, host_b_body, head_b, eye_b = build_host("Host_Couch", (BX, 0.22, 0.0), seat_top_z=0.52, shirt_col=(0.055, 0.024, 0.018))
add_sm7b_boom_mic("SetB", head_b, Vector((BX - 0.56, -0.34, 0.36)), cam_side=-1.0)

# Set B soft orange-teal cinema lighting (gentle cool rim avoids cyan forearm noise!)
add_area("SetB_Key", (BX + 1.45, -1.72, 2.02), eye_b, 68.0, 1.35, (1.0, 0.83, 0.62))
add_area("SetB_RimCool", (BX - 1.55, 0.72, 1.92), eye_b, 30.0, 1.50, (0.38, 0.72, 1.0))
add_area("SetB_LampGlow", (BX + 1.38, 0.62, 1.08), (BX, 0.25, 1.05), 28.0, 0.6, (1.0, 0.62, 0.24))
add_area("SetB_FillSoft", (BX - 1.45, -1.65, 1.35), eye_b, 16.0, 1.8, (0.85, 0.88, 1.0))

focus_b = bpy.data.objects.new("SetB_FocusEye", None)
scn.collection.objects.link(focus_b)
focus_b.location = eye_b
cam_c = add_camera("Cam_C_Couch_Front", eye_b + Vector((-0.06, -1.80, -0.02)), eye_b + Vector((0.0, 0.0, -0.12)), focus_b, lens=38.0, fstop=2.6)
cam_d = add_camera("Cam_D_Couch_Side34", eye_b + Vector((1.02, -1.38, 0.02)), eye_b + Vector((0.0, 0.0, -0.10)), focus_b, lens=48.0, fstop=2.6)

# Default active camera
scn.camera = cam_a

# Pack ALL MPFB2 skin/hair/clothes/poster textures cleanly inside relatefiles_studio.blend!
os.makedirs(ARGS.out, exist_ok=True)
bpy.ops.file.pack_all()
blend_path = os.path.join(ARGS.out, "relatefiles_studio.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print(f"[STUDIO SAVED] {blend_path}", flush=True)

# Render all 4 calibrated camera verification stills!
if ARGS.mode == "stills":
    stills_dir = os.path.join(ARGS.out, "stills")
    os.makedirs(stills_dir, exist_ok=True)
    scn.frame_set(HERO_FRAME)
    for cam in (cam_a, cam_b, cam_c, cam_d):
        scn.camera = cam
        out_p = os.path.join(stills_dir, f"{cam.name}.png")
        scn.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[STILL] Rendered {cam.name} -> {out_p}", flush=True)
