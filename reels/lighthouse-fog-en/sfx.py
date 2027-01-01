#!/usr/bin/env python3
from __future__ import annotations
import json, re, sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools'))
import foley_lib as fl
SR = fl.SR
STORY = 'lighthouse-fog-en'
tl = (ROOT / f'src/videos/{STORY}/timeline.ts').read_text(encoding='utf-8')
SHOT = json.loads(re.search(r'SHOT_REAL[^=]*=\s*(\{.*?\});', tl).group(1))
bed_path = ROOT / f'public/{STORY}/bed.wav'
_, bed_i16 = wavfile.read(bed_path)
bed = bed_i16.astype(np.float64) / 32768.0
if bed.ndim == 1: bed = np.stack([bed, bed], axis=1)
N = len(bed)
def place(sfx, t, vol=0.22):
    i = int(t * SR)
    if 0 <= i < N:
        n = min(len(sfx), N - i)
        bed[i:i+n, 0] += sfx[:n] * vol
        bed[i:i+n, 1] += sfx[:n] * vol
for _, t in sorted(SHOT.items(), key=lambda x: x[1]):
    if t > 0.15: place(fl.swish(0.22, 1.0), max(0.0, t - 0.06), 0.22)
place(fl.heavy_boom(0.55), 0.45, 0.24)
place(fl.alert(), float(SHOT.get('flare', 14.0)) + 0.5, 0.25)
place(fl.coins_spill(), float(SHOT.get('fire', 26.0)) + 0.6, 0.22)
peak = np.max(np.abs(bed))
if peak > 0.92: bed *= 0.92 / peak
wavfile.write(bed_path, SR, (np.clip(bed, -1.0, 1.0) * 32767.0).astype(np.int16))
print('[lighthouse-fog-en SFX OK]')
