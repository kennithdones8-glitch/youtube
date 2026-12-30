import shutil

import pytest

Disk = type(shutil.disk_usage("/"))


@pytest.fixture(autouse=True)
def roomy_disk(monkeypatch):
    """A nearly full test machine must not change what the studio decides. Tests about a full disk set their own."""
    monkeypatch.setattr(shutil, "disk_usage", lambda p: Disk(500 * 10**9, 300 * 10**9, 200 * 10**9))
