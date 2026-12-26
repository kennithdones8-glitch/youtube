"""Waterfalls. Devil's Kettle in Minnesota, where half a river drops into a hole and does not come out: the split falls, the hole, the churning pool beneath, the great lake, and the scientists with their meters."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_ghost as gs
import scenes_pigeon as pg
import scenes_sky as sky
import scenes_wave as wv
import scenes_wow as wow
import scans as sc
import scenes_crystal as cr
import studio as st

TAU = math.tau


def _get(name, *a, **k):
    return bpy.data.materials.get(name) or st.surface(name, *a, **k)


def _bump(x, y, cx, cy, s):
    return math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (s * s))


def _scroll(ctx, m, node, dv):
    F = ctx.frames
    for f in (0, F):
        node.inputs["Location"].default_value = tuple(q * f / ctx.fps for q in dv)
        node.inputs["Location"].keyframe_insert("default_value", frame=f)
    for c in m.node_tree.animation_data.action.fcurves:
        for q in c.keyframe_points:
            q.interpolation = "LINEAR"


def _wetrock(name="wetrock", dark=(.022, .020, .020), light=(.140, .120, .110), moss=True, wet=.30):
    """Old volcanic rock: cracked into blocks, dark where the spray keeps it wet, moss on whatever faces up."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .9, "Detail": 12, "Roughness": .68}).outputs[0]
    f = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (2, 2, 5)}).outputs[0], "Scale": 2.2, "Detail": 9, "Roughness": .7}).outputs[0]
    wob = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.3, "Detail": 6, "Roughness": .6})
    bent = n.add("ShaderNodeVectorMath", {0: co, 1: n.add("ShaderNodeVectorMath", {0: wob.outputs[1], 1: (1.5, 1.5, .8)}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]
    v = n.add("ShaderNodeTexVoronoi", {"Vector": n.add("ShaderNodeMapping", {"Vector": bent, "Scale": (.55, .55, 1.5)}).outputs[0], "Scale": 1.3}, feature="DISTANCE_TO_EDGE").outputs["Distance"]
    crack = n.math("MAXIMUM", n.add("ShaderNodeMapRange", {"Value": v, "From Min": 0, "From Max": .022}).outputs[0], n.add("ShaderNodeMapRange", {"Value": a, "From Min": .42, "From Max": .56}).outputs[0])
    grit = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 16, "Detail": 6, "Roughness": .75}).outputs[0]
    mixd = n.math("ADD", n.math("MULTIPLY", a, .42), n.math("ADD", n.math("MULTIPLY", f, .34), n.math("MULTIPLY", grit, .24)))
    col = n.add("ShaderNodeMix", {0: n.math("ADD", .35, n.math("MULTIPLY", crack, .65)), 6: (.010, .009, .009, 1), 7: n.ramp(mixd, [(.38, dark), (.50, tuple((p + q) / 2.3 for p, q in zip(dark, light))), (.62, light)])}, data_type="RGBA").outputs[2]
    if moss:
        up = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]
        k = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": up, "From Min": .55, "From Max": .88}).outputs[0], n.add("ShaderNodeMapRange", {"Value": a, "From Min": .50, "From Max": .62}).outputs[0])
        col = n.add("ShaderNodeMix", {0: n.math("MULTIPLY", k, .85), 6: col, 7: n.ramp(grit, [(.35, (.014, .032, .008)), (.65, (.070, .112, .026))])}, data_type="RGBA").outputs[2]
    n.link(col, b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": a, "From Min": .35, "From Max": .65, "To Min": wet, "To Max": .85}).outputs[0], b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", n.math("MULTIPLY", mixd, .85), n.math("MULTIPLY", crack, .15)), "Strength": .9, "Distance": .16}).outputs[0], b.inputs["Normal"])
    return m


def _watermat(ctx, name, speed, dens=1.0, tint=(.86, .92, .95), tea=(.20, .25, .25), stretch=(13, .34), glow=.10):
    """Falling water. The mesh carries a map: across, and distance along the fall. White threads race down it over tea-brown clear water."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    mp = n.add("ShaderNodeMapping", {"Vector": n.add("ShaderNodeTexCoord").outputs["UV"]})
    _scroll(ctx, m, mp, (0, -speed, .12))
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": mp.outputs[0], "Scale": (stretch[0], stretch[1], 1)}).outputs[0], "Scale": 1.0, "Detail": 10, "Roughness": .74, "Distortion": .25}).outputs[0]
    c = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": mp.outputs[0], "Scale": (1.2, .30, 1)}).outputs[0], "Scale": 1.0, "Detail": 4}).outputs[0]
    k = n.math("ADD", n.math("MULTIPLY", a, .62), n.math("MULTIPLY", c, .38))
    white = n.add("ShaderNodeMapRange", {"Value": k, "From Min": .40, "From Max": .58}).outputs[0]
    col = n.add("ShaderNodeMix", {0: white, 6: (*tea, 1), 7: (*tint, 1)}, data_type="RGBA").outputs[2]
    n.link(col, b.inputs["Base Color"])
    n.link(col, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value, b.inputs["Roughness"].default_value = glow, .22
    n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": .8, "Distance": .10}).outputs[0], b.inputs["Normal"])
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": k, "From Min": .40, "From Max": .54, "To Min": .10, "To Max": .96}).outputs[0], dens), 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: b.outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def _sheet(pts, widths, mat, seed=0, bulge=.12, side=(1, 0, 0), cols=26):
    """A ribbon of water along pts, with ragged edges and a lumpy face, carrying the across / along map."""
    P = [Vector(p) for p in pts]
    Q, W = [], []
    for a, b, c, d in zip(P, P[1:], widths, widths[1:]):
        for i in range(8):
            u = i / 8
            Q.append(a.lerp(b, u))
            W.append(c + (d - c) * u)
    Q.append(P[-1])
    W.append(widths[-1])
    for _ in range(6):                                        # round the corners
        Q = [Q[0]] + [(Q[i - 1] + Q[i] * 2 + Q[i + 1]) / 4 for i in range(1, len(Q) - 1)] + [Q[-1]]
    S = Vector(side).normalized()
    v, uv, L = [], [], 0
    for j, (p, w) in enumerate(zip(Q, W)):
        L += (p - Q[j - 1]).length if j else 0
        t = (Q[min(j + 1, len(Q) - 1)] - Q[max(j - 1, 0)]).normalized()
        nrm = S.cross(t).normalized()
        if nrm.y > 0:
            nrm = -nrm
        for i in range(cols + 1):
            s = i / cols * 2 - 1
            ww = w * (1 + .10 * st.fbm(L * .9, seed + (3 if s > 0 else 0), 1, 4, seed) * abs(s))
            q = p + S * (s * ww) + nrm * (bulge * (1 - s * s) + .10 * w ** .5 * st.fbm(s * w * 3, L * .4, 1, 4, seed + 5))
            v.append(tuple(q))
            uv.append((s * w, L))
    R = len(Q)
    C = cols + 1
    o = st.mesh_obj("fallwater", v, [(j * C + i, j * C + i + 1, (j + 1) * C + i + 1, (j + 1) * C + i) for j in range(R - 1) for i in range(cols)], mat, True)
    lay = o.data.uv_layers.new(name="flow")
    for lp in o.data.loops:
        lay.data[lp.index].uv = uv[lp.vertex_index]
    return o


def _river(ctx, name, size, center, z, speed=(0, -1.1), foam=(), deep=(.012, .020, .016), res=2, still=.4):
    """Moving river water, dark and clear like tea, with foam round the given (x, y, radius) points and long streaks drifting off."""
    m, n, b = st.material(name)
    co = n.add("ShaderNodeNewGeometry").outputs["Position"]
    mp = n.add("ShaderNodeMapping", {"Vector": co})
    _scroll(ctx, m, mp, (-speed[0], -speed[1], .25))
    lg = n.add("ShaderNodeTexNoise", {"Vector": mp.outputs[0], "Scale": 1.4, "Detail": 7, "Roughness": .6, "Distortion": .5}).outputs[0]
    sm = n.add("ShaderNodeTexNoise", {"Vector": mp.outputs[0], "Scale": 5.5, "Detail": 6, "Roughness": .62, "Distortion": .8}).outputs[0]
    k = None
    for x, y, r_ in foam:
        d = n.add("ShaderNodeVectorMath", {0: co, 1: (x, y, z)}, operation="DISTANCE").outputs["Value"]
        q = n.add("ShaderNodeMapRange", {"Value": d, "From Min": r_ * .25, "From Max": r_, "To Min": 1, "To Max": 0}).outputs[0]
        k = q if k is None else n.math("MAXIMUM", k, q)
    fo = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", sm, n.math("MULTIPLY", k, .42) if k is not None else 0.0), "From Min": .66, "From Max": .80}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: fo, 6: n.ramp(lg, [(.35, deep), (.65, tuple(q * 2.6 for q in deep))]), 7: (.72, .78, .80, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": fo, "To Min": .05, "To Max": .6}).outputs[0], b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", n.math("MULTIPLY", lg, .7), n.math("MULTIPLY", sm, .3)), "Strength": still, "Distance": .10}).outputs[0], b.inputs["Normal"])
    return st.terrain(name, size, 120, lambda x, y: z + .025 * st.fbm(x, y, .9, 4, 3), m, center)


def _spray(ctx, r, p, w=1.0, n=60, k=1.0, up=1.6):
    """Mist and droplets where water lands."""
    F, fps = ctx.frames, ctx.fps
    pm = pg._smokemat("fallmist", (.74, .80, .84), .26)
    puff = bpy.data.objects.get("mistball") or dr.hide(dr.ball("mistball", 1, pm, (0, 0, 0), None, 1, 22))
    for i in range(14):
        a, ph, x = r.uniform(0, 6), i / 14, r.uniform(-1, 1) * w
        o = dr.copy(puff, p, (a, a * 2, 0), .01)
        o.visible_shadow = False
        for f in range(0, F + 3, 3):
            u = (f / fps / 3.6 + ph) % 1
            o.location = (p[0] + x * (1 + .5 * u) + .3 * u, p[1] - .9 * u * k, p[2] + .1 + up * u ** .8 * k)
            o.scale = (max(.001, (.22 + .60 * u) * k * st.smooth(u / .15) * st.smooth((1 - u) / .5)),) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    drop = bpy.data.objects.get("spraydrop") or dr.hide(dr.ball("spraydrop", 1, st.glow("dropglow", (.90, .95, 1), 1.0), (0, 0, 0), None, 1, 8))
    for i in range(n):
        a, out, v, s, ph, x = r.uniform(-math.pi, 0), r.uniform(.3, 1.3) * k, r.uniform(1.4, 3.6) * k ** .5, r.uniform(.007, .018), r.random(), r.uniform(-1, 1) * w
        T = 2 * v / 9.8
        o = dr.copy(drop, p, (0, 0, 0), s)
        o.visible_shadow = False
        for f in range(0, F + 2, 2):
            u = ((f / fps / (T * 1.35) + ph) % 1) * T
            o.location = (p[0] + x + out * u * math.cos(a), p[1] + out * u * math.sin(a), p[2] + v * u - 4.9 * u * u)
            o.keyframe_insert("location", frame=f)


def _leaves(ctx, r, n=40, area=((-5, 6), (-3, 8)), z=lambda x, y: 0):
    m = [_get("leaf%d" % i, a, b, (.6, .85), 5, .2) for i, (a, b) in enumerate((((.38, .11, .012), (.68, .26, .030)), ((.46, .27, .020), (.76, .50, .060)), ((.26, .035, .014), (.52, .095, .030))))]
    base = [dr.hide(st.mesh_obj("leaf", [(0, -.05, 0), (.035, -.01, .008), (.022, .04, 0), (0, .07, -.004), (-.022, .04, 0), (-.035, -.01, .008)], [(0, 1, 2, 3, 4, 5)], q, False)) for q in m]
    for i in range(n):
        x, y = r.uniform(*area[0]), r.uniform(*area[1])
        dr.copy(base[i % 3], (x, y, z(x, y) + .02), (r.uniform(-.3, .3), r.uniform(-.3, .3), r.uniform(0, 6)), r.uniform(.8, 1.7))


def _woods(r, n, xs, ys, z, keep, k=(.5, .95), autumn=.35):
    kinds = wv._pines()
    wv._forest(kinds, r, n, xs, ys, z, keep, k)
    lf = [_get("birchleaf%d" % i, a, b, (.7, .9), 3, .5, 14) for i, (a, b) in enumerate((((.32, .19, .015), (.70, .46, .060)), ((.30, .085, .012), (.62, .22, .035))))]
    bark = _get("birchbark", (.30, .29, .27), (.66, .64, .60), (.8, .95), 5, .5, 16)
    c = 0
    for i in range(int(n * autumn) * 8):
        if c >= int(n * autumn):
            break
        x, y = r.uniform(*xs), r.uniform(*ys)
        h = z(x, y)
        if not keep(x, y, h):
            continue
        H = r.uniform(2.6, 4.4)
        st.tube("birch", [(x, y, h - .2), (x + r.uniform(-.1, .1), y, h + H * .5), (x + r.uniform(-.25, .25), y, h + H)], .055, bark, None, lambda u: 1.2 - .8 * u)
        v, f = [], []
        for _ in range(420):
            a, q, t = r.uniform(0, TAU), abs(r.gauss(0, .42)), r.uniform(.42, 1.06)
            p = Vector((x + q * math.cos(a) * (1.3 - .6 * t), y + q * math.sin(a) * (1.3 - .6 * t), h + H * t))
            d, e = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized() * .07, Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized() * .06
            j = len(v)
            v += [tuple(p - d), tuple(p + e), tuple(p + d), tuple(p - e)]
            f.append((j, j + 1, j + 2, j + 3))
        st.mesh_obj("crown", v, f, lf[c % 2], False)
        c += 1


def _step(v, s, sharp=.8):
    q = v / s
    k = math.floor(q)
    return s * (k + st.smooth((q - k - (1 - 1 / (1 + 3 * sharp))) * (1 + 3 * sharp)))


KX, KY, KR = .35, 3.1, .80                                  # the kettle
FX, FY = 3.05, 3.9                                         # the open falls


def kettle_split(ctx):
    """A gorge in the autumn north woods: the river splits on a nose of dark rock. On the right it falls into a pool like any waterfall; on the left it pours into a hole in the stone and is gone."""
    F, r = ctx.frames, random.Random(50)
    day = ctx.p.get("light", "mist")
    sc.mood(day, (1.5, 3, 1.5))
    TOP = 4.9

    def h(x, y):
        n1 = st.fbm(x, y, 2.6, 6, 3)
        edge = 4.7 + .7 * n1 - 1.05 * _bump(x, 0, 1.75, 0, .62)
        wall = st.smooth((y - edge) / .75)
        side = st.smooth((abs(x - 1.3 + .5 * st.fbm(y, x, 2.2, 4, 6)) - 4.3 + .30 * min(0, y - 3)) / 1.5)
        z = max(wall * TOP, side * (TOP + .5) * st.smooth((y + 4.8) / 3.2))
        z = _step(z + .30 * st.fbm(x, y, .9, 5, 9), .62, .7) * .8 + z * .2
        bed = -.55 + .75 * st.smooth((1.0 - y - .9 * st.fbm(x, y, 1.6, 5, 5)) / 1.0)      # pool, then the near bank
        z = max(z, bed)
        # river bed notches at the lip
        if y > edge - .5:
            z -= .55 * _bump(x, 0, KX + .10, 0, .50) + .55 * _bump(x, 0, FX, 0, .72)
        # the rock cauldron on the left
        d = math.hypot(x - KX, (y - KY) / .92)
        ring = 1.95 + .22 * st.fbm(x, y, .8, 4, 12) + .5 * st.smooth((y - KY) / 1.0)
        out = st.smooth((1.62 + .25 * st.fbm(x, y, 1.0, 4, 14) - d) / .45)
        z = max(z, ring * out)
        z += (-3.2 - z) * st.smooth((KR + .08 * st.fbm(x, y, .6, 3, 2) - d) / .14)
        flat = _bump(x, y, -1.1, -2.5, 1.4)
        return z * (1 - flat) + .20 * flat + .05 * st.fbm(x, y, .5, 4, 8) * (1 - flat)
    st.terrain("gorge", 30, 640, h, sc.ground("gorge", -.02, .30, dark=.52, cool=(.86, .92, .90)), (1, 7))
    sc.water(ctx, -.02, h, 16, (2.0, 1.0), (-.10, .7), ((FX, 3.1, 4.2),))
    wm = _watermat(ctx, "rivermfall", 4.4)
    lipz = TOP - .35
    _sheet([(FX, 7.6, lipz + .16), (FX, 5.2, lipz + .10), (FX, 4.45, lipz - .15), (FX, 4.05, lipz - 1.3), (FX, 3.75, 2.0), (FX, 3.55, .0)], [.78, .74, .74, .80, .92, 1.08], wm, 2, .14)
    _sheet([(FX - .1, 4.35, lipz - .2), (FX - .15, 3.90, lipz - 1.4), (FX - .2, 3.50, 1.6), (FX - .2, 3.30, .0)], [.40, .48, .60, .72], wm, 7, .16)
    _sheet([(KX + .1, 7.6, lipz + .16), (KX + .1, 5.2, lipz + .10), (KX + .1, 4.55, lipz - .15), (KX + .05, 4.0, lipz - 1.0), (KX, 3.45, 2.2), (KX, 3.2, .4)], [.55, .50, .48, .48, .46, .46], wm, 4, .14)
    _sheet([(KX, 4.4, lipz - .25), (KX - .02, 3.75, lipz - 1.3), (KX - .02, 3.2, 2.0), (KX, 3.05, .6)], [.26, .30, .34, .34], wm, 9, .16)
    sc.mist(ctx, (FX - .1, 3.0, .0), 1.0, .9)
    sc.mist(ctx, (KX, 2.75, 1.85), .30, .42, 5, .24, seed=9)
    wall, rk = sc.face(.15), sc.rocks()
    for x, y, z, yaw, k in ((-2.95, 2.75, -.5, 16, 1.16), (6.25, 2.55, -.5, -16, 1.16), (-7.0, 2.4, -.4, 44, 1.2), (10.0, 2.2, -.4, -46, 1.2)):
        sc.put(wall, (x, y, z), (0, 0, math.radians(yaw)), k)
    sc.put(wall, (1.75, 3.25, -.6), (0, 0, .10), (.24, .55, 1.16))                 # the nose that splits the river
    for i in range(15):                                                            # the stone pot, built of old blocks
        a = math.pi * (1.0 + 1.0 * i / 14)
        k = r.uniform(.60, .82)
        for lay in (0, 1):
            z = (.02, .82)[lay] + r.uniform(-.08, .08)
            d = 1.52 - .16 * lay
            sc.put(rk[r.randrange(6)], (KX + d * math.cos(a), KY + d * .92 * math.sin(a), z), (r.uniform(-.2, .2), r.uniform(-.2, .2), r.uniform(0, 6.3)), k * (1, .86)[lay])
    away = lambda x, y, d=1.3: math.hypot(x + 1.1, y + 2.5) > d
    for x, y, k, i in ((4.9, 1.9, .75, 0), (5.4, .2, .6, 3), (-2.9, 1.6, .8, 2), (-3.5, -.3, .6, 4), (1.6, 1.0, .42, 8), (3.6, .2, .34, 10), (.9, -.4, .30, 11), (4.2, -1.5, .5, 1), (2.4, -2.2, .30, 7)):
        sc.put(rk[i], (x, y, h(x, y) - .1 * k), (0, 0, r.uniform(0, 6.3)), k)
    sc.scatter(r, rk, 130, lambda r: (lambda x, y: (x, y) if away(x, y, .9) else None)(r.uniform(-3.5, 5.5), r.uniform(-4, 1.6)), h, (.03, .11), .02, .3)
    sc.woods(r, 60, (-10, 13), (6.4, 21), h, lambda x, y, z: z > 3.9 and abs(x - KX) > 1.1 and abs(x - FX) > 1.4, (.34, .60))
    sc.woods(r, 7, (-8, -3.8), (0, 6), h, lambda x, y, z: z > 1.0, (.32, .5))
    sc.woods(r, 7, (6.2, 11), (0, 6), h, lambda x, y, z: z > 1.0, (.32, .5))
    fern, grass = sc.green()
    small = sc.firs()[2]
    sc.scatter(r, small, 26, lambda r: (lambda x, y: (x, y) if h(x, y) > 1.2 and abs(x - KX) > 1.9 and abs(x - FX) > 1.2 else None)(r.uniform(-6, 9), r.uniform(1, 7)), h, (.16, .34), .05)
    bank = lambda r: (lambda x, y: (x, y) if away(x, y) and h(x, y) > .06 and not math.hypot(x - KX, y - KY) < 1.9 else None)(r.uniform(-4.6, 5.6), r.uniform(-4.6, 4.5))
    sc.scatter(r, fern, 170, bank, h, (.45, 1.05), .02, .2)
    sc.scatter(r, grass, 620, lambda r: (lambda p: p if p and p[1] < 2.5 else None)(bank(r)), h, (.6, 1.2))
    sc.scatter(r, fern, 60, lambda r: (lambda x: (x, r.uniform(5.2, 6.6)) if abs(x - KX) > .9 and abs(x - FX) > 1.1 else None)(r.uniform(-5, 8)), h, (.6, 1.2))
    log, = sc.load("dead_tree_trunk_02", ["dead_tree_trunk_02_LOD2"])
    sc.tint(log, (.85, .85, .80), .8, .7)
    sc.put(log, (3.9, -.75, .28), (.05, .10, 2.7), .85)
    sc.sway(ctx)
    st.camera((-.5, -8.0, 3.5), (.30, 1.7, 2.45), ctx.move, ctx.amount, F, 28, (1.4, 3.0, 2.2), 7)
    sc.finish(day)


def kettle_hole(ctx):
    """Right above the hole: a smooth stone cauldron, white water spinning down into the dark. Sticks and ping-pong balls go in, and none come out."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(7)
    sc.mood("mist", (1.5, 2, 0))
    X, Y, R = 1.45, 1.2, 1.95
    fall = [(X + .6, 9.5, 2.55), (X + .6, 8.4, 2.5), (X + .5, 5.4, 2.1), (X + .35, 4.2, 1.55), (X + .25, 3.2, .5), (X + .2, 2.7, -1.3)]

    def bed(y):
        """Where the stream runs: its middle and its height at y."""
        for (x1, y1, z1), (x0, y0, z0) in zip(fall, fall[1:]):
            if y >= y0:
                u = min(1, (y - y0) / (y1 - y0))
                return x0 + (x1 - x0) * u, z0 + (z1 - z0) * u
        return fall[-1][0], fall[-1][2]

    def h(x, y):
        d = math.hypot((x - X) / 1.05, (y - Y) / .92)
        z = .22 * st.fbm(x, y, 1.6, 6, 4) + .10 * st.fbm(x, y, .45, 4, 9)
        z += 1.9 * st.smooth((y - 3.9 - .6 * st.fbm(x, y, 1.6, 4, 2)) / 1.2) + 1.3 * st.smooth((x - 4.2) / 1.2)
        k = .55 * (1 - st.smooth((y - 5.5) / 2))
        z = _step(z, .34, .5) * k + z * (1 - k)
        z += .16 * math.exp(-((d - R - .25) / .35) ** 2) + .30 * st.smooth((y - Y) / 1.5)
        w = R + .10 * st.fbm(x, y, .9, 4, 6)
        z += -4.6 * st.smooth((w - d) / .42)
        if y > 2.7:                                           # the channel the water has cut, so nothing sticks up through it
            mx, mz = bed(y)
            z = min(z, mz - .24 + 3.2 * max(0, abs(x - mx) - .80 - .22 * st.fbm(x, y, .8, 4, 12)))
        f = _bump(x, y, -1.15, -2.0, 1.25)
        return z * (1 - f) + .02 * f
    st.terrain("stone", 25, 760, h, sc.ground("kettlerock", -9, .45, dark=.46, moss=.95, cool=(.84, .92, .90)), (.8, 7.0))
    wm = _watermat(ctx, "rivermfall", 4.4)
    _sheet(fall, [1.0, 1.0, .88, .80, .78, .86], wm, 3, .16)
    _sheet([(x - .05, y - .10, z + .05) for x, y, z in fall], [.6, .6, .52, .50, .52, .60], wm, 8, .20)
    # the whirl
    m, n, b = st.material("whirl")
    uv = n.add("ShaderNodeTexCoord").outputs["UV"]
    mp = n.add("ShaderNodeMapping", {"Vector": uv})
    _scroll(ctx, m, mp, (.0, -1.2, 0))
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": mp.outputs[0], "Scale": (3.0, 3.0, 1)}).outputs[0], "Scale": 1.0, "Detail": 9, "Roughness": .66, "Distortion": .5}).outputs[0]
    dep = n.add("ShaderNodeSeparateXYZ", {0: uv}).outputs[1]
    n.link(n.add("ShaderNodeMix", {0: n.add("ShaderNodeMapRange", {"Value": n.math("SUBTRACT", a, n.math("MULTIPLY", dep, .045)), "From Min": .44, "From Max": .58}).outputs[0], 6: (.020, .050, .048, 1), 7: (.72, .82, .84, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .12
    n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": .6, "Distance": .08}).outputs[0], b.inputs["Normal"])
    A, J = 120, 40
    v, uvs = [], []
    prof = lambda u: (R * 1.02 * (1 - u) ** 1.3 + .16, -.22 - 3.8 * u ** 1.25)
    for j in range(J + 1):
        rr, zz = prof(j / J)
        for i in range(A + 1):
            t = TAU * i / A
            v.append((X + 1.05 * rr * math.cos(t), Y + .92 * rr * math.sin(t), zz + .05 * math.sin(3 * t + j * .35) * (1 - j / J)))
            uvs.append((i / A * 6 + j / J * 7, j / J * 5))
    o = st.mesh_obj("whirlpool", v, [(j * (A + 1) + i, j * (A + 1) + i + 1, (j + 1) * (A + 1) + i + 1, (j + 1) * (A + 1) + i) for j in range(J) for i in range(A)], m, True)
    lay = o.data.uv_layers.new(name="flow")
    for lp in o.data.loops:
        lay.data[lp.index].uv = uvs[lp.vertex_index]
    # things people throw in, circling down
    wood, balls = _get("driftstick", (.070, .042, .024), (.230, .150, .090), (.7, .9), 4, .6, 20), [_get("pong%d" % i, a_, b_, (.25, .4), 3, .05) for i, (a_, b_) in enumerate((((.78, .76, .70), (.92, .90, .84)), ((.72, .26, .020), (.92, .42, .05))))]
    for i in range(11):
        e = st.empty("thrown", (0, 0, 0))
        if i % 4 == 3:
            L = r.uniform(.24, .42)
            st.tube("stick", [(-L, 0, 0), (0, .03, .02), (L, -.02, 0)], .026, wood, e, lambda u: 1.1 - .4 * u)
            st.tube("twiglet", [(.05, .02, .01), (.12, .12, .05), (.16, .18, .07)], .012, wood, e)
        else:
            dr.ball("pingpong", .075, balls[i % 2], (0, 0, 0), e, 1, 22)
        ph, a0, T = i / 11, r.uniform(0, TAU), 5.2
        for f in range(0, F + 2, 2):
            u = (f / fps / T + ph) % 1
            rr, zz = prof(.05 + .80 * u ** 1.3)
            t = a0 + 9.0 * u + 9 * u * u
            e.location = (X + 1.05 * rr * math.cos(t), Y + .92 * rr * math.sin(t), zz + .06 + (1.6 * (1 - u / .06) ** 2 if u < .06 else 0))
            e.rotation_euler = (t * 1.7, t, t)
            e.scale = (1 if u < .93 else max(.001, (1 - u) / .07),) * 3
            e.keyframe_insert("location", frame=f)
            e.keyframe_insert("rotation_euler", frame=f)
            e.keyframe_insert("scale", frame=f)
    sc.mist(ctx, (X + .15, 2.45, -.7), .7, .62, 9, .30, 64)
    rk = sc.rocks(-9, (.70, .80, .76), .60, .50)
    clear = lambda x, y: math.hypot((x - X) / 1.05, (y - Y) / .92) > R + .18 and math.hypot(x + 1.15, y + 2.0) > 1.0 and not (y > 2.7 and abs(x - bed(y)[0]) < 1.0)
    for i in range(30):                                                            # broken blocks round the rim
        a = TAU * i / 30 + r.uniform(-.08, .08)
        d = R + r.uniform(.30, .60)
        x, y, k = X + 1.05 * d * math.cos(a), Y + .92 * d * math.sin(a), r.uniform(.16, .42)
        if clear(x, y):
            sc.put(rk[r.randrange(13)], (x, y, h(x, y) - .16 * k), (r.uniform(-.2, .2), r.uniform(-.2, .2), r.uniform(0, 6.3)), k)
    for x, y, k, i in ((-2.6, 2.6, .9, 0), (-3.4, .4, .8, 2), (4.9, 2.6, 1.0, 4), (5.0, .2, .7, 1), (-1.3, 4.3, .8, 5), (4.0, 4.7, .9, 3), (3.9, -1.9, .55, 6)):
        sc.put(rk[i], (x, y, h(x, y) - .15 * k), (0, 0, r.uniform(0, 6.3)), k)
    spot = lambda r: (lambda x, y: (x, y) if clear(x, y) else None)(r.uniform(-4.5, 6), r.uniform(-4.2, 6.5))
    sc.scatter(r, rk, 110, spot, h, (.03, .11), .02, .3)
    fern, grass = sc.green()
    sc.scatter(r, fern, 330, lambda r: (lambda p: p if p and math.hypot(p[0] - X, p[1] - Y) > R + .55 and (p[1] > 1 or p[0] < -2 or p[0] > 3.6 or p[1] < -3) else None)(spot(r)), h, (.55, 1.25), .02, .2)
    sc.scatter(r, grass, 900, spot, h, (.5, 1.1))
    sc.scatter(r, sc.firs()[2], 30, lambda r: (lambda x, y: (x, y) if clear(x, y) and (abs(x - 1.5) > 4 or y > 5) else None)(r.uniform(-6, 9), r.uniform(1.5, 9)), h, (.18, .40), .05)
    sc.woods(r, 60, (-10, 12), (6.8, 17), h, lambda x, y, z: abs(x - X - .5) > 1.6, (.36, .62), 11)
    sc.sway(ctx)
    q = st.light("AREA", (X - .6, Y - 1.0, 4.6), (X, Y, -1.5), 150, (.80, .92, 1), 1.4)
    q.visible_glossy = q.visible_camera = False
    st.camera((-.5, -6.6, 5.6), (.40, 1.4, .45), ctx.move, ctx.amount, F, 26, (1.5, 1.4, .2), 6)
    sc.finish("mist")


def kettle_under(ctx):
    """Down inside, under water: a pillar of bubbles hammers into a round stone chamber, and whatever fell in is spun round and round and ground to splinters."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(11)
    st.world_color((.006, .030, .036), .7)
    wall = sc.rockskin("drownedrock", "mossy_rock", .26, .62, (.55, .95, .95))
    cr._cavern(wall, 9, 6.6, 12, 7.4, 3)
    X, Y = 1.55, 3.0
    fl_ = sc.rockskin("gravelbed", "river_small_rocks", .50, .75, (.60, .95, .95))
    rk = sc.rocks(None, (.50, .86, .86), .7, .6)
    h = lambda x, y: .14 * st.fbm(x, y, 1.2, 6, 3) * (1 - _bump(x, y, -1.1, -2.5, 1.6)) - .55 * _bump(x, y, X, Y, 1.7)
    st.terrain("bed", 22, 260, h, fl_, (0, 3))
    for i in range(70):
        a, d, s = r.uniform(0, TAU), r.uniform(1.4, 5.0), r.uniform(.05, .30)
        x, y = X + d * math.cos(a), Y + d * math.sin(a)
        if math.hypot(x + 1.1, y + 2.4) < 1.2 or y < -2.6:
            continue
        sc.put(rk[r.randrange(13)], (x, y, h(x, y) - .02), (r.uniform(-.3, .3), r.uniform(-.3, .3), a), s * 1.1)
    face = sc.face(None, (.50, .86, .86), .6, .6)
    for x, y, z, yaw, k in ((-3.6, 5.6, -.8, 34, 1.15), (6.2, 5.8, -.8, -34, 1.2), (1.2, 8.0, -.6, 0, 1.3), (-5.4, 1.2, -.8, 74, 1.1), (7.6, 1.4, -.8, -74, 1.1)):
        sc.put(face, (x, y, z), (0, 0, math.radians(yaw)), k)
    for x, y, k, i in ((-2.9, .6, .7, 0), (4.6, .4, .8, 2), (-2.6, 3.4, .9, 4), (5.4, 3.0, .9, 5), (3.3, -1.6, .4, 8)):
        sc.put(rk[i], (x, y, h(x, y) - .1), (0, 0, r.uniform(0, 6.3)), k)
    bub = dr.hide(dr.ball("bubble", 1, dr.glass("bubbleglass", (.75, .95, .95), 1.4), (0, 0, 0), None, 1, 12))
    for i in range(420):                                     # driven down, then curling up and out
        a, ph, sp, s = r.uniform(0, TAU), r.random(), r.uniform(.28, .46), r.uniform(.014, .070) * (1.5 if i % 23 == 0 else 1)
        o = dr.copy(bub, (0, 0, 0), (0, 0, 0), s)
        w = r.uniform(.1, .55)
        for f in range(0, F + 2, 2):
            u = (f / fps * sp + ph) % 1
            if u < .5:
                q = u / .5
                d, z = w * (.8 + .5 * q), 6.6 - 6.1 * q ** .8
            else:
                q = (u - .5) / .5
                d, z = w * 1.3 + 2.1 * math.sin(q * math.pi * .62) * (.5 + w), .5 + 3.9 * q ** 1.4
            t = a + 5.5 * u
            o.location = (X + d * math.cos(t), Y + d * math.sin(t), z)
            o.keyframe_insert("location", frame=f)
    # plume of white water
    wm = _watermat(ctx, "plumewater", 5.2, .40, (.66, .93, .95), (.06, .22, .24), (7.0, .42), .45)
    A, J = 60, 40
    for k_, (r0, sink) in enumerate(((.42, 1.0), (.66, .92))):
        v, uvs = [], []
        for j in range(J + 1):
            u = j / J
            rr = r0 * (1 + .45 * u ** 3) * (1 + .18 * st.fbm(u * 5, k_, 1, 4, 2))
            for i in range(A + 1):
                t = TAU * i / A
                q = rr * (1 + .20 * st.fbm(math.cos(t) * 1.6, math.sin(t) * 1.6 + u * 3, 1, 4, 5 + k_))
                v.append((X + q * math.cos(t + u * 1.5), Y + q * math.sin(t + u * 1.5), 7.2 - 6.6 * sink * u))
                uvs.append((3 * i / A * rr / r0, 6.6 * u))
        o = st.mesh_obj("plume", v, [(j * (A + 1) + i, j * (A + 1) + i + 1, (j + 1) * (A + 1) + i + 1, (j + 1) * (A + 1) + i) for j in range(J) for i in range(A)], wm, True)
        o.visible_shadow = False
        lay = o.data.uv_layers.new(name="flow")
        for lp in o.data.loops:
            lay.data[lp.index].uv = uvs[lp.vertex_index]
    for z, w, k, t in ((.35, .9, 1.25, .55), (1.3, .5, .9, .40), (2.6, .2, .55, .24), (4.2, .1, .42, .16)):   # the jet breaks up into clouds of tiny bubbles
        sc.mist(ctx, (X, Y - .5, z), w, k, 6, t, 88, int(z * 10), (.60, .95, .94))
    # trapped things going round
    wood, balls = _get("driftstick", (.070, .042, .024), (.230, .150, .090), (.7, .9), 4, .6, 20), [_get("pong%d" % i, a_, b_, (.25, .4), 3, .05) for i, (a_, b_) in enumerate((((.78, .76, .70), (.92, .90, .84)), ((.72, .26, .020), (.92, .42, .05))))]
    for i in range(54):
        e = st.empty("caught", (0, 0, 0))
        if i < 12:
            L = r.uniform(.22, .55)
            st.tube("stick", [(-L, 0, 0), (0, .04, .02), (L, -.02, 0)], .036, wood, e, lambda u: 1.1 - .4 * u)
        elif i < 22:
            dr.ball("pingpong", .085, balls[i % 2], (0, 0, 0), e, 1, 22)
        else:
            L = r.uniform(.03, .11)
            st.box("splinter", (L * 2, .018, .012), (0, 0, 0), wood, 0, parent=e)
        a, d, z0, sp, q0 = r.uniform(0, TAU), r.uniform(1.0, 2.3), r.uniform(.7, 3.7), r.uniform(1.0, 1.6), r.uniform(0, 6)
        for f in range(0, F + 2, 2):
            t = f / fps
            w = a + sp * t * 1.7 / d ** .6
            dd = d + .28 * math.sin(t * 1.1 + q0)
            e.location = (X + dd * math.cos(w), Y + dd * math.sin(w), z0 + .65 * math.sin(t * 1.4 + q0))
            e.rotation_euler = (t * 2.2 + q0, t * 1.6, w)
            e.keyframe_insert("location", frame=f)
            e.keyframe_insert("rotation_euler", frame=f)
    q = st.light("SPOT", (X, Y, 9.5), (X, Y, 0), 5200, (.62, .96, 1), .5)
    q.data.spot_size, q.data.spot_blend, q.visible_camera = .55, .8, False
    for p, t, e_, c, s in (((X, Y - 2.4, 5.6), (X, Y + 1.5, 1.5), 360, (.42, .92, .95), 2.4), ((-3.4, -4.4, 4.4), (.2, .6, .8), 260, (.62, .92, .92), 2.4), ((4.4, -3.2, 5.0), (1.6, 2.6, 1.0), 260, (.40, .76, 1), 2.6), ((X + 1.6, Y + 2.4, 3.2), (X - 1, Y - 1, 1), 150, (.40, 1, .85), 1.6)):
        q = st.light("AREA", p, t, e_, c, s)
        q.visible_glossy = q.visible_camera = False
    st.motes(150, ((-4, 6), (-3, 8), (.1, 6)), .008, st.glow("silt", (.60, .92, .90), .9), F, (.10, -.05, .05), 5)
    st.camera((-.5, -8.0, 2.3), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 28, (1.5, 2.6, 2.0), 6)
    st.grade((.020, .110, .125), 6, 26, .55, .6, 1.0, .16)


def kettle_lake(ctx):
    """Lake Superior at dusk: a cold inland sea, a lighthouse on a cliff, and a pale glow welling up from under the water, as if a hidden river came out down there."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(80)
    sc.mood("dusk", (1.5, 5, 0))
    gs._ocean(ctx, -.25, 6, .20, .7, (.006, .022, .040), (.035, .110, .150), .18, size=100, res=16)
    rock = sc.ground("shorerock", -.22, .55, dark=.55)
    crag = sc.rockskin("cragrock", "mossy_rock", .22, .55, wet=-.2)

    def h(x, y):
        near = .30 * st.smooth((1.2 - y - 1.1 * st.fbm(x, y, 2.0, 5, 3)) / 1.0) - .75 * st.smooth((y - .2 - 1.0 * st.fbm(x, y, 1.8, 5, 6)) / 1.4)
        f = _bump(x, y, -1.1, -2.5, 1.5)
        return (near + .16 * st.fbm(x, y, .9, 6, 8)) * (1 - f) + .30 * f
    st.terrain("shore", 20, 420, h, rock, (0, -2))

    def cliff(x, y):
        d = 1 - math.hypot((x - 6.4) / 4.8, (y - 15) / 5.2) + .16 * st.fbm(x, y, 2.4, 5, 2)
        z = 4.6 * st.smooth(d / .22) + .5 * st.fbm(x, y, 2, 5, 4)
        return _step(z, .8, .6) * .6 + z * .4 - .9
    st.terrain("cliff", 16, 420, cliff, crag, (7, 15))
    lx, ly = 3.9, 13.6
    lz = cliff(lx, ly)
    white, brick, black = _get("lightwhite", (.52, .50, .45), (.76, .74, .68), (.6, .8), 2, .3), sc.rockskin("lightbrick", "large_sandstone_blocks_01", .55, .95, (1, .97, .90)), _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4)
    st.lathe("tower", [(0, -1), (.80, -1), (.72, 1.9), (.84, 1.95), (.84, 2.08), (0, 2.08)], brick, 8).location = (lx, ly, lz)
    st.lathe("gallery", [(0, 2.08), (.98, 2.08), (.98, 2.16), (0, 2.16)], white, 32).location = (lx, ly, lz)
    st.lathe("lampglass", [(.46, 2.16), (.46, 2.95)], dr.glass("lampglass", (1, .85, .6), 1.2), 10).location = (lx, ly, lz)
    for i in range(10):
        a = TAU * i / 10
        st.tube("mullion", [(lx + .46 * math.cos(a), ly + .46 * math.sin(a), lz + z) for z in (2.16, 2.55, 2.95)], .022, black)
        st.tube("galleryrail", [(lx + .94 * math.cos(a), ly + .94 * math.sin(a), lz + z) for z in (2.16, 2.32, 2.46)], .016, black)
    st.lathe("cap", [(.60, 2.93), (.52, 3.10), (.22, 3.36), (.06, 3.46), (0, 3.62)], black, 32).location = (lx, ly, lz)
    dr.ball("lens", .24, st.glow("lightlens", (1, .84, .52), 22), (lx, ly, lz + 2.55), None, 1.3, 24)
    B = st.empty("beamturn", (lx, ly, lz + 2.55))
    bm, n, b = st.material("lightbeam")
    g = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Generated"]}).outputs[2]
    fc = n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", 1, fc), 2.0), n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", 1, g), 1.6), .34)), 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: n.add("ShaderNodeEmission", {"Color": (1, .84, .56, 1), "Strength": 1.3}).outputs[0]}).outputs[0], bm.node_tree.nodes["Material Output"].inputs["Surface"])
    for s in (0, math.pi):
        o = st.lathe("beam", [(.16, .1), (1.7, 17)], bm, 40, B)
        o.rotation_euler, o.visible_shadow = (math.pi / 2, 0, s), False
    for f in (0, F):
        B.rotation_euler = (0, 0, .9 + .30 * f / fps)
        B.keyframe_insert("rotation_euler", frame=f)
    st.box("house", (1.5, 1.2, 1.0), (lx + 2.0, ly + .4, cliff(lx + 2.0, ly + .4) + .45), brick, .02)
    st.mesh_obj("houseroof", [(lx + 1.15, ly - .3, 0), (lx + 2.85, ly - .3, 0), (lx + 2.85, ly + 1.1, 0), (lx + 1.15, ly + 1.1, 0), (lx + 1.15, ly + .4, .62), (lx + 2.85, ly + .4, .62)], [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], black, False).location.z = cliff(lx + 2.0, ly + .4) + .95
    for q in (-.35, .35):
        st.box("housewindow", (.26, .03, .34), (lx + 2.0 + q, ly - .205, cliff(lx + 2, ly + .4) + .50), st.glow("cabin", (1, .70, .36), 3.0), 0)
    wall, rk = sc.face(-.1), sc.rocks(-.15)
    for x, y, z, yaw, k in ((4.2, 9.7, -1.1, -10, 1.06), (8.5, 8.7, -1.1, 4, 1.12), (2.2, 12.6, -1.1, -58, 1.04), (12.4, 9.8, -1.1, 24, 1.1)):
        sc.put(wall, (x, y, z), (0, 0, math.radians(yaw)), k)
    for i in range(38):
        a = r.uniform(3.1, 6.1)
        sc.put(rk[r.randrange(13)], (6.4 + 5.9 * math.cos(a), 14.2 + 6.3 * math.sin(a), -.60), (0, 0, r.uniform(0, 6.3)), r.uniform(.4, 1.1))
    house = lambda x, y: math.hypot(x - lx, y - ly) > 1.5 and math.hypot(x - lx - 2, y - ly) > 1.9
    sc.woods(r, 34, (3.0, 13), (13.0, 20), cliff, lambda x, y, z: z > 2.6 and house(x, y) and y > ly + .8, (.20, .34), 0)
    fern, grass = sc.green()
    dry = lambda r: (lambda x, y: (x, y) if h(x, y) > .02 and math.hypot(x + 1.1, y + 2.5) > 1.2 else None)(r.uniform(-5, 6), r.uniform(-5, 1.6))
    for x, y, k, i in ((-3.1, .3, .8, 0), (-2.4, 1.5, .5, 8), (3.7, .2, .9, 2), (4.6, -1.0, .8, 4), (2.3, .9, .5, 1), (.5, 1.3, .34, 10), (1.5, -1.2, .26, 11), (-3.4, -1.8, .7, 5), (3.1, -2.8, .4, 7), (.4, -.2, .2, 9)):
        sc.put(rk[i], (x, y, h(x, y) - .12 * k), (0, 0, r.uniform(0, 6.3)), k)
    sc.scatter(r, rk, 420, lambda r: (lambda x, y: (x, y) if math.hypot(x + 1.1, y + 2.5) > .9 else None)(r.uniform(-5, 6), r.uniform(-4.8, 1.9)), h, (.03, .16), .02, .3)
    sc.scatter(r, grass, 420, dry, h, (.5, 1.1))
    sc.scatter(r, fern, 40, lambda r: (lambda p: p if p and (p[0] < -2 or p[0] > 2.4) else None)(dry(r)), h, (.4, .8), .02, .2)
    sc.sway(ctx)
    # the glow under the waves
    gm, n, b = st.material("welling")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    d = n.add("ShaderNodeVectorMath", {0: co, 1: (0, 0, 0)}, operation="DISTANCE").outputs["Value"]
    tw = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (2, 2, 1)}).outputs[0], "Scale": 1.6, "Detail": 6, "Distortion": 1.6}).outputs[0]
    al = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": d, "From Min": .1, "From Max": 1.0, "To Min": 1, "To Max": 0}).outputs[0], n.add("ShaderNodeMapRange", {"Value": tw, "From Min": .3, "From Max": .7}).outputs[0])
    n.link(n.add("ShaderNodeMixShader", {0: al, 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: n.add("ShaderNodeEmission", {"Color": (.16, .90, .82, 1), "Strength": 1.5}).outputs[0]}).outputs[0], gm.node_tree.nodes["Material Output"].inputs["Surface"])
    for i, (z, k) in enumerate(((.02, 1.0), (.10, .62))):
        o = st.lathe("wellglow", [(0, 0), (1, 0)], gm, 60)
        o.location, o.visible_shadow = (1.5, 5.6, z), False
        for f in range(0, F + 4, 4):
            t = f / fps
            q = k * (1 + .06 * math.sin(t * 1.6 + i))
            o.scale, o.rotation_euler = (2.5 * q, 1.7 * q, 1), (0, 0, t * (.25 - .5 * i))
            o.keyframe_insert("scale", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    q = st.light("POINT", (1.5, 5.6, .7), (0, 0, 0), 130, (.20, 1, .88), .6)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-4.0, -4.8, 4.6), (.2, .6, .6), 230, (1, .78, .60), 2.8).visible_glossy = False
    st.light("AREA", (4.8, -4.2, 5.2), (1, 2.6, .4), 260, (.44, .62, 1), 3.2).visible_glossy = False
    st.camera((-.5, -8.0, 2.4), (.25, 1.7, 2.35), ctx.move, ctx.amount, F, 28, (1.6, 6, 2.0), 7)
    sc.finish("dusk")


def kettle_meter(ctx):
    """The scientists' measuring staff standing in the river, and their meter on a tripod. show=above: over the falls, it reads 123. show=below: past the falls, where the water boils up again, 121."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(123)
    below = ctx.p.get("show", "above") == "below"
    sc.mood("gold", (1.5, 3, 0))

    def bank(y):
        return 2.1 + .9 * math.sin(y * .22 + (.6 if below else 0)) + .6 * st.smooth((y - 8) / 12)
    cx = lambda y: 1.7 + .9 * math.sin(y * .13 + (2.4 if below else 0)) * st.smooth(y / 6)

    def h(x, y):
        d = abs(x - cx(y)) - bank(y) - .5 * st.fbm(x, y, 1.6, 5, 4)
        if y < .5:
            d = max(d, (.2 - y - .6 * st.fbm(x, y, 1.4, 4, 7)))
        z = -.62 + 1.0 * st.smooth(d / .9) + 2.4 * st.smooth((d - .8) / 4.5) * st.smooth((y + 1) / 5)
        f = _bump(x, y, -1.1, -2.5, 1.5)
        return (z + .14 * st.fbm(x, y, .9, 6, 3)) * (1 - f) + .28 * f
    st.terrain("banks", 70, 560, h, sc.ground("riverbank", -.10, .12), (0, 26))
    BX, BY = 2.6, 4.9
    sc.water(ctx, -.10, h, 50, (1.5, 18), (-.08, 1.3), ((BX, BY, 3.2), (1.18, 2.6, .7)) if below else ((3.3, 6.5, 1.6), (.4, 9.0, 1.4), (1.18, 2.6, .7)), rough=.5, res=260)
    rk = sc.rocks(0)
    for i in range(70):
        y = r.uniform(.6, 20)
        x = cx(y) + r.choice((-1, 1)) * bank(y) * r.uniform(.72, 1.25) if i % 3 else cx(y) + r.uniform(-1.6, 1.6)
        k = r.uniform(.14, .50)
        if math.hypot(x - 1.4, y - 2.6) < 1.6 or (below and math.hypot(x - BX, y - BY) < 1.8):
            continue
        sc.put(rk[r.randrange(13)], (x, y, max(-.30, h(x, y)) - .1 * k), (0, 0, r.uniform(0, 6.3)), k)
    for x, y, k, i in ((-3.2, 1.0, .8, 0), (-3.6, 4.2, 1.0, 2), (5.0, 1.2, .8, 4), (5.6, 4.6, 1.1, 5), (.9, -1.0, .22, 9), (3.6, -1.3, .34, 11)):
        sc.put(rk[i], (x, y, h(x, y) - .12 * k), (0, 0, r.uniform(0, 6.3)), k)
    if below:                                                 # water welling up from under the bed
        m = _get("boilfoam", (.60, .68, .70), (.86, .92, .94), (.2, .5), 3, .5)
        for i in range(9):
            a, d = TAU * i / 9, 0 if i == 0 else r.uniform(.5, 1.0)
            o = dr.ball("boil", 1, m if i % 2 else _get("boildark", (.030, .060, .054), (.110, .170, .155), (.05, .15), 2, .4), (BX + d * math.cos(a), BY + d * .7 * math.sin(a), -.12), None, 1, 30)
            for f in range(0, F + 3, 3):
                q = .5 + .5 * math.sin(f / fps * 2.4 + i * 1.7)
                o.scale = (.50 + .16 * q, .40 + .12 * q, .10 + .13 * q)
                o.keyframe_insert("scale", frame=f)
        sc.mist(ctx, (BX, BY, .0), .6, .5, 6, .20)
    for q in sc.load("wooden_crate_02", ["wooden_crate_02_crate", "wooden_crate_02_lid"]):  # their gear
        sc.put(q, (3.55, .45, h(3.55, .45) - .02), (0, 0, .5), .9)
    steel, yel = _get("wellsteel", (.12, .13, .14), (.32, .34, .36), (.3, .55), 4, .3, metallic=.6), _get("meteryellow", (.52, .36, .020), (.82, .60, .060), (.3, .5), 3, .15)
    red = _get("staffred", (.42, .030, .020), (.68, .070, .045), (.4, .6), 4, .1)
    white = _get("staffwhite", (.60, .60, .57), (.82, .82, .78), (.4, .6), 4, .1)
    sx, sy = 1.18, 2.65                                       # striped staff with a little propeller
    for i in range(13):
        st.box("staff", (.075, .035, .20), (sx, sy, -.45 + .20 * i), red if i % 2 else white, 0)
    p = st.empty("prop", (sx + .16, sy - .05, .10))
    st.tube("proparm", [(sx, sy, .10), (sx + .08, sy - .03, .10), (sx + .16, sy - .05, .10)], .014, steel)
    for i in range(6):
        a = TAU * i / 6
        dr.ball("cup", .045, steel, (.13 * math.cos(a), .13 * math.sin(a), 0), p, 1, 14)
        st.tube("cuparm", [(0, 0, 0), (.06 * math.cos(a), .06 * math.sin(a), 0), (.12 * math.cos(a), .12 * math.sin(a), 0)], .008, steel, p)
    for f in (0, F):
        p.rotation_euler = (0, 0, 9 * f / fps)
        p.keyframe_insert("rotation_euler", frame=f)
    for c in p.animation_data.action.fcurves:
        for q in c.keyframe_points:
            q.interpolation = "LINEAR"
    # the meter
    MX, MY = 2.85, 1.45
    z0 = max(-.4, h(MX, MY))
    for i in range(3):
        a = -math.pi / 2 + TAU * i / 3
        st.tube("tripod", [(MX, MY, 1.28), (MX + .22 * math.cos(a), MY + .22 * math.sin(a), .6), (MX + .46 * math.cos(a), MY + .46 * math.sin(a), z0 - .1)], .026, yel)
    M = st.empty("meter", (MX, MY, 1.70))
    M.rotation_euler = (-.10, 0, -.22)
    st.box("meterbox", (1.30, .22, .82), (0, 0, 0), yel, .05, parent=M)
    st.box("bezel", (1.14, .03, .66), (0, -.115, 0), _get("plasticblack", (.010, .010, .012), (.030, .030, .034), (.35, .55), 3, .1), .02, parent=M)
    st.box("lcd", (1.04, .02, .56), (0, -.130, 0), st.glow("lcdback", (.010, .045, .034), 1.0), 0, parent=M)
    dig = st.glow("lcddigits", (.35, 1, .62), 2.6)
    wow._text("121" if below else "123", .40, dig, (0, -.146, .06), parent=M, extrude=.001)
    wow._text("CUBIC FT / SEC", .085, dig, (0, -.146, -.20), parent=M, extrude=.001)
    st.tube("cable", [(MX - .1, MY + .1, 1.35), (MX - .5, MY + 1.2, .35), (sx + .05, sy - .1, 1.2)], .014, _get("aperture", (.004, .004, .005), (.012, .012, .014), (.7, .9)))
    # sun through the trees
    keep = lambda x, y, z: z > .75 and abs(x - cx(y)) > bank(y) + 1.0
    sc.woods(r, 230, (-14, 17), (4, 40), h, keep, (.40, .72), 14)
    fern, grass = sc.green()
    dry = lambda r: (lambda x, y: (x, y) if h(x, y) > .06 and math.hypot(x + 1.1, y + 2.5) > 1.25 and math.hypot(x - MX, y - MY) > .5 else None)(r.uniform(-5, 6.5), r.uniform(-4.6, 9))
    sc.scatter(r, rk, 160, lambda r: (lambda p: p if p and p[1] < 2 else None)(dry(r)), h, (.03, .11), .02, .3)
    sc.scatter(r, fern, 300, dry, h, (.45, 1.1), .02, .2)
    sc.scatter(r, grass, 900, lambda r: (lambda p: p if p and p[1] < 3.5 else None)(dry(r)), h, (.6, 1.2))
    sc.scatter(r, sc.firs()[2], 40, lambda r: (lambda x, y: (x, y) if keep(x, y, h(x, y) + .3) else None)(r.uniform(-8, 11), r.uniform(1.5, 16)), h, (.2, .5), .05)
    log, = sc.load("dead_tree_trunk_02", ["dead_tree_trunk_02_LOD2"])
    sc.tint(log, (.85, .85, .80), .8, .7)
    sc.put(log, (-1.9, 5.4, h(-1.9, 5.4) + .30), (0, .10, .5), .95)
    sc.sway(ctx)
    st.light("AREA", (4.8, -4.4, 5.2), (1.5, 2, .8), 260, (.62, .80, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.4), (.25, 1.7, 2.00), ctx.move, ctx.amount, F, 29, (1.7, 2.0, 1.4), 6)
    sc.finish("gold", .8)


ALL = (kettle_split, kettle_hole, kettle_under, kettle_lake, kettle_meter)
WOOD = ((1, .90, .74), (.62, .78, 1), 1.0)
SETS = {
    "kettle_split": dict(hero=(1.4, 3.2, 2.4), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.2, 3.2, 3.0), outfit="none", act="point", cam=((-.5, -8.0, 3.5), (.30, 1.7, 2.45), 28), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=WOOD),
    "kettle_hole": dict(hero=(1.5, 1.6, .0), at=(-1.20, -1.95, None), scale=.80, yaw=28, look=(1.5, 1.6, .2), outfit="none", act="lean_in", cam=((-.5, -6.6, 5.6), (.40, 1.4, .45), 26), calm=.35, front=dict(at=(-.95, -2.4, None), yaw=0), light=WOOD),
    "kettle_under": dict(hero=(1.5, 3.0, 2.0), at=(-1.15, -2.4, 0), scale=.80, yaw=28, look=(1.5, 3.0, 2.6), outfit="none", act="amazed", cam=((-.5, -8.0, 2.3), (.25, 1.7, 2.45), 28), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=((.66, .94, .94), (.38, .74, 1), .9)),
    "kettle_lake": dict(hero=(1.6, 7.0, 1.6), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.6, 7.0, 2.0), outfit="none", act="point", cam=((-.5, -8.0, 2.4), (.25, 1.7, 2.35), 28), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=((1, .76, .58), (.44, .62, 1), .95)),
    "kettle_meter": dict(hero=(1.8, 1.8, 1.4), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.8, 1.8, 1.8), outfit="none", act="lean_in", cam=((-.5, -8.0, 2.4), (.25, 1.7, 2.00), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=WOOD),
}
