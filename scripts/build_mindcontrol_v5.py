"""Build RelateFiles CASE 02 (The Mind Control Files) audio, forced alignment & storyboard.

STRICT RULES:
  - FREE Fish Audio ONLY: s3-pro-free (primary) -> s2.1-pro-free (backup) -> edge-tts (last resort)
  - FIXED Hindi investigative documentary voice ID from config.json (Devang: 4b4ab9061658421489a402924cb38bb0)
  - Per-chapter continuous takes for ZERO timeouts & ZERO cumulative drift!
  - `stable-ts` TRUE forced alignment per chapter -> exact beat boundaries!
  - Multi-track dynamic BGM (drone -> investigative_pulse -> soft_outro_pad) + chapter stings + Foley SFX at -14 LUFS!
"""
import argparse
import concurrent.futures
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
import numpy as np

FISH_TTS_URL = "https://api.fish.audio/v1/tts"
ALLOWED_FREE_MODELS = ("s3-pro-free", "s2.1-pro-free")


def fish_tts_take(text: str, out_mp3: str, api_key: str, model: str, voice_id: str, timeout_s: int = 210) -> None:
    if model not in ALLOWED_FREE_MODELS:
        raise ValueError(f"Refusing non-free model: {model}")
    payload = {"text": text, "format": "mp3"}
    if voice_id:
        payload["reference_id"] = voice_id
    req = urllib.request.Request(
        FISH_TTS_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "model": model,
            "User-Agent": "relatefiles-v5/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as r:
        data = r.read()
    if len(data) < 8192:
        raise RuntimeError(f"Tiny audio response: {len(data)} B")
    with open(out_mp3, "wb") as f:
        f.write(data)


def synth_chapter_audio(ch: dict, out_dir: str, api_key: str, cfg: dict) -> dict:
    cid = ch["id"]
    out_mp3 = os.path.join(out_dir, f"{cid}.mp3")
    sents = []
    for b in ch["beats"]:
        sents.extend(b["sentences"])
    full_text = " ".join(sents)
    voice_id = cfg["audio"]["voice_id"]
    models = [m for m in cfg["audio"].get("model_order", list(ALLOWED_FREE_MODELS)) if m in ALLOWED_FREE_MODELS]

    used = None
    if api_key:
        for model in models:
            for attempt in range(2):
                try:
                    t_out = 210 if model == "s3-pro-free" else 150
                    fish_tts_take(full_text, out_mp3, api_key, model, voice_id, timeout_s=t_out)
                    used = f"fish:{model}"
                    print(f"[TTS OK] {cid} -> {used} (voice={voice_id[:8]}) bytes={os.path.getsize(out_mp3):,}", flush=True)
                    break
                except urllib.error.HTTPError as e:
                    msg = e.read().decode("utf-8", "replace")[:220]
                    print(f"[TTS WARN] {cid} {model} attempt {attempt+1} HTTP {e.code}: {msg}", flush=True)
                except Exception as e:
                    print(f"[TTS WARN] {cid} {model} attempt {attempt+1}: {e}", flush=True)
            if used:
                break

    if not used:
        edge_v = cfg["audio"].get("fallback_edge_voice", "hi-IN-MadhurNeural")
        edge_r = cfg["audio"].get("fallback_edge_rate", "+2%")
        subprocess.check_call([
            sys.executable, "-m", "edge_tts",
            "--voice", edge_v, "--rate", edge_r,
            "--text", full_text, "--write-media", out_mp3,
        ])
        used = f"edge-tts:{edge_v}"
        print(f"[TTS FALLBACK] {cid} -> {used} bytes={os.path.getsize(out_mp3):,}", flush=True)

    dur = ffprobe_dur(out_mp3)
    return {"id": cid, "path": out_mp3, "dur": dur, "engine": used, "sentences": sents}


def ffprobe_dur(path: str) -> float:
    return float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path,
    ], text=True).strip())


def decode_16k_f32(path: str) -> np.ndarray:
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"
    ])
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def align_sentences_in_chapter(audio_path: str, sents: list[str], total_dur: float, whisper_model=None) -> list[tuple[float, float]]:
    if whisper_model is not None:
        try:
            audio_np = decode_16k_f32(audio_path)
            full_text = " ".join(sents)
            res = whisper_model.align(audio_np, full_text, language="hi", regroup=False, verbose=False)
            all_words = []
            for seg in res.segments:
                for w in (seg.words or []):
                    all_words.append((float(w.start), float(w.end), str(w.word).strip()))
            total_aligned = len(all_words)
            total_script = max(1, len(full_text.split()))
            if total_aligned >= max(3, int(total_script * 0.45)):
                spans = []
                cursor = 0
                for s in sents:
                    wc = max(1, len(s.split()))
                    i0 = min(total_aligned - 1, int(round(cursor * total_aligned / total_script)))
                    i1 = min(total_aligned - 1, max(i0, int(round((cursor + wc) * total_aligned / total_script)) - 1))
                    spans.append((all_words[i0][0], all_words[i1][1]))
                    cursor += wc
                out = []
                for idx, (_, b) in enumerate(spans):
                    st = 0.0 if idx == 0 else out[-1][1]
                    en = total_dur if idx == len(spans) - 1 else max(st + 0.5, b)
                    out.append((round(st, 3), round(min(total_dur, en), 3)))
                return out
        except Exception as e:
            print(f"[ALIGN WARN] {os.path.basename(audio_path)}: {e} -> proportional fallback", flush=True)

    # Clean proportional fallback based on character length
    lens = [max(1, len(s)) for s in sents]
    tot_l = sum(lens)
    out, cur = [], 0.0
    for idx, ln in enumerate(lens):
        d = (ln / tot_l) * total_dur
        en = total_dur if idx == len(sents) - 1 else round(cur + d, 3)
        out.append((round(cur, 3), en))
        cur = en
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True)
    p.add_argument("--script", required=True)
    p.add_argument("--bgm-dir", required=True)
    p.add_argument("--sfx-dir", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--mix-out", required=True)
    args = p.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    cfg = json.load(open(args.config, encoding="utf-8"))
    script = json.load(open(args.script, encoding="utf-8"))
    chapters = script["chapters"]
    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
    fps = int(cfg["video"]["fps"])
    pause_sec = float(cfg["audio"].get("chapter_pause_sec", 0.45))

    print(f"[VOICE LOCK] {cfg['audio']['voice_name']} ({cfg['audio']['voice_id']})", flush=True)
    print(f"[MODELS] FREE ONLY: {cfg['audio']['model_order']} | chapters={len(chapters)}", flush=True)

    # 1. Generate all chapter VOs in parallel (3 workers keeps Fish Audio happy & finishes fast!)
    vo_map = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(synth_chapter_audio, ch, args.out_dir, api_key, cfg): ch["id"] for ch in chapters}
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            vo_map[res["id"]] = res

    # 2. Load stable-ts ONCE for fast per-chapter exact forced alignment
    whisper_model = None
    try:
        import stable_whisper
        print("[STABLE-TS] Loading 'small' CPU model...", flush=True)
        whisper_model = stable_whisper.load_model("small", device="cpu")
        print("[STABLE-TS OK] Model loaded.", flush=True)
    except Exception as e:
        print(f"[STABLE-TS WARN] Could not load stable-ts ({e}) -> proportional fallback!", flush=True)

    # 3. Concatenate normalized chapter WAVs with clean pauses & build exact global beats
    concat_inputs = []
    filter_parts = []
    silence_wav = os.path.join(args.out_dir, "_pause.wav")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-f", "lavfi",
        "-i", "anullsrc=r=44100:cl=mono", "-t", f"{pause_sec:.3f}",
        silence_wav,
    ])

    beats = []
    sfx_plan = []
    chapter_spans = []
    align_lines = ["=== CASE 02: THE MIND CONTROL FILES — FORCED ALIGNMENT ==="]
    global_t = 0.0
    engines = {}

    for ci, ch in enumerate(chapters):
        cid = ch["id"]
        info = vo_map[cid]
        engines[cid] = info["engine"]
        ch_dur = info["dur"]
        spans = align_sentences_in_chapter(info["path"], info["sentences"], ch_dur, whisper_model)

        # Convert chapter mp3 to uniform 44.1kHz mono wav for sample-accurate concat
        ch_wav = os.path.join(args.out_dir, f"{cid}.wav")
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-i", info["path"],
            "-ar", "44100", "-ac", "1", ch_wav,
        ])
        ch_wav_dur = ffprobe_dur(ch_wav)
        concat_inputs.append(ch_wav)
        if ci < len(chapters) - 1:
            concat_inputs.append(silence_wav)

        ch_start = global_t
        sent_idx = 0
        for bi, b in enumerate(ch["beats"]):
            n_s = len(b["sentences"])
            b_local_s = spans[sent_idx][0]
            b_local_e = spans[sent_idx + n_s - 1][1]
            # Scale slightly if wav vs mp3 differs by a few ms
            scale = ch_wav_dur / max(0.01, ch_dur)
            g_s = global_t + b_local_s * scale
            g_e = global_t + b_local_e * scale
            # Extend final beat of non-last chapter across the pause so video never gaps
            if bi == len(ch["beats"]) - 1 and ci < len(chapters) - 1:
                g_e = global_t + ch_wav_dur + pause_sec
            elif bi == len(ch["beats"]) - 1:
                g_e = global_t + ch_wav_dur

            beats.append({
                "kind": b["kind"],
                "brandLabel": b["brand"],
                "startSec": round(g_s, 3),
                "endSec": round(g_e, 3),
                "props": b["props"],
            })
            sfx_name = b.get("sfx", "whoosh.wav")
            sfx_plan.append({"t": round(g_s, 3), "sfx": sfx_name, "vol": 0.42 if sfx_name == "stamp_thud.wav" else 0.30})
            align_lines.append(f"[{cid}] {g_s:6.2f}s–{g_e:6.2f}s ({g_e-g_s:5.2f}s) | {b['kind']:10s} | {b['brand']}")
            sent_idx += n_s

        ch_end = global_t + ch_wav_dur + (pause_sec if ci < len(chapters) - 1 else 0.0)
        chapter_spans.append({
            "id": cid, "start": round(ch_start, 3), "end": round(ch_end, 3),
            "bgm": ch["bgm"], "chapter_sting": bool(ch.get("chapter_sting")),
        })
        global_t = ch_end

    # Guarantee strictly contiguous beat boundaries
    for i in range(1, len(beats)):
        beats[i]["startSec"] = beats[i - 1]["endSec"]
    beats[0]["startSec"] = 0.0
    total_dur = round(global_t, 3)
    beats[-1]["endSec"] = total_dur

    # Concatenate master VO WAV
    concat_txt = os.path.join(args.out_dir, "concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for cp in concat_inputs:
            f.write(f"file '{os.path.abspath(cp)}'\n")
    master_vo = os.path.join(args.out_dir, "vo_master.wav")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
        "-i", concat_txt, "-c", "copy", master_vo,
    ])
    actual_dur = ffprobe_dur(master_vo)
    total_dur = round(actual_dur, 3)
    beats[-1]["endSec"] = total_dur

    # 4. Build dynamic multi-BGM track + sidechain ducking + chapter stings + Foley SFX -> -14 LUFS!
    inputs = ["-i", master_vo]
    fc = []
    labels = ["[0:a]"]
    idx = 1

    # Segment-specific BGM pads stitched cleanly to match each chapter's mood
    bgm_segs = []
    for ci, cs in enumerate(chapter_spans):
        bp = os.path.join(args.bgm_dir, cs["bgm"])
        sd = max(0.5, cs["end"] - cs["start"])
        if os.path.isfile(bp):
            inputs += ["-stream_loop", "-1", "-i", bp]
            fc.append(
                f"[{idx}:a]atrim=0:{sd:.3f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d=0.8,afade=t=out:st={max(0.1, sd-0.8):.3f}:d=0.8,"
                f"aformat=sample_rates=44100:channel_layouts=stereo[bg{ci}]"
            )
            bgm_segs.append(f"[bg{ci}]")
            idx += 1
        if cs["chapter_sting"]:
            sp = os.path.join(args.bgm_dir, "chapter_sting.wav")
            if os.path.isfile(sp):
                inputs += ["-i", sp]
                ms = int(round(cs["start"] * 1000))
                fc.append(f"[{idx}:a]volume=0.22,adelay={ms}|{ms}[st{ci}]")
                labels.append(f"[st{ci}]")
                idx += 1

    if bgm_segs:
        fc.append(f"{''.join(bgm_segs)}concat=n={len(bgm_segs)}:v=0:a=1[bgmraw]")
        fc.append("[bgmraw]volume=0.14[bgmvol];[bgmvol][0:a]sidechaincompress=threshold=0.04:ratio=6:attack=80:release=420[bgmd]")
        labels.append("[bgmd]")

    for si, ev in enumerate(sfx_plan):
        sp = os.path.join(args.sfx_dir, ev["sfx"])
        if os.path.isfile(sp) and 0 <= ev["t"] < total_dur:
            inputs += ["-i", sp]
            ms = int(round(ev["t"] * 1000))
            fc.append(f"[{idx}:a]volume={ev['vol']:.2f},adelay={ms}|{ms}[sx{si}]")
            labels.append(f"[sx{si}]")
            idx += 1

    lufs = cfg["audio"].get("loudnorm_lufs", -14)
    fc.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:dropout_transition=2:normalize=0,loudnorm=I={lufs}:TP=-1.5:LRA=11[aout]")
    os.makedirs(os.path.dirname(os.path.abspath(args.mix_out)), exist_ok=True)
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", *inputs,
        "-filter_complex", ";".join(fc),
        "-map", "[aout]", "-t", f"{total_dur:.3f}",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
        args.mix_out,
    ])
    print(f"[MIX OK] {args.mix_out} ({total_dur:.2f}s, {len(beats)} beats, -14 LUFS)", flush=True)

    # 5. Write Remotion props + reports
    total_frames = max(96, int(round(total_dur * fps)))
    props_out = {
        "storyboard": {
            "fps": fps,
            "totalSec": total_dur,
            "kicker": cfg["kicker"],
            "audioFile": "audio/vo_mix_mc.m4a",
            "beats": beats,
        }
    }
    with open(os.path.join(args.out_dir, "props_mc.json"), "w", encoding="utf-8") as f:
        json.dump(props_out, f, indent=2, ensure_ascii=False)
    with open(os.path.join(args.out_dir, "alignment_check.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(align_lines) + "\n")
    meta = {
        "episode_id": cfg["episode_id"],
        "voice_id": cfg["audio"]["voice_id"],
        "voice_name": cfg["audio"]["voice_name"],
        "engines": engines,
        "duration_sec": total_dur,
        "total_frames": total_frames,
        "fps": fps,
        "beats": len(beats),
        "chapters": chapter_spans,
    }
    with open(os.path.join(args.out_dir, "vo_mc_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print(f"[META] {json.dumps(meta, ensure_ascii=False)}", flush=True)


if __name__ == "__main__":
    main()
