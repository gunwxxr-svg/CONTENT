# Animation grammar (from storyboard frames 00:00-07:09 and 08:24-09:33, one frame every 3 s)
Missing from the references: 07:12-08:21. Timing between frames cannot be read from these.

## Structure
- Narrator set comes back again and again between gags.
- A story beat: wide establishing shot, then closer shots for reactions.
- A wide shot may be held long while small characters act inside it (village house at night).
- Characters stand in the lower third; narrator sits right of centre.
- Drama: tilted or wide-angle framing. Punch: radial speed lines, flat colour, white or black cutaway.
- Foreground heads or shapes frame the shot.
- Episode ends on a "TO BE CONTINUED.." card.

## Shot list (`scripts/director.py shots.json out.mp4 [voice.wav]`)
One entry per 1-3 s: scene, dur, opts, cam [zoom start, zoom end, cx, cy], tilt, shake, chars (who, x, y, scale, move, to, expr, mouth_, pose ...).
`mouth_="talk"` with move idle flaps the mouth (not true lip-sync).
Example: `DEMO` in director.py.

## Keeping it alive
Every shot needs at least one moving thing: push-in, fan, flame, pendulum, clouds, embers, blink or talk. Animate on twos.
