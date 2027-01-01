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
STORY = sys.argv[1] if len(sys.argv) > 1 else 'vault-brick-en'
tl = (ROOT / f'src/videos/{STORY}/timeline.ts').read_text(encoding='utf-8')
SHOT = json.loads(re.search(r'SHOT_REAL[^=]*=\s*(\{.*?\});', tl).group(1))
bed_path = ROOT / f'public/{STORY}/bed.wav'
_, bed_i16 = wavfile.read(bed_path)
bed = bed_i16.astype(np.float64) / 32768.0
if bed.ndim == 1: bed = np.stack([bed, bed], axis=1)
N = len(bed)
def place(sfx, t, vol=0.24):
    i = int(t * SR)
    if 0 <= i < N:
        n = min(len(sfx), N - i)
        bed[i:i+n, 0] += sfx[:n] * vol
        bed[i:i+n, 1] += sfx[:n] * vol
for _, t in sorted(SHOT.items(), key=lambda x: x[1]):
    if t > 0.15: place(fl.swish(0.22, 1.0), max(0.0, t - 0.06), 0.22)
place(fl.heavy_boom(0.6), 0.6, 0.26)
place(fl.alert(), float(SHOT.get('boss', 13.0)) + 1.0, 0.22)
place(fl.coins_spill(), float(SHOT.get('rival', 27.0)) + 1.0, 0.22)
place(fl.cannon_shot(), float(SHOT.get('blackout', 37.0)) + 0.3, 0.32)
place(fl.door_creak(), float(SHOT.get('loop', 50.0)) + 0.4, 0.26)
wavfile.write(ROOT / f'public/{STORY}/bed_sfx.wav', SR, np.clip(bed * 32767, -32768, 32767).astype(np.int16))
