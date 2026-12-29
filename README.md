# Hardtorelate — 2D Desi Toon Animation Studio (`hardtorelate`)

- **Subs (current):** `751`
- **Format:** Narrated 2D Indian comedy-storytime animation (`1280×720`, `24 fps`, Hinglish / English)
- **Style References:** *Hardtoons* (*Hard To Relate*), *Daiyems Doodles*, **Not Your Type**, **Just Your Type**
- **Permanent Studio Rules:** Read [`STUDIO_RULES.md`](STUDIO_RULES.md) before every episode!
  - **Voiceover:** STRICT **FREE-ONLY** Fish Audio (`s3-pro-free` default → `s2.1-pro-free` backup → `edge-tts` Hindi fallback) with **multi-character Hindi voice cast** ([`voices.json`](voices.json)).
  - **Unlimited Characters & Animals:** Add new characters/animals in `custom_chars/*.py` anytime a script needs them!
  - **Every Scene = Brand-New Detailed Background + Living "Chull" Gags** in `custom_bgs/*.py`.

## Folder Structure

```text
hardtorelate/
├── STUDIO_RULES.md               # Permanent rulebook (voices, custom chars/animals, "chull" bgs, QA)
├── voices.json                   # Multi-character public Hindi voice map (FREE s3-pro-free ONLY)
├── studio/                       # Full Desi Toon 2D Studio (desi-toon-style.skill)
│   ├── SKILL.md                  # Art style & rig rules
│   ├── scripts/                  # bg.py (23 scenes), hero.py (Red), crew.py (12 chars),
│   │                             # motion.py (seamless deformer), anims.py (164 animations),
│   │                             # props.py (15 props), director.py, rig.py
│   ├── assets/                   # cast-sheet, main-character-sheet, background-sheet, motion-sheet
│   └── references/               # 7 storyboards, hero poses, cast refs, backgrounds.md, animations-list.md
├── motion-direction/             # toon-motion-direction v4 (7 mandatory rules + scripts/check.py QA)
├── custom_chars/                 # Unlimited new characters & animals extending Red's skeleton
│   └── school_cast.py            # principal, rocky (backbencher badmash), peon (Kaka)
├── custom_bgs/                   # Custom per-scene painted backgrounds + live "chull" ambient gags
│   ├── README.md                 # 7 mandatory background art rules & template
│   ├── chai_stall_night.py       # Night tea stall + animated steam
│   └── school_badmashi_bgs.py    # 6 scenes: narrator_room_v2, school_gate_morning (crow!),
│                                 # backbench_chaos_class (paper plane + poking kids!),
│                                 # principal_office_boss (chai + peeking student!),
│                                 # corridor_punishment (swaying rules + peeking peon!), chalk_insert
├── episodes/
│   ├── demo_shots.json           # Working showcase shot list
│   └── ep01_school_badmashi/
│       └── episode.json          # Full 13-shot multi-voice Hindi comedy episode!
└── scripts/
    ├── multi_voice_episode.py    # Multi-character Hindi FREE Fish Audio + SFX + subs + check.py producer
    ├── render_episode.py         # Single-shotlist renderer (ones camera + twos poses + ASS subs + QA)
    ├── fish_tts.py               # Fish Audio FREE-ONLY TTS (s3-pro-free / s2.1-pro-free)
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
