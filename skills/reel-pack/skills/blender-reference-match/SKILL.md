---
name: blender-reference-match
description: Reference image, photo, concept art, or video-frame matching workflow for Blender 5.3. Runs structured Reference Analysis, camera matching, tiered geometry (silhouette -> panel breaks -> greebles), lighting/material alignment, and a screenshot comparison loop before final delivery. Use whenever the user shares a reference image, reel frame, or asks to recreate/match a visual look.
license: MIT
metadata:
  author: video-studio-pro-upgrade
  adapted_from: arjun988/blender-skills
  version: "1.0.0"
---

# Blender Reference Match (5.3)

Use this skill whenever the user attaches a reference image, concept render, or video frame and wants a matching Blender scene.

## Mandatory Order (Do Not Skip)

1. **Phase 0 — Reference Analysis (Before Touching Blender):**
   Read [references/reference-analysis-template.md](references/reference-analysis-template.md) and write a brief extracting:
   - Subject & major silhouette masses
   - Proportions & real-world scale (1 unit = 1 m)
   - Camera angle, height, and focal feel (wide 24–35 mm vs normal 50 mm vs tele 85 mm+)
   - Key/fill/rim light directions, temperatures, and atmosphere/fog density
   - Material contrasts (rough vs mirror-wet, dark vs light, emissive colors — 5–8 hex swatches)
   - Unique hero details (signs, cables, puddles, vents, decals)

2. **Phase 1 — Camera & Scale Lock First:**
   Match camera framing (`TRACK_TO` target + lens) against the reference BEFORE adding micro-detail. Wrong camera lens/angle makes every subsequent layer look off.

3. **Phase 2 — Three-Tier Geometry:**
   - **Tier 1 (Blockout):** Primary masses & proportions. Verify silhouette with `look` or `review_shots.py`.
   - **Tier 2 (Panel Breaks / Architectural Depth):** Recesses, ribs, window frames, trims, bevels (`break 90 deg corners`).
   - **Tier 3 (Hero Props & Greebles):** AC units, cables, vents, crates, street props, decals. Run `blender-asset-qa/scripts/qa_check.py`.

4. **Phase 3 — Materials, Lighting & Mood:**
   - Use `blender-pbr-materials` + `blender-time-of-day` (`scene_mood.py`) + `blender-weather-fx` (`surface_weather.py`, `precipitation.py`) for Blender 5.3.
   - Keep emissive lights separate from structural materials.
   - Keep `AgX` (`AgX - Punchy` or `- Base Contrast`) active.

5. **Phase 4 — Screenshot Compare Loop (Max 3 Passes):**
   - Render preview still (`blender-rendering/scripts/render_batch.py --preset preview`) or MCP `look`.
   - Compare side-by-side against the reference using [references/visual-match-checklist.md](references/visual-match-checklist.md).
   - List top 3 gaps, fix them, re-render, and stop only when `>= 8/10` categories are `Match` or `Close` and no auto-fail condition triggers.

## Detailed Guides
- Full workflow & troubleshooting table: [references/reference-image-match.md](references/reference-image-match.md)
- Structured brief template: [references/reference-analysis-template.md](references/reference-analysis-template.md)
- Pass/fail scoring rubric: [references/visual-match-checklist.md](references/visual-match-checklist.md)
