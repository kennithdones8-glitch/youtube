from ufiles.pipeline import angles


def test_long_shots_change_angle_and_pictures_stay_whole():
    assert len(angles(260, None, 1)) == 3 and len(angles(104, None, 1)) == 1
    for n, a, b in ((260, 133, 224), (212, 56, 195), (173, 1, 145), (311, 137, 276)):
        plan = angles(n, {"from": a, "to": b}, 2)
        at = lambda f: [k for f0, k in plan if f0 <= f][-1]
        assert all(at(f) == "main" for f in range(a, b))
        assert plan[0][0] == 0 and all(f % 2 == 0 for f, _ in plan)
        assert [f for f, _ in plan] == sorted({f for f, _ in plan})
