# MPFB2 + MakeHuman Asset Packs & Foley SFX — Automated CI Setup

## What Is Automated Now

No manual downloading needed for characters or core Foley SFX!

1. **MPFB2 Extension (`v2.0.18`) + MakeHuman CC0 Asset Packs**
   - Installer script: [`scripts/install_mpfb_packs.py`](install_mpfb_packs.py)
   - Official verified sources: `extensions.blender.org` + `files.makehumancommunity.org`
   - Cached automatically on GitHub Actions (`~/.config/blender/<ver>/extensions/user_default/mpfb` & `~/.cache/mpfb_packs`) so packs download **once** and stay fast on future runs!
   - Profiles:
     - `core`: `makehuman_system_assets`, `faceunits01` (ARKit facial expressions), `hair01`, `shirts01`, `pants01`, `shoes01`, `poses01`
     - `full`: adds `suits01`, `hats01`, `dress01`, `poses02`

2. **Foley SFX Pack (CC0 Procedural)**
   - Generator script: [`scripts/build_sfx_pack.py`](build_sfx_pack.py)
   - Creates 10 crisp 44.1 kHz WAV SFX directly via `ffmpeg`:
     `whoosh_whip`, `pop_ui`, `click_switch`, `impact_thud`, `riser_tension`, `fire_crackle`, `heartbeat`, `ding_reveal`, `paper_rustle`, `room_tone`
   - Drop any custom `.wav`/`.mp3` into `assets/sfx/` anytime to extend or override.

3. **Voiceover (Fish Audio FREE Models Only + Free Fallback)**
   - Generator script: [`scripts/fish_tts.py`](fish_tts.py)
   - Add GitHub Actions Repository Secrets (Settings → Secrets and variables → Actions):
     - `FISH_AUDIO_API_KEY` — your Fish Audio API key
     - `FISH_VOICE_ID` *(optional)* — your chosen/licensed narrator `reference_id` from Fish Audio Voice Library (do NOT clone/use another creator's voice without permission)
   - **STRICT FREE-ONLY allowlist:** `s3-pro-free` (default) → `s2.1-pro-free` (backup) → `edge-tts` (final fallback with `--fallback-free`). Paid models are rejected in code.

## What You Still Provide Per Episode

Just send:
1. **Your script** (or topic idea) — formatted into `lines.json` (~70–120 words for 30–45s).
2. **`FISH_AUDIO_API_KEY`** (and optional `FISH_VOICE_ID`) saved in **GitHub Repository Secrets** (never pasted in chat or committed to git).
3. *(Optional)* Any special **episode-specific 3D `.glb`/`.blend` animal/creature/vehicle models** (e.g., lioness, dragon, custom car) if not already in `assets/`.
4. *(Optional)* Any **background music loop** you like (`assets/music/`) — otherwise the pipeline runs with VO + procedural SFX / room tone (or ElevenLabs BGM if `ELEVENLABS_API_KEY` is set).
