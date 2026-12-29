#!/usr/bin/env python3
"""Beat, onset, and energy-drop detector for RevangerX beat-synced edits.

Uses librosa (CPU) when available, with a pure-ffmpeg RMS/energy fallback.
Outputs exact beat timestamps, estimated BPM, detected drop time (`drop_s`),
and a dynamic cut schedule:
  - build  : slightly longer atmospheric cuts (1.4 - 2.6s) before the drop
  - drop   : exact cut slammed right on the energy drop (flash + zoom punch)
  - climax : fast rhythmic cuts (0.48 - 1.25s) snapped strictly to beats/onsets
"""
import json
import math
import subprocess
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np


def _probe_duration(audio_path: Path) -> float:
    res = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path),
        ],
        capture_output=True, text=True, check=False,
    )
    try:
        return max(0.0, float((res.stdout or "0").strip()))
    except Exception:
        return 0.0


def _decode_mono_f32(audio_path: Path, sr: int = 22050, max_dur: float = 0.0) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-i", str(audio_path)]
    if max_dur > 0:
        cmd += ["-t", f"{max_dur:.2f}"]
    cmd += ["-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    res = subprocess.run(cmd, capture_output=True, check=False)
    if res.returncode != 0 or not res.stdout:
        return np.zeros(0, dtype=np.float32)
    return np.frombuffer(res.stdout, dtype=np.float32)


def _find_drop(times: np.ndarray, rms_norm: np.ndarray, dur: float, beat_times: List[float]) -> float:
    if len(times) < 10 or dur < 5.0:
        return round(dur * 0.30, 3)

    lo_t = max(1.8, dur * 0.16)
    hi_t = min(dur - 3.0, max(lo_t + 1.0, dur * 0.62))
    best_t = dur * 0.30
    best_score = -1.0

    dt = float(np.median(np.diff(times))) if len(times) > 1 else 0.05
    win = max(3, int(round(1.6 / max(dt, 1e-3))))
    for i in range(win, len(times) - win):
        t = float(times[i])
        if t < lo_t or t > hi_t:
            continue
        before = float(np.mean(rms_norm[i - win: i]))
        after = float(np.mean(rms_norm[i: i + win]))
        peak = float(np.max(rms_norm[i: i + max(2, win // 3)]))
        score = (after - before) * 1.8 + peak * 0.35
        if score > best_score:
            best_score = score
            best_t = t

    # Snap drop to the closest detected beat within 0.35s
    if beat_times:
        nearest = min(beat_times, key=lambda b: abs(b - best_t))
        if abs(nearest - best_t) <= 0.45:
            best_t = nearest
    return round(float(best_t), 3)


def analyze_audio(audio_path: Path, max_duration: float = 0.0) -> Dict:
    sr = 22050
    y = _decode_mono_f32(audio_path, sr=sr, max_dur=max_duration)
    dur = float(len(y) / sr) if len(y) else _probe_duration(audio_path)
    if max_duration > 0 and dur > max_duration:
        dur = max_duration
    if len(y) < sr:
        return {
            "duration_s": round(dur, 3),
            "bpm": 120.0,
            "drop_s": round(min(dur * 0.3, 3.0), 3),
            "beat_times": [round(t, 3) for t in np.arange(0.5, dur, 0.5)],
            "onset_times": [],
            "energy_curve": [],
            "engine": "fallback_empty",
        }

    try:
        import librosa  # type: ignore

        hop = 512
        onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
        tempo, beat_frames = librosa.beat.beat_track(onset_envelope=onset_env, sr=sr, hop_length=hop)
        bpm = float(np.asarray(tempo).reshape(-1)[0]) if np.asarray(tempo).size else 120.0
        if bpm < 55:
            bpm *= 2.0
        elif bpm > 195:
            bpm /= 2.0
        beat_times = [round(float(t), 3) for t in librosa.frames_to_time(beat_frames, sr=sr, hop_length=hop)]
        onset_frames = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr, hop_length=hop, backtrack=True)
        onset_times = [round(float(t), 3) for t in librosa.frames_to_time(onset_frames, sr=sr, hop_length=hop)]
        rms = librosa.feature.rms(y=y, hop_length=hop)[0]
        times = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=hop)
        engine = "librosa"
    except Exception:
        # Pure numpy RMS onset fallback
        hop = 512
        n_frames = max(1, (len(y) - hop) // hop)
        rms = np.array([float(np.sqrt(np.mean(y[i * hop:(i + 1) * hop] ** 2))) for i in range(n_frames)], dtype=np.float32)
        times = (np.arange(n_frames) * hop) / float(sr)
        diff = np.maximum(0.0, np.diff(rms, prepend=rms[0]))
        thresh = float(np.mean(diff) + 1.2 * np.std(diff))
        peaks = [float(times[i]) for i in range(1, len(diff) - 1) if diff[i] > thresh and diff[i] >= diff[i - 1] and diff[i] >= diff[i + 1]]
        beat_times = []
        for t in peaks:
            if not beat_times or (t - beat_times[-1]) >= 0.35:
                beat_times.append(round(t, 3))
        onset_times = beat_times[:]
        bpm = round(60.0 / float(np.median(np.diff(beat_times))), 1) if len(beat_times) >= 3 else 120.0
        bpm = max(65.0, min(185.0, bpm))
        engine = "numpy_rms"

    # Normalize RMS 0..1
    p95 = float(np.percentile(rms, 95)) if len(rms) else 1.0
    rms_norm = np.clip(rms / max(p95, 1e-6), 0.0, 1.2)
    drop_s = _find_drop(times, rms_norm, dur, beat_times)

    # Compact energy curve at 4 Hz for cut-energy lookups
    curve_step = max(1, int(len(times) / max(1, int(dur * 4))))
    energy_curve = [[round(float(times[i]), 2), round(float(rms_norm[i]), 3)] for i in range(0, len(times), curve_step)]

    # If beat detection returned very sparse beats, synthesize a clean grid at estimated BPM
    if len(beat_times) < max(4, int(dur * 0.6)):
        step = 60.0 / max(bpm, 60.0)
        beat_times = [round(t, 3) for t in np.arange(0.0, dur, step)]

    return {
        "duration_s": round(dur, 3),
        "bpm": round(bpm, 1),
        "drop_s": drop_s,
        "beat_times": beat_times,
        "onset_times": onset_times[:200],
        "energy_curve": energy_curve,
        "engine": engine,
    }


def _energy_at(curve: List[List[float]], start_s: float, end_s: float) -> float:
    vals = [e for t, e in curve if start_s <= t <= end_s]
    if not vals:
        return 0.5
    return round(float(sum(vals) / len(vals)), 3)


def build_cut_plan(
    analysis: Dict,
    target_dur: float,
    max_cuts: int = 0,
) -> List[Dict]:
    """Generate a beat-snapped cut schedule: slow build -> DROP HIT -> fast climax cuts."""
    dur = max(2.0, min(target_dur, float(analysis["duration_s"]) or target_dur))
    beat_times = [float(b) for b in analysis.get("beat_times", []) if 0.05 < float(b) < dur - 0.15]
    bpm = float(analysis.get("bpm") or 120.0)
    beat_len = 60.0 / max(60.0, min(195.0, bpm))
    drop_s = float(analysis.get("drop_s") or dur * 0.30)
    if drop_s >= dur - 1.2:
        drop_s = dur * 0.35
    curve = analysis.get("energy_curve", [])

    # Guarantee clean synthetic beat grid if track had sparse beats
    if len(beat_times) < 4:
        beat_times = [round(t, 3) for t in np.arange(beat_len, dur - 0.2, beat_len)]

    # Split beats into build (< drop_s) and post-drop (>= drop_s)
    cuts: List[float] = [0.0]

    # Build phase: atmospheric shots (1.4 - 2.6s), snapping to beats
    pre_beats = [b for b in beat_times if b < drop_s - 0.45]
    cur = 0.0
    for b in pre_beats:
        if (b - cur) >= 1.45:
            cuts.append(round(b, 3))
            cur = b

    # Force exact cut right ON the drop!
    if drop_s > 0.7 and (drop_s - cuts[-1]) >= 0.45:
        cuts.append(round(drop_s, 3))

    # Climax phase: fast rhythmic cuts (every 1-2 beats, 0.50 - 1.25s)
    post_beats = [b for b in beat_times if b > cuts[-1] + 0.35]
    target_step = max(0.55, min(1.05, beat_len * (2.0 if beat_len < 0.46 else 1.0)))
    cur = cuts[-1]
    for b in post_beats:
        if (b - cur) >= target_step and (dur - b) >= 0.45:
            cuts.append(round(b, 3))
            cur = b

    # Ensure total cuts stay crisp and capped if requested
    if max_cuts and len(cuts) > max_cuts:
        # Keep 0.0, drop_s, and evenly thin climax cuts
        must_keep = {0.0, round(drop_s, 3)}
        kept = sorted(set(c for c in cuts if c in must_keep))
        extras = [c for c in cuts if c not in must_keep]
        need = max(0, max_cuts - len(kept))
        if need > 0 and extras:
            step = len(extras) / float(need)
            picked = [extras[min(len(extras) - 1, int(i * step))] for i in range(need)]
            kept = sorted(set(kept + picked))
        cuts = kept

    cuts.append(round(dur, 3))
    slots: List[Dict] = []
    for i, (sa, sb) in enumerate(zip(cuts[:-1], cuts[1:])):
        span = round(sb - sa, 3)
        if span < 0.25:
            continue
        is_drop = abs(sa - drop_s) <= 0.12
        if sb <= drop_s + 0.05:
            phase = "build"
        elif is_drop:
            phase = "drop"
        else:
            phase = "climax"
        energy = _energy_at(curve, sa, sb)
        slots.append({
            "slot": i,
            "start_s": sa,
            "end_s": sb,
            "duration_s": span,
            "phase": phase,
            "is_drop": is_drop,
            "energy": energy,
        })
    return slots


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Analyze audio beats & energy drop")
    ap.add_argument("audio")
    ap.add_argument("--max-dur", type=float, default=20.0)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    info = analyze_audio(Path(args.audio), max_duration=args.max_dur)
    slots = build_cut_plan(info, info["duration_s"])
    result = {"analysis": info, "slots": slots}
    print(f"BPM={info['bpm']} | drop_s={info['drop_s']}s | engine={info['engine']} | cuts={len(slots)}")
    if args.out:
        Path(args.out).write_text(json.dumps(result, indent=2), encoding="utf-8")
