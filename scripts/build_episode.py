"""One-click RelateFiles Documentary Episode Director (`episode.json` -> final 1920x1080 MP4).

Orchestrates every beat seamlessly:
  - `3d_host`       : Renders Blender host shot from `relatefiles_studio.blend` (`Cam_A/B/C/D`),
                      optional mocap retarget (`--mocap`) and Rhubarb audio lip-sync!
  - `evidence_card` : Renders animated Polaroid / red_circle / highlight_doc / stat_compare / quote_card
  - `chapter_title` : Renders cinematic chapter title card
  - `video_clip`    : Uses an existing pre-rendered 2D animation / doc-video-to-2d-animation / B-roll clip
  - Audio Master    : Single-take uncut narration (FREE Fish Audio `s3-pro-free` -> `s2.1-pro-free`
                      -> `edge-tts` fallback) + auto-ducked CC0 BGM + subtle lower-third captions (`-14 LUFS`)

Usage:
  python3 scripts/build_episode.py --manifest examples/ep00_demo_manifest.json --out out/ep00 \
    --studio studio/relatefiles_studio.blend --blender ~/.local/blender-5.2.6/blender
"""
import argparse
import json
import os
import shutil
import subprocess
import sys


def run(cmd):
    print(f"[CMD] {' '.join(cmd)}", flush=True)
    subprocess.check_call(cmd)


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


def normalize_clip(src_mp4: str, dst_mp4: str, w: int, h: int, fps: int, duration: float | None = None) -> None:
    vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps},format=yuv420p"
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", src_mp4]
    if duration:
        cmd += ["-t", f"{duration:.3f}"]
    cmd += ["-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-an", dst_mp4]
    run(cmd)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--manifest", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--studio", default="studio/relatefiles_studio.blend")
    p.add_argument("--blender", default=shutil.which("blender") or "blender")
    p.add_argument("--bgm", default=None, help="Optional CC0 BGM WAV (auto-ducked under narration)")
    p.add_argument("--voice-audio", default=None, help="Optional pre-generated single-take narration WAV/MP3")
    p.add_argument("--skip-vo", action="store_true")
    p.add_argument("--res-x", type=int, default=1920)
    p.add_argument("--res-y", type=int, default=1080)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--host-fps", type=int, default=0, help="Optional lower fps for CPU host shots (0=same as --fps)")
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

    # 1. Generate single-take uncut voiceover (FREE ONLY: s3-pro-free -> s2.1-pro-free -> edge-tts)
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

    # 2. Optional Rhubarb lip-sync onto studio blend ONCE (shared across all 3d_host shots!)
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

    # 3. Render every scene beat in sequence
    rendered_clips = []
    for i, sc in enumerate(scenes, 1):
        kind = sc.get("type", "evidence_card")
        dur = float(sc.get("duration", 4.0))
        out_clip = os.path.join(clips_dir, f"beat_{i:02d}_{kind}.mp4")

        if kind == "3d_host":
            cam = sc.get("camera", "Cam_A_Desk_Front")
            h_fps = args.host_fps if args.host_fps > 0 else args.fps
            start_fr = int(sc.get("start_frame", 1))
            end_fr = start_fr + max(10, int(round(dur * h_fps))) - 1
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
                "--fps", str(h_fps),
            ])
            normalize_clip(raw_clip, out_clip, args.res_x, args.res_y, args.fps, dur)
        elif kind in ("evidence_card", "chapter_title", "stat_compare", "red_circle", "highlight_doc", "quote_card"):
            spec_p = os.path.join(clips_dir, f"spec_{i:02d}.json")
            spec = dict(sc)
            if kind != "evidence_card":
                spec["style"] = kind
            spec["duration"] = dur
            with open(spec_p, "w", encoding="utf-8") as f:
                json.dump(spec, f)
            raw_clip = os.path.join(clips_dir, f"raw_{i:02d}_card.mp4")
            run([sys.executable, "scripts/render_evidence_cards.py", "--spec", spec_p, "--fps", str(args.fps), "--out", raw_clip])
            normalize_clip(raw_clip, out_clip, args.res_x, args.res_y, args.fps, dur)
        elif kind == "video_clip" and sc.get("path") and os.path.isfile(sc["path"]):
            normalize_clip(sc["path"], out_clip, args.res_x, args.res_y, args.fps, dur)
        else:
            print(f"[SKIP] beat {i:02d} ({kind}) — missing input", flush=True)
            continue

        rendered_clips.append(out_clip)

    if not rendered_clips:
        raise SystemExit("No clips rendered!")

    # 4. Concat all beats losslessly -> final video track
    concat_txt = os.path.join(args.out, "concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for c in rendered_clips:
            f.write(f"file '{os.path.abspath(c)}'\n")
    joined_mp4 = os.path.join(args.out, "video_joined.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", joined_mp4])

    # 5. Burn clean bold lower-third captions (NO top bar!) + mix auto-ducked BGM + VO at -14 LUFS
    srt_p = os.path.join(args.out, "captions.srt")
    build_captions_srt(scenes, srt_p)
    sub_vf = (
        f"subtitles='{os.path.abspath(srt_p)}':"
        "force_style='FontName=DejaVu Sans,FontSize=20,Bold=1,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,Outline=2,Shadow=1,Alignment=2,MarginV=42'"
    )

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
        cmd += ["-filter_complex", ";".join(fc), "-vf", sub_vf, "-map", "0:v", "-map", "[aout]"]
    elif has_vo:
        cmd += ["-i", vo_path, "-vf", sub_vf, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-map", "0:v", "-map", "1:a"]
    elif bgm_p:
        cmd += ["-stream_loop", "-1", "-i", bgm_p, "-vf", sub_vf, "-af", "volume=0.35", "-shortest", "-map", "0:v", "-map", "1:a"]
    else:
        cmd += ["-vf", sub_vf, "-an"]

    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", final_mp4]
    run(cmd)
    print(f"[EPISODE DONE] {final_mp4} ({os.path.getsize(final_mp4)/1024/1024:.2f} MB)", flush=True)


if __name__ == "__main__":
    main()
