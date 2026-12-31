"""Smart Multi-Source REAL Historical/Archival Photo Fetcher for RelateFiles v2.

Fetches UNIQUE high-resolution JPEG/PNG photos from:
  1. English Wikipedia `pageimages` API (exact article match!)
  2. Wikimedia Commons search fallback (filters out SVGs, flags, icons, maps, logos, duplicates!)

Usage:
  python3 scripts/fetch_topic_photos.py --queries queries.json --out assets/evidence_photos_v2
  (`queries.json` is a dict mapping photo_key -> {"wiki": "Exact Title"} or {"commons": "search query"})
"""
import argparse
import hashlib
import json
import os
import re
import urllib.parse
import urllib.request

UA = "RelateFilesDocBot/2.0 (https://github.com/gunwxxr-svg/CONTENT; educational documentary)"
BAD_TITLE_WORDS = (
    "logo", "icon", "flag", "coat of arms", "symbol", "map of", "diagram",
    "signature", "autograph", "stamp", "locator", "commons-logo", "wikidata",
    "edit-clear", "disambig", "svg", "chart", "graph",
)


import time

def fetch_json(url: str) -> dict:
    for attempt in range(4):
        try:
            time.sleep(0.45)
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as ex:
            if attempt == 3:
                raise
            time.sleep(1.5 * (attempt + 1))


def download_bytes(url: str) -> bytes:
    for attempt in range(4):
        try:
            time.sleep(0.35)
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception as ex:
            if attempt == 3:
                raise
            time.sleep(1.5 * (attempt + 1))


def is_clean_photo(title: str, w: int, h: int, mime: str = "") -> bool:
    tl = title.lower()
    if any(b in tl for b in BAD_TITLE_WORDS):
        return False
    if mime and mime not in ("image/jpeg", "image/png"):
        return False
    if tl.endswith(".svg") or tl.endswith(".gif") or tl.endswith(".tif") or tl.endswith(".tiff") or tl.endswith(".pdf"):
        return False
    if w < 420 or h < 320:
        return False
    return True


def try_wiki_pageimage(title: str) -> tuple[bytes | None, str, str]:
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "titles": title,
        "prop": "pageimages", "piprop": "thumbnail|original", "pithumbsize": "1400",
        "redirects": "1",
    })
    pages = ((fetch_json(url).get("query") or {}).get("pages") or {}).values()
    for pg in pages:
        th = pg.get("thumbnail") or {}
        og = pg.get("original") or {}
        img_url = th.get("source") or og.get("source")
        w = int(th.get("width") or og.get("width") or 0)
        h = int(th.get("height") or og.get("height") or 0)
        if not img_url or not is_clean_photo(img_url, w, h):
            continue
        ext = ".png" if ".png" in img_url.lower() else ".jpg"
        data = download_bytes(img_url)
        if len(data) >= 12000:
            return data, ext, f"wiki:{pg.get('title', title)}"
    return None, "", ""


def try_commons_search(query: str, used_hashes: set[str], limit: int = 8) -> tuple[bytes | None, str, str]:
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "list": "search",
        "srnamespace": "6", "srsearch": query, "srlimit": str(limit),
    })
    hits = ((fetch_json(url).get("query") or {}).get("search") or [])
    for h in hits:
        ft = h.get("title", "")
        if any(b in ft.lower() for b in BAD_TITLE_WORDS):
            continue
        iu = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
            "action": "query", "format": "json", "titles": ft,
            "prop": "imageinfo", "iiprop": "url|size|mime", "iiurlwidth": "1400",
        })
        pages = ((fetch_json(iu).get("query") or {}).get("pages") or {}).values()
        for pg in pages:
            ii = (pg.get("imageinfo") or [{}])[0]
            mime = ii.get("mime", "")
            w = int(ii.get("thumbwidth") or ii.get("width") or 0)
            hpx = int(ii.get("thumbheight") or ii.get("height") or 0)
            if not is_clean_photo(ft, w, hpx, mime):
                continue
            img_url = ii.get("thumburl") or ii.get("url")
            if not img_url:
                continue
            try:
                data = download_bytes(img_url)
            except Exception:
                continue
            if len(data) < 12000:
                continue
            digest = hashlib.md5(data).hexdigest()
            if digest in used_hashes:
                continue
            ext = ".png" if mime == "image/png" else ".jpg"
            return data, ext, f"commons:{ft}"
    return None, "", ""


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--queries", required=True)
    p.add_argument("--out", required=True)
    args = p.parse_args()

    os.makedirs(args.out, exist_ok=True)
    spec = json.load(open(args.queries, encoding="utf-8"))
    used_hashes: set[str] = set()
    manifest: dict[str, dict] = {}
    ok_cnt = 0

    for key, cfg in spec.items():
        if isinstance(cfg, str):
            cfg = {"commons": cfg}
        data, ext, src = None, "", ""
        # 1. Try exact Wikipedia article pageimage if requested
        if cfg.get("wiki"):
            try:
                d, e, s = try_wiki_pageimage(cfg["wiki"])
                if d and hashlib.md5(d).hexdigest() not in used_hashes:
                    data, ext, src = d, e, s
            except Exception as ex:
                print(f"  [WARN] wiki '{cfg['wiki']}': {ex}", flush=True)
        # 2. Fallback / primary Wikimedia Commons search
        if not data:
            q_list = cfg.get("commons_list") or [cfg.get("commons") or cfg.get("wiki") or key]
            for q in q_list:
                try:
                    d, e, s = try_commons_search(q, used_hashes, limit=10)
                    if d:
                        data, ext, src = d, e, s
                        break
                except Exception as ex:
                    print(f"  [WARN] commons '{q}': {ex}", flush=True)

        if data:
            used_hashes.add(hashlib.md5(data).hexdigest())
            out_p = os.path.join(args.out, f"{key}{ext}")
            with open(out_p, "wb") as f:
                f.write(data)
            manifest[key] = {"path": out_p, "source": src, "bytes": len(data)}
            ok_cnt += 1
            print(f"[PHOTO OK] {key:28s} -> {os.path.basename(out_p):32s} ({len(data)//1024:4d}KB) [{src[:48]}]", flush=True)
        else:
            print(f"[PHOTO MISS] {key}", flush=True)

    man_p = os.path.join(args.out, "photo_manifest.json")
    with open(man_p, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"[PHOTOS DONE] {ok_cnt}/{len(spec)} unique real photos saved -> {man_p}", flush=True)


if __name__ == "__main__":
    main()
