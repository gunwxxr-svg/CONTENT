"""Upload a video straight to a GitHub Release for ZulunX Live (zero git history bloat!).

Requires GH_TOKEN or GITHUB_TOKEN in environment.
Usage:
  GH_TOKEN=... python3 scripts/upload_release_video.py --file my_video.mp4 --tag zulunx-ep01
"""
import argparse
import os
import subprocess
import sys


def main() -> None:
    p = argparse.ArgumentParser(description="Upload video MP4 to a GitHub Release for ZulunX Live")
    p.add_argument("--repo", default="gunwxxr-svg/CONTENT")
    p.add_argument("--tag", required=True, help="Release tag (e.g. zulunx-ep01)")
    p.add_argument("--file", required=True, help="Local path to MP4/MOV/MKV file")
    p.add_argument("--asset-name", default="video.mp4", help="Asset name inside the release")
    args = p.parse_args()

    if not os.path.isfile(args.file):
        raise SystemExit(f"File not found: {args.file}")

    # Create release if it does not already exist
    check = subprocess.run(
        ["gh", "release", "view", args.tag, "-R", args.repo],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    if check.returncode != 0:
        print(f"Creating release '{args.tag}' on {args.repo}...")
        subprocess.check_call([
            "gh", "release", "create", args.tag, "-R", args.repo,
            "--title", f"ZulunX Live Video ({args.tag})",
            "--notes", "Release asset for ZulunX YouTube Live streaming.",
        ])

    # Upload (clobber if same name already exists)
    size_mb = os.path.getsize(args.file) / (1024 * 1024)
    print(f"Uploading {args.file} ({size_mb:.2f} MB) -> {args.repo}@{args.tag}/{args.asset_name}...")
    subprocess.check_call([
        "gh", "release", "upload", args.tag, f"{args.file}#{args.asset_name}",
        "-R", args.repo, "--clobber",
    ])
    print(f"DONE! Stream anytime via ZulunX Live workflow with source_repo={args.repo} release_tag={args.tag}")


if __name__ == "__main__":
    main()
