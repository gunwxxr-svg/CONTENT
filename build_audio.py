"""Single-take FREE Hindi thriller narration + procedural ocean/thunder/foghorn/switch SFX mix (-14 LUFS)."""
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
            "User-Agent": "lighthouse-story/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=150) as r:
        data = r.read()
    if len(data) < 4096:
        raise RuntimeError(f"Tiny audio: {len(data)}B")
    with open(out_mp3, "wb") as f:
        f.write(data)
    print(f"[VO OK] fish:{model} ({len(data):,} bytes)", flush=True)


def write_wav(path: str, samples: list[float], sr: int = 44100) -> None:
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        buf = bytearray()
        for s in samples:
            buf += struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767))
        wf.writeframes(bytes(buf))


def make_storm_bed(out_wav: str, dur: float, sr: int = 44100) -> None:
    rng = random.Random(101)
    n = int(sr * dur)
    out = []
    lp = 0.0
    for i in range(n):
        t = i / sr
        # Rolling ocean waves (slow low-pass filtered surf)
        wave_env = 0.45 + 0.35 * math.sin(2 * math.pi * t / 7.5) + 0.20 * math.sin(2 * math.pi * t / 3.9 + 1.1)
        x = rng.uniform(-1.0, 1.0)
        lp = lp + 0.015 * (x - lp)
        ocean = lp * wave_env * 1.9
        # Haunting deep coastal tension drone
        drone = (math.sin(2 * math.pi * 55.0 * t) * 0.14 + math.sin(2 * math.pi * 82.4 * t + 0.5) * 0.08) * (0.75 + 0.25 * math.sin(2 * math.pi * t / 11.0))
        # Subtle rain hiss
        rain = x * 0.045 * (0.8 + 0.2 * math.sin(2 * math.pi * t / 5.0))
        out.append((ocean + drone + rain) * 0.55)
    write_wav(out_wav, out, sr)


def make_switch_clunk(out_wav: str, sr: int = 44100) -> None:
    rng = random.Random(9)
    n = int(sr * 0.35)
    out = []
    for i in range(n):
        t = i / sr
        hit = math.sin(2 * math.pi * (140 * math.exp(-t * 22) + 45) * t) * math.exp(-t * 18)
        snap = rng.uniform(-1, 1) * math.exp(-t * 60) * 0.6
        out.append((hit * 0.8 + snap) * 0.85)
    write_wav(out_wav, out, sr)


def make_foghorn(out_wav: str, sr: int = 44100, dur: float = 2.6) -> None:
    n = int(sr * dur)
    out = []
    for i in range(n):
        t = i / sr
        env = min(1.0, t / 0.35) * max(0.0, 1.0 - max(0.0, t - 1.7) / 0.9)
        s = math.sin(2 * math.pi * 73.4 * t) * 0.6 + math.sin(2 * math.pi * 110.1 * t) * 0.28 + math.sin(2 * math.pi * 146.8 * t) * 0.14
        out.append(s * env * 0.55)
    write_wav(out_wav, out, sr)


def make_thunder(out_wav: str, sr: int = 44100, dur: float = 3.2) -> None:
    rng = random.Random(77)
    n = int(sr * dur)
    out, lp = [], 0.0
    for i in range(n):
        t = i / sr
        env = min(1.0, t / 0.08) * math.exp(-t * 1.35) * (0.7 + 0.3 * math.sin(t * 9.0))
        lp = lp + 0.04 * (rng.uniform(-1, 1) - lp)
        out.append(lp * env * 2.2)
    write_wav(out_wav, out, sr)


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
    make_storm_bed("out/audio/storm.wav", dur + 1.5)
    make_switch_clunk("out/audio/clunk.wav")
    make_foghorn("out/audio/foghorn.wav")
    make_thunder("out/audio/thunder.wav")

    # Key cinematic SFX synced as exact fractions of the story duration
    t_blackout = int(round(dur * 0.20 * 1000))
    t_fog = int(round(dur * 0.30 * 1000))
    t_thunder = int(round(dur * 0.44 * 1000))
    t_beacon = int(round(dur * 0.72 * 1000))

    fc = (
        f"[1:a]volume=0.38[st0];"
        f"[st0][0:a]sidechaincompress=threshold=0.04:ratio=5:attack=100:release=450[storm];"
        f"[2:a]volume=0.65,adelay={t_blackout}|{t_blackout}[clk];"
        f"[3:a]volume=0.45,adelay={t_fog}|{t_fog}[fh];"
        f"[4:a]volume=0.55,adelay={t_thunder}|{t_thunder}[th];"
        f"[2:a]volume=0.55,adelay={t_beacon}|{t_beacon}[clk2];"
        f"[0:a][storm][clk][fh][th][clk2]amix=inputs=6:duration=first:dropout_transition=2,loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
    )
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-i", vo_mp3, "-i", "out/audio/storm.wav",
        "-i", "out/audio/clunk.wav", "-i", "out/audio/foghorn.wav", "-i", "out/audio/thunder.wav",
        "-filter_complex", fc, "-map", "[aout]", "-t", f"{dur:.3f}",
        "-c:a", "aac", "-b:a", "192k", "out/audio/master_mix.m4a",
    ])
    meta = {"engine": used, "duration_sec": round(dur, 2)}
    with open("out/audio/meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print(f"[AUDIO DONE] {json.dumps(meta)}", flush=True)


if __name__ == "__main__":
    main()
