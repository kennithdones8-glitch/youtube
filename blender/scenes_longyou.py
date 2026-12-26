"""The Longyou Caves. A village pond being pumped dry in 1992, the doorway that came up out of the water, the giant hand-cut hall below it, the people who may have carved it by lamplight, the hill cut open to show cave beside cave, and the old pots in the mud."""
import math
import random

import bpy
import numpy as np

import dressing as dr
import scenes_centralia as ce
import scenes_derin as de
import scenes_falls as fa
import scenes_ghost as gs
import scenes_hell as hl
import scenes_sky as sky
import scenes_wow as wow
import studio as st

TAU = math.tau
_get, _bump = fa._get, fa._bump


def _chiselled(name="chiselled", dark=(.115, .058, .036), light=(.350, .205, .130)):
    """Red-brown siltstone cut in level bands, every band filled with slanting chisel grooves. Needs the "cut" attribute: metres along the wall, metres up it."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .55, "Detail": 9, "Roughness": .62}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 9, "Detail": 6}).outputs[0]
    s = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeAttribute", attribute_name="cut").outputs["Vector"]})
    u = n.math("ADD", s.outputs[0], n.math("MULTIPLY", fine, .05))
    v = n.math("ADD", s.outputs[1], n.math("MULTIPLY", a, .10))
    slant = n.math("ADD", n.math("MULTIPLY", u, .866), n.math("MULTIPLY", v, .5))
    groove = n.math("PINGPONG", n.math("MULTIPLY", slant, 15.0), 1.0)
    f = n.math("FRACT", n.math("DIVIDE", v, .46))
    seam = n.add("ShaderNodeMapRange", {"Value": n.math("ABSOLUTE", n.math("SUBTRACT", f, .5)), "From Min": .42, "From Max": .50}).outputs[0]
    col = n.ramp(n.math("ADD", n.math("MULTIPLY", a, .85), n.math("MULTIPLY", fine, .15)), [(.34, dark), (.52, tuple((p + q) / 2 for p, q in zip(dark, light))), (.68, light)])
    shade = n.math("SUBTRACT", n.math("ADD", .62, n.math("MULTIPLY", groove, .34)), n.math("MULTIPLY", seam, .26))
    mul = n.add("ShaderNodeVectorMath", {0: col}, operation="SCALE")
    n.link(shade, mul.inputs["Scale"])
    n.link(mul.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .88
    h = n.math("SUBTRACT", n.math("ADD", n.math("MULTIPLY", groove, .8), n.math("MULTIPLY", fine, .35)), n.math("MULTIPLY", seam, 1.1))
    n.link(n.add("ShaderNodeBump", {"Height": h, "Strength": .85, "Distance": .045}).outputs[0], b.inputs["Normal"])
    return m


def _cut(name, P, U, mat=None, mask=None):
    """A cut face: P is (rows, cols, 3), U is (rows, cols, 2) in metres along and up."""
    o = de._grid(name, P, mask, mat or _chiselled())
    at = o.data.attributes.new("cut", "FLOAT_VECTOR", "POINT")
    at.data.foreach_set("vector", np.concatenate([U, np.zeros(U.shape[:2] + (1,))], -1).reshape(-1).astype("f"))
    return o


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


def _hall(ctx, wet=True):
    """The great cave: walls, a roof that slopes down to the back, three piers, a hole full of daylight and a stair cut down the right-hand wall."""
    XL, XR, YB, YF = -5.4, 6.6, 13.5, -8.5
    roof = lambda y: 8.7 + .27 * (YB - y)
    W = de._waves
    x, k = np.meshgrid(np.linspace(XL - .5, XR + .5, 300), np.linspace(0, 1, 220))
    z = -.2 + k * (roof(YB) + .4)
    _cut("back", np.stack([x, YB - .55 * k + .05 * W(x, z, 3), z], -1), np.stack([x, z], -1))
    y, k = np.meshgrid(np.linspace(YF, YB + .2, 420), np.linspace(0, 1, 240))
    z = -.2 + k * (roof(y) + .4)
    for X, s, sd in ((XL, 1, 5), (XR, -1, 6)):
        _cut("side", np.stack([X + s * (.9 * k ** 1.6) + .05 * W(y, z, sd), y, z], -1), np.stack([y, z], -1))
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
    mud = _get("cavefloor", (.070, .042, .028), (.225, .150, .100), (.55, .85) if wet else (.8, .95), 1.1, .7, 12)
    fz = lambda x, y: (.10 * st.fbm(x, y, 2.2, 5, 4) + .02 * st.fbm(x, y, .4, 3, 6)) * (1 - _bump(x, y, -1.1, -2.6, 1.6)) + .02
    st.terrain("floor", 24, 320, fz, mud, (.6, 2.5))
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


def _worker(loc, yaw, i, k=.62, arms=((.5, .8), (.5, .8)), hard=False):
    """hard=False: a labourer of two thousand years ago, tunic, headband and topknot. hard=True: a villager of 1992."""
    g = de._villager(loc, yaw, i * 2 + 1, k, arms, False)
    hair = _get("blackhair", (.006, .005, .005), (.030, .025, .022), (.4, .6), 9, .5, 40)
    for o in list(g.children):
        if o.name.startswith(("feltcap", "beard")) or (hard and o.name.startswith("tunichem")):
            dr.hide(o)
    o = dr.ball("hair", .134, hair, (0, .018, 1.745), g, 1.02, 22)
    if hard:
        if i % 3 == 0:
            st.lathe("strawhat", [(0, .20), (.06, .175), (.16, .09), (.30, .0), (.295, -.008), (0, .06)], _get("strawhat", (.40, .28, .11), (.72, .56, .29), (.8, .95), 12, .6, 40), 34, g).location = (0, 0, 1.80)
    else:
        dr.ball("topknot", .050, hair, (0, .02, 1.905), g, 1.15, 14)
        st.lathe("headband", [(.137, -.022), (.141, 0), (.137, .022)], _get("headband%d" % (i % 2), *(((.34, .06, .035), (.60, .15, .09)), ((.42, .36, .26), (.70, .63, .50)))[i % 2], (.85, .97), 6, .4), 26, g).location = (0, -.0, 1.775)
    return g


def ly_cave(ctx):
    """Inside: a hall cut from solid rock, taller than a house, every surface combed with chisel lines. show=found: just drained, puddles and mud, villagers with lamps staring up. show=today: dry, lit up, visitors on a walkway."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1992)
    today = ctx.p.get("show", "found") == "today"
    st.world_color((.020, .018, .018), .5)
    roof, fz, stair, (HX, HY) = _hall(ctx, not today)
    _beam((HX, HY, roof(HY) + .6), (1.9, 4.6, 0), 1.05, 1.75, k=.16 if today else .20)
    q = st.light("SPOT", (HX + .55, HY + 1.0, roof(HY) + 2.6), (1.9, 4.6, 0), 9000, (1, .92, .78), .25, .42, .35)
    q.visible_camera = False
    st.light("AREA", (HX, HY, roof(HY) + .4), (2, 5, 0), 700, (.86, .92, 1), 2.0).visible_camera = False
    if today:
        up = st.glow("uplight", (1, .74, .42), 14)
        for i, (x, y, tx, ty) in enumerate(((-1.7, 6.3, -1.7, 7.8), (1.35, 9.2, 1.35, 10.6), (4.4, 9.7, 4.5, 11), (-4.5, 9.0, -5.3, 10), (-.2, 12.4, -.2, 13.4), (3.1, 12.4, 3.1, 13.4), (-4.4, 3.2, -5.2, 4.0))):
            st.lathe("lampcan", [(0, .14), (.09, .13), (.10, 0), (0, 0)], _get("lampblack", (.012, .012, .012), (.04, .04, .04), (.4, .6), 3, .1), 20).location = (x, y, fz(x, y))
            st.lathe("lampglass", [(0, .145), (.075, .142)], up, 18).location = (x, y, fz(x, y))
            q = st.light("SPOT", (x, y, .3), (tx, ty, 6.5), 1500, (1, .72, .42), .12, 1.15, .7)
            q.visible_camera = False
        deck = gs._wood("walkway", (.060, .036, .020), (.200, .125, .072))
        rail = _get("railsteel", (.10, .10, .10), (.26, .26, .26), (.25, .4), 4, .1, metallic=.8)
        for i in range(42):
            st.box("plank", (1.5, .26, .06), (2.5 - 1.5 * math.sin(i * .05), -.9 + .28 * i, .24), deck, .012)
        for s in (-1, 1):
            f = lambda i: (2.5 - 1.5 * math.sin(i * .05) + s * .76, -.9 + .28 * i)
            st.tube("handrail", [(*f(i), .92) for i in range(0, 42, 3)], .026, rail)
            st.tube("midrail", [(*f(i), .60) for i in range(0, 42, 3)], .014, rail)
            for i in range(0, 42, 4):
                st.tube("post", [(*f(i), .2), (*f(i), .55), (*f(i), .92)], .020, rail)
        spots = [(1.55, 2.6, .27, 2.9), (1.2, 4.0, .27, 3.5), (.75, 5.6, .27, 2.6), (1.35, 7.0, .27, -2.6), (1.0, 8.6, .27, 3.1)]
    else:
        fa._river(ctx, "puddle", 24, (.6, 2.5), -.005, (.02, .03), (), (.010, .014, .012), 2, .10)
        spots = [(1.0, 4.6, None, 2.8), (1.9, 5.3, None, 3.5), (2.6, 4.5, None, 2.4), (.2, 6.4, None, 3.3)]
    for i, (x, y, z, a) in enumerate(spots):
        g = _worker((x, y, max(.03, fz(x, y)) if z is None else z), a, i, .66, (((1.9, .3), (.3, .4)), ((.4, .7), (2.3, .2)), ((.3, .3), (.3, .4)), ((1.5, .9), (.4, .5)))[i % 4], True)
        g.rotation_euler[0] = -.06
        dr.swing(g, ctx, .07, .6, i * 1.4, 2)
        if not today:
            q = st.light("SPOT", (x, y + .15, 1.35), ((-1.7, 7.8, 6), (1.35, 10.6, 7), (4.5, 11, 5), (-3, 13.4, 4))[i], 900, (1, .86, .62), .04, .55, .5)
            q.visible_camera = False
            dr.ball("torch", .035, st.glow("torchglow", (1, .86, .60), 30), (x + .1, y + .22, 1.30), None, 1, 12)
    if not today:                                             # one more coming down the stair, and drips from the roof
        for i, u in enumerate((.42, .60)):
            g = _worker(stair(u), .1, i + 5, .62, ((.4, .9), (1.2, .8)), True)
            for f in range(0, F + 3, 3):
                p = stair(min(.95, u + .012 * f / fps))
                g.location = p
                g.keyframe_insert("location", frame=f)
        drop = dr.glass("waterdrop", (.75, .88, 1), 1.5)
        for i in range(26):
            o = dr.ball("drip", .022, drop, (0, 0, 0), None, 2.4, 8)
            x, y, ph = r.uniform(-3, 5), r.uniform(1, 9), r.random()
            for f in range(0, F + 2, 2):
                t = (f / fps * .75 + ph) % 1
                o.location = (x, y, max(.05, roof(y) - 14 * t * t))
                o.keyframe_insert("location", frame=f)
    st.light("AREA", (-3.4, -5.0, 5.2), (0, 2, 2.0), 330, (1, .84, .66), 3.0).visible_glossy = False
    st.light("AREA", (4.6, -4.4, 6.5), (0, 8, 4.0), 420, (.56, .72, 1), 3.4).visible_glossy = False
    st.motes(130, ((-1, 5), (1, 9), (.4, 9)), .010, st.glow("dustgold", (1, .88, .66), 2.4), F, (.05, 0, .10), 5)
    st.camera((-.5, -8.2, 2.3), (.45, 1.7, 3.35), ctx.move, ctx.amount, F, 25, (1.2, 6, 3), 8)
    st.grade((.060, .046, .040), 12, 46, .10, .55, 1.0, .10)


def ly_carve(ctx):
    """Two thousand years ago, as it may have looked: men on bamboo scaffolding chip lines into the wall by oil lamp, stone chips fly, and others carry baskets of rock up the long stair."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(206)
    st.world_color((.024, .016, .011), .5)
    roof, fz, stair, (HX, HY) = _hall(ctx, False)
    st.light("AREA", (HX, HY, roof(HY) + .4), (3, 6, 0), 260, (.62, .76, 1), 2.0).visible_camera = False
    _beam((HX, HY, roof(HY) + .6), (2.6, 5.4, 0), 1.05, 1.5, (.80, .88, 1), .07)
    # a face still being cut, close to us, with scaffolding
    WX, WY = 1.7, 5.2
    x, k = np.meshgrid(np.linspace(-.9, 3.9, 220), np.linspace(0, 1, 260))
    z = -.1 + 8.6 * k
    edge = np.clip((np.abs(x - 1.5) - 1.9) / .5, 0, 1) ** 2
    _cut("newface", np.stack([x, WY + .9 * edge + .06 * de._waves(x, z, 12) - .10 * k, z], -1), np.stack([x, z], -1), _chiselled("freshcut", (.170, .088, .054), (.440, .265, .170)))
    for sx in (-.9, 3.9):
        y, k2 = np.meshgrid(np.linspace(WY + .85, 8.2, 60), np.linspace(-.1, 8.5, 120))
        _cut("faceside", np.stack([np.full_like(y, sx), y, k2], -1), np.stack([y, k2], -1))
    cane, rope, plank = _get("cane", (.26, .19, .060), (.56, .45, .19), (.4, .65), 5, .2), _get("hemprope", (.20, .140, .070), (.42, .32, .18), (.85, .97), 12, .8, 40), gs._wood("rawplank", (.120, .070, .034), (.360, .235, .130))
    for px in (-.35, 1.45, 3.25):
        for py in (3.55, 4.75):
            st.tube("caneleg", [(px, py, -.05), (px + r.uniform(-.03, .03), py, 2.4), (px, py, 5.2)], .045, cane)
            for q in range(12):
                st.lathe("node", [(.046, -.012), (.054, 0), (.046, .012)], cane, 16).location = (px, py, .4 + .42 * q)
    for z in (1.70, 3.55):
        for py in (3.55, 4.75):
            st.tube("canebeam", [(-.65, py, z), (1.45, py, z - .02), (3.55, py, z)], .040, cane)
            for px in (-.35, 1.45, 3.25):
                dr.ball("lash", .075, rope, (px, py - .01, z), None, .9, 14)
        for i in range(5):
            st.box("scaffoldplank", (4.1, .20, .05), (1.45 + r.uniform(-.06, .06), 3.72 + .23 * i, z + .07), plank, .012, (0, r.uniform(-.01, .01), r.uniform(-.012, .012)))
    st.tube("brace", [(-.35, 3.5, .1), (.55, 3.5, .9), (1.45, 3.5, 1.7)], .035, cane)
    st.tube("brace", [(3.25, 3.5, 1.8), (2.35, 3.5, 2.7), (1.45, 3.5, 3.5)], .035, cane)
    for s in (-.18, .18):
        st.tube("ladder", [(-1.0 + s, 3.1, 0), (-.85 + s, 3.35, 1.8), (-.7 + s, 3.6, 3.7)], .030, cane)
    for i in range(11):
        u = (i + .5) / 11
        st.tube("rung", [(-1.2 + .3 * u, 3.1 + .5 * u, 3.7 * u), (-1.0 + .3 * u, 3.1 + .5 * u, 3.7 * u), (-.8 + .3 * u, 3.1 + .5 * u, 3.7 * u)], .020, cane)
    iron = _get("chiseliron", (.10, .10, .11), (.34, .34, .35), (.3, .5), 6, .3, metallic=.85)
    stone = _chiselled("freshcut")
    chip = [st.rock("chip%d" % i, (1, .7, .5), _get("chipstone", (.170, .088, .054), (.440, .265, .170), (.85, .97), 3, .6), i, 2, .5) for i in range(3)]
    [dr.hide(c) for c in chip]
    for i, (x, z) in enumerate(((.35, 1.79), (2.35, 1.79), (1.15, 3.64), (2.75, 3.64), (1.75, .04))):
        g = _worker((x, 4.42 if z > .1 else 4.35, z), math.pi + (-.35, .3, .25, -.3, .1)[i], i, .74, ((1.55, .35), (1.9, .8)))
        sh = [o for o in g.children if o.name.startswith("shoulder")]
        el = [[c for c in s.children if c.name.startswith("elbow")][0] for s in sh]
        st.tube("chisel", [(0, 0, -.22), (0, -.04, -.40), (0, -.06, -.56)], .020, iron, el[0])
        st.tube("mallethandle", [(0, .10, -.33), (0, -.08, -.33), (0, -.24, -.33)], .016, cane, el[1])
        st.lathe("mallet", [(0, -.10), (.055, -.10), (.062, 0), (.055, .10), (0, .10)], plank, 20, el[1]).location = (0, -.26, -.33)
        hx, hz = x + (.10 if i % 2 else -.10), z + 1.02
        for f in range(0, F + 2, 2):
            t = (f / fps * 1.55 + i * .37) % 1
            sw = math.sin(math.pi * min(1, t / .7)) if t < .7 else 0
            sh[1].rotation_euler = (-1.55 - .75 * sw, -.10, 0)
            sh[1].keyframe_insert("rotation_euler", frame=f)
        for c in range(7):                                    # chips that fly from each blow
            o = dr.copy(chip[c % 3], (0, 0, 0), (r.uniform(0, 6), r.uniform(0, 6), 0), r.uniform(.016, .036))
            vx, vy, vz = r.uniform(-.7, .7), r.uniform(-1.3, -.5), r.uniform(.2, 1.3)
            for f in range(0, F + 2, 2):
                t = ((f / fps * 1.55 + i * .37 + .30) % 1) / 1.55
                o.location = (hx + vx * t, 5.0 + vy * t, max(z + .04, hz + vz * t - 4.4 * t * t))
                o.keyframe_insert("location", frame=f)
    for i in range(170):                                      # heaps of chippings
        x, y = 1.6 + r.gauss(0, 1.35), 3.2 + r.gauss(0, .55)
        if x > -.2 or y > 2.6:
            s = r.uniform(.04, .17)
            dr.copy(chip[i % 3], (x, y, fz(x, y) + s * .3), (r.uniform(0, 6), r.uniform(0, 6), 0), s)
    # basket carriers climbing out, and one filling a basket in front
    wick = _get("basketwick", (.16, .085, .035), (.38, .230, .110), (.85, .97), 12, .6)

    def basket(parent, loc, k):
        b = st.empty("load", loc, parent)
        b.scale = (k,) * 3
        st.lathe("basketbody", [(0, 0), (.20, 0), (.28, .22), (.31, .40), (.33, .42), (.29, .40), (.26, .24), (0, .20)], wick, 30, b)
        for q in range(9):
            dr.copy(chip[q % 3], (r.uniform(-.17, .17), r.uniform(-.17, .17), .36 + r.uniform(0, .10)), (r.uniform(0, 6), r.uniform(0, 6), 0), r.uniform(.07, .13), b)
        return b
    for i, u in enumerate((.78, .60, .44, .29, .15)):
        g = _worker(stair(u), math.pi, i + 6, .62, ((2.7, .7), (2.7, .7)))
        basket(g, (0, .10, 1.86), .95)
        for f in range(0, F + 3, 3):
            t = f / fps
            p = stair(max(.04, u - .016 * t))
            g.location = (p[0], p[1], p[2] + .02 * abs(math.sin(t * 4 + i)))
            g.keyframe_insert("location", frame=f)
    g = _worker((3.05, 2.35, .03), 2.0, 12, .74, ((.9, .4), (.9, .4)))
    g.rotation_euler = (.40, 0, 1.25)
    dr.swing(g, ctx, .10, 1.2, 0, 2)
    basket(None, (2.35, 2.05, fz(2.35, 2.05)), 1.0)
    basket(None, (3.75, 2.6, fz(3.75, 2.6)), 1.0)
    for i, p in enumerate(((-.12, 3.70, 1.80), (3.05, 3.70, 1.80), (1.95, 3.70, 3.65), (.70, 2.75, .05), (-3.0, 5.4, .05), (.2, 3.70, 3.65))):
        de._oillamp(ctx, p, (70, 70, 80, 60, 90, 60)[i], .15, i)
    for i, p in enumerate(((1.4, 3.2, 2.9), (1.8, 3.1, 4.9))):
        hl._glowlamp(ctx, p, 85, .4, i * 3, (1, .62, .30), .10)
    st.light("AREA", (-3.4, -4.8, 4.6), (0, 1.5, 1.4), 200, (1, .80, .56), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -4.0, 6.0), (2.0, 4, 2.4), 260, (.50, .66, 1), 3.0).visible_glossy = False
    st.motes(160, ((-1.5, 4.5), (1.5, 5), (.3, 6)), .009, st.glow("dustgold", (1, .78, .48), 2.4), F, (.04, -.05, .12), 5)
    st.camera((-.5, -8.0, 2.3), (.45, 1.7, 2.75), ctx.move, ctx.amount, F, 27, (1.6, 4.4, 2), 7)
    st.grade((.085, .055, .036), 10, 42, .12, .55, 1.05, .10)


def _bamboo(r, name="bamboo"):
    """One clump of green bamboo, about 6 tall: culms and hanging leaves in one mesh each. Hidden; copy it."""
    leaf, culm = _get("bambooleaf", (.030, .070, .014), (.150, .250, .060), (.5, .75), 3, .2), _get("bambooculm", (.050, .095, .022), (.190, .270, .085), (.3, .5), 4, .2)
    v, f, cv, cf = [], [], [], []
    for i in range(11):
        x, y, H, a, b = r.gauss(0, .38), r.gauss(0, .38), r.uniform(4.6, 6.6), r.uniform(0, TAU), r.uniform(.5, 1.5)
        P = lambda u: (x + b * u ** 2.6 * math.cos(a), y + b * u ** 2.6 * math.sin(a), H * u - .5 * b * u ** 5)
        for j in range(15):
            p, w = P(j / 14), .050 * (1 - .75 * j / 14)
            cv += [(p[0] + w * math.cos(TAU * q / 6), p[1] + w * math.sin(TAU * q / 6), p[2]) for q in range(6)]
            if j:
                n = len(cv) - 12
                cf += [(n + q, n + (q + 1) % 6, n + 6 + (q + 1) % 6, n + 6 + q) for q in range(6)]
        for _ in range(230):
            u = r.uniform(.28, 1) ** .8
            p = P(u)
            s = .62 * (1.15 - u * .55)
            q = (p[0] + r.gauss(0, s * .55), p[1] + r.gauss(0, s * .55), p[2] + r.gauss(-.05, .20))
            t, L, w, d = r.uniform(0, TAU), r.uniform(.20, .38), r.uniform(.020, .036), r.uniform(.3, 1.1)
            dx, dy = math.cos(t), math.sin(t)
            e = (q[0] + dx * L, q[1] + dy * L, q[2] - d * L)
            c = tuple((g + h) / 2 for g, h in zip(q, e))
            n = len(v)
            v += [q, (c[0] - dy * w, c[1] + dx * w, c[2] + .02), e, (c[0] + dy * w, c[1] - dx * w, c[2] + .02)]
            f.append((n, n + 1, n + 2, n + 3))
    return [dr.hide(st.mesh_obj(name + "leaf", v, f, leaf, False)), dr.hide(st.mesh_obj(name + "culm", cv, cf, culm))]


def _whitehouse(loc, yaw, w=3.6, d=3.0, H=2.5, k=1.0, seed=1):
    """A village house of the lower Yangtze: whitewashed walls stained by rain, grey tile roof, stepped gables, dark timber door."""
    r = random.Random(seed)
    e = st.empty("whitehouse", loc)
    e.rotation_euler, e.scale = (0, 0, yaw), (k,) * 3
    lime, tile, wood = _get("limewash", (.30, .29, .26), (.74, .73, .69), (.85, .97), .9, .35, 14), _get("greytile", (.030, .032, .036), (.115, .120, .128), (.7, .9), 3, .5, 16), gs._wood("doorwood", (.045, .022, .014), (.140, .075, .045))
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
        st.box("doorleaf", (.44, .06, 1.75), (s * .23, -d / 2 - .06, .90), _get("reddoor", (.150, .022, .014), (.340, .070, .040), (.55, .8), 4, .4), .012, parent=e)
        st.box("paper", (.17, .012, 1.25), (s * .64, -d / 2 - .015, 1.05), _get("redpaper", (.40, .022, .014), (.66, .060, .035), (.7, .9), 6, .2), 0, parent=e)
        st.box("window", (.62, .06, .62), (s * w * .33, -d / 2 - .01, 1.45), _get("darkpane", (.010, .013, .016), (.035, .042, .050), (.08, .2), 3, .05), .01, parent=e)
        for i in range(4):
            st.box("lattice", (.022, .05, .62), (s * w * .33 - .24 + .16 * i, -d / 2 - .04, 1.45), wood, 0, parent=e)
        st.box("latticebar", (.66, .05, .03), (s * w * .33, -d / 2 - .045, 1.45), wood, 0, parent=e)
        st.box("eyebrow", (.86, .22, .05), (s * w * .33, -d / 2 - .10, 1.87), tile, .01, (.25, 0, 0), e)
    return e


def _ground():
    """Village ground in one piece: grass wearing into dirt path, and pond mud, blended by the "ground" attribute (mud, path)."""
    m, n, b = st.material("villageground")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.5, "Detail": 9, "Roughness": .64}).outputs[0]
    f = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 20, "Detail": 7}).outputs[0]
    s = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeAttribute", attribute_name="ground").outputs["Vector"]})
    k = n.math("ADD", n.math("MULTIPLY", a, .7), n.math("MULTIPLY", f, .3))
    c = n.ramp(k, [(.34, (.050, .070, .020)), (.66, (.190, .200, .075))])
    for sock, d, l in ((1, (.150, .105, .064), (.370, .290, .190)), (0, (.060, .042, .026), (.215, .160, .100))):
        e = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", s.outputs[sock], n.math("MULTIPLY", n.math("SUBTRACT", f, .5), .9)), "From Min": .35, "From Max": .65}).outputs[0]
        c = n.add("ShaderNodeMix", {0: e, 6: c, 7: n.ramp(k, [(.34, d), (.66, l)])}, data_type="RGBA").outputs[2]
    n.link(c, b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": s.outputs[0], "To Min": .94, "To Max": .62}).outputs[0], b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": k, "Strength": .85, "Distance": .06}).outputs[0], b.inputs["Normal"])
    return m


def ly_pond(ctx, door=False):
    """Summer 1992, a green village pond among bamboo and whitewashed houses. A rattling pump, a fat hose gushing, neighbours watching the water go down."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(17)
    sky._daysky((.090, .230, .520), (.86, .88, .84), .95, .55)
    PX, PY, RX, RY, YW = 1.55, 3.9, 2.55, 2.45, 5.55
    D, WL = 3.3, (-2.15 if door else -.62)

    def h(x, y):
        a = math.hypot((x - PX) / RX, (y - PY) / RY)
        a += .06 * st.fbm(x, y, 1.1, 4, 9)
        pit = -D * st.smooth((1.10 - a) / .34)
        land = (.07 * st.fbm(x, y, 1.6, 6, 5) + .10 * _bump(a, 0, 1.22, 0, .12)) * (1 - _bump(x, y, -1.1, -2.5, 1.4))
        far = 5.5 * st.smooth((y - 17) / 22) + 1.1 * st.fbm(x, y, 7, 5, 3) * st.smooth((y - 15) / 12)
        return land + pit + far
    grass = _get("villagegrass", (.050, .070, .020), (.190, .200, .075), (.85, .98), 1.4, .9, 22)
    g = st.terrain("village", 34, 560, h, grass, (0, 6))
    kd = []
    for q in g.data.vertices:
        c = q.co
        n1 = .22 * st.fbm(c.x, c.y, .5, 4, 2)
        a = math.hypot((c.x - PX) / RX, (c.y - PY) / RY)
        w = min(abs(c.y + 1.9 + .35 * math.sin(c.x * .8)) - 1.0, abs(c.x + 2.2 + .3 * math.sin(c.y * .6)) - .65 if c.y > -1.5 else 9)
        kd += [st.smooth((1.12 - a) / .06), st.smooth((.18 - w + n1) / .36), 0.0]
    at = g.data.attributes.new("ground", "FLOAT_VECTOR", "POINT")
    at.data.foreach_set("vector", kd)
    g.data.materials[0] = _ground()
    far = st.terrain("hills", 120, 200, lambda x, y: (5.5 * st.smooth((y - 17) / 22) + 1.1 * st.fbm(x, y, 7, 5, 3) * st.smooth((y - 15) / 12) + 9 * st.smooth((y - 40) / 40) * (1 + .5 * st.fbm(x, y, 16, 4, 2))) - (.5 if y > 16 else 9), _get("farhills", (.028, .056, .024), (.085, .130, .060), (.9, .98), .5, .9, 6), (0, 62))
    water = fa._river(ctx, "pondwater", 9, (PX, PY), WL, (.04, .05), (), (.016, .030, .012), 2, .20)
    # the rock face behind, and the doorway cut in it
    DX, DW, DT = 1.75, .80, -.40
    x, z = np.meshgrid(np.linspace(PX - 2.7, PX + 2.7, 380), np.linspace(-D, .10, 260))
    y = YW + .10 * de._waves(x, z, 4) - .10 * np.abs(x - DX)
    inn = np.minimum(DW - np.abs(x - DX), DT - z) if door else -np.ones_like(x)
    y = y + 2.4 * np.clip(inn / .05, 0, 1) + (.0 if door else .0)
    rk = _chiselled("wetcut", (.060, .036, .024), (.225, .140, .092))
    _cut("rockface", np.stack([x, y, z], -1), np.stack([x, z], -1), rk)
    if door:
        for i in range(9):                                    # steps going down into the dark
            a = np.array([[[DX - DW, YW + .15 + .26 * i, -1.55 - .16 * i - .3], [DX + DW, YW + .15 + .26 * i, -1.55 - .16 * i - .3]], [[DX - DW, YW + .15 + .26 * i, -1.55 - .16 * i], [DX + DW, YW + .15 + .26 * i, -1.55 - .16 * i]], [[DX - DW, YW + .41 + .26 * i, -1.55 - .16 * i], [DX + DW, YW + .41 + .26 * i, -1.55 - .16 * i]]], float)
            _cut("doorstep", a, a[..., [0, 2]], rk)
        st.box("darkness", (2 * DW + .3, .05, 2.6), (DX, YW + .62, -1.55), st.glow("darkness", (0, 0, 0), 0), 0)
        for s in (-1, 1):
            st.box("jamb", (.16, .34, DT + 2.2), (DX + s * (DW + .06), YW - .02, (DT - 2.2) / 2), _get("jambstone", (.090, .055, .036), (.290, .190, .125), (.6, .85), 2, .9, 12), .025)
        st.box("lintel", (2 * DW + .55, .42, .28), (DX, YW - .05, DT + .10), bpy.data.materials["jambstone"], .03)
        weed = _get("waterweed", (.018, .040, .008), (.080, .130, .028), (.3, .5), 4, .4)
        for i in range(30):                                   # slimy weed hanging where the water used to be
            x0, L = PX + r.uniform(-2.2, 2.2), r.uniform(.15, .55)
            if abs(x0 - DX) < DW:
                x0, z0 = x0, DT + .02
            else:
                z0 = r.uniform(-.7, -.15)
            st.tube("weed", [(x0, YW - .30, z0), (x0 + r.uniform(-.04, .04), YW - .33, z0 - L / 2), (x0 + r.uniform(-.06, .06), YW - .31, z0 - L)], .014, weed, None, lambda u: 1.2 - .9 * u)
        q = st.light("AREA", (1.2, 3.2, .9), (DX, YW, -1.2), 60, (1, .95, .85), 1.0)
        q.visible_camera = q.visible_glossy = False
    # stones and reeds round the bank
    stone = _get("bankstone", (.090, .084, .074), (.330, .310, .275), (.75, .95), 2.2, .8, 14)
    rocks = [dr.hide(st.rock("bank%d" % i, (.24, .20, .14), stone, i, 3, .3)) for i in range(4)]
    for i in range(62):
        a = TAU * i / 62 + r.uniform(-.03, .03)
        q = r.uniform(1.10, 1.17)
        x, y = PX + RX * q * math.cos(a), PY + RY * q * math.sin(a)
        dr.copy(rocks[i % 4], (x, y, h(x, y) + .04), (r.uniform(-.2, .2), r.uniform(-.2, .2), r.uniform(0, 6)), r.uniform(.7, 1.25))
    blade = _get("reedgreen", (.045, .085, .018), (.180, .260, .070), (.6, .85), 4, .3)
    tufts = [dr.hide(dr.tuft("reed%d" % i, blade, 30, (.34, .62, .24)[i], .14, i)) for i in range(3)]
    for i in range(420):
        x, y = r.uniform(-7, 8), r.uniform(-1, 13)
        a = math.hypot((x - PX) / RX, (y - PY) / RY)
        if a > 1.16 and not (abs(x + 2.2) < .9) and h(x, y) > -.1 and y > -.6 and not (a < 1.45 and y < PY and i % 3):
            dr.copy(tufts[1 if a < 1.35 and y > PY else i % 3 * 2 % 3], (x, y, h(x, y)), (0, 0, r.uniform(0, 6)), r.uniform(.6, 1.2))
    bam = [_bamboo(r, "bam%d" % i) for i in range(2)]
    for i, (x, y, k) in enumerate(((5.0, 7.6, 1.05), (6.3, 8.8, 1.2), (4.3, 9.6, 1.1), (-5.0, 8.6, 1.1), (-6.4, 7.2, 1.0), (7.4, 11.0, 1.3), (.6, 13.6, 1.1), (2.4, 14.4, 1.2), (-7.4, 11.5, 1.3), (5.2, 13.6, 1.3), (-1.2, 16.5, 1.3), (8.6, 14.5, 1.4), (-5.0, 17.5, 1.4), (3.6, 18.5, 1.4), (-9, 16, 1.4), (7.0, 19, 1.5), (0.8, 20, 1.5), (-3.0, 21, 1.5), (11, 19, 1.5), (-7.5, 21, 1.5))):
        a = r.uniform(0, 6)
        for o in bam[i % 2]:
            dr.swing(dr.copy(o, (x, y, h(x, y) - .1), (0, 0, a), k), ctx, .018, .5, i, 1, 5)
    for x, y, a, w, H, s in ((-3.6, 12.2, .22, 3.8, 2.5, 1), (2.9, 11.2, -.18, 3.4, 2.4, 2), (.0, 17.5, .05, 4.2, 2.8, 3)):
        _whitehouse((x, y, h(x, y)), a, w, 3.0, H, 1.0, s)
    # the pump
    X, Y = -.05 - .55, .95
    X, Y = 3.05, .75
    e = st.empty("pump", (X, Y, h(X, Y) + .06))
    e.rotation_euler, e.scale = (0, 0, .35), (.95,) * 3
    green, steel, hose = _get("pumpgreen", (.012, .075, .050), (.040, .190, .125), (.35, .6), 5, .3), _get("bikesteel", (.40, .41, .42), (.66, .67, .68), (.15, .3), 5, .1, metallic=.9), _get("hoseblue", (.020, .070, .200), (.060, .170, .400), (.35, .55), 6, .3)
    for s in (-1, 1):
        st.box("skid", (1.25, .09, .09), (0, s * .24, .05), steel, .015, parent=e)
    st.box("engine", (.52, .44, .46), (.26, 0, .36), green, .05, parent=e)
    st.box("tank", (.44, .34, .16), (.26, 0, .69), _get("tankred", (.24, .020, .012), (.50, .060, .035), (.3, .5), 4, .2), .05, parent=e)
    st.tube("exhaust", [(.44, .12, .58), (.46, .14, .90), (.40, .16, 1.08)], .032, steel, e)
    fw = st.lathe("flywheel", [(0, .05), (.06, .06), (.19, .035), (.24, .05), (.245, -.05), (0, -.05)], steel, 40, e)
    fw.location, fw.rotation_euler = (.26, -.28, .36), (math.pi / 2, 0, 0)
    for i in range(5):
        st.box("spokehole", (.05, .11, .012), (.13 * math.cos(TAU * i / 5), .13 * math.sin(TAU * i / 5), .056), _get("lampblack", (.012, .012, .012), (.04, .04, .04), (.4, .6), 3, .1), 0, (0, 0, TAU * i / 5 + math.pi / 2), fw)
    v = st.lathe("volute", [(0, .12), (.10, .12), (.24, .07), (.25, -.07), (.10, -.12), (0, -.12)], green, 36, e)
    v.location, v.rotation_euler = (-.28, 0, .34), (math.pi / 2, 0, 0)
    ribs = lambda u: 1 + .10 * math.sin(u * 140)
    for f in range(0, F + 2, 2):
        fw.rotation_euler = (math.pi / 2, 0, 0)
        fw.rotation_euler.rotate_axis("Z", f * .55)
        fw.keyframe_insert("rotation_euler", frame=f)
        e.location.z = h(X, Y) + .06 + .007 * math.sin(f * 2.1)
        e.keyframe_insert("location", index=2, frame=f)
    ex, ey = X - .28 * math.cos(.35), Y - .28 * math.sin(.35)
    st.tube("suction", [(ex, ey + .1, .42), (ex - .15, ey + .75, .62), (ex - .25, ey + 1.25, .15), (ex - .3, ey + 1.7, WL - .1), (ex - .35, ey + 2.0, WL - .6)], .075, hose)
    st.tube("discharge", [(ex, ey - .02, .58), (ex - .3, ey - .15, .80), (ex - .8, ey - .3, .34), (ex - 1.25, ey - .48, .14), (ex - 1.62, ey - .72, .26)], .085, hose)
    mx, my = ex - 1.66, ey - .75
    jet = [(mx - .55 * t, my - .28 * t, .27 + .20 * t - 1.0 * t * t) for t in [i / 9 * .72 for i in range(10)]]
    wm = fa._watermat(ctx, "gush", 3.2, 1.3, (.86, .92, .95), (.30, .32, .26), (10, .5), .12)
    fa._sheet(jet, [.09 + .10 * i / 9 for i in range(10)], wm, 3, .10, (.45, -.9, 0))
    st.tube("jetcore", jet, .055, dr.glass("waterdrop", (.80, .90, 1), 1.2), None, lambda u: 1 + .7 * u)
    fa._spray(ctx, r, (jet[-1][0], jet[-1][1], .04), .45, 36, .35, .8)
    ce._steam(ctx, [(X + .40, Y + .3, 1.12, .12)], 7, .20, (.25, .25, .26), .9, 2.4, 3, .3, "exhaustpuff")
    # neighbours looking in
    who = [(-.95, 3.9, -1.35, 0, ((.3, .4), (.3, .4))), (-.75, 5.2, -1.75, 1, ((.5, 1.4), (.5, 1.4))), (.2, 6.75, -2.7, 2, ((.2, .3), (1.5, .3))), (1.0, 6.95, -3.0, 4, ((.3, .4), (.3, .5))), (3.7, 6.3, 2.45, 3, ((.4, 1.8), (.3, .4))), (4.45, 4.9, 1.85, 5, ((.3, .3), (1.4, .4)))]
    for i, (x, y, a, c, ar) in enumerate(who):
        g_ = _worker((x, y, h(x, y) + .02), a + math.pi if False else a, c, .92 if i != 3 else .66, ar, True)
        dr.swing(g_, ctx, .05, .7, i * 1.3, 2)
    g_ = _worker((3.95, .95, h(3.95, .95)), 1.45, 6, .98, ((.9, .6), (.6, .9)), True)
    dr.swing(g_, ctx, .04, .9, 0, 2)
    st.light("SUN", (6, -6, 9), (0, 4, 0), 3.6, (1, .93, .80), .02)
    st.light("AREA", (-3.6, -5.2, 5), (0, 0, 1), 190, (.86, .93, 1), 3).visible_glossy = False
    if not door:
        st.camera((-.5, -8.0, 3.7), (.55, 1.9, 1.95), ctx.move, ctx.amount, F, 28, (1.6, 3, .5), 7)
    st.grade((.62, .70, .74), 22, 110, .30, .4, 1.2, .04)


def ly_door(ctx):
    """The pond nearly empty after 17 days: weed hangs from its rock wall, and in the wall stands a square, man-made doorway, black inside, with steps going down."""
    ly_pond(ctx, True)
    st.camera((-.5, -6.6, 6.6), (.75, 2.9, .15), ctx.move, ctx.amount, ctx.frames, 30, (1.7, 5, -.8), 7)


def ly_hill(ctx):
    """The hill cut open: giant caves side by side, each with its own shaft and its own pillars, thin walls between them and not one door from cave to cave. Tiny lamps, tiny workers, and baskets of rock going up."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(24)
    sky._daysky((.060, .110, .270), (1.0, .60, .34), .80, .55)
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
    y = CUT + .09 * de._waves(x, z, 3, 20, .8, 14) + DEEP * np.clip(s / .022, 0, 1)
    rock = de._tuff("redrock", (.095, .046, .028), (.310, .175, .108))
    de._grid("hillcut", np.stack([x, y, z], -1), None, rock)
    fine = _chiselled("smallcut", (.150, .080, .050), (.430, .265, .170))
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
    st.terrain("ledge", 26, 260, lambda x, y: (.05 * st.fbm(x, y, 1.2, 6, 3)) * (1 - _bump(x, y, -1.1, -2.5, 1.4)) if y < CUT + .3 else -.6, _get("ledgeearth", (.110, .060, .038), (.300, .190, .125), (.85, .98), 1.4, .8, 16), (0, -7))
    T = lambda x: float(top(x))
    grass = _get("villagegrass", (.050, .070, .020), (.190, .200, .075), (.85, .98), 1.4, .9, 22)
    shafts = [(cx + sd * w * .30, z0 + H * .8, z0, H, sd, cx, w) for cx, z0, w, H, sd in caves]
    st.terrain("hilltop", 46, 300, lambda x, y: T(x) + (.10 * st.fbm(x, y, 1.6, 5, 4) * min(1, max(0, y - CUT) * 1.5) + 1.9 * st.smooth((y - 5) / 14) if y > CUT - .1 else -.02), grass, (0, CUT + 23 - .12))
    bam = [_bamboo(r, "bam%d" % i) for i in range(2)]
    for i in range(34):
        x, y = r.uniform(-8, 10), r.uniform(3.6, 13)
        for o in bam[i % 2]:
            dr.copy(o, (x, y, T(x) + 1.9 * st.smooth((y - 5) / 14) - .05), (0, 0, i), r.uniform(.22, .36))
    # workers: a few kinds, copied small
    kinds = [_worker((0, 0, -60), 0, i, 1, a) for i, a in enumerate((((2.7, .7), (2.7, .7)), ((1.5, .5), (2.0, .7)), ((.4, .6), (.4, .6)), ((1.3, .8), (1.3, .8))))]
    wick = _get("basketwick", (.16, .085, .035), (.38, .230, .110), (.85, .97), 12, .6)
    o = st.lathe("smallbasket", [(0, 0), (.20, 0), (.30, .34), (.24, .46), (0, .52)], wick, 16, kinds[0])
    o.location = (0, .05, 1.86)

    def clone(src, loc, yaw, k):
        e = st.empty("tiny", loc)
        e.rotation_euler, e.scale = (0, 0, yaw), (k,) * 3

        def deep(a, p):
            for c in a.children:
                if c.hide_render:
                    continue
                q = c.copy()
                q.parent = p
                bpy.context.scene.collection.objects.link(q)
                deep(c, q)
        deep(src, e)
        return e
    lampglow = st.glow("roomlamp", (1, .62, .24), 11)
    cane = _get("cane", (.26, .19, .060), (.56, .45, .19), (.4, .65), 5, .2)
    k = .20
    for i, (sx, _, z0, H, sd, cx, w) in enumerate(shafts):
        a0, a1 = (cx - sd * w * .40, z0 + .02), (sx, T(sx) - .02)
        knee = (cx + sd * w * .22, z0 + H * .55)
        P = lambda u, a0=a0, a1=a1, kn=knee: (a0[0] + (kn[0] - a0[0]) * u * 2, a0[1] + (kn[1] - a0[1]) * u * 2) if u < .5 else (kn[0] + (a1[0] - kn[0]) * (u - .5) * 2, kn[1] + (a1[1] - kn[1]) * (u - .5) * 2)
        for j in range(44):                                   # the long stair
            p = P(j / 43)
            st.box("tread", (.075, .34, .05), (p[0], CUT + .55, p[1]), rock, .008)
        for j in range(5):                                    # carriers on the stair
            g = clone(kinds[0], (0, 0, 0), -sd * math.pi / 2 * -1, k)
            u0 = (j + .5) / 5
            for f in range(0, F + 3, 3):
                p = P(min(.999, (u0 + .035 * f / fps) % 1))
                g.location = (p[0], CUT + .55, p[1] + .03 + .008 * abs(math.sin(f * .4 + j)))
                g.keyframe_insert("location", frame=f)
        for j in range(5):
            x0 = cx + w * r.uniform(-.36, .36)
            g = clone(kinds[1 + j % 3], (x0, CUT + r.uniform(.6, 1.5), z0 + .02), r.choice((math.pi, 2.4, -2.4, .6)), k)
            dr.swing(g, ctx, .25, 2.0 + r.random(), j, 2, 4)
        for j, (lx, lz) in enumerate(((-.36, .03), (.36, .03), (.05, .03))):
            p = (cx + lx * w, CUT + 1.0 + .3 * j, z0 + lz + .05)
            dr.ball("lamp", .035, lampglow, p, None, 1.5, 10)
        q = st.light("POINT", (cx, CUT + .9, z0 + H * .35), (0, 0, 0), 85, (1, .70, .40), .25)
        q.visible_camera = q.visible_glossy = False
        q = st.light("POINT", (cx + sd * .2 * w, CUT + 1.0, z0 + H * .72), (0, 0, 0), 42, (1, .70, .40), .2)
        q.visible_camera = q.visible_glossy = False
        for j in range(4):
            g = clone(kinds[j % 4], (sx + r.uniform(.25, .9) * (-1) ** j, CUT + r.uniform(.3, 1.2), T(sx + .3) + .03), r.uniform(-2, 2), k)
        for s_ in (-1, 1):                                    # a little hoist over each shaft
            st.tube("hoistleg", [(sx + s_ * .26, CUT + .5, T(sx)), (sx + s_ * .13, CUT + .5, T(sx) + .32), (sx, CUT + .5, T(sx) + .62)], .018, cane)
    st.light("SUN", (-6, -5, 6), (0, 3, 3), 2.2, (1, .74, .50), .03)
    st.light("AREA", (-3.6, -5.0, 5.2), (0, .5, 1.6), 230, (1, .84, .66), 3.0).visible_glossy = False
    st.light("AREA", (5, -5.0, 6), (1.5, 2, 3), 260, (.60, .74, 1), 3.4).visible_glossy = False
    st.camera((-.5, -8.4, 3.2), (.55, 1.9, 3.65), ctx.move, ctx.amount, F, 27, (1.2, 2.2, 3), 8)
    st.grade((.60, .46, .40), 20, 90, .25, .5, 1.1, .06)


def ly_pots(ctx):
    """A lamp-lit dig on the cave floor: glazed clay pots two thousand years old half sunk in river mud, an archaeologist brushing one clean, and a board with the guesses pinned up: quarry, tomb, army camp."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(23)
    st.world_color((.018, .016, .018), .5)
    x, k = np.meshgrid(np.linspace(-6, 7.5, 320), np.linspace(0, 1, 260))
    z = -.3 + 9.5 * k
    _cut("backwall", np.stack([x, 6.8 - .9 * k + .06 * de._waves(x, z, 3), z], -1), np.stack([x, z], -1))
    _pier(-2.5, 4.9, 9.5, .60, 1.5, -.2)
    _pier(5.0, 4.6, 9.5, .60, 1.5, .3)
    PXX, PYY = 1.7, 1.75                                      # the dug square
    sq = lambda x, y: st.smooth((1.62 - max(abs(x - PXX), abs(y - PYY) * 1.12)) / .10)
    silt = _get("silt", (.090, .062, .042), (.270, .200, .140), (.6, .88), 1.3, .8, 14)
    fz = lambda x, y: (.07 * st.fbm(x, y, 1.4, 6, 4)) * (1 - _bump(x, y, -1.1, -2.5, 1.5)) - .30 * sq(x, y) + .03 * st.fbm(x, y, .5, 4, 7) * sq(x, y)
    st.terrain("siltfloor", 18, 420, fz, silt, (.6, 1.5))
    peg, line = gs._wood("pegwood", (.180, .110, .055), (.460, .320, .190)), _get("whitecord", (.56, .55, .50), (.82, .81, .76), (.7, .9), 8, .3)
    C = [(PXX - 1.75, PYY - 1.6), (PXX + 1.75, PYY - 1.6), (PXX + 1.75, PYY + 1.6), (PXX - 1.75, PYY + 1.6)]
    for i, (a, b) in enumerate(C):
        st.tube("peg", [(a, b, -.1), (a, b, .15), (a, b, .36)], .024, peg)
        c, d = C[(i + 1) % 4]
        st.tube("cord", [(a, b, .27), ((a + c) / 2, (b + d) / 2, .25), (c, d, .27)], .007, line)
    # glazed pots, some whole, some broken
    glaze = _get("oldglaze", (.075, .062, .022), (.300, .250, .110), (.16, .48), 2.0, .45, 14)
    clay = _get("potclay", (.170, .085, .048), (.400, .235, .145), (.75, .95), 2.4, .6, 16)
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
        import bmesh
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
    # archaeologist with a brush
    g = _worker((3.05, 3.45, -.02), .75, 4, .98, ((1.0, .5), (1.25, .35)), True)
    g.rotation_euler = (.52, 0, -.62)
    st.box("vest", (.40, .30, .46), (0, -.0, 1.22), _get("vestcanvas", (.150, .110, .050), (.360, .290, .160), (.85, .97), 5, .6, 24), .08, parent=g)
    st.lathe("hardhat", [(0, .165), (.09, .15), (.145, .08), (.155, 0), (.19, -.012), (.185, -.02), (0, -.02)], _get("hatwhite", (.60, .60, .58), (.84, .84, .82), (.25, .4), 3, .05), 34, g).location = (0, 0, 1.79)
    sh = [o for o in g.children if o.name.startswith("shoulder")][1]
    el = [c for c in sh.children if c.name.startswith("elbow")][0]
    st.tube("brush", [(0, 0, -.30), (0, -.05, -.42), (0, -.08, -.54)], .014, peg, el)
    st.lathe("bristles", [(0, 0), (.022, 0), (.034, -.09), (0, -.10)], line, 14, el).location = (0, -.08, -.54)
    for f in range(0, F + 2, 2):
        sh.rotation_euler = (-1.25 + .07 * math.sin(f / fps * 7), -.1 + .12 * math.sin(f / fps * 3.5), 0)
        sh.keyframe_insert("rotation_euler", frame=f)
    # the board of guesses
    BX, BY, BZ = 1.35, 5.0, 3.55
    wood, cork = gs._wood("oakdark", (.040, .022, .012), (.145, .084, .046)), _get("cork", (.230, .130, .062), (.480, .310, .170), (.85, .97), 9, .7, 40)
    st.box("board", (4.1, .08, 1.95), (BX, BY, BZ), cork, .01)
    for a, b, c, d in ((4.3, .12, 0, 1.0), (4.3, .12, 0, -1.0), (.12, 2.1, -2.1, 0), (.12, 2.1, 2.1, 0)):
        st.box("frame", (a, .14, b), (BX + c, BY - .01, BZ + d), wood, .015)
    for s in (-1, 1):
        st.box("boardleg", (.10, .10, 2.8), (BX + s * 1.8, BY + .06, 1.30), wood, .012, (0, s * .03, 0))
    paper, ink, pin = _get("notepaper", (.66, .62, .52), (.86, .83, .74), (.8, .95), 3, .15), _get("inkbrown", (.030, .018, .012), (.075, .048, .034), (.7, .9), 5, .1), _get("pinred", (.42, .02, .015), (.66, .05, .035), (.2, .35), 3, .05)
    for i, (dx, rot, word) in enumerate(((-1.30, .035, "QUARRY?"), (.0, -.025, "TOMB?"), (1.30, .02, "ARMY CAMP?"))):
        c = st.empty("card", (BX + dx, BY - .055, BZ - .04))
        c.rotation_euler = (0, rot, 0)
        st.box("sheet", (1.14, .012, 1.52), (0, 0, 0), paper, 0, parent=c)
        dr.ball("pin", .035, pin, (0, -.03, .68), c, 1, 14)
        wow._text(word, .185 if i < 2 else .150, ink, (0, -.012, -.62), parent=c, extrude=.002)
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
    # lamps, bucket, trowel
    black = _get("lampblack", (.012, .012, .012), (.04, .04, .04), (.4, .6), 3, .1)
    for x, y, zt, t in ((-.75, 3.6, 2.9, (1.7, 2.0, -.2)), (4.35, 2.9, 3.1, (1.7, 1.6, -.2))):
        for i in range(3):
            a = TAU * i / 3 + .4
            st.tube("tripod", [(x + .38 * math.cos(a), y + .38 * math.sin(a), 0), (x + .12 * math.cos(a), y + .12 * math.sin(a), .8), (x, y, 1.3)], .017, black)
        st.tube("mast", [(x, y, 1.2), (x, y, 2.0), (x, y, zt)], .020, black)
        st.box("lamphead", (.42, .14, .30), (x, y, zt + .1), black, .03, (-.5, 0, .7 if x < 1 else -.7))
        dr.ball("lampbulb", .09, st.glow("worklamp", (1, .88, .66), 16), (x + (.06 if x < 1 else -.06), y - .12, zt + .06), None, .9, 16)
        q = st.light("SPOT", (x, y - .2, zt), t, 620, (1, .84, .60), .12, 1.5, .7)
        q.visible_camera = False
    st.light("AREA", (1.35, 2.8, 5.6), (BX, BY, BZ), 150, (1, .90, .74), 1.6).visible_camera = False
    bk = st.lathe("bucket", [(0, 0), (.15, 0), (.20, .34), (.215, .35), (.19, .33), (.17, .26), (0, .26)], _get("bucketblue", (.018, .085, .200), (.050, .190, .380), (.4, .6), 4, .2), 34)
    bk.location = (3.85, 1.6, fz(3.85, 1.6))
    st.box("trowel", (.11, .20, .008), (.62, .35, fz(.62, .35) + .03), _get("bikesteel", (.40, .41, .42), (.66, .67, .68), (.15, .3), 5, .1, metallic=.9), .002, (0, 0, .7))
    st.tube("trowelgrip", [(.54, .44, .05), (.47, .52, .07), (.40, .60, .06)], .020, peg)
    st.light("AREA", (-3.6, -5.0, 4.8), (0, .5, 1.0), 210, (1, .88, .72), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.2, 5.6), (1.8, 2.4, 1.4), 230, (.58, .72, 1), 3.0).visible_glossy = False
    st.motes(90, ((-1.5, 5), (0, 5), (.3, 5)), .008, st.glow("dustgold", (1, .86, .62), 2.0), F, (.04, 0, .08), 5)
    st.camera((-.5, -7.6, 3.3), (.45, 1.6, 1.95), ctx.move, ctx.amount, F, 28, (1.8, 2, .2), 6)
    st.grade((.060, .044, .036), 10, 42, .10, .5, 1.05, .08)


ALL = (ly_pond, ly_door, ly_cave, ly_carve, ly_hill, ly_pots)
DAY = ((1, .95, .86), (.80, .90, 1), 1.0)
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
