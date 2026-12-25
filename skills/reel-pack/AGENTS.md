# Antigravity 3D + HyperFrames Reels Agent Rules

Follow both `./BLENDER_3D_PIPELINE.md` and `./HYPERFRAMES_REEL_PIPELINE.md`, and read `./skills/blender/blender-reel-pro-playbook/SKILL.md` before starting any new 3D scene or progression reel.

## Non-Negotiable Pipeline Rules

1. **Always Build Modularly (1 File = 1 Layer + `config.py`):**
   - Structure every Blender scene under `projects/<slug>/` with `config.py` (all user-editable parameters), `scene.py` (`set_state(layer, t)`), `layers/l01_blockout.py` through `layers/l08_air.py`, and checkpoint `.blend` saves.
   - Never hardcode magic geometry/lighting constants deep inside layer scripts when a user might tweak `config.py`.

2. **Blender 5.3+ API Compatibility:**
   - Use `BLENDER_EEVEE` (never `BLENDER_EEVEE_NEXT`) and `CYCLES`.
   - Use `scene.compositing_node_group` (never `scene.node_tree`).
   - Use `action.layers[0].strips[0].channelbags` (never legacy `action.fcurves`).
   - Set `image_settings.media_type = "VIDEO"` before `file_format = "FFMPEG"`.
   - Convert hex colors using linear RGB helpers (`hex_to_linear()`), look up shader nodes by `node.type`, and call `.to_mesh_clear()` after evaluated mesh inspection.

3. **Strictly One Layer at a Time + Mandatory Dual Verification:**
   - Build Layer `N` -> run `skills/blender/blender-asset-qa/scripts/qa_check.py --profile render` (`qa_pass: true`, zero floating/z-fighting errors) -> render full side-by-side (`l0N_vs_ref.png`) AND **3-row zoomed close-up crop sheets (`l0N_crops_vs_ref.png`)**.
   - Run an independent `visual-critic` review inspecting both sheets (`max 3` fix loops before asking the user).
   - **Stop and wait for explicit user approval before moving to Layer `N+1`.**

4. **HyperFrames 9:16 Editing Rules:**
   - Author full-bleed `1080×1920` edge-to-edge scenes (never trap small cards above a dark bottom void). Keep readable UI and Reels captions inside Instagram safe margins (`>= 28px` text floor, captions ~`y=1110..1235`).
   - Bundle GSAP plugins locally, use `fromTo(..., { immediateRender: false })` on mid-timeline reveals for deterministic frame seeking, never apply CSS `filter: blur()` on `<video>` elements, and never use `requestAnimationFrame` (`hf-seek` only).
   - Run `hyperframes check --json --safe-zone reels` (require `0` errors/warnings), inspect rendered PNG snapshots visually, and launch `hyperframes preview` for user review before final MP4 render.
