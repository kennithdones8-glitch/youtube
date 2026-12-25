"""The Green Children of Woolpit: the wolf pit at harvest, the manor hall and the beans, the land without sun, the cave of bells, and the village today."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_emu as emu
import scenes_ghost as gs
import scenes_meat as meat
import scenes_sky as sky
import scenes_sun as sun
import studio as st

TAU = math.tau


def _get(name, *a, **k):
    return bpy.data.materials.get(name) or st.surface(name, *a, **k)


def _cloth(i):
    a, b = (((.110, .062, .030), (.260, .165, .090)), ((.052, .060, .050), (.150, .165, .130)), ((.150, .040, .024), (.330, .115, .070)), ((.170, .140, .095), (.370, .315, .225)), ((.030, .050, .085), (.090, .135, .205)))[i % 5]
    return _get("homespun%d" % (i % 5), a, b, (.88, .98), 4, .6, 26)


def _person(loc, yaw, i, k=1.0, arms=((.3, .4), (.3, .4)), green=False, head="straw", skirt=False):
    """A medieval villager, or (green=True) one of the two children."""
    skin = _get("greenskin", (.075, .165, .055), (.215, .345, .150), (.45, .65), 5, .1) if green else _get("fieldskin", (.34, .18, .11), (.56, .34, .23), (.5, .7), 5, .1)
    tunic = (_get("oddcloth%d" % i, *(((.090, .038, .085), (.225, .110, .205)), ((.030, .070, .085), (.095, .185, .205)))[i % 2], (.75, .92), 5, .5, 26)) if green else _cloth(i)
    legs = skin if green else _cloth(i + 1)
    e, hh = sun._man(loc, yaw, tunic, legs, skin, _get("straw", (.30, .205, .070), (.62, .47, .215), (.8, .95), 6, .8, 30) if head == "straw" else _get("bootleather", (.045, .026, .016), (.130, .080, .050), (.7, .9), 5, .5), k, arms)
    if head != "straw":
        for o in list(e.children):
            if o.name.startswith("hat"):
                bpy.data.objects.remove(o, do_unlink=True)
    hair = _get("childhair", (.020, .042, .014), (.070, .125, .045), (.6, .85), 24, .8) if green else _get("brownhair", (.045, .026, .014), (.135, .080, .045), (.6, .85), 24, .8)
    if head == "hair":
        q = dr.ball("hair", .142, hair, (0, .012, 1.745), e, 1.10, 26)
        q.scale = (1.0, .95, 1.0)
        for j in range(7):                                  # a fringe and side locks, so the face stays clear
            a = -.5 + j / 6 * 1.0 + math.pi
            dr.ball("lock", .040, hair, (-.128 * math.sin(a * 1.0 + math.pi) * 1.15, -.118 * math.cos(a + math.pi), 1.805), e, .9, 12)
        for s in (-1, 1):
            st.tube("sidehair", [(s * .125, .02, 1.79), (s * .145, .015, 1.69), (s * .135, .02, 1.58 if not skirt else 1.46)], .042, hair, e, lambda u: 1.1 - .5 * u)
    elif head == "coif":
        q = dr.ball("coif", .146, _get("linen", (.42, .39, .33), (.68, .65, .58), (.85, .97), 5, .5, 30), (0, .014, 1.735), e, 1.12, 26)
        q.scale = (1, .96, 1)
    for s in (-1, 1):
        dr.ball("eyewhite", .021, _get("eyewhite", (.60, .60, .57), (.78, .78, .75), (.15, .25)), (s * .047, -.118, 1.735), e, 1, 12)
        dr.ball("pupil", .012, _get("aperture", (.004, .004, .005), (.012, .012, .014), (.7, .9)), (s * .047, -.136, 1.735), e, 1, 10)
    if skirt:
        st.lathe("skirt", [(.19, 1.02), (.26, .72), (.33, .32), (.36, .16), (.33, .15), (.17, 1.0)], tunic, 34, e).scale = (1, .85, 1)
    st.lathe("cord", [(.222, .995), (.236, .995), (.236, 1.03), (.222, 1.03)], _get("bootleather", (.045, .026, .016), (.130, .080, .050), (.7, .9), 5, .5), 30, e).scale = (1.1, .84, 1)
    return e, hh


def _breathe(ctx, e, i, sway=.02, nod=.0):
    x, y, z = e.rotation_euler
    for f in range(0, ctx.frames + 4, 4):
        t = f / ctx.fps
        e.rotation_euler = (x + nod * math.sin(t * 1.3 + i), y + sway * math.sin(t * .9 + i * 2), z + sway * 1.5 * math.sin(t * .6 + i))
        e.keyframe_insert("rotation_euler", frame=f)


def _woods(r, spots, z, seed=4, H=6.4, tint=((.030, .070, .012), (.110, .185, .040))):
    """Leafy trees, each a proper trunk and limbs under a cloud of real little leaves."""
    bark = _get("oakbark", (.040, .030, .022), (.130, .100, .076), (.85, .98), 5, 1.0, 14)
    leaf = _get("summerleaf", *tint, (.55, .8), 4, .3)
    kinds = [meat._oak(seed + i, H, bark, leaf) for i in range(2)]
    v, f = [], []                                            # extra crown: thousands of leaves in clumps
    for _ in range(64):
        c = Vector((r.gauss(0, .19), r.gauss(0, .19), r.gauss(0, .12))) * H
        for _ in range(230):
            p = c + Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .7))) * H * .062
            a = r.uniform(0, TAU)
            s = Vector((math.cos(a), math.sin(a), r.uniform(-.6, .6))) * .0125 * H
            u = Vector((-math.sin(a), math.cos(a), r.uniform(-.6, .6))) * .0085 * H
            k = len(v)
            v.extend((tuple(p - s), tuple(p + u), tuple(p + s), tuple(p - u)))
            f.append((k, k + 1, k + 2, k + 3))
    crown = dr.hide(st.mesh_obj("leafcrown", v, f, leaf, False))
    for i, (x, y, k) in enumerate(spots):
        a = r.uniform(0, TAU)
        for o in kinds[i % 2]:
            dr.copy(o, (x, y, z(x, y)), (0, 0, a), k)
        dr.copy(crown, (x, y, z(x, y) + H * .74 * k), (0, 0, a * 2), k)


def _thatch(loc, yaw, w=4.6, d=3.4, h=2.1, i=0, lit=True):
    """A timber-framed cottage in lime plaster under a deep thatched roof."""
    e = st.empty("cottage", loc)
    e.rotation_euler = (0, 0, yaw)
    wall = _get("limewash%d" % (i % 3), *(((.36, .32, .25), (.60, .55, .45)), ((.40, .24, .19), (.62, .42, .35)), ((.42, .34, .18), (.64, .54, .33)))[i % 3], (.88, .98), 1.4, .5, 12)
    beam, th = gs._wood("housebeam", (.030, .020, .014), (.095, .066, .046)), _get("thatch", (.150, .110, .060), (.370, .290, .175), (.9, 1), 2.2, 1.2, 40)
    st.box("walls", (w, d, h), (0, d / 2, h / 2), wall, .02, parent=e)
    rh = d * .72
    st.mesh_obj("gables", [(-w / 2, 0, h), (-w / 2, d, h), (-w / 2, d / 2, h + rh), (w / 2, 0, h), (w / 2, d, h), (w / 2, d / 2, h + rh)], [(0, 1, 2), (3, 5, 4)], wall, False, e)
    n, m = 14, 16                                            # thatch: one thick rounded blanket with a soft edge
    v = []
    for a in range(n + 1):
        for b in range(m + 1):
            u, q = a / n, b / m * 2 - 1
            x = (u - .5) * (w + .7)
            y = d / 2 + q * (d / 2 + .42)
            z = h + rh + .30 - (rh + .52) * abs(q) ** 1.12 + .05 * st.fbm(x, y, .8, 4, i)
            v.append((x, y, z))
    o = st.mesh_obj("thatchroof", v, [(a * (m + 1) + b, (a + 1) * (m + 1) + b, (a + 1) * (m + 1) + b + 1, a * (m + 1) + b + 1) for a in range(n) for b in range(m)], th, True, e)
    s = o.modifiers.new("t", "SOLIDIFY")
    s.thickness, s.offset = .26, -1
    st.tube("ridge", [(-w / 2 - .34, d / 2, h + rh + .33), (0, d / 2, h + rh + .36), (w / 2 + .34, d / 2, h + rh + .33)], .13, th, e)
    for x in [-w / 2 + .06 + j * (w - .12) / 5 for j in range(6)]:
        st.box("stud", (.12, .05, h), (x, -.01, h / 2), beam, .01, parent=e)
    for z in (.10, h * .52, h - .06):
        st.box("rail", (w, .045, .12), (0, -.008, z), beam, .01, parent=e)
    st.box("door", (.80, .08, 1.62), (w * .10, -.045, .82), gs._wood("cottagedoor", (.040, .030, .020), (.130, .095, .062)), .02, parent=e)
    for x in (-w * .28, w * .36):
        st.box("frame", (.72, .08, .66), (x, -.035, h * .60), beam, .01, parent=e)
        st.box("pane", (.58, .03, .52), (x, -.075, h * .60), st.glow("candlepane", (1, .60, .24), 2.4) if lit else _get("cabinglass", (.020, .026, .032), (.050, .062, .072), (.05, .12), 2, .02), 0, parent=e)
        st.box("bar", (.03, .035, .52), (x, -.09, h * .60), beam, 0, parent=e)
        st.box("bar", (.58, .035, .03), (x, -.09, h * .60), beam, 0, parent=e)
    st.box("chimney", (.62, .62, h + rh + .9), (w / 2 - .5, d * .66, (h + rh + .9) / 2), dr.blocks("cottagebrick", (.16, .060, .038), (.36, .155, .098), (.25, .22, .18), (2.2, 2.2, 2.2), 1.0, .6, (.85, .97)), .02, parent=e)
    return e


def _church(loc, k=1.0, lit=False, spire=False):
    e = st.empty("church", loc)
    e.scale = (k,) * 3
    stone = dr.blocks("flintwall", (.135, .130, .118), (.330, .315, .285), (.24, .225, .20), (2.6, 2.6, 2.6), 1.0, .7, (.85, .97))
    slate = _get("churchlead", (.075, .080, .088), (.185, .195, .210), (.5, .75), 2, .3)
    glass = st.glow("churchglow", (1, .66, .30), 1.6) if lit else _get("cabinglass", (.020, .026, .032), (.050, .062, .072), (.05, .12), 2, .02)
    st.box("tower", (3.4, 3.4, 10), (-5.2, 1.7, 5), stone, .04, parent=e)
    for z in (3.3, 6.6, 9.9):
        st.box("string", (3.6, 3.6, .16), (-5.2, 1.7, z), stone, .02, parent=e)
    for i in range(5):
        for s in (-1.62, 1.62):
            st.box("merlon", (.42, .26, .62), (-5.2 - 1.5 + i * .75, 1.7 + s, 10.35), stone, .02, parent=e)
            st.box("merlon", (.26, .42, .62), (-5.2 + s, 1.7 - 1.5 + i * .75, 10.35), stone, .02, parent=e)
    if spire:
        st.lathe("spire", [(0, 19.5), (.08, 19.4), (1.45, 10.1), (0, 10.1)], slate, 8, e).location = (-5.2, 1.7, 0)
    st.box("nave", (9.5, 4.6, 4.2), (1.2, 2.2, 2.1), stone, .03, parent=e)
    st.mesh_obj("naveroof", [(-3.7, -.35, 4.05), (6.2, -.35, 4.05), (6.2, 2.2, 6.4), (-3.7, 2.2, 6.4), (-3.7, 4.75, 4.05), (6.2, 4.75, 4.05)], [(0, 1, 2, 3), (3, 2, 5, 4), (1, 5, 2)], slate, False, e)

    def lancet(x, y, z, w, h):
        p = [(-w, 0), (w, 0), (w, h * .62), (w * .72, h * .84), (0, h), (-w * .72, h * .84), (-w, h * .62)]
        st.mesh_obj("lancet", [(x + a, y, z + b) for a, b in p], [tuple(range(7))], glass, False, e)
        st.tube("surround", [(x + a * 1.12, y - .01, z + b * 1.03) for a, b in p + p[:1]], .055, stone, e)
    for i in range(4):
        lancet(-1.9 + i * 2.2, -.115, 1.2, .40, 2.1)
    lancet(-5.2, -.025, 7.4, .50, 1.9)
    lancet(-5.2, -.025, 1.6, .55, 1.6)
    return e


def green_pit(ctx):
    """Harvest time in Suffolk, about 1150: beside an old wolf pit at the edge of the wheat stand a boy and a girl with green skin. The reapers stare. show=near: the villagers crowd in and point."""
    F, r, near = ctx.frames, random.Random(1150), ctx.p.get("show", "far") == "near"
    sky._daysky((.040, .160, .480), (.94, .84, .62), .95, .30)
    dirt = st.surface("stubble", (.115, .078, .036), (.330, .250, .125), (.85, .98), 1.1, .9, 16)
    PX, PY, PR = 2.55, 2.75, 1.45

    def z(x, y):
        d = math.hypot((x - PX) / 1.25, y - PY)
        k = st.smooth((PR - d) / .45)
        flat = 1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.4) / 1.3) ** 2)
        return (.06 * st.fbm(x, y, 1.4, 6, 3) * flat + max(0, y - 14) * .03 + .22 * math.exp(-((d - PR - .22) / .28) ** 2)) * (1 - k) - 2.4 * k
    st.terrain("field", 60, 620, z, dirt, (0, 24))
    st.terrain("downs", 170, 200, lambda x, y: -1.5 + st.smooth((y - 34) / 26) * (3.6 + 4.0 * st.fbm(x, y, 21, 5, 12)), _get("downsgrass", (.055, .085, .022), (.170, .215, .070), (.85, .98), .5, .5, 8), (0, 98))
    emu._wheat(ctx, ((-9, 11), (5.2, 26)), 1500, lambda x, y: math.hypot((x - PX) / 1.25, y - PY) < PR + .7 or (y < 7.2 and -3.4 < x < 5), z, 1.15, 5)
    tufts = [dr.tuft("turf%d" % i, _get("grassblade", (.060, .100, .022), (.190, .255, .065), (.6, .85), 3, .3), 34, .18 + .05 * i, .16, i) for i in range(3)]
    for i in range(260):
        x, y = r.uniform(-7, 8), r.uniform(-3.4, 7.5)
        d = math.hypot((x - PX) / 1.25, y - PY)
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 > .8 and d > PR + .1:
            dr.copy(tufts[i % 3], (x, y, z(x, y) - .01), (0, 0, r.uniform(0, 6)), r.uniform(.5, 1.2))
    stalk = dr.hide(st.tube("cutstalk", [(0, 0, 0), (.004, 0, .05), (.008, 0, .10)], .006, _get("wheatstraw", (.34, .22, .075), (.68, .49, .20), (.7, .9), 3, .3)))
    for i in range(700):
        x, y = r.uniform(-6, 7), r.uniform(-3.6, 6.5)
        if math.hypot((x - PX) / 1.25, y - PY) > PR + .2 and (x + 1.1) ** 2 + (y + 2.4) ** 2 > .5:
            dr.copy(stalk, (x, y, z(x, y) - .01), (r.uniform(-.3, .3), r.uniform(-.3, .3), 0), r.uniform(.7, 1.5))
    # broken branches over the pit mouth
    wood = gs._wood("deadbranch", (.060, .042, .030), (.180, .135, .100))
    for i in range(6):
        a = i * .55 + .2
        st.tube("branch", [(PX + 1.8 * math.cos(a), PY + 1.4 * math.sin(a), z(PX + 1.8 * math.cos(a), PY + 1.4 * math.sin(a)) + .06), (PX + .7 * math.cos(a + .3), PY + .6 * math.sin(a + .3), .05), (PX - .2 * math.cos(a), PY - .3 * math.sin(a), -.45 - .1 * i)], .038, wood, None, lambda u: 1.2 - .7 * u)
    # the children
    for i, (x, y, a, k, sk) in enumerate(((.92, .62, .15, .98, True), (1.72, .42, -.12, .80, False))):
        e, hh = _person((x, y, z(x, y)), a, i, k, ((.35, .9), (.45, 1.2)) if i == 0 else ((.75, 1.3), (.2, .3)), True, "hair", sk)
        _breathe(ctx, e, i, .02, .015)
    # villagers with sickles and hats
    steel = _get("wellsteel", (.12, .125, .13), (.30, .31, .33), (.35, .6), 5, .3, metallic=.5)
    crowd = ((-.35, 2.6, .75, ((.4, .5), (1.45, .15)), "straw", False), (-1.35, 3.3, .85, ((.9, 1.7), (.3, .4)), "coif", True), (3.55, 1.5, -.95, ((1.4, .2), (.2, .4)), "straw", False), (.62, 3.5, .30, ((.6, 1.9), (.6, 1.9)), "coif", True), (-2.5, 4.2, .9, ((.3, .4), (.8, 1.6)), "straw", False), (4.5, 2.7, -.85, ((.3, .4), (.8, 1.6)), "hair", False)) if near else ((-2.15, 4.4, .85, ((.4, .5), (1.2, .7)), "straw", False), (-3.05, 5.0, .95, ((.9, 1.7), (.3, .4)), "coif", True), (4.95, 5.4, -.75, ((1.3, .4), (.2, .4)), "straw", False), (.05, 6.0, .25, ((.3, .4), (1.0, 1.7)), "straw", False))
    for i, (x, y, a, arms, hd, sk) in enumerate(crowd):
        e, hh = _person((x, y, z(x, y)), a, i, 1.04, arms, False, hd, sk)
        _breathe(ctx, e, i + 3, .02, .02)
        if i in (0, 2) and not near:
            q = hh[1] if i == 0 else hh[0]
            st.tube("grip", [(0, -.01, -.30), (0, -.10, -.31), (0, -.17, -.32)], .016, wood, q)
            st.tube("sickle", [(0, -.17 - .24 * math.sin(u), -.32 - .20 * (1 - math.cos(u))) for u in [j * .26 for j in range(9)]], .013, steel, q, lambda u: 1.2 - .9 * u)
    # stooks and trees
    gold = _get("wheatstraw", (.34, .22, .075), (.68, .49, .20), (.7, .9), 3, .3)
    v, f = [], []
    for j in range(420):
        a, q = r.uniform(0, TAU), r.random()
        b, t = Vector((.30 * math.cos(a) * (.6 + .4 * q), .30 * math.sin(a) * (.6 + .4 * q), 0)), Vector((.26 * math.cos(a + .2) * q ** .5, .26 * math.sin(a + .2) * q ** .5, r.uniform(.95, 1.15)))
        c = b.lerp(t, .60) * 1.0
        c.x, c.y = c.x * .45, c.y * .45
        for p0, p1, w in ((b, c, .006), (c, t, .009)):
            s = Vector((-math.sin(a), math.cos(a), 0)) * w
            k = len(v)
            v += [tuple(p0 - s), tuple(p0 + s), tuple(p1 + s), tuple(p1 - s)]
            f.append((k, k + 1, k + 2, k + 3))
    sheaf = dr.hide(st.mesh_obj("sheaf", v, f, gold, False))
    for x, y in ((-4.6, 4.6), (-5.4, 6.4), (5.9, 3.6), (6.6, 5.3)):
        for j in range(5):
            a = j * TAU / 5
            dr.copy(sheaf, (x + .30 * math.cos(a), y + .30 * math.sin(a), z(x, y)), (-.22 * math.sin(a) * -1, -.22 * math.cos(a), a), r.uniform(.85, 1.0))
    _woods(r, ((-10, 27, 1.2), (-6, 31, 1.35), (-13, 33, 1.3), (12.5, 27, 1.25), (9, 32, 1.4), (15.5, 30, 1.1), (3, 36, 1.2), (-1, 38, 1.1)), z)
    _church((-3.5, 47, 1.0), .8)
    st.light("SUN", (-5.0, -4.2, 4.6), (0, 3, 0), 3.5, (1, .85, .60), .02)
    st.light("AREA", (4.6, -4.4, 4.6), (1.2, 1, .8), 260, (.72, .84, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.7), (.25, 1.7, 2.20), ctx.move, ctx.amount, F, 29, (1.3, .6, 1.0), 5)
    st.grade((.94, .84, .62), 34, 160, .18, .5, 1.0, .02)


def green_hall(ctx):
    """A manor hall: the green children at a long table shell raw beans with both hands while the lord and his cook look on."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(12)
    st.world_color((.030, .024, .020), .4)
    floor, wall, oak = dr.blocks("hallflags", (.070, .062, .054), (.205, .185, .160), (.030, .026, .022), (.9, .9, .9), 1.0, .5, (.6, .85)), st.surface("daubwall", (.205, .165, .115), (.390, .330, .245), (.88, .98), .9, .7, 9), gs._wood("hallbeam", (.040, .025, .015), (.135, .088, .054))
    st.box("floor", (16, 18, .1), (0, 3, -.05), floor, 0)
    st.box("wall", (16, .3, 9), (0, 9.0, 4.5), wall, 0)
    for s, x in ((-1, -5.4), (1, 6.4)):
        st.box("sidewall", (.3, 14, 9), (x, 4.5, 4.5), wall, 0)
    for x in (-3.6, -.9, 1.8, 4.5):
        st.box("post", (.30, .30, 6.0), (x, 8.75, 3), oak, .03)
        for s in (-1, 1):
            st.tube("archbrace", [(x, 8.7, 3.9), (x + s * .35, 8.7, 4.9), (x + s * 1.15, 8.7, 5.7)], .11, oak)
    st.box("plate", (12, .34, .34), (.5, 8.7, 6.0), oak, .03)
    for y in (2.4, 5.4, 8.3):
        st.box("tie", (12, .36, .40), (.5, y, 6.4), oak, .04)
        for s in (-1, 1):
            st.tube("rafter", [(.5 + s * 6.0, y, 6.5), (.5 + s * 3.0, y, 8.3), (.5, y, 10.2)], .16, oak)
    # tall window with evening light, a hanging, shields
    st.mesh_obj("window", [(-2.85, 8.83, 2.4), (-1.65, 8.83, 2.4), (-1.65, 8.83, 4.5), (-2.25, 8.83, 5.2), (-2.85, 8.83, 4.5)], [(0, 1, 2, 3, 4)], st.glow("eveningpane", (.62, .74, .92), 1.6), False)
    st.tube("windowedge", [(-2.85, 8.80, 2.4), (-1.65, 8.80, 2.4), (-1.65, 8.80, 4.5), (-2.25, 8.80, 5.2), (-2.85, 8.80, 4.5), (-2.85, 8.80, 2.4)], .07, oak)
    for i in range(1, 6):
        st.tube("lead", [(-2.85, 8.81, 2.4 + i * .42), (-2.25, 8.81, 2.4 + i * .42), (-1.65, 8.81, 2.4 + i * .42)], .014, _get("aperture", (.004, .004, .005), (.012, .012, .014), (.7, .9)))
    st.tube("lead", [(-2.25, 8.81, 2.4), (-2.25, 8.81, 3.8), (-2.25, 8.81, 5.2)], .02, _get("aperture", (.004, .004, .005), (.012, .012, .014), (.7, .9)))
    red, gold = _get("tapestryred", (.150, .020, .018), (.340, .065, .050), (.88, .98), 6, .6, 30), _get("tapestrygold", (.36, .22, .05), (.66, .45, .15), (.7, .9), 7, .5, 30)
    hang = st.mesh_obj("tapestry", [(2.15 + i * .1, 8.70 - .05 * math.sin(i * .9), 5.4 if j else 2.3) for i in range(21) for j in (0, 1)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(20)], red, True)
    hang.modifiers.new("t", "SOLIDIFY").thickness = .02
    for x in (2.65, 3.15, 3.65):
        for q in (2.9, 3.85, 4.8):
            st.tube("emblem", [(x + .16 * math.cos(TAU * j / 4), 8.60, q + .26 * math.sin(TAU * j / 4)) for j in range(5)], .022, gold)
    # hearth at the right, firelight
    st.box("hearthstone", (2.0, 1.6, .25), (5.2, 5.6, .12), _get("hearthstone", (.075, .070, .064), (.200, .190, .172), (.85, .97), 2, .8), .04)
    for i in range(5):
        st.tube("log", [(4.6 + .1 * i, 5.3 + .15 * i, .34 + .09 * (i % 2)), (5.2, 5.5 + .05 * i, .38 + .09 * (i % 2)), (5.8 - .1 * i, 5.8 - .12 * i, .34 + .09 * (i % 2))], .075, gs._wood("firelog", (.020, .014, .010), (.090, .060, .040)))
    for i in range(4):
        dr.flame(ctx, (4.95 + .16 * i, 5.45 + .08 * (i % 2), .44), .34 + .1 * (i % 2), 55 if i % 2 else 0, None, i, bool(i % 2))
    # table and bench
    TX, TY = 1.35, 1.35
    st.box("tabletop", (4.0, 1.25, .11), (TX, TY, .98), gs._wood("tableoak", (.075, .046, .026), (.225, .150, .092)), .02)
    for x in (-1.6, 1.6):
        for y in (-.45, .45):
            st.box("leg", (.14, .14, .95), (TX + x, TY + y, .47), oak, .02)
    st.box("stretcher", (3.3, .10, .12), (TX, TY - .45, .22), oak, .02)
    st.box("benchseat", (3.6, .42, .08), (TX, TY + 1.02, .56), oak, .02)
    top = 1.035
    # broad beans: stalks, pods and shelled beans
    pod, leaf, bean = _get("beanpod", (.070, .190, .020), (.190, .390, .070), (.35, .55), 4, .3), _get("beanleaf", (.040, .110, .018), (.130, .250, .055), (.55, .8), 4, .4), _get("bean", (.200, .340, .080), (.400, .560, .200), (.25, .4), 3, .1)

    def podat(p, a, k, open_=False):
        e = st.empty("pod", p)
        e.rotation_euler, e.scale = (0, 0, a), (k,) * 3
        pts = [(-.17 + .34 * u, .018 * math.sin(u * 3.1), .025) for u in [j / 10 for j in range(11)]]
        if open_:
            for s in (-1, 1):
                o = st.tube("half", [(x, y + s * .022, z_ - .004) for x, y, z_ in pts], .024, pod, e, lambda u: .35 + .75 * math.sin(math.pi * u) ** .5)
                o.scale = (1, 1, .55)
            for j in range(4):
                dr.ball("podbean", .019, bean, (-.10 + j * .065, .012, .034), e, .8, 12)
        else:
            st.tube("whole", pts, .028, pod, e, lambda u: .35 + .70 * math.sin(math.pi * u) ** .5 + .08 * math.sin(u * 28))
    for i in range(34):
        podat((TX - 1.55 + 3.1 * r.random(), TY - .48 + .7 * r.random(), top + .01), r.uniform(0, 6), r.uniform(.8, 1.15), i % 3 == 0)
    for i in range(46):
        dr.ball("loosebean", .021, bean, (TX + r.gauss(0, .75), TY - .25 + r.gauss(0, .16), top + .014), None, .7, 12)
    for i, (x, y, a) in enumerate(((-.95, .12, .4), (-.35, .30, -.2), (1.15, .18, 2.8), (1.45, -.1, 2.4))):    # cut plants lying across
        e = st.empty("beanplant", (TX + x, TY + y, top + .05))
        e.rotation_euler = (0, 0, a)
        st.tube("stalk", [(-.5, 0, 0), (0, .03, .06), (.55, 0, .10)], .014, leaf, e)
        for j in range(16):
            u = -.35 + .9 * j / 16
            s = 1 if j % 2 else -1
            st.mesh_obj("leaf", [(u, 0, .05), (u + .05, s * .07, .11 + .03 * (j % 3)), (u + .12, s * .17, .08), (u + .10, s * .06, .05)], [(0, 1, 2, 3)], leaf, False, e)
    st.lathe("bowl", [(0, .02), (.16, .03), (.25, .13), (.27, .13), (.18, .0), (0, 0)], oak, 40).location = (TX + .15, TY - .30, top)
    for i in range(30):
        a, q = r.uniform(0, TAU), .19 * r.random() ** .5
        dr.ball("bowlbean", .023, bean, (TX + .15 + q * math.cos(a), TY - .30 + q * math.sin(a), top + .10 + .03 * r.random()), None, .8, 12)
    st.lathe("loaf", [(0, .16), (.12, .15), (.21, .08), (.20, .01), (0, 0)], _get("crust", (.190, .095, .035), (.430, .255, .115), (.7, .9), 4, .6), 32).location = (TX - 1.55, TY - .1, top)
    st.lathe("jug", [(0, 0), (.10, 0), (.15, .10), (.14, .22), (.075, .32), (.085, .40), (.07, .40), (.06, .32), (0, .1)], dr.clay_mat(), 32).location = (TX + 1.65, TY + .25, top)
    # children on the bench, hands busy
    for i, (x, k, sk) in enumerate(((.78, .92, True), (1.95, .78, False))):
        e, hh = _person((x, TY + .92, .12 if i == 0 else .26), .0, i, k, ((.8, 1.35), (.8, 1.35)), True, "hair", sk)
        for q, h_ in enumerate(hh):
            sh = h_.parent
            for f in range(0, F + 3, 3):
                t = f / fps
                u = .5 + .5 * math.sin(t * 2.6 + i * 1.4 + q * math.pi)
                sh.rotation_euler = (-.55 - .20 * u, (.10, -.10)[q], 0)
                h_.rotation_euler = (-1.0 - 1.15 * u, 0, (.35, -.35)[q])
                sh.keyframe_insert("rotation_euler", frame=f)
                h_.keyframe_insert("rotation_euler", frame=f)
        _breathe(ctx, e, i, .015, .02)
    # lord and cook
    e, hh = _person((-1.55, 3.7, 0), .75, 4, 1.08, ((.3, 1.9), (.4, 1.7)), False, "hair")
    st.lathe("cloak", [(.10, 1.54), (.26, 1.42), (.33, .95), (.42, .15), (.39, .14), (.30, .95), (.08, 1.52)], red, 34, e).scale = (1, .85, 1)
    st.lathe("circlet", [(.140, 1.80), (.150, 1.80), (.150, 1.835), (.140, 1.835)], gold, 34, e)
    _breathe(ctx, e, 7, .012, .02)
    e, hh = _person((3.7, 3.2, 0), -.65, 3, 1.0, ((1.0, 1.9), (.9, 1.8)), False, "coif", True)
    _breathe(ctx, e, 9, .012, .02)
    for i, (x, y) in enumerate(((TX - .75, TY + .38), (TX + .95, TY + .42))):    # candles
        st.lathe("candlestick", [(0, .02), (.09, .02), (.10, 0), (.03, .03), (.02, .12), (.05, .13), (.05, .15), (0, .15)], st.bronze("lampm", .2, 5), 28).location = (x, y, top)
        st.lathe("candle", [(0, .36), (.024, .36), (.026, .15), (0, .15)], _get("wax", (.62, .52, .34), (.80, .72, .54), (.4, .6)), 18).location = (x, y, top)
        dr.flame(ctx, (x, y, top + .36), .085, 16, None, 11 + i)
    st.light("AREA", (-3.8, -4.4, 4.6), (.6, 1.0, .9), 230, (1, .80, .56), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -2.2, 5.2), (1.2, 2.6, 1), 230, (.52, .66, 1), 3).visible_glossy = False
    st.light("AREA", (1.4, 1.2, 5.6), (1.4, 1.8, 1.2), 150, (1, .80, .54), 1.6).visible_glossy = False
    st.motes(60, ((-3, 5), (-1, 8), (.6, 5)), .005, st.glow("halldust", (1, .82, .55), 1.6), F, (.05, 0, .02), 5)
    st.camera((-.5, -7.8, 2.4), (.25, 1.7, 2.25), ctx.move, ctx.amount, F, 29, (1.3, 1.6, 1.2), 5)
    st.grade(bloom=.6, threshold=.95, exposure=.18)


def green_land(ctx):
    """St Martin's Land, as the girl described it: a country with no sun, only twilight, everything green, and a bright land shining across a wide river."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(11)
    # deep green dusk with a band of light on the far side
    w = bpy.context.scene.world or bpy.data.worlds.new("w")
    bpy.context.scene.world, w.use_nodes = w, True
    w.node_tree.nodes.clear()
    n = st.Nodes(w.node_tree)
    d = n.add("ShaderNodeTexCoord").outputs["Generated"]
    z_ = n.add("ShaderNodeSeparateXYZ", {0: d}).outputs[2]
    cl = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": d, "Scale": (1, 1, 4.5)}).outputs[0], "Scale": 2.3, "Detail": 10, "Roughness": .60, "Distortion": .8}).outputs[0]
    col = n.ramp(n.math("ADD", z_, n.math("MULTIPLY", n.math("SUBTRACT", cl, .5), .28)), [(.0, (.62, .78, .38)), (.05, (.300, .540, .250)), (.18, (.060, .200, .125)), (.42, (.012, .062, .055)), (.85, (.003, .018, .024))])
    n.link(n.add("ShaderNodeBackground", {"Color": col, "Strength": .85}).outputs[0], n.add("ShaderNodeOutputWorld").inputs["Surface"])
    grass = st.surface("mossland", (.022, .046, .022), (.085, .135, .062), (.85, .98), 1.0, .9, 12)

    def bank(x):
        return 9.0 + 1.3 * math.sin(x * .28 + .5) + .7 * st.fbm(x, 0, 2.6, 5, 3)

    def z(x, y):
        b = bank(x)
        flat = 1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.4) / 1.3) ** 2)
        return (.16 * st.fbm(x, y, 2.6, 6, 4) * flat + .9 * st.smooth((abs(x - .6) - 3.4) / 5) * st.smooth((y + 1) / 6)) * (1 - st.smooth((y - b + 1.4) / 1.6)) - 1.0 * st.smooth((y - b + .8) / 1.4)
    st.terrain("nearbank", 60, 560, z, grass, (0, 8))
    far = st.surface("farland", (.110, .190, .060), (.360, .460, .180), (.85, .98), .5, .6, 8)
    st.terrain("farbank", 200, 300, lambda x, y: -1.0 + 1.3 * st.smooth((y - 34 - 1.5 * math.sin(x * .2)) / 3) + st.smooth((y - 42) / 26) * (3.0 + 4.8 * st.fbm(x, y, 18, 6, 9)), far, (0, 128))
    # river: still, dark, holding the far light
    m, nd, b = st.material("duskriver")
    b.inputs["Base Color"].default_value = (.006, .034, .026, 1)
    b.inputs["Roughness"].default_value = .06
    co = nd.add("ShaderNodeTexCoord").outputs["Object"]
    mp = nd.add("ShaderNodeMapping", {"Vector": co, "Scale": (.55, 1.8, 1)})
    for f in (0, F):
        mp.inputs["Location"].default_value = (.35 * f / fps, .05 * f / fps, 0)
        mp.inputs["Location"].keyframe_insert("default_value", frame=f)
    rip = nd.add("ShaderNodeTexNoise", {"Vector": mp.outputs[0], "Scale": 1.4, "Detail": 7, "Roughness": .55}).outputs[0]
    nd.link(nd.add("ShaderNodeBump", {"Height": rip, "Strength": .22, "Distance": .12}).outputs[0], b.inputs["Normal"])
    st.mesh_obj("river", [(-90, 4, -.34), (90, 4, -.34), (90, 60, -.34), (-90, 60, -.34)], [(0, 1, 2, 3)], m, False)
    # a glowing town on the bright side
    pale = st.glow("faraway", (1, .90, .55), 3.6)
    stone = _get("farstone", (.40, .38, .25), (.66, .62, .44), (.8, .95), 1.2, .4)
    for i in range(26):
        x = -15 + 38 * r.random()
        h = r.uniform(.9, 2.6) * (1.6 if i % 6 == 0 else 1)
        y = 40 + 4 * r.random()
        s = r.uniform(.7, 1.3)
        st.box("farhouse", (s * 1.4, 1.2, h), (x, y, .4 + h / 2), stone, .02)
        st.lathe("farroof", [(0, h * .55 + .7), (s * 1.05, 0), (0, 0)], stone, 4, None).location = (x, y, .4 + h)
        for j in range(2):
            st.box("farwindow", (.20, .03, .30), (x - .3 + .6 * j, y - .62, .4 + h * .55), pale, 0)
    dr.ball("fardawn", 5.0, st.glow("fardawn", (1, .93, .62), 1.7), (6.0, 118, -1.6), None, 1, 40)
    # tall ferns, glowing mushrooms, green trees
    fern = _get("fern", (.018, .085, .020), (.080, .235, .058), (.6, .85), 4, .4)
    kinds = []
    for q in range(3):
        v, f = [], []
        for j in range(11):
            a, L = TAU * j / 11 + r.uniform(-.2, .2), r.uniform(.6, .95)
            dirv = Vector((math.cos(a), math.sin(a), 0))
            side = Vector((-math.sin(a), math.cos(a), 0))
            for u in range(14):
                t = (u + 1) / 14
                p = dirv * L * t * .85 + Vector((0, 0, L * (1.1 * t - .95 * t * t)))
                ww = .17 * math.sin(math.pi * min(1, t * .9 + .12)) ** .8
                for s in (-1, 1):
                    k = len(v)
                    v += [tuple(p), tuple(p + side * s * ww * .5 + dirv * .035), tuple(p + side * s * ww + Vector((0, 0, -.03))), tuple(p + side * s * ww * .5 - dirv * .012)]
                    f.append((k, k + 1, k + 2, k + 3))
        kinds.append(dr.hide(st.mesh_obj("fernclump", v, f, fern, False)))
    for i in range(170):
        x, y = r.uniform(-9, 10), r.uniform(-3.2, 9)
        if y > bank(x) - 1.6 or ((x + 1.1) ** 2 + (y + 2.4) ** 2 < 1.5) or (abs(x - .6 - .15 * y) < 1.5 and y < 4):
            continue
        o = dr.copy(kinds[i % 3], (x, y, z(x, y) - .02), (0, 0, r.uniform(0, 6)), r.uniform(.6, 1.3))
        if i % 3 == 0:
            dr.swing(o, ctx, .04, 1.0, i, 1, 8)
    tufts = [dr.tuft("duskturf%d" % i, fern, 40, .16 + .05 * i, .16, i) for i in range(3)]
    for i in range(420):
        x, y = r.uniform(-8, 9), r.uniform(-3.6, 8.5)
        if y < bank(x) - 1.3 and (x + 1.1) ** 2 + (y + 2.4) ** 2 > .7:
            dr.copy(tufts[i % 3], (x, y, z(x, y) - .01), (0, 0, r.uniform(0, 6)), r.uniform(.5, 1.2))
    cap, stem = st.glow("mushcap", (.30, 1, .42), 1.5), _get("mushstem", (.28, .42, .26), (.50, .66, .46), (.6, .8), 4, .2)
    for i in range(34):
        x, y, k = r.uniform(-4.5, 5.5), r.uniform(-2.8, 6.5), r.uniform(.5, 1.5)
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 < 1.1 or y > bank(x) - 1.5:
            continue
        e = st.empty("mushroom", (x, y, z(x, y)))
        e.scale = (k,) * 3
        st.tube("stem", [(0, 0, 0), (.005, 0, .07), (.0, 0, .15)], .014, stem, e)
        st.lathe("cap", [(0, .20), (.04, .195), (.075, .165), (.085, .135), (0, .145)], cap, 20, e)
    _woods(r, ((-6.4, 4.6, 1.05), (-8.6, 8.0, 1.2), (8.0, 5.6, 1.15), (10.5, 8.5, 1.3), (-11.5, 5.4, 1.3)), z, 7, 6.6, ((.010, .055, .016), (.045, .150, .042)))
    # their father's cattle, pale green in the dusk
    hide = _get("palecow", (.170, .250, .150), (.400, .500, .340), (.75, .92), 3, .4, 20)
    for i, (x, y, a, k) in enumerate(((3.4, 5.6, .5, .95), (1.7, 6.7, -2.4, .9), (4.9, 7.0, 2.6, .85))):
        e = st.empty("cow", (x, y, z(x, y)))
        e.rotation_euler, e.scale = (0, 0, a), (k,) * 3
        st.tube("body", [(-.72, 0, 1.02), (-.35, 0, 1.03), (.25, 0, 1.0), (.68, 0, 1.06)], .33, hide, e, lambda u: .78 + .32 * math.sin(math.pi * min(1, u * .9 + .08)))
        for sx in (-.55, .52):
            for sy in (-.17, .17):
                st.tube("leg", [(sx, sy, .92), (sx + .02, sy, .45), (sx, sy, .02)], .085, hide, e, lambda u: 1.2 - .6 * u)
        hd = st.empty("headjoint", (.72, 0, 1.12), e)
        st.tube("neck", [(-.06, 0, 0), (.18, 0, -.18), (.36, 0, -.44)], .17, hide, hd, lambda u: 1.15 - .4 * u)
        q = dr.ball("skull", .15, hide, (.45, 0, -.58), hd, 1, 22)
        q.scale, q.rotation_euler = (1.45, .85, .85), (0, .9, 0)
        for s in (-1, 1):
            st.tube("horn", [(.38, s * .10, -.46), (.37, s * .24, -.38), (.42, s * .28, -.25)], .022, stem, hd, lambda u: 1.2 - .8 * u)
            o = dr.ball("ear", .06, hide, (.33, s * .19, -.50), hd, 1, 12)
            o.scale = (.5, 1.4, .5)
        st.tube("tail", [(-.76, 0, 1.12), (-.90, 0, .8), (-.88, .02, .42)], .024, hide, e)
        for f in range(0, F + 5, 5):
            t = f / fps
            hd.rotation_euler = (0, .10 + .12 * math.sin(t * .9 + i * 2), .08 * math.sin(t * .5 + i))
            hd.keyframe_insert("rotation_euler", frame=f)
    for i, (x, y, a, k, sk) in enumerate(((1.0, 1.05, .12, 1.0, True), (1.85, .85, -.2, .82, False))):
        e, hh = _person((x, y, z(x, y)), a, i, k, ((.2, .3), (.3, .3)), True, "hair", sk)
        _breathe(ctx, e, i, .02, .015)
        if sk:
            st.tube("crook", [(.0, -.03, -1.25), (0, -.03, -.3), (0, -.03, .30), (.05, -.03, .42), (.13, -.03, .40), (.14, -.03, .30)], .016, gs._wood("deadbranch", (.060, .042, .030), (.180, .135, .100)), hh[0])
    st.motes(80, ((-6, 8), (-2, 12), (.2, 4.5)), .014, st.glow("greenfly", (.55, 1, .40), 6), F, (.12, 0, .05), 7)
    st.light("AREA", (6.0, 26, 8), (0, 0, 1), 5200, (.86, 1, .56), 14).visible_glossy = False
    st.light("AREA", (-3.8, -4.8, 4.8), (.4, .4, .8), 250, (.98, 1, .86), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -3.4, 5.0), (1, 1.5, .8), 260, (.55, .88, .84), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.6), (.25, 1.7, 2.25), ctx.move, ctx.amount, F, 29, (1.4, 1.6, 1.0), 6)
    st.grade((.34, .50, .30), 30, 150, .16, .6, .95, .10)


def green_cave(ctx):
    """A dark cave: two small green children walk toward a blaze of daylight at the far end, following the sound of bells."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(7)
    st.world_color((.006, .014, .012), .35)
    rock = _get("limerock", (.036, .044, .036), (.150, .165, .135), (.75, .95), .9, 1.0, 12)
    v, f, A, B = [], [], 90, 80
    cx = lambda y: .9 + .055 * max(0, y - 4) + .5 * math.sin(y * .22)
    for j in range(B + 1):
        y = -10 + 34 * j / B
        R = 5.6 - 2.6 * st.smooth((y - 2) / 18)
        for i in range(A + 1):
            a = -.25 + (math.pi + .5) * i / A
            k = R * (1 + .20 * st.fbm(math.cos(a) * 3, y + math.sin(a) * 3, 1.7, 6, 5) + .10 * st.fbm(math.cos(a) * 9, y * 2.5, 1.2, 4, 8))
            v.append((cx(y) + k * 1.05 * math.cos(a), y, max(-.4, k * 1.10 * math.sin(a))))
    f = [(j * (A + 1) + i, j * (A + 1) + i + 1, (j + 1) * (A + 1) + i + 1, (j + 1) * (A + 1) + i) for j in range(B) for i in range(A)]
    st.mesh_obj("cavewall", v, f, rock, True)

    def z(x, y):
        flat = 1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.4) / 1.3) ** 2)
        return .12 * st.fbm(x, y, 1.1, 7, 4) * flat + .32 * st.smooth((abs(x - cx(y)) - 1.7) / 1.6) + .012 * max(0, y)
    st.terrain("cavefloor", 34, 420, z, _get("cavefloor", (.030, .034, .026), (.125, .130, .102), (.65, .95), 1.1, 1.0, 14), (0, 8))
    for i in range(130):
        q = r.choice((.05, .09, .16, .30)) * r.uniform(.8, 1.3)
        x, y = r.uniform(-4, 6), r.uniform(-3.6, 20)
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 < 1 or abs(x - cx(y)) < .9 and y > 0:
            continue
        st.rock("cavestone", (q, q * .8, q * .7), rock, i % 9, 3, .35).location = (x, y, z(x, y))
    for i in range(38):                                      # stalactites
        x, y = r.uniform(-3.4, 5.2), r.uniform(-1, 15)
        R = 5.6 - 2.6 * st.smooth((y - 2) / 18)
        u = (x - cx(y)) / (R * 1.05)
        if abs(u) > .85:
            continue
        top, L = R * 1.18 * math.sqrt(1 - u * u), r.uniform(.4, 1.5)
        st.tube("stalactite", [(x, y, top + .5), (x + .02, y, top - L * .45), (x, y, top - L)], .11 + .05 * L, rock, None, lambda t: 1.5 - 1.45 * t)
    # the light at the end
    Y = 23.5
    dr.ball("daylight", 4.4, st.glow("daylight", (1, .93, .74), 5.0), (cx(Y), Y + 2.0, 1.8), None, 1, 40)
    q = st.light("AREA", (cx(21), 21.0, 2.6), (cx(4), 2.0, .8), 4200, (1, .92, .72), 3.2)
    q.visible_glossy = q.visible_camera = False
    # shafts of light down the passage
    m, nd, b = st.material("caveshaft")
    fc = nd.math("SUBTRACT", 1, nd.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"])
    gy = nd.add("ShaderNodeSeparateXYZ", {0: nd.add("ShaderNodeTexCoord").outputs["Generated"]}).outputs[1]
    nd.link(nd.add("ShaderNodeAddShader", {0: nd.add("ShaderNodeBsdfTransparent").outputs[0], 1: nd.add("ShaderNodeEmission", {"Color": (1, .92, .72, 1), "Strength": nd.math("MULTIPLY", nd.math("POWER", fc, 2.0), nd.math("MULTIPLY", nd.math("POWER", gy, 1.8), .10))}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    for i in range(7):
        a = TAU * i / 7
        o = st.tube("shaft", [(cx(Y) + .8 * math.cos(a), Y, 1.8 + .8 * math.sin(a)), (cx(14) + 1.4 * math.cos(a), 14, 1.6 + 1.1 * math.sin(a)), (cx(3) + 2.4 * math.cos(a), 3, 1.4 + 1.7 * math.sin(a))][::-1], .55, m)
        o.visible_shadow = False
    # the children, walking hand in hand toward it, looking back once
    for i, (dx, k, sk) in enumerate(((-.30, 1.0, True), (.42, .82, False))):
        e, hh = _person((0, 0, 0), math.pi, i, k, ((.1, .2), (.1, .2)), True, "hair", sk)
        for f in range(0, F + 3, 3):
            t = f / fps
            y = 1.3 + .34 * t
            x = cx(y) + dx
            e.location = (x, y, z(x, y) + .02 * abs(math.sin(t * 3.4 + i)))
            e.rotation_euler = (.04, .035 * math.sin(t * 3.4 + i), math.pi + .10 * math.sin(t * .7 + i))
            e.keyframe_insert("location", frame=f)
            e.keyframe_insert("rotation_euler", frame=f)
    # wet pools catching the light, moss, glowing mushrooms near us
    water = _get("cavepool", (.004, .010, .008), (.010, .022, .018), (.02, .05), 2, .02)
    for x, y, k in ((3.2, 2.6, .9), (-2.4, 4.6, .8), (3.2, 6.4, .7)):
        o = dr.ball("pool", k, water, (x, y, z(x, y) + .02), None, .03, 40)
        o.scale = (1.3, .8, .04)
    cap, stem = st.glow("mushcap", (.30, 1, .42), 1.5), _get("mushstem", (.28, .42, .26), (.50, .66, .46), (.6, .8), 4, .2)
    for i in range(24):
        x, y, k = r.choice((-1, 1)) * r.uniform(1.9, 3.4) + .9, r.uniform(-2.4, 7), r.uniform(.6, 1.5)
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 < 1.3:
            continue
        e = st.empty("mushroom", (x, y, z(x, y)))
        e.scale = (k,) * 3
        st.tube("stem", [(0, 0, 0), (.005, 0, .07), (.0, 0, .15)], .014, stem, e)
        st.lathe("cap", [(0, .20), (.04, .195), (.075, .165), (.085, .135), (0, .145)], cap, 20, e)
    st.motes(70, ((-3, 5), (-1, 16), (.3, 5)), .008, st.glow("cavedust", (1, .92, .70), 2.2), F, (.03, -.12, .02), 5)
    st.light("AREA", (-3.4, -4.6, 3.8), (.2, .4, .8), 300, (1, .98, .86), 2.0).visible_glossy = False
    st.light("AREA", (4.0, -3.4, 4.2), (1, 1.8, .8), 300, (.50, .86, .80), 2.4).visible_glossy = False
    st.camera((-.5, -7.8, 2.0), (.25, 1.7, 2.25), ctx.move, ctx.amount, F, 29, (1.1, 4.0, 1.0), 6)
    st.grade((.16, .22, .15), 16, 90, .12, .7, .95, .22)


def green_village(ctx):
    """Woolpit today, in the evening: thatched cottages with lit windows, the church spire, and an iron village sign with a wolf and two children on it."""
    F, r = ctx.frames, random.Random(1977)
    sky._daysky((.045, .085, .250), (1.0, .58, .34), .72, .42)
    lawn = st.surface("green", (.040, .080, .018), (.125, .200, .052), (.85, .98), 1.0, .8, 14)
    road = st.surface("lane", (.060, .058, .056), (.170, .165, .158), (.8, .95), 1.4, .6, 16)

    def z(x, y):
        flat = 1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.4) / 1.3) ** 2)
        return .05 * st.fbm(x, y, 2.0, 5, 3) * flat - .16 * math.exp(-((y - 7.6) / 1.5) ** 4) + max(0, y - 22) * .02
    st.terrain("villagegreen", 80, 520, z, lawn, (0, 30))
    st.mesh_obj("lane", [(-40, 6.4, -.055), (40, 6.4, -.055), (40, 8.8, -.055), (-40, 8.8, -.055)], [(0, 1, 2, 3)], road, False)
    tufts = [dr.tuft("turf%d" % i, _get("grassblade", (.060, .100, .022), (.190, .255, .065), (.6, .85), 3, .3), 40, .10 + .04 * i, .16, i) for i in range(3)]
    for i in range(700):
        x, y = r.uniform(-8, 9), -3.6 + 9.6 * r.random() ** 1.2
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 > .6:
            dr.copy(tufts[i % 3], (x, y, z(x, y) - .01), (0, 0, r.uniform(0, 6)), r.uniform(.6, 1.2))
    for i, (x, y, a, w) in enumerate(((-6.6, 10.4, .10, 5.0), (-.4, 11.0, -.03, 4.4), (5.4, 10.6, -.08, 5.2), (11.6, 11.0, -.2, 4.8))):
        _thatch((x, y, z(x, y)), a, w, 3.6, 2.2, i)
    _church((5.4, 26, z(5, 26)), 1.05, True, True)
    _woods(r, ((-11, 19, 1.1), (-5.6, 21, 1.2), (14, 20, 1.2), (-15, 24, 1.4)), z, 9)
    # the sign: oak post, iron silhouettes in a frame
    SX, SY = 1.95, 2.3
    oak, iron, gold, green = gs._wood("signoak", (.060, .040, .026), (.185, .130, .088)), _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4), _get("gilt", (.46, .29, .06), (.80, .56, .17), (.18, .32), 4, .1, metallic=1), _get("signgreen", (.030, .150, .032), (.080, .290, .070), (.3, .5), 4, .1)
    st.lathe("signbase", [(0, .34), (.42, .34), (.46, .28), (.55, .05), (.60, 0), (0, 0)], boston_cobble(), 40).location = (SX, SY, z(SX, SY))
    st.box("signpost", (.20, .20, 3.0), (SX, SY, 1.55), oak, .02)
    Z0 = 3.05
    st.box("signplinth", (2.5, .16, .30), (SX, SY, Z0), oak, .03)
    from scenes_wow import _text
    _text("WOOLPIT", .22, gold, (SX, SY - .092, Z0), (math.pi / 2, 0, 0), extrude=.012)
    # iron arch
    st.tube("signarch", [(SX + 1.15 * math.cos(math.pi * i / 24), SY, Z0 + .15 + 1.72 * math.sin(math.pi * i / 24) ** .8) for i in range(25)], .040, iron)
    for i in range(9):
        a = math.pi * (i + .5) / 9
        st.lathe("ball", [(0, -.05), (.05, 0), (0, .05)], gold, 16).location = (SX + 1.20 * math.cos(a), SY, Z0 + .15 + 1.78 * math.sin(a) ** .8)

    def cut(name, pts, mat, x0, z0, k, flip=1, dy=0.0):     # flat iron figure
        o = st.mesh_obj(name, [(SX + x0 + flip * x * k, SY + dy, Z0 + .15 + z0 + y * k) for x, y in pts], [tuple(range(len(pts)))], mat, False)
        m_ = o.modifiers.new("t", "SOLIDIFY")
        m_.thickness, m_.offset = .035, 0
        return o
    wolf = [(-.95, .0), (-.80, .0), (-.74, .34), (-.55, .42), (-.05, .40), (.18, .36), (.22, .0), (.37, .0), (.40, .40), (.50, .66), (.78, .72), (.86, .80), (.64, .92), (.58, 1.08), (.48, .96), (.36, .98), (.20, .78), (-.50, .76), (-.78, .70), (-1.02, .44), (-1.22, .30), (-1.12, .24), (-.92, .34)]
    cut("wolf", wolf, iron, -.42, .06, .56)
    cut("treesign", [(-.05, 0), (.05, 0), (.05, .7), (.40, .75), (.52, 1.0), (.36, 1.25), (.30, 1.55), (0, 1.75), (-.30, 1.55), (-.38, 1.25), (-.52, 1.0), (-.38, .75), (-.05, .7)], iron, -.28, .62, .52, 1, .05)
    child = [(-.07, 0), (-.02, 0), (0, .20), (.02, 0), (.08, 0), (.10, .30), (.20, .30), (.10, .66), (.24, .52), (.27, .56), (.10, .80), (.05, .82), (.10, .90), (.10, 1.02), (.0, 1.10), (-.10, 1.02), (-.10, .90), (-.05, .82), (-.10, .80), (-.22, .50), (-.19, .47), (-.10, .64), (-.18, .30), (-.10, .30)]
    cut("girlsign", child, green, .46, .06, .92, 1, -.02)
    cut("boysign", child, green, .80, .06, .74, -1, -.02)
    cut("steeplesign", [(-.12, 0), (.12, 0), (.12, .55), (.0, 1.10), (-.12, .55)], iron, .16, .06, 1.0, 1, .06)
    # flowers round the base, a bench, a street lamp
    for i in range(70):
        a, d = r.uniform(0, TAU), r.uniform(.65, 1.1)
        x, y = SX + d * math.cos(a), SY + d * math.sin(a)
        st.tube("flowerstem", [(x, y, z(x, y)), (x, y, z(x, y) + .10), (x + .01, y, z(x, y) + r.uniform(.18, .30))], .005, _get("grassblade", (.060, .100, .022), (.190, .255, .065), (.6, .85), 3, .3))
        dr.ball("bloom", .035, _get("bloom%d" % (i % 3), *(((.42, .05, .04), (.68, .13, .09)), ((.52, .36, .05), (.80, .62, .15)), ((.42, .40, .46), (.72, .70, .76)))[i % 3], (.5, .7)), (x + .01, y, z(x, y) + .24), None, .7, 10)
    st.tube("lamppost", [(-3.7, 5.4, 0), (-3.7, 5.4, 1.8), (-3.7, 5.4, 3.3)], .055, iron)
    st.lathe("lantern", [(0, .62), (.06, .56), (.22, .46), (.20, .44), (0, .46)], iron, 6).location = (-3.7, 5.4, 3.3)
    st.lathe("lanternglass", [(0, .44), (.17, .43), (.11, .04), (0, .03)], st.glow("lanternlight", (1, .74, .36), 6), 6).location = (-3.7, 5.4, 3.3)
    q = st.light("POINT", (-3.7, 5.3, 3.55), (0, 0, 0), 120, (1, .70, .36), .15)
    q.visible_camera = q.visible_glossy = False
    st.light("SUN", (-6.0, -2.4, 2.6), (0, 3, 1.5), 2.2, (1, .66, .40), .03)
    st.light("AREA", (-3.8, -4.8, 4.8), (1.4, 1.6, 1.8), 330, (1, .84, .62), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -3.4, 5.4), (1.4, 1.5, 1.2), 330, (.50, .66, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.0), (.25, 1.7, 2.55), ctx.move, ctx.amount, F, 29, (1.8, 2.3, 2.8), 6)
    st.grade((.80, .56, .46), 32, 150, .16, .6, .95, .06)


def boston_cobble():
    import scenes_boston as boston
    return boston._cobbles("fieldstone")


ALL = (green_pit, green_hall, green_land, green_cave, green_village)
SETS = {
    "green_pit": dict(hero=(1.3, .6, 1.2), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.3, .6, 1.6), outfit="none", act="amazed", cam=((-.5, -8.0, 2.7), (.25, 1.7, 2.20), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=((1, .85, .62), (.72, .84, 1), .95)),
    "green_hall": dict(hero=(1.3, 3.0, 1.4), at=(-1.25, -2.0, 0), scale=.80, yaw=30, look=(1.3, 3.0, 1.6), outfit="none", act="lean_in", cam=((-.5, -7.8, 2.4), (.25, 1.7, 2.25), 29), calm=.35, front=dict(at=(-.85, -2.7, 0), yaw=0), light=((1, .80, .56), (.52, .66, 1), .95)),
    "green_land": dict(hero=(1.4, 1.2, 1.4), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.4, 1.2, 1.7), outfit="none", act="amazed", cam=((-.5, -8.0, 2.6), (.25, 1.7, 2.25), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=((.84, 1, .74), (.42, .90, .74), .95)),
    "green_cave": dict(hero=(1.1, 2.4, 1.3), at=(-1.10, -2.4, 0), scale=.80, yaw=28, look=(1.1, 3, 1.7), outfit="none", act="point", cam=((-.5, -7.8, 2.0), (.25, 1.7, 2.25), 29), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=((.90, 1, .84), (.45, .86, .76), .95)),
    "green_village": dict(hero=(1.9, 2.3, 3.4), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.9, 2.3, 3.4), outfit="none", act="point", cam=((-.5, -8.0, 2.0), (.25, 1.7, 2.55), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=((1, .80, .56), (.50, .66, 1), .95)),
}
