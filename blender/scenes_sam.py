"""Oscar, the cat of three ships. Adrift on a plank as a destroyer comes up, spoiled rotten on deck, the great carrier leaning over at sunset, live on the radio in a sailors' home, and the archive table where two photographs show two different cats."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_astrocat as ac
import scenes_centralia as ce
import scenes_falls as fa
import scenes_ghost as gs
import scenes_sky as sky
import scenes_spycat as sp
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau
_get, _bump = fa._get, fa._bump


def _steel(dark=False):
    return _get("navygrey2", (.045, .052, .060), (.120, .134, .148), (.45, .7), 2.0, .3, 9) if dark else _get("navygrey", (.115, .130, .145), (.270, .296, .318), (.45, .7), 1.6, .3, 9)


def _hull(e, L, B, D, mat, fore=.5, flare=.25, n=60):
    """A long steel hull pointing at +x: L long, B wide, deck D above the waterline, a raised bow."""
    rows, v = 8, []

    def q(u, h):
        w = B / 2 * min(1, math.sin(math.pi * min(.5, (1 - u) * 1.05)) ** .85 * 1.02) * (.80 + .20 * min(1, u * 8))
        x = -L / 2 + L * u + .05 * L * h * max(0, u - .82) / .18
        return x, w * (1 - flare * (1 - h) * (.3 + max(0, u - .5) * 1.6)), -.35 * D + (1.35 * D + fore * max(0, u - .62) / .38) * h
    for s in (-1, 1):
        for j in range(rows + 1):
            for i in range(n + 1):
                x, y, z = q(i / n, j / rows)
                v.append((x, s * y, z))
    k, o = n + 1, (rows + 1) * (n + 1)
    f = [(a + j * k + i, a + j * k + i + 1, a + (j + 1) * k + i + 1, a + (j + 1) * k + i) for a in (0, o) for j in range(rows) for i in range(n)]
    f += [(rows * k + i, rows * k + i + 1, o + rows * k + i + 1, o + rows * k + i) for i in range(n)]
    f += [(j * k, (j + 1) * k, o + (j + 1) * k, o + j * k) for j in range(rows)]
    st.mesh_obj("steelhull", v, f, mat, False, e)
    st.mesh_obj("boottop", [(x * 1.001, s * (y + .012), z) for s in (-1, 1) for z_ in (.0, .30) for x, y, z in (q(i / n, z_) for i in range(n + 1))], [(a * 2 * k + i, a * 2 * k + i + 1, a * 2 * k + k + i + 1, a * 2 * k + k + i) for a in (0, 1) for i in range(n)], _get("boottop", (.010, .010, .012), (.032, .032, .036), (.5, .7), 2, .2), False, e)
    return q


def _gun(e, loc, yaw, k, mat):
    g = st.empty("turret", loc, e)
    g.rotation_euler, g.scale = (0, 0, yaw), (k,) * 3
    st.box("gunhouse", (.80, .72, .46), (0, 0, .28), mat, .10, parent=g)
    st.tube("barrel", [(.35, 0, .34), (.9, 0, .44), (1.45, 0, .54)], .045, _steel(True), g)
    st.lathe("ring", [(.42, 0), (.42, .08), (0, .08)], mat, 28, g)


def _flag(ctx, e, loc, w=.7, h=.45, kind="white"):
    """A small streaming flag."""
    m = _get("flagwhite", (.60, .60, .58), (.82, .82, .80), (.7, .9), 3, .1) if kind == "white" else _get("flagred", (.44, .020, .016), (.66, .050, .040), (.7, .9), 3, .1)
    for i in range(6):
        o = st.box("flagstrip", (w / 6 + .004, .012, h), (loc[0] - w * (i + .5) / 6, loc[1], loc[2]), m, 0, parent=e)
        for f in range(0, ctx.frames + 3, 3):
            o.location.y = loc[1] + .07 * (i + 1) / 6 * math.sin(f / ctx.fps * 7 - i * .9)
            o.rotation_euler.z = .35 * (i + 1) / 6 * math.cos(f / ctx.fps * 7 - i * .9)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)


def _destroyer(ctx, loc, yaw, k=1.0, smoke=True):
    """A lean grey British destroyer, 12 units long at k=1."""
    e = st.empty("destroyer", loc)
    e.rotation_euler, e.scale = (0, 0, yaw), (k,) * 3
    g, d = _steel(), _steel(True)
    _hull(e, 12, 1.35, .62, g, .5)
    st.box("focsle", (3.6, 1.0, .42), (1.9, 0, .82), g, .06, parent=e)
    st.box("bridge1", (1.15, .95, .55), (1.75, 0, 1.28), g, .05, parent=e)
    st.box("bridge2", (.85, 1.10, .40), (1.80, 0, 1.75), g, .05, parent=e)
    st.box("bridgeglass", (.03, .95, .14), (2.24, 0, 1.80), st.glow("bridgelight", (1, .82, .52), 1.6), 0, parent=e)
    for s in (-1, 1):
        for i in range(5):
            o = st.lathe("porthole", [(0, .02), (.045, .02), (.055, 0)], d, 12, e)
            o.location, o.rotation_euler = (.2 + .5 * i, s * .505, .86), (s * -math.pi / 2, 0, 0)
    for x, r_ in ((.45, .26), (-1.05, .30)):                  # raked funnels
        st.tube("funnel", [(x, 0, .6), (x - .10, 0, 1.4), (x - .20, 0, 2.05)], r_, g, e)
        st.tube("funneltop", [(x - .195, 0, 2.0), (x - .205, 0, 2.1), (x - .21, 0, 2.16)], r_ * 1.05, d, e)
        if smoke:
            ce._steam(ctx, [tuple(Vector(loc) + k * Vector(((x - .2) * math.cos(yaw), (x - .2) * math.sin(yaw), 2.2)) + Vector((0, 0, 0))) + (.9 * k,)], 9, .13, (.18, .17, .17), 1.3, 4.5, int(x * 9) + 20, 1.6, "funnelsmoke%d" % int(x * 10))
    st.tube("foremast", [(1.35, 0, 1.6), (1.30, 0, 2.8), (1.25, 0, 4.0)], .035, d, e, lambda u: 1.4 - .8 * u)
    st.box("yard", (.03, 1.5, .03), (1.28, 0, 3.2), d, 0, parent=e)
    for s in (-1, 1):
        st.tube("stay", [(1.26, 0, 3.9), (.2, s * .35, 2.2), (-1.4, s * .55, .75)], .006, d, e)
    for x, z in ((4.0, 1.0), (3.05, 1.06), (-3.6, .62), (-4.7, .62)):
        _gun(e, (x, 0, z), 0 if x > 0 else math.pi, .72, g)
    st.box("aftcabin", (1.3, .8, .42), (-2.4, 0, .82), g, .05, parent=e)
    for s in (-1, 1):
        b = gs._boat(e, (-.35, s * .60, 1.05), .30, 0)
        st.tube("rail", [(-5.8, s * .55, .85), (-2, s * .66, .85), (1.0, s * .66, .9)], .010, d, e)
        for i in range(12):
            st.box("railpost", (.014, .014, .24), (-5.6 + .55 * i, s * .62, .74), d, 0, parent=e)
    _flag(ctx, e, (-5.7, 0, 1.75), .8, .48)
    st.tube("ensignstaff", [(-5.7, 0, .6), (-5.7, 0, 1.3), (-5.7, 0, 2.05)], .018, d, e)
    return e


def _wake(e, L, B, seed=1):
    """White water pushed aside by a moving bow."""
    m = _get("wakefoam", (.42, .48, .50), (.86, .90, .92), (.6, .9), 7, 1.0, 14)
    r = random.Random(seed)
    for s in (-1, 1):
        N, K, v = 40, 4, []
        for i in range(N + 1):
            u = i / N
            for j in range(K + 1):
                w = j / K
                x = L * .52 - L * .62 * u
                v.append((x - .3 * w, s * (B * .10 + B * .56 * min(1, u * 2.2) ** .7 + w * (.10 + .55 * u)), .05 + .34 * math.sin(math.pi * w) * math.exp(-u * 3.2) + .05 * r.random() * (1 - w)))
        st.mesh_obj("bowwave", v, [(i * (K + 1) + j, i * (K + 1) + j + 1, (i + 1) * (K + 1) + j + 1, (i + 1) * (K + 1) + j) for i in range(N) for j in range(K)], m, True, e)


def _float(ctx, e, loc, amp=(.13, .08), sp=1.15, ph=0.0, drift=(0, 0)):
    y0 = e.rotation_euler.z
    for f in range(0, ctx.frames + 3, 3):
        t = f / ctx.fps
        e.location = (loc[0] + drift[0] * t, loc[1] + drift[1] * t, loc[2] + amp[0] * math.sin(t * sp + ph))
        e.rotation_euler = (amp[1] * math.sin(t * sp * 1.1 + ph + .6), amp[1] * .8 * math.sin(t * sp + ph + 1.3), y0 + .03 * math.sin(t * .5))
        e.keyframe_insert("location", frame=f)
        e.keyframe_insert("rotation_euler", frame=f)


def _raft():
    """Milo's own hatch cover."""
    wood = gs._wood("raftwood", (.060, .034, .018), (.185, .110, .062))
    e = st.empty("raft", (-.9, -2.6, 0))
    for i in range(9):
        st.box("raftboard", (.36, 3.0, .14), (-1.48 + .37 * i, 0, -.07), wood, .02, parent=e)
    for y in (-1.15, 1.15):
        st.box("raftbatten", (3.35, .20, .10), (0, y, .035), wood, .02, parent=e)


def _plankcat(ctx, loc, k=1.5, yaw=.25):
    """The cat, damp and unimpressed, on a splintered plank."""
    e = st.empty("plank", loc)
    e.rotation_euler = (0, 0, yaw)
    wood = gs._wood("wreckwood", (.095, .055, .028), (.290, .185, .105))
    for y, L, x in ((-.20, 2.9, 0), (.20, 2.5, -.12)):
        st.box("wreckboard", (L, .37, .10), (x, y, 0), wood, .02, parent=e)
    for s in (-1, 1):
        for i in range(4):
            o = st.lathe("splinter", [(.07, 0), (.035, .16), (0, .34)], wood, 5, e)
            o.location, o.rotation_euler = (s * 1.36, -.30 + .15 * i, 0), (0, s * math.pi / 2, 0)
    st.box("wreckbatten", (.18, .86, .08), (-.75, 0, .08), wood, .015, parent=e)
    ac._cat(ctx, (.12, -.02, .05), .15, k, "tuxedo", 0, look=.1, parent=e)
    _float(ctx, e, loc)
    return e


def _sailor(loc, yaw, i=0, k=1.0, arms=((.4, .6), (.4, .6)), cap=True):
    """A British rating: navy blue, square white-edged collar, round white cap."""
    M = sun._folk()
    navy, white = _get("navyserge", (.008, .012, .032), (.028, .040, .085), (.8, .95), 4, .4, 24), _get("capwhite", (.58, .58, .56), (.84, .84, .82), (.6, .85), 4, .2)
    g, hh = sun._man(loc, yaw, navy, navy, M["skin"], M["hat"], k, arms)
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    st.box("collarblue", (.36, .03, .26), (0, .165, 1.36), _get("collarblue", (.030, .070, .190), (.075, .150, .330), (.75, .9), 3, .2), .01, parent=g)
    st.mesh_obj("vneck", [(-.10, -.165, 1.50), (.10, -.165, 1.50), (0, -.205, 1.28)], [(0, 1, 2)], white, False, g)
    if cap:
        st.lathe("captally", [(.140, 0), (.148, .02), (.148, .065), (.14, .08)], navy, 30, g).location = (0, 0, 1.775)
        st.lathe("captop", [(.14, .07), (.195, .095), (.20, .115), (.15, .145), (0, .15)], white, 34, g).location = (0, 0, 1.775)
    else:
        dr.ball("hairdark", .135, _get("hairbrown", (.028, .016, .010), (.095, .058, .034), (.7, .9), 7, .6, 34), (0, .025, 1.775), g, .92, 20)
    return g


def sam_plank(ctx):
    """Grey morning in the Atlantic, 1941: a black and white cat sits on a floating plank among wreckage, and a British destroyer is coming up, white water at its bow."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1941)
    sky._daysky((.110, .160, .220), (.80, .74, .66), .85, .95)
    gs._ocean(ctx, -.75, 9.0, .62, 1.05, (.008, .024, .032), (.045, .092, .104), .28, size=30, near=-16)
    e = _destroyer(ctx, (3.4, 21, -.75), -2.15, 1.28)
    _wake(e, 12, 1.35)
    for f in range(0, F + 3, 3):
        t = f / fps
        e.location = (3.9 - .38 * t, 22.5 - .62 * t, -.70 + .10 * math.sin(t * .9))
        e.rotation_euler = (.030 * math.sin(t * .8), .020 * math.sin(t * .9 + 1), -2.15)
        e.keyframe_insert("location", frame=f)
        e.keyframe_insert("rotation_euler", frame=f)
    _plankcat(ctx, (1.55, 2.3, -.42), 1.75, .20)
    crate = gs._wood("cratewood", (.120, .075, .040), (.340, .225, .130))
    for i, (x, y, s) in enumerate(((4.3, 9.5, .7), (-1.9, 5.6, .6), (-.4, 8.8, .7))):
        c = st.empty("crate", (x, y, -.55))
        c.rotation_euler = (0, 0, i * .8)
        st.box("cratebox", (s, s, s), (0, 0, 0), crate, .02, parent=c)
        for z in (-.42, .42):
            st.box("crateslat", (s * 1.06, s * 1.06, .09), (0, 0, z * s), crate, .01, parent=c)
        _float(ctx, c, (x, y, -.55), (.12, .22), 1.2, i * 2)
    ringm, white = _get("ringred", (.40, .030, .022), (.62, .070, .055), (.5, .7), 3, .2), _get("capwhite", (.58, .58, .56), (.84, .84, .82), (.6, .85), 4, .2)
    c = st.empty("lifering", (3.05, .9, -.45))
    for q in range(8):
        a0 = TAU * q / 8
        st.tube("ringpart", [(.42 * math.cos(a0 + TAU / 8 * t / 6), .42 * math.sin(a0 + TAU / 8 * t / 6), 0) for t in range(7)], .105, white if q % 2 else ringm, c)
    _float(ctx, c, (3.05, .9, -.50), (.12, .16), 1.2, 1)
    _raft()
    for i in range(4):
        gs._gull(ctx, (-1.8 + 1.7 * i, 10 + 2 * i, 5.2 + .8 * (i % 3)), .5, i)
    st.light("SUN", (-6.0, 1.5, 5.0), (0, 3, 0), 2.2, (1, .86, .70), .05)
    st.light("AREA", (-3.8, -5.0, 4.8), (.8, .8, .6), 370, (1, .88, .70), 2.8).visible_glossy = False
    st.light("AREA", (4.6, -2.8, 4.6), (1.6, 2.3, .2), 330, (.62, .80, 1), 2.6).visible_glossy = False
    st.camera((-.5, -7.9, 2.5), (.30, 2, 2.35), ctx.move, ctx.amount, F, 30, (1.55, 2.3, .6), 5)
    st.grade((.62, .64, .64), 18, 95, .34, .5, 1.0, .08)


def sam_deck(ctx):
    """On the destroyer's deck in the sun: the rescued cat has a crate for a throne and a tin plate of fish, and the whole crew has stopped work to fuss over it. Signal flags snap overhead."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(27)
    sky._daysky((.050, .170, .420), (.74, .84, .90), .95, .5)
    gs._ocean(ctx, -2.6, 8.5, .8, 1.0, (.004, .034, .070), (.030, .140, .185), .30, size=34, near=2)
    g, d = _steel(), _steel(True)
    st.box("steeldeck", (16, 14.5, .3), (0, -2.9, -.15), gs._planks("teakdeck", (.180, .130, .085), (.420, .330, .235), .20), 0)
    st.box("bulkhead", (3.4, 1.4, 6.5), (6.1, 3.2, 3.2), g, .06)
    st.box("bulkhead", (3.0, 1.6, 4.4), (-4.7, 3.2, 2.2), g, .06)
    for i in range(3):
        for z in (2.6, 4.6):
            o = st.lathe("porthole", [(0, .03), (.17, .03), (.20, .06), (.24, .05), (.26, 0)], d, 26)
            o.location, o.rotation_euler = (4.95 + .8 * i, 2.48, z), (math.pi / 2, 0, 0)
    st.box("door", (.95, .10, 1.9), (-3.95, 2.38, 1.15), d, .12)
    dr.ball("doorwheel", .09, d, (-3.7, 2.28, 1.15), None, 1, 14)
    # rail, funnel, turret
    for y in (.45, .80, 1.12):
        st.tube("deckrail", [(-3.3, 4.2, y), (.6, 4.2, y), (4.6, 4.2, y)], .022, d)
    for i in range(9):
        st.box("railpost", (.045, .045, 1.15), (-3.2 + .97 * i, 4.2, .57), d, 0)
    white, ringm = _get("capwhite", (.58, .58, .56), (.84, .84, .82), (.6, .85), 4, .2), _get("ringred", (.40, .030, .022), (.62, .070, .055), (.5, .7), 3, .2)
    c = st.empty("lifering", (-1.75, 4.10, .82))
    c.rotation_euler = (math.pi / 2, 0, 0)
    for q in range(8):
        a0 = TAU * q / 8
        st.tube("ringpart", [(.34 * math.cos(a0 + TAU / 8 * t / 6), .34 * math.sin(a0 + TAU / 8 * t / 6), 0) for t in range(7)], .085, white if q % 2 else ringm, c)
    # signal flags on two halyards; the first is O, "man overboard": red over yellow, cut corner to corner
    yellow, blue = _get("flagyellow", (.60, .42, .02), (.84, .64, .07), (.7, .9), 3, .1), _get("flagblue", (.012, .050, .200), (.035, .110, .360), (.7, .9), 3, .1)
    st.tube("halyard", [(-3.5, 3.6, 5.1), (.8, 3.9, 6.2), (4.6, 3.4, 7.6)], .010, d)
    red = _get("flagred", (.44, .020, .016), (.66, .050, .040), (.7, .9), 3, .1)
    for i in range(8):
        u = (i + .7) / 8.6
        x, z = -3.5 + 8.1 * u, 5.1 + 2.5 * u - .30 * math.sin(math.pi * u)
        w, h = .66, .58
        e = st.empty("signal", (x, 3.7, z))
        P = [(-w / 2, 0, 0), (w / 2, 0, .12), (w / 2, 0, -h + .12), (-w / 2, 0, -h)]
        if i % 4 == 2:
            st.mesh_obj("flago", P, [(0, 1, 3)], yellow, False, e)
            st.mesh_obj("flago", P, [(1, 2, 3)], red, False, e)
        else:
            a, b = ((blue, white), (white, red), (yellow, blue), (red, white))[i % 4]
            st.mesh_obj("flagfield", P, [(0, 1, 2, 3)], a, False, e)
            for s in (-.005, .005):
                st.mesh_obj("flagcentre", [(p[0] * .45, s, -.23 + (p[2] + .23) * .45) for p in P], [(0, 1, 2, 3)], b, False, e)
        for f in range(0, F + 2, 2):
            t = f / fps
            e.rotation_euler = (.35 + .28 * math.sin(t * 6 + i), .05 * math.sin(t * 5 + i), .22 * math.sin(t * 7 + i * 1.3))
            e.keyframe_insert("rotation_euler", frame=f)
    # throne
    crate = gs._wood("cratewood", (.120, .075, .040), (.340, .225, .130))
    X, Y = 1.45, 1.15
    st.box("crate", (1.15, .85, .84), (X, Y, .42), crate, .02)
    for z in (.10, .42, .74):
        st.box("crateslat", (1.21, .91, .16), (X, Y, z), crate, .012)
    wow._text("OSCAR", .20, _get("posterink", (.006, .006, .008), (.018, .018, .022), (.6, .8)), (X, Y - .462, .42), extrude=.001)
    rug = _get("navyblanket", (.22, .030, .026), (.42, .080, .065), (.9, .98), 5, .7, 28)
    st.box("blanket", (.98, .72, .05), (X, Y, .865), rug, .02)
    ac._cat(ctx, (X, Y + .02, .89), -.22, 1.45, "tuxedo", 0, look=.05)
    tin = _get("boltsteel", (.30, .31, .32), (.55, .56, .57), (.2, .4), 5, .2, metallic=.9)
    PX, PY = X - .62, Y - .72
    st.lathe("tinplate", [(0, .01), (.20, .01), (.27, .045), (.28, .05), (.20, .025), (0, .025)], tin, 40).location = (PX, PY, .0)
    fish = _get("sardine", (.16, .20, .24), (.52, .58, .62), (.12, .3), 7, .3, metallic=.5)
    for i in range(3):
        o = st.lathe("fish", [(0, -.17), (.022, -.13), (.036, -.03), (.028, .08), (.010, .13), (.034, .18), (0, .175)], fish, 14)
        o.location, o.rotation_euler, o.scale = (PX - .08 + .08 * i, PY, .055 + .01 * i), (math.pi / 2, 0, .3 + .2 * i), (1, .55, 1)
    # admirers
    for i, (x, y, yaw, k, arms) in enumerate(((.10, 1.75, 1.05, 1.0, ((1.35, .5), (.5, .8))), (.75, 2.75, .30, 1.02, ((.5, 1.4), (2.3, .5))), (2.05, 2.75, -.25, .98, ((1.2, 1.1), (1.2, 1.1))), (3.0, 1.75, -1.05, 1.0, ((.5, .7), (1.45, .35))), (-1.6, 3.2, .6, 1.0, ((.4, .5), (.4, .5))))):
        s = _sailor((x, y, 0), yaw, i, k, arms, i != 3)
        dr.swing(s, ctx, .09, 1.1 + .2 * i, i * 1.4, 2)
        for f in range(0, F + 4, 4):
            s.rotation_euler.x = .10 + .05 * math.sin(f / fps * 1.4 + i)
            s.keyframe_insert("rotation_euler", index=0, frame=f)
    rope = _get("ropehemp", (.20, .14, .07), (.42, .32, .18), (.85, .97), 20, .4)
    st.tube("coil", [(3.55 + (.40 - .010 * i) * math.cos(i * .42), .1 + (.40 - .010 * i) * math.sin(i * .42), .05 + .04 * (i % 15) / 15 + .05 * (i // 15)) for i in range(34)], .038, rope)
    for i in range(4):
        gs._gull(ctx, (-1.0 + 1.3 * i, 9 + 2 * i, 4.6 + .7 * (i % 3)), .45, i)
    st.light("SUN", (-6, -4, 8), (1, 2, 0), 3.0, (1, .92, .78), .02)
    st.light("AREA", (-3.4, -4.6, 4.6), (.2, .4, .8), 210, (1, .94, .82), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.2, 5.0), (1.5, 1.4, .8), 210, (.60, .78, 1), 3).visible_glossy = False
    st.camera((-.5, -7.7, 2.5), (.40, 1.6, 2.25), ctx.move, ctx.amount, F, 30, (1.45, 1.3, 1.5), 6)
    st.grade((.74, .82, .86), 20, 110, .22, .55, 1.0, .0)


def _biplane(parent, loc, yaw, k=1.0):
    e = st.empty("swordfish", loc, parent)
    e.rotation_euler, e.scale = (0, 0, yaw), (k,) * 3
    g, d = _get("planegrey", (.150, .165, .160), (.330, .350, .335), (.6, .8), 3, .2), _steel(True)
    st.tube("fuselage", [(.9, 0, .55), (0, 0, .58), (-1.5, 0, .62)], .20, g, e, lambda u: 1.15 - .8 * u)
    for z in (.36, 1.08):
        st.box("wing", (.62, 3.3, .05), (.35, 0, z), g, .02, parent=e)
    for y in (-1.3, -.7, .7, 1.3):
        for x in (.15, .55):
            st.box("strut", (.03, .02, .72), (x, y, .72), d, 0, parent=e)
    st.box("tailplane", (.36, 1.2, .035), (-1.45, 0, .66), g, .01, parent=e)
    st.box("fin", (.36, .035, .46), (-1.45, 0, .88), g, .01, parent=e)
    st.box("propeller", (.03, .10, 1.2), (1.18, 0, .55), d, .01, (.6, 0, 0), e)
    for y in (-.4, .4):
        dr.ball("wheel", .15, d, (.55, y, .15), e, 1, 14)
    return e


def sam_carrier(ctx):
    """November 1941, sunset near Gibraltar: the great aircraft carrier lies leaning far over, planes sliding on her deck, a destroyer standing by, and the cat is back on another plank, with a launch coming to fetch it."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(14)
    sky._daysky((.070, .090, .200), (1.0, .50, .22), .80, .7)
    gs._ocean(ctx, -.75, 7.5, .45, .95, (.008, .020, .034), (.070, .070, .080), .16, size=30, near=-16)
    e = st.empty("carrier", (3.0, 30, -.75))
    g, d = _steel(), _steel(True)
    K = 1.12
    e.scale, e.rotation_euler = (K,) * 3, (0, 0, 0)
    _hull(e, 21, 3.0, 2.5, g, .3, .18)
    deck = _get("flightdeck", (.060, .064, .066), (.165, .170, .170), (.7, .9), 2.2, .3, 12)
    n, v = 40, []
    for z in (0, .22):
        for s in (-1, 1):
            for i in range(n + 1):
                u = i / n
                v.append((-11.6 + 23.0 * u, s * 2.0 * min(1, (1 - u) * 7 + .30) * min(1, u * 9 + .5), 3.15 + z - .5 * max(0, .06 - u) * 12 * .3))
    k = n + 1
    st.mesh_obj("deckslab", v, [(2 * k + i, 2 * k + i + 1, 3 * k + i + 1, 3 * k + i) for i in range(n)] + [(a * k + i, a * k + i + 1, (a + 2) * k + i + 1, (a + 2) * k + i) for a in (0, 1) for i in range(n)] + [(i, i + 1, k + i + 1, k + i) for i in range(n)], deck, False, e)
    line = _get("deckline", (.44, .44, .42), (.66, .66, .62), (.7, .9), 5, .2)
    for i in range(18):
        st.box("dash", (.62, .07, .01), (-10 + 1.15 * i, 0, 3.385), line, 0, parent=e)
    for s in (-1, 1):                                         # gallery openings and guns along the side
        for i in range(20):
            st.box("gallery", (.46, .06, .30), (-9.0 + .86 * i, s * 1.50, 2.35), d, .02, parent=e)
        for i in range(26):
            o = st.lathe("port", [(0, .02), (.05, .02), (.06, 0)], d, 10, e)
            o.location, o.rotation_euler = (-8.6 + .62 * i, s * 1.505, 1.45), (-s * math.pi / 2, 0, 0)
        for x in (-7, -5.4, 4.6, 6.2):
            _gun(e, (x, s * 1.75, 2.75), s * math.pi / 2, .42, g)
    st.box("island", (3.6, .62, 1.0), (.9, -1.55, 3.85), g, .05, parent=e)
    st.box("island2", (1.6, .60, .9), (1.6, -1.55, 4.7), g, .05, parent=e)
    st.tube("bigfunnel", [(-.1, -1.55, 4.2), (-.1, -1.55, 5.1), (-.12, -1.55, 5.9)], .42, g, e)
    st.tube("bigfunneltop", [(-.12, -1.55, 5.85), (-.12, -1.55, 5.98), (-.12, -1.55, 6.08)], .44, d, e)
    st.tube("islandmast", [(1.5, -1.55, 5.0), (1.5, -1.55, 6.4), (1.5, -1.55, 7.8)], .05, d, e)
    st.box("masthead", (.5, .5, .3), (1.5, -1.55, 6.3), g, .04, parent=e)
    for i in range(4):
        st.box("islandlight", (.10, .02, .12), (1.1 + .3 * i, -1.87, 4.75), st.glow("bridgelight", (1, .82, .52), 1.6), 0, parent=e)
    planes = [_biplane(e, (-7.6 + 2.6 * i, .35, 3.37), .15 * (i % 3), .62) for i in range(5)]
    for f in range(0, F + 3, 3):
        t = f / fps
        lean = .30 + .10 * st.smooth(f / F)
        e.rotation_euler = (lean, .02 + .012 * math.sin(t * .5), .10)
        e.location = (3.0, 30, -1.0 - .25 * st.smooth(f / F) + .06 * math.sin(t * .7))
        e.keyframe_insert("rotation_euler", frame=f)
        e.keyframe_insert("location", frame=f)
        for i, p in enumerate(planes):
            p.location.y = .35 - 1.15 * st.smooth((f / F - .1 - .1 * i) / .7)
            p.keyframe_insert("location", frame=f)
    ce._steam(ctx, [(2.2, 29, 5.2, 2.4), (4.0, 30, 5.4, 2.6), (.4, 30, 4.4, 2.2)], 13, .16, (.16, .13, .13), 1.3, 5.5, 6, 1.4, "carriersmoke")
    e2 = _destroyer(ctx, (-3.4, 38, -.75), .15, .95, True)
    _float(ctx, e2, (-5.5, 38, -.70), (.08, .015), .9, 0, (.12, 0))
    # the launch
    b = st.empty("launch", (0, 0, 0))
    b.rotation_euler = (0, 0, -2.95)
    gs._boat(b, (0, 0, .1), 1.05, 0)
    for i, (x, y, arms) in enumerate(((.95, 0, ((1.7, .3), (.5, .7))), (-.1, .22, ((.5, .8), (.5, .8))), (-.2, -.24, ((.5, .8), (2.3, .4))), (-1.15, 0, ((1.0, .9), (.4, .6))))):
        s = _sailor((0, 0, 0), 0, i, .82, arms)
        s.parent, s.location, s.rotation_euler = b, (x, y, -.12), (.06, 0, math.pi / 2 + .2 * math.sin(i * 2))
    _float(ctx, b, (4.3, 8.6, -.52), (.10, .05), 1.2, 1, (-.10, -.16))
    _plankcat(ctx, (1.45, 2.0, -.42), 1.75, .20)
    c = st.empty("crate", (0, 0, 0))
    crate = gs._wood("cratewood", (.120, .075, .040), (.340, .225, .130))
    st.box("cratebox", (.55, .55, .55), (0, 0, 0), crate, .02, parent=c)
    _float(ctx, c, (-1.7, 5.4, -.6), (.10, .2), 1.2, 2)
    _raft()
    st.light("SUN", (-7.5, 12, 3.0), (0, 6, 0), 3.0, (1, .56, .28), .03)
    st.light("SUN", (-4, -6, 6), (1, 10, 0), .8, (.62, .72, 1), .2)
    st.light("AREA", (-3.8, -5.0, 4.8), (.8, .8, .6), 340, (1, .80, .58), 2.8).visible_glossy = False
    st.light("AREA", (4.6, -2.8, 4.6), (1.6, 2.3, .2), 300, (.56, .72, 1), 2.6).visible_glossy = False
    st.camera((-.5, -7.9, 2.5), (.30, 2, 2.35), ctx.move, ctx.amount, F, 30, (1.45, 2.1, .6), 7)
    st.grade((.90, .54, .38), 22, 130, .30, .5, 1.0, .08)


def sam_radio(ctx):
    """A sailors' home in Northern Ireland, 1942: a coal fire, armchairs, rain on the window, old seamen leaning in, and on the table a big silver microphone, with the cat in front of it, live on the air."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1942)
    st.world_color((.022, .018, .018), .5)
    st.box("floor", (16, 18, .1), (0, 0, -.05), gs._planks("homefloor", (.070, .040, .022), (.215, .135, .078), .22), 0)
    paper, wood = _get("wallgreen", (.055, .085, .065), (.140, .190, .145), (.85, .97), 1.4, .2), gs._wood("homewood", (.070, .036, .019), (.215, .125, .068))
    st.box("wall", (16, .3, 9), (0, 4.4, 4.5), paper, 0)
    for i in range(34):
        st.box("stripe", (.045, .02, 5.5), (-7 + .45 * i, 4.24, 4.3), _get("wallstripe", (.090, .125, .095), (.195, .245, .190), (.85, .97), 2, .1), 0)
    for i in range(16):
        st.box("wainscot", (.92, .08, 1.35), (-7 + .96 * i, 4.22, .68), wood, .03)
    st.box("dado", (16, .16, .10), (0, 4.20, 1.42), wood, .02)
    # fireplace
    FX = 3.55
    brick = dr.blocks("hearthbrick", (.150, .050, .032), (.330, .130, .085), (.10, .09, .08), (2.6, 2.6, 5.4), 1.0, .5, (.85, .95))
    st.box("breast", (2.3, .8, 2.3), (FX, 4.0, 1.15), brick, .02)
    st.box("firebox", (1.15, .3, 1.1), (FX, 3.52, .65), _get("soot", (.006, .005, .005), (.022, .018, .016), (.9, .98), 3, .4), .02)
    st.box("mantel", (2.7, .60, .13), (FX, 3.75, 2.36), wood, .03)
    st.box("hearth", (2.5, .9, .10), (FX, 3.1, .05), brick, .02)
    coal = ce._burncoal("homecoal", .9)
    for i in range(34):
        s = r.uniform(.07, .14)
        o = st.rock("coal", (s, s, s * .8), coal, i % 9, 2, .3)
        o.location = (FX + r.uniform(-.42, .42), 3.36 + r.uniform(-.08, .1), .24 + r.uniform(0, .18))
    for i in range(6):
        dr.flame(ctx, (FX - .36 + .145 * i, 3.34, .34), r.uniform(.22, .40), 30, None, i, i % 2 == 0)
    for i in range(9):
        st.box("grate", (.03, .03, .42), (FX - .5 + .125 * i, 3.16, .24), _steel(True), 0)
    st.box("grate", (1.12, .03, .03), (FX, 3.16, .44), _steel(True), 0)
    # on the mantel: ship in a bottle, clock
    o = st.lathe("bottle", [(0, 0), (.15, 0), (.16, .04), (.16, .46), (.06, .56), (.055, .68), (.07, .70)], dr.glass("bottleglass", (.82, .95, .90), 1.25), 32)
    o.location, o.rotation_euler = (FX - .98, 3.75, 2.60), (0, math.pi / 2, 0)
    e = st.empty("bottleship", (FX - .74, 3.75, 2.545))
    st.box("minihull", (.26, .06, .05), (0, 0, 0), wood, .015, parent=e)
    for x in (-.07, .06):
        st.box("minisail", (.012, .10, .12), (x, 0, .09), _get("capwhite", (.58, .58, .56), (.84, .84, .82), (.6, .85), 4, .2), 0, parent=e)
    st.box("mantelclock", (.46, .20, .50), (FX + .45, 3.75, 2.68), wood, .08)
    o = st.lathe("clockface", [(0, .012), (.16, .012), (.17, 0)], _get("paperwarm", (.52, .48, .38), (.76, .72, .60), (.8, .95), 3, .1), 32)
    o.location, o.rotation_euler = (FX + .45, 3.645, 2.72), (math.pi / 2, 0, 0)
    for a, L in ((.9, .10), (-.6, .14)):
        st.tube("clockhand", [(FX + .45, 3.62, 2.72), (FX + .45 + L * .5 * math.sin(a), 3.62, 2.72 + L * .5 * math.cos(a)), (FX + .45 + L * math.sin(a), 3.62, 2.72 + L * math.cos(a))], .008, _steel(True))
    # window with rain, blackout curtain, harbour print
    WX, WZ = -1.25, 3.35
    st.box("night", (1.5, .06, 1.75), (WX, 4.22, WZ), st.glow("rainwindow", (.050, .085, .140), 1.0), 0)
    for bx, bz, sx, sz in ((0, .92, 1.75, .13), (0, -.92, 1.85, .15), (-.8, 0, .12, 1.8), (.8, 0, .12, 1.8), (0, 0, .05, 1.75), (0, .1, 1.5, .05)):
        st.box("sash", (sx, .16, sz), (WX + bx, 4.14, WZ + bz), wood, .015)
    drop = dr.hide(dr.ball("raindrop", 1, st.glow("dropglow", (.90, .95, 1), 1.0), (0, 0, 0), None, 1, 8))
    for i in range(40):
        x, ph, s_ = WX + r.uniform(-.7, .7), r.random(), r.uniform(.25, .7)
        o = dr.copy(drop, (0, 0, 0), (0, 0, 0), 1)
        o.scale = (.007, .007, .022)
        for f in range(0, F + 3, 3):
            u = (f / fps * s_ + ph) % 1
            o.location = (x + .02 * math.sin(u * 20), 4.17, WZ + .85 - 1.7 * u)
            o.keyframe_insert("location", frame=f)
    cloth = _get("blackout", (.10, .024, .020), (.24, .065, .052), (.8, .95), 6, .4, 20)
    for s in (-1, 1):
        N, K_, v = 16, 8, []
        for j in range(K_ + 1):
            for i in range(N + 1):
                v.append((WX + s * (1.02 - .46 * i / N), 4.02 - .06 * math.sin(i * 1.6), WZ + 1.05 - 2.2 * j / K_))
        st.mesh_obj("curtain", v, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(K_) for i in range(N)], cloth, True)
    st.box("printframe", (1.35, .06, .95), (1.05, 4.20, 3.5), wood, .02)
    st.box("print", (1.15, .03, .76), (1.05, 4.16, 3.5), _get("seaprint", (.10, .17, .20), (.46, .52, .50), (.7, .9), 3, .1), 0)
    st.mesh_obj("printship", [(.70, 4.135, 3.36), (1.36, 4.135, 3.36), (1.44, 4.135, 3.48), (.62, 4.135, 3.46)], [(0, 1, 2, 3)], _steel(True), False)
    for x in (.88, 1.10, 1.28):
        st.mesh_obj("printsail", [(x - .09, 4.134, 3.50), (x + .09, 4.134, 3.50), (x + .05, 4.134, 3.76), (x - .05, 4.134, 3.76)], [(0, 1, 2, 3)], bpy.data.materials["capwhite"], False)
    # table, cat, microphone
    X, Y, T = 1.35, .95, 1.10
    st.lathe("roundtable", [(0, 0), (1.05, 0), (1.09, .03), (1.05, .07), (0, .07)], wood, 60).location = (X, Y, T - .07)
    st.lathe("tablepost", [(.50, 0), (.42, .07), (.10, .16), (.13, .55), (.08, T - .12), (.30, T - .07)], wood, 30).location = (X, Y, 0)
    st.lathe("doily", [(0, 0), (.62, 0), (.62, .008), (0, .008)], _get("lace", (.60, .57, .50), (.84, .81, .74), (.85, .97), 9, .4), 40).location = (X, Y, T)
    ac._cat(ctx, (X + .30, Y + .12, T + .01), -.62, 1.42, "tuxedo", 0, look=-.1)
    chrome, black = _get("micchrome", (.42, .42, .43), (.78, .78, .80), (.12, .28), 5, .1, metallic=1), _get("plasticblack", (.010, .010, .012), (.030, .030, .034), (.35, .55), 3, .1)
    MX, MY = X - .42, Y - .18
    st.lathe("micbase", [(0, 0), (.20, 0), (.21, .03), (.16, .06), (.04, .08), (0, .08)], black, 34).location = (MX, MY, T)
    st.tube("micstem", [(MX, MY, T + .05), (MX, MY, T + .35), (MX, MY, T + .66)], .022, chrome)
    m = st.empty("michead", (MX, MY, T + .86))
    m.rotation_euler = (0, 0, .75)
    st.box("micbody", (.26, .16, .38), (0, 0, 0), chrome, .07, parent=m)
    for i in range(7):
        st.box("micslot", (.21, .166, .018), (0, 0, -.13 + .043 * i), black, .004, parent=m)
    st.box("micband", (.035, .175, .39), (0, 0, 0), chrome, .015, parent=m)
    st.tube("miccable", [(MX, MY + .1, T + .02), (MX - .3, MY + .3, T + .02), (X - 1.1, Y + .35, T - .1), (X - 1.25, Y + .8, .05), (X - 2.2, 2.6, .02)], .016, black)
    air = st.glow("onair", (1, .10, .06), 3.4)
    st.box("airbox", (.95, .16, .36), (1.05, 4.15, 4.55), black, .03)
    wow._text("ON AIR", .20, air, (1.05, 4.06, 4.55), extrude=.002)
    # listeners: two old seamen in jumpers, the woman who ran the place, a man with headphones
    M = sun._folk()
    knit = [_get("jumper%d" % i, a, c, (.9, .98), 5, .8, 30) for i, (a, c) in enumerate((((.020, .034, .060), (.065, .100, .165)), ((.17, .150, .120), (.38, .350, .290)), ((.085, .040, .022), (.215, .115, .066))))]
    beard = _get("beardwhite", (.44, .43, .41), (.74, .73, .70), (.85, .97), 9, .8, 40)
    for i, (x, y, yaw, arms) in enumerate(((X - 1.25, 2.0, .95, ((.5, .9), (.4, 1.9))), (X + 1.45, 1.55, -1.05, ((.9, 1.2), (.9, 1.2))), (X + .55, 2.35, -.15, ((.6, 1.2), (.6, 1.2))))):
        g, hh = sun._man((x, y, 0), yaw, knit[i], _get("suitgrey", (.036, .038, .044), (.105, .110, .125), (.8, .95), 4, .4, 26), M["skin"], M["hat"], (.98, 1.0, .92)[i], arms)
        for o in list(g.children):
            if o.name.startswith("hat"):
                bpy.data.objects.remove(o)
        if i < 2:
            st.lathe("peakcap", [(.150, 0), (.155, .05), (.175, .08), (.13, .13), (0, .14)], knit[0], 28, g).location = (0, .01, 1.77)
            st.box("peak", (.20, .12, .018), (0, -.17, 1.785), _get("plasticblack", (.010, .010, .012), (.030, .030, .034), (.35, .55), 3, .1), .008, parent=g)
            for q in range(16):
                dr.ball("whiskers", .044, beard, (-.095 + .0127 * q, -.105 - .03 * math.sin(q * .2), 1.645 - .035 * (q % 3)), g, 1, 10)
        else:
            dr.ball("hairroll", .150, _get("hairauburn", (.070, .026, .012), (.200, .085, .040), (.6, .8), 7, .6, 34), (0, .03, 1.765), g, .95, 22)
            st.lathe("skirt", [(.20, 1.02), (.26, .7), (.30, .38), (.27, .38), (0, .6)], _get("suitgrey", (0, 0, 0), (0, 0, 0)), 28, g)
            st.lathe("pearls", [(.10, -.012), (.112, 0), (.10, .012)], bpy.data.materials["lace"], 26, g).location = (0, -.02, 1.50)
        dr.swing(g, ctx, .06, .9 + .2 * i, i * 2, 2)
    # armchair, standard lamp
    arm = _get("armchairred", (.100, .022, .018), (.235, .066, .052), (.8, .95), 3, .5, 20)
    for sx, sy, sz, x, y, z in ((1.25, 1.1, .45, 0, 0, .35), (1.25, .30, 1.25, 0, .50, .95), (.27, 1.1, .62, -.62, 0, .62), (.27, 1.1, .62, .62, 0, .62)):
        st.box("armchair", (sx, sy, sz), (-2.45 + x, 2.95 + y, z), arm, .12)
    st.tube("lampstand", [(-3.35, 3.4, 0), (-3.35, 3.4, 1.4), (-3.35, 3.4, 2.7)], .035, wood)
    st.lathe("lampshade", [(.48, 0), (.28, .50)], st.glow("shadeglow", (1, .66, .34), 1.5), 40).location = (-3.35, 3.4, 2.6)
    q = st.light("POINT", (-3.0, 2.9, 2.9), (0, 0, 0), 110, (1, .68, .36), .3)
    q.visible_camera = q.visible_glossy = False
    q = st.light("SPOT", (X - .5, -1.6, 5.2), (X + .1, Y, T + .5), 520, (1, .86, .64), .2)
    q.data.spot_size, q.data.spot_blend, q.visible_camera = .55, .8, False
    st.light("AREA", (-3.4, -4.6, 4.4), (-.2, .2, .8), 200, (1, .84, .62), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -3.6, 5.0), (1.6, 1.8, 1.4), 170, (.58, .72, 1), 2.8).visible_glossy = False
    st.camera((-.5, -7.6, 2.6), (.40, 1.5, 2.15), ctx.move, ctx.amount, F, 30, (1.45, 1.2, 1.6), 6)
    st.grade(bloom=.5, threshold=1.0, exposure=.12)


def sam_files(ctx):
    """An archive at night: a board of clippings, ship photographs and red string, and in the lamplight two framed pictures that both say OSCAR, showing two quite different cats."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2)
    st.world_color((.016, .016, .022), .5)
    wood = gs._wood("archivewood", (.060, .032, .018), (.190, .112, .062))
    st.box("floor", (16, 18, .1), (0, 0, -.05), gs._planks("archivefloor", (.050, .032, .020), (.160, .105, .064), .22), 0)
    st.box("wall", (16, .3, 9), (0, 4.4, 4.5), _get("archivewall", (.050, .058, .072), (.120, .134, .160), (.85, .97), 1.2, .2), 0)
    # shelves of box files on both sides
    for x0 in (-4.6, 5.2):
        for z in (.5, 1.45, 2.4, 3.35, 4.3, 5.25):
            st.box("shelf", (2.7, .55, .06), (x0, 4.0, z), wood, .01)
            for i in range(9):
                h = r.uniform(.55, .76)
                st.box("boxfile", (.22, .42, h), (x0 - 1.18 + .29 * i, 3.98, z + .03 + h / 2), _get("file%d" % (i % 4), *(((.20, .050, .035), (.40, .13, .095)), ((.040, .070, .090), (.115, .165, .205)), ((.18, .14, .085), (.39, .32, .215)), ((.050, .070, .046), (.140, .175, .120)))[r.randrange(4)], (.7, .9), 3, .3), .015)
        for s in (-1.4, 1.4):
            st.box("upright", (.08, .6, 6.2), (x0 + s, 4.0, 3.1), wood, .01)
    # board
    BX, BZ, BW, BH = 1.0, 3.95, 4.7, 2.75
    cork = _get("corkboard", (.150, .088, .044), (.360, .235, .130), (.9, .98), 12, .7, 30)
    st.box("board", (BW, .08, BH), (BX, 4.16, BZ), cork, 0)
    for bx, bz, sx, sz in ((0, BH / 2, BW + .2, .11), (0, -BH / 2, BW + .2, .11), (-BW / 2, 0, .11, BH), (BW / 2, 0, .11, BH)):
        st.box("boardframe", (sx, .14, sz), (BX + bx, 4.13, BZ + bz), wood, .02)
    paper, ink, grey = _get("paperwarm", (.52, .48, .38), (.76, .72, .60), (.8, .95), 3, .1), _get("posterink", (.006, .006, .008), (.018, .018, .022), (.6, .8)), _get("photogrey", (.16, .16, .155), (.44, .44, .43), (.25, .4), 2.2, .05)
    red = _get("yarnred", (.42, .018, .014), (.70, .050, .038), (.8, .95), 20, .3)
    pins = []
    for i, (x, z, w, h, kind) in enumerate(((-1.75, .72, 1.0, .72, "ship"), (0, .80, 1.0, .72, "ship"), (1.70, .72, 1.05, .72, "carrier"), (-1.72, -.55, 1.05, 1.15, "news"), (1.72, -.55, 1.05, 1.15, "news"), (0, -.62, .85, .95, "note"))):
        e = st.empty("clip", (BX + x, 4.10, BZ + z))
        e.rotation_euler = (0, r.uniform(-.06, .06), 0)
        st.box("clippaper", (w, .008, h), (0, 0, 0), paper, 0, parent=e)
        if kind in ("ship", "carrier"):
            st.box("clipphoto", (w - .10, .006, h - .10), (0, -.006, 0), grey, 0, parent=e)
            P = [(-.36, -.10), (.34, -.10), (.42, .0), (-.38, .0)] if kind == "ship" else [(-.38, -.12), (.34, -.12), (.42, .05), (-.42, .05)]
            st.mesh_obj("shipshape", [(a, -.012, b) for a, b in P], [(0, 1, 2, 3)], ink, False, e)
            for a, b, c, d in (((-.05, .0, .16, .12), (-.01, .12, .07, .16), (.16, .0, .10, .07), (-.22, .0, .10, .07)) if kind == "ship" else ((.02, .05, .20, .10), (.05, .15, .06, .13))):
                st.box("shipbit", (c, .004, d), (a, -.012, b + d / 2), ink, 0, parent=e)
            wow._text(("1", "2", "3")[i], .16, red, (w / 2 - .15, -.014, h / 2 - .16), parent=e, extrude=.001)
        elif kind == "news":
            wow._text(("CAT SAVED", "MORE LIVES")[i == 4], .125, ink, (0, -.008, h / 2 - .14), parent=e, extrude=.0008)
            for c in (-.26, .24):
                for q in range(16):
                    st.box("column", (.40 * r.uniform(.8, 1), .003, .011), (c, -.006, h / 2 - .28 - .049 * q), ink, 0, parent=e)
        else:
            wow._text("?", .72, red, (0, -.008, 0), parent=e, extrude=.002)
        p = (BX + x, 4.05, BZ + z + h / 2 - .05)
        dr.ball("pin", .036, _get("pinred", (.50, .020, .016), (.74, .050, .040), (.12, .25), 2, 0), p, None, 1, 14)
        pins.append(p)
    for a, b in ((0, 1), (1, 2), (0, 3), (2, 4), (1, 5), (3, 5), (4, 5)):
        p, q = pins[a], pins[b]
        st.tube("yarn", [p, tuple((s + t) / 2 - (.05 if k == 2 else 0) for k, (s, t) in enumerate(zip(p, q))), q], .009, red)
    # desk with the two framed pictures
    X, Y, T = 1.35, 1.15, 1.08
    st.box("desk", (3.5, 1.35, .10), (X, Y, T - .05), wood, .02)
    st.box("deskfront", (3.3, .06, .55), (X, Y - .55, T - .38), wood, .02)
    for x in (-1.6, 1.6):
        for y in (-.55, .55):
            st.box("deskleg", (.12, .12, T - .1), (X + x, Y + y, (T - .1) / 2), wood, .01)
    brass = _get("coingold", (.52, .30, .050), (.90, .62, .18), (.16, .30), 6, .2, metallic=1)
    for i, (x, kind, cs) in enumerate(((-.82, "tuxedo", 0), (.62, "tabby", 1))):
        e = st.empty("portrait", (X + x, Y + .18, T))
        e.rotation_euler = (0, 0, (.10, -.08)[i])
        W, H = .98, 1.28
        st.box("portraitback", (W, .05, H), (0, .28, H / 2 + .02), _get("sepiaback%d" % i, (.20, .155, .105), (.46, .385, .285), (.6, .8), 1.4, .1), 0, parent=e)
        for bx, bz, sx, sz in ((0, H / 2, W + .16, .11), (0, -H / 2, W + .16, .11), (-W / 2, 0, .11, H), (W / 2, 0, .11, H)):
            st.box("goldframe", (sx, .16, sz), (bx, .0, H / 2 + .07 + bz), brass, .035, parent=e)
        c = ac._cat(ctx, (0, .09, .13), .0, .98, kind, cs, parent=e)
        c.scale = (.98, .42, .98)                             # a flat, printed look: they are pictures
        st.box("nameplate", (.52, .03, .13), (0, -.10, .065), brass, .01, parent=e)
        wow._text("OSCAR", .10, ink, (0, -.118, .065), parent=e, extrude=.001)
        q = st.light("SPOT", (X + x, Y - 1.3, T + 2.6), (X + x, Y + .2, T + .7), 95, (1, .86, .62), .08)
        q.data.spot_size, q.data.spot_blend, q.visible_camera, q.visible_glossy = .62, .7, False, False
    # magnifier sweeping from one to the other
    g = st.empty("magnifier", (X, Y - .42, T + .62))
    st.tube("lensrim", [(.24 * math.cos(TAU * i / 40), 0, .24 * math.sin(TAU * i / 40)) for i in range(41)], .022, brass, g)
    st.lathe("lens", [(0, .012), (.23, .004), (.23, -.004), (0, -.012)], dr.glass("lensglass", (.95, .98, 1), 1.3), 40, g).rotation_euler = (math.pi / 2, 0, 0)
    st.tube("lenshandle", [(.17, 0, -.17), (.30, -.05, -.31), (.44, -.10, -.46)], .034, wood, g)
    for f in range(0, F + 2, 2):
        u = .5 - .5 * math.cos(f / F * TAU * .95)
        g.location = (X - .78 + 1.36 * u, Y - .42, T + .90 + .05 * math.sin(f / fps * 1.4))
        g.keyframe_insert("location", frame=f)
    lampm = _get("lampgreen", (.010, .060, .036), (.030, .130, .080), (.15, .3), 3, .1)
    st.lathe("lampfoot", [(0, 0), (.17, 0), (.16, .04), (.03, .07), (.022, .62), (0, .62)], brass, 30).location = (X + 1.45, Y + .15, T)
    o = st.lathe("bankershade", [(.02, .17), (.13, .14), (.17, 0), (.155, 0), (.12, .12), (0, .15)], lampm, 34)
    o.location, o.scale = (X + 1.45, Y + .10, T + .58), (1.7, 1, 1)
    q = st.light("POINT", (X + 1.40, Y - .02, T + .52), (0, 0, 0), 30, (1, .76, .44), .08)
    q.visible_camera = q.visible_glossy = False
    for i in range(6):
        st.box("filepaper", (.52, .70, .006), (X - 1.42 + r.uniform(-.05, .05), Y - .12, T + .006 + .007 * i), paper, 0, (0, 0, r.uniform(-.3, .3)))
    q = st.light("SPOT", (BX - .4, -.4, 6.4), (BX, 4.1, BZ), 1000, (1, .88, .68), .3)
    q.data.spot_size, q.data.spot_blend, q.visible_camera = .75, .8, False
    st.light("AREA", (-3.4, -4.6, 4.4), (-.2, .2, .8), 190, (1, .84, .64), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -3.6, 5.0), (1.6, 1.8, 1.4), 170, (.52, .68, 1), 2.8).visible_glossy = False
    st.motes(60, ((-3, 5), (-2, 4), (.6, 5)), .005, st.glow("dustgold", (1, .78, .45), 2.0), F, (.02, 0, .02), 5)
    st.camera((-.5, -7.6, 2.6), (.45, 1.5, 2.25), ctx.move, ctx.amount, F, 30, (1.35, 1.3, 1.7), 6)
    st.grade(bloom=.45, threshold=1.0, exposure=.12)


ALL = (sam_plank, sam_deck, sam_carrier, sam_radio, sam_files)
DAY = ((1, .92, .78), (.60, .78, 1), 1.0)
WARM = ((1, .84, .62), (.56, .70, 1), .9)
_S = dict(at=(-1.15, -2.4, 0), scale=.80, yaw=28, outfit="none", calm=.35, front=dict(at=(-.85, -2.9, 0), yaw=0), light=WARM)
SETS = {
    "sam_plank": dict(_S, hero=(1.55, 2.3, .7), look=(1.6, 2.3, .9), act="brace", cam=((-.5, -7.9, 2.5), (.30, 2, 2.35), 30), at=(-1.05, -2.5, 0), light=DAY),
    "sam_deck": dict(_S, hero=(1.45, 1.2, 1.5), look=(1.45, 1.2, 1.7), act="point", cam=((-.5, -7.7, 2.5), (.40, 1.6, 2.25), 30), light=DAY),
    "sam_carrier": dict(_S, hero=(1.45, 2.1, .7), look=(1.6, 8, 2.0), act="brace", cam=((-.5, -7.9, 2.5), (.30, 2, 2.35), 30), at=(-1.05, -2.5, 0)),
    "sam_radio": dict(_S, hero=(1.45, 1.1, 1.6), look=(1.45, 1.1, 1.8), act="amazed", cam=((-.5, -7.6, 2.6), (.40, 1.5, 2.15), 30)),
    "sam_files": dict(_S, hero=(1.35, 1.3, 1.7), look=(1.4, 1.4, 2.0), act="lean_in", cam=((-.5, -7.6, 2.6), (.45, 1.5, 2.25), 30)),
}
