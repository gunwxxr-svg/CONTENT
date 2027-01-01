#!/usr/bin/env python3
"""Pure Punjabi Voiceover (Fish Audio FREE s3-pro-free -> s2.1-pro-free) +
Free Punjabi-Dhol x 808 Trap Beat + Comedy/Action SFX mixer for Modern Bhapa reel.

Outputs:
  - <out_dir>/audio_mix.wav   (48kHz stereo, loudnormed -14 LUFS)
  - <out_dir>/timings.json    (exact scene & line timestamps for build_video.py)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
RNG = np.random.default_rng(2027)

GURPREET_PA = '4353f2ba29614cadbcd76e94538bbfcc'  # Pure Punjabi Male (langs=pa)
SIMRAN_PA = 'c802b310ae2441cd8e72d77afc382e56'    # Pure Punjabi Female (langs=pa)

# Strictly FREE Fish Audio models only — NEVER paid models!
FREE_MODELS = ['s3-pro-free', 's2.1-pro-free']
_DEAD_MODELS: set[str] = set()

LINES = [
    {
        'id': 'intro_lv',
        'speaker': 'gurpreet',
        'ref': GURPREET_PA,
        'text': 'ਪਾ ਕੇ ਫਿਰਾਂ ਐਲ ਵੀ ਦੇ ਸ਼ੂ! ... ਰੱਬ ਦਾ ਹੱਥ ਸਿਰ ਉੱਤੇ, ਪੈਰ ਲੈਂਬੋ ਵਿੱਚ! ਨੀ ਤੇਰੇ ਸ਼ਹਿਰ ਐਂਟਰੀ ਹੋ ਗਈ ਆ, ਜੈਕਟਾਂ ਕੈਂਬੋ ਨੇ!',
        'gap_after': 0.30,
    },
    {
        'id': 'chhori_react',
        'speaker': 'simran',
        'ref': SIMRAN_PA,
        'text': 'ਓਏ ਹੋਏ! ਇੰਨੀ ਸੋਹਣੀ ਲੈਂਬੋ ਤੇ ਐਨੇ ਮਹਿੰਗੇ ਸ਼ੂ! ਇਹ ਕੌਣ ਆ ਗਏ ਸਾਡੇ ਸ਼ਹਿਰ?',
        'gap_after': 0.25,
    },
    {
        'id': 'ankhi_diler',
        'speaker': 'gurpreet',
        'ref': GURPREET_PA,
        'text': 'ਬੰਦੇ ਅਣਖੀ ਦਿਲੇਰ, ਸਾਰੇ ਨਸਲੀ ਤੇ ਅਸਲੀ! ਬੇਟਾ ਹਾਲੇ ਤਾਂ ਇਹ ਬੇਬੀਆਂ ਦਾ ਡੈਮੋ ਆ!',
        'gap_after': 0.25,
    },
    {
        'id': 'time_card',
        'speaker': 'none',
        'ref': '',
        'text': '',
        'dur': 1.75,
        'gap_after': 0.0,
    },
    {
        'id': 'yaari',
        'speaker': 'gurpreet',
        'ref': GURPREET_PA,
        'text': 'ਜਦੋਂ ਗੱਲ ਯਾਰੀ ਦੀ ਤੇ ਵਫ਼ਾਦਾਰੀ ਦੀ ਹੋਵੇ, ਤਾਂ ਸਾਡੇ ਵਰਗੇ ਕਿਸੇ ਤੋਂ ਨਹੀਂ ਹਾਰਦੇ! ਮਾਰੇ ਜਾਣ ਦੇ ਬਾਅਦ ਵੀ ਨਾਮ ਚੱਲਦਾ!',
        'gap_after': 0.28,
    },
    {
        'id': 'industry_khauf',
        'speaker': 'gurpreet',
        'ref': GURPREET_PA,
        'text': 'ਤੇ ਗੱਲ ਕਲਾਕਾਰੀ ਦੀ... ਸਾਡੇ ਆਉਣ ਦੇ ਬਾਅਦ ਪੂਰੀ ਇੰਡਸਟਰੀ ਖ਼ੌਫ਼ ਵਿੱਚ ਆ ਗਈ ਆ!',
        'gap_after': 0.30,
    },
    {
        'id': 'map_flex',
        'speaker': 'gurpreet',
        'ref': GURPREET_PA,
        'text': 'ਮਾਝਾ, ਮਾਲਵਾ, ਦੋਆਬਾ... ਤੇ ਦਿੱਲੀ ਹਰਿਆਣਾ! ਹਰ ਪਾਸੇ ਬੱਸ ਇੱਕੋ ਨਾਮ!',
        'gap_after': 0.35,
    },
    {
        'id': 'end_card',
        'speaker': 'none',
        'ref': '',
        'text': '',
        'dur': 3.2,
        'gap_after': 0.0,
    },
]


def norm(x: np.ndarray, t: float = 0.96) -> np.ndarray:
    m = float(np.abs(x).max())
    return x * (t / m) if m > 1e-7 else x


def bp(x: np.ndarray, lo: float, hi: float, o: int = 2) -> np.ndarray:
    nyq = SR / 2.0
    b, a = signal.butter(o, [max(10.0, lo) / nyq, min(nyq - 50.0, hi) / nyq], 'band')
    return signal.lfilter(b, a, x)


def lp(x: np.ndarray, f: float, o: int = 2) -> np.ndarray:
    b, a = signal.butter(o, min(SR / 2.0 - 50.0, max(10.0, f)) / (SR / 2.0), 'low')
    return signal.lfilter(b, a, x)


def hp(x: np.ndarray, f: float, o: int = 2) -> np.ndarray:
    b, a = signal.butter(o, max(10.0, f) / (SR / 2.0), 'high')
    return signal.lfilter(b, a, x)


def tt(d: float) -> np.ndarray:
    return np.arange(max(1, int(d * SR))) / SR


def synth_fish(text: str, ref_id: str, out_mp3: Path, api_key: str) -> str:
    payload = json.dumps({'text': text, 'reference_id': ref_id, 'format': 'mp3'}).encode('utf-8')
    last_err: Exception | None = None
    for mod in FREE_MODELS:
        if mod in _DEAD_MODELS:
            continue
        for att in range(2):
            req = urllib.request.Request(
                'https://api.fish.audio/v1/tts',
                data=payload,
                method='POST',
                headers={
                    'Authorization': f'Bearer {api_key}',
                    'Content-Type': 'application/json',
                    'model': mod,
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=18) as resp:
                    data = resp.read()
                if len(data) < 512:
                    raise RuntimeError(f'tiny audio ({len(data)}B)')
                out_mp3.write_bytes(data)
                return mod
            except urllib.error.HTTPError as e:
                last_err = e
                print(f'note: fish({mod}) HTTP {e.code}', flush=True)
                if e.code in (401, 402, 403, 404):
                    _DEAD_MODELS.add(mod)
                    break
            except Exception as e:
                last_err = e
                print(f'note: fish({mod}) err: {e}', flush=True)
                if 'timed out' in str(e).lower():
                    _DEAD_MODELS.add(mod)
                    break
                time.sleep(0.5 * (att + 1))
    raise RuntimeError(f'All Fish free models failed: {last_err}')


def load_48k_mono(mp3: Path) -> np.ndarray:
    raw = subprocess.run(
        ['ffmpeg', '-v', 'error', '-y', '-i', str(mp3), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
        capture_output=True, check=True,
    ).stdout
    x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    if len(x) == 0:
        return x
    idx = np.where(np.abs(x) > 0.008 * float(np.abs(x).max() + 1e-9))[0]
    if len(idx):
        i0 = max(0, int(idx[0]) - int(0.02 * SR))
        i1 = min(len(x), int(idx[-1]) + int(0.05 * SR))
        x = x[i0:i1]
    return norm(x, 0.92)


# ---------------- Free Procedural SFX ----------------
def sfx_lambo_rev(dur: float = 1.6) -> np.ndarray:
    t = tt(dur)
    f0 = 72 + 190 * (t / dur) ** 1.3 + 22 * np.sin(2 * np.pi * 6.5 * t)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    eng = np.tanh((np.sin(ph) + 0.65 * np.sin(2 * ph) + 0.35 * np.sin(3 * ph)) * 1.8)
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.55
    screech = bp(RNG.standard_normal(len(t)), 1400, 3200) * np.exp(-((t - dur * 0.72) ** 2) / 0.018) * 0.35
    return norm(lp(eng, 1600) * env * 0.75 + screech)


def sfx_sparkle() -> np.ndarray:
    t = tt(0.75)
    out = np.zeros_like(t)
    for i, f in enumerate([1046.5, 1318.5, 1568.0, 2093.0]):
        off = int(i * 0.08 * SR)
        m = len(t) - off
        if m > 0:
            tm = np.arange(m) / SR
            out[off:] += (np.sin(2 * np.pi * f * tm) + 0.3 * np.sin(4 * np.pi * f * tm)) * np.exp(-tm * 6.5)
    return norm(out)


def sfx_whoosh(dur: float = 0.28) -> np.ndarray:
    t = tt(dur)
    env = np.sin(np.pi * t / dur) ** 1.5
    return norm(bp(RNG.standard_normal(len(t)), 350, 3400) * env)


def sfx_harp_card() -> np.ndarray:
    notes = [523.25, 587.33, 659.25, 783.99, 987.77, 1046.5, 1318.5]
    n = int(1.65 * SR)
    out = np.zeros(n)
    for i, f in enumerate(notes):
        off = int(i * 0.095 * SR)
        m = n - off
        if m <= 0:
            break
        t = np.arange(m) / SR
        out[off:] += (np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 3.2) * np.minimum(1.0, t / 0.006)
    return norm(out)


def sfx_boom() -> np.ndarray:
    t = tt(0.85)
    sub = np.sin(2 * np.pi * (38 + 105 * np.exp(-t * 16)) * t) * np.exp(-t * 4.2)
    punch = lp(RNG.standard_normal(len(t)), 900) * np.exp(-t * 22)
    return norm(sub * 0.85 + punch * 0.4)


def sfx_record_scratch() -> np.ndarray:
    t = tt(0.42)
    freq = 600 + 900 * np.sin(2 * np.pi * 8.5 * t) * np.exp(-t * 3.5)
    sig = np.sin(2 * np.pi * np.cumsum(freq) / SR) + 0.5 * bp(RNG.standard_normal(len(t)), 800, 3800)
    return norm(sig * np.sin(np.pi * t / 0.42))


def sfx_pop(f: float = 540.0) -> np.ndarray:
    t = tt(0.11)
    fr = f * (1.0 + 1.4 * np.exp(-t * 42))
    return norm(np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 34))


def sfx_alarm() -> np.ndarray:
    t = tt(0.42)
    return norm((np.sin(2 * np.pi * 660 * t) + 0.3 * np.sin(2 * np.pi * 990 * t)) * np.exp(-t * 10))


def sfx_cheer(dur: float = 2.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = bp(RNG.standard_normal(n), 450, 2600)
    mod = 0.7 + 0.3 * np.sin(2 * np.pi * 5.2 * t)
    env = np.minimum(1.0, t / 0.15) * np.exp(-np.maximum(0, t - 0.5) * 1.4)
    return norm(noise * mod * env)


# ---------------- Free 98 BPM Punjabi-Dhol x 808 Trap Beat ----------------
def build_beat(total_s: float) -> np.ndarray:
    N = int(total_s * SR)
    out = np.zeros(N)
    bpm = 98.0
    beat = 60.0 / bpm
    bar = 4 * beat

    def add(x: np.ndarray, t0: float, vol: float = 1.0) -> None:
        i = int(t0 * SR)
        if i < 0 or i >= N:
            return
        n = min(len(x), N - i)
        out[i : i + n] += x[:n] * vol

    def hz(m: int) -> float:
        return 440.0 * 2.0 ** ((m - 69) / 12.0)

    def kick808(m: int = 33, dur: float = 0.34) -> np.ndarray:
        t = tt(dur)
        f = hz(m) * (1.0 + 2.4 * np.exp(-t * 36))
        return np.tanh(np.sin(2 * np.pi * np.cumsum(f) / SR) * 1.35) * np.exp(-t * 5.5)

    def dhol_tap() -> np.ndarray:
        t = tt(0.16)
        s = np.sin(2 * np.pi * (145 + 120 * np.exp(-t * 45)) * t) * np.exp(-t * 20)
        hi = bp(RNG.standard_normal(len(t)), 900, 3200) * np.exp(-t * 52)
        return s * 0.75 + hi * 0.45

    def clap() -> np.ndarray:
        t = tt(0.18)
        n = bp(RNG.standard_normal(len(t)), 900, 4800)
        env = np.exp(-t * 26) + 0.45 * np.exp(-((t - 0.015) ** 2) / 0.0002)
        return norm(n * env, 0.85)

    def hat(tight: bool = True) -> np.ndarray:
        t = tt(0.055 if tight else 0.11)
        return hp(RNG.standard_normal(len(t)), 5800) * np.exp(-t * (68 if tight else 28))

    def tumbi(m: int, dur: float = 0.24) -> np.ndarray:
        t = tt(dur)
        f = hz(m)
        s = (np.sin(2 * np.pi * f * t) + 0.65 * np.sin(4 * np.pi * f * t) + 0.38 * np.sin(6 * np.pi * f * t))
        return lp(s * np.exp(-t * 14.0), 4200)

    # Punjabi Bhangra-Trap minor pentatonic tumbi hook (A minor / Phrygian bounce)
    HOOK = [69, None, 72, 74, None, 72, 71, 69, 69, None, 76, 74, 72, None, 71, None]
    ROOTS = [33, 33, 29, 31]

    k = 0
    while k * bar < total_s:
        tb = k * bar
        root = ROOTS[k % 4]
        add(kick808(root, 0.42), tb, 0.62)
        add(kick808(root, 0.32), tb + 1.5 * beat, 0.46)
        add(kick808(root, 0.36), tb + 2.5 * beat, 0.52)
        # dhol bounce
        add(dhol_tap(), tb + 0.75 * beat, 0.28)
        add(dhol_tap(), tb + 2.75 * beat, 0.32)
        add(dhol_tap(), tb + 3.5 * beat, 0.36)
        # crisp claps on 2 & 4
        add(clap(), tb + 1.0 * beat, 0.44)
        add(clap(), tb + 3.0 * beat, 0.46)
        # hi-hats + rolls
        for s in range(8):
            add(hat(s % 2 == 0), tb + s * 0.5 * beat, 0.16 if s % 2 == 0 else 0.10)
        if k % 2 == 1:
            for r in range(3):
                add(hat(True), tb + 3.5 * beat + r * (beat / 6), 0.12)
        # tumbi riff
        for idx, m in enumerate(HOOK):
            if m is not None:
                add(tumbi(m), tb + idx * (beat / 4), 0.22)
        k += 1
    return norm(out, 0.90)


def main() -> int:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = out_dir / '_tmp_vo'
    tmp.mkdir(parents=True, exist_ok=True)
    api_key = os.environ.get('FISH_API_KEY', '').strip() or os.environ.get('FISH_AUDIO_API_KEY', '').strip()
    if not api_key:
        raise RuntimeError('Missing FISH_API_KEY / FISH_AUDIO_API_KEY env var')

    vo_chunks: list[np.ndarray] = [np.zeros(int(0.25 * SR))]
    cursor = 0.25
    scenes: list[dict] = []

    for li, item in enumerate(LINES):
        sid = item['id']
        if item['speaker'] == 'none':
            dur = float(item['dur'])
            vo_chunks.append(np.zeros(int(dur * SR)))
            scenes.append({'id': sid, 'speaker': 'none', 'start': round(cursor, 3), 'speech_end': round(cursor, 3), 'end': round(cursor + dur, 3), 'text': ''})
            cursor += dur
            print(f'  [{li:02d}] {sid:15s} {scenes[-1]["start"]:5.2f}s -> {scenes[-1]["end"]:5.2f}s (card/outro)', flush=True)
            continue

        mp3 = tmp / f'{li:02d}_{sid}.mp3'
        mod = synth_fish(item['text'], item['ref'], mp3, api_key)
        wav = load_48k_mono(mp3)
        dur = len(wav) / SR
        gap = float(item['gap_after'])
        vo_chunks.append(wav)
        vo_chunks.append(np.zeros(int(gap * SR)))
        scenes.append({
            'id': sid,
            'speaker': item['speaker'],
            'model': mod,
            'start': round(cursor, 3),
            'speech_end': round(cursor + dur, 3),
            'end': round(cursor + dur + gap, 3),
            'text': item['text'],
        })
        print(f'  [{li:02d}] {sid:15s} {cursor:5.2f}s -> {cursor+dur:5.2f}s ({mod} / {item["speaker"]})', flush=True)
        cursor += dur + gap

    total_s = cursor
    N = int(total_s * SR)
    vo = np.concatenate(vo_chunks)[:N]
    if len(vo) < N:
        vo = np.pad(vo, (0, N - len(vo)))

    # Build Punjabi-Trap beat and smoothly duck under voiceover (-8 dB)
    beat = build_beat(total_s)
    env_v = np.sqrt(np.maximum(1e-8, lp(vo ** 2, 10.0)))
    duck = 1.0 - 0.58 * np.clip(env_v / 0.12, 0.0, 1.0)
    beat_mixed = beat * duck * 0.44

    # Mute beat cleanly during the SpongeBob cutaway time card for authentic comedy timing!
    by_id = {s['id']: s for s in scenes}
    tc = by_id['time_card']
    beat_mixed[int(tc['start'] * SR) : int(tc['end'] * SR)] *= 0.05

    mix_l = vo * 0.92 + beat_mixed
    mix_r = vo * 0.92 + np.roll(beat_mixed, int(0.009 * SR)) * 0.96

    def place(sfx: np.ndarray, t0: float, vol: float = 0.35, pan: float = 0.0) -> None:
        i = int(t0 * SR)
        if i < 0 or i >= N:
            return
        n = min(len(sfx), N - i)
        gl = vol * np.cos((pan + 1.0) * np.pi / 4.0)
        gr = vol * np.sin((pan + 1.0) * np.pi / 4.0)
        mix_l[i : i + n] += sfx[:n] * gl
        mix_r[i : i + n] += sfx[:n] * gr

    # Action/comedy SFX locked strictly to real scene timings!
    s_in = by_id['intro_lv']['start']
    s_ch = by_id['chhori_react']['start']
    s_an = by_id['ankhi_diler']['start']
    s_tc = by_id['time_card']['start']
    s_ya = by_id['yaari']['start']
    s_kh = by_id['industry_khauf']['start']
    s_mp = by_id['map_flex']['start']
    s_en = by_id['end_card']['start']

    place(sfx_lambo_rev(1.5), 0.05, 0.38, -0.25)
    place(sfx_sparkle(), s_in + 0.9, 0.32, 0.25)
    place(sfx_whoosh(), s_ch - 0.08, 0.34, 0.35)
    place(sfx_pop(620), s_ch + 0.15, 0.24)
    place(sfx_whoosh(), s_an - 0.08, 0.30, -0.3)
    place(sfx_sparkle(), s_an + 0.3, 0.28)
    place(sfx_harp_card(), s_tc + 0.05, 0.42)
    place(sfx_whoosh(), s_ya - 0.06, 0.30)
    place(sfx_boom(), s_ya + 0.15, 0.34)
    place(sfx_record_scratch(), s_kh - 0.05, 0.38)
    place(sfx_boom(), s_kh + 0.32, 0.42)
    place(sfx_alarm(), s_kh + 1.0, 0.24, -0.4)
    place(sfx_alarm(), s_kh + 1.65, 0.24, 0.4)
    place(sfx_whoosh(), s_mp - 0.06, 0.32)
    # 5 rapid beat pops for MAJHA -> MALWA -> DOABA -> DELHI -> HARYANA
    for idx, f in enumerate([520, 580, 640, 720, 820]):
        place(sfx_pop(f), s_mp + 0.25 + idx * 0.55, 0.28)
    place(sfx_cheer(1.8), s_mp + 2.8, 0.26)
    place(sfx_sparkle(), s_en + 0.1, 0.30)
    place(sfx_boom(), s_en + 0.02, 0.34)

    # Fade out cleanly at very end
    fade_n = min(N, int(0.8 * SR))
    fade = np.linspace(1.0, 0.0, fade_n)
    mix_l[-fade_n:] *= fade
    mix_r[-fade_n:] *= fade

    peak = max(1e-6, float(np.abs(mix_l).max()), float(np.abs(mix_r).max()))
    st = np.stack([mix_l / peak * 0.90, mix_r / peak * 0.90], axis=1)
    raw_wav = tmp / 'mix_raw.wav'
    out_wav = out_dir / 'audio_mix.wav'
    wavfile.write(raw_wav, SR, np.clip(st * 32767, -32768, 32767).astype(np.int16))
    subprocess.run([
        'ffmpeg', '-v', 'error', '-y', '-i', str(raw_wav),
        '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9',
        '-ar', str(SR), '-ac', '2', str(out_wav),
    ], check=True)

    timings = {
        'total_s': round(total_s, 3),
        'fps': 30,
        'total_frames': int(round(total_s * 30)),
        'scenes': scenes,
    }
    (out_dir / 'timings.json').write_text(json.dumps(timings, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'AUDIO READY: {out_wav} ({total_s:.2f}s, {timings["total_frames"]} frames)', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
