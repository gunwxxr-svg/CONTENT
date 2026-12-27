"""OPT-IN NON-COMMERCIAL R&D ONLY mocap fetcher (Bandai Namco DS1/DS2 & Ubisoft LAFAN1).

WARNING:
  - Bandai Namco Motion Dataset: CC BY-NC 4.0 (NON-COMMERCIAL ONLY!)
  - Ubisoft LAFAN1 Dataset:      CC BY-NC-ND 4.0 (NON-COMMERCIAL, NO-DERIVATIVES!)
  NEVER use files downloaded by this script in monetized YouTube/Instagram uploads!
  For commercial videos, use ONLY `animations/open_mocap/` (CMU 95 + Quaternius CC0 46)
  and your own Mixamo FBX clips.

Usage (explicitly opt-in for local R&D tests only):
  python3 scripts/fetch_nc_test_mocap.py --i-understand-non-commercial-only --out animations/nc_test_only
"""
import argparse
import os
import shutil
import urllib.request
import zipfile

SOURCES = {
    "bandai_ds1_info": "https://raw.githubusercontent.com/BandaiNamcoResearchInc/Bandai-Namco-Research-Motiondataset/master/dataset/Bandai-Namco-Research-Motiondataset-1/README.md",
    "bandai_ds1_license": "https://raw.githubusercontent.com/BandaiNamcoResearchInc/Bandai-Namco-Research-Motiondataset/master/dataset/Bandai-Namco-Research-Motiondataset-1/LICENSE",
    "lafan1_zip": "https://github.com/ubisoft/ubisoft-laforge-animation-dataset/raw/master/lafan1/lafan1.zip",
    "lafan1_license": "https://raw.githubusercontent.com/ubisoft/ubisoft-laforge-animation-dataset/master/license.txt",
}


def download(url: str, dest: str) -> int:
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "relatefiles-nc-test/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)
    return os.path.getsize(dest)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--i-understand-non-commercial-only", action="store_true", required=True)
    p.add_argument("--out", default="animations/nc_test_only")
    args = p.parse_args()

    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "NON_COMMERCIAL_TEST_ONLY.txt"), "w") as f:
        f.write(
            "DO NOT USE IN MONETIZED YOUTUBE/INSTAGRAM UPLOADS!\n"
            "Bandai Namco = CC BY-NC 4.0 | Ubisoft LAFAN1 = CC BY-NC-ND 4.0\n"
            "Local R&D / retargeting experiments ONLY.\n"
        )

    for name, url in SOURCES.items():
        ext = os.path.splitext(url)[1] or ".txt"
        dest = os.path.join(args.out, f"{name}{ext}")
        try:
            sz = download(url, dest)
            print(f"[NC-TEST] {name}: {sz/1024/1024:.2f} MB", flush=True)
            if ext == ".zip":
                with zipfile.ZipFile(dest) as z:
                    z.extractall(os.path.join(args.out, name.replace("_zip", "")))
        except Exception as e:
            print(f"[NC-TEST WARN] {name}: {e}", flush=True)

    print(
        "[NC-TEST DONE] Note: Bandai Namco full BVH zips are hosted via Git LFS inside their repo:\n"
        "  git clone --depth 1 https://github.com/BandaiNamcoResearchInc/Bandai-Namco-Research-Motiondataset.git\n"
        "  (Keep STRICTLY separate from commercial uploads!)",
        flush=True,
    )


if __name__ == "__main__":
    main()
