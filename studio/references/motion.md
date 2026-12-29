# Motion (`scripts/motion.py`)
Render: `python motion.py demo out.mp4`, check: `python motion.py sheet out.png`.

- who: red, gyani, papa, mummy, chotu, nun, teacher, angel, uncle, capboy, toad, ghost, blob
- moves: idle, walk, run, jump, crawl (inchworm, lying), sleep, bow, dance, shiver
- expressions: normal, happy, talk, surprised, shock, angry, evil, rage, sad, cry, scared, bored, smug, sleepy

## Custom moves
Pass any mix to any character:
- `deform=dict(bend, wave, squeeze, phase, stretch, rot, lift)`: whole-body deformer, always seamless.
- `footL`/`footR=(dx,dy)`: leg targets. `wristL`/`wristR=(x,y)`: hand targets. `handL`/`handR`: preset or finger tuple.
- Animate by changing these a little each drawing (on twos).

A move overrides `expr`/`mouth_` only for sleep and shiver; otherwise merge your own: `figure('red',x,y,s,expr='sad',**move('walk',t))`.

## Limits
Front/3-quarter drawings only: no true back or side turn. Long skirts hide most of the leg movement. Very large bends (over 150) distort faces.
