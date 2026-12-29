# Hardtorelate — 2D Desi Toon Animation Studio (`hardtorelate`)

- **Subs (current):** `751`
- **Format:** Narrated 2D Indian comedy-storytime animation (`1280×720`, `24 fps`, Hinglish / English)
- **Style References:** *Hardtoons* (*Hard To Relate*), *Daiyems Doodles*, **Not Your Type**, **Just Your Type**
- **Core Rule:** **Every new scene gets its own freshly painted custom background** in `custom_bgs/<scene>.py`!

## Folder Structure

```text
hardtorelate/
├── studio/                       # Full Desi Toon 2D Studio (desi-toon-style.skill)
│   ├── SKILL.md                  # Art style & rig rules
│   ├── scripts/                  # bg.py (23 scenes), hero.py (Red), crew.py (12 chars),
│   │                             # motion.py (seamless deformer), anims.py (164 animations),
│   │                             # props.py (15 props), director.py, rig.py
│   ├── assets/                   # cast-sheet, main-character-sheet, background-sheet, motion-sheet
│   └── references/               # 7 storyboards, hero poses, cast refs, backgrounds.md, animations-list.md
├── motion-direction/             # toon-motion-direction v4 (7 mandatory rules + scripts/check.py QA)
├── custom_bgs/                   # Custom per-scene painted backgrounds (auto-loaded by render_episode.py)
│   ├── README.md                 # 7 mandatory background art rules & template
│   └── chai_stall_night.py       # Working custom background example (night stall + animated steam)
├── episodes/
│   └── demo_shots.json           # Working showcase shot list demonstrating all mandatory rules
└── scripts/
    ├── render_episode.py         # Upgraded renderer (ones-layer camera + twos poses + ASS subs + check.py QA)
    ├── fish_tts.py               # Fish Audio FREE-ONLY TTS (s3-pro-free default / s2.1-pro-free backup)
    ├── free_tts.py               # Free edge-tts fallback
    └── build_sfx_pack.py         # CC0 Foley SFX generator (ffmpeg)
```

## Available Library (Ready Out Of The Box)
- **13 Characters:** `red` (main host), `gyani` (co-host), `papa`, `mummy`, `chotu`, `nun`, `teacher`, `angel`, `uncle`, `capboy`, `toad`, `ghost`, `blob`
- **164 Animations** (`studio/references/animations-list.md`): `idle` (12), `greet` (14), `talk` (22), `emotion` (31), `move` (18), `sit` (11), `do` (37), `comedy` (11), `dance` (8)
- **15 Hand Props:** `phone`, `cup`, `book`, `mic`, `broom`, `bag`, `food`, `pen`, `stick`, `flag`, `umbrella`, `balloon`, `ball`, `flower`, `gift`
- **23 Built-in Scenes** + unlimited custom per-scene backgrounds in `custom_bgs/`

## GitHub Actions Workflow (`.github/workflows/htr-render.yml` on `main`)
- **`mode: demo`** — Renders `episodes/demo_shots.json` + contact sheet + `check.py` QA report.
- **`mode: render`** — Renders any episode `shots_path` with optional **FREE Fish Audio VO** (`s3-pro-free` / `s2.1-pro-free`) + subtitles + `check.py` QA.
- **`mode: bg_preview`** — Renders preview PNGs for any background names (built-in or `custom_bgs/`).
- **`mode: sheet`** — Exports character/motion reference sheets.

## Mandatory Motion & QA Rules (`motion-direction/SKILL.md`)
1. **Ones layer** for slow zooms & ambient loops; **twos** for character poses/mouths (`35–65%` 1-frame gaps).
2. **Fast cuts:** `10–35%` of shots `< 1 s` (punchlines, inserts, gags).
3. **Stillness:** `0.5–1.0 s` hold before big punchlines.
4. **Shot variety:** No more than 2 same-size shots in a row.
5. **Host returns:** Change framing or starting pose every return.
6. **Subtitles:** `>= 5%` frame height (`38 px @ 720p`), bold white + dark outline, above bottom `6%`.
7. **Always run `motion-direction/scripts/check.py`** before delivering a full episode.
