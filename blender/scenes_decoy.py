"""The Ghost Army of 1944. Four soldiers lift a tank over their heads, a field of rubber tanks being blown up like balloons, the artists' workshop, a truck of giant speakers in a night forest, the real army crossing the Rhine, and a gold medal decades later."""
import math
import random

import bpy

import dressing as dr
import scenes_centralia as ce
import scenes_falls as fa
import scenes_ghost as gs
import scenes_hachi as hc
import scenes_sky as sky
import scenes_sun as sun
import scenes_wojtek as wj
import scenes_wow as wow
import studio as st

TAU = math.tau
_get, _bump = fa._get, fa._bump


def _rubber():
    """Painted olive rubber: a soft sheen, small puckers and creases."""
    return _get("oliverubber", (.052, .058, .026), (.165, .172, .088), (.34, .52), 2.2, .55, 9)


def _solid(name, pts, w, mat, parent, bevel=.10, x=0.0):
    """A side outline (y, z) given a width and soft inflated edges."""
    n = len(pts)
    v = [(x + s * w / 2, y, z) for s in (-1, 1) for y, z in pts]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    o = st.mesh_obj(name, v, f, mat, True, parent)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method = bevel, 5, "NONE"
    o.modifiers.new("n", "WEIGHTED_NORMAL")
    return o


def _star(parent, loc, rot, R, mat):
    pts = [(R * (1 if i % 2 == 0 else .40) * math.sin(math.pi * i / 5), 0, R * (1 if i % 2 == 0 else .40) * math.cos(math.pi * i / 5)) for i in range(10)]
    o = st.mesh_obj("star", [(0, 0, 0)] + pts, [(0, 1 + i, 1 + (i + 1) % 10) for i in range(10)], mat, False, parent)
    o.location, o.rotation_euler = loc, rot
    return o


def _sherman(loc, yaw, k=1.0, parent=None):
    """An inflatable Sherman, nose toward -Y: puffy hull, turret, drooping rubber gun, tracks, seams and an air valve. Returns root, gun."""
    e = st.empty("dummytank", loc, parent)
    e.rotation_euler, e.scale = (0, 0, yaw), (k, k, k)
    skin, dark, white, seam = _rubber(), _get("trackrubber", (.012, .012, .012), (.050, .048, .044), (.6, .85), 4, .6, 20), _get("starwhite", (.56, .55, .50), (.80, .79, .74), (.5, .7), 5, .3), _get("seamtape", (.034, .038, .018), (.105, .110, .056), (.6, .8), 6, .4)
    _solid("hull", [(-2.35, 1.20), (-1.50, 2.02), (2.30, 2.02), (2.55, 1.75), (2.60, 1.20)], 2.55, skin, e, .13)
    _solid("lowerhull", [(-2.62, .85), (-2.45, 1.28), (2.55, 1.28), (2.50, .60), (-2.20, .52)], 1.66, skin, e, .14)
    dr.ball("nosecast", .40, skin, (0, -2.34, .98), e, 1, 26).scale = (2.0, .82, .95)
    for s in (-1, 1):
        path = [(-2.35 + .37 * math.cos(a), .98 + .37 * math.sin(a)) for a in [math.pi * (.5 + i / 12 * .95) for i in range(13)]]
        path += [(-1.75 + 3.5 * i / 10, .22) for i in range(11)] + [(2.30 + .33 * math.cos(a), .90 + .33 * math.sin(a)) for a in [math.pi * (-.42 + i / 12 * .92) for i in range(13)]] + [(1.6 - 3.2 * i / 8, 1.24) for i in range(9)]
        n = len(path)
        v, f = [], []
        for i, (y, z) in enumerate(path):
            cy, cz = 0, .72
            d = math.hypot(y - cy, z - cz) or 1
            iy, iz = y - .10 * (y - cy) / d * 1.0, z - .10 * (z - cz) / d
            v += [(s * .85, y, z), (s * 1.27, y, z), (s * 1.27, iy, iz), (s * .85, iy, iz)]
            j = (i + 1) % n
            f += [(4 * i + q, 4 * i + (q + 1) % 4, 4 * j + (q + 1) % 4, 4 * j + q) for q in range(4)]
        st.mesh_obj("track", v, f, dark, False, e)
        for i in range(46):                                   # pads round the outside
            u = i / 46 * n
            a, b = path[int(u) % n], path[(int(u) + 1) % n]
            t = u % 1
            y, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            st.box("trackpad", (.44, .15, .05), (s * 1.06, y, z), dark, .012, (math.atan2(b[1] - a[1], b[0] - a[0]), 0, 0), e)
        for y, z, R in [(-2.35, .98, .28), (2.30, .90, .25)] + [(-1.55 + .62 * i, .46, .235) for i in range(6)]:
            w = st.lathe("wheel", [(0, .07), (R * .35, .08), (R * .42, .02), (R * .8, .03), (R, .06), (R, -.12), (0, -.12)], skin, 26, e)
            w.location, w.rotation_euler = (s * 1.22, y, z), (0, s * math.pi / 2, 0)
        st.tube("hullseam", [(s * 1.285, -2.15, 1.36), (s * 1.285, 0, 1.36), (s * 1.285, 2.5, 1.36)], .014, seam, e)
        _star(e, (s * 1.29, .35, 1.68), (0, 0, s * math.pi / 2), .27, white)
    T = st.empty("turret", (0, -.05, 2.02), e)
    o = st.lathe("turretbody", [(.0, .78), (.45, .77), (.72, .69), (.88, .48), (.93, .24), (.86, .05), (.70, -.04), (0, -.04)], skin, 56, T)
    o.scale = (1, 1.18, 1)
    _solid("bustle", [(.60, .10), (.60, .64), (1.45, .58), (1.45, .16)], 1.0, skin, T, .12)
    for a in range(8):
        q = TAU * a / 8 + .2
        st.tube("turretseam", [(.45 * math.cos(q), .45 * 1.18 * math.sin(q), .776), (.76 * math.cos(q), .76 * 1.18 * math.sin(q), .672), (.905 * math.cos(q), .905 * 1.18 * math.sin(q), .42), (.93 * math.cos(q), .93 * 1.18 * math.sin(q), .22)], .010, seam, T)
    st.lathe("cupola", [(0, .16), (.20, .15), (.27, .10), (.28, 0), (0, 0)], skin, 34, T).location = (.34, .22, .74)
    st.lathe("hatch", [(0, .10), (.18, .09), (.22, 0), (0, 0)], skin, 30, T).location = (-.36, .10, .74)
    G = st.empty("gun", (0, -.98, .36), T)
    st.box("mantlet", (.86, .34, .52), (0, 0, 0), skin, .14, parent=G)
    st.tube("barrel", [(0, -.1, 0), (0, -1.2, 0), (0, -2.35, -.05)], .088, skin, G, lambda u: 1.15 - .25 * u)
    dr.ball("muzzle", .078, dark, (0, -2.36, -.05), G, 1, 16)
    _star(T, (0, -1.10 * .985, .70), (-.95, 0, 0), .10, white)
    for s in (-1, 1):
        _star(T, (s * .915, .10, .34), (0, -s * .16, s * math.pi / 2), .20, white)
    _star(e, (0, -2.02, 1.56), (-.80, 0, 0), .24, white)
    st.lathe("valve", [(0, .10), (.035, .10), (.035, .02), (.07, 0), (0, 0)], _get("valvebrass", (.30, .19, .06), (.62, .43, .16), (.2, .4), 5, .3, metallic=.9), 18, e).location = (.9, 2.2, 2.02)
    return e, G


def _gi(loc, yaw, i=0, k=1.06, arms=((.4, .6), (.4, .6)), helmet=True, sit=False):
    """An American soldier in a round steel helmet."""
    g, h = wj._soldier(loc, yaw, i, k, arms, "helmet" if helmet else "none", sit)
    for o in list(g.children):
        if o.name.startswith(("brodie", "beret", "eagle", "chinstrap")):
            dr.hide(o)
    if helmet:
        st.lathe("m1helmet", [(0, .185), (.06, .180), (.115, .150), (.148, .095), (.158, .03), (.160, -.01), (.178, -.035), (.176, -.042), (.150, -.02), (.140, .06), (0, .15)], _get("m1steel", (.040, .046, .022), (.120, .130, .070), (.6, .85), 5, .5, 30), 34, g).location = (0, .0, 1.765)
    return g


def _bike(loc, yaw, k=1.0, lean=.12):
    e = st.empty("bicycle", loc)
    e.rotation_euler, e.scale = (0, lean, yaw), (k,) * 3
    steel, black = _get("bikesteel", (.40, .41, .42), (.66, .67, .68), (.15, .3), 5, .1, metallic=.9), _get("bikeblack", (.012, .014, .016), (.040, .046, .052), (.25, .4), 3, .1)
    for y in (-.54, .54):
        w = st.empty("bikewheel", (0, y, .34), e)
        st.tube("tyre", [(0, .33 * math.cos(TAU * i / 40), .33 * math.sin(TAU * i / 40)) for i in range(41)], .019, black, w)
        for i in range(12):
            a = TAU * i / 12
            st.tube("spoke", [(0, 0, 0), (0, .16 * math.cos(a), .16 * math.sin(a)), (0, .32 * math.cos(a), .32 * math.sin(a))], .0028, steel, w)
    for a, b in (((0, .54, .34), (0, .18, .30)), ((0, .54, .34), (0, .22, .82)), ((0, .18, .30), (0, .22, .88)), ((0, .18, .30), (0, -.34, .80)), ((0, .22, .80), (0, -.36, .84)), ((0, -.36, .90), (0, -.54, .34))):
        st.tube("bikeframe", [a, tuple((p + q) / 2 for p, q in zip(a, b)), b], .017, black, e)
    st.tube("handlebar", [(-.26, -.24, .98), (-.18, -.36, 1.00), (0, -.40, .97), (.18, -.36, 1.00), (.26, -.24, .98)], .013, steel, e)
    dr.ball("saddle", .10, _get("caseleather", (.055, .026, .012), (.160, .085, .045), (.35, .6), 4, .4, 20), (0, .24, .92), e, .5, 16).scale = (.9, 1.4, .45)
    st.tube("bread", [(.10, .40, .72), (.02, .62, .74), (-.06, .84, .73)], .045, _get("breadcrust", (.36, .19, .06), (.68, .42, .18), (.6, .8), 6, .5), e, lambda u: .7 + 1.2 * u * (1 - u))
    return e


def _meadow(ctx, center=(0, 14), size=90, extra=lambda x, y: 0):
    h = lambda x, y: (.09 * st.fbm(x, y, 2.4, 5, 4) + .03 * st.fbm(x, y, .6, 4, 6) + 4.2 * st.smooth((y - 26) / 24) + .8 * st.fbm(x, y, 9, 4, 8) * st.smooth((y - 14) / 10)) * (1 - _bump(x, y, -1.1, -2.5, 1.2)) + extra(x, y)
    st.terrain("meadow", size, 420, h, _get("meadowgrass", (.036, .052, .015), (.135, .150, .050), (.85, .98), 1.3, .9, 20), center)
    return h


def _grass(r, h, n=420, avoid=lambda x, y: False):
    T = [dr.hide(dr.tuft("meadowtuft%d" % i, _get("tuftgreen%d" % i, *c, (.6, .85), 4, .3), 26, .24, .15, i)) for i, c in enumerate((((.040, .062, .015), (.145, .175, .055)), ((.080, .080, .024), (.235, .215, .085))))]
    for i in range(n):
        x, y = r.uniform(-7, 9), r.uniform(-3.8, 14)
        if math.hypot(x + 1.1, y + 2.5) < .8 or avoid(x, y):
            continue
        dr.copy(T[i % 2], (x, y, h(x, y) - .02), (0, 0, r.uniform(0, 6)), r.uniform(.5, 1.1))


def _hedgerow(r, h, y, x0, x1, n=70):
    leaf = [ce._leafclump("hedge%d" % i, *c, 60, .26) for i, c in enumerate((((.020, .036, .010), (.085, .120, .036)), ((.036, .044, .012), (.125, .140, .048))))]
    for i in range(n):
        x = x0 + (x1 - x0) * i / n
        for q in range(5):
            dr.copy(leaf[(i + q) % 2], (x + r.gauss(0, .2), y + r.gauss(0, .35), h(x, y) + .15 + .30 * q), (r.uniform(0, 6), r.uniform(0, 6), 0), r.uniform(.9, 1.5))


def _farm(h, x, y, yaw=.2, k=1.0):
    e = st.empty("farmhouse", (x, y, h(x, y)))
    e.rotation_euler, e.scale = (0, 0, yaw), (k,) * 3
    stone, slate, dark = _get("farmstone", (.23, .19, .135), (.48, .41, .31), (.85, .97), 2.4, .8, 12), _get("rooftile", (.045, .048, .055), (.150, .155, .170), (.5, .8), 5, .5), _get("windowdark", (.010, .013, .018), (.030, .038, .050), (.08, .16), 2, .05)
    _solid("farmwalls", [(-1.4, 0), (-1.4, 1.9), (0, 3.0), (1.4, 1.9), (1.4, 0)], 4.4, stone, e, .02)
    a = math.atan2(1.1, 1.4)
    for s in (-1, 1):
        st.box("farmroof", (4.8, 2.05, .12), (0, s * .80, 2.50), slate, .02, (-s * a, 0, 0), e)
    for x_ in (-1.4, 0, 1.4):
        st.box("farmwin", (.5, .06, .75), (x_, -1.42, 1.15), dark, 0, parent=e)
        for s in (-1, 1):
            st.box("shutter", (.24, .07, .80), (x_ + s * .38, -1.44, 1.15), _get("shutterblue", (.055, .10, .14), (.14, .22, .28), (.5, .75), 4, .4), .01, parent=e)
    st.box("chimney", (.5, .5, 1.1), (1.6, .2, 3.1), stone, .03, parent=e)


def _daylights(warm=(1, .90, .74), sunpos=(-7, -4, 7), power=3.6):
    st.light("SUN", sunpos, (1, 4, 1), power, warm, .03)
    st.light("AREA", (-3.4, -4.8, 4.6), (.0, .2, .8), 230, (1, .95, .88), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -3.8, 5.0), (1.5, 1.6, 1.4), 200, (.84, .92, 1), 3).visible_glossy = False


def decoy_lift(ctx):
    """Normandy, 1944: four soldiers carry a whole tank over their heads across a meadow while two Frenchmen with bicycles stop and stare."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1944)
    sky._daysky((.090, .210, .470), (.88, .86, .80), 1.0, .7)
    h = _meadow(ctx)
    X, Y = 1.95, 3.4
    _grass(r, h, 420, lambda x, y: abs(x - .1) < .25 and y > 1)
    _hedgerow(r, h, 11.5, -10, 13, 80)
    _farm(h, -2.6, 16.5, .3, 1.25)
    leaf = ce._leafclump("applegreen", (.030, .055, .012), (.115, .160, .045), 60, .24)
    for x, y, k, s in ((-4.6, 9, 1.3, 4), (7.2, 10, 1.4, 9), (3.0, 15, 1.5, 6)):
        ce._tree(r, (x, y, h(x, y)), k, leaf, s)
    C = st.empty("carry", (X, Y, h(X, Y)))
    C.rotation_euler = (0, 0, -1.02)
    e, G = _sherman((0, 0, 1.92), 0, .86, C)
    for f in range(0, F + 3, 3):                              # it sways and wobbles like the balloon it is
        t = f / fps
        e.rotation_euler = (.030 * math.sin(t * 1.9), .045 * math.sin(t * 1.4 + 1), 0)
        e.location = (0, 0, 1.92 + .035 * math.sin(t * 2.8))
        G.rotation_euler = (.10 + .07 * math.sin(t * 2.8 + .8), 0, .03 * math.sin(t * 1.7))
        for o, c in ((e, "rotation_euler"), (e, "location"), (G, "rotation_euler")):
            o.keyframe_insert(c, frame=f)
    for i, (x, y) in enumerate(((-.82, -1.35), (.82, -1.35), (-.82, 1.45), (.82, 1.45))):
        g = _gi((x, y, 0), .0, i, 1.08, ((3.0, .10), (3.0, .10)))
        g.parent = C
        dr.swing(g, ctx, .05, 1.4, i, 1)
    for i, (x, y, yaw) in enumerate(((-.62, 2.5, 1.35), (.05, 1.45, 2.15))):  # the two cyclists
        _bike((x - .42, y - .05, h(x, y)), yaw + .1, 1.08)
        g = hc._suit((x, y, h(x, y)), yaw, 1 + i, 1.06, ((.55, .9), (1.5, 1.9)) if i else ((.6, .8), (.6, .8)), False)
        q = dr.ball("frenchberet", .150, _get("beretblack", (.010, .012, .022), (.036, .040, .060), (.9, .98), 7, .6), (.03, .0, 1.83), g, .45, 24)
        q.rotation_euler = (0, .2, 0)
        st.lathe("scarf", [(.10, -.03), (.13, 0), (.10, .04)], _get("redscarf", (.26, .022, .018), (.50, .062, .046), (.85, .97), 6, .6), 22, g).location = (0, -.005, 1.50)
        dr.swing(g, ctx, .05, .9, i, 2)
    _daylights()
    st.camera((-.5, -8.2, 2.1), (.45, 1.7, 2.30), ctx.move, ctx.amount, F, 28, (1.7, 3.0, 2.2), 7)
    st.grade((.78, .82, .86), 18, 110, .20, .5, 1.0, .04)


def decoy_field(ctx):
    """A foggy field at dawn. show=inflate: a flat green skin on the grass swells into a tank, its gun rising, a hose and compressor beside it. show=army: ranks of rubber tanks, trucks, tents and washing on a line, and an enemy plane droning overhead."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(23)
    army = ctx.p.get("show", "inflate") == "army"
    sky._daysky((.095, .170, .330), (1.0, .70, .50), .95, .6)
    h = _meadow(ctx)
    _grass(r, h, 380)
    X, Y = 1.75, 2.6
    e, G = _sherman((X, Y, h(X, Y) - .02), .62, .92)
    if not army:
        for f in range(0, F + 2, 2):                          # flat to full, with a wobble as it pops up
            t = f / fps
            u = st.smooth((t - .3) / 3.1)
            w = .05 * math.sin(t * 7) * math.exp(-max(0, t - 2.4) * 1.1) * (t > 1.5)
            e.scale = (.92 * (1.10 - .10 * u), .92 * (1.05 - .05 * u), .92 * (.20 + .80 * u + w))
            e.rotation_euler = (0, .10 * (1 - u) * math.sin(t * 3), .62)
            G.rotation_euler = (.75 * (1 - st.smooth((t - 1.6) / 1.9)) + .05 * math.sin(t * 5) * (t > 2), 0, .25 * (1 - u))
            for o, c in ((e, "scale"), (e, "rotation_euler"), (G, "rotation_euler")):
                o.keyframe_insert(c, frame=f)
        # compressor with a running wheel, hose to the valve
        P = hc._pal()
        c = st.empty("compressor", (3.75, 1.0, h(3.75, 1.0)))
        c.rotation_euler = (0, 0, -.4)
        green = _get("m1steel", (.040, .046, .022), (.120, .130, .070), (.6, .85), 5, .5, 30)
        q = st.lathe("airtank", [(0, -.55), (.16, -.53), (.22, -.44), (.22, .44), (.16, .53), (0, .55)], green, 34, c)
        q.location, q.rotation_euler = (0, 0, .34), (0, math.pi / 2, 0)
        st.box("engine", (.42, .34, .34), (-.12, 0, .72), P["iron"], .04, parent=c)
        for i in range(6):
            st.box("fin", (.44, .36, .018), (-.12, 0, .62 + .045 * i), green, 0, parent=c)
        w = st.empty("flywheel", (.24, -.02, .70), c)
        st.lathe("flyrim", [(.17, -.03), (.21, -.03), (.21, .03), (.17, .03), (.17, -.03)], P["iron"], 34, w).rotation_euler = (math.pi / 2, 0, 0)
        for i in range(4):
            st.box("flyspoke", (.36, .03, .03), (0, 0, 0), P["iron"], 0, (0, math.pi * i / 4, 0), w)
        for f in (0, F):
            w.rotation_euler = (0, f / fps * 9, 0)
            w.keyframe_insert("rotation_euler", frame=f)
        for s in (-1, 1):
            for y in (-.2, .2):
                st.tube("compleg", [(s * .4, y, .25), (s * .42, y * 1.2, .12), (s * .44, y * 1.4, 0)], .022, green, c)
        st.tube("hose", [(3.5, 1.1, h(3.5, 1.1) + .35), (3.1, .55, h(3.1, .6) + .04), (2.3, .35, h(2.3, .4) + .03), (1.6, .75, h(1.6, .8) + .03), (1.5, 1.3, h(1.5, 1.3) + .10), (1.55, 1.7, h(1.5, 1.7) + .25)], .032, _get("trackrubber", (.012, .012, .012), (.050, .048, .044), (.6, .85), 4, .6, 20))
        for i, (x, y, yaw, arms) in enumerate(((3.55, 2.1, .1, ((1.1, .4), (.4, .9))), (-.05, 2.7, .55, ((.3, .4), (1.3, 1.4))), (4.1, 3.7, -.3, ((.4, .6), (.4, .6))), (.4, 4.6, .3, ((.9, .8), (.9, .8))))):
            dr.swing(_gi((x, y, h(x, y)), yaw, i, 1.06, arms), ctx, .06, 1.1, i, 2)
        fl = [((-1.6, 6.5), .4, .9, 1.0), ((4.8, 6.6), .7, .9, .55), ((1.4, 9.0), .5, .9, 1.0), ((6.0, 11), .6, .9, 1.0), ((-3.6, 11), .4, .9, .4)]
        for (x, y), yaw, k, lift in fl:
            q, g_ = _sherman((x, y, h(x, y)), yaw, k)
            q.scale = (k, k, k * lift)
            g_.rotation_euler = (.6 * (1 - lift), 0, 0)
    else:
        for i, (x, y) in enumerate(((-1.7, 5.4), (4.7, 5.2), (1.6, 7.6), (-4.0, 9.4), (6.9, 9.6), (3.9, 11.2), (-.6, 11.4), (-6.5, 14), (1.8, 15), (5.6, 15.5), (9.6, 15), (-3, 16.5), (3.8, 19), (8.0, 20), (-.4, 20.5), (-6.4, 21))):
            q, g_ = _sherman((x, y, h(x, y) - .02), .62 + r.uniform(-.06, .06), .92)
            dr.swing(g_, ctx, .035, 1.3, i, 0)
        for i, (x, y) in enumerate(((-3.3, 6.6), (8.4, 6.2))):
            wj._truck((x, y, h(x, y)), .75, .72, False)
        for x, y in ((-2.7, 3.6), (5.3, 3.0)):
            wj._tent((x, y, h(x, y)), .3, .95, False)
        P = hc._pal()                                         # fake washing on a line
        for x in (2.9, 5.4):
            st.tube("linepole", [(x, .85, h(x, .8) - .1), (x, .85, .9), (x, .85, 1.75)], .030, P["wood"])
        rope = [(2.9 + 2.5 * i / 20, .85, 1.72 - .55 * (i / 20) * (1 - i / 20)) for i in range(21)]
        st.tube("washline", rope, .008, _get("ropehemp", (.23, .17, .095), (.46, .37, .23), (.85, .97), 8, .6))
        cloth = [_get("starwhite", (.56, .55, .50), (.80, .79, .74), (.5, .7), 5, .3), _get("battledress0", (.085, .072, .044), (.215, .185, .120), (.85, .97), 5, .7, 30), _get("longjohns", (.40, .30, .20), (.66, .54, .40), (.85, .97), 5, .5)]
        for i in range(6):
            x, w = 3.12 + .38 * i, (.26, .22, .30)[i % 3]
            z, L = 1.72 - .55 * ((x - 2.9) / 2.5) * (1 - (x - 2.9) / 2.5), (.34, .62, .48)[i % 3]
            c = st.empty("washing", (x, .85, z))
            v = [(-w / 2 + w * a / 6, .02 * math.sin(a * 1.6 + b), -L * b / 8) for b in range(9) for a in range(7)]
            st.mesh_obj("cloth", v, [(b * 7 + a, b * 7 + a + 1, (b + 1) * 7 + a + 1, (b + 1) * 7 + a) for b in range(8) for a in range(6)], cloth[i % 3], True, c)
            if i % 3 == 0:
                for s in (-1, 1):
                    st.box("shirtsleeve", (.13, .015, .10), (s * (w / 2 + .05), 0, -.07), cloth[0], .01, (0, s * .5, 0), c)
            dr.swing(c, ctx, .16, 1.6, i, 0)
        for i, (x, y, yaw) in enumerate(((.15, 3.6, -.4), (3.9, 3.9, .2), (-.6, 7.2, 1.0))):
            dr.swing(_gi((x, y, h(x, y)), yaw, i, 1.05), ctx, .06, 1.0, i, 2)
        # enemy spotter plane
        A = st.empty("spotter", (0, 0, 0))
        A.scale = (.62,) * 3
        grey, pale, dark = _get("planegrey", (.075, .090, .080), (.195, .215, .195), (.4, .6), 3, .3), _get("planebelly", (.26, .34, .40), (.44, .53, .58), (.4, .6), 3, .2), _get("windowdark", (.010, .013, .018), (.030, .038, .050), (.08, .16), 2, .05)
        q = st.lathe("fuselage", [(0, -3.3), (.26, -3.1), (.40, -2.4), (.44, -1.0), (.34, 1.2), (.17, 3.0), (.06, 3.7), (0, 3.75)], grey, 30, A)
        q.rotation_euler = (-math.pi / 2, 0, 0)
        st.box("wing", (10.4, 1.45, .10), (0, -1.1, .62), pale, .04, parent=A)
        st.box("tailplane", (3.0, .75, .06), (0, 3.35, .12), pale, .03, parent=A)
        st.box("fin", (.06, .85, 1.0), (0, 3.4, .55), grey, .03, parent=A)
        st.box("greenhouse", (.62, 1.5, .55), (0, -1.1, .36), dark, .08, parent=A)
        for s in (-1, 1):
            st.tube("strut", [(s * .3, -1.0, -.3), (s * 1.6, -1.05, .15), (s * 2.9, -1.1, .58)], .035, dark, A)
            st.tube("gear", [(s * .25, -1.6, -.3), (s * .6, -1.7, -.9), (s * .8, -1.75, -1.35)], .035, dark, A)
            dr.ball("planewheel", .22, dark, (s * .84, -1.75, -1.45), A, 1, 18).scale = (.45, 1, 1)
        pr = st.lathe("propdisc", [(0, 0), (1.05, 0), (1.05, .01)], dr.glass("propblur", (.55, .60, .65), .25), 40, A)
        pr.location, pr.rotation_euler = (0, -3.38, 0), (math.pi / 2, 0, 0)
        for f in range(0, F + 3, 3):
            t = f / fps
            A.location = (-2.3 + 1.15 * t, 9.5, 7.3 + .10 * math.sin(t * 1.3))
            A.rotation_euler = (.0, -.10 + .05 * math.sin(t * .9), 1.42)
            A.keyframe_insert("location", frame=f)
            A.keyframe_insert("rotation_euler", frame=f)
    _hedgerow(r, h, 24, -16, 20, 90)
    _daylights((1, .74, .50), (-8, 1, 3.6), 3.0)
    st.camera((-.5, -8.2, 2.5), (.45, 1.7, 2.25), ctx.move, ctx.amount, F, 28, (1.7, 2.6, 1.6), 7)
    st.grade((1.0, .78, .62), 12, 70, .24, .5, 1.0, .06)


def decoy_studio(ctx):
    """A barn turned into a secret art studio: soldiers with brushes painting stars on a rubber tank, sketches pinned everywhere, easels, pots of paint, a sewing machine and warm lamps."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(603)
    P = hc._pal()
    st.world_color((.040, .034, .030), .5)
    old = gs._planks("barnwall", (.055, .036, .022), (.185, .125, .080), .30)
    st.box("floor", (18, 18, .1), (0, 3, -.05), _get("barnfloor", (.075, .058, .040), (.200, .160, .115), (.8, .95), 1.6, .6, 20), 0)
    st.box("wall", (18, .2, 11), (0, 6.6, 5.0), old, 0)
    for x in (-3.5, 1.1, 5.6):
        st.box("beam", (.28, .28, 9), (x, 6.3, 4.5), P["wood"], .02)
        for s in (-1, 1):
            st.tube("kneebrace", [(x, 6.2, 4.4), (x + s * .7, 6.2, 5.2), (x + s * 1.4, 6.2, 5.9)], .09, P["wood"])
    st.box("tiebeam", (18, .30, .32), (0, 6.2, 6.0), P["wood"], .02)
    X, Y = 1.85, 3.1
    e, G = _sherman((X, Y, .0), .78, .92)
    dr.swing(G, ctx, .04, 1.2, 0, 0)
    # painters
    white = _get("starwhite", (.56, .55, .50), (.80, .79, .74), (.5, .7), 5, .3)
    for i, (x, y, yaw, arms) in enumerate(((.15, 1.75, 2.45, ((1.45, .35), (.5, 1.5))), (3.55, 1.45, -2.75, ((.5, 1.4), (1.6, .3))), (4.35, 4.0, -1.9, ((1.2, .5), (.5, .9))))):
        g = _gi((x, y, 0), yaw, i, 1.06, arms, False)
        s = -1 if i != 1 else 1
        a = [o for o in g.children if o.name.startswith("shoulder")]
        el = [o for o in a[0 if s < 0 else 1].children if o.name.startswith("elbow")][0]
        st.tube("brush", [(0, 0, -.28), (0, -.05, -.42), (0, -.09, -.56)], .012, P["wood"], el)
        dr.ball("bristle", .024, white, (0, -.10, -.59), el, 1.6, 12)
        dr.swing(a[0 if s < 0 else 1], ctx, .16, 2.0, i, 0)
        dr.swing(g, ctx, .05, .9, i, 2)
    # pots, easel, pinned sketches
    cols = [((.52, .51, .47), (.80, .79, .74)), ((.055, .060, .026), (.165, .172, .088)), ((.36, .030, .022), (.62, .080, .058)), ((.050, .110, .230), (.130, .240, .420)), ((.50, .330, .040), (.84, .60, .130))]
    for i in range(15):
        x, y = r.uniform(-.4, 4.4), r.uniform(-.1, 1.1)
        if i > 9:
            x, y = r.uniform(-2.6, -1.4), r.uniform(1.6, 4)
        R, H = r.uniform(.09, .15), r.uniform(.16, .28)
        st.lathe("paintpot", [(0, 0), (R, 0), (R, H), (R * .92, H), (R * .92, H * .82), (0, H * .82)], P["iron"] if i % 3 else _get("tintray", (.32, .33, .34), (.60, .61, .62), (.25, .45), 4, .2, metallic=.8), 26).location = (x, y, 0)
        st.lathe("paint", [(0, 0), (R * .92, 0)], _get("paint%d" % (i % 5), *cols[i % 5], (.15, .3), 3, .1), 26).location = (x, y, H * .84)
        o = dr.ball("spill", .11, _get("paint%d" % (i % 5), *cols[i % 5], (.15, .3), 3, .1), (x + .2, y - .12, .004), None, .03, 18)
        o.scale = (r.uniform(.6, 1.6), r.uniform(.5, 1.2), .03)
    paper, ink = _get("labelpaper", (.50, .43, .30), (.74, .66, .50), (.8, .95), 5, .2), _get("printink", (.012, .012, .014), (.040, .038, .040), (.7, .9), 5, .1)

    def sketch(q, w, H, k):
        """A pencil drawing on paper: tanks, a tree line, a star, a portrait."""
        st.box("sketch", (w, .008, H), (0, 0, 0), paper, 0, parent=q)
        L = lambda pts, t=.007: st.tube("pencil", [(x * w, -.010, z * H) for x, z in pts], t, ink, q)
        if k % 4 == 0:
            L([(-.40, -.20), (-.36, -.05), (-.20, .06), (.25, .06), (.36, -.05), (.34, -.22), (-.40, -.20)])
            L([(-.12, .06), (-.10, .20), (.12, .20), (.16, .06)])
            L([(-.10, .15), (-.30, .17), (-.45, .18)])
            for i in range(4):
                L([(-.27 + .17 * i + .06 * math.cos(TAU * a / 10), -.24 + .06 * math.sin(TAU * a / 10)) for a in range(11)], .005)
        elif k % 4 == 1:
            for i in range(5):
                x = -.34 + .17 * i
                L([(x - .07, -.25), (x, .22 - .06 * (i % 2)), (x + .07, -.25), (x - .07, -.25)])
        elif k % 4 == 2:
            L([(.34 * (1 if i % 2 == 0 else .4) * math.sin(math.pi * i / 5), .34 * w / H * (1 if i % 2 == 0 else .4) * math.cos(math.pi * i / 5)) for i in range(11)])
        else:
            L([(.17 * math.cos(TAU * a / 16), .10 + .20 * math.sin(TAU * a / 16)) for a in range(17)])
            L([(-.34, -.42), (-.26, -.20), (-.06, -.10), (.06, -.10), (.26, -.20), (.34, -.42)])
            L([(-.22, .16), (0, .36), (.22, .16)])
    for i in range(14):
        x, z = -3.2 + 1.05 * (i % 7) + r.uniform(-.1, .1), 3.55 + 1.05 * (i // 7) + r.uniform(-.1, .1)
        q = st.empty("pinned", (x + 1.2, 6.42, z))
        q.rotation_euler = (0, r.uniform(-.07, .07), 0)
        sketch(q, .84, .76, i + i // 7)
        dr.ball("pin", .022, _get("paint2", *cols[2], (.15, .3), 3, .1), (0, -.02, .34), q, 1, 10)
    E = st.empty("easel", (-1.75, 3.3, 0))
    E.rotation_euler = (0, 0, .45)
    for a, b_ in (((-.42, 0, 0), (-.05, .12, 2.1)), ((.42, 0, 0), (.05, .12, 2.1)), ((0, .7, 0), (0, .14, 2.0))):
        st.tube("easelleg", [a, tuple((p + q) / 2 for p, q in zip(a, b_)), b_], .026, P["wood"], E)
    st.box("easelshelf", (.95, .10, .05), (0, -.02, .82), P["wood"], .01, parent=E)
    q = st.empty("canvas", (0, .02, 1.33), E)
    q.rotation_euler = (-.07, 0, 0)
    sketch(q, 1.05, .92, 0)
    for x, y in ((-.9, 3.8), (3.9, 3.2)):
        dr.hanging_lamp(ctx, (x, y, 4.35), 9.0, x, 130)
    st.light("AREA", (.8, .4, 6.6), (1.7, 3.0, 1.2), 330, (1, .86, .64), 2.6).visible_glossy = False
    st.light("AREA", (-3.4, -4.6, 4.6), (-.2, .2, .8), 190, (1, .90, .76), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -3.4, 5.0), (1.8, 2.0, 1.4), 190, (.78, .86, 1), 2.8).visible_glossy = False
    st.camera((-.5, -8.0, 2.6), (.45, 1.7, 2.25), ctx.move, ctx.amount, F, 28, (1.8, 2.6, 1.5), 6)
    st.grade(bloom=.4, threshold=1.0, exposure=.10)


def decoy_sound(ctx):
    """A moonlit forest road: a half-hidden army truck with a bank of giant horn speakers on its back, pale rings of sound rolling out through the mist, two soldiers at a wire recorder."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(3132)
    st.world_stars(1.7, (.008, .016, .046))
    h = _meadow(ctx, extra=lambda x, y: -.10 * _bump(x, 0, 1.5, 0, 1.8) * (abs(y) < 60))
    _grass(r, h, 360, lambda x, y: abs(x - 1.7) < 1.3)
    bark = _get("nightbark", (.012, .010, .009), (.060, .050, .044), (.85, .97), 3, 1.0, 14)
    leaf = [ce._leafclump("nightleaf%d" % i, *c, 60, .30) for i, c in enumerate((((.010, .018, .010), (.045, .066, .036)), ((.014, .022, .016), (.055, .076, .050))))]
    for i in range(38):
        x, y = r.choice((-1, 1)) * r.uniform(3.4, 11) + 1.6, r.uniform(3.5, 22)
        H, w = r.uniform(7, 11), r.uniform(.12, .26)
        z = h(x, y)
        st.tube("pinetrunk", [(x, y, z - .2), (x + .1, y, z + H * .5), (x + r.uniform(-.3, .3), y, z + H)], w, bark, None, lambda u: 1.2 - .8 * u)
        for q in range(16):
            u = r.uniform(.38, 1.0)
            a, d = r.uniform(0, TAU), (1.1 - u) * 1.9
            dr.copy(leaf[q % 2], (x + d * math.cos(a), y + d * math.sin(a), z + H * u), (r.uniform(0, 6), r.uniform(0, 6), 0), r.uniform(1.1, 2.0))
    X, Y = 1.95, 3.6
    T = wj._truck((X, Y, h(X, Y)), 2.55, .92, False)
    for o in list(T.children):
        if o.name.startswith(("tilt", "flap")):
            dr.hide(o)
    olive, dark, P = _get("lorrypaint", (.090, .078, .042), (.220, .195, .115), (.6, .85), 3, .4), _get("hornthroat", (.006, .006, .007), (.022, .021, .020), (.5, .7), 4, .2), hc._pal()
    B = st.empty("speakers", (0, 2.7, 1.20), T)
    st.box("speakerframe", (2.1, .5, .14), (0, 0, .05), P["iron"], .02, parent=B)
    for z in (.62, 1.52, 2.42):
        for x in (-.52, .52):
            q = st.empty("horn", (x, .05, z), B)
            q.rotation_euler = (-.05, 0, 0)
            o = st.lathe("horn", [(.05, -.75), (.08, -.60), (.13, -.35), (.23, -.10), (.38, .12), (.455, .20), (.465, .23), (.44, .22), (.36, .10), (.21, -.12), (.11, -.36), (.05, -.6)], olive, 44, q)
            o.rotation_euler = (-math.pi / 2, 0, 0)
            o = st.lathe("throat", [(0, -.30), (.13, -.30), (.24, -.06), (.37, .12)], dark, 40, q)
            o.rotation_euler = (-math.pi / 2, 0, 0)
            o = st.lathe("driver", [(0, -1.0), (.15, -1.0), (.17, -.95), (.17, -.72), (.06, -.66)], P["iron"], 26, q)
            o.rotation_euler = (-math.pi / 2, 0, 0)
            for f in range(0, F + 2, 2):
                s = 1 + .018 * abs(math.sin(f / fps * 5 + z))
                q.scale = (s, 1 + (s - 1) * 2, s)
                q.keyframe_insert("scale", frame=f)
    for x in (-1.0, 0, 1.0):
        st.box("frameup", (.07, .10, 2.9), (x, -.25, 1.45), P["iron"], .01, parent=B)
    # rings of sound rolling out from the horns, fading as they grow
    A = st.empty("soundaxis", (0, .55, 1.5), B)
    for i in range(6):
        q = st.empty("wave", (0, 0, 0), A)
        m, n, _ = st.material("soundring%d" % i)
        col = n.add("ShaderNodeEmission", {"Color": (.55, .82, 1, 1), "Strength": 1.0})
        out = next(z for z in m.node_tree.nodes if z.type == "OUTPUT_MATERIAL")
        n.link(n.add("ShaderNodeAddShader", {0: col.outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], out.inputs["Surface"])
        o = st.tube("soundring", [(math.cos(TAU * a / 64), 0, math.sin(TAU * a / 64)) for a in range(65)], .010, m, q)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        for f in range(0, F + 2, 2):
            u = (i / 6 + f / fps * .22) % 1
            q.location = (0, 3.4 * u, 0)
            s = .8 + 2.3 * u
            q.scale = (s, 1, s * .92)
            col.inputs["Strength"].default_value = .62 * math.sin(math.pi * min(1, u * 1.02)) ** 1.5
            q.keyframe_insert("location", frame=f)
            q.keyframe_insert("scale", frame=f)
            col.inputs["Strength"].keyframe_insert("default_value", frame=f)
    # wire recorder on crates with two men
    CX, CY = 3.55, 1.25
    z = h(CX, CY)
    st.box("crate", (.95, .60, .62), (CX, CY, z + .31), P["wood"], .02)
    st.box("recorder", (.72, .46, .24), (CX, CY, z + .75), olive, .03)
    for x in (-.17, .17):
        w = st.lathe("reel", [(0, 0), (.13, 0), (.13, .02), (.05, .03), (.05, .06), (.13, .07), (.13, .09), (0, .09)], P["brass"], 32)
        w.location = (CX + x, CY - .02, z + .88)
        for i in range(3):
            st.box("reelmark", (.10, .02, .004), (.07 * math.cos(TAU * i / 3), .07 * math.sin(TAU * i / 3), .092), P["dark"], 0, (0, 0, TAU * i / 3), w)
        for f in (0, F):
            w.rotation_euler = (0, 0, f / fps * 2.2)
            w.keyframe_insert("rotation_euler", frame=f)
    st.box("vumeter", (.26, .02, .12), (CX, CY - .24, z + .77), st.glow("meterlit", (1, .74, .36), 3), .01)
    q = st.light("POINT", (CX, CY - .5, z + 1.05), (0, 0, 0), 16, (1, .70, .36), .1)
    q.visible_camera = q.visible_glossy = False
    st.tube("cable", [(CX + .3, CY + .25, z + .7), (CX + .5, CY + .8, z + .05), (3.3, 2.6, h(3.3, 2.6) + .04), (2.6, 3.0, .7)], .020, dark)
    for i, (x, y, yaw, arms) in enumerate(((4.15, 1.75, -.55, ((.9, 1.0), (.9, 1.0))), (3.05, 2.05, .35, ((.5, 1.0), (1.5, 1.95))))):
        dr.swing(_gi((x, y, h(x, y)), yaw, i, 1.06, arms), ctx, .06, .8, i, 2)
    ce._steam(ctx, [(-1.8, 5.5, .2, 1.6), (4.8, 7.5, .2, 1.8), (1.4, 9.5, .2, 2.2)], 9, .06, (.42, .50, .66), 1.0, 5.0, 3, .7, "roadmist")
    st.light("SUN", (-6, 2, 9), (1, 5, 1), .75, (.56, .72, 1), .05)
    st.light("AREA", (-3.4, -4.8, 4.6), (.0, .2, .8), 150, (.92, .92, 1), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -3.0, 5.2), (1.8, 2.6, 1.8), 270, (.54, .70, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.3), (.45, 1.7, 2.45), ctx.move, ctx.amount, F, 28, (1.8, 2.8, 2.0), 7)
    st.grade((.050, .075, .150), 12, 50, .32, .7, 1.0, .14)


def decoy_rhine(ctx):
    """The Rhine at dawn in 1945: a pontoon bridge over a broad misty river, real trucks and soldiers streaming across almost unopposed, landing boats, bare trees and a church spire on the far bank."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(24)
    sky._daysky((.120, .185, .310), (1.0, .72, .52), .95, .8)
    bank = lambda x, y: -.95 * st.smooth((y - 1.6 - .25 * math.sin(x)) / 1.8) + 1.6 * st.smooth((y - 24) / 4)
    h = _meadow(ctx, extra=bank, center=(0, 20))
    _grass(r, h, 300, lambda x, y: y > 2.4 or abs(x - 1.6) < 1.0)
    WZ = -.42
    st.mesh_obj("rhine", [(-60, 1.6, WZ), (60, 1.6, WZ), (60, 27, WZ), (-60, 27, WZ)], [(0, 1, 2, 3)], fa._watermat(ctx, "rhinewater", .25, .95, (.42, .46, .50), (.20, .24, .27), (2.2, 1.0), .0), False)
    P, steel = hc._pal(), _get("m1steel", (.040, .046, .022), (.120, .130, .070), (.6, .85), 5, .5, 30)
    X = lambda y: 1.55 + .10 * (y - 2)
    for i in range(20):                                       # pontoon boats carrying the roadway
        y = 3.0 + 1.25 * i
        q = st.lathe("pontoon", [(0, -1.9), (.18, -1.8), (.34, -1.3), (.38, 0), (.34, 1.3), (.18, 1.8), (0, 1.9)], steel, 24)
        q.location, q.rotation_euler = (X(y), y, WZ + .10), (0, math.pi / 2, .1)
    for i in range(105):
        y = 1.2 + .24 * i
        st.box("bridgeplank", (2.1, .20, .07), (X(y), y, .16), P["wood"], .01, (0, 0, .1 + r.uniform(-.02, .02)))
    for s in (-1, 1):
        st.tube("bridgerail", [(X(y) + s * .98, y, .26) for y in (1.1, 9, 18, 26.4)], .06, steel)
        for i in range(12):
            y = 1.5 + 2.2 * i
            st.tube("railpost", [(X(y) + s * 1.02, y, .2), (X(y) + s * 1.02, y, .5), (X(y) + s * 1.02, y, .85)], .025, steel)
        st.tube("handrope", [(X(y) + s * 1.02, y, .82 - .10 * (i % 2)) for i, y in enumerate([1.5 + 1.1 * k for k in range(23)])], .014, _get("ropehemp", (.23, .17, .095), (.46, .37, .23), (.85, .97), 8, .6))
    for i, y0 in enumerate((6.2, 12.6, 19.2)):                # lorries rolling over
        T = wj._truck((X(y0), y0, .20), math.pi - .1, .74, False)
        for f in (0, F):
            y = y0 + .30 * f / fps
            T.location = (X(y), y, .20)
            T.keyframe_insert("location", frame=f)
    for i in range(12):                                       # a file of men
        y0 = 2.0 + .95 * i if i < 3 else 8.6 + .85 * (i - 3)
        g = _gi((X(y0) + (.55 if i % 2 else -.55), y0, .20), math.pi - .1, i, .98, ((.5, .5), (-.1, .4)))
        for f in range(0, F + 3, 3):
            t = f / fps
            y = y0 + .30 * t
            g.location = (X(y) + (.55 if i % 2 else -.55), y, .20 + .03 * abs(math.sin(t * 3.2 + i)))
            g.keyframe_insert("location", frame=f)
    for i, (x, y) in enumerate(((-3.2, 8.5), (6.4, 11), (-4.6, 14.5), (8.4, 17))):   # landing boats
        b = st.empty("assaultboat", (x, y, WZ + .1))
        b.rotation_euler = (0, 0, -.1)
        _solid("boathull", [(-1.7, .0), (-1.9, .62), (1.9, .85), (1.5, .0)], 1.5, steel, b, .05)
        for q in range(4):
            g = _gi((-.35 if q % 2 else .35, -1.0 + .65 * q, .30), math.pi, q, .85)
            g.parent = b
        for f in range(0, F + 6, 6):
            t = f / fps
            b.location = (x, y + .35 * t, WZ + .1 + .03 * math.sin(t * 1.6 + i))
            b.keyframe_insert("location", frame=f)
    for i in range(26):
        x = -22 + 1.9 * i + r.uniform(-.5, .5)
        if i % 3 == 0:
            ce._tree(r, (x, 29 + r.uniform(0, 5), h(x, 30) - .2), r.uniform(1.4, 2.0), None, i % 6)
    e = st.empty("church", (-3.4, 33, h(-3.4, 33)))
    stone, slate = _get("farmstone", (.23, .19, .135), (.48, .41, .31), (.85, .97), 2.4, .8, 12), _get("rooftile", (.045, .048, .055), (.150, .155, .170), (.5, .8), 5, .5)
    st.box("tower", (2.4, 2.4, 7), (0, 0, 3.5), stone, .03, parent=e)
    st.lathe("spire", [(1.75, 0), (0, 5.4)], slate, 4, e).location = (0, 0, 7)
    _solid("nave", [(-2, 0), (-2, 3.6), (0, 5.6), (2, 3.6), (2, 0)], 7, stone, e, .03).location = (4.4, 0, 0)
    for x, y in ((3.2, 32), (7.5, 34), (-9, 33)):
        _farm(h, x + 2, y, .1, 1.2)
    ce._steam(ctx, [(-5, 13, WZ, 2.4), (4.5, 15, WZ, 2.6), (-2, 20, WZ, 3.0), (8, 22, WZ, 3.0)], 9, .05, (1.0, .84, .72), .6, 6.0, 8, .8, "rivermist")
    _daylights((1, .74, .50), (-9, 6, 4.0), 2.8)
    st.camera((-.5, -8.2, 3.0), (.45, 1.8, 2.15), ctx.move, ctx.amount, F, 28, (1.7, 5.0, 1.4), 8)
    st.grade((1.0, .80, .68), 16, 80, .30, .5, 1.0, .06)


def _ghostbadge(parent, R):
    """The unit's own joke patch: a white ghost throwing a bolt of lightning on midnight blue."""
    blue, white, gold = _get("patchblue", (.012, .022, .070), (.040, .062, .150), (.85, .97), 6, .5), _get("patchwhite", (.60, .60, .58), (.86, .86, .84), (.8, .95), 8, .5), _get("patchgold", (.52, .33, .05), (.86, .60, .14), (.5, .75), 8, .5)
    q = st.lathe("patch", [(0, .02), (R, .02), (R * 1.0, 0), (0, 0)], blue, 60, parent)
    q.rotation_euler = (math.pi / 2, 0, 0)
    st.tube("patchrim", [(R * math.cos(TAU * i / 60), -.02, R * math.sin(TAU * i / 60)) for i in range(61)], .022 * R / .5, gold, parent)
    pts = [(-.30, -.62), (-.22, -.50), (-.10, -.66), (.03, -.50), (.15, -.66), (.26, -.48), (.34, -.55), (.30, .05), (.34, .30), (.20, .56), (.02, .66), (-.18, .56), (-.30, .30), (-.28, 0)]
    st.mesh_obj("patchghost", [(0, -.030, .05)] + [(x * R, -.030, z * R) for x, z in pts], [(0, 1 + i, 1 + (i + 1) % len(pts)) for i in range(len(pts))], white, False, parent)
    dark = _get("printink", (.012, .012, .014), (.040, .038, .040), (.7, .9), 5, .1)
    for x in (-.10, .12):
        dr.ball("patcheye", .055 * R, dark, (x * R, -.034, .32 * R), parent, 1.4, 14).scale = (1, .15, 1.5)
    b = [(.20, .10), (.78, .34), (.56, .10), (.86, .02), (.30, -.36), (.52, -.04), (.26, -.02)]
    st.mesh_obj("patchbolt", [(x * R, -.036, z * R) for x, z in b], [tuple(range(len(b)))], gold, False, parent)


def decoy_medal(ctx):
    """A quiet museum hall: a big gold medal with a rubber tank and stars on it turns slowly in a glass case, the unit's ghost badge on the wall, an old helmet, brushes and a folded flag, and visitors looking."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2022)
    P = hc._pal()
    st.world_color((.030, .034, .046), .5)
    st.box("floor", (18, 18, .1), (0, 3, -.05), _get("museumfloor", (.050, .048, .046), (.130, .125, .120), (.12, .24), 1.2, .1), 0)
    wall = _get("museumwall", (.030, .044, .072), (.072, .098, .145), (.8, .95), 1.6, .15)
    st.box("wall", (18, .2, 11), (0, 6.6, 5.4), wall, 0)
    st.box("skirting", (18, .1, .3), (0, 6.45, .15), P["dark"], .01)
    X, Y = 1.65, 2.6
    marble = _get("marblewarm", (.46, .38, .28), (.80, .70, .55), (.5, .8), 1.4, .35, 16)
    st.box("pedestal", (1.7, 1.5, 1.15), (X, Y, .58), marble, .03)
    st.box("pedestaltop", (1.9, 1.7, .10), (X, Y, 1.20), P["dark"], .02)
    velvet = _get("velvetred", (.090, .006, .010), (.260, .022, .032), (.85, .98), 4, .4)
    dr.ball("cushion", .55, velvet, (X, Y, 1.27), None, .20, 34)
    gold = _get("medalgold", (.62, .38, .075), (.98, .72, .26), (.26, .42), 3, .25, metallic=.55)
    M = st.empty("medal", (X, Y, 2.35))
    R = .82
    o = st.lathe("medaldisc", [(0, .035), (R * .90, .035), (R * .93, .07), (R, .07), (R, -.07), (R * .93, -.07), (R * .90, -.035), (0, -.035)], gold, 90, M)
    o.rotation_euler = (math.pi / 2, 0, 0)
    for side in (0, 1):
        q = st.empty("relief", (0, 0, 0), M)
        q.rotation_euler = (0, 0, math.pi * side)
        t = st.empty("relieftank", (.0, -.055, -.30), q)
        t.scale = (1, .10, 1)
        e, _ = _sherman((0, 0, 0), 0, .245)
        e.parent, e.rotation_euler = t, (0, 0, -1.40)
        for o in [z for z in e.children_recursive if z.type in ("MESH", "CURVE")]:
            o.data = o.data.copy()
            o.data.materials.clear()
            o.data.materials.append(gold)
        for i in range(9):
            a = math.pi * (.14 + .72 * i / 8)
            _star(q, (R * .79 * math.cos(a), -.045, R * .79 * math.sin(a)), (0, 0, 0), .055, gold)
        wow._text("GHOST ARMY", .115, gold, (0, -.045, -.52), parent=q, extrude=.012)
    for f in range(0, F + 3, 3):
        M.rotation_euler = (0, 0, .42 * math.sin(f / fps * .55 - .5))
        M.keyframe_insert("rotation_euler", frame=f)
    st.tube("stand", [(X, Y + .02, 1.30), (X, Y + .02, 1.40), (X, Y + .02, 1.52)], .05, gold)
    glass = dr.glass("caseglass", (.72, .86, 1), .28)
    st.box("caseglass", (1.8, 1.6, 2.15), (X, Y, 2.32), glass, 0)
    for x in (-.9, .9):
        for y in (-.8, .8):
            st.box("caseedge", (.035, .035, 2.15), (X + x, Y + y, 2.32), P["brass"], 0)
    for z in (1.26, 3.40):
        for y in (-.8, .8):
            st.box("caseedge", (1.84, .035, .035), (X, Y + y, z), P["brass"], 0)
        for x in (-.9, .9):
            st.box("caseedge", (.035, 1.6, .035), (X + x, Y, z), P["brass"], 0)
    B = st.empty("badge", (-1.45, 6.40, 4.35))
    _ghostbadge(B, 1.15)
    st.box("photoframe", (2.5, .10, 1.9), (3.75, 6.42, 4.4), P["wood"], .02)
    st.box("photomat", (2.3, .02, 1.7), (3.75, 6.36, 4.4), _get("photosepia", (.24, .19, .125), (.44, .36, .25), (.7, .85), 2, .1), 0)
    ps = st.empty("oldphoto", (3.75, 6.33, 3.80))
    ps.scale = (1, .04, 1)
    e, _ = _sherman((0, 0, 0), 0, .30)
    e.parent, e.rotation_euler = ps, (0, 0, -1.25)
    e.location.z = .36
    for i in range(4):
        g = _gi((-.62 + .42 * i, -.3, -.02), .2, i, .30, ((3.0, .1), (3.0, .1)))
        g.parent = ps
    # visitors: an old soldier in a cap, and a child
    for i, (x, y, k, hat) in enumerate(((3.55, 1.85, 1.06, True), (4.15, 2.15, .66, False), (-.35, 4.4, 1.0, False))):
        g = hc._suit((x, y, 0), 0, i, k, ((.3, .4), (.5, 1.2)), False)
        g.rotation_euler.z = math.atan2(X - x, -(Y - y))
        if hat:
            dr.ball("greyhair", .134, _get("greybeard", (.30, .29, .27), (.62, .60, .56), (.8, .95), 9, .8), (0, .018, 1.735), g, .9, 20)
            dr.ball("vetcap", .140, _get("patchblue", (.012, .022, .070), (.040, .062, .150), (.85, .97), 6, .5), (0, .0, 1.80), g, .62, 22)
            st.box("peak", (.20, .15, .02), (0, -.17, 1.785), bpy.data.materials["patchblue"], .01, (.15, 0, 0), g)
        dr.swing(g, ctx, .05, .7, i, 2)
    for tgt, p, w in (((X, Y, 2.3), 420, 1.0), ((-1.45, 6.4, 4.35), 200, .8), ((3.75, 6.4, 4.4), 150, .8)):
        q = st.light("AREA", (tgt[0] - .5, tgt[1] - 2.8, 7.2), tgt, p, (1, .88, .68), w)
        q.visible_camera = q.visible_glossy = False
    st.light("AREA", (X - 1.6, Y - 3.0, 2.8), (X, Y, 2.35), 60, (1, .92, .78), 1.6).visible_camera = False
    st.light("AREA", (-3.4, -4.6, 4.6), (-.2, .2, .8), 190, (1, .92, .82), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -3.4, 5.0), (1.8, 2.0, 1.4), 170, (.66, .78, 1), 2.8).visible_glossy = False
    st.camera((-.5, -8.0, 2.4), (.40, 1.7, 2.35), ctx.move, ctx.amount, F, 29, (X, Y - .3, 2.2), 6)
    st.grade(bloom=.5, threshold=1.0, exposure=.10)


ALL = (decoy_lift, decoy_field, decoy_studio, decoy_sound, decoy_rhine, decoy_medal)
DAY = ((1, .95, .88), (.84, .92, 1), .95)
_S = dict(at=(-1.15, -2.4, None), scale=.80, yaw=28, outfit="none", calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY)
SETS = {
    "decoy_lift": dict(_S, hero=(1.8, 3.0, 2.4), look=(1.8, 3.0, 2.8), act="amazed", cam=((-.5, -8.2, 2.1), (.45, 1.7, 2.30), 28)),
    "decoy_field": dict(_S, hero=(1.7, 2.6, 1.6), look=(1.7, 2.6, 2.0), act="amazed", cam=((-.5, -8.2, 2.5), (.45, 1.7, 2.25), 28), light=((1, .88, .74), (.84, .84, 1), .95)),
    "decoy_studio": dict(_S, hero=(1.8, 2.6, 1.6), look=(1.8, 2.6, 2.0), act="point", cam=((-.5, -8.0, 2.6), (.45, 1.7, 2.25), 28), at=(-1.15, -2.3, 0), front=dict(at=(-.85, -2.9, 0), yaw=0), light=((1, .90, .76), (.78, .86, 1), .9)),
    "decoy_sound": dict(_S, hero=(1.8, 2.8, 2.2), look=(1.6, 2.4, 2.6), act="brace", cam=((-.5, -8.2, 2.3), (.45, 1.7, 2.45), 28), light=((.92, .92, 1), (.54, .70, 1), .9)),
    "decoy_rhine": dict(_S, hero=(1.7, 5.0, 1.4), look=(1.7, 6.0, 1.6), act="point", cam=((-.5, -8.2, 3.0), (.45, 1.8, 2.15), 28), light=((1, .88, .74), (.84, .84, 1), .95)),
    "decoy_medal": dict(_S, hero=(1.65, 2.6, 2.3), look=(1.65, 2.6, 2.6), act="amazed", cam=((-.5, -8.0, 2.4), (.40, 1.7, 2.35), 29), at=(-1.15, -2.3, 0), front=dict(at=(-.85, -2.9, 0), yaw=0), light=((1, .92, .82), (.66, .78, 1), .9)),
}
