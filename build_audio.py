"""TRUE Spatial Stereo Audio Builder (L/R panned surf, foghorn, right-hill fire crackle, overhead thunder, switch clunk + single-take FREE s3-pro-free Hindi VO -> -14 LUFS)."""
import json
import math
import os
import random
import struct
import subprocess
import sys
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
            "User-Agent": "lighthouse-v2/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=150) as r:
        data = r.read()
    if len(data) < 4096:
        raise RuntimeError(f"Tiny audio: {len(data)}B")
    with open(out_mp3, "wb") as f:
        f.write(data)
    print(f"[VO OK] fish:{model} ({len(data):,} bytes)", flush=True)


def write_stereo_wav(path: str, left: list[float], right: list[float], sr: int = 44100) -> None:
    with wave.open(path, "w") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        buf = bytearray()
        for l, r in zip(left, right):
            buf += struct.pack("<hh", int(max(-1.0, min(1.0, l)) * 32767), int(max(-1.0, min(1.0, r)) * 32767))
        wf.writeframes(bytes(buf))


def make_spatial_bed(out_wav: str, dur: float, sr: int = 44100) -> None:
    """TRUE Stereo coastal storm: waves sweeping L<->R, fire crackle on RIGHT hill, subtle sub-bass drone."""
    rng = random.Random(2026)
    n = int(sr * dur)
    L, R = [], []
    lp_l, lp_r = 0.0, 0.0
    for i in range(n):
        t = i / sr
        p = t / max(1.0, dur)
        # Ocean waves rolling slowly across stereo field (left -> right!)
        pan = 0.5 + 0.32 * math.sin(2 * math.pi * t / 9.2)
        w_env = 0.48 + 0.36 * math.sin(2 * math.pi * t / 6.8)
        nl, nr = rng.uniform(-1, 1), rng.uniform(-1, 1)
        lp_l += 0.016 * (nl - lp_l)
        lp_r += 0.016 * (nr - lp_r)
        surf_l = lp_l * w_env * (1.0 - pan * 0.45) * 1.9
        surf_r = lp_r * w_env * (0.55 + pan * 0.45) * 1.9
        # Rain hiss stereo
        rain_l, rain_r = nl * 0.042 * (1.0 - p * 0.65), nr * 0.042 * (1.0 - p * 0.65)
        # Tension drone (deep stereo beat)
        dr = (math.sin(2 * math.pi * 55.0 * t) * 0.14 + math.sin(2 * math.pi * 82.4 * t + 0.4) * 0.07) * (0.75 + 0.25 * math.sin(2 * math.pi * t / 10.5))
        # Wrecker fire crackle panned RIGHT (0.38..0.84) when rival torches are active!
        fire_env = max(0.0, min(1.0, (p - 0.36) * 8.0)) * (1.0 - max(0.0, (p - 0.86) * 7.0))
        crackle = (nr ** 5) * 0.65 * fire_env if abs(nr) > 0.88 else 0.0
        L.append((surf_l + rain_l + dr + crackle * 0.2) * 0.58)
        R.append((surf_r + rain_r + dr * 0.96 + crackle * 1.15) * 0.58)
    write_stereo_wav(out_wav, L, R, sr)


def make_thunder_stereo(out_wav: str, sr: int = 44100, dur: float = 3.6) -> None:
    rng = random.Random(99)
    n = int(sr * dur)
    L, R, lpl, lpr = [], [], 0.0, 0.0
    for i in range(n):
        t = i / sr
        env = min(1.0, t / 0.04) * math.exp(-t * 1.15) * (0.72 + 0.28 * math.sin(t * 8.5))
        lpl += 0.055 * (rng.uniform(-1, 1) - lpl)
        lpr += 0.048 * (rng.uniform(-1, 1) - lpr)
        crack = math.sin(2 * math.pi * (85 * math.exp(-t * 8) + 32) * t) * math.exp(-t * 4.5) * 0.35
        L.append((lpl * 2.2 + crack) * env * 0.9)
        R.append((lpr * 2.0 + crack * 0.85) * env * 0.9)
    write_stereo_wav(out_wav, L, R, sr)


def make_foghorn_left(out_wav: str, sr: int = 44100, dur: float = 2.8) -> None:
    n = int(sr * dur)
    L, R = [], []
    for i in range(n):
        t = i / sr
        env = min(1.0, t / 0.38) * max(0.0, 1.0 - max(0.0, t - 1.8) / 1.0)
        s = math.sin(2 * math.pi * 73.4 * t) * 0.58 + math.sin(2 * math.pi * 110.1 * t) * 0.26 + math.sin(2 * math.pi * 146.8 * t) * 0.14
        L.append(s * env * 0.72)
        R.append(s * env * 0.30)  # spatialized left!
    write_stereo_wav(out_wav, L, R, sr)


def make_switch_clunk(out_wav: str, sr: int = 44100) -> None:
    rng = random.Random(17)
    n = int(sr * 0.40)
    L, R = [], []
    for i in range(n):
        t = i / sr
        hit = math.sin(2 * math.pi * (150 * math.exp(-t * 24) + 42) * t) * math.exp(-t * 16)
        snap = rng.uniform(-1, 1) * math.exp(-t * 62) * 0.65
        v = (hit * 0.85 + snap) * 0.9
        L.append(v); R.append(v)
    write_stereo_wav(out_wav, L, R, sr)


def main():
    os.makedirs("out/audio", exist_ok=True)
    text = open("script_hi.txt", "r", encoding="utf-8").read().strip()
    vo_mp3 = "out/audio/vo.mp3"
    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
    used = None
    if api_key:
        for m in ALLOWED_FREE_MODELS:
            try:
                synth_fish(text, vo_mp3, api_key, m)
                used = f"fish:{m}"
                break
            except Exception as e:
                print(f"[TTS WARN] {m}: {e}", flush=True)
    if not used:
        subprocess.check_call([sys.executable, "-m", "edge_tts", "--voice", "hi-IN-MadhurNeural", "--rate", "+2%", "--file", "script_hi.txt", "--write-media", vo_mp3])
        used = "edge-tts:hi-IN-MadhurNeural"

    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", vo_mp3], text=True).strip())
    make_spatial_bed("out/audio/spatial_bed.wav", dur + 1.5)
    make_switch_clunk("out/audio/clunk.wav")
    make_foghorn_left("out/audio/foghorn_L.wav")
    make_thunder_stereo("out/audio/thunder_st.wav")

    # Synced dramatic stereo SFX cues
    t_off = int(round(dur * 0.21 * 1000))
    t_fog = int(round(dur * 0.30 * 1000))
    t_th1 = int(round(dur * 0.38 * 1000))
    t_th2 = int(round(dur * 0.56 * 1000))
    t_on = int(round(dur * 0.72 * 1000))

    fc = (
        f"[0:a]pan=stereo|c0=c0|c1=c0[vo];"
        f"[1:a]volume=0.40[b0];[b0][vo]sidechaincompress=threshold=0.04:ratio=5:attack=90:release=450[bed];"
        f"[2:a]volume=0.72,adelay={t_off}|{t_off}[clk1];"
        f"[3:a]volume=0.52,adelay={t_fog}|{t_fog}[fh];"
        f"[4:a]volume=0.68,adelay={t_th1}|{t_th1}[th1];"
        f"[4:a]volume=0.50,adelay={t_th2}|{t_th2}[th2];"
        f"[2:a]volume=0.68,adelay={t_on}|{t_on}[clk2];"
        f"[vo][bed][clk1][fh][th1][th2][clk2]amix=inputs=7:duration=first:dropout_transition=2,loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
    )
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-i", vo_mp3, "-i", "out/audio/spatial_bed.wav",
        "-i", "out/audio/clunk.wav", "-i", "out/audio/foghorn_L.wav", "-i", "out/audio/thunder_st.wav",
        "-filter_complex", fc, "-map", "[aout]", "-t", f"{dur:.3f}",
        "-c:a", "aac", "-b:a", "256k", "out/audio/master_spatial.m4a",
    ])
    meta = {"engine": used, "duration_sec": round(dur, 2), "spatial_stereo": True}
    with open("out/audio/meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print(f"[SPATIAL AUDIO DONE] {json.dumps(meta)}", flush=True)


if __name__ == "__main__":
    main()
