import shutil

import pytest

from ufiles import config

Disk = type(shutil.disk_usage("/"))


@pytest.fixture(autouse=True)
def roomy_disk(monkeypatch):
    """A nearly full test machine must not change what the studio decides. Tests about a full disk set their own."""
    monkeypatch.setattr(shutil, "disk_usage", lambda p: Disk(500 * 10**9, 300 * 10**9, 200 * 10**9))


@pytest.fixture(autouse=True)
def own_home(monkeypatch, tmp_path_factory):
    """No test may touch the real studio's videos, books or settings."""
    if config.BASE == config.ROOT / "data":
        home = tmp_path_factory.mktemp("home") / "data"
        home.mkdir()
        (config.BASE / "cache").mkdir(parents=True, exist_ok=True)
        (home / "cache").symlink_to(config.BASE / "cache")  # pages that were read before, so nobody is asked twice
        monkeypatch.setattr(config, "BASE", home)
        real, root = config.settings_file, config.ROOT
        monkeypatch.setattr(config, "settings_file", lambda: real() if config.here() or config.ROOT != root else config.BASE / "config.json")
