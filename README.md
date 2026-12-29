# RevangerX — Peak-Male Motivational Video Factory

Automated GitHub Actions pipeline for **RevangerX** (`@REVANGERX` — Gym / Testosterone / Discipline / Dark Aura Reels & Shorts).

Inspirations: **Audantes Monarch**, **JustGasio**, **Gym 24h**, **Motiversity**, **Be Invictus**  
Cadence: **Short (`15–30s`) every 2 days · Full (`60s`) weekly**

---

## Source Archive Analysis (`RevengerX.zip`)
- **Total files:** `125` MP4s (`309.52 MB`)
- **Exact duplicates removed (`size + CRC32`):** `17` (`45.58 MB` saved)
- **Unique source videos:** `108` (`263.94 MB`) — indexed in [vault/source_manifest.json](vault/source_manifest.json)
- Category hints: `general_unlabeled: 35`, `gym_lifting: 28`, `dark_aura: 25`, `anime_motivation: 13`, `discipline_mindset: 6`, `sports_legends: 1`

> Raw videos are **never committed to git**. Upload them as small resumable chunks to GitHub Release `revangerx-source` (or pass a Google Drive / Cloudflare R2 link to `extra_source_url`).

---

## Folder Layout
```text
STUDIO_RULES.md                 # Permanent RevangerX quality, grading, audio & ethics rules
quotes/peak_male_quotes.json    # 30 short hard-hitting quotes grouped by mood
vault/source_manifest.json      # Catalog of all 108 unique source videos & 17 dupes
scripts/
  ingest_vault.py               # Dedupe -> scene-cut split -> muted clips + tags + audio vault + contact sheets
  build_edit.py                 # Picks 4-6 (short) / 12-16 (full) fresh clips + grade + quote PNG + -14 LUFS
  fetch_open_clips.py           # Royalty-free clips (Internet Archive keyless + optional Pexels/Pixabay)
  upload_source_chunks.py       # Resumable <= 9.5 MB chunk uploader for mobile networks
  fish_tts.py                   # STRICT FREE-ONLY Fish Audio (s3-pro-free -> s2.1-pro-free -> edge-tts)
  free_tts.py                   # Free edge-tts fallback
  build_sfx_pack.py             # Shared SFX generator
```

---

## Uploading Source Chunks Safely (Phone/Termux)
```bash
export GH_TOKEN="<your_github_token>"

# Preview chunk plan (no upload):
python3 scripts/upload_source_chunks.py \
  --zip /path/to/RevengerX.zip \
  --dry-run

# Upload 1 starter chunk first (~9.5 MB) to verify:
python3 scripts/upload_source_chunks.py \
  --zip /path/to/RevengerX.zip \
  --max-chunks 1

# Resume all remaining chunks (skips already uploaded ones automatically):
python3 scripts/upload_source_chunks.py \
  --zip /path/to/RevengerX.zip
```

---

## GitHub Actions Workflow (`revangerx-factory.yml` on `main`)
| Mode | What it does |
|---|---|
| `ingest` | Downloads raw videos from `revangerx-source` (and/or `extra_source_url`), slices into muted atomic clips, tags mood/motion/brightness, extracts unique audio vault, builds labeled contact sheets, and publishes `revangerx-vault` Release |
| `fetch_open` | Pulls royalty-free gym/boxing/training clips from Internet Archive (+ optional `PEXELS_API_KEY` / `PIXABAY_API_KEY`), ingests & tags them |
| `build_edit` | Downloads `revangerx-vault`, combines fresh clips into a `1080x1920` dark graded motivational edit with quote overlay + `-14 LUFS` audio (`vault_random`, `custom_url`, or `fish_free`) |
| `demo_test` | End-to-end smoke test: synthesizes a multi-scene test pack (or pulls open clips) -> runs real `ingest_vault.py` scene-splitting -> runs `build_edit.py` -> uploads `final_edit.mp4` + contact sheets + `catalog.json` |

---

## Optional Repository Secrets
- `FISH_AUDIO_API_KEY` — used ONLY with `s3-pro-free` / `s2.1-pro-free` (already configured)
- `PEXELS_API_KEY` — optional extra vertical gym clips
- `PIXABAY_API_KEY` — optional extra royalty-free clips
