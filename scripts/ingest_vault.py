#!/usr/bin/env python3
"""Ingest raw motivational videos into a CLEAN, text-free, muted atomic Clip Vault.

Upgrades in v3:
  - Automatic Tesseract OCR gate on 4 sampled frames (grayscale + white-text mask + red-text mask)
    to detect burned-in captions/subtitles/watermarks (`has_text`, `detected_text`).
  - Extreme flash/silhouette detector (`white_ratio`) drops glaring white flash transitions.
  - Auto black-bar `cropdetect` strips letterbox/pillarbox borders cleanly.
  - Word-boundary mood classification (`dark_aura`, `gym_lifting`, `discipline_mindset`,
    `anime_motivation`, `sports_legends`).
  - Contact sheets visually badge every clip GREEN `CLEAN` vs RED `TXT`.
  - Extracts unique non-silent audio tracks separately with BPM & drop metadata when available.
"""
import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}

CATEGORY_PATTERNS = [
    ("anime_motivation", r"\b(baki|gojo|sukuna|guts|toji|vegeta|goku|solo.?level\w*|anime|itachi|madara|eren|jinwoo|manga|berserk|naruto|bleach|demon.?slayer|jjk)\b"),
    ("gym_lifting", r"(gym|cbum|bumstead|larry.?wheel|trentwin|sam.?sulek|calisthenic|pushup|pullup|deadlift|bench|squat|bicep|muscle|physique|lift|iron|bodybuild|workout|\bflex\b|\bpr\b|aesthetic.?body|\bpump\b|barbell)"),
    ("sports_legends", r"(virat|kohli|ronaldo|messi|kobe|jordan|tyson|\bali\b|\bufc\b|boxer|boxing|\bmma\b|conor|khabib|athlete|cricket|football|sprint)"),
    ("discipline_mindset", r"(discipline|goggins|mindset|mentality|grind|focus|hustle|success|hard.?work|habit|consistency|dopamine|routine|sleep|study|lonely|regret|monk.?mode|nofap|testoster)"),
    ("dark_aura", r"(aura|sigma|bateman|patrick.?jane|peaky|shelby|homelander|dark|cold|unbothered|main.?character|villian|villain|alpha|\bmog\b|looksmax|silent|dangerous|stoic|monster|\bedit\b)"),
]


def classify_filename(name: str) -> str:
    low = name.lower()
    for cat, pat in CATEGORY_PATTERNS:
        if re.search(pat, low):
            return cat
    return "general_unlabeled"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def run(cmd: List[str], check: bool = True, capture: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=check, capture_output=capture, text=True)


def has_tesseract() -> bool:
    return shutil.which("tesseract") is not None


def probe_video(path: Path) -> Optional[Dict]:
    cmd = [
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(path),
    ]
    res = run(cmd, check=False)
    if res.returncode != 0 or not res.stdout.strip():
        return None
    try:
        data = json.loads(res.stdout)
    except Exception:
        return None
    streams = data.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not v_stream:
        return None
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})
    dur = float(fmt.get("duration") or v_stream.get("duration") or 0.0)
    w = int(v_stream.get("width") or 0)
    h = int(v_stream.get("height") or 0)
    if dur <= 0.4 or w <= 0 or h <= 0:
        return None
    rot = 0
    for sd in v_stream.get("side_data_list", []) or []:
        if "rotation" in sd:
            try:
                rot = abs(int(round(float(sd["rotation"]))))
            except Exception:
                pass
    if rot in (90, 270):
        w, h = h, w
    return {"duration": dur, "width": w, "height": h, "has_audio": a_stream is not None}


def detect_active_crop(path: Path, src_w: int, src_h: int, duration: float) -> Optional[str]:
    """Detect baked-in black letterbox/pillarbox bars using ffmpeg cropdetect."""
    ss = min(max(0.2, duration * 0.2), max(0.0, duration - 1.5))
    span = min(4.0, max(0.8, duration - ss))
    res = run([
        "ffmpeg", "-hide_banner", "-ss", f"{ss:.2f}", "-t", f"{span:.2f}",
        "-i", str(path), "-an", "-vf", "cropdetect=limit=28:round=2:reset=0",
        "-f", "null", "-",
    ], check=False)
    crops = re.findall(r"crop=(\d+:\d+:\d+:\d+)", res.stderr or "")
    if not crops:
        return None
    cw, ch, cx, cy = [int(v) for v in max(set(crops), key=crops.count).split(":")]
    if cw < src_w * 0.45 or ch < src_h * 0.40:
        return None
    if (cw >= src_w * 0.94) and (ch >= src_h * 0.94):
        return None
    return f"crop={cw}:{ch}:{cx}:{cy}"


def detect_scene_cuts(path: Path, threshold: float, duration: float) -> List[float]:
    cmd = [
        "ffmpeg", "-hide_banner", "-i", str(path),
        "-vf", f"select='gt(scene,{threshold})',showinfo",
        "-an", "-f", "null", "-",
    ]
    res = run(cmd, check=False)
    cuts = []
    for line in (res.stderr or "").splitlines():
        if "pts_time:" in line:
            m = re.search(r"pts_time:([0-9.]+)", line)
            if m:
                t = float(m.group(1))
                if 0.35 < t < duration - 0.35:
                    cuts.append(t)
    cleaned: List[float] = []
    for t in sorted(cuts):
        if not cleaned or (t - cleaned[-1]) >= 0.65:
            cleaned.append(t)
    return cleaned


def build_segments(duration: float, cuts: List[float], min_clip: float, max_clip: float) -> List[Tuple[float, float]]:
    bounds = [0.0] + cuts + [duration]
    segments: List[Tuple[float, float]] = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        span = b - a
        if span < min_clip:
            continue
        pad = 0.12 if span > (min_clip + 0.35) else 0.04
        sa = a + pad
        sb = b - pad
        clean_span = sb - sa
        if clean_span < min_clip:
            continue
        if clean_span <= max_clip:
            segments.append((round(sa, 3), round(sb, 3)))
        else:
            chunk = min(3.5, max_clip)
            n = max(1, int(math.ceil(clean_span / chunk)))
            step = clean_span / n
            for i in range(n):
                cs = sa + i * step
                ce = min(sb, cs + step)
                if (ce - cs) >= min_clip:
                    segments.append((round(cs, 3), round(ce, 3)))
    return segments


def _ocr_tokens_from_image(img_path: Path) -> List[str]:
    """Run tesseract TSV on a preprocessed frame and return high-confidence words."""
    res = run(
        ["tesseract", str(img_path), "stdout", "--psm", "11", "-l", "eng", "tsv"],
        check=False,
    )
    if res.returncode != 0 or not res.stdout:
        return []
    tokens: List[str] = []
    lines = res.stdout.splitlines()
    for line in lines[1:]:
        parts = line.split("\t")
        if len(parts) < 12:
            continue
        try:
            conf = float(parts[10])
        except Exception:
            continue
        raw_txt = parts[11].strip()
        alpha = re.sub(r"[^A-Za-z]", "", raw_txt)
        if not alpha:
            continue
        # Catch bold subtitle words (e.g. "THE", "LOO", "mind", "once", "be", "aggressive")
        if (len(alpha) >= 3 and conf >= 58) or (len(alpha) == 2 and raw_txt.isupper() and conf >= 78):
            # Ignore isolated repetitive border artifacts like "III" or "lll"
            if len(set(alpha.lower())) == 1 and len(alpha) >= 3:
                continue
            tokens.append(raw_txt)
    return tokens


def detect_text_in_frames(frame_paths: List[Path], tmp_dir: Path) -> Dict:
    """Detect burned-in captions/watermarks using grayscale + white-text + red-text masks."""
    if not has_tesseract() or not frame_paths:
        return {"has_text": False, "text_hits": 0, "detected_text": "", "ocr_engine": "unavailable"}

    found_words: List[str] = []
    hits = 0
    for idx, fp in enumerate(frame_paths):
        im = Image.open(fp).convert("RGB")
        # Upscale slightly so small Reels captions read cleanly
        if im.width < 600:
            im = im.resize((im.width * 2, im.height * 2), Image.Resampling.BICUBIC)
        arr = np.asarray(im, dtype=np.uint8)
        gray = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]).astype(np.uint8)

        # Mask 1: grayscale (inverted high contrast handled nicely by tesseract)
        p_gray = tmp_dir / f".ocr_{idx}_g.png"
        Image.fromarray(gray).save(p_gray)

        # Mask 2: crisp bright-white text (black text on white bg for best OCR)
        r, g, b = arr[:, :, 0].astype(np.int16), arr[:, :, 1].astype(np.int16), arr[:, :, 2].astype(np.int16)
        white_mask = (r > 205) & (g > 205) & (b > 205)
        p_white = tmp_dir / f".ocr_{idx}_w.png"
        if 0.002 < float(np.mean(white_mask)) < 0.35:
            Image.fromarray(np.where(white_mask, 0, 255).astype(np.uint8)).save(p_white)
            candidates = [p_gray, p_white]
        else:
            candidates = [p_gray]

        # Mask 3: saturated red edit text (e.g. "BLOOD", "LOO", red impact subtitles)
        red_mask = (r > 115) & (r > g + 45) & (r > b + 45)
        p_red = tmp_dir / f".ocr_{idx}_r.png"
        if 0.003 < float(np.mean(red_mask)) < 0.45:
            Image.fromarray(np.where(red_mask, 0, 255).astype(np.uint8)).save(p_red)
            candidates.append(p_red)

        frame_tokens: List[str] = []
        for cand in candidates:
            toks = _ocr_tokens_from_image(cand)
            if toks:
                frame_tokens.extend(toks)
                break  # Already caught text on this frame

        for cand in (p_gray, p_white, p_red):
            cand.unlink(missing_ok=True)

        if frame_tokens:
            hits += 1
            for t in frame_tokens:
                if t not in found_words:
                    found_words.append(t)

    # Dedupe & compact summary
    has_text = hits >= 1 and len(found_words) >= 1
    return {
        "has_text": bool(has_text),
        "text_hits": int(hits),
        "detected_text": " ".join(found_words[:6]),
        "ocr_engine": "tesseract",
    }


def analyze_clip_frames(clip_path: Path, dur: float, thumb_out: Path, run_ocr: bool) -> Dict:
    """Sample 4 frames for metrics (brightness, contrast, saturation, motion, white flash) + OCR."""
    times = [dur * 0.16, dur * 0.39, dur * 0.62, dur * 0.85]
    arrays: List[np.ndarray] = []
    ocr_imgs: List[Path] = []
    tmp_imgs: List[Path] = []

    for idx, t in enumerate(times):
        tmp_p = thumb_out.parent / f".tmp_{thumb_out.stem}_{idx}.jpg"
        res = run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{max(0.0, t):.3f}", "-i", str(clip_path),
            "-frames:v", "1", "-vf", "scale=480:-2", str(tmp_p),
        ], check=False)
        if res.returncode == 0 and tmp_p.exists():
            tmp_imgs.append(tmp_p)
            ocr_imgs.append(tmp_p)
            im = Image.open(tmp_p).convert("RGB")
            if idx == 1:
                th = im.copy()
                th.thumbnail((280, 280))
                th.save(thumb_out, quality=84)
            # Downsample for fast pixel stats
            im_sm = im.resize((160, max(1, int(160 * im.height / max(im.width, 1)))), Image.Resampling.BILINEAR)
            arrays.append(np.asarray(im_sm, dtype=np.float32))

    if not thumb_out.exists() and tmp_imgs:
        im = Image.open(tmp_imgs[0]).convert("RGB")
        im.thumbnail((280, 280))
        im.save(thumb_out, quality=84)

    ocr_info = detect_text_in_frames(ocr_imgs, thumb_out.parent) if run_ocr else {
        "has_text": False, "text_hits": 0, "detected_text": "", "ocr_engine": "skipped"
    }

    for p in tmp_imgs:
        p.unlink(missing_ok=True)

    if not arrays:
        return {
            "brightness": 100.0, "contrast": 40.0, "saturation": 80.0,
            "dark_ratio": 0.3, "white_ratio": 0.0, "motion_energy": 15.0,
            **ocr_info,
        }

    lumas, sats, darks, whites = [], [], [], []
    for arr in arrays:
        luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
        lumas.append(luma)
        darks.append(float(np.mean(luma < 45.0)))
        whites.append(float(np.mean(luma > 235.0)))
        mx = np.max(arr, axis=2)
        mn = np.min(arr, axis=2)
        sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-5) * 255.0, 0.0)
        sats.append(float(np.mean(sat)))

    brightness = float(np.mean([np.mean(l) for l in lumas]))
    contrast = float(np.mean([np.std(l) for l in lumas]))
    saturation = float(np.mean(sats))
    dark_ratio = float(np.mean(darks))
    white_ratio = float(np.mean(whites))

    diffs = []
    for a, b in zip(arrays[:-1], arrays[1:]):
        if a.shape == b.shape:
            diffs.append(float(np.mean(np.abs(a - b))))
    motion_energy = min(100.0, float(np.mean(diffs)) * 1.6) if diffs else 10.0

    return {
        "brightness": round(brightness, 1),
        "contrast": round(contrast, 1),
        "saturation": round(saturation, 1),
        "dark_ratio": round(dark_ratio, 3),
        "white_ratio": round(white_ratio, 3),
        "motion_energy": round(motion_energy, 1),
        **ocr_info,
    }


def refine_mood(category_hint: str, metrics: Dict) -> str:
    if category_hint != "general_unlabeled":
        return category_hint
    if metrics["brightness"] < 82 or metrics["dark_ratio"] >= 0.45:
        return "dark_aura"
    if metrics["motion_energy"] >= 26:
        return "gym_lifting"
    if metrics["saturation"] >= 115:
        return "anime_motivation"
    return "discipline_mindset"


def compute_quality_score(w: int, h: int, dur: float, metrics: Dict) -> float:
    score = 50.0
    if max(w, h) >= 1080:
        score += 18
    elif max(w, h) >= 720:
        score += 10
    if h >= w:
        score += 12
    if 1.4 <= dur <= 4.2:
        score += 8
    score += min(12.0, metrics["contrast"] / 6.0)
    score += min(10.0, metrics["motion_energy"] / 4.5)
    if metrics["brightness"] < 18 or metrics["brightness"] > 230:
        score -= 30.0
    if metrics.get("white_ratio", 0.0) > 0.28:
        score -= 25.0
    if metrics.get("has_text"):
        score -= 40.0
    return round(max(0.0, min(100.0, score)), 1)


def extract_audio_track(src: Path, out_m4a: Path) -> Optional[Dict]:
    res = run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src), "-vn", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
        str(out_m4a),
    ], check=False)
    if res.returncode != 0 or not out_m4a.exists() or out_m4a.stat().st_size < 10_000:
        out_m4a.unlink(missing_ok=True)
        return None
    vol = run([
        "ffmpeg", "-hide_banner", "-i", str(out_m4a),
        "-af", "volumedetect", "-f", "null", "-",
    ], check=False)
    mean_db, peak_db = -30.0, -5.0
    m1 = re.search(r"mean_volume:\s*(-?[0-9.]+)\s*dB", vol.stderr or "")
    m2 = re.search(r"max_volume:\s*(-?[0-9.]+)\s*dB", vol.stderr or "")
    if m1:
        mean_db = float(m1.group(1))
    if m2:
        peak_db = float(m2.group(1))
    if mean_db < -45.0:
        out_m4a.unlink(missing_ok=True)
        return None
    pr = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(out_m4a),
    ], check=False)
    try:
        adur = float((pr.stdout or "0").strip())
    except Exception:
        adur = 0.0
    if adur < 6.0:
        out_m4a.unlink(missing_ok=True)
        return None

    extra = {}
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import beat_sync  # type: ignore
        ba = beat_sync.analyze_audio(out_m4a, max_duration=min(adur, 45.0))
        extra = {"bpm": ba["bpm"], "drop_s": ba["drop_s"]}
    except Exception:
        pass
    return {"duration_s": round(adur, 2), "mean_db": round(mean_db, 1), "peak_db": round(peak_db, 1), **extra}


def load_font(size: int) -> ImageFont.ImageFont:
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def build_contact_sheets(clips: List[Dict], thumbs_dir: Path, sheets_dir: Path, cols: int = 5, rows: int = 6) -> List[str]:
    sheets_dir.mkdir(parents=True, exist_ok=True)
    # Clear old sheets first
    for old_s in sheets_dir.glob("sheet_*.jpg"):
        old_s.unlink(missing_ok=True)

    per_sheet = cols * rows
    cw, ch = 260, 232
    pad = 10
    font = load_font(12)
    badge_font = load_font(11)
    created: List[str] = []

    for s_idx in range(0, len(clips), per_sheet):
        batch = clips[s_idx: s_idx + per_sheet]
        W = cols * (cw + pad) + pad
        H = rows * (ch + pad) + pad + 44
        canvas = Image.new("RGB", (W, H), (14, 14, 18))
        draw = ImageDraw.Draw(canvas)
        sheet_num = (s_idx // per_sheet) + 1
        n_clean = sum(1 for c in batch if not c.get("has_text"))
        draw.text(
            (pad, 12),
            f"REVANGERX VAULT — SHEET {sheet_num:02d}  ({n_clean}/{len(batch)} CLEAN ZERO-TEXT)",
            fill=(245, 200, 75), font=load_font(17),
        )

        for i, c in enumerate(batch):
            r, col = divmod(i, cols)
            x = pad + col * (cw + pad)
            y = 44 + pad + r * (ch + pad)
            is_txt = bool(c.get("has_text"))
            outline = (220, 65, 65) if is_txt else (58, 195, 110)
            draw.rectangle([x, y, x + cw, y + ch], fill=(24, 24, 30), outline=outline, width=2)
            tp = thumbs_dir / f"{c['clip_id']}.jpg"
            if tp.exists():
                im = Image.open(tp).convert("RGB")
                im.thumbnail((cw - 8, ch - 56))
                ix = x + (cw - im.width) // 2
                iy = y + 4 + (ch - 58 - im.height) // 2
                canvas.paste(im, (ix, iy))

            badge_txt = "TXT" if is_txt else "CLEAN"
            badge_bg = (205, 48, 48) if is_txt else (38, 155, 86)
            draw.rectangle([x + 6, y + 6, x + 54, y + 24], fill=badge_bg)
            draw.text((x + 11, y + 8), badge_txt, fill=(255, 255, 255), font=badge_font)

            label1 = f"{c['clip_id']} | {c['mood'][:11]}"
            label2 = f"{c['duration_s']:.1f}s M:{c['motion_energy']:.0f} B:{c['brightness']:.0f} Q:{c['quality_score']:.0f}"
            draw.text((x + 6, y + ch - 48), label1, fill=(255, 255, 255), font=font)
            draw.text((x + 6, y + ch - 32), label2, fill=(180, 186, 198), font=font)
            if is_txt:
                det = (c.get("detected_text") or "text")[:28]
                draw.text((x + 6, y + ch - 16), f"ocr: {det}", fill=(255, 130, 130), font=badge_font)

        out_p = sheets_dir / f"sheet_{sheet_num:02d}.jpg"
        canvas.save(out_p, quality=85)
        created.append(str(out_p.name))
    return created


def download_release_sources(tag: str, repo: str, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    cmd = ["gh", "release", "download", tag, "--dir", str(dest), "--clobber"]
    if repo:
        cmd += ["--repo", repo]
    print(f"Downloading assets from release '{tag}'...", flush=True)
    res = run(cmd, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"gh release download failed: {res.stderr or res.stdout}")


def download_extra_url(url: str, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    fname = os.path.basename(url.split("?")[0]) or "extra_source.zip"
    if not any(fname.lower().endswith(e) for e in (".zip", ".mp4", ".mov", ".mkv", ".webm")):
        fname += ".zip"
    out = dest / fname
    print(f"Downloading extra source: {url} -> {out}", flush=True)
    req = urllib.request.Request(url, headers={"User-Agent": "revangerx-factory/2.0"})
    with urllib.request.urlopen(req, timeout=300) as r, open(out, "wb") as f:
        shutil.copyfileobj(r, f)


def collect_videos(staging: Path) -> List[Path]:
    for zp in sorted(staging.rglob("*.zip")):
        extract_dir = staging / f"_unzip_{zp.stem}"
        extract_dir.mkdir(parents=True, exist_ok=True)
        print(f"Extracting {zp.name}...", flush=True)
        try:
            with zipfile.ZipFile(zp, "r") as zf:
                zf.extractall(extract_dir)
        except Exception as e:
            print(f"WARN: failed to unzip {zp}: {e}", file=sys.stderr, flush=True)
    return [
        p for p in sorted(staging.rglob("*"))
        if p.is_file() and p.suffix.lower() in VIDEO_EXTS and not p.name.startswith(".")
    ]


def main() -> None:
    ap = argparse.ArgumentParser(description="Ingest raw motivational videos into clean RevangerX atomic Clip Vault")
    ap.add_argument("--source-dir", default="")
    ap.add_argument("--release-tag", default="")
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    ap.add_argument("--extra-url", default="")
    ap.add_argument("--vault-dir", default="vault")
    ap.add_argument("--scene-threshold", type=float, default=0.28)
    ap.add_argument("--min-clip", type=float, default=0.9)
    ap.add_argument("--max-clip", type=float, default=4.5)
    ap.add_argument("--max-sources", type=int, default=0)
    ap.add_argument("--skip-audio", action="store_true")
    ap.add_argument("--skip-ocr", action="store_true", help="Disable Tesseract OCR text detection")
    ap.add_argument("--drop-text", action="store_true", help="Delete clips containing burned-in text instead of flagging them")
    ap.add_argument("--pack-zip", default="")
    args = ap.parse_args()

    run_ocr = not args.skip_ocr
    print(f"OCR gate: {'ENABLED (tesseract)' if (run_ocr and has_tesseract()) else 'DISABLED/UNAVAILABLE'}", flush=True)

    vault_dir = Path(args.vault_dir)
    clips_dir = vault_dir / "clips"
    audio_dir = vault_dir / "audio"
    thumbs_dir = vault_dir / "thumbs"
    sheets_dir = vault_dir / "sheets"
    staging = vault_dir / "_staging_raw"
    for d in (clips_dir, audio_dir, thumbs_dir, sheets_dir, staging):
        d.mkdir(parents=True, exist_ok=True)

    if args.source_dir:
        src_root = Path(args.source_dir)
        if src_root.exists():
            for p in sorted(src_root.rglob("*")):
                if p.is_file() and (p.suffix.lower() in VIDEO_EXTS or p.suffix.lower() == ".zip"):
                    dst = staging / p.name
                    if dst.resolve() != p.resolve() and not dst.exists():
                        shutil.copy2(p, dst)
    if args.release_tag:
        download_release_sources(args.release_tag, args.repo, staging)
    if args.extra_url:
        download_extra_url(args.extra_url, staging)

    raw_videos = collect_videos(staging)
    print(f"Found {len(raw_videos)} candidate video files in staging.", flush=True)
    if not raw_videos:
        raise SystemExit("No videos found to ingest.")

    catalog_path = vault_dir / "catalog.json"
    audio_catalog_path = vault_dir / "audio_catalog.json"
    clips: List[Dict] = []
    audio_tracks: List[Dict] = []
    seen_sha = set()
    if catalog_path.exists():
        try:
            old = json.loads(catalog_path.read_text(encoding="utf-8"))
            clips = old.get("clips", [])
            seen_sha.update(old.get("processed_sha256", []))
        except Exception:
            pass
    if audio_catalog_path.exists():
        try:
            audio_tracks = json.loads(audio_catalog_path.read_text(encoding="utf-8")).get("tracks", [])
        except Exception:
            pass

    seen_audio_sig = set(f"{t['duration_s']}_{t['mean_db']}" for t in audio_tracks)
    clip_idx = len(clips) + 1
    audio_idx = len(audio_tracks) + 1
    dupes = 0
    processed_count = 0
    dropped_junk = 0
    dropped_text = 0

    for vp in raw_videos:
        if args.max_sources and processed_count >= args.max_sources:
            break
        digest = sha256_file(vp)
        if digest in seen_sha:
            dupes += 1
            print(f"[SKIP DUP] {vp.name}", flush=True)
            continue
        meta = probe_video(vp)
        if not meta:
            print(f"[SKIP BAD] {vp.name}", flush=True)
            continue
        seen_sha.add(digest)
        processed_count += 1
        cat_hint = classify_filename(vp.name)
        print(f"[{processed_count}] {vp.name} ({meta['duration']:.1f}s, {meta['width']}x{meta['height']}, hint={cat_hint})", flush=True)

        cuts = detect_scene_cuts(vp, args.scene_threshold, meta["duration"])
        segments = build_segments(meta["duration"], cuts, args.min_clip, args.max_clip)
        if not segments and meta["duration"] >= args.min_clip:
            segments = [(0.05, round(min(meta["duration"] - 0.05, args.max_clip), 3))]

        crop_filter = detect_active_crop(vp, meta["width"], meta["height"], meta["duration"])
        print(f"    -> {len(cuts)} scene cuts => {len(segments)} atomic clips" + (f" [strip bars: {crop_filter}]" if crop_filter else ""), flush=True)

        for sa, sb in segments:
            clip_id = f"clip_{clip_idx:04d}"
            out_clip = clips_dir / f"{clip_id}.mp4"
            dur = round(sb - sa, 3)
            vf = f"{crop_filter},scale='min(1080,iw)':-2,setsar=1" if crop_filter else "scale='min(1080,iw)':-2,setsar=1"
            res = run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-ss", f"{sa:.3f}", "-to", f"{sb:.3f}", "-i", str(vp),
                "-an", "-vf", vf,
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart",
                str(out_clip),
            ], check=False)
            if res.returncode != 0 or not out_clip.exists() or out_clip.stat().st_size < 5000:
                out_clip.unlink(missing_ok=True)
                continue

            thumb_p = thumbs_dir / f"{clip_id}.jpg"
            metrics = analyze_clip_frames(out_clip, dur, thumb_p, run_ocr=run_ocr)

            # Drop near-black, blown-out, or bright white silhouette flash frames
            if metrics["brightness"] < 14.0 or metrics["brightness"] > 225.0 or metrics.get("white_ratio", 0.0) > 0.34:
                print(f"    [DROP JUNK] {clip_id} (B={metrics['brightness']}, W={metrics['white_ratio']})", flush=True)
                out_clip.unlink(missing_ok=True)
                thumb_p.unlink(missing_ok=True)
                dropped_junk += 1
                continue

            if metrics.get("has_text") and args.drop_text:
                print(f"    [DROP TXT] {clip_id} ({metrics.get('detected_text', '')[:32]})", flush=True)
                out_clip.unlink(missing_ok=True)
                thumb_p.unlink(missing_ok=True)
                dropped_text += 1
                continue

            mood = refine_mood(cat_hint, metrics)
            cmeta = probe_video(out_clip) or {"width": meta["width"], "height": meta["height"]}
            qscore = compute_quality_score(cmeta["width"], cmeta["height"], dur, metrics)

            tag_str = f"TXT({metrics['detected_text'][:22]})" if metrics.get("has_text") else "CLEAN"
            print(f"    [KEEP] {clip_id} | {tag_str} | {mood} | M={metrics['motion_energy']} B={metrics['brightness']} Q={qscore}", flush=True)

            clips.append({
                "clip_id": clip_id,
                "file": f"clips/{clip_id}.mp4",
                "source_file": vp.name,
                "source_sha12": digest[:12],
                "start_s": sa,
                "end_s": sb,
                "duration_s": dur,
                "width": cmeta["width"],
                "height": cmeta["height"],
                "aspect": round(cmeta["width"] / max(cmeta["height"], 1), 3),
                "category_hint": cat_hint,
                "mood": mood,
                "quality_score": qscore,
                **metrics,
            })
            clip_idx += 1

        if meta["has_audio"] and not args.skip_audio and meta["duration"] >= 6.0:
            tid = f"track_{audio_idx:04d}"
            out_a = audio_dir / f"{tid}.m4a"
            ainfo = extract_audio_track(vp, out_a)
            if ainfo:
                sig = f"{ainfo['duration_s']}_{ainfo['mean_db']}"
                if sig in seen_audio_sig:
                    out_a.unlink(missing_ok=True)
                else:
                    seen_audio_sig.add(sig)
                    audio_tracks.append({
                        "track_id": tid,
                        "file": f"audio/{tid}.m4a",
                        "source_file": vp.name,
                        "category_hint": cat_hint,
                        **ainfo,
                    })
                    audio_idx += 1

    shutil.rmtree(staging, ignore_errors=True)

    mood_counts: Dict[str, int] = {}
    clean_count = 0
    for c in clips:
        mood_counts[c["mood"]] = mood_counts.get(c["mood"], 0) + 1
        if not c.get("has_text"):
            clean_count += 1

    sheets = build_contact_sheets(clips, thumbs_dir, sheets_dir)

    catalog = {
        "total_clips": len(clips),
        "clean_clips_count": clean_count,
        "text_clips_count": len(clips) - clean_count,
        "dropped_junk": dropped_junk,
        "dropped_text": dropped_text,
        "total_audio_tracks": len(audio_tracks),
        "duplicates_skipped": dupes,
        "processed_sources_this_run": processed_count,
        "processed_sha256": sorted(seen_sha),
        "mood_counts": mood_counts,
        "contact_sheets": sheets,
        "clips": clips,
    }
    catalog_path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    audio_catalog_path.write_text(json.dumps({"total_tracks": len(audio_tracks), "tracks": audio_tracks}, indent=2), encoding="utf-8")

    print(
        f"DONE: {len(clips)} clips ({clean_count} CLEAN zero-text, {len(clips) - clean_count} TXT flagged) "
        f"| {dropped_junk} junk dropped | {dropped_text} txt dropped | {len(audio_tracks)} audio tracks | {len(sheets)} sheets",
        flush=True,
    )
    print(f"Mood breakdown: {mood_counts}", flush=True)

    if args.pack_zip:
        zp = Path(args.pack_zip)
        zp.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zp, "w", compression=zipfile.ZIP_STORED) as zf:
            for p in sorted(vault_dir.rglob("*")):
                if p.is_file() and "_staging_raw" not in p.parts:
                    zf.write(p, arcname=str(p.relative_to(vault_dir)))
        print(f"Packed vault zip: {zp} ({zp.stat().st_size / (1024*1024):.2f} MB)", flush=True)


if __name__ == "__main__":
    main()
