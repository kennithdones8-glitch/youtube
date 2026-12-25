"""The lights of Hessdalen. A snowbound Norwegian valley where glowing balls drift through the dark, a farm with one hanging over the barn, the watching station, its radar, the valley as a giant battery, and electrified dust from the inside."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_centralia as ce
import scenes_falls as fa
import scenes_ghost as gs
import scenes_sky as sky
import scenes_sun as sun
import scenes_togo as tg
import scenes_wow as wow
import studio as st

TAU = math.tau
_get, _bump = fa._get, fa._bump


def _halo(name, col, power, soft=2.2):
    """Air lit up round a glowing ball: clear at the edge, bright toward the middle."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = st.Nodes(m.node_tree)
    lw = n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    k = n.math("POWER", n.math("SUBTRACT", 1.0, lw), soft)
    em = n.add("ShaderNodeEmission", {"Color": (*col, 1), "Strength": n.math("MULTIPLY", k, power)})
    out = next(q for q in m.node_tree.nodes if q.type == "OUTPUT_MATERIAL")
    n.link(n.add("ShaderNodeAddShader", {0: em.outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], out.inputs["Surface"])
    return m


COL = {"white": (.86, .93, 1), "gold": (1, .72, .28), "red": (1, .22, .10), "green": (.30, 1, .48)}


def _orb(ctx, path, size, kind="white", power=160, seed=0, light=True):
    """A living ball of light. path(t) -> (x, y, z). It breathes slowly; it never flashes."""
    e = st.empty("orb", path(0))
    c = COL[kind]
    dr.ball("orbcore", size, st.glow("orbcore" + kind, tuple(.35 + .65 * q for q in c), 16), (0, 0, 0), e, 1, 24)
    for k, p in ((2.4, .85), (5.0, .20)):
        o = dr.ball("orbair", size * k, _halo("orbair%s%d" % (kind, k * 10), c, p, 2.6 if k < 3 else 4.5), (0, 0, 0), e, 1, 40)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    q = None
    if light:
        q = st.light("POINT", (0, 0, 0), (0, 0, 0), power, c, size)
        q.parent, q.visible_camera, q.visible_glossy = e, False, False
    for f in range(0, ctx.frames + 3, 3):
        t = f / ctx.fps
        e.location = path(t)
        s = 1 + .07 * math.sin(t * 1.7 + seed) + .04 * math.sin(t * 2.9 + seed * 2)
        e.scale = (s,) * 3
        e.keyframe_insert("location", frame=f)
        e.keyframe_insert("scale", frame=f)
    return e


def _fir(kinds, r, x, y, z, k):
    """One snow-laden fir, copied from a few shared shapes."""
    e = kinds[r.randrange(len(kinds))]
    g = st.empty("fir", (x, y, z))
    g.scale, g.rotation_euler = (k, k, k * r.uniform(.9, 1.2)), (0, 0, r.uniform(0, 6))
    for o in e:
        dr.copy(o, (0, 0, 0), (0, 0, 0), 1, g)


def _firs(n=3):
    """Shapes for _fir: drooping branches all the way round, dark below, white on top."""
    out = []
    green, snow, bark = _get("firgreen", (.006, .018, .012), (.026, .060, .036), (.8, .95), 5, .8, 26), ce._snowmat(), _get("firbark", (.030, .021, .015), (.110, .080, .058), (.85, .97), 3, .8, 14)
    for k in range(n):
        r = random.Random(40 + k)
        gv, gf, sv, sf = [], [], [], []
        for t in range(13):
            u = t / 12
            z, R = .28 + 2.45 * u, .82 * (1 - u) ** .85 + .06
            m = max(5, int(13 - 7 * u))
            for i in range(m):
                a = TAU * (i + .5 * (t % 2)) / m + r.uniform(-.12, .12)
                L = R * r.uniform(.82, 1.12)
                c, s = math.cos(a), math.sin(a)
                w = .13 * L + .05
                dz = -.34 * L
                P = [(.02 * c, .02 * s, z + .10), (.5 * L * c - w * s, .5 * L * s + w * c, z + .02 + dz * .35), (L * c, L * s, z + dz), (.5 * L * c + w * s, .5 * L * s - w * c, z + .02 + dz * .35), (.45 * L * c, .45 * L * s, z + .11 + dz * .25)]
                b = len(gv)
                gv += P
                gf += [(b, b + 1, b + 4), (b + 1, b + 2, b + 4), (b + 2, b + 3, b + 4), (b + 3, b, b + 4), (b, b + 3, b + 2, b + 1)]
                if r.random() < .88:
                    b = len(sv)
                    sv += [(x * (.97 if j != 2 else .93), y * (.97 if j != 2 else .93), q + (.035 if j != 4 else .055)) for j, (x, y, q) in enumerate(P)]
                    sf += [(b, b + 1, b + 4), (b + 1, b + 2, b + 4), (b + 2, b + 3, b + 4), (b + 3, b, b + 4)]
        T = st.tube("firtrunk", [(0, 0, -.2), (0, 0, 1.2), (0, 0, 2.7)], .055, bark, None, lambda u: 1.4 - 1.1 * u)
        out.append([dr.hide(T), dr.hide(st.mesh_obj("firgreen", gv, gf, green, False)), dr.hide(st.mesh_obj("firsnow", sv, sf, snow, True))])
    return out


def _valleyland(ctx, r, near=lambda x, y: 0, river=True):
    """The long valley: snow slopes either side, dark forest on them, a frozen river, round mountains at the end. Returns the height."""
    ce._snowmat()
    mid = lambda y: 1.4 + .9 * math.sin(y * .10)
    def h(x, y):
        d = abs(x - mid(y))
        w = 4.2 + .06 * y
        z = 7.0 * st.smooth((d - w) / 17) * st.smooth((y - 1) / 14) + .30 * st.fbm(x, y, 5.5, 5, 6) * st.smooth((y - 3) / 5) + .10 * st.fbm(x, y, 1.6, 5, 3)
        z += 8.5 * st.smooth((y - 58) / 30) * (.75 + .45 * st.fbm(x, 0, 16, 4, 9))
        if river:
            z -= .50 * st.smooth(1 - abs(x - mid(y)) / 1.3) * st.smooth((y - 5) / 3)
        return z * (1 - _bump(x, y, -1.1, -2.5, 1.5)) + near(x, y)
    st.terrain("valleysnow", 130, 460, h, ce._snowmat(), (2, 58))
    if river:
        st.mesh_obj("river", [(mid(5 + i * 1.5) + s * min(1.0, .12 * i), 5 + i * 1.5, h(mid(5 + i * 1.5), 5 + i * 1.5) + .12) for i in range(36) for s in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(35)], _get("nightriver", (.008, .016, .030), (.050, .085, .130), (.05, .16), 1.2, .1), True)
    return h, mid


def _forest(r, h, mid, n=230, clear=5.4):
    kinds = _firs()
    for i in range(n):
        y = r.uniform(7, 58) if i > 10 else r.uniform(4.5, 8)
        d = r.uniform(clear + .06 * y, 11 + .28 * y)
        x = mid(y) + r.choice((-1, 1)) * d
        _fir(kinds, r, x, y, h(x, y) - .1, r.uniform(.75, 1.25))


def _farmhouse(r, x, y, z, yaw, k=1.0, red=True, lit=True):
    """A small Norwegian farm building: boarded walls, white corners, deep snow on the roof."""
    e = st.empty("farm", (x, y, z))
    e.rotation_euler, e.scale = (0, 0, yaw), (k,) * 3
    wall = _get("falured", (.095, .018, .012), (.250, .060, .040), (.8, .95), 3, .5, 30) if red else _get("farmwhite", (.36, .36, .34), (.62, .62, .59), (.7, .9), 3, .4, 30)
    trim, dark = _get("trimwhite", (.36, .34, .30), (.62, .60, .54), (.5, .7), 3, .2), _get("windowdark", (.010, .013, .018), (.030, .038, .050), (.08, .16), 2, .05)
    W, D, H = 2.6, 1.7, 1.35
    st.box("walls", (W, D, H), (0, 0, H / 2), wall, .01, parent=e)
    for i in range(15):
        st.box("board", (.035, .03, H), (-W / 2 + .09 + i * .173, -D / 2 - .01, H / 2), wall, 0, parent=e)
    st.mesh_obj("gable", [(s * W / 2, y_, z_) for s in (-1, 1) for y_, z_ in ((-D / 2, H), (D / 2, H), (0, H + .85))], [(0, 1, 2), (3, 5, 4)], wall, False, e)
    a = math.atan2(.85, D / 2)
    for s in (-1, 1):
        L = math.hypot(.85, D / 2) + .22
        st.box("roof", (W + .34, L, .07), (0, s * (D / 4 + .05), H + .40), dark, .01, (-s * a, 0, 0), e)
        st.box("roofsnow", (W + .32, L * .98, .19), (0, s * (D / 4 + .04), H + .53), ce._snowmat(), .08, (-s * a, 0, 0), e)
    for sx in (-1, 1):
        for sy in (-1, 1):
            st.box("corner", (.09, .09, H), (sx * W / 2, sy * D / 2, H / 2), trim, .005, parent=e)
    glowm = st.glow("farmlit", (1, .62, .26), 3.4)
    for x_ in (-.78, .78):
        st.box("pane", (.46, .03, .56), (x_, -D / 2 - .02, .80), glowm if lit else dark, 0, parent=e)
        for bx, bz, sx, sz in ((0, .31, .62, .07), (0, -.31, .64, .08), (-.27, 0, .07, .62), (.27, 0, .07, .62), (0, 0, .03, .56), (0, 0, .46, .03)):
            st.box("sash", (sx, .05, sz), (x_ + bx, -D / 2 - .04, .80 + bz), trim, 0, parent=e)
    st.box("door", (.50, .04, .95), (0, -D / 2 - .03, .49), _get("doorgreen", (.018, .060, .046), (.055, .130, .100), (.4, .6), 3, .3), .01, parent=e)
    st.box("doorframe", (.62, .05, .07), (0, -D / 2 - .04, 1.0), trim, 0, parent=e)
    st.box("chimney", (.30, .30, .75), (.65, .12, H + .98), _get("chimneystone", (.10, .095, .09), (.27, .26, .25), (.85, .97), 5, .7, 14), .02, parent=e)
    st.box("chimneysnow", (.34, .34, .10), (.65, .12, H + 1.40), ce._snowmat(), .04, parent=e)
    return e


def _parka(loc, yaw, i, k=1.0, arms=((.4, .6), (.4, .6))):
    """Someone wrapped up for minus twenty."""
    M = sun._folk()
    cols = (((.32, .050, .030), (.56, .125, .085)), ((.020, .060, .130), (.065, .150, .270)), ((.34, .20, .030), (.60, .40, .090)), ((.050, .085, .060), (.140, .205, .145)))
    c, p = _get("parka%d" % (i % 4), *cols[i % 4], (.6, .85), 4, .5, 14), _get("snowpants", (.016, .018, .024), (.055, .060, .075), (.7, .9), 4, .4)
    g, hh = sun._man(loc, yaw, c, p, M["skin"], M["hat"], k, arms)
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    st.lathe("padding", [(.14, 1.50), (.27, 1.40), (.30, 1.18), (.29, .92), (.31, .74), (.27, .70), (0, .72)], c, 30, g)
    st.lathe("hoodfur", [(.115, -.05), (.175, 0), (.115, .05)], _get("hoodfur", (.20, .150, .095), (.46, .37, .26), (.9, .98), 9, 1.0, 40), 26, g).location = (0, 0, 1.50)
    dr.ball("knit", .152, _get("parka%d" % ((i + 1) % 4), *cols[(i + 1) % 4], (.6, .85), 4, .5, 14), (0, .012, 1.80), g, .85, 24)
    return g


def _nightlights(moon=1.0):
    st.light("SUN", (-6, -3, 7), (1, 5, 1), .50 * moon, (.52, .68, 1), .06)
    st.light("AREA", (-3.4, -4.8, 4.8), (-.4, -.6, .6), 140, (.92, .92, 1), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (1.4, 1.4, .8), 130, (.44, .62, 1), 3).visible_glossy = False


def _flakes(ctx, r, n=90):
    flake = dr.hide(dr.ball("flake", 1, st.glow("flakeglow", (.86, .92, 1), .9), (0, 0, 0), None, 1, 8))
    for i in range(n):
        x, y, ph, sp = r.uniform(-5, 7), r.uniform(-3, 9), r.random(), r.uniform(.07, .12)
        o = dr.copy(flake, (0, 0, 0), (0, 0, 0), r.uniform(.009, .018))
        o.visible_shadow = False
        for f in range(0, ctx.frames + 3, 3):
            u = (f / ctx.fps * sp + ph) % 1
            o.location = (x + .3 * math.sin(u * 8 + i), y, 6.8 - 6.7 * u)
            o.keyframe_insert("location", frame=f)


def hess_valley(ctx):
    """The snowbound valley at night, farms glowing on its floor. show=one: a single great white light drifts silently between the hills. show=many: white, gold and red ones, some in a pyramid that bobs up and down. show=day: a pale winter afternoon and still, one light."""
    F, r = ctx.frames, random.Random(1981)
    show = ctx.p.get("show", "one")
    if show == "day":
        sky._daysky((.100, .190, .380), (.98, .76, .66), .85, .6)
    else:
        st.world_stars(1.8, (.006, .014, .046))
    h, mid = _valleyland(ctx, r)
    _forest(r, h, mid)
    for i, (x, y, yaw, k, red) in enumerate(((3.9, 9.5, -.35, 1.0, True), (-1.9, 12.5, .4, .95, True), (4.6, 16, -.5, .95, False), (-1.6, 21, .3, 1.0, True), (4.6, 28, -.3, 1.1, True), (-1.0, 36, .2, 1.2, False))):
        _farmhouse(r, x, y, h(x, y) - .05, yaw, k, red, i % 5 != 4)
        ce._steam(ctx, [(x + .6 * k, y, h(x, y) + 2.7 * k, .5)], 6, .07, (.50, .54, .62), 1.2, 4.0, i + 3, .5, "hearthsmoke%d" % i)
    if show == "many":
        for i, (x, y, z, s, k, p) in enumerate(((1.6, 17, 6.6, .20, "white", 900), (.4, 17, 5.0, .15, "gold", 420), (2.8, 17, 5.0, .15, "gold", 420), (-.9, 17, 3.6, .11, "red", 200), (1.5, 16.6, 3.7, .11, "white", 260), (4.0, 17, 3.6, .11, "red", 200), (-3.8, 26, 8.4, .20, "white", 700), (7.0, 30, 9.6, .22, "gold", 600), (3.4, 46, 8.0, .28, "red", 600))):
            _orb(ctx, (lambda t, x=x, y=y, z=z, i=i: (x + (.10 if i < 6 else .5) * math.sin(t * .6 + (0 if i < 6 else i)), y, z + (.45 * math.sin(t * 1.5) if i < 6 else .3 * math.sin(t * .7 + i)))), s, k, p, i)
    else:
        _orb(ctx, lambda t: (.5 + .40 * t, 13.5 - .10 * t, 3.05 + .30 * math.sin(t * .8)), .27, "white" if show == "one" else "gold", 1500 if show == "one" else 700, 1)
    if show != "day":
        _nightlights()
        _flakes(ctx, r)
    else:
        st.light("SUN", (7, 9, 3.4), (0, 4, 0), 2.6, (1, .74, .56), .04)
        st.light("AREA", (-3.4, -4.8, 4.8), (.2, .2, .8), 260, (1, .92, .84), 2.6).visible_glossy = False
        st.light("AREA", (4.8, -4.4, 5.0), (1.5, 1.2, 1), 220, (.60, .76, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.7), (.45, 1.9, 3.05), ctx.move, ctx.amount, F, 27, (1.4, 12, 3.0), 8)
    st.grade((.050, .075, .155) if show != "day" else (.86, .76, .74), 22, 150, .30 if show != "day" else .34, .8, 1.0, .10)


def hess_farm(ctx):
    """Close by a red farm at night: a golden ball of light hangs over the barn roof, painting the snow, while the family and their dog stand in the yard looking up. A sledge, a wood pile, footprints."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(12)
    st.world_stars(1.7, (.006, .014, .046))
    path = lambda x, y: .16 * st.smooth(1 - abs(x - 1.6 - .5 * math.sin(y)) / .8) * st.smooth((y + 1) / 1) * st.smooth((7 - y) / 1)
    h = lambda x, y: (.12 * st.fbm(x, y, 1.8, 5, 3) + .07 * st.fbm(x, y, .5, 4, 6) + 5.5 * st.smooth((y - 13) / 16) + .5 * st.fbm(x, y, 5, 4, 2) * st.smooth((y - 8) / 6)) * (1 - _bump(x, y, -1.1, -2.5, 1.5)) - path(x, y)
    st.terrain("yard", 56, 460, h, ce._snowmat(), (0, 18))
    _farmhouse(r, -1.7, 7.4, h(-1.7, 7.4) - .05, .30, 1.25, True, True)
    _farmhouse(r, 3.3, 6.6, h(3.3, 6.6) - .05, -.30, 1.42, True, False)
    kinds = _firs()
    for i in range(70):
        x, y = r.uniform(-14, 17), r.uniform(10.5, 26)
        _fir(kinds, r, x, y, h(x, y) - .1, r.uniform(1.0, 1.7))
    _orb(ctx, lambda t: (2.55 + .30 * math.sin(t * .5), 5.2, 4.55 + .22 * math.sin(t * .9)), .36, "gold", 620, 2)
    # wood pile, sledge, fence
    bark, cut = _get("firbark", (.030, .021, .015), (.110, .080, .058), (.85, .97), 3, .8, 14), _get("cutwood", (.30, .19, .095), (.60, .43, .25), (.8, .95), 6, .4)
    for j in range(5):
        for i in range(9 - j % 2):
            x, z = .05 + .17 * i + .085 * (j % 2), h(.8, 7.3) + .10 + .155 * j
            st.tube("log", [(x, 6.95, z), (x, 7.3, z), (x, 7.7, z)], .082, bark)
            o = st.lathe("logend", [(0, .004), (.072, .004), (.074, 0)], cut, 16)
            o.location, o.rotation_euler = (x, 6.94, z), (math.pi / 2, 0, 0)
    st.box("pilesnow", (1.65, .85, .13), (.78, 7.3, h(.8, 7.3) + .88), ce._snowmat(), .06)
    wood = gs._wood("sledgewood", (.110, .060, .030), (.310, .195, .105))
    e = st.empty("sledge", (3.6, 1.7, h(3.6, 1.7) + .02))
    e.rotation_euler = (0, 0, .5)
    for s in (-.20, .20):
        st.tube("runner", [(-.62, s, .02), (.2, s, .02), (.55, s, .06), (.72, s, .22)], .022, wood, e)
        for x in (-.4, .25):
            st.box("sledgepost", (.04, .04, .20), (x, s, .12), wood, 0, parent=e)
    for q in range(4):
        st.box("slat", (1.05, .085, .025), (-.08, -.18 + .12 * q, .23), wood, .006, parent=e)
    # the family
    for i, (x, y, yaw, k, arms) in enumerate(((1.15, 2.6, 2.75, 1.0, ((.4, .6), (.4, .6))), (1.85, 2.75, 3.0, .95, ((2.3, .5), (.4, .7))), (2.45, 2.45, 2.7, .66, ((2.5, .3), (.5, .6))), (.55, 2.35, 3.2, .60, ((.5, .8), (.6, .9))))):
        g = _parka((x, y, h(x, y) - .03), yaw, i, k, arms)
        dr.swing(g, ctx, .05, .8 + .2 * i, i * 1.3, 2)
        g.rotation_euler.x = .10
    tg._dog(ctx, (2.95, 2.05, h(2.95, 2.05) - .02), 2.6, .62, "grey", 3, "stand", False)
    for i in range(16):                                       # footprints to the door
        x, y = 1.6 + .5 * math.sin(3.2 + .22 * i) + (.09 if i % 2 else -.09), 3.2 + .24 * i
        dr.ball("print", .075, _get("snowshade", (.20, .27, .40), (.38, .46, .60), (.85, .97), 5, .3), (x, y, h(x, y) + .004), None, .12, 12)
    _nightlights(.9)
    _flakes(ctx, r, 80)
    st.camera((-.5, -8.0, 2.3), (.45, 1.7, 2.75), ctx.move, ctx.amount, F, 28, (1.8, 3.4, 2.0), 7)
    st.grade((.060, .080, .150), 18, 90, .30, .8, 1.0, .10)


def hess_station(ctx):
    """The automatic watching station on its snowy hill: a pale box on legs with a glass dome, cameras and aerials, a tripod telescope and two researchers, and out over the valley a light they have been waiting for."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1998)
    st.world_stars(1.9, (.006, .014, .046))
    h = lambda x, y: (.10 * st.fbm(x, y, 1.8, 5, 3) + .05 * st.fbm(x, y, .5, 4, 6)) * (1 - _bump(x, y, -1.1, -2.5, 1.5)) - 5.0 * st.smooth((y - 5.5) / 6) + 11 * st.smooth((y - 26) / 26) * (.7 + .5 * st.fbm(x, 0, 14, 4, 4)) + .8 * st.fbm(x, y, 6, 5, 8) * st.smooth((y - 9) / 8)
    st.terrain("hilltop", 120, 460, h, ce._snowmat(), (2, 52))
    kinds = _firs()
    for i in range(150):
        x, y = r.uniform(-26, 30), r.uniform(12, 46)
        if abs(x - 3) > 4.5 or y > 34:
            _fir(kinds, r, x, y, h(x, y) - .1, r.uniform(1.2, 1.9))
    for i, (x, y) in enumerate(((1.8, 24), (4.2, 28), (2.6, 32), (5.4, 23))):
        _farmhouse(r, x, y, h(x, y), .3 - .2 * i, .9, i % 2 == 0, True)
    # the box
    X, Y = 2.55, 2.6
    Z = h(X, Y)
    white, steel, black = _get("stationwhite", (.40, .42, .44), (.66, .69, .72), (.35, .55), 2, .1), _get("boltsteel", (.30, .31, .32), (.55, .56, .57), (.2, .4), 5, .2, metallic=.9), _get("plasticblack", (.010, .010, .012), (.030, .030, .034), (.35, .55), 3, .1)
    st.box("station", (2.7, 1.7, 1.55), (X, Y, Z + 1.15), white, .06)
    for i in range(16):
        st.box("rib", (.05, .03, 1.42), (X - 1.25 + .166 * i, Y - .86, Z + 1.15), white, .01)
    for x in (-1.15, 1.15):
        for y in (-.65, .65):
            st.tube("stilt", [(X + x, Y + y, Z - .3), (X + x, Y + y, Z + .1), (X + x, Y + y, Z + .42)], .07, steel)
    st.box("roofsnow", (2.74, 1.74, .16), (X, Y, Z + 1.98), ce._snowmat(), .07)
    st.box("window", (.95, .04, .55), (X - .45, Y - .89, Z + 1.35), st.glow("stationlit", (.55, .80, 1), 2.0), 0)
    for bx, bz, sx, sz in ((0, .31, 1.08, .06), (0, -.31, 1.08, .06), (-.51, 0, .06, .66), (.51, 0, .06, .66), (0, 0, .03, .55)):
        st.box("frame", (sx, .06, sz), (X - .45 + bx, Y - .90, Z + 1.35 + bz), black, 0)
    st.box("stationdoor", (.62, .04, 1.15), (X + .78, Y - .88, Z + 1.02), _get("doororange", (.36, .110, .012), (.66, .260, .040), (.35, .55), 3, .2), .02)
    st.lathe("domering", [(.40, 0), (.44, 0), (.44, .10), (.38, .12), (.38, 0)], steel, 40).location = (X - .55, Y - .1, Z + 2.03)
    st.lathe("dome", [(.38, 0), (.36, .13), (.27, .27), (.14, .36), (0, .38)], dr.glass("domeglass", (.80, .94, 1), 1.2), 40).location = (X - .55, Y - .1, Z + 2.13)
    dr.ball("domecam", .12, black, (X - .55, Y - .1, Z + 2.24), None, 1, 18)
    red = st.glow("statusred", (1, .10, .06), 6)
    for i, (x, H) in enumerate(((.35, 2.6), (.85, 1.9), (1.2, 3.2))):   # aerials
        st.tube("aerial", [(X + x, Y + .4, Z + 1.95), (X + x, Y + .4, Z + 2 + H / 2), (X + x, Y + .4, Z + 2 + H)], .022, steel)
        for q in range(6 if i != 1 else 0):
            L = .72 - .08 * q
            st.tube("element", [(X + x - L / 2, Y + .4, Z + 2 + H - .12 - .15 * q), (X + x, Y + .4, Z + 2 + H - .12 - .15 * q), (X + x + L / 2, Y + .4, Z + 2 + H - .12 - .15 * q)], .010, steel)
    dr.ball("beacon", .045, red, (X + 1.2, Y + .4, Z + 5.24), None, 1, 12)
    o = st.lathe("dish", [(0, .02), (.20, .06), (.40, .18), (.42, .19), (.20, .04), (0, 0)], white, 40)
    o.location, o.rotation_euler = (X + .85, Y + .3, Z + 4.0), (1.15, 0, .5)
    st.tube("feed", [(X + .85, Y + .3, Z + 4.0), (X + .75, Y + .05, Z + 4.12), (X + .70, Y - .08, Z + 4.18)], .012, steel)
    for i, x in enumerate((-1.1, .15)):                       # weatherproof cameras on a rail
        e = st.empty("camera", (X + x, Y - .70, Z + 2.18))
        st.box("camcase", (.18, .40, .16), (0, 0, .10), white, .03, parent=e)
        o = st.lathe("camlens", [(0, 0), (.06, 0), (.065, .06), (.05, .07), (0, .05)], black, 22, e)
        o.location, o.rotation_euler = (0, -.19, .10), (math.pi / 2, 0, 0)
        st.box("camfoot", (.06, .06, .08), (0, 0, 0), steel, 0, parent=e)
        dr.ball("camled", .012, red, (.06, -.21, .16), e, 1, 8)
        dr.swing(e, ctx, .5, .5, i * 2, 2)
    # tripod and two people
    TX, TY = .55, 1.75
    z = h(TX, TY)
    for a in (.3, 2.4, 4.5):
        st.tube("tripodleg", [(TX, TY, z + 1.25), (TX + .22 * math.cos(a), TY + .22 * math.sin(a), z + .65), (TX + .45 * math.cos(a), TY + .45 * math.sin(a), z)], .024, black)
    e = st.empty("telescope", (TX, TY, z + 1.38))
    e.rotation_euler = (.28, 0, -.12)
    st.tube("scopetube", [(0, -.45, 0), (0, .1, 0), (0, .62, 0)], .10, white, e)
    st.tube("scopehood", [(0, .60, 0), (0, .68, 0), (0, .80, 0)], .118, black, e)
    st.tube("eyepiece", [(0, -.45, 0), (0, -.55, .0), (0, -.60, .06)], .035, black, e)
    g = _parka((TX - .12, TY - .92, z), 3.1, 2, 1.0, ((1.4, .9), (1.2, 1.1)))
    g.rotation_euler.x = .12
    dr.swing(g, ctx, .04, .8, 0, 2)
    g = _parka((1.42, 1.35, h(1.42, 1.35)), 2.9, 1, 1.0, ((2.2, .3), (.7, 1.2)))
    dr.swing(g, ctx, .06, 1.0, 2, 2)
    _orb(ctx, lambda t: (-1.2 + .40 * t, 15, 3.5 + .3 * math.sin(t * .8)), .30, "white", 1500, 1)
    q = st.light("AREA", (X - .45, Y - 1.0, Z + 1.35), (X - .8, Y - 3, Z), 26, (.55, .80, 1), .8)
    q.visible_camera = q.visible_glossy = False
    _nightlights(1.0)
    _flakes(ctx, r, 70)
    st.camera((-.5, -7.9, 2.4), (.45, 1.7, 2.65), ctx.move, ctx.amount, F, 28, (1.7, 2.2, 1.9), 7)
    st.grade((.050, .075, .155), 24, 140, .26, .75, 1.0, .10)


def hess_radar(ctx):
    """Inside the station: a glowing green radar sweep with one blip that should not be there, screens of squiggles, a wall map of the valley stuck with pins, and a researcher leaning in with a mug."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(6)
    st.world_color((.010, .016, .022), .5)
    panel = _get("cabinwall", (.075, .090, .100), (.165, .190, .205), (.5, .75), 1.6, .1)
    st.box("floor", (16, 18, .1), (0, 0, -.05), _get("labfloor", (.040, .046, .052), (.100, .112, .122), (.3, .5), 3, .15), 0)
    st.box("wall", (16, .3, 9), (0, 4.0, 4.5), panel, 0)
    for i in range(12):
        st.box("wallseam", (.03, .03, 9), (-6 + 1.1 * i, 3.84, 4.5), _get("plasticblack", (.010, .010, .012), (.030, .030, .034), (.35, .55), 3, .1), 0)
    black, steel, white = bpy.data.materials["plasticblack"], _get("boltsteel", (.30, .31, .32), (.55, .56, .57), (.2, .4), 5, .2, metallic=.9), _get("stationwhite", (.40, .42, .44), (.66, .69, .72), (.35, .55), 2, .1)
    X, Y, T = 1.45, 2.1, 1.18
    st.box("console", (4.4, 1.5, 1.05), (X, Y + .2, .52), _get("consolegrey", (.085, .098, .108), (.200, .225, .240), (.4, .6), 2, .1), .05)
    st.box("consoletop", (4.6, 1.7, .10), (X, Y + .2, T - .05), black, .03)
    # radar
    RX, RZ, R = X - .15, 3.15, 1.32
    st.box("radarcase", (3.1, .8, 3.1), (RX, Y + .95, RZ), bpy.data.materials["consolegrey"], .12)
    rim = st.lathe("radarrim", [(R, 0), (R + .12, .02), (R + .12, .10), (R, .10), (R, 0)], black, 72)
    rim.location, rim.rotation_euler = (RX, Y + .56, RZ), (math.pi / 2, 0, 0)
    face = st.lathe("radarface", [(0, 0), (R, 0)], st.glow("radarface", (.004, .040, .018), 1.0), 72)
    face.location, face.rotation_euler = (RX, Y + .53, RZ), (math.pi / 2, 0, 0)
    dim, bright = st.glow("radardim", (.02, .20, .08), .9), st.glow("radarbright", (.24, 1, .46), 4)
    P = lambda a, q, d=.50: (RX + q * math.cos(a), Y + d, RZ + q * math.sin(a))
    for q in (.33, .66, .99, 1.28):
        st.tube("radarring", [P(TAU * i / 60, q) for i in range(61)], .006, dim)
    for i in range(6):
        a = math.pi * i / 6
        st.tube("radarspoke", [P(a, -1.28), P(a, 0), P(a, 1.28)], .004, dim)
    for i in range(36):
        a = TAU * i / 36
        st.tube("radartick", [P(a, 1.22), P(a, 1.25), P(a, 1.29)], .005, dim)
    clut = random.Random(9)
    for i in range(80):                                       # valley sides as clutter
        s = clut.choice((-1, 1))
        z_ = clut.uniform(-1.1, 1.1)
        x = s * (.52 + .20 * abs(z_)) + clut.gauss(0, .10)
        if math.hypot(x, z_) < 1.22:
            dr.ball("clutter", clut.uniform(.012, .030), dim, (RX + x, Y + .51, RZ + z_), None, 1, 8)
    sw = st.empty("sweep", (RX, Y + .49, RZ))
    for i in range(26):                                       # beam with a fading tail
        a0, a1 = .026 * i, .026 * (i + 1.05)
        k = (1 - i / 26) ** 1.8
        st.mesh_obj("beam", [(0, .0005 * i, 0), (1.28 * math.cos(a0), .0005 * i, 1.28 * math.sin(a0)), (1.28 * math.cos(a1), .0005 * i, 1.28 * math.sin(a1))], [(0, 1, 2)], st.glow("beam%d" % i, (.10, .85, .34), .05 + 1.7 * k), False, sw)
    for f in range(0, F + 1):
        sw.rotation_euler = (0, f / fps * 1.5, 0)
        sw.keyframe_insert("rotation_euler", frame=f)
    blip = dr.ball("blip", .052, st.glow("blip", (.80, 1, .86), 9), (0, 0, 0), None, 1, 14)
    ring = st.tube("blipring", [(.15 * math.cos(TAU * i / 30), 0, .15 * math.sin(TAU * i / 30)) for i in range(31)], .008, st.glow("blipring", (1, .30, .12), 3.4))
    for f in range(0, F + 2, 2):
        t = f / fps
        p = (RX - .10 + .07 * t, Y + .47, RZ + .20 + .06 * t + .03 * math.sin(t * 2))
        s = 1 + .16 * math.sin(t * 2.4)
        blip.location, ring.location, ring.scale = p, p, (s, 1, s)
        blip.keyframe_insert("location", frame=f)
        ring.keyframe_insert("location", frame=f)
        ring.keyframe_insert("scale", frame=f)
    # knobs, buttons, keyboard, mug, papers
    lamps = [st.glow("ledgreen", (.2, 1, .4), 3), st.glow("ledamber", (1, .60, .12), 3), st.glow("ledred", (1, .12, .07), 3)]
    for i in range(12):
        dr.ball("led", .028, lamps[(i * 5) % 3], (X - 1.9 + .19 * i, Y - .58, T + .02), None, .7, 10)
    for i in range(6):
        st.lathe("knob", [(0, 0), (.075, 0), (.066, .09), (0, .10)], steel, 22).location = (X + .65 + .24 * i, Y - .42, T)
    st.box("keyboard", (1.05, .36, .05), (X - .55, Y - .22, T + .025), white, .02)
    for j in range(4):
        for i in range(13):
            st.box("keycap", (.062, .062, .025), (X - 1.0 + .075 * i, Y - .34 + .078 * j, T + .06), black, .008)
    st.lathe("mug", [(0, 0), (.10, 0), (.115, .02), (.115, .24), (.10, .24), (.095, .03), (0, .03)], _get("mugred", (.36, .030, .024), (.60, .075, .058), (.1, .25), 3, .1), 30).location = (X + .28, Y - .25, T)
    ce._steam(ctx, [(X + .28, Y - .25, T + .24, .32)], 5, .10, (.80, .82, .86), 1.9, 3.0, 5, .1, "mugsteam")
    # side screens: a jagged spectrum and a camera view with a white dot
    for i, x in enumerate((X + 1.98, X - 2.15)):
        e = st.empty("sidescreen", (x, Y + .62, T + .98))
        e.rotation_euler = (0, 0, (-.35, .35)[i])
        st.box("bezel", (1.18, .10, .92), (0, 0, 0), black, .04, parent=e)
        st.box("bezelstand", (.10, .08, .55), (0, .05, -.62), black, 0, parent=e)
        st.box("glass", (1.04, .01, .78), (0, -.055, 0), st.glow("screenblue", (.010, .030, .070), 1.0), 0, parent=e)
        if i == 0:
            pts = [(-.48 + .96 * q / 90, -.068, -.28 + .44 * math.exp(-((q - 45) / 17) ** 4) + .05 * r.random() + (.12 if q in (28, 40, 57, 66) else 0)) for q in range(91)]
            st.tube("spectrum", pts, .009, st.glow("spectrumline", (.30, .75, 1), 3.4), e)
        else:
            st.mesh_obj("camhills", [(-.52, -.062, -.39), (.52, -.062, -.39), (.52, -.062, .02), (.22, -.062, -.14), (-.04, -.062, -.20), (-.28, -.062, -.06), (-.52, -.062, .06)], [tuple(range(7))], st.glow("camhills", (.030, .050, .085), 1.0), False, e)
            dr.ball("camdot", .042, st.glow("camdot", (.92, .96, 1), 9), (.02, -.075, .14), e, 1, 14)
            wow._text("REC", .085, lamps[2], (.38, -.066, .30), parent=e, extrude=.0008)
    # map with pins
    MX, MZ = X + 3.3, 4.0
    st.box("map", (1.9, .03, 2.5), (MX, 3.80, MZ), _get("mapgreen", (.28, .34, .24), (.56, .60, .46), (.7, .9), 2.2, .1), 0)
    st.tube("maproute", [(MX - .4 + .12 * math.sin(i * .7), 3.775, MZ - 1.1 + .11 * i) for i in range(21)], .020, _get("mapblue", (.06, .18, .34), (.14, .32, .52), (.5, .7), 3, .1))
    for i in range(16):
        dr.ball("mappin", .034, lamps[i % 3], (MX + r.uniform(-.8, .5), 3.75, MZ + r.uniform(-1.1, 1.1)), None, 1, 10)
    g = _parka((X + 1.05, .95, 0), 2.75, 1, 1.04, ((.6, 1.5), (1.4, .4)))
    dr.swing(g, ctx, .05, .8, 0, 2)
    q = st.light("AREA", (RX, Y + .2, RZ), (RX - .4, -2, 1), 62, (.30, 1, .52), 2.4)
    q.visible_camera = q.visible_glossy = False
    q = st.light("AREA", (X, 1.0, 6.4), (X, Y + .5, T), 150, (.66, .82, 1), 2.4)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -4.6, 4.4), (-.2, .2, .8), 180, (1, .86, .66), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -3.6, 5.0), (1.6, 1.8, 1.4), 140, (.50, .70, 1), 2.8).visible_glossy = False
    st.camera((-.5, -7.6, 2.6), (.40, 1.5, 2.35), ctx.move, ctx.amount, F, 30, (1.4, 2.3, 2.6), 6)
    st.grade(bloom=.6, threshold=1.0, exposure=.12)


def hess_battery(ctx):
    """The valley sliced open to show one theory: copper-rich rock on one side, zinc and iron on the other, the river between them like the acid in a battery, current creeping through the ground, and bubbles of gas that lift off and begin to glow."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2014)
    st.world_stars(1.6, (.006, .014, .046))
    CUT = 2.2
    RX = 1.45
    prof = lambda x: .92 + 3.6 * st.smooth((abs(x - RX) - 1.05) / 3.7) + .12 * math.sin(x * 2.1) + .08 * math.sin(x * 4.7)
    ledge = lambda x, y: .06 * st.fbm(x, y, 1.6, 6, 5) * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("ledge", 30, 260, lambda x, y: ledge(x, y) if y < CUT + .2 else -.8, ce._snowmat(), (0, -8))
    st.terrain("valleytop", 60, 320, lambda x, y: (prof(x) + .16 * st.fbm(x, y, 2.4, 5, 4) * min(1, (y - CUT) * 1.5) + 3.0 * st.smooth((y - 18) / 14) * st.smooth((abs(x - RX) - 1) / 6)) if y > CUT - .15 else prof(x) - .04, ce._snowmat(), (RX, CUT + 29.85))
    N, K = 260, 90
    for side in (-1, 1):                                      # the two electrodes
        col = (((.16, .060, .030), (.42, .185, .095)), ((.070, .085, .105), (.200, .235, .275)))[side > 0]
        rock = _get("electrode%d" % (side > 0), *col, (.6, .9), 1.5, .9, 14)
        v = []
        for j in range(K + 1):
            for i in range(N + 1):
                x = RX + side * 8.5 * i / N
                z = -.5 + (prof(x) - .05 + .5) * j / K
                v.append((x, CUT + .16 * st.fbm(x, z, .9, 6, 6), z))
        f = [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(K) for i in range(N)]
        st.mesh_obj("cutrock", v, f if side > 0 else [q[::-1] for q in f], rock, True)
        ore = _get("ore%d" % (side > 0), *((((.40, .180, .050), (.90, .46, .160)), ((.34, .37, .42), (.72, .76, .82)))[side > 0]), (.2, .4), 5, .3, metallic=.9)
        for i in range(70):                                   # veins of metal
            x = RX + side * r.uniform(.9, 5.4)
            z = r.uniform(.15, max(.3, prof(x) - .5))
            s = r.uniform(.05, .15)
            o = st.rock("ore", (s * 1.7, s * .6, s * .7), ore, i % 8, 2, .3)
            o.location, o.rotation_euler = (x, CUT - .05, z), (0, .5 * side + r.uniform(-.3, .3), 0)
        sign = st.glow("sign%d" % (side > 0), ((1, .42, .12), (.36, .72, 1))[side > 0], 5)
        sx, sz = RX + side * 2.35, 1.45
        st.box("signbar", (.62, .06, .15), (sx, CUT - .22, sz), sign, .02)
        if side < 0:
            st.box("signbar", (.15, .06, .62), (sx, CUT - .22, sz), sign, .02)
    # river
    st.box("riverbody", (1.55, .5, .42), (RX, CUT + .20, .74), dr.glass("riverglass", (.30, .72, .86), 1.33), .10)
    st.box("riverglow", (1.4, .3, .22), (RX, CUT + .34, .66), st.glow("riverglow", (.03, .30, .46), 1.0), .08)
    st.mesh_obj("riverback", [(RX + s * .78 + .5 * math.sin(i * .5), CUT + .1 + i * 1.2, .97) for i in range(22) for s in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(21)], _get("nightriver", (.008, .016, .030), (.050, .085, .130), (.05, .16), 1.2, .1), True)
    # current: beads creeping along curved paths under the river from one side to the other
    bead = [dr.hide(dr.ball("charge%d" % i, 1, st.glow("charge%d" % i, c, 6), (0, 0, 0), None, 1, 10)) for i, c in enumerate(((1, .52, .16), (.40, .78, 1)))]
    for p in range(4):
        path = lambda u, p=p: (RX - 2.7 + 5.4 * u, CUT - .16, .62 - (.18 + .13 * p) * math.sin(math.pi * u) * 1.0 + .55 * (2 * u - 1) ** 2 + .04 * p)
        st.tube("currentline", [path(i / 40) for i in range(41)], .010, st.glow("currentline", (.60, .50, .36), .7))
        for i in range(13):
            o = dr.copy(bead[(p + i) % 2], (0, 0, 0), (0, 0, 0), .032)
            for f in range(0, F + 2, 2):
                u = (i / 13 + f / fps * .10) % 1
                o.location = path(u if p % 2 else 1 - u)
                o.keyframe_insert("location", frame=f)
    # bubbles rising; higher up they begin to glow
    b0 = dr.hide(dr.ball("bubble", 1, dr.glass("bubbleglass", (.92, .98, 1), 1.05), (0, 0, 0), None, 1, 20))
    lit = [dr.hide(dr.ball("litcore%s" % k, 1, st.glow("orbcore" + k, tuple(.35 + .65 * q for q in COL[k]), 16), (0, 0, 0), None, 1, 16)) for k in ("white", "gold")]
    air = [dr.hide(dr.ball("litair%s" % k, 1, _halo("bubbleair" + k, COL[k], .7, 2.6), (0, 0, 0), None, 1, 24)) for k in ("white", "gold")]
    for o in air:
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    for i in range(22):
        ph, sp, x0, y0, s = i / 22 + r.uniform(-.02, .02), r.uniform(.080, .105), RX + r.uniform(-.55, .55), CUT + r.uniform(.1, 1.4), r.uniform(.07, .15)
        a, b, c = dr.copy(b0, (0, 0, 0), (0, 0, 0), s), dr.copy(lit[i % 2], (0, 0, 0), (0, 0, 0), s), dr.copy(air[i % 2], (0, 0, 0), (0, 0, 0), s)
        c.visible_shadow = c.visible_diffuse = c.visible_glossy = False
        for f in range(0, F + 3, 3):
            u = (ph + f / fps * sp) % 1
            p = (x0 + .55 * u * math.sin(u * 7 + i) + (x0 - RX) * 1.6 * u, y0 + 1.5 * u, .98 + 5.6 * u)
            g = st.smooth((u - .22) / .35) * st.smooth((1 - u) / .12)
            grow = st.smooth(u / .06)
            for o, k in ((a, s * grow * (1 - .6 * g)), (b, s * .85 * g), (c, s * 3.4 * g)):
                o.location, o.scale = p, (max(k, .0001),) * 3
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("scale", frame=f)
    for z, p in ((3.4, 160), (5.2, 190)):
        q = st.light("POINT", (RX, CUT + .8, z), (0, 0, 0), p, (.95, .86, .70), .5)
        q.visible_camera = q.visible_glossy = False
    kinds = _firs()
    for i in range(60):
        x, y = RX + r.choice((-1, 1)) * r.uniform(2.6, 11), CUT + r.uniform(.6, 13)
        _fir(kinds, r, x, y, prof(x) - .05, r.uniform(.42, .70))
    for x, y, yaw, k in ((RX - 1.75, CUT + 2.6, .3, .42), (RX + 1.85, CUT + 1.9, -.3, .42)):
        _farmhouse(r, x, y, prof(x) - .03, yaw, k, True, True)
    _nightlights(1.4)
    st.light("AREA", (RX, -3.4, 2.4), (RX, CUT, 1.4), 200, (.90, .92, 1), 2.4).visible_glossy = False
    st.camera((-.5, -8.2, 2.6), (.50, 1.8, 3.05), ctx.move, ctx.amount, F, 27, (RX, CUT, 2.2), 8)
    st.grade((.050, .075, .155), 20, 110, .22, .75, 1.0, .10)


def hess_dust(ctx):
    """Close up inside one of the lights, as another theory has it: thousands of electrified dust grains lining up by themselves into a slowly turning double spiral, with threads of violet light flickering softly between them."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2010)
    st.world_stars(1.2, (.010, .007, .034))
    h = lambda x, y: (.20 * st.fbm(x, y, 1.6, 6, 3) + 1.4 * st.smooth((y - 7) / 8)) * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("quartzfloor", 40, 300, h, _get("quartzrock", (.026, .028, .050), (.120, .125, .190), (.35, .7), 1.6, .9, 12), (0, 10))
    X, Y = 1.45, 2.4
    grain = _get("dustgrain", (.40, .34, .26), (.80, .72, .60), (.4, .7), 8, .5)
    b = next(q for q in grain.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
    b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (1, .74, .42, 1), .55
    g = [dr.hide(st.rock("grain%d" % i, (1, .85, .8), grain, i, 2, .3)) for i in range(4)]
    spark = [dr.hide(dr.ball("spark%d" % i, 1, st.glow("spark%d" % i, c, 8), (0, 0, 0), None, 1, 8)) for i, c in enumerate(((.62, .56, 1), (.40, .86, 1), (1, .74, .42)))]
    H = st.empty("helix", (X, Y, 0))
    R, Z0, Z1, turns = 1.0, .55, 6.6, 1.75
    P = lambda u, s, q=R: (q * math.cos(TAU * turns * u + s * math.pi), q * math.sin(TAU * turns * u + s * math.pi), Z0 + (Z1 - Z0) * u)
    for s in (0, 1):
        for i in range(330):
            u = i / 330
            x, y, z = P(u, s)
            k = r.uniform(.035, .090)
            dr.copy(g[i % 4], (x + r.gauss(0, .055), y + r.gauss(0, .055), z + r.gauss(0, .055)), (r.uniform(0, 6), r.uniform(0, 6), 0), k, H)
            if i % 4 == 0:
                o = dr.copy(spark[i % 3], (x + r.gauss(0, .13), y + r.gauss(0, .13), z), (0, 0, 0), r.uniform(.010, .022), H)
                o.visible_shadow = False
        st.tube("strandlight", [P(i / 130, s) for i in range(131)], .020, st.glow("strand%d" % s, ((.60, .50, 1), (.36, .80, 1))[s], 3.0), H)
    arc = st.glow("arcviolet", (.66, .54, 1), 2.6)
    for i in range(17):                                       # rungs of soft discharge
        a, b = Vector(P((i + .5) / 17, 0)), Vector(P((i + .5) / 17, 1))
        pts = [tuple(a.lerp(b, q / 12) + Vector((0, r.uniform(-.07, .07), r.uniform(-.07, .07))) * math.sin(math.pi * q / 12)) for q in range(13)]
        st.tube("arc", pts, .011, arc, H, lambda u: .7 + .6 * math.sin(math.pi * u))
    for f in range(0, F + 3, 3):
        t = f / fps
        H.rotation_euler = (.03 * math.sin(t * .6), .03 * math.sin(t * .5), .55 * t)
        H.location.z = .06 * math.sin(t * .9)
        H.keyframe_insert("rotation_euler", frame=f)
        H.keyframe_insert("location", frame=f)
    for i in range(210):                                      # grains drifting in to join
        a, q, z, sp = r.uniform(0, TAU), r.uniform(1.4, 4.4), r.uniform(.4, 7), r.uniform(.05, .11)
        o = dr.copy(g[i % 4] if i % 3 else spark[i % 3], (0, 0, 0), (0, 0, 0), r.uniform(.018, .055) if i % 3 else r.uniform(.008, .016))
        ph = r.random()
        for f in range(0, F + 4, 4):
            u = (f / fps * sp + ph) % 1
            d = q - (q - 1.05) * u
            o.location = (X + d * math.cos(a + 1.3 * u), Y + d * math.sin(a + 1.3 * u), z + .4 * math.sin(u * 5 + i))
            o.keyframe_insert("location", frame=f)
    air = dr.ball("plasma", 1, _halo("plasmaair", (.42, .40, 1), .42, 4.5), (X, Y + .2, 3.6), None, 1, 48)
    air.scale = (3.6, 3.6, 5.2)
    air.visible_shadow = air.visible_diffuse = air.visible_glossy = False
    quartz = dr.glass("quartz", (.80, .84, 1), 1.45)
    for i in range(34):                                       # crystals on the ground
        a, q = r.uniform(0, TAU), r.uniform(1.5, 4.6)
        x, y = X + q * math.cos(a), Y + q * math.sin(a) * .8
        if math.hypot(x + 1.1, y + 2.4) < 1.2 or y < -1.6:
            continue
        L, w = r.uniform(.25, .85), r.uniform(.05, .13)
        o = st.lathe("quartzpoint", [(0, -.1), (w, -.1), (w, L * .7), (0, L)], quartz, 6)
        o.location, o.rotation_euler = (x, y, h(x, y)), (r.uniform(-.5, .5), r.uniform(-.5, .5), r.uniform(0, 1))
    for z, c, p in ((1.4, (.46, .52, 1), 150), (3.6, (.62, .54, 1), 200), (5.6, (.40, .78, 1), 150)):
        q = st.light("POINT", (X, Y, z), (0, 0, 0), p, c, .4)
        q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -4.6, 4.6), (-.2, .2, .8), 170, (.94, .86, .92), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -3.8, 5.0), (1.6, 1.8, 1.4), 170, (.46, .58, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.4), (.45, 1.7, 2.90), ctx.move, ctx.amount, F, 28, (X, Y - .8, 2.8), 5)
    st.grade((.050, .042, .130), 9, 34, .40, .75, 1.0, .08)


ALL = (hess_valley, hess_farm, hess_station, hess_radar, hess_battery, hess_dust)
NIGHT = ((.94, .94, 1), (.44, .62, 1), .85)
_S = dict(at=(-1.15, -2.4, None), scale=.80, yaw=28, outfit="none", calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=NIGHT)
SETS = {
    "hess_valley": dict(_S, hero=(1.4, 12, 4.0), look=(1.6, 12, 5.0), act="amazed", cam=((-.5, -8.2, 2.7), (.45, 1.9, 3.05), 27)),
    "hess_farm": dict(_S, hero=(1.8, 3.4, 2.6), look=(2.4, 5.0, 4.8), act="point", cam=((-.5, -8.0, 2.3), (.45, 1.7, 2.75), 28), light=((1, .90, .78), (.46, .62, 1), .85)),
    "hess_station": dict(_S, hero=(1.7, 2.2, 1.9), look=(.6, 10, 4.6), act="amazed", cam=((-.5, -7.9, 2.4), (.45, 1.7, 2.65), 28)),
    "hess_radar": dict(_S, hero=(1.4, 2.3, 2.6), look=(1.4, 2.3, 3.0), act="lean_in", cam=((-.5, -7.6, 2.6), (.40, 1.5, 2.35), 30), at=(-1.15, -2.2, 0), front=dict(at=(-.85, -2.8, 0), yaw=0), light=((1, .90, .74), (.40, .80, .80), .9)),
    "hess_battery": dict(_S, hero=(1.45, 2.2, 2.2), look=(1.5, 2.2, 3.4), act="point", cam=((-.5, -8.2, 2.6), (.50, 1.8, 3.05), 27)),
    "hess_dust": dict(_S, hero=(1.45, 2.2, 3.0), look=(1.45, 2.2, 4.2), act="amazed", cam=((-.5, -8.0, 2.4), (.45, 1.7, 2.90), 28), light=((.96, .88, .94), (.46, .58, 1), .9)),
}
