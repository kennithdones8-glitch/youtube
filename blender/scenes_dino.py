"""Fossil-hunting places: the hall of giant arms, the Gobi dig, a fossil dealer's shop, a skeleton coming together, a living river."""
import math
import random

import bpy
from mathutils import Vector

import bones
import creature
import dressing as dr
import studio as st
from studio import TAU


def _shell(r, mat, turns=2.6):
    """Coiled ammonite, lying in the XZ plane."""
    n = 46
    return st.tube("ammonite", [(r * (i / n) ** 1.5 * math.cos(TAU * turns * i / n), 0, r * (i / n) ** 1.5 * math.sin(TAU * turns * i / n)) for i in range(1, n + 1)], r * .30, mat, None, lambda t: .12 + .88 * t)


def _crate(x, y, z, s, wood, rot=0.0, lid=True):
    e = st.empty("crate", (x, y, z))
    e.rotation_euler, e.scale = (0, 0, rot), (s,) * 3
    for sx, sy, lx, ly in ((0, 1, 1, .05), (0, -1, 1, .05), (1, 0, .05, 1), (-1, 0, .05, 1)):
        for q in range(3):
            st.box("plank", (lx if lx > .1 else .05, ly if ly > .1 else .05, .215), (sx * .5, sy * .5, .12 + q * .235), wood, .008, parent=e)
        st.box("post", (.09, .09, .74), (sx * .5 + (sy * .46 if sy else 0), sy * .5 + (sx * .46 if sx else 0), .37), wood, .008, parent=e)
    if lid:
        for q in range(4):
            st.box("lid", (1.08, .24, .05), (0, -.40 + q * .265, .76), wood, .008, parent=e)
    return e


def _straw(loc, r, n, seed, mat):
    q = random.Random(seed)
    v, f = [], []
    for _ in range(n):
        a, d, t = q.uniform(0, TAU), q.uniform(0, r), q.uniform(0, TAU)
        c = Vector((d * math.cos(a), d * math.sin(a), q.uniform(0, .10)))
        u, k = Vector((math.cos(t), math.sin(t), q.uniform(-.3, .5))) * .13, len(v)
        v += [c - u, c + u, c + Vector((.008, .008, .01))]
        f.append((k, k + 1, k + 2))
    st.mesh_obj("straw", v, f, mat, False).location = loc


def arms_hall(ctx):
    """The only thing anyone had: two giant arms, hung in the dark, and the shadow of a question behind them."""
    F = ctx.frames
    st.world_color((.010, .013, .020), 1)
    floor = dr.blocks("hallfloor", (.030, .026, .024), (.075, .062, .052), (.010, .009, .008), size=.55, bump=.25, rough=(.12, .32))
    st.box("floor", (40, 40, .1), (0, 0, -.05), floor, 0)
    wall = st.surface("hallwall", (.028, .040, .055), (.060, .078, .098), (.75, .95), .7, .3, 20)
    trim = st.surface("halltrim", (.050, .036, .024), (.115, .080, .050), (.4, .6), 2, .3)
    st.box("wall", (24, .3, 14), (0, 5.2, 7), wall, 0)
    for x in (-6.1, -3.7, 3.7, 6.1):
        st.lathe("column", [(.50, 0), (.50, .22), (.36, .34), (.33, 4.0), (.31, 7.6), (.42, 7.8), (.55, 8.1)], trim, 40).location = (x, 4.6, 0)
    st.box("skirt", (24, .2, .5), (0, 5.0, .25), trim, .03)
    # the arms on a steel stand over a low dark plinth
    plinth = st.surface("plinth", (.012, .012, .014), (.030, .030, .033), (.25, .45), 3, .1)
    st.box("plinth", (4.6, 2.0, .34), (0, .9, .17), plinth, .03)
    steel = st.surface("steel", (.03, .03, .032), (.09, .09, .095), (.25, .4), 8, .1, metallic=.9)
    fos = bones.fossil("armbone", (.085, .042, .022), (.40, .25, .13))
    for s in (-1, 1):
        a, hand = bones.arm(fos, s, None, 1.86)
        a.location, a.rotation_euler = (s * 1.02, .9, 4.75), (0, 0, s * .10)
        st.tube("rod", [(s * 1.02, 1.35, .3), (s * 1.02, 1.42, 2.4), (s * 1.02, .98, 4.75)], .035, steel)
        for f in range(0, F + 3, 3):
            t = f / ctx.fps
            a.rotation_euler = (.018 * math.sin(t * .9 + s), 0, s * .10 + .012 * math.sin(t * .7))
            hand.rotation_euler = (.05 * math.sin(t * 1.1 + s * .8), 0, 0)
            a.keyframe_insert("rotation_euler", frame=f)
            hand.keyframe_insert("rotation_euler", frame=f)
    st.tube("bar", [(-1.7, 1.2, 4.95), (0, 1.25, 5.02), (1.7, 1.2, 4.95)], .05, steel)
    # low lights throw the arms up the wall, huge
    st.light("SPOT", (0, -2.6, .55), (0, 5, 5.0), 1500, (1, .60, .30), .06, 1.25, .5)
    for s in (-1, 1):
        st.light("SPOT", (s * 3.2, -2.8, 7.4), (s * .6, .8, 2.8), 1500, (1, .83, .62), .25, .50, .6)
        k = st.lathe("beam", [(.10, 0), (.95, -6.4)], dr.glass("hallbeam", (1, .80, .55), .055), 32)
        k.location, k.rotation_euler, k.visible_shadow = (s * 2.9, -1.6, 7.6), (.30, s * .33, 0), False
    st.light("AREA", (-5, 2, 5), (0, 1, 3), 300, (.25, .55, .85), 3).visible_glossy = False
    st.light("AREA", (5, 2.5, 5), (0, 1, 3), 240, (.25, .55, .85), 3).visible_glossy = False
    # rope, cases and other finds along the sides
    rope, brass = st.surface("rope", (.16, .015, .012), (.38, .05, .035), (.7, .9), 20, .6), st.bronze("brassp", .05, 6)
    posts = [(-2.9, -.5), (-1.45, -.75), (1.45, -.75), (2.9, -.5)]
    for x, y in posts:
        st.lathe("stand", [(0, 0), (.17, 0), (.16, .04), (.035, .07), (.03, .86), (.06, .90), (.05, .97), (0, .99)], brass, 28).location = (x, y, 0)
    for (a, b), (c, d) in ((posts[0], posts[1]), (posts[2], posts[3])):
        st.tube("rope", [(a, b, .88), ((3 * a + c) / 4, (3 * b + d) / 4, .66), ((a + c) / 2, (b + d) / 2, .58), ((a + 3 * c) / 4, (b + 3 * d) / 4, .66), (c, d, .88)], .035, rope)
    stone, pane = st.surface("shellstone", (.10, .075, .055), (.34, .26, .18), (.5, .8), 6, .7, 24), dr.glass("casepane", (.5, .82, .95), .35)
    for i, x in enumerate((-3.55, 3.55)):
        st.box("case", (1.25, .9, 1.05), (x, 2.3, .52), trim, .03)
        st.box("glass", (1.20, .85, 1.0), (x, 2.3, 1.55), pane, 0).visible_shadow = False
        if i:
            # nobody had the skull yet: its case stands empty but for a question
            cu = bpy.data.curves.new("q", "FONT")
            cu.body, cu.size, cu.align_x, cu.extrude = "?", .85, "CENTER", .03
            cu.materials.append(st.glow("q", (1, .62, .18), 3))
            o = st.link(bpy.data.objects.new("q", cu))
            o.location, o.rotation_euler = (x, 2.1, 1.22), (math.pi / 2, 0, 0)
            for f in range(0, F + 4, 4):
                o.rotation_euler = (math.pi / 2, 0, .35 * math.sin(f / ctx.fps * 1.2))
                o.keyframe_insert("rotation_euler", frame=f)
        else:
            sh = _shell(.38, stone)
            sh.location = (x, 2.2, 1.50)
        st.light("SPOT", (x, 1.2, 5.5), (x, 2.3, 1.4), 330, (1, .84, .62), .1, .32, .6)
    st.motes(260, ((-4, 4), (-4, 4), (0, 6)), .009, st.glow("dust", (1, .8, .5), 2.0), F, (.25, 0, .35))
    st.camera((-.2, -8.6, 1.9), (0, 0, 2.5), ctx.move, ctx.amount, F, 34, (0, .6, 3), 4)
    st.grade(bloom=.45, threshold=1.05, exposure=.45)


def _strata(name):
    """Layered red desert rock."""
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    wob = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .35, "Detail": 6}).outputs[0]
    z = n.math("ADD", n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2], n.math("MULTIPLY", wob, 1.1))
    band = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeCombineXYZ", {2: z}).outputs[0], "Scale": 1.7, "Detail": 7, "Roughness": .7}).outputs[0]
    col = n.ramp(band, [(.34, (.20, .055, .022)), (.46, (.42, .15, .060)), (.54, (.58, .30, .15)), (.62, (.34, .10, .042)), (.72, (.62, .40, .24))])
    nz = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]
    flat = n.add("ShaderNodeMapRange", {"Value": nz, "From Min": .72, "From Max": .95}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 5.0, "Detail": 12, "Roughness": .7}).outputs[0]
    sand = n.ramp(fine, [(.3, (.36, .185, .090)), (.7, (.60, .355, .195))])
    n.link(n.add("ShaderNodeMix", {0: flat, 6: col, 7: sand}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .95
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", fine, n.math("MULTIPLY", band, .8)), "Strength": .8, "Distance": .10}).outputs[0], b.inputs["Normal"])
    return m


def desert_dig(ctx):
    """Gobi Desert dig. time=day: the arms come out of the sand. time=night: poachers have been here first."""
    night = ctx.p.get("time") == "night"
    F, r = ctx.frames, random.Random(ctx.seed)
    mesas = [(-9, 22, 7, 6.5), (3, 30, 9, 8.5), (14, 24, 7, 7), (-22, 34, 11, 9), (26, 40, 12, 11), (-3, 48, 13, 9.5)]

    def h(x, y):
        z = .30 * st.fbm(x, y, 7, 4, 2) + .05 * st.fbm(x, y, .7, 4, 5)
        for cx, cy, w, t in mesas:
            d = math.hypot(x - cx, (y - cy) * 1.25) / w + .30 * st.fbm(x, y, 3.2, 5, cx)
            z = max(z, t * (.45 * st.smooth((1.12 - d) / .22) + .30 * st.smooth((.86 - d) / .14) + .25 * st.smooth((.62 - d) / .14)))
        pit = math.hypot((x - .55) / 2.0, (y - 1.4) / 1.35)
        return z * (1 - .7 * st.smooth((1.6 - pit) / .8)) - .62 * st.smooth((1.15 - pit) / .30) + .20 * math.exp(-((pit - 1.32) / .14) ** 2)

    st.terrain("ground", 110, 300, h, _strata("strata"), (0, 25))
    st.terrain("near", 14, 170, lambda x, y: h(x, y) + .012, bpy.data.materials["strata"], (0, 1))
    canvas = st.surface("canvas", (.34, .30, .21), (.62, .55, .40), (.8, .95), 2, .3, 60)
    wood, iron = st.surface("dwood", (.12, .070, .035), (.30, .19, .10), (.6, .85), 3, .6, 14), st.surface("diron", (.05, .05, .055), (.17, .165, .16), (.3, .5), 6, .2, metallic=.9)
    fos = bones.fossil("dug", (.16, .09, .05), (.62, .48, .32))
    g = lambda x, y: h(x, y)
    if not night:
        slab = st.rock("slab", (2.05, 1.35, .85), bpy.data.materials["strata"], 8, 5, .10)
        slab.location, slab.rotation_euler = (.75, 1.85, -.34), (.36, 0, 0)  # the block they are being freed from, tipped to the light
        for s, x, rot in ((-1, .15, .16), (1, 1.35, -.10)):        # both arms lie half out of the rock
            a, _ = bones.arm(fos, s, None, 1.02)
            a.location, a.rotation_euler = (x, 2.45, 1.17), (-math.pi / 2 + .50, 0, rot)
        k = [dr.hide(st.rock("chip", (1, .8, .6), bpy.data.materials["strata"], i, 3, .4)) for i in range(3)]
        for _ in range(40):
            x, y = r.uniform(-1.4, 2.6), r.uniform(-.1, 2.8)
            dr.copy(r.choice(k), (x, y, g(x, y) + .02), (r.random() * 6, 0, r.random() * 6), r.uniform(.03, .09))
    else:
        rk = bpy.data.materials["strata"]
        for i, (x, y, s) in enumerate(((-.5, 1.5, .34), (1.5, 1.0, .28), (.6, 2.3, .38), (-1.6, .1, .26), (2.5, .2, .30), (.2, .5, .20))):
            o = st.rock("block", (s * 1.25, s, s * .8), rk, i + 4, 4, .3)
            o.location = (x, y, g(x, y) + s * .4)
        for i in range(12):                                        # smashed leftovers
            x, y = r.uniform(-1.5, 2.6), r.uniform(-.2, 2.6)
            o = bones.bone((-.16, 0, 0), (r.uniform(.05, .16), 0, r.uniform(0, .05)), .035, fos)
            for c in (o,):
                c.location, c.rotation_euler = (x, y, g(x, y) + .06), (0, r.uniform(-.3, .3), r.uniform(0, 6))
        for q in (-1, 1):                                          # tyre tracks leading away
            v, f = [], []
            for i in range(90):
                y = -4 + i * .22
                x = 3.3 + .9 * math.sin(y * .22) + q * .55
                v += [(x - .13, y, g(x - .13, y) + .025), (x + .13, y, g(x + .13, y) + .025)]
                if i and i % 2:
                    f.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
            st.mesh_obj("track", v, f, st.surface("track", (.05, .022, .012), (.10, .045, .025)), False)
    # string grid round the pit
    line = st.surface("line", (.7, .7, .65), (.9, .9, .85))
    stakes = [(-1.75, -.25), (.55, -.55), (2.85, -.25), (2.95, 2.9), (-1.75, 2.9)]
    for i, (x, y) in enumerate(stakes):
        lean = r.uniform(-.7, .7) if night else 0
        st.tube("stake", [(x, y, g(x, y) - .1), (x + lean * .1, y, g(x, y) + .2), (x + lean * .3, y, g(x, y) + .48 - abs(lean) * .2)], .025, wood)
        if not night:
            u, w = stakes[(i + 1) % len(stakes)]
            st.tube("string", [(x, y, g(x, y) + .42), ((x + u) / 2, (y + w) / 2, (g(x, y) + g(u, w)) / 2 + .38), (u, w, g(u, w) + .42)], .008, line)
    # camp
    for x, y, rot, s in ((-4.7, 5.8, .5, 1.5), (4.9, 7.4, -.5, 1.6)) if not night else ((-5.2, 8.6, .4, 1.4),):
        e = st.empty("tent", (x, y, g(x, y)))
        e.rotation_euler, e.scale = (0, 0, rot), (s,) * 3
        n = 9
        v = [(sx * (1.0 * (1 - q / n) ** .92), y0, 1.35 * (q / n) - .05 * math.sin(math.pi * q / n)) for y0 in (-1.2, -.4, .4, 1.2) for sx in (-1, 1) for q in range(n + 1)]
        f = [(a * 2 * (n + 1) + b * (n + 1) + q, a * 2 * (n + 1) + b * (n + 1) + q + 1, (a + 1) * 2 * (n + 1) + b * (n + 1) + q + 1, (a + 1) * 2 * (n + 1) + b * (n + 1) + q) for a in range(3) for b in range(2) for q in range(n)]
        st.mesh_obj("tent", v, f, canvas, parent=e)
        st.mesh_obj("tentback", [(-1, 1.2, 0), (1, 1.2, 0), (0, 1.2, 1.35)], [(0, 1, 2)], canvas, False, e)
        for sx in (-1, 1):
            st.tube("guy", [(0, sx * 1.2, 1.35), (0, sx * 1.7, .7), (0, sx * 2.1, .02)], .010, line, e)
        if night:
            d = bpy.data.lights.new("in", "POINT")
            d.energy, d.color, d.shadow_soft_size = 90, (1, .58, .24), .3
            st.link(bpy.data.objects.new("in", d), e).location = (0, 0, .7)
    _crate(-2.9, 2.4, g(-2.9, 2.4) - .03, .78, wood, .3, not night)
    _crate(-3.1, 3.4, g(-3.1, 3.4) - .03, .70, wood, -.2)
    _crate(3.75, 2.2, g(3.75, 2.2) - .03, .72, wood, -.4, night)
    for x, y, lean in ((-2.15, 1.3, .22), (2.55, -.1, -.25)):
        z = g(x, y)
        st.tube("handle", [(x, y, z), (x + lean * .5, y, z + .55), (x + lean, y, z + 1.1)], .022, wood)
        st.box("blade", (.20, .03, .30), (x - lean * .08, y, z + .02), iron, .01, (0, lean, 0))
    grass = [dr.tuft("dry", st.surface(f"dry{i}", d, l, (.8, .95), 6, .1), 30, .30, .16, i + 3) for i, (d, l) in enumerate((((.20, .14, .06), (.44, .34, .16)), ((.10, .10, .04), (.25, .24, .11))))]
    for _ in range(240):
        x, y = r.uniform(-9, 9), r.uniform(-7.5, 13)
        if math.hypot((x - .55) / 2, (y - 1.4) / 1.35) > 1.6 and not (abs(x + .5) < 1.3 and y < -1.5):
            o = dr.copy(r.choice(grass), (x, y, g(x, y) - .01), (0, 0, r.uniform(0, 6)), r.uniform(.4, 1.25))
            if r.random() < .3:
                dr.swing(o, ctx, .10, 2.4, x + y, 1, 5)
    # wind-blown sand and, by day, circling birds
    dust = st.glow("sand", (1, .62, .32), .7 if night else 1.1)
    for i in range(3):
        st.motes(150, ((-9, 6), (-6, 9), (0, 2.6)), .010, dust, F, (3.2 + i, .4, .1), i + 2)
    bird = st.surface("bird", (.02, .015, .012), (.06, .045, .035))
    for i in range(0 if night else 4):
        b = st.empty("bird")
        for s in (-1, 1):
            w = st.empty("w", parent=b)
            st.mesh_obj("wing", [(-.10, 0, 0), (.12, 0, 0), (.10, s * .55, .10), (-.08, s * .60, .10), (-.02, s * 1.0, .05)], [(0, 1, 2, 3), (3, 2, 4)], bird, False, w)
            dr.swing(w, ctx, .16, 3.1, i, 0, 3)
        b.scale = (.9,) * 3
        for f in range(0, F + 4, 4):
            a = f / ctx.fps * .42 + i * 1.7
            b.location = (.5 + 3.4 * math.cos(a), 17 + 5 * math.sin(a), 9.6 + .7 * i)
            b.rotation_euler = (.25, 0, a + math.pi / 2)
            b.keyframe_insert("location", frame=f)
            b.keyframe_insert("rotation_euler", frame=f)
    if night:
        st.world_stars(1.1, (.012, .018, .045))
        dr.ball("moon", 2.3, st.glow("moon", (.92, .95, 1), 2.6), (-13, 90, 46), seg=48)
        st.light("SUN", (-7, 12, 12), (0, 2, 0), .95, (.42, .60, 1), .02)
        for i, (x, y) in enumerate(((-1.55, .9), (2.1, 1.7))):     # lanterns left burning
            z = g(x, y)
            brass = st.bronze("lan", .2, 6)
            st.lathe("lb", [(0, 0), (.13, 0), (.12, .06), (.05, .08), (0, .08)], brass, 24).location = (x, y, z)
            st.lathe("lt", [(0, .46), (.05, .46), (.13, .38), (.12, .35), (0, .35)], brass, 24).location = (x, y, z)
            for q in range(4):
                a = TAU * q / 4 + .5
                st.tube("lp", [(x + .11 * math.cos(a), y + .11 * math.sin(a), z + .05 + .16 * p) for p in range(3)], .008, brass)
            dr.flame(ctx, (x, y, z + .09), .17, 42, None, i)
        st.grade((.030, .045, .085), 12, 95, .75, .5, 1.1, .75)
    else:
        st.world_sky(17, 215, .16, .45)
        st.light("SUN", (-8, -5, 7.5), (0, 3, 0), 4.6, (1, .84, .62), .012)
        st.grade((.74, .52, .36), 16, 120, .62, .35, 1.4, .10)
    st.camera((-1.4, -7.4, 1.9), (.3, 4, 2.2), ctx.move, ctx.amount, F, 30, (.5, 1.4, 0), 5.6)


def fossil_shop(ctx):
    """A dealer's back room: shelves of fossils, a rainy street outside, and one skull that should not be there."""
    F, r = ctx.frames, random.Random(ctx.seed)
    st.world_color((.010, .011, .016), 1)
    wood, dark = st.surface("shopw", (.050, .024, .012), (.150, .078, .038), (.35, .6), 1.7, .5, 13), st.surface("shopd", (.030, .015, .009), (.085, .044, .024), (.4, .65), 1.7, .5, 13)
    paper_ = st.surface("wallp", (.035, .055, .040), (.060, .088, .064), (.8, .95), 1.2, .2, 30)
    st.box("floor", (20, 20, .1), (0, 0, -.05), dr.blocks("boards", (.050, .027, .014), (.115, .063, .034), (.008, .005, .004), scale=(.35, 1.6, 1), size=1.2, bump=.35, rough=(.2, .45)), 0)
    st.box("back", (16, .2, 9), (0, 4.3, 4.5), paper_, 0)
    st.box("side", (.2, 12, 9), (-4.4, 0, 4.5), paper_, 0)
    # window on a wet street
    wx = 1.75
    st.box("night", (2.5, .05, 2.9), (wx, 4.16, 3.45), st.surface("nightw", (.010, .018, .035), (.018, .032, .060), (.05, .1)), 0)
    lit = st.glow("litw", (1, .62, .26), 2.6)
    for i in range(16):
        st.box("lw", (.13, .02, .20), (wx - 1.0 + (i % 6) * .38 + r.uniform(-.04, .04), 4.12, 2.9 + (i // 6) * .52), lit, 0) if r.random() < .72 else None
    rain = st.glow("rain", (.45, .62, .85), .9)
    v, f = [], []
    for _ in range(150):
        x, z = r.uniform(wx - 1.2, wx + 1.2), r.uniform(-2, 9)
        k = len(v)
        v += [(x, 4.09, z), (x + .008, 4.09, z), (x - .02, 4.09, z - .20)]
        f.append((k, k + 1, k + 2))
    o = st.mesh_obj("rain", v, f, rain, False)
    st.key(o, "location", 0, (0, 0, 1.5))
    st.key(o, "location", F, (0, 0, 1.5 - 5.5 * F / ctx.fps / 6))
    for x in (wx - 1.30, wx, wx + 1.30):
        st.box("mull", (.12, .22, 3.1), (x, 4.08, 3.45), dark, .02)
    for z in (1.96, 3.5, 4.94):
        st.box("mullh", (2.72, .22, .12), (wx, 4.08, z), dark, .02)
    for z0 in (-1.4, 4.94):                                         # wall above and below hides the rest of the rain
        st.box("hide", (3.0, .1, 3.4 if z0 < 0 else 3.2), (wx, 4.05, z0 + 1.65), paper_, 0)
    st.light("AREA", (wx, 3.8, 3.4), (0, -2, .8), 150, (.35, .55, 1), 2).visible_glossy = False
    # shelves of stock
    stone = [st.surface(f"fs{i}", d, l, (.5, .85), 6, .8, 24) for i, (d, l) in enumerate((((.10, .075, .055), (.36, .27, .19)), ((.05, .055, .06), (.20, .21, .22)), ((.16, .08, .04), (.46, .27, .14))))]
    am = [dr.hide(_shell(.21, m)) for m in stone]
    amber = st.glow("amber", (1, .36, .03), .8)
    egg = dr.hide(dr.ball("egg", .13, stone[0], squash=1.35))
    tooth = dr.hide(st.tube("tooth", [(0, 0, 0), (.02, 0, .14), (.07, 0, .26), (.15, 0, .34)], .06, stone[2], None, lambda t: 1.2 - 1.1 * t))
    for z in (.55, 1.45, 2.35, 3.25, 4.15):
        st.box("shelf", (4.3, .60, .07), (-2.1, 3.85, z), wood, .012)
        x = -4.0
        while x < -.2:
            q = r.random()
            if q < .45:
                dr.copy(r.choice(am), (x + .05, 3.72, z + .25), (0, r.uniform(0, 6), r.uniform(-.3, .3)), r.uniform(.8, 1.15))
                x += .52
            elif q < .62:
                dr.copy(egg, (x, 3.75, z + .20), (.3, 0, 0), r.uniform(.8, 1.1))
                x += .36
            elif q < .82:
                dr.copy(tooth, (x, 3.72, z + .035), (0, 0, r.uniform(0, 6)), r.uniform(.8, 1.2))
                x += .30
            else:
                dr.ball("amber", .07, amber, (x, 3.68, z + .10))
                x += .24
    for x in (-4.2, -2.1, 0):
        st.box("upr", (.09, .62, 4.4), (x, 3.85, 2.2), wood, .012)
    # the counter and the thing on it
    st.box("counter", (3.5, 1.15, .11), (.75, 1.15, 1.12), wood, .03)
    st.box("front", (3.3, .95, 1.08), (.75, 1.2, .54), dark, .03)
    for x in (-.35, .75, 1.85):
        st.box("panel", (.90, .04, .74), (x, .70, .55), wood, .03)
    st.box("velvet", (1.95, .92, .03), (.75, 1.1, 1.19), st.surface("velvet", (.09, .008, .012), (.24, .025, .030), (.9, 1), 14, .3), .01)
    hero, _, lo = bones.skull(bones.fossil("prize", (.13, .070, .038), (.56, .40, .25)), None, 1.62, .06)
    hero.location, hero.rotation_euler = (.36, 1.42, 1.52), (0, 0, .62)  # snout away from the light that outlines Milo
    for x, y in ((.66, 1.0), (.25, 1.4)):
        st.lathe("prop", [(.09, 0), (.03, .03), (.02, .13), (.05, .17)], st.bronze("propm", .1, 6), 20).location = (x, y, 1.2)
    brass = st.bronze("lampb", .08, 5)
    st.tube("lampn", [(2.25, 1.35, 1.17), (2.35, 1.35, 1.9), (2.05, 1.25, 2.5), (1.55, 1.15, 2.62)], .028, brass)
    st.lathe("lampf", [(0, 0), (.20, 0), (.18, .04), (0, .06)], brass, 32).location = (2.25, 1.35, 1.17)
    sh = st.lathe("shade", [(.07, .20), (.13, .17), (.30, 0), (.285, 0), (.11, .15)], st.surface("shade", (.01, .09, .05), (.02, .17, .09), (.15, .3), 3), 40)
    sh.location, sh.rotation_euler = (1.5, 1.13, 2.45), (0, .15, 0)
    dr.ball("bulb", .07, st.glow("bulb", (1, .82, .52), 18), (1.5, 1.13, 2.47))
    st.light("SPOT", (1.48, 1.1, 2.42), (1.0, 1.0, 1.2), 210, (1, .78, .48), .05, 2.2, .7)
    # price tag, sign, crates
    tag = st.empty("tag", (.62, .53, 1.12))
    card = st.surface("card", (.55, .47, .33), (.74, .66, .50), (.8, .95), 5)
    st.box("tag", (.34, .012, .20), (0, 0, -.10), card, .004, parent=tag)
    ink = st.glow("ink", (.30, .02, .01), .4)

    def words(body, size, loc, mat, parent=None, ext=.0):
        cu = bpy.data.curves.new("txt", "FONT")
        cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude = body, size, "CENTER", "CENTER", ext
        cu.materials.append(mat)
        t = st.link(bpy.data.objects.new("txt", cu), parent)
        t.location, t.rotation_euler = loc, (math.pi / 2, 0, 0)
    words("? ? ?", .13, (0, -.010, -.10), ink, tag)
    st.tube("thread", [(0, 0, 0), (.12, .06, .10), (.25, .12, .12)], .004, card, tag)
    dr.swing(tag, ctx, .14, 1.9, 0, 1, 3)
    st.box("sign", (1.9, .07, .46), (-2.1, 3.45, 4.72), dark, .02)
    words("FOSSILES", .34, (-2.1, 3.40, 4.72), st.glow("signl", (1, .64, .22), 2.4), None, .01)
    straw = st.surface("strawm", (.30, .20, .07), (.62, .46, .20), (.8, .95), 9)
    _crate(-2.75, .9, 0, .95, wood, .35, False)
    _straw((-2.75, .9, .52), .42, 420, 3, straw)
    dr.copy(am[0], (-2.75, .85, .82), (.9, .3, .4), 1.7)
    _crate(-3.3, 2.2, 0, .9, dark, -.1)
    _crate(-3.25, 2.25, .72, .65, wood, .3)
    dr.hanging_lamp(ctx, (-2.0, 1.5, 4.5), 8.8, 4, 85)
    st.light("AREA", (-3.4, -1.5, 5.5), (-1, 2.5, 2), 130, (1, .66, .36), 2.5).visible_glossy = False
    st.motes(200, ((-4, 3), (-3, 4), (.3, 5)), .007, st.glow("dust", (1, .78, .46), 1.8), F, (.2, .05, .25))
    st.camera((-.6, -7.0, 2.1), (.1, 1, 1.75), ctx.move, ctx.amount, F, 34, (.9, .8, 1.5), 4)
    st.grade(bloom=.5, threshold=1.0, exposure=.55)


def skeleton_assembly(ctx):
    """Every bone they had flies out of the dark and locks into one impossible animal."""
    F, T, r = ctx.frames, ctx.frames / ctx.fps, random.Random(ctx.seed)
    st.world_color((.007, .012, .020), 1)
    st.box("floor", (70, 70, .1), (0, 0, -.05), st.surface("glossy", (.010, .013, .017), (.024, .030, .036), (.08, .22), 1.5, .05, 20), 0)
    turn = st.empty("turn", (.35, 1.2, .18))
    turn.rotation_euler = (0, 0, math.radians(-58))
    turn.scale = (.86,) * 3
    fos = bones.fossil("sk", (.12, .068, .036), (.58, .42, .26))
    root, parts = bones.skeleton(fos, turn)
    for i, (o, order) in enumerate(parts):
        home = Vector(o["home"])
        a = r.uniform(0, TAU)
        far = home + Vector((math.cos(a) * r.uniform(2.5, 4.5), r.uniform(-1.5, 1.5), r.uniform(.8, 4.2)))
        spin = Vector((r.uniform(-3, 3), r.uniform(-3, 3), r.uniform(-3, 3)))
        t0 = .04 + .36 * min(1, order / .75) + r.uniform(0, .05)
        for f in range(0, F + 2, 2):
            u = st.smooth((f / F - t0) / .22)
            fl = 1 - u
            o.location = far.lerp(home, u) + Vector((0, 0, .18 * math.sin(f / ctx.fps * 1.4 + i))) * fl
            o.rotation_euler = spin * fl
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    st.key(turn, "rotation_euler", 0, math.radians(-68), 2)
    st.key(turn, "rotation_euler", F, math.radians(-68 + 4.2 * T), 2)
    # a survey disc and rings of light under it
    cy = (.10, .72, .85)
    for q, rad in enumerate((2.6, 3.6, 4.7)):
        g = st.empty("ring", (.35, 1.2, .015))
        for k in range(24 if q % 2 else 1):
            if q % 2:
                a0 = TAU * k / 24
                st.tube("dash", [(rad * math.cos(a0 + .16 * p / 3), rad * math.sin(a0 + .16 * p / 3), 0) for p in range(4)], .014, st.glow("cy", cy, 3), g)
            else:
                st.lathe("ring", [(rad, .008), (rad + .02, .008), (rad + .02, 0), (rad, 0), (rad, .008)], st.glow("cy", cy, 3), 128, g)
        st.key(g, "rotation_euler", 0, 0, 2)
        st.key(g, "rotation_euler", F, (.10 if q % 2 else -.07) * T, 2)
    # human for scale, as a thin line drawing: a 1.8 m person
    fig = st.glow("person", (1, .62, .18), 2.2)
    e = st.empty("person", (1.75, -1.0, .0))
    e.scale = (.86,) * 3
    st.lathe("head", [(.125, .02), (.145, .02), (.145, -.02), (.125, -.02), (.125, .02)], fig, 40, e).location = (0, 0, 1.64)
    e.children[0].rotation_euler = (math.pi / 2, 0, 0)
    for pts in ([(0, 0, 1.5), (0, 0, 1.2), (0, 0, .92)], [(-.30, 0, .95), (-.20, 0, 1.25), (0, 0, 1.42), (.20, 0, 1.25), (.30, 0, .95)], [(-.17, 0, .02), (-.09, 0, .5), (0, 0, .92), (.09, 0, .5), (.17, 0, .02)]):
        st.tube("limb", pts, .016, fig, e)
    # the hall round it: tall dark ribs of a gallery and hanging lamps
    rib = st.surface("gallery", (.016, .024, .034), (.036, .050, .066), (.5, .75), 1.5, .2)
    for x in (-6.5, -4.1, -1.7, .7, 3.1, 5.5):
        st.box("pier", (.35, .5, 11), (x, 8.2, 5.5), rib, .04)
        d = st.light("AREA", (x + 1.2, 8.6, .3), (x + 1.2, 8.4, 6), 60, (.12, .55, .80), 1.0)
        d.visible_glossy = False
    st.box("gwall", (30, .3, 12), (0, 9.2, 6), rib, 0)
    st.light("SPOT", (-4.5, -4.5, 7.5), (.3, 1, 2.0), 2600, (1, .82, .58), .4, .9, .6)
    st.light("AREA", (5, 4.5, 5), (.3, 1, 2.2), 620, (.22, .62, .95), 2.5).visible_glossy = False
    st.light("AREA", (-5, 5, 4), (.3, 1, 2.2), 380, (.22, .62, .95), 2.5).visible_glossy = False
    for i in range(3):
        dr.embers(ctx, (r.uniform(-1.5, 2), r.uniform(0, 2), .3 + i * .8), 40, i, (1, .62, .22))
    st.motes(260, ((-5, 5), (-4, 6), (0, 6)), .009, st.glow("dust", (1, .8, .5), 1.8), F, (.2, 0, .3))
    st.camera((-.1, -10.5, 2.4), (.2, 0, 2.4), ctx.move, ctx.amount, F, 34, (.2, .6, 2.2), 4.5)
    st.grade(bloom=.55, threshold=1.0, exposure=.5)


def giant_river(ctx):
    """Seventy million years ago: Deinocheirus itself, alive, foraging in the shallows of a warm river."""
    from scenes import fern
    F, r = ctx.frames, random.Random(ctx.seed)

    def h(x, y):
        bank = st.smooth((abs(x - .9 - 1.4 * math.sin(y * .11)) - 2.7) / 2.4)
        near = st.smooth((-1.3 - y + .7 * st.fbm(x, 0, 1.6, 3, 1)) / 1.1)
        return -.62 + max(near * .80, bank * (1.0 + .5 * st.fbm(x, y, 5, 4, 3))) + .05 * st.fbm(x, y, .8, 4, 7) + max(0, y - 24) * .06

    st.terrain("ground", 80, 260, h, st.surface("mud", (.055, .038, .020), (.17, .125, .070), (.55, .95), .9, .9, 11), (0, 24))
    # water: gentle ripples, deep green-gold
    m, n, b = st.material("river")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = (.020, .045, .036, 1), .06, .8
    co = n.add("ShaderNodeMapping", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": (1, .55, 1)})
    w = n.add("ShaderNodeTexNoise", {"Vector": co.outputs[0], "Scale": 1.5, "Detail": 5, "Distortion": .6}, noise_dimensions="4D")
    for f, val in ((0, 0), (F, F / ctx.fps * .35)):
        w.inputs["W"].default_value = val
        w.inputs["W"].keyframe_insert("default_value", frame=f)
    n.link(n.add("ShaderNodeBump", {"Height": w.outputs[0], "Strength": .32, "Distance": .14}).outputs[0], b.inputs["Normal"])
    st.mesh_obj("river", [(-40, -10, -.28), (40, -10, -.28), (40, 64, -.28), (-40, 64, -.28)], [(0, 1, 2, 3)], m, False)
    # plants
    leaf = [st.surface(f"rl{i}", d, l, (.45, .75), 2.5, .2) for i, (d, l) in enumerate((((.020, .060, .012), (.095, .18, .040)), ((.012, .038, .014), (.050, .115, .035))))]
    ferns = [dr.hide(fern(leaf[i % 2], r, 1.0, 10 + i)) for i in range(4)]
    reed = [dr.tuft(f"reed{i}", leaf[i % 2], 24, 1.15, .20, i + 5) for i in range(2)]
    for _ in range(300):
        x, y = r.uniform(-14, 14), r.uniform(-7, 30)
        z = h(x, y)
        if z > .02 and not (abs(x + .4) < 1.8 and y < -1):
            dr.copy(r.choice(ferns), (x, y, z - .03), (r.uniform(-.1, .1), 0, r.uniform(0, 6)), r.uniform(.5, 1.3))
    for _ in range(150):
        x, y = r.uniform(-8, 9), r.uniform(-1.4, 18)
        if -.48 < h(x, y) < .10 and not (abs(x - 1.0) < 2.1 and -1 < y < 6):
            o = dr.copy(r.choice(reed), (x, y, h(x, y) - .05), (0, 0, r.uniform(0, 6)), r.uniform(.6, 1.2))
            if r.random() < .35:
                dr.swing(o, ctx, .07, 1.7, x, 1, 5)
    bark = st.surface("rbark", (.035, .024, .015), (.14, .10, .065), (.8, 1), 3, 1, 9, bump_dist=.08)
    for x, y, tall in ((-5.4, 6, 7.5), (6.9, 5, 8), (-7.6, 12, 9), (8.6, 13, 9), (-5.8, 19, 8), (11, 20, 10), (-12, 9, 10), (5.8, 24, 9), (-10, 26, 11)):
        z, lean = h(x, y), r.uniform(-.7, .7)
        st.tube("trunk", [(x, y, z - .3), (x + lean * .2, y, z + tall * .35), (x + lean * .6, y, z + tall * .7), (x + lean, y, z + tall)], .26, bark, taper=lambda t: 1.2 - .5 * t)
        for k in range(2):
            o = dr.copy(r.choice(ferns), (x + lean, y, z + tall - .15 + .25 * k), (0, 0, r.uniform(0, 6)), r.uniform(3.0, 3.7) * (1 - .3 * k))
            dr.swing(o, ctx, .02, 1.2, x, 0, 6)
    # floating leaves
    pad = dr.hide(st.lathe("pad", [(0, 0), (.28, .004), (.30, .02)], leaf[0], 24))
    for _ in range(34):
        x, y = r.uniform(-3, 5), r.uniform(-.8, 12)
        if h(x, y) < -.36:
            dr.copy(pad, (x, y, -.272), (0, 0, 0), r.uniform(.4, 1.0))
    # the animal, and two more far upstream
    hidem = creature.hide("dhide", (.050, .042, .030), (.24, .145, .066), (.50, .40, .25), 1.7)
    plume = st.surface("plume", (.012, .075, .085), (.06, .28, .29), (.5, .8), 5, .2)
    for i, (x, y, rot, s) in enumerate(((1.35, 3.4, -56, 1.0), (-2.2, 19, 40, .85), (3.4, 25, -70, .95))):
        cr = creature.deinocheirus(hidem, plume)
        cr.rig.location, cr.rig.rotation_euler, cr.rig.scale = (x, y, h(x, y) - .02), (0, 0, math.radians(rot)), (s,) * 3
        creature.forage(cr, F, ctx.fps, i * 2.3, i == 0)
        if i == 0:
            for q in range(4):                                     # rings spreading from its legs
                o = st.lathe("ripple", [(1, 0), (1.03, .010), (1.06, 0)], m, 64)
                for f in range(0, F + 3, 3):
                    u = (f / ctx.fps * .42 + q / 4) % 1
                    k = .35 + 1.7 * u
                    o.location, o.scale = (x, y, -.279), (k, k, max(.01, 1.5 * (1 - u)))
                    o.keyframe_insert("location", frame=f)
                    o.keyframe_insert("scale", frame=f)
                for fc in o.animation_data.action.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"
    # dragonflies and drifting seeds
    wing, bodym = dr.glass("dwing", (.7, .95, 1), 1.6), st.glow("dbody", (.05, .55, .75), .7)
    for i in range(7):
        d = st.empty("dragonfly")
        st.tube("db", [(0, -.09, 0), (0, .02, 0), (0, .16, 0)], .012, bodym, d)
        for s in (-1, 1):
            for y0 in (-.03, .03):
                st.mesh_obj("dw", [(0, y0, .01), (s * .10, y0 - .025, .02), (s * .17, y0, .02), (s * .10, y0 + .025, .02)], [(0, 1, 2, 3)], wing, False, d).visible_shadow = False
        a, x, y, z = r.uniform(0, 6), r.uniform(-2.2, 2.2), r.uniform(-2.5, 2), r.uniform(.3, 1.9)
        for f in range(0, F + 3, 3):
            t = f / ctx.fps
            d.location = (x + .9 * math.sin(t * .9 + a), y + .5 * math.cos(t * .7 + a), z + .18 * math.sin(t * 2.3 + a))
            d.rotation_euler = (0, .2 * math.sin(t * 2 + a), a + .8 * math.sin(t * .9 + a))
            d.keyframe_insert("location", frame=f)
            d.keyframe_insert("rotation_euler", frame=f)
    st.motes(300, ((-6, 6), (-5, 10), (0, 5)), .010, st.glow("pollen", (1, .84, .52), 1.5), F, (.5, 0, .25))
    st.world_sky(24, 150, .13, .75)
    st.light("SUN", (-9, 4, 6.5), (0, 4, 1), 4.6, (1, .76, .48), .02)
    st.light("AREA", (5, -6, 6), (1, 3, 2), 520, (.60, .78, .95), 6)
    st.camera((-.8, -7.8, 1.8), (.5, 5, 2.5), ctx.move, ctx.amount, F, 28, (1, 3, 2.4), 5.6)
    st.grade((.52, .50, .40), 16, 130, .55, .45, 1.3, .22)


ALL = (arms_hall, desert_dig, fossil_shop, skeleton_assembly, giant_river)
