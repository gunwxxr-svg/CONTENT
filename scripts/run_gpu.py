"""One-command end-to-end GPU runner for X D Films (Colab / Kaggle / RunPod / Local Linux).

Steps:
  1. Loads `.env` if present (never hardcodes secrets).
  2. Builds 10 CC0 Foley SFX WAVs via ffmpeg.
  3. Generates SINGLE-TAKE uncut Fish Audio VO (FREE models ONLY: s3-pro-free -> s2.1-pro-free -> edge-tts).
  4. Builds master `.blend` with real MPFB2 human characters + packed textures (`pack_all()`).
  5. Renders native 1080x1920 30fps lossless PNG frames on GPU (Cycles CUDA/OptiX + OpenImageDenoise).
  6. Single-pass encodes crisp H.264 CRF 16 MP4 with clean lower-third ASS captions (NO top week bar) + -14 LUFS mix.
  7. Generates `final_contact_sheet.jpg` for instant visual QA.

Usage:
  python3 scripts/run_gpu.py \
    --episode-dir episodes/ep01_broken_bone \
    --builder episodes/ep01_broken_bone/blender/build_ep01.py \
    --engine cycles --res-x 1080 --res-y 1920 --fps 30 --samples 32
"""
import argparse
import os
import shutil
import subprocess
import sys


def load_dotenv(path: str = ".env") -> None:
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def run(cmd: list[str], env=None) -> None:
    print(f"\n>>> {' '.join(cmd)}", flush=True)
    subprocess.check_call(cmd, env=env)


def main() -> None:
    load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("--episode-dir", default="episodes/ep01_broken_bone")
    p.add_argument("--builder", default="episodes/ep01_broken_bone/blender/build_ep01.py")
    p.add_argument("--blender", default="blender")
    p.add_argument("--engine", choices=("cycles", "eevee"), default="cycles")
    p.add_argument("--res-x", type=int, default=1080)
    p.add_argument("--res-y", type=int, default=1920)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--tts-model", default="s3-pro-free", choices=("s3-pro-free", "s2.1-pro-free"))
    p.add_argument("--out", default="out/gpu_ep")
    p.add_argument("--skip-build", action="store_true", help="Reuse existing master .blend if present")
    p.add_argument("--motion-blur", action="store_true")
    args = p.parse_args()

    os.makedirs(args.out, exist_ok=True)
    sfx_dir = os.path.join(args.out, "sfx")
    audio_dir = os.path.join(args.out, "audio")
    blend_dir = os.path.join(args.out, "blender")
    frames_dir = os.path.join(args.out, "frames")
    os.makedirs(frames_dir, exist_ok=True)

    # 1. Foley SFX pack
    run([sys.executable, "scripts/build_sfx_pack.py", "--out", sfx_dir])

    # 2. Single-take uncut FREE Fish Audio VO + timing.json + SFX mix
    run([
        sys.executable, os.path.join(args.episode_dir, "build_audio.py"),
        "--lines", os.path.join(args.episode_dir, "lines.json"),
        "--sfx-dir", sfx_dir,
        "--out-dir", audio_dir,
        "--model", args.tts_model,
    ])
    timing_json = os.path.join(audio_dir, "timing.json")
    final_mix = os.path.join(audio_dir, "final_mix.m4a")

    # 3. Build master .blend with real MPFB2 humans + packed textures
    blend_files = [f for f in os.listdir(blend_dir) if f.endswith(".blend")] if os.path.isdir(blend_dir) else []
    if args.skip_build and blend_files:
        blend_path = os.path.join(blend_dir, blend_files[0])
        print(f"Reusing existing .blend: {blend_path}", flush=True)
    else:
        os.makedirs(blend_dir, exist_ok=True)
        run([
            args.blender, "-b", "--python-exit-code", "1",
            "--python", args.builder, "--",
            "--timing", timing_json,
            "--mode", "blend_only",
            "--out", blend_dir,
            "--fps", str(args.fps),
            "--res-x", str(args.res_x),
            "--res-y", str(args.res_y),
            "--samples", str(args.samples),
        ])
        blend_files = [f for f in os.listdir(blend_dir) if f.endswith(".blend")]
        if not blend_files:
            raise SystemExit("No .blend file produced by builder!")
        blend_path = os.path.join(blend_dir, blend_files[0])

    # 4. Render lossless PNG frames on GPU (Cycles CUDA/OptiX + denoiser)
    if os.path.isdir(frames_dir):
        shutil.rmtree(frames_dir)
    os.makedirs(frames_dir, exist_ok=True)
    cmd = [
        args.blender, "-b", blend_path, "--python-exit-code", "1",
        "--python", "gpu/render_cycles_gpu.py", "--",
        "--out-dir", frames_dir,
        "--engine", args.engine,
        "--res-x", str(args.res_x),
        "--res-y", str(args.res_y),
        "--samples", str(args.samples),
    ]
    if args.motion_blur:
        cmd.append("--motion-blur")
    run(cmd)

    # 5. Burn clean lower-third ASS captions (NO top week bar!) + single-pass H.264 CRF 16 MP4
    ass_path = os.path.join(args.out, "captions.ass")
    run([
        sys.executable, os.path.join(args.episode_dir, "blender", "burn_captions.py"),
        "--timing", timing_json,
        "--out", ass_path,
        "--w", str(args.res_x),
        "--h", str(args.res_y),
    ])

    final_mp4 = os.path.join(args.out, f"final_{args.res_x}x{args.res_y}_{args.fps}fps.mp4")
    run([
        "ffmpeg", "-y", "-v", "error",
        "-framerate", str(args.fps), "-start_number", "1",
        "-i", os.path.join(frames_dir, "frame_%04d.png"),
        "-i", final_mix,
        "-map", "0:v", "-map", "1:a",
        "-vf", f"ass={ass_path}",
        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
        final_mp4,
    ])

    # 6. Build contact sheet for instant visual QA
    dur = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", final_mp4,
    ], text=True).strip())
    fps_cs = max(12.0 / max(dur, 1.0), 0.1)
    cs_path = os.path.join(args.out, "final_contact_sheet.jpg")
    run([
        "ffmpeg", "-y", "-v", "error", "-i", final_mp4,
        "-vf", f"fps={fps_cs},scale=270:-1,tile=4x3:margin=4:padding=4:color=0x0b1524",
        "-frames:v", "1", "-q:v", "2", cs_path,
    ])

    print(f"\n=== GPU PRODUCTION COMPLETE ===")
    print(f"MP4:           {final_mp4}")
    print(f"Contact Sheet: {cs_path}")


if __name__ == "__main__":
    main()
