# RevangerX — Studio Rules & Automated Edit Factory

> **Channel:** RevangerX (YouTube + Instagram Reels, ~700 YT subs starting base)  
> **Niche:** Peak-Male / Gym / Testosterone / Discipline / Dark Aura Motivational Content  
> **Inspirations:** Audantes Monarch, JustGasio, Gym 24h, Motiversity, Be Invictus  
> **Cadence:** Short (`15–30s`) every 2 days · Full (`60s`) 1x/week (or alternating)

---

## 1. Core Rule — NEVER Re-Upload Raw Edited Videos
- Source videos (`RevengerX.zip` — **125 total**, **17 exact duplicates removed**, **108 unique = 263.94 MB**) contain prior edits, captions, watermarks, or third-party voiceovers.
- **Every raw video goes through `scripts/ingest_vault.py` first:**
  1. SHA-256 deduplication across all incoming archives/folders.
  2. Automatic scene-cut detection (`gt(scene,0.28)`) to slice multi-clip edits (10–12 clips inside 1 video) into **individual muted atomic clips** (`1.0–5.0s` each).
  3. Safety edge-trim (`0.1–0.2s`) to drop transition/flash residue frames.
  4. Automatic tagging & scoring (`brightness`, `contrast`, `saturation`, `motion_energy`, `mood`, `quality_score`).
  5. Labeled visual **contact sheets** (`vault/sheets/sheet_XX.jpg`) so every clip can be audited at a glance.
  6. Separate **audio vault** (`vault/audio/track_XXXX.m4a`) extracted from non-silent unique tracks (`>= 6s`).

---

## 2. Git & Storage Discipline
- **NEVER commit raw videos or the Clip Vault to git.**
- Store binary assets exclusively on **GitHub Releases** (2 GB limit per asset):
  - `revangerx-source` — deduplicated `<= 9.5 MB` chunk zips uploaded via `scripts/upload_source_chunks.py` (or external Google Drive / Cloudflare R2 link passed via `extra_source_url`).
  - `revangerx-vault` — processed atomic clips, audio vault, catalogs, and contact sheets built by GitHub Actions.
- Use `scripts/fetch_open_clips.py` to continuously expand the vault with royalty-free / public-domain gym, boxing, running, and discipline footage (Internet Archive keyless + optional Pexels/Pixabay keys).

---

## 3. Original Edit Assembly Rules (`scripts/build_edit.py`)
- **Canvas:** Vertical `1080x1920`, `30fps`, `H.264`, `yuv420p`.
- **Anti-Repetition:** Pick **4–6 distinct clips** (Short) or **12–16 clips** (Full) pulled from **different source videos** whenever possible. Track every rendered combo in `used_history.json` so clips rotate evenly.
- **Crop & Framing:** Center-crop (`scale=...:increase,crop=1080:1920`) to strip old borders/watermarks cleanly.
- **Peak-Male Visual Grade:** High contrast (`1.22`), crushed shadows (`-0.05` brightness), desaturated gritty tone (`0.72` saturation), crisp unsharp, vignette, subtle film grain, micro-flash cut punches, and slight slow-mo on the hero cut.
- **Text Overlay:** Crisp uppercase hook/quote rendered via Pillow PNG overlay (zero font-escaping glitches) with gold/white accent bar and `@REVANGERX` watermark.
- **Audio Modes:**
  - `vault_random` — picks a random extracted track from the audio vault matching the edit mood.
  - `custom_url` — pulls an Instagram/trending/user-supplied audio URL directly.
  - `fish_free` — narrates a script/quote via **FREE-ONLY** Fish Audio (`s3-pro-free` -> `s2.1-pro-free` -> `edge-tts` fallback) layered over a dark sub-bass pulse.
- **Loudness:** Final master normalized to **`-14 LUFS`** (`TP=-1.5`, `LRA=11`).

---

## 4. STRICT FREE-ONLY TTS Policy
- Allowed Fish Audio models ONLY:
  1. `s3-pro-free` (default)
  2. `s2.1-pro-free` (backup)
  3. `edge-tts` (`scripts/free_tts.py` fallback)
- **NEVER** call paid Fish Audio models (`s3-pro`, `s2.1-pro`, `s2-pro`, etc.).

---

## 5. Copyright, Content ID & Voice Ethics
- **Reused Clips / Audio:** Social media edits from `RevengerX.zip` may contain copyrighted footage, anime clips, sports broadcasts, or licensed music. Re-cutting into short muted atomic clips + heavy grading/transforms helps originality, but **does not eliminate YouTube Content ID claims or reused-content monetization reviews**. Prioritize open-archive / Pexels / Pixabay / self-shot footage for monetized uploads.
- **Trending Audio:** When using trending Instagram/Reels music, upload with native platform audio in-app where possible instead of burning copyrighted music into YouTube uploads.
- **Voices:** Never do unauthorized voice cloning of real living creators or public figures (including Osho or celebrities). Use licensed/original narrator voices or Fish Audio free built-in/authorized voices only.
