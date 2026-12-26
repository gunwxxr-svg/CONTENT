"""Automated audio-driven lip-sync for RelateFiles MPFB2 host using Rhubarb Lip Sync (MIT).

Supports BOTH:
  1. Standalone CLI (generates Rhubarb JSON viseme cues from any WAV/MP3 voiceover):
       python3 scripts/lip_sync_rhubarb.py --audio voice.wav --out-json cues.json
  2. Blender CLI (bakes Rhubarb mouth cues straight onto MPFB2 viseme_A..H / viseme_X shape keys):
       blender -b studio/relatefiles_studio.blend --python scripts/lip_sync_rhubarb.py -- \
         --audio voice.wav --body Host_Desk_Body --out out/lipsynced.blend --fps 30

Note: Uses `--recognizer phonetic` so BOTH English and Hinglish/Hindi narration sync cleanly!
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

# Smooth blend weights mapped onto MPFB2 faceunits01 viseme shape keys (created by studio/build_studio.py)
RHUBARB_MAP = {
    "X": {},                               # Idle closed mouth
    "A": {"viseme_A": 0.90},               # Closed P / B / M
    "B": {"viseme_B": 0.78},               # Slight clenched K / S / T / EE
    "C": {"viseme_C": 0.85},               # Open E / AE / EH
    "D": {"viseme_D": 0.96},               # Wide open AA / AH
    "E": {"viseme_E": 0.88},               # Rounded O
    "F": {"viseme_F": 0.92},               # Puckered U / W / OO
    "G": {"viseme_G": 0.82},               # F / V lip tuck
    "H": {"viseme_H": 0.75},               # L / TH subtle open
}


def find_rhubarb() -> str:
    for c in (
        shutil.which("rhubarb"),
        os.path.expanduser("~/.local/rhubarb/rhubarb"),
        "/usr/local/bin/rhubarb",
    ):
        if c and os.path.isfile(c):
            return c
    raise FileNotFoundError(
        "Rhubarb Lip Sync binary not found! Install v1.14.0 from "
        "https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/Rhubarb-Lip-Sync-1.14.0-Linux.zip"
    )


def ensure_wav(audio_path: str, tmp_dir: str) -> str:
    if audio_path.lower().endswith(".wav"):
        return audio_path
    out_wav = os.path.join(tmp_dir, "vo_16k.wav")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", audio_path,
        "-ac", "1", "-ar", "16000", "-sample_fmt", "s16", out_wav,
    ])
    return out_wav


def run_rhubarb(audio_path: str, out_json: str, recognizer: str = "phonetic") -> dict:
    rhubarb_bin = find_rhubarb()
    with tempfile.TemporaryDirectory() as td:
        wav_path = ensure_wav(audio_path, td)
        cmd = [rhubarb_bin, "-f", "json", "-r", recognizer, "-o", out_json, wav_path]
        print(f"[LIPSYNC] Running: {' '.join(cmd)}", flush=True)
        subprocess.check_call(cmd)
    with open(out_json, "r", encoding="utf-8") as f:
        data = json.load(f)
    print(f"[LIPSYNC] Generated {len(data.get('mouthCues', []))} mouth cues -> {out_json}", flush=True)
    return data


def apply_to_blender(cues_data: dict, body_names: list, fps: int, out_blend: str | None) -> None:
    import bpy

    scn = bpy.context.scene
    scn.render.fps = fps
    cues = cues_data.get("mouthCues", [])
    if not cues:
        print("[LIPSYNC] No mouth cues found!", flush=True)
        return

    all_visemes = [f"viseme_{k}" for k in ("A", "B", "C", "D", "E", "F", "G", "H")]
    for bname in body_names:
        obj = bpy.data.objects.get(bname)
        if not obj or not obj.data.shape_keys:
            print(f"[LIPSYNC] Skipping missing body/shape_keys: {bname}", flush=True)
            continue
        kbs = obj.data.shape_keys.key_blocks

        # Clear existing animation on viseme + talk shape keys cleanly
        for kn in all_visemes + ["talk"]:
            kb = kbs.get(kn)
            if kb and obj.data.shape_keys.animation_data and obj.data.shape_keys.animation_data.action:
                dp = f'key_blocks["{kn}"].value'
                act = obj.data.shape_keys.animation_data.action
                for fc in list(getattr(act, "fcurves", [])):
                    if fc.data_path == dp:
                        act.fcurves.remove(fc)

        for cue in cues:
            fr_start = max(1, int(round(cue["start"] * fps)) + 1)
            fr_end = max(fr_start + 1, int(round(cue["end"] * fps)) + 1)
            weights = RHUBARB_MAP.get(cue["value"], {})
            for kn in all_visemes:
                kb = kbs.get(kn)
                if not kb:
                    continue
                val = weights.get(kn, 0.0)
                kb.value = val
                kb.keyframe_insert("value", frame=fr_start)
                if fr_end - fr_start >= 3:
                    kb.keyframe_insert("value", frame=fr_end - 1)

        # Ensure silence at frame 1 and end
        end_fr = int(round(cues[-1]["end"] * fps)) + 2
        scn.frame_end = max(scn.frame_end, end_fr)
        print(f"[LIPSYNC] Baked {len(cues)} cues onto {bname} (frames 1..{end_fr})", flush=True)

    if out_blend:
        os.makedirs(os.path.dirname(os.path.abspath(out_blend)), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out_blend))
        print(f"[LIPSYNC] Saved -> {out_blend}", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--audio", required=True, help="Input voiceover WAV/MP3")
    p.add_argument("--out-json", default=None, help="Output Rhubarb JSON path")
    p.add_argument("--recognizer", choices=("pocketSphinx", "phonetic"), default="phonetic")
    p.add_argument("--body", nargs="*", default=["Host_Desk_Body", "Host_Couch_Body"])
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--out", default=None, help="Output .blend path when run inside Blender")
    args = p.parse_args(argv)

    out_json = args.out_json or (os.path.splitext(args.audio)[0] + ".rhubarb.json")
    cues_data = run_rhubarb(args.audio, out_json, args.recognizer)

    if "bpy" in sys.modules or args.out:
        apply_to_blender(cues_data, args.body, args.fps, args.out)


if __name__ == "__main__":
    main()
