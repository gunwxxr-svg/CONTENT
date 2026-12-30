#!/usr/bin/env python3
"""Beat, onset, and energy-drop detector for RevangerX beat-synced edits (v4).

v4 Upgrades:
  - Extends BPM beat grid smoothly to the very end of the audio track (zero 4.7s outro dead holds!).
  - Accepts optional learned `style_dna` profile so cut pacing matches real viral edits
    (p25/median/p75 shot duration & build vs climax acceleration).
"""
import json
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


def _find_drop(times: np.ndarray, rms_norm: np.ndarray, dur: float, beat_times: List[float], target_drop_ratio: float = 0.28) -> float:
    if len(times) < 10 or dur < 5.0:
        return round(dur * target_drop_ratio, 3)

    lo_t = max(1.6, dur * 0.14)
    hi_t = min(dur - 2.8, max(lo_t + 1.0, dur * 0.56))
    best_t = dur * target_drop_ratio
    best_score = -1.0

    dt = float(np.median(np.diff(times))) if len(times) > 1 else 0.05
    win = max(3, int(round(1.5 / max(dt, 1e-3))))
    for i in range(win, len(times) - win):
        t = float(times[i])
        if t < lo_t or t > hi_t:
            continue
        before = float(np.mean(rms_norm[i - win: i]))
        after = float(np.mean(rms_norm[i: i + win]))
        peak = float(np.max(rms_norm[i: i + max(2, win // 3)]))
        score = (after - before) * 1.9 + peak * 0.35
        if score > best_score:
            best_score = score
            best_t = t

    if beat_times:
        nearest = min(beat_times, key=lambda b: abs(b - best_t))
        if abs(nearest - best_t) <= 0.45:
            best_t = nearest
    return round(float(best_t), 3)


def _extend_beat_grid(beat_times: List[float], bpm: float, dur: float) -> List[float]:
    """Ensure beats run cleanly all the way to the end of the track (prevents outro freeze!)."""
    step = 60.0 / max(60.0, min(195.0, bpm))
    if not beat_times:
        return [round(t, 3) for t in np.arange(step, dur - 0.15, step)]
    out = sorted(set(round(float(b), 3) for b in beat_times if 0.05 < float(b) < dur - 0.10))
    # Fill start gap if first beat is late
    while out and out[0] > step * 1.45:
        out.insert(0, round(out[0] - step, 3))
    # Fill end gap if librosa stopped tracking early near fade-out
    while out and (dur - out[-1]) > step * 1.35:
        nxt = round(out[-1] + step, 3)
        if nxt >= dur - 0.15:
            break
        out.append(nxt)
    return [b for b in out if 0.08 < b < dur - 0.12]


def analyze_audio(audio_path: Path, max_duration: float = 0.0) -> Dict:
    sr = 22050
    y = _decode_mono_f32(audio_path, sr=sr, max_dur=max_duration)
    dur = float(len(y) / sr) if len(y) else _probe_duration(audio_path)
    if max_duration > 0 and dur > max_duration:
        dur = max_duration
    if len(y) < sr:
        beats = _extend_beat_grid([], 124.0, dur)
        return {
            "duration_s": round(dur, 3), "bpm": 124.0,
            "drop_s": round(min(dur * 0.28, 3.0), 3),
            "beat_times": beats, "onset_times": [], "energy_curve": [],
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

    beat_times = _extend_beat_grid(beat_times, bpm, dur)
    p95 = float(np.percentile(rms, 95)) if len(rms) else 1.0
    rms_norm = np.clip(rms / max(p95, 1e-6), 0.0, 1.2)
    drop_s = _find_drop(times, rms_norm, dur, beat_times)

    curve_step = max(1, int(len(times) / max(1, int(dur * 4))))
    energy_curve = [[round(float(times[i]), 2), round(float(rms_norm[i]), 3)] for i in range(0, len(times), curve_step)]

    return {
        "duration_s": round(dur, 3),
        "bpm": round(bpm, 1),
        "drop_s": drop_s,
        "beat_times": beat_times,
        "onset_times": onset_times[:250],
        "energy_curve": energy_curve,
        "engine": engine,
    }


def _energy_at(curve: List[List[float]], start_s: float, end_s: float) -> float:
    vals = [e for t, e in curve if start_s <= t <= end_s]
    return round(float(sum(vals) / len(vals)), 3) if vals else 0.5


def build_cut_plan(
    analysis: Dict,
    target_dur: float,
    max_cuts: int = 0,
    style_profile: Optional[Dict] = None,
) -> List[Dict]:
    """Generate a DNA-tuned beat-locked cut schedule with ZERO long dead holds."""
    dur = max(2.0, min(target_dur, float(analysis["duration_s"]) or target_dur))
    bpm = float(analysis.get("bpm") or 120.0)
    beat_len = 60.0 / max(60.0, min(195.0, bpm))
    beat_times = _extend_beat_grid(analysis.get("beat_times", []), bpm, dur)
    drop_s = float(analysis.get("drop_s") or dur * 0.28)
    if drop_s >= dur - 1.5:
        drop_s = dur * 0.30
    curve = analysis.get("energy_curve", [])

    # Pull learned pacing directly from real viral edits' DNA!
    if style_profile:
        sd = style_profile.get("shot_duration", {})
        med_s = float(sd.get("median_s", 0.78))
        p25_s = float(sd.get("p25_s", 0.48))
        p75_s = float(sd.get("p75_s", 1.25))
        build_step = max(0.75, min(2.0, p75_s * 1.15))
        climax_step = max(0.35, min(0.95, max(p25_s, med_s * 0.80)))
        max_hold = max(1.1, min(2.2, p75_s * 1.45))
    else:
        build_step = 1.25
        climax_step = max(0.45, min(0.85, beat_len))
        max_hold = 1.65

    cuts: List[float] = [0.0]

    # Build phase: moody rhythmic cuts snapped to beats
    cur = 0.0
    for b in beat_times:
        if b >= drop_s - 0.35:
            break
        if (b - cur) >= build_step:
            cuts.append(round(b, 3))
            cur = b

    # Exact DROP HIT cut
    if drop_s > 0.6 and (drop_s - cuts[-1]) >= 0.35:
        cuts.append(round(drop_s, 3))

    # Climax phase: fast beat-locked cuts all the way to the END
    cur = cuts[-1]
    for b in beat_times:
        if b <= cur + 0.25 or b >= dur - 0.32:
            continue
        if (b - cur) >= climax_step:
            cuts.append(round(b, 3))
            cur = b

    # Safety split any leftover tail longer than max_hold
    while (dur - cuts[-1]) > max_hold:
        nxt = round(cuts[-1] + max(0.5, min(climax_step * 1.25, max_hold * 0.75)), 3)
        if dur - nxt < 0.38:
            break
        cuts.append(nxt)

    if max_cuts and len(cuts) > max_cuts:
        must = {0.0, round(drop_s, 3)}
        kept = sorted(set(c for c in cuts if c in must))
        extras = [c for c in cuts if c not in must]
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
        if span < 0.22:
            continue
        is_drop = abs(sa - drop_s) <= 0.12
        phase = "build" if sb <= drop_s + 0.05 else ("drop" if is_drop else "climax")
        slots.append({
            "slot": i,
            "start_s": sa,
            "end_s": sb,
            "duration_s": span,
            "phase": phase,
            "is_drop": is_drop,
            "energy": _energy_at(curve, sa, sb),
        })
    return slots
