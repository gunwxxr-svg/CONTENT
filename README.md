# X D Films — Production Hub (`x-d-films`)

Complete Zack D Films–style 9:16 3D storytelling pipeline with **two engines**, curated technical-art skills, free TTS option, GitHub Actions CI workflows, and measured reference specs from 7 real shorts.

## Folder Structure

```text
x-d-films/
├── pipelines/
│   ├── blender/              # Primary Blender 5.2+/5.3+ pipeline (from story-short-3d)
│   │   ├── SKILL.md
│   │   ├── template/         # Working 10-scene project (build_scenes, characters, acting, sets, fx, textures, render_all, assemble, edit/)
│   │   ├── example/          # Worked script, timings, transcript & contact sheet
│   │   └── references/       # Camera rules, script patterns, visuals guide, transcripts
│   └── threejs/              # Fast CPU-friendly Three.js engine (from claude-animation-skills)
│       ├── SKILL.md          # /zach-d-films guide
│       ├── engine/           # render.mjs, captions.py, src/ (shots, human, props, anim, materials, textures, main)
│       └── kit/              # anim.py, words.py, package.json, setup.sh, fonts/
├── skills/
│   ├── blender-skills/       # 30 curated Blender specialist skills (director, lighting, camera, animation, rigging, VFX, QA, etc.)
│   └── reel-pack/            # Curated 8-layer pipeline docs + 24 Blender reel/QA skills & scripts
├── scripts/
│   ├── fish_tts.py           # Fish Audio FREE-ONLY TTS (s3-pro-free / s2.1-pro-free) + edge-tts fallback
│   ├── free_tts.py           # Free edge-tts drop-in voiceover generator (no paid API key required)
│   ├── build_sfx_pack.py     # Generates 10 CC0 Foley SFX WAVs via ffmpeg (zero downloads)
│   ├── install_mpfb_packs.py # Automated MPFB2 v2.0.18 + MakeHuman CC0 packs installer for CI
│   └── setup_mpfb_guide.md   # Setup notes for MPFB packs, SFX, Fish Audio secrets & episode inputs
└── references/
    └── video_analysis/       # Real ffprobe report, 7 contact sheets, and ZACK_D_STYLE_SPEC.md
```

## Which Engine To Use?

| Use Case | Engine | Compute |
| --- | --- | --- |
| **Fast prototyping, cartoon "what-if" explainers, GitHub Actions CPU** | `pipelines/threejs/` | Works on GitHub Actions CPU via `.github/workflows/xd-threejs-render.yml` (`GL=swiftshader`) |
| **Full Zack D semi-realistic shorts (MPFB humans, Poly Haven PBR, DoF, fur, fire/hologram FX)** | `pipelines/blender/` | Simple/low-sample previews on `.github/workflows/blender-render.yml`; heavy final 1080×1920 renders on **GPU** (Colab/Kaggle T4, RunPod, or local PC) |

## GitHub Actions Workflows (Triggered from `main`)

1. **`X D Films — Full Production Pipeline`** (`xd-produce-episode.yml`) — **All-in-one CI runner**: builds CC0 Foley SFX pack, generates VO via Fish Audio FREE models only (`s3-pro-free` default / `s2.1-pro-free` backup, auto-fallback to `edge-tts`), caches & installs **MPFB2 + MakeHuman CC0 packs**, verifies Blender 5.2/5.3, and renders via `blender-mpfb` or `threejs`.
2. **`Headless Blender Render`** (`blender-render.yml`) — Standalone Blender `5.3.1` / `5.2.6` render runner.
3. **`X D Films — Three.js Render`** (`xd-threejs-render.yml`) — Fast CPU Three.js stills/video renderer.
4. **`Extract Reference Video Frames`** (`extract-frames.yml`) — Reusable `ffmpeg`/`ffprobe` analyzer.

## Setup Gaps Checklist (Status)

- [x] **MPFB2 + MakeHuman CC0 asset packs** — automated via `scripts/install_mpfb_packs.py` (cached on GitHub Actions; `core` ~653 MB / `full` ~746 MB).
- [x] **Foley SFX pack** — automated CC0 generator via `scripts/build_sfx_pack.py` (10 core WAV SFX, extendable via `assets/sfx/`).
- [x] **Voiceover pipeline** — `scripts/fish_tts.py` (**FREE ONLY:** `s3-pro-free` default / `s2.1-pro-free` backup) + free `edge-tts` fallback.
- [x] **GitHub Secret:** `FISH_AUDIO_API_KEY` stored as encrypted repo secret *(optional `FISH_VOICE_ID` can be added anytime)*.
- [ ] **Episode-specific rigged animals / custom hero props** — `pipelines/blender/template/assets/` ships 1 CC0 horse; add CC0 `.glb`/`.blend` models per story type (wildlife, vehicles, medical props, etc.).
- [ ] **Optional background music loops** (`assets/music/`) — or `ELEVENLABS_API_KEY` if using `template/bgm.py`.
