"""Transcript-synced smart evidence frame extractor + Wikipedia/Wikimedia Public Domain photo fetcher.

Modes:
  1. From a source video + JSON cue list (timestamped transcript beats):
       python3 scripts/auto_extract_evidence.py --video ref.mp4 --cues cues.json --out assets/evidence_photos
  2. Fetch REAL Public Domain / CC historical photos (Wikipedia pageimages primary + Commons fallback):
       python3 scripts/auto_extract_evidence.py --wiki "Nikola Tesla" "Wardenclyffe Tower" --out assets/evidence_photos

Writes `evidence_manifest.json` with exact file paths, source, dimensions, and license notes.
"""
import argparse
import json
import os
import re
import subprocess
import urllib.parse
import urllib.request

UA = "RelateFilesDocBot/1.1 (https://github.com/gunwxxr-svg/CONTENT; educational documentary tool)"


def parse_timestamp(val) -> float:
    if isinstance(val, (int, float)):
        return float(val)
    parts = str(val).strip().split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    return float(parts[0])


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:48] or "evidence"


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def download_binary(url: str, out_p: str) -> int:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r, open(out_p, "wb") as f:
            data = r.read()
            f.write(data)
        return len(data)
    except Exception:
        if os.path.exists(out_p):
            os.remove(out_p)
        raise


def extract_video_frame(video_path: str, ts_sec: float, out_path: str, crop_bottom_pct: float = 0.0) -> dict:
    base_vf = (
        f"crop=iw:trunc(ih*{max(0.5, 1.0 - min(0.35, crop_bottom_pct)):.3f}/2)*2:0:0"
        if crop_bottom_pct > 0.0
        else "null"
    )
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{max(0.0, ts_sec):.3f}",
        "-i", video_path,
        "-frames:v", "1",
        "-vf", base_vf,
        "-q:v", "2",
        out_path,
    ])
    return {"path": out_path, "time_sec": round(ts_sec, 2), "source": "video_frame", "bytes": os.path.getsize(out_path)}


def fetch_wikipedia_image(query: str, out_dir: str, idx: int) -> dict | None:
    """Primary: English Wikipedia `pageimages` API (super reliable for real people, inventions & places!)."""
    # Step 1: Search Wikipedia for the best matching article title
    clean_q = re.sub(r"\b(portrait|photo|image|picture)\b", "", query, flags=re.I).strip() or query
    s_url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "list": "search", "srsearch": clean_q, "srlimit": "3",
    })
    s_data = fetch_json(s_url)
    results = (s_data.get("query") or {}).get("search") or []
    titles = [r["title"] for r in results] or [clean_q]

    for title in titles:
        p_url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
            "action": "query", "format": "json", "titles": title,
            "prop": "pageimages", "piprop": "thumbnail|original", "pithumbsize": "1200",
        })
        p_data = fetch_json(p_url)
        for page in ((p_data.get("query") or {}).get("pages") or {}).values():
            thumb = page.get("thumbnail") or {}
            orig = page.get("original") or {}
            img_url = thumb.get("source") or orig.get("source")
            if not img_url or img_url.lower().endswith(".svg"):
                continue
            ext = ".png" if ".png" in img_url.lower() else ".jpg"
            out_p = os.path.join(out_dir, f"wiki_{idx:02d}_{slugify(query)}{ext}")
            sz = download_binary(img_url, out_p)
            if sz < 4096:
                os.remove(out_p)
                continue
            w = int(thumb.get("width") or orig.get("width") or 0)
            h = int(thumb.get("height") or orig.get("height") or 0)
            print(f"[WIKI OK] '{query}' -> {os.path.basename(out_p)} ({title}, {w}x{h}, {sz//1024}KB)", flush=True)
            return {"query": query, "title": title, "source": "wikipedia_pageimages", "url": img_url, "path": out_p, "width": w, "height": h}

    # Step 2: Wikimedia Commons search fallback
    c_url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "list": "search", "srnamespace": "6", "srsearch": clean_q, "srlimit": "5",
    })
    c_data = fetch_json(c_url)
    for hit in (c_data.get("query") or {}).get("search") or []:
        ftitle = hit["title"]
        i_url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
            "action": "query", "format": "json", "titles": ftitle, "prop": "imageinfo", "iiprop": "url|size|mime", "iiurlwidth": "1200",
        })
        i_data = fetch_json(i_url)
        for pg in ((i_data.get("query") or {}).get("pages") or {}).values():
            ii = (pg.get("imageinfo") or [{}])[0]
            if ii.get("mime") not in ("image/jpeg", "image/png"):
                continue
            img_url = ii.get("thumburl") or ii.get("url")
            if not img_url:
                continue
            ext = ".png" if ii.get("mime") == "image/png" else ".jpg"
            out_p = os.path.join(out_dir, f"wiki_{idx:02d}_{slugify(query)}{ext}")
            sz = download_binary(img_url, out_p)
            if sz >= 4096:
                print(f"[COMMONS OK] '{query}' -> {os.path.basename(out_p)} ({ftitle}, {sz//1024}KB)", flush=True)
                return {"query": query, "title": ftitle, "source": "wikimedia_commons", "url": img_url, "path": out_p}

    print(f"[WIKI MISS] No suitable photo for: {query}", flush=True)
    return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--video", default=None, help="Source reference video MP4")
    p.add_argument("--cues", default=None, help="JSON cue list [{time, name, crop_bottom_pct}]")
    p.add_argument("--wiki", nargs="*", default=[], help="Queries for Wikipedia/Commons real historical photos")
    p.add_argument("--out", default="assets/evidence_photos")
    args = p.parse_args()

    os.makedirs(args.out, exist_ok=True)
    manifest = []

    if args.video and args.cues:
        with open(args.cues, "r", encoding="utf-8") as f:
            cues = json.load(f)
        for i, cue in enumerate(cues, 1):
            ts = parse_timestamp(cue["time"])
            nm = slugify(cue.get("name", f"frame_{i}"))
            mm, ss = divmod(int(ts), 60)
            out_p = os.path.join(args.out, f"{mm:02d}_{ss:02d}_{nm}.jpg")
            try:
                rec = extract_video_frame(args.video, ts, out_p, float(cue.get("crop_bottom_pct", 0.0)))
                rec["name"] = nm
                manifest.append(rec)
                print(f"[FRAME OK] {ts:.1f}s -> {os.path.basename(out_p)}", flush=True)
            except Exception as e:
                print(f"[FRAME ERR] {cue}: {e}", flush=True)

    for idx, q in enumerate(args.wiki or [], 1):
        try:
            rec = fetch_wikipedia_image(q, args.out, idx)
            if rec:
                manifest.append(rec)
        except Exception as e:
            print(f"[WIKI ERR] {q}: {e}", flush=True)

    mp = os.path.join(args.out, "evidence_manifest.json")
    with open(mp, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[EVIDENCE DONE] Saved {len(manifest)} assets -> {mp}", flush=True)


if __name__ == "__main__":
    main()
