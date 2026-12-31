# Episode 03 — How a Car Airbag Actually Saves You (`ep03_car_airbag`)

Built with **Blender 5.2.6 + MPFB2 Driver + 7 watertight Sculta PBR `.glb` assets** (following `AGENT_INSTRUCTIONS.md` & `ZACK_D_STYLE_SPEC.md`):
- **Seamless loop**: Beat 0 opens on the `0.03s` crash-hook frame; Beat 5 pulls cleanly back to the exact same hero framing.
- **Voiceover**: Single-take uncut Fish Audio FREE (`s3-pro-free` → `s2.1-pro-free` → Hindi `edge-tts` `hi-IN-MadhurNeural` fallback), fixed narrator voice ID `0873499c22e24d13b074fa76d27562e5`.
- **Captions**: Clean bold white Hinglish lower-third captions (no top badge/bar, guaranteed glyph support on Linux runners).

## 6-Beat Shot List

| Beat | Narration | Visual & Camera Move | Key SFX |
| --- | --- | --- | --- |
| **0** | "...aur sirf 0.03 second mein yeh dhamaka aapki jaan bacha leta hai." | Hero 3/4 crash-test bay hook: crimson cutaway sedan slammed at yellow/black barrier, white Nylon airbag cradling MPFB2 Driver! | `impact_thud`, `whoosh_whip` |
| **1** | "Jaise hi aapki car kisi deewar se takraati hai, aage lage Crash Sensors..." | Car rolls fast into barrier → macro dive to amber `crash_sensor` cutaway → internal accelerometer ball slams gold contacts → glowing electric pulses race along wire! | `impact_thud`, `click_switch`, `pop_ui` |
| **2** | "Yahan chhupa hota hai ek Inflator, jiske andar solid chemical pellets..." | Macro dive inside cutaway `inflator_module` → electric spark ignites solid pellets (vivid orange) → micro-explosion burst of cyan-white Nitrogen Gas spheres! | `riser_tension`, `impact_thud`, `whoosh_whip` |
| **3** | "Yeh gas itni tezi se failti hai ki sirf 200 kilometer per hour..." | Steering wheel `horn_cover` splits & flips open → Nitrogen jets blast out → folded `airbag_cushion` explodes to full pillowy volume in front of Driver! | `whoosh_whip`, `impact_thud` |
| **4** | "Jaise hi aapka sar is gubbare se takraata hai, airbag ke peeche bane Vents..." | Driver pitches forward smoothly into soft cushion → airbag compresses as translucent gas puffs stream out the **orange-ringed rear Vent holes** → Driver relaxes/smiles! | `paper_rustle`, `pop_ui`, `ding_reveal` |
| **5** | "Yeh poora process itna fast hota hai ki pata bhi nahi chalta..." | Seamless pull-back to Beat 0's exact framing (`OPEN_POS`) for a crisp looping YouTube Short! | `whoosh_whip` |
