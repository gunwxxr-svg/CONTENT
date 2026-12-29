---
name: desi-toon-style
description: Make 2D Indian comedy-narration cartoons (flat cut-out rigged characters, thick outlines, animation on twos) with a Python rig. Use whenever the user asks for a video, scene, character or animation "in our style".
---
# Desi toon style

Use only the user's own characters. Do not copy characters from other shows.

## Characters
**Two main characters:** Red (curly hair, `scripts/hero.py`) and Gyani (Punjabi boy with patka). Everyone except Red is in `scripts/crew.py`, built on Red's skeleton; draw with `figure(who,...)` from `motion.py`.
**Design rule:** a new character reuses Red's head, eyes, torso, shoulders, arms and legs; change only colours, hair, clothes, `size` and `wide`. Read `references/cast.md`. `chintu`, `bablu` and `meena` in `rig.py` are old; use them only if the user asks.
Read `references/main-character.md` before drawing or changing him. Photo references: `references/hero/`.

## Backgrounds and scenes (matter as much as characters)
Before making a video read `references/backgrounds.md` and `references/animation.md`.
Flow: split script into shots, give each a place/time/mood, pick or build a scene (`scripts/bg.py`), write a shot list, render with `scripts/director.py`. Check `assets/background-sheet.png` for what exists.

## Rig and movement (all characters)
Every character bends as one skin, so no joints or cuts show. Use `scripts/motion.py`: `figure(who,x,y,scale,**move(name,t))`.
Read `references/motion.md` before animating.
Use the animation library first (`references/animations.md`, `scripts/anims.py`): `figure(who,x,y,s,**play("wave",t))` or `"anim":"wave"` in a shot list. New animation = one line in `LIB`; new prop = one entry in `scripts/props.py`.

## Look (measured from the reference: 1280x720, 24 fps, 9:46)
- Flat fills, one darker shade on one side, thick dark brown outline.
- Very large heads, small stubby bodies, thin legs. Each character has a distinct silhouette.
- Big white round eyes, tiny dot pupils, lids for attitude. Wide mouths with teeth and tongue.
- Painted, textured backgrounds with a diagonal light/shadow shape. Night scenes: blue/teal or purple with one warm light.

## Motion
- Mostly on twos (12 drawings per second); ones for camera moves and fast action.
- Hold poses still; only mouth, blink and slight bob move. Snap to new poses in about 6 frames.
- Reactions: squash then settle, huge mouth, sometimes radial speed lines.

- Timing from a 10 s consecutive-frame check: holds change a drawing every 2-3 frames; camera moves run on ones.
- Poses snap with a small overshoot (`snap`); joints must show no seam lines.
- Arms and legs: draw all outlines first, then all fills (`arm`, `foot` in `hero.py`), so shoulder, wrist and ankle stay joined. Never add a separately outlined piece on a joint. After changing a rig, render raised-hands poses and check.

## Editing
- Hard cuts, median shot about 1.7 s.
- A narrator in a fixed set returns between short gag cutaways. This is the backbone of the format.
- Slow push-ins; narration drives the pace.

## Workflow
1. Script in Hinglish, split into 1-3 s shots: narrator line, then cutaway gag.
2. Record voice, save as 16-bit WAV.
3. `python scripts/rig.py demo out.mp4 [voice.wav]` renders the 10 s demo (playwright + Chromium, ffmpeg).
4. `python scripts/rig.py sheet out.png` renders the model sheet. Check it after any design change.
5. New scene: edit `demo_frame`. New character: add to `CHARS` (hair needs drawing code in `face`).

## Old rig controls (old characters only)
- `character(name, x, y, pose, scale, flip)`
- pose: expr (normal, bored, angry, sad, shock, sly), mouth (rest, smile, M, E, A, O, grit), blink, look, turn, tilt, bob, squash, armL/armR, handL/handR (fist, open, point), walk (0-1)
- Sets: `bg_room()`, `bg_night()`, `speedlines(seed)`

## Limits
Front and three-quarter views only; no side or back view. Lip-sync follows loudness, not phonemes.
