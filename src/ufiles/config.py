"""Paths and settings. Defaults are free and local; nothing here can enable a paid service.

One studio can run several channels. The first lives in data/ with its settings in config.json; every other one has its own
folder in data/channels/. DATA, DB_PATH and CATEGORIES always mean the channel in hand, see use().
"""
import json
import os
import platform
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

ROOT = Path(os.environ.get("UFILES_HOME", Path(__file__).resolve().parents[2]))
BASE = ROOT / "data"  # the first channel, and what all channels share
MODELS = ROOT / "models"
FONTS = ROOT / "assets" / "fonts"
CATALOG = json.loads((Path(__file__).parent / "catalog.json").read_text())

DEFAULTS = {
    "channel": "UNKNOWN KITTY FILES",
    "tagline": "One unbelievable fact at a time.",
    "color": "#ffb02e",         # the channel's colour, on this page and in its videos
    "series": "FILE",           # the word before the number at the start of each video
    "categories": ["World and geography", "Animals and wildlife", "Ancient civilizations", "History and forgotten events",
                   "Science and discoveries", "Space and astronomy", "Archaeology and ancient technology", "Strange and unbelievable facts"],
    "format": "facts",         # what this channel makes: "facts" (true stories, checked) or "comedy" (made-up stories with a cast, for TikTok)
    "archived": False,          # put away: nothing is made or posted, everything is kept
    "currency": "USD",
    "ollama_url": "http://127.0.0.1:11434",
    "model": "qwen2.5:7b-instruct",          # research and checking
    "writer_model": "qwen2.5:14b-instruct",  # story lines; slower, writes better
    "swearing": "bleep",        # comedy: "bleep" covers swear words with a tone, "loud" lets them be heard; captions always have stars
    "cut_style": "calm",         # comedy edit: "calm", or "lively" (small zooms on the beats and a shake on a hit); see trials.py before changing it for all videos
    "caption_words": 2,          # comedy: words on the screen at once
    "voice_engine": "mix",       # comedy: how the voices are recorded, see actor.py: "mix" (what the owner chose), "full", or "light" for an Intel Mac by itself
    "voice_actors": True,       # comedy: acted voices (about 5 GB, fetched once); off = the plain voices
    "length": "short",         # comedy: "short" stays under a minute, to grow; "rewards" is over a minute, which TikTok asks of videos it pays for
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
    "approve_pictures": None,    # nothing is rendered until you approve the storyboard pictures; None: yes for comedy, no for facts
    "approve_scripts": True,    # nothing is narrated or rendered until you approve its script
    "scripts_ahead": 5,         # autopilot: how many scripts may wait for you at once
    "stock_target": 10,         # autopilot: scripts + videos in the works or ready to post
    "post_days": ["Mon", "Wed", "Fri", "Sun"],
    "post_time": "17:00",       # this computer's local time
    "stage_retries": 2,
    "repair_limit": 2,
    "min_score": 80,
}
# what belongs to this computer rather than to one channel: every channel takes these from config.json
MACHINE = ("ollama_url", "model", "writer_model", "engine", "render_width", "samples", "look", "crisp", "voice_actors", "voice_engine", "auto_samples", "camera_cuts", "frame_step", "fps", "stage_retries", "repair_limit", "min_score", "currency")
_channel = ContextVar("channel", default=os.environ.get("UFILES_CHANNEL", ""))


def here():
    """The channel in hand; "" is the first one."""
    return _channel.get()


@contextmanager
def use(slug):
    t = _channel.set(slug)
    try:
        yield
    finally:
        _channel.reset(t)


def folder(slug):
    return BASE / "channels" / slug if slug else BASE


def settings_file():
    return folder(here()) / "config.json" if here() else ROOT / "config.json"


def __getattr__(name):
    if name == "DATA":
        return folder(here())
    if name == "DB_PATH":
        return folder(here()) / "studio.db"
    if name == "CATEGORIES":
        return load()["categories"]
    raise AttributeError(name)


unknown = {}  # settings nobody knows, by file


def _read(f):
    user = json.loads(f.read_text()) if f.exists() else {}
    unknown[str(f)] = sorted(set(user) - set(DEFAULTS))  # from a newer studio, or a typing mistake: left alone, and told on the page
    return {k: v for k, v in user.items() if k in DEFAULTS}


def load():
    first = _read(ROOT / "config.json")
    if not here():
        return {**DEFAULTS, **first}
    return {**DEFAULTS, **{k: v for k, v in first.items() if k in MACHINE}, **_read(settings_file())}


def blender_python():
    exe = "Scripts/python.exe" if platform.system() == "Windows" else "bin/python"
    return os.environ.get("UFILES_BLENDER_PYTHON", str(ROOT / ".blender-env" / exe))


def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()
