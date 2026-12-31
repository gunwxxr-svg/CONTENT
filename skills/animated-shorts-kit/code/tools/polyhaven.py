#!/usr/bin/env python3
"""Poly Haven (CC0) sizes + safe cached download.

Usage:
  python -I tools/polyhaven.py tex aerial_sand clay_plaster model ceramic_pot   -> sizes only
  python -I tools/polyhaven.py --get tex ... model ...                          -> download to assets/polyhaven
  python -I tools/polyhaven.py --get --json reels/my-reel/polyhaven.json        -> CI auto-loader mode

Safety caps: skips assets > --max-asset-mb (default 8.0) or total > --max-total-mb (default 25.0).
Already-downloaded files in assets/polyhaven are reused without re-downloading.
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

HEADERS = {'User-Agent': 'xcraft-shorts-studio/2.0'}


def fetch(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def main() -> int:
    argv = sys.argv[1:]
    dl = '--get' in argv
    max_asset_mb = 8.0
    max_total_mb = 25.0
    out_dir = Path('assets/polyhaven')
    items: list[tuple[str, str]] = []

    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--get':
            i += 1
        elif a == '--json' and i + 1 < len(argv):
            cfg = json.loads(Path(argv[i + 1]).read_text(encoding='utf-8'))
            for x in cfg.get('tex', []):
                items.append(('tex', str(x)))
            for x in cfg.get('model', []):
                items.append(('model', str(x)))
            i += 2
        elif a == '--out' and i + 1 < len(argv):
            out_dir = Path(argv[i + 1])
            i += 2
        elif a == '--max-asset-mb' and i + 1 < len(argv):
            max_asset_mb = float(argv[i + 1])
            i += 2
        elif a == '--max-total-mb' and i + 1 < len(argv):
            max_total_mb = float(argv[i + 1])
            i += 2
        elif a in ('tex', 'model'):
            kind = a
            i += 1
            while i < len(argv) and argv[i] not in ('tex', 'model') and not argv[i].startswith('--'):
                items.append((kind, argv[i]))
                i += 1
        else:
            i += 1

    if not items:
        print('No Poly Haven assets requested.')
        return 0

    tot = 0
    for kind, asset_id in items:
        if not asset_id or '..' in asset_id or '/' in asset_id:
            print(f'SKIP invalid id: {asset_id!r}')
            continue
        try:
            f = json.loads(fetch(f'https://api.polyhaven.com/files/{asset_id}'))
            if kind == 'tex':
                files = [
                    (f[m]['1k']['jpg'], out_dir / 'tex' / f'{asset_id}_{n}.jpg')
                    for m, n in (('Diffuse', 'diff'), ('nor_gl', 'nor'))
                ]
            else:
                g = f['gltf']['1k']['gltf']
                d = out_dir / 'models' / asset_id
                files = [(g, d / f'{asset_id}.gltf')] + [
                    (v, d / r)
                    for r, v in g.get('include', {}).items()
                    if '..' not in r and not r.startswith('/')
                ]
            sz = sum(int(v.get('size', 0)) for v, _ in files)
            sz_mb = sz / 1e6
            if sz_mb > max_asset_mb:
                print(f'SKIP  {kind:5s} {asset_id:28s} {sz_mb:6.2f} MB (> {max_asset_mb:.1f} MB cap)')
                continue
            if tot / 1e6 + sz_mb > max_total_mb:
                print(f'SKIP  {kind:5s} {asset_id:28s} {sz_mb:6.2f} MB (total cap {max_total_mb:.1f} MB)')
                continue
            tot += sz
            cached = all(p.is_file() and p.stat().st_size > 0 for _, p in files)
            tag = ' [cached]' if cached else ''
            print(f'{kind:5s} {asset_id:28s} {sz_mb:6.2f} MB{tag}')
            if dl and not cached:
                for v, p in files:
                    if p.is_file() and p.stat().st_size > 0:
                        continue
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(fetch(v['url']))
        except Exception as exc:
            print(f'WARN  {kind:5s} {asset_id:28s} failed: {exc}')

    print(f'TOTAL {tot / 1e6:.2f} MB' + (f'  (ready in {out_dir})' if dl else '  (sizes only)'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
