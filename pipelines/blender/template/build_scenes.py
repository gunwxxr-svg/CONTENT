"""Builds the 10 scenes of the hanged-man short in the open Blender file, one Blender scene per script line.
Run inside Blender: exec(open(".../build_scenes.py").read()). Frame counts come from segments.json (Parakeet timings).
People are MPFB (MakeHuman) characters from assets/characters.blend (built by characters.py), posed on their game_engine bones.
shortcut: props are primitive blockouts, not sculpted assets; swap in real models per scene when the look matters."""
import bpy, bmesh, json, math, random, os, subprocess
from mathutils import Matrix, Quaternion, Vector

ROOT = __import__("os").getcwd()
SEGS = json.load(open(ROOT + "/segments.json"))
FPS, pi = 30, math.pi
random.seed(7)

# ---------- reset (not read_factory_settings: that would unload the MCP add-on) ----------
_old = list(bpy.data.scenes)
for o in _old: o.name = "old_" + o.name   # free the S01..S10 names on a rebuild
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.actions, bpy.data.worlds,
             bpy.data.armatures, bpy.data.collections, bpy.data.node_groups, bpy.data.images):
    for b in list(coll): coll.remove(b)

# ---------- materials ----------
def _bsdf(m):
    m.use_nodes = True
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def M(name, col, rough=0.7):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name); b = _bsdf(m)
        b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    return m

SKIN, BONE = M("skin", (.85, .6, .47)), M("bone", (.9, .88, .78))
WOOD, DWOOD = M("wood", (.42, .27, .15)), M("darkwood", (.2, .12, .07))
ROPE, BOOT, BLACKM = M("rope", (.7, .58, .35)), M("boot", (.08, .06, .05)), M("blackcloth", (.03, .03, .04))
WHITE, PANTS = M("white", (.92, .92, .9)), M("pants", (.12, .13, .18))
COAT, HAT, HAIR = M("coat", (.45, .27, .12)), M("hat", (.75, .62, .4)), M("hair", (.25, .12, .06))
DIRT, GRASS, PRAIRIE = M("dirt", (.5, .4, .28)), M("grass", (.3, .55, .25)), M("prairie", (.6, .58, .3))
STEEL, TEAL, DTEAL = M("steel", (.35, .37, .4), .4), M("teal", (.25, .6, .65)), M("darkteal", (.1, .32, .38))
WATER, ROCK, HORSE, HORSE2 = M("water", (.15, .5, .8), .2), M("rock", (.4, .4, .42)), M("horse", (.35, .2, .1)), M("horse2", (.55, .5, .45))
NAVY, PAPER, INK = M("navy", (.08, .1, .25)), M("paper", (.95, .95, .92)), M("ink", (.02, .02, .05))
FOLK = [M(f"folk{i}", c) for i, c in enumerate([(.6, .3, .3), (.3, .45, .6), (.55, .5, .3), (.4, .55, .4), (.5, .4, .55), (.65, .6, .55)])]

def flat_black():
    m = bpy.data.materials.new("blackout"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e, o = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs["Color"].default_value = (0, 0, 0, 1); nt.links.new(e.outputs[0], o.inputs[0]); return m

def sky():
    w = bpy.data.worlds.new("Sky"); w.use_nodes = True; nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    tc, sep, ramp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = .5, (.5, .84, 1, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = .66, (.08, .55, .95, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs["Color"])
    # full-strength sky for the camera, half strength as a light source so surfaces do not wash out
    lp, mul, add = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    mul.operation, mul.inputs[1].default_value, add.inputs[1].default_value = 'MULTIPLY', .5, .5
    nt.links.new(lp.outputs["Is Camera Ray"], mul.inputs[0]); nt.links.new(mul.outputs[0], add.inputs[0]); nt.links.new(add.outputs[0], bg.inputs["Strength"])
    return w
WORLD = sky()

# ---------- primitives (bmesh, so nothing depends on the active scene) ----------
def _obj(scn, name, bm, mat, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, smooth=False, scale=(1, 1, 1)):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(40))
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); o.location, o.rotation_euler, o.scale, o.parent = loc, rot, scale, parent
    scn.collection.objects.link(o); return o

def box(scn, name, size, loc, mat, off=(0, 0, 0), **k):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts); bmesh.ops.translate(bm, vec=off, verts=bm.verts)
    return _obj(scn, name, bm, mat, loc, **k)

AX = {'Z': Matrix.Identity(4), 'X': Matrix.Rotation(pi / 2, 4, 'Y'), 'Y': Matrix.Rotation(pi / 2, 4, 'X')}
def cyl(scn, name, r, h, loc, mat, r2=None, off=(0, 0, 0), axis='Z', seg=20, caps=True, **k):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=caps, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bmesh.ops.transform(bm, matrix=AX[axis], verts=bm.verts); bmesh.ops.translate(bm, vec=off, verts=bm.verts)
    return _obj(scn, name, bm, mat, loc, smooth=seg > 8, **k)

def sph(scn, name, r, loc, mat, **k):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=r)
    return _obj(scn, name, bm, mat, loc, smooth=True, **k)

def empty(scn, name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); e.location, e.rotation_euler, e.parent, e.empty_display_size = loc, rot, parent, .2
    scn.collection.objects.link(e); return e

# ---------- animation helpers ----------
class interp:
    """Keys inserted inside the block get this interpolation (5.x has no simple per-fcurve access)."""
    def __init__(s, kind): s.kind = kind
    def __enter__(s):
        s.e = bpy.context.preferences.edit; s.old = s.e.keyframe_new_interpolation_type; s.e.keyframe_new_interpolation_type = s.kind
    def __exit__(s, *a): s.e.keyframe_new_interpolation_type = s.old

def kf(o, f, loc=None, rot=None, scale=None):
    if loc is not None: o.location = loc; o.keyframe_insert("location", frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert("rotation_euler", frame=f)
    if scale is not None: o.scale = scale; o.keyframe_insert("scale", frame=f)

def swing(parts, f0, f1, step, amp):
    """parts: [(object, sign)] rocked about local X, the walk/trot cycle."""
    f, s = f0, 1
    while f <= f1 + step:
        for o, sg in parts:
            o.rotation_euler.x = amp * s * sg; o.keyframe_insert("rotation_euler", index=0, frame=f)
        s, f = -s, f + step

def walk(P, f0, f1, step=8, amp=.55):
    """Walk cycle on the bones (amp > .8 reads as a run): legs swing +-, passing leg lifts its knee, the hips dip at full
    stride so the planted foot stays on the ground."""
    run = amp > .8; la = amp * (.75 if run else .6); lift = 1.5 if run else .8; el = -1.4 if run else -.25
    f, s = f0, 1
    while f <= f1 + step:
        b, fw = ("L", "R") if s > 0 else ("R", "L")      # b: leg behind at frame f, it passes forward next
        pose(P, f, bob=P["leg"] * (1 - math.cos(la)), **{"leg" + b: la, "knee" + b: .35, "leg" + fw: -la, "knee" + fw: .05,
                                                         "arm" + b: -la * .8, "arm" + fw: la * .8, "elbowL": el, "elbowR": el})
        pose(P, f + step // 2, bob=0, **{"leg" + b: -.15, "knee" + b: lift, "leg" + fw: .1, "knee" + fw: .05, "arm" + b: 0, "arm" + fw: 0})
        s, f = -s, f + step

def fr(n, t):
    """Frame inside scene n for absolute narration time t."""
    return round((t - SEGS[n - 1]["start"]) * FPS) + 1

import sys; sys.path.insert(0, ROOT); import fx; glow = fx.glow   # edge-only outline highlight

import sys; sys.path.insert(0, ROOT); import fx; glow = fx.glow
EASE = {"io": lambda u: u * u * (3 - 2 * u),    # fast re-frame: accelerate, then brake
        "out": lambda u: 1 - (1 - u) ** 3,       # arrives fast and settles (pushes, take openings)
        "in": lambda u: u ** 3,                  # speeds up into a zoom/whip exit
        "lin": lambda u: u}

def camera(scn, keys, lens=22, tparent=None, name="Cam", parent=None):
    """keys: [(frame, camera position, target position[, ease[, lens]])] (camera_study.md rules).
    ease shapes the segment that ends on that key (EASE, default "io"); lens animates the focal length.
    Baked to one key per frame so each segment keeps its own ease (two-key Bezier would bleed moves into holds).
    Camera position is in parent space, target position in tparent space, when given."""
    cd = bpy.data.cameras.new(name); cd.lens = lens
    cam = bpy.data.objects.new(name, cd); cam.parent = parent; scn.collection.objects.link(cam)
    tgt = empty(scn, name + "_target", parent=tparent)
    c = cam.constraints.new('TRACK_TO'); c.target, c.track_axis, c.up_axis = tgt, 'TRACK_NEGATIVE_Z', 'UP_Y'
    cd.dof.use_dof, cd.dof.focus_object, cd.dof.aperture_fstop = True, tgt, 2.0
    keys = [(f, Vector(p), Vector(t), *(o + [None])[:1], (o[1:] or [lens])[0]) for f, p, t, *o in keys]
    with interp('LINEAR'):
        for (f0, p0, t0, _, l0), (f1, p1, t1, e, l1) in zip(keys, keys[1:]):
            for f in range(f0, f1):
                u = EASE[e or "io"]((f - f0) / (f1 - f0))
                kf(cam, f, loc=p0.lerp(p1, u)); kf(tgt, f, loc=t0.lerp(t1, u))
                cd.lens = l0 + (l1 - l0) * u; cd.keyframe_insert("lens", frame=f)
        f, p, t, _, l = keys[-1]; kf(cam, f, loc=p); kf(tgt, f, loc=t); cd.lens = l; cd.keyframe_insert("lens", frame=f)
    scn.camera = cam; return cam, tgt

def cuts(scn, *shots):
    """Hard cuts inside a scene: shots = (frame, camera) pairs, switched by timeline markers."""
    for f, cm in shots: scn.timeline_markers.new(cm.name, frame=f).camera = cm
    scn.camera = shots[0][1]

def new_scene(n, ground=DIRT):
    seg = SEGS[n - 1]; scn = bpy.data.scenes.new(f"S{n:02d}"); r = scn.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = 'BLENDER_EEVEE', 1080, 1920, 100, FPS
    scn.frame_start, scn.frame_end, scn.world = 1, seg["frames"], WORLD
    scn.view_settings.view_transform = 'Standard'
    r.filepath = f"{ROOT}/renders/scene_{n:02d}.mp4"
    r.image_settings.media_type = 'VIDEO'; r.image_settings.file_format = 'FFMPEG'
    r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor, r.ffmpeg.audio_codec = 'MPEG4', 'H264', 'HIGH', 'NONE'
    scn.eevee.taa_render_samples = 16; r.use_motion_blur = True
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", 'SUN')); sun.data.energy = 2.8; sun.rotation_euler = (.9, 0, .6)
    scn.collection.objects.link(sun)
    if ground: box(scn, "ground", (300, 300, .1), (0, 0, -.05), ground)
    return scn

# ---------- characters and props (everything faces -Y) ----------
LIB = ROOT + "/assets/characters.blend"
if not os.path.exists(LIB):   # MPFB build runs in its own background Blender so this session's scenes stay clean
    subprocess.run([bpy.app.binary_path, "-b", "--python", ROOT + "/characters.py"], check=True)
with bpy.data.libraries.load(LIB) as (_src, _dst): _dst.collections = [c for c in _src.collections if c.startswith("CH_")]
CAST = {c.name[3:]: c for c in _dst.collections}   # appended as templates, never linked to a scene
X_AXIS = Vector((1, 0, 0))

def person(scn, name, loc, kind, rz=0, parent=None, corpse=False):
    """Copy of a cached MPFB character (shared mesh/armature data). Returns {root, rig, meshes, clothes, body, ...};
    pose it with pose(). corpse: no hair/hat/eyes and bone-white skin."""
    root = empty(scn, name, loc, parent, (0, 0, rz))
    tarm = next(o for o in CAST[kind].objects if o.type == 'ARMATURE')
    rig = tarm.copy(); rig.name = name + "_rig"; rig.parent = root; scn.collection.objects.link(rig)
    P = {"root": root, "rig": rig, "meshes": [], "clothes": [], "state": {}, "z0": rig.location.z,
         "leg": rig.data.bones["thigh_l"].head_local.z * rig.scale.z}
    for t in CAST[kind].objects:
        if t.type != 'MESH' or (corpse and t["part"] in ("hair", "hat", "face")): continue
        o = t.copy(); o.name = f"{name}_{t.name.split('.', 1)[1]}"; o.parent = rig; scn.collection.objects.link(o)
        for md in o.modifiers:
            if md.type == 'ARMATURE': md.object = rig
        P["meshes"].append(o)
        if t["part"] == "clothes": P["clothes"].append(o)
        if t["part"] == "body": P["body"] = o
    if corpse: P["body"].material_slots[0].link, P["body"].material_slots[0].material = 'OBJECT', BONE
    for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'
    pose(P)   # arms down out of the MakeHuman A-pose
    return P

def pose(P, f=None, **kw):
    """Set and (with f) keyframe the body pose. Angles in radians about the body's X axis, + swings the limb backward
    (same convention as the old blockout's rotation_euler.x): legL/legR thigh, kneeL/kneeR (+ bends shin back),
    armL/armR upper arm (0 hangs down), elbowL/elbowR (- bends forearm forward), spreadL/R and wrapL/R push the upper /
    lower arm sideways (- toward the body's centre line), head turns about Z, bob lowers the hips (metres).
    L is the -X side, R the +X side, as in the old blockout. State persists, so later calls only name what changes."""
    st = P["state"]; st.update(kw); rig = P["rig"]; B, PB = rig.data.bones, rig.pose.bones

    def setD(bone, D, Dp=Quaternion()):   # D: armature-space delta from rest; Dp: the parent's delta
        R = B[bone].matrix_local.to_quaternion(); pb = PB[bone]
        pb.rotation_quaternion = R.inverted() @ Dp.inverted() @ D @ R
        if f is not None: pb.keyframe_insert("rotation_quaternion", frame=f)

    def rest_dir(bone): return (B[bone].tail_local - B[bone].head_local).normalized()
    for S, s, sx in (("L", "_r", -1), ("R", "_l", 1)):
        a = st.get("leg" + S, 0); Dt = Quaternion(X_AXIS, a); Dc = Quaternion(X_AXIS, a + st.get("knee" + S, 0))
        setD("thigh" + s, Dt); setD("calf" + s, Dc, Dt); setD("foot" + s, Quaternion(), Dc)   # foot stays level
        a, sp = st.get("arm" + S, 0), .12 + st.get("spread" + S, 0)
        Du = Quaternion(X_AXIS, a) @ rest_dir("upperarm" + s).rotation_difference(Vector((sx * sp, 0, -1)).normalized())
        hl = Vector((sx * (sp + st.get("wrap" + S, 0)), 0, -1)).normalized()
        Dl = Quaternion(X_AXIS, a + st.get("elbow" + S, 0)) @ rest_dir("lowerarm" + s).rotation_difference(hl)
        setD("upperarm" + s, Du); setD("lowerarm" + s, Dl, Du)
    setD("head", Quaternion((0, 0, 1), st.get("head", 0)))
    rig.location.z = P["z0"] - st.get("bob", 0)
    if f is not None: rig.keyframe_insert("location", index=2, frame=f)

def marion(scn, name="Marion", **k): return person(scn, name, kind="Marion", **k)      # the hanged man: white shirt, dark trousers
def cameron(scn, name="Cameron", **k): return person(scn, name, kind="Cameron", **k)   # the friend: brown coat, tan hat
def folk(scn, i, loc, rz=0, **k): return person(scn, f"Folk{i}", loc, kind=f"Folk{i % 9}", rz=rz, **k)
SEATED = dict(legL=-1.45, legR=-1.45, kneeL=1.45, kneeR=1.45, armL=-.6, armR=-.6, elbowL=-.8, elbowR=-.8)
HANDS_BEHIND = dict(armL=.35, armR=.35, spreadL=-.02, spreadR=-.02, wrapL=-1.1, wrapR=-1.1)

import sys; sys.path.insert(0, ROOT); from horses import horse, trot   # rigged CC0 horse, see assets/horse/SOURCE.txt

import sets; sets.init(globals()); from sets import wagon, gallows, town, church, courtroom, gavel, river, dress

def drive(root, wheels, horses, f1, a, b):
    """Move the wagon rig from a to b over frames 1..f1 with rolling wheels and trotting horses."""
    dist = math.dist(a, b)
    # one key per frame: interp('LINEAR') is ignored by keyframe_insert in 5.2, and the gait assumes constant speed
    for f in range(1, f1 + 1):
        u = (f - 1) / (f1 - 1)
        kf(root, f, loc=tuple(p + (q - p) * u for p, q in zip(a, b)))
        for w in wheels:
            w.rotation_euler.x = u * dist / .5; w.keyframe_insert("rotation_euler", index=0, frame=f)
    for i, h in enumerate(horses): trot(h, 1, f1, dist / f1, phase=i * 7)

# ================= scenes =================
# 1  He stood on the gallows for murdering his best friend, but he swore he never touched him.
s = new_scene(1); gallows(s); F = s.frame_end
m = marion(s, loc=(0, 0, 2.0)); pose(m, **HANDS_BEHIND)          # hands tied behind
spots = [(-3, -4.5), (-1.8, -5.5), (-1, -4), (2.3, -4.2), (3.2, -5.6), (-3.6, -6.5), (2.6, -7), (-.9, -7.4), (4.2, -3.8)]
for i, (x, y) in enumerate(spots): folk(s, i, (x, y, 0), rz=pi)
for f, rz in ((fr(1, 3.12), 0), (fr(1, 3.6), .4), (fr(1, 4.0), -.4), (fr(1, 4.48), .3), (F, 0)): pose(m, f, head=rz)
# low establishing on the gallows with the crowd at the frame edge ("He stood on the gallows") -> fast lift to Marion at eye
# level with the noose ("murdering his best friend") -> whip to a tight face close-up that LOCKS from "swore" to the end
camera(s, [(1, (1.0, -3.0, 2.5), (0, 0, 3.5), None, 30), (fr(1, 1.0), (.8, -2.7, 2.6), (0, 0, 3.5), "lin", 30),
           (fr(1, 1.3), (.6, -2.3, 3.9), (0, 0, 3.3), None, 35), (fr(1, 2.65), (.5, -2.1, 3.9), (0, 0, 3.3), "lin", 35),
           (fr(1, 2.95), (.08, -1.05, 4.0), (0, 0, 3.54), None, 50), (F, (.08, -1.05, 4.0), (0, 0, 3.54), "lin", 50)])
# 2  You see, fifteen years earlier, the two men rode off together to find work on the railroad.
s = new_scene(2, PRAIRIE); F = s.frame_end
root, wheels, horses = wagon(s, (7, 0, 0), -pi / 2, [(marion, -.32), (cameron, .32)])
drive(root, wheels, horses, F, (7, 0, 0), (-5, 0, 0))
for y in (10, 11.4): box(s, "rail", (120, .1, .14), (0, y, .14), STEEL)
tie = box(s, "tie", (.25, 2.2, .1), (-60, 10.7, .05), DWOOD); arr = tie.modifiers.new("a", 'ARRAY'); arr.count, arr.relative_offset_displace = 120, (4, 0, 0)
for x, r in ((-30, 14), (5, 20), (40, 16)): sph(s, "hill", r, (x, 60, -4), GRASS, scale=(1.6, 1, .5))
# riding with the wagon (camera parented, wagon space: -Y ahead, +X is the camera side): horse heads close ("You see") ->
# low past a wheel on the riders ("fifteen years earlier") -> two-shot ("the two men") -> near rider's face ("rode off together")
# -> whip, cut to the track ("railroad"): high over the rails, diving along them
camA, _ = camera(s, [(1, (2.2, -5.6, 1.0), (0, -3.6, 1.5), None, 30), (fr(2, 5.45), (2.0, -5.0, 1.0), (0, -3.5, 1.5), "lin", 30),
                     (fr(2, 5.8), (2.7, -1.4, .7), (0, -.5, 1.7), None, 40), (fr(2, 6.75), (2.5, -1.3, .75), (0, -.5, 1.7), "lin", 40),
                     (fr(2, 7.05), (1.5, -2.2, 2.1), (0, -.5, 1.95), None, 35), (fr(2, 7.4), (1.4, -2.1, 2.1), (0, -.5, 1.95), "lin", 35),
                     (fr(2, 7.7), (.95, -1.35, 2.15), (.3, -.5, 2.1), None, 40), (fr(2, 8.35), (.9, -1.3, 2.15), (.3, -.5, 2.1), "lin", 40),
                     (fr(2, 8.5), (1.2, -1.9, 2.05), (-3, -3.5, 1.9), "in", 35)],
                 tparent=root, parent=root, name="CamWagon")
camB, _ = camera(s, [(fr(2, 8.5) + 1, (-30, 10.7, 1.3), (-26.5, 10.7, 0), None, 24), (fr(2, 9.0), (-28.6, 10.7, .9), (-25, 10.7, 0), "out", 24),
                     (F, (-27.4, 10.7, .8), (-24.5, 10.7, 0), "lin", 24)], name="CamRails")
cuts(s, (1, camA), (fr(2, 8.5) + 1, camB))

# 3  But only one came back, driving his friend's horses.
s = new_scene(3, PRAIRIE); F = s.frame_end
root, wheels, horses = wagon(s, (0, 16, 0), 0, [(marion, -.32)])
drive(root, wheels, horses, F, (0, 16, 0), (0, 4, 0))
glow(s, [o for h in horses for o in h["body"]], fr(3, 11.44), F)
for x, r in ((-30, 14), (10, 20), (45, 16)): sph(s, "hill", r, (x, 70, -4), GRASS, scale=(1.6, 1, .5))
# wagon space (-Y ahead): side medium on the lone driver and the empty seat ("only one") -> down over the horses' backs onto his
# face ("came back") -> orbit to a low front on the horses as "driving his friend's horses" starts, pushing in
camera(s, [(1, (1.9, -1.8, 2.7), (-.15, -.5, 1.9), None, 34), (fr(3, 10.7), (1.7, -1.6, 2.7), (-.15, -.5, 1.9), "lin", 34),
           (fr(3, 10.95), (-.3, -2.3, 3.0), (-.32, -.5, 2.1), None, 32), (fr(3, 11.3), (-.3, -2.2, 3.0), (-.32, -.5, 2.1), "lin", 32),
           (fr(3, 11.6), (1.0, -6.1, .8), (0, -3.8, 1.25), None, 28), (F, (.7, -5.5, .8), (0, -3.7, 1.3), "out", 26)], tparent=root, parent=root)


# 4  Then a body turned up, wearing his friend's clothes.
s = new_scene(4, M("gravel", (.45, .43, .38))); F = s.frame_end
river(s)
b = person(s, "Body", (0, 0, .14), "Cameron", corpse=True); b["root"].rotation_euler = (-pi / 2, 0, .15)
cyl(s, "hat_brim", .3, .03, (.75, 1.7, .03), HAT); cyl(s, "hat_crown", .17, .17, (.75, 1.7, .12), HAT)
glow(s, b["clothes"], fr(4, 14.56), F)
# ground level from the feet end along the body ("a body turned up") -> low side pass -> tight on the clothes as they glow, pushing in
camera(s, [(1, (.8, -.2, .8), (-.05, .65, .4), None, 28), (fr(4, 13.6), (.7, -.1, .72), (-.05, .7, .4), "lin", 28),
           (fr(4, 13.9), (1.0, .9, .7), (-.1, .95, .38), None, 32), (fr(4, 14.4), (.95, .9, .7), (-.1, .95, .38), "lin", 32),
           (fr(4, 14.56), (.6, .75, .62), (-.1, 1.1, .3), None, 32), (fr(4, 15.3), (.55, .8, .58), (-.1, 1.1, .3), "lin", 32),
           (fr(4, 15.6), (.2, 1.15, .45), (-.25, 1.72, .15), None, 36), (F, (.17, 1.12, .42), (-.25, 1.72, .15), "out", 36)])


# 5  So he was arrested, and sentenced to hang.
s = new_scene(5, WOOD); F = s.frame_end
courtroom(s)
j = person(s, "Judge", (0, 4.0, .55), "Judge"); pose(j, armR=-1.2)
g = gavel(s)
h1, h2 = fr(5, 17.36), fr(5, 17.92)
for f, a in ((1, -.3), (h1 - 8, -1.1), (h1, 0), (h1 + 4, -.3), (h2 - 7, -1.1), (h2, 0), (h2 + 4, -.2), (F, 0)): kf(g, f, rot=(a, 0, 0))
marion(s, loc=(0, .3, 0), rz=pi)
person(s, "Sheriff", (-1.0, .1, 0), "Sheriff", rz=pi)
# eye level on Marion and the sheriff ("arrested") -> push to Marion's face -> whip onto the judge and gavel, landing before the first hit
camera(s, [(1, (1.4, 1.5, 1.55), (-.45, .2, 1.5), None, 24), (fr(5, 16.6), (1.25, 1.4, 1.6), (-.4, .2, 1.5), "out", 24),
           (fr(5, 16.9), (.6, 1.35, 1.7), (0, .3, 1.65), None, 40), (h1 - 10, (.58, 1.3, 1.7), (0, .3, 1.65), "lin", 40),
           (h1 - 3, (.9, 2.2, 1.95), (.4, 3.6, 1.7), None, 32), (F, (.7, 2.0, 1.95), (.4, 3.6, 1.7), "out", 32)])


# 6  He begged them to keep looking. But the trapdoor opened.
s = new_scene(6); G = gallows(s); F = s.frame_end
m = marion(s, loc=(0, 0, 2.0)); pose(m, **HANDS_BEHIND)
for f, rz in ((1, .45), (12, -.45), (24, .4), (36, -.3), (50, 0)): pose(m, f, head=rz)
drop = fr(6, 21.12)
kf(G["trap"], drop, rot=(0, 0, 0)); kf(G["trap"], drop + 7, rot=(1.45, 0, 0))
kf(m["root"], drop, loc=(0, 0, 2.0)); kf(m["root"], drop + 12, loc=(0, 0, .4))
# medium close on his face, pushing in while he begs -> LOCKED tight on the face -> on "But" a fast crane down to the boots, LOCKED
# on them through the drop; blackout follows the camera
cam, _ = camera(s, [(1, (1.0, -1.9, 4.3), (0, 0, 3.6), None, 40), (fr(6, 19.7), (.1, -1.05, 4.0), (0, 0, 3.54), "lin", 50),
                    (fr(6, 20.05), (.1, -1.05, 4.0), (0, 0, 3.54), "lin", 50), (fr(6, 20.4), (.35, -1.0, 2.2), (0, 0, 2.2), None, 36),
                    (F, (.35, -1.0, 2.2), (0, 0, 2.2), "lin", 36)])

blk = box(s, "blackout", (4, 4, .01), (0, 0, -.3), flat_black(), parent=cam)   # cut to black: the fall is never shown
for f, hide in ((1, True), (drop + 5, False)):
    blk.hide_render = blk.hide_viewport = hide; blk.keyframe_insert("hide_render", frame=f); blk.keyframe_insert("hide_viewport", frame=f)

# 7  Now, four years later, according to the story, a stranger walked into town asking for him.
s = new_scene(7); town(s); F = s.frame_end
c = cameron(s, loc=(0, 13, 0))
with interp('LINEAR'): kf(c["root"], 1, loc=(0, 13, 0)); kf(c["root"], F, loc=(0, 3.5, 0))
walk(c, 1, F)
for i, (x, y) in enumerate(((-2.8, 2.5), (2.9, 4.5), (-3.1, 7), (3, 9.5), (-2.7, 11.5))): folk(s, i, (x, y, 0), rz=-pi / 2 if x < 0 else pi / 2)
# the stranger from the front, high 3/4 ("four years later") -> whip to a side track at walking speed ("according to the story")
# -> low front on the boots and chest ("a stranger walked into town") -> face close-up on "asking for him". Camera rides with him.
camera(s, [(1, (1.2, -2.8, 2.6), (0, 0, 1.0), None, 35), (12, (1.0, -2.5, 2.2), (0, 0, 1.1), "out", 35),
           (fr(7, 22.7), (2.3, -.3, 1.4), (0, 0, 1.2), None, 35), (fr(7, 24.0), (2.2, -.2, 1.4), (0, 0, 1.2), "lin", 35),
           (fr(7, 24.35), (.6, -1.9, .6), (0, 0, 1.3), None, 28), (fr(7, 25.4), (.55, -1.8, .65), (0, 0, 1.3), "lin", 28),
           (fr(7, 25.6), (.25, -.85, 1.72), (0, 0, 1.58), None, 40), (F, (.2, -.75, 1.7), (0, 0, 1.58), "lin", 40)],

       tparent=c["root"], parent=c["root"])

# 8  It was his best friend.
s = new_scene(8); town(s); F = s.frame_end
cameron(s, loc=(0, 3.5, 0))
for i, (x, y) in enumerate(((-1.3, 6.2), (1.0, 6.8), (1.9, 5.6))):
    p = folk(s, i, (x, y, 0))
    pose(p, armL=-2.6, armR=-2.6, elbowL=-.3, elbowR=-.3)      # hands up in shock
# the shocked townspeople first, camera past Cameron's shoulder (they stare at him) -> whip to his face, LOCKED to the end
camera(s, [(1, (2.4, 3.4, 1.5), (.9, 6.3, 1.6), None, 35), (13, (2.3, 3.5, 1.5), (.9, 6.3, 1.6), "lin", 35),
           (19, (.1, 2.45, 1.75), (0, 3.5, 1.62), None, 40), (F, (.1, 2.45, 1.75), (0, 3.5, 1.62), "lin", 40)])


# 9  He had run off to escape a wedding, and never knew anyone had died for him.
s = new_scene(9, GRASS); F = s.frame_end
church(s)
bride = person(s, "Bride", (0, 5.9, 0), "Bride"); pose(bride, armR=-2.4, elbowR=-.4)
c = cameron(s, loc=(2, 5.3, 0))
with interp('LINEAR'): kf(c["root"], 1, loc=(2, 5.3, 0)); kf(c["root"], F, loc=(.6, -4.2, 0))
walk(c, 1, F, step=5, amp=.95)
# running with him (parented, low front) -> whip right, cut to the bride at the church door on "wedding"
# -> whip back onto him: face close-up, oblivious, for "never knew anyone had died for him"
w1, w2 = fr(9, 29.2), fr(9, 30.24)
camA, _ = camera(s, [(1, (-.7, -2.7, 1.0), (0, 0, 1.0), None, 32), (10, (-.6, -2.3, .8), (0, 0, 1.05), "out", 32), (w1 - 4, (-.6, -2.2, .8), (0, 0, 1.05), "lin", 32),
                     (w1, (-.6, -2.15, .8), (2.5, -1, 1.2), "in", 32), (w2, (.9, -3.0, 1.0), (0, 0, 1.4), None, 32),
                     (w2 + 10, (.4, -1.3, 1.6), (0, 0, 1.5), "out", 40), (F, (.35, -1.2, 1.6), (0, 0, 1.5), "lin", 40)],
                 tparent=c["root"], parent=c["root"], name="CamRun")
camB, _ = camera(s, [(w1 + 1, (-.4, 4.4, 1.1), (-1.5, 5.9, 1.65), None, 30), (w1 + 6, (-.4, 4.3, 1.1), (0, 5.9, 1.6), "out", 30),
                     (w2, (-.35, 4.1, 1.1), (0, 5.9, 1.6), "lin", 30)], name="CamBride")

cuts(s, (1, camA), (w1 + 1, camB), (w2 + 1, camA))

# 10 And the state did pardon the hanged man. / Exactly one hundred years too late.
s = new_scene(10); G = gallows(s, noose_axis='Y'); F = s.frame_end; X = 100; cut = fr(10, 34.88)
for i, f in enumerate(range(1, F + 20, 20)): kf(G["rope"], f, rot=(0, .12 if i % 2 else -.12, 0))
import office; camA = office.build_office(s, X, cut, globals())   # seated official, posed hand, drawn signature
# high-ish close on the empty swinging noose ("exactly one hundred years") -> pushes in and LOCKS for the still final frame
camB, _ = camera(s, [(cut, (1.0, -2.4, 3.5), (0, 0, 3.3), None, 35), (cut + 6, (.7, -1.8, 3.3), (-.05, 0, 3.2), "out", 40),
                     (fr(10, 35.9), (.6, -1.6, 3.2), (-.05, 0, 3.15), "lin", 40), (fr(10, 36.4), (.35, -1.3, 3.1), (-.1, 0, 3.1), None, 50),
                     (F, (.35, -1.3, 3.1), (-.1, 0, 3.1), "lin", 50)], name="CamGallows")

for name, f, cm in (("office", 1, camA), ("gallows", cut, camB)): s.timeline_markers.new(name, frame=f).camera = cm
s.camera = camA

import acting; acting.init(globals()); acting.act()
for _n in range(1, 11): dress(bpy.data.scenes[f'S{_n:02d}'])
import sys; sys.path.insert(0, ROOT); import textures; textures.upgrade()
for o in _old: bpy.data.scenes.remove(o)
bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/hanged_man.blend")
result = {"scenes": {sc.name: sc.frame_end for sc in bpy.data.scenes}, "objects": len(bpy.data.objects)}
