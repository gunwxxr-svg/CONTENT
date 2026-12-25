# Visuals guide: people, sets, props, textures, fill, light

Companion to the script guide (`script_patterns.md`) and the camera guide (`camera_rules_v3.md`). It records what the Zack D look needs and what four rounds of iteration on the hanged-man short taught us about getting there in Blender from code.

The reference observations come from frames of "The Tires That Won't Crush You". The build notes come from the `hanged_man/` project. Our result is stylised indie 3D, not his studio realism; the last section says where the gap remains.

## 1. The target look

"Toy-box realism": realistic materials and lighting on clean, slightly stylised shapes.

| Element | What he does |
|---|---|
| Sky | Flat cyan-to-light-blue gradient, no clouds, no visible sun. In every exterior |
| Palette | Leans teal and blue, with one warm accent per scene |
| Materials | Fully realistic: wet mud, scratched metal, cracked asphalt, fur, cobbles |
| People | Semi-realistic, slightly large heads, broad readable expressions |
| Hero prop | The biggest, simplest shape in frame |
| Frame | Full. Trucks, rocks, walls and mud fill it edge to edge |
| Light | Bright daylight with clear shadows and a soft background |

## 2. What each iteration fixed

| Round | State | What was wrong | Fix |
|---|---|---|---|
| 1 | Boxes, cylinders and spheres, flat colours | Read as a blockout | — |
| 2 | MPFB people, PBR textures, per-scene lights | Horses and the signing hand still crude; camera static | Real characters and materials are the single biggest jump |
| 3 | Rigged horse, posed hand with drawn signature, camera re-framing | Frames half empty, camera too far, blank faces, solid-block glow, fake props, flat light | Replace remaining primitives; study the camera frame by frame |
| 4 | Fuller sets, real props, outline glow, contrast lighting, facial acting, closer camera | See section 9 | Fill the frame and get close |

Lesson: fix assets first, then fill, then light, then camera distance. Better animation code does not rescue primitive shapes.

## 3. People

**Build**
- Use MPFB (MakeHuman for Blender). It runs headless, so the cast is generated from a script.
- Every character needs skin, eyes, eyebrows, eyelashes, hair or a hat, and clothes. A bare body is not usable.
- Asset packs used: system assets, shirts, pants, shoes, suits, hats, dress. Two are CC-BY (the hats pack with bowler and trilby, and the suits pack with the gown) and need a credit.
- Rig: the game-engine skeleton. Scale so the head top is at 1.8 m (women about 1.65 m).
- Build the cast once into a library file and instance it per scene. Fifteen characters took about 26 seconds.

**Keep the cast recognisable**
- Give each lead one fixed silhouette and colour: Marion is a white shirt and no hat; Cameron is a brown jacket and tan hat.
- Recolour clothes by tinting their own texture, so folds and seams survive.
- Vary townsfolk by age, skin tone, hat and clothing colour. Nine distinct extras were enough.

**Pose and move**
- Drive bones, never whole body parts. Thigh, calf, upper arm, forearm and head cover walking, sitting, hands behind the back and head shakes.
- Walk cycles need a knee lift and a hip dip or they read as rocking sticks.
- Add spine lean, shoulder slump, breathing and finger curls. Flat open hands look like paddles.

**Faces**
- Build shape keys from MPFB's face units: mouth open, smile, frown, brows up and down, wide eyes, squint, blink.
- Name expressions and key them to the narration: fear, plead, shout, anger, smile, uneasy, shock, stern, puzzled.
- Add teeth and tongue, and make brows and lashes follow the same keys, or they detach when the mouth opens.
- Instances share mesh data. Give each acting character its own copy of the face meshes, or every copy of that character changes expression together.
- Add seeded blinks and eye direction. A face that never blinks reads as a mannequin.

**Hands on props**
- Use inverse kinematics from shoulder to wrist and pose each finger by curling its bones.
- Parent the prop to the hand bone. For writing, make the pen tip the master and let the wrist follow it.

## 4. Animals and vehicles

- Do not build animals from primitives. A free CC0 rigged horse with walk and gallop clips replaced ours in one pass.
- Match gait speed to ground speed, and pick walk or gallop by speed. Some foot slide remains unless each hoof is matched.
- Move vehicles at constant speed with one key per frame. Eased motion makes the gait and wheels look wrong.
- Connect animal to vehicle: collar, traces and a strap to the tongue. Without them the horses float in front of the wagon.
- Wheels need spokes, rims and hubs so the spin is visible.

## 5. Sets

- Build each location as a real place, not a floor with objects on it.

| Set | Minimum that read as real |
|---|---|
| Gallows | Planked deck, braced posts, stairs with rail, hinged trap, beam |
| Town street | False fronts, porches with posts, windows, doors, sign boards, boardwalks |
| Courtroom | Panelled walls, bench with front panel, flag, railing, gallery benches, lit windows |
| Church | Clapboard walls, gable roof, steeple, steps, arched door, fence, gravestones |
| Riverbed | Irregular rocks, driftwood, reeds, a river with banks |
| Office | Walls and ceiling, desk, blotter, lamp, nameplate, a document with real text and a seal |

- Interiors need a ceiling and their own lights. A room lit by the sun through a missing roof looks wrong and leaves faces in shadow.
- Keep positions and key dimensions stable when upgrading a set, so animation and cameras still work.

## 6. Props

- A prop must survive a close-up, because the camera will go there.
- The noose is the example: a straight rod with a ring read as a collar on a stick. A knot of about eight wraps over an oval loop on a tapered rope reads as a noose.
- Build the thing the narration names in most detail: gavel with a sound block, a pen with barrel, nib and clip, a document with a letterhead and signature line.
- Draw action, do not fake it. The signature is a curve revealed behind the pen tip, in sync to within a millimetre.

## 7. Textures

- Use real PBR sets (colour, roughness, normal). Poly Haven is free and CC0; fifteen 1k sets (20 MB) covered everything.
- Project textures in object space with box projection. No UV unwrapping is needed, so code-built geometry gets textured automatically.
- Set a real-world tile size per material, or grain looks wrong.

| Material | Texture | Tile size |
|---|---|---|
| Planks | Weathered planks | 1.6 m |
| Dark wood | Rough wood | 0.9 m |
| Painted walls | Painted planks, tinted | 1.2 m |
| Dirt ground | Dry mud | 1.6 m |
| Rock | Boulder | 0.8 m |
| Coat cloth | Wool herringbone | 0.2 m |
| Shirt and trousers | Linen, denim | 0.12 m |
| Rope | Hessian | 0.08 m |

- Tint by the object's intended colour. Paint and fabric take only the texture's light and dark pattern; natural materials keep some of the texture's own colour.
- Break up tiling on large ground planes by mixing two scales with noise.
- Assign textures by material name, so any new prop using "wood" or "dirt" is textured without extra work.
- Fabric weave barely shows at most distances. It is not worth more effort than a basic set.

## 8. Fill, light and highlight

**Fill the frame**
- The biggest visible gap was emptiness: about half of each frame was sky and bare ground.
- Dress every scene: rocks, grass tufts, bushes, fences, telegraph poles, barrels, crates, parked wagons, background buildings.
- Break the horizon with hills, mesas and tree lines.
- Keep the action corridor clear. Nothing above knee height within about 2.5 m of the subject's path, and nothing between camera and subject.
- Put dressing behind and beside subjects, with low items at the frame edges as foreground.
- No clouds. The sky stays clean.
- Filling works together with camera distance. Getting closer and lower removes more empty frame than any amount of scatter.

**Light**
- Lower the sun to 30–38 degrees and aim it from the side, so shadows fall across the frame.
- Keep the sky bright for the camera but reduce it as a light source, so shadow sides go darker.
- Warm key, cool fill, and a rim light on the main characters.
- A gentle contrast curve. Do not crush the cyan sky.
- Shallow depth of field (f/1.4) focused on the subject.
- Watch hats: a low sun puts the face in shadow under a brim.

**Highlight**
- The yellow highlight is an outline, not a fill. A solid yellow shell makes the object look like a placeholder.
- Build it from inverted-hull shells: a thin bright core and two soft halo layers. The object's own surface stays visible inside.
- Fade in and out over about 6 frames, on the word that names the object.

## 9. Where ours still falls short

- **Bodies:** no motion capture. Movement is keyed by hand and reads stiff next to his.
- **Faces:** expressions read, but teeth look like a bright blob and wide mouths can stretch the lips.
- **Hands:** the pen grip is a pinch, not a relaxed hold.
- **Empty areas:** the riverbed and one prairie tracking shot still show about a third bare ground.
- **Dark scenes:** the town street is dim, and the hat shadows Cameron's face in his close-up.
- **Trees:** low-poly and flat-coloured.
- **Casting:** the 1987 official is the old judge character reused.
- **Review depth:** the final renders were checked by the build agents from sampled stills, not watched at full speed.

## 10. Pipeline

Everything is built from code and rendered headless, so any piece can be regenerated.

| File in `hanged_man/` | Job |
|---|---|
| `build_scenes.py` | Builds the 10 scenes and all cameras; calls the modules below |
| `characters.py` | Generates the MPFB cast and face shape keys |
| `acting.py` | Expressions, blinks, body life, keyed to the narration |
| `horses.py` | Rigged horse, gait and harness |
| `sets.py` | Gallows, wagon, town, church, courtroom, riverbed, set dressing |
| `office.py` | The signing shot |
| `textures.py` | PBR materials by name, and all lighting |
| `fx.py` | Outline highlight |
| `render_all.py` | Renders each scene to its clip |

- Render cost: about 1–2.5 seconds per frame at 1080×1920, roughly 30 minutes for the 1,115-frame film.
- Split work by file. One module per concern let several agents work at once without overwriting each other.
- Always test in background Blender on a private copy, and look at rendered frames. Checking still frames by rendering a one-frame animation avoids wrong-camera and stale-visibility errors.

## 11. Checklist for the next video

1. Cast generated with clothes, hair and a fixed look per lead.
2. No primitive stand-ins left for people, animals, vehicles or named props.
3. Every material textured at real-world scale.
4. Every scene dressed; horizon broken; action corridor clear.
5. Interiors have ceilings and their own lights.
6. Sun low and from the side; rim light on leads; faces not under hat shadow.
7. Highlight is an outline, timed to the word.
8. Faces keyed per line, with blinks.
9. Camera close enough that the subject fills 60–80% of frame height (see the camera guide).
10. Credits list any CC-BY assets used.
