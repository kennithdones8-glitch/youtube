"""The Baychimo: a steamship trapped in the ice in 1931 that sailed on alone for 38 years. The trap, the hut in the storm, the empty ship in the fog, the ship high on the ice, its deck, and the mirage."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_bloop as bl
import scenes_ghost as gs
import scenes_ice as ice
import scenes_pigeon as pg
import scenes_race as race
import scenes_sky as sky
import scenes_togo as togo
import studio as st

TAU = math.tau


def _get(name, *a, **k):
    return bpy.data.materials.get(name) or st.surface(name, *a, **k)


def _hullpaint(rust):
    """Black iron plates; rust runs down in tears from every seam as the years go by."""
    name = "ironhull%d" % int(rust * 10)
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    z = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    run = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (3.6, 3.6, .22)}).outputs[0], "Scale": 1.7, "Detail": 9, "Roughness": .66}).outputs[0]
    blot = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.1, "Detail": 9, "Roughness": .68}).outputs[0]
    k = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", n.math("MULTIPLY", run, .6), n.math("MULTIPLY", blot, .4)), "From Min": .62 - .20 * rust, "From Max": .72 - .14 * rust}).outputs[0]
    paint = n.add("ShaderNodeMix", {0: n.add("ShaderNodeMapRange", {"Value": z, "From Min": .34, "From Max": .38}).outputs[0], 6: (.150, .022, .014, 1), 7: (.020, .021, .024, 1)}, data_type="RGBA").outputs[2]
    n.link(n.add("ShaderNodeMix", {0: k, 6: paint, 7: n.ramp(run, [(.32, (.075, .024, .010)), (.52, (.230, .075, .022)), (.70, (.390, .165, .055))])}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": k, "To Min": .42, "To Max": .88}).outputs[0], b.inputs["Roughness"])
    plate = n.add("ShaderNodeTexBrick", {"Vector": n.add("ShaderNodeMapping", {"Vector": n.add("ShaderNodeCombineXYZ", {0: n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[0], 1: z}).outputs[0], "Scale": (.9, 1.5, 1)}).outputs[0], "Scale": 1, "Mortar Size": .012}).outputs["Fac"]
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", n.math("MULTIPLY", plate, -.35), n.math("MULTIPLY", run, .25)), "Strength": .55, "Distance": .04}).outputs[0], b.inputs["Normal"])
    return m


def _baychimo(parent, rust=.2, iced=0.0, lit=False, seed=5, smoke=None):
    """A stubby Hudson's Bay cargo steamer, bow toward -X, 11 long: straight stem, tall funnel, two masts with cargo booms, boats and a white bridge."""
    r = random.Random(seed)
    hull, white = _hullpaint(rust), _get("shipwhite%d" % int(rust * 10), *(((.52, .51, .47), (.76, .74, .69)) if rust < .5 else ((.27, .20, .14), (.56, .52, .46))), (.5, .75), 1.6, .4, 8)
    dark, steel, wood = _get("shipglass", (.008, .012, .018), (.030, .040, .052), (.06, .16), 2, .02), _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4), gs._wood("deckwood", (.080, .062, .044), (.215, .175, .130))
    snow = bpy.data.materials.get("snow") or ice._snow()
    s = parent
    L, k, rows = 11.0, 70, 12
    v = []

    def half(u):
        return 1.32 * min(1, (math.sin(math.pi * min(1, (u + .01) / .34) / 2)) ** .8) * (1 - .42 * max(0, (u - .82) / .18) ** 2)
    sheer = lambda u: .42 * max(0, 1 - u / .42) ** 1.7 + .22 * max(0, (u - .62) / .38) ** 1.7
    for j in range(rows + 1):
        h = j / rows
        for sd in (-1, 1):
            for i in range(k + 1):
                u = i / k
                fl = (.42 + .58 * h ** .55) if u < .25 else ((.86 + .14 * h ** .4) if u < .8 else (.86 + .14 * h ** .4) * (1 - .55 * (1 - h) * (u - .8) / .2))
                v.append((-L / 2 + L * u - .22 * h * max(0, 1 - u / .2) + .55 * max(0, h - .45) * max(0, (u - .86) / .14), sd * half(u) * fl, -.55 + 2.35 * h + sheer(u) * h))
    f, wd = [], k + 1
    for j in range(rows):
        for q in range(2):
            a0, a1 = (2 * j + q) * wd, (2 * j + 2 + q) * wd
            f += [(a0 + i, a0 + i + 1, a1 + i + 1, a1 + i) for i in range(k)]
        f.append((2 * j * wd + k, (2 * j + 1) * wd + k, (2 * j + 3) * wd + k, (2 * j + 2) * wd + k))
        f.append((2 * j * wd, (2 * j + 2) * wd, (2 * j + 3) * wd, (2 * j + 1) * wd))
    st.mesh_obj("hull", v, f, hull, True, s)
    top = 2 * rows * wd
    st.mesh_obj("deck", [(*v[top + i][:2], v[top + i][2] - .20) for i in range(wd)] + [(*v[top + wd + i][:2], v[top + wd + i][2] - .20) for i in range(wd)], [(i, i + 1, wd + i + 1, wd + i) for i in range(k)], snow if iced > .4 else wood, False, s)
    for q in range(2):
        e = [(v[top + q * wd + i][0], v[top + q * wd + i][1], v[top + q * wd + i][2]) for i in range(0, wd, 2)]
        st.tube("gunwale", [(x, y, z + .01) for x, y, z in e], .035, white, s)
        for a in (.20, .32):
            st.tube("railing", [(x, y * .98, z + a) for x, y, z in e], .010, steel, s)
        for x, y, z in e[::2]:
            st.tube("stanchion", [(x, y * .98, z), (x, y * .98, z + .16), (x, y * .98, z + .33)], .011, steel, s)
        for i in range(8, 62, 6):                             # portholes
            x, y, z = v[(2 * 9 + q) * wd + i]
            o = st.lathe("port", [(0, -.012), (.050, -.012), (.050, .012), (.072, .012), (.072, -.02), (0, -.02)], steel, 18, s)
            o.location, o.rotation_euler = (x, y + (.02 if y > 0 else -.02), z), (-math.pi / 2 if y > 0 else math.pi / 2, 0, 0)
            o = dr.ball("portlight", .046, st.glow("cabin", (1, .70, .36), 3.0) if lit else dark, (x, y + (.028 if y > 0 else -.028), z), s, 1, 12)
            o.scale.y = .2
    dz = 1.62
    for x, w, d, z, h in ((.35, 3.1, 2.05, dz + .45, .95), (.05, 2.2, 1.85, dz + 1.33, .85), (-.35, 1.25, 1.95, dz + 2.12, .75)):
        st.box("house", (w, d, h), (x, 0, z), white, .035, parent=s)
        st.box("houseroof", (w + .16, d + .18, .06), (x, 0, z + h / 2 + .02), white if iced < .4 else snow, .02, parent=s)
        for q in range(int(w / .42)):
            for sd in (-1, 1):
                st.box("window", (.22, .025, .26), (x - w / 2 + .26 + q * .42, sd * (d / 2 + .006), z + .08), st.glow("cabin", (1, .70, .36), 3.0) if lit and r.random() < .7 else dark, .008, parent=s)
        for q in range(4):
            st.box("window", (.025, .30, .28), (x - w / 2 - .006, -.66 + q * .44, z + .10), st.glow("cabin", (1, .70, .36), 3.0) if lit else dark, .008, parent=s)
    st.lathe("funnel", [(0, 0), (.36, 0), (.36, 1.75), (.40, 1.78), (.40, 1.84), (.31, 1.84), (.31, 1.5), (0, 1.5)], _get("funnelblack%d" % int(rust * 10), *(((.012, .012, .013), (.040, .040, .044)) if rust < .5 else ((.050, .022, .012), (.190, .080, .034))), (.5, .8), 3, .4), 36, s).location = (1.15, 0, dz + 1.5)
    st.lathe("funnelband", [(.363, 0), (.366, .36)], _get("bandbuff", (.36, .25, .10), (.60, .44, .20), (.5, .7), 4, .3), 36, s).location = (1.15, 0, dz + 2.55)
    for x in (.35, .75, 1.7):
        st.tube("vent", [(x + .1, -.62, dz + .9), (x + .1, -.62, dz + 1.45), (x - .08, -.62, dz + 1.62)], .075, white, s)
    for x, H in ((-3.0, 4.9), (3.35, 4.5)):                    # masts, booms, rigging
        st.tube("mast", [(x, 0, 1.2), (x, 0, 1.4 + H / 2), (x + .05, 0, 1.4 + H)], .085, wood, s, lambda u: 1.15 - .6 * u)
        for d in (-1, 1):
            st.tube("boom", [(x, .05 * d, 2.1), (x + d * .95, .12 * d, 2.75), (x + d * 1.9, .2 * d, 3.4)], .045, wood, s)
            st.tube("topping", [(x + d * 1.9, .2 * d, 3.4), (x + d * .95, .1 * d, 1.1 + H * .72), (x, 0, 1.0 + H)], .008, steel, s)
            for q in (-.5, 0, .5):
                st.tube("shroud", [(x + q, d * half((x + q + L / 2) / L) * .97, 1.9), (x + q / 2, d * .55, 1.4 + H * .45), (x, d * .03, 1.2 + H * .9)], .010, steel, s)
        st.box("hatch", (1.3, 1.25, .24), (x + (.95 if x < 0 else -.9), 0, dz + .08), wood, .02, parent=s)
    st.tube("stay", [(-5.4, 0, 2.35), (-4.2, 0, 4.2), (-3.0, 0, 6.2)], .010, steel, s)
    st.tube("stay", [(-3.0, 0, 6.2), (.2, 0, 5.75), (3.4, 0, 5.8)], .008, steel, s)
    for x in (.4, 1.75):
        for sd in (-1, 1):
            b = dr.ball("lifeboat", 1, white, (x, sd * 1.14, dz + 1.25), s, 1, 24)
            b.scale = (.52, .19, .17)
            for q in (-.35, .35):
                st.tube("davit", [(x + q, sd * .95, dz + .9), (x + q, sd * 1.0, dz + 1.55), (x + q, sd * 1.16, dz + 1.62)], .022, steel, s)
    a = st.lathe("hawse", [(.05, 0), (.11, 0), (.11, .05), (.05, .05), (.05, 0)], steel, 18, s)
    a.location, a.rotation_euler = (-4.72, -.62, 1.62), (math.pi / 2, 0, -.5)
    if iced > 0:                                              # icicles from every edge, snow caps
        im = bpy.data.materials.get("rimice") or ice._ice("rimice", .06, (.20, .40, .55), (.70, .86, .95), 1.6)[0]
        for i in range(int(190 * iced)):
            q = r.randrange(2)
            c = r.randrange(3, wd - 3)
            x, y, z = v[top + q * wd + c]
            l_ = r.uniform(.10, .55) * (1 + .5 * r.random())
            o = st.lathe("icicle", [(0, -l_), (.018, -l_ * .55), (.036, 0), (0, .02)], im, 8, s)
            o.location = (x, y * 1.015, z + .02)
        for x, w, d, z in ((.35, 3.2, 2.2, dz + .97), (.05, 2.3, 2.0, dz + 1.80), (-.35, 1.35, 2.1, dz + 2.53)):
            for i in range(int(26 * iced)):
                l_ = r.uniform(.08, .36)
                o = st.lathe("icicle", [(0, -l_), (.013, -l_ * .55), (.026, 0), (0, .02)], im, 8, s)
                o.location = (x + r.uniform(-.5, .5) * w, r.choice((-1, 1)) * d / 2, z)
            for i in range(5):
                b = dr.ball("snowcap", 1, snow, (x + r.uniform(-.42, .42) * w, r.uniform(-.3, .3) * d, z + .03), s, 1, 20)
                b.scale = (r.uniform(.3, .6), r.uniform(.3, .6), .09)
    return s


def _funnelsmoke(ctx, r, p, wind=(1.6, .2), n=14, col=(.10, .095, .09)):
    mat = pg._smokemat("coalsmoke", col, .75)
    puff = dr.hide(dr.ball("coalpuff", 1, mat, (0, 0, 0), None, 1, 22))
    for i in range(n):
        ph, a = i / n, r.uniform(0, 6)
        o = dr.copy(puff, p, (a, a * 2, 0), .01)
        o.visible_shadow = False
        for f in range(0, ctx.frames + 3, 3):
            u = (f / ctx.fps / 6 + ph) % 1
            o.location = (p[0] + wind[0] * 3 * u ** 1.2, p[1] + wind[1] * 3 * u, p[2] + 2.2 * u ** .7)
            o.scale = (max(.001, (.18 + .95 * u) * st.smooth(u / .08) * st.smooth((1 - u) / .4)),) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)


def _pack(flat=(-1.1, -2.5), ridges=(), far=1.0, seed=2, name="packice"):
    """Frozen sea: wind-cut snow, low drifts, and ridges where slabs have been squeezed up."""
    snow = bpy.data.materials.get("snow") or ice._snow()

    def h(x, y):
        k = 1 - _bump(x, y, *flat, 1.8)
        d = .11 * st.fbm(x * .55, y, 1.5, 6, seed) * k + .22 * max(0, st.fbm(x, y, 7, 4, seed + 4)) * st.smooth((y - 1) / 6)
        for rx, ry, a, w, hh in ridges:                       # (point on the ridge, direction, width, height)
            q = (x - rx) * -math.sin(a) + (y - ry) * math.cos(a) + .5 * st.fbm(x, y, 2.2, 4, seed + 7)
            d += hh * .45 * math.exp(-(q / w) ** 2) * (.6 + .6 * st.fbm(x, y, 1.1, 5, seed + 9))
        return d + far * 1.1 * max(0, st.fbm(x, y, 5, 6, seed + 2)) * st.smooth((y - 24) / 12)
    st.terrain(name, 120, 500, h, snow, (0, 46))
    return h


def _bump(x, y, cx, cy, s):
    return math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (s * s))


def _slabs(r, h, spots, big=1.0):
    """Broken blue plates of sea ice heaved up on edge."""
    im = bpy.data.materials.get("slabice") or ice._ice("slabice", .07, (.030, .190, .300), (.50, .74, .86), 1.0)[0]
    snow = bpy.data.materials.get("snow") or ice._snow()
    for i, (x, y) in enumerate(spots):
        k = r.randrange(5, 8)
        s, t = big * r.uniform(.35, .95), r.uniform(.12, .24) * big ** .5
        rim = [(s * r.uniform(.75, 1.15) * math.cos(TAU * q / k + r.uniform(-.2, .2)), s * r.uniform(.6, 1.0) * math.sin(TAU * q / k)) for q in range(k)]
        e = st.empty("slab", (x, y, h(x, y) + s * .22))
        e.rotation_euler = (r.uniform(-.9, .9), r.uniform(-.7, .7), r.uniform(0, 6))
        v = [(a, b, -t / 2) for a, b in rim] + [(a * .97, b * .97, t / 2) for a, b in rim]
        o = st.mesh_obj("slabedge", v, [(q, (q + 1) % k, k + (q + 1) % k, k + q) for q in range(k)] + [tuple(range(k - 1, -1, -1))], im, False, e)
        st.mesh_obj("slabtop", [(a * .97, b * .97, t / 2 + .004) for a, b in rim], [tuple(range(k))], snow if i % 3 else im, False, e)


def _crew(ctx, loc, yaw, i, k=1.0, arms=((.4, .5), (.4, .5)), walk=None):
    """A sailor in a heavy 1930s hooded parka. walk=(dx, dy) keeps them trudging along."""
    col = ((.115, .075, .042), (.060, .066, .080), (.150, .110, .066), (.085, .052, .034))[i % 4]
    g = ice._parka(ctx, loc, yaw, k, arms, col)
    g = g[0] if isinstance(g, tuple) else g
    for f in range(0, ctx.frames + 3, 3):
        t = f / ctx.fps
        if walk:
            g.location = (loc[0] + walk[0] * t, loc[1] + walk[1] * t, loc[2] + .035 * abs(math.sin(t * 4.2 + i)))
            g.rotation_euler = (.10, .05 * math.sin(t * 4.2 + i), yaw)
            g.keyframe_insert("location", frame=f)
        else:
            g.rotation_euler = (.03 * math.sin(t * 1.1 + i), .015 * math.sin(t * .9 + i), yaw + .06 * math.sin(t * .7 + 2 * i))
        g.keyframe_insert("rotation_euler", frame=f)
    return g


def _rows(r, X, Y, a, n, spread=.8, L=6.0):
    return [(X + u * math.cos(a) - q * math.sin(a), Y + u * math.sin(a) + q * math.cos(a)) for u, q in ((r.uniform(-L, L), r.gauss(0, spread)) for _ in range(n))]


def bay_trapped(ctx):
    """October 1931, north of Alaska: the steamer locked fast in the pack ice, lamps lit, coal smoke streaming, her crew hauling sledges away across the frozen sea."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1931)
    sky._daysky((.050, .120, .300), (1.0, .66, .40), .85, .55)
    X, Y, A = 1.5, 9.2, -.52
    h = _pack(ridges=((X - 1, Y - 1.6, A, .7, 1.2), (0, 20, .1, 1.2, 1.6)))
    s = st.empty("ship", (X, Y, .15))
    s.rotation_euler = (.055, 0, A)
    _baychimo(s, .2, .55, True)
    top = Vector((X + 1.15 * math.cos(A), Y + 1.15 * math.sin(A), 5.2))
    _funnelsmoke(ctx, r, tuple(top))
    _slabs(r, h, [p for p in _rows(r, X - .3, Y - 1.75, A, 60, .42, 6.3)], 1.0)
    _slabs(r, h, [p for p in _rows(r, 0, 20, .1, 40, .8, 14)], 1.7)
    _slabs(r, h, [(3.6, .6), (4.1, .2), (-3.6, 1.5), (-4.0, 1.0), (3.3, .1)], .6)
    # the crew and two loaded sledges
    for q, (x0, y0, sp) in enumerate(((1.6, 3.4, -.26), (3.6, 4.6, -.24))):
        T = st.empty("team", (x0, y0, 0))
        e = st.empty("sledge", (.95, .10, 0), T)
        e.rotation_euler = (0, 0, math.pi / 2 + .12)
        togo._sled(e, True)
        for f in (0, F):
            T.location = (x0 + sp * f / fps, y0 - .10 * f / fps, h(x0, y0) + .02)
            T.keyframe_insert("location", frame=f)
        for i, (dx, dy) in enumerate(((-.75, -.12), (-1.30, .18))):
            g = _crew(ctx, (dx, dy, 0), -math.pi / 2 - .2, i + 2 * q, .88, ((.3, .7), (.3, .7)), (0, 0))
            g.parent = T
            st.tube("haul", [(dx + .1, dy, 1.0), (.0, .1, .55), (.25, .1, .30)], .012, _get("tentrope", (.24, .20, .13), (.44, .38, .26), (.85, .97)), T)
    race._snowfall(ctx, 160, wind=.6)
    st.light("SUN", (-7, -2.5, 2.9), (1.5, 6, 1), 3.4, (1, .68, .42), .02)
    st.light("AREA", (4.8, -4.8, 4.8), (.6, .2, .8), 230, (.55, .72, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 30, (1.5, 7.5, 2.2), 7)
    st.grade((.80, .66, .58), 22, 120, .22, .5, 1.0, .02)


def _roofsnow(w, d, mat, parent, s, nx=90, ny=46):
    """A night's snow lying on one side of a roof: even and thick, rounded over at the eaves, with a wavy edge."""
    v = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = (i / nx - .5) * w, (j / ny - .5) * d
            edge = min(w / 2 - abs(x), d / 2 - s * y) / .13          # how far in from the gables and the eaves; the ridge stays full
            up = math.sqrt(max(0, 1 - (1 - min(1, edge)) ** 2))
            out = .05 * st.fbm(x, s * 9, 2.2, 3, 4) * st.smooth((s * y / d - .2) / .3)
            v.append((x, y + s * out, -.02 + up * (.15 + .07 * st.fbm(x, y + s * 4, 1.5, 4, 11))))
    n = nx + 1
    f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(ny) for i in range(nx)]
    return st.mesh_obj("roofsnow", v, f, mat, True, parent)


def _skin(name, mat, path, x0, w, seed, k=30):
    """A caribou skin, flat and stiff with cold: a ragged hide with four leg flaps, laid along path, a list of (y, z)."""
    seg = [math.dist(a, b) for a, b in zip(path, path[1:])]
    L = sum(seg)

    def at(t):
        t *= L
        for (a, b), g in zip(zip(path, path[1:]), seg):
            if t <= g or b is path[-1]:
                q = min(1, t / g)
                return a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q
            t -= g
    N, v = k * 2, []
    for j in range(N + 1):
        t = j / N
        half = .33 * (st.smooth(t / .10) * st.smooth((1 - t) / .10)) ** .5 + .05 + .19 * (_bump(t, 0, .17, 0, .075) + _bump(t, 0, .84, 0, .075))
        for i in range(k + 1):
            a = i / k * 2 - 1
            half_ = half * w * (1 + .16 * st.fbm(t * 5, a > 0, 2.1, 4, seed))
            m = [at(max(0, min(1, t + h))) for h in (-.03, 0, .03)]          # soft folds, not sharp ones
            y, z = (sum(q[c] for q in m) / 3 for c in (0, 1))
            v.append((x0 + a * half_ + .06 * st.fbm(t * 3, 0, 1.3, 2, seed), y, z + .055 * st.fbm(a * 2, t * 4, 1.6, 4, seed) - .03 * a * a))
    n = k + 1
    o = st.mesh_obj(name, v, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(N) for i in range(k)], mat, True)
    q = o.modifiers.new("thick", "SOLIDIFY")
    q.thickness, q.offset = .035, 1
    return o


def _hut(e, door=.9):
    wood, snow = gs._planks("hutplank", (.085, .058, .038), (.240, .175, .120), .30), bpy.data.materials.get("snow") or ice._snow()
    board = _get("hutboard", (.110, .076, .048), (.300, .220, .150), (.85, .97), 2, .5, 14)
    W, D, H = 2.8, 2.2, 1.75
    for q in range(8):                                        # planks one by one
        z = .11 + q * .22
        for y in (-D / 2, D / 2):
            if y < 0:
                for x0, x1 in ((-W / 2, -.85), (-.15, W / 2)):
                    if x0 > -.5 and 4 <= q <= 5:
                        st.box("board", (.42, .06, .21), (.06, y, z), board, .008, parent=e)
                        st.box("board", (.42, .06, .21), (1.19, y, z), board, .008, parent=e)
                    else:
                        st.box("board", (x1 - x0, .06, .21), ((x0 + x1) / 2, y, z), board, .008, parent=e)
            else:
                st.box("board", (W, .06, .21), (0, y, z), board, .008, parent=e)
        for x in (-W / 2, W / 2):
            st.box("board", (.06, D, .21), (x, 0, z), board, .008, parent=e)
    st.box("pane", (.72, .02, .44), (.62, -D / 2 + .03, 1.10), st.glow("lampwindow", (1, .60, .24), 3.2), 0, parent=e)
    st.box("sash", (.03, .05, .44), (.62, -D / 2 - .01, 1.10), board, 0, parent=e)
    st.box("sash", (.72, .05, .03), (.62, -D / 2 - .01, 1.10), board, 0, parent=e)
    st.box("inside", (.70, .02, 1.7), (-.50, -D / 2 + .30, .85), st.glow("insideglow", (1, .52, .18), 1.5), 0, parent=e)
    o = st.box("hutdoor", (.70, .05, 1.70), (-.35, 0, 0), board, .01, parent=st.empty("doorhinge", (-.15, -D / 2 - .04, .86), e))
    o.parent.rotation_euler = (0, 0, door)
    for s in (-1, 1):
        st.box("roof", (W + .4, 1.45, .08), (0, s * .62, 2.08), wood, .01, (-s * .50, 0, 0), e)
        q = _roofsnow(W + .46, 1.50, snow, e, s)
        q.location, q.rotation_euler = (0, s * .62, 2.12), (-s * .50, 0, 0)
    for x in (-W / 2, W / 2):
        st.mesh_obj("gable", [(x, -D / 2, 1.78), (x, D / 2, 1.78), (x, 0, 2.38)], [(0, 1, 2)], board, False, e)
    st.tube("stovepipe", [(.85, .35, 1.9), (.85, .35, 2.5), (.85, .35, 2.95)], .075, _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4), e)
    for x, y, k in ((-1.5, -.9, .5), (1.6, -.8, .6), (1.5, .9, .8), (-1.7, .8, .7), (.6, -1.35, .35)):
        q = dr.ball("bank", 1, snow, (x, y, 0), e, 1, 24)
        q.scale = (k * 1.4, k, k * .7)
    return e


def bay_hut(ctx):
    """The crew's plank hut on the ice. show=storm: a howling night blizzard, the ship only a shadow behind. show=gone: the calm next morning, and where the ship lay there is only a ridge of ice."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(24)
    storm = ctx.p.get("show", "storm") == "storm"
    if storm:
        sky._daysky((.010, .016, .034), (.045, .062, .100), .9, .8)
    else:
        sky._daysky((.090, .190, .400), (1.0, .72, .56), .90, .35)
    h = _pack(ridges=((2.6, 13.5, -.3, 1.0, 1.9),), seed=6)
    e = _hut(st.empty("hut", (1.75, 3.1, .0)), 1.9)
    e.rotation_euler, e.scale = (0, 0, -.28), (1.12,) * 3
    q = st.light("POINT", (.62, -1.5, 1.05), (0, 0, 0), 60, (1, .58, .24), .25)
    q.parent, q.visible_camera, q.visible_glossy = e, False, False
    q = st.light("POINT", (-.5, -1.45, 1.0), (0, 0, 0), 70, (1, .55, .22), .25)
    q.parent, q.visible_camera, q.visible_glossy = e, False, False
    _slabs(r, h, _rows(r, 2.6, 13.5, -.3, 70, .75, 8), 1.4)
    _slabs(r, h, [(-3.4, 2.4), (-3.9, 2.0), (4.7, 1.0)], .6)
    crate = _get("cratewood", (.120, .082, .046), (.330, .240, .150), (.85, .97), 2, .5, 14)
    for x, y, z, k in ((-.35, 2.4, .2, .5), (-.75, 2.9, .2, .5), (-.45, 2.6, .66, .42)):
        st.box("crate", (k, k, k), (x, y, z), crate, .015, (0, 0, x * 2))
    if storm:
        s = st.empty("ship", (4.2, 16.0, .2))
        s.rotation_euler = (.05, 0, -.45)
        _baychimo(s, .2, .4, False)
        streak = dr.hide(st.box("gale", (.42, .008, .008), (0, 0, 0), st.glow("galesnow", (.62, .72, .88), .55), 0))
        for i in range(520):
            y = r.uniform(-4.5, 13)
            z0, sp, ph, k = r.uniform(.05, 6.5), r.uniform(9, 15), r.random(), r.uniform(.4, 1.1)
            if y < -1.6:                                      # none between the lens and Milo: up close one looks like a stick across his face
                continue
            o = dr.copy(streak, (0, y, z0), (0, .16, 0), k)
            o.visible_shadow = False
            W = 15 + max(0, y)
            T = W / sp
            t = -ph * T
            while t < F / fps + T:
                for u in (0, .999):
                    o.location = (-W / 2 + W * u, y, z0 - W * u * .13 + .8)
                    o.keyframe_insert("location", frame=(t + T * u) * fps)
                t += T
        dm = pg._smokemat("driftsnow", (.30, .36, .47), .30)
        puff = dr.hide(dr.ball("driftpuff", 1, dm, (0, 0, 0), None, 1, 22))
        for i in range(22):
            y, z0, ph, sp, k = r.uniform(2, 13), r.uniform(.2, 2.6), r.random(), r.uniform(.45, .8), r.uniform(.9, 1.9)
            o = dr.copy(puff, (0, y, z0), (0, 0, r.uniform(0, 6)), .01)
            o.visible_shadow = False
            for f in range(0, F + 3, 3):
                u = (f / fps * sp + ph) % 1
                o.location = (-9 + 19 * u, y, z0 + .4 * math.sin(u * 9 + i))
                g = st.smooth(u / .15) * st.smooth((1 - u) / .15)
                o.scale = (max(.001, 1.7 * k * g), max(.001, k * g), max(.001, .6 * k * g))
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("scale", frame=f)
        dr.flame(ctx, (-.1, 1.05, 1.30), .10, 40, None, 4)
        _crew(ctx, (.35, 1.35, h(.35, 1.35)), .6, 0, .92, ((2.2, .5), (.5, .9)))
        st.lathe("lantern", [(0, 0), (.10, 0), (.10, .04), (.07, .05), (.085, .22), (.05, .27), (0, .30)], dr.glass("lampglass", (1, .85, .6), 1.2), 20).location = (-.1, 1.05, 1.20)
        st.light("AREA", (-4.4, -4.6, 5.0), (.4, 1.0, .8), 190, (.50, .66, 1), 3).visible_glossy = False
        st.light("AREA", (4.8, -4.2, 5.2), (1.4, 2.6, 1.0), 150, (.60, .74, 1), 3).visible_glossy = False
        st.light("AREA", (1.0, 10.0, 7.5), (1.6, 3, 1.2), 420, (.44, .60, 1), 4).visible_glossy = False
        st.grade((.085, .110, .165), 7, 32, .62, .6, 1.0, .20)
    else:
        for i, (x, y, yaw, arms) in enumerate(((.0, 5.2, 2.8, ((.4, .5), (.4, .5))), (-.95, 5.9, 2.9, ((2.3, .5), (.4, .6))), (-2.0, 5.0, 2.6, ((.5, 1.0), (.5, 1.0))))):
            _crew(ctx, (x, y, h(x, y)), yaw, i, .94, arms)
        _funnelsmoke(ctx, r, (2.77, 3.21, 3.08), (.5, .1), 16, (.42, .42, .44))
        st.light("SUN", (6, 2.0, 2.7), (0, 4, .5), 3.0, (1, .72, .50), .02)
        st.light("AREA", (-4.6, -4.8, 4.8), (.4, .6, .8), 260, (.66, .80, 1), 3).visible_glossy = False
        st.grade((.88, .72, .66), 24, 120, .30, .5, 1.0, .0)
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.20), ctx.move, ctx.amount, F, 30, (1.5, 3.4, 1.6), 6)


def _aurora(ctx, r, n=3, y=60, z=14):
    """Curtains of green light, slowly folding."""
    F, fps = ctx.frames, ctx.fps
    m, n_, b = st.material("auroracurtain")
    g = n_.add("ShaderNodeSeparateXYZ", {0: n_.add("ShaderNodeTexCoord").outputs["Generated"]}).outputs
    co = n_.add("ShaderNodeTexCoord").outputs["Object"]
    mp = n_.add("ShaderNodeMapping", {"Vector": co, "Scale": (.55, .3, .03)})
    for f in (0, F):
        mp.inputs["Location"].default_value = (.35 * f / fps, 0, 0)
        mp.inputs["Location"].keyframe_insert("default_value", frame=f)
    ray = n_.add("ShaderNodeTexNoise", {"Vector": mp.outputs[0], "Scale": 1.0, "Detail": 7, "Roughness": .6}).outputs[0]
    al = n_.math("MULTIPLY", n_.math("MULTIPLY", n_.math("POWER", n_.math("SUBTRACT", 1, g[2]), 1.7), n_.add("ShaderNodeMapRange", {"Value": g[2], "From Min": 0, "From Max": .10}).outputs[0]), n_.add("ShaderNodeMapRange", {"Value": ray, "From Min": .30, "From Max": .72}).outputs[0])
    ends = n_.add("ShaderNodeMapRange", {"Value": n_.math("ABSOLUTE", n_.math("SUBTRACT", g[0], .5)), "From Min": .5, "From Max": .3}).outputs[0]
    n_.link(n_.add("ShaderNodeMixShader", {0: n_.math("MULTIPLY", n_.math("MULTIPLY", al, ends), .85), 1: n_.add("ShaderNodeBsdfTransparent").outputs[0], 2: n_.add("ShaderNodeEmission", {"Color": n_.ramp(g[2], [(.0, (.10, .95, .45)), (.45, (.06, .62, .52)), (.85, (.30, .16, .62))]), "Strength": .75}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    for k in range(n):
        N, v = 120, []
        for i in range(N + 1):
            u = i / N
            x = -44 + 88 * u
            yy = y + 7 * k + 4.5 * math.sin(u * 7 + 2 * k) + 2.2 * math.sin(u * 17 + k)
            zz = z + 3.2 * k + 2.0 * math.sin(u * 5 + 1.3 * k)
            v += [(x, yy, zz), (x + 1.5, yy, zz + 13 + 4 * math.sin(u * 9 + k))]
        o = st.mesh_obj("aurora", v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(N)], m, True)
        o.visible_shadow = False


def bay_ghost(ctx):
    """Night in the Beaufort Sea: no lamps, no smoke, no crew. The rusting, ice-hung ship slides past between the floes under the northern lights."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(38)
    st.world_stars(.8, (.004, .010, .022))
    _aurora(ctx, r)
    gs._ocean(ctx, 0, 5, .16, .5, (.004, .014, .022), (.030, .085, .105), .10, size=110, res=16)
    snow, im = ice._snow(), ice._ice("floeice", .06, (.030, .20, .30), (.45, .70, .80), .8)[0]
    bl._floe(ctx, -.9, -2.6, 3.1, 3, snow, im, False)
    for i, (x, y, w) in enumerate(((4.4, .4, 1.4), (-4.6, 3.2, 1.6), (.2, 3.4, .8), (5.6, 4.2, 1.5), (-3.4, 7.0, 1.5), (-7.6, 12, 2.6), (8.4, 15, 2.6), (-1.0, 17, 2.4), (5.0, 22, 3.4), (-9.5, 24, 3.6), (3.0, .9, .5), (-2.4, 4.6, .6), (2.4, 4.4, .9), (-14, 34, 6), (3, 36, 7), (15, 33, 6))):
        bl._floe(ctx, x, y, w, i + 5, snow, im)
    s = st.empty("ship", (0, 0, 0))
    _baychimo(s, .9, 1.0, False)
    for f in range(0, F + 4, 4):
        t = f / fps
        s.location = (2.9 - .20 * t, 10.2 - .05 * t, -.05 + .035 * math.sin(t * .8))
        s.rotation_euler = (.07 + .022 * math.sin(t * .7), .010 * math.sin(t * .9), -.50 + .006 * t)
        s.keyframe_insert("location", frame=f)
        s.keyframe_insert("rotation_euler", frame=f)
    fogm = pg._smokemat("seafog", (.12, .22, .27), .16)
    puff = dr.hide(dr.ball("fogpuff", 1, fogm, (0, 0, 0), None, 1, 24))
    for i in range(20):
        x, y, k, sp = r.uniform(-9, 10), r.uniform(6.5, 19), r.uniform(1.4, 2.8), r.uniform(.1, .3)
        o = dr.copy(puff, (x, y, .25), (0, 0, r.uniform(0, 6)), 1)
        o.scale, o.visible_shadow = (2.2 * k, k, .32 * k), False
        for f in (0, F):
            o.location.x = x + sp * f / fps
            o.keyframe_insert("location", frame=f)
    q = st.light("SUN", (-6, -1.5, 6), (2, 9, 1), 1.5, (.62, .82, 1), .03)
    st.light("AREA", (-5.5, 4.0, 8.5), (2.0, 10, 2.0), 1500, (.30, 1, .72), 6).visible_glossy = False
    st.light("AREA", (-4.4, -4.8, 4.8), (-.2, -.6, .8), 190, (.70, .86, 1), 3).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (.8, .6, .6), 170, (.40, .95, .82), 3).visible_glossy = False
    race._snowfall(ctx, 90, wind=.25)
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.75), ctx.move, ctx.amount, F, 29, (2.0, 9, 2.4), 7)
    st.grade((.035, .080, .095), 20, 90, .45, .65, .95, .12)


def bay_floe(ctx):
    """Spring 1932: squeezed up out of the sea, the whole ship sits high on the ice, leaning; far below, a traveller stops with a dog sled and stares."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1932)
    sky._daysky((.040, .140, .400), (1.0, .70, .46), .92, .40)
    X, Y, A = 1.75, 9.6, -.44

    def mound(x, y):
        a = (x - X) * math.cos(A) + (y - Y) * math.sin(A)
        b = -(x - X) * math.sin(A) + (y - Y) * math.cos(A)
        return 1.55 * st.smooth((1.0 - math.hypot(a / 7.2, b / 3.4) - .16 * st.fbm(x, y, 2.2, 5, 3)) / .28)
    snow = ice._snow()
    base = lambda x, y: .10 * st.fbm(x * .55, y, 1.5, 6, 2) * (1 - _bump(x, y, -1.1, -2.5, 1.8)) + 1.1 * max(0, st.fbm(x, y, 5, 6, 4)) * st.smooth((y - 24) / 12)
    h = lambda x, y: base(x, y) + mound(x, y)
    st.terrain("packice", 120, 520, h, snow, (0, 46))
    s = st.empty("ship", (X, Y, 1.75))
    s.rotation_euler = (.16, -.05, A)
    _baychimo(s, .7, .9, False)
    for f in range(0, F + 6, 6):
        s.rotation_euler = (.16 + .002 * math.sin(f / fps * 1.3), -.05, A)
        s.keyframe_insert("rotation_euler", frame=f)
    edge = []
    for i in range(110):
        a = r.uniform(math.pi * .92, TAU + .25)
        p, q = 6.9 * math.cos(a) * r.uniform(.86, 1.06), 3.2 * math.sin(a) * r.uniform(.84, 1.10)
        edge.append((X + p * math.cos(A) - q * math.sin(A), Y + p * math.sin(A) + q * math.cos(A)))
    _slabs(r, h, edge, 1.25)
    _slabs(r, h, [(-3.6, 1.8), (-4.1, 1.2), (4.6, 1.2)], .6)
    e = st.empty("dogsled", (2.0, 2.5, h(2.0, 2.5) + .02))
    e.rotation_euler = (0, 0, 1.25)
    togo._sled(e, True)
    for i in range(6):
        x, y = .75 - .62 * (i // 2) - .05, 2.28 + .42 * (i % 2) - .20 * (i // 2)
        togo._dog(ctx, (x, y, h(x, y)), math.pi / 2 + .32 + r.uniform(-.2, .2), .92, ('togo', 'grey', 'red', 'balto', 'togo', 'grey')[i], i, "stand", True, False, None, False, 3.0)
    _crew(ctx, (2.75, 1.75, h(2.75, 1.75)), 2.9, 2, .95, ((2.4, .5), (.4, .6)))
    race._snowfall(ctx, 80, wind=.3)
    st.light("SUN", (-7, -3.5, 3.4), (1.5, 6, 1), 3.5, (1, .76, .50), .02)
    st.light("AREA", (4.8, -4.8, 4.8), (.6, .2, .8), 230, (.58, .74, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.85), ctx.move, ctx.amount, F, 29, (1.6, 6.5, 2.6), 7)
    st.grade((.84, .72, .60), 24, 120, .28, .5, 1.0, .0)


def bay_deck(ctx):
    """On board: a snowed-in deck with nobody on it. Icicles on every rail, an open hold with furs and ore sacks, and the wheel turning a little by itself."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(10)
    sky._daysky((.110, .150, .200), (.52, .56, .60), .80, .7)
    snow, im = ice._snow(), ice._ice("rimice", .06, (.20, .40, .55), (.70, .86, .95), 1.6)[0]
    plank = gs._planks("icedplank", (.060, .048, .038), (.190, .160, .130), .22)
    rust, white, steel = _get("rustiron", (.060, .026, .014), (.215, .098, .046), (.7, .95), 2.2, .7, 12), _get("shipwhite9", (.27, .20, .14), (.56, .52, .46), (.5, .75), 1.6, .4, 8), _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4)
    HX, HY = 1.75, 1.5                                        # the open hatch
    for x0, x1, y0, y1 in ((-7, HX - 1.25, -9, 9), (HX + 1.25, 8, -9, 9), (HX - 1.25, HX + 1.25, -9, HY - 1.0), (HX - 1.25, HX + 1.25, HY + 1.0, 9)):
        st.box("deckfloor", (x1 - x0, y1 - y0, .12), ((x0 + x1) / 2, (y0 + y1) / 2, -.06), plank, 0)
    drift = lambda x, y: -.02 + .30 * (st.fbm(x, y, 1.7, 5, 5) + .02) * (1 - _bump(x, y, -1.1, -2.5, 1.5)) + .03 + .55 * st.smooth((y - 3.6) / 1.4) * (.5 + .5 * st.fbm(x, y, 2.4, 3, 8)) + .5 * st.smooth((abs(x - .8) - 4.0) / 1.2)
    N = 220
    v = [(-6.5 + 14 * i / N, -6 + 11.5 * j / N, drift(-6.5 + 14 * i / N, -6 + 11.5 * j / N)) for j in range(N + 1) for i in range(N + 1)]
    fc = []
    for j in range(N):
        for i in range(N):
            a = j * (N + 1) + i
            x, y, z = v[a]
            if abs(x - HX) < 1.42 and abs(y - HY) < 1.16:
                continue
            if max(v[a][2], v[a + 1][2], v[a + N + 1][2], v[a + N + 2][2]) > -.06:
                fc.append((a, a + 1, a + N + 2, a + N + 1))
    st.mesh_obj("snowdrift", v, fc, snow, True)
    for s in (-1, 1):                                         # hatch coaming and what is left in the hold
        st.box("coaming", (2.7, .12, .55), (HX, HY + s * 1.06, .22), rust, .015)
        st.box("coaming", (.12, 2.2, .55), (HX + s * 1.31, HY, .22), rust, .015)
        q = dr.ball("sill", 1, snow, (HX, HY + s * 1.06, .50 if s > 0 else .445), None, 1, 24)
        q.scale = (1.3, .10, .06)
    st.box("holdfloor", (2.6, 2.2, .1), (HX, HY, -1.0), plank, 0)
    for s in (-1, 1):
        st.box("holdwall", (2.6, .06, 1.1), (HX, HY + s * 1.02, -.5), rust, 0)
        st.box("holdwall", (.06, 2.1, 1.1), (HX + s * 1.27, HY, -.5), rust, 0)
    fur = [_get("furpile%d" % i, a, b, (.9, 1), 7, 1.0, 38) for i, (a, b) in enumerate((((.070, .042, .024), (.240, .155, .090)), ((.200, .160, .120), (.460, .390, .310)), ((.040, .036, .036), (.140, .125, .120))))]
    sack = _get("oresack", (.180, .135, .080), (.400, .315, .205), (.85, .97), 4, .7, 26)
    for i in range(9):                                        # what the writer found: caribou skins, stacked in the hold and hanging over its edge
        z, x = -.30 + .065 * i, HX + r.uniform(-.45, .45)
        _skin("skin", fur[i % 3], [(HY - .75, z), (HY, z + .05), (HY + .85, z + .02)], x, r.uniform(1.1, 1.5), i)
    for i, (x, w, low) in enumerate(((-.62, 1.05, .02), (.38, 1.2, .10))):
        _skin("skin", fur[(1, 0)[i]], [(HY + .30, .30), (HY - .80, .42), (HY - 1.00, .57), (HY - 1.15, .56), (HY - 1.20, .40), (HY - 1.24, low + .06), (HY - 1.42, low)], HX + x, w, 20 + i)
    for i, (x, y, z) in enumerate(((-.75, -.55, -.62), (-.2, -.62, -.60), (.4, -.58, -.62), (.9, -.45, -.60), (-.45, -.55, -.22), (.12, -.60, -.20), (.72, -.52, -.22))):
        o = dr.ball("sack", 1, sack, (HX + x, HY + y, z), None, 1, 24)
        o.scale, o.rotation_euler = (.32, .24, .24), (0, r.uniform(-.2, .2), r.uniform(-.4, .4))
    cover = gs._wood("deckwood", (.080, .062, .044), (.215, .175, .130))
    for i in range(3):
        st.box("hatchboard", (.40, 2.0, .07), (HX + 1.75 + .16 * i, HY - .3 + .2 * i, .16 + .08 * i), cover, .01, (0, .10 * i, .3 + .2 * i))
    # the bridge front behind, windows black, one door swinging
    st.box("bridge", (6.4, 1.6, 2.7), (.9, 5.6, 1.35), white, .04)
    st.box("wheelhouse", (4.0, 1.5, 1.9), (.9, 5.7, 3.75), white, .04)
    st.box("wing", (7.4, 1.9, .12), (.9, 5.5, 2.76), white, .02)
    st.box("wheelroof", (4.5, 2.0, .10), (.9, 5.65, 4.76), white, .02)
    dark = _get("shipglass", (.008, .012, .018), (.030, .040, .052), (.06, .16), 2, .02)
    for i in range(5):
        if i != 2:
            st.box("window", (.60, .04, .80), (-.70 + i * .80, 4.94, 3.95), dark, .01)
        st.tube("frame", [(-.70 + i * .80 + a, 4.92, 3.95 + b) for a, b in ((-.32, -.42), (.32, -.42), (.32, .42), (-.32, .42), (-.32, -.42))], .028, steel)
    st.box("window", (.60, .04, .80), (.90, 5.40, 3.95), dark, .01)
    W = st.empty("wheel", (.90, 4.86, 3.92))
    wd = _get("wheelwood", (.090, .040, .018), (.270, .130, .062), (.35, .55), 4, .3)
    st.tube("rim", [(.27 * math.cos(TAU * i / 32), 0, .27 * math.sin(TAU * i / 32)) for i in range(33)], .026, wd, W)
    for i in range(8):
        a = TAU * i / 8
        st.tube("spoke", [(0, 0, 0), (.18 * math.cos(a), 0, .18 * math.sin(a)), (.37 * math.cos(a), 0, .37 * math.sin(a))], .016, wd, W)
    dr.swing(W, ctx, .35, .7, 0, 1)
    for x in (-1.6, 3.4):
        for i in range(2):
            o = st.lathe("portring", [(.13, 0), (.18, 0), (.18, .05), (.13, .05), (.13, 0)], steel, 28)
            o.location, o.rotation_euler = (x + .7 * i, 4.78, 1.65), (math.pi / 2, 0, 0)
            o = st.lathe("portdark", [(0, 0), (.135, 0)], dark, 28)
            o.location, o.rotation_euler = (x + .7 * i, 4.77, 1.65), (math.pi / 2, 0, 0)
    D = st.empty("doorhinge", (.45, 4.77, 1.05))
    st.box("doorway", (.92, .04, 1.96), (.90, 4.785, 1.02), _get("aperture", (.004, .004, .005), (.012, .012, .014), (.7, .9)), 0)
    st.box("shipdoor", (.90, .06, 1.94), (.45, 0, 0), white, .02, parent=D)
    dr.swing(D, ctx, .30, 1.1, 0, 2, base=-1.25)
    # mast with boom, rails, rope, icicles everywhere
    st.tube("mast", [(-2.55, 3.4, 0), (-2.55, 3.4, 4), (-2.5, 3.4, 9)], .20, cover)
    st.tube("boom", [(-2.4, 3.3, 1.7), (-.4, 2.9, 3.6), (1.6, 2.5, 5.6)], .10, cover)
    B = st.empty("fall", (1.6, 2.5, 5.55))
    st.tube("fallrope", [(0, 0, 0), (0, 0, -1.0), (0, 0, -2.0)], .018, _get("tentrope", (.24, .20, .13), (.44, .38, .26), (.85, .97)), B)
    st.tube("hook", [(0, 0, -2.0), (.10, 0, -2.12), (.05, 0, -2.28), (-.09, 0, -2.22)], .028, steel, B)
    dr.swing(B, ctx, .10, 1.3, 0, 1)
    dr.swing(B, ctx, .06, 1.0, 1, 0)
    for s in (-1, 1):
        x = .8 + s * 4.6
        for z in (.55, .95, 1.3):
            st.tube("rail", [(x, y, z) for y in (-6, -3, 0, 3, 5)], .035, steel)
        for y in range(-5, 6):
            st.tube("post", [(x, y, 0), (x, y, .7), (x, y, 1.32)], .04, steel)
    ic = dr.hide(st.lathe("icicle", [(0, -1), (.020, -.72), (.046, -.30), (.07, 0), (0, .03)], im, 10))

    def hang(x, y, z, l_):
        dr.copy(ic, (x, y, z), (0, 0, r.uniform(0, 6)), (l_ * .8, l_ * .8, l_))
    for i in range(130):
        hang(.9 + r.uniform(-3.6, 3.6), 4.55, 2.71, r.uniform(.12, .62))
    for i in range(80):
        hang(.9 + r.uniform(-2.2, 2.2), 4.66, 4.72, r.uniform(.10, .5))
    for i in range(70):
        u = r.random()
        hang(-2.4 + 4.0 * u, 3.3 - .8 * u, 1.62 + 3.9 * u, r.uniform(.10, .42))
    for i in range(120):
        s = r.choice((-1, 1))
        hang(.8 + s * 4.6, r.uniform(-5, 5), r.choice((.52, .92, 1.27)), r.uniform(.08, .28))
    for i in range(26):
        q = dr.ball("snowcap", 1, snow, (.9 + r.uniform(-3.4, 3.4), 5.4 + r.uniform(-.6, .5), 2.86), None, 1, 20)
        q.scale = (r.uniform(.3, .7), r.uniform(.3, .5), .12)
    race._snowfall(ctx, 240, wind=.5, size=.018)
    st.light("SUN", (-5, -5, 7), (1.5, 2, 0), 2.2, (.88, .94, 1), .05)
    st.light("AREA", (-3.6, -4.6, 4.4), (.2, .4, .8), 170, (1, .90, .78), 2.4).visible_glossy = False
    st.light("AREA", (4.4, -2.0, 5.2), (HX, HY, -.3), 260, (.70, .86, 1), 2.2).visible_glossy = False
    st.camera((-.5, -7.4, 3.5), (.35, 1.7, 1.75), ctx.move, ctx.amount, F, 27, (1.7, 1.6, .8), 6)
    st.grade((.58, .64, .70), 9, 45, .30, .5, 1.0, .10)


def bay_mirage(ctx):
    """A still, golden Arctic evening. On the far edge of the ice sits the ghost ship, and above it in the shimmering air hangs a second one, upside down."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1933)
    sky._daysky((.090, .150, .330), (1.0, .64, .40), .92, .22)
    gs._ocean(ctx, -.02, 2, .03, .2, (.020, .050, .075), (.090, .150, .180), 0, size=140, res=14)
    snow, im = ice._snow(), ice._ice("floeice", .06, (.030, .20, .30), (.45, .70, .80), .8)[0]
    bl._floe(ctx, -.9, -2.6, 3.1, 3, snow, im, False)
    for i, (x, y, w) in enumerate(((4.4, .2, 1.4), (-4.6, 3.0, 1.6), (1.4, 4.2, 1.0), (5.2, 5.4, 1.5), (-3.0, 7.4, 1.5), (-7.0, 11, 2.4), (6.6, 11, 2.2), (0.6, 11.5, 1.4), (3.0, 1.2, .5), (-2.4, 4.4, .6))):
        bl._floe(ctx, x, y, w, i + 5, snow, im)
    Y = 21.0
    e = st.empty("farpack", (0, 0, 0))
    v, N = [], 260
    for j, yy in enumerate((Y - 3.4, Y - 2.6, Y - 1, Y + 6, Y + 30)):
        for i in range(N + 1):
            x = -45 + 90 * i / N
            v.append((x, yy + (.8 * st.fbm(x, 0, 2.2, 5, 2) if j < 2 else 0), (-.1, .32, .42, .5, .6)[j] + (.25 * st.fbm(x, j * 3, 1.4, 5, 4) if j else 0)))
    st.mesh_obj("farice", v, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(4) for i in range(N)], snow, True, e)
    _slabs(r, lambda x, y: .35, [(r.uniform(-16, 18), Y + r.uniform(-1.6, 2.5)) for _ in range(80)], 1.3)
    s = st.empty("ship", (2.1, Y, .55))
    s.rotation_euler = (.03, 0, -.30)
    _baychimo(s, .8, .4, False)
    # the mirage: the same ship on its head, thinned to blue-gold haze, wavering
    names = {o.name for o in bpy.data.objects}
    g = st.empty("mirageship", (0, 0, 0))
    q = st.empty("mirageturn", (0, 0, 0), g)
    q.rotation_euler = (-.03, 0, -.30)
    _baychimo(q, .8, 0, False)
    new = [o for o in bpy.data.objects if o.name not in names and o.type in ("MESH", "CURVE")]
    m, n, b = st.material("miragehaze")
    z = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Position"]}).outputs[2]
    wav = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": n.add("ShaderNodeNewGeometry").outputs["Position"], "Scale": (.12, .05, 2.6)}).outputs[0], "Scale": 1, "Detail": 4}).outputs[0]
    al = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": z, "From Min": 5.6, "From Max": 13.2, "To Min": .30, "To Max": .60}).outputs[0], n.add("ShaderNodeMapRange", {"Value": wav, "From Min": .34, "From Max": .56, "To Min": .55, "To Max": 1}).outputs[0])
    n.link(n.add("ShaderNodeMixShader", {0: al, 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: n.add("ShaderNodeEmission", {"Color": (.17, .15, .21, 1), "Strength": 1.0}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    for o in new:
        o.visible_shadow = o.visible_glossy = False
        for sl in o.material_slots:
            sl.link = "OBJECT"
            sl.material = m
    for f in range(0, F + 3, 3):
        t = f / fps
        g.location = (2.1 + .04 * math.sin(t * 1.7), Y + 2, 13.0 + .05 * math.sin(t * 1.1))
        g.scale = (1, 1, -(1.0 + .035 * math.sin(t * 2.1)))
        g.keyframe_insert("location", frame=f)
        g.keyframe_insert("scale", frame=f)
    st.light("SUN", (-8, -2.5, 2.6), (1.5, 8, 1), 3.2, (1, .66, .40), .02)
    st.light("AREA", (4.8, -4.8, 4.8), (.6, .2, .8), 230, (.60, .72, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.75), ctx.move, ctx.amount, F, 30, (2.0, 18, 4), 8)
    st.grade((.92, .66, .50), 20, 80, .30, .5, 1.0, .0)


ALL = (bay_trapped, bay_hut, bay_ghost, bay_floe, bay_deck, bay_mirage)
LOW = ((1, .74, .50), (.56, .70, 1), 1.0)
SETS = {
    "bay_trapped": dict(hero=(1.5, 8.0, 2.2), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.5, 8.0, 3.0), outfit="none", act="point", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.45), 30), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=LOW),
    "bay_hut": dict(hero=(1.6, 3.4, 1.6), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.6, 4.0, 2.2), outfit="none", act="brace", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.20), 30), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=((.78, .86, 1), (.52, .66, 1), .85)),
    "bay_ghost": dict(hero=(2.0, 9.5, 2.4), at=(-1.10, -2.5, None), scale=.80, yaw=28, look=(2.0, 9.5, 3.2), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.75), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=((.74, .90, 1), (.30, .90, .72), .85)),
    "bay_floe": dict(hero=(1.6, 7.5, 3.0), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.6, 7.5, 3.8), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.85), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=LOW),
    "bay_deck": dict(hero=(1.7, 1.6, .6), at=(-1.15, -2.0, 0), scale=.80, yaw=28, look=(1.7, 1.6, .8), outfit="none", act="lean_in", cam=((-.5, -7.4, 3.5), (.35, 1.7, 1.75), 27), calm=.35, front=dict(at=(-.85, -2.7, 0), yaw=0), light=((1, .92, .82), (.66, .80, 1), .95)),
    "bay_mirage": dict(hero=(2.0, 18, 6), at=(-1.10, -2.5, None), scale=.80, yaw=28, look=(2.0, 18, 8), outfit="none", act="point", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.75), 30), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=LOW),
}
