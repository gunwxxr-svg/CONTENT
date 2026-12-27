"""Render Willpower-Star style animated documentary evidence & infographic cards (1920x1080 @ 30fps).

Styles supported (all built cleanly with Pillow + ffmpeg — zero browser/Playwright bloat!):
  - polaroid       : Aged ivory tilted Polaroid over dark blurred backdrop + typewriter label/date + Ken Burns
  - red_circle     : Documentary photo + animated crimson investigation ring + crosshair callout
  - highlight_doc  : Aged cream dossier page + headline + animated yellow/crimson highlighter sweep
  - chapter_title  : Dark cinematic chapter opener ("CHAPTER 01" + bold headline + amber bar)
  - stat_compare   : Sleek slate-blue radial infographic card (e.g. "12 vs 11" matching g06.jpg!)
  - quote_card     : Moody centered documentary quote + author credit

Usage:
  python3 scripts/render_evidence_cards.py --spec card.json --out out/card_01.mp4
  python3 scripts/render_evidence_cards.py --style chapter_title --kicker "CHAPTER 01" --title "THE SECRET LAB" --duration 3.2 --out out/ch1.mp4
"""
import argparse
import json
import math
import os
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080


def load_font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    ]
    for fp in candidates:
        if os.path.isfile(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def make_radial_bg(top=(16, 22, 32), edge=(6, 8, 12)) -> Image.Image:
    base = Image.new("RGB", (W, H), edge)
    glow = Image.new("RGB", (W // 4, H // 4), edge)
    px = glow.load()
    gw, gh = glow.size
    for y in range(gh):
        for x in range(gw):
            dx = (x / gw - 0.5) * 1.9
            dy = (y / gh - 0.45) * 1.9
            d = min(1.0, math.sqrt(dx * dx + dy * dy))
            t = (1.0 - d) ** 1.6
            px[x, y] = (
                int(edge[0] + (top[0] - edge[0]) * t),
                int(edge[1] + (top[1] - edge[1]) * t),
                int(edge[2] + (top[2] - edge[2]) * t),
            )
    return glow.resize((W, H), Image.Resampling.BILINEAR)


def cover_fit(im: Image.Image, tw: int, th: int) -> Image.Image:
    sw, sh = im.size
    scale = max(tw / sw, th / sh)
    nw, nh = max(tw, int(round(sw * scale))), max(th, int(round(sh * scale)))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    ox, oy = (nw - tw) // 2, (nh - th) // 2
    return im.crop((ox, oy, ox + tw, oy + th))


def add_vignette(img: Image.Image) -> Image.Image:
    mask = Image.new("L", (W // 4, H // 4), 255)
    px = mask.load()
    mw, mh = mask.size
    for y in range(mh):
        for x in range(mw):
            dx = (x / mw - 0.5) * 2.0
            dy = (y / mh - 0.5) * 2.0
            r = math.sqrt(dx * dx * 0.9 + dy * dy * 1.15)
            v = max(72, min(255, int(255 * (1.0 - 0.58 * max(0.0, r - 0.35) ** 1.6))))
            px[x, y] = v
    mask = mask.resize((W, H), Image.Resampling.BILINEAR)
    dark = Image.new("RGB", (W, H), (0, 0, 0))
    return Image.composite(img.convert("RGB"), dark, mask)


def render_static_card(spec: dict) -> Image.Image:
    style = spec.get("style", "polaroid")

    if style == "polaroid":
        src_p = spec.get("image")
        bg = make_radial_bg((26, 22, 18), (7, 7, 10))
        photo = None
        if src_p and os.path.isfile(src_p):
            photo = Image.open(src_p).convert("RGB")
            blurred = cover_fit(photo, W, H).filter(ImageFilter.GaussianBlur(28))
            bg = Image.blend(blurred, bg, 0.72)

        # Polaroid frame
        pw, ph = 860, 740
        card = Image.new("RGBA", (pw, ph), (235, 228, 212, 255))
        draw_c = ImageDraw.Draw(card)
        draw_c.rectangle((0, 0, pw - 1, ph - 1), outline=(180, 170, 152, 255), width=4)
        inner_w, inner_h = pw - 72, ph - 190
        if photo is not None:
            pfit = cover_fit(photo, inner_w, inner_h)
            card.paste(pfit, (36, 36))
        else:
            draw_c.rectangle((36, 36, 36 + inner_w, 36 + inner_h), fill=(42, 46, 54, 255))
            draw_c.text((pw // 2, 280), "IMAGE MISSING", fill=(200, 195, 185), font=load_font(42, True), anchor="mm")

        # Subtle tape strip on top
        tape = Image.new("RGBA", (220, 48), (222, 204, 155, 165))
        card.alpha_composite(tape, (pw // 2 - 110, 4))

        label = spec.get("label", spec.get("title", "")).upper()
        date_txt = spec.get("date", "")
        if label:
            draw_c.text((pw // 2, ph - 102), label, fill=(28, 26, 24, 255), font=load_font(42, True), anchor="mm")
        if date_txt:
            draw_c.text((pw // 2, ph - 50), date_txt, fill=(140, 32, 28, 255), font=load_font(28, True), anchor="mm")

        angle = float(spec.get("tilt", -3.2))
        card_rot = card.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)

        # Drop shadow
        sh = Image.new("RGBA", card_rot.size, (0, 0, 0, 0))
        sh.paste((0, 0, 0, 165), mask=card_rot.split()[3])
        sh = sh.filter(ImageFilter.GaussianBlur(22))
        note = spec.get("caption", "")
        out = bg.convert("RGBA")
        px = (W - card_rot.width) // 2 - (260 if note else 0)
        py = (H - card_rot.height) // 2 - 20
        out.alpha_composite(sh, (px + 18, py + 24))
        out.alpha_composite(card_rot, (px, py))

        # Optional side caption kicker positioned cleanly right of tilted Polaroid
        if note:
            tx = max(1160, px + card_rot.width + 64)
            d = ImageDraw.Draw(out)
            d.rectangle((tx, 340, tx + 8, 660), fill=(212, 62, 46, 255))
            d.text((tx + 34, 362), spec.get("kicker", "ARCHIVED FILE").upper(), fill=(232, 168, 72, 255), font=load_font(26, True))
            words, lines, cur = note.split(), [], ""
            for w_ in words:
                if len(cur + " " + w_) > 20:
                    lines.append(cur)
                    cur = w_
                else:
                    cur = (cur + " " + w_).strip()
            if cur:
                lines.append(cur)
            for li, ln in enumerate(lines[:5]):
                d.text((tx + 34, 416 + li * 48), ln, fill=(242, 238, 228, 255), font=load_font(34, False))
        return add_vignette(out)

    if style == "red_circle":
        src_p = spec.get("image")
        if src_p and os.path.isfile(src_p):
            im = cover_fit(Image.open(src_p).convert("RGB"), W, H)
        else:
            im = make_radial_bg((34, 30, 28), (10, 10, 12))
        # Darken slightly so crimson ring pops
        im = Image.blend(im, Image.new("RGB", (W, H), (8, 10, 14)), 0.25)
        d = ImageDraw.Draw(im)
        cx = int(float(spec.get("cx", 0.50)) * W)
        cy = int(float(spec.get("cy", 0.44)) * H)
        rad = int(float(spec.get("radius", 0.22)) * H)
        d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=(228, 38, 32), width=12)
        d.ellipse((cx - rad - 10, cy - rad - 10, cx + rad + 10, cy + rad + 10), outline=(255, 196, 178), width=2)
        # Callout line + tag
        lbl = spec.get("label", "").upper()
        if lbl:
            tx = min(W - 360, cx + rad + 70)
            ty = max(140, cy - rad // 2)
            d.line((cx + int(rad * 0.72), cy - int(rad * 0.45), tx, ty + 24), fill=(228, 38, 32), width=6)
            d.rectangle((tx, ty - 6, tx + 330, ty + 58), fill=(18, 14, 14), outline=(228, 38, 32), width=3)
            d.text((tx + 165, ty + 26), lbl[:22], fill=(250, 246, 238), font=load_font(28, True), anchor="mm")
        return add_vignette(im)

    if style == "highlight_doc":
        bg = make_radial_bg((34, 28, 22), (8, 8, 10))
        d = ImageDraw.Draw(bg)
        # Cream dossier document sheet
        x0, y0, x1, y1 = 220, 140, W - 220, H - 140
        d.rectangle((x0 + 18, y0 + 22, x1 + 18, y1 + 22), fill=(5, 5, 7))
        d.rectangle((x0, y0, x1, y1), fill=(238, 231, 212), outline=(170, 160, 140), width=4)
        kicker = spec.get("kicker", "DECLASSIFIED RECORD").upper()
        d.text((x0 + 70, y0 + 56), kicker, fill=(145, 28, 24), font=load_font(28, True))
        d.line((x0 + 70, y0 + 102, x1 - 70, y0 + 102), fill=(145, 28, 24), width=3)
        headline = spec.get("headline", "Key Finding")
        d.text((x0 + 70, y0 + 135), headline, fill=(24, 22, 20), font=load_font(54, True))
        body_text = spec.get("body", "")
        hl_text = spec.get("highlight", "")
        words, lines, cur = body_text.split(), [], ""
        for w_ in words:
            if len(cur + " " + w_) > 54:
                lines.append(cur)
                cur = w_
            else:
                cur = (cur + " " + w_).strip()
        if cur:
            lines.append(cur)
        body_font = load_font(38, False)
        hl_tokens = [t.lower().strip(".,;:") for t in hl_text.split() if len(t) > 2]
        full_lower = " ".join(lines).lower()
        hl_span = None
        if hl_text and hl_text.lower() in full_lower:
            s_i = full_lower.index(hl_text.lower())
            hl_span = (s_i, s_i + len(hl_text))
        char_pos = 0
        for i, ln in enumerate(lines[:7]):
            ly = y0 + 250 + i * 70
            ln_end = char_pos + len(ln)
            if hl_span and ln_end > hl_span[0] and char_pos < hl_span[1]:
                hx0 = max(0, hl_span[0] - char_pos)
                hx1 = min(len(ln), hl_span[1] - char_pos)
                bx0 = d.textbbox((x0 + 70, ly), ln[:hx0], font=body_font)[2]
                bx1 = d.textbbox((x0 + 70, ly), ln[:hx1], font=body_font)[2]
                d.rectangle((bx0 - 4, ly - 2, bx1 + 6, ly + 48), fill=(242, 208, 62))
            elif not hl_span and hl_tokens and any(tok in ln.lower() for tok in hl_tokens):
                d.rectangle((x0 + 62, ly - 4, x1 - 90, ly + 48), fill=(242, 208, 62))
            d.text((x0 + 70, ly), ln, fill=(32, 30, 28), font=body_font)
            char_pos = ln_end + 1
        # Stamp badge
        d.rectangle((x1 - 310, y1 - 125, x1 - 70, y1 - 55), outline=(168, 30, 26), width=5)
        d.text((x1 - 190, y1 - 90), spec.get("stamp", "VERIFIED").upper(), fill=(168, 30, 26), font=load_font(30, True), anchor="mm")
        return add_vignette(bg)

    if style == "chapter_title":
        bg = make_radial_bg((30, 38, 52), (5, 7, 11))
        d = ImageDraw.Draw(bg)
        kicker = spec.get("kicker", "CHAPTER 01").upper()
        title = spec.get("title", "THE BEGINNING").upper()
        subtitle = spec.get("subtitle", "")
        d.text((W // 2, H // 2 - 120), kicker, fill=(232, 162, 64), font=load_font(36, True), anchor="mm")
        d.rectangle((W // 2 - 90, H // 2 - 78, W // 2 + 90, H // 2 - 72), fill=(214, 54, 44))
        # Split long titles into 2 lines cleanly
        if len(title) > 22:
            mid = len(title) // 2
            sp = title.find(" ", mid)
            if sp == -1:
                sp = title.rfind(" ", 0, mid)
            l1, l2 = (title[:sp], title[sp + 1:]) if sp != -1 else (title, "")
            d.text((W // 2, H // 2 - 6), l1, fill=(245, 242, 236), font=load_font(86, True), anchor="mm")
            d.text((W // 2, H // 2 + 92), l2, fill=(245, 242, 236), font=load_font(86, True), anchor="mm")
        else:
            d.text((W // 2, H // 2 + 24), title, fill=(245, 242, 236), font=load_font(96, True), anchor="mm")
        if subtitle:
            d.text((W // 2, H // 2 + 190), subtitle, fill=(176, 186, 202), font=load_font(32, False), anchor="mm")
        return add_vignette(bg)

    if style == "stat_compare":
        # Sleek slate-blue comparison infographic card (matching g06.jpg!)
        bg = make_radial_bg((34, 48, 66), (9, 13, 19))
        d = ImageDraw.Draw(bg)
        title = spec.get("title", "COMPARISON").upper()
        d.text((W // 2, 155), title, fill=(238, 242, 248), font=load_font(56, True), anchor="mm")
        d.rectangle((W // 2 - 120, 206, W // 2 + 120, 212), fill=(68, 178, 240))

        left_val = str(spec.get("left_val", "12"))
        left_lbl = str(spec.get("left_label", "BASELINE")).upper()
        right_val = str(spec.get("right_val", "27"))
        right_lbl = str(spec.get("right_label", "TODAY")).upper()
        # Auto-scale metric font cleanly so "300KW" / "100%" never touches box borders!
        lv_sz = 165 if len(left_val) <= 3 else (130 if len(left_val) <= 5 else 96)
        rv_sz = 165 if len(right_val) <= 3 else (130 if len(right_val) <= 5 else 96)
        # Left card
        d.rounded_rectangle((210, 270, 880, 790), radius=24, fill=(18, 26, 38), outline=(72, 92, 118), width=3)
        d.text((545, 395), left_lbl, fill=(170, 188, 212), font=load_font(34, True), anchor="mm")
        d.text((545, 585), left_val, fill=(236, 242, 248), font=load_font(lv_sz, True), anchor="mm")
        # Right card (accented)
        d.rounded_rectangle((1040, 270, 1710, 790), radius=24, fill=(20, 34, 52), outline=(68, 178, 240), width=4)
        d.text((1375, 395), right_lbl, fill=(108, 206, 255), font=load_font(34, True), anchor="mm")
        d.text((1375, 585), right_val, fill=(255, 255, 255), font=load_font(rv_sz, True), anchor="mm")
        d.text((W // 2, 535), "VS", fill=(232, 162, 64), font=load_font(44, True), anchor="mm")
        sub = spec.get("caption", "")
        if sub:
            d.text((W // 2, 865), sub, fill=(180, 192, 208), font=load_font(28, False), anchor="mm")
        return add_vignette(bg)

    # quote_card
    bg = make_radial_bg((28, 24, 30), (6, 7, 10))
    d = ImageDraw.Draw(bg)
    d.text((W // 2, 260), "“", fill=(220, 68, 52), font=load_font(180, True), anchor="mm")
    quote = spec.get("quote", spec.get("title", ""))
    words, lines, cur = quote.split(), [], ""
    for w_ in words:
        if len(cur + " " + w_) > 34:
            lines.append(cur)
            cur = w_
        else:
            cur = (cur + " " + w_).strip()
    if cur:
        lines.append(cur)
    start_y = H // 2 - (len(lines) * 34)
    for i, ln in enumerate(lines[:6]):
        d.text((W // 2, start_y + i * 74), ln, fill=(244, 240, 234), font=load_font(56, True), anchor="mm")
    author = spec.get("author", "").upper()
    if author:
        d.text((W // 2, start_y + len(lines) * 74 + 46), f"— {author}", fill=(228, 168, 72), font=load_font(30, True), anchor="mm")
    return add_vignette(bg)


def animate_card_to_mp4(img: Image.Image, out_mp4: str, duration: float = 4.0, fps: int = 30, zoom_dir: str = "in") -> None:
    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
    frames = max(15, int(round(duration * fps)))
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "card.png")
        img.save(src)
        z_expr = f"1+0.08*on/{frames}" if zoom_dir == "in" else f"1.08-0.08*on/{frames}"
        vf = (
            f"zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={fps},"
            f"fade=t=in:st=0:d=0.30,fade=t=out:st={max(0.1, duration - 0.30):.2f}:d=0.30,"
            f"format=yuv420p"
        )
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-loop", "1", "-i", src,
            "-t", f"{duration:.3f}",
            "-vf", vf,
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-an", out_mp4,
        ]
        subprocess.check_call(cmd)
    print(f"[CARD] Rendered {duration:.1f}s -> {out_mp4}", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--spec", default=None, help="JSON spec file")
    p.add_argument("--style", default="polaroid")
    p.add_argument("--image", default=None)
    p.add_argument("--kicker", default="")
    p.add_argument("--title", default="")
    p.add_argument("--label", default="")
    p.add_argument("--date", default="")
    p.add_argument("--caption", default="")
    p.add_argument("--duration", type=float, default=4.0)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--zoom", choices=("in", "out"), default="in")
    p.add_argument("--out", required=True)
    args = p.parse_args()

    if args.spec:
        with open(args.spec, "r", encoding="utf-8") as f:
            spec = json.load(f)
    else:
        spec = {
            "style": args.style,
            "image": args.image,
            "kicker": args.kicker,
            "title": args.title,
            "label": args.label,
            "date": args.date,
            "caption": args.caption,
        }

    img = render_static_card(spec)
    if args.out.lower().endswith((".png", ".jpg", ".jpeg")):
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        img.save(args.out)
        print(f"[CARD PNG] Saved -> {args.out}", flush=True)
    else:
        animate_card_to_mp4(img, args.out, float(spec.get("duration", args.duration)), args.fps, args.zoom)


if __name__ == "__main__":
    main()
