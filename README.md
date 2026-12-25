# CONTENT

Multi-page content repository for YouTube and Instagram channels. Each page has its own dedicated branch.

## Pages & Branches

| Page | Branch | Style / Niche | Platforms | Status |
| --- | --- | --- | --- | --- |
| **Hardtorelate** | `hardtorelate` | NOTYOURTYPE-type animation | YouTube, Instagram | Planning |
| **ZulunX** | `zulunx` | Gaming content + live Google Snake | YouTube, Instagram | Planning |
| **ExoticMxsic** | `exoticmxsic` | Music clips (3D & 2D clips of singers) | YouTube, Instagram | Planning |
| **Relatedfiles** | `relatedfiles` | Documentaries (thewillnespower / Professor How style shorts) | YouTube, Instagram | Planning |
| **X CRAFTZ** | `x-craftz` | Ricks-clip style storytelling | YouTube, Instagram | Planning |
| **X D Films** | `x-d-films` | Zack D Films style 3D content | YouTube, Instagram | Planning |
| **RevangerX** | `revangerx` | Motivational content (gym, aura, testosterone booster) | YouTube, Instagram | Planning |

## Workflow

1. Switch to the page branch: `git checkout <branch-name>`
2. Plan scripts, assets, and production pipeline for that page.
3. Keep `main` for the shared index / overview.

## Headless Blender (GitHub Actions)

Workflows on `main`:
- [`.github/workflows/xd-produce-episode.yml`](.github/workflows/xd-produce-episode.yml) — All-in-one X D Films pipeline (CC0 Foley SFX + Fish Audio/`edge-tts` VO + cached MPFB2 & MakeHuman CC0 packs + Blender 5.2/5.3 or Three.js render).
- [`.github/workflows/blender-render.yml`](.github/workflows/blender-render.yml) — Standalone headless Blender render (`5.3.1` / `5.2.6` / `4.5.18`).
- [`.github/workflows/xd-threejs-render.yml`](.github/workflows/xd-threejs-render.yml) — Fast CPU Three.js stills/video renderer.
- [`.github/workflows/extract-frames.yml`](.github/workflows/extract-frames.yml) — Reusable reference video contact-sheet extractor.

Required optional secrets for Fish Audio (**Settings → Secrets and variables → Actions**):
- `FISH_AUDIO_API_KEY`
- `FISH_VOICE_ID` *(optional narrator `reference_id`)*
