#!/usr/bin/env python3
from __future__ import annotations
import json, re, sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
SR = 48000
ROOT = Path(__file__).resolve().parents[3]
STORY = sys.argv[1] if len(sys.argv) > 1 else 'vault-brick-en'
tl = (ROOT / f'src/videos/{STORY}/timeline.ts').read_text(encoding='utf-8')
WORDS = json.loads(re.search(r'WORDS_REAL[^=]*=\s*(\[.*?\]);', tl, re.S).group(1))
END = float(WORDS[-1][2]) + 0.4 if WORDS else 55.0
N = int((END + 0.5) * SR)
t = np.arange(N) / SR
# Clean minimal pulse bass & chime groove at -14 dB under VO
pulse = 0.07 * np.sin(2 * np.pi * 65.4 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 2.0 * t))
shimmer = 0.03 * np.sin(2 * np.pi * 261.6 * t) * np.exp(-((t % 1.0) * 3.5))
stereo = np.stack([pulse + shimmer, pulse + shimmer * 0.9], axis=1)
wavfile.write(ROOT / f'public/{STORY}/bed.wav', SR, np.clip(stereo * 32767, -32768, 32767).astype(np.int16))
