#!/usr/bin/env python3
"""ExoticMxsic Ep01 — 'When Diljit Opens Concert Sales' (2D Loop Style)
High-craft 1080x1920 @ 30fps renderer built on the original modern-bhapa-animation puppet rig.
Designed for 10-runner parallel sharding on GitHub Actions!
"""
import argparse
import json
import math
import os
import random
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
OUTLINE = (18, 12, 16, 255)

# Locate skill folder relative to this script
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SKILL_DIR = os.path.join(REPO_ROOT, "skill", "modern-bhapa-animation")
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))
from puppet import Puppet  # noqa: E402


def find_font(size: int, heavy: bool = True) -> ImageFont.FreeTypeFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ] if heavy else [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def find_mono_font(size: int) -> ImageFont.FreeTypeFont:
    for p in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return find_font(size)


FONT_XXL = find_font(124)
FONT_XL = find_font(92)
FONT_LG = find_font(62)
FONT_MD = find_font(46)
FONT_SM = find_font(34)
FONT_XS = find_font(26)
FONT_CAP = find_font(44)
FONT_COUNT = find_mono_font(112)
FONT_QUEUE = find_mono_font(78)
FONT_WM = find_font(30)


# ---------------------------------------------------------------------------
# Easing & helpers
# ---------------------------------------------------------------------------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out_cubic(u):
    u = clamp(u)
    return 1.0 - (1.0 - u) ** 3


def ease_in_out_cubic(u):
    u = clamp(u)
    return 4 * u * u * u if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def ease_out_back(u, s=1.70158):
    u = clamp(u) - 1.0
    return 1.0 + (s + 1.0) * u * u * u + s * u * u


def lerp(a, b, u):
    return a + (b - a) * u


# ---------------------------------------------------------------------------
# Character preparation (clean faint bottom watermarks & add Diljit shades)
# ---------------------------------------------------------------------------
def clean_sprite_shadow(im: Image.Image, remove_box_right=False, aggressive_oval=False) -> Image.Image:
    """Remove faint pale-blue floor watermark/oval shadow strictly in-memory without touching originals."""
    arr = np.array(im.convert("RGBA"))
    h, w, _ = arr.shape
    rgb = arr[:, :, :3].astype(np.int16)
    alpha = arr[:, :, 3]
    yy = np.arange(h)[:, None]
    pale_blue = (rgb[:, :, 2] > rgb[:, :, 0] + 8) & (rgb[:, :, 0] > 140) & (rgb[:, :, 1] > 170)
    if aggressive_oval:
        # Remove Diljit's floating pale-blue floor oval cleanly while preserving black/white shoes!
        arr[pale_blue & (yy > int(h * 0.78)), 3] = 0
        # Also remove pale blue pixels outside legs/below bottom sneaker soles
        teal_oval = (rgb[:, :, 2] - rgb[:, :, 0] > 6) & (rgb[:, :, 1] - rgb[:, :, 0] > 4) & (rgb[:, :, 2] > 160)
        arr[teal_oval & (yy > int(h * 0.74)), 3] = 0
    else:
        arr[pale_blue & (yy > int(h * 0.86)), 3] = 0
    # Remove semi-transparent watermark text inside lower area
    arr[(alpha < 130) & (yy > int(h * 0.65)), 3] = 0
    return Image.fromarray(arr)


def add_diljit_sunglasses(im: Image.Image, rig: dict) -> Image.Image:
    """Paint bold Modern-Bhapa glossy black sunglasses locked across Diljit's exact eyes!"""
    w, h = im.size
    eyes = rig["eyes"]
    ex1, ey1 = eyes[0][0] * w, eyes[0][1] * h
    ex2, ey2 = eyes[1][0] * w, eyes[1][1] * h
    cx, cy = (ex1 + ex2) * 0.5, (ey1 + ey2) * 0.5
    dx, dy = ex2 - ex1, ey2 - ey1
    dist = math.hypot(dx, dy)
    angle_deg = math.degrees(math.atan2(dy, dx))

    # Draw oversized crisp Wayfarer shades on temp canvas, rotate to match head tilt
    sw, sh = int(dist * 2.55), int(dist * 1.15)
    sg = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(sg)
    lw = int(sw * 0.37)
    lh = int(sh * 0.66)
    y0 = int(sh * 0.16)
    lx0 = int(sw * 0.08)
    rx0 = int(sw * 0.55)
    # Thick outer temple bars
    d.rounded_rectangle((int(sw * 0.02), y0 + 4, int(sw * 0.98), y0 + int(lh * 0.48)), 10, fill=(14, 14, 18, 255))
    # Bridge
    d.rounded_rectangle((lx0 + lw - 12, y0 + 8, rx0 + 12, y0 + int(lh * 0.34)), 6, fill=(14, 14, 18, 255))
    for bx in (lx0, rx0):
        # Outer black frame
        d.rounded_rectangle((bx - 6, y0 - 5, bx + lw + 6, y0 + lh + 6), 16, fill=(12, 12, 16, 255))
        # Dark glossy lens
        d.rounded_rectangle((bx + 4, y0 + 5, bx + lw - 4, y0 + lh - 4), 10, fill=(28, 30, 38, 255))
        # Diagonal white comic shine streaks (matches nav.png exact style!)
        d.polygon([
            (bx + int(lw * 0.18), y0 + lh - 7),
            (bx + int(lw * 0.42), y0 + 7),
            (bx + int(lw * 0.56), y0 + 7),
            (bx + int(lw * 0.32), y0 + lh - 7),
        ], fill=(120, 130, 145, 220))
        d.polygon([
            (bx + int(lw * 0.62), y0 + lh - 7),
            (bx + int(lw * 0.78), y0 + 7),
            (bx + int(lw * 0.85), y0 + 7),
            (bx + int(lw * 0.69), y0 + lh - 7),
        ], fill=(165, 175, 195, 180))
    # Purple-gold subtle rim reflection for concert stage drip
    d.line((lx0 + 8, y0 + 6, lx0 + lw - 8, y0 + 6), fill=(255, 210, 90, 110), width=3)
    d.line((rx0 + 8, y0 + 6, rx0 + lw - 8, y0 + 6), fill=(255, 210, 90, 110), width=3)

    rot = sg.rotate(-angle_deg, resample=Image.BICUBIC, expand=True)
    out = im.copy()
    out.alpha_composite(rot, (int(cx - rot.width / 2), int(cy - rot.height / 2)))
    return out


class Cast:
    def __init__(self):
        self.p = {}
        rigs = json.load(open(os.path.join(SKILL_DIR, "assets", "rigs.json")))
        for name in ["diljit", "gurinder", "karan", "maisa", "dhanda", "nav"]:
            pup = Puppet(name)
            # Clean faint shadow watermark in-memory inside the padded puppet image
            pup.im = clean_sprite_shadow(pup.im, aggressive_oval=(name in ("diljit", "nav", "dhanda")))
            if name == "diljit":
                # Composite sunglasses directly inside the padded puppet frame so head tilt warps them together!
                pad = pup.pad
                raw_orig = Image.open(os.path.join(SKILL_DIR, "assets", "original", "diljit.png")).convert("RGBA")
                raw_shades = add_diljit_sunglasses(raw_orig, rigs["diljit"])
                buf = Image.new("RGBA", pup.im.size, (0, 0, 0, 0))
                buf.paste(raw_shades, (pad, pad))
                pup.im = clean_sprite_shadow(buf, aggressive_oval=True)
                # Disable blink for sunglasses character (per SKILL.md rule!)
                pup.eyes = []
            self.p[name] = pup

    def get(self, name):
        return self.p[name]


def place_puppet(canvas: Image.Image, pup: Puppet, img: Image.Image, cx: float, foot_y: float, target_h: float, flip_x=False, rot_deg=0.0):
    k = target_h / pup.h
    nw = max(1, int(img.width * k))
    nh = max(1, int(img.height * k))
    im = img.resize((nw, nh), Image.LANCZOS)
    if flip_x:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if abs(rot_deg) > 0.2:
        im = im.rotate(rot_deg, resample=Image.BICUBIC, expand=True)
        canvas.alpha_composite(im, (int(cx - im.width / 2), int(foot_y - im.height * 0.78)))
    else:
        canvas.alpha_composite(im, (int(cx - im.width / 2), int(foot_y - (pup.pad + pup.h) * k)))


def line_rms_at(meta: dict, line_id: str, t: float) -> float:
    for ln in meta.get("lines", []):
        if ln["id"] == line_id and ln["start"] <= t <= ln["end"]:
            env = ln.get("rms_30fps", [])
            idx = int((t - ln["start"]) * 30)
            if 0 <= idx < len(env):
                return clamp(env[idx] * 3.8, 0.0, 1.0)
            return 0.5
    return 0.0


def beat_pulse(t: float, bpm: float = 130.0, start: float = 14.0) -> float:
    if t < start:
        return 0.0
    beat_len = 60.0 / bpm
    ph = ((t - start) % beat_len) / beat_len
    return math.exp(-ph * 5.6)


# ---------------------------------------------------------------------------
# UI Overlays: Caption Pills, Watermark, Error Popups
# ---------------------------------------------------------------------------
def draw_caption_pill(canvas: Image.Image, text: str, y: int, accent=(255, 224, 66, 255), font=None, max_w=960):
    if not text:
        return
    f = font or FONT_CAP
    d = ImageDraw.Draw(canvas)
    # Wrap cleanly if wide
    words = text.split()
    lines = []
    cur = ""
    for w in words:
        cand = (cur + " " + w).strip()
        if d.textlength(cand, font=f) <= max_w - 60:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    line_h = int(f.size * 1.24)
    tw = max(d.textlength(ln, font=f) for ln in lines)
    th = line_h * len(lines)
    px, py = 36, 20
    x0, y0 = int(W / 2 - tw / 2 - px), int(y - th / 2 - py)
    x1, y1 = int(W / 2 + tw / 2 + px), int(y + th / 2 + py)
    # Bold comic drop shadow
    d.rounded_rectangle((x0 + 7, y0 + 8, x1 + 7, y1 + 8), 26, fill=(0, 0, 0, 190))
    # Dark pill body + colored border
    d.rounded_rectangle((x0, y0, x1, y1), 26, fill=(14, 14, 24, 232), outline=accent, width=6)
    ty = y0 + py
    for ln in lines:
        d.text((W // 2, ty + line_h // 2), ln, font=f, anchor="mm",
               fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
        ty += line_h


def draw_watermark(canvas: Image.Image):
    """Subtle corner @ExoticMxsic watermark only — no outro card!"""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.text((W - 44, H - 56), "@ExoticMxsic", font=FONT_WM, anchor="rb",
           fill=(255, 255, 255, 138), stroke_width=3, stroke_fill=(0, 0, 0, 125))
    canvas.alpha_composite(ov)


def draw_windows_error(canvas: Image.Image, cx: int, cy: int, w: int, h: int, title: str, msg: str, scale: float = 1.0, rot: float = 0.0):
    box = Image.new("RGBA", (w + 24, h + 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(box)
    # Shadow
    d.rectangle((14, 14, w + 14, h + 14), fill=(0, 0, 0, 185))
    # Classic Win95 grey frame
    d.rectangle((4, 4, w + 4, h + 4), fill=(212, 208, 200, 255), outline=(16, 16, 20, 255), width=5)
    # Blue/Red title bar
    d.rectangle((9, 9, w - 1, 56), fill=(195, 24, 34, 255))
    d.text((22, 32), title, font=FONT_XS, anchor="lm", fill=(255, 255, 255, 255))
    # Close button
    d.rectangle((w - 46, 15, w - 10, 50), fill=(224, 224, 224, 255), outline=(0, 0, 0, 255), width=3)
    d.text((w - 28, 32), "X", font=FONT_XS, anchor="mm", fill=(0, 0, 0, 255))
    # Red X circle icon
    d.ellipse((28, 82, 100, 154), fill=(220, 25, 32, 255), outline=(15, 10, 10, 255), width=4)
    d.line((46, 100, 82, 136), fill=(255, 255, 255, 255), width=9)
    d.line((82, 100, 46, 136), fill=(255, 255, 255, 255), width=9)
    # Message text (auto-fit width cleanly inside dialog box!)
    max_tw = w - 148
    mf = FONT_SM
    if d.textlength(msg, font=mf) > max_tw:
        mf = FONT_XS
    d.text((118, 118), msg, font=mf, anchor="lm", fill=(20, 20, 25, 255))
    # OK button
    d.rectangle((w // 2 - 72, h - 58, w // 2 + 72, h - 14), fill=(235, 232, 226, 255), outline=(15, 15, 15, 255), width=4)
    d.text((w // 2, h - 36), "OK :(", font=FONT_XS, anchor="mm", fill=(0, 0, 0, 255))

    if abs(scale - 1.0) > 0.01:
        box = box.resize((max(10, int(box.width * scale)), max(10, int(box.height * scale))), Image.BICUBIC)
    if abs(rot) > 0.2:
        box = box.rotate(rot, resample=Image.BICUBIC, expand=True)
    canvas.alpha_composite(box, (int(cx - box.width / 2), int(cy - box.height / 2)))


# ---------------------------------------------------------------------------
# Reusable Scene Backgrounds
# ---------------------------------------------------------------------------
def build_bedroom_bg(red_alert: float = 0.0) -> Image.Image:
    """Dark moody bedroom matching Modern Bhapa thick-outline flat 2D style."""
    bg = Image.new("RGBA", (W, H), (16, 18, 38, 255))
    d = ImageDraw.Draw(bg)
    # Back wall gradient stripes (subtle night depth)
    for i in range(18):
        col = (
            int(lerp(18, 28, i / 18) + red_alert * 65),
            int(lerp(22, 30, i / 18) - red_alert * 8),
            int(lerp(48, 60, i / 18) - red_alert * 25),
            255,
        )
        d.rectangle((0, i * 74, W, (i + 1) * 74), fill=col)

    # Window with moonlight glow on left
    d.rectangle((56, 190, 320, 620), fill=(12, 28, 64, 255), outline=OUTLINE, width=10)
    # Moon + stars
    d.ellipse((195, 240, 275, 320), fill=(252, 244, 190, 255))
    d.ellipse((175, 228, 245, 300), fill=(12, 28, 64, 255))
    for sx, sy in [(95, 240), (140, 310), (110, 410), (260, 390), (190, 500)]:
        d.ellipse((sx - 4, sy - 4, sx + 4, sy + 4), fill=(220, 240, 255, 230))
    # Window crossbars
    d.line((188, 190, 188, 620), fill=OUTLINE, width=10)
    d.line((56, 405, 320, 405), fill=OUTLINE, width=10)
    # Translucent moonlight shaft
    beam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(beam)
    bd.polygon([(60, 620), (320, 620), (650, 1450), (0, 1450)], fill=(90, 145, 255, 22))
    bg.alpha_composite(beam)

    # Concert Poster on right wall ("DILJIT TOUR")
    d.rounded_rectangle((685, 200, 995, 595), 14, fill=(42, 24, 72, 255), outline=OUTLINE, width=9)
    d.rounded_rectangle((708, 224, 972, 570), 8, fill=(242, 168, 42, 255))
    d.rectangle((708, 224, 972, 340), fill=(120, 26, 152, 255))
    d.text((840, 272), "LIVE TOUR", font=FONT_XS, anchor="mm", fill=(255, 235, 120, 255))
    d.text((840, 312), "SOLD OUT?", font=FONT_XS, anchor="mm", fill=(255, 100, 120, 255))
    # Silhouette mini stage icon
    d.ellipse((782, 365, 898, 480), fill=(24, 18, 36, 255))
    d.text((840, 528), "11:59 PM", font=FONT_SM, anchor="mm", fill=(22, 16, 26, 255))

    # Wall shelf
    d.rectangle((370, 340, 635, 368), fill=(72, 48, 38, 255), outline=OUTLINE, width=7)
    d.rectangle((400, 286, 465, 340), fill=(215, 75, 85, 255), outline=OUTLINE, width=6)
    d.rectangle((500, 250, 545, 340), fill=(68, 175, 195, 255), outline=OUTLINE, width=6)
    d.rectangle((552, 265, 592, 340), fill=(242, 198, 72, 255), outline=OUTLINE, width=6)

    # Floor & bed
    d.rectangle((0, 1300, W, H), fill=(22, 20, 34, 255), outline=OUTLINE, width=10)
    # Bed frame on bottom-left edge
    d.rounded_rectangle((-40, 1170, 330, 1380), 22, fill=(58, 42, 92, 255), outline=OUTLINE, width=9)
    d.rounded_rectangle((-10, 1150, 180, 1230), 24, fill=(195, 200, 225, 255), outline=OUTLINE, width=8)
    # Desk on right edge
    d.rectangle((770, 1140, 1100, 1185), fill=(78, 52, 42, 255), outline=OUTLINE, width=9)
    d.rectangle((815, 1185, 855, 1370), fill=(52, 34, 28, 255), outline=OUTLINE, width=8)
    # Baseboard
    d.line((0, 1300, W, 1300), fill=OUTLINE, width=10)
    return bg


def build_timecard_bg() -> Image.Image:
    """Retro striped sunburst vintage title card ('2 MINUTES LATER')."""
    bg = Image.new("RGBA", (W, H), (28, 174, 178, 255))
    d = ImageDraw.Draw(bg)
    cx, cy = W // 2, H // 2
    n_rays = 20
    colors = [(252, 194, 58, 255), (26, 152, 162, 255), (242, 96, 82, 255), (42, 186, 175, 255)]
    rad = 1450
    for i in range(n_rays):
        a0 = (i / n_rays) * 2 * math.pi
        a1 = ((i + 1) / n_rays) * 2 * math.pi
        pts = [(cx, cy), (cx + math.cos(a0) * rad, cy + math.sin(a0) * rad), (cx + math.cos(a1) * rad, cy + math.sin(a1) * rad)]
        d.polygon(pts, fill=colors[i % len(colors)])
    # Retro comic halftone border dots
    for y in range(40, H, 64):
        for x in (34, W - 34):
            d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=(255, 244, 200, 155))
    # Film border frame
    d.rounded_rectangle((36, 36, W - 36, H - 36), 44, outline=(255, 240, 180, 235), width=16)
    d.rounded_rectangle((58, 58, W - 58, H - 58), 32, outline=OUTLINE, width=10)
    return bg


def draw_office_chair(canvas: Image.Image, cx: float, cy: float, rot_deg: float):
    ch = Image.new("RGBA", (340, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(ch)
    # Backrest
    d.rounded_rectangle((65, 30, 245, 205), 32, fill=(44, 48, 66, 255), outline=OUTLINE, width=10)
    # Seat
    d.rounded_rectangle((70, 210, 290, 260), 22, fill=(52, 58, 78, 255), outline=OUTLINE, width=10)
    # Stem & legs
    d.rectangle((165, 260, 195, 345), fill=(95, 102, 118, 255), outline=OUTLINE, width=7)
    d.line((180, 340, 88, 378), fill=OUTLINE, width=14)
    d.line((180, 340, 272, 378), fill=OUTLINE, width=14)
    for wx in (88, 180, 272):
        d.ellipse((wx - 18, 365, wx + 18, 401), fill=(28, 28, 34, 255), outline=OUTLINE, width=5)
    rot = ch.rotate(rot_deg, resample=Image.BICUBIC, expand=True)
    canvas.alpha_composite(rot, (int(cx - rot.width / 2), int(cy - rot.height / 2)))


def draw_phone_countdown(canvas: Image.Image, cx: int, cy: int, phone_w: int, phone_h: int,
                         screen_mode: str, t: float, progress: float = 0.0):
    """Draw oversized crisp glowing smartphone held by two comic cartoon hands!"""
    pw, ph = phone_w, phone_h
    x0, y0 = cx - pw // 2, cy - ph // 2
    x1, y1 = cx + pw // 2, cy + ph // 2

    # Glow cone behind phone
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gcol = (255, 58, 72, 95) if screen_mode == "queue" else (55, 195, 255, 85)
    gd.ellipse((x0 - 150, y0 - 150, x1 + 150, y1 + 150), fill=gcol)
    glow = glow.filter(ImageFilter.GaussianBlur(58))
    canvas.alpha_composite(glow)

    d = ImageDraw.Draw(canvas)
    # Phone body
    d.rounded_rectangle((x0 - 8, y0 - 8, x1 + 8, y1 + 8), 64, fill=(14, 14, 20, 255), outline=(0, 0, 0, 255), width=10)
    # Screen
    scol = (26, 8, 14, 255) if screen_mode == "queue" else (10, 24, 48, 255)
    d.rounded_rectangle((x0 + 18, y0 + 26, x1 - 18, y1 - 26), 44, fill=scol, outline=(42, 46, 62, 255), width=4)
    # Top notch
    d.rounded_rectangle((cx - 72, y0 + 34, cx + 72, y0 + 58), 14, fill=(12, 12, 16, 255))

    if screen_mode == "countdown":
        # Progress arc ring
        rr = int(pw * 0.34)
        d.ellipse((cx - rr, cy - rr - 10, cx + rr, cy + rr - 10), outline=(42, 95, 145, 255), width=18)
        ang = int(360 * (0.28 + 0.72 * progress))
        d.arc((cx - rr, cy - rr - 10, cx + rr, cy + rr - 10), -90, -90 + ang, fill=(75, 225, 255, 255), width=20)
        d.text((cx, cy - 110), "TICKETS LIVE IN", font=FONT_XS, anchor="mm", fill=(165, 225, 255, 255))
        pulse = 1.0 + 0.08 * math.sin(t * 14)
        d.text((cx, cy - 12), "00:01", font=find_mono_font(int(104 * pulse)), anchor="mm",
               fill=(255, 248, 130, 255), stroke_width=4, stroke_fill=(0, 0, 0, 255))
        # Red flashing urgency badge
        badge_col = (255, 58, 74, 255) if int(t * 6) % 2 == 0 else (205, 36, 52, 255)
        d.rounded_rectangle((cx - 125, cy + 88, cx + 125, cy + 144), 18, fill=badge_col)
        d.text((cx, cy + 116), "DON'T REFRESH!", font=FONT_XS, anchor="mm", fill=(255, 255, 255, 255))
    elif screen_mode == "queue":
        # Flashing red header
        d.rounded_rectangle((x0 + 36, y0 + 78, x1 - 36, y0 + 150), 18, fill=(235, 34, 48, 255))
        d.text((cx, y0 + 114), "00:00  •  LIVE NOW!", font=FONT_SM, anchor="mm", fill=(255, 255, 255, 255))
        d.text((cx, cy - 115), "YOUR QUEUE NUMBER", font=FONT_XS, anchor="mm", fill=(255, 190, 190, 255))
        # Scramble before locking on #4,82,910
        if progress < 0.35:
            q_num = f"#{random.randint(1,9)},{random.randint(10,99)},{random.randint(100,999)}"
        else:
            q_num = "#4,82,910"
        d.text((cx, cy - 28), q_num, font=FONT_QUEUE, anchor="mm",
               fill=(255, 232, 72, 255), stroke_width=5, stroke_fill=(0, 0, 0, 255))
        # Stuck loading bar
        bx0, bx1, by = x0 + 55, x1 - 55, cy + 68
        d.rounded_rectangle((bx0, by, bx1, by + 34), 14, fill=(45, 22, 28, 255), outline=(255, 120, 120, 255), width=4)
        d.rounded_rectangle((bx0 + 4, by + 4, bx0 + 28, by + 30), 10, fill=(255, 68, 78, 255))
        d.text((cx, cy + 140), "EST. WAIT: 999 HOURS", font=FONT_XS, anchor="mm", fill=(255, 130, 130, 255))

    # Two comic cartoon hands gripping the sides of the phone!
    skin = (232, 162, 108, 255)
    for side in (-1, 1):
        hx = x0 - 12 if side == -1 else x1 + 12
        for fi in range(4):
            fy = cy - 30 + fi * 48
            fx0 = hx - 38 if side == -1 else hx - 20
            fx1 = hx + 20 if side == -1 else hx + 38
            d.rounded_rectangle((fx0, fy, fx1, fy + 40), 18, fill=skin, outline=OUTLINE, width=7)


def draw_smart_fridge(canvas: Image.Image, x0: int, y0: int, w: int, h: int, t: float):
    """Big shiny 2D smart fridge with a glowing queue screen on its door!"""
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), 28, fill=(214, 226, 238, 255), outline=OUTLINE, width=10)
    # Freezer split line
    d.line((x0 + 6, y0 + int(h * 0.62), x0 + w - 6, y0 + int(h * 0.62)), fill=OUTLINE, width=8)
    # Metallic handle bars
    d.rounded_rectangle((x0 + 26, y0 + 130, x0 + 48, y0 + int(h * 0.56)), 10, fill=(138, 152, 170, 255), outline=OUTLINE, width=5)
    d.rounded_rectangle((x0 + 26, y0 + int(h * 0.68), x0 + 48, y0 + int(h * 0.88)), 10, fill=(138, 152, 170, 255), outline=OUTLINE, width=5)
    # Smart tablet screen embedded on fridge door
    sx0, sy0, sx1, sy1 = x0 + 76, y0 + 70, x0 + w - 34, y0 + 330
    d.rounded_rectangle((sx0, sy0, sx1, sy1), 16, fill=(18, 28, 48, 255), outline=OUTLINE, width=7)
    flash = (255, 72, 72, 255) if int(t * 7) % 2 == 0 else (255, 220, 72, 255)
    d.text(((sx0 + sx1) // 2, sy0 + 48), "FRIDGE OS", font=FONT_XS, anchor="mm", fill=(95, 225, 255, 255))
    d.text(((sx0 + sx1) // 2, sy0 + 115), "QUEUE", font=FONT_SM, anchor="mm", fill=(255, 255, 255, 255))
    d.text(((sx0 + sx1) // 2, sy0 + 168), "#4,82,910", font=FONT_SM, anchor="mm", fill=flash)
    d.text(((sx0 + sx1) // 2, sy0 + 220), "TEMP: 4°C", font=FONT_XS, anchor="mm", fill=(160, 240, 170, 255))


def draw_laptop(canvas: Image.Image, cx: int, cy: int, t: float):
    d = ImageDraw.Draw(canvas)
    # Lid screen
    d.rounded_rectangle((cx - 175, cy - 210, cx + 175, cy), 18, fill=(24, 34, 62, 255), outline=OUTLINE, width=9)
    scol = (220, 38, 48, 255) if int(t * 8) % 2 == 0 else (255, 195, 48, 255)
    d.text((cx, cy - 150), "BOOKING SITE", font=FONT_XS, anchor="mm", fill=(180, 220, 255, 255))
    d.text((cx, cy - 92), "ERR 503", font=FONT_MD, anchor="mm", fill=scol)
    d.text((cx, cy - 42), "REFRESHING...", font=FONT_XS, anchor="mm", fill=(255, 255, 255, 255))
    # Base keyboard slab
    d.polygon([(cx - 190, cy), (cx + 190, cy), (cx + 228, cy + 44), (cx - 228, cy + 44)],
              fill=(155, 165, 182, 255), outline=OUTLINE, width=8)


def draw_ipad(canvas: Image.Image, cx: int, cy: int, t: float):
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((cx - 120, cy - 175, cx + 120, cy + 45), 24, fill=(28, 32, 46, 255), outline=OUTLINE, width=9)
    d.rounded_rectangle((cx - 102, cy - 152, cx + 102, cy + 20), 12, fill=(42, 16, 26, 255))
    d.text((cx, cy - 105), "WAITING", font=FONT_XS, anchor="mm", fill=(255, 220, 90, 255))
    d.text((cx, cy - 52), "NO SEAT!", font=FONT_SM, anchor="mm", fill=(255, 80, 90, 255))
    # Tiny spinner arc
    ang = (t * 420) % 360
    d.arc((cx - 22, cy - 20, cx + 22, cy + 24), ang, ang + 240, fill=(255, 255, 255, 255), width=7)


# ---------------------------------------------------------------------------
# THE DROP: Continuous 3-Zone 3240px-wide Side-Slide Panorama!
# Zone A (0..1080):    Stadium Stage (phone lights, spotlights, money/ticket rain)
# Zone B (1080..2160): Reseller's Giant Phone Screen (Nav + soaring price ticker)
# Zone C (2160..3240): Sold-Out Server Room (shaking smoking 2D server rack!)
# ---------------------------------------------------------------------------
def build_drop_panorama() -> Image.Image:
    PW = W * 3
    pan = Image.new("RGBA", (PW, H), (14, 10, 28, 255))
    d = ImageDraw.Draw(pan)

    # ===== ZONE A: STADIUM ARENA STAGE (0 .. 1080) =====
    for y in range(0, 1280, 32):
        u = y / 1280
        d.rectangle((0, y, W, y + 32), fill=(int(lerp(22, 68, u)), int(lerp(8, 20, u)), int(lerp(56, 108, u)), 255))
    # Overhead steel light truss
    d.rectangle((0, 110, W, 165), fill=(26, 22, 36, 255), outline=OUTLINE, width=6)
    for tx in range(30, W, 90):
        d.line((tx, 110, tx + 45, 165), fill=(72, 68, 92, 255), width=4)
        d.line((tx + 45, 110, tx, 165), fill=(72, 68, 92, 255), width=4)
    # Giant LED backdrop screen behind Diljit
    d.rounded_rectangle((110, 260, 970, 740), 28, fill=(20, 14, 42, 255), outline=(255, 205, 72, 255), width=10)
    d.rounded_rectangle((134, 284, 946, 716), 18, fill=(58, 18, 118, 255))
    # Stadium side towers / speakers
    for sx in (18, 912):
        d.rectangle((sx, 260, sx + 150, 1120), fill=(24, 20, 32, 255), outline=OUTLINE, width=8)
        for sy in (340, 520, 700, 880):
            d.ellipse((sx + 26, sy, sx + 124, sy + 98), fill=(48, 44, 62, 255), outline=OUTLINE, width=6)
            d.ellipse((sx + 54, sy + 28, sx + 96, sy + 70), fill=(20, 18, 28, 255))
    # Stage deck floor with glowing neon trim
    d.polygon([(0, 1100), (W, 1100), (W, 1280), (0, 1280)], fill=(38, 22, 68, 255), outline=OUTLINE, width=8)
    d.line((0, 1125, W, 1125), fill=(255, 212, 68, 255), width=12)
    # Crowd dark silhouettes area (bottom 1280..1920)
    d.rectangle((0, 1280, W, H), fill=(12, 8, 22, 255))
    rng = random.Random(42)
    for row_y, r_sz in [(1355, 36), (1445, 44), (1560, 54), (1700, 68), (1855, 84)]:
        for cx in range(-20, W + 40, int(r_sz * 1.45)):
            jx = cx + rng.randint(-18, 18)
            jy = row_y + rng.randint(-16, 16)
            d.ellipse((jx - r_sz, jy - r_sz, jx + r_sz, jy + r_sz), fill=(8 + (row_y % 12), 6, 18, 255))
            d.ellipse((jx - r_sz * 1.2, jy + r_sz * 0.5, jx + r_sz * 1.2, jy + r_sz * 2.1), fill=(8, 6, 18, 255))

    # ===== ZONE B: RESELLER'S GIANT PHONE SCREEN (1080 .. 2160) =====
    # Draw onto isolated canvas so diagonal lines NEVER bleed across into Zone A!
    zb = Image.new("RGBA", (W, H), (18, 36, 24, 255))
    bd = ImageDraw.Draw(zb)
    for y in range(0, H, 40):
        u = y / H
        bd.rectangle((0, y, W, y + 40), fill=(int(lerp(18, 42, u)), int(lerp(36, 16, u)), int(lerp(24, 34, u)), 255))
    # Subtle dollar pattern diagonal lines (strictly clipped to Zone B!)
    for i in range(-10, 32):
        bd.line((i * 70, 0, i * 70 - 500, H), fill=(28, 86, 52, 90), width=4)
    # Huge giant smartphone frame in background (Diljit glides straight through it!)
    px0, py0, px1, py1 = 95, 210, W - 95, 1340
    bd.rounded_rectangle((px0 - 16, py0 - 16, px1 + 16, py1 + 16), 72, fill=(14, 14, 20, 255), outline=(90, 255, 138, 255), width=10)
    bd.rounded_rectangle((px0 + 18, py0 + 26, px1 - 18, py1 - 26), 48, fill=(16, 36, 28, 255))
    bd.rounded_rectangle((W // 2 - 90, py0 + 36, W // 2 + 90, py0 + 62), 14, fill=(10, 12, 16, 255))
    # Resell App UI inside the giant phone screen (high, completely clear of Diljit!)
    bd.rounded_rectangle((px0 + 50, py0 + 96, px1 - 50, py0 + 188), 22, fill=(24, 195, 92, 255), outline=OUTLINE, width=6)
    bd.text((W // 2, py0 + 142), "VIP RESELL • LIVE", font=FONT_MD, anchor="mm", fill=(10, 20, 12, 255))
    bd.rounded_rectangle((px0 + 50, py0 + 216, px1 - 50, py0 + 408), 24, fill=(28, 52, 40, 255), outline=(120, 255, 160, 255), width=5)
    bd.text((W // 2, py0 + 268), "1x FAN PIT TICKET", font=FONT_SM, anchor="mm", fill=(210, 255, 220, 255))
    bd.text((W // 2, py0 + 345), "Rs.45,000 -> Rs.1.2L", font=FONT_MD, anchor="mm", fill=(255, 232, 68, 255))
    # Fake stonks chart green arrow line
    pts = [(px0 + 70, py1 - 260), (px0 + 220, py1 - 310), (px0 + 360, py1 - 290),
           (px0 + 500, py1 - 440), (px0 + 640, py1 - 490), (px1 - 70, py1 - 610)]
    bd.line(pts, fill=(85, 255, 130, 255), width=16)
    bd.polygon([(px1 - 70, py1 - 610), (px1 - 125, py1 - 590), (px1 - 95, py1 - 540)], fill=(85, 255, 130, 255))
    bd.rectangle((0, 1340, W, H), fill=(10, 24, 18, 255), outline=OUTLINE, width=8)
    pan.paste(zb, (W, 0))

    # ===== ZONE C: SOLD-OUT SERVER ROOM (2160 .. 3240) =====
    cx = W * 2
    for y in range(0, H, 40):
        u = y / H
        d.rectangle((cx, y, cx + W, y + 40), fill=(int(lerp(24, 48, u)), int(lerp(12, 14, u)), int(lerp(22, 18, u)), 255))
    # Hanging cables
    for hx in [cx + 120, cx + 280, cx + 820, cx + 960]:
        d.arc((hx - 140, -120, hx + 140, 320), 0, 180, fill=OUTLINE, width=14)
    # Side server racks (flanking hero center rack!)
    for rx in (cx + 28, cx + 785):
        d.rounded_rectangle((rx, 360, rx + 265, 1380), 18, fill=(36, 40, 52, 255), outline=OUTLINE, width=9)
        for sy in range(410, 1320, 76):
            d.rectangle((rx + 22, sy, rx + 243, sy + 52), fill=(22, 24, 34, 255), outline=OUTLINE, width=4)
            d.ellipse((rx + 36, sy + 16, rx + 54, sy + 34), fill=(255, 50, 55, 255))
            d.ellipse((rx + 66, sy + 16, rx + 84, sy + 34), fill=(255, 195, 45, 255))
    # Floor tiles
    d.rectangle((cx, 1340, cx + W, H), fill=(26, 18, 22, 255), outline=OUTLINE, width=10)
    for lx in range(cx, cx + W + 160, 160):
        d.line((lx, 1340, lx - 140, H), fill=(58, 32, 36, 255), width=5)

    return pan


def draw_smoking_server(canvas: Image.Image, cx: float, cy: float, t: float, beat_p: float):
    """Draw shaking overheating 2D server rack with thermometer & comic billowing smoke!"""
    jx = math.sin(t * 48) * (7 + 9 * beat_p)
    jy = math.cos(t * 42) * (5 + 6 * beat_p)
    x0, y0 = int(cx - 210 + jx), int(cy - 360 + jy)
    x1, y1 = int(cx + 210 + jx), int(cy + 360 + jy)
    d = ImageDraw.Draw(canvas)
    # Cabinet body
    d.rounded_rectangle((x0, y0, x1, y1), 26, fill=(58, 62, 76, 255), outline=OUTLINE, width=11)
    # Blinking warning beacon on top
    beacon_col = (255, 42, 48, 255) if int(t * 10) % 2 == 0 else (255, 155, 40, 255)
    d.rounded_rectangle((cx - 56 + jx, y0 - 72, cx + 56 + jx, y0 + 8), 38, fill=beacon_col, outline=OUTLINE, width=8)
    # Server bays
    for bi in range(6):
        by = y0 + 36 + bi * 104
        d.rounded_rectangle((x0 + 28, by, x1 - 28, by + 78), 10, fill=(28, 30, 40, 255), outline=OUTLINE, width=6)
        for li in range(4):
            lcol = (255, 45, 50, 255) if (bi + li + int(t * 9)) % 2 == 0 else (255, 210, 50, 255)
            d.ellipse((x0 + 48 + li * 34, by + 26, x0 + 70 + li * 34, by + 48), fill=lcol)
        # Vents
        for vx in range(x0 + 205, x1 - 45, 22):
            d.line((vx, by + 16, vx, by + 62), fill=(85, 92, 112, 255), width=6)
    # Giant SOLD OUT stamp across server
    st = Image.new("RGBA", (420, 120), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rounded_rectangle((8, 8, 412, 112), 18, fill=(220, 28, 38, 240), outline=(255, 232, 72, 255), width=8)
    sd.text((210, 60), "SOLD OUT!", font=FONT_MD, anchor="mm", fill=(255, 248, 210, 255))
    st = st.rotate(-9, resample=Image.BICUBIC, expand=True)
    canvas.alpha_composite(st, (int(cx - st.width / 2 + jx), int(cy - 180 + jy)))
    # Comic thermometer graphic ("999°C")
    tx, ty = int(x1 + 36 + jx * 0.6), int(y0 + 200)
    d.rounded_rectangle((tx - 24, ty - 140, tx + 24, ty + 60), 22, fill=(245, 245, 250, 255), outline=OUTLINE, width=7)
    d.ellipse((tx - 46, ty + 20, tx + 46, ty + 112), fill=(255, 42, 42, 255), outline=OUTLINE, width=7)
    d.rectangle((tx - 11, ty - 122, tx + 11, ty + 48), fill=(255, 42, 42, 255))
    d.text((tx, ty - 175), "999°C", font=FONT_XS, anchor="mm", fill=(255, 224, 72, 255),
           stroke_width=4, stroke_fill=(0, 0, 0, 255))
    # Billowing white/grey cartoon smoke puffs rising out of the server!
    for i in range(14):
        life = ((t * 0.85 + i * 0.14) % 1.0)
        sx = cx + math.sin(i * 2.1 + t * 3.0) * (60 + 190 * life)
        sy = y0 - 20 - life * 540
        r = int((46 + 88 * life) * (1.0 - 0.25 * life))
        al = int(245 * (1.0 - life * 0.55))
        tone = int(lerp(245, 195, life))
        d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(tone, tone, tone + 5, al), outline=(42, 42, 52, al), width=5)


def draw_ticket_and_money_rain(canvas: Image.Image, t: float, count: int = 34):
    """Animated raining golden VIP tickets + emerald cash bills in parallax!"""
    rng = random.Random(909)
    for i in range(count):
        bx = rng.uniform(30, W - 30)
        spd = rng.uniform(220, 560)
        phase = rng.uniform(0, H)
        y = (phase + t * spd) % (H + 220) - 110
        x = bx + math.sin(t * rng.uniform(2.0, 4.2) + i) * 48
        ang = math.sin(t * 2.8 + i * 1.7) * 38 + rng.uniform(-18, 18)
        is_ticket = (i % 3 == 0)
        if is_ticket:
            bill = Image.new("RGBA", (118, 60), (0, 0, 0, 0))
            bd = ImageDraw.Draw(bill)
            bd.rounded_rectangle((4, 4, 114, 56), 10, fill=(255, 206, 52, 255), outline=OUTLINE, width=5)
            bd.line((26, 4, 26, 56), fill=OUTLINE, width=3)
            bd.text((68, 30), "VIP", font=FONT_XS, anchor="mm", fill=(26, 18, 10, 255))
        else:
            bill = Image.new("RGBA", (104, 54), (0, 0, 0, 0))
            bd = ImageDraw.Draw(bill)
            bd.rounded_rectangle((4, 4, 100, 50), 8, fill=(58, 214, 104, 255), outline=OUTLINE, width=5)
            bd.ellipse((36, 12, 68, 42), fill=(32, 165, 72, 255), outline=OUTLINE, width=3)
            bd.text((52, 27), "$", font=FONT_XS, anchor="mm", fill=(255, 255, 220, 255))
        rot = bill.rotate(ang, resample=Image.BICUBIC, expand=True)
        canvas.alpha_composite(rot, (int(x - rot.width / 2), int(y - rot.height / 2)))


def draw_phone_lights_crowd(canvas: Image.Image, t: float, beat_p: float):
    """Hundreds of glowing swaying concert phone lights in the stadium crowd!"""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    rng = random.Random(101)
    palette = [(255, 248, 205), (140, 232, 255), (255, 168, 225), (255, 255, 255)]
    for i in range(175):
        lx = rng.uniform(10, W - 10)
        ly = rng.uniform(1290, 1890)
        sway = math.sin(t * 3.8 + i * 0.7) * 14
        flicker = 0.65 + 0.35 * math.sin(t * 9.0 + i * 1.9)
        r = int(rng.uniform(4, 11) * (1.0 + 0.35 * beat_p) * flicker)
        col = palette[i % len(palette)]
        d.ellipse((lx + sway - r * 2, ly - r * 2, lx + sway + r * 2, ly + r * 2), fill=(*col, 72))
        d.ellipse((lx + sway - r, ly - r, lx + sway + r, ly + r), fill=(*col, 245))
    canvas.alpha_composite(ov)


def draw_spotlights(canvas: Image.Image, t: float, beat_p: float):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    configs = [
        (160, 130, (105, 235, 255, int(68 + 55 * beat_p)), 0.45),
        (540, 130, (255, 210, 68, int(62 + 52 * beat_p)), -0.35),
        (920, 130, (255, 85, 225, int(68 + 55 * beat_p)), 0.55),
    ]
    for sx, sy, col, phase in configs:
        swing = math.sin(t * 2.2 + phase * 4.0) * 340
        pts = [(sx - 28, sy), (sx + 28, sy), (sx + swing + 250, 1380), (sx + swing - 250, 1380)]
        d.polygon(pts, fill=col)
    canvas.alpha_composite(ov)


def draw_smoke_transition(canvas: Image.Image, cover: float, t: float):
    """Stylized billowing white stage smoke clouds covering `cover` (0..1)."""
    if cover <= 0.01:
        return
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    rng = random.Random(777)
    for i in range(42):
        bx = rng.uniform(-120, W + 120)
        by = rng.uniform(-80, H + 80)
        max_r = rng.uniform(220, 380)
        # Puff grows from edges toward center
        dist_edge = abs(bx - W / 2) / (W / 2)
        delay = (1.0 - dist_edge) * 0.25
        u = clamp((cover - delay) / max(0.05, 1.0 - delay))
        r = int(max_r * ease_out_cubic(u))
        if r > 8:
            tone = int(rng.uniform(232, 255))
            al = int(255 * clamp(u * 1.4))
            d.ellipse((bx - r, by - r, bx + r, by + r), fill=(tone, tone, min(255, tone + 4), al))
    canvas.alpha_composite(ov)


def draw_loading_wheel(canvas: Image.Image, cx: int, cy: int, radius: int, t: float, alpha: float = 1.0):
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    # Soft feathered glow behind spinner (no hard disk edge!)
    glow_r = int(radius * 1.45)
    gd.ellipse((cx - glow_r, cy - glow_r, cx + glow_r, cy + glow_r), fill=(70, 200, 255, int(115 * alpha)))
    glow = glow.filter(ImageFilter.GaussianBlur(54))
    canvas.alpha_composite(glow)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # Crisp 12-spoke modern white iOS/web loading wheel
    base_ang = t * 6.8
    for i in range(12):
        a = base_ang + i * (2 * math.pi / 12)
        fade = 0.22 + 0.78 * (i / 11.0)
        x0 = cx + math.cos(a) * (radius * 0.48)
        y0 = cy + math.sin(a) * (radius * 0.48)
        x1 = cx + math.cos(a) * radius
        y1 = cy + math.sin(a) * radius
        d.line((x0, y0, x1, y1), fill=(255, 255, 255, int(255 * fade * alpha)), width=max(8, radius // 8))
        # Round caps
        cr = max(4, radius // 16)
        d.ellipse((x0 - cr, y0 - cr, x0 + cr, y0 + cr), fill=(255, 255, 255, int(255 * fade * alpha)))
        d.ellipse((x1 - cr, y1 - cr, x1 + cr, y1 + cr), fill=(255, 255, 255, int(255 * fade * alpha)))
    canvas.alpha_composite(ov)


# ---------------------------------------------------------------------------
# Main Frame Renderer (Exact 32.0s Timeline)
# ---------------------------------------------------------------------------
class Renderer:
    def __init__(self, meta: dict):
        self.meta = meta
        self.cast = Cast()
        self.bpm = float(meta.get("bpm", 130.0))
        self.error_times = meta.get("error_times", [3.55, 4.95, 6.25, 7.60, 9.15])
        self.bg_bedroom = build_bedroom_bg(0.0)
        self.bg_bedroom_red = build_bedroom_bg(1.0)
        self.bg_timecard = build_timecard_bg()
        self.drop_pan = build_drop_panorama()

    def render_hook(self, t: float) -> Image.Image:
        """[0:00 - 0:03] Dark bedroom, Gurinder holding glowing phone showing 00:01!"""
        c = self.bg_bedroom.copy()
        # Heartbeat pulse zoom matching audio thumps
        hb_times = [0.02, 0.72, 1.42, 2.08, 2.66]
        hb_p = sum(math.exp(-((t - ht) * 10) ** 2) for ht in hb_times if t >= ht - 0.05)
        gur = self.cast.get("gurinder")
        trem = math.sin(t * 36) * 2.5
        talk_v = line_rms_at(self.meta, "vo_hook", t)
        img_g = gur.pose(breath=5 * math.sin(t * 3.5), blink=(1.3 < t < 1.42),
                         tilt=clamp(trem * 0.6, -4, 4), talk=talk_v)
        # Position Gurinder centered behind the giant glowing phone
        place_puppet(c, gur, img_g, W // 2 + trem, 1440, 1080 + int(hb_p * 26))

        # Big glowing phone held with BOTH hands in foreground showing 00:01
        pw, ph = 420, 620
        py = 1135 + int(math.sin(t * 4) * 5) - int(hb_p * 12)
        draw_phone_countdown(c, W // 2, py, pw, ph, "countdown", t, progress=t / 3.0)

        # Rapid tiny keyboard/tap sparks flying near phone bottom
        if int(t * 12) % 2 == 0:
            d = ImageDraw.Draw(c)
            for si in range(3):
                sx = W // 2 + random.randint(-195, 195)
                sy = py + random.randint(170, 290)
                d.text((sx, sy), "TAP!", font=FONT_XS, anchor="mm", fill=(120, 235, 255, 210))

        # Heartbeat zoom punch
        if hb_p > 0.08:
            z = 1.0 + 0.045 * hb_p
            nw, nh = int(W / z), int(H / z)
            x0, y0 = (W - nw) // 2, (H - nh) // 2
            c = c.crop((x0, y0, x0 + nw, y0 + nh)).resize((W, H), Image.BILINEAR)

        # Subtle vignette
        draw_caption_pill(c, "...aur bas ek second late hote hi website...", 255, accent=(75, 225, 255, 255))
        return c

    def render_queue_shock(self, t: float) -> Image.Image:
        """[0:03 - 0:05.2] 00:00 -> Queue #4,82,910 flash -> Gurinder flips backward off chair!"""
        u = clamp((t - 3.0) / 2.2)
        c = Image.blend(self.bg_bedroom, self.bg_bedroom_red, min(1.0, u * 1.4))

        # Dramatic comic speed lines
        if u > 0.12:
            d = ImageDraw.Draw(c)
            for i in range(18):
                ang = (i / 18) * 2 * math.pi + u * 0.6
                d.line((W // 2 + math.cos(ang) * 240, 820 + math.sin(ang) * 240,
                        W // 2 + math.cos(ang) * 1150, 820 + math.sin(ang) * 1150),
                       fill=(255, 235, 110, 120), width=6)

        # Chair tumbling off-balance behind him
        fall_u = ease_out_cubic(clamp((t - 3.25) / 1.1))
        draw_office_chair(c, W // 2 - 220 - fall_u * 130, 1220 + fall_u * 190, -fall_u * 78)

        # Gurinder flying backward in total shock!
        gur = self.cast.get("gurinder")
        img_g = gur.pose(hl=(-0.035, -0.035), hr=(0.035, -0.035), tilt=-8, talk=0.95)
        gx = W // 2 + fall_u * 115
        gy = 1420 - math.sin(fall_u * math.pi) * 210 + fall_u * 165
        place_puppet(c, gur, img_g, gx, gy, 920, rot_deg=-fall_u * 52)

        # Big flashing Queue #4,82,910 phone popup dominating upper center (leaving shocked face clear!)
        p_scale = max(0.55, ease_out_back(clamp((t - 3.0) / 0.25)))
        draw_phone_countdown(c, W // 2, 650, int(475 * p_scale), int(565 * p_scale), "queue", t, progress=u)

        # First Windows error slams in at 3.55s!
        if t >= self.error_times[0]:
            eu = max(0.18, ease_out_back(clamp((t - self.error_times[0]) / 0.2)))
            draw_windows_error(c, 540, 1490, 620, 225, "CRITICAL ERROR 500", "Too many Punjabi fans!", scale=eu, rot=-3)

        # Red shock strobe flash right at 3.0s
        if t < 3.22:
            fl = Image.new("RGBA", (W, H), (255, 65, 72, int(210 * (1 - (t - 3.0) / 0.22))))
            c.alpha_composite(fl)

        # Big impact shake!
        sh = 28 * (1.0 - u * 0.65)
        out = Image.new("RGBA", (W, H), (18, 10, 18, 255))
        out.paste(c, (int(random.uniform(-sh, sh)), int(random.uniform(-sh, sh))))
        draw_caption_pill(out, "QUEUE #4,82,910!!", 215, accent=(255, 64, 76, 255), font=FONT_MD)
        return out

    def render_chaos(self, t: float) -> Image.Image:
        """[0:05.2 - 0:11.0] 3 friends panicking on Laptop, iPad & Smart Fridge + 5x Windows errors!"""
        u = clamp((t - 5.2) / 5.8)
        alarm = 0.5 + 0.5 * math.sin(t * 14)
        c = Image.blend(self.bg_bedroom, self.bg_bedroom_red, 0.45 + 0.4 * alarm)

        # Comic panic lines
        d = ImageDraw.Draw(c)
        for i in range(14):
            a = (i / 14) * 2 * math.pi + t * 0.8
            d.line((W // 2 + math.cos(a) * 380, 960 + math.sin(a) * 380,
                    W // 2 + math.cos(a) * 1200, 960 + math.sin(a) * 1200),
                   fill=(255, 85, 75, int(65 + 45 * alarm)), width=5)

        # Background smart fridge on the right side!
        draw_smart_fridge(c, 675, 620, 360, 740, t)

        # Dost 3 (Dhanda) yelling arms up beside/behind the smart fridge!
        dh = self.cast.get("dhanda")
        img_dh = dh.pose(breath=7 * math.sin(t * 11), tilt=7 * math.sin(t * 13), talk=0.8)
        place_puppet(c, dh, img_dh, 820, 1460, 560)

        # Dost 1 (Karan) hunched behind glowing laptop (left side) — speaks 5.35..7.6!
        k_talk = line_rms_at(self.meta, "dost1", t)
        kar = self.cast.get("karan")
        img_k = kar.pose(breath=6 * math.sin(t * 9), blink=t % 2.4 < 0.12,
                         tilt=6 * math.sin(t * 10), talk=k_talk)
        place_puppet(c, kar, img_k, 235, 1390, 610)
        draw_laptop(c, 255, 1395, t)

        # Dost 2 (Maisa) panicking with iPad (center foreground) — speaks 7.75..10.3!
        m_talk = line_rms_at(self.meta, "dost2", t)
        mai = self.cast.get("maisa")
        img_m = mai.pose(breath=6 * math.sin(t * 10 + 1), blink=t % 2.9 < 0.12,
                         tilt=-6 * math.sin(t * 12), talk=m_talk)
        place_puppet(c, mai, img_m, 535, 1620, 660)
        draw_ipad(c, 535, 1555, t)

        # 5x cascading Windows Error dialogs synced to audio error blasts (framed cleanly above friends & fridge!)
        errs = [
            (280, 425, 495, 190, "ERROR 500", "Page Refresh Fail!", -5),
            (750, 405, 490, 185, "CAPTCHA ERROR", "Select all Turbans!", 4),
            (295, 625, 505, 190, "PAYMENT FAIL", "Try again in 2029", 3),
            (545, 520, 560, 205, "QUEUE DROPPED", "Back to #9,99,999", -3),
            (375, 815, 555, 205, "FATAL CRASH!!", "SERVER IS ON FIRE!", 2),
        ]
        for idx, te in enumerate(self.error_times):
            if t >= te:
                eu = max(0.18, ease_out_back(clamp((t - te) / 0.18)))
                ex, ey, ew, eh, et, em, er = errs[idx]
                draw_windows_error(c, ex, ey, ew, eh, et, em, scale=eu, rot=er)

        # Active dialogue captions
        if 5.25 <= t < 7.65:
            draw_caption_pill(c, 'Dost 1: "Bhai mera page refresh hua!"', 220, accent=(255, 224, 66, 255))
        elif 7.65 <= t < 11.0:
            draw_caption_pill(c, 'Dost 2: "Chup reh, server phat jayega!"', 220, accent=(255, 92, 92, 255))

        # Rising chaos camera shake
        sh = 10 + 18 * u
        out = Image.new("RGBA", (W, H), (22, 8, 12, 255))
        out.paste(c, (int(random.uniform(-sh, sh)), int(random.uniform(-sh, sh))))
        return out

    def render_timecard(self, t: float) -> Image.Image:
        """[0:11.0 - 0:14.0] Retro SpongeBob-style time-card gag: '2 MINUTES LATER'."""
        u = clamp((t - 11.0) / 3.0)
        c = self.bg_timecard.copy()
        # Subtle slow retro punch-in + wobble
        pop = ease_out_back(clamp((t - 11.0) / 0.28))
        sc = lerp(0.75, 1.0, pop) + u * 0.06
        wob = math.sin(t * 7.0) * 1.4

        txt_layer = Image.new("RGBA", (980, 560), (0, 0, 0, 0))
        td = ImageDraw.Draw(txt_layer)
        # Drop shadow + chunky yellow/white retro lettering
        td.text((498, 178), "2", font=find_font(215), anchor="mm", fill=(20, 12, 16, 255))
        td.text((490, 170), "2", font=find_font(215), anchor="mm",
                fill=(255, 240, 82, 255), stroke_width=14, stroke_fill=OUTLINE)
        td.text((498, 358), "MINUTES", font=FONT_XXL, anchor="mm", fill=(20, 12, 16, 255))
        td.text((490, 350), "MINUTES", font=FONT_XXL, anchor="mm",
                fill=(255, 255, 255, 255), stroke_width=12, stroke_fill=OUTLINE)
        td.text((498, 488), "LATER...", font=FONT_XL, anchor="mm", fill=(20, 12, 16, 255))
        td.text((490, 480), "LATER...", font=FONT_XL, anchor="mm",
                fill=(255, 224, 66, 255), stroke_width=11, stroke_fill=OUTLINE)
        txt_r = txt_layer.resize((int(txt_layer.width * sc), int(txt_layer.height * sc)), Image.BICUBIC)
        txt_r = txt_r.rotate(wob, resample=Image.BICUBIC, expand=True)
        c.alpha_composite(txt_r, (int(W / 2 - txt_r.width / 2), int(H / 2 - txt_r.height / 2)))

        # Tiny spinning vinyl record accent in corner
        vx, vy, vr = 195, 220, 74
        vd = ImageDraw.Draw(c)
        vd.ellipse((vx - vr, vy - vr, vx + vr, vy + vr), fill=(20, 20, 24, 255), outline=OUTLINE, width=8)
        vd.ellipse((vx - 44, vy - 44, vx + 44, vy + 44), outline=(72, 72, 86, 255), width=3)
        vd.ellipse((vx - 26, vy - 26, vx + 26, vy + 26), fill=(255, 198, 48, 255), outline=OUTLINE, width=4)
        vd.ellipse((vx - 7, vy - 7, vx + 7, vy + 7), fill=(20, 20, 24, 255))
        # Record scratch freeze flash at start
        if t < 11.15:
            c.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - (t - 11.0) / 0.15)))))
        return c

    def render_drop(self, t: float) -> Image.Image:
        """[0:14.0 - 0:28.0] Bass-synced ONE continuous side-slide panorama:
        Stadium Stage -> Reseller's Phone Screen -> Smoking Sold-Out Server Room!
        """
        bp = beat_pulse(t, self.bpm, 14.0)

        # Compute continuous horizontal camera X across the 3240px panorama!
        if t < 18.4:
            cam_x = 0.0
        elif t < 19.6:
            cam_x = lerp(0.0, float(W), ease_in_out_cubic((t - 18.4) / 1.2))
        elif t < 23.0:
            cam_x = float(W)
        elif t < 24.2:
            cam_x = lerp(float(W), float(W * 2), ease_in_out_cubic((t - 23.0) / 1.2))
        else:
            cam_x = float(W * 2)

        # Slight bass shake on horizontal beat kicks
        cam_ix = int(clamp(cam_x, 0, W * 2))
        c = self.drop_pan.crop((cam_ix, 0, cam_ix + W, H)).copy()

        # Draw dynamic per-zone elements relative to cam_x!
        d = ImageDraw.Draw(c)

        # ---- Zone A live stadium effects (visible when cam_x < 1080) ----
        if cam_x < W:
            off_a = -cam_x
            # LED backdrop pulsing text (positioned high cleanly above Diljit's turban!)
            led_col = (255, 232, 72, 255) if bp > 0.35 else (255, 110, 225, 255)
            d.text((int(off_a + 540), 395), "DILJIT LIVE", font=FONT_XL, anchor="mm",
                   fill=led_col, stroke_width=6, stroke_fill=OUTLINE)
            d.text((int(off_a + 540), 495), "STADIUM TOUR", font=FONT_MD, anchor="mm",
                   fill=(120, 240, 255, 255), stroke_width=4, stroke_fill=OUTLINE)
            # Sweeping concert spotlights
            draw_spotlights(c, t, bp)
            # Glowing crowd phone lights swaying
            draw_phone_lights_crowd(c, t, bp)

        # ---- Zone B live reseller effects (visible around W) ----
        if 150 < cam_x < W * 2 - 150:
            off_b = W - cam_x
            # Shady Reseller (Nav in shades + XO chain!) standing clean on right side
            nav = self.cast.get("nav")
            img_n = nav.pose(breath=5 * math.sin(t * 7), tilt=6 * math.sin(t * 4.5 + 1), talk=0.0)
            place_puppet(c, nav, img_n, off_b + 815, 1785, 760 + int(bp * 24))
            # Bouncing 10X PRICE! stamp (cleanly left side above floor!)
            if t > 20.1:
                su = max(0.20, ease_out_back(clamp((t - 20.1) / 0.25)))
                st = Image.new("RGBA", (360, 126), (0, 0, 0, 0))
                sd = ImageDraw.Draw(st)
                sd.rounded_rectangle((8, 8, 352, 118), 20, fill=(235, 34, 48, 245), outline=(255, 232, 72, 255), width=8)
                sd.text((180, 63), "10X PRICE!", font=FONT_MD, anchor="mm", fill=(255, 255, 255, 255))
                st = st.resize((max(12, int(360 * su)), max(12, int(126 * su))), Image.BICUBIC).rotate(-10, expand=True)
                c.alpha_composite(st, (int(off_b + 295 - st.width / 2), int(1515 - st.height / 2)))

        # ---- Zone C live smoking server effects (visible when cam_x > W) ----
        if cam_x > W * 1.15:
            off_c = W * 2 - cam_x
            draw_smoking_server(c, off_c + 540, 880, t, bp)
            # Red emergency strobe overlay on beat!
            if bp > 0.25:
                c.alpha_composite(Image.new("RGBA", (W, H), (255, 30, 42, int(68 * bp))))

        # ---- Raining golden VIP tickets & cash bills across the entire drop! ----
        draw_ticket_and_money_rain(c, t, count=30)

        # ---- HERO 2D DILJIT (cool shades, chill cross-legged vibe, smooth slide!) ----
        dil = self.cast.get("diljit")
        entry_u = ease_out_back(clamp((t - 14.0) / 0.65), s=1.2)
        if t < 18.4:
            dx, dy_foot, d_h = lerp(-360, 540, entry_u), 1370, 680
        elif t < 19.6:
            su = ease_in_out_cubic((t - 18.4) / 1.2)
            dx, dy_foot, d_h = lerp(540, 345, su), lerp(1370, 1340, su), lerp(680, 585, su)
        elif t < 23.0:
            dx, dy_foot, d_h = 345, 1340, 585
        elif t < 24.2:
            su = ease_in_out_cubic((t - 23.0) / 1.2)
            dx, dy_foot, d_h = lerp(345, 540, su), lerp(1340, 1665, su), lerp(585, 560, su)
        elif t < 26.5:
            dx, dy_foot, d_h = 540, 1665, 560
        else:
            dx, dy_foot, d_h = lerp(540, 1320, ease_in_out_cubic((t - 26.5) / 1.5)), 1665, 560

        bob_y = math.sin(t * 2 * math.pi * (self.bpm / 60.0) * 0.5) * 22 - bp * 28
        aura_cy = dy_foot - d_h * 0.44 + bob_y
        aura_r = int(d_h * 0.44 + 48 * bp)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.ellipse((dx - aura_r, aura_cy - aura_r, dx + aura_r, aura_cy + aura_r),
                   outline=(255, 224, 68, int(195 * (0.4 + 0.6 * bp))), width=12)
        od.ellipse((dx - int(aura_r * 0.8), aura_cy - int(aura_r * 0.8),
                    dx + int(aura_r * 0.8), aura_cy + int(aura_r * 0.8)),
                   fill=(255, 200, 50, int(30 + 44 * bp)))
        c.alpha_composite(ov)

        img_dil = dil.pose(
            breath=6 * math.sin(t * 6),
            tilt=6.5 * math.sin(t * math.pi * (self.bpm / 60.0) * 0.5),
            nod=4 * bp,
            talk=0.0,
        )
        slide_tilt = -8.0 if (18.4 < t < 19.6 or 23.0 < t < 24.2) else 0.0
        place_puppet(c, dil, img_dil, dx, dy_foot + bob_y, d_h + int(bp * 24), rot_deg=slide_tilt)

        # Bass-reactive camera zoom pump on every beat!
        if bp > 0.05:
            z = 1.0 + 0.052 * bp
            nw, nh = int(W / z), int(H / z)
            x0, y0 = (W - nw) // 2, (H - nh) // 2
            c = c.crop((x0, y0, x0 + nw, y0 + nh)).resize((W, H), Image.BILINEAR)

        # Initial 3D horizontal card-flip reveal at 14.0 .. 14.35!
        if t < 14.35:
            fu = ease_out_cubic((t - 14.0) / 0.35)
            prev = self.render_timecard(13.99)
            if fu < 0.5:
                k = max(0.04, 1.0 - fu * 2.0)
                base = Image.new("RGBA", (W, H), (14, 10, 26, 255))
                sq = prev.resize((max(8, int(W * k)), H), Image.BILINEAR)
                base.paste(sq, ((W - sq.width) // 2, 0))
                return base
            else:
                k = max(0.04, (fu - 0.5) * 2.0)
                base = Image.new("RGBA", (W, H), (14, 10, 26, 255))
                sq = c.resize((max(8, int(W * k)), H), Image.BILINEAR)
                base.paste(sq, ((W - sq.width) // 2, 0))
                return base

        # Initial bright beat drop flash
        if t < 14.55:
            fl = Image.new("RGBA", (W, H), (255, 244, 180, int(190 * (1 - (t - 14.35) / 0.2))))
            if t >= 14.35:
                c.alpha_composite(fl)

        return c

    def render_loop_exit(self, t: float) -> Image.Image:
        """[0:28.0 - 0:32.0] Stage smoke -> spinning white loading wheel -> match-cut directly into 0:00 phone!"""
        u = clamp((t - 28.0) / 4.0)
        # First 0.9s: thick stage smoke sweeps over end of server room
        if u < 0.28:
            c = self.render_drop(27.99)
            smoke_cov = ease_out_cubic(u / 0.26)
            draw_smoke_transition(c, smoke_cov, t)
        elif u < 0.72:
            # Pure dark night smoke backdrop with crisp glowing white loading wheel centered!
            c = Image.new("RGBA", (W, H), (12, 20, 42, 255))
            # Soft drifting smoke wisps
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            for i in range(8):
                sx = W / 2 + math.sin(t * 0.9 + i * 1.4) * 320
                sy = H / 2 + math.cos(t * 0.7 + i * 1.9) * 520
                od.ellipse((sx - 340, sy - 340, sx + 340, sy + 340), fill=(195, 210, 238, 34))
            c.alpha_composite(ov.filter(ImageFilter.GaussianBlur(48)))
            draw_loading_wheel(c, W // 2, 1080, 128, t, alpha=1.0)
            draw_caption_pill(c, "...isliye fan ne socha tha ki is baar pakka ticket mil jayega...", 265,
                              accent=(75, 225, 255, 255))
        else:
            # Seamless match-cut dissolve DIRECTLY into the exact frame 0 dark bedroom phone hook!
            mu = ease_in_out_cubic((u - 0.72) / 0.28)
            wheel_bg = Image.new("RGBA", (W, H), (12, 20, 42, 255))
            draw_loading_wheel(wheel_bg, W // 2, 1080, 128, t, alpha=1.0 - mu * 0.6)
            hook_f0 = self.render_hook(0.0)
            c = Image.blend(wheel_bg, hook_f0, mu)
            if mu < 0.85:
                draw_caption_pill(c, "...isliye fan ne socha tha ki is baar pakka ticket mil jayega...", 265,
                                  accent=(75, 225, 255, 255))
        return c

    def frame(self, t: float) -> Image.Image:
        if t < 3.0:
            c = self.render_hook(t)
        elif t < 5.2:
            c = self.render_queue_shock(t)
        elif t < 11.0:
            c = self.render_chaos(t)
        elif t < 14.0:
            c = self.render_timecard(t)
        elif t < 28.0:
            c = self.render_drop(t)
        else:
            c = self.render_loop_exit(t)
        draw_watermark(c)
        return c.convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--start-frame", type=int, default=0)
    ap.add_argument("--end-frame", type=int, default=-1)
    ap.add_argument("--fps", type=int, default=30)
    args = ap.parse_args()

    meta = json.load(open(args.meta, "r", encoding="utf-8"))
    total_frames = int(round(float(meta["duration"]) * args.fps))
    f0 = max(0, args.start_frame)
    f1 = total_frames if args.end_frame < 0 else min(total_frames, args.end_frame)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)

    print(f"[RENDER] frames [{f0}..{f1}) / {total_frames} @ {W}x{H} {args.fps}fps -> {args.out}", flush=True)
    renderer = Renderer(meta)

    proc = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(args.fps),
        "-i", "-",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-an",
        args.out,
    ], stdin=subprocess.PIPE)

    for idx in range(f0, f1):
        random.seed(idx * 31 + 7)
        t = idx / args.fps
        img = renderer.frame(t)
        proc.stdin.write(img.tobytes())
        if (idx - f0) % 24 == 0:
            print(f"  frame {idx}/{f1 - 1} (t={t:.2f}s)", flush=True)

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg exited with code {rc}")
    print(f"[DONE] shard written: {args.out} ({f1 - f0} frames)", flush=True)


if __name__ == "__main__":
    main()
