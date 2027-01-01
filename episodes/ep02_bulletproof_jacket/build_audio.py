"""Episode 02 — Single-take UNCUT FREE Fish Audio Hindi VO + Hinglish Captions + Ballistic SFX mix.

Enforces Fish Audio FREE models ONLY (s3-pro-free -> s2.1-pro-free).
Fallback uses Hindi edge-tts voice (hi-IN-MadhurNeural) so Hindi script always sounds natural!
Generates clean Romanized Hinglish captions guaranteed to render crisply with DejaVu Sans (zero tofu boxes).
"""
import argparse
import asyncio
import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import fish_tts  # noqa: E402


# Crisp Professor-of-How / Zack D style Hinglish captions aligned 1-to-1 to the 7 Hindi beats
HINGLISH_CAPTIONS = [
    "Firing karte hi kareeb 350 se 400 m/s ki speed se ye bullet extremely high temperature par bandook se bahar nikalti hai",
    "Bulletproof jacket ki outer covering hata dein to andar hoti hain 4 layers: Ceramic, Aramid Kevlar, Vertex, aur UHMWPE Polyethylene",
    "Sabse pehle bullet CERAMIC LAYER se takrati hai speed kam hoti hai aur aage ka tip DEFORM ho jata hai",
    "Phir ye bullet ARAMID FIBER (Kevlar) se takrati hai jo steel se mazboot hai peeche STRETCH hokar kinetic energy spread karti hai",
    "Isko cheerte hue bullet VERTEX LAYER se takrati hai jo aramid fiber ka updated aur mazboot version hai",
    "Last mein garam bullet tight-bond POLYETHYLENE (UHMWPE) se takrati hai wo pighal kar bullet ko jakad leti hai",
    "Aur ye poora khel shuru hota hai sirf us ek pal mein jab...",
]


def ffprobe_duration(path: str) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", path,
        ],
        text=True,
    ).strip()
    return float(out)


def chunk_words(line: str, max_words: int = 3) -> list[str]:
    words = line.strip().split()
    chunks = []
    i = 0
    while i < len(words):
        rem = len(words) - i
        take = 2 if rem == 4 else min(max_words, rem)
        chunks.append(" ".join(words[i : i + take]))
        i += take
    return chunks


def detect_pauses(wav_path: str) -> list[float]:
    proc = subprocess.run(
        [
            "ffmpeg", "-i", wav_path,
            "-af", "silencedetect=noise=-34dB:d=0.16",
            "-f", "null", "-",
        ],
        capture_output=True, text=True,
    )
    starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", proc.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", proc.stderr)]
    return [(s + e) * 0.5 for s, e in zip(starts, ends) if s > 0.3]


def fallback_hindi_edge_tts(text: str, out_path: str, voice: str = "hi-IN-MadhurNeural", rate: str = "+8%") -> None:
    import edge_tts
    print(f"[VO] Falling back to free Hindi edge-tts ({voice}, rate={rate})...", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    async def _run():
        await edge_tts.Communicate(text=text, voice=voice, rate=rate).save(out_path)
    asyncio.run(_run())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lines", default="episodes/ep02_bulletproof_jacket/lines.json")
    parser.add_argument("--sfx-dir", default="out/sfx")
    parser.add_argument("--out-dir", default="out/ep/audio")
    parser.add_argument("--model", default="s3-pro-free", choices=fish_tts.ALLOWED_FREE_MODELS)
    parser.add_argument("--tail-hold", type=float, default=0.55)
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    with open(args.lines, "r", encoding="utf-8") as f:
        lines = json.load(f)

    full_text = " ".join(str(x).strip() for x in lines if str(x).strip())
    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
    voice_id = os.environ.get("FISH_VOICE_ID", "").strip()

    raw_mp3 = os.path.join(args.out_dir, "vo_single.mp3")
    used_model = "edge-tts-hindi"

    if api_key:
        try_models = [args.model] + [m for m in fish_tts.ALLOWED_FREE_MODELS if m != args.model]
        for m in try_models:
            try:
                print(f"[VO] Generating SINGLE-TAKE uncut Hindi VO ({len(full_text.split())} words, model={m})...", flush=True)
                fish_tts.synthesize_fish(full_text, raw_mp3, api_key, m, voice_id, "mp3")
                used_model = m
                break
            except Exception as e:
                print(f"[VO] WARN {m} failed: {e}", flush=True)

    if not os.path.exists(raw_mp3) or os.path.getsize(raw_mp3) < 2000:
        fallback_hindi_edge_tts(full_text, raw_mp3)
        used_model = "edge-tts-hindi"

    vo_wav = os.path.join(args.out_dir, "vo_clean.wav")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", raw_mp3,
        "-af", (
            "silenceremove=start_periods=1:start_threshold=-46dB:start_silence=0.05,"
            "areverse,"
            "silenceremove=start_periods=1:start_threshold=-46dB:start_silence=0.08,"
            "areverse,atempo=1.24"
        ),
        "-ar", "44100", "-ac", "1", vo_wav,
    ])
    vo_dur = ffprobe_duration(vo_wav)
    if vo_dur < max(8.0, len(full_text.split()) * 0.16):
        subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-i", raw_mp3, "-ar", "44100", "-ac", "1", vo_wav])
        vo_dur = ffprobe_duration(vo_wav)

    print(f"[VO] Single-take OK [{used_model}] duration={vo_dur:.2f}s (ZERO internal cuts!)", flush=True)

    # Align 7 Hindi beats via character ratios, snapped gently to nearby natural pauses
    char_counts = [max(len(x.strip()), 1) for x in lines]
    total_chars = sum(char_counts)
    pauses = [p for p in detect_pauses(vo_wav) if 0.5 < p < vo_dur - 0.5]
    print(f"[VO] Detected {len(pauses)} natural pauses: {[round(p,2) for p in pauses[:20]]}", flush=True)

    boundaries = [0.0]
    acc = 0.0
    for c in char_counts[:-1]:
        acc += c
        expected = vo_dur * (acc / total_chars)
        near = [p for p in pauses if abs(p - expected) <= 0.75 and p > boundaries[-1] + 1.5]
        chosen = min(near, key=lambda p: abs(p - expected)) if near else expected
        boundaries.append(round(chosen, 3))
    boundaries.append(round(vo_dur, 3))

    segments = []
    captions = []
    for idx, line in enumerate(lines):
        s, e = boundaries[idx], boundaries[idx + 1]
        cap_src = HINGLISH_CAPTIONS[idx] if idx < len(HINGLISH_CAPTIONS) else line
        segments.append({
            "index": idx, "start": s, "end": e, "duration": round(e - s, 3),
            "text": line, "caption_text": cap_src, "model": used_model,
        })
        print(f"  Beat {idx}: {s:.2f}s -> {e:.2f}s ({e-s:.2f}s)", flush=True)

        chunks = chunk_words(cap_src, max_words=3)
        weights = [max(len(ch), 3) for ch in chunks]
        tw = sum(weights)
        ct = s
        for ch, w in zip(chunks, weights):
            cd = (e - s) * (w / tw)
            captions.append([round(ct, 3), ch, round(ct + cd, 3)])
            ct += cd

    total_dur = round(vo_dur + args.tail_hold, 3)

    vo_padded = os.path.join(args.out_dir, "vo_padded.wav")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", vo_wav,
        "-af", f"apad=whole_dur={total_dur}",
        "-t", str(total_dur), "-ar", "44100", "-ac", "1", vo_padded,
    ])

    # Ballistics Foley SFX events synced to all 7 beats
    s = segments
    sfx_events = [
        ("room_tone.wav", 0.0, 0.18),
        # Beat 0: Gunshot + supersonic bullet whoosh past chrono
        ("impact_thud.wav", s[0]["start"] + 0.55, 0.85),
        ("whoosh_whip.wav", s[0]["start"] + 0.72, 0.55),
        ("click_switch.wav", s[0]["start"] + s[0]["duration"] * 0.65, 0.30),
        # Beat 1: Outer shell peel + 4 layer fan-out
        ("click_switch.wav", s[1]["start"] + 0.35, 0.42),
        ("whoosh_whip.wav", s[1]["start"] + 0.65, 0.40),
        ("pop_ui.wav", s[1]["start"] + s[1]["duration"] * 0.48, 0.28),
        ("pop_ui.wav", s[1]["start"] + s[1]["duration"] * 0.64, 0.28),
        ("pop_ui.wav", s[1]["start"] + s[1]["duration"] * 0.80, 0.28),
        ("pop_ui.wav", s[1]["start"] + s[1]["duration"] * 0.92, 0.28),
        # Beat 2: Ceramic impact crack + bullet deformation
        ("impact_thud.wav", s[2]["start"] + s[2]["duration"] * 0.28, 0.78),
        ("paper_rustle.wav", s[2]["start"] + s[2]["duration"] * 0.34, 0.40),
        ("whoosh_whip.wav", s[2]["start"] + s[2]["duration"] * 0.65, 0.30),
        # Beat 3: Aramid / Kevlar stretch + energy wave ripple
        ("impact_thud.wav", s[3]["start"] + s[3]["duration"] * 0.18, 0.62),
        ("riser_tension.wav", s[3]["start"] + s[3]["duration"] * 0.35, 0.32),
        ("pop_ui.wav", s[3]["start"] + s[3]["duration"] * 0.70, 0.30),
        # Beat 4: Vertex layer impact
        ("whoosh_whip.wav", s[4]["start"] + 0.20, 0.38),
        ("impact_thud.wav", s[4]["start"] + s[4]["duration"] * 0.32, 0.66),
        ("pop_ui.wav", s[4]["start"] + s[4]["duration"] * 0.62, 0.30),
        # Beat 5: UHMWPE molten capture + reveal lock
        ("riser_tension.wav", s[5]["start"] + 0.30, 0.30),
        ("impact_thud.wav", s[5]["start"] + s[5]["duration"] * 0.45, 0.48),
        ("ding_reveal.wav", s[5]["end"] - 0.35, 0.46),
        # Beat 6: Seamless loop pull-back whoosh
        ("whoosh_whip.wav", s[6]["start"] + 0.20, 0.42),
    ]

    mix_inputs = ["-i", vo_padded]
    mix_parts = ["[0:a]volume=1.0[m0]"]
    valid_count = 1
    for fname, ts, vol in sfx_events:
        fpath = os.path.join(args.sfx_dir, fname)
        if not os.path.exists(fpath):
            continue
        delay_ms = max(0, int(round(ts * 1000)))
        idx_in = valid_count
        mix_inputs.extend(["-i", fpath])
        if fname == "room_tone.wav":
            mix_parts.append(f"[{idx_in}:a]aloop=loop=-1:size=2e+06,atrim=0:{total_dur},volume={vol}[m{idx_in}]")
        else:
            mix_parts.append(f"[{idx_in}:a]adelay={delay_ms}|{delay_ms},apad=whole_dur={total_dur},volume={vol}[m{idx_in}]")
        valid_count += 1

    mix_labels = "".join(f"[m{i}]" for i in range(valid_count))
    final_fc = ";".join(mix_parts) + f";{mix_labels}amix=inputs={valid_count}:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]"
    final_m4a = os.path.join(args.out_dir, "final_mix.m4a")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", *mix_inputs,
        "-filter_complex", final_fc, "-map", "[out]",
        "-t", str(total_dur), "-c:a", "aac", "-b:a", "192k", "-ar", "44100", final_m4a,
    ])

    timing = {
        "duration": total_dur,
        "segments": segments,
        "captions": captions,
        "audio_file": "final_mix.m4a",
        "single_take": True,
        "episode": "ep02_bulletproof_jacket",
    }
    timing_path = os.path.join(args.out_dir, "timing.json")
    with open(timing_path, "w", encoding="utf-8") as f:
        json.dump(timing, f, indent=2, ensure_ascii=False)
    print(f"\nDONE! single_take=True total_duration={total_dur:.2f}s | beats={len(segments)} | captions={len(captions)}", flush=True)


if __name__ == "__main__":
    main()
