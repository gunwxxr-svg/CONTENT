"""Unified RelateFiles Documentary Episode Director (`episode.json` -> detailed 16:9 MP4, NO captions by default!).

Properly aligns & orchestrates EVERY skill in this repo:
  - `3d_host`      : Cached Blender 5.2+ `relatefiles_studio.blend` v6 (UNTOUCHED approved host & sets!)
                     + Rhubarb Lip Sync v1.14.0 + optional CMU/Mixamo mocap retarget.
  - `skill_2d`     : Calls ANY of `pipelines/2d_skills/{vox,breakdown,graph,kurzgesagt,map-route,anthropic}`
                     (GSAP / Three.js / HyperFrames) and frames cleanly onto 16:9 blurred-echo widescreen!
  - `doc_toon`     : Calls `skills/doc-video-to-2d-animation/scripts/video_to_toon.py` or `render.py`.
  - `chapter_title` / `polaroid` / `red_circle` / `highlight_doc` / `stat_compare` / `timeline` / `quote_card`
                   : TRUE frame-by-frame animated motion graphics via `scripts/render_evidence_cards.py`.
  - `video_clip`   : Existing footage / B-roll normalized cleanly to episode resolution & FPS.

Audio master: Single-take uncut narration (**FREE ONLY:** `s3-pro-free` -> `s2.1-pro-free` -> `edge-tts`)
              + auto-ducked CC0 procedural documentary BGM (`-14 LUFS`).
Captions:     OFF by default per user rule ("koi caption nhi lgane"). Pass `--captions` only if explicitly wanted.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys


def run(cmd, timeout=None):
    print(f"[CMD] {' '.join(str(c) for c in cmd)}", flush=True)
    subprocess.check_call([str(c) for c in cmd], timeout=timeout)


def format_srt_ts(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    hh, rem = divmod(ms, 3600000)
    mm, rem = divmod(rem, 60000)
    ss, ms = divmod(rem, 1000)
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def build_captions_srt(scenes: list, out_srt: str) -> None:
    t = 0.0
    lines = []
    idx = 1
    for sc in scenes:
        dur = float(sc.get("duration", 4.0))
        txt = (sc.get("narration") or "").strip()
        if txt:
            lines.append(f"{idx}\n{format_srt_ts(t)} --> {format_srt_ts(t + dur - 0.1)}\n{txt}\n")
            idx += 1
        t += dur
    with open(out_srt, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def normalize_clip(src_mp4: str, dst_mp4: str, w: int, h: int, fps: int, duration: float | None = None, portrait_frame: bool = False) -> None:
    if portrait_frame:
        # Elegant documentary widescreen frame for vertical 2D skills (ambient blurred echo + crisp center video!)
        fc = (
            f"[0:v]split=2[bg][fg];"
            f"[bg]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur=28:4,eq=brightness=-0.18[bgo];"
            f"[fg]scale=-2:{int(h * 0.94)}:flags=lanczos[fgo];"
            f"[bgo][fgo]overlay=(W-w)/2:(H-h)/2,fps={fps},format=yuv420p[vout]"
        )
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", src_mp4]
        if duration:
            cmd += ["-t", f"{duration:.3f}"]
        cmd += ["-filter_complex", fc, "-map", "[vout]", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-an", dst_mp4]
    else:
        vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps},format=yuv420p"
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", src_mp4]
        if duration:
            cmd += ["-t", f"{duration:.3f}"]
        cmd += ["-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-an", dst_mp4]
    run(cmd)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--manifest", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--studio", default="studio/relatefiles_studio.blend")
    p.add_argument("--blender", default=shutil.which("blender") or "blender")
    p.add_argument("--bgm", default=None)
    p.add_argument("--voice-audio", default=None)
    p.add_argument("--skip-vo", action="store_true")
    p.add_argument("--captions", action="store_true", help="OFF by default (no burned captions on RelateFiles!)")
    p.add_argument("--res-x", type=int, default=1920)
    p.add_argument("--res-y", type=int, default=1080)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--card-fps", type=int, default=0, help="Optional fps for animated cards (0=same as --fps)")
    p.add_argument("--samples", type=int, default=20)
    args = p.parse_args()

    os.makedirs(args.out, exist_ok=True)
    clips_dir = os.path.join(args.out, "clips")
    os.makedirs(clips_dir, exist_ok=True)

    with open(args.manifest, "r", encoding="utf-8") as f:
        ep = json.load(f)

    scenes = ep.get("scenes", [])
    if not scenes:
        raise SystemExit("Manifest has no scenes!")

    # 1. Single-take uncut FREE narration (s3-pro-free -> s2.1-pro-free -> edge-tts)
    vo_path = args.voice_audio
    narration_lines = [(s.get("narration") or "").strip() for s in scenes if (s.get("narration") or "").strip()]
    if not vo_path and narration_lines and not args.skip_vo:
        lines_p = os.path.join(args.out, "lines.json")
        with open(lines_p, "w", encoding="utf-8") as f:
            json.dump(narration_lines, f, indent=2)
        vo_mp3 = os.path.join(args.out, "vo_full.mp3")
        if os.environ.get("FISH_AUDIO_API_KEY") and os.path.isfile("scripts/fish_tts.py"):
            try:
                run([sys.executable, "scripts/fish_tts.py", "--lines", lines_p, "--out", vo_mp3, "--fallback-free"])
                vo_path = vo_mp3
            except Exception as e:
                print(f"[VO WARN] fish_tts fallback -> edge-tts: {e}", flush=True)
        if not vo_path and os.path.isfile("scripts/free_tts.py"):
            try:
                run([sys.executable, "scripts/free_tts.py", "--lines", lines_p, "--out", vo_mp3])
                vo_path = vo_mp3
            except Exception as e:
                print(f"[VO WARN] edge-tts skipped: {e}", flush=True)

    # 2. Optional Rhubarb Lip Sync v1.14.0 onto cached studio blend
    studio_blend = args.studio
    has_rhubarb = bool(shutil.which("rhubarb") or os.path.isfile(os.path.expanduser("~/.local/rhubarb/rhubarb")))
    if vo_path and os.path.isfile(vo_path) and os.path.isfile(studio_blend) and has_rhubarb:
        ls_blend = os.path.join(args.out, "studio_lipsynced.blend")
        try:
            run([
                args.blender, "-b", studio_blend,
                "--python-exit-code", "1",
                "--python", "scripts/lip_sync_rhubarb.py", "--",
                "--audio", vo_path,
                "--body", "Host_Desk_Body", "Host_Couch_Body",
                "--fps", str(args.fps),
                "--out", ls_blend,
            ])
            studio_blend = ls_blend
        except Exception as e:
            print(f"[LIPSYNC WARN] proceeding without baked lip-sync: {e}", flush=True)

    # 3. Render EVERY scene beat with its real dedicated engine!
    anim_styles = {"evidence_card", "polaroid", "chapter_title", "stat_compare", "red_circle", "highlight_doc", "timeline", "quote_card"}
    rendered_clips = []
    c_fps = args.card_fps if args.card_fps > 0 else max(24, args.fps)

    for i, sc in enumerate(scenes, 1):
        kind = sc.get("type", "polaroid")
        dur = float(sc.get("duration", 4.0))
        out_clip = os.path.join(clips_dir, f"beat_{i:02d}_{kind}.mp4")

        if kind == "3d_host":
            cam = sc.get("camera", "Cam_A_Desk_Front")
            start_fr = int(sc.get("start_frame", 1))
            end_fr = start_fr + max(10, int(round(dur * args.fps))) - 1
            raw_clip = os.path.join(clips_dir, f"raw_{i:02d}_host.mp4")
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
            ])
            normalize_clip(raw_clip, out_clip, args.res_x, args.res_y, args.fps, dur)

        elif kind == "skill_2d":
            skill_name = sc.get("skill", "graph")
            builder = os.path.join("pipelines", "2d_skills", skill_name, "build.py")
            if not os.path.isfile(builder):
                print(f"[SKIP] unknown 2d skill: {builder}", flush=True)
                continue
            spec_p = os.path.join(clips_dir, f"skill_{i:02d}_{skill_name}.json")
            raw_clip = os.path.join(clips_dir, f"raw_{i:02d}_{skill_name}.mp4")
            spec_data = dict(sc.get("spec", {}))
            spec_data["out"] = os.path.abspath(raw_clip)
            with open(spec_p, "w", encoding="utf-8") as f:
                json.dump(spec_data, f, indent=2)
            try:
                run([sys.executable, builder, spec_p], timeout=240)
                normalize_clip(raw_clip, out_clip, args.res_x, args.res_y, args.fps, dur, portrait_frame=True)
            except Exception as e:
                print(f"[SKILL_2D WARN] {skill_name} failed ({e}) — falling back to animated card!", flush=True)
                fb = {"style": "stat_compare", "title": spec_data.get("label", skill_name.upper()), "duration": dur}
                fb_p = os.path.join(clips_dir, f"fb_{i:02d}.json")
                with open(fb_p, "w") as f:
                    json.dump(fb, f)
                run([sys.executable, "scripts/render_evidence_cards.py", "--spec", fb_p, "--res-x", str(args.res_x), "--res-y", str(args.res_y), "--fps", str(c_fps), "--out", raw_clip])
                normalize_clip(raw_clip, out_clip, args.res_x, args.res_y, args.fps, dur)

        elif kind == "doc_toon" and sc.get("path") and os.path.isfile(sc["path"]):
            raw_clip = os.path.join(clips_dir, f"raw_{i:02d}_toon.mp4")
            run([
                sys.executable, "skills/doc-video-to-2d-animation/scripts/video_to_toon.py",
                sc["path"], raw_clip, "--style", sc.get("toon_style", "flat"), "--width", str(min(960, args.res_x)),
            ])
            normalize_clip(raw_clip, out_clip, args.res_x, args.res_y, args.fps, dur)

        elif kind in anim_styles:
            spec_p = os.path.join(clips_dir, f"spec_{i:02d}.json")
            spec = dict(sc)
            if kind != "evidence_card":
                spec["style"] = kind
            spec["duration"] = dur
            with open(spec_p, "w", encoding="utf-8") as f:
                json.dump(spec, f, indent=2)
            raw_clip = os.path.join(clips_dir, f"raw_{i:02d}_anim.mp4")
            run([
                sys.executable, "scripts/render_evidence_cards.py",
                "--spec", spec_p,
                "--res-x", str(args.res_x),
                "--res-y", str(args.res_y),
                "--fps", str(c_fps),
                "--out", raw_clip,
            ])
            normalize_clip(raw_clip, out_clip, args.res_x, args.res_y, args.fps, dur)

        elif kind == "video_clip" and sc.get("path") and os.path.isfile(sc["path"]):
            normalize_clip(sc["path"], out_clip, args.res_x, args.res_y, args.fps, dur)
        else:
            print(f"[SKIP] beat {i:02d} ({kind}) — missing input", flush=True)
            continue

        rendered_clips.append(out_clip)

    if not rendered_clips:
        raise SystemExit("No clips rendered!")

    # 4. Concat all beats losslessly
    concat_txt = os.path.join(args.out, "concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for c in rendered_clips:
            f.write(f"file '{os.path.abspath(c)}'\n")
    joined_mp4 = os.path.join(args.out, "video_joined.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", joined_mp4])

    # 5. Master audio (-14 LUFS auto-ducked CC0 BGM + single-take VO). ZERO captions unless --captions passed!
    srt_p = os.path.join(args.out, "captions.srt")
    build_captions_srt(scenes, srt_p)  # kept only as optional sidecar file, NOT burned onto video!
    vf_args = []
    if args.captions:
        sub_vf = (
            f"subtitles='{os.path.abspath(srt_p)}':"
            "force_style='FontName=DejaVu Sans,FontSize=16,Bold=1,PrimaryColour=&H00FFFFFF,"
            "OutlineColour=&H00000000,Outline=2,Shadow=1,Alignment=2,MarginV=24'"
        )
        vf_args = ["-vf", sub_vf]

    final_mp4 = os.path.join(args.out, f"{ep.get('episode_id', 'relatefiles_ep')}_final.mp4")
    bgm_p = args.bgm if (args.bgm and os.path.isfile(args.bgm)) else None
    has_vo = bool(vo_path and os.path.isfile(vo_path))

    cmd = ["ffmpeg", "-y", "-v", "error", "-i", joined_mp4]
    fc = []
    if has_vo and bgm_p:
        cmd += ["-i", vo_path, "-stream_loop", "-1", "-i", bgm_p]
        fc.append("[2:a]volume=0.16[bgm_raw]")
        fc.append("[bgm_raw][1:a]sidechaincompress=threshold=0.04:ratio=6:attack=80:release=450[bgm_duck]")
        fc.append("[1:a][bgm_duck]amix=inputs=2:duration=first:dropout_transition=2,loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
        cmd += ["-filter_complex", ";".join(fc), *vf_args, "-map", "0:v", "-map", "[aout]"]
    elif has_vo:
        cmd += ["-i", vo_path, *vf_args, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-map", "0:v", "-map", "1:a"]
    elif bgm_p:
        cmd += ["-stream_loop", "-1", "-i", bgm_p, *vf_args, "-af", "volume=0.35", "-shortest", "-map", "0:v", "-map", "1:a"]
    else:
        cmd += [*vf_args, "-an"]

    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", final_mp4]
    run(cmd)
    print(f"[EPISODE DONE] captions_burned={args.captions} -> {final_mp4} ({os.path.getsize(final_mp4)/1024/1024:.2f} MB)", flush=True)


if __name__ == "__main__":
    main()
