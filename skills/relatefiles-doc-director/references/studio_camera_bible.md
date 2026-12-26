# RelateFiles — Studio Camera, Lighting & Rig Bible

Distilled directly from `references/willpower_star_analysis/sheets/g01.jpg`–`g08.jpg` (*The Willpower Star* 31-minute superintelligence documentary).

## Set A — Main Desk & Poster Collage Wall (`00:00–04:10`, `05:30–20:30`)
- **Props:** Dark walnut studio desk, articulated boom arm + Shure SM7B-style dynamic broadcast mic + foam windscreen, clear water glass, tiled **evidence poster collage wall** behind host (warm/cool magazine & article tiles).
- **Lighting:** Warm soft key (`3800K–4200K`, camera-left 45°), cool blue/violet rim (`7200K`, rear right/left separating hair & shoulders), gentle soft fill (`fill:key ≈ 1:5`).
- **Cameras (`AgX - Medium High Contrast`, DoF `f/2.8` focused on host eyes):**
  - **`Cam_A_Desk_Front`**: `50mm`, straight-on chest-up medium shot, broadcast mic low center-right, poster collage fills frame edges.
  - **`Cam_B_Desk_Side34`**: `65mm`, angled ~32° from camera-left, tighter shoulders-up intimate framing for twists, quotes, & hard questions.

## Set B — Red Couch & Acoustic Slat Lounge (`04:30–05:00`, `20:50–31:00`)
- **Props:** Plush deep crimson sofa, **vertical walnut acoustic wood slats**, **warm amber LED tube lights** tucked between slats, deep burgundy pleated velvet curtain, side table with glowing warm shade lamp, dark moody floor/rug.
- **Lighting:** Soft warm key (camera-right/front), glowing amber practicals behind host, subtle cool teal/blue rim from opposite side (gives cinematic orange-teal documentary depth!).
- **Cameras (`AgX - Medium High Contrast`, DoF `f/2.6`):**
  - **`Cam_C_Couch_Front`**: `42mm`, centered red couch medium shot showing slats, curtain, warm lamp & glowing orange tubes.
  - **`Cam_D_Couch_Side34`**: `58mm`, tight angled ~30° shot for dramatic pauses, philosophical lines & outro CTA.

## Host Character Acting & Rig Rules (MPFB2 `game_engine`)
- Dark polo/casual shirt + thin rectangular dark glasses frame + short textured dark hair + natural skin SSS.
- Always pose using `acting.py` **rest-axis quaternion math** (NEVER raw Euler degrees on `game_engine` bones!).
- Continuous **idle breathing sway** (spine + clavicles), **natural blinks** every ~3s, **hand-gesture explanation cycle** (alternating palm-up / finger-point beats), subtle **head tilt/turns** toward active camera, relaxed curled fingers.
- Always run `bpy.ops.file.pack_all()` before saving `relatefiles_studio.blend`.
