#!/usr/bin/env python3
"""Safely deduplicate & upload RevengerX.zip in small resumable chunks (<= 9.5 MB) to GitHub Releases.

Why chunks?
  - Android/Termux mobile uploads time out (HTTP 408) on big single-file uploads (> ~25 MB).
  - Deduplicating by (file_size, CRC32) skips 17 exact duplicates inside RevengerX.zip (saves 45.58 MB).
  - Already-uploaded chunks on the release are skipped automatically (fully resumable).
  - Never modifies or deletes the original source zip!
"""
import argparse
import json
import os
import subprocess
import tempfile
import zipfile
from pathlib import Path
from typing import Dict, List, Set, Tuple


def list_release_assets(repo: str, tag: str) -> Set[str]:
    res = subprocess.run(
        ["gh", "release", "view", tag, "--repo", repo, "--json", "assets"],
        capture_output=True, text=True, check=False,
    )
    if res.returncode != 0:
        return set()
    try:
        data = json.loads(res.stdout)
        return {a["name"] for a in data.get("assets", [])}
    except Exception:
        return set()


def ensure_release(repo: str, tag: str, title: str, notes: str) -> None:
    check = subprocess.run(
        ["gh", "release", "view", tag, "--repo", repo],
        capture_output=True, text=True, check=False,
    )
    if check.returncode == 0:
        return
    subprocess.run(
        ["gh", "release", "create", tag, "--repo", repo, "--title", title, "--notes", notes],
        check=True,
    )


def plan_chunks(zip_path: Path, max_chunk_bytes: int) -> Tuple[List[List[zipfile.ZipInfo]], int, int]:
    seen_sig = set()
    unique: List[zipfile.ZipInfo] = []
    dupes = 0
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in sorted(zf.infolist(), key=lambda i: i.filename.lower()):
            if info.is_dir() or not info.filename.lower().endswith(".mp4"):
                continue
            sig = (info.file_size, info.CRC)
            if sig in seen_sig:
                dupes += 1
                continue
            seen_sig.add(sig)
            unique.append(info)

    chunks: List[List[zipfile.ZipInfo]] = []
    cur: List[zipfile.ZipInfo] = []
    cur_bytes = 0
    for info in unique:
        if cur and (cur_bytes + info.file_size) > max_chunk_bytes:
            chunks.append(cur)
            cur = []
            cur_bytes = 0
        cur.append(info)
        cur_bytes += info.file_size
    if cur:
        chunks.append(cur)
    return chunks, len(unique), dupes


def main() -> None:
    ap = argparse.ArgumentParser(description="Upload deduplicated RevengerX.zip chunks to GitHub Releases")
    ap.add_argument("--zip", required=True, help="Path to RevengerX.zip (read-only)")
    ap.add_argument("--repo", default="gunwxxr-svg/CONTENT", help="owner/repo")
    ap.add_argument("--tag", default="revangerx-source", help="GitHub Release tag")
    ap.add_argument("--chunk-mb", type=float, default=9.5, help="Max MB per chunk zip")
    ap.add_argument("--start-chunk", type=int, default=1, help="1-indexed chunk to start at")
    ap.add_argument("--max-chunks", type=int, default=0, help="0 = all remaining chunks")
    ap.add_argument("--dry-run", action="store_true", help="Only print chunk plan")
    args = ap.parse_args()

    zip_path = Path(args.zip)
    if not zip_path.exists():
        raise SystemExit(f"Source zip not found: {zip_path}")

    max_bytes = int(args.chunk_mb * 1024 * 1024)
    chunks, n_unique, n_dupes = plan_chunks(zip_path, max_bytes)
    print(f"Plan: {n_unique} unique MP4s ({n_dupes} dupes skipped) -> {len(chunks)} chunks (<= {args.chunk_mb} MB each)", flush=True)
    for idx, ch in enumerate(chunks, 1):
        mb = sum(i.file_size for i in ch) / (1024 * 1024)
        print(f"  rvx_chunk_{idx:02d}.zip : {len(ch):2d} videos, {mb:.2f} MB", flush=True)

    if args.dry_run:
        return

    ensure_release(
        args.repo, args.tag,
        "RevangerX Raw Source Chunks",
        f"Deduplicated raw source video chunks ({n_unique} unique MP4s, {n_dupes} exact duplicates removed) for GitHub Actions ingest.",
    )
    existing = list_release_assets(args.repo, args.tag)
    uploaded = 0
    tmp_root = os.environ.get("TMPDIR") or None

    with zipfile.ZipFile(zip_path, "r") as src_zf, tempfile.TemporaryDirectory(dir=tmp_root) as td:
        for idx, ch in enumerate(chunks, 1):
            if idx < args.start_chunk:
                continue
            if args.max_chunks and uploaded >= args.max_chunks:
                break
            cname = f"rvx_chunk_{idx:02d}.zip"
            if cname in existing:
                print(f"[SKIP EXISTS] {cname}", flush=True)
                continue
            out_zip = Path(td) / cname
            with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_STORED) as dst_zf:
                for info in ch:
                    arcname = Path(info.filename).name
                    dst_zf.writestr(arcname, src_zf.read(info.filename))
            mb = out_zip.stat().st_size / (1024 * 1024)
            print(f"[UPLOAD] {cname} ({len(ch)} clips, {mb:.2f} MB)...", flush=True)
            subprocess.run(
                ["gh", "release", "upload", args.tag, str(out_zip), "--repo", args.repo, "--clobber"],
                check=True,
            )
            out_zip.unlink(missing_ok=True)
            uploaded += 1
            print(f"[OK] {cname}", flush=True)

    print(f"Finished: {uploaded} chunk(s) uploaded to {args.repo} release '{args.tag}'.", flush=True)


if __name__ == "__main__":
    main()
