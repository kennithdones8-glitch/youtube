"""The Darvaza gas crater in Turkmenistan: the burning pit, the drilling rig that fell in, a walk on its floor, the satellite photos, and the fire going out."""
import math
import random

import bpy
from mathutils import Vector, noise

import dressing as dr
import scans as sc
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


CX, CY, PR, PD = 1.9, 15.0, 10.6, 4.6                      # the pit: centre, radius, depth


def _desert(name, pit=False, burnt=1.0, tone=(1.0, .90, .76), val=.95):
    """Karakum sand and gravel from photographs. pit: bare layered rock below the rim, scorched black further down."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m, n, b = st.material(name)
    pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
    big = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": .30, "Detail": 8, "Roughness": .65}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": 2.2, "Detail": 9, "Roughness": .7}).outputs[0]
    c1, r1, d1 = sc.photo(n, "sandy_gravel_02", .50)
    c2, r2, d2 = sc.photo(n, "gravelly_sand", .42, 1.1)
    k = sc._ramp(n, n.math("ADD", n.math("MULTIPLY", big, .7), n.math("MULTIPLY", fine, .3)), .46, .54)
    c, r, d = sc._mix(n, k, c1, c2), sc._mix(n, k, r1, r2), sc._mix(n, k, d1, d2)
    c = sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .72, "Value": val, "Color": c}).outputs[0], tone)
    c = sc._mix(n, sc._ramp(n, big, .36, .66, 0, .6), c, sc._mul(n, c, (.60, .57, .54)))
    if pit:
        z = n.add("ShaderNodeSeparateXYZ", {0: pos}).outputs[2]
        w1, q1, e1 = sc.photo(n, "rock_face", .24)
        w2, q2, e2 = sc.photo(n, "rock_face_04", .16, .7)
        w, e = sc._mix(n, .4, w1, w2), sc._mix(n, .4, e1, e2)
        band = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": pos, "Scale": (.10, .10, 2.2)}).outputs[0], "Scale": 1.0, "Detail": 7, "Roughness": .65}).outputs[0]
        w = sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .75, "Value": 1.5, "Color": w}).outputs[0], (1, .90, .78))
        w = sc._mix(n, sc._ramp(n, band, .42, .56, 0, .75), w, sc._mul(n, w, (.42, .34, .30)))
        f = n.math("MULTIPLY", n.math("SUBTRACT", fine, .5), 1.0)
        inwall = sc._ramp(n, n.math("ADD", z, f), -.55, -.20, 1, 0)
        deep = n.math("MULTIPLY", sc._ramp(n, n.math("ADD", z, n.math("MULTIPLY", n.math("SUBTRACT", big, .5), 3.0)), -3.6, -1.4, 1, 0), min(1, .86 * burnt))
        c = sc._mix(n, inwall, c, w)
        c, d = sc._mix(n, deep, c, sc._mul(n, c, (.16, .13, .12))), sc._mix(n, inwall, d, e)
    n.link(c, b.inputs["Base Color"])
    n.link(r, b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": 1.0, "Distance": .06}).outputs[0], b.inputs["Normal"])
    return m


def _stones(r, h, n, area, keep, k=(.25, 1.6), mul=(.92, .86, .74), val=.85):
    src = sc.load("namaqualand_rocks_01", [f"namaqualand_rocks_01_{q}_LOD3" for q in "abcd"])
    sc.tint(src[0], mul, .38, val)
    sc.scatter(r, src, n, lambda r: (lambda x, y: (x, y) if keep(x, y) and math.hypot(x + 1.1, y + 2.4) > .85 else None)(r.uniform(*area[0]), r.uniform(*area[1])), h, k, .02, .5)


def _scrub(r, h, n, area, keep, k=(.7, 1.9)):
    """The low dry bushes of the Karakum."""
    src = sc.load("wild_rooibos_bush", ["wild_rooibos_bush_a_LOD2", "wild_rooibos_bush_b_LOD2", "wild_rooibos_bush_c_LOD2", "wild_rooibos_bush_d_LOD2"])
    sc.tint(src[0], (1.15, 1.0, .72), .65, .9)
    sc.scatter(r, src, n, lambda r: (lambda x, y: (x, y) if keep(x, y) and math.hypot(x + 1.1, y + 2.4) > 1.0 else None)(r.uniform(*area[0]), r.uniform(*area[1])), h, k, .02, .1)


def _metal(name, mul=(1, 1, 1), val=1.0, sat=1.0, tex="rusty_metal_04", shine=.35):
    """Old painted steel with rust coming through, from a photograph."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m, n, b = st.material(name)
    c, r, d = sc.photo(n, tex, .9, .4, n.add("ShaderNodeTexCoord").outputs["Object"])
    n.link(sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": sat, "Value": val, "Color": c}).outputs[0], mul), b.inputs["Base Color"])
    n.link(r, b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = shine
    n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": .3, "Distance": .01}).outputs[0], b.inputs["Normal"])
    return m


def _pit(name, burnt=1.0, seed=6):
    """Desert with a great round hole in it, layered and scorched inside. Returns its height function."""
    m = _desert(name, True, burnt)
    rim = lambda an: PR * (1 + .045 * math.sin(an * 3 + 1) + .03 * math.sin(an * 7) + .05 * st.fbm(math.cos(an) * 3, math.sin(an) * 3, .8, 5, seed) + .028 * noise.noise(Vector((math.cos(an) * 9, math.sin(an) * 9, seed))))

    def h(x, y):
        an = math.atan2(y - CY, x - CX)
        R = rim(an)
        d = math.hypot(x - CX, y - CY)
        k = min(1, max(0, (R - d) / 2.1))
        k = min(1, max(0, k + .055 * math.sin(k * TAU * 3.5 + 1.5 * noise.noise(Vector((an * 3, 0, seed)))) * (0 < k < 1)))      # ledges
        floor = PD - 1.6 * st.smooth((d / R - .42) / .45) - .6 * st.fbm(x, y, 1.6, 6, seed + 1) - .25 * abs(noise.noise(Vector((x * 1.4, y * 1.4, 3))))
        flat = 1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.4) / 1.3) ** 2)
        return -k * floor + (1 - k) * (.12 * st.fbm(x, y, 2.2, 6, seed + 2) * flat + max(0, d - 26) * .012 + .16 * math.exp(-((d - R - .5) / .8) ** 2))
    st.terrain("pitground", 84, 620, h, m, (1, 30))
    r = random.Random(seed)
    out = lambda x, y: math.hypot(x - CX, y - CY) > PR + .9
    _stones(r, h, 420, ((-9, 12), (-6, 12)), out)
    _stones(r, h, 160, ((-14, 18), (12, 40)), out, (.6, 2.6))
    _stones(r, h, 220, ((-8, 12), (6, 25)), lambda x, y: math.hypot(x - CX, y - CY) < PR - 1.6, (.8, 3.4), (.36, .30, .27), .8)
    _scrub(r, h, 150, ((-13, 17), (-1, 50)), out)
    _scrub(r, h, 18, ((-6, 8), (-6, 3.4)), out, (.5, 1.1))
    return h


def _haze(ctx, p, w, h, seed=2, amount=.10, col=(1, .30, .06)):
    """Hot glowing air over the flames: one soft card that shimmers and fades upward."""
    m, n, b = st.material("hotair%d" % seed)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    x, _, z = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[:3]
    mp = n.add("ShaderNodeMapping", {"Vector": co, "Scale": (2.0, 1, 1.0)})
    sc._run(ctx, m, mp, (0, .10, -.30))
    q = n.add("ShaderNodeTexNoise", {"Vector": mp.outputs[0], "Scale": 1.4, "Detail": 4, "Roughness": .5}).outputs[0]
    a = n.math("MULTIPLY", n.math("MULTIPLY", sc._ramp(n, z, 0, 1, 1, 0), sc._ramp(n, z, 0, .12)), sc._ramp(n, n.math("ABSOLUTE", x), .35, 1, 1, 0))
    a = n.math("MULTIPLY", n.math("MULTIPLY", n.math("POWER", a, 1.6), amount), n.math("ADD", .45, q))
    n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeBsdfTransparent").outputs[0], 1: n.add("ShaderNodeEmission", {0: (*col, 1), 1: a}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    o = st.mesh_obj("hotair", [(-1, 0, 0), (1, 0, 0), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], m, False)
    o.location, o.scale = p, (w, 1, h)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


def fire_pit(ctx):
    """The Door to Hell at night: a wide round pit in the empty desert, alive with hundreds of gas fires, under the Milky Way."""
    F, r = ctx.frames, random.Random(1971)
    sc.mood("ember")
    h = _pit("pitfire")
    spots = []
    while len(spots) < 250:
        a, d = r.uniform(0, TAU), PR * r.random() ** .55 * .93
        x, y = CX + d * math.cos(a), CY + d * math.sin(a)
        z = h(x, y)
        if z < -1.2 and y > CY - 7:
            spots.append((x, y, z, r.choice((.5, .6, .8, 1.0, 1.4, 2.0)) * r.uniform(.8, 1.2)))
    sc.fire(ctx, sorted(spots, key=lambda q: -q[3])[:70], 3, blue=.2, dim=.9, sheets=3)
    sc.fire(ctx, sorted(spots, key=lambda q: -q[3])[70:], 4, blue=.2, dim=.9, sheets=2)
    for i in range(7):
        a = TAU * i / 7
        _glowlamp(ctx, (CX + 5.6 * math.cos(a), CY + 5.6 * math.sin(a), -2.0), 620, 2.0, i)
    _glowlamp(ctx, (CX, CY - 3, 1.0), 420, 4.0, 9, amp=.04)
    _haze(ctx, (CX, CY + 2, -1.5), 11, 9, 2, .22)
    _haze(ctx, (CX, CY - 4, -1.5), 9, 5, 3, .16)
    st.motes(60, ((-7, 11), (8, 26), (-3, 7)), .016, st.glow("pitember", (1, .42, .10), 8), F, (.35, 0, .9), 5)
    st.light("AREA", (-3.8, -5.0, 4.8), (.2, -.8, .8), 60, (1, .74, .50), 2.6).visible_glossy = False
    st.camera((-.5, -8.0, 4.3), (.25, 1.7, 2.00), ctx.move, ctx.amount, F, 28, (1.5, 14, 0), 7)
    sc.finish("ember")


def fire_fading(ctx):
    """The same pit today, at dawn: scorched black, with only a few small flames left, and new gas wells drilled around it."""
    F, r = ctx.frames, random.Random(2025)
    sc.mood("dawn")
    h = _pit("pitcold", 1.1)
    spots = []
    while len(spots) < 11:
        a, d = r.uniform(.3, 2.9), PR * r.uniform(.35, .80)
        x, y = CX + d * math.cos(a), CY + d * math.sin(a)
        if h(x, y) < -1.6:
            spots.append((x, y, h(x, y), r.uniform(.7, 1.3)))
    sc.fire(ctx, spots, 5, blue=.3, dim=.8)
    for x, y, z, s in spots[:6]:
        _glowlamp(ctx, (x, y - .4, z + .7), 34, .4, x)
    for i, (x, y, z, s) in enumerate(spots[6:9]):
        sc.steam(ctx, (x + 1, y, z + .4), 4, 1.5, 2.6, .12, 20 + i)
    pipe = {i: sc.load("modular_industrial_pipes_01", [f"modular_industrial_pipes_01_pipe0{i}"])[0] for i in (1, 2, 3, 8)}
    grey = _metal("wellsteel2", (1, 1, 1), 1.1, .5)
    for x, y, k, a in ((4.7, 3.5, 1.7, .3), (-8.9, 9.5, 1.9, math.pi - .2), (15.0, 14.5, 2.0, .7), (-9.8, 27, 2.2, .2), (13.5, 29.5, 2.2, -.3)):   # new wells: a valve on a standpipe, and the line that takes the gas away
        z = h(x, y)
        q = lambda dx, dy, dz: (x + k * (dx * math.cos(a) - dy * math.sin(a)), y + k * (dx * math.sin(a) + dy * math.cos(a)), z + k * dz)
        st.box("pad", (1.1 * k, 1.1 * k, .20), (x, y, z + .04), _metal("wellpad", (1, .97, .92), 1.5, .15, "burned_ground_01", 0), .02, (0, 0, a))
        sc.put(pipe[1], q(0, 0, .50), (0, 0, a), k)
        sc.put(pipe[8], q(0, 0, 1.12), (0, 0, a), k)
        st.lathe("cap", [(0, 0), (.11, 0), (.11, .05), (.05, .07), (0, .07)], grey, 32).location = q(0, 0, 1.29)
        for j in range(3):
            sc.put(pipe[2], q(1.2 + 1.95 * j, .05 * j, .16), (0, math.pi / 2, a), k)
    # a modern drilling mast on the skyline
    red = _metal("mastred", (1.5, .42, .34), 1.0, .8)
    X, Y = 8.2, 43
    e = st.empty("mast", (X, Y, h(X, Y)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            st.tube("mastleg", [(sx * 1.3, sy * 1.3, 0), (sx * .85, sy * .85, 6), (sx * .45, sy * .45, 13)], .085, red, e)
    for j in range(9):
        z, w = j * 1.45, 1.3 - .85 * j * 1.45 / 13
        w2 = 1.3 - .85 * (j + 1) * 1.45 / 13
        for s in (-1, 1):
            st.tube("brace", [(-w, s * w, z), (0, s * (w + w2) / 2, z + .72), (w2, s * w2, z + 1.45)], .04, red, e)
            st.tube("brace", [(-w, s * w, z), (0, s * w, z), (w, s * w, z)], .04, red, e)
            st.tube("brace", [(s * w, -w, z), (s * (w + w2) / 2, 0, z + .72), (s * w2, w2, z + 1.45)], .04, red, e)
    st.box("crown", (1.2, 1.2, .3), (0, 0, 13.1), grey, .03, parent=e)
    st.light("AREA", (-3.8, -4.8, 4.8), (.8, 1.0, .8), 110, (1, .84, .64), 2.6).visible_glossy = False
    st.camera((-.5, -8.0, 4.3), (.25, 1.7, 2.00), ctx.move, ctx.amount, F, 28, (1.5, 12, 0), 7)
    sc.finish("dawn")


def rig_collapse(ctx):
    """The story everyone tells: the Karakum desert, 1971, and a Soviet drilling rig tipping into the ground as the earth opens under it."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(71)
    sc.mood("desert", (0, 3, 0), (-5.0, -4.0, 5.2))
    HX, HY, HR = 2.1, 10.5, 4.7
    sand = _desert("karakum", True, .25)

    def h(x, y):
        a = math.atan2(y - HY, x - HX)
        R = HR * (1 + .10 * st.fbm(math.cos(a) * 3, math.sin(a) * 3, .7, 5, 3) * 2)
        k = min(1, max(0, (R + .25 * noise.noise(Vector((a * 7, 1, 2))) - math.hypot(x - HX, y - HY)) / 1.7))
        k = min(1, max(0, k + .05 * math.sin(k * TAU * 3.5 + 2 * noise.noise(Vector((a * 3, 0, 4)))) * (0 < k < 1)))
        flat = 1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.4) / 1.3) ** 2)
        dune = max(0, y - 24) * .05 + 1.6 * st.smooth((y - 26) / 14) * (1 - abs(math.sin(x * .13 + y * .06 + .8 * st.fbm(x, y, 14, 3, 5))))
        return -5.5 * k + (1 - k) * (.09 * st.fbm(x, y, 1.8, 6, 5) * flat + dune)
    st.terrain("desert", 90, 620, h, sand, (0, 34))
    away = lambda x, y: math.hypot(x - HX, y - HY) > HR + .7
    _stones(r, h, 420, ((-9, 12), (-6, 16)), away)
    _scrub(r, h, 130, ((-14, 18), (2, 52)), away)
    _scrub(r, h, 14, ((-6, 8), (-6, 4)), away, (.5, 1.1))
    # cracks running out from the hole
    dark = _get("crackdark", (.020, .012, .008), (.050, .030, .020), (.9, 1))
    for i in range(11):
        a = -math.pi / 2 + (i - 5) * .30
        p = [(HX + (HR + d) * math.cos(a + .10 * math.sin(d * 2 + i)), HY + (HR + d) * math.sin(a + .10 * math.sin(d * 2 + i))) for d in [q * .30 - .3 for q in range(int(6 + 5 * r.random()))]]
        v = []
        for j, (x, y) in enumerate(p):
            w = .045 * (1 - j / len(p)) * (1 + .6 * math.sin(j * 2.3 + i)) + .006
            v += [(x - w, y, h(x, y) + .012), (x + w, y, h(x, y) + .012)]
        st.mesh_obj("crack", v, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(len(p) - 1)], dark, False)
    # the derrick
    steel, red = _metal("rigsteel", (.8, .82, .85), .9, .7), _metal("rigred", (1.3, .40, .32), .9, .8)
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
    st.box("block", (.42, .42, .75), (0, 0, 6.2), _metal("rigyellow", (1.7, 1.15, .30), 1.0, .5), .06, parent=D)
    for f in range(0, F + 3, 3):
        u = st.smooth(f / fps / 5.5)
        D.location = (HX + .3 - .2 * u, HY + .6 - .2 * u, -1.1 - 2.6 * u)
        D.rotation_euler = (.05 + .10 * u + .006 * math.sin(f * .9), -.14 - .28 * u, .3)
        D.keyframe_insert("location", frame=f)
        D.keyframe_insert("rotation_euler", frame=f)
    # crates, barrels and pipes sliding in
    drum = sc.load("Barrel_01", ["Barrel_01"]) + sc.load("barrel_03", ["barrel_03"])
    sc.tint(drum[0], (1, .9, .85), .75, .8)
    sc.tint(drum[1], (.9, .95, .95), .6, .9)
    for i in range(9):
        a0 = r.uniform(-2.6, -.5)
        q = st.empty("barrel", (0, 0, 0))
        o = sc.put(drum[i % 2], (0, 0, -.44), (0, 0, i), 1.0)
        o.parent = q
        for f in range(0, F + 3, 3):
            t = f / fps
            u = max(0, t - .25 * i - .3)
            d = HR + 1.5 - .5 * i % 1.2 - .55 * u * u if i < 5 else HR + 1.6 + .5 * (i - 5)
            d = max(d, .8)
            x, y = HX + d * math.cos(a0), HY + d * math.sin(a0)
            q.location = (x, y, max(-6, h(x, y) + (.29 if i % 3 else .43)))
            q.rotation_euler = (math.pi / 2 if i % 3 or i < 5 else 0, u * 2.0 if i < 5 else 0, a0)
            q.keyframe_insert("location", frame=f)
            q.keyframe_insert("rotation_euler", frame=f)
    gen, = sc.load("portable_generator", ["portable_generator"])
    sc.tint(gen, (.75, .78, .70), .5, .8)
    for x, y, a, src, k in ((-1.0, 5.6, .5, gen, 1.5), (-2.3, 6.4, -.2, *[(q, 1.5) for q in sc.load("wooden_crate_02", ["wooden_crate_02_crate"])][0]), (5.6, 3.3, .3, *[(q, 1.4) for q in sc.load("wooden_crate_02", ["wooden_crate_02_crate"])][0])):
        sc.put(src, (x, y, h(x, y)), (0, 0, a), k)
    for i, (x, y, w, t) in enumerate(((HX - 2.4, HY - 3.8, 1.6, .30), (HX + 2.6, HY - 3.4, 1.7, .30), (HX, HY - 4.4, 1.9, .22), (HX - 3.8, HY + 1, 1.8, .34), (HX + 4.0, HY + 1, 1.8, .34))):   # dust boiling up round the edge
        sc.steam(ctx, (x, y, -.6), 5, w, 2.2, t, 40 + i, .3, (.62, .47, .32))
    st.light("AREA", (4.4, -4.8, 4.8), (1, .8, 1), 130, (.68, .82, 1), 3).visible_glossy = False
    st.motes(160, ((-5, 8), (0, 12), (.1, 5)), .010, st.surface("grit", (.5, .36, .22), (.8, .6, .4)), F, (.9, 0, .15), 4)
    st.camera((-.5, -8.0, 4.0), (.25, 1.7, 2.35), ctx.move, ctx.amount, F, 29, (2, 9, 2), 6)
    sc.finish("desert")


def crater_floor(ctx):
    """On the floor of the burning crater, under its layered walls. show=fire: hundreds of flames all round. ropes: the lines the first explorer came down on, and his soil sample."""
    F, r = ctx.frames, random.Random(2013)
    ropes = ctx.p.get("show", "fire") == "ropes"
    sc.mood("ember")
    m = _desert("hellfloor", False, tone=(.52, .42, .36), val=.8)
    rel = sc.heights("rock_face")

    def wall(x, z):
        s_ = noise.noise(Vector((x * .10, z * .9, 3))) * .7 + noise.noise(Vector((x * .3, z * .3, 8))) * .9
        return 13.5 - .045 * (x - 1.2) ** 2 + .16 * z + s_ - 1.3 * rel(x * .13, z * .13) - .35 * rel(x * .4 + .3, z * .4) + (1.6 * st.smooth((z - 7.2) / 1.4))
    rock = sc.bedrock("craterwall", "rock_face", .13, .72, 1.25, (1, .84, .70))
    top = lambda x: 8.6 + .5 * noise.noise(Vector((x * .3, 2, 2))) + .18 * noise.noise(Vector((x * 1.6, 2, 5)))
    o = sc.cliff("craterwall", rock, (-11, 14), (-.6, 9.4), wall, 480, 230)
    for v in o.data.vertices:                                # a broken rim against the sky
        if v.co.z > top(v.co.x):
            v.co.z = top(v.co.x)

    def h(x, y):
        flat = 1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.4) / 1.3) ** 2)
        slope = 2.0 * st.smooth((y - (8.5 - .045 * (x - 1.2) ** 2)) / 4.5) ** 1.4
        return (.16 * st.fbm(x, y, 1.5, 7, 6) + .10 * abs(noise.noise(Vector((x * 1.6, y * 1.6, 4))))) * flat + slope * (1 + .4 * st.fbm(x, y, 1.2, 5, 9))
    st.terrain("floor", 40, 520, h, m, (1, 5))
    hero = lambda x, y: (x - 1.7) ** 2 + (y - 1.6) ** 2 > 1.7
    _stones(r, h, 520, ((-9, 12), (-6, 13)), hero, (.3, 2.6), (.52, .43, .37), .8)
    big = sc.load("namaqualand_boulder_03", ["namaqualand_boulder_03_LOD1"]) + sc.load("namaqualand_boulder_04", ["namaqualand_boulder_04_LOD1"]) + sc.load("namaqualand_boulder_06", ["namaqualand_boulder_06_LOD1"])
    for q in big:
        sc.tint(q, (.70, .56, .48), .6, .75)
    for x, y, i, k, a in ((-5.2, 5.6, 0, .75, 1), (5.6, 5.2, 1, .7, 2.4), (-3.0, 10.2, 1, .8, 4), (3.6, 10.6, 0, .9, 5), (7.0, 9.4, 2, 2.2, 1), (-7.2, 8.6, 2, 2.4, 3), (.4, 8.2, 2, 1.1, 2)):
        sc.put(big[i], (x, y, h(x, y) - .10), (0, 0, a), k)
    spots, tries = [], 0
    while len(spots) < (46 if ropes else 62) and tries < 4000:
        tries += 1
        x, y = r.uniform(-7.5, 9.5), r.uniform(1.6, 12.5)
        if not hero(x, y) or (y < 4.2 and -1.0 < x < 3.8) or any((x - q[0]) ** 2 + (y - q[1]) ** 2 < .8 for q in spots):
            continue
        spots.append((x, y, h(x, y), r.choice((.6, .8, 1.0, 1.4, 2.0)) * r.uniform(.8, 1.2)))
    if not ropes:
        spots.append((1.7, 2.6, h(1.7, 2.6), 1.9))
        spots.append((2.5, 3.0, h(2.5, 3.0), 1.2))
    sc.fire(ctx, [(x, y, z - .10, s) for x, y, z, s in spots], 8, blue=.08, dim=.9, sheets=3)
    for i, (x, y) in enumerate(((-5.5, 6), (-2.0, 10.4), (3.0, 10.4), (6.5, 8), (5.2, 3.6), (-4.0, 2.6), (1.8, 5.4))):
        _glowlamp(ctx, (x, y, 1.4), 230, .9, i)
    _haze(ctx, (1, 9.5, .3), 9, 7, 2, .20)
    if ropes:                                                # a flat rock with what he was sent for
        sc.put(big[0], (1.75, 1.6, -.25), (0, 0, .9), .62)
        z = sc.top(1.55, 1.35, 4)
        jar = dr.glass("labglass", (.90, .97, .95), .9)
        for i, (x, y) in enumerate(((1.45, 1.32), (1.80, 1.30))):
            z = sc.top(x, y, 4)
            st.lathe("jarglass", [(0, 0), (.115, 0), (.12, .02), (.12, .26), (.095, .31), (.095, .36)], jar, 40).location = (x, y, z)
            st.lathe("jarlid", [(0, .40), (.10, .40), (.105, .39), (.105, .335), (.10, .33)], _metal("jarlid", (1, 1, 1), 1.4, .2), 40).location = (x, y, z)
            st.lathe("jarsoil", [(0, .012), (.105, .012), (.108, .15 + .02 * i), (.05, .17), (0, .165)], m, 40).location = (x, y, z)
        t, = sc.load("trowel_01", ["trowel_01"])
        sc.put(t, (2.12, 1.22, sc.top(2.12, 1.22, 4) + .06), (0, .2, .9), 1.7)
        cord, n, b = st.material("climbrope")
        w = n.add("ShaderNodeTexWave", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 26, "Distortion": 1.2}, bands_direction="DIAGONAL").outputs[0]
        n.link(n.ramp(w, [(.3, (.42, .06, .025)), (.7, (.70, .22, .08))]), b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .85
        for x1, x0, y0 in ((-3.4, 1.05, 1.9), (5.4, 2.55, 1.9)):   # down from both rims
            a, c = Vector((x0, y0, .45)), Vector((x1, wall(x1, 8.4) - .15, 8.7))
            st.tube("lifeline", [tuple(a.lerp(c, u) - Vector((0, 0, 1.0 * 4 * u * (1 - u)))) for u in [i / 24 for i in range(25)]], .024, cord)
        st.tube("coil", [(2.75 + (.30 + .02 * math.sin(i * 1.7)) * math.cos(i * .42), 1.05 + .24 * math.sin(i * .42), h(2.75, 1.05) + .05 + .0016 * i) for i in range(75)], .022, cord)
    st.motes(60, ((-6, 8), (0, 12), (.2, 6)), .013, st.glow("pitember", (1, .42, .10), 8), F, (.2, 0, 1.0), 5)
    st.light("AREA", (-3.8, -4.8, 4.6), (.4, .2, .8), 90, (1, .74, .48), 2.6).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 29, (1.6, 2.2, 1.6), 6)
    sc.finish("ember")


def photo_clue(ctx):
    """An old study at night: three pictures of the same desert pinned over a desk. 1972, a dark hole. 1987, still dark. 1988, a bright spark."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1988)
    st.world_color((.020, .022, .030), .35)

    def paper(name, tex, scale, mul, val, sat, deep, turn=0.0):
        m, n, b = st.material(name)
        c, q, d = sc.photo(n, tex, scale, turn)
        n.link(sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": sat, "Value": val, "Color": c}).outputs[0], mul), b.inputs["Base Color"])
        n.link(q, b.inputs["Roughness"])
        n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": .7, "Distance": deep}).outputs[0], b.inputs["Normal"])
        return m
    WY = 4.7
    st.box("floor", (16, 16, .1), (0, 3, -.05), paper("studyfloor", "old_wood_floor", .30, (1.2, .95, .78), 1.3, .9, .01, math.pi / 2), 0)
    st.box("wall", (16, .2, 9), (0, WY + .1, 4.5), paper("studywall", "worn_plaster_wall", .24, (.95, .84, .70), .75, .8, .02), 0)
    st.box("skirting", (16, .06, .34), (0, WY - .03, .17), paper("skirting", "old_wood_floor", .5, (.7, .5, .4), .9, .9, .005), .01)
    K, DX, DY = 1.75, 1.15, 3.55
    desk = sc.load("metal_office_desk", ["metal_office_desk"] + [f"metal_office_desk_drawer_0{i}" for i in range(1, 7)])
    for o in desk:
        sc.put(o, (DX, DY, 0), (0, 0, 0), K)
    T = .765 * K                                             # desk top
    lan, gl = sc.load("Lantern_01", ["Lantern_01", "Lantern_01_glass"])
    for o in (lan, gl):
        sc.put(o, (2.45, DY + .05, T), (0, 0, .5), 2.3)
    flame = st.glow("wick", (1, .55, .18), 30)
    dr.ball("wick", .035, flame, (2.45, DY + .05, T + .23), None, 1.6, 14)
    _glowlamp(ctx, (2.45, DY - .25, T + .35), 26, .12, 3, (1, .62, .30), .05)
    books = sc.load("book_encyclopedia_set_01", [f"book_encyclopedia_set_01_book{i:02d}" for i in range(1, 9)])
    x = -.35
    for i, o in enumerate(books):
        w = o.dimensions.x or .03
        w = (.04, .03, .02, .02, .02, .02, .02, .02)[i]
        x += w * K * 1.25 / 2
        sc.put(o, (x, DY + .15, T), (0, 0, 0), K * 1.25)
        x += w * K * 1.25 / 2 + .004
    note, = sc.load("binder_notebook", ["binder_notebook"])
    sc.put(note, (1.05, DY - .35, T), (0, 0, .15), 2.4)
    glass, = sc.load("magnifying_glass_01", ["magnifying_glass_01"])
    sc.put(glass, (1.62, DY - .52, T + .03), (-math.pi / 2, 0, .9), 1.8)
    cam = sc.load("Camera_01", ["Camera_01", "Camera_01_strap"])
    for o in cam:
        sc.put(o, (.42, DY - .28, T), (0, 0, .35), 2.3)
    rack, = sc.load("worn_metal_rack", ["worn_metal_rack"])
    box, = sc.load("cardboard_box_01", ["cardboard_box_01"])
    sc.put(rack, (-3.25, WY - .60, 0), (0, 0, 0), 1.9)
    for x, z, a, k in ((-3.65, .36, .1, 1.35), (-2.9, .36, -.12, 1.3), (-3.3, 1.52, .05, 1.4), (-3.65, 2.60, .2, 1.1)):
        sc.put(box, (x, WY - .60, z + .18 * k), (0, 0, a), k)
    sc.put(box, (3.55, WY - .75, .18 * 1.7), (0, 0, .4), 1.7)
    ink = _get("formink", (.016, .018, .040), (.045, .050, .095), (.7, .9))
    pin = _get("pinred", (.35, .02, .015), (.60, .05, .04), (.2, .3))
    for i, (label, x) in enumerate((("1972", -.92), ("1987", 1.12), ("1988", 3.16))):   # one desert, seen three times
        e = st.empty("print", (x, WY - .02, 3.50 + (.03, -.02, .02)[i]))
        e.scale = (1.36,) * 3
        e.rotation_euler = (math.pi / 2, 0, 0)
        e.rotation_euler.rotate_axis("Z", (.03, -.02, .025)[i])
        st.box("border", (1.40, 1.86, .012), (0, 0, 0), _get("photopaper", (.52, .49, .42), (.66, .63, .56), (.35, .5)), .004, parent=e)
        mm, n, b = st.material("satphoto%d" % i)
        co = n.add("ShaderNodeTexCoord").outputs["Object"]
        c, q, d = sc.photo(n, "aerial_sand", .42, .5, co)
        c2 = sc.photo(n, "aerial_sand", .15, 1.2, co)[0]
        c = sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": (0, .7, .9)[i], "Value": (1.0, .85, .9)[i], "Color": n.add("ShaderNodeBrightContrast", {"Color": sc._mix(n, .5, c, c2), "Bright": -.10, "Contrast": .45}).outputs[0]}).outputs[0], ((1, .98, .92), (1, .84, .62), (1, .84, .62))[i])
        ragged = n.math("MULTIPLY", n.math("SUBTRACT", n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 14, "Detail": 4}).outputs[0], .5), .03)
        rd = n.math("ADD", n.add("ShaderNodeVectorMath", {0: co, 1: (.10, .08, 0)}, operation="DISTANCE").outputs["Value"], ragged)
        hole = sc._ramp(n, rd, .075, .095, 1, 0)
        n.link(sc._mix(n, hole, c, (.010, .008, .007, 1)), b.inputs["Base Color"])
        if i == 2:
            n.link(sc._ramp(n, rd, .02, .20, 1, 0), b.inputs["Emission Strength"])
            b.inputs["Emission Color"].default_value = (1, .42, .08, 1)
            glow = n.math("MULTIPLY", n.math("POWER", sc._ramp(n, rd, .0, .15, 1, 0), 2.0), 3.2)
            n.link(glow, b.inputs["Emission Strength"])
        b.inputs["Roughness"].default_value = .32
        st.mesh_obj("photo", [(-.62, -.62, .010), (.62, -.62, .010), (.62, .84, .010), (-.62, .84, .010)], [(0, 1, 2, 3)], mm, False, e)
        wow._text(label, .20, ink, (0, -.775, .012), (0, 0, 0), e, extrude=.001)
        wow._text("recreation", .055, ink, (.44, -.885, .012), (0, 0, 0), e, extrude=.001)
        dr.ball("pin", .032, pin, (0, .885, .03), e, 1, 16)
        ring = st.tube("ring", [(.10 + (.20 + .008 * math.sin(q * .5)) * math.cos(TAU * q / 40 + .3), .08 + .19 * math.sin(TAU * q / 40 + .3), .016) for q in range(43)], .008, _get("redpencil", (.55, .02, .015), (.75, .05, .03), (.6, .8)), e)
        for f, s_ in ((0, .001), (int((.5 + .75 * i) * fps), .001), (int((.5 + .75 * i) * fps) + 6, 1)):
            ring.scale = (s_,) * 3
            ring.keyframe_insert("scale", frame=f)
    st.light("AREA", (1.0, 1.2, 5.6), (1.0, 4.6, 2.9), 120, (1, .80, .56), .7).visible_glossy = False
    st.light("AREA", (-3.6, -4.6, 4.6), (.0, .0, 1), 70, (1, .84, .64), 2.6).visible_glossy = False
    st.light("AREA", (4.6, -2.0, 5.0), (1, 3, 1), 60, (.50, .66, 1), 3).visible_glossy = False
    st.motes(50, ((-3, 4), (-1, 4.4), (1, 4)), .004, st.glow("roomdust", (1, .85, .6), 1.6), F, (.05, 0, .03), 5)
    st.camera((-.5, -7.2, 2.7), (.45, 1.9, 2.35), ctx.move, ctx.amount, F, 30, (1.1, 4.2, 2.9), 7)
    st.grade(bloom=.35, threshold=1.0, exposure=.16)


ALL = (fire_pit, fire_fading, rig_collapse, crater_floor, photo_clue)
FIRE = ((1, .66, .38), (.44, .56, 1), 1.0)
DAY = ((1, .88, .68), (.68, .82, 1), .95)
SETS = {
    "fire_pit": dict(hero=(1.6, 10, 1.0), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.6, 8, 1.4), outfit="none", act="brace", cam=((-.5, -8.0, 4.3), (.25, 1.7, 2.00), 28), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=FIRE),
    "fire_fading": dict(hero=(1.6, 10, 1.0), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.6, 8, 1.4), outfit="none", act="lean_in", cam=((-.5, -8.0, 4.3), (.25, 1.7, 2.00), 28), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY),
    "rig_collapse": dict(hero=(2.0, 8, 2.5), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(2.0, 8, 3.0), outfit="none", act="amazed", cam=((-.5, -8.0, 4.0), (.25, 1.7, 2.35), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY),
    "crater_floor": dict(hero=(1.7, 1.7, 1.0), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.7, 2.2, 1.4), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.45), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=FIRE),
    "photo_clue": dict(hero=(1.1, 4.6, 3.25), at=(-1.10, -1.9, 0), scale=.80, yaw=28, look=(1.1, 4.6, 3.2), outfit="none", act="point", cam=((-.5, -7.2, 2.7), (.45, 1.9, 2.35), 30), calm=.35, front=dict(at=(-.85, -2.6, 0), yaw=0), light=((1, .85, .66), (.52, .70, 1), .95)),
}
