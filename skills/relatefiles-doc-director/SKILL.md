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

## Complete Production Toolset (Ready End-to-End)

- **3D Studio (`studio/build_studio.py` + `relatefiles_studio.blend`):** Clean-shaven MPFB2 host, real 3D mystery pin-and-red-string corkboard (`Set A`: `Cam_A`/`Cam_B`), crimson acoustic couch lounge (`Set B`: `Cam_C`/`Cam_D`), 10 `RF_Gesture_*` Actions, clear optical glasses.
- **Open-Source Mocap Library (`scripts/fetch_open_mocap.py` + `scripts/retarget_mocap.py`):** 95 commercial-safe CMU BVH clips + 46 Quaternius CC0 animations (141 total, cached via `rf-fetch-animations.yml`) + `--upper-body-only` Blender retargeter for CMU `.bvh` and user Mixamo `.fbx` clips. *(Opt-in non-commercial R&D fetcher: `scripts/fetch_nc_test_mocap.py` — isolated, NEVER use in monetized uploads.)*
- **Auto Audio Lip-Sync (`scripts/lip_sync_rhubarb.py`):** Rhubarb Lip Sync v1.14.0 (`--recognizer phonetic`, works on English & Hinglish!).
- **Transcript-Synced Evidence + Wikimedia PD Fetcher (`scripts/auto_extract_evidence.py`):** Pulls exact timestamped frames from source videos AND fetches real Public Domain / CC historical photos from Wikimedia Commons.
- **Motion-Graphics Card Engine (`scripts/render_evidence_cards.py`):** `polaroid`, `red_circle`, `highlight_doc`, `chapter_title`, `stat_compare`, `quote_card` (`1920×1080 @ 30fps`, Ken Burns + vignette).
- **CC0 Procedural Documentary BGM Pack (`scripts/build_bgm_pack.py`):** 5 royalty-free tracks (`dark_mystery_drone`, `investigative_pulse`, `chapter_sting`, `tension_riser`, `soft_outro_pad`) with sidechain auto-ducking under narration!
- **One-Click Episode Director (`scripts/build_episode.py` + `rf-produce-episode.yml`):** Turns any `episode.json` manifest (see `examples/ep00_demo_manifest.json`) into a finished `-14 LUFS` documentary MP4 with clean lower-third captions (NO top bar!).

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
