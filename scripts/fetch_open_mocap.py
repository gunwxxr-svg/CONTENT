"""Fetch curated commercial-safe open-source human animation & mocap clips into `animations/open_mocap/`.

Sources (100% FREE & commercial-safe — NO non-commercial datasets bundled!):
  1. CMU Graphics Lab Motion Capture Database (Bruce Hahne 2010 MotionBuilder BVH conversion)
     Repo: https://github.com/una-dinosauria/cmu-mocap
     Curated 89 clips focused on documentary hosts, storytelling, conversation, hand gestures,
     explaining, thinking, chin-in-hand, teaching, shrugging, waving, pointing, laughing, sitting.
  2. Quaternius Universal Animation Library (Standard Free Pack — CC0 1.0 Public Domain)
     Mirror: https://github.com/J-Ponzo/gltf-universal-animation-library
     Contains AnimationLibrary_Godot_Standard.gltf + .bin (3.86 MB total).

Usage:
  python3 scripts/fetch_open_mocap.py --out animations/open_mocap --workers 8
"""
import argparse
import concurrent.futures
import json
import os
import re
import urllib.request

CMU_RAW_BASE = "https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data"
QUATERNIUS_BASE = "https://raw.githubusercontent.com/J-Ponzo/gltf-universal-animation-library/main/glTF"

# Exact curated CMU clips (subject, clip, category, description)
CMU_CLIPS = [
    # --- Conversation & Explaining with Hand Gestures ---
    ("018", "18_08", "conversation", "Conversation - explain with hand gestures (A)"),
    ("018", "18_09", "conversation", "Conversation - explain with hand gestures, walk (A)"),
    ("018", "18_10", "angry_gesture", "Quarrel - angry hand gestures (A)"),
    ("018", "18_11", "angry_gesture", "Quarrel - angry hand gestures (A)"),
    ("018", "18_12", "sitting", "Friends meet; A sits, B joins (A)"),
    ("019", "19_08", "conversation", "Conversation - explain with hand gestures (B)"),
    ("019", "19_09", "conversation", "Conversation - explain with hand gestures, walk (B)"),
    ("019", "19_10", "angry_gesture", "Quarrel - angry hand gestures (B)"),
    ("019", "19_11", "angry_gesture", "Quarrel - angry hand gestures (B)"),
    ("019", "19_12", "sitting", "Friends meet; A sits, B joins (B)"),
    ("022", "22_21", "conversation", "Conversation - pounds stool, points (A)"),
    ("023", "23_21", "conversation", "Conversation - pounds stool, points (B)"),
    ("022", "22_03", "emotion", "Sits, holds face in hands (A)"),
    # --- Teaching / Thinking / Chin in Hand ---
    ("080", "80_14", "teaching", "Teaching / lecturing"),
    ("074", "74_12", "thinking", "Thinker pose"),
    ("013", "13_04", "thinking_seated", "Sit on stepstool, chin in hand"),
    ("013", "13_05", "thinking_seated", "Sit on stepstool, hands against chin, fidget"),
    ("013", "13_06", "thinking_seated", "Sit on stepstool, hands against chin, elbow out"),
    ("014", "14_30", "thinking_seated", "Sit on stepstool, ankle on knee, hand on chin"),
    # --- Pointing / Giving Directions / Waving / Shrugging ---
    ("139", "139_25", "pointing", "Giving directions"),
    ("013", "13_26", "wave_point", "Direct traffic, wave"),
    ("013", "13_27", "wave_point", "Direct traffic, wave, point"),
    ("013", "13_28", "wave_point", "Direct traffic, wave, point"),
    ("014", "14_24", "wave_point", "Direct traffic, wave, point"),
    ("014", "14_25", "wave_point", "Direct traffic, wave, point"),
    ("014", "14_26", "wave_point", "Direct traffic, wave, point"),
    ("111", "111_25", "shrug", "Shrug"),
    ("113", "113_16", "shrug", "Shrug"),
    ("141", "141_21", "shrug", "Shrug"),
    ("111", "111_37", "wave", "Wave"),
    ("113", "113_27", "wave", "Wave"),
    ("141", "141_16", "wave", "Wave hello"),
    # --- Laughing / Reactions ---
    ("013", "13_14", "laugh", "Laugh"),
    ("013", "13_15", "laugh", "Laugh"),
    ("013", "13_16", "laugh", "Laugh"),
    ("014", "14_17", "laugh", "Laugh"),
    ("014", "14_18", "laugh", "Laugh"),
    ("014", "14_19", "laugh", "Laugh"),
    ("079", "79_70", "laugh", "Laughing"),
    ("080", "80_44", "laugh", "Laughing"),
    # --- Sitting / Chair / Hand Motions ---
    ("075", "75_17", "sitting", "Medium sit"),
    ("075", "75_18", "sitting", "High sit"),
    ("075", "75_19", "sitting", "Medium sit"),
    ("075", "75_20", "sitting", "Low sit"),
    ("086", "86_09", "sitting", "Walk, sit, look around, stand"),
    ("086", "86_15", "sitting", "Walk, sit, hand motions"),
    ("114", "114_05", "sitting", "Sitting in chair"),
    ("113", "113_15", "sitting", "Sit in chair and get up"),
    ("141", "141_17", "sitting", "Sit on stool"),
    ("143", "143_18", "sitting", "Sit down and get up"),
    # --- Full CMU Storytelling Set (Subject 138: 138_11 .. 138_55 = 45 real clips!) ---
    *[("138", f"138_{i:02d}", "storytelling", f"Storytelling gesture take {i - 10}") for i in range(11, 56)],
]

QUATERNIUS_FILES = [
    "AnimationLibrary_Godot_Standard.gltf",
    "AnimationLibrary_Godot_Standard.bin",
]


def parse_bvh_meta(path: str) -> dict:
    frames = 0
    frame_time = 0.0
    joints = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for ln in f:
            s = ln.strip()
            if s.startswith("ROOT ") or s.startswith("JOINT "):
                joints.append(s.split(None, 1)[1])
            elif s.startswith("Frames:"):
                m = re.search(r"(\d+)", s.split(":", 1)[1])
                if m:
                    frames = int(m.group(1))
            elif s.startswith("Frame Time:"):
                m = re.search(r"([0-9.eE+-]+)", s.split(":", 1)[1])
                if m:
                    frame_time = float(m.group(1))
                break
    fps = round(1.0 / frame_time, 2) if frame_time > 0 else 0.0
    dur = round(frames * frame_time, 2) if frame_time > 0 else 0.0
    return {"frames": frames, "fps": fps, "duration_sec": dur, "joint_count": len(joints), "sample_joints": joints[:18]}


def download_file(url: str, dest: str) -> int:
    if os.path.isfile(dest) and os.path.getsize(dest) > 512:
        return os.path.getsize(dest)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "relatefiles-mocap-fetcher/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as f:
        data = r.read()
        f.write(data)
    return len(data)


def fetch_cmu_item(item, base_out):
    subj, clip, cat, desc = item
    url = f"{CMU_RAW_BASE}/{subj}/{clip}.bvh"
    rel = f"cmu_bvh/{cat}/{clip}.bvh"
    dest = os.path.join(base_out, rel)
    try:
        sz = download_file(url, dest)
        meta = parse_bvh_meta(dest)
        return {"ok": True, "source": "cmu_mocap", "license": "Free / Public Domain (CMU + Bruce Hahne)", "id": clip, "category": cat, "description": desc, "path": rel, "bytes": sz, **meta}
    except Exception as e:
        return {"ok": False, "source": "cmu_mocap", "id": clip, "category": cat, "url": url, "error": str(e)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="animations/open_mocap")
    p.add_argument("--workers", type=int, default=8)
    args = p.parse_args()

    os.makedirs(args.out, exist_ok=True)
    entries = []
    failed = []

    print(f"[FETCH] Downloading {len(CMU_CLIPS)} curated CMU BVH mocap clips...", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for res in ex.map(lambda it: fetch_cmu_item(it, args.out), CMU_CLIPS):
            if res["ok"]:
                entries.append(res)
            else:
                failed.append(res)
                print(f"  [MISS] {res['id']}: {res['error']}", flush=True)

    # Download Quaternius Universal Animation Library (CC0 1.0)
    quat_info = {"files": [], "animations": []}
    print("[FETCH] Downloading Quaternius Universal Animation Library (CC0 1.0)...", flush=True)
    for fn in QUATERNIUS_FILES:
        url = f"{QUATERNIUS_BASE}/{fn}"
        rel = f"quaternius_cc0/{fn}"
        dest = os.path.join(args.out, rel)
        try:
            sz = download_file(url, dest)
            quat_info["files"].append({"path": rel, "bytes": sz})
        except Exception as e:
            failed.append({"source": "quaternius_cc0", "file": fn, "error": str(e)})
            print(f"  [MISS] {fn}: {e}", flush=True)

    gltf_path = os.path.join(args.out, "quaternius_cc0", "AnimationLibrary_Godot_Standard.gltf")
    if os.path.isfile(gltf_path):
        try:
            with open(gltf_path, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            # Extract animation names cleanly even if trailing formatting quirk exists
            try:
                g = json.loads(txt)
                quat_info["animations"] = [a.get("name", "") for a in g.get("animations", [])]
            except Exception:
                m = re.search(r'"animations"\s*:\s*\[(.*)', txt, re.S)
                if m:
                    quat_info["animations"] = re.findall(r'"name"\s*:\s*"([^"]+)"', m.group(1))
        except Exception as e:
            print(f"  [WARN] Quaternius parse: {e}", flush=True)

    total_bytes = sum(e["bytes"] for e in entries) + sum(x["bytes"] for x in quat_info["files"])
    by_cat = {}
    for e in entries:
        by_cat[e["category"]] = by_cat.get(e["category"], 0) + 1

    manifest = {
        "total_cmu_clips": len(entries),
        "failed_count": len(failed),
        "total_size_mb": round(total_bytes / (1024 * 1024), 2),
        "categories": by_cat,
        "quaternius_cc0": quat_info,
        "clips": entries,
        "failed": failed,
    }
    manifest_p = os.path.join(args.out, "manifest.json")
    with open(manifest_p, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    summary = {
        "total_cmu_clips": len(entries),
        "total_duration_min": round(sum(e["duration_sec"] for e in entries) / 60.0, 2),
        "failed_count": len(failed),
        "total_size_mb": manifest["total_size_mb"],
        "categories": by_cat,
        "quaternius_animations_count": len(quat_info["animations"]),
        "quaternius_animations": quat_info["animations"][:80],
        "sample_cmu_joints": entries[0]["sample_joints"] if entries else [],
    }
    summary_p = os.path.join(args.out, "summary.json")
    with open(summary_p, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(
        f"[DONE] CMU={len(entries)} clips ({summary['total_duration_min']} min), "
        f"Quaternius CC0={len(quat_info['animations'])} anims, "
        f"total={manifest['total_size_mb']} MB, failed={len(failed)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
