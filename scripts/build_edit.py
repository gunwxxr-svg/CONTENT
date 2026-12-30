#!/usr/bin/env python3
"""Build a DNA-DRIVEN, BEAT-SYNCED, ZERO-TEXT-CLIP viral vertical edit (v4).

v4 Upgrades (learned directly from real viral edits in RevengerX.zip):
  - Loads `style_dna.json` (overall or matching mood profile: dark_aura / gym_lifting / discipline_mindset).
  - Real learned cut pacing (p25/median/p75 durations, zero 4.7s dead outro holds!).
  - Smooth CapCut/AE-style kinetic motion on EVERY shot:
      * Ease-out zoom whip-in (starts 1.18x zoomed and snaps smoothly to 1.00x on beat hits!)
      * Alternate subtle zoom push-in during build-up (no static slideshow frames!)
      * Decayed micro camera-shake right on the DROP hit!
  - Real learned transition mix (exact % hard_cut / white_flash / black_dip with learned flash length!).
  - Real learned color grade (`colorbalance` RGB gains, contrast, brightness, saturation from DNA histogram!).
  - Strict clean-only OCR gate (`--clean-only true`) + `revangerx-sounds` viral audio + muted IG copy!
"""
import argparse
import json
import os
import random
import re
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
    lines, cur = [], ""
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


def render_overlay_png(out_png: Path, hook: str, line: str, brand: str, quote_mode: str) -> None:
    """Clean, minimal viral Reels typography (zero clunky yellow bars!)."""
    W, H = 1080, 1920
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    if brand.strip():
        bfont = load_font(24, bold=True)
        txt = brand.upper()
        bb = draw.textbbox((0, 0), txt, font=bfont)
        bx = (W - (bb[2] - bb[0])) // 2
        draw.text((bx + 2, 118), txt, fill=(0, 0, 0, 160), font=bfont)
        draw.text((bx, 116), txt, fill=(255, 255, 255, 165), font=bfont)

    if quote_mode != "none" and (hook.strip() or line.strip()):
        hook_font = load_font(68, bold=True)
        sub_font = load_font(32, bold=True)
        hl_list = wrap_text(draw, hook.upper(), hook_font, W - 150) if hook.strip() else []
        sl_list = wrap_text(draw, line.upper(), sub_font, W - 200) if line.strip() else []

        total_h = len(hl_list) * 80 + (18 if sl_list else 0) + len(sl_list) * 42
        y = int(H * 0.50) - total_h // 2

        for hl in hl_list:
            hb = draw.textbbox((0, 0), hl, font=hook_font)
            hx = (W - (hb[2] - hb[0])) // 2
            # Clean crisp outer shadow for instant readability on bright or dark clips
            for ox, oy in ((-3, 3), (3, 3), (0, 5), (0, -2)):
                draw.text((hx + ox, y + oy), hl, fill=(0, 0, 0, 210), font=hook_font)
            draw.text((hx, y), hl, fill=(255, 255, 255, 248), font=hook_font)
            y += 80
        if sl_list:
            y += 14
            for sl in sl_list:
                sb = draw.textbbox((0, 0), sl, font=sub_font)
                sx = (W - (sb[2] - sb[0])) // 2
                draw.text((sx + 2, y + 2), sl, fill=(0, 0, 0, 210), font=sub_font)
                draw.text((sx, y), sl, fill=(230, 232, 238, 235), font=sub_font)
                y += 42

    img.save(out_png)


def render_brand_only_png(out_png: Path, brand: str) -> None:
    render_overlay_png(out_png, "", "", brand, quote_mode="none")


def load_style_profile(dna_path: Path, mood: str) -> Tuple[Optional[Dict], str]:
    if not dna_path.exists():
        return None, "default_no_dna"
    try:
        dna = json.loads(dna_path.read_text(encoding="utf-8"))
    except Exception:
        return None, "default_bad_dna"
    if mood != "mixed":
        prof = dna.get("by_mood", {}).get(mood)
        if prof and prof.get("samples", 0) >= 2:
            return prof, f"dna:{mood}(n={prof['samples']})"
    ov = dna.get("overall")
    if ov:
        return ov, f"dna:overall(n={ov.get('samples', 0)})"
    return None, "default_no_dna"


def build_color_filter(style_profile: Optional[Dict], phase: str) -> str:
    """Translate learned color DNA histogram into exact ffmpeg grading filters."""
    if not style_profile:
        sat = 0.65 if phase == "build" else (0.85 if phase == "drop" else 0.72)
        return f"eq=contrast=1.22:brightness=-0.04:saturation={sat:.2f}"

    cg = style_profile.get("color_grade", {})
    mid = float(cg.get("mid_p50", 65.0))
    cstd = float(cg.get("contrast_std", 52.0))
    sat_m = float(cg.get("sat_mean", 55.0))
    rg = float(cg.get("r_gain", 1.0))
    gg = float(cg.get("g_gain", 1.0))
    bg = float(cg.get("b_gain", 1.0))

    # Map real viral stats safely into ffmpeg eq + colorbalance ranges
    contrast = max(1.08, min(1.38, 1.05 + (cstd - 40.0) / 140.0))
    bright = max(-0.08, min(0.03, (mid - 88.0) / 520.0))
    sat = max(0.32, min(1.12, sat_m / 95.0))
    if phase == "build":
        sat *= 0.86
        bright -= 0.02
    elif phase == "drop":
        contrast = min(1.42, contrast + 0.06)
        sat = min(1.18, sat * 1.12)

    # Subtle RGB midtone tint derived directly from reference edits
    rm = max(-0.18, min(0.18, (rg - 1.0) * 0.65))
    gm = max(-0.18, min(0.18, (gg - 1.0) * 0.65))
    bm = max(-0.18, min(0.18, (bg - 1.0) * 0.65))
    return (
        f"eq=contrast={contrast:.2f}:brightness={bright:.3f}:saturation={sat:.2f},"
        f"colorbalance=rm={rm:.3f}:gm={gm:.3f}:bm={bm:.3f}"
    )


def choose_transition(style_profile: Optional[Dict], slot: Dict, slot_idx: int, rng: random.Random) -> str:
    """Apply exact learned transition mix (white_flash / black_dip / hard_cut)."""
    if slot_idx == 0:
        return "fade=t=in:st=0:d=0.10:color=black,"
    if slot["is_drop"]:
        flash_fr = 3.0
        if style_profile:
            flash_fr = max(2.0, min(5.0, float(style_profile.get("transitions", {}).get("flash_duration_frames", 3.0))))
        return f"fade=t=in:st=0:d={flash_fr/30.0:.3f}:color=white,"

    if style_profile:
        tr = style_profile.get("transitions", {})
        wf = float(tr.get("white_flash", 0.22))
        bd = float(tr.get("black_dip", 0.12))
        ffr = max(1.5, min(4.0, float(tr.get("flash_duration_frames", 2.5))))
    else:
        wf, bd, ffr = 0.24, 0.12, 2.5

    r = rng.random()
    if r < wf:
        return f"fade=t=in:st=0:d={ffr/30.0:.3f}:color=white,"
    if r < wf + bd:
        return f"fade=t=in:st=0:d=0.07:color=black,"
    return ""


def download_release_sound(tag: str, repo: str, sound_name: str, out_dir: Path) -> Optional[Tuple[Path, str]]:
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run(["gh", "release", "view", tag, "--repo", repo, "--json", "assets"], check=False)
    if res.returncode != 0 or not res.stdout.strip():
        return None
    try:
        assets = json.loads(res.stdout).get("assets", [])
    except Exception:
        return None
    audio_assets = [a for a in assets if Path(a.get("name", "")).suffix.lower() in AUDIO_EXTS]
    if not audio_assets:
        return None
    chosen = None
    want = sound_name.strip().lower()
    if want and want != "latest":
        chosen = next((a for a in audio_assets if want in a["name"].lower()), None)
    if not chosen:
        audio_assets.sort(key=lambda a: a.get("updatedAt") or a.get("createdAt") or "", reverse=True)
        chosen = audio_assets[0]
    name = chosen["name"]
    dl = run(["gh", "release", "download", tag, "--repo", repo, "--pattern", name, "--dir", str(out_dir), "--clobber"], check=False)
    p = out_dir / name
    return (p, f"release_sound:{name}") if (dl.returncode == 0 and p.exists()) else None


def generate_rhythmic_beat(out_wav: Path, duration: float, bpm: float = 124.0) -> None:
    period = 60.0 / bpm
    expr = (
        f"0.42*sin(2*PI*55*t)*exp(-4.5*mod(t\\,{period:.4f}))"
        f"+0.24*sin(2*PI*110*t)*exp(-14*mod(t\\,{period:.4f}))"
        f"+0.10*sin(2*PI*41.2*t)*(0.55+0.45*sin(2*PI*{bpm/240:.4f}*t))"
    )
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", f"aevalsrc={expr}:s=44100:d={duration:.2f}",
        "-af", "lowpass=f=280,alimiter=limit=0.85", str(out_wav),
    ])


def resolve_audio(
    mode: str, vault_dir: Path, mood: str, target_dur: float, work_dir: Path,
    sound_release_tag: str, repo: str, sound_name: str, custom_url: str,
    script_text: str, hook: str, line: str, rng: random.Random,
) -> Tuple[Path, str, float]:
    final_a = work_dir / "master_audio.m4a"
    raw_a = work_dir / "raw_audio.bin"

    def finalize_music(src_path: Path, label: str) -> Tuple[Path, str, float]:
        sdur = probe_duration(src_path)
        use_dur = target_dur if target_dur > 0 else min(max(sdur, 10.0), 30.0)
        loop_args = ["-stream_loop", "-1"] if (sdur > 0 and sdur < use_dur - 0.5) else []
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            *loop_args, "-i", str(src_path), "-t", f"{use_dur:.2f}",
            "-af", f"afade=t=in:st=0:d=0.12,afade=t=out:st={max(0.5, use_dur-0.65):.2f}:d=0.65,loudnorm=I=-14:TP=-1.5:LRA=11",
            "-ar", "44100", "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(final_a),
        ])
        return final_a, label, probe_duration(final_a)

    if mode == "release_sound":
        got = download_release_sound(sound_release_tag, repo, sound_name, work_dir)
        if got:
            return finalize_music(got[0], got[1])
        mode = "vault_random"

    if mode == "custom_url" and custom_url.strip():
        req = urllib.request.Request(custom_url.strip(), headers={"User-Agent": "revangerx-factory/4.0"})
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
                return finalize_music(src_a, f"vault:{chosen['track_id']}")
        mode = "fish_free"

    use_dur = target_dur if target_dur > 0 else 18.0
    if mode == "fish_free":
        text = script_text.strip() or f"{hook}. {line}"
        lines_json = work_dir / "lines.json"
        lines_json.write_text(json.dumps([text]), encoding="utf-8")
        fish_script = Path(__file__).resolve().parent / "fish_tts.py"
        vo_mp3 = work_dir / "vo.mp3"
        res = run([sys.executable, str(fish_script), "--lines", str(lines_json), "--out", str(vo_mp3), "--model", "s3-pro-free", "--fallback-free"], check=False)
        if res.returncode == 0 and vo_mp3.exists() and vo_mp3.stat().st_size > 2000:
            bed = work_dir / "beat_bed.wav"
            generate_rhythmic_beat(bed, use_dur, bpm=124.0)
            vo_dur = probe_duration(vo_mp3)
            run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(vo_mp3), "-i", str(bed),
                "-filter_complex",
                "[0:a]aresample=44100,adelay=250:all=1,volume=1.3,apad[vo];"
                "[1:a]volume=0.58[bg];"
                f"[vo][bg]amix=inputs=2:duration=shortest,atrim=0:{use_dur:.2f},"
                f"afade=t=in:st=0:d=0.12,afade=t=out:st={max(0.5, use_dur-0.65):.2f}:d=0.65,"
                "loudnorm=I=-14:TP=-1.5:LRA=11[aout]",
                "-map", "[aout]", "-ar", "44100", "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(final_a),
            ])
            return final_a, f"fish_free(vo={vo_dur:.1f}s)+beat124", probe_duration(final_a)

    bed = work_dir / "beat_bed.wav"
    generate_rhythmic_beat(bed, use_dur, bpm=124.0)
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(bed), "-t", f"{use_dur:.2f}",
        "-af", f"afade=t=in:st=0:d=0.18,afade=t=out:st={max(0.5, use_dur-0.65):.2f}:d=0.65,loudnorm=I=-14:TP=-1.5:LRA=11",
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
    return "BUILT DIFFERENT", ""


def filter_clean_pool(catalog: Dict, mood: str, history: Dict, clean_only: bool) -> List[Dict]:
    all_clips = catalog.get("clips", [])
    bl = set(history.get("blacklist", []))
    pool = [c for c in all_clips if c["clip_id"] not in bl]
    if clean_only:
        clean_pool = [c for c in pool if not c.get("has_text", False) and c.get("white_ratio", 0.0) <= 0.30]
        print(f"Clean zero-text pool: {len(clean_pool)}/{len(pool)} clips", flush=True)
        if not clean_pool:
            raise SystemExit("ERROR: 0 clean zero-text clips found! Upload raw clips or run mode=fetch_open.")
        pool = clean_pool
    if mood != "mixed":
        mpool = [c for c in pool if c.get("mood") == mood]
        if len(mpool) >= 2:
            pool = mpool
    return pool


def assign_clips_to_slots(pool: List[Dict], slots: List[Dict], history: Dict, rng: random.Random) -> List[Dict]:
    uses = history.get("clip_uses", {})
    low_e = sorted(pool, key=lambda c: (c.get("motion_energy", 20.0) + uses.get(c["clip_id"], 0) * 18 + rng.uniform(-6, 6)))
    high_e = sorted(pool, key=lambda c: (c.get("motion_energy", 20.0) + c.get("quality_score", 50) * 0.25 - uses.get(c["clip_id"], 0) * 18 + rng.uniform(-6, 6)), reverse=True)
    picked, used_ids, used_sources = [], set(), set()
    for s in slots:
        cands = low_e if s["phase"] == "build" else high_e
        chosen = next((c for c in cands if c["clip_id"] not in used_ids and c["source_file"] not in used_sources), None)
        if not chosen:
            chosen = next((c for c in cands if c["clip_id"] not in used_ids), None)
        if not chosen:
            prev_id = picked[-1]["clip_id"] if picked else None
            alt = [c for c in cands if c["clip_id"] != prev_id] or cands
            chosen = rng.choice(alt)
        picked.append(chosen)
        used_ids.add(chosen["clip_id"])
        used_sources.add(chosen["source_file"])
    return picked


def build_kinetic_zoom_crop(slot: Dict, slot_idx: int) -> str:
    """Create smooth CapCut/AE-style ease-out zoom whip or micro camera-shake via ffmpeg crop!"""
    dur = max(0.25, float(slot["duration_s"]))
    frames = max(8, int(round(dur * 30)))
    if slot["is_drop"]:
        # DROP HIT: punch-in whip + fast decaying impact shake!
        dx = "18*sin(n*1.9)*exp(-n/4.5)"
        dy = "22*cos(n*2.3)*exp(-n/4.5)"
        x = f"(in_w-out_w)/2+{dx}"
        y = f"(in_h-out_h)/2+{dy}"
        return f"scale=1220:2168:force_original_aspect_ratio=increase,crop=1080:1920:x='{x}':y='{y}',"
    if slot["phase"] == "build":
        # Smooth cinematic slow push-in
        return f"scale=1220:2168:force_original_aspect_ratio=increase,zoompan=z='1.0+0.10*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30,"
    # Climax: snappy ease-out whip-in zoom (uses clean single-quoted expressions, no double-escape!)
    ramp_n = max(4, min(14, frames))
    if slot_idx % 2 == 0:
        zexpr = f"1.16-0.16*sqrt(min(1,on/{ramp_n}))"
    else:
        zexpr = f"1.00+0.11*(on/{frames})"
    return f"scale=1240:2204:force_original_aspect_ratio=increase,zoompan=z='{zexpr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30,"


def build_contact_sheet(video_path: Path, slots: List[Dict], out_jpg: Path, max_frames: int = 8) -> None:
    dur = probe_duration(video_path)
    if dur <= 0.5:
        return
    cols, rows = 4, 2
    tw, th, pad = 270, 480, 10
    canvas = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad) + pad), (12, 12, 16))
    draw = ImageDraw.Draw(canvas)
    font = load_font(15, bold=True)
    picks = []
    if slots:
        step = max(1, len(slots) / float(max_frames))
        chosen_slots = [slots[min(len(slots) - 1, int(i * step))] for i in range(min(max_frames, len(slots)))]
        drop_s = next((s for s in slots if s.get("is_drop")), None)
        if drop_s and drop_s not in chosen_slots:
            chosen_slots[min(2, len(chosen_slots) - 1)] = drop_s
        for s in chosen_slots[:max_frames]:
            t = min(dur - 0.1, s["start_s"] + min(0.16, s["duration_s"] * 0.45))
            picks.append((t, f"{s['phase'].upper()} {s['start_s']:.2f}s"))
    for i, (t, lbl) in enumerate(picks):
        tmp = out_jpg.parent / f".cs_{i}.jpg"
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{max(0.0, t):.2f}", "-i", str(video_path), "-frames:v", "1", "-vf", f"scale={tw}:{th}", str(tmp)], check=False)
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
    ap = argparse.ArgumentParser(description="Build DNA-driven, beat-synced, zero-text-clip RevangerX edit")
    ap.add_argument("--vault-dir", default="vault")
    ap.add_argument("--style-dna", default="vault/style_dna.json")
    ap.add_argument("--quotes", default="quotes/peak_male_quotes.json")
    ap.add_argument("--history", default="out/used_history.json")
    ap.add_argument("--mood", default="mixed")
    ap.add_argument("--format", default="short", choices=("short", "full"))
    ap.add_argument("--clip-count", type=int, default=0)
    ap.add_argument("--target-duration", type=float, default=0.0)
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
    style_profile, dna_label = load_style_profile(Path(args.style_dna), args.mood)
    print(f"STYLE ENGINE: {dna_label}", flush=True)

    hist_path = Path(args.history)
    history: Dict = {"combos": [], "clip_uses": {}, "quotes": [], "blacklist": []}
    if hist_path.exists():
        try:
            history = json.loads(hist_path.read_text(encoding="utf-8"))
        except Exception:
            pass

    pool = filter_clean_pool(catalog, args.mood, history, clean_only)
    target_dur = args.target_duration if args.target_duration > 0 else (16.0 if args.format == "short" else 42.0)
    hook, line = pick_quote(Path(args.quotes), args.mood, args.quote_text, history, rng)

    out_mp4 = Path(args.out)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    work = out_mp4.parent / "_rvx_work"
    work.mkdir(parents=True, exist_ok=True)

    audio_path, audio_label, actual_audio_dur = resolve_audio(
        args.audio_mode, vault_dir, args.mood, target_dur, work,
        args.sound_release_tag, args.repo, args.sound_name,
        args.custom_audio_url, args.script_text, hook, line, rng,
    )
    final_dur = min(target_dur, actual_audio_dur) if actual_audio_dur > 1.5 else target_dur

    if do_beat_sync:
        analysis = beat_sync.analyze_audio(audio_path, max_duration=final_dur)
        slots = beat_sync.build_cut_plan(analysis, final_dur, max_cuts=args.clip_count, style_profile=style_profile)
    else:
        n = args.clip_count if args.clip_count > 0 else 8
        sd = final_dur / n
        analysis = {"bpm": 0.0, "drop_s": round(final_dur * 0.28, 3), "engine": "uniform"}
        slots = [{"slot": i, "start_s": round(i * sd, 3), "end_s": round((i + 1) * sd, 3), "duration_s": round(sd, 3), "phase": "climax" if i >= 2 else "build", "is_drop": i == 2, "energy": 0.7} for i in range(n)]

    print(f"CUT PLAN ({analysis['engine']}): BPM={analysis['bpm']} | DROP={analysis['drop_s']}s | {len(slots)} DNA-tuned cuts", flush=True)
    picked = assign_clips_to_slots(pool, slots, history, rng)
    drop_s = float(analysis.get("drop_s") or final_dur * 0.28)

    seg_paths: List[Path] = []
    for i, (slot, c) in enumerate(zip(slots, picked)):
        src = vault_dir / c["file"]
        seg_out = work / f"seg_{i:02d}.mp4"
        seg_dur = float(slot["duration_s"])
        src_dur = max(0.4, float(c.get("duration_s", probe_duration(src))))

        slow = 1.15 if slot["phase"] == "build" else (0.85 if slot["is_drop"] else 1.0)
        zoom_crop = build_kinetic_zoom_crop(slot, i)
        grade = build_color_filter(style_profile, slot["phase"])
        trans = choose_transition(style_profile, slot, i, rng)

        vf = (
            f"setpts={slow}*PTS,fps=30,"
            f"{zoom_crop}"
            f"{grade},"
            f"unsharp=5:5:0.8:5:5:0.0,"
            f"vignette=PI/4.6,"
            f"noise=alls=4:allf=t+u,"
            f"{trans}"
            f"setsar=1,format=yuv420p"
        )
        loop_args = ["-stream_loop", "-1"] if (src_dur * slow) < seg_dur + 0.12 else []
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

    hook_png = work / "overlay_hook.png"
    brand_png = work / "overlay_brand.png"
    render_overlay_png(hook_png, hook, line, args.brand, args.quote_mode)
    render_brand_only_png(brand_png, args.brand)

    hook_end = round(max(1.5, min(drop_s, 3.2)), 2)
    if args.quote_mode == "hook_only":
        fc = (
            f"[0:v][2:v]overlay=0:0[vb];"
            f"[vb][1:v]overlay=0:0:enable='lt(t,{hook_end})',"
            f"fade=t=out:st={max(0.5, final_dur-0.4):.2f}:d=0.4[vout]"
        )
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(joined_v), "-i", str(hook_png), "-i", str(brand_png), "-i", str(audio_path),
            "-filter_complex", fc,
            "-map", "[vout]", "-map", "3:a", "-t", f"{final_dur:.2f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_mp4),
        ])
    else:
        fc = f"[0:v][1:v]overlay=0:0,fade=t=out:st={max(0.5, final_dur-0.4):.2f}:d=0.4[vout]"
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(joined_v), "-i", str(hook_png), "-i", str(audio_path),
            "-filter_complex", fc,
            "-map", "[vout]", "-map", "2:a", "-t", f"{final_dur:.2f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_mp4),
        ])

    if export_muted:
        muted_mp4 = out_mp4.parent / "final_edit_muted_for_ig.mp4"
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(out_mp4), "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-map", "0:v", "-map", "1:a", "-shortest",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(muted_mp4),
        ])

    actual_dur = probe_duration(out_mp4)
    print(f"RENDERED: {out_mp4} ({out_mp4.stat().st_size/(1024*1024):.2f} MB, {actual_dur:.2f}s, {dna_label}, {len(slots)} cuts)", flush=True)
    if args.contact_sheet:
        build_contact_sheet(out_mp4, slots, Path(args.contact_sheet))

    history.setdefault("combos", []).append("|".join(c["clip_id"] for c in picked))
    for c in picked:
        history.setdefault("clip_uses", {})[c["clip_id"]] = history["clip_uses"].get(c["clip_id"], 0) + 1
    hist_path.parent.mkdir(parents=True, exist_ok=True)
    hist_path.write_text(json.dumps(history, indent=2), encoding="utf-8")

    (out_mp4.parent / "beat_map.json").write_text(json.dumps({"analysis": analysis, "slots": slots}, indent=2), encoding="utf-8")
    (out_mp4.parent / "edit_meta.json").write_text(json.dumps({
        "style_engine": dna_label,
        "format": args.format, "mood": args.mood, "clean_only": clean_only, "beat_sync": do_beat_sync,
        "bpm": analysis["bpm"], "drop_s": drop_s, "cuts_count": len(slots), "duration_s": round(actual_dur, 2),
        "audio_mode": args.audio_mode, "audio_source": audio_label, "quote_mode": args.quote_mode,
        "clips_used": [{"slot": s["slot"], "phase": s["phase"], "dur_s": s["duration_s"], "clip_id": c["clip_id"], "has_text": c.get("has_text", False)} for s, c in zip(slots, picked)],
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
