#!/usr/bin/env python3
"""X SUPREME Animation Studio — Universal Render Dispatcher.

Demon — X Craft Content Studio v2 local & GitHub Actions cloud renderer.
Detects and builds quick spec-driven skills (graph, minimalistic-graphics, dan-koe,
kurzgesagt, map-route, breakdown, low-poly, minecraft) as well as full explainer
engines (stick-figure, zach-d-films / zach-3d-films).

Examples:
    python3 scripts/render_reel.py render reels/my-graph/growth.graph.json
    python3 scripts/render_reel.py render reels/pirate --voice keep
    python3 scripts/render_reel.py render reels/armour --mode stills --snap 1.5,6.8,14
    python3 scripts/render_reel.py check-voice reels/my-graph/growth.graph.json
    python3 scripts/render_reel.py discover --base HEAD~1 --head HEAD
    python3 scripts/render_reel.py smoke --out-dir build-artifacts/smoke
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / 'kit'
SKILLS = ROOT / 'skills'

QUICK_SKILLS = {
    'graph',
    'minimalistic-graphics',
    'map-route',
    'breakdown',
    'dan-koe',
    'kurzgesagt',
    'low-poly',
    'minecraft',
    '2d-exotic',
}
ENGINE_SKILLS = {'stick-figure', 'zach-d-films', 'zach-3d-films', 'animated-shorts-kit'}
ALL_SKILLS = QUICK_SKILLS | ENGINE_SKILLS

SUFFIX_TO_SKILL = {
    '.graph.json': 'graph',
    '.minimal.json': 'minimalistic-graphics',
    '.minimalistic-graphics.json': 'minimalistic-graphics',
    '.map-route.json': 'map-route',
    '.map.json': 'map-route',
    '.breakdown.json': 'breakdown',
    '.dankoe.json': 'dan-koe',
    '.dan-koe.json': 'dan-koe',
    '.kurzgesagt.json': 'kurzgesagt',
    '.lowpoly.json': 'low-poly',
    '.low-poly.json': 'low-poly',
    '.minecraft.json': 'minecraft',
    '.2d-exotic.json': '2d-exotic',
    '.exotic.json': '2d-exotic',
}


def run_cmd(cmd: list[str | Path], cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    full_env = os.environ.copy()
    full_env.setdefault('ONNXRUNTIME_NODE_INSTALL_CUDA', 'skip')
    if env:
        full_env.update(env)
    cmd_str = [str(c) for c in cmd]
    print(f'+ {" ".join(cmd_str)}', flush=True)
    subprocess.run(cmd_str, cwd=str(cwd) if cwd else None, env=full_env, check=True)


def infer_skill_from_filename(path: Path) -> str | None:
    name = path.name.lower()
    for suffix, skill in SUFFIX_TO_SKILL.items():
        if name.endswith(suffix):
            return skill
    return None


def is_stick_figure_dir(path: Path) -> bool:
    return (path / 'web' / 'shots.js').is_file() and (path / 'audio.py').is_file()


def is_zach_dir(path: Path) -> bool:
    return (path / 'src' / 'shots.js').is_file() and (path / 'render.mjs').is_file() and (path / 'index.html').is_file()


def is_animated_shorts_dir(path: Path) -> bool:
    return (path / 'stage.ts').is_file() and (path / 'takes.ts').is_file() and (path / 'set.tsx').is_file()


def load_manifest(folder: Path) -> dict | None:
    manifest = folder / 'reel.json'
    if not manifest.is_file():
        return None
    data = json.loads(manifest.read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise ValueError(f'{manifest} must be a JSON object')
    return data


def resolve_targets(raw_targets: list[str], skill_override: str = 'auto') -> list[tuple[str, Path, dict]]:
    """Resolve CLI/CI paths into unique (skill, target_path, options) render jobs."""
    jobs: list[tuple[str, Path, dict]] = []
    seen: dict[tuple[str, Path], int] = {}

    def add_job(skill: str, target: Path, opts: dict | None = None) -> None:
        resolved = target.resolve()
        key = (skill, resolved)
        if not opts:
            base_dir = resolved if resolved.is_dir() else resolved.parent
            opts = load_manifest(base_dir) or {}
        if key not in seen:
            seen[key] = len(jobs)
            jobs.append((skill, resolved, opts))
        elif opts and not jobs[seen[key]][2]:
            jobs[seen[key]] = (skill, resolved, opts)

    for raw in raw_targets:
        if not raw.strip():
            continue
        p = (ROOT / raw).resolve() if not Path(raw).is_absolute() else Path(raw).resolve()
        if not p.exists():
            print(f'note: skipping missing target {raw}')
            continue

        if p.is_file():
            # If a file inside a reel engine folder changed, bubble up to the reel root.
            bubbled = False
            for parent in p.parents:
                if parent == ROOT or parent == parent.parent:
                    break
                if is_stick_figure_dir(parent) or is_zach_dir(parent) or is_animated_shorts_dir(parent):
                    manifest = load_manifest(parent) or {}
                    if skill_override != 'auto':
                        skill = skill_override
                    elif manifest.get('skill'):
                        skill = manifest['skill']
                    elif is_stick_figure_dir(parent):
                        skill = 'stick-figure'
                    elif is_animated_shorts_dir(parent):
                        skill = 'animated-shorts-kit'
                    else:
                        skill = 'zach-d-films'
                    add_job(skill, parent, manifest)
                    bubbled = True
                    break
            if bubbled:
                continue

            if p.name == 'reel.json':
                manifest = load_manifest(p.parent) or {}
                skill = skill_override if skill_override != 'auto' else manifest.get('skill', '')
                spec_rel = manifest.get('spec')
                if skill in QUICK_SKILLS and spec_rel:
                    add_job(skill, p.parent / spec_rel, manifest)
                elif skill in ENGINE_SKILLS or is_stick_figure_dir(p.parent) or is_animated_shorts_dir(p.parent):
                    add_job(skill or 'animated-shorts-kit', p.parent, manifest)
                continue

            parent_manifest = load_manifest(p.parent) or {}
            if p.suffix.lower() == '.json':
                skill = skill_override if skill_override != 'auto' else (infer_skill_from_filename(p) or '')
                if skill in QUICK_SKILLS:
                    add_job(skill, p, parent_manifest)
                    continue
            # If a template.html / helper inside a quick-skill reel folder changed, trigger sibling specs.
            sibling_specs = [f for f in p.parent.glob('*.json') if infer_skill_from_filename(f)]
            for spec in sibling_specs:
                s = skill_override if skill_override != 'auto' else infer_skill_from_filename(spec)
                if s:
                    add_job(s, spec, parent_manifest)
            continue

        # Directory target
        manifest = load_manifest(p)
        if manifest:
            skill = skill_override if skill_override != 'auto' else manifest.get('skill', '')
            if skill in QUICK_SKILLS and manifest.get('spec'):
                add_job(skill, p / manifest['spec'], manifest)
                continue
            if skill in ENGINE_SKILLS or is_stick_figure_dir(p) or is_animated_shorts_dir(p):
                add_job(skill or 'animated-shorts-kit', p, manifest)
                continue

        if is_stick_figure_dir(p):
            add_job('stick-figure' if skill_override == 'auto' else skill_override, p, manifest)
        elif is_zach_dir(p):
            add_job('zach-d-films' if skill_override == 'auto' else skill_override, p, manifest)
        elif is_animated_shorts_dir(p):
            add_job('animated-shorts-kit' if skill_override == 'auto' else skill_override, p, manifest)
        else:
            specs = sorted(f for f in p.rglob('*.json') if infer_skill_from_filename(f))
            for spec in specs:
                s = skill_override if skill_override != 'auto' else infer_skill_from_filename(spec)
                if s:
                    add_job(s, spec, load_manifest(spec.parent) or {})

    return jobs


def ensure_symlink(src: Path, dst: Path) -> None:
    if dst.is_symlink() and dst.resolve() == src.resolve():
        return
    if dst.exists() and not dst.is_symlink():
        return
    if dst.is_symlink():
        dst.unlink()
    dst.symlink_to(src)


def _audio_duration_s(audio_path: Path) -> float:
    import wave
    try:
        with wave.open(str(audio_path), 'rb') as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        res = subprocess.run(
            ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', str(audio_path)],
            capture_output=True, text=True, check=False,
        )
        return float(res.stdout.strip() or 0.0)


def _build_fallback_timings(folder: Path) -> tuple[list[dict], list[dict], float]:
    raw_lines = json.loads((folder / 'script.json').read_text(encoding='utf-8'))
    lines_data: list[dict] = []
    words_data: list[dict] = []
    t = 0.0
    for i, text in enumerate(raw_lines):
        tokens = [w for w in str(text).split() if w]
        line_start = round(t, 3)
        for tok in tokens:
            w_dur = max(0.24, min(0.62, 0.14 + 0.045 * len(tok)))
            words_data.append({'w': tok, 'start': round(t, 3), 'end': round(t + w_dur, 3), 'line': i})
            t += w_dur
        gap = 0.25 if tokens else 0.35
        line_dur = max(0.4, round(t - line_start, 3))
        t += gap
        lines_data.append({'i': i, 'text': text, 'start': line_start, 'dur': line_dur, 'end': round(t, 3)})
    return lines_data, words_data, round(t + 0.5, 3)


def _write_zach_timings(folder: Path, lines_data: list[dict], words_data: list[dict], total_dur: float) -> None:
    src_dir = folder / 'src'
    src_dir.mkdir(parents=True, exist_ok=True)
    js = (
        f'export const LINES = {json.dumps(lines_data, ensure_ascii=False)};\n'
        f'export const WORDS = {json.dumps(words_data, ensure_ascii=False)};\n'
        f'export const TOTAL_DUR = {total_dur:.3f};\n'
    )
    (src_dir / 'timings.js').write_text(js, encoding='utf-8')


def render_quick(
    skill: str,
    spec_path: Path,
    mode: str,
    snap_times: str | None,
    aspect: str | None = None,
    voice: str = 'keep',
    extra_env: dict | None = None,
) -> list[Path]:
    builder = SKILLS / skill / 'build.py'
    folder = spec_path.parent
    spec_data = json.loads(spec_path.read_text(encoding='utf-8'))
    out = Path(spec_data['out']) if spec_data.get('out') else spec_path.with_suffix('.mp4')
    if not out.is_absolute():
        out = folder / out

    run_spec = spec_path
    runtime_spec_path: Path | None = None
    audio_src: Path | None = None

    if (folder / 'script.json').is_file():
        env_q = _stick_env(folder, 2, {'env': extra_env} if extra_env else None)
        if mode == 'video':
            _stick_prepare_audio(folder, voice, env_q)

        lines_path = folder / 'audio' / 'lines.json'
        words_path = folder / 'audio' / 'words_new.json'
        mix_wav = folder / 'audio' / 'mix.wav'
        vo_wav = folder / 'audio' / 'vo.wav'
        audio_src = mix_wav if mix_wav.is_file() else (vo_wav if vo_wav.is_file() else None)

        if lines_path.is_file() and words_path.is_file():
            lines_data = json.loads(lines_path.read_text(encoding='utf-8'))
            words_data = json.loads(words_path.read_text(encoding='utf-8'))
            last_end = float(lines_data[-1]['end']) + 0.55 if lines_data else 45.0
            dur = max(_audio_duration_s(audio_src) if audio_src else 0.0, last_end)
        else:
            lines_data, words_data, dur = _build_fallback_timings(folder)

        patched = dict(spec_data)
        patched['lines_data'] = lines_data
        patched['words_data'] = words_data
        patched['duration'] = round(dur, 3)
        patched['out'] = str(out)
        if aspect:
            patched['aspect'] = aspect
        runtime_spec_path = folder / f'.runtime.{spec_path.name}'
        runtime_spec_path.write_text(json.dumps(patched, ensure_ascii=False), encoding='utf-8')
        run_spec = runtime_spec_path
    elif spec_data.get('audio'):
        cand = Path(spec_data['audio'])
        cand = cand if cand.is_absolute() else (folder / cand)
        if cand.is_file():
            audio_src = cand

    cmd: list[str | Path] = [sys.executable, builder, run_spec]
    if mode == 'stills':
        times = snap_times or '2.0'
        cmd.extend(['--snap', times])
    env = {'ANIM_ASPECT': aspect} if aspect else None
    try:
        run_cmd(cmd, cwd=folder, env=env)
    finally:
        if runtime_spec_path and runtime_spec_path.exists():
            runtime_spec_path.unlink()

    if mode == 'stills':
        snaps = out.with_suffix('.snaps')
        return sorted(snaps.glob('frame-*.png')) if snaps.exists() else []

    if audio_src and audio_src.is_file() and out.exists():
        silent_tmp = out.with_suffix('.silent.mp4')
        shutil.move(str(out), str(silent_tmp))
        clip_start = str(spec_data.get('start', 0) or 0)
        ff_in = ['-ss', clip_start, '-i', str(audio_src)] if clip_start not in ('0', '0.0', '0:00') else ['-i', str(audio_src)]
        fade_at = max(0.0, float(spec_data.get('duration') or 20.0) - 1.5)
        af = f'afade=t=out:st={fade_at:.2f}:d=1.5' if spec_data.get('audio') and not (folder / 'script.json').is_file() else 'apad,loudnorm=I=-14:TP=-1.5'
        run_cmd([
            'ffmpeg', '-v', 'error', '-y',
            '-i', str(silent_tmp), *ff_in,
            '-map', '0:v', '-map', '1:a',
            '-c:v', 'copy',
            '-af', af,
            '-c:a', 'aac', '-b:a', '192k', '-shortest',
            '-movflags', '+faststart', str(out),
        ], cwd=folder)
        silent_tmp.unlink(missing_ok=True)
        run_cmd([sys.executable, KIT / 'anim.py', 'sheet', out, out.with_suffix('.sheet.jpg')], cwd=folder)

    outputs = [out]
    sheet = out.with_suffix('.sheet.jpg')
    if sheet.exists():
        outputs.append(sheet)
    return outputs


PREP_AUDIO_FILES = ('mix.wav', 'lines.json', 'words_new.json', 'words_ref.json', 'warp.json')
PREP_WEB_FILES = ('words.js', 'lines.js', 'warp.js')


def _stick_env(folder: Path, workers: int, manifest: dict | None = None) -> dict[str, str]:
    opts = manifest if manifest is not None else (load_manifest(folder) or {})
    env = {'NODE_PATH': str(KIT / 'node_modules'), 'WORKERS': str(workers)}
    if opts.get('fish_model'):
        env['FISH_MODEL'] = str(opts['fish_model'])
    for k, v in (opts.get('env') or {}).items():
        env[str(k)] = str(v)
    return env


def _stick_shot_count(folder: Path) -> int:
    text = (folder / 'web' / 'shots.js').read_text(encoding='utf-8')
    return len(re.findall(r'^\s*SHOTS\.push\s*\(', text, re.M))


def _stick_prepare_audio(folder: Path, voice: str, env: dict[str, str]) -> None:
    engine = SKILLS / 'stick-figure' / 'engine'
    py_venv = KIT / '.venv' / 'bin' / 'python'
    audio_dir = folder / 'audio'
    audio_dir.mkdir(parents=True, exist_ok=True)
    vo_wav = audio_dir / 'vo.wav'
    skip_align = False

    if voice == 'keep':
        if not vo_wav.is_file():
            if not (audio_dir / 'vo_kokoro.wav').is_file():
                run_cmd([py_venv, engine / 'tools' / 'tts_kokoro.py'], cwd=folder, env=env)
            shutil.copy2(audio_dir / 'vo_kokoro.wav', vo_wav)
    elif voice == 'kokoro':
        run_cmd([py_venv, engine / 'tools' / 'tts_kokoro.py'], cwd=folder, env=env)
        shutil.copy2(audio_dir / 'vo_kokoro.wav', vo_wav)
    elif voice == 'edge' or voice.startswith('edge:'):
        edge_args: list[str | Path] = [py_venv, engine / 'tools' / 'tts_edge.py']
        if ':' in voice:
            edge_args.append(voice.split(':', 1)[1])
        run_cmd(edge_args, cwd=folder, env=env)
        skip_align = True
    elif voice == 'fish' or voice.startswith('fish:'):
        fish_env = dict(env)
        if ':' in voice:
            fish_env['FISH_REFERENCE_ID'] = voice.split(':', 1)[1]
        run_cmd([py_venv, engine / 'tools' / 'tts_fish.py'], cwd=folder, env=fish_env)
        skip_align = True
    elif voice == 'elevenlabs':
        run_cmd([py_venv, engine / 'tools' / 'tts_elevenlabs.py', 'audio/vo_el.mp3'], cwd=folder, env=env)
        run_cmd(['ffmpeg', '-v', 'error', '-y', '-i', 'audio/vo_el.mp3', '-ac', '1', '-ar', '44100', 'audio/vo.wav'], cwd=folder)
    else:
        run_cmd(['ffmpeg', '-v', 'error', '-y', '-i', voice, '-ac', '1', '-ar', '44100', 'audio/vo.wav'], cwd=folder)

    if not skip_align:
        run_cmd([
            'ffmpeg', '-v', 'error', '-y', '-i', 'audio/vo.wav',
            '-af', 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse',
            'audio/vo_trim.wav',
        ], cwd=folder)
        (folder / 'audio' / 'vo_trim.wav').replace(vo_wav)
        run_cmd([py_venv, engine / 'tools' / 'align.py', 'audio/vo.wav'], cwd=folder, env=env)

    if (folder / 'audio.py').is_file():
        run_cmd([py_venv, 'audio.py'], cwd=folder, env=env)
    elif vo_wav.is_file():
        shutil.copy2(vo_wav, audio_dir / 'mix.wav')


def _stick_prep_bundle(folder: Path) -> tuple[Path, Path]:
    prep_web = folder / 'prep-web'
    prep_audio = folder / 'prep-audio'
    for d in (prep_web, prep_audio):
        if d.exists():
            shutil.rmtree(d)
    (prep_web / 'audio').mkdir(parents=True, exist_ok=True)
    (prep_web / 'web').mkdir(parents=True, exist_ok=True)
    (prep_audio / 'audio').mkdir(parents=True, exist_ok=True)

    for name in ('lines.json', 'words_new.json', 'words_ref.json', 'warp.json'):
        src = folder / 'audio' / name
        if src.is_file():
            shutil.copy2(src, prep_web / 'audio' / name)
    for name in PREP_WEB_FILES:
        src = folder / 'web' / name
        if src.is_file():
            shutil.copy2(src, prep_web / 'web' / name)

    mix_wav = folder / 'audio' / 'mix.wav'
    if mix_wav.is_file():
        mix_flac = prep_audio / 'audio' / 'mix.flac'
        run_cmd(['ffmpeg', '-v', 'error', '-y', '-i', mix_wav, '-c:a', 'flac', mix_flac], cwd=folder)
    return prep_web, prep_audio


def _stick_restore_prep(folder: Path) -> None:
    (folder / 'audio').mkdir(parents=True, exist_ok=True)
    (folder / 'web').mkdir(parents=True, exist_ok=True)
    for root_name in ('prep', 'prep-web', 'prep-audio'):
        pdir = folder / root_name
        if not pdir.is_dir():
            continue
        for f in pdir.rglob('*'):
            if f.is_file() and f.parent.name in ('audio', 'web'):
                shutil.copy2(f, folder / f.parent.name / f.name)


def _finalize_stick_mp4(folder: Path, mp4: Path, aspect: str) -> list[Path]:
    outputs = [mp4] if mp4.exists() else []
    if mp4.exists():
        if aspect == '16:9':
            if str(KIT) not in sys.path:
                sys.path.insert(0, str(KIT))
            import anim as kit_anim
            vw, vh = kit_anim.dimensions(mp4)
            if vw < vh:
                kit_anim.to_landscape(mp4)
        sheet = folder / f'{folder.name}.sheet.jpg'
        run_cmd([sys.executable, KIT / 'anim.py', 'sheet', mp4, sheet])
        if sheet.exists():
            outputs.append(sheet)
    return outputs


def render_stick_figure(
    folder: Path,
    mode: str,
    snap_times: str | None,
    voice: str,
    workers: int,
    aspect: str = '9:16',
    extra_env: dict | None = None,
) -> list[Path]:
    engine = SKILLS / 'stick-figure' / 'engine'
    env = _stick_env(folder, workers, {'env': extra_env} if extra_env else None)
    py_venv = KIT / '.venv' / 'bin' / 'python'
    if mode == 'stills':
        if voice.startswith('edge') and not (folder / 'audio' / 'lines.json').exists() and py_venv.exists():
            edge_args = [py_venv, engine / 'tools' / 'tts_edge.py']
            if ':' in voice:
                edge_args.append(voice.split(':', 1)[1])
            run_cmd(edge_args, cwd=folder, env=env)
        times = snap_times or '1.5,4.2,9.0'
        run_cmd(['node', engine / 'tools' / 'render.js', 'stills', times], cwd=folder, env=env)
        stills_dir = folder / 'stills'
        return sorted(stills_dir.glob('*')) if stills_dir.exists() else []

    try:
        run_cmd(['bash', engine / 'make.sh', folder, voice], cwd=ROOT, env=env)
    except subprocess.CalledProcessError:
        for log in sorted((folder / 'seg').glob('log*.txt')):
            print(f'=== {log} ===')
            print(log.read_text(encoding='utf-8', errors='replace')[-2000:])
        raise

    mp4 = folder / f'{folder.name}.mp4'
    return _finalize_stick_mp4(folder, mp4, aspect)


def render_zach(
    folder: Path,
    mode: str,
    snap_times: str | None,
    voice: str,
    aspect: str = '9:16',
    extra_env: dict | None = None,
) -> list[Path]:
    ensure_symlink(KIT / 'node_modules', folder / 'node_modules')
    ensure_symlink(KIT / 'fonts', folder / 'fonts')
    env = {'GL': os.environ.get('GL', 'swiftshader'), 'ANIM_ASPECT': aspect}
    audio_dir = folder / 'audio'
    audio_dir.mkdir(parents=True, exist_ok=True)
    vo_wav = audio_dir / 'vo.wav'
    mix_wav = audio_dir / 'mix.wav'

    if (folder / 'script.json').is_file():
        if mode == 'video':
            env_z = _stick_env(folder, 2, {'env': extra_env} if extra_env else None)
            _stick_prepare_audio(folder, voice, env_z)

        lines_path = audio_dir / 'lines.json'
        words_path = audio_dir / 'words_new.json'
        audio_ref = mix_wav if mix_wav.is_file() else (vo_wav if vo_wav.is_file() else None)
        if lines_path.is_file() and words_path.is_file():
            lines_data = json.loads(lines_path.read_text(encoding='utf-8'))
            words_data = json.loads(words_path.read_text(encoding='utf-8'))
            last_end = float(lines_data[-1]['end']) + 0.65 if lines_data else 45.0
            total_dur = max(_audio_duration_s(audio_ref) if audio_ref else 0.0, last_end)
        else:
            lines_data, words_data, total_dur = _build_fallback_timings(folder)
        _write_zach_timings(folder, lines_data, words_data, total_dur)

    if mode == 'stills':
        times = snap_times or '1.5,6.8,14.0'
        run_cmd(['node', folder / 'render.mjs', 'stills', times, 'stills'], cwd=folder, env=env)
        stills_dir = folder / 'stills'
        return sorted(stills_dir.glob('*.png')) if stills_dir.exists() else []

    silent = folder / 'silent.mp4'
    run_cmd(['node', folder / 'render.mjs', 'video', 'silent.mp4', '30'], cwd=folder, env=env)

    out_mp4 = folder / f'{folder.name}.mp4'
    scale_vf = 'scale=1920:1080:flags=lanczos' if aspect == '16:9' else 'scale=1080:1920:flags=lanczos'
    audio_src = mix_wav if mix_wav.exists() else (vo_wav if vo_wav.exists() else None)
    if audio_src:
        rel_audio = audio_src.relative_to(folder)
        run_cmd([
            'ffmpeg', '-v', 'error', '-y',
            '-i', 'silent.mp4', '-i', str(rel_audio),
            '-map', '0:v', '-map', '1:a',
            '-vf', scale_vf,
            '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p',
            '-af', 'apad,loudnorm=I=-14:TP=-1.5',
            '-c:a', 'aac', '-b:a', '192k', '-shortest',
            '-movflags', '+faststart', str(out_mp4.name),
        ], cwd=folder)
    else:
        run_cmd([
            'ffmpeg', '-v', 'error', '-y',
            '-i', 'silent.mp4',
            '-vf', scale_vf,
            '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p',
            '-movflags', '+faststart', str(out_mp4.name),
        ], cwd=folder)

    outputs = [out_mp4] if out_mp4.exists() else []
    if out_mp4.exists():
        sheet = folder / f'{folder.name}.sheet.jpg'
        run_cmd([sys.executable, KIT / 'anim.py', 'sheet', out_mp4, sheet])
        if sheet.exists():
            outputs.append(sheet)
    return outputs


def _remotion_context(
    folder: Path,
    aspect: str = '9:16',
    extra_env: dict | None = None,
    opts: dict | None = None,
) -> tuple[Path, str, Path, Path, Path, Path, dict[str, str], set[str]]:
    opts = opts or {}
    kit_code = SKILLS / 'animated-shorts-kit' / 'code'
    story_id = folder.name
    protected = {'01_example', '_template', '03_example_dressing', '04_example_campus'}
    story_dir = kit_code / 'src' / 'videos' / story_id
    pub_dir = kit_code / 'public' / story_id
    data_dir = kit_code / 'data' / story_id
    py_bin = KIT / '.venv' / 'bin' / 'python'
    if not py_bin.is_file():
        py_bin = Path(sys.executable)
    look_tier = str((extra_env or {}).get('REMOTION_LOOK') or opts.get('look') or 'full')
    fish_model = str((extra_env or {}).get('FISH_MODEL') or opts.get('fish_model') or 's3-pro-free')
    env = {
        'VIDEO': story_id,
        'REMOTION_LOOK': look_tier,
        'FISH_MODEL': fish_model,
        'ANIM_ASPECT': aspect,
        'GL': 'swangle',
        'PYTHONIOENCODING': 'utf-8',
    }
    if extra_env:
        env.update({str(k): str(v) for k, v in extra_env.items()})
    return kit_code, story_id, story_dir, pub_dir, data_dir, py_bin, env, protected


def _remotion_cleanup(story_id: str, protected: set[str], story_dir: Path, pub_dir: Path, data_dir: Path) -> None:
    if story_id not in protected:
        shutil.rmtree(story_dir, ignore_errors=True)
    shutil.rmtree(pub_dir, ignore_errors=True)
    shutil.rmtree(data_dir, ignore_errors=True)


def _remotion_prepare_stage(
    folder: Path,
    voice: str,
    aspect: str,
    extra_env: dict | None,
    opts: dict | None,
) -> tuple[Path, str, Path, Path, Path, Path, dict[str, str], set[str], int]:
    """Copy story sources into animated-shorts-kit, build VO/timeline/music/sfx, check tsc & gates."""
    kit_code, story_id, story_dir, pub_dir, data_dir, py_bin, env, protected = _remotion_context(
        folder, aspect=aspect, extra_env=extra_env, opts=opts,
    )
    if story_id not in protected and story_dir.exists():
        shutil.rmtree(story_dir)
    shutil.copytree(
        folder, story_dir, dirs_exist_ok=True,
        ignore=shutil.ignore_patterns('*.mp4', '*.sheet.jpg', 'stills', 'seg', 'prep', 'prep-web', 'prep-audio', 'node_modules', '__pycache__', '.git'),
    )
    tsconfig = story_dir / 'tsconfig.json'
    if not tsconfig.is_file():
        tsconfig.write_text(
            '{"extends": "../../../tsconfig.json", "compilerOptions": {"paths": {"@story/*": ["./*"]}, "noEmit": true}, "include": ["../../engine/**/*", "./**/*", "../../Root.tsx", "../../index.ts"]}\n',
            encoding='utf-8',
        )
    pub_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)

    # 0. Optional Poly Haven CC0 auto-loader (polyhaven.json -> assets/polyhaven & public/polyhaven)
    ph_json = story_dir / 'polyhaven.json'
    if ph_json.is_file():
        ph_assets = kit_code / 'assets' / 'polyhaven'
        ph_pub = kit_code / 'public' / 'polyhaven'
        try:
            run_cmd([py_bin, kit_code / 'tools' / 'polyhaven.py', '--get', '--json', ph_json, '--out', ph_assets], cwd=kit_code, env=env)
            if ph_assets.is_dir():
                if ph_pub.is_symlink() or ph_pub.exists():
                    if ph_pub.is_symlink() or ph_pub.is_file():
                        ph_pub.unlink(missing_ok=True)
                    else:
                        shutil.rmtree(ph_pub, ignore_errors=True)
                ensure_symlink(ph_assets, ph_pub)
        except Exception as exc:
            print(f'note: polyhaven auto-load skipped ({exc})', flush=True)

    # 1. Generate voiceover & word timings
    script_json = story_dir / 'script.json'
    if script_json.is_file():
        cfg = json.loads(script_json.read_text(encoding='utf-8'))
        lang = cfg.get('lang', 'hi') if isinstance(cfg, dict) else 'en'
        if isinstance(cfg, dict) and cfg.get('fish_model') and not (extra_env or {}).get('FISH_MODEL') and not (opts or {}).get('fish_model'):
            env['FISH_MODEL'] = str(cfg['fish_model'])
        cfg_voice = str(cfg.get('voice') or '').strip() if isinstance(cfg, dict) else ''
        if voice in ('keep', 'auto', None) and cfg_voice:
            voice = cfg_voice
        if lang == 'en' and voice in ('kokoro', 'keep'):
            fh = kit_code / '.faceless-home'
            (fh / 'kokoro').mkdir(parents=True, exist_ok=True)
            for mf in ('kokoro-v1.0.onnx', 'voices-v1.0.bin'):
                src_m = KIT / 'models' / mf
                dst_m = fh / 'kokoro' / mf
                if src_m.is_file() and not dst_m.exists():
                    ensure_symlink(src_m, dst_m)
            kok_env = {**env, 'FACELESS_HOME': str(fh)}
            data_dir_tmp = story_dir / 'data'
            data_dir_tmp.mkdir(parents=True, exist_ok=True)
            run_cmd([py_bin, kit_code / 'tools' / 'voice.py', f'src/videos/{story_id}'], cwd=kit_code, env=kok_env)
            run_cmd([py_bin, kit_code / 'tools' / 'words.py', f'src/videos/{story_id}'], cwd=kit_code, env=kok_env)
            shutil.copy2(data_dir_tmp / 'narration.wav', pub_dir / 'voice.wav')
            shutil.copy2(data_dir_tmp / 'words.json', data_dir / 'words.json')
        else:
            v_arg = 'edge' if voice in ('keep', 'auto', None) else voice
            run_cmd([py_bin, kit_code / 'tools' / 'voice_multilang.py', story_id, '--voice', v_arg], cwd=kit_code, env=env)

    # 2. Rebuild timeline.ts from actual word timings when script.txt is present
    script_txt = story_dir / 'script.txt'
    if script_txt.is_file() and (data_dir / 'words.json').is_file() and (pub_dir / 'voice.wav').is_file():
        run_cmd([
            py_bin, kit_code / 'src' / 'engine' / 'tools' / 'timeline.py',
            script_txt, data_dir / 'words.json', pub_dir / 'voice.wav', story_dir / 'timeline.ts',
        ], cwd=kit_code, env=env)

    # 3. TypeScript check scoped to story files
    tsc_res = subprocess.run(
        ['npx', '--no-install', 'tsc', '--noEmit', '-p', f'src/videos/{story_id}/tsconfig.json'],
        cwd=str(kit_code), capture_output=True, text=True, check=False,
    )
    story_prefix = f'src/videos/{story_id}/'
    story_ts_errs = [
        ln for ln in (tsc_res.stdout + '\n' + tsc_res.stderr).splitlines()
        if ln.startswith(story_prefix) and 'IntrinsicElements' not in ln
    ]
    if story_ts_errs:
        print('\n'.join(story_ts_errs))
        raise RuntimeError(f'TypeScript errors in {story_prefix}')

    # 4. Engine hard gates & camera/music/SFX preparation
    run_cmd(['npx', '--no-install', 'tsx', '--tsconfig', f'src/videos/{story_id}/tsconfig.json', 'src/engine/check/gates.ts'], cwd=kit_code, env=env)
    run_cmd(['npx', '--no-install', 'tsx', '--tsconfig', f'src/videos/{story_id}/tsconfig.json', 'tools/dump_keys.ts', f'data/{story_id}/keys.json'], cwd=kit_code, env=env)
    if (story_dir / 'music.py').is_file():
        run_cmd([py_bin, story_dir / 'music.py', story_id], cwd=kit_code, env=env)
    if (story_dir / 'sfx.py').is_file():
        run_cmd([py_bin, story_dir / 'sfx.py', story_id], cwd=kit_code, env=env)

    tl_text = (story_dir / 'timeline.ts').read_text(encoding='utf-8')
    m_dur = re.search(r'VOICE_END\s*=\s*([0-9.]+)', tl_text)
    total_frames = max(30, math.ceil(float(m_dur.group(1)) * 30)) if m_dur else 900
    return kit_code, story_id, story_dir, pub_dir, data_dir, py_bin, env, protected, total_frames


def _remotion_finalize_outputs(folder: Path, out_mp4: Path, py_bin: Path, kit_code: Path, env: dict[str, str]) -> list[Path]:
    outputs = [out_mp4] if out_mp4.exists() else []
    if not out_mp4.exists():
        return outputs
    sheet = folder / f'{folder.name}.sheet.jpg'
    run_cmd([sys.executable, KIT / 'anim.py', 'sheet', out_mp4, sheet])
    if sheet.exists():
        outputs.append(sheet)
    try:
        run_cmd([py_bin, kit_code / 'src' / 'engine' / 'tools' / 'sheet.py', str(out_mp4), str(folder / 'stills'), '0.5'], cwd=folder, env=env)
        motion_p = folder / 'stills' / 'motion.txt'
        if motion_p.is_file():
            print('=== Motion Check ===\n' + motion_p.read_text(encoding='utf-8')[:2000])
            outputs.extend(sorted((folder / 'stills').glob('sheet_*.jpg')))
            outputs.append(motion_p)
    except Exception as exc:
        print(f'note: motion sheet skipped ({exc})')
    return outputs


def render_animated_shorts(
    folder: Path,
    mode: str,
    snap_times: str | None,
    voice: str,
    workers: int,
    aspect: str = '9:16',
    extra_env: dict | None = None,
    opts: dict | None = None,
) -> list[Path]:
    """Build voice/timeline/music/sfx, verify logic+framing hard gates, and render animated-shorts-kit via Remotion."""
    outputs: list[Path] = []
    kit_code, story_id, story_dir, pub_dir, data_dir, py_bin, env, protected, total_frames = _remotion_prepare_stage(
        folder, voice, aspect, extra_env, opts,
    )
    try:
        if mode == 'stills':
            stills_dir = folder / 'stills'
            stills_dir.mkdir(parents=True, exist_ok=True)
            times_csv = snap_times or '0.8,3.2,6.5,11.0,15.5,20.0,25.0,30.0,35.5,41.0'
            frames = sorted({min(total_frames - 2, max(0, int(round(float(x.strip()) * 30)))) for x in times_csv.split(',') if x.strip()})
            extra_props = ['--props={"exp":"nocap"}'] if (extra_env or {}).get('STILLS_NOCAP') == '1' else []
            for fr in frames:
                out_png = stills_dir / f'f{fr:04d}.png'
                run_cmd([
                    'npx', '--no-install', 'remotion', 'still', 'src/index.ts', 'Video', str(out_png),
                    f'--frame={fr}', '--gl=swangle', '--timeout=240000', '--log=error', *extra_props,
                ], cwd=kit_code, env=env)
                outputs.append(out_png)
            if len(outputs) > 1:
                try:
                    from PIL import Image, ImageDraw
                    imgs = [Image.open(p).convert('RGB') for p in outputs]
                    tw, th = 360, int(round(360 * imgs[0].height / imgs[0].width))
                    cols = min(5, len(imgs))
                    rows = (len(imgs) + cols - 1) // cols
                    grid = Image.new('RGB', (cols * tw, rows * th), (14, 14, 20))
                    draw = ImageDraw.Draw(grid)
                    for idx, (im, p) in enumerate(zip(imgs, outputs)):
                        x0, y0 = (idx % cols) * tw, (idx // cols) * th
                        grid.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x0, y0))
                        fr_num = int(p.stem[1:])
                        draw.rectangle([x0 + 4, y0 + 4, x0 + 96, y0 + 24], fill=(0, 0, 0))
                        draw.text((x0 + 8, y0 + 7), f'{fr_num/30:.1f}s (f{fr_num})', fill=(255, 224, 90))
                    grid_p = stills_dir / f'{folder.name}.stills.jpg'
                    grid.save(grid_p, quality=88)
                    outputs.append(grid_p)
                except Exception as exc:
                    print(f'note: stills grid skipped ({exc})')
            return outputs

        out_mp4 = folder / f'{folder.name}.mp4'
        raw_mp4 = folder / f'{folder.name}.remotion.mp4'
        bench_png = folder / '.bench_f0.png'
        _t0 = time.monotonic()
        try:
            run_cmd([
                'npx', '--no-install', 'remotion', 'still', 'src/index.ts', 'Video', str(bench_png),
                '--frame=0', '--gl=swangle', '--timeout=240000',
            ], cwd=kit_code, env=env)
            print(f'Frame 0 warmup still completed in {time.monotonic() - _t0:.1f}s', flush=True)
        finally:
            bench_png.unlink(missing_ok=True)
        conc = int(os.environ.get('REMOTION_CONCURRENCY') or max(1, min(2, workers)))
        run_cmd([
            'npx', '--no-install', 'remotion', 'render', 'src/index.ts', 'Video', str(raw_mp4),
            '--codec=h264', '--crf=17', '--gl=swangle', '--timeout=240000', f'--concurrency={conc}',
        ], cwd=kit_code, env=env)
        run_cmd([
            'ffmpeg', '-v', 'error', '-y', '-i', str(raw_mp4),
            '-c:v', 'copy',
            '-af', 'alimiter=limit=0.85:attack=2:release=60,loudnorm=I=-14:TP=-1.5:LRA=9',
            '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
            '-movflags', '+faststart', str(out_mp4),
        ], cwd=folder)
        raw_mp4.unlink(missing_ok=True)
        return _remotion_finalize_outputs(folder, out_mp4, py_bin, kit_code, env)
    finally:
        _remotion_cleanup(story_id, protected, story_dir, pub_dir, data_dir)


def _remotion_prepare(folder: Path, voice: str, aspect: str) -> tuple[Path, Path]:
    manifest = load_manifest(folder) or {}
    eff_aspect = aspect or manifest.get('aspect', '9:16')
    eff_voice = voice or manifest.get('voice', 'keep')
    kit_code, story_id, story_dir, pub_dir, data_dir, _py, env, protected, total_frames = _remotion_prepare_stage(
        folder, eff_voice, eff_aspect, manifest.get('env'), manifest,
    )
    try:
        prep_web = folder / 'prep-web'
        prep_audio = folder / 'prep-audio'
        for d in (prep_web, prep_audio):
            if d.exists():
                shutil.rmtree(d)
        (prep_web / 'data').mkdir(parents=True, exist_ok=True)
        (prep_audio / 'audio').mkdir(parents=True, exist_ok=True)

        shutil.copytree(
            story_dir, prep_web / 'story',
            ignore=shutil.ignore_patterns('data', 'node_modules', '__pycache__'),
        )
        for fname in ('words.json', 'keys.json'):
            src = data_dir / fname
            if src.is_file():
                shutil.copy2(src, prep_web / 'data' / fname)
        ph_assets = kit_code / 'assets' / 'polyhaven'
        if ph_assets.is_dir() and any(ph_assets.rglob('*')):
            shutil.copytree(ph_assets, prep_web / 'polyhaven', dirs_exist_ok=True)
        (prep_web / 'meta.json').write_text(json.dumps({
            'story_id': story_id,
            'total_frames': total_frames,
            'aspect': eff_aspect,
            'look': env['REMOTION_LOOK'],
            'env': env,
        }, indent=2), encoding='utf-8')

        voice_wav = pub_dir / 'voice.wav'
        bed_wav = pub_dir / 'bed_sfx.wav'
        if not bed_wav.is_file():
            bed_wav = pub_dir / 'bed.wav'
        mix_flac = prep_audio / 'audio' / 'mix.flac'
        if voice_wav.is_file() and bed_wav.is_file():
            run_cmd([
                'ffmpeg', '-v', 'error', '-y', '-i', voice_wav, '-i', bed_wav,
                '-filter_complex', '[0:a]aformat=sample_rates=48000:channel_layouts=stereo[v];[1:a]aformat=sample_rates=48000:channel_layouts=stereo[b];[v][b]amix=inputs=2:duration=longest:normalize=0',
                '-c:a', 'flac', mix_flac,
            ], cwd=folder)
        elif voice_wav.is_file() or bed_wav.is_file():
            src_a = voice_wav if voice_wav.is_file() else bed_wav
            run_cmd(['ffmpeg', '-v', 'error', '-y', '-i', src_a, '-ar', '48000', '-ac', '2', '-c:a', 'flac', mix_flac], cwd=folder)

        bench_png = folder / '.bench_f0.png'
        _t0 = time.monotonic()
        try:
            run_cmd([
                'npx', '--no-install', 'remotion', 'still', 'src/index.ts', 'Video', str(bench_png),
                '--frame=0', '--gl=swangle', '--timeout=240000', '--props={"muted":true}',
            ], cwd=kit_code, env=env)
            print(f'Frame 0 warmup still completed in {time.monotonic() - _t0:.1f}s ({total_frames} total frames)', flush=True)
        finally:
            bench_png.unlink(missing_ok=True)
        return prep_web, prep_audio
    finally:
        _remotion_cleanup(story_id, protected, story_dir, pub_dir, data_dir)


def _remotion_render_shard(folder: Path, shard: int, shards: int, workers: int) -> int:
    meta = json.loads((folder / 'prep-web' / 'meta.json').read_text(encoding='utf-8'))
    total_frames = int(meta['total_frames'])
    base, rem = divmod(total_frames, shards)
    start = shard * base + min(shard, rem)
    count = base + (1 if shard < rem else 0)
    if count <= 0:
        print(f'Remotion shard {shard}/{shards}: no frames assigned.')
        return 0
    end = start + count - 1

    manifest = load_manifest(folder) or {}
    kit_code, story_id, story_dir, pub_dir, data_dir, _py, env, protected = _remotion_context(
        folder, aspect=meta['aspect'], extra_env=manifest.get('env'), opts=manifest,
    )
    if isinstance(meta.get('env'), dict):
        env.update({str(k): str(v) for k, v in meta['env'].items()})
    if story_id not in protected and story_dir.exists():
        shutil.rmtree(story_dir)
    try:
        shutil.copytree(folder / 'prep-web' / 'story', story_dir, dirs_exist_ok=True)
        data_dir.mkdir(parents=True, exist_ok=True)
        pub_dir.mkdir(parents=True, exist_ok=True)
        prep_data = folder / 'prep-web' / 'data'
        if prep_data.is_dir():
            for f in prep_data.iterdir():
                if f.is_file():
                    shutil.copy2(f, data_dir / f.name)
        prep_ph = folder / 'prep-web' / 'polyhaven'
        if prep_ph.is_dir():
            ph_pub = kit_code / 'public' / 'polyhaven'
            if ph_pub.is_symlink():
                ph_pub.unlink(missing_ok=True)
            shutil.copytree(prep_ph, ph_pub, dirs_exist_ok=True)

        seg_dir = folder / 'seg'
        seg_dir.mkdir(parents=True, exist_ok=True)
        out_seg = seg_dir / f'shard_{shard:04d}.mp4'
        conc = int(os.environ.get('REMOTION_CONCURRENCY') or max(1, min(2, workers)))
        _t0 = time.monotonic()
        run_cmd([
            'npx', '--no-install', 'remotion', 'render', 'src/index.ts', 'Video', str(out_seg),
            f'--frames={start}-{end}', '--codec=h264', '--crf=17', '--gl=swangle', '--timeout=240000',
            f'--concurrency={conc}', '--props={"muted":true}',
        ], cwd=kit_code, env=env)
        print(f'Remotion shard {shard}/{shards} frames {start}-{end} ({count}f) completed in {time.monotonic() - _t0:.1f}s', flush=True)
        return 0
    finally:
        _remotion_cleanup(story_id, protected, story_dir, pub_dir, data_dir)


def _remotion_assemble(folder: Path, shard_count: int, aspect: str) -> list[Path]:
    manifest = load_manifest(folder) or {}
    seg_dir = folder / 'seg'
    segs: list[Path] = []
    missing: list[int] = []
    for i in range(shard_count):
        p = seg_dir / f'shard_{i:04d}.mp4'
        if p.is_file():
            segs.append(p)
        else:
            missing.append(i)
    if missing:
        raise FileNotFoundError(f'Missing {len(missing)} Remotion shard segments: {missing[:10]}')

    list_file = seg_dir / 'list.txt'
    list_file.write_text(''.join(f"file '{p.resolve()}'\n" for p in segs), encoding='utf-8')
    silent = folder / 'silent.mp4'
    run_cmd(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list_file, '-an', '-c:v', 'copy', silent], cwd=folder)

    audio_mix = folder / 'prep-audio' / 'audio' / 'mix.flac'
    if not audio_mix.is_file():
        audio_mix = folder / 'audio' / 'mix.flac'
    out_mp4 = folder / f'{folder.name}.mp4'
    part_mp4 = folder / f'{folder.name}.part.mp4'
    if audio_mix.is_file():
        run_cmd([
            'ffmpeg', '-v', 'error', '-y',
            '-i', silent, '-i', audio_mix,
            '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
            '-af', 'alimiter=limit=0.85:attack=2:release=60,loudnorm=I=-14:TP=-1.5:LRA=9,apad',
            '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart',
            part_mp4,
        ], cwd=folder)
    else:
        run_cmd(['ffmpeg', '-v', 'error', '-y', '-i', silent, '-c:v', 'copy', '-movflags', '+faststart', part_mp4], cwd=folder)
    part_mp4.replace(out_mp4)
    silent.unlink(missing_ok=True)
    for dname in ('prep', 'prep-web', 'prep-audio', 'seg'):
        d = folder / dname
        if d.exists():
            shutil.rmtree(d)

    kit_code, _, _, _, _, py_bin, env, _ = _remotion_context(folder, aspect=aspect, extra_env=manifest.get('env'), opts=manifest)
    return _remotion_finalize_outputs(folder, out_mp4, py_bin, kit_code, env)


def git_changed_files(base: str, head: str) -> list[str]:
    try:
        res = subprocess.run(
            ['git', 'diff', '--name-only', '--diff-filter=ACMR', base, head, '--', 'reels/'],
            cwd=str(ROOT), capture_output=True, text=True, check=True,
        )
        files = [line.strip() for line in res.stdout.splitlines() if line.strip()]
        if files:
            return files
    except subprocess.CalledProcessError:
        pass
    # Fallback on initial commit or missing base SHA
    res = subprocess.run(
        ['git', 'ls-files', 'reels/'],
        cwd=str(ROOT), capture_output=True, text=True, check=True,
    )
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def cmd_render(args: argparse.Namespace) -> int:
    jobs = resolve_targets(args.targets, args.skill)
    if not jobs:
        print('No renderable specs or reel projects found for the given target(s).')
        return 0

    rendered: list[Path] = []
    for skill, target, opts in jobs:
        print(f'\n=== Rendering [{skill}] -> {target} ===', flush=True)
        mode = args.mode
        snap = args.snap or opts.get('snap')
        voice = (None if args.voice in (None, 'auto') else args.voice) or opts.get('voice', 'keep')
        requested_aspect = (None if args.aspect in (None, 'auto') else args.aspect) or opts.get('aspect')
        if target.is_dir() and is_stick_figure_dir(target):
            rendered.extend(render_stick_figure(
                target, mode, snap, voice, args.workers,
                aspect=requested_aspect or '9:16',
                extra_env=opts.get('env'),
            ))
        elif skill in QUICK_SKILLS:
            rendered.extend(render_quick(
                skill, target, mode, snap,
                aspect=requested_aspect,
                voice=voice,
                extra_env=opts.get('env'),
            ))
        elif skill == 'stick-figure':
            rendered.extend(render_stick_figure(
                target, mode, snap, voice, args.workers,
                aspect=requested_aspect or '9:16',
                extra_env=opts.get('env'),
            ))
        elif skill in {'zach-d-films', 'zach-3d-films'}:
            rendered.extend(render_zach(
                target, mode, snap, voice,
                aspect=requested_aspect or '9:16',
                extra_env=opts.get('env'),
            ))
        elif skill == 'animated-shorts-kit':
            rendered.extend(render_animated_shorts(
                target, mode, snap, voice, args.workers,
                aspect=requested_aspect or '9:16',
                extra_env=opts.get('env'),
                opts=opts,
            ))
        else:
            raise ValueError(f'Unsupported skill: {skill}')

    if args.manifest_out:
        Path(args.manifest_out).write_text(
            '\n'.join(str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p) for p in rendered) + '\n',
            encoding='utf-8',
        )
    print('\n=== Rendered Outputs ===')
    for p in rendered:
        print(p)
    return 0


def cmd_check_voice(args: argparse.Namespace) -> int:
    jobs = resolve_targets(args.targets, args.skill)
    need = any(
        skill in ENGINE_SKILLS or ((target if target.is_dir() else target.parent) / 'script.json').is_file()
        for skill, target, _ in jobs
    )
    print('true' if need else 'false')
    return 0


def cmd_check_remotion(args: argparse.Namespace) -> int:
    jobs = resolve_targets(args.targets, args.skill)
    need = any(skill == 'animated-shorts-kit' for skill, _, _ in jobs)
    print('true' if need else 'false')
    return 0


def cmd_shard_info(args: argparse.Namespace) -> int:
    jobs = resolve_targets(args.targets, args.skill)
    use_shards = False
    shard_count = 1
    reel_rel = ''
    if len(jobs) == 1 and args.mode == 'video':
        folder, opts = jobs[0][1], jobs[0][2]
        req = int(opts.get('shards', 1) or 1)
        if req > 1 and folder.is_dir() and (is_stick_figure_dir(folder) or is_animated_shorts_dir(folder)):
            use_shards = True
            shard_count = req
            reel_rel = str(folder.relative_to(ROOT)) if folder.is_relative_to(ROOT) else str(folder)
    payload = {
        'use_shards': 'true' if use_shards else 'false',
        'shard_count': shard_count,
        'shards_json': json.dumps(list(range(shard_count)) if use_shards else []),
        'reel_rel': reel_rel,
    }
    if args.github_output:
        with open(args.github_output, 'a', encoding='utf-8') as f:
            for k, v in payload.items():
                f.write(f'{k}={v}\n')
    print(json.dumps(payload))
    return 0


def cmd_prepare_stick(args: argparse.Namespace) -> int:
    folder = (ROOT / args.target).resolve()
    manifest = load_manifest(folder) or {}
    if is_animated_shorts_dir(folder):
        voice = (None if args.voice in (None, 'auto') else args.voice) or manifest.get('voice', 'keep')
        aspect = (None if args.aspect in (None, 'auto') else args.aspect) or manifest.get('aspect', '9:16')
        prep_web, prep_audio = _remotion_prepare(folder, voice, aspect)
        print(f'Prepared Remotion bundles -> {prep_web}, {prep_audio}')
        return 0
    voice = (None if args.voice in (None, 'auto') else args.voice) or manifest.get('voice', 'keep')
    env = _stick_env(folder, 1, manifest)
    _stick_prepare_audio(folder, voice, env)
    prep_web, prep_audio = _stick_prep_bundle(folder)
    print(f'Prepared bundles -> {prep_web}, {prep_audio}')
    return 0


def cmd_render_shard(args: argparse.Namespace) -> int:
    folder = (ROOT / args.target).resolve()
    if is_animated_shorts_dir(folder):
        return _remotion_render_shard(folder, args.shard, args.shards, args.workers)
    _stick_restore_prep(folder)
    manifest = load_manifest(folder) or {}
    workers = max(1, args.workers)
    env = _stick_env(folder, workers, manifest)
    total_shots = _stick_shot_count(folder)
    shard_ids = [i for i in range(total_shots) if i % args.shards == args.shard]
    if not shard_ids:
        print(f'Shard {args.shard}/{args.shards}: no shots assigned.')
        return 0
    seg_dir = folder / 'seg'
    seg_dir.mkdir(parents=True, exist_ok=True)
    buckets = [b for b in (shard_ids[w::workers] for w in range(workers)) if b]
    engine_render = SKILLS / 'stick-figure' / 'engine' / 'tools' / 'render.js'
    full_env = os.environ.copy()
    full_env.setdefault('ONNXRUNTIME_NODE_INSTALL_CUDA', 'skip')
    full_env.update(env)
    procs = []
    for wi, ids in enumerate(buckets):
        ids_csv = ','.join(str(x) for x in ids)
        log_path = seg_dir / f'log_s{args.shard}_w{wi}.txt'
        print(f'+ [shard {args.shard} w{wi}] node {engine_render} segments {ids_csv}', flush=True)
        log_f = open(log_path, 'w', encoding='utf-8')
        p = subprocess.Popen(
            ['node', str(engine_render), 'segments', ids_csv],
            cwd=str(folder), env=full_env, stdout=log_f, stderr=subprocess.STDOUT,
        )
        procs.append((p, log_f, log_path))
    failed = False
    for p, log_f, log_path in procs:
        rc = p.wait()
        log_f.close()
        if rc != 0:
            failed = True
            print(f'=== Worker failed ({log_path.name}, exit {rc}) ===')
            print(log_path.read_text(encoding='utf-8', errors='replace')[-2000:])
    if failed:
        raise RuntimeError(f'Shard {args.shard}/{args.shards} had failed worker(s)')
    print(f'Shard {args.shard}/{args.shards}: rendered {len(shard_ids)}/{total_shots} shots.')
    return 0


def cmd_assemble_stick(args: argparse.Namespace) -> int:
    folder = (ROOT / args.target).resolve()
    manifest = load_manifest(folder) or {}
    aspect = (None if args.aspect in (None, 'auto') else args.aspect) or manifest.get('aspect', '9:16')
    if is_animated_shorts_dir(folder):
        shard_count = int(args.shards or manifest.get('shards') or 1)
        rendered = _remotion_assemble(folder, shard_count, aspect)
        if args.manifest_out:
            Path(args.manifest_out).write_text(
                '\n'.join(str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p) for p in rendered) + '\n',
                encoding='utf-8',
            )
        print('\n=== Assembled Remotion Outputs ===')
        for p in rendered:
            print(p)
        return 0
    _stick_restore_prep(folder)
    total_shots = _stick_shot_count(folder)
    seg_dir = folder / 'seg'
    segs: list[Path] = []
    missing: list[int] = []
    for i in range(total_shots):
        p = seg_dir / f'shot_{i:04d}.mp4'
        if p.is_file():
            segs.append(p)
        else:
            missing.append(i)
    if missing:
        raise FileNotFoundError(f'Missing {len(missing)} shot segments: {missing[:10]}')

    list_file = seg_dir / 'list.txt'
    list_file.write_text(''.join(f"file '{p.resolve()}'\n" for p in segs), encoding='utf-8')
    silent = folder / 'silent.mp4'
    run_cmd(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list_file, '-c', 'copy', silent], cwd=folder)

    audio_mix = folder / 'audio' / 'mix.flac'
    if not audio_mix.is_file():
        audio_mix = folder / 'audio' / 'mix.wav'

    out_mp4 = folder / f'{folder.name}.mp4'
    part_mp4 = folder / f'{folder.name}.part.mp4'
    run_cmd([
        'ffmpeg', '-v', 'error', '-y',
        '-i', silent, '-i', audio_mix,
        '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
        '-af', 'alimiter=limit=0.8:attack=2:release=60,loudnorm=I=-14:TP=-1.5:LRA=9',
        '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart',
        part_mp4,
    ], cwd=folder)
    part_mp4.replace(out_mp4)
    silent.unlink(missing_ok=True)
    for dname in ('prep', 'prep-web', 'prep-audio'):
        d = folder / dname
        if d.exists():
            shutil.rmtree(d)

    rendered = _finalize_stick_mp4(folder, out_mp4, aspect)
    if args.manifest_out:
        Path(args.manifest_out).write_text(
            '\n'.join(str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p) for p in rendered) + '\n',
            encoding='utf-8',
        )
    print('\n=== Assembled Outputs ===')
    for p in rendered:
        print(p)
    return 0


def cmd_discover(args: argparse.Namespace) -> int:
    files = git_changed_files(args.base, args.head)
    jobs = resolve_targets(files, 'auto')
    for skill, path, _ in jobs:
        rel = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
        print(f'{skill}:{rel}')
    return 0


def cmd_smoke(args: argparse.Namespace) -> int:
    out_dir = (ROOT / args.out_dir).resolve()
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    # 1. Smoke test 2D quick skill (graph)
    graph_spec = out_dir / 'smoke.graph.json'
    graph_spec.write_text(json.dumps({
        'label': 'X SUPREME Render Check',
        'values': [1, 3, 7, 15, 32, 64, 100],
        'labels': ['D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7'],
        'final': 100000,
        'dark': True,
    }, indent=2), encoding='utf-8')
    outputs = render_quick('graph', graph_spec, 'video', None)

    # 2. Smoke test 3D WebGL quick skill (breakdown) if requested
    if args.include_3d:
        bd_spec = out_dir / 'smoke.breakdown.json'
        bd_spec.write_text(json.dumps({
            'title': 'X SUPREME',
            'subtitle': 'WebGL CI Test',
            'accent': '#F08A5D',
        }, indent=2), encoding='utf-8')
        outputs.extend(render_quick('breakdown', bd_spec, 'video', None))

    # Clean intermediate .work directory before artifact upload
    work = out_dir / '.work'
    if work.exists():
        shutil.rmtree(work)

    print('\n=== Smoke Test Passed ===')
    for p in outputs:
        print(f'  {p} ({p.stat().st_size} bytes)')
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description='X SUPREME Animation Studio render dispatcher')
    sub = p.add_subparsers(dest='cmd', required=True)

    r = sub.add_parser('render', help='Render one or more spec files or reel folders')
    r.add_argument('targets', nargs='+', help='Spec JSON path(s) or reel folder path(s)')
    r.add_argument('--skill', default='auto', choices=['auto', *sorted(ALL_SKILLS)])
    r.add_argument('--mode', default='video', choices=['video', 'stills'])
    r.add_argument('--aspect', default='auto', choices=['auto', '9:16', '16:9'], help='Output aspect ratio (default auto reads spec/reel.json, else 9:16)')
    r.add_argument('--snap', default=None, help='Comma-separated timestamps for stills/--snap')
    r.add_argument('--voice', default=None, help='Voice option for stick-figure/zach-d-films (keep|kokoro|elevenlabs|path)')
    r.add_argument('--workers', type=int, default=4, help='Parallel render workers for stick-figure')
    r.add_argument('--manifest-out', default=None, help='Write newline-separated output paths to file')
    r.set_defaults(func=cmd_render)

    cv = sub.add_parser('check-voice', help='Print true if any target requires voice/alignment models')
    cv.add_argument('targets', nargs='+')
    cv.add_argument('--skill', default='auto')
    cv.set_defaults(func=cmd_check_voice)

    cr = sub.add_parser('check-remotion', help='Print true if any target uses animated-shorts-kit Remotion engine')
    cr.add_argument('targets', nargs='+')
    cr.add_argument('--skill', default='auto')
    cr.set_defaults(func=cmd_check_remotion)

    si = sub.add_parser('shard-info', help='Inspect target manifest for distributed shard rendering')
    si.add_argument('targets', nargs='+')
    si.add_argument('--skill', default='auto')
    si.add_argument('--mode', default='video')
    si.add_argument('--github-output', default=None)
    si.set_defaults(func=cmd_shard_info)

    ps = sub.add_parser('prepare-stick', help='Generate VO and mixed audio bundle for sharded rendering')
    ps.add_argument('target')
    ps.add_argument('--voice', default='auto')
    ps.add_argument('--aspect', default='auto')
    ps.set_defaults(func=cmd_prepare_stick)

    rs = sub.add_parser('render-shard', help='Render one shard slice of shots or Remotion frames')
    rs.add_argument('target')
    rs.add_argument('--shard', type=int, required=True)
    rs.add_argument('--shards', type=int, required=True)
    rs.add_argument('--workers', type=int, default=4)
    rs.set_defaults(func=cmd_render_shard)

    asmb = sub.add_parser('assemble-stick', help='Concatenate rendered shards, mux audio, and generate sheet')
    asmb.add_argument('target')
    asmb.add_argument('--aspect', default='auto', choices=['auto', '9:16', '16:9'])
    asmb.add_argument('--shards', type=int, default=None)
    asmb.add_argument('--manifest-out', default=None)
    asmb.set_defaults(func=cmd_assemble_stick)

    d = sub.add_parser('discover', help='List renderable targets changed between two git refs')
    d.add_argument('--base', default='HEAD~1')
    d.add_argument('--head', default='HEAD')
    d.set_defaults(func=cmd_discover)

    s = sub.add_parser('smoke', help='Run a full CI smoke render (2D + optional 3D WebGL)')
    s.add_argument('--out-dir', default='build-artifacts/smoke')
    s.add_argument('--include-3d', action='store_true')
    s.set_defaults(func=cmd_smoke)

    return p


if __name__ == '__main__':
    parser = build_parser()
    ns = parser.parse_args()
    sys.exit(ns.func(ns))
