# ZulunX — Gaming & Live Stream Hub (`zulunx`)

Ported & upgraded from `razpreetwander/NOTORIOUSLIVE` (`stream.yml`). Supports **BOTH** Release-video live streaming AND live AI game streaming with dynamic camera framing — right from GitHub Actions!

## Two Live Modes (One Workflow: `zulunx-live.yml` on `main`)

| Mode | What It Does | Key Inputs |
| --- | --- | --- |
| **`video`** | Downloads video straight from a GitHub Release (`gunwxxr-svg/CONTENT` **or** `razpreetwander/NOTORIOUSLIVE`) and loops live to YouTube RTMP with clean auto-stop. | `source_repo`, `release_tag` (e.g. `video3.mp4`), `layout` (`16x9` / `9x16` / `original`), `duration_minutes` |
| **`game`** | Launches headless Chromium on `Xvfb` playing **ZulunX AI Snake** (*"Can I Become The King?"* — or any `custom_url` browser game) with **smooth follow/zoom camera** + live HUD + ambient audio bed. | `game` (`snake` / `custom_url`), `camera_mode` (`follow` / `wide`), `camera_zoom`, `layout` (`16x9` / `9x16`), `duration_minutes` |

## Folder Structure

```text
zulunx/
├── games/
│   └── snake_live.html          # Google Snake–style AI bot ("Can I Become The King?") + smart camera & HUD
├── scripts/
│   ├── stream_live.sh           # Unified ffmpeg streamer (video release loop + game x11grab + dry_run preview)
│   ├── launch_game.mjs          # Playwright fullscreen kiosk launcher for Xvfb (:99)
│   └── upload_release_video.py  # Upload any MP4 straight to a GitHub Release (zero git bloat!)
└── README.md
```

## Quick Setup (One-Time Secret)

Add your YouTube Live Stream Key as a **GitHub Repository Secret** on `gunwxxr-svg/CONTENT` (**Settings → Secrets and variables → Actions**):
- **`YT_STREAM_KEY_ZULUNX`** *(workflow also falls back to `YT_STREAM_KEY` if set)*

## How To Go Live

1. **Stream an existing `NOTORIOUSLIVE` video:**
   - `mode: video`, `source_repo: razpreetwander/NOTORIOUSLIVE`, `release_tag: video3.mp4` (or `video.mp4` / `Video.mp4`), `duration_minutes: 60`
2. **Stream a new video you send:**
   - Upload via `scripts/upload_release_video.py` (creates release tag `zulunx-<name>`, zero git bloat!) → run `mode: video`, `source_repo: gunwxxr-svg/CONTENT`, `release_tag: zulunx-<name>`.
3. **Stream live AI Snake (with dynamic camera):**
   - `mode: game`, `game: snake`, `camera_mode: follow` (or `wide`), `camera_zoom: 1.22`, `layout: 16x9` (or `9x16`), `duration_minutes: 60`.
4. **Test safely first (no stream key needed):**
   - Set `dry_run: true` → records a 10-second `preview.mp4` + `preview_frame.jpg` artifact!

## Notes

- Built-in audio fallback: silent videos & `game` mode automatically get a valid 44.1 kHz stereo AAC track so YouTube Live never drops the connection.
- `duration_minutes: 60` cleanly stops the stream via `timeout --signal=INT` (exit `0` instead of stuck `cancelled` runs).
- To add **Game #2**, drop a new HTML5 file into `games/` and pass its name/URL!
