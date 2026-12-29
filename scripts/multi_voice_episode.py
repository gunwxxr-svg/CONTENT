#!/usr/bin/env python3
"""Hardtorelate Multi-Character Hindi Voiceover + Custom Cast + Custom BG Episode Producer.

STRICT FREE POLICY:
  - Fish Audio FREE models ONLY: s3-pro-free (default) -> s2.1-pro-free (backup)
  - Final free fallback: edge-tts Hindi (hi-IN-MadhurNeural / hi-IN-SwaraNeural)
  - NEVER calls any paid Fish Audio model.

Usage:
  python3 scripts/multi_voice_episode.py \
    --episode episodes/ep01_school_badmashi/episode.json \
    --out out/ep01_school_badmashi.mp4 \
    --contact-sheet out/contact_sheet.jpg \
    --run-check
"""
import argparse
import asyncio
import glob
import importlib.util
import json
import math
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
STUDIO_SCRIPTS = os.path.join(ROOT, "studio", "scripts")
CUSTOM_BGS_DIR = os.path.join(ROOT, "custom_bgs")
CUSTOM_CHARS_DIR = os.path.join(ROOT, "custom_chars")
VOICES_PATH = os.path.join(ROOT, "voices.json")
CHECK_PY = os.path.join(ROOT, "motion-direction", "scripts", "check.py")

sys.path.insert(0, STUDIO_SCRIPTS)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import fish_tts  # noqa: E402
import bg  # noqa: E402
from motion import figure, move, load  # noqa: E402
from anims import play  # noqa: E402


def load_extensions():
    # 1. Load custom characters first (so they extend crew.PEOPLE before rendering!)
    chars_loaded = []
    if os.path.isdir(CUSTOM_CHARS_DIR):
        for p in sorted(glob.glob(os.path.join(CUSTOM_CHARS_DIR, "*.py"))):
            if os.path.basename(p).startswith("_"):
                continue
            spec = importlib.util.spec_from_file_location("htr_cc_" + os.path.basename(p), p)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            if hasattr(m, "register"):
                chars_loaded.extend(m.register() or [])
    if chars_loaded:
        print(f"[HTR] Custom characters ready: {', '.join(chars_loaded)}", flush=True)

    # 2. Load custom per-scene painted backgrounds
    bgs_loaded = []
    if os.path.isdir(CUSTOM_BGS_DIR):
        for p in sorted(glob.glob(os.path.join(CUSTOM_BGS_DIR, "*.py"))):
            if os.path.basename(p).startswith("_"):
                continue
            spec = importlib.util.spec_from_file_location("htr_cb_" + os.path.basename(p), p)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            if hasattr(m, "register"):
                m.register(bg.SCENES)
                bgs_loaded.append(os.path.splitext(os.path.basename(p))[0])
    if bgs_loaded:
        print(f"[HTR] Custom background packs ready: {', '.join(bgs_loaded)}", flush=True)


def ffprobe_dur(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path],
        text=True,
    ).strip()
    return float(out)


async def _edge_synth(text: str, out_path: str, voice: str, rate: str):
    import edge_tts
    c = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await c.save(out_path)


def synth_line(text: str, speaker: str, out_mp3: str, voices_cfg: dict, api_key: str) -> str:
    v = voices_cfg.get(speaker) or voices_cfg.get("red") or {}
    voice_id = v.get("fish_id", "").strip()
    # Allow explicit override via env var for narrator
    if speaker in ("red", "narrator") and os.environ.get("FISH_VOICE_ID_HTR", "").strip():
        voice_id = os.environ["FISH_VOICE_ID_HTR"].strip()

    if api_key:
        for model in fish_tts.ALLOWED_FREE_MODELS:
            try:
                fish_tts.synthesize_fish(text, out_mp3, api_key, model, voice_id, "mp3")
                if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 800:
                    return f"{model}({speaker})"
            except Exception as e:
                print(f"  WARN Fish ({model}, {speaker}): {e}", flush=True)

    # Final free Hindi fallback via edge-tts
    ev = v.get("edge_voice", "hi-IN-MadhurNeural")
    er = v.get("edge_rate", "+6%")
    asyncio.run(_edge_synth(text, out_mp3, ev, er))
    return f"edge-tts({ev})"


def safe_trim_wav(src_mp3: str, dst_wav: str, min_words: int):
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", src_mp3,
        "-af", (
            "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.04,"
            "areverse,"
            "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
            "areverse"
        ),
        "-ar", "44100", "-ac", "1", dst_wav,
    ])
    dur = ffprobe_dur(dst_wav)
    min_exp = max(0.35, min_words * 0.16)
    if dur < min_exp:
        subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-i", src_mp3, "-ar", "44100", "-ac", "1", dst_wav])
        dur = ffprobe_dur(dst_wav)
    return dur


def twos(t: float) -> float:
    return math.floor(t * 12.0 + 1e-6) / 12.0


def render_frame(shot: dict, t: float, dur: float, idx: int) -> str:
    u = min(1.0, t / max(dur, 0.05))
    t_char = t if shot.get("char_ones") else twos(t)
    t_bg = t if shot.get("bg_ones", True) else twos(t)

    back, front = bg.scene(shot["scene"], t_bg, **shot.get("opts", {}))
    body = back
    for c in shot.get("chars", []):
        c = dict(c)
        who = c.pop("who")
        x = c.pop("x")
        y = c.pop("y")
        sc = c.pop("scale", 0.6)
        mv = c.pop("move", "idle")
        to = c.pop("to", None)
        if to:
            u_c = min(1.0, t_char / max(dur, 0.05))
            x += (to[0] - x) * u_c
            y += (to[1] - y) * u_c
        an = c.pop("anim", None)
        kw = {**(play(an, t_char) if an else move(mv, t_char)), **c}
        if kw.get("mouth_") == "talk":
            kw["mouth_"] = ("A", "E", "M", "O", "E", "rest")[int(t_char * 8) % 6]
        body += figure(who, x, y, sc, **kw)
    body += front

    z0, z1, cx, cy = shot.get("cam", (1.0, 1.0, 640, 360))
    k = shot.get("shake", 0) * math.exp(-t * 4.5)
    if shot.get("tilt"):
        body = f'<g transform="rotate({shot["tilt"]} 640 360)">{body}</g>'
        z0 *= 1.15
        z1 *= 1.15
    zoom = z0 + (z1 - z0) * u
    return bg.compose(body, zoom, cx + k * math.sin(t * 90), cy + k * math.cos(t * 70), i=f"ep{idx}")


def fmt_ts(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def write_ass(shots_meta: list[dict], out_path: str):
    # Mandatory rule 7: text height >= 5% of frame height (38 px @ 720p), max 2 lines, above bottom 6%
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,38,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3.5,1.5,2,64,64,54,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    evs = []
    for sm in shots_meta:
        sub = sm.get("sub")
        if sub:
            txt = str(sub).replace("{", "").replace("}", "").replace("\n", "\\N")
            evs.append(f"Dialogue: 1,{fmt_ts(sm['start'])},{fmt_ts(sm['end'] - 0.04)},Cap,,0,0,0,,{txt}")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(evs) + "\n")
    return len(evs)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--episode", required=True)
    p.add_argument("--sfx-dir", default="out/sfx")
    p.add_argument("--out", required=True)
    p.add_argument("--contact-sheet", default="")
    p.add_argument("--run-check", action="store_true")
    args = p.parse_args()

    load_extensions()
    ep = json.load(open(args.episode, "r", encoding="utf-8"))
    shots = ep["shots"]
    voices_cfg = json.load(open(VOICES_PATH, "r", encoding="utf-8"))["voices"]
    api_key = os.environ.get("FISH_AUDIO_API_KEY", "").strip()

    work_audio = os.path.join(os.path.dirname(os.path.abspath(args.out)), "audio_ep")
    os.makedirs(work_audio, exist_ok=True)

    # 1. Generate per-shot multi-character FREE Hindi VO + exact timeline
    t = 0.0
    shots_meta = []
    vo_inputs = []
    vo_parts = []
    sfx_events = []

    for i, sh in enumerate(shots):
        text = (sh.get("say") or "").strip()
        speaker = sh.get("speaker", "red")
        min_dur = float(sh.get("dur", 1.2))
        pad_after = float(sh.get("hold_after", 0.14))

        vo_wav = None
        vo_dur = 0.0
        used = "silent"
        if text:
            mp3_p = os.path.join(work_audio, f"shot_{i:02d}.mp3")
            wav_p = os.path.join(work_audio, f"shot_{i:02d}.wav")
            used = synth_line(text, speaker, mp3_p, voices_cfg, api_key)
            vo_dur = safe_trim_wav(mp3_p, wav_p, len(text.split()))
            vo_wav = wav_p

        shot_dur = max(min_dur, vo_dur + pad_after) if vo_wav else min_dur
        start, end = round(t, 3), round(t + shot_dur, 3)
        print(f"Shot {i+1:2d}/{len(shots)} [{used:26s}] {start:5.2f}->{end:5.2f} ({shot_dur:.2f}s) | {sh['scene']} | {text[:50]}", flush=True)

        if vo_wav:
            idx_a = len(vo_inputs) // 2
            vo_inputs.extend(["-i", vo_wav])
            delay_ms = int(round((start + float(sh.get("vo_delay", 0.03))) * 1000))
            vo_parts.append(f"[{idx_a}:a]adelay={delay_ms}|{delay_ms}[v{idx_a}]")

        if sh.get("sfx"):
            sfx_events.append((sh["sfx"], start + float(sh.get("sfx_delay", 0.02)), float(sh.get("sfx_vol", 0.55))))

        shots_meta.append({
            "index": i, "start": start, "end": end, "dur": shot_dur,
            "sub": sh.get("sub") or text, "shot": sh,
        })
        t = end

    total_dur = round(t, 3)

    # 2. Mix VO + timed Foley SFX -> master_audio.m4a (-14 LUFS)
    all_inputs = list(vo_inputs)
    all_parts = list(vo_parts)
    labels = [f"[v{i}]" for i in range(len(vo_parts))]

    # Subtle room tone bed so silences feel warm & natural
    rt = os.path.join(args.sfx_dir, "room_tone.wav")
    if os.path.exists(rt):
        idx_a = len(all_inputs) // 2
        all_inputs.extend(["-i", rt])
        all_parts.append(f"[{idx_a}:a]aloop=loop=-1:size=2e+06,atrim=0:{total_dur},volume=0.22[rt]")
        labels.append("[rt]")

    for fname, ts, vol in sfx_events:
        fp = os.path.join(args.sfx_dir, fname)
        if not os.path.exists(fp):
            continue
        idx_a = len(all_inputs) // 2
        all_inputs.extend(["-i", fp])
        d_ms = max(0, int(round(ts * 1000)))
        all_parts.append(f"[{idx_a}:a]adelay={d_ms}|{d_ms},volume={vol}[s{idx_a}]")
        labels.append(f"[s{idx_a}]")

    master_m4a = os.path.join(work_audio, "master_audio.m4a")
    fc = ";".join(all_parts) + f";{''.join(labels)}amix=inputs={len(labels)}:normalize=0,apad=whole_dur={total_dur},loudnorm=I=-14:TP=-1.5:LRA=11[out]"
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", *all_inputs,
        "-filter_complex", fc, "-map", "[out]",
        "-t", str(total_dur), "-c:a", "aac", "-b:a", "192k", "-ar", "44100", master_m4a,
    ])
    print(f"[AUDIO] Master mix ready ({total_dur:.2f}s) -> {master_m4a}", flush=True)

    # 3. Render frames (ones for ambient/camera/chull scenes, twos for character poses!)
    from playwright.sync_api import sync_playwright
    tmp_vid = args.out + ".raw.mp4"
    ass_path = args.out + ".ass"
    n_subs = write_ass(shots_meta, ass_path)

    total_frames = sum(max(1, round(sm["dur"] * 24)) for sm in shots_meta)
    print(f"[VIDEO] Rendering {len(shots_meta)} shots ({total_frames} frames, {total_frames/24:.1f}s)...", flush=True)
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1280, "height": 720})
        ff = subprocess.Popen(
            ["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-framerate", "24", "-i", "-",
             "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", tmp_vid],
            stdin=subprocess.PIPE,
        )
        g_idx = 0
        for sm in shots_meta:
            sh = sm["shot"]
            dur = sm["dur"]
            nf = max(1, round(dur * 24))
            on_ones = bool(sh.get("ones", True))
            png = None
            for fi in range(nf):
                if on_ones or fi % 2 == 0 or png is None:
                    load(pg, render_frame(sh, fi / 24.0, dur, g_idx))
                    png = pg.screenshot()
                ff.stdin.write(png)
                g_idx += 1
        ff.stdin.close()
        rc = ff.wait()
        br.close()
        if rc != 0:
            raise SystemExit(f"ffmpeg failed ({rc})")

    # 4. Burn Hinglish ASS subs + mux master audio -> final MP4
    vf = ["-vf", f"ass={ass_path}"] if n_subs else []
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-i", tmp_vid, "-i", master_m4a,
        *vf,
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
        args.out,
    ])
    os.remove(tmp_vid)
    if os.path.exists(ass_path):
        os.remove(ass_path)
    print(f"[DONE] {args.out} ({os.path.getsize(args.out):,} bytes)", flush=True)

    # 5. Contact sheet
    if args.contact_sheet:
        sfps = max(16.0 / max(total_dur, 1.0), 0.2)
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-i", args.out,
            "-vf", f"fps={sfps:.4f},scale=320:-1,tile=4x4:margin=4:padding=4:color=0x111111",
            "-frames:v", "1", "-q:v", "2", args.contact_sheet,
        ])
        print(f"[SHEET] {args.contact_sheet}", flush=True)

    # 6. QA check.py
    if args.run_check and os.path.isfile(CHECK_PY):
        print("\n=== TOON MOTION DIRECTION QA (check.py) ===", flush=True)
        subprocess.run([sys.executable, CHECK_PY, args.out], check=False)


if __name__ == "__main__":
    main()
