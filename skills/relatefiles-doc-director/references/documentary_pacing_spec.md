# RelateFiles — Documentary Pacing & Hybrid Visual Spec

Measured directly from `g01.jpg`–`g08.jpg` (`31:00` full documentary reference).

## Core Alternating Rhythm (5–12 Second Beats)
Never stay on one visual mode longer than ~15 seconds. Alternate cleanly:
1. **3D Studio Host (`~35–45%` of runtime):**
   - `Cam_A` for clear narration & setup.
   - `Cam_B` for sharp twists, shocking stats, or direct questions.
   - `Cam_C` / `Cam_D` (Red Couch Lounge) for deeper chapters, storytelling, & finale.
2. **Real Evidence Photos / Articles (`~25–30%`):**
   - Extracted straight from source video via `scripts/extract_evidence_frames.py`.
   - Slow Ken Burns zoom (`1.00 → 1.08`), subtle dark vignette, optional red highlight strip on key quoted lines (`00:00:10` style!).
3. **2D Animated Explainers / Toon Conversions (`~25–35%`):**
   - Hand-drawn `doc-video-to-2d-animation` scenes (`doodle.py` / `render.py` / `video_to_toon.py`).
   - Structured visual diagrams from `pipelines/2d_skills/` (`/vox`, `/kurzgesagt`, `/breakdown`, `/map-route`, `/graph`).
   - Crisp **Chapter Title Cards** (e.g., `CHAPTER 2 — ...`) every 4–6 minutes with subtle ambient riser SFX.

## Tone & Audio Consistency
- One continuous single-take voiceover per section (`s3-pro-free` → `s2.1-pro-free` → `edge-tts`).
- Duck documentary ambient bed softly (`0.12–0.18`) beneath VO, total mix normalized to **`-14 LUFS`**.
- Short-form daily Reels/Shorts (`1080×1920`, *Professor of How* style): faster **2–5s** visual beats, vertical studio crop (`Cam_A`/`Cam_B` tight framing) + fast 3D cutaway props.
