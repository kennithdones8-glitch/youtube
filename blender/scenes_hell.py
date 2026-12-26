"""The Darvaza gas crater in Turkmenistan: the burning pit, the drilling rig that fell in, a walk on its floor, the satellite photos, and the fire going out."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_ghost as gs
import scenes_sky as sky
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau


def _get(name, *a, **k):
    return bpy.data.materials.get(name) or st.surface(name, *a, **k)


def _firemat(ctx):
    """Real-looking fire: ragged holes and torn tips that climb, deep red at the edges, orange body, yellow only in the thick heart, a hint of blue at the root."""
    m = bpy.data.materials.get("gasflame")
    if m:
        return m
    m, n, b = st.material("gasflame")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    z = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    own = n.math("MULTIPLY", n.add("ShaderNodeObjectInfo").outputs["Random"], 40)
    rise = n.add("ShaderNodeValue")
    for f in (0, ctx.frames + 4):
        rise.outputs[0].default_value = -1.5 * f / ctx.fps
        rise.outputs[0].keyframe_insert("default_value", frame=f)
    for k in m.node_tree.animation_data.action.fcurves:
        for q in k.keyframe_points:
            q.interpolation = "LINEAR"
    off = n.add("ShaderNodeCombineXYZ", {0: own, 1: own, 2: rise.outputs[0]}).outputs[0]
    at = n.add("ShaderNodeVectorMath", {0: co, 1: off}).outputs[0]
    lick = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": at, "Scale": (5.5, 5.5, 1.5)}).outputs[0], "Scale": 1.5, "Detail": 5, "Roughness": .58, "Distortion": .7}).outputs[0]
    fc = n.math("SUBTRACT", 1, n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"])
    heat = n.math("SUBTRACT", n.math("ADD", n.math("MULTIPLY", n.math("POWER", fc, 1.3), .95), n.math("MULTIPLY", n.math("SUBTRACT", lick, .5), 2.3)), n.math("MULTIPLY", n.math("POWER", n.math("MAXIMUM", z, 0), 1.4), .80))
    col = n.ramp(heat, [(.05, (.62, .035, .004)), (.30, (1.0, .15, .012)), (.60, (1.0, .32, .035)), (.95, (1.0, .56, .14))])
    root = n.add("ShaderNodeMapRange", {"Value": z, "From Min": .10, "From Max": .0}).outputs[0]
    col = n.add("ShaderNodeMix", {0: n.math("MULTIPLY", root, .5), 6: col, 7: (.10, .20, 1.0, 1)}, data_type="RGBA").outputs[2]
    al = n.add("ShaderNodeMapRange", {"Value": heat, "From Min": .06, "From Max": .55}, interpolation_type="SMOOTHSTEP").outputs[0]
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MULTIPLY", al, .80), 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: n.add("ShaderNodeEmission", {"Color": col, "Strength": n.math("ADD", .9, n.math("MULTIPLY", n.math("MAXIMUM", heat, 0), 2.0))}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def _fires(ctx, spots, seed=1):
    """Many small gas fires. spots: (x, y, z, size). Each is a clutch of tongues that lick and lean on their own."""
    m, r = _firemat(ctx), random.Random(seed)
    kinds = []
    for i in range(6):
        w = r.uniform(.17, .26)
        v, f, n, k = [], [], 16, 14
        lean, wob = r.uniform(-.16, .16), r.uniform(0, 6)
        for j in range(n + 1):
            u = j / n
            R = w * 1.85 * (u + .10) ** .42 * (1 - u) ** .95 + .002
            cx, cy = lean * u * u + .05 * math.sin(u * 6 + wob), .05 * math.sin(u * 5 + wob * 2)
            for q in range(k):
                a = TAU * q / k
                v.append((cx + R * math.cos(a), cy + R * math.sin(a), u))
        f = [(j * k + q, j * k + (q + 1) % k, (j + 1) * k + (q + 1) % k, (j + 1) * k + q) for j in range(n) for q in range(k)]
        o = st.mesh_obj("gastongue", v, f, m)
        o.visible_shadow = False
        kinds.append(dr.hide(o))
    for i, (x, y, z, s) in enumerate(spots):
        for q in range(3 if s > .5 else 2):
            k, a = s * (1.0 if q == 0 else r.uniform(.45, .75)), r.uniform(0, TAU)
            d = 0 if q == 0 else .20 * s
            o = dr.copy(kinds[(i + q) % 6], (x + d * math.cos(a), y + d * math.sin(a), z - .02), (0, 0, a), k)
            o.visible_shadow = False
            p1, p2 = r.uniform(0, 9), r.uniform(0, 9)
            for f in range(0, ctx.frames + 3, 3):
                t = f / ctx.fps
                w = .5 * math.sin(t * 7.5 + p1) + .32 * math.sin(t * 12.3 + p2)
                o.scale = (k * (1 - .10 * w), k * (1 - .10 * w), k * (1 + .26 * w))
                o.rotation_euler = (.12 * math.sin(t * 5.1 + p1), .14 * math.sin(t * 4.3 + p2), a)
                o.keyframe_insert("scale", frame=f)
                o.keyframe_insert("rotation_euler", frame=f)


def _glowlamp(ctx, loc, power, size=3.0, seed=0, col=(1, .42, .12), amp=.06):
    q = st.light("POINT", loc, (0, 0, 0), power, col, size)
    q.visible_camera = q.visible_glossy = False
    for f in range(0, ctx.frames + 3, 3):
        t = f / ctx.fps
        q.data.energy = power * (1 + amp * math.sin(t * 6.1 + seed) + amp * .6 * math.sin(t * 9.7 + seed * 2))
        q.data.keyframe_insert("energy", frame=f)
    return q


CX, CY, PR, PD = 1.9, 15.0, 10.6, 3.9                      # the pit: centre, radius, depth


def _pit(name, burnt=1.0, seed=6):
    """Desert with a great round hole in it, layered and scorched inside. Returns its height function."""
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .9, "Detail": 12, "Roughness": .68}).outputs[0]
    z = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    layer = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (.12, .12, 2.6)}).outputs[0], "Scale": 1.0, "Detail": 8, "Roughness": .6}).outputs[0]
    sand = n.ramp(a, [(.32, (.215, .145, .080)), (.52, (.395, .290, .175)), (.68, (.560, .440, .290))])
    wall = n.ramp(n.math("ADD", n.math("MULTIPLY", layer, .7), n.math("MULTIPLY", a, .3)), [(.36, (.075, .040, .022)), (.50, (.235, .130, .070)), (.64, (.400, .265, .155))])
    char = n.ramp(a, [(.35, (.012, .009, .008)), (.65, (.090, .058, .040))])
    inwall = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", z, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), .5)), "From Min": -.18, "From Max": -.50}).outputs[0]
    deep = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": n.math("ADD", z, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), 3.0)), "From Min": -.9, "From Max": -2.7}).outputs[0], burnt)
    c = n.add("ShaderNodeMix", {0: inwall, 6: sand, 7: wall}, data_type="RGBA").outputs[2]
    n.link(n.add("ShaderNodeMix", {0: deep, 6: c, 7: char}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .94
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", a, n.math("MULTIPLY", layer, .5)), "Strength": .8, "Distance": .22}).outputs[0], b.inputs["Normal"])

    def h(x, y):
        an = math.atan2(y - CY, x - CX)
        R = PR * (1 + .045 * math.sin(an * 3 + 1) + .03 * math.sin(an * 7) + .05 * st.fbm(math.cos(an) * 3, math.sin(an) * 3, .8, 5, seed))
        d = math.hypot(x - CX, y - CY)
        k = st.smooth((R - d) / 1.5)
        floor = PD - 1.2 * st.smooth((d / R - .45) / .5) - .5 * st.fbm(x, y, 1.6, 6, seed + 1)
        flat = 1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.4) / 1.3) ** 2)
        return -k * floor + (1 - k) * (.10 * st.fbm(x, y, 2.2, 6, seed + 2) * flat + max(0, d - 26) * .012 + .16 * math.exp(-((d - R - .5) / .8) ** 2))
    st.terrain("pitground", 84, 520, h, m, (1, 30))
    r = random.Random(seed)
    for i in range(150):
        q = r.uniform(.04, .22)
        x, y = r.uniform(-8, 11), r.uniform(-3, 9)
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 > 1 and math.hypot(x - CX, y - CY) > PR + .4:
            st.rock("stone", (q, q * .8, q * .6), m, i % 7, 3, .35).location = (x, y, h(x, y))
    scrub = [dr.tuft("scrub%d" % i, _get("scrubdry", (.085, .078, .040), (.250, .225, .125), (.75, .92), 3, .3), 60, .32 + .08 * i, .22, i) for i in range(3)]
    for i in range(110):
        x, y = r.uniform(-11, 14), r.uniform(-3, 46)
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 > 1 and math.hypot(x - CX, y - CY) > PR + .8:
            dr.copy(scrub[i % 3], (x, y, h(x, y) - .02), (0, 0, r.uniform(0, 6)), r.uniform(.7, 1.5))
    return h


def _yurt(loc, k=1.0, yaw=0.0, lit=True):
    e = st.empty("yurt", loc)
    e.scale, e.rotation_euler = (k,) * 3, (0, 0, yaw)
    felt, band, wood = _get("felt", (.30, .27, .22), (.54, .50, .42), (.9, 1), 3, .7, 24), _get("yurtband", (.20, .030, .024), (.40, .075, .055), (.8, .95), 9, .4), gs._wood("yurtdoor", (.110, .045, .020), (.280, .130, .065))
    st.lathe("wall", [(1.5, 0), (1.52, 1.25), (1.46, 1.32), (.9, 1.85), (.32, 2.12), (.30, 2.2), (0, 2.22)], felt, 56, e)
    st.lathe("band", [(1.525, .92), (1.54, .92), (1.54, 1.12), (1.525, 1.12)], band, 56, e)
    st.box("door", (.72, .10, 1.15), (0, -1.50, .58), wood, .02, parent=e)
    if lit:
        q = st.light("POINT", (0, -2.0, .9), (0, 0, 0), 12, (1, .62, .28), .15)
        q.parent = e
        q.visible_camera = q.visible_glossy = False
        dr.ball("doorlamp", .07, st.glow("tentlamp", (1, .72, .36), 10), (.55, -1.58, 1.25), e, 1.2, 14)
    return e


def fire_pit(ctx):
    """The Door to Hell at night: a round pit wide enough for a football field across, alive with hundreds of small gas fires, yurts and tiny visitors on its rim."""
    F, r = ctx.frames, random.Random(1971)
    st.world_stars(1.4, (.010, .012, .030))
    h = _pit("pitfire")
    spots = []
    while len(spots) < 330:
        a, d = r.uniform(0, TAU), PR * r.random() ** .55 * .97
        x, y = CX + d * math.cos(a), CY + d * math.sin(a)
        z = h(x, y)
        if z < -.7 and y > CY - 6:
            spots.append((x, y, z, r.choice((.45, .6, .8, 1.0, 1.3, 1.8)) * r.uniform(.8, 1.2)))
    _fires(ctx, spots, 3)
    for i in range(7):
        a = TAU * i / 7
        _glowlamp(ctx, (CX + 5.2 * math.cos(a), CY + 5.2 * math.sin(a), -1.6), 520, 2.2, i)
    _glowlamp(ctx, (CX, CY - 3, 1.0), 520, 4.0, 9, amp=.04)
    M = sun._folk()
    for i, (x, y, a) in enumerate(((-7.4, 25.6, 1), (-6.8, 26.4, 1), (4.0, 29.4, 0), (4.8, 29.3, 0), (5.5, 29.2, 0), (11.6, 24.6, -1), (-9.2, 20.5, 1.6))):
        g, _ = sun._man((x, y, h(x, y)), a * .5, _get("tourist%d" % (i % 3), *(((.06, .08, .14), (.15, .20, .32)), ((.20, .05, .03), (.42, .12, .08)), ((.10, .10, .09), (.26, .25, .23)))[i % 3], (.85, .97), 4, .5, 26), M["pants"], M["skin"], M["beard"], 1.0, ((.3, .4), (1.6, .3)) if i % 2 else ((.3, .4), (.3, .4)))
    for x, y, k, a in ((-9.5, 33, 1.2, .5), (-13, 36, 1.2, .6), (12.5, 35, 1.2, -.5)):
        _yurt((x, y, h(x, y)), k, a)
    st.motes(70, ((-7, 11), (8, 26), (-3, 7)), .022, st.glow("pitember", (1, .42, .10), 8), F, (.35, 0, .9), 5)
    st.light("AREA", (-3.8, -5.0, 4.8), (.2, -.8, .8), 200, (1, .74, .50), 2.6).visible_glossy = False
    st.light("AREA", (5.0, -3.0, 5.6), (1, 1, .4), 270, (.40, .55, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 4.3), (.25, 1.7, 2.00), ctx.move, ctx.amount, F, 28, (1.5, 14, 0), 7)
    st.grade(bloom=.75, threshold=.9, exposure=.14)


def fire_fading(ctx):
    """The same pit today, at dawn: scorched black, with only a few small flames left, and new gas wells drilled around it."""
    F, r = ctx.frames, random.Random(2025)
    sky._daysky((.060, .110, .280), (1.0, .60, .40), .80, .40)
    h = _pit("pitcold", 1.35)
    spots = []
    while len(spots) < 13:
        a, d = r.uniform(.3, 2.9), PR * r.uniform(.35, .85)
        x, y = CX + d * math.cos(a), CY + d * math.sin(a)
        if h(x, y) < -1.2:
            spots.append((x, y, h(x, y), r.uniform(.6, 1.2)))
    _fires(ctx, spots, 5)
    for x, y, z, s in spots[:5]:
        _glowlamp(ctx, (x, y - .4, z + .7), 40, .4, x)
    steel, red, yellow = _get("wellsteel", (.12, .125, .13), (.30, .31, .33), (.35, .6), 5, .3, metallic=.5), _get("wellred", (.24, .020, .016), (.46, .050, .040), (.4, .6), 4, .3), _get("wellyellow", (.40, .25, .020), (.68, .46, .060), (.4, .6), 4, .3)
    for i, (x, y, k) in enumerate(((4.6, 3.6, 1.0), (-8.6, 9.5, 1.1), (15.5, 13.5, 1.2), (-9.8, 27, 1.3), (13.5, 29.5, 1.3))):    # wellheads: stacked valves with red hand wheels
        e = st.empty("wellhead", (x, y, h(x, y)))
        e.scale, e.rotation_euler = (k,) * 3, (0, 0, i * .7 - .3)
        st.box("pad", (1.5, 1.5, .14), (0, 0, .07), dr.blocks("wellpad", (.200, .195, .185), (.380, .370, .350), (.1, .1, .1), (.5, .5, .5), 1.0, .3, (.8, .95)), .02, parent=e)
        st.lathe("stack", [(0, 0), (.26, .14), (.26, .22), (.14, .24), (.14, .50), (.23, .52), (.23, .62), (.12, .64), (.12, .95), (.21, .97), (.21, 1.06), (.11, 1.08), (.11, 1.45), (.18, 1.47), (.18, 1.56), (0, 1.60)], yellow, 32, e)
        for s in (-1, 1):
            st.tube("arm", [(0, 0, 1.0 + .001 * s), (s * .35, 0, 1.0), (s * .72, 0, 1.0)], .075, yellow, e)
            q = st.lathe("wheel", [(.15, -.018), (.18, 0), (.15, .018), (.13, 0), (.15, -.018)], red, 26, e)
            q.location, q.rotation_euler = (s * .40, -.24, 1.0), (math.pi / 2, 0, 0)
            st.tube("stem", [(s * .40, 0, 1.0), (s * .40, -.12, 1.0), (s * .40, -.24, 1.0)], .02, steel, e)
            for a in range(3):
                st.tube("spoke", [(s * .40, -.24, 1.0), (s * .40 + .07 * math.cos(a * 2.1), -.24, 1.0 + .07 * math.sin(a * 2.1)), (s * .40 + .14 * math.cos(a * 2.1), -.24, 1.0 + .14 * math.sin(a * 2.1))], .011, red, e)
        st.tube("pipe", [(.72, 0, 1.0), (.95, 0, .9), (1.05, 0, .35), (1.4, .1, .20), (4.0, .8, .20)], .075, steel, e)
    # a modern drilling mast on the skyline
    e = st.empty("mast", (8.2, 43, h(8.2, 43)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            st.tube("mastleg", [(sx * 1.3, sy * 1.3, 0), (sx * .85, sy * .85, 6), (sx * .45, sy * .45, 13)], .10, red, e)
    for j in range(9):
        z, w = j * 1.45, 1.3 - .85 * j * 1.45 / 13
        w2 = 1.3 - .85 * (j + 1) * 1.45 / 13
        for s in (-1, 1):
            st.tube("brace", [(-w, s * w, z), (0, s * (w + w2) / 2, z + .72), (w2, s * w2, z + 1.45)], .05, red, e)
            st.tube("brace", [(-w, s * w, z), (0, s * w, z), (w, s * w, z)], .05, red, e)
    st.box("crown", (1.3, 1.3, .3), (0, 0, 13.1), yellow, .03, parent=e)
    M = sun._folk()
    g, _ = sun._man((3.3, 4.3, h(3.3, 4.3)), .4, _get("oilorange", (.36, .10, .012), (.64, .22, .040), (.8, .95), 4, .4), _get("oilorange", (.36, .10, .012), (.64, .22, .040), (.8, .95), 4, .4), M["skin"], _get("hardhat", (.50, .50, .48), (.74, .74, .71), (.2, .35), 3, .05), 1.10, ((1.1, .6), (.3, .5)))
    dr.swing(g, ctx, .05, 1.0, 0, 2, base=.4)
    st.light("SUN", (-5.6, -2.6, 3.0), (0, 3, 1), 2.7, (1, .74, .50), .03)
    st.light("AREA", (-3.8, -4.8, 4.8), (.8, 1.0, .8), 260, (1, .84, .64), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -3.6, 5.4), (1, 1.5, .6), 300, (.56, .72, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 4.3), (.25, 1.7, 2.00), ctx.move, ctx.amount, F, 28, (1.5, 12, 0), 7)
    st.grade((.92, .70, .54), 40, 190, .16, .5, 1.0, .02)


def rig_collapse(ctx):
    """The story everyone tells: the Karakum desert, 1971, and a Soviet drilling rig tipping into the ground as the earth opens under it."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(71)
    sky._daysky((.050, .170, .460), (.96, .84, .64), .95, .25)
    HX, HY, HR = 2.1, 10.5, 4.7
    sand = st.surface("karakum", (.240, .160, .088), (.520, .390, .240), (.85, .97), 1.1, .8, 14)

    def h(x, y):
        a = math.atan2(y - HY, x - HX)
        R = HR * (1 + .10 * st.fbm(math.cos(a) * 3, math.sin(a) * 3, .7, 5, 3) * 2)
        k = st.smooth((R - math.hypot(x - HX, y - HY)) / .9)
        flat = 1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.4) / 1.3) ** 2)
        dune = max(0, y - 24) * .05 + 1.6 * st.smooth((y - 26) / 14) * (1 - abs(math.sin(x * .13 + y * .06 + .8 * st.fbm(x, y, 14, 3, 5))))
        return -5.5 * k + (1 - k) * (.09 * st.fbm(x, y, 1.8, 6, 5) * flat + dune)
    st.terrain("desert", 90, 520, h, sand, (0, 34))
    # cracks running out from the hole
    dark = _get("crackdark", (.020, .012, .008), (.050, .030, .020), (.9, 1))
    for i in range(11):
        a = -math.pi / 2 + (i - 5) * .30
        p = [(HX + (HR + d) * math.cos(a + .10 * math.sin(d * 2 + i)), HY + (HR + d) * math.sin(a + .10 * math.sin(d * 2 + i))) for d in [q * .30 - .3 for q in range(int(6 + 5 * r.random()))]]
        v = []
        for j, (x, y) in enumerate(p):
            w = .10 * (1 - j / len(p)) + .006
            v += [(x - w, y, h(x, y) + .012), (x + w, y, h(x, y) + .012)]
        st.mesh_obj("crack", v, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(len(p) - 1)], dark, False)
    # the derrick
    steel, red = _get("rigsteel", (.10, .105, .11), (.26, .27, .28), (.4, .7), 5, .4, metallic=.4), _get("wellred", (.24, .020, .016), (.46, .050, .040), (.4, .6), 4, .3)
    D = st.empty("derrick", (HX + .3, HY + .6, 0))
    H_, W0, W1 = 10.5, 1.55, .42
    wid = lambda z: W0 + (W1 - W0) * z / H_
    for sx in (-1, 1):
        for sy in (-1, 1):
            st.tube("leg", [(sx * wid(z), sy * wid(z), z) for z in (0, H_ / 2, H_)], .085, steel, D)
    lv = [H_ * (1 - (1 - j / 9) ** 1.0) for j in range(10)]
    for a, b in zip(lv, lv[1:]):
        p, q = wid(a), wid(b)
        for s in (-1, 1):
            for (x0, y0), (x1, y1) in (((-p, s * p), (q, s * q)), ((p, s * p), (-q, s * q)), ((s * p, -p), (s * q, q)), ((s * p, p), (s * q, -q))):
                st.tube("cross", [(x0, y0, a), ((x0 + x1) / 2, (y0 + y1) / 2, (a + b) / 2), (x1, y1, b)], .034, steel, D)
            st.tube("girt", [(-q, s * q, b), (0, s * q, b), (q, s * q, b)], .042, steel, D)
            st.tube("girt", [(s * q, -q, b), (s * q, 0, b), (s * q, q, b)], .042, steel, D)
    st.box("crown", (1.15, 1.15, .22), (0, 0, H_ + .08), red, .03, parent=D)
    st.box("rigfloor", (4.0, 4.0, .24), (0, 0, .55), steel, .03, parent=D)
    st.box("doghouse", (1.3, 1.5, 1.3), (1.4, 1.0, 1.30), red, .04, parent=D)
    st.tube("drillstring", [(0, 0, -5), (0, 0, 2), (0, 0, H_ - .6)], .06, steel, D)
    st.box("block", (.42, .42, .75), (0, 0, 6.2), _get("wellyellow", (.40, .25, .020), (.68, .46, .060), (.4, .6), 4, .3), .06, parent=D)
    star = [(math.sin(TAU * i / 10) * (.30 if i % 2 == 0 else .13), 0, math.cos(TAU * i / 10) * (.30 if i % 2 == 0 else .13)) for i in range(10)]
    st.mesh_obj("star", [(0, 0, 0)] + star, [(0, 1 + i, 1 + (i + 1) % 10) for i in range(10)], red, False, D).location = (0, -W1 - .14, H_ + .55)
    for f in range(0, F + 3, 3):
        u = st.smooth(f / fps / 5.5)
        D.location = (HX + .3 - .2 * u, HY + .6 - .2 * u, -1.1 - 2.6 * u)
        D.rotation_euler = (.05 + .10 * u + .006 * math.sin(f * .9), -.14 - .28 * u, .3)
        D.keyframe_insert("location", frame=f)
        D.keyframe_insert("rotation_euler", frame=f)
    # crates, barrels and pipes sliding in
    drum = [_get("drumblue", (.020, .065, .130), (.060, .150, .270), (.4, .65), 4, .4), red]
    for i in range(9):
        a0 = r.uniform(-2.6, -.5)
        q = st.empty("barrel", (0, 0, 0))
        st.lathe("drum", [(0, -.42), (.28, -.42), (.29, -.38), (.28, -.15), (.295, -.13), (.28, -.11), (.28, .13), (.295, .15), (.28, .17), (.29, .40), (.28, .42), (0, .42)], drum[i % 2], 30, q)
        for f in range(0, F + 3, 3):
            t = f / fps
            u = max(0, t - .25 * i - .3)
            d = HR + 1.5 - .5 * i % 1.2 - .55 * u * u if i < 5 else HR + 1.6 + .5 * (i - 5)
            d = max(d, .8)
            x, y = HX + d * math.cos(a0), HY + d * math.sin(a0)
            q.location = (x, y, max(-6, h(x, y) + .30))
            q.rotation_euler = (math.pi / 2, u * 2.0 if i < 5 else 0, a0)
            q.keyframe_insert("location", frame=f)
            q.keyframe_insert("rotation_euler", frame=f)
    # dust
    m, n, b = st.material("holedust")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 2.0, "Detail": 9, "Roughness": .68}).outputs[0]
    fc = n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    al = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": a, "From Min": .36, "From Max": .68}).outputs[0], n.math("SUBTRACT", 1, n.math("POWER", fc, 1.1)))
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MULTIPLY", al, .55), 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: n.add("ShaderNodeBsdfDiffuse", {"Color": (.60, .46, .30, 1)}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    puff = dr.hide(dr.ball("dustcloud", 1, m, (0, 0, 0), None, .85, 26))
    for i in range(46):
        an, ph = r.uniform(0, TAU), r.random()
        s = r.uniform(.7, 1.6)
        o = dr.copy(puff, (0, 0, 0), (r.uniform(0, 6), r.uniform(0, 6), 0), s)
        o.visible_shadow = False
        for f in range(0, F + 6, 6):
            u = (f / fps * .16 + ph) % 1
            d = HR * (.55 + .75 * u)
            k = s * (.5 + 1.2 * u) * st.smooth(u / .15) * st.smooth((1 - u) / .35) + .001
            o.location = (HX + d * math.cos(an) + .8 * u, HY + d * math.sin(an), -1.6 + 3.4 * u)
            o.scale = (k,) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    # the crew, running clear
    M = sun._folk()
    blue, hat = _get("overall", (.030, .050, .095), (.095, .140, .230), (.85, .97), 4, .5, 26), _get("hardhat", (.50, .50, .48), (.74, .74, .71), (.2, .35), 3, .05)
    for i, (x, y, a, dx, dy) in enumerate(((3.6, 3.7, .35, .35, -.75), (4.9, 4.4, .75, .75, -.55), (-1.5, 5.4, -.75, -.60, -.35), (1.4, 4.3, -.15, -.15, -.70))):
        g, hh = sun._man((x, y, h(x, y)), a, blue, blue, M["skin"], hat, 1.08, ((1.4, 1.1), (-.8, 1.1)) if i % 2 else ((-.8, 1.1), (1.4, 1.1)))
        for f in range(0, F + 2, 2):
            t = f / fps
            s = math.sin(t * 7 + i)
            px, py = x + dx * .38 * t, y + dy * .38 * t
            g.location, g.rotation_euler = (px, py, h(px, py) + .05 * abs(s)), (.20, .05 * s, a)
            g.keyframe_insert("location", frame=f)
            g.keyframe_insert("rotation_euler", frame=f)
    for x, y, w in ((-6.8, 17, 3.4), (-7.6, 21, 3.4)):       # crew cabins
        st.box("cabin", (w, 2.2, 1.7), (x, y, 1.15), _get("cabinpaint", (.150, .210, .190), (.330, .420, .380), (.6, .85), 3, .4), .06, (0, 0, .3))
        st.box("cabinroof", (w + .3, 2.5, .12), (x, y, 2.05), steel, .03, (0, 0, .3))
    st.light("SUN", (-5.0, -4.0, 5.2), (0, 3, 0), 3.4, (1, .88, .68), .02)
    st.light("AREA", (4.4, -4.8, 4.8), (1, .8, 1), 280, (.68, .82, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 4.0), (.25, 1.7, 2.35), ctx.move, ctx.amount, F, 29, (2, 9, 2), 6)
    st.grade((.94, .82, .64), 34, 170, .20, .45, 1.0, -.02)


def crater_floor(ctx):
    """On the floor of the burning crater: the first man ever to stand there, in a silver heat suit on ropes, scooping up soil among the fires."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2013)
    st.world_stars(1.0, (.010, .010, .022))
    m, n, b = st.material("hellrock")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .8, "Detail": 12, "Roughness": .68}).outputs[0]
    layer = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (.12, .12, 1.7)}).outputs[0], "Scale": 1.0, "Detail": 9, "Roughness": .62}).outputs[0]
    n.link(n.ramp(n.math("ADD", n.math("MULTIPLY", layer, .6), n.math("MULTIPLY", a, .4)), [(.34, (.040, .022, .014)), (.50, (.190, .105, .062)), (.66, (.420, .270, .165))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .93
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", layer, a), "Strength": .9, "Distance": .25}).outputs[0], b.inputs["Normal"])
    KX, KY, KR = .8, 4.0, 13.5

    def h(x, y):
        d = math.hypot(x - KX, y - KY)
        an = math.atan2(y - KY, x - KX)
        w = st.smooth((d - KR * (1 + .07 * math.sin(an * 5) + .10 * st.fbm(math.cos(an) * 4, math.sin(an) * 4, .8, 5, 4))) / 2.8)
        flat = 1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.4) / 1.3) ** 2)
        return .16 * st.fbm(x, y, 1.5, 7, 6) * flat + max(0, d - 8) * .14 + 8.2 * w + .5 * w * st.fbm(x, y, 2.0, 6, 8)
    st.terrain("floor", 52, 520, h, m, (KX, KY + 3))
    for i in range(210):
        q = r.choice((.06, .10, .16, .28, .55)) * r.uniform(.8, 1.3)
        x, y = r.uniform(-9, 11), r.uniform(-4, 15)
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 < 1.1 or (x - 1.7) ** 2 + (y - 2.2) ** 2 < .9:
            continue
        st.rock("rubble", (q, q * .8, q * .65), m, i % 9, 3, .35).location = (x, y, h(x, y))
    spots = []
    while len(spots) < 95:
        x, y = r.uniform(-8.5, 10.5), r.uniform(1.0, 16)
        if (x - 1.7) ** 2 + (y - 2.2) ** 2 < 1.7 or (y < 4 and -.6 < x < 3.6) or h(x, y) > 5:
            continue
        spots.append((x, y, h(x, y), r.choice((.4, .55, .75, 1.0, 1.5)) * r.uniform(.8, 1.2)))
    _fires(ctx, spots, 8)
    for i, (x, y) in enumerate(((-5.5, 6), (-2.5, 11), (2.5, 12), (6.5, 8), (5.6, 3.6), (-4.0, 2.2))):
        _glowlamp(ctx, (x, y, 1.3), 260, 1.2, i)
    q = st.light("AREA", (.2, -1.6, 3.6), (1.7, 2.2, 1.4), 170, (1, .90, .78), 1.4)
    q.visible_glossy = True
    q.visible_camera = False
    # the explorer
    silver, black, visor = _get("aluminised", (.52, .52, .53), (.86, .86, .87), (.16, .32), 5, 1.1, 9, metallic=.92), _get("lorryblack", (.008, .008, .009), (.026, .026, .028), (.5, .8), 5, .3), _get("goldvisor", (.36, .20, .04), (.66, .42, .12), (.04, .09), 2, 0, metallic=1)
    g, hh = sun._man((1.7, 2.2, h(1.7, 2.2)), .42, silver, silver, silver, silver, 1.24, ((1.0, .7), (.7, .5)))
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o, do_unlink=True)
    st.lathe("hood", [(0, 2.02), (.13, 2.0), (.205, 1.90), (.215, 1.70), (.20, 1.52), (.27, 1.42), (.26, 1.36), (0, 1.36)], silver, 40, g)
    st.box("visor", (.30, .05, .20), (0, -.205, 1.76), visor, .04, parent=g)
    for s in (-1, 1):
        q = st.lathe("tank", [(0, .30), (.06, .28), (.085, .22), (.085, -.26), (0, -.28)], _get("wellyellow", (.40, .25, .020), (.68, .46, .060), (.4, .6), 4, .3), 24, g)
        q.location = (s * .10, .27, 1.22)
        st.tube("harness", [(s * .15, -.20, .98), (s * .16, -.19, 1.25), (s * .13, .02, 1.46)], .020, black, g)
    st.lathe("belt", [(.262, .96), (.272, .96), (.272, 1.02), (.262, 1.02)], black, 34, g).scale = (1.02, .88, 1)
    sc = st.empty("scoop", (0, -.02, -.44), hh[0])
    st.tube("scoophandle", [(0, 0, .04), (0, 0, -.12), (0, 0, -.28)], .018, black, sc)
    st.box("scoopblade", (.13, .03, .20), (0, 0, -.38), _get("wellsteel", (.12, .125, .13), (.30, .31, .33), (.35, .6), 5, .3, metallic=.5), .01, parent=sc)
    jar = st.empty("samplejar", (0, -.02, -.44), hh[1])
    st.lathe("jarglass", [(0, -.14), (.07, -.14), (.07, .04), (.055, .06), (.055, .08)], dr.glass("labglass", (.88, .97, .95), .9), 26, jar)
    st.lathe("jarsoil", [(0, -.13), (.062, -.13), (.062, -.03), (0, -.02)], m, 24, jar)
    for f in range(0, F + 3, 3):
        t = f / fps
        g.rotation_euler = (.12 + .06 * math.sin(t * 1.2), .02 * math.sin(t * .9), .42 + .05 * math.sin(t * .7))
        g.keyframe_insert("rotation_euler", frame=f)
        hh[0].parent.rotation_euler = (-1.0 + .22 * math.sin(t * 1.9), .1, 0)
        hh[0].parent.keyframe_insert("rotation_euler", frame=f)
    rope = _get("safetyrope", (.36, .05, .02), (.62, .14, .06), (.7, .9), 12, .4)
    for s, x1, y1 in ((-1, -8.5, 13.5), (1, 10.5, 14.5)):    # ropes from both rims
        p, q = Vector((1.7 + s * .22, 2.35, h(1.7, 2.2) + 1.25)), Vector((x1, y1, 9.2))
        st.tube("lifeline", [tuple(p.lerp(q, u) - Vector((0, 0, 1.3 * 4 * u * (1 - u)))) for u in [i / 10 for i in range(11)]], .026, rope)
    st.motes(60, ((-6, 8), (0, 12), (.2, 6)), .018, st.glow("pitember", (1, .42, .10), 8), F, (.2, 0, 1.0), 5)
    st.light("AREA", (-3.8, -4.8, 4.6), (.4, .2, .8), 230, (1, .74, .48), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -3.0, 5.4), (1.4, 1.5, .8), 230, (.46, .58, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 29, (1.6, 2.2, 1.6), 6)
    st.grade((.10, .035, .015), 16, 70, .18, .7, .95, .14)


def photo_clue(ctx):
    """A dim archive: three satellite photos of the same desert on a light table. 1972, a dark hole. 1987, still dark. 1988, a bright spark."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1988)
    st.world_color((.020, .022, .030), .35)
    floor, wall, steel, dark = gs._planks("mapfloor", (.060, .034, .020), (.190, .120, .074), .24), st.surface("archwall", (.040, .036, .032), (.110, .098, .086), (.8, .95), 1.4, .3), _get("wellsteel", (.12, .125, .13), (.30, .31, .33), (.35, .6), 5, .3, metallic=.5), _get("aperture", (.004, .004, .005), (.012, .012, .014), (.7, .9))
    st.box("floor", (16, 16, .1), (0, 3, -.05), floor, 0)
    st.box("wall", (16, .2, 9), (0, 8.0, 4.5), wall, 0)
    TX, TY, TZ = 1.05, 1.9, 1.02
    tilt = st.empty("lighttable", (TX, TY - .2, TZ))
    tilt.rotation_euler = (.72, 0, 0)
    W, D = 4.9, 2.5
    st.box("tablebody", (W + .3, D + .3, .22), (0, D / 2, -.14), steel, .04, parent=tilt)
    st.box("lightbox", (W, D, .02), (0, D / 2, -.015), st.glow("lightbox", (.86, .93, 1), .85), 0, parent=tilt)
    for x in (-W / 2 + .2, W / 2 - .2):
        for y, z in ((TY + .05, .95), (TY + 1.5, 2.4)):
            st.box("leg", (.12, .12, z), (TX + x, y, z / 2), steel, .01)
    ink, paper = _get("formink", (.016, .018, .040), (.045, .050, .095), (.7, .9)), _get("armyform", (.58, .54, .43), (.80, .76, .64), (.85, .97), 3, .1)
    # one desert, seen three times: the same material, printed on each photo
    for i, (label, x) in enumerate((("1972", -1.56), ("1987", 0), ("1988", 1.56))):
        e = st.empty("print", (x, D / 2 + .10, .012), tilt)
        e.rotation_euler = (0, 0, (.03, -.02, .025)[i])
        st.box("border", (1.44, 1.86, .010), (0, 0, 0), _get("photopaper", (.40, .38, .33), (.56, .54, .48), (.4, .6)), .004, parent=e)
        mm, n, b = st.material("satphoto%d" % i)
        co = n.add("ShaderNodeTexCoord").outputs["Object"]
        a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, 2.6, 1), "Rotation": (0, 0, .5)}).outputs[0], "Scale": 3.2, "Detail": 12, "Roughness": .66, "Distortion": .8}).outputs[0]
        c = n.ramp(a, [(.34, ((.17, .115, .065), (.15, .105, .065), (.16, .11, .066))[i]), (.52, (.34, .245, .145)), (.68, (.52, .40, .26))])
        rd = n.add("ShaderNodeVectorMath", {0: co, 1: (.10, .08, 0)}, operation="DISTANCE").outputs["Value"]
        hole = n.add("ShaderNodeMapRange", {"Value": rd, "From Min": .105, "From Max": .085}).outputs[0]
        n.link(n.add("ShaderNodeMix", {0: hole, 6: c, 7: (.018, .012, .010, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
        n.link(n.add("ShaderNodeMix", {0: hole, 6: c, 7: (.02, .012, .01, 1) if i < 2 else (1, .42, .08, 1)}, data_type="RGBA").outputs[2], b.inputs["Emission Color"])
        if i == 2:
            n.link(n.math("ADD", .45, n.math("MULTIPLY", hole, 7.0)), b.inputs["Emission Strength"])
        else:
            b.inputs["Emission Strength"].default_value = .45
        b.inputs["Roughness"].default_value = .35
        st.mesh_obj("photo", [(-.64, -.64, .008), (.64, -.64, .008), (.64, .84, .008), (-.64, .84, .008)], [(0, 1, 2, 3)], mm, False, e)
        wow._text(label, .21, ink, (0, -.785, .010), (0, 0, 0), e, extrude=.001)
        ring = st.tube("ring", [(.10 + .17 * math.cos(TAU * q / 40), .08 + .17 * math.sin(TAU * q / 40), .014) for q in range(41)], .009, st.glow("ringred", (1, .10, .05), 2.2), e)
        for f, s in ((0, .001), (int((.5 + .75 * i) * fps), .001), (int((.5 + .75 * i) * fps) + 6, 1)):
            ring.scale = (s,) * 3
            ring.keyframe_insert("scale", frame=f)
        if i == 2:
            q = st.light("POINT", (.10, .08, .22), (0, 0, 0), 2.2, (1, .45, .12), .05)
            q.parent = e
            q.visible_camera = q.visible_glossy = False
    # a loupe sliding from photo to photo
    lens = st.empty("loupe", (-1.4, .4, .05), tilt)
    brass = _get("lampbrass", (.33, .21, .06), (.60, .42, .15), (.2, .35), 5, .2, metallic=1)
    st.lathe("rim", [(.28, 0), (.32, 0), (.32, .07), (.28, .07), (.28, 0)], brass, 48, lens)
    st.lathe("glass", [(0, .06), (.15, .052), (.28, .03), (0, .028)], dr.glass("loupeglass", (.92, .97, 1), .5), 40, lens)
    st.tube("loupehandle", [(.30, -.06, .035), (.52, -.20, .045), (.86, -.42, .05)], .040, gs._wood("hookwood", (.06, .03, .015), (.18, .10, .05)), lens)
    for f in range(0, F + 3, 3):
        u = st.smooth(f / max(1, F) * 1.15)
        lens.location = (-1.95 + 3.0 * u, .44 + .08 * math.sin(u * 9), .05)
        lens.keyframe_insert("location", frame=f)
    # filing cabinets and a globe behind, a green lamp
    cab = _get("cabinetgreen", (.050, .062, .050), (.140, .165, .135), (.4, .65), 3, .3)
    for i in range(6):
        x = -4.2 + i * 1.05
        if 3.0 < x:
            continue
        for j in range(5):
            st.box("drawer", (.98, .9, .56), (x, 7.4, .32 + j * .60), cab, .02)
            st.box("handle", (.26, .05, .04), (x, 6.93, .36 + j * .60), steel, .01)
            st.box("tag", (.22, .02, .10), (x, 6.945, .47 + j * .60), paper, 0)
    G = st.empty("globe", (3.6, 6.6, 1.95))
    st.lathe("globestand", [(0, -1.95), (.42, -1.95), (.40, -1.88), (.07, -1.78), (.05, -.72), (0, -.72)], gs._wood("mapdado", (.055, .030, .017), (.170, .100, .058)), 40, G)
    mm, n, b = st.material("oldglobe")
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 1.7, "Detail": 10, "Roughness": .55}).outputs[0]
    n.link(n.ramp(a, [(.50, (.050, .130, .170)), (.515, (.42, .33, .19)), (.66, (.30, .22, .12))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .3
    q = dr.ball("globeball", .66, mm, (0, 0, 0), G, 1, 60)
    st.lathe("meridian", [(.70, -.02), (.74, -.02), (.74, .02), (.70, .02), (.70, -.02)], brass, 64, G).rotation_euler = (math.pi / 2, .4, .5)
    for f in (0, F):
        q.rotation_euler = (.3, .3, .25 * f / fps)
        q.keyframe_insert("rotation_euler", frame=f)
    st.light("AREA", (TX, 1.4, 5.6), (TX, 2.6, 1.6), 95, (1, .82, .58), 1.2).visible_glossy = False
    st.light("AREA", (-3.6, -4.6, 4.6), (.0, .0, 1), 190, (1, .84, .64), 2.6).visible_glossy = False
    st.light("AREA", (4.6, -2.0, 5.0), (1, 3, 1), 170, (.55, .72, 1), 3).visible_glossy = False
    st.light("AREA", (0, 4.6, 6.8), (.4, 7.6, 2.2), 190, (1, .74, .48), 2).visible_glossy = False
    st.motes(50, ((-3, 4), (-1, 5), (1, 4)), .005, st.glow("roomdust", (1, .85, .6), 1.6), F, (.05, 0, .03), 5)
    st.camera((-.5, -7.6, 2.8), (.30, 1.9, 2.10), ctx.move, ctx.amount, F, 30, (1.0, 2.4, 1.8), 6)
    st.grade(bloom=.6, threshold=.95, exposure=.16)


ALL = (fire_pit, fire_fading, rig_collapse, crater_floor, photo_clue)
FIRE = ((1, .66, .38), (.44, .56, 1), 1.0)
DAY = ((1, .88, .68), (.68, .82, 1), .95)
SETS = {
    "fire_pit": dict(hero=(1.6, 10, 1.0), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.6, 8, 1.4), outfit="none", act="brace", cam=((-.5, -8.0, 4.3), (.25, 1.7, 2.00), 28), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=FIRE),
    "fire_fading": dict(hero=(1.6, 10, 1.0), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.6, 8, 1.4), outfit="none", act="lean_in", cam=((-.5, -8.0, 4.3), (.25, 1.7, 2.00), 28), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY),
    "rig_collapse": dict(hero=(2.0, 8, 2.5), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(2.0, 8, 3.0), outfit="none", act="amazed", cam=((-.5, -8.0, 4.0), (.25, 1.7, 2.35), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY),
    "crater_floor": dict(hero=(1.6, 2.2, 1.8), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.6, 2.2, 2.0), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.45), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=FIRE),
    "photo_clue": dict(hero=(1.0, 2.2, 1.8), at=(-1.25, -1.9, 0), scale=.80, yaw=30, look=(1.0, 2.2, 1.9), outfit="none", act="point", cam=((-.5, -7.6, 2.8), (.30, 1.9, 2.10), 30), calm=.35, front=dict(at=(-.85, -2.6, 0), yaw=0), light=((1, .85, .66), (.52, .70, 1), .95)),
}
