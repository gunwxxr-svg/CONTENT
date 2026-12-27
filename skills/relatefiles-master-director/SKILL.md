---
name: relatefiles-master-director
description: LOCKED final master skill for RelateFiles (`relatedfiles`) documentaries. Uses the approved untouched dual-set 3D studio (`relatefiles_studio.blend` v6), ZERO burned captions, ZERO Blueprint/Dot-Grid/plain-black backgrounds, PRIMARY Vox Paper Collage (01) + Map-Route 3D (05), Hand-Drawn 2D Doodle (11) for explainers, occasional Cream Graph + Highlight (08) & Newsprint Polaroid (10) + real evidence photos, real CC0 Poly Haven tactile backgrounds, 141 commercial-safe mocap clips, Rhubarb v1.14.0 lip-sync, and single-take FREE Fish Audio narration (`s3-pro-free` -> `s2.1-pro-free` -> `edge-tts`).
---

# RelateFiles Master Director (`relatefiles-master-director`) — **FINAL LOCKED SPEC**

Use this skill for **every** RelateFiles documentary video (landscape `1920×1080` full docs or vertical `1080×1920` shorts).

---

## Hard Non-Negotiable Rules (User-Confirmed)
1. **3D Studio Is LOCKED & PERFECT (`studio/relatefiles_studio.blend` v6):**
   - Clean-shaven MPFB2 host (`short02` hair, clear `frankyaye_glasses_library_male` optical glasses, `male_casualsuit01`).
   - **Set A:** Dark walnut desk, coaxial Shure SM7B mic, water glass, **REAL 3D mystery corkboard** (31 cropped real artworks, 31 brass/red pushpins, 52 red Bezier strings, preserved redacted memos + white red-ring Polaroid) → `Cam_A_Desk_Front`, `Cam_B_Desk_Side34`.
   - **Set B:** Deep crimson sofa, vertical walnut acoustic slats, warm amber LED tubes, burgundy curtain, side lamp → `Cam_C_Couch_Front`, `Cam_D_Couch_Side34`.
   - **DO NOT** redesign the host or studio. Use Blender 5.2+ + MPFB2 ONLY (never Three.js for host shots).
2. **ZERO Burned Captions / Subtitles:**
   - Never burn captions, subtitles, or top progress bars onto RelateFiles videos (`build_episode.py` defaults to `captions=False`).
3. **BANNED Backgrounds / Styles (NEVER USE):**
   - ❌ **`07 Blueprint Grid`** — permanently removed.
   - ❌ **`09 Dot-Grid`** — permanently removed.
   - ❌ **Plain black / solid flat dark backgrounds** — never use!
4. **FREE-ONLY Audio:**
   - Voiceover: `scripts/fish_tts.py` (**`s3-pro-free`** default → **`s2.1-pro-free`** backup → **`edge-tts`** final fallback). **Never call paid models.** Always single-take uncut narration.
   - Auto lip-sync: `scripts/lip_sync_rhubarb.py` (**Rhubarb v1.14.0**, `--recognizer phonetic` — English & Hinglish).
   - BGM: `scripts/build_bgm_pack.py` (5 CC0 procedural tracks, sidechain auto-ducked, `-14 LUFS`).

---

## Approved Visual Scene Palette (Confirmed By User)

| Priority | Scene Type | Engine / File | When To Use |
|---|---|---|---|
| **PRIMARY** | **3D Studio Host** (`Set A` / `Set B`) | `studio/relatefiles_studio.blend` v6 + `studio/render_studio_shots.py` | Hooks, transitions, explanations, twists, conclusions (alternate `Cam_A/B` & `Cam_C/D`!). |
| **PRIMARY** | **`01` Vox Paper Collage** | `pipelines/2d_skills/vox/build.py` (**Node 22**) | Mystery questions, geography, red-yarn map stories, paper cut-outs + highlighter swipe! |
| **PRIMARY** | **`05` Map-Route 3D** | `pipelines/2d_skills/map-route/build.py` (**Node 22**) | Real-world travel, routes, locations, distance & ETA reveals! |
| **EXPLAINER** | **`11` Hand-Drawn 2D Doodle** | `skills/doc-video-to-2d-animation/scripts/doodle.py` & `render.py` | Historical reenactments, concepts, *"how X works"* flat illustrated scenes! |
| **OCCASIONAL** | **`08` Cream Graph + Highlight** | `scripts/render_evidence_cards.py` (`style: highlight_doc`, `bg_cream_graph.jpg`) | Declassified records, key quote/fact highlight sweep + crimson stamp slam! |
| **OCCASIONAL** | **`10` Newsprint Polaroid** | `scripts/render_evidence_cards.py` (`style: polaroid`, `bg_newsprint.jpg`) | Archival portraits/objects dropping in with pushpin + typewriter date! |
| **ON-DEMAND** | **`12` Framed Red Circle** | `scripts/render_evidence_cards.py` (`style: red_circle`) | Real photos zoomed with animated crimson ring callout! |
| **ON-DEMAND** | **`02` Breakdown 3D** | `pipelines/2d_skills/breakdown/build.py` (**Node 22**) | Exploded 3D layer teardown of gadgets/machines/devices! |
| **ON-DEMAND** | **`03` Graph Paper Chart** | `pipelines/2d_skills/graph/build.py` (**Node 22**) | Clean editorial cost/growth curve + live ticking counter! |
| **EVIDENCE** | **Real Photos Explained** | `scripts/auto_extract_evidence.py` (video frame crop + Wikipedia PD) | Direct photo-based explanation matching user's reference documentaries! |

*(Note: `04 Kurzgesagt` needs frame-timing check before use; `06 Anthropic` heavy shader should run on Colab/Kaggle GPU only.)*

---

## Creator Tactile Background Library (`assets/creator_backgrounds/`)
Fetched via `python3 scripts/fetch_creator_backgrounds.py --out assets/creator_backgrounds` (100% CC0 **Poly Haven** 2K textures + procedural paper):
- `bg_walnut_desk.jpg` · `bg_dark_wood_table.jpg` · `bg_deep_wood.jpg` · `bg_dark_planks.jpg`
- `bg_concrete_wall.jpg` · `bg_grey_plaster.jpg` · `bg_brown_leather.jpg` · `bg_linen_fabric.jpg`
- `bg_cream_graph.jpg` (`08`) · `bg_newsprint.jpg` (`10`)

---

## Character Animation & Mocap Library (`animations/`)
- **Commercial-Safe (141 clips, Run `52044595982`):** `95 CMU BVH` (45 storytelling, conversation, thinking seated, shrug, wave, point, laugh, sitting) + `46 Quaternius CC0` (`Sitting_Talking_Loop`, `Sitting_Idle_Loop`, `Idle_Talking_Loop`, etc.).
- **Retargeter:** `scripts/retarget_mocap.py --target-rig Host_Desk_Rig --input <bvh/fbx> --upper-body-only` (locks legs seated!).
- **Mixamo-ready Host:** `relatefiles_host_mixamo.fbx` (Run `51971906356`, artifact `relatefiles-character-51971906356`). Checklist: `animations/MIXAMO_CHECKLIST.md`.
- **Isolated NC R&D fetcher (never use in monetized uploads):** `scripts/fetch_nc_test_mocap.py`.

---

## End-to-End Production Command Sequence
```bash
# 1. Tactile CC0 creator backgrounds (NO blueprint / NO dot-grid / NO plain black!)
python3 scripts/fetch_creator_backgrounds.py --out assets/creator_backgrounds

# 2. Evidence photos (source video timestamp crop + Wikipedia PD photos)
python3 scripts/auto_extract_evidence.py --video <ref.mp4> --cues cues.json --wiki "Topic Name" --out assets/evidence_photos

# 3. CC0 BGM + SFX packs
python3 scripts/build_bgm_pack.py --out assets/bgm_pack
python3 scripts/build_sfx_pack.py --out assets/sfx_pack

# 4. Build full detailed episode (Node 22 for Vox/Map-Route/Breakdown/Graph, Blender v6 studio, ZERO captions!)
python3 scripts/build_episode.py \
  --manifest episodes/<ep>/episode.json \
  --studio studio/relatefiles_studio.blend \
  --bgm assets/bgm_pack/dark_mystery_drone.wav \
  --out out/<ep>
```
**GitHub Actions Workflows (on `main`):**
- `rf-build-studio.yml` — Rebuild dual-set studio + Mixamo `.fbx/.glb/.blend` export
- `rf-extract-evidence.yml` — Extract frames from huge reference videos
- `rf-fetch-animations.yml` — Fetch/cache 141 commercial-safe mocap clips
- `rf-fetch-backgrounds.yml` — Fetch/cache 10 real CC0 Poly Haven + paper creator backgrounds
- `rf-preview-2d-styles.yml` — Preview 2D skills gallery
- `rf-produce-episode.yml` — Full end-to-end episode production (Node 22 + Blender 5.2.6 + Rhubarb + ZERO captions!)
