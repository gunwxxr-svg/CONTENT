#!/usr/bin/env python3
"""Universal Hindi/Multilingual + Expressive Voiceover driver for animated-shorts-kit.

Reads <story_dir>/script.json (supporting both rich object-per-line delivery from v2 kit
OR plain list of strings), synthesizes voiceover using:
  - fish (Fish Audio s3-pro-free -> s3-pro via FISH_API_KEY + optional voices.json)
  - edge (Microsoft Edge Neural, default hi-IN-MadhurNeural / quote hi-IN-SwaraNeural)
  - gtts / kokoro fallback
Extracts true word timings (Edge WordBoundary OR faster-whisper 'base'/'small'), writes:
  - <code_dir>/public/<story_id>/voice.wav   (48 kHz mono loudnormed -14 LUFS)
  - <code_dir>/data/<story_id>/lines.json
  - <code_dir>/data/<story_id>/words.json
  - <code_dir>/data/<story_id>/words.txt

Usage:
  python3 tools/voice_multilang.py <story_id> [--voice edge|fish|edge:VOICE]
"""
from __future__ import annotations

import argparse
import asyncio
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
KIT_CODE = Path(__file__).resolve().parent.parent
TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
from fish_voices import resolve_fish_models  # noqa: E402

DEFAULT_EDGE_VOICE = 'hi-IN-MadhurNeural'
DEFAULT_EDGE_QUOTE_VOICE = 'hi-IN-SwaraNeural'
DEFAULT_FISH_REF = os.environ.get('FISH_REFERENCE_ID', '015e4f0be89c4c7b834ac30876597fc0')


def norm_tok(w: str) -> str:
    return re.sub(r'[^\w\u0900-\u097f]', '', w.lower())


def ffmpeg_load_48k(path: Path, tempo: float = 1.0, pitch_st: float = 0.0) -> np.ndarray:
    filters: list[str] = []
    if abs(pitch_st) > 0.05:
        q = 2.0 ** (pitch_st / 12.0)
        sr_new = int(round(SR * q))
        filters.append(f'asetrate={sr_new},aresample={SR}')
        tempo = tempo / q
    # ffmpeg atempo supports [0.5, 2.0] cleanly per stage
    rem = tempo
    while rem > 1.95:
        filters.append('atempo=1.95')
        rem /= 1.95
    while rem < 0.52:
        filters.append('atempo=0.52')
        rem /= 0.52
    if abs(rem - 1.0) > 1e-3:
        filters.append(f'atempo={rem:.3f}')
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', str(path)]
    if filters:
        cmd.extend(['-af', ','.join(filters)])
    cmd.extend(['-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'])
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def trim_audio(x: np.ndarray, thr: float = 0.008) -> tuple[np.ndarray, float]:
    if len(x) == 0:
        return x, 0.0
    m = np.abs(x).max()
    if m < 1e-6:
        return x, 0.0
    idx = np.where(np.abs(x) > thr * m)[0]
    if not len(idx):
        return x, 0.0
    i0 = max(0, int(idx[0]) - int(0.02 * SR))
    i1 = min(len(x), int(idx[-1]) + int(0.04 * SR))
    return x[i0:i1], i0 / SR


def synth_breath(n: int, rng: np.random.Generator) -> np.ndarray:
    e = np.sin(np.linspace(0, np.pi, n)) ** 1.4
    n0 = signal.lfilter(*signal.butter(2, 1200 / (SR / 2), 'high'), rng.standard_normal(n))
    n0 = signal.lfilter(*signal.butter(2, 4200 / (SR / 2), 'low'), n0)
    return n0 / (np.abs(n0).max() + 1e-9) * e * 0.022


def add_room(y: np.ndarray, mix: float) -> np.ndarray:
    if mix <= 0:
        return y
    d = np.zeros(int(0.075 * SR))
    for t_ms, g in [(11, 0.42), (19, 0.30), (29, 0.22), (43, 0.14), (61, 0.08)]:
        d[int(t_ms * SR / 1000)] = g
    rv = signal.lfilter(*signal.butter(2, 3200 / (SR / 2), 'low'), signal.fftconvolve(y, d)[:len(y)])
    return y + mix * rv


async def _edge_one(text: str, out_mp3: Path, voice: str, rate_str: str) -> list[dict]:
    import edge_tts
    comm = edge_tts.Communicate(text, voice=voice, rate=rate_str, boundary='WordBoundary')
    bounds: list[dict] = []
    with open(out_mp3, 'wb') as f:
        async for ch in comm.stream():
            t = ch.get('type')
            if t == 'audio':
                f.write(ch['data'])
            elif t == 'WordBoundary':
                s = ch['offset'] / 10_000_000.0
                d = ch['duration'] / 10_000_000.0
                bounds.append({'w': ch['text'], 's': s, 'e': s + d})
    return bounds


_DEAD_FISH_MODELS: set[str] = set()


def _fish_one(text: str, ref_id: str, out_mp3: Path, api_key: str, model: str) -> None:
    body: dict[str, str] = {'text': text, 'format': 'mp3'}
    if ref_id and ref_id.strip().lower() not in ('default', 'none', 'auto'):
        body['reference_id'] = ref_id.strip()
    payload = json.dumps(body).encode('utf-8')
    req = urllib.request.Request(
        'https://api.fish.audio/v1/tts',
        data=payload,
        method='POST',
        headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json', 'model': model},
    )
    with urllib.request.urlopen(req, timeout=18) as resp:
        data = resp.read()
    if len(data) < 512:
        raise RuntimeError(f'fish.audio tiny response ({len(data)}B)')
    out_mp3.write_bytes(data)


def _gtts_one(text: str, out_mp3: Path, lang: str = 'hi') -> None:
    from gtts import gTTS
    gTTS(text=text, lang=lang, tld='co.in' if lang == 'hi' else 'com', slow=False).save(str(out_mp3))


def align_words(tokens: list[str], bounds: list[dict], trim_s: float, line_start: float, line_dur: float) -> list[dict]:
    if not tokens:
        return []
    if len(bounds) < max(2, len(tokens) // 4):
        wts = [max(2, len(norm_tok(w)) + (3 if w.endswith(('।', '.', '?', '!', ',')) else 0)) for w in tokens]
        tot = sum(wts) or 1
        cur = line_start
        res = []
        for w, wt in zip(tokens, wts):
            wd = line_dur * wt / tot
            res.append({'w': w, 's': round(cur, 3), 'e': round(min(line_start + line_dur, cur + wd * 0.92), 3)})
            cur += wd
        return res

    shifted = []
    for b in bounds:
        s = max(0.0, b['s'] - trim_s)
        e = max(s + 0.05, b['e'] - trim_s)
        shifted.append([b['w'], line_start + min(s, line_dur), line_start + min(e, line_dur)])

    A = [norm_tok(x[0]) for x in shifted]
    S = [norm_tok(w) for w in tokens]
    sm = difflib.SequenceMatcher(a=S, b=A, autojunk=False)
    starts: list[float | None] = [None] * len(tokens)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            starts[blk.a + k] = shifted[blk.b + k][1]

    matched = sum(1 for x in starts if x is not None)
    if matched < max(2, len(tokens) // 3) and len(shifted) >= 2:
        for i in range(len(tokens)):
            if starts[i] is None:
                bi = min(len(shifted) - 1, round(i * (len(shifted) - 1) / max(1, len(tokens) - 1)))
                starts[i] = shifted[bi][1]

    for i in range(len(tokens)):
        if starts[i] is None:
            lo = next((j for j in range(i - 1, -1, -1) if starts[j] is not None), None)
            hi = next((j for j in range(i + 1, len(tokens)) if starts[j] is not None), None)
            if lo is not None and hi is not None:
                starts[i] = starts[lo] + (starts[hi] - starts[lo]) * (i - lo) / (hi - lo)
            elif lo is not None:
                step = max(0.12, (line_start + line_dur - starts[lo]) / max(1, len(tokens) - lo))
                starts[i] = starts[lo] + step
            else:
                starts[i] = line_start

    out = []
    line_end = line_start + line_dur
    for i, w in enumerate(tokens):
        s = starts[i] if starts[i] is not None else line_start
        e = starts[i + 1] if i + 1 < len(tokens) and starts[i + 1] is not None else line_end
        out.append({'w': w, 's': round(s, 3), 'e': round(min(max(e, s + 0.08), s + 1.2), 3)})
    return out


def whisper_bounds(model, samples_48k: np.ndarray, lang: str = 'hi') -> list[dict]:
    if model is None or len(samples_48k) == 0:
        return []
    try:
        n16 = max(1, int(round(len(samples_48k) * 16000 / SR)))
        a16 = np.interp(np.linspace(0.0, len(samples_48k) - 1, n16), np.arange(len(samples_48k)), samples_48k).astype(np.float32)
        segs, _ = model.transcribe(a16, language=lang, word_timestamps=True, vad_filter=False)
        return [{'w': w.word.strip(), 's': float(w.start), 'e': float(w.end)} for s in segs for w in (s.words or []) if w.word.strip()]
    except Exception as exc:
        print(f'note: whisper failed ({exc}); using weighted word timings', flush=True)
        return []


def synth_segment(
    spoken: str,
    idx: int,
    part_idx: int,
    backend: str,
    edge_voice: str,
    fish_ref: str,
    fish_tag: str,
    speed: float,
    pitch: float,
    lang: str,
    tmp_dir: Path,
    api_key: str,
    fish_model: str | None = None,
) -> tuple[str, np.ndarray, float, list[dict]]:
    mp3 = tmp_dir / f'seg_{idx:02d}_{part_idx:02d}.mp3'

    # 1. Fish Audio FREE tier first (when requested and key available)
    if backend == 'fish' and api_key:
        tagged = f'{fish_tag} {spoken}'.strip() if fish_tag else spoken
        models = resolve_fish_models(fish_model)
        for mod in models:
            if mod in _DEAD_FISH_MODELS:
                continue
            for att in range(2):
                try:
                    if att > 0:
                        time.sleep(0.4 * att)
                    _fish_one(tagged, fish_ref, mp3, api_key, mod)
                    x = ffmpeg_load_48k(mp3, tempo=speed, pitch_st=pitch)
                    x, tr = trim_audio(x)
                    return f'fish:{mod}', x, tr, []
                except urllib.error.HTTPError as exc:
                    print(f'note: seg {idx}.{part_idx} fish({mod}) HTTP {exc.code}', flush=True)
                    if exc.code in (401, 402, 403, 404):
                        _DEAD_FISH_MODELS.add(mod)
                        break
                except Exception as exc:
                    print(f'note: seg {idx}.{part_idx} fish({mod}) err: {exc}', flush=True)
                    if 'timed out' in str(exc).lower():
                        _DEAD_FISH_MODELS.add(mod)
                        print(f'note: skipping slow/unresponsive fish model {mod} for rest of run', flush=True)
                        break

    # 2. Edge Neural TTS (rich Indian Hindi voices + native WordBoundary)
    if backend in ('fish', 'edge', 'auto'):
        # Apply speed cleanly in Edge SSML rate percentage
        pct = int(round((speed - 1.0) * 100))
        rate_str = f'{pct:+d}%'
        for att in range(3):
            try:
                bounds = asyncio.run(_edge_one(spoken, mp3, edge_voice, rate_str))
                x = ffmpeg_load_48k(mp3, tempo=1.0, pitch_st=pitch)
                x, tr = trim_audio(x)
                # scale bound timestamps to trimmed segment
                return f'edge:{edge_voice}', x, tr, bounds
            except Exception as exc:
                print(f'note: seg {idx}.{part_idx} edge err: {exc}', flush=True)
                time.sleep(0.35 * (att + 1))

    # 3. gTTS final safety fallback
    _gtts_one(spoken, mp3, lang=lang)
    x = ffmpeg_load_48k(mp3, tempo=speed, pitch_st=pitch)
    x, tr = trim_audio(x)
    return 'gtts', x, tr, []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('story_id')
    ap.add_argument('--voice', default='edge')
    args = ap.parse_args()

    story_dir = KIT_CODE / 'src' / 'videos' / args.story_id
    cfg = json.loads((story_dir / 'script.json').read_text(encoding='utf-8'))
    raw_lines = cfg['lines'] if isinstance(cfg, dict) else cfg
    lang = cfg.get('lang', 'hi') if isinstance(cfg, dict) else 'hi'
    base_speed = float(cfg.get('speed', 1.14)) if isinstance(cfg, dict) else 1.14
    lead = float(cfg.get('lead', 0.25)) if isinstance(cfg, dict) else 0.25
    outro = float(cfg.get('outro', 0.55)) if isinstance(cfg, dict) else 0.55
    default_gap = float(cfg.get('gap', 0.16)) if isinstance(cfg, dict) else 0.16
    room_mix = float(cfg.get('room', 0.08)) if isinstance(cfg, dict) else 0.08
    vary = float(cfg.get('vary', 0.02)) if isinstance(cfg, dict) else 0.02

    voice_arg = args.voice
    explicit_edge_voice = None
    explicit_fish_ref = None
    if voice_arg.startswith('edge:'):
        backend = 'edge'
        explicit_edge_voice = voice_arg.split(':', 1)[1]
    elif voice_arg.startswith('fish:'):
        backend = 'fish'
        explicit_fish_ref = voice_arg.split(':', 1)[1]
    elif voice_arg in ('fish', 'edge', 'auto'):
        backend = voice_arg
    else:
        backend = 'edge'

    lang_default_edge = 'en-US-AndrewNeural' if lang == 'en' else DEFAULT_EDGE_VOICE
    base_edge_voice = explicit_edge_voice or (cfg.get('edge_voice', lang_default_edge) if isinstance(cfg, dict) else lang_default_edge)
    default_fref = '' if lang == 'en' else DEFAULT_FISH_REF
    base_fish_ref = explicit_fish_ref or (cfg.get('fish_ref', default_fref) if isinstance(cfg, dict) else default_fref)
    voices_map = (cfg.get('voices') or {}) if isinstance(cfg, dict) else {}
    base_fish_model = cfg.get('fish_model', os.environ.get('FISH_MODEL', 's3-pro-free')) if isinstance(cfg, dict) else os.environ.get('FISH_MODEL', 's3-pro-free')
    from fish_voices import load_api_key
    api_key = load_api_key()

    pub_dir = KIT_CODE / 'public' / args.story_id
    data_dir = KIT_CODE / 'data' / args.story_id
    tmp_dir = data_dir / '_tmp_vo'
    pub_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    whisper_model = None
    rng = np.random.default_rng(17)
    chunks: list[np.ndarray] = [np.zeros(int(lead * SR), dtype=np.float64)]
    t_cursor = len(chunks[0]) / SR
    line_meta: list[dict] = []
    all_words: list[dict] = []

    for li, item in enumerate(raw_lines):
        ln = {'text': item} if isinstance(item, str) else dict(item)
        text = ln['text'].strip()
        line_sp = float(ln.get('speed', base_speed)) * (1.0 + vary * rng.uniform(-1.0, 1.0))
        line_pitch = float(ln.get('pitch', 0.0))
        line_gain = float(ln.get('gain', 1.0))
        pre_s = float(ln.get('pre', 0.0))
        gap_s = float(ln.get('gap', default_gap))
        ev = ln.get('edge_voice', base_edge_voice)
        spk = ln.get('speaker')
        fref = ln.get('fish_ref') or (voices_map.get(spk) if spk else None) or base_fish_ref
        fmod = ln.get('fish_model', base_fish_model)
        ftag = ln.get('tag', '')

        pre_buf = np.zeros(int(pre_s * SR), dtype=np.float64)
        if ln.get('breath') and len(chunks[-1]) + len(pre_buf) > int(0.18 * SR):
            nb = int(min(0.30, (len(chunks[-1]) + len(pre_buf)) / SR - 0.08) * SR)
            if nb > int(0.12 * SR):
                comb = np.concatenate([chunks[-1], pre_buf])
                off = len(comb) - nb - int(0.05 * SR)
                comb[off:off + nb] += synth_breath(nb, rng)
                k0 = len(chunks[-1])
                chunks[-1], pre_buf = comb[:k0], comb[k0:]
        chunks.append(pre_buf)
        t_cursor += len(pre_buf) / SR

        parts = ln.get('parts')
        if parts:
            seg_bufs: list[np.ndarray] = []
            seg_bounds: list[dict] = []
            used_backend = ''
            part_t = 0.0
            for pi, pr in enumerate(parts):
                p_say = pr.get('say', '')
                p_sp = float(pr.get('speed', line_sp))
                p_pt = float(pr.get('pitch', line_pitch))
                p_gn = float(pr.get('gain', line_gain))
                p_pause = float(pr.get('pause', 0.08))
                p_ev = pr.get('edge_voice', ev)
                p_spk = pr.get('speaker')
                p_fref = pr.get('fish_ref') or (voices_map.get(p_spk) if p_spk else None) or fref
                p_fmod = pr.get('fish_model', fmod)
                p_ftag = pr.get('tag', ftag)
                used_backend, sx, tr, bnd = synth_segment(
                    p_say, li, pi, backend, p_ev, p_fref, p_ftag, p_sp, p_pt, lang, tmp_dir, api_key, p_fmod
                )
                sx = sx * p_gn
                for b in bnd:
                    s_adj = max(0.0, b['s'] - tr)
                    e_adj = max(s_adj + 0.04, b['e'] - tr)
                    seg_bounds.append({'w': b['w'], 's': part_t + s_adj, 'e': part_t + e_adj})
                seg_bufs.append(sx)
                part_t += len(sx) / SR
                if pi + 1 < len(parts) and p_pause > 0:
                    pz = np.zeros(int(p_pause * SR), dtype=np.float64)
                    seg_bufs.append(pz)
                    part_t += len(pz) / SR
            line_wav = np.concatenate(seg_bufs)
            trim_offset = 0.0
            bounds = seg_bounds
        else:
            spoken = ln.get('say', text)
            used_backend, line_wav, trim_offset, bounds = synth_segment(
                spoken, li, 0, backend, ev, fref, ftag, line_sp, line_pitch, lang, tmp_dir, api_key, fmod
            )
            line_wav = line_wav * line_gain

        line_dur = len(line_wav) / SR
        if not bounds:
            if whisper_model is None:
                try:
                    from faster_whisper import WhisperModel
                    wdir = KIT_CODE.parent.parent.parent / 'kit' / 'models' / 'whisper'
                    wdir.mkdir(parents=True, exist_ok=True)
                    whisper_model = WhisperModel(os.environ.get('WHISPER_MODEL', 'base'), device='cpu', compute_type='int8', cpu_threads=4, download_root=str(wdir))
                except Exception as exc:
                    print(f'note: whisper init skipped ({exc})', flush=True)
                    whisper_model = False
            if whisper_model:
                bounds = whisper_bounds(whisper_model, line_wav, lang=lang)
                trim_offset = 0.0

        clean_disp = re.sub(r'\[[^\]]*\]\s*', '', text).strip()
        disp_tokens = clean_disp.split()
        lwords = align_words(disp_tokens, bounds, trim_offset, t_cursor, line_dur)
        for w in lwords:
            w['line'] = li
            all_words.append(w)

        gap_buf = np.zeros(int(gap_s * SR), dtype=np.float64)
        chunks.extend([line_wav, gap_buf])
        line_meta.append({
            'i': li, 'text': text, 'start': round(t_cursor, 3),
            'dur': round(line_dur, 3), 'end': round(t_cursor + line_dur + gap_s, 3),
            'backend': used_backend,
        })
        print(f'  [{li:02d}] {t_cursor:5.2f}s -> {t_cursor+line_dur:5.2f}s ({used_backend}) {text}', flush=True)
        t_cursor += line_dur + gap_s

    chunks.append(np.zeros(int(outro * SR), dtype=np.float64))
    y = add_room(np.concatenate(chunks), room_mix)
    raw_wav = tmp_dir / 'voice_raw.wav'
    out_wav = pub_dir / 'voice.wav'
    y_norm = y / max(1e-9, float(np.abs(y).max())) * 0.89
    wavfile.write(raw_wav, SR, (y_norm * 32767).astype(np.int16))
    subprocess.run([
        'ffmpeg', '-v', 'error', '-y', '-i', str(raw_wav),
        '-af', 'loudnorm=I=-14:TP=-1.5:LRA=8',
        '-ac', '1', '-ar', str(SR), str(out_wav),
    ], check=True)
    shutil.rmtree(tmp_dir, ignore_errors=True)

    dur = len(y) / SR
    (data_dir / 'lines.json').write_text(json.dumps({'duration': round(dur, 3), 'lines': line_meta}, indent=1, ensure_ascii=False), encoding='utf-8')
    (data_dir / 'words.json').write_text(json.dumps(all_words, indent=1, ensure_ascii=False), encoding='utf-8')
    (data_dir / 'words.txt').write_text('\n'.join(f"{w['s']:7.2f} {w['e']:7.2f}  L{w['line']:<2d} {w['w']}" for w in all_words), encoding='utf-8')
    print(f'VOICE READY: {out_wav} ({dur:.2f}s, {len(all_words)} words)', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
