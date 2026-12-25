# Battle-Tested 8-Layer Blender 5.3 Pipeline

> Distilled from real production runs on **Neon Alley (`neon-alley-pro`)**, **Golden Avenue (`golden-avenue-pro`)**, and **Brick Rain Alley (`brick-rain-alley`)**. Read `./skills/blender/blender-reel-pro-playbook/SKILL.md` for the full technical rulebook.

---

## 1. Why Modular Python Beats Single-Prompt 3D

Asking an AI for *"a complete rainy cyberpunk alley in Blender"* generates 2,000 brittle lines at once: materials break, meshes float, camera proportions drift, and nobody knows which block broke what.

Splitting the scene into **`config.py` + `layers/l01..l08` + `scene.py` (`set_state(layer, t)`)** turns a giant guess into **8 isolated, inspectable stages**:

| Stage | Module | What It Builds | Gate to Pass Next |
|---|---|---|---|
| **L01** | `l01_blockout.py` | Macro masses, corridor width, camera lock, road clearance | Proportion & skyline match in clay (dual-ref check!) |
| **L02** | `l02_model.py` | Physical 3D bricks, windows, pipes, signs, curb debris | `qa_check` `0` floaters/z-fight + zoomed hero relief crops |
| **L03** | `l03_color.py` | Linear base palette (`hex_to_linear`) + AO crevice shading | Clear part separation, zero `#000000` crushed blacks |
| **L04** | `l04_texture.py` | Procedural brick/asphalt grit, cracks, weathering (`0` bloat bitmaps) | 100% full-res crop check (cracks & puddles read cleanly) |
| **L05** | `l05_materials.py` | Roughness variation, wet sheen, IOR `1.333` puddles, brushed metal | Clear specular reflection delta vs Layer 4 on same frame |
| **L06** | `l06_lighting.py` | HDR/Sky OR Practicals, window bounce, 3D SDF clouds | Soft bounce, `visible_glossy=False` on canyon fill lights |
| **L07** | `l07_weather.py` | Rain streaks (GeoNodes), puddle splash ripples, `light_linking` | No flat decals; ripples break reflections naturally |
| **L08** | `l08_air.py` | Subtle `Principled Volume` haze + Blender 5.3 AgX Bloom | Ultra-subtle depth fog (`no milky wash`, `no Sun Beams glare`) |

---

## 2. Hard-Won Mistakes & Exact Fixes (From Our Trial & Error)

1. **Downscaled Previews Hide Bugs -> Always Render 3-Zone Zoomed Crops:**
   - Checking a single tiny portrait thumbnail hid flat `ShaderNodeTexBrick` walls, misaligned street lamps, and pinched alley exits.
   - **Rule:** Every stage MUST output `l0N_vs_ref.png` AND `l0N_crops_vs_ref.png` (top hero wall/surface relief, rear landmark/horizon setback, foreground road/props).
2. **Physical 3D Relief Instead of Flat Bump Maps:**
   - Model real closed 6-face bricks/pavers recessed against mortar walls (`use_shadow=False` soft clay when Stage 1 reference is shadowless) + cylindrical wall anchor rods where pipes/AC brackets meet brick so curved normals prevent coplanar `qa_check` z-fighting.
3. **Alley Width / Focal Length Must Lock Together:**
   - Never widen or narrow a street without recalibrating `cam_x`, `cam_lens_mm`, far-facade cornice height, and lamp height together. On curved splines, offset decals along the prop's local tangent rather than world `Y`/`s`.
4. **3D Volumetric Clouds + Blender 5.3 `light_linking`:**
   - Flat cloud planes look plastic. Build true 3D SDF `Principled Volume` clouds (`Anisotropy=0.64`, `volume_bounces=3`, `clip_end=1500`).
   - Use Blender 5.3 **`light_linking`**: link `CloudVolumeSun` ONLY to clouds, and exclude clouds from your main street key light (`GoldenSun` + `CloudShadowCaster`) so sky clouds never turn the whole road black.
5. **Never Double-Tint `_l08.blend`:**
   - Always rebuild from base `scene.py` or clean `_l06`/`_l07` snapshots. Calling `l08.setup()` repeatedly on an already-saved `_l08.blend` compounds world/albedo tinting!
6. **Laptop / 4GB VRAM (`GTX 1650`) Stability:**
   - Set **3 CPU threads + `BELOW_NORMAL_PRIORITY_CLASS`**, enable `use_persistent_data=True` + GPU OIDN denoise where VRAM fits, hide heavy volume collections in interactive viewport (`keep render camera ON`), benchmark 3 frames (`s01`, `s05`, `s08`) first, and save frame-by-frame with `use_overwrite=False` so renders resume cleanly after pauses.
7. **Distributing `.blend` Files:**
   - If using external PNG decals (like Japanese shop signs), always call `bpy.ops.file.pack_all()` and save `*_l08_packed.blend` before uploading to GitHub or `pdfpage.tools/3d`.
