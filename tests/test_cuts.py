from ufiles.pipeline import angles


def test_long_shots_change_angle_and_pictures_stay_whole():
    assert len(angles(260, None, 1)) == 3 and len(angles(104, None, 1)) == 1
    for n, a, b in ((260, 133, 224), (212, 56, 195), (173, 1, 145), (311, 137, 276)):
        plan = angles(n, {"from": a, "to": b}, 2)
        at = lambda f: [k for f0, k in plan if f0 <= f][-1]
        assert all(at(f) == "main" for f in range(a, b))
        assert plan[0][0] == 0 and all(f % 2 == 0 for f, _ in plan)
        assert [f for f, _ in plan] == sorted({f for f, _ in plan})


def test_one_place_may_change_for_two_shots_but_never_three():
    from ufiles.writer import FIELDS, check_board
    shot = lambda t, **p: {**{f: "x" for f in FIELDS}, "template": t, "params": p}
    a, b, c = shot("jelly_change", step="shrink"), shot("jelly_change", step="blob"), shot("jelly_change", step="polyp")
    assert check_board([a, b])                                # the automatic writer still may not
    assert not check_board([a, b] + [shot(t) for t in ("sea_lab", "jelly_cells", "jelly_size", "jelly_ocean")], by_hand=True)
    assert check_board([a, a], by_hand=True) and check_board([a, b, c], by_hand=True)


def test_a_shot_without_milo_never_cuts_to_his_face():
    assert angles(104, None, 1, host=False) == [[0, "main"]]
    assert [k for _f, k in angles(200, None, 2, host=False)] == ["main", "detail"]
    assert angles(200, {"from": 40, "to": 90}, 2, host=False) == [[0, "main"]]
