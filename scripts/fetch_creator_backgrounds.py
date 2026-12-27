"""Fetch REAL 2K CC0 creator backgrounds (Poly Haven) + generate Cream Graph & Vintage Newsprint.

NO Blueprint Grid (07), NO Dot-Grid (09), NO plain black backgrounds!
All downloaded textures are 100% CC0 Public Domain (safe for monetized YouTube/Instagram).

Usage:
  python3 scripts/fetch_creator_backgrounds.py --out assets/creator_backgrounds
"""
import argparse
import json
import math
import os
import random
import urllib.request
from PIL import Image, ImageDraw, ImageFilter, ImageFont

UA = "RelateFilesDocBot/1.0"

# Real CC0 Poly Haven texture IDs (resolved dynamically via Poly Haven API, never hardcoded stale links)
POLYHAVEN_TEXTURES = [
    ("bg_walnut_desk", "wood_table", "Warm walnut wooden desk (Vox/mystery cut-outs)"),
    ("bg_dark_wood_table", "wood_table_001", "Rich dark varnished desk (Polaroids & dossiers)"),
    ("bg_deep_wood", "dark_wood", "Moody dark timber table (archival photos)"),
    ("bg_dark_planks", "dark_wooden_planks", "Weathered dark wood planks (historical docs)"),
    ("bg_concrete_wall", "concrete_wall_008", "Textured concrete/stone wall (modern tech/crime)"),
    ("bg_grey_plaster", "grey_plaster", "Muted gallery plaster wall (clean editorial photos)"),
    ("bg_brown_leather", "brown_leather", "Vintage leather desk mat (biographies/cases)"),
    ("bg_linen_fabric", "fabric_pattern_07", "Soft woven editorial cloth (subtle warm backdrop)"),
]


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def download_tex(ph_id: str, out_path: str) -> bool:
    info = fetch_json(f"https://api.polyhaven.com/files/{ph_id}")
    diff = info.get("Diffuse") or info.get("col_01") or info.get("albedo") or {}
    if not diff:
        for k, v in info.items():
            if any(w in k.lower() for w in ("diff", "col", "albedo")):
                diff = v
                break
    url = ((diff.get("2k") or diff.get("1k") or {}).get("jpg") or {}).get("url")
    if not url:
        return False
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r, open(out_path, "wb") as f:
        f.write(r.read())
    # Resize cleanly to 1920x1080 cover crop with gentle vignette for instant video use
    im = Image.open(out_path).convert("RGB")
    tw, th = 1920, 1080
    sc = max(tw / im.width, th / im.height)
    im = im.resize((max(tw, int(im.width * sc)), max(th, int(im.height * sc))), Image.Resampling.LANCZOS)
    im = im.crop(((im.width - tw) // 2, (im.height - th) // 2, (im.width - tw) // 2 + tw, (im.height - th) // 2 + th))
    im.save(out_path, quality=90)
    return True


def add_grain_vignette(img: Image.Image, amt=6, strength=0.30) -> Image.Image:
    import numpy as np
    a = np.asarray(img.convert("RGB")).astype(np.int16)
    n = np.random.default_rng(11).integers(-amt, amt + 1, a.shape[:2])[..., None]
    g = Image.fromarray(np.clip(a + n, 0, 255).astype(np.uint8))
    mw, mh = 240, 135
    mask = Image.new("L", (mw, mh), 255)
    px = mask.load()
    for y in range(mh):
        dy = (y / mh - 0.5) * 2.0
        for x in range(mw):
            dx = (x / mw - 0.5) * 2.0
            r = math.sqrt(dx * dx * 0.9 + dy * dy * 1.1)
            px[x, y] = max(118, min(255, int(255 * (1.0 - strength * max(0.0, r - 0.35) ** 1.5))))
    return Image.composite(g, Image.new("RGB", g.size, (18, 16, 14)), mask.resize(g.size, Image.Resampling.BILINEAR))


def gen_cream_graph(out_path: str):
    W, H = 1920, 1080
    img = Image.new("RGB", (W, H), (239, 232, 216))
    d = ImageDraw.Draw(img)
    for x in range(0, W, 36):
        col = (196, 186, 166) if x % 180 == 0 else (218, 210, 192)
        d.line((x, 0, x, H), fill=col, width=2 if x % 180 == 0 else 1)
    for y in range(0, H, 36):
        col = (196, 186, 166) if y % 180 == 0 else (218, 210, 192)
        d.line((0, y, W, y), fill=col, width=2 if y % 180 == 0 else 1)
    d.line((110, 0, 110, H), fill=(212, 118, 108), width=3)
    add_grain_vignette(img, 6, 0.24).save(out_path, quality=92)


def gen_newsprint(out_path: str):
    W, H = 1920, 1080
    img = Image.new("RGB", (W, H), (222, 212, 192))
    d = ImageDraw.Draw(img)
    rng = random.Random(21)
    for col in range(5):
        x0 = 70 + col * 360
        if col > 0:
            d.line((x0 - 20, 60, x0 - 20, H - 60), fill=(176, 166, 148), width=2)
        for y in range(80, H - 80, 22):
            d.line((x0, y, x0 + rng.randint(210, 310), y), fill=(198, 188, 170), width=4)
    img = Image.blend(img, Image.new("RGB", (W, H), (42, 36, 30)), 0.14)
    add_grain_vignette(img, 8, 0.32).save(out_path, quality=92)


def build_sheet(items, out_jpg):
    if not items:
        return
    cols, tw, th, pad, bar = 5, 384, 216, 10, 34
    rows = math.ceil(len(items) / cols)
    c = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * (th + bar) + (rows + 1) * pad), (22, 26, 32))
    d = ImageDraw.Draw(c)
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    except Exception:
        f = ImageFont.load_default()
    for i, (lbl, fp) in enumerate(items):
        r, col = divmod(i, cols)
        x = pad + col * (tw + pad)
        y = pad + r * (th + bar + pad)
        d.rectangle((x, y, x + tw, y + bar), fill=(36, 44, 54))
        d.text((x + tw // 2, y + bar // 2), lbl, fill=(244, 222, 150), font=f, anchor="mm")
        im = Image.open(fp).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        c.paste(im, (x, y + bar))
    c.save(out_jpg, quality=92)
    print(f"[BG SHEET] Saved -> {out_jpg}", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="assets/creator_backgrounds")
    args = p.parse_args()
    os.makedirs(args.out, exist_ok=True)
    saved = []

    for fname, ph_id, desc in POLYHAVEN_TEXTURES:
        out_p = os.path.join(args.out, f"{fname}.jpg")
        try:
            if download_tex(ph_id, out_p):
                print(f"[BG OK] {fname} ({ph_id}) — {desc}", flush=True)
                saved.append((fname, out_p))
            else:
                print(f"[BG MISS] {fname} ({ph_id})", flush=True)
        except Exception as e:
            print(f"[BG WARN] {fname}: {e}", flush=True)

    # Always generate confirmed Cream Graph (08) & Vintage Newsprint (10)
    cg = os.path.join(args.out, "bg_cream_graph.jpg")
    np_ = os.path.join(args.out, "bg_newsprint.jpg")
    gen_cream_graph(cg); saved.append(("bg_cream_graph", cg))
    gen_newsprint(np_); saved.append(("bg_newsprint", np_))

    with open(os.path.join(args.out, "manifest.json"), "w") as f:
        json.dump([{"name": n, "path": p_} for n, p_ in saved], f, indent=2)
    build_sheet(saved, os.path.join(args.out, "creator_backgrounds_sheet.jpg"))
    print(f"[BG DONE] {len(saved)} tactile creator backgrounds ready in {args.out}", flush=True)


if __name__ == "__main__":
    main()
