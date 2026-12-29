#!/usr/bin/env python3
"""Ingest raw motivational videos into a clean, muted, tagged atomic Clip Vault.

Features:
  - Accepts local directory, zip files, URLs, or GitHub Release tag (e.g. revangerx-source).
  - Exact SHA-256 deduplication across all raw videos.
  - Scene-cut detection via ffmpeg (`select='gt(scene,0.28)'`) to slice multi-clip edits
    into individual muted atomic clips (1.0 - 5.0s each) with edge safety trims.
  - Automatic visual analysis (brightness, contrast, saturation, dark ratio, motion energy)
    + mood tagging (filename hint + visual heuristics).
  - Extracts unique non-silent audio tracks separately (`vault/audio/track_XXXX.m4a`).
  - Builds labeled visual contact sheets (`vault/sheets/sheet_XX.jpg`) + JSON catalogs.
"""
import argparse
import glob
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
    # Handle rotation metadata if present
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
    # Pick most common detected crop
    cw, ch, cx, cy = [int(v) for v in max(set(crops), key=crops.count).split(":")]
    # Ignore trivial crops (<6% shaved) or crazy tiny crops (<35% area)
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
    # Dedupe close cuts
    cleaned: List[float] = []
    for t in sorted(cuts):
        if not cleaned or (t - cleaned[-1]) >= 0.7:
            cleaned.append(t)
    return cleaned


def build_segments(duration: float, cuts: List[float], min_clip: float, max_clip: float) -> List[Tuple[float, float]]:
    bounds = [0.0] + cuts + [duration]
    segments: List[Tuple[float, float]] = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        span = b - a
        if span < min_clip:
            continue
        # Safety trim edges to avoid flash/dissolve residue
        pad = 0.12 if span > (min_clip + 0.35) else 0.04
        sa = a + pad
        sb = b - pad
        clean_span = sb - sa
        if clean_span < min_clip:
            continue
        if clean_span <= max_clip:
            segments.append((round(sa, 3), round(sb, 3)))
        else:
            # Slice long unbroken shots into clean atomic ~3.5s chunks
            chunk = min(3.5, max_clip)
            n = max(1, int(math.ceil(clean_span / chunk)))
            step = clean_span / n
            for i in range(n):
                cs = sa + i * step
                ce = min(sb, cs + step)
                if (ce - cs) >= min_clip:
                    segments.append((round(cs, 3), round(ce, 3)))
    return segments


def analyze_clip_frames(clip_path: Path, dur: float, thumb_out: Path) -> Dict:
    """Sample 3 frames to compute brightness, contrast, saturation, dark_ratio, motion_energy."""
    times = [dur * 0.2, dur * 0.5, dur * 0.8]
    arrays: List[np.ndarray] = []
    tmp_imgs: List[Path] = []
    for idx, t in enumerate(times):
        tmp_p = thumb_out.parent / f".tmp_{thumb_out.stem}_{idx}.jpg"
        res = run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{max(0.0, t):.3f}", "-i", str(clip_path),
            "-frames:v", "1", "-vf", "scale=240:-2", str(tmp_p),
        ], check=False)
        if res.returncode == 0 and tmp_p.exists():
            tmp_imgs.append(tmp_p)
            im = Image.open(tmp_p).convert("RGB")
            arrays.append(np.asarray(im, dtype=np.float32))
            if idx == 1:
                im.save(thumb_out, quality=84)
    # Ensure thumb always exists
    if not thumb_out.exists() and tmp_imgs:
        shutil.copy2(tmp_imgs[0], thumb_out)
    for p in tmp_imgs:
        p.unlink(missing_ok=True)

    if not arrays:
        return {"brightness": 100.0, "contrast": 40.0, "saturation": 80.0, "dark_ratio": 0.3, "motion_energy": 15.0}

    lumas = []
    sats = []
    darks = []
    for arr in arrays:
        luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
        lumas.append(luma)
        darks.append(float(np.mean(luma < 45.0)))
        mx = np.max(arr, axis=2)
        mn = np.min(arr, axis=2)
        sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-5) * 255.0, 0.0)
        sats.append(float(np.mean(sat)))

    brightness = float(np.mean([np.mean(l) for l in lumas]))
    contrast = float(np.mean([np.std(l) for l in lumas]))
    saturation = float(np.mean(sats))
    dark_ratio = float(np.mean(darks))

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
        "motion_energy": round(motion_energy, 1),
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
    if h >= w:  # vertical/square bonus for 9:16 Reels/Shorts
        score += 12
    if 1.6 <= dur <= 4.2:
        score += 8
    score += min(12.0, metrics["contrast"] / 6.0)
    score += min(10.0, metrics["motion_energy"] / 4.5)
    # Penalize near-black or blown-out frames
    if metrics["brightness"] < 18 or metrics["brightness"] > 235:
        score -= 30.0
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
    # Measure volume
    vol = run([
        "ffmpeg", "-hide_banner", "-i", str(out_m4a),
        "-af", "volumedetect", "-f", "null", "-",
    ], check=False)
    mean_db = -30.0
    peak_db = -5.0
    m1 = re.search(r"mean_volume:\s*(-?[0-9.]+)\s*dB", vol.stderr or "")
    m2 = re.search(r"max_volume:\s*(-?[0-9.]+)\s*dB", vol.stderr or "")
    if m1:
        mean_db = float(m1.group(1))
    if m2:
        peak_db = float(m2.group(1))
    if mean_db < -45.0:
        out_m4a.unlink(missing_ok=True)
        return None
    # Get duration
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
    return {"duration_s": round(adur, 2), "mean_db": round(mean_db, 1), "peak_db": round(peak_db, 1)}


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
    per_sheet = cols * rows
    cw, ch = 260, 220
    pad = 10
    font = load_font(13)
    created: List[str] = []

    for s_idx in range(0, len(clips), per_sheet):
        batch = clips[s_idx: s_idx + per_sheet]
        W = cols * (cw + pad) + pad
        H = rows * (ch + pad) + pad + 42
        canvas = Image.new("RGB", (W, H), (14, 14, 18))
        draw = ImageDraw.Draw(canvas)
        sheet_num = (s_idx // per_sheet) + 1
        draw.text((pad, 12), f"REVANGERX CLIP VAULT — SHEET {sheet_num:02d} ({len(batch)} clips)", fill=(245, 200, 75), font=load_font(18))

        for i, c in enumerate(batch):
            r, col = divmod(i, cols)
            x = pad + col * (cw + pad)
            y = 42 + pad + r * (ch + pad)
            draw.rectangle([x, y, x + cw, y + ch], fill=(24, 24, 30), outline=(65, 65, 78))
            tp = thumbs_dir / f"{c['clip_id']}.jpg"
            if tp.exists():
                im = Image.open(tp).convert("RGB")
                im.thumbnail((cw - 6, ch - 46))
                ix = x + (cw - im.width) // 2
                iy = y + 4 + (ch - 48 - im.height) // 2
                canvas.paste(im, (ix, iy))
            label1 = f"{c['clip_id']} | {c['mood'][:10]}"
            label2 = f"{c['duration_s']:.1f}s  M:{c['motion_energy']:.0f}  B:{c['brightness']:.0f}  Q:{c['quality_score']:.0f}"
            draw.text((x + 6, y + ch - 38), label1, fill=(255, 255, 255), font=font)
            draw.text((x + 6, y + ch - 20), label2, fill=(180, 186, 198), font=font)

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
    req = urllib.request.Request(url, headers={"User-Agent": "revangerx-factory/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r, open(out, "wb") as f:
        shutil.copyfileobj(r, f)


def collect_videos(staging: Path) -> List[Path]:
    # Extract any zip files found inside staging
    for zp in sorted(staging.rglob("*.zip")):
        extract_dir = staging / f"_unzip_{zp.stem}"
        extract_dir.mkdir(parents=True, exist_ok=True)
        print(f"Extracting {zp.name}...", flush=True)
        try:
            with zipfile.ZipFile(zp, "r") as zf:
                zf.extractall(extract_dir)
        except Exception as e:
            print(f"WARN: failed to unzip {zp}: {e}", file=sys.stderr, flush=True)
    videos: List[Path] = []
    for p in sorted(staging.rglob("*")):
        if p.is_file() and p.suffix.lower() in VIDEO_EXTS and not p.name.startswith("."):
            videos.append(p)
    return videos


def main() -> None:
    ap = argparse.ArgumentParser(description="Ingest raw motivational videos into RevangerX atomic Clip Vault")
    ap.add_argument("--source-dir", default="", help="Local directory of raw videos / chunk zips")
    ap.add_argument("--release-tag", default="", help="GitHub Release tag containing raw videos / chunk zips")
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""), help="owner/repo for gh release download")
    ap.add_argument("--extra-url", default="", help="Optional direct URL to a zip or mp4")
    ap.add_argument("--vault-dir", default="vault", help="Output vault directory")
    ap.add_argument("--scene-threshold", type=float, default=0.28, help="ffmpeg scene cut threshold")
    ap.add_argument("--min-clip", type=float, default=1.0, help="Min atomic clip seconds")
    ap.add_argument("--max-clip", type=float, default=5.0, help="Max atomic clip seconds")
    ap.add_argument("--max-sources", type=int, default=0, help="Limit number of source videos (0=all)")
    ap.add_argument("--skip-audio", action="store_true", help="Do not extract separate audio vault")
    ap.add_argument("--pack-zip", default="", help="Optional path to zip the processed vault bundle")
    args = ap.parse_args()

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

    # Load existing catalog if merging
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
            # Re-encode muted clean H.264 clip (max width 1080, height <= 1920)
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
            metrics = analyze_clip_frames(out_clip, dur, thumb_p)
            # Drop near-black or blown-out transition junk frames
            if metrics["brightness"] < 14.0 or metrics["brightness"] > 228.0:
                print(f"    [DROP JUNK] {clip_id} (B={metrics['brightness']}, M={metrics['motion_energy']})", flush=True)
                out_clip.unlink(missing_ok=True)
                thumb_p.unlink(missing_ok=True)
                continue
            mood = refine_mood(cat_hint, metrics)
            cmeta = probe_video(out_clip) or {"width": meta["width"], "height": meta["height"]}
            qscore = compute_quality_score(cmeta["width"], cmeta["height"], dur, metrics)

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

    # Remove raw staging to keep vault lean
    shutil.rmtree(staging, ignore_errors=True)

    mood_counts: Dict[str, int] = {}
    for c in clips:
        mood_counts[c["mood"]] = mood_counts.get(c["mood"], 0) + 1

    sheets = build_contact_sheets(clips, thumbs_dir, sheets_dir)

    catalog = {
        "total_clips": len(clips),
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

    print(f"DONE: {len(clips)} atomic clips | {len(audio_tracks)} audio tracks | {dupes} duplicates skipped | {len(sheets)} contact sheets", flush=True)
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
