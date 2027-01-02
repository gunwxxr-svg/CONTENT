#!/usr/bin/env python3
"""
Quota-Safe Pending Launch & Cadence Queue Worker for GitHub Actions / VM.
Processes jobs from gdrive:DEAMON/launch_queue/pending/*.json using scripts/deamon_upload.py.
Never commits credentials; reads secrets strictly from environment / RUNNER_TEMP.
"""
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

QUEUE_ROOT = os.environ.get("DEAMON_QUEUE_ROOT", "gdrive:DEAMON/launch_queue")
MAX_YT_PER_DAY = int(os.environ.get("MAX_YT_PER_DAY", "6"))
MAX_YT_UNITS_PER_DAY = int(os.environ.get("MAX_YT_UNITS_PER_DAY", "9900"))
DRY_RUN = os.environ.get("DRY_RUN", "false").lower() in ("1", "true", "yes")
UP_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "deamon_upload.py")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deamon_upload as du


def norm_title(s: str) -> str:
    return re.sub(r"[^a-z0-9\u0900-\u097f]+", "", (s or "").lower())


def yt_quota_day(now_utc: datetime.datetime) -> str:
    # YouTube Data API daily quota resets at 00:00 America/Los_Angeles (08:00 UTC PST).
    return (now_utc - datetime.timedelta(hours=8)).strftime("%Y-%m-%d")


def load_ledger(work_dir: str) -> dict:
    p = os.path.join(work_dir, "quota_ledger.json")
    rc = subprocess.run(["rclone", "copyto", f"{QUEUE_ROOT}/quota_ledger.json", p], capture_output=True)
    if rc.returncode == 0 and os.path.exists(p):
        try:
            return json.load(open(p, "r", encoding="utf-8"))
        except Exception:
            pass
    return {"days": {}}


def save_ledger(ledger: dict, work_dir: str) -> None:
    p = os.path.join(work_dir, "quota_ledger.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(ledger, f, indent=2)
    subprocess.check_call(["rclone", "copyto", p, f"{QUEUE_ROOT}/quota_ledger.json"])


def yt_recent_titles(channel_query: str) -> set:
    ch = du.resolve_yt_channel(channel_query)
    tok = du.yt_access_token(ch["refresh_token"])
    hdr = {"Authorization": f"Bearer {tok}"}
    req = urllib.request.Request(
        "https://www.googleapis.com/youtube/v3/channels?part=contentDetails&mine=true",
        headers=hdr,
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        items = json.loads(r.read().decode("utf-8")).get("items", [])
    if not items:
        return set()
    up_pl = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    req2 = urllib.request.Request(
        f"https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&playlistId={urllib.parse.quote(up_pl)}&maxResults=10",
        headers=hdr,
    )
    try:
        with urllib.request.urlopen(req2, timeout=20) as r:
            pl_items = json.loads(r.read().decode("utf-8")).get("items", [])
    except urllib.error.HTTPError as he:
        if he.code == 404:
            return set()
        raise
    return {norm_title(x["snippet"]["title"]) for x in pl_items if x.get("snippet", {}).get("title")}


def main() -> int:
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    qday = yt_quota_day(now_utc)
    print(f"[queue] UTC={now_utc.isoformat()} | YT quota_day={qday} | dry_run={DRY_RUN}", flush=True)

    ls = subprocess.run(["rclone", "lsf", "--files-only", f"{QUEUE_ROOT}/pending"], capture_output=True, text=True)
    if ls.returncode != 0:
        print(f"[queue] No pending directory or empty ({ls.stderr.strip()})")
        return 0
    files = sorted([x.strip() for x in ls.stdout.splitlines() if x.strip().endswith(".json")])
    if not files:
        print("[queue] 0 pending jobs.")
        return 0
    print(f"[queue] Found {len(files)} pending job(s): {files}", flush=True)

    with tempfile.TemporaryDirectory(prefix="deamon_q_") as td:
        ledger = load_ledger(td)
        day_rec = ledger.setdefault("days", {}).setdefault(qday, {"uploads": 0, "units": 0, "videos": []})

        for fname in files:
            local_job = os.path.join(td, fname)
            subprocess.check_call(["rclone", "copyto", f"{QUEUE_ROOT}/pending/{fname}", local_job])
            job = json.load(open(local_job, "r", encoding="utf-8"))
            job_id = job.get("job_id") or fname
            plat = job.get("platform", "youtube")

            # 1. Schedule gate
            sched = (job.get("scheduled_after_utc") or "").strip()
            if sched:
                dt_sched = datetime.datetime.fromisoformat(sched.replace("Z", "+00:00"))
                if now_utc < dt_sched:
                    print(f"[skip] {job_id}: scheduled_after_utc={sched} > now", flush=True)
                    continue

            # 2. Quota gate for YouTube
            needs_yt = plat in ("youtube", "both")
            cost_units = 1650 if job.get("drive_thumb") else 1600
            if needs_yt:
                if day_rec["uploads"] >= MAX_YT_PER_DAY or (day_rec["units"] + cost_units) > MAX_YT_UNITS_PER_DAY:
                    print(
                        f"[defer] {job_id}: YT quota guard reached for {qday} "
                        f"({day_rec['uploads']}/{MAX_YT_PER_DAY} uploads, {day_rec['units']}/{MAX_YT_UNITS_PER_DAY} units)",
                        flush=True,
                    )
                    continue

                # 3. Duplicate guard
                recent = yt_recent_titles(job["yt_channel"])
                if norm_title(job.get("title", "")) in recent:
                    print(f"[dedup] {job_id}: title already live on {job['yt_channel']}, marking done!", flush=True)
                    if not DRY_RUN:
                        job["result"] = {"status": "skipped_duplicate_live", "checked_at": now_utc.isoformat()}
                        done_local = os.path.join(td, f"done_{fname}")
                        json.dump(job, open(done_local, "w", encoding="utf-8"), indent=2)
                        subprocess.check_call(["rclone", "copyto", done_local, f"{QUEUE_ROOT}/done/{fname}"])
                        subprocess.check_call(["rclone", "deletefile", f"{QUEUE_ROOT}/pending/{fname}"])
                    continue

            if DRY_RUN:
                print(f"[dry-run] READY: {job_id} platform={plat} yt={job.get('yt_channel')} ig={job.get('ig_page')} file={job.get('drive_file') or job.get('gh_release')}", flush=True)
                continue

            # 4. Fetch video (Drive primary, GitHub Release fallback) + optional thumb
            vid_local = os.path.join(td, f"{job_id}_video.mp4")
            if job.get("drive_file"):
                rc = subprocess.run(["rclone", "copyto", job["drive_file"], vid_local]).returncode
                if rc != 0:
                    raise RuntimeError(f"Failed fetching {job['drive_file']}")
            elif job.get("gh_release"):
                rel = job["gh_release"]
                subprocess.check_call([
                    "gh", "release", "download", rel["tag"],
                    "-R", rel.get("repo", "gunwxxr-svg/CONTENT"),
                    "-p", rel.get("pattern", "*.mp4"),
                    "-O", vid_local,
                ])
            else:
                raise RuntimeError(f"Job {job_id} missing drive_file and gh_release")

            thumb_local = None
            if job.get("drive_thumb"):
                thumb_local = os.path.join(td, f"{job_id}_thumb.jpg")
                subprocess.check_call(["rclone", "copyto", job["drive_thumb"], thumb_local])

            cover_local = None
            if job.get("drive_cover"):
                cover_local = os.path.join(td, f"{job_id}_cover.jpg")
                subprocess.check_call(["rclone", "copyto", job["drive_cover"], cover_local])

            # 5. Execute deamon_upload.py cleanly
            cmd = ["python3", UP_SCRIPT, "--platform", plat, "--file", vid_local]
            if needs_yt:
                cmd += ["--channel", job["yt_channel"]]
            if plat in ("instagram", "both"):
                cmd += ["--ig", job["ig_page"]]
            if thumb_local:
                cmd += ["--thumb", thumb_local]
            if cover_local:
                cmd += ["--cover", cover_local]
            if job.get("title"):
                cmd += ["--title", job["title"]]
            if job.get("description"):
                cmd += ["--description", job["description"]]
            if job.get("caption"):
                cmd += ["--caption", job["caption"]]
            if job.get("tags"):
                cmd += ["--tags", job["tags"]]
            if job.get("category"):
                cmd += ["--category", str(job["category"])]
            cmd += ["--privacy", job.get("privacy", "public")]
            if job.get("shorts"):
                cmd.append("--shorts")
            if job.get("backup_drive", True):
                cmd.append("--backup-drive")

            print(f"[upload] Executing {job_id}...", flush=True)
            res = subprocess.run(cmd, capture_output=True, text=True)
            print(res.stdout, flush=True)
            if res.stderr:
                print(res.stderr, file=sys.stderr, flush=True)
            if res.returncode != 0:
                print(f"[error] {job_id} exited with {res.returncode}; leaving in pending for retry.", flush=True)
                continue

            parsed = json.loads(res.stdout)
            if needs_yt:
                day_rec["uploads"] += 1
                day_rec["units"] += cost_units
                yt_entry = next((x for x in parsed if isinstance(x, dict) and x.get("platform") == "youtube"), {})
                day_rec["videos"].append({"job_id": job_id, "channel": job.get("yt_channel"), "video_id": yt_entry.get("video_id")})
                save_ledger(ledger, td)

            job["result"] = {"status": "published", "published_at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "output": parsed}
            done_local = os.path.join(td, f"done_{fname}")
            json.dump(job, open(done_local, "w", encoding="utf-8"), indent=2)
            subprocess.check_call(["rclone", "copyto", done_local, f"{QUEUE_ROOT}/done/{fname}"])
            subprocess.check_call(["rclone", "deletefile", f"{QUEUE_ROOT}/pending/{fname}"])
            print(f"[done] {job_id} moved to pending -> done!", flush=True)

    return 0


if __name__ == "__main__":
    sys.exit(main())
