# Main character 1: Red (name not yet given)

## Design lock (keep identical in every shot)
- **Hair:** big cloud-like curly mop, dark maroon `#6d0412`, shadow `#540013` on the right. Jagged bangs, small curl strands, covers the top of the ears.
- **Head:** very large and wide, chubby cheeks, flat broad chin. About as tall as torso + legs.
- **Skin:** `#f9ccd1`, shadow `#b77788` as one hard-edged side shape.
- **Eyes:** large white ovals, slightly uneven (his left eye on screen right is taller), tiny ring or dot pupils, crease lines below.
- **Brows:** short thick black blobs; thinner and angled for anger.
- **Nose:** none; only small wrinkle lines between the brows.
- **Ears:** round, with a curl line inside.
- **T-shirt:** white, one wide crimson band `#bc3a68`, crimson collar and sleeve cuffs. Shadow `#a88a9a` / `#701943`.
- **Bottom:** blue `#4959b1`.
- **Hands:** chubby, four digits. **Line:** near-black `#120508`, 4 px at 1280x720.

## Guessed (not visible in the references)
Legs, feet (drawn bare) and pants length. Ask the user for a full-body image to fix them.

## Controls: `hero(x, y, pose, expr, mouth_, scale, flip, look, blink, tilt, bob, squash)`
- pose: idle, raise, reach, explain, hips, scheme, teach, panic, up
- expr: normal, surprised, talk, angry, evil, scared, rage, bored, smug
- mouth_: rest, M, o, O, E, A, smirk, grin, grit, scream

## Usual pairs
Talking: talk + E/A. Shock: surprised + o. Fear: scared + grit. Gag rage: rage + scream + speed lines. Plotting: evil + grin + scheme. Lecture: smug + M + teach.

## Limits
Front view only. Jaw drops automatically with open mouths. No side, back or walk cycle yet. Props (pointer, monster head, phone) are not drawn.

## Hand control
`handL`/`handR`: a preset name or a (thumb,index,middle,little) tuple, 0 to 1. `wristL`/`wristR`: (x,y) target in traced coordinates; the elbow is solved.
