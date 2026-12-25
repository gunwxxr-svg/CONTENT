---
name: story-short-3d
description: Make a 30–40 second narrated 3D story short (vertical, Zack D Films style) end to end - research a channel's format, write the script, generate voiceover and music with ElevenLabs, time it with Parakeet, build and animate the scenes in Blender from code, and assemble with captions in HyperFrames. Use for "make a Zack D style short", "3D animated short from this story", "build the Blender scenes for this script", "study this channel's shorts", or to rebuild, restyle or extend a short made with this pipeline.
---

# 3D story short

A true or dark story told in about 100 words over 35 seconds, as one 1080×1920, 30 fps film: narration, music per line, code-built Blender scenes, big captions. Everything is generated from scripts, so any stage can be re-run.

`template/` is the working project from the first film ("The Hanged Man", 10 scenes, 1,115 frames). Copy it to start a new one. `example/` holds that film's script, line list, timings and a contact sheet of the final render. `references/` holds the guides the work produced.

## Read first

| Stage | Read |
|---|---|
| Script | `references/script_patterns.md` (the formula), `example/script.md` (a finished script with shot notes and fact check), `references/transcripts.md` (20 source scripts) |
| Camera | `references/camera_rules_v3.md`; the per-video tables in `references/camera_study*.md` only when a specific move is needed |
| People, sets, props, textures, fill, light | `references/visuals_guide.md`, and its checklist (section 11) before every render |
| Overall look | `references/blender_brief_v2.md` |

## Needs

- Blender 5.2 with the MPFB extension and its asset packs (system assets, shirts, pants, shoes, suits, hats, dress) unzipped into MPFB's user data folder. Downloaded from the MakeHuman community site; about 900 MB, so they are not in this skill.
- `ffmpeg`, `yt-dlp`, `npx hyperframes` (with the Parakeet engine).
- `ELEVENLABS_API_KEY` in `.env.local` one folder above the project. `tts.py` and `bgm.py` read it from `../.env.local`. Never print it. A scoped key cannot list voices, so `tts.py` uses a fixed voice id.
- For channel research: an Apify token (`streamers~youtube-scraper`, async run then poll) for the shorts list and subtitles.

## Workflow

Run everything from the project folder (the copy of `template/`).

1. **Study the format** (skip when the references already cover the channel). Download the shorts with `yt-dlp`, pull transcripts, and extract frames with `ffmpeg` into contact sheets. Camera study needs dense frames (every frame or every second frame around moves); one-per-second sheets miss the re-framing moves. This ffmpeg build may lack `drawtext`, so sheets are unlabelled.
2. **Find the story and write the script.** One dark, true, checkable story. About 100 words, cold-open hook, "You see / So / But" pivots, the payoff on the last line. Fact-check it and keep the sources with the script.
3. **Split into lines.** `lines.json` is a list of narration lines, one per scene (10 for the example).
4. **Voice.** `python3 tts.py` writes `audio/vo.mp3`.
5. **Timings.** `npx hyperframes transcribe audio/vo.mp3 --engine parakeet --json -d audio` writes `audio/transcript.json`. Parakeet can merge or mishear words; script text carries the caption words, the transcript carries the times.
6. **Music and segments.** Edit `MOODS` in `bgm.py` (one mood per line) and its end assert, then `python3 bgm.py`. It writes `segments.json` (start, end and frame count per line) and one music clip per line. The scene frame counts in Blender must equal these.
7. **Build the scenes.** Rewrite the scene blocks in `build_scenes.py` for the new story; keep the helpers and the end hooks. Then build:

   ```bash
   /Applications/Blender.app/Contents/MacOS/Blender -b --python-expr "exec(compile(open('build_scenes.py').read(),'build_scenes.py','exec'))"
   ```

   The first run downloads the textures (`python3 textures.py` does it alone) and builds the cast into `assets/characters.blend`.
8. **Render.** `Blender -b hanged_man.blend --python render_all.py -- [S01 S03]` writes `renders/scene_NN.mp4`. Check each clip's frame count against `segments.json` with `ffprobe`, then copy the clips and audio into `edit/assets/`.
9. **Assemble.** `python3 assemble.py` regenerates `edit/index.html` and `edit/compositions/captions.html` (clips in order, voice, music at 0.22, captions in groups of up to three words). Load the `hyperframes` skill, run `npx hyperframes check`, show the preview, and render only when asked.

## The modules in `template/`

One file per concern, so agents can work in parallel. Only one editor of `build_scenes.py` at a time.

| File | Job |
|---|---|
| `build_scenes.py` | Helpers (`box`, `cyl`, `kf`, `person`, `camera`, `cuts`, `EASE`, `drive`, `new_scene`), the scenes S01..S10, cameras, then the end hooks: acting, set dressing, textures and lighting, save |
| `characters.py` | MPFB cast, clothes recolouring, face shape keys |
| `acting.py` | Expressions, blinks and body life keyed to the narration |
| `horses.py`, `assets/horse/` | Rigged CC0 horse, gait matched to ground speed, harness |
| `sets.py` | Procedural sets, props and scene dressing |
| `office.py` | A hand signing a document: IK arm, posed fingers, signature drawn behind the pen |
| `textures.py` | Poly Haven PBR by material name, box-projected, and all lighting |
| `fx.py` | Outline highlight (inverted-hull shells) |
| `render_all.py` | Renders each scene to its clip |
| `assemble.py` | Writes the HyperFrames edit |

## Rules that cost us time

- Always build and render in background Blender. Never use `--factory-startup` (MPFB must load) and never test through the user's open Blender window.
- Render stills as one-frame animations. A still of a scene that is not the window scene does not evaluate animation.
- Blender 5.2: actions are slotted (no `action.fcurves`), and `keyframe_insert` ignores the interpolation preference, so constant-speed motion needs one key per frame.
- A rebuild renames leftover scenes to `S01.001`; the builder renames old scenes first, so always render through `render_all.py`.
- Instances share mesh data. An acting character needs its own copy of the face meshes.
- Order of work that paid off: real assets first, then fill the frame, then light, then bring the camera close. Subject fills 60–80% of frame height.
- Camera: re-frame every 1.0–1.5 seconds instead of cutting; lock the camera on the emotional peak; imply violence, never show it; end still and caption-free for the last half second.
- The highlight is an outline that fades over about 6 frames on the word naming the object, never a solid fill.
- Check the result by looking at rendered frames, and say plainly when a render was not watched at full speed.

## Credits and licences

- Poly Haven textures and the Quaternius horse are CC0 (`template/assets/horse/SOURCE.txt`).
- MPFB hats used by the template are CC-BY and need a credit in the description: bowler by culturalibre, trilby by Elvaerwyn, fishing hat by Mindfront (Sweden).
- The women's gown (`maciekg_wizard_robe`, by MGgame) ships in a CC-BY pack but its file header says AGPL3. Check its page before publishing, or swap it.

## Known weak spots in the template film

Dark town-street scenes with hat shadow on faces, a blurry final close-up in scene 9, about a third bare ground in the riverbed, teeth that read as a bright blob, a pinch-style pen grip, hand-keyed body motion, and ten separate music clips that can sound choppy at the joins.
