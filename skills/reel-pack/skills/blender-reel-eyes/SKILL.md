---
name: blender-reel-eyes
description: Fast visual breakdown and side-by-side comparison for reference reels and rendered Blender videos using ffmpeg-skill (look.py --tiles, look.py --compare, scenes.py --sheet). Generates 1-image timestamped contact sheets and scene-cut strips so the agent sees all transitions at once with zero bloat.
license: MIT
metadata:
  author: video-studio-pro-upgrade
  version: "1.0.0"
---

# Blender Reel Eyes (Contact Sheets & Scene Breakdown)

Use this skill whenever inspecting a reference reel/video OR verifying a rendered Blender MP4 in `05-blender-studio`. Powered directly by the local `ffmpeg-skill` (`C:/Users/A/AgentSkillsLibrary/video-editing/ffmpeg-skill/scripts/`).

## 1. Full Reel Filmstrip Contact Sheet (All Transitions in 1 Image)
```powershell
$ff = "C:\Users\A\AgentSkillsLibrary\video-editing\ffmpeg-skill\scripts"
python "$ff\look.py" "<video.mp4>" --tiles 5x2 --width 1600 -o "<out_sheet.png>" --json-brief
```
- **Portrait Reels (10–30s):** Use `--tiles 5x2` (10 tiles) or `--tiles 4x3` (12 tiles) at `--width 1600`.
- **Inspect the PNG immediately** via `read_file` — you get every timestamped stage/transition in a single glance.

## 2. Scene-Cut Detection Sheet
```powershell
python "$ff\scenes.py" "<video.mp4>" --sheet "<scenes_sheet.png>" --json-brief
```
- Returns exact scene cut timestamps, `audio_rms`, `audio_peak`, and a thumbnail per detected cut.
- Note: for continuous camera moves with soft transitions, pair `scenes.py` with `look.py --tiles 5x2`.

## 3. Side-by-Side Reference vs Render Comparison
Compare a specific timestamp between the reference video and our Blender render in one PNG:
```powershell
python "$ff\look.py" "<ref.mp4>" --at <sec_ref> --compare "<ours.mp4>" --compare-at <sec_ours> -o "<compare.png>" --json-brief
```
Or inspect a specific timestamp at full clarity:
```powershell
python "$ff\look.py" "<video.mp4>" --at 0.5 --at 4.0 --at 8.5 -o "<frame>" --json-brief
```
