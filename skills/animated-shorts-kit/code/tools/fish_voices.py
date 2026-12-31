#!/usr/bin/env python3
"""Fish Audio Free-Tier Helper & Character Voice Lookup for X SUPREME Studio.

Features:
  - Enforces Fish Audio FREE fair-use models strictly by default:
      s3-pro-free -> s2.1-pro-free -> s2-pro-free
    Maps common aliases ('s3', 's3-pro', 's2.5', 's2.5-pro', 's2.1-pro', 's2-pro')
    to their free headers unless FISH_ALLOW_PAID=1 is explicitly set.
  - Search public or personal Fish Audio character voices (e.g. Oggy Hindi, cartoon,
    narrator) and retrieve exact reference_id values for script.json / voices.json.
  - Generate quick sample MP3 clips using free models to audition voices.
  - Also supports bootstrapping GitHub Secrets (`FISH_API_KEY`) cleanly from local
    X Craft Studio config without committing any secrets to git.

Usage:
  python3 tools/fish_voices.py --search "Oggy"
  python3 tools/fish_voices.py --self
  python3 tools/fish_voices.py --test <reference_id> "नमस्ते भाई!" --model s3-pro-free --out sample.mp3
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

FREE_MODEL_ORDER = ['s3-pro-free', 's2.1-pro-free']

FREE_ALIAS_MAP = {
    's3': ['s3-pro-free'],
    's3pro': ['s3-pro-free'],
    's3-pro': ['s3-pro-free'],
    's3-pro-free': ['s3-pro-free'],
    's2.5': ['s2.1-pro-free'],
    's2.5pro': ['s2.1-pro-free'],
    's2.5-pro': ['s2.1-pro-free'],
    's2.5-pro-free': ['s2.1-pro-free'],
    's2.1': ['s2.1-pro-free'],
    's2.1-pro': ['s2.1-pro-free'],
    's2.1-pro-free': ['s2.1-pro-free'],
    's2': ['s2.1-pro-free'],
    's2-pro': ['s2.1-pro-free'],
    's2-pro-free': ['s2.1-pro-free'],
}


def resolve_fish_models(requested: str | None = None, fallback: str | None = None) -> list[str]:
    """Return ordered list of Fish Audio API model headers, keeping FREE models first."""
    allow_paid = os.environ.get('FISH_ALLOW_PAID', '').strip() == '1'
    out: list[str] = []

    def add_token(tok: str | None) -> None:
        if not tok:
            return
        k = tok.strip().lower().replace(' ', '')
        if not allow_paid:
            cands = FREE_ALIAS_MAP.get(k)
            if not cands:
                cands = [k if k.endswith('-free') else f'{k}-free']
        else:
            cands = [tok.strip()]
        for c in cands:
            if c and c not in out:
                out.append(c)

    add_token(requested or os.environ.get('FISH_MODEL', 's3-pro-free'))
    add_token(fallback or os.environ.get('FISH_FALLBACK_MODEL'))
    for m in FREE_MODEL_ORDER:
        if m not in out:
            out.append(m)
    return out


def _find_studio_config() -> dict:
    cur = Path.cwd().resolve()
    candidates = [d / '.hardeep-studio.json' for d in (cur, *cur.parents)]
    candidates.append(Path(__file__).resolve().parents[4] / '.hardeep-studio.json')
    candidates.append(Path.home() / '.config' / 'hardeep-studio' / 'config.json')
    candidates.append(Path.home() / '.config' / 'xs-studio' / 'config.json')
    for cfg_path in candidates:
        if cfg_path.is_file():
            try:
                data = json.loads(cfg_path.read_text(encoding='utf-8'))
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
    return {}


def load_api_key(explicit: str | None = None) -> str:
    if explicit and explicit.strip():
        return explicit.strip()
    env_key = os.environ.get('FISH_API_KEY', '').strip()
    if env_key:
        return env_key
    cfg = _find_studio_config()
    if cfg.get('fish_api_key'):
        return str(cfg['fish_api_key']).strip()
    return ''


def search_models(
    query: str,
    api_key: str,
    self_only: bool = False,
    page_size: int = 12,
    sort_by: str = 'task_count',
) -> list[dict]:
    params = {
        'page_size': str(page_size),
        'page_number': '1',
        'sort_by': sort_by,
    }
    if query:
        params['title'] = query
    if self_only:
        params['self'] = 'true'
    url = 'https://api.fish.audio/model?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(
        url,
        method='GET',
        headers={
            'Authorization': f'Bearer {api_key}',
            'Accept': 'application/json',
            'User-Agent': 'x-supreme-studio',
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    return data.get('items', data if isinstance(data, list) else [])


def synthesize_sample(text: str, ref_id: str, out_mp3: Path, api_key: str, model: str | None = None) -> str:
    models = resolve_fish_models(model)
    last_err: Exception | None = None
    for mod in models:
        body: dict[str, str] = {'text': text, 'format': 'mp3'}
        if ref_id and ref_id.strip().lower() not in ('default', 'none', 'auto'):
            body['reference_id'] = ref_id.strip()
        payload = json.dumps(body).encode('utf-8')
        req = urllib.request.Request(
            'https://api.fish.audio/v1/tts',
            data=payload,
            method='POST',
            headers={
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json',
                'model': mod,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=35) as resp:
                data = resp.read()
            if len(data) < 512:
                raise RuntimeError(f'tiny response ({len(data)} bytes)')
            out_mp3.parent.mkdir(parents=True, exist_ok=True)
            out_mp3.write_bytes(data)
            return mod
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f'All Fish free models failed ({models}): {last_err}')


def _seal_secret(pub_key_b64: str, secret_value: str) -> str:
    raw_msg = secret_value.encode('utf-8')
    try:
        from nacl import encoding, public
        pub_key = public.PublicKey(pub_key_b64.encode('utf-8'), encoding.Base64Encoder())
        return base64.b64encode(public.SealedBox(pub_key).encrypt(raw_msg)).decode('utf-8')
    except ImportError:
        import ctypes, ctypes.util
        lib_name = ctypes.util.find_library('sodium')
        if not lib_name:
            raise RuntimeError('Neither pynacl nor libsodium shared library is available; run `pip install pynacl`.')
        sod = ctypes.CDLL(lib_name)
        sod.sodium_init()
        pk = base64.b64decode(pub_key_b64)
        out = ctypes.create_string_buffer(len(raw_msg) + 48)
        rc = sod.crypto_box_seal(out, raw_msg, ctypes.c_ulonglong(len(raw_msg)), pk)
        if rc != 0:
            raise RuntimeError(f'crypto_box_seal failed with code {rc}')
        return base64.b64encode(out.raw).decode('utf-8')


def upload_github_secret(repo_slug: str, gh_token: str, secret_name: str, secret_value: str) -> None:
    """Encrypt & upload a GitHub Actions Repository Secret via PyNaCl or libsodium."""
    headers = {
        'Authorization': f'Bearer {gh_token}',
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'x-supreme-studio',
    }
    pk_req = urllib.request.Request(f'https://api.github.com/repos/{repo_slug}/actions/secrets/public-key', headers=headers)
    with urllib.request.urlopen(pk_req, timeout=20) as resp:
        pk = json.loads(resp.read().decode('utf-8'))

    encrypted = _seal_secret(pk['key'], secret_value)
    body = json.dumps({'encrypted_value': encrypted, 'key_id': pk['key_id']}).encode('utf-8')
    put_req = urllib.request.Request(
        f'https://api.github.com/repos/{repo_slug}/actions/secrets/{secret_name}',
        data=body,
        method='PUT',
        headers={**headers, 'Content-Type': 'application/json'},
    )
    with urllib.request.urlopen(put_req, timeout=20) as resp:
        if resp.status not in (201, 204):
            raise RuntimeError(f'GitHub secret upload returned status {resp.status}')


def main() -> int:
    ap = argparse.ArgumentParser(description='Fish Audio Free-Tier Search & Test CLI')
    ap.add_argument('--api-key', default=None, help='Fish Audio API key (or reads FISH_API_KEY / ~/.config/hardeep-studio/config.json)')
    ap.add_argument('--search', default=None, help='Search character/voice name (e.g. "Oggy Hindi", "Cartoon", "Narrator")')
    ap.add_argument('--self', action='store_true', help='List your own cloned voices on Fish Audio')
    ap.add_argument('--limit', type=int, default=10)
    ap.add_argument('--test', nargs=2, metavar=('REF_ID', 'TEXT'), help='Synthesize a quick sample MP3 using free tier')
    ap.add_argument('--model', default='s3-pro-free', help='Requested Fish model (mapped strictly to free header by default)')
    ap.add_argument('--out', default='fish_sample.mp3')
    ap.add_argument('--resolve-models', action='store_true', help='Print resolved free-only model fallback order and exit')
    args = ap.parse_args()

    if args.resolve_models:
        print(json.dumps(resolve_fish_models(args.model)))
        return 0

    key = load_api_key(args.api_key)
    if not key:
        sys.exit('ERROR: FISH_API_KEY not found. Set env FISH_API_KEY or save in ~/.config/hardeep-studio/config.json')

    if args.search is not None or args.self:
        items = search_models(args.search or '', key, self_only=args.self, page_size=args.limit)
        if not items:
            print('No voices matched that query.')
            return 0
        for i, item in enumerate(items, 1):
            rid = item.get('_id') or item.get('id') or ''
            title = item.get('title', '').strip()
            langs = ','.join(item.get('languages') or []) or '-'
            uses = item.get('task_count', 0)
            print(f'{i:2d}. {title} | ref={rid} | langs={langs} | uses={uses}')
        return 0

    if args.test:
        ref_id, text = args.test
        used = synthesize_sample(text, ref_id, Path(args.out), key, model=args.model)
        print(f'Saved sample -> {args.out} (model={used}, ref={ref_id})')
        return 0

    ap.print_help()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
