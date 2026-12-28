"""Real-Photo-First Documentary Motion Renderer (24fps, sub-pixel bicubic Ken Burns, ZERO captions!).

Replaces plain text/wood slides with REAL historical photos EVERYWHERE outside the studio!
Wood `chapter_title` card is used ONLY for beat 1 (chapter opening).

Supported styles:
  - ken_burns_photo : Full-bleed real photo + smooth sub-pixel bicubic zoom/pan + minimal corner tag
  - polaroid        : Real photo inside pinned Polaroid over blurred real photo backdrop + date stamp
  - red_circle      : Real photo zoomed smoothly with animated crimson callout circle + label
  - photo_stat      : Blurred darkened real photo backdrop + AUTO-FIT stat comparison (zero overflow!)
  - photo_highlight : 08 Cream Graph dossier card WITH real evidence photo thumbnail + highlight sweep + stamp
  - photo_quote     : Blurred darkened real photo backdrop + word-by-word editorial quote reveal
  - photo_timeline  : Blurred darkened real photo backdrop + animated glowing timeline
  - chapter_title   : Deep-wood CC0 tactile title card (USE FOR CHAPTER OPENING ONLY!)
"""
import argparse
import json
import math
import os
import random
import subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def ease_out_cubic(t):
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def ease_out_back(t):
    t = clamp(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def ease_in_out(t):
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def load_font(size: int, bold: bool = False):
    paths = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold
        else ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for fp in paths:
        if os.path.isfile(fp):
            return ImageFont.truetype(fp, max(10, int(size)))
    return ImageFont.load_default()


def fit_font(text: str, max_width: int, start_size: int, bold: bool = True, min_size: int = 20):
    sz = int(start_size)
    while sz > min_size:
        f = load_font(sz, bold)
        bb = f.getbbox(str(text))
        if (bb[2] - bb[0]) <= max_width:
            return f
        sz -= 2
    return load_font(min_size, bold)


def wrap_lines(text: str, max_chars: int):
    words = str(text).split()
    lines, cur = [], ""
    for w in words:
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= max_chars:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def cover_fit(im: Image.Image, tw: int, th: int) -> Image.Image:
    sw, sh = im.size
    sr, tr = sw / max(1, sh), tw / max(1, th)
    if sr > tr:
        nw = int(sh * tr)
        left = (sw - nw) // 2
        im = im.crop((left, 0, left + nw, sh))
    else:
        nh = int(sw / tr)
        top = int((sh - nh) * 0.35)  # bias slightly upward to preserve human faces/heads!
        top = max(0, min(sh - nh, top))
        im = im.crop((0, top, sw, top + nh))
    return im.resize((tw, th), Image.Resampling.LANCZOS)


def ken_burns_crop(src: Image.Image, W: int, H: int, u: float, mode: str) -> Image.Image:
    """TRUE floating-point sub-pixel BICUBIC Ken Burns motion on a high-res real photo!"""
    sw, sh = src.size
    # Compute base max aspect-matched box keeping faces/subjects nicely framed
    tr = W / H
    if sw / sh > tr:
        bw, bh = sh * tr, float(sh)
        bx = (sw - bw) * 0.5
        by = 0.0
    else:
        bw, bh = float(sw), sw / tr
        bx = 0.0
        by = (sh - bh) * 0.32

    eu = ease_in_out(u)
    if mode == "zoom_out":
        z = 1.15 - 0.13 * eu
        fx, fy = 0.5, 0.45
    elif mode == "pan_right":
        z = 1.13
        fx, fy = 0.30 + 0.40 * eu, 0.45
    elif mode == "pan_left":
        z = 1.13
        fx, fy = 0.70 - 0.40 * eu, 0.45
    elif mode == "pan_up":
        z = 1.13
        fx, fy = 0.50, 0.65 - 0.35 * eu
    else:  # zoom_in
        z = 1.02 + 0.13 * eu
        fx, fy = 0.50, 0.42

    cw = bw / z
    ch = bh / z
    x0 = bx + (bw - cw) * fx
    y0 = by + (bh - ch) * fy
    x0 = max(0.0, min(sw - cw, x0))
    y0 = max(0.0, min(sh - ch, y0))
    return src.transform((W, H), Image.Transform.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.Resampling.BICUBIC)


def make_vignette_mask(W: int, H: int) -> Image.Image:
    cx, cy = W * 0.5, H * 0.48
    mask = Image.new("L", (W // 4, H // 4), 0)
    px = mask.load()
    mw, mh = mask.size
    for y in range(mh):
        for x in range(mw):
            nx = (x * 4 - cx) / (W * 0.64)
            ny = (y * 4 - cy) / (H * 0.64)
            d = math.sqrt(nx * nx + ny * ny)
            px[x, y] = int(clamp(1.0 - (d - 0.45) * 0.72, 0.30, 1.0) * 255)
    return mask.resize((W, H), Image.Resampling.BILINEAR)


def load_bg_asset(fname: str, W: int, H: int, fallback_rgb=(42, 32, 26)) -> Image.Image:
    for d in ("assets/creator_backgrounds", "assets/backgrounds"):
        p = os.path.join(d, fname)
        if os.path.isfile(p):
            return cover_fit(Image.open(p).convert("RGB"), W, H)
    return Image.new("RGB", (W, H), fallback_rgb)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--spec", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--res-x", type=int, default=1280)
    p.add_argument("--res-y", type=int, default=720)
    p.add_argument("--fps", type=int, default=24)
    args = p.parse_args()

    spec = json.load(open(args.spec, encoding="utf-8"))
    style = spec.get("style", "ken_burns_photo")
    dur = max(0.8, float(spec.get("duration", 6.0)))
    W, H, fps = args.res_x, args.res_y, args.fps
    sx, sy = W / 1920.0, H / 1080.0
    sf = min(sx, sy)

    img_p = spec.get("image")
    photo = Image.open(img_p).convert("RGB") if (img_p and os.path.isfile(img_p)) else None
    motion = spec.get("motion", "zoom_in")

    # Pre-build darkened blurred real photo backdrop (for photo_stat, photo_quote, photo_timeline, polaroid!)
    dark_full = Image.new("RGB", (W, H), (10, 10, 12))
    vig_mask = make_vignette_mask(W, H)
    rng = random.Random(hash(spec.get("title", spec.get("label", style))) & 0xFFFF)
    motes = [(rng.random(), rng.random(), rng.uniform(0.9, 2.3), rng.uniform(-0.008, 0.008), rng.uniform(-0.015, -0.004), rng.randint(20, 62)) for _ in range(28)]

    if photo is not None:
        photo_blur_dark = Image.blend(
            cover_fit(photo, W, H).filter(ImageFilter.GaussianBlur(int(20 * sf))),
            Image.new("RGB", (W, H), (16, 15, 14)),
            0.58,
        )
    else:
        photo_blur_dark = Image.blend(load_bg_asset("bg_deep_wood.jpg", W, H), dark_full, 0.35)

    # Pre-build Polaroid card sprite if needed
    pol_sprite = None
    if style == "polaroid" and photo is not None:
        pw, ph = int(790 * sx), int(710 * sy)
        card = Image.new("RGBA", (pw, ph), (240, 234, 220, 255))
        dc = ImageDraw.Draw(card)
        dc.rectangle((0, 0, pw - 1, ph - 1), outline=(170, 158, 138, 255), width=max(2, int(4 * sf)))
        iw, ih = pw - int(60 * sx), ph - int(166 * sy)
        card.paste(cover_fit(photo, iw, ih), (int(30 * sx), int(30 * sy)))
        pol_sprite = card

    # Pre-build photo_highlight mini evidence thumbnail if present
    hl_thumb = None
    if style == "photo_highlight" and photo is not None:
        tw, th = int(340 * sx), int(400 * sy)
        hl_thumb = Image.new("RGBA", (tw + 14, th + 14), (248, 244, 234, 255))
        dth = ImageDraw.Draw(hl_thumb)
        dth.rectangle((0, 0, tw + 13, th + 13), outline=(168, 154, 134, 255), width=2)
        hl_thumb.paste(cover_fit(photo, tw, th), (7, 7))

    # Pre-build newsprint / cream graph / deep wood bgs
    cream_bg = load_bg_asset("bg_cream_graph.jpg", W, H, (236, 230, 214))
    wood_bg = Image.blend(load_bg_asset("bg_deep_wood.jpg", W, H), dark_full, 0.32)
    newsprint_bg = load_bg_asset("bg_newsprint.jpg", W, H, (220, 210, 192))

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

    for fi in range(n_frames):
        t = fi / fps
        u = fi / max(1, n_frames - 1)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        if style == "chapter_title":
            base = wood_bg.copy()
            kicker = str(spec.get("kicker", "RELATEFILES")).upper()
            title = str(spec.get("title", "CHAPTER")).upper()
            sub = str(spec.get("subtitle", ""))
            ka = int(255 * ease_out_cubic(t / 0.45))
            ta = int(255 * ease_out_cubic((t - 0.12) / 0.55))
            sa = int(255 * ease_out_cubic((t - 0.42) / 0.55))
            d.text((W // 2, int(H * 0.36)), kicker, fill=(238, 170, 68, ka), font=fit_font(kicker, int(W * 0.8), 32 * sf, True), anchor="mm")
            lw = int(190 * sx * ease_out_cubic((t - 0.08) / 0.45))
            d.rectangle((W // 2 - lw, int(H * 0.415), W // 2 + lw, int(H * 0.415) + max(3, int(5 * sy))), fill=(216, 62, 46, ka))
            tlines = wrap_lines(title, 26)
            for li, ln in enumerate(tlines[:2]):
                d.text((W // 2, int(H * 0.50 + li * 82 * sy)), ln, fill=(248, 245, 238, ta), font=fit_font(ln, int(W * 0.86), 80 * sf, True), anchor="mm")
            if sub:
                d.text((W // 2, int(H * 0.67)), sub, fill=(214, 210, 198, sa), font=fit_font(sub, int(W * 0.82), 30 * sf, False), anchor="mm")

        elif style == "ken_burns_photo" and photo is not None:
            # Subtle warm archival contrast + floating-point Ken Burns!
            base = ken_burns_crop(photo, W, H, u, motion)
            # Soft bottom-left scrim ONLY when corner badge exists (NO subtitles!)
            tag = str(spec.get("tag", "")).upper()
            subtag = str(spec.get("subtag", "")).upper()
            if tag:
                ba = int(235 * ease_out_cubic(t / 0.45))
                x_pad, y_pos = int(58 * sx), int(H - 118 * sy)
                tf = fit_font(tag, int(W * 0.52), 30 * sf, True)
                sf_ = fit_font(subtag, int(W * 0.52), 20 * sf, False) if subtag else None
                tw = d.textbbox((0, 0), tag, font=tf)[2]
                sw_ = d.textbbox((0, 0), subtag, font=sf_)[2] if sf_ else 0
                bw = max(tw, sw_) + int(46 * sx)
                bh = int(84 * sy) if subtag else int(54 * sy)
                d.rectangle((x_pad, y_pos, x_pad + bw, y_pos + bh), fill=(18, 16, 15, int(ba * 0.78)))
                d.rectangle((x_pad, y_pos, x_pad + max(4, int(6 * sx)), y_pos + bh), fill=(218, 56, 44, ba))
                d.text((x_pad + int(22 * sx), y_pos + int(12 * sy)), tag, fill=(248, 244, 236, ba), font=tf)
                if subtag:
                    d.text((x_pad + int(22 * sx), y_pos + int(50 * sy)), subtag, fill=(236, 178, 86, ba), font=sf_)

        elif style == "polaroid" and pol_sprite is not None:
            # Real blurred photo mixed with subtle newsprint texture for rich depth!
            base = Image.blend(photo_blur_dark, newsprint_bg, 0.34)
            p_in = ease_out_back(t / 0.60)
            angle = -2.6 + (1.0 - ease_out_cubic(t / 0.65)) * 7.5 + math.sin(t * 0.7) * 0.55
            scale_p = 0.88 + 0.12 * clamp(p_in)
            card = pol_sprite.copy()
            dc = ImageDraw.Draw(card)
            lbl = str(spec.get("label", "")).upper()
            dt = str(spec.get("date", "")).upper()
            chars = int(clamp((t - 0.18) / 0.60) * max(len(lbl), len(dt)) + 1)
            dc.text((card.width // 2, card.height - int(96 * sy)), lbl[:chars], fill=(24, 22, 20, 255), font=fit_font(lbl, card.width - 40, 36 * sf, True), anchor="mm")
            if dt:
                dc.text((card.width // 2, card.height - int(46 * sy)), dt[:chars], fill=(156, 34, 28, 255), font=fit_font(dt, card.width - 40, 24 * sf, True), anchor="mm")
            card = card.resize((int(card.width * scale_p), int(card.height * scale_p)), Image.Resampling.BICUBIC)
            card = card.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
            tx = int(W * 0.34 - card.width // 2)
            ty = int(H * 0.50 - card.height // 2 - (1.0 - ease_out_cubic(t / 0.55)) * 55 * sy)
            ov.alpha_composite(card, (tx, ty))
            # Pushpin
            px, py = tx + card.width // 2, ty + int(34 * sy)
            if t > 0.38:
                r = int(16 * sf * ease_out_back((t - 0.38) / 0.25))
                d.ellipse((px - r, py - r, px + r, py + r), fill=(214, 42, 34, 255), outline=(255, 224, 210, 255), width=2)
            # Editorial right callout card (crisp dark ink on warm cream strip!)
            if t > 0.28:
                ca = int(255 * ease_out_cubic((t - 0.28) / 0.45))
                rx0, ry0 = int(W * 0.60), int(H * 0.32)
                rx1, ry1 = int(W * 0.92), int(H * 0.66)
                d.rectangle((rx0, ry0, rx1, ry1), fill=(242, 236, 224, int(ca * 0.94)))
                d.rectangle((rx0, ry0, rx0 + max(5, int(8 * sx)), ry1), fill=(192, 42, 34, ca))
                d.text((rx0 + int(32 * sx), ry0 + int(36 * sy)), str(spec.get("kicker", "ARCHIVED")).upper(), fill=(158, 36, 28, ca), font=fit_font("ARCHIVED DOSSIER", rx1 - rx0 - 60, 24 * sf, True))
                cap_lines = wrap_lines(spec.get("caption", ""), 26)
                for li, ln in enumerate(cap_lines[:5]):
                    d.text((rx0 + int(32 * sx), ry0 + int(90 * sy + li * 44 * sy)), ln, fill=(24, 22, 20, ca), font=load_font(30 * sf, True))

        elif style == "red_circle" and photo is not None:
            base = ken_burns_crop(photo, W, H, u, "zoom_in")
            cx = int(W * float(spec.get("cx", 0.5)))
            cy = int(H * float(spec.get("cy", 0.40)))
            rr = int(H * float(spec.get("radius", 0.24)))
            p_draw = ease_out_cubic((t - 0.15) / 0.65)
            end_ang = -90 + int(360 * p_draw)
            w_ln = max(4, int(9 * sf))
            d.arc((cx - rr, cy - rr, cx + rr, cy + rr), start=-90, end=end_ang, fill=(232, 42, 34, 255), width=w_ln)
            d.arc((cx - rr - 6, cy - rr - 6, cx + rr + 6, cy + rr + 6), start=-90, end=end_ang, fill=(255, 220, 210, 120), width=max(2, int(3 * sf)))
            lbl = str(spec.get("label", "")).upper()
            if lbl and t > 0.55:
                la = int(255 * ease_out_cubic((t - 0.55) / 0.4))
                lf = fit_font(lbl, int(W * 0.34), 26 * sf, True)
                lw_ = d.textbbox((0, 0), lbl, font=lf)[2] + int(38 * sx)
                bx = min(W - lw_ - 28, max(28, cx + rr + 18))
                by = max(40, min(H - 90, cy - 26))
                d.rectangle((bx, by, bx + lw_, by + int(52 * sy)), fill=(198, 38, 30, la))
                d.text((bx + lw_ // 2, by + int(26 * sy)), lbl, fill=(252, 248, 240, la), font=lf, anchor="mm")

        elif style == "photo_stat":
            # REAL blurred darkened photo behind auto-fit shrunk stat cards (NO overflow ever!)
            base = photo_blur_dark.copy()
            ttl = str(spec.get("title", "COMPARISON")).upper()
            ta = int(255 * ease_out_cubic(t / 0.4))
            d.text((W // 2, int(146 * sy)), ttl, fill=(248, 244, 236, ta), font=fit_font(ttl, int(W * 0.86), 52 * sf, True), anchor="mm")
            c_in = ease_out_cubic((t - 0.12) / 0.55)
            pad_b = int(12 * sf)
            box_l = (int(160 * sx), int(300 * sy), int(890 * sx), int(790 * sy))
            box_r = (int(1030 * sx), int(300 * sy), int(1760 * sx), int(790 * sy))
            bw = box_l[2] - box_l[0] - 64
            d.rounded_rectangle(box_l, radius=20, fill=(22, 26, 34, int(218 * c_in)), outline=(136, 152, 174, int(210 * c_in)), width=3)
            d.rounded_rectangle(box_r, radius=20, fill=(22, 26, 34, int(218 * c_in)), outline=(228, 76, 58, int(230 * c_in)), width=3)
            ll = str(spec.get("left_label", "")).upper()
            rl = str(spec.get("right_label", "")).upper()
            lv = str(spec.get("left_val", "")).upper()
            rv = str(spec.get("right_val", "")).upper()
            d.text(((box_l[0] + box_l[2]) // 2, int(390 * sy)), ll, fill=(192, 206, 224, int(255 * c_in)), font=fit_font(ll, bw, 28 * sf, True), anchor="mm")
            d.text(((box_r[0] + box_r[2]) // 2, int(390 * sy)), rl, fill=(248, 172, 92, int(255 * c_in)), font=fit_font(rl, bw, 28 * sf, True), anchor="mm")
            # AUTO-FIT shrinking prevents ANY overlap with VS badge!
            d.text(((box_l[0] + box_l[2]) // 2, int(560 * sy)), lv, fill=(244, 246, 250, int(255 * c_in)), font=fit_font(lv, bw, 108 * sf, True, 30), anchor="mm")
            d.text(((box_r[0] + box_r[2]) // 2, int(560 * sy)), rv, fill=(255, 255, 255, int(255 * c_in)), font=fit_font(rv, bw, 108 * sf, True, 30), anchor="mm")
            if t > 0.35:
                vp = ease_out_back((t - 0.35) / 0.3)
                vr = int(42 * sf * vp)
                d.ellipse((W // 2 - vr, int(545 * sy) - vr, W // 2 + vr, int(545 * sy) + vr), fill=(214, 52, 40, 255), outline=(255, 234, 220, 255), width=3)
                d.text((W // 2, int(545 * sy)), "VS", fill=(255, 255, 255, 255), font=load_font(28 * sf * vp, True), anchor="mm")
            cap = str(spec.get("caption", ""))
            if cap and t > 0.45:
                sa = int(255 * ease_out_cubic((t - 0.45) / 0.45))
                d.text((W // 2, int(885 * sy)), cap, fill=(228, 224, 214, sa), font=fit_font(cap, int(W * 0.88), 28 * sf, False), anchor="mm")

        elif style == "photo_highlight":
            base = cream_bg.copy()
            x0, y0, x1, y1 = int(170 * sx), int(150 * sy), int(1750 * sx), int(920 * sy)
            d.rectangle((x0 + 10, y0 + 12, x1 + 10, y1 + 12), fill=(20, 18, 16, 55))
            d.rectangle((x0, y0, x1, y1), fill=(246, 240, 228, 255), outline=(182, 168, 148, 255), width=3)
            # If real evidence photo exists, place crisp archival thumbnail on the RIGHT side of dossier!
            txt_right = x1 - int(66 * sx)
            if hl_thumb is not None:
                ov.alpha_composite(hl_thumb, (x1 - hl_thumb.width - int(48 * sx), y0 + int(115 * sy)))
                txt_right = x1 - hl_thumb.width - int(86 * sx)
            max_tw = max(320, txt_right - (x0 + int(62 * sx)))
            d.text((x0 + int(62 * sx), y0 + int(48 * sy)), str(spec.get("kicker", "ARCHIVED RECORD")).upper(), fill=(156, 30, 26, 255), font=load_font(26 * sf, True))
            d.line((x0 + int(62 * sx), y0 + int(94 * sy), x1 - int(48 * sx), y0 + int(94 * sy)), fill=(160, 42, 34, 220), width=3)
            hl_title = str(spec.get("headline", "Key Finding"))
            d.text((x0 + int(62 * sx), y0 + int(124 * sy)), hl_title, fill=(22, 20, 18, 255), font=fit_font(hl_title, max_tw, 48 * sf, True))
            body_font = load_font(34 * sf, False)
            body = str(spec.get("body", ""))
            chars_per_line = max(28, int(max_tw / max(12, 18.5 * sf)))
            lines = wrap_lines(body, chars_per_line)
            hl_phrase = str(spec.get("highlight", "")).lower().strip()
            sw_p = ease_in_out((t - 0.35) / max(0.8, dur * 0.45))
            # Multi-line highlight match
            flat_lines = " ".join(lines)
            hl_pos = flat_lines.lower().find(hl_phrase) if hl_phrase else -1
            hl_end = hl_pos + len(hl_phrase) if hl_pos >= 0 else -1
            cur_char = 0
            for li, ln in enumerate(lines[:7]):
                ly = y0 + int(218 * sy + li * 54 * sy)
                if hl_pos >= 0:
                    ls, le = cur_char, cur_char + len(ln)
                    ov_s, ov_e = max(ls, hl_pos), min(le, hl_end)
                    if ov_s < ov_e:
                        hx0, hx1 = ov_s - ls, ov_e - ls
                        bx0 = d.textbbox((x0 + int(62 * sx), ly), ln[:hx0], font=body_font)[2]
                        bx1 = d.textbbox((x0 + int(62 * sx), ly), ln[:hx1], font=body_font)[2]
                        cur_x1 = bx0 + (bx1 - bx0) * sw_p
                        d.rectangle((bx0 - 3, ly + 2, cur_x1 + 3, ly + int(42 * sy)), fill=(252, 224, 62, 195))
                d.text((x0 + int(62 * sx), ly), ln, fill=(28, 26, 24, 255), font=body_font)
                cur_char += len(ln) + 1
            st_txt = str(spec.get("stamp", "ARCHIVED")).upper()
            if st_txt and t > dur * 0.50:
                sp = ease_out_back((t - dur * 0.50) / 0.25)
                sm = Image.new("RGBA", (int(330 * sx), int(96 * sy)), (0, 0, 0, 0))
                ds = ImageDraw.Draw(sm)
                ds.rectangle((4, 4, sm.width - 5, sm.height - 5), outline=(178, 30, 24, 235), width=max(3, int(6 * sf)))
                ds.text((sm.width // 2, sm.height // 2), st_txt, fill=(178, 30, 24, 235), font=fit_font(st_txt, sm.width - 36, 32 * sf, True), anchor="mm")
                sm = sm.rotate(-9.0, resample=Image.Resampling.BICUBIC, expand=True)
                sm = sm.resize((int(sm.width * (0.75 + 0.25 * clamp(sp))), int(sm.height * (0.75 + 0.25 * clamp(sp)))), Image.Resampling.BICUBIC)
                ov.alpha_composite(sm, (x1 - sm.width - int(52 * sx), y1 - sm.height - int(36 * sy)))

        elif style == "photo_quote":
            base = photo_blur_dark.copy()
            d.text((W // 2, int(235 * sy)), "“", fill=(224, 62, 48, 225), font=load_font(170 * sf, True), anchor="mm")
            quote = str(spec.get("quote", ""))
            lines = wrap_lines(quote, 34)
            words = quote.split()
            shown = int(clamp(t / max(0.7, dur * 0.58)) * len(words)) + 1
            cur_w = 0
            start_y = int(H * 0.50 - len(lines) * 32 * sy)
            for li, ln in enumerate(lines[:5]):
                lw = ln.split()
                take = max(0, min(len(lw), shown - cur_w))
                if take > 0:
                    d.text((W // 2, start_y + int(li * 74 * sy)), " ".join(lw[:take]), fill=(248, 245, 238, 255), font=fit_font(" ".join(lw), int(W * 0.84), 52 * sf, True), anchor="mm")
                cur_w += len(lw)
            author = str(spec.get("author", "")).upper()
            if author and t > dur * 0.52:
                aa = int(255 * ease_out_cubic((t - dur * 0.52) / 0.4))
                d.text((W // 2, start_y + int(len(lines) * 74 * sy + 46 * sy)), f"— {author}", fill=(240, 178, 76, aa), font=load_font(28 * sf, True), anchor="mm")

        elif style == "photo_timeline":
            base = photo_blur_dark.copy()
            ttl = str(spec.get("title", "TIMELINE")).upper()
            d.text((W // 2, int(156 * sy)), ttl, fill=(248, 244, 236, 255), font=fit_font(ttl, int(W * 0.86), 54 * sf, True), anchor="mm")
            events = spec.get("events", [])
            xl, xr, ly_ = int(240 * sx), int(1680 * sx), int(560 * sy)
            lp = ease_in_out(t / (dur * 0.70))
            d.line((xl, ly_, xr, ly_), fill=(96, 108, 126, 220), width=max(4, int(7 * sf)))
            d.line((xl, ly_, xl + (xr - xl) * lp, ly_), fill=(238, 170, 66, 255), width=max(4, int(9 * sf)))
            for idx, ev in enumerate(events):
                frac = idx / max(1, len(events) - 1)
                ex = xl + int((xr - xl) * frac)
                if lp >= frac - 0.02:
                    np_ = ease_out_back(clamp((lp - frac + 0.02) / 0.16))
                    nr = int(24 * sf * np_)
                    d.ellipse((ex - nr, ly_ - nr, ex + nr, ly_ + nr), fill=(224, 58, 46, 255), outline=(255, 228, 176, 255), width=4)
                    d.text((ex, ly_ - int(72 * sy)), str(ev.get("year", "")), fill=(244, 180, 78, int(255 * clamp(np_))), font=load_font(40 * sf, True), anchor="mm")
                    d.text((ex, ly_ + int(76 * sy)), str(ev.get("label", "")), fill=(246, 242, 234, int(255 * clamp(np_))), font=load_font(28 * sf, True), anchor="mm")

        else:
            base = photo_blur_dark.copy()

        # Subtle floating dust motes (except on bright cream graph where dark ink dominates)
        if style != "photo_highlight":
            for mx, my, mr, vx, vy, alpha in motes:
                px = ((mx + vx * t) % 1.0) * W
                py = ((my + vy * t) % 1.0) * H
                d.ellipse((px - mr, py - mr, px + mr, py + mr), fill=(255, 226, 172, alpha))

        comp = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
        if style != "photo_highlight":
            comp = Image.composite(comp, dark_full, vig_mask)
        fade = min(clamp(t / 0.22), clamp((dur - t) / 0.22))
        if fade < 0.999:
            comp = Image.blend(dark_full, comp, fade)
        proc.stdin.write(comp.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed code {rc}")
    print(f"[PHOTO SCENE OK] {style} ({n_frames}f @ {fps}fps, {dur:.2f}s, has_photo={photo is not None}) -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
