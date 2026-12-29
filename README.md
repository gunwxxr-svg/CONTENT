# RevangerX — Beat-Synced Zero-Text Edit Factory (v3)

Automated GitHub Actions pipeline for **RevangerX** (`@REVANGERX`):
1. **Zero-Text Clean Clips Only** — Tesseract OCR gate (`grayscale + white-text + red-text masks`) flags & excludes any clip containing burned-in captions/subtitles.
2. **True Beat-Synced Editing** — `librosa` detects BPM, beats, and the exact energy **DROP**; slow moody build → **impact flash + punch-in right on the drop** → fast beat-locked climax cuts!
3. **Latest / Viral Sounds** — Upload trending `.mp3`/`.m4a`/`.wav` tracks to GitHub Release **`revangerx-sounds`** (or pass `custom_audio_url`). Also exports **`final_edit_muted_for_ig.mp4`** so you can attach native Instagram Trending Audio in-app!

---

## Folder Layout
```text
STUDIO_RULES.md                 # v3 OCR, beat-sync, viral-sound & ethics rules
quotes/peak_male_quotes.json    # 30 short motivational hooks
vault/source_manifest.json      # 108 unique source videos (17 dupes skipped)
scripts/
  beat_sync.py                  # librosa BPM, beat grid, energy drop & dynamic cut plan
  ingest_vault.py               # dedupe -> cropdetect -> scene-split -> OCR gate -> green/red sheets
  build_edit.py                 # clean-only + beat-synced cuts + release_sound + muted IG copy
  fetch_open_clips.py           # Internet Archive (keyless) + optional Pexels/Pixabay
  upload_source_chunks.py       # resumable <= 9.5 MB chunk uploader for RevengerX.zip
  fish_tts.py / free_tts.py     # STRICT FREE-ONLY narration (s3-pro-free -> s2.1-pro-free -> edge-tts)
```

---

## Uploading Latest Viral Sound (takes 2 seconds!)
```bash
export GH_TOKEN="<your_token>"
gh release view revangerx-sounds --repo gunwxxr-svg/CONTENT >/dev/null 2>&1 || \
  gh release create revangerx-sounds --repo gunwxxr-svg/CONTENT --title "RevangerX Viral Sounds" --notes "Drop latest viral/trending audio tracks here"
gh release upload revangerx-sounds /path/to/trending_phonk.mp3 --repo gunwxxr-svg/CONTENT --clobber
```
Then run **`revangerx-factory.yml`** with `mode=build_edit`, `audio_mode=release_sound`, `sound_name=latest`, `clean_only=true`, `beat_sync=true`, `quote_mode=hook_only`!

---

## Workflow Modes (`revangerx-factory.yml` on `main`)
| Mode | What it does |
|---|---|
| `build_edit` | Downloads `revangerx-vault` + latest viral sound from `revangerx-sounds`, analyzes BPM/drop, cuts **ONLY clean zero-text clips** on the beats, outputs `final_edit.mp4`, `final_edit_muted_for_ig.mp4`, `beat_map.json`, `contact_sheet.jpg` |
| `ingest` | Downloads `revangerx-source` (or `extra_source_url`), runs `cropdetect` + scene-split + **Tesseract OCR gate** + green/red contact sheets + publishes `revangerx-vault` |
| `fetch_open` | Pulls clean royalty-free gym/boxing/pushup clips (Internet Archive + optional `PEXELS_API_KEY`/`PIXABAY_API_KEY`) → OCR ingest |
| `list_sounds` | Lists viral tracks currently in `revangerx-sounds` |
| `demo_test` | Proves OCR catches burned-in text + librosa beat-sync works end-to-end |
