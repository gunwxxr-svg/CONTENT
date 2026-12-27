# AGENT INSTRUCTIONS — RelateFiles (`relatedfiles`)

Read and follow `skills/relatefiles-doc-director/SKILL.md` strictly!
- **Locked Approved 3D Studio:** `studio/relatefiles_studio.blend` v6 (clean-shaven host, 3D mystery corkboard, red couch lounge, 4 cameras) — DO NOT alter unless explicitly asked.
- **NO Burned Captions:** NEVER burn subtitles/captions or top progress bars onto RelateFiles videos (`build_episode.py` defaults to `captions=False`).
- **ALL Skills Aligned in `scripts/build_episode.py`:**
  - `3d_host` (Blender 5.2+ + MPFB2 + Rhubarb v1.14.0 lip-sync + optional CMU/Mixamo mocap)
  - `skill_2d` (`pipelines/2d_skills/{vox,breakdown,graph,kurzgesagt,map-route,anthropic}`)
  - `doc_toon` (`skills/doc-video-to-2d-animation/`)
  - Animated motion graphics (`scripts/render_evidence_cards.py` — true 30fps physics, live counters, drawing strokes, dust, stamp slams!)
- **Evidence Photos:** `scripts/auto_extract_evidence.py` (timestamped video cropper + Wikipedia `pageimages` / Commons PD fetcher).
- **Audio:** `scripts/fish_tts.py` (**FREE ONLY:** `s3-pro-free` default → `s2.1-pro-free` backup → `scripts/free_tts.py` `edge-tts` fallback, single-take uncut!) + `scripts/build_bgm_pack.py` (auto-ducked CC0 BGM, `-14 LUFS`).
- **GPU Acceleration:** `scripts/run_gpu.py` + `gpu/render_cycles_gpu.py` + `gpu/XD_Films_GPU_Runner.ipynb`.
