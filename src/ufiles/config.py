"""Paths and settings. Defaults are free and local; nothing here can enable a paid service."""
import json
import os
import platform
from pathlib import Path

ROOT = Path(os.environ.get("UFILES_HOME", Path(__file__).resolve().parents[2]))
DATA = ROOT / "data"
MODELS = ROOT / "models"
FONTS = ROOT / "assets" / "fonts"
DB_PATH = DATA / "studio.db"
CATALOG = json.loads((Path(__file__).parent / "catalog.json").read_text())

DEFAULTS = {
    "channel": "UNKNOWN KITTY FILES",
    "tagline": "One unbelievable fact at a time.",
    "ollama_url": "http://127.0.0.1:11434",
    "model": "qwen2.5:7b-instruct",          # research and checking
    "writer_model": "qwen2.5:14b-instruct",  # story lines; slower, writes better
    "voice": "am_michael",
    "voice_speed": 0.95,
    "breath": 0.42,  # seconds between sentences
    "host_name": "Milo",
    "host": True,               # Milo the black cat, who acts out each story while a narrator tells it
    "engine": "cycles",         # cycles (processor), cycles_gpu (graphics card, same look) or eevee (graphics card, simpler light)
    "render_width": 720,        # rendered size; the final file is always 1080x1920
    "samples": 10,
    "look": "real",             # film lighting around the flat black cat; "" = the plain sets
    "crisp": True,              # the opening gets every frame real and full size, Milo's close-ups are larger; False = all alike
    "auto_samples": True,       # each scene is tested and gets as few samples as still look clean; False = always "samples"
    "edge_light": .5,           # a thin line of light along Milo's outline, 0 = flat black like the drawing
    "camera_cuts": True,        # change camera angle inside each scene every few seconds
    "frame_step": 2,            # 2 = render 15 real frames a second and motion-interpolate to 30
    "fps": 30,
    "approve_scripts": True,    # nothing is narrated or rendered until you approve its script
    "scripts_ahead": 5,         # autopilot: how many scripts may wait for you at once
    "stock_target": 10,         # autopilot: scripts + videos in the works or ready to post
    "post_days": ["Mon", "Wed", "Fri", "Sun"],
    "post_time": "17:00",       # this computer's local time
    "stage_retries": 2,
    "repair_limit": 2,
    "min_score": 80,
}
CATEGORIES = ["World and geography", "Animals and wildlife", "Ancient civilizations", "History and forgotten events",
              "Science and discoveries", "Space and astronomy", "Archaeology and ancient technology", "Strange and unbelievable facts"]


def load():
    cfg = dict(DEFAULTS)
    f = ROOT / "config.json"
    if f.exists():
        user = json.loads(f.read_text())
        unknown = set(user) - set(DEFAULTS)
        if unknown:
            raise ValueError(f"Unknown setting(s) in config.json: {', '.join(sorted(unknown))}")
        cfg.update(user)
    return cfg


def blender_python():
    exe = "Scripts/python.exe" if platform.system() == "Windows" else "bin/python"
    return os.environ.get("UFILES_BLENDER_PYTHON", str(ROOT / ".blender-env" / exe))


def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()
