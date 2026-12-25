"""Naica, Mexico: the mine tunnel, the cave of giant crystals, the hot water that grew them, the ages passing overhead, and the sleepers inside."""
import math
import random

import bpy
from mathutils import Matrix, Vector, noise

import dressing as dr
import scenes_astrocat as ac
import scenes_ghost as gs
import scenes_hoax as hoax
import scenes_sky as sky
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau


def _selenite(name="selenite", tint=(.62, .72, .82), inner=.10, deep=(.16, .28, .46)):
    """Milky, moon-pale gypsum: light soaks in, long inner veils, a wet shine."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    veil = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (2.6, 2.6, .30)}).outputs[0], "Scale": 1.6, "Detail": 9, "Roughness": .62, "Distortion": .7}).outputs[0]
    col = n.ramp(veil, [(.28, deep), (.50, tint), (.70, (.92, .93, .92))])
    n.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .22, .9, .06
    n.link(n.add("ShaderNodeBump", {"Height": n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (9, 9, .35)}).outputs[0], "Scale": 2, "Detail": 5}).outputs[0], "Strength": .35, "Distance": .03}).outputs[0], b.inputs["Normal"])
    n.link(col, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = inner
    t = n.add("ShaderNodeBsdfTranslucent", {"Color": col}).outputs[0]
    n.link(n.add("ShaderNodeMixShader", {0: .46, 1: b.outputs[0], 2: t}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def _beam(p, q, r, seed, mat, parent=None):
    """One long flat-sided crystal from p to q, with chisel ends."""
    R = random.Random(seed)
    p, q = Vector(p), Vector(q)
    L = (q - p).length
    k = 6
    flat = R.uniform(.55, .8)
    ang = [0, 1.15, 1.9, math.pi, math.pi + 1.2, math.pi + 1.95]
    ring = [Vector((r * math.cos(a), r * flat * math.sin(a), 0)) for a in ang]
    slope = R.uniform(-.9, .9)
    v = [tuple(c * .88 + Vector((0, 0, 0))) for c in ring] + [tuple(c + Vector((0, 0, L * .06))) for c in ring] + [tuple(c * .97 + Vector((0, 0, L - r * 1.3 + c.x * slope))) for c in ring]
    v += [(-r * .42, 0, L - r * .15 - r * .3 * slope), (r * .42, 0, L)]
    f = [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [(k + i, k + (i + 1) % k, 2 * k + (i + 1) % k, 2 * k + i) for i in range(k)]
    a, b, t = 3 * k, 3 * k + 1, 2 * k
    f += [(t, t + 1, b), (t + 1, t + 2, a, b), (t + 2, t + 3, a), (t + 3, t + 4, a), (t + 4, t + 5, b, a), (t + 5, t, b)]
    o = st.mesh_obj("beam", v, f, mat, False, parent)
    w = o.modifiers.new("b", "BEVEL")
    w.width, w.segments = min(.03, r * .10), 2
    o.location = p
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (q - p).to_track_quat("Z", "Y") @ Matrix.Rotation(R.uniform(0, TAU), 3, "Z").to_quaternion()
    return o


def _caverock(name="caverock", dark=(.050, .034, .026), light=(.215, .140, .095)):
    return st.surface(name, dark, light, (.55, .85), .7, .9, 6, detail=12, bump_dist=.12)


def _cavern(mat, seed=1, rx=8.6, ry=17, rz=8.6, cy=5):
    """A rough hollow in the rock, seen from inside."""
    v, f, N, M = [], [], 130, 60
    for j in range(M + 1):
        th = math.pi * .56 * j / M
        for i in range(N):
            a = TAU * i / N
            d = Vector((math.sin(th) * math.cos(a), math.sin(th) * math.sin(a), math.cos(th)))
            k = 1 + .20 * noise.fractal(d * 2.3 + Vector((seed, 0, 0)), 1, 2, 7) - .05 * abs(noise.noise(d * 7 + Vector((0, seed, 0))))
            v.append((d.x * rx * k, cy + d.y * ry * k, d.z * rz * k))
    for j in range(M):
        for i in range(N):
            f.append((j * N + i, (j + 1) * N + i, (j + 1) * N + (i + 1) % N, j * N + (i + 1) % N))
    return st.mesh_obj("cavern", v, f, mat)


def _miner(loc, yaw, seed=0, k=1.0, arms=((.5, .9), (.5, .9)), lamp=True):
    M = sun._folk()
    over = [st.surface("overall%d" % i, a, b, (.8, .95), 3, .5, 24) for i, (a, b) in enumerate((((.030, .055, .100), (.075, .125, .215)), ((.19, .075, .020), (.42, .185, .055))))][seed % 2]
    hard = st.surface("hardhat", (.52, .36, .03), (.80, .60, .08), (.18, .3), 3, .1)
    g, h = sun._man(loc, yaw, over, over, M["skin"], M["hat"], k, arms)
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    st.lathe("hardhat", [(0, .145), (.07, .135), (.125, .085), (.145, .0), (.185, -.015), (.18, -.025), (0, -.01)], hard, 32, g).location = (0, -.02, 1.775)
    st.box("vest", (.40, .02, .05), (0, -.185, 1.22), st.glow("vest", (.75, 1, .25), .9), .008, parent=g)
    if lamp:
        dr.ball("caplamp", .030, st.glow("caplamp", (1, .95, .82), 30), (0, -.165, 1.86), g, 1, 14)
    return g, h


def mine_break(ctx):
    """The year 2000, a thousand feet down: two miners have just broken through a wall, and something is shining on the other side."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2000)
    st.world_color((.006, .005, .005), 1)
    rock = _caverock("minerock", (.036, .028, .024), (.165, .120, .092))
    HX, HY, HZ, HR = 1.55, 5.6, 2.15, 1.55

    def shell(a, y):                                       # tunnel: arched walls, open toward us
        x, z = 4.3 * math.cos(a), 5.5 * math.sin(a)
        k = 1 + .10 * noise.fractal(Vector((x * .55, y * .55, z * .55)), 1, 2, 7) + .05 * abs(noise.noise(Vector((x * 2, y * 2, z * 2))))
        return (x * k, y, z * k)
    N, M = 90, 110
    v = [shell(math.pi * (1.08 * i / N - .04), -9 + 15.2 * j / M) for j in range(M + 1) for i in range(N + 1)]
    st.mesh_obj("tunnel", v, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(M) for i in range(N)], rock)
    # end wall with a ragged hole
    G = 150
    idx, v, f = {}, [], []

    def inside(x, z):
        a = math.atan2(z - HZ, x - HX)
        return math.hypot(x - HX, (z - HZ) * .92) < HR * (1 + .22 * noise.noise(Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, 5))) + .10 * noise.noise(Vector((math.cos(a) * 7, math.sin(a) * 7, 2))))
    for j in range(G):
        for i in range(G):
            x, z = -5.4 + 10.8 * i / (G - 1), -.4 + 7.2 * j / (G - 1)
            if not inside(x, z):
                d = math.hypot(x - HX, z - HZ) - HR
                idx[(i, j)] = len(v)
                v.append((x, HY + .45 * noise.fractal(Vector((x * .8, z * .8, 3)), 1, 2, 7) - .18 * math.exp(-max(0, d) * 3), z))
    for j in range(G - 1):
        for i in range(G - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if all(c in idx for c in q):
                f.append(tuple(idx[c] for c in q))
    st.mesh_obj("endwall", v, f, rock).modifiers.new("t", "SOLIDIFY").thickness = -.5
    st.terrain("floor", 26, 260, lambda x, y: .07 * st.fbm(x, y, .8, 6, 2) * min(1, math.hypot(x + 1.1, y + 2.6) / 2) ** 2, rock, (0, 4))
    # beyond: the first look at the crystals
    white = _selenite(inner=.35)
    for i in range(34):
        x, y, z = HX + r.uniform(-4, 4), r.uniform(8.0, 14), r.uniform(-.5, 1.2)
        d = Vector((r.uniform(-1, 1), r.uniform(-.7, .3), r.uniform(.35, 1.1))).normalized()
        L = r.uniform(2.5, 6.5)
        _beam((x, y, z), Vector((x, y, z)) + d * L, r.uniform(.14, .42), i, white)
    _beam((HX - 1.0, 7.6, .4), (HX + 1.6, 7.2, 3.4), .24, 90, white)
    _beam((HX + 1.3, 7.7, .3), (HX - .5, 7.9, 3.5), .20, 91, white)
    st.box("shine", (12, .1, 9), (HX, 16, 3), st.glow("shine", (.55, .74, 1), 1.0), 0)
    st.light("AREA", (HX + .3, 12.5, 6.4), (HX, 7, 1.6), 1500, (.70, .86, 1), 3).visible_glossy = False
    st.light("SPOT", (HX, 7.3, 2.7), (.2, -3.0, .2), 1100, (.72, .87, 1), .6, 1.7, .8)
    # broken rock below the hole
    for i in range(70):
        a = r.uniform(-1, 1)
        x, y, s = HX + a * 1.9, r.uniform(3.7, 5.3), r.uniform(.07, .30)
        o = st.rock("rubble", (s, s * .8, s * .7), rock, i % 12, 3, .55)
        o.location, o.rotation_euler = (x, y, s * .45 + max(0, (y - 4.4)) * .55 * (1 - a * a)), (r.random(), r.random(), r.uniform(0, 6))
    steel, wood = st.surface("minesteel", (.060, .030, .018), (.165, .092, .055), (.5, .75), 4, .4, 16, metallic=.5), gs._wood("minetimber", (.055, .032, .018), (.175, .110, .066))
    for y in (-1.6, 1.4, 4.2):                             # props and caps
        for s in (-1, 1):
            st.tube("prop", [(s * 3.35, y, 0), (s * 3.28, y, 2.1), (s * 3.15, y, 4.15)], .15, wood)
        st.tube("cap", [(-3.5, y, 4.25), (0, y, 4.32), (3.5, y, 4.25)], .16, wood)
    for x in (-1.35, -.55):
        st.box("rail", (.06, 15, .09), (x, -1.8, .10), steel, .01)
    for i in range(16):
        st.box("tie", (1.35, .18, .07), (-.95, -8 + i * .85, .035), wood, .01)
    # an ore cart
    c = st.empty("cart", (-.95, 3.5, 0))
    st.mesh_obj("tub", [(-.62, -.72, 1.25), (.62, -.72, 1.25), (.62, .72, 1.25), (-.62, .72, 1.25), (-.42, -.55, .38), (.42, -.55, .38), (.42, .55, .38), (-.42, .55, .38)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], steel, False, c).modifiers.new("t", "SOLIDIFY").thickness = .06
    st.box("rim", (1.36, .07, .08), (0, -.74, 1.27), steel, .01, parent=c)
    for sx in (-.40, .40):
        for sy in (-.42, .42):
            st.tube("wheel", [(sx - .03, sy, .30), (sx, sy, .30), (sx + .03, sy, .30)], .19, steel, c)
    for i in range(26):
        o = st.rock("ore", (.15, .13, .12), rock, i % 9, 2, .5, c)
        o.location = (r.uniform(-.48, .48), r.uniform(-.55, .55), 1.24 + r.uniform(0, .20))
    # cables and hanging lamps
    st.tube("cable", [(-2.4, -8, 4.35), (-2.35, -2, 4.10), (-2.4, 1.4, 4.28), (-2.3, 5.4, 4.05)], .035, st.surface("cableblack", (.008, .008, .009), (.022, .022, .024)))
    for y in (-1.5, 2.6):
        dr.hanging_lamp(ctx, (-2.38, y, 3.45), 4.2, int(y), 34)
    # the two brothers
    a, h = _miner((.35, 3.35, 0), .0, 1, 1.12, ((2.3, .2), (.25, .5)))
    a.rotation_euler = (0, 0, math.pi - .55)
    b, h2 = _miner((2.75, 3.15, 0), 0, 0, 1.08, ((.3, .4), (1.5, .3)))
    b.rotation_euler = (0, 0, math.pi + .60)
    dr.swing(a, ctx, .07, 1.2, 0, 2, base=math.pi - .55)
    dr.swing(b, ctx, .09, 1.0, 2, 2, base=math.pi + .60)
    st.tube("pick", [(3.55, 2.7, .05), (3.42, 2.9, .75), (3.30, 3.1, 1.35)], .030, wood)
    st.tube("pickhead", [(3.02, 3.0, 1.22), (3.30, 3.1, 1.38), (3.60, 3.2, 1.24)], .034, steel, None, lambda u: 1.4 - 2.2 * abs(u - .5))
    st.motes(260, ((-3, 4), (-2, 6), (.2, 4.4)), .009, st.glow("minedust", (.80, .90, 1), 1.8), F, (-.12, -.45, .18), 5)
    st.light("AREA", (-3.0, -5.0, 4.0), (.4, .6, .9), 330, (1, .78, .52), 2).visible_glossy = False
    st.light("AREA", (3.0, -2.6, 4.4), (1.2, 2.6, 1.0), 260, (1, .74, .46), 2).visible_glossy = False
    st.camera((-.4, -7.9, 2.2), (.20, 2, 2.45), ctx.move, ctx.amount, F, 29, (1.5, 4, 1.8), 6)
    st.grade(bloom=.50, threshold=1.0, exposure=.28)


def crystal_cave(ctx):
    """The Cave of Crystals. show=wide: two tiny miners among beams as long as buses. suits: scientists in ice-cooled suits in the steam. hidden: a bigger cave nobody has seen."""
    show, F, fps = ctx.p.get("show", "wide"), ctx.frames, ctx.fps
    hidden, suits = show == "hidden", show == "suits"
    r = random.Random({"wide": 41, "suits": 58, "hidden": 5}.get(show, 37))
    st.world_color((.020, .017, .020) if not hidden else (.012, .012, .026), 1)
    rock = _caverock("cavewall", (.060, .034, .024), (.250, .150, .095)) if not hidden else _caverock("deepwall", (.030, .024, .040), (.120, .098, .150))
    _cavern(rock, 3 if not hidden else 8, 10.5 if hidden else 9.2, 18, 11.5 if hidden else 9.4)

    def gz(x, y):
        return .16 * st.fbm(x, y, 1.6, 6, 4) * min(1, math.hypot(x + 1.1, y + 2.6) / 2.2) ** 2 + .9 * st.smooth((abs(x) - 3.2) / 4) + .5 * st.smooth((y - 6) / 9)
    st.terrain("floor", 40, 300, gz, rock, (0, 8))
    mat = _selenite(inner=.12) if not hidden else _selenite("moonselenite", (.74, .72, .92), .30, (.26, .24, .58))
    big = 1.28 if hidden else 1.0
    B = [((-6.4, 5.0, .2), (3.4, 9.6, 7.0), .52), ((6.8, 5.6, .3), (-3.0, 10.5, 7.4), .50), ((-7.0, 9.0, 1.2), (6.6, 13.5, 5.4), .62), ((.6, 12.5, .2), (2.2, 9.5, 8.4), .55), ((6.6, 3.9, .1), (3.2, 7.4, 5.6), .36), ((-5.6, 3.0, .1), (-4.2, 6.5, 6.0), .38), ((-2.2, 14, .6), (-6.8, 11, 7.6), .50), ((7.4, 11, .6), (2.4, 14, 8.2), .55), ((4.6, 8.2, .1), (7.6, 9.5, 6.8), .40)]
    for i, (p, q, w) in enumerate(B):
        p, q = Vector(p), Vector(q)
        if suits:                                          # the same hall from the other side
            p.x, q.x = 1.6 - p.x, 1.6 - q.x
        _beam(p, p + (q - p) * (1.0 if not hidden else 1.15), w * big, i, mat)
    for i in range(46):                                    # the smaller ones: only a few metres long
        s = r.choice((-1, 1))
        x, y = s * r.uniform(2.6, 7.2) if r.random() < .7 else r.uniform(-3, 5), r.uniform(1.4, 14)
        if abs(x - 1.3) < 1.9 and y < 5.5:
            continue
        z = gz(x, y) - .15
        d = Vector((-s * r.uniform(-.3, .9), r.uniform(-.6, .5), r.uniform(.4, 1.2))).normalized()
        _beam((x, y, z), Vector((x, y, z)) + d * r.uniform(1.0, 3.6) * big, r.uniform(.08, .22) * big, i + 50, mat)
    for i in range(520):                                   # floor of glittering blocks
        x, y = r.uniform(-6.5, 7), r.uniform(-4.2, 12)
        if (-2.5 < x < .7 and y < 1.0) or (.5 < x < 2.6 and .9 < y < 3.2) or noise.noise(Vector((x * .5, y * .5, 9))) < -.10:
            continue
        z = gz(x, y) - .05
        d = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(.5, 1.3))).normalized()
        _beam((x, y, z), Vector((x, y, z)) + d * r.uniform(.12, .50), r.uniform(.045, .13), i + 200, mat)
    if hidden:
        # one crack in the roof, and a single blade of light
        st.light("SPOT", (4.4, 9.0, 10.4), (.9, 5.0, .2), 9000, (1, .93, .80), .12, .26, .35)
        glow = ((-4, 9, 2.0, 420, (.48, .42, 1)), (5.5, 8, 1.6, 360, (.40, .62, 1)), (.8, 14, 3.0, 800, (.60, .46, 1)), (1.4, 4.4, .5, 90, (1, .80, .56)))
    else:
        glow = ((-3.6, 8, 1.2, 420, (1, .74, .44)), (4.8, 7, 1.0, 380, (1, .78, .50)), (1.0, 12.5, 2.2, 900, (.74, .88, 1)), (-1.2, 5.0, .5, 120, (1, .84, .62)))
    for x, y, z, e, c in glow:
        o = st.light("POINT", (x, y, z), (0, 0, 0), e, c, .5)
        o.visible_camera = o.visible_glossy = False
    if show == "wide":
        a, _ = _miner((1.15, 4.2, gz(1.15, 4.2)), 0, 1, .82, ((2.5, .1), (.3, .5)))
        b, _ = _miner((2.05, 4.6, gz(2.05, 4.6)), 0, 0, .80, ((.4, .5), (.5, 1.2)))
        dr.swing(a, ctx, .35, .7, 0, 2, base=math.pi - .3)
        dr.swing(b, ctx, .30, .8, 2, 2, base=math.pi + .7)
    if suits:
        orange, tube_, pack, vis = st.surface("icesuit", (.36, .105, .012), (.68, .265, .045), (.45, .65), 3, .5, 16), st.surface("icetube", (.20, .42, .55), (.42, .68, .80), (.15, .25), 6, .1), st.surface("icepack", (.045, .055, .070), (.115, .135, .165), (.5, .7), 4, .4, 20), st.surface("mask", (.010, .014, .018), (.030, .040, .050), (.03, .06), 1, 0)
        L, Bb = ac._limb, ac._blob
        for i, (x, y, yaw, k, arm) in enumerate(((1.05, 2.5, .25, 1.12, 0), (2.75, 3.4, -.55, 1.10, 1), (3.6, 6.2, .8, 1.06, 0))):
            g = st.empty("scientist", (x, y, gz(x, y)))
            g.scale = (k, k, k)
            v, f = [], []
            Bb(v, f, (0, 0, 1.16), (.25, .19, .33))
            Bb(v, f, (0, 0, .90), (.215, .175, .16))
            for s in (-1, 1):
                L(v, f, [(s * .115, 0, .86), (s * .13, -.02, .48), (s * .13, 0, .12)], [.125, .098, .085])
                Bb(v, f, (s * .13, -.05, .06), (.085, .15, .062))
            up = 1 if arm else -1
            L(v, f, [(-.24, 0, 1.36), (-.36, -.10, 1.14), (-.25, -.32, 1.10)], [.092, .075, .062])
            L(v, f, [(.24, 0, 1.36), (.38, -.06, 1.36 + .06 * up), (.42, -.26, 1.36 + .20 * up)], [.092, .075, .062])
            Bb(v, f, (0, .01, 1.66), (.155, .165, .175))
            hoax._skin("suit", v, f, orange, g, .020, 5)
            q = dr.ball("mask", .118, vis, (0, -.075, 1.665), g, .95, 26)
            q.scale = (1, .8, 1)
            dr.ball("breather", .050, pack, (0, -.175, 1.585), g, 1, 16)
            st.box("pack", (.42, .22, .60), (0, .24, 1.22), pack, .06, parent=g)
            for z in (1.02, 1.12, 1.22, 1.32):             # cold-water tubes across the chest
                st.tube("cold", [(.235 * math.sin(a_), -.205 * math.cos(a_), z + .02 * math.sin(a_ * 3)) for a_ in [-1.1 + 2.2 * j / 12 for j in range(13)]], .013, tube_, g)
            for s in (-1, 1):
                st.tube("hose", [(s * .05, -.20, 1.57), (s * .19, -.16, 1.48), (s * .22, .10, 1.45), (s * .12, .24, 1.46)], .020, pack, g)
            lamp = dr.ball("headlamp", .034, st.glow("caplamp", (1, .95, .82), 30), (0, -.155, 1.80), g, 1, 14)
            dr.swing(g, ctx, .12, .8, i * 2, 2, base=yaw)
        # an instrument on a tripod, reading the heat
        for a in range(3):
            st.tube("tripod", [(1.95 + .35 * math.cos(a * 2.1), 1.65 + .35 * math.sin(a * 2.1), .02), (1.95 + .18 * math.cos(a * 2.1), 1.65 + .18 * math.sin(a * 2.1), .55), (1.95, 1.65, 1.02)], .018, pack)
        st.box("meter", (.52, .16, .34), (1.95, 1.65, 1.18), pack, .03)
        st.box("screen", (.44, .02, .25), (1.95, 1.565, 1.19), st.surface("screenback", (.004, .006, .008), (.010, .014, .018), (.1, .2)), .005)
        wow._text("136°F", .135, st.glow("readout", (1, .32, .10), 5), (1.95, 1.548, 1.19), extrude=.002)
        for i in range(12):
            p = dr.ball("puff", r.uniform(.8, 1.6), _steam(), (0, 0, 0), None, .7, 20)
            p.visible_shadow = False
            x, y, z, w = r.uniform(-5, 6), r.uniform(3.5, 12), r.uniform(.3, 3.8), r.uniform(.12, .3)
            for fr in range(0, F + 10, 10):
                t = fr / fps
                p.location = (x + w * t, y, z + .10 * t)
                p.keyframe_insert("location", frame=fr)
    # sparks of light on the facets
    st.motes(70, ((-6, 7), (3, 12), (.4, 6.5)), .020, st.glow("glint", (1, .98, .94) if not hidden else (.84, .80, 1), 12), F, (.03, 0, .02), 9)
    st.motes(120, ((-4, 5), (-2, 9), (.3, 5)), .007, st.glow("cavedust", (1, .92, .8), 1.6), F, (.08, 0, .10), 5)
    st.light("AREA", (-3.6, -4.6, 4.2), (.6, 1.2, .9), 260, (1, .82, .60) if not hidden else (.80, .80, 1), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -2.4, 5.4), (1.6, 3.6, 1.2), 420, (.72, .86, 1) if not hidden else (.62, .56, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.0), (.20, 2, 2.75), ctx.move, ctx.amount, F, 28, (1.5, 4, 1.8), 7)
    st.grade(bloom=.46, threshold=1.0, exposure=.24)


def _steam():
    if "steam" in bpy.data.materials:
        return bpy.data.materials["steam"]
    m, n, b = st.material("steam")
    face = n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    nz = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 1.6, "Detail": 6}).outputs[0]
    a = n.math("MULTIPLY", n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", 1, face), 2.4), nz), .17)
    n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeBsdfTransparent").outputs[0], 1: n.add("ShaderNodeEmission", {"Color": (1, .84, .66, 1), "Strength": a}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def under_mountain(ctx):
    """The mountain cut open: desert on top, layers of rock, a cave full of hot water with crystals growing in it, and magma glowing underneath."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(56)
    sky._daysky((.050, .170, .440), (1, .76, .50), .8, .4)
    Y = 3.2                                                # the cut face
    top = lambda x: 5.0 + 1.75 * math.exp(-((x - 1.3) / 2.3) ** 2) + .16 * noise.fractal(Vector((x * .8, 0, 4)), 1, 2, 6)
    m, n, b = st.material("strata")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    s = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs
    wob = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .55, "Detail": 7}).outputs[0]
    h = n.math("ADD", s[2], n.math("MULTIPLY", wob, 1.5))
    band = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeCombineXYZ", {0: 0.0, 1: 0.0, 2: h}).outputs[0], "Scale": 2.4, "Detail": 3}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 9, "Detail": 9, "Roughness": .7}).outputs[0]
    col = n.ramp(n.math("ADD", n.math("MULTIPLY", band, .78), n.math("MULTIPLY", fine, .22)), [(.34, (.080, .046, .032)), (.44, (.275, .160, .095)), (.52, (.390, .285, .185)), (.60, (.185, .115, .085)), (.70, (.330, .235, .165))])
    hot = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", s[2], n.math("MULTIPLY", wob, .9)), "From Min": 1.55, "From Max": .35, "To Min": 0, "To Max": 1}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: hot, 6: col, 7: (.035, .012, .008, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .88
    n.link(n.ramp(fine, [(.47, (.012, .0, .0)), (.55, (.75, .040, .0)), (.66, (1, .28, .02))]), b.inputs["Emission Color"])
    n.link(n.math("MULTIPLY", n.math("POWER", hot, 2.0), 2.3), b.inputs["Emission Strength"])
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", n.math("MULTIPLY", band, .8), n.math("MULTIPLY", fine, .4)), "Strength": .9, "Distance": .10}).outputs[0], b.inputs["Normal"])
    CX, CZ, RX, RZ = 1.35, 3.15, 2.45, 1.30

    def hole(x, z):
        a = math.atan2((z - CZ) / RZ, (x - CX) / RX)
        return math.hypot((x - CX) / RX, (z - CZ) / RZ) - (1 + .10 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, 7))) + .05 * noise.noise(Vector((math.cos(a) * 6, math.sin(a) * 6, 1))))
    NX, NZ = 320, 150
    v, f, keep = [], [], []
    for j in range(NZ + 1):
        for i in range(NX + 1):
            x = -9 + 18 * i / NX
            z = -.3 + (top(x) + .3) * j / NZ
            d = hole(x, z)
            keep.append(d > 0)
            v.append((x, Y + .14 * noise.fractal(Vector((x * .9, z * .9, 6)), 1, 2, 6), z))
    W = NX + 1
    for j in range(NZ):
        for i in range(NX):
            q = (j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i)
            if all(keep[k] for k in q):
                f.append(q)
    st.mesh_obj("cut", v, f, m)
    # the hollow behind the hole
    v, f, N, M = [], [], 80, 24
    for j in range(M + 1):
        th = math.pi / 2 * j / M
        for i in range(N):
            a = TAU * i / N
            k = 1.03 + .08 * noise.fractal(Vector((math.cos(a) * 2, math.sin(a) * 2, th * 2)), 1, 2, 5)
            v.append((CX + RX * k * math.cos(a) * math.cos(th), Y + .05 + 2.6 * math.sin(th), CZ + RZ * k * math.sin(a) * math.cos(th)))
    for j in range(M):
        for i in range(N):
            f.append((j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i))
    st.mesh_obj("hollow", v, f, _caverock("hollowrock", (.045, .050, .060), (.150, .165, .180)))
    mat = _selenite(inner=.30)
    for i in range(38):
        x = CX + r.uniform(-.88, .88) * RX
        lim = RZ * math.sqrt(max(.02, 1 - ((x - CX) / RX) ** 2))
        y = Y + r.uniform(.25, 1.7)
        up = r.random() < .72
        z = CZ - lim * .96 if up else CZ + lim * .92
        d = Vector((r.uniform(-1, 1), r.uniform(-.2, .3), r.uniform(.45, 1.2) * (1 if up else -1))).normalized()
        L = r.uniform(.7, 2.2) * (1 if up else .5)
        o = _beam((x, y, z), Vector((x, y, z)) + d * L, r.uniform(.07, .19), i, mat)
        for fr, k in ((0, .62), (F, 1.0)):                 # they grow while we watch
            o.scale = (.7 + .3 * k, .7 + .3 * k, k)
            o.keyframe_insert("scale", frame=fr)
    # hot water filling it
    w, n, b = st.material("hotwater")
    wz = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "W": 0.0, "Scale": 1.7, "Detail": 5, "Distortion": 1.2}, noise_dimensions="4D")
    for fr in (0, F):
        wz.inputs["W"].default_value = .55 * fr / fps
        wz.inputs["W"].keyframe_insert("default_value", frame=fr)
    line = n.math("POWER", n.math("SUBTRACT", 1, n.math("MULTIPLY", n.math("ABSOLUTE", n.math("SUBTRACT", wz.outputs[0], .5)), 5.0)), 8)
    n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeBsdfTransparent", {"Color": (.62, .88, .95, 1)}).outputs[0], 1: n.add("ShaderNodeEmission", {"Color": (.20, .68, .85, 1), "Strength": n.math("ADD", .075, n.math("MULTIPLY", n.math("MAXIMUM", line, 0), .16))}).outputs[0]}).outputs[0], w.node_tree.nodes["Material Output"].inputs["Surface"])
    st.box("water", (RX * 2.4, .01, RZ * 2.5), (CX, Y + .20, CZ), w, 0).visible_shadow = False
    bub = dr.glass("bubble", (.9, 1, 1), 1.0)
    for i in range(34):
        o = dr.ball("bubble", r.uniform(.018, .050), bub, (0, 0, 0), None, 1, 14)
        o.visible_shadow = False
        x, y, sp, ph = CX + r.uniform(-.75, .75) * RX, Y + r.uniform(.22, .8), r.uniform(.22, .5), r.uniform(0, 5)
        for fr in range(0, F + 4, 4):
            t = fr / fps
            o.location = (x + .06 * math.sin(t * 3 + ph), y, CZ - RZ * .72 + ((t + ph) * sp) % (RZ * 1.45))
            o.keyframe_insert("location", frame=fr)
    for x, z, e, c in ((CX - 1.2, CZ + .4, 60, (.62, .90, 1)), (CX + 1.3, CZ + .3, 60, (.62, .90, 1)), (CX, CZ - 1.0, 55, (1, .56, .24))):
        o = st.light("POINT", (x, Y + .9, z), (0, 0, 0), e, c, .3)
        o.visible_camera = o.visible_glossy = False
    # desert on top, going back
    sand = st.surface("desertop", (.200, .130, .075), (.440, .310, .190), (.85, .97), 1.4, .7, 14)
    N2, M2 = 200, 70
    v = []
    for j in range(M2 + 1):
        for i in range(N2 + 1):
            x, y = -9 + 18 * i / N2, Y + 22 * (j / M2) ** 1.5
            k = 5.0 + 1.75 * math.exp(-((x - 1.3) / 2.3) ** 2 - ((y - Y) / 6.5) ** 2)
            v.append((x, y, k + .16 * noise.fractal(Vector((x * .8, (y - Y) * .8, 4)), 1, 2, 6)))
    st.mesh_obj("desert", v, [(j * (N2 + 1) + i, j * (N2 + 1) + i + 1, (j + 1) * (N2 + 1) + i + 1, (j + 1) * (N2 + 1) + i) for j in range(M2) for i in range(N2)], sand)
    green = st.surface("cactus", (.020, .060, .028), (.070, .145, .070), (.6, .8), 5, .4, 20)
    for i in range(16):
        x, y = r.uniform(-4.2, 4.6), Y + r.uniform(.2, 2.6)
        z = 5.0 + 1.75 * math.exp(-((x - 1.3) / 2.3) ** 2 - ((y - Y) / 6.5) ** 2)
        s_ = r.uniform(.6, 1.2)
        st.tube("cactus", [(x, y, z - .1), (x, y, z + .28 * s_), (x, y, z + .62 * s_)], .058 * s_, green)
        for q in (-1, 1):
            if r.random() < .8:
                h_ = r.uniform(.22, .36) * s_
                st.tube("arm", [(x, y, z + h_), (x + q * .13 * s_, y, z + h_ + .02), (x + q * .16 * s_, y, z + h_ + .10), (x + q * .16 * s_, y, z + h_ + .26 * s_)], .036 * s_, green)
    # where Milo stands
    st.terrain("ledge", 24, 240, lambda x, y: .06 * st.fbm(x, y, 1.0, 6, 5) - .12 * st.smooth((y - 1.0) / 2), sand, (0, -8.6))
    st.light("AREA", (1.4, 1.5, .10), (1.4, 3.0, 1.6), 60, (1, .30, .05), 3.4).visible_glossy = False
    st.light("SUN", (-5, -4.4, 5.6), (0, 3, 1), 2.4, (1, .84, .64), .03)
    st.light("AREA", (4.6, -4.8, 4.8), (1, .8, 1.5), 190, (.70, .84, 1), 3).visible_glossy = False
    st.motes(70, ((-5, 6), (.5, 3.0), (.1, 2.4)), .012, st.glow("ember", (1, .42, .10), 9), F, (.05, 0, .8), 5)
    st.camera((-.5, -8.2, 2.3), (.20, 2, 3.05), ctx.move, ctx.amount, F, 28, (1.4, 3.2, 3.0), 7)
    st.grade(bloom=.42, threshold=1.0, exposure=.16)


def _mammoth(ctx, x0, y, gz, yaw, k, seed, speed=.35):
    """A woolly giant on the move."""
    B, L = ac._blob, ac._limb
    g = st.empty("mammoth", (x0, y, gz(x0, y)))
    g.scale = (k, k, k)
    fur, tusk = hoax._fur("mammothfur", (.032, .015, .008), (.170, .082, .040), .35), st.surface("tusk", (.46, .38, .25), (.74, .66, .49), (.25, .4), 5, .3)
    v, f = [], []
    B(v, f, (0, .30, 1.72), (.62, .95, .66))
    B(v, f, (0, -.42, 1.98), (.58, .62, .66))
    B(v, f, (0, -.40, 1.40), (.52, .60, .52))
    B(v, f, (0, .60, 1.28), (.50, .60, .46))
    L(v, f, [(0, 1.20, 1.75), (0, 1.38, 1.45), (0, 1.36, 1.05)], [.12, .07, .05])
    hoax._skin("body", v, f, fur, g, .050, 5)
    h = st.empty("head", (0, -.92, 2.12), g)
    v, f = [], []
    B(v, f, (0, -.10, .12), (.40, .40, .48))
    B(v, f, (0, -.08, .52), (.27, .27, .24))
    L(v, f, [(0, -.42, -.05), (0, -.60, -.50), (0, -.60, -1.02), (0, -.74, -1.42), (0, -.92, -1.50)], [.23, .17, .125, .095, .070])
    for s in (-1, 1):
        B(v, f, (s * .40, .06, .06), (.10, .17, .22))
    hoax._skin("head", v, f, fur, h, .034, 5)
    for s in (-1, 1):
        st.tube("tusk", [(s * .20, -.42, -.22), (s * .36, -.72, -.66), (s * .48, -1.12, -.92), (s * .44, -1.50, -.80), (s * .26, -1.70, -.46)], .088, tusk, h, lambda u: 1.1 - .85 * u)
        dr.ball("eye", .035, st.surface("beady", (.004, .003, .003), (.010, .008, .007), (.03, .06), 3, 0), (s * .315, -.36, .14), h, 1, 14)
    legs = []
    for i, (sx, y_) in enumerate(((-.30, -.52), (.30, -.52), (-.30, .72), (.30, .72))):
        e = st.empty("hip", (sx, y_, 1.25), g)
        v, f = [], []
        L(v, f, [(0, 0, .1), (0, -.02, -.55), (0, 0, -1.05)], [.29, .22, .21])
        B(v, f, (0, -.05, -1.13), (.23, .26, .10))
        hoax._skin("leg", v, f, fur, e, .040, 5)
        legs.append(e)
    # long hair hanging from the flanks
    r = random.Random(seed)
    hv, hf = [], []
    for i in range(520):
        a, yy = r.choice((-1, 1)), r.uniform(-.85, 1.05)
        z = r.uniform(1.10, 1.75)
        x = a * (.50 + .09 * r.random()) * math.sqrt(max(.1, 1 - ((yy - .1) / 1.35) ** 2))
        w_, ln = r.uniform(.025, .05), r.uniform(.30, .62)
        n0 = len(hv)
        hv += [(x, yy - w_, z), (x, yy + w_, z), (x + a * .06, yy + r.uniform(-.06, .10), z - ln)]
        hf.append((n0, n0 + 1, n0 + 2))
    st.mesh_obj("skirt", hv, hf, fur, False, g)
    d = Vector((math.sin(yaw), -math.cos(yaw), 0))
    for fr in range(0, ctx.frames + 3, 3):
        t = fr / ctx.fps
        x, yy = x0 + d.x * speed * t, y + d.y * speed * t
        a = t * 2.1 + seed
        g.location = (x, yy, gz(x, yy) + .03 * k * abs(math.sin(a)))
        g.rotation_euler = (.015 * math.sin(a * 2), .025 * math.sin(a), yaw)
        h.rotation_euler = (.07 * math.sin(a + .6), 0, .10 * math.sin(t * .6 + seed))
        g.keyframe_insert("location", frame=fr)
        g.keyframe_insert("rotation_euler", frame=fr)
        h.keyframe_insert("rotation_euler", frame=fr)
        for i, e in enumerate(legs):
            e.rotation_euler = (.30 * math.sin(a + (0, math.pi, math.pi * .5, math.pi * 1.5)[i]), 0, 0)
            e.keyframe_insert("rotation_euler", frame=fr)
    return g


def ice_age(ctx):
    """While the crystals grew, whole ages went by overhead: mammoths crossing the plain below the mountain, and the sun racing over."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(12)
    sky._daysky((.040, .130, .360), (1, .55, .27), .82, .45)
    grass = st.surface("steppe", (.120, .080, .034), (.330, .240, .110), (.85, .97), .8, .8, 12)
    gz = lambda x, y: .08 * st.fbm(x, y, 2.2, 5, 6) + .7 * st.smooth((y - 16) / 22)
    st.terrain("plain", 110, 280, gz, grass, (0, 44))
    mt = st.surface("naica", (.080, .052, .050), (.300, .195, .150), (.85, .97), .22, .9, 3, detail=12, bump_dist=.4)
    st.terrain("mountain", 120, 300, lambda x, y: -1 + 15 * math.exp(-((x - 3) / 17) ** 2 - ((y - 62) / 13) ** 2) * (1 + .55 * noise.fractal(Vector((x * .06, y * .06, 2)), 1, 2, 8)) + 3 * max(0, noise.noise(Vector((x * .04, y * .04, 7)))), mt, (0, 72))
    sunball = dr.ball("sun", 1.9, st.glow("agesun", (1, .62, .26), 9), (0, 80, 0), None, 1, 32)
    sunball.visible_shadow = False
    L = st.light("SUN", (-6, 5, 2.6), (0, 3, 0), 3.0, (1, .66, .38), .03)
    for fr in range(0, F + 3, 3):                          # the sun sails over
        u = fr / F
        sunball.location = (-15 + 24 * u, 86, 21 + 17 * math.sin(math.pi * (.22 + .56 * u)))
        sunball.keyframe_insert("location", frame=fr)
        p = Vector((-7 + 11 * u, -2.0, 4.6 + 1.6 * math.sin(math.pi * u)))
        L.rotation_euler = (-p).to_track_quat("-Z", "Y").to_euler()
        L.keyframe_insert("rotation_euler", frame=fr)
    straw = [st.surface("straw%d" % i, a, b, (.8, .95), 3, .3) for i, (a, b) in enumerate((((.19, .125, .045), (.46, .335, .150)), ((.090, .085, .030), (.24, .225, .095))))]
    kinds = [dr.tuft("grass%d" % i, straw[i % 2], 46, .42 + .10 * i, .20, i) for i in range(4)]
    for o in kinds:
        dr.hide(o)
    for i in range(520):
        x, y = r.uniform(-9, 10) * (1 + .03 * i / 10), r.uniform(-1.4, 22)
        if -2.3 < x < .3 and y < -.2:
            continue
        dr.copy(kinds[i % len(kinds)], (x, y, gz(x, y)), (0, 0, r.uniform(0, 6)), r.uniform(.6, 1.4))
    _mammoth(ctx, 1.5, 4.4, gz, 1.05, 1.02, 0, .34)
    _mammoth(ctx, -.6, 9.6, gz, 1.15, 1.05, 2, .36)
    _mammoth(ctx, 3.3, 6.2, gz, 1.0, .52, 1, .34)          # the little one
    _mammoth(ctx, -4.8, 14.5, gz, 1.2, 1.0, 3, .36)
    _mammoth(ctx, 4.2, 15.5, gz, 1.1, .95, 5, .36)
    st.motes(120, ((-6, 7), (0, 12), (.2, 3)), .010, st.glow("seed", (1, .82, .50), 2.4), F, (.8, 0, .1), 5)
    st.light("AREA", (4.6, -4.8, 4.8), (1.2, 1, 1), 260, (.62, .74, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.0), (.20, 2, 2.65), ctx.move, ctx.amount, F, 29, (1.6, 4, 1.8), 7)
    st.grade((1, .62, .38), 26, 120, .34, .5, 1.0, .05)


def crystal_sleepers(ctx):
    """Inside a crystal, magnified: a bubble of ancient water, and tiny living things curled up asleep, just starting to stir."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(50)
    st.world_color((.006, .012, .030), 1)
    ice = _selenite("innercrystal", (.20, .36, .62), .05, (.025, .070, .22))
    for i in range(40):                                    # facets all round, like standing in a crystal hall
        a = r.uniform(-.25, math.pi + .25)
        R = r.uniform(6.0, 8.8)
        x, z, y = R * math.cos(a), 2.4 + R * .95 * math.sin(a), r.uniform(4, 13)
        d = Vector((-math.cos(a) * .5 + r.uniform(-.5, .5), r.uniform(-1, -.3), -math.sin(a) * .5 + r.uniform(-.4, .4))).normalized()
        _beam((x, y, z), Vector((x, y, z)) + d * r.uniform(3, 6), r.uniform(.5, 1.25), i, ice)
    st.terrain("facet", 40, 220, lambda x, y: .10 * round(2.2 * noise.noise(Vector((x * .35, y * .35, 2)))) + .02 * st.fbm(x, y, .6, 4, 3), st.surface("facetfloor", (.018, .050, .140), (.120, .230, .420), (.12, .35), 1.6, .5), (0, 8))
    st.box("back", (40, .1, 30), (0, 17, 8), st.glow("crystalback", (.018, .060, .190), .6), 0)
    # the bubble
    BX, BY, BZ, BR = 1.45, 4.6, 3.35, 2.45
    m, n, b = st.material("oldwater")
    face = n.add("ShaderNodeLayerWeight", {"Blend": .35}).outputs["Facing"]
    n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeMixShader", {0: n.math("MULTIPLY", n.math("POWER", face, 3), .55), 1: n.add("ShaderNodeBsdfTransparent", {"Color": (.80, .96, 1, 1)}).outputs[0], 2: n.add("ShaderNodeBsdfGlossy", {"Color": (.9, 1, 1, 1), "Roughness": .04}).outputs[0]}).outputs[0], 1: n.add("ShaderNodeEmission", {"Color": (.32, .84, 1, 1), "Strength": n.math("ADD", .008, n.math("MULTIPLY", n.math("POWER", face, 2.5), 1.0))}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    w = dr.ball("bubble", BR, m, (BX, BY, BZ), None, 1, 72)
    w.visible_shadow = False
    gas = dr.ball("gas", .42, m, (BX + 1.05, BY - .6, BZ + 1.45), None, 1, 40)
    gas.visible_shadow = False
    cols = [((.05, .36, .20), (.24, .78, .42)), ((.48, .16, .04), (.92, .46, .16)), ((.40, .08, .26), (.86, .32, .58)), ((.10, .22, .50), (.34, .60, .95))]
    mats = []
    for i, (a, c) in enumerate(cols):
        q, n, b = st.material("microbe%d" % i)
        nz = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 9, "Detail": 4}).outputs[0]
        n.link(n.ramp(nz, [(.35, a), (.65, c)]), b.inputs["Base Color"])
        b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value = .25, 1
        b.inputs["Emission Color"].default_value = (*c, 1)
        for fr, e in ((0, .06), (int(F * .35), .10), (int(F * .75), 1.0), (F, 1.2)):   # waking: a slow glow
            b.inputs["Emission Strength"].default_value = e
            b.inputs["Emission Strength"].keyframe_insert("default_value", frame=fr)
        mats.append(q)
    lid = st.surface("lid", (.004, .004, .006), (.012, .012, .016), (.1, .2), 3, 0)
    hair = st.surface("whip", (.50, .62, .66), (.80, .90, .92), (.3, .5))
    spots = [(-.95, -1.0, -.30, .40, 0), (.50, -1.35, -.75, .46, 1), (.10, -1.2, .72, .36, 2), (1.35, -.9, .30, .34, 3), (-1.25, -.4, .95, .28, 1), (-.45, -.9, -1.45, .30, 2), (1.25, -.3, -1.20, .30, 0), (.7, .2, 1.4, .30, 3)]
    for i, (x, y, z, s, c) in enumerate(spots):
        g = st.empty("microbe", (BX + x, BY + y, BZ + z))
        g.scale = (s * 1.45,) * 3
        a0 = r.uniform(-.5, .5)
        v, f = [], []
        ac._limb(v, f, [(-.78, 0, 0), (0, 0, .10 * (1 if i % 2 else -1)), (.78, 0, 0)], [.42, .45, .42])
        hoax._skin("cell", v, f, mats[c], g, .05, 4)
        for q in (-1, 1):                                  # closed eyes: a little curved line each
            st.tube("lid", [(q * .22 - .11, -.425, .13), (q * .22 - .055, -.452, .085), (q * .22, -.460, .068), (q * .22 + .055, -.452, .085), (q * .22 + .11, -.425, .13)], .021, lid, g)
        st.tube("smile", [(-.075, -.452, -.055), (0, -.462, -.085), (.075, -.452, -.055)], .015, lid, g)
        tails = []
        for q in range(4):
            e = st.empty("tail", (.98, 0, .12 * (q - 1.5)), g)
            st.tube("whip", [(.0 + .16 * j, .03 * math.sin(j * 1.3 + q), .13 * math.sin(j * 1.05 + q)) for j in range(10)], .020, hair, e, lambda u: 1.2 - .9 * u)
            tails.append(e)
        for q in range(26):
            an, px = r.uniform(0, TAU), r.uniform(-.7, .7)
            if -2.4 < an - math.pi * 1.5 < .9 and abs(px) < .45 and math.sin(an) < -.4:
                continue
            p0 = Vector((px, .42 * math.cos(an), .42 * math.sin(an)))
            st.tube("pilus", [tuple(p0), tuple(p0 * 1.18 + Vector((-px * .15, 0, 0))), tuple(p0 * 1.36 + Vector((-px * .3 + .05, 0, 0)))], .010, hair, g)
        for fr in range(0, F + 3, 3):
            t = fr / fps
            wake = st.smooth(min(1, max(0, (fr / F - .35) / .45)))
            g.location = (BX + x + .05 * math.sin(t * .7 + i), BY + y, BZ + z + (.05 + .05 * wake) * math.sin(t * (1.0 + wake) + i * 1.7))
            g.rotation_euler = (0, a0 + (.05 + .12 * wake) * math.sin(t * 1.2 + i), .10 * math.sin(t * .8 + i))
            g.keyframe_insert("location", frame=fr)
            g.keyframe_insert("rotation_euler", frame=fr)
            for q, e in enumerate(tails):
                e.rotation_euler = (0, (.05 + .35 * wake) * math.sin(t * 5 + q + i), (.05 + .25 * wake) * math.sin(t * 4.2 + q))
                e.keyframe_insert("rotation_euler", frame=fr)
    st.motes(170, ((BX - 1.9, BX + 1.9), (BY - 1.3, BY + 1.3), (BZ - 1.9, BZ + 1.9)), .014, st.glow("speck", (.80, .96, 1), 3), F, (.05, 0, .10), 5)
    st.motes(90, ((-5, 6), (0, 10), (.3, 7)), .012, st.glow("facetglint", (.80, .92, 1), 7), F, (.02, 0, .02), 8)
    for p, e, c in (((BX, BY + .4, BZ), 90, (.66, .95, 1)), ((-3.5, 8, 3), 300, (.32, .58, 1)), ((5.5, 8, 5.5), 340, (.58, .42, 1))):
        o = st.light("POINT", p, (0, 0, 0), e, c, .6)
        o.visible_camera = o.visible_glossy = False
    st.light("AREA", (-3.8, -4.8, 4.8), (.8, 1, 1.4), 270, (1, .86, .70), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -3.0, 5.4), (1.5, 4, 3), 210, (.62, .84, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.2), (.20, 2, 2.85), ctx.move, ctx.amount, F, 29, (1.4, 3.4, 3.2), 6)
    st.grade(bloom=.46, threshold=1.0, exposure=.20)


ALL = (mine_break, crystal_cave, under_mountain, ice_age, crystal_sleepers)
LAMP = ((1, .80, .56), (.62, .82, 1), .9)
GOLD = ((1, .76, .48), (.60, .74, 1), 1.0)
PALE = ((.92, .94, 1), (.66, .60, 1), .9)
SETS = {
    "mine_break": dict(hero=(1.5, 5, 2.0), at=(-1.10, -2.5, 0), scale=.80, yaw=28, look=(1.5, 5, 2.4), outfit="none", act="lean_in", cam=((-.4, -7.9, 2.2), (.20, 2, 2.45), 29), calm=.35, front=dict(at=(-.85, -3.1, 0), yaw=0), light=LAMP),
    "crystal_cave": dict(hero=(1.4, 5, 2.4), at=(-1.10, -2.5, 0), scale=.80, yaw=28, look=(1.4, 5, 3.4), outfit="none", act="amazed", cam=((-.5, -8.2, 2.0), (.20, 2, 2.75), 28), calm=.35, front=dict(at=(-.85, -3.1, 0), yaw=0), light=LAMP),
    "under_mountain": dict(hero=(1.4, 3.2, 3.1), at=(-1.10, -2.5, None), scale=.80, yaw=28, look=(1.4, 3.2, 3.4), outfit="none", act="point", cam=((-.5, -8.2, 2.3), (.20, 2, 3.05), 28), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=GOLD),
    "ice_age": dict(hero=(1.6, 4.5, 1.8), at=(-1.10, -2.5, None), scale=.80, yaw=28, look=(1.6, 4.5, 2.4), outfit="none", act="amazed", cam=((-.5, -8.2, 2.0), (.20, 2, 2.65), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=GOLD),
    "crystal_sleepers": dict(hero=(1.45, 4.0, 3.3), at=(-1.10, -2.5, None), scale=.80, yaw=26, look=(1.4, 4, 3.6), outfit="none", act="lean_in", cam=((-.5, -8.2, 2.2), (.20, 2, 2.85), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=PALE),
}
