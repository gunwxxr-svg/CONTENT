"""Render a pre-built .blend file at native 1080x1920 30fps on GPU (Cycles CUDA/OptiX + Denoiser).

Auto-detects NVIDIA GPU (OptiX -> CUDA -> CPU fallback) and outputs lossless PNG frames.
If --engine eevee is requested, renders with Blender EEVEE.

Usage:
  blender -b ep01_broken_bone.blend --python gpu/render_cycles_gpu.py -- \
    --out-dir out/gpu_frames --engine cycles --res-x 1080 --res-y 1920 --samples 32
"""
import argparse
import os
import sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--out-dir", required=True)
p.add_argument("--engine", choices=("cycles", "eevee"), default="cycles")
p.add_argument("--res-x", type=int, default=1080)
p.add_argument("--res-y", type=int, default=1920)
p.add_argument("--samples", type=int, default=32)
p.add_argument("--start", type=int, default=0)
p.add_argument("--end", type=int, default=0)
p.add_argument("--motion-blur", action="store_true")
args = p.parse_args(argv)

scn = bpy.context.scene
scn.render.resolution_x = args.res_x
scn.render.resolution_y = args.res_y
scn.render.resolution_percentage = 100
if args.start > 0:
    scn.frame_start = args.start
if args.end > 0:
    scn.frame_end = min(scn.frame_end, args.end)

if args.motion_blur:
    scn.render.use_motion_blur = True
    scn.render.motion_blur_shutter = 0.4

if args.engine == "cycles":
    scn.render.engine = "CYCLES"
    scn.cycles.samples = args.samples
    scn.cycles.use_adaptive_sampling = True
    scn.cycles.adaptive_threshold = 0.02
    scn.cycles.use_denoising = True
    try:
        scn.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass

    # Auto-configure GPU (OptiX preferred on RTX/T4, then CUDA)
    gpu_enabled = False
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for compute in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = compute
                prefs.get_devices()
                gpu_devs = [d for d in prefs.devices if d.type == compute]
                if gpu_devs:
                    for d in prefs.devices:
                        d.use = d.type == compute
                    scn.cycles.device = "GPU"
                    gpu_enabled = True
                    print(f"[GPU] Enabled Cycles {compute} on {len(gpu_devs)} device(s): {[d.name for d in gpu_devs]}", flush=True)
                    break
            except Exception:
                continue
    except Exception as e:
        print(f"[GPU] Cycles preference probe skipped: {e}", flush=True)

    if not gpu_enabled:
        scn.cycles.device = "CPU"
        print("[GPU] No NVIDIA CUDA/OptiX GPU detected — using Cycles CPU fallback", flush=True)
else:
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scn.render.engine = eng
            break
        except Exception:
            pass
    if hasattr(scn, "eevee") and hasattr(scn.eevee, "taa_render_samples"):
        scn.eevee.taa_render_samples = args.samples
    print(f"[RENDER] Using {scn.render.engine} (samples={args.samples})", flush=True)

# Preserve crisp AgX color management if set
try:
    scn.view_settings.view_transform = "AgX"
    try:
        scn.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
except Exception:
    pass

# Lossless PNG frames -> single final ffmpeg encode (zero double-encode fuzziness!)
scn.render.image_settings.media_type = "IMAGE"
scn.render.image_settings.file_format = "PNG"
scn.render.image_settings.color_mode = "RGB"
scn.render.image_settings.compression = 15

os.makedirs(args.out_dir, exist_ok=True)
scn.render.filepath = os.path.join(os.path.abspath(args.out_dir), "frame_")

print(
    f"[GPU RENDER] f{scn.frame_start}..f{scn.frame_end} | "
    f"{args.res_x}x{args.res_y} | engine={scn.render.engine} | samples={args.samples}",
    flush=True,
)
bpy.ops.render.render(animation=True)
print(f"[GPU RENDER] DONE -> {args.out_dir}", flush=True)
