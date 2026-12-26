# AGENT INSTRUCTIONS — RelateFiles (`relatedfiles`)

Read and follow `skills/relatefiles-doc-director/SKILL.md` strictly!
- Fixed 3D Dual-Set Studio: `studio/build_studio.py` + `studio/render_studio_shots.py` (Blender 5.2+ + MPFB2 ONLY — never Three.js for host shots!).
- 2D Explainer & Video-to-Cartoon: `skills/doc-video-to-2d-animation/` + `pipelines/2d_skills/`.
- Evidence Photos: `scripts/extract_evidence_frames.py` (or `.github/workflows/rf-extract-evidence.yml`).
- Voiceover: `scripts/fish_tts.py` (**FREE ONLY:** `s3-pro-free` default → `s2.1-pro-free` backup → `scripts/free_tts.py` `edge-tts` fallback, single-take uncut!) + `scripts/build_sfx_pack.py`.
- GPU acceleration: `scripts/run_gpu.py` + `gpu/render_cycles_gpu.py` + `gpu/XD_Films_GPU_Runner.ipynb`.
- Final assembly: `scripts/assemble_doc.py` (clean lower-third captions, NO top bar, `-14 LUFS`).
