# Episode 01 — How a Broken Bone Heals (`ep01_broken_bone`)

Built strictly following [`references/video_analysis/ZACK_D_STYLE_SPEC.md`](../../references/video_analysis/ZACK_D_STYLE_SPEC.md) learned from the 7 real Zack D reference shorts:
- **Zero hard jump-cuts** — continuous camera glides, punch-in impact shake, whip-zoom into the X-ray window, macro orbit, rising helix, and sweeping payoff pull-back.
- **Exact Zack D visual vocabulary** — Fresnel X-ray cutaway (`WA0006`), neon cyan inverted-hull immune cell highlights (`WA0009`), subtle upper-third stage indicator (`WEEK 1` → `WEEK 6`), warm key + cool rim lighting, selective bloom, shallow DoF, crisp white bold 1–3 word lower-third captions, and 0.6s caption-free hero hold.
- **Voiceover:** Fish Audio FREE models ONLY (`s3-pro-free` default → `s2.1-pro-free` backup → `edge-tts` fallback).
- **SFX:** Timed CC0 Foley pack (`scripts/build_sfx_pack.py`), mixed & normalized to `-14 LUFS`.

## Beat Sheet (Dynamically Synced to Exact Fish Audio Durations)

| Beat | Narration Line | Visual & Camera Move | Key SFX |
| --- | --- | --- | --- |
| **0** | "When you break a bone, a doctor lines it up and wraps a cast" | Translucent forearm X-ray → sharp bone fracture snap (shake + red ripple flash) → gloved hands align bone halves → plaster spiral wrap starts | `impact_thud`, `whoosh_whip`, `paper_rustle` |
| **1** | "around it to keep it still. As the cast holds it in place, blood" | Cast completes around forearm → glowing X-ray cutaway window peels open → smooth whip-zoom straight into fracture zone (`WEEK 1`) | `click_switch`, `whoosh_whip` |
| **2** | "pools inside and clots while immune cells clear out damaged tissue. Afterwards," | Crimson hematoma blood pools & clots → glowing cyan macrophage immune cells (neon outline) swarm in & dissolve dark necrotic fragments | `heartbeat`, `pop_ui` |
| **3** | "collagen and cartilage start to bridge the gap. Then, new bone cells and" | Golden collagen fibers weave across the gap → soft translucent blue cartilage callus collar thickens & seals the fracture (`WEEK 2–3`) | `riser_tension`, `pop_ui` |
| **4** | "minerals slowly turn that soft bridge into solid bone. And over several" | Warm-gold osteoblast cells & calcium mineral crystals rush in → soft blue bridge sweeps left-to-right into solid ivory cortical bone (`WEEK 4–5`) | `whoosh_whip`, `pop_ui`, `riser_tension` |
| **5** | "weeks, the bone will have fused together and the cast is removed." | Pull-back to full arm → plaster cast splits & lifts off → healthy fused bone gleams with green healing ring (`WEEK 6`), steady 0.6s ending hold | `click_switch`, `whoosh_whip`, `ding_reveal` |
