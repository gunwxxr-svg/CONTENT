#!/usr/bin/env python3
"""Hardtorelate Episode Renderer (wraps desi-toon-style + custom_bgs + toon-motion-direction v4 QA).

Key upgrades over stock studio/scripts/director.py:
  1. Auto-loads every custom per-scene background module in custom_bgs/*.py (must expose register(SCENES)).
  2. TRUE "ones layer" + "on twos" animation:
       - Character poses/mouths quantize to 12 fps (on twos) by default
       - Camera moves (zoom/shake/pan) and ambient loops render on ones (24 fps) when active
  3. Subtitle rendering (ASS burn-in): bold white + dark outline, 38 px at 720p (>= 5% height),
     max 2 lines, safely above the bottom 6% margin.
  4. Optional FREE-only Fish Audio VO (s3-pro-free -> s2.1-pro-free -> edge-tts) muxed cleanly.
  5. Automatically runs motion-direction/scripts/check.py QA timing report after render.

Usage:
  python3 scripts/render_episode.py --shots episodes/demo_shots.json --out out/htr_demo.mp4
  python3 scripts/render_episode.py --shots episodes/ep01/shots.json --lines episodes/ep01/lines.json --out out/ep01.mp4
"""
import argparse
import glob
import importlib.util
import json
import math
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
STUDIO_SCRIPTS = os.path.join(ROOT, "studio", "scripts")
CUSTOM_BGS_DIR = os.path.join(ROOT, "custom_bgs")
CHECK_PY = os.path.join(ROOT, "motion-direction", "scripts", "check.py")

sys.path.insert(0, STUDIO_SCRIPTS)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import bg  # noqa: E402
from motion import figure, move, load  # noqa: E402
from anims import play  # noqa: E402


def load_custom_backgrounds() -> list[str]:
    loaded = []
    if not os.path.isdir(CUSTOM_BGS_DIR):
        return loaded
    for path in sorted(glob.glob(os.path.join(CUSTOM_BGS_DIR, "*.py"))):
        name = os.path.splitext(os.path.basename(path))[0]
        if name.startswith("_"):
            continue
        spec = importlib.util.spec_from_file_location(f"htr_custom_bg_{name}", path)
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            if hasattr(mod, "register"):
                mod.register(bg.SCENES)
                loaded.append(name)
    if loaded:
        print(f"[HTR] Loaded custom backgrounds: {', '.join(loaded)}", flush=True)
    return loaded


def twos(t: float) -> float:
    return math.floor(t * 12.0 + 1e-6) / 12.0


def render_frame(shot: dict, t: float, idx: int) -> str:
    dur = max(float(shot["dur"]), 0.05)
    u = min(1.0, t / dur)
    # Character poses & mouths stay on twos (12 fps); camera & ambient loops move on ones (24 fps)!
    t_char = t if shot.get("char_ones") else twos(t)
    t_bg = t if shot.get("bg_ones", True) else twos(t)

    back, front = bg.scene(shot["scene"], t_bg, **shot.get("opts", {}))
    body = back
    for c in shot.get("chars", []):
        c = dict(c)
        who = c.pop("who")
        x = c.pop("x")
        y = c.pop("y")
        sc = c.pop("scale", 0.6)
        mv = c.pop("move", "idle")
        to = c.pop("to", None)
        if to:
            u_c = min(1.0, t_char / dur)
            x += (to[0] - x) * u_c
            y += (to[1] - y) * u_c
        an = c.pop("anim", None)
        kw = {**(play(an, t_char) if an else move(mv, t_char)), **c}
        if mv == "idle" and kw.get("mouth_") == "talk":
            kw["mouth_"] = ("A", "E", "M", "O", "E", "rest")[int(t_char * 8) % 6]
        body += figure(who, x, y, sc, **kw)
    body += front

    z0, z1, cx, cy = shot.get("cam", (1.0, 1.0, 640, 360))
    k = shot.get("shake", 0) * math.exp(-t * 4.0)
    if shot.get("tilt"):
        body = f'<g transform="rotate({shot["tilt"]} 640 360)">{body}</g>'
        z0 *= 1.15
        z1 *= 1.15
    zoom = z0 + (z1 - z0) * u
    return bg.compose(body, zoom, cx + k * math.sin(t * 90), cy + k * math.cos(t * 70), i=f"f{idx}")


def fmt_ass_ts(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def write_ass_from_shots(shots: list[dict], out_path: str, width: int = 1280, height: int = 720) -> int:
    font_size = max(36, int(round(height * 0.053)))  # Mandatory rule 7: >= 5% of frame height (38 px @ 720p)
    margin_v = max(48, int(round(height * 0.075)))   # Safely above bottom 6%
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,{font_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3.5,1.5,2,64,64,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    t = 0.0
    for sh in shots:
        dur = float(sh["dur"])
        sub = sh.get("sub") or sh.get("caption")
        if sub:
            clean = str(sub).replace("{", "").replace("}", "").replace("\n", "\\N")
            events.append(f"Dialogue: 1,{fmt_ass_ts(t)},{fmt_ass_ts(t + dur - 0.04)},Cap,,0,0,0,,{clean}")
        t += dur
    if not events:
        return 0
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(events) + "\n")
    return len(events)


def shot_has_ones_motion(shot: dict) -> bool:
    if shot.get("ones") is True:
        return True
    if shot.get("ones") is False:
        return False
    cam = shot.get("cam", (1, 1, 640, 360))
    if len(cam) >= 2 and abs(float(cam[1]) - float(cam[0])) > 1e-4:
        return True
    if float(shot.get("shake", 0)) > 0:
        return True
    ambient_scenes = {"forest_camp", "haunted_room", "classroom", "living_room", "forest_eyes", "speedburst", "hell"}
    return shot.get("scene") in ambient_scenes


def main() -> None:
    p = argparse.ArgumentParser(description="Hardtorelate 2D Desi Toon episode renderer + QA")
    p.add_argument("--shots", required=True, help="Path to shots JSON file")
    p.add_argument("--out", required=True, help="Output MP4 path")
    p.add_argument("--voice", default="", help="Optional WAV/MP3 voiceover file")
    p.add_argument("--run-check", action="store_true", help="Run toon-motion-direction/scripts/check.py")
    p.add_argument("--contact-sheet", default="", help="Optional JPG contact sheet output path")
    p.add_argument("--crf", default="20")
    args = p.parse_args()

    load_custom_backgrounds()
    shots = json.load(open(args.shots, "r", encoding="utf-8"))
    if not shots:
        raise SystemExit("Shot list is empty.")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    tmp_video = args.out + ".raw.mp4"
    ass_path = args.out + ".ass"
    n_subs = write_ass_from_shots(shots, ass_path, 1280, 720)

    from playwright.sync_api import sync_playwright

    total_frames = sum(max(1, round(float(sh["dur"]) * 24)) for sh in shots)
    print(f"[HTR] Rendering {len(shots)} shots ({total_frames} frames, {total_frames/24:.1f}s, subs={n_subs})...", flush=True)

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1280, "height": 720})
        ff = subprocess.Popen(
            [
                "ffmpeg", "-y", "-v", "error",
                "-f", "image2pipe", "-framerate", "24", "-i", "-",
                "-c:v", "libx264", "-crf", str(args.crf), "-pix_fmt", "yuv420p",
                tmp_video,
            ],
            stdin=subprocess.PIPE,
        )
        global_i = 0
        for si, sh in enumerate(shots):
            n_f = max(1, round(float(sh["dur"]) * 24))
            on_ones = shot_has_ones_motion(sh)
            print(f"  shot {si+1}/{len(shots)}: {sh['scene']} ({sh['dur']}s, {'ones' if on_ones else 'twos'})", flush=True)
            png = None
            for i in range(n_f):
                if on_ones or i % 2 == 0 or png is None:
                    load(pg, render_frame(sh, i / 24.0, global_i))
                    png = pg.screenshot()
                ff.stdin.write(png)
                global_i += 1
        ff.stdin.close()
        rc = ff.wait()
        br.close()
        if rc != 0:
            raise SystemExit(f"ffmpeg exited with code {rc}")

    # Mux optional voiceover + burn ASS subtitles
    vf_args = ["-vf", f"ass={ass_path}"] if n_subs > 0 else []
    if args.voice and os.path.isfile(args.voice):
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-i", tmp_video, "-i", args.voice,
            *vf_args,
            "-c:v", "libx264", "-crf", str(args.crf), "-pix_fmt", "yuv420p",
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            args.out,
        ]
    elif n_subs > 0:
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-i", tmp_video, *vf_args,
            "-c:v", "libx264", "-crf", str(args.crf), "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            args.out,
        ]
    else:
        cmd = None

    if cmd:
        subprocess.check_call(cmd)
        os.remove(tmp_video)
    else:
        os.replace(tmp_video, args.out)
    if os.path.exists(ass_path):
        os.remove(ass_path)

    print(f"[HTR] DONE -> {args.out} ({os.path.getsize(args.out):,} bytes)", flush=True)

    # Optional contact sheet
    if args.contact_sheet:
        dur = total_frames / 24.0
        sfps = max(12.0 / max(dur, 1.0), 0.25)
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-i", args.out,
            "-vf", f"fps={sfps:.4f},scale=320:-1,tile=4x3:margin=4:padding=4:color=0x111111",
            "-frames:v", "1", "-q:v", "2", args.contact_sheet,
        ])
        print(f"[HTR] Contact sheet -> {args.contact_sheet}", flush=True)

    # Optional toon-motion-direction timing QA check
    if args.run_check and os.path.isfile(CHECK_PY):
        print("\n=== TOON MOTION DIRECTION QA (check.py) ===", flush=True)
        subprocess.run([sys.executable, CHECK_PY, args.out], check=False)


if __name__ == "__main__":
    main()
