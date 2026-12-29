"""Fetch 5 real CC0 Poly Haven PBR texture sets (Diffuse, Normal, Roughness) for the 3D Bazaar."""
import json
import os
import urllib.request

UA = "BazaarUltraPBR/1.0 (CC0 Poly Haven asset loader)"
ASSETS = {
    "cobble": ["cobblestone_floor_04", "cobblestone_paving", "stone_paving"],
    "plaster": ["yellow_plaster", "sandstone_cracks", "beige_wall_001"],
    "wood": ["dark_wooden_planks", "weathered_planks", "wood_table"],
    "terracotta": ["clay_roof_tiles_02", "red_brick_03", "roof_tiles_14"],
    "burlap": ["hessian_230", "fabric_pattern_07", "jute_sack"],
}


def get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def dl(url: str, out_p: str) -> bool:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r, open(out_p, "wb") as f:
            f.write(r.read())
        return os.path.getsize(out_p) > 8192
    except Exception as e:
        print(f"  [DL WARN] {url[:60]}: {e}", flush=True)
        return False


def pick_url(files: dict, keys: list[str], res: str = "1k") -> str:
    for k in keys:
        if k in files and isinstance(files[k], dict):
            node = files[k].get(res) or files[k].get("2k") or next(iter(files[k].values()), {})
            if isinstance(node, dict):
                for fmt in ("jpg", "png"):
                    if fmt in node and isinstance(node[fmt], dict) and node[fmt].get("url"):
                        return node[fmt]["url"]
    return ""


def main():
    out_dir = "public/pbr"
    os.makedirs(out_dir, exist_ok=True)
    manifest = {}
    for slot, cands in ASSETS.items():
        got = {}
        for aid in cands:
            try:
                files = get_json(f"https://api.polyhaven.com/files/{aid}")
            except Exception as e:
                print(f"  [PH MISS] {aid}: {e}", flush=True)
                continue
            d_url = pick_url(files, ["Diffuse", "col_01", "albedo"])
            n_url = pick_url(files, ["nor_gl", "Normal", "nor_dx"])
            r_url = pick_url(files, ["Rough", "roughness"])
            if d_url:
                dp = f"{out_dir}/{slot}_diff.jpg"
                if dl(d_url, dp):
                    got["diff"] = dp
                if n_url:
                    np_ = f"{out_dir}/{slot}_norm.jpg"
                    if dl(n_url, np_):
                        got["norm"] = np_
                if r_url:
                    rp = f"{out_dir}/{slot}_rough.jpg"
                    if dl(r_url, rp):
                        got["rough"] = rp
                print(f"[PBR OK] {slot} <- {aid} ({list(got.keys())})", flush=True)
                break
        manifest[slot] = got
    with open(f"{out_dir}/manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"[PBR DONE] {sum(1 for v in manifest.values() if v)}/{len(ASSETS)} materials fetched!", flush=True)


if __name__ == "__main__":
    main()
