# Zack D Films — Measured Production Spec (From 7 Reference Videos)

Generated from real frame-by-frame contact sheets & `ffprobe` analysis extracted via GitHub Actions (`.github/workflows/extract-frames.yml`). See [`report.md`](report.md) and [`sheets/`](sheets/).

## Quantitative Baseline

| Video | Topic | Res | FPS | Duration | Hard Cuts (>0.30) | Visual Style Highlights |
| --- | --- | --- | --- | --- | --- | --- |
| `WA0004` | Airplane bathroom ashtray | 720×1280 | 29.97 | 30.20s | 1 | Custom print signs, `$4000` notice, smoke puff + fire glow, aisle whip blur |
| `WA0005` | FNaF creator origin | 720×1280 | 29.97 | 35.93s | 0 | Monitor UI/Blender wireframe textures, animatronics, foam walls, neon ceiling rings |
| `WA0006` | Mummy vocal tract 3D print | 720×1280 | 29.97 | 26.79s | 2 | CT scan cyan beam, glowing sound-wave cutaway rings, 3D printer gantry, shocked scientist |
| `WA0007` | 1964 Derby time capsule bet | 720×1280 | 29.97 | 36.70s | 0 | Macro coin/letter/iPhone UI/ticket inserts, stadium crowd, DoF close-ups |
| `WA0008` | NeverEnding Story dragon | 720×1280 | 29.97 | 37.27s | 1 | Steel skeleton → iridescent scales → pink fur groom, 20 puppeteers + CRT monitor |
| `WA0009` | Lioness adopts antelopes | 480×864 | 29.97 | 34.77s | 0 | Rigged wildlife, savanna grass scatter, neon outline + floating numbers (`2`, `5`) |
| `WA0010` | Barry & Colin taxi reunion | 720×1280 | 29.97 | 52.75s | 0 | Same lead aged, crying acting, flashback dissolves, aerial 3D map with red pin arrows |

## 8 Core Production Rules (Match This Exact Feel)

1. **Camera Flow Over Hard Cuts:** Hard cuts (`>0.30`) are `0–2` per entire short! Replace jump-cuts with **smooth camera whips, push-ins, orbital glides, motion blur, and flashback cross-dissolves**.
2. **Vertical Framing & Captions:**
   - Render at `1080×1920` (or `720×1280` draft), `30 fps`, `aac 44100 Hz`.
   - Captions: **bold clean white sans-serif, sentence-case, 1–4 words**, subtle dark shadow/outline, centered at **~70–75% height** (lower third). Keep faces/props clear of that band.
3. **Every Video Needs Macro Insert Props:** Almost every short relies on **2D graphic textures on 3D hero props** (phone screen UI, ID badge, betting slip, computer monitor, warning sign, handwritten letter, newspaper, blackboard). Build a small Python/Canvas texture generator for crisp legible props!
4. **Exaggerated Key Expressions:** Shock (hands on head, wide jaw), crying/emotional frown, smirk — subtle realism reads flat on mobile.
5. **Visual Callouts (Signature VFX):**
   - Inverted-hull **neon outline highlight** + **floating numbers** (`WA0009`) — already supported in `pipelines/blender/template/fx.py`!
   - **Glowing cutaway waves / X-ray beams** (`WA0006`) — emissive ring/fresnel shaders.
   - **Aerial map + 3D red pin arrows + green house highlight** (`WA0010`) — super easy procedurally in Blender or Three.js!
6. **Lighting & Depth of Field:** Soft warm key + cool rim light, shallow DoF on close-ups, subtle bloom on screens/fire/cyan holograms, motion blur on fast moves.
7. **Branded Channel Cameo (Optional Signature):** Recurring character shirt, vehicle decal, or background sticker with channel branding (`X D FILMS`).
8. **Sound Design Stack:** Tight voiceover (~2.5 words/sec) + mood BGM (smooth crossfades, ducked under VO) + **Foley SFX** synced to every action (switch click, printer hum, camera whip whoosh, fire crackle, car door, roar).
