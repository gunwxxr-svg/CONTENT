# RelateFiles — Complete Hybrid Documentary Studio (`relatedfiles`)

Turnkey **2D + 3D hybrid documentary system** built directly from the inspected *Willpower Star* sprite sheets (`g01`–`g08.jpg`), the **`doc-video-to-2d-animation`** skill, **Sculta** prop blueprints, and **Blender 5.2+ + MPFB2** dual-set narrator studio!

## Key Components
- **`studio/build_studio.py`** — Builds **`relatefiles_studio.blend`** with BOTH signature sets:
  - **Set A:** Desk, boom arm + Shure SM7B mic, glass of water, poster collage wall (`Cam_A_Desk_Front`, `Cam_B_Desk_Side34`)
  - **Set B:** Plush crimson sofa, vertical acoustic wood slats, glowing amber vertical LED tubes, burgundy curtain, side lamp, blue neon accent (`Cam_C_Couch_Front`, `Cam_D_Couch_Side34`)
  - Fixed **MPFB2 Narrator Host** (glasses frame, dark polo, `acting.py` seated rest-axis pose, hand gestures, breathing, blinks, talking jaw)
- **`studio/sculta/studio_props.sculta`** — Declarative Sculta-Pipe hard-surface studio props blueprint
- **`skills/relatefiles-doc-director/`** — Custom master orchestration skill (`SKILL.md`, `studio_camera_bible.md`, `documentary_pacing_spec.md`)
- **`skills/doc-video-to-2d-animation/`** — Hand-drawn 2D scenes + `video_to_toon.py` converter (`exoticmxsic-animation.zip`)
- **`pipelines/2d_skills/`** — `/vox`, `/kurzgesagt`, `/breakdown`, `/map-route`, `/graph`, `/anthropic`
- **`scripts/extract_evidence_frames.py`** — Pulls REAL documentary evidence photos + contact sheets straight from any source video!
- **`scripts/assemble_doc.py`** — Stitches 3D Studio + 2D Animation + Evidence Photo Ken Burns cards + uncut single-take **FREE Fish Audio** VO (`s3-pro-free` → `s2.1-pro-free` → `edge-tts`) at `-14 LUFS`!

## GitHub Actions Workflows (Triggered From `main`)
1. **`RelateFiles — Build Dual-Set 3D Studio`** (`rf-build-studio.yml`) — Builds `relatefiles_studio.blend` + renders ALL 4 camera angles into `studio_contact_sheet.jpg`!
2. **`RelateFiles — Extract Evidence Photos`** (`rf-extract-evidence.yml`) — Extracts real documentary photos + contact sheet from any source video uploaded to a Release tag!

See [`skills/relatefiles-doc-director/SKILL.md`](skills/relatefiles-doc-director/SKILL.md) for the complete scene-by-scene recipe.
