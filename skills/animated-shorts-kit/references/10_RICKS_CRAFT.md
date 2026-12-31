# 10 · The reference channel's craft, and lessons from video 3

Part A collects craft notes from a creator's breakdown of how the reference channel (Rick's Clips) is made (YouTube, Nov 2026), each mapped to what this kit already does. Part B lists what we learned making video 3 ("The 13-year wait", a 32 s short).
The method stays the same: **measure, then compare at the same moments, then change one thing**. The user is the final judge.

## A · Craft notes → what the kit has

| Craft point | Kit status | What to do |
|---|---|---|
| **Plan every line before building.** For each narration line, write the camera, angle, subject and action. | `takes.ts` has a `why` per take | Write the `why` first, one line per narration line, before any key. |
| **Faces stay white.** Cel shade on one side, a small rim that follows the light, still white at night. | Full light: `faceLight.ts` (sun-following) | Use Full. Never grade faces dark at night: `mood` dims the set, not the characters. |
| **Expressions blend, never snap.** Brows lead, the mouth follows, the eye change hides in a blink, and the head gives a small bounce. | **New (video 3):** `rig.tsx`, staggered expression change inside `seq()` cross-fades | Nothing to do. Every `seq(lf, [[f, act, expr], …])` switch now staggers brows (10 %), mouth (45 %) and eyes (75 %), adds a blink and a 1.2 cm head bob. |
| **Clothes wrap a round body.** Buttons and tie shift on turns. Sheen and fold lines. The world casts shadows on characters. | Partly: buttons and tie on the body; characters are unlit cut-outs | Not built. It would mean lit characters, which conflicts with "faces stay white". Ask the user before you try it. |
| **Hair and hats follow head tilt.** | Hair is part of the head group | Nothing to do. |
| **Real props in the hands.** | `hold2` props attach to the hands | Nothing to do. Make props big and labelled so they read (video 2: `TV STICK`). |
| **Skeleton: planted feet, bending knees and elbows, sit, kneel, crouch, pick up.** | Acts: sit, walk, type, phone, cheer, slump, present… | Add new acts in the rig when a story needs them. Don't fake them with sliding. |
| **The world is made of parts, with textures** (cracks, stitching, bolts). | Drawn canvas textures (`drawSurface`) | Every big flat surface gets a drawn pattern (also raises the ink-line count, see 09). |
| **The world reacts:** sparks, dust, dents, camera shake. | `KICKS` (camera hit) in `takes.ts`; drawn-on texture steps | Put 1–3 kicks on the story's punch words (video 3: "again", "billion"). Animate changes instead of popping them: the strike-through *draws* across over 8 frames (17 precomputed texture steps). |
| **Light:** one sun, time of day, specular highlights, headlights at night. | Premium light (08), `TOD`, lamps | Nothing new. |
| **The camera follows the words.** Push in on whatever the voice mentions, then ease back out. Slow, smooth moves. | `K(time, subject, …, {move})` | For every noun the narrator names, check that a key frames it on that word. Then ease out on the next beat (see the camera rules below). |
| **Creative angles:** low at road level, high looking down, through a window, the driver's view. | `el` (elevation) in `K()` | Use at least one low (`el` −6) and one high angle per short. **Check the set's ceiling first** (see B). |
| **Real SFX, placed on the exact moment.** | No SFX library in the kit yet | Real recordings (CC0 packs). **Always ask the user before downloading** (name the file, source and size). Place each sound on the word's time from `words.json`. |
| **Music under the voice.** | `tools/music.py` (09) | Nothing new. |

### Camera rules from the craft notes
1. **Mention → in → out.** The narrator names a thing (a headline, a note, a phone), the camera pushes to it on that word, and eases back out on the next beat. The push needs **≥ 0.5 s** of screen time, or nobody sees it: start it one word early (video 3: push on "could", ease out on "billion"; the first try at "cost" gave only 0.42 s).
2. **Landscape things in a 9:16 frame** (screens, signs, marquees) can't take a CU: the text gets cut at the sides. Use MS or WS for them, and push in on a character instead.
3. **High angles indoors.** The camera must stay under the ceiling (2.8 m in our rooms). A high angle on a group plus a far prop puts the camera through the ceiling. Frame one subject with a wide lens, and use `arc` or `dolly`, not `pullpush` (its pull-back overshoots into the ceiling). If the shot still reads badly, drop it: the opening establishing shot is usually already high enough.
4. A low angle (`el` −6) on a street queue works with no gate cost.

### Prompts we used
> I'm attaching a breakdown of how the reference channel makes its videos. Map each point to what our engine already does, list what's missing, and apply only what we can build now without downloads. Then measure the new version against the old one at the same moments.

> Make the camera follow the words: whenever the narrator names a thing, push in on it on that word, then ease back out on the next beat. Keep each push on screen for at least half a second.

> Expressions must blend, not snap: brows first, then the mouth, with the eye change hidden in a blink and a tiny head bob.

> Make the world react on the punch words: a small camera hit, and draw changes on screen (like a strike-through) instead of popping them.

## B · Lessons from video 3 ("The 13-year wait")

**Script and voice**
- The user's ElevenLabs read of 165 words ran over a minute. Cut the script to the crisp part: **~108 words ≈ 32 s with Kokoro `am_michael` at speed 1.3**. Kokoro turns spoken numbers into digits in `words.json` (2013, 13, 30, 10), so word lookups must use the digits.

**Build safety**
- **The gates don't type-check.** Run `npx tsc --noEmit -p src/videos/<id>/tsconfig.json` (ignore the `IntrinsicElements` and `TS2591` noise) before every render.
- **A `//` comment inside a one-line object kills the rest of the line.** In video 3 it silently removed the desk material: white desks, and fake colour "gains". Use `/* … */` inside lines.
- Back up the current version **before** editing for the next one. If you forget, rebuild the backup by reversing your edits, and check it.

**Colour and brightness come from the set**
- Story `GRADE` / `COLOUR` presets carried over from another story amplify the new set's colours. Start from neutral and measure.
- Fix brightness and saturation through **the set's own surface colours** (walls, floor, ceiling), not the grade. v2 was too bright because of a near-white office. v3 was dull because of tan surfaces. Teal walls plus a warm floor fixed both.
- **Wall lightness under lamps drives highlight colour.** A light teal wall turned into bright cyan highlights. A deeper teal (`#4e7670`) fixed it, where three grade tweaks did nothing.
- A plain-colour ceiling glowed blue and had no lines. Use a drawn panel texture times a grey (`#6a706e`).

**Metrics**
- The "bright chroma" median is unstable, because the set of pixels it measures shifts between versions. Use **bright + colourful area** instead: the share of pixels with `Y ≥ 0.6` and `max − min > 0.2`. Reference: **7.9 %**.
- Video 3 v4 vs reference: brightness 43.9 / 47.3, saturation 41.2 / 41.2 %, colourfulness 27.9 / 27.5, bright + colourful 8.0 / 7.9 %. The biggest remaining gap is shadow area (40.8 / 45.1 %).

**Framing**
- A landscape TV or comment box in a 9:16 frame needs WS framing, a smaller font and typing that ends earlier, or the text gets cut.
- When a head covers a key line of on-screen text and every camera move fails the wall gates, **move the character**, not the camera.

## C · Real sound effects (video 3, v6)
**Source:** Kenney "Impact Sounds" (kenney.nl, CC0, 130 `.ogg` files, 801 KB zip): impacts (generic, plate, punch, bell, soft, metal, glass, wood) and footsteps.
- **Ask first** (filename, source, size). Kenney's download link is signed and only works inside a real browser. A terminal `curl` gets 403, and the in-app browser can't save files. Ask the user to click **Download → Continue without donating** themselves, then copy the zip from `~/Downloads` into its own empty folder (`assets/sfx_dl/kenney_impact/`) and unpack it there.
- **Place hits from the story's own formulas, not by ear.** `code/tools/sfx.py` (template) reads `words.json` and the same staging maths as `stage.ts`. For example: one tick per name checked on a list, footsteps across the walk frames, one key click per typed letter, and a hit exactly on each camera kick. With no time warp, real seconds = shot start + local frame / 30.
- Mix the hits into a **copy** of the music bed (`bed_sfx.wav`). Point `AUDIO.bed` at it, and keep `bed.wav` untouched.
- **Levels (peak dBFS before the mix):**

  | Hit | Peak dBFS |
  |---|---|
  | Punch beats (camera kicks) | −9 to −10 |
  | Strikes / slaps | −15 to −16 |
  | Rings / clicks | −18 |
  | Footsteps | −22 |
  | List ticks | −24 |
  | Typing | −30 |

  The script asserts the mix never clips.
- Claude can't listen. Report the hit list (time, file, level) plus the final loudness, and let the user judge.

> Add real sound effects from the pack you downloaded. Put each hit on the exact frame from the story's own timing (kicks, strikes, footsteps, typing), quiet under the voice, mixed into a copy of the bed. List every hit with its time and level.

## D · Set detail: "Rick's backgrounds look more detailed" (video 3, v7 → v12, approved)
**Measure first** with `code/tools/detail.py <ours> <reference>`: edges, flat area, fine detail, **complexity** (how unpredictable the line map is) and **repeated %** (16 px edge blocks that have a near-twin in the same frame).
Video 3 v5 had **the same number of lines** as the reference (edges 12.2 vs 12.0 %). The gap was what kind of lines: 2.6× more repeated blocks (9.3 vs 3.6 %) and simpler lines (complexity 24 vs 31). Rick's lines come from one-off, many-part objects; ours came from copies (identical desks and screens) and patterns (tiles, panels).

**What worked**
- **Every copy becomes one-off.** Each desk gets its own clutter, drawer unit and screen content (spreadsheet, inbox, code, chat). Monitors and chairs are built from parts. Example code: `code/src/videos/03_example_dressing/office.tsx`.
- **Dress every wall the camera sees**: frames, clock, window with blinds, whiteboard, bookcase, cabinet, coat rack, water cooler, sockets, baseboards. Put the dressing where each shot actually looks: check the contact sheet, not the room plan.
- **Fill the floor.** Empty floor was half the bedroom frame. Use round things (beanbag, clothes pile, round rug, sneakers): round shapes raise complexity, where boxes don't.
- **Let the dressing tell the story**: the 2013 room vs the 2026 room (pizza box and trophy vs diploma and laptop bag), and an alarm clock reading 03:12. Example code: `bedroom.tsx`.
- **Soften big pattern textures** (floor grids) instead of adding more pattern.

**Traps we hit**
- New dressing adds **highlights**: light panels, white screens, a tan rug and pale bins under lamps all went over 0.8 luma (highlights 8.1 → 10.3 %). Find them with a "new highlight pixels" map (before vs after, painted magenta), then darken those materials. Don't guess.
- Painting the repeated blocks red showed that what repeats is often **long straight lines** (screen frames, wall rails, ceiling seams), not the objects.
- `repeated %` is a **share** of edge blocks. Removing one pattern can raise it, because what's left is a bigger share. Read it together with edges % and the frames.
- Two fixes in a row (unique screens; a new wall texture) changed nothing measurable. When a guess misses, map the pixels before the next try.

> Rick's backgrounds and objects look much more detailed than ours. Measure detail at the same moments (edges, complexity, repeated blocks), paint the repeated blocks on the frames to see what repeats, then make every copy one-off, dress what each shot sees, fill the floor with round things, and check that highlights don't rise.
