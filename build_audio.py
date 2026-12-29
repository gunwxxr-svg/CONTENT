"""TRUE Spatial Stereo Bazaar Audio Builder (water lap, warm murmur, bansuri-like drone, pigeon flutter, ox bell, dog yip, camel bells, fire crackle, temple gong + single-take FREE fish:s3-pro-free Hindi VO -> -14 LUFS)."""
import json
import math
import os
import random
import struct
import subprocess
import urllib.request
import wave

FISH_TTS_URL = "https://api.fish.audio/v1/tts"
ALLOWED_FREE_MODELS = ("s3-pro-free", "s2.1-pro-free")


def synth_fish(text: str, out_mp3: str, api_key: str, model: str) -> None:
    if model not in ALLOWED_FREE_MODELS:
        raise ValueError(f"Refusing non-free model: {model}")
    body = json.dumps({"text": text, "format": "mp3"}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        FISH_TTS_URL, data=body, method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "model": model,
            "User-Agent": "bazaar-ultra/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=150) as r:
        data = r.read()
    if len(data) < 4096:
        raise RuntimeError(f"Tiny audio: {len(data)}B")
    with open(out_mp3, "wb") as f:
        f.write(data)
    print(f"[VO OK] fish:{model} ({len(data):,} bytes)", flush=True)


def synth_vo(text: str, out_mp3: str) -> str:
    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
    if api_key:
        for model in ALLOWED_FREE_MODELS:
            try:
                synth_fish(text, out_mp3, api_key, model)
                return f"fish:{model}"
            except Exception as e:
                print(f"[VO WARN] fish:{model} failed: {e}", flush=True)
    subprocess.check_call([
        "edge-tts", "--voice", "hi-IN-MadhurNeural", "--rate=-4%",
        "--text", text, "--write-media", out_mp3,
    ])
    print("[VO OK] edge-tts:hi-IN-MadhurNeural (free fallback)", flush=True)
    return "edge-tts:hi-IN-MadhurNeural"


def write_stereo_wav(path: str, left: list[float], right: list[float], sr: int = 44100) -> None:
    with wave.open(path, "w") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        buf = bytearray()
        for l, r in zip(left, right):
            buf += struct.pack("<hh", int(max(-1.0, min(1.0, l)) * 32767), int(max(-1.0, min(1.0, r)) * 32767))
        wf.writeframes(bytes(buf))


def make_bazaar_bed(out_wav: str, dur: float, sr: int = 44100) -> None:
    rng = random.Random(2027)
    n = int(sr * dur)
    L, R = [], []
    lp_l, lp_r, mid_l, mid_r = 0.0, 0.0, 0.0, 0.0
    for i in range(n):
        t = i / sr
        p = t / max(1.0, dur)
        nl, nr = rng.uniform(-1, 1), rng.uniform(-1, 1)
        # Warm canal lapping water (subtle stereo drift)
        lp_l += 0.014 * (nl - lp_l)
        lp_r += 0.014 * (nr - lp_r)
        water_amt = 0.35 + 0.38 * (1.0 - min(1.0, max(0.0, (p - 0.14) * 5.0)) + max(0.0, (p - 0.80) * 4.0))
        wl = lp_l * 1.15 * water_amt
        wr = lp_r * 1.15 * water_amt

        # Soft distant bazaar crowd murmur (strongest Shots 2-4, calms at night!)
        crowd_env = math.sin(max(0.0, min(1.0, p / 0.86)) * math.pi) * (0.65 + 0.35 * math.sin(t * 0.9))
        mid_l += 0.08 * (nl - mid_l)
        mid_r += 0.08 * (nr - mid_r)
        cl = (mid_l - lp_l * 0.7) * 0.24 * crowd_env
        cr = (mid_r - lp_r * 0.7) * 0.24 * crowd_env

        # Warm evening tanpura/bansuri harmonic drone (A2/E3/A3/F3 gentle drift)
        f_bend = 1.0 + 0.002 * math.sin(2 * math.pi * t / 7.5)
        dr = (
            math.sin(2 * math.pi * 110.0 * t) * 0.11
            + math.sin(2 * math.pi * 164.81 * t + 0.3) * 0.06
            + math.sin(2 * math.pi * 220.0 * f_bend * t + 1.1) * 0.035 * (0.6 + 0.4 * math.sin(t * 0.35))
            + math.sin(2 * math.pi * 174.61 * t + 2.0) * 0.025 * max(0.0, math.sin(t * 0.22))
        )

        # Tea-stall fire crackle panned RIGHT-CENTER (Shots 3-5)
        fire_env = max(0.0, min(1.0, (p - 0.38) * 6.0)) * (1.0 - max(0.0, (p - 0.92) * 8.0))
        crackle = (nr ** 5) * 0.72 * fire_env if abs(nr) > 0.88 else 0.0

        L.append((wl + cl + dr + crackle * 0.35) * 0.48)
        R.append((wr + cr + dr * 0.96 + crackle * 0.95) * 0.48)
    write_stereo_wav(out_wav, L, R, sr)


def make_flutter(out_wav: str, sr: int = 44100, dur: float = 1.8) -> None:
    """Pigeon flock wing-flutter sweeping L -> R."""
    rng = random.Random(11)
    n = int(sr * dur)
    L, R = [], []
    bp = 0.0
    for i in range(n):
        t = i / sr
        p = t / dur
        env = math.sin(p * math.pi) * (0.55 + 0.45 * abs(math.sin(t * 28.0)))
        bp += 0.22 * (rng.uniform(-1, 1) - bp)
        val = bp * env * 0.65
        L.append(val * (1.0 - p * 0.75))
        R.append(val * (0.25 + p * 0.75))
    write_stereo_wav(out_wav, L, R, sr)


def make_bell(out_wav: str, freq: float = 880.0, dur: float = 1.6, pan_l: float = 0.6, pan_r: float = 0.6, sr: int = 44100) -> None:
    """Warm brass camel/ox/temple bell chime."""
    n = int(sr * dur)
    L, R = [], []
    for i in range(n):
        t = i / sr
        env = min(1.0, t / 0.008) * math.exp(-t * 2.8)
        sig = (
            math.sin(2 * math.pi * freq * t) * 0.65
            + math.sin(2 * math.pi * freq * 2.02 * t) * 0.28 * math.exp(-t * 1.4)
            + math.sin(2 * math.pi * freq * 3.01 * t) * 0.14 * math.exp(-t * 2.5)
        ) * env * 0.45
        L.append(sig * pan_l)
        R.append(sig * pan_r)
    write_stereo_wav(out_wav, L, R, sr)


def make_dog_yip(out_wav: str, sr: int = 44100, dur: float = 0.9) -> None:
    """Soft distant playful dog double-bark (warm harmonic formants, panned right)."""
    n = int(sr * dur)
    L, R = [], []
    for i in range(n):
        t = i / sr
        s = 0.0
        for st in (0.05, 0.36):
            dt = t - st
            if 0.0 <= dt < 0.16:
                e = math.sin(dt / 0.16 * math.pi)
                f = 460 - 150 * (dt / 0.16)
                s += (math.sin(2 * math.pi * f * dt) + 0.4 * math.sin(2 * math.pi * 2 * f * dt)) * e * 0.22
        L.append(s * 0.35)
        R.append(s * 0.95)
    write_stereo_wav(out_wav, L, R, sr)


def probe_dur(p: str) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", p,
    ]).decode().strip()
    return float(out)


def main():
    os.makedirs("out/audio", exist_ok=True)
    text = open("script_hi.txt", encoding="utf-8").read().strip()
    vo_mp3 = "out/audio/vo_raw.mp3"
    engine = synth_vo(text, vo_mp3)
    vo_dur = probe_dur(vo_mp3)
    total_dur = round(vo_dur + 2.6, 2)

    bed = "out/audio/bed.wav"
    flut = "out/audio/flutter.wav"
    gong1 = "out/audio/gong_dusk.wav"
    gong2 = "out/audio/gong_end.wav"
    ox_bell = "out/audio/ox_bell.wav"
    c_bell = "out/audio/camel_bell.wav"
    dog = "out/audio/dog.wav"

    make_bazaar_bed(bed, total_dur)
    make_flutter(flut)
    make_bell(gong1, freq=392.0, dur=3.2, pan_l=0.65, pan_r=0.55)
    make_bell(gong2, freq=329.6, dur=3.6, pan_l=0.55, pan_r=0.65)
    make_bell(ox_bell, freq=980.0, dur=1.2, pan_l=0.85, pan_r=0.35)
    make_bell(c_bell, freq=1240.0, dur=1.1, pan_l=0.45, pan_r=0.90)
    make_dog_yip(dog)

    ms = lambda frac: int(total_dur * frac * 1000)
    master = "out/audio/master_spatial.m4a"
    fc = (
        f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,adelay=450|450,volume=1.35[vo];"
        f"[1:a]volume=0.62,afade=t=in:st=0:d=1.2,afade=t=out:st={max(1.0, total_dur - 2.2):.2f}:d=2.2[bed];"
        f"[2:a]adelay={ms(0.10)}|{ms(0.10)},volume=0.58[fl];"
        f"[3:a]adelay={ms(0.39)}|{ms(0.39)},volume=0.42[ob];"
        f"[4:a]adelay={ms(0.47)}|{ms(0.47)},volume=0.46[dg];"
        f"[5:a]adelay={ms(0.58)}|{ms(0.58)},volume=0.42[cb1];"
        f"[6:a]adelay={ms(0.64)}|{ms(0.64)},volume=0.38[cb2];"
        f"[7:a]adelay={ms(0.62)}|{ms(0.62)},volume=0.36[g1];"
        f"[8:a]adelay={ms(0.90)}|{ms(0.90)},volume=0.34[g2];"
        f"[vo][bed][fl][ob][dg][cb1][cb2][g1][g2]amix=inputs=9:duration=longest:normalize=0,"
        f"loudnorm=I=-14:TP=-1.2:LRA=9[out]"
    )
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-i", vo_mp3, "-i", bed, "-i", flut, "-i", ox_bell, "-i", dog,
        "-i", c_bell, "-i", c_bell, "-i", gong1, "-i", gong2,
        "-filter_complex", fc, "-map", "[out]",
        "-c:a", "aac", "-b:a", "192k", "-t", str(total_dur), master,
    ])
    meta = {"engine": engine, "duration_sec": total_dur, "spatial_stereo": True, "vo_duration_sec": round(vo_dur, 2)}
    with open("out/audio/meta.json", "w") as f:
        json.dump(meta, f, indent=2)
    print(f"[SPATIAL AUDIO DONE] {json.dumps(meta)}", flush=True)


if __name__ == "__main__":
    main()
