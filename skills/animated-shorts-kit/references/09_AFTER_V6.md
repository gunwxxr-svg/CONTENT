# 09 · After premium light: ink, shadows, colour, music, thumbnail (video 2, v4 → v9)

What we learned taking video 2 ("He hacked GTA 6 from a hotel TV", Full light) from v4 to the final v9.
The method stays the same as in `08_PREMIUM_LIGHT.md`: **measure → compare with the reference at the same moments → change one thing → measure again**. The user is the final judge.

## Tools (in `code/tools/`, run with a Python that has numpy, PIL and scipy)
| Tool | What it gives | Run |
|---|---|---|
| `measure.py` | brightness, shadow area, contrast, ink lines (threshold-free `(median7 − Y) > 0.15`), head width… | `python tools/measure.py <ours_dir> <reference_dir> …` (one row per folder) |
| `colour.py` | colourfulness, saturation p50/p90, chroma per tone band (shadows/mids/highs), Cb/Cr colour casts | `python tools/colour.py <dir> <dir> …` |
| `music.py` | procedural background music bed, already ducked under the voice (template, see Music) | `python tools/music.py <story_id>` |
| ffmpeg `ebur128` | loudness (LUFS) of voice, bed and the final mix | `ffmpeg -i x.wav -af ebur128 -f null -` |

Always use **the same 20 moments** (e.g. frames 36, 108, … every 72 frames) for every version and the reference, so before/after is the same moment.

## Final numbers (video 2 v9 vs reference channel)
| | Brightness | Shadow area | Contrast | Ink lines | Saturation p90 | Colourfulness |
|---|---|---|---|---|---|---|
| Ours v9 | 47.5 | 34.5 % | 23.1 | 1.3 % | 73.1 | 34.7 |
| Reference | 47.3 | 45.1 % | 23.7 | 1.4 % | 75.9 | 27.5 |
The remaining shadow gap comes from what is in the set (bright tiles and walls), not from the light. Don't force it.

## Story look hooks (new in `Video.tsx`, all optional)
Put these in your story's `look.ts`. If you leave one out, the old default is used, so old stories render the same.
| Export | What | Video 2 value |
|---|---|---|
| `TONE` | `false` turns off the tone pass | `false` |
| `INK` | outline settings (`widthNear`, `widthFar`, `concaveGain`, `farOpacity`, `fadeNear`, `fadeFar`) merged over the default | `{widthNear:6, widthFar:4.6, concaveGain:0.6, farOpacity:0.85, fadeNear:18, fadeFar:30}` |
| `DOF` | background blur strength (scale) | `0.1` |
| `VIG` | grade vignette strength (scale) | `0` |
| `SH` / `HI` / `MD` | grade curve: deepen shadows / lift highlights / darken mids | `0.8 / – / 0` |
| `WORLD` | scale for every light on the **set** (characters are unlit cut-outs, so they keep their colour) | `0.6` |
| `AO` / `AOR` | contact shadow strength / radius | `0.6 / 0.35` |
| `LAMP` | colour of the room lamps (default warm orange `#ffcf8a`) | `'#fff0dc'` |
| `GRADE[tod]` / `COLOUR[tod]` | override the grade / colour preset for one time of day | see Colour |
Try values without editing code: `--props='{"exp":"wl=0.5+aos=0.4+aor=0.3+vig=0+sh=0.8"}'`. Captions off for stills: `exp: "nocap"`.

## The steps (the prompts we used — copy them)

**1 · Low resolution.** v3 looked soft. Cause: we had rendered the 540×960 **Preview** comp. Final versions always use the 1080×1920 **Video** comp (`render.command` → 2) Full HD).
> The video looks low resolution. Don't sharpen anything — find out which size it was really rendered at, and render the final at full HD.

**2 · More ink lines.** Ink 0.6 % vs reference 1.4 %. Three causes, none of them "lines too thin":
- the background blur (DOF) washed out every line behind the character → `DOF = 0.1`;
- the grade vignette darkened the corners and swallowed the lines there → `VIG = 0`;
- big flat surfaces (floor, walls) had no drawn detail. Reference rooms have tiles, panels, carpet patterns → draw them as textures (`drawSurface('tiles' | 'panels' | 'carpet', rx, ry)` in the set).
Wider lines **lowered** the metric (it counts thin dark lines), so we reverted that. Check what the metric counts before you push a number.
> We have half the ink lines of the reference. Don't just make lines thicker. Find where the lines get lost (blur, vignette, empty surfaces), fix the causes one at a time and measure after each.

**3 · Shadow area.** Don't darken the whole picture with the curve: it made the characters' clothes muddy (we tried `MD`, then set it back to 0). Characters are unlit, so dim **only the set**: `WORLD = 0.6` + `SH = 0.8`.
> We need more shadow area, but the characters must keep their colours. Dim the lights on the set only, not the characters. Then measure the shadow area and check that clothes aren't muddy.

**4 · Unnatural shadows under bodies and props (user's complaint in close-ups).** First we blamed face shading — wrong; the user said the faces were fine. The real cause: contact shadow (AO) radius 0.9 made big smoky smears under people and objects. The smears had also faked part of our "shadow area" match. Fix: `AOR = 0.35`, `AO = 0.6`: tight, dark contact under feet and props.
Lesson: when the user complains, ask exactly *which* shadow, and don't trust a number that improved by accident.
> In close-ups the shadows under bodies and objects look unnatural, like smoke. Faces are fine — don't touch them. Find which effect makes these smears, show me the cause, and make the contact shadow tight and close to the object.

**5 · Colours dull compared with the reference.** The average saturation looked close, but **p90 saturation** (the most colourful 10 %) and the casts showed the problem. Cause: the `workshop` preset (warm orange lamps + an orange grade) was made for a dim garage, not a bright hotel/office. Fix: neutral lamps `LAMP = '#fff0dc'`, plus a story override:
```ts
export const GRADE = {workshop: {sat: [1.0, 1.25, 0.95], tintS: [0.0, 0.0], tintM: [0.004, -0.01], tintH: [0.0, -0.01]}};
export const COLOUR = {workshop: {vib: [0.2, 0.08, 0.3, 0.5], hue: [0.6, -0.15, 0.05, -0.3], hue2: [0.0, 0.85]}};
```
Measure colourfulness, p50 **and** p90 saturation, chroma per tone band and the Cb/Cr cast, not only the mean.
> Our colours look off and less saturated than the reference. Measure saturation (median and top 10 %), colour per tone band and the colour cast against the reference. Find which preset or lamp causes it before you change anything.

**6 · Background music (every short gets one).** The reference has a soft music bed that matches the mood; voice-only feels empty. We write it in code (numpy, no samples, no downloads) — `code/tools/music.py` is the template:
- a groove that **never drops out** (a soft sustained pad under every bar; silence holes sound broken);
- the music follows the story: motif enters when the plan works, **hard stop** on the twist (e.g. "burst" in the raid), 1 s of nothing, a low tense pulse, then a **brighter key** (relative major) for the ending, fade on the last word;
- keep the bass well under half of the energy, low-pass everything (< 6 kHz): the voice owns the track;
- duck −7 dB while the narrator talks; bed ≈ **15 LU under the voice** (video 2: bed −31.0 LUFS, voice −16.1);
- the script asserts it never clips (normalise by peak, then set `GAIN_DB`).
Hook it up in the story's `set.tsx`: `AUDIO = {voice: '<id>/voice.wav', bed: '<id>/bed.wav'}`. Claude can't listen: measure the levels, then ask the user.
> Add a soft background music bed that matches the story, like the reference. Make it in code. It must never drop out, follow the story beats (stop dead on the twist, brighter for the ending), sit about 15 LU under the voice and duck while he talks. Measure the loudness and tell me the numbers.

**7 · Thumbnail (Shorts / Reels).** Render the frames with `exp: "nocap"` (no captions), pick the most dramatic face, and put 2–4 huge words on it.
- **Safe area:** feeds and grids often show only the **3:4 centre** (y 240–1680 of 1920). Keep all text and faces inside it. Also stay clear of the reel UI: bottom ~20 % (title/caption), right ~15 % (buttons), top bar.
- Text must not cover the eyes. Don't duplicate image strips to make room — the seam shows.
- Save a `safe_area_check.jpg` with the zones drawn on and look at it.
> Make a viral clickbait thumbnail for Shorts/Reels from a frame without captions. Big 2–4 word text, the most dramatic face, all text and faces inside the 3:4 centre crop and away from the reel buttons and the bottom caption area. Show me a safe-area check image.

**8 · Rough spots found by watching the whole preview.**
- Caption with "..." looked like a glitch → end the sentence with "." (word lookups ignore punctuation, so timing stays safe).
- The judge's bench was so high it hid the judge → bench height 0.58 (and move the props on it).
- A prop nobody could recognise (the TV stick) → make it bigger and give it a label (`TV STICK`).
- A shot that failed the occlusion check (kid behind a car) → change the camera angle, don't move the story.
> Watch the whole preview as a contact sheet every 0.5 s and list every rough spot: unreadable props, hidden characters, odd captions, anything blocked. Fix the causes, then show me the same moments before and after.

## Lessons
- Find the **cause** first. Two of our first guesses were wrong (face shading, curve); the user's correction pointed to the real one.
- One measured column per version; never delete a version; before/after always at the same moment.
- A number that improved as a side effect (smoky AO → more "shadow area") is not a win.
- Final renders: Full HD Video comp on the user's own computer. Phone previews: a ~22 MB copy (the phone send limit is 30 MB).
