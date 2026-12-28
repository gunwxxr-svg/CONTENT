"""Animate real Blender Studio v6 multi-viseme plates using Rhubarb Lip Sync JSON cues + smooth camera drift.

Creates a living, breathing, lip-synced 3D host shot (`1280x720`) in seconds on CPU — zero frozen stills!
"""
import argparse
import json
import math
import os
import random
import subprocess
from PIL import Image, ImageDraw

VIS_MAP = {
    "X": "rest",
    "A": "rest",
    "B": "mid",
    "C": "mid",
    "D": "open",
    "E": "round",
    "F": "round",
    "G": "mid",
    "H": "mid",
}


def load_plates(plates_dir: str, cam: str, W: int, H: int) -> dict[str, Image.Image]:
    out = {}
    for k in ("rest", "mid", "open", "round"):
        p = os.path.join(plates_dir, f"{cam}_{k}.png")
        if not os.path.isfile(p):
            # Nested folder safety from download-artifact
            for root, _, files in os.walk(plates_dir):
                if f"{cam}_{k}.png" in files:
                    p = os.path.join(root, f"{cam}_{k}.png")
                    break
        if os.path.isfile(p):
            im = Image.open(p).convert("RGB")
            if im.size != (W, H):
                im = im.resize((W, H), Image.Resampling.LANCZOS)
            out[k] = im
    if "rest" not in out:
        raise FileNotFoundError(f"Missing host plate {cam}_rest.png in {plates_dir}")
    for k in ("mid", "open", "round"):
        out.setdefault(k, out["rest"])
    return out


def cue_at_time(cues: list[dict], t_sec: float) -> str:
    for c in cues:
        if c["start"] <= t_sec < c["end"]:
            return VIS_MAP.get(c.get("value", "X"), "rest")
    return "rest"


def synth_talk_viseme(t_sec: float) -> str:
    """Gentle fallback mouth rhythm if Rhubarb JSON is absent."""
    wave = math.sin(t_sec * 13.0) * 0.5 + math.sin(t_sec * 7.3) * 0.35 + math.sin(t_sec * 3.1) * 0.15
    if wave > 0.42:
        return "open"
    if wave > 0.12:
        return "round"
    if wave > -0.22:
        return "mid"
    return "rest"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--plates-dir", required=True)
    p.add_argument("--cam", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--duration", type=float, required=True)
    p.add_argument("--start-sec", type=float, default=0.0)
    p.add_argument("--rhubarb-json", default="")
    p.add_argument("--res-x", type=int, default=1280)
    p.add_argument("--res-y", type=int, default=720)
    p.add_argument("--fps", type=int, default=12)
    args = p.parse_args()

    W, H, fps, dur = args.res_x, args.res_y, args.fps, max(1.0, args.duration)
    plates = load_plates(args.plates_dir, args.cam, W, H)

    cues = []
    if args.rhubarb_json and os.path.isfile(args.rhubarb_json):
        data = json.load(open(args.rhubarb_json, encoding="utf-8"))
        cues = data.get("mouthCues", [])

    # Pre-seed warm floating dust motes for cinematic studio life
    rng = random.Random(hash(args.cam) & 0xFFFF)
    motes = [(rng.random(), rng.random(), rng.uniform(0.6, 2.0), rng.uniform(-0.008, 0.008), rng.uniform(-0.015, -0.004), rng.randint(25, 70)) for _ in range(28)]

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-an", args.out,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n_frames = max(1, int(round(dur * fps)))

    # Smooth zoom direction alternates slightly per shot
    zoom_in = ("Desk" in args.cam)
    prev_im = plates["rest"]

    for fi in range(n_frames):
        t_local = fi / fps
        t_abs = args.start_sec + t_local
        frac = fi / max(1, n_frames - 1)
        vis = cue_at_time(cues, t_abs) if cues else synth_talk_viseme(t_local)
        target = plates[vis]
        # Soft blend prevents harsh snap between real Blender mouth shapes
        frame = Image.blend(prev_im, target, 0.68)
        prev_im = frame

        # Gentle cinematic dolly push-in (or subtle pull-out) + breathing drift
        zoom = (1.0 + 0.048 * frac) if zoom_in else (1.048 - 0.040 * frac)
        cw = int(round(W / zoom))
        ch = int(round(H / zoom))
        dx = int(round(math.sin(t_local * 0.65) * 4.0))
        dy = int(round(math.sin(t_local * 1.15) * 3.0))
        x0 = max(0, min(W - cw, (W - cw) // 2 + dx))
        y0 = max(0, min(H - ch, (H - ch) // 2 + dy))
        frame = frame.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.Resampling.BILINEAR)

        # Warm ambient dust motes matching studio key lights
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for mx, my, mr, vx, vy, alpha in motes:
            px = ((mx + vx * t_local) % 1.0) * W
            py = ((my + vy * t_local) % 1.0) * H
            r = max(1, int(mr))
            d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 224, 168, alpha))
        comp = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")
        proc.stdin.write(comp.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed code {rc}")
    print(f"[HOST TALK OK] {args.cam} ({n_frames}f, {dur:.1f}s, cues={len(cues)}) -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
