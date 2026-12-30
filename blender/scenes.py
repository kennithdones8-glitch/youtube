"""Scene library. Each function builds one reusable, parameterised 3D set and stages the camera.

Signature: scene(ctx) where ctx has .frames .fps .p (params) .move .amount
Every entry must also be described in src/ufiles/catalog.json, which is what the AI director reads.
"""
import json
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

import creature
import studio as st
from studio import TAU

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def _train(ctx, layout, mat, speed, z=0.0, parent=None):
    """Gears that genuinely mesh. layout: (teeth, parent index, angle, z, spokes, thickness)."""
    k = 0.035
    wheels = []
    for i, (teeth, par, ang, dz, spokes, th) in enumerate(layout):
        r = teeth * k
        if par is None:
            c, rate, ph = Vector((0, 0, 0)), speed, 0.0
        else:
            pc, pr, pt, prate, pph = wheels[par]
            c = pc + Vector((math.cos(ang), math.sin(ang), 0)) * (pr + r)
            rate, ph = -prate * pt / teeth, st.mesh_phase(pph, ang, pt, teeth)
        wheels.append((c, r, teeth, rate, ph))
        g = st.gear(f"g{i}", teeth, r, th, mat, spokes, parent=parent)
        g.location = (c.x, c.y, z + dz)
        t = ctx.frames / ctx.fps
        st.key(g, "rotation_euler", 0, ph, 2)
        st.key(g, "rotation_euler", ctx.frames, ph + rate * t, 2)
        a = st.lathe(f"axle{i}", [(0, th + .13), (r * .05 + .03, th + .12), (r * .05 + .05, th + .02), (r * .05 + .05, -.3), (0, -.3)], mat, 24, parent)
        a.location = g.location
    return wheels


def gears_macro(ctx):
    pat = ctx.p.get("patina", 0.15)
    m = st.bronze("b", pat, 2.2)
    plate = st.bronze("plate", min(1, pat + .25), 1.1)
    st.box("plate", (30, 30, .1), (0, 0, -.62), plate, 0)
    lay = [(64, None, 0, 0, 4, .16), (24, 0, .35, 0, 0, .2), (48, 1, .95, 0, 5, .14), (32, 0, 2.2, .0, 4, .16), (40, 3, 1.55, 0, 4, .14),
           (30, 0, -.75, 0, 3, .18), (52, 5, -.25, 0, 6, .14), (36, 0, -2.4, 0, 4, .16), (44, 0, 3.05, 0, 4, .15), (20, 2, 2.4, 0, 0, .2)]
    _train(ctx, lay, m, .55)
    top = st.gear("top", 38, 1.0, .1, m, 5)
    top.location = (0, 0, .34)
    st.key(top, "rotation_euler", 0, 0, 2)
    st.key(top, "rotation_euler", ctx.frames, .55 * ctx.frames / ctx.fps, 2)
    st.world_color((.010, .018, .024), 1)
    st.light("AREA", (-4.5, 4, 4), (0, 0, 0), 620, (1, .70, .40), 1.6)
    st.light("AREA", (5, 5, 2.2), (.5, .5, 0), 300, (.30, .62, .78), 2.5)
    st.light("AREA", (0, -4, 6), (0, 0, 0), 90, (1, .9, .78), 3)
    st.motes(160, ((-3, 3), (-4, 3), (.3, 2.5)), .008, st.glow("dust", (1, .75, .45), 2.2), ctx.frames, (.25, .1, .15))
    st.camera((1.3, -4.6, 3.1), (.35, .25, 0), ctx.move, ctx.amount, ctx.frames, 42, (.2, -.55, .1), 1.0)
    st.grade(bloom=.55, threshold=1.0, exposure=.25)


def amphora(mat, name="amphora"):
    prof = [(0, -.78), (.05, -.76), (.07, -.66), (.17, -.45), (.30, -.12), (.345, .15), (.31, .38), (.19, .53), (.10, .60), (.088, .82),
            (.125, .86), (.13, .91), (.095, .92), (.075, .86), (.07, .6)]
    o = st.lathe(name, prof, mat, 40)
    for s in (-1, 1):
        st.tube("h", [(s * .09, 0, .80), (s * .25, 0, .84), (s * .30, 0, .68), (s * .27, 0, .45)], .026, mat, o)
    return o


def shipwreck(ctx):
    def h(x, y):
        return .55 * st.fbm(x, y, 7, 4, 2) + .10 * st.fbm(x, y, 1.1, 4, 5) + .16 * math.exp(-((x / 3) ** 2 + ((y - 2) / 6) ** 2)) + max(0, y - 9) * .10

    sand = st.surface("sand", (.075, .066, .046), (.20, .17, .115), (.8, .95), 1.5, .5, 14)
    n = st.Nodes(sand.node_tree)
    b = sand.node_tree.nodes["Principled BSDF"]
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    warp = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .9, "Detail": 2}).outputs[1]
    mixv = n.add("ShaderNodeMix", {0: .32, 4: co, 5: warp}, data_type="VECTOR").outputs[1]
    vor = n.add("ShaderNodeTexVoronoi", {"Vector": mixv, "Scale": 2.0}, voronoi_dimensions="4D", feature="F1")
    w = vor.inputs["W"]
    w.default_value = 0
    w.keyframe_insert("default_value", frame=0)
    w.default_value = .7 * ctx.frames / ctx.fps
    w.keyframe_insert("default_value", frame=ctx.frames)
    caust = n.math("MULTIPLY", n.math("POWER", vor.outputs["Distance"], 3.2), .85)  # light rippling over the sea floor
    b.inputs["Emission Color"].default_value = (.35, .75, .72, 1)
    n.link(caust, b.inputs["Emission Strength"])
    st.terrain("floor", 46, 260, h, sand, (0, 10))
    wood = st.surface("wood", (.030, .022, .016), (.13, .10, .068), (.8, .95), 3, .8, 16, bump_dist=.08)
    clay = st.surface("clay", (.20, .10, .06), (.42, .27, .17), (.75, .95), 3.5, .6, 14)
    crust = st.surface("crust", (.055, .075, .065), (.22, .24, .19), (.85, .95), 2, .9, 9)
    ship = st.empty("ship", (.4, 3.4, -.25))
    ship.rotation_euler = (0, math.radians(13), math.radians(24))
    L = 5.6
    prof = lambda u: (1 - abs(u) ** 2.4)
    for i in range(15):
        u = (i / 14) * 2 - 1
        wd, y = 1.75 * prof(u * .93) + .10, u * L
        for s in (-1, 1):
            br = random.uniform(.55, 1) if s > 0 else random.uniform(.32, .9)
            pts = [(0, y, 0), (s * wd * .55, y, .10), (s * wd * .95, y, .62), (s * wd * 1.05, y, 1.45), (s * wd * 1.0, y, 2.35)]
            k = max(3, round(1 + 4 * br))
            st.tube("rib", pts[:k], .085, wood, ship, lambda t: 1 - .35 * t)
    st.tube("keel", [(0, -L * 1.05, .75), (0, -L * .92, .12), (0, 0, -.03), (0, L * .9, .12), (0, L * 1.04, 1.3), (0, L * 1.0, 2.5)], .15, wood, ship)
    for s, zf, y0, y1 in ((-1, .28, -L * .8, L * .7), (-1, .52, -L * .7, L * .3), (1, .3, -L * .5, L * .8), (1, .55, L * .05, L * .8), (-1, .75, -L * .2, L * .6)):
        pts = []
        for q in range(8):
            y = y0 + (y1 - y0) * q / 7
            wd = 1.75 * prof(y / L * .93) + .10
            pts.append((s * (wd * (.6 + .42 * zf) + .06), y, .1 + 1.7 * zf * zf + .15 * zf))
        t = st.tube("plank", pts, .11, wood, ship)
        t.data.bevel_resolution = 1
    rnd = random.Random(ctx.seed + 3)
    spots = [(-1.55, -1.7, 1.15, .4), (-.75, -2.35, 1.35, 1.9), (-.35, -1.2, .75, 2.8), (1.65, -.9, 1.2, 4.0)]
    spots += [(rnd.uniform(-4, 4), rnd.uniform(-.5, 8), rnd.uniform(.9, 1.5), rnd.uniform(0, 6)) for _ in range(20)]
    for x, y, tilt, rz in spots:
        a = amphora(clay if rnd.random() < .7 else crust)
        a.scale = [rnd.uniform(.85, 1.1)] * 3
        a.location, a.rotation_euler = (x, y, h(x, y) + .17), (tilt, rnd.uniform(-.2, .2), rz)
    for i in range(22):
        x, y = rnd.uniform(-9, 9), rnd.uniform(-1, 17)
        if abs(x) < 3 and y < 8:
            continue
        s = rnd.uniform(.25, 1.5) * (1 + y / 14)
        st.rock("rock", (s, s * rnd.uniform(.7, 1.2), s * rnd.uniform(.5, .9)), crust, i, 4).location = (x, y, h(x, y))
    fishm = st.surface("fish", (.18, .25, .26), (.5, .58, .56), (.3, .5), 6, .1)
    school = st.empty("school", (0, 0, 0))
    for i in range(26):
        c = Vector((rnd.gauss(0, 1.1), rnd.gauss(0, 1.0), rnd.gauss(0, .5)))
        v, f, ring = [], [], 8
        for j, (px, hw, hh) in enumerate(((-.20, .004, .012), (-.13, .012, .025), (0, .026, .055), (.09, .022, .045), (.17, .002, .004))):
            v += [(px, hw * math.cos(TAU * q / ring), hh * math.sin(TAU * q / ring)) for q in range(ring)]
            if j:
                f += [((j - 1) * ring + q, (j - 1) * ring + (q + 1) % ring, j * ring + (q + 1) % ring, j * ring + q) for q in range(ring)]
        k = len(v)
        v += [(-.18, 0, 0), (-.28, 0, .07), (-.25, 0, 0), (-.28, 0, -.07)]
        f.append((k, k + 1, k + 2, k + 3))
        fo = st.mesh_obj("fish", v, f, fishm, parent=school)
        fo.location = c
        for fr in range(0, ctx.frames + 1, 3):
            st_ = fr / ctx.fps * 9 + i
            fo.rotation_euler = (0, 0, .22 * math.sin(st_))
            fo.keyframe_insert("rotation_euler", frame=fr)
    st.key(school, "location", 0, (-3.0, 4.6, 3.1))
    st.key(school, "location", ctx.frames, (-3.0 + .62 * ctx.frames / ctx.fps, 4.3, 3.35))
    # shafts of sunlight: additive cards, far cheaper than true volumetrics and identical in both renderers
    m, n, b = st.material("ray")
    m.surface_render_method = "BLENDED"
    uv = n.add("ShaderNodeTexCoord").outputs["Generated"]
    sep = n.add("ShaderNodeSeparateXYZ", {0: uv})
    edge = n.math("POWER", n.math("SINE", n.math("MULTIPLY", sep.outputs[0], math.pi)), 2.2)
    fade = n.math("MULTIPLY", edge, n.math("POWER", sep.outputs[2], 1.5))
    em = n.add("ShaderNodeEmission", {"Color": (.42, .85, .82, 1), "Strength": n.math("MULTIPLY", fade, .26)})
    add = n.add("ShaderNodeAddShader", {0: em.outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]})
    n.link(add.outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    for i in range(10):
        x, y, wdt = rnd.uniform(-6, 5), rnd.uniform(4, 13), rnd.uniform(.35, 1.3)
        o = st.mesh_obj("ray", [(-wdt, 0, 0), (wdt, 0, 0), (wdt * .55, 0, 15), (-wdt * .55, 0, 15)], [(0, 1, 2, 3)], m, False)
        o.location, o.rotation_euler = (x, y, -.4), (0, math.radians(17), 0)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        st.key(o, "rotation_euler", 0, math.radians(17 - rnd.uniform(0, 2.4)), 1)
        st.key(o, "rotation_euler", ctx.frames, math.radians(17 + rnd.uniform(0, 2.4)), 1)
    st.motes(900, ((-6, 6), (-2.5, 9), (0, 6)), .011, st.glow("snow", (.55, .85, .82), 1.0), ctx.frames, (.3, .1, .25))
    st.world_color((.012, .085, .105), 1.0)
    st.light("SUN", (3, -1, 12), (0, 3, 0), 3.8, (.62, .95, .90), .12)
    st.light("AREA", (-4, -5, 5), (0, 2, .5), 260, (.45, .85, .85), 4)
    st.camera((-1.7, -5.1, 1.25), (.15, 2.2, 1.25), ctx.move, ctx.amount * .8, ctx.frames, 25, (0, .5, .8), 5.6)
    st.grade((.010, .115, .135), 5.5, 17, .95, .35, 1.0, .55, .2)


def museum_artifact(ctx):
    pat = ctx.p.get("patina", .92)
    crust = st.surface("crust", (.045, .085, .070), (.27, .36, .27), (.7, .95), 3.2, 1.0, 13, bump_dist=.09)
    stone = st.surface("stone", (.055, .055, .058), (.10, .10, .105), (.35, .6), 3, .15, 40)
    br = st.bronze("old", pat, 3.4)
    turn = st.empty("turn", (0, 0, 0))
    slab = st.rock("slab", (1.12, .17, .98), crust, ctx.seed % 17, 6, .30, turn)
    slab.location = (.05, .10, 1.72)
    big = st.gear("big", 96, .86, .085, br, 4, .13, .17, parent=turn)
    big.location, big.rotation_euler = (-.05, -.13, 1.74), (math.pi / 2, .25, 0)
    small = st.gear("small", 32, .27, .07, br, 0, parent=turn)
    small.location, small.rotation_euler = (.42, -.22, 1.40), (math.pi / 2, 0, 0)
    hub = st.lathe("hub", [(0, .09), (.09, .085), (.12, .03), (.12, -.05), (0, -.05)], br, 24, turn)
    hub.location, hub.rotation_euler = (-.05, -.19, 1.74), (math.pi / 2, 0, 0)
    r = random.Random(ctx.seed)
    for i in range(16):  # concretion clinging to the wheel
        a, d = r.uniform(0, TAU), r.uniform(.45, .95)
        s = r.uniform(.03, .10)
        k = st.rock("bit", (s * 1.4, s * .7, s), crust, i, 3, .4, turn)
        k.location = (-.05 + d * math.cos(a), -.15, 1.74 + d * math.sin(a))
    for x in (-.45, .45):
        st.tube("mount", [(x, 0, .72), (x, .02, .95), (x * .9, -.02, 1.12)], .016, stone, turn)
    T = ctx.frames / ctx.fps
    st.key(turn, "rotation_euler", 0, -.30, 2)
    st.key(turn, "rotation_euler", ctx.frames, -.30 + .115 * T, 2)
    st.box("plinth", (2.1, 1.25, 1.5), (0, 0, -.03), stone, .02)
    floor = st.surface("floor", (.02, .021, .024), (.035, .036, .04), (.14, .3), 2, .05, 20)
    st.box("floor", (40, 40, .1), (0, 0, -.83), floor, 0)
    st.box("wall", (40, .2, 14), (0, 5.5, 6), st.surface("wall", (.018, .030, .036), (.028, .044, .050), (.8, .9), .7, .1, 30), 0)
    for x in (-3.4, 3.4):
        st.box("panel", (1.3, .08, 6), (x, 5.35, 2.2), st.glow("pnl", (.10, .30, .34), .06), 0)
    st.world_color((.006, .009, .012), 1)
    st.light("SPOT", (-2.6, -3.4, 5.4), (0, 0, 1.6), 900, (1, .80, .56), .25, .42, .8)
    st.light("AREA", (2.8, 2.4, 3.4), (0, 0, 1.7), 190, (.32, .75, .85), 1.0)
    st.light("AREA", (-3, 2.0, 2.4), (0, 0, 1.7), 60, (1, .6, .3), .8)
    st.light("AREA", (1.5, -5, .6), (0, 0, .4), 45, (.40, .72, .85), 2)
    st.motes(260, ((-2.5, 2.5), (-3, 2), (.4, 4)), .006, st.glow("dust", (1, .82, .6), 1.6), ctx.frames, (.15, 0, .22))
    st.camera((.35, -4.7, 2.0), (0, 0, 1.55), ctx.move, ctx.amount, ctx.frames, 44, (0, -.2, 1.7), 1.6)
    st.grade(bloom=.4, threshold=1.0, exposure=.35)


def mechanism_assembly(ctx):
    """Exploded gearwork gliding together until it runs."""
    m, old = st.bronze("b", .10, 2.4), st.bronze("dial", .22, 1.6)
    wood = st.surface("wood", (.075, .032, .014), (.20, .095, .045), (.35, .55), 1.4, .35, 9)
    rig = st.empty("rig", (0, 0, 1.6))
    rig.rotation_euler = (math.radians(74), 0, math.radians(-26))
    F, T = ctx.frames, ctx.frames / ctx.fps
    parts = []

    def part(o, z, spread, spin=0.0):
        o.parent = rig
        parts.append((o, z, spread, spin, o.location.x, o.location.y))

    part(st.gear("main", 112, 1.02, .07, m, 4, .12, .15), 0, 0, .5)
    for i, (t, r, x, y, z, sp, s, spin) in enumerate((
        (64, .58, .10, .12, .16, 5, .75, -.9), (48, .42, -.46, .30, .16, 4, .75, 1.2), (36, .32, .46, -.42, .16, 0, .75, 1.6),
        (54, .50, 0, 0, .32, 4, 1.5, .8), (30, .27, -.40, -.42, .32, 3, 1.5, -1.7), (40, .36, .48, .36, .32, 4, 1.5, -1.3),
        (72, .66, 0, 0, -.18, 6, -.75, -.7), (44, .40, .52, .10, -.34, 4, -1.45, 1.1), (44, .40, -.50, -.10, -.34, 4, -1.45, -1.1))):
        g = st.gear(f"p{i}", t, r, .06, m, sp)
        g.location = (x, y, 0)
        part(g, z, s, spin)
    # front dial: engraved rings and day marks
    dial = st.lathe("dial", [(.98, .02), (1.20, .02), (1.20, -.02), (.98, -.02), (.98, .02)], old, 128)
    part(dial, .52, 2.35)
    marks = []
    for i in range(120):
        a = TAU * i / 120
        ln = .10 if i % 10 == 0 else .05
        k = st.box("mk", (ln, .008, .012), (0, 0, 0), wood, 0, (0, 0, a), dial)
        k.location = ((1.18 - ln / 2) * math.cos(a), (1.18 - ln / 2) * math.sin(a), .024)
    for ang, c, ln, z, spin in ((.6, (1, .72, .2), .95, .60, -.35), (2.4, (.85, .85, .9), .80, .64, -1.1)):
        ptr = st.empty("ptr")
        st.box("needle", (ln, .035, .014), (ln / 2, 0, 0), m, .004, parent=ptr)
        ball = st.lathe("ball", [(.055 * math.sin(math.pi * q / 12), -.055 * math.cos(math.pi * q / 12)) for q in range(13)], st.glow("sun", c, .9) if c[2] < .5 else m, 20, ptr)
        ball.location = (ln * .82, 0, .03)
        part(ptr, z, 2.75, spin)
    for w, z, s in ((2.72, .44, 2.0), (2.72, -.52, -2.2)):
        fr = st.empty("frame")
        for sx, sy, lx, ly in ((0, 1, w, .12), (0, -1, w, .12), (1, 0, .12, w), (-1, 0, .12, w)):
            st.box("rail", (lx, ly, .12), (sx * w / 2, sy * w / 2, 0), wood, .015, parent=fr)
        part(fr, z, s)
    out = .30 if st.FRAMING else .72  # with Milo in front, parts must not fly out past him
    for o, z, spread, spin, x, y in parts:
        for f in range(0, F + 1, 2):
            t = f / max(1, F)
            e = 1 - st.smooth((t - .06) / .62)
            o.location = (x, y, z + spread * (out if spread > 0 else .72) * e)
            o.keyframe_insert("location", frame=f)
            run = max(0.0, t - .15) * T
            o.rotation_euler = (0, 0, spin * run * .9)
            if spin:
                o.keyframe_insert("rotation_euler", frame=f)
    floor = st.surface("floor", (.020, .024, .028), (.035, .040, .045), (.18, .34), 1.5, .06, 20)
    st.box("floor", (60, 60, .1), (0, 0, -.35), floor, 0)
    st.world_color((.012, .020, .026), 1)
    st.light("AREA", (-3.5, -3, 5), (0, 0, 1.6), 80, (1, .74, .46), 3.2)
    st.light("AREA", (4, 2.5, 3.2), (0, 0, 1.6), 260, (.28, .66, .80), 2.6)
    st.light("AREA", (0, -5, 1.2), (0, 0, 1.6), 24, (1, .92, .84), 3)
    st.motes(220, ((-3, 3), (-3, 3), (0, 4)), .007, st.glow("dust", (1, .8, .5), 1.8), F, (.2, 0, .3))
    st.camera((.5, -7.4, 2.5), (0, 0, 1.55), ctx.move, ctx.amount, F, 38, (0, -.4, 1.6), 2.4)
    st.grade(bloom=.45, threshold=1.05, exposure=.35)


def eclipse(ctx):
    st.world_stars(.8)
    F = ctx.frames
    sun = st.lathe("sun", [(math.sin(math.pi * i / 40), -math.cos(math.pi * i / 40)) for i in range(41)], None, 64)
    m, n, b = st.material("sunm")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    g = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 7, "Detail": 10, "Roughness": .7}).outputs[0]
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    n.link(n.ramp(g, [(.35, (1, .20, .02)), (.65, (1, .62, .18))]), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 3.2
    sun.data.materials.append(m)
    # corona: streamers from angular noise, fading with radius, brightening at totality
    m, n, b = st.material("corona")
    m.surface_render_method = "BLENDED"
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    r = n.add("ShaderNodeVectorMath", {0: co}, operation="LENGTH").outputs["Value"]
    unit = n.add("ShaderNodeVectorMath", {0: co}, operation="NORMALIZE").outputs[0]
    s1 = n.add("ShaderNodeTexNoise", {"Vector": unit, "Scale": 2.4, "Detail": 9, "Roughness": .72}).outputs[0]
    fall = n.math("POWER", n.math("DIVIDE", .97, n.math("MAXIMUM", r, .97)), n.add("ShaderNodeMapRange", {"Value": s1, "From Min": .3, "From Max": .7, "To Min": 6.8, "To Max": 2.3}).outputs[0])
    cut = n.add("ShaderNodeMapRange", {"Value": r, "From Min": 2.6, "From Max": 4.6, "To Min": 1, "To Max": 0}).outputs[0]
    e = n.add("ShaderNodeEmission", {"Color": (1, .87, .72, 1)})
    amt = n.add("ShaderNodeValue")
    n.link(n.math("MULTIPLY", n.math("MULTIPLY", fall, cut), amt.outputs[0]), e.inputs["Strength"])
    n.link(n.add("ShaderNodeAddShader", {0: e.outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    st.mesh_obj("corona", [(-5, .02, -5), (5, .02, -5), (5, .02, 5), (-5, .02, 5)], [(0, 1, 2, 3)], m, False)
    for f in range(0, F + 1, 2):
        t = f / F
        amt.outputs[0].default_value = .5 + 2.2 * math.exp(-(((t - .62) / .17) ** 2)) if t < .62 else 2.7
        amt.outputs[0].keyframe_insert("default_value", frame=f)
    moonm = st.surface("moon", (.045, .045, .05), (.12, .12, .125), (.9, 1), 2.4, 1, 9, bump_dist=.05)
    moon = st.rock("moon", (.515, .515, .515), moonm, 3, 6, .006)
    # Halfway between camera and sun, sized to just cover it, as the real Moon happens to.
    st.key(moon, "location", 0, (.98, -5, .30))
    for f in range(0, F + 1, 2):
        q = st.smooth(min(1, (f / F) / .64)) * .985 + .015 * (f / F)
        moon.location = (.98 * (1 - q), -5, .30 * (1 - q))
        moon.keyframe_insert("location", frame=f)
    st.light("AREA", (-3, -9, 2), (0, -5, 0), 25, (.35, .5, .8), 3)
    mv = ctx.move if ctx.move in ("push_in", "pull_out", "static") else "static"
    st.camera((0, -10, 0), (0, 0, 0), "static", 0, F, 50, drop=.09)
    cam = bpy.context.scene.camera.data
    d = {"push_in": (48, 60), "pull_out": (60, 48), "static": (50, 54)}[mv]
    st.key(cam, "lens", 0, d[0])
    st.key(cam, "lens", F, d[1])
    st.grade(bloom=.7, threshold=1.0, exposure=.0, warm=.6)


def temple(ctx):
    def h(x, y):
        d = math.hypot(x * .8, (y - 4) * .75)
        top = 1.0 - st.smooth((d - 9) / 7)
        return top * 3.2 - 2.4 + (.35 * st.fbm(x, y, 5, 5, 1) + .08 * st.fbm(x, y, .9, 3, 4)) * (1 if d > 7.5 else .28)

    grass = st.surface("ground", (.13, .11, .055), (.36, .27, .15), (.85, 1), .8, .9, 12)
    st.terrain("ground", 60, 260, h, grass, (0, 6))
    marble = st.surface("marble", (.50, .42, .33), (.80, .73, .62), (.5, .8), 1.4, .35, 16)
    roofm = st.surface("roof", (.26, .10, .055), (.46, .20, .11), (.7, .9), 2, .5, 14)
    T = st.empty("temple", (.6, 4.6, .84))
    T.rotation_euler = (0, 0, math.radians(27))
    W, D, nx, ny, H = 5.4, 9.6, 6, 11, 3.5
    for i in range(3):
        st.box("step", (W + 1.5 - i * .4, D + 1.5 - i * .4, .2), (0, 0, -.3 + i * .2), marble, .02, parent=T)
    base = .2
    v, f, seg, fl = [], [], 80, 20
    prof = [(0, .30), (.25, .298), (.55, .275), (.92, .232), (.925, .25), (.96, .33), (.965, .36)]
    for z, r in prof:
        for s in range(seg):
            a = TAU * s / seg
            k = 1 - (.065 * abs(math.sin(a * fl / 2)) if z < .93 else 0)
            v.append((r * k * math.cos(a), r * k * math.sin(a), base + z * H))
    f = [(i * seg + s, i * seg + (s + 1) % seg, (i + 1) * seg + (s + 1) % seg, (i + 1) * seg + s) for i in range(len(prof) - 1) for s in range(seg)]
    col = st.mesh_obj("col", v, f, marble, parent=T)
    pos = [(-W / 2 + W * i / (nx - 1), s * D / 2) for i in range(nx) for s in (-1, 1)] + [(s * W / 2, -D / 2 + D * j / (ny - 1)) for j in range(1, ny - 1) for s in (-1, 1)]
    for k, (x, y) in enumerate(pos):
        c = col if k == 0 else st.link(bpy.data.objects.new("col", col.data), T)
        c.location = (x, y, 0)
        st.box("abacus", (.80, .80, .13), (x, y, base + H * .965 + .065), marble, .015, parent=T)
    z = base + H * .965 + .13
    st.box("arch", (W + .72, D + .72, .38), (0, 0, z + .19), marble, .02, parent=T)
    st.box("frieze", (W + .64, D + .64, .40), (0, 0, z + .58), marble, .02, parent=T)
    for i in range(11):
        for s in (-1, 1):
            st.box("tri", (.24, .06, .38), (-W / 2 + W * i / 10, s * (D / 2 + .35), z + .58), marble, .01, parent=T)
    for j in range(20):
        for s in (-1, 1):
            st.box("tri", (.06, .24, .38), (s * (W / 2 + .35), -D / 2 + D * j / 19, z + .58), marble, .01, parent=T)
    st.box("cornice", (W + 1.15, D + 1.15, .13), (0, 0, z + .85), marble, .02, parent=T)
    zz, hw, hd, rh = z + .915, W / 2 + .55, D / 2 + .55, 1.15
    st.mesh_obj("ped", [(-hw, -hd + .3, zz), (hw, -hd + .3, zz), (0, -hd + .3, zz + rh), (-hw, hd - .3, zz), (hw, hd - .3, zz), (0, hd - .3, zz + rh)],
                [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (2, 1, 4, 5)], marble, False, T)
    ang = math.atan2(rh, hw)
    for s in (-1, 1):
        st.box("roof", (math.hypot(hw, rh) + .22, 2 * hd + .2, .11), (s * hw / 2, 0, zz + rh / 2 + .08), roofm, .02, (0, s * ang, 0), T)
        for j in range(30):
            st.box("tile", (math.hypot(hw, rh) + .22, .07, .07), (s * hw / 2, -hd + 2 * hd * j / 29, zz + rh / 2 + .16), roofm, .02, (0, s * ang, 0), T)
    st.box("cella", (W - 1.9, D - 2.6, H), (0, 0, base + H / 2), marble, .02, parent=T)
    # sea to the horizon
    m, n, b = st.material("sea")
    b.inputs["Base Color"].default_value = (.010, .045, .060, 1)
    b.inputs["Roughness"].default_value = .12
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    wv = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .55, "Detail": 7}, noise_dimensions="4D")
    wv.inputs["W"].keyframe_insert("default_value", frame=0)
    wv.inputs["W"].default_value = .35 * ctx.frames / ctx.fps
    wv.inputs["W"].keyframe_insert("default_value", frame=ctx.frames)
    n.link(n.add("ShaderNodeBump", {"Height": wv.outputs[0], "Strength": .55, "Distance": .5}).outputs[0], b.inputs["Normal"])
    st.box("sea", (1600, 1600, .1), (0, 700, -1.7), m, 0)
    leaf, trunk = st.surface("leaf", (.012, .030, .012), (.05, .085, .032), (.8, 1), 5, 1, 18), st.surface("trunk", (.05, .03, .02), (.12, .08, .05))
    r = random.Random(ctx.seed)
    for x, y, s in ((-4.8, 1.5, 1.0), (-5.9, 3.6, 1.25), (6.6, 1.2, .9), (7.4, 3.6, 1.2), (-6.9, 7.8, 1.3), (-3.9, -1.3, .55)):
        c = st.rock("cypress", (.42 * s, .42 * s, 1.9 * s), leaf, r.random() * 9, 5, .42)
        c.location = (x, y, h(x, y) + 1.9 * s)
        st.tube("trunk", [(x, y, h(x, y) - .2), (x, y, h(x, y) + .7), (x, y, h(x, y) + 1)], .07 * s, trunk)
    for i in range(50):
        x, y, s = r.uniform(-9, 9), r.uniform(-7, 3), r.uniform(.05, .3)
        st.rock("stone", (s, s * .8, s * .55), marble if i % 5 == 0 else grass, i, 3).location = (x, y, h(x, y))
    night = ctx.p.get("time") == "night"
    if night:
        st.world_stars(1.6, (.010, .016, .045))
        st.light("SUN", (-6, -5, 8), (0, 4, 0), .55, (.45, .62, 1), .03)
        st.light("AREA", (.6, 4.6, 2.5), (.6, 0, 2.5), 160, (1, .52, .2), 2)
        fog = (.015, .03, .07)
    else:
        st.world_sky(7, -52, .17, .55)
        st.light("SUN", (-14, -7, 4.6), (0, 4, 1), 4.6, (1, .66, .38), .015)
        fog = (.52, .36, .26)
    st.camera((-3.6, -9.6, 1.5), (.35, 4, 2.75), ctx.move, ctx.amount, ctx.frames, 25, (0, 2, 2), 8)
    st.grade(fog, 14, 120, .42, .35, 1.6, .35 if not night else 1.0)


def ancient_ship(ctx):
    """Merchant sailing ship under way; `mood` calm or storm."""
    storm = ctx.p.get("mood") == "storm"
    F, T = ctx.frames, ctx.frames / ctx.fps
    bpy.ops.mesh.primitive_plane_add(size=1)
    sea = bpy.context.object
    oc = sea.modifiers.new("o", "OCEAN")
    oc.geometry_mode, oc.repeat_x, oc.repeat_y = "GENERATE", 3, 3
    oc.resolution, oc.viewport_resolution = 13, 13
    oc.spatial_size, oc.size = 40, 1.0
    oc.wave_scale, oc.choppiness, oc.wind_velocity, oc.random_seed = (2.1 if storm else .75), (1.15 if storm else .8), (17 if storm else 9), ctx.seed % 50
    oc.wave_scale_min = .02
    oc.time = 1
    oc.keyframe_insert("time", frame=0)
    oc.time = 1 + T * (1.0 if storm else .8)
    oc.keyframe_insert("time", frame=F)
    for fc in sea.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    sea.location = (-60, -45, 0)
    m, n, b = st.material("sea")
    b.inputs["Base Color"].default_value = (.008, .040, .050, 1) if not storm else (.010, .028, .034, 1)
    b.inputs["Roughness"].default_value = .10
    b.inputs["IOR"].default_value = 1.33
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    fine = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 2.2, "Detail": 8}).outputs[0]
    n.link(n.add("ShaderNodeBump", {"Height": fine, "Strength": .35, "Distance": .12}).outputs[0], b.inputs["Normal"])
    sea.data.materials.append(m)
    sea.data.shade_smooth()
    wood = st.surface("hull", (.060, .030, .015), (.20, .11, .058), (.5, .75), 1.2, .5, 10)
    dark, cloth = st.surface("rope", (.02, .015, .01), (.05, .035, .025)), st.surface("cloth", (.50, .41, .29), (.74, .65, .50), (.8, .95), .9, .25, 26)
    ship = ctx.ship = st.empty("ship")
    v, f, NS, NR = [], [], 40, 14
    for i in range(NS + 1):
        u = i / NS * 2 - 1
        wd = 1.45 * (1 - abs(u) ** 2.6) ** .75 + .03
        keel, top = -1.0 + 1.5 * abs(u) ** 5, 1.15 + 1.05 * abs(u) ** 3
        for j in range(NR + 1):
            a = (j / NR * 2 - 1)
            v.append((wd * math.copysign(abs(math.sin(a * math.pi / 2)) ** .7, a), u * 4.6 * (1 + .05 * abs(a)), keel + (top - keel) * abs(a) ** 2.1))
    f = [(i * (NR + 1) + j, i * (NR + 1) + j + 1, (i + 1) * (NR + 1) + j + 1, (i + 1) * (NR + 1) + j) for i in range(NS) for j in range(NR)]
    hull = st.mesh_obj("hull", v, f, wood, parent=ship)
    # planks: they follow the curve of the hull, so they are laid out along its own grid, not in space
    uv = hull.data.uv_layers.new(name="planks")
    for lp in hull.data.loops:
        uv.data[lp.index].uv = (lp.vertex_index // (NR + 1) / NS, lp.vertex_index % (NR + 1) / NR)
    timber, n, b = st.material("hullplanks")
    at = n.add("ShaderNodeUVMap").outputs[0]
    k = n.add("ShaderNodeTexBrick", {"Vector": at, "Color1": (.085, .040, .018, 1), "Color2": (.24, .125, .060, 1), "Mortar": (.008, .005, .003, 1), "Scale": 1, "Mortar Size": .0022, "Mortar Smooth": .4, "Bias": -.1, "Brick Width": .24, "Row Height": .036})
    grain = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": at, "Scale": (9, 260, 1)}).outputs[0], "Scale": 1, "Detail": 6}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: 1.0, 6: k.outputs["Color"], 7: n.ramp(grain, [(.3, (.55, .52, .50)), (.7, (1.2, 1.15, 1.05))])}, data_type="RGBA", blend_type="MULTIPLY").outputs[2], b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": grain, "To Min": .38, "To Max": .65}).outputs[0], b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": n.math("SUBTRACT", n.math("MULTIPLY", grain, .25), k.outputs["Fac"]), "Strength": .7, "Distance": .03}).outputs[0], b.inputs["Normal"])
    hull.data.materials[0] = timber
    hull.modifiers.new("s", "SOLIDIFY").thickness = .09
    for a in (.98, .84, .70):
        for s in (-1, 1):
            j = round((s * a + 1) / 2 * NR)
            st.tube("wale", [Vector(v[i * (NR + 1) + j]) * 1.012 for i in range(0, NS + 1, 2)], .045, dark if a > .9 else wood, ship)
    st.box("deck", (2.1, 6.6, .08), (0, 0, .62), wood, .01, parent=ship)
    st.box("cabin", (1.3, 1.3, .8), (0, 3.0, 1.05), wood, .03, parent=ship)
    st.tube("stern", [(0, 4.4, 1.2), (0, 4.9, 2.4), (0, 4.6, 3.3), (0, 4.0, 3.5)], .12, wood, ship, lambda t: 1.2 - .7 * t)
    st.tube("mast", [(0, -.3, 0), (0, -.3, 3), (0, -.3, 7)], .11, wood, ship)
    st.tube("yard", [(-3.0, -.42, 6.3), (0, -.42, 6.45), (3.0, -.42, 6.3)], .07, wood, ship)
    N, sv, sf = 28, [], []
    for j in range(N + 1):
        for i in range(N + 1):
            x, z = (i / N - .5) * (5.6 - .5 * j / N), 6.3 - 4.2 * j / N
            sv.append((x, -.5 - 1.15 * math.sin(math.pi * i / N) ** .8 * math.sin(math.pi * (.12 + .78 * j / N)) - .05 * math.sin(i * 1.4), z))
    sf = [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(N) for i in range(N)]
    st.mesh_obj("sail", sv, sf, cloth, parent=ship).modifiers.new("s", "SOLIDIFY").thickness = .02
    for x, y in ((-1.2, 2.2), (1.2, 2.2), (0, -4.6), (0, 4.4)):
        st.tube("stay", [(x, y, 1.2), (x / 2, y / 2 - .15, 4), (0, -.3, 6.8)], .014, dark, ship)
    for s in (-1, 1):
        st.tube("sheet", [(s * 2.5, -.55, 2.1), (s * 2, .8, 1.5), (s * 1.2, 2.4, 1.2)], .014, dark, ship)
    clay = st.surface("clay", (.22, .11, .06), (.42, .26, .16))
    for i in range(8):
        a = amphora(clay)
        a.parent, a.location, a.scale = ship, (-.7 + .46 * (i % 4), 1.2 + .5 * (i // 4), 1.25), (.75,) * 3
    k = 2.3 if storm else 1
    for fr in range(0, F + 1, 3):
        t = fr / ctx.fps
        ship.location = (0, -.55 * t, .12 + .16 * k * math.sin(t * 1.25))
        ship.rotation_euler = (.045 * k * math.sin(t * 1.25 + 1), .065 * k * math.sin(t * .95), math.radians(32))
        ship.keyframe_insert("location", frame=fr)
        ship.keyframe_insert("rotation_euler", frame=fr)
    if storm:
        w, n, bg = st.world_color((0, 0, 0), .55)
        co = n.add("ShaderNodeMapping", {"Vector": n.add("ShaderNodeTexCoord").outputs["Generated"], "Scale": (1, 1, 3.2)}).outputs[0]
        c = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 2.3, "Detail": 11, "Roughness": .62, "Distortion": .8}).outputs[0]
        n.link(n.ramp(c, [(.32, (.012, .020, .026)), (.55, (.07, .105, .12)), (.74, (.30, .36, .36))]), bg.inputs[0])
        st.light("SUN", (5, 9, 7), (0, 0, 1), 1.6, (.72, .88, .95), .1).visible_glossy = False
        st.light("AREA", (-9, -9, 6), (0, 0, 2), 1500, (.62, .82, .92), 6).visible_glossy = False
        rain = st.glow("rain", (.6, .75, .8), .35)
        r = random.Random(ctx.seed)
        rv, rf = [], []
        for i in range(900):
            x, y, z = r.uniform(-7, 7), r.uniform(-11, 7), r.uniform(-1, 26)
            i0 = len(rv)
            rv += [(x, y, z), (x + .012, y, z), (x + .10, y, z + .55)]
            rf.append((i0, i0 + 1, i0 + 2))
        ro = st.mesh_obj("rain", rv, rf, rain, False)
        ro.visible_shadow = False
        st.key(ro, "location", 0, (0, 0, 0))
        st.key(ro, "location", F, (-1.0, 0, -min(16, 9 * T)))
        fog, exp = (.10, .145, .155), .55
    else:
        st.world_sky(5, 14, .20, .62)
        st.light("SUN", (-9, 7, 4), (0, 0, 1.5), 4.2, (1, .66, .38), .02)
        st.light("AREA", (-6, -9, 5), (0, 0, 2), 300, (.55, .75, 1), 5)
        fog, exp = (.50, .30, .21), .35
    st.camera((-6.2, -15.6, 2.3), (.55, -.8, 3.0), ctx.move, ctx.amount * .8, F, 28, (0, 0, 2), 8)
    st.grade(fog, 14 if storm else 25, 65 if storm else 190, .85 if storm else .75, .35, 1.4, exp, .3 if storm else 1)


def orrery(ctx):
    """Bronze-ringed model of the wandering planets, as the Greeks pictured them: Earth at the centre."""
    m, F, T = st.bronze("b", .06, 2), ctx.frames, ctx.frames / ctx.fps
    st.world_stars(.7, (.012, .016, .032))
    rig = st.empty("rig")
    rig.rotation_euler = (math.radians(20), math.radians(9), 0)
    ball = lambda name, r, mat, par: st.lathe(name, [(r * math.sin(math.pi * i / 24), -r * math.cos(math.pi * i / 24)) for i in range(25)], mat, 48, par)
    earth = ball("earth", .42, st.surface("earth", (.012, .06, .12), (.10, .20, .11), (.4, .7), 2.3, .3, 9), rig)
    st.key(earth, "rotation_euler", 0, 0, 2)
    st.key(earth, "rotation_euler", F, .6 * T, 2)
    bodies = [(.80, .105, st.surface("moon", (.20, .20, .21), (.55, .54, .52), scale=5), 1.5, .5), (1.15, .075, st.surface("mercury", (.18, .13, .10), (.42, .34, .28), scale=6), 1.0, 2.5),
              (1.50, .125, st.surface("venus", (.52, .36, .17), (.85, .68, .42), scale=3), .8, 4.4), (1.95, .25, st.glow("sun", (1, .52, .13), 7), .5, .95),
              (2.40, .105, st.surface("mars", (.24, .06, .03), (.55, .20, .09), scale=4), .4, 3.5), (2.85, .22, st.surface("jupiter", (.32, .20, .12), (.72, .58, .42), scale=1.6), .28, 5.4),
              (3.30, .18, st.surface("saturn", (.42, .33, .19), (.72, .62, .42), scale=1.8), .2, 2.2)]
    for i, (r, s, mat, rate, a0) in enumerate(bodies):
        tilt = st.empty("tilt", parent=rig)
        tilt.rotation_euler = (.05 * math.sin(i * 2.1), .05 * math.cos(i * 1.7), 0)
        st.lathe("ring", [(r - .022, .014), (r + .022, .014), (r + .022, -.014), (r - .022, -.014), (r - .022, .014)], m, 160, tilt)
        arm = st.empty("arm", parent=tilt)
        b = ball("body", s, mat, arm)
        b.location = (r, 0, 0)
        if i == 3:
            d = bpy.data.lights.new("s", "POINT")
            d.energy, d.color, d.shadow_soft_size = 420, (1, .72, .42), .27
            lo = st.link(bpy.data.objects.new("s", d), arm)
            lo.location = (r, 0, 0)
            b.visible_shadow = False
        if i == 6:
            rr = st.lathe("sring", [(.25, .004), (.38, .004), (.38, -.004), (.25, -.004), (.25, .004)], m, 64, arm)
            rr.location, rr.rotation_euler = (r, 0, 0), (.4, .2, 0)
        st.key(arm, "rotation_euler", 0, a0, 2)
        st.key(arm, "rotation_euler", F, a0 + rate * T * .55, 2)
    for i in range(48):
        a = TAU * i / 48
        st.box("tick", (.14 if i % 4 == 0 else .07, .018, .02), (3.68 * math.cos(a), 3.68 * math.sin(a), 0), m, 0, (0, 0, a), rig)
    st.lathe("zodiac", [(3.76, .03), (3.86, .03), (3.86, -.03), (3.76, -.03), (3.76, .03)], m, 192, rig)
    st.light("AREA", (-5, -4, 5), (0, 0, 0), 260, (.35, .62, .95), 3)
    st.light("AREA", (4, -6, 3), (0, 0, 0), 150, (1, .78, .5), 3)
    st.motes(250, ((-4, 4), (-7, 3), (-2, 3)), .008, st.glow("dust", (1, .8, .5), 1.4), F, (.2, .1, .2))
    st.camera((.9, -8.6, 5.3), (0, 0, -.1), ctx.move, ctx.amount, F, 30, (0, -.8, 0), 2.8)
    st.grade(bloom=.6, threshold=1.0, exposure=.35)


def map_flyover(ctx):
    """Relief map cut from real Natural Earth coastlines (public domain) with a marker on a real coordinate."""
    lat, lon, span = float(ctx.p["lat"]), float(ctx.p["lon"]), float(ctx.p.get("span", 14))
    kx, sc = math.cos(math.radians(lat)), 10 / span
    proj = lambda lo, la: ((lo - lon) * kx * sc, (la - lat) * sc)
    lim = 13.0
    land = st.surface("land", (.17, .14, .085), (.46, .37, .23), (.75, .95), .9, .9, 7, bump_dist=.10)
    cu = bpy.data.curves.new("land", "CURVE")
    cu.dimensions, cu.fill_mode, cu.extrude, cu.bevel_depth, cu.bevel_resolution = "2D", "BOTH", .13, .018, 2
    for ft in json.loads((ASSETS / "geo" / "ne_50m_land.geojson").read_text())["features"]:
        g = ft["geometry"]
        for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            for ring in poly:
                pts = [proj(*c[:2]) for c in ring]
                if max(p[0] for p in pts) < -lim or min(p[0] for p in pts) > lim or max(p[1] for p in pts) < -lim or min(p[1] for p in pts) > lim:
                    continue
                pts = _clip(pts, lim)
                if len(pts) < 3:
                    continue
                s = cu.splines.new("POLY")
                s.points.add(len(pts) - 1)
                for q, (x, y) in zip(s.points, pts):
                    q.co = (x, y, 0, 1)
                s.use_cyclic_u = True
    cu.materials.append(land)
    st.link(bpy.data.objects.new("land", cu))
    m, n, b = st.material("sea")
    b.inputs["Roughness"].default_value = .22
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    ns = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .5, "Detail": 6}).outputs[0]
    n.link(n.ramp(ns, [(.35, (.006, .050, .070)), (.65, (.014, .100, .120))]), b.inputs["Base Color"])
    wv = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 7, "Detail": 5}, noise_dimensions="4D")
    wv.inputs["W"].keyframe_insert("default_value", frame=0)
    wv.inputs["W"].default_value = .4 * ctx.frames / ctx.fps
    wv.inputs["W"].keyframe_insert("default_value", frame=ctx.frames)
    n.link(n.add("ShaderNodeBump", {"Height": wv.outputs[0], "Strength": .25, "Distance": .05}).outputs[0], b.inputs["Normal"])
    st.box("sea", (80, 80, .1), (0, 0, -.12), m, 0)
    amber = st.glow("pin", (1, .36, .05), 1.5)
    pin = st.empty("pin")
    st.lathe("pinbody", [(0, .16), (.018, .2), (.12, .62), (.15, .74), (.12, .86), (0, .92)], amber, 32, pin)
    F = ctx.frames
    drop = int(min(F * .4, ctx.fps * 1.0))
    for f in range(0, drop + 1):
        t = f / max(1, drop)
        pin.location = (0, 0, 4.5 * (1 - t) ** 2 + .22 * abs(math.sin(t * math.pi * 2)) * t * (1 - t) * 4)
        pin.keyframe_insert("location", frame=f)
    for i in range(3):
        rg = st.lathe("pulse", [(.94, .012), (1, .012), (1, -.0), (.94, -.0), (.94, .012)], amber, 72)
        rg.location.z = .16
        a, per = drop + i * int(ctx.fps * .6), int(ctx.fps * 1.8)
        st.key(rg, "scale", 0, (.001,) * 3)
        while a < F:
            st.key(rg, "scale", a, (.001,) * 3)
            st.key(rg, "scale", a + per - 1, (1.5, 1.5, 1))
            st.key(rg, "scale", a + per, (.001,) * 3)
            a += per
    st.world_color((.10, .13, .16), .7)
    st.light("SUN", (-7, 5, 4.5), (0, 0, 0), 3.8, (1, .78, .54), .03)
    st.light("AREA", (6, -6, 7), (0, 0, 0), 260, (.4, .7, .9), 5)
    st.camera((1.0, -7.6, 7.0), (0, .25, 0), ctx.move, ctx.amount, F, 34, (0, 0, .2), 3.2)
    st.grade((.03, .08, .10), 11, 16, .7, .45, 1.3, .3)


def fern(mat, r, size, fronds=11, rise=.9):
    """Arching fronds with real leaflets, as one mesh."""
    v, f = [], []
    for i in range(fronds):
        a, L = TAU * i / fronds + r.uniform(-.2, .2), size * r.uniform(.75, 1.15)
        d, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        n = 15
        for k in range(1, n):
            t = k / n
            p = d * L * t + Vector((0, 0, L * rise * (t - 1.15 * t * t)))
            w = L * .30 * math.sin(math.pi * min(1, t * .92 + .08)) ** .8
            for q in (-1, 1):
                j = len(v)
                tip = p + s * q * w + d * w * .35 - Vector((0, 0, w * .28))
                v += [p - d * L * .028, p + d * L * .028, tip]
                f.append((j, j + 1, j + 2))
    return st.mesh_obj("fern", v, f, mat, False)


def dinosaur_valley(ctx):
    """Cretaceous river valley at dawn. `animal`: trex or sauropod."""
    kind = ctx.p.get("animal", "trex")
    r = random.Random(ctx.seed)

    def h(x, y):
        path = math.exp(-((x - .3) / 4.2) ** 2)
        return (1 - path) * (.55 + .5 * st.fbm(x, y, 6, 4, 3)) + .06 * st.fbm(x, y, .8, 4, 7) + max(0, y - 16) * .10

    soil = st.surface("soil", (.040, .030, .015), (.13, .105, .05), (.8, 1), 1.1, .9, 12)
    st.terrain("ground", 70, 260, h, soil, (0, 14))
    leaf, dark = st.surface("leaf", (.020, .055, .012), (.085, .16, .035), (.45, .7), 2.5, .2), st.surface("leaf2", (.012, .035, .012), (.045, .10, .03), (.5, .75), 2.5, .2)
    for m in (leaf, dark):
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Transmission Weight"].default_value = .12
    bark = st.surface("bark", (.030, .020, .012), (.12, .085, .055), (.8, 1), 3, 1, 9, bump_dist=.08)
    kinds = [fern(leaf if i % 2 else dark, r, 1.0, 10 + i) for i in range(4)]
    for k in kinds:
        k.location = (0, -300, 0)

    def put(x, y, s, z=None):
        o = st.link(bpy.data.objects.new("fern", r.choice(kinds).data))
        o.location, o.scale, o.rotation_euler = (x, y, h(x, y) - .03 if z is None else z), (s,) * 3, (r.uniform(-.12, .12), r.uniform(-.12, .12), r.uniform(0, 6))
        return o

    for _ in range(330):
        x, y = r.uniform(-15, 15), r.uniform(-7.5, 26)
        if abs(x - .3) < 3.1 + max(0, y) * .05 and y < 13:
            if r.random() < .9 or abs(x) < 2.3:
                continue
        put(x, y, r.uniform(.6, 1.5))
    for x, y, tall in [(-6.2, 5, 7), (6.8, 6.5, 8), (-8.5, 11, 9), (8.8, 13, 9), (-5.6, 17, 8), (12, 9, 10), (-12, 6, 10), (4.9, 20, 9), (-10, 20, 10)]:
        z, lean = h(x, y), r.uniform(-.6, .6)
        st.tube("treefern", [(x, y, z - .3), (x + lean * .2, y, z + tall * .35), (x + lean * .6, y, z + tall * .7), (x + lean, y, z + tall)], .27, bark, taper=lambda t: 1.15 - .5 * t)
        for k in range(2):
            put(x + lean, y, r.uniform(3.0, 3.7) * (1 - .3 * k), z + tall - .15 + .25 * k)
    cone = st.surface("volcano", (.055, .050, .055), (.15, .13, .13), (.9, 1), .06, .8, .5)
    st.terrain("volcano", 150, 120, lambda x, y: (lambda d: max(0, 34 * math.exp(-d / 17) - 6.5 - 5 * math.exp(-(d / 4) ** 2)) + .10 * max(0, 40 - d) * st.fbm(x, y, 9, 5, 2))(math.hypot(x + 16, y - 105)) - 2, cone, (-16, 105))
    hidem = creature.hide("hide", (.075, .050, .026), (.22, .155, .080), (.38, .30, .19)) if kind == "trex" else creature.hide("hide", (.070, .080, .075), (.20, .21, .175), (.36, .34, .27), 1.6)
    if kind == "trex":
        cr = creature.trex(hidem)
        cr.rig.location, cr.rig.rotation_euler = (1.0, 5.2, h(1.0, 5.2) - .02), (0, 0, math.radians(-28))
        creature.roar(cr, ctx.frames, ctx.fps)
    else:
        for i, (x, y, rot, s) in enumerate(((1.6, 9.5, -52, 1.0), (-5.2, 19, -70, .9))):
            cr = creature.sauropod(hidem)
            cr.rig.location, cr.rig.rotation_euler, cr.rig.scale = (x, y, h(x, y) - .05), (0, 0, math.radians(rot)), (s,) * 3
            creature.graze(cr, ctx.frames, ctx.fps, i * 2.0)
    st.motes(260, ((-6, 6), (-5, 9), (0, 5)), .010, st.glow("pollen", (1, .82, .5), 1.3), ctx.frames, (.4, 0, .25))
    st.world_sky(11, 150, .16, .5)
    st.light("SUN", (-9, 5, 6), (0, 4, 1), 4.4, (1, .74, .46), .02)
    st.light("AREA", (6, -6, 6), (0, 4, 2), 480, (.55, .75, .95), 6)
    st.camera((-.9, -7.6, 1.7), (.5, 5, 2.55 if kind == "trex" else 3.4), ctx.move, ctx.amount, ctx.frames, 27, (.6, 3.0, 2.5), 5.6)
    st.grade((.60, .47, .33), 9, 95, .80, .45, 1.3, .35)


def white_stage(ctx):
    """Plain white, like paper, with one soft grey shadow falling to the left. Everything on it reads as a cut-out."""
    m, n, b = st.material("shadow")
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 1, 0
    n.link(n.add("ShaderNodeAttribute", attribute_name="shade").outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1
    v, f, c = [], [], []
    for i in range(41):  # a stretched head and shoulders lying on the floor
        q = i / 40
        x = -.12 - 2.4 * q
        half = .20 + .34 * st.smooth((q - .10) / .25) - .20 * st.smooth((q - .88) / .12)
        mid = .30 + 1.15 * q
        g = .42 + .55 * st.smooth(q * 1.1)
        for j in range(13):
            w = 2 * j / 12 - 1
            v.append((x, mid + half * w * 1.9, .001))
            e = st.smooth((abs(w) - .72) / .28)
            c.append(g + (1 - g) * max(e, st.smooth((q - .93) / .07)))
    f = [(i * 13 + j, i * 13 + j + 1, (i + 1) * 13 + j + 1, (i + 1) * 13 + j) for i in range(40) for j in range(12)]
    o = st.mesh_obj("shadow", v, f, m)
    at = o.data.attributes.new("shade", "FLOAT_COLOR", "POINT")
    for d, k in zip(at.data, c):
        d.color = (k, k, k, 1)
    st.world_color((1, 1, 1), 1.0)
    bpy.context.scene.view_settings.view_transform = "Standard"
    bpy.context.scene.view_settings.look = "None"
    st.camera((0, -10.5, 1.45), (0, 0, .98), ctx.move, 0 if ctx.p.get("still") else ctx.amount * .4, ctx.frames, 88, (0, 0, 1), 16)


def _clip(pts, lim):
    """Sutherland-Hodgman clip to a square, so continents don't become million-unit polygons."""
    for ax, sg in ((0, 1), (0, -1), (1, 1), (1, -1)):
        out = []
        for i, c in enumerate(pts):
            p = pts[i - 1]
            ci, pi = c[ax] * sg <= lim, p[ax] * sg <= lim
            if ci != pi:
                t = (lim * sg - p[ax]) / (c[ax] - p[ax])
                out.append((p[0] + t * (c[0] - p[0]), p[1] + t * (c[1] - p[1])))
            if ci:
                out.append(c)
        pts = out
        if not pts:
            break
    return pts


SCENES = {f.__name__: f for f in (gears_macro, shipwreck, museum_artifact, mechanism_assembly, eclipse, temple, ancient_ship, orrery, map_flyover, dinosaur_valley, white_stage)}
import scenes_dino  # noqa: E402  (it uses the tools above)

SCENES.update({f.__name__: f for f in scenes_dino.ALL})
import scenes_jelly  # noqa: E402
import scenes_wow  # noqa: E402
import scenes_dance  # noqa: E402
import scenes_sun  # noqa: E402
import scenes_sky  # noqa: E402
import scenes_ice  # noqa: E402
import scenes_emu  # noqa: E402
import scenes_boston  # noqa: E402
import scenes_bloop  # noqa: E402
import scenes_astrocat  # noqa: E402
import scenes_stones  # noqa: E402
import scenes_ghost  # noqa: E402
import scenes_hoax  # noqa: E402
import scenes_crystal  # noqa: E402
import scenes_spycat  # noqa: E402
import scenes_storm  # noqa: E402
import scenes_race  # noqa: E402
import scenes_meat  # noqa: E402
import scenes_wojtek  # noqa: E402
import scenes_togo  # noqa: E402
import scenes_wave  # noqa: E402
import scenes_glass  # noqa: E402
import scenes_hell  # noqa: E402
import scenes_green  # noqa: E402
import scenes_oak  # noqa: E402
import scenes_pigeon  # noqa: E402
import scenes_cicada  # noqa: E402
import scenes_fly  # noqa: E402
import scenes_bay  # noqa: E402
import scenes_falls  # noqa: E402
import scenes_flame  # noqa: E402
import scenes_voynich  # noqa: E402
import scenes_movile  # noqa: E402
import scenes_centralia  # noqa: E402
import scenes_goat  # noqa: E402
import scenes_frog  # noqa: E402
import scenes_derin  # noqa: E402
import scenes_sam  # noqa: E402
import scenes_hess  # noqa: E402
import scenes_hachi  # noqa: E402
import scenes_eel  # noqa: E402
import scenes_decoy  # noqa: E402
import scenes_longyou  # noqa: E402
import scenes_nazca  # noqa: E402
import scenes_mike  # noqa: E402

SCENES.update({f.__name__: f for f in (*scenes_jelly.ALL, *scenes_wow.ALL, *scenes_dance.ALL, *scenes_sun.ALL, *scenes_sky.ALL, *scenes_ice.ALL, *scenes_emu.ALL, *scenes_boston.ALL, *scenes_bloop.ALL, *scenes_astrocat.ALL, *scenes_stones.ALL, *scenes_ghost.ALL, *scenes_hoax.ALL, *scenes_crystal.ALL, *scenes_spycat.ALL, *scenes_storm.ALL, *scenes_race.ALL, *scenes_meat.ALL, *scenes_wojtek.ALL, *scenes_togo.ALL, *scenes_wave.ALL, *scenes_glass.ALL, *scenes_hell.ALL, *scenes_green.ALL, *scenes_oak.ALL, *scenes_pigeon.ALL, *scenes_cicada.ALL, *scenes_fly.ALL, *scenes_bay.ALL, *scenes_falls.ALL, *scenes_flame.ALL, *scenes_voynich.ALL, *scenes_movile.ALL, *scenes_centralia.ALL, *scenes_goat.ALL, *scenes_frog.ALL, *scenes_derin.ALL, *scenes_sam.ALL, *scenes_hess.ALL, *scenes_hachi.ALL, *scenes_eel.ALL, *scenes_decoy.ALL, *scenes_longyou.ALL, *scenes_nazca.ALL, *scenes_mike.ALL)})
