# Cloud Sharding, 16:9 YouTube Mode, Free Fish Audio & Production Pitfalls

This guide captures every lesson learned in real multi-character cloud renders so you go straight from **script -> verified GitHub Cloud render -> no-login `.mp4` link** in ~6-10 minutes instead of 90+ minutes of retries.

---

## 1. Never Render Locally — Always Use Parallel GitHub Cloud Shards

Rendering headless 3D Three.js + Remotion on a local PC or Termux (`~4-5 s/frame` under software GL) stalls or takes `90+ minutes` for a 40s video.

Always configure `reels/<project-slug>/reel.json` for cloud sharding (supported automatically up to `20` shards by `.github/workflows/render.yml` + `scripts/render_reel.py`):

```json
{
  "skill": "animated-shorts-kit",
  "aspect": "9:16",
  "look": "full",
  "voice": "fish:<reference_id>",
  "fish_model": "s3-pro-free",
  "shards": 16,
  "workers": 2
}
```

- **Short / Reel (`9:16`, `1080×1920`)**: `"aspect": "9:16"`, `"shards": 16`
- **YouTube Full Video (`16:9`, `1920×1080`)**: `"aspect": "16:9"`, `"shards": 16` (or `20` for 60s-180s videos)
- **Look Tier**: ALWAYS use `"look": "full"` for final videos (brush ink weighting + face key/rim lighting). Only use `"lite"` for internal test stills if explicitly needed.
- **SwiftShader Guardrails** (already wired into the engine — do NOT break):
  - `Video.tsx`: `<EffectComposer multisampling={0}>` (MSAA stalls SwiftShader).
  - `look.ts`: shadow map size `<= 2048` (`4096` causes SwiftShader OOM/timeouts).
  - `render_reel.py`: `--gl=swangle --timeout=240000 --concurrency=2` (4 tabs triggers 33s Frame-0 timeouts).

---

## 2. YouTube Widescreen (`16:9`) vs Shorts (`9:16`) Camera & Captions

Setting `"aspect": "16:9"` in `reel.json` automatically configures:
1. `Root.tsx`: `1920×1080` (`Preview`: `960×540`).
2. `camera.ts` + `check_framing.ts`: `HW_K = 0.42` for `SINGLE` (`ECU/CU/MCU/MS`) shots so close-up faces don't magnify 3× vertically and crop chins/hats.
3. `Video.tsx`: lower-third caption position (`85%` height instead of `70.3%`) and height-normalized stroke/font size (`height / 1080 * 0.88`).
4. `ink.ts`: outline thickness and DOF `pxScale` scaled from the short edge (`min(w, h) / 1080`) so line weights look identical in `16:9` and `9:16`.

**16:9 Composition Tips**:
- Place two speaking characters `1.2 m – 2.6 m` apart along X (`x = -1.1` and `x = +1.1`) so medium/two-shots use the widescreen width naturally without empty dead zones.
- Show midground/background story props (monitors, boards, vehicles, shelves) beside subjects in `16:9` — horizontal frames reward environmental storytelling!

---

## 3. Fish Audio Free Models Only + Character Voice Lookup (`tools/fish_voices.py`)

This pipeline **strictly enforces Fish Audio FREE models** by default (`resolve_fish_models()` in `code/tools/fish_voices.py`):

| Preferred Tier | Requested Alias | Exact Header Sent | Notes |
|---|---|---|---|
| **Primary (Default)** | `s3-pro-free` / `s3-pro` | `s3-pro-free` | Best expressiveness, verified HTTP 200 free on Hindi + English |
| **Fallback / S2 Family** | `s2.1-pro-free` / `s2.5-pro` / `s2-pro` | `s2.1-pro-free` | Verified HTTP 200 free S2-family voice (`s2-pro-free` is paywalled HTTP 402, auto-routed cleanly) |

> Any non-`-free` model string is automatically mapped to its verified free equivalent (`s3-pro-free` / `s2.1-pro-free`) unless `FISH_ALLOW_PAID=1` is explicitly exported. Paid models are NEVER billed by accident.

### Finding Character Voices (Oggy, Cartoon, Narrator, etc.)
Run from `skills/animated-shorts-kit/code/` (requires `FISH_API_KEY` env var or `.hardeep-studio.json` / `~/.config/hardeep-studio/config.json`):

```bash
# Search and live-test public community voice models on Fish Audio Free
python tools/cloud_studio.py --search "Oggy" --limit 8

# Quick 2-second voice demo MP3 using s3-pro-free
python tools/cloud_studio.py --demo <reference_id> "नमस्ते भाई!" --model s3-pro-free --out sample.mp3
```

### Multi-Character Dialogue or Single Narrator in `script.json`
Single voice with custom Fish Audio ID:
```json
{
  "lang": "hi",
  "voice": "fish:<reference_id>",
  "fish_model": "s3-pro-free",
  "lines": [
    {"text": "आज हम एक कमाल की कहानी देखेंगे!", "pause": 0.4}
  ]
}
```
Multi-character alternating voices (`voices` map):
```json
{
  "lang": "hi",
  "fish_model": "s3-pro-free",
  "voices": {
    "oggy": "<oggy_ref_id>",
    "narrator": "<narrator_ref_id>"
  },
  "lines": [
    {"speaker": "narrator", "text": "[excited] भाई ध्यान से सुनो!", "pause": 0.3},
    {"speaker": "oggy", "text": "[sighs] अरे यार, फिर से वही गड़बड़?", "pause": 0.4}
  ]
}
```
**Emotion / Prosody Tips**: `[excited]`, `[whispers]`, `[laughs]`, `[sighs]`, `[calm]`, `[nervous]` inline in `text` work natively on `s3-pro-free` and `s2.1-pro-free`. Use Devanagari `।` or `,` / `...` for clean breathing rhythm.

---

## 4. Production Pitfalls & Mandatory Pre-Flight Checks

Every single item below caused a broken/wasted render in real production tests. Avoid all of them BEFORE pushing to GitHub:

1. **White Void / Missing Walls (`solids.ts` Must Enclose ALL 4 Sides + Ceiling)**
   - Never leave an open South side (`+Z`) or tiny walls in indoor/hall sets. Even if you intend cameras to face North (`-Z`), whip pans, reaction reverse-angles, and wide lenses (`fov=54`) look South/East/West/Up.
   - Build room walls way outside hero bounds (e.g. `64m × 58m`, South wall at `z = +48`, North wall at `z = -18`, ceiling `y >= 9m`) AND put **Floor, Ceiling, North/South/East/West walls, pillars, and big furniture** inside `solids.ts` (`SOLIDS`).
   - Run `check_framing.ts` + `check_logic.ts` — ANY `CAMIN` or `OCCL` failure must be `0` errors before cloud render!

2. **Avoid `'WS'` Inside Enclosed Rooms**
   - `'WS'` defaults to elevated angle (`el = 14°`), pushing the camera close to the ceiling (`y = 5m–9m`) or behind ceiling beams/walls.
   - Indoors, prefer `'FS'` or `'MS'` with `"fov": 46..48`, `"el": 4..9`, and `"pull": 1.0..1.15`.

3. **Never Mix Distant Z Actors in One `sub` Group Shot**
   - Putting Actor A at `z = 0` and Actor B at `z = 10` in the same `sub: ['char:a', 'char:b']` forces `solveFit` to pull the camera backward ~`15m` — straight through the back wall!
   - Keep grouped characters within `<= 3m` depth of each other, or cut cleanly between close-ups/reverse-angles.

4. **Structural Pillars Must Never Overlap Wall Signs / Canvas Boards**
   - If you place framed posters, TVs, or noticeboards on walls, ensure decorative wall columns sit on non-overlapping X/Z intervals.
   - Inside HTML5 Canvas textures (`512×512`), keep headings `<= 22px–24px` with generous horizontal padding so titles never clip off the edges.

5. **Only Use Valid `Who` Character Types (`charparts.ts`)**
   - TypeScript (`tsc --noEmit`) rejects unknown character roles (e.g. `'mechanic'`, `'student'`).
   - Only use the 22 valid `Who` literals in `src/engine/chars/charparts.ts`: `'goldman'`, `'woman'`, `'man'`, `'grandma'`, `'youngman'`, `'youngwoman'`, `'shopper'`, `'shopper2'`, `'kid'`, `'magee'`, `'preacher'`, `'rancher'`, `'cop'`, `'teen'`, `'judge'`, `'gamer'`, `'boss'`, `'george'`, `'georgepj'`, `'george47'`, `'prof'`, `'anne'` — and customize colors/hair/hats via `LOOKS` overrides or stage options.

6. **Monotonic `seq()` Keyframes & Exact Devanagari Word Cues (`W` / `T`)**
   - All `[time, value]` keyframes in `seq()` MUST be strictly increasing in time (`t0 < t1 < t2`).
   - Every word passed to `W(shot, word)` or `T(shot, word)` MUST exist verbatim in `script.txt`!
   - Hindi Devanagari (`\u0900-\u097f`) works cleanly in `clock.ts` and `tools/timeline.py` + `NotoSansDevanagari-Variable.ttf`, provided `script.txt` and `timeline.ts` match spelling (avoid curly quotes inside words).

7. **Local Fast Pre-Check + Fast Cloud Verification**
   - Never guess if gates pass! Remember locally you can verify Python syntax (`py_compile`) cleanly, and GitHub Actions Stage 1 (`prepare-stick`) automatically runs `voice_multilang.py`, `timeline.py`, `tsc --noEmit`, `check_logic.ts`, and `check_framing.ts` in ~45 seconds BEFORE spawning 16 render shards — failing fast if anything is broken!
   - After CI succeeds:
     1. Inspect the **lightweight `< 1.5 MB` contact sheet artifact** (`x-supreme-sheets-*`, `sheet_00..NN.jpg` + `<name>.sheet.jpg`) to confirm zero white voids, zero cropped faces, clean Devanagari captions, and good prop visibility.
     2. **Do NOT download the large `.mp4` onto Termux** (unless user asks).
     3. Give the user the **public, zero-login GitHub Release download URL**:
        `https://github.com/<owner>/<repo>/releases/download/reel-<slug>/<slug>.mp4`

8. **Use Procedural `music_procedural.py` & `sfx_procedural.py` (Zero Missing `assets/sfx_dl/`)**
   - Starter `tools/sfx.py` and `tools/sfx_dense.py` reference local `assets/sfx_dl/` packs that are NOT checked into cloud CI, and starter `tools/music.py` strips non-ASCII Devanagari words.
   - Always adapt `tools/music_procedural.py` and `tools/sfx_procedural.py` into `reels/<slug>/music.py` and `reels/<slug>/sfx.py` (100% pure `numpy`/`scipy` audio + Unicode `[\w\u0900-\u097f]` Devanagari/English cue matching).
