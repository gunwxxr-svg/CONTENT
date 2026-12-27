"""Retarget any CMU BVH or Mixamo FBX mocap clip onto the RelateFiles MPFB2 `game_engine` host rig.

Features:
  - Supports BOTH `.bvh` (CMU mocap) and `.fbx` (Mixamo animations — strip `mixamorig:` prefix automatically).
  - Supports `--upper-body-only` so seated studio host legs stay locked on the chair/sofa while
    spine, chest, shoulders, arms, forearms, hands, neck & head perform the real mocap!
  - Uses local COPY_ROTATION constraints in world/pose space + visual bake -> clean reusable Action.
  - Works in batch mode for entire folders of BVH/FBX clips!

Usage (single clip or folder):
  blender -b studio/relatefiles_studio.blend --python scripts/retarget_mocap.py -- \
    --target-rig Host_Desk_Rig \
    --input animations/open_mocap/cmu_bvh/conversation/18_08.bvh \
    --upper-body-only \
    --out out/host_with_mocap.blend
"""
import argparse
import glob
import os
import sys
import bpy

# Target MPFB2 `game_engine` bone -> accepted source aliases (CMU BVH + Mixamo FBX)
BONE_ALIASES = {
    "pelvis":     ["Hips", "pelvis"],
    "spine_01":   ["LowerBack", "Spine", "spine_01"],
    "spine_02":   ["Spine", "Spine1", "spine_02"],
    "spine_03":   ["Spine1", "Spine2", "spine_03"],
    "neck_01":    ["Neck", "Neck1", "neck_01"],
    "head":       ["Head", "head"],
    "clavicle_l": ["LeftShoulder", "clavicle_l"],
    "upperarm_l": ["LeftArm", "upperarm_l"],
    "lowerarm_l": ["LeftForeArm", "lowerarm_l"],
    "hand_l":     ["LeftHand", "hand_l"],
    "clavicle_r": ["RightShoulder", "clavicle_r"],
    "upperarm_r": ["RightArm", "upperarm_r"],
    "lowerarm_r": ["RightForeArm", "lowerarm_r"],
    "hand_r":     ["RightHand", "hand_r"],
    "thigh_l":    ["LeftUpLeg", "thigh_l"],
    "calf_l":     ["LeftLeg", "calf_l"],
    "foot_l":     ["LeftFoot", "foot_l"],
    "thigh_r":    ["RightUpLeg", "thigh_r"],
    "calf_r":     ["RightLeg", "calf_r"],
    "foot_r":     ["RightFoot", "foot_r"],
}

UPPER_BODY_ONLY = {
    "spine_01", "spine_02", "spine_03", "neck_01", "head",
    "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l",
    "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r",
}


def strip_prefix(name: str) -> str:
    return name.split(":")[-1]


def find_source_bone(src_rig, aliases):
    by_clean = {strip_prefix(b.name).lower(): b.name for b in src_rig.pose.bones}
    for al in aliases:
        hit = by_clean.get(al.lower())
        if hit:
            return hit
    return None


def import_mocap(path: str):
    before = set(bpy.data.objects)
    ext = os.path.splitext(path)[1].lower()
    if ext == ".bvh":
        bpy.ops.import_anim.bvh(filepath=path, rotate_mode="NATIVE", use_fps_scale=True)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=True)
    else:
        raise ValueError(f"Unsupported mocap format: {ext}")
    added = [o for o in bpy.data.objects if o not in before]
    arm = next((o for o in added if o.type == "ARMATURE"), None)
    if arm is None:
        raise RuntimeError(f"No armature found in {path}")
    return arm, added


def retarget_clip(target_rig, src_path: str, upper_only: bool, max_frames: int) -> str:
    src_rig, added_objs = import_mocap(src_path)
    clip_name = "RF_Mocap_" + os.path.splitext(os.path.basename(src_path))[0]

    # Determine source animation range
    fr_start, fr_end = 1, 120
    if src_rig.animation_data and src_rig.animation_data.action:
        rng = src_rig.animation_data.action.frame_range
        fr_start = int(round(rng[0]))
        fr_end = int(round(rng[1]))
    if max_frames > 0:
        fr_end = min(fr_end, fr_start + max_frames - 1)

    if not target_rig.animation_data:
        target_rig.animation_data_create()
    new_act = bpy.data.actions.new(clip_name)
    new_act.use_fake_user = True
    target_rig.animation_data.action = new_act

    # Add temporary COPY_ROTATION constraints (WORLD -> LOCAL mix) for matched bones
    constraints = []
    mapped = []
    allowed = UPPER_BODY_ONLY if upper_only else set(BONE_ALIASES.keys())
    for tgt_name, aliases in BONE_ALIASES.items():
        if tgt_name not in allowed:
            continue
        pb = target_rig.pose.bones.get(tgt_name)
        src_bn = find_source_bone(src_rig, aliases)
        if not pb or not src_bn:
            continue
        c = pb.constraints.new("COPY_ROTATION")
        c.name = f"RF_Tmp_{tgt_name}"
        c.target = src_rig
        c.subtarget = src_bn
        c.target_space = "LOCAL"
        c.owner_space = "LOCAL"
        c.mix_mode = "REPLACE"
        constraints.append((pb, c))
        mapped.append((tgt_name, src_bn))

    bpy.ops.object.select_all(action="DESELECT")
    target_rig.select_set(True)
    bpy.context.view_layer.objects.active = target_rig
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="DESELECT")
    for pb, _ in constraints:
        pb.bone.select = True

    bpy.ops.nla.bake(
        frame_start=fr_start,
        frame_end=fr_end,
        only_selected=True,
        visual_keying=True,
        clear_constraints=True,
        bake_types={"POSE"},
    )
    bpy.ops.object.mode_set(mode="OBJECT")

    # Remove imported temp mocap rig & helper meshes cleanly
    for o in added_objs:
        bpy.data.objects.remove(o, do_unlink=True)

    print(f"[RETARGET] {clip_name}: mapped={len(mapped)} bones, frames={fr_start}..{fr_end}", flush=True)
    return clip_name


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--target-rig", default="Host_Desk_Rig")
    p.add_argument("--input", required=True, help=".bvh/.fbx file OR folder of files")
    p.add_argument("--upper-body-only", action="store_true", help="Lock seated legs on chair/sofa")
    p.add_argument("--max-frames", type=int, default=300)
    p.add_argument("--out", required=True, help="Output .blend path with baked RF_Mocap_* Actions")
    args = p.parse_args(argv)

    tgt = bpy.data.objects.get(args.target_rig)
    if not tgt or tgt.type != "ARMATURE":
        raise SystemExit(f"Target rig '{args.target_rig}' not found!")

    if os.path.isdir(args.input):
        files = sorted(
            glob.glob(os.path.join(args.input, "**", "*.bvh"), recursive=True)
            + glob.glob(os.path.join(args.input, "**", "*.fbx"), recursive=True)
        )
    else:
        files = [args.input]

    if not files:
        raise SystemExit(f"No .bvh or .fbx files found in {args.input}")

    done = []
    for fp in files:
        try:
            done.append(retarget_clip(tgt, fp, args.upper_body_only, args.max_frames))
        except Exception as e:
            print(f"[RETARGET WARN] {os.path.basename(fp)}: {e}", flush=True)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.out))
    print(f"[RETARGET DONE] Baked {len(done)} actions -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
