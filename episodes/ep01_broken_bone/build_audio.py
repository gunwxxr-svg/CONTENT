"""Build per-beat FREE Fish Audio VO, exact timing.json, captions.json, and SFX-mixed audio.

STRICT FREE POLICY: Uses ONLY s3-pro-free (default) -> s2.1-pro-free (backup) -> edge-tts fallback.
Never calls any paid Fish Audio model.
"""
import argparse
import json
import os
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
        # Keep short punchy 2-3 word chunks matching Zack D caption pacing
        rem = len(words) - i
        take = 2 if rem == 4 else min(max_words, rem)
        chunks.append(" ".join(words[i : i + take]))
        i += take
    return chunks


def generate_segment(text: str, out_path: str, model: str, voice_id: str, api_key: str) -> str:
    tmp_lines = out_path + ".lines.json"
    with open(tmp_lines, "w", encoding="utf-8") as f:
        json.dump([text], f)
    try:
        if api_key:
            try_models = [model] + [m for m in fish_tts.ALLOWED_FREE_MODELS if m != model]
            for m in try_models:
                try:
                    fish_tts.synthesize_fish(text, out_path, api_key, m, voice_id, "mp3")
                    return m
                except Exception as e:
                    print(f"  WARN segment Fish ({m}) failed: {e}", flush=True)
        # Final free fallback
        fish_tts.fallback_edge_tts(tmp_lines, out_path)
        return "edge-tts-free"
    finally:
        if os.path.exists(tmp_lines):
            os.remove(tmp_lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lines", default="episodes/ep01_broken_bone/lines.json")
    parser.add_argument("--sfx-dir", default="out/sfx")
    parser.add_argument("--out-dir", default="out/ep01/audio")
    parser.add_argument("--model", default="s3-pro-free", choices=fish_tts.ALLOWED_FREE_MODELS)
    parser.add_argument("--tail-hold", type=float, default=0.7, help="Caption-free ending hold in seconds")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    with open(args.lines, "r", encoding="utf-8") as f:
        lines = json.load(f)

    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
    voice_id = os.environ.get("FISH_VOICE_ID", "").strip()

    # 1. Generate each narration beat cleanly so visuals sync to exact millisecond boundaries
    seg_wavs = []
    segments = []
    captions = []
    t = 0.0
    gap = 0.08  # tiny crisp breath between sentences

    for idx, line in enumerate(lines):
        mp3_path = os.path.join(args.out_dir, f"seg_{idx:02d}.mp3")
        wav_path = os.path.join(args.out_dir, f"seg_{idx:02d}.wav")
        used = generate_segment(line, mp3_path, args.model, voice_id, api_key)
        # Trim ONLY true leading/trailing silence (areverse trick NEVER cuts mid-sentence pauses!)
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-i", mp3_path,
            "-af", (
                "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.04,"
                "areverse,"
                "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06,"
                "areverse"
            ),
            "-ar", "44100", "-ac", "1", wav_path,
        ])
        dur = ffprobe_duration(wav_path)
        min_expected = max(0.8, len(line.split()) * 0.20)
        if dur < min_expected:
            # Safety fallback: use full untrimmed Fish Audio segment
            print(f"  WARN trimmed dur {dur:.2f}s < {min_expected:.2f}s, using full mp3", flush=True)
            subprocess.check_call([
                "ffmpeg", "-y", "-v", "error", "-i", mp3_path,
                "-ar", "44100", "-ac", "1", wav_path,
            ])
            dur = ffprobe_duration(wav_path)

        start = round(t, 3)
        end = round(t + dur, 3)
        print(f"Beat {idx} [{used}]: {start:.2f}s -> {end:.2f}s ({dur:.2f}s) | {line}", flush=True)
        segments.append({"index": idx, "start": start, "end": end, "duration": round(dur, 3), "text": line, "model": used})
        seg_wavs.append(wav_path)

        # Spread 1-3 word captions proportionally by character count across this beat
        chunks = chunk_words(line, max_words=3)
        weights = [max(len(c), 3) for c in chunks]
        total_w = sum(weights)
        ct = start
        for c, w in zip(chunks, weights):
            cdur = dur * (w / total_w)
            captions.append([round(ct, 3), c, round(ct + cdur, 3)])
            ct += cdur

        t = end + gap

    total_dur = round(segments[-1]["end"] + args.tail_hold, 3)

    # 2. Concatenate segments into vo_clean.wav with exact silence gaps + tail hold
    inputs = []
    filter_parts = []
    for i, wp in enumerate(seg_wavs):
        inputs.extend(["-i", wp])
        delay_ms = int(round(segments[i]["start"] * 1000))
        filter_parts.append(f"[{i}:a]adelay={delay_ms}|{delay_ms},apad=whole_dur={total_dur}[a{i}]")
    amix_in = "".join(f"[a{i}]" for i in range(len(seg_wavs)))
    filter_complex = ";".join(filter_parts) + f";{amix_in}amix=inputs={len(seg_wavs)}:normalize=0,volume=1.0[vo]"
    vo_wav = os.path.join(args.out_dir, "vo_clean.wav")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", *inputs,
        "-filter_complex", filter_complex, "-map", "[vo]",
        "-t", str(total_dur), "-ar", "44100", "-ac", "1", vo_wav,
    ])

    # 3. Mix timed CC0 Foley SFX + subtle room tone bed with VO, normalized to -14 LUFS
    s = segments
    sfx_events = [
        # (filename, time_sec, volume_gain)
        ("room_tone.wav", 0.0, 0.25),
        ("impact_thud.wav", s[0]["start"] + 0.35, 0.72),          # bone fracture snap
        ("whoosh_whip.wav", s[0]["start"] + s[0]["duration"] * 0.52, 0.35),  # align hands
        ("paper_rustle.wav", s[0]["start"] + s[0]["duration"] * 0.72, 0.40), # cast wrap start
        ("click_switch.wav", s[1]["start"] + 0.30, 0.42),         # cast locks
        ("whoosh_whip.wav", s[1]["start"] + s[1]["duration"] * 0.55, 0.48),  # X-ray cutaway zoom
        ("heartbeat.wav", s[2]["start"] + 0.15, 0.34),            # blood pool/clot
        ("pop_ui.wav", s[2]["start"] + s[2]["duration"] * 0.52, 0.32),       # immune cells highlight
        ("riser_tension.wav", s[3]["start"] + 0.10, 0.28),        # collagen bridge build
        ("pop_ui.wav", s[3]["start"] + s[3]["duration"] * 0.58, 0.30),       # cartilage seal
        ("whoosh_whip.wav", s[4]["start"] + 0.05, 0.40),          # transition to minerals
        ("riser_tension.wav", s[4]["start"] + 0.40, 0.30),        # solidifying bone
        ("pop_ui.wav", s[4]["start"] + s[4]["duration"] * 0.65, 0.34),       # solid bone lock
        ("click_switch.wav", s[5]["start"] + 0.45, 0.45),         # cast splits open
        ("whoosh_whip.wav", s[5]["start"] + 0.70, 0.42),          # cast lifts away
        ("ding_reveal.wav", s[5]["end"] - 0.15, 0.46),            # healed payoff chime
    ]

    mix_inputs = ["-i", vo_wav]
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
    }
    timing_path = os.path.join(args.out_dir, "timing.json")
    with open(timing_path, "w", encoding="utf-8") as f:
        json.dump(timing, f, indent=2)

    print(f"\nDONE! total_duration={total_dur:.2f}s | captions={len(captions)} | mix={final_m4a}", flush=True)


if __name__ == "__main__":
    main()
