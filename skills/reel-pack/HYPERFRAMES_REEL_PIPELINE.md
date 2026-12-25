# HyperFrames 9:16 Explainer & Reel Production Pipeline

> Built by combining **`hyperframes`** + **`ui-ux-pro-max`** + **`gsap-core / timeline / plugins`** + **`transitions-dev / polish / ui-generation`** + **`motion-design` (LottieFiles)** + **`ffmpeg-skill` / `real-sfx` / `earshot`**.

---

## 1. Layout Architecture (`1080×1920`, Zero Dead Void)

A common mistake in 9:16 Reels is shrinking cards into the top half (`y=270..1080`) and leaving the bottom `676px` (`y=1244..1920`) pitch black. Instead, structure every composition in **4 explicit Z-layers**:

| Layer | `z-index` | Y-Band / Coverage | Role |
|---|---|---|---|
| **Scene Clips (`s1..sN`)** | `1` | `0..1920` Full-Bleed | Edge-to-edge living 3D `.mp4` / blurred DOF stills behind a dark readability scrim + hero UI inside `y=250..1080` |
| **Telemetry Dock (`studio-dock`)** | `12` | `y=152..230` & `1276..1584` | Camera viewfinder corners, live timecode, 28-bar voice-reactive waveform (`studio-wave.js`), & `L01..QA/8` stepper (`data-layout-ignore="true"`) |
| **Captions (`captions.html`)** | `22` | `y=1110..1236` (`bottom: 684px`) | Word-by-word highlighted karaoke captions (max 4 words/row, accents highlighted cyan/amber) |
| **Seam Bridges (`seam-transitions`)** | `32` | `0..1920` | Physical cross-cut mechanics (`Twin Steel Doors`, `Shockwave`, `Prism Wipe`, `Red Glitch`, `Whip Streak`, `Iris Burst`) |

---

## 2. Motion, GSAP 3.14.1 Plugins & Determinism Rules

- **Free GSAP 3.14.1 Plugins Locally Bundled:** Register `DrawSVGPlugin`, `MorphSVGPlugin`, `MotionPathPlugin`, `ScrambleTextPlugin`, `SplitText`, and `CustomEase` cleanly in `index.html`.
- **Never `requestAnimationFrame`:** Drive all custom waveforms and Three.js views strictly through `window.addEventListener("hf-seek", (e) => renderAt(e.detail.time))`.
- **Seek-Safe Mid-Timeline Reveals:** Elements starting at `style="opacity: 0"` that reveal mid-scene MUST use explicit `tl.fromTo(el, { opacity: 0 }, { opacity: 1, ..., immediateRender: false }, t)` — otherwise forward-seeking in HyperFrames can skip the opacity transition.
- **No Blur on Video:** Keep CSS `filter: blur()` off `<video>` elements (render pre-blurred JPG backplates via FFmpeg instead so scrubbing stays instant).
- **Intra / Tight Keyframes:** Re-encode background loops with `-g 30` (or `-g 1` on fast wipe footage) so frame-accurate seeking never stalls.

---

## 3. Devanagari Hinglish TTS + Word-Level Sync

1. **Pronunciation Fix (`gemini-3.8-flash-lite-tts`):** Write Hindi/Hinglish narration in **Devanagari script** inside `script.json`'s `text` field (`display` stays clean Romanized Hinglish for captions). Writing Hinglish solely in Roman letters shifts Gemini TTS toward an English accent on Hindi words.
2. **Thread Cleanup:** Use `genai.Client(http_options={"timeout": 60_000})` directly (avoid dangling `ThreadPoolExecutor` pools that can block Python shutdown on retry timeouts).
3. **Word-Level Alignment:** Run `faster-whisper` (`small.en`) per individual beat WAV, anchor English technical keywords via monotonic DP alignment (`monotone_align`), and emit `vo_timing.json` + `words.json` to drive captions + waveform bars with zero drift.

---

## 4. Peak-Aligned SFX & Mandatory QA Check

- **Audio Hygiene:** Pair `loudnorm` BGM ducking (`-20 LUFS`, dropping on accountability/fail beats) + contextual ambience beds (`bed_city.ogg` / `bed_rain.ogg`), normalize quiet SFX risers (`loudnorm=I=-16`), rotate whoosh takes so cuts never sound repetitive, and offset clip starts by `(impact_t + 0.033s) - peak_s` so sound lands 1 video frame after the visual hit.
- **Zero-Warning Quality Gate:**
  1. Run `cmd /c hyperframes check --json --safe-zone reels` — require **0 errors, 0 warnings** across `lint`, `runtime`, `layout`, `contrast`, `craft` (`>= 28px` text floor), and `audio`.
  2. Capture key frames via `hyperframes snapshot --at ... --no-end -o output/snaps` and visually inspect every PNG via `read_file`.
  3. Launch `hyperframes preview . --foreground --port 3005 --no-open` (`IsDaemon: true`) for live review before final `hyperframes render . --fps 24 --quality delivery` + `ffprobe` / `ebur128` verification.
