#!/usr/bin/env python3
from __future__ import annotations
import re, sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
ROOT = Path(__file__).resolve().parents[3]
SR = 48000
STORY = 'pov-confession-en'
tl = (ROOT / f'src/videos/{STORY}/timeline.ts').read_text(encoding='utf-8')
m = re.search(r'END_REAL\s*=\s*([0-9.]+)', tl)
DUR = float(m.group(1)) if m else 38.0
N = int(DUR * SR)
t = np.arange(N, dtype=np.float64) / SR
beat = 60.0 / 108.0
bed = np.zeros((N, 2), dtype=np.float64)
chord = [196.0, 246.94, 293.66, 220.0]
for b in range(int(DUR / beat) + 1):
    ts = b * beat
    i0 = int(ts * SR)
    if i0 >= N: break
    ln = min(int(beat * SR), N - i0)
    tt = np.arange(ln) / SR
    f0 = chord[(b // 4) % len(chord)]
    plk = (np.sin(2*np.pi*f0*tt)*0.45 + np.sin(2*np.pi*f0*1.5*tt)*0.22) * np.exp(-tt * 7.5)
    bed[i0:i0+ln, 0] += plk * 0.16
    bed[i0:i0+ln, 1] += plk * 0.16
bed += 0.03 * np.sin(2 * np.pi * 65.4 * t[:, None])
wavfile.write(ROOT / f'public/{STORY}/bed.wav', SR, (np.clip(bed, -0.85, 0.85) * 32767.0).astype(np.int16))
print('[pov-confession-en MUSIC OK]', DUR)
