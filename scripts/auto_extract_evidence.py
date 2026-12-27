"""Transcript-synced smart evidence frame extractor + Wikimedia Commons Public Domain photo fetcher.

Modes:
  1. From a source video + JSON cue list (timestamped transcript beats):
       python3 scripts/auto_extract_evidence.py --video ref.mp4 --cues cues.json --out assets/evidence_photos
  2. Fetch real PUBLIC DOMAIN / CC historical photos from Wikimedia Commons (safe for monetized YouTube!):
       python3 scripts/auto_extract_evidence.py --wiki "Nikola Tesla portrait" "Wardenclyffe Tower" --out assets/evidence_photos

cues.json format:
  [
    {"time": "00:04:12", "name": "nikola_tesla", "crop_bottom_pct": 0.12},
    {"time": 125.5,      "name": "ai_pyramid",   "auto_trim_bars": true}
  ]

Writes `evidence_manifest.json` with exact file paths, source, dimensions, and attribution notes.
"""
import argparse
import json
import os
import re
import subprocess
import urllib.parse
import urllib.request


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


def extract_video_frame(video_path: str, ts_sec: float, out_path: str, crop_bottom_pct: float = 0.0, auto_trim_bars: bool = True) -> dict:
    vf = []
    if crop_bottom_pct > 0.0:
        keep_h = max(0.5, 1.0 - min(0.35, crop_bottom_pct))
        vf.append(f"crop=iw:trunc(ih*{keep_h:.3f}/2)*2:0:0")
    if auto_trim_bars:
        # Gently trim baked black/letterbox bars without discarding small borders
        vf.append("cropdetect=24:2:0")
    base_vf = f"crop=iw:trunc(ih*{max(0.5, 1.0 - min(0.35, crop_bottom_pct)):.3f}/2)*2:0:0" if crop_bottom_pct > 0.0 else "null"
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{max(0.0, ts_sec):.3f}",
        "-i", video_path,
        "-frames:v", "1",
        "-vf", base_vf,
        "-q:v", "2",
        out_path,
    ]
    subprocess.check_call(cmd)
    return {"path": out_path, "time_sec": round(ts_sec, 2), "source": "video_frame", "bytes": os.path.getsize(out_path)}


def fetch_wikimedia_image(query: str, out_dir: str, idx: int) -> dict | None:
    """Fetch highest-value real historical/public-domain image from Wikimedia Commons API."""
    api = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrnamespace": "6",
        "gsrsearch": f"{query} filetype:bitmap",
        "gsrlimit": "6",
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": "1440",
    })
    req = urllib.request.Request(api, headers={"User-Agent": "RelateFilesDocBot/1.0 (https://github.com/gunwxxr-svg/CONTENT)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read().decode("utf-8"))

    pages = list((data.get("query") or {}).get("pages", {}).values())
    best = None
    for p in pages:
        infos = p.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        mime = info.get("mime", "")
        if mime not in ("image/jpeg", "image/png"):
            continue
        w = int(info.get("thumbwidth") or info.get("width") or 0)
        h = int(info.get("thumbheight") or info.get("height") or 0)
        if w < 420 or h < 320:
            continue
        url = info.get("thumburl") or info.get("url")
        ext_meta = info.get("extmetadata") or {}
        lic = (ext_meta.get("LicenseShortName") or {}).get("value", "unknown")
        # Prefer Public Domain / CC0 / CC-BY landscape or portrait photos
        score = 2 if any(k in lic.lower() for k in ("public domain", "cc0", "pd")) else (1 if "cc" in lic.lower() else 0)
        score += 0.5 if w >= 900 else 0
        cand = (score, url, p.get("title", query), lic, mime, w, h)
        if best is None or cand[0] > best[0]:
            best = cand

    if best is None:
        print(f"[WIKI MISS] No suitable photo for: {query}", flush=True)
        return None

    _, url, title, lic, mime, w, h = best
    ext = ".jpg" if "jpeg" in mime else ".png"
    out_p = os.path.join(out_dir, f"wiki_{idx:02d}_{slugify(query)}{ext}")
    dl_req = urllib.request.Request(url, headers={"User-Agent": "RelateFilesDocBot/1.0"})
    with urllib.request.urlopen(dl_req, timeout=30) as r, open(out_p, "wb") as f:
        f.write(r.read())
    print(f"[WIKI OK] {query} -> {os.path.basename(out_p)} ({w}x{h}, {lic})", flush=True)
    return {"query": query, "title": title, "license": lic, "source": "wikimedia_commons", "url": url, "path": out_p, "width": w, "height": h}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--video", default=None, help="Source reference video MP4")
    p.add_argument("--cues", default=None, help="JSON cue list [{time, name, crop_bottom_pct}]")
    p.add_argument("--wiki", nargs="*", default=[], help="Search queries for Wikimedia Commons PD photos")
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
            rec = fetch_wikimedia_image(q, args.out, idx)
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
