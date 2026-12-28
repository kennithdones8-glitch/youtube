"""The Longyou Caves. A village pond in the mist being pumped dry in 1992, the doorway that came up out of the water, the giant hand-cut hall below it, chisel lines spreading over a wall by lamplight, the hill cut open to show cave beside cave, and the old pots in the mud. Rock, mud, trees and gear are real scans; there are no made-up people."""
import math
import random

import bmesh
import bpy
import numpy as np

import dressing as dr
import scans as sc
import scenes_derin as de
import scenes_falls as fa
import scenes_hell as hl
import scenes_nazca as nz
import scenes_stones as stones
import scenes_wow as wow
import studio as st

TAU = math.tau
_get, _bump, _wood = fa._get, fa._bump, nz._wood
BAND = .46                                                    # height of one band of chisel lines


def _chiselled(name="chiselled", tone=(1.0, .70, .52), val=.80, wet=None, raw=None, k=1.0):
    """Red siltstone from photographs, cut in level bands of slanting chisel grooves, streaked by water. Needs the "cut" attribute: metres along the wall, metres up it.
    wet: dark and shiny up to this height. raw: (first, last, frames): grooves appear behind this moving front, by the "along" attribute. k: size of the lines."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
    noise = lambda scale, detail=8, v=pos, rough=.65: n.add("ShaderNodeTexNoise", {"Vector": v, "Scale": scale, "Detail": detail, "Roughness": rough}).outputs[0]
    big, fine = noise(.55, 9), noise(7, 7)
    c1, r1, d1 = sc.photo(n, "rock_face_03", .24 / k)
    c2, r2, d2 = sc.photo(n, "cliff_side", .34 / k, .8)
    f = sc._ramp(n, big, .42, .58)
    c, r, d = sc._mix(n, f, c1, c2), sc._mix(n, f, r1, r2), sc._mix(n, f, d1, d2)
    c = sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .62, "Value": val, "Color": c}).outputs[0], tone)
    s = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeAttribute", attribute_name="cut").outputs["Vector"]})
    u = n.math("ADD", s.outputs[0], n.math("MULTIPLY", n.math("SUBTRACT", fine, .5), .07 * k))
    v = n.math("ADD", s.outputs[1], n.math("MULTIPLY", n.math("SUBTRACT", big, .5), .10 * k))
    slant = n.math("ADD", n.math("MULTIPLY", u, .866), n.math("MULTIPLY", v, .5))
    slant = n.math("ADD", slant, n.math("MULTIPLY", n.math("SUBTRACT", noise(1.6), .5), .10 * k))
    groove = n.math("POWER", n.math("PINGPONG", n.math("MULTIPLY", slant, 13.0 / k), 1.0), .7)
    q = n.math("FRACT", n.math("DIVIDE", v, BAND * k))
    seam = sc._ramp(n, n.math("ABSOLUTE", n.math("SUBTRACT", q, .5)), .44, .495)
    worn = sc._ramp(n, noise(.9, 7), .36, .56, .35, 1)        # some places are worn nearly smooth
    if raw:
        a, z, F = raw
        t = n.add("ShaderNodeValue")
        for g, w in ((0, a), (F, z)):
            t.outputs[0].default_value = w
            t.outputs[0].keyframe_insert("default_value", frame=g)
        for w in m.node_tree.animation_data.action.fcurves:
            for g in w.keyframe_points:
                g.interpolation = "LINEAR"
        done = sc._ramp(n, n.math("SUBTRACT", t.outputs[0], n.math("ADD", n.add("ShaderNodeAttribute", attribute_name="along").outputs["Fac"], n.math("MULTIPLY", fine, .05))), 0, .035)
        worn = n.math("MULTIPLY", done, sc._ramp(n, noise(.9, 7), .30, .5, .8, 1))
        seam = n.math("MULTIPLY", seam, done)
        c = sc._mix(n, done, sc._mul(n, c, (.62, .58, .56)), sc._mul(n, c, (1.25, 1.16, 1.08)))
    cut = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, groove), worn)
    c = sc._mix(n, n.math("MULTIPLY", cut, .62), c, sc._mul(n, c, (.34, .30, .28)))
    c = sc._mix(n, n.math("MULTIPLY", seam, .7), c, sc._mul(n, c, (.28, .25, .24)))
    run = noise(1.0, 7, n.add("ShaderNodeMapping", {"Vector": pos, "Scale": (1.5 / k, 1.5 / k, .16 / k)}).outputs[0])
    damp = sc._ramp(n, run, .52, .66)
    c = sc._mix(n, n.math("MULTIPLY", damp, .62), c, sc._mul(n, c, (.30, .29, .30)))
    c = sc._mix(n, n.math("MULTIPLY", sc._ramp(n, noise(1.3, 7, n.add("ShaderNodeMapping", {"Vector": pos, "Scale": (1.2 / k, 1.2 / k, .22 / k), "Location": (7, 3, 1)}).outputs[0]), .56, .70), .30), c, (.42, .36, .28, 1))
    r = sc._mix(n, n.math("MULTIPLY", damp, .8), r, (.30, .30, .30, 1))
    if wet is not None:
        w = sc._ramp(n, n.math("ADD", n.add("ShaderNodeSeparateXYZ", {0: pos}).outputs[2], n.math("MULTIPLY", big, .5)), wet, wet + .5, 1, 0)
        green = sc._ramp(n, noise(2.6), .44, .60)
        c = sc._mix(n, n.math("MULTIPLY", w, .62), c, sc._mix(n, green, (.016, .013, .010, 1), (.018, .030, .010, 1)))
        r = sc._mix(n, w, r, (.16, .16, .16, 1))
    n.link(c, b.inputs["Base Color"])
    n.link(r, b.inputs["Roughness"])
    h = n.math("ADD", n.math("SUBTRACT", n.math("MULTIPLY", d, .9), n.math("MULTIPLY", cut, .55)), n.math("MULTIPLY", seam, -.8))
    n.link(n.add("ShaderNodeBump", {"Height": h, "Strength": 1.0, "Distance": .07 * k}).outputs[0], b.inputs["Normal"])
    return m


def _cut(name, P, U, mat=None, mask=None, along=None):
    """A cut face: P is (rows, cols, 3), U is (rows, cols, 2) in metres along and up."""
    o = de._grid(name, P, mask, mat or _chiselled())
    at = o.data.attributes.new("cut", "FLOAT_VECTOR", "POINT")
    at.data.foreach_set("vector", np.concatenate([U, np.zeros(U.shape[:2] + (1,))], -1).reshape(-1).astype("f"))
    if along is not None:
        o.data.attributes.new("along", "FLOAT", "POINT").data.foreach_set("value", along.reshape(-1).astype("f"))
    return o


def _step(z):
    """Each band is cut a little deeper than the one above, so the wall steps in and out by a finger's width."""
    return .030 * ((z / BAND) % 1)


def _pier(x, y, z1, w=.62, d=1.5, yaw=0.0, lean=.0):
    """A fish-tail pillar: a rounded wedge, narrow edge to the front, flaring where it meets floor and roof."""
    A, K = 72, 90
    t = np.linspace(0, TAU, A + 1)
    px, py = w * np.sin(t) * (.62 - .38 * np.cos(t + math.pi) * 1.0), -d * .5 * np.cos(t)
    per = np.concatenate([[0], np.cumsum(np.hypot(np.diff(px), np.diff(py)))])
    z = np.linspace(-.1, z1, K)
    k = 1 + .55 * np.clip((z - z1 + 1.6) / 1.6, 0, 1) ** 2 + .22 * np.clip((.7 - z) / .7, 0, 1) ** 2
    c, s = math.cos(yaw), math.sin(yaw)
    X = x + k[:, None] * (px * c - py * s)[None] + lean * z[:, None]
    Y = y + k[:, None] * (px * s + py * c)[None]
    Z = np.repeat(z[:, None], A + 1, 1)
    return _cut("pier", np.stack([X, Y, Z], -1), np.stack([np.repeat(per[None], K, 0), Z], -1))


def _beam(p0, p1, r0, r1, col=(1, .93, .80), k=.10):
    """A soft shaft of daylight between two points."""
    from mathutils import Vector
    m = bpy.data.materials.get("sunshaft")
    if not m:
        m, n, b = st.material("sunshaft")
        out = n.t.nodes["Material Output"]
        z = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Generated"]}).outputs[2]
        lw = n.add("ShaderNodeLayerWeight", {"Blend": .35}).outputs["Facing"]
        q = n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", 1.0, lw), 2.2), n.math("MULTIPLY", n.math("ADD", z, .10), k))
        n.link(q, (e := n.add("ShaderNodeEmission", {"Color": (*col, 1)})).inputs["Strength"])
        n.link(n.add("ShaderNodeAddShader", {0: e.outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], out.inputs[0])
        n.t.nodes.remove(b)
    a, b = Vector(p0), Vector(p1)
    L = (b - a).length
    o = st.lathe("beam", [(r1, 0), (r0, L)], m, 40)
    o.location, o.rotation_euler = b, (a - b).to_track_quat("Z", "Y").to_euler()
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    return o


def _mud(name, wet=None, val=1.15, tone=(1.0, .80, .64)):
    """Cave silt from photographs, smooth in places and cracked in others, with grit. wet: puddles form below this height, with a dark shore."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
    big = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": .7, "Detail": 8, "Roughness": .62}).outputs[0]
    c1, r1, d1 = sc.photo(n, "brown_mud_03", .45)
    c2, r2, d2 = sc.photo(n, "mud_cracked_dry_riverbed_002", .38, .7)
    c3, r3, d3 = sc.photo(n, "sandy_gravel_02", .60, 1.9)
    f, g = sc._ramp(n, big, .46, .58), sc._ramp(n, big, .44, .34, 0, .7)
    c, r, d = (sc._mix(n, g, sc._mix(n, f, p, q), w) for p, q, w in ((c1, c2, c3), (r1, r2, r3), (d1, d2, d3)))
    c = sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .75, "Value": val, "Color": c}).outputs[0], tone)
    if wet is not None:
        z = n.add("ShaderNodeSeparateXYZ", {0: pos}).outputs[2]
        w = sc._ramp(n, n.math("ADD", z, n.math("MULTIPLY", n.math("SUBTRACT", big, .5), .08)), wet, wet + .09, 1, 0)
        c, r = sc._mix(n, n.math("MULTIPLY", w, .66), c, (.012, .009, .007, 1)), sc._mix(n, w, r, (.13, .13, .13, 1))
    n.link(c, b.inputs["Base Color"])
    n.link(r, b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": .9, "Distance": .05}).outputs[0], b.inputs["Normal"])
    return m


def _lantern(ctx, at, yaw=0.0, k=2.4, power=16, seed=0, size=.10):
    for q in sc.load("Lantern_01", ["Lantern_01", "Lantern_01_glass"]):
        sc.put(q, at, (0, 0, yaw), k)
    sc.fire(ctx, [(at[0], at[1], at[2] + .070 * k, .052 * k)], 9 + seed, .8, 0, 1.3)
    hl._glowlamp(ctx, (at[0], at[1] - .07 * k, at[2] + .12 * k), power, size, seed, (1, .60, .26), .07)


def _oil(ctx, at, power=10, seed=0):
    """A clay saucer of oil with a small real flame."""
    st.lathe("lampbowl", [(0, 0), (.05, 0), (.095, .035), (.10, .06), (.085, .055), (0, .03)], nz._clay("lampclay", (1.0, .52, .32), .8), 28).location = at
    sc.fire(ctx, [(at[0], at[1], at[2] + .045, .17)], 20 + seed, .7, .1, 1.3)
    hl._glowlamp(ctx, (at[0], at[1] - .06, at[2] + .20), power, .08, seed, (1, .56, .22), .09)


def _wicker():
    m = bpy.data.materials.get("wicker")
    if m:
        return m
    m, n, b = st.material("wicker")
    x, y, z = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Object"]}).outputs[:3]
    an = n.math("ARCTAN2", y, x)
    row = n.math("SINE", n.math("MULTIPLY", z, 130))
    ov = n.math("ABSOLUTE", n.math("SINE", n.math("ADD", n.math("MULTIPLY", an, 18), n.math("MULTIPLY", n.math("ROUND", n.math("MULTIPLY", z, 41.4)), 1.571))))
    hh = n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", row, .5), .5), n.math("ADD", .35, ov))
    straw = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeCombineXYZ", {0: n.math("MULTIPLY", an, 3), 2: n.math("MULTIPLY", z, 40)}).outputs[0], "Scale": 1.2, "Detail": 6}).outputs[0]
    col = n.ramp(straw, [(.36, (.17, .095, .038)), (.62, (.38, .245, .115))])
    n.link(sc._mix(n, sc._ramp(n, hh, .1, .7, .75, 0), col, sc._mul(n, col, (.25, .22, .20))), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .8
    n.link(n.add("ShaderNodeBump", {"Height": hh, "Strength": 1.0, "Distance": .016}).outputs[0], b.inputs["Normal"])
    return m


def _rubble(level=3):
    """Broken red stone: scanned rocks graded to the cave's colour. About a tenth of a metre at size 1."""
    src = sc.load("namaqualand_rocks_01", [f"namaqualand_rocks_01_{q}_LOD{level}" for q in "abcd"])
    sc.tint(src[0], (1.0, .66, .50), .62, .80)
    return src


def _basket(r, at, k=1.0, parent=None):
    b = st.empty("basket", at, parent)
    b.scale = (k,) * 3
    st.lathe("basketbody", [(0, 0), (.20, 0), (.28, .22), (.31, .40), (.33, .42), (.29, .40), (.26, .24), (0, .20)], _wicker(), 40, b)
    src = _rubble()
    for q in range(16):
        o = sc.put(src[q % 4], (r.uniform(-.18, .18), r.uniform(-.18, .18), .32 + r.uniform(0, .10)), (r.uniform(0, 6), r.uniform(0, 6), 0), r.uniform(.8, 1.7))
        o.parent = b
    return b


def _hall(ctx, wet=True):
    """The great cave: walls, a roof that slopes down to the back, three piers, a hole full of daylight and a stair cut down the right-hand wall."""
    XL, XR, YB, YF = -5.4, 6.6, 13.5, -8.5
    roof = lambda y: 8.7 + .27 * (YB - y)
    W = de._waves
    x, k = np.meshgrid(np.linspace(XL - .5, XR + .5, 400), np.linspace(0, 1, 520))
    z = -.2 + k * (roof(YB) + .4)
    _cut("back", np.stack([x, YB - .55 * k + .07 * W(x, z, 3) - _step(z), z], -1), np.stack([x, z], -1))
    y, k = np.meshgrid(np.linspace(YF, YB + .2, 520), np.linspace(0, 1, 420))
    z = -.2 + k * (roof(y) + .4)
    for X, s, sd in ((XL, 1, 5), (XR, -1, 6)):
        _cut("side", np.stack([X + s * (.9 * k ** 1.6) + s * (.07 * W(y, z, sd) - _step(z)), y, z], -1), np.stack([y, z], -1))
    HX, HY, HW, HD = 3.6, 7.6, 1.15, 1.7
    x, y = np.meshgrid(np.linspace(XL - .4, XR + .4, 420), np.linspace(YF, YB + .2, 560))
    hole = np.maximum(np.abs(x - HX) / HW, np.abs(y - HY) / HD) < 1
    _cut("roof", np.stack([x, y, roof(y) + .05 * W(x, y, 8)], -1), np.stack([x, y * 1.04], -1), None, ~hole)
    t = np.linspace(0, TAU, 5)[None] + math.pi / 4
    zz = np.linspace(0, 3.2, 12)[:, None]
    X, Y = HX + HW * 1.42 * np.cos(t) * np.ones_like(zz), HY + HD * 1.42 * np.sin(t) * np.ones_like(zz)
    Z = roof(HY) - .5 + zz * np.ones_like(t)
    _cut("shaft", np.stack([X, Y, Z], -1), np.stack([t * 1.6 * np.ones_like(zz), Z], -1))
    for a in ((-1.7, 7.8, .02), (1.35, 10.6, .0), (4.5, 11.0, -.02)):
        _pier(a[0], a[1], roof(a[1]) + .3, .62, 1.7, .10 * a[0], a[2])
    fz = lambda x, y: (.13 * st.fbm(x, y, 2.2, 5, 4) + .03 * st.fbm(x, y, .4, 4, 6)) * (1 - _bump(x, y, -1.1, -2.6, 1.6)) + .02
    st.terrain("floor", 24, 460, fz, _mud("cavefloor", -.02 if wet else None), (.6, 2.5))
    # stair down the right wall, out of the shaft
    P, n = [(4.9, 9.4, 11.2), (5.25, 1.0, 0)], 46
    for i in range(n):
        u = i / (n - 1)
        zt = 9.6 * (1 - u)
        yy, xx = 9.2 - 7.4 * u, 5.35 + .35 * u
        h = zt + .3
        a = np.array([[[xx - .62, yy - .11, 0], [xx + 1.2, yy - .11, 0]], [[xx - .62, yy - .11, h], [xx + 1.2, yy - .11, h]], [[xx - .62, yy + .11, h], [xx + 1.2, yy + .11, h]]], float)
        a[0, :, 2] = max(-.1, zt - 1.5)
        _cut("step", a, a[..., [0, 2]])
        b = np.array([[[xx - .62, yy - .11, max(-.1, zt - 1.5)], [xx - .62, yy + .11, max(-.1, zt - 1.5)]], [[xx - .62, yy - .11, h], [xx - .62, yy + .11, h]]], float)
        _cut("stepside", b, b[..., [1, 2]])
    stair = lambda u: (5.15 + .35 * u, 9.2 - 7.4 * u, 9.6 * (1 - u) + .3)
    return roof, fz, stair, (HX, HY)


def ly_cave(ctx):
    """Inside: a hall cut from solid rock, taller than a house, every surface combed with chisel lines. show=found: just drained, still dripping, puddles and mud, lanterns set down on the floor. show=today: dry, lit up, with a walkway."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1992)
    today = ctx.p.get("show", "found") == "today"
    st.world_color((.020, .019, .020), .5)
    roof, fz, stair, (HX, HY) = _hall(ctx, not today)
    _beam((HX, HY, roof(HY) + .6), (1.9, 4.6, 0), 1.05, 1.75, k=.10 if today else .13)
    q = st.light("SPOT", (HX + .55, HY + 1.0, roof(HY) + 2.6), (1.9, 4.6, 0), 15000, (1, .93, .80), .25, .42, .35)
    q.visible_camera = False
    st.light("AREA", (HX, HY, roof(HY) + .4), (2, 5, 0), 900, (.80, .90, 1), 2.0).visible_camera = False
    if today:
        up = st.glow("uplight", (1, .74, .42), 14)
        black = hl._metal("lampblack", (.20, .20, .21), .5, .2)
        for i, (x, y, tx, ty) in enumerate(((-1.7, 6.3, -1.7, 7.8), (1.35, 9.2, 1.35, 10.6), (4.4, 9.7, 4.5, 11), (-4.5, 9.0, -5.3, 10), (-.2, 12.4, -.2, 13.4), (3.1, 12.4, 3.1, 13.4), (-4.4, 3.2, -5.2, 4.0))):
            st.lathe("lampcan", [(0, .14), (.09, .13), (.10, 0), (0, 0)], black, 20).location = (x, y, fz(x, y))
            st.lathe("lampglass", [(0, .145), (.075, .142)], up, 18).location = (x, y, fz(x, y))
            st.light("SPOT", (x, y, .3), (tx, ty, 6.5), 1300, (1, .74, .46), .12, 1.15, .7).visible_camera = False
        deck, rail = _wood("walkway", (.85, .66, .50), .62), hl._metal("railsteel", (.8, .82, .85), 1.0, .2, shine=.8)
        mid = lambda i: 2.5 - 1.5 * math.sin(i * .05)
        for i in range(62):
            st.box("plank", (1.5, .176, .06), (mid(i * .68) + r.uniform(-.02, .02), -.9 + .19 * i, .24 + r.uniform(-.004, .004)), deck, .008, (0, 0, r.uniform(-.01, .01)))
        for s in (-1, 1):
            f = lambda i: (mid(i) + s * .76, -.9 + .28 * i)
            st.tube("handrail", [(*f(i), .92) for i in range(0, 42, 3)], .026, rail)
            st.tube("midrail", [(*f(i), .60) for i in range(0, 42, 3)], .014, rail)
            st.tube("bearer", [(*f(i), .14) for i in range(0, 42, 3)], .05, deck)
            for i in range(0, 42, 4):
                st.tube("post", [(*f(i), .0), (*f(i), .55), (*f(i), .92)], .020, rail)
    else:
        sc.water(ctx, -.030, fz, 22, (.6, 2.5), (.02, .03), (), (.014, .013, .010), .05, 220)
        for i, (x, y, p) in enumerate(((.75, 4.3, 60), (2.9, 6.2, 75), (-2.7, 6.0, 60), (4.35, 2.3, 26))):
            _lantern(ctx, (x, y, fz(x, y) - .01), i * 1.3, 2.5, p, i, .14)
        for i, u in enumerate((.30, .55, .80)):
            x, y, z = stair(u)
            _lantern(ctx, (x - .3, y, z), i, 2.0, 30, i + 5, .12)
        hose = hl._metal("oldhose", (.35, .42, .55), .55, .5, shine=0)
        st.tube("hose", [(3.7, 3.4, .06), (4.3, 4.6, .07), (4.0, 6.2, .06), (4.3, 7.6, .4), (4.1, 8.0, 3.5), (3.7, 7.9, 8), (3.5, 7.8, 11.5)], .055, hose)
        drop = _get("dripwater", (.30, .33, .36), (.42, .46, .50), (.1, .2), 4, 0)
        for i in range(30):
            o = dr.ball("drip", .007, drop, (0, 0, 0), None, 9, 8)
            x, y, ph = r.uniform(-3, 5), r.uniform(1, 9), r.random()
            for f in range(0, F + 2, 2):
                t = (f / fps * .75 + ph) % 1
                o.location = (x, y, max(-.2, roof(y) - 14 * t * t))
                o.keyframe_insert("location", frame=f)
    src = _rubble(2)
    clear = lambda x, y: math.hypot(x + 1.1, y + 2.5) > 1.0 and not (today and abs(x - 2.5 + 1.5 * math.sin((y + .9) / .28 * .05)) < 1.0 and y > -1.1)
    for i in range(420):                                      # fallen stone, thicker along the walls
        x = r.choice((-5.3 + abs(r.gauss(0, .9)), 6.2 - abs(r.gauss(0, 1.0)), r.uniform(-5, 6)))
        y = r.uniform(-4, 13)
        if clear(x, y):
            sc.put(src[i % 4], (x, y, fz(x, y) - .02), (r.uniform(-.5, .5), r.uniform(-.5, .5), r.uniform(0, 6.3)), r.uniform(.3, 1.4) * (2.6 if r.random() < .10 else 1))
    st.light("AREA", (-3.4, -5.0, 5.2), (0, 2, 2.0), 300, (1, .84, .66), 3.0).visible_glossy = False
    st.light("AREA", (4.6, -4.4, 6.5), (0, 8, 4.0), 420, (.56, .72, 1), 3.4).visible_glossy = False
    st.motes(130, ((-1, 5), (1, 9), (.4, 9)), .007, st.glow("dustgold", (1, .88, .66), 1.8), F, (.05, 0, .10), 5)
    st.camera((-.5, -8.2, 2.3), (.45, 1.7, 3.35), ctx.move, ctx.amount, F, 25, (1.2, 6, 3), 8)
    st.grade((.060, .050, .046), 12, 46, .12, .5, 1.05, .22)


def ly_carve(ctx):
    """Two thousand years ago, as it may have looked: a wall half finished behind bamboo scaffolding, tools and oil lamps on the planks. Band by band the chisel lines spread across the bare rock while chips and dust fall."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(206)
    st.world_color((.024, .017, .012), .5)
    roof, fz, stair, (HX, HY) = _hall(ctx, False)
    st.light("AREA", (HX, HY, roof(HY) + .4), (3, 6, 0), 420, (.62, .76, 1), 2.0).visible_camera = False
    _beam((HX, HY, roof(HY) + .6), (2.6, 5.4, 0), 1.05, 1.5, (.80, .88, 1), .05)
    WY, X0, X1, ROWS, ZT, T = 5.2, -.9, 3.9, 6, BAND * 9, F * .94
    x, k = np.meshgrid(np.linspace(X0, X1, 420), np.linspace(0, 1, 620))
    z = -.1 + 8.6 * k
    edge = np.clip((np.abs(x - 1.5) - 1.9) / .5, 0, 1) ** 2
    wall = lambda x, z: WY + .10 * de._waves(x, z, 12) - .0116 * (z + .1)
    row = (ZT - z) / BAND
    way = np.floor(row) % 2                                   # left to right, then back again, as a mason would
    u = np.clip((x - X0) / (X1 - X0), 0, 1)
    u = np.where(way > 0, 1 - u, u)
    along = np.where(row < 0, -9.0, np.floor(row) + u)
    raw = np.clip(row, 0, 1) * .06 * np.abs(de._waves(x * 2.2, z * 2.2, 31, 18, .8, 9))
    _cut("newface", np.stack([x, wall(x, z) + .9 * edge - raw, z], -1), np.stack([x, z], -1), _chiselled("freshcut", (1.0, .70, .52), .92, None, (0, ROWS, int(T))), None, along)
    for sx in (X0, X1):
        y, k2 = np.meshgrid(np.linspace(WY + .85, 8.2, 60), np.linspace(-.1, 8.5, 160))
        _cut("faceside", np.stack([np.full_like(y, sx), y, k2], -1), np.stack([y, k2], -1))
    cane, rope, plank = _wood("cane", (1.15, .92, .55), 1.1, 1.6), _get("hemprope", (.20, .140, .070), (.42, .32, .18), (.85, .97), 12, .8, 40), _wood("rawplank", (1.0, .76, .54), .85)
    for px in (-.55, 3.55):
        for py in (3.55, 4.75):
            st.tube("caneleg", [(px, py, -.05), (px + r.uniform(-.03, .03), py, 2.4), (px, py, 5.4)], .045, cane)
            for q in range(12):
                st.lathe("node", [(.046, -.012), (.054, 0), (.046, .012)], cane, 16).location = (px, py, .4 + .42 * q)
    for z_ in (1.25, 4.62):
        for py in (3.55, 4.75):
            st.tube("canebeam", [(-.85, py, z_), (1.45, py, z_ - .03), (3.85, py, z_)], .040, cane)
            for px in (-.55, 3.55):
                for q in range(4):
                    st.lathe("lash", [(.052, -.012), (.064, 0), (.052, .012)], rope, 18).location = (px, py, z_ - .05 + .028 * q)
        for i in range(5):
            st.box("scaffoldplank", (4.5, .20, .05), (1.5 + r.uniform(-.06, .06), 3.72 + .23 * i, z_ + .07), plank, .008, (0, r.uniform(-.006, .006), r.uniform(-.012, .012)))
    st.tube("brace", [(-.55, 3.5, .1), (.0, 3.5, .65), (.55, 3.5, 1.2)], .035, cane)
    st.tube("brace", [(3.55, 3.5, .1), (3.0, 3.5, .65), (2.45, 3.5, 1.2)], .035, cane)
    for s in (-.18, .18):
        st.tube("ladder", [(-1.25 + s, 3.1, 0), (-1.0 + s, 3.35, 2.4), (-.8 + s, 3.6, 5.0)], .030, cane)
    for i in range(14):
        q = (i + .5) / 14
        a = -1.25 + .45 * q
        st.tube("rung", [(a - .2, 3.1 + .5 * q, 5.0 * q), (a, 3.1 + .5 * q, 5.0 * q), (a + .2, 3.1 + .5 * q, 5.0 * q)], .020, cane)
    # tools laid down on the planks
    iron = hl._metal("chiseliron", (.7, .72, .75), .8, .4, shine=.8)
    for x_, y_, a in ((1.95, 3.68, .3), (2.25, 3.74, -.2), (.35, 3.70, 1.2)):
        e = st.empty("chisel", (x_, y_, 1.37))
        e.rotation_euler = (0, 0, a)
        st.tube("chiselshaft", [(-.20, 0, 0), (0, 0, 0), (.16, 0, 0)], .017, iron, e)
        st.box("chiseltip", (.09, .034, .010), (.20, 0, 0), iron, .003, parent=e)
    e = st.empty("mallet", (2.62, 3.70, 1.41))
    e.rotation_euler = (math.pi / 2, 0, .5)
    st.lathe("mallethead", [(0, -.12), (.062, -.12), (.070, 0), (.062, .12), (0, .12)], plank, 28, e)
    st.tube("mallethandle", [(0, 0, 0), (.17, 0, 0), (.36, 0, -.02)], .017, cane, e)
    # chips that break off where the lines are being cut
    src = _rubble()

    def front(t):
        a = max(0, min(ROWS - .001, ROWS * t * fps / T))
        q = a % 1
        x = X0 + (X1 - X0) * (1 - q if int(a) % 2 else q)
        return x, float(wall(np.array([[x]]), np.array([[2.0]]))[0, 0]), ZT - BAND * (int(a) + r.uniform(.1, .9))
    for i in range(110):
        t0 = (i + r.random()) / 110 * T / fps
        x_, y_, z_ = front(t0)
        x_ = max(-.6, min(3.6, x_))
        vx, vy, vz, sp = r.uniform(-.6, .6), r.uniform(-1.5, -.45), r.uniform(.1, 1.3), r.uniform(3, 9)
        o = sc.put(src[i % 4], (x_, y_ + .8, z_), (0, 0, 0), r.uniform(.18, .55))
        o.keyframe_insert("location", frame=int(t0 * fps) - 1)
        land = 1.35 if y_ + vy * .5 > 3.65 else .05
        for g in range(0, 40, 2):
            t = g / fps
            zz = z_ + vz * t - 4.6 * t * t
            o.location = (x_ + vx * t, y_ - .06 + vy * t, max(land, zz))
            o.rotation_euler = (sp * t, sp * .7 * t, i)
            o.keyframe_insert("location", frame=int(t0 * fps) + g)
            o.keyframe_insert("rotation_euler", frame=int(t0 * fps) + g)
            if zz < land:
                break

    def place(i, t):
        life = 1.2
        t0 = -.2 + T / fps * ((i + .5) / 40)
        q = (t - t0) / life
        if not 0 <= q <= 1:
            return 0, 40, -9, .01, 0
        a = max(0, min(ROWS - .001, ROWS * t0 * fps / T))
        w = a % 1
        x = X0 + (X1 - X0) * (1 - w if int(a) % 2 else w)
        return max(-.6, min(3.6, x)) + .1 * q, WY - .22 - .25 * q, ZT - BAND * (int(a) + .5) - .28 * q, .3 + .8 * q, .30 * math.sin(math.pi * q) ** .8
    stones._dirt(ctx, 40, place, .45, ((.30, .17, .10), (.52, .33, .21)), 7)
    big = _rubble(2)
    for i in range(420):                                      # heaps of cut stone at the foot of the wall
        x_, y_ = 1.6 + r.gauss(0, 1.5), 3.7 + r.gauss(0, .60)
        if x_ > -.4 or y_ > 2.8:
            s = r.uniform(.4, 1.7) * (1.8 if r.random() < .08 else 1)
            sc.put(big[i % 4], (x_, y_, fz(x_, y_) + .16 * math.exp(-((y_ - 4.2) / .7) ** 2) * r.random()), (r.uniform(0, 6), r.uniform(0, 6), 0), s)
    for i in range(160):
        x_, y_ = r.uniform(-4.5, 6), r.uniform(-4, 6)
        if math.hypot(x_ + 1.1, y_ + 2.5) > 1:
            sc.put(big[i % 4], (x_, y_, fz(x_, y_) - .015), (r.uniform(-.4, .4), r.uniform(-.4, .4), i), r.uniform(.25, .8))
    for x_, y_, q in ((2.75, 1.7, 1.0), (3.55, 2.35, 1.1), (4.55, 3.2, 1.0)):
        _basket(r, (x_, y_, fz(x_, y_)), q)
    for i, p in enumerate(((-.12, 3.70, 1.345), (3.15, 3.72, 1.345), (1.15, 3.66, 1.345), (1.95, 2.35, .05), (-3.0, 5.4, .05), (.6, 3.70, 4.715), (2.7, 3.70, 4.715))):
        _oil(ctx, (p[0], p[1], p[2] if p[2] > .1 else fz(p[0], p[1])), (52, 52, 44, 26, 60, 60, 60)[i], i)
    hl._glowlamp(ctx, (1.5, 3.1, 3.0), 100, .4, 3, (1, .64, .34), .08)
    st.light("AREA", (-3.4, -4.8, 4.6), (0, 1.5, 1.4), 170, (1, .80, .56), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -4.0, 6.0), (2.0, 4, 2.4), 240, (.50, .66, 1), 3.0).visible_glossy = False
    st.motes(150, ((-1.5, 4.5), (1.5, 5), (.3, 6)), .006, st.glow("dustgold", (1, .78, .48), 1.8), F, (.04, -.05, .12), 5)
    st.camera((-.5, -8.0, 2.3), (.45, 1.7, 2.75), ctx.move, ctx.amount, F, 27, (1.6, 4.4, 2), 7)
    st.grade((.085, .058, .040), 10, 42, .12, .5, 1.05, .22)


def _bank(name, water, slimy=False):
    """Pond side in one skin: grass earth and moss on top, then wet mud with stones below the old water line."""
    m, n, b = st.material(name)
    g = n.add("ShaderNodeNewGeometry")
    pos = g.outputs["Position"]
    z = n.add("ShaderNodeSeparateXYZ", {0: pos}).outputs[2]
    big = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": .8, "Detail": 7}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": 2.4, "Detail": 9, "Roughness": .7}).outputs[0]
    c1, r1, d1 = sc.photo(n, "forest_ground_04", .40)
    c2, r2, d2 = sc.photo(n, "brown_mud_03", .42, .5)
    c3, r3, d3 = sc.photo(n, "river_small_rocks", .55, 1.1)
    c4, r4, d4 = sc.photo(n, "forest_leaves_03", .46, .9)
    c5 = n.add("ShaderNodeHueSaturation", {"Saturation": .7, "Value": .44, "Color": c1}).outputs[0]
    top = sc._mix(n, sc._ramp(n, fine, .46, .58), sc._mul(n, c5, (.62, .86, .30)), sc._mul(n, c4, (.62, .60, .44)))
    top = sc._mix(n, sc._ramp(n, big, .55, .66, 0, .9), top, sc._mul(n, c2, (.62, .54, .42)))
    low = sc._mix(n, sc._ramp(n, fine, .50, .60), sc._mul(n, c2, (.62, .56, .44)), sc._mul(n, c3, (.50, .47, .38)))
    k = sc._ramp(n, n.math("ADD", z, n.math("MULTIPLY", fine, .22)), -.08, .10)
    wet = sc._ramp(n, n.math("ADD", z, n.math("MULTIPLY", fine, .20)), water + .02, water + .26, 1, 0)
    low = sc._mix(n, n.math("MULTIPLY", wet, .55), low, sc._mix(n, sc._ramp(n, fine, .44, .60), (.012, .010, .007, 1), (.016, .028, .008, 1)))
    n.link(sc._mix(n, k, low, top), b.inputs["Base Color"])
    n.link(sc._mix(n, wet, sc._mix(n, k, r2, r1), (.17, .17, .17, 1)), b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": sc._mix(n, k, sc._mix(n, sc._ramp(n, fine, .50, .60), d2, d3), d1), "Strength": .95, "Distance": .09}).outputs[0], b.inputs["Normal"])
    return m


def _bamboo(r, name="bamboo"):
    """One clump of bamboo, about 6 tall: jointed stems and hanging leaves in one mesh each. Hidden; copy it."""
    leaf = bpy.data.materials.get("bambooleaf")
    if not leaf:
        leaf, n, b = st.material("bambooleaf")
        v = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeNewGeometry").outputs["Position"], "Scale": 3.2, "Detail": 6, "Roughness": .8}).outputs[0]
        c = n.ramp(v, [(.32, (.020, .042, .010)), (.55, (.075, .120, .026)), (.72, (.190, .190, .060))])
        n.link(c, b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .45
        t = n.add("ShaderNodeBsdfTranslucent", {0: c})
        n.link(n.add("ShaderNodeMixShader", {0: .35, 1: b.outputs[0], 2: t.outputs[0]}).outputs[0], leaf.node_tree.nodes["Material Output"].inputs["Surface"])
    culm = bpy.data.materials.get("bambooculm")
    if not culm:
        culm, n, b = st.material("bambooculm")
        z = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Object"]}).outputs[2]
        j = sc._ramp(n, n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("MULTIPLY", z, 3.0)), .5)), .455, .49)
        v = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeNewGeometry").outputs["Position"], "Scale": 2.5, "Detail": 7}).outputs[0]
        c = n.ramp(v, [(.35, (.050, .080, .022)), (.60, (.170, .200, .070)), (.75, (.300, .250, .110))])
        n.link(sc._mix(n, n.math("MULTIPLY", j, .7), c, (.42, .40, .30, 1)), b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .4
    v, f, cv, cf = [], [], [], []
    for i in range(13):
        x, y, H, a, b = r.gauss(0, .42), r.gauss(0, .42), r.uniform(4.2, 6.8), r.uniform(0, TAU), r.uniform(.5, 1.7)
        P = lambda u: (x + b * u ** 2.6 * math.cos(a), y + b * u ** 2.6 * math.sin(a), H * u - .5 * b * u ** 5)
        for j in range(15):
            p, w = P(j / 14), .036 * (1 - .75 * j / 14)
            cv += [(p[0] + w * math.cos(TAU * q / 7), p[1] + w * math.sin(TAU * q / 7), p[2]) for q in range(7)]
            if j:
                n = len(cv) - 14
                cf += [(n + q, n + (q + 1) % 7, n + 7 + (q + 1) % 7, n + 7 + q) for q in range(7)]
        for _ in range(64):                                   # twigs, each with a fan of thin drooping leaves
            u = r.uniform(.25, 1) ** .8
            p, t = P(u), r.uniform(0, TAU)
            s = r.uniform(.25, .75) * (1.2 - u * .5)
            e = (p[0] + s * math.cos(t), p[1] + s * math.sin(t), p[2] + r.uniform(-.05, .25) * s)
            n = len(cv)
            cv += [(p[0], p[1], p[2] - .006), (p[0], p[1], p[2] + .006), (e[0], e[1], e[2] + .002), (e[0], e[1], e[2] - .002)]
            cf.append((n, n + 1, n + 2, n + 3))
            for _ in range(11):
                g = r.uniform(.3, 1)
                q = tuple(a_ + (b_ - a_) * g for a_, b_ in zip(p, e))
                t2, L, w, d = t + r.gauss(0, .8), r.uniform(.13, .26), r.uniform(.008, .015), r.uniform(.3, 1.3)
                dx, dy = math.cos(t2), math.sin(t2)
                n = len(v)
                v += [q, (q[0] + dx * L * .4 - dy * w, q[1] + dy * L * .4 + dx * w, q[2] - d * L * .25), (q[0] + dx * L, q[1] + dy * L, q[2] - d * L), (q[0] + dx * L * .4 + dy * w, q[1] + dy * L * .4 - dx * w, q[2] - d * L * .25)]
                f.append((n, n + 1, n + 2, n + 3))
    return [dr.hide(st.mesh_obj(name + "leaf", v, f, leaf, False)), dr.hide(st.mesh_obj(name + "culm", cv, cf, culm))]


def _lime():
    """Whitewash stained by a hundred rainy seasons."""
    m = bpy.data.materials.get("limewash")
    if m:
        return m
    m, n, b = st.material("limewash")
    pos = n.add("ShaderNodeTexCoord").outputs["Object"]
    c, r, d = sc.photo(n, "worn_plaster_wall", .45, 0, pos)
    c = n.add("ShaderNodeHueSaturation", {"Saturation": .30, "Value": 1.75, "Color": c}).outputs[0]
    run = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": pos, "Scale": (3.2, 3.2, .35)}).outputs[0], "Scale": 1.0, "Detail": 8, "Roughness": .66}).outputs[0]
    z = n.add("ShaderNodeSeparateXYZ", {0: pos}).outputs[2]
    foot = sc._ramp(n, n.math("ADD", z, n.math("MULTIPLY", run, 1.2)), -.6, .5, .8, 0)
    n.link(sc._mix(n, n.math("MAXIMUM", foot, n.math("MULTIPLY", sc._ramp(n, run, .50, .68), .65)), c, sc._mul(n, c, (.34, .35, .31))), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .92
    n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": .7, "Distance": .03}).outputs[0], b.inputs["Normal"])
    return m


def _tile():
    m = bpy.data.materials.get("greytile")
    if m:
        return m
    m, n, b = st.material("greytile")
    c, r, d = sc.photo(n, "dark_rock", .8, 0)
    moss = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeNewGeometry").outputs["Position"], "Scale": 1.7, "Detail": 8, "Roughness": .7}).outputs[0]
    c = n.add("ShaderNodeHueSaturation", {"Saturation": .25, "Value": .75, "Color": c}).outputs[0]
    n.link(sc._mix(n, sc._ramp(n, moss, .52, .64, 0, .6), c, (.045, .055, .020, 1)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .85
    n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": .8, "Distance": .03}).outputs[0], b.inputs["Normal"])
    return m


def _whitehouse(loc, yaw, w=3.6, d=3.0, H=2.5, k=1.0, seed=1):
    """A village house of the lower Yangtze: whitewashed walls stained by rain, grey tile roof, stepped gables, dark timber door."""
    r = random.Random(seed)
    e = st.empty("whitehouse", loc)
    e.rotation_euler, e.scale = (0, 0, yaw), (k,) * 3
    lime, tile, wood = _lime(), _tile(), _wood("doorwood", (.52, .34, .26), .55, 1.3)
    st.box("walls", (w, d, H + 1), (0, 0, H / 2 - .5), lime, .02, parent=e)
    for s in (-1, 1):
        for i, (dy, h) in enumerate(((d * .5 + .12, H + .42), (d * .34, H + .86), (d * .17, H + 1.30))):
            st.box("gable", (.20, dy * 2, h + .5), (s * w / 2, 0, h / 2 - .25), lime, .015, parent=e)
            for q in (-1, 1):
                st.box("coping", (.40, .36, .09), (s * w / 2, q * (dy - .12), h + .04), tile, .02, parent=e)
        st.box("copingtop", (.40, d * .36, .09), (s * w / 2, 0, H + 1.35), tile, .02, parent=e)
    sl = math.atan2(1.0, d / 2 + .3)
    L = math.hypot(1.0, d / 2 + .3)
    for q in (-1, 1):
        st.box("roof", (w - .1, L, .08), (0, q * (d / 2 + .3) / 2, H + .52), tile, .01, (-q * sl, 0, 0), e)
        n = int((w - .3) / .17)
        for i in range(n):
            x = -w / 2 + .2 + (w - .4) * i / (n - 1)
            st.tube("tilerow", [(x, 0, H + 1.10), (x, q * (d / 2 + .3) / 2, H + .60), (x, q * (d / 2 + .34), H + .08)], .045, tile, e)
    st.tube("ridge", [(-w / 2, 0, H + 1.13), (0, 0, H + 1.13), (w / 2, 0, H + 1.13)], .075, tile, e)
    st.box("doorframe", (1.05, .08, 1.95), (0, -d / 2 - .02, .97), wood, .015, parent=e)
    for s in (-1, 1):
        st.box("doorleaf", (.44, .06, 1.75), (s * .23, -d / 2 - .06, .90), _wood("oldred", (.62, .24, .17), .60, 1.3), .012, parent=e)
        st.box("window", (.62, .06, .62), (s * w * .33, -d / 2 - .01, 1.45), _get("darkpane", (.010, .013, .016), (.035, .042, .050), (.08, .2), 3, .05), .01, parent=e)
        for i in range(4):
            st.box("lattice", (.022, .05, .62), (s * w * .33 - .24 + .16 * i, -d / 2 - .04, 1.45), wood, 0, parent=e)
        st.box("latticebar", (.66, .05, .03), (s * w * .33, -d / 2 - .045, 1.45), wood, 0, parent=e)
        st.box("eyebrow", (.86, .22, .05), (s * w * .33, -d / 2 - .10, 1.87), tile, .01, (.25, 0, 0), e)
    return e


def ly_pond(ctx, door=False):
    """A misty morning in 1992: a village pond among bamboo and old whitewashed houses. A rattling pump, a fat hose gushing, and the water going down."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(17)
    sc.mood("mist", (1, 5, 0))
    PX, PY, RX, RY, YW = 1.55, 3.9, 2.55, 2.45, 5.55
    D, WL, WE = (3.3, -1.05, -1.95) if door else (3.3, -.40, -.72)

    def h(x, y):
        a = math.hypot((x - PX) / RX, (y - PY) / RY)
        a += .09 * st.fbm(x, y, 1.1, 5, 9)
        pit = -D * st.smooth((1.10 - a) / .34)
        land = (.10 * st.fbm(x, y, 1.6, 6, 5) + .12 * _bump(a, 0, 1.24, 0, .13)) * (1 - _bump(x, y, -1.1, -2.5, 1.4))
        far = 6.5 * st.smooth((y - 17) / 24) + 1.1 * st.fbm(x, y, 7, 5, 3) * st.smooth((y - 15) / 12)
        return land + pit + far + .05 * st.fbm(x, y, .45, 4, 3) * st.smooth((1.2 - a) / .2)
    ring = lambda x, y: math.hypot((x - PX) / RX, (y - PY) / RY)
    st.terrain("village", 56, 760, h, _bank("pondbank", -.35), (0, 20))
    water = sc.water(ctx, WL, lambda x, y: h(x, y) if y < YW - .1 else WL - 2, 7.2, (PX, PY), (.03, .05), (), (.020, .028, .013), .10, 150)
    for f, z in ((0, 0), (F, WE - WL)):                       # going down while you watch
        water.location.z = z
        water.keyframe_insert("location", index=2, frame=f)
    for c in water.animation_data.action.fcurves:
        for q in c.keyframe_points:
            q.interpolation = "LINEAR"
    DX, DW, DT = 1.75, .80, -.40
    x, z = np.meshgrid(np.linspace(PX - 2.7, PX + 2.7, 520), np.linspace(-D, .10, 330))
    y = YW + .13 * de._waves(x, z, 4) - .10 * np.abs(x - DX) - _step(z)
    inn = np.minimum(DW - np.abs(x - DX) + .02 * np.sin(z * 9), DT - z + .02 * np.sin(x * 11)) if door else -np.ones_like(x)
    y = y + 2.4 * np.clip(inn / .05, 0, 1)
    rk = _chiselled("wetcut", (1.0, .80, .62), .72, -.75)
    _cut("rockface", np.stack([x, y, z], -1), np.stack([x, z], -1), rk)
    if door:
        for i in range(9):                                    # steps going down into the dark
            y0, z0 = YW + .15 + .26 * i, -1.55 - .16 * i
            a = np.array([[[DX - DW, y0, z0 - .3], [DX + DW, y0, z0 - .3]], [[DX - DW, y0, z0], [DX + DW, y0, z0]], [[DX - DW, y0 + .26, z0], [DX + DW, y0 + .26, z0]]], float)
            _cut("doorstep", a, a[..., [0, 2]], rk)
        st.box("darkness", (2 * DW + .3, .05, 2.6), (DX, YW + .60, -1.55), st.glow("darkness", (0, 0, 0), 0), 0)
        jamb = sc.rockskin("jambstone", "rock_face_03", .5, .55, (1, .80, .62), -.9)
        for s in (-1, 1):
            st.box("jamb", (.18, .34, DT + 2.2), (DX + s * (DW + .07), YW - .02, (DT - 2.2) / 2), jamb, .03, (0, s * .012, 0))
        st.box("lintel", (2 * DW + .58, .42, .28), (DX, YW - .05, DT + .10), jamb, .035, (0, .012, 0))
        weed = _get("waterweed", (.012, .026, .006), (.050, .075, .018), (.2, .4), 4, .4)
        for i in range(120):                                  # slimy weed hanging where the water used to be
            x0, L = PX + r.uniform(-2.2, 2.2), r.uniform(.12, .55)
            z0 = DT + .04 if abs(x0 - DX) < DW else r.uniform(-.8, -.10)
            st.tube("weed", [(x0, YW - .27, z0), (x0 + r.uniform(-.04, .04), YW - .29, z0 - L / 2), (x0 + r.uniform(-.06, .06), YW - .27, z0 - L)], r.uniform(.005, .010), weed, None, lambda u: 1.2 - .9 * u)
        q = st.light("AREA", (1.2, 3.2, .9), (DX, YW, -1.2), 45, (1, .95, .88), 1.0)
        q.visible_camera = q.visible_glossy = False
    rocks = sc.rocks(None)
    for i in range(90):                                       # stones round the bank
        a = TAU * i / 90 + r.uniform(-.03, .03)
        q = r.uniform(1.08, 1.20)
        x, y = PX + RX * q * math.cos(a), PY + RY * q * math.sin(a)
        sc.put(rocks[6 + i % 7 if i % 6 else i % 6], (x, y, h(x, y) - .03), (r.uniform(-.2, .2), r.uniform(-.2, .2), r.uniform(0, 6)), r.uniform(.16, .34))
    for x, y, k, i in ((-3.4, .6, .55, 0), (4.9, 3.2, .6, 3), (-3.0, 4.2, .5, 4), (4.6, -1.2, .4, 5)):
        sc.put(rocks[i], (x, y, h(x, y) - .06), (0, 0, i), k)
    clear = lambda x, y: math.hypot(x + 1.1, y + 2.5) > .85 and math.hypot(x - 3.05, y - .75) > .75
    fern, grass = sc.green()
    P = lambda r, X, Y, lo: (lambda x, y: (x, y) if ring(x, y) > lo and clear(x, y) else None)(r.uniform(*X), r.uniform(*Y))
    sc.scatter(r, grass, 3600, lambda r: P(r, (-6, 7), (-4.6, 10), 1.16), h, (.7, 1.6))
    sc.scatter(r, grass, 260, lambda r: (lambda a, q: (PX + RX * q * math.cos(a), PY + RY * q * math.sin(a)))(r.uniform(-.3, 3.5), r.uniform(1.10, 1.35)), h, (1.0, 1.9))
    sc.scatter(r, fern, 70, lambda r: P(r, (-6, 7), (1, 12), 1.30), h, (.4, .9), .02, .2)
    sc.scatter(r, rocks[6:], 90, lambda r: P(r, (-5, 6), (-4.5, 3), 1.2), h, (.02, .07), .02, .3)
    bam = [_bamboo(r, "bam%d" % i) for i in range(3)]
    for i, (x, y, k) in enumerate(((5.0, 7.6, .95), (6.3, 8.8, 1.1), (4.3, 9.6, 1.0), (-5.0, 8.6, 1.0), (-6.4, 7.2, .9), (7.4, 11.0, 1.2), (.6, 13.6, 1.0), (2.4, 14.4, 1.1), (-7.4, 11.5, 1.2), (5.2, 13.6, 1.2), (-1.2, 16.5, 1.2), (8.6, 14.5, 1.3), (-5.0, 17.5, 1.3), (3.6, 18.5, 1.3), (-9, 16, 1.3), (7.0, 19, 1.4), (-4.4, 6.4, .75), (5.9, 6.2, .8), (-3.0, 21, 1.4), (11, 19, 1.4), (-7.5, 21, 1.4), (1.0, 11.0, .7))):
        a = r.uniform(0, 6)
        for o in bam[i % 3]:
            dr.swing(dr.copy(o, (x, y, h(x, y) - .1), (0, 0, a), k), ctx, .018, .5, i, 1, 5)
    sc.woods(r, 110, (-24, 26), (21, 44), h, lambda x, y, z: True, (.5, .9), 12)
    for x, y, a, w, H, s in ((-3.6, 12.2, .22, 3.8, 2.5, 1), (2.9, 11.2, -.18, 3.4, 2.4, 2), (.0, 17.5, .05, 4.2, 2.8, 3)):
        _whitehouse((x, y, h(x, y)), a, w, 3.0, H, 1.0, s)
    # the pump
    X, Y = 3.05, .75
    e = st.empty("pump", (X, Y, h(X, Y) + .10))
    e.rotation_euler = (0, 0, .35)
    names = ["portable_generator", "portable_generator_toggle", "portable_generator_switch", "portable_generator_dial"]
    for q in sc.load("portable_generator", names):
        sc.put(q, (0, 0, .03), (0, 0, 0), 1.25).parent = e
    old = _wood("skid", (.72, .58, .45), .6)
    for s in (-1, 1):
        st.box("skidbeam", (1.35, .11, .09), (X - s * .10, Y + s * .26, h(X, Y) + .06), old, .012, (0, 0, .35))
    for f in range(0, F + 2, 2):
        e.location.z = h(X, Y) + .10 + .006 * math.sin(f * 2.1)
        e.keyframe_insert("location", index=2, frame=f)
    hose, steel = hl._metal("oldhose", (.30, .40, .58), .62, .6, shine=0), hl._metal("couplingsteel", (.9, .9, .92), 1.0, .3, shine=.8)
    ex, ey, hz = X - .56, Y - .22, h(X, Y)
    v = st.lathe("volute", [(0, .10), (.09, .10), (.20, .06), (.21, -.06), (.09, -.10), (0, -.10)], steel, 40)
    v.location, v.rotation_euler = (ex + .02, ey + .02, hz + .34), (math.pi / 2, 0, .35)
    st.tube("suction", [(ex, ey + .1, hz + .36), (ex - .15, ey + .75, .55), (ex - .25, ey + 1.25, .15), (ex - .3, ey + 1.7, -.5), (ex - .35, ey + 2.0, -1.3), (ex - .35, ey + 2.1, -2.4)], .075, hose)
    st.tube("discharge", [(ex, ey - .02, hz + .50), (ex - .3, ey - .15, .72), (ex - .8, ey - .3, .30), (ex - 1.25, ey - .48, .14), (ex - 1.62, ey - .72, .26)], .085, hose)
    mx, my = ex - 1.66, ey - .75
    st.tube("nozzle", [(mx + .10, my + .06, .245), (mx + .03, my + .02, .265), (mx - .02, my - .01, .275)], .098, steel)
    jet = [(mx - .55 * t, my - .28 * t, .27 + .20 * t - 1.0 * t * t) for t in [i / 9 * .72 for i in range(10)]]
    wm = fa._watermat(ctx, "gush", 3.2, 1.3, (.70, .74, .70), (.26, .25, .17), (10, .5), .02)
    fa._sheet(jet, [.09 + .10 * i / 9 for i in range(10)], wm, 3, .10, (.45, -.9, 0))
    st.tube("jetcore", jet, .055, dr.glass("waterdrop", (.80, .88, .86), 1.2), None, lambda u: 1 + .7 * u)
    sc.mist(ctx, (jet[-1][0], jet[-1][1], .0), .25, .30, 5, .30)
    drop = dr.glass("waterdrop", (.80, .88, .86), 1.2)
    for i in range(46):                                       # splashes where it lands
        o = dr.ball("splash", r.uniform(.006, .014), drop, (0, 0, -1), None, 1.3, 8)
        vx, vy, vz, ph, sp = r.gauss(-.3, .5), r.gauss(-.2, .5), r.uniform(.8, 1.9), r.random(), r.uniform(1.6, 2.4)
        for f in range(0, F + 2, 2):
            t = ((f / fps * sp + ph) % 1) / sp
            o.location = (jet[-1][0] + vx * t, jet[-1][1] + vy * t, .04 + vz * t - 4.9 * t * t)
            o.keyframe_insert("location", frame=f)
    pool = sc.rockskin("puddle", "brown_mud_03", .5, .35, (.55, .47, .34), 9)
    st.mesh_obj("runoff", [(jet[-1][0] + (.62 + .10 * math.sin(q * 1.7)) * math.cos(TAU * q / 40), jet[-1][1] + (.36 + .07 * math.sin(q * 2.3)) * math.sin(TAU * q / 40), h(jet[-1][0], jet[-1][1]) + .035) for q in range(40)], [tuple(range(40))], pool, False)
    sc.steam(ctx, (X + .42, Y + .12, hz + .62), 4, .5, 1.3, .20, 3, .25, (.42, .43, .45))
    st.light("AREA", (-3.6, -5.2, 5), (0, 0, 1), 120, (1, .96, .90), 3).visible_glossy = False
    if not door:
        st.camera((-.5, -8.0, 3.7), (.55, 1.9, 1.95), ctx.move, ctx.amount, F, 28, (1.6, 3, .5), 7)
    sc.finish("mist", .8, .15)


def ly_door(ctx):
    """The pond almost empty after 17 days: the water sinks past a square, man-made doorway in the rock wall, weed hanging, black inside, with steps going down."""
    ly_pond(ctx, True)
    st.camera((-.5, -6.6, 6.6), (.75, 2.9, .15), ctx.move, ctx.amount, ctx.frames, 30, (1.7, 5, -.8), 7)


def _section():
    """The hill sliced open: beds of red stone tilting a little, darker earth and roots just under the grass."""
    m, n, b = st.material("redrock")
    pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
    c1, r1, d1 = sc.photo(n, "cliff_side", .30, .0)
    c2, r2, d2 = sc.photo(n, "rock_face_03", .34, .6)
    band = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": pos, "Scale": (.10, .10, 1.5), "Rotation": (0, .10, 0)}).outputs[0], "Scale": 1.0, "Detail": 8, "Roughness": .62}).outputs[0]
    f = sc._ramp(n, band, .42, .58)
    c = sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .55, "Value": .62, "Color": sc._mix(n, f, c1, c2)}).outputs[0], (1.0, .70, .53))
    c = sc._mix(n, sc._ramp(n, band, .50, .66, 0, .65), c, sc._mul(n, c, (.50, .44, .42)))
    s = n.add("ShaderNodeSeparateXYZ", {0: pos}).outputs
    top = n.math("ADD", 6.0, n.math("MULTIPLY", n.math("SINE", n.math("ADD", n.math("MULTIPLY", s[0], .62), .6)), .30))
    fine = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": 2.2, "Detail": 8, "Roughness": .7}).outputs[0]
    soil = sc._ramp(n, n.math("ADD", n.math("SUBTRACT", top, s[2]), n.math("MULTIPLY", n.math("SUBTRACT", fine, .5), .7)), .22, .50, 1, 0)
    c = sc._mix(n, soil, c, sc._mul(n, sc.photo(n, "forest_ground_04", .8)[0], (.60, .45, .32)))
    n.link(c, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .92
    n.link(n.add("ShaderNodeBump", {"Height": sc._mix(n, f, d1, d2), "Strength": 1.0, "Distance": .10}).outputs[0], b.inputs["Normal"])
    return m


def ly_hill(ctx):
    """The hill cut open: giant caves side by side, each with its own shaft and its own pillars, thin walls between them and not one door from cave to cave. Tiny lamps burn on the floors, and baskets of rock go up the shafts."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(24)
    sc.mood("gold", (1, 4, 3), (-9.0, -3.2, 5.4))
    CUT, TOP, DEEP = 2.0, 6.0, 1.9
    top = lambda x: TOP + .30 * np.sin(x * .62 + .6) + .07 * np.sin(x * 2.1)
    caves = [(-4.7, .55, 2.2, 4.4, -1), (-2.05, .75, 2.5, 4.5, 1), (1.05, .35, 2.95, 5.0, -1), (4.15, .65, 2.6, 4.6, 1), (7.05, .5, 2.3, 4.6, -1)]
    x, z = np.meshgrid(np.linspace(-6.4, 8.6, 1100), np.linspace(0, 1, 620))
    z = -.4 + z * (top(x) + .4)
    s = np.full_like(x, -9.0)
    for cx, z0, w, H, sd in caves:                            # trapezoid room, roof falling away from its shaft
        q = np.clip((z - z0) / H, 0, 1)
        half = w / 2 * (1 - .16 * q)
        roofz = z0 + H * (.84 + .16 * sd * (x - cx) / (w / 2))
        s = np.maximum(s, np.minimum(np.minimum(half - np.abs(x - cx), z - z0), roofz - z))
        sx = cx + sd * w * .30
        s = np.maximum(s, np.minimum(.20 - np.abs(x - sx), z - z0 - H * .7))
    s = s + .010 * de._waves(x, z, 8, 22, 3, 30)
    y = CUT + .16 * de._waves(x * .8, z * 1.7, 3, 26, .8, 22) + DEEP * np.clip(s / .022, 0, 1)
    rock = _section()
    de._grid("hillcut", np.stack([x, y, z], -1), None, rock)
    fine = _chiselled("smallcut", (1.0, .72, .54), .8)
    for cx, z0, w, H, sd in caves:                            # combed back walls and pillars
        a, b = np.meshgrid(np.linspace(-.5, .5, 90), np.linspace(0, 1, 120))
        X, Z = cx + a * w * (1 - .16 * b), z0 + b * H * (.84 + .16 * sd * a * 2)
        _cut("smallback", np.stack([X, np.full_like(X, CUT + DEEP - .06), Z], -1), np.stack([X * 3.2, Z * 3.2], -1), fine)
        for px in ((-.20,), (-.24, .22))[w > 2]:
            t = np.linspace(0, TAU, 30)[None]
            zz = np.linspace(0, 1, 30)[:, None]
            hh = H * (.84 + .16 * sd * px * 2) + .05
            k = 1 + .7 * np.clip((zz - .8) / .2, 0, 1) ** 2
            PXX = cx + px * w + .10 * k * np.cos(t)
            _cut("smallpier", np.stack([PXX, CUT + 1.05 + .17 * k * np.sin(t), (z0 + zz * hh) * np.ones_like(t)], -1), np.stack([t * .45 * np.ones_like(zz), zz * hh * 3.2 * np.ones_like(t)], -1), fine)
    st.terrain("ledge", 26, 260, lambda x, y: (.05 * st.fbm(x, y, 1.2, 6, 3)) * (1 - _bump(x, y, -1.1, -2.5, 1.4)) if y < CUT + .3 else -.6, _mud("ledgeearth", None, .95, (1.0, .72, .54)), (0, -7))
    T = lambda x: float(top(x))
    shafts = [(cx + sd * w * .30, z0 + H * .8, z0, H, sd, cx, w) for cx, z0, w, H, sd in caves]
    st.terrain("hilltop", 46, 300, lambda x, y: T(x) + (.10 * st.fbm(x, y, 1.6, 5, 4) * min(1, max(0, y - CUT) * 1.5) + 1.9 * st.smooth((y - 5) / 14) if y > CUT - .1 else -.02), _bank("hillgrass", -9), (0, CUT + 23 - .12))
    H0 = lambda x, y: T(x) + 1.9 * st.smooth((y - 5) / 14)
    fern, grass = sc.green()
    sc.scatter(r, grass, 900, lambda r: (r.uniform(-6.6, 8.8), CUT + .05 + 2.6 * r.random() ** 1.6), H0, (.25, .62), .03)
    sc.scatter(r, fern, 60, lambda r: (r.uniform(-6.6, 8.8), CUT + .2 + 2.6 * r.random()), H0, (.14, .30), .02, .2)
    far = sc.firs()[1]
    for i in range(120):
        x, y = r.uniform(-11, 13), r.uniform(4.0, 17)
        sc.put(far[i % 3], (x, y, H0(x, y) - .05), (0, 0, r.uniform(0, 6.3)), r.uniform(.10, .19))
    bam = [_bamboo(r, "bam%d" % i) for i in range(2)]
    for i in range(26):
        x, y = r.uniform(-8, 10), r.uniform(3.0, 6)
        for o in bam[i % 2]:
            dr.swing(dr.copy(o, (x, y, H0(x, y) - .05), (0, 0, i), r.uniform(.18, .30)), ctx, .02, .6, i, 1, 5)
    src = _rubble(2)
    for i in range(260):                                      # broken stone at the foot of the cut
        x, y = r.uniform(-6, 8.5), CUT - .12 - abs(r.gauss(0, .55))
        if math.hypot(x + 1.1, y + 2.5) > 1:
            sc.put(src[i % 4], (x, y, .0), (r.uniform(-.5, .5), r.uniform(-.5, .5), i), r.uniform(.3, 1.5))
    lampglow = st.glow("roomlamp", (1, .62, .24), 11)
    cane = _wood("cane", (1.15, .92, .55), 1.1, 1.6)
    for i, (sx, _, z0, H, sd, cx, w) in enumerate(shafts):
        a0, a1 = (cx - sd * w * .40, z0 + .02), (sx, T(sx) - .02)
        knee = (cx + sd * w * .22, z0 + H * .55)
        P = lambda u, a0=a0, a1=a1, kn=knee: (a0[0] + (kn[0] - a0[0]) * u * 2, a0[1] + (kn[1] - a0[1]) * u * 2) if u < .5 else (kn[0] + (a1[0] - kn[0]) * (u - .5) * 2, kn[1] + (a1[1] - kn[1]) * (u - .5) * 2)
        for j in range(44):                                   # the long stair
            p = P(j / 43)
            st.box("tread", (.075, .34, .05), (p[0], CUT + .55, p[1]), rock, .008)
        for j in range(3):                                    # baskets of rock going up on ropes
            b = _basket(r, (sx, CUT + .45, 0), .30)
            u0 = (j + .4 * i) / 3
            for f in range(0, F + 3, 3):
                u = (u0 + .06 * f / fps) % 1
                b.location = (sx + .012 * math.sin(f * .12 + j), CUT + .45, z0 + .1 + (T(sx) + .35 - z0) * u)
                b.scale = (.30 * max(.001, min(1, u / .04, (1 - u) / .04)),) * 3
                b.keyframe_insert("location", frame=f)
                b.keyframe_insert("scale", frame=f)
        st.tube("rope", [(sx, CUT + .45, z0 + .05), (sx, CUT + .45, z0 + H * .5), (sx, CUT + .45, T(sx) + .60)], .007, cane)
        for j in range(26):                                   # heaps waiting on the floor
            x0 = cx + w * r.choice((-.30, .16)) + r.gauss(0, .09)
            sc.put(src[j % 4], (x0, CUT + 1.0 + r.gauss(0, .12), z0 + .02 + .05 * r.random()), (j, j, 0), r.uniform(.3, .8))
        for j, (lx, lz) in enumerate(((-.36, .03), (.36, .03), (.05, .03))):
            p = (cx + lx * w, CUT + 1.0 + .3 * j, z0 + lz + .05)
            dr.ball("lamp", .035, lampglow, p, None, 1.5, 10)
        q = st.light("POINT", (cx, CUT + .9, z0 + H * .35), (0, 0, 0), 85, (1, .70, .40), .25)
        q.visible_camera = q.visible_glossy = False
        q = st.light("POINT", (cx + sd * .2 * w, CUT + 1.0, z0 + H * .72), (0, 0, 0), 42, (1, .70, .40), .2)
        q.visible_camera = q.visible_glossy = False
        for s_ in (-1, 1):                                    # a little hoist over each shaft
            st.tube("hoistleg", [(sx + s_ * .26, CUT + .5, T(sx)), (sx + s_ * .13, CUT + .5, T(sx) + .32), (sx, CUT + .5, T(sx) + .62)], .018, cane)
    st.light("AREA", (-3.6, -5.0, 5.2), (0, .5, 1.6), 230, (1, .84, .66), 3.0).visible_glossy = False
    st.light("AREA", (5, -5.0, 6), (1.5, 2, 3), 260, (.60, .74, 1), 3.4).visible_glossy = False
    st.camera((-.5, -8.4, 3.2), (.55, 1.9, 3.65), ctx.move, ctx.amount, F, 27, (1.2, 2.2, 3), 8)
    sc.finish("gold", .35, -.35)


def _glaze():
    """Thin olive glaze, crackled, worn off in patches down to the clay."""
    m, n, b = st.material("oldglaze")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    big = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 2.6, "Detail": 9, "Roughness": .70}).outputs[0]
    run = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (7, 7, .9)}).outputs[0], "Scale": 1.0, "Detail": 6}).outputs[0]
    c, r, d = sc.photo(n, "brown_mud_03", 1.6, 0, co)
    clay = sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .7, "Value": 2.6, "Color": c}).outputs[0], (1, .66, .46))
    green = n.ramp(run, [(.35, (.095, .085, .030)), (.55, (.250, .215, .085)), (.72, (.400, .335, .160))])
    crack = n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 26}, feature="DISTANCE_TO_EDGE").outputs[0]
    k = sc._ramp(n, big, .44, .50, 1, 0)
    q = sc._mix(n, sc._ramp(n, crack, 0, .035, .45, 0), green, (.02, .015, .008, 1))
    q = sc._mix(n, k, clay, q)
    mud = sc._ramp(n, n.math("ADD", n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Position"]}).outputs[2], n.math("MULTIPLY", big, .30)), -.05, .12, 1, 0)
    n.link(sc._mix(n, mud, q, sc._mul(n, c, (.9, .72, .56))), b.inputs["Base Color"])
    n.link(sc._mix(n, n.math("MAXIMUM", mud, n.math("SUBTRACT", 1.0, k)), (.20, .20, .20, 1), (.85, .85, .85, 1)), b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", n.math("MULTIPLY", k, .4), n.math("MULTIPLY", d, .6)), "Strength": .7, "Distance": .014}).outputs[0], b.inputs["Normal"])
    return m


def _paper():
    m, n, b = st.material("notepaper")
    v = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeNewGeometry").outputs["Position"], "Scale": 1.8, "Detail": 9, "Roughness": .66}).outputs[0]
    n.link(n.ramp(v, [(.34, (.42, .33, .20)), (.52, (.68, .61, .47)), (.70, (.80, .75, .63))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .9
    n.link(n.add("ShaderNodeBump", {"Height": v, "Strength": .5, "Distance": .02}).outputs[0], b.inputs["Normal"])
    return m


def ly_pots(ctx):
    """A lamp-lit dig on the cave floor: glazed clay pots two thousand years old half sunk in river mud, brush and trowel beside them, and a board with the guesses pinned up: quarry, tomb, army camp."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(23)
    st.world_color((.018, .016, .018), .5)
    x, k = np.meshgrid(np.linspace(-6, 7.5, 460), np.linspace(0, 1, 520))
    z = -.3 + 9.5 * k
    _cut("backwall", np.stack([x, 6.8 - .9 * k + .08 * de._waves(x, z, 3) - _step(z), z], -1), np.stack([x, z], -1))
    _pier(-2.5, 4.9, 9.5, .60, 1.5, -.2)
    _pier(5.0, 4.6, 9.5, .60, 1.5, .3)
    PXX, PYY = 1.7, 1.75                                      # the dug square
    sq = lambda x, y: st.smooth((1.62 - max(abs(x - PXX), abs(y - PYY) * 1.12)) / .10)
    silt = _mud("silt", None, 1.0)
    fz = lambda x, y: (.07 * st.fbm(x, y, 1.4, 6, 4)) * (1 - _bump(x, y, -1.1, -2.5, 1.5)) - .30 * sq(x, y) + .03 * st.fbm(x, y, .5, 4, 7) * sq(x, y)
    st.terrain("siltfloor", 18, 420, fz, silt, (.6, 1.5))
    peg, line = _wood("pegwood", (1, .78, .55), .9), _get("whitecord", (.56, .55, .50), (.82, .81, .76), (.7, .9), 8, .3)
    C = [(PXX - 1.75, PYY - 1.6), (PXX + 1.75, PYY - 1.6), (PXX + 1.75, PYY + 1.6), (PXX - 1.75, PYY + 1.6)]
    for i, (a, b) in enumerate(C):
        st.tube("peg", [(a, b, -.1), (a, b, .15), (a, b, .36)], .024, peg)
        c, d = C[(i + 1) % 4]
        st.tube("cord", [(a, b, .27), ((a + c) / 2, (b + d) / 2, .25), (c, d, .27)], .007, line)
    # glazed pots, some whole, some broken
    glaze = _glaze()
    clay = nz._clay("potclay", (1.0, .60, .40), 1.0, "brown_mud_03", 1.6)
    P = [(0, 0), (.20, 0), (.27, .06), (.40, .26), (.47, .50), (.45, .66), (.34, .80), (.19, .88), (.155, .94), (.165, 1.04), (.215, 1.08), (.185, 1.09), (.13, 1.02), (.13, .92), (0, .80)]
    for i, (x, y, s, tx, ty, dz) in enumerate(((2.05, 1.95, 1.02, .20, .16, -.10), (1.05, 2.45, .78, -.38, .30, -.14), (2.85, 2.45, .82, .55, -.42, -.16), (1.35, 1.10, .55, 1.15, .5, .05), (2.75, .95, .48, .1, .35, -.08))):
        o = st.lathe("oldpot", [(a * s, b * s) for a, b in P], glaze if i != 3 else clay, 60)
        o.location, o.rotation_euler = (x, y, -.30 + dz * s), (tx, ty, r.uniform(0, 6))
        for zz in (.60, .69):
            st.lathe("ring", [(np.interp(zz, [.5, .66, .8], [.47, .45, .34]) * s + .004 + .012 * s * q, zz * s + (.012 * s if q else 0) * j) for q, j in ((0, -1), (1, 0), (0, 1))], clay, 50, o)
        for t in (0, math.pi):
            c, q = math.cos(t), math.sin(t)
            st.tube("lug", [(c * .36 * s, q * .36 * s, .78 * s), (c * .50 * s, q * .50 * s, .76 * s), (c * .46 * s, q * .46 * s, .62 * s)], .032 * s, glaze, o)
        for q in range(12):                                   # mud heaped against it
            a = r.uniform(0, TAU)
            g = dr.ball("mudclod", r.uniform(.05, .13) * s, silt, (x + .42 * s * math.cos(a), y + .42 * s * math.sin(a), -.30 + r.uniform(-.03, .03)), None, .6, 12)
    for i in range(26):
        x, y = PXX + r.uniform(-1.35, 1.35), PYY + r.uniform(-1.2, 1.2)
        o = st.lathe("sherd", [(.26, 0), (.30, .12), (.31, .20), (.285, .20), (.275, .12), (.24, 0)], glaze if i % 2 else clay, 44)
        keep = r.randint(5, 11)
        me = o.data
        me.polygons.foreach_set("hide", [False] * len(me.polygons))
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index % 44 >= keep], context="FACES")
        bm.to_mesh(me)
        bm.free()
        s, a, b = r.uniform(.5, .9), r.uniform(0, TAU), 1.35
        cx = .27 * s
        o.scale = (s,) * 3
        o.rotation_euler = (0, b, a)
        o.location = (x, y, fz(x, y) + .02)
    src = _rubble(2)
    for i in range(330):
        x, y = r.uniform(-4.5, 6.5), r.uniform(-4, 6.2)
        if math.hypot(x + 1.1, y + 2.5) > .9 and sq(x, y) < .1:
            sc.put(src[i % 4], (x, y, fz(x, y) - .015), (r.uniform(-.4, .4), r.uniform(-.4, .4), i), r.uniform(.2, .8) * (2.2 if r.random() < .06 else 1))
    for i in range(130):                                      # the soil dug out, heaped to one side
        x, y = 4.55 + r.gauss(0, .38), 1.0 + r.gauss(0, .42)
        q = math.exp(-((x - 4.55) ** 2 + (y - 1.0) ** 2) / .30)
        sc.put(src[i % 4], (x, y, .30 * q - .02), (i, i * .7, i), r.uniform(.4, 1.2))
    st.terrain("spoil", 2.6, 90, lambda x, y: .36 * math.exp(-((x - 4.55) ** 2 + (y - 1.0) ** 2) / .30) - .06 + .02 * st.fbm(x, y, .3, 4, 5), silt, (4.55, 1.0))
    e = st.empty("brush", (.50, .62, fz(.5, .62) + .035))
    e.rotation_euler = (0, math.pi / 2, .7)
    st.tube("brushgrip", [(0, 0, 0), (0, 0, .15), (0, 0, .30)], .016, peg, e)
    st.lathe("bristles", [(0, 0), (.024, 0), (.036, -.10), (0, -.115)], line, 18, e)
    tw, = sc.load("trowel_01", ["trowel_01"])
    sc.put(tw, (2.35, -.10, fz(2.35, -.1) + .03), (0, 0, 1.9), 1.5)
    # the board of guesses
    BX, BY, BZ = 1.35, 5.0, 3.55
    wood, cork = _wood("oakdark", (.55, .40, .30), .55), nz._clay("cork", (1.0, .66, .40), .95, "sandy_gravel_02", 2.6)
    st.box("board", (4.1, .08, 1.95), (BX, BY, BZ), cork, .01)
    for a, b, c, d in ((4.3, .12, 0, 1.0), (4.3, .12, 0, -1.0), (.12, 2.1, -2.1, 0), (.12, 2.1, 2.1, 0)):
        st.box("frame", (a, .14, b), (BX + c, BY - .01, BZ + d), wood, .015)
    for s in (-1, 1):
        st.box("boardleg", (.10, .10, 2.8), (BX + s * 1.8, BY + .06, 1.30), wood, .012, (0, s * .03, 0))
    paper, ink, pin = _paper(), _get("inkbrown", (.030, .018, .012), (.075, .048, .034), (.7, .9), 5, .1), _get("pinred", (.42, .02, .015), (.66, .05, .035), (.2, .35), 3, .05)
    for i, (dx, rot, word) in enumerate(((-1.30, .035, "QUARRY?"), (.0, -.025, "TOMB?"), (1.30, .02, "ARMY CAMP?"))):
        c = st.empty("card", (BX + dx, BY - .055, BZ - .04))
        c.rotation_euler = (0, rot, 0)
        st.box("sheet", (1.14, .012, 1.52), (0, 0, 0), paper, 0, parent=c)
        dr.ball("pin", .035, pin, (0, -.03, .68), c, 1, 14)
        wow._text(word, .185 if i < 2 else .150, ink, (0, -.012, -.62), parent=c, extrude=.002).data.offset = 0
        L = lambda pts, w=.013: st.tube("ink", [(a, -.012, b) for a, b in pts], w, ink, c)
        if i == 0:                                            # cut blocks
            for bx, bz in ((-.27, -.20), (.17, -.20), (-.05, .12)):
                Q = [(bx - .20, bz - .14), (bx + .20, bz - .14), (bx + .20, bz + .14), (bx - .20, bz + .14)]
                for j in range(4):
                    a, b = Q[j], Q[(j + 1) % 4]
                    L([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b])
                L([(bx - .20, bz + .14), (bx - .15, bz + .18), (bx - .10, bz + .22)])
                L([(bx + .20, bz + .14), (bx + .25, bz + .18), (bx + .30, bz + .22)])
                L([(bx - .10, bz + .22), (bx + .1, bz + .22), (bx + .30, bz + .22)])
        elif i == 1:                                          # a coffin under a mound
            L([(-.46, -.02 + .0), (-.30, .26), (0, .42), (.30, .26), (.46, -.02)])
            L([(-.5, -.02), (0, -.02), (.5, -.02)])
            for a, b in (((-.27, -.13), (.27, -.13)), ((.27, -.13), (.27, -.36)), ((.27, -.36), (-.27, -.36)), ((-.27, -.36), (-.27, -.13)), ((-.31, -.10), (.31, -.10))):
                L([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b])
        else:                                                 # tents and a flag
            for bx, k_ in ((-.22, 1), (.22, .85)):
                for a, b in (((bx - .24 * k_, -.30), (bx, .06 * k_)), ((bx, .06 * k_), (bx + .24 * k_, -.30)), ((bx - .24 * k_, -.30), (bx + .24 * k_, -.30)), ((bx, .06 * k_), (bx - .05, -.30)), ((bx, .06 * k_), (bx + .06, -.30))):
                    L([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b])
            L([(0, -.30), (0, .1), (0, .50)])
            L([(0, .50), (.17, .46), (.32, .41), (.17, .35), (0, .31)])
    # lanterns on crates and on the ground
    crate = sc.load("wooden_crate_02", ["wooden_crate_02_crate", "wooden_crate_02_lid"])
    for x, y, k, a in ((-.95, 3.7, 1.15, .4), (4.25, 3.6, 1.15, -.5)):
        for q, up in zip(crate, (0, .42)):
            sc.put(q, (x, y, fz(x, y) - .02 + up * k), (0, 0, a), k)
        _lantern(ctx, (x, y, fz(x, y) - .02 + .454 * k), a, 2.8, 95, int(x + 3), .14)
    _lantern(ctx, (.25, 1.7, fz(.25, 1.7)), .5, 2.4, 34, 4, .12)
    _lantern(ctx, (3.05, .05, fz(3.05, .05)), 1.5, 2.2, 20, 6, .12)
    q = st.light("SPOT", (4.2, .6, 6.4), (1.6, 2.0, -.2), 1900, (1, .90, .74), .5, .9, .8)
    q.visible_camera = False
    st.light("AREA", (1.35, 2.8, 5.6), (BX, BY, BZ), 150, (1, .90, .74), 1.6).visible_camera = False
    drop = _get("dripwater", (.30, .33, .36), (.42, .46, .50), (.1, .2), 4, 0)
    for i in range(9):                                        # the roof still drips
        o = dr.ball("drip", .006, drop, (0, 0, 0), None, 9, 8)
        x, y, ph = r.uniform(-2.5, 4.5), r.uniform(1, 5.5), r.random()
        for f in range(0, F + 2, 2):
            t = (f / fps * .8 + ph) % 1
            o.location = (x, y, max(-.5, 8.5 - 12 * t * t))
            o.keyframe_insert("location", frame=f)
    st.light("AREA", (-3.6, -5.0, 4.8), (0, .5, 1.0), 210, (1, .88, .72), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.2, 5.6), (1.8, 2.4, 1.4), 230, (.58, .72, 1), 3.0).visible_glossy = False
    st.motes(90, ((-1.5, 5), (0, 5), (.3, 5)), .008, st.glow("dustgold", (1, .86, .62), 2.0), F, (.04, 0, .08), 5)
    st.camera((-.5, -7.6, 3.3), (.45, 1.6, 1.95), ctx.move, ctx.amount, F, 28, (1.8, 2, .2), 6)
    st.grade((.060, .044, .036), 10, 42, .10, .5, 1.05, .08)


ALL = (ly_pond, ly_door, ly_cave, ly_carve, ly_hill, ly_pots)
DAY = ((1, .95, .88), (.78, .90, 1), .7)
_S = dict(at=(-1.15, -2.4, None), scale=.80, yaw=28, outfit="none", calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY)
_C = dict(_S, at=(-1.15, -2.3, .03), front=dict(at=(-.85, -2.9, .03), yaw=0), light=((1, .84, .62), (.60, .74, 1), .9))
SETS = {
    "ly_pond": dict(_S, hero=(1.6, 3.4, .6), look=(1.6, 3.8, .4), act="point", cam=((-.5, -8.0, 4.2), (.60, 2.1, 1.55), 28)),
    "ly_door": dict(_S, hero=(1.7, 5.0, -.6), look=(1.7, 5.2, -.6), act="amazed", cam=((-.5, -6.6, 6.6), (.75, 2.9, .15), 30)),
    "ly_cave": dict(_C, hero=(1.6, 6.0, 4.4), look=(1.6, 7.0, 5.6), act="amazed", cam=((-.5, -8.2, 2.3), (.45, 1.7, 3.35), 25)),
    "ly_carve": dict(_C, hero=(1.7, 4.4, 2.9), look=(1.7, 4.4, 3.2), act="lean_in", cam=((-.5, -8.0, 2.3), (.45, 1.7, 2.75), 27)),
    "ly_hill": dict(_S, hero=(1.2, 2.2, 2.8), look=(1.2, 2.2, 3.6), act="amazed", cam=((-.5, -8.4, 3.2), (.55, 1.9, 3.65), 27), light=((1, .84, .64), (.70, .80, 1), 1.0)),
    "ly_pots": dict(_C, hero=(1.8, 2.0, .3), look=(1.8, 2.2, .8), act="lean_in", cam=((-.5, -7.6, 3.3), (.45, 1.6, 1.95), 28)),
}
