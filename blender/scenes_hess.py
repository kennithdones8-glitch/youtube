"""The lights of Hessdalen. A snowbound Norwegian valley where glowing balls drift through the dark, a farm with one hanging over the barn, the watching station, its radar, the valley as a giant battery, and electrified dust from the inside. Snow, firs, boards, rock and equipment are real scans or photographs; there are no made-up people."""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

import dressing as dr
import scans as sc
import scenes_falls as fa
import scenes_hell as hl
import scenes_nazca as nz
import scenes_stones as stones
import studio as st

TAU = math.tau
_get, _bump, _wood = fa._get, fa._bump, nz._wood
COL = {"white": (.86, .93, 1), "gold": (1, .66, .24), "red": (1, .20, .09), "green": (.30, 1, .48)}


# ---------------------------------------------------------------- snow
def _snow(name="snow", val=1.0, k=1.0, fells=False):
    """Wind-worked snow from photographs, a little blue in the hollows. fells: far slopes, where birch scrub and rock break through."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    g = n.add("ShaderNodeNewGeometry")
    pos = g.outputs["Position"]
    big, fine = (n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": s, "Detail": 8, "Roughness": .65}).outputs[0] for s in (.55 / k, 9 / k))
    c1, r1, d1 = sc.photo(n, "snow_02", .34 / k)
    c2, r2, d2 = sc.photo(n, "snow_01", .22 / k, .7)
    f = sc._ramp(n, big, .44, .60)
    c = n.add("ShaderNodeHueSaturation", {"Saturation": .5, "Value": 1.25 * val, "Color": sc._mix(n, f, c1, c2)}).outputs[0]
    c = sc._mix(n, sc._ramp(n, big, .30, .52, .35, 0), c, sc._mul(n, c, (.74, .84, 1)))
    if fells:
        up = n.add("ShaderNodeSeparateXYZ", {0: g.outputs["True Normal"]}).outputs[2]
        scrub = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": 1.4, "Detail": 9, "Roughness": .75}).outputs[0]
        bare = n.math("MULTIPLY", sc._ramp(n, n.math("ADD", scrub, n.math("MULTIPLY", n.math("SUBTRACT", .80, up), 1.0)), .56, .66), .8)
        c = sc._mix(n, bare, c, sc._mul(n, sc.photo(n, "dark_rock", .3)[0], (.60, .56, .52)))
    n.link(c, b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {0: fine, 1: .35, 2: .65, 3: .45, 4: .85}).outputs[0], b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", sc._mix(n, f, d1, d2), n.math("MULTIPLY", fine, .14)), "Strength": .9, "Distance": .09 * k}).outputs[0], b.inputs["Normal"])
    return m


def _land(name, h, X, Y, res, mat, box=None, nres=(330, 420), extra=None):
    """Snow in one piece to the horizon, with a finely modelled patch in front. box: (x0, x1, y0, y1) of the patch; extra(x, y): small dents only the patch is fine enough to show."""
    def sheet(nm, X, Y, res, fn):
        xs, ys = np.linspace(*X, res[0]), np.linspace(*Y, res[1])
        V = np.array([[(x, y, fn(x, y)) for x in xs] for y in ys])
        return sc.grid(nm, V, None, mat)
    if box:
        a, b, c, d = box
        inside = lambda x, y, q: min(x - a, b - x, y - c, d - y) > q
        step = max((X[1] - X[0]) / res[0], (Y[1] - Y[0]) / res[1])
        sheet(name, X, Y, res, lambda x, y: h(x, y) - (.5 if inside(x, y, step * 1.5) else 0))
        sheet(name + "near", (a, b), (c, d), nres, lambda x, y: h(x, y) + (extra(x, y) if extra else 0) * st.smooth(min(x - a, b - x, y - c, d - y) / .5))
    else:
        sheet(name, X, Y, res, h)


def _prints(track, k=1.0):
    """Boot prints as dents: track = [(x, y, heading), ...]. Returns a depth function."""
    cells = {}
    for i, (x, y, a) in enumerate(track):
        s = (1, -1)[i % 2] * .10 * k
        p = (x + s * math.cos(a), y - s * math.sin(a), math.sin(a), math.cos(a))
        for u in range(-1, 2):
            for v in range(-1, 2):
                cells.setdefault((int(p[0] // .5) + u, int(p[1] // .5) + v), []).append(p)

    def z(x, y):
        out = 0
        for px, py, s, c in cells.get((int(x // .5), int(y // .5)), ()):
            u, v = ((x - px) * s + (y - py) * c) / (.17 * k), ((x - px) * c - (y - py) * s) / (.075 * k)
            d = math.hypot(u, v)
            out = min(out, -.10 * k * st.smooth((1.05 - d) / .35)) if d < 1.05 else max(out, .022 * k * st.smooth((1.6 - d) / .4)) if out >= 0 and d < 1.6 else out
        return out
    return z


def _walk(pts, step=.34):
    """Even steps along a curve through the points."""
    out, P = [], [Vector(p) for p in pts]
    left = 0.0
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        while left < L:
            q = a.lerp(b, left / L)
            out.append((q.x, q.y, math.atan2((b - a).x, (b - a).y)))
            left += step
        left -= L
    return out


def _firs():
    """The scanned firs under snow: white on everything that faces the sky, dark needles beneath. Returns near and far shapes."""
    near, far, small = sc.firs()
    _snowed(near + far + small)
    return near, far


def _snowed(shapes, amount=.92, lo=.42, hi=.74, dark=(.42, .48, .46), solid=False):
    """Fresh snow lying on scanned things. solid: only on faces that look up, for rocks."""
    for src in shapes:
        for m in src.data.materials:
            if m.get("snowed"):
                continue
            m["snowed"] = 1
            b = next((q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"), None)
            if not b or not b.inputs["Base Color"].links:
                continue
            n = st.Nodes(m.node_tree)
            g = n.add("ShaderNodeNewGeometry")
            up = n.add("ShaderNodeSeparateXYZ", {0: g.outputs["Normal"]}).outputs[2]
            up = up if solid else n.math("ABSOLUTE", up)
            q = n.add("ShaderNodeTexNoise", {"Vector": g.outputs["Position"], "Scale": 2.6, "Detail": 4, "Roughness": .6}).outputs[0]
            f = n.math("MULTIPLY", sc._ramp(n, n.math("ADD", up, n.math("MULTIPLY", n.math("SUBTRACT", q, .5), 1.7)), lo, hi), amount)
            c = sc._mul(n, b.inputs["Base Color"].links[0].from_socket, dark)
            n.link(sc._mix(n, f, c, (.78, .83, .90, 1)), b.inputs["Base Color"])


def _forest(r, n, spot, h, k=(.42, .80), near=14):
    """spot(r) gives (x, y) or None."""
    a, b = _firs()
    done = tries = 0
    while done < n and tries < n * 14:
        tries += 1
        p = spot(r)
        if p:
            s = r.uniform(*k)
            sc.put((b if p[1] > near else a)[r.randrange(3)], (*p, h(*p) - .12), (r.uniform(-.03, .03), r.uniform(-.03, .03), r.uniform(0, 6.3)), (s, s, s * r.uniform(.92, 1.2)))
            done += 1


# ---------------------------------------------------------------- the lights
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


def _orb(ctx, path, size, kind="white", power=160, seed=0, light=True, air=1.0):
    """A living ball of light, burnt out in the middle the way a lens sees one. path(t) -> (x, y, z). It breathes slowly; it never flashes."""
    e = st.empty("orb", path(0))
    c = COL[kind]
    dr.ball("orbcore", size * .46, st.glow("orbcore" + kind, tuple(.45 + .55 * q for q in c), 26), (0, 0, 0), e, 1, 24)
    for k, p, s in ((1.25, 7.0, 4.0), (3.4, .80, 7.0), (10.0, .12, 11.0)):
        o = dr.ball("orbair", size * k, _halo("orbair%s%d" % (kind, k * 10), c, p * air, s), (0, 0, 0), e, 1, 48)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    if light:
        q = st.light("POINT", (0, 0, 0), (0, 0, 0), power, c, size)
        q.parent, q.visible_camera, q.visible_glossy = e, False, False
    for f in range(0, ctx.frames + 3, 3):
        t = f / ctx.fps
        e.location = path(t)
        e.scale = (1 + .07 * math.sin(t * 1.7 + seed) + .04 * math.sin(t * 2.9 + seed * 2),) * 3
        e.keyframe_insert("location", frame=f)
        e.keyframe_insert("scale", frame=f)
    return e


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


# ---------------------------------------------------------------- farms
def _boards(name, mul, val=1.0, scale=.55, turn=False):
    """Painted boarding from a photograph, worn along the grain. turn: upright boards."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    v = n.add("ShaderNodeTexCoord").outputs["Object"]
    if turn:
        v = n.add("ShaderNodeMapping", {"Vector": v, "Rotation": (0, math.pi / 2, 0)}).outputs[0]
    c, r, d = sc.photo(n, "weathered_plank_siding", scale, 0, v)
    grey = n.add("ShaderNodeHueSaturation", {"Saturation": .25, "Value": 2.2 * val, "Color": c}).outputs[0]
    worn = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": v, "Scale": (1.2, 1.2, 9)}).outputs[0], "Scale": 1.6, "Detail": 9, "Roughness": .7}).outputs[0]
    n.link(sc._mix(n, sc._ramp(n, worn, .56, .74, 0, .55), sc._mul(n, grey, mul), sc._mul(n, grey, (.62, .56, .50))), b.inputs["Base Color"])
    n.link(r, b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": 1.0, "Distance": .035}).outputs[0], b.inputs["Normal"])
    return m


def _drift(name, w, d, thick, mat, seed=0, parent=None, sag=.05):
    """A slab of settled snow, w along x and d along y, rounded over at the rim and uneven all along it."""
    x, y = np.meshgrid(np.linspace(-1, 1, 90), np.linspace(-1, 1, 46))
    n1 = sc.waves(x * w, y * d, seed + 1, 18, .8, 6)
    rx, ry = 1 + .035 * sc.waves(y * d * 2, x * 0, seed + 3, 14, 1, 9), 1 + .05 * sc.waves(x * w * 2, y * 0, seed + 5, 16, 1, 9)
    e = np.minimum((1 - np.abs(x)) * w / 2, (1 - np.abs(y)) * d / 2) / (thick * .9)
    z = thick * np.sqrt(np.clip(1 - (1 - np.clip(e, 0, 1)) ** 2, 0, 1)) * (1 + .16 * n1) - sag * (np.abs(y) > .97)
    o = sc.grid(name, np.stack([x * w / 2 * rx, y * d / 2 * ry, z], -1), None, mat)
    if parent:
        o.parent = parent
    return o


def _farm(r, x, y, z, yaw, k=1.0, kind="red", lit=True, barn=False):
    """A small Norwegian farm building in deep snow: photographed boarding, stone footing, icicles along the eaves. barn: big doors and no windows."""
    e = st.empty("farm", (x, y, z))
    e.rotation_euler, e.scale = (0, 0, yaw), (k,) * 3
    wall = _boards("falured", (.52, .085, .055), .85) if kind == "red" else _boards("farmwhite", (.86, .84, .78), 1.0)
    trim = _boards("trimwhite", (.90, .87, .80), 1.1, .16)
    snow, stone = _snow("roofsnow", 1.0, .5), sc.rockskin("footing", "dark_rock", .9, .8) if "footing" not in bpy.data.materials else bpy.data.materials["footing"]
    W, D, H, R = (3.4, 2.2, 1.55, 1.15) if barn else (2.6, 1.7, 1.35, .85)
    st.box("footing", (W + .06, D + .06, .5), (0, 0, -.10), stone, .03, parent=e)
    st.box("walls", (W, D, H), (0, 0, H / 2 + .10), wall, .01, parent=e)
    H += .10
    st.mesh_obj("gable", [(s * W / 2, y_, z_) for s in (-1, 1) for y_, z_ in ((-D / 2, H - .01), (D / 2, H - .01), (0, H + R))], [(0, 1, 2), (3, 5, 4)], wall, False, e)
    a, L = math.atan2(R, D / 2), math.hypot(R, D / 2) + .24
    dark = _wood("roofwood", (.40, .34, .30), .5)
    for i, s in enumerate((-1, 1)):
        c = (0, s * (D / 4 + .06), H + R / 2 - .04)
        st.box("roof", (W + .36, L, .07), c, dark, .01, (-s * a, 0, 0), e)
        q = _drift("roofsnow", W + .44, L + .10, .24, snow, r.randrange(99), e)
        q.location, q.rotation_euler = (0, c[1] - s * .02, c[2] + .04), (-s * a, 0, 0)
    q = _drift("ridgesnow", W + .42, .42, .20, snow, r.randrange(99), e)
    q.location = (0, 0, H + R + .06)
    ice = bpy.data.materials.get("icicle")
    if not ice:
        ice, n, b = st.material("icicle")
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Transmission Weight"].default_value, b.inputs["IOR"].default_value = (.80, .90, 1, 1), .12, .6, 1.31
    ey, ez = -D / 2 - .06 - .24 * math.cos(a), H - .24 * math.sin(a) - .06
    for i in range(26):
        l = r.uniform(.03, .20) * r.uniform(.4, 1)
        o = st.lathe("icicle", [(.012, 0), (.008, -l * .5), (0, -l)], ice, 8, e)
        o.location = (r.uniform(-W / 2, W / 2), ey, ez)
    for sx in (-1, 1):
        for sy in (-1, 1):
            st.box("corner", (.10, .10, H - .10), (sx * W / 2, sy * D / 2, H / 2 + .05), trim, .005, parent=e)
    if barn:
        door = _boards("barndoor", (.40, .062, .042), .8, .8, True)
        for s in (-1, 1):
            st.box("barndoor", (.70, .05, 1.15), (s * .36, -D / 2 - .03, .72), door, .01, parent=e)
            for bz in (.24, 1.20):
                st.box("rail", (.70, .03, .085), (s * .36, -D / 2 - .065, bz), trim, .005, parent=e)
            st.box("brace", (.075, .03, 1.12), (s * .36, -D / 2 - .062, .72), trim, .005, (0, s * .56, 0), e)
            st.tube("hinge", [(s * .70, -D / 2 - .07, .30), (s * .55, -D / 2 - .085, .30), (s * .40, -D / 2 - .085, .30)], .012, hl._metal("hingeiron", (.5, .5, .5), .5, .4), e)
        for q, w, bx, bz in ((.09, 1.62, 0, 1.36), (1.25, .09, -.77, .72), (1.25, .09, .77, .72)):
            st.box("doorframe", (w, .06, q), (bx, -D / 2 - .03, bz), trim, .005, parent=e)
        return e
    glowm = st.glow("farmlit", (1, .56, .20), 3.0)
    for x_ in (-.78, .78):
        st.box("pane", (.46, .02, .56), (x_, -D / 2 - .012, .90), glowm if lit else stones._pane("darkpane", .3), 0, parent=e)
        if lit:
            st.box("curtain", (.13, .012, .54), (x_ - .16, -D / 2 - .026, .90), _get("lace", (.42, .22, .09), (.70, .40, .18), (.8, .95), 20, .3), 0, parent=e)
            st.box("curtain", (.13, .012, .54), (x_ + .16, -D / 2 - .026, .90), bpy.data.materials["lace"], 0, parent=e)
        for bx, bz, sx, sz in ((0, .31, .62, .07), (0, -.31, .66, .08), (-.27, 0, .07, .62), (.27, 0, .07, .62), (0, 0, .03, .56), (0, 0, .46, .03)):
            st.box("sash", (sx, .05, sz), (x_ + bx, -D / 2 - .04, .90 + bz), trim, 0, parent=e)
        q = _drift("sillsnow", .64, .10, .05, snow, r.randrange(99), e)
        q.location = (x_, -D / 2 - .06, .62)
    st.box("door", (.50, .04, .98), (0, -D / 2 - .03, .60), _boards("doorgreen", (.075, .19, .15), .9, .9, True), .01, parent=e)
    for bx, bz, sx, sz in ((0, 1.13, .66, .08), (-.29, .60, .07, 1.0), (.29, .60, .07, 1.0)):
        st.box("doorframe", (sx, .06, sz), (bx, -D / 2 - .035, bz), trim, 0, parent=e)
    st.box("step", (.80, .34, .16), (0, -D / 2 - .20, .04), stone, .02, parent=e)
    st.box("chimney", (.30, .30, .75), (.65, .12, H + R + .10), stone, .02, parent=e)
    q = _drift("chimneysnow", .36, .36, .12, snow, r.randrange(99), e)
    q.location = (.65, .12, H + R + .47)
    if lit and y < 26:                                        # window light spilling on the snow
        q = st.light("AREA", (0, -D / 2 - .10, .95), (0, -D / 2 - 1.6, 0), 9 * k * k, (1, .56, .22), 1.0)
        q.parent, q.visible_camera, q.visible_glossy = e, False, False
    return e


def _chimneysmoke(ctx, x, y, z, k, yaw, seed):
    sc.steam(ctx, (x + .65 * k * math.cos(yaw), y + .65 * k * math.sin(yaw), z + 2.75 * k), 4, .55 * k, 3.4 * k, .62, seed, .35, (.50, .54, .62))


def _valleyland(ctx, r, day=False):
    """The long valley: snow slopes either side, dark forest on them, a half-frozen river, round fells at the end. Returns the height."""
    mid = lambda y: 1.4 + .9 * math.sin(y * .10)

    def h(x, y):
        d = abs(x - mid(y))
        w = 4.2 + .06 * y
        z = 8.0 * st.smooth((d - w) / 19) * st.smooth((y - 1) / 14) + .32 * st.fbm(x, y, 5.5, 6, 6) * st.smooth((y - 3) / 5) + .10 * st.fbm(x, y, 1.6, 6, 3)
        z += 12.0 * st.smooth((y - 56) / 42) * (.70 + .55 * st.fbm(x, 0, 18, 5, 9) + .12 * st.fbm(x, y, 6, 6, 4))
        z -= .50 * st.smooth(1 - abs(x - mid(y)) / 1.3) * st.smooth((y - 5) / 3)
        return z * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    _land("valleysnow", h, (-62, 66), (-10, 108), (430, 400), _snow("valleysnow", 1.0, 1.0, True), (-4.5, 6.5, -5.5, 6.5), (300, 330),
          _prints(_walk(((3.6, -5.2), (2.9, -2.0), (3.2, .8), (2.9, 3.4), (3.3, 6.6)))))
    # the river: black water with ice reaching in from both banks
    m = bpy.data.materials.get("nightriver")
    if not m:
        m, n, b = st.material("nightriver")
        pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
        q = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": .8, "Detail": 9, "Roughness": .62}).outputs[0]
        ice = sc._ramp(n, n.math("ADD", q, n.math("MULTIPLY", n.add("ShaderNodeAttribute", attribute_name="edge").outputs["Fac"], .34)), .60, .66)
        rip = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": pos, "Scale": (3.4, 1.3, 1)}).outputs[0], "Scale": 1.6, "Detail": 5}).outputs[0]
        n.link(sc._mix(n, ice, (.008, .012, .018, 1), sc._mul(n, sc.photo(n, "snow_02", .5)[0], (.80, .90, 1))), b.inputs["Base Color"])
        n.link(sc._ramp(n, ice, 0, 1, .06, .6), b.inputs["Roughness"])
        n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", n.math("MULTIPLY", rip, .3), n.math("MULTIPLY", ice, 1.0)), "Strength": .5, "Distance": .06}).outputs[0], b.inputs["Normal"])
    s, y = np.meshgrid(np.linspace(-1, 1, 17), np.linspace(5, 60, 220))
    M = 1.4 + .9 * np.sin(y * .10)
    base = np.array([h(1.4 + .9 * math.sin(q * .10), q) for q in np.linspace(5, 60, 220)])
    o = sc.grid("river", np.stack([M + s * np.minimum(1.15, .16 * (y - 4.6)), y, np.repeat(base[:, None], 17, 1) + .13], -1), None, m)
    o.data.attributes.new("edge", "FLOAT", "POINT").data.foreach_set("value", (np.abs(s) ** 2).reshape(-1).astype("f"))
    stone = sc.rocks(None, (.8, .82, .88), .4, .8)[6:]
    _snowed(stone, 1.0, .25, .55, (1, 1, 1), True)
    sc.scatter(r, stone, 30, lambda r: (lambda y: (mid(y) + r.choice((-1, 1)) * r.uniform(.7, 1.5), y))(r.uniform(6, 26)), h, (.12, .38), .05, .3)
    return h, mid


def hess_valley(ctx):
    """The snowbound valley at night, farms glowing on its floor. show=one: a single great white light drifts silently between the hills. show=many: white, gold and red ones, some in a pyramid that bobs up and down. show=day: a pale winter dawn and still, three lights in formation."""
    r = random.Random(1981)
    F, show = ctx.frames, ctx.p.get("show", "one")
    day = show == "day"
    if day:
        sc.mood("dawn", (1, 6, 3), (-7.0, 5.0, 2.6), 1.15)
    else:
        sc.mood("stars", (1, 6, 3), (-6, -1, 7), 1.35, 1.0)
    h, mid = _valleyland(ctx, r, day)

    def trees(r):
        y = r.uniform(8, 62)
        x = mid(y) + r.choice((-1, 1)) * r.uniform(6.0 + .07 * y, 12 + .45 * y)
        return (x, y) if st.fbm(x, y, 7, 3, 21) > -.12 else None
    _forest(r, 1000, trees, h, (.20, .42), 13)
    for x, y, s in ((-4.3, 6.6, .30), (-3.7, 9.4, .24), (-5.4, 8.2, .40), (6.6, 6.8, .34), (7.4, 8.8, .42), (6.3, 10.4, .26)):
        sc.put(_firs()[0][r.randrange(3)], (x, y, h(x, y) - .1), (0, 0, r.uniform(0, 6)), s)
    for i, (x, y, yaw, k, kind, barn) in enumerate(((3.9, 9.5, -.35, 1.0, "red", False), (-1.9, 12.5, .4, .95, "red", True), (4.6, 16, -.5, .95, "white", False), (-1.6, 21, .3, 1.0, "red", False), (4.6, 28, -.3, 1.1, "red", True), (-1.0, 36, .2, 1.2, "white", False))):
        z = h(x, y) - .05
        _farm(r, x, y, z, yaw, k, kind, True, barn)
        if not barn:
            _chimneysmoke(ctx, x, y, z, k, yaw, i + 3)
    if show == "many":
        for i, (x, y, z, s, k, p) in enumerate(((1.6, 17, 6.6, .20, "white", 900), (.4, 17, 5.0, .15, "gold", 420), (2.8, 17, 5.0, .15, "gold", 420), (-.9, 17, 3.6, .11, "red", 200), (1.5, 16.6, 3.7, .11, "white", 260), (4.0, 17, 3.6, .11, "red", 200), (-3.8, 26, 8.4, .20, "white", 700), (7.0, 30, 9.6, .22, "gold", 600), (3.4, 46, 8.0, .28, "red", 600))):
            _orb(ctx, (lambda t, x=x, y=y, z=z, i=i: (x + (.10 if i < 6 else .5) * math.sin(t * .6 + (0 if i < 6 else i)), y, z + (.45 * math.sin(t * 1.5) if i < 6 else .3 * math.sin(t * .7 + i)))), s * 1.25, k, p * 1.6, i)
    elif day:  # three, high and in formation, so nobody takes them for the sun
        for i, (x, y, z, s, k, p) in enumerate(((1.5, 14, 6.5, .30, "white", 900), (.1, 14.5, 5.3, .22, "gold", 500), (2.9, 14.5, 5.3, .22, "red", 500))):
            _orb(ctx, (lambda t, x=x, y=y, z=z, i=i: (x + .12 * t, y, z + .22 * math.sin(t * .9 + i * .8))), s, k, p, i, True, 1.0)
    else:
        _orb(ctx, lambda t: (.3 + .20 * t, 13.5 - .10 * t, 3.85 + .30 * math.sin(t * .8)), .30, "white", 2200, 1, True, 1.0)
    if not day:
        _flakes(ctx, r)
    st.light("AREA", (-3.4, -4.8, 4.8), (-.4, -.6, .6), 200 if day else 46, (1, .84, .70) if day else (.72, .82, 1), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (1.4, 1.4, .8), 120 if day else 50, (.60, .74, 1), 3).visible_glossy = False
    if show == "one":  # the opening: the light itself, close, over the nearest farms
        st.camera((-.6, -3.0, 2.5), (1.2, 13.0, 3.45), ctx.move, ctx.amount, F, 44, (1.2, 13.2, 3.8), 8)
    else:
        st.camera((-.5, -8.2, 2.7), (.45, 1.9, 3.05), ctx.move, ctx.amount, F, 27, (1.4, 12, 3.0), 8)
    sc.finish("dawn" if day else "stars", 1.0 if day else 1.4, 0)


def hess_farm(ctx):
    """Close by a red farm at night: a golden ball of light hangs over the barn roof, painting the snow. The door of the house stands lit, a trail of boot prints runs out into the yard and stops. A sledge, a wood pile, a lantern."""
    F, r = ctx.frames, random.Random(12)
    sc.mood("stars", (1, 6, 3), (-6, -1, 7), 1.2, 1.0)
    trail = _walk(((-1.55, 5.95), (-1.0, 4.9), (.2, 3.8), (1.15, 2.9), (1.55, 2.55)), .30)
    path = lambda x, y: .10 * max((st.smooth(1 - math.hypot(x - a, y - b) / .55) for a, b, _ in trail[::2]), default=0)
    h = lambda x, y: (.15 * st.fbm(x, y, 2.2, 6, 3) + .06 * st.fbm(x, y, .5, 4, 6) + 6.0 * st.smooth((y - 13) / 18) + .6 * st.fbm(x, y, 5, 5, 2) * st.smooth((y - 8) / 6)) * (1 - _bump(x, y, -1.1, -2.5, 1.5)) - (path(x, y) if -3 < x < 3 and 1.5 < y < 7 else 0) + .34 * _bump(x, y, -3.3, 5.7, 1.3) + .30 * _bump(x, y, 5.2, 4.9, 1.3)
    dent = _prints(trail + _walk(((4.9, -4.8), (4.2, -1.6), (3.9, .9)), .32))
    _land("yard", h, (-36, 40), (-9, 48), (330, 280), _snow("yardsnow", 1.0, .9), (-4.6, 6.6, -5.2, 7.0), (420, 450), dent)
    z = h(-1.7, 7.4) - .10
    _farm(r, -1.7, 7.4, z, .30, 1.25, "red", True)
    _chimneysmoke(ctx, -1.7, 7.4, z, 1.25, .30, 4)
    _farm(r, 3.5, 6.9, h(3.5, 6.9) - .10, -.30, 1.32, "red", False, True)
    _forest(r, 120, lambda r: (r.uniform(-17, 21), r.uniform(11.5, 32)), h, (.34, .60), 15)
    _orb(ctx, lambda t: (2.70 + .30 * math.sin(t * .5), 5.3, 5.05 + .22 * math.sin(t * .9)), .40, "gold", 760, 2)
    snow = _snow("roofsnow", 1.0, .5)
    # wood pile
    bark, cut = sc.rockskin("logbark", "burned_ground_01", 1.6, 1.0, (.80, .66, .54)), _wood("logcut", (1.2, .86, .56), 1.25, 2.2)
    zb = h(.75, 7.3)
    for j in range(5):
        for i in range(9 - j % 2):
            x, z = .02 + .17 * i + .085 * (j % 2) + r.uniform(-.01, .01), zb + .08 + .150 * j
            q = r.uniform(.070, .084)
            st.tube("log", [(x, 6.95 + r.uniform(-.05, .05), z), (x, 7.3, z), (x, 7.7, z)], q, bark)
            o = st.lathe("logend", [(0, .004), (q * .9, .004), (q, -.004)], cut, 16)
            o.location, o.rotation_euler = (x, 6.90, z), (math.pi / 2, r.uniform(0, 6), 0)
    q = _drift("pilesnow", 1.75, 1.0, .20, snow, 8)
    q.location = (.72, 7.3, zb + .76)
    # sledge
    wood, iron = _wood("sledgewood", (.95, .66, .44), .75, 1.6), hl._metal("hingeiron", (.5, .5, .5), .5, .4)
    X, Y = 3.5, 1.7
    e = st.empty("sledge", (X, Y, h(X, Y) + .01))
    e.rotation_euler, e.scale = (0, 0, .5), (1.15,) * 3
    for s in (-.20, .20):
        st.tube("runner", [(-.62, s, .02), (.2, s, .02), (.55, s, .06), (.72, s, .22)], .024, wood, e)
        st.tube("runneriron", [(-.62, s, -.004), (.2, s, -.004), (.55, s, .036), (.73, s, .20)], .010, iron, e)
        for x in (-.4, .25):
            st.box("sledgepost", (.045, .045, .20), (x, s, .12), wood, .005, parent=e)
    for i in range(4):
        st.box("slat", (1.05, .088, .025), (-.08, -.18 + .12 * i, .23), wood, .006, parent=e)
    o, = sc.load("wooden_crate_02", ["wooden_crate_02_crate"])
    sc.put(o, (0, 0, 0), (0, 0, .08), .62).parent = e
    bpy.context.view_layer.update()
    c = e.children[-1]
    c.location = (-.20, 0, .245)
    st.tube("rope", [(.72, -.2, .22), (.95, -.12, .10), (1.12, .05, -.01), (1.02, .22, .0), (.85, .20, .12), (.72, .2, .22)], .012, _get("ropehemp", (.20, .14, .07), (.42, .32, .18), (.85, .97), 20, .4), e)
    # a lantern left standing where the trail ends
    lx, ly = 1.62, 2.30
    o, = sc.load("Lantern_01", ["Lantern_01"])
    sc.put(o, (lx, ly, h(lx, ly) - .03), (0, 0, .4), 1.7)
    dr.ball("wick", .035, st.glow("wick", (1, .55, .18), 30), (lx, ly, h(lx, ly) + .22), None, 1.7, 12)
    q = st.light("POINT", (lx, ly, h(lx, ly) + .34), (0, 0, 0), 20, (1, .56, .22), .06)
    q.visible_camera = q.visible_glossy = False
    post = _wood("fencewood", (.72, .60, .50), .62, 1.4)
    for i in range(9):                                        # fence with snow caps
        x, y = -4.6 + .22 * i, 4.6 + .0 * i - .9 * i * .35
        z = h(x, y)
        if i % 2 == 0:
            st.box("fencepost", (.09, .09, .95), (x, y, z + .32), post, .012, (r.uniform(-.05, .05), r.uniform(-.05, .05), .4))
            q = _drift("postsnow", .13, .13, .07, snow, i)
            q.location = (x, y, z + .79)
    for q in (.30, .58):
        st.tube("fencerail", [(-4.6, 4.6, h(-4.6, 4.6) + q), (-3.72, 3.34, h(-3.72, 3.34) + q + .02), (-2.84, 2.08, h(-2.84, 2.08) + q)], .034, post)
    _flakes(ctx, r, 80)
    st.light("AREA", (-3.4, -4.8, 4.8), (-.4, -.6, .6), 60, (1, .80, .60), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (1.4, 1.4, .8), 42, (.60, .74, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.3), (.45, 1.7, 2.75), ctx.move, ctx.amount, F, 28, (1.8, 4.4, 2.0), 7)
    sc.finish("stars", 1.3, 0)


def _paint(name, mul, val=1.0, stain=.5):
    """Painted sheet steel that has stood outdoors: faint streaks and grime, no holes."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    v = n.add("ShaderNodeTexCoord").outputs["Object"]
    c, _, d = sc.photo(n, "worn_plaster_wall", .8, .3, v)
    g = n.add("ShaderNodeHueSaturation", {"Saturation": .15, "Value": 1.5 * val, "Color": c}).outputs[0]
    run = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": v, "Scale": (7, 7, .9)}).outputs[0], "Scale": 1.0, "Detail": 7, "Roughness": .65}).outputs[0]
    n.link(sc._mix(n, sc._ramp(n, run, .50, .74, 0, stain), sc._mul(n, g, mul), (.090, .070, .050, 1)), b.inputs["Base Color"])
    n.link(sc._ramp(n, run, .3, .7, .28, .55), b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": .15, "Distance": .01}).outputs[0], b.inputs["Normal"])
    return m


def _aerial(x, y, z, H, bars, steel):
    st.tube("aerial", [(x, y, z), (x, y, z + H / 2), (x, y, z + H)], .020, steel)
    for q in range(bars):
        L, zz = .74 - .08 * q, z + H - .12 - .15 * q
        st.tube("element", [(x - L / 2, y, zz), (x, y, zz), (x + L / 2, y, zz)], .008, steel)


def _box(r, X, Y, Z, k=1.0):
    """The automatic station: an insulated steel cabin on legs, sky dome, weatherproof cameras, aerials, a dish."""
    pale = _paint("stationsteel", (.62, .78, .92), 1.0, .55)
    steel, black = hl._metal("maststeel", (.80, .84, .90), 1.3, .15, shine=.75), _get("plasticblack", (.010, .010, .012), (.030, .030, .034), (.35, .55), 3, .1)
    snow = _snow("roofsnow", 1.0, .5)
    st.box("station", (2.7, 1.7, 1.55), (X, Y, Z + 1.15), pale, .05)
    for i in range(17):                                       # corrugated steel
        st.box("rib", (.075, .05, 1.42), (X - 1.28 + .16 * i, Y - .86, Z + 1.15), pale, .02)
    for i in range(10):
        st.box("rib", (.05, .075, 1.42), (X - 1.36, Y - .74 + .16 * i, Z + 1.15), pale, .02)
    for z in (.40, 1.90):
        st.box("band", (2.80, 1.80, .10), (X, Y, Z + z), steel, .02)
    for x in (-1.15, 1.15):
        for y in (-.65, .65):
            st.tube("stilt", [(X + x, Y + y, Z - .4), (X + x, Y + y, Z + .1), (X + x, Y + y, Z + .42)], .07, steel)
    q = _drift("stationsnow", 2.90, 1.90, .26, snow, 4)
    q.location = (X, Y, Z + 1.93)
    st.box("window", (.95, .03, .55), (X - .45, Y - .90, Z + 1.35), st.glow("stationlit", (.95, .70, .36), 2.2), 0)
    for i in range(3):                                        # racks of kit seen through the glass
        st.box("inside", (.20, .012, .20 + .10 * i), (X - .75 + .28 * i, Y - .918, Z + 1.18 + .05 * i), black, .01)
        dr.ball("insideled", .010, st.glow("ledgreen", (.2, 1, .4), 6), (X - .72 + .28 * i, Y - .93, Z + 1.22), None, 1, 8)
    for bx, bz, sx, sz in ((0, .31, 1.10, .07), (0, -.31, 1.10, .07), (-.52, 0, .07, .68), (.52, 0, .07, .68), (0, 0, .03, .55)):
        st.box("frame", (sx, .07, sz), (X - .45 + bx, Y - .925, Z + 1.35 + bz), steel, .01)
    st.box("stationdoor", (.64, .06, 1.22), (X + .78, Y - .905, Z + 1.04), _paint("dooryellow", (.95, .42, .07), 1.0, .5), .02)
    st.box("doorhandle", (.03, .07, .16), (X + .55, Y - .96, Z + 1.04), steel, .01)
    for z in (.62, 1.46):
        st.box("hinge", (.05, .05, .12), (X + 1.09, Y - .95, Z + z), steel, .01)
    for i in range(3):
        st.box("stationstep", (.70, .24, .05), (X + .78, Y - 1.05 - .22 * i, Z + .30 - .15 * i), steel, .01)
    # the sky dome with a camera under it
    dx, dy, dz = X - .55, Y - .1, Z + 2.12
    st.lathe("domering", [(.40, 0), (.45, 0), (.45, .12), (.38, .14), (.38, 0)], steel, 40).location = (dx, dy, dz - .08)
    st.lathe("dome", [(.38, 0), (.37, .13), (.29, .27), (.15, .36), (0, .39)], dr.glass("domeglass", (.70, .85, 1), .55), 48).location = (dx, dy, dz + .05)
    st.lathe("domecam", [(0, 0), (.13, 0), (.13, .10), (.075, .12), (.075, .22), (.06, .23), (0, .21)], black, 32).location = (dx, dy, dz + .02)
    red = st.glow("statusred", (1, .10, .06), 10)
    _aerial(X + .35, Y + .4, Z + 1.95, 2.5, 6, steel)
    _aerial(X + 1.2, Y + .4, Z + 1.95, 3.1, 6, steel)
    st.tube("whip", [(X + .85, Y + .5, Z + 1.95), (X + .85, Y + .5, Z + 2.9), (X + .87, Y + .5, Z + 3.9)], .012, black)
    dr.ball("beacon", .045, red, (X + 1.2, Y + .4, Z + 5.10), None, 1, 12)
    for a, b in (((X + 1.2, Y + .4, Z + 4.4), (X + 1.32, Y + .8, Z + 2.0)), ((X + 1.2, Y + .4, Z + 4.4), (X + .2, Y - .3, Z + 2.0))):
        st.tube("stay", [a, tuple((p + q) / 2 for p, q in zip(a, b)), b], .005, steel)
    o = st.lathe("dish", [(0, .02), (.20, .06), (.40, .18), (.42, .19), (.20, .04), (0, 0)], _boards("dishwhite", (.92, .92, .92), 1.2, .1), 40)
    o.location, o.rotation_euler = (X + .78, Y + .05, Z + 2.62), (1.15, 0, .5)
    st.tube("dishpost", [(X + .78, Y + .12, Z + 1.95), (X + .78, Y + .12, Z + 2.3), (X + .78, Y + .08, Z + 2.62)], .028, steel)
    st.tube("feed", [(X + .78, Y + .05, Z + 2.62), (X + .68, Y - .20, Z + 2.74), (X + .63, Y - .33, Z + 2.80)], .010, steel)
    st.box("feedhorn", (.07, .07, .07), (X + .62, Y - .35, Z + 2.81), black, .02)
    st.tube("cableA", [(X + 1.38, Y - .7, Z + 1.9), (X + 1.41, Y - .72, Z + 1.0), (X + 1.44, Y - .70, Z + .2), (X + 1.75, Y - .6, Z - .02)], .018, black)
    return steel, black, snow


def hess_station(ctx):
    """The automatic watching station on its snowy hill: a steel cabin on legs with a sky dome, cameras turning, aerials and a dish, a telescope left on its tripod, and out over the valley a light it has been waiting for."""
    F, r = ctx.frames, random.Random(1998)
    sc.mood("stars", (1, 6, 3), (-6, -1, 7), 1.35, 1.0)
    h = lambda x, y: (.14 * st.fbm(x, y, 2.4, 6, 3) + .05 * st.fbm(x, y, .5, 4, 6)) * (1 - _bump(x, y, -1.1, -2.5, 1.5)) - 5.6 * st.smooth((y - 5.5) / 7) + 13 * st.smooth((y - 26) / 32) * (.7 + .5 * st.fbm(x, 0, 14, 5, 4) + .12 * st.fbm(x, y, 5, 5, 2)) + .8 * st.fbm(x, y, 6, 6, 8) * st.smooth((y - 9) / 8)
    X, Y = 2.55, 2.6
    Z = h(X, Y)
    dent = _prints(_walk(((4.6, -5.0), (3.9, -2.2), (3.4, .9))) + _walk(((3.0, .7), (1.9, .4), (.75, .75))))
    _land("hilltop", h, (-60, 64), (-10, 92), (430, 380), _snow("valleysnow", 1.0, 1.0, True), (-4.6, 6.6, -5.4, 6.0), (380, 380), dent)
    _forest(r, 640, lambda r: (lambda x, y: (x, y) if (abs(x - 3) > 5.0 or y > 36) and st.fbm(x, y, 7, 3, 5) > -.15 else None)(r.uniform(-34, 40), r.uniform(13, 60)), h, (.22, .46), 5)
    for x, y, s in ((-4.4, 6.4, .30), (-5.2, 5.2, .38), (6.4, 6.2, .36)):
        sc.put(_firs()[0][r.randrange(3)], (x, y, h(x, y) - .1), (0, 0, r.uniform(0, 6)), s)
    for i, (x, y) in enumerate(((1.4, 24), (4.6, 28), (2.4, 33), (6.0, 23))):
        _farm(r, x, y, h(x, y), .3 - .2 * i, .9, "red" if i % 2 == 0 else "white", True)
    steel, black, snow = _box(r, X, Y, Z)
    cam, = sc.load("security_camera_01", ["security_camera_01"])
    for i, x in enumerate((-1.12, .12)):                      # cameras sweeping the sky
        st.box("camfoot", (.10, .10, .12), (X + x, Y - .74, Z + 2.10), steel, .01)
        e = st.empty("camera", (X + x, Y - .74, Z + 2.16))
        o = sc.put(cam, (0, 0, 0), (-.18, 0, 0), 1.25)
        o.parent = e
        dr.ball("camled", .012, bpy.data.materials["statusred"], (.07, -.30, .28), e, 1, 8)
        dr.swing(e, ctx, .5, .5, i * 2, 2, base=(-.5, .35)[i])
    # telescope on its tripod
    TX, TY = .50, 1.75
    z = h(TX, TY)
    wood = _wood("sledgewood", (.95, .66, .44), .75, 1.6)
    for a in (.3, 2.4, 4.5):
        st.tube("tripodleg", [(TX + .05 * math.cos(a), TY + .05 * math.sin(a), z + 1.25), (TX + .24 * math.cos(a), TY + .24 * math.sin(a), z + .65), (TX + .46 * math.cos(a), TY + .46 * math.sin(a), z - .05)], .030, wood)
    st.lathe("tripodhead", [(0, 0), (.09, 0), (.09, .06), (.05, .08), (.05, .16), (0, .16)], steel, 24).location = (TX, TY, z + 1.22)
    e = st.empty("telescope", (TX, TY, z + 1.46))
    e.rotation_euler = (.30, 0, -.12)
    white = _paint("scopewhite", (1, .98, .94), 1.1, .2)
    for nm, pts, w, m in (("scopetube", ((0, -.45, 0), (0, .1, 0), (0, .62, 0)), .10, white), ("scopehood", ((0, .60, 0), (0, .70, 0), (0, .84, 0)), .118, black), ("scopeback", ((0, -.52, 0), (0, -.48, 0), (0, -.42, 0)), .108, black), ("eyepiece", ((0, -.50, 0), (0, -.60, 0), (0, -.66, .07)), .034, black), ("finder", ((.10, -.30, .12), (.10, -.10, .12), (.10, .10, .12)), .026, black)):
        st.tube(nm, pts, w, m, e)
    for y in (-.2, .25):
        st.tube("scopeband", [(0, y - .02, 0), (0, y, 0), (0, y + .02, 0)], .108, steel, e)
    # a crate with a flask and binoculars, still warm
    cx, cy = -.42, 1.55
    o, l = sc.load("wooden_crate_02", ["wooden_crate_02_crate", "wooden_crate_02_lid"])
    zc = h(cx, cy) - .04
    sc.put(o, (cx, cy, zc), (0, 0, .35), .75)
    sc.put(l, (cx, cy, zc + .42 * .75), (0, 0, .35), .75)
    t = zc + .455 * .75
    f, = sc.load("plastic_thermos", ["plastic_thermos"])
    sc.put(f, (cx - .16, cy + .04, t), (0, 0, 2.6), 1.15)
    parts = sc.load("vintage_binocular", ["vintage_binocular_" + q for q in ("right_prism", "right_lens", "middle", "left_prism", "left_lens", "focus", "eye_relief", "diopter")])
    e = st.empty("binocular", (cx + .15, cy - .05, t + .05))
    e.rotation_euler, e.scale = (0, 0, .7), (1.35,) * 3
    for q in parts:
        c = sc.put(q, {"lens": (0, .05, .03), "opter": (-.03, .06, 0)}.get(next((w for w in ("lens", "opter") if q.name.endswith(w)), ""), (0, 0, .03)))
        c.parent = e
    _orb(ctx, lambda t: (-1.3 + .40 * t, 15, 3.6 + .3 * math.sin(t * .8)), .36, "white", 2400, 1)
    q = st.light("AREA", (X - .45, Y - 1.0, Z + 1.35), (X - .8, Y - 3, Z), 26, (1, .70, .36), .8)
    q.visible_camera = q.visible_glossy = False
    _flakes(ctx, r, 70)
    st.light("AREA", (-3.4, -4.8, 4.8), (-.4, -.6, .6), 60, (.76, .84, 1), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (1.8, 1.6, 1.2), 90, (.70, .80, 1), 3).visible_glossy = False
    st.camera((-.5, -7.9, 2.4), (.45, 1.7, 2.65), ctx.move, ctx.amount, F, 28, (1.7, 2.2, 1.9), 7)
    sc.finish("stars", 1.4, 0)


def _screenglass(name, back):
    m, n, b = st.material(name)
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.004, .005, .005, 1), .08
    b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*back, 1), 1.0
    return m


def hess_radar(ctx):
    """Inside the station at night: a big round radar scope in a worn steel case, its sweep showing one blip that should not be there. An old television with the camera's view, a laptop, a radio set, a desk lamp, and through the window the light itself over the snow."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(6)
    sc.mood("stars", (1, 6, 3), (-6, 9, 7), .5, 1.0)
    pine = _boards("cabinpine", (1.15, .80, .52), .62, .34)
    trim, top = _boards("cabintrim", (1.0, .70, .46), .55, .16), _wood("benchtop", (.92, .66, .46), .70, .6)
    black, dark = _get("plasticblack", (.010, .010, .012), (.030, .030, .034), (.35, .55), 3, .1), _paint("scopecase", (.34, .43, .40), .75, .4)
    steel = hl._metal("maststeel", (.80, .84, .90), 1.3, .15, shine=.75)
    st.box("floor", (16, 18, .1), (0, 0, -.05), _wood("cabinfloor", (.80, .62, .46), .55, .45), 0)
    # back wall with a window in it
    WX0, WX1, WZ0, WZ1 = 2.75, 4.35, 2.65, 4.75
    for x0, x1, z0, z1 in ((-8, WX0, 0, 9), (WX1, 8, 0, 9), (WX0, WX1, 0, WZ0), (WX0, WX1, WZ1, 9)):
        st.mesh_obj("wall", [(x0, 3.85, z0), (x1, 3.85, z0), (x1, 3.85, z1), (x0, 3.85, z1)], [(0, 1, 2, 3)], pine, False)
    cx, cz, w, hh = (WX0 + WX1) / 2, (WZ0 + WZ1) / 2, WX1 - WX0, WZ1 - WZ0
    for bx, bz, sx, sz in ((0, hh / 2, w + .26, .13), (0, -hh / 2, w + .34, .13), (-w / 2, 0, .13, hh + .1), (w / 2, 0, .13, hh + .1), (0, 0, .05, hh), (0, 0, w, .05)):
        st.box("windowframe", (sx, .16, sz), (cx + bx, 3.82, cz + bz), trim, .01)
    st.box("sill", (w + .5, .34, .06), (cx, 3.70, WZ0 - .09), trim, .01)
    q = _drift("windowsnow", w, .18, .16, _snow("roofsnow", 1.0, .5), 3)
    q.location = (cx, 3.98, WZ0 + .02)
    # outside: snow, dark firs and the light
    h = lambda x, y: 1.2 + .4 * st.fbm(x, y, 4, 5, 3) + 5.5 * st.smooth((y - 16) / 22) * (.8 + .4 * st.fbm(x, 0, 9, 4, 4))
    _land("outside", h, (-6, 26), (4.6, 46), (130, 150), _snow("valleysnow", 1.0, 1.0, True))
    _forest(r, 90, lambda r: (r.uniform(-2, 24), r.uniform(13, 34)), h, (.22, .40), 5)
    _orb(ctx, lambda t: (6.1 + .16 * t, 13, 6.1 + .16 * math.sin(t * .8)), .30, "white", 900, 1)
    X, Y, T = 1.45, 2.1, 1.18
    st.box("bench", (5.6, 1.55, .10), (X, Y + .25, T - .05), top, .02)
    for x in (-2.6, -.6, 1.6, 2.6):
        st.box("benchleg", (.10, .10, T), (X + x, Y - .42, T / 2), trim, .01)
    st.box("apron", (5.5, .05, .20), (X, Y - .46, T - .20), trim, .01)
    # radar scope
    RX, RZ, R = X - .15, 2.98, 1.26
    st.box("radarcase", (3.0, .95, 3.36), (RX, Y + .98, T + 1.70), dark, .10)
    st.box("radarfront", (2.86, .05, 3.22), (RX, Y + .50, T + 1.70), dark, .04)
    for sx in (-1, 1):
        for z in (.18, 1.70, 3.22):
            o = st.lathe("screw", [(0, .014), (.032, .012), (.040, 0)], steel, 16)
            o.location, o.rotation_euler = (RX + sx * 1.34, Y + .475, T + z), (math.pi / 2, 0, 0)
        st.tube("handle", [(RX + sx * 1.53, Y + .9, T + 1.3), (RX + sx * 1.63, Y + .9, T + 1.5), (RX + sx * 1.63, Y + .9, T + 1.9), (RX + sx * 1.53, Y + .9, T + 2.1)], .028, steel)
    for i in range(9):
        st.box("vent", (.30, .02, .025), (RX - 1.05, Y + .47, T + .30 + .055 * i), black, .005)
    turned = lambda o, d: (setattr(o, "location", (RX, Y + d, RZ)), setattr(o, "rotation_euler", (math.pi / 2, 0, 0)))
    turned(st.lathe("radarhood", [(R, 0), (R + .15, 0), (R + .13, .16), (R + .02, .18), (R, .14)], black, 96), .48)
    turned(st.lathe("radarrim", [(R + .15, 0), (R + .20, 0), (R + .20, .04), (R + .15, .05)], steel, 96), .48)
    turned(st.lathe("radarface", [(0, .035), (R * .5, .026), (R, 0)], _screenglass("radarface", (.0015, .016, .006)), 96), .47)
    dim, bright = st.glow("radardim", (.02, .24, .09), .8), st.glow("radarbright", (.24, 1, .46), 4)
    P = lambda a, q, d=.425: (RX + q * math.cos(a), Y + d, RZ + q * math.sin(a))
    for q in (.31, .62, .93, 1.20):
        st.tube("radarring", [P(TAU * i / 60, q) for i in range(61)], .004, dim)
    for i in range(6):
        a = math.pi * i / 6
        st.tube("radarspoke", [P(a, -1.20), P(a, 0), P(a, 1.20)], .003, dim)
    for i in range(72):
        a = TAU * i / 72
        st.tube("radartick", [P(a, 1.20 - .03 * (1 + (i % 6 == 0))), P(a, 1.19), P(a, 1.21)], .003, dim)
    clut = random.Random(9)
    faint = [st.glow("clutter%d" % i, (.06, .62, .24), .25 + .30 * i) for i in range(4)]
    for i in range(520):                                      # both valley sides as grainy echo
        s, z_ = clut.choice((-1, 1)), clut.uniform(-1.1, 1.1)
        x = s * (.50 + .20 * abs(z_) + .08 * math.sin(z_ * 5 + s)) + clut.gauss(0, .075)
        if math.hypot(x, z_) < 1.18:
            o = dr.ball("clutter", clut.uniform(.004, .014), faint[clut.randrange(4)], (RX + x, Y + .43, RZ + z_), None, 1, 6)
            o.scale = (clut.uniform(.8, 2.2), .3, 1)
    sw = st.empty("sweep", (RX, Y + .42, RZ))
    for i in range(44):                                       # beam with a fading tail
        a0, a1 = .024 * i, .024 * (i + 1.03)
        st.mesh_obj("beam", [(0, .0003 * i, 0), (1.21 * math.cos(a0), .0003 * i, 1.21 * math.sin(a0)), (1.21 * math.cos(a1), .0003 * i, 1.21 * math.sin(a1))], [(0, 1, 2)], _beamglow(i), False, sw)
    for f in range(0, F + 1):
        sw.rotation_euler = (0, f / fps * 1.5, 0)
        sw.keyframe_insert("rotation_euler", frame=f)
    blip = dr.ball("blip", .040, st.glow("blip", (.70, 1, .80), 11), (0, 0, 0), None, 1, 14)
    ring = st.tube("blipring", [(.13 * math.cos(TAU * i / 30), 0, .13 * math.sin(TAU * i / 30)) for i in range(31)], .006, st.glow("blipring", (1, .30, .12), 3.4))
    for f in range(0, F + 2, 2):
        t = f / fps
        p = (RX - .10 + .07 * t, Y + .40, RZ + .20 + .06 * t + .03 * math.sin(t * 2))
        s = 1 + .16 * math.sin(t * 2.4)
        blip.location, ring.location, ring.scale = p, p, (s, 1, s)
        blip.keyframe_insert("location", frame=f)
        ring.keyframe_insert("location", frame=f)
        ring.keyframe_insert("scale", frame=f)
    glass = st.lathe("radarglass", [(0, .05), (R * .6, .04), (R, .01)], dr.glass("scopeglass", (.60, .72, .80), .10), 64)
    turned(glass, .39)
    for i in range(5):
        o = st.lathe("knob", [(0, 0), (.082, 0), (.074, .07), (.060, .09), (0, .09)], black, 28)
        o.location, o.rotation_euler = (RX + .30 + .22 * i, Y + .47, T + .22), (math.pi / 2, 0, 0)
        st.box("knobmark", (.008, .012, .05), (RX + .30 + .22 * i, Y + .375, T + .25), st.glow("knobwhite", (.8, .8, .75), .5), 0, (0, .5 * i - 1, 0))
    for i, c in enumerate(("ledgreen", "ledamber", "ledred")):
        dr.ball("led", .022, st.glow(c, ((.2, 1, .4), (1, .60, .12), (1, .12, .07))[i], 7), (RX - .35 + .12 * i, Y + .46, T + .22), None, .7, 12)
    # television with the camera's view
    tv, = sc.load("television_02", ["television_02"])
    a = .42
    e = st.empty("tv", (X - 2.12, Y + .42, T))
    e.rotation_euler, e.scale = (0, 0, a), (2.3,) * 3
    sc.put(tv, (0, 0, 0)).parent = e
    _tvview(e)
    # laptop: a jagged spectrum
    L = sc.load("classic_laptop", ["classic_laptop", "classic_laptop_screen"])
    e = st.empty("laptop", (X + 2.02, Y + .02, T))
    e.rotation_euler, e.scale = (0, 0, -.38), (1.25,) * 3
    sc.put(L[0], (0, 0, 0)).parent = e
    lid = st.empty("lid", (0, .21, .09), e)
    lid.rotation_euler = (-.18, 0, 0)
    sc.put(L[1], (0, 0, 0)).parent = lid
    st.box("lcd", (.50, .004, .34), (0, -.045, .235), st.glow("lcdblue", (.012, .040, .085), 1.0), 0, parent=lid)
    st.tube("spectrum", [(-.235 + .47 * q / 90, -.050, .10 + .20 * math.exp(-((q - 45) / 17) ** 4) + .025 * r.random() + (.05 if q in (28, 40, 57, 66) else 0)) for q in range(91)], .0028, st.glow("spectrumline", (.30, .75, 1), 3.4), lid)
    for i in range(5):
        st.tube("lcdgrid", [(-.24, -.048, .09 + .07 * i), (0, -.048, .09 + .07 * i), (.24, -.048, .09 + .07 * i)], .0008, st.glow("lcdgrid", (.05, .16, .26), .8), lid)
    # radio set, lamp, flask, notebook, meter
    f, = sc.load("plastic_thermos", ["plastic_thermos"])
    sc.put(f, (X + 1.12, Y - .18, T), (0, 0, 2.4), 1.35)
    b, = sc.load("binder_notebook", ["binder_notebook"])
    sc.put(b, (X - .35, Y - .22, T + .002), (0, 0, .15), 1.5)
    names = ["retro_multimeter_LOD0", "retro_multimeter_handle_LOD0", "retro_multimeter_dial_LOD0", "retro_multimeter_knob_LOD0", "retro_multimeter_buttons_LOD0", "retro_multimeter_cables_LOD0", "retro_multimeter_needle_LOD0"]
    e = st.empty("meter", (X - 1.18, Y - .18, T))
    e.rotation_euler, e.scale = (0, 0, .3), (1.7,) * 3
    for q, at in zip(sc.load("retro_multimeter", names), ((0, 0, 0), (0, 0, .2), (0, .03, 0), (0, .03, 0), (0, .03, 0), (0, .03, 0), (0, -.02, .15))):
        sc.put(q, at).parent = e
    st.tube("cord", [(X + .3, Y + .45, T + .02), (X + .75, Y + .1, T + .015), (X + 1.4, Y + .25, T + .015), (X + 1.9, Y + .4, T + .02)], .014, black)
    # the valley pinned up on the wall
    _wallmap(r, X - 1.95, 3.80, 3.95)
    q = st.light("AREA", (RX, Y + .2, RZ), (RX - .4, -2, 1), 50, (.30, 1, .52), 2.4)
    q.visible_camera = q.visible_glossy = False
    q = st.light("SPOT", (X + .9, Y - .5, 5.4), (X + .5, Y, T + .6), 800, (1, .72, .42), .15, 1.5, .8)   # the lamp overhead
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -4.6, 4.4), (-.2, .2, .8), 230, (1, .78, .54), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -3.6, 5.0), (1.6, 1.8, 1.4), 170, (.50, .70, 1), 2.8).visible_glossy = False
    st.camera((-.5, -7.6, 2.6), (.40, 1.5, 2.35), ctx.move, ctx.amount, F, 30, (1.4, 2.3, 2.6), 6)
    sc.finish("stars", 0, .05)


def _beamglow(i):
    k = (1 - i / 44) ** 2.0
    m = bpy.data.materials.new("beam%d" % i)
    m.use_nodes = True
    n = st.Nodes(m.node_tree)
    out = next(q for q in m.node_tree.nodes if q.type == "OUTPUT_MATERIAL")
    n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeEmission", {"Color": (.10, .85, .34, 1), "Strength": .01 + 1.5 * k + (1.6 if i == 0 else 0)}).outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], out.inputs["Surface"])
    return m


def _tvview(e):
    """What the roof camera sees: dark hills, snow and a white dot, with the lines of an old tube."""
    m, n, b = st.material("tvpicture")
    x, _, z = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Object"]}).outputs[:3]
    hill = n.math("ADD", n.math("MULTIPLY", n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeCombineXYZ", {0: n.math("MULTIPLY", x, 9)}).outputs[0], "Scale": 1.0, "Detail": 5}).outputs[0], .11), -.09)
    ground = sc._ramp(n, n.math("SUBTRACT", hill, z), 0, .006)
    d = n.add("ShaderNodeVectorMath", {0: n.add("ShaderNodeCombineXYZ", {0: x, 2: z}).outputs[0], 1: (.03, 0, .055)}, operation="DISTANCE").outputs["Value"]
    dot = n.math("ADD", sc._ramp(n, d, .006, .013, 7, 0), n.math("MULTIPLY", n.math("POWER", sc._ramp(n, d, 0, .09, 1, 0), 3), .8))
    lines = n.math("ADD", .72, n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", z, 1500)), .28))
    lum = n.math("MULTIPLY", n.math("ADD", n.math("ADD", .05, n.math("MULTIPLY", ground, .22)), dot), lines)
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.004, .005, .006, 1), .12
    n.link(n.add("ShaderNodeCombineColor", {0: n.math("MULTIPLY", lum, .80), 1: n.math("MULTIPLY", lum, .92), 2: lum}).outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    o = st.box("tvpicture", (.29, .003, .215), (0, -.122, .235), m, 0, parent=e)
    return o


def _wallmap(r, x, y, z):
    """A contour map of the valley pinned to the boards."""
    m, n, b = st.material("contourmap")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    q = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.5, "Detail": 3, "Roughness": .45}).outputs[0]
    g = n.math("FRACT", n.math("MULTIPLY", q, 26))
    line = sc._ramp(n, n.math("ABSOLUTE", n.math("SUBTRACT", g, .5)), .06, .14, 1, 0)
    fill = n.ramp(q, [(.38, (.34, .46, .30)), (.50, (.58, .60, .42)), (.62, (.74, .70, .58))])
    n.link(sc._mix(n, n.math("MULTIPLY", line, .65), fill, (.22, .13, .07, 1)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .8
    vx, vz = np.meshgrid(np.linspace(-.85, .85, 40), np.linspace(-1.15, 1.15, 50))
    o = sc.grid("map", np.stack([vx, -.012 * (1 + sc.waves(vx, vz, 4, 12, 1, 5)) - .05 * np.clip((vx * vx + vz * vz) - 1.6, 0, 1), vz], -1), None, m)
    o.location = (x, y, z)
    st.tube("maproute", [(x - .1 + .16 * math.sin(i * .5), y - .035, z - 1.1 + .11 * i) for i in range(21)], .014, _get("mapblue", (.05, .16, .34), (.12, .30, .52), (.5, .7), 3, .1))
    pins = [_get("pin%d" % i, *c, (.15, .3), 9, .02) for i, c in enumerate((((.42, .03, .02), (.60, .06, .04)), ((.50, .34, .03), (.70, .48, .06)), ((.60, .60, .58), (.80, .80, .76))))]
    for i in range(18):
        dr.ball("mappin", .026, pins[i % 3], (x + r.uniform(-.5, .5), y - .07, z + r.uniform(-1.0, 1.0)), None, 1, 12)


def _lode(name, tone, ore, val, seed):
    """Cut rock with metal running through it: a photographed cliff, graded, with bright veins that follow the layers."""
    m, n, b = st.material(name)
    pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
    c1, r1, d1 = sc.photo(n, "cliff_side", .24, .0, pos)
    c2, r2, d2 = sc.photo(n, "rock_face_03", .34, .6, pos)
    big = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": .8, "Detail": 8, "Roughness": .62}).outputs[0]
    f = sc._ramp(n, big, .42, .60)
    c = sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .35, "Value": val, "Color": sc._mix(n, f, c1, c2)}).outputs[0], tone)
    w = n.add("ShaderNodeMapping", {"Vector": pos, "Location": (seed, 0, seed), "Rotation": (0, .42 if seed % 2 else -.42, 0), "Scale": (.55, .55, 2.3)}).outputs[0]
    v = n.add("ShaderNodeTexNoise", {"Vector": w, "Scale": 1.1, "Detail": 9, "Roughness": .58, "Distortion": .7}).outputs[0]
    vein = sc._ramp(n, n.math("ABSOLUTE", n.math("SUBTRACT", v, .5)), .004, .020, 1, 0)
    crumb = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": 13, "Detail": 5, "Roughness": .7}).outputs[0]
    k = n.math("MULTIPLY", vein, sc._ramp(n, crumb, .36, .50))
    n.link(sc._mix(n, k, c, (*ore, 1)), b.inputs["Base Color"])
    n.link(sc._mix(n, k, sc._mix(n, f, r1, r2), (.26, .26, .26, 1)), b.inputs["Roughness"])
    n.link(n.math("MULTIPLY", k, .9), b.inputs["Metallic"])
    n.link(n.add("ShaderNodeBump", {"Height": sc._mix(n, k, sc._mix(n, f, d1, d2), n.math("ADD", .5, n.math("MULTIPLY", crumb, .6))), "Strength": 1.0, "Distance": .12}).outputs[0], b.inputs["Normal"])
    return m


def hess_battery(ctx):
    """The valley sliced open to show one theory: copper-rich rock on one side, zinc and iron on the other, the river between them like the acid in a battery, current creeping through the ground, and bubbles of gas that lift off and begin to glow."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2014)
    sc.mood("stars", (1, 6, 3), (-6, -1, 7), 1.2, 1.0)
    CUT, RX = 2.2, 1.45
    prof = lambda x: .92 + 3.4 * st.smooth((abs(x - RX) - 1.05) / 3.9) + .10 * math.sin(x * 2.1) + .16 * st.fbm(x, 3, 1.5, 6, 6)
    ledge = lambda x, y: .10 * st.fbm(x, y, 1.6, 6, 5) * (1 - _bump(x, y, -1.1, -2.5, 1.5)) + .22 * st.smooth((y - 1.2) / 1.0) * (1 - .8 * _bump(x, y, RX, 2.0, 1.3))
    snow = _snow("valleytop", 1.0, 1.0)
    _land("ledge", ledge, (-12, 14), (-10, 2.4), (330, 190), _snow("yardsnow", 1.0, .9))
    xs = np.linspace(-20, 22, 420)
    top = np.array([prof(x) for x in xs])
    old = lambda x, y: prof(x) + .22 * st.fbm(x, y, 2.4, 6, 4) * min(1, (y - CUT) * 1.2) + 2.6 * st.smooth((y - 14) / 24) * st.smooth((abs(x - RX) - 1) / 9) + 9 * st.smooth((y - 32) / 24) * (.7 + .5 * st.fbm(x, 0, 12, 5, 4)) + .07
    _land("valleytop", old, (-20, 22), (CUT + .02, 58), (300, 330), snow)
    rough = lambda x, z: .30 * sc.waves(x, z, 5, 30, .5, 14) + .10 * sc.waves(x, z, 8, 20, 6, 40)
    for side in (-1, 1):                                      # the two electrodes
        rock = _lode("electrode%d" % (side > 0), *(((1.0, .56, .40), (.95, .47, .20), 1.25, 3) if side < 0 else ((.66, .78, .96), (.74, .80, .88), 1.05, 6)))
        x, u = np.meshgrid(np.linspace(-20, RX, 560) if side < 0 else np.linspace(RX, 22, 560), np.linspace(0, 1, 200))
        t = np.interp(x, xs, top) + .05
        z = -.5 + (t + .5) * u
        sc.grid("cutrock", np.stack([x, CUT + rough(x, z) * .55 * (1 - u ** 8), z], -1), None, rock)
        sign = st.glow("sign%d" % (side > 0), ((1, .30, .05), (.12, .45, 1))[side > 0], 3.2)
        sx, sz = RX + side * 2.30, 1.55
        st.tube("signbar", [(sx - .30, CUT - .30, sz), (sx, CUT - .30, sz), (sx + .30, CUT - .30, sz)], .045, sign)
        if side < 0:
            st.tube("signbar", [(sx, CUT - .30, sz - .30), (sx, CUT - .30, sz), (sx, CUT - .30, sz + .30)], .045, sign)
        q = st.light("POINT", (sx, CUT - .55, sz), (0, 0, 0), 9, ((1, .42, .12), (.36, .72, 1))[side > 0], .2)
        q.visible_camera = q.visible_glossy = False
    # stones and snow at the foot of the cut, a lip of snow along its edge
    stone = sc.rocks(None, (.9, .8, .74), .5, .8)
    _snowed(stone, .9, .35, .65, (1, 1, 1), True)
    sc.scatter(r, stone, 90, lambda r: (lambda x: (x, r.uniform(1.5, 2.15)) if abs(x - RX) > .3 else None)(r.uniform(-6, 9)), ledge, (.08, .30), .04, .5)
    lip = [(x, CUT - .05 + .03 * math.sin(x * 5), prof(x) + .07) for x in np.linspace(-9, 11, 260) if abs(x - RX) > 1.0]
    for part in ([p for p in lip if p[0] < RX], [p for p in lip if p[0] > RX]):
        o = st.tube("sniplip", part, .085, _snow("roofsnow", 1.0, .5), None, lambda u: 1 + .4 * math.sin(u * 61) * math.sin(u * 23))
    # the river, cut through like the rock
    water = bpy.data.materials.new("cutwater")
    water.use_nodes = True
    n = st.Nodes(water.node_tree)
    b = water.node_tree.nodes["Principled BSDF"]
    z = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Position"]}).outputs[2]
    swirl = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeNewGeometry").outputs["Position"], "Scale": 3.0, "Detail": 6, "Distortion": 1.2}).outputs[0]
    lit = n.math("MULTIPLY", sc._ramp(n, z, .45, .98, .15, 1), n.math("ADD", .35, swirl))
    n.link(n.add("ShaderNodeCombineColor", {0: n.math("MULTIPLY", lit, .006), 1: n.math("MULTIPLY", lit, .055), 2: n.math("MULTIPLY", lit, .080)}).outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value, b.inputs["Roughness"].default_value = 1.0, .06
    b.inputs["Base Color"].default_value = (.004, .020, .028, 1)
    n.link(n.add("ShaderNodeBump", {"Height": swirl, "Strength": .3, "Distance": .05}).outputs[0], b.inputs["Normal"])
    s, d = np.meshgrid(np.linspace(-1, 1, 60), np.linspace(0, 1, 20))
    zb = .97 - (.52 * (1 - np.abs(s) ** 2.4)) * (1 - d)
    sc.grid("rivercut", np.stack([RX + s * 1.02, np.full_like(s, CUT - .26), zb], -1), None, water)
    s, y = np.meshgrid(np.linspace(-1, 1, 24), np.linspace(CUT - .26, CUT + 15, 160))
    sc.grid("rivertop", np.stack([RX + s * np.where(y < CUT + .4, 1.02, 1.0 + .10 * np.sin(y * 2)) + .5 * np.sin((y - CUT) * .4) * np.clip(y - CUT, 0, 1), y, .97 + .012 * sc.waves(s * 1.5, y, 3, 16, 2, 9)], -1), None, water)
    # current: beads creeping along curved paths under the river from one side to the other
    bead = [dr.hide(dr.ball("charge%d" % i, 1, st.glow("charge%d" % i, c, 14), (0, 0, 0), None, 1, 10)) for i, c in enumerate(((1, .52, .16), (.40, .78, 1)))]
    air = [dr.hide(dr.ball("chargeair%d" % i, 1, _halo("chargeair%d" % i, c, .8, 5), (0, 0, 0), None, 1, 16)) for i, c in enumerate(((1, .52, .16), (.40, .78, 1)))]
    for p in range(4):
        path = lambda u, p=p: (RX - 2.9 + 5.8 * u, CUT - .42, .60 - (.20 + .12 * p) * math.sin(math.pi * u) + .60 * (2 * u - 1) ** 2 + .05 * p)
        st.tube("currentline", [path(i / 40) for i in range(41)], .005, st.glow("currentline", (.70, .60, .46), 1.0))
        for i in range(13):
            k = (p + i) % 2
            for src, size in ((bead[k], .021), (air[k], .070)):
                o = dr.copy(src, (0, 0, 0), (0, 0, 0), size)
                o.visible_shadow = o.visible_diffuse = False
                for f in range(0, F + 2, 2):
                    u = (i / 13 + f / fps * .10) % 1
                    o.location = path(u if p % 2 else 1 - u)
                    o.keyframe_insert("location", frame=f)
    # bubbles rising; higher up they begin to glow
    b0 = dr.hide(dr.ball("bubble", 1, dr.glass("bubbleglass", (.80, .92, 1), .8), (0, 0, 0), None, 1, 24))
    lit = [dr.hide(dr.ball("litcore" + k, 1, st.glow("orbcore" + k, tuple(.45 + .55 * q for q in COL[k]), 26), (0, 0, 0), None, 1, 16)) for k in ("white", "gold")]
    air = [dr.hide(dr.ball("litair" + k, 1, _halo("bubbleair" + k, COL[k], 1.3, 6.5), (0, 0, 0), None, 1, 32)) for k in ("white", "gold")]
    for i in range(24):
        ph, sp, x0, y0, s = i / 24 + r.uniform(-.02, .02), r.uniform(.080, .105), RX + r.uniform(-.55, .55), CUT + r.uniform(.0, 1.4), r.uniform(.05, .13)
        a, b, c = dr.copy(b0, (0, 0, 0), (0, 0, 0), s), dr.copy(lit[i % 2], (0, 0, 0), (0, 0, 0), s), dr.copy(air[i % 2], (0, 0, 0), (0, 0, 0), s)
        for o in (b, c):
            o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        for f in range(0, F + 3, 3):
            u = (ph + f / fps * sp) % 1
            p = (x0 + .55 * u * math.sin(u * 7 + i) + (x0 - RX) * 1.6 * u, y0 + 1.5 * u, .98 + 5.6 * u)
            g = st.smooth((u - .22) / .35) * st.smooth((1 - u) / .12)
            grow = st.smooth(u / .06)
            for o, k in ((a, s * grow * (1 - .6 * g)), (b, s * .50 * g), (c, s * 3.8 * g)):
                o.location, o.scale = p, (max(k, .0001),) * 3
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("scale", frame=f)
    for z, p in ((3.4, 190), (5.2, 230)):
        q = st.light("POINT", (RX, CUT + .8, z), (0, 0, 0), p, (.95, .86, .70), .5)
        q.visible_camera = q.visible_glossy = False
    _forest(r, 260, lambda r: (lambda y: (RX + r.choice((-1, 1)) * r.uniform(2.8 + .05 * y, 9 + .4 * y), CUT + y))(r.uniform(.9, 34)), old, (.11, .23), 7)
    for x, y, yaw, kind in ((RX - 1.80, CUT + 2.4, .3, "red"), (RX + 1.90, CUT + 1.9, -.3, "red"), (RX + 1.9, CUT + 7, -.2, "white")):
        z = min(old(x + a, y + b) for a in (-.4, .4) for b in (-.3, .3))
        _farm(r, x, y, z - .03, yaw, .42, kind, True)
    st.light("AREA", (RX - 1.5, -3.6, 3.4), (RX, CUT, 1.4), 260, (.95, .93, 1), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (1.8, 1.6, 1.6), 90, (.66, .78, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.6), (.50, 1.8, 3.05), ctx.move, ctx.amount, F, 27, (RX, CUT, 2.2), 8)
    sc.finish("stars", 1.2, 0)


def _grains():
    """Dust under a microscope is broken rock: four scanned stones, pale as quartz, each faintly lit from within."""
    src = sc.load("namaqualand_rocks_01", [f"namaqualand_rocks_01_{q}_LOD3" for q in "abcd"])
    for q in src:
        for m in q.data.materials:
            if m.get("quartz"):
                continue
            m["quartz"] = 1
            b = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
            n = st.Nodes(m.node_tree)
            c = n.add("ShaderNodeHueSaturation", {"Saturation": .45, "Value": 1.7, "Color": b.inputs["Base Color"].links[0].from_socket}).outputs[0]
            n.link(sc._mul(n, c, (1, .94, .86)), b.inputs["Base Color"])
            b.inputs["Roughness"].default_value = .4
            n.link(sc._mul(n, c, (1, .66, .36)), b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = .16
    return src


def hess_dust(ctx):
    """Close up inside one of the lights, as another theory has it: thousands of electrified dust grains lining up by themselves into a slowly turning double spiral, with threads of violet light flickering softly between them."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2010)
    sc.mood("stars", (1, 6, 3), (-6, -1, 7), .25, .5)
    h = lambda x, y: (.26 * st.fbm(x, y, 1.6, 7, 3) + 2.6 * st.smooth((y - 6) / 9) * (.7 + .6 * st.fbm(x, y, 3, 6, 5)) + .9 * st.smooth((abs(x - .8) - 4) / 4)) * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    _land("grainfloor", h, (-14, 16), (-9, 20), (330, 320), sc.rockskin("grainrock", "dark_rock", .34, 1.7, (.84, .88, 1.0)))
    X, Y = 1.45, 2.4
    g = _grains()
    size = 1 / max(max(q.dimensions) for q in g)
    spark = [dr.hide(dr.ball("spark%d" % i, 1, st.glow("spark%d" % i, c, 14), (0, 0, 0), None, 1, 8)) for i, c in enumerate(((.62, .56, 1), (.40, .86, 1), (1, .74, .42)))]
    H = st.empty("helix", (X, Y, 0))
    R, Z0, Z1, turns = 1.0, .55, 6.8, 1.75
    P = lambda u, s, q=R: (q * math.cos(TAU * turns * u + s * math.pi), q * math.sin(TAU * turns * u + s * math.pi), Z0 + (Z1 - Z0) * u)

    def grain(at, k, parent=None):
        o = sc.put(g[r.randrange(4)], at, (r.uniform(0, 6), r.uniform(0, 6), r.uniform(0, 6)), k * size)
        o.parent = parent
        return o
    for s in (0, 1):
        for i in range(760):                                  # big grains in the strand, fine ones round it
            u = r.random() if i > 300 else i / 300
            x, y, z = P(u, s)
            w = .045 if i < 300 else .10
            grain((x + r.gauss(0, w), y + r.gauss(0, w), z + r.gauss(0, w)), r.uniform(.09, .23) if i < 300 else r.uniform(.02, .08), H)
            if i % 5 == 0:
                o = dr.copy(spark[i % 3], (x + r.gauss(0, .14), y + r.gauss(0, .14), z), (0, 0, 0), r.uniform(.005, .013), H)
                o.visible_shadow = False
        c = ((.60, .50, 1), (.36, .80, 1))[s]
        st.tube("strandlight", [P(i / 130, s) for i in range(131)], .012, st.glow("strand%d" % s, c, 5.0), H)
        o = st.tube("strandair", [P(i / 130, s) for i in range(131)], .26, _halo("strandair%d" % s, c, .26, 3.2), H, lambda u: max(.02, st.smooth(u / .10) * st.smooth((1 - u) / .10)))
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    arc = st.glow("arcviolet", (.70, .58, 1), 9)
    fork = st.glow("arcfork", (.60, .46, 1), 3)
    for i in range(17):                                       # threads of discharge, forked like the real thing
        a, b = Vector(P((i + .5) / 17, 0)), Vector(P((i + .5) / 17, 1))
        j = lambda q, w: Vector((r.uniform(-w, w), r.uniform(-w, w), r.uniform(-w, w))) * math.sin(math.pi * q)
        e = st.empty("arcs", (0, 0, 0), H)
        pts = [a.lerp(b, q / 26) + j(q / 26, .065) for q in range(27)]
        st.tube("arc", [tuple(p) for p in pts], .0055, arc, e)
        for _ in range(3):
            q = r.randrange(4, 20)
            d = Vector((r.uniform(-.3, .3), r.uniform(-.3, .3), r.uniform(-.35, .35)))
            st.tube("arcfork", [tuple(pts[q] + d * w / 7 + Vector((r.uniform(-.02, .02), 0, r.uniform(-.02, .02)))) for w in range(8)], .003, fork, e)
        ph = r.uniform(0, 6)
        for f in range(0, F + 4, 4):                          # a slow swell, never a flash
            k = 1 + .025 * math.sin(f / fps * 1.3 + ph)
            e.scale = (1, 1, k)
            e.keyframe_insert("scale", frame=f)
    for f in range(0, F + 3, 3):
        t = f / fps
        H.rotation_euler = (.03 * math.sin(t * .6), .03 * math.sin(t * .5), .55 * t)
        H.location.z = .06 * math.sin(t * .9)
        H.keyframe_insert("rotation_euler", frame=f)
        H.keyframe_insert("location", frame=f)
    for i in range(330):                                      # grains drifting in to join
        a, q, z, sp = r.uniform(0, TAU), r.uniform(1.4, 4.6), r.uniform(.4, 7.4), r.uniform(.05, .11)
        o = grain((0, 0, 0), r.uniform(.03, .13)) if i % 3 else dr.copy(spark[i % 9 // 3], (0, 0, 0), (0, 0, 0), r.uniform(.004, .011))
        ph, ry = r.random(), r.uniform(-.5, .5)
        for f in range(0, F + 4, 4):
            u = (f / fps * sp + ph) % 1
            d = q - (q - 1.05) * u
            o.location = (X + d * math.cos(a + 1.3 * u), Y + d * math.sin(a + 1.3 * u), z + .4 * math.sin(u * 5 + i))
            o.rotation_euler.z = ry * f / fps
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    air = dr.ball("plasma", 1, _halo("plasmaair", (.36, .34, 1), .11, 5.0), (X, Y + .2, 3.7), None, 1, 64)
    air.scale = (4.4, 4.4, 6.0)
    air.visible_shadow = air.visible_diffuse = air.visible_glossy = False
    for i in range(340):                                      # fallen grains on the ground
        a, q = r.uniform(0, TAU), r.uniform(.3, 6.0)
        x, y = X + q * math.cos(a), Y + q * math.sin(a) * .9
        if math.hypot(x + 1.1, y + 2.4) > 1.3:
            grain((x, y, h(x, y) + .01), r.uniform(.06, .42) ** 1.3)
    for z, c, p in ((1.4, (.46, .52, 1), 190), (3.6, (.62, .54, 1), 230), (5.6, (.40, .78, 1), 190)):
        q = st.light("POINT", (X, Y, z), (0, 0, 0), p, c, .4)
        q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -4.6, 4.6), (.4, 1.2, 2.8), 260, (1, .86, .72), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -3.8, 5.0), (1.6, 1.8, 2.4), 210, (.46, .58, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.4), (.45, 1.7, 2.90), ctx.move, ctx.amount, F, 28, (X, Y - .8, 2.8), 5)
    st.grade((.016, .013, .045), 10, 34, .55, .6, 1.0, .25)


ALL = (hess_valley, hess_farm, hess_station, hess_radar, hess_battery, hess_dust)
NIGHT = ((.86, .90, 1), (.50, .66, 1), .60)
_S = dict(at=(-1.15, -2.4, None), scale=.80, yaw=28, outfit="none", calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=NIGHT)
SETS = {
    "hess_valley": dict(_S, hero=(1.4, 12, 4.0), look=(1.6, 12, 5.0), act="amazed", cam=((-.5, -8.2, 2.7), (.45, 1.9, 3.05), 27)),
    "hess_farm": dict(_S, hero=(1.8, 3.4, 2.6), look=(2.4, 5.0, 4.8), act="point", cam=((-.5, -8.0, 2.3), (.45, 1.7, 2.75), 28), light=((1, .84, .62), (.50, .66, 1), .65)),
    "hess_station": dict(_S, hero=(1.7, 2.2, 1.9), look=(.6, 10, 4.6), act="amazed", cam=((-.5, -7.9, 2.4), (.45, 1.7, 2.65), 28)),
    "hess_radar": dict(_S, hero=(1.4, 2.3, 2.6), look=(1.4, 2.3, 3.0), act="lean_in", cam=((-.5, -7.6, 2.6), (.40, 1.5, 2.35), 30), at=(-1.15, -2.2, 0), front=dict(at=(-.85, -2.8, 0), yaw=0), light=((1, .82, .60), (.40, .85, .70), .6)),
    "hess_battery": dict(_S, hero=(1.45, 2.2, 2.2), look=(1.5, 2.2, 3.4), act="point", cam=((-.5, -8.2, 2.6), (.50, 1.8, 3.05), 27)),
    "hess_dust": dict(_S, hero=(1.45, 2.2, 3.0), look=(1.45, 2.2, 4.2), act="amazed", cam=((-.5, -8.0, 2.4), (.45, 1.7, 2.90), 28), light=((.96, .88, .94), (.46, .58, 1), .9)),
}
