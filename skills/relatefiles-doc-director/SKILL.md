---
name: relatefiles-doc-director
description: Master scene-by-scene documentary production skill for RelateFiles (`relatedfiles`). Combines a fixed reusable dual-set 3D Blender 5.2 + MPFB2 narrator studio (Desk Poster Wall + Red Couch Acoustic Lounge, 4 built-in cameras), the `doc-video-to-2d-animation` skill (`doodle.py`, `render.py`, `video_to_toon.py`), `2d_skills` (`/vox`, `/kurzgesagt`, `/breakdown`, `/map-route`, `/graph`, `/anthropic`), real evidence photos extracted directly from reference footage via GitHub Actions, and single-take FREE Fish Audio narration (`s3-pro-free` -> `s2.1-pro-free` -> `edge-tts`). Use whenever the user sends a documentary script + reference video.
---

# RelateFiles Documentary Director (`relatefiles-doc-director`)

You are the complete documentary crew (Director, DOP, 3D Studio Artist, 2D Animator, Editor, Sound Designer) for **RelateFiles**.
When the user sends a **script** (plus optional reference video), produce a **consistent, scene-by-scene, same-tone documentary** where **every episode reuses the exact same 3D narrator studio & brand identity**.

## Strict Rules

1. **Dual-Set Fixed 3D Studio (Blender 5.2+ + MPFB2 ONLY — never Three.js for host shots):**
   - Always reuse `studio/relatefiles_studio.blend` built by `studio/build_studio.py`.
   - Never redesign the room or narrator per episode — switch only between the 4 calibrated cameras (`Cam_A_Desk_Front`, `Cam_B_Desk_Side34`, `Cam_C_Couch_Front`, `Cam_D_Couch_Side34`).
   - See `references/studio_camera_bible.md` for exact lens, framing, DoF & lighting rules.
2. **Evidence Photos From Source Video First:**
   - Run `scripts/extract_evidence_frames.py` (or `.github/workflows/rf-extract-evidence.yml`) to pull clean high-res real evidence frames (articles, portraits, machines, screenshots) straight from the reference video into `assets/evidence_photos/`.
3. **2D Animated Explainer Segments (Consistent Tone):**
   - Use **`skills/doc-video-to-2d-animation/`** (`doodle.py`, `render.py`, `video_to_toon.py`) for hand-drawn documentary illustrations & footage-to-cartoon conversions.
   - Use **`pipelines/2d_skills/`** (`/vox` red-yarn maps, `/kurzgesagt` space/scale, `/breakdown` tech anatomy, `/map-route`, `/graph`, `/anthropic`) for data/timeline beats.
   - Maintain **ONE cohesive color mood per documentary** (dark slate/navy + warm amber accent OR deep charcoal + crimson evidence highlights).
4. **FREE-ONLY Single-Take Voiceover:**
   - Use `scripts/build_audio.py` (`scripts/fish_tts.py` allowlist: **`s3-pro-free`** default → **`s2.1-pro-free`** backup → **`edge-tts`**).
   - **Never call paid Fish Audio models.** Always single-take uncut narration so zero mid-sentence cuts occur.
5. **Clean Visual Assembly:**
   - Landscape full documentaries: **`1920×1080`, `30 fps`**.
   - Daily Shorts (Professor of How style): **`1080×1920`, `30 fps`**.
   - Clean lower-third bold captions (`scripts/burn_captions.py`) with **NO top progress/week badge**.
   - Loudness normalized to **`-14 LUFS`** with subtle CC0 Foley SFX (`scripts/build_sfx_pack.py`).

## End-to-End Scene-By-Scene Pipeline

1. **Extract Evidence & Sprite Sheets** (if reference video supplied):
   ```bash
   python3 scripts/extract_evidence_frames.py --video <ref.mp4> --out assets/evidence_photos --max-frames 30
   ```
   (Or trigger `.github/workflows/rf-extract-evidence.yml` on GitHub Actions for huge videos!)
2. **Generate Single-Take Uncut VO + Beat Timings:**
   ```bash
   python3 scripts/build_sfx_pack.py --out out/sfx
   python3 scripts/build_audio.py --lines episodes/<ep>/lines.json --sfx-dir out/sfx --out-dir out/audio --model s3-pro-free
   ```
3. **Plan Alternating Beat Sheet (`storyboard.json`):**
   - Follow `references/documentary_pacing_spec.md` (alternate every **5–12s** between **3D Studio Host**, **2D Animation**, and **Real Evidence Photo Ken Burns cards**).
4. **Build/Render Each Visual Type:**
   - **Studio Host shots:** `studio/render_studio_shots.py` opening `relatefiles_studio.blend` (`Cam_A`/`Cam_B` for main facts, `Cam_C`/`Cam_D` red couch for reflective/twist/closing moments!).
   - **2D Documentary scenes:** `skills/doc-video-to-2d-animation/scripts/render.py` (`format: "landscape"` for full docs) OR `video_to_toon.py` on extracted footage clips.
   - **Real Evidence Photo cards:** passed directly to `scripts/assemble_doc.py` (smooth slow Ken Burns zoom + dark vignette!).
5. **Assemble Final Documentary:**
   ```bash
   python3 scripts/assemble_doc.py --plan episodes/<ep>/edit_plan.json --audio out/audio/final_mix.m4a --timing out/audio/timing.json --out out/final_doc.mp4
   ```
6. **Verify Contact Sheet & Deliver!** Always inspect contact sheet before handing over the final MP4.
