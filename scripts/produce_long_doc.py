"""Long-form RelateFiles Chapter Producer (`chXX.json` -> audio-synced 16:9 MP4, ZERO captions!).

Features:
  - Chunked SINGLE-VOICE FREE-ONLY Hindi TTS (`s3-pro-free` -> `s2.1-pro-free` -> `hi-IN-MadhurNeural`)
  - Exact audio-first sync: scales every beat duration cleanly so video matches real spoken duration frame-accurately
  - Real Blender 5.2+ `relatefiles_studio.blend` v6 host shots (`Cam_A_Desk_Front`, `Cam_B_Desk_Side34`,
    `Cam_C_Couch_Front`, `Cam_D_Couch_Side34`) + Rhubarb v1.14.0 phonetic lip-sync!
  - Node 22 `pipelines/2d_skills/{vox,map-route,graph}` + real Wikipedia PD photos (`polaroid`, `red_circle`)
    + tactile CC0 Poly Haven backgrounds (`chapter_title`, `highlight_doc`, `stat_compare`, `timeline`, `quote_card`)
  - STRICTLY BANNED: `07 Blueprint Grid`, `09 Dot-Grid`, plain black backgrounds, burned captions, paid Fish models!
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

ALLOWED_HOST_CAMS = {
    "Cam_A_Desk_Front",
    "Cam_B_Desk_Side34",
    "Cam_C_Couch_Front",
    "Cam_D_Couch_Side34",
}
BANNED_2D_SKILLS = {"blueprint", "dot_grid", "dotgrid"}


def run(cmd, timeout=None):
    print(f"[CMD] {' '.join(str(c) for c in cmd)}", flush=True)
    subprocess.check_call([str(c) for c in cmd], timeout=timeout)


def ffprobe_duration(path: str) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path
    ], text=True).strip()
    return float(out)


def normalize_clip(src_mp4: str, dst_mp4: str, w: int, h: int, fps: int, duration: float, portrait_frame: bool = False) -> None:
    """Normalize (and gently loop/pad if needed) any clip to exact target WxH, FPS, and duration."""
    src_dur = max(0.2, ffprobe_duration(src_mp4))
    dur = max(1.0, float(duration))
    # Slow gently if clip is slightly shorter; hold last frame via tpad if much shorter (keeps motion smooth!)
    if portrait_frame:
        pad_tail = max(0.0, dur - src_dur)
        extra_tpad = f",tpad=stop_mode=clone:stop_duration={pad_tail:.3f}" if pad_tail > 0.05 else ""
        fc = (
            f"[0:v]split=2[bg][fg];"
            f"[bg]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur=28:4,eq=brightness=-0.16[bgo];"
            f"[fg]scale=-2:{int(h * 0.94)}:flags=lanczos[fgo];"
            f"[bgo][fgo]overlay=(W-w)/2:(H-h)/2{extra_tpad},fps={fps},format=yuv420p[vout]"
        )
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", src_mp4, "-filter_complex", fc, "-map", "[vout]"]
    else:
        pad_tail = max(0.0, dur - src_dur)
        extra_tpad = f",tpad=stop_mode=clone:stop_duration={pad_tail:.3f}" if pad_tail > 0.05 else ""
        vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}{extra_tpad},fps={fps},format=yuv420p"
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", src_mp4, "-vf", vf]
    cmd += ["-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-an", dst_mp4]
    run(cmd)


def fallback_card_spec(sc: dict, dur: float) -> dict:
    """Fallback to approved tactile CC0 card if a 2D skill fails on CPU."""
    label = sc.get("fallback_title") or sc.get("spec", {}).get("label") or sc.get("spec", {}).get("destination") or "INVESTIGATION"
    return {
        "style": "chapter_title",
        "kicker": sc.get("fallback_kicker", "RELATEFILES · DOSSIER"),
        "title": str(label)[:42].upper(),
        "subtitle": sc.get("fallback_subtitle", ""),
        "duration": dur,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--chapter", required=True, help="Path to chapter JSON manifest")
    p.add_argument("--out", required=True)
    p.add_argument("--studio", default="studio/relatefiles_studio.blend")
    p.add_argument("--host-plates", default="", help="Fast CPU multi-viseme Blender plate dir (100x faster!)")
    p.add_argument("--blender", default=shutil.which("blender") or "blender")
    p.add_argument("--bgm", default="assets/bgm_pack/dark_mystery_drone.wav")
    p.add_argument("--voice-audio", default="")
    p.add_argument("--voice-id", default="", help="Optional Hindi Fish Audio voice_id (empty=auto-Hindi)")
    p.add_argument("--force-edge", action="store_true")
    p.add_argument("--res-x", type=int, default=1280)
    p.add_argument("--res-y", type=int, default=720)
    p.add_argument("--fps", type=int, default=12)
    p.add_argument("--card-fps", type=int, default=18)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--lipsync-mode", choices=("full", "skip"), default="full")
    args = p.parse_args()

    os.makedirs(args.out, exist_ok=True)
    clips_dir = os.path.join(args.out, "clips")
    os.makedirs(clips_dir, exist_ok=True)

    with open(args.chapter, "r", encoding="utf-8") as f:
        ch = json.load(f)

    ch_id = ch["chapter_id"]
    scenes = ch.get("scenes", [])
    narration = (ch.get("narration") or "").strip()
    if not scenes or not narration:
        raise SystemExit(f"Chapter {ch_id} missing scenes or narration!")

    # 1. Generate chunked SINGLE-VOICE FREE Hindi narration FIRST
    vo_mp3 = args.voice_audio if (args.voice_audio and os.path.isfile(args.voice_audio)) else os.path.join(args.out, f"vo_{ch_id}.mp3")
    tts_meta = os.path.join(args.out, f"tts_{ch_id}.json")
    if not os.path.isfile(vo_mp3):
        txt_p = os.path.join(args.out, f"narration_{ch_id}.txt")
        with open(txt_p, "w", encoding="utf-8") as f:
            f.write(narration)
        cmd = [sys.executable, "scripts/hindi_tts.py", "--text-file", txt_p, "--out", vo_mp3, "--meta-out", tts_meta]
        if args.voice_id:
            cmd += ["--voice-id", args.voice_id]
        if args.force_edge:
            cmd.append("--force-edge")
        run(cmd)
    vo_dur = ffprobe_duration(vo_mp3)
    print(f"[{ch_id}] REAL Hindi VO duration = {vo_dur:.2f}s ({vo_dur/60:.2f} min)", flush=True)

    # 2. Scale EVERY visual beat duration proportionally so video matches REAL Hindi VO exactly!
    planned_total = sum(float(s.get("duration", 8.0)) for s in scenes)
    scale = vo_dur / max(1.0, planned_total)
    beat_durs = [round(max(2.5, float(s.get("duration", 8.0)) * scale), 3) for s in scenes]
    # Absorb rounding diff on final beat so total matches VO precisely
    diff = vo_dur - sum(beat_durs)
    beat_durs[-1] = round(max(2.5, beat_durs[-1] + diff), 3)
    print(f"[{ch_id}] {len(scenes)} beats | planned={planned_total:.1f}s -> scaled={sum(beat_durs):.2f}s (scale={scale:.3f})", flush=True)

    # 3. Run Rhubarb v1.14.0 phonetic lip-sync (standalone JSON for fast plate mode, or Blender-baked for GPU mode!)
    studio_blend = args.studio
    rhubarb_json = ""
    use_plates = bool(args.host_plates and os.path.isdir(args.host_plates))
    has_rhubarb = bool(shutil.which("rhubarb") or os.path.isfile(os.path.expanduser("~/.local/rhubarb/rhubarb")))
    if args.lipsync_mode == "full" and has_rhubarb:
        if use_plates:
            rhubarb_json = os.path.join(args.out, f"vo_{ch_id}.rhubarb.json")
            try:
                run([sys.executable, "scripts/lip_sync_rhubarb.py", "--audio", vo_mp3, "--out-json", rhubarb_json], timeout=180)
                print(f"[{ch_id}] Rhubarb phonetic cues ready -> {rhubarb_json}", flush=True)
            except Exception as e:
                print(f"[{ch_id} LIPSYNC WARN] using rhythm talk fallback: {e}", flush=True)
                rhubarb_json = ""
        elif os.path.isfile(studio_blend):
            ls_blend = os.path.join(args.out, "studio_lipsynced.blend")
            try:
                run([
                    args.blender, "-b", studio_blend,
                    "--python-exit-code", "1",
                    "--python", "scripts/lip_sync_rhubarb.py", "--",
                    "--audio", vo_mp3,
                    "--body", "Host_Desk_Body", "Host_Couch_Body",
                    "--fps", str(args.fps),
                    "--out", ls_blend,
                ], timeout=240)
                studio_blend = ls_blend
                print(f"[{ch_id}] Rhubarb lip-sync baked across full chapter audio!", flush=True)
            except Exception as e:
                print(f"[{ch_id} LIPSYNC WARN] continuing without baked lip-sync: {e}", flush=True)

    # 4. Render every scene beat with exact approved engine + CC0 tactile backgrounds (ZERO captions!)
    anim_styles = {"polaroid", "chapter_title", "stat_compare", "red_circle", "highlight_doc", "timeline", "quote_card"}
    c_fps = max(12, args.card_fps)
    rendered_clips: list[str] = []
    t_cursor = 0.0

    for i, (sc, dur) in enumerate(zip(scenes, beat_durs), 1):
        kind = sc.get("type", "polaroid")
        out_clip = os.path.join(clips_dir, f"b_{i:02d}_{kind}.mp4")
        print(f"\n[{ch_id}] Beat {i:02d}/{len(scenes)} ({t_cursor:6.1f}s–{t_cursor+dur:6.1f}s, {dur:.1f}s): {kind}", flush=True)

        if kind == "3d_host":
            cam = sc.get("camera", "Cam_A_Desk_Front")
            if cam not in ALLOWED_HOST_CAMS:
                cam = "Cam_A_Desk_Front"
            if use_plates:
                try:
                    cmd = [
                        sys.executable, "scripts/render_host_talking.py",
                        "--plates-dir", args.host_plates,
                        "--cam", cam,
                        "--out", out_clip,
                        "--duration", f"{dur:.3f}",
                        "--start-sec", f"{t_cursor:.3f}",
                        "--res-x", str(args.res_x),
                        "--res-y", str(args.res_y),
                        "--fps", str(args.fps),
                    ]
                    if rhubarb_json:
                        cmd += ["--rhubarb-json", rhubarb_json]
                    run(cmd, timeout=180)
                except Exception as e:
                    print(f"[{ch_id} HOST PLATE WARN] beat {i} failed ({e}) -> tactile fallback card", flush=True)
                    fb_p = os.path.join(clips_dir, f"fb_{i:02d}.json")
                    with open(fb_p, "w", encoding="utf-8") as f:
                        json.dump(fallback_card_spec(sc, dur), f, indent=2)
                    tmp_c = out_clip + ".card.mp4"
                    run([sys.executable, "scripts/render_evidence_cards.py", "--spec", fb_p, "--out", tmp_c,
                         "--res-x", str(args.res_x), "--res-y", str(args.res_y), "--fps", str(c_fps)])
                    normalize_clip(tmp_c, out_clip, args.res_x, args.res_y, args.fps, dur)
            else:
                # Full continuous Blender animation (best for Colab/Kaggle GPU!)
                start_fr = max(1, int(round(t_cursor * args.fps)) + 1) if studio_blend != args.studio else int(sc.get("start_frame", 1 + (i * 29) % 160))
                render_dur = min(dur, 7.5)
                end_fr = start_fr + max(18, int(round(render_dur * args.fps))) - 1
                raw_clip = os.path.join(clips_dir, f"raw_{i:02d}_host.mp4")
                try:
                    run([
                        args.blender, "-b", studio_blend,
                        "--python-exit-code", "1",
                        "--python", "studio/render_studio_shots.py", "--",
                        "--cam", cam,
                        "--start", str(start_fr),
                        "--end", str(end_fr),
                        "--out", raw_clip,
                        "--res-x", str(args.res_x),
                        "--res-y", str(args.res_y),
                        "--samples", str(args.samples),
                        "--fps", str(args.fps),
                    ], timeout=360)
                    normalize_clip(raw_clip, out_clip, args.res_x, args.res_y, args.fps, dur)
                except Exception as e:
                    print(f"[{ch_id} HOST WARN] beat {i} failed ({e}) -> tactile fallback card", flush=True)
                    fb_p = os.path.join(clips_dir, f"fb_{i:02d}.json")
                    with open(fb_p, "w", encoding="utf-8") as f:
                        json.dump(fallback_card_spec(sc, dur), f, indent=2)
                    run([sys.executable, "scripts/render_evidence_cards.py", "--spec", fb_p, "--out", out_clip,
                         "--res-x", str(args.res_x), "--res-y", str(args.res_y), "--fps", str(c_fps)])
                    if c_fps != args.fps:
                        tmp_n = out_clip + ".norm.mp4"
                        normalize_clip(out_clip, tmp_n, args.res_x, args.res_y, args.fps, dur)
                        os.replace(tmp_n, out_clip)

        elif kind == "skill_2d":
            skill_name = sc.get("skill", "graph")
            if skill_name in BANNED_2D_SKILLS:
                raise SystemExit(f"Banned 2D skill requested: {skill_name}")
            builder = os.path.join("pipelines", "2d_skills", skill_name, "build.py")
            raw_clip = os.path.join(clips_dir, f"raw_{i:02d}_{skill_name}.mp4")
            spec_p = os.path.join(clips_dir, f"spec_{i:02d}_{skill_name}.json")
            spec_data = dict(sc.get("spec", {}))
            spec_data["out"] = os.path.abspath(raw_clip)
            with open(spec_p, "w", encoding="utf-8") as f:
                json.dump(spec_data, f, indent=2, ensure_ascii=False)
            try:
                run([sys.executable, builder, spec_p], timeout=240)
                normalize_clip(raw_clip, out_clip, args.res_x, args.res_y, args.fps, dur, portrait_frame=True)
            except Exception as e:
                print(f"[{ch_id} SKILL_2D WARN] {skill_name} failed ({e}) -> tactile fallback card", flush=True)
                fb_p = os.path.join(clips_dir, f"fb_{i:02d}.json")
                with open(fb_p, "w", encoding="utf-8") as f:
                    json.dump(fallback_card_spec(sc, dur), f, indent=2)
                tmp_c = out_clip + ".card.mp4"
                run([sys.executable, "scripts/render_evidence_cards.py", "--spec", fb_p, "--out", tmp_c,
                     "--res-x", str(args.res_x), "--res-y", str(args.res_y), "--fps", str(c_fps)])
                normalize_clip(tmp_c, out_clip, args.res_x, args.res_y, args.fps, dur)

        elif kind in anim_styles:
            card_spec = {k: v for k, v in sc.items() if k not in ("type", "narration")}
            card_spec["style"] = kind
            card_spec["duration"] = dur
            # Fallback if an expected Wikipedia image has .png instead of .jpg (or didn't download)
            img_p = card_spec.get("image")
            if img_p and not os.path.isfile(img_p):
                import glob as _glob
                stem = os.path.splitext(os.path.basename(img_p))[0]
                prefix = "_".join(stem.split("_")[:2])  # e.g. wiki_11
                hits = sorted(_glob.glob(os.path.join(os.path.dirname(img_p), f"{prefix}_*")))
                if hits:
                    card_spec["image"] = hits[0]
                    img_p = hits[0]
            if img_p and not os.path.isfile(img_p):
                alt = sc.get("alt_image")
                if alt and os.path.isfile(alt):
                    card_spec["image"] = alt
                else:
                    print(f"[{ch_id} IMG WARN] missing '{img_p}' -> using fallback card", flush=True)
                    card_spec = fallback_card_spec(sc, dur)
            spec_p = os.path.join(clips_dir, f"card_{i:02d}.json")
            with open(spec_p, "w", encoding="utf-8") as f:
                json.dump(card_spec, f, indent=2, ensure_ascii=False)
            tmp_c = out_clip + ".card.mp4"
            run([sys.executable, "scripts/render_evidence_cards.py", "--spec", spec_p, "--out", tmp_c,
                 "--res-x", str(args.res_x), "--res-y", str(args.res_y), "--fps", str(c_fps)])
            normalize_clip(tmp_c, out_clip, args.res_x, args.res_y, args.fps, dur)
            if os.path.exists(tmp_c):
                os.remove(tmp_c)

        else:
            raise SystemExit(f"Unknown scene type '{kind}' in {ch_id} beat {i}")

        rendered_clips.append(out_clip)
        t_cursor += dur

    # 5. Concat all beats losslessly
    concat_txt = os.path.join(args.out, f"concat_{ch_id}.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for c in rendered_clips:
            f.write(f"file '{os.path.abspath(c)}'\n")
    joined_mp4 = os.path.join(args.out, f"joined_{ch_id}.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", joined_mp4])

    # 6. Final chapter mix: single Hindi VO + auto-ducked CC0 BGM (-14 LUFS). ZERO burned captions!
    final_mp4 = os.path.join(args.out, f"{ch_id}.mp4")
    bgm_p = args.bgm if (args.bgm and os.path.isfile(args.bgm)) else None
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", joined_mp4, "-i", vo_mp3]
    if bgm_p:
        cmd += ["-stream_loop", "-1", "-i", bgm_p]
        fc = (
            "[2:a]volume=0.14[bgm_raw];"
            "[bgm_raw][1:a]sidechaincompress=threshold=0.04:ratio=6:attack=90:release=480[bgm_duck];"
            "[1:a][bgm_duck]amix=inputs=2:duration=first:dropout_transition=2,loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
        )
        cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[aout]"]
    else:
        cmd += ["-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-map", "0:v", "-map", "1:a"]
    cmd += [
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-shortest", final_mp4,
    ]
    run(cmd)

    # 7. Lightweight QA contact sheet for the chapter
    sheet = os.path.join(args.out, f"{ch_id}_contact_sheet.jpg")
    step_fps = max(0.02, 12.0 / max(1.0, vo_dur))
    run([
        "ffmpeg", "-y", "-v", "error", "-i", final_mp4,
        "-vf", f"fps={step_fps:.4f},scale=480:-1,tile=3x4:margin=6:padding=6:color=0x161616",
        "-frames:v", "1", "-q:v", "2", sheet,
    ])
    final_dur = ffprobe_duration(final_mp4)
    print(f"\n[CHAPTER DONE] {ch_id} | {final_dur:.1f}s ({final_dur/60:.2f} min) | {os.path.getsize(final_mp4)/1024/1024:.2f} MB | captions=OFF", flush=True)


if __name__ == "__main__":
    main()
