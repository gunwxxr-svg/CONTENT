"""TRUE Frame-by-Frame Animated Documentary Motion-Graphics Engine for RelateFiles (zero static slides!).

Every single beat is rendered frame-by-frame to ffmpeg rawvideo stdin with real easing, physics,
live counters, progressive drawing strokes, particle dust, camera drift & vignette:
  - chapter_title : Animated dust particles + light sweep + letter fade-in + expanding crimson rule
  - polaroid      : Tilted Polaroid drops in with spring bounce + tape slap + pushpin drop + typewriter label/date + side dossier slide-in
  - red_circle    : Smooth push-in photo + live 0->360° animated crimson investigation ring + leader line draw + tag pop
  - highlight_doc : Declassified sheet slides up + LIVE left-to-right yellow highlighter sweep across exact words + crimson rubber stamp slam + micro shake
  - stat_compare  : Live ticking counters (0->57M, 0->300KW) + animated filling progress bars + pulsing glow border + VS badge pop
  - timeline      : Animated horizontal timeline line drawing left->right + glowing milestone nodes popping sequentially + active label callout
  - quote_card    : Word-by-word animated documentary quote reveal + drifting bokeh + pulsing crimson quote mark

Usage:
  python3 scripts/render_evidence_cards.py --spec card.json --out out/card.mp4 --res-x 1920 --res-y 1080 --fps 30
"""
import argparse
import json
import math
import os
import random
import re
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
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for fp in candidates:
        if os.path.isfile(fp):
            return ImageFont.truetype(fp, max(10, int(size)))
    return ImageFont.load_default()


def make_radial_bg(W, H, top=(24, 32, 46), edge=(6, 8, 12)) -> Image.Image:
    gw, gh = 240, 135
    img = Image.new("RGB", (gw, gh), edge)
    px = img.load()
    for y in range(gh):
        dy = (y / gh - 0.46) * 1.9
        for x in range(gw):
            dx = (x / gw - 0.5) * 1.9
            d = min(1.0, math.sqrt(dx * dx + dy * dy))
            t = (1.0 - d) ** 1.55
            px[x, y] = (
                int(edge[0] + (top[0] - edge[0]) * t),
                int(edge[1] + (top[1] - edge[1]) * t),
                int(edge[2] + (top[2] - edge[2]) * t),
            )
    return img.resize((W, H), Image.Resampling.BILINEAR)


def cover_fit(im: Image.Image, tw: int, th: int) -> Image.Image:
    sw, sh = im.size
    sc = max(tw / sw, th / sh)
    nw, nh = max(tw, int(round(sw * sc))), max(th, int(round(sh * sc)))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    return im.crop(((nw - tw) // 2, (nh - th) // 2, (nw - tw) // 2 + tw, (nh - th) // 2 + th))


def make_particles(count=38, seed=11):
    rng = random.Random(seed)
    return [(rng.random(), rng.random(), rng.uniform(1.5, 4.5), rng.uniform(0.015, 0.045), rng.uniform(0.0, 6.28), rng.uniform(40, 120)) for _ in range(count)]


def draw_particles(draw, particles, W, H, t, color=(232, 198, 136)):
    for px, py, rad, spd, ph, alpha in particles:
        x = ((px + t * spd * 0.35 + 0.015 * math.sin(t + ph)) % 1.0) * W
        y = ((py - t * spd) % 1.0) * H
        a = int(alpha * (0.65 + 0.35 * math.sin(t * 2.2 + ph)))
        draw.ellipse((x - rad, y - rad, x + rad, y + rad), fill=(*color, a))


def make_vignette_mask(W, H) -> Image.Image:
    mw, mh = 240, 135
    mask = Image.new("L", (mw, mh), 255)
    px = mask.load()
    for y in range(mh):
        dy = (y / mh - 0.5) * 2.0
        for x in range(mw):
            dx = (x / mw - 0.5) * 2.0
            r = math.sqrt(dx * dx * 0.88 + dy * dy * 1.12)
            px[x, y] = max(78, min(255, int(255 * (1.0 - 0.56 * max(0.0, r - 0.35) ** 1.55))))
    return mask.resize((W, H), Image.Resampling.BILINEAR)


def parse_metric(val_str: str):
    m = re.match(r"^\s*([^0-9.-]*)([0-9]+(?:\.[0-9]+)?)(.*)$", str(val_str))
    if not m:
        return "", 0.0, str(val_str), 0
    pref, num, suf = m.group(1), float(m.group(2)), m.group(3)
    decs = len(m.group(2).split(".")[1]) if "." in m.group(2) else 0
    return pref, num, suf, decs


def wrap_lines(text: str, max_chars: int):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        if len(cur + " " + w_) > max_chars and cur:
            lines.append(cur)
            cur = w_
        else:
            cur = (cur + " " + w_).strip()
    if cur:
        lines.append(cur)
    return lines


def render_animated_video(spec: dict, out_mp4: str, W: int = 1920, H: int = 1080, fps: int = 30) -> None:
    style = spec.get("style", "polaroid")
    dur = max(1.0, float(spec.get("duration", 4.0)))
    n_frames = max(15, int(round(dur * fps)))
    sx = W / 1920.0
    sy = H / 1080.0
    sf = min(sx, sy)

    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
    vig_mask = make_vignette_mask(W, H)
    dark_full = Image.new("RGB", (W, H), (0, 0, 0))
    particles = make_particles(42, seed=hash(spec.get("title", style)) & 0xFFFF)

    # Tactile Creator Backgrounds (ZERO Blueprint Grid, ZERO Dot-Grid, ZERO plain black!)
    bg_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "creator_backgrounds")
    custom_bg = spec.get("background")
    def _load_bg(fname, fallback_fn):
        for cand in (custom_bg, os.path.join(bg_dir, fname)):
            if cand and os.path.isfile(cand):
                return cover_fit(Image.open(cand).convert("RGB"), W, H)
        return fallback_fn()

    def _cream_paper():
        im = Image.new("RGB", (W, H), (239, 232, 216))
        dg = ImageDraw.Draw(im)
        for x in range(0, W, max(16, int(36 * sx))):
            dg.line((x, 0, x, H), fill=(214, 206, 188), width=1)
        for y in range(0, H, max(16, int(36 * sy))):
            dg.line((0, y, W, y), fill=(214, 206, 188), width=1)
        dg.line((int(110 * sx), 0, int(110 * sx), H), fill=(212, 118, 108), width=max(2, int(3 * sf)))
        return im

    def _newsprint():
        im = Image.new("RGB", (W, H), (222, 212, 192))
        return Image.blend(im, Image.new("RGB", (W, H), (44, 38, 32)), 0.16)

    def _warm_walnut():
        return make_radial_bg(W, H, (68, 46, 32), (24, 17, 13))

    src_p = spec.get("image")
    photo = Image.open(src_p).convert("RGB") if (src_p and os.path.isfile(src_p)) else None
    if style == "chapter_title":
        base_bg = Image.blend(_load_bg("bg_deep_wood.jpg", _warm_walnut), Image.new("RGB", (W, H), (22, 18, 16)), 0.35)
    elif style == "stat_compare":
        base_bg = Image.blend(_load_bg("bg_concrete_wall.jpg", _newsprint), Image.new("RGB", (W, H), (28, 32, 38)), 0.38)
    elif style == "timeline":
        base_bg = Image.blend(_load_bg("bg_dark_wood_table.jpg", _warm_walnut), Image.new("RGB", (W, H), (26, 20, 16)), 0.28)
    elif style == "highlight_doc":
        base_bg = _load_bg("bg_cream_graph.jpg", _cream_paper)
    elif style == "quote_card":
        base_bg = Image.blend(_load_bg("bg_brown_leather.jpg", _warm_walnut), Image.new("RGB", (W, H), (22, 16, 14)), 0.28)
    elif style == "polaroid":
        base_bg = _load_bg("bg_newsprint.jpg", _newsprint)
        if photo is not None and spec.get("blur_bg"):
            base_bg = Image.blend(cover_fit(photo, W, H).filter(ImageFilter.GaussianBlur(int(24 * sf))), base_bg, 0.65)
    else:
        base_bg = _load_bg("bg_cream_graph.jpg", _cream_paper)

    # Pre-build Polaroid card sprite
    pol_sprite = None
    pol_sh = None
    if style == "polaroid":
        pw, ph = int(760 * sx), int(680 * sy)
        card = Image.new("RGBA", (pw, ph), (236, 229, 214, 255))
        dc = ImageDraw.Draw(card)
        dc.rectangle((0, 0, pw - 1, ph - 1), outline=(176, 166, 148, 255), width=max(2, int(4 * sf)))
        iw, ih = pw - int(64 * sx), ph - int(172 * sy)
        if photo is not None:
            card.paste(cover_fit(photo, iw, ih), (int(32 * sx), int(32 * sy)))
        else:
            dc.rectangle((int(32 * sx), int(32 * sy), int(32 * sx) + iw, int(32 * sy) + ih), fill=(42, 46, 54, 255))
            dc.text((pw // 2, int(265 * sy)), "NO PHOTO", fill=(180, 176, 168), font=load_font(40 * sf, True), anchor="mm")
        pol_sprite = card
        pol_sh = Image.new("RGBA", (pw, ph), (0, 0, 0, 160)).filter(ImageFilter.GaussianBlur(int(18 * sf)))

    # Open ffmpeg rawvideo pipe
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(fps),
        "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    for fi in range(n_frames):
        t = fi / float(fps)
        p = t / dur
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        frame = base_bg.copy().convert("RGBA")

        if style == "chapter_title":
            # Ambient light beam sweep + floating dust + expanding bar + crisp reveal
            beam_x = int(W * (-0.3 + 1.6 * p))
            d.polygon([(beam_x - int(160 * sx), 0), (beam_x + int(160 * sx), 0), (beam_x - int(40 * sx), H), (beam_x - int(360 * sx), H)], fill=(255, 224, 160, 14))
            draw_particles(d, particles, W, H, t)

            k_a = int(255 * ease_out_cubic(t / 0.45))
            kicker = spec.get("kicker", "CHAPTER 01").upper()
            d.text((W // 2, int(H * 0.38 - (1 - ease_out_cubic(t / 0.45)) * 18 * sy)), kicker, fill=(238, 170, 68, k_a), font=load_font(34 * sf, True), anchor="mm")

            bar_w = int(220 * sx * ease_out_cubic((t - 0.15) / 0.50))
            if bar_w > 4:
                d.rectangle((W // 2 - bar_w // 2, int(H * 0.425), W // 2 + bar_w // 2, int(H * 0.425) + max(3, int(6 * sy))), fill=(224, 58, 46, 255))

            t_a = int(255 * ease_out_cubic((t - 0.25) / 0.55))
            title = spec.get("title", "THE MYSTERY").upper()
            t_dy = int((1 - ease_out_cubic((t - 0.25) / 0.55)) * 28 * sy)
            t_lines = wrap_lines(title, 20)
            f_sz = 92 * sf if len(t_lines) == 1 else 78 * sf
            for li, ln in enumerate(t_lines[:2]):
                d.text((W // 2, int(H * 0.51) + t_dy + int(li * 86 * sy)), ln, fill=(246, 243, 238, t_a), font=load_font(f_sz, True), anchor="mm")

            sub = spec.get("subtitle", "")
            if sub:
                s_a = int(255 * ease_out_cubic((t - 0.55) / 0.55))
                d.text((W // 2, int(H * 0.65)), sub, fill=(182, 194, 212, s_a), font=load_font(30 * sf, False), anchor="mm")

        elif style == "polaroid":
            draw_particles(d, particles, W, H, t, color=(240, 224, 196))
            drop = ease_out_back(t / 0.65)
            scale = 1.24 - 0.24 * drop
            angle = float(spec.get("tilt", -3.2)) + (1.0 - drop) * 9.0 + math.sin(t * 0.7) * 0.45
            card_cur = pol_sprite.copy()
            dc = ImageDraw.Draw(card_cur)
            # Typewriter label & date reveal after card lands!
            label = spec.get("label", spec.get("title", "")).upper()
            date_txt = spec.get("date", "")
            if t > 0.45 and label:
                chars = int(clamp((t - 0.45) / 0.75) * len(label))
                dc.text((card_cur.width // 2, card_cur.height - int(102 * sy)), label[:chars], fill=(26, 24, 22, 255), font=load_font(38 * sf, True), anchor="mm")
            if t > 0.95 and date_txt:
                chars = int(clamp((t - 0.95) / 0.55) * len(date_txt))
                dc.text((card_cur.width // 2, card_cur.height - int(50 * sy)), date_txt[:chars], fill=(154, 34, 28, 255), font=load_font(26 * sf, True), anchor="mm")
            # Tape slaps down
            if t > 0.35:
                ta = int(175 * ease_out_cubic((t - 0.35) / 0.20))
                tape = Image.new("RGBA", (int(190 * sx), int(42 * sy)), (226, 206, 156, ta))
                card_cur.alpha_composite(tape, (card_cur.width // 2 - int(95 * sx), int(6 * sy)))

            nw, nh = max(32, int(card_cur.width * scale)), max(32, int(card_cur.height * scale))
            c_rot = card_cur.resize((nw, nh), Image.Resampling.BILINEAR).rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
            s_rot = pol_sh.resize((nw, nh), Image.Resampling.BILINEAR).rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)

            note = spec.get("caption", "")
            cx_pos = int(W * (0.34 if note else 0.50)) - c_rot.width // 2
            cy_pos = int(H * 0.50 - (1.0 - ease_out_cubic(t / 0.55)) * 120 * sy) - c_rot.height // 2
            frame.alpha_composite(s_rot, (cx_pos + int(16 * sx), cy_pos + int(22 * sy)))
            frame.alpha_composite(c_rot, (cx_pos, cy_pos))

            # Glowing crimson pushpin drops right onto tape!
            if t > 0.55:
                pr = int(16 * sf * ease_out_back((t - 0.55) / 0.25))
                px_, py_ = cx_pos + c_rot.width // 2, cy_pos + int(42 * sy)
                d.ellipse((px_ - pr, py_ - pr, px_ + pr, py_ + pr), fill=(214, 34, 32, 255), outline=(255, 196, 180, 220), width=max(1, int(2 * sf)))

            # Side dossier caption slides in cleanly right of Polaroid (crisp dark ink on newsprint desk!)
            if note and t > 0.50:
                sp = ease_out_cubic((t - 0.50) / 0.55)
                tx = int(W * 0.60 + (1.0 - sp) * 60 * sx)
                a_ = int(255 * sp)
                bh_ = int(310 * sy * sp)
                dark_bg = bool(spec.get("blur_bg"))
                d.rectangle((tx, int(350 * sy), tx + max(4, int(8 * sx)), int(350 * sy) + bh_), fill=(184, 34, 28, a_))
                k_col = (238, 174, 72, a_) if dark_bg else (164, 32, 26, a_)
                t_col = (244, 240, 232, a_) if dark_bg else (28, 24, 22, a_)
                d.text((tx + int(32 * sx), int(368 * sy)), spec.get("kicker", "ARCHIVED DOSSIER").upper(), fill=k_col, font=load_font(26 * sf, True))
                for li, ln in enumerate(wrap_lines(note, 22)[:5]):
                    d.text((tx + int(32 * sx), int(424 * sy + li * 48 * sy)), ln, fill=t_col, font=load_font(34 * sf, True))

        elif style == "red_circle":
            if photo is not None:
                z = 1.0 + 0.09 * p
                zw, zh = int(W * z), int(H * z)
                pimg = cover_fit(photo, zw, zh)
                frame = pimg.crop(((zw - W) // 2, (zh - H) // 2, (zw - W) // 2 + W, (zh - H) // 2 + H)).convert("RGBA")
                frame = Image.blend(frame, Image.new("RGBA", (W, H), (8, 10, 14, 255)), 0.22)
            cx = int(float(spec.get("cx", 0.50)) * W)
            cy = int(float(spec.get("cy", 0.44)) * H)
            rad = int(float(spec.get("radius", 0.22)) * H)
            # Live 0 -> 360 degree animated red marker ring!
            arc_p = ease_out_cubic((t - 0.25) / 0.80)
            if arc_p > 0.01:
                d.arc((cx - rad, cy - rad, cx + rad, cy + rad), start=-90, end=-90 + 360 * arc_p, fill=(234, 42, 34, 255), width=max(4, int(12 * sf)))
            lbl = spec.get("label", "").upper()
            if lbl and t > 0.90:
                lp = ease_out_cubic((t - 0.90) / 0.40)
                tx = min(W - int(350 * sx), cx + rad + int(70 * sx))
                ty = max(int(120 * sy), cy - rad // 2)
                sx0, sy0 = cx + int(rad * 0.72), cy - int(rad * 0.45)
                d.line((sx0, sy0, sx0 + (tx - sx0) * lp, sy0 + (ty + int(24 * sy) - sy0) * lp), fill=(234, 42, 34, 255), width=max(2, int(5 * sf)))
                if lp > 0.65:
                    ta = int(255 * (lp - 0.65) / 0.35)
                    d.rectangle((tx, ty - int(6 * sy), tx + int(320 * sx), ty + int(56 * sy)), fill=(16, 12, 14, ta), outline=(234, 42, 34, ta), width=max(2, int(3 * sf)))
                    d.text((tx + int(160 * sx), ty + int(25 * sy)), lbl[:22], fill=(250, 246, 238, ta), font=load_font(26 * sf, True), anchor="mm")

        elif style == "highlight_doc":
            slide = ease_out_cubic(t / 0.55)
            # Subtle rubber-stamp impact shake!
            shake_x = int(math.sin(t * 95) * 9 * sx * math.exp(-max(0, t - 2.15) * 14)) if t > 2.15 else 0
            shake_y = int(math.cos(t * 82) * 7 * sy * math.exp(-max(0, t - 2.15) * 14)) if t > 2.15 else 0
            x0, y0 = int(210 * sx) + shake_x, int(125 * sy + (1.0 - slide) * 180 * sy) + shake_y
            x1, y1 = int(1710 * sx) + shake_x, int(945 * sy + (1.0 - slide) * 180 * sy) + shake_y

            d.rectangle((x0 + int(16 * sx), y0 + int(20 * sy), x1 + int(16 * sx), y1 + int(20 * sy)), fill=(4, 4, 6, 175))
            d.rectangle((x0, y0, x1, y1), fill=(238, 231, 212, 255), outline=(170, 160, 140, 255), width=max(2, int(4 * sf)))
            d.text((x0 + int(70 * sx), y0 + int(54 * sy)), spec.get("kicker", "DECLASSIFIED RECORD").upper(), fill=(148, 28, 24, 255), font=load_font(28 * sf, True))
            d.line((x0 + int(70 * sx), y0 + int(100 * sy), x1 - int(70 * sx), y0 + int(100 * sy)), fill=(148, 28, 24, 255), width=max(2, int(3 * sf)))
            d.text((x0 + int(70 * sx), y0 + int(134 * sy)), spec.get("headline", "Key Finding"), fill=(24, 22, 20, 255), font=load_font(54 * sf, True))

            body_font = load_font(38 * sf, False)
            lines = wrap_lines(spec.get("body", ""), 52)
            hl_text = (spec.get("highlight") or "").strip()
            full_low = " ".join(lines).lower()
            hl_span = (full_low.index(hl_text.lower()), full_low.index(hl_text.lower()) + len(hl_text)) if (hl_text and hl_text.lower() in full_low) else None
            # Animated left-to-right yellow highlighter marker sweep (0.65s -> 2.0s)!
            hl_prog = ease_in_out((t - 0.65) / 1.35)
            char_pos = 0
            for i, ln in enumerate(lines[:7]):
                ly = y0 + int((250 + i * 72) * sy)
                ln_end = char_pos + len(ln)
                if hl_span and ln_end > hl_span[0] and char_pos < hl_span[1] and hl_prog > 0:
                    hx0 = max(0, hl_span[0] - char_pos)
                    hx1 = min(len(ln), hl_span[1] - char_pos)
                    bx0 = d.textbbox((x0 + int(70 * sx), ly), ln[:hx0], font=body_font)[2]
                    bx1 = d.textbbox((x0 + int(70 * sx), ly), ln[:hx1], font=body_font)[2]
                    # Compute per-line fill fraction
                    seg_p = clamp((hl_prog * 2.0) - (0.0 if hl_span[0] >= char_pos else 0.7))
                    cur_x1 = bx0 + (bx1 - bx0) * seg_p
                    if cur_x1 > bx0 + 4:
                        d.rectangle((bx0 - int(4 * sx), ly - int(2 * sy), cur_x1 + int(6 * sx), ly + int(48 * sy)), fill=(246, 212, 58, 225))
                d.text((x0 + int(70 * sx), ly), ln, fill=(32, 30, 28, 255), font=body_font)
                char_pos = ln_end + 1

            # Animated crimson rubber stamp slam at t=2.15s!
            if t > 2.05:
                sp = ease_out_back((t - 2.05) / 0.20)
                st_txt = spec.get("stamp", "VERIFIED").upper()
                st_img = Image.new("RGBA", (int(320 * sx), int(96 * sy)), (0, 0, 0, 0))
                ds = ImageDraw.Draw(st_img)
                ds.rectangle((int(6 * sx), int(6 * sy), int(314 * sx), int(90 * sy)), outline=(176, 28, 24, 235), width=max(3, int(6 * sf)))
                ds.text((int(160 * sx), int(48 * sy)), st_txt, fill=(176, 28, 24, 235), font=load_font(34 * sf, True), anchor="mm")
                sc_ = 1.9 - 0.9 * sp
                st_rot = st_img.resize((max(16, int(st_img.width * sc_)), max(16, int(st_img.height * sc_))), Image.Resampling.BILINEAR).rotate(-11, resample=Image.Resampling.BICUBIC, expand=True)
                overlay.alpha_composite(st_rot, (x1 - int(310 * sx) - st_rot.width // 2 + int(110 * sx), y1 - int(115 * sy) - st_rot.height // 2))

        elif style == "stat_compare":
            draw_particles(d, particles, W, H, t, color=(108, 198, 255))
            ta = int(255 * ease_out_cubic(t / 0.40))
            d.text((W // 2, int(148 * sy)), spec.get("title", "COMPARISON").upper(), fill=(240, 244, 250, ta), font=load_font(54 * sf, True), anchor="mm")
            bw = int(280 * sx * ease_out_cubic((t - 0.15) / 0.50))
            d.rectangle((W // 2 - bw // 2, int(198 * sy), W // 2 + bw // 2, int(204 * sy)), fill=(68, 184, 246, 255))

            lp, lnum, lsuf, ldec = parse_metric(spec.get("left_val", "12"))
            rp, rnum, rsuf, rdec = parse_metric(spec.get("right_val", "27"))
            cnt_p = ease_out_cubic((t - 0.30) / 1.45)
            l_txt = f"{lp}{lnum * cnt_p:.{ldec}f}{lsuf}" if lnum > 0 else str(spec.get("left_val", ""))
            r_txt = f"{rp}{rnum * cnt_p:.{rdec}f}{rsuf}" if rnum > 0 else str(spec.get("right_val", ""))

            # Cards slide up smoothly
            c_in = ease_out_cubic((t - 0.10) / 0.50)
            dy_c = int((1.0 - c_in) * 65 * sy)
            d.rounded_rectangle((int(190 * sx), int(270 * sy) + dy_c, int(885 * sx), int(795 * sy) + dy_c), radius=int(24 * sf), fill=(18, 26, 38, int(255 * c_in)), outline=(76, 98, 126, int(255 * c_in)), width=max(2, int(3 * sf)))
            d.rounded_rectangle((int(1035 * sx), int(270 * sy) + dy_c, int(1730 * sx), int(795 * sy) + dy_c), radius=int(24 * sf), fill=(20, 34, 52, int(255 * c_in)), outline=(68, 184, 246, int(255 * c_in)), width=max(2, int(4 * sf)))

            d.text((int(538 * sx), int(380 * sy) + dy_c), str(spec.get("left_label", "BASELINE")).upper(), fill=(170, 188, 212, int(255 * c_in)), font=load_font(32 * sf, True), anchor="mm")
            d.text((int(1382 * sx), int(380 * sy) + dy_c), str(spec.get("right_label", "TARGET")).upper(), fill=(108, 206, 255, int(255 * c_in)), font=load_font(32 * sf, True), anchor="mm")

            lv_sz = (152 if len(str(spec.get("left_val", ""))) <= 3 else 118) * sf
            rv_sz = (152 if len(str(spec.get("right_val", ""))) <= 3 else 118) * sf
            d.text((int(538 * sx), int(555 * sy) + dy_c), l_txt, fill=(238, 244, 250, 255), font=load_font(lv_sz, True), anchor="mm")
            d.text((int(1382 * sx), int(555 * sy) + dy_c), r_txt, fill=(255, 255, 255, 255), font=load_font(rv_sz, True), anchor="mm")

            # Animated filling comparison bars!
            max_bar = int(520 * sx)
            l_ratio = min(1.0, (lnum / max(lnum, rnum, 1e-3))) * cnt_p
            r_ratio = min(1.0, (rnum / max(lnum, rnum, 1e-3))) * cnt_p
            d.rounded_rectangle((int(278 * sx), int(690 * sy) + dy_c, int(278 * sx) + max_bar, int(718 * sy) + dy_c), radius=int(12 * sf), fill=(36, 46, 62, 255))
            d.rounded_rectangle((int(1122 * sx), int(690 * sy) + dy_c, int(1122 * sx) + max_bar, int(718 * sy) + dy_c), radius=int(12 * sf), fill=(36, 52, 72, 255))
            if l_ratio > 0.01:
                d.rounded_rectangle((int(278 * sx), int(690 * sy) + dy_c, int(278 * sx) + int(max_bar * l_ratio), int(718 * sy) + dy_c), radius=int(12 * sf), fill=(158, 178, 206, 255))
            if r_ratio > 0.01:
                d.rounded_rectangle((int(1122 * sx), int(690 * sy) + dy_c, int(1122 * sx) + int(max_bar * r_ratio), int(718 * sy) + dy_c), radius=int(12 * sf), fill=(68, 184, 246, 255))

            # VS badge pops!
            if t > 0.45:
                vp = ease_out_back((t - 0.45) / 0.30)
                vr = int(42 * sf * vp)
                d.ellipse((W // 2 - vr, int(535 * sy) - vr, W // 2 + vr, int(535 * sy) + vr), fill=(24, 30, 40, 255), outline=(238, 168, 66, 255), width=max(2, int(4 * sf)))
                d.text((W // 2, int(535 * sy)), "VS", fill=(238, 168, 66, 255), font=load_font(30 * sf * vp, True), anchor="mm")

            sub = spec.get("caption", "")
            if sub and t > 0.90:
                sa = int(255 * ease_out_cubic((t - 0.90) / 0.50))
                d.text((W // 2, int(885 * sy)), sub, fill=(184, 198, 214, sa), font=load_font(28 * sf, False), anchor="mm")

        elif style == "timeline":
            draw_particles(d, particles, W, H, t)
            d.text((W // 2, int(150 * sy)), spec.get("title", "TIMELINE").upper(), fill=(244, 240, 232, 255), font=load_font(54 * sf, True), anchor="mm")
            events = spec.get("events", [{"year": "1899", "label": "Colorado Lab"}, {"year": "1901", "label": "Wardenclyffe"}, {"year": "1917", "label": "Dismantled"}])
            x_l, x_r, ly_ = int(240 * sx), int(1680 * sx), int(560 * sy)
            lp = ease_in_out(t / (dur * 0.72))
            d.line((x_l, ly_, x_r, ly_), fill=(56, 68, 86, 255), width=max(3, int(6 * sf)))
            d.line((x_l, ly_, x_l + (x_r - x_l) * lp, ly_), fill=(236, 168, 66, 255), width=max(3, int(8 * sf)))
            for idx, ev in enumerate(events):
                frac = idx / max(1, len(events) - 1)
                ex = x_l + int((x_r - x_l) * frac)
                if lp >= frac - 0.02:
                    np_ = ease_out_back(clamp((lp - frac + 0.02) / 0.18))
                    nr = int(24 * sf * np_)
                    d.ellipse((ex - nr, ly_ - nr, ex + nr, ly_ + nr), fill=(224, 58, 46, 255), outline=(255, 224, 168, 255), width=max(2, int(4 * sf)))
                    d.text((ex, ly_ - int(72 * sy)), str(ev.get("year", "")), fill=(238, 174, 72, int(255 * clamp(np_))), font=load_font(42 * sf, True), anchor="mm")
                    d.text((ex, ly_ + int(76 * sy)), str(ev.get("label", "")), fill=(242, 238, 230, int(255 * clamp(np_))), font=load_font(28 * sf, False), anchor="mm")

        else:  # quote_card word-by-word animated reveal
            draw_particles(d, particles, W, H, t, color=(238, 148, 128))
            d.text((W // 2, int(250 * sy)), "“", fill=(224, 62, 48, int(220 * (0.75 + 0.25 * math.sin(t * 2.4)))), font=load_font(175 * sf, True), anchor="mm")
            quote = spec.get("quote", spec.get("title", ""))
            lines = wrap_lines(quote, 34)
            words = quote.split()
            shown = int(clamp(t / max(0.8, dur * 0.62)) * len(words)) + 1
            cur_w = 0
            start_y = int(H * 0.50 - len(lines) * 32 * sy)
            for li, ln in enumerate(lines[:6]):
                lw = ln.split()
                take = max(0, min(len(lw), shown - cur_w))
                if take > 0:
                    d.text((W // 2, start_y + int(li * 74 * sy)), " ".join(lw[:take]), fill=(246, 242, 236, 255), font=load_font(54 * sf, True), anchor="mm")
                cur_w += len(lw)
            author = spec.get("author", "").upper()
            if author and t > dur * 0.58:
                aa = int(255 * ease_out_cubic((t - dur * 0.58) / 0.45))
                d.text((W // 2, start_y + int(len(lines) * 74 * sy + 48 * sy)), f"— {author}", fill=(236, 174, 72, aa), font=load_font(28 * sf, True), anchor="mm")

        # Gentle fade in/out transitions
        comp = Image.alpha_composite(frame, overlay).convert("RGB")
        comp = Image.composite(comp, dark_full, vig_mask)
        fade = min(clamp(t / 0.25), clamp((dur - t) / 0.25))
        if fade < 0.999:
            comp = Image.blend(dark_full, comp, fade)
        proc.stdin.write(comp.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed with code {rc}")
    print(f"[ANIM CARD] {style} ({n_frames}f, {dur:.1f}s @ {fps}fps) -> {out_mp4}", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--spec", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--res-x", type=int, default=1920)
    p.add_argument("--res-y", type=int, default=1080)
    p.add_argument("--fps", type=int, default=30)
    args = p.parse_args()
    with open(args.spec, "r", encoding="utf-8") as f:
        spec = json.load(f)
    render_animated_video(spec, args.out, args.res_x, args.res_y, args.fps)


if __name__ == "__main__":
    main()
