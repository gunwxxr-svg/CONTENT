# 15 — Full Creative Freedom, Detailing & Anti-Repetition Guide (Engine v2)

> Read alongside `08_PREMIUM_LIGHT.md`, `09_AFTER_V6.md`, `10_RICKS_CRAFT.md`, `11_VIDEO4_LESSONS.md`, `12_POLYHAVEN.md`, and `14_CLOUD_AND_PITFALLS.md`.
> **Core Principle:** Every video must feel like a **fresh world built strictly for that script** — NEVER reuse the same dark-indigo room, neon grid, flat text card, or exact character trio twice in a row.

---

## 1. Anti-Repetition `style.json` (Mandatory Before Building Every Video!)

Save a short `style.json` inside `reels/<slug>/` before coding `set.tsx` / `stage.ts`:

```json
{
  "biome": "western_desert_street",
  "time_of_day": "sunset",
  "palette": ["#cf9e64", "#8a4e36", "#2c6f8e", "#ffcf70"],
  "camera_signature": "low puddle reflection -> whip pan -> slow push",
  "visual_metaphors": ["flip_counter", "puddle_mirror", "dust_ring"],
  "distinct_from_previous": true
}
```

### Hard Anti-Repetition Rules
1. **No Back-to-Back Cloning:** Never use the same `biome`, `time_of_day`, dominant hue, OR opening shot type as the previous video.
2. **Ban Flat Default Boards:** Never narrate numbers or mechanics on a plain wall text box! Build physical 3D storytelling metaphors instead:
   - Time passing → `<FlipCounter label="YEARS AT WAR" value="100" />` or sun sweeping `day` → `sunset` → `night`
   - Data / comparison / probability → `<BarChart3D values={[...]} />` or stacked physical coins/crates
   - Army / crowd scale → `<InstancedCrowd count={120} formation="vform" withSpears withShields />`
   - Tension / duel / mystery → `<PuddleMirror />`, flickering `<FireGlow />`, low angle silhouette, dramatic `<SkyDome mode="sunset" />`
3. **Indoor vs Outdoor Wall Rule:**
   - **Indoor Rooms** (office, lab, mine tunnel, courtroom, blacksmith forge): Enclose all **4 walls + ceiling** in `solids.ts`, use `'FS'` / `'MS'` (never `'WS'`).
   - **Outdoor Worlds** (desert, ocean ship, medieval battlefield, modern city): Export `export const OUTDOOR = true;` in `look.ts`, render `<SkyDome mode="..." />` + `<TerrainPlane />` / `<OceanHorizon />` + `<HorizonMesas />` — **NO fake indoor box walls blocking the horizon!**

---

## 2. Characters v2 — Unlimited Custom Characters (NO Longer Fixed to 22!)

You still pass a base `who` literal (`'man'`, `'woman'`, `'goldman'`, `'rancher'`, etc.) for base body proportions/rig, **and now customize EVERYTHING at runtime** via `style?: Partial<Look>` (`look?: number` stays pupil gaze `-1..1`!), `id`, `item`, `aura`, `rotZ`, `hipOff`!

```ts
{
  id: 'captain_blackbeard',
  who: 'rancher',
  p: [-1.4, 0, 0.2],
  act: 'aim',
  expr: 'grin',
  style: {
    outfit: 'pirate',
    main: '#2a2232',
    second: '#f4ead6',
    accent: '#d93c34',
    hat: 'tricorne',
    hatCol: '#1f1c26',
    hatBand: '#e8c04a',
    beard: 'full',
    patch: true,
    capeCol: '#7a1f24',
    scale: 1.04,
  },
  item: {kind: 'revolver', side: 'R', scale: 1.05},
}
```

### Complete v2 Character Options (`src/engine/chars/parts_v2.ts`)
- **`HatKind` (16):** `fedora`, `cloche`, `cap`, `boater`, **`crown`**, **`tophat`**, **`cowboy`**, **`miner`** *(with glowing headlamp!)*, **`bandana`**, **`beanie`**, **`hood`**, **`visor`**, **`tricorne`**, **`helmet`**, **`turban`**, **`chef`**. Set `hat: null` to remove a base character's hat!
- **`Outfit` (15):** `suit`, `vest`, `overalls`, `dress`, `kid`, **`armor`**, **`plaid`**, **`stripes`**, **`hoodie`**, **`apron`**, **`robe`**, **`tunic`**, **`prison`**, **`pirate`**, **`coat`**.
- **`HairStyle` (11):** `part`, `bob`, `bun`, `slick`, `kid`, `wave`, **`curly`**, **`bald`**, **`messy`**, **`braid`**, **`spiky`**.
- **Extra `Look` traits:** `beard: true | 'full' | 'goatee' | 'stubble'`, `patch: true` (eyepatch), `scarf: '#hex'`, `capeCol: '#hex'`, `belt: '#hex'`, `badge: '#hex'`, `strap: true` (cross-body harness/bandolier), `hatRose: '#hex'`, `noHairUnderHat: true`, `headlamp: true`, `tilt: number`.
- **`ItemKind` (24 handheld props):** `shotgun`, `revolver`, `spear`, `shield`, `sword`, `hammer`, `pickaxe`, `torch`, `candle`, `lantern`, `magnifier`, `cash`, `paper`, `scroll`, `phone`, `dynamite`, `mug`, `wrench`, `flag`, `gold`, `key`, `flask`, `spoon`, `net`.
- **`ActName` (34 poses — 11 new!):** existing 23 + **`lie`** *(KO/sleeping)*, **`fall`**, **`crouch`**, **`punch`**, **`swing`**, **`aim`**, **`jump`**, **`kneel`**, **`eat`**, **`holdChest`**, **`lean`**.
- **Body transforms:** `rotZ: Math.PI / 2` (knocked flat!), `hipOff: number` (airborne/bed), `noBlob: true`, `aura: '#ffd24a'` (glowing flame aura!).

> **Multiple custom actors sharing one base `who`:** Always give each a unique `id: 'miner_joe'`, `id: 'banker_bob'`, then target them cleanly in `takes.ts` (`sub: ['miner_joe']`).

---

## 3. VFX Library (`src/engine/fx/vfx.tsx`)

All effects are **deterministic** (frame-seeded, zero `Math.random()`) and placed on `NOINK` layer `3` so particles/auras are never outlined black:

- `<Particles mode="sparks|smoke|embers|splinters|dust|rain|snow|bubbles|confetti|debris|gold" f={f} t0={hitF} p={[x,y,z]} count={32} />`
- `<ShockRing f={f} t0={hitF} p={[x,0.05,z]} rMax={3.2} col="#ffe89c" />`
- `<ImpactBurst f={f} t0={hitF} p={[x,1.6,z]} cam={cam} text="BOOM!" />` *(supports Hindi Devanagari too!)*
- `<FireGlow f={f} p={[x,y,z]} scale={0.9} intensity={18} />`
- `<CannonSmoke f={f} t0={fireF} p={[x,y,z]} dir={[1,0.2,0]} />`
- `<WaterSurface f={f} size={[120,120]} col="#2072a8" />` & `<PuddleMirror p={[0,0,1.2]} rx={1.8} rz={1.1} />`
- `<InstancedCrowd count={140} origin={[0,0,-8]} formation="vform|grid|line|ring|scatter" withSpears withShields f={f} />`
- `<FlipCounter p={[0,2.8,-5]} label="YEARS AT WAR" value={100} />`
- `<DiegeticLabel p={[0,3.2,-6]} text="23456789" col="#ffd447" />`

---

## 4. Modular Biome Kits (`src/engine/kits/biomes/biomes.tsx`)

Mix & match these building blocks with your own custom Three.js meshes:
- `<SkyDome mode="day|sunset|golden|night|storm|desert|dawn|cave|arctic" />`
- `<TerrainPlane preset="desert|grass|rock|snow|mud|stone|sand" size={180} hillHeight={6} />`
- `<HorizonMesas kind="mesa|mountain|cliff|forest" />`
- `<OceanHorizon f={f} arch />`
- `<MineTunnel length={28} f={f} goldVein />`
- `<WesternStreet length={40} />`
- `<CastleRampart z={-14} f={f} flagCol="#c83834" />`
- `<CitySkyline z={-36} count={14} />`
- `<ForgeHearth p={[0,0,-2.5]} f={f} />`
- `<JailBars p={[0,0,-2]} />`
- `<BarChart3D p={[0,0,-4]} values={[4,9,15,6,11]} f={f} t0={cueF} />`
- `<CrateStack p={[2,0,-1.5]} count={3} />`

### Extended `Tod` Presets (`look.ts` & `faceLight.ts`)
Now supported natively: `'day' | 'golden' | 'workshop' | 'indoor' | 'night' | 'sunset' | 'storm' | 'desert' | 'cave'`.

### Clean Story Hooks in `look.ts`
```ts
export const OUTDOOR = true;     // hides legacy floating grocery lamps/shafts + tells cloud_studio.py --check to skip 4-wall requirement
export const GROCERY_FX = false; // hides legacy grocery lamps/shafts inside custom indoor rooms too!
export const HALO = false;       // optional: turn off white halo behind dark/dramatic scenes
export const FOG = false;        // optional: disable distance fog
export const TONE = false;       // skip Neutral tone map for crisp whites
```

---

## 5. Cinematic Transitions (`takes.ts`)

Add smooth dip-fades or stylized wipes at ANY cut/key (SwiftShader-safe, zero extra WebGL context!):
```ts
U(T('next_scene'), ['hero'], 'MS', 14, 7, 46, {
  dissolve: 10,          // frames (centered at the cut)
  dissolveCol: '#0a0b10', // or '#fff' flash dip, '#ffba66' warm time-jump
  wipe: 'iris',          // optional: 'left' | 'right' | 'up' | 'down' | 'iris'
})
```

---

## 6. Pure Procedural Cinema Foley + Hybrid CC0 WAVs (`tools/foley_lib.py`)

No more missing `assets/sfx_dl/` crashes! Import `foley_lib` in `reels/<slug>/sfx.py`:
- **Impacts/Action:** `punch(heavy)`, `heavy_boom()`, `cannon_shot()`, `shotgun_blast()`, `sword_clang()`, `anvil_ring()`, `wood_splinter()`, `glass_break()`, `dig_pickaxe()`, `fuse_sizzle()`, `splash()`, `door_creak()`, `heart_thump()`
- **Money/UI:** `coin_clink()`, `coins_spill()`, `paper_rustle()`, `flip_card()`, `shutter()`, `pop()`, `tick()`, `chime()`, `alert()`, `swish()`, `whip_whoosh()`
- **Footsteps & Crowds:** `footstep('dirt'|'wood'|'stone')`, `crowd_gasp()`, `crowd_cheer()`
- **Ambient Beds:** `make_bed('room'|'wind'|'fire'|'ocean'|'mine'|'crowd', N)`
- **Hybrid Real WAV Override:** `foley.load_wav_or_synth('cannon.wav', foley.cannon_shot, [Path(__file__).parent / 'sfx', ROOT / 'assets/sfx_dl'])`

---

## 7. Poly Haven CC0 Auto-Loader (`polyhaven.json`)

To dress any scene with real 1k CC0 photo textures or 3D models in GitHub Cloud CI, add `reels/<slug>/polyhaven.json`:
```json
{
  "tex": ["wood_planks", "dry_ground_01"],
  "model": ["wooden_crate_01", "rock_09"]
}
```
`scripts/render_reel.py` automatically runs `tools/polyhaven.py --get --json ...` with `8 MB/asset` and `25 MB/total` safety caps, caches files, bundles them into `prep-web/polyhaven/`, and restores them inside EVERY sharded cloud runner! (And remember: keep characters flat 2D cut-outs — never 3D characters.)
