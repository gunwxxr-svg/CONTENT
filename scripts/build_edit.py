#!/usr/bin/env python3
"""Build an original Peak-Male vertical motivational edit (1080x1920, 30fps) from the Clip Vault.

Features:
  - Picks 4-6 distinct muted atomic clips (short) or 12-16 (full) from different source videos.
  - Tracks combo history in `used_history.json` to avoid repeating identical clip combos.
  - 3+ audio modes:
      vault_random -> random extracted track from vault/audio_catalog.json
      custom_url   -> direct mp3/m4a/wav URL (e.g. user-supplied trending audio)
      fish_free    -> STRICT FREE-ONLY Fish Audio (s3-pro-free -> s2.1-pro-free -> edge-tts) + dark bass pulse
      silent       -> subtle dark bass pulse only
  - Center-crop 9:16 (strips old watermarks/borders), peak-male dark contrast grade, vignette,
    subtle grain, slow-mo hero cut, crisp micro-flash transitions.
  - Crisp Pillow PNG quote overlay + @REVANGERX badge (zero ffmpeg drawtext escaping issues).
  - Final loudness normalization to -14 LUFS.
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


def render_overlay_png(out_png: Path, hook: str, line: str, brand: str, mood: str) -> None:
    """Create a 1080x1920 RGBA overlay PNG with peak-male typography."""
    W, H = 1080, 1920
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Subtle bottom gradient band for legibility
    for y in range(int(H * 0.62), H):
        t = max(0.0, (y - H * 0.62) / (H * 0.38))
        alpha = int(min(185, 190 * (t ** 1.4)))
        draw.line([(0, y), (W, y)], fill=(6, 6, 10, alpha))

    # Top subtle gradient for brand header
    for y in range(0, 260):
        t = max(0.0, 1.0 - (y / 260.0))
        alpha = int(125 * (t ** 1.5))
        draw.line([(0, y), (W, y)], fill=(6, 6, 10, alpha))

    # Top pill label
    brand_font = load_font(34, bold=True)
    tag_font = load_font(22, bold=True)
    bb = draw.textbbox((0, 0), brand.upper(), font=brand_font)
    bw = bb[2] - bb[0]
    draw.text(((W - bw) // 2, 104), brand.upper(), fill=(245, 200, 75, 235), font=brand_font)
    mood_txt = mood.replace("_", " ").upper()
    mb = draw.textbbox((0, 0), mood_txt, font=tag_font)
    mw = mb[2] - mb[0]
    draw.text(((W - mw) // 2, 150), mood_txt, fill=(215, 220, 230, 185), font=tag_font)

    # Center-lower hook + sub-line
    hook_font = load_font(76, bold=True)
    line_font = load_font(42, bold=True)
    hook_lines = wrap_text(draw, hook.upper(), hook_font, W - 140)
    sub_lines = wrap_text(draw, line.upper(), line_font, W - 170)

    total_h = len(hook_lines) * 90 + 36 + len(sub_lines) * 56
    y = int(H * 0.72) - total_h // 2

    # Gold accent bar above hook
    bar_w = 130
    draw.rectangle([(W - bar_w) // 2, y - 28, (W + bar_w) // 2, y - 20], fill=(245, 200, 75, 255))

    for hl in hook_lines:
        hb = draw.textbbox((0, 0), hl, font=hook_font)
        hw = hb[2] - hb[0]
        hx = (W - hw) // 2
        draw.text((hx + 4, y + 4), hl, fill=(0, 0, 0, 220), font=hook_font)
        draw.text((hx, y), hl, fill=(255, 255, 255, 255), font=hook_font)
        y += 90

    y += 18
    for sl in sub_lines:
        sb = draw.textbbox((0, 0), sl, font=line_font)
        sw = sb[2] - sb[0]
        sx = (W - sw) // 2
        draw.text((sx + 3, y + 3), sl, fill=(0, 0, 0, 210), font=line_font)
        draw.text((sx, y), sl, fill=(245, 200, 75, 255), font=line_font)
        y += 56

    # Minimal bottom frame line
    draw.rectangle([90, H - 150, W - 90, H - 148], fill=(255, 255, 255, 70))
    img.save(out_png)


def select_clips(
    catalog: Dict,
    mood: str,
    count: int,
    history: Dict,
    rng: random.Random,
) -> List[Dict]:
    all_clips = catalog.get("clips", [])
    if not all_clips:
        raise SystemExit("Vault catalog has 0 clips.")
    bl = set(history.get("blacklist", []))
    filtered = [c for c in all_clips if c["clip_id"] not in bl]
    if filtered:
        all_clips = filtered

    pool = all_clips
    if mood != "mixed":
        mpool = [c for c in all_clips if c.get("mood") == mood]
        if len(mpool) >= min(count, 3):
            pool = mpool

    usage_counts: Dict[str, int] = history.get("clip_uses", {})
    # Weighted shuffle favoring quality_score and least-used clips
    scored = []
    for c in pool:
        uses = usage_counts.get(c["clip_id"], 0)
        q = float(c.get("quality_score", 50.0))
        weight = q - uses * 14.0 + rng.uniform(-12.0, 12.0)
        scored.append((weight, c))
    scored.sort(key=lambda x: x[0], reverse=True)

    picked: List[Dict] = []
    used_sources = set()
    # First pass: distinct source files
    for _, c in scored:
        if len(picked) >= count:
            break
        if c["source_file"] not in used_sources:
            picked.append(c)
            used_sources.add(c["source_file"])
    # Second pass: allow same source if vault is small
    if len(picked) < count:
        picked_ids = {c["clip_id"] for c in picked}
        for _, c in scored:
            if len(picked) >= count:
                break
            if c["clip_id"] not in picked_ids:
                picked.append(c)
                picked_ids.add(c["clip_id"])
    # Third pass: repeat with random order if very tiny vault
    while len(picked) < count:
        picked.append(rng.choice(pool))

    # Avoid exact previous combo order
    combo_sig = "|".join(c["clip_id"] for c in picked)
    if combo_sig in set(history.get("combos", [])) and len(picked) > 1:
        rng.shuffle(picked)
    return picked


def pick_quote(quotes_path: Path, mood: str, quote_text: str, history: Dict, rng: random.Random) -> Tuple[str, str]:
    if quote_text.strip():
        parts = re.split(r"\s*\|\s*|\n+", quote_text.strip(), maxsplit=1)
        hook = parts[0].strip()
        line = parts[1].strip() if len(parts) > 1 else ""
        return hook, line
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


def generate_bass_pulse(out_wav: Path, duration: float) -> None:
    """Create a dark motivational sub-bass pulse bed via ffmpeg synthesis (zero copyright)."""
    expr = "0.28*sin(2*PI*55*t)*(0.65+0.35*sin(2*PI*1.0*t))+0.14*sin(2*PI*110*t)*exp(-3*mod(t\\,1.0))+0.05*sin(2*PI*41.2*t)"
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", f"aevalsrc={expr}:s=44100:d={duration:.2f}",
        "-af", "lowpass=f=240,alimiter=limit=0.8",
        str(out_wav),
    ])


def prepare_audio(
    mode: str,
    vault_dir: Path,
    mood: str,
    target_dur: float,
    work_dir: Path,
    custom_url: str,
    script_text: str,
    hook: str,
    line: str,
    rng: random.Random,
) -> Tuple[Path, str]:
    final_a = work_dir / "master_audio.m4a"
    raw_a = work_dir / "raw_audio.mp3"

    def wrap_with_bed(vo_path: Path, dur: float, label: str) -> Tuple[Path, str]:
        bed = work_dir / "bass_bed.wav"
        generate_bass_pulse(bed, max(dur, target_dur))
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(vo_path), "-i", str(bed),
            "-filter_complex",
            "[0:a]aresample=44100,volume=1.15[vo];[1:a]volume=0.38[bg];[vo][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
            "-map", "[aout]", "-t", f"{target_dur:.2f}",
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:a", "aac", "-b:a", "192k", str(final_a),
        ])
        return final_a, label

    if mode == "custom_url" and custom_url.strip():
        print(f"Downloading custom audio URL: {custom_url}", flush=True)
        req = urllib.request.Request(custom_url.strip(), headers={"User-Agent": "revangerx-factory/1.0"})
        with urllib.request.urlopen(req, timeout=120) as r, open(raw_a, "wb") as f:
            f.write(r.read())
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(raw_a), "-t", f"{target_dur:.2f}",
            "-af", f"afade=t=in:st=0:d=0.25,afade=t=out:st={max(0.5, target_dur-0.8):.2f}:d=0.8,loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:a", "aac", "-b:a", "192k", str(final_a),
        ])
        return final_a, "custom_url"

    if mode == "vault_random":
        acat = vault_dir / "audio_catalog.json"
        tracks = []
        if acat.exists():
            tracks = json.loads(acat.read_text(encoding="utf-8")).get("tracks", [])
        if tracks:
            if mood != "mixed":
                mt = [t for t in tracks if t.get("category_hint") == mood]
                if mt:
                    tracks = mt
            chosen = rng.choice(tracks)
            src_a = vault_dir / chosen["file"]
            if src_a.exists():
                print(f"Using vault audio: {chosen['track_id']} ({chosen['source_file']})", flush=True)
                run([
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-stream_loop", "-1", "-i", str(src_a), "-t", f"{target_dur:.2f}",
                    "-af", f"afade=t=in:st=0:d=0.2,afade=t=out:st={max(0.5, target_dur-0.8):.2f}:d=0.8,loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-c:a", "aac", "-b:a", "192k", str(final_a),
                ])
                return final_a, f"vault:{chosen['track_id']}"
        print("No vault audio tracks available -> falling back to fish_free.", flush=True)
        mode = "fish_free"

    if mode == "fish_free":
        text = script_text.strip() or f"{hook}. {line}"
        lines_json = work_dir / "lines.json"
        lines_json.write_text(json.dumps([text]), encoding="utf-8")
        fish_script = Path(__file__).resolve().parent / "fish_tts.py"
        print("Generating FREE-ONLY narration (s3-pro-free -> s2.1-pro-free -> edge-tts)...", flush=True)
        res = run([
            sys.executable, str(fish_script),
            "--lines", str(lines_json),
            "--out", str(raw_a),
            "--model", "s3-pro-free",
            "--fallback-free",
        ], check=False)
        if res.returncode == 0 and raw_a.exists() and raw_a.stat().st_size > 2000:
            dur = probe_duration(raw_a)
            # Pad target audio bed nicely
            bed = work_dir / "bass_bed.wav"
            generate_bass_pulse(bed, target_dur)
            run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(raw_a), "-i", str(bed),
                "-filter_complex",
                "[0:a]aresample=44100,adelay=400:all=1,volume=1.25,apad[vo];"
                "[1:a]volume=0.42[bg];"
                f"[vo][bg]amix=inputs=2:duration=shortest,atrim=0:{target_dur:.2f},"
                f"afade=t=in:st=0:d=0.2,afade=t=out:st={max(0.5, target_dur-0.8):.2f}:d=0.8,"
                "loudnorm=I=-14:TP=-1.5:LRA=11[aout]",
                "-map", "[aout]", "-ar", "44100", "-c:a", "aac", "-b:a", "192k", str(final_a),
            ])
            return final_a, f"fish_free(vo={dur:.1f}s)"
        print(f"WARN: TTS failed ({res.stderr[:200]}), falling back to bass pulse.", flush=True)

    # Silent / fallback dark bass pulse
    bed = work_dir / "bass_bed.wav"
    generate_bass_pulse(bed, target_dur)
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(bed), "-t", f"{target_dur:.2f}",
        "-af", f"afade=t=in:st=0:d=0.3,afade=t=out:st={max(0.5, target_dur-0.8):.2f}:d=0.8,loudnorm=I=-14:TP=-1.5:LRA=11",
        "-ar", "44100", "-c:a", "aac", "-b:a", "192k", str(final_a),
    ])
    return final_a, "bass_pulse_only"


def build_contact_sheet(video_path: Path, out_jpg: Path, count: int = 8) -> None:
    dur = probe_duration(video_path)
    if dur <= 0.5:
        return
    cols, rows = 4, 2
    tw, th = 270, 480
    pad = 10
    canvas = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad) + pad), (12, 12, 16))
    for i in range(min(count, cols * rows)):
        t = (dur * (i + 0.5)) / count
        tmp = out_jpg.parent / f".cs_{i}.jpg"
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{t:.2f}", "-i", str(video_path),
            "-frames:v", "1", "-vf", f"scale={tw}:{th}", str(tmp),
        ], check=False)
        if tmp.exists():
            im = Image.open(tmp).convert("RGB")
            r, c = divmod(i, cols)
            canvas.paste(im, (pad + c * (tw + pad), pad + r * (th + pad)))
            tmp.unlink(missing_ok=True)
    canvas.save(out_jpg, quality=88)


def main() -> None:
    ap = argparse.ArgumentParser(description="Build an original Peak-Male vertical edit from RevangerX Clip Vault")
    ap.add_argument("--vault-dir", default="vault", help="Vault directory containing catalog.json and clips/")
    ap.add_argument("--quotes", default="quotes/peak_male_quotes.json", help="Quotes JSON path")
    ap.add_argument("--history", default="out/used_history.json", help="History file tracking used combos")
    ap.add_argument("--mood", default="mixed", help="mixed | gym_lifting | discipline_mindset | dark_aura | anime_motivation | sports_legends")
    ap.add_argument("--format", default="short", choices=("short", "full"))
    ap.add_argument("--clip-count", type=int, default=0, help="0 = auto (5 short, 14 full)")
    ap.add_argument("--target-duration", type=float, default=0.0, help="0 = auto (18s short, 60s full)")
    ap.add_argument("--audio-mode", default="vault_random", choices=("vault_random", "custom_url", "fish_free", "silent"))
    ap.add_argument("--custom-audio-url", default="")
    ap.add_argument("--script-text", default="")
    ap.add_argument("--quote-text", default="")
    ap.add_argument("--brand", default="@REVANGERX")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="out/final_edit.mp4")
    ap.add_argument("--contact-sheet", default="out/contact_sheet.jpg")
    args = ap.parse_args()

    rng = random.Random(args.seed if args.seed else None)
    vault_dir = Path(args.vault_dir)
    catalog = json.loads((vault_dir / "catalog.json").read_text(encoding="utf-8"))

    hist_path = Path(args.history)
    history: Dict = {"combos": [], "clip_uses": {}, "quotes": []}
    if hist_path.exists():
        try:
            history = json.loads(hist_path.read_text(encoding="utf-8"))
        except Exception:
            pass

    target_dur = args.target_duration if args.target_duration > 0 else (18.0 if args.format == "short" else 60.0)
    clip_count = args.clip_count if args.clip_count > 0 else (5 if args.format == "short" else 14)

    picked = select_clips(catalog, args.mood, clip_count, history, rng)
    hook, line = pick_quote(Path(args.quotes), args.mood, args.quote_text, history, rng)
    print(f"Selected {len(picked)} clips | mood={args.mood} | target={target_dur:.1f}s | quote='{hook} / {line}'", flush=True)

    out_mp4 = Path(args.out)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    work = out_mp4.parent / "_rvx_work"
    work.mkdir(parents=True, exist_ok=True)

    # Render overlay PNG
    overlay_png = work / "overlay.png"
    render_overlay_png(overlay_png, hook, line, args.brand, args.mood)

    # Prepare normalized, graded vertical segment for each picked clip
    seg_dur = target_dur / len(picked)
    hero_idx = len(picked) // 2
    seg_paths: List[Path] = []
    for i, c in enumerate(picked):
        src = vault_dir / c["file"]
        seg_out = work / f"seg_{i:02d}.mp4"
        is_hero = (i == hero_idx and len(picked) >= 3)
        slow_factor = 1.22 if is_hero else 1.0
        src_dur = max(0.5, float(c.get("duration_s", probe_duration(src))))

        # Subtle alternating scale/crop zoom punch
        sc_w, sc_h = (1134, 2016) if (i % 2 == 1) else (1080, 1920)
        vf = (
            f"setpts={slow_factor}*PTS,"
            f"scale={sc_w}:{sc_h}:force_original_aspect_ratio=increase,"
            f"crop=1080:1920,"
            f"eq=contrast=1.22:brightness=-0.05:saturation=0.72,"
            f"unsharp=5:5:0.7:5:5:0.0,"
            f"vignette=PI/4.5,"
            f"noise=alls=5:allf=t+u,"
            f"fade=t=in:st=0:d=0.07:color=white,"
            f"setsar=1,fps=30"
        )
        # Loop source if needed to cover seg_dur
        stream_loops = ["-stream_loop", "-1"] if (src_dur * slow_factor) < seg_dur else []
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            *stream_loops, "-i", str(src),
            "-t", f"{seg_dur:.3f}", "-an", "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", str(seg_out),
        ])
        seg_paths.append(seg_out)

    concat_txt = work / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in seg_paths), encoding="utf-8")
    joined_v = work / "joined.mp4"
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", str(joined_v),
    ])

    audio_path, audio_label = prepare_audio(
        args.audio_mode, vault_dir, args.mood, target_dur,
        work, args.custom_audio_url, args.script_text, hook, line, rng,
    )

    # Composite overlay + final fade + audio
    final_vf = f"[0:v][1:v]overlay=0:0,fade=t=in:st=0:d=0.25,fade=t=out:st={max(0.5, target_dur-0.5):.2f}:d=0.5[vout]"
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(joined_v), "-i", str(overlay_png), "-i", str(audio_path),
        "-filter_complex", final_vf,
        "-map", "[vout]", "-map", "2:a",
        "-t", f"{target_dur:.2f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", str(out_mp4),
    ])

    actual_dur = probe_duration(out_mp4)
    print(f"RENDERED: {out_mp4} ({out_mp4.stat().st_size / (1024*1024):.2f} MB, {actual_dur:.2f}s, audio={audio_label})", flush=True)

    if args.contact_sheet:
        build_contact_sheet(out_mp4, Path(args.contact_sheet))
        print(f"CONTACT SHEET: {args.contact_sheet}", flush=True)

    # Update history & metadata
    combo_sig = "|".join(c["clip_id"] for c in picked)
    history.setdefault("combos", []).append(combo_sig)
    for c in picked:
        history.setdefault("clip_uses", {})[c["clip_id"]] = history["clip_uses"].get(c["clip_id"], 0) + 1
    hist_path.parent.mkdir(parents=True, exist_ok=True)
    hist_path.write_text(json.dumps(history, indent=2), encoding="utf-8")

    meta = {
        "brand": args.brand,
        "format": args.format,
        "mood": args.mood,
        "duration_s": round(actual_dur, 2),
        "audio_mode": args.audio_mode,
        "audio_source": audio_label,
        "hook": hook,
        "line": line,
        "clips_used": [{"clip_id": c["clip_id"], "source_file": c["source_file"], "mood": c["mood"]} for c in picked],
    }
    (out_mp4.parent / "edit_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
