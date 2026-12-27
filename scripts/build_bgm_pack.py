"""Synthesize a 100% CC0 copyright-free procedural documentary BGM pack (WAV 44.1kHz stereo).

Generates 5 clean, royalty-free investigative documentary tracks for RelateFiles:
  - dark_mystery_drone.wav   (60s seamless moody low pad + harmonic shimmer)
  - investigative_pulse.wav  (60s subtle rhythmic documentary heartbeat + muted bass pulse)
  - chapter_sting.wav        (3.5s cinematic sub-boom + brassy swell for CHAPTER cards)
  - tension_riser.wav        (6.0s smooth rising filter sweep before big reveals)
  - soft_outro_pad.wav       (20s warm resolved chord pad for outro)

Zero copyright claims, zero downloads, deterministic output!
Usage:
  python3 scripts/build_bgm_pack.py --out assets/bgm_pack
"""
import argparse
import os
import wave
import numpy as np

SR = 44100


def write_stereo_wav(path: str, left: np.ndarray, right: np.ndarray) -> None:
    peak = max(1e-6, float(max(np.max(np.abs(left)), np.max(np.abs(right)))))
    norm = 0.72 / peak
    l = np.clip(left * norm, -1.0, 1.0)
    r = np.clip(right * norm, -1.0, 1.0)
    inter = np.empty(l.size * 2, dtype=np.int16)
    inter[0::2] = (l * 32767.0).astype(np.int16)
    inter[1::2] = (r * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(inter.tobytes())
    print(f"[BGM] Saved {os.path.basename(path)} ({len(l)/SR:.1f}s)", flush=True)


def make_drone(dur: float = 60.0):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    freqs = (55.0, 82.41, 110.0, 130.81, 164.81)  # A minor moody drone
    l = np.zeros_like(t)
    r = np.zeros_like(t)
    for i, f in enumerate(freqs):
        wob_l = 1.0 + 0.002 * np.sin(2 * np.pi * (0.07 + i * 0.02) * t)
        wob_r = 1.0 + 0.002 * np.cos(2 * np.pi * (0.08 + i * 0.015) * t)
        amp = 0.45 / (i + 1)
        swell = 0.55 + 0.45 * np.sin(2 * np.pi * (0.04 + i * 0.017) * t + i)
        l += amp * swell * np.sin(2 * np.pi * f * wob_l * t)
        r += amp * swell * np.sin(2 * np.pi * f * wob_r * t + 0.4)
    # Soft fade in/out for seamless looping
    fade = int(SR * 2.0)
    env = np.ones_like(t)
    env[:fade] = np.linspace(0, 1, fade)
    env[-fade:] = np.linspace(1, 0, fade)
    return l * env, r * env


def make_pulse(dur: float = 60.0):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    beat_hz = 1.25  # 75 BPM investigative pulse
    pulse_env = np.exp(-((t * beat_hz) % 1.0) * 6.5)
    sub = np.sin(2 * np.pi * 55.0 * t) * pulse_env * 0.85
    # Subtle soft tick on off-beats
    off_env = np.exp(-(((t * beat_hz + 0.5) % 1.0)) * 26.0)
    rng = np.random.default_rng(7)
    tick = rng.normal(0, 0.14, t.shape) * off_env
    pad_l, pad_r = make_drone(dur)
    return sub * 0.55 + pad_l * 0.52 + tick * 0.25, sub * 0.55 + pad_r * 0.52 + tick * 0.18


def make_chapter_sting(dur: float = 3.5):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    drop_f = 95.0 * np.exp(-t * 1.4) + 38.0
    sub = np.sin(2 * np.pi * np.cumsum(drop_f) / SR) * np.exp(-t * 1.25)
    chord = (
        np.sin(2 * np.pi * 110.0 * t) * 0.35
        + np.sin(2 * np.pi * 164.81 * t) * 0.25
        + np.sin(2 * np.pi * 220.0 * t) * 0.20
    ) * np.exp(-t * 1.05) * (1.0 - np.exp(-t * 14.0))
    return sub + chord * 0.7, sub + chord * 0.72


def make_riser(dur: float = 6.0):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    p = t / dur
    freq = 65.0 * (4.0 ** (p ** 1.4))
    tone = np.sin(2 * np.pi * np.cumsum(freq) / SR) * (p ** 2.2)
    rng = np.random.default_rng(19)
    air = rng.normal(0, 0.22, t.shape) * (p ** 2.6)
    fade_out = np.ones_like(t)
    fo = int(SR * 0.18)
    fade_out[-fo:] = np.linspace(1, 0, fo)
    return (tone + air) * fade_out, (tone * 0.96 + air * 0.85) * fade_out


def make_outro(dur: float = 20.0):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    chord = (
        0.38 * np.sin(2 * np.pi * 110.0 * t)
        + 0.26 * np.sin(2 * np.pi * 164.81 * t)
        + 0.22 * np.sin(2 * np.pi * 220.0 * t)
        + 0.16 * np.sin(2 * np.pi * 261.63 * t)
    )
    env = np.minimum(1.0, t / 2.5) * np.exp(-np.maximum(0.0, t - 4.0) * 0.15)
    return chord * env, chord * env * 0.97


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="assets/bgm_pack")
    args = p.parse_args()
    os.makedirs(args.out, exist_ok=True)
    write_stereo_wav(os.path.join(args.out, "dark_mystery_drone.wav"), *make_drone())
    write_stereo_wav(os.path.join(args.out, "investigative_pulse.wav"), *make_pulse())
    write_stereo_wav(os.path.join(args.out, "chapter_sting.wav"), *make_chapter_sting())
    write_stereo_wav(os.path.join(args.out, "tension_riser.wav"), *make_riser())
    write_stereo_wav(os.path.join(args.out, "soft_outro_pad.wav"), *make_outro())
    print(f"[BGM DONE] 5 copyright-free CC0 tracks ready in {args.out}", flush=True)


if __name__ == "__main__":
    main()
