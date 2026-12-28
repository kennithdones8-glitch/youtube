"""The Nazca cat. A giant cat hiding on a desert hillside in Peru, the plain covered in drawings seen from a lookout, how a line is made by moving stones, a loom with cats in the cloth, and drones finding more figures at night."""
import math
import random

import bpy
import numpy as np

import dressing as dr
import scenes_derin as de
import scans as sc
import scenes_falls as fa
import scenes_hell as hell
import scenes_stones as stones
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


def _pampa(name="pampa", glow=None, front=None):
    """The real desert skin, from photographs: rust-dark pebbles over pale yellow-grey earth. The "line" attribute (strength, heaped edge, how clean) uncovers the earth.
    front: (first, last, frames, softness): what lies behind this moving front, by the "along" attribute, comes clean during the shot. glow: lines can shine this colour."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
    big = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": .32, "Detail": 9, "Roughness": .66}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": 11, "Detail": 7, "Roughness": .7}).outputs[0]
    c1, r1, d1 = sc.photo(n, "sandy_gravel_02", .62)
    c2, r2, d2 = sc.photo(n, "gravelly_sand", .50, 1.1)
    k = sc._ramp(n, n.math("ADD", n.math("MULTIPLY", big, .7), n.math("MULTIPLY", fine, .3)), .45, .55)
    c, r, d = sc._mix(n, k, c1, c2), sc._mix(n, k, r1, r2), sc._mix(n, k, d1, d2)
    g1, h1, f1 = sc.photo(n, "dry_ground_rocks", .55, .4)      # a carpet of small stones, thicker in some places
    g2, h2, f2 = sc.photo(n, "river_small_rocks", .80, 1.9)
    g, f_ = sc._mix(n, sc._ramp(n, fine, .47, .53), g1, g2), sc._mix(n, sc._ramp(n, fine, .47, .53), f1, f2)
    g = sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .45, "Value": 1.05, "Color": g}).outputs[0], (1.0, .74, .58))
    cover = sc._ramp(n, n.math("ADD", n.math("MULTIPLY", big, .5), n.math("MULTIPLY", fine, .5)), .40, .52, .25, .92)
    dark = sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .62, "Value": .74, "Color": c}).outputs[0], (.92, .66, .52))
    dark, d = sc._mix(n, cover, dark, g), sc._mix(n, cover, d, f_)
    dark = sc._mix(n, sc._ramp(n, big, .38, .64, 0, .7), dark, sc._mul(n, dark, (.62, .54, .52)))
    p1, q1, e1 = sc.photo(n, "aerial_sand", .33, .6)
    pale = sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .55, "Value": 1.75, "Color": p1}).outputs[0], (1.0, .90, .72))
    pale = sc._mix(n, .35, pale, sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .4, "Value": 1.7, "Color": c}).outputs[0], (1, .90, .74)))
    s = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeAttribute", attribute_name="line").outputs["Vector"]})
    clean = n.math("MULTIPLY", s.outputs[2], sc._ramp(n, fine, .30, .55, .62, 1))
    if front:
        a, z, F, soft = front
        v = n.add("ShaderNodeValue")
        for f, q in ((0, a), (F, z)):
            v.outputs[0].default_value = q
            v.outputs[0].keyframe_insert("default_value", frame=f)
        for w in m.node_tree.animation_data.action.fcurves:
            for q in w.keyframe_points:
                q.interpolation = "LINEAR"
        u = n.math("ADD", n.add("ShaderNodeAttribute", attribute_name="along").outputs["Fac"], n.math("MULTIPLY", n.math("SUBTRACT", fine, .5), soft))
        clean = n.math("MAXIMUM", clean, sc._ramp(n, n.math("SUBTRACT", v.outputs[0], u), 0, soft, 0, .97))
    e = sc._ramp(n, n.math("ADD", s.outputs[0], n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", fine, .5), 2.0), n.math("MULTIPLY", n.math("SUBTRACT", big, .5), 1.0))), .22, .80)
    e = n.math("MULTIPLY", e, clean)
    col = sc._mix(n, e, dark, pale)
    col = sc._mix(n, n.math("MULTIPLY", n.math("MULTIPLY", s.outputs[1], clean), .55), col, sc._mul(n, dark, (.45, .40, .38)))
    n.link(col, b.inputs["Base Color"])
    n.link(sc._mix(n, e, r, q1), b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": sc._mix(n, n.math("MULTIPLY", e, .85), d, e1), "Strength": 1.0, "Distance": .06}).outputs[0], b.inputs["Normal"])
    if glow:
        b.inputs["Emission Color"].default_value = (*glow, 1)
        return m, n, b, e
    return m


def _desert(name, X, Y, res, height, d, w, power=1.0, mat=None, edge=1.6, relief=1.0, along=None):
    """Ground from array functions. d(x, y): distance to the drawing; w: half width of its lines; along(x, y): when the moving front reaches a point."""
    x, y = np.meshgrid(np.linspace(*X, res[0]), np.linspace(*Y, res[1]))
    D = d(x, y)
    L = np.clip((w * 1.5 - D) / w, 0, 1)
    E = np.clip(1 - np.abs(D - w * edge) / (w * .5), 0, 1)
    P = power(x, y) if callable(power) else np.full_like(x, power)
    z = height(x, y) - relief * (.35 * w * L * P - .30 * w * E * P)
    o = de._grid(name, np.stack([x, y, z], -1), None, mat or _pampa())
    o.data.attributes.new("line", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.stack([L, E, P], -1).reshape(-1).astype("f"))
    if along:
        o.data.attributes.new("along", "FLOAT", "POINT").data.foreach_set("value", along(x, y).reshape(-1).astype("f"))
    return o


RUST = ((.70, .54, .45), .50, .50)


def _pebbles():
    src = sc.load("namaqualand_rocks_01", [f"namaqualand_rocks_01_{q}_LOD3" for q in "abcd"])
    sc.tint(src[0], *RUST)
    return src


def _stones(r, spots, k=9.0):
    """Scanned desert stones at (x, y, z, size)."""
    src = _pebbles()
    return [sc.put(src[i % 4], (x, y, z), (r.uniform(-.4, .4), r.uniform(-.4, .4), r.uniform(0, 6.3)), s * k) for i, (x, y, z, s) in enumerate(spots)]


def _boulders(spots):
    """(x, y, z, size, turn, kind)"""
    for x, y, z, s, a, i in spots:
        n, q, w = (("namaqualand_boulder_03", "namaqualand_boulder_03_LOD1", 2.7), ("namaqualand_boulder_04", "namaqualand_boulder_04_LOD1", 2.5), ("namaqualand_boulder_06", "namaqualand_boulder_06_LOD1", .95))[i]
        o, = sc.load(n, [q])
        sc.tint(o, (.80, .66, .56), .45, .62)
        sc.put(o, (x, y, z), (0, 0, a), s / w)


def _far(z=0.0, y=66, h=13, floor=-.6, seed=3, gap=None):
    """Open desert to the horizon and bare mountains behind it. gap: (x0, x1, y0, y1) left open for ground that is already there."""
    B = 190
    if gap:
        a, b, c, d = gap
        v, f = [(-B, -40), (a, -40), (a, d), (-B, d), (b, -40), (B, -40), (B, d), (b, d), (B, B), (-B, B), (a, c), (b, c)], [(0, 1, 2, 3), (4, 5, 6, 7), (3, 6, 8, 9), (1, 4, 11, 10)]
    else:
        v, f = [(-B, -40), (B, -40), (B, B), (-B, B)], [(0, 1, 2, 3)]
    st.mesh_obj("around", [(*q, floor) for q in v], f, _pampa(), False)
    old = set(bpy.data.objects)
    stones._range((1, .80, .66), .82, y, h, seed)
    for o in set(bpy.data.objects) - old:
        o.location.z += z


HX0, HY0, SL = -2.75, 3.0, .66                               # where the cat's feet start on the hill, and the slope's angle


def _slope(x, y):
    """The hill: flat ground, then an even steep face cut by a few dry gullies beside the drawing, rounded over at the top."""
    t = np.clip((y - 2.2) / 1.2, 0, 1)
    f = np.where(y > 2.2, np.where(y < 3.4, .5 * math.tan(SL) * 1.2 * t * t, .6 * math.tan(SL) + (y - 3.4) * math.tan(SL)), 0)
    top = 6.9 + .5 * np.sin(x * .33 + 1.2) + .35 * de._waves(x * .9, x * 0, 21, 14, 1, 8) - .012 * (x - 1.5) ** 2
    q = top - f
    f = np.where(q > .7, f, top - .7 * np.exp(-np.clip((.7 - q) / .7, 0, 30)))
    up = np.clip((y - 2.4) / 2, 0, 1)
    side = np.clip((np.abs(x - 1.3) - 4.4) / 1.6, 0, 1)
    wob = x + .5 * np.sin(y * .9) + .25 * np.sin(y * 2.3 + 1)
    gully = -.26 * side * up * np.clip(np.sin(wob * 3.1) - .1, 0, 1)
    flat = np.clip(np.hypot(x + 1.1, y + 2.5) / 1.6 - .4, 0, 1)
    return f + gully + .13 * de._waves(x * .8, y * .8, 6, 16, .6, 9) * np.clip((y - 1) / 3, 0, 1) + (.035 + .045 * side) * de._waves(x, y, 9, 18, 2, 24) * flat


def _z(fn):
    return lambda x, y: float(fn(np.array([[float(x)]]), np.array([[float(y)]]))[0, 0])


def _near(x, y, art):
    return float(_dist(np.array([[float(x)]]), np.array([[float(y)]]), art)[0, 0])


def _tripod(x, y, z, yaw=0.0, k=1.0):
    """A field camera on a wooden tripod, aimed up the hill."""
    wood = _wood("tripodwood", (1.1, .85, .62), .9)
    for i in range(3):
        a = TAU * i / 3 + .5
        st.tube("tripod", [(x + .40 * k * math.cos(a), y + .40 * k * math.sin(a), z - .04), (x + .2 * k * math.cos(a), y + .2 * k * math.sin(a), z + .55 * k), (x + .03 * math.cos(a), y + .03 * math.sin(a), z + 1.10 * k)], .020 * k, wood)
    st.lathe("tripodhead", [(0, 0), (.07 * k, 0), (.07 * k, .05 * k), (0, .05 * k)], hell._metal("tripodsteel", (1, 1, 1), 1.0, .3), 24).location = (x, y, z + 1.08 * k)
    o, = sc.load("Camera_01", ["Camera_01"])
    sc.put(o, (x, y, z + 1.13 * k), (-.35, 0, yaw), 2.6 * k)


def _wood(name, mul=(1, .82, .62), val=.8, scale=.9):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m, n, b = st.material(name)
    c, r, d = sc.photo(n, "old_wood_floor", scale, .0, n.add("ShaderNodeTexCoord").outputs["Object"])
    n.link(sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .8, "Value": val, "Color": c}).outputs[0], mul), b.inputs["Base Color"])
    n.link(r, b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": .8, "Distance": .012}).outputs[0], b.inputs["Normal"])
    return m


def nz_hill(ctx):
    """A desert hillside in southern Peru with a giant cat drawn on it. show=faint: worn almost to nothing. clean: its lines come back out of the dust, one after another. sunset: whole again, in the last light."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2020)
    show = ctx.p.get("show", "faint")
    look = "dusk" if show == "sunset" else "desert"
    sc.mood(look, (1, 5, 2), (-9.0, -3.2, 2.6) if show == "sunset" else (-7.5, -3.5, 5.0))
    k = .74
    cs = math.cos(SL)
    art = [np.stack([p[:, 0] + HX0, HY0 + .35 + p[:, 1] * cs], -1) for p in _place(_cat(), 0, 0, k)]
    n = lambda x, y: de._waves(x * 1.4, y * 1.4, 44, 18, .8, 9)
    worn = lambda x, y: np.clip(.30 + .28 * n(x, y), .06, .50)
    X0, X1 = HX0 - .4, HX0 + 10.9 * k
    mat = _pampa("pampaclean", None, (X0 - .3, X1 + .8, int(F * .86), .5)) if show == "clean" else _pampa()
    _desert("hillface", (-9, 12), (-5.6, 13.5), (1000, 900), _slope, lambda x, y: _dist(x, y, art), .066, 1.0 if show == "sunset" else worn, mat, along=lambda x, y: x)
    _far()
    z = _z(_slope)
    spots = []
    while len(spots) < 900:
        x, y = r.uniform(-7.5, 10), r.uniform(-3.4, 11)
        if _near(x, y, art) > .13 and math.hypot(x + 1.1, y + 2.5) > 1.0:
            s = r.uniform(.018, .060) * (2.2 if r.random() < .07 and not (-3 < x < 5.6 and 3 < y < 8) else 1)
            spots.append((x, y, z(x, y) - .01, s))
    _stones(r, spots)
    _boulders([(x, y, z(x, y) - .12, s, a, i) for x, y, s, a, i in ((-5.6, 6.4, 1.3, 1, 0), (7.4, 4.3, 1.1, 2, 1), (6.6, 7.4, .9, 4, 2), (-5.0, 2.4, .9, 3, 2), (4.9, 1.0, .75, 5, 1), (8.2, 8.6, 1.4, .5, 0))])
    if show == "faint":
        _tripod(2.75, .55, z(2.75, .55), 2.95)
    elif show == "clean":
        wood, cord = _wood("pegwood", (1, .78, .55), 1.0), _get("whitecord", (.56, .55, .50), (.82, .81, .76), (.7, .9), 8, .3)
        for u0, v0, u1, v1 in ((-.4, -.5, 10.9, -.5), (-.4, 6.8, 10.9, 6.8), (-.4, -.5, -.4, 6.8), (10.9, -.5, 10.9, 6.8)):
            P = []
            for q in range(13):
                x, y = HX0 + (u0 + (u1 - u0) * q / 12) * k, HY0 + .35 + (v0 + (v1 - v0) * q / 12) * k * cs
                P.append((x, y, z(x, y) + (.15 if q % 3 == 0 else .12)))
                if q % 3 == 0:
                    st.tube("peg", [(x, y, z(x, y) - .05), (x, y, z(x, y) + .08), (x, y, z(x, y) + .20)], .015, wood)
            st.tube("cord", P, .005, cord)
        pts = np.concatenate(art)
        T = F * .86 / fps

        def place(i, t):                                      # dust lifts off the lines just as they come clean
            life = 1.5
            t0 = -life + (T + life) * ((i * .618) % 1)
            u = (t - t0) / life
            if not 0 <= u <= 1:
                return 0, 40, -9, .01, 0
            x = X0 + (X1 - X0) * max(0, min(1, t0 / T))
            q = pts[np.abs(pts[:, 0] - x).argsort()[:24]]
            p = q[(i * 7) % len(q)]
            return p[0] + .35 * u, p[1] - .15, z(p[0], p[1]) + .06 + .40 * u, .35 + .9 * u, .30 * math.sin(math.pi * u) ** .8
        stones._dirt(ctx, 34, place, .55, ((.58, .42, .29), (.78, .62, .46)), 7)
    if show == "sunset":
        st.light("SUN", (-8.0, 1.8, 4.6), (1, 5, 2), 3.4, (1, .62, .26), .012)
        st.light("AREA", (4.6, -4.8, 5), (0, 1, 1), 160, (.62, .72, 1), 3).visible_glossy = False
    else:
        st.light("AREA", (4.4, -5.0, 4.8), (.6, .6, .8), 130, (.66, .80, 1), 3).visible_glossy = False
    st.motes(80, ((-3, 6), (-1, 7), (.3, 5)), .006, st.surface("mote_dust", (.5, .36, .22), (.8, .6, .4)), F, (.5, 0, .06), 5)
    st.camera((-.5, -8.0, 2.5), (.45, 1.8, 2.45), ctx.move, ctx.amount, F, 27, (1.6, 5, 2.2), 8)
    sc.finish(look, .4 if show == "sunset" else 1.0, -.12 if show == "sunset" else 0)


def nz_plain(ctx):
    """From a rocky lookout: the whole desert plain far below covered in giant drawings, hummingbird, monkey, spider, killer whale, and lines running dead straight to the mountains."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1927)
    sc.mood("desert", (0, 16, -8), (-8, -3.0, 5.0))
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
    wash = lambda x, y: np.clip(np.sin(x * .33 + 1.4 * np.sin(y * .11)) - .93, 0, 1) * 8 * np.clip((np.abs(x - 4) - 9) / 5, 0, 1)      # dry stream beds
    rim = lambda x, y: np.clip(np.minimum.reduce([x + 34, 40 - x, 70 - y]) / 7, 0, 1)
    gz = lambda x, y: Z + rim(x, y) * (.22 * de._waves(x * .25, y * .25, 5, 16, .8, 12) + .05 * de._waves(x, y, 8, 16, .8, 10) - .6 * wash(x, y))
    fade = lambda x, y: np.clip(.86 + .22 * de._waves(x * .6, y * .6, 14, 16, .8, 9), .55, 1)
    _desert("plain", (-34, 40), (2, 70), (1150, 1050), gz, d, 1.0, fade, None, 1.7, .02)
    _far(Z + .28, 104, 8, Z, gap=(-34, 40, 2, 70))
    z = _z(gz)
    # the lookout: a shelf of real rock with loose stones on it
    edge = lambda x: -.75 + .3 * math.sin(x * .9 + 1) + .35 * st.fbm(x, 3, 1.2, 4, 2)
    keep = lambda x, y: 1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.5) / 1.2) ** 2)
    top = lambda x, y: (.045 * st.fbm(x, y, 1.6, 4, 4) + .030 * st.fbm(x, y, .30, 5, 9)) * keep(x, y)
    st.terrain("lookout", 16, 460, lambda x, y: top(x, y) if y < edge(x) else -min(7.8, (y - edge(x)) * 6 + .5 * st.fbm(x, y, .5, 4, 7)), _pampa(), (.6, -3.4))
    _stones(r, [(x, y, top(x, y) - .01, s) for x, y, s in ((r.uniform(-4, 5), r.uniform(-4.2, -.9), r.uniform(.016, .07)) for _ in range(230)) if y < edge(x) - .1 and math.hypot(x + 1.1, y + 2.5) > .9])
    _boulders([(2.45, -1.55, -.10, .95, 1.0, 0), (3.5, -2.1, -.10, .7, 3.0, 1), (-3.0, -1.35, -.08, .8, 5.0, 2), (1.55, -1.25, -.05, .38, 2.0, 2)])
    st.light("AREA", (-3.4, -5.4, 4.6), (-.6, -1.5, .8), 90, (1, .92, .82), 2.4).visible_glossy = False
    st.motes(70, ((-4, 6), (0, 9), (-3, 4)), .008, st.surface("mote_dust", (.5, .36, .22), (.8, .6, .4)), F, (.8, 0, .05), 5)
    st.camera((-.5, -7.2, 5.6), (.45, 3.2, -.75), ctx.move, ctx.amount, F, 27, (1.6, 16, -7), 9)
    sc.finish("desert", .8)


def nz_make(ctx):
    """How it was done: a great spiral half drawn. One by one the dark stones move off the desert skin to the side, and the pale earth underneath becomes the line."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(100)
    sc.mood("desert", (1, 4, 0), (-7.5, -2.0, 3.6))
    a = np.linspace(0, 4.4 * math.pi, 260)                    # from the middle outward; the rest gets cleared during the shot
    R = .55 + 3.15 * a / a[-1]
    CX, CY = 1.75, 4.9
    sp = np.stack([CX + R * np.cos(a - 1.2), CY + R * 1.15 * np.sin(a - 1.2)], -1)
    far = [np.array([(-9, 17), (22, 30)], float), np.array([(6, 12), (-7, 34)], float)]
    A, B, W = 142.0, 259.0, .145                              # the front runs from point A to point B of the spiral
    T = F * .90

    def nearest(x, y):
        """Distance to the spiral, and how far along it that is."""
        d, u = np.full(x.shape, 99.0), np.full(x.shape, 999.0)
        for i in range(len(sp) - 1):
            p, v = sp[i], sp[i + 1] - sp[i]
            t = np.clip(((x - p[0]) * v[0] + (y - p[1]) * v[1]) / (v @ v), 0, 1)
            q = np.hypot(x - p[0] - t * v[0], y - p[1] - t * v[1])
            u, d = np.where(q < d, i + t, u), np.minimum(d, q)
        return d, u
    h = lambda x, y: .07 * de._waves(x * .7, y * .7, 12, 16, .7, 12) * np.clip(np.hypot(x + 1.1, y + 2.5) / 1.6 - .4, 0, 1)
    keep = {}

    def dist(x, y):
        keep["d"], keep["u"] = nearest(x, y)
        keep["f"] = _dist(x, y, far)
        return np.minimum(keep["d"], keep["f"])
    on = lambda x, y: np.where(keep["f"] < keep["d"], .9, np.where(keep["u"] < A, 1.0, 0.0))
    _desert("flat", (-11, 15), (-6, 24), (1000, 1100), h, dist, W, on, _pampa("pampamake", None, (A, B + 4, int(T), 3.0)), 1.5, .45, along=lambda x, y: np.where(keep["f"] < keep["d"], 999.0, keep["u"]))
    _far(0, 66, 13, -.35)
    z = _z(h)
    src = _pebbles()
    cs, spots = lambda x, y: tuple(float(q[0, 0]) for q in nearest(np.array([[float(x)]]), np.array([[float(y)]]))), []
    while len(spots) < 950:
        x, y = r.uniform(-6.5, 9.5), r.uniform(-3.8, 13)
        if cs(x, y)[0] > .27 and math.hypot(x + 1.1, y + 2.5) > 1.0:
            s = r.uniform(.020, .062)
            spots.append((x, y, z(x, y) - .01, s))

    def bank(i, side, g):
        p, t = sp[i], sp[min(i + 1, len(sp) - 1)] - sp[max(i - 1, 0)]
        t = t / np.hypot(*t)
        return p[0] - side * t[1] * g, p[1] + side * t[0] * g
    for i in range(0, int(A)):                                # banked along the finished part
        for side in (-1, 1):
            for _ in range(1 + 2 * (R[i] > 1.2)):
                x, y = bank(i, side, r.uniform(.21, .31))
                spots.append((x, y, z(x, y) - .005, r.uniform(.036, .078)))
    _stones(r, spots)
    for i in range(int(A), len(sp) - 1):                      # still on the line: each hops aside as the front reaches it
        for j in range(5):
            s, side = r.uniform(.034, .078), (-1, 1)[j % 2]
            x0, y0 = bank(i, side, r.uniform(.0, .13))
            x1, y1 = bank(i, side, r.uniform(.22, .34))
            o = sc.put(src[(i + j) % 4], (x0, y0, z(x0, y0) - .005), (r.uniform(-.4, .4), r.uniform(-.4, .4), r.uniform(0, 6.3)), s * 9)
            f0 = T * (i - A) / (B + 4 - A) - r.uniform(2, 9)
            e0, tip = tuple(o.rotation_euler), r.uniform(1.2, 2.8) * side
            for q in range(5):
                u = q / 4
                f = max(0, f0) + u * 10
                o.location = (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, z(x0, y0) - .005 + .22 * math.sin(math.pi * u) * (.6 + s * 8))
                o.rotation_euler = (e0[0], e0[1] + tip * u, e0[2] + .8 * u)
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("rotation_euler", frame=f)

    def place(i, t):
        life = 1.0
        t0 = -life + (T / fps + life) * ((i * .618) % 1)
        u = (t - t0) / life
        if not 0 <= u <= 1:
            return 0, 40, -9, .01, 0
        p = sp[int(max(A, min(B, A + (B + 4 - A) * t0 * fps / T)))]
        return p[0] + .30 * u, p[1] - .1, .06 + .22 * u, .3 + .7 * u, .26 * math.sin(math.pi * u) ** .8
    stones._dirt(ctx, 22, place, .5, ((.58, .42, .29), (.78, .62, .46)), 7)
    _boulders([(5.9, 2.4, -.10, .8, 1, 0), (-4.4, 3.2, -.10, 1.0, 3, 1), (7.0, 9.8, -.10, 1.2, 2, 2), (-3.4, 10.4, -.1, .9, 5, 0)])
    st.light("AREA", (4.4, -5.0, 4.8), (.6, .6, .8), 120, (.66, .80, 1), 3).visible_glossy = False
    st.motes(80, ((-3, 6), (-1, 8), (.1, 2.5)), .006, st.surface("mote_dust", (.5, .36, .22), (.8, .6, .4)), F, (.7, 0, .05), 5)
    st.camera((-.5, -8.0, 4.2), (.50, 2.2, 1.35), ctx.move, ctx.amount, F, 28, (1.7, 4.6, .4), 8)
    sc.finish("desert")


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
YARN = (((.30, .026, .020), (.46, .060, .040)), ((.50, .31, .08), (.70, .49, .17)), ((.026, .048, .115), (.060, .105, .230)), ((.052, .095, .040), (.120, .200, .085)), ((.54, .47, .35), (.74, .67, .53)), ((.014, .011, .012), (.040, .032, .034)), ((.46, .13, .026), (.68, .27, .07)))


def _yarn(i, ball=False):
    """Hand-spun dyed wool. In cloth: over-and-under threads you can count. On a ball: wound strands."""
    name = ("ballyarn%d" if ball else "yarn%d") % (i % 7)
    m = bpy.data.materials.get(name)
    if m:
        return m
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    dye = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1.5, 1.5, 9)}).outputs[0], "Scale": 2.2, "Detail": 6, "Roughness": .7}).outputs[0]
    fuzz = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 190, "Detail": 3}).outputs[0]
    col = n.ramp(n.math("ADD", n.math("MULTIPLY", dye, .7), n.math("MULTIPLY", fuzz, .3)), [(.36, YARN[i % 7][0]), (.64, YARN[i % 7][1])])
    if ball:
        w = n.add("ShaderNodeTexWave", {"Vector": co, "Scale": 13, "Distortion": 7, "Detail": 2, "Detail Scale": .8}, bands_direction="DIAGONAL").outputs[1]
        hgt, deep = n.math("ADD", w, n.math("MULTIPLY", fuzz, .5)), .016
    else:
        x, _, z = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[:3]
        s = lambda v, f, p=0: n.math("SINE", n.math("ADD", n.math("MULTIPLY", v, f), p))
        hgt = n.math("ADD", n.math("MULTIPLY", n.math("ABSOLUTE", s(z, 150)), n.math("ADD", 1.0, n.math("MULTIPLY", n.math("MULTIPLY", s(x, 210), s(z, 75)), .6))), n.math("MULTIPLY", fuzz, .5))
        deep = .010
        col = sc._mix(n, sc._ramp(n, hgt, .2, .9, .55, 0), col, sc._mul(n, col, (.35, .32, .32)))
    if ball:
        col = sc._mix(n, sc._ramp(n, w, .0, .45, .6, 0), col, sc._mul(n, col, (.30, .28, .28)))
    n.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .95
    b.inputs["Specular IOR Level"].default_value = .15
    n.link(n.add("ShaderNodeBump", {"Height": hgt, "Strength": .9, "Distance": deep}).outputs[0], b.inputs["Normal"])
    return m


def _cloth(name, W, H, loc, cols, rows, base, parent=None, rot=(0, 0, 0), done=1.0, wave=.02, fringe=False):
    """Woven cloth with rows of cats in it. cols, rows: how many cats; done: how much is woven, from the bottom up."""
    pw, ph = 18, 15
    nx, ny = cols * pw + 4, rows * ph + 4
    v, f, mi = [], [], []
    keep = int(ny * done)
    for j in range(keep + 1):
        for i in range(nx + 1):
            x, z = -W / 2 + W * i / nx, H * j / ny
            v.append((x + .004 * math.sin(z * 7), wave * math.sin(x * 5 + z * 3) + wave * .5 * math.sin(z * 9 + x * 2) + wave * .8 * math.sin(x * 11) * (1 - z / H), z + .004 * math.sin(x * 9)))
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
    o = st.mesh_obj(name, v, f, None, True, parent)
    for i in range(7):
        o.data.materials.append(_yarn(i))
    o.data.polygons.foreach_set("material_index", mi)
    s = o.modifiers.new("s", "SOLIDIFY")
    s.thickness = .018
    o.location, o.rotation_euler = loc, rot
    if fringe:
        r = random.Random(4)
        for i in range(int(W / .035)):
            x, L = -W / 2 + .035 * (i + .5), r.uniform(.13, .19)
            st.tube("fringe", [(x, wave * math.sin(x * 5), .01), (x + r.uniform(-.01, .01), -.01, -L / 2), (x + r.uniform(-.02, .02), 0, -L)], .008, _yarn((1, 6)[i // 3 % 2]), o)
    return o


def _clay(name, mul, val=1.0, tex="brown_mud_03", scale=.7):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m, n, b = st.material(name)
    c, q, d = sc.photo(n, tex, scale)
    c2, q2, d2 = sc.photo(n, "worn_plaster_wall", scale * .45, .7)
    c = sc._mix(n, .55, n.add("ShaderNodeHueSaturation", {"Saturation": .55, "Value": 1.5, "Color": c}).outputs[0], c2)
    n.link(sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .9, "Value": val, "Color": c}).outputs[0], mul), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .93
    n.link(n.add("ShaderNodeBump", {"Height": sc._mix(n, .5, d, d2), "Strength": .9, "Distance": .035}).outputs[0], b.inputs["Normal"])
    return m


def nz_weave(ctx):
    """An adobe room on the coast, long ago: a tall loom with a cloth full of cats half finished, balls of dyed wool, finished cloths on the wall, and the desert outside the window."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(500)
    sc.mood("desert", (.4, 2.4, .3), (-6.9, 7.1, 5.9), .8)
    adobe = _clay("adobe", (1.0, .76, .56), 1.25)
    Y = 4.6
    x, z = np.meshgrid(np.linspace(-6, 7.5, 640), np.linspace(-.1, 7.2, 420))
    y = Y + .07 * de._waves(x, z, 5, 22, .8, 18) + .02 * np.abs(np.sin(z * 7.5 + .3 * np.sin(x * 2)))          # hand-laid courses under the mud
    WX, WZ, WW, WH = -2.0, 2.75, .80, .85
    hole = (np.abs(x - WX) < WW - .05 * np.abs(z - WZ) + .03 * np.sin(z * 9)) & (np.abs(z - WZ) < WH + .03 * np.sin(x * 11))
    de._grid("adobewall", np.stack([x, y, z], -1), ~hole, adobe)
    for sz, lo in (((.42, .55, 2 * WH + .5), (WX - WW - .16, Y + .33, WZ)), ((.42, .55, 2 * WH + .5), (WX + WW + .16, Y + .33, WZ)), ((2 * WW + .7, .55, .36), (WX, Y + .33, WZ - WH - .14)), ((2 * WW + .7, .55, .36), (WX, Y + .33, WZ + WH + .14))):
        st.box("reveal", sz, lo, adobe, .05)
    st.tube("lintel", [(WX - WW - .35, Y - .02, WZ + WH + .10), (WX, Y - .03, WZ + WH + .12), (WX + WW + .35, Y - .02, WZ + WH + .10)], .085, _wood("roofpole", (.95, .72, .52), .62))
    st.terrain("outside", 120, 160, lambda x, y: -.3 + .5 * st.fbm(x, y, 6, 4, 2) if y > Y + 3 else -1, _pampa(), (0, 63))
    stones._range((1, .80, .66), .95, 60, 6)
    st.terrain("earthfloor", 18, 320, lambda x, y: .035 * st.fbm(x, y, .9, 7, 3) * (1 - _bump(x, y, -1.1, -2.5, 1.2)), _clay("earthfloor", (.86, .64, .47), 1.0, "brown_mud_03", .5), (.7, -.5))
    _stones(r, [(x, y, 0, r.uniform(.006, .016)) for x, y in ((r.uniform(-5, 6), r.uniform(-4, 4.4)) for _ in range(120)) if math.hypot(x + 1.1, y + 2.5) > .9])
    pole, cane = _wood("roofpole"), _wood("cane", (1.15, .92, .55), 1.15, 1.6)
    for i in range(7):
        x = -4.6 + 1.65 * i
        st.tube("beam", [(x, -4, 6.0), (x + .06, 0, 5.94), (x, Y + .2, 5.9)], .11, pole)
    for i in range(84):
        yy = -3.6 + .1 * i
        st.tube("roofcane", [(-5.5, yy, 6.14 + r.uniform(-.02, .02)), (.8, yy + r.uniform(-.04, .04), 6.14), (7.2, yy, 6.14)], .036, cane)
    # the loom
    LX, LY, LW, LH = 1.75, 2.9, 2.55, 3.35
    for s in (-1, 1):
        x = LX + s * (LW / 2 + .20)
        st.tube("loompost", [(x + .02 * s, LY, -.05), (x - .02, LY + .02, 1.3), (x + .03, LY + .04, 2.7), (x, LY + .10, 4.25)], .075, pole)
        for zz in (.42, 4.0):                                 # rope lashings
            st.tube("lashing", [(x + .092 * math.cos(i * .8), LY - .02 + .02 * zz + .115 * math.sin(i * .8), zz - .07 + .0045 * i) for i in range(36)], .013, _yarn(4, True))
    for zz in (.42, 4.0):
        st.tube("loombar", [(LX - LW / 2 - .42, LY - .04 + .02 * zz, zz), (LX, LY - .05 + .02 * zz, zz + .015), (LX + LW / 2 + .42, LY - .04 + .02 * zz, zz)], .06, pole)
    _cloth("loomcloth", LW, LH, (LX, LY - .03, .48), 4, 6, 0, None, (-.02, 0, 0), .56, .006)
    wt = .48 + LH * .56
    v, f = [], []
    for i in range(170):
        x = LX - LW / 2 + LW * (i + .5) / 170
        q, w, dy = len(v), .0045, .035 * (-1) ** i
        v += [(x - w, LY - .02, wt - .03), (x + w, LY - .02, wt - .03), (x + w, LY + .02 + dy, wt + .7), (x - w, LY + .02 + dy, wt + .7), (x + w, LY + .04, 3.98), (x - w, LY + .04, 3.98)]
        f += [(q, q + 1, q + 2, q + 3), (q + 3, q + 2, q + 4, q + 5)]
    st.mesh_obj("warp", v, f, _yarn(4, True), False)
    for i, zz in enumerate((wt + .42, wt + .85)):             # the rods that part the threads rise and fall a little
        o = st.tube("heddle", [(LX - LW / 2 - .15, LY - .06, zz), (LX, LY - .06, zz), (LX + LW / 2 + .15, LY - .06, zz)], .026, cane)
        for g in range(0, F + 3, 3):
            o.location.z = .03 * math.sin(g / fps * 1.3 + i * math.pi)
            o.keyframe_insert("location", frame=g)
    e = st.empty("bobbin", (0, 0, 0))                         # a bobbin of gold wool hanging by its thread from the row being woven
    bx = LX + .55
    st.tube("bobbinstick", [(-.16, 0, 0), (0, 0, 0), (.16, 0, 0)], .014, cane, e)
    dr.ball("bobbinwool", .055, _yarn(1, True), (0, 0, 0), e, .9, 20).scale = (1.7, 1, 1)
    st.tube("bobbinthread", [(0, 0, 0), (0, .02, .30), (0, .06, .62)], .006, _yarn(1, True), e)
    e.location = (bx, LY - .10, wt - .62)
    for g in range(0, F + 3, 3):
        e.rotation_euler = (0, .10 * math.sin(g / fps * 1.9), 0)
        e.location.x = bx - .06 * math.sin(g / fps * 1.9)
        e.keyframe_insert("rotation_euler", frame=g)
        e.keyframe_insert("location", frame=g)

    wick, n, b = st.material("basketwick")
    x_, y_, z_ = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Object"]}).outputs[:3]
    an = n.math("ARCTAN2", y_, x_)
    row = n.math("SINE", n.math("MULTIPLY", z_, 130))
    ov = n.math("ABSOLUTE", n.math("SINE", n.math("ADD", n.math("MULTIPLY", an, 18), n.math("MULTIPLY", n.math("ROUND", n.math("MULTIPLY", z_, 41.4)), 1.571))))
    hh = n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", row, .5), .5), n.math("ADD", .35, ov))
    straw = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeCombineXYZ", {0: n.math("MULTIPLY", an, 3), 2: n.math("MULTIPLY", z_, 40)}).outputs[0], "Scale": 1.2, "Detail": 6}).outputs[0]
    col = n.ramp(straw, [(.36, (.20, .115, .045)), (.62, (.44, .29, .135))])
    n.link(sc._mix(n, sc._ramp(n, hh, .1, .7, .75, 0), col, sc._mul(n, col, (.25, .22, .20))), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .8
    n.link(n.add("ShaderNodeBump", {"Height": hh, "Strength": 1.0, "Distance": .016}).outputs[0], b.inputs["Normal"])

    def ball(x, y, z, R, i):
        o = dr.ball("yarnball", R, _yarn(i, True), (x, y, z), None, .93, 34)
        o.rotation_euler = (r.uniform(0, 3), r.uniform(0, 3), r.uniform(0, 3))
        for q in range(9):                                    # the outermost turns stand proud
            a, b = r.uniform(0, TAU), r.uniform(0, math.pi)
            u, w = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)])
            st.tube("strand", [tuple(np.array((x, y, z)) + R * .985 * (u * math.cos(t) + w * math.sin(t))) for t in np.linspace(0, TAU, 25)], R * .045, _yarn(i, True))
    for x, y, k in ((.05, 1.55, 1.25), (3.5, .95, 1.0)):
        o = st.lathe("yarnbasket", [(0, 0), (.24, 0), (.30, .08), (.34, .20), (.37, .33), (.39, .35), (.35, .33), (.31, .18), (0, .10)], wick, 64)
        o.location, o.scale = (x, y, 0), (k,) * 3
        for q in range(7):
            a = TAU * q / 6
            ball(x + (.19 * k * math.cos(a) if q < 6 else 0), y + (.19 * k * math.sin(a) if q < 6 else 0), .30 * k + (.12 * k if q == 6 else 0), .125 * k, q)
    for i, (x, y, R) in enumerate(((.86, .95, .13), (1.45, .70, .10), (2.45, .85, .12), (.45, .60, .09))):
        ball(x, y, R, R, i + 1)
    # finished cloths on the wall
    _cloth("wallcloth", 1.35, 1.9, (-.05, Y - .16, 2.75), 2, 3, 2, wave=.022, fringe=True)
    _cloth("wallcloth", 1.55, 1.75, (4.35, Y - .16, 2.55), 2, 3, 5, wave=.022, fringe=True)
    st.tube("clothrod", [(-.85, Y - .16, 4.67), (-.05, Y - .16, 4.68), (.75, Y - .16, 4.67)], .030, cane)
    st.tube("clothrod", [(3.45, Y - .16, 4.32), (4.35, Y - .16, 4.33), (5.25, Y - .16, 4.32)], .030, cane)
    pot = [(0, 0), (.16, 0), (.30, .12), (.37, .30), (.34, .48), (.21, .60), (.165, .66), (.19, .74), (.205, .755), (.17, .74), (.14, .66), (.18, .58), (0, .50)]
    for i, (x, y, k, m) in enumerate(((-3.0, 3.6, 1.15, 0), (-2.2, 3.85, .8, 1), (-1.35, 3.95, .95, 0), (4.75, 3.6, 1.2, 1))):
        o = st.lathe("claypot", pot, (_clay("redclay", (.95, .50, .34), 1.05, scale=1.6), _clay("paleclay", (1.0, .78, .58), 1.25, scale=1.4))[m], 56)
        o.location, o.scale, o.rotation_euler = (x, y, 0), (k, k, k * (1, .85, 1.1, .95)[i]), (0, 0, i)
    q = st.light("AREA", (WX, Y + .9, WZ + .2), (.9, .5, .8), 260, (1, .90, .76), 1.4)
    q.visible_camera = q.visible_glossy = False
    q = st.light("AREA", (.4, -.6, 5.4), (LX, LY, 1.7), 230, (1, .86, .68), 1.8)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -5, 4.6), (0, .4, 1), 130, (1, .88, .72), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4, 5), (1.6, 2, 1.4), 110, (.66, .78, 1), 3).visible_glossy = False
    st.motes(120, ((-2, 4), (0, 4.4), (.3, 4.6)), .006, st.glow("dustgold", (1, .86, .62), 1.4), F, (.05, 0, .06), 5)
    st.camera((-.5, -7.8, 2.6), (.50, 1.7, 2.25), ctx.move, ctx.amount, F, 29, (1.7, 2.7, 1.8), 7)
    st.grade((.70, .66, .62), 40, 300, .15, .5, 1.1, .10, .6)


def _drone(ctx, loc, k, seed, target):
    """A survey drone holding its place on the wind, a working light under it."""
    F, fps = ctx.frames, ctx.fps
    e = st.empty("drone", loc)
    e.scale = (k,) * 3
    shell, dark = _get("droneshell", (.050, .053, .058), (.075, .080, .085), (.30, .45), 40, .02), _get("lampblack", (.012, .012, .012), (.030, .030, .030), (.45, .6), 30, .03)
    st.box("body", (.50, .30, .13), (0, 0, 0), shell, .05, parent=e)
    st.box("battery", (.30, .20, .07), (0, .02, .08), dark, .02, parent=e)
    st.tube("gimbal", [(-.08, -.10, -.06), (-.09, -.11, -.14), (0, -.11, -.19), (.09, -.11, -.14), (.08, -.10, -.06)], .012, dark, e)
    dr.ball("camera", .070, dark, (0, -.11, -.14), e, 1, 24)
    dr.ball("lens", .036, st.glow("lensglow", (.85, .95, 1), 14), (0, -.16, -.17), e, 1, 14)
    blur = dr.glass("rotorblur", (.20, .22, .25), .22)
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        st.tube("arm", [(sx * .18, sy * .12, .02), (sx * .36, sy * .28, .05), (sx * .52, sy * .42, .06)], .022, shell, e)
        st.lathe("motor", [(0, .11), (.035, .11), (.045, .08), (.045, 0), (0, 0)], dark, 24, e).location = (sx * .52, sy * .42, .03)
        st.lathe("rotor", [(0, .002), (.29, .002), (.29, -.002), (0, -.002)], blur, 40, e).location = (sx * .52, sy * .42, .155)
        st.tube("skid", [(sx * .16, sy * .10, -.05), (sx * .20, sy * .14, -.16), (sx * .22, sy * .15, -.24)], .010, dark, e)
        b = st.box("rotorblade", (.56, .030, .006), (sx * .52, sy * .42, .155), dark, 0, parent=e)
        for f in range(0, F + 2, 2):
            b.rotation_euler = (0, 0, f * 1.3 + i)
            b.keyframe_insert("rotation_euler", frame=f)
        dr.ball("navlight", .016, st.glow(("navred", "navgreen")[sx > 0], ((1, .10, .05), (.10, 1, .30))[sx > 0], 26), (sx * .52, sy * .42, .01), e, 1, 10)
    for f in range(0, F + 3, 3):
        t = f / fps
        e.location = (loc[0] + .10 * math.sin(t * .9 + seed), loc[1] + .08 * math.sin(t * .7 + seed * 2), loc[2] + .07 * math.sin(t * 1.3 + seed))
        e.rotation_euler = (.05 * math.sin(t * 1.1 + seed), .06 * math.sin(t * .9 + seed), .1 * seed)
        e.keyframe_insert("location", frame=f)
        e.keyframe_insert("rotation_euler", frame=f)
    q = st.light("SPOT", (loc[0], loc[1], loc[2] - .3 * k), target, 520, (.86, .94, 1), .05, .75, .6)
    q.visible_camera = False
    return e


def nz_drone(ctx):
    """Nightfall in the desert. Survey drones light up a hillside, and where they pass, faint old figures come out one after another: little people, cats, a killer whale, a spider."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(303)
    sc.mood("stars", (0, 3, 0))
    cs = math.cos(SL)
    lay = [(_person(), -2.5, 5.1, .40), (_cat(), .10, 3.35, .235), (_orca(), 2.75, 4.7, .33), (_person(), 1.35, 5.75, .36), (_spider(), 3.75, 6.7, .24), (_cat(), -1.75, 7.3, .20), (_person(), -.60, 5.35, .27)]
    groups = [[np.stack([p[:, 0], y0 + (p[:, 1] - y0) * cs], -1) for p in _place(s, x0, y0, k)] for s, x0, y0, k in lay]
    m, n, b, e = _pampa("pampaglow", (.80, .92, 1))
    x, y = np.meshgrid(np.linspace(-9, 12, 1000), np.linspace(-5.6, 13.5, 900))
    ds = [_dist(x, y, g) for g in groups]
    w = .030
    L = np.clip((w * 1.6 - np.minimum.reduce(ds)) / w, 0, 1)
    o = de._grid("hillface", np.stack([x, y, _slope(x, y)], -1), None, m)
    o.data.attributes.new("line", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.stack([L, L * 0, np.full_like(L, .80)], -1).reshape(-1).astype("f"))
    o.data.attributes.new("turn", "FLOAT", "POINT").data.foreach_set("value", np.argmin(np.stack(ds), 0).reshape(-1).astype("f"))      # which figure a point belongs to: it lights up in its turn
    clock = n.add("ShaderNodeValue")
    for f, v in ((0, 1.6), (F, 9.0)):
        clock.outputs[0].default_value = v
        clock.outputs[0].keyframe_insert("default_value", frame=f)
    on = sc._ramp(n, n.math("SUBTRACT", clock.outputs[0], n.add("ShaderNodeAttribute", attribute_name="turn").outputs["Fac"]), 0, .7)
    n.link(n.math("MULTIPLY", n.math("MULTIPLY", on, e), .30), b.inputs["Emission Strength"])
    _far()
    zf = _z(_slope)
    _stones(r, [(x, y, zf(x, y) - .01, r.uniform(.018, .060)) for x, y in ((r.uniform(-7, 9), r.uniform(-3.4, 11)) for _ in range(700)) if math.hypot(x + 1.1, y + 2.5) > 1.0 and min(_near(x, y, g) for g in groups) > .08])
    _boulders([(x, y, zf(x, y) - .12, s, a, i) for x, y, s, a, i in ((-5.6, 6.4, 1.3, 1, 0), (7.4, 4.3, 1.1, 2, 1), (6.6, 7.4, .9, 4, 2), (-5.0, 2.4, .9, 3, 2), (8.2, 8.6, 1.4, .5, 0))])
    for i, (l, k, t) in enumerate((((.9, 3.2, 4.75), .85, (1.0, 4.1)), ((3.7, 4.4, 6.0), .72, (3.7, 5.3)), ((-2.0, 5.0, 6.3), .62, (-1.9, 6.0)))):
        _drone(ctx, l, k, i + 1, (*t, zf(*t) - .1))
    # the survey team's gear: a crate for a table, a laptop, a lantern
    X, Y0 = 2.7, .75
    crate, = sc.load("wooden_crate_02", ["wooden_crate_02_crate"])
    sc.put(crate, (X, Y0, zf(X, Y0)), (0, 0, .15), 1.7)
    T = sc.top(X, Y0, 4)
    T = max(.62, min(1.1, zf(X, Y0) + crate.dimensions.z * 1.7)) if T < .2 else T
    dark = bpy.data.materials["lampblack"]
    st.box("tabletop", (1.25, .80, .05), (X, Y0, T + .025), _wood("tableplank", (.95, .72, .52), .8), .01, (0, 0, .15))
    g = st.empty("laptop", (X - .12, Y0 - .05, T + .06))
    g.rotation_euler = (0, 0, math.pi - .35)                  # its screen faces the lens
    st.box("laptopbase", (.56, .38, .022), (0, 0, 0), dark, .008, parent=g)
    q = st.empty("lid", (0, -.19, .01), g)
    q.rotation_euler = (.25, 0, 0)
    st.box("laptoplid", (.56, .016, .37), (0, 0, .19), dark, .006, parent=q)
    sm, n2, b2 = st.material("surveyscreen")                  # an aerial picture of the hill
    c, _, _ = sc.photo(n2, "aerial_sand", 1.2, .4)
    b2.inputs["Base Color"].default_value = (0, 0, 0, 1)
    n2.link(sc._mul(n2, c, (1, .80, .62)), b2.inputs["Emission Color"])
    b2.inputs["Emission Strength"].default_value = 2.2
    st.box("screen", (.51, .004, .32), (0, .011, .19), sm, 0, parent=q)
    for s in groups[1]:
        p = (s - np.array([lay[1][1] + 5.5 * .235, lay[1][2] + 3.0 * .235 * cs])) * np.array([-.150, .19])
        st.tube("screenline", [(a, .016, .19 + c) for a, c in p], .0035, st.glow("screenwhite", (1, .95, .80), 4), q)
    for a in sc.load("Lantern_01", ["Lantern_01", "Lantern_01_glass"]):
        sc.put(a, (X + .42, Y0 + .10, T + .05), (0, 0, .5), 1.9)
    dr.ball("wick", .03, st.glow("wick", (1, .55, .18), 30), (X + .42, Y0 + .10, T + .24), None, 1.6, 14)
    hell._glowlamp(ctx, (X + .42, Y0 - .15, T + .38), 22, .12, 3, (1, .62, .30), .05)
    st.light("AREA", (-3.4, -5.0, 4.4), (-.4, -1, 1.0), 70, (1, .80, .62), 2.2).visible_glossy = False
    q = st.light("AREA", (-3, -4, 8), (1.5, 5, 2), 260, (.50, .64, 1), 5)
    q.visible_glossy = False
    st.motes(70, ((-3, 6), (-1, 7), (.3, 6)), .006, st.glow("dustpale", (.80, .90, 1), .8), F, (.3, 0, .06), 5)
    st.camera((-.5, -8.0, 2.5), (.45, 1.8, 2.75), ctx.move, ctx.amount, F, 27, (1.6, 5, 2.4), 8)
    sc.finish("stars", 1.0, .1)


ALL = (nz_hill, nz_plain, nz_make, nz_weave, nz_drone)
DAY = ((1, .88, .68), (.68, .82, 1), .95)
_S = dict(at=(-1.15, -2.4, None), scale=.80, yaw=28, outfit="none", calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY)
SETS = {
    "nz_hill": dict(_S, hero=(1.6, 4.8, 1.9), look=(1.6, 5.0, 2.2), act="amazed", cam=((-.5, -8.0, 2.5), (.45, 1.8, 2.45), 27)),
    "nz_plain": dict(_S, hero=(1.4, 12, -7.5), look=(1.4, 10, -4.0), act="point", cam=((-.5, -7.2, 5.6), (.45, 3.2, -.75), 27)),
    "nz_make": dict(_S, hero=(1.7, 4.4, .6), look=(1.7, 4.2, .8), act="lean_in", cam=((-.5, -8.0, 4.2), (.50, 2.2, 1.35), 28), light=((1, .80, .56), (.72, .82, 1), 1.0)),
    "nz_weave": dict(_S, hero=(1.7, 2.8, 1.8), look=(1.7, 2.8, 2.1), act="amazed", cam=((-.5, -7.8, 2.6), (.50, 1.7, 2.25), 29), at=(-1.15, -2.3, 0), front=dict(at=(-.85, -2.9, 0), yaw=0), light=((1, .86, .66), (.70, .80, 1), .95)),
    "nz_drone": dict(_S, hero=(1.6, 4.6, 2.4), look=(1.6, 5.0, 2.8), act="amazed", cam=((-.5, -8.0, 2.5), (.45, 1.8, 2.75), 27), light=((1, .80, .62), (.45, .62, 1), .8)),
}
