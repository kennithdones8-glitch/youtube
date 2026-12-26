"""The scanned scenery: what is fetched, and that nothing else can be."""
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("scan_fetch", ROOT / "scripts" / "scans.py")
scans = importlib.util.module_from_spec(_s)
_s.loader.exec_module(scans)


def test_every_listed_file_is_checked_and_from_the_one_library():
    files = json.loads((ROOT / "assets" / "scans.json").read_text())
    assert files
    for path, e in files.items():
        assert e["url"].startswith("https://dl.polyhaven.org/") and len(e["md5"]) == 32 and e["size"] > 0
        assert ".." not in path and not path.startswith("/")
    wanted = {a for _res, names in scans.WANT.values() for a in names}
    assert wanted == {p.split("/")[0] for p in files}


def test_sets_only_use_scans_that_are_fetched():
    code = "".join(p.read_text() for p in (ROOT / "blender").glob("*.py"))
    files = json.loads((ROOT / "assets" / "scans.json").read_text())
    import re
    used = set(re.findall(r'sc\.load\("([^"]+)"', code)) | set(re.findall(r'(?<![.\w])load\("([^"]+)"', (ROOT / "blender" / "scans.py").read_text())) | set(re.findall(r'sky="([^"]+)"', (ROOT / "blender" / "scans.py").read_text()))
    assert used and used <= {p.split("/")[0] for p in files}


def test_damaged_or_foreign_files_are_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(scans, "get", lambda url: b"broken")
    good = {"url": "https://dl.polyhaven.org/a", "md5": hashlib.md5(b"whole").hexdigest(), "size": 5}
    with pytest.raises(ValueError):
        scans.fetch(("rock/a.jpg", good), tmp_path)
    with pytest.raises(ValueError):
        scans.fetch(("../a.jpg", good), tmp_path)
    with pytest.raises(ValueError):
        scans.fetch(("a.jpg", {**good, "url": "https://example.com/a"}), tmp_path)
    assert not list(tmp_path.rglob("*.*"))
    monkeypatch.setattr(scans, "get", lambda url: b"whole")
    assert scans.fetch(("rock/a.jpg", good), tmp_path) == 5 and scans.fetch(("rock/a.jpg", good), tmp_path) == 0
