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
5. **Clean Visual Assembly (ZERO BURNED CAPTIONS):**
   - Landscape full documentaries: **`1920×1080`, `30 fps`** (or fast CPU preview `1280×720` / `960×540`).
   - Daily Shorts (Professor of How style): **`1080×1920`, `30 fps`**.
   - **NO burned captions/subtitles and NO top progress/week badge** on RelateFiles videos (`build_episode.py` defaults to `captions=False`).
   - Loudness normalized to **`-14 LUFS`** with auto-ducked CC0 documentary BGM (`scripts/build_bgm_pack.py`) + Foley SFX (`scripts/build_sfx_pack.py`).

## Complete Production Toolset (ALL Skills Aligned!)

- **`3d_host` (`studio/relatefiles_studio.blend` v6 — LOCKED & APPROVED):** Clean-shaven MPFB2 host, real 3D mystery pin-and-red-string corkboard (`Set A`: `Cam_A`/`Cam_B`), crimson acoustic couch lounge (`Set B`: `Cam_C`/`Cam_D`), 10 `RF_Gesture_*` Actions, clear optical glasses, Rhubarb v1.14.0 lip-sync.
- **`skill_2d` (`pipelines/2d_skills/` — GSAP / Three.js / HyperFrames):** Directly runs **`vox`**, **`breakdown`**, **`graph`**, **`kurzgesagt`**, **`map-route`**, **`anthropic`** and frames them cleanly into 16:9 blurred-echo widescreen!
- **`doc_toon` (`skills/doc-video-to-2d-animation/`):** Runs `video_to_toon.py` / `render.py` on footage clips or hand-drawn scenes!
- **TRUE Frame-by-Frame Animated Motion Graphics (`scripts/render_evidence_cards.py`):** Zero static slides! Every card runs real 24–30fps easing, physics, particle dust & live reveals:
  - `chapter_title` (ambient light beam + drifting dust + expanding crimson bar)
  - `polaroid` (spring drop-in bounce + tape slap + pushpin drop + typewriter label/date + side dossier slide-in)
  - `red_circle` (live `0→360°` animated crimson ring draw + leader line + tag pop)
  - `highlight_doc` (dossier slide-up + live left-to-right yellow marker sweep + crimson stamp slam + camera shake)
  - `stat_compare` (live ticking numeric counters + filling comparison bars + VS badge pop)
  - `timeline` (line drawing left→right + sequential milestone node pops)
  - `quote_card` (word-by-word reveal + drifting bokeh)
- **Open-Source Mocap Library (`scripts/fetch_open_mocap.py` + `scripts/retarget_mocap.py`):** 95 CMU BVH clips + 46 Quaternius CC0 animations (141 total, cached via `rf-fetch-animations.yml`) + `--upper-body-only` Blender retargeter. *(Opt-in non-commercial R&D fetcher: `scripts/fetch_nc_test_mocap.py` — isolated, NEVER use in monetized uploads.)*
- **Real Historical Evidence Fetcher (`scripts/auto_extract_evidence.py`):** Timestamped source-video `ffmpeg` cropper + Wikipedia `pageimages` / Wikimedia Commons real photo fetcher.
- **CC0 Documentary BGM Pack (`scripts/build_bgm_pack.py`):** 5 royalty-free tracks with sidechain auto-ducking under narration.
- **One-Click Episode Director (`scripts/build_episode.py` + `rf-produce-episode.yml`):** Stitches EVERY beat type above from one `episode.json` manifest (see `examples/ep00_demo_manifest.json`) with **ZERO burned captions**.

## End-to-End Scene-By-Scene Pipeline

1. **Fetch / Extract Evidence Photos:**
   ```bash
   python3 scripts/auto_extract_evidence.py --video <ref.mp4> --cues cues.json --wiki "Nikola Tesla portrait" --out assets/evidence_photos
   ```
   (Or trigger `.github/workflows/rf-extract-evidence.yml` on GitHub Actions for huge videos!)
2. **Generate CC0 BGM + SFX Packs:**
   ```bash
   python3 scripts/build_bgm_pack.py --out assets/bgm_pack
   python3 scripts/build_sfx_pack.py --out assets/sfx_pack
   ```
3. **Optional: Retarget Mocap / Mixamo FBX Onto Seated Host:**
   ```bash
   blender -b studio/relatefiles_studio.blend --python scripts/retarget_mocap.py -- \
     --target-rig Host_Desk_Rig --input animations/open_mocap/cmu_bvh/storytelling/138_11.bvh \
     --upper-body-only --out out/studio_mocap.blend
   ```
4. **Build Complete Episode (`episode.json` -> final MP4):**
   ```bash
   python3 scripts/build_episode.py \
     --manifest examples/ep00_demo_manifest.json \
     --studio studio/relatefiles_studio.blend \
     --bgm assets/bgm_pack/dark_mystery_drone.wav \
     --out out/ep00
   ```
   (Automatically runs single-take **FREE Fish Audio** `s3-pro-free` → `s2.1-pro-free` → `edge-tts`, Rhubarb lip-sync, Blender host shots, animated evidence/chapter/stat cards, auto-ducked BGM, and clean lower-third captions at `-14 LUFS`!)
5. **Verify Contact Sheet & Deliver!** Always visually inspect `episode_contact_sheet.jpg` before handing over the final MP4.
