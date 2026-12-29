#!/usr/bin/env python3
"""Build a viral, BEAT-SYNCED, ZERO-TEXT-CLIP Peak-Male vertical edit (1080x1920, 30fps).

v3 Upgrades:
  - STRICT clean-clip filter (`--clean-only` ON by default): automatically skips any clip
    flagged with burned-in captions/subtitles (`has_text == True`) or white flash artifacts.
  - TRUE beat-sync editing via `beat_sync.py` (librosa BPM + onset + energy-drop detection):
      * build phase  : atmospheric slower cuts, moody low/mid-motion clips
      * DROP HIT     : exact cut slammed on the beat drop + white flash + zoom punch!
      * climax phase : fast beat-locked cuts matched with high-motion clips!
  - Viral/latest sound support via GitHub Release `revangerx-sounds` (`--audio-mode release_sound`),
    plus `custom_url`, `vault_random`, `fish_free` (STRICT FREE-ONLY), and `silent`.
  - Clean text overlay modes (`--quote-mode`):
      * hook_only (default): shows crisp hook during the build-up ONLY, disappears right on the drop!
      * none               : 100% pure visual edit with zero overlay text
      * full               : persistent quote overlay
  - Optional muted IG export (`--export-muted-copy`) so you can attach native Instagram Trending Audio
    inside the IG app with frame-accurate beat drops & zero copyright risk!
"""
import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import beat_sync  # noqa: E402

AUDIO_EXTS = {".mp3", ".m4a", ".wav", ".aac", ".ogg", ".opus", ".flac"}


def run(cmd: List[str], check: bool = True, capture: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=check, capture_output=capture, text=True)


def probe_duration(path: Path) -> float:
    res = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ], check=False)
    try:
        return max(0.0, float((res.stdout or "0").strip()))
    except Exception:
        return 0.0


def load_font(size: int, bold: bool = True) -> ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ] if bold else [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> List[str]:
    words = text.split()
    lines: List[str] = []
    cur = ""
    for w in words:
        test = f"{cur} {w}".strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if (bbox[2] - bbox[0]) <= max_width or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_overlay_png(out_png: Path, hook: str, line: str, brand: str, mood: str, quote_mode: str) -> None:
    W, H = 1080, 1920
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    if brand.strip():
        for y in range(0, 220):
            t = max(0.0, 1.0 - (y / 220.0))
            draw.line([(0, y), (W, y)], fill=(6, 6, 10, int(105 * (t ** 1.5))))
        brand_font = load_font(30, bold=True)
        bb = draw.textbbox((0, 0), brand.upper(), font=brand_font)
        draw.text(((W - (bb[2] - bb[0])) // 2, 100), brand.upper(), fill=(245, 200, 75, 220), font=brand_font)

    if quote_mode != "none" and (hook.strip() or line.strip()):
        for y in range(int(H * 0.64), H):
            t = max(0.0, (y - H * 0.64) / (H * 0.36))
            draw.line([(0, y), (W, y)], fill=(6, 6, 10, int(min(175, 180 * (t ** 1.45)))))

        hook_font = load_font(74, bold=True)
        line_font = load_font(38, bold=True)
        hook_lines = wrap_text(draw, hook.upper(), hook_font, W - 140) if hook.strip() else []
        sub_lines = wrap_text(draw, line.upper(), line_font, W - 170) if line.strip() else []

        total_h = len(hook_lines) * 86 + (28 if sub_lines else 0) + len(sub_lines) * 50
        y = int(H * 0.72) - total_h // 2

        bar_w = 110
        draw.rectangle([(W - bar_w) // 2, y - 24, (W + bar_w) // 2, y - 18], fill=(245, 200, 75, 255))
        for hl in hook_lines:
            hb = draw.textbbox((0, 0), hl, font=hook_font)
            hx = (W - (hb[2] - hb[0])) // 2
            draw.text((hx + 4, y + 4), hl, fill=(0, 0, 0, 225), font=hook_font)
            draw.text((hx, y), hl, fill=(255, 255, 255, 255), font=hook_font)
            y += 86
        if sub_lines:
            y += 14
            for sl in sub_lines:
                sb = draw.textbbox((0, 0), sl, font=line_font)
                sx = (W - (sb[2] - sb[0])) // 2
                draw.text((sx + 3, y + 3), sl, fill=(0, 0, 0, 210), font=line_font)
                draw.text((sx, y), sl, fill=(245, 200, 75, 255), font=line_font)
                y += 50

    img.save(out_png)


def render_brand_only_png(out_png: Path, brand: str) -> None:
    render_overlay_png(out_png, "", "", brand, "", quote_mode="none")


def download_release_sound(tag: str, repo: str, sound_name: str, out_dir: Path) -> Optional[Tuple[Path, str]]:
    """Download latest (or named) viral sound file from a GitHub Release."""
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run(["gh", "release", "view", tag, "--repo", repo, "--json", "assets"], check=False)
    if res.returncode != 0 or not res.stdout.strip():
        print(f"WARN: release '{tag}' not found or empty.", flush=True)
        return None
    try:
        assets = json.loads(res.stdout).get("assets", [])
    except Exception:
        return None
    audio_assets = [a for a in assets if Path(a.get("name", "")).suffix.lower() in AUDIO_EXTS]
    if not audio_assets:
        print(f"WARN: no audio assets inside release '{tag}'.", flush=True)
        return None

    chosen = None
    want = sound_name.strip().lower()
    if want and want != "latest":
        chosen = next((a for a in audio_assets if want in a["name"].lower()), None)
    if not chosen:
        # Pick newest uploaded sound by updatedAt/createdAt
        audio_assets.sort(key=lambda a: a.get("updatedAt") or a.get("createdAt") or "", reverse=True)
        chosen = audio_assets[0]

    name = chosen["name"]
    print(f"Downloading viral sound from '{tag}': {name}", flush=True)
    dl = run(["gh", "release", "download", tag, "--repo", repo, "--pattern", name, "--dir", str(out_dir), "--clobber"], check=False)
    p = out_dir / name
    if dl.returncode != 0 or not p.exists():
        print(f"WARN: failed to download {name}: {dl.stderr or dl.stdout}", flush=True)
        return None
    return p, f"release_sound:{name}"


def generate_rhythmic_beat(out_wav: Path, duration: float, bpm: float = 124.0) -> None:
    """Copyright-free dark phonk-style pulsing sub-bass + kick bed at exact BPM."""
    period = 60.0 / bpm
    expr = (
        f"0.42*sin(2*PI*55*t)*exp(-4.5*mod(t\\,{period:.4f}))"
        f"+0.24*sin(2*PI*110*t)*exp(-14*mod(t\\,{period:.4f}))"
        f"+0.10*sin(2*PI*41.2*t)*(0.55+0.45*sin(2*PI*{bpm/240:.4f}*t))"
    )
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", f"aevalsrc={expr}:s=44100:d={duration:.2f}",
        "-af", "lowpass=f=280,alimiter=limit=0.85",
        str(out_wav),
    ])


def resolve_audio(
    mode: str,
    vault_dir: Path,
    mood: str,
    target_dur: float,
    work_dir: Path,
    sound_release_tag: str,
    repo: str,
    sound_name: str,
    custom_url: str,
    script_text: str,
    hook: str,
    line: str,
    rng: random.Random,
) -> Tuple[Path, str, float]:
    """Return (master_audio_m4a, label, actual_audio_duration)."""
    final_a = work_dir / "master_audio.m4a"
    raw_a = work_dir / "raw_audio.bin"

    def finalize_music(src_path: Path, label: str) -> Tuple[Path, str, float]:
        sdur = probe_duration(src_path)
        use_dur = target_dur if target_dur > 0 else min(max(sdur, 10.0), 30.0)
        loop_args = ["-stream_loop", "-1"] if (sdur > 0 and sdur < use_dur - 0.5) else []
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            *loop_args, "-i", str(src_path), "-t", f"{use_dur:.2f}",
            "-af", f"afade=t=in:st=0:d=0.15,afade=t=out:st={max(0.5, use_dur-0.75):.2f}:d=0.75,loudnorm=I=-14:TP=-1.5:LRA=11",
            "-ar", "44100", "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(final_a),
        ])
        return final_a, label, probe_duration(final_a)

    if mode == "release_sound":
        got = download_release_sound(sound_release_tag, repo, sound_name, work_dir)
        if got:
            return finalize_music(got[0], got[1])
        print("Falling back from release_sound -> vault_random.", flush=True)
        mode = "vault_random"

    if mode == "custom_url" and custom_url.strip():
        print(f"Downloading custom viral audio URL: {custom_url}", flush=True)
        req = urllib.request.Request(custom_url.strip(), headers={"User-Agent": "revangerx-factory/2.0"})
        with urllib.request.urlopen(req, timeout=120) as r, open(raw_a, "wb") as f:
            f.write(r.read())
        return finalize_music(raw_a, "custom_url")

    if mode == "vault_random":
        acat = vault_dir / "audio_catalog.json"
        tracks = json.loads(acat.read_text(encoding="utf-8")).get("tracks", []) if acat.exists() else []
        if tracks:
            if mood != "mixed":
                mt = [t for t in tracks if t.get("category_hint") == mood]
                if mt:
                    tracks = mt
            chosen = rng.choice(tracks)
            src_a = vault_dir / chosen["file"]
            if src_a.exists():
                print(f"Using vault audio: {chosen['track_id']} (bpm={chosen.get('bpm', '?')})", flush=True)
                return finalize_music(src_a, f"vault:{chosen['track_id']}")
        print("No vault audio available -> falling back to fish_free.", flush=True)
        mode = "fish_free"

    use_dur = target_dur if target_dur > 0 else 18.0
    if mode == "fish_free":
        text = script_text.strip() or f"{hook}. {line}"
        lines_json = work_dir / "lines.json"
        lines_json.write_text(json.dumps([text]), encoding="utf-8")
        fish_script = Path(__file__).resolve().parent / "fish_tts.py"
        vo_mp3 = work_dir / "vo.mp3"
        print("Generating FREE-ONLY narration (s3-pro-free -> s2.1-pro-free -> edge-tts)...", flush=True)
        res = run([
            sys.executable, str(fish_script),
            "--lines", str(lines_json), "--out", str(vo_mp3),
            "--model", "s3-pro-free", "--fallback-free",
        ], check=False)
        if res.returncode == 0 and vo_mp3.exists() and vo_mp3.stat().st_size > 2000:
            bed = work_dir / "beat_bed.wav"
            generate_rhythmic_beat(bed, use_dur, bpm=124.0)
            vo_dur = probe_duration(vo_mp3)
            run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(vo_mp3), "-i", str(bed),
                "-filter_complex",
                "[0:a]aresample=44100,adelay=300:all=1,volume=1.3,apad[vo];"
                "[1:a]volume=0.55[bg];"
                f"[vo][bg]amix=inputs=2:duration=shortest,atrim=0:{use_dur:.2f},"
                f"afade=t=in:st=0:d=0.15,afade=t=out:st={max(0.5, use_dur-0.75):.2f}:d=0.75,"
                "loudnorm=I=-14:TP=-1.5:LRA=11[aout]",
                "-map", "[aout]", "-ar", "44100", "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(final_a),
            ])
            return final_a, f"fish_free(vo={vo_dur:.1f}s)+beat124", probe_duration(final_a)

    bed = work_dir / "beat_bed.wav"
    generate_rhythmic_beat(bed, use_dur, bpm=124.0)
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(bed), "-t", f"{use_dur:.2f}",
        "-af", f"afade=t=in:st=0:d=0.2,afade=t=out:st={max(0.5, use_dur-0.75):.2f}:d=0.75,loudnorm=I=-14:TP=-1.5:LRA=11",
        "-ar", "44100", "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(final_a),
    ])
    return final_a, "rhythmic_beat_124bpm", probe_duration(final_a)


def pick_quote(quotes_path: Path, mood: str, quote_text: str, history: Dict, rng: random.Random) -> Tuple[str, str]:
    if quote_text.strip():
        parts = re.split(r"\s*\|\s*|\n+", quote_text.strip(), maxsplit=1)
        return parts[0].strip(), parts[1].strip() if len(parts) > 1 else ""
    if quotes_path.exists():
        data = json.loads(quotes_path.read_text(encoding="utf-8"))
        items = data.get("quotes", [])
        if mood != "mixed":
            m_items = [q for q in items if q.get("mood") == mood]
            if m_items:
                items = m_items
        used_q = set(history.get("quotes", []))
        fresh = [q for q in items if q["id"] not in used_q]
        choice = rng.choice(fresh if fresh else items)
        history.setdefault("quotes", []).append(choice["id"])
        return choice["hook"], choice["line"]
    return "DISCIPLINE WINS", "NO EXCUSES. JUST WORK."


def filter_clean_pool(catalog: Dict, mood: str, history: Dict, clean_only: bool) -> List[Dict]:
    all_clips = catalog.get("clips", [])
    bl = set(history.get("blacklist", []))
    pool = [c for c in all_clips if c["clip_id"] not in bl]

    if clean_only:
        clean_pool = [c for c in pool if not c.get("has_text", False) and c.get("white_ratio", 0.0) <= 0.30]
        print(f"Clean zero-text pool: {len(clean_pool)}/{len(pool)} clips", flush=True)
        if not clean_pool:
            raise SystemExit(
                "ERROR: 0 clean zero-text clips found in vault! "
                "Upload clean/raw footage or run mode=fetch_open (add PEXELS_API_KEY / PIXABAY_API_KEY for HD text-free vertical clips)."
            )
        pool = clean_pool

    if mood != "mixed":
        mpool = [c for c in pool if c.get("mood") == mood]
        if len(mpool) >= 2:
            pool = mpool
    return pool


def assign_clips_to_slots(pool: List[Dict], slots: List[Dict], history: Dict, rng: random.Random) -> List[Dict]:
    """Match clip motion energy to beat slot phase (build = moody/calm, drop/climax = high motion)."""
    uses = history.get("clip_uses", {})
    low_e = sorted(pool, key=lambda c: (c.get("motion_energy", 20.0) + uses.get(c["clip_id"], 0) * 18 + rng.uniform(-8, 8)))
    high_e = sorted(pool, key=lambda c: (c.get("motion_energy", 20.0) + c.get("quality_score", 50) * 0.25 - uses.get(c["clip_id"], 0) * 18 + rng.uniform(-8, 8)), reverse=True)

    picked: List[Dict] = []
    used_recent_ids = set()
    used_sources = set()

    for s in slots:
        candidates = low_e if s["phase"] == "build" else high_e
        chosen = None
        # Pass 1: fresh clip from distinct source file
        for c in candidates:
            if c["clip_id"] not in used_recent_ids and c["source_file"] not in used_sources:
                chosen = c
                break
        # Pass 2: fresh clip even if same source
        if not chosen:
            for c in candidates:
                if c["clip_id"] not in used_recent_ids:
                    chosen = c
                    break
        # Pass 3: avoid immediately repeating previous clip
        if not chosen:
            prev_id = picked[-1]["clip_id"] if picked else None
            alt = [c for c in candidates if c["clip_id"] != prev_id] or candidates
            chosen = rng.choice(alt)
        picked.append(chosen)
        used_recent_ids.add(chosen["clip_id"])
        used_sources.add(chosen["source_file"])
    return picked


def build_contact_sheet(video_path: Path, slots: List[Dict], out_jpg: Path, max_frames: int = 8) -> None:
    dur = probe_duration(video_path)
    if dur <= 0.5:
        return
    cols, rows = 4, 2
    tw, th = 270, 480
    pad = 10
    canvas = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad) + pad), (12, 12, 16))
    draw = ImageDraw.Draw(canvas)
    font = load_font(15, bold=True)

    # Pick representative frames including the exact DROP!
    picks: List[Tuple[float, str]] = []
    if slots:
        step = max(1, len(slots) / float(max_frames))
        chosen_slots = []
        for i in range(min(max_frames, len(slots))):
            chosen_slots.append(slots[min(len(slots) - 1, int(i * step))])
        # Guarantee drop slot is included
        drop_slot = next((s for s in slots if s.get("is_drop")), None)
        if drop_slot and drop_slot not in chosen_slots:
            chosen_slots[min(2, len(chosen_slots) - 1)] = drop_slot
        for s in chosen_slots[:max_frames]:
            t = min(dur - 0.1, s["start_s"] + min(0.18, s["duration_s"] * 0.45))
            picks.append((t, f"{s['phase'].upper()} {s['start_s']:.2f}s"))
    else:
        for i in range(max_frames):
            t = (dur * (i + 0.5)) / max_frames
            picks.append((t, f"{t:.2f}s"))

    for i, (t, lbl) in enumerate(picks):
        tmp = out_jpg.parent / f".cs_{i}.jpg"
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{max(0.0, t):.2f}", "-i", str(video_path),
            "-frames:v", "1", "-vf", f"scale={tw}:{th}", str(tmp),
        ], check=False)
        if tmp.exists():
            im = Image.open(tmp).convert("RGB")
            r, c = divmod(i, cols)
            x, y = pad + c * (tw + pad), pad + r * (th + pad)
            canvas.paste(im, (x, y))
            bg = (210, 145, 20) if "DROP" in lbl else (18, 18, 24)
            draw.rectangle([x + 6, y + 6, x + 150, y + 30], fill=bg)
            draw.text((x + 12, y + 9), lbl, fill=(255, 255, 255), font=font)
            tmp.unlink(missing_ok=True)
    canvas.save(out_jpg, quality=88)


def main() -> None:
    ap = argparse.ArgumentParser(description="Build beat-synced, zero-text-clip RevangerX edit")
    ap.add_argument("--vault-dir", default="vault")
    ap.add_argument("--quotes", default="quotes/peak_male_quotes.json")
    ap.add_argument("--history", default="out/used_history.json")
    ap.add_argument("--mood", default="mixed")
    ap.add_argument("--format", default="short", choices=("short", "full"))
    ap.add_argument("--clip-count", type=int, default=0, help="0 = auto from beat map")
    ap.add_argument("--target-duration", type=float, default=0.0, help="0 = auto (18s short, 45s full)")
    ap.add_argument("--audio-mode", default="release_sound", choices=("release_sound", "custom_url", "vault_random", "fish_free", "silent"))
    ap.add_argument("--sound-release-tag", default="revangerx-sounds")
    ap.add_argument("--sound-name", default="latest")
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    ap.add_argument("--custom-audio-url", default="")
    ap.add_argument("--script-text", default="")
    ap.add_argument("--quote-text", default="")
    ap.add_argument("--quote-mode", default="hook_only", choices=("hook_only", "none", "full"))
    ap.add_argument("--brand", default="@REVANGERX")
    ap.add_argument("--clean-only", default="true")
    ap.add_argument("--beat-sync", default="true")
    ap.add_argument("--export-muted-copy", default="true")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="out/final_edit.mp4")
    ap.add_argument("--contact-sheet", default="out/contact_sheet.jpg")
    args = ap.parse_args()

    clean_only = str(args.clean_only).lower() != "false"
    do_beat_sync = str(args.beat_sync).lower() != "false"
    export_muted = str(args.export_muted_copy).lower() != "false"

    rng = random.Random(args.seed if args.seed else None)
    vault_dir = Path(args.vault_dir)
    catalog = json.loads((vault_dir / "catalog.json").read_text(encoding="utf-8"))

    hist_path = Path(args.history)
    history: Dict = {"combos": [], "clip_uses": {}, "quotes": [], "blacklist": []}
    if hist_path.exists():
        try:
            history = json.loads(hist_path.read_text(encoding="utf-8"))
        except Exception:
            pass

    pool = filter_clean_pool(catalog, args.mood, history, clean_only)
    target_dur = args.target_duration if args.target_duration > 0 else (18.0 if args.format == "short" else 45.0)
    hook, line = pick_quote(Path(args.quotes), args.mood, args.quote_text, history, rng)

    out_mp4 = Path(args.out)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    work = out_mp4.parent / "_rvx_work"
    work.mkdir(parents=True, exist_ok=True)

    # 1. Resolve audio FIRST so edits sync to its REAL beats & drop!
    audio_path, audio_label, actual_audio_dur = resolve_audio(
        args.audio_mode, vault_dir, args.mood, target_dur, work,
        args.sound_release_tag, args.repo, args.sound_name,
        args.custom_audio_url, args.script_text, hook, line, rng,
    )
    final_dur = min(target_dur, actual_audio_dur) if actual_audio_dur > 1.5 else target_dur

    # 2. Analyze beats & drop!
    if do_beat_sync:
        analysis = beat_sync.analyze_audio(audio_path, max_duration=final_dur)
        slots = beat_sync.build_cut_plan(analysis, final_dur, max_cuts=args.clip_count)
        print(
            f"BEAT-SYNC ({analysis['engine']}): BPM={analysis['bpm']} | DROP={analysis['drop_s']}s | {len(slots)} beat-locked cuts",
            flush=True,
        )
    else:
        n = args.clip_count if args.clip_count > 0 else max(4, int(final_dur / 3.0))
        seg_d = final_dur / n
        analysis = {"bpm": 0.0, "drop_s": round(final_dur * 0.3, 3), "engine": "uniform"}
        slots = [
            {"slot": i, "start_s": round(i * seg_d, 3), "end_s": round((i + 1) * seg_d, 3), "duration_s": round(seg_d, 3), "phase": "climax" if i >= n // 2 else "build", "is_drop": i == n // 2, "energy": 0.7}
            for i in range(n)
        ]

    picked = assign_clips_to_slots(pool, slots, history, rng)
    drop_s = float(analysis.get("drop_s") or final_dur * 0.3)

    # 3. Render each beat-locked segment with phase-reactive grading & impact punch
    seg_paths: List[Path] = []
    for i, (slot, c) in enumerate(zip(slots, picked)):
        src = vault_dir / c["file"]
        seg_out = work / f"seg_{i:02d}.mp4"
        seg_dur = float(slot["duration_s"])
        src_dur = max(0.4, float(c.get("duration_s", probe_duration(src))))

        if slot["phase"] == "build":
            slow_factor = 1.18
            sc_w, sc_h = 1080, 1920
            flash = "fade=t=in:st=0:d=0.08:color=black," if i == 0 else "fade=t=in:st=0:d=0.04:color=white,"
            sat, bright = 0.62, -0.06
        elif slot["is_drop"]:
            slow_factor = 1.0
            sc_w, sc_h = 1188, 2112  # punch-in impact!
            flash = "fade=t=in:st=0:d=0.11:color=white,"
            sat, bright = 0.85, -0.02
        else:
            slow_factor = 1.0
            sc_w, sc_h = (1145, 2036) if (i % 2 == 1) else (1080, 1920)
            flash = "fade=t=in:st=0:d=0.05:color=white,"
            sat, bright = 0.76, -0.04

        vf = (
            f"setpts={slow_factor}*PTS,"
            f"scale={sc_w}:{sc_h}:force_original_aspect_ratio=increase,"
            f"crop=1080:1920,"
            f"eq=contrast=1.24:brightness={bright}:saturation={sat},"
            f"unsharp=5:5:0.75:5:5:0.0,"
            f"vignette=PI/4.5,"
            f"noise=alls=4:allf=t+u,"
            f"{flash}"
            f"setsar=1,fps=30"
        )
        loop_args = ["-stream_loop", "-1"] if (src_dur * slow_factor) < seg_dur + 0.1 else []
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            *loop_args, "-i", str(src),
            "-t", f"{seg_dur:.3f}", "-an", "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", str(seg_out),
        ])
        seg_paths.append(seg_out)

    concat_txt = work / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in seg_paths), encoding="utf-8")
    joined_v = work / "joined.mp4"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(joined_v)])

    # 4. Composite clean overlay (hook disappears right at the drop in `hook_only` mode!)
    hook_png = work / "overlay_hook.png"
    brand_png = work / "overlay_brand.png"
    render_overlay_png(hook_png, hook, line, args.brand, args.mood, args.quote_mode)
    render_brand_only_png(brand_png, args.brand)

    hook_end = round(max(1.8, min(drop_s, 3.6)), 2)
    if args.quote_mode == "hook_only":
        fc = (
            f"[0:v][2:v]overlay=0:0[vb];"
            f"[vb][1:v]overlay=0:0:enable='lt(t,{hook_end})',"
            f"fade=t=out:st={max(0.5, final_dur-0.45):.2f}:d=0.45[vout]"
        )
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(joined_v), "-i", str(hook_png), "-i", str(brand_png), "-i", str(audio_path),
            "-filter_complex", fc,
            "-map", "[vout]", "-map", "3:a", "-t", f"{final_dur:.2f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", str(out_mp4),
        ])
    else:
        fc = f"[0:v][1:v]overlay=0:0,fade=t=out:st={max(0.5, final_dur-0.45):.2f}:d=0.45[vout]"
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(joined_v), "-i", str(hook_png), "-i", str(audio_path),
            "-filter_complex", fc,
            "-map", "[vout]", "-map", "2:a", "-t", f"{final_dur:.2f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", str(out_mp4),
        ])

    if export_muted:
        muted_mp4 = out_mp4.parent / "final_edit_muted_for_ig.mp4"
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(out_mp4), "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-map", "0:v", "-map", "1:a", "-shortest",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart",
            str(muted_mp4),
        ])
        print(f"MUTED IG COPY: {muted_mp4}", flush=True)

    actual_dur = probe_duration(out_mp4)
    print(f"RENDERED: {out_mp4} ({out_mp4.stat().st_size / (1024*1024):.2f} MB, {actual_dur:.2f}s, audio={audio_label}, BPM={analysis['bpm']}, DROP={drop_s}s)", flush=True)

    if args.contact_sheet:
        build_contact_sheet(out_mp4, slots, Path(args.contact_sheet))
        print(f"CONTACT SHEET: {args.contact_sheet}", flush=True)

    combo_sig = "|".join(c["clip_id"] for c in picked)
    history.setdefault("combos", []).append(combo_sig)
    for c in picked:
        history.setdefault("clip_uses", {})[c["clip_id"]] = history["clip_uses"].get(c["clip_id"], 0) + 1
    hist_path.parent.mkdir(parents=True, exist_ok=True)
    hist_path.write_text(json.dumps(history, indent=2), encoding="utf-8")

    (out_mp4.parent / "beat_map.json").write_text(json.dumps({"analysis": analysis, "slots": slots}, indent=2), encoding="utf-8")
    meta = {
        "brand": args.brand,
        "format": args.format,
        "mood": args.mood,
        "clean_only": clean_only,
        "beat_sync": do_beat_sync,
        "bpm": analysis["bpm"],
        "drop_s": drop_s,
        "cuts_count": len(slots),
        "quote_mode": args.quote_mode,
        "duration_s": round(actual_dur, 2),
        "audio_mode": args.audio_mode,
        "audio_source": audio_label,
        "hook": hook if args.quote_mode != "none" else "",
        "line": line if args.quote_mode != "none" else "",
        "clips_used": [
            {"slot": s["slot"], "phase": s["phase"], "dur_s": s["duration_s"], "clip_id": c["clip_id"], "has_text": c.get("has_text", False), "source_file": c["source_file"]}
            for s, c in zip(slots, picked)
        ],
    }
    (out_mp4.parent / "edit_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
