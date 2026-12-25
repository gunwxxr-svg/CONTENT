---
name: blender-8layer-reel
description: Pro editable 8-layer Blender 5.3 production workflow for cinematic reels (Blockout -> Model -> Color -> Texture -> Materials -> Lighting/Neon -> Weather/Rain -> Air/Volumetrics). Keeps every scene 100% user-editable via config.py parameters, organized Blender Collections, and checkpoint .blend files, with optional stage-by-stage progression reel assembly. Use when building full Blender scenes or layered transformation reels.
license: MIT
metadata:
  author: video-studio-pro-upgrade
  version: "1.0.0"
---

# Editable 8-Layer Blender Reel Pipeline (5.3)

> **MANDATORY COMPANION:** Read `../blender-reel-pro-playbook/SKILL.md` (`blender-reel-pro-playbook`) before starting any new 8-layer reel or reference match — it holds every hard-won rule from `neon-alley-pro` & `golden-avenue-pro` (3-loop critic cap, dual-ref Stage 1, `hex_to_linear` + AO, 3D volumetric clouds + `light_linking`, `GTX 1650` benchmark/refresh rules, HyperFrames preview daemon, `ig-caption`, and GitHub `.blend` packing).

Build cinematic Blender scenes layer-by-layer so that:
1. Every stage looks clean, grounded, and verified (`qa_check.py` + preview renders).
2. The **user can edit everything easily** afterwards — both via a single `config.py` file AND directly inside Blender 5.3 UI (clean named Collections, non-destructive modifiers, procedural shaders, saved `.blend`).
3. Each layer can optionally be rendered and edited into a viral progression reel (`01/08 Blockout` ... `08/08 Air`).

## Mandatory Project Layout (`projects/<slug>/`)

```
projects/<slug>/
├── config.py                # ALL user-editable parameters (dimensions, palette, sign text, weather, camera, render)
├── build_all.py             # Master orchestrator (runs layers 1..8 cleanly or up to --stage N)
├── layers/
│   ├── l01_blockout.py      # Collection: 01_Blockout  (volumes, layout, camera lock)
│   ├── l02_model.py         # Collection: 02_Model     (architectural details, props, curves, bevels)
│   ├── l03_color.py         # Collection: 03_Color     (base palettes, sign text/colors)
│   ├── l04_texture.py       # Collection: 04_Texture   (procedural patterns, 0 external image dependencies)
│   ├── l05_materials.py     # Collection: 05_Materials (PBR roughness, bump/normal, metal, glass)
│   ├── l06_lighting.py      # Collection: 06_Lighting  (emissive neon, practicals, 3-point/mood lamps)
│   ├── l07_weather.py       # Collection: 07_Weather   (wet surfaces, puddles, ripples, rain/snow via blender-weather-fx)
│   └── l08_air.py           # Collection: 08_Air       (volumetric haze/steam, AgX grade, bloom compositor)
├── scenes/
│   └── <slug>_final.blend   # Full user-editable .blend (all collections, modifiers live where useful)
├── renders/
│   ├── preview/             # Fast QA contact sheets & stage checks
│   ├── stages/              # Stage 01..08 clips or stills for progression reels
│   └── final/               # Final encoded MP4 + clean frames
└── reel/                    # Optional progression reel assembly (FFmpeg / HyperFrames / VSE)
```

## Editability Rules (Non-Negotiable)

1. **`config.py` Controls Everything:**
   Expose clean, documented variables at the top of `config.py`:
   - Geometry counts/dimensions (`alley_length`, `alley_width`, `building_floors`, `seed`)
   - Text & signs (`sign_texts`, `neon_palette`)
   - Lighting & atmosphere (`mood`, `fog_visibility`, `exposure`, `bloom_strength`)
   - Weather (`rain_intensity`, `road_wetness`, `puddle_coverage`)
   - Camera & render (`resolution`, `fps`, `duration_sec`, `engine`, `samples`)
   Never bury magic numbers deep inside `layers/` when a user might want to tweak them.

2. **Named Blender Collections & Objects:**
   Put every object in its semantic collection (`01_Blockout`, `02_Model`, `06_Lighting`, `07_Weather`, `08_Air`, `CAM_Rig`). Never leave objects in the root `Scene Collection` or with `.001` default names.

3. **Non-Destructive Where Possible:**
   Keep `Bevel`, `Array`, `Solidify`, and `GeometryNodes` modifiers live in the saved `.blend` (only apply on temporary export copies) so the user can adjust sliders interactively in Blender UI.

4. **Safe Rebuild Pattern:**
   Running `build_all.py` (or `--stage N`) clears/replaces generated collections deterministically from `config.py`, saves `scenes/<slug>_final.blend`, and runs `blender-asset-qa/scripts/qa_check.py` before rendering.

## Execution Order

1. **Plan & Config:** Write `config.py` + `build_all.py` skeleton first; confirm scale (`1 unit = 1 m`) and camera framing (`1080x1920` for Reels or `1920x1080` for Landscape).
2. **Layer 1 -> 2 (Geometry + QA Gate):** Build Blockout -> Model. Run `qa_check.py --profile render` and inspect `review_shots.py` / MCP `look` (`solid` + `wireframe`). Fix any floating parts or z-fighting before shading!
3. **Layer 3 -> 5 (Procedural Shaders):** Assign base palette -> procedural noise/brick/concrete textures -> PBR roughness/metallic/bump (`blender-pbr-materials` / `blender-texturing`).
4. **Layer 6 -> 8 (Mood, Weather & Air):**
   - Call `blender-time-of-day/scripts/scene_mood.py` (e.g., `--mood cyberpunk` or `--time night --fog-visibility 250`) + practical/neon lights.
   - Call `blender-weather-fx/scripts/surface_weather.py` + `precipitation.py` for wet asphalt puddles + backlit rain streaks.
   - Add localized steam vents / `ENV_Grade` compositor glare (`CompositorNodeGlare` in 5.x `compositing_node_group`).
5. **Visual Gate & Progression Reel:**
   - Render mid-frame preview (`render_batch.py --preset preview`) and inspect via `read_file`.
   - If building a progression reel (`01/08` -> `08/08`), render matching camera-motion segments at each stage (`--stage 1` .. `--stage 8`), then composite step labels, progress pill, and SFX (`real-sfx` / `ffmpeg-skill` / `blender-video-editing`).
