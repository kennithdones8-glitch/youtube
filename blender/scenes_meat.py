"""The Kentucky meat shower of 1876: the farmyard, the tasters, the jelly idea, the laboratory, the vultures and the last jar."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_astrocat as ac
import scenes_boston as boston
import scenes_ghost as gs
import scenes_hoax as hoax
import scenes_sky as sky
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau


def _get(name, make):
    return bpy.data.materials.get(name) or make()


def _meatmat():
    """Raw beef: deep red with pale streaks of fat."""
    m, n, b = st.material("beef")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, 3.2, 1)}).outputs[0], "Scale": 1.7, "Detail": 7, "Roughness": .6, "Distortion": 1.6}).outputs[0]
    n.link(n.ramp(a, [(.36, (.150, .010, .012)), (.52, (.360, .036, .034)), (.60, (.440, .090, .076)), (.655, (.72, .50, .42))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Radius"].default_value, b.inputs["Subsurface Scale"].default_value = .34, .12, (1, .2, .1), .06
    n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": .5, "Distance": .08}).outputs[0], b.inputs["Normal"])
    return m


def _chunks(n=5):
    m = _meatmat()
    out = []
    for i in range(n):
        o = st.rock("chunk%d" % i, (1, .85, .34), m, i + 3, 4, .30)
        o.data.shade_smooth()
        out.append(dr.hide(o))
    return out


def _farm_ground(ctx, r, clear, n=1500):
    grass = st.surface("turf", (.045, .075, .018), (.135, .185, .050), (.85, .97), 1.1, .8, 14)
    dirt, nd, b = st.material("yard")
    co = nd.add("ShaderNodeTexCoord").outputs["Object"]
    a = nd.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.0, "Detail": 9, "Roughness": .62}).outputs[0]
    p = nd.add("ShaderNodeSeparateXYZ", {0: co})
    d = nd.math("SQRT", nd.math("ADD", nd.math("POWER", nd.math("MULTIPLY", nd.math("SUBTRACT", p.outputs[0], .8), .30), 2), nd.math("POWER", nd.math("MULTIPLY", nd.math("SUBTRACT", p.outputs[1], 1.0), .17), 2)))
    f = nd.add("ShaderNodeMapRange", {"Value": nd.math("ADD", d, nd.math("MULTIPLY", nd.math("SUBTRACT", a, .5), .9)), "From Min": .72, "From Max": 1.02}).outputs[0]
    soil, turf = nd.ramp(a, [(.34, (.130, .078, .042)), (.66, (.300, .200, .118))]), nd.ramp(a, [(.34, (.050, .085, .020)), (.66, (.140, .190, .052))])
    nd.link(nd.add("ShaderNodeMix", {0: f, 6: soil, 7: turf}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .9
    nd.link(nd.add("ShaderNodeBump", {"Height": nd.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 9, "Detail": 9}).outputs[0], "Strength": .7, "Distance": .06}).outputs[0], b.inputs["Normal"])

    def gz(x, y):
        return .05 * st.fbm(x, y, 1.6, 5, 3) + max(0, y - 16) * .035
    st.terrain("yard", 80, 260, gz, dirt, (0, 26))
    st.terrain("hills", 150, 220, lambda x, y: -1.4 + st.smooth((y - 34) / 26) * (4.2 + 4.4 * st.fbm(x, y, 21, 5, 12)), grass, (0, 92))
    tufts = [dr.tuft("turf%d" % i, st.surface("grassblade", (.060, .100, .022), (.190, .255, .065), (.6, .85), 3, .3), 34, .20 + .05 * i, .16, i) for i in range(3)]
    for i in range(n):
        x, y = r.uniform(-10, 12), -3 + 26 * r.random() ** 1.4
        if clear(x, y):
            continue
        dr.copy(tufts[i % 3], (x, y, gz(x, y) - .01), (0, 0, r.uniform(0, 6)), r.uniform(.6, 1.35))
    return gz


def _oak(seed, H, bark, leaf):
    """A bare spring oak with the first small leaves."""
    r = random.Random(seed)
    parts = [st.tube("trunk", [(0, 0, -.2), (.06, .03, H * .22), (.0, .08, H * .45)], .20 * H / 6, bark, None, lambda u: 1.35 - .5 * u)]
    v, f = [], []

    def grow(p, d, L, w, lv):
        q = p + d * L
        m = p.lerp(q, .5) + Vector((r.uniform(-.06, .06), r.uniform(-.06, .06), r.uniform(0, .08))) * L
        parts.append(st.tube("limb", [tuple(p), tuple(m), tuple(q)], w, bark, None, lambda u: 1.1 - .45 * u))
        if lv == 0:
            for _ in range(26):
                c = q + Vector((r.gauss(0, .24), r.gauss(0, .24), r.gauss(0, .18)))
                a = r.uniform(0, TAU)
                s = Vector((math.cos(a), math.sin(a), r.uniform(-.5, .5))) * .045
                u = Vector((-math.sin(a), math.cos(a), r.uniform(-.5, .5))) * .028
                k = len(v)
                v.extend((tuple(c - s), tuple(c + u), tuple(c + s), tuple(c - u)))
                f.append((k, k + 1, k + 2, k + 3))
            return
        for _ in range(3 if lv > 1 else 4):
            e = (d + Vector((r.uniform(-.8, .8), r.uniform(-.8, .8), r.uniform(-.1, .5)))).normalized()
            grow(q, e, L * r.uniform(.62, .82), w * .62, lv - 1)
    for i in range(4):
        a = TAU * i / 4 + r.uniform(-.4, .4)
        grow(Vector((0, .08, H * .43)), Vector((.62 * math.cos(a), .62 * math.sin(a), .85)).normalized(), H * .22, .085 * H / 6, 2)
    parts.append(st.mesh_obj("newleaves", v, f, leaf, False))
    return [dr.hide(o) for o in parts]


def _cabin(loc, yaw, k=1.0):
    """A white board farmhouse with a shingle roof, a porch and a stone chimney."""
    e = st.empty("farmhouse", loc)
    e.rotation_euler, e.scale = (0, 0, yaw), (k, k, k)
    wall, trim, wood = gs._planks("whitewash", (.36, .35, .31), (.62, .61, .56), .20), st.surface("housetrim", (.40, .39, .36), (.66, .65, .61), (.6, .8), 3, .3), gs._wood("porchwood", (.075, .052, .034), (.215, .155, .105))
    shingle = dr.blocks("shingles", (.050, .040, .034), (.150, .122, .100), (.018, .014, .012), (3.2, 3.2, 3.2), 1.0, .8, (.8, .95))
    dark = st.surface("cabinglass", (.020, .026, .032), (.050, .062, .072), (.05, .12), 2, .02)
    st.box("house", (5.2, 3.6, 2.7), (0, 1.8, 1.65), wall, .02, parent=e)
    st.box("base", (5.4, 3.8, .35), (0, 1.8, .15), boston._cobbles("fieldstone"), .03, parent=e)
    st.mesh_obj("gable", [(-2.6, 0, 3.0), (-2.6, 3.6, 3.0), (-2.6, 1.8, 4.5), (2.6, 0, 3.0), (2.6, 3.6, 3.0), (2.6, 1.8, 4.5)], [(0, 1, 2), (3, 5, 4)], wall, False, e)
    for s in (-1, 1):
        st.box("roof", (5.9, 2.55, .12), (0, 1.8 + s * 1.02, 3.72), shingle, .01, (-s * .69, 0, 0), e)
    st.box("porchroof", (5.4, 1.75, .09), (0, -.80, 2.72), shingle, .01, (.22, 0, 0), e)
    st.box("porchfloor", (5.3, 1.7, .12), (0, -.82, .34), wood, .01, parent=e)
    for i in range(4):
        x = -2.5 + i * 5 / 3
        st.box("post", (.11, .11, 2.1), (x, -1.55, 1.45), trim, .01, parent=e)
    for a, b_ in ((-2.5, -.85), (.85, 2.5)):
        st.box("handrail", (b_ - a, .06, .06), ((a + b_) / 2, -1.55, 1.12), trim, .01, parent=e)
        for i in range(int((b_ - a) / .18)):
            st.box("spindle", (.03, .03, .68), (a + .09 + i * .18, -1.55, .76), trim, 0, parent=e)
    for i in range(2):
        st.box("step", (1.4, .34, .12), (0, -1.85 - .3 * i, .22 - .12 * i), wood, .01, parent=e)
    st.box("door", (.92, .08, 1.95), (0, -.03, 1.40), gs._wood("farmdoor", (.040, .060, .050), (.110, .150, .125)), .02, parent=e)
    for s in (-1, 1):
        st.box("window", (.80, .05, 1.10), (s * 1.6, -.02, 1.75), dark, 0, parent=e)
        for dx, dz, sx, sz in ((0, 0, .04, 1.1), (0, 0, .8, .04), (.42, 0, .08, 1.26), (-.42, 0, .08, 1.26), (0, .59, .92, .08), (0, -.59, .98, .09)):
            st.box("frame", (sx, .09, sz), (s * 1.6 + dx, -.03, 1.75 + dz), trim, .006, parent=e)
    st.box("chimney", (.85, .7, 5.4), (2.95, 1.8, 2.5), boston._cobbles("fieldstone2"), .04, parent=e)
    return e


def _hen(ctx, loc, yaw, k=1.0, seed=0, peck=True):
    B, L = ac._blob, ac._limb
    g = st.empty("hen", loc)
    g.scale, g.rotation_euler = (k, k, k), (0, 0, yaw)
    c = (((.130, .045, .018), (.330, .135, .055)), ((.36, .34, .30), (.66, .64, .58)), ((.018, .017, .018), (.060, .056, .058)))[seed % 3]
    feather, red, leg = _get("hen%d" % (seed % 3), lambda: hoax._fur("hen%d" % (seed % 3), *c, .6)), _get("comb", lambda: st.surface("comb", (.30, .012, .012), (.52, .035, .030), (.5, .7))), _get("henleg", lambda: st.surface("henleg", (.34, .22, .05), (.58, .40, .12), (.5, .7)))
    v, f = [], []
    B(v, f, (0, .02, .28), (.115, .165, .125))
    B(v, f, (0, -.09, .31), (.090, .09, .10))
    for i in range(5):
        a = -.5 + i * .25
        L(v, f, [(0, .14, .33), (.05 * math.sin(a * 2), .25, .44), (.10 * math.sin(a * 2), .30 + .03 * math.cos(a), .54)], [.055, .035, .016])
    for s in (-1, 1):
        B(v, f, (s * .10, .04, .29), (.035, .12, .08))
    hoax._skin("feathers", v, f, feather, g, .013, 4)
    h = st.empty("henneck", (0, -.13, .34), g)
    v, f = [], []
    L(v, f, [(0, .02, -.03), (0, -.04, .10), (0, -.055, .17)], [.070, .046, .042])
    hoax._skin("head", v, f, feather, h, .010, 4)
    st.tube("beak", [(0, -.09, .165), (0, -.115, .160), (0, -.135, .15)], .014, leg, h, lambda u: 1.2 - 1.0 * u)
    for i in range(3):
        dr.ball("combtip", .017, red, (0, -.075 + .024 * i, .218 - .003 * i), h, 1.3, 10)
    dr.ball("wattle", .016, red, (0, -.095, .130), h, 1.5, 10)
    hoax._eyes(h, -.078, .180, .034, .008)
    for s in (-1, 1):
        st.tube("shank", [(s * .045, .02, .18), (s * .045, .02, .09), (s * .045, .01, .012)], .010, leg, g)
        for a in (-.5, 0, .5):
            st.tube("toe", [(s * .045, .01, .012), (s * .045 + .03 * math.sin(a), -.02, .010), (s * .045 + .06 * math.sin(a), -.05, .008)], .007, leg, g)
    for fr in range(0, ctx.frames + 2, 2):
        t = fr / ctx.fps
        u = max(0, math.sin(t * 1.3 + seed * 2)) * (.5 + .5 * math.sin(t * 8 + seed)) if peck else .1 * math.sin(t * 3 + seed)
        h.rotation_euler = (1.75 * u, 0, .3 * math.sin(t * .9 + seed))
        h.keyframe_insert("rotation_euler", frame=fr)
    return g


def farm_shower(ctx):
    """A Kentucky farmyard, 3 March 1876. show=fall: red flakes come drifting down out of a clear sky while the farmer's wife stirs her soap. show=taste: next day, two gentlemen try a piece."""
    taste, F, fps, r = ctx.p.get("show", "fall") == "taste", ctx.frames, ctx.fps, random.Random(1876)
    sky._daysky((.030, .150, .500), (.62, .78, .96), .95, .10)

    def clear(x, y):
        return abs(x + 1.1) < .55 and abs(y + 2.5) < .5 or (abs(x - .8) / 3.0) ** 2 + (abs(y - 1.0) / 5.4) ** 2 < r.uniform(.55, 1.0) or (x > -2.0 and x < 5.5 and 7.2 < y < 13.5)
    gz = _farm_ground(ctx, r, clear)
    _cabin((1.5, 9.8, 0), -.12, 1.0)
    bark, leaf = st.surface("oakbark", (.040, .030, .022), (.130, .100, .074), (.85, .97), 4, .9, 14), st.surface("springleaf", (.085, .140, .025), (.250, .340, .080), (.6, .85), 3, .3)
    trees = [_oak(i, 6.0, bark, leaf) for i in range(2)]
    for i, (x, y, k) in enumerate(((-4.6, 10.5, 1.15), (7.2, 14.5, 1.25), (-8.5, 17, 1.2), (-2.6, 21, 1.1), (4.0, 24, 1.3), (11, 22, 1.2), (-13, 25, 1.3), (-6.2, 27, 1.2))):
        e = st.empty("oak", (x, y, gz(x, y)))
        e.scale, e.rotation_euler = (k, k, k), (0, 0, i * 1.7)
        for o in trees[i % 2]:
            dr.copy(o, (0, 0, 0), parent=e)
    wood = gs._wood("railfence", (.085, .066, .050), (.245, .200, .155))
    for side in range(2):                                  # a zigzag split-rail fence
        for i in range(8):
            y0, y1 = 1.6 + i * 1.55, 1.6 + (i + 1) * 1.55
            x0, x1 = -4.1 + .34 * (i % 2), -4.1 + .34 * ((i + 1) % 2)
            if side:
                x0, x1 = 6.6 - x0 - 4.1 + 2.6, 6.6 - x1 - 4.1 + 2.6
            for j in range(4):
                st.tube("splitrail", [(x0, y0 - .14, .18 + .26 * j + .10 * (i % 2)), ((x0 + x1) / 2, (y0 + y1) / 2, .19 + .26 * j + .10 * (i % 2)), (x1, y1 + .14, .18 + .26 * j + .10 * (i % 2))], .055, wood)
    chunks = _chunks()
    for i in range(110 if taste else 34):                  # already on the ground, and on the fence
        x, y = r.uniform(-3.6, 5.6), -1.6 + 10 * r.random() ** 1.2
        if abs(x + 1.1) < .7 and y < -1.4:
            continue
        s = r.uniform(.045, .10)
        dr.copy(chunks[i % 5], (x, y, gz(x, y) + .025), (r.uniform(-.3, .3), r.uniform(-.3, .3), r.uniform(0, 6)), s)
    M = sun._folk()
    if taste:
        fine = [st.surface("frock%d" % i, a, b_, (.75, .92), 3, .4, 26) for i, (a, b_) in enumerate((((.020, .022, .030), (.065, .070, .090)), ((.070, .050, .032), (.190, .140, .092))))]
        silver = st.surface("forksteel", (.36, .37, .39), (.66, .67, .69), (.08, .18), 2, .05, metallic=1)
        for i, (x, y, a) in enumerate(((.90, 1.0, .30), (2.45, 1.25, -.30))):
            g, h = sun._man((x, y, .02), a, fine[i], M["pants"], M["skin"], st.surface("tophat", (.010, .010, .012), (.034, .034, .038), (.4, .6)), 1.14, ((1.0, 1.5), (.3, .4)) if i == 0 else ((.3, .4), (1.0, 1.5)), M["beard"] if i else None)
            for o in list(g.children):
                if o.name.startswith("hat"):
                    st.lathe("crown", [(0, .27), (.115, .27), (.120, .25), (.116, .02), (0, .02)], o.data.materials[0], 30, o)
            dr.ball("moustache", .034, M["beard"], (0, -.150, 1.668), g, .5, 14).scale = (1.8, .7, .5)
            hand = h[i]
            k = st.empty("fork", (0, -.02, -.33), hand)
            k.rotation_euler = (math.pi / 2 + .5, 0, 0)
            st.tube("forkstem", [(0, 0, -.06), (0, 0, .04), (0, 0, .14)], .008, silver, k)
            for s in (-1, 0, 1):
                st.tube("tine", [(s * .014, 0, .14), (s * .016, 0, .18), (s * .016, 0, .23)], .0035, silver, k)
            dr.copy(chunks[i], (0, 0, .235), (.5, 1.2, .4), .058, k)
            for f in range(0, F + 2, 2):                   # a very careful chew
                t = f / fps
                hand.rotation_euler.x = -(1.62 + .20 * math.sin(t * 1.5 + i * 2))
                hand.keyframe_insert("rotation_euler", frame=f)
                g.rotation_euler = (.02 * math.sin(t * 5.5), .02 * math.sin(t * 1.1 + i), a)
                g.keyframe_insert("rotation_euler", frame=f)
        lady = gs._lady((3.75, 3.2, .02), -.75, 1.10, (.16, .075, .060))
        dr.swing(lady, ctx, .07, 1.0, 0, 2, base=-.75)
    else:
        for i in range(150):                               # the shower: steady, slow, turning over and over
            s, v0 = r.uniform(.045, .115), r.uniform(1.5, 2.2)
            x, y = r.uniform(-4.4, 6.4), r.uniform(-2.2, 11)
            if abs(x + 1.1) < .75 and y < -1.6:
                x += 2.2
            z0 = r.uniform(.5, 7.5) + v0 * F / fps * .5
            o = dr.copy(chunks[i % 5], (x, y, z0), (0, 0, 0), s)
            w = (r.uniform(-3, 3), r.uniform(-3, 3), r.uniform(-2, 2))
            for f in range(0, F + 3, 3):
                t = f / fps
                z = z0 - v0 * t
                land = max(0, z0 / v0)
                u = min(t, land)
                o.location = (x + .22 * u, y, max(z, gz(x, y) + .03))
                o.rotation_euler = tuple(q * u for q in w)
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("rotation_euler", frame=f)
        lady = gs._lady((2.55, 2.35, .02), -.45, 1.14, (.16, .075, .060))
        apron = st.surface("apron", (.46, .45, .41), (.70, .69, .64), (.85, .97), 4, .4)
        st.lathe("apron", [(.392, .06), (.318, .36), (.208, .73), (.146, .96), (.150, .96), (.214, .73), (.325, .36), (.398, .06)], apron, 34, lady).scale = (.86, 1.02, 1)
        for f in range(0, F + 3, 3):
            t = f / fps
            lady.rotation_euler = (-.10 + .02 * math.sin(t * 2), 0, -.45 + .08 * math.sin(t * .8))
            lady.keyframe_insert("rotation_euler", frame=f)
        # the soap kettle on its fire
        iron = st.surface("kettleiron", (.012, .012, .013), (.045, .045, .047), (.5, .75), 5, .5, metallic=.3)
        KX, KY = 1.55, 1.35
        st.lathe("kettle", [(0, .22), (.26, .25), (.42, .42), (.46, .62), (.42, .80), (.47, .84), (.45, .86), (.39, .80), (.42, .62), (.38, .45), (0, .30)], iron, 48).location = (KX, KY, 0)
        st.lathe("soap", [(0, .74), (.41, .74)], st.surface("soap", (.42, .37, .24), (.66, .60, .43), (.2, .4), 5, .5), 40).location = (KX, KY, 0)
        for i in range(3):
            a = TAU * i / 3 + .4
            st.tube("leg", [(KX + .28 * math.cos(a), KY + .28 * math.sin(a), .36), (KX + .33 * math.cos(a), KY + .33 * math.sin(a), .18), (KX + .36 * math.cos(a), KY + .36 * math.sin(a), 0)], .030, iron)
        logs = st.surface("firelog", (.030, .020, .014), (.110, .072, .046), (.85, .97), 5, .9, 14)
        for i in range(6):
            a = TAU * i / 6
            st.tube("log", [(KX + .50 * math.cos(a), KY + .50 * math.sin(a), .05), (KX + .26 * math.cos(a), KY + .26 * math.sin(a), .09), (KX + .06 * math.cos(a), KY + .06 * math.sin(a), .13)], .045, logs)
        dr.flame(ctx, (KX, KY - .12, .08), .20, 26, seed=2)
        dr.flame(ctx, (KX + .16, KY + .05, .08), .16, 12, seed=5)
        st.tube("paddle", [(KX + .05, KY + .05, .55), (KX + .38, KY + .38, 1.02), (KX + .72, KY + .74, 1.42)], .022, wood)
    for i, (x, y, a) in enumerate(((.35, 3.6, .8), (-.35, 4.5, 2.4), (.30, -.5, -.9), (4.1, 1.6, 1.4), (-2.3, 2.7, .2)) if taste else ((-.4, 3.2, .8), (.25, 4.4, 2.4), (3.9, .9, -1.2), (-2.4, 2.4, .2))):
        _hen(ctx, (x, y, gz(x, y)), a, 1.15, i, taste)
    st.tube("washline", [(4.6, 4.2, 2.1), (5.6, 5.2, 1.95), (6.6, 6.2, 2.1)], .010, wood)
    st.light("SUN", (-4.6, -4.0, 5.6), (0, 3, 0), 3.2, (1, .90, .74), .02)
    st.light("AREA", (4.4, -4.8, 4.8), (1, .8, 1), 260, (.66, .82, 1), 3).visible_glossy = False
    st.camera((-.5, -8.1, 2.2), (.20, 2, 2.75), ctx.move, ctx.amount, F, 29, (1.8, 1.6, 1.3), 7)
    st.grade((.78, .86, .95), 40, 170, .12, .45, 1.0, -.04)


def jelly_meadow(ctx):
    """The first expert's idea: nostoc, a jelly that swells up out of the grass after rain. It glistens in a wet meadow."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(7)
    sky._daysky((.13, .19, .27), (.60, .66, .70), .62, .95)

    def gz(x, y):
        return .10 * st.fbm(x, y, 1.7, 5, 6) * (1 - math.exp(-((x + 1.1) / 1.1) ** 2 - ((y + 2.5) / 1.2) ** 2)) + max(0, y - 12) * .05
    st.terrain("meadow", 80, 280, gz, st.surface("wetturf", (.028, .042, .014), (.090, .115, .040), (.75, .95), 1.4, .8, 14), (0, 26))
    grass = [dr.tuft("wetgrass%d" % i, st.surface("wetblade", (.040, .085, .020), (.130, .215, .060), (.18, .4), 3, .3), 40, .30 + .10 * i, .20, i) for i in range(3)]
    for i in range(1500):
        x, y = r.uniform(-9, 11), -2.6 + 22 * r.random() ** 1.5
        if (x + 1.1) ** 2 + (y + 2.5) ** 2 < .7 or ((x - 1.3) / 1.6) ** 2 + ((y - .9) / 1.8) ** 2 < r.uniform(.5, 1.0):
            continue
        dr.copy(grass[i % 3], (x, y, gz(x, y) - .02), (0, 0, r.uniform(0, 6)), r.uniform(.6, 1.4))
    # the jelly: folded, see-through, olive green
    m, n, b = st.material("nostoc")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 3.0, "Detail": 6, "Roughness": .6}).outputs[0]
    n.link(n.ramp(a, [(.35, (.045, .085, .016)), (.65, (.200, .235, .050))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Transmission Weight"].default_value, b.inputs["IOR"].default_value = .20, .22, 1.34
    b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Radius"].default_value, b.inputs["Subsurface Scale"].default_value = .4, (.5, 1, .2), .12
    b.inputs["Coat Weight"].default_value = .25
    n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": .3, "Distance": .06}).outputs[0], b.inputs["Normal"])
    kinds = []
    for q in range(4):
        v, f = [], []
        N, K = 72, 22
        for j in range(K + 1):
            e = math.pi / 2 * j / K
            for i in range(N):
                t = TAU * i / N
                fold = 1 + .24 * math.sin(t * 3 + q) * math.sin(e) + .16 * math.sin(t * 7 + q * 2 + 2.4 * math.sin(e * 3)) * math.sin(e) + .07 * math.sin(t * 13 + q) * math.sin(e)
                rad = math.sin(e) * fold
                v.append((rad * math.cos(t), rad * math.sin(t), (.42 + .10 * math.sin(t * 5 + e * 5 + q)) * math.cos(e) ** .7 if j < K else -.05))
        f = [(j * N + i, (j + 1) * N + i, (j + 1) * N + (i + 1) % N, j * N + (i + 1) % N) for j in range(K) for i in range(N)]
        o = st.mesh_obj("jelly%d" % q, v, f, m, True)
        kinds.append(dr.hide(o))
    spots = [(1.35, .75, .62), (2.35, 1.55, .46), (.55, 1.75, .42), (1.75, -.45, .34), (.45, .15, .26), (2.85, .35, .30), (2.95, 2.8, .5), (.2, 3.3, .4), (1.6, 2.9, .42), (-2.3, 1.0, .3), (-1.6, 3.2, .36), (4.3, 2.0, .4)]
    for i, (x, y, s) in enumerate(spots):
        o = dr.copy(kinds[i % 4], (x, y, gz(x, y) - .01), (0, 0, i * 1.3), s)
        for f in range(0, F + 4, 4):                       # swelling in the rain, wobbling a little
            t = f / fps
            u = s * (.72 + .30 * st.smooth(t / max(1, F / fps) + .05 * i % .3))
            o.scale = (u * (1 + .02 * math.sin(t * 4 + i)), u * (1 - .02 * math.sin(t * 4 + i)), u * (1 + .03 * math.sin(t * 5 + i)))
            o.keyframe_insert("scale", frame=f)
    # rain
    drop = _get("raindrop", lambda: st.surface("raindrop", (.55, .60, .66), (.75, .80, .86), (.05, .15)))
    o0 = dr.hide(st.box("rain", (.006, .006, .26), (0, 0, 0), drop, 0))
    for i in range(300):
        x, y, v0 = r.uniform(-6, 7), r.uniform(-5, 14), r.uniform(6.5, 8.5)
        o = dr.copy(o0, (x, y, 0), (0, -.06, 0), 1.0)
        H = 7.5
        ph = r.random() * H
        # each streak falls again and again; the jump back up happens above the picture
        t0 = 0.0
        while t0 < F / fps + 1.2:
            a_, b_ = t0, t0 + H / v0
            shift = ph / v0
            fa, fb = (a_ - shift) * fps, (b_ - shift) * fps
            o.location = (x, y, H)
            o.keyframe_insert("location", frame=fa)
            o.location = (x + .45, y, -.2)
            o.keyframe_insert("location", frame=fb - .5)
            t0 = b_
    st.light("AREA", (-4.0, -5.0, 5.2), (1, 1.0, 0), 520, (1, .92, .80), 3).visible_glossy = False
    st.light("AREA", (2.5, 7.5, 4.5), (1.5, .8, .2), 620, (.80, .92, 1), 2.4).visible_camera = False
    st.light("AREA", (4.8, -4.0, 5.0), (1.4, 1, .4), 300, (.72, .86, 1), 3).visible_glossy = False
    st.camera((-.5, -7.9, 2.1), (.20, 1.5, 1.85), ctx.move, ctx.amount, F, 30, (1.3, .6, .4), 6)
    st.grade((.62, .67, .70), 9, 40, .55, .45, 1.0, .06)


def meat_lab(ctx):
    """An 1870s laboratory: a brass microscope, specimen jars, and a big round picture of what the lens shows: striped muscle."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(19)
    st.world_color((.030, .024, .018), .6)
    wood, dark, brass = gs._wood("labwood", (.055, .026, .013), (.175, .092, .048)), gs._wood("labdark", (.028, .014, .008), (.090, .046, .025)), st.bronze("labbrass", .03, 5)
    st.box("floor", (16, 16, .1), (0, 2, -.05), gs._planks("labfloor", (.045, .026, .016), (.140, .086, .052), .3), 0)
    st.box("wall", (16, .2, 8), (0, 6.4, 4), st.surface("labwall", (.040, .070, .058), (.095, .150, .125), (.8, .95), 1.2, .3, 10), 0)
    st.box("wainscot", (16, .12, 1.8), (0, 6.28, .9), dark, .02)
    st.box("chairrail", (16, .18, .12), (0, 6.24, 1.85), wood, .02)
    X, Z = 1.55, 1.18
    st.box("benchtop", (5.6, 1.9, .12), (X, 1.7, Z - .06), wood, .02)
    for x in (X - 2.5, X + 2.5):
        for y in (.95, 2.45):
            st.lathe("leg", [(0, 0), (.09, 0), (.06, .15), (.08, .5), (.07, .9), (.10, 1.06), (0, 1.06)], dark, 20).location = (x, y, 0)
    st.box("apronboard", (5.2, .06, .22), (X, .92, Z - .24), dark, .01)
    # microscope
    e = st.empty("microscope", (X - .30, 1.25, Z))
    e.scale, e.rotation_euler = (1.75,) * 3, (0, 0, .45)
    st.box("foot", (.34, .44, .05), (0, .02, .025), dark, .02, parent=e)
    st.tube("pillar", [(0, .16, .04), (0, .17, .25), (0, .15, .44)], .028, brass, e)
    st.tube("limb", [(0, .15, .44), (0, .10, .60), (0, .0, .66)], .026, brass, e)
    st.box("stageplate", (.26, .24, .018), (0, .0, .30), brass, .006, parent=e)
    st.lathe("tube", [(.018, .34), (.026, .36), (.030, .44), (.042, .46), (.042, .86), (.034, .88), (.034, .98), (.044, 1.0), (.040, 1.02), (0, 1.02)], brass, 32, e)
    for s in (-1, 1):
        q = st.lathe("knob", [(0, -.02), (.038, -.02), (.042, 0), (.038, .02), (0, .02)], brass, 22, e)
        q.location, q.rotation_euler = (s * .055, .11, .58), (0, math.pi / 2, 0)
    q = st.lathe("mirror", [(0, 0), (.06, 0), (.065, .012), (0, .012)], st.surface("mirrorglass", (.6, .62, .64), (.8, .82, .84), (.01, .03), metallic=1), 28, e)
    q.location, q.rotation_euler = (0, .0, .15), (-.7, 0, 0)
    glass = dr.glass("slideglass", (.85, .95, .95), .8)
    st.box("slide", (.16, .05, .006), (0, 0, .314), glass, 0, parent=e)
    chunks = _chunks()
    dr.copy(chunks[0], (0, 0, .322), (0, 0, 0), .018, e)
    # jars of samples in glycerine, and one lump on a plate
    jar = dr.glass("labjar", (.88, .96, .94), .9)
    cork = st.surface("cork", (.17, .105, .055), (.38, .26, .155), (.8, .95), 14, .8)
    label = st.surface("jarlabel", (.56, .50, .37), (.78, .72, .57), (.8, .95), 4, .1)
    for i, (x, y, k) in enumerate(((X + .75, 1.25, 1.0), (X + 1.25, 1.55, 1.15), (X + 1.75, 1.2, .95), (X - 1.25, 1.75, 1.05), (X + 2.2, 1.75, 1.1))):
        j = st.empty("jar", (x, y, Z))
        j.scale = (k, k, k)
        st.lathe("jarwall", [(0, .004), (.150, .004), (.165, .03), (.165, .40), (.115, .47), (.115, .54), (.130, .55), (.105, .55), (.105, .47), (.152, .39), (.152, .04), (0, .03)], jar, 40, j)
        st.lathe("stopper", [(0, .60), (.10, .60), (.104, .57), (.094, .49), (0, .49)], cork, 24, j)
        for q in range(3):
            dr.copy(chunks[(i + q) % 5], (r.uniform(-.05, .05), r.uniform(-.05, .05), .08 + .10 * q), (r.uniform(0, 3), r.uniform(0, 3), 0), .080, j)
        v = [(.167 * math.sin(a), -.167 * math.cos(a), z) for z in (.13, .30) for a in [-.62 + 1.24 * u / 12 for u in range(13)]]
        st.mesh_obj("label", v, [(u, u + 1, 14 + u, 13 + u) for u in range(12)], label, True, j)
    st.lathe("plate", [(0, .01), (.22, .01), (.30, .045), (.31, .04), (.22, 0), (0, 0)], st.surface("china", (.52, .52, .50), (.76, .76, .74), (.08, .2), 3, .05), 44).location = (X - .72, 1.05, Z)
    dr.copy(chunks[1], (X - .72, 1.05, Z + .07), (.1, .1, .5), .13)
    # the eyepiece view, as a framed disc on the wall
    m, n, b = st.material("musclefibre")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    sx = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeMapping", {"Vector": co, "Rotation": (0, .5, 0)}).outputs[0]})
    wob = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.4, "Detail": 4}).outputs[0]
    fib = n.math("ADD", n.math("MULTIPLY", sx.outputs[2], 2.6), n.math("MULTIPLY", wob, .8))
    edge = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", fib), .5))
    stripe = n.math("SINE", n.math("ADD", n.math("MULTIPLY", sx.outputs[0], 62), n.math("MULTIPLY", n.math("FLOOR", fib), 2.3)))
    body = n.add("ShaderNodeMix", {0: n.add("ShaderNodeMapRange", {"Value": stripe, "From Min": -.4, "From Max": .4}).outputs[0], 6: (.30, .030, .034, 1), 7: (.72, .24, .20, 1)}, data_type="RGBA").outputs[2]
    gap = n.add("ShaderNodeMapRange", {"Value": edge, "From Min": .40, "From Max": .47}).outputs[0]
    col = n.add("ShaderNodeMix", {0: gap, 6: body, 7: (.80, .62, .50, 1)}, data_type="RGBA").outputs[2]
    cells = n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 5.0}).outputs[0]
    col = n.add("ShaderNodeMix", {0: n.math("LESS_THAN", cells, .11), 6: col, 7: (.16, .05, .16, 1)}, data_type="RGBA").outputs[2]
    n.link(col, b.inputs["Base Color"])
    n.link(col, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value, b.inputs["Roughness"].default_value = .30, .5
    CX, CZ, R = 1.75, 4.25, 1.42
    view = st.empty("view", (CX, 6.05, CZ))
    o = st.mesh_obj("disc", [(0, 0, 0)] + [(R * math.cos(TAU * i / 90), 0, R * math.sin(TAU * i / 90)) for i in range(90)], [(0, 1 + i, 1 + (i + 1) % 90) for i in range(90)], m, False, view)
    for f in range(0, F + 4, 4):                           # the slide being nudged along
        t = f / fps
        o.rotation_euler = (0, .10 * math.sin(t * .6), 0)
        o.keyframe_insert("rotation_euler", frame=f)
    q = st.lathe("ring", [(R - .02, -.05), (R + .12, -.05), (R + .15, 0), (R + .12, .06), (R - .02, .06), (R - .02, -.05)], brass, 80, view)
    q.rotation_euler = (math.pi / 2, 0, 0)
    lamp = st.light("SPOT", (CX, 3.4, 5.4), (CX, 6.0, CZ), 60, (1, .92, .82), .3, 1.0, .8)
    lamp.visible_glossy = False
    # the doctor, bent over the eyepiece
    M = sun._folk()
    white = st.surface("labshirt", (.022, .024, .032), (.070, .076, .095), (.8, .95), 3, .4, 26)
    g, h = sun._man((X + .15, 2.65, .10), .10, white, M["pants"], M["skin"], M["hat"], 1.14, ((1.05, .7), (1.05, .7)), M["beard"])
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o, do_unlink=True)
    dr.ball("hair", .132, M["beard"], (0, .030, 1.745), g, 1.02, 22)
    for s in (-1, 1):
        q = st.lathe("spectacle", [(.030, -.003), (.036, -.003), (.036, .003), (.030, .003), (.030, -.003)], brass, 22, g)
        q.location, q.rotation_euler = (s * .044, -.140, 1.725), (math.pi / 2, 0, 0)
    for f in range(0, F + 3, 3):
        t = f / fps
        g.rotation_euler = (.30 + .04 * math.sin(t * .8), 0, .28 + .03 * math.sin(t * .6))
        g.keyframe_insert("rotation_euler", frame=f)
    # shelves of bottles
    st.box("shelf", (2.7, .45, .07), (-2.7, 6.0, 3.4), wood, .01)
    st.box("shelf", (2.7, .45, .07), (-2.7, 6.0, 4.5), wood, .01)
    for i in range(16):
        x, z = -3.85 + (i % 8) * .33, 3.44 + 1.1 * (i // 8)
        c = ((.10, .30, .16), (.36, .16, .04), (.06, .14, .34), (.40, .36, .22))[(i * 5) % 4]
        k = .8 + .1 * (i % 3)
        st.lathe("bottle", [(0, 0), (.10 * k, 0), (.105 * k, .02), (.105 * k, .34 * k), (.04, .44 * k), (.04, .54 * k), (0, .54 * k)], st.surface("bottle%d" % (i % 4), tuple(q * .4 for q in c), c, (.05, .15), 3, .02), 24).location = (x, 5.98, z)
    # oil lamp
    lx, ly = X + 2.05, .95 + .1
    st.lathe("lampbase", [(0, 0), (.13, 0), (.14, .03), (.05, .08), (.045, .16), (.13, .22), (.14, .30), (.06, .36), (0, .36)], brass, 34).location = (lx, ly, Z)
    st.lathe("chimney", [(.055, .36), (.085, .46), (.055, .62), (.045, .80), (.050, .80), (.060, .62), (.090, .46), (.060, .36)], glass, 34).location = (lx, ly, Z)
    dr.ball("flame", .034, st.glow("oilflame", (1, .62, .22), 30), (lx, ly, Z + .46), None, 1.8, 16)
    q = st.light("POINT", (lx, ly - .02, Z + .55), (0, 0, 0), 60, (1, .66, .32), .10)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.8, -4.8, 5.2), (.8, 1.5, 1.4), 520, (1, .84, .62), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -1.6, 5.4), (1.6, 2, 1.4), 330, (.62, .80, 1), 2.6).visible_glossy = False
    st.light("AREA", (X, .2, 4.6), (X, 1.7, Z), 130, (1, .86, .66), 1.4).visible_glossy = False
    st.camera((-.5, -7.9, 2.4), (.25, 2, 2.65), ctx.move, ctx.amount, F, 30, (1.5, 1.4, 1.6), 6)
    st.grade(bloom=.45, threshold=1.05, exposure=.22)


def _vulture(ctx, path, k=1.0, seed=0, flap=.25):
    """A turkey vulture on wide, fingered wings. path(t) -> (x, y, z, heading, bank)."""
    B, L = ac._blob, ac._limb
    g = st.empty("vulture", path(0)[:3])
    g.scale = (k, k, k)
    feather, under, red, bone = _get("vfeather", lambda: hoax._fur("vfeather", (.012, .010, .009), (.060, .046, .038), .5)), _get("vflight", lambda: st.surface("vflight", (.060, .058, .056), (.170, .162, .155), (.55, .75), 5, .5, 26)), _get("vhead", lambda: st.surface("vhead", (.24, .030, .024), (.46, .085, .065), (.5, .7), 9, .8, 30)), _get("vbeak", lambda: st.surface("vbeak", (.48, .42, .32), (.74, .68, .54), (.3, .45)))
    v, f = [], []
    B(v, f, (0, .05, 0), (.125, .30, .115))
    B(v, f, (0, -.16, .02), (.105, .14, .10))
    hoax._skin("vbody", v, f, feather, g, .018, 5)
    h = st.empty("vneck", (0, -.27, .03), g)
    v, f = [], []
    L(v, f, [(0, .04, 0), (0, -.06, .02), (0, -.13, .035)], [.062, .040, .046])
    B(v, f, (0, -.16, .038), (.042, .056, .042))
    hoax._skin("vheadskin", v, f, red, h, .010, 4)
    st.tube("vbeak", [(0, -.20, .036), (0, -.25, .034), (0, -.275, .005)], .021, bone, h, lambda u: 1.1 - .7 * u)
    hoax._eyes(h, -.185, .055, .034, .009)
    q = st.empty("tail", (0, .32, 0), g)
    for i in range(7):
        a = (i - 3) * .11
        v = [(.02, 0, 0), (-.02, 0, 0), (-.045, .34, 0), (0, .38, 0), (.045, .34, 0)]
        o = st.mesh_obj("tailfeather", v, [(0, 1, 2, 3, 4)], under, False, q)
        o.rotation_euler, o.location = (0, 0, -a), (0, 0, .003 * i)
    W = []
    for s in (-1, 1):
        w = st.empty("wing", (s * .08, -.10, .04), g)
        o_ = st.empty("wrist", (s * .62, -.05, .02), w)
        v, f = [], []
        N = 12
        for j in range(N + 1):                             # the arm of the wing, dark, thick at the front edge
            u = j / N
            x = s * .66 * u
            c = .34 - .04 * u
            for t_ in range(9):
                p = t_ / 8
                v.append((x, -.10 * math.sin(math.pi * u * .5) * .6 - .08 + c * p, .035 * math.sin(math.pi * min(1, p * 1.6)) * (1 - p) + .012 * math.sin(u * 9 + p * 5)))
        f = [(j * 9 + t_, j * 9 + t_ + 1, (j + 1) * 9 + t_ + 1, (j + 1) * 9 + t_) for j in range(N) for t_ in range(8)]
        o = st.mesh_obj("arm", v, f, feather, True, w)
        o.modifiers.new("t", "SOLIDIFY").thickness = .022
        for i in range(11):                                # pale flight feathers under it
            x = s * (.06 + .056 * i)
            o = st.mesh_obj("second", [(x - .034, .12, 0), (x + .034, .12, 0), (x + .036, .40, -.01), (x, .43, -.012), (x - .036, .40, -.01)], [(0, 1, 2, 3, 4)], under, False, w)
            o.location.z = -.006 - .0015 * (i % 2)
        for i in range(8):                                 # the fingers
            a = .95 - i * .20
            LN = .74 - .035 * abs(i - 3)
            v, fc = [], []
            for j in range(9):
                u = j / 8
                y = -(LN * u) * math.sin(a - .3) + .05 * u * u
                x = s * LN * u * math.cos(a - .3)
                wd = .038 * (1 - .35 * u) * (1 if u < .95 else .4)
                nx, ny = math.sin(a - .3), math.cos(a - .3)
                z = .10 * u * u
                v += [(x - s * nx * wd, y - ny * wd, z), (x + s * nx * wd, y + ny * wd, z)]
            fc = [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(8)]
            o = st.mesh_obj("finger", v, fc, feather if i < 7 else under, True, o_)
            o.location = (0, .035 * i, -.004 * i)
        W.append((w, o_, s))
    for fr in range(0, ctx.frames + 2, 2):
        t = fr / ctx.fps
        x, y, z, yaw, bank = path(t)
        g.location, g.rotation_euler = (x, y, z), (.02 * math.sin(t + seed), bank, yaw)
        g.keyframe_insert("location", frame=fr)
        g.keyframe_insert("rotation_euler", frame=fr)
        beat = flap * math.sin(t * 3.1 + seed)
        for w, o_, s in W:
            w.rotation_euler, o_.rotation_euler = (0, -s * (.16 + beat), 0), (0, -s * (.10 + beat * .8), 0)
            w.keyframe_insert("rotation_euler", frame=fr)
            o_.keyframe_insert("rotation_euler", frame=fr)
        h.rotation_euler = (.30 + .10 * math.sin(t * .9 + seed), 0, .30 * math.sin(t * .7 + seed))
        h.keyframe_insert("rotation_euler", frame=fr)
    return g


def vulture_sky(ctx):
    """High over the hills: a flock of vultures wheeling, and scraps tumbling away beneath them. Milo watches from a crag."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(33)
    sky._daysky((.040, .160, .470), (.92, .80, .64), .95, .35)
    # wooded hills and a patchwork of little fields, far below
    m, n, b = st.material("farhills")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    vor = n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": .16})
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .8, "Detail": 10, "Roughness": .68}).outputs[0]
    field = n.ramp(n.add("ShaderNodeSeparateColor", {0: vor.outputs["Color"]}).outputs[0], [(.2, (.095, .135, .035)), (.45, (.185, .200, .070)), (.65, (.260, .205, .110)), (.85, (.065, .105, .032))])
    trees = n.ramp(a, [(.35, (.022, .036, .012)), (.65, (.085, .098, .034))])
    zz = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    n.link(n.add("ShaderNodeMix", {0: n.add("ShaderNodeMapRange", {"Value": n.math("ADD", zz, n.math("MULTIPLY", a, 3.0)), "From Min": -11.6, "From Max": -10.6}).outputs[0], 6: field, 7: trees}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .95
    n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": 1.0, "Distance": .9}).outputs[0], b.inputs["Normal"])
    st.terrain("country", 260, 380, lambda x, y: -14 + 6.5 * max(0, st.fbm(x, y, 26, 6, 8) + .12) + 1.2 * st.fbm(x, y, 5, 5, 2) + max(0, y - 90) * .05, m, (0, 118))
    rock = st.surface("crag", (.085, .075, .064), (.265, .240, .205), (.85, .97), 1.3, .9, 10)
    k = st.rock("crag", (2.5, 2.2, 1.6), rock, 5, 6, .26)
    k.location = (-1.5, -2.7, -1.45)
    for v in k.data.vertices:
        v.co.z = min(v.co.z, 1.45 + .03 * math.sin(v.co.x * 7) * math.cos(v.co.y * 6))
    for i in range(4):
        st.rock("shard", (.35, .3, .22), rock, i, 4, .35).location = (-2.6 + .5 * i, -1.3 + .2 * (i % 2), -.05)
    grass = dr.tuft("craggrass", st.surface("craggrass", (.085, .095, .030), (.230, .230, .090), (.7, .9), 3, .3), 40, .30, .16, 3)
    for x, y in ((-2.4, -2.0), (-1.9, -1.5), (-.25, -1.9), (-2.7, -2.9), (-.3, -3.0)):
        dr.copy(grass, (x, y, -.02), (0, 0, x * 9), .9)

    def ring(cx, cy, cz, R, ph, sp, dz=0.0):
        def p(t):
            q = ph + sp * t
            return cx + R * math.cos(q), cy + R * .75 * math.sin(q), cz + dz * math.sin(q * .8), q + (math.pi if sp > 0 else 0), -.32 if sp > 0 else .32
        return p
    birds = [ring(1.9, 4.0, 3.5, 1.6, 4.3, .30, .25), ring(2.0, 7.5, 5.2, 2.6, 2.2, .26, .3), ring(.9, 6.0, 1.75, 2.3, 5.5, .28, .2), ring(-1.0, 12, 5.8, 3.4, .8, .22, .3), ring(4.0, 13, 3.6, 3.4, 3.4, .22, .3)]
    birds += [ring(1.0 + r.uniform(-7, 7), 22 + r.uniform(0, 12), 5.5 + r.uniform(-3, 4), 4.0, r.uniform(0, 6), .16, .4) for _ in range(9)]
    for i, p in enumerate(birds):
        _vulture(ctx, p, 1.28 if i < 5 else 1.15, i * 1.7, .10 if i % 3 else .20)
    chunks = _chunks()
    for i in range(80):                                    # what they let go of
        src = birds[i % 5]
        t0 = r.uniform(-1.6, F / fps)
        x, y, z, _, _ = src(max(0, t0))
        s = r.uniform(.040, .085)
        o = dr.copy(chunks[i % 5], (x, y, z), (0, 0, 0), s)
        for f in range(0, F + 3, 3):
            u = f / fps - t0
            if u <= 0:
                o.scale = (0, 0, 0)
                o.location = (x, y, z)
            else:
                w = min(1, u / .12)
                o.scale = (s * w,) * 3
                o.location = (x + .30 * u + .12 * math.sin(i), y - .1 * u, z - .12 - .55 * u - .85 * u * u)
            o.rotation_euler = (u * 3 + i, u * 2.1, u * 1.4)
            for c in ("scale", "location", "rotation_euler"):
                o.keyframe_insert(c, frame=f)
    st.light("SUN", (-5.0, -3.8, 4.2), (0, 3, 1), 3.3, (1, .86, .66), .02)
    st.light("AREA", (4.4, -4.8, 4.0), (1, 1, 2.5), 330, (.68, .84, 1), 3).visible_glossy = False
    st.camera((-.5, -8.1, 2.0), (.20, 2, 2.75), ctx.move, ctx.amount, F, 29, (1.8, 3.6, 3.2), 8)
    st.grade((.82, .82, .84), 34, 220, .38, .45, 1.0, -.02)


def meat_jar(ctx):
    """A quiet university museum: under one small lamp, a glass bottle with a scrap of the meat and a faded label."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2004)
    st.world_color((.020, .024, .034), .5)
    wood, dark, brass = gs._wood("cabinetwood", (.055, .024, .012), (.170, .082, .042)), gs._wood("casedark", (.026, .012, .007), (.080, .040, .022)), st.bronze("labbrass", .03, 5)
    st.box("floor", (18, 18, .1), (0, 3, -.05), gs._planks("museumfloor", (.050, .028, .016), (.155, .092, .052), .26), 0)
    st.box("wall", (18, .2, 9), (0, 8.4, 4.5), st.surface("museumwall", (.030, .044, .070), (.070, .095, .140), (.85, .95), 1.0, .2, 8), 0)
    st.box("skirting", (18, .1, .35), (0, 8.28, .17), dark, .02)
    # tall cases at the back, with bones, shells and bottles behind glass
    pane = dr.glass("casepane", (.90, .97, 1), .5)
    bone = st.surface("bone", (.40, .34, .24), (.66, .60, .46), (.5, .7), 7, .5)
    for c, x in enumerate((-3.6, 0.0, 3.6)):
        st.box("caseback", (3.1, .06, 5.0), (x, 8.2, 2.9), dark, 0)
        for s in (-1, 1):
            st.box("caseside", (.14, .8, 5.2), (x + s * 1.55, 7.85, 2.75), wood, .02)
        st.box("casetop", (3.4, .95, .24), (x, 7.82, 5.45), wood, .04)
        st.box("casebase", (3.3, .9, .6), (x, 7.82, .30), wood, .03)
        for j in range(4):
            z = .65 + j * 1.18
            st.box("caseshelf", (3.0, .7, .05), (x, 7.85, z), wood, .01)
            for i in range(5):
                px, kind = x - 1.15 + i * .575, (i * 3 + j * 5 + c * 7) % 5
                if kind == 0:
                    dr.ball("skull", .17, bone, (px, 7.8, z + .19), None, .9, 20)
                    dr.ball("snout", .10, bone, (px, 7.62, z + .12), None, .8, 16)
                    for s in (-1, 1):
                        dr.ball("socket", .045, dark, (px + s * .07, 7.645, z + .21), None, 1, 12)
                elif kind == 1:
                    st.tube("horn", [(px + .20 * u * math.cos(u * 9), 7.8 + .20 * u * math.sin(u * 9), z + .06 + .34 * (1 - u)) for u in [q / 30 for q in range(1, 31)]], .055, bone, None, lambda u: .35 + .9 * u)
                elif kind == 2:
                    st.rock("mineral", (.17, .15, .19), st.surface("mineral%d" % (i % 2), *(((.10, .05, .18), (.30, .18, .46)) if i % 2 else ((.04, .14, .12), (.12, .36, .30))), (.1, .4), 3, .8), i + j, 2, .4).location = (px, 7.8, z + .16)
                else:
                    q = .8 + .15 * (kind == 4)
                    st.lathe("specimen", [(0, .03), (.12 * q, .03), (.125 * q, .05), (.125 * q, .50 * q), (.10, .56 * q), (0, .56 * q)], st.surface("spirit%d" % (kind % 2), *(((.20, .15, .05), (.42, .33, .13)) if kind % 2 else ((.10, .17, .14), (.24, .34, .28))), (.05, .12), 3, .02), 26).location = (px, 7.8, z)
        q = st.light("AREA", (x, 7.4, 5.2), (x, 7.8, 1.0), 46, (1, .84, .60), 1.6)
        q.visible_camera = q.visible_glossy = False
    # the pedestal and its glass dome
    X, Y = 1.45, 1.3
    st.box("plinthfoot", (1.75, 1.75, .18), (X, Y, .09), dark, .03)
    st.box("plinth", (1.45, 1.45, 1.25), (X, Y, .78), wood, .03)
    for s in (-1, 1):
        st.box("panelline", (.03, .03, .95), (X + s * .58, Y - .735, .78), brass, 0)
    for z in (.31, 1.25):
        st.box("panelline", (1.16, .03, .03), (X, Y - .735, z), brass, 0)
    st.box("plinthtop", (1.65, 1.65, .12), (X, Y, 1.46), dark, .04)
    velvet = st.surface("velvet", (.110, .008, .014), (.260, .026, .036), (.9, 1), 7, .4, 40)
    st.lathe("cushion", [(0, .13), (.38, .12), (.50, .07), (.50, .02), (.46, 0), (0, 0)], velvet, 60).location = (X, Y, 1.52)
    J = st.empty("lastjar", (X, Y, 1.645))
    glass = dr.glass("jarglass", (.90, .97, .94), .9)
    st.lathe("jarwall", [(0, .006), (.27, .006), (.30, .05), (.30, .86), (.20, 1.00), (.18, 1.04), (.18, 1.16), (.215, 1.18), (.215, 1.21), (.155, 1.21), (.155, 1.03), (.275, .84), (.275, .06), (0, .045)], glass, 70, J)
    liquor, n, b = st.material("oldalcohol")
    b.inputs["Base Color"].default_value = (.86, .66, .30, 1)
    b.inputs["Transmission Weight"].default_value, b.inputs["Roughness"].default_value, b.inputs["IOR"].default_value = 1, .0, 1.1
    st.lathe("alcohol", [(0, .055), (.268, .065), (.268, .72), (0, .72)], liquor, 60, J)
    st.lathe("jarcork", [(0, 1.31), (.15, 1.31), (.165, 1.27), (.148, 1.08), (0, 1.08)], st.surface("cork", (.17, .105, .055), (.38, .26, .155), (.8, .95), 14, .8), 30, J)
    old = st.rock("lastpiece", (.150, .120, .085), st.surface("oldmeat", (.150, .085, .055), (.380, .245, .165), (.5, .75), 9, .9, 22), 9, 5, .34, J)
    for f in range(0, F + 3, 3):                           # it hangs in the alcohol and slowly turns
        t = f / fps
        old.location, old.rotation_euler = (.02 * math.sin(t * .7), 0, .33 + .025 * math.sin(t * .9)), (.3 + .1 * math.sin(t * .5), .2, .35 * t)
        old.keyframe_insert("location", frame=f)
        old.keyframe_insert("rotation_euler", frame=f)
    label = st.surface("oldlabel", (.46, .37, .22), (.70, .60, .41), (.85, .97), 5, .2)
    R = .304
    v = [(R * math.sin(a), -R * math.cos(a), z) for z in (.50, .72) for a in [-.80 + 1.6 * u / 20 for u in range(21)]]
    st.mesh_obj("label", v, [(u, u + 1, 22 + u, 21 + u) for u in range(20)], label, True, J)
    wow._text("Olympia Springs", .062, st.surface("oldink", (.035, .022, .012), (.080, .050, .030), (.8, .95)), (0, -R - .004, .585), parent=J, extrude=.001)
    J.rotation_euler = (0, 0, -.18)
    dome = dr.glass("domeglass", (.94, .98, 1), .35)
    st.lathe("dome", [(.62, 0), (.62, 1.25), (.58, 1.52), (.44, 1.75), (.22, 1.87), (0, 1.90)], dome, 80).location = (X, Y, 1.53)
    dr.ball("domeknob", .06, brass, (X, Y, 3.47), None, 1, 20)
    st.lathe("domering", [(.60, 0), (.67, 0), (.67, .05), (.60, .05), (.60, 0)], brass, 70).location = (X, Y, 1.52)
    st.box("plaque", (.74, .03, .26), (X, Y - .75, .98), brass, .01)
    wow._text("1876", .17, dark, (X, Y - .775, .98), extrude=.004)
    # velvet rope
    for x in (X - 1.75, X + 1.75):
        st.lathe("stand", [(0, 0), (.20, 0), (.20, .03), (.05, .07), (.028, .12), (.028, .95), (.05, .97), (.05, 1.02), (0, 1.05)], brass, 28).location = (x, Y - 1.05 if x > X else Y - .4, 0)
    st.tube("velvetrope", [(X - 1.75 + 3.5 * u, Y - .4 - .65 * u, .92 - 1.0 * u * (1 - u)) for u in [i / 20 for i in range(21)]], .035, velvet)
    st.motes(70, ((-1, 4), (-.5, 4), (.8, 5)), .006, st.glow("museumdust", (1, .86, .62), 2.5), F, (.03, 0, -.04), 5)
    st.light("SPOT", (X - .6, Y - 1.4, 6.6), (X, Y, 2.0), 1150, (1, .86, .62), .12, .42, .8)
    st.light("AREA", (X + 1.6, Y + 1.8, 3.0), (X, Y, 2.1), 90, (.70, .86, 1), .8).visible_glossy = False
    st.light("AREA", (-3.8, -4.8, 4.8), (.4, .5, 1.2), 300, (1, .82, .60), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -2.4, 6.0), (1.8, 2, 1.4), 260, (.55, .70, 1), 3).visible_glossy = False
    st.camera((-.45, -7.4, 2.4), (.30, 1.5, 2.45), ctx.move, ctx.amount, F, 31, (1.4, .9, 2.1), 5)
    st.grade(bloom=.46, threshold=1.05, exposure=.24)


ALL = (farm_shower, jelly_meadow, meat_lab, vulture_sky, meat_jar)
DAY = ((1, .88, .70), (.66, .82, 1), .95)
ROOM = ((1, .82, .60), (.60, .76, 1), .9)
SETS = {
    "farm_shower": dict(hero=(1.8, 2, 1.6), at=(-1.10, -2.5, None), scale=.80, yaw=28, look=(1.8, 2, 3.4), outfit="none", act="amazed", cam=((-.5, -8.1, 2.2), (.20, 2, 2.75), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=DAY),
    "jelly_meadow": dict(hero=(1.4, 1, .8), at=(-1.10, -2.5, None), scale=.80, yaw=30, look=(1.5, .6, .6), outfit="none", act="lean_in", cam=((-.5, -7.9, 2.1), (.20, 1.5, 1.85), 30), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=DAY),
    "meat_lab": dict(hero=(1.6, 2, 2.6), at=(-1.10, -2.2, 0), scale=.80, yaw=30, look=(1.6, 1.6, 2.6), outfit="none", act="point", cam=((-.5, -7.9, 2.4), (.25, 2, 2.65), 30), calm=.35, front=dict(at=(-.85, -2.9, 0), yaw=0), light=ROOM),
    "vulture_sky": dict(hero=(1.8, 4, 3.4), at=(-1.10, -2.5, 0), scale=.80, yaw=28, look=(1.8, 4, 4.6), outfit="none", act="amazed", cam=((-.5, -8.1, 2.0), (.20, 2, 2.75), 29), calm=.35, front=dict(at=(-.95, -2.9, 0), yaw=0), light=DAY),
    "meat_jar": dict(hero=(1.4, 1.2, 2.2), at=(-1.10, -2.0, 0), scale=.80, yaw=30, look=(1.4, 1.2, 2.6), outfit="none", act="lean_in", cam=((-.45, -7.4, 2.4), (.30, 1.5, 2.45), 31), calm=.35, front=dict(at=(-.85, -2.7, 0), yaw=0), light=ROOM),
}
