#!/usr/bin/env python3
"""Universal procedural stereo music bed for animated-shorts-kit (zero external samples).

Automatically reads shot timings (`SHOT_REAL`) & word timings (`WORDS_REAL`) from
`src/videos/<story>/timeline.ts` (works cleanly with Hindi Devanagari & English):
  - Act 1 (0 -> reveal): Curious minor marimba/pizzicato groove + warm pad
  - Turn beat (shift): Clean hard stop -> short suspense pulse
  - Act 2 (reveal -> end): Bright uplifting major travel/payoff groove + fadeout
  - Ducked -7 dB smoothly under narration (`public/<story>/voice.wav`) -> `bed.wav`.

Usage: python3 tools/music_procedural.py <story_id>  (or copy to reels/<slug>/music.py)
"""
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
GAIN_DB = -13.2
ROOT = Path(__file__).resolve().parents[3]
STORY = sys.argv[1] if len(sys.argv) > 1 else '01_example'

tl = (ROOT / f'src/videos/{STORY}/timeline.ts').read_text(encoding='utf-8')
SHOT = json.loads(re.search(r'SHOT_REAL[^=]*=\s*(\{.*?\});', tl).group(1))
WORDS = json.loads(re.search(r'WORDS_REAL[^=]*=\s*(\[.*?\]);', tl, re.S).group(1))


def norm(s: str) -> str:
    return re.sub(r'[^a-z0-9\u0900-\u097f]', '', s.lower())


def find_word(w: str, after: float = 0.0, fallback: float = 0.0) -> float:
    nw = norm(w)
    for x, s, _ in WORDS:
        if s >= after - 0.02 and norm(x) == nw:
            return float(s)
    return fallback


END = float(WORDS[-1][2]) + 0.35 if WORDS else 45.0
DUR = END + 0.55
N = int(DUR * SR)

shot_times = sorted(float(v) for v in SHOT.values())
T_MOTIF = shot_times[1] if len(shot_times) > 1 else END * 0.12
T_SHIFT = float(SHOT.get('shift') or SHOT.get('turn') or (shot_times[len(shot_times) // 2] if len(shot_times) > 2 else END * 0.42))
T_WALK = float(SHOT.get('walk') or SHOT.get('reveal') or min(END - 2.0, T_SHIFT + 1.4))

rng = np.random.default_rng(11)


def tt(d: float) -> np.ndarray:
    return np.arange(int(d * SR)) / SR


def lp(x: np.ndarray, f: float, o: int = 2) -> np.ndarray:
    return signal.lfilter(*signal.butter(o, f / (SR / 2), 'low'), x)


def hp(x: np.ndarray, f: float, o: int = 2) -> np.ndarray:
    return signal.lfilter(*signal.butter(o, f / (SR / 2), 'high'), x)


def env(n: int, a: float, r: float) -> np.ndarray:
    e = np.exp(-np.linspace(0, r, n))
    na = max(1, int(a * SR))
    e[:na] *= np.linspace(0, 1, na)
    return e


def add(buf: np.ndarray, x: np.ndarray, t: float) -> None:
    i = int(t * SR)
    n = min(len(x), N - i)
    if n > 0 and i >= 0:
        buf[i : i + n] += x[:n]


def hz(m: int) -> float:
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def kick() -> np.ndarray:
    t = tt(0.22)
    return np.sin(2 * np.pi * (50 + 68 * np.exp(-t * 30)) * t) * env(len(t), 0.002, 7)


def shaker() -> np.ndarray:
    n = int(0.06 * SR)
    return lp(hp(rng.standard_normal(n), 2400), 5800) * env(n, 0.008, 8)


def bass(m: int, d: float = 0.24) -> np.ndarray:
    t = tt(d)
    f = hz(m)
    return lp(np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t), 850) * env(len(t), 0.005, 5)


def marimba(m: int, d: float = 0.30) -> np.ndarray:
    t = tt(d)
    f = hz(m)
    return lp((np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * env(len(t), 0.002, 10), 4200)


def keys_stab(ms: list[int], d: float = 0.48) -> np.ndarray:
    t = tt(d)
    x = sum(np.sin(2 * np.pi * hz(m) * t) + 0.16 * np.sin(2 * np.pi * hz(m) * 3.0 * t) * np.exp(-t * 11) for m in ms)
    return lp(x * env(len(t), 0.006, 4.2), 3000)


def pad(ms: list[int], d: float) -> np.ndarray:
    t = tt(d)
    if len(t) == 0:
        return t
    x = sum(np.sin(2 * np.pi * hz(m) * t + 0.35 * np.sin(2 * np.pi * 0.25 * t)) for m in ms)
    e = np.minimum(1.0, np.minimum(t, np.maximum(0.01, d - t)) / 0.45)
    return lp(x * e, 1300)


bpm = 96.0
beat = 60.0 / bpm
bar = 4 * beat
MINOR = [(45, [57, 60, 64]), (43, [55, 59, 62]), (41, [53, 57, 60]), (40, [52, 56, 59])]
MAJOR = [(48, [60, 64, 67]), (43, [55, 59, 62]), (45, [57, 60, 64]), (41, [53, 57, 60])]
BASS_STEP = [0, None, 12, 0, None, 7, None, 10]
MOTIF = [76, None, 74, 72, None, 69, 72, None]
BRIGHT = [72, None, 76, 79, None, 81, 79, None]

drums, low, keys, lead = (np.zeros(N) for _ in range(4))


def groove(t0: float, t1: float, prog: list[tuple[int, list[int]]], motif: list[int | None], motif_from: float) -> None:
    k = 0
    while t0 + k * bar < t1 - 0.05:
        tb = t0 + k * bar
        root, ch = prog[k % 4]
        add(keys, pad(ch, min(bar, t1 - tb)) * 0.075, tb)
        for b in range(4):
            tq = tb + b * beat
            if tq >= t1:
                break
            if b in (0, 2):
                add(drums, kick() * 0.48, tq)
            add(drums, shaker() * 0.11, tq)
            add(drums, shaker() * 0.20, tq + beat / 2)
            add(keys, keys_stab(ch) * (0.18 if b % 2 else 0.12), tq + beat / 2)
        for e, s in enumerate(BASS_STEP):
            te = tb + e * beat / 2
            if s is not None and te < t1:
                add(low, bass(root + s) * 0.36, te)
        if tb >= motif_from and k % 2 == 1:
            for e, m in enumerate(motif):
                te = tb + e * beat / 2
                if m is not None and te < t1:
                    add(lead, marimba(m) * 0.17, te)
        k += 1


groove(0.0, T_SHIFT, MINOR, MOTIF, T_MOTIF)

t_tense = min(T_WALK - 0.2, T_SHIFT + 0.75)
if T_WALK > t_tense + 0.2:
    add(keys, pad([45, 52, 57], T_WALK - t_tense) * 0.09, t_tense)
    kb = 0
    while t_tense + kb * beat < T_WALK - 0.15:
        add(low, bass(33, 0.28) * 0.52, t_tense + kb * beat)
        kb += 1

groove(T_WALK, END, MAJOR, BRIGHT, T_WALK)

m = 1.0 * drums + 1.0 * low + 1.0 * keys + 0.9 * lead
m = lp(m - 0.45 * lp(m, 120), 6200)

i0 = max(int(0.03 * SR), int(T_SHIFT * SR))
i1 = min(N, int(t_tense * SR))
fc = int(0.03 * SR)
if i0 < i1:
    m[i0 - fc : i0] *= np.linspace(1, 0, fc)
    m[i0:i1] = 0.0

fade = np.ones(N)
iend = min(N, int(END * SR))
fo = min(iend, int(1.3 * SR))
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
    lev = np.zeros(N)
    lev[: min(N, len(v))] = np.abs(v[:N])
    lev = signal.lfilter([1 - 0.9993], [1, -0.9993], lev)
    lev /= np.percentile(lev, 95) + 1e-9
    m *= 1.0 - (1.0 - 10.0 ** (-7.0 / 20.0)) * np.clip(lev * 1.5, 0.0, 1.0)

st = np.stack([m * 0.96, m], 1)
st *= 10.0 ** (GAIN_DB / 20.0) / (np.abs(st).max() + 1e-12)
assert np.abs(st).max() < 1.0, 'bed clips'
out_wav = ROOT / f'public/{STORY}/bed.wav'
out_wav.parent.mkdir(parents=True, exist_ok=True)
wavfile.write(out_wav, SR, (st * 32767).astype(np.int16))
print(f'MUSIC READY: {out_wav} ({DUR:.2f}s, shift={T_SHIFT:.2f}s, walk={T_WALK:.2f}s)')
