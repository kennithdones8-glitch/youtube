"""Eternal Flame Falls: a flame that burns behind a waterfall. The falls by day and lit at night, inside the grotto, the shale far below, a pot at the boil beside a cup of tea, and a hillside that has always burned. Built from real scanned rock."""
import math
import random

import dressing as dr
import scans as sc
import scenes_falls as fa
import scenes_hell as hl
import studio as st

TAU = math.tau
_get, _bump = fa._get, fa._bump
GX, GZ, GY = 1.50, 1.62, 3.0                              # the grotto mouth
AWAY = lambda x, y, d=1.3: math.hypot(x + 1.1, y + 2.5) > d


def _ravine(night):
    """Shale ravine: a curved wall of thin grey layers with a hollow low in it. Returns the ground height and the wall's depth."""
    rel = sc.heights("cliff_side")

    def face(x, z):
        y = 3.35 - .085 * max(0, abs(x - GX) - 1.3) ** 2 + .35 * st.fbm(x, z * .6, 2.6, 4, 5)
        y += .30 * fa._step(z + .35 * st.fbm(x, z, 1.8, 3, 8), .95, .9) - .30        # ledges: each course stands a little further back
        q = ((x - GX) / (1.02 + .18 * st.fbm(z, x, .8, 3, 2))) ** 2 + ((z - GZ) / (.92 + .14 * st.fbm(x, z, .7, 3, 4))) ** 2
        y += 1.35 * max(0, 1 - q) ** .5 - .16 * math.exp(-((q - 1.25) / .35) ** 2)   # the hollow and the lip round it
        return y - .55 * (rel(x * .22, z * .22) - .5)
    sc.cliff("shalewall", sc.bedrock("shale", val=.62 if night else .60, moss=.85, wet=(GX, 1.15)), (-5.8, 8.2), (-.6, 5.7), face, 520, 330)

    def h(x, y):
        w = 3.7 - .085 * max(0, abs(x - GX) - 1.3) ** 2 + .35 * st.fbm(x, 3, 2.6, 4, 5) + 1.0
        z = 5.35 * st.smooth((y - w) / .35) + .10 * max(0, y - w)
        z = z + .22 * st.fbm(x, y, 1.3, 5, 9)
        d = math.hypot((x - GX) / 1.9, (y - 1.9) / 1.35)
        z -= .55 * st.smooth((1.25 - d) / .5) + .32 * _bump(x, 0, 2.7 + .35 * math.sin(y), 0, .9) * st.smooth((2 - y) / 1.5) * st.smooth((y + 5.5) / 3)
        f = _bump(x, y, -1.1, -2.5, 1.4)
        return z * (1 - f) + .16 * f
    st.terrain("ravine", 34, 560, h, sc.ground("ravinefloor", -.12, .10, "cliff_side", .34, .8, (.62, .82, 1.1)), (1, 8))
    return h, face


def _fallwater(ctx, face, dens=.80):
    wm = fa._watermat(ctx, "ravinefall", 3.6, dens, (.84, .90, .94), (.16, .19, .20), (12, .36), .05)
    out = lambda x, z, d: min(face(x, z), face(x - .3, z), face(x + .3, z), face(GX + 1.25, z)) - d
    zs = (5.5, 4.9, 4.2, 3.5, 2.9, 2.3, 1.6, .9, .3, -.2)
    y0 = [out(GX, z, .10 + .05 * i) for i, z in enumerate(zs)]
    y0 = [min(q, min(y0[:i + 1])) for i, q in enumerate(y0)]                         # water never flows back into the wall
    fa._sheet([(GX + .04, 6.4, 5.55)] + [(GX + .04, y, z) for y, z in zip(y0, zs)], [.42, .46, .58, .74, .88, .98, 1.05, 1.08, 1.12, 1.16, 1.2], wm, 3, .10, cols=40)
    for dx, w, sd, a in ((-1.02, .26, 6, 1), (1.12, .22, 8, 2)):                    # threads that leave the main fall and spread
        fa._sheet([(GX + dx * min(1, .25 + .30 * i), out(GX + dx, z, .08) + .02, z) for i, z in enumerate(zs[a:])], [w * min(1, .10 + .28 * i) for i in range(len(zs) - a)], wm, sd, .07)


def flame_falls(ctx):
    """A small shale ravine in the woods: water slides down the ledges like a curtain, and in a hollow behind it, a real flame is burning. show=day: misty light. show=night: the flame lights the water from behind. show=out: night, and the hollow is dark."""
    F, r = ctx.frames, random.Random(35)
    show = ctx.p.get("show", "day")
    night, lit = show != "day", show != "out"
    look = "night" if night else "mist"
    sc.mood(look, (1.5, 3, 1.5), None, 1.0 if night else .85)
    h, face = _ravine(night)
    _fallwater(ctx, face, .60)
    if lit:
        g = GZ - .80
        sc.fire(ctx, [(GX - .06, GY + .45, g, 1.45), (GX + .36, GY + .50, g + .02, .95), (GX - .42, GY + .50, g + .03, .85), (GX + .1, GY + .30, g, .70)], 3, dim=1.0 if night else 1.5)
        hl._glowlamp(ctx, (GX, GY + .40, GZ - .25), 60 if night else 85, .22, 2, (1, .40, .10), .12)
        hl._glowlamp(ctx, (GX, GY - 1.0, GZ - .50), 60 if night else 30, .5, 5, (1, .42, .12), .12)
    sc.water(ctx, -.16, h, 14, (2.0, .2), (-.10, .7), ((GX, 2.3, 2.3),))
    sc.mist(ctx, (GX, 2.1, -.15), .8, .55, 8, .26)
    rk, wall = sc.rocks(), sc.face(.15, (.80, .84, .90), .35, .55)
    for x, y, z, yaw, k in ((-4.6, 1.2, -.7, 48, 1.15), (7.2, 1.0, -.7, -48, 1.15), (-7.6, -1.4, -.8, 66, 1.3), (9.6, -1.6, -.8, -66, 1.3)):
        sc.put(wall, (x, y, z), (0, 0, math.radians(yaw)), k)
    for x, y, k, i in ((-2.7, 1.5, .8, 0), (4.4, 1.5, .8, 3), (3.6, .5, .5, 2), (-3.4, -.1, .6, 4), (.15, 1.55, .36, 8), (3.0, 1.9, .5, 10), (4.8, -1.0, .55, 1), (.5, .7, .24, 11), (3.4, -1.7, .28, 7)):
        sc.put(rk[i], (x, y, h(x, y) - .12 * k), (0, 0, r.uniform(0, 6.3)), k)
    slab, = sc.load("namaqualand_boulders_01", ["namaqualand_boulders_01_b_LOD1"])
    sc.tint(slab, (.72, .80, .92), .15, .50, -.05)
    sc.scatter(r, [slab], 60, lambda r: (lambda x, y: (x, y) if AWAY(x, y, 1.1) and abs(x - GX) > .5 else None)(r.uniform(-3.6, 5.2), r.uniform(-1.6, 2.4)), h, (.35, 1.2), .03, .15)
    sc.scatter(r, rk, 130, lambda r: (lambda x, y: (x, y) if AWAY(x, y, .9) else None)(r.uniform(-3.5, 5.5), r.uniform(-4, 2.2)), h, (.03, .11), .02, .3)
    sc.woods(r, 70, (-10, 13), (5.6, 20), h, lambda x, y, z: z > 4.6 and abs(x - GX) > 1.0, (.34, .62))
    sc.woods(r, 6, (-9, -5.0), (-1, 5), h, lambda x, y, z: True, (.36, .55))
    sc.woods(r, 6, (7.4, 11), (-1, 5), h, lambda x, y, z: True, (.36, .55))
    fern, grass = sc.green()
    small = sc.firs()[2]
    bank = lambda r: (lambda x, y: (x, y) if AWAY(x, y) and h(x, y) > .02 and math.hypot(x - GX, y - 2) > 1.7 else None)(r.uniform(-4.6, 5.8), r.uniform(-4.6, 2.6))
    sc.scatter(r, fern, 150, bank, h, (.45, 1.05), .02, .2)
    sc.scatter(r, grass, 520, bank, h, (.6, 1.2))
    for i in range(46):                                      # ferns rooted in the ledges and along the rim
        x, z = r.uniform(-4, 7), r.choice((r.uniform(1.2, 5.2), 5.45))
        if abs(x - GX) > 1.35:
            sc.put(fern[i % 4], (x, face(x, z) + .02, z), (r.uniform(.3, .8), 0, r.uniform(-.8, .8)), r.uniform(.4, .8))
    sc.scatter(r, small, 14, lambda r: (lambda x: (x, r.uniform(5.2, 6.4)) if abs(x - GX) > .9 else None)(r.uniform(-5, 8)), h, (.18, .34), .05)
    log, = sc.load("dead_tree_trunk_02", ["dead_tree_trunk_02_LOD2"])
    sc.tint(log, (.85, .85, .80), .8, .7)
    sc.put(log, (4.1, -.2, h(4.1, -.2) + .22), (.05, .08, 2.5), .75)
    sc.sway(ctx)
    if night:
        for p, t, e, c, w in (((-3.8, -4.8, 4.8), (.2, .6, 1), 60, (.60, .74, 1), 3), ((.4, 1.2, 7.8), (GX, 3.4, 2.4), 90, (.56, .74, 1), 2.4)):
            q = st.light("AREA", p, t, e, c, w)
            q.visible_glossy = q.visible_camera = False
    st.camera((-.5, -8.0, 2.8), (.30, 1.7, 2.45), ctx.move, ctx.amount, F, 29, (1.4, 2.6, 1.8), 6)
    sc.finish(look, .8, -.10 if not night else -.40)


def flame_inside(ctx):
    """Inside the hollow, looking out: the flame dances on bare rock, and beyond it the falling water shines like glass."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(8)
    sc.mood("mist", (1.2, 8, 2), None, .55)
    rock = sc.bedrock("grottoshale", scale=.20, sat=.16, val=.58, cool=(1, .97, .94))
    rel = sc.heights("cliff_side")
    A, v, M = 260, [], []
    rings = ((10.0, -9.5), (7.4, -4.0), (5.3, 0.5), (4.1, 3.2), (3.45, 5.0), (3.5, 6.0), (4.6, 6.8), (13, 7.4))
    for (R0, y0), (R1, y1) in zip(rings, rings[1:]):
        for q in range(26):
            u = q / 26
            M.append((R0 + (R1 - R0) * u, y0 + (y1 - y0) * u))
    for R, y in M:                                            # a mouth of stacked ledges with the day outside
        for i in range(A):
            a = TAU * i / A
            q = R * (1 + .20 * st.fbm(math.cos(a) * 1.8, math.sin(a) * 1.8 + y * .25, 1, 5, 4))
            z = 2.7 + q * .90 * math.sin(a)
            z = fa._step(z, .55, .8) * .5 + z * .5
            q -= .50 * (rel(y * .20 + .3, z * .20) - .5)
            v.append((1.1 + q * .92 * math.cos(a), y, max(z, -.35)))
    st.mesh_obj("mouth", v, [(j * A + i, j * A + (i + 1) % A, (j + 1) * A + (i + 1) % A, (j + 1) * A + i) for j in range(len(M) - 1) for i in range(A)], rock, True)

    def h(x, y):
        z = .22 * st.fbm(x, y, 1.3, 6, 3)
        z = fa._step(z + .42 * _bump(x, y, 1.5, 2.6, 1.7), .16, .9) * .8 + z * .2
        z -= .9 * st.smooth((y - 5.8) / 2.5)
        return z * (1 - _bump(x, y, -1.1, -2.5, 1.5)) + .02 * st.fbm(x, y, .3, 4, 3)
    st.terrain("floor", 26, 520, h, sc.bedrock("grottofloor", "dark_rock", .24, .8, 1.35, (1, .97, .94), wet=(GX, .2)), (0, 2))
    slab, b2 = sc.load("namaqualand_boulders_01", ["namaqualand_boulders_01_b_LOD1", "namaqualand_boulders_01_a_LOD1"])
    sc.tint(slab, (.86, .84, .86), .30, .45)
    sc.tint(b2, (.86, .84, .86), .30, .45)
    ring = 11
    for i in range(ring):                                     # broken stone round the fire
        a = TAU * i / ring
        sc.put((slab, b2)[i % 2], (1.5 + 1.15 * math.cos(a), 2.6 + .8 * math.sin(a), h(1.5 + 1.15 * math.cos(a), 2.6 + .8 * math.sin(a)) - .05), (0, 0, a * 2), r.uniform(.7, 1.15))
    sc.scatter(r, [slab, b2], 110, lambda r: (lambda x, y: (x, y) if AWAY(x, y, 1.1) and math.hypot(x - 1.5, y - 2.6) > 1.3 else None)(r.uniform(-4.4, 6), r.uniform(-4.5, 5.6)), h, (.12, .9), .03, .3)
    for x, y, k in ((-3.2, 1.8, 2.6), (4.9, 1.4, 2.8), (-3.8, -.6, 2.0), (5.2, -1.2, 1.9), (4.0, 4.2, 2.0), (-2.4, 4.3, 1.8)):
        sc.put((slab, b2)[k > 2.2], (x, y, h(x, y) - .1), (0, 0, r.uniform(0, 6)), k)
    z0 = h(1.5, 2.5)
    sc.fire(ctx, [(1.5, 2.55, z0, 2.3), (2.0, 2.7, z0, 1.45), (1.0, 2.75, z0, 1.35), (1.6, 2.2, z0, .85), (2.35, 2.4, z0, .65), (.75, 2.4, z0, .6)], 5, dim=.85)
    hl._glowlamp(ctx, (1.5, 2.3, 1.1), 330, .45, 1, (1, .46, .15), .10)
    hl._glowlamp(ctx, (1.2, .9, 2.4), 110, 1.0, 4, (1, .52, .20), .10)
    # the curtain, and the ravine beyond it
    out = lambda x, y: -1.0 + 1.6 * st.smooth((y - 13) / 6) + .3 * st.fbm(x, y, 2, 4, 3) + 3.2 * st.smooth((abs(x - 1.1) - 3.0) / 4)
    st.terrain("beyond", 40, 160, out, sc.ground("beyondfloor", -3, .1), (1, 28))
    sc.woods(r, 90, (-9, 11), (13, 32), out, lambda x, y, z: abs(x - 1.1) > .9, (.40, .75), 20)
    wm = fa._watermat(ctx, "curtain", 5.0, .62, (.80, .90, .98), (.16, .26, .30), (5.0, .20), .22)
    for y, w, sd in ((6.9, 4.4, 2), (7.4, 4.8, 9)):
        fa._sheet([(1.1, y, 9), (1.1, y, 5), (1.1, y - .1, 2.5), (1.1, y - .15, -1.4)], [w] * 4, wm, sd, .25, cols=70)
    sc.mist(ctx, (1.1, 6.6, -.6), 1.8, 1.0, 8, .30)
    q = st.light("AREA", (1.1, 9.4, 5.2), (1.1, 0, .4), 1050, (.72, .86, 1), 5)
    q.visible_camera = False
    drop = dr.hide(dr.ball("drip", 1, st.glow("dropglow", (.90, .95, 1), 1.0), (0, 0, 0), None, 1, 8))
    for i in range(22):                                      # drips from the roof
        x, y, ph, sp = r.uniform(-2, 4.5), r.uniform(3.0, 6), r.random(), r.uniform(.5, .9)
        o = dr.copy(drop, (x, y, 5), (0, 0, 0), .02)
        for f in range(0, F + 2, 2):
            u = (f / fps * sp + ph) % 1
            o.location.z = 5.6 - 5.6 * u * u
            o.scale = (.008, .008, .016 + .08 * u)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    dr.embers(ctx, (1.5, 2.5, z0 + .8), 22, 3)
    sc.sway(ctx)
    for p, t, e, c, w in (((-3.6, -4.6, 4.4), (0, 0, .8), 110, (1, .78, .56), 2.2), ((4.2, -4.0, 4.8), (1, 1.6, .8), 90, (.56, .72, 1), 2.6)):
        q = st.light("AREA", p, t, e, c, w)
        q.visible_glossy = q.visible_camera = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 28, (1.5, 2.5, 1.6), 5)
    st.grade((.50, .60, .62), 13, 40, .45, .55, 1.1, .30, .6)


def flame_deep(ctx):
    """Far underground, a cut through dark shale: thin layers bent and split by a fault, and beads of glowing gas creeping up the cracks toward a spark of light at the top."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(400)
    st.world_color((.012, .010, .012), .5)
    rel = sc.heights("cliff_side")
    # a wall in relief: layers step in and out, broken and offset across the fault
    FX = lambda z: 1.3 + .42 * (z - 3) * .55 + .25 * math.sin(z * 1.3) + .10 * st.fbm(z, 1, .5, 3, 6)
    slip = lambda x, z: (.85 if x > FX(z) else 0) + .16 * x + .45 * st.fbm(x, z * .3, 5, 3, 2)

    def face(x, z):
        g = math.exp(-((x - FX(z)) / .14) ** 2)
        return 4.6 - .95 * (rel(x * .20, (z + slip(x, z)) * .20) - .5) - .35 * st.fbm(x, z, 1.6, 4, 3) - .05 * abs(x - 1) ** 1.6 + 1.0 * g
    sc.cliff("strata", sc.bedrock("deepshale", scale=.20, sat=.24, val=.60, cool=(1, .96, .92), shift="slip"), (-7, 8.5), (-.5, 11.5), face, 560, 440, ("slip", slip))
    h = lambda x, y: (.16 * st.fbm(x, y, 1.2, 6, 3) + .10 * st.fbm(x, y, .4, 4, 5)) * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("floor", 24, 420, h, sc.bedrock("deepfloor", "dark_rock", .24, .8, 1.3, (1, .96, .92)), (0, 0))
    slab, b2 = sc.load("namaqualand_boulders_01", ["namaqualand_boulders_01_b_LOD1", "namaqualand_boulders_01_a_LOD1"])
    for q in (slab, b2):
        sc.tint(q, (.92, .86, .80), .40, .45)
    sc.scatter(r, [slab, b2], 150, lambda r: (lambda x, y: (x, y) if AWAY(x, y, 1.15) else None)(r.uniform(-5, 6.5), r.uniform(-4.5, 4.2)), h, (.10, .9), .03, .3)
    for x, y, k in ((-3.0, 2.6, 2.6), (4.6, 2.4, 2.8), (-3.8, .4, 2.0), (5.2, -.4, 2.0), (3.2, 3.2, 1.6), (-.4, 3.4, 1.5)):
        sc.put((slab, b2)[k > 2.2], (x, y, h(x, y) - .1), (0, 0, r.uniform(0, 6)), k)
    # gas: beads that join the fault from the sides and climb it
    gas = [st.glow("gasbead%d" % i, c, s) for i, (c, s) in enumerate((((.10, .40, 1), 2.2), ((.22, .62, 1), 1.8), ((1, .50, .14), 2.4)))]
    bead = [dr.hide(dr.ball("bead", 1, g, (0, 0, 0), None, 1, 14)) for g in gas]
    for i in range(420):
        z0, sd, ph, sp, s = r.uniform(-.2, 4.6), r.choice((-1, 1)), r.random(), r.uniform(.10, .17), r.uniform(.008, .034)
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
    for z in (.6, 1.5, 2.4, 3.3, 4.2, 5.1, 6.0, 6.9, 7.8, 8.7):
        q = st.light("POINT", (FX(z), 4.35, z), (0, 0, 0), 15, (.22, .55, 1), .12)
        q.visible_camera = q.visible_glossy = False
    q = st.light("SPOT", (FX(8) + .2, 3.0, 9.4), (FX(4), 3.8, 3), 1500, (1, .60, .26), .4)
    q.data.spot_size, q.data.spot_blend, q.visible_camera = .7, .9, False
    st.light("AREA", (-3.6, -4.6, 5.2), (.4, 4, 3), 900, (1, .78, .56), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -3.0, 5.6), (1.4, 4.2, 3), 700, (.46, .62, 1), 2.6).visible_glossy = False
    st.motes(70, ((-3, 5), (-1, 4), (.3, 6)), .006, st.glow("rockdust", (1, .84, .64), 1.6), F, (.02, 0, .03), 5)
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.75), ctx.move, ctx.amount, F, 28, (1.4, 3.6, 2.8), 6)
    st.grade(bloom=.7, threshold=1.0, exposure=.16)


def flame_tea(ctx):
    """A geologist's camp at sunset: a brass pot at a rolling boil over the fire, and on a boulder beside it a cup of tea that is only warm."""
    F, r = ctx.frames, random.Random(100)
    sc.mood("gold", (1.5, 2, 0), None, .9)
    PX, PY = 2.35, .85                                        # the fire
    h = lambda x, y: (.16 * st.fbm(x, y, 1.9, 6, 2) + .02 * st.fbm(x, y, .4, 4, 4)) * (1 - _bump(x, y, -1.1, -2.5, 1.5)) * (1 - _bump(x, y, PX, PY, 1.2)) + 2.2 * st.smooth((y - 11) / 12)
    st.terrain("clearing", 60, 520, h, sc.ground("campfloor", -3, .06), (0, 22))
    pit, = sc.load("stone_fire_pit", ["stone_fire_pit"])
    sc.put(pit, (PX, PY, .26), (0, 0, .4), (1.36, 1.36, 1.15))
    br = sc.load("dry_branches_medium_01", ["dry_branches_medium_01_a", "dry_branches_medium_01_b", "dry_branches_medium_01_c"])
    sc.tint(br[0], (.50, .42, .38), .7, .5)
    for i in range(11):                                       # firewood, leaning in
        a = TAU * i / 11 + .2
        sc.put(br[i % 3], (PX + .34 * math.cos(a), PY + .34 * math.sin(a), .30 + .05 * (i % 3)), (-.42, 0, a + math.pi / 2), .62)
    rk = sc.rocks(None)
    for i in range(3):                                        # three stones carry the pot
        a = TAU * i / 3 + .5
        sc.put(rk[6 + i * 2], (PX + .52 * math.cos(a), PY + .52 * math.sin(a), .22), (0, 0, a), .62)
    pot, lid = sc.load("brass_pot_01", ["brass_pot_01", "brass_pot_01_lid"])
    PZ, PK = .86, 3.3
    sc.put(pot, (PX, PY, PZ), (0, 0, .3), PK)
    L = sc.put(lid, (PX, PY, PZ + .24 * PK), (0, 0, .3), PK)
    for f in range(0, F + 1):                                 # the lid rattles
        L.location.z = PZ + .24 * PK + .030 * abs(math.sin(f * 1.7)) * (.6 + .4 * math.sin(f * .31))
        L.rotation_euler = (.045 * math.sin(f * 1.3), .055 * math.sin(f * 1.9), .3)
        L.keyframe_insert("location", frame=f)
        L.keyframe_insert("rotation_euler", frame=f)
    sc.fire(ctx, [(PX, PY - .35, .26, 1.05), (PX - .42, PY - .10, .26, 1.0), (PX + .44, PY - .10, .26, .95), (PX - .20, PY - .42, .24, .66), (PX + .25, PY - .42, .24, .70), (PX, PY + .4, .3, 1.2)], 6, 1.1, 0, .9)
    hl._glowlamp(ctx, (PX, PY - .30, .55), 60, .25, 1, (1, .42, .12), .12)
    sc.steam(ctx, (PX - .30, PY - .30, PZ + .24 * PK), 4, .9, 2.3, .42, 3, -.10)
    sc.steam(ctx, (PX + .36, PY - .20, PZ + .24 * PK), 3, .8, 2.0, .36, 8, .16)
    # the boulder with the tea on it
    slab, b2 = sc.load("namaqualand_boulders_01", ["namaqualand_boulders_01_b_LOD1", "namaqualand_boulders_01_a_LOD1"])
    for q in (slab, b2):
        sc.tint(q, (.90, .90, .92), .6, .62)
    BX, BY = .72, -.75
    sc.put(slab, (BX, BY, -.05), (0, 0, 1.45), (3.0, 2.6, 3.4))
    cup, sau = sc.load("tea_set_01", ["tea_set_01_cup_small_01", "tea_set_01_saucer_circular_04"])
    K, T = 4.4, sc.top(BX, BY, 3) + .01
    sc.put(sau, (BX, BY, T), (0, 0, 0), K)
    sc.put(cup, (BX, BY, T + .008 * K), (0, 0, -.9), K)
    st.lathe("tea", [(0, 0), (.040 * K, 0)], _get("teabrown", (.14, .040, .010), (.26, .090, .022), (.03, .08), 1, .02), 40).location = (BX, BY, T + .058 * K)
    sc.steam(ctx, (BX, BY - .02, T + .062 * K), 2, .55, .75, .20, 5, .10)
    # a broken slab of shale, the hammer that split it, a lantern, notes
    sh = sc.bedrock("handshale", scale=.9, sat=.15, val=.42, cool=(.90, .95, 1))
    for i in range(6):
        s, k = .46 - .02 * i, 11
        rim = [(s * r.uniform(.86, 1.08) * math.cos(TAU * q / k), .68 * s * r.uniform(.86, 1.08) * math.sin(TAU * q / k)) for q in range(k)]
        x, y, z = 1.62, -1.35, h(1.62, -1.35) + .02 + .055 * i
        st.mesh_obj("slab", [(x + a, y + b, z) for a, b in rim] + [(x + a * .98, y + b * .98, z + .050) for a, b in rim], [(q, (q + 1) % k, k + (q + 1) % k, k + q) for q in range(k)] + [tuple(range(k, 2 * k))], sh, False)
    ham, = sc.load("cross_pein_hammer", ["cross_pein_hammer"])
    sc.put(ham, (1.98, -1.62, h(1.9, -1.5) + .36), (0, 1.80, .15), 3.0)
    lan, gl = sc.load("Lantern_01", ["Lantern_01", "Lantern_01_glass"])
    sc.put(b2, (3.75, -.55, -.06), (0, 0, .6), (2.0, 1.7, 2.2))
    LZ = sc.top(3.75, -.55, 3)
    for q in (lan, gl):
        sc.put(q, (3.75, -.55, LZ), (0, 0, .4), 3.1)
    sc.fire(ctx, [(3.75, -.55, LZ + .072 * 3.1, .16)], 9, .8, 0, 1.2)
    hl._glowlamp(ctx, (3.75, -.75, LZ + .3), 5, .08, 3, (1, .56, .20), .06)
    note, = sc.load("binder_notebook", ["binder_notebook"])
    sc.put(note, (2.75, -1.75, h(2.75, -1.75) + .03), (0, 0, -.35), 3.0)
    log, = sc.load("dead_tree_trunk_02", ["dead_tree_trunk_02_LOD2"])
    sc.tint(log, (.85, .85, .80), .8, .7)
    sc.put(log, (3.2, 3.3, .32), (0, .04, .25), 1.0)
    clear = lambda x, y: AWAY(x, y, 1.25) and math.hypot(x - PX, y - PY) > 1.35 and not (.0 < x < 3.6 and -2.4 < y < 0)
    for x, y, k, i in ((-3.4, 1.8, .9, 0), (-4.2, -.2, .7, 3), (5.4, 1.6, .9, 4), (.2, 3.4, .5, 9), (5.0, -1.6, .5, 1)):
        sc.put(rk[i], (x, y, h(x, y) - .1 * k), (0, 0, r.uniform(0, 6.3)), k)
    sc.woods(r, 150, (-14, 17), (5.0, 34), h, lambda x, y, z: abs(x - 1) > 1.5 or y > 16, (.42, .74), 14)
    fern, grass = sc.green()
    spot = lambda r: (lambda x, y: (x, y) if clear(x, y) else None)(r.uniform(-5, 6.5), r.uniform(-4.6, 7))
    sc.scatter(r, rk, 140, lambda r: (lambda p: p if p and p[1] < 3 else None)(spot(r)), h, (.03, .10), .02, .3)
    sc.scatter(r, fern, 170, lambda r: (lambda p: p if p and math.hypot(p[0] - PX, p[1] - PY) > 2.2 else None)(spot(r)), h, (.45, 1.1), .02, .2)
    sc.scatter(r, grass, 620, lambda r: (lambda p: p if p and p[1] < 4 else None)(spot(r)), h, (.6, 1.2))
    sc.scatter(r, sc.firs()[2], 22, lambda r: (lambda x, y: (x, y) if abs(x - 1) > 2.5 else None)(r.uniform(-8, 11), r.uniform(4, 12)), h, (.22, .5), .05)
    dr.embers(ctx, (PX, PY - .3, 1.0), 24, 3)
    sc.sway(ctx)
    st.light("AREA", (4.6, -4.4, 5.0), (1.5, .5, .8), 200, (.62, .78, 1), 3).visible_glossy = False
    st.camera((-.5, -7.2, 2.7), (.45, 1.5, 1.60), ctx.move, ctx.amount, F, 30, (1.5, -.4, 1.2), 4.5)
    sc.finish("gold", .8)


def flame_hill(ctx):
    """Night on a bare hillside where gas has burned for longer than anyone remembers: a long low wall of fire under the last blue of the sky."""
    F, r = ctx.frames, random.Random(66)
    sc.mood("night", (1.5, 6, 0), None, .26, 9)
    edge = lambda x: 5.3 + .7 * math.sin(x * .5) + .7 * st.fbm(x, 0, 2, 5, 3)
    rel = sc.heights("dark_rock")

    def h(x, y):
        w = edge(x)
        z = 1.35 * st.smooth((y - w) / .9) + 4.6 * st.smooth((y - w - .4) / 10) + 1.0 * st.fbm(x, y, 4, 5, 2) * st.smooth((y - w) / 3)
        return z + (.16 * st.fbm(x, y, 1.6, 6, 5) + .10 * (rel(x * .25, y * .25) - .5)) * (1 - _bump(x, y, -1.1, -2.5, 1.6))
    m, n, b = st.material("scorched")                        # dry earth, burnt black along the fire
    pos = n.add("ShaderNodeNewGeometry").outputs["Position"]
    c1, r1, d1 = sc.photo(n, "dry_ground_rocks", .34)
    c2, r2, d2 = sc.photo(n, "burned_ground_01", .40, .6)
    y = n.add("ShaderNodeSeparateXYZ", {0: pos}).outputs[1]
    k = sc._ramp(n, n.math("ADD", n.math("ABSOLUTE", n.math("SUBTRACT", y, 5.4)), n.math("MULTIPLY", n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": 1.1, "Detail": 7}).outputs[0], 2.2)), 2.0, 3.2, 1, 0)
    n.link(sc._mix(n, k, sc._mul(n, c1, (.62, .52, .46)), sc._mul(n, c2, (.60, .55, .52))), b.inputs["Base Color"])
    n.link(sc._mix(n, k, r1, r2), b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": sc._mix(n, k, d1, d2), "Strength": 1.0, "Distance": .12}).outputs[0], b.inputs["Normal"])
    st.terrain("hill", 60, 640, h, m, (0, 22))
    slab, b2 = sc.load("namaqualand_boulders_01", ["namaqualand_boulders_01_b_LOD1", "namaqualand_boulders_01_a_LOD1"])
    small = sc.load("namaqualand_rocks_01", [f"namaqualand_rocks_01_{q}_LOD2" for q in "abcd"])
    for q in (slab, b2, small[0]):
        sc.tint(q, (.84, .78, .74), .45, .42)
    spots = []
    for i in range(44):
        x = -5.6 + 13.0 * i / 43 + r.uniform(-.12, .12)
        w = edge(x) + .05 + r.uniform(-.10, .25)
        spots.append((x, w, h(x, w) - .06, r.uniform(.55, 1.25) * (1.35 if .2 < x < 3.4 else .85)))
    sc.fire(ctx, spots, 9, 1.15, .15, .8)
    for i, x in enumerate((-4.2, -1.8, .6, 2.4, 4.4, 6.6)):
        hl._glowlamp(ctx, (x, edge(x) - .7, 1.0), 170, .6, i, (1, .42, .12), .10)
    for i in range(46):                                      # stones along the foot of the flames
        x = r.uniform(-6, 7.5)
        y = edge(x) - r.uniform(.15, 1.0)
        sc.put((slab, b2)[i % 2], (x, y, h(x, y) - .04), (r.uniform(-.2, .2), r.uniform(-.2, .2), r.uniform(0, 6)), r.uniform(.35, 1.2))
    for x, y, k in ((-3.3, 2.6, 3.0), (5.2, 2.2, 3.2), (-4.4, .2, 2.4), (5.0, -.9, 1.8), (3.6, 3.4, 1.8), (-1.9, 3.6, 1.5)):
        sc.put((slab, b2)[k > 2.2], (x, y, h(x, y) - .12), (0, 0, r.uniform(0, 6)), k)
    open_ = lambda r: (lambda x, y: (x, y) if AWAY(x, y, 1.0) and y < edge(x) - .4 else None)(r.uniform(-6, 7), r.uniform(-4.6, 5))
    sc.scatter(r, small, 420, open_, h, (.25, 1.3), .01, .4)
    sc.scatter(r, [slab, b2], 60, lambda r: (lambda x: (x, r.uniform(7.5, 15)))(r.uniform(-9, 11)), h, (.8, 3.2), .1)
    fern, grass = sc.green()
    sc.scatter(r, grass, 330, lambda r: (lambda p: p if p and p[1] < 3 and AWAY(*p) else None)(open_(r)), h, (.5, 1.1))
    sc.scatter(r, grass, 160, lambda r: (r.uniform(-8, 10), r.uniform(7.2, 11)), h, (.9, 1.6))
    dr.embers(ctx, (1.6, 5.2, 1.0), 70, 4)
    sc.sway(ctx)
    for p, t, e, c, w in (((-3.8, -4.8, 4.6), (.2, .4, .8), 90, (1, .70, .46), 2.6), ((4.8, -4.2, 5.4), (1.4, 2.5, 1), 90, (.40, .56, 1), 3.2)):
        q = st.light("AREA", p, t, e, c, w)
        q.visible_glossy = q.visible_camera = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 29, (1.5, 4.4, 1.4), 6)
    sc.finish("night", .55, -.35)


ALL = (flame_falls, flame_inside, flame_deep, flame_tea, flame_hill)
WARM = ((1, .74, .48), (.46, .60, 1), .9)
SETS = {
    "flame_falls": dict(hero=(1.4, 2.6, 1.8), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.4, 2.8, 2.0), outfit="none", act="amazed", cam=((-.5, -8.0, 2.8), (.30, 1.7, 2.45), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=((1, .88, .72), (.54, .70, 1), .9)),
    "flame_inside": dict(hero=(1.5, 2.5, 1.6), at=(-1.15, -2.4, 0), scale=.80, yaw=28, look=(1.5, 2.5, 1.8), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.45), 28), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=WARM),
    "flame_deep": dict(hero=(1.4, 3.6, 2.6), at=(-1.15, -2.4, 0), scale=.80, yaw=28, look=(1.4, 3.6, 3.6), outfit="none", act="point", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.75), 28), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=WARM),
    "flame_tea": dict(hero=(1.38, -.1, 1.15), at=(-1.15, -2.1, None), scale=.80, yaw=28, look=(1.6, 0, 1.2), outfit="none", act="lean_in", cam=((-.5, -7.2, 2.7), (.45, 1.5, 1.60), 30), calm=.35, front=dict(at=(-.85, -2.6, None), yaw=0), light=WARM),
    "flame_hill": dict(hero=(1.5, 4.6, 1.4), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.5, 4.6, 1.8), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.45), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=WARM),
}
