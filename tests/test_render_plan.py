"""How each stretch of a shot is rendered: size, samples and real frames."""
import json
from types import SimpleNamespace

import pytest
from PIL import Image

from ufiles import config, edit, pipeline
from ufiles.db import DB
from ufiles.pipeline import Studio, frames_of, parts


@pytest.mark.parametrize("first", (True, False))
@pytest.mark.parametrize("n", (40, 95, 104, 150, 260))
def test_every_moment_is_covered_once(n, first):
    for seed in (0, 1):
        plan = pipeline.angles(n, None, seed)
        got = parts(n, plan, 2, 720, 10, first, True)
        assert got[0][0] == 0 and got[-1][1] == n and all(a[1] == b[0] for a, b in zip(got, got[1:]))
        assert {p[0] for p in plan} <= {p[0] for p in got}  # nothing is filled in across a camera cut
        real = frames_of({"parts": got})
        assert len(real) == len(set(real)) and max(b - a for a, b in zip(real, real[1:])) <= 2
        assert (real[:30] == list(range(30))) is first


def test_only_the_opening_and_close_ups_cost_more():
    got = parts(260, [[0, "main"], [92, "detail"], [176, "face"]], 2, 720, 10, False, True)
    assert got == [[0, 92, 2, 720, 10], [92, 176, 2, 720, 10], [176, 260, 2, 900, 6]]
    assert {p[3] for p in parts(260, [[0, "face"]], 2, 720, 10, True, False)} == {720}


@pytest.mark.parametrize("n", (95, 150, 234, 261))
def test_his_full_turn_is_drawn_frame_by_frame(n):
    for seed in (0, 1, 2):
        plan, fast = pipeline.angles(n, None, seed), pipeline.spin("celebrate", n, 30)
        old, got = parts(n, plan, 2, 720, 10, False, True), parts(n, plan, 2, 720, 10, False, True, fast)
        assert got[0][0] == 0 and got[-1][1] == n and all(a[1] == b[0] for a, b in zip(got, got[1:]))
        real = set(frames_of({"parts": got}))
        assert set(range(*fast)) <= real and set(frames_of({"parts": old})) <= real  # frames that exist are used again
        assert all(b in real and b - 1 in real for a, b, step, *_ in got[:-1] if step > 1 and b not in {p[0] for p in plan})
    assert pipeline.spin("walk", n, 30) is None


def test_a_shot_that_was_begun_is_finished_the_same_way(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    st = Studio(DB(tmp_path / "s.db"), dict(config.DEFAULTS), SimpleNamespace(available=lambda: False))
    out = tmp_path / "jobs" / "1" / "frames" / "S01"
    out.mkdir(parents=True)
    old = {"out": str(out), "seed": 1, "frames": 60, "step": 2, "width": 720, "height": 1280, "samples": 10}
    new = {**old, "samples": 6, "edge": .5, "parts": [[0, 60, 1, 1080, 6]]}
    (out / "spec.json").write_text(json.dumps(old))
    assert st.keep(new) == new  # nothing rendered yet
    (out / "00000.png").write_bytes(b"x")
    assert st.keep(new) == old
    assert st.keep({**new, "seed": 2})["parts"] == new["parts"]  # another picture altogether: start again


def test_stretches_of_different_size_and_speed_play_at_the_right_length(tmp_path):
    ps = [[0, 6, 1, 1080, 6], [6, 20, 2, 720, 10]]
    (tmp_path / "spec.json").write_text(json.dumps({"parts": ps}))
    for a, b, step, w, _ in ps:
        for f in range(a, b, step):
            Image.new("RGB", (w, w * 16 // 9), (200, 0, 0) if a == 0 else (0, 0, 200)).save(tmp_path / f"{f:05d}.png")
    c = edit.Clip(tmp_path, 2, 30, 20)
    try:
        reds = [int(c.next()[960, 540, 0]) for _ in range(20)]
    finally:
        c.close()
    assert [r > 100 for r in reds] == [True] * 6 + [False] * 14


def test_a_really_drawn_picture_is_used_instead_of_a_worked_out_one(tmp_path):
    (tmp_path / "fill").mkdir()
    (tmp_path / "spec.json").write_text(json.dumps({"parts": [[0, 10, 2, 360, 6], [10, 20, 2, 360, 6]]}))
    for f in range(0, 20, 2):
        Image.new("RGB", (360, 640), (0, 0, 200)).save(tmp_path / f"{f:05d}.png")
    for f in (5, 13):
        Image.new("RGB", (360, 640), (200, 0, 0)).save(tmp_path / "fill" / f"{f:05d}.png")
    c = edit.Clip(tmp_path, 2, 30, 20)
    try:
        assert [i for i in range(20) if c.next()[960, 540, 0] > 100] == [5, 13]
    finally:
        c.close()


@pytest.mark.parametrize("step", (1, 2))
def test_motion_is_even_with_no_frame_shown_twice(tmp_path, step):
    for f in range(0, 64, step):  # a bright bar that moves the same distance every frame
        im = Image.new("RGB", (360, 640), (20, 20, 20))
        im.paste((230, 230, 230), (20 + 4 * f, 100, 60 + 4 * f, 540))
        im.save(tmp_path / f"{f:05d}.png")
    c = edit.Clip(tmp_path, step, 30, 60)
    try:
        at = []
        for _ in range(56):
            row = c.next()[960, :, 0].astype(float)
            at.append(float((row * range(1080)).sum() / row.sum()))
    finally:
        c.close()
    moved = [b - a for a, b in zip(at, at[1:])]
    assert min(moved) > .4 * max(moved), [round(m, 1) for m in moved]
