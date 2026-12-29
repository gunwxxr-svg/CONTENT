---
name: toon-motion-direction
description: Timing, acting, camera, shot and transition rules for narrated 2D comedy animation. Use when animating or storyboarding a scene with already-designed characters and backgrounds.
---
# Motion and direction for narrated 2D comedy

## MANDATORY RULES (read first; do not deliver until all pass)
Each rule fixes a fault found in an earlier render.
1. Ones layer: slow zooms and ambient loops (fan, smoke, steam, clouds, flame) move every frame. Character mouth and poses stay on twos. Target: 35-65% of change gaps are 1 frame.
2. Fast cuts: 10-35% of shots are under 1 s. Use them for punchlines, inserts and montage.
3. Stillness: before each main punchline hold everything for 0.5-1.0 s (no bob, no zoom), then snap to the reaction. Never constant bobbing.
4. Shot variety: no more than 2 shots in a row at the same size. In every 30 s use at least one close-up, one wide, one insert and one over-shoulder shot.
5. Host returns: change framing or starting pose each time.
6. Pose changes: 1-2 frame smear or blink, then 4-6 frame settle with slight overshoot. Do not ping-pong between the same two poses; use at least 3 gestures per long line.
7. Subtitles: text height at least 5% of frame height (36 px at 720p), white with dark outline, max 2 lines, kept above the bottom 6%.

Delivery steps: plan a shot list (size, length, gesture, effect) and check it against rules 2-5; render; run `python scripts/check.py render.mp4`; fix every FIX; check rules 4-7 by looking at frames, because the script cannot. Do not add noise or flicker just to pass a number.

Use the user's own characters, backgrounds and scripts. This skill covers only how things move and how shots are built.
Numbers marked (measured) came from a 24 fps reference (six 10 s samples spread over it, plus whole-video timing). The rest are working defaults.
Map each instruction to the controls of the user's rig; if a control is missing, say so.

## 1. Frame rate and holds
- 24 fps. Character drawings (mouth, pose) on twos.
- Counting any on-screen change over the whole reference: about 51% of gaps 1 frame, 36% 2 frames, 11% 3-5 frames (measured). Ones come largely from ambient loops and moving layers.
- Ones: smears, fast hits, camera moves. Longer holds of 4-5 frames are occasional.
- A held pose still has one living element: mouth, blink, stirring hand, side character.

## 2. Pose changes
- Pattern: hold, short breakdown, snap, settle, hold.
- Breakdown: 1-2 frames of squint/blink or a smear of the moving part (measured).
- Settle: about 4-6 frames with a little overshoot.
- Change the whole silhouette (hands, lean, brows together), not one arm only.

## 3. Comedy beats
- Stillness then burst: hold 1-1.5 s nearly frozen, then attack in about 4 frames, then loop the struggle on twos.
- Gag exit: the side character sinks or slides out of frame over 4-6 frames while the other carries on.
- Prop impact: object raised and held, 1-frame smear down, settle.
- Reaction: cut in closer, biggest mouth, hold at least 8 frames.

## 4. Lip sync and face
- Mouth set: closed, teeth, small open, wide open, O. Swap every 2 frames while speaking, close on pauses.
- Eyes and brows hold through a sentence; change them when the thought changes.
- Head moves a few pixels on stressed words. Blink every 2-4 s.

## 5. Shot types
| Shot | Use | Framing |
|---|---|---|
| Host medium | narration | eye level, waist up, off-centre |
| Wide master | new place, group | full bodies, clear floor line |
| Establishing | before a location | low angle building or street |
| Close-up | reaction, punchline | face fills frame, may crop head |
| Insert | object matters | hands or prop only |
| Over-shoulder | confrontation, discovery | large foreground head at one edge |
| High angle | character feels small or trapped | look down |

Layer every set: foreground, character plane, background. Light the subject area; darken edges at night.

## 6. Camera
- Locked off by default: most shots do not move (measured, approximate).
- Slow zoom only, about 1.5-2% of scale per second. Slow pull-outs reveal context.
- Pans are rare. Use a fast push only for a shock.

## 7. Editing and transitions
- Hard cut is the normal transition.
- Fade through black only for a section break or ending.
- Shot length (measured): median about 1.6-1.9 s; half of shots 1-2.9 s; about 23% under 1 s; about 11% over 4 s.
- Cut when the narration names a new idea. A loudness check showed cuts do not wait for pauses.
- Rhythm: host line, cutaway gag (1-3 shots), back to host. Change shot size on each return.
- Across a cut, change size or place clearly; avoid near-identical framings.

## 8. Scene build order
1. Split the script into idea beats; one shot per beat.
2. Pick the shot type and length for each.
3. Block key poses, then breakdowns, then settles.
4. Add mouth and blinks from the voice track.
5. Add camera move only where it adds information.

## 9. Check before export
- No frozen frame longer than about 2.5 s (measured maximum), and include deliberate holds of at least 0.5 s.
- Silhouette readable at phone size.
- No visible joint seams.
- Screen direction stays consistent between facing characters.
- Sound effect lands on the impact frame.

## 10. Motion recipes (frame counts are starting points at 24 fps)
- Big gesture: crouch 2, stretch up 2-3, arms to extreme 2, settle 4, hold.
- Slow lean: tilt whole upper body over 6-8 frames, hold the tilt while the mouth continues.
- Struggle or panic: 3-4 key poses looped on twos, mouth open throughout.
- Ambient creature or smoke: slow float on ones, small amplitude, never stops.
- Walk or run into distance: cycle on twos while scaling down; keep foreground watchers still.
- Vehicle toward camera: small to large over about 1 s, then exit frame; dust puffs trail on twos.
- Travel shot: cycle in place or drift slowly across, background nearly still.
- Group pile-in: add one character every 3-4 frames, each popping in with a small overshoot.
- Throw or fall: 1-2 frame smear, object lands, holder reacts 4-6 frames later.

## 11. Hype montage
For a power-up or preparation moment:
1. Wide shot, then a burst flash of a few frames.
2. 4-5 shots of about 0.6-1.2 s: face close-up, then object insert, then hands, then group.
3. Give each shot its own flat colour with radial lines or dots instead of a set.
4. Push or shake lightly inside each shot; hard cut between them.

## 12. Other layouts
- Split screen: two framings side by side, divided by a wall or line, for simultaneous action.
- Depth staging: large heads in the foreground frame a small action far away.
- Return to host between gags, often with a new pose already set on the first frame.

## 13. What to ask the user before animating
Script, voice file, rig controls, and target length. Work in 10-20 s pieces and review each.

## 14. Animation principles, as applied here
- Anticipation: small opposite move, 2-3 frames, before jumps, throws, big turns.
- Squash and stretch: on impacts, takes and jumps; keep volume.
- Follow-through and overlap: hair, cloth, belly and props arrive 2-3 frames after the body.
- Arcs: hands and heads travel on curves, not straight lines.
- Slow in and out: ease walks and camera; snap comedy poses.
- Secondary action: one small extra (scratch, blink, prop fiddle) that does not compete.
- Exaggeration: push mouth, eye size and lean on punchlines.
- Staging: one idea per shot; the eye should find the subject at once.
- Eyes lead: pupils move 2 frames before the head turns.

## 15. Effects layer
- Speed lines or radial burst for shock and power-up.
- Dust puffs under fast feet and wheels; splats and drops for gross-out beats.
- Light beam or window wedge on the host set; vignette and single warm light at night.
- Soft ground shadow under every character.
- Fine paper grain over flat colour.
- Sweat, tears, anger marks only on the beat that needs them.

## 16. Graphics and text
- Title or ending card: distressed lettering on black.
- Phone or app panels sit to one side while the character reacts on the other; slide in over 6-8 frames.

## 17. Sound (working defaults, not analysed from the reference)
- Voice leads. Whoosh on fast moves, hit on the impact frame, short sting on reveals.
- Music under voice, changed with the mood of the gag.

## 18. Shot start
- About 90% of shots are already moving within 6 frames of the cut (measured). Do not open on a frozen pose.

## 19. Accuracy loop
1. Render, then run `python scripts/check.py render.mp4` (needs ffmpeg, numpy). Judge renders of 60 s or more; short clips give noisy ratios.
2. Fix every FIX line.
3. Compare side by side by eye with the reference for acting, staging and appeal. The script measures timing only.
