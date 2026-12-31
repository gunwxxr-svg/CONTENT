#!/usr/bin/env python3
"""Pure procedural cinema foley library (numpy/scipy only — zero external wav packs required).

Every generator returns a normalized 1-D float64 numpy array at SR=48000.
Also provides `load_wav_or_synth(rel_path, synth_fn, search_dirs)` so stories can seamlessly
drop real CC0 WAV files in `reels/<slug>/sfx/` or `assets/sfx_dl/` while always having a
guaranteed zero-crash procedural fallback.
"""
from __future__ import annotations

import wave
from pathlib import Path
from typing import Callable, Iterable

import numpy as np
from scipy import signal

SR = 48000
_RNG = np.random.default_rng(77)


def _norm(s: np.ndarray, target: float = 0.98) -> np.ndarray:
    peak = float(np.abs(s).max())
    return s * (target / peak) if peak > 1e-7 else s


def _bp(noise: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    nyq = SR / 2.0
    b, a = signal.butter(order, [max(10.0, lo) / nyq, min(nyq - 50.0, hi) / nyq], 'band')
    return signal.lfilter(b, a, noise)


def _lp(noise: np.ndarray, cutoff: float, order: int = 2) -> np.ndarray:
    b, a = signal.butter(order, min(SR / 2.0 - 50.0, max(10.0, cutoff)) / (SR / 2.0), 'low')
    return signal.lfilter(b, a, noise)


def _hp(noise: np.ndarray, cutoff: float, order: int = 2) -> np.ndarray:
    b, a = signal.butter(order, max(10.0, cutoff) / (SR / 2.0), 'high')
    return signal.lfilter(b, a, noise)


def read_wav_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), 'rb') as wf:
        raw = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float64) / 32768.0
        ch = wf.getnchannels()
        if ch > 1:
            raw = raw.reshape(-1, ch).mean(axis=1)
        sr = wf.getframerate()
    if sr != SR and len(raw) > 0:
        n_out = max(1, int(round(len(raw) * SR / sr)))
        raw = np.interp(np.linspace(0, len(raw) - 1, n_out), np.arange(len(raw)), raw)
    return _norm(raw)


def load_wav_or_synth(
    rel_path: str,
    synth_fn: Callable[[], np.ndarray],
    search_dirs: Iterable[Path] = (),
) -> np.ndarray:
    for d in search_dirs:
        cand = Path(d) / rel_path
        if cand.is_file():
            try:
                return read_wav_mono(cand)
            except Exception:
                pass
    return synth_fn()


# ---------------- Camera & UI ----------------
def swish(dur: float = 0.24, bright: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 1.6
    return _norm(_bp(_RNG.standard_normal(n), 380 * bright, 2900 * bright) * env)


def whip_whoosh(dur: float = 0.34) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    lo = _bp(_RNG.standard_normal(n), 180, 900)
    hi = _bp(_RNG.standard_normal(n), 900, 4600)
    pan = np.sin(np.pi * t / dur) ** 1.4
    return _norm((lo * 0.55 + hi * (0.2 + 0.8 * pan)) * pan)


def pop(freq: float = 480.0, dur: float = 0.09) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (1.0 + 1.2 * np.exp(-t * 48))
    return _norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 36))


def tick(accent: bool = False) -> np.ndarray:
    n = int(0.06 * SR)
    t = np.arange(n) / SR
    f = 1680.0 if accent else 1320.0
    return _norm((np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.3 * t)) * np.exp(-t * 85))


def flip_card() -> np.ndarray:
    n = int(0.08 * SR)
    t = np.arange(n) / SR
    snap = _bp(_RNG.standard_normal(n), 900, 5200) * np.exp(-t * 95)
    clack = np.sin(2 * np.pi * 620 * t) * np.exp(-t * 110)
    return _norm(snap * 0.75 + clack * 0.45)


def shutter() -> np.ndarray:
    a = flip_card()
    gap = np.zeros(int(0.045 * SR))
    b = _bp(_RNG.standard_normal(int(0.05 * SR)), 1200, 6200) * np.exp(-np.arange(int(0.05 * SR)) / SR * 120)
    return _norm(np.concatenate([a, gap, b * 0.85]))


def chime(notes: tuple[float, ...] = (784.0, 988.0, 1175.0), dur: float = 0.72) -> np.ndarray:
    n = int(dur * SR)
    s = np.zeros(n)
    for idx, f in enumerate(notes):
        off = int(idx * 0.11 * SR)
        m = max(0, n - off)
        if m == 0:
            break
        t = np.arange(m) / SR
        s[off:] += (np.sin(2 * np.pi * f * t) + 0.22 * np.sin(2 * np.pi * 2 * f * t)) * np.exp(-t * 5.2) * np.minimum(1.0, t / 0.008)
    return _norm(s)


def alert() -> np.ndarray:
    n = int(0.28 * SR)
    t = np.arange(n) / SR
    return _norm((np.sin(2 * np.pi * 520 * t) + 0.4 * np.sin(2 * np.pi * 780 * t)) * np.exp(-t * 14))


# ---------------- Impacts & Action ----------------
def punch(heavy: bool = False) -> np.ndarray:
    dur = 0.36 if heavy else 0.24
    n = int(dur * SR)
    t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * (42 + 125 * np.exp(-t * 34)) * t) * np.exp(-t * (10 if heavy else 15))
    snap = _lp(_RNG.standard_normal(n), 1800) * np.exp(-t * 48)
    return _norm(sub * 0.85 + snap * 0.45)


def heavy_boom(dur: float = 0.85) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * (32 + 78 * np.exp(-t * 12)) * t) * np.exp(-t * 4.5)
    rumble = _lp(_RNG.standard_normal(n), 320) * np.exp(-t * 3.8)
    return _norm(sub * 0.72 + rumble * 0.65)


def cannon_shot() -> np.ndarray:
    n = int(1.15 * SR)
    t = np.arange(n) / SR
    crack = _bp(_RNG.standard_normal(n), 450, 4200) * np.exp(-t * 28)
    boom = np.sin(2 * np.pi * (36 + 92 * np.exp(-t * 14)) * t) * np.exp(-t * 4.0)
    tail = _lp(_RNG.standard_normal(n), 280) * np.exp(-t * 2.3)
    return _norm(crack * 0.65 + boom * 0.8 + tail * 0.55)


def shotgun_blast() -> np.ndarray:
    n = int(0.75 * SR)
    t = np.arange(n) / SR
    crack = _hp(_RNG.standard_normal(n), 320) * np.exp(-t * 22)
    punch_lo = np.sin(2 * np.pi * (55 + 140 * np.exp(-t * 26)) * t) * np.exp(-t * 11)
    echo = _lp(_RNG.standard_normal(n), 600) * np.exp(-t * 4.2)
    return _norm(crack * 0.7 + punch_lo * 0.65 + echo * 0.4)


def sword_clang() -> np.ndarray:
    n = int(0.68 * SR)
    t = np.arange(n) / SR
    modes = [(980, 1.0, 5.2), (1860, 0.7, 6.4), (2740, 0.5, 8.2), (3920, 0.35, 11.0)]
    s = sum(amp * np.sin(2 * np.pi * f * t) * np.exp(-t * dec) for f, amp, dec in modes)
    ring = _hp(_RNG.standard_normal(n), 2400) * np.exp(-t * 48) * 0.45
    return _norm(s + ring)


def anvil_ring() -> np.ndarray:
    n = int(1.1 * SR)
    t = np.arange(n) / SR
    modes = [(620, 0.8, 3.2), (1380, 1.0, 2.8), (2210, 0.6, 4.0), (3440, 0.35, 5.5)]
    s = sum(amp * np.sin(2 * np.pi * f * t) * np.exp(-t * dec) for f, amp, dec in modes)
    hit = _bp(_RNG.standard_normal(n), 800, 5200) * np.exp(-t * 95) * 0.55
    return _norm(s + hit)


def wood_splinter() -> np.ndarray:
    n = int(0.45 * SR)
    s = np.zeros(n)
    for k in range(7):
        off = int((k * 0.03 + _RNG.random() * 0.025) * SR)
        m = int(0.06 * SR)
        if off + m > n:
            break
        t = np.arange(m) / SR
        s[off : off + m] += _bp(_RNG.standard_normal(m), 600 + k * 240, 4800) * np.exp(-t * 68) * (0.5 + 0.5 * _RNG.random())
    return _norm(s)


def glass_break() -> np.ndarray:
    n = int(0.62 * SR)
    s = _hp(_RNG.standard_normal(n), 2200) * np.exp(-np.arange(n) / SR * 12)
    for i in range(12):
        off = int((i * 0.032 + _RNG.random() * 0.02) * SR)
        m = int(0.09 * SR)
        if off + m > n:
            break
        t = np.arange(m) / SR
        f = 2400 + _RNG.random() * 4800
        s[off : off + m] += np.sin(2 * np.pi * f * t) * np.exp(-t * 36) * 0.45
    return _norm(s)


def coin_clink(pitch: float = 1.0) -> np.ndarray:
    n = int(0.32 * SR)
    t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * 2450 * pitch * t) + 0.6 * np.sin(2 * np.pi * 4120 * pitch * t)) * np.exp(-t * 16)
    return _norm(s)


def coins_spill(count: int = 8) -> np.ndarray:
    n = int(0.85 * SR)
    s = np.zeros(n)
    for i in range(count):
        off = int((i * 0.07 + _RNG.random() * 0.04) * SR)
        c = coin_clink(0.85 + _RNG.random() * 0.42)
        m = min(len(c), n - off)
        if m > 0:
            s[off : off + m] += c[:m] * (0.4 + 0.6 * _RNG.random())
    return _norm(s)


def paper_rustle(dur: float = 0.28) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) * (0.55 + 0.45 * np.sin(2 * np.pi * 16 * t))
    return _norm(_bp(_RNG.standard_normal(n), 1400, 6800) * env)


def splash(dur: float = 0.65) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    body = _bp(_RNG.standard_normal(n), 300, 2600) * np.exp(-t * 5.8)
    spray = _hp(_RNG.standard_normal(n), 2800) * np.exp(-t * 8.5)
    return _norm(body * 0.75 + spray * 0.5)


def dig_pickaxe() -> np.ndarray:
    n = int(0.28 * SR)
    t = np.arange(n) / SR
    clink = (np.sin(2 * np.pi * 1450 * t) + 0.45 * np.sin(2 * np.pi * 2780 * t)) * np.exp(-t * 24)
    grit = _bp(_RNG.standard_normal(n), 450, 2800) * np.exp(-t * 20)
    return _norm(clink * 0.6 + grit * 0.7)


def fuse_sizzle(dur: float = 0.8) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    sizz = _hp(_RNG.standard_normal(n), 3200) * (0.65 + 0.35 * np.sin(2 * np.pi * 28 * t))
    return _norm(sizz)


def heart_thump() -> np.ndarray:
    a = np.sin(2 * np.pi * (45 + 50 * np.exp(-np.arange(int(0.16 * SR)) / SR * 24)) * np.arange(int(0.16 * SR)) / SR) * np.exp(-np.arange(int(0.16 * SR)) / SR * 16)
    gap = np.zeros(int(0.14 * SR))
    b = a * 0.68
    return _norm(np.concatenate([a, gap, b]))


def door_creak(dur: float = 0.65) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 220 + 95 * np.sin(2 * np.pi * 2.1 * t)
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR))
    return _norm(_bp(s, 320, 1800) * np.sin(np.pi * t / dur))


# ---------------- Footsteps ----------------
def footstep(surface: str = 'dirt') -> np.ndarray:
    n = int(0.1 * SR)
    t = np.arange(n) / SR
    if surface == 'wood':
        thud = np.sin(2 * np.pi * (120 + 70 * np.exp(-t * 55)) * t) * np.exp(-t * 42)
        tap = _bp(_RNG.standard_normal(n), 350, 1600) * np.exp(-t * 60)
        return _norm(thud * 0.78 + tap * 0.42)
    if surface == 'stone':
        tap = _bp(_RNG.standard_normal(n), 900, 4200) * np.exp(-t * 88)
        body = np.sin(2 * np.pi * 170 * t) * np.exp(-t * 58)
        return _norm(tap * 0.7 + body * 0.4)
    thud = np.sin(2 * np.pi * (88 + 55 * np.exp(-t * 60)) * t) * np.exp(-t * 46)
    crunch = _lp(_RNG.standard_normal(n), 1900) * np.exp(-t * 56)
    return _norm(thud * 0.62 + crunch * 0.55)


# ---------------- Crowd & Ambient Beds ----------------
def crowd_gasp(dur: float = 0.55) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * np.minimum(1.0, t / dur)) ** 0.8
    return _norm(_bp(_RNG.standard_normal(n), 600, 3200) * env)


def crowd_cheer(dur: float = 1.6) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.minimum(1.0, t / 0.18) * np.exp(-np.maximum(0.0, t - 0.55) * 1.4)
    mod = 0.7 + 0.3 * np.sin(2 * np.pi * 4.5 * t)
    return _norm(_bp(_RNG.standard_normal(n), 420, 3600) * env * mod)


def make_bed(kind: str, length_samples: int) -> np.ndarray:
    """Create a subtle ambient noise bed ('room', 'wind', 'fire', 'ocean', 'mine', 'crowd')."""
    n = max(1, int(length_samples))
    t = np.arange(n) / SR
    noise = _RNG.standard_normal(n)
    if kind == 'wind':
        s = _bp(noise, 140, 680) * (0.65 + 0.35 * np.sin(2 * np.pi * 0.22 * t))
    elif kind == 'ocean':
        wave_env = 0.35 + 0.65 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.18 * t)) ** 2
        s = _lp(noise, 1100) * wave_env
    elif kind == 'fire':
        s = _lp(noise, 480) * 0.45
        pops = (_RNG.random(n) > 0.99965).astype(np.float64) * (_RNG.random(n) * 1.4)
        s += _hp(pops, 1600) * 1.8
    elif kind == 'mine':
        s = _lp(noise, 260) * 0.55
        step = int(SR * 1.9)
        for i0 in range(SR // 2, n - 4000, step):
            tt = np.arange(3600) / SR
            s[i0 : i0 + 3600] += np.sin(2 * np.pi * 1650 * (1 + 0.25 * tt) * tt) * np.exp(-tt * 28) * 0.55
    elif kind == 'crowd':
        s = _bp(noise, 280, 1450) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.9 * t))
    else:
        s = _lp(noise, 650)
    rms = float(np.sqrt(np.mean(s ** 2)))
    return s / max(1e-7, rms)
