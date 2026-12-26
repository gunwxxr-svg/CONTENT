---
name: doc-video-to-2d-animation
description: Documentary 2D scene animator and video-to-animation converter. Turns a documentary script, narration, topic outline or real footage into flat hand-drawn style 2D animated scenes (explainer scenes, reenactments, maps, timelines) rendered to MP4, and can convert existing video into a 2D cartoon look. Use for "documentary ke liye 2D scene", "explainer animation", "video ko animation me convert karo", "is script ke scenes bana do", or reels for the @exoticmxsic page.
---

# Documentary 2D scenes + video-to-animation

The user writes Hinglish; reply in Hinglish, short.

## What this skill does
1. **Explainer scenes:** from a script or topic, plan scenes and draw each one as a flat 2D illustration (dark wobbly outlines, soft colour, grain), then animate with slow zoom, cross-fades, optional shake, captions and a title card.
2. **Video to animation:** `scripts/video_to_toon.py` converts real footage into a flat 2D cartoon look (offline, audio kept).

It cannot generate realistic AI footage or move characters limb by limb. Detail is limited to what can be drawn with code, so if the user has their own art or artist drawings, use those as the scene images.

## Needed from the user
- Narration/script or a topic (and audio/voice-over if they have it), plus rough length.
- Orientation: `landscape` (documentary, YouTube) or vertical (reels, default). Ask only if unclear.
- Optional: their own images, a handle to show (default `@exoticmxsic`; set `"handle": ""` for none), fonts in `assets/fonts/`.

## Steps: scenes from a script
1. Split the script into scenes by idea (one place, subject or event each). Note duration per scene from the narration pace (about 2.5 words/sec) or the audio.
2. Write `draw_scenes.py` using `scripts/doodle.py` (`canvas(top, bottom, w, h)`, `shape`, `oval`, `line`, `glow`, `grain`). For landscape use 1920x1080. Give each scene a background, a midground, a clear subject and 3+ props; keep the caption area (default 22% from top) calm.
3. View every PNG and fix anything unclear before rendering.
4. Write `job.json` and run `python3 scripts/render.py job.json`:

```json
{"format": "landscape", "duration": 20, "audio": "voiceover.mp3", "style": "chalk",
 "handle": "", "end_card": false, "out": "scene_pack.mp4",
 "scenes": [{"start": 0, "end": 8, "image": "s1.png", "caption": "1947: the border is drawn"},
            {"start": 8, "end": 20, "image": "s2.png", "caption": "Millions start to move", "shake": false}]}
```
Keys: `format` (`landscape`/default vertical), `style` (`chalk poster dreamy marker sketch retro tiles`), `captions` (an .srt/.lrc of the user's own narration lines), per-scene `caption`, `size`, `text_pos`, `shake`, plus `title`, `subtitle`, `title_end`, `font`, `start`, `end_card`, `handle`. Scene times are seconds from the clip start.

5. Check a few frames with ffmpeg, then send the MP4 (and the PNGs if the user wants to animate further).

## Steps: video to animation
`python3 scripts/video_to_toon.py in.mp4 out.mp4 --style flat --width 960`
Styles: `flat`, `ink` (heavier outlines), `pastel` (soft). Fewer `--levels` = more poster-like; `--edge 0` removes outlines. About 15 s per 3 s of footage at width 540, so use `--width` and split long videos.

## Rules
- Never put copyrighted song lyrics on a video, even when pasted or supplied as a file. Leave the caption area free so the user adds them. Captions/timing files are only for the user's own narration or original lines.
- Take only the general style from other creators' reels; never copy their characters, art, logos or handles.
- Facts in documentary captions come from the user's script; flag anything you aren't sure of instead of inventing dates or figures.
- Fonts: choose a different `style` per video, matched to the mood (`tiles` = red letter blocks, for swag songs).
