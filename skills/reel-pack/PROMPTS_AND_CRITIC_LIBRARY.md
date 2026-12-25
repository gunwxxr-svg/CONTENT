# Copy-Paste Prompts & Visual Critic Playbook

Paste these directly into **Antigravity**, **Claude Code**, or **Codex** inside a folder containing `AGENTS.md` and `.agents/skills.json`.

---

## Prompt 1 — Start Any Scene From Scratch (Stage 0-1 + Dual Reference)

```text
Read BLENDER_3D_PIPELINE.md, skills/blender/blender-reel-pro-playbook/SKILL.md, and
skills/blender/blender-8layer-reel/SKILL.md first.

Build [DESCRIBE YOUR SCENE, e.g. "a narrow cobblestone rain alley in Mumbai at twilight"]
in Blender 5.3 using Python only (zero external downloads unless procedural/packed).

Create projects/<slug>/ with:
- config.py (all user-editable dimensions, colors, sign texts, rain/fog, camera lens)
- scene.py (with set_state(layer, t) + --layer N --out <abs_path> flags)
- layers/l01_blockout.py .. l08_air.py

RULE: Build Layer 1 ONLY right now:
1. Lock a portrait 1080x1920 camera framing (sensor_fit='HORIZONTAL'), physical 3D walls/floor
   (no flat 2D bump shortcuts), and shadowless AO studio clay if Stage 1 has no harsh sun.
2. Run skills/blender/blender-asset-qa/scripts/qa_check.py --profile render (require 0 errors).
3. Render full preview AND a 3-row zoomed crop sheet (hero relief, horizon/far wall, road props).
4. Stop and ask for my approval before starting Layer 2.
```

---

## Prompt 2 — Build Layer `N` & Verify Zoomed Crops + Visual Critic

```text
Layer [N-1] is approved. Now implement ONLY Stage [N] in layers/l0[N]_*.py without changing
the framing or breaking earlier collections.

Strict steps:
1. Run qa_check.py --profile render (fix all floaters, non-manifold edges, or z-fighting).
2. Render the exact same camera frame at Stage [N-1] vs Stage [N] side-by-side (`l0N_vs_ref.png`)
   AND a 3-zone 100% zoomed close-up crop comparison (`l0N_crops_vs_ref.png`).
3. Spawn an independent `visual-critic` subagent using the Strict Scope Critic prompt below
   (max 3 fix iterations; if still failing after 3 rounds, stop and consult me).
4. Inspect both PNGs directly and show me the comparison + Critic score before continuing.
```

---

## Prompt 3 — Strict-Scope Visual Critic Subagent Prompt

```text
You are an independent strict Visual Critic evaluating Blender Stage [N] ONLY ([EXACT STAGE GOAL,
e.g. "Stage 4: procedural cracks, brick weathering & mortar grit ONLY — ignore lighting/fog/rain"]).

Inspect BOTH attached images:
1) Full side-by-side frame (`l0N_vs_ref.png`)
2) 3-zone zoomed crop sheet (`l0N_crops_vs_ref.png`)

Rules:
- Score out of 10 (PASS requires >= 9.0/10 with zero structural defects).
- Explicitly check for: flat 2D bump shortcuts, floating props, pinched road/curb depth,
  washed-out albedos, missing beveled brick/mortar grooves, and horizon cutoff.
- NEVER demand features from later stages (e.g., do not ask for Stage 6 neon or Stage 7 rain in Stage 3).
- Return: Verdict (PASS/FAIL), Score (X/10), numbered exact spatial fixes (x/y/zone) if FAIL.
```

---

## Prompt 4 — Turn Rendered Stages Into a Viral HyperFrames 9:16 Reel

```text
Read HYPERFRAMES_REEL_PIPELINE.md, ui-ux-pro-max, gsap-plugins, transitions-dev,
motion-design, and hyperframes/references/{spec,look,motion,captions,sound}.md.

Create a 9:16 (1080x1920 @ 30fps) HyperFrames explainer/transformation reel using my
rendered Stage 0..8 assets:
- Full-bleed edge-to-edge 3D backdrops + lower Telemetry Dock (`y=1276..1584`) so there is
  ZERO empty bottom space, keeping captions cleanly around y=1110..1236.
- GSAP 3.14.1 (`DrawSVG`, `MorphSVG`, `MotionPath`, `ScrambleText`) + custom seam transitions
  (steel doors, aperture shutter lock, luminance beam wipe, glitch shake + error scan).
- If voiceover uses Hindi/Hinglish with Gemini TTS (`gemini-3.8-flash-lite-tts`), write
  spoken Hindi words in Devanagari inside `script.json.text` and Hinglish in `display`.
- Peak-sync rotated SFX (`peak_s + 0.033s`) and validate via
  `hyperframes check --json --safe-zone reels` (0 errors, 0 warnings).
- Inspect rendered snapshots via `read_file` and start `hyperframes preview` on localhost
  for my review BEFORE running final MP4 render.
```

---

## Prompt 5 — Instagram Caption + Keyword Auto-DM Copy (`ig-caption` + `ig-dm`)

```text
Read skills/instagram-agent-skill/skills/ig-caption/SKILL.md and
skills/instagram-agent-skill/skills/ig-dm/SKILL.md.

Topic: [YOUR REEL TOPIC]
Single CTA Keyword: GUIDE
Destination Link: https://github.com/InvincibleXray/blender-3d-asset & https://pdfpage.tools/3d

Generate:
1. 3 scored hook lines (run hookscore.py if available).
2. A feed-safe Instagram caption where the first 125 chars deliver concrete curiosity and the
   ONLY CTA in the caption body is "Comment GUIDE" (put extra bio context in Pinned Comment).
3. Lint with `python caption.py caption.txt` (<= 5 hashtags, 0 slop words via humanize.py).
4. Exact 2-message Auto-DM flow (`Message 1`: immediate link with 0 gate + optional 4-word
   follow-up question) ready to paste into ManyChat.
```
