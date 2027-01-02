"""Animate and render TRUE continuous living + Rhubarb lip-synced Studio Host shots for RelateFiles!

Fixes the static/looping pingpong studio bug permanently:
  - Uses approved untouched `studio/relatefiles_studio.blend` v6 (`Set A Desk` + `Set B Crimson Couch`)
  - Drives FULL upper-body + hands + shoulders + head gestures from `GESTURE_LIBRARY` along every beat
  - Adds organic breathing + head nods + natural eye blinks + dynamic brow expressions
  - Applies TRUE per-frame phonetic Rhubarb Lip Sync (`viseme_A..H`) synced 1:1 to THAT beat's spoken audio!
  - Renders lossless PNG frames -> crisp H.264 MP4 per beat (`Cam_A_Desk_Front`, `Cam_B_Desk_Side34`, `Cam_C_Couch_Front`, `Cam_D_Couch_Side34`)
"""
import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
import bpy
from mathutils import Euler, Quaternion, Vector

X_AXIS = Vector((1, 0, 0))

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

RHUBARB_MAP = {
    "X": {},
    "A": {"viseme_A": 0.90},
    "B": {"viseme_B": 0.80},
    "C": {"viseme_C": 0.88},
    "D": {"viseme_D": 0.98},
    "E": {"viseme_E": 0.88},
    "F": {"viseme_F": 0.92},
    "G": {"viseme_G": 0.84},
    "H": {"viseme_H": 0.78},
}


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


def apply_gesture(rig, frame, gname, nod_x=0.0, turn_z=0.0, breath=0.0):
    g = GESTURE_LIBRARY[gname]
    set_leg_seated(rig, frame)
    lf, ls, lw, le, lhand = g["L"]
    rf, rs, rw, re_, rhand = g["R"]
    set_arm(rig, frame, "L", fwd=lf, spread=ls, wrap=lw, elbow=le)
    set_arm(rig, frame, "R", fwd=rf, spread=rs, wrap=rw, elbow=re_)
    set_hand_pose(rig, frame, "L", lhand)
    set_hand_pose(rig, frame, "R", rhand)
    set_bone_world(rig, frame, "spine_01", x=g["spine"][0], z=g["spine"][1])
    set_bone_world(rig, frame, "neck_01", x=g["neck"][0] + nod_x, z=g["neck"][1] + turn_z)
    sh = (0.05 if "Shrug" in gname else 0.0) + breath * 0.014
    set_bone_world(rig, frame, "clavicle_l", y=-sh)
    set_bone_world(rig, frame, "clavicle_r", y=sh)


def clear_rig_and_shape_anim(rig, body):
    if rig.animation_data:
        rig.animation_data.action = None
    if body.data.shape_keys and body.data.shape_keys.animation_data:
        body.data.shape_keys.animation_data.action = None


def animate_and_render_beat(beat_idx: int, beat: dict, cues: list, out_dir: str, fps: int, res_x: int, res_y: int, samples: int, shard_idx: int = 0, num_shards: int = 1):
    props = beat.get("props") or {}
    cam_name = props.get("cam") or "Cam_A_Desk_Front"
    vrel = props.get("videoFile") or f"studio/host_shot_{beat_idx:02d}.mp4"
    stem, ext = os.path.splitext(os.path.basename(vrel))
    out_mp4 = os.path.join(out_dir, f"{stem}_s{shard_idx:02d}{ext}" if num_shards > 1 else f"{stem}{ext}")
    t0 = float(beat["startSec"])
    t1 = float(beat["endSec"])
    dur = max(1.2, t1 - t0 + 0.35)  # slight pad covers transition crossfade cleanly
    n_frames = max(24, int(math.ceil(dur * fps)))

    scn = bpy.context.scene
    cam = bpy.data.objects.get(cam_name)
    if not cam:
        raise SystemExit(f"Camera missing: {cam_name}")
    is_couch = "Couch" in cam_name
    rig = bpy.data.objects.get("Host_Couch_Rig" if is_couch else "Host_Desk_Rig")
    body = bpy.data.objects.get("Host_Couch_Body" if is_couch else "Host_Desk_Body")
    if not rig or not body:
        raise SystemExit(f"Missing rig/body for {cam_name}")

    # Hide inactive Studio Set & second MPFB2 rig completely to avoid wasting 50%+ shadow/mesh CPU cost
    off_prefixes = ("SetA_", "Host_Desk") if is_couch else ("SetB_", "Host_Couch")
    on_prefixes = ("SetB_", "Host_Couch") if is_couch else ("SetA_", "Host_Desk")
    for obj in bpy.data.objects:
        if obj.name.startswith(off_prefixes):
            obj.hide_render = True
            obj.hide_viewport = True
            if obj.type == "LIGHT" and hasattr(obj.data, "use_shadow"):
                obj.data.use_shadow = False
        elif obj.name.startswith(on_prefixes):
            obj.hide_render = False
            obj.hide_viewport = False
            if obj is not body:
                for mod in obj.modifiers:
                    if mod.type == "SUBSURF":
                        mod.render_levels = 0
        if obj.type == "CAMERA" and hasattr(obj.data, "dof"):
            obj.data.dof.use_dof = False

    clear_rig_and_shape_anim(rig, body)
    if not rig.animation_data:
        rig.animation_data_create()
    act = bpy.data.actions.new(f"TalkBeat_{beat_idx:02d}")
    rig.animation_data.action = act

    # Gesture sequence tailored cleanly to documentary storytelling energy!
    seq = props.get("gestures") or [
        "RF_Gesture_ExplainOpen",
        "RF_Gesture_LeanIn",
        "RF_Gesture_EmphasisChop",
        "RF_Gesture_PointRight",
        "RF_Gesture_Count1",
        "RF_Gesture_Count2",
        "RF_Gesture_Shrug",
        "RF_Gesture_ThinkChin",
    ]
    step_f = max(18, int(round(1.9 * fps)))
    g_idx = 0
    for fr in range(1, n_frames + 1, max(12, fps // 2)):
        sec = (fr - 1) / fps
        slot = min(len(seq) - 1, (fr - 1) // step_f) % len(seq)
        gname = seq[(slot + beat_idx) % len(seq)]
        nod_x = 0.032 * math.sin(sec * 3.1 + beat_idx)
        turn_z = 0.038 * math.sin(sec * 1.45 + beat_idx * 0.7)
        breath = math.sin(sec * 2.2)
        apply_gesture(rig, fr, gname, nod_x=nod_x, turn_z=turn_z, breath=breath)
    apply_gesture(rig, n_frames, seq[beat_idx % len(seq)], nod_x=0.0, turn_z=0.0, breath=0.0)

    # Bake TRUE Rhubarb Lip Sync + Natural Blinks + Expressive Brows onto body shape keys!
    kbs = body.data.shape_keys.key_blocks
    all_vis = [f"viseme_{k}" for k in ("A", "B", "C", "D", "E", "F", "G", "H")]
    for kn in list(kbs.keys()):
        if kn != "Basis":
            kbs[kn].value = 0.0
            kbs[kn].keyframe_insert("value", frame=1)

    if "brow_up" in kbs:
        for fr in range(1, n_frames + 1, max(18, int(fps * 1.4))):
            kbs["brow_up"].value = 0.42 if ((fr // max(1, fps)) % 2 == 0) else 0.12
            kbs["brow_up"].keyframe_insert("value", frame=fr)
    if "smile" in kbs:
        kbs["smile"].value = 0.15
        kbs["smile"].keyframe_insert("value", frame=1)
    if "blink" in kbs:
        kbs["blink"].value = 0.0
        kbs["blink"].keyframe_insert("value", frame=1)
        for bf in range(int(fps * 1.4), n_frames - 5, int(fps * 3.0)):
            for df, val in ((0, 0.0), (2, 1.0), (5, 0.0)):
                kbs["blink"].value = val
                kbs["blink"].keyframe_insert("value", frame=bf + df)

    # Map global Rhubarb cues cleanly onto [t0 - 0.1, t1 + 0.35] local frames
    local_cues = 0
    for cue in cues:
        cs, ce = float(cue["start"]), float(cue["end"])
        if ce < t0 or cs > (t0 + dur):
            continue
        ls = max(0.0, cs - t0)
        le = min(dur, ce - t0)
        fs = max(1, min(n_frames, int(round(ls * fps)) + 1))
        fe = max(fs + 1, min(n_frames, int(round(le * fps)) + 1))
        wmap = RHUBARB_MAP.get(cue["value"], {})
        for kn in all_vis:
            kb = kbs.get(kn)
            if not kb:
                continue
            val = wmap.get(kn, 0.0)
            kb.value = val
            kb.keyframe_insert("value", frame=fs)
            if fe - fs >= 3:
                kb.keyframe_insert("value", frame=fe - 1)
        local_cues += 1

    chunk = max(1, (n_frames + num_shards - 1) // num_shards) if num_shards > 1 else n_frames
    f_start = shard_idx * chunk + 1 if num_shards > 1 else 1
    f_end = min(n_frames, f_start + chunk - 1) if num_shards > 1 else n_frames
    if f_start > f_end:
        print(f"[STUDIO SHARD SKIP] beat={beat_idx} shard={shard_idx}/{num_shards} empty range {f_start}..{f_end}", flush=True)
        return

    scn.camera = cam
    scn.frame_start = f_start
    scn.frame_end = f_end
    scn.render.fps = fps
    scn.render.resolution_x = res_x
    scn.render.resolution_y = res_y
    scn.render.resolution_percentage = 100
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scn.render.engine = eng
            break
        except Exception:
            pass
    if hasattr(scn, "eevee"):
        for k, v in (
            ("taa_render_samples", samples),
            ("use_raytracing", False),
            ("shadow_ray_count", 1),
            ("shadow_step_count", 3),
            ("use_jitter_shadows", False),
        ):
            if hasattr(scn.eevee, k):
                setattr(scn.eevee, k, v)

    os.makedirs(out_dir, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f"rf_shot_{beat_idx:02d}_s{shard_idx:02d}_") as td:
        scn.render.image_settings.file_format = "PNG"
        scn.render.image_settings.color_mode = "RGB"
        scn.render.image_settings.compression = 15
        scn.render.filepath = os.path.join(td, "f_")
        print(f"[STUDIO LIVE] beat={beat_idx} shard={shard_idx}/{num_shards} cam={cam_name} f{f_start}..{f_end}/{n_frames} ({dur:.2f}s) cues={local_cues}", flush=True)
        bpy.ops.render.render(animation=True)
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error",
            "-framerate", str(fps), "-start_number", str(f_start), "-i", os.path.join(td, "f_%04d.png"),
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-an", out_mp4,
        ])
    print(f"[STUDIO LIVE DONE] -> {out_mp4} ({os.path.getsize(out_mp4)/1024/1024:.2f} MB)", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--props", required=True)
    p.add_argument("--rhubarb-json", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--beat-idx", type=int, default=-1, help="-1 renders all studio beats sequentially")
    p.add_argument("--shard-idx", type=int, default=0)
    p.add_argument("--num-shards", type=int, default=1)
    p.add_argument("--fps", type=int, default=20)
    p.add_argument("--res-x", type=int, default=960)
    p.add_argument("--res-y", type=int, default=540)
    p.add_argument("--samples", type=int, default=4)
    args = p.parse_args(argv)

    props = json.load(open(args.props, "r", encoding="utf-8"))
    sb = props.get("storyboard", props)
    beats = [b for b in sb["beats"] if b.get("kind") == "studio"]
    cues = json.load(open(args.rhubarb_json, "r", encoding="utf-8")).get("mouthCues", [])

    indices = [args.beat_idx] if args.beat_idx >= 0 else list(range(len(beats)))
    for idx in indices:
        if 0 <= idx < len(beats):
            animate_and_render_beat(
                idx, beats[idx], cues, args.out_dir,
                args.fps, args.res_x, args.res_y, args.samples,
                args.shard_idx, args.num_shards,
            )


if __name__ == "__main__":
    main()
