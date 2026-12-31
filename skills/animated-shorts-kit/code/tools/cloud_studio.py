#!/usr/bin/env python3
"""Zero-dependency Cloud Studio & Character Demo CLI for Demon — X Craft Content Studio v2.

Works on any Phone or PC without local git clone, npm, or Chromium:
  - Reads local credentials from `.hardeep-studio.json` (never committed to git)
  - Searches & live-verifies Fish Audio Free voices (`s3-pro-free` / `s2.1-pro-free`)
  - Synthesizes quick character voice demo MP3s (`--demo`)
  - Pre-validates reel folders (`--check`) before pushing to avoid wasted CI runs
  - Atomically commits & pushes one reel folder per commit via GitHub REST API (`--publish`)
  - Watches parallel cloud runs and fetches ONLY lightweight `<1.5MB` contact sheets (`--watch`)
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from fish_voices import (  # noqa: E402
    _find_studio_config,
    load_api_key,
    resolve_fish_models,
    search_models,
    synthesize_sample,
)

SKIP_EXTS = {'.mp4', '.mp3', '.zip', '.pyc', '.part'}
SKIP_NAMES = {
    '.hardeep-studio.json', 'config.local.json', '.env', '.DS_Store',
    'silent.mp4', 'render-summary.md',
}
SKIP_DIRS = {'node_modules', '.work', 'seg', 'stills', 'prep', 'prep-web', 'prep-audio', '__pycache__', '.git', 'dist', 'out'}
_DEFAULT_WHO = {
    'goldman', 'woman', 'man', 'grandma', 'youngman', 'youngwoman',
    'shopper', 'shopper2', 'kid', 'magee', 'preacher', 'rancher',
    'cop', 'teen', 'judge', 'gamer', 'boss', 'george', 'georgepj',
    'george47', 'prof', 'anne',
}


def _load_valid_who() -> set[str]:
    cp = TOOLS_DIR.parent / 'src' / 'engine' / 'chars' / 'charparts.ts'
    if cp.is_file():
        m = re.search(r'export\s+type\s+Who\s*=([^;]+);', cp.read_text(encoding='utf-8'))
        if m:
            found = set(re.findall(r"'([a-zA-Z0-9_-]+)'", m.group(1)))
            if found:
                return found
    return set(_DEFAULT_WHO)


def _load_valid_items() -> set[str]:
    pv = TOOLS_DIR.parent / 'src' / 'engine' / 'chars' / 'parts_v2.ts'
    if pv.is_file():
        m = re.search(r'export\s+type\s+ItemKind\s*=([^;]+);', pv.read_text(encoding='utf-8'))
        if m:
            return set(re.findall(r"'([a-zA-Z0-9_-]+)'", m.group(1)))
    return set()


VALID_WHO = _load_valid_who()
VALID_ITEMS = _load_valid_items()


def load_studio_settings() -> dict:
    cfg = _find_studio_config()
    repo = os.environ.get('STUDIO_GITHUB_REPO', '').strip() or str(cfg.get('github_repo') or '').strip()
    token = os.environ.get('STUDIO_GITHUB_TOKEN', '').strip() or str(cfg.get('github_token') or '').strip()
    fish = load_api_key()
    return {
        'github_repo': repo,
        'github_token': token,
        'fish_api_key': fish,
        'branch': str(cfg.get('branch') or 'main'),
        'support_phone': str(cfg.get('support_phone') or '9116006366'),
    }


class _NoCrossHostAuthRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new_req = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new_req is not None:
            old_host = urllib.request.urlparse(req.full_url).netloc
            new_host = urllib.request.urlparse(new_req.full_url).netloc
            if old_host != new_host:
                new_req.headers.pop('Authorization', None)
                new_req.unredirected_hdrs.pop('Authorization', None)
        return new_req


_OPENER = urllib.request.build_opener(_NoCrossHostAuthRedirect())


def gh_api(repo: str, token: str, endpoint: str, method: str = 'GET', data: dict | None = None, raw: bool = False):
    url = endpoint if endpoint.startswith('https://') else f'https://api.github.com/repos/{repo}{endpoint}'
    headers = {
        'Authorization': f'Bearer {token}',
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'demon-xcraft-cloud-studio',
    }
    body = None
    if data is not None:
        headers['Content-Type'] = 'application/json'
        body = json.dumps(data).encode('utf-8')
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    with _OPENER.open(req, timeout=45) as resp:
        payload = resp.read()
        return payload if raw else (json.loads(payload.decode('utf-8')) if payload else {})


def check_reel_folder(folder: Path) -> list[str]:
    """Fast static pre-flight check catching common 3D, script, audio, and CI pitfalls."""
    errs: list[str] = []
    if not folder.is_dir():
        return [f'Missing directory: {folder}']

    req_files = (
        'reel.json', 'script.json', 'script.txt',
        'stage.ts', 'takes.ts', 'set.tsx', 'look.ts', 'solids.ts',
        'music.py', 'sfx.py',
    )
    for req_file in req_files:
        if not (folder / req_file).is_file():
            errs.append(f'Missing required file: {req_file}')

    if (folder / 'reel.json').is_file():
        try:
            rj = json.loads((folder / 'reel.json').read_text(encoding='utf-8'))
            if rj.get('skill') != 'animated-shorts-kit':
                errs.append(f"reel.json 'skill' must be 'animated-shorts-kit', got {rj.get('skill')!r}")
            if rj.get('look') != 'full':
                errs.append(f"reel.json 'look' should be 'full' for finished videos, got {rj.get('look')!r}")
            if int(rj.get('shards', 1) or 1) < 8:
                errs.append(f"reel.json 'shards' is {rj.get('shards')!r}; set >= 10 (parallel dual) or 16 (single) to avoid slow single-runner renders")
            fm = str(rj.get('fish_model') or '')
            if fm and fm not in ('s3-pro-free', 's2.1-pro-free'):
                resolved = resolve_fish_models(fm)[0]
                errs.append(f"reel.json fish_model={fm!r} should use free model '{resolved}'")
        except Exception as exc:
            errs.append(f'Invalid reel.json: {exc}')

    script_words: set[str] = set()
    if (folder / 'script.txt').is_file():
        raw_txt = (folder / 'script.txt').read_text(encoding='utf-8')
        for tok in re.findall(r'[\w\u0900-\u097f]+', raw_txt.lower()):
            script_words.add(tok)

    is_outdoor = False
    if (folder / 'look.ts').is_file():
        lk_txt = (folder / 'look.ts').read_text(encoding='utf-8')
        if re.search(r'export\s+const\s+OUTDOOR\s*=\s*true', lk_txt):
            is_outdoor = True
    if not is_outdoor and (folder / 'set.tsx').is_file():
        st_txt = (folder / 'set.tsx').read_text(encoding='utf-8')
        if any(k in st_txt for k in ('<SkyDome', '<OceanHorizon', '<TerrainPlane')):
            is_outdoor = True

    if (folder / 'solids.ts').is_file():
        sol = (folder / 'solids.ts').read_text(encoding='utf-8')
        box_count = len(re.findall(r'\[\s*-?\d', sol))
        if not is_outdoor and box_count < 4:
            errs.append(f'solids.ts only has {box_count} bounding boxes — enclose floor, ceiling, and all 4 walls (North/South/East/West), OR set OUTDOOR = true with <SkyDome> for outdoor scenes.')

    for opt_json in ('polyhaven.json', 'style.json'):
        jp = folder / opt_json
        if jp.is_file():
            try:
                json.loads(jp.read_text(encoding='utf-8'))
            except Exception as exc:
                errs.append(f'Invalid {opt_json}: {exc}')

    if (folder / 'takes.ts').is_file():
        tk = (folder / 'takes.ts').read_text(encoding='utf-8')
        for m in re.finditer(r"""\b[WT]\(\s*['"][^'"]+['"]\s*,\s*['"]([^'"]+)['"]""", tk):
            w = re.sub(r'[^\w\u0900-\u097f]', '', m.group(1).lower())
            if w and script_words and w not in script_words:
                errs.append(f"takes.ts cue word {m.group(1)!r} missing from script.txt")

    if (folder / 'stage.ts').is_file():
        st = (folder / 'stage.ts').read_text(encoding='utf-8')
        for m in re.finditer(r"""who\s*:\s*['"]([a-zA-Z0-9_-]+)['"]""", st):
            who = m.group(1)
            if who not in VALID_WHO:
                errs.append(f"stage.ts invalid Who character literal {who!r}; valid literals start with {sorted(VALID_WHO)[:10]}...")
        if VALID_ITEMS:
            for m in re.finditer(r"""item\s*:\s*\{[^}]*kind\s*:\s*['"]([a-zA-Z0-9_-]+)['"]""", st):
                ik = m.group(1)
                if ik not in VALID_ITEMS:
                    errs.append(f"stage.ts invalid item kind {ik!r}; valid items: {sorted(VALID_ITEMS)}")

    return errs


def _collect_files(folder: Path, prefix: str) -> list[tuple[str, bytes]]:
    items: list[tuple[str, bytes]] = []
    for p in sorted(folder.rglob('*')):
        if not p.is_file():
            continue
        if p.name in SKIP_NAMES or p.suffix.lower() in SKIP_EXTS:
            continue
        rel = p.relative_to(folder)
        if any(part in SKIP_DIRS or part.startswith('.') for part in rel.parts):
            continue
        git_path = f'{prefix}/{rel.as_posix()}'.replace('//', '/')
        items.append((git_path, p.read_bytes()))
    return items


def publish_folders(folders: list[Path], repo: str, token: str, branch: str = 'main') -> list[dict]:
    """Commit folder(s) cleanly and trigger one parallel CI run per folder without webhook races."""
    if not repo or not token:
        raise RuntimeError('Missing github_repo or github_token in .hardeep-studio.json')

    resolved = [f.resolve() for f in folders]
    for folder in resolved:
        errs = check_reel_folder(folder)
        if errs:
            raise RuntimeError(f'Pre-flight failed for {folder.name}:\n  - ' + '\n  - '.join(errs))

    ref = gh_api(repo, token, f'/git/ref/heads/{branch}')
    head_sha = ref['object']['sha']
    head_commit = gh_api(repo, token, f'/git/commits/{head_sha}')
    tree_sha = head_commit['tree']['sha']

    all_entries = []
    file_counts = {}
    for folder in resolved:
        slug = folder.name
        files = _collect_files(folder, f'reels/{slug}')
        if not files:
            raise RuntimeError(f'No uploadable files found in {folder}')
        file_counts[slug] = len(files)
        for git_path, content in files:
            blob = gh_api(repo, token, '/git/blobs', method='POST', data={
                'content': base64.b64encode(content).decode('ascii'),
                'encoding': 'base64',
            })
            all_entries.append({
                'path': git_path,
                'mode': '100644',
                'type': 'blob',
                'sha': blob['sha'],
            })

    new_tree = gh_api(repo, token, '/git/trees', method='POST', data={
        'base_tree': tree_sha,
        'tree': all_entries,
    })
    multi = len(resolved) > 1
    slug_list = ', '.join(f.name for f in resolved)
    commit_msg = f'feat(reels): render {slug_list}' + (' [skip ci]' if multi else '')
    new_commit = gh_api(repo, token, '/git/commits', method='POST', data={
        'message': commit_msg,
        'tree': new_tree['sha'],
        'parents': [head_sha],
    })
    gh_api(repo, token, f'/git/refs/heads/{branch}', method='PATCH', data={'sha': new_commit['sha']})
    commit_sha = new_commit['sha']

    if multi:
        time.sleep(1.0)
        for i, folder in enumerate(resolved):
            if i > 0:
                time.sleep(1.0)
            gh_api(repo, token, '/actions/workflows/render.yml/dispatches', method='POST', data={
                'ref': branch,
                'inputs': {'target': f'reels/{folder.name}'},
            })

    published: list[dict] = []
    for folder in resolved:
        slug = folder.name
        published.append({
            'slug': slug,
            'commit': commit_sha,
            'target': f'reels/{slug}',
            'trigger': 'workflow_dispatch' if multi else 'push',
            'files': file_counts[slug],
            'mp4_url': f'https://github.com/{repo}/releases/download/reel-{slug}/{slug}.mp4',
            'sheet_url': f'https://github.com/{repo}/releases/download/reel-{slug}/{slug}.sheet.jpg',
        })
        print(f"Published {slug} ({file_counts[slug]} files) -> commit {commit_sha[:8]} ({published[-1]['trigger']})", flush=True)
    return published


def _fetch_failed_job_tail(repo: str, token: str, run_id: int) -> list[str]:
    lines_out: list[str] = []
    try:
        jobs = gh_api(repo, token, f'/actions/runs/{run_id}/jobs').get('jobs', [])
        for j in jobs:
            if j.get('conclusion') in ('failure', 'timed_out', 'cancelled'):
                lines_out.append(f"=== FAILED JOB: {j.get('name')} ===")
                try:
                    raw_log = gh_api(repo, token, f"/actions/jobs/{j['id']}/logs", raw=True).decode('utf-8', errors='replace')
                    lines_out.extend(raw_log.splitlines()[-35:])
                except Exception as exc:
                    lines_out.append(f'(could not fetch log: {exc})')
    except Exception as exc:
        lines_out.append(f'(could not list jobs: {exc})')
    return lines_out


def watch_and_fetch_sheets(
    repo: str,
    token: str,
    commits: list[str],
    out_root: Path,
    expected_runs: int | None = None,
    timeout_s: int = 1200,
) -> list[dict]:
    """Poll CI workflow runs for target commits and extract <1.5MB sheets or failure logs."""
    deadline = time.monotonic() + timeout_s
    target_set = set(commits)
    min_runs = expected_runs if expected_runs is not None else len(target_set)
    results: dict[int, dict] = {}
    out_root.mkdir(parents=True, exist_ok=True)
    seen_running: set[int] = set()

    while time.monotonic() < deadline:
        runs = gh_api(repo, token, '/actions/runs?per_page=25').get('workflow_runs', [])
        matched = [r for r in runs if r.get('head_sha') in target_set]
        for r in matched:
            rid = int(r['id'])
            status = r.get('status')
            concl = r.get('conclusion')
            if status != 'completed':
                if rid not in seen_running:
                    seen_running.add(rid)
                    print(f"Run #{rid} ({r['head_sha'][:8]}): status={status}", flush=True)
                continue
            if rid in results:
                continue
            print(f"Run #{rid} ({r['head_sha'][:8]}): status={status} conclusion={concl}", flush=True)
            info: dict = {
                'run_id': rid,
                'commit': r['head_sha'],
                'event': r.get('event'),
                'html_url': r['html_url'],
                'conclusion': concl,
                'sheets': [],
            }
            if concl == 'success':
                arts = gh_api(repo, token, f'/actions/runs/{rid}/artifacts').get('artifacts', [])
                for a in arts:
                    if str(a.get('name', '')).startswith('x-supreme-sheets-') and not a.get('expired'):
                        zip_bytes = gh_api(repo, token, a['archive_download_url'], raw=True)
                        dest = out_root / f"run_{rid}_{r['head_sha'][:7]}"
                        dest.mkdir(parents=True, exist_ok=True)
                        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
                            zf.extractall(dest)
                        info['sheets'].extend(str(p) for p in sorted(dest.rglob('*.jpg')))
            else:
                tail = _fetch_failed_job_tail(repo, token, rid)
                info['error_tail'] = tail
                if tail:
                    print('\n'.join(tail), flush=True)
            results[rid] = info

        if len(results) >= min_runs and len(matched) >= min_runs and all(int(r['id']) in results for r in matched[:min_runs]):
            break
        time.sleep(20)

    if len(results) < min_runs:
        raise TimeoutError(f'Timed out waiting for {min_runs} CI runs on commits {sorted(target_set)}; saw {len(results)} completed.')
    return [results[k] for k in sorted(results)]


def main() -> int:
    ap = argparse.ArgumentParser(description='Demon — X Craft Cloud Studio Helper v2')
    ap.add_argument('--search', default=None, help='Search and verify working Fish free character voices')
    ap.add_argument('--limit', type=int, default=8)
    ap.add_argument('--demo', nargs=2, metavar=('REF_ID', 'TEXT'), help='Synthesize a character voice MP3 demo on s3-pro-free')
    ap.add_argument('--model', default='s3-pro-free')
    ap.add_argument('--out', default='voice_demo.mp3')
    ap.add_argument('--check', nargs='+', help='Pre-flight validate one or more reel directories before publishing')
    ap.add_argument('--publish', nargs='+', help='Publish one or more reel directories atomically to GitHub Cloud')
    ap.add_argument('--watch', action='store_true', help='With --publish, wait for CI runs and download <1.5MB sheets')
    ap.add_argument('--commits', nargs='+', help='Watch existing commit SHAs cleanly and download <1.5MB sheets')
    ap.add_argument('--expected-runs', type=int, default=None)
    ap.add_argument('--sheets-dir', default='ci-sheets')
    args = ap.parse_args()

    st = load_studio_settings()

    if args.search is not None:
        if not st['fish_api_key']:
            sys.exit('Missing fish_api_key in .hardeep-studio.json or FISH_API_KEY env')
        items = search_models(args.search, st['fish_api_key'], page_size=args.limit)
        tmp_probe = Path('.tmp_voice_probe.mp3')
        for item in items:
            rid = item.get('_id') or item.get('id') or ''
            title = item.get('title', '').strip()
            langs = ','.join(item.get('languages') or []) or '-'
            uses = item.get('task_count', 0)
            ok_tag = 'untested'
            try:
                used_mod = synthesize_sample('नमस्ते hello', rid, tmp_probe, st['fish_api_key'], model=args.model)
                ok_tag = f'OK:{used_mod}'
            except Exception as exc:
                ok_tag = f'SKIP({exc})'[:48]
            print(f"{title} | ref={rid} | langs={langs} | uses={uses} | {ok_tag}")
        tmp_probe.unlink(missing_ok=True)
        return 0

    if args.demo:
        if not st['fish_api_key']:
            sys.exit('Missing fish_api_key in .hardeep-studio.json or FISH_API_KEY env')
        ref_id, text = args.demo
        used = synthesize_sample(text, ref_id, Path(args.out), st['fish_api_key'], model=args.model)
        print(f'Demo ready -> {args.out} (model={used}, ref={ref_id})')
        return 0

    if args.check:
        failed = False
        for d in args.check:
            errs = check_reel_folder(Path(d))
            if errs:
                failed = True
                print(f'FAIL {d}:')
                for e in errs:
                    print(f'  - {e}')
            else:
                print(f'OK {d}')
        return 1 if failed else 0

    if args.publish:
        pub = publish_folders([Path(d) for d in args.publish], st['github_repo'], st['github_token'], st['branch'])
        print(json.dumps(pub, indent=2))
        if args.watch:
            res = watch_and_fetch_sheets(
                st['github_repo'], st['github_token'], [x['commit'] for x in pub],
                Path(args.sheets_dir), expected_runs=len(pub),
            )
            print(json.dumps(res, indent=2))
        return 0

    if args.commits:
        res = watch_and_fetch_sheets(
            st['github_repo'], st['github_token'], args.commits,
            Path(args.sheets_dir), expected_runs=args.expected_runs,
        )
        print(json.dumps(res, indent=2))
        return 0

    ap.print_help()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
