"""RelateFiles v3 PRO Documentary Director & Compositor (ZERO Slideshow!).

Combines ALL real upgrades on GitHub Actions CPU (NO Colab/Kaggle required):
  1. Single continuous 1:23 cloned Hindi narration (`words_v3.json` via faster-whisper!)
  2. REAL moving V1 3D Studio v6 clip (frame-by-frame Blender 5.2.6 motion — NO static PNG puppet!)
  3. REAL moving Archive.org historical video B-roll clips!
  4. REAL 2.5D Depth Parallax (`cv2.remap` driven by AI depth map / MiDaS ONNX or edge-aware depth!)
  5. Animated Red-String Evidence Corkboard (4 real photos pinned + glowing crimson yarn drawing live!)
  6. Real-time keyword POP callouts synced EXACTLY to spoken words (`words_v3.json`) — NO full captions!
  7. Rapid dynamic documentary cuts every ~2.8–4.8 seconds + warm flash/light-leak transitions + 35mm grain!
  8. Timestamp-accurate Foley SFX (`whoosh`, `shutter`, `paper_tear`, `stamp_thud`, `bass_boom`) + auto-ducked BGM (-14 LUFS)!
"""
import argparse
import json
import math
import os
import random
import subprocess
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def ease_out_cubic(t):
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def ease_out_back(t):
    t = clamp(t)
    c1, c3 = 1.70158, 2.70158
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def ease_in_out(t):
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def load_font(sz, bold=True):
    paths = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold else ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for fp in paths:
        if os.path.isfile(fp):
            return ImageFont.truetype(fp, max(10, int(sz)))
    return ImageFont.load_default()


def fit_font(txt, max_w, start_sz, bold=True, min_sz=18):
    sz = int(start_sz)
    while sz > min_sz:
        f = load_font(sz, bold)
        bb = f.getbbox(str(txt))
        if bb[2] - bb[0] <= max_w:
            return f
        sz -= 2
    return load_font(min_sz, bold)


def cover_fit_np(img_bgr: np.ndarray, W: int, H: int) -> np.ndarray:
    sh, sw = img_bgr.shape[:2]
    sr, tr = sw / max(1, sh), W / H
    if sr > tr:
        nw = int(sh * tr)
        x0 = (sw - nw) // 2
        crop = img_bgr[:, x0:x0 + nw]
    else:
        nh = int(sw / tr)
        y0 = max(0, min(sh - nh, int((sh - nh) * 0.30)))
        crop = img_bgr[y0:y0 + nh, :]
    return cv2.resize(crop, (W, H), interpolation=cv2.INTER_LANCZOS4)


def compute_pseudo_depth(img_bgr: np.ndarray, midas_sess=None) -> np.ndarray:
    """Compute smooth 0..1 monocular depth map (uses MiDaS ONNX if available, else sharp edge-saliency depth!)."""
    H, W = img_bgr.shape[:2]
    if midas_sess is not None:
        try:
            rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
            inp = cv2.resize(rgb, (256, 256), interpolation=cv2.INTER_CUBIC)
            mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
            std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
            inp = ((inp - mean) / std).transpose(2, 0, 1)[None, ...]
            name = midas_sess.get_inputs()[0].name
            out = midas_sess.run(None, {name: inp})[0][0]
            out = cv2.resize(out, (W, H), interpolation=cv2.INTER_CUBIC)
            mn, mx = float(out.min()), float(out.max())
            d = (out - mn) / max(1e-5, mx - mn)
            return cv2.GaussianBlur(d.astype(np.float32), (31, 31), 0)
        except Exception as e:
            print(f"[DEPTH WARN] MiDaS fallback: {e}", flush=True)
    # Fast edge+center+luminance foreground depth map (crisp 3D parallax!)
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    radial = 1.0 - np.clip(np.sqrt(((xx - W * 0.5) / (W * 0.55)) ** 2 + ((yy - H * 0.42) / (H * 0.58)) ** 2), 0, 1)
    edges = cv2.Sobel(gray, cv2.CV_32F, 1, 1, ksize=3)
    sal = cv2.GaussianBlur(np.abs(edges), (45, 45), 0)
    sal = sal / max(1e-4, float(sal.max()))
    depth = np.clip(0.55 * radial + 0.30 * sal + 0.15 * (1.0 - np.abs(gray - 0.45)), 0, 1)
    return cv2.GaussianBlur(depth.astype(np.float32), (29, 29), 0)


def render_parallax_frame(img_bgr: np.ndarray, depth: np.ndarray, u: float, mode: str) -> np.ndarray:
    """TRUE 2.5D DepthFlow-style perspective camera shift via cv2.remap (smooth floating-point sub-pixel!)."""
    H, W = img_bgr.shape[:2]
    eu = ease_in_out(u)
    base_zoom = 1.12
    if mode == "orbit_left":
        tx = (0.5 - eu) * 34.0
        ty = math.sin(eu * math.pi) * -10.0
        zm = base_zoom + 0.05 * eu
    elif mode == "orbit_right":
        tx = (eu - 0.5) * 34.0
        ty = math.sin(eu * math.pi) * 8.0
        zm = base_zoom + 0.04 * eu
    elif mode == "dolly_out":
        tx = (eu - 0.5) * 14.0
        ty = -8.0 * (1.0 - eu)
        zm = base_zoom + 0.09 * (1.0 - eu)
    else:  # dolly_in
        tx = math.sin(eu * math.pi) * 12.0
        ty = -6.0 * eu
        zm = base_zoom + 0.10 * eu

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W * 0.5, H * 0.48
    # Foreground pixels (depth ~ 1) shift MUCH more than background pixels (depth ~ 0) -> real 3D parallax!
    shift_scale = (depth - 0.35)
    map_x = (xx - cx) / zm + cx + tx * shift_scale
    map_y = (yy - cy) / zm + cy + ty * shift_scale
    warped = cv2.remap(img_bgr, map_x, map_y, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
    return warped


def load_video_frames(mp4_p: str, W: int, H: int, max_frames: int = 240) -> list[np.ndarray]:
    if not mp4_p or not os.path.isfile(mp4_p):
        return []
    cap = cv2.VideoCapture(mp4_p)
    frames = []
    while len(frames) < max_frames:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(cover_fit_np(fr, W, H))
    cap.release()
    return frames


def add_cinema_polish(bgr: np.ndarray, vig: np.ndarray, grain_rng: np.random.Generator, flash: float = 0.0) -> np.ndarray:
    """Subtle documentary 35mm grain + vignette + optional warm light-leak flash on cut!"""
    out = bgr.astype(np.float32) * vig
    # Subtle organic film grain
    grain = grain_rng.normal(0.0, 3.2, (bgr.shape[0] // 2, bgr.shape[1] // 2, 1)).astype(np.float32)
    grain = cv2.resize(grain, (bgr.shape[1], bgr.shape[0]), interpolation=cv2.INTER_NEAREST)[..., None]
    out += grain
    if flash > 0.01:
        # Warm golden-red documentary film burn flash
        burn = np.array([28.0, 76.0, 175.0], dtype=np.float32) * flash
        out = out + burn
    return np.clip(out, 0, 255).astype(np.uint8)


def draw_keyword_pop(pil_im: Image.Image, text: str, local_t: float, total_dur: float, style: str = "corner") -> Image.Image:
    """Crisp editorial single-keyword pop-in (NO full subtitles/captions!)."""
    if local_t < 0 or local_t > total_dur:
        return pil_im
    W, H = pil_im.size
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    p_in = ease_out_back(local_t / 0.22)
    p_out = clamp((total_dur - local_t) / 0.22)
    alpha = int(245 * clamp(p_in) * p_out)
    if alpha < 10:
        return pil_im
    if style == "stamp":
        f = fit_font(text, int(W * 0.42), 54, True)
        tw = d.textbbox((0, 0), text, font=f)[2] + 56
        th = 84
        sm = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        ds = ImageDraw.Draw(sm)
        ds.rectangle((4, 4, tw - 5, th - 5), fill=(182, 34, 26, int(alpha * 0.88)), outline=(252, 238, 224, alpha), width=4)
        ds.text((tw // 2, th // 2), text, fill=(252, 248, 240, alpha), font=f, anchor="mm")
        sc = 0.82 + 0.18 * clamp(p_in)
        sm = sm.rotate(-4.5, resample=Image.Resampling.BICUBIC, expand=True)
        sm = sm.resize((int(sm.width * sc), int(sm.height * sc)), Image.Resampling.BICUBIC)
        ov.alpha_composite(sm, (int(W * 0.68 - sm.width // 2), int(H * 0.20 - sm.height // 2)))
    else:
        f = fit_font(text, int(W * 0.46), 34, True)
        tw = d.textbbox((0, 0), text, font=f)[2] + 44
        th = 58
        x0 = int(52 + (1.0 - clamp(p_in)) * -28)
        y0 = int(H - 114)
        d.rectangle((x0, y0, x0 + tw, y0 + th), fill=(16, 16, 18, int(alpha * 0.84)))
        d.rectangle((x0, y0, x0 + 7, y0 + th), fill=(224, 58, 44, alpha))
        d.text((x0 + 24, y0 + th // 2), text, fill=(248, 244, 234, alpha), font=f, anchor="lm")
    return Image.alpha_composite(pil_im.convert("RGBA"), ov).convert("RGB")


def render_corkboard_beat(photos: list[np.ndarray], labels: list[str], u: float, W: int, H: int, wood_bg: Image.Image) -> Image.Image:
    """Animated 4-photo mystery corkboard with glowing crimson yarn drawing live between clues!"""
    base = wood_bg.copy().convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    slots = [
        (int(W * 0.19), int(H * 0.30), -4.5),
        (int(W * 0.47), int(H * 0.24),  2.8),
        (int(W * 0.77), int(H * 0.33), -3.2),
        (int(W * 0.50), int(H * 0.69),  2.0),
    ]
    pw, ph = int(W * 0.23), int(H * 0.33)
    # Draw glowing red strings connecting clues progressively!
    edges = [(0, 1), (1, 2), (2, 3), (3, 0)]
    for idx, (a, b) in enumerate(edges):
        seg_u = clamp((u - 0.14 - idx * 0.15) / 0.16)
        if seg_u > 0:
            x0, y0, _ = slots[a]
            x1, y1, _ = slots[b]
            xm, ym = x0 + (x1 - x0) * seg_u, y0 + (y1 - y0) * seg_u
            d.line((x0, y0, xm, ym), fill=(224, 38, 30, 235), width=5)
    # Draw pinned photos popping in one by one
    for i, (cx, cy, ang) in enumerate(slots):
        if i >= len(photos):
            break
        pu = ease_out_back((u - i * 0.10) / 0.22)
        if pu <= 0.02:
            continue
        card = Image.new("RGBA", (pw, ph), (242, 236, 222, 255))
        dc = ImageDraw.Draw(card)
        im_p = Image.fromarray(cv2.cvtColor(cover_fit_np(photos[i], pw - 20, ph - 52), cv2.COLOR_BGR2RGB))
        card.paste(im_p, (10, 10))
        lbl = labels[i] if i < len(labels) else ""
        dc.text((pw // 2, ph - 22), lbl, fill=(26, 22, 20, 255), font=fit_font(lbl, pw - 20, 19, True), anchor="mm")
        card = card.rotate(ang, resample=Image.Resampling.BICUBIC, expand=True)
        sc = 0.85 + 0.15 * clamp(pu)
        card = card.resize((int(card.width * sc), int(card.height * sc)), Image.Resampling.BICUBIC)
        ov.alpha_composite(card, (cx - card.width // 2, cy - card.height // 2))
        d.ellipse((cx - 9, cy - card.height // 2 + 12, cx + 9, cy - card.height // 2 + 30), fill=(214, 36, 28, 255))
    return Image.alpha_composite(base, ov).convert("RGB")


def render_dossier_beat(photo_bgr: np.ndarray | None, cream_bg: Image.Image, kicker: str, headline: str, body: str, highlight: str, stamp: str, u: float, W: int, H: int) -> Image.Image:
    base = cream_bg.copy().convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    sx, sy = W / 1280.0, H / 720.0
    x0, y0, x1, y1 = int(96 * sx), int(84 * sy), int(1184 * sx), int(636 * sy)
    d.rectangle((x0 + 8, y0 + 10, x1 + 8, y1 + 10), fill=(20, 18, 16, 58))
    d.rectangle((x0, y0, x1, y1), fill=(246, 240, 228, 255), outline=(176, 160, 140, 255), width=3)
    txt_r = x1 - int(48 * sx)
    if photo_bgr is not None:
        tw, th = int(260 * sx), int(305 * sy)
        th_im = Image.new("RGBA", (tw + 12, th + 12), (248, 244, 236, 255))
        th_im.paste(Image.fromarray(cv2.cvtColor(cover_fit_np(photo_bgr, tw, th), cv2.COLOR_BGR2RGB)), (6, 6))
        ImageDraw.Draw(th_im).rectangle((0, 0, tw + 11, th + 11), outline=(164, 148, 128, 255), width=2)
        ov.alpha_composite(th_im, (x1 - th_im.width - int(36 * sx), y0 + int(92 * sy)))
        txt_r = x1 - th_im.width - int(62 * sx)
    mw = max(240, txt_r - (x0 + int(46 * sx)))
    d.text((x0 + int(46 * sx), y0 + int(34 * sy)), kicker.upper(), fill=(158, 30, 24, 255), font=load_font(20, True))
    d.line((x0 + int(46 * sx), y0 + int(68 * sy), x1 - int(36 * sx), y0 + int(68 * sy)), fill=(166, 40, 32, 220), width=3)
    d.text((x0 + int(46 * sx), y0 + int(92 * sy)), headline, fill=(22, 20, 18, 255), font=fit_font(headline, mw, 36, True))
    bf = load_font(25, False)
    words, lines, cur = body.split(), [], ""
    cpl = max(24, int(mw / 13.5))
    for w in words:
        if len(cur) + 1 + len(w) <= cpl:
            cur = (cur + " " + w).strip()
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    flat = " ".join(lines).lower()
    hp = flat.find(highlight.lower()) if highlight else -1
    he = hp + len(highlight) if hp >= 0 else -1
    sw = ease_in_out((u - 0.16) / 0.45)
    cc = 0
    for li, ln in enumerate(lines[:6]):
        ly = y0 + int(162 * sy + li * 40 * sy)
        if hp >= 0:
            s0, s1 = max(cc, hp), min(cc + len(ln), he)
            if s0 < s1:
                bx0 = d.textbbox((x0 + int(46 * sx), ly), ln[:s0 - cc], font=bf)[2]
                bx1 = d.textbbox((x0 + int(46 * sx), ly), ln[:s1 - cc], font=bf)[2]
                d.rectangle((bx0 - 2, ly + 2, bx0 + (bx1 - bx0) * sw + 2, ly + 31), fill=(252, 224, 62, 205))
        d.text((x0 + int(46 * sx), ly), ln, fill=(26, 24, 22, 255), font=bf)
        cc += len(ln) + 1
    if stamp and u > 0.48:
        sp = ease_out_back((u - 0.48) / 0.20)
        sm = Image.new("RGBA", (240, 74), (0, 0, 0, 0))
        ds = ImageDraw.Draw(sm)
        ds.rectangle((4, 4, 235, 69), outline=(178, 30, 24, 240), width=5)
        ds.text((120, 37), stamp.upper(), fill=(178, 30, 24, 240), font=fit_font(stamp, 205, 28, True), anchor="mm")
        sm = sm.rotate(-9.0, resample=Image.Resampling.BICUBIC, expand=True)
        sc = 0.72 + 0.28 * clamp(sp)
        sm = sm.resize((int(sm.width * sc), int(sm.height * sc)), Image.Resampling.BICUBIC)
        ov.alpha_composite(sm, (x1 - sm.width - int(42 * sx), y1 - sm.height - int(28 * sy)))
    return Image.alpha_composite(base, ov).convert("RGB")


def find_keyword_time(words: list[dict], needles: list[str], fallback_t: float) -> float:
    for w in words:
        wt = w.get("word", "").lower()
        if any(nd.lower() in wt for nd in needles):
            return float(w["start"])
    return fallback_t


def mix_sfx(base_audio: str, vo_dur: float, bgm_p: str, sfx_events: list[tuple[float, str, float]], out_audio: str) -> None:
    """Mix single continuous 1:23 voiceover + auto-ducked BGM + millisecond-exact Foley SFX -> -14 LUFS."""
    inputs = ["-i", base_audio]
    idx = 1
    has_bgm = bool(bgm_p and os.path.isfile(bgm_p))
    fc = []
    amix_labels = ["[0:a]"]
    if has_bgm:
        inputs += ["-stream_loop", "-1", "-i", bgm_p]
        fc.append(f"[{idx}:a]volume=0.12[bgmr];[bgmr][0:a]sidechaincompress=threshold=0.04:ratio=6:attack=80:release=420[bgmd]")
        amix_labels.append("[bgmd]")
        idx += 1
    for ev_t, sfx_p, vol in sfx_events:
        if os.path.isfile(sfx_p) and 0 <= ev_t < vo_dur:
            inputs += ["-i", sfx_p]
            ms = int(round(ev_t * 1000))
            fc.append(f"[{idx}:a]volume={vol:.2f},adelay={ms}|{ms}[s{idx}]")
            amix_labels.append(f"[s{idx}]")
            idx += 1
    fc.append(f"{''.join(amix_labels)}amix=inputs={len(amix_labels)}:duration=first:dropout_transition=2,loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
    cmd = ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc), "-map", "[aout]", "-t", f"{vo_dur:.3f}", "-c:a", "aac", "-b:a", "192k", out_audio]
    subprocess.check_call(cmd)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--vo", required=True)
    p.add_argument("--words", default="")
    p.add_argument("--photos-manifest", required=True)
    p.add_argument("--broll-manifest", default="")
    p.add_argument("--v1-studio-mp4", required=True, help="REAL moving V1 3D Studio v6 clip!")
    p.add_argument("--v1-start", type=float, default=3.05)
    p.add_argument("--v1-dur", type=float, default=3.40)
    p.add_argument("--sfx-dir", required=True)
    p.add_argument("--bgm", default="")
    p.add_argument("--midas-onnx", default="")
    p.add_argument("--out", required=True)
    p.add_argument("--res-x", type=int, default=1280)
    p.add_argument("--res-y", type=int, default=720)
    p.add_argument("--fps", type=int, default=24)
    args = p.parse_args()

    W, H, fps = args.res_x, args.res_y, args.fps
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    vo_dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", args.vo], text=True).strip())
    words = []
    if args.words and os.path.isfile(args.words):
        words = json.load(open(args.words, encoding="utf-8")).get("words", [])
    photo_man = json.load(open(args.photos_manifest, encoding="utf-8"))
    broll_man = json.load(open(args.broll_manifest, encoding="utf-8")) if (args.broll_manifest and os.path.isfile(args.broll_manifest)) else {}

    # Optional MiDaS ONNX depth session (real AI 3D depth parallax!)
    midas_sess = None
    if args.midas_onnx and os.path.isfile(args.midas_onnx):
        try:
            import onnxruntime as ort
            midas_sess = ort.InferenceSession(args.midas_onnx, providers=["CPUExecutionProvider"])
            print("[DEPTH] MiDaS ONNX loaded — TRUE AI 2.5D parallax enabled!", flush=True)
        except Exception as e:
            print(f"[DEPTH WARN] ONNX skipped ({e}) — using fast saliency depth!", flush=True)

    # Load REAL moving V1 3D Studio v6 clip frames (ping-pong smooth!)
    tmp_studio = args.out + ".v1_studio_trim.mp4"
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{args.v1_start:.2f}", "-t", f"{args.v1_dur:.2f}",
        "-i", args.v1_studio_mp4,
        "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps},format=yuv420p",
        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", tmp_studio,
    ])
    v1_frames = load_video_frames(tmp_studio, W, H, 180)
    print(f"[V1 3D STUDIO] Loaded {len(v1_frames)} REAL moving 3D Blender frames!", flush=True)

    # Load real moving Archive.org B-roll clips
    broll_bank = {k: load_video_frames(v["path"], W, H, 240) for k, v in broll_man.items() if os.path.isfile(v.get("path", ""))}
    broll_keys = [k for k, v in broll_bank.items() if len(v) >= 24]
    print(f"[BROLL BANK] {len(broll_keys)} moving video clips ready: {broll_keys}", flush=True)

    # Pre-load & compute depth maps for all real Wikipedia photos
    photo_bgr, photo_depth = {}, {}
    for k, v in photo_man.items():
        if os.path.isfile(v.get("path", "")):
            im = cv2.imread(v["path"])
            if im is not None:
                c = cover_fit_np(im, W, H)
                photo_bgr[k] = c
                photo_depth[k] = compute_pseudo_depth(c, midas_sess)
    print(f"[PHOTOS + DEPTH] {len(photo_bgr)} unique photos mapped with 2.5D depth!", flush=True)

    def get_photo(k: str) -> tuple[np.ndarray | None, np.ndarray | None]:
        if k in photo_bgr:
            return photo_bgr[k], photo_depth[k]
        for fk in photo_bgr:
            return photo_bgr[fk], photo_depth[fk]
        return None, None

    # Tactile CC0 Poly Haven backgrounds
    def load_bg(fn, fallback=(42, 32, 26)):
        p = os.path.join("assets/creator_backgrounds", fn)
        return Image.fromarray(cv2.cvtColor(cover_fit_np(cv2.imread(p), W, H), cv2.COLOR_BGR2RGB)) if os.path.isfile(p) else Image.new("RGB", (W, H), fallback)
    wood_bg = Image.blend(load_bg("bg_deep_wood.jpg"), Image.new("RGB", (W, H), (12, 10, 10)), 0.34)
    cream_bg = load_bg("bg_cream_graph.jpg", (236, 230, 214))

    # Build RAPID dynamic documentary shot plan covering EXACTLY vo_dur (cut every ~3.2–4.8 seconds!)
    # Every shot uses REAL moving 3D Studio V1 / moving Archive.org B-roll / 2.5D Depth Parallax / Corkboard / Dossier!
    shot_sequence = [
        ("title", "opening", "RELATEFILES · CASE 01", "THE NIKOLA TESLA FILES", "boom"),
        ("studio_v1", "host", "", "", "whoosh"),
        ("parallax", "tesla_portrait", "dolly_in", "NIKOLA TESLA", "shutter"),
        ("broll", "broll_electricity", "", "100 YEARS AHEAD", "whoosh"),
        ("parallax", "tesla_colorado", "orbit_right", "COLORADO SPRINGS · 1899", "shutter"),
        ("parallax", "tesla_remote_boat", "dolly_out", "REMOTE CONTROL · 1898", "whoosh"),
        ("parallax", "wifi_router", "orbit_left", "WIRELESS TECH", "whoosh"),
        ("broll", "broll_newyork_vintage", "", "NEW YORK CITY", "whoosh"),
        ("parallax", "hotel_new_yorker", "dolly_in", "HOTEL NEW YORKER", "shutter"),
        ("studio_v1", "host", "", "", "whoosh"),
        ("parallax", "hotel_vintage_room", "orbit_right", "9 YEARS · SUITE 3327", "boom"),
        ("parallax", "unpaid_ledger", "dolly_in", "$0 · UNPAID BILLS", "stamp"),
        ("parallax", "tesla_mother_letter", "orbit_left", "FINAL LETTER", "paper"),
        ("corkboard", "mystery_4", "", "CONNECTING THE CLUES", "paper"),
        ("broll", "broll_science_archive", "", "1943 INVESTIGATION", "whoosh"),
        ("parallax", "fbi_building", "dolly_in", "FBI · HOURS LATER", "boom"),
        ("dossier", "fbi_building", "", "SEIZED", "stamp"),
        ("parallax", "tesla_patent", "orbit_right", "SECRET PATENTS", "shutter"),
        ("studio_v1", "host", "", "", "whoosh"),
        ("parallax", "wireless_tower", "dolly_in", "WARDENCLYFFE TOWER", "shutter"),
        ("parallax", "tesla_archives", "orbit_left", "BELGRADE ARCHIVES", "whoosh"),
        ("broll", "broll_city_night", "", "MODERN GRID", "whoosh"),
        ("parallax", "einstein_portrait", "dolly_in", "ALBERT EINSTEIN", "shutter"),
        ("parallax", "edison_portrait", "orbit_right", "THOMAS EDISON", "shutter"),
        ("parallax", "tesla_lab_coil", "dolly_in", "TESLA COIL", "boom"),
        ("parallax", "ac_motor", "orbit_left", "ALTERNATING CURRENT", "whoosh"),
        ("parallax", "niagara_hydro", "dolly_out", "NIAGARA HYDRO", "shutter"),
        ("parallax", "neon_lights", "orbit_right", "NEON LIGHTING", "whoosh"),
        ("parallax", "xray_historic", "dolly_in", "X-RAY IMAGING", "shutter"),
        ("parallax", "westinghouse", "orbit_left", "WESTINGHOUSE", "shutter"),
        ("parallax", "jp_morgan", "dolly_in", "J. P. MORGAN", "boom"),
        ("studio_v1", "host", "", "", "whoosh"),
        ("parallax", "newspaper_1943", "orbit_right", "JAN 7, 1943", "paper"),
        ("parallax", "modern_city_night", "dolly_out", "HIS LEGACY", "whoosh"),
    ]

    # Auto-slice vo_dur into crisp ~3.8s shots (repeats cleanly if VO is slightly longer!)
    target_shot_dur = 3.85
    n_shots = max(8, int(round(vo_dur / target_shot_dur)))
    shot_dur = vo_dur / n_shots
    timeline = []
    sfx_events = []
    t0 = 0.0
    for i in range(n_shots):
        s_kind, s_key, s_mod, s_tag, s_sfx = shot_sequence[i % len(shot_sequence)]
        timeline.append((t0, t0 + shot_dur, s_kind, s_key, s_mod, s_tag))
        sfx_map = {
            "whoosh": ("whoosh.wav", 0.30),
            "shutter": ("shutter.wav", 0.36),
            "paper": ("paper_tear.wav", 0.42),
            "stamp": ("stamp_thud.wav", 0.45),
            "boom": ("bass_boom.wav", 0.34),
        }
        fn, vol = sfx_map.get(s_sfx, ("whoosh.wav", 0.25))
        sfx_events.append((t0, os.path.join(args.sfx_dir, fn), vol))
        t0 += shot_dur

    # Word-level REAL-TIME kinetic keyword stamps triggered directly from Whisper words_v3.json!
    kw_defs = [
        (["टेस्ला", "tesla"], "NIKOLA TESLA", "corner"),
        (["100", "सौ"], "100 YEARS AHEAD", "stamp"),
        (["wifi", "वाई", "वायरलेस"], "WIRELESS TECH", "corner"),
        (["होटल", "hotel"], "HOTEL NEW YORKER", "corner"),
        (["9", "नौ"], "9 YEARS", "stamp"),
        (["fbi", "एफबीआई"], "FBI SEIZURE", "stamp"),
        (["1943", "3327"], "1943 · SUITE 3327", "stamp"),
        (["einstein", "आइंस्टाइन"], "ALBERT EINSTEIN", "corner"),
        (["edison", "एडिसन"], "THOMAS EDISON", "corner"),
        (["डॉक्यूमेंट", "document", "रिसर्च"], "CLASSIFIED", "stamp"),
    ]
    kw_events = []
    for needles, label, kstyle in kw_defs:
        tk = find_keyword_time(words, needles, -1.0)
        if tk >= 0 and tk < vo_dur - 1.0:
            # avoid overlapping stamps
            if not any(abs(tk - e[0]) < 2.2 for e in kw_events):
                kw_events.append((tk, tk + 1.85, label, kstyle))
    print(f"[TIMELINE] {n_shots} rapid shots ({shot_dur:.2f}s each!), {len(kw_events)} word-synced keyword pops, {len(sfx_events)} Foley SFX!", flush=True)

    # Pre-build smooth vignette multiplier array
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dist = np.sqrt(((xx - W * 0.5) / (W * 0.62)) ** 2 + ((yy - H * 0.48) / (H * 0.62)) ** 2)
    vig = np.clip(1.0 - (dist - 0.42) * 0.62, 0.34, 1.0)[..., None]

    # Corkboard 4 real clue photos
    cb_photos = [p for k in ("tesla_portrait", "hotel_new_yorker", "fbi_building", "tesla_patent") for p in [get_photo(k)[0]] if p is not None]
    cb_labels = ["NIKOLA TESLA", "SUITE 3327", "FBI AGENTS", "PATENTS"]

    # Pipe silent 24fps master video directly into ffmpeg
    silent_mp4 = args.out + ".silent.mp4"
    proc = subprocess.Popen([
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-an", silent_mp4,
    ], stdin=subprocess.PIPE)

    n_frames = int(round(vo_dur * fps))
    rng = np.random.default_rng(42)
    cur_shot_i = 0

    for fi in range(n_frames):
        t = fi / fps
        while cur_shot_i < len(timeline) - 1 and t >= timeline[cur_shot_i][1]:
            cur_shot_i += 1
        s0, s1, skind, skey, smod, stag = timeline[cur_shot_i]
        u = clamp((t - s0) / max(0.05, s1 - s0))
        local_t = t - s0
        flash = max(0.0, 1.0 - local_t / 0.16) * 0.48 if (cur_shot_i > 0 and skind in ("studio_v1", "corkboard", "dossier")) else 0.0

        if skind == "title":
            im = wood_bg.copy().convert("RGBA")
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            ka = int(255 * ease_out_cubic(local_t / 0.35))
            d.text((W // 2, int(H * 0.38)), skey if skey != "opening" else "RELATEFILES · CASE 01", fill=(238, 170, 68, ka), font=load_font(24, True), anchor="mm")
            d.rectangle((W // 2 - int(110 * clamp(local_t / 0.35)), int(H * 0.43), W // 2 + int(110 * clamp(local_t / 0.35)), int(H * 0.435)), fill=(218, 56, 44, ka))
            d.text((W // 2, int(H * 0.52)), stag or "THE NIKOLA TESLA FILES", fill=(248, 244, 236, ka), font=fit_font(stag, int(W * 0.85), 58, True), anchor="mm")
            bgr = cv2.cvtColor(np.array(Image.alpha_composite(im, ov).convert("RGB")), cv2.COLOR_RGB2BGR)

        elif skind == "studio_v1" and v1_frames:
            # REAL moving V1 3D Blender Studio v6 frames (smooth ping-pong loop -> zero jump!)
            span = max(1, len(v1_frames) - 1)
            cycle = fi % (span * 2)
            idx = cycle if cycle <= span else (span * 2 - cycle)
            bgr = v1_frames[idx]

        elif skind == "broll" and broll_keys:
            bk = skey if skey in broll_bank and len(broll_bank[skey]) > 0 else broll_keys[cur_shot_i % len(broll_keys)]
            fr_list = broll_bank[bk]
            bgr = fr_list[int(local_t * fps) % len(fr_list)]

        elif skind == "corkboard" and len(cb_photos) >= 2:
            im = render_corkboard_beat(cb_photos, cb_labels, u, W, H, wood_bg)
            bgr = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)

        elif skind == "dossier":
            pb, _ = get_photo(skey)
            im = render_dossier_beat(
                pb, cream_bg, "JANUARY 1943 · FBI FILE", "Suite 3327 Seized",
                "Hours after Nikola Tesla died at Hotel New Yorker, federal agents secured the suite and removed trunks of classified notebooks and research.",
                "removed trunks of classified notebooks", "SEIZED", u, W, H,
            )
            bgr = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)

        else:
            pb, pd = get_photo(skey)
            if pb is not None and pd is not None:
                bgr = render_parallax_frame(pb, pd, u, smod or "dolly_in")
            else:
                bgr = cv2.cvtColor(np.array(wood_bg), cv2.COLOR_RGB2BGR)

        # Cinema polish (film grain + vignette + light-leak cut flash!)
        bgr = add_cinema_polish(bgr, vig, rng, flash=flash)

        # Real-time WORD-SYNCED keyword pop (or subtle shot tag when no word pop is active)
        pil_f = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
        active_kw = next((kw for kw in kw_events if kw[0] <= t <= kw[1]), None)
        if active_kw:
            pil_f = draw_keyword_pop(pil_f, active_kw[2], t - active_kw[0], active_kw[1] - active_kw[0], active_kw[3])
        elif stag and skind in ("parallax", "broll") and local_t > 0.15:
            pil_f = draw_keyword_pop(pil_f, stag, local_t - 0.15, shot_dur - 0.30, "corner")

        proc.stdin.write(cv2.cvtColor(np.array(pil_f), cv2.COLOR_RGB2BGR).tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg video pipe failed code {rc}")

    # Mix continuous 1:23 Hindi VO + auto-ducked BGM + ALL Foley SFX -> -14 LUFS
    final_audio = args.out + ".mix.m4a"
    mix_sfx(args.vo, vo_dur, args.bgm, sfx_events, final_audio)
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-i", silent_mp4, "-i", final_audio,
        "-c:v", "copy", "-c:a", "copy", "-shortest", "-movflags", "+faststart", args.out,
    ])
    for tmp in (tmp_studio, silent_mp4, final_audio):
        if os.path.exists(tmp):
            os.remove(tmp)

    # 20-tile contact sheet across the rapid v3 edit!
    sheet_p = os.path.splitext(args.out)[0] + "_contact_sheet.jpg"
    s_fps = max(0.03, 20.0 / max(1.0, vo_dur))
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", args.out,
        "-vf", f"fps={s_fps:.4f},scale=420:-1,tile=4x5:margin=5:padding=5:color=0x161616",
        "-frames:v", "1", "-q:v", "2", sheet_p,
    ])
    print(f"[PRO V3 DONE] {vo_dur:.2f}s | {n_shots} rapid shots ({shot_dur:.2f}s/shot!) | {len(kw_events)} word-synced pops | {os.path.getsize(args.out)/1024/1024:.2f} MB -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
