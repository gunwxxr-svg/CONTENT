# Blender brief v2: how "The Tires That Won't Crush You" is made

Source: https://youtube.com/shorts/Myjedyp5Iwo (35.2 s, 2160×3840, 29.97 fps).
Method: about 640 frames read (10 fps across the whole film, plus every frame around each fast move and transition). Version 1 sampled 2 fps and mistook fast camera moves for cuts; sections 1, 5 and 6 are corrected here. The audio was not listened to (see "Not verified" at the end).

## 1. The format in one paragraph

A 35-second vertical film with no talking head and no text other than captions. A narrator reads about 95 words, and the picture shows *literally* what each phrase says, at the moment it is said. There are 4 continuous takes, one per location, holding 24 framings, so a new image arrives every 1.5 seconds on average. The camera never cuts inside a location and never stops moving. The look is "toy-box realism": realistic materials and lighting on slightly stylised characters, under a flat, saturated cyan sky.

## 2. Delivery spec

| Setting | Value |
|---|---|
| Canvas | 2160×3840 (9:16). 1080×1920 is fine for a first version |
| Frame rate | 30 fps |
| Length | 30–40 s, picture cut to the voiceover |
| Safe areas | Keep the subject in the middle 60% of the height. Captions sit at about 78% down. Leave the bottom 15% and the right edge free for the Shorts interface |
| Motion blur | On, and strong. Fast camera moves smear heavily |
| Depth of field | On, shallow. Background is soft in nearly every shot |

## 3. Visual style rules

1. **Sky:** a clean cyan-to-light-blue gradient, no clouds, no visible sun. It is the channel's signature and appears in every exterior. Use a gradient world shader, not an HDRI photo.
2. **Palette:** everything leans teal/blue (houses, truck cab, workshop walls). One warm accent per scene (pink bike and top, brown trousers, wooden truck bed).
3. **Lighting:** bright, soft daylight with gentle shadows. No dramatic contrast, even in the "danger" shots. Interiors are darker and teal-tinted with one soft key light on the character.
4. **Materials:** fully realistic PBR (wet mud, scratched metal, asphalt cracks, fur, cobblestones). The realism comes from textures, not from character design.
5. **Characters:** semi-realistic humans with slightly enlarged heads and simple faces, in the style of Daz/Character Creator figures. Expressions are broad and readable at thumbnail size (open mouth, wide eyes).
6. **Props are oversized and clean:** the hero object (the roller tire) is the largest, simplest shape in frame.
7. **Branding:** "ZACK D FILMS" is hidden on props (truck bed, a box on the workshop shelf). Do the same with your own channel name.

## 4. The three explainer devices

These are what turn a scene into an explanation. Use at least two per video.

| Device | Where it appears | How to build it in Blender |
|---|---|---|
| **Yellow highlight** on the object being named | Inflating skin (≈10 s), skins under the boat (≈13 s), tire contact patch (≈26 s) | Duplicate the mesh, scale slightly along normals, emission shader in yellow with transparency, keyframe opacity on for 0.5–1 s. Add Glare (bloom) in the compositor |
| **Cutaway** of the ground | Under the tire (≈26.5–28 s): the camera drops and the soil is shown in cross-section | Boolean-cut the ground mesh at the camera plane and give the cut face a soil-layer texture |
| **Animated arrows** | Inside the tire (≈27–28.5 s): white arrows with a blue glow run down and spread sideways | Curves with a bevel and arrowhead, emission material, animate the curve's Start/End mapping so they "draw on" |

## 5. Framing list (frame-accurate)

The film is **4 continuous takes, one per location, holding 24 framings**. There are no hard cuts inside a location: the camera flies to each new framing in 4–30 frames and motion blur hides the travel. A new framing arrives every 1.47 s on average (range 0.5–2.9 s). Frames are source frames at 29.97 fps, accurate to about ±2 frames inside a move.

"Hold" is the framing the camera settles into; it is never locked. "Move in" is the fast move that brings the camera there.

| # | Frames (s) | Words on screen | Framing (start → end) | Move in → hold | Ease |
|---|---|---|---|---|---|
| **Take A: street** |
| 1 | 0–20 (0.0–0.67) | She fell off her bike | Girl on bike, full figure ~55% of frame height, camera at bike height (~1 m), front three-quarter | Tracks with her and orbits ~90° to behind her | steady |
| 2 | 20–84 (0.67–2.8) | …bike / in front of a truck | Ground level (~0.3 m), girl lying across the lower third, truck head-on above her, wide lens (truck looms) | Whip orbit ~90° in 4 frames (20–24), then slow push toward the truck: truck grows ~30% | ease-out (fast in, settles) |
| 3 | 84–124 (2.8–4.1) | which rolled / right over her | Extreme low close-up beside her head, tire fills the top half | Orbit ~70° and push in 12 frames (84–96), then tracks with the tire | ease in-out |
| 4 | 124–150 (4.1–5.0) | but she stood up | High three-quarter behind her as she pushes up | Pull back and crane up ~1 m, follows her rise | ease-out |
| 5 | 150–192 (5.0–6.4) | without a scratch | Medium-full at chest height, truck behind her | Hold with a ~5% push | linear drift |
| **Take B: shore** (zoom-blur in) |
| 6 | 195–232 (6.5–7.75) | You see / earlier / a man | Man walking at the lens: full figure (45% of height) → face fills ~40% of width | Starts already fast (blurred), slows, then speeds up again into the face. Travels ~4x closer in 1.25 s | ease-out then ease-in |
| 7 | 232–257 (7.75–8.57) | saw a fisherman | Over-shoulder: his head as a big soft foreground, fishermen small (~10% of height) in the middle, longer lens, shallow DOF | Orbit ~150° round his head in 8 frames (232–240), then near-hold | ease in-out |
| 8 | 257–290 (8.57–9.7) | blow air | Fisherman medium → medium close | Fly-through push of many metres in 7 frames (257–264), then a push that settles | ease-in to the blur, ease-out after |
| 9 | 290–330 (9.7–11.0) | into animal skins | Profile, inflating skin across the frame, yellow highlight 10.1–10.5 s | Slow orbit ~90° | ease-out |
| 10 | 330–375 (11.0–12.5) | then / lay those skins | Ground-level close on skins under the hull | Orbit and drop in 12 frames (330–342), slow slide along the keel | ease in-out |
| 11 | 375–405 (12.5–13.5) | under their / heavy boat | Whole hull, low; highlight on the boat 12.9–13.3 s | Pull back and rise slightly | ease-out |
| 12 | 405–452 (13.5–15.1) | making it roll easily | Low wide side, men hauling the rope | Tracks right ~10 frames to reveal the men, slow push | ease-out |
| 13 | 452–488 (15.1–16.3) | up the muddy shore | Ground-level side of the boat | Fast low swing (5 frames), then pulls back and rises | ease-out |
| **Take C: workshop** (dissolve in) |
| 14 | 490–535 (16.35–17.85) | So / he copied that trick | Low wide, man carries the bag straight at the lens | Near-hold; the subject does the moving | — |
| 15 | 535–585 (17.85–19.5) | with floppy / rubber bags | High-angle close on his hands pressing the bag | Push in and crane up and over in 13 frames | ease in-out |
| 16 | 585–647 (19.5–21.6) | and strapped them / under a truck | Low three-quarter: man, wheel and truck front | Orbit ~100° and pull back over 25 frames as he lifts the bag, then slow drift | ease in-out |
| **Take D: mud and cobbles** (zoom-blur in) |
| 17 | 650–740 (21.7–24.7) | Now / on soft ground / where trucks normally sink | High three-quarter of the stuck truck | Settles out of the zoom blur in 3 frames, then a very slow push (longest hold, 3 s) | ease-out |
| 18 | 740–800 (24.7–26.7) | those bags / squashed flat | Low front, tire fills the frame, yellow outline | Pans right and drops to the incoming truck over 30 frames, then pushes into the tire | ease in-out |
| 19 | 800–850 (26.7–28.4) | and spread the weight wide | Ground cutaway, tire locked centre, arrows | Drops below ground in about 5 frames, then holds | hold |
| 20 | 850–912 (28.4–30.45) | letting the truck roll / straight on | High front aerial | Crane up and back in ~20 frames, then slight push | ease-out |
| 21 | 912–950 (30.45–31.7) | And because of / how it's built | Low side, man crouched at the wheel | Crane down and orbit ~60° in 13 frames, then lateral track | ease in-out |
| 22 | 950–965 (31.7–32.2) | how it's built | Close on him | Slow push | linear |
| 23 | 965–1030 (32.2–34.4) | it can roll over / people / without | Low front three-quarter, people lying in a row | Fast pull back along the truck in 20 frames, then drift right | ease in-out |
| 24 | 1030–1054 (34.4–35.2) | crushing them | Low behind the people, truck moving away | Orbit ~90° in 10 frames, slight push | ease-out |

### Location changes

| At | Frames | Transition | Length |
|---|---|---|---|
| 6.47 s | 192–198 (switch 194/195) | zoom blur: fast push into the old shot, the new shot starts in a fast push that settles | 6 frames (0.2 s) |
| 16.30 s | 488–493 | cross-dissolve while both shots move | 5 frames (0.17 s) |
| 21.63 s | 647–653 (switch 649/650) | zoom blur, same as at 6.47 s | 6 frames (0.2 s) |

## 6. Camera rules

1. **One continuous take per location; re-frame instead of cutting.** Change framing every 1.0–2.0 s (mean 1.5 s) with a fast move of 6–13 frames (range 4–30). Use hard cuts only where the location changes or a move is not possible.
2. **Fast moves are big:** orbits of 60–150°, cranes of 1–3 m, or fly-throughs that cover 3–10 m. Each one has an ease-in-out shape over 6–13 frames, and motion blur must be on so it smears.
3. **Holds are never locked:** after the fast move the camera keeps going 5–10% (push or drift) and decelerates (ease-out, roughly cubic), so it "lands" and settles.
4. **Start a take already moving:** the first 3–5 frames of a new location are the tail of a fast push, which settles in about 0.3 s.
5. **Time moves to words:** a move starts on the connective word (then, so, saw, and, but) and lands 0.15–0.4 s later on the noun, so the named thing is largest in frame as it is spoken. The hold covers the noun phrase.
6. **Low and wide:** ground level (0.2–0.4 m) for objects and anything lying down; chest or bike height (1–1.3 m) for standing people. Wide lens (about 20–24 mm full-frame, a 70–80° vertical FOV on 9:16) so near things loom. Use a longer feel (35–50 mm) only for over-shoulders and inserts.
7. **High angles are rare** (3 of 24): use them to show a whole situation (stuck truck, truck on the road) and hold them longest (1.5–3 s).
8. **Shallow DOF all the time:** foreground and background both soft. Over-shoulders put a blurred head in the near third of the frame.
9. **Location transitions last 5–6 frames:** a zoom blur (end the old take with a 2–3 frame fast push in, start the new one in a 3-frame fast push that settles) or a 5-frame dissolve.
10. **Composition:** the subject sits in the middle 60% of the frame height, often in the upper middle. Captions sit at 78% of the height in the reference, and faces never go under them.

### How to build this in Blender

- **One camera per location**, animated along the whole take. Do not make one camera per framing.
- **Key each framing twice:** once where the fast move lands, once at the end of the hold 5–10% further along. Put the fast move's start key 6–13 frames before the landing.
- **Easing:** Bezier with ease-in-out on the fast move, ease-out into the hold. Keep the hold's two keys close to linear so the drift never stops.
- **Aim with a Track To target** (an empty), and key the target as well, so orbits stay locked on the subject.
- **Motion blur on**, shutter about 0.5. Without it the fast moves read as jump cuts.
- **Zoom-blur transitions:** end the take with a 2–3 frame push toward the subject and start the next with a 3-frame push that settles. Add the radial blur in the compositor or the edit.
- **Timing sheet first:** list each caption's word times, then place every landing key 0.15–0.4 s after its connective word.

## 7. Asset list for this video

| Type | Items |
|---|---|
| Characters (rigged) | Girl; inventor in two outfits (trench coat, and shirt with braces); 2 fishermen in fur parkas; 4 townspeople; truck driver |
| Vehicles | Roller truck (teal cab, wooden bed, 6 roller tires, chrome guards); ordinary blue truck; pink bicycle with basket |
| Props | Wooden boat with fish load, rope, sealskin in two states, rubber bag, workshop tools and pegboard |
| Environments | Suburban street; arctic shore; workshop interior; mud field with tree line; cobbled street |

## 8. Technique notes for the hard parts

| Effect | Suggested approach |
|---|---|
| Tire wrapping around a body | Shape keys or a lattice driven by hand, not a soft-body simulation. It only needs to read for 1.5 s |
| Skin inflating | Two shape keys (limp, inflated) blended over about 1 s |
| "Floppy" rubber bag | Shape keys for the dent under his hands, plus a slight wobble on set-down |
| Deep mud | Displaced plane with a glossy wet material; sink the truck by animating it down and adding a displaced rim |
| Fur parkas | Hair curves on the trim only; keep the body of the coat as textured mesh |
| Character animation | Mocap or library clips (walk, fall, crawl, push-up, pull rope, kneel) cleaned up by hand. Faces use a few shape keys only |
| Rocks, cobbles, debris | Geometry Nodes scatter |
| Render engine | Eevee for speed is enough for this look; Cycles only if reflections on the chrome and wet mud matter |

## 9. Captions

- White bold sans-serif (Verdana Bold or similar), thin black outline plus soft drop shadow.
- 1–3 words on screen at a time, sentence case, no punctuation.
- Centred, at about 78% of frame height.
- Hard switch on the spoken word. No pop, bounce, colour or emoji.
- Add these in the edit, not in Blender.

## 10. Workload reality check

One 35-second short like this needs 5 environments, about 10 rigged characters and 2 hero vehicles. That is a team-and-asset-library workload at a daily posting rate. For a solo designer, plan around 1–2 locations, 2 characters and one hero object per video, and reuse a kit of environments.

## Not verified

- **Audio:** not listened to. Analysis shows continuous sound with no silent gaps, which is consistent with voiceover over music and effects, but the music style and sound effects are unconfirmed.
- **Software:** the brief assumes Blender because that is the target tool. The original studio's actual software is not known from the video.
- **Lens, orbit angles and travel distances:** estimated by eye from the frames.
- **Caption height:** captions sit at about 78% of frame height in the reference.
