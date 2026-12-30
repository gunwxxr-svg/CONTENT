#!/usr/bin/env python3
"""Learn quantitative Viral Editing DNA straight from real reference edits (RevengerX.zip).

Measures frame-by-frame across real Instagram/TikTok edits:
  1. Shot-length distribution (p10, p25, median, p75, p90, cuts/sec build vs climax)
  2. Beat-to-cut sync accuracy (BPM, % cuts within +-120ms of real beat/onset, median lag)
  3. Transition fingerprint (hard_cut %, white_flash %, black_dip %, flash duration frames)
  4. Color grade DNA (black_p5, mid_p50, highlight_p95, contrast, saturation, monochrome %, RGB gains)
  5. Motion energy & dynamic spike ratio
  6. Active framing aspect ratio (full 9:16 vs square vs wide)

Outputs:
  - style_dna.json (overall + per-mood profiles)
  - style_dna_report.png (clean visual summary dashboard)
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import beat_sync  # noqa: E402
import ingest_vault  # noqa: E402

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}


def run(cmd: List[str], check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=check, capture_output=True, text=True)


def extract_luma_series(path: Path, max_dur: float = 30.0, fps: int = 30) -> np.ndarray:
    """Decode low-res grayscale frame stream at 30fps to measure exact transitions & flashes."""
    w, h = 64, 64
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(path), "-t", f"{max_dur:.2f}",
        "-an", "-vf", f"fps={fps},scale={w}:{h},format=gray",
        "-f", "rawvideo", "pipe:1",
    ]
    res = subprocess.run(cmd, capture_output=True, check=False)
    if res.returncode != 0 or not res.stdout:
        return np.zeros((0, h, w), dtype=np.uint8)
    n = len(res.stdout) // (w * h)
    if n < 5:
        return np.zeros((0, h, w), dtype=np.uint8)
    arr = np.frombuffer(res.stdout[: n * w * h], dtype=np.uint8).reshape((n, h, w))
    return arr


def detect_cuts_and_transitions(
    frames: np.ndarray,
    fps: int = 30,
) -> Tuple[List[float], Dict[str, float], float]:
    """Detect real shot cuts + classify transitions (hard_cut, white_flash, black_dip)."""
    n = len(frames)
    if n < 10:
        return [], {"hard_cut": 1.0, "white_flash": 0.0, "black_dip": 0.0}, 2.0

    # Active mask ignores baked black letterbox bars
    frame_std = np.std(frames.astype(np.float32), axis=0)
    active = frame_std > 6.0
    if float(np.mean(active)) < 0.15:
        active = np.ones((frames.shape[1], frames.shape[2]), dtype=bool)

    f_f = frames.astype(np.float32)
    luma = np.mean(f_f[:, active], axis=1)
    diffs = np.mean(np.abs(f_f[1:, active] - f_f[:-1, active]), axis=1)

    # Adaptive cut threshold (robust across dark & bright edits)
    med_d = float(np.median(diffs))
    mad_d = float(np.median(np.abs(diffs - med_d))) + 1.0
    cut_thresh = max(24.0, med_d + 4.8 * mad_d)

    raw_cuts = [i + 1 for i in range(len(diffs)) if diffs[i] > cut_thresh]
    # Merge adjacent spikes (within 6 frames = 0.20s) so 2-frame flashes count as 1 cut
    cuts_idx: List[int] = []
    for ci in raw_cuts:
        if not cuts_idx or (ci - cuts_idx[-1]) >= 6:
            cuts_idx.append(ci)
        elif diffs[ci - 1] > diffs[cuts_idx[-1] - 1]:
            cuts_idx[-1] = ci

    # Exclude edge frames
    cuts_idx = [c for c in cuts_idx if 5 <= c <= n - 5]

    trans_counts = {"hard_cut": 0, "white_flash": 0, "black_dip": 0}
    flash_durs: List[int] = []
    for c in cuts_idx:
        lo, hi = max(0, c - 4), min(n, c + 5)
        win = luma[lo:hi]
        outer_lo = luma[max(0, c - 10): max(1, c - 4)]
        outer_hi = luma[min(n - 1, c + 5): min(n, c + 11)]
        base = float(np.median(np.concatenate([outer_lo, outer_hi]))) if (len(outer_lo) + len(outer_hi)) else float(np.median(luma))
        if np.max(win) - base >= 34.0:
            trans_counts["white_flash"] += 1
            f_len = int(np.sum((win - base) >= 24.0))
            flash_durs.append(max(1, min(8, f_len)))
        elif base - np.min(win) >= 28.0:
            trans_counts["black_dip"] += 1
        else:
            trans_counts["hard_cut"] += 1

    total = max(1, sum(trans_counts.values()))
    ratios = {k: round(v / total, 3) for k, v in trans_counts.items()}
    mean_flash_frames = round(float(np.mean(flash_durs)), 2) if flash_durs else 2.5
    cut_times = [round(c / float(fps), 3) for c in cuts_idx]
    return cut_times, ratios, mean_flash_frames


def analyze_color_dna(path: Path, dur: float, crop_filter: Optional[str], tmp_dir: Path) -> Optional[Dict]:
    """Sample 6 active frames to extract exact black floor, contrast, saturation & RGB tint."""
    samples = []
    times = [dur * f for f in (0.12, 0.28, 0.44, 0.60, 0.76, 0.90)]
    for idx, t in enumerate(times):
        fp = tmp_dir / f".cdna_{idx}.jpg"
        vf = f"{crop_filter},scale=160:-2" if crop_filter else "scale=160:-2"
        r = run([
            "ffmpeg", "-y", "-v", "error", "-ss", f"{max(0.0, t):.2f}",
            "-i", str(path), "-frames:v", "1", "-vf", vf, str(fp),
        ])
        if r.returncode == 0 and fp.exists():
            arr = np.asarray(Image.open(fp).convert("RGB"), dtype=np.float32)
            samples.append(arr)
            fp.unlink(missing_ok=True)
    if not samples:
        return None

    all_px = np.concatenate([s.reshape(-1, 3) for s in samples], axis=0)
    luma = 0.299 * all_px[:, 0] + 0.587 * all_px[:, 1] + 0.114 * all_px[:, 2]
    # Skip dead black borders if any remain
    non_black = luma > 8.0
    if float(np.mean(non_black)) > 0.25:
        all_px = all_px[non_black]
        luma = luma[non_black]

    mx = np.max(all_px, axis=1)
    mn = np.min(all_px, axis=1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-5) * 255.0, 0.0)
    mean_rgb = np.mean(all_px, axis=0)
    gray_avg = max(1.0, float(np.mean(mean_rgb)))
    return {
        "black_p5": round(float(np.percentile(luma, 5)), 1),
        "mid_p50": round(float(np.percentile(luma, 50)), 1),
        "highlight_p95": round(float(np.percentile(luma, 95)), 1),
        "contrast_std": round(float(np.std(luma)), 1),
        "sat_mean": round(float(np.mean(sat)), 1),
        "mono_ratio": round(float(np.mean(sat < 30.0)), 3),
        "r_gain": round(float(np.clip(mean_rgb[0] / gray_avg, 0.80, 1.25)), 3),
        "g_gain": round(float(np.clip(mean_rgb[1] / gray_avg, 0.80, 1.25)), 3),
        "b_gain": round(float(np.clip(mean_rgb[2] / gray_avg, 0.80, 1.25)), 3),
    }


def analyze_one_edit(vp: Path, tmp_dir: Path) -> Optional[Dict]:
    meta = ingest_vault.probe_video(vp)
    if not meta or meta["duration"] < 3.0:
        return None
    dur = min(meta["duration"], 30.0)
    cat = ingest_vault.classify_filename(vp.name)
    crop_f = ingest_vault.detect_active_crop(vp, meta["width"], meta["height"], meta["duration"])

    frames = extract_luma_series(vp, max_dur=dur, fps=30)
    if len(frames) < 30:
        return None
    cuts, trans, flash_fr = detect_cuts_and_transitions(frames, fps=30)
    actual_dur = len(frames) / 30.0

    # Shot durations
    bounds = [0.0] + cuts + [actual_dur]
    shot_durs = [round(b - a, 3) for a, b in zip(bounds[:-1], bounds[1:]) if (b - a) >= 0.18]
    if not shot_durs:
        shot_durs = [round(actual_dur, 3)]

    # Build vs climax cut rate
    split_t = actual_dur * 0.35
    build_cuts = sum(1 for c in cuts if c < split_t)
    climax_cuts = sum(1 for c in cuts if c >= split_t)
    cps_build = round(build_cuts / max(split_t, 0.5), 2)
    cps_climax = round(climax_cuts / max(actual_dur - split_t, 0.5), 2)

    # Beat sync analysis
    bpm, sync_rate, median_lag_ms, drop_ratio = 0.0, 0.0, 0.0, 0.30
    if meta["has_audio"]:
        tmp_a = tmp_dir / ".ref_audio.m4a"
        ra = run(["ffmpeg", "-y", "-v", "error", "-i", str(vp), "-t", f"{dur:.2f}", "-vn", "-c:a", "aac", "-b:a", "96k", str(tmp_a)])
        if ra.returncode == 0 and tmp_a.exists():
            ba = beat_sync.analyze_audio(tmp_a, max_duration=dur)
            bpm = float(ba["bpm"])
            drop_ratio = round(float(ba["drop_s"]) / max(actual_dur, 1.0), 3)
            targets = sorted(set(ba.get("beat_times", []) + ba.get("onset_times", [])))
            if cuts and targets:
                lags = [min(abs(c - t) for t in targets) * 1000.0 for c in cuts]
                sync_rate = round(sum(1 for l in lags if l <= 125.0) / len(lags), 3)
                median_lag_ms = round(float(np.median(lags)), 1)
            tmp_a.unlink(missing_ok=True)

    color = analyze_color_dna(vp, meta["duration"], crop_f, tmp_dir)
    if not color:
        return None

    # Active aspect framing
    aw, ah = meta["width"], meta["height"]
    if crop_f:
        m = re.search(r"crop=(\d+):(\d+):", crop_f)
        if m:
            aw, ah = int(m.group(1)), int(m.group(2))
    active_aspect = round(aw / max(ah, 1), 3)

    # Global motion metric
    f_diffs = np.mean(np.abs(frames[3:].astype(np.float32) - frames[:-3].astype(np.float32)), axis=(1, 2))
    motion_mean = round(float(np.mean(f_diffs)), 1)
    motion_p90 = round(float(np.percentile(f_diffs, 90)), 1)

    return {
        "file": vp.name,
        "category": cat,
        "duration_s": round(actual_dur, 2),
        "has_letterbox": crop_f is not None,
        "active_aspect": active_aspect,
        "cuts_count": len(cuts),
        "shot_durs": shot_durs,
        "shot_median_s": round(float(np.median(shot_durs)), 3),
        "cps_build": cps_build,
        "cps_climax": cps_climax,
        "transitions": trans,
        "flash_frames": flash_fr,
        "bpm": round(bpm, 1),
        "beat_sync_rate": sync_rate,
        "median_lag_ms": median_lag_ms,
        "drop_ratio": drop_ratio,
        "motion_mean": motion_mean,
        "motion_p90": motion_p90,
        "color": color,
    }


def aggregate_profile(rows: List[Dict]) -> Dict:
    all_shots = [s for r in rows for s in r["shot_durs"] if 0.18 <= s <= 6.0]
    if not all_shots:
        all_shots = [0.7, 1.0, 1.4]
    bpms = [r["bpm"] for r in rows if r["bpm"] > 50]
    syncs = [r["beat_sync_rate"] for r in rows if r["cuts_count"] > 0 and r["bpm"] > 50]
    lags = [r["median_lag_ms"] for r in rows if r["cuts_count"] > 0 and r["bpm"] > 50]
    total_cuts = max(1, sum(r["cuts_count"] for r in rows))
    w_hard = sum(r["transitions"]["hard_cut"] * r["cuts_count"] for r in rows) / total_cuts
    w_flash = sum(r["transitions"]["white_flash"] * r["cuts_count"] for r in rows) / total_cuts
    w_dip = sum(r["transitions"]["black_dip"] * r["cuts_count"] for r in rows) / total_cuts

    def avg_color(key: str) -> float:
        return round(float(np.median([r["color"][key] for r in rows])), 3)

    p10, p25, p50, p75, p90 = [round(float(v), 3) for v in np.percentile(all_shots, [10, 25, 50, 75, 90])]
    return {
        "samples": len(rows),
        "total_cuts_analyzed": int(sum(r["cuts_count"] for r in rows)),
        "shot_duration": {
            "p10_s": p10, "p25_s": p25, "median_s": p50, "p75_s": p75, "p90_s": p90,
        },
        "pacing": {
            "cps_build": round(float(np.median([r["cps_build"] for r in rows])), 2),
            "cps_climax": round(float(np.median([r["cps_climax"] for r in rows])), 2),
            "drop_ratio": round(float(np.median([r["drop_ratio"] for r in rows])), 3),
        },
        "transitions": {
            "hard_cut": round(w_hard, 3),
            "white_flash": round(w_flash, 3),
            "black_dip": round(w_dip, 3),
            "flash_duration_frames": round(float(np.median([r["flash_frames"] for r in rows])), 2),
        },
        "audio_sync": {
            "bpm_median": round(float(np.median(bpms)), 1) if bpms else 120.0,
            "beat_sync_rate": round(float(np.median(syncs)), 3) if syncs else 0.0,
            "median_lag_ms": round(float(np.median(lags)), 1) if lags else 0.0,
        },
        "color_grade": {
            "black_p5": avg_color("black_p5"),
            "mid_p50": avg_color("mid_p50"),
            "highlight_p95": avg_color("highlight_p95"),
            "contrast_std": avg_color("contrast_std"),
            "sat_mean": avg_color("sat_mean"),
            "mono_ratio": avg_color("mono_ratio"),
            "r_gain": avg_color("r_gain"),
            "g_gain": avg_color("g_gain"),
            "b_gain": avg_color("b_gain"),
        },
        "framing": {
            "letterbox_ratio": round(sum(1 for r in rows if r["has_letterbox"]) / max(1, len(rows)), 3),
            "active_aspect_median": round(float(np.median([r["active_aspect"] for r in rows])), 3),
        },
        "motion": {
            "motion_mean": round(float(np.median([r["motion_mean"] for r in rows])), 1),
            "motion_p90": round(float(np.median([r["motion_p90"] for r in rows])), 1),
        },
    }


def _load_font(size: int) -> ImageFont.ImageFont:
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def render_report_png(dna: Dict, rows: List[Dict], out_png: Path) -> None:
    W, H = 1280, 760
    img = Image.new("RGB", (W, H), (14, 15, 20))
    d = ImageDraw.Draw(img)
    ov = dna["overall"]

    d.text((34, 24), "REVANGERX — LEARNED VIRAL EDITING DNA", fill=(245, 200, 75), font=_load_font(28))
    d.text(
        (34, 62),
        f"Analyzed {ov['samples']} real viral edits  |  {ov['total_cuts_analyzed']} cuts  |  Median BPM: {ov['audio_sync']['bpm_median']}  |  Beat-sync: {ov['audio_sync']['beat_sync_rate']*100:.0f}%",
        fill=(195, 202, 215), font=_load_font(16),
    )

    # Panel 1: Shot length percentiles bar chart
    d.rectangle([34, 108, 620, 390], fill=(22, 24, 32), outline=(58, 62, 78))
    d.text((52, 122), "SHOT DURATION DISTRIBUTION (seconds)", fill=(255, 255, 255), font=_load_font(16))
    sd = ov["shot_duration"]
    keys = [("P10 FAST", sd["p10_s"]), ("P25", sd["p25_s"]), ("MEDIAN", sd["median_s"]), ("P75", sd["p75_s"]), ("P90 HOLD", sd["p90_s"])]
    mx = max(2.0, max(v for _, v in keys))
    for i, (lbl, val) in enumerate(keys):
        y = 165 + i * 42
        d.text((52, y + 4), lbl, fill=(190, 196, 210), font=_load_font(14))
        bw = int((val / mx) * 360)
        col = (245, 200, 75) if "MEDIAN" in lbl else (82, 165, 245)
        d.rectangle([160, y, 160 + max(8, bw), y + 26], fill=col)
        d.text((170 + bw, y + 4), f"{val:.2f}s", fill=(255, 255, 255), font=_load_font(14))

    # Panel 2: Transition fingerprint
    d.rectangle([650, 108, 1246, 390], fill=(22, 24, 32), outline=(58, 62, 78))
    d.text((668, 122), "TRANSITION FINGERPRINT & PACING", fill=(255, 255, 255), font=_load_font(16))
    tr = ov["transitions"]
    tbars = [("HARD CUT", tr["hard_cut"], (95, 205, 130)), ("WHITE FLASH", tr["white_flash"], (245, 200, 75)), ("BLACK DIP", tr["black_dip"], (165, 110, 235))]
    for i, (lbl, val, col) in enumerate(tbars):
        y = 168 + i * 44
        d.text((668, y + 4), lbl, fill=(190, 196, 210), font=_load_font(14))
        bw = int(val * 320)
        d.rectangle([800, y, 800 + max(6, bw), y + 26], fill=col)
        d.text((810 + bw, y + 4), f"{val*100:.0f}%", fill=(255, 255, 255), font=_load_font(14))
    d.text((668, 310), f"Flash avg: {tr['flash_duration_frames']:.1f} frames  |  Build: {ov['pacing']['cps_build']} cuts/s -> Climax: {ov['pacing']['cps_climax']} cuts/s", fill=(215, 220, 230), font=_load_font(14))
    d.text((668, 340), f"Avg lag to beat/onset: {ov['audio_sync']['median_lag_ms']:.0f} ms  |  Drop at ~{ov['pacing']['drop_ratio']*100:.0f}% of edit", fill=(180, 188, 204), font=_load_font(14))

    # Panel 3: Color Grade DNA
    d.rectangle([34, 418, 620, 720], fill=(22, 24, 32), outline=(58, 62, 78))
    d.text((52, 434), "LEARNED COLOR GRADE DNA", fill=(255, 255, 255), font=_load_font(16))
    cg = ov["color_grade"]
    lines = [
        f"Black Floor (P5)   : {cg['black_p5']:.1f} / 255",
        f"Midtone (P50)      : {cg['mid_p50']:.1f} / 255",
        f"Highlight (P95)    : {cg['highlight_p95']:.1f} / 255",
        f"Contrast (StdDev)  : {cg['contrast_std']:.1f}",
        f"Saturation Mean    : {cg['sat_mean']:.1f} / 255  ({cg['mono_ratio']*100:.0f}% B&W pixels)",
        f"RGB Tint Gains     : R={cg['r_gain']:.2f}  G={cg['g_gain']:.2f}  B={cg['b_gain']:.2f}",
        f"Letterboxed Edits  : {ov['framing']['letterbox_ratio']*100:.0f}%  (active aspect {ov['framing']['active_aspect_median']:.2f})",
    ]
    for i, ln in enumerate(lines):
        d.text((52, 474 + i * 28), ln, fill=(215, 222, 234), font=_load_font(15))
    # Visual tint swatch
    r = int(max(0, min(255, cg["mid_p50"] * cg["r_gain"] * 1.4)))
    g = int(max(0, min(255, cg["mid_p50"] * cg["g_gain"] * 1.4)))
    b = int(max(0, min(255, cg["mid_p50"] * cg["b_gain"] * 1.4)))
    d.rectangle([52, 676, 220, 704], fill=(r, g, b), outline=(255, 255, 255))
    d.text((234, 681), "AVG GRADE TINT SWATCH", fill=(180, 188, 204), font=_load_font(13))

    # Panel 4: Per-category profiles
    d.rectangle([650, 418, 1246, 720], fill=(22, 24, 32), outline=(58, 62, 78))
    d.text((668, 434), "PER-CATEGORY STYLE PROFILES", fill=(255, 255, 255), font=_load_font(16))
    y = 474
    for cat, prof in sorted(dna.get("by_mood", {}).items()):
        line = (
            f"{cat[:14].ljust(14)} n={prof['samples']:2d} | med={prof['shot_duration']['median_s']:.2f}s | "
            f"flash={prof['transitions']['white_flash']*100:2.0f}% | sat={prof['color_grade']['sat_mean']:4.0f} | bpm={prof['audio_sync']['bpm_median']:5.1f}"
        )
        d.text((668, y), line, fill=(215, 222, 234), font=_load_font(14))
        y += 30
    img.save(out_png)


def main() -> None:
    ap = argparse.ArgumentParser(description="Learn viral editing DNA from real reference videos")
    ap.add_argument("--source-dir", default="")
    ap.add_argument("--release-tag", default="")
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    ap.add_argument("--max-videos", type=int, default=24)
    ap.add_argument("--out-json", default="out/style_dna.json")
    ap.add_argument("--out-report", default="out/style_dna_report.png")
    args = ap.parse_args()

    out_json = Path(args.out_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_json.parent / "_style_tmp"
    staging = tmp_dir / "raw"
    staging.mkdir(parents=True, exist_ok=True)

    if args.source_dir and Path(args.source_dir).exists():
        for p in sorted(Path(args.source_dir).rglob("*")):
            if p.is_file() and (p.suffix.lower() in VIDEO_EXTS or p.suffix.lower() == ".zip"):
                dst = staging / p.name
                if dst.resolve() != p.resolve() and not dst.exists():
                    shutil.copy2(p, dst)
    if args.release_tag:
        ingest_vault.download_release_sources(args.release_tag, args.repo, staging)

    videos = ingest_vault.collect_videos(staging)
    print(f"Found {len(videos)} reference videos to analyze (max={args.max_videos}).", flush=True)
    if not videos:
        raise SystemExit("No videos found to learn editing DNA from.")

    rows: List[Dict] = []
    seen_sha = set()
    for vp in videos:
        if args.max_videos and len(rows) >= args.max_videos:
            break
        dig = ingest_vault.sha256_file(vp)
        if dig in seen_sha:
            continue
        seen_sha.add(dig)
        print(f"[{len(rows)+1}] Analyzing {vp.name}...", flush=True)
        row = analyze_one_edit(vp, tmp_dir)
        if row:
            rows.append(row)
            print(
                f"    -> {row['category']} | {row['cuts_count']} cuts | med={row['shot_median_s']}s | "
                f"flash={row['transitions']['white_flash']*100:.0f}% | bpm={row['bpm']} sync={row['beat_sync_rate']*100:.0f}% | "
                f"sat={row['color']['sat_mean']} mid={row['color']['mid_p50']}",
                flush=True,
            )

    if not rows:
        raise SystemExit("Failed to analyze any reference edits.")

    by_mood: Dict[str, Dict] = {}
    cats = sorted(set(r["category"] for r in rows))
    for cat in cats:
        sub = [r for r in rows if r["category"] == cat]
        by_mood[cat] = aggregate_profile(sub)

    dna = {
        "overall": aggregate_profile(rows),
        "by_mood": by_mood,
        "references": [
            {k: v for k, v in r.items() if k != "shot_durs"} for r in rows
        ],
    }
    out_json.write_text(json.dumps(dna, indent=2), encoding="utf-8")
    render_report_png(dna, rows, Path(args.out_report))
    shutil.rmtree(tmp_dir, ignore_errors=True)
    ov = dna["overall"]
    print(
        f"LEARNED DNA ({ov['samples']} edits, {ov['total_cuts_analyzed']} cuts): "
        f"median_shot={ov['shot_duration']['median_s']}s (p25={ov['shot_duration']['p25_s']}s, p75={ov['shot_duration']['p75_s']}s) | "
        f"flash={ov['transitions']['white_flash']*100:.0f}% dip={ov['transitions']['black_dip']*100:.0f}% | "
        f"bpm={ov['audio_sync']['bpm_median']} beat_sync={ov['audio_sync']['beat_sync_rate']*100:.0f}%",
        flush=True,
    )


if __name__ == "__main__":
    main()
