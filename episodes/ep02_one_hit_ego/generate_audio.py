#!/usr/bin/env python3
"""Generate ExoticMxsic Ep02 original 134 BPM Trap Beat + Multi-Voice Dialogue (STRICT FREE s2.1-pro-free / s3-pro-free / edge-tts)."""
import argparse, json, math, os, re, subprocess, sys, urllib.request, wave
import numpy as np

SR = 48000
FISH_TTS_URL = "https://api.fish.audio/v1/tts"
FREE_MODELS = ("s2.1-pro-free", "s3-pro-free")

def synth_fish(text, out_mp3, api_key, ref_id, edge_voice):
    for m in FREE_MODELS:
        try:
            payload = {"text": text, "reference_id": ref_id, "format": "mp3", "normalize": True}
            req = urllib.request.Request(FISH_TTS_URL, data=json.dumps(payload).encode(), method="POST", headers={
                "Authorization": f"Bearer {api_key}", "Content-Type": "application/json", "model": m, "User-Agent": "exotic-ep02/1.0"
            })
            with urllib.request.urlopen(req, timeout=22) as r:
                d = r.read()
            if len(d) > 1000:
                open(out_mp3, "wb").write(d)
                return f"{m}:{ref_id[:6]}"
        except Exception as e:
            print(f"[TTS WARN] {m}: {e}", flush=True)
    subprocess.check_call([sys.executable, "-m", "edge_tts", "--voice", edge_voice, "--rate=+10%", "--text", text, "--write-media", out_mp3])
    return f"edge:{edge_voice}"

def fdur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", p], text=True).strip())

def synth_trap_beat(total_dur, bpm=134.0):
    n = int(total_dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    beat_sec = 60.0 / bpm
    y = np.zeros(n, dtype=np.float64)
    # Tight 808 sub + crispy hi-hat + dark Punjabi minor synth stab (zero copyright)
    roots = [146.83, 146.83, 174.61, 130.81]  # D3, D3, F3, C3
    step = 0
    ts = 0.0
    while ts < total_dur:
        idx0 = int(ts * SR)
        if step % 2 == 0 and ts < 22.8:
            # 808 kick thump
            kl = min(int(0.28 * SR), n - idx0)
            kt = np.arange(kl) / SR
            f_env = 115.0 * np.exp(-kt * 28.0) + 48.0
            kick = np.sin(2 * np.pi * np.cumsum(f_env) / SR) * np.exp(-kt * 9.0) * 0.65
            y[idx0:idx0+kl] += kick
        # Snappy snare on beats 1, 3
        if step % 4 == 2 and ts < 22.8:
            sl = min(int(0.14 * SR), n - idx0)
            st = np.arange(sl) / SR
            rng = np.random.default_rng(step)
            snare = (rng.normal(0, 0.35, sl) + np.sin(2*np.pi*195*st)*0.3) * np.exp(-st * 22.0)
            y[idx0:idx0+sl] += snare
        # Plucky tumbi/synth hook in VIP beat & intro
        if step % 1 == 0 and ts < 22.8:
            hl = min(int(0.18 * SR), n - idx0)
            ht = np.arange(hl) / SR
            freq = roots[(step // 4) % 4] * (2.0 if (step % 3 == 1) else 1.5)
            pl = (np.sin(2*np.pi*freq*ht) + 0.4*np.sin(4*np.pi*freq*ht)) * np.exp(-ht * 16.0) * 0.22
            y[idx0:idx0+hl] += pl
        step += 1
        ts += beat_sec / 2.0
    # Duck music sharply during error punchline (16.2s -> 17.6s) and soften for endcard
    env = np.where((t > 16.2) & (t < 17.6), 0.12, np.where(t > 22.8, 0.35, 0.45))
    return np.clip(y * env, -0.95, 0.95)

def main():
    os.makedirs("build_audio", exist_ok=True)
    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
    LINES = [
        ("b0", "karan", "7cccb9161ca24b13861f77f038aaa97a", "hi-IN-MadhurNeural", "Bro sunna hai? Aaj maine chaar second ka loop banaya, straight Billboard number one!", "Billboard #1 loop ready hai bro!"),
        ("b1", "arjan", "6366ea69a97d41ada9eb855a64e56fba", "hi-IN-MadhurNeural", "Bas chaar second? Tune kick bhi free sample pack se uthayi hai bhai!", "Arjan: Free sample pack se uthaya na!"),
        ("b2", "karan", "0de8162a9e384545a0106046b57488a7", "hi-IN-MadhurNeural", "Ek beat drop baad!", "One Beat Drop Later..."),
        ("b3", "karan", "7cccb9161ca24b13861f77f038aaa97a", "hi-IN-MadhurNeural", "Ab toh studio mein aane ke liye bhi token lagta hai, VIP only!", "VIP only studio entry now!"),
        ("b4", "arjan", "6366ea69a97d41ada9eb855a64e56fba", "hi-IN-MadhurNeural", "Oye star producer! Tera free trial expire ho gaya, bina save kiye band ho gaya!", "FREE TRIAL EXPIRED! Save hi nahi hua!"),
        ("b5", "ikky", "0de8162a9e384545a0106046b57488a7", "hi-IN-MadhurNeural", "Tag karo apne producer dost ko!", "Follow for more!"),
    ]
    t_cur = 0.25
    meta_lines = []
    inputs, parts, labels = [], [], []
    for i, (bid, spk, vid, ev, txt, cap) in enumerate(LINES):
        mp3 = f"build_audio/{bid}.mp3"
        wav = f"build_audio/{bid}.wav"
        used = synth_fish(txt, mp3, api_key, vid, ev)
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-i", mp3,
            "-af", "silenceremove=start_periods=1:start_threshold=-44dB:start_silence=0.04,areverse,silenceremove=start_periods=1:start_threshold=-44dB:start_silence=0.06,areverse",
            "-ar", str(SR), "-ac", "1", wav
        ])
        d = fdur(wav)
        if d < 0.7:
            subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-ar", str(SR), "-ac", "1", wav])
            d = fdur(wav)
        st = round(t_cur, 3)
        pad = 0.55 if bid == "b2" else (1.3 if bid == "b3" else 0.35)
        en = round(t_cur + d + pad, 3)
        meta_lines.append({"id": bid, "speaker": spk, "start": st, "end": en, "vo_end": round(st+d, 3), "caption": cap, "via": used})
        idx = len(inputs)//2
        inputs.extend(["-i", wav])
        parts.append(f"[{idx}:a]adelay={int(st*1000)}|{int(st*1000)},volume=1.15[v{idx}]")
        labels.append(f"[v{idx}]")
        t_cur = en
        print(f"  {bid} ({spk}) {st}s->{en}s via {used}", flush=True)

    total_dur = round(max(t_cur + 1.8, 25.5), 3)
    bed = synth_trap_beat(total_dur, 134.0)
    bed_wav = "build_audio/bed.wav"
    with wave.open(bed_wav, "w") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        st_arr = np.column_stack([bed, bed])
        w.writeframes((st_arr * 32767).astype(np.int16).tobytes())

    b_idx = len(inputs)//2
    inputs.extend(["-i", bed_wav])
    parts.append(f"[{b_idx}:a]volume=0.85[bed]")
    labels.append("[bed]")
    fc = ";".join(parts) + f";{''.join(labels)}amix=inputs={len(labels)}:normalize=0,apad=whole_dur={total_dur},loudnorm=I=-14:TP=-1.5:LRA=11[out]"
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", fc, "-map", "[out]", "-t", str(total_dur), "-ar", str(SR), "-ac", "2", "build_audio/master_audio.wav"])
    meta = {"duration": total_dur, "lines": meta_lines}
    open("build_audio/audio_meta.json", "w").write(json.dumps(meta, indent=2))
    print(f"AUDIO READY: {total_dur}s -> build_audio/master_audio.wav", flush=True)

if __name__ == "__main__":
    main()
