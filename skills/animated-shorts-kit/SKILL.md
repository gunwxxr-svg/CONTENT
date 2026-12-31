---
name: animated-shorts-kit
description: Make viral-style 2D-character / 3D-world animated story shorts (YouTube Shorts, TikTok, Reels) with Claude, Three.js and Remotion. Use when someone wants to plan, script, build, check or improve an animated short — story formula, 20 ready characters, grocery-store and 1930s-downtown sets, camera rules, agent team, logic/framing checkers and a version workflow.
---

# Animated Shorts Kit

A starter kit from a real 2-video project (a 1930s shopping-cart story and a parking-meter story).
It gets you to roughly 80% of a finished short on day one; your own taste and the last round of fixes do the rest.

## What is inside
| Folder | What | Read it when |
|---|---|---|
| `references/01_WORKFLOW.md` | The 4-step method + versions, render, checks | Always first |
| `references/02_STORY_FORMULA.md` | Topic test (hidden mechanism), hook, the 8 story beats, script voice, ending, captions, sound | Picking an idea, writing the script |
| `references/03_CAMERA_GRAMMAR.md` | Measured camera rules (push-ins, travel instead of cutting, framing) | Planning shots |
| `references/04_SHAPE_GUIDE.md` | Character shapes, proportions, line weight | Building/editing characters |
| `references/05_AGENT_TEAM.md` | Ready prompts for the agent team, the director and the judge | Improving a version |
| `references/06_CHECKS.md` | Logic + framing checklists and hard gates | Before every render |
| `references/07_BASIC_LIGHT.md` | Simple light rules | Lighting a scene |
| `references/08_PREMIUM_LIGHT.md` | Premium light: the measure → compare → prompt method, the two light tiers (Lite / Full) and every prompt we used | Making it look premium (always, after v1) |
| `references/09_AFTER_V6.md` | After premium light: more ink lines, natural contact shadows, colour vs the reference, story look hooks, the background music bed, the Shorts/Reels thumbnail, measuring tools | Polishing (v4+), adding music, making the thumbnail |
| `references/10_RICKS_CRAFT.md` | The reference channel's craft mapped to the kit (staggered expressions, camera follows the words, creative angles, the world reacts, real SFX), set detail (one-off objects, dressing, `detail.py`), plus video-3 lessons (type-check, set colours drive the look, bright+colourful metric) | Planning shots, polishing (v4+), before adding SFX |
| `references/11_VIDEO4_LESSONS.md` | Video-4 lessons (approved v7): body acting (REST arm, POSTURE, TAKE hop), seated knee bend + chair behind the cut-out, no fast jitter (arm shake), squarer RC heads, pitch black (`BLACK`) + S-curve grade + light pools (`Patch`), painted unlit ceiling, dense CC0 SFX on every cut/move/action (`tools/sfx_dense.py`), thumbnail recipe | Acting/sitting fixes, colour vs reference, SFX pass, thumbnail |
| `references/12_POLYHAVEN.md` | Poly Haven CC0 photo textures + 3D props for the sets: pick → ask (sizes via `tools/polyhaven.py`) → download → wire in with `engine/look/ph.tsx` (`phMat`, `<Prop>`), colour gains, the ThreeCanvas redraw fix, gotchas | Building every set (step 4) |
| `references/13_VOICE_DELIVERY.md` | Make the Kokoro voice sound human: per-line pace, phrase stress (`parts`), pitch, energy blend, character voices, beats, breaths, room; A/B with the user; keeping ~45 s | Making the voiceover (before timing) |
| `references/14_CLOUD_AND_PITFALLS.md` | **Cloud Sharding (`shards: 16/20`), `16:9` YouTube vs `9:16` Shorts, Free Fish Audio (`s3-pro-free` / `s2.1-pro-free`), Character Voice Search (`fish_voices.py`), & All 3D/Framing/Devanagari Pitfalls** | **Always read before building a scene or triggering CI render** |
| `references/15_FREEDOM_AND_VARIETY_V2.md` | **Engine v2 Freedom & Anti-Repetition Bible:** unlimited runtime `style` characters (16 hats, 15 outfits, 11 hair styles, 24 handheld `item` props, 34 poses, `aura`/`rotZ`/`id`), `fx/vfx.tsx` particles/crowds/fire/water, `kits/biomes/biomes.tsx` outdoor/mine/castle/western/city/forge blocks, `dissolve`/`wipe` transitions, `foley_lib.py`, `polyhaven.json` auto-loader, & mandatory `style.json` | **Always read when designing every unique video** |
| `library/characters/` | 22 starter characters + unlimited runtime overrides (`look`) | Casting |
| `library/environments/` | Grocery store, workshop, downtown street + v2 biome kits (`biomes.tsx`) | Building the set |
| `code/` | Working v2 studio: characters/rig (`parts_v2.ts`), biome kits, `vfx.tsx`, camera/transitions, checkers, premium render (Lite / Full), `foley_lib.py` | Building the video — read `code/CODE_README.md` |

## How to work with the user
1. Ask what the story is (or help pick one). Pick a hidden mechanism, not a fact: run the 4-question topic test in `02_STORY_FORMULA.md`. Fact-check the mechanism, and check nobody has already made the same short.
2. Write the script with `02_STORY_FORMULA.md` (~45 s for Shorts/Reels, or structured multi-beat for `16:9` YouTube, one-sentence hook, no year/"once upon a time" opening): rival mocks, evidence goes against the hero first, "You see," explains with an everyday analogy, end on impact or a sting line.
3. Plan shots with `03_CAMERA_GRAMMAR.md`, `10_RICKS_CRAFT.md`, and **`15_FREEDOM_AND_VARIETY_V2.md`**: write `style.json` first so NO two consecutive videos reuse the same biome, palette, time-of-day, or camera opening. Use `dissolve`/`wipe` transitions, varied angles (low puddle reflections, high crane/top-downs, whips), and physical 3D metaphors (`FlipCounter`, `BarChart3D`, `InstancedCrowd`) instead of flat wall text cards.
4. Build with `code/` (see `code/CODE_README.md`): copy `src/videos/01_example`, edit timeline/stage/takes/set. Use runtime `style` overrides, `item` props, `aura`, `rotZ`, and new `ActName` poses so every character fits the script's world. Use `OUTDOOR = true` + `<SkyDome>` + `<TerrainPlane>`/`<OceanHorizon>` for outdoor worlds, OR enclose **all 4 walls + ceiling** in `solids.ts` + `GROCERY_FX = false` for custom indoor rooms. **Optional CC0 textures/models:** add `polyhaven.json` and CI auto-loads them. Characters stay flat 2D cut-outs.
5. Type-check the story (`npx tsc --noEmit -p src/videos/<id>/tsconfig.json`) and run `check_logic` + `check_framing` (`06_CHECKS.md`) — `0` errors before cloud render. **Always render via GitHub Actions cloud with `shards: 16` (or `20`) and `"look": "full"`** in `reel.json` (never render heavy jobs slowly on local PC / Termux!). Support both `16:9` YouTube (`1920×1080`) and `9:16` Shorts (`1080×1920`).
6. Inspect the lightweight `< 1.5 MB` contact sheets artifact (`x-supreme-sheets-*`, frames every ~0.5 s) BEFORE delivering. Check white-voids, cropped faces, lighting, captions, and set detail (`10_RICKS_CRAFT.md` §D & `11_VIDEO4_LESSONS.md`).
7. Voice: never read the script flat. Use **Fish Audio FREE models only** (`s3-pro-free` default, `s2.1-pro-free` / `s2-pro-free` backup — search character voices like Oggy via `code/tools/fish_voices.py --search "<name>"`) with inline expression tags (`[excited]`, `[whispers]`, `[sighs]`, `[laughs]`), or `edge` fallback / `kokoro` for English. Real sound effects on exact words (`sfx_dense.py` / `sfx.py`) + soft background music bed (`music.py`).
8. The user is the final judge: deliver the public zero-login **GitHub Release `.mp4` download link** once verified cleanly.

## Light
Version 2 of this kit includes the premium light from our second video: two tiers, **Lite** (premium light + colour) and **Full** (Lite + sun-following face shading + brush line weight). Always use **`"look": "full"`** in `reel.json` for final renders. Polish with `09_AFTER_V6.md` (ink, shadows, colour, music, thumbnail).

## Sets: Poly Haven CC0 textures + 3D props (every short, from video 5)
Dress every set with real CC0 assets from polyhaven.com. Full guide: `references/12_POLYHAVEN.md`. **Characters stay flat 2D cut-outs**; never use 3D characters.
- **Ask first.** Run `python -I code/tools/polyhaven.py tex <ids> model <ids>` for sizes only, then show the user filename, source, size and total, and wait for a yes before `--get`. Skip anything over about 5 MB.
- **Wire in** with `engine/look/ph.tsx`:
  - `phMat(ph, id, rx, ry, '<old hex>')` lands the photo's average colour on the authored colour. Without that, the set goes muddy and dark.
  - `<Prop ph=… n=… p=… s=…/>` places a toon-converted glTF prop, using real metres.
  - The `<Redraw>` in `Video.tsx` must stay, or stills are captured before the assets load.
- **Where they help:**
  - Photo textures on walls, wood, doors and small ground patches. Not on huge ground planes, where they tile into an obvious grid.
  - Props in the foreground of close-ups, by doors and on stalls.
  - Render a close still of every new prop and check its era and look. `Barrel_01` is a red metal drum.
- **Expect a modest gain.** The bigger gap to Rick's Clips is modelled building detail.

## Voice: performed, not read (Free Fish Audio / Kokoro / Edge)
Give every line expressive delivery in `script.json` (`13_VOICE_DELIVERY.md` & `14_CLOUD_AND_PITFALLS.md`).
- **Fish Audio (Free-Tier Enforced)**: Set `"voice": "fish:<reference_id>"` (or `"voices": {...}` per speaker) and `"fish_model": "s3-pro-free"` (or `"s2.1-pro-free"`). `tools/cloud_studio.py` & `tools/fish_voices.py` search + live-verify character voices (`--search "Oggy"`) and strictly route requests to verified free models (`s3-pro-free`, `s2.1-pro-free`).
- **Pace & Stress:** quick build-up lines (1.2–1.4); slow, louder reveals (0.85–1.0, gain 1.1–1.2) with a `0.3–0.5 s` pause before reveals. Add inline Fish expression tags (`[excited]`, `[whispers]`, `[sighs]`, `[laughs]`) or `parts` stress.
- **Characters:** use `"voices": {"charA": "<id1>", "narrator": "<id2>"}` + `"speaker"` per line.
- **Local Pre-Check & Cloud Secrets:** Put `FISH_API_KEY` in GitHub Repository Secrets (`Settings -> Secrets -> Actions`) for CI; locally keep keys outside git (`.hardeep-studio.json` / `~/.config/hardeep-studio/config.json` or env var).

## X SUPREME Cloud Studio Integration (`reels/<project-name>/`)
1. Save every new project under `reels/<project-name>/` (never modify `skills/animated-shorts-kit/code/src/videos/01_example` or `_template` directly).
2. Standard `reel.json` for fast parallel cloud rendering (`~6-10 min` instead of `90 min`):
   `{"skill": "animated-shorts-kit", "look": "full", "aspect": "9:16", "voice": "fish", "fish_model": "s3-pro-free", "shards": 16, "workers": 2}`
   Use `"aspect": "16:9"` for YouTube widescreen (`1920×1080`) or `"aspect": "9:16"` for Shorts/Reels (`1080×1920`). Use `"shards": 20` for longer YouTube scripts (`60s–180s`).
3. Hindi, Hinglish & multi-voice audio is handled via `code/tools/voice_multilang.py` (with `fish` free models -> automatic `edge` `hi-IN-MadhurNeural` / `hi-IN-SwaraNeural` fallback), `NotoSansDevanagari-Variable.ttf` bundled in `public/fonts/`, and Devanagari word matching in `clock.ts` + `timeline.py`.
4. Read `references/14_CLOUD_AND_PITFALLS.md` before finishing every project to verify zero white voids, enclosed `solids.ts`, valid `Who` character literals, `'FS'` instead of `'WS'` indoors, SwiftShader-safe caps, and final zero-login Release link verification.

