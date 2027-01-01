"""Single-take UNCUT FREE Fish Audio VO + exact beat timing + CC0 Foley SFX mix.

Fixes mid-sentence cuts/tone jumps by synthesizing the ENTIRE narration in ONE single
Fish Audio API call (s3-pro-free default -> s2.1-pro-free backup -> edge-tts fallback).
Never calls any paid Fish Audio model.
"""
import argparse
import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import fish_tts  # noqa: E402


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
    """Return midpoints of natural pauses in the single-take narration."""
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
    mids = []
    for s, e in zip(starts, ends):
        if s > 0.3:
            mids.append((s + e) * 0.5)
    return mids


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lines", default="episodes/ep01_broken_bone/lines.json")
    parser.add_argument("--sfx-dir", default="out/sfx")
    parser.add_argument("--out-dir", default="out/ep01/audio")
    parser.add_argument("--model", default="s3-pro-free", choices=fish_tts.ALLOWED_FREE_MODELS)
    parser.add_argument("--tail-hold", type=float, default=0.7)
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    with open(args.lines, "r", encoding="utf-8") as f:
        lines = json.load(f)

    full_text = " ".join(str(x).strip() for x in lines if str(x).strip())
    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
    voice_id = os.environ.get("EP_VOICE_ID", "").strip() or "0873499c22e24d13b074fa76d27562e5"

    raw_mp3 = os.path.join(args.out_dir, "vo_single.mp3")
    used_model = "edge-tts-free"

    if api_key:
        try_models = [args.model] + [m for m in fish_tts.ALLOWED_FREE_MODELS if m != args.model]
        for m in try_models:
            try:
                print(f"[VO] Generating SINGLE-TAKE uncut narration ({len(full_text.split())} words, model={m})...", flush=True)
                fish_tts.synthesize_fish(full_text, raw_mp3, api_key, m, voice_id, "mp3")
                used_model = m
                break
            except Exception as e:
                print(f"[VO] WARN {m} failed: {e}", flush=True)
    if not os.path.exists(raw_mp3) or os.path.getsize(raw_mp3) < 2000:
        fish_tts.fallback_edge_tts(args.lines, raw_mp3)
        used_model = "edge-tts-free"

    # Trim ONLY outer leading/trailing silence (NEVER touch anything inside the take!)
    vo_wav = os.path.join(args.out_dir, "vo_clean.wav")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", raw_mp3,
        "-af", (
            "silenceremove=start_periods=1:start_threshold=-46dB:start_silence=0.05,"
            "areverse,"
            "silenceremove=start_periods=1:start_threshold=-46dB:start_silence=0.08,"
            "areverse"
        ),
        "-ar", "44100", "-ac", "1", vo_wav,
    ])
    vo_dur = ffprobe_duration(vo_wav)
    if vo_dur < max(5.0, len(full_text.split()) * 0.18):
        subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-i", raw_mp3, "-ar", "44100", "-ac", "1", vo_wav])
        vo_dur = ffprobe_duration(vo_wav)

    print(f"[VO] Single-take OK [{used_model}] duration={vo_dur:.2f}s (ZERO internal cuts!)", flush=True)

    # Align the 6 script beats cleanly to expected character ratios, snapped gently to nearest natural pause
    char_counts = [max(len(x.strip()), 1) for x in lines]
    total_chars = sum(char_counts)
    pauses = [p for p in detect_pauses(vo_wav) if 0.5 < p < vo_dur - 0.5]
    print(f"[VO] Detected {len(pauses)} natural pauses: {[round(p,2) for p in pauses]}", flush=True)

    boundaries = [0.0]
    acc = 0.0
    for c in char_counts[:-1]:
        acc += c
        expected = vo_dur * (acc / total_chars)
        # Snap within +/- 0.65s to a real pause if one sits right nearby
        near = [p for p in pauses if abs(p - expected) <= 0.65 and p > boundaries[-1] + 1.2]
        chosen = min(near, key=lambda p: abs(p - expected)) if near else expected
        boundaries.append(round(chosen, 3))
    boundaries.append(round(vo_dur, 3))

    segments = []
    captions = []
    for idx, line in enumerate(lines):
        s, e = boundaries[idx], boundaries[idx + 1]
        segments.append({
            "index": idx, "start": s, "end": e, "duration": round(e - s, 3),
            "text": line, "model": used_model,
        })
        print(f"  Beat {idx}: {s:.2f}s -> {e:.2f}s | {line}", flush=True)

        chunks = chunk_words(line, max_words=3)
        weights = [max(len(ch), 3) for ch in chunks]
        tw = sum(weights)
        ct = s
        for ch, w in zip(chunks, weights):
            cd = (e - s) * (w / tw)
            captions.append([round(ct, 3), ch, round(ct + cd, 3)])
            ct += cd

    total_dur = round(vo_dur + args.tail_hold, 3)

    # Pad tail hold cleanly on single-take VO
    vo_padded = os.path.join(args.out_dir, "vo_padded.wav")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", vo_wav,
        "-af", f"apad=whole_dur={total_dur}",
        "-t", str(total_dur), "-ar", "44100", "-ac", "1", vo_padded,
    ])

    # Mix subtle CC0 Foley SFX under uncut single-take VO, normalized to -14 LUFS
    s = segments
    sfx_events = [
        ("room_tone.wav", 0.0, 0.22),
        ("impact_thud.wav", s[0]["start"] + 0.35, 0.68),
        ("whoosh_whip.wav", s[0]["start"] + s[0]["duration"] * 0.54, 0.30),
        ("paper_rustle.wav", s[0]["start"] + s[0]["duration"] * 0.72, 0.36),
        ("click_switch.wav", s[1]["start"] + 0.25, 0.38),
        ("whoosh_whip.wav", s[1]["start"] + s[1]["duration"] * 0.55, 0.42),
        ("heartbeat.wav", s[2]["start"] + 0.15, 0.30),
        ("pop_ui.wav", s[2]["start"] + s[2]["duration"] * 0.50, 0.28),
        ("riser_tension.wav", s[3]["start"] + 0.12, 0.24),
        ("pop_ui.wav", s[3]["start"] + s[3]["duration"] * 0.58, 0.26),
        ("whoosh_whip.wav", s[4]["start"] + 0.08, 0.34),
        ("riser_tension.wav", s[4]["start"] + 0.40, 0.26),
        ("click_switch.wav", s[5]["start"] + 0.45, 0.40),
        ("whoosh_whip.wav", s[5]["start"] + 0.72, 0.36),
        ("ding_reveal.wav", s[5]["end"] - 0.12, 0.42),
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
    }
    timing_path = os.path.join(args.out_dir, "timing.json")
    with open(timing_path, "w", encoding="utf-8") as f:
        json.dump(timing, f, indent=2)
    print(f"\nDONE! single_take=True total_duration={total_dur:.2f}s | captions={len(captions)}", flush=True)


if __name__ == "__main__":
    main()
