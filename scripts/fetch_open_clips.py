#!/usr/bin/env python3
"""Fetch royalty-free / public-domain gym, boxing, running & discipline clips.

Sources:
  1. Internet Archive (keyless, public domain / CC)
  2. Pexels Video API (optional, uses PEXELS_API_KEY env var)
  3. Pixabay Video API (optional, uses PIXABAY_API_KEY env var)
"""
import argparse
import json
import os
import re
import shutil
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List


UA = "revangerx-open-fetcher/1.0"


def http_get_json(url: str, headers: Dict[str, str] = None) -> Dict:
    hdrs = {"User-Agent": UA}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8", errors="replace"))


def download_file(url: str, out: Path, max_mb: float) -> bool:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    max_bytes = int(max_mb * 1024 * 1024)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            cl = r.headers.get("Content-Length")
            if cl and int(cl) > max_bytes:
                return False
            total = 0
            with open(out, "wb") as f:
                while True:
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        f.close()
                        out.unlink(missing_ok=True)
                        return False
                    f.write(chunk)
        return out.exists() and out.stat().st_size > 100_000
    except Exception as e:
        print(f"WARN download failed ({url}): {e}", file=sys.stderr, flush=True)
        out.unlink(missing_ok=True)
        return False


def slug(s: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", s).strip("_").lower()[:40]


def fetch_pexels(query: str, out_dir: Path, limit: int, max_mb: float) -> List[Dict]:
    key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not key:
        return []
    url = f"https://api.pexels.com/videos/search?query={urllib.parse.quote(query)}&orientation=portrait&per_page={limit * 2}"
    data = http_get_json(url, {"Authorization": key})
    saved = []
    for v in data.get("videos", []):
        if len(saved) >= limit:
            break
        files = sorted(
            [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and (f.get("width") or 0) <= 1080],
            key=lambda x: x.get("width", 0),
            reverse=True,
        )
        if not files:
            continue
        out = out_dir / f"pexels_gym_{slug(query)}_{v['id']}.mp4"
        if out.exists() or download_file(files[0]["link"], out, max_mb):
            saved.append({"source": "pexels", "id": v["id"], "query": query, "file": out.name, "url": v.get("url", ""), "license": "Pexels License"})
            print(f"[PEXELS] {out.name}", flush=True)
    return saved


def fetch_pixabay(query: str, out_dir: Path, limit: int, max_mb: float) -> List[Dict]:
    key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not key:
        return []
    url = f"https://pixabay.com/api/videos/?key={key}&q={urllib.parse.quote(query)}&per_page={limit * 2}&safesearch=true"
    data = http_get_json(url)
    saved = []
    for h in data.get("hits", []):
        if len(saved) >= limit:
            break
        vids = h.get("videos", {})
        pick = vids.get("medium") or vids.get("large") or vids.get("small")
        if not pick or not pick.get("url"):
            continue
        out = out_dir / f"pixabay_gym_{slug(query)}_{h['id']}.mp4"
        if out.exists() or download_file(pick["url"], out, max_mb):
            saved.append({"source": "pixabay", "id": h["id"], "query": query, "file": out.name, "url": h.get("pageURL", ""), "license": "Pixabay License"})
            print(f"[PIXABAY] {out.name}", flush=True)
    return saved


def fetch_archive(query: str, out_dir: Path, limit: int, max_mb: float) -> List[Dict]:
    q = f"({query}) AND mediatype:movies AND format:MPEG4"
    params = urllib.parse.urlencode({
        "q": q,
        "fl[]": ["identifier", "title", "licenseurl"],
        "rows": str(limit * 3),
        "output": "json",
    }, doseq=True)
    url = f"https://archive.org/advancedsearch.php?{params}"
    try:
        data = http_get_json(url)
    except Exception as e:
        print(f"WARN archive search failed ({query}): {e}", file=sys.stderr, flush=True)
        return []
    saved = []
    for doc in data.get("response", {}).get("docs", []):
        if len(saved) >= limit:
            break
        ident = doc.get("identifier")
        if not ident:
            continue
        try:
            meta = http_get_json(f"https://archive.org/metadata/{ident}")
        except Exception:
            continue
        mp4s = [
            f for f in meta.get("files", [])
            if str(f.get("name", "")).lower().endswith(".mp4")
            and 200_000 < int(f.get("size") or 0) <= int(max_mb * 1024 * 1024)
        ]
        if not mp4s:
            continue
        mp4s.sort(key=lambda x: int(x.get("size") or 0))
        fname = mp4s[0]["name"]
        dl_url = f"https://archive.org/download/{ident}/{urllib.parse.quote(fname)}"
        out = out_dir / f"archive_discipline_{slug(ident)}.mp4"
        if out.exists() or download_file(dl_url, out, max_mb):
            saved.append({"source": "internet_archive", "id": ident, "title": doc.get("title", ""), "file": out.name, "url": f"https://archive.org/details/{ident}", "license": doc.get("licenseurl", "Public Domain / IA")})
            print(f"[ARCHIVE] {out.name}", flush=True)
    return saved


def main() -> None:
    ap = argparse.ArgumentParser(description="Fetch royalty-free gym/discipline clips from open archives")
    ap.add_argument("--out-dir", default="raw_open", help="Output folder")
    ap.add_argument("--queries", default="workout gym,pushup training,boxing training,running athlete")
    ap.add_argument("--max-clips", type=int, default=6, help="Total max clips to fetch")
    ap.add_argument("--max-mb", type=float, default=30.0, help="Max MB per downloaded file")
    ap.add_argument("--skip-archive", action="store_true")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    queries = [q.strip() for q in args.queries.split(",") if q.strip()]
    per_q = max(1, (args.max_clips + len(queries) - 1) // max(1, len(queries)))

    collected: List[Dict] = []
    for q in queries:
        if len(collected) >= args.max_clips:
            break
        rem = min(per_q, args.max_clips - len(collected))
        if os.environ.get("PEXELS_API_KEY"):
            collected.extend(fetch_pexels(q, out_dir, rem, args.max_mb))
        if len(collected) < args.max_clips and os.environ.get("PIXABAY_API_KEY"):
            collected.extend(fetch_pixabay(q, out_dir, min(rem, args.max_clips - len(collected)), args.max_mb))
        if len(collected) < args.max_clips and not args.skip_archive:
            collected.extend(fetch_archive(q, out_dir, min(rem, args.max_clips - len(collected)), args.max_mb))

    manifest = out_dir / "open_manifest.json"
    manifest.write_text(json.dumps({"total": len(collected), "clips": collected}, indent=2), encoding="utf-8")
    print(f"DONE: fetched {len(collected)} open clips -> {out_dir}", flush=True)


if __name__ == "__main__":
    main()
