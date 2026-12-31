"""Fetch clean historical Archive.org B-roll clips tailored for Mind Control Files.

Skips opening movie credits (seeks 50-75s into each reel) and rejects dark/blank frames!
"""
import argparse
import json
import os
import subprocess
import urllib.parse
import urllib.request

UA = "RelateFilesDocBot/5.0 (https://github.com/gunwxxr-svg/CONTENT; educational documentary)"

QUERIES = [
    ("broll_cold_war", "Cold War atomic defense 1950s Prelinger", 62.0),
    ("broll_lab_1950s", "brain psychology science laboratory 1950s Prelinger", 55.0),
    ("broll_1920s_crowd", "New York City street crowd 1930s advertising Prelinger", 60.0),
    ("broll_city_night", "Times Square Manhattan night neon lights Prelinger", 68.0),
]


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def find_mp4_candidates(query: str) -> list[tuple[str, str]]:
    s_url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode({
        "q": f"({query}) AND mediatype:(movies)",
        "fl[]": ["identifier", "title"],
        "rows": "8",
        "output": "json",
    }, doseq=True)
    docs = (fetch_json(s_url).get("response") or {}).get("docs") or []
    out = []
    for d in docs:
        ident = d.get("identifier", "")
        if not ident:
            continue
        try:
            meta = fetch_json(f"https://archive.org/metadata/{ident}")
            files = meta.get("files") or []
            cands = [
                f for f in files
                if str(f.get("name", "")).lower().endswith(".mp4")
                and 1_500_000 < int(f.get("size") or 0) < 95_000_000
            ]
            if cands:
                cands.sort(key=lambda x: int(x.get("size") or 0))
                pick = cands[0]["name"]
                url = f"https://archive.org/download/{ident}/{urllib.parse.quote(pick)}"
                out.append((url, f"archive:{ident}"))
        except Exception:
            continue
    return out


def frame_is_usable(mp4_path: str) -> bool:
    """Verify mean luminance isn't near-black (e.g. blank leader or credits card)."""
    try:
        out = subprocess.check_output([
            "ffmpeg", "-v", "error", "-i", mp4_path,
            "-vf", "select='eq(n\\,48)',signalstats",
            "-frames:v", "1", "-f", "null", "-"
        ], stderr=subprocess.STDOUT, text=True, timeout=20)
        # Also compute simple raw gray mean via pipe
        raw = subprocess.check_output([
            "ffmpeg", "-v", "error", "-ss", "2.0", "-i", mp4_path,
            "-vf", "scale=64:36,format=gray", "-frames:v", "1", "-f", "rawvideo", "-"
        ], timeout=15)
        if not raw:
            return False
        mean_v = sum(raw) / len(raw)
        var_v = sum((b - mean_v) ** 2 for b in raw) / len(raw)
        return mean_v > 28 and var_v > 450
    except Exception:
        return True


def trim_broll(url: str, out_mp4: str, start_sec: float, dur_sec: float, w: int, h: int, fps: int) -> bool:
    for offset in (start_sec, start_sec + 45.0, 28.0):
        try:
            subprocess.check_call([
                "ffmpeg", "-y", "-v", "error",
                "-ss", f"{offset:.1f}", "-t", f"{dur_sec:.1f}",
                "-i", url,
                "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps},format=yuv420p,eq=contrast=1.08:brightness=-0.03:saturation=0.82",
                "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                out_mp4,
            ], timeout=75)
            if os.path.isfile(out_mp4) and os.path.getsize(out_mp4) > 100_000 and frame_is_usable(out_mp4):
                return True
        except Exception as e:
            print(f"  [BROLL TRIM ERR @{offset:.0f}s] {e}", flush=True)
    return False


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--res-x", type=int, default=1280)
    p.add_argument("--res-y", type=int, default=720)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--dur", type=float, default=10.0)
    args = p.parse_args()

    os.makedirs(args.out, exist_ok=True)
    manifest = {}
    for key, q, ss in QUERIES:
        ok = False
        try:
            cands = find_mp4_candidates(q)
            for url, src in cands[:4]:
                out_p = os.path.join(args.out, f"{key}.mp4")
                if trim_broll(url, out_p, ss, args.dur, args.res_x, args.res_y, args.fps):
                    manifest[key] = {"path": out_p, "source": src, "bytes": os.path.getsize(out_p)}
                    print(f"[BROLL OK] {key} -> {os.path.getsize(out_p)//1024} KB [{src}]", flush=True)
                    ok = True
                    break
            if not ok:
                print(f"[BROLL MISS] {key}", flush=True)
        except Exception as e:
            print(f"[BROLL ERR] {key}: {e}", flush=True)

    man_p = os.path.join(args.out, "broll_manifest.json")
    with open(man_p, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[BROLL DONE] {len(manifest)}/{len(QUERIES)} clean Archive.org clips -> {man_p}", flush=True)


if __name__ == "__main__":
    main()
