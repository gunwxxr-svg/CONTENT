"""Generate a 12-style visual showcase gallery of ALL RelateFiles 2D explainer scene types.

Outputs TWO clean labeled contact sheets (plus individual PNGs):
  - sheet_2d_skills.jpg           : 2x3 live snapshots from ALL 6 `pipelines/2d_skills/` builders
                                    (vox, breakdown, graph, kurzgesagt, map-route, anthropic)
  - sheet_creator_backgrounds.jpg : 2x3 NEW non-black creator backgrounds + hand-drawn `doodle.py`
                                    (Blueprint Grid, Cream Graph Paper, Charcoal Dot-Grid,
                                     Vintage Newsprint, Illustrated Doodle, Red-Circle Editorial)

Usage:
  python3 scripts/build_2d_style_gallery.py --out out/gallery
"""
import argparse
import json
import math
import os
import random
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "skills", "doc-video-to-2d-animation", "scripts"))
import doodle  # noqa: E402

W, H = 1920, 1080


def load_font(sz, bold=False):
    for fp in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ):
        if os.path.isfile(fp):
            return ImageFont.truetype(fp, int(sz))
    return ImageFont.load_default()


def add_grain(img: Image.Image, amt=5) -> Image.Image:
    import numpy as np
    a = np.asarray(img.convert("RGB")).astype(np.int16)
    n = np.random.default_rng(7).integers(-amt, amt + 1, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a + n, 0, 255).astype(np.uint8))


def add_vignette(img: Image.Image, strength=0.45) -> Image.Image:
    mw, mh = 240, 135
    mask = Image.new("L", (mw, mh), 255)
    px = mask.load()
    for y in range(mh):
        dy = (y / mh - 0.5) * 2.0
        for x in range(mw):
            dx = (x / mw - 0.5) * 2.0
            r = math.sqrt(dx * dx * 0.9 + dy * dy * 1.1)
            px[x, y] = max(105, min(255, int(255 * (1.0 - strength * max(0.0, r - 0.35) ** 1.5))))
    mask = mask.resize(img.size, Image.Resampling.BILINEAR)
    return Image.composite(img.convert("RGB"), Image.new("RGB", img.size, (10, 12, 16)), mask)


# ---------------------------------------------------------------------------
# 4 Signature Creator Background Generators (REPLACING Plain Black!)
# ---------------------------------------------------------------------------
def bg_blueprint_grid() -> Image.Image:
    img = Image.new("RGB", (W, H), (14, 34, 58))
    d = ImageDraw.Draw(img)
    # Soft radial center lift
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((280, -80, W - 280, H + 120), fill=(36, 98, 148, 85))
    img = Image.alpha_composite(img.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(140))).convert("RGB")
    d = ImageDraw.Draw(img)
    # Minor + Major architectural grid
    for x in range(0, W, 32):
        col = (44, 102, 148) if x % 160 == 0 else (24, 56, 88)
        d.line((x, 0, x, H), fill=col, width=2 if x % 160 == 0 else 1)
    for y in range(0, H, 32):
        col = (44, 102, 148) if y % 160 == 0 else (24, 56, 88)
        d.line((0, y, W, y), fill=col, width=2 if y % 160 == 0 else 1)
    # Tiny engineering crosshairs
    for x in range(160, W, 320):
        for y in range(160, H, 320):
            d.line((x - 10, y, x + 10, y), fill=(96, 186, 232), width=2)
            d.line((x, y - 10, x, y + 10), fill=(96, 186, 232), width=2)
    return add_vignette(add_grain(img, 4), 0.35)


def bg_cream_graph_paper() -> Image.Image:
    img = Image.new("RGB", (W, H), (239, 232, 216))
    d = ImageDraw.Draw(img)
    for x in range(0, W, 36):
        col = (196, 186, 166) if x % 180 == 0 else (218, 210, 192)
        d.line((x, 0, x, H), fill=col, width=2 if x % 180 == 0 else 1)
    for y in range(0, H, 36):
        col = (196, 186, 166) if y % 180 == 0 else (218, 210, 192)
        d.line((0, y, W, y), fill=col, width=2 if y % 180 == 0 else 1)
    # Subtle red margin line (classic notebook/dossier vibe!)
    d.line((110, 0, 110, H), fill=(212, 118, 108), width=3)
    return add_vignette(add_grain(img, 6), 0.25)


def bg_dark_dot_grid() -> Image.Image:
    img = Image.new("RGB", (W, H), (24, 30, 38))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((420, 80, W - 420, H - 80), fill=(68, 56, 42, 72))
    img = Image.alpha_composite(img.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(150))).convert("RGB")
    d = ImageDraw.Draw(img)
    for x in range(36, W, 44):
        for y in range(36, H, 44):
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(76, 88, 104))
    # Subtle framing corner ticks
    for cx, cy, sx, sy in ((48, 48, 1, 1), (W - 48, 48, -1, 1), (48, H - 48, 1, -1), (W - 48, H - 48, -1, -1)):
        d.line((cx, cy, cx + 44 * sx, cy), fill=(232, 168, 68), width=3)
        d.line((cx, cy, cx, cy + 44 * sy), fill=(232, 168, 68), width=3)
    return add_vignette(add_grain(img, 5), 0.35)


def bg_newsprint_halftone() -> Image.Image:
    img = Image.new("RGB", (W, H), (222, 212, 192))
    d = ImageDraw.Draw(img)
    # Faint newspaper column rules & faux micro text lines
    rng = random.Random(21)
    for col in range(5):
        x0 = 70 + col * 360
        if col > 0:
            d.line((x0 - 20, 60, x0 - 20, H - 60), fill=(176, 166, 148), width=2)
        for y in range(80, H - 80, 22):
            lw = rng.randint(210, 310)
            d.line((x0, y, x0 + lw, y), fill=(198, 188, 170), width=4)
    # Warm dark ink edge wash so foreground pops!
    img = Image.blend(img, Image.new("RGB", (W, H), (42, 36, 30)), 0.14)
    return add_vignette(add_grain(img, 8), 0.34)


def cover_fit(im: Image.Image, tw: int, th: int) -> Image.Image:
    sw, sh = im.size
    sc = max(tw / sw, th / sh)
    im = im.resize((max(tw, int(sw * sc)), max(th, int(sh * sc))), Image.Resampling.LANCZOS)
    return im.crop(((im.width - tw) // 2, (im.height - th) // 2, (im.width - tw) // 2 + tw, (im.height - th) // 2 + th))


# ---------------------------------------------------------------------------
# Build 6 Creator-Background + Hand-Drawn Doodle Showcases
# ---------------------------------------------------------------------------
def build_custom_showcases(out_dir: str, tesla_img: str | None, tower_img: str | None):
    saved = []

    # 07: Architect Blueprint Grid + stat_compare
    im = bg_blueprint_grid()
    d = ImageDraw.Draw(im)
    d.text((W // 2, 130), "WARDENCLYFFE TOWER SCALE", fill=(238, 246, 255), font=load_font(54, True), anchor="mm")
    d.rectangle((W // 2 - 140, 178, W // 2 + 140, 184), fill=(72, 198, 255))
    d.rounded_rectangle((190, 260, 880, 810), radius=22, fill=(10, 26, 46), outline=(88, 176, 232), width=3)
    d.rounded_rectangle((1040, 260, 1730, 810), radius=22, fill=(12, 32, 56), outline=(104, 218, 255), width=4)
    d.text((535, 380), "TOWER HEIGHT", fill=(162, 206, 236), font=load_font(32, True), anchor="mm")
    d.text((535, 560), "57M", fill=(246, 250, 255), font=load_font(150, True), anchor="mm")
    d.text((1385, 380), "POWER TARGET", fill=(112, 216, 255), font=load_font(32, True), anchor="mm")
    d.text((1385, 560), "300KW", fill=(255, 255, 255), font=load_font(120, True), anchor="mm")
    d.rounded_rectangle((280, 700, 790, 728), radius=12, fill=(28, 56, 86))
    d.rounded_rectangle((280, 700, 560, 728), radius=12, fill=(138, 196, 234))
    d.rounded_rectangle((1130, 700, 1640, 728), radius=12, fill=(28, 56, 86))
    d.rounded_rectangle((1130, 700, 1590, 728), radius=12, fill=(72, 198, 255))
    d.ellipse((W // 2 - 42, 493, W // 2 + 42, 577), fill=(12, 28, 48), outline=(242, 178, 68), width=4)
    d.text((W // 2, 535), "VS", fill=(242, 178, 68), font=load_font(30, True), anchor="mm")
    d.text((W // 2, 910), "STYLE: BLUEPRINT GRID (Tech / Science / Scale)", fill=(162, 210, 240), font=load_font(28, True), anchor="mm")
    p7 = os.path.join(out_dir, "07_grid_blueprint_stat.png")
    im.save(p7); saved.append(("07 Blueprint Grid", p7))

    # 08: Warm Cream Graph Paper + Text Highlight Dossier (user loved highlight style!)
    im = bg_cream_graph_paper()
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = 230, 150, 1690, 890
    d.rectangle((x0 + 18, y0 + 22, x1 + 18, y1 + 22), fill=(176, 166, 148))
    d.rectangle((x0, y0, x1, y1), fill=(252, 248, 238), outline=(146, 134, 114), width=4)
    d.text((x0 + 70, y0 + 56), "CASE FILE · 1906 ARCHIVE", fill=(168, 34, 28), font=load_font(28, True))
    d.line((x0 + 70, y0 + 102, x1 - 70, y0 + 102), fill=(168, 34, 28), width=3)
    d.text((x0 + 70, y0 + 135), "Funding Cut Overnight", fill=(28, 24, 22), font=load_font(56, True))
    lines = [
        "When investors learned the tower might transmit",
        "free electricity instead of paid radio messages,",
        "financing stopped suddenly and the steel dome",
        "was scrapped for salvage in nineteen seventeen.",
    ]
    bf = load_font(38, False)
    for i, ln in enumerate(lines):
        ly = y0 + 258 + i * 78
        if i == 1:
            d.rectangle((x0 + 62, ly - 4, x0 + 995, ly + 52), fill=(252, 214, 58))
        d.text((x0 + 70, ly), ln, fill=(32, 28, 26), font=bf)
    d.rectangle((x1 - 310, y1 - 125, x1 - 70, y1 - 50), outline=(178, 30, 26), width=5)
    d.text((x1 - 190, y1 - 88), "ARCHIVED", fill=(178, 30, 26), font=load_font(32, True), anchor="mm")
    d.text((W // 2, 975), "STYLE: CREAM GRAPH PAPER + HIGHLIGHTER (History / Docs)", fill=(96, 82, 66), font=load_font(28, True), anchor="mm")
    p8 = os.path.join(out_dir, "08_grid_cream_highlight_doc.png")
    im.save(p8); saved.append(("08 Cream Graph + Highlight", p8))

    # 09: Slate Charcoal Dot-Grid + Animated Timeline
    im = bg_dark_dot_grid()
    d = ImageDraw.Draw(im)
    d.text((W // 2, 165), "THE FALL OF WARDENCLYFFE", fill=(246, 242, 234), font=load_font(56, True), anchor="mm")
    x_l, x_r, ly_ = 250, 1670, 560
    d.line((x_l, ly_, x_r, ly_), fill=(236, 170, 68), width=8)
    for idx, (yr, lbl) in enumerate([("1899", "Colorado Lab"), ("1901", "Tower Built"), ("1906", "Abandoned"), ("1917", "Scrapped")]):
        ex = x_l + int((x_r - x_l) * idx / 3)
        d.ellipse((ex - 26, ly_ - 26, ex + 26, ly_ + 26), fill=(224, 58, 46), outline=(255, 224, 168), width=4)
        d.text((ex, ly_ - 78), yr, fill=(240, 178, 72), font=load_font(44, True), anchor="mm")
        d.text((ex, ly_ + 78), lbl, fill=(240, 236, 228), font=load_font(30, False), anchor="mm")
    d.text((W // 2, 920), "STYLE: CHARCOAL DOT-GRID DESK (Timelines / Chapters)", fill=(226, 186, 122), font=load_font(28, True), anchor="mm")
    p9 = os.path.join(out_dir, "09_grid_dot_dark_timeline.png")
    im.save(p9); saved.append(("09 Dot-Grid Timeline", p9))

    # 10: Vintage Newsprint Desk + Polaroid Evidence
    im = bg_newsprint_halftone()
    card = Image.new("RGBA", (680, 620), (244, 238, 224, 255))
    dc = ImageDraw.Draw(card)
    dc.rectangle((0, 0, 679, 619), outline=(146, 134, 114), width=4)
    if tesla_img and os.path.isfile(tesla_img):
        card.paste(cover_fit(Image.open(tesla_img).convert("RGB"), 616, 462), (32, 32))
    else:
        dc.rectangle((32, 32, 648, 494), fill=(52, 48, 44))
    dc.text((340, 536), "NIKOLA TESLA", fill=(28, 26, 24), font=load_font(38, True), anchor="mm")
    dc.text((340, 582), "NEW YORK · 1901", fill=(168, 34, 28), font=load_font(24, True), anchor="mm")
    crot = card.rotate(-4.5, resample=Image.Resampling.BICUBIC, expand=True)
    sh = Image.new("RGBA", crot.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 120), mask=crot.split()[3])
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    im_a = im.convert("RGBA")
    im_a.alpha_composite(sh, (220, 185))
    im_a.alpha_composite(crot, (200, 165))
    d = ImageDraw.Draw(im_a)
    d.ellipse((570, 180, 608, 218), fill=(214, 34, 32), outline=(255, 220, 200), width=3)
    d.rectangle((1060, 340, 1070, 660), fill=(182, 34, 28))
    d.text((1106, 365), "NEWSPAPER EVIDENCE", fill=(168, 34, 28), font=load_font(28, True))
    d.text((1106, 428), "Claimed Earth itself\ncould carry wireless\npower across oceans.", fill=(34, 30, 28), font=load_font(42, True), spacing=14)
    d.text((W // 2, 970), "STYLE: VINTAGE NEWSPRINT DESK (Mystery / Archival Photos)", fill=(64, 52, 42), font=load_font(28, True), anchor="mm")
    p10 = os.path.join(out_dir, "10_grid_newsprint_polaroid.png")
    im_a.convert("RGB").save(p10); saved.append(("10 Newsprint Polaroid", p10))

    # 11: Real Hand-Drawn 2D Illustrated Documentary Scene (skills/doc-video-to-2d-animation/scripts/doodle.py)
    sky = doodle.canvas((30, 44, 78), (222, 134, 86), W, H)
    doodle.glow(sky, 1380, 320, 240, (255, 214, 128), alpha=150)
    d = ImageDraw.Draw(sky)
    # Clouds
    for cx, cy, rx, ry, sd in ((340, 220, 160, 44, 2), (760, 175, 130, 36, 5), (1560, 260, 140, 40, 9)):
        doodle.oval(d, cx, cy, rx, ry, (242, 226, 206), width=5, seed=sd)
    # Rolling dark hills
    doodle.shape(d, [(0, 760), (420, 680), (920, 730), (1440, 650), (1920, 710), (1920, 1080), (0, 1080)], (58, 72, 68), width=7, seed=4)
    doodle.shape(d, [(0, 820), (620, 770), (1220, 810), (1920, 760), (1920, 1080), (0, 1080)], (42, 50, 52), width=7, seed=7)
    # Lab building
    doodle.shape(d, [(1060, 680), (1520, 680), (1520, 840), (1060, 840)], (166, 92, 68), width=7, seed=11)
    for wx in (1110, 1220, 1330, 1430):
        doodle.shape(d, [(wx, 720), (wx + 56, 720), (wx + 56, 786), (wx, 786)], (248, 214, 118), width=5, seed=wx)
    # Hand-drawn Wardenclyffe Tower + glowing copper dome + lightning bolts!
    doodle.shape(d, [(730, 810), (880, 320), (940, 320), (1090, 810)], (118, 122, 132), width=8, seed=13)
    for y_bar in (440, 560, 680):
        doodle.line(d, [(790, y_bar), (1030, y_bar)], width=6, seed=y_bar)
    doodle.oval(d, 910, 290, 112, 74, (226, 138, 66), width=8, seed=17)
    doodle.glow(sky, 910, 290, 180, (124, 214, 255), alpha=125)
    d = ImageDraw.Draw(sky)
    doodle.line(d, [(910, 220), (820, 150), (740, 185), (650, 110)], width=7, color=(190, 240, 255), seed=21)
    doodle.line(d, [(980, 240), (1120, 170), (1200, 200), (1310, 120)], width=7, color=(190, 240, 255), seed=22)
    sky = doodle.grain(sky, amount=7)
    ImageDraw.Draw(sky).text((W // 2, 990), "STYLE: HAND-DRAWN 2D DOODLE (doc-video-to-2d-animation)", fill=(246, 240, 228), font=load_font(28, True), anchor="mm")
    p11 = os.path.join(out_dir, "11_doc_doodle_illustrated.png")
    sky.save(p11); saved.append(("11 Hand-Drawn 2D Doodle", p11))

    # 12: Vintage Paper Framed Red-Circle Callout (NO pure black!)
    im = bg_cream_graph_paper()
    im_a = im.convert("RGBA")
    if tower_img and os.path.isfile(tower_img):
        ph = cover_fit(Image.open(tower_img).convert("RGB"), 1260, 740)
    else:
        ph = Image.new("RGB", (1260, 740), (62, 62, 66))
    fr = Image.new("RGBA", (1300, 780), (252, 248, 238, 255))
    fr.paste(ph, (20, 20))
    im_a.alpha_composite(fr, (310, 125))
    d = ImageDraw.Draw(im_a)
    d.rectangle((310, 125, 1610, 905), outline=(146, 134, 114), width=4)
    cx, cy, rad = 960, 390, 175
    d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=(224, 38, 32), width=12)
    d.line((cx + 128, cy - 118, 1320, 220), fill=(224, 38, 32), width=6)
    d.rectangle((1320, 186, 1660, 254), fill=(24, 20, 18), outline=(224, 38, 32), width=4)
    d.text((1490, 220), "57M COPPER DOME", fill=(250, 246, 238), font=load_font(26, True), anchor="mm")
    d.text((W // 2, 985), "STYLE: FRAMED GRAPH-PAPER RED CIRCLE (Investigative Callout)", fill=(96, 82, 66), font=load_font(28, True), anchor="mm")
    p12 = os.path.join(out_dir, "12_red_circle_framed_grid.png")
    im_a.convert("RGB").save(p12); saved.append(("12 Framed Red Circle", p12))
    return saved


def snapshot_builtin_2d_skills(out_dir: str):
    specs = [
        ("01 Vox Paper Collage", "vox", 3.2, {"title": ["Why Tesla", "built a tower"], "highlight": "tower", "label": "57 m tall", "region": "NY", "from": "EUROPE", "to": "USA"}),
        ("02 Breakdown 3D", "breakdown", 3.8, {"title": "Device", "subtitle": "Exploded view"}),
        ("03 Graph Paper Chart", "graph", 3.6, {"label": "Project Cost (USD)", "values": [15, 38, 62, 95, 130, 185], "labels": ["1901", "1902", "1903", "1904", "1905", "1906"], "final": 185000, "prefix": "$", "dark": False}),
        ("04 Kurzgesagt Vector", "kurzgesagt", 2.8, {"lines": ["Could every planet fit", "between Earth and the Moon?", "At its farthest, yes."], "tag": "They all fit"}),
        ("05 Map-Route 3D", "map-route", 3.8, {"destination": "Wardenclyffe Lab", "minutes": 9, "distance": 2.8, "unit": "km"}),
        ("06 Anthropic Horizon", "anthropic", 3.2, {"title": "Keep going", "worlds": ["savanna", "steppe", "sea", "dune", "orbit", "mars"], "grain": 1}),
    ]
    saved = []
    for label, skill, t_snap, spec in specs:
        sp = os.path.abspath(os.path.join(out_dir, f"spec_{skill}.json"))
        out_base = os.path.abspath(os.path.join(out_dir, f"skill_{skill}"))
        spec_c = dict(spec)
        spec_c["out"] = out_base + ".mp4"
        with open(sp, "w", encoding="utf-8") as f:
            json.dump(spec_c, f)
        builder = os.path.join(ROOT, "pipelines", "2d_skills", skill, "build.py")
        try:
            subprocess.check_call([sys.executable, builder, sp, "--snap", str(t_snap)], timeout=300)
            snaps_dir = out_base + ".snaps"
            pngs = sorted([f for f in os.listdir(snaps_dir) if f.endswith(".png")]) if os.path.isdir(snaps_dir) else []
            if pngs:
                fp = os.path.join(snaps_dir, pngs[-1])
                print(f"[SKILL SNAP OK] {skill} -> {fp}", flush=True)
                saved.append((label, fp))
            else:
                print(f"[SKILL SNAP EMPTY] {skill}", flush=True)
        except Exception as e:
            print(f"[SKILL SNAP ERR] {skill}: {e}", flush=True)
    return saved


def make_contact_sheet(items, out_jpg, cols=3, rows=2, tile_w=640, tile_h=400):
    pad = 12
    bar = 44
    canvas = Image.new("RGB", (cols * tile_w + (cols + 1) * pad, rows * (tile_h + bar) + (rows + 1) * pad), (18, 22, 28))
    d = ImageDraw.Draw(canvas)
    f = load_font(24, True)
    for idx, (label, fp) in enumerate(items[: cols * rows]):
        r, c = divmod(idx, cols)
        x = pad + c * (tile_w + pad)
        y = pad + r * (tile_h + bar + pad)
        d.rectangle((x, y, x + tile_w, y + bar), fill=(30, 38, 48))
        d.text((x + tile_w // 2, y + bar // 2), label, fill=(246, 224, 152), font=f, anchor="mm")
        if fp and os.path.isfile(fp):
            im = Image.open(fp).convert("RGB")
            # Preserve portrait 2d_skills aspect nicely inside tile with matching soft background
            im.thumbnail((tile_w, tile_h), Image.Resampling.LANCZOS)
            bg = Image.new("RGB", (tile_w, tile_h), (28, 34, 42))
            bg.paste(im, ((tile_w - im.width) // 2, (tile_h - im.height) // 2))
            canvas.paste(bg, (x, y + bar))
    canvas.save(out_jpg, quality=92)
    print(f"[SHEET] Saved {out_jpg} ({len(items)} items)", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="out/gallery")
    p.add_argument("--tesla", default="assets/evidence_photos/wiki_01_nikola_tesla.jpg")
    p.add_argument("--tower", default="assets/evidence_photos/wiki_02_wardenclyffe_tower.jpg")
    args = p.parse_args()
    os.makedirs(args.out, exist_ok=True)

    custom_items = build_custom_showcases(args.out, args.tesla, args.tower)
    make_contact_sheet(custom_items, os.path.join(args.out, "sheet_creator_backgrounds.jpg"), cols=3, rows=2, tile_w=640, tile_h=360)

    skill_items = snapshot_builtin_2d_skills(args.out)
    if skill_items:
        make_contact_sheet(skill_items, os.path.join(args.out, "sheet_2d_skills.jpg"), cols=3, rows=2, tile_w=460, tile_h=680)


if __name__ == "__main__":
    main()
