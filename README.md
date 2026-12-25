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
│   ├── free_tts.py           # Free edge-tts drop-in voiceover generator (no paid API key required)
│   └── setup_mpfb_guide.md   # Setup notes for MPFB human packs (~900 MB)
└── references/
    └── video_analysis/       # Real ffprobe report, 7 contact sheets, and ZACK_D_STYLE_SPEC.md
```

## Which Engine To Use?

| Use Case | Engine | Compute |
| --- | --- | --- |
| **Fast prototyping, cartoon "what-if" explainers, GitHub Actions CPU** | `pipelines/threejs/` | Works on GitHub Actions CPU via `.github/workflows/xd-threejs-render.yml` (`GL=swiftshader`) |
| **Full Zack D semi-realistic shorts (MPFB humans, Poly Haven PBR, DoF, fur, fire/hologram FX)** | `pipelines/blender/` | Simple/low-sample previews on `.github/workflows/blender-render.yml`; heavy final 1080×1920 renders on **GPU** (Colab/Kaggle T4, RunPod, or local PC) |

## GitHub Actions Workflows (Triggered from `main`)

1. **`Headless Blender Render`** (`blender-render.yml`) — Select `branch: x-d-films`, `blender_version: 5.3.1` (or `5.2.6`), and your script/blend path.
2. **`X D Films — Three.js Render`** (`xd-threejs-render.yml`) — Renders `stills` or `video` directly from `pipelines/threejs/engine` (or your episode folder) using Playwright Chromium + `ffmpeg`.
3. **`Extract Reference Video Frames`** (`extract-frames.yml`) — Reusable `ffmpeg`/`ffprobe` analyzer to extract contact sheets + cut stats from any reference videos uploaded to a GitHub Release tag.

## Real Reference Analysis & Exact Production Rules

Read [`references/video_analysis/ZACK_D_STYLE_SPEC.md`](references/video_analysis/ZACK_D_STYLE_SPEC.md) before designing any new episode. Key takeaways from all 7 shorts:
- **0–2 hard cuts per video** — rely on whip-pans, push-ins, motion blur, and flashback dissolves.
- **2D graphic textures on 3D hero props** (phone UI, badges, slips, monitors, warning signs, notes).
- **Exaggerated readable expressions** + **glowing outline highlights / floating numbers / red 3D map pins**.
- **27–53s runtime**, `30 fps`, `aac 44100 Hz`, centered white bold 1–4 word captions in the lower third.

## Setup Gaps Checklist (Before Full Photoreal Quality)

- [ ] **MPFB + MakeHuman asset packs (~900 MB)** — see [`scripts/setup_mpfb_guide.md`](scripts/setup_mpfb_guide.md) (required for realistic humans in `pipelines/blender/`).
- [ ] **Voiceover:** Free via `scripts/free_tts.py` (`edge-tts`) or Kokoro TTS, OR set `ELEVENLABS_API_KEY` for `pipelines/blender/template/tts.py` & `bgm.py`.
- [ ] **Foley SFX pack:** Add a reusable folder of whoosh/click/fire/roar/ambient SFX to fix the choppy BGM joins and add punch.
- [ ] **Rigged animal/hero-prop library:** `pipelines/blender/template/assets/` only ships 1 CC0 horse — source CC0 rigged animals/props (Quaternius / Sketchfab) per episode type.
- [ ] **GPU render host** for heavy fur/grass/volume Cycles renders (GitHub `ubuntu-latest` is CPU-only).
