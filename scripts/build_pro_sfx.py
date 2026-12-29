"""Synthesize crisp procedural documentary Foley & transition SFX WAVs (100% CC0, zero copyright!)."""
import argparse
import math
import os
import random
import struct
import wave


def write_wav(path: str, samples: list[float], sr: int = 44100) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for s in samples:
            v = max(-1.0, min(1.0, s))
            frames += struct.pack("<h", int(v * 32767))
        wf.writeframes(bytes(frames))


def make_whoosh(sr=44100, dur=0.45):
    rng = random.Random(7)
    n = int(sr * dur)
    out, lp = [], 0.0
    for i in range(n):
        u = i / n
        env = math.sin(u * math.pi) ** 1.6
        cutoff = 0.02 + 0.24 * math.sin(u * math.pi)
        lp = lp + cutoff * (rng.uniform(-1, 1) - lp)
        out.append(lp * env * 0.72)
    return out


def make_shutter(sr=44100, dur=0.14):
    rng = random.Random(19)
    n = int(sr * dur)
    out = []
    for i in range(n):
        t = i / sr
        env = math.exp(-t * 48.0) + (0.65 * math.exp(-max(0, t - 0.032) * 65.0) if t > 0.032 else 0.0)
        click = rng.uniform(-1, 1) * 0.55 + math.sin(2 * math.pi * 1850 * t) * 0.22
        out.append(click * env * 0.65)
    return out


def make_stamp(sr=44100, dur=0.28):
    rng = random.Random(31)
    n = int(sr * dur)
    out = []
    for i in range(n):
        t = i / sr
        thump = math.sin(2 * math.pi * (120 * math.exp(-t * 14) + 38) * t) * math.exp(-t * 14)
        snap = rng.uniform(-1, 1) * math.exp(-t * 55) * 0.45
        out.append((thump * 0.85 + snap) * 0.85)
    return out


def make_boom(sr=44100, dur=1.25):
    n = int(sr * dur)
    out = []
    for i in range(n):
        t = i / sr
        env = math.exp(-t * 2.8) * min(1.0, t / 0.012)
        freq = 92 * math.exp(-t * 2.6) + 36
        out.append((math.sin(2 * math.pi * freq * t) + 0.35 * math.sin(2 * math.pi * freq * 2.01 * t)) * env * 0.65)
    return out


def make_paper(sr=44100, dur=0.35):
    rng = random.Random(43)
    n = int(sr * dur)
    out, hp = [], 0.0
    prev = 0.0
    for i in range(n):
        u = i / n
        env = math.sin(u * math.pi) ** 1.1 * (0.65 + 0.35 * math.sin(u * 26.0))
        x = rng.uniform(-1, 1)
        hp = 0.85 * (hp + x - prev)
        prev = x
        out.append(hp * env * 0.38)
    return out


def make_tick(sr=44100, dur=0.06):
    n = int(sr * dur)
    return [math.sin(2 * math.pi * 1200 * (i / sr)) * math.exp(-(i / sr) * 90) * 0.35 for i in range(n)]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    args = p.parse_args()
    write_wav(os.path.join(args.out, "whoosh.wav"), make_whoosh())
    write_wav(os.path.join(args.out, "shutter.wav"), make_shutter())
    write_wav(os.path.join(args.out, "stamp_thud.wav"), make_stamp())
    write_wav(os.path.join(args.out, "bass_boom.wav"), make_boom())
    write_wav(os.path.join(args.out, "paper_tear.wav"), make_paper())
    write_wav(os.path.join(args.out, "tick.wav"), make_tick())
    print(f"[SFX DONE] 6 documentary Foley WAVs -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
