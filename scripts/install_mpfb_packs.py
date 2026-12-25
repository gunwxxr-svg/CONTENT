"""Install MPFB2 Blender extension and MakeHuman CC0 Asset Packs cleanly (headless CI).

Downloads only official CC0 packs from extensions.blender.org and files.makehumancommunity.org,
installs MPFB2 into Blender via CLI, and unzips asset packs into MPFB's user data directory.

Intended for GitHub Actions (with actions/cache) or Linux/Colab setups.
Usage:
  python3 scripts/install_mpfb_packs.py --blender blender --version 5.2 --profile core
  python3 scripts/install_mpfb_packs.py --blender blender --version 5.2 --profile full
"""
import argparse
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

MPFB_EXT_URL = (
    "https://extensions.blender.org/download/"
    "sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/"
    "add-on-mpfb-v2.0.18.zip"
)

# Verified live CC0 MakeHuman asset packs (official files.makehumancommunity.org)
CORE_PACKS = {
    "makehuman_system_assets": "https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip",
    "faceunits01": "https://files.makehumancommunity.org/functional/faceunits01.zip",
    "hair01": "https://files.makehumancommunity.org/asset_packs/hair01/hair01_cc0.zip",
    "shirts01": "https://files.makehumancommunity.org/asset_packs/shirts01/shirts01_cc0.zip",
    "pants01": "https://files.makehumancommunity.org/asset_packs/pants01/pants01_cc0.zip",
    "shoes01": "https://files.makehumancommunity.org/asset_packs/shoes01/shoes01_cc0.zip",
    "poses01": "https://files.makehumancommunity.org/asset_packs/poses01/poses01_cc0.zip",
}

EXTRA_PACKS = {
    "suits01": "https://files.makehumancommunity.org/asset_packs/suits01/suits01_cc0.zip",
    "hats01": "https://files.makehumancommunity.org/asset_packs/hats01/hats01_cc0.zip",
    "dress01": "https://files.makehumancommunity.org/asset_packs/dress01/dress01_cc0.zip",
    "poses02": "https://files.makehumancommunity.org/asset_packs/poses02/poses02_cc0.zip",
}


def download(url: str, dest: str) -> None:
    if os.path.exists(dest) and os.path.getsize(dest) > 1024:
        print(f"SKIP download (exists): {os.path.basename(dest)}", flush=True)
        return
    print(f"Downloading {os.path.basename(dest)} ...", flush=True)
    req = urllib.request.Request(url, headers={"User-Agent": "x-d-films-ci/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)
    print(f"  saved {os.path.getsize(dest) / (1024*1024):.1f} MB", flush=True)


def install_mpfb_extension(blender_bin: str, zip_path: str) -> None:
    print(f"Installing MPFB2 extension via {blender_bin}...", flush=True)
    subprocess.check_call([
        blender_bin, "--command", "extension", "install-file",
        "-r", "user_default", "-e", zip_path,
    ])


def detect_mpfb_data_dir(major_minor: str) -> str:
    home = os.path.expanduser("~")
    candidates = [
        os.path.join(home, ".config", "blender", major_minor, "extensions", "user_default", "mpfb", "data"),
        os.path.join(home, ".config", "blender", major_minor, "scripts", "addons", "mpfb", "data"),
    ]
    for c in candidates:
        if os.path.isdir(os.path.dirname(c)):
            os.makedirs(c, exist_ok=True)
            return c
    target = candidates[0]
    os.makedirs(target, exist_ok=True)
    return target


def extract_pack(zip_path: str, data_dir: str, marker_dir: str, name: str) -> None:
    marker = os.path.join(marker_dir, f".installed_{name}")
    if os.path.exists(marker):
        print(f"SKIP extract ({name} already installed)", flush=True)
        return
    print(f"Extracting {name} -> {data_dir}", flush=True)
    with zipfile.ZipFile(zip_path, "r") as z:
        z.extractall(data_dir)
    os.makedirs(marker_dir, exist_ok=True)
    with open(marker, "w") as f:
        f.write("ok\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Install MPFB2 + MakeHuman CC0 packs")
    parser.add_argument("--blender", default="blender", help="Blender executable path")
    parser.add_argument("--version", default="5.2", help="Blender major.minor (e.g. 5.2, 5.3)")
    parser.add_argument("--profile", choices=("core", "full"), default="core")
    parser.add_argument("--cache-dir", default=os.path.expanduser("~/.cache/mpfb_packs"))
    args = parser.parse_args()

    os.makedirs(args.cache_dir, exist_ok=True)
    zips_dir = os.path.join(args.cache_dir, "zips")
    markers_dir = os.path.join(args.cache_dir, "markers")
    os.makedirs(zips_dir, exist_ok=True)

    # 1. Install MPFB2 extension
    ext_zip = os.path.join(zips_dir, "add-on-mpfb-v2.0.18.zip")
    download(MPFB_EXT_URL, ext_zip)
    install_mpfb_extension(args.blender, ext_zip)

    # 2. Download & extract CC0 packs into MPFB user data dir
    data_dir = detect_mpfb_data_dir(args.version)
    packs = dict(CORE_PACKS)
    if args.profile == "full":
        packs.update(EXTRA_PACKS)

    for name, url in packs.items():
        zp = os.path.join(zips_dir, os.path.basename(url))
        download(url, zp)
        extract_pack(zp, data_dir, markers_dir, name)
        # Keep cached extracted data clean (remove zip to save cache quota)
        if os.path.exists(zp):
            os.remove(zp)

    print(f"MPFB2 + {len(packs)} CC0 asset packs ready in {data_dir}", flush=True)


if __name__ == "__main__":
    main()
