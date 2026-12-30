"""Fetch the scanned rocks, trees, ground and skies the sets are built from (Poly Haven, public domain CC0, free, no account).

python scripts/scans.py           fetch what is missing, checked against the checksums in assets/scans.json
python scripts/scans.py --list    rewrite assets/scans.json from Poly Haven (after adding a piece to WANT)
Only plain downloads: nothing about you or your videos is sent.
"""
import hashlib
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIST, LIB = ROOT / "assets" / "scans.json", ROOT / "data" / "scans"
WANT = {
    "sky": ("2k", ["misty_pines", "belfast_sunset_puresky", "qwantani_dusk_2_puresky", "qwantani_sunset_puresky", "table_mountain_1_puresky"]),
    "night sky": ("4k", ["rogland_clear_night"]),
    "surface": ("2k", ["forest_leaves_03", "forest_ground_04", "mossy_rock", "river_small_rocks", "large_sandstone_blocks_01", "cliff_side", "dark_rock", "burned_ground_01", "dry_ground_rocks", "mud_cracked_dry_riverbed_002", "brown_mud_03", "rock_face_03", "sandy_gravel_02", "gravelly_sand", "rock_face", "rock_face_04", "rusty_metal_04", "worn_plaster_wall", "old_wood_floor", "aerial_sand", "snow_01", "snow_02", "weathered_plank_siding", "gingham_check", "velour_velvet", "white_stucco", "asphalt_02", "decrepit_wallpaper"]),
    "model": ("1k", ["tree_stump_01", "wooden_axe_03", "wooden_bucket_01", "painted_wooden_chair_01", "vintage_oil_lamp", "tree_small_02", "wooden_ladder", "rock_moss_set_01", "rock_moss_set_02", "fir_tree_01", "fir_sapling_medium", "fern_02", "dead_tree_trunk_02", "grass_medium_01", "wooden_crate_02", "namaqualand_boulders_01", "namaqualand_rocks_01", "namaqualand_boulder_03", "namaqualand_boulder_04", "namaqualand_boulder_06", "rock_07", "wild_rooibos_bush", "metal_office_desk", "Barrel_01", "barrel_03", "modular_industrial_pipes_01", "portable_generator", "magnifying_glass_01", "book_encyclopedia_set_01", "worn_metal_rack", "Camera_01", "cardboard_box_01", "trowel_01", "stone_fire_pit", "dry_branches_medium_01", "brass_pot_01", "tea_set_01", "cross_pein_hammer", "Lantern_01", "binder_notebook", "security_camera_01", "television_02", "classic_laptop", "plastic_thermos", "vintage_binocular", "retro_multimeter"]),
    "large model": ("2k", ["rock_face_02"]),
}


def get(url):
    err = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "scan-fetch/1.0"}), timeout=120) as r:
                return r.read()
        except OSError as e:
            err = e
    raise err


def listing():
    out = {}
    for kind, (res, names) in WANT.items():
        for a in names:
            f = json.loads(get("https://api.polyhaven.com/files/" + a))
            if kind.endswith("sky"):
                got = {f"{a}/{a}.hdr": f["hdri"][res]["hdr"]}
            elif kind == "surface":
                got = {}
                for q in ("Diffuse", "Rough", "Displacement"):
                    e = f[q][res].get("jpg") or f[q][res]["png"]
                    got[f"{a}/{q}{Path(e['url']).suffix}"] = e
            else:
                e = f["blend"][res]["blend"]
                got = {f"{a}/{a}.blend": e, **{f"{a}/{p}": x for p, x in e.get("include", {}).items()}}
            out.update({p: {"url": e["url"], "md5": e["md5"], "size": e["size"]} for p, e in got.items()})
    return out


def fetch(item, lib=LIB):
    path, e = item
    dst = (lib / path).resolve()
    if lib.resolve() not in dst.parents or not e["url"].startswith("https://dl.polyhaven.org/"):
        raise ValueError(f"Not a scan file: {path}")
    if dst.exists() and dst.stat().st_size == e["size"]:
        return 0
    b = get(e["url"])
    if hashlib.md5(b).hexdigest() != e["md5"]:
        raise ValueError(f"{path} arrived damaged")
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".part")
    tmp.write_bytes(b)
    os.replace(tmp, dst)
    return len(b)


def main():
    if "--list" in sys.argv:
        LIST.write_text(json.dumps(listing(), indent=1, sort_keys=True) + "\n")
    files = json.loads(LIST.read_text())
    todo = {p: e for p, e in files.items() if not (LIB / p).exists() or (LIB / p).stat().st_size != e["size"]}
    if todo:
        print(f"Fetching {len(todo)} scanned rocks, trees and skies ({sum(e['size'] for e in todo.values()) / 1e6:.0f} MB)", flush=True)
    with ThreadPoolExecutor(6) as pool:
        for _ in pool.map(fetch, todo.items()):
            pass
    print(f"Scans ready: {len(files)} files, {sum(e['size'] for e in files.values()) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
