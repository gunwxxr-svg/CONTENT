# Hardtorelate Studio — Permanent Production Rules

> **Always follow these rules for EVERY new Hardtorelate script/episode.**

## 1. Voiceover (STRICT FREE-ONLY + Multi-Character Hindi Accent)
- **Models allowed ONLY:** `s3-pro-free` (default) → `s2.1-pro-free` (backup) → `edge-tts` Hindi (`hi-IN-MadhurNeural` / `hi-IN-SwaraNeural`) as final free fallback. **NEVER use paid Fish Audio models.**
- **Language & Delivery:** Natural **Hindi / Hinglish accent** with energetic Desi comedy storytelling cadence (*Not Your Type / Hardtoons* energy).
- **Multi-Character Casting:** Every speaking character gets a **distinct public Hindi voice ID** mapped in [`voices.json`](voices.json) — narrator (`red`), best friend (`gyani`), stern `principal`, `rocky`/bully, `teacher`/`mummy`, `papa`, `peon`, etc. *(Never clone private real-creator voices without permission.)*

## 2. Unlimited Characters, Animals & Props (Build On Demand!)
- Never limit a story to the default 13 characters.
- Whenever a script mentions a new person, role, monster, or **animal** (crow, dog, cow, monkey, lizard, cat, pigeon, etc.), **add it directly in code** inside `custom_chars/<module>.py` (extending Red's exact skeleton with bold `#120508` outlines + hard-edged shadow shade) and add any new hand prop to `studio/scripts/props.py` or custom SVG helpers.
- High detailing required: distinct silhouette, hair/hat/glasses/mustache, uniform/clothes texture lines, expressive eyes/brows/mouths.

## 3. Every Scene Gets A Brand-New Detailed Background (`custom_bgs/`)
- Never lazily reuse an unrelated background. Every new location/beat in a script gets its own freshly painted layered background module in `custom_bgs/*.py`.
- Follow all **7 mandatory art rules** (`studio/references/backgrounds.md`):
  1. Flat fill + one hard-edged shadow side + thin dark outlines (`2–4 px`, thinner than characters).
  2. One big directional light shape (spotlight, window rays, bulb glow, fire).
  3. Hand-made marks (`ticks`, bricks, stains, cracks, speckle).
  4. Slightly crooked perspective vanishing toward a center point.
  5. At least **3 story-telling props** + grounded contact shadows.
  6. 3 depth layers (low-contrast far background, middle set, dark foreground frame/vignette).
  7. Subtle paper grain over everything (`compose`).

## 4. Living Background Gags ("Chull" Rule!)
Every scene must feel **alive and mischievous**, not dead wallpaper:
- Include **continuous small ambient/comedy actions behind the main character**:
  - Background student peeking from a doorway & hiding quickly
  - Friends poking each other or passing a secret chit
  - Flying paper airplane / chalk dust / swaying notice paper / ticking clock / spinning ceiling fan
  - Tiny animal gag (crow flapping outside window, wall gecko peeking, stray dog trotting past gate)
  - Rising chai steam, flickering bulb, drifting spotlight dust motes
- Animate ambient/background "chull" loops **on ones (24 fps)** while keeping main character pose/mouth snaps **on twos (12 fps)**.

## 5. Motion, Pacing & QA (`motion-direction/SKILL.md`)
- **Shot length:** median `1.0–2.9 s`, **`10–35%` fast cuts `< 1 s`** (punchlines, inserts, reaction snaps).
- **Stillness before punchline:** hold `0.5–1.0 s` before the big reveal, then snap to extreme expression / `speedburst`.
- **Host returns:** change framing or starting pose every time `red` returns.
- **Shot variety:** never more than 2 identical shot sizes in a row; mix wide, medium, close-up, insert, and over-shoulder.
- **Subtitles:** crisp bold white + thick dark outline, **`>= 5%` frame height** (`38 px @ 720p`), max 2 lines, above bottom `6%`.
- **Always run `motion-direction/scripts/check.py`** after every episode render.

## 6. Reference Visual Style
- Derived from `desi-toon-style.skill` (7 full storyboard sheets, 11 hero refs, 6 cast refs, 9 background refs) + `toon-motion-direction-v4`.
- Output format: `1280×720`, `24 fps`, H.264 `yuv420p`, AAC audio normalized to `-14 LUFS`, ending on a clean `TO BE CONTINUED..` or moral punch card.
