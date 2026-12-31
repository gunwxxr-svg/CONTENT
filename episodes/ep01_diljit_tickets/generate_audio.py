#!/usr/bin/env python3
"""Generate ExoticMxsic Ep01 audio master:
- Fixed FREE Fish Audio TTS voices (s3-pro-free primary, s2.1-pro-free backup; NEVER paid!)
- Original 130 BPM Punjabi Dhol + Tumbi Trap Beat Drop (pure bass sync, copyright-free)
- Synced Foley SFX: heartbeat, rapid keyboard taps, 5x Windows error blasts, chaos riser,
  turntable record scratch, stadium crowd wash, server smoke hiss, seamless loop whoosh.
- Mastered to exact 32.00s, 48kHz stereo, -14 LUFS.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
import numpy as np
from scipy import signal

SR = 48000
FISH_TTS_URL = "https://api.fish.audio/v1/tts"
ALLOWED_FREE_MODELS = ("s3-pro-free", "s2.1-pro-free")


def fish_tts(text: str, out_mp3: str, api_key: str, ref_id: str, backup_ref_id: str) -> str:
    """Strictly FREE Fish Audio models only: s3-pro-free -> s2.1-pro-free."""
    refs = [ref_id] + ([backup_ref_id] if backup_ref_id and backup_ref_id != ref_id else [])
    last_err = None
    for model in ALLOWED_FREE_MODELS:
        for rid in refs:
            for attempt in range(2):
                payload = {
                    "text": text,
                    "reference_id": rid,
                    "format": "mp3",
                    "mp3_bitrate": 128,
                    "normalize": True,
                    "latency": "normal",
                }
                req = urllib.request.Request(
                    FISH_TTS_URL,
                    data=json.dumps(payload).encode("utf-8"),
                    method="POST",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                        "model": model,
                        "User-Agent": "exoticmxsic-pipeline/1.0",
                    },
                )
                try:
                    with urllib.request.urlopen(req, timeout=90) as resp:
                        data = resp.read()
                    if len(data) < 500:
                        raise RuntimeError(f"Short response: {len(data)} bytes")
                    with open(out_mp3, "wb") as f:
                        f.write(data)
                    print(f"[TTS OK] model={model} ref={rid[:8]} bytes={len(data)}", flush=True)
                    return f"{model}:{rid[:8]}"
                except urllib.error.HTTPError as e:
                    msg = e.read().decode("utf-8", errors="ignore")[:200]
                    last_err = f"{model}/{rid[:8]} HTTP {e.code}: {msg}"
                    print(f"[TTS WARN] {last_err}", flush=True)
                    if e.code in (400, 404):
                        break  # try next ref
                    time.sleep(2.0 * (attempt + 1))
                except Exception as e:
                    last_err = f"{model}/{rid[:8]} ERR: {e}"
                    print(f"[TTS WARN] {last_err}", flush=True)
                    time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"All free Fish Audio attempts failed: {last_err}")


def edge_tts_fallback(text: str, out_mp3: str, voice: str) -> str:
    print(f"[TTS FALLBACK] edge-tts voice={voice}", flush=True)
    subprocess.check_call([
        sys.executable, "-m", "edge_tts",
        "--voice", voice,
        "--rate=+12%",
        "--text", text,
        "--write-media", out_mp3,
    ])
    return f"edge:{voice}"


def decode_to_mono_f32(path: str, max_dur: float | None = None) -> np.ndarray:
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", path,
        "-ac", "1", "-ar", str(SR),
        "-af", "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.04,"
               "areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.05,areverse",
        "-f", "f32le", "pipe:1",
    ])
    arr = np.frombuffer(raw, dtype=np.float32).copy()
    # Gentle fit if slightly longer than slot (time-stretch <= 1.28x cleanly via atempo)
    if max_dur and len(arr) > int(max_dur * SR):
        cur_dur = len(arr) / SR
        tempo = min(1.38, cur_dur / max_dur)
        print(f"  [FIT] {os.path.basename(path)} {cur_dur:.2f}s -> {cur_dur/tempo:.2f}s (tempo={tempo:.2f}x)", flush=True)
        raw2 = subprocess.check_output([
            "ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0",
            "-af", f"atempo={tempo:.4f}",
            "-f", "f32le", "pipe:1",
        ], input=arr.tobytes())
        arr = np.frombuffer(raw2, dtype=np.float32).copy()
    # Peak normalize clip cleanly
    pk = float(np.max(np.abs(arr))) if len(arr) else 0.0
    if pk > 1e-4:
        arr = arr * (0.92 / pk)
    return arr


def add_stereo(mix: np.ndarray, sig: np.ndarray, t_start: float, gain: float = 1.0, pan: float = 0.0):
    i0 = int(round(t_start * SR))
    if i0 >= mix.shape[0] or len(sig) == 0:
        return
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    n = min(len(sig), mix.shape[0] - i0)
    if n <= 0:
        return
    l_g = gain * math.cos((pan + 1.0) * math.pi * 0.25)
    r_g = gain * math.sin((pan + 1.0) * math.pi * 0.25)
    if sig.ndim == 1:
        mix[i0:i0 + n, 0] += sig[:n] * l_g
        mix[i0:i0 + n, 1] += sig[:n] * r_g
    else:
        mix[i0:i0 + n, 0] += sig[:n, 0] * gain
        mix[i0:i0 + n, 1] += sig[:n, 1] * gain


def make_heartbeat(dur=0.45):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    def thump(t0, f0, f1, d, amp):
        m = (t >= t0) & (t < t0 + d)
        tt = t[m] - t0
        freq = f0 * (f1 / f0) ** (tt / d)
        ph = 2 * np.pi * np.cumsum(freq) / SR
        env = np.exp(-tt * 22.0) * (1.0 - np.exp(-tt * 220.0))
        out = np.zeros_like(t)
        out[m] = amp * np.sin(ph) * env
        return out
    y = thump(0.0, 95, 38, 0.22, 1.0) + thump(0.16, 78, 34, 0.20, 0.65)
    return np.tanh(y * 1.4).astype(np.float32)


def make_keyclick(rng):
    d = 0.032
    t = np.linspace(0, d, int(SR * d), endpoint=False)
    noise = rng.normal(0, 1, len(t))
    b, a = signal.butter(3, [1400 / (SR / 2), 6200 / (SR / 2)], btype="band")
    tick = signal.lfilter(b, a, noise) * np.exp(-t * 170)
    body = np.sin(2 * np.pi * rng.uniform(260, 420) * t) * np.exp(-t * 210) * 0.45
    return (tick * 0.9 + body).astype(np.float32)


def make_windows_error(pitch_shift=1.0):
    """Iconic punchy dual-tone retro OS error chord blast."""
    d = 0.34
    t = np.linspace(0, d, int(SR * d), endpoint=False)
    # Crunchy descending dissonant interval
    f1, f2 = 440.0 * pitch_shift, 311.1 * pitch_shift
    env = np.exp(-t * 10.5) * (1 - np.exp(-t * 400))
    tone = 0.55 * signal.square(2 * np.pi * f1 * t, duty=0.45) + 0.45 * signal.sawtooth(2 * np.pi * f2 * t)
    b, a = signal.butter(3, 2100 / (SR / 2), btype="low")
    tone = signal.lfilter(b, a, tone) * env
    # Quick lower crunch hit at 55ms
    m = t > 0.055
    tt = t[m] - 0.055
    tone[m] += 0.35 * np.sin(2 * np.pi * 195 * pitch_shift * tt) * np.exp(-tt * 16)
    return np.tanh(tone * 1.2).astype(np.float32)


def make_riser(dur=5.6, rng=None):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    u = t / dur
    freq = 120.0 * (18.0 ** (u ** 1.35))
    ph = 2 * np.pi * np.cumsum(freq) / SR
    saw = signal.sawtooth(ph) * (0.25 + 0.75 * u ** 2.0)
    noise = rng.normal(0, 1, len(t))
    # Sweeping bandpass white noise
    chunks = 24
    out_n = np.zeros_like(t)
    csz = len(t) // chunks
    for i in range(chunks):
        s0, s1 = i * csz, (i + 1) * csz if i < chunks - 1 else len(t)
        fc = 400 * (14 ** (i / chunks))
        fc = min(fc, 9500)
        b, a = signal.butter(2, [max(100, fc * 0.65) / (SR / 2), min(SR * 0.48, fc * 1.45) / (SR / 2)], btype="band")
        out_n[s0:s1] = signal.lfilter(b, a, noise[s0:s1])
    env = (u ** 1.6) * np.where(t > dur - 0.08, (dur - t) / 0.08, 1.0)
    return (0.42 * saw + 0.38 * out_n) * env


def make_record_scratch(dur=0.68, rng=None):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    u = t / dur
    # Back-and-forth pitch wobble vinyl rip
    rate = 2.6 * np.sin(2 * np.pi * 5.2 * u) * np.exp(-u * 1.5) - 1.1
    f_base = 240.0 + 620.0 * np.abs(rate)
    ph = 2 * np.pi * np.cumsum(f_base) / SR
    sig = 0.6 * signal.sawtooth(ph) + 0.4 * np.sin(ph * 2.01)
    # Vinyl friction grit
    grit = rng.normal(0, 1, len(t)) * (0.25 + 0.55 * np.abs(rate) / 2.6)
    b, a = signal.butter(2, [900 / (SR / 2), 4800 / (SR / 2)], btype="band")
    sig = signal.lfilter(b, a, sig + 0.35 * grit)
    env = np.sin(np.pi * np.clip(u, 0, 1)) ** 0.55
    return (sig * env * 1.2).astype(np.float32)


def make_dhol_hit(pitch=1.0, slap=False):
    """Punchy Punjabi dhol bass (dagga) or high treble slap (tilli)."""
    d = 0.24 if not slap else 0.14
    t = np.linspace(0, d, int(SR * d), endpoint=False)
    if not slap:
        f = 155.0 * pitch * np.exp(-t * 14.0) + 58.0 * pitch
        ph = 2 * np.pi * np.cumsum(f) / SR
        body = np.sin(ph) * np.exp(-t * 11.5)
        snap = np.sin(2 * np.pi * 320 * t) * np.exp(-t * 85) * 0.4
        return np.tanh((body + snap) * 1.5).astype(np.float32)
    else:
        f = 420.0 * pitch * np.exp(-t * 22.0) + 190.0 * pitch
        ph = 2 * np.pi * np.cumsum(f) / SR
        body = np.sin(ph) * np.exp(-t * 24.0)
        rng = np.random.default_rng(7)
        noise = rng.normal(0, 1, len(t))
        b, a = signal.butter(2, [1500 / (SR / 2), 7000 / (SR / 2)], btype="band")
        crack = signal.lfilter(b, a, noise) * np.exp(-t * 65.0) * 0.55
        return np.tanh((body + crack) * 1.3).astype(np.float32)


def make_808_kick(freq_hz=55.0, dur=0.44):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 175.0 * np.exp(-t * 36.0) + freq_hz
    ph = 2 * np.pi * np.cumsum(f) / SR
    sub = np.sin(ph) * np.exp(-t * 5.2) * (1 - np.exp(-t * 450))
    click = np.sin(2 * np.pi * 1200 * t) * np.exp(-t * 240) * 0.25
    return np.tanh((sub * 1.55 + click)).astype(np.float32)


def make_tumbi_pluck(freq_hz, dur=0.28):
    """Metallic twangy Punjabi tumbi / Algoze-flavored synth pluck."""
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    # Bright harmonic cluster with fast metallic decay
    y = (
        0.55 * np.sin(2 * np.pi * freq_hz * t)
        + 0.36 * np.sin(2 * np.pi * freq_hz * 2.003 * t) * np.exp(-t * 7.5)
        + 0.28 * np.sin(2 * np.pi * freq_hz * 3.008 * t) * np.exp(-t * 14.0)
        + 0.16 * np.sin(2 * np.pi * freq_hz * 4.015 * t) * np.exp(-t * 22.0)
    )
    # Pitch bend twang on attack
    twang = np.sin(2 * np.pi * (freq_hz * (1.0 + 0.035 * np.exp(-t * 45))) * t)
    y = (0.65 * y + 0.35 * twang) * np.exp(-t * 8.2) * (1 - np.exp(-t * 520))
    return np.tanh(y * 1.35).astype(np.float32)


def make_clap(rng):
    d = 0.19
    t = np.linspace(0, d, int(SR * d), endpoint=False)
    n = rng.normal(0, 1, len(t))
    b, a = signal.butter(2, [950 / (SR / 2), 5200 / (SR / 2)], btype="band")
    n = signal.lfilter(b, a, n)
    env = (
        np.exp(-t * 24)
        + 0.65 * np.where(t > 0.012, np.exp(-(t - 0.012) * 38), 0)
        + 0.45 * np.where(t > 0.025, np.exp(-(t - 0.025) * 46), 0)
    )
    return (n * env * 0.65).astype(np.float32)


def make_hat(rng, open_hat=False):
    d = 0.18 if open_hat else 0.052
    t = np.linspace(0, d, int(SR * d), endpoint=False)
    n = rng.normal(0, 1, len(t))
    b, a = signal.butter(3, 6200 / (SR / 2), btype="high")
    n = signal.lfilter(b, a, n)
    return (n * np.exp(-t * (16 if open_hat else 72)) * 0.42).astype(np.float32)


def make_crowd_wash(dur, rng):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    noise = rng.normal(0, 1, len(t))
    b, a = signal.butter(2, [350 / (SR / 2), 2600 / (SR / 2)], btype="band")
    crowd = signal.lfilter(b, a, noise)
    swell = 0.55 + 0.45 * np.sin(2 * np.pi * 0.35 * t)
    env = np.minimum(1.0, t / 0.35) * np.minimum(1.0, (dur - t) / 1.4)
    return (crowd * swell * env * 0.22).astype(np.float32)


def make_smoke_whoosh(dur, rng):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    n = rng.normal(0, 1, len(t))
    b, a = signal.butter(2, [280 / (SR / 2), 3400 / (SR / 2)], btype="band")
    s = signal.lfilter(b, a, n)
    env = np.sin(np.pi * t / dur) ** 0.85
    return (s * env * 0.36).astype(np.float32)


def make_punjabi_drop(mix: np.ndarray, t0: float, t1: float, bpm: float, rng):
    """High-energy 130 BPM Punjabi Dhol + Tumbi Trap Beat Drop!"""
    beat = 60.0 / bpm  # 0.461538s
    bar = beat * 4.0
    beats_list = []

    # Stadium sub impact BOOM right at t0
    boom_t = np.linspace(0, 1.1, int(SR * 1.1), endpoint=False)
    boom_f = 130 * np.exp(-boom_t * 9) + 38
    boom = np.sin(2 * np.pi * np.cumsum(boom_f) / SR) * np.exp(-boom_t * 3.0)
    add_stereo(mix, np.tanh(boom * 1.6), t0, gain=0.82)

    # Crowd cheer stadium bed underneath
    crowd_l = make_crowd_wash(t1 - t0, rng)
    crowd_r = make_crowd_wash(t1 - t0, np.random.default_rng(rng.integers(1, 99999)))
    add_stereo(mix, np.stack([crowd_l, crowd_r], axis=1), t0, gain=0.45)

    # D minor Punjabi riff frequencies (D5=587.33, F5=698.46, G5=783.99, A5=880.0, C5=523.25, Bb4=466.16)
    D3, C3, Bb2, A2 = 73.42, 65.41, 58.27, 55.00
    bass_cycle = [D3, D3, Bb2, A2]

    # Classic catchy 16-step tumbi hook (8th-note steps per bar)
    riff_a = [
        (0.0, 587.33), (0.5, 587.33), (1.0, 698.46), (1.5, 783.99),
        (2.0, 698.46), (2.5, 587.33), (3.0, 523.25), (3.5, 587.33),
    ]
    riff_b = [
        (0.0, 783.99), (0.5, 880.00), (1.0, 783.99), (1.5, 698.46),
        (2.0, 587.33), (2.5, 698.46), (3.0, 587.33), (3.5, 466.16),
    ]
    # Iconic 8-step Punjabi dhol groove inside 4-beat bar (in beats)
    dhol_dagga = [0.0, 0.75, 1.5, 2.0, 2.75, 3.5]
    dhol_tilli = [0.5, 1.0, 1.75, 2.5, 3.0, 3.75]

    num_bars = int(math.ceil((t1 - t0) / bar))
    for b_idx in range(num_bars):
        bt = t0 + b_idx * bar
        if bt >= t1:
            break
        bf = bass_cycle[b_idx % len(bass_cycle)]
        # Record beats for sync metadata
        for q in range(4):
            tq = bt + q * beat
            if tq < t1:
                beats_list.append(round(tq, 4))

        # 808 Kicks (trap bounce + dhol sync!)
        for k_pos, vel in [(0.0, 1.0), (1.5, 0.85), (2.0, 0.95), (3.25, 0.78)]:
            tk = bt + k_pos * beat
            if tk < t1 - 0.05:
                fade = min(1.0, (t1 - tk) / 0.8)
                add_stereo(mix, make_808_kick(bf, 0.42), tk, gain=0.68 * vel * fade)

        # Claps on 2 & 4
        for c_pos in (1.0, 3.0):
            tc = bt + c_pos * beat
            if tc < t1 - 0.05:
                add_stereo(mix, make_clap(rng), tc, gain=0.46, pan=0.05)

        # Punjabi Dhol hits!
        for d_pos in dhol_dagga:
            td = bt + d_pos * beat
            if td < t1 - 0.05:
                fade = min(1.0, (t1 - td) / 0.9)
                add_stereo(mix, make_dhol_hit(pitch=1.0, slap=False), td, gain=0.42 * fade, pan=-0.18)
        for d_pos in dhol_tilli:
            td = bt + d_pos * beat
            if td < t1 - 0.05:
                fade = min(1.0, (t1 - td) / 0.9)
                add_stereo(mix, make_dhol_hit(pitch=1.06 if d_pos in (1.0, 3.0) else 0.96, slap=True), td, gain=0.28 * fade, pan=0.24)

        # Crisp Trap Hi-Hats + fast rolls on bar end
        for h in range(8):
            th = bt + h * (beat * 0.5)
            if th < t1 - 0.05:
                add_stereo(mix, make_hat(rng, open_hat=(h == 6)), th, gain=0.22, pan=0.25 if h % 2 else -0.25)
        if b_idx % 2 == 1:
            for r in range(6):
                tr = bt + 3.0 * beat + r * (beat / 6.0)
                if tr < t1 - 0.05:
                    add_stereo(mix, make_hat(rng), tr, gain=0.16, pan=rng.uniform(-0.35, 0.35))

        # Catchy Tumbi Hook Riff (alternating A & B!)
        riff = riff_a if (b_idx % 2 == 0) else riff_b
        for r_pos, rf in riff:
            tr = bt + r_pos * beat
            if tr < t1 - 0.08:
                fade = min(1.0, (t1 - tr) / 1.0)
                pluck = make_tumbi_pluck(rf, 0.30)
                add_stereo(mix, pluck, tr, gain=0.34 * fade, pan=0.12 if int(r_pos * 2) % 2 else -0.12)
                # Subtle octave doubling for hype festival feel
                add_stereo(mix, make_tumbi_pluck(rf * 0.5, 0.28), tr, gain=0.18 * fade, pan=-0.10)

    # Extra steam-hiss + metallic clatter during server room section (23.6 - 28.0)
    steam = make_smoke_whoosh(4.6, rng)
    add_stereo(mix, steam, 23.6, gain=0.32, pan=-0.15)
    for ts in [24.2, 25.1, 26.0, 26.9]:
        add_stereo(mix, make_windows_error(0.75 + 0.05 * (ts - 24)), ts, gain=0.18, pan=0.2)

    return beats_list


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--skip-tts", action="store_true")
    args = ap.parse_args()

    cfg = json.load(open(args.config, "r", encoding="utf-8"))
    os.makedirs(args.outdir, exist_ok=True)
    dur = float(cfg["duration"])
    mix = np.zeros((int(round(dur * SR)), 2), dtype=np.float32)
    rng = np.random.default_rng(20261231)

    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
    voices = cfg["tts"]["fixed_voices"]
    backup_ref = cfg["tts"].get("backup_reference_id", "")

    line_meta = []
    # 1. Generate & place VO / Dialogue clips
    for line in cfg["lines"]:
        lid = line["id"]
        spk = line["speaker"]
        mp3_path = os.path.join(args.outdir, f"{lid}.mp3")
        provider_used = "skip"
        if not args.skip_tts:
            vinfo = voices[spk]
            if api_key:
                try:
                    provider_used = fish_tts(line["text"], mp3_path, api_key, vinfo["reference_id"], backup_ref)
                except Exception as e:
                    print(f"[TTS ERR] Fish free failed for {lid}: {e}", flush=True)
                    provider_used = edge_tts_fallback(line["text"], mp3_path, vinfo["fallback_edge"])
            else:
                provider_used = edge_tts_fallback(line["text"], mp3_path, vinfo["fallback_edge"])

        if os.path.exists(mp3_path):
            wav_arr = decode_to_mono_f32(mp3_path, max_dur=line["max_duration"])
            t0 = float(line["target_start"])
            clip_dur = len(wav_arr) / SR
            pan = -0.18 if spk == "dost1" else (0.18 if spk == "dost2" else 0.0)
            # Keep VO punchy & crystal clear over SFX
            add_stereo(mix, wav_arr, t0, gain=1.08, pan=pan)
            # Envelope for lip-sync (30fps)
            hop = SR // 30
            env = []
            for i in range(0, len(wav_arr), hop):
                chunk = wav_arr[i:i + hop]
                env.append(round(float(np.sqrt(np.mean(chunk * chunk))) if len(chunk) else 0.0, 3))
            line_meta.append({
                "id": lid,
                "speaker": spk,
                "start": round(t0, 3),
                "end": round(t0 + clip_dur, 3),
                "duration": round(clip_dur, 3),
                "caption": line["caption"],
                "provider": provider_used,
                "rms_30fps": env,
            })

    # 2. HOOK SFX [0:00 - 0:03]: Tense heartbeat + rapid mechanical keyboard taps
    hb = make_heartbeat(0.45)
    for th in [0.02, 0.72, 1.42, 2.08, 2.66]:
        add_stereo(mix, hb, th, gain=0.62)
    # Rapid keyboard clacks
    tk = 0.08
    while tk < 2.95:
        add_stereo(mix, make_keyclick(rng), tk, gain=0.22, pan=rng.uniform(-0.4, 0.4))
        tk += float(rng.uniform(0.065, 0.14))

    # Sub tick countdown snap at 3.00s
    snap_t = np.linspace(0, 0.25, int(SR * 0.25), endpoint=False)
    add_stereo(mix, np.sin(2 * np.pi * 1050 * snap_t) * np.exp(-snap_t * 28), 2.98, gain=0.40)

    # 3. THE CHAOS SFX [0:03 - 0:11]: Chair crash + 5x Windows Error sounds + chaos riser
    # Chair crash / thud at 3.35s
    thud_t = np.linspace(0, 0.35, int(SR * 0.35), endpoint=False)
    thud = np.sin(2 * np.pi * (120 * np.exp(-thud_t * 15) + 45) * thud_t) * np.exp(-thud_t * 12)
    add_stereo(mix, np.tanh(thud * 1.5), 3.35, gain=0.58)
    for i, te in enumerate(cfg["error_times"]):
        pitch = 0.92 + 0.08 * i
        pan = (-0.38, 0.35, -0.25, 0.42, 0.0)[i % 5]
        add_stereo(mix, make_windows_error(pitch), te, gain=0.48, pan=pan)
    # Building tension riser from 5.2s to 10.95s
    add_stereo(mix, make_riser(5.75, rng), 5.2, gain=0.34)

    # 4. TIME-CARD GAG [0:11 - 0:14]: Record scratch + quirky retro ukulele-ish ding
    add_stereo(mix, make_record_scratch(0.68, rng), 11.0, gain=0.68)
    # Light retro "2 minutes later" chord stab (warm vintage bell triad)
    for idx, freq in enumerate([523.25, 659.25, 783.99]):
        tt = np.linspace(0, 1.4, int(SR * 1.4), endpoint=False)
        bell = np.sin(2 * np.pi * freq * tt) * np.exp(-tt * 3.2)
        add_stereo(mix, bell, 11.55 + idx * 0.06, gain=0.14, pan=-0.2 + 0.2 * idx)
    # Pre-drop reverse suck into 14.0s
    suck_t = np.linspace(0, 0.75, int(SR * 0.75), endpoint=False)
    suck = rng.normal(0, 1, len(suck_t)) * ((suck_t / 0.75) ** 2.6)
    b, a = signal.butter(2, [500 / (SR / 2), 6800 / (SR / 2)], btype="band")
    add_stereo(mix, signal.lfilter(b, a, suck), 13.25, gain=0.34)

    # 5. THE DROP [0:14 - 0:28]: Massive 130 BPM Punjabi Trap/Dhol Beat Drop!
    beats = make_punjabi_drop(mix, 14.0, 28.0, float(cfg["bpm"]), rng)

    # 6. SEAMLESS LOOP EXIT [0:28 - 0:32]: Smoke whoosh + soft heartbeat pickup matching 0:00!
    add_stereo(mix, make_smoke_whoosh(1.9, rng), 27.85, gain=0.38)
    # Soft looping heartbeat pickup at 30.8s & 31.45s so loop into 0:00 feels effortless
    add_stereo(mix, hb, 30.78, gain=0.35)
    add_stereo(mix, hb, 31.42, gain=0.48)

    # Soft limiter pre-master
    mix = np.tanh(mix * 1.05) * 0.94

    raw_wav = os.path.join(args.outdir, "raw_master.wav")
    master_wav = os.path.join(args.outdir, "master_audio.wav")
    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    # Broadcast loudness normalize to -14 LUFS & trim exact 32.00s
    subprocess.check_call([
        "ffmpeg", "-v", "error", "-y", "-i", raw_wav,
        "-af", f"loudnorm=I=-14:TP=-1.2:LRA=9,apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
        master_wav,
    ])
    os.remove(raw_wav)

    meta = {
        "duration": dur,
        "bpm": cfg["bpm"],
        "beats": beats,
        "error_times": cfg["error_times"],
        "lines": line_meta,
    }
    meta_path = os.path.join(args.outdir, "audio_meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print(f"[DONE] Master audio written: {master_wav} ({dur:.2f}s, {len(beats)} drop beats, {len(line_meta)} voice clips)", flush=True)


if __name__ == "__main__":
    main()
