"""The Nazca cat. A giant cat hiding on a desert hillside in Peru, the plain covered in drawings seen from a lookout, the people who made lines by moving stones, a weaver putting cats into cloth, and drones finding hundreds more at dusk."""
import math
import random

import bpy
import numpy as np

import dressing as dr
import scenes_derin as de
import scenes_falls as fa
import scenes_ghost as gs
import scenes_longyou as ly
import scenes_sky as sky
import studio as st

TAU = math.tau
_get, _bump = fa._get, fa._bump


# ---------------------------------------------------------------- drawings: lists of strokes, each a list of (across, up)
def _curve(pts, n=9):
    """A smooth line through the points."""
    p = np.array([pts[0], *pts, pts[-1]], float)
    o = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=False):
            o.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(o + [p[-1]])


def _ring(x, y, r, k=1.0, n=28):
    t = np.linspace(0, TAU, n)
    return np.stack([x + r * np.cos(t), y + r * k * np.sin(t)], -1)


def _cat():
    """The hillside cat: body in profile, face turned to you, tail in the air. About 10.5 by 6.5."""
    return [_curve([(1.0, 4.1), (.92, 3.2), (1.3, 2.45), (2.1, 2.15), (2.95, 2.4), (3.35, 3.1), (3.28, 4.1)]), np.array([(1.0, 4.1), (1.05, 5.15), (1.62, 4.52)]), _curve([(1.62, 4.52), (2.15, 4.62), (2.68, 4.52)]), np.array([(2.68, 4.52), (3.25, 5.15), (3.28, 4.1)]),
            _ring(1.68, 3.62, .30), _ring(2.62, 3.62, .30), _ring(1.68, 3.62, .07, 1, 9), _ring(2.62, 3.62, .07, 1, 9), np.array([(1.98, 3.12), (2.32, 3.12), (2.15, 2.92), (1.98, 3.12)]), _curve([(1.72, 2.72), (1.95, 2.60), (2.15, 2.78), (2.36, 2.60), (2.60, 2.72)]),
            _curve([(3.30, 3.75), (4.2, 4.12), (5.6, 4.05), (7.2, 4.25), (8.6, 4.0), (9.35, 3.2), (9.42, 2.2), (9.15, 1.2), (9.2, .25)]), _curve([(2.95, 2.35), (3.2, 1.6), (3.15, .30), (3.75, .22), (3.95, 1.5), (4.5, 1.75)]), _curve([(4.5, 1.75), (4.65, .35), (5.25, .28), (5.35, 1.7), (6.4, 1.62), (7.3, 1.75)]),
            _curve([(7.3, 1.75), (7.45, .35), (8.02, .28), (8.15, 1.5)]), _curve([(8.15, 1.5), (8.45, 1.2), (8.6, .25), (9.2, .25)]), _curve([(9.05, 3.72), (9.9, 4.2), (10.5, 5.1), (10.35, 6.0), (9.65, 6.25), (9.15, 5.75), (9.4, 5.25)]), _curve([(4.9, 3.95), (5.05, 3.4), (4.9, 2.9)]), _curve([(6.1, 4.0), (6.25, 3.4), (6.1, 2.85)]), _curve([(7.4, 4.15), (7.55, 3.5), (7.4, 2.9)])]


def _bird():
    """A hummingbird: long bill, fan of wings, fan tail. About 10 by 7."""
    s = [np.array([(0, 3.5), (3.6, 3.62), (3.6, 3.42), (0, 3.5)]), _curve([(3.6, 3.62), (3.95, 3.95), (4.4, 3.9), (4.7, 3.7)]), _curve([(3.6, 3.42), (4.0, 3.05), (4.6, 3.1)])]
    for q in (1, -1):
        w = []
        for i in range(8):
            x0, x1 = 4.7 + .22 * i, 4.6 + .42 * i
            L = 2.9 - .22 * i
            w += [(x0, 3.5 + .22 * q), (x1, 3.5 + q * L), (x1 + .20, 3.5 + q * L), (x0 + .18, 3.5 + .24 * q)]
        s.append(np.array(w, float))
    s += [np.array([(6.6, 3.72), (7.7, 3.7)]), np.array([(6.6, 3.28), (7.7, 3.3)])]
    t = []
    for i in range(6):
        a = -.55 + .22 * i
        t += [(7.7, 3.3 + .08 * i), (7.7 + 2.4 * math.cos(a), 3.5 + 2.4 * math.sin(a)), (7.7 + 2.4 * math.cos(a + .10), 3.5 + 2.4 * math.sin(a + .10)), (7.7, 3.34 + .08 * i)]
    return s + [np.array(t, float)]


def _monkey():
    """A monkey with a great spiral tail. About 9 by 7."""
    a = np.linspace(0, 6.6 * math.pi, 130)
    r = 1.95 - 1.72 * a / a[-1]
    tail = np.stack([7.0 + r * np.cos(a + 3.6), 4.2 + r * np.sin(a + 3.6)], -1)
    return [tail, _curve([(5.27, 3.35), (4.9, 2.6), (4.0, 2.5), (3.1, 3.0), (2.6, 3.7)]), _curve([(5.27, 3.35), (4.8, 4.0), (3.9, 4.3), (3.1, 4.4)]), _ring(2.35, 4.35, .62), _ring(1.80, 4.95, .22), _ring(2.9, 5.0, .22), _curve([(3.1, 3.1), (2.3, 2.4), (1.5, 2.5), (1.0, 3.1), (.6, 2.9)]), _curve([(1.0, 3.1), (.7, 3.4), (1.1, 3.5)]), _curve([(3.5, 4.35), (2.9, 5.7), (2.0, 6.1), (1.5, 5.8)]), _curve([(4.6, 2.5), (4.2, 1.4), (4.6, .6), (3.9, .4)]), _curve([(4.95, 2.65), (5.3, 1.5), (5.8, .8), (5.2, .4)])]


def _spider():
    """A spider seen from above. About 7 by 7."""
    s = [_ring(3.5, 2.5, .95, 1.15), _ring(3.5, 4.1, .52), _ring(3.5, 4.85, .30)]
    for q in (1, -1):
        for i, (dx, dy, ex, ey) in enumerate(((1.5, 1.4, 2.0, 2.9), (2.1, .6, 2.9, 1.5), (2.1, -.5, 2.9, -1.4), (1.5, -1.3, 1.9, -3.2))):
            s.append(_curve([(3.5 + q * .45, 4.05 - .12 * i), (3.5 + q * dx, 4.0 + dy), (3.5 + q * ex, 4.0 + ey)]))
    return s


def _person():
    """A little figure with rays on its head and arms up. About 3 by 5."""
    return [_ring(1.5, 3.7, .55, 1.05), _ring(1.3, 3.75, .08, 1, 8), _ring(1.7, 3.75, .08, 1, 8), np.array([(1.1, 3.1), (.95, 1.5), (2.05, 1.5), (1.9, 3.1)]), np.array([(1.05, 2.9), (.3, 2.6), (.1, 3.4)]), np.array([(1.95, 2.9), (2.7, 2.6), (2.9, 3.4)]), np.array([(1.2, 1.5), (1.15, .3), (.8, .3)]), np.array([(1.8, 1.5), (1.85, .3), (2.2, .3)])] + [np.array([(1.5 + .6 * math.sin(a), 3.75 + .6 * math.cos(a)), (1.5 + 1.05 * math.sin(a), 3.75 + 1.05 * math.cos(a))]) for a in (-.9, -.45, 0, .45, .9)]


def _orca():
    """A killer whale. About 7 by 3.5."""
    return [_curve([(.2, 1.6), (1.2, 2.5), (2.8, 2.8), (4.6, 2.3), (6.0, 1.7)]), _curve([(.2, 1.6), (1.4, .9), (3.0, .8), (4.8, 1.3), (6.0, 1.5)]), np.array([(6.0, 1.7), (6.9, 2.7), (6.5, 1.6), (6.9, .6), (6.0, 1.5)]), np.array([(2.6, 2.8), (3.1, 3.7), (3.6, 2.65)]), _ring(1.35, 1.95, .17, 1, 12), np.array([(.25, 1.55), (.9, 1.5), (1.4, 1.3)]), np.array([(2.6, .85), (2.9, .1), (3.4, .9)])]


def _dist(x, y, strokes):
    """Distance from every point of a grid to the nearest stroke."""
    d = np.full(x.shape, 99.0)
    for s in strokes:
        lo, hi = s.min(0) - .6, s.max(0) + .6
        m = (x > lo[0]) & (x < hi[0]) & (y > lo[1]) & (y < hi[1])
        if not m.any():
            continue
        px, py, q = x[m], y[m], d[m]
        for a, b in zip(s[:-1], s[1:]):
            v = b - a
            t = np.clip(((px - a[0]) * v[0] + (py - a[1]) * v[1]) / max(1e-9, v @ v), 0, 1)
            q = np.minimum(q, np.hypot(px - a[0] - t * v[0], py - a[1] - t * v[1]))
        d[m] = q
    return d


def _place(strokes, x, y, k, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)
    return [np.stack([x + k * (p[:, 0] * c - p[:, 1] * s), y + k * (p[:, 0] * s + p[:, 1] * c)], -1) for p in strokes]


def _pampa(name="pampa", glow=None):
    """Desert floor: a skin of rust-dark pebbles over pale yellow-grey earth. The "line" attribute (strength, heaped edge) uncovers the earth. glow: lines shine this colour."""
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .6, "Detail": 10, "Roughness": .66}).outputs[0]
    f = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 14, "Detail": 7, "Roughness": .7}).outputs[0]
    peb = n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 17})
    s = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeAttribute", attribute_name="line").outputs["Vector"]})
    k = n.math("ADD", n.math("MULTIPLY", a, .55), n.math("MULTIPLY", f, .45))
    dark = n.ramp(k, [(.34, (.090, .042, .026)), (.52, (.215, .112, .070)), (.68, (.360, .215, .140))])
    dark = n.add("ShaderNodeMix", {0: n.math("MULTIPLY", n.math("GREATER_THAN", n.add("ShaderNodeSeparateXYZ", {0: peb.outputs["Color"]}).outputs[0], .62), .55), 6: dark, 7: (.075, .040, .030, 1)}, data_type="RGBA").outputs[2]
    pale = n.ramp(k, [(.36, (.440, .340, .215)), (.66, (.740, .620, .430))])
    e = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", s.outputs[0], n.math("MULTIPLY", n.math("SUBTRACT", f, .5), .8)), "From Min": .30, "From Max": .70}).outputs[0]
    e = n.math("MULTIPLY", e, s.outputs[2])
    col = n.add("ShaderNodeMix", {0: e, 6: dark, 7: pale}, data_type="RGBA").outputs[2]
    col = n.add("ShaderNodeMix", {0: n.math("MULTIPLY", s.outputs[1], .6), 6: col, 7: (.080, .040, .028, 1)}, data_type="RGBA").outputs[2]
    n.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .95
    h = n.math("SUBTRACT", n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", 1.0, peb.outputs["Distance"]), n.math("SUBTRACT", 1.0, n.math("MULTIPLY", e, .8))), f), n.math("MULTIPLY", e, .5))
    n.link(n.add("ShaderNodeBump", {"Height": h, "Strength": .8, "Distance": .035}).outputs[0], b.inputs["Normal"])
    if glow:
        b.inputs["Emission Color"].default_value = (*glow, 1)
        return m, n, b, e
    return m


def _desert(name, X, Y, res, height, d, w, power=1.0, mat=None, edge=1.6, relief=1.0):
    """Ground from array functions. d(x, y): distance to the drawing; w: half width of its lines."""
    x, y = np.meshgrid(np.linspace(*X, res[0]), np.linspace(*Y, res[1]))
    D = d(x, y)
    L = np.clip((w * 1.5 - D) / w, 0, 1)
    E = np.clip(1 - np.abs(D - w * edge) / (w * .5), 0, 1)
    P = power(x, y) if callable(power) else np.full_like(x, power)
    z = height(x, y) - relief * (.35 * w * L * P - .30 * w * E * P)
    o = de._grid(name, np.stack([x, y, z], -1), None, mat or _pampa())
    o.data.attributes.new("line", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.stack([L, E * P, P], -1).reshape(-1).astype("f"))
    return o


def _stones(r, spots, name="dstone"):
    m = _get("darkstone", (.050, .026, .018), (.180, .095, .062), (.75, .95), 3, .8, 14)
    base = [dr.hide(st.rock(name + str(i), (1, .8, .55), m, i, 2, .45)) for i in range(4)]
    for i, (x, y, z, s) in enumerate(spots):
        dr.copy(base[i % 4], (x, y, z), (r.uniform(-.4, .4), r.uniform(-.4, .4), r.uniform(0, 6)), s)


def _ranges(ctx, z0=-1.0, col=((.120, .070, .050), (.330, .205, .145)), ys=(55, 80, 115)):
    """Bare desert mountains, row behind row."""
    for i, y0 in enumerate(ys):
        x, k = np.meshgrid(np.linspace(-90, 95, 420), np.linspace(0, 1, 60))
        H = (5.5 + 3.5 * i) * (1 + .55 * de._waves(x * .055, x * 0 + i * 9.0, 11 + i, 16, 1, 14))
        z = z0 + k * H + .8 * de._waves(x * .4, k * 8, 5 + i, 18) * k * (1 - k) * 4
        y = y0 + 15 * k + 2.2 * de._waves(x * .3, k * 6, 31 + i, 20)
        de._grid("range%d" % i, np.stack([x, y, z], -1), None, _get("range%d" % i, tuple(c * (1 + .3 * i) for c in col[0]), tuple(c * (1 + .3 * i) for c in col[1]), (.9, .98), .35, .9, 5))


# ---------------------------------------------------------------- people
def _peruvian(loc, yaw, i, k=.96, arms=((.5, .8), (.5, .8)), mantle=True):
    """Someone of the Paracas coast: tunic, headband, a bright bordered mantle down the back."""
    g = ly._worker(loc, yaw, i, k, arms)
    for o in list(g.children):
        if o.name.startswith("topknot"):
            dr.hide(o)
    dr.ball("longhair", .118, bpy.data.materials["blackhair"], (0, .075, 1.62), g, 1.5, 18)
    if mantle:
        main, trim = (((.30, .030, .022), (.54, .085, .055)), ((.030, .055, .120), (.090, .150, .290)), ((.050, .085, .040), (.150, .220, .110)))[i % 3], (((.62, .42, .10), (.86, .66, .24)), ((.60, .16, .03), (.84, .32, .08)), ((.54, .05, .04), (.76, .13, .08)))[i % 3]
        A, K, v, mats = 26, 14, [], []
        for j in range(K + 1):
            u = j / K
            for q in range(A + 1):
                a = math.pi * (-.02 + 1.04 * q / A)
                w = .20 + .13 * u ** .7 + .012 * math.sin(q * 1.9) * u
                v.append((w * 1.18 * math.cos(a), .02 + w * .95 * math.sin(a), 1.50 - .78 * u))
        f = [(j * (A + 1) + q, j * (A + 1) + q + 1, (j + 1) * (A + 1) + q + 1, (j + 1) * (A + 1) + q) for j in range(K) for q in range(A)]
        o = st.mesh_obj("mantle", v, f, _get("mantle%d" % (i % 3), *main, (.85, .97), 6, .5, 26), True, g)
        o.data.materials.append(_get("trim%d" % (i % 3), *trim, (.85, .97), 6, .5, 26))
        for p in o.data.polygons:
            j, q = divmod(p.index, A)
            p.material_index = int(j >= K - 2 or q < 2 or q >= A - 2 or (3 < j < K - 3 and j % 3 == 0 and q % 4 in (0, 1)))
        s = o.modifiers.new("s", "SOLIDIFY")
        s.thickness = .014
    return g


def _keeper(loc, yaw, i, k=.6, arms=((1.0, .5), (1.2, .3)), hat=True):
    """Someone from the culture ministry's team: sun hat, orange or khaki vest."""
    g = ly._worker(loc, yaw, i * 3 + 1, k, arms, True)
    st.box("vest", (.42, .31, .48), (0, 0, 1.22), _get("vest%d" % (i % 2), *(((.62, .15, .015), (.88, .32, .05)), ((.24, .185, .095), (.46, .37, .21)))[i % 2], (.75, .92), 5, .4, 24), .08, parent=g)
    if hat:
        st.lathe("sunhat", [(0, .175), (.09, .165), (.135, .10), (.145, .01), (.25, -.03), (.245, -.04), (0, -.01)], _get("sunhat", (.42, .34, .21), (.70, .60, .42), (.85, .97), 7, .5, 26), 34, g).location = (0, 0, 1.775)
    return g


HX0, HY0, SL = -2.75, 3.0, .66                               # where the cat's feet start on the hill, and the slope's angle


def _slope(x, y):
    """The hill: flat ground, then an even steep face, rounded over at the top."""
    t = np.clip((y - 2.2) / 1.2, 0, 1)
    f = np.where(y > 2.2, np.where(y < 3.4, .5 * math.tan(SL) * 1.2 * t * t, .6 * math.tan(SL) + (y - 3.4) * math.tan(SL)), 0)
    top = 6.9 + .5 * np.sin(x * .33 + 1.2) - .012 * (x - 1.5) ** 2
    q = top - f
    f = np.where(q > .7, f, top - .7 * np.exp(-np.clip((.7 - q) / .7, 0, 30)))
    return f + .10 * de._waves(x * .8, y * .8, 6, 16, .6, 9) * np.clip((y - 1) / 3, 0, 1) + .025 * de._waves(x, y, 9, 18, 2, 24) * np.clip(np.hypot(x + 1.1, y + 2.5) / 1.6 - .4, 0, 1)


def nz_hill(ctx):
    """A desert hillside in southern Peru with a giant cat drawn on it. show=faint: worn almost to nothing, a team spots it. show=clean: people with brooms bringing its lines back. show=sunset: finished, glowing in the last light."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2020)
    show = ctx.p.get("show", "faint")
    if show == "sunset":
        sky._daysky((.050, .085, .230), (1.0, .50, .24), .85, .60)
    else:
        sky._daysky((.080, .220, .540), (.88, .84, .74), .98, .30)
    k = .74
    cs = math.cos(SL)
    art = _place(_cat(), 0, 0, k)
    art = [np.stack([p[:, 0] + HX0, HY0 + .35 + p[:, 1] * cs], -1) for p in art]
    n = lambda x, y: de._waves(x * 1.4, y * 1.4, 44, 18, .8, 9)
    power = {"faint": lambda x, y: np.clip(.30 + .30 * n(x, y), .05, .55), "clean": lambda x, y: np.where(x + .5 * n(x, y) < 2.4, .97, np.clip(.30 + .3 * n(x, y), .05, .5)), "sunset": 1.0}[show]
    d = lambda x, y: _dist(x, HY0 + .35 + (y - HY0 - .35), art)
    _desert("hillface", (-8, 11), (-5.6, 13.5), (900, 900), _slope, d, .066, power)
    st.terrain("around", 170, 120, lambda x, y: -.6 if y < 30 else -.6 + .5 * st.fbm(x, y, 9, 4, 2), _get("sandfar", (.170, .095, .062), (.400, .255, .170), (.9, .98), .8, .8, 10), (0, 40))
    _ranges(ctx)
    z = lambda x, y: float(_slope(np.array([[float(x)]]), np.array([[float(y)]]))[0, 0])
    spots = []
    while len(spots) < 620:
        x, y = r.uniform(-7, 9), r.uniform(-3.4, 11)
        if min(np.abs(_dist(np.array([[x]]), np.array([[y]]), art)).min(), 9) > .13 and math.hypot(x + 1.1, y + 2.5) > 1.0:
            s = r.uniform(.022, .075) * (1.9 if r.random() < .05 and not (-3 < x < 5.6 and 3 < y < 8) else 1)
            spots.append((x, y, z(x, y) + s * .15, s))
    _stones(r, spots)
    path = _get("sandpath", (.330, .235, .145), (.600, .470, .310), (.85, .97), 2, .5, 16)
    # people
    if show == "faint":
        for i, (x, y, a, ar) in enumerate(((2.35, .75, 2.9, ((.3, .4), (2.1, .15))), (3.0, .55, 2.6, ((1.5, 1.5), (1.5, 1.5))), (3.65, 1.0, 2.9, ((.3, .4), (.4, .6))))):
            dr.swing(_keeper((x, y, z(x, y)), a, i, .86, ar), ctx, .06, .7, i * 1.5, 2)
        yel, steel = _get("tapeyellow", (.60, .40, .02), (.86, .64, .06), (.4, .6), 4, .1), _get("bikesteel", (.40, .41, .42), (.66, .67, .68), (.15, .3), 5, .1, metallic=.9)
        for i in range(3):
            a = TAU * i / 3 + .5
            st.tube("tripod", [(1.60 + .36 * math.cos(a), .35 + .36 * math.sin(a), z(1.60, .35)), (1.60 + .1 * math.cos(a), .35 + .1 * math.sin(a), .8), (1.60, .35, 1.15)], .020, yel)
        st.box("level", (.20, .26, .24), (1.60, .35, 1.28), yel, .04, (.25, 0, 0))
        o = st.lathe("scope", [(0, 0), (.055, 0), (.06, .16), (.045, .30), (0, .30)], steel, 24)
        o.location, o.rotation_euler = (1.60, .22, 1.27), (-1.15, 0, 0)
    elif show == "clean":
        broom, bristle = gs._wood("pegwood", (.180, .110, .055), (.460, .320, .190)), _get("strawbed", (.30, .190, .050), (.66, .48, .18), (.85, .98), 6, .8, 26)
        cord = _get("whitecord", (.56, .55, .50), (.82, .81, .76), (.7, .9), 8, .3)
        for i, (u, v, a) in enumerate(((3.75, 2.75, 2.5), (6.0, 4.75, -2.6), (5.9, .55, 2.4), (6.9, 2.6, -2.3), (8.6, 4.75, 2.6), (.35, 2.2, 2.7))):
            x, y = HX0 + u * k, HY0 + .35 + v * k * cs - .10
            g = _keeper((x, y, z(x, y) - .02), a, i, .50, ((1.15, .35), (1.35, .15)))
            g.rotation_euler[0] = .0
            el = [[c for c in s.children if c.name.startswith("elbow")][0] for s in g.children if s.name.startswith("shoulder")]
            st.tube("broomstick", [(0, .25, -.10), (0, -.30, -.42), (0, -.95, -.80)], .018, broom, el[1])
            b = st.lathe("broomhead", [(0, .16), (.03, .15), (.10, -.12), (.115, -.16), (0, -.14)], bristle, 18, el[1])
            b.location, b.rotation_euler = (0, -1.02, -.85), (-1.05, 0, 0)
            dr.swing(g, ctx, .20, 2.6 + .3 * r.random(), i * 1.1, 2, 2)
            for j in range(4):                                # dust from the broom
                o = dr.ball("puff", .05, bpy.data.materials.get("broomdust") or dr.glass("broomdust", (.85, .70, .50), .5), (0, 0, 0), None, .7, 12)
                for f in range(0, F + 3, 3):
                    t = (f / fps * .9 + j / 4 + i * .3) % 1
                    o.location = (x + .35 * math.sin(-a) * -1 + .25 * t * (-1) ** j, y - .15, z(x, y - .15) + .06 + .30 * t)
                    o.scale = (.4 + 1.6 * t,) * 3 if t < .92 else (.01,) * 3
                    o.keyframe_insert("location", frame=f)
                    o.keyframe_insert("scale", frame=f)
        for u0, v0, u1, v1 in ((-.3, -.5, 10.9, -.5), (-.3, 6.8, 10.9, 6.8), (-.3, -.5, -.3, 6.8), (10.9, -.5, 10.9, 6.8)):
            P = []
            for q in range(13):
                x, y = HX0 + (u0 + (u1 - u0) * q / 12) * k, HY0 + .35 + (v0 + (v1 - v0) * q / 12) * k * cs
                P.append((x, y, z(x, y) + .14))
                if q % 3 == 0:
                    st.tube("peg", [(x, y, z(x, y) - .05), (x, y, z(x, y) + .1), (x, y, z(x, y) + .22)], .014, broom)
            st.tube("cord", P, .006, cord)
    else:
        for i, (x, y, a) in enumerate(((3.1, 1.2, 2.9), (3.65, 1.35, 3.3))):
            dr.swing(_keeper((x, y, z(x, y)), a, i, .86, ((.3, .4), (.3, .5))), ctx, .04, .5, i, 2)
    for i in range(3):
        o = dr.ball("whirl", .03, st.glow("dustgold", (1, .80, .55), .4), (0, 0, -9), None, 1, 6)
    if show == "sunset":
        st.light("SUN", (-9, -2.5, 3.4), (1, 6, 2), 4.6, (1, .60, .30), .02)
        q = st.light("AREA", (-1, -1, 6), (2, 5.5, 2), 420, (1, .78, .52), 3)
        q.visible_camera = q.visible_glossy = False
        st.light("AREA", (4.6, -4.8, 5), (0, 1, 1), 220, (.55, .66, 1), 3).visible_glossy = False
    else:
        st.light("SUN", (-7, -4, 7), (1, 5, 1), 4.2, (1, .90, .74), .012)
        st.light("AREA", (3.8, -5.2, 5), (0, 0, 1), 150, (.86, .92, 1), 3).visible_glossy = False
    st.motes(70, ((-3, 6), (-1, 7), (.3, 5)), .010, st.glow("dustgold2", (1, .84, .62), .9), F, (.5, 0, .10), 5)
    st.camera((-.5, -8.0, 2.5), (.45, 1.8, 2.45), ctx.move, ctx.amount, F, 27, (1.6, 5, 2.2), 8)
    st.grade((.78, .62, .48) if show != "sunset" else (.62, .36, .24), 26, 150, .30, .45, 1.15, .04)


def _cessna(k=1.0):
    """A little white sightseeing plane, nose toward -x."""
    e = st.empty("cessna", (0, 0, 0))
    white, red, dark = _get("planewhite", (.62, .62, .60), (.84, .84, .82), (.15, .3), 3, .05), _get("planered", (.40, .025, .018), (.66, .070, .045), (.2, .35), 3, .05), _get("darkpane", (.010, .013, .016), (.035, .042, .050), (.08, .2), 3, .05)
    o = st.lathe("fuselage", [(0, -1.55), (.16, -1.50), (.30, -1.25), (.38, -.7), (.42, -.2), (.40, .3), (.24, 1.1), (.12, 2.2), (.05, 2.6), (0, 2.6)], white, 32, e)
    o.rotation_euler, o.scale = (0, math.pi / 2, 0), (1.12, .86, 1)
    st.box("stripe", (3.3, .70, .06), (.1, 0, -.02), red, .02, parent=e)
    st.box("cabin", (1.05, .66, .36), (-.15, 0, .40), dark, .12, parent=e)
    st.box("wing", (.86, 6.0, .10), (-.15, 0, .66), white, .045, parent=e)
    for s in (-1, 1):
        st.box("wingtip", (.86, .55, .105), (-.15, s * 2.75, .66), red, .045, parent=e)
        st.tube("strut", [(-.15, s * .36, -.15), (-.15, s * .95, .25), (-.15, s * 1.55, .62)], .03, white, e)
        st.tube("gearleg", [(-.1, s * .25, -.35), (-.1, s * .5, -.6), (-.1, s * .62, -.78)], .03, white, e)
        w = st.lathe("wheel", [(0, .06), (.12, .06), (.15, 0), (.12, -.06), (0, -.06)], dark, 22, e)
        w.location, w.rotation_euler = (-.1, s * .66, -.82), (math.pi / 2, 0, 0)
    st.box("tailplane", (.5, 2.0, .06), (2.4, 0, .12), white, .03, parent=e)
    st.box("fin", (.62, .07, .85), (2.42, 0, .50), red, .03, (0, .30, 0), e)
    p = st.empty("prop", (-1.62, 0, 0), e)
    st.box("blade", (.03, .11, 1.7), (0, 0, 0), dark, .012, parent=p)
    e.scale = (k,) * 3
    return e, p


def nz_plain(ctx):
    """From a rocky lookout: the whole desert plain far below covered in giant drawings, hummingbird, monkey, spider, and lines running dead straight to the mountains. A small plane circles."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1927)
    sky._daysky((.070, .200, .500), (.95, .84, .70), .95, .40)
    Z = -8.5
    art = _place(_bird(), -2.2, 14.0, .98, .12) + _place(_monkey(), -5.2, 26.5, 1.25, -.10) + _place(_spider(), 7.6, 24.5, 1.25, .2) + _place(_orca(), 1.5, 40, 1.9, .15) + _place(_person(), -11.5, 21, 1.3, .1)
    lines = [np.array(p, float) for p in (((-14, 12), (24, 62)), ((-13, 13.5), (18, 64)), ((13.5, 9), (2, 66)), ((-22, 30), (34, 41)), ((9, 7), (24, 36)), ((-9, 30), (-20, 64)), ((22, 20), (-2, 64)))]
    trap = [np.array(p, float) for p in (((-3.5, 42), (6.5, 58), (9.5, 57), (-3.5, 42)), ((12, 31), (20, 50), (22.5, 49), (12, 31)))]

    def d(x, y):
        a = _dist(x, y, art) / .11
        b = np.full(x.shape, 99.0)
        for s in lines + trap:
            for p, q in zip(s[:-1], s[1:]):
                v = q - p
                t = np.clip(((x - p[0]) * v[0] + (y - p[1]) * v[1]) / (v @ v), 0, 1)
                b = np.minimum(b, np.hypot(x - p[0] - t * v[0], y - p[1] - t * v[1]))
        for s in trap:                                        # swept clear inside
            sg = [np.sign((q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0])) for p, q in zip(s[:-1], s[1:])]
            b = np.where(np.abs(sg[0] + sg[1] + sg[2]) == 3, 0, b)
        return np.minimum(a, b / .12)
    gz = lambda x, y: Z + .16 * de._waves(x * .25, y * .25, 5, 16, .8, 12) - .5 * np.clip(np.sin(x * .33 + 1.4 * np.sin(y * .11)) - .93, 0, 1) * 8 * np.clip((np.abs(x - 4) - 9) / 5, 0, 1)
    _desert("plain", (-34, 40), (2, 70), (1150, 1050), gz, d, 1.0, 1.0, None, 1.7, .02)
    _ranges(ctx, Z - .5, ys=(66, 88, 120))
    # the lookout: a shelf of rock
    rk = _get("lookoutrock", (.110, .055, .036), (.340, .205, .140), (.8, .96), 1.4, .9, 10)
    edge = lambda x: -.75 + .3 * math.sin(x * .9 + 1) + .35 * st.fbm(x, 3, 1.2, 4, 2)
    st.terrain("lookout", 16, 420, lambda x, y: ((.06 * st.fbm(x, y, .8, 6, 4)) * (1 - _bump(x, y, -1.1, -2.5, 1.3)) if y < edge(x) else -min(7.8, (y - edge(x)) * 6 + .5 * st.fbm(x, y, .5, 4, 7))), rk, (.6, -3.4))
    st.terrain("lookoutskin", .01, 1, lambda x, y: -20, rk)
    spots = [(x, y, .02, s) for x, y, s in ((r.uniform(-4, 5), r.uniform(-3.5, -1.1), r.uniform(.03, .13)) for _ in range(90)) if math.hypot(x + 1.1, y + 2.5) > 1.0]
    _stones(r, spots)
    # plane and its shadow
    P, prop = _cessna(.80)
    sh = st.light("SUN", (-8, -3, 9), (0, 12, 0), 4.2, (1, .90, .74), .010)
    for f in range(0, F + 2, 2):
        t = f / fps
        P.location = (5.4 - 1.0 * t, 19.0 + .25 * t, -2.2 + .10 * math.sin(t * .9))
        P.rotation_euler = (.16 + .04 * math.sin(t * .8), -.02, -.18)
        P.keyframe_insert("location", frame=f)
        P.keyframe_insert("rotation_euler", frame=f)
        prop.rotation_euler = (f * 1.9, 0, 0)
        prop.keyframe_insert("rotation_euler", frame=f)
    st.light("AREA", (-3.4, -5.4, 4.6), (-.6, -1.5, .8), 160, (1, .92, .82), 2.4).visible_glossy = False
    st.camera((-.5, -7.2, 5.6), (.45, 3.2, -.75), ctx.move, ctx.amount, F, 27, (1.6, 16, -7), 9)
    st.grade((.80, .66, .54), 26, 130, .34, .4, 1.2, .04)


def nz_make(ctx):
    """How it was done: people of the coast, two thousand years ago, lift dark stones off the desert skin and pile them at the side; the pale earth underneath becomes the line. A cord between two sticks keeps the curve true."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(100)
    sky._daysky((.060, .150, .390), (1.0, .68, .40), .92, .55)
    a = np.linspace(0, 4.4 * math.pi, 170)                    # a great spiral, its outer end still being cleared
    R = .55 + 3.15 * a / a[-1]
    CX, CY = 1.75, 4.9
    sp = [np.stack([CX + R * np.cos(a - 1.2), CY + R * 1.15 * np.sin(a - 1.2)], -1)]
    far = [np.array([(-9, 17), (22, 30)], float), np.array([(6, 12), (-7, 34)], float)]
    n = lambda x, y: de._waves(x * 2, y * 2, 4, 16, 1, 9)
    cut = sp[0][-22:]
    h = lambda x, y: .06 * de._waves(x * .7, y * .7, 12, 16, .7, 12) * np.clip(np.hypot(x + 1.1, y + 2.5) / 1.6 - .4, 0, 1)
    todo = lambda x, y: np.where(_dist(x, y, [cut]) < .30, .12, 1.0)
    _desert("flat", (-11, 15), (-6, 24), (1000, 1100), h, lambda x, y: _dist(x, y, sp + far), .145, todo, None, 1.5)
    st.terrain("around", 190, 60, lambda x, y: -.35, _get("sandfar", (.170, .095, .062), (.400, .255, .170), (.9, .98), .8, .8, 10), (0, 60))
    _ranges(ctx, -.5, ys=(48, 72, 105))
    z = lambda x, y: float(h(np.array([[float(x)]]), np.array([[float(y)]]))[0, 0])
    spots = []
    while len(spots) < 700:
        x, y = r.uniform(-6, 9), r.uniform(-3.6, 13)
        D = float(_dist(np.array([[x]]), np.array([[y]]), sp).min())
        if (D > .24 or float(_dist(np.array([[x]]), np.array([[y]]), [cut]).min()) < .26) and math.hypot(x + 1.1, y + 2.5) > 1.05:
            s = r.uniform(.03, .095)
            spots.append((x, y, z(x, y) + .2 * s, s))
    for i in range(0, 148, 1):                                # stones banked along the finished edge
        p, q = sp[0][i], sp[0][i + 1]
        t = (q - p) / np.hypot(*(q - p))
        for s_ in (-1, 1):
            for _ in range(2):
                g = r.uniform(.20, .30)
                x, y = p[0] - s_ * t[1] * g + r.uniform(-.03, .03), p[1] + s_ * t[0] * g
                s = r.uniform(.04, .085)
                spots.append((x, y, z(x, y) + .3 * s, s))
    _stones(r, spots)
    # the diggers
    end = sp[0][-23]
    wick = _get("basketwick", (.16, .085, .035), (.38, .230, .110), (.85, .97), 12, .6)
    st0 = bpy.data.materials["darkstone"]
    who = [(sp[0][-14], 1.3, .42, ((1.25, .2), (1.35, .15))), (sp[0][-5], .3, .42, ((1.2, .3), (1.3, .2))), (sp[0][112], 2.0, .0, ((1.0, 1.0), (1.0, 1.0))), (sp[0][84], -1.0, .0, ((1.1, .9), (1.1, .9)))]
    for i, (p, yaw, bend, ar) in enumerate(who):
        side = np.array([p[0] - CX, p[1] - CY])
        side /= np.hypot(*side)
        x, y = p[0] + side[0] * .42, p[1] + side[1] * .42
        g = _peruvian((x, y, z(x, y)), 0, i, .92, ar)
        yaw = math.atan2(side[0], -side[1]) + math.pi if bend else yaw
        g.rotation_euler = (0, 0, yaw)
        if bend:                                              # leaning over the line, a stone in both hands
            t = st.empty("lean", g.location)
            t.rotation_euler = (0, 0, yaw)
            g.parent, g.location, g.rotation_euler = t, (0, .18, -.03), (bend, 0, 0)
            for f in range(0, F + 3, 3):
                q = .5 - .5 * math.cos(f / fps * 1.7 + i * 2)
                g.rotation_euler = (bend * (.45 + .75 * q), 0, .15 * math.sin(f / fps * .85 + i))
                g.keyframe_insert("rotation_euler", frame=f)
            st.rock("heldstone", (.13, .11, .09), st0, i, 3, .35, g).location = (0, -.46, .86)
        else:
            b = st.lathe("stonebasket", [(0, 0), (.17, 0), (.25, .20), (.28, .32), (.25, .30), (0, .24)], wick, 28, g)
            b.location = (0, -.38, .98)
            for q in range(8):
                st.rock("load", (.075, .065, .055), st0, q, 2, .4, b).location = (r.uniform(-.14, .14), r.uniform(-.14, .14), .30 + r.uniform(0, .07))
            dr.swing(g, ctx, .06, 1.1, i, 2)
    # the cord: a post in the middle, a woman walking the curve with the other end
    wood, cord = gs._wood("pegwood", (.180, .110, .055), (.460, .320, .190)), _get("whitecord", (.56, .55, .50), (.82, .81, .76), (.7, .9), 8, .3)
    st.tube("stake", [(CX, CY, -.1), (CX, CY, .5), (CX + .02, CY, 1.15)], .040, wood)
    p = sp[0][60]
    x, y = p[0] + .0, p[1] + .45
    g = _peruvian((x, y, z(x, y)), math.atan2(CX - x, -(CY - y)), 5, .92, ((1.35, .2), (.3, .5)))
    dr.swing(g, ctx, .04, .8, 0, 2)
    st.tube("cord", [(CX, CY, .95), ((CX + x) / 2, (CY + y) / 2, .90), (x * .85 + CX * .15, y * .85 + CY * .15, 1.12)], .011, cord)
    g = _peruvian((4.5, 9.6, z(4.5, 9.6)), .3, 7, .92, ((.4, .5), (2.2, .2)))
    dr.swing(g, ctx, .05, .6, 2, 2)
    st.light("SUN", (-9, -2, 4.6), (1, 5, 0), 4.6, (1, .74, .46), .015)
    st.light("AREA", (3.8, -5.4, 5), (0, 0, 1), 210, (.72, .82, 1), 3).visible_glossy = False
    st.motes(90, ((-3, 6), (-1, 8), (.1, 2.5)), .010, st.glow("dustgold2", (1, .84, .62), .9), F, (.7, 0, .12), 5)
    st.camera((-.5, -8.0, 4.2), (.50, 2.2, 1.35), ctx.move, ctx.amount, F, 28, (1.7, 4.6, .4), 8)
    st.grade((.80, .52, .34), 24, 130, .32, .45, 1.15, .04)


CATPIX = ("..#....#........",
          "..##..##.....##.",
          "..######......##",
          "..#.##.#.......#",
          "..######......##",
          "...#..#......##.",
          "..#############.",
          "...############.",
          "...############.",
          "...##.##..##.##.",
          "...##.##..##.##.",
          "...#..#...#..#..")


def _cloth(name, W, H, loc, cols, rows, base, seed=1, parent=None, rot=(0, 0, 0), done=1.0, wave=.02):
    """Woven cloth with rows of cats in it. cols, rows: how many cats; done: how much is woven, from the bottom up."""
    r = random.Random(seed)
    pal = [_get("yarn%d" % i, *c, (.85, .97), 8, .6, 60) for i, c in enumerate((((.34, .030, .022), (.58, .080, .050)), ((.60, .40, .10), (.84, .64, .24)), ((.030, .055, .130), (.080, .140, .300)), ((.060, .110, .045), (.160, .260, .110)), ((.62, .56, .44), (.84, .78, .66)), ((.016, .012, .014), (.050, .040, .042)), ((.58, .17, .03), (.82, .34, .09))))]
    pw, ph = 18, 15
    nx, ny = cols * pw + 4, rows * ph + 4
    v, f, mi = [], [], []
    keep = int(ny * done)
    for j in range(keep + 1):
        for i in range(nx + 1):
            x, z = -W / 2 + W * i / nx, H * j / ny
            v.append((x, wave * math.sin(x * 5 + z * 3) + wave * .5 * math.sin(z * 9 + x * 2), z))
    for j in range(keep):
        for i in range(nx):
            f.append((j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i))
            c = base
            if i < 2 or i >= nx - 2 or j < 2 or j >= ny - 2:
                c = 1 if (i + j) % 6 < 3 else 6
            else:
                a, b = (i - 2) % pw, (j - 2) % ph
                ci, cj = (i - 2) // pw, (j - 2) // ph
                if b in (0, 14):
                    c = 5
                elif 1 <= a <= 16 and 1 <= b <= 12:
                    q = CATPIX[12 - b][(a - 1) if (ci + cj) % 2 else 16 - a]
                    if q == "#":
                        c = (1, 4, 3, 6, 2)[(ci * 2 + cj * 3) % 5]
                        c = 4 if c == base else c
            mi.append(c)
    o = st.mesh_obj(name, v, f, None, False, parent)
    for m in pal:
        o.data.materials.append(m)
    o.data.polygons.foreach_set("material_index", mi)
    s = o.modifiers.new("s", "SOLIDIFY")
    s.thickness = .018
    o.location, o.rotation_euler = loc, rot
    return o


def nz_weave(ctx):
    """An adobe room on the coast, long ago: a weaver at a tall loom with a cloth full of cats half finished, balls of bright yarn, finished cloths on the wall, and a view out to the desert."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(500)
    sky._daysky((.080, .210, .500), (1.0, .80, .56), 1.2, .4)
    adobe = _get("adobe", (.250, .150, .090), (.560, .390, .255), (.88, .98), 1.3, .8, 12)
    Y = 4.6
    x, z = np.meshgrid(np.linspace(-6, 7.5, 420), np.linspace(-.1, 7.2, 300))
    y = Y + .05 * de._waves(x, z, 5, 22, .8, 18)
    WX, WZ, WW, WH = -2.0, 2.35, .80, .85
    hole = (np.abs(x - WX) < WW - .05 * np.abs(z - WZ)) & (np.abs(z - WZ) < WH)
    de._grid("adobewall", np.stack([x, y, z], -1), ~hole, adobe)
    for s, sz, lo in ((-1, (.42, .55, 2 * WH + .5), (WX - WW - .16, Y + .36, WZ)), (1, (.42, .55, 2 * WH + .5), (WX + WW + .16, Y + .36, WZ)), (0, (2 * WW + .7, .55, .36), (WX, Y + .36, WZ - WH - .14)), (2, (2 * WW + .7, .55, .36), (WX, Y + .36, WZ + WH + .14))):
        st.box("reveal", sz, lo, adobe, .05)
    st.terrain("outside", 120, 80, lambda x, y: .8 + .5 * st.fbm(x, y, 6, 4, 2) if y > Y + 3 else -1, _get("sandfar", (.170, .095, .062), (.400, .255, .170), (.9, .98), .8, .8, 10), (0, 63))
    _ranges(ctx, .5, ys=(40, 60, 90))
    st.terrain("earthfloor", 18, 260, lambda x, y: .03 * st.fbm(x, y, .9, 6, 3) * (1 - _bump(x, y, -1.1, -2.5, 1.2)), _get("earthfloor", (.170, .105, .066), (.390, .270, .175), (.88, .98), 1.5, .7, 14), (.7, -.5))
    pole, cane = gs._wood("roofpole", (.090, .052, .028), (.270, .170, .098)), _get("cane", (.26, .19, .060), (.56, .45, .19), (.4, .65), 5, .2)
    for i in range(7):
        x = -4.6 + 1.65 * i
        st.tube("beam", [(x, -4, 6.0), (x + .06, 0, 5.94), (x, Y + .2, 5.9)], .11, pole)
    for i in range(84):
        yy = -3.6 + .1 * i
        st.tube("roofcane", [(-5.5, yy, 6.14 + r.uniform(-.02, .02)), (.8, yy + r.uniform(-.04, .04), 6.14), (7.2, yy, 6.14)], .036, cane)
    # loom
    LX, LY, LW, LH = 1.75, 2.9, 2.55, 3.35
    for s in (-1, 1):
        st.tube("loompost", [(LX + s * (LW / 2 + .20), LY, -.05), (LX + s * (LW / 2 + .20), LY + .02, 2), (LX + s * (LW / 2 + .20), LY + .10, 4.25)], .075, pole)
    for zz, w in ((.42, .060), (4.0, .060)):
        st.tube("loombar", [(LX - LW / 2 - .42, LY - .04 + .02 * zz, zz), (LX, LY - .04 + .02 * zz, zz), (LX + LW / 2 + .42, LY - .04 + .02 * zz, zz)], w, pole)
    cl = _cloth("loomcloth", LW, LH, (LX, LY - .03, .48), 4, 6, 0, 3, None, (-.02, 0, 0), .56, .006)
    warp = _get("warpyarn", (.56, .48, .34), (.80, .72, .56), (.85, .97), 8, .4)
    wt = .48 + LH * .56
    v, f = [], []
    for i in range(110):
        x = LX - LW / 2 + LW * (i + .5) / 110
        q = len(v)
        w = .006
        dy = .035 * (-1) ** i
        v += [(x - w, LY - .02, wt - .03), (x + w, LY - .02, wt - .03), (x + w, LY + .02 + dy, wt + .7), (x - w, LY + .02 + dy, wt + .7), (x + w, LY + .04, 3.98), (x - w, LY + .04, 3.98)]
        f += [(q, q + 1, q + 2, q + 3), (q + 3, q + 2, q + 4, q + 5)]
    st.mesh_obj("warp", v, f, warp, False)
    for zz in (wt + .42, wt + .85):
        st.tube("heddle", [(LX - LW / 2 - .15, LY - .06, zz), (LX, LY - .06, zz), (LX + LW / 2 + .15, LY - .06, zz)], .026, cane)
    # weaver, standing at the cloth
    g = _peruvian((LX + .72, LY - .74, 0), math.pi + .30, 0, .98, ((1.55, .35), (1.7, .25)))
    sh = [o for o in g.children if o.name.startswith("shoulder")]
    for f_ in range(0, F + 2, 2):
        t = f_ / fps
        for i, s in enumerate(sh):
            s.rotation_euler = (-(1.55 + .15 * i) + .10 * math.sin(t * 2.2 + i * 2), (-1) ** i * .1 + .20 * math.sin(t * 1.1 + i), 0)
            s.keyframe_insert("rotation_euler", frame=f_)
    dr.swing(g, ctx, .06, 1.1, 0, 2)
    sh_ = [[c for c in s.children if c.name.startswith("elbow")][0] for s in sh]
    st.tube("bobbin", [(-.10, 0, -.36), (0, 0, -.36), (.10, 0, -.36)], .030, _get("yarn1", (.60, .40, .10), (.84, .64, .24), (.85, .97), 8, .6, 60), sh_[1])
    # a child winding yarn
    g = _peruvian((3.65, 1.55, 0), -.75, 4, .64, ((1.2, .9), (1.2, .9)))
    dr.swing(g, ctx, .12, 1.7, 1, 2)
    dr.ball("woundball", .11, bpy.data.materials["yarn2"], (0, -.42, 1.02), g, 1, 18)

    def yarnball(x, y, R, i, z=None):
        m = bpy.data.materials["yarn%d" % (i % 7)]
        c = (x, y, (R if z is None else z))
        dr.ball("yarnball", R * .95, m, c, None, 1, 22)
        for q in range(7):
            a, b = r.uniform(0, TAU), r.uniform(0, math.pi)
            u, w = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)])
            st.tube("strand", [tuple(np.array(c) + R * (u * math.cos(t) + w * math.sin(t))) for t in np.linspace(0, TAU, 15)], R * .085, m)
    wick = _get("basketwick", (.16, .085, .035), (.38, .230, .110), (.85, .97), 12, .6)
    for bx, by, k in ((.05, 1.55, 1.25), (3.2, .75, 1.0)):
        o = st.lathe("yarnbasket", [(0, 0), (.24, 0), (.34, .20), (.37, .33), (.39, .35), (.35, .33), (.31, .18), (0, .10)], wick, 36)
        o.location, o.scale = (bx, by, 0), (k,) * 3
        for q in range(7):
            a = TAU * q / 6
            yarnball(bx + (.19 * k * math.cos(a) if q < 6 else 0), by + (.19 * k * math.sin(a) if q < 6 else 0), .125 * k, q, .30 * k + (.12 * k if q == 6 else 0))
    for i, (x, y, R) in enumerate(((.80, .95, .13), (1.35, .70, .10), (2.35, .55, .12), (.45, .60, .09))):
        yarnball(x, y, R, i + 1)
    # finished cloths on the wall
    _cloth("wallcloth", 1.35, 1.9, (-.05, Y - .12, 2.75), 2, 3, 2, 5)
    _cloth("wallcloth", 1.55, 1.75, (4.35, Y - .12, 2.55), 2, 3, 5, 7)
    st.tube("clothrod", [(-.85, Y - .12, 4.67), (-.05, Y - .12, 4.68), (.75, Y - .12, 4.67)], .030, cane)
    st.tube("clothrod", [(3.45, Y - .12, 4.32), (4.35, Y - .12, 4.33), (5.25, Y - .12, 4.32)], .030, cane)
    de._pots(r, [(-3.0, 3.6, 0, 1.0), (-2.35, 3.8, 0, .75), (-1.35, 3.95, 0, .85), (4.7, 3.6, 0, 1.05)])
    st.light("SUN", (-6.5, 9.5, 6.2), (.4, 2.4, .3), 5.5, (1, .80, .54), .012)
    q = st.light("AREA", (WX, Y + .9, WZ + .2), (.9, .5, .8), 260, (1, .90, .76), 1.4)
    q.visible_camera = q.visible_glossy = False
    q = st.light("AREA", (.4, -.6, 5.4), (LX, LY, 1.7), 330, (1, .86, .68), 1.8)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -5, 4.6), (0, .4, 1), 210, (1, .88, .72), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4, 5), (1.6, 2, 1.4), 200, (.66, .78, 1), 3).visible_glossy = False
    st.motes(120, ((-2, 4), (0, 4.4), (.3, 4.6)), .008, st.glow("dustgold", (1, .86, .62), 2.0), F, (.05, 0, .06), 5)
    st.camera((-.5, -7.8, 2.6), (.50, 1.7, 2.25), ctx.move, ctx.amount, F, 29, (1.7, 2.7, 1.8), 7)
    st.grade((.52, .38, .27), 11, 60, .10, .5, 1.1, .06)


def _drone(ctx, loc, k, seed, target):
    """A survey drone holding its place on the wind, a cone of scanning light under it."""
    F, fps = ctx.frames, ctx.fps
    e = st.empty("drone", loc)
    e.scale = (k,) * 3
    shell, dark = _get("droneshell", (.16, .17, .18), (.38, .39, .41), (.25, .4), 4, .1), _get("lampblack", (.012, .012, .012), (.04, .04, .04), (.4, .6), 3, .1)
    st.box("body", (.52, .36, .17), (0, 0, 0), shell, .06, parent=e)
    dr.ball("camera", .095, dark, (0, -.10, -.14), e, 1, 18)
    dr.ball("lens", .045, st.glow("lensglow", (.35, .85, 1), 12), (0, -.15, -.18), e, 1, 12)
    blur = dr.glass("rotorblur", (.55, .60, .66), .35)
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        st.tube("arm", [(sx * .18, sy * .12, .02), (sx * .36, sy * .28, .06), (sx * .52, sy * .42, .07)], .030, shell, e)
        st.lathe("motor", [(0, .13), (.05, .13), (.055, 0), (0, 0)], dark, 18, e).location = (sx * .52, sy * .42, .03)
        st.lathe("rotor", [(0, .004), (.30, .004), (.30, -.004), (0, -.004)], blur, 34, e).location = (sx * .52, sy * .42, .17)
        b = st.box("rotorblade", (.58, .035, .008), (sx * .52, sy * .42, .17), dark, 0, parent=e)
        for f in range(0, F + 2, 2):
            b.rotation_euler = (0, 0, f * 1.3 + i)
            b.keyframe_insert("rotation_euler", frame=f)
        dr.ball("navlight", .024, st.glow(("navred", "navgreen")[sx > 0], ((1, .10, .05), (.10, 1, .30))[sx > 0], 26), (sx * .52, sy * .42, -.02), e, 1, 8)
    for f in range(0, F + 3, 3):
        t = f / fps
        e.location = (loc[0] + .10 * math.sin(t * .9 + seed), loc[1] + .08 * math.sin(t * .7 + seed * 2), loc[2] + .07 * math.sin(t * 1.3 + seed))
        e.rotation_euler = (.05 * math.sin(t * 1.1 + seed), .06 * math.sin(t * .9 + seed), .1 * seed)
        e.keyframe_insert("location", frame=f)
        e.keyframe_insert("rotation_euler", frame=f)
    ly._beam((loc[0], loc[1], loc[2] - .15 * k), target, .04, 1.05, (.35, .80, 1), .10)
    q = st.light("SPOT", (loc[0], loc[1], loc[2] - .3 * k), target, 420, (.50, .85, 1), .05, .62, .5)
    q.visible_camera = False
    return e


def nz_drone(ctx):
    """Dusk in the desert. Drones sweep a hillside with beams of light, and where they pass, faint old figures light up one after another: little people, cats, a killer whale. A researcher follows on a laptop."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(303)
    sky._daysky((.010, .018, .070), (.62, .26, .24), .55, .45)
    cs = math.cos(SL)
    lay = [(_person(), -2.5, 5.1, .40), (_cat(), .10, 3.35, .235), (_orca(), 2.75, 4.7, .33), (_person(), 1.35, 5.75, .36), (_spider(), 3.75, 6.7, .24), (_cat(), -1.75, 7.3, .20), (_person(), 3.35, 3.0, .30)]
    groups = [[np.stack([p[:, 0], y0 + (p[:, 1] - y0) * cs], -1) for p in _place(s, x0, y0, k)] for s, x0, y0, k in lay]
    m, n, b, e = _pampa("pampaglow", (.30, .88, 1))
    x, y = np.meshgrid(np.linspace(-8, 11, 900), np.linspace(-5.6, 13.5, 900))
    ds = [_dist(x, y, g) for g in groups]
    D = np.minimum.reduce(ds)
    w = .030
    L = np.clip((w * 1.6 - D) / w, 0, 1)
    z = _slope(x, y)
    o = de._grid("hillface", np.stack([x, y, z], -1), None, m)
    o.data.attributes.new("line", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.stack([L, L * 0, np.full_like(L, .55)], -1).reshape(-1).astype("f"))
    who = np.argmin(np.stack(ds), 0)                          # which figure each point belongs to: it lights up in its turn
    o.data.attributes.new("turn", "FLOAT", "POINT").data.foreach_set("value", who.reshape(-1).astype("f"))
    tn = n.add("ShaderNodeAttribute", attribute_name="turn").outputs["Fac"]
    clock = n.add("ShaderNodeValue")
    for f, v in ((0, 1.6), (F, 9.0)):
        clock.outputs[0].default_value = v
        clock.outputs[0].keyframe_insert("default_value", frame=f)
    on = n.add("ShaderNodeMapRange", {"Value": n.math("SUBTRACT", clock.outputs[0], tn), "From Min": 0.0, "From Max": .7}).outputs[0]
    ln = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeAttribute", attribute_name="line").outputs["Vector"]}).outputs[0]
    n.link(n.math("MULTIPLY", n.math("MULTIPLY", on, ln), 3.2), b.inputs["Emission Strength"])
    st.terrain("around", 170, 100, lambda x, y: -.6, _get("sandfar", (.170, .095, .062), (.400, .255, .170), (.9, .98), .8, .8, 10), (0, 40))
    _ranges(ctx)
    zf = lambda x, y: float(_slope(np.array([[float(x)]]), np.array([[float(y)]]))[0, 0])
    spots = [(x, y, zf(x, y) + .01, r.uniform(.02, .08)) for x, y in ((r.uniform(-6, 8), r.uniform(-3.4, 11)) for _ in range(420)) if math.hypot(x + 1.1, y + 2.5) > 1.0]
    _stones(r, spots)
    for i, (l, k, t) in enumerate((((.9, 3.2, 4.55), .80, (1.0, 4.1)), ((3.7, 4.4, 5.9), .70, (3.7, 5.3)), ((-2.0, 5.0, 6.2), .62, (-1.9, 6.0)))):
        _drone(ctx, l, k, i + 1, (*t, zf(*t) - .1))
    # the researcher's table
    X, Yy = 3.0, .85
    metal, dark = _get("tablemetal", (.20, .21, .22), (.42, .43, .45), (.25, .4), 4, .1, metallic=.6), _get("lampblack", (.012, .012, .012), (.04, .04, .04), (.4, .6), 3, .1)
    st.box("tabletop", (1.35, .72, .05), (X, Yy, .82), metal, .015)
    for sx in (-1, 1):
        for sy in (-1, 1):
            st.tube("tableleg", [(X + sx * .58, Yy + sy * .28, 0), (X + sx * .56, Yy + sy * .26, .4), (X + sx * .54, Yy + sy * .24, .80)], .018, metal)
    st.box("laptopbase", (.50, .34, .025), (X - .12, Yy, .86), dark, .01)
    st.box("laptoplid", (.50, .02, .34), (X - .12, Yy - .19, 1.03), dark, .01, (.28, 0, 0))
    st.box("screen", (.45, .006, .29), (X - .12, Yy - .172, 1.032), st.glow("screenglow", (.30, .75, 1), 3.0), 0, (.28, 0, 0))
    q = st.light("AREA", (X - .12, Yy - .1, 1.05), (X - .1, Yy + 1.2, 1.35), 14, (.45, .80, 1), .4)
    q.visible_camera = False
    g = _keeper((X - .08, Yy + .62, 0), .05, 1, .90, ((1.1, .9), (1.1, .9)), False)
    dr.swing(g, ctx, .04, .8, 0, 2)
    g = _keeper((X + .95, Yy + .5, 0), 2.7, 0, .90, ((.3, .4), (2.2, .1)))
    dr.swing(g, ctx, .05, .6, 1, 2)
    st.box("case", (.72, .42, .34), (X + .95, Yy - .55, .19), _get("caseyellow", (.42, .26, .02), (.68, .46, .05), (.4, .6), 4, .2), .05, (0, 0, .3))
    st.light("SUN", (8, 14, 4), (0, 3, 1), .9, (1, .46, .34), .05)
    q = st.light("AREA", (-3, -4, 8), (1.5, 5, 2), 520, (.42, .54, 1), 5)
    q.visible_glossy = False
    st.light("AREA", (-3.4, -5.0, 4.4), (-.4, -1, 1.0), 150, (1, .78, .60), 2.2).visible_glossy = False
    st.motes(80, ((-3, 6), (-1, 7), (.3, 6)), .009, st.glow("dustblue", (.50, .80, 1), 1.6), F, (.3, 0, .10), 5)
    st.camera((-.5, -8.0, 2.5), (.45, 1.8, 2.75), ctx.move, ctx.amount, F, 27, (1.6, 5, 2.4), 8)
    st.grade((.16, .12, .20), 24, 130, .28, .6, .95, .10)


ALL = (nz_hill, nz_plain, nz_make, nz_weave, nz_drone)
DAY = ((1, .92, .80), (.82, .90, 1), 1.0)
_S = dict(at=(-1.15, -2.4, None), scale=.80, yaw=28, outfit="none", calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY)
SETS = {
    "nz_hill": dict(_S, hero=(1.6, 4.8, 1.9), look=(1.6, 5.0, 2.2), act="amazed", cam=((-.5, -8.0, 2.5), (.45, 1.8, 2.45), 27)),
    "nz_plain": dict(_S, hero=(1.4, 12, -7.5), look=(1.4, 10, -4.0), act="point", cam=((-.5, -7.2, 5.6), (.45, 3.2, -.75), 27)),
    "nz_make": dict(_S, hero=(1.7, 4.4, .6), look=(1.7, 4.2, .8), act="lean_in", cam=((-.5, -8.0, 4.2), (.50, 2.2, 1.35), 28), light=((1, .80, .56), (.72, .82, 1), 1.0)),
    "nz_weave": dict(_S, hero=(1.7, 2.8, 1.8), look=(1.7, 2.8, 2.1), act="amazed", cam=((-.5, -7.8, 2.6), (.50, 1.7, 2.25), 29), at=(-1.15, -2.3, 0), front=dict(at=(-.85, -2.9, 0), yaw=0), light=((1, .86, .66), (.70, .80, 1), .95)),
    "nz_drone": dict(_S, hero=(1.6, 4.6, 2.4), look=(1.6, 5.0, 2.8), act="amazed", cam=((-.5, -8.0, 2.5), (.45, 1.8, 2.75), 27), light=((1, .78, .62), (.45, .62, 1), .9)),
}
