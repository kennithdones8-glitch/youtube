"""Fly Geyser: a rainbow mound in the Nevada desert that people drilled by accident. The living colours, the 1916 well, the dead white cone, the cap that failed, and the quartz inside."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_crystal as cr
import scenes_green as gr
import scenes_pigeon as pg
import scenes_sky as sky
import scenes_wojtek as wj
import studio as st

TAU = math.tau


def _get(name, *a, **k):
    return bpy.data.materials.get(name) or st.surface(name, *a, **k)


def _g(x, y, cx, cy, s):
    return math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (s * s))


def _playa():
    return _get("playa", (.190, .125, .070), (.440, .325, .200), (.86, .98), 1.0, .7, 16)


def _far(x, y):
    """Dry Nevada ranges along the horizon."""
    k = st.smooth((y - 34) / 26)
    return k * (2.2 + 7.5 * (1 - abs(st.fbm(x, y, 17, 6, 4.4))) * (.55 + .45 * math.sin(x * .07 + 1.2))) - k * 2.0


def _desert(extra=None, res=460, mat=None):
    def h(x, y):
        flat = 1 - _g(x, y, -1.1, -2.5, 1.7)
        return .07 * st.fbm(x, y, 1.9, 6, 2) * flat + _far(x, y) + (extra(x, y) if extra else 0)
    st.terrain("desert", 110, res, h, mat or _playa(), (0, 42))
    return h


def _sage(r, h, n=90, skip=None, x=(-11, 13), y=(-1.5, 26)):
    t = [dr.tuft("sage%d" % i, _get("sagebrush%d" % i, a, b, (.8, .95), 5, .3), 60, .34, .16, i) for i, (a, b) in enumerate((((.110, .125, .075), (.290, .315, .205)), ((.230, .180, .085), (.500, .410, .215))))]
    k = 0
    while k < n:
        p, q = r.uniform(*x), y[0] + (y[1] - y[0]) * r.random() ** 1.3
        k += 1
        if (skip and skip(p, q)) or (abs(p + .8) < 1.1 and q < 0):
            continue
        dr.copy(t[k % 2], (p, q, h(p, q) - .03), (0, 0, r.uniform(0, 6)), r.uniform(.7, 1.9))


def _livingrock(name="livingrock", z0=.3, z1=4.3, pale=0.0):
    """Mineral skin stained by heat-loving life: green low down, gold, orange, then deep red at the wet tips, all in running streaks. pale=1: dead and white."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    z = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    streak = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (3.4, 3.4, .42)}).outputs[0], "Scale": 1.7, "Detail": 9, "Roughness": .62, "Distortion": .5}).outputs[0]
    big = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .75, "Detail": 7, "Roughness": .6}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (9, 9, 1.6)}).outputs[0], "Scale": 2.2, "Detail": 8, "Roughness": .7}).outputs[0]
    u = n.math("ADD", n.add("ShaderNodeMapRange", {"Value": z, "From Min": z0, "From Max": z1, "To Min": -.02, "To Max": .82}).outputs[0], n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", streak, .5), 1.25), n.math("MULTIPLY", n.math("SUBTRACT", big, .5), .75)))
    if pale:
        col = n.ramp(u, [(.0, (.40, .33, .24)), (.35, (.62, .55, .44)), (.65, (.78, .73, .62)), (1.0, (.88, .85, .77))])
    else:
        col = n.ramp(u, [(-.0, (.42, .33, .20)), (.12, (.16, .20, .05)), (.24, (.030, .130, .022)), (.36, (.085, .185, .020)), (.45, (.50, .30, .022)), (.56, (.60, .155, .012)), (.72, (.40, .050, .011)), (.92, (.190, .022, .010))])
    n.link(n.add("ShaderNodeMix", {0: n.add("ShaderNodeMapRange", {"Value": fine, "From Min": .60, "From Max": .80, "To Max": .32}).outputs[0], 6: col, 7: (.70, .58, .40, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .85 if pale else .34
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 0 if pale else .55, .12
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", n.math("MULTIPLY", streak, .6), n.math("MULTIPLY", fine, .4)), "Strength": .8, "Distance": .09}).outputs[0], b.inputs["Normal"])
    return m


def _conemesh(cx, cy, z0, H, R, seed, mat, lean=(0, 0), top=.26, parent=None):
    """One bulging mineral cone: lumpy, fluted by running water, with a small open mouth."""
    A, Z = 96, 70
    v = []
    for j in range(Z + 1):
        u = j / Z
        for i in range(A):
            a = TAU * i / A
            ca, sa = math.cos(a), math.sin(a)
            r_ = R * ((1 - u) ** .62 * (1 - top) + top) * (1 + .13 * math.sin(u * 13 + 2.0 * st.fbm(ca * 1.2, sa * 1.2, 1, 3, seed)) * (1 - u * .5))
            r_ *= 1 + .16 * st.fbm(ca * 2.4 + seed, sa * 2.4 + u * 2.2, .8, 5, seed) + .05 * st.fbm(ca * 9, sa * 9 + u * .8, 1, 3, seed + 3)
            v.append((cx + lean[0] * u * u + r_ * ca, cy + lean[1] * u * u + r_ * sa, z0 + H * u + .05 * st.fbm(ca * 3, sa * 3, 1, 3, seed) * u))
    n0 = len(v)
    for i in range(A):                                       # the mouth goes down inside
        x, y, z = v[Z * A + i]
        ax, ay = cx + lean[0], cy + lean[1]
        v.append((ax + (x - ax) * .45, ay + (y - ay) * .45, z - .22))
    f = [(j * A + i, j * A + (i + 1) % A, (j + 1) * A + (i + 1) % A, (j + 1) * A + i) for j in range(Z + 1) for i in range(A)]
    return st.mesh_obj("cone", v, f, mat, True, parent), (cx + lean[0], cy + lean[1], z0 + H)


def _spraymat(name="spraywhite", col=(.90, .95, 1.0), dens=.8):
    """Falling water seen from outside: white, torn into streaks that rush along."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    mp = n.add("ShaderNodeMapping", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": (7, 7, 1.1)})
    a = n.add("ShaderNodeTexNoise", {"Vector": mp.outputs[0], "Scale": 2.0, "Detail": 7, "Roughness": .7}).outputs[0]
    fc = n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    al = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": a, "From Min": .36, "From Max": .64}).outputs[0], n.math("POWER", n.math("SUBTRACT", 1, fc), .8))
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MULTIPLY", al, dens), 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: n.add("ShaderNodeEmission", {"Color": (*col, 1), "Strength": .88}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    m["map"] = mp.name
    return m


def _jet(ctx, r, p, power=1.0, n=150, wide=.45, steam=5, dirt=False, start=0.0):
    """A geyser jet: a white torn core, a crown of droplets on true arcs, and soft steam leaning off with the wind."""
    F, fps, G = ctx.frames, ctx.fps, 9.8
    mat = _spraymat("spraymud", (.40, .29, .18), .9) if dirt else _spraymat()
    mp = mat.node_tree.nodes[mat["map"]]
    for f in (0, F):
        mp.inputs["Location"].default_value = (0, 0, -9.0 * f / fps)
        mp.inputs["Location"].keyframe_insert("default_value", frame=f)
    for c in mat.node_tree.animation_data.action.fcurves:
        for q in c.keyframe_points:
            q.interpolation = "LINEAR"
    v0 = 4.6 * power ** .5
    top = v0 * v0 / 2 / G
    for k in range(3):
        w = (.55 + .35 * k) * wide * .36
        o = st.lathe("jetcore", [(.05 * (1 + k), -.12)] + [((.05 * (1 + k) + w * (i / 12) ** 1.5 * top), top * (.98 - .14 * k) * i / 12) for i in range(1, 12)] + [(w * top * .75, top * (1.05 - .14 * k)), (0, top * (1.07 - .14 * k))], mat, 28)
        o.location, o.visible_shadow = p, False
        for f in range(0, F + 3, 3):
            t = f / fps - start
            g = max(.001, st.smooth(t / .5)) * (1 + .10 * math.sin(f * .9 + k) + .07 * math.sin(f * .37 + 2 * k))
            o.scale, o.rotation_euler = (g ** .5, g ** .5, g), (0, 0, f * .09 + k)
            o.keyframe_insert("scale", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    name = "dropmud" if dirt else "dropwhite"
    base = bpy.data.objects.get(name) or dr.hide(dr.ball(name, 1, _get("muddrop", (.10, .07, .045), (.24, .17, .11), (.3, .5)) if dirt else st.glow("dropglow", (.90, .95, 1), 1.0), (0, 0, 0), None, 1, 10))
    for i in range(n):
        a, out, v, s, ph = r.uniform(0, TAU), wide * (.25 + 1.0 * r.random()), v0 * r.uniform(.70, 1.12), r.uniform(.010, .026) * (1.6 if dirt else 1), r.random()
        T = 2 * v / G + r.uniform(.05, .22)
        o = dr.copy(base, p, (0, 0, 0), .001)
        o.visible_shadow = False
        for f in range(0, F + 2, 2):
            t = f / fps - start
            if t < 0:
                o.scale = (.0001,) * 3
                o.keyframe_insert("scale", frame=f)
                continue
            u = ((t / T + ph) % 1) * T
            vz = v - G * u
            o.location = (p[0] + out * u * math.cos(a) + .12 * u * u, p[1] + out * u * math.sin(a), p[2] + v * u - G * u * u / 2)
            o.scale = (s, s, s * (1 + abs(vz) * .45))
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    pm = pg._smokemat("steampuff", (.80, .84, .88), .34)
    puff = bpy.data.objects.get("steamball") or dr.hide(dr.ball("steamball", 1, pm, (0, 0, 0), None, 1, 22))
    for i in range(steam * 3):
        ph, a = i / (steam * 3), r.uniform(0, 6)
        o = dr.copy(puff, p, (a, a * 2, 0), .01)
        o.visible_shadow = False
        for f in range(0, F + 3, 3):
            t = f / fps - start
            u = (t / 4.5 + ph) % 1
            g = 0 if t < 0 else st.smooth(u / .18) * st.smooth((1 - u) / .35) * st.smooth(t / 1.0)
            o.location = (p[0] + 1.5 * u + .18 * math.sin(a + u * 4), p[1] + .4 * u, p[2] + top * .4 + 2.0 * u * power ** .3)
            o.scale = (max(.001, (.22 + .62 * u) * g * power ** .3),) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    return top


def _fig(loc, yaw, i, k=1.0, arms=((.3, .4), (.3, .4))):
    return gr._person(loc, yaw, i, k, arms)


CX, CY = 1.55, 2.9
VENTS = ((CX - 1.0, CY - .10, 1.05, 2.75, 1.12, 1, (-.22, 0)), (CX + .55, CY + .55, 1.15, 3.55, 1.25, 2, (.10, .1)), (CX + 1.15, CY - .85, .90, 1.95, .95, 3, (.26, -.1)))


def _mound(x, y):
    """Terraced skirts of the mound: level basins with raised rims. Gives (ground, water level or None)."""
    d = math.hypot((x - CX) / 1.18, y - CY)
    q = 5.0 * max(0, 1 - (d + .42 * st.fbm(x, y, 1.5, 4, 7) + .16 * math.sin(3 * math.atan2(y - CY, x - CX) + 1)) / 4.1)
    if q <= 0:
        return 0.0, None
    k, step = math.floor(q), .24
    u = q - k
    rim = math.exp(-(u / .07) ** 2) + st.smooth((u - .90) / .10)
    z = step * (k + st.smooth((u - .84) / .16)) + .055 * min(1, rim) - (.02 if .12 < u < .84 else 0)
    return (z if k or u > .84 else z * st.smooth(u / .05)), (step * k + .024 if k >= 1 and k <= 4 and .03 < u < .93 else None)


def _pools(name="poolwater"):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.0, "Detail": 5}).outputs[0]
    n.link(n.ramp(a, [(.34, (.030, .190, .200)), (.50, (.075, .330, .300)), (.66, (.260, .400, .170))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .035
    n.link(n.add("ShaderNodeBump", {"Height": n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 7.0, "Detail": 3}).outputs[0], "Strength": .10, "Distance": .02}).outputs[0], b.inputs["Normal"])
    return m


def _geyser(ctx, r, live=True, jets=(1.0, 1.25, .8)):
    N, S = 330, 11.0
    rock = _livingrock("livingskirt", -.35, 1.55) if live else _livingrock("deadskirt", .0, 2.6, 1)
    v, w, wk = [], [], []
    for j in range(N + 1):
        for i in range(N + 1):
            x, y = CX - S / 2 + S * i / N, CY - S / 2 + S * j / N
            z, l = _mound(x, y)
            z += .02 * st.fbm(x, y, .4, 4, 1)
            v.append((x, y, z if z > .012 else -.12))
            w.append((x, y, l if l else 0))
            wk.append(l)
    q = lambda i, j: (j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i)
    faces = [q(i, j) for j in range(N) for i in range(N)]
    st.mesh_obj("terrace", v, [f for f in faces if max(v[k][2] for k in f) > 0], rock, True)
    st.mesh_obj("pool", w, [f for f in faces if all(wk[k] for k in f) and len({round(wk[k], 3) for k in f}) == 1], _pools() if live else _playa(), True)
    cone = _livingrock() if live else _livingrock("deadcone", .2, 3.8, 1)
    tips = [_conemesh(cx, cy, z0 - .35, H, R, sd, cone, lean)[1] for cx, cy, z0, H, R, sd, lean in VENTS]
    if live:
        for t, p in zip(tips, jets):
            _jet(ctx, r, (t[0], t[1], t[2] - .05), p, 130, .42, 4)
        base = dr.hide(dr.ball("dripglint", 1, st.glow("dropglow", (.90, .95, 1), 1.0), (0, 0, 0), None, 1, 8))
        for i in range(60):                                   # water running down the cones
            c = VENTS[i % 3]
            a, ph, sp = r.uniform(-2.9, -.2), r.random(), r.uniform(.5, .9)
            o = dr.copy(base, (0, 0, 0), (0, 0, 0), .01)
            for f in range(0, ctx.frames + 2, 2):
                u = (f / ctx.fps * sp + ph) % 1
                uu = 1 - u
                R = c[4] * ((1 - uu) ** .62 * .74 + .26) * 1.10
                o.location = (c[0] + c[6][0] * uu * uu + R * math.cos(a), c[1] + c[6][1] * uu * uu + R * math.sin(a), c[2] - .35 + c[3] * uu)
                o.scale = (.007, .007, .040)
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("scale", frame=f)
    return tips


def fly_geyser(ctx):
    """Nevada at golden hour: a lumpy mound striped red, orange and green, three cones spraying hot water, stepped turquoise pools around it."""
    F, r = ctx.frames, random.Random(64)
    sky._daysky((.016, .120, .480), (.92, .76, .56), .95, .30)
    h = _desert()
    _geyser(ctx, r)
    _sage(r, h, 150, lambda x, y: math.hypot(x - CX, y - CY) < 5.2)
    reed = dr.tuft("reed", _get("reedgreen", (.060, .150, .030), (.200, .360, .085), (.6, .85), 5, .2), 50, .55, .18, 3)
    for i in range(46):
        a = r.uniform(-3.4, .4)
        d = r.uniform(4.0, 4.9)
        x, y = CX + 1.18 * d * math.cos(a), CY + d * math.sin(a)
        if math.hypot(x + 1.1, y + 2.4) > 1.5 and not (abs(x + .75) < .9 and y < -.4):
            dr.copy(reed, (x, y, -.02), (0, 0, r.uniform(0, 6)), r.uniform(.6, 1.2))
    st.light("SUN", (-6, -7, 7), (1.5, 3, 1), 3.4, (1, .84, .62), .02)
    st.light("AREA", (5, -4, 5), (1.6, 3, 1.5), 240, (.62, .78, 1), 3.0).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.55), ctx.move, ctx.amount, F, 28, (1.6, 2.6, 2.0), 7)
    st.grade((.86, .74, .58), 30, 170, .16, .5, 1.0, -.02)


def _derrick(e, wood, H=6.2, W0=1.15, W1=.34):
    wid = lambda z: W0 + (W1 - W0) * z / H
    for sx in (-1, 1):
        for sy in (-1, 1):
            st.tube("timber", [(sx * wid(z), sy * wid(z), z) for z in (0, H / 2, H)], .075, wood, e)
    lv = [H * j / 6 for j in range(7)]
    for a, b in zip(lv, lv[1:]):
        p, q = wid(a), wid(b)
        for s in (-1, 1):
            for (x0, y0), (x1, y1) in (((-p, s * p), (q, s * q)), ((p, s * p), (-q, s * q)), ((s * p, -p), (s * q, q)), ((s * p, p), (s * q, -q))):
                st.tube("plankx", [(x0, y0, a), ((x0 + x1) / 2, (y0 + y1) / 2, (a + b) / 2), (x1, y1, b)], .034, wood, e)
            st.box("planky", (2 * q + .16, .05, .13), (0, s * (q + .03), b), wood, .008, parent=e)
            st.box("planky", (.05, 2 * q + .16, .13), (s * (q + .03), 0, b), wood, .008, parent=e)


def drill_1916(ctx):
    """1916, the Nevada desert: farm hands drilling for well water under a timber derrick, and scalding water comes roaring up instead."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(16)
    sky._daysky((.024, .120, .390), (.94, .74, .50), .92, .36)
    h = _desert()
    wood, iron = _get("sawntimber", (.150, .092, .050), (.380, .262, .155), (.8, .95), 2.4, .5, 14), _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4)
    X, Y = 1.75, 3.4
    e = st.empty("derrick", (X, Y, 0))
    e.rotation_euler = (0, 0, .35)
    _derrick(e, wood)
    st.lathe("sheave", [(.05, -.05), (.30, -.05), (.34, -.03), (.30, 0), (.34, .03), (.30, .05), (.05, .05)], iron, 36, e).location = (0, 0, 6.35)
    e.children[-1].rotation_euler = (math.pi / 2, 0, 0)
    st.tube("cable", [(.32, 0, 6.35), (.9, 0, 3.6), (1.5, 0, .8)], .016, iron, e)
    # engine-driven bull wheel and walking beam
    B = st.empty("bull", (1.55, 0, .75), e)
    for q in range(8):
        a = TAU * q / 8
        st.tube("spoke", [(0, 0, 0), (.33 * math.cos(a), 0, .33 * math.sin(a)), (.64 * math.cos(a), 0, .64 * math.sin(a))], .030, wood, B)
    st.lathe("rim", [(.60, -.06), (.70, -.06), (.70, .06), (.60, .06), (.60, -.06)], wood, 48, B).rotation_euler = (math.pi / 2, 0, 0)
    for f in (0, F):
        B.rotation_euler = (0, 1.6 * f / fps, 0)
        B.keyframe_insert("rotation_euler", frame=f)
    st.lathe("casing", [(.20, -.4), (.20, .42), (.25, .42), (.25, .50), (.15, .50), (.15, -.4)], iron, 32).location = (X, Y, 0)
    _jet(ctx, r, (X, Y, .45), 7.0, 260, .55, 8, start=.25)
    wet = _get("wetmud", (.040, .028, .018), (.110, .078, .050), (.08, .3), 2.2, .4, 10)
    o = dr.ball("puddle", 1, wet, (X, Y - .1, -.012), None, 1, 60)
    for f in range(0, F + 4, 4):
        k = .5 + 1.7 * st.smooth(f / fps / 6)
        o.scale = (k * 1.25, k, .05)
        o.keyframe_insert("scale", frame=f)
    # men jumping back
    for i, (x, y, yaw, arms) in enumerate(((.10, 2.2, .7, ((2.3, .6), (1.5, .4))), (3.45, 2.1, -.7, ((1.6, .5), (2.4, .4))), (3.9, 4.2, -1.4, ((.5, .9), (2.2, .6))), (-.45, 4.4, 1.3, ((1.4, .8), (.5, .9))))):
        g, hh = _fig((x, y, h(x, y)), yaw, i, 1.04, arms)
        for f in range(0, F + 3, 3):
            t = f / fps
            back = .45 * st.smooth((t - .3 - .1 * i) / .7)
            g.location = (x + (x - X) * .28 * back, y - .5 * back, h(x, y) + .07 * abs(math.sin(t * 6)) * (1 if .3 < t < 1.2 else 0))
            g.rotation_euler = (-.10 * back + .02 * math.sin(t * 2 + i), 0, yaw + .05 * math.sin(t * 1.3 + i))
            g.keyframe_insert("location", frame=f)
            g.keyframe_insert("rotation_euler", frame=f)
    # pipe lengths, water barrels, a tent
    for i in range(6):
        st.tube("pipe", [(-1.9 + .02 * i, 3.6 + .16 * i, .09 + (.14 if i > 3 else 0)), (-.9, 4.0 + .16 * i, .09 + (.14 if i > 3 else 0)), (.1, 4.4 + .16 * i, .09 + (.14 if i > 3 else 0))], .07, iron)
    for x, y in ((-2.7, 3.1), (-2.2, 2.7), (4.6, 2.9)):
        st.lathe("barrel", [(0, 0), (.24, 0), (.29, .22), (.31, .42), (.29, .62), (.24, .84), (.21, .84), (.21, .78), (0, .78)], wood, 30).location = (x, y, 0)
        for z in (.12, .30, .56, .72):
            st.lathe("hoop", [(.300 - .12 * abs(z - .42) ** 1.2 * 1.1, -.02), (.306 - .12 * abs(z - .42) ** 1.2 * 1.1, .02)], iron, 30).location = (x, y, z)
    canvas = _get("canvastent", (.42, .37, .27), (.68, .62, .49), (.85, .97), 3, .5, 18)
    st.mesh_obj("tent", [(-5.2, 6.5, 0), (-2.8, 6.5, 0), (-4.0, 6.5, 2.0), (-5.2, 9.6, 0), (-2.8, 9.6, 0), (-4.0, 9.6, 2.0)], [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2)], canvas, False)
    _sage(r, h, 130, lambda x, y: math.hypot(x - X, y - Y) < 3.6)
    st.light("SUN", (-6, -7, 8), (1.5, 3, 1), 3.4, (1, .87, .66), .02)
    st.light("AREA", (5, -4, 5), (1.6, 3, 1.5), 260, (.66, .80, 1), 3.0).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.60), ctx.move, ctx.amount, F, 28, (1.7, 3.0, 2.0), 7)
    st.grade((.88, .76, .58), 28, 160, .18, .5, 1.0, -.02)


def cap_1964(ctx):
    """1964: an energy company has bolted a steel cap on its test well. It shakes, leaks at the seams, and lets go."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1964)
    sky._daysky((.018, .120, .430), (.90, .76, .58), .92, .28)
    h = _desert()
    X, Y = 1.55, 2.3
    steel, red, bolt = _get("wellsteel", (.12, .13, .14), (.32, .34, .36), (.3, .55), 4, .3, metallic=.6), _get("valvered", (.30, .022, .016), (.56, .055, .040), (.25, .45), 4, .2), _get("boltsteel", (.30, .31, .32), (.55, .56, .57), (.2, .4), 5, .2, metallic=.9)
    conc = _get("wellpad", (.24, .235, .22), (.46, .45, .42), (.85, .97), 2, .5, 14)
    st.box("pad", (2.6, 2.6, .20), (X, Y, .06), conc, .03)
    st.lathe("wellpipe", [(.34, .1), (.34, .95), (.58, .95), (.58, 1.08), (.34, 1.08), (.34, 1.55), (.62, 1.55), (.62, 1.70), (.28, 1.70), (.28, .1)], steel, 48).location = (X, Y, 0)
    for z, R in ((1.02, .50), (1.63, .54)):
        for i in range(12):
            a = TAU * i / 12
            st.lathe("bolt", [(0, -.11), (.045, -.11), (.045, -.07), (.022, -.07), (.022, .07), (.045, .07), (.045, .11), (0, .11)], bolt, 6).location = (X + R * math.cos(a), Y + R * math.sin(a), z)
    W = st.empty("sidevalve", (X - .52, Y - .16, 1.30))
    st.tube("stub", [(X, Y - .1, 1.30), (X - .28, Y - .13, 1.30), (X - .55, Y - .16, 1.30)], .11, steel)
    W.rotation_euler = (0, -math.pi / 2, 0)
    st.lathe("handwheel", [(.27, -.03), (.32, 0), (.27, .03), (.25, 0), (.27, -.03)], red, 40, W).location.z = .16
    for i in range(5):
        a = TAU * i / 5
        st.tube("wheelspoke", [(0, 0, .16), (.14 * math.cos(a), .14 * math.sin(a), .16), (.27 * math.cos(a), .27 * math.sin(a), .16)], .018, red, W)
    # the cap itself
    C = st.empty("cap", (X, Y, 1.78))
    st.lathe("capplate", [(0, .34), (.16, .33), (.30, .26), (.38, .12), (.62, .12), (.62, 0), (0, 0)], red, 48, C)
    st.lathe("gauge", [(0, 0), (.04, 0), (.04, .16), (.0, .16)], steel, 20, C).location = (0, 0, .33)
    g = st.lathe("dial", [(0, -.03), (.13, -.03), (.14, .0), (.13, .035), (0, .035)], steel, 32, C)
    g.location, g.rotation_euler = (0, -.02, .60), (math.pi / 2, 0, 0)
    f_ = st.lathe("dialface", [(0, .038), (.115, .038)], _get("dialwhite", (.62, .60, .54), (.82, .80, .74), (.4, .6)), 32, C)
    f_.location, f_.rotation_euler = (0, -.02, .60), (math.pi / 2, 0, 0)
    nd = st.box("needle", (.012, .006, .10), (0, -.068, .63), red, 0, parent=C)
    T = F / fps * .42
    for f in range(0, F + 1, 1):
        t = f / fps
        sh = .012 * st.smooth(t / T) * (1 if t < T else 0)
        u = max(0, t - T)
        C.location = (X + sh * math.sin(f * 2.9) + 1.05 * min(u, 1.1), Y + sh * math.cos(f * 3.7) + .5 * min(u, 1.1), max(.16 if u > .3 else 0, 1.78 + 6.0 * u - 4.9 * u * u * 1.35))
        C.rotation_euler = (sh * 2 * math.sin(f * 3.1) + 3.4 * min(u, 1.0), 3.0 * min(u, .95), u * 1.2 if u < 1 else 1.2)
        if f % 2 == 0 or t < T + .1:
            C.keyframe_insert("location", frame=f)
            C.keyframe_insert("rotation_euler", frame=f)
    for i in range(6):                                       # hissing leaks before it goes
        a = -math.pi / 2 + (i - 2.5) * .52
        q = st.lathe("leak", [(.012, 0), (.05, .28), (.12, .62), (0, .72)], _spraymat(), 16)
        q.location = (X + .56 * math.cos(a), Y + .56 * math.sin(a), 1.74)
        q.rotation_euler = (0, 1.25, a)
        q.visible_shadow = False
        for f in range(0, F + 2, 2):
            t = f / fps
            k = max(.001, st.smooth((t - .15 * i) / .5) * (.8 + .3 * math.sin(f * 1.7 + i)) * (1 if t < T else max(0, 1 - (t - T) / .2)))
            q.scale = (k,) * 3
            q.keyframe_insert("scale", frame=f)
    _jet(ctx, r, (X, Y, 1.65), 9.0, 300, .62, 9, start=T)
    wet = _get("wetmud", (.040, .028, .018), (.110, .078, .050), (.08, .3), 2.2, .4, 10)
    o = dr.ball("puddle", 1, wet, (X, Y - .1, -.03), None, 1, 60)
    o.scale = (2.7, 2.2, .06)
    # crew in hard hats, their truck, pipes
    for i, (x, y, yaw, arms) in enumerate(((-.35, 3.0, 1.0, ((2.4, .5), (1.2, .7))), (3.55, 2.0, -1.0, ((1.4, .6), (2.4, .5))), (4.1, 4.4, -.9, ((.6, .9), (.6, .9))))):
        g, hh = cr._miner((x, y, h(x, y)), yaw, i, 1.05, arms, False)
        for f in range(0, F + 3, 3):
            t = f / fps
            b = st.smooth((t - T - .08 * i) / .6)
            g.location = (x + (x - X) * .22 * b, y - .35 * b, h(x, y))
            g.rotation_euler = (-.14 * b + .015 * math.sin(t * 2 + i), 0, yaw + .05 * math.sin(t * 1.2 + i))
            g.keyframe_insert("location", frame=f)
            g.keyframe_insert("rotation_euler", frame=f)
    wj._truck((-3.4, 7.6, h(-3.4, 7.6)), -.9, 1.0, False, True)
    for i in range(7):
        st.tube("pipe", [(3.6, 6.4 + .22 * (i % 4), .10 + .17 * (i // 4)), (5.0, 6.7 + .22 * (i % 4), .10 + .17 * (i // 4)), (6.6, 7.0 + .22 * (i % 4), .10 + .17 * (i // 4))], .10, steel)
    _sage(r, h, 130, lambda x, y: math.hypot(x - X, y - Y) < 3.4 or (x < -1.2 and 4.5 < y < 10.5))
    st.light("SUN", (-6, -7, 8), (1.5, 3, 1), 3.3, (1, .90, .74), .02)
    st.light("AREA", (5, -4, 5), (1.6, 2.4, 1.5), 240, (.66, .80, 1), 3.0).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.50), ctx.move, ctx.amount, F, 29, (1.5, 2.0, 1.7), 6)
    st.grade((.84, .78, .66), 28, 160, .16, .5, 1.0, -.02)


def dead_cone(ctx):
    """Evening. The first geyser, a tall pale cone gone dry; its last wisps of steam thin out while the new one sprays in the distance."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(12)
    sky._daysky((.075, .110, .300), (1.0, .56, .28), .80, .52)
    X, Y = 1.55, 2.6
    h = _desert(lambda x, y: .42 * _g(x, y, X, Y, 1.9))
    pale = _livingrock("deadcone", .0, 3.6, 1)
    _, tip = _conemesh(X, Y, -.1, 3.75, 1.28, 5, pale, (-.15, 0), .30)
    crk = _get("crackdark", (.020, .012, .008), (.050, .030, .020), (.9, 1))
    for i in range(26):
        s = r.uniform(.10, .34)
        a = r.uniform(-3.4, .3)
        d = r.uniform(1.35, 2.6)
        x, y = X + d * math.cos(a), Y + d * math.sin(a)
        o = st.rock("shard", (s, s * .8, s * .6), pale, i, 3, .4)
        o.location, o.rotation_euler = (x, y, h(x, y) + s * .15), (r.uniform(0, 3), 0, r.uniform(0, 6))
    pm = pg._smokemat("steampuff", (.80, .84, .88), .34)
    puff = dr.hide(dr.ball("steamball", 1, pm, (0, 0, 0), None, 1, 22))
    for i in range(12):
        ph, a = i / 12, r.uniform(0, 6)
        o = dr.copy(puff, tip, (a, a * 2, 0), .01)
        o.visible_shadow = False
        for f in range(0, F + 3, 3):
            t = f / fps
            u = (t / 4.0 + ph) % 1
            g = st.smooth(u / .2) * st.smooth((1 - u) / .5) * (1 - .92 * st.smooth(t / (F / fps) * 1.1))
            o.location = (tip[0] + 1.1 * u, tip[1] + .2 * u, tip[2] - .1 + 1.6 * u)
            o.scale = (max(.001, (.16 + .42 * u) * g),) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    # the new geyser, far behind
    fx, fy = -2.5, 13.5
    skin = _livingrock("farskin", .1, 2.2)
    st.lathe("farmound", [(0, .75), (.9, .7), (1.7, .45), (2.4, .2), (3.0, .0), (3.1, -.1)], skin, 60).location = (fx, fy, h(fx, fy) - .05)
    for dx, H, R in ((-.6, 1.3, .55), (.35, 1.7, .62)):
        _, t = _conemesh(fx + dx, fy, h(fx, fy) + .5, H, R, int(H * 10), skin)
        _jet(ctx, r, (t[0], t[1], t[2] - .05), 2.2, 80, .5, 5)
    # tumbleweeds rolling through
    tw = _get("tumbleweed", (.170, .105, .050), (.400, .275, .145), (.8, .95), 5, .4)
    for i, (y, s, sp, x0) in enumerate(((.5, .30, 1.0, -1.0), (5.6, .42, 1.3, -6.0))):
        e = st.empty("weed", (0, y, s))
        for j in range(46):
            p = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
            q = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
            st.tube("twig", [tuple(p * s), tuple((p + q) * s * .62 + p.cross(q) * s * .3), tuple(q * s * .96)], .0075, tw, e)
        for f in range(0, F + 2, 2):
            t = f / fps
            x = x0 + sp * t
            e.location = (x, y, h(x, y) + s * .95 + .16 * abs(math.sin(t * 2.6 + i)))
            e.rotation_euler = (0, sp * t / s, .3 * i)
            e.keyframe_insert("location", frame=f)
            e.keyframe_insert("rotation_euler", frame=f)
    _sage(r, h, 150, lambda x, y: math.hypot(x - X, y - Y) < 2.4 or math.hypot(x - fx, y - fy) < 3.4)
    st.light("SUN", (-8, -3.5, 3.6), (1.5, 3, 1), 3.6, (1, .62, .34), .02)
    st.light("AREA", (4.6, -4.4, 5), (1.4, 2.4, 1.6), 330, (.50, .60, 1), 3.0).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 29, (1.5, 2.2, 2.0), 6)
    st.grade((.86, .56, .40), 26, 120, .40, .55, 1.0, .04)


def quartz_heart(ctx):
    """Inside the mound: a hot dark hollow where clear quartz grows out of rust-red walls, water boiling below, one shaft of daylight through the vent."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(33)
    st.world_color((.030, .016, .010), .5)
    wall = cr._caverock("rustrock", (.045, .016, .008), (.250, .095, .038))
    cr._cavern(wall, 4, 6.4, 12, 7.6, 3)
    fl = _get("innerfloor", (.110, .050, .024), (.360, .190, .085), (.35, .7), 1.6, .8, 12)
    X, Y = 1.6, 3.2

    def h(x, y):
        return .10 * st.fbm(x, y, 1.4, 6, 3) * (1 - _g(x, y, -1.1, -2.5, 1.7)) - 1.1 * st.smooth((2.25 - math.hypot((x - X) * .95, y - Y) - .25 * st.fbm(x, y, 1.1, 4, 2)) / .5) + .09 * math.exp(-((math.hypot((x - X) * .95, y - Y) - 2.4) / .22) ** 2)
    st.terrain("floor", 22, 300, h, fl, (0, 3))
    m, n, b = st.material("hotpool")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.4, "Detail": 6, "Distortion": .8}).outputs[0]
    c = n.ramp(a, [(.32, (.010, .150, .170)), (.52, (.030, .400, .380)), (.70, (.320, .700, .560))])
    n.link(c, b.inputs["Base Color"])
    n.link(c, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value, b.inputs["Roughness"].default_value = .55, .05
    n.link(n.add("ShaderNodeBump", {"Height": n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 5, "Detail": 4}).outputs[0], "Strength": .25, "Distance": .03}).outputs[0], b.inputs["Normal"])
    dr.ball("hotwater", 1, m, (X, Y, -.16), None, 1, 60).scale = (2.6, 2.45, .01)
    # quartz: six-sided points in clusters, growing as we watch
    qz, qa = cr._selenite("quartz", (.80, .84, .90), .10, (.42, .46, .58)), cr._selenite("quartzwarm", (.92, .74, .50), .12, (.62, .34, .14))

    def point(k, L, mat, e, d, off):
        s = [(k * (.96 + .08 * r.random()) * math.cos(TAU * i / 6), k * math.sin(TAU * i / 6)) for i in range(6)]
        tz = k * r.uniform(1.3, 2.0)
        v = [(x, y, -.1) for x, y in s] + [(x * .94, y * .94, L - tz * r.uniform(.85, 1.1)) for x, y in s] + [(k * .1, k * .05, L)]
        o = st.mesh_obj("quartzpoint", v, [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [(6 + i, 6 + (i + 1) % 6, 12) for i in range(6)], mat, False, e)
        o.location, o.rotation_euler = off, d.to_track_quat("Z", "Y").to_euler()
        return o
    spots = [(X + 2.55 * math.cos(q), Y + 2.45 * math.sin(q), .0, Vector((.25 * math.cos(q), .25 * math.sin(q), 1)), 1.0) for q in (-2.75, -2.05, -1.15, -.45, .35, 2.2, 2.9)]
    bpy.context.view_layer.update()
    dg, eye = bpy.context.evaluated_depsgraph_get(), Vector((.6, 0, 2.6))
    root = st.empty("points")
    base = [dr.hide(point(r.uniform(.09, .16), r.uniform(.6, 1.1), m_, root, Vector((0, 0, 1)), (0, 0, 0))) for m_ in (qz, qz, qa, qz, qa, qz)]
    for o in base:
        o.parent = None
    n_ = 0
    for i in range(5200):                                    # a crust of points in thick veins across the back wall
        tx, tz = r.uniform(-5.5, 6.5), r.uniform(.2, 7.2)
        vein = abs(st.fbm(tx, tz * 1.25 + tx * .35, 2.5, 3, 8.3))
        if vein > .11 or r.random() < vein * 5:
            continue
        ok, hit, nm, *_ = bpy.context.scene.ray_cast(dg, eye, (Vector((tx, 6.0, tz)) - eye).normalized())
        if not ok or hit.z < .15:
            continue
        back = (eye - hit).normalized()
        if nm.dot(back) < 0:
            nm = -nm
        d = (nm + back * .5 + Vector((r.gauss(0, .34), r.gauss(0, .34), r.gauss(0, .34) + .15))).normalized()
        dr.copy(base[i % 6], tuple(hit - nm * .10), d.to_track_quat("Z", "Y").to_euler(), r.uniform(.35, 1.0) * (1.55 - 6 * vein) * (1.4 if i % 17 == 0 else 1))
        n_ += 1
    for i, (x, y, z, d, k) in enumerate(spots):
        e = st.empty("cluster", (x, y, z))
        for j in range(15):
            q = (d.normalized() + Vector((r.gauss(0, .36), r.gauss(0, .36), r.gauss(0, .30)))).normalized()
            L = k * r.uniform(.35, 1.05) * (1.25 if j < 3 else .75)
            point(k * r.uniform(.055, .125), L, qa if (i + j) % 4 == 0 else qz, e, q, (r.uniform(-.28, .28) * k, r.uniform(-.2, .2) * k, r.uniform(-.05, .05)))
        for f in range(0, F + 6, 6):
            u = .72 + .28 * st.smooth(f / F)
            e.scale = (u,) * 3
            e.keyframe_insert("scale", frame=f)
    # bubbles and steam
    bub = dr.hide(dr.ball("bubble", 1, dr.glass("bubbleglass", (.75, .95, .95), 1.4), (0, 0, 0), None, 1, 14))
    for i in range(70):
        a, d, ph, s, sp = r.uniform(0, TAU), 2.1 * r.random() ** .5, r.random(), r.uniform(.03, .11), r.uniform(.7, 1.6)
        o = dr.copy(bub, (X + d * math.cos(a), Y + d * math.sin(a), -.15), (0, 0, 0), .01)
        for f in range(0, F + 2, 2):
            u = (f / fps * sp + ph) % 1
            o.scale = (max(.001, s * st.smooth(u / .7) * (1 if u < .92 else .05)),) * 3
            o.keyframe_insert("scale", frame=f)
    pm = pg._smokemat("steampuff", (.80, .84, .88), .24)
    puff = dr.hide(dr.ball("steamball", 1, pm, (0, 0, 0), None, 1, 22))
    for i in range(16):
        ph, a = i / 16, r.uniform(0, 6)
        o = dr.copy(puff, (0, 0, 0), (a, a * 2, 0), .01)
        o.visible_shadow = False
        for f in range(0, F + 3, 3):
            u = (f / fps / 6 + ph) % 1
            o.location = (X + 1.4 * math.sin(a * 3) * (1 - .6 * u), Y + .8 + .8 * math.cos(a * 5), .2 + 5.0 * u)
            o.scale = (max(.001, (.35 + .55 * u) * st.smooth(u / .2) * st.smooth((1 - u) / .4)),) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    q = st.light("SPOT", (X + .8, Y + 1.0, 8.2), (X, Y, 0), 2600, (1, .93, .80), .5)
    q.data.spot_size, q.data.spot_blend, q.visible_camera = .62, .7, False
    bm, n, b = st.material("daybeam")
    z = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Generated"]}).outputs[2]
    fc = n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", 1, fc), 2.2), n.math("MULTIPLY", z, .30)), 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: n.add("ShaderNodeEmission", {"Color": (1, .92, .78, 1), "Strength": 1.0}).outputs[0]}).outputs[0], bm.node_tree.nodes["Material Output"].inputs["Surface"])
    bb = st.lathe("beam", [(1.75, -.1), (.35, 8.2)], bm, 48)
    bb.location, bb.visible_shadow = (X + .1, Y + .1, 0), False
    for p, t, e_, c, s in (((X, Y - .3, .5), (X, Y + 3, 3), 130, (.45, 1, .92), 2.4), ((-3.4, -4.4, 4.2), (.2, .8, .8), 250, (1, .80, .56), 2.2), ((4.2, -3.2, 4.8), (1.6, 3, 1.2), 260, (.60, .74, 1), 2.6), ((X - 2.6, Y - .8, 4.6), (X + .6, Y + 4, 2.4), 260, (1, .74, .46), 1.6)):
        q = st.light("AREA", p, t, e_, c, s)
        q.visible_glossy = q.visible_camera = False
    st.motes(80, ((-3, 5), (-1, 7), (.3, 6)), .007, st.glow("warmmote", (1, .86, .62), 2.4), F, (.02, 0, .12), 5)
    st.camera((-.5, -8.0, 2.6), (.25, 1.7, 2.35), ctx.move, ctx.amount, F, 28, (1.5, 3.0, 1.8), 6)
    st.grade(bloom=.6, threshold=1.0, exposure=.12)


ALL = (fly_geyser, drill_1916, cap_1964, dead_cone, quartz_heart)
DAY = ((1, .90, .74), (.62, .76, 1), 1.05)
SETS = {
    "fly_geyser": dict(hero=(1.6, 2.6, 2.2), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.6, 3.2, 3.2), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.55), 28), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY),
    "drill_1916": dict(hero=(1.7, 3.2, 2.4), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.7, 3.4, 3.4), outfit="none", act="brace", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.60), 28), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY),
    "cap_1964": dict(hero=(1.5, 2.2, 1.8), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.5, 2.2, 2.8), outfit="none", act="brace", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.50), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY),
    "dead_cone": dict(hero=(1.5, 2.4, 2.0), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.5, 2.4, 3.2), outfit="none", act="point", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.45), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=((1, .74, .50), (.50, .60, 1), 1.0)),
    "quartz_heart": dict(hero=(1.5, 3.0, 1.6), at=(-1.15, -2.4, 0), scale=.80, yaw=28, look=(1.5, 3.0, 2.0), outfit="none", act="lean_in", cam=((-.5, -8.0, 2.6), (.25, 1.7, 2.35), 28), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=((1, .84, .62), (.50, .80, 1), .95)),
}
