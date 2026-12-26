#!/usr/bin/env python3
"""Render 2D scenes (images -> animated MP4): python3 render.py job.json  (job format in SKILL.md)."""
import sys, os, re, json, glob, zlib, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
LATIN = "/usr/share/fonts/truetype/google-fonts/ofl/comicrelief/ComicRelief-Bold.ttf"
INDIC = "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"
CREAM = (255, 248, 228, 255)

def secs(s):
    p = s.replace(",", ".").split(":")
    return sum(float(v) * 60**i for i, v in enumerate(reversed(p)))

def read_lyrics(path, total_end):
    raw = open(path, encoding="utf-8-sig").read()
    out = []
    if "-->" in raw:
        for block in re.split(r"\n\s*\n", raw.replace("\r", "")):
            ls = block.strip().split("\n")
            for i, l in enumerate(ls):
                if "-->" in l:
                    a, b = l.split("-->")
                    out.append([secs(a.strip()), secs(b.strip().split()[0]), " ".join(ls[i+1:])])
                    break
    else:
        for l in raw.splitlines():
            m = re.match(r"\s*\[(\d+:\d+(?:\.\d+)?)\](.*)", l)
            if m:
                out.append([secs(m[1]), None, m[2].strip()])
        out.sort(key=lambda x: x[0])
        for i, x in enumerate(out):
            x[1] = out[i+1][0] if i+1 < len(out) else total_end
    return [x for x in out if x[2]]

G = "/usr/share/fonts/truetype/google-fonts/"
# name: (font, uppercase, fill, outline, effect, wobble, tilt)
STYLES = {
    "chalk":  (LATIN, False, CREAM, None, "shadow", 2.5, 2),
    "poster": (G+"ofl/anton/*.ttf", True, (255,214,70,255), (30,20,20,255), "shadow", 0, 4),
    "dreamy": (G+"Lora-Italic-Variable.ttf", False, (255,236,240,255), None, "glow", 0, 0),
    "marker": (G+"ofl/archivoblack/*.ttf", True, (255,255,255,255), (25,22,30,255), "shadow", 3.5, 6),
    "sketch": (LATIN, True, (0,0,0,0), CREAM, "shadow", 3, 3),
    "tiles":  (G+"ofl/anton/*.ttf", True, (255,255,255,255), None, "shadow", 0, 0),
    "retro":  (G+"Poppins-BoldItalic.ttf", False, (255,244,214,255), None, "retro", 0, 3),
}

def wobble(im, amp, seed):
    a = np.asarray(im); h, w = a.shape[:2]
    rng = np.random.default_rng(seed)
    def noise():
        n = rng.uniform(-amp, amp, (h//14+2, w//14+2)).astype(np.float32)
        return cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)
    x, y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    return Image.fromarray(cv2.remap(a, x+noise(), y+noise(), cv2.INTER_LINEAR))

def font(word, size, path):
    if any("\u0900" <= c <= "\u0d7f" for c in word):
        return ImageFont.truetype(INDIC, size)
    return ImageFont.truetype(path, size)

def word_layers(text, cx, cy, style, path, size=96):
    _, upper, fill, outline, effect, amp, tilt = STYLES[style]
    if upper: text = text.upper()
    rows, row, width = [], [], 0
    for w in text.split():
        f = font(w, size, path); ww = f.getlength(w)
        if row and width + ww > int(W*0.8):
            rows.append(row); row, width = [], 0
        row.append((w, f, ww)); width += ww + 34
    rows.append(row)
    layers, y, n = [], cy - len(rows) * size * 1.35 / 2, 0
    for r in rows:
        x = cx - (sum(a[2] for a in r) + 34*(len(r)-1)) / 2
        for w, f, ww in r:
            im = Image.new("RGBA", (int(ww)+70, int(size*1.9)), (0, 0, 0, 0))
            d = ImageDraw.Draw(im); pos = (35, size*0.3)
            if style == "tiles" and n == 0:
                chars = [w] if any("\u0900" <= c <= "\u0d7f" for c in w) else list(w)
                cw = [max(f.getlength(c)+34, size*0.95) for c in chars]
                im = Image.new("RGBA", (int(sum(cw)+8*len(cw))+70, int(size*1.9)), (0, 0, 0, 0))
                d = ImageDraw.Draw(im); cx0 = 35
                for c, q in zip(chars, cw):
                    d.rectangle((cx0, size*0.3, cx0+q, size*1.6), fill=(190, 24, 34, 240), outline=(255, 215, 205, 255), width=4)
                    d.text((cx0+q/2, size*0.95), c, font=f, fill=fill, anchor="mm")
                    cx0 += q + 8
                ww = im.width - 70
                layers.append((im, int(cx - ww/2)-35, int(y)))
                x = cx - (sum(a[2] for a in r[1:]) + 34*max(len(r)-2, 0)) / 2
                y += size * 1.45; n += 1
                continue
            if effect == "retro":
                d.text((pos[0]+8, pos[1]+8), w, font=f, fill=(214, 74, 96, 255))
            d.text(pos, w, font=f, fill=fill, stroke_width=4 if outline else 0, stroke_fill=outline)
            if amp: im = wobble(im, amp, n)
            if tilt: im = im.rotate(tilt if n % 2 else -tilt, Image.BICUBIC)
            glow = effect == "glow"
            col = (255, 110, 160) if glow else (0, 0, 0)
            sh = Image.new("RGBA", im.size, col + (0,))
            sh.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(10 if glow else 7)).point(lambda a: min(255, int(a*(1.6 if glow else .65)))))
            sh.alpha_composite(im)
            layers.append((sh, int(x)-35, int(y)))
            x += ww + 34; n += 1
        y += size * 1.35
    return layers

def paste(base, layer, x, y, alpha):
    if alpha <= 0: return
    if alpha < 1:
        layer = layer.copy(); layer.putalpha(layer.getchannel("A").point(lambda a: int(a*alpha)))
    base.paste(layer, (x, y), layer)

def load_scene(path):
    im = Image.open(path).convert("RGB")
    if abs(im.width/im.height - W/H) < 0.05:
        return np.asarray(ImageOps.fit(im, (W, H)))
    bg = ImageOps.fit(im, (W, H)).filter(ImageFilter.GaussianBlur(35))
    fg = ImageOps.contain(im, (W, H))
    bg.paste(fg, ((W-fg.width)//2, (H-fg.height)//2))
    return np.asarray(bg)

def camera(img, p, zoom_in):
    z = 1.0 + 0.09 * (p if zoom_in else 1 - p)
    M = np.float32([[z, 0, W/2*(1-z)], [0, z, H/2*(1-z)]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def main(job_path):
    global W, H
    job = json.load(open(job_path, encoding="utf-8"))
    if job.get("format") == "landscape": W, H = 1920, 1080
    root = os.path.dirname(os.path.abspath(job_path))
    rel = lambda p: p if os.path.isabs(p) else os.path.join(root, p)
    start, dur = secs(str(job.get("start", 0))), float(job["duration"])
    scenes = job["scenes"]
    imgs = [load_scene(rel(s["image"])) for s in scenes]
    handle = job.get("handle", "@exoticmxsic")
    cx0, ty0 = W // 2, int(H * 0.22)

    seed = zlib.crc32(os.path.basename(job.get("audio") or job.get("captions") or job.get("lyrics") or "x").encode())
    style = job.get("style") or list(STYLES)[seed % len(STYLES)]
    own = sorted(glob.glob(os.path.join(HERE, "..", "assets", "fonts", "*.[ot]tf")))
    if job.get("font"): path = rel(job["font"])
    elif own: path = own[seed % len(own)]
    else: path = glob.glob(STYLES[style][0])[0]
    print("style:", style, "| font:", os.path.basename(path))
    lines = []
    cap_file = job.get("captions") or job.get("lyrics")
    if cap_file:
        for a, b, t in read_lyrics(rel(cap_file), start+dur):
            a, b = a-start, b-start
            if b <= 0 or a >= dur: continue
            sc = next((s for s in scenes if s["start"] <= max(a, 0) < s["end"]), scenes[-1])
            x, y = sc.get("text_pos", [cx0, ty0])
            lines.append((a, b, word_layers(t, x, y, style, path)))

    for sc in scenes:
        if sc.get("caption"):
            x, y = sc.get("text_pos", [cx0, ty0])
            lines.append((sc["start"] + 0.3, sc["end"] - 0.2, word_layers(sc["caption"], x, y, style, path, sc.get("size", 96))))
    if job.get("title"):
        ty = scenes[0].get("text_pos", [cx0, ty0])[1]
        tl = word_layers(job["title"], cx0, ty, "tiles", glob.glob(STYLES["tiles"][0])[0], 170)
        if job.get("subtitle"):
            tl += word_layers(job["subtitle"], cx0, ty+190, "poster", glob.glob(STYLES["poster"][0])[0], 58)
        lines.append((0, float(job.get("title_end", 3.5)), tl))
    mark = end = None
    if handle:
        hf = ImageFont.truetype(LATIN, 28)
        mark = Image.new("RGBA", (int(hf.getlength(handle))+30, 50), (0, 0, 0, 0))
        ImageDraw.Draw(mark).text((mark.width/2, 25), handle, font=hf, fill=CREAM, anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0, 150))
        end = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(end).text((W//2, int(H*0.47)), handle, font=ImageFont.truetype(LATIN, 56), fill=CREAM, anchor="mm")
        lo = H - 520 if H > W else H - 140
        spots = [(W-mark.width-30, 130 if H > W else 40), (40, lo), (W-mark.width-30, lo), (40, 130 if H > W else 40)]

    out = rel(job.get("out", "reel.mp4"))
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if job.get("audio"):
        cmd += ["-ss", str(start), "-t", str(dur), "-i", rel(job["audio"]), "-map", "0:v", "-map", "1:a",
                "-af", f"afade=t=out:st={max(dur-1.5, 0)}:d=1.5", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-t", str(dur), "-movflags", "+faststart", out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def bg(i, t):
        s = scenes[i]
        fr = camera(imgs[i], min(max((t-s["start"])/(s["end"]-s["start"]), 0), 1), i % 2 == 0)
        if s.get("shake"):
            M = np.float32([[1.03, 0, -16 + 12*np.sin(t*47)], [0, 1.03, -29 + 9*np.sin(t*61)]])
            fr = cv2.warpAffine(fr, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        return fr

    for n in range(int(dur*FPS)):
        t = n / FPS
        i = next((k for k, s in enumerate(scenes) if s["start"] <= t < s["end"]), len(scenes)-1)
        fr = bg(i, t)
        since = t - scenes[i]["start"]
        if i and since < 0.35:
            a = since / 0.35
            fr = cv2.addWeighted(fr, a, bg(i-1, t), 1-a, 0)
        im = Image.fromarray(fr)
        for a, b, layers in lines:
            if a <= t < b:
                step = min(0.45, (b-a)*0.6/len(layers))
                for k, (l, x, y) in enumerate(layers):
                    al = min((t-a-k*step)/0.18, (b-t)/0.15, 1)
                    paste(im, l, x, int(y + 14*(1-max(min(al, 1), 0))), al)
        if mark: paste(im, mark, *spots[int(t//5) % 4], 0.85)
        e = (t - (dur - 1.8)) / 0.8
        if e > 0 and job.get("end_card", True):
            e = min(e, 1)
            im = Image.blend(im, Image.new("RGB", (W, H), (10, 8, 14)), 0.82*e)
            if end: paste(im, end, 0, 0, e)
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    if ff.wait(): sys.exit("ffmpeg failed")
    print(out)

if __name__ == "__main__":
    main(sys.argv[1])
