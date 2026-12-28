"""Derinkuyu, the city under the houses. A cellar where the chickens keep vanishing into a crack, the whole city cut open under one small town, rooms lit by oil lamps, the rolling stone door, and the well that everybody used without knowing. Rock, plaster, wood and boulders are real scans or photographs; there are no made-up people."""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

import dressing as dr
import scans as sc
import scenes_falls as fa
import scenes_hell as hl
import scenes_longyou as ly
import scenes_meat as me
import scenes_nazca as nz
import scenes_stones as stones
import studio as st

TAU = math.tau
_get, _bump, _wood = fa._get, fa._bump, nz._wood


def _tuff(name="tuff", tone=(1.0, .86, .70), val=1.25, picks=1.0, soot=None, k=1.0, beds=0.0, soil=None):
    """Soft volcanic rock from photographs, scored all over by short pick strokes. soot: (from, to) heights where lamp smoke has blackened it. k: size of everything. beds: how strongly level layers show. soil: function(n, x) giving the height of the ground above, for a dark earth line."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
    noise = lambda scale, detail=8, v=pos, rough=.65: n.add("ShaderNodeTexNoise", {"Vector": v, "Scale": scale, "Detail": detail, "Roughness": rough}).outputs[0]
    big, fine = noise(.7 / k, 9), noise(5 / k, 8)
    c1, r1, d1 = sc.photo(n, "rock_face_03", .30 / k)
    c2, r2, d2 = sc.photo(n, "cliff_side", .36 / k, .8)
    f = sc._ramp(n, big, .42, .58)
    c, r, d = sc._mix(n, f, c1, c2), sc._mix(n, f, r1, r2), sc._mix(n, f, d1, d2)
    c = sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .55, "Value": val, "Color": c}).outputs[0], tone)
    s = n.add("ShaderNodeSeparateXYZ", {0: pos}).outputs
    if beds:
        band = noise(1.0, 7, n.add("ShaderNodeMapping", {"Vector": pos, "Scale": (.12 / k, .12 / k, 1.7 / k), "Rotation": (0, .04, 0)}).outputs[0])
        c = sc._mix(n, sc._ramp(n, band, .47, .60, 0, beds), c, sc._mul(n, c, (.56, .48, .42)))
        c = sc._mix(n, sc._ramp(n, band, .43, .34, 0, beds * .7), c, sc._mul(n, c, (1.40, 1.34, 1.24)))
    h = n.math("MULTIPLY", d, .9)
    if picks:                                                 # slanting strokes, each its own cell, laid in two directions
        warp = n.add("ShaderNodeVectorMath", {0: pos, 1: n.add("ShaderNodeVectorMath", {0: n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": 1.4 / k, "Detail": 3}).outputs["Color"], 1: (.35 * k,) * 3}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]
        cell = lambda turn: sc._ramp(n, n.add("ShaderNodeTexVoronoi", {"Vector": n.add("ShaderNodeMapping", {"Vector": warp, "Rotation": (turn * .8, turn, 0), "Scale": (15 / k, 15 / k, 3.4 / k)}).outputs[0], "Scale": 1.0}).outputs[0], .12, .62, 1, 0)
        cut = sc._mix(n, sc._ramp(n, big, .46, .54), cell(.62), cell(-.50))
        worn = sc._ramp(n, noise(1.1 / k, 6), .38, .56, .25, 1)
        cut = n.math("MULTIPLY", n.math("MULTIPLY", cut, worn), picks)
        c = sc._mix(n, n.math("MULTIPLY", cut, .42), c, sc._mul(n, c, (.46, .40, .36)))
        h = n.math("SUBTRACT", h, n.math("MULTIPLY", cut, .6))
    if soot:
        q = sc._ramp(n, n.math("ADD", s[2], n.math("MULTIPLY", n.math("SUBTRACT", big, .5), 2.2)), *soot, 0, .78)
        c = sc._mix(n, q, c, sc._mul(n, c, (.20, .17, .15)))
    if soil:
        q = sc._ramp(n, n.math("ADD", n.math("SUBTRACT", soil(n, s[0]), s[2]), n.math("MULTIPLY", n.math("SUBTRACT", fine, .5), .5)), .16, .36, 1, 0)
        c = sc._mix(n, q, c, sc._mul(n, sc.photo(n, "forest_ground_04", .8)[0], (.62, .46, .32)))
    n.link(c, b.inputs["Base Color"])
    n.link(sc._mix(n, .5, r, (.95, .95, .95, 1)), b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": h, "Strength": 1.0, "Distance": .06 * k}).outputs[0], b.inputs["Normal"])
    return m


def _floor(name="cityfloor", val=1.15, tone=(1.0, .80, .60)):
    """Trodden rock dust with grit."""
    return ly._mud(name, None, val, tone)


def _clay(i=0):
    return (nz._clay("redclay", (.95, .50, .34), 1.05, scale=1.6), nz._clay("paleclay", (1.0, .78, .58), 1.25, scale=1.4), nz._clay("darkclay", (.80, .46, .33), .72, scale=1.5))[i % 3]


def _jars(r, spots):
    """Storage jars with handles, some with a wooden lid. spots: (x, y, z, height)."""
    for i, (x, y, z, s) in enumerate(spots):
        w = r.uniform(.85, 1.12)
        prof = [(0, 0), (.15 * w, 0), (.17 * w, .02), (.31 * w, .20), (.36 * w, .42), (.335 * w, .60), (.24 * w, .74), (.145, .82), (.135, .88), (.165, .925), (.185, .935), (.18, .955), (.15, .95), (.115, .88), (.10, .70), (0, .60)]
        e = st.empty("jar", (x, y, z))
        e.scale, e.rotation_euler = (s,) * 3, (r.uniform(-.02, .02), r.uniform(-.02, .02), r.uniform(0, 6))
        o = st.lathe("storejar", prof, _clay(i), 60, e)
        for v in o.data.vertices:                             # thrown by hand, so never quite round
            q = 1 + .012 * math.sin(3 * math.atan2(v.co.y, v.co.x) + i) + .010 * st.fbm(v.co.x * 3, v.co.y * 3 + v.co.z * 2, 1, 3, i)
            v.co.x, v.co.y = v.co.x * q, v.co.y * q
        for t in (0, math.pi) if i % 2 == 0 else ():
            c, q = math.cos(t), math.sin(t)
            st.tube("jarear", [(c * .15, q * .15, .87), (c * .28, q * .28, .86), (c * .33, q * .33, .74), (c * .30, q * .30, .62)], .022, _clay(i), e)
        if i % 3 == 1:
            st.lathe("jarlid", [(0, .965), (.19, .962), (.195, .985), (.05, .99), (.04, 1.03), (0, 1.035)], _wood("darkwood", (.80, .60, .44), .5), 36, e)


def _hay(r, spots, h=lambda x, y: 0.0):
    """Loose straw: (x, y, spread, stalks)."""
    m = _get("straw", (.30, .195, .060), (.68, .50, .21), (.7, .9), 9, .4)
    v, f = [], []
    for x, y, s, n in spots:
        for _ in range(n):
            a, b = x + r.gauss(0, s), y + r.gauss(0, s * .7)
            d = math.hypot(a - x, (b - y) / .7) / s
            z = h(a, b) + .26 * s * math.exp(-d * d) * r.random() + .008
            t, L, p, w = r.uniform(0, TAU), r.uniform(.08, .26), r.gauss(0, .22), .0035
            dx, dy, q = math.cos(t) * L, math.sin(t) * L, len(v)
            v += [(a - dy / L * w, b + dx / L * w, z), (a + dy / L * w, b - dx / L * w, z), (a + dx + dy / L * w, b + dy - dx / L * w, z + p * L), (a + dx - dy / L * w, b + dy + dx / L * w, z + p * L), (a + dx * .5, b + dy * .5, z + p * L * .5 + .007)]
            f += [(q, q + 1, q + 4), (q + 1, q + 2, q + 4), (q + 2, q + 3, q + 4), (q + 3, q, q + 4)]
    return st.mesh_obj("hay", v, f, m, False)


def _plume(kind):
    """One material for every feather of a hen: colour from its own number, a pale edge and a dark quill."""
    name = "plume%d" % kind
    m = bpy.data.materials.get(name)
    if m:
        return m
    m, n, b = st.material(name)
    a, c = (((.060, .020, .008), (.40, .165, .055)), ((.30, .25, .18), (.72, .66, .55)), ((.012, .012, .014), (.085, .070, .060)))[kind]
    s = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeAttribute", attribute_name="fe").outputs["Vector"]}).outputs
    col = n.ramp(n.math("ADD", n.math("MULTIPLY", s[2], .65), n.math("MULTIPLY", s[1], .35)), [(.1, a), (.55, tuple((p + q) / 2 for p, q in zip(a, c))), (.95, c)])
    bars = n.math("MULTIPLY", n.math("ADD", .5, n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", s[1], 16)), .5)), .35)
    n.link(sc._mix(n, bars, col, sc._mul(n, col, (.35, .30, .28))), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .62
    b.inputs["Sheen Weight"].default_value = .25
    return m


def _hen(ctx, loc, yaw, k=1.3, seed=0, peck=True):
    """A hen with real rows of feathers laid over her."""
    g, r = me._hen(ctx, loc, yaw, k, seed, peck), random.Random(seed)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    kids = list(g.children) + [c for e in g.children for c in e.children]
    for o in [q for q in kids if q.type == "MESH" and q.name.split(".")[0] in ("feathers", "head")]:
        ev = o.evaluated_get(dg)
        me_ = ev.to_mesh()
        head = o.name.startswith("head")
        faces = [(p.center.copy(), p.normal.copy(), p.area) for p in me_.polygons]
        ev.to_mesh_clear()
        picks = r.choices(faces, [q[2] for q in faces], k=420 if head else 1500)
        v, f, at = [], [], []
        for c, no, _ in picks:
            if head and c.y < -.075 and c.z > .12:            # bare face
                continue
            back = Vector((0, .25, -1)) if head else Vector((0, 1, -.35 if c.y < .1 else .75))
            t = back - no * back.dot(no)
            if t.length < .05:
                continue
            t.normalize()
            s = no.cross(t)
            t = (t + s * r.gauss(0, .16)).normalized()
            s = no.cross(t)
            tail = max(0, min(1, (c.y - .17) / .12)) if not head else 0
            L = (.030 if head else .062) * r.uniform(.8, 1.2) * (1 + 1.1 * tail)
            w, q, u = L * .23 * (1 - .25 * tail), len(v), r.random()
            for j, (a, wd) in enumerate(((0, .45), (.35, 1.0), (.72, .92), (1.0, .30))):
                p = c + t * L * a + no * (.003 + .012 * (a - a * a) + .004 * a)
                for e_, up in ((-1, -.002), (0, .0025), (1, -.002)):
                    v.append(p + s * w * wd * e_ + no * up)
                    at.append((e_, a, u))
                if j:
                    n0 = q + 3 * (j - 1)
                    f += [(n0, n0 + 1, n0 + 4, n0 + 3), (n0 + 1, n0 + 2, n0 + 5, n0 + 4)]
        w = st.mesh_obj("plumage", [tuple(p) for p in v], f, _plume(seed % 3), True, o.parent)
        w.matrix_local = o.matrix_local.copy()
        w.data.attributes.new("fe", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [q for a in at for q in a])
    return g


def _nichecut(x, z, holes, seed=2):
    """How deep a wall is dug at (x, z). holes: (centre, foot, width, height, depth), round-topped."""
    y = np.zeros_like(x)
    for cx, cz, w, h, d in holes:
        top = cz + h - .45 * h * np.clip(np.abs(x - cx) / (w / 2), 0, 1.4) ** 2.6
        s = np.minimum(np.minimum(w / 2 - np.abs(x - cx), z - cz), top - z) + .012 * sc.waves(x, z, seed + 9, 14, 6, 30)
        y = np.maximum(y, d * np.clip(s / .05, 0, 1))
    return y


def _chamber(Yb, W=5.4, H=4.6, holes=(), seed=2, cx=.8, rock=None):
    """A room dug by hand: one rounded skin for walls and roof, and a back wall with niches and doorways."""
    rock = rock or _tuff("tuff", soot=(2.6, 5.4))
    a, y = np.meshgrid(np.linspace(-.05, math.pi + .05, 620), np.linspace(-9.5, Yb + .5, 520))
    ca, sa = np.cos(a), np.sin(a)
    sag = 1 + .035 * np.sin(y * .9 + seed) - .10 * np.clip((y - Yb + 1.2) / 1.2, 0, 1) ** 2
    X = cx - W * np.sign(ca) * np.abs(ca) ** .62 * sag
    Z = H * np.sign(sa) * np.abs(sa) ** .62 * sag
    q = .13 * sc.waves(a * 4.2, y, seed + 4, 30, .7, 14)
    sc.grid("vault", np.stack([X + q * ca, y, Z - q * sa], -1), None, rock)
    x, z = np.meshgrid(np.linspace(cx - W - .6, cx + W + .6, 760), np.linspace(-.1, H + .6, 400))
    sc.grid("backwall", np.stack([x, Yb + .12 * sc.waves(x, z, seed, 28, .8, 20) + _nichecut(x, z, holes, seed), z], -1), None, rock)
    fz = lambda x, y: (.045 * st.fbm(x, y, 1.1, 6, seed) + .012 * st.fbm(x, y, .3, 3, 5)) * (1 - _bump(x, y, -1.1, -2.4, 1.3))
    st.terrain("dirtfloor", 20, 420, fz, _floor(), (cx, 1.0))
    return fz


def _crumbs(r, n, spot, fz, k=(.25, 1.2), tone=(1.0, .82, .62)):
    """Broken rock on a floor, graded to the tuff."""
    src = sc.load("namaqualand_rocks_01", [f"namaqualand_rocks_01_{q}_LOD2" for q in "abcd"])
    sc.tint(src[0], tone, .60, .58)
    for i in range(n):
        x, y = spot(r)
        if math.hypot(x + 1.1, y + 2.5) > .95:
            sc.put(src[i % 4], (x, y, fz(x, y) - .012), (r.uniform(-.5, .5), r.uniform(-.5, .5), i), r.uniform(*k) * (1.9 if r.random() < .06 else 1))
    return src


def _oldwall():
    """Lime plaster over squared blocks: where it has come away the stones show."""
    m, n, b = st.material("oldwall")
    pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
    big = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": .62, "Detail": 10, "Roughness": .62}).outputs[0]
    run = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": pos, "Scale": (2.6, 2.6, .30)}).outputs[0], "Scale": 1.0, "Detail": 8, "Roughness": .66}).outputs[0]
    c1, r1, d1 = sc.photo(n, "worn_plaster_wall", .34)
    c2, r2, d2 = sc.photo(n, "large_sandstone_blocks_01", .40)
    c1 = sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .75, "Value": 1.45, "Color": c1}).outputs[0], (1.0, .80, .60))
    c2 = sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .7, "Value": .80, "Color": c2}).outputs[0], (1.0, .84, .66))
    bare = n.add("ShaderNodeAttribute", attribute_name="bare").outputs["Fac"]
    k = n.math("ADD", big, n.math("MULTIPLY", bare, .5))
    f = sc._ramp(n, k, .615, .635)
    lip = n.math("MULTIPLY", sc._ramp(n, k, .585, .615), n.math("SUBTRACT", 1.0, f))
    c = sc._mix(n, n.math("MULTIPLY", sc._ramp(n, run, .50, .68), .55), c1, sc._mul(n, c1, (.40, .35, .29)))
    c = sc._mix(n, n.math("MULTIPLY", lip, .55), c, (.62, .54, .42, 1))
    z = n.add("ShaderNodeSeparateXYZ", {0: pos}).outputs[2]
    foot = sc._ramp(n, n.math("ADD", z, n.math("MULTIPLY", run, .9)), .3, 1.1, .7, 0)
    c = sc._mix(n, f, c, c2)
    n.link(sc._mix(n, foot, c, sc._mul(n, c, (.38, .32, .27))), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .94
    h = n.math("ADD", sc._mix(n, f, n.math("MULTIPLY", d1, .4), n.math("MULTIPLY", d2, 1.0)), n.math("MULTIPLY", n.math("SUBTRACT", 1.0, f), 1.1))
    n.link(n.add("ShaderNodeBump", {"Height": h, "Strength": 1.0, "Distance": .045}).outputs[0], b.inputs["Normal"])
    return m


def _spill(ctx, p, target, power, col, size=.12, cone=1.0, soft=.5):
    q = st.light("SPOT", p, target, power, col, size, cone, soft)
    q.visible_camera = False
    return q


def der_house(ctx):
    """The cellar of a Turkish house in 1963, half way through being done up. show=chickens: hens file over the floor and slip one by one into a crack in the wall. show=hole: the crack broken open, dust still hanging, and a dark stair going down."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1963)
    hole = ctx.p.get("show", "chickens") == "hole"
    st.world_color((.030, .027, .024), .6)
    Y, HX = 3.6, 2.25
    x, z = np.meshgrid(np.linspace(-6, 9, 1000), np.linspace(-.05, 5.6, 460))
    n1 = sc.waves(x, z, 5, 26, 1.2, 26)
    blocky = .09 * np.sign(np.sin(z * 9.0)) * np.sign(np.sin(x * 5.2 + np.floor(z * 2.87) * 1.6))
    if hole:
        s = 1 - np.sqrt(((x - HX) / 1.05) ** 2 + ((z - 1.30) / 1.50) ** 2) + .14 * n1 + blocky
    else:
        s = (.20 - np.abs(x - HX - .17 * np.sin(z * 3.1) - .07 * np.sin(z * 9) - .03 * np.sin(z * 23)) * np.clip(1.0 + z * .26, 1, 3) - np.clip(z - .9, 0, 9) * .12) * 2.2 + .07 * n1
    WX, WZ, WW, WH = -1.75, 3.45, .50, .44
    win = (np.abs(x - WX) < WW) & (np.abs(z - WZ) < WH)
    y = Y + .055 * sc.waves(x, z, 3, 24, .8, 16) - (.05 if hole else .03) * np.clip(1 - np.abs(s) / .2, 0, 1)
    o = sc.grid("cellarwall", np.stack([x, y, z], -1), (s < 0) & ~win, _oldwall())
    bare = np.clip(1 + s / (.75 if hole else .55), 0, 1) - .10
    o.data.attributes.new("bare", "FLOAT", "POINT").data.foreach_set("value", bare.reshape(-1).astype("f"))
    rock = _tuff("tuff", soot=None)
    # broken edge of the wall, as thick as a forearm is long, then the passage dropping away in steps
    P, K = 120, 90
    t, u = np.meshgrid(np.linspace(0, TAU, P + 1), np.linspace(0, 1, K))
    wob = 1 + .10 * sc.waves(np.cos(t) * 2 + 5, np.sin(t) * 2 + u * 9, 4, 20, .8, 9) + .20 * np.clip(u / .06, 0, 1)
    down = 1.5 * np.clip(u - .12, 0, 1) ** 1.6
    X = HX + (1.06 if hole else .55) * wob * np.cos(t) - .7 * u * u
    Z = np.maximum(1.30 + (1.52 - .35 * np.clip(u * 3, 0, 1)) * wob * np.sin(t) - down, -.03 - np.floor(np.clip(u - .08, 0, 1) * 18) / 18 * 1.9)
    sc.grid("passage", np.stack([X, Y - .03 + 11 * u, Z], -1), None, _tuff("passagerock", (1.0, .80, .62), .55, 1.0))
    fz = lambda x, y: (.030 * st.fbm(x, y, .9, 6, 3) + .010 * st.fbm(x, y, .3, 3, 5)) * (1 - _bump(x, y, -1.1, -2.5, 1.2))
    st.terrain("cellarfloor", 18, 420, lambda x, y: fz(x, y) if y < Y + .1 else -6, _floor("cellarearth", .95, (1.0, .76, .56)), (.7, -.5))
    beam, plank = _wood("roofbeam", (.80, .60, .44), .50), _wood("ceilingboard", (.78, .58, .42), .42)
    for i in range(6):
        q = 2.9 - 1.5 * i
        st.tube("beam", [(-7, q, 4.72), (-2, q + .02, 4.66), (3, q - .02, 4.68), (10, q, 4.72)], .135, beam)
    for i in range(46):
        st.box("board", (.36, 12, .05), (-7 + .365 * i, -1.5, 4.88 + r.uniform(-.008, .008)), plank, .008, (0, r.uniform(-.01, .01), 0))
    for bx, bz, sx, sz in ((0, WH, 2 * WW + .3, .14), (0, -WH - .02, 2 * WW + .4, .10), (-WW, 0, .10, 2 * WH), (WW, 0, .10, 2 * WH), (0, 0, .045, 2 * WH), (0, .02, 2 * WW, .045)):
        st.box("frame", (sx, .26, sz), (WX + bx, Y + .02, WZ + bz), beam, .01)
    st.box("outside", (2.2, .05, 2.0), (WX, Y + 1.0, WZ), st.glow("daywindow", (.86, .93, 1), 3.2), 0)
    ly._beam((WX - .3, Y - .02, WZ + .15), (1.0, .2, 0), .42, .85, (1, .92, .78), .085)
    _spill(ctx, (WX - .75, Y + .65, WZ + .75), (1.1, .4, 0), 2600, (1, .90, .74), .10, .55, .3)
    # what stands about in a cellar
    st.box("shelf", (1.9, .34, .06), (-1.6, Y - .22, 2.25), beam, .01)
    for q in (-2.35, -.85):
        st.tube("bracket", [(q, Y - .02, 1.95), (q, Y - .16, 2.08), (q, Y - .34, 2.21)], .024, beam)
    _jars(r, [(-2.25, Y - .26, 2.28, .48), (-1.78, Y - .24, 2.28, .34), (-1.32, Y - .26, 2.28, .44), (-.95, Y - .24, 2.28, .30), (-.85, 3.05, 0, .86), (-1.55, 2.95, 0, 1.12), (4.55, 2.9, 0, 1.15), (3.95, 3.05, 0, .72)])
    for q in sc.load("wooden_crate_02", ["wooden_crate_02_crate", "wooden_crate_02_lid"]):
        sc.put(q, (3.55, 1.95, 0 if q.name.endswith("crate") else .42 * 1.3), (0, 0, .35), 1.3)
    for s_ in (-.20, .20):
        st.tube("ladder", [(.35 + s_, 2.7, 0), (.40 + s_, 3.05, 1.7), (.45 + s_, 3.42, 3.4)], .030, _wood("ladderwood", (1.0, .78, .56), .8))
    for i in range(10):
        q = (i + .6) / 10.4
        st.tube("rung", [(.15 + .1 * q, 2.7 + .72 * q, 3.4 * q), (.35 + .1 * q, 2.7 + .72 * q, 3.4 * q), (.55 + .1 * q, 2.7 + .72 * q, 3.4 * q)], .019, beam)
    iron = hl._metal("tooliron", (.7, .70, .72), .7, .4, shine=.8)
    st.tube("shovelshaft", [(3.18, 3.15, .30), (3.22, 3.32, 1.0), (3.25, 3.46, 1.65)], .021, beam)
    e = st.empty("shovel", (3.16, 3.09, .16))
    e.rotation_euler = (-.22, 0, .1)
    st.lathe("blade", [(0, -.16), (.085, -.12), (.115, .02), (.105, .16), (.02, .19), (.02, .30)], iron, 24, e).scale = (1, .16, 1)
    ham = sc.load("cross_pein_hammer", ["cross_pein_hammer"])[0]
    sc.put(ham, (1.35, 1.35, fz(1.35, 1.35) + .05), (0, math.pi / 2, .5), 2.2)
    src = _crumbs(r, 260 if hole else 70, lambda r: (HX + r.gauss(0, 1.0 if hole else .5), Y - .15 - abs(r.gauss(0, .75 if hole else .30))), fz, (.3, 1.5))
    _crumbs(r, 90, lambda r: (r.uniform(-4, 5), r.uniform(-3, 3.4)), fz, (.12, .45))
    if hole:
        block = _tuff("wallblock", (1.0, .82, .62), .95, .3)
        for i in range(17):                                   # the stones he pulled out
            a, b = HX + r.choice((-1, 1)) * r.uniform(.55, 1.6), Y - r.uniform(.25, 1.5)
            q = (r.uniform(.26, .42), r.uniform(.20, .28), r.uniform(.16, .22))
            o = st.box("pulledblock", q, (a, b, fz(a, b) + q[2] * .42), block, .025, (r.uniform(-.25, .25), r.uniform(-.25, .25), r.uniform(0, 3)))
        ly._lantern(ctx, (1.30, 2.45, fz(1.3, 2.45)), .6, 2.6, 46, 2, .14)
        ly._lantern(ctx, (HX - .55, Y + 5.2, -.62), 1.6, 2.2, 22, 4, .14)     # one already set on the stair
        for y_, z_, p in ((13.2, .1, 14),):
            q = st.light("POINT", (HX - .3, y_, z_), (0, 0, 0), p, (1, .60, .26), .15)
            q.visible_camera = q.visible_glossy = False

        def place(i, t):
            q = (t * .16 + i * .137) % 1
            return HX - 1.2 + 2.4 * ((i * .618) % 1) + .3 * q, Y - .3 - .9 * q * ((i * .37) % 1), .25 + 1.6 * q, .5 + .9 * q, .10 * math.sin(math.pi * q)
        stones._dirt(ctx, 16, place, .9, ((.44, .34, .24), (.72, .60, .46)), 5)
        _hen(ctx, (HX + .1, Y - .95, fz(HX, Y - 1)), .55, 1.35, 1, True)
        _hen(ctx, (3.35, .95, 0), 2.3, 1.35, 0, True)
    else:
        for i in range(4):                                    # hens walking into the crack
            t0 = i * .27 + .02
            e = _hen(ctx, (0, 0, 0), 0, 1.35, i, False)
            for f in range(0, F + 2, 2):
                u = max(-.35, f / F * .62 - t0 + .46)
                a, b = Vector((-.55, .55, 0)), Vector((HX - .05, Y + .7, 0))
                p = a.lerp(b, u) + Vector((.45 * math.sin(max(0, min(1, u)) * math.pi), 0, 0))
                e.location = (p.x, p.y, -50 if u > 1 else fz(p.x, p.y) + .04 * abs(math.sin(f / fps * 7 + i)))
                e.rotation_euler = (0, 0, math.atan2(b.x - a.x, -(b.y - a.y)) + .10 * math.sin(f / fps * 7 + i))
                e.keyframe_insert("location", frame=f)
                e.keyframe_insert("rotation_euler", frame=f)
        _hen(ctx, (3.0, .85, 0), -1.0, 1.35, 7, True)
        ly._lantern(ctx, (3.50, 1.92, .454 * 1.3), .6, 2.2, 22, 2, .12)
        q = st.light("POINT", (HX, Y + 2.2, .9), (0, 0, 0), 7, (1, .74, .50), .2)
        q.visible_camera = q.visible_glossy = False
    _hay(r, [(3.1, .9, .55, 500), (.6, 1.6, .8, 160)], fz)
    q = st.light("AREA", (HX - 1.4, .9, 4.4), (HX - .3, Y, 1.0), 95, (1, .86, .66), 1.6)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -4.8, 4.2), (-.2, .2, .8), 150, (1, .88, .70), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -3.8, 4.3), (1.6, 1.6, 1.4), 120, (.62, .76, 1), 2.8).visible_glossy = False
    st.motes(130, ((-2.5, 4), (-1, 3.4), (.3, 4.0)), .006, st.glow("dustgold", (1, .86, .62), 1.8), F, (.03, 0, .04), 5)
    st.camera((-.5, -7.6, 2.4), (.40, 1.5, 2.05), ctx.move, ctx.amount, F, 30, (1.8, 2.4, 1.3), 6)
    st.grade((.085, .068, .050), 10, 42, .10, .5, 1.05, .16)


def der_city(ctx):
    """The city cut open: 18 floors of dug rooms, stairs and shafts under one small town at dusk, a lamp in nearly every room, and one well running the whole way down with a bucket climbing it."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(18)
    sc.mood("night", (1, 4, 3), None, .8)
    CUT, TOP, L, DEEP = 2.0, 6.75, 18, .85
    X0, X1 = -4.6, 6.6
    top = lambda x: TOP + .10 * np.sin(x * .9) + .05 * np.sin(x * 2.3 + 1)
    dz = (TOP - .55) / L
    WELL, AIR = 1.12, (-1.75, 3.55)
    rooms, tunnels = [], []
    for j in range(L):                                        # floor plan, never crossing a shaft
        z0, x = .18 + dz * j, X0 + r.uniform(0, .4)
        while x < X1 - .2:
            w = r.choice((.24, .30, .38, .46, .62))
            if not any(x - .06 < s < x + w + .06 for s in (WELL, *AIR)):
                rooms.append((x + w / 2, z0, w, dz * r.uniform(.68, .78), j))
                gap = r.uniform(.10, .24)
                if r.random() < .35:
                    tunnels.append((x + w - .05, z0 + .075, x + w + gap + .05, z0 + .075, .060))
                x += w + gap
            else:
                x += .08
        for _ in range(2):                                    # sloping stairs to the floor above
            a = r.uniform(X0 + .3, X1 - .6)
            b = a + r.choice((-1, 1)) * r.uniform(.28, .45)
            if j < L - 1 and not any(min(a, b) - .09 < s < max(a, b) + .09 for s in (WELL, *AIR)):
                tunnels.append((a, z0 + .09, b, z0 + dz + .09, .058))
    x, z = np.meshgrid(np.linspace(X0 - 2.2, X1 + 2.4, 2300), np.linspace(0, 1, 1250))
    z = -.4 + z * (top(x) + .4)
    n1 = sc.waves(x, z, 8, 22, 3, 45)
    s = np.full_like(x, -9.0)
    for cx, cz, w, h, _ in rooms:
        i0, i1 = np.searchsorted(x[0], (cx - w / 2 - .1, cx + w / 2 + .1))
        q = (slice(None), slice(i0, i1))
        t = cz + h - .42 * h * np.clip(np.abs(x[q] - cx) / (w / 2), 0, 1.5) ** 3
        s[q] = np.maximum(s[q], np.minimum(np.minimum(w / 2 - np.abs(x[q] - cx), z[q] - cz), t - z[q]))
    for ax, az, bx, bz, w in tunnels:
        i0, i1 = np.searchsorted(x[0], (min(ax, bx) - .2, max(ax, bx) + .2))
        q = (slice(None), slice(i0, i1))
        px, pz = bx - ax, bz - az
        u = np.clip(((x[q] - ax) * px + (z[q] - az) * pz) / (px * px + pz * pz), 0, 1)
        s[q] = np.maximum(s[q], w - np.hypot(x[q] - ax - u * px, (z[q] - az - u * pz) * (.8 if pz < .01 else 1)))
    shaft = np.minimum(.062 - np.abs(x - WELL), z - .02)
    for a in AIR:
        shaft = np.maximum(shaft, np.minimum(.036 - np.abs(x - a), z - .5))
    s = np.maximum(s, shaft) + .006 * n1
    y = CUT + .13 * sc.waves(x * .8, z * 1.5, 3, 26, .8, 26) + DEEP * np.clip(s / .014, 0, 1)
    ground = lambda n, X: n.math("ADD", n.math("ADD", TOP, n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", X, .9)), .10)), n.math("MULTIPLY", n.math("SINE", n.math("ADD", n.math("MULTIPLY", X, 2.3), 1.0)), .05))
    sc.grid("citycut", np.stack([x, y, z], -1), None, _tuff("citytuff", (1.0, .82, .64), 1.25, .45, None, .55, .6, ground))
    fz = lambda x, y: (.05 * st.fbm(x, y, 1.2, 6, 3)) * (1 - _bump(x, y, -1.1, -2.5, 1.4))
    st.terrain("ledge", 26, 300, lambda x, y: fz(x, y) if y < CUT + .3 else -.6, _floor("ledgeearth", .95, (1.0, .76, .56)), (0, -7))
    _crumbs(r, 260, lambda r: (r.uniform(-5, 7.5), CUT - .10 - abs(r.gauss(0, .6))), fz, (.3, 1.5))
    _crumbs(r, 90, lambda r: (r.uniform(-4, 6), r.uniform(-4.5, 1.5)), fz, (.15, .7))
    T = lambda x: float(top(x))
    H0 = lambda x, y: T(x) + .10 * st.fbm(x, y, 1.6, 5, 4) * min(1, max(0, y - CUT) * 1.5)
    st.terrain("plateau", 60, 320, lambda x, y: H0(x, y) if y > CUT - .1 else T(x) - .03, hl._desert("steppe", tone=(.86, .76, .52), val=.62), (0, CUT + 30 - .12))
    stones._range((.86, .72, .74), .62, 70, 10, 9)
    # a lamp in nearly every room, and what people left in them
    lamp, straw = st.glow("roomlamp", (1, .62, .24), 14), _get("strawbed", (.30, .190, .050), (.66, .48, .18), (.85, .98), 6, .8, 26)
    shown = [q for q in rooms if -3.4 < q[0] < 5.0]
    jar = [dr.hide(st.lathe("tinyjar", [(0, 0), (.030, 0), (.058, .035), (.066, .080), (.050, .115), (.028, .135), (.036, .152), (0, .148)], _clay(i), 18)) for i in range(3)]
    dark = _wood("darkwood", (.80, .60, .44), .5)
    for i, (cx, cz, w, h, j) in enumerate(shown):
        fy = CUT + .42
        if r.random() < .84:
            lx = cx + r.uniform(-.28, .28) * w
            dr.ball("lampdot", .010, lamp, (lx, CUT + .50, cz + h * .60), None, 1.4, 8)
            q = st.light("POINT", (lx, CUT + .34, cz + h * .62), (0, 0, 0), .8 + 2.3 * w, (1, .60, .26), .05)
            q.visible_camera = q.visible_glossy = False
            e0, ph, sp = q.data.energy, r.uniform(0, 6), r.uniform(4, 7)
            for f in range(0, F + 6, 6):
                q.data.energy = e0 * (1 + .16 * math.sin(f / fps * sp + ph) + .06 * math.sin(f / fps * 11 + ph))
                q.data.keyframe_insert("energy", frame=f)
        for q in range(max(1, int(w / .13))):
            px, job = cx + r.uniform(-.40, .40) * w, r.random()
            if job < .55:
                dr.copy(jar[r.randrange(3)], (px, fy + r.uniform(-.1, .25), cz), (0, 0, r.uniform(0, 6)), r.uniform(.6, 1.05))
            elif job < .70:
                st.box("pallet", (.15, .10, .020), (px, fy, cz + .012), straw, .006)
            elif job < .85:
                st.box("bench", (.14, .05, .045), (px, fy + .1, cz + .022), bpy.data.materials["citytuff"], .006)
            elif w > .5:
                for s_ in (-.02, .02):
                    st.tube("tinyladder", [(px + s_, fy - .05, cz), (px + s_, fy + .05, cz + h * .4), (px + s_, fy + .16, cz + h * .86)], .0035, dark)
                for q_ in range(5):
                    st.box("tinyrung", (.044, .005, .005), (px, fy - .05 + .21 * (q_ + .6) / 5.4, cz + h * .86 * (q_ + .6) / 5.4), dark, 0)
    for ax, az, bx, bz, w in tunnels:                         # treads in the stairs
        if abs(bz - az) > .1 and -3.4 < ax < 5:
            for q in range(9):
                u = (q + .5) / 9
                st.box("tread", (abs(bx - ax) / 9, .30, .016), (ax + (bx - ax) * u, CUT + .30, az + (bz - az) * u - .050), bpy.data.materials["citytuff"], .003)
    rope = _get("ropehemp", (.20, .14, .07), (.42, .32, .18), (.85, .97), 20, .4)
    B = st.lathe("pail", [(0, 0), (.030, 0), (.040, .062), (.036, .062), (0, .02)], dark, 18)
    R_ = st.box("wellrope", (.006, .006, 1), (0, 0, 0), rope, 0)
    for f in range(0, F + 2, 2):                              # the bucket climbs past every floor
        zb = .20 + (TOP - .3) * min(1, .08 + .86 * f / F)
        B.location = (WELL, CUT + .12, zb)
        R_.location, R_.scale = (WELL, CUT + .12, (zb + TOP + .40) / 2), (1, 1, max(.01, TOP + .40 - zb))
        for o, p in ((B, "location"), (R_, "location"), (R_, "scale")):
            o.keyframe_insert(p, frame=f)
    st.box("wellwater", (.12, .5, .10), (WELL, CUT + .20, .06), _get("wellwater", (.010, .030, .040), (.020, .050, .065), (.03, .06), 3, .1), 0)
    for i in range(9):
        q = st.light("POINT", (WELL, CUT + .05, .7 + .68 * i), (0, 0, 0), .8, (1, .72, .44), .03)
        q.visible_camera = q.visible_glossy = False
    # the town on top
    wall = [nz._clay("townwall%d" % i, c, v, "aerial_sand", 1.6) for i, (c, v) in enumerate((((1.0, .80, .60), .95), ((.95, .72, .54), .75), ((1.0, .88, .72), 1.15)))]
    lit, dim = st.glow("windowlit", (1, .60, .25), 6.0), _get("windowdark", (.012, .013, .016), (.030, .032, .040), (.15, .3), 3, .1)
    tile = nz._clay("rooftile", (.90, .44, .30), .75, "aerial_sand", 2.4)
    for i in range(46):
        row = i % 3
        x_, y_ = -6.0 + .30 * i + r.uniform(-.08, .08), CUT + (.55, 1.35, 2.5)[row] + r.uniform(-.1, .1)
        if abs(x_ - WELL) < .46 and row == 0:
            continue
        w, d, h, z0 = r.uniform(.42, .66), .50, r.uniform(.30, .52) * (1.25 if row else 1), H0(x_, y_) - .03
        st.box("townhouse", (w, d, h), (x_, y_ + .1, z0 + h / 2), wall[i % 3], .012, (0, 0, r.uniform(-.06, .06)))
        if r.random() < .45:
            a, b, c_ = w / 2 + .04, d / 2 + .04, z0 + h
            st.mesh_obj("townroof", [(x_ - a, y_ + .1 - b, c_), (x_ + a, y_ + .1 - b, c_), (x_ + a, y_ + .1 + b, c_), (x_ - a, y_ + .1 + b, c_), (x_ - a, y_ + .1, c_ + .15), (x_ + a, y_ + .1, c_ + .15)], [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], tile, False)
        else:
            for q in range(5):
                st.tube("roofpole", [(x_ + w * (q / 4 - .5) * .8, y_ - .24, z0 + h - .05), (x_ + w * (q / 4 - .5) * .8, y_, z0 + h - .05), (x_ + w * (q / 4 - .5) * .8, y_ + .2, z0 + h - .05)], .011, dark)
            st.box("parapet", (w + .03, d + .03, .035), (x_, y_ + .1, z0 + h + .015), wall[(i + 1) % 3], .006)
        for q in (-.25, .25):
            st.box("townwindow", (.065, .02, .095), (x_ + q * w, y_ + .1 - d / 2 - .004, z0 + h * .56), lit if r.random() < .5 else dim, 0)
    # the well head
    z0 = T(WELL) - .02
    for j in range(3):
        for i in range(10):
            a = TAU * (i + .5 * (j % 2)) / 10
            st.box("wellstone", (.078, .045, .042), (WELL + .125 * math.cos(a), CUT + .14 + .125 * math.sin(a), z0 + .02 + .043 * j), wall[2], .008, (0, 0, a + math.pi / 2))
    for q in (-.18, .18):
        st.box("wellpost", (.028, .028, .46), (WELL + q, CUT + .14, z0 + .23), dark, .003)
    st.tube("wellbar", [(WELL - .22, CUT + .14, z0 + .43), (WELL, CUT + .14, z0 + .43), (WELL + .22, CUT + .14, z0 + .43)], .018, dark)
    st.light("AREA", (-3.4, -4.8, 4.8), (-.6, -1.0, .6), 200, (1, .84, .64), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.8, 6.4), (1.4, 1.8, 4.6), 260, (.50, .66, 1), 3.4).visible_glossy = False
    st.camera((-.5, -8.8, 3.4), (.55, 1.9, 3.95), ctx.move, ctx.amount, F, 26, (1.4, 2.0, 3.4), 9)
    sc.finish("night", .18, -.35)


def der_life(ctx):
    """Everyday life underground, just as everyone has stepped out: a big hand-dug hall, oil lamps in its niches, a clay oven glowing in the floor with flat bread beside it, a stone vat full of grapes, benches cut from the rock like a schoolroom, and hay for the cattle."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(20000)
    st.world_color((.022, .017, .013), .5)
    lamps = [(-1.75, 2.0, .50, .60, .32), (.05, 2.35, .46, .56, .32), (3.05, 2.45, .46, .58, .32), (-.85, 1.20, .42, .50, .28), (4.75, 2.35, .42, .54, .3)]
    fz = _chamber(4.4, 5.4, 4.7, lamps + [(1.55, -.1, 1.20, 2.25, 5.0), (4.45, -.1, 1.0, 1.85, 3.4), (-3.3, -.1, 1.1, 1.95, 3.2)], 6)
    for i, (x, z, w, h, d) in enumerate(lamps):
        ly._oil(ctx, (x, 4.52, z + .03), 24, i)
    for i, (x, y, z, p) in enumerate(((1.75, 7.4, 1.5, 60), (4.6, 6.6, 1.2, 30), (-3.4, 6.4, 1.3, 30))):
        q = st.light("POINT", (x, y, z), (0, 0, 0), p, (1, .60, .26), .15)
        q.visible_camera = q.visible_glossy = False
    rock = bpy.data.materials["tuff"]
    for i in range(7):                                        # steps climbing away through the middle doorway
        st.box("step", (1.3, .42, .22), (1.55, 5.2 + .40 * i, .02 + .20 * i), rock, .03)
    a, z = np.meshgrid(np.linspace(0, TAU, 90), np.linspace(-.1, 4.6, 120))     # a pillar left standing
    w = .40 + .55 * np.abs(z / 2.3 - 1) ** 4 * (z > 2.3) + .16 * np.clip((.5 - z) / .5, 0, 1) ** 2 + .035 * sc.waves(np.cos(a) * 2, z + np.sin(a) * 2, 3, 20, 1, 12)
    sc.grid("pillar", np.stack([3.75 + w * np.cos(a), 2.5 + w * np.sin(a), z], -1), None, rock)
    # oven in the floor
    TX, TY = .30, 1.75
    clay = _clay(0)
    st.lathe("tandoor", [(.70, -.05), (.67, .10), (.58, .22), (.46, .27), (.38, .26), (.345, .20), (.36, .0), (.36, -.2)], clay, 72).location = (TX, TY, 0)
    sc.fire(ctx, [(TX + dx, TY + dy, .02, h) for dx, dy, h in ((-.12, .05, .40), (.10, -.03, .48), (.0, .12, .36))], 4, 1.0, .1, .9)
    for i in range(26):
        q, u = r.uniform(0, TAU), .30 * r.random() ** .5
        o = st.rock("coal", (.05, .05, .04), _get("coalglow", (.02, .012, .010), (.05, .03, .02), (.8, .95), 5, .6), i, 2, .4)
        o.location = (TX + u * math.cos(q), TY + u * math.sin(q), .05)
    hl._glowlamp(ctx, (TX, TY, .45), 62, .30, 2, (1, .44, .14), .14)
    sc.steam(ctx, (TX, TY, .5), 4, .8, 1.6, .14, 3, .10, (.80, .68, .56))
    bread = nz._clay("flatbread", (1.0, .70, .40), 1.35, "aerial_sand", 3.0)
    st.lathe("breadboard", [(0, 0), (.36, 0), (.37, .03), (.36, .055), (0, .055)], _wood("darkwood", (.80, .60, .44), .5), 48).location = (TX + 1.02, TY - .30, .02)
    for i in range(6):
        o = st.lathe("lavash", [(0, .010), (.12, .016), (.22, .020), (.255, .010), (.24, 0), (0, 0)], bread, 48)
        for v in o.data.vertices:
            v.co.z += .014 * st.fbm(v.co.x, v.co.y, .10, 3, i)
        o.location, o.rotation_euler = (TX + 1.02 + r.uniform(-.03, .03), TY - .30 + r.uniform(-.02, .02), .085 + .022 * i), (0, 0, i)
    # wine: a vat cut from rock, full of grapes, dripping into a bowl
    VX, VY = 2.55, 3.0
    vat = st.lathe("vat", [(.86, -.05), (.90, .30), (.88, .56), (.84, .62), (.74, .62), (.70, .56), (.69, .30), (0, .30)], _tuff("vatrock", (1.0, .82, .63), 1.0, .8), 90)
    for v in vat.data.vertices:
        q = 1 + .03 * st.fbm(v.co.x * 2, v.co.y * 2 + v.co.z, 1, 4, 4)
        v.co.x, v.co.y = v.co.x * q, v.co.y * q
    vat.location = (VX, VY, 0)
    grape = _get("grape", (.030, .008, .030), (.115, .026, .075), (.16, .34), 9, .1)
    gb = dr.hide(dr.ball("grapeball", .036, grape, (0, 0, 0), None, 1.12, 14))
    for i in range(700):
        a_, q = r.uniform(0, TAU), .69 * r.random() ** .5
        dr.copy(gb, (VX + q * math.cos(a_), VY + q * math.sin(a_), .50 + .13 * (1 - (q / .69) ** 2) * r.random() + .02 * r.random()), (r.uniform(0, 3), r.uniform(0, 3), 0), r.uniform(.8, 1.2))
    for i in range(16):
        q, u = r.uniform(0, TAU), r.uniform(1.0, 1.35)
        dr.copy(gb, (VX + u * math.cos(q), VY - abs(u * math.sin(q)), .04), (0, 0, 0), 1)
    st.tube("spout", [(VX - .30, VY - .78, .36), (VX - .34, VY - .95, .32), (VX - .36, VY - 1.06, .29)], .055, bpy.data.materials["vatrock"])
    juice = _get("juice", (.050, .004, .014), (.080, .008, .022), (.04, .08), 3, .05)
    st.tube("winestream", [(VX - .36, VY - 1.08, .29), (VX - .37, VY - 1.13, .20), (VX - .37, VY - 1.14, .08)], .010, juice)
    st.lathe("winebowl", [(0, 0), (.14, 0), (.24, .10), (.26, .15), (.235, .15), (.20, .09), (0, .04)], _clay(1), 48).location = (VX - .37, VY - 1.14, 0)
    st.lathe("wine", [(0, .098), (.205, .098)], juice, 36).location = (VX - .37, VY - 1.14, 0)
    # benches for lessons, cut in one piece with the floor
    for i, (y_, x_) in enumerate(((3.5, -1.55), (2.75, -1.75), (2.0, -1.95))):
        st.box("bench", (1.3, .30, .40), (x_, y_, .16), rock, .05, (0, 0, .06))
    _jars(r, [(-.45, 3.8, 0, 1.12), (.12, 3.95, 0, .92), (.68, 3.8, 0, 1.10), (-.25, 3.2, 0, .55), (3.45, 3.95, 0, .95)])
    manger = _wood("manger", (.95, .72, .52), .7)
    for x_ in (2.15, 3.75):
        st.box("mangerend", (.06, .60, .55), (x_, .55, .30), manger, .01)
    for y_, t in ((.28, -.18), (.82, .18)):
        st.box("mangerside", (1.6, .05, .42), (2.95, y_, .34), manger, .01, (t, 0, 0))
    _hay(r, [(2.95, .55, .40, 1900), (2.7, -.15, .55, 600), (1.9, .5, .7, 200)], lambda x, y: .34 if abs(x - 2.95) < .78 and abs(y - .55) < .28 else fz(x, y))
    _crumbs(r, 120, lambda r: (r.uniform(-4.4, 6), r.uniform(-4, 4.2)), fz, (.12, .5))
    q = st.light("AREA", (1.2, -.6, 4.2), (1.6, 2.4, .5), 95, (1, .84, .62), .9)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.0, -4.6, 3.6), (-.6, -.6, .8), 130, (1, .84, .62), 1.8).visible_glossy = False
    st.light("AREA", (4.4, -3.8, 3.7), (1.6, 1.8, 1.2), 110, (.56, .70, 1), 2.4).visible_glossy = False
    st.motes(120, ((-3, 5), (-1, 4), (.3, 4)), .006, st.glow("dustgold", (1, .78, .45), 1.8), F, (.02, 0, .04), 5)
    st.camera((-.5, -7.6, 2.5), (.50, 1.6, 2.05), ctx.move, ctx.amount, F, 29, (1.5, 2.2, 1.2), 6)
    st.grade((.070, .050, .034), 9, 42, .10, .5, 1.1, .20)


def der_door(ctx):
    """Trouble above: a half-ton wheel of stone grinds across a low doorway. Beyond it torchlight is coming down the tunnel; as the stone rolls home the light is cut off until only the small round hole in its middle still glows."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(500)
    st.world_color((.020, .015, .012), .5)
    DX, DW, DH, YB = 1.55, 1.70, 2.35, 3.7
    fz = _chamber(YB, 5.4, 4.3, [(DX, -.1, DW, DH, 3.0), (-1.75, 1.65, .52, .62, .32), (3.9, 2.55, .46, .56, .3)], 12)
    rock = bpy.data.materials["tuff"]
    # raiders' torches nobody sees, only their light on the tunnel walls, coming nearer
    for i in range(2):
        q = st.light("POINT", (DX, 6.0, 1.4), (0, 0, 0), 100, (1, .52, .18), .12)
        q.visible_camera = q.visible_glossy = False
        for f in range(0, F + 2, 2):
            t = f / fps
            q.location = (DX + (-.35, .4)[i] + .10 * math.sin(t * 3 + i), 6.4 - .5 * f / F, 1.35 + .10 * math.sin(t * 5 + 2 * i))
            q.data.energy = (70 + 90 * f / F) * (1 + .18 * math.sin(t * 9 + i * 2) + .10 * math.sin(t * 17 + i))
            q.keyframe_insert("location", frame=f)
            q.data.keyframe_insert("energy", frame=f)
    # the millstone
    R, WY = 1.36, YB - .46
    stone = _tuff("doorstone", (.95, .92, .86), 1.35, .30, None, .8)
    W = st.empty("wheeldoor", (0, WY, R))
    a, u = np.meshgrid(np.linspace(0, TAU, 260), np.linspace(0, 1, 130))
    path = np.array([(.150, .19), (.160, -.17), (.20, -.205), (R - .10, -.205), (R - .02, -.17), (R, -.08), (R, .10), (R - .05, .19), (.150, .19)])
    seg = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(path, axis=0).T))])
    pr, py = np.interp(u * seg[-1], seg, path[:, 0]), np.interp(u * seg[-1], seg, path[:, 1])
    rim = np.clip((pr - .9) / .4, 0, 1)
    pr = pr * (1 + rim * .022 * sc.waves(np.cos(a) * 3, np.sin(a) * 3, 7, 20, .8, 9))
    X, Z = pr * np.cos(a), pr * np.sin(a)
    py = py + (.045 * sc.waves(X, Z, 11, 30, 1.2, 22)) * (py < 0)
    o = sc.grid("millstone", np.stack([X, py, Z], -1), None, stone)
    o.parent = W
    # its photographs must turn with it
    n = st.Nodes(stone.node_tree)
    tc = n.add("ShaderNodeTexCoord").outputs["Object"]
    for l in [l for l in stone.node_tree.links if l.from_node.type == "NEW_GEOMETRY" and l.from_socket.name == "Position"]:
        stone.node_tree.links.new(tc, l.to_socket)
    dark = _get("scar", (.030, .024, .020), (.085, .068, .055), (.9, .98), 6, .6)
    for i in range(9):                                        # chips out of its face, so the rolling shows
        q, w = r.uniform(0, TAU), r.uniform(.45, 1.15)
        s = r.uniform(.03, .07)
        o = st.rock("chip", (s * 1.6, .020, s), dark, i, 3, .5, W)
        o.location, o.rotation_euler = (w * math.cos(q), -.21, w * math.sin(q)), (0, r.uniform(0, 3), 0)
    x0, x1, STOP = DX + 2.45, DX, .66
    roll = lambda f: st.smooth(min(1, f / F / STOP))
    for f in range(0, F + 1):
        x = x0 + (x1 - x0) * roll(f)
        near = 1 if .01 < roll(f) < .99 else 0
        W.location = (x, WY, R + .008 * math.sin(x * 17) * near)
        W.rotation_euler = (0, (x - x0) / R, 0)
        W.keyframe_insert("location", frame=f)
        W.keyframe_insert("rotation_euler", frame=f)
    st.box("slot", (6.4, .16, .20), (DX + 1.5, WY - .36, .04), rock, .05)           # the groove it runs in
    x_, z_ = np.meshgrid(np.linspace(DX + 1.25, DX + 5.2, 160), np.linspace(-.1, 4.4, 160))
    edge = np.clip(1 - (x_ - DX - 1.25) / .35, 0, 1)
    sc.grid("pocket", np.stack([x_, WY - .50 + .08 * sc.waves(x_, z_, 21, 24, 1, 16) + .30 * edge ** 2 + np.where(z_ < 2.75 - .35 * np.clip((x_ - DX - 2.4), -1, 1) ** 2, 9.0, 0), z_], -1), z_ > 2.62 - .30 * np.clip(x_ - DX - 2.6, -1.2, 1.2) ** 2, rock)
    # grinding dust and grit along the foot
    def place(i, t):
        life = 1.5
        t0 = -.3 + (F / fps) * STOP * (i / 34)
        q = (t - t0) / life
        if not 0 <= q <= 1:
            return 0, 40, -9, .01, 0
        x = x0 + (x1 - x0) * roll(t0 * fps)
        return x + .5 * (((i * .618) % 1) - .5) + .25 * q, WY - .42 - .5 * q, .10 + .55 * q, .35 + .9 * q, .26 * math.sin(math.pi * q) ** .8
    stones._dirt(ctx, 34, place, .5, ((.42, .27, .16), (.74, .54, .36)), 7)
    src = _crumbs(r, 200, lambda r: (DX + 1.1 + r.gauss(0, 1.7), WY - .42 - abs(r.gauss(0, .5))), fz, (.2, 1.0))
    _crumbs(r, 90, lambda r: (r.uniform(-4.4, 6), r.uniform(-4, 3)), fz, (.12, .5))
    for i in range(46):                                       # grit falling from the roof while it moves
        x, y, t0 = DX + r.uniform(-1, 2.6), WY - r.uniform(.3, .9), r.uniform(0, F / fps * STOP)
        o = sc.put(src[i % 4], (x, y, 3.6), (i, i, 0), r.uniform(.08, .25))
        for f in range(0, F + 2, 2):
            t = f / fps - t0
            o.location = (x, y, max(.02, 3.7 - 4.6 * t * t) if t > 0 else 4.6)
            o.keyframe_insert("location", frame=f)
    lever = _wood("lever", (.90, .68, .48), .62)
    st.tube("lever", [(.02, 2.35, .03), (-.10, 2.75, 1.1), (-.25, 3.35, 2.45)], .045, lever)
    st.tube("lever", [(-.35, 2.45, .03), (-.42, 2.85, 1.0), (-.55, 3.38, 2.2)], .040, lever)
    ly._oil(ctx, (-1.75, YB + .12, 1.69), 30, 3)
    ly._oil(ctx, (3.9, YB + .10, 2.59), 24, 5)
    iron = hl._metal("tooliron", (.7, .70, .72), .7, .4, shine=.8)
    for i, (x, y, z) in enumerate(((-.45, YB - .32, 2.65),)):  # one wall torch
        st.tube("torchbracket", [(x, y + .34, z - .42), (x, y + .12, z - .34), (x, y, z - .22)], .022, iron)
        st.tube("torchstick", [(x, y + .10, z - .62), (x, y + .02, z - .30), (x, y, z)], .032, lever)
        st.lathe("torchhead", [(0, -.06), (.05, -.05), (.062, .06), (0, .10)], _get("torchrag", (.012, .008, .006), (.050, .030, .020), (.85, .98), 9, .8), 20).location = (x, y, z)
        sc.fire(ctx, [(x, y, z + .02, .46), (x + .03, y, z, .34)], 9 + i, 1.0, .05, 1.1)
        hl._glowlamp(ctx, (x, y - .25, z + .30), 90, .14, i, (1, .56, .22), .13)
    _jars(r, [(-1.35, 3.10, 0, 1.0), (-1.95, 2.95, 0, .78), (-2.45, 3.2, 0, 1.12), (-1.75, 2.55, 0, .5)])
    q = st.light("AREA", (.8, -.6, 3.8), (DX + .4, 3.0, 1.2), 100, (1, .84, .64), .9)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.0, -4.6, 3.4), (-.6, -.6, .8), 120, (1, .82, .60), 1.7).visible_glossy = False
    st.light("AREA", (4.4, -3.8, 3.5), (1.6, 1.8, 1.2), 85, (.54, .68, 1), 2.4).visible_glossy = False
    st.motes(110, ((-3, 5), (-1, 3.2), (.2, 3.8)), .006, st.glow("dustgold", (1, .78, .45), 1.8), F, (.03, 0, -.03), 5)
    st.camera((-.5, -7.4, 2.2), (.50, 1.6, 1.95), ctx.move, ctx.amount, F, 30, (1.7, 3.0, 1.3), 6)
    st.grade((.065, .046, .032), 9, 42, .10, .5, 1.1, .18)


def _chimney(r, loc, H, w, mat, caps):
    """A fairy chimney: a fluted cone of pale tuff, a neck, and a dark boulder balanced on top."""
    ph = r.uniform(0, 50)
    a, u = np.meshgrid(np.linspace(0, TAU, 150), np.linspace(0, 1, 170))
    q = w * ((1 - u) ** .80 * .92 + .20 + .07 * np.exp(-((u - .84) / .09) ** 2) - .07 * np.exp(-((u - .93) / .04) ** 2))
    flute = .055 * np.abs(np.sin(a * 5 + ph + 1.1 * np.sin(u * 3 + ph))) * (1 - u) ** .5
    n = sc.waves(np.cos(a) * 1.5 + ph, np.sin(a) * 1.5 + u * H / w * 1.1, 3, 30, .8, 16)
    beds = .018 * np.sin(u * H * 7 + ph) + .012 * np.sin(u * H * 17 + 2 * ph)
    k = q * (1 + .20 * n - flute + beds)
    lean = .16 * w * np.sin(u * 2 + ph)
    sc.grid("chimney", np.stack([loc[0] + k * np.cos(a) + lean, loc[1] + k * np.sin(a), loc[2] + H * u * .9], -1), None, mat)
    o = sc.put(caps[r.randrange(len(caps))], (0, 0, 0), (r.uniform(-.2, .2), r.uniform(-.2, .2), r.uniform(0, 6)))
    bb = np.array(o.bound_box)
    s = w * .80 / max(np.ptp(bb[:, 0]), np.ptp(bb[:, 1]))
    c = bb.mean(0) * s
    o.scale = (s, s, s * r.uniform(.8, 1.15))
    o.location = (loc[0] + float(lean[-1, 0]) - c[0] * .5, loc[1] - c[1] * .5, loc[2] + H * .9 - .03 * w)


def _silk(i, a, c):
    """Balloon cloth: sewn panels that glow a little where the sun comes through."""
    m, n, b = st.material("balloon%d" % i)
    v = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Object"]}).outputs
    an = n.math("ARCTAN2", v[1], v[0])
    if i % 3 == 0:
        f = n.math("GREATER_THAN", n.math("SINE", n.math("MULTIPLY", an, 6)), 0)
    elif i % 3 == 1:
        f = n.math("GREATER_THAN", n.math("SINE", n.math("ADD", n.math("MULTIPLY", an, 6), n.math("MULTIPLY", v[2], 5))), .2)
    else:
        f = n.math("GREATER_THAN", n.math("SINE", n.math("MULTIPLY", v[2], 7)), .1)
    c = sc._mix(n, f, (*a, 1), (*c, 1))
    seam = sc._ramp(n, n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", an, 12))), 0, .06, .55, 0)
    c = sc._mix(n, seam, c, sc._mul(n, c, (.35, .35, .35)))
    n.link(c, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .55
    n.link(n.add("ShaderNodeBump", {"Height": n.add("ShaderNodeTexNoise", {"Scale": 9, "Detail": 4}).outputs[0], "Strength": .25, "Distance": .03}).outputs[0], b.inputs["Normal"])
    n.link(n.add("ShaderNodeMixShader", {0: .35, 1: b.outputs[0], 2: n.add("ShaderNodeBsdfTranslucent", {0: c}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def _balloons(ctx):
    F, fps = ctx.frames, ctx.fps
    cols = (((.50, .035, .022), (.88, .52, .09)), ((.035, .13, .36), (.80, .77, .68)), ((.62, .20, .03), (.84, .75, .55)), ((.045, .24, .16), (.86, .64, .12)), ((.30, .045, .18), (.88, .48, .17)))
    silk = [_silk(i, *c) for i, c in enumerate(cols)]
    for i, (x, y, z, s) in enumerate(((3.9, 17, 8.4, 1.45), (-2.4, 25, 10.6, 1.5), (1.3, 34, 8.2, 1.45), (8.0, 31, 13.0, 1.6), (-7.2, 34, 14.4, 1.7), (4.2, 48, 15.6, 1.7), (-2.6, 54, 9.8, 1.6), (11, 50, 8.8, 1.6), (-9, 58, 9.0, 1.6), (7, 66, 11.2, 1.6))):
        B = st.empty("balloon", (x, y, z))
        B.scale = (s,) * 3
        a, u = np.meshgrid(np.linspace(0, TAU, 145), np.linspace(0, 1, 60))
        t = math.pi * (.06 + .94 * u)
        zz = np.where(u > .45, -np.cos(t) * 1.08, -np.cos(t) * 1.42)
        w = np.maximum(.16, np.sin(t) * np.where(u > .45, 1, .55 + .45 * (u / .45) ** .6)) * (u < .999)
        g = 1 - .045 * np.abs(np.sin(a * 12)) ** .7
        sc.grid("envelope", np.stack([w * g * np.cos(a), w * g * np.sin(a), zz], -1), None, silk[i % 5]).parent = B
        st.box("basket", (.26, .26, .20), (0, 0, -1.95), ly._wicker(), .03, parent=B)
        for q in range(4):
            sx, sy = (-1, 1)[q % 2] * .12, (-1, 1)[q // 2] * .12
            st.tube("basketline", [(sx, sy, -1.85), (sx * 1.1, sy * 1.1, -1.6), (sx * 1.2, sy * 1.2, -1.38)], .006, ly._wicker(), B)
        fl = dr.ball("burner", .05, st.glow("burnerglow", (1, .55, .18), 16), (0, 0, -1.52), B, 2.2, 12)
        for f in range(0, F + 4, 4):
            t = f / fps
            B.location = (x + .20 * t, y, z + .10 * math.sin(t * .5 + i) + .07 * t)
            fl.scale = (1, 1, 2.2) if math.sin(t * 1.1 + i * 1.7) > .25 else (.01,) * 3
            B.keyframe_insert("location", frame=f)
            fl.keyframe_insert("scale", frame=f)


def der_valley(ctx):
    """The valley above, with its fairy chimneys and one old stone well. show=old: late sun, nobody about, a full bucket winding up out of the dark. show=balloons: today, at sunrise, with hot air balloons drifting over."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(280)
    today = ctx.p.get("show", "balloons") != "old"
    if today:
        sc.mood("dawn", (1, 6, 3), (-7.0, -2.6, 3.4), 1.0)
    else:
        sc.mood("dusk", (1, 6, 3), (-8.0, -3.4, 3.4), 1.5)
    h = lambda x, y: (.12 * st.fbm(x, y, 1.8, 6, 5) + .02 * st.fbm(x, y, .4, 4, 7)) * (1 - _bump(x, y, -1.1, -2.5, 1.5)) - 1.9 * st.smooth((y - 6) / 8) + 2.6 * st.smooth((y - 26) / 16) + .55 * st.fbm(x, y, 5, 5, 8) * st.smooth((y - 5) / 6)
    st.terrain("valley", 100, 560, h, hl._desert("valleyearth", tone=(1.0, .86, .66), val=1.0), (0, 42))
    stones._range((1.0, .84, .72), .95, 92, 12, 5)
    mat = _tuff("chimneytuff", (1.0, .90, .74), 1.25, 0, None, 2.4, .85)
    caps = sc.load("namaqualand_boulder_03", ["namaqualand_boulder_03_LOD0"]) + sc.load("namaqualand_boulder_04", ["namaqualand_boulder_04_LOD0"]) + sc.load("namaqualand_boulder_06", ["namaqualand_boulder_06_LOD0"])
    for q in caps:
        sc.tint(q, (.80, .62, .52), .6, .55)
    for x, y, H, w in ((-5.4, 9.5, 4.8, 1.15), (-3.3, 12.5, 5.6, 1.25), (6.6, 10.0, 5.4, 1.30), (4.3, 14, 5.2, 1.2), (-7.8, 15, 6.6, 1.6), (9.4, 16, 6.8, 1.6), (1.2, 17, 5.4, 1.25), (-1.7, 18.5, 6.4, 1.4), (-5, 21, 6.9, 1.6), (6.0, 21, 7.3, 1.7), (12, 23, 7.2, 1.8), (-11, 23, 7.4, 1.8), (2.6, 26, 7.6, 1.7), (-2.6, 29, 7.4, 1.8), (-8, 31, 8.2, 2.0), (9, 31, 8.4, 2.0), (4.6, 35, 8.0, 2.0), (.4, 38, 8.2, 2.0)):
        _chimney(r, (x, y, h(x, y) - .3), H, w, mat, caps)
    if today:
        _balloons(ctx)
    # the well
    X, Y = 1.60, 1.35
    z0 = h(X, Y)
    stone = _tuff("wellstone", (1.0, .84, .67), 1.05, .35, None, .7)
    for j in range(4):
        for i in range(13):
            a = TAU * (i + .5 * (j % 2)) / 13
            st.box("wellblock", (.355 + r.uniform(-.02, .02), .25 + r.uniform(-.02, .02), .185), (X + .74 * math.cos(a), Y + .74 * math.sin(a), z0 + .07 + .190 * j), stone, .035, (r.uniform(-.03, .03), r.uniform(-.03, .03), a + math.pi / 2))
    for i in range(9):
        a = TAU * i / 9
        st.box("wellcap", (.60, .36, .11), (X + .74 * math.cos(a), Y + .74 * math.sin(a), z0 + .79), stone, .03, (0, 0, a + math.pi / 2))
    st.lathe("welldark", [(.60, .70), (.60, -.6), (0, -.6)], _get("shaftdark", (.010, .008, .006), (.035, .026, .020), (.9, .98), 3, .3), 40).location = (X, Y, z0)
    wood = _wood("wellwood", (.92, .74, .56), .72)
    for s in (-1, 1):
        st.box("wellpost", (.13, .13, 2.15), (X + .90 * s, Y, z0 + 1.0), wood, .015, (0, .01 * s, 0))
    st.box("wellbar", (2.15, .12, .12), (X, Y, z0 + 2.08), wood, .012)
    ax = st.empty("windlass", (X, Y, z0 + 1.62))
    st.tube("axle", [(-1.08, 0, 0), (0, 0, 0), (1.05, 0, 0)], .080, wood, ax)
    iron = hl._metal("tooliron", (.7, .70, .72), .7, .4, shine=.8)
    st.tube("crank", [(1.02, 0, 0), (1.14, 0, 0), (1.16, .28, 0), (1.34, .30, 0)], .022, iron, ax)
    rope = _get("ropehemp", (.20, .14, .07), (.42, .32, .18), (.85, .97), 20, .4)
    for i in range(11):
        o = st.lathe("coil", [(.084, -.018), (.104, 0), (.084, .018)], rope, 24, ax)
        o.rotation_euler, o.location = (0, math.pi / 2, 0), (-.20 + .037 * i, 0, 0)
    B = st.lathe("wellpail", [(0, 0), (.15, 0), (.19, .30), (.205, .31), (.185, .31), (.145, .03), (0, .03)], wood, 40)
    for q in (.07, .24):
        w = .15 + .04 * q / .30
        st.lathe("hoop", [(w + .004, q - .014), (w + .012, q), (w + .006, q + .014)], iron, 40, B)
    st.tube("bail", [(-.19, 0, .29), (-.12, 0, .47), (0, 0, .53), (.12, 0, .47), (.19, 0, .29)], .010, iron, B)
    st.lathe("pailwater", [(0, .265), (.178, .265)], _get("wellwater", (.010, .030, .040), (.020, .050, .065), (.03, .06), 3, .1), 30, B)
    R_ = st.box("wellrope", (.026, .026, 1), (0, 0, 0), rope, 0)
    z1, STOP = z0 + 1.56, .80
    for f in range(0, F + 2, 2):
        u = 1.0 if today else st.smooth(min(1, f / F / STOP))
        zb = z0 + .10 + .78 * u
        B.location = (X, Y - .09, zb)
        B.rotation_euler = (.03 * math.sin(f / fps * 2.4), .04 * math.sin(f / fps * 1.9), .2)
        R_.location, R_.scale = (X, Y - .09, (zb + .53 + z1) / 2), (1, 1, max(.02, z1 - zb - .53))
        ax.rotation_euler = (0 if today else -.78 * u / .1, 0, 0)
        for o in (B, R_, ax):
            for p in ("location", "scale", "rotation_euler"):
                o.keyframe_insert(p, frame=f)
    _jars(r, [(X + 1.05, Y - .85, h(X + 1.05, Y - .85) - .02, .74), (X + 1.45, Y - .55, h(X + 1.45, Y - .55) - .02, .56), (X - 1.05, Y - .55, h(X - 1.05, Y - .55) - .02, .60)])
    keep = lambda x, y: math.hypot(x + 1.1, y + 2.5) > 1.0 and math.hypot(x - X, y - Y) > 1.1
    hl._stones(r, h, 420, ((-7, 9), (-5, 11)), keep, (.2, 1.1), (1.0, .80, .62), .55)
    hl._scrub(r, h, 90, ((-8, 10), (-1.5, 20)), keep, (.5, 1.3))
    grass = sc.load("grass_medium_01", sc.GRASS)
    sc.tint(grass[0], (1.5, 1.05, .50), .8, 1.25)
    sc.scatter(r, grass, 420, lambda r: (lambda p: p if keep(*p) else None)((r.uniform(-6, 8), r.uniform(-4.5, 10))), h, (.18, .55), .02)
    if today:
        _hen(ctx, (3.05, -.15, h(3.05, -.15)), -.9, 1.25, 0, True)
        _hen(ctx, (.15, .55, h(.15, .55)), .8, 1.25, 1, True)
    st.light("AREA", (-3.4, -5.0, 4.8), (.2, .2, .8), 160, (1, .86, .68), 2.8).visible_glossy = False
    st.light("AREA", (4.8, -4.6, 5.0), (1.5, 1.2, 1), 130, (.66, .78, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.5), (.40, 1.7, 2.75), ctx.move, ctx.amount, F, 28, (1.5, 1.4, 1.3), 7)
    sc.finish("dawn" if today else "dusk", .45 if today else .25, 0)


ALL = (der_house, der_city, der_life, der_door, der_valley)
WARM = ((1, .84, .62), (.60, .74, 1), .85)
_S = dict(at=(-1.15, -2.4, None), scale=.80, yaw=28, outfit="none", calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=WARM)
_I = dict(_S, at=(-1.15, -2.2, .02), front=dict(at=(-.85, -2.8, .02), yaw=0))
SETS = {
    "der_house": dict(_I, hero=(1.8, 2.4, 1.2), look=(1.9, 2.4, 1.6), act="lean_in", cam=((-.5, -7.6, 2.4), (.40, 1.5, 2.05), 30)),
    "der_city": dict(_S, hero=(1.2, 2.0, 3.4), look=(1.3, 2.0, 4.2), act="amazed", cam=((-.5, -8.8, 3.4), (.55, 1.9, 3.95), 26)),
    "der_life": dict(_I, hero=(1.5, 2.2, 1.2), look=(1.6, 2.2, 1.7), act="point", cam=((-.5, -7.6, 2.5), (.50, 1.6, 2.05), 29)),
    "der_door": dict(_I, hero=(1.6, 3.0, 1.3), look=(1.9, 3.0, 1.7), act="brace", cam=((-.5, -7.4, 2.2), (.50, 1.6, 1.95), 30)),
    "der_valley": dict(_S, hero=(1.5, 1.4, 1.3), look=(1.8, 3.0, 3.0), act="amazed", cam=((-.5, -8.0, 2.5), (.40, 1.7, 2.75), 28), light=((1, .84, .62), (.60, .76, 1), 1.0)),
}
