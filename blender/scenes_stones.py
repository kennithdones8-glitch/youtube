"""The sailing stones of Death Valley: the dry lake and its trails, a dust devil, the tracked rocks, the frozen pond, and the ice that does the pushing."""
import math
import random

import bpy
import numpy as np
from mathutils import Vector, noise

import dressing as dr
import scans as sc
import studio as st

TAU = math.tau


def _mud(name="playa", tone=(1.0, .92, .82), val=1.15, wet=0.0, sat=.62):
    """Dried lake mud from photographs, turned and mixed so no patch repeats; the 'trail' attribute makes a smooth, scraped path. wet: 0 dry .. 1 soaked and dark."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
    big = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": .33, "Detail": 7, "Roughness": .65}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": 9, "Detail": 9, "Roughness": .72}).outputs[0]
    c1, r1, d1 = sc.photo(n, "mud_cracked_dry_riverbed_002", .36)
    c2, r2, d2 = sc.photo(n, "mud_cracked_dry_riverbed_002", .27, 2.1)
    k = sc._ramp(n, big, .47, .53)
    c, r, d = sc._mix(n, k, c1, c2), sc._mix(n, k, r1, r2), sc._mix(n, k, d1, d2)
    c = sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": sat, "Value": val, "Color": c}).outputs[0], tone)
    c = sc._mix(n, sc._ramp(n, big, .36, .66, 0, .75), c, sc._mul(n, c, (.58, .55, .54)))
    trail = n.add("ShaderNodeAttribute", attribute_name="trail").outputs["Fac"]
    path = n.ramp(fine, [(.30, tuple(.20 * q for q in tone)), (.70, tuple(.40 * q for q in tone))])
    c = sc._mix(n, n.math("MULTIPLY", trail, .90), c, path)
    if wet:
        c = sc._mix(n, wet * .75, c, sc._mul(n, c, (.30, .27, .25)))
        r = sc._mix(n, wet * .8, r, (.16, .16, .16, 1))
    n.link(c, b.inputs["Base Color"])
    n.link(r, b.inputs["Roughness"])
    soft = n.add("ShaderNodeMix", {0: n.math("MULTIPLY", trail, .92), 2: n.add("ShaderNodeSeparateColor", {0: d}).outputs[0], 3: n.math("ADD", .5, n.math("MULTIPLY", fine, .25))}).outputs[0]
    n.link(n.add("ShaderNodeBump", {"Height": soft, "Strength": 1.0, "Distance": .055}).outputs[0], b.inputs["Normal"])
    return m


def _playa(paths, mat, x=(-8, 10), y=(-9, 27), step=.055, width=.125):
    """The lakebed near the camera with every trail really pressed into it, and flat mud beyond. paths: [(points, width factor)]."""
    nx, ny = int((x[1] - x[0]) / step), int((y[1] - y[0]) / step)
    X, Y = np.meshgrid(np.linspace(*x, nx + 1), np.linspace(*y, ny + 1))
    Z, T = np.zeros_like(X), np.zeros_like(X)
    rng = np.random.default_rng(5)
    X0, Y0 = X, Y
    X = X + .10 * np.sin(Y * 1.7 + 1.3 * np.sin(Y * .6)) + .05 * np.sin(Y * 4.3 + X)      # nothing slides along a ruler
    Y = Y + .07 * np.sin(X * 2.1)
    for pts, k in paths:
        D = np.full_like(X, 9.0)
        for a, b in zip(pts, pts[1:]):
            ab = np.array(b) - np.array(a)
            u = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1]) / (ab @ ab), 0, 1)
            D = np.minimum(D, np.hypot(X - a[0] - u * ab[0], Y - a[1] - u * ab[1]))
        w = width * k
        g = min(k, 1.0 + .18 * k)
        Z += -.020 * g * np.exp(-(D / w) ** 4) + .015 * g * np.exp(-((D - 1.35 * w) / (.35 * w)) ** 2) * (.7 + .6 * rng.random(X.shape))
        T = np.maximum(T, np.exp(-(D / (1.15 * w)) ** 6))
    X, Y = X0, Y0
    Z += .010 * np.sin(X * 1.3 + 2 * np.sin(Y * .4)) * np.sin(Y * .9)
    fade = np.minimum(1, np.minimum.reduce([X - x[0], x[1] - X, Y - y[0], y[1] - Y]) / .8)
    Z *= fade
    me = bpy.data.meshes.new("lakebed")
    q = np.arange((nx + 1) * (ny + 1)).reshape(ny + 1, nx + 1)
    F = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4)
    me.vertices.add(X.size)
    me.vertices.foreach_set("co", np.stack([X, Y, Z], -1).astype(np.float32).ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.attributes.new("trail", "FLOAT", "POINT").data.foreach_set("value", T.astype(np.float32).ravel())
    me.materials.append(mat)
    me.shade_smooth()
    o = bpy.data.objects.new("lakebed", me)
    bpy.context.scene.collection.objects.link(o)
    a, b_, c, d = *x, *y
    B = 160
    st.mesh_obj("beyond", [(-B, d, 0), (B, d, 0), (B, B, 0), (-B, B, 0), (-B, -40, 0), (a, -40, 0), (a, d, 0), (b_, -40, 0), (B, -40, 0), (b_, d, 0), (b_, c, 0), (a, c, 0)], [(0, 1, 2, 3), (4, 5, 6, 0), (7, 8, 1, 9), (5, 7, 10, 11)], mat, False)
    return o


KINDS = (("namaqualand_boulder_03", "namaqualand_boulder_03_LOD1", 2.7), ("namaqualand_boulder_04", "namaqualand_boulder_04_LOD1", 2.5), ("namaqualand_boulder_06", "namaqualand_boulder_06_LOD1", .95), ("rock_07", "rock_07_LOD0", .25))
STONE = ((.62, .60, .60), .35, .42)                          # dark dolomite


def _boulder(size, kind, loc=(0, 0, 0), yaw=0.0, parent=None, grade=STONE):
    """A scanned boulder about size across, sitting on z = loc z."""
    a, n, w = KINDS[kind % 4]
    q, = sc.load(a, [n])
    sc.tint(q, *grade)
    o = sc.put(q, loc, (0, 0, yaw), size / w)
    o.parent = parent
    return o


def _pebbles(r, n=260, area=((-7, 9), (-5, 16)), keep=lambda x, y: True, k=(.10, .55)):
    small = sc.load("namaqualand_rocks_01", [f"namaqualand_rocks_01_{q}_LOD3" for q in "abcd"])
    sc.tint(small[0], *STONE)
    sc.scatter(r, small, n, lambda r: (lambda x, y: (x, y) if keep(x, y) and math.hypot(x + 1.1, y + 2.5) > .8 else None)(r.uniform(*area[0]), r.uniform(*area[1]) ** 1), lambda x, y: 0, k, .004, .4)


def _range(tone=(1, .86, .76), val=.80, y=66, h=13, seed=3):
    """Bare desert mountains: gullies, ribs and bands of rock from photographs."""
    m, n, b = st.material("gullies")
    pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
    c1, r1, d1 = sc.photo(n, "rock_face_03", .055)
    c2, r2, d2 = sc.photo(n, "rock_face_03", .19, 1.3)
    band = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": pos, "Scale": (.02, .02, .55), "Rotation": (.05, .12, 0)}).outputs[0], "Scale": 1.0, "Detail": 6, "Roughness": .6}).outputs[0]
    c = sc._mul(n, sc._mix(n, .5, c1, c2), tone)
    c = n.add("ShaderNodeHueSaturation", {"Saturation": .8, "Value": val, "Color": c}).outputs[0]
    c = sc._mix(n, sc._ramp(n, band, .42, .58, 0, .8), c, sc._mul(n, c, (.50, .44, .42)))
    n.link(c, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .95
    n.link(n.add("ShaderNodeBump", {"Height": sc._mix(n, .5, d1, d2), "Strength": 1.0, "Distance": 1.1}).outputs[0], b.inputs["Normal"])

    def z(x, yy):
        u = st.smooth((yy - (y - 14)) / 26)
        wx = x + 5 * noise.noise(Vector((x * .05, yy * .05, seed + 20)))
        a = 1 - abs(noise.noise(Vector((wx * .034, yy * .026, seed))))
        g = 1 - abs(noise.noise(Vector((wx * .13, yy * .035, seed + 7))))
        q = 1 - abs(noise.noise(Vector((wx * .36, yy * .10, seed + 9))))
        f = noise.fractal(Vector((x * .16, yy * .16, seed + 3)), 1.0, 2.0, 7)
        fan = 1.6 * st.smooth((yy - (y - 22)) / 16)              # gravel fans at the foot
        return -.3 + fan + h * u * (a ** 2.6 * .85 + .26 * g ** 2 + .11 * q ** 2 + .13 * f)
    st.terrain("range", 170, 520, z, m, (0, y + 62))


def _path(r, x, y, n=5, far=24, lean=.0):
    """A trail that ends at (x, y): long straight runs with sudden bends, as the real ones have."""
    p = [(x, y)]
    a = math.pi / 2 + lean
    while p[-1][1] < far and len(p) < n:
        L = r.uniform(2.4, 6)
        p.append((p[-1][0] + L * math.cos(a), p[-1][1] + L * math.sin(a)))
        a = math.pi / 2 + lean + r.uniform(-.55, .55)
    return p


def racetrack(ctx):
    """The dry lake in Death Valley with its long trails. show=trails: low gold light. giant: one enormous stone. night: under the Milky Way."""
    show, F, r = ctx.p.get("show", "trails"), ctx.frames, random.Random(7)
    night = show == "night"
    look = "stars" if night else "desert"
    sc.mood(look, (0, 3, 0), None if show != "giant" else (-6, -3.2, 4.4))
    mud = _mud()
    _range()
    if show == "giant":
        X, Y = 1.85, 2.9
        paths = [([(X, Y), (X + .2, Y + 3.2), (X - 1.6, Y + 8), (X - 1.0, 26)], 4.4), (_path(r, -3.4, 7.5, lean=.1), 1.3), (_path(r, 5.8, 9.0, lean=-.1), 1.4)]
        _playa(paths, mud)
        _boulder(2.9, 1, (X, Y, -.12), 2.2)
        for i, (x, y) in enumerate(((-3.4, 7.5), (5.8, 9.0))):
            _boulder(.70, i * 3, (x, y, -.03), i)
    else:
        ends = [(1.55, .55, 1.5, .0), (-1.95, 4.6, 1.0, .06), (3.6, 4.2, 1.1, -.05), (.35, 7.0, .9, .05), (5.4, 8.6, 1.2, -.06), (-4.6, 9.6, 1.1, .04), (2.4, 11.5, 1.0, .0)]
        paths = [(_path(random.Random(40 + i), x, y, lean=a), k) for i, (x, y, k, a) in enumerate(ends)]
        paths[0] = ([(1.55, .55), (1.95, 3.7), (.75, 6.6), (1.45, 12.5), (.9, 25)], 1.6)
        _playa(paths, mud)
        for i, (x, y, k, a) in enumerate(ends):
            _boulder(.62 * k + .18, (0, 2, 3, 1)[i % 4], (x, y, -.045), r.uniform(0, 6))
    _pebbles(r)
    if night:
        for p, t, e, c, w in (((-3.8, -4.8, 4.8), (.8, 1, .8), 45, (1, .84, .66), 2.4), ((4.8, 3.6, 5.0), (1, 1, .3), 90, (.50, .66, 1), 3)):
            st.light("AREA", p, t, e, c, w).visible_glossy = False
    else:
        st.light("AREA", (4.4, -5.0, 4.8), (.6, .6, .8), 130, (.66, .80, 1), 3).visible_glossy = False
        st.motes(80, ((-5, 6), (-4, 11), (.05, 2.6)), .005, st.surface("mote_dust", (.5, .36, .22), (.8, .6, .4)), F, (.5, 0, .02), 3)
    st.camera((-.5, -7.9, 2.35), (.20, 2, 2.35 if show != "giant" else 2.55), ctx.move, ctx.amount, F, 29, (1.5, 1.2, .6), 6)
    sc.finish(look)


def _dirt(ctx, n_, place, size, colors, seed=2):
    """Puffs of real dust: they block the light instead of glowing. place(i, t) -> x, y, z, size, strength."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(seed)
    bpy.context.scene.cycles.min_transparent_bounces = 128   # every layer is counted, so thin dust has no speckle
    m, n, b = st.material("dirt%d" % seed)
    oi = n.add("ShaderNodeObjectInfo").outputs
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    d = n.add("ShaderNodeVectorMath", {0: co}, operation="LENGTH").outputs["Value"]
    q = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeVectorMath", {0: co, 1: n.add("ShaderNodeVectorMath", {0: oi["Location"], 1: (.13, .13, .13)}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0], "Scale": 1.7, "Detail": 7, "Roughness": .62}).outputs[0]
    a = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": n.math("ADD", d, n.math("MULTIPLY", n.math("SUBTRACT", q, .5), 1.5)), "From Min": .95, "From Max": .12}).outputs[0], n.add("ShaderNodeSeparateColor", {0: oi["Color"]}).outputs[0])
    col = n.ramp(q, [(.35, colors[0]), (.65, colors[1])])
    skin = n.add("ShaderNodeEmission", {"Color": col, "Strength": .95}).outputs[0]   # already lit: keeps thin dust free of speckle
    n.link(n.add("ShaderNodeMixShader", {0: a, 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: skin}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    for i in range(n_):
        o = st.mesh_obj("puff", [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], m, False)
        o.visible_shadow, sp = False, r.uniform(0, TAU)
        for f in range(0, F + 3, 3):
            x, y, z, s, k = place(i, f / fps)
            o.location, o.scale, o.rotation_euler, o.color = (x, y, z), (s * size,) * 3, (0, sp + .5 * f / fps, 0), (k, k, k, 1)
            for w in ("location", "scale", "rotation_euler", "color"):
                o.keyframe_insert(w, frame=f)


def dust_devil(ctx):
    """One old idea: a storm did it. A tall dust devil walks over the lake; at a stone's foot, a slick of green algae."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(9)
    sc.mood("desert", (0, 3, 0), None, .62)
    _range()
    _playa([([(1.75, 1.0), (1.9, 4.4), (3.4, 9), (3.0, 24)], 2.0), (_path(r, -2.8, 6.5), 1.1)], _mud("playa_storm", (1, .88, .74), .95))
    _boulder(1.35, 0, (1.75, 1.0, -.05), .4)
    _boulder(.80, 2, (-2.8, 6.5, -.04), 1.2)
    _pebbles(r)
    slime, n, b = st.material("algae")                     # a slick green film round the stone, ragged at the rim
    pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
    q = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": 3.2, "Detail": 9, "Roughness": .68}).outputs[0]
    n.link(n.ramp(q, [(.35, (.012, .040, .010)), (.65, (.085, .150, .028))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .16
    n.link(n.add("ShaderNodeBump", {"Height": q, "Strength": .5, "Distance": .05}).outputs[0], b.inputs["Normal"])
    d = n.add("ShaderNodeVectorMath", {0: pos, 1: (1.65, .85, .02)}, operation="DISTANCE").outputs["Value"]
    a = sc._ramp(n, n.math("ADD", d, n.math("MULTIPLY", n.math("SUBTRACT", q, .5), 1.6)), .95, 1.10, .92, 0)
    n.link(n.add("ShaderNodeMixShader", {0: a, 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: b.outputs[0]}).outputs[0], slime.node_tree.nodes["Material Output"].inputs["Surface"])
    st.mesh_obj("film", [(-.2, -.8, .024), (3.4, -.8, .024), (3.4, 2.6, .024), (-.2, 2.6, .024)], [(0, 1, 2, 3)], slime, False)
    J = [(r.uniform(0, TAU), r.random(), r.uniform(.75, 1.25), r.random()) for _ in range(230)]
    cx = lambda t: 2.4 + .22 * t
    lean = lambda z, t: .9 * math.sin(z * .30 + t * .5) + .06 * z

    def funnel(i, t):
        a, u0, w, v = J[i]
        z = 15.5 * ((u0 + .10 * t) % 1) ** 1.25
        q = (.34 + .10 * z + .004 * z * z) * (.75 + .35 * v)
        a += t * (5.2 / (.8 + .22 * z))
        return (cx(t) + lean(z, t) + q * math.cos(a), 13 + q * math.sin(a), z + .12, (.42 + .11 * z) * w, .34 * (1 - (z / 15.8) ** 2) * min(1, z + .3))
    _dirt(ctx, 150, funnel, 1.45, ((.120, .062, .032), (.50, .315, .185)), 5)

    def skirt(i, t):
        a, u0, w, v = J[i]
        u = (u0 + .5 * t) % 1
        q = .6 + 2.8 * u
        a += t * 2.4 - u * 2
        return (cx(t) + q * math.cos(a), 13 + .8 * q * math.sin(a), .25 + .55 * u, (.5 + .8 * u) * w, .34 * math.sin(math.pi * u))
    _dirt(ctx, 60, skirt, 1.2, ((.22, .125, .068), (.50, .32, .19)), 6)
    grain = st.surface("grain", (.45, .30, .17), (.75, .54, .34), (.8, .95))
    st.motes(420, ((-7, 7), (-4, 12), (.03, 3.2)), .009, grain, F, (3.4, -.1, .10), 3)
    st.light("AREA", (4.6, -4.8, 4.8), (1, .6, .9), 120, (.70, .82, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.1), (.20, 2, 2.75), ctx.move, ctx.amount, F, 29, (1.6, 1.0, .8), 6)
    st.grade((.74, .55, .40), 18, 100, .46, .5, 1.0, .05)


def _station(ctx, x, y, H=3.7):
    """The weather station: guyed mast, spinning cups, wind vane, sun panel and logger box."""
    steel, white, black = st.surface("maststeel", (.26, .27, .28), (.52, .53, .54), (.25, .4), 4, .1, metallic=.8), st.surface("loggerwhite", (.50, .50, .48), (.74, .74, .71), (.4, .6), 2, .1), st.surface("stationblack", (.010, .012, .016), (.035, .040, .050), (.2, .4), 4, .1)
    for a in range(3):
        q = TAU * a / 3 + .5
        st.tube("leg", [(x, y, 1.1), (x + .32 * math.cos(q), y + .32 * math.sin(q), .5), (x + .62 * math.cos(q), y + .62 * math.sin(q), 0)], .026, steel)
        st.tube("guy", [(x, y, H - .5), (x + .9 * math.cos(q), y + .9 * math.sin(q), H * .45), (x + 1.7 * math.cos(q), y + 1.7 * math.sin(q), 0)], .006, steel)
    st.tube("mast", [(x, y, .3), (x, y, H / 2), (x, y, H)], .034, steel)
    st.tube("yard", [(x - .62, y, H - .05), (x, y, H - .05), (x + .62, y, H - .05)], .020, steel)
    e = st.empty("cups", (x - .62, y, H + .20))
    st.tube("pin", [(x - .62, y, H - .05), (x - .62, y, H + .08), (x - .62, y, H + .2)], .014, steel)
    for i in range(3):
        q = TAU * i / 3
        st.tube("spoke", [(0, 0, 0), (.13 * math.cos(q), .13 * math.sin(q), 0), (.25 * math.cos(q), .25 * math.sin(q), 0)], .009, black, e)
        c = st.lathe("cup", [(0, -.075), (.05, -.055), (.075, 0), (.070, 0), (.045, -.048), (0, -.066)], black, 20, e)
        c.location, c.rotation_euler = (.25 * math.cos(q), .25 * math.sin(q), 0), (math.pi / 2, 0, q)
    for f in range(0, ctx.frames + 2):
        e.rotation_euler = (0, 0, 6.5 * f / ctx.fps)
        e.keyframe_insert("rotation_euler", frame=f)
    v = st.empty("vane", (x + .62, y, H + .16))
    st.tube("pin", [(x + .62, y, H - .05), (x + .62, y, H + .05), (x + .62, y, H + .16)], .014, steel)
    st.tube("shaft", [(-.26, 0, 0), (0, 0, 0), (.24, 0, 0)], .010, black, v)
    st.mesh_obj("tail", [(.14, 0, .02), (.34, 0, .13), (.34, 0, -.11), (.14, 0, -.02)], [(0, 1, 2, 3)], black, False, v)
    dr.swing(v, ctx, .22, 1.1, 1, 2, base=-.35)
    st.box("logger", (.46, .24, .56), (x, y - .10, 1.62), white, .03)
    st.box("panel", (.78, .04, .52), (x, y - .30, 2.45), black, .01, (-.75, 0, 0))
    for i in range(5):
        st.box("cell", (.006, .008, .50), (x - .30 + .15 * i, y - .325, 2.45 + .004), steel, 0, (-.75, 0, 0))
    st.lathe("shield", [(0, 0)] + [p for i in range(6) for p in ((.13, .05 * i), (.13, .05 * i + .012), (.07, .05 * i + .03))] + [(0, .32)], white, 28).location = (x + .24, y - .05, 2.85)


def gps_rocks(ctx):
    """The patient experiment: stones with a tracker sunk into the top, a weather station, and two people about to wait a very long time."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(15)
    sc.mood("desert", (0, 3, 0), (-7, -2.6, 3.6))
    _range()
    _playa([(_path(r, -4.2, 9.5), 1.0)], _mud())
    _pebbles(r)
    _station(ctx, 3.25, 5.0)
    metal, dark, blue = st.surface("gpsmetal", (.28, .29, .30), (.56, .57, .58), (.2, .35), 5, .1, metallic=.9), st.surface("gpsdark", (.010, .011, .013), (.035, .037, .042), (.35, .55), 4, .1), st.surface("gpsblue", (.015, .070, .180), (.040, .150, .330), (.3, .45), 4, .1)

    def tracked(x, y, s, seed, yaw, k):
        e = st.empty("tracked", (x, y, 0))
        e.rotation_euler = (0, 0, yaw)
        kd = (0, 2)[seed % 2]
        _boulder(1.25 * s, kd, (x, y, -.05 * s), yaw + seed * 1.9 + .9, None, ((.95, .92, .88), .30, .72))
        top = sc.top(x, y, 5) - .035 * s
        s *= .62
        st.lathe("well", [(0, .004), (.20 * s, .004), (.20 * s, .05 * s), (.235 * s, .06 * s), (.235 * s, -.05)], metal, 40, e).location = (0, 0, top)
        st.lathe("disc", [(0, .035 * s), (.175 * s, .035 * s), (.19 * s, .015 * s), (.19 * s, 0)], blue, 40, e).location = (0, 0, top + .02)
        st.lathe("aerial", [(0, .11 * s), (.055 * s, .10 * s), (.075 * s, .04 * s), (.075 * s, 0)], dark, 24, e).location = (-.05 * s, 0, top + .04)
        g = st.glow("led%d" % seed, (.25, 1, .45), 8)
        dr.ball("led", .020 * s + .006, g, (.10 * s, -.06 * s, top + .055 * s), e, 1, 12)
        for nd in g.node_tree.nodes:                       # slow, patient blink
            if nd.type == "EMISSION":
                for f in range(0, F + 3, 3):
                    nd.inputs["Strength"].default_value = 11 if (f / fps + k) % 1.5 < .35 else .4
                    nd.inputs["Strength"].keyframe_insert("default_value", frame=f)
        return e
    tracked(1.35, .75, 1.35, 2, .30, 0)
    for i, (x, y, s) in enumerate(((3.6, 2.6, .62), (-1.8, 5.2, .60), (.4, 6.6, .66), (5.3, 7.4, .62), (-3.6, 8.6, .58), (1.6, 9.8, .62))):
        tracked(x, y, s * 1.2, 3 + i, r.uniform(-.6, .6), .22 * i)
    crate = sc.load("wooden_crate_02", ["wooden_crate_02_crate", "wooden_crate_02_lid"])
    for q in crate:                                          # their gear, left behind for the wait
        sc.put(q, (-.2, 4.6, 0), (0, 0, .35), 1.15)
    st.light("AREA", (4.6, -4.8, 4.8), (1, .6, .8), 130, (.66, .80, 1), 3).visible_glossy = False
    st.motes(70, ((-5, 6), (-4, 11), (.05, 2.6)), .005, st.surface("mote_dust", (.5, .36, .22), (.8, .6, .4)), F, (.4, 0, .02), 3)
    st.camera((-.5, -7.9, 2.35), (.20, 2, 2.40), ctx.move, ctx.amount, F, 29, (1.45, .8, .8), 6)
    sc.finish("desert")


def _cells(points, box, gap):
    """Voronoi plates: each point's own patch, shrunk to leave open water between."""
    out = []
    for i, p in enumerate(points):
        poly = [(box[0], box[2]), (box[1], box[2]), (box[1], box[3]), (box[0], box[3])]
        near = sorted((q for j, q in enumerate(points) if j != i), key=lambda q: (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2)[:16]
        for q in near:
            nx, ny = q[0] - p[0], q[1] - p[1]
            L = math.hypot(nx, ny)
            nx, ny = nx / L, ny / L
            c = nx * p[0] + ny * p[1] + L / 2 - gap / 2
            new = []
            for a, b in zip(poly, poly[1:] + poly[:1]):
                da, db = nx * a[0] + ny * a[1] - c, nx * b[0] + ny * b[1] - c
                if da <= 0:
                    new.append(a)
                if da * db < 0:
                    u = da / (da - db)
                    new.append((a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1])))
            poly = new
            if len(poly) < 3:
                break
        if len(poly) >= 3:
            out.append((p, poly))
    return out


def _pane(name="windowpane", frost=.5, tint=(.60, .74, .82)):
    """Ice a few millimetres thick: glassy, with frost ferns and trapped air, showing the dark water through it."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.5, "Detail": 10, "Roughness": .66, "Distortion": .9}).outputs[0]
    v = n.add("ShaderNodeTexVoronoi", {"Vector": n.add("ShaderNodeVectorMath", {0: co, 1: n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.2, "Detail": 4}).outputs[1]}, operation="ADD").outputs[0], "Scale": 1.3}, feature="DISTANCE_TO_EDGE").outputs[0]
    crack = n.add("ShaderNodeMapRange", {"Value": v, "From Min": 0, "From Max": .018, "To Min": 1, "To Max": 0}).outputs[0]
    f = n.math("MINIMUM", 1, n.math("ADD", n.math("MULTIPLY", crack, .16), n.add("ShaderNodeMapRange", {"Value": a, "From Min": .40, "From Max": .72, "To Min": .04, "To Max": .04 + frost}).outputs[0]))
    b.inputs["Base Color"].default_value = (*tint, 1)
    b.inputs["Roughness"].default_value = .13
    n.link(n.math("ADD", .05, n.math("MULTIPLY", f, .30)), b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = .8
    n.link(n.add("ShaderNodeBump", {"Height": f, "Strength": .25, "Distance": .02}).outputs[0], b.inputs["Normal"])
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MINIMUM", 1, n.math("ADD", f, .18)), 1: n.add("ShaderNodeBsdfTransparent", {"Color": (.86, .93, .96, 1)}).outputs[0], 2: b.outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def _pond(ctx, name="pondwater", bed=(.085, .060, .038), ripple=.35):
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    w = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, 2.4, 1)}).outputs[0], "W": 0.0, "Scale": 3.4, "Detail": 5}, noise_dimensions="4D")
    for f in (0, ctx.frames):
        w.inputs["W"].default_value = 1.1 * f / ctx.fps
        w.inputs["W"].keyframe_insert("default_value", frame=f)
    silt = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .8, "Detail": 6}).outputs[0]
    n.link(n.ramp(silt, [(.3, tuple(c * .6 for c in bed)), (.7, tuple(c * 1.5 for c in bed))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .05, .7
    n.link(n.add("ShaderNodeBump", {"Height": w.outputs[0], "Strength": ripple, "Distance": .06}).outputs[0], b.inputs["Normal"])
    return m


def frozen_playa(ctx):
    """The lake that is hardly ever wet. state=night: one sheet of window-thin ice under the stars. state=melt: morning sun, the sheet breaks, and stones start to slide."""
    melt, F, fps, r = ctx.p.get("state", "night") == "melt", ctx.frames, ctx.fps, random.Random(20)
    look = "desert" if melt else "stars"
    sc.mood(look, (0, 3, 0), (-7, 6.0, 3.6) if melt else None)
    _range()
    shore = -.95                                           # dry mud where Milo stands, water beyond
    _playa([], _mud("playa_wet", (.95, .88, .82), .95, .55), y=(-9, shore + .6), step=.08)
    _pebbles(r, 160, ((-6, 8), (-5, shore - .1)))
    edge = lambda x: shore + .22 * noise.noise(Vector((x * .8, 0, 3))) + .10 * math.sin(x * 1.7)
    N = 90
    xs = [-90, -30] + [-12 + 26 * i / N for i in range(N + 1)] + [32, 90]
    st.mesh_obj("pond", [(x, edge(x), .012) for x in xs] + [(x, 130, .012) for x in xs], [(i, i + 1, len(xs) + i + 1, len(xs) + i) for i in range(len(xs) - 1)], _pond(ctx, "pond" + str(melt), ripple=.35 if melt else .02), False)
    ice = _pane("pane" + str(melt), .62 if melt else .50, (.74, .82, .86) if melt else (.50, .64, .82))
    drift = lambda t: .17 * t * st.smooth(t / 1.0)
    root = st.empty("floes", (0, 0, 0))
    if melt:
        P = [(x * 1.42 + r.uniform(-.55, .55), .9 + y * 1.30 + r.uniform(-.5, .5)) for x in range(-8, 9) for y in range(15)]
        ps = _cells(P, (-12, 13, -.55, 21), .10)
        ps += _cells([(x * 4.2 + r.uniform(-1.6, 1.6), 23 + y * 3.4 + r.uniform(-1.3, 1.3)) for x in range(-9, 10) for y in range(8)], (-40, 42, 21.2, 50), .28)
    else:
        ps = []                                             # one whole sheet, frozen right up to the ragged shore
        st.mesh_obj("sheet", [(x, edge(x) - .05 + .06 * noise.noise(Vector((x * 5, 1, 0))), .020) for x in xs] + [(x, 130, .020) for x in xs], [(i, i + 1, len(xs) + i + 1, len(xs) + i) for i in range(len(xs) - 1)], ice, False)
    for i, ((px, py), poly) in enumerate(ps):
        if melt and (r.random() < .17 or (abs(px) < 9 and py < .9 and r.random() < .5)):
            continue
        k = r.uniform(.86, 1.0) if melt else 1
        q = [((x - px) * k, (y - py) * k) for x, y in poly]
        o = st.mesh_obj("sheet", [(x, y, .050) for x, y in q] + [(x, y, .016) for x, y in q], [tuple(range(len(q)))] + [(j, (j + 1) % len(q), len(q) + (j + 1) % len(q), len(q) + j) for j in range(len(q))], ice, False, root)
        o.location = (px, py, 0)
        if melt and py < 9:
            for f in range(0, F + 8, 8):
                t = f / fps
                o.rotation_euler = (.004 * math.sin(t * 1.2 + i), .004 * math.sin(t + i * 2), .010 * t * (1 if i % 2 else -1))
                o.keyframe_insert("rotation_euler", frame=f)
    spots = ((1.65, 1.25, .50), (3.7, 3.4, .36), (-1.9, 4.2, .34), (.5, 5.6, .32), (5.0, 6.8, .38), (-4.4, 7.6, .34), (2.4, 9.0, .36))
    stones = [_boulder(s * 2.3, (0, 2, 3, 1)[i % 4], (x, y, -.05), r.uniform(0, 6)) for i, (x, y, s) in enumerate(spots)]
    if melt:
        for f in range(0, F + 3, 3):
            d = drift(f / fps)
            root.location = (d, -.18 * d, 0)
            root.keyframe_insert("location", frame=f)
            for o, (x, y, s) in zip(stones, spots):
                o.location = (x + d, y - .18 * d, -.03)
                o.keyframe_insert("location", frame=f)
        heap = _pane("heap", .85, (.84, .90, .92))
        for o, (x, y, s) in zip(stones, spots):            # broken slivers piling on the pushed side
            for j in range(9 if y < 5 else 4):
                w = s * r.uniform(.25, .60)
                g = st.mesh_obj("sliver", [(-w, -w * .5, 0), (w * .7, -w * .6, 0), (w, w * .4, 0), (-w * .5, w * .7, 0)], [(0, 1, 2, 3)], heap, False, root)
                g.location, g.rotation_euler = (x - s * (1.05 + .35 * r.random()), y + r.uniform(-.75, .75) * s, .07 + .20 * s * r.random()), (r.uniform(-.5, .5), r.uniform(-1.0, -.2), r.uniform(0, 3))
        st.light("AREA", (-3.8, -5.0, 4.8), (.8, .8, .8), 150, (1, .88, .72), 3).visible_glossy = False
        st.motes(60, ((-5, 6), (-2, 11), (.1, 2.2)), .005, st.glow("glitter", (1, .95, .85), 2.2), F, (.6, 0, 0), 3)
    else:
        st.motes(110, ((-5, 6), (-2, 9), (.08, 3.0)), .005, st.glow("glitter", (.80, .90, 1), 1.2), F, (.03, 0, -.10), 5)
        for p, t, e, c, w in (((-3.8, -4.8, 4.8), (.8, .8, .7), 45, (1, .84, .66), 2.4), ((5.0, 4.4, 5.0), (1.4, 1.6, .3), 110, (.46, .64, 1), 3)):
            st.light("AREA", p, t, e, c, w).visible_glossy = False
    st.camera((-.5, -7.9, 2.35), (.20, 2, 2.35), ctx.move, ctx.amount, F, 29, (1.6, 1.2, .6), 6)
    sc.finish(look)


def rock_push(ctx):
    """The answer, close up: a few inches of clear water over soft mud, thin sheets of ice leaning on a big stone, and the furrow it leaves as it slides."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(4)
    sc.mood("desert", (0, 3, 0), (-7, 4.0, 4.2))
    _range()
    X, Y, Z = .75, 1.0, .10                                 # where the stone starts, and the water level
    go = lambda t: 1.25 * st.smooth((t - .3) / max(1.5, F / fps - .5))
    edge = lambda x: -1.15 + .22 * noise.noise(Vector((x * .8, 0, 3))) + .12 * math.sin(x * 1.7)
    _playa([], _mud("playa_wet", (.95, .88, .82), .95, .55), y=(-9, -.4), step=.08)
    _pebbles(r, 160, ((-6, 8), (-5, -1.3)))
    # soft wet mud under the water, with the furrow already cut behind the stone
    bed, n, b = st.material("softmud")
    pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
    c, q, d = sc.photo(n, "brown_mud_03", .40)
    n.link(sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .8, "Value": 1.5, "Color": c}).outputs[0], (1, .82, .64)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .35
    n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": .6, "Distance": .05}).outputs[0], b.inputs["Normal"])

    def floor(x, y):
        z = -.02 - .10 * st.smooth((y - edge(x)) / .7) + .015 * st.fbm(x, y, .5, 4, 3)
        if x < X + .3:
            q = abs(y - Y - .05 * math.sin(x * 1.3))
            z += (-.07 * math.exp(-(q / .50) ** 4) + .10 * math.exp(-((q - .68) / .13) ** 2) * (.7 + .5 * st.fbm(x, y, .3, 3, 5))) * st.smooth((X + .3 - x) / .5)
        return z
    st.terrain("lakefloor", 26, 520, floor, bed, (0, 11.8))
    m, n, b = st.material("shallows")
    w = n.add("ShaderNodeMapping", {"Vector": n.add("ShaderNodeNewGeometry").outputs["Position"], "Scale": (2.6, 4.6, 1)})
    sc._run(ctx, m, w, (-.35, .10, .7))
    rip = n.add("ShaderNodeTexNoise", {"Vector": w.outputs[0], "Scale": 1.0, "Detail": 4, "Roughness": .5}).outputs[0]
    nrm = n.add("ShaderNodeBump", {"Height": rip, "Strength": .35, "Distance": .05}).outputs[0]
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MINIMUM", 1, n.math("ADD", n.add("ShaderNodeFresnel", {"IOR": 1.33, "Normal": nrm}).outputs[0], .04)), 1: n.add("ShaderNodeBsdfTransparent", {"Color": (.70, .80, .78, 1)}).outputs[0], 2: n.add("ShaderNodeBsdfGlossy", {"Roughness": .04, "Normal": nrm}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    xs = [-90, -30] + [-12 + 26 * i / 90 for i in range(91)] + [32, 90]
    st.mesh_obj("water", [(x, edge(x) + .18, Z - .08) for x in xs] + [(x, 130, Z - .08) for x in xs], [(i, i + 1, len(xs) + i + 1, len(xs) + i) for i in range(len(xs) - 1)], m, False).visible_shadow = False
    Z -= .08
    stone = _boulder(2.05, 0, (X, Y, -.20), 1.1)
    mud = st.empty("bow", (X, Y, 0))                        # mud the stone heaps up in front of itself
    for i in range(26):
        a = -1.35 + 2.7 * i / 25
        k = r.uniform(.8, 1.5)
        o = st.rock("clod", (.13 * k, .11 * k, .075 * k), bed, i, 3, .4)
        o.location, o.parent = (1.05 * math.cos(a) + r.uniform(-.06, .06), .95 * math.sin(a), Z - .03), mud
    ice, floes = _pane("pane_push", .62, (.78, .86, .90)), st.empty("floes", (0, 0, 0))
    P = [(x * 1.25 + r.uniform(-.45, .45), .1 + y * 1.15 + r.uniform(-.4, .4)) for x in range(-9, 9) for y in range(13)]
    for i, ((px, py), poly) in enumerate(_cells(P, (-12, 11, -.62, 15.6), .07) + _cells([(x * 3.6 + r.uniform(-1.4, 1.4), 17.5 + y * 3.2 + r.uniform(-1.2, 1.2)) for x in range(-9, 10) for y in range(10)], (-36, 38, 15.7, 50), .22)):
        if (px > X - .75 and px < X + 4.4 and abs(py - Y) < 1.35) or r.random() < .10:
            continue
        o = st.mesh_obj("sheet", [(x - px, y - py, .040) for x, y in poly] + [(x - px, y - py, .0) for x, y in poly], [tuple(range(len(poly)))] + [(j, len(poly) + j, len(poly) + (j + 1) % len(poly), (j + 1) % len(poly)) for j in range(len(poly))], ice, False, floes)
        o.location = (px, py, Z + .004)
        if py < 8:
            for f in range(0, F + 8, 8):
                t = f / fps
                o.rotation_euler = (.004 * math.sin(t * 1.2 + i), .004 * math.sin(t + i * 2), 0)
                o.keyframe_insert("rotation_euler", frame=f)
    heap = _pane("heap", .80, (.84, .90, .92))
    for j in range(46):                                      # splinters riding up against the stone
        w_, a = r.uniform(.14, .42), r.uniform(-1.15, 1.15)
        k = [(w_ * r.uniform(.6, 1.1) * math.cos(TAU * i / 6 + r.uniform(-.3, .3)), w_ * r.uniform(.5, .9) * math.sin(TAU * i / 6)) for i in range(6)]
        g = st.mesh_obj("sliver", [(x, y, 0) for x, y in k], [tuple(range(6))], heap, False, floes)
        g.modifiers.new("t", "SOLIDIFY").thickness = .025
        d = r.random()
        g.location, g.rotation_euler = (X - (.92 + .42 * d) * math.cos(a), Y + 1.0 * math.sin(a), Z + .06 + .34 * (1 - d) * r.random()), (r.uniform(-.9, .9), r.uniform(-1.2, .35), r.uniform(0, TAU))
    for fr in range(0, F + 2, 2):
        d = go(fr / fps)
        stone.location, mud.location, floes.location = (X + d, Y, -.20), (X + d, Y, 0), (d, 0, 0)
        for o in (stone, mud, floes):
            o.keyframe_insert("location", frame=fr)
    st.motes(70, ((-3, 6), (0, 6), (.3, 2.6)), .005, st.glow("breeze", (.90, .96, 1), 1.4), F, (1.5, 0, 0), 7)   # the light breeze
    st.light("AREA", (-3.8, -5.0, 4.8), (.8, .8, .8), 150, (1, .88, .72), 3).visible_glossy = False
    st.camera((-.4, -7.2, 2.9), (.35, 2, 1.95), ctx.move, ctx.amount, F, 29, (1.4, 1.2, .8), 6)
    sc.finish("desert")


ALL = (racetrack, dust_devil, gps_rocks, frozen_playa, rock_push)
GOLD = ((1, .74, .48), (.62, .80, 1), .9)
SETS = {
    "racetrack": dict(hero=(1.6, 1.2, .8), at=(-1.10, -2.4, None), scale=.80, yaw=30, look=(1.5, 1.0, .6), outfit="none", act="amazed", cam=((-.5, -7.9, 2.35), (.20, 2, 2.35), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=GOLD),
    "dust_devil": dict(hero=(2.4, 9, 4), at=(-1.10, -2.5, None), scale=.80, yaw=26, look=(2.4, 9, 4.5), outfit="none", act="brace", cam=((-.5, -8.2, 2.1), (.20, 2, 2.75), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=GOLD),
    "gps_rocks": dict(hero=(1.45, .8, .9), at=(-1.10, -2.4, None), scale=.80, yaw=30, look=(1.45, .8, .9), outfit="none", act="point", cam=((-.5, -7.9, 2.35), (.20, 2, 2.40), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=GOLD),
    "frozen_playa": dict(hero=(1.6, 1.2, .6), at=(-1.10, -2.5, None), scale=.80, yaw=30, look=(1.6, 1.2, .6), outfit="none", act="amazed", cam=((-.5, -7.9, 2.35), (.20, 2, 2.35), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=GOLD),
    "rock_push": dict(hero=(1.45, 1.0, .75), at=(-1.10, -2.5, None), scale=.80, yaw=30, look=(1.5, 1.0, .7), outfit="none", act="point", cam=((-.4, -7.2, 2.9), (.35, 2, 1.95), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=GOLD),
}
