"""Eternal Flame Falls: a flame that burns behind a waterfall. The falls by day and lit at night, inside the grotto, the shale far below, the kettle and the cup of tea, and a hillside that has always burned."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_falls as fa
import scenes_ghost as gs
import scenes_green as gr
import scenes_hell as hl
import scenes_pigeon as pg
import scenes_sky as sky
import studio as st

TAU = math.tau
_get, _bump = fa._get, fa._bump


def _shale(name="shale", dark=(.016, .017, .019), light=(.125, .120, .115), moss=.6, layer=7.0, wet=.22):
    """Thin-bedded grey rock: hundreds of level layers, broken edges, damp shine, moss on the shelves."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .8, "Detail": 11, "Roughness": .66}).outputs[0]
    bed = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (.55, .55, layer)}).outputs[0], "Scale": 1.5, "Detail": 10, "Roughness": .70, "Distortion": .15}).outputs[0]
    grit = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 18, "Detail": 6, "Roughness": .75}).outputs[0]
    k = n.math("ADD", n.math("MULTIPLY", bed, .62), n.math("ADD", n.math("MULTIPLY", a, .24), n.math("MULTIPLY", grit, .14)))
    col = n.ramp(k, [(.38, dark), (.50, tuple((p + q) / 2.4 for p, q in zip(dark, light))), (.62, light)])
    if moss:
        up = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]
        g = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": up, "From Min": .45, "From Max": .85}).outputs[0], n.add("ShaderNodeMapRange", {"Value": a, "From Min": .46, "From Max": .60}).outputs[0])
        col = n.add("ShaderNodeMix", {0: n.math("MULTIPLY", g, moss), 6: col, 7: n.ramp(grit, [(.35, (.014, .034, .008)), (.65, (.075, .125, .026))])}, data_type="RGBA").outputs[2]
    n.link(col, b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": a, "From Min": .35, "From Max": .65, "To Min": wet, "To Max": .75}).outputs[0], b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": k, "Strength": 1.0, "Distance": .16}).outputs[0], b.inputs["Normal"])
    return m


GX, GY, GZ = 1.50, 3.05, 1.55                              # the grotto mouth


def _ravine():
    """Shale ravine: a stepped fall of ledges with a small hollow low in the face. Returns the ground height."""
    def h(x, y):
        n1 = st.fbm(x, y, 2.4, 6, 5)
        d = y - 3.1 - .55 * n1 - .10 * (x - GX) ** 2 * .35
        z = 5.6 * st.smooth(d / 2.3) ** .72
        side = st.smooth((abs(x - 1.1 + .6 * st.fbm(y, x, 2.4, 4, 6)) - 3.9 + .22 * min(0, y - 3)) / 1.9)
        z = max(z, 5.9 * side * st.smooth((y + 5.2) / 3.6))
        z += .22 * st.fbm(x, y, .8, 5, 9)
        z = fa._step(z, .30, .9) * .78 + z * .22
        bed = -.20 + .42 * st.smooth((.9 - y - .8 * st.fbm(x, y, 1.6, 5, 5)) / 1.0)
        z = max(z, bed)
        f = _bump(x, y, -1.1, -2.5, 1.4)
        return z * (1 - f) + .20 * f + .03 * st.fbm(x, y, .4, 4, 8) * (1 - f)
    st.terrain("ravine", 24, 620, h, _shale(), (1, 5))
    return h


def _grotto(ctx, lit, k=1.0):
    """The hollow, as an overhanging shell of rock with a black inside; the flame stands on its floor."""
    rock, dark = _shale(), _get("grottodark", (.006, .006, .007), (.030, .027, .024), (.7, .9), 3, .6)
    A, v = 40, []
    for ring, (sc, dy) in enumerate(((1.72, .34), (1.52, -.10), (1.26, -.16), (1.10, .06))):
        for i in range(A):
            a = TAU * i / A
            q = sc * (1 + .13 * st.fbm(math.cos(a) * 1.7, math.sin(a) * 1.7, 1, 4, 3 + (ring > 1)))
            v.append((GX + .74 * q * math.cos(a), GY + dy, GZ + (.66 * q * math.sin(a) if math.sin(a) > 0 else .46 * q * math.sin(a))))
    st.mesh_obj("grottolip", v, [(j * A + i, j * A + (i + 1) % A, (j + 1) * A + (i + 1) % A, (j + 1) * A + i) for j in range(3) for i in range(A)], rock, True)
    v2, D = [], 10
    for j in range(D + 1):
        u = j / D
        for i in range(A):
            a = TAU * i / A
            q = 1.12 * math.sqrt(max(0, 1 - u ** 2.4)) * (1 + .10 * st.fbm(math.cos(a) * 2, math.sin(a) * 2 + u * 2, 1, 4, 7))
            v2.append((GX + .74 * q * math.cos(a), GY + .05 + 1.0 * u, GZ + (.66 * q * math.sin(a) if math.sin(a) > 0 else .46 * q * math.sin(a))))
    st.mesh_obj("grottohole", v2, [(j * A + i, (j + 1) * A + i, (j + 1) * A + (i + 1) % A, j * A + (i + 1) % A) for j in range(D) for i in range(A)], dark, True)
    if lit:
        hl._fires(ctx, [(GX - .06, GY - .02, GZ - .46, 1.28 * k), (GX + .24, GY + .10, GZ - .44, .84 * k), (GX - .32, GY + .10, GZ - .42, .72 * k)], 3)
        hl._glowlamp(ctx, (GX, GY + .10, GZ - .02), 26 * k, .18, 2, (1, .42, .10), .10)
        hl._glowlamp(ctx, (GX, GY - .85, GZ - .30), 34 * k, .5, 5, (1, .42, .10), .10)


def _fallwater(ctx, dens=.80):
    wm = fa._watermat(ctx, "ravinefall", 3.6, dens, (.84, .90, .94), (.16, .19, .20), (12, .36), .08)
    zs = [(7.4, 5.75), (5.45, 5.55), (4.70, 4.9), (4.10, 3.95), (3.45, 3.05), (2.72, 2.30), (2.52, 1.4), (2.42, .55), (2.30, -.10)]
    fa._sheet([(GX + .04, y, z) for y, z in zs], [.55, .62, .72, .85, .95, 1.00, 1.05, 1.10, 1.18], wm, 3, .10, cols=34)
    fa._sheet([(GX - 1.0, y + .08, z) for y, z in zs[2:]], [.16, .22, .26, .26, .24, .28, .32], wm, 6, .07)
    fa._sheet([(GX + 1.25, y + .06, z) for y, z in zs[2:]], [.14, .20, .22, .24, .20, .24, .30], wm, 8, .07)


def flame_falls(ctx):
    """A small shale ravine in the woods: water slides down the ledges like a curtain, and in a hollow behind it, a real flame is burning. show=day: autumn light. show=night: the flame lights the water from behind. show=out: night, and the hollow is dark."""
    F, r = ctx.frames, random.Random(35)
    show = ctx.p.get("show", "day")
    night = show != "day"
    if night:
        st.world_stars(.6, (.006, .012, .030))
    else:
        sky._daysky((.080, .180, .380), (.92, .84, .72), .80, .55)
    h = _ravine()
    _grotto(ctx, show != "out")
    _fallwater(ctx, .74)
    fa._river(ctx, "ravinepool", 13, (1.6, .8), .02, (.1, -.5), ((GX, 2.2, 1.7),), (.012, .018, .018))
    fa._spray(ctx, r, (GX, 2.05, .05), .95, 70, .70, .9)
    fa._woods(r, 40, (-9, 12), (5.6, 17), h, lambda x, y, z: z > 4.9 and abs(x - GX) > 1.6, (.42, .80), .6)
    fa._woods(r, 9, (-7, -3.0), (0, 6), h, lambda x, y, z: z > 4.2, (.40, .62), .7)
    for i in range(24):
        x, y, s = r.uniform(-3.0, 5.2), r.uniform(-.9, 2.2), r.uniform(.10, .36)
        if math.hypot(x + 1.1, y + 2.4) < 1.5 or abs(x - GX) < .9 and y > .8 or x < .3 and y < .2:
            continue
        o = st.rock("slabrock", (s, s * .85, s * .34), _shale(), i, 3, .3)
        o.location, o.rotation_euler = (x, y, h(x, y) + s * .12), (r.uniform(-.2, .2), 0, r.uniform(0, 6))
    fa._leaves(ctx, r, 80, ((-4, 5), (-3.4, 1.2)), h)
    if night:
        st.light("SUN", (-5, 3, 8), (1.5, 3, 1), .55 if show != "out" else .8, (.56, .72, 1), .05)
        st.light("AREA", (-3.8, -4.8, 4.8), (.2, .6, 1), 90, (.60, .74, 1), 3).visible_glossy = False
        st.light("AREA", (4.8, -4.2, 5.4), (1.4, 2.5, 2), 120, (.40, .58, 1), 3.2).visible_glossy = False
        st.light("AREA", (.4, 1.6, 7.6), (GX, 3.6, 2.4), 130, (.56, .74, 1), 2.4).visible_glossy = False
        if show != "out":
            hl._glowlamp(ctx, (GX - .1, 1.6, 1.2), 55, .8, 7, (1, .52, .20), .10)
    else:
        st.light("SUN", (-5, -5, 9), (1.5, 4, 2), 3.6, (1, .90, .74), .06)
        st.light("AREA", (5, -4.5, 5.5), (1.6, 3, 2), 460, (.62, .78, 1), 3.4).visible_glossy = False
        st.light("AREA", (-3.6, -4.8, 4.6), (.6, 3, 2.4), 420, (1, .90, .76), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.8), (.30, 1.7, 2.45), ctx.move, ctx.amount, F, 29, (1.4, 2.6, 1.8), 6)
    st.grade((.05, .08, .14) if night else (.70, .76, .78), 11, 55, .34 if night else .20, .45, 1.1, .14 if night else .10)


def flame_inside(ctx):
    """Inside the hollow, looking out: the flame dances on bare rock, and beyond it the falling water shines like glass."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(8)
    st.world_color((.014, .016, .020), .5)
    rock = _shale("grottoshale", (.018, .015, .014), (.170, .128, .100), 0, 5.0, .30)
    # a wide stone mouth: thick ring of ledges with the light outside
    A, rings, v = 90, ((9.0, -7.0), (6.6, -2.0), (5.0, 1.0), (4.1, 3.6), (3.55, 5.2), (3.6, 6.2), (4.6, 6.9), (12, 7.4)), []
    M = []
    for (R0, y0), (R1, y1) in zip(rings, rings[1:]):
        for q in range(14):
            u = q / 14
            M.append((R0 + (R1 - R0) * u, y0 + (y1 - y0) * u))
    M.append(rings[-1])
    for R, y in M:
        for i in range(A):
            a = TAU * i / A
            q = R * (1 + .16 * st.fbm(math.cos(a) * 1.8, math.sin(a) * 1.8 + y * .25, 1, 5, 4))
            z = 2.7 + q * .92 * math.sin(a)
            z = fa._step(z, .38, .8) * .6 + z * .4
            v.append((1.1 + q * .92 * math.cos(a), y, max(z, -.3)))
    st.mesh_obj("mouth", v, [(j * A + i, j * A + (i + 1) % A, (j + 1) * A + (i + 1) % A, (j + 1) * A + i) for j in range(len(M) - 1) for i in range(A)], rock, True)

    def h(x, y):
        z = .16 * st.fbm(x, y, 1.3, 6, 3)
        z = fa._step(z + .45 * _bump(x, y, 1.5, 2.6, 1.5), .13, .9) * .8 + z * .2
        return z * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("floor", 20, 420, h, rock, (0, 0))
    z0 = h(1.5, 2.5)
    hl._fires(ctx, [(1.5, 2.5, z0, 1.9), (1.95, 2.7, z0, 1.2), (1.05, 2.75, z0, 1.05), (1.6, 2.1, z0, .7), (2.3, 2.4, z0, .55)], 5)
    hl._glowlamp(ctx, (1.5, 2.3, 1.2), 420, .5, 1, (1, .50, .17), .09)
    hl._glowlamp(ctx, (1.2, .8, 2.6), 160, 1.0, 4, (1, .54, .22), .09)
    # the curtain and the day beyond it
    m, n, b = st.material("daybeyond")
    g = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Generated"]}).outputs
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": .55, "Detail": 7}).outputs[0]
    n.link(n.add("ShaderNodeEmission", {"Color": n.ramp(n.math("ADD", g[2], n.math("MULTIPLY", n.math("SUBTRACT", a, .5), .6)), [(.15, (.030, .055, .030)), (.45, (.20, .24, .09)), (.62, (.55, .42, .16)), (.85, (.72, .82, .90))]), "Strength": .85}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    st.box("beyond", (22, .05, 16), (1.1, 12, 4), m, 0)
    wm = fa._watermat(ctx, "curtain", 5.0, .72, (.80, .90, .98), (.16, .26, .30), (5.0, .20), .30)
    for i, (y, w, sd) in enumerate(((6.7, 4.2, 2), (7.2, 4.6, 9))):
        fa._sheet([(1.1, y, 9), (1.1, y, 5), (1.1, y - .1, 2.5), (1.1, y - .15, -.6)], [w] * 4, wm, sd, .25, cols=70)
    q = st.light("AREA", (1.1, 9.0, 4.6), (1.1, 0, .6), 900, (.72, .88, 1), 5)
    q.visible_camera = False
    drop = dr.hide(dr.ball("drip", 1, st.glow("dropglow", (.90, .95, 1), 1.0), (0, 0, 0), None, 1, 8))
    for i in range(26):                                      # drips from the roof
        x, y, ph, sp = r.uniform(-2, 4.5), r.uniform(3.0, 6), r.random(), r.uniform(.5, .9)
        o = dr.copy(drop, (x, y, 5), (0, 0, 0), .02)
        for f in range(0, F + 2, 2):
            u = (f / fps * sp + ph) % 1
            o.location.z = 5.6 - 5.6 * u * u
            o.scale = (.012, .012, .02 + .10 * u)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    dr.embers(ctx, (1.5, 2.5, z0 + .8), 26, 3)
    st.light("AREA", (-3.6, -4.6, 4.4), (0, 0, .8), 120, (1, .78, .56), 2.2).visible_glossy = False
    st.light("AREA", (4.2, -4.0, 4.8), (1, 1.6, .8), 120, (.56, .72, 1), 2.6).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 28, (1.5, 2.5, 1.6), 5)
    st.grade(bloom=.7, threshold=1.0, exposure=.14)


def flame_deep(ctx):
    """Far underground, a cut through dark shale: thin layers bent and split by a fault, and beads of glowing gas creeping up the cracks toward a spark of light at the top."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(400)
    st.world_color((.012, .010, .012), .5)
    rock = _shale("deepshale", (.014, .013, .015), (.190, .155, .130), 0, 6.0, .28)
    # a wall in relief: layers step in and out, offset across the fault
    FX = lambda z: 1.3 + .42 * (z - 3) * .55 + .25 * math.sin(z * 1.3)
    N, K, v = 300, 300, []
    for j in range(K + 1):
        z = -.4 + 9.4 * j / K
        for i in range(N + 1):
            x = -6.5 + 14 * i / N
            s = z + (.75 if x > FX(z) else 0) + .30 * st.fbm(x, 0, 4, 3, 2) + .10 * x
            lay = st.fbm(s * 2.6, 0, .55, 4, 7)
            y = 4.6 - .55 * lay - .28 * st.fbm(x, z, 1.0, 5, 3) + .10 * abs(x - 1) ** 1.4 * -.35
            g = math.exp(-((x - FX(z)) / .12) ** 2)
            v.append((x, y + .95 * g, z))
    st.mesh_obj("strata", v, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(K) for i in range(N)], rock, True)
    h = lambda x, y: (.14 * st.fbm(x, y, 1.2, 6, 3) + .10 * st.fbm(x, y, .4, 4, 5)) * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("floor", 22, 320, h, rock, (0, 0))
    for i in range(40):
        x, y, s = r.uniform(-4, 6), r.uniform(.6, 4), r.uniform(.10, .50)
        o = st.rock("slabrock", (s, s * .8, s * .30), rock, i, 3, .3)
        o.location, o.rotation_euler = (x, y, h(x, y) + s * .15), (r.uniform(-.4, .4), r.uniform(-.3, .3), r.uniform(0, 6))
    # gas: beads that join the fault from the sides and climb it
    gas = [st.glow("gasbead%d" % i, c, s) for i, (c, s) in enumerate((((.20, .62, 1), 5.0), ((.40, .85, 1), 4.0), ((1, .62, .22), 5.0)))]
    bead = [dr.hide(dr.ball("bead", 1, g, (0, 0, 0), None, 1, 14)) for g in gas]
    for i in range(230):
        z0, sd, ph, sp, s = r.uniform(-.2, 4.6), r.choice((-1, 1)), r.random(), r.uniform(.10, .17), r.uniform(.016, .048)
        x0 = FX(z0) + sd * r.uniform(.8, 3.6)
        o = dr.copy(bead[i % 2 if i % 9 else 2], (0, 0, 0), (0, 0, 0), .01)
        o.visible_shadow = False
        for f in range(0, F + 2, 2):
            u = (f / fps * sp + ph) % 1
            if u < .45:                                      # seeping along a layer
                q = u / .45
                x, z, y = x0 + (FX(z0) - x0) * q ** 1.4, z0 + .18 * math.sin(q * 6 + i) * (1 - q), 3.55 + .35 * q
            else:
                q = (u - .45) / .55
                z = z0 + (8.4 - z0) * q ** 1.25
                x, y = FX(z) + .07 * math.sin(q * 22 + i), 3.95
            k = s * st.smooth(u / .08) * st.smooth((1 - u) / .06)
            o.location, o.scale = (x, y, z), (max(.001, k),) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    st.tube("faultglow", [(FX(z), 5.15, z) for z in [q * .3 for q in range(0, 30)]], .045, st.glow("faultlight", (.16, .48, .95), 2.4))
    for z in (1.0, 2.6, 4.2, 5.8, 7.2):
        q = st.light("POINT", (FX(z), 3.6, z), (0, 0, 0), 26, (.32, .68, 1), .3)
        q.visible_camera = q.visible_glossy = False
    q = st.light("SPOT", (FX(8) + .2, 3.0, 9.4), (FX(4), 3.8, 3), 1500, (1, .60, .26), .4)
    q.data.spot_size, q.data.spot_blend, q.visible_camera = .7, .9, False
    st.light("AREA", (-3.6, -4.6, 5.2), (.4, 4, 3), 900, (1, .78, .56), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -3.0, 5.6), (1.4, 4.2, 3), 700, (.46, .62, 1), 2.6).visible_glossy = False
    st.motes(70, ((-3, 5), (-1, 4), (.3, 6)), .006, st.glow("rockdust", (1, .84, .64), 1.6), F, (.02, 0, .03), 5)
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.75), ctx.move, ctx.amount, F, 28, (1.4, 3.6, 2.8), 6)
    st.grade(bloom=.7, threshold=1.0, exposure=.16)


def flame_tea(ctx):
    """A geologist's camp table at dusk: a slab of shale with a thermometer, an iron kettle at a rolling boil, and beside it a cup of tea that is only warm."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(100)
    sky._daysky((.060, .090, .220), (.98, .56, .34), .70, .5)
    ground = _get("leaflitter", (.050, .034, .018), (.185, .125, .062), (.85, .98), 1.4, .9, 22)
    h = lambda x, y: .10 * st.fbm(x, y, 1.7, 6, 2) * (1 - _bump(x, y, -1.1, -2.5, 1.5)) + 1.2 * st.smooth((y - 12) / 9)
    st.terrain("clearing", 60, 360, h, ground, (0, 22))
    wood = gs._wood("tablewood", (.080, .046, .024), (.265, .170, .098))
    TX, TY, T = 1.18, -.30, 1.50
    for i in range(5):
        st.box("tableplank", (3.5, .30, .08), (TX, TY - .62 + i * .31, T - .04), wood, .012)
    for x in (-1.5, 1.5):
        st.tube("tableleg", [(TX + x - .2, TY - .6, 0), (TX + x, TY, T * .5), (TX + x + .15, TY + .55, T - .06)], .045, wood)
        st.tube("tableleg", [(TX + x - .2, TY + .6, 0), (TX + x, TY, T * .5), (TX + x + .15, TY - .55, T - .06)], .045, wood)
    iron, brass = _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4), _get("lampbrass", (.33, .21, .06), (.60, .42, .15), (.2, .35), 5, .2, metallic=1)
    # burner and kettle
    KX_, KY_ = TX - .95, TY + .05
    st.lathe("burner", [(0, 0), (.22, 0), (.24, .03), (.16, .07), (.10, .10), (.10, .16), (0, .16)], brass, 32).location = (KX_, KY_, T)
    for i in range(3):
        a = TAU * i / 3 + .4
        st.tube("trivet", [(KX_ + .26 * math.cos(a), KY_ + .26 * math.sin(a), T), (KX_ + .27 * math.cos(a), KY_ + .27 * math.sin(a), T + .2), (KX_ + .16 * math.cos(a), KY_ + .16 * math.sin(a), T + .38)], .014, iron)
    hl._fires(ctx, [(KX_ + .09 * math.cos(a), KY_ + .09 * math.sin(a), T + .15, .22) for a in (0, 1.6, 3.2, 4.7)], 6)
    e = st.empty("kettle", (KX_, KY_, T + .39))
    st.lathe("kettlebody", [(0, 0), (.30, 0), (.37, .06), (.40, .20), (.36, .36), (.24, .47), (.16, .50), (.16, .53), (0, .53)], _get("kettleenamel", (.010, .045, .075), (.035, .110, .170), (.10, .22), 3, .1), 48, e)
    L = st.empty("lid", (0, 0, .53), e)
    st.lathe("kettlelid", [(0, 0), (.18, 0), (.17, .03), (.08, .07), (.03, .09), (.05, .13), (0, .16)], _get("kettleenamel", (.010, .045, .075), (.035, .110, .170), (.10, .22), 3, .1), 36, L)
    st.tube("spout", [(-.34, 0, .16), (-.52, 0, .28), (-.62, 0, .47)], .055, _get("kettleenamel", (.010, .045, .075), (.035, .110, .170), (.10, .22), 3, .1), e, lambda u: 1.3 - .55 * u)
    st.tube("bail", [(0, -.33, .34), (0, -.24, .72), (0, 0, .90), (0, .24, .72), (0, .33, .34)], .022, iron, e)
    for f in range(0, F + 1):
        L.location.z = .53 + .022 * abs(math.sin(f * 1.7)) * (.6 + .4 * math.sin(f * .31))
        L.rotation_euler = (.05 * math.sin(f * 1.3), .06 * math.sin(f * 1.9), 0)
        L.keyframe_insert("location", frame=f)
        L.keyframe_insert("rotation_euler", frame=f)
    pm = pg._smokemat("steampuff", (.80, .84, .88), .40)
    puff = dr.hide(dr.ball("steamball", 1, pm, (0, 0, 0), None, 1, 22))

    def steam(p, n, v, k, T_, side=0.0):
        for i in range(n):
            ph, a = i / n, r.uniform(0, 6)
            o = dr.copy(puff, p, (a, a * 2, 0), .01)
            o.visible_shadow = False
            for f in range(0, F + 2, 2):
                u = (f / fps / T_ + ph) % 1
                o.location = (p[0] + side * u ** .6 + .10 * math.sin(a + u * 5) * u, p[1] + .1 * u, p[2] + v * u)
                o.scale = (max(.001, k * (.18 + u) * st.smooth(u / .1) * st.smooth((1 - u) / .5)),) * 3
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("scale", frame=f)
    steam((KX_ - .63, KY_, T + .88), 16, 1.7, .42, 1.5, -.55)
    steam((KX_, KY_, T + .98), 8, 1.1, .22, 1.4)
    # the cup of tea
    CXX, CYY = TX + .15, TY - .25
    china = _get("china", (.62, .60, .55), (.84, .82, .77), (.08, .16), 2, .03)
    st.lathe("saucer", [(0, .01), (.16, .01), (.27, .05), (.28, .06), (.16, .03), (0, .03)], china, 48).location = (CXX, CYY, T)
    st.lathe("teacup", [(0, .03), (.09, .03), (.10, .05), (.16, .13), (.19, .26), (.20, .32), (.188, .32), (.175, .25), (.14, .13), (0, .07)], china, 48).location = (CXX, CYY, T)
    st.tube("cuphandle", [(CXX + .185, CYY, T + .27), (CXX + .29, CYY, T + .26), (CXX + .28, CYY, T + .16), (CXX + .165, CYY, T + .14)], .015, china)
    st.lathe("tea", [(0, .275), (.180, .275)], _get("teabrown", (.14, .040, .010), (.26, .090, .022), (.03, .08), 1, .02), 40).location = (CXX, CYY, T)
    steam((CXX, CYY, T + .30), 5, .55, .10, 3.2)
    # the slab of shale with a dial thermometer pushed in
    slab = _shale("deepshale", (.010, .010, .012), (.105, .090, .080), 0, 6.0, .28)
    for i in range(7):
        s = .50 - .025 * i
        k = 11
        rim = [(s * r.uniform(.88, 1.08) * math.cos(TAU * q / k), .66 * s * r.uniform(.88, 1.08) * math.sin(TAU * q / k)) for q in range(k)]
        z = T + .055 * i
        st.mesh_obj("slab", [(TX + 1.05 + a, TY + .05 + b_, z) for a, b_ in rim] + [(TX + 1.05 + a * .98, TY + .05 + b_ * .98, z + .052) for a, b_ in rim], [(q, (q + 1) % k, k + (q + 1) % k, k + q) for q in range(k)] + [tuple(range(k, 2 * k))], slab, False)
    st.tube("probe", [(TX + 1.05, TY - .02, T + .36), (TX + 1.05, TY - .06, T + .55), (TX + 1.05, TY - .10, T + .74)], .014, _get("boltsteel", (.30, .31, .32), (.55, .56, .57), (.2, .4), 5, .2, metallic=.9))
    d = st.empty("dial", (TX + 1.05, TY - .14, T + .92))
    d.rotation_euler = (-.25, 0, 0)
    for nm, prof, mt, y in (("dialcase", [(0, 0), (.24, 0), (.25, .03), (.24, .07), (0, .07)], brass, .04), ("dialface", [(0, .075), (.215, .075)], china, .04)):
        o = st.lathe(nm, prof, mt, 40, d)
        o.location, o.rotation_euler = (0, y, 0), (math.pi / 2, 0, 0)
    ink, red = _get("posterink", (.006, .006, .008), (.018, .018, .022), (.6, .8)), _get("valvered", (.30, .022, .016), (.56, .055, .040), (.25, .45), 4, .2)
    for i in range(13):
        a = math.radians(225 - 270 * i / 12)
        st.tube("tick", [(.17 * math.cos(a), -.040, .17 * math.sin(a)), (.185 * math.cos(a), -.040, .185 * math.sin(a)), (.20 * math.cos(a), -.040, .20 * math.sin(a))], .005 if i % 3 else .009, ink if i < 9 else red, d)
    nd = st.empty("needle", (0, -.045, 0), d)
    st.tube("needlebar", [(0, 0, -.04), (0, 0, .06), (0, 0, .16)], .007, red, nd)
    for f in range(0, F + 4, 4):
        nd.rotation_euler = (0, -1.05 + .02 * math.sin(f * .3), 0)
        nd.keyframe_insert("rotation_euler", frame=f)
    # hammer, notebook, lantern, forest
    st.tube("hammerhandle", [(TX + .55, TY + .50, T + .03), (TX + .85, TY + .58, T + .03), (TX + 1.25, TY + .66, T + .03)], .022, wood)
    st.box("hammerhead", (.09, .34, .07), (TX + 1.25, TY + .66, T + .04), iron, .015, (0, 0, .2))
    st.box("notebook", (.44, .32, .03), (TX - .25, TY + .45, T + .015), _get("bookgreen", (.012, .040, .024), (.035, .085, .055), (.6, .8), 4, .3), .01, (0, 0, .3))
    LX = TX + 1.55
    st.lathe("lantern", [(0, 0), (.13, 0), (.13, .06), (.09, .08), (.12, .24), (.09, .34), (.07, .36), (.10, .40), (0, .46)], dr.glass("lampglass", (1, .85, .6), 1.2), 28).location = (LX, TY + .45, T)
    dr.flame(ctx, (LX, TY + .45, T + .10), .13, 60, None, 4)
    fa._woods(r, 70, (-12, 15), (5.5, 24), h, lambda x, y, z: abs(x - 1) > 1.4 or y > 12, (.6, 1.15), .4)
    fa._leaves(ctx, r, 90, ((-4.5, 5), (-3.4, 3)), h)
    q = st.light("AREA", (KX_, KY_ - .6, T + 1.4), (KX_, KY_, T + .4), 26, (1, .62, .30), .6)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -4.4, 4.6), (1.0, .8, 1.4), 270, (1, .78, .54), 2.4)
    st.light("AREA", (4.6, -3.4, 5.0), (1.6, 1.2, 1.4), 240, (.50, .64, 1), 2.8).visible_glossy = False
    st.light("SUN", (-7, 6, 3), (1.5, 2, 1), 1.4, (1, .58, .34), .03)
    st.camera((-.5, -7.2, 2.7), (.45, 1.5, 1.85), ctx.move, ctx.amount, F, 31, (1.5, -.4, 1.8), 4.5)
    st.grade((.62, .42, .34), 14, 60, .30, .6, 1.0, .10)


def flame_hill(ctx):
    """Night on a bare hillside where gas has burned for longer than anyone remembers: a long low wall of fire, old stones, and two travellers warming their hands."""
    F, r = ctx.frames, random.Random(66)
    st.world_stars(1.0, (.004, .007, .018))
    soil = _get("scorched", (.055, .030, .018), (.235, .140, .080), (.85, .98), 1.2, .8, 16)

    def h(x, y):
        w = 5.4 + .6 * math.sin(x * .5) + .5 * st.fbm(x, 0, 2, 4, 3)
        z = 1.15 * st.smooth((y - w) / .7) + 5.0 * st.smooth((y - w - .4) / 9) + .8 * st.fbm(x, y, 5, 5, 2) * st.smooth((y - w) / 3)
        return z + .10 * st.fbm(x, y, 1.6, 6, 5) * (1 - _bump(x, y, -1.1, -2.5, 1.6))
    st.terrain("hill", 70, 460, h, soil, (0, 28))
    spots = []
    for i in range(46):
        x = -4.6 + 10.8 * i / 45 + r.uniform(-.08, .08)
        w = 5.4 + .6 * math.sin(x * .5) + .5 * st.fbm(x, 0, 2, 4, 3)
        spots.append((x, w - .02 + r.uniform(-.12, .2), h(x, w) - .05, r.uniform(.65, 1.45) * (1.25 if .2 < x < 3.4 else .8)))
    hl._fires(ctx, spots, 9)
    for i, x in enumerate((-3.4, -1.0, 1.2, 3.2, 5.4)):
        hl._glowlamp(ctx, (x, 4.7, 1.1), 260, .7, i, (1, .46, .14), .08)
    stone = dr.blocks("oldstone", (.090, .070, .052), (.240, .195, .150), (.05, .04, .03), (1.6, 1.6, 2.2), 1.0, .7, (.8, .95))
    for x, y, H in ((-3.2, 3.9, 1.5), (4.6, 3.8, 2.1), (3.9, 3.2, .7)):   # leftovers of a fire shrine
        st.box("pillar", (.55, .55, H), (x, y, h(x, y) + H / 2), stone, .05, (.02, .03, x))
    st.box("lintel", (1.7, .5, .30), (4.0, 3.9, 2.35), stone, .04, (0, .12, .1))
    for i in range(34):
        x, y, s = r.uniform(-6, 7), r.uniform(1.0, 4.8), r.uniform(.06, .26)
        o = st.rock("stone", (s, s * .85, s * .6), soil, i, 3, .3)
        o.location = (x, y, h(x, y) + s * .15)
    for i, (x, y, yaw, arms) in enumerate(((.85, 3.5, 2.7, ((1.35, .5), (1.35, .5))), (2.25, 3.3, 3.4, ((1.3, .6), (.4, .8))))):
        g, hh = gr._person((x, y, h(x, y)), yaw, i, 1.0, arms, False, "hair" if i else "coif")
        gr._breathe(ctx, g, i)
    dr.embers(ctx, (1.6, 5.2, 1.0), 60, 4)
    st.light("AREA", (-3.8, -4.8, 4.6), (.2, .4, .8), 130, (1, .74, .52), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.2, 5.4), (1.4, 2.5, 1), 150, (.40, .56, 1), 3.2).visible_glossy = False
    st.light("SUN", (5, 6, 7), (0, 6, 1), .45, (.50, .66, 1), .05)
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 29, (1.5, 4.4, 1.4), 6)
    st.grade((.10, .055, .045), 12, 60, .30, .75, 1.0, .12)


ALL = (flame_falls, flame_inside, flame_deep, flame_tea, flame_hill)
WARM = ((1, .74, .48), (.46, .60, 1), .9)
SETS = {
    "flame_falls": dict(hero=(1.4, 2.6, 1.8), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.4, 2.8, 2.0), outfit="none", act="amazed", cam=((-.5, -8.0, 2.8), (.30, 1.7, 2.45), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=((1, .88, .72), (.54, .70, 1), .9)),
    "flame_inside": dict(hero=(1.5, 2.5, 1.6), at=(-1.15, -2.4, 0), scale=.80, yaw=28, look=(1.5, 2.5, 1.8), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.45), 28), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=WARM),
    "flame_deep": dict(hero=(1.4, 3.6, 2.6), at=(-1.15, -2.4, 0), scale=.80, yaw=28, look=(1.4, 3.6, 3.6), outfit="none", act="point", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.75), 28), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=WARM),
    "flame_tea": dict(hero=(1.5, -.4, 1.8), at=(-1.15, -2.1, None), scale=.80, yaw=28, look=(1.4, -.3, 1.9), outfit="none", act="lean_in", cam=((-.5, -7.2, 2.7), (.45, 1.5, 1.85), 31), calm=.35, front=dict(at=(-.85, -2.6, None), yaw=0), light=WARM),
    "flame_hill": dict(hero=(1.5, 4.6, 1.4), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.5, 4.6, 1.8), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.45), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=WARM),
}
