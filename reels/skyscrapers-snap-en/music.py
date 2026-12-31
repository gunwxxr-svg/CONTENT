#!/usr/bin/env python3
"""Procedural stereo tension-to-typhoon-to-snap score for Why Perfect Skyscrapers Snap (EN)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
GAIN_DB = -12.5
ROOT = Path(__file__).resolve().parents[3]
STORY = sys.argv[1] if len(sys.argv) > 1 else 'skyscrapers-snap-en'

tl = (ROOT / f'src/videos/{STORY}/timeline.ts').read_text(encoding='utf-8')
SHOT = json.loads(re.search(r'SHOT_REAL[^=]*=\s*(\{.*?\});', tl).group(1))
WORDS = json.loads(re.search(r'WORDS_REAL[^=]*=\s*(\[.*?\]);', tl, re.S).group(1))

END = float(WORDS[-1][2]) + 0.35 if WORDS else 68.0
DUR = END + 0.45
N = int(DUR * SR)

T_TYPHOON = float(SHOT.get('typhoon', END * 0.54))
T_SWAY = float(SHOT.get('sway', END * 0.72))
T_SNAP = float(SHOT.get('snap', END * 0.90))

rng = np.random.default_rng(42)


def tt(d: float) -> np.ndarray:
    return np.arange(max(1, int(d * SR))) / SR


def lp(x: np.ndarray, f: float, o: int = 2) -> np.ndarray:
    return signal.lfilter(*signal.butter(o, min(SR / 2 - 50, f) / (SR / 2), 'low'), x)


def hp(x: np.ndarray, f: float, o: int = 2) -> np.ndarray:
    return signal.lfilter(*signal.butter(o, max(10, f) / (SR / 2), 'high'), x)


def env(n: int, a: float, r: float) -> np.ndarray:
    e = np.exp(-np.linspace(0, r, n))
    na = max(1, min(n, int(a * SR)))
    e[:na] *= np.linspace(0, 1, na)
    return e


def add(buf: np.ndarray, x: np.ndarray, t: float) -> None:
    i = int(t * SR)
    n = min(len(x), N - i)
    if n > 0 and i >= 0:
        buf[i : i + n] += x[:n]


def hz(m: int) -> float:
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def pulse_bass(m: int, d: float = 0.26) -> np.ndarray:
    t = tt(d)
    f = hz(m)
    return lp(np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t), 620) * env(len(t), 0.004, 6.5)


def pluck(m: int, d: float = 0.28) -> np.ndarray:
    t = tt(d)
    f = hz(m)
    return lp((np.sin(2 * np.pi * f * t) + 0.28 * np.sin(2 * np.pi * 2 * f * t)) * env(len(t), 0.002, 11.0), 3800)


def pad(ms: list[int], d: float) -> np.ndarray:
    t = tt(d)
    x = sum(np.sin(2 * np.pi * hz(m) * t + 0.25 * np.sin(2 * np.pi * 0.3 * t)) for m in ms)
    e = np.minimum(1.0, np.minimum(t, np.maximum(0.01, d - t)) / 0.35)
    return lp(x * e, 1200)


def kick() -> np.ndarray:
    t = tt(0.24)
    return np.sin(2 * np.pi * (46 + 82 * np.exp(-t * 28)) * t) * env(len(t), 0.002, 7.5)


def tick_hi() -> np.ndarray:
    n = int(0.05 * SR)
    return lp(hp(rng.standard_normal(n), 2800), 6500) * env(n, 0.004, 11)


drums, low, keys, lead = (np.zeros(N) for _ in range(4))

bpm = 104.0
beat = 60.0 / bpm
bar = 4 * beat
ACT1 = [(45, [57, 60, 64]), (41, [53, 57, 60]), (43, [55, 59, 62]), (40, [52, 56, 59])]
STORM = [(38, [50, 53, 57]), (36, [48, 52, 55]), (34, [46, 50, 53]), (33, [45, 49, 52])]
MOTIF = [76, None, 72, 74, None, 69, 71, None]

k = 0
while k * bar < END - 0.1:
    tb = k * bar
    in_storm = tb >= T_TYPHOON
    prog = STORM if in_storm else ACT1
    root, ch = prog[k % 4]
    add(keys, pad(ch, min(bar, END - tb)) * (0.095 if in_storm else 0.065), tb)
    for b in range(4):
        tq = tb + b * beat
        if tq >= END:
            break
        if in_storm or b in (0, 2):
            add(drums, kick() * (0.58 if tb >= T_SWAY else 0.42), tq)
        add(drums, tick_hi() * (0.19 if in_storm else 0.11), tq + beat / 2)
        add(low, pulse_bass(root) * (0.45 if in_storm else 0.30), tq)
        add(low, pulse_bass(root + 12) * 0.22, tq + beat / 2)
    for e, m in enumerate(MOTIF):
        te = tb + e * beat / 2
        if m is not None and te < END and (in_storm or k % 2 == 0):
            add(lead, pluck(m - (2 if in_storm else 0)) * (0.15 if in_storm else 0.12), te)
    k += 1

m = drums + low + keys + lead
m = lp(m - 0.4 * lp(m, 110), 6200)
fade = np.ones(N)
iend = min(N, int(END * SR))
fo = min(iend, int(0.8 * SR))
fade[iend - fo : iend] = np.linspace(1, 0, fo)
fade[iend:] = 0.0
m *= fade
m /= np.abs(m).max() + 1e-9

voice_wav = ROOT / f'public/{STORY}/voice.wav'
if voice_wav.is_file():
    raw = subprocess.run(
        ['ffmpeg', '-v', 'error', '-i', str(voice_wav), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
        capture_output=True, check=True,
    ).stdout
    v = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    v_pad = np.zeros(N)
    v_pad[: min(len(v), N)] = v[: min(len(v), N)]
    ve = np.sqrt(np.maximum(1e-8, lp(v_pad ** 2, 12)))
    duck = 1.0 - 0.56 * np.clip(ve / 0.08, 0.0, 1.0)
    m *= duck

gain = 10 ** (GAIN_DB / 20.0)
st = np.stack([m * gain, np.roll(m, int(0.012 * SR)) * gain * 0.96], axis=1)
out_wav = ROOT / f'public/{STORY}/bed.wav'
out_wav.parent.mkdir(parents=True, exist_ok=True)
wavfile.write(out_wav, SR, np.clip(st * 32767, -32768, 32767).astype(np.int16))
print(f'wrote {out_wav} ({DUR:.2f}s)')
