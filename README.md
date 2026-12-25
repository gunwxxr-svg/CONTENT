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

Workflow file: [`.github/workflows/blender-render.yml`](.github/workflows/blender-render.yml)

- Go to **GitHub → Actions → Headless Blender Render → Run workflow**.
- Pick any `branch` (`main` or any content page branch), `blender_version` (default `5.3.1`; `5.2.6` and `4.5.18` also work), and `script_path` (default `blender/smoke_test.py`) or `blend_file`.
- Outputs are uploaded as a workflow artifact (`renders/`).
