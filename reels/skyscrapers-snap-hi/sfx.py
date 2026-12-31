#!/usr/bin/env python3
"""Word-synced cinema foley SFX for Why Perfect Skyscrapers Snap (HI) using pure numpy/scipy foley_lib."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[3]
TOOLS = ROOT / 'tools'
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import foley_lib as fl  # noqa: E402

SR = fl.SR
STORY = sys.argv[1] if len(sys.argv) > 1 else 'skyscrapers-snap-hi'

tl = (ROOT / f'src/videos/{STORY}/timeline.ts').read_text(encoding='utf-8')
SHOT = json.loads(re.search(r'SHOT_REAL[^=]*=\s*(\{.*?\});', tl).group(1))
WORDS = json.loads(re.search(r'WORDS_REAL[^=]*=\s*(\[.*?\]);', tl, re.S).group(1))


def norm(s: str) -> str:
    return re.sub(r'[^\w\u0900-\u097f]', '', s.lower())


def find_t(word: str, after: float = 0.0, fb: float = 0.0) -> float:
    nw = norm(word)
    for w, s, _ in WORDS:
        if s >= after - 0.02 and norm(w) == nw:
            return float(s)
    return fb


bed_path = ROOT / f'public/{STORY}/bed.wav'
sr_b, bed_i16 = wavfile.read(bed_path)
bed = bed_i16.astype(np.float64) / 32768.0
if bed.ndim == 1:
    bed = np.stack([bed, bed], axis=1)
N = len(bed)


def place(sfx: np.ndarray, t: float, vol: float = 0.25, pan: float = 0.0) -> None:
    i = int(t * SR)
    if i < 0 or i >= N:
        return
    n = min(len(sfx), N - i)
    gl = vol * np.cos((pan + 1.0) * np.pi / 4.0)
    gr = vol * np.sin((pan + 1.0) * np.pi / 4.0)
    bed[i : i + n, 0] += sfx[:n] * gl
    bed[i : i + n, 1] += sfx[:n] * gr


t_typhoon = float(SHOT.get('typhoon', 38.0))
t_snap = float(SHOT.get('snap', 63.0))
wind_bed = fl.make_bed('wind', max(1, N - int(t_typhoon * SR)))
i_w = int(t_typhoon * SR)
if i_w < N:
    wlen = min(len(wind_bed), N - i_w)
    ramp = np.minimum(1.0, np.arange(wlen) / (1.5 * SR))
    bed[i_w : i_w + wlen, 0] += wind_bed[:wlen] * 0.14 * ramp
    bed[i_w : i_w + wlen, 1] += wind_bed[:wlen] * 0.13 * ramp

for name, t in sorted(SHOT.items(), key=lambda x: x[1]):
    if t > 0.1:
        place(fl.swish(0.24, 1.05), max(0.0, t - 0.08), vol=0.22)

place(fl.heavy_boom(0.65), find_t('गेंद', 0.0, 1.2), vol=0.28)
place(fl.anvil_ring(), find_t('स्टील', 0.0, 1.0), vol=0.16)
place(fl.alert(), find_t('चेहरा', float(SHOT.get('boss', 12.0)), 18.0), vol=0.20)
place(fl.coins_spill(), find_t('करोड़ों', float(SHOT.get('boss', 12.0)), 20.0), vol=0.22)
place(fl.chime(), find_t('पहले', float(SHOT.get('rival', 25.0)), 28.0), vol=0.14)
place(fl.whip_whoosh(0.36), find_t('तूफान', t_typhoon, t_typhoon + 0.2), vol=0.30)
place(fl.heavy_boom(0.75), find_t('टकराती', t_typhoon, t_typhoon + 3.0), vol=0.28)
place(fl.whip_whoosh(0.32), find_t('बाईं', t_typhoon, t_typhoon + 7.0), vol=0.22, pan=-0.55)
place(fl.whip_whoosh(0.32), find_t('दाईं', t_typhoon, t_typhoon + 8.5), vol=0.22, pan=0.55)
place(fl.glass_break(), find_t('शीशे', float(SHOT.get('sway', 50.0)), 53.0), vol=0.30)
place(fl.heavy_boom(0.6), find_t('छत', float(SHOT.get('sway', 50.0)), 56.0), vol=0.28)
place(fl.door_creak(), find_t('कराहकर', t_snap, t_snap + 2.5), vol=0.30)
place(fl.cannon_shot(), find_t('टूट', t_snap, t_snap + 3.2), vol=0.38)
place(fl.glass_break(), find_t('टूट', t_snap, t_snap + 3.2) + 0.08, vol=0.25)

out_wav = ROOT / f'public/{STORY}/bed_sfx.wav'
wavfile.write(out_wav, SR, np.clip(bed * 32767, -32768, 32767).astype(np.int16))
print(f'wrote {out_wav} ({N / SR:.2f}s)')
