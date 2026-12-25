---
name: blender-reel-pro-playbook
description: Battle-tested end-to-end playbook learned from building `neon-alley-pro` (Night Rain Alley) and `golden-avenue-pro` (Sunlit Curved Boulevard) in Blender 5.3 + HyperFrames + GitHub. Prevents recurring mistakes in reference matching, visual critic loops, Stage 1-8 lighting/clouds/volumetrics, GTX 1650 GPU performance, HyperFrames UI-motion/SFX, preview daemons, Instagram captions, and GitHub/website `.blend` packaging. Read BEFORE starting any new 8-layer Blender 3D transformation reel or reference recreation.
license: MIT
metadata:
  author: video-studio-pro
  version: "1.0.0"
  source_projects: ["neon-alley-pro", "golden-avenue-pro"]
---

# Blender 5.3 Pro 8-Layer Reel Playbook (Lessons Learned)

Distilled directly from `neon-alley-pro` (enclosed night/rain canyon) and `golden-avenue-pro` (open curved golden-hour boulevard + 3D clouds + `30 m/s` cloud shadow sweep). Follow every rule here so past mistakes never repeat.

---

## 1. Non-Negotiable Production Gate & Critic Discipline

1. **Strictly ONE Layer at a Time (+ Mandatory Zoomed Crops):**
   - Never batch-build later layers or start full video rendering before earlier layers are approved.
   - Per layer: implement `layers/l0N_*.py` → `qa_check.py (profile="render", qa_pass: true, qa_errors: [])` → render **1** fast preview + `l0N_vs_ref.png` full side-by-side **AND** `l0N_crops_vs_ref.png` (3-row zoomed close-ups: hero surface/brick relief, landmark/horizon alignment, foreground path/props) → independent `visual-critic` review inspecting **both** images → **inspect both actual images yourself via `read_file`** → wait for explicit user **`approve`** before Layer `N+1`.
   - Never soften Critic instructions or evaluate only downscaled full-frame images (`brick-rain-alley` proved downscaled thumbnails blind both Critic and model to flat bump tiles, shifted lamps, and pinched paths).
2. **Hard Loop Cap (`Max 3 Fix Rounds`):**
   - On `golden-avenue-pro`, chasing `100%` pixel-identical Canny edge overlap on Stage 1 grey blocks burned massive tokens without improving the final film.
   - If the critic still fails after **3 fix rounds**, STOP, save progress, and ask the user with side-by-side evidence.
3. **Critic Advises, Lead Engineer Decides:**
   - Never blindly obey every critic suggestion or let critic demand later-stage features early.
   - Always give the critic **strict stage scope** (e.g., Stage 3 = albedo/AO only, no sky/sun; Stage 4 = procedural texture/bump, no golden sunlight).
   - Critic inspects **rendered PNGs**, never Python code or object counts alone.
   - Always visually inspect the final render yourself before showing it to the user — in Stage 6 & Stage 8, users caught visual flaws (`milky haze`, `clouds stuck to buildings`, `PedSign on road`) that the critic missed!
4. **Preserve Backups Before Major Redesigns:**
   - Before replacing a lighting/sky/sun strategy, copy `l0N_*.py` and `_l0N.blend` to `*_backup_v1`, `*_backup_v2` (saved us repeatedly during `l06_sky` and `l07_sun` pivots).
5. **Dual-Reference Rule for Stage 1 (`Blockout`):**
   - Give the Stage 1 critic **TWO references**: the Stage 1 blockout frame AND the Stage 8 final frame. Judge structural readiness for Stage 8 (sky gap opening, building setbacks/heights, curved road corridor, overpass clearances) rather than subpixel grey-box Canny scores.

---

## 2. Project Lessons: Night Canyon vs Open Daylight Avenue

| Aspect | `neon-alley-pro` (Enclosed Night/Rain) | `golden-avenue-pro` (Open Daylight Curve) |
|---|---|---|
| **Difficulty** | Easier to mask distant flaws (tight alley, dark mood, neon focus) | Unforgiving (wide sky, horizon, shadows, glass reflections, clouds all exposed) |
| **External Textures** | `0` bitmaps (100% code) | `14` JP sign PNGs (`0.24 MB`, must `pack_all()` for distribution!) |
| **Volumetrics** | Flat night mist (`volume_bounces=0` OK) | **True 3D Volumetric Clouds** (`volume_bounces=3` REQUIRED!) |
| **Render (`67%` CUDA)** | `~3.9h` (`710+` frames) | `2h 48m 52s` (`764` frames, `s01` `4.6s/f`, `s05` `6.9s/f`, `s08` `12.5–13.3s/f`) |

---

## 3. Stage-by-Stage Engineering Rules (Fix Once, Never Repeat)

### Stage 1 (`Blockout / Model`) & Stage 2 (`Model / Base Colour`)
- **Physical 3D Hero Relief (NO 2D Bump Shortcuts):** For hero brick walls, stone courses, pavers, or paneled cladding (`brick-rain-alley`), NEVER fake depth on Stage 1/2 using flat `ShaderNodeTexBrick` bump maps. Model actual closed 6-face protruding 3D brick/panel meshes embedded into a recessed mortar backing wall (leaving clean window/door cutouts), and use **round cylinder wall-anchor rods** where pipes, AC brackets, or fire escapes penetrate brick walls so curved radial normals mathematically prevent coplanar `qa_check` z-fighting.
- **Shadowless Stage 1 Clay When Reference Is Shadowless:** Check whether Step 1 of the reference is shadowless studio clay; if so, enforce `use_shadow=False` soft AO studio clay lighting (`0` harsh black cast sun shadows across walls/floor) while preserving deep AO crevice readability.
- **Synchronized Framing Calibration (Width + Camera + Landmarks Together):** Fit focal length (`sensor_fit="HORIZONTAL"`), camera `X`, height, yaw, and `shift_y` across `2–3` timestamps before nudging buildings. Never change `alley_width` or corridor width in isolation — always re-calibrate `cam_x`, `cam_lens_mm`, far building cornice height (`skyline %`), and wall fixture heights (`lamp_z`) together via pinhole projection.
- **Corridor Clearance & Valid Support Check:** Double-check that zero buildings intrude onto the road/curb corridor, zero props lean outward into thin air (`verify lean tilt sign visually`), and scattered small pebbles/debris spawn strictly over solid pavers outside drain-grate cutouts (`0` floating parts in `qa_check`). Keep distant horizon towers outside the road corridor or past `avenue_length`.
- **Curved-Spline Prop & Decal Math (CRITICAL):** On curved roads (`s > curve_start_s`), **never** offset sign decals by global `s - 0.042` (drifts sideways!). Always offset along the prop's **local tangent**:
  `ctr = avenue_to_world(gs, lat, z, cfg) + (Matrix.Rotation(yaw_from_s(gs, cfg), 4, "Z") @ Vector((0.0, -0.042, 0.0)))`
- **Gantry/Pole Occlusion Check:** Before placing roadside signs (like `PedSign` / `通学路`), run `world_to_camera_view` across `t=1.5, 15.5, 24.5` so posts never eclipse behind foreground gantry poles.
- **Keep Multi-Slot Masks Synced:** Whenever moving a pole/prop in `l02_model.py`, immediately update its `s/lat` material mask range in `l03_color.py`!
- **Always Pass Absolute `--out` Paths** to `scene.py` (relative paths fall back to `C:\renders\...`).

### Stage 3 (`Color`), Stage 4 (`Texture`) & Stage 5 (`Materials`)
- **Start Photoreal From Stage 3 (Zero Cartoon Flat Shaders):**
  - Always convert hex colors via `hex_to_linear()` (never raw sRGB!).
  - Wrap base colors with `ShaderNodeAmbientOcclusion` (`ao_dist`, `ao_darken`) — including decals (`emit_strength=0.0` in daylight).
  - Use **real soft shadows** (`use_shadow=True`).
  - Set `visible_glossy=False` on canyon fill `AREA` lights so windows reflect the real sky & opposite facades instead of white rectangular softboxes!
- **Never Crush Dark Albedos:** Keep shutters, cast-iron grates, and galvanized guardrails readable (mid/dark gunmetal-bronze, not `#000000` black holes) so bounced light works.
- **Planar Wall Coordinates & Anti-Plastic Curb:** Use `_wall_planar_coords` for facade concrete formwork & grime; mute tactile curb strips (ochre stone, not bright plastic orange); blend `Voronoi` + high-frequency `Noise` + curved wheel-track darkening on asphalt.

### Stage 6 (`Sky / Lighting`), Stage 7 (`Sun / Weather`) & Stage 8 (`Air`)
- **AgX White-Blowout Prevention:**
  - *Neon Night (`neon-alley-pro` Stage 6):* Lower emission, boost pure chroma saturation, add minimal `~6%` core lift via `LayerWeight (Facing)`. Keep road pools tight (`SPOT` lights) so asphalt doesn't flood beige-tan.
  - *Daylight Sun (`golden-avenue-pro` Stage 6–7):* Never use wide `29°` whiteout sky gradients. Use a tight `~5°` HDR burst **behind** sculpted clouds paired with `CompositorNodeGlare('Bloom', Threshold ~ 3.2–3.4)`.
- **True 3D Volumetric Clouds (No 2D Sticker Blobs!):**
  - For daylight skies, build real 3D SDF `Principled Volume` clouds (`06_Sky_3DClouds`, `Anisotropy=0.64`, `volume_bounces=3`, `cam.clip_end=1500.0`) with internal 3D FBM density ridges (`0.35..1.0`) so sunlit puffs show 3D sub-puff crevices instead of flat white.
  - Aim soft cool sky-fill from **overhead/side** (zero front camera-flash fill that flattens clouds!).
- **Blender 5.3 `light_linking` Separation (Stage 7 Breakthrough):**
  - **Reuse** Stage 6's exact `06_Sky_3DClouds` in Stage 7 (zero cloud swap!).
  - Link `L07_CloudVolumeSun` → `06_Sky_3DClouds` only.
  - Link `L07_GoldenSun` → street receivers + `L07_CloudShadowCaster` (`blocker_collection`), **excluding** `06_Sky_3DClouds` so sky clouds never statically black out the street!
- **Physics-True Sunlight & Straight Shadows (NO Bent Cheats):**
  - Never bend sun rays or fake-warp shadows to match a reference. Align `az`/`el` against real `_diagnose_sun_sightline` raycasts (`>= 5/6 CLEAR_SKY`) and keep the `30 m/s` cloud shadow caster straight.
- **Stage 8 Haze Hygiene (NO Laser Streaks, NO Milky Veil):**
  - **NEVER** use `CompositorNodeGlare('Sun Beams')` next to reflective glass curtain walls (creates fake horizontal laser glare across glass!).
  - Keep volumetric mist **ultra-subtle ("bahut bareek")** and pushed behind the midground (`s=100..224m`, `base_density ~ 0.00038`) so midground buildings and dark skyline silhouettes stay razor-crisp!
  - Create diagonal shafts with invisible `L08_ShaftGobo_0..3` ray-splitters linked strictly via `light_linking` to `L08_AirHazeSun` + clean `Bloom`.
- **NEVER Double-Tint:** Never load `_l08.blend` and re-run `l06/l07/l08.setup()` on it — `_tint_material_albedo()` multiplies cumulatively and world nodes stack! Always rebuild cleanly from `scene.py` or clean base `_l06`/`_l07`.

---

## 4. GTX 1650 (4GB VRAM) Hardware & Resumable Render Playbook

1. **Why Blender Freezes on Stage 6/8 UI:** Live `3D Principled Volume` raymarching + `volume_bounces=3` + `ShaderNodeAmbientOcclusion` + `denoising_use_gpu=True` exhausts 4GB VRAM in `Rendered`/`Material Preview`.
   - **Safe Interactive Mode:** Stay in **Solid Mode**, switch Shading dropdown `Color → Texture`, and hide `06_Sky_3DClouds` / `08_Air` viewport Eye icons (`keep Render camera icons ON`).
2. **Refresh ALL Layer `.blend` Files First:**
   - If you edited `l02`/`l03` after saving earlier layers, run `render_stages.py --refresh-blends` BEFORE rendering so props like `PedSign` don't jump between stages!
3. **Always Run a 3-Frame GPU Benchmark First:**
   - Test `s01`, `s05`, `s08` at `--res-pct 67` (`724x1286`, `CUDA`, `OPENIMAGEDENOISE`, `use_persistent_data=True`, `use_light_tree=True`, `BELOW_NORMAL_PRIORITY_CLASS`).
   - **Visually inspect** the `s08` benchmark PNG via `read_file` before launching the full multi-hour batch (verify `volume_bounces=3, volume_step_rate=1.8, volume_max_steps=64` preserved cloud glow!).
4. **Animate Per-Frame Cleanly in `render_stages.py`:**
   - Keep `use_persistent_data=True` hot for static-setup frames (`s00_hook`, `s01..s06`, post-sweep `s07`, full-haze `s08`).
   - Only for active transition windows (`s07` while `cloud_shadow_active` / `t < 20.90s`, and `s08` `0.65s` fade-in), reload clean `_l06`/`_l07` per frame and call `setup(..., t=t_vid)` (zero double-tinting!).
5. **Windows Shell Safety:** Use PowerShell 5.1 syntax (`;`, not `&&`/`||`), and put multi-line Python helpers in `.py` files instead of inline `python -c` quotes.
6. **Optional Concept Check (`gflow-cli`):** Check offered Flow image models before calling (`--model nano2` = Nano Banana 2.1; `GEM_PIX_2` may not exist on migrated hosts). On day→night i2i prompts, explicitly ban lingering low-angle morning shadows, stray unmodeled neon lines, and off-frame objects.

---

## 5. HyperFrames Editing, `ui-motion`, Real SFX & Preview Daemon

1. **Follow User Approval Gates:** Finish Blender rendering first if user says render-only; build HyperFrames when instructed; **ALWAYS stop at live HyperFrames preview before final MP4 render!**
2. **Load `ui-motion` Skills First:** Read `ui-ux-pro-max`, `gsap-timeline`, `gsap-plugins`, `transitions-polish`, and `motion-design` before authoring `hud.html`.
3. **HyperFrames Contract & Visual Proportions:**
   - Encode PNGs (`724x1286`) → `1080x1920 @ 24fps` MP4 (`lanczos`, subtle `unsharp`, `-crf 13`, **`-g 1` intra-only** for stall-free seeking across `0.375s` wipe overlaps).
   - Use **`fromTo` only** (never `from`), `<template>` + `#root { inset: 0 }`, **never CSS `filter: blur()` on `<video>` footage**, **never tween `display`/`visibility` on `.clip`**.
   - **Bold Mobile Reference Scale:** Hook pill `~46px`, Layer title `~54px` (`62px` badge circle), Outro CTA `~52px`, **reading text floor `>= 28px`**.
   - **Safe Zones (`0` Warnings Across TikTok/IG/Shorts):** Position bottom-left HUD & centered Outro at **`y=1080..1086`** (`below y=1248` triggers bottom-edge safe warnings!).
   - **Zero HUD Frame Desync:** Drive `progCounter` from `displaySt` (same variable as badge title) so top never flips `06/08` while bottom still says `5 Materials`!
   - **Open/Close Asymmetry:** Enter `250–360ms` (`expo.out` / `power4.out` + subtle blur→0); Exit `150–160ms` (`power3.in`, zero bounce); number pop only on `#layer-num-badge` (`back.out(1.5)`). Expose `accentColor`, `ctaWord`, `ctaSub` as `data-composition-variables`.
4. **Real SFX Hygiene:**
   - Match ambience strictly to scene mood (`no rain bed on sunny day!`).
   - Measure **duration & `peak_s`** via `ffprobe` + PCM dump before placing; trim multi-second cinematic whooshes (`5.5s` → `0.80s`!), align `peak_s` to wipe midpoint (`t_cut + 0.17s`), avoid overlapping clips on the same `data-track-index`.
5. **Preview Daemon Rule:** Run `hyperframes preview <dir> --foreground --port 3004 --no-open` with **`IsDaemon: true`** (`--background` inside a normal command exits and kills the server when the shell ends!).
6. **Final Render & Verification:**
   - After user approval: `hyperframes render . --fps 24 --quality delivery --output .../renders/final/<slug>_final.mp4`.
   - Verify with `ffprobe`, `ffmpeg ebur128` (`target ~-14 to -17 LUFS, true peak <= -1.0 dBFS`), `look.py --tiles 5x2`, and `look.py --compare ref.mp4 --at <t>`, inspecting outputs with `read_file`.
   - Lint IG caption via `ig-caption/caption.py` (`Job A`, Line 1 `<= 125 chars`, **1 single ask** like `Comment FOLDER` — never put `link in bio` as a second competing ask in the caption body; put it in the Pinned First Comment!, `3/3` search keywords, `<= 5` targeted hashtags, `VERDICT: READY`).

---

## 6. Clean Distribution (`GitHub` + `pdfpage.tools/3d`)

1. **Pack External Textures Before Sharing:**
   - Run `bpy.ops.file.pack_all()` and save `*_l08_packed.blend` (`~1.35 MB` for `golden-avenue-pro`) so users get zero missing pink textures.
2. **Clean `github-repo/` Layout:**
   - Exclude `.blend1`, `__pycache__`, `backup_v*`, `renders/stages/`, `.hyperframes/`, and `.mp4`.
   - Embed **each reel's Stage 8 `preview.png` right in `README.md`**, with `?raw=1` 1-click `.blend` download link + `layers/` folder link directly beneath each image!
3. **Website Downloads (Zero Google Drive, Zero Link-Shortener Ads):**
   - Never use Google Drive (hits 24h quota lock on viral reels) or interstitial ad shorteners (`50–80%` drop-off + trust loss).
   - Serve tiny `.blend` files (`1.1–1.7 MB`) via **GitHub Raw / Releases direct URL** (`https://raw.githubusercontent.com/<user>/<repo>/main/...`) or static site `public/3d/`.
4. **Git Push on New Repo With Existing `LICENSE`:**
   - Use `git config --global user.name` & `user.email` (`@users.noreply.github.com` for privacy).
   - If `origin` exists: `git remote set-url origin <url>`.
   - Always run `git pull --rebase origin main` before `git push -u origin main`.
