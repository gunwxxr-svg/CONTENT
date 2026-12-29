"""Fetch FREE Public-Domain real moving historical video B-roll clips from Archive.org (OpenMontage-style!)."""
import argparse
import json
import os
import subprocess
import urllib.parse
import urllib.request

UA = "RelateFilesDocBot/3.0 (https://github.com/gunwxxr-svg/CONTENT; educational documentary)"

QUERIES = [
    ("broll_newyork_vintage", "New York City 1940s skyline street Prelinger", 18.0),
    ("broll_electricity", "electricity laboratory sparks lightning high voltage Prelinger", 25.0),
    ("broll_science_archive", "radio telegraph communication vintage science Prelinger", 30.0),
    ("broll_city_night", "Manhattan night lights neon vintage Prelinger", 22.0),
]


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def find_mp4_url(query: str) -> tuple[str, str]:
    s_url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode({
        "q": f"({query}) AND mediatype:(movies)",
        "fl[]": ["identifier", "title"],
        "rows": "6",
        "output": "json",
    }, doseq=True)
    docs = (fetch_json(s_url).get("response") or {}).get("docs") or []
    for d in docs:
        ident = d.get("identifier", "")
        if not ident:
            continue
        try:
            meta = fetch_json(f"https://archive.org/metadata/{ident}")
            files = meta.get("files") or []
            # Pick a reasonably sized MP4 derivative (1–90 MB)
            cands = [
                f for f in files
                if str(f.get("name", "")).lower().endswith(".mp4")
                and 500_000 < int(f.get("size") or 0) < 95_000_000
            ]
            if cands:
                cands.sort(key=lambda x: int(x.get("size") or 0))
                pick = cands[0]["name"]
                url = f"https://archive.org/download/{ident}/{urllib.parse.quote(pick)}"
                return url, f"archive:{ident}"
        except Exception:
            continue
    return "", ""


def trim_broll(url: str, out_mp4: str, start_sec: float = 20.0, dur_sec: float = 9.0, w: int = 1280, h: int = 720, fps: int = 24) -> bool:
    """Stream-seek directly via ffmpeg (fast — doesn't download entire movie!) -> crisp muted 24fps clip."""
    try:
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{start_sec:.1f}", "-t", f"{dur_sec:.1f}",
            "-i", url,
            "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps},format=yuv420p,eq=contrast=1.08:brightness=-0.04:saturation=0.82",
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            out_mp4,
        ], timeout=75)
        return os.path.isfile(out_mp4) and os.path.getsize(out_mp4) > 80_000
    except Exception as e:
        print(f"  [BROLL TRIM ERR] {e}", flush=True)
        return False


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--res-x", type=int, default=1280)
    p.add_argument("--res-y", type=int, default=720)
    p.add_argument("--fps", type=int, default=24)
    args = p.parse_args()

    os.makedirs(args.out, exist_ok=True)
    manifest = {}
    for key, q, ss in QUERIES:
        try:
            url, src = find_mp4_url(q)
            if not url:
                print(f"[BROLL MISS] {key}", flush=True)
                continue
            out_p = os.path.join(args.out, f"{key}.mp4")
            if trim_broll(url, out_p, start_sec=ss, dur_sec=9.0, w=args.res_x, h=args.res_y, fps=args.fps):
                manifest[key] = {"path": out_p, "source": src, "bytes": os.path.getsize(out_p)}
                print(f"[BROLL OK] {key} -> {os.path.getsize(out_p)//1024} KB [{src}]", flush=True)
            else:
                print(f"[BROLL FAIL] {key} [{src}]", flush=True)
        except Exception as e:
            print(f"[BROLL ERR] {key}: {e}", flush=True)

    man_p = os.path.join(args.out, "broll_manifest.json")
    with open(man_p, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[BROLL DONE] {len(manifest)}/{len(QUERIES)} real moving Archive.org clips -> {man_p}", flush=True)


if __name__ == "__main__":
    main()
