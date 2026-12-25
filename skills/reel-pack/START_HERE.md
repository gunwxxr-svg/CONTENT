# Antigravity 3D Reels Starter Pack — Start Here

Complete tested starter kit for generating **editable 8-layer Blender 5.3 3D scenes from Python** and editing them into high-retention **9:16 Reels** with **HyperFrames, GSAP, UI-Motion & Peak-Synced SFX**.

- **Free `.blend` Scenes + Python Code:** https://github.com/InvincibleXray/blender-3d-asset
- **1-Click `.blend` Downloads:** https://pdfpage.tools/3d/
- **Companion PDF Guide:** See `Antigravity_3D_Reels_Complete_Guide.pdf`

---

## 1. Prerequisites (Install First)

1. **Blender 5.3+** (Free): https://www.blender.org/download/
2. **Python 3.11+** & **Node.js 20+** (for `hyperframes`, `sculta`, `ffmpeg-skill`)
3. **FFmpeg & FFprobe** on system `PATH`
4. **An AI Coding Agent:** Google **Antigravity**, **Claude Code**, **Codex CLI**, or Cursor
5. *(Optional for Live Viewport)* **`blender-mcp`** addon (`ahujasid/blender-mcp`) on `localhost:9876`
6. *(Optional for Voiceover)* `GEMINI_API_KEY` + `google-genai` (`gemini-3.8-flash-lite-tts`) + `faster-whisper`

---

## 2. How to Load These Skills Into Your Project

### Option A — Antigravity / Codex / Universal `.agents` Setup (Recommended)
1. Unzip `antigravity-3d-reels-skills-pack.zip` into your new project root folder (e.g. `my-3d-reel/`).
2. Keep **`AGENTS.md`** and **`.agents/skills.json`** at the folder root — they use portable relative paths (`./skills/...`), so your AI agent automatically discovers every Blender, UI-Motion, Video-Editing, and Instagram skill with zero hardcoded machine paths.
3. Open `my-3d-reel/` in Antigravity / VS Code / Terminal and paste **Prompt 1** from `PROMPTS_AND_CRITIC_LIBRARY.md`.

### Option B — Claude Code Global Install
Copy the subfolders inside `./skills/` into `~/.claude/skills/`:
- **Mac/Linux:** `cp -r skills/blender/* skills/video-editing/* skills/ui-motion/* ~/.claude/skills/`
- **Windows PowerShell:** `Copy-Item skills\blender\*, skills\video-editing\*, skills\ui-motion\* $env:USERPROFILE\.claude\skills\ -Recurse -Force`

---

## 3. Folder Map Inside This Pack

| File / Folder | Purpose |
|---|---|
| `START_HERE.md` | Quickstart, prerequisites, and install instructions |
| `AGENTS.md` | Locked production rules (Blender 5.3 API, QA + Critic gate, HyperFrames safe zones) |
| `.agents/skills.json` | Portable skill registry pointing into `./skills/` |
| `BLENDER_3D_PIPELINE.md` | Battle-tested 8-layer 3D generation manual + GTX 1650 optimization |
| `HYPERFRAMES_REEL_PIPELINE.md` | 9:16 editing architecture, Devanagari TTS, GSAP plugins, SFX & safe-zone checks |
| `PROMPTS_AND_CRITIC_LIBRARY.md` | Copy-paste beginner prompts (Scene Blockout → Critic AI → HyperFrames Edit) |
| `INSTAGRAM_AUTOMATION_GUIDE.md` | `instagram-agent-skill` vs real Comment-to-DM automation (`ManyChat` / Meta Graph API) |
| `skills/blender/` | `blender-reel-pro-playbook`, `blender-8layer-reel`, `blender-asset-qa`, `sculta`, etc. (`34` skills) |
| `skills/ui-motion/` | `ui-ux-pro-max`, `gsap-core/timeline/plugins`, `transitions-*`, `motion-design` (`10` skills) |
| `skills/video-editing/` | `hyperframes*`, `ffmpeg-skill`, `earshot`, `real-sfx`, `short-video-distribution`, `taste` (`11` skills) |
| `skills/instagram-agent-skill/` | MIT copywriting/linting suite (`ig-reel`, `ig-caption`, `ig-dm`, `ig-human`, etc.) + `LICENSE` |
