"""The Voynich manuscript: a book nobody can read. The open book by candlelight, its impossible plants grown real, its star wheels, the emperor's gold, the codebreakers, and the laboratory that dated the skin.
The letters and plants here are invented for the film; they imitate the feel of the book and copy no page of it."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_falls as fa
import scenes_ghost as gs
import scenes_sky as sky
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau
_get, _bump = fa._get, fa._bump

# invented letters: strokes in a box about .6 wide and 1 high (tall ones reach 1.7)
_G = [
    [[(0, .6), (.12, .82), (.34, .82), (.44, .55), (.30, .18), (.10, .22), (0, .6)]],
    [[(.05, .85), (.05, .2), (.20, .05), (.42, .12)]],
    [[(.42, .75), (.22, .88), (.02, .62), (.06, .28), (.30, .10), (.46, .25)]],
    [[(0, .15), (.10, .8), (.24, .82), (.30, .2)], [(.30, .2), (.38, .8), (.52, .82), (.58, .1), (.72, -.15)]],
    [[(.08, 0), (.08, 1.55), (.30, 1.68), (.44, 1.45), (.30, 1.22), (.08, 1.25)], [(.44, 0), (.44, 1.40)]],
    [[(.05, 1.6), (.10, .8), (.02, .05)], [(.05, 1.6), (.36, 1.55), (.44, 1.2), (.22, 1.0), (.10, 1.05)]],
    [[(.40, .82), (.12, .80), (.06, .52), (.34, .48), (.44, .30), (.36, -.30), (.10, -.42)]],
    [[(0, .3), (.18, .6), (.36, .3), (.54, .6), (.72, .3)]],
    [[(.10, .8), (.02, .4), (.14, .1), (.34, .14), (.40, .5), (.32, .82)], [(.40, .5), (.62, .95), (.74, .80)]],
    [[(.04, .78), (.22, .10), (.40, .80)], [(.40, .80), (.52, 1.05), (.64, .92)]],
]


def _script(parent, box, lines, mat, size=.07, seed=1, place=None, ragged=.18, k=1.0):
    """Lines of the unknown writing inside box (x0, x1, top). place(x, z) gives the point on a bent page."""
    r = random.Random(seed)
    place = place or (lambda x, z: (x, 0, z))
    cu = bpy.data.curves.new("glyphs", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = "3D", size * .060 * k, 1, 3
    cu.materials.append(mat)
    x0, x1, z = box
    for j in range(lines):
        x = x0 + (size * 2 if j == 0 else 0)
        end = x1 - (ragged * (x1 - x0) * r.random() if j % 4 != 3 else .45 * (x1 - x0) * r.random())
        while x < end:
            for _ in range(r.randrange(2, 7)):               # one word
                g = r.choice(_G)
                for stroke in g:
                    sp = cu.splines.new("NURBS")
                    sp.points.add(len(stroke) - 1)
                    sp.use_endpoint_u, sp.order_u = True, 3
                    for p, (a, b) in zip(sp.points, stroke):
                        p.co = (*place(x + a * size, z + (b - .4) * size), 1)
                        p.radius = .75 + .6 * r.random()
                x += size * (.62 if g is not _G[3] and g is not _G[7] else .86)
                if x > end:
                    break
            x += size * .55
        z -= size * 2.05
    return st.link(bpy.data.objects.new("glyphs", cu), parent)


def _vellum(name="vellum", glow=.03):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.7, "Detail": 9, "Roughness": .62}).outputs[0]
    f = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 26, "Detail": 5}).outputs[0]
    col = n.ramp(n.math("ADD", n.math("MULTIPLY", a, .8), n.math("MULTIPLY", f, .2)), [(.34, (.340, .215, .105)), (.48, (.600, .455, .270)), (.64, (.730, .610, .410))])
    n.link(col, b.inputs["Base Color"])
    n.link(col, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value, b.inputs["Roughness"].default_value = glow, .72
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", a, n.math("MULTIPLY", f, .2)), "Strength": .3, "Distance": .03}).outputs[0], b.inputs["Normal"])
    return m


def _ink():
    return _get("galink", (.030, .014, .006), (.095, .046, .020), (.6, .8), 8, .1)


WASH = (((.030, .105, .040), (.110, .230, .085)), ((.040, .105, .230), (.120, .235, .400)), ((.300, .060, .030), (.540, .150, .075)), ((.420, .250, .040), (.680, .460, .110)), ((.130, .060, .160), (.290, .160, .330)))


def _wash(i):
    a, b = WASH[i % 5]
    return _get("wash%d" % (i % 5), a, b, (.75, .92), 3.2, .15, 6)


def _leaf_outline(kind, n=26):
    """A flat leaf along +x, length 1: 0 plain, 1 saw-edged, 2 five-fingered, 3 round, 4 like a hand of flames."""
    up, dn = [], []
    for i in range(n + 1):
        u = i / n
        w = .24 * math.sin(math.pi * u ** .8)
        if kind == 1:
            w *= 1 + .38 * abs(math.sin(u * 22))
        elif kind == 2:
            w = .10 * math.sin(math.pi * u) + .30 * abs(math.sin(u * math.pi * 2.5)) * (1 - u * .6)
        elif kind == 3:
            w = .46 * math.sqrt(max(0, 1 - (2 * max(0, u - .15) / .85 - 1) ** 2)) if u > .15 else .02
        elif kind == 4:
            w = .16 * math.sin(math.pi * u) * (1 + .8 * math.sin(u * 15))
        up.append((u, w))
        dn.append((u, -w))
    return up + dn[::-1][1:-1]


def _drawnplant(parent, x, z, k, seed, place, leafkind=1, bloom=2):
    """A plant that grows nowhere on Earth, inked and washed with colour, laid flat on a page."""
    r, ink = random.Random(seed), _ink()

    def flat(name, pts, mat, off=.004):
        n = len(pts)
        c = (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)
        q = [place(*c, off)] + [place(*p, off) for p in pts]
        st.mesh_obj(name, q, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], mat, False, parent)
        st.tube("inkline", [place(*p, off + .003) for p in pts + pts[:1]], .0042 * k ** .5, ink, parent)

    def turned(pts, ox, oz, a, s):
        return [(ox + s * (p[0] * math.cos(a) - p[1] * math.sin(a)), oz + s * (p[0] * math.sin(a) + p[1] * math.cos(a))) for p in pts]
    stem = [(x + .05 * k * math.sin(i * .9 + seed), z + k * (1.05 * i / 10)) for i in range(11)]
    flat("stemwash", [(a - .020 * k, b) for a, b in stem] + [(a + .020 * k, b) for a, b in stem[::-1]], _wash(0 if seed % 2 else 3))
    for i in range(6):
        a, b = stem[2 + i]
        sd = -1 if i % 2 else 1
        ang = (.45 + .2 * r.random()) if sd > 0 else math.pi - (.45 + .2 * r.random())
        flat("leafwash", turned(_leaf_outline(leafkind), a, b, ang, k * (.50 - .045 * i)), _wash(0 if i % 3 else 1))
        e = turned([(0, 0), (.5, 0), (.92, 0)], a, b, ang, k * (.50 - .045 * i))
        st.tube("inkline", [place(*p, .009) for p in e], .003 * k ** .5, ink, parent)
    for i in range(7):                                        # root like a clenched hand
        a = -math.pi / 2 + (i - 3) * .30
        L = k * r.uniform(.22, .42)
        flat("rootwash", turned([(0, -.09), (.4, -.07), (1, -.015), (1, .015), (.4, .07), (0, .09)], x + (i - 3) * .02 * k, z + .01, a, L), _wash(3 if i % 2 else 2))
    a, b = stem[-1]
    for i in range(9):                                        # blossom
        flat("petalwash", turned(_leaf_outline(3 if bloom != 1 else 0, 12), a, b, TAU * i / 9, k * .22), _wash(bloom))
    flat("heartwash", turned([(math.cos(TAU * i / 14), math.sin(TAU * i / 14)) for i in range(14)], a, b, 0, k * .070), _wash(3))


def voy_book(ctx):
    """Candlelight in a stone study: a small old book, seen huge, open on its stand. Strange plants, neat brown writing in letters no one knows, and a page slowly turning by itself."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(408)
    st.world_color((.020, .013, .010), .5)
    stone = dr.blocks("studywall", (.052, .042, .034), (.170, .140, .112), (.030, .024, .020), (.7, .7, .7), 1.0, .6, (.8, .95))
    st.box("wall", (16, .3, 9), (0, 5.2, 4.5), stone, 0)
    st.box("floor", (16, 22, .1), (0, 0, -.05), gs._planks("studyfloor", (.034, .020, .012), (.120, .074, .044), .26), 0)
    wood, iron, brass = gs._wood("oakdark", (.040, .022, .012), (.145, .084, .046)), _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4), _get("lampbrass", (.33, .21, .06), (.60, .42, .15), (.2, .35), 5, .2, metallic=1)
    # shelves of old books and jars
    for z in (1.5, 2.9, 4.3, 5.7):
        for x0, x1 in ((-4.4, -.9), (3.4, 6.6)):
            st.box("shelf", (x1 - x0, .55, .09), ((x0 + x1) / 2, 4.85, z), wood, .01)
            x = x0 + .1
            while x < x1 - .25:
                if r.random() < .16:
                    st.lathe("jar", [(0, 0), (.13, 0), (.15, .05), (.15, .34), (.09, .42), (.10, .47), (0, .47)], _get("jar%d" % (int(x * 10) % 2), *(((.05, .10, .09), (.14, .24, .21)) if int(x * 10) % 2 else ((.20, .10, .04), (.42, .24, .12))), (.1, .3), 3, .1), 24).location = (x + .16, 4.85, z + .045)
                    x += .36
                    continue
                w, h_ = r.uniform(.09, .20), r.uniform(.62, 1.02)
                c = r.choice((((.055, .018, .012), (.160, .060, .038)), ((.020, .034, .026), (.066, .100, .076)), ((.080, .056, .030), (.225, .165, .098)), ((.018, .022, .040), (.060, .072, .115))))
                st.box("spine", (w, .40, h_), (x + w / 2, 4.82, z + .045 + h_ / 2), _get("spine%d" % int(c[1][0] * 1000), c[0], c[1], (.55, .8), 5, .4, 16), .012, (0, .10 if r.random() < .12 else 0, 0))
                x += w + .012
    # the stand
    X, Y, Z = 1.45, 1.5, 2.55
    st.lathe("standfoot", [(0, 0), (.62, 0), (.60, .08), (.20, .20), (.11, .5), (.16, .62), (.10, .74), (.10, 1.2), (.17, 1.32), (0, 1.34)], wood, 40).location = (X, Y + .35, 0)
    B = st.empty("bookstand", (X, Y, Z))
    B.rotation_euler = (-.42, 0, -.10)
    st.box("rest", (3.7, .10, 2.6), (0, .22, -.02), wood, .03, parent=B)
    st.box("ledge", (3.7, .42, .10), (0, .04, -1.30), wood, .02, parent=B)
    st.box("cover", (3.42, .05, 2.42), (0, .13, .0), _get("limpcover", (.200, .130, .070), (.420, .300, .180), (.7, .9), 3, .6, 12), .02, parent=B)
    W, H = 1.62, 2.26
    bend = lambda x: -.20 * (abs(x) / W) ** .55 * (1 - .62 * (abs(x) / W) ** 2.2) - .015
    vel, ink = _vellum(), _ink()

    def sheet(e, sd, off=0.0):
        N, M_ = 26, 22
        wav = lambda x, z: .014 * math.sin(z * 5 + x * 3) * (abs(x) / W) ** 2
        v = [(sd * W * i / N, bend(W * i / N) + off + wav(W * i / N, z), z) for z in [-H / 2 + H * j / M_ for j in range(M_ + 1)] for i in range(N + 1)]
        return st.mesh_obj("page", v, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(M_) for i in range(N)], vel, True, e)
    for i in range(6):
        for sd in (-1, 1):
            o = sheet(B, sd, .10 - .019 * i)
            o.scale = (1 - .006 * (5 - i), 1, 1 - .004 * (5 - i))
    wav = lambda x, z: .014 * math.sin(z * 5 + abs(x) * 3) * (abs(x) / W) ** 2
    place = lambda x, z, off=.004: (x, bend(x) + .005 + wav(x, z) - off, z)
    _drawnplant(B, -.86, -.42, .98, 3, place, 2, 1)
    _script(B, (-1.46, -.94, .92), 6, ink, .062, 4, place)
    _script(B, (-.70, -.20, .92), 7, ink, .062, 5, place)
    _script(B, (-1.46, -1.02, -.20), 5, ink, .062, 6, place)
    _script(B, (-1.46, -.20, -.96), 2, ink, .062, 7, place)
    _script(B, (.22, 1.46, .92), 6, ink, .062, 8, place)
    _drawnplant(B, 1.14, -.62, .74, 6, place, 1, 2)
    _script(B, (.22, .80, .10), 9, ink, .062, 9, place)
    T = st.empty("turning", (0, .0, 0), B)                    # the page that turns
    sheet(T, 1, -.01)
    for sd_, seed in ((-1, 21), (1, 22)):
        _script(T, (.22, 1.46, .92), 15, ink, .062, seed, lambda x, z, off=.004: (x, bend(x) - .006 + wav(x, z) + (.004 if sd_ > 0 else -.010), z))
    for f in range(0, F + 2, 2):
        u = st.smooth((f / F - .18) / .62)
        T.rotation_euler = (0, 0, -math.pi * u)
        T.keyframe_insert("rotation_euler", frame=f)
    # candles, quill, spectacles
    for x, y, z, s in ((-.95, 1.4, 1.9, 1.0), (4.05, 1.7, 2.2, 1.2), (3.5, 2.5, 1.7, .9)):
        st.lathe("candlestand", [(0, 0), (.34, 0), (.30, .06), (.05, .14), (.04, z - .28), (.15, z - .24), (.16, z - .20), (0, z - .20)], brass, 32).location = (x, y, 0)
        st.lathe("candle", [(0, 0), (.065, 0), (.062, .40 * s), (.040, .42 * s), (0, .40 * s)], _get("beeswax", (.52, .38, .18), (.76, .62, .38), (.35, .5), 3, .1), 24).location = (x, y, z - .20)
        dr.flame(ctx, (x, y, z - .20 + .44 * s), .16, 150, None, int(x * 5))
    q = st.light("AREA", (X - 1.4, Y - 2.8, Z + 1.6), (X, Y, Z), 105, (1, .78, .50), 1.4)
    q.visible_glossy = q.visible_camera = False
    st.motes(80, ((-3, 5), (-2, 4), (.6, 5)), .006, st.glow("dustgold", (1, .78, .45), 2.0), F, (.02, 0, .03), 5)
    st.light("AREA", (-3.6, -4.6, 4.4), (-.4, -.2, .6), 105, (1, .74, .48), 2.2).visible_glossy = False
    st.light("AREA", (4.6, -3.2, 5.0), (1, 2.6, 1.4), 120, (.46, .56, 1), 2.6).visible_glossy = False
    st.camera((-.5, -7.6, 2.6), (.40, 1.5, 2.30), ctx.move, ctx.amount, F, 31, (1.4, 1.2, 2.5), 4.5)
    st.grade(bloom=.6, threshold=1.0, exposure=.16)


def _realplant(ctx, r, loc, k, seed):
    """One of the drawn plants, alive: fleshy stem, impossible leaves, a blossom like a sun or a trumpet, roots that grip like fingers."""
    x, y, z = loc
    e = st.empty("plant", (x, y, z))
    e.rotation_euler = (0, 0, r.uniform(-.6, .6))
    kind, bloom = seed % 5, seed % 4
    green = [_get("plantleaf%d" % i, a, b, (.35, .6), 2.2, .5, 10) for i, (a, b) in enumerate((((.014, .070, .024), (.080, .220, .060)), ((.020, .075, .090), (.080, .215, .220)), ((.090, .100, .018), (.280, .270, .060))))]
    stem = _get("plantstem", (.060, .085, .024), (.200, .220, .070), (.4, .6), 3, .4, 10)
    root = _get("plantroot", (.120, .055, .024), (.330, .180, .090), (.6, .85), 3, .8, 12)
    col = [_get("petal%d" % i, a, b, (.35, .55), 2, .3, 9) for i, (a, b) in enumerate((((.36, .050, .024), (.72, .150, .070)), ((.050, .110, .360), (.150, .300, .680)), ((.50, .28, .020), (.86, .58, .080)), ((.200, .050, .260), (.460, .170, .540))))][bloom]
    H = 2.6
    pts = [(.10 * math.sin(i * .8 + seed), .06 * math.sin(i * .6 + seed * 2), H * i / 10) for i in range(11)]
    st.tube("stem", pts, .075, stem, e, lambda u: 1.35 - .75 * u)
    for i in range(9):
        a = TAU * i / 9 + r.uniform(-.2, .2)
        L = r.uniform(.40, .80)
        st.tube("rootfinger", [(0, 0, .22), (.30 * L * math.cos(a), .30 * L * math.sin(a), .20), (.72 * L * math.cos(a), .72 * L * math.sin(a), .10), (L * math.cos(a), L * math.sin(a), -.06)], .060, root, e, lambda u: 1.3 - 1.0 * u)
    for i in range(10):
        a = i * 2.4 + r.uniform(-.2, .2)
        p = Vector(pts[2 + int(i * .62)])
        L = 1.05 - .055 * i
        out = _leaf_outline(kind, 26)
        c = len(out)
        q = st.empty("leafstalk", tuple(p), e)
        q.rotation_euler = (0, 0, a)
        dip = lambda u, w: (L * u * math.cos(.5 - .9 * u), L * w, L * (.50 * math.sin(math.pi * .62 * u) + .30 * abs(w) - .10 * u))
        v = [dip(u, w) for u, w in out] + [dip(j / 26, 0) for j in range(27)]
        f = []
        for j in range(26):
            f.append((c + j, c + j + 1, min(j + 1, 26), j))
            f.append((c + j, (c - j) % c, (c - j - 1) % c if j < 25 else 26, c + j + 1))
        st.mesh_obj("bigleaf", v, f, green[(i + seed) % 3], True, q)
        st.tube("rib", [tuple(Vector(dip(j / 6, 0)) + Vector((0, 0, .006))) for j in range(7)], .013, stem, q, lambda u: 1.4 - 1.1 * u)
        dr.swing(q, ctx, .035, 1.0, i + seed, 1, 6)
    b = st.empty("bloom", pts[-1], e)
    b.rotation_euler = (.75, 0, 0)
    if bloom % 2 == 0:                                        # a sun
        for ring, (n, L) in enumerate(((16, .62), (12, .42))):
            for i in range(n):
                p = st.empty("petalhinge", (0, 0, .02 * ring), b)
                p.rotation_euler = (0, -.22 - .3 * ring, TAU * i / n + ring * .2)
                o = _leaf_outline(0, 10)
                st.mesh_obj("petal", [(.10 + L * u, L * .75 * w, .10 * math.sin(u * 3)) for u, w in o] + [(.10 + L * .5, 0, .13)], [(j, (j + 1) % len(o), len(o)) for j in range(len(o))], col, True, p)
        dr.ball("heart", .17, _get("bloomheart", (.10, .040, .012), (.34, .17, .040), (.6, .9), 9, 1.0, 30), (0, 0, .04), b, .6, 28)
    else:                                                     # a trumpet with a fringe
        st.lathe("trumpet", [(.05, -.1), (.08, .10), (.14, .30), (.30, .48), (.52, .56), (.50, .57), (.28, .50), (.12, .30), (.06, .10)], col, 44, b)
        for i in range(12):
            a = TAU * i / 12
            st.tube("fringe", [(.46 * math.cos(a), .46 * math.sin(a), .56), (.60 * math.cos(a), .60 * math.sin(a), .58), (.68 * math.cos(a), .68 * math.sin(a), .48)], .016, col, b)
        for i in range(5):
            a = TAU * i / 5
            st.tube("stamen", [(0, 0, .2), (.06 * math.cos(a), .06 * math.sin(a), .5), (.10 * math.cos(a), .10 * math.sin(a), .72)], .010, _get("bloomheart", (.10, .040, .012), (.34, .17, .040), (.6, .9), 9, 1.0, 30), b)
            dr.ball("pollen", .028, st.glow("pollen", (1, .72, .22), 2.0), (.10 * math.cos(a), .10 * math.sin(a), .73), b, 1, 12)
    dr.swing(b, ctx, .05, .9, seed, 1, 6)
    e.scale = (k,) * 3
    return e


def voy_garden(ctx):
    """The book's drawings grown to life at dawn: plants that match nothing on Earth, with hand-like roots and sun-like flowers, in soft mist."""
    F, r = ctx.frames, random.Random(113)
    sky._daysky((.090, .200, .330), (1.0, .74, .48), .82, .4)
    soil = _get("gardensoil", (.034, .026, .014), (.130, .105, .055), (.85, .98), 1.4, .9, 20)
    h = lambda x, y: (.16 * st.fbm(x, y, 2.0, 6, 2) + .9 * st.smooth((y - 9) / 8)) * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("garden", 50, 420, h, soil, (0, 18))
    for i, (x, y, k, s) in enumerate(((1.55, 1.5, 1.45, 2), (3.55, 3.3, 1.55, 1), (-.75, 3.9, 1.35, 8), (-3.0, 5.4, 1.6, 6), (1.3, 5.6, 1.7, 7), (5.6, 6.6, 1.8, 4), (-5.2, 8.4, 1.8, 9), (3.4, 8.6, 1.9, 5), (-1.6, 9.0, 1.8, 3), (7.4, 10, 2.0, 2))):
        _realplant(ctx, r, (x, y, h(x, y) - .02), k, s)
    grass = [dr.tuft("gardengrass%d" % i, _get("gardengreen%d" % i, a, b, (.6, .85), 5, .2), 60, .30, .18, i) for i, (a, b) in enumerate((((.024, .070, .018), (.095, .190, .050)), ((.060, .085, .020), (.180, .220, .065))))]
    for i in range(330):
        x, y = r.uniform(-8, 10), -1.8 + 14 * r.random() ** 1.4
        if math.hypot(x + 1.1, y + 2.4) > 1.0 and not (abs(x + .8) < .9 and y < 0):
            dr.copy(grass[i % 2], (x, y, h(x, y) - .02), (0, 0, r.uniform(0, 6)), r.uniform(.5, 1.3))
    st.motes(90, ((-4, 6), (-2, 8), (.3, 4)), .010, st.glow("spores", (1, .86, .50), 2.4), F, (.05, 0, .06), 5)
    st.light("SUN", (-7, -3, 5), (1.5, 3, 1), 3.4, (1, .80, .54), .03)
    st.light("AREA", (4.8, -4.4, 5.0), (1.5, 1.5, 1.4), 330, (.60, .80, 1), 3).visible_glossy = False
    st.light("AREA", (1.0, 7.5, 6.0), (1.5, 2, 1.4), 420, (1, .82, .56), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 28, (1.5, 1.2, 2.2), 5)
    st.grade((.88, .72, .52), 7, 32, .38, .6, 1.0, .02)


def voy_stars(ctx):
    """Inside the book's sky pages: huge rings of vellum turn slowly around a sun with a face-like glow, written all round in the unknown letters, among floating stars."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(68)
    st.world_stars(.9, (.006, .008, .024))
    fl, n, b = st.material("nightfloor")
    b.inputs["Base Color"].default_value = (.020, .024, .050, 1)
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 1.0, "Detail": 8}).outputs[0]
    n.link(n.add("ShaderNodeMapRange", {"Value": a, "To Min": .10, "To Max": .42}).outputs[0], b.inputs["Roughness"])
    st.box("floor", (60, 60, .1), (0, 20, -.05), fl, 0)
    C = st.empty("wheelheart", (1.45, 4.2, 3.75))
    C.rotation_euler = (.10, 0, .12)
    vel, ink, gold = _vellum("vellumglow", .16), _ink(), _get("lampbrass", (.33, .21, .06), (.60, .42, .15), (.2, .35), 5, .2, metallic=1)

    def ring(r0, r1, y, spin, tone, letters, stars):
        e = st.empty("ring", (0, y, 0), C)
        N = 140
        v = [(q * math.cos(TAU * i / N), 0, q * math.sin(TAU * i / N)) for q in (r0, (r0 + r1) / 2, r1) for i in range(N)]
        st.mesh_obj("ringskin", v, [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(2) for i in range(N)], tone, True, e)
        for q in (r0, r1):
            st.tube("ringedge", [(q * math.cos(TAU * i / 100), 0, q * math.sin(TAU * i / 100)) for i in range(101)], .022, gold, e)
        if letters:
            R = (r0 + r1) / 2
            _script(e, (0, TAU * R - .3, 0), 1, ink, letters, int(r0 * 10), lambda x, z, off=0: ((R + z) * math.cos(math.pi / 2 - x / R), -.014, (R + z) * math.sin(math.pi / 2 - x / R)), 0, 1.3)
        for i in range(stars):
            a_ = TAU * i / stars
            R = (r0 + r1) / 2
            s = min(.17, (r1 - r0) * .36)
            pts = [(R * math.cos(a_) + s * (1 if q % 2 == 0 else .42) * math.sin(TAU * q / 16), -.016, R * math.sin(a_) + s * (1 if q % 2 == 0 else .42) * math.cos(TAU * q / 16)) for q in range(16)]
            st.mesh_obj("inkstar", [(R * math.cos(a_), -.020, R * math.sin(a_))] + pts, [(0, 1 + q, 1 + (q + 1) % 16) for q in range(16)], _wash((1, 2, 3)[i % 3]), False, e)
            st.tube("inkline", pts + pts[:1], .006, ink, e)
        for f in (0, F):
            e.rotation_euler = (0, spin * f / fps, 0)
            e.keyframe_insert("rotation_euler", frame=f)
        for c in e.animation_data.action.fcurves:
            for q in c.keyframe_points:
                q.interpolation = "LINEAR"
    blue = _wash(1)
    ring(.95, 1.32, -.16, .16, vel, .20, 0)
    ring(1.40, 1.86, -.08, -.11, blue, 0, 17)
    ring(1.94, 2.34, 0, .08, vel, .21, 0)
    ring(2.42, 2.86, .08, -.055, vel, 0, 29)
    ring(2.94, 3.26, .16, .04, blue, 0, 0)
    sunm = st.glow("sunheart", (1, .62, .20), 3.0)
    dr.ball("sun", .50, sunm, (0, -.30, 0), C, 1, 48)
    ray = st.empty("rays", (0, -.24, 0), C)
    for i in range(24):
        a_ = TAU * i / 24
        L = .92 if i % 2 == 0 else .74
        st.mesh_obj("ray", [(.52 * math.cos(a_ - .10), 0, .52 * math.sin(a_ - .10)), (.52 * math.cos(a_ + .10), 0, .52 * math.sin(a_ + .10)), (L * math.cos(a_ + (.10 if i % 2 else 0)), -.02, L * math.sin(a_ + (.10 if i % 2 else 0)))], [(0, 1, 2)], st.glow("sunray", (1, .46, .12), 1.8), False, ray)
    for f in (0, F):
        ray.rotation_euler = (0, .12 * f / fps, 0)
        ray.keyframe_insert("rotation_euler", frame=f)
    star = st.glow("paperstar", (1, .84, .52), 2.6)
    for i in range(22):
        x, y, z, s = r.uniform(-5.5, 7.5), r.uniform(1.5, 10), r.uniform(1.2, 7.8), r.uniform(.07, .16)
        if math.hypot(x - 1.45, z - 3.75) < 3.5 or (abs(x + 1) < 1 and y < 3):
            continue
        e = st.empty("floatstar", (x, y, z))
        st.mesh_obj("starleaf", [(0, -.04, 0)] + [(s * (1 if q % 2 == 0 else .40) * math.sin(TAU * q / 12), 0, s * (1 if q % 2 == 0 else .40) * math.cos(TAU * q / 12)) for q in range(12)], [(0, 1 + q, 1 + (q + 1) % 12) for q in range(12)], star, False, e)
        dr.swing(e, ctx, .4, .8, i, 1)
    q = st.light("POINT", (1.45, 3.3, 3.75), (0, 0, 0), 330, (1, .68, .32), .5)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-2.6, -.6, 6.0), (1.4, 4.2, 3.6), 520, (1, .82, .56), 2.6).visible_glossy = False
    st.light("AREA", (-3.6, -4.6, 4.4), (-.4, -.6, .8), 150, (1, .84, .62), 2.2).visible_glossy = False
    st.light("AREA", (4.6, -3.0, 5.0), (1, 2.6, 1.4), 220, (.42, .56, 1), 2.6).visible_glossy = False
    q = st.light("SPOT", (-1.0, 1.6, 6.4), (-.9, .4, 0), 700, (.62, .74, 1), 1.2)
    q.data.spot_size, q.data.spot_blend, q.visible_glossy = .95, 1.0, False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.75), ctx.move, ctx.amount, F, 28, (1.45, 3.8, 3.6), 6)
    st.grade(bloom=.75, threshold=.95, exposure=.12)


def voy_gold(ctx):
    """An emperor's chamber of wonders in Prague: the little book on a velvet cushion, and six hundred gold ducats spilling out of the chest that paid for it."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(600)
    st.world_color((.022, .014, .012), .5)
    st.box("wall", (16, .3, 10), (0, 5.4, 5), _get("damask", (.075, .012, .014), (.200, .040, .036), (.7, .9), 1.6, .3, 8), 0)
    m, n, b = st.material("marblecheck")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    ck = n.add("ShaderNodeTexChecker", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Rotation": (0, 0, .785)}).outputs[0], "Scale": 1.1}).outputs["Fac"]
    ve = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.6, "Detail": 10, "Distortion": 1.4}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: ck, 6: n.ramp(ve, [(.4, (.018, .016, .018)), (.62, (.060, .050, .052))]), 7: n.ramp(ve, [(.38, (.30, .24, .19)), (.62, (.52, .45, .37))])}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .18
    st.box("floor", (16, 22, .1), (0, 0, -.05), m, 0)
    gold, wood, iron = _get("coingold", (.52, .30, .050), (.90, .62, .18), (.16, .30), 6, .2, metallic=1), gs._wood("oakdark", (.040, .022, .012), (.145, .084, .046)), _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4)
    for x in (-3.4, 0.2, 5.0):                                # gilded pilasters and candle arms
        st.box("pilaster", (.60, .22, 9), (x, 5.15, 4.5), wood, .03)
        for s in (-.2, .2):
            st.tube("gilt", [(x + s, 5.02, 0), (x + s, 5.02, 4), (x + s, 5.02, 9)], .026, gold)
    # cabinet with curiosities
    st.box("cabinet", (3.6, .8, .12), (2.6, 4.7, 3.0), wood, .02)
    st.box("cabinet", (3.6, .8, .12), (2.6, 4.7, 4.55), wood, .02)
    for i, x in enumerate((1.2, 2.2, 3.2, 4.0)):
        if i % 2 == 0:
            st.lathe("goblet", [(0, 0), (.17, 0), (.15, .03), (.03, .10), (.03, .30), (.05, .33), (.16, .44), (.19, .68), (.175, .68), (.14, .46), (0, .38)], gold, 32).location = (x, 4.6, 3.06)
        else:
            e = st.empty("armillary", (x, 4.6, 3.50))
            for q in range(4):
                o = st.tube("hoop", [(.30 * math.cos(TAU * j / 40), .30 * math.sin(TAU * j / 40), 0) for j in range(41)], .012, gold, e)
                o.rotation_euler = (q * .8, q * .5, 0)
            dr.ball("core", .07, gold, (0, 0, 0), e, 1, 18)
            st.tube("armstem", [(0, 0, -.44), (0, 0, -.36), (0, 0, -.29)], .03, gold, e)
            dr.swing(e, ctx, .3, .5, i, 2)
    for i, x in enumerate((1.4, 2.3, 3.3)):
        st.lathe("shell", [(0, 0), (.20, .03), (.27, .14), (.22, .28), (.10, .40), (0, .46)], _get("nautilus", (.46, .28, .19), (.78, .62, .50), (.12, .3), 2.4, .2, 8), 32).location = (x, 4.6, 4.62)
    # the table with a cloth, the cushion, the book
    X, Y, T = 1.35, 1.5, 1.45
    cloth = _get("tablevelvet", (.020, .032, .100), (.066, .095, .260), (.75, .95), 3, .4, 14)
    N, v, f = 90, [], []
    for j, (k, z) in enumerate(((0, T), (.85, T), (1.0, T - .02), (1.03, T - .3), (1.08, T - .8), (1.16, .03))):
        for i in range(N):
            a_ = TAU * i / N
            c, s = math.cos(a_), math.sin(a_)
            q = 1 / (abs(c) ** 5 + abs(s) ** 5) ** .2
            w = 1 + (.045 * math.sin(a_ * 14) + .03 * math.sin(a_ * 9 + 1)) * max(0, (T - z) / T) * 1.2
            v.append((X + 1.75 * k * q * c * w, Y + .95 * k * q * s * w, z))
    st.mesh_obj("tablecloth", v, [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(5) for i in range(N)], cloth, True)
    st.tube("fringe", [(p[0], p[1], .06) for p in v[-N:]] + [(v[-N][0], v[-N][1], .06)], .035, gold)
    cu = dr.ball("cushion", 1, _get("cushionred", (.150, .012, .016), (.380, .045, .045), (.7, .9), 3, .3, 14), (X - .55, Y - .1, T + .17), None, 1, 48)
    cu.scale = (.80, .58, .20)
    for sx in (-1, 1):
        for sy in (-1, 1):
            dr.ball("tassel", .055, gold, (X - .55 + sx * .62, Y - .1 + sy * .42, T + .12), None, 1.4, 14)
    B = st.empty("smallbook", (X - .55, Y - .22, T + .60))
    B.rotation_euler = (-.55, 0, -.12)
    st.box("bookblock", (.80, .20, 1.10), (0, 0, 0), _vellum(), .015, parent=B)
    cov = _get("limpcover", (.200, .130, .070), (.420, .300, .180), (.7, .9), 3, .6, 12)
    st.box("bookcover", (.86, .03, 1.16), (0, -.115, 0), cov, .01, parent=B)
    st.box("bookcover", (.86, .03, 1.16), (0, .115, 0), cov, .01, parent=B)
    st.box("bookspine", (.05, .25, 1.16), (-.42, 0, 0), cov, .02, parent=B)
    _script(B, (-.26, .28, .16), 3, _ink(), .082, 4, lambda x, z, off=0: (x, -.134, z), .1, 1.2)
    # chest and ducats
    CX, CY = X + 1.0, Y - .05
    st.box("chest", (.92, .60, .50), (CX, CY, T + .25), wood, .02)
    for x in (-.36, 0, .36):
        st.box("strap", (.07, .63, .53), (CX + x, CY, T + .255), iron, .008)
    L = st.empty("chestlid", (CX, CY + .30, T + .50))
    L.rotation_euler = (-1.95, 0, 0)
    st.box("lidboard", (.92, .60, .10), (0, -.30, .05), wood, .02, parent=L)
    for x in (-.36, 0, .36):
        st.box("strap", (.07, .62, .12), (x, -.30, .055), iron, .008, parent=L)
    coin = dr.hide(st.lathe("ducat", [(0, .010), (.050, .010), (.054, .013), (.060, .013), (.060, 0), (0, 0)], gold, 22))
    for i in range(230):
        a_, q = r.uniform(0, TAU), r.random() ** .5
        dr.copy(coin, (CX + .40 * q * math.cos(a_), CY + .24 * q * math.sin(a_), T + .47 + .17 * (1 - q) + r.uniform(0, .02)), (r.uniform(-.5, .5), r.uniform(-.5, .5), a_), 1)
    for i in range(170):
        a_, q = r.uniform(-2.9, -.2), abs(r.gauss(0, .30))
        x, y = CX + (.25 + q) * math.cos(a_) * 1.3, CY - .30 + (.05 + q) * math.sin(a_) * .75
        if abs(x - X) < 1.7 and y > Y - .92 and x > X - .1:
            dr.copy(coin, (x, y, T + .004 + .055 * max(0, 1 - q * 3.2) * r.random() * 2), (r.uniform(-.15, .15), r.uniform(-.15, .15), a_), 1)
    for i in range(12):                                       # a few still falling from the heap
        o = dr.copy(coin, (0, 0, 0), (0, 0, 0), 1)
        t0, x, sp = .3 + .38 * i, CX + r.uniform(-.36, .36), r.uniform(.12, .32)
        for f_ in range(0, F + 2, 2):
            t = max(0, f_ / fps - t0)
            u = min(1, t / .36)
            o.location = (x + .1 * u, CY - .26 - sp * u, T + .58 + .30 * u - (.86 + .005 * i) * u * u)
            o.rotation_euler = (9 * u, 5 * u, i)
            o.keyframe_insert("location", frame=f_)
            o.keyframe_insert("rotation_euler", frame=f_)
    for x, y, z in ((-1.2, 3.4, 2.6), (4.3, 2.6, 2.8), (3.5, 3.8, 2.3)):
        st.lathe("candlestand", [(0, 0), (.34, 0), (.30, .06), (.05, .14), (.04, z - .28), (.15, z - .24), (.16, z - .20), (0, z - .20)], gold, 32).location = (x, y, 0)
        st.lathe("candle", [(0, 0), (.065, 0), (.062, .46), (.040, .48), (0, .46)], _get("beeswax", (.52, .38, .18), (.76, .62, .38), (.35, .5), 3, .1), 24).location = (x, y, z - .20)
        dr.flame(ctx, (x, y, z + .30), .17, 190, None, int(x * 5))
    q = st.light("AREA", (X - 1.0, Y - 2.8, T + 2.6), (X + .2, Y, T + .4), 170, (1, .80, .52), 1.4)
    q.visible_camera = False
    st.motes(60, ((-3, 5), (-2, 4), (.6, 5)), .006, st.glow("dustgold", (1, .78, .45), 2.0), F, (.02, 0, .03), 5)
    st.light("AREA", (-3.6, -4.6, 4.4), (-.4, -.2, .6), 130, (1, .76, .52), 2.2).visible_glossy = False
    st.light("AREA", (4.6, -3.2, 5.0), (1, 2.6, 1.4), 150, (.50, .60, 1), 2.6).visible_glossy = False
    st.camera((-.5, -7.2, 2.9), (.45, 1.5, 1.95), ctx.move, ctx.amount, F, 33, (1.4, 1.2, 1.9), 4.5)
    st.grade(bloom=.6, threshold=1.0, exposure=.18)


def voy_code(ctx):
    """1940s: a cryptologists' room at night. Green-shaded lamps, a blackboard full of unknown letters and crossed-out guesses, stacks of punch cards, and people who broke wartime codes, stuck."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1944)
    st.world_color((.016, .015, .016), .5)
    st.box("floor", (16, 22, .1), (0, 0, -.05), gs._planks("officefloor", (.040, .026, .016), (.140, .092, .058), .22), 0)
    st.box("wall", (16, .3, 10), (0, 5.6, 5), _get("officewall", (.070, .082, .066), (.185, .200, .160), (.85, .97), 1.2, .3), 0)
    wood, iron, chalk = gs._wood("deskoak", (.080, .046, .024), (.265, .165, .092)), _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4), st.glow("chalk", (.74, .76, .70), .55)
    # blackboard
    X, Z, W, H = 1.45, 3.85, 4.7, 2.9
    st.box("board", (W, .08, H), (X, 5.30, Z), _get("blackboard", (.012, .022, .018), (.040, .062, .052), (.75, .92), .9, .2, 5), 0)
    for s in (-1, 1):
        st.box("boardframe", (.14, .14, H + .28), (X + s * (W / 2 + .06), 5.27, Z), wood, .02)
        st.box("boardframe", (W + .28, .14, .14), (X, 5.27, Z + s * (H / 2 + .06)), wood, .02)
    st.box("chalktray", (W, .20, .05), (X, 5.16, Z - H / 2 - .02), wood, .01)
    at = lambda x, z, off=0: (x, 5.245, z)
    _script(None, (X - 2.15, X + .35, Z + 1.12), 3, chalk, .21, 3, at, .1, 1.25)
    for i in range(3):
        wow._text(("= ? ? ?", "NOT LATIN", "NOT A CIPHER WE KNOW")[i], (.26, .20, .125)[i], chalk, (X + 1.35, 5.24, Z + 1.08 - .43 * i), extrude=.001)
    _script(None, (X - 2.15, X - .2, Z - .30), 2, chalk, .16, 8, at, .1, 1.25)
    for q in range(2):
        st.tube("strike", [(X - 2.2, 5.24, Z - .30 - q * .33), (X - 1.2, 5.24, Z - .26 - q * .33), (X - .2, 5.24, Z - .32 - q * .33)], .010, chalk)
    for i in range(12):                                       # how often each sign turns up
        h_ = 1.05 / (1 + i * .55)
        st.box("bar", (.13, .012, h_), (X + .35 + .17 * i, 5.245, Z - 1.20 + h_ / 2), chalk, 0)
    st.tube("axis", [(X + .22, 5.24, Z + .02), (X + .22, 5.24, Z - 1.2), (X + 2.3, 5.24, Z - 1.2)], .009, chalk)
    # long desk, papers, lamps, machine
    DX, DY, T = 1.75, 2.0, 1.12
    st.box("desk", (4.6, 1.5, .10), (DX, DY, T - .05), wood, .02)
    st.box("deskfront", (4.4, .08, .95), (DX, DY - .62, T - .60), wood, .01)
    for x in (-1.45, 0, 1.45):
        st.box("deskpanel", (1.25, .04, .74), (DX + x, DY - .67, T - .60), wood, .02)
    page, ink = _get("armyform", (.58, .54, .43), (.80, .76, .64), (.85, .97), 3, .1), _ink()
    for i in range(30):
        e = st.empty("sheet", (DX + r.uniform(-2.1, 2.1), DY + r.uniform(-.55, .55), T + .003 + .0022 * i))
        e.rotation_euler = (0, 0, r.uniform(-.6, .6))
        st.box("paper", (.32, .44, .002), (0, 0, 0), page if i % 5 else _vellum(), 0, parent=e)
        for q in range(6):
            st.box("scribble", (r.uniform(.14, .25), .010, .001), (-.02, .16 - q * .055, .002), ink, 0, parent=e)
    card = _get("punchcard", (.52, .44, .28), (.74, .66, .46), (.8, .95), 3, .1)
    for i, (x, y, k) in enumerate(((-1.5, .32, 46), (-1.05, .38, 30), (1.0, .36, 54), (1.42, .30, 22))):
        for q in range(k):
            st.box("card", (.36, .17, .0065), (DX + x + .006 * math.sin(q * 2.1), DY + y + .006 * math.sin(q * 1.3), T + .02 + q * .0085), card, 0, (0, 0, .03 * math.sin(q * 5)))
    shade = _get("lampgreen", (.010, .060, .036), (.030, .130, .080), (.15, .3), 3, .1)
    brass = _get("lampbrass", (.33, .21, .06), (.60, .42, .15), (.2, .35), 5, .2, metallic=1)
    for x in (-1.75, .52, 1.95):
        st.lathe("lampfoot", [(0, 0), (.15, 0), (.13, .03), (.02, .05), (.018, .52), (0, .52)], brass, 28).location = (DX + x, DY + .1, T)
        o = st.lathe("bankershade", [(.0, .13), (.06, .125), (.12, .07), (.14, 0), (.13, 0), (.11, .06), (0, .11)], shade, 32)
        o.location, o.scale = (DX + x, DY + .06, T + .48), (2.1, 1, 1)
        q = st.light("POINT", (DX + x, DY + .02, T + .45), (0, 0, 0), 26, (1, .74, .40), .06)
        q.visible_camera = q.visible_glossy = False
    # the codebreakers
    M = sun._folk()
    suits = [(_get("suitgrey", (.036, .038, .044), (.105, .110, .125), (.8, .95), 4, .4, 26),), (_get("dressblue", (.026, .040, .080), (.085, .125, .215), (.8, .95), 4, .4, 26),), (_get("suitbrown", (.060, .040, .026), (.165, .115, .075), (.8, .95), 4, .4, 26),)]
    for i, (x, y, yaw, arms) in enumerate(((.05, 4.1, 2.85, ((2.4, .5), (.3, .8))), (1.15, 3.3, .25, ((1.0, 1.5), (1.9, 1.7))), (3.45, 3.5, -.45, ((.8, 1.3), (.9, 1.3))))):
        g, hh = sun._man((x, y, 0), yaw, suits[i][0], suits[i][0], M["skin"], M["hat"], 1.06, arms)
        for o in list(g.children):
            if o.name.startswith("hat"):
                bpy.data.objects.remove(o)
        hair = _get("hairdark", (.022, .014, .010), (.080, .052, .036), (.6, .8), 5, .6, 30)
        dr.ball("hair", .152, hair, (0, .035, 1.80), g, .92, 24)
        if i == 1:
            dr.ball("bun", .078, hair, (0, .17, 1.74), g, 1, 18)
        for f in range(0, F + 3, 3):
            t = f / fps
            g.rotation_euler = (.03 * math.sin(t * .9 + i), 0, yaw + .07 * math.sin(t * .7 + 2 * i))
            g.keyframe_insert("rotation_euler", frame=f)
    # wall clock, fan of smoke-free light, crumpled guesses on the floor
    o = st.lathe("clock", [(0, -.05), (.40, -.05), (.43, 0), (.40, .06), (0, .06)], wood, 48)
    o.location, o.rotation_euler = (-2.55, 5.3, 4.5), (math.pi / 2, 0, 0)
    o = st.lathe("clockface", [(0, .065), (.36, .065)], _get("dialwhite", (.62, .60, .54), (.82, .80, .74), (.4, .6)), 40)
    o.location, o.rotation_euler = (-2.55, 5.3, 4.5), (math.pi / 2, 0, 0)
    for a_, L, w in ((.7, .20, .018), (-1.2, .30, .012)):
        st.tube("hand", [(-2.55, 5.22, 4.5), (-2.55 + L * .5 * math.sin(a_), 5.22, 4.5 + L * .5 * math.cos(a_)), (-2.55 + L * math.sin(a_), 5.22, 4.5 + L * math.cos(a_))], w, iron)
    for i in range(20):
        s = r.uniform(.05, .11)
        x, y = r.uniform(-2.6, 4.4), r.uniform(-1.2, 1.1)
        if math.hypot(x + 1.1, y + 2.0) > 1.2:
            o = st.rock("crumple", (s, s, s * .85), page, i, 2, .5)
            o.location = (x, y, s * .5)
    q = st.light("AREA", (X, 3.2, 6.0), (X, 5.3, Z), 120, (1, .84, .60), 2.6)
    q.visible_glossy = q.visible_camera = False
    st.light("AREA", (-3.6, -4.6, 4.4), (-.2, .2, .8), 180, (1, .80, .56), 2.2).visible_glossy = False
    st.light("AREA", (4.6, -3.2, 5.0), (1.4, 2.0, 1.0), 200, (.52, .64, 1), 2.6).visible_glossy = False
    st.motes(50, ((-3, 5), (-2, 4), (.6, 5)), .005, st.glow("dustgold", (1, .78, .45), 2.0), F, (.02, 0, .02), 5)
    st.camera((-.5, -7.8, 2.4), (.35, 1.7, 2.45), ctx.move, ctx.amount, F, 29, (1.5, 2.8, 2.2), 6)
    st.grade(bloom=.55, threshold=1.0, exposure=.18)


def voy_lab(ctx):
    """A clean modern laboratory: a sliver of the old skin in a glass dish under a lens, and a screen where the dating curve narrows down to 1404 to 1438."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2009)
    st.world_color((.030, .040, .052), .6)
    st.box("floor", (18, 24, .1), (0, 0, -.05), _get("labfloor", (.140, .160, .175), (.300, .330, .350), (.12, .3), .8, .05), 0)
    st.box("wall", (18, .3, 10), (0, 5.8, 5), _get("labwall", (.190, .220, .240), (.360, .400, .430), (.7, .9), .8, .05), 0)
    steel, white, blk = _get("boltsteel", (.30, .31, .32), (.55, .56, .57), (.2, .4), 5, .2, metallic=.9), _get("labwhite", (.52, .54, .56), (.74, .76, .78), (.25, .4), 1, .03), _get("plasticblack", (.010, .010, .012), (.030, .030, .034), (.35, .55), 3, .1)
    # the big screen
    X, Z, W, H = 1.45, 4.1, 4.5, 2.6
    st.box("monitor", (W + .16, .12, H + .16), (X, 5.52, Z), blk, .04)
    st.box("screen", (W, .02, H), (X, 5.45, Z), st.glow("labscreen", (.006, .020, .034), 1.0), 0)
    line, dim, hot = st.glow("curveblue", (.25, .78, 1), 2.6), st.glow("griddim", (.05, .16, .24), .8), st.glow("dateorange", (1, .58, .18), 3.0)
    for i in range(9):
        x = X - 2.0 + i * .5
        st.box("gridline", (.006, .006, 1.7), (x, 5.435, Z - .12), dim, 0)
    for i in range(5):
        st.box("gridline", (4.0, .006, .006), (X, 5.435, Z - .97 + i * .42), dim, 0)
    pk = lambda x: 1.35 * math.exp(-((x - .10) / .25) ** 2) + .16 * math.exp(-((x + .9) / .3) ** 2)
    C = st.empty("curve", (X, 5.42, Z - .97))
    st.tube("datecurve", [(-2 + 4 * i / 90, 0, .03 + pk(-2 + 4 * i / 90) + .02 * math.sin(i * 1.7)) for i in range(91)], .020, line, C)
    n_ = 40
    v = [(-.30 + .80 * i / n_, .004, 0) for i in range(n_ + 1)] + [(-.30 + .80 * i / n_, .004, .03 + pk(-.30 + .80 * i / n_)) for i in range(n_ + 1)]
    st.mesh_obj("curvefill", v, [(i, i + 1, n_ + 2 + i, n_ + 1 + i) for i in range(n_)], st.glow("fillorange", (.85, .34, .06), .75), False, C)
    for f in range(0, F + 3, 3):
        u = st.smooth(f / fps / 1.8)
        C.scale = (1 + 1.2 * (1 - u), 1, .05 + .95 * u)
        C.keyframe_insert("scale", frame=f)
    o = wow._text("1404 - 1438", .40, hot, (X + .05, 5.42, Z + .86), extrude=.002)
    for f, s in ((0, .0001), (int(1.4 * fps), .0001), (int(1.8 * fps), 1.08), (int(2.05 * fps), 1)):
        o.scale = (s, s, 1)
        o.keyframe_insert("scale", frame=f)
    wow._text("RADIOCARBON DATE", .11, line, (X - 1.25, 5.42, Z - 1.13), extrude=.001)
    # bench, dish, lens on an arm
    DX, DY, T = 1.45, 1.15, 1.40
    st.box("bench", (4.4, 1.5, .10), (DX, DY, T - .05), white, .03)
    st.box("benchbody", (4.2, 1.2, T - .15), (DX, DY + .1, (T - .15) / 2), _get("labgrey", (.110, .130, .145), (.240, .270, .290), (.3, .5), 1, .05), .02)
    for x in (-1.4, 0, 1.4):
        st.box("drawer", (1.28, .03, .52), (DX + x, DY - .52, T - .48), white, .02)
        st.box("handle", (.40, .04, .03), (DX + x, DY - .56, T - .32), steel, .01)
    D = (DX - .15, DY - .15)
    st.lathe("dish", [(0, 0), (.50, 0), (.52, .03), (.52, .12), (.49, .12), (.49, .03), (0, .025)], dr.glass("dishglass", (.80, .95, 1), 1.3), 64).location = (*D, T)
    e = st.empty("sliver", (*D, T + .05))
    v = [(-.34 + .68 * i / 12 + .02 * math.sin(i * 2), .13 * s + .02 * math.sin(i * 1.3 + s), .012 * math.sin(i * .9)) for s in (-1, 1) for i in range(13)]
    st.mesh_obj("skinstrip", v, [(i, i + 1, 14 + i, 13 + i) for i in range(12)], _vellum(), True, e)
    _script(e, (-.28, .30, .045), 2, _ink(), .055, 5, lambda x, y, off=0: (x, y, .018), .05, 1.2)
    st.box("standbase", (.50, .36, .06), (DX + 1.0, DY + .25, T + .03), blk, .02)
    st.tube("standpost", [(DX + 1.0, DY + .30, T), (DX + 1.0, DY + .30, T + .7), (DX + 1.0, DY + .30, T + 1.35)], .035, steel)
    A = st.empty("lensarm", (DX + 1.0, DY + .30, T + 1.10))
    st.tube("armrod", [(0, 0, 0), (-.5, -.2, .04), (-1.02, -.42, 0)], .026, steel, A)
    st.lathe("lensbarrel", [(.12, -.42), (.15, -.40), (.15, -.12), (.20, -.10), (.20, .30), (.13, .34), (.13, .52), (0, .52)], white, 40, A).location = (-1.15, -.46, 0)
    st.lathe("lensring", [(.152, -.40), (.160, -.40), (.160, -.33), (.152, -.33)], steel, 40, A).location = (-1.15, -.46, 0)
    for f in range(0, F + 6, 6):
        A.rotation_euler = (0, 0, .03 * math.sin(f / fps * .7))
        A.keyframe_insert("rotation_euler", frame=f)
    q = st.light("SPOT", (D[0], D[1], T + .70), (*D, T), 60, (1, .95, .86), .05)
    q.data.spot_size, q.data.spot_blend, q.visible_camera = 1.5, .5, False
    # vials, tweezers, gloves box, scientist
    for i in range(9):
        st.lathe("vial", [(0, 0), (.045, 0), (.05, .02), (.05, .22), (.035, .25), (.04, .29), (0, .29)], dr.glass("dishglass", (.80, .95, 1), 1.3), 20).location = (DX - 1.75 + .13 * (i % 3), DY - .15 + .16 * (i // 3), T)
        st.lathe("cap", [(0, .28), (.045, .28), (.045, .35), (0, .35)], _get("capblue", (.02, .10, .22), (.06, .22, .42), (.3, .5), 3, .05), 18).location = (DX - 1.75 + .13 * (i % 3), DY - .15 + .16 * (i // 3), T)
    st.tube("tweezer", [(DX - .95, DY - .50, T + .02), (DX - .75, DY - .47, T + .04), (DX - .52, DY - .42, T + .02)], .012, steel)
    M = sun._folk()
    coat = _get("labcoat", (.56, .58, .60), (.80, .82, .84), (.8, .95), 3, .3, 20)
    g, hh = sun._man((DX + 1.95, DY + 1.35, 0), -.62, coat, _get("suitgrey", (.036, .038, .044), (.105, .110, .125), (.8, .95), 4, .4, 26), M["skin"], M["hat"], 1.08, ((1.1, 1.2), (.4, .8)))
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    dr.ball("hair", .152, _get("hairdark", (.022, .014, .010), (.080, .052, .036), (.6, .8), 5, .6, 30), (0, .035, 1.80), g, .92, 24)
    for f in range(0, F + 3, 3):
        g.rotation_euler = (.03 * math.sin(f / fps * .9), 0, -.62 + .06 * math.sin(f / fps * .7))
        g.keyframe_insert("rotation_euler", frame=f)
    for x in (-2.2, 1.6, 5.4):
        st.box("tubelight", (2.4, .20, .06), (x, 3.0, 7.2), st.glow("labtube", (.86, .94, 1), 5), .02)
    st.light("AREA", (1.4, 1.6, 7.0), (1.4, 1.6, 0), 260, (.86, .94, 1), 4).visible_glossy = False
    st.light("AREA", (-3.6, -4.6, 4.6), (-.4, -.2, .6), 230, (1, .92, .82), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -3.2, 5.0), (1.4, 1.4, 1.2), 170, (.62, .80, 1), 2.6).visible_glossy = False
    st.camera((-.5, -7.6, 2.7), (.40, 1.5, 2.35), ctx.move, ctx.amount, F, 30, (1.4, 1.2, 2.0), 6)
    st.grade(bloom=.5, threshold=1.0, exposure=.06)


ALL = (voy_book, voy_garden, voy_stars, voy_gold, voy_code, voy_lab)
CANDLE = ((1, .78, .52), (.48, .60, 1), .85)
SETS = {
    "voy_book": dict(hero=(1.4, 1.4, 2.4), at=(-1.20, -2.0, 0), scale=.80, yaw=28, look=(1.4, 1.4, 2.7), outfit="none", act="lean_in", cam=((-.5, -7.6, 2.6), (.40, 1.5, 2.30), 31), calm=.35, front=dict(at=(-.85, -2.7, 0), yaw=0), light=CANDLE),
    "voy_garden": dict(hero=(1.5, 1.6, 2.2), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.5, 1.6, 3.2), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.45), 28), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=((1, .84, .60), (.60, .80, 1), 1.0)),
    "voy_stars": dict(hero=(1.45, 3.9, 3.6), at=(-1.15, -2.4, 0), scale=.80, yaw=28, look=(1.45, 3.9, 4.0), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.75), 28), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=CANDLE),
    "voy_gold": dict(hero=(1.4, 1.3, 1.8), at=(-1.15, -1.9, 0), scale=.80, yaw=28, look=(1.5, 1.3, 1.9), outfit="none", act="amazed", cam=((-.5, -7.2, 2.9), (.45, 1.5, 1.95), 33), calm=.35, front=dict(at=(-.85, -2.6, 0), yaw=0), light=CANDLE),
    "voy_code": dict(hero=(1.5, 3.4, 2.4), at=(-1.15, -2.1, 0), scale=.80, yaw=28, look=(1.5, 3.6, 3.0), outfit="none", act="point", cam=((-.5, -7.8, 2.4), (.35, 1.7, 2.45), 29), calm=.35, front=dict(at=(-.85, -2.8, 0), yaw=0), light=CANDLE),
    "voy_lab": dict(hero=(1.4, 1.4, 1.9), at=(-1.15, -2.0, 0), scale=.80, yaw=28, look=(1.4, 1.4, 2.4), outfit="none", act="lean_in", cam=((-.5, -7.6, 2.7), (.40, 1.5, 2.35), 30), calm=.35, front=dict(at=(-.85, -2.7, 0), yaw=0), light=((.94, .97, 1), (.60, .78, 1), .95)),
}
