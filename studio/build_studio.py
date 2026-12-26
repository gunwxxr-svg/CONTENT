"""Build the reusable RelateFiles Dual-Set 3D Documentary Studio (Blender 5.2+ + MPFB2).

Modeled directly from inspected reference frames g01..g08.jpg (The Willpower Star style):
  - Set A (x =  0): Dark walnut Desk, boom arm + Shure SM7B mic, glass of water,
                    framed evidence Poster Collage back wall, warm key + cool violet/blue rim.
                    Cameras: Cam_A_Desk_Front (50mm), Cam_B_Desk_Side34 (65mm)
  - Set B (x = 12): Plush deep crimson Red Couch, vertical walnut acoustic slats,
                    glowing warm amber vertical LED tubes, pleated burgundy curtain,
                    side table + glowing lamp, cool teal/blue accent light.
                    Cameras: Cam_C_Couch_Front (42mm), Cam_D_Couch_Side34 (58mm)

Both sets share our fixed MPFB2 Narrator Host (dark polo, glasses frame, textured hair,
rest-axis seated pose, natural curled fingers, explaining hand gestures, breathing, blinks).

Usage:
  blender -b --python-exit-code 1 --python studio/build_studio.py -- \
    --out out/studio --mode stills --res-x 960 --res-y 540 --samples 20
"""
import argparse
import glob
import gzip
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
    p.add_argument("--out", default="out/studio")
    p.add_argument("--mode", choices=("stills", "blend_only"), default="stills")
    p.add_argument("--res-x", type=int, default=960)
    p.add_argument("--res-y", type=int, default=540)
    p.add_argument("--samples", type=int, default=20)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--duration", type=float, default=12.0)
    return p.parse_args(argv)

ARGS = parse_args()
FPS = ARGS.fps
TOTAL_FRAMES = max(30, int(round(ARGS.duration * FPS)))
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
# Reset & Configure Blender 5.2 EEVEE + AgX Cinema Look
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
        scn.eevee.taa_render_samples = ARGS.samples
    if hasattr(scn.eevee, "use_shadows"):
        scn.eevee.use_shadows = True

try:
    scn.view_settings.view_transform = "AgX"
    try:
        scn.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scn.view_settings.exposure = 0.25
except Exception:
    scn.view_settings.view_transform = "Standard"
    scn.view_settings.exposure = 0.0

world = bpy.data.worlds.new("StudioWorld")
scn.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.04, 0.05, 0.08, 1.0)
    bg.inputs[1].default_value = 0.22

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
    """Generates a rich colorful framed documentary collage wall texture (Set A signature look!)."""
    import numpy as np
    rng = np.random.default_rng(7)
    w, h = 1024, 512
    img_arr = np.full((h, w, 4), 0.08, dtype=np.float32)
    img_arr[:, :, 3] = 1.0

    palette = [
        (0.75, 0.16, 0.12), (0.14, 0.42, 0.72), (0.86, 0.56, 0.14),
        (0.16, 0.54, 0.44), (0.48, 0.22, 0.62), (0.82, 0.80, 0.72),
        (0.18, 0.22, 0.30), (0.78, 0.32, 0.20), (0.28, 0.56, 0.78),
    ]
    cols, rows = 8, 4
    cw, ch = w // cols, h // rows
    for ry in range(rows):
        for cx in range(cols):
            x0, x1 = cx * cw + 6, (cx + 1) * cw - 6
            y0, y1 = ry * ch + 6, (ry + 1) * ch - 6
            col = palette[(ry * 5 + cx * 3) % len(palette)]
            img_arr[y0:y1, x0:x1, :3] = col
            # Add poster headline band + photo block for realistic magazine/doc collage look!
            img_arr[y0+8:y0+28, x0+10:x1-10, :3] = np.clip(np.array(col) * 1.45, 0, 1)
            img_arr[y0+34:y1-22, x0+14:x1-14, :3] = np.clip(np.array(col) * 0.48 + rng.uniform(0, 0.18), 0, 1)
            img_arr[y1-16:y1-8, x0+10:x1-30, :3] = (0.92, 0.90, 0.84)
            # Subtle white polaroid border on select cards
            if (cx + ry) % 3 == 0:
                img_arr[y0:y0+4, x0:x1, :3] = 0.88
                img_arr[y1-4:y1, x0:x1, :3] = 0.88
                img_arr[y0:y1, x0:x0+4, :3] = 0.88
                img_arr[y0:y1, x1-4:x1, :3] = 0.88

    img = bpy.data.images.new("PosterCollageWall", width=w, height=h)
    img.pixels.foreach_set(img_arr.ravel())
    img.pack()

    m = bpy.data.materials.new("PosterCollageMat")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.65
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

def add_camera(name, loc, target, lens=50.0, fstop=2.8):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cam = bpy.data.objects.new(name, cd)
    scn.collection.objects.link(cam)
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    tgt = bpy.data.objects.new(f"{name}_Tgt", None)
    scn.collection.objects.link(tgt)
    tgt.location = Vector(target)
    cd.dof.use_dof = True
    cd.dof.focus_object = tgt
    cd.dof.aperture_fstop = fstop
    return cam

def add_broadcast_mic(prefix, x_off):
    """Articulated boom arm + Shure SM7B style dynamic mic + foam windscreen."""
    metal_blk = make_mat(f"{prefix}_MicBlk", (0.06, 0.065, 0.075), rough=0.35, metallic=0.82)
    foam = make_mat(f"{prefix}_MicFoam", (0.05, 0.05, 0.055), rough=0.96, bump_scale=120.0, bump_str=0.20)
    led_green = make_mat(f"{prefix}_MicLED", (0.1, 1.0, 0.4), emission=(0.15, 1.0, 0.45), em_strength=3.0)
    # Boom arm coming from lower-left foreground
    add_cyl(f"{prefix}_BoomBase", (x_off - 0.56, -0.35, 0.80), 0.016, 0.16, metal_blk)
    add_cyl(f"{prefix}_BoomArm1", (x_off - 0.34, -0.32, 0.96), 0.011, 0.52, metal_blk, rot=(0, math.radians(58), math.radians(8)))
    add_cyl(f"{prefix}_BoomArm2", (x_off - 0.12, -0.26, 1.11), 0.010, 0.24, metal_blk, rot=(0, math.radians(86), math.radians(15)))
    # SM7B mic body + windscreen aimed at host mouth
    add_cyl(f"{prefix}_MicBody", (x_off - 0.02, -0.22, 1.11), 0.026, 0.15, metal_blk, rot=(math.radians(78), 0, math.radians(-18)))
    add_cyl(f"{prefix}_MicFoam", (x_off + 0.005, -0.145, 1.125), 0.028, 0.065, foam, rot=(math.radians(78), 0, math.radians(-18)))
    add_cyl(f"{prefix}_MicLED", (x_off - 0.04, -0.27, 1.115), 0.005, 0.008, led_green, rot=(math.radians(78), 0, math.radians(-18)))

# ---------------------------------------------------------------------------
# MPFB2 Narrator Host Builder + Natural Acting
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
            mix.inputs["Factor"].default_value = 0.92
            mix.inputs["B"].default_value = (*col, 1.0)
            m.node_tree.links.new(src, mix.inputs["A"])
            m.node_tree.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.80

def build_glasses(prefix, head_bone, rig):
    """Add crisp dark rectangular documentary-host eyeglasses parented to head bone."""
    frame_mat = make_mat(f"{prefix}_GlassFrame", (0.04, 0.04, 0.045), rough=0.22, metallic=0.35)
    g = bpy.data.objects.new(f"{prefix}_Glasses", None)
    scn.collection.objects.link(g)
    g.parent = rig
    g.parent_type = "BONE"
    g.parent_bone = head_bone
    # Offset in head bone local space (tuned gently for MPFB2 male face)
    g.location = (0.0, 0.06, 0.115)
    for sx in (-0.033, 0.033):
        rim = add_box(f"{prefix}_Rim_{sx}", (sx, 0.0, 0.0), (0.046, 0.008, 0.028), frame_mat)
        rim.parent = g
    bridge = add_box(f"{prefix}_Bridge", (0.0, 0.0, 0.004), (0.024, 0.008, 0.006), frame_mat)
    bridge.parent = g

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

def relax_fingers(rig, amt=0.36):
    for side in ("_l", "_r"):
        for fn, mult in (("index", 0.72), ("middle", 0.95), ("ring", 1.15), ("pinky", 1.30)):
            for idx, k in ((1, 1.0), (2, 1.2), (3, 0.85)):
                pb = rig.pose.bones.get(f"{fn}_0{idx}{side}")
                if not pb:
                    continue
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = Quaternion(X_AXIS, amt * mult * k * 0.68)
                pb.keyframe_insert("rotation_quaternion", frame=1)

def add_host_life(rig, body, seed=1):
    """Add realistic seated documentary narrator gestures, breathing, head turns, blinks & mouth talk."""
    rng = random.Random(seed)
    relax_fingers(rig, 0.34)
    for fr in (1, TOTAL_FRAMES // 2, TOTAL_FRAMES):
        set_leg_seated(rig, fr)

    # Alternating expressive explaining hand gestures
    gestures = [
        (1, -0.58, 0.08, -0.10, -0.95, -0.52, 0.06, 0.08, -0.90),
        (int(FPS * 2.5), -0.78, 0.14, -0.05, -0.82, -0.62, 0.10, 0.06, -0.98),
        (int(FPS * 5.2), -0.60, 0.06, -0.08, -0.98, -0.84, 0.14, 0.02, -0.78),
        (int(FPS * 8.4), -0.72, 0.12, -0.10, -0.86, -0.70, 0.10, 0.08, -0.88),
        (TOTAL_FRAMES, -0.58, 0.08, -0.10, -0.95, -0.52, 0.06, 0.08, -0.90),
    ]
    for fr, lf, ls, lw, le, rf, rs, rw, re_ in gestures:
        fr = max(1, min(TOTAL_FRAMES, fr))
        set_arm(rig, fr, "L", fwd=lf, spread=ls, wrap=lw, elbow=le)
        set_arm(rig, fr, "R", fwd=rf, spread=rs, wrap=rw, elbow=re_)

    # Idle breathing + subtle head turns
    for fr in range(1, TOTAL_FRAMES + 1, max(10, FPS // 2)):
        t = fr / FPS
        br = math.sin(t * 2.0 + seed)
        sw = math.sin(t * 0.75 + seed)
        set_bone_world(rig, fr, "spine_01", x=0.015 * br, z=0.022 * sw)
        set_bone_world(rig, fr, "clavicle_l", y=-0.02 * br)
        set_bone_world(rig, fr, "clavicle_r", y=0.02 * br)
        set_bone_world(rig, fr, "neck_01", x=-0.03 + 0.04 * math.sin(t * 1.1 + seed), z=0.09 * math.sin(t * 0.65 + seed))

    # Defensive faceunits01 blinks + mild smile + talking jaw motion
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
            "smile": [("mouth-corner-puller", 0.85)],
            "talk": [("mouth-open", 0.55)],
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
            kbs["smile"].value = 0.35
            kbs["smile"].keyframe_insert("value", frame=1)
        if "blink" in kbs:
            kbs["blink"].value = 0.0
            kbs["blink"].keyframe_insert("value", frame=1)
            for bf in range(int(FPS * 2.2), TOTAL_FRAMES - 6, int(FPS * 3.1)):
                for df, val in ((0, 0.0), (2, 1.0), (5, 0.0)):
                    kbs["blink"].value = val
                    kbs["blink"].keyframe_insert("value", frame=bf + df)
        if "talk" in kbs:
            for tf in range(1, TOTAL_FRAMES, 5):
                kbs["talk"].value = rng.choice((0.08, 0.32, 0.58, 0.20, 0.45))
                kbs["talk"].keyframe_insert("value", frame=tf)
    except Exception as e:
        print(f"[FACE] skipped: {e}", flush=True)

def build_host(name, loc, rot_z_deg=0.0, shirt_col=(0.14, 0.08, 0.06)):
    hs_mod = __import__(f"{MPFB_NAME}.services.humanservice", fromlist=["HumanService"])
    HumanService = hs_mod.HumanService
    info = HumanService._create_default_human_info_dict()
    info["phenotype"].update(gender=1.0, age=0.42, weight=0.52, muscle=0.58, height=0.52)
    info["name"] = name
    info["rig"] = "game_engine"

    skin = find_mh_asset("skins", ["middleage_indian", "south_asian", "young_caucasian_male", "male"])
    hair = find_mh_asset("hair", ["short02", "short01", "short"])
    eyes = find_mh_asset("eyes", ["low-poly", "high-poly"])
    brows = find_mh_asset("eyebrows", ["eyebrow001", "eyebrow"])
    lashes = find_mh_asset("eyelashes", ["eyelashes01", "eyelash"])
    teeth = find_mh_asset("teeth", ["teeth_base", "teeth"])
    shirt = find_mh_asset("clothes", ["shirt", "tshirt", "male_casualsuit", "top"])
    pants = find_mh_asset("clothes", ["pants", "jeans", "trouser"])
    shoes = find_mh_asset("clothes", ["shoes", "sneaker", "boot"])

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

    for ch in [o for o in bpy.data.objects if o.parent == rig and o is not body]:
        nl = ch.name.lower()
        if hair and os.path.basename(hair).split(".")[0].lower() in nl:
            tint_clothes(ch, (0.04, 0.03, 0.025))
        elif shirt and os.path.basename(shirt).split(".")[0].lower() in nl:
            tint_clothes(ch, shirt_col)
        elif pants and os.path.basename(pants).split(".")[0].lower() in nl:
            tint_clothes(ch, (0.06, 0.07, 0.10))

    # Optional eyeglasses frame if head bone exists
    if "head" in rig.pose.bones:
        build_glasses(name, "head", rig)
    return rig, body

# ---------------------------------------------------------------------------
# BUILD SET A (x = 0): Desk + Poster Collage Wall + Broadcast Mic
# ---------------------------------------------------------------------------
walnut_mat = make_mat("WalnutDesk", (0.14, 0.08, 0.045), rough=0.38, coat=0.25, bump_scale=28.0, bump_str=0.08)
steel_dark = make_mat("SteelDark", (0.10, 0.11, 0.13), rough=0.32, metallic=0.88)
floor_dark = make_mat("FloorDark", (0.08, 0.09, 0.11), rough=0.42, coat=0.22)
glass_mat = make_mat("WaterGlass", (0.78, 0.90, 0.98), rough=0.06, alpha=0.32, coat=1.0)
wall_dark = make_mat("WallDark", (0.07, 0.08, 0.11), rough=0.85)

add_box("SetA_Floor", (0, 0, -0.05), (7.0, 6.0, 0.1), floor_dark)
add_box("SetA_BackWall", (0, 1.45, 1.55), (7.0, 0.12, 3.2), wall_dark)
# Crisp UV-mapped Poster Collage Wall directly behind host!
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 1.38, 1.42), rotation=(math.pi / 2, 0, 0))
pw = bpy.context.active_object
pw.name = "SetA_PosterWall"
pw.scale = (4.2, 2.25, 1.0)
pw.data.materials.append(make_poster_collage_mat())

# Desk + legs + water glass
add_box("SetA_DeskTop", (0, -0.36, 0.75), (1.85, 0.74, 0.055), walnut_mat, bevel=0.008)
add_box("SetA_DeskLegL", (-0.82, -0.36, 0.36), (0.06, 0.62, 0.72), steel_dark)
add_box("SetA_DeskLegR", (0.82, -0.36, 0.36), (0.06, 0.62, 0.72), steel_dark)
add_cyl("SetA_WaterGlass", (0.42, -0.26, 0.85), 0.042, 0.14, glass_mat)
add_box("SetA_ChairSeat", (0, 0.14, 0.48), (0.52, 0.50, 0.08), steel_dark)
add_box("SetA_ChairBack", (0, 0.38, 0.86), (0.50, 0.08, 0.74), steel_dark)
add_broadcast_mic("SetA", 0.0)

# Set A lighting (warm key camera-left + cool blue/purple rim behind host!)
add_area("SetA_Key", (-1.45, -1.65, 2.05), (0, 0.15, 1.28), 115.0, 1.15, (1.0, 0.87, 0.70))
add_area("SetA_RimCool", (1.35, 0.95, 1.85), (0, 0.15, 1.28), 95.0, 0.95, (0.48, 0.62, 1.0))
add_area("SetA_WallWash", (0.0, 0.45, 2.25), (0, 1.38, 1.40), 52.0, 2.4, (0.82, 0.86, 1.0))

host_a_rig, host_a_body = build_host("Host_Desk", (0.0, 0.18, 0.02), rot_z_deg=0.0, shirt_col=(0.14, 0.08, 0.06))
add_host_life(host_a_rig, host_a_body, seed=1)

# Set A Cameras (exact Willpower Star framing!)
cam_a = add_camera("Cam_A_Desk_Front", (0.04, -1.52, 1.30), (0.0, 0.18, 1.22), lens=50.0, fstop=2.8)
cam_b = add_camera("Cam_B_Desk_Side34", (-0.82, -1.32, 1.32), (0.0, 0.18, 1.26), lens=65.0, fstop=2.6)

# ---------------------------------------------------------------------------
# BUILD SET B (x = 12): Red Couch + Acoustic Slats + Warm Orange Tubes
# ---------------------------------------------------------------------------
BX = 12.0
sofa_mat = make_mat("CrimsonSofa", (0.46, 0.035, 0.035), rough=0.88, bump_scale=95.0, bump_str=0.14)
slat_mat = make_mat("AcousticWalnut", (0.20, 0.11, 0.06), rough=0.58, bump_scale=35.0, bump_str=0.08)
felt_dark = make_mat("AcousticFelt", (0.03, 0.03, 0.035), rough=0.95)
curtain_mat = make_mat("BurgundyCurtain", (0.30, 0.03, 0.045), rough=0.92, bump_scale=40.0, bump_str=0.12)
orange_led = make_mat("WarmAmberTube", (1.0, 0.42, 0.08), emission=(1.0, 0.36, 0.06), em_strength=10.5)
blue_neon = make_mat("BlueNeonAccent", (0.14, 0.55, 1.0), emission=(0.14, 0.58, 1.0), em_strength=7.0)
lamp_shade = make_mat("LampShade", (1.0, 0.72, 0.34), emission=(1.0, 0.65, 0.25), em_strength=4.5)

add_box("SetB_Floor", (BX, 0, -0.05), (7.5, 6.5, 0.1), floor_dark)
add_box("SetB_BackWall", (BX, 1.50, 1.55), (7.5, 0.12, 3.2), felt_dark)

# Vertical acoustic wooden slats + glowing warm orange LED tubes tucked between slats!
for i in range(-18, 19):
    sx = BX + i * 0.11
    add_box(f"SetB_Slat_{i}", (sx, 1.42, 1.50), (0.052, 0.038, 2.95), slat_mat)
for lx in (BX - 0.88, BX - 0.22, BX + 0.44, BX + 1.10):
    add_cyl(f"SetB_LED_{lx:.1f}", (lx, 1.40, 1.48), 0.014, 2.40, orange_led)

# Pleated burgundy velvet curtain on left edge
for i in range(6):
    add_cyl(f"SetB_Curtain_{i}", (BX - 1.75 + i * 0.11, 1.18 + (i % 2) * 0.04, 1.48), 0.075, 2.96, curtain_mat, seg=16)

# Plush Red Sofa
add_box("SetB_SofaBase", (BX, 0.28, 0.24), (2.10, 0.82, 0.34), sofa_mat, bevel=0.04)
add_box("SetB_SofaSeat", (BX, 0.24, 0.46), (1.96, 0.74, 0.18), sofa_mat, bevel=0.05)
add_box("SetB_SofaBack", (BX, 0.62, 0.82), (2.06, 0.24, 0.72), sofa_mat, bevel=0.06)
add_box("SetB_SofaArmL", (BX - 1.02, 0.26, 0.56), (0.20, 0.80, 0.48), sofa_mat, bevel=0.05)
add_box("SetB_SofaArmR", (BX + 1.02, 0.26, 0.56), (0.20, 0.80, 0.48), sofa_mat, bevel=0.05)

# Side table + glowing warm shade lamp (right background)
add_cyl("SetB_SideTable", (BX + 1.38, 0.62, 0.36), 0.22, 0.72, walnut_mat)
add_cyl("SetB_LampStem", (BX + 1.38, 0.62, 0.88), 0.018, 0.34, steel_dark)
add_cyl("SetB_LampShade", (BX + 1.38, 0.62, 1.12), 0.16, 0.22, lamp_shade)
# Subtle blue neon accent bar on far-right wall
add_box("SetB_BlueNeon", (BX + 1.85, 1.36, 1.55), (0.04, 0.04, 1.10), blue_neon)

add_broadcast_mic("SetB", BX)

# Set B orange-teal cinema lighting!
add_area("SetB_Key", (BX + 1.35, -1.65, 2.05), (BX, 0.20, 1.26), 110.0, 1.1, (1.0, 0.84, 0.64))
add_area("SetB_RimCool", (BX - 1.40, 0.90, 1.90), (BX, 0.20, 1.26), 105.0, 0.9, (0.30, 0.72, 1.0))
add_area("SetB_LampGlow", (BX + 1.38, 0.62, 1.12), (BX, 0.25, 1.10), 42.0, 0.5, (1.0, 0.62, 0.24))

host_b_rig, host_b_body = build_host("Host_Couch", (BX, 0.22, 0.02), rot_z_deg=0.0, shirt_col=(0.14, 0.08, 0.06))
add_host_life(host_b_rig, host_b_body, seed=9)

# Set B Cameras
cam_c = add_camera("Cam_C_Couch_Front", (BX - 0.06, -1.78, 1.28), (BX, 0.22, 1.18), lens=42.0, fstop=2.6)
cam_d = add_camera("Cam_D_Couch_Side34", (BX + 0.88, -1.42, 1.30), (BX, 0.22, 1.22), lens=58.0, fstop=2.6)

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
    scn.frame_set(int(FPS * 2.5))
    for cam in (cam_a, cam_b, cam_c, cam_d):
        scn.camera = cam
        out_p = os.path.join(stills_dir, f"{cam.name}.png")
        scn.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[STILL] Rendered {cam.name} -> {out_p}", flush=True)
