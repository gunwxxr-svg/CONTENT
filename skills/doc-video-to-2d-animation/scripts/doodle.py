"""Flat hand-drawn helpers for building scene art with PIL (vertical 1080x1920 or landscape 1920x1080)."""
import random, numpy as np
from PIL import Image, ImageDraw, ImageFilter
W, H = 1080, 1920
INK = (38, 30, 28)

def canvas(top, bottom, w=None, h=None):
    """Gradient canvas. Default 1080x1920 (vertical); canvas(a, b, 1920, 1080) for landscape."""
    w, h = w or W, h or H
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top) * (1 - t) + np.array(bottom) * t
    return Image.fromarray(np.repeat(a, w, 1).astype(np.uint8))

def _wobble(pts, j=3, step=18, seed=1):
    r = random.Random(seed); out = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        n = max(1, int(((x2-x1)**2 + (y2-y1)**2) ** .5 // step))
        for i in range(n):
            out.append((x1+(x2-x1)*i/n + r.uniform(-j, j), y1+(y2-y1)*i/n + r.uniform(-j, j)))
    out.append(pts[-1]); return out

def line(d, pts, width=7, color=INK, seed=1):
    d.line(_wobble(pts, seed=seed), fill=color, width=width, joint="curve")

def shape(d, pts, fill, width=7, seed=1):
    p = _wobble(list(pts) + [pts[0]], seed=seed)
    d.polygon(p, fill=fill); d.line(p, fill=INK, width=width, joint="curve")

def oval(d, cx, cy, rx, ry, fill, width=7, seed=1):
    a = np.linspace(0, 2*np.pi, 40)
    shape(d, [(cx+rx*np.cos(t), cy+ry*np.sin(t)) for t in a[:-1]], fill, width, seed)

def glow(img, cx, cy, radius, color, alpha=120):
    g = Image.new("L", img.size, 0)
    ImageDraw.Draw(g).ellipse((cx-radius, cy-radius, cx+radius, cy+radius), fill=alpha)
    img.paste(Image.new("RGB", img.size, color), (0, 0), g.filter(ImageFilter.GaussianBlur(radius/2)))

def grain(img, amount=7):
    a = np.asarray(img).astype(np.int16)
    n = np.random.default_rng(3).integers(-amount, amount+1, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a+n, 0, 255).astype(np.uint8))
