"""Butter-smooth 24fps Studio v6 talking host driven by locked-body Blender viseme + blink plates.

KEY FIXES (v2):
  - 24 fps default (2x smoother than v1 12fps!)
  - All 5 plates share the EXACT SAME locked body frame -> ZERO arm/head teleport!
  - True floating-point sub-pixel BICUBIC zoom/pan (`Image.Transform.EXTENT`) -> ZERO jitter/lag!
  - Periodic natural eye blinking (`blink.png`) + Rhubarb lip-sync eased crossfades!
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


def find_plate(plates_dir: str, fname: str) -> str | None:
    direct = os.path.join(plates_dir, fname)
    if os.path.isfile(direct):
        return direct
    for root, _, files in os.walk(plates_dir):
        if fname in files:
            return os.path.join(root, fname)
    return None


def load_plates(plates_dir: str, cam: str, W: int, H: int) -> dict[str, Image.Image]:
    out = {}
    for k in ("rest", "mid", "open", "round", "blink"):
        p = find_plate(plates_dir, f"{cam}_{k}.png")
        if p:
            im = Image.open(p).convert("RGB")
            if im.size != (W, H):
                im = im.resize((W, H), Image.Resampling.LANCZOS)
            out[k] = im
    if "rest" not in out:
        raise FileNotFoundError(f"Missing {cam}_rest.png in {plates_dir}")
    for k in ("mid", "open", "round", "blink"):
        out.setdefault(k, out["rest"])
    return out


def cue_at(cues: list[dict], t_sec: float) -> str:
    for c in cues:
        if c["start"] <= t_sec < c["end"]:
            return VIS_MAP.get(c.get("value", "X"), "rest")
    return "rest"


def blink_weight(t_sec: float, seed_offset: float) -> float:
    """Natural 190ms blink roughly every 3.8 seconds."""
    period = 3.85
    phase = (t_sec + seed_offset) % period
    if phase < 0.08:
        return phase / 0.08
    if phase < 0.13:
        return 1.0
    if phase < 0.22:
        return max(0.0, 1.0 - (phase - 0.13) / 0.09)
    return 0.0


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
    p.add_argument("--fps", type=int, default=24)
    args = p.parse_args()

    W, H, fps, dur = args.res_x, args.res_y, args.fps, max(0.8, args.duration)
    plates = load_plates(args.plates_dir, args.cam, W, H)

    cues = []
    if args.rhubarb_json and os.path.isfile(args.rhubarb_json):
        cues = json.load(open(args.rhubarb_json, encoding="utf-8")).get("mouthCues", [])

    rng = random.Random((hash(args.cam) ^ int(dur * 100)) & 0xFFFF)
    blink_off = rng.uniform(0.4, 2.6)
    motes = [(rng.random(), rng.random(), rng.uniform(0.8, 2.1), rng.uniform(-0.005, 0.005), rng.uniform(-0.011, -0.003), rng.randint(18, 52)) for _ in range(24)]

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-an", args.out,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n_frames = max(1, int(round(dur * fps)))
    zoom_in = ("Desk" in args.cam)
    prev_mouth = plates["rest"]

    for fi in range(n_frames):
        t = fi / fps
        t_abs = args.start_sec + t
        # Smooth ease-in-out fraction
        u = fi / max(1, n_frames - 1)
        ease_u = u * u * (3.0 - 2.0 * u)

        vis = cue_at(cues, t_abs) if cues else "rest"
        # Smooth gentle crossfade prevents snappy mouth pops at 24fps
        cur = Image.blend(prev_mouth, plates[vis], 0.42)
        prev_mouth = cur

        # Natural periodic eye blink (overlay blink plate softly)
        bw = blink_weight(t, blink_off)
        if bw > 0.02 and vis in ("rest", "mid"):
            cur = Image.blend(cur, plates["blink"], bw * 0.92)

        # TRUE FLOATING-POINT SUB-PIXEL BICUBIC ZOOM + BREATHING DRIFT (zero jitter!)
        zoom = (1.00 + 0.042 * ease_u) if zoom_in else (1.042 - 0.036 * ease_u)
        cw = W / zoom
        ch = H / zoom
        cx = W * 0.5 + math.sin(t * 0.55) * 3.5
        cy = H * 0.5 + math.sin(t * 0.92) * 2.2
        x0 = max(0.0, min(W - cw, cx - cw * 0.5))
        y0 = max(0.0, min(H - ch, cy - ch * 0.5))
        frame = cur.transform((W, H), Image.Transform.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.Resampling.BICUBIC)

        # Soft warm dust motes matching studio key lights
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for mx, my, mr, vx, vy, alpha in motes:
            px = ((mx + vx * t) % 1.0) * W
            py = ((my + vy * t) % 1.0) * H
            d.ellipse((px - mr, py - mr, px + mr, py + mr), fill=(255, 224, 168, alpha))
        comp = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")
        proc.stdin.write(comp.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed code {rc}")
    print(f"[HOST TALK V2 OK] {args.cam} ({n_frames}f @ {fps}fps, {dur:.2f}s, cues={len(cues)}) -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
