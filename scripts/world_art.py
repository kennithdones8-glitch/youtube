"""Make the dashboard's pictures: one still of every 3D set, and the colour of its light.

uv run python scripts/world_art.py [scene ...]     no names: only the sets that have no picture yet. About 25 seconds each.
The places and people of the comedy channels are called at_kitchen, who_mom and so on; name them to make them again.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from ufiles import comedy, config

OUT = config.ROOT / "assets" / "worlds"
PARAMS = {"jelly_ocean": {"show": "many"}, "temple": {"time": "sunset"}, "ancient_ship": {"mood": "storm"}, "dinosaur_valley": {"animal": "trex"}, "desert_dig": {"time": "day"},
          "map_flyover": {"place": "Crete", "lat": 35.2, "lon": 24.9, "span": 12}, "jelly_change": {"step": "polyp"}, "big_ear": {"time": "night", "signal": "yes"}, "radio_room": {"signal": "loud"},
          "hydrogen": {"show": "cloud"}, "dance_street": {"dancers": "many", "time": "dusk"}, "dance_canal": {"dancers": "few", "time": "day"}, "dance_stage": {"state": "full"}}


def params(name):
    """The view chosen above, or the first choice that the catalog lists for each setting."""
    first = {k: v.split("|")[0].strip() for k, v in (config.CATALOG["templates"][name].get("params") or {}).items() if isinstance(v, str) and "|" in v}
    return PARAMS.get(name) or first


def render(name, folder, seed):
    f = Path(folder) / f"{name}.json"
    f.write_text(json.dumps(dict(template=name, params=params(name), move=config.CATALOG["templates"][name]["moves"][0], amount=1, seed=seed, frames=100, fps=30, step=1, width=540, height=960,
                                 samples=16, engine="cycles", only=[60], out=str(Path(folder) / name), look="real", host=dict(front=False, action="walk", mood="curious", meow=None), cuts=[[0, "main"]])))
    subprocess.run([config.blender_python(), str(config.ROOT / "blender" / "render.py"), str(f)], check=True, stdout=subprocess.DEVNULL)
    return Path(folder) / name / "00060.png"


TWO = {"kitchen": ("mom", "jay"), "burger": ("boss", "moose"), "classroom": ("teacher", "jay"), "store": ("moose", "nia"), "street": ("moose", "pip"), "car": ("moose", "jay"), "bedroom": ("jay", "moose"), "living_room": ("moose", "jay"), "gym": ("coach", "moose"), "hallway": ("ollie", "nia")}


def comic(name, folder, seed):
    """at_kitchen: a place with two people in it. who_mom: a portrait."""
    kind, _, key = name.partition("_")
    place = key if kind == "at" else "living_room"
    folks = TWO[place] if kind == "at" else (key,)
    at = comedy.seats(place, folks)
    cast = [{"who": w, "at": at[w], "act": a, "mood": m, "look": next((o for o in folks if o != w), "camera")} for w, a, m in zip(folks, ("hips", "crossed") if kind == "at" else ("idle",), ("proud", "deadpan") if kind == "at" else (comedy.SELF.get(key, "neutral"),))]
    f = Path(folder) / f"{name}.json"
    f.write_text(json.dumps(dict(template="sitcom", place=place, night=False, season="", params={}, item=None, cast=cast, camera=dict(kind="wide" if kind == "at" else "close", on=folks[0], side=1, move="hold"), seed=seed, frames=30, fps=30, step=1, width=540, height=960,
                                 samples=10, engine="cycles", only=[14], parts=None, cuts=[[0, "main"]], out=str(Path(folder) / name))))
    subprocess.run([config.blender_python(), str(config.ROOT / "blender" / "render.py"), str(f)], check=True, stdout=subprocess.DEVNULL)
    return Path(folder) / name / "00014.png"


def tint(im):
    """The strongest colour in the picture, darkened until white text is easy to read on it."""
    a = np.asarray(im.convert("RGB").resize((54, 96)), dtype=float).reshape(-1, 3) / 255
    w = (a.max(1) - a.min(1)) ** 2 * a.max(1) + 1e-6
    hue = (np.asarray(im.convert("HSV").resize((54, 96))).reshape(-1, 3)[:, 0] // 11).astype(int)
    best = np.bincount(hue, w).argmax()
    c = np.average(a[hue == best], axis=0, weights=w[hue == best])
    lin = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    lin *= .075 / max(lin @ [.2126, .7152, .0722], 1e-4)  # white on this is about 8 to 1
    lin = lin.clip(0, .36)
    s = np.where(lin <= .0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - .055)
    return "#" + "".join(f"{round(x * 255):02x}" for x in s)


def add(name, png):
    im = Image.open(png).convert("RGB")
    OUT.mkdir(parents=True, exist_ok=True)
    im.save(OUT / f"{name}.jpg", quality=86, optimize=True, progressive=True)
    f = OUT / "tints.json"
    t = json.loads(f.read_text()) if f.exists() else {}
    f.write_text(json.dumps({**t, name: tint(im)}, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    names = [n for n in config.CATALOG["templates"]]
    for n in sys.argv[1:] or [n for n in names if not (OUT / f"{n}.jpg").exists()]:
        with tempfile.TemporaryDirectory() as d:
            add(n, comic(n, d, 7) if n.startswith(("at_", "who_")) else render(n, d, 7 + names.index(n)))
        print(n, flush=True)
