# MPFB + Asset Packs Setup (For Realistic Zack D Films Humans)

`pipelines/blender/` (`story-short-3d`) uses **MPFB (MakeHuman Plugin For Blender)** to generate clothed, riggable 3D human characters with face shape keys. Because the asset packs are ~900 MB, they are not committed to Git.

## What You Need

1. **Blender 5.2+ or 5.3+** (already supported in `.github/workflows/blender-render.yml`).
2. **MPFB extension** installed inside Blender (`Edit -> Preferences -> Get Extensions -> MPFB` or downloaded `.zip` installed via CLI).
3. **MakeHuman / MPFB Asset Packs** (~900 MB total):
   - System assets (`makehuman_system_assets`)
   - Clothing packs: shirts, pants, shoes, suits, hats, dress
   - Unzipped into MPFB's user data directory (e.g., `~/.config/blender/<ver>/extensions/user_default/mpfb/data/`).

## Recommended Setup Strategy

- **Fast / Zero-Setup Path (No MPFB needed):** Use `pipelines/threejs/` (`zach-d-films` engine) — procedural cartoon humans + props render directly in headless Chrome on CPU (`xd-threejs-render.yml`).
- **Photoreal / Zack D Exact Path (MPFB + Blender):**
  1. Download & unzip MPFB + asset packs **once** into Google Drive (for Google Colab / Kaggle GPU rendering) OR a local PC.
  2. Never pass `--factory-startup` when running `build_scenes.py` (MPFB must load).
  3. On GitHub Actions, cache MPFB data only if you have a self-hosted runner or store a zipped pack on a private release/storage bucket — downloading 900 MB every free CPU run slows down CI and still lacks GPU acceleration for heavy Cycles/fur shots.

## Voice & Captions Options

- **Paid (Template Default):** Set `ELEVENLABS_API_KEY` as a repo secret / `.env.local` for `pipelines/blender/template/tts.py` and `bgm.py`.
- **Free ($0):**
  - `python3 scripts/free_tts.py --lines lines.json --out audio/vo.mp3` (`edge-tts`)
  - Or Kokoro TTS via `pipelines/threejs` (`am_michael`, `am_adam`, `bm_george`, `af_heart`).
  - Word timings: `npx hyperframes transcribe audio/vo.mp3 --engine parakeet --json -d audio` OR `pipelines/threejs/kit/words.py`.
