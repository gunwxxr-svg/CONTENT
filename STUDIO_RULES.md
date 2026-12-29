# RevangerX — Studio Rules & Automated Beat-Sync Edit Factory (v3)

> **Channel:** RevangerX (YouTube + Instagram Reels, ~700 YT subs starting base)  
> **Niche:** Peak-Male / Gym / Testosterone / Discipline / Dark Aura Motivational Content  
> **Inspirations:** Audantes Monarch, JustGasio, Gym 24h, Motiversity, Be Invictus  
> **Cadence:** Short (`15–30s`) every 2 days · Full (`45–60s`) 1x/week

---

## 1. Zero-Text Clean Clips Rule (Automatic OCR Gate)
- **Raw clips jin par pehle se text / captions / subtitles likha ho, wo edits me USE NAHI honge.**
- `scripts/ingest_vault.py` runs **Tesseract OCR (`--psm 11`)** across 4 sampled frames per atomic clip using 3 masks:
  1. Grayscale contrast frame
  2. Bright-white caption mask
  3. Saturated red impact-text mask (`"BLOOD"`, `"LOO"`, etc.)
- Clips with detected text get flagged `has_text: true` + `detected_text` + **RED `TXT` badge** on contact sheets; clean clips get **GREEN `CLEAN` badge**.
- `scripts/build_edit.py` enforces **`--clean-only true`** by default (strictly rejects `has_text == True` clips and white flash transitions `white_ratio > 0.30`).
- **Best source for clean zero-text clips:** run `mode=fetch_open` (Internet Archive keyless; add free `PEXELS_API_KEY` / `PIXABAY_API_KEY` secrets for hundreds of crisp HD vertical text-free gym clips).

---

## 2. True Beat-Synced Editing Rule (`scripts/beat_sync.py`)
- Every edit is cut **strictly to the chosen sound's BPM, beats, and energy drop** (`librosa` on GitHub Actions):
  - **Build phase (before drop):** slightly longer moody shots (`1.4–2.6s`, slow-mo `1.18x`) paired with lower-motion dark clips.
  - **DROP HIT:** exact cut slammed on `drop_s` with **white impact flash (`0.11s`) + punch-in zoom (`1.10x`)**.
  - **Climax phase (after drop):** fast beat-locked cuts (`0.50–1.05s`) paired with highest-`motion_energy` action clips + micro beat flashes.
- **`quote_mode`:**
  - `hook_only` (default): crisp hook displays during the build-up ONLY and vanishes on the beat drop so the climax stays 100% pure clean video.
  - `none`: zero text overlay at all.
  - `full`: persistent quote overlay.

---

## 3. Viral / Latest Instagram & Niche Sounds (`revangerx-sounds`)
- Drop your latest viral IG / trending / phonk / motivational sound files (`.mp3`/`.m4a`/`.wav`) into GitHub Release **`revangerx-sounds`** (or pass any direct URL via `custom_audio_url`).
- Workflow `--audio-mode release_sound` with `sound_name=latest` automatically grabs the newest uploaded track, detects its BPM + exact beat drop, and cuts the entire edit to that sound.
- **Native IG Trending Audio workflow:** `export_muted_copy=true` always outputs **`final_edit_muted_for_ig.mp4`** alongside `final_edit.mp4` — upload the muted MP4 to Instagram Reels and attach the native trending audio inside IG for **algorithm boost + zero copyright strikes**, with frame-accurate drop timing!
- *Note:* We do not scrape login-walled/anti-bot Instagram pages automatically.

---

## 4. Storage, Free-Only TTS & Ethics
- **NEVER commit raw videos or sounds to git.** Use GitHub Releases: `revangerx-source`, `revangerx-vault`, `revangerx-sounds`.
- **Fish Audio STRICT FREE-ONLY:** `s3-pro-free` → `s2.1-pro-free` → `edge-tts` fallback. Never call paid models.
- **Copyright:** Reused social-media clips/music carry YouTube Content ID / reused-content risks. For monetized channels, prioritize Pexels/Pixabay/open-archive clips + native platform audio.
- **Voice ethics:** No unauthorized cloning of real people/creators/celebrities.
