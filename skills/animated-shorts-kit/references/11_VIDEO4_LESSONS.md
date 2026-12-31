# 11 · Lessons from video 4 ("The homework that wasn't", v1 → v7, approved)

This was a 47 s short about George Dantzig (1939), with three interiors (a classroom, a night apartment and an office), a doorstep and a 1947 dusk street.
The user approved v7 with "Looks good, finish it".
Every change below is already in `code/` (engine v3).
The method stays the same: compare 20 frames against the reference at the same moments, fix the biggest gap, then measure again.

## A · Bodies that act like Rick's Clips (`chars/rig.tsx` and `chars_full/rig.tsx`, kept identical)

| User's note | Cause | Fix in the rig |
|---|---|---|
| "Hand movements unnatural" | Both hands went to the hips while talking, and the free arm snapped on and off. | `REST = [0.1, 0.12, 0]`: the free arm hangs loose. In `talk`, one hand talks and the other eases in and out slowly (`sm((0.45 - sin(q*0.035))/0.3)` blend), with a small torso lean that follows the gesture. `present` now has one hand offering and the other hanging; `proud` has one hand on the hip; `shrug` keeps the upper arms close to the body. `point`, `wink` and `eureka` use `REST`, not `HIP_HAND`. |
| "Characters floating" | The feet were above the floor, with no contact. | Check foot y against the floor in every set, and keep a contact shadow under each foot. |
| "Face, hands and legs express more in RC" | Only the face changed. | **`POSTURE`** table: for each expression, `[torso stretch, head drop, gaze y, head tilt, stance width]`. Sad sinks, proud stretches, shock widens the stance. **`TAKE`** set (shock, surprised, grin, rage): a hop, a squash and an arm flare on the change. The idle weight shift is stronger, and talking nods are bigger. |
| "Sitting looks unnatural", then "no knee bend" | The legs hung straight down from the seat. | Front view: the thighs go **out along the seat** (`[1.45, -1.38, 0.2, 0]`, i.e. hip 1.45 rad, knee −1.38), and the short legs dangle and kick slowly under the chair (`sin(t*2.4)`, amplitude ×0.3 when slumped). The side view swings too. |
| "The left arm shakes in idle scenes" | `type` used a fast writing jitter on the frame count (~6 Hz). | Slow drift on time instead: `0.008*sin(t*1.6)`, and both hands low in the lap or on the desk edge. **Any `sin(c.f * …)` with a factor above about 0.3 reads as shaking.** |
| "Faces too round" (the professor's looked right) | `SHAPES` near `{w:1, h:1, jaw:-0.05, sq:2.0}` is a circle. | Use RC-style heads: `w 1.04–1.06, h 0.95–0.96, jaw 0.0–0.09, sq 2.2–2.32`. `youngman`, `youngwoman` and `teen` are updated in both `charparts.ts` files. |

**Chairs (sets):** a chair close to the cut-out's plane cuts across the body when the camera turns.
Put the chair group **0.3 m behind** the character (z −0.3), with a low seat (0.41) and a low backrest (top at 0.63).
Route walk-ins to the seat (`walkIn` via `[seat x + 0.2, seat z + 0.32]`).
Classmates get **their own busy loops** (type, think or worried, tired) and react in turn (surprised, then lookSide with shock) on the big beat.

## B · Contrast, black and "highlights where the light falls" (`look.ts`)
- **Pitch black:** a story can now set its own black point. `export const BLACK = [0, 0, 0.006]` in `look.ts` is read by `Video.tsx` (falling back to `LOOK_BLACK`). Use it with `SH = 0.86`.
- **Red that reads red:** use the S-curve grade `ky:[0,0.075,0.245,0.55,0.85,0.96,1]` with `sat:[1.0, 1.18, 0.72]` (more saturation in the mid-tones, less in the highlights) and small warm tints. Golden hour uses `sat [1.05, 1.3, 0.9]`. The full presets are in `src/videos/04_example_campus/look.ts`. The old grade is kept there as `GRADE_V8`, so you can compare.
- **Light pools:** RC shows sun patches on floors and walls under windows, and warm pools under lamps. Use the `Patch` component with **additive** materials (`sun #fff1d6`, `lampPool #9a6a38`, `dayPool`) laid flat on the floor or wall where the light lands. Keep the lamp pool dark (`#9a6a38`): a brighter one blew out the floor.
- **Measured against 20 RC frames (RC → v7):**

  | Metric | RC | v7 |
  |---|---|---|
  | Luma p1 | 8.4 | 8.0 |
  | Brightness | 47.3 | 48.0 |
  | Saturation p50 | 42.7 | 42.1 |
  | Chroma in the brights | 11.2 | 22.5 (was 33) |

  Shadow area is still 28 % against RC's 45 %. The user accepted that.

## C · Set detail, round 2 (`src/videos/04_example_campus/campus.tsx`)
- **Every big surface gets a drawn pattern** (`drawSurface`):
  - classroom: sage stripes over a dark green wainscot;
  - flat: a plum floral trellis over a dado;
  - office: an ochre damask over walnut panels;
  - floor: honey boards with grain and knots.
- **Bright walls washed the frame out** (brightness 58.5). Use **mid-tone walls** with a darker floor and ceiling.
- **The ceiling glowed blue,** because the sky fill lit it from below. Use an **unlit** painted ceiling (`drawCeiling`, beamed plaster texture on a `MeshBasicMaterial`).
- **Glossy materials** on small things (iron, brass, mugs, coffee, a globe, red objects) give the small specular highlights RC has.
- **Dressing** (`Plant`, `CoatRack`, cork board, bunting, framed photo, landscape painting, globe on a stand, trophies, blinds, wastebasket, book stacks, floor lamp): dress what each shot sees.

## D · Sound: an SFX on almost every event (`code/tools/sfx_dense.py`)
The user said that RC has "sound effects almost for all the events".
v7 has **128 one-shots in 47 s**, mixed into `bed_sfx.wav` (peak 0.414). The final measures −16.9 LUFS integrated.

**Sources (CC0, OpenGameArt; plain `curl` works there, unlike Kenney's signed links).** Ask the user first, naming the file, source and size. Unpack into `assets/sfx_dl/oga/`.

| File | Size | Use |
|---|---|---|
| swishes.zip | 396 KB | cuts and camera moves |
| RPGsounds_Kenney.zip | 700 KB | footsteps, doors, creaks, books |
| 100-CC0-SFX_0.zip | 3.0 MB | paper, plops, slams, springs, dishes |
| 80-CC0-RPG-SFX_0.zip | 2.1 MB | gem sparkle |
| MoreSounds.zip | 15 MB | cloth, stationery |
| pencil.zip | 300 KB | pencil writing |
| chalk_drawing_01.mp3 | 24 KB | chalk |
| Timetick.ogg | 8 KB | clock tick |
| bell_ding1.wav | 364 KB | bell |
| crickets-oneloop.mp3 | 924 KB | night crickets |
| park_ambience_birds.wav | 96 MB | park birds |
| book_flips_-_starninjas.zip | 136 KB | page flips |

There is no CC0 plane flyby among them, so synthesise one (`flyby()` in the script).

**Pattern (peak dBFS):**

| Event | Level |
|---|---|
| Swish on every cut | −19 |
| Swish on every camera move | −27 (dolly −32) |
| Room-tone beds: a clock tick in quiet rooms | −37 |
| Room-tone beds: crickets at night, birds by day (RMS) | −40 |

Then add one sound for every on-screen action: footsteps, creaks, pencil, paper, dishes, a door, knocks timed to the door shake, page flips, chalk, and a sparkle on the reveal.
Read the camera key times from `data/<id>/keys.json`, so the swishes land on the real moves.
Keep the music bed at about −32 LUFS (about 15 LU under the voice).

## E · Thumbnail (same style as video 3)
1. Render **caption-free** stills: `npx remotion still <bundle> Video thumb/<id>/nc_<f>.png --frame=<f> --props='{"exp":"nocap"}'`. Make a contact sheet and pick the clearest face.
2. **Push the still down** by about 360 px, so the headline sits above the face and never on it. Fill the top with a blurred copy, then darken the top and bottom.
3. Headline in Impact: a white line on top, then one big **yellow** word with a black outline and a soft drop shadow. Lower down: a white label ("TRUE STORY, 1939") and a red-bordered, tilted tag ("UNSOLVED").
4. Keep everything inside the **IG 4:5 crop (y 285–1635)** and left of the right-rail UI (x < 900). Save a `safe_area_check.jpg` with both boxes drawn on it.
5. 16:9 version: text on a dark panel on the left, with a 720×720 crop of the face on the right.

## Prompts that worked
> The left arm shakes in idle scenes and the faces are too round, like circles: fix the arm motion and make the heads like the professor's shape.

> Rick's Clips has an SFX on almost every event. Add one for every cut, camera move and on-screen action, plus room tone. If you can't generate good ones, download CC0 packs (tell me the file, source and size).

> My characters have no knee bend when sitting: the thighs should go along the seat and the lower legs hang.

> Compare 20 frames against Rick's at the same moments for black level, red saturation, light pools, set detail and body acting, then fix the biggest gap first.
