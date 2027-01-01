#!/usr/bin/env python3
"""
DEAMON Unified Content Empire Uploader, Render Dispatcher & Verification CLI.
Reads credentials safely from ~/.config/deamon/, ~/.config/rclone/rclone.conf, ~/.kaggle/kaggle.json,
or GitHub Actions / VM environment variables. Never prints raw secrets.
"""
import argparse
import configparser
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

DEAMON_DIR = os.path.expanduser("~/.config/deamon")
RCLONE_CONF = os.environ.get("RCLONE_CONFIG") or os.path.expanduser("~/.config/rclone/rclone.conf")
YT_JSON = os.path.join(DEAMON_DIR, "youtube_channels.json")
IG_JSON = os.path.join(DEAMON_DIR, "instagram_pages.json")
GH_JSON = os.path.join(DEAMON_DIR, "github_accounts.json")
KAGGLE_JSON = os.path.expanduser("~/.kaggle/kaggle.json")

YT_ALIASES = {
    "1": "UCqJp984SemIefAKweW1JUqg",
    "revangerx": "UCqJp984SemIefAKweW1JUqg",
    "revengerx": "UCqJp984SemIefAKweW1JUqg",
    "revanger": "UCqJp984SemIefAKweW1JUqg",
    "revanger-x": "UCqJp984SemIefAKweW1JUqg",
    "notorious": "UCqJp984SemIefAKweW1JUqg",
    "razpreetwander": "UCqJp984SemIefAKweW1JUqg",
    "2": "UCYdgLK3LQFvsIVjc72KUnqA",
    "xcraftzhindi": "UCYdgLK3LQFvsIVjc72KUnqA",
    "xcraftz-hindi": "UCYdgLK3LQFvsIVjc72KUnqA",
    "xcraftz-ind": "UCYdgLK3LQFvsIVjc72KUnqA",
    "3": "UCsTthrnSkn48EF4DJ7-hI1A",
    "xcraftz": "UCsTthrnSkn48EF4DJ7-hI1A",
    "xcraftzus": "UCsTthrnSkn48EF4DJ7-hI1A",
    "xcraftz-us": "UCsTthrnSkn48EF4DJ7-hI1A",
    "4": "UCg0FkWzKGU3TZ1K8RdckBPA",
    "relatefiles": "UCg0FkWzKGU3TZ1K8RdckBPA",
    "relatedfiles": "UCg0FkWzKGU3TZ1K8RdckBPA",
    "therelatefiles": "UCg0FkWzKGU3TZ1K8RdckBPA",
    "5": "UCLRVclrqwvyS3jhWyelDrNA",
    "exotic": "UCLRVclrqwvyS3jhWyelDrNA",
    "exoticmxsic": "UCLRVclrqwvyS3jhWyelDrNA",
    "6": "UC8MJI8zJVlp1BaSZSTmfoxw",
    "hardtorelate": "UC8MJI8zJVlp1BaSZSTmfoxw",
    "hardtorelatee": "UC8MJI8zJVlp1BaSZSTmfoxw",
    "7": "UC5Oj9Bll3b-bcb6OYe8ivsA",
    "xdfilms": "UC5Oj9Bll3b-bcb6OYe8ivsA",
    "x-d-films": "UC5Oj9Bll3b-bcb6OYe8ivsA",
    "x3dfilms": "UC5Oj9Bll3b-bcb6OYe8ivsA",
    "8": "UCvcFPCV8PGbwRfSTO5JVZ_w",
    "notoriouslive": "UCvcFPCV8PGbwRfSTO5JVZ_w",
    "notorixuslive": "UCvcFPCV8PGbwRfSTO5JVZ_w",
    "zulunx": "UCvcFPCV8PGbwRfSTO5JVZ_w",
    "9": "UCRy9xGuE6zFqIV-LeJHKiIw",
    "pov": "UCRy9xGuE6zFqIV-LeJHKiIw",
    "p0v": "UCRy9xGuE6zFqIV-LeJHKiIw",
    "p0vxme": "UCRy9xGuE6zFqIV-LeJHKiIw",
}

IG_ALIASES = {
    "razpreetwander": "17841464724018857",
    "notorious": "17841464724018857",
    "hardtorelatee": "17841472164622903",
    "hardtorelate": "17841472164622903",
    "revangerx": "17841480792987647",
    "revengerx": "17841480792987647",
    "therelatefiles": "17841452929374802",
    "relatefiles": "17841452929374802",
    "relatedfiles": "17841452929374802",
    "xcraftzhindi": "17841426285296941",
    "xcraftz-hindi": "17841426285296941",
    "xcraftz-ind": "17841426285296941",
    "xcraftzus": "17841450734774222",
    "xcraftz": "17841450734774222",
    "xcraftz-us": "17841450734774222",
    "notorixuslive": "17841439474513754",
    "notoriouslive": "17841439474513754",
    "zulunx": "17841439474513754",
    "x3dfilms": "17841480334424561",
    "xdfilms": "17841480334424561",
    "exoticmxsic": "17841446993863468",
    "p0vxme": "17841409203215911",
    "pov": "17841409203215911",
}


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def load_google_client():
    cid = os.environ.get("YT_CLIENT_ID", "").strip()
    csec = os.environ.get("YT_CLIENT_SECRET", "").strip()
    if cid and csec:
        return cid, csec
    cp = configparser.ConfigParser()
    cp.read(RCLONE_CONF)
    return cp["gdrive"]["client_id"].strip(), cp["gdrive"]["client_secret"].strip()


def load_yt_channels() -> list:
    env_json = os.environ.get("YOUTUBE_CHANNELS_JSON", "").strip()
    if env_json:
        return json.loads(env_json)
    if os.path.exists(YT_JSON):
        return json.load(open(YT_JSON, "r", encoding="utf-8"))
    out = []
    for i in range(1, 20):
        cid = os.environ.get(f"YT_CH{i}_CHANNEL_ID", "").strip()
        rt = os.environ.get(f"YT_CH{i}_REFRESH_TOKEN", "").strip()
        if cid and rt:
            out.append({"channel_id": cid, "refresh_token": rt, "title": f"Channel {i}"})
    return out


def load_ig_pages() -> list:
    env_json = os.environ.get("IG_PAGES_JSON", "").strip()
    if env_json:
        return json.loads(env_json)
    if os.path.exists(IG_JSON):
        return json.load(open(IG_JSON, "r", encoding="utf-8"))
    out = []
    for i in range(1, 20):
        uid = os.environ.get(f"IG_P{i}_USER_ID", "").strip()
        tok = os.environ.get(f"IG_P{i}_TOKEN", "").strip()
        if uid and tok:
            out.append({"ig_user_id": uid, "token": tok, "username": f"page_{i}", "api_endpoint": "graph.facebook.com"})
    return out


def load_r2_config():
    bucket = os.environ.get("R2_BUCKET_NAME", "").strip() or "aceyourexam-media"
    pub = os.environ.get("R2_PUBLIC_BASE_URL", "").strip() or "https://pub-5fbeb9d0cfa748c3be9e4d3d19633874.r2.dev"
    return bucket, pub.rstrip("/")


def resolve_yt_channel(query: str) -> dict:
    channels = load_yt_channels()
    q_low = query.strip().lower()
    target_id = YT_ALIASES.get(q_low) or YT_ALIASES.get(norm(query)) or query.strip()
    for ch in channels:
        if ch.get("channel_id") == target_id:
            return ch
    q_norm = norm(query)
    for ch in channels:
        if norm(ch.get("title", "")) == q_norm:
            return ch
    for ch in channels:
        if q_norm and q_norm in norm(ch.get("title", "")):
            return ch
    raise SystemExit(f"Unknown YouTube channel '{query}'. Run --list to see valid channels/aliases.")


def resolve_ig_page(query: str) -> dict:
    pages = load_ig_pages()
    q_low = query.strip().lower()
    target_id = IG_ALIASES.get(q_low) or IG_ALIASES.get(norm(query)) or query.strip()
    for p in pages:
        if p.get("ig_user_id") == target_id or norm(p.get("username", "")) == norm(query):
            if p.get("api_endpoint") != "graph.facebook.com":
                raise SystemExit(
                    f"Instagram page '{p.get('username')}' ({p.get('ig_user_id')}) is currently unverified "
                    f"(link Facebook Page + regenerate token first)."
                )
            return p
    raise SystemExit(
        f"Instagram page '{query}' has no active token yet. Verified pages: "
        + ", ".join(p["username"] for p in pages if p.get("api_endpoint") == "graph.facebook.com")
    )


def yt_access_token(refresh_token: str) -> str:
    cid, csec = load_google_client()
    body = urllib.parse.urlencode({
        "client_id": cid,
        "client_secret": csec,
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
    }).encode("utf-8")
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=body)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))["access_token"]


def upload_youtube(args) -> dict:
    if not args.file or not os.path.isfile(args.file):
        raise SystemExit(f"Video file not found: {args.file}")
    ch = resolve_yt_channel(args.channel)
    token = yt_access_token(ch["refresh_token"])

    desc = args.description or ""
    if args.shorts and "#shorts" not in desc.lower():
        desc = (desc + "\n\n#Shorts").strip()
    tags = [t.strip() for t in (args.tags or "").split(",") if t.strip()]

    status_obj = {"privacyStatus": args.privacy}
    if args.publish_at:
        status_obj["privacyStatus"] = "private"
        status_obj["publishAt"] = args.publish_at
    if args.made_for_kids:
        status_obj["selfDeclaredMadeForKids"] = True
    else:
        status_obj["selfDeclaredMadeForKids"] = False

    meta = {
        "snippet": {
            "title": args.title[:100],
            "description": desc,
            "categoryId": args.category or "24",
            **({"tags": tags} if tags else {}),
        },
        "status": status_obj,
    }
    file_size = os.path.getsize(args.file)
    init_req = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=json.dumps(meta).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(file_size),
            "X-Upload-Content-Type": "video/*",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(init_req, timeout=30) as r:
            upload_url = r.headers["Location"]
    except urllib.error.HTTPError as he:
        raise SystemExit(f"YouTube upload init failed HTTP {he.code}: {he.read().decode('utf-8', 'replace')}")

    # Stream upload via curl for reliable chunking on large files without buffering in Python RAM
    import tempfile
    tmp_out = os.path.join(tempfile.gettempdir(), f"deamon_yt_resp_{uuid.uuid4().hex}.json")
    try:
        cmd = [
            "curl", "-4", "-fsS", "-X", "PUT",
            "-H", f"Authorization: Bearer {token}",
            "-H", "Content-Type: video/*",
            "--upload-file", args.file,
            "-o", tmp_out,
            upload_url,
        ]
        subprocess.check_call(cmd)
        resp = json.load(open(tmp_out, "r", encoding="utf-8"))
    finally:
        if os.path.exists(tmp_out):
            os.remove(tmp_out)

    vid = resp.get("id", "")
    thumb_ok = None
    if args.thumb and os.path.isfile(args.thumb) and vid:
        t_cmd = [
            "curl", "-4", "-fsS", "-X", "POST",
            "-H", f"Authorization: Bearer {token}",
            "-H", "Content-Type: image/jpeg" if args.thumb.lower().endswith((".jpg", ".jpeg")) else "Content-Type: image/png",
            "--data-binary", f"@{args.thumb}",
            f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}",
        ]
        thumb_ok = subprocess.run(t_cmd, capture_output=True).returncode == 0

    return {
        "platform": "youtube",
        "channel_title": " ".join((ch.get("title") or "").split()),
        "channel_id": ch["channel_id"],
        "video_id": vid,
        "url": f"https://youtu.be/{vid}" if vid else "",
        "privacy": status_obj["privacyStatus"],
        "publish_at": args.publish_at or "",
        "thumbnail_set": thumb_ok,
    }


def upload_instagram(args) -> dict:
    page = resolve_ig_page(args.ig)
    ig_id = page["ig_user_id"]
    tok = page["token"]
    bucket, pub_base = load_r2_config()

    staged_key = None
    staged_cover_key = None
    video_url = (args.video_url or "").strip()
    if not video_url:
        if not args.file or not os.path.isfile(args.file):
            raise SystemExit("Provide --file or --video-url for Instagram Reel upload.")
        ext = os.path.splitext(args.file)[1] or ".mp4"
        staged_key = f"reels/{int(time.time())}_{uuid.uuid4().hex[:8]}{ext}"
        subprocess.check_call(["rclone", "copyto", args.file, f"r2:{bucket}/{staged_key}"])
        video_url = f"{pub_base}/{staged_key}"

    cover_url = (getattr(args, "cover_url", "") or "").strip()
    cover_file = (getattr(args, "cover", "") or "").strip()
    if not cover_url and cover_file and os.path.isfile(cover_file):
        c_ext = os.path.splitext(cover_file)[1] or ".jpg"
        staged_cover_key = f"covers/{int(time.time())}_{uuid.uuid4().hex[:8]}{c_ext}"
        subprocess.check_call(["rclone", "copyto", cover_file, f"r2:{bucket}/{staged_cover_key}"])
        cover_url = f"{pub_base}/{staged_cover_key}"

    try:
        caption = (args.caption or args.description or args.title or "").strip()
        params = {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": "true",
            "access_token": tok,
        }
        if cover_url:
            params["cover_url"] = cover_url
        elif args.thumb_offset_ms:
            params["thumb_offset"] = str(args.thumb_offset_ms)

        create_req = urllib.request.Request(
            f"https://graph.facebook.com/v21.0/{ig_id}/media",
            data=urllib.parse.urlencode(params).encode("utf-8"),
            method="POST",
        )
        try:
            with urllib.request.urlopen(create_req, timeout=30) as r:
                creation_id = json.loads(r.read().decode("utf-8"))["id"]
        except urllib.error.HTTPError as he:
            raise SystemExit(f"IG container creation failed HTTP {he.code}: {he.read().decode('utf-8', 'replace')}")

        # Poll container processing status
        status_code = "IN_PROGRESS"
        for _ in range(45):
            time.sleep(4)
            qs = urllib.parse.urlencode({"fields": "status_code,status", "access_token": tok})
            with urllib.request.urlopen(f"https://graph.facebook.com/v21.0/{creation_id}?{qs}", timeout=20) as r:
                st = json.loads(r.read().decode("utf-8"))
            status_code = st.get("status_code", "")
            if status_code == "FINISHED":
                break
            if status_code in ("ERROR", "EXPIRED"):
                raise SystemExit(f"IG container processing failed: {st}")

        if status_code != "FINISHED":
            raise SystemExit(f"IG container timed out (last status={status_code}, id={creation_id})")

        pub_req = urllib.request.Request(
            f"https://graph.facebook.com/v21.0/{ig_id}/media_publish",
            data=urllib.parse.urlencode({"creation_id": creation_id, "access_token": tok}).encode("utf-8"),
            method="POST",
        )
        try:
            with urllib.request.urlopen(pub_req, timeout=30) as r:
                media_id = json.loads(r.read().decode("utf-8"))["id"]
        except urllib.error.HTTPError as he:
            raise SystemExit(f"IG media_publish failed HTTP {he.code}: {he.read().decode('utf-8', 'replace')}")

        return {
            "platform": "instagram",
            "username": page["username"],
            "ig_user_id": ig_id,
            "media_id": media_id,
            "creation_id": creation_id,
            "cover_set": bool(cover_url),
            "r2_temp_cleaned": bool(staged_key and not args.keep_r2),
        }
    finally:
        if staged_key and not args.keep_r2:
            subprocess.run(["rclone", "deletefile", f"r2:{bucket}/{staged_key}"], capture_output=True)
        if staged_cover_key and not args.keep_r2:
            subprocess.run(["rclone", "deletefile", f"r2:{bucket}/{staged_cover_key}"], capture_output=True)


def backup_to_drive(file_path: str, tag: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", (tag or "general").strip()).strip("-") or "general"
    name = os.path.basename(file_path)
    dest = f"gdrive:DEAMON/{slug}/published/{name}"
    subprocess.check_call(["rclone", "copyto", file_path, dest])
    return dest


def dispatch_github(args) -> dict:
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    if not tok and os.path.exists(GH_JSON):
        accts = json.load(open(GH_JSON, "r", encoding="utf-8"))
        acct = accts.get(args.account or "gunwxxr-svg") or next(iter(accts.values()))
        tok = acct["token"]
    if not tok:
        creds = os.path.expanduser("~/.git-credentials")
        if os.path.exists(creds):
            tok = open(creds).read().strip().split("://")[1].split("@")[0].split(":")[-1]
    if not tok:
        raise SystemExit("No GitHub token available")
    inputs = json.loads(args.inputs or "{}")
    payload = {"ref": args.ref or "main", "inputs": inputs}
    req = urllib.request.Request(
        f"https://api.github.com/repos/{args.repo}/actions/workflows/{args.workflow}/dispatches",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"token {tok}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return {"dispatched": True, "repo": args.repo, "workflow": args.workflow, "ref": payload["ref"], "status": r.status}


def cmd_list():
    yt = load_yt_channels()
    ig = load_ig_pages()
    out = {
        "youtube_channels": [
            {"slot": i + 1, "title": " ".join((c.get("title") or "").split()), "channel_id": c["channel_id"], "email": c.get("email", "")}
            for i, c in enumerate(yt)
        ],
        "instagram_pages": [
            {"username": p["username"], "ig_user_id": p["ig_user_id"], "ready": p.get("api_endpoint") == "graph.facebook.com", "expires": p.get("expires_at", "")}
            for p in ig
        ],
        "storage": {"drive": "gdrive:DEAMON", "r2_bucket": load_r2_config()[0], "r2_public_base": load_r2_config()[1]},
        "kaggle": {"user": json.load(open(KAGGLE_JSON))["username"] if os.path.exists(KAGGLE_JSON) else "unconfigured"},
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))


def cmd_check():
    res = {"youtube": [], "instagram": [], "rclone": {}, "kaggle": {}}
    for c in load_yt_channels():
        try:
            tok = yt_access_token(c["refresh_token"])
            res["youtube"].append({"title": " ".join((c.get("title") or "").split()), "channel_id": c["channel_id"], "ok": bool(tok)})
        except Exception as e:
            res["youtube"].append({"title": c.get("title", ""), "channel_id": c["channel_id"], "ok": False, "err": str(e)})
    for p in load_ig_pages():
        if p.get("api_endpoint") != "graph.facebook.com":
            res["instagram"].append({"username": p["username"], "ig_user_id": p["ig_user_id"], "ok": False, "note": "unlinked"})
            continue
        try:
            qs = urllib.parse.urlencode({"access_token": p["token"]})
            with urllib.request.urlopen(f"https://graph.facebook.com/v21.0/{p['ig_user_id']}/content_publishing_limit?{qs}", timeout=15) as r:
                d = json.loads(r.read().decode("utf-8"))
            res["instagram"].append({"username": p["username"], "ig_user_id": p["ig_user_id"], "ok": True, "quota": d.get("data")})
        except Exception as e:
            res["instagram"].append({"username": p["username"], "ig_user_id": p["ig_user_id"], "ok": False, "err": str(e)})
    res["rclone"]["remotes"] = subprocess.run(["rclone", "listremotes"], capture_output=True, text=True).stdout.strip().splitlines()
    if os.path.exists(KAGGLE_JSON):
        k = json.load(open(KAGGLE_JSON))
        kc = subprocess.run(["curl", "-4", "-fsS", "-u", f"{k['username']}:{k['key']}", f"https://www.kaggle.com/api/v1/kernels/list?user={k['username']}&pageSize=1"], capture_output=True)
        res["kaggle"] = {"username": k["username"], "ok": kc.returncode == 0}
    print(json.dumps(res, indent=2, ensure_ascii=False))


def main():
    p = argparse.ArgumentParser(description="DEAMON Content Empire Uploader & Dispatcher")
    p.add_argument("--list", action="store_true", help="List all configured YT channels, IG pages, Drive/R2, Kaggle")
    p.add_argument("--check", action="store_true", help="Verify live health of all YT, IG, Drive/R2, and Kaggle creds")
    p.add_argument("--platform", choices=["youtube", "instagram", "both"], help="Upload destination")
    p.add_argument("--channel", help="YouTube channel alias/id/slot (e.g. relatefiles, xdfilms, xcraftz, revangerx, xcraftzhindi, hardtorelate, notorixuslive, pov)")
    p.add_argument("--ig", help="Instagram username/alias/id (e.g. therelatefiles, razpreetwander, hardtorelatee, revangerx, xcraftzhindi, xcraftzus, notorixuslive)")
    p.add_argument("--file", help="Local video file (.mp4/.mov)")
    p.add_argument("--video-url", help="Optional public HTTPS MP4 URL for IG (skips R2 staging)")
    p.add_argument("--title", default="DEAMON Automated Upload")
    p.add_argument("--description", default="")
    p.add_argument("--caption", default="")
    p.add_argument("--tags", default="")
    p.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    p.add_argument("--shorts", action="store_true")
    p.add_argument("--publish-at", default="", help="RFC3339 schedule timestamp e.g. 2027-01-02T15:10:00Z")
    p.add_argument("--category", default="24")
    p.add_argument("--thumb", default="", help="Thumbnail image path for YouTube")
    p.add_argument("--cover", default="", help="Custom vertical JPEG cover image path for Instagram Reel (cover_url)")
    p.add_argument("--cover-url", default="", help="Optional public HTTPS JPEG URL for Instagram Reel cover_url")
    p.add_argument("--thumb-offset-ms", type=int, default=0)
    p.add_argument("--made-for-kids", action="store_true")
    p.add_argument("--keep-r2", action="store_true", help="Keep staged MP4 on Cloudflare R2 after IG publish")
    p.add_argument("--backup-drive", action="store_true", help="Also archive video to gdrive:DEAMON/<channel>/published/")
    p.add_argument("--dispatch-gh", action="store_true", help="Trigger a GitHub Actions workflow")
    p.add_argument("--repo", default="gunwxxr-svg/CONTENT")
    p.add_argument("--workflow", default="")
    p.add_argument("--ref", default="main")
    p.add_argument("--inputs", default="{}")
    p.add_argument("--account", default="gunwxxr-svg")
    args = p.parse_args()

    if args.list:
        cmd_list()
        return
    if args.check:
        cmd_check()
        return
    if args.dispatch_gh:
        if not args.workflow:
            raise SystemExit("--workflow is required with --dispatch-gh")
        print(json.dumps(dispatch_github(args), indent=2))
        return
    if not args.platform:
        p.print_help()
        return

    results = []
    if args.platform in ("youtube", "both"):
        if not args.channel:
            raise SystemExit("--channel required for YouTube upload")
        results.append(upload_youtube(args))
    if args.platform in ("instagram", "both"):
        if not args.ig:
            raise SystemExit("--ig required for Instagram upload")
        results.append(upload_instagram(args))
    if args.backup_drive and args.file:
        tag = args.channel or args.ig or "general"
        results.append({"drive_backup": backup_to_drive(args.file, tag)})
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
