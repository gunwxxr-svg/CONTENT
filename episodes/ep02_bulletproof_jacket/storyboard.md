# Episode 02 — How a Bulletproof Jacket Stops a Bullet (`ep02_bulletproof_jacket`)

Built strictly with **Blender 5.2.6 + MPFB2 characters + Sculta-engineered watertight `.glb` hero assets** (following `AGENT_INSTRUCTIONS.md` & `ZACK_D_STYLE_SPEC.md`):
- **Seamless loop** (Beat 6 pulls cleanly back to the firing stance / muzzle framing of Beat 0).
- **2 Real MPFB2 Human Characters**: Tactical Shooter (firing lane) & Ballistics Engineer/Host (presenting armor stack), with `acting.py` rest-axis posing, relaxed fingers, breathing sway, blinks & expressions.
- **13 Watertight Sculta `.glb` Assets** (`assets/glb/`): `pistol_hero`, `bullet_intact`, `bullet_deformed`, `shell_casing`, `jacket_outer_shell`, `layer_ceramic` (hex mosaic), `layer_aramid` (golden 3D basketweave), `layer_vertex` (charcoal/teal X-braced composite), `layer_uhmwpe` (crystalline laminate + polymer nodes), `ballistic_rig`, `chrono_gate`, `ammo_crate`, `lab_table`.
- **Voiceover**: Single-take uncut Fish Audio FREE (`s3-pro-free` → `s2.1-pro-free` → Hindi `edge-tts` `hi-IN-MadhurNeural` fallback).
- **Captions**: Clean lower-third bold white 1–3 word Hinglish captions (no top badge/bar, guaranteed glyph support on Linux runners).

## 7-Beat Shot List

| Beat | Topic | Visual & Camera Move | Key SFX |
| --- | --- | --- | --- |
| **0** | Firing & 350–400 m/s Launch | Establishing ballistics lab → Shooter MPFB2 fires Sculta pistol (muzzle flash, recoil, ejecting brass casing) → glowing copper `bullet_intact` launches past `chrono_gate` (`385 m/s`) | `impact_thud`, `whoosh_whip` |
| **1** | Outer Cover Off → 4 Layers | Smooth whip glide to `ballistic_rig` & gesturing Host MPFB2 → `jacket_outer_shell` peels upward/fades → 4 Sculta plates fan apart cleanly (Ceramic → Kevlar → Vertex → UHMWPE) | `click_switch`, `whoosh_whip` |
| **2** | Ceramic Impact & Deform | Macro dome dive → `bullet_intact` slams hex-tiled `layer_ceramic` → sparks + flying ceramic hex shards → bullet swaps/deforms into mushroomed hot `bullet_deformed` | `impact_thud`, `pop_ui` |
| **3** | Aramid / Kevlar Stretch | Deformed bullet impacts golden woven `layer_aramid` → plate flexes back (+X) → concentric amber kinetic-energy ripples spread across the woven grid | `riser_tension`, `pop_ui` |
| **4** | Vertex Layer Impact | Bullet pierces Kevlar into charcoal/teal `layer_vertex` composite → glowing cyan shock ring fires as updated stronger weave strips energy | `whoosh_whip`, `impact_thud` |
| **5** | UHMWPE Melt & Capture | Hot bullet embeds into translucent ice-blue `layer_uhmwpe` → glowing molten collar swells around bullet, cools solid crystal-blue, locking bullet completely | `riser_tension`, `ding_reveal` |
| **6** | Seamless Loop Pull-Back | Clean pull-back out of macro dome (all macro VFX hidden) returning smoothly to firing lane pistol framing for a seamless loop into Beat 0 | `whoosh_whip` |
