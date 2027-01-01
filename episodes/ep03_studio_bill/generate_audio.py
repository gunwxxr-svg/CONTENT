#!/usr/bin/env python3
"""ExoticMxsic Ep03: Studio Mein Bijli Gul! Fresh 140 BPM Bhangra-Synth + Pure Devanagari Joshili Voices."""
import json, math, os, subprocess, sys, urllib.request, wave
import numpy as np

SR = 48000
FISH_TTS_URL = "https://api.fish.audio/v1/tts"
FREE_MODELS = ("s3-pro-free", "s2.1-pro-free")

def synth_fish(text, out_mp3, api_key, ref_id, edge_voice):
    for m in FREE_MODELS:
        try:
            payload = {"text": text, "reference_id": ref_id, "format": "mp3", "normalize": True}
            req = urllib.request.Request(FISH_TTS_URL, data=json.dumps(payload).encode(), method="POST", headers={
                "Authorization": f"Bearer {api_key}", "Content-Type": "application/json", "model": m, "User-Agent": "exotic-ep03/1.0"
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

def synth_beat(total_dur, bpm=140.0):
    n = int(total_dur * SR)
    y = np.zeros(n, dtype=np.float64)
    beat_sec = 60.0 / bpm
    notes = [164.81, 196.00, 220.00, 246.94]
    step, ts = 0, 0.0
    while ts < total_dur:
        idx0 = int(ts * SR)
        in_cut = (ts > 11.2 and ts < 16.5)
        if not in_cut and ts < total_dur - 2.2:
            if step % 2 == 0:
                kl = min(int(0.24 * SR), n - idx0)
                kt = np.arange(kl) / SR
                f_env = 128.0 * np.exp(-kt * 32.0) + 52.0
                y[idx0:idx0+kl] += np.sin(2 * np.pi * np.cumsum(f_env) / SR) * np.exp(-kt * 10.0) * 0.65
            if step % 4 == 2:
                sl = min(int(0.12 * SR), n - idx0)
                st = np.arange(sl) / SR
                rng = np.random.default_rng(step + 99)
                y[idx0:idx0+sl] += (rng.normal(0, 0.30, sl) + np.sin(2*np.pi*220*st)*0.28) * np.exp(-st * 24.0)
            hl = min(int(0.16 * SR), n - idx0)
            ht = np.arange(hl) / SR
            fr = notes[(step // 4) % 4] * (2.0 if step % 2 == 0 else 1.0)
            y[idx0:idx0+hl] += (np.sin(2*np.pi*fr*ht) + 0.35*np.sin(3*np.pi*fr*ht)) * np.exp(-ht * 15.0) * 0.22
        step += 1
        ts += beat_sec / 2.0
    return np.clip(y * 0.42, -0.95, 0.95)

def main():
    os.makedirs("build_audio", exist_ok=True)
    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
    LINES = [
        ("b0", "karan", "57d3b77e5746448db5ef44e0b3dc22df", "hi-IN-MadhurNeural",
         "भाई आज बिना ऑटो-ट्यून, वन-टेक गाना रिकॉर्ड कर रहा हूँ — सीधा चार्टबस्टर फायर निकलेगा!",
         "Aaj bina auto-tune one-take FIRE track banega!"),
        ("b1", "gurinder", "6366ea69a97d41ada9eb855a64e56fba", "hi-IN-MadhurNeural",
         "अरे चार मिनट से माइक पे फूँक मार रहा है, एक लाइन तो गा ले मेरे भाई!",
         "Gurinder: 4 minute se mic check hi chal raha hai!"),
        ("b2", "karan", "528f686ef2154885b368dd4b93fb8728", "hi-IN-MadhurNeural",
         "ले सुन! एक, दो, तीन — ड्रॉप मार!",
         "3... 2... 1... DROP THE BEAT!"),
        ("b3", "karan", "57d3b77e5746448db5ef44e0b3dc22df", "hi-IN-MadhurNeural",
         "अरे बिजली कैसे चली गई?! क्या मेरा बेस सुन के मीटर ही उड़ गया?!",
         "BIJLI GUL?! Base se meter bhi udd gaya kya?!"),
        ("b4", "ikky", "6366ea69a97d41ada9eb855a64e56fba", "hi-IN-MadhurNeural",
         "ओए स्टार सिंगर! बिजली तो बिल न भरने से कटी है — पहले मीटर रिचार्ज कर!",
         "Ikky: Bijli ka bill na bharne se line kati hai bhai!"),
        ("b5", "ikky", "57d3b77e5746448db5ef44e0b3dc22df", "hi-IN-MadhurNeural",
         "एक्सोटिक म्यूज़िक को फॉलो करो और अपने बेसुरा दोस्त को टैग करो!",
         "EXOTIC MXSIC! Tag your broke singer friend!"),
    ]
    t_cur = 0.25
    meta_lines, inputs, parts, labels = [], [], [], []
    for i, (bid, spk, vid, ev, txt, cap) in enumerate(LINES):
        mp3, wav = f"build_audio/{bid}.mp3", f"build_audio/{bid}.wav"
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
        pad = 0.50 if bid in ("b2", "b3") else 0.32
        en = round(t_cur + d + pad, 3)
        meta_lines.append({"id": bid, "speaker": spk, "start": st, "end": en, "vo_end": round(st + d, 3), "caption": cap, "via": used})
        idx = len(inputs) // 2
        inputs.extend(["-i", wav])
        parts.append(f"[{idx}:a]adelay={int(st*1000)}|{int(st*1000)},volume=1.18[v{idx}]")
        labels.append(f"[v{idx}]")
        t_cur = en
        print(f"  {bid} ({spk}) {st}s->{en}s via {used}", flush=True)

    total_dur = round(max(t_cur + 1.5, 24.0), 3)
    bed = synth_beat(total_dur, 140.0)
    bed_wav = "build_audio/bed.wav"
    with wave.open(bed_wav, "w") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.column_stack([bed, bed]) * 32767).astype(np.int16).tobytes())
    b_idx = len(inputs) // 2
    inputs.extend(["-i", bed_wav])
    parts.append(f"[{b_idx}:a]volume=0.80[bed]")
    labels.append("[bed]")
    fc = ";".join(parts) + f";{''.join(labels)}amix=inputs={len(labels)}:normalize=0,apad=whole_dur={total_dur},loudnorm=I=-14:TP=-1.5:LRA=11[out]"
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", fc, "-map", "[out]", "-t", str(total_dur), "-ar", str(SR), "-ac", "2", "build_audio/master_audio.wav"])
    open("build_audio/audio_meta.json", "w").write(json.dumps({"duration": total_dur, "lines": meta_lines}, indent=2))
    print(f"EXOTIC EP03 AUDIO READY: {total_dur}s")

if __name__ == "__main__":
    main()
