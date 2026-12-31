# 12 · Poly Haven CC0 textures + 3D props (video 5, The Desert Freezer)

Use this on every new short, while building the sets. Use real CC0 assets from polyhaven.com (photo textures and 3D props) for the set's
surfaces and small props. **Characters stay flat 2D cut-outs**, never 3D models. The assets keep the toon shading and ink lines.

## A · Pick and ask
1. Browse the ids: `https://api.polyhaven.com/assets?t=textures` and `?t=models`. The responses are metadata only, so they need no OK.
2. Choose about 5–8 textures (walls, ground patches, wood) and about 8–12 props that fit the world and its era.
3. Run `python -I tools/polyhaven.py tex <ids…> model <ids…>`, which prints the sizes only.
4. **Ask the user before downloading.** Show a table of filename, source (polyhaven.com, CC0), size and where each one goes, plus the total.
   Video 5 was 19 assets, about 31.5 MB. Drop any single asset over about 5 MB.
5. On a yes, run the same command with `--get`. Files land in `assets/polyhaven/`. Then link them in: `ln -sfn ../assets/polyhaven public/polyhaven`.

## B · Wire in (`src/engine/look/ph.tsx`)
- Set `TEX` and `MOD` to the ids you downloaded.
- Call `const ph = usePH()` in the set's material hook. Make that `useMemo` depend on `[ph]`, and return `ph` with the materials.
- Return the set data from `useSetData` inside a `useMemo`. The Redraw in `Video.tsx` repaints when that object changes.
- Textures: `ph ? phMat(ph, 'clay_plaster', rx, ry, '#d6ae7a') : <drawn fallback>`.
  - The last argument is the old authored colour. A per-channel gain lands the photo's average on that colour, so the grade keeps working.
  - Without it, photo albedo makes the set muddy and dark.
  - `rx` and `ry` are tiles per box face, because box UVs run 0..1 on each face.
- Props: `<Prop ph={m.ph} n="ceramic_pot" p={[x, 0, z]} s={1.2} ry={0.4} />`. Poly Haven models use real metres with their origin at the base.
  Prop albedo is lifted automatically to `PROP_L`, so props don't go black.
- Check each model's real size before placing it. Read the glTF's POSITION accessor min/max, or render a still.
  For example, rock_09 is a 14 cm pebble, so scale it 6–20 to make boulders.

## C · Gotchas (all hit on video 5)
- **ThreeCanvas only advances when the frame changes.** Assets that finish loading mid-frame were captured with the fallback look, and the stills showed no change.
  Fixed by `<Redraw>` in `Video.tsx`, plus `continueRender` two animation frames after the assets commit, which `usePH` does.
  If stills look unchanged, test that first: throw inside `usePH` to prove the hook runs, then look at a close crop.
- **Ground over large areas:** a photo sand texture on a 240 m plane tiles into an obvious blotch grid. Keep the drawn ground, or use photo textures only on small patches.
- **Read the model before using it:** `Barrel_01` is a red painted metal drum, and `wooden_ladder` isn't a usable leaning ladder.
  Render a close still of every new prop.
- **A `//` comment added with sed in the middle of a line** swallows everything after it. On video 5 that silently dropped the dune materials. Use `/* */`.
- **Expect a modest gain.** The whole-frame metrics hardly move, and wide or soft-background shots make props small.
  To get the most from them, frame props in the foreground of close-ups, put them by doors and on stalls, and fill them in around the characters.
  The bigger gap to Rick's Clips is modelled building detail (windows, roofs, trim), not textures.

## D · Good picks so far
- Textures:
  - Walls: clay_block_wall, clay_plaster, patterned_clay_plaster, rough_plaster_brick.
  - Wood: wood_planks.
  - Ground patches: dry_ground_01.
- Props: ceramic_pot, antique_ceramic_vase_01, planter_pot_clay, wicker_basket_01, wooden_bucket_01, wooden_crate_01, wooden_stool_01,
  vintage_oil_lamp, potted_plant_02, rock_09.
- Worth trying next: wooden_lantern_01, brass_pot_01, wooden_bowl_01, street_lamp_01, covered_car, and a 1k HDRI for reflections.
