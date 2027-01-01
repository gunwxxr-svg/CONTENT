"""Single-take UNCUT FREE Fish Audio VO + exact beat timing + CC0 Foley SFX mix for Ep04 Knuckle Crack."""
import argparse, json, os, re, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import fish_tts  # noqa: E402


def ffprobe_duration(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path],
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
        ["ffmpeg", "-i", wav_path, "-af", "silencedetect=noise=-34dB:d=0.16", "-f", "null", "-"],
        capture_output=True, text=True, check=False,
    )
    starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", proc.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", proc.stderr)]
    return [0.5 * (s + e) for s, e in zip(starts, ends)]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--lines", required=True)
    p.add_argument("--sfx-dir", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--model", default="s3-pro-free")
    p.add_argument("--tail-hold", type=float, default=0.7)
    args = p.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    lines = json.load(open(args.lines, "r", encoding="utf-8"))
    full_text = " ".join(str(x).strip() for x in lines if str(x).strip())
    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
    voice_id = os.environ.get("EP_VOICE_ID", "").strip() or "0873499c22e24d13b074fa76d27562e5"

    raw_mp3 = os.path.join(args.out_dir, "vo_single.mp3")
    used_model = "edge-tts-free"
    if api_key:
        for m in [args.model] + [x for x in ("s3-pro-free", "s2.1-pro-free") if x != args.model]:
            try:
                fish_tts.synthesize_fish(full_text, raw_mp3, api_key, m, voice_id, "mp3")
                if os.path.exists(raw_mp3) and os.path.getsize(raw_mp3) > 2000:
                    used_model = m
                    break
            except Exception as e:
                print(f"[VO WARN] {m}: {e}", flush=True)
    if not os.path.exists(raw_mp3) or os.path.getsize(raw_mp3) < 2000:
        fish_tts.fallback_edge_tts(args.lines, raw_mp3)
        used_model = "edge-tts-free"

    vo_wav = os.path.join(args.out_dir, "vo_clean.wav")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", raw_mp3,
        "-af", "silenceremove=start_periods=1:start_threshold=-46dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-46dB:start_silence=0.08,areverse",
        "-ar", "44100", "-ac", "1", vo_wav,
    ])
    vo_dur = ffprobe_duration(vo_wav)
    if vo_dur < max(5.0, len(full_text.split()) * 0.18):
        subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-i", raw_mp3, "-ar", "44100", "-ac", "1", vo_wav])
        vo_dur = ffprobe_duration(vo_wav)

    print(f"[VO] EP04 Single-take [{used_model}] dur={vo_dur:.2f}s", flush=True)
    char_counts = [max(len(x.strip()), 1) for x in lines]
    total_chars = sum(char_counts)
    pauses = [x for x in detect_pauses(vo_wav) if 0.5 < x < vo_dur - 0.5]
    boundaries = [0.0]
    acc = 0.0
    for c in char_counts[:-1]:
        acc += c
        exp = vo_dur * (acc / total_chars)
        near = [x for x in pauses if abs(x - exp) <= 0.65 and x > boundaries[-1] + 1.2]
        boundaries.append(round(min(near, key=lambda x: abs(x - exp)) if near else exp, 3))
    boundaries.append(round(vo_dur, 3))

    segments, captions = [], []
    for idx, line in enumerate(lines):
        s, e = boundaries[idx], boundaries[idx + 1]
        segments.append({"index": idx, "start": s, "end": e, "duration": round(e - s, 3), "text": line, "model": used_model})
        chunks = chunk_words(line, 3)
        weights = [max(len(ch), 3) for ch in chunks]
        tw, ct = sum(weights), s
        for ch, w in zip(chunks, weights):
            cd = (e - s) * (w / tw)
            captions.append([round(ct, 3), ch, round(ct + cd, 3)])
            ct += cd

    total_dur = round(vo_dur + args.tail_hold, 3)
    vo_padded = os.path.join(args.out_dir, "vo_padded.wav")
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-i", vo_wav, "-af", f"apad=whole_dur={total_dur}", vo_padded])

    sfx_events = [
        ("room_tone.wav", 0.0, 0.14),
        ("whoosh_whip.wav", segments[1]["start"], 0.28),
        ("riser_tension.wav", segments[2]["start"], 0.24),
        ("pop_ui.wav", segments[3]["start"] + 0.42, 0.65),
        ("impact_thud.wav", segments[3]["start"] + 0.45, 0.42),
        ("ding_reveal.wav", segments[5]["start"], 0.32),
    ]
    mix_inputs = ["-i", vo_padded]
    mix_parts = ["[0:a]volume=1.0[m0]"]
    vc = 1
    for fname, ts, vol in sfx_events:
        fpath = os.path.join(args.sfx_dir, fname)
        if not os.path.exists(fpath): continue
        dms = max(0, int(round(ts * 1000)))
        mix_inputs.extend(["-i", fpath])
        if fname == "room_tone.wav":
            mix_parts.append(f"[{vc}:a]aloop=loop=-1:size=2e+06,atrim=0:{total_dur},volume={vol}[m{vc}]")
        else:
            mix_parts.append(f"[{vc}:a]adelay={dms}|{dms},apad=whole_dur={total_dur},volume={vol}[m{vc}]")
        vc += 1
    fc = ";".join(mix_parts) + f";{''.join(f'[m{i}]' for i in range(vc))}amix=inputs={vc}:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]"
    final_m4a = os.path.join(args.out_dir, "final_mix.m4a")
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", *mix_inputs, "-filter_complex", fc, "-map", "[out]", "-t", str(total_dur), "-c:a", "aac", "-b:a", "192k", "-ar", "44100", final_m4a])
    json.dump({"duration": total_dur, "segments": segments, "captions": captions, "audio_file": "final_mix.m4a", "single_take": True}, open(os.path.join(args.out_dir, "timing.json"), "w", encoding="utf-8"), indent=2)
    print(f"DONE EP04 AUDIO {total_dur:.2f}s")


if __name__ == "__main__":
    main()
