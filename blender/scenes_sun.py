"""The solar storm of 1859: gold camp under the aurora, Carrington's sun, the storm itself, a telegraph office, a town at midnight, a city today."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import studio as st

TAU = math.tau
RED = ((1, .10, .10), (1, .20, .24), (.55, .10, .42))
GREEN = ((.20, 1, .42), (.16, .85, .62), (.62, .14, .50))


def aurora(ctx, palette=GREEN, y=46, base=7, height=24, n=3, power=1.0, seed=1, half=52):
    """Hanging curtains of light: folded ribbons, sharp at the foot, streaked, fading upward, always moving."""
    r = random.Random(seed)
    for i in range(n):
        m, nd, _ = st.material("aurora")
        g = nd.add("ShaderNodeTexCoord").outputs["Generated"]
        sep = nd.add("ShaderNodeSeparateXYZ", {0: g})
        x, z = sep.outputs[0], sep.outputs[2]
        shift = nd.add("ShaderNodeCombineXYZ", {0: nd.math("MULTIPLY", x, 46 + 9 * i), 1: 0.0, 2: nd.math("MULTIPLY", z, .8)})
        fine = nd.add("ShaderNodeTexNoise", {"Vector": shift.outputs[0], "W": 0.0, "Scale": 1.0, "Detail": 5, "Roughness": .7}, noise_dimensions="4D")
        wide = nd.add("ShaderNodeTexNoise", {"Vector": nd.add("ShaderNodeCombineXYZ", {0: nd.math("MULTIPLY", x, 5.0), 1: 3.0 * i, 2: 0.0}).outputs[0], "W": 0.0, "Scale": 1.0, "Detail": 2}, noise_dimensions="4D")
        for f in (0, ctx.frames):
            fine.inputs["W"].default_value, wide.inputs["W"].default_value = i * 5 + .55 * f / ctx.fps, i * 3 + .30 * f / ctx.fps
            fine.inputs["W"].keyframe_insert("default_value", frame=f)
            wide.inputs["W"].keyframe_insert("default_value", frame=f)
        foot = nd.add("ShaderNodeMapRange", {"Value": z, "From Min": .0, "From Max": .10}, interpolation_type="SMOOTHSTEP").outputs[0]
        fade = nd.math("POWER", nd.math("SUBTRACT", 1.0, z), 1.9)
        streak = nd.math("POWER", nd.add("ShaderNodeMapRange", {"Value": fine.outputs[0], "From Min": .30, "From Max": .72}).outputs[0], 1.4)
        patch = nd.add("ShaderNodeMapRange", {"Value": wide.outputs[0], "From Min": .36, "From Max": .62}).outputs[0]
        ends = nd.math("MULTIPLY", nd.math("MULTIPLY", x, nd.math("SUBTRACT", 1.0, x)), 4.0)
        s = nd.math("MULTIPLY", nd.math("MULTIPLY", nd.math("MULTIPLY", foot, fade), nd.math("ADD", nd.math("MULTIPLY", streak, .85), .15)), nd.math("MULTIPLY", patch, ends))
        col = nd.ramp(z, [(0, palette[0]), (.35, palette[1]), (.85, palette[2])])
        e = nd.add("ShaderNodeEmission", {"Color": col, "Strength": nd.math("MULTIPLY", s, power * (3.0 - .5 * i))})
        nd.link(nd.add("ShaderNodeAddShader", {0: e.outputs[0], 1: nd.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
        v, f, k = [], [], 90
        a, b, c = r.uniform(0, 6), r.uniform(0, 6), r.uniform(0, 6)
        for q in range(k + 1):
            u = q / k
            px = (u - .5) * 2 * half + 3.2 * math.sin(u * 15 + a)
            py = y + i * 8 + 5 * math.sin(u * 7 + b) + 2.6 * math.sin(u * 19 + c)
            pz = base + i * 3.4 + 2.2 * math.sin(u * 5 + c)
            v += [(px, py, pz), (px + 1.5, py + 2, pz + height)]
            if q < k:
                f.append((2 * q, 2 * q + 2, 2 * q + 3, 2 * q + 1))
        o = st.mesh_obj("aurora", v, f, m)
        o.visible_shadow = o.visible_diffuse = False
        st.key(o, "location", 0, (-1.0, 0, 0))
        st.key(o, "location", ctx.frames, (1.0, 0, 0))


def _pine(seed, leaf, bark):
    r = random.Random(seed)
    root = []
    h = 5.2
    root.append(st.tube("trunk", [(0, 0, -.2), (0, 0, h * .5), (0, 0, h)], .11, bark, None, lambda u: 1.2 - u))
    v, f = [], []
    for lv in range(13):
        z, rad = .7 + lv * .36, 1.45 * (1 - lv / 13.5) ** .9
        n = 15 - lv // 2
        for a in range(n):
            t = TAU * a / n + lv * .7 + r.uniform(-.12, .12)
            R, c, s, w = rad * r.uniform(.75, 1.1), math.cos(t), math.sin(t), .20 + .10 * rad
            k = len(v)
            v += [(0, 0, z + .20), (R * .55 * c - w * s, R * .55 * s + w * c, z - .02), (R * c, R * s, z - .26 * rad - .08), (R * .55 * c + w * s, R * .55 * s - w * c, z - .02)]
            f += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    root.append(st.mesh_obj("needles", v, f, leaf, False))
    for o in root:
        dr.hide(o)
    return root


def _plant(kind, loc, s, rot):
    for o in kind:
        dr.copy(o, loc, (0, 0, rot), s)


def _man(loc, yaw, coat, trousers, skin, hat, k=1.0, arms=((.5, .9), (.5, .9)), beard=None):
    """A figure of 1859 in coat and broad hat. arms: (swing forward, bend) for left and right."""
    root = st.empty("man", loc)
    root.rotation_euler, root.scale = (0, 0, yaw), (k, k, k)
    for s in (-1, 1):
        st.tube("leg", [(s * .10, 0, .92), (s * .11, -.01, .48), (s * .11, 0, .06)], .085, trousers, root, lambda u: 1.15 - .3 * u)
        o = dr.ball("boot", .085, hat, (s * .11, -.05, .06), root, .75, 14)
        o.scale = (.85, 1.8, 1)
    st.lathe("coat", [(0, 1.52), (.12, 1.50), (.21, 1.42), (.225, 1.20), (.20, 1.0), (.235, .74), (.245, .70), (0, .72)], coat, 28, root).scale = (1.12, .82, 1)
    st.tube("neck", [(0, 0, 1.46), (0, -.01, 1.54), (0, -.01, 1.62)], .06, skin, root)
    dr.ball("head", .125, skin, (0, -.02, 1.71), root, 1.18, 22)
    dr.ball("nose", .022, skin, (0, -.145, 1.70), root, 1.2, 10)
    if beard:
        dr.ball("beard", .098, beard, (0, -.055, 1.625), root, 1.05, 18)
    st.lathe("hat", [(0, .17), (.10, .165), (.125, .12), (.135, .02), (.25, .0), (.255, -.012), (0, -.012)], hat, 30, root).location = (0, -.015, 1.79)
    hands = []
    for s, (fwd, bend) in zip((-1, 1), arms):
        a = st.empty("shoulder", (s * .235, 0, 1.40), root)
        a.rotation_euler = (-fwd, -s * .10, 0)
        st.tube("sleeve", [(0, 0, .03), (0, 0, -.14), (0, 0, -.31)], .068, coat, a, lambda u: 1.1 - .2 * u)
        e = st.empty("elbow", (0, 0, -.31), a)
        e.rotation_euler = (-bend, 0, s * -.25)
        st.tube("fore", [(0, 0, .02), (0, 0, -.13), (0, 0, -.27)], .056, coat, e, lambda u: 1.1 - .25 * u)
        dr.ball("hand", .048, skin, (0, 0, -.31), e, 1.2, 14)
        hands.append(e)
    return root, hands


def _folk():
    return dict(coat=[st.surface("coat%d" % i, a, b, (.8, .95), 3, .5, 24) for i, (a, b) in enumerate((((.050, .040, .035), (.130, .105, .085)), ((.040, .050, .070), (.095, .120, .160)), ((.120, .035, .022), (.260, .085, .055))))],
                pants=st.surface("pants", (.045, .050, .060), (.120, .125, .140), (.8, .95), 4, .5, 26), skin=st.surface("skin", (.36, .19, .12), (.58, .35, .24), (.5, .7), 5, .1),
                hat=st.surface("felt", (.028, .020, .014), (.085, .062, .042), (.75, .9), 5, .4), beard=st.surface("beard", (.05, .03, .018), (.16, .095, .055), (.7, .9), 18, .9))


def _hills(mat, y=34, h=9, seed=3, w=130, snow=None):
    def z(x, yy):
        u = max(0, (yy - y) / 22)
        ridge = abs(st.fbm(x, yy, 15, 6, seed))
        return -1.5 + h * st.smooth(min(1, u)) * (.45 + 1.5 * ridge) * (1 - .35 * math.exp(-(x / 16) ** 2))
    return st.terrain("mountains", w, 170, z, mat, (0, y + w * .30))


def _rockwall(name="mountain"):
    """Dark mountain rock with snow lying on whatever faces up."""
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    up = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]
    z = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    nz = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .55, "Detail": 9, "Roughness": .65}).outputs[0]
    snow = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", n.math("ADD", n.math("MULTIPLY", up, .9), n.math("MULTIPLY", z, .055)), nz), "From Min": 1.38, "From Max": 1.62}).outputs[0]
    rock = n.ramp(nz, [(.35, (.018, .020, .026)), (.65, (.075, .076, .085))])
    n.link(n.add("ShaderNodeMix", {0: snow, 6: rock, 7: (.62, .68, .78, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .85
    n.link(n.add("ShaderNodeBump", {"Height": nz, "Strength": .7, "Distance": .5}).outputs[0], b.inputs["Normal"])
    return m


def aurora_camp(ctx):
    """Gold miners' camp in the Rockies, after midnight: tents, breakfast in the pan, and a blazing sky. sky=red/green."""
    red, F, r = ctx.p.get("sky", "red") == "red", ctx.frames, random.Random(5)
    earth = st.surface("campground", (.030, .026, .018), (.115, .092, .060), (.85, .97), .9, .9, 13)
    st.terrain("ground", 74, 230, lambda x, y: .07 * st.fbm(x, y, 2.2, 5, 1) + max(0, math.hypot(x, y - 2) - 11) * .07, earth, (0, 16))
    _hills(_rockwall())
    leaf, bark = st.surface("needles", (.006, .020, .012), (.026, .062, .034), (.8, .95), 2, .6, 9), st.surface("bark", (.030, .018, .010), (.10, .062, .036), (.85, .97), 4, .9, 18)
    kinds = [_pine(i, leaf, bark) for i in range(3)]
    for i in range(62):
        side = 1 if i % 2 else -1
        x, y = side * r.uniform(5.2, 21), r.uniform(7, 30)
        if abs(x) < 6.5 and y < 12:
            continue
        _plant(kinds[i % 3], (x, y, max(0, math.hypot(x, y - 2) - 11) * .07 - .1), r.uniform(.8, 1.6), r.uniform(0, 6))
    # tents with a lamp inside
    canvas = st.surface("canvas", (.32, .27, .19), (.60, .53, .40), (.85, .95), 1.6, .4, 24)
    pole = st.surface("pole", (.08, .048, .026), (.21, .135, .075), (.7, .9), 3, .7, 18)
    for x, y, a, s in ((3.05, 3.6, -.35, 1.0), (-3.6, 5.6, .45, 1.0), (.3, 9.0, .1, .95)):
        t = st.empty("tent", (x, y, 0))
        t.rotation_euler, t.scale = (0, 0, a), (s, s, s)
        n = 10
        for sd in (-1, 1):
            v = [(sd * 1.35 * u, w * 3.0, 2.15 * (1 - u) + .05 - .13 * math.sin(math.pi * u) - .05 * math.sin(math.pi * w)) for w in [q / n for q in range(n + 1)] for u in [p / n for p in range(n + 1)]]
            o = st.mesh_obj("canvas", v, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)], canvas, True, t)
            o.modifiers.new("t", "SOLIDIFY").thickness = .02
            st.mesh_obj("flap", [(0, .02, 2.1), (sd * 1.3, .02, .05), (sd * .72, -.12, .04), (sd * .12, -.02, 1.75)], [(0, 1, 2, 3)], canvas, False, t)
        st.mesh_obj("back", [(0, 2.98, 2.15), (-1.35, 2.98, .05), (1.35, 2.98, .05)], [(0, 1, 2)], canvas, False, t)
        st.tube("pole", [(0, 0, 0), (0, 0, 1.2), (0, 0, 2.35)], .035, pole, t)
        for sd in (-1, 1):
            st.tube("rope", [(0, 0, 2.2), (sd * .9, -.5, 1.1), (sd * 1.8, -1.0, .03)], .010, pole, t)
        st.light("POINT", Vector((x, y, 0)) + Vector((-math.sin(a) * 1.3, math.cos(a) * 1.3, .75)) * s, (0, 0, 0), 26, (1, .56, .22), .2)
    # breakfast
    fx, fy = .78, .05
    stone = st.surface("firestone", (.05, .048, .046), (.19, .18, .17), (.8, .95), 3, .8, 12)
    for i in range(11):
        a = TAU * i / 11
        st.rock("stone", (.13, .12, .10), stone, i, 3, .3).location = (fx + .48 * math.cos(a), fy + .44 * math.sin(a), .07)
    for i in range(5):
        a = i * 1.3
        st.tube("log", [(fx + .36 * math.cos(a), fy + .34 * math.sin(a), .06), (fx, fy, .14), (fx - .10 * math.cos(a), fy - .10 * math.sin(a), .22)], .045, bark)
    for i, (dx, dy, s) in enumerate(((0, 0, .36), (.14, .06, .26), (-.14, .03, .27))):
        dr.flame(ctx, (fx + dx, fy + dy, .13), s, 130 if not i else 0, None, i, not i)
    dr.embers(ctx, (fx, fy, .7), 42, 3)
    iron = st.surface("iron", (.012, .012, .014), (.050, .050, .055), (.35, .6), 6, .3, metallic=.5)
    for i in range(3):
        a = TAU * i / 3 + .5
        st.tube("tripod", [(fx + .62 * math.cos(a), fy + .60 * math.sin(a), 0), (fx + .30 * math.cos(a), fy + .3 * math.sin(a), 1.0), (fx, fy, 1.95)], .026, pole)
    st.tube("chain", [(fx, fy, 1.92), (fx, fy, 1.4), (fx, fy, 1.05)], .012, iron)
    for a in range(3):
        st.tube("hang", [(fx, fy, 1.06), (fx + .17 * math.cos(a * TAU / 3), fy + .17 * math.sin(a * TAU / 3), .92), (fx + .33 * math.cos(a * TAU / 3), fy + .33 * math.sin(a * TAU / 3), .80)], .008, iron)
    pan = st.lathe("pan", [(0, 0), (.32, 0), (.40, .09), (.385, .09), (.31, .02), (0, .02)], iron, 40)
    pan.location, pan.rotation_euler = (fx, fy, .76), (math.radians(16), 0, 0)
    white, yolk = st.surface("eggwhite", (.74, .70, .60), (.92, .90, .82), (.2, .35), 5, .2), st.surface("yolk", (.80, .32, .02), (1, .52, .05), (.12, .2), 5, 0)
    for i, (dx, dy) in enumerate(((-.13, -.02), (.12, .09), (.09, -.15))):
        w = st.rock("egg", (.115, .10, .014), white, i, 3, .22, pan)
        w.location = (dx, dy, .034)
        dr.ball("yolk", .042, yolk, (dx, dy, .052), pan, .62, 16)
    pot = st.lathe("coffeepot", [(0, 0), (.15, 0), (.16, .03), (.115, .30), (.10, .33), (.05, .37), (0, .385)], st.surface("enamel", (.025, .060, .13), (.055, .12, .24), (.15, .3), 4, .1), 30)
    pot.location = (fx - .62, fy - .30, .02)
    st.tube("spout", [(fx - .75, fy - .32, .14), (fx - .84, fy - .33, .24), (fx - .88, fy - .34, .33)], .025, iron)
    M = _folk()
    m, hands = _man((1.98, .30, .0), 1.10, M["coat"][2], M["pants"], M["skin"], M["hat"], 1.12, ((.75, .75), (1.0, .7)), M["beard"])
    st.tube("fork", [(0, 0, -.28), (0, -.02, -.60), (0, -.03, -.92)], .010, iron, hands[0])
    m2, _ = _man((-.15, 3.4, .0), .25, M["coat"][1], M["pants"], M["skin"], M["hat"], 1.08, ((2.45, 1.0), (.2, .3)), M["beard"])
    for mm, ph in ((m, 0), (m2, 2)):
        dr.swing(mm, ctx, .045, 1.3, ph, 0)
    # tools of the trade
    st.tube("shaft", [(1.35, -.95, .06), (1.75, -.85, .10), (2.15, -.72, .06)], .026, pole)
    st.lathe("goldpan", [(0, 0), (.20, 0), (.34, .11), (.33, .115), (.19, .015), (0, .015)], iron, 36).location = (1.30, -1.25, .05)
    for i in range(24):
        dr.tuft("grass", st.surface("drygrass", (.05, .045, .018), (.17, .14, .06), (.8, .95)) if not i else bpy.data.materials["drygrass"], 18, .24, .16, i)
        o = bpy.context.scene.collection.objects[-1]
        dr.copy(o, (r.choice((-1, 1)) * r.uniform(1.9, 5), r.uniform(-3.6, 5), .02), (0, 0, r.random() * 6), 1)
    st.world_stars(2.0, (.030, .010, .016) if red else (.008, .022, .026))
    aurora(ctx, RED if red else GREEN, 60, 9, 30, 3, .72, 4, 62)
    c = (1, .30, .28) if red else (.30, 1, .58)
    st.light("SUN", (-3, 6, 9), (0, 0, 0), 1.15, c, .35)
    st.light("AREA", (-4.5, -5.5, 5), (0, 0, .6), 210, (1, .52, .46) if red else (.48, .95, .85), 3.4).visible_glossy = False
    st.camera((-.5, -8.4, 2.1), (.15, 1, 2.35), ctx.move, ctx.amount, F, 30, (fx, fy, .9), 5)
    st.grade((.10, .030, .034) if red else (.018, .055, .055), 16, 90, .42, .5, 1.0, .35)


def _panel(name, dark, light):
    return st.surface(name, dark, light, (.42, .68), 1.5, .35, 15)


def observatory(ctx):
    """Richard Carrington's private observatory: the Sun thrown onto a board by a brass telescope, dark spots, and two sudden points of white."""
    F, fps = ctx.frames, ctx.fps
    st.world_color((.030, .026, .022), 1)
    wood, dark, brass = _panel("wallboards", (.095, .046, .020), (.26, .140, .064)), _panel("darkwood", (.040, .018, .008), (.115, .055, .026)), st.bronze("telescope", .04, 5)
    st.box("floor", (16, 14, .1), (0, 0, -.05), _panel("floorboards", (.070, .036, .017), (.20, .110, .054)), 0)
    for i in range(24):
        st.box("gap", (.018, 14, .012), (-6 + i * .52, 0, .004), dark, 0)
    R = 5.2                                                # round wall and ribbed dome
    for i in range(27):
        a = math.radians(-12 + i * 7.55)
        st.box("board", (.70, .10, 3.4), (R * math.cos(a), R * math.sin(a) - .6, 1.7), wood, .012, (0, 0, a + math.pi / 2))
    st.tube("ring", [(R * math.cos(math.radians(a)) * .99, R * math.sin(math.radians(a)) * .99 - .6, 3.42) for a in range(-20, 201, 10)], .11, dark)
    v, f, nu, nw = [], [], 60, 14
    for j in range(nw + 1):
        e = math.pi / 2 * j / nw * .97
        for i in range(nu + 1):
            a = math.pi * 1.1 * i / nu - .16
            v.append((R * math.cos(a) * math.cos(e), R * math.sin(a) * math.cos(e) - .6, 3.4 + 4.4 * math.sin(e)))
    f = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nw) for i in range(nu) if not (32 <= i <= 37)]
    st.mesh_obj("dome", v, f, st.surface("domeskin", (.10, .085, .065), (.24, .205, .160), (.6, .85), 1.5, .3, 10))
    for i in range(0, 61, 5):
        a = math.pi * 1.1 * i / 60 - .16
        st.tube("rib", [(R * .985 * math.cos(a) * math.cos(e), R * .985 * math.sin(a) * math.cos(e) - .6, 3.4 + 4.33 * math.sin(e)) for e in (0, .3, .6, .9, 1.2, 1.5)], .05, dark)
    sky = st.box("sky", (4, .1, 7), (-.95, 6.4, 7.0), st.glow("daylight", (.50, .74, 1), 2.6), 0)
    sky.visible_shadow = False
    # telescope: on a stone pier, aimed up through the slit, eyepiece toward the board
    a0, a1 = Vector((-.10, 3.0, 5.35)), Vector((.98, .95, 3.42))
    d = (a1 - a0).normalized()
    tel = st.empty("tel", a0)
    tel.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    L = (a1 - a0).length
    st.lathe("tube", [(0, 0), (.27, 0), (.27, .30), (.21, .33), (.21, L * .72), (.17, L * .74), (.17, L * .86), (.10, L * .88), (.10, L * .97), (.075, L), (0, L)], brass, 44, tel)
    for q in (.36, .55, .70):
        st.lathe("band", [(.205, L * q - .04), (.235, L * q - .03), (.235, L * q + .03), (.205, L * q + .04)], dark, 40, tel)
    st.lathe("finder", [(0, L * .45), (.05, L * .45), (.05, L * .92), (0, L * .92)], brass, 20, tel).location = (.0, -.30, 0)
    mid = a0.lerp(a1, .52)
    st.lathe("pier", [(0, 0), (.55, 0), (.55, .16), (.40, .22), (.31, 1.0), (.27, mid.z - .75), (.36, mid.z - .70), (.36, mid.z - .58), (0, mid.z - .58)], st.surface("pier", (.24, .22, .19), (.48, .45, .39), (.7, .9), 2, .35, 12), 40).location = (mid.x - .1, mid.y + .45, 0)
    st.tube("mount", [(mid.x - .1, mid.y + .45, mid.z - .65), (mid.x - .12, mid.y + .30, mid.z - .25), (mid.x, mid.y, mid.z - .10)], .12, brass)
    st.lathe("wheel", [(.29, -.02), (.33, -.02), (.33, .02), (.29, .02), (.29, -.02)], brass, 40).location = (mid.x - .38, mid.y + .12, mid.z - .40)
    w = bpy.context.scene.collection.objects[-1]
    w.rotation_euler = (0, math.pi / 2, 0)
    # the board with the Sun's image, on an easel
    C = Vector((1.02, .35, 2.28))
    tilt = math.radians(-9)
    e = st.empty("board", C)
    e.rotation_euler = (tilt, 0, math.radians(-7))
    st.box("card", (2.30, .06, 2.30), (0, .05, 0), st.surface("card", (.10, .092, .080), (.18, .168, .148), (.8, .95), 3, .1), .02, parent=e)
    for x, z, sx, sz in ((0, 1.2, 2.56, .13), (0, -1.2, 2.56, .13), (1.2, 0, .13, 2.5), (-1.2, 0, .13, 2.5)):
        st.box("frame", (sx, .12, sz), (x, .03, z), dark, .015, parent=e)
    for s in (-1, 1):
        st.tube("easel", [(C.x + s * .30, C.y + .18, 3.5), (C.x + s * .62, C.y + .10, 1.6), (C.x + s * .85, C.y - .05, 0)], .045, dark)
    st.tube("easel", [(C.x, C.y + .20, 3.4), (C.x, C.y + .8, 1.6), (C.x, C.y + 1.3, 0)], .045, dark)
    m, n, _ = st.material("sunimage")
    g = n.add("ShaderNodeTexCoord").outputs["Object"]
    rr = n.add("ShaderNodeVectorMath", {0: g}, operation="LENGTH").outputs["Value"]
    limb = n.math("POWER", n.math("SUBTRACT", 1.0, n.math("MULTIPLY", n.math("MULTIPLY", rr, rr), .80)), .55)
    grain = n.add("ShaderNodeTexNoise", {"Vector": g, "Scale": 16, "Detail": 6}).outputs[0]
    col = n.ramp(n.math("MULTIPLY", limb, n.math("ADD", n.math("MULTIPLY", grain, .30), .85)), [(.2, (.70, .20, .03)), (.95, (1, .60, .20))])
    n.link(n.add("ShaderNodeEmission", {"Color": col, "Strength": .62}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    disc = st.mesh_obj("sun", [(0, 0, 0)] + [(1.02 * math.cos(TAU * i / 80), 0, 1.02 * math.sin(TAU * i / 80)) for i in range(80)], [(0, i + 1, (i + 1) % 80 + 1) for i in range(80)], m, False, e)
    disc.location = (0, .005, 0)
    half, core = st.glow("penumbra", (.50, .13, .02), .28), st.surface("umbra", (.010, .004, .002), (.022, .010, .005), (.9, 1), 9, 0)
    rnd = random.Random(1859)
    group = [(-.10, .22, .19), (.13, .28, .12), (.04, .08, .10), (-.27, .10, .08), (.25, .13, .06), (-.02, .38, .05), (-.55, -.30, .06), (-.46, -.36, .035), (.48, -.42, .045)]
    for i, (x, z, s) in enumerate(group):
        for mat, k, dy in ((half, 1.0, -.004), (core, .58, -.008)):
            pts = [(x + s * k * (1 + .22 * math.sin(3 * t + i) + .12 * math.sin(7 * t + 2 * i)) * math.cos(t), dy, z + .78 * s * k * (1 + .2 * math.cos(4 * t + i)) * math.sin(t)) for t in [TAU * q / 26 for q in range(26)]]
            st.mesh_obj("spot", [(x, dy, z)] + pts, [(0, q + 1, (q + 1) % 26 + 1) for q in range(26)], mat, False, e)
    for i, (x, z, s) in enumerate(((-.17, .36, .085), (.12, .15, .070))):    # the flare, as he drew it: two bright patches over the spots
        gl = st.glow("flare", (1, .97, .92), 14)
        o = st.mesh_obj("flare", [(0, 0, 0)] + [(1.35 * math.cos(t) + .3 * math.cos(2 * t), 0, .75 * math.sin(t)) for t in [TAU * q / 22 for q in range(22)]], [(0, q + 1, (q + 1) % 22 + 1) for q in range(22)], gl, False, e)
        o.location, o.rotation_euler = (x, -.014, z), (0, .5 - i, 0)
        for q in range(0, F + 2, 2):
            t = q / fps
            k = s * st.smooth((t - 1.0 - .18 * i) / .35) * (1 + .13 * math.sin(t * 13 + i))
            o.scale = (max(k, .0001),) * 3
            o.keyframe_insert("scale", frame=q)
        o.visible_shadow = False
    fl = st.light("POINT", (C.x - .05, C.y - .55, C.z + .2), (0, 0, 0), 0, (1, .96, .88), .3)
    for q in range(0, F + 2, 2):
        fl.data.energy = 26 * st.smooth((q / fps - 1.0) / .4) * (1 + .13 * math.sin(q / fps * 13))
        fl.data.keyframe_insert("energy", frame=q)
    # light from the eyepiece to the card
    beam, n, _ = st.material("beam")
    z = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Generated"]}).outputs[2]
    n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeEmission", {"Color": (1, .80, .46, 1), "Strength": n.math("MULTIPLY", n.math("SUBTRACT", 1.02, z), .09)}).outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], beam.node_tree.nodes["Material Output"].inputs["Surface"])
    b0 = Vector((-1.35, 5.4, 7.2))
    q = (a0 - b0)
    o = st.lathe("shaft", [(.30, 0), (.26, q.length)], beam, 32)
    o.location, o.rotation_euler, o.visible_shadow = b0, q.to_track_quat("Z", "Y").to_euler(), False
    # his desk: the drawing, pencils, a chronometer
    st.box("table", (1.7, .9, .07), (2.75, -.35, 1.02), dark, .02)
    for x in (2.05, 3.45):
        for y in (-.7, 0):
            st.box("leg", (.08, .08, 1.0), (x, y, .5), dark, .01)
    paper = st.surface("paper", (.56, .50, .38), (.74, .68, .54), (.85, .95), 2, .1)
    st.box("sheet", (.85, .62, .012), (2.55, -.38, 1.065), paper, 0, (0, 0, .12))
    ink = st.surface("ink", (.02, .015, .012), (.05, .04, .03), (.8, .9), 5, 0)
    st.tube("circle", [(2.55 + .24 * math.cos(TAU * i / 30), -.38 + .24 * math.sin(TAU * i / 30), 1.075) for i in range(31)], .005, ink)
    for i in range(7):
        dr.ball("mark", rnd.uniform(.012, .030), ink, (2.55 + rnd.uniform(-.12, .1), -.38 + rnd.uniform(-.06, .12), 1.073), None, .15, 12)
    st.lathe("chrono", [(0, 0), (.15, 0), (.16, .05), (.13, .08), (0, .08)], brass, 32).location = (3.25, -.45, 1.06)
    st.lathe("inkwell", [(0, 0), (.07, 0), (.075, .08), (.035, .11), (0, .11)], ink, 20).location = (3.10, -.05, 1.06)
    st.motes(130, ((-3, 4), (-2, 4), (.6, 5.5)), .010, st.glow("dust", (1, .82, .55), 2.0), F, (.15, 0, -.14), 5)
    st.light("AREA", (-1.0, 4.6, 7.2), (.4, .5, 1.8), 520, (.72, .86, 1), 1.6).visible_glossy = False
    st.light("AREA", (-3.8, -4.8, 4.6), (.4, .2, 1.6), 270, (1, .82, .60), 2.4).visible_glossy = False
    st.light("POINT", (3.4, 1.8, 2.6), (0, 0, 0), 70, (1, .60, .28), .4)
    st.camera((-.4, -7.4, 2.3), (.15, 1, 2.35), ctx.move, ctx.amount, F, 30, (C.x, C.y, C.z), 4)
    st.grade(bloom=.45, threshold=1.0, exposure=.20)


def _sun(F, fps, loc, R, spots=True, hot=1.0):
    m, n, _ = st.material("photosphere")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    k = 1 / R
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "W": 0.0, "Scale": 3.2 * k, "Detail": 10, "Roughness": .68, "Distortion": 1.3}, noise_dimensions="4D")
    b = n.add("ShaderNodeTexNoise", {"Vector": co, "W": 0.0, "Scale": 15 * k, "Detail": 6, "Roughness": .7}, noise_dimensions="4D")
    for f in (0, F):
        for q, s in ((a, .10), (b, .35)):
            q.inputs["W"].default_value = 3 + s * f / fps
            q.inputs["W"].keyframe_insert("default_value", frame=f)
    v = n.math("ADD", n.math("MULTIPLY", a.outputs[0], .72), n.math("MULTIPLY", b.outputs[0], .36))
    face = n.add("ShaderNodeLayerWeight", {"Blend": .35}).outputs["Facing"]
    v = n.math("SUBTRACT", v, n.math("MULTIPLY", n.math("POWER", face, 2.0), .16))
    col = n.ramp(v, [(.36, (.16, .008, .001)), (.47, (.62, .050, .003)), (.57, (1, .20, .012)), (.71, (1, .62, .16))])
    st_ = n.add("ShaderNodeMapRange", {"Value": v, "From Min": .36, "From Max": .74, "To Min": .30 * hot, "To Max": 1.45 * hot}).outputs[0]
    n.link(n.add("ShaderNodeEmission", {"Color": col, "Strength": st_}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    o = dr.ball("sun", R, m, loc, None, 1, 96)
    st.key(o, "rotation_euler", 0, 0, 2)
    st.key(o, "rotation_euler", F, .05 * F / fps, 2)
    c = st.mesh_obj("corona", [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], None, False)
    m, n, _ = st.material("corona")
    g = n.add("ShaderNodeTexCoord").outputs["Object"]
    d = n.add("ShaderNodeVectorMath", {0: g}, operation="LENGTH").outputs["Value"]
    ray = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeVectorMath", {0: g}, operation="NORMALIZE").outputs[0], "Scale": 3.4, "Detail": 7, "Roughness": .7}).outputs[0]
    f = n.math("POWER", n.math("MAXIMUM", n.math("SUBTRACT", 1.0, d), 0.0), 2.6)
    f = n.math("MULTIPLY", f, n.math("ADD", n.math("MULTIPLY", n.math("POWER", ray, 2.0), 3.0), .35))
    n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeEmission", {"Color": (1, .36, .08, 1), "Strength": n.math("MULTIPLY", f, 1.7 * hot)}).outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    c.data.materials.append(m)
    c.location, c.scale = Vector(loc) + Vector((0, R * .2, 0)), (R * 2.7,) * 3
    c.visible_shadow = c.visible_diffuse = False
    return o


def _gas(ctx, n_, place, size, colors, power, seed=2):
    """Soft glowing gas: many see-through puffs. place(i, t) gives (x, y, z, scale, brightness) at t seconds."""
    r = random.Random(seed)
    for i in range(n_):
        m, n, _ = st.material("plasma")
        g = n.add("ShaderNodeTexCoord").outputs["Object"]
        d = n.add("ShaderNodeVectorMath", {0: g}, operation="LENGTH").outputs["Value"]
        soft = n.math("POWER", n.math("MAXIMUM", n.math("SUBTRACT", 1.0, d), 0.0), 1.5)
        nz = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": g, "Location": (i * 1.7, 0, i * .9)}).outputs[0], "Scale": 1.7, "Detail": 9, "Roughness": .66, "Distortion": 1.6}).outputs[0]
        wisp = n.math("POWER", n.add("ShaderNodeMapRange", {"Value": nz, "From Min": .38, "From Max": .74}).outputs[0], 1.7)
        gain = n.add("ShaderNodeMath", {0: n.math("MULTIPLY", soft, wisp), 1: 1.0}, operation="MULTIPLY")
        e = n.add("ShaderNodeEmission", {"Color": (*colors[i % len(colors)], 1), "Strength": gain.outputs[0]})
        n.link(n.add("ShaderNodeAddShader", {0: e.outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
        q = st.mesh_obj("puff", [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], m, False)
        q.visible_shadow = q.visible_diffuse = q.visible_glossy = False
        turn, a0 = r.choice((-1, 1)) * r.uniform(.05, .22), r.uniform(0, 6)
        for f in range(0, ctx.frames + 3, 3):
            t = f / ctx.fps
            x, y, z, s, b = place(i, t)
            q.location, q.rotation_euler, q.scale = (x, y, z), (0, a0 + turn * t, 0), (s * size,) * 3
            gain.inputs[1].default_value = power * b
            for p in ("location", "rotation_euler", "scale"):
                q.keyframe_insert(p, frame=f)
            gain.inputs[1].keyframe_insert("default_value", frame=f)


def _earth(loc, R, F, fps):
    m, n, b = st.material("earth")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    k = 1 / R
    land = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.7 * k, "Detail": 10, "Roughness": .58}).outputs[0]
    cloud = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 3.6 * k, "Detail": 9, "Roughness": .66, "Distortion": 1.1}).outputs[0]
    base = n.ramp(land, [(.48, (.004, .030, .105)), (.52, (.012, .085, .155)), (.535, (.075, .100, .030)), (.62, (.20, .145, .070))])
    w = n.add("ShaderNodeMapRange", {"Value": cloud, "From Min": .52, "From Max": .68}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: w, 6: base, 7: (.86, .88, .90, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .55
    o = dr.ball("earth", R, m, loc, None, 1, 72)
    st.key(o, "rotation_euler", 0, .4, 2)
    st.key(o, "rotation_euler", F, .4 + .10 * F / fps, 2)
    air = dr.ball("air", R * 1.06, dr.glass("air", (.25, .58, 1), 1.5), loc, None, 1, 64)
    air.visible_shadow = False
    return o


def sun_storm(ctx):
    """show=flare: the boiling Sun throws off a flare. show=cloud: its cloud crosses space toward the Earth. show=miss: the cloud passes Earth by."""
    show, F, fps = ctx.p.get("show", "flare"), ctx.frames, ctx.fps
    st.world_stars(1.6, (.018, .010, .014))
    rock = st.surface("moonlet", (.050, .046, .048), (.18, .165, .165), (.85, .95), 1.6, .9, 9)
    o = st.rock("moonlet", (3.0, 1.9, 1.1), rock, 7, 5, .18)
    o.location = (-1.0, -2.0, -1.16)
    r = random.Random(6)
    kinds = [dr.hide(st.rock("bit", (1, .8, .7), rock, i, 3, .4)) for i in range(3)]
    for i in range(20):
        dr.copy(r.choice(kinds), (r.uniform(-5, 5), r.uniform(-2, 9), r.uniform(-3.6, -1.1)), (r.random() * 6, r.random() * 6, 0), r.uniform(.04, .20))
    fire = ((1, .30, .06), (1, .62, .24), (1, .14, .05), (1, .44, .16))
    if show == "flare":
        S, R = Vector((1.7, 9.5, 4.3)), 3.7
        _sun(F, fps, S, R)
        for i, (a, w, h, wd) in enumerate(((2.55, .30, 1.1, .055), (2.62, .20, .75, .035), (.55, .26, .9, .045), (3.75, .22, .7, .04))):   # arches of fire on the rim
            for q in range(4):
                c0, k = a + (q - 1.5) * .022, h * (1 - .13 * q)
                pts = [S + Vector((math.cos(c0 + w * (u - .5) * 2 * .5), 0, math.sin(c0 + w * (u - .5) * 2 * .5))) * (R * .985 + k * math.sin(math.pi * u) ** .8) + Vector((0, -.3 - .1 * q, 0)) for u in [j / 14 for j in range(15)]]
                t = st.tube("arch", [tuple(p) for p in pts], wd * (.5 + .2 * q), st.glow("arch", (1, .22 + .06 * q, .03), 1.7 - .2 * q))
                t.visible_shadow = False
                dr.swing(t, ctx, .010, 1.1, i + q * .5, 1)
        spot = S + Vector((-1.35, -3.30, .95))
        dark = st.glow("sunspot", (.10, .008, .002), .5)
        for i, (x, z, s) in enumerate(((0, 0, .34), (.55, .16, .22), (-.42, -.22, .17), (.32, -.28, .13))):
            p = (spot + Vector((x, 0, z)) - S).normalized()
            q = dr.ball("spot", s, dark, S + p * (R + .005), None, .12, 24)
            q.rotation_euler = p.to_track_quat("Z", "Y").to_euler()
        go = 1.0

        def place(i, t):
            u = st.smooth((t - go - .02 * i) / 2.6)
            a = 2.75 + .42 * math.sin(i * 2.4)
            d = u * (2.4 + 1.6 * ((i * .37) % 1))
            return (spot.x + d * math.cos(a), spot.y - .6 - .03 * i, spot.z + d * math.sin(a) + .3 * u, .35 + 1.5 * u, st.smooth((t - go) / .3) * (1.35 - .75 * u))
        _gas(ctx, 22, place, 1.0, fire, 1.5)
        for i in range(2):                                  # the white flash
            q = dr.ball("flash", .20, st.glow("flash", (1, .96, .90), 22), spot + Vector((.28 * i - .1, -.22, .13 * i)), None, .5, 20)
            q.visible_shadow = False
            for f in range(0, F + 2, 2):
                t = f / fps
                k = max(.001, st.smooth((t - go + .1 - .15 * i) / .25) * (.75 + .25 * math.sin(t * 17 + i)) * (1 - .45 * st.smooth((t - go - 1.2) / 1.5)))
                q.scale = (k * 1.4, k, k)
                q.keyframe_insert("scale", frame=f)
        lamp = st.light("AREA", (3.2, 3.5, 5), (-1, -2.2, .6), 620, (1, .52, .20), 3)
        lamp.visible_glossy = False
    else:
        S, E = Vector((-7.6, 26, 9.2)), Vector((1.15, 3.2, 3.05))
        _sun(F, fps, S, 3.3, hot=1.2)
        miss = show == "miss"
        if miss:
            E = Vector((-.10, 7.5, 4.25))
        _earth(E, 1.02 if not miss else .62, F, fps)
        moon = dr.ball("moon", .16, st.surface("moon", (.20, .20, .20), (.46, .45, .43), (.85, .95), 5, .8), E + Vector((1.35, .6, .75)) * (1 if not miss else .7), None, 1, 28)
        end = E + (Vector((-.95, 1.0, .55)) if not miss else Vector((3.4, -3.2, -1.25)))
        start = S + Vector((2.4, -2.6, -1.4))

        def place(i, t):
            u = min(1.12, .16 + t * (.215 if not miss else .20) + .05 * ((i * .61) % 1))
            p = start.lerp(end, u)
            w = .5 + 2.1 * min(1, u) if not miss else .5 + 1.7 * min(1, u)
            a, k = i * 2.399, math.sqrt((i + .5) / 26)
            return (p.x + w * k * math.cos(a), p.y + .05 * i, p.z + w * k * math.sin(a), .9 + 1.15 * w * .55, .95)
        _gas(ctx, 26, place, 1.0, fire, .8)
        ring = st.glow("orbit", (.40, .66, 1), .9)
        C = Vector((-7.6, 26, 7.5)) if miss else None
        if miss:
            R0 = (E - C).length
            st.tube("orbit", [tuple(C + (E - C) * math.cos(a) + Vector((R0 * .95, 4, -1.5)) * math.sin(a)) for a in [(-.9 + 1.8 * i / 40) for i in range(41)]], .022, ring).visible_shadow = False
        st.light("SUN", S, E, 5.2, (1, .78, .52), .02)
    st.light("AREA", (-4.4, -5, 5.2), (-.6, -2, 0), 190, (.62, .72, 1), 2.4).visible_glossy = False
    st.light("AREA", (4.5, -1, 4.5), (0, -1.5, 0), 200, (1, .46, .22), 1.8).visible_glossy = False
    st.camera((-.4, -8.4, 2.2), (.1, 0, 2.45), ctx.move, ctx.amount, F, 32, (.8, 4, 3), 6)
    st.grade(bloom=.65, threshold=1.0, exposure=.20)


def telegraph_office(ctx):
    """An American telegraph office at night. mode=sparks: the instruments spit fire. mode=aurora: batteries unhooked, and the key still clicks."""
    storm, F, fps, r = ctx.p.get("mode", "sparks") == "sparks", ctx.frames, ctx.fps, random.Random(9)
    st.world_color((.022, .020, .020), 1)
    plank, dark, brass = _panel("wainscot", (.060, .034, .020), (.170, .100, .058)), _panel("walnut", (.030, .014, .007), (.095, .045, .022)), st.bronze("instrument", .03, 6)
    X0, X1, Z0, Z1 = -.62, 1.42, 2.55, 4.75                # the window
    wall = st.surface("plaster", (.115, .105, .080), (.215, .200, .155), (.8, .95), 1.4, .3, 12)
    for (x, z, sx, sz) in ((-4.2, 3.5, 7.16, 7), (5.0, 3.5, 7.16, 7), ((X0 + X1) / 2, Z0 / 2, X1 - X0, Z0), ((X0 + X1) / 2, 6.0, X1 - X0, 2.5)):
        st.box("wall", (sx, .2, sz), (x, 3.3, z), wall, 0)
    for i in range(34):
        st.box("wains", (.30, .05, 1.35), (-5.3 + i * .32, 3.17, .68), plank, .012)
    st.box("rail", (12, .10, .10), (0, 3.14, 1.38), dark, .02)
    st.box("floor", (14, 14, .1), (0, -1, -.05), _panel("floor", (.055, .032, .018), (.150, .090, .050)), 0)
    for i in range(26):
        st.box("gap", (.016, 14, .01), (-6 + i * .48, -1, .004), dark, 0)
    for x, z, sx, sz in (((X0 + X1) / 2, Z0, X1 - X0 + .3, .14), ((X0 + X1) / 2, Z1, X1 - X0 + .3, .14), (X0, (Z0 + Z1) / 2, .13, Z1 - Z0), (X1, (Z0 + Z1) / 2, .13, Z1 - Z0), ((X0 + X1) / 2, (Z0 + Z1) / 2, .06, Z1 - Z0), ((X0 + X1) / 2, (Z0 + Z1) / 2, X1 - X0, .06)):
        st.box("sash", (sx, .16, sz), (x, 3.18, z), dark, .012)
    st.box("ceiling", (14, 14, .12), (0, -1, 5.62), dark, 0)
    for i in range(6):
        st.box("beam", (.20, 14, .24), (-4.6 + i * 1.85, -1, 5.46), plank, .02)
    # what the window shows: hills, a line of poles, the sky on fire
    hill = st.surface("nighthill", (.006, .007, .009), (.018, .020, .024), (.9, 1), 1, .5)
    st.terrain("hills", 60, 60, lambda x, y: 1.2 + 1.1 * st.fbm(x, y, 7, 4, 2) + .05 * max(0, y - 12), hill, (0, 34))
    for i in range(5):
        x, y, k = .4 + i * 1.5, 9 + i * 5.5, 1
        st.tube("pole", [(x, y, 0), (x, y, 3), (x, y, 5.6 + i * .5)], .07, hill)
        st.box("arm", (1.3, .08, .08), (x, y, 5.2 + i * .5), hill, 0)
    aurora(ctx, RED if storm else GREEN, 52, 3, 26, 3, .95, 8, 46)
    st.world_stars(1.4, (.022, .010, .014))
    # the desk and its instruments
    st.box("desk", (3.5, 1.35, .10), (1.25, 1.35, 1.18), dark, .03)
    for x in (-.30, 2.80):
        st.box("pedestal", (.42, 1.15, 1.13), (x, 1.38, .57), dark, .03)
        for q in range(3):
            st.box("drawer", (.34, .04, .29), (x, .79, .24 + q * .34), plank, .02)
            dr.ball("pull", .024, brass, (x, .755, .24 + q * .34), None, 1, 12)
    T = 1.23
    st.box("keybase", (.62, .30, .06), (.72, .98, T + .03), plank, .015)
    lever = st.empty("lever", (.82, .98, T + .15))
    st.box("lever", (.56, .045, .035), (-.06, 0, 0), brass, .01, parent=lever)
    st.lathe("knob", [(0, .035), (.075, .03), (.085, .015), (.05, 0), (.02, -.04), (0, -.04)], st.surface("ebony", (.008, .007, .007), (.022, .018, .018), (.15, .3), 5, 0), 26, lever).location = (-.33, 0, .035)
    for s in (-1, 1):
        st.box("trunnion", (.05, .03, .16), (.82, .98 + s * .06, T + .12), brass, .008)
    for x in (.50, .94):
        st.lathe("post", [(0, .09), (.028, .09), (.030, .05), (.018, .05), (.018, 0), (0, 0)], brass, 18).location = (x, 1.08, T + .06)
    beat = [0]
    rr = random.Random(3)
    while beat[-1] < F:
        beat.append(beat[-1] + rr.choice((3, 3, 8)) + 3)
    for a, b in zip(beat, beat[1:]):
        for f, v in ((a, 0.0), (a + 1, -.10), (max(a + 2, b - 3), -.10), (max(a + 3, b - 2), 0.0)):
            st.key(lever, "rotation_euler", f, v, 1)
    # register: brass drum pulling a paper tape
    st.box("regbase", (.90, .48, .08), (1.90, 1.25, T + .04), plank, .02)
    for s in (-1, 1):
        st.box("cheek", (.62, .025, .46), (1.90, 1.25 + s * .15, T + .31), brass, .02)
    for x, z, R in ((1.76, .36, .115), (2.02, .30, .085), (2.08, .46, .06)):
        w = st.gear("reggear", 24, R, .03, brass, 4)
        w.location, w.rotation_euler = (x, 1.07, T + z), (math.pi / 2, 0, 0)
        st.key(w, "rotation_euler", 0, 0, 1)
        st.key(w, "rotation_euler", F, 1.6 * F / fps * .1 / R, 1)
    reel = st.lathe("reel", [(0, .05), (.26, .05), (.26, -.05), (0, -.05)], st.surface("tape", (.60, .54, .40), (.78, .72, .58), (.8, .95), 6, .1), 40)
    reel.location, reel.rotation_euler = (1.72, 1.25, T + .85), (math.pi / 2, 0, 0)
    st.tube("reelarm", [(1.72, 1.25, T + .5), (1.72, 1.25, T + .7), (1.72, 1.25, T + .85)], .022, brass)
    pts = [(1.60, T + .36), (1.38, T + .30), (1.22, T + .10), (1.10, T + .03), (.98, T + .10), (1.08, T + .20), (1.28, T + .08), (1.42, T + .03), (1.50, T + .02)]
    tape = bpy.data.materials["tape"]
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        st.mesh_obj("strip", [(xa, 1.20, za), (xa, 1.30, za), (xb, 1.30, zb), (xb, 1.20, zb)], [(0, 1, 2, 3)], tape, False).modifiers.new("t", "SOLIDIFY").thickness = .004
    # message forms, one of them catching fire
    paper = st.surface("form", (.58, .52, .38), (.80, .74, .60), (.85, .95), 4, .1)
    for i in range(6):
        st.box("form", (.34, .24, .006), (2.62 + r.uniform(-.1, .1), 1.05 + r.uniform(-.08, .1), T + .01 + i * .007), paper, 0, (0, 0, r.uniform(-.4, .4)))
    # battery jars on a shelf
    st.box("shelf", (2.0, .42, .07), (3.0, 3.0, 2.35), dark, .015)
    jar, acid, zinc = dr.glass("jar", (.55, .80, .95), .8), st.surface("bluestone", (.010, .085, .22), (.030, .20, .42), (.1, .2), 4, 0), st.surface("zinc", (.10, .10, .11), (.30, .31, .33), (.4, .6), 6, .3, metallic=.6)
    for i in range(5):
        x = 2.18 + i * .41
        st.lathe("acid", [(0, 0), (.145, 0), (.145, .24), (0, .24)], acid, 26).location = (x, 2.95, 2.40)
        st.lathe("jar", [(0, 0), (.155, 0), (.16, .40), (.165, .41)], jar, 30).location = (x, 2.95, 2.39)
        st.lathe("plate", [(0, .10), (.06, .10), (.06, .46), (0, .46)], zinc, 18).location = (x, 2.95, 2.39)
        if i:
            st.tube("link", [(x - .41, 2.95, 2.86), (x - .20, 2.93, 2.98), (x, 2.95, 2.86)], .010, brass)
    cloth = st.surface("wire", (.020, .018, .016), (.055, .050, .042), (.8, .95), 8, .2)
    line = [(2.02, 3.1, 5.3), (2.0, 2.95, 4.4), (1.95, 2.5, 3.2), (1.6, 1.7, 2.1), (1.10, 1.25, 1.62), (.94, 1.08, T + .16)]
    st.tube("linewire", line, .013, cloth)
    if storm:
        st.tube("lead", [(2.18, 2.95, 2.86), (2.0, 2.6, 2.4), (1.8, 1.9, 1.7), (.7, 1.5, 1.30), (.50, 1.08, T + .16)], .013, cloth)
    else:                                                  # unhooked: the lead hangs loose, its end bare
        st.tube("lead", [(2.18, 2.95, 2.86), (2.10, 2.7, 2.7), (2.06, 2.62, 2.1), (2.10, 2.60, 1.66)], .013, cloth)
        st.tube("bare", [(2.10, 2.60, 1.68), (2.11, 2.60, 1.62), (2.13, 2.59, 1.57)], .010, brass)
    # lamp and clock
    st.lathe("lampfoot", [(0, 0), (.13, 0), (.14, .03), (.05, .08), (.04, .20), (.12, .26), (.13, .33), (.06, .40), (0, .40)], brass, 32).location = (-.12, 1.55, T)
    dr.flame(ctx, (-.12, 1.55, T + .42), .13, 42 if storm else 60, None, 2)
    st.lathe("chimney", [(.06, 0), (.095, .10), (.05, .24), (.045, .42)], dr.glass("chimney", (1, .82, .55), .5), 28).location = (-.12, 1.55, T + .40)
    st.lathe("clock", [(0, 0), (.36, 0), (.42, .06), (.40, .10), (.34, .07), (0, .07)], dark, 44).location = (2.75, 3.16, 4.3)
    c = bpy.context.scene.collection.objects[-1]
    c.rotation_euler = (math.pi / 2, 0, 0)
    st.lathe("dial", [(0, .075), (.335, .075)], paper, 44).location = (2.75, 3.16, 4.3)
    bpy.context.scene.collection.objects[-1].rotation_euler = (math.pi / 2, 0, 0)
    for L, w, a in ((.18, .022, .35), (.27, .014, 3.9)):
        st.box("hand", (w, .01, L), (2.75 + L / 2 * math.sin(a), 3.06, 4.3 + L / 2 * math.cos(a)), dark, 0, (0, a, 0))
    glowc = (1, .30, .26) if storm else (.32, 1, .62)
    st.light("AREA", ((X0 + X1) / 2, 3.0, 3.6), (.6, -1.5, .6), 210, glowc, 1.8).visible_glossy = False
    if storm:
        src = [Vector((.72, .98, T + .20)), Vector((2.02, 1.05, T + .55)), Vector((2.02, 2.9, 4.35))]
        hot = st.glow("spark", (1, .50, .12), 7)
        blue = st.glow("arc", (.45, .68, 1), 8)
        for j, p in enumerate(src):
            lamp = st.light("POINT", p + Vector((0, -.12, .12)), (0, 0, 0), 0, (.80, .88, 1), .06)
            bursts = [q for q in range(5 + 7 * j, F, 23 + 5 * j)]
            for f in range(F + 1):
                near = min([f - q for q in bursts if 0 <= f - q < 9] or [99])
                lamp.data.energy = 0 if near == 99 else 85 * (1 - near / 9) * (.35 if near % 2 else 1)
                lamp.data.keyframe_insert("energy", frame=f)
            for bi, q0 in enumerate(bursts[:12]):
                rb = random.Random(j * 100 + bi)
                for a in range(2):                          # the crackle itself
                    z = [p + Vector((rb.uniform(-.05, .05), rb.uniform(-.05, 0), .03)) + Vector((rb.uniform(-.24, .24), rb.uniform(-.12, .04), .26)) * u for u in (0, .3, .55, .8, 1)]
                    o = st.tube("arc", [tuple(v + Vector((rb.uniform(-.05, .05), 0, rb.uniform(-.04, .04)))) for v in z], .010, blue)
                    o.visible_shadow = False
                    for f, h in ((0, True), (q0 + a * 2, False), (q0 + 2 + a * 2, True)):
                        o.hide_render = h
                        o.keyframe_insert("hide_render", frame=f)
                for a in range(15):                         # and the shower that falls
                    vel = Vector((rb.uniform(-1.3, 1.3), rb.uniform(-1.5, .3), rb.uniform(1.0, 2.9)))
                    s = rb.uniform(.004, .008)
                    o = st.box("spark", (s, s, s * 9), p, hot, 0)
                    o.visible_shadow = False
                    for h, f in ((True, 0), (False, q0), (True, q0 + rb.randint(12, 22))):
                        o.hide_render = h
                        o.keyframe_insert("hide_render", frame=f)
                    for f in range(q0, q0 + 24, 3):
                        t = (f - q0) / fps
                        v = vel + Vector((0, 0, -5.2 * t))
                        o.location = p + vel * t + Vector((0, 0, -2.6 * t * t))
                        o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
                        o.keyframe_insert("location", frame=f)
                        o.keyframe_insert("rotation_euler", frame=f)
        for i, (x, y, s) in enumerate(((2.60, 1.02, .20), (2.74, 1.10, .15), (2.50, 1.13, .13))):
            dr.flame(ctx, (x, y, T + .05), s, 55 if not i else 0, None, 5 + i, not i)
        dr.embers(ctx, (2.62, 1.05, T + .5), 24, 4)
    else:
        pulse = st.glow("pulse", (.42, 1, .70), 9)
        P = [Vector(p) for p in line]
        for i in range(7):                                 # the sky's own current running down the wire
            o = dr.ball("pulse", .040, pulse, P[0], None, 1, 14)
            o.visible_shadow = False
            for f in range(0, F + 2, 2):
                u = (f / fps * .42 + i / 7) % 1 * (len(P) - 1)
                k = min(int(u), len(P) - 2)
                o.location = P[k].lerp(P[k + 1], u - k)
                o.keyframe_insert("location", frame=f)
        g = st.light("POINT", (.9, .9, T + .5), (0, 0, 0), 14, (.42, 1, .70), .2)
        for a, b in zip(beat, beat[1:]):
            for f, v in ((a, 5), (a + 1, 26), (max(a + 2, b - 3), 26), (max(a + 3, b - 2), 5)):
                g.data.energy = v
                g.data.keyframe_insert("energy", frame=f)
    st.light("AREA", (-3.4, -4.6, 4.8), (.4, .6, 1.2), 200, (1, .80, .58), 2.4).visible_glossy = False
    st.light("AREA", (4.4, -1.2, 4.6), (1.4, 1.2, 1.3), 130, (1, .66, .36), 1.4).visible_glossy = False
    st.camera((-.4, -7.0, 2.4), (.15, 1, 2.35), ctx.move, ctx.amount, F, 31, (.95, 1.0, 1.5), 4)
    st.grade(bloom=.55, threshold=1.0, exposure=.25)


def _store(x, y, side, w, h, wall, trim, glass, seed):
    """A clapboard shopfront facing the street. side: +1 stands on the right, -1 on the left."""
    e = st.empty("store", (x, y, 0))
    e.rotation_euler = (0, 0, -side * math.pi / 2)          # local -Y looks across the street
    n = int(h / .24)
    for i in range(n):
        st.box("clap", (w, .06, .25), (0, 0, .12 + i * .24), wall, .010, (.07, 0, 0), e)
    st.box("body", (w - .05, 3.6, h), (0, 1.85, h / 2), wall, 0, parent=e)
    st.box("cornice", (w + .25, .34, .20), (0, -.10, h + .04), trim, .03, parent=e)
    st.box("cornice", (w + .10, .20, .12), (0, -.06, h - .14), trim, .02, parent=e)
    for i in range(int(w / .5)):
        st.box("bracket", (.08, .20, .22), (-w / 2 + .25 + i * .5, -.12, h - .26), trim, .015, parent=e)
    for q, (px, pz, pw, ph) in enumerate(((-w * .28, 1.35, w * .30, 1.45), (w * .28, 1.35, w * .30, 1.45), (-w * .27, h - 1.35, .72, 1.15), (w * .27, h - 1.35, .72, 1.15), (0, h - 1.35, .72, 1.15))):
        st.box("pane", (pw, .03, ph), (px, -.05, pz), glass[(q + seed) % len(glass)], 0, parent=e)
        for dx, dz, sx, sz in ((0, ph / 2, pw + .18, .09), (0, -ph / 2, pw + .22, .10), (pw / 2, 0, .08, ph), (-pw / 2, 0, .08, ph), (0, 0, .04, ph), (0, 0, pw, .04)):
            st.box("sash", (sx, .10, sz), (px + dx, -.06, pz + dz), trim, .008, parent=e)
    st.box("door", (.82, .06, 1.95), (0, -.05, 1.02), trim, .015, parent=e)
    st.box("awning", (w + .1, 1.35, .07), (0, -.72, 2.55), trim, .01, (.16, 0, 0), e)
    for s in (-1, 1):
        st.box("post", (.10, .10, 2.45), (s * (w / 2 - .08), -1.28, 1.22), trim, .015, parent=e)
    return e


def aurora_town(ctx):
    """An American main street at one in the morning, bright as sunrise: a man reads his newspaper, birds wake on the telegraph wire. sky=red/green."""
    red, F, fps, r = ctx.p.get("sky", "red") == "red", ctx.frames, ctx.fps, random.Random(11)
    dirt = st.surface("dirtroad", (.050, .040, .030), (.150, .120, .088), (.85, .97), 1.1, .8, 11)
    st.terrain("ground", 70, 200, lambda x, y: .035 * st.fbm(x, y, 1.3, 4, 1) - .05 * math.exp(-((abs(x) - .75) / .16) ** 2) * (1 if y > -6 else 0), dirt, (0, 18))
    walls = [st.surface("paint%d" % i, a, b, (.6, .85), 1.8, .35, 16) for i, (a, b) in enumerate((((.24, .22, .18), (.44, .41, .34)), ((.13, .065, .042), (.29, .150, .100)), ((.10, .130, .125), (.22, .270, .255)), ((.23, .175, .085), (.42, .335, .180))))]
    trim, boards = st.surface("trim", (.30, .28, .24), (.54, .51, .45), (.6, .85), 2, .3, 16), _panel("boardwalk", (.060, .040, .026), (.170, .115, .076))
    glass = [st.glow("litpane", (1, .58, .24), 1.5), st.surface("darkpane", (.010, .013, .018), (.024, .030, .040), (.05, .12), 2, 0), st.surface("darkpane2", (.012, .012, .016), (.030, .028, .036), (.05, .12), 2, 0)]
    for side in (-1, 1):
        y = 1.2 if side > 0 else 2.6
        for i in range(6):
            w, h = r.uniform(3.2, 4.3), r.uniform(4.6, 6.4)
            _store(side * 4.6, y + w / 2, side, w, h, walls[(i + (side > 0)) % 4], trim, glass, i)
            y += w + .10
        for i in range(60):
            st.box("plank", (1.45, .27, .10), (side * 3.85, -1.6 + i * .29, .16), boards, .012)
    wood = st.surface("polewood", (.045, .028, .018), (.130, .085, .055), (.8, .95), 3, .8, 16)
    iron = st.surface("wire", (.010, .010, .012), (.030, .030, .034), (.5, .7), 5, .1)
    tops = []
    for i in range(6):
        x, y, h = 2.45, -.6 + i * 6.2, 5.0
        st.tube("pole", [(x, y, 0), (x, y, h / 2), (x, y, h)], .095, wood)
        st.box("arm", (1.25, .10, .10), (x, y, h - .45), wood, .015)
        for s in (-.5, .5):
            st.lathe("insulator", [(0, .13), (.035, .13), (.05, .07), (.045, 0), (0, 0)], st.surface("aqua", (.03, .14, .15), (.08, .30, .30), (.08, .15), 3, 0), 16).location = (x + s, y, h - .40)
        tops.append((x, y, h - .28))
    for a, b in zip(tops, tops[1:]):
        for s in (-.5, .5):
            st.tube("line", [(a[0] + s, a[1] + (b[1] - a[1]) * u, a[2] - .42 * 4 * u * (1 - u)) for u in [q / 8 for q in range(9)]], .012, iron)
    bird = st.surface("bird", (.012, .010, .010), (.040, .034, .032), (.6, .8), 6, .3)
    for i in range(9):                                     # larks on the line, singing at the wrong hour
        u = .06 + i * .055 + r.uniform(-.01, .01)
        s = -.5 if i % 3 else .5
        e = st.empty("bird", (2.45 + s, -.6 + 6.2 * u, 4.72 - .42 * 4 * u * (1 - u) + .075))
        e.rotation_euler, e.scale = (0, 0, math.pi / 2 + r.choice((0, math.pi)) + r.uniform(-.4, .4)), (1.25,) * 3
        o = dr.ball("body", .070, bird, (0, 0, 0), e, 1, 16)
        o.scale, o.rotation_euler = (.85, 1.5, .95), (.55, 0, 0)
        h = st.empty("h", (0, -.085, .075), e)
        dr.ball("head", .045, bird, (0, 0, 0), h, 1, 14)
        st.lathe("beak", [(0, .06), (.014, 0), (0, 0)], bird, 8, h).rotation_euler = (math.pi / 2, 0, 0)
        st.box("tail", (.045, .15, .012), (0, .14, -.035), bird, .004, (-.35, 0, 0), e)
        for f in range(0, F + 3, 3):
            t = f / fps
            h.rotation_euler = (-.55 * max(0, math.sin(t * 9 + i * 1.7)) - .1, 0, .5 * math.sin(t * 1.3 + i))
            h.keyframe_insert("rotation_euler", frame=f)
    M = _folk()
    man, hands = _man((1.12, .10, 0), .62, M["coat"][0], M["pants"], M["skin"], M["hat"], 1.15, ((.95, .85), (.95, .85)))
    dr.swing(man, ctx, .03, 1.1, 0, 2, base=.62)
    paper = st.surface("newsprint", (.62, .58, .48), (.80, .76, .66), (.85, .95), 4, .1)
    ink = st.surface("newsink", (.05, .045, .04), (.12, .11, .10), (.8, .95), 9, 0)
    p = st.empty("paper", (0, -.47, 1.30), man)
    p.rotation_euler = (math.radians(-24), 0, 0)
    for s in (-1, 1):
        q = st.empty("leaf", (0, 0, 0), p)
        q.rotation_euler = (0, 0, s * -.30)
        st.box("sheet", (.42, .008, .62), (s * .21, 0, 0), paper, 0, parent=q)
        st.box("head", (.36, .004, .055), (s * .21, -.006, .255), ink, 0, parent=q)
        for c in range(3):
            for i in range(13):
                st.box("type", (.10, .004, .010), (s * .21 - .125 + c * .125, -.006, .19 - i * .035), ink, 0, parent=q)
    # a second man points at the sky; a barrel, a trough, a wagon
    _man((3.3, 2.7, .2), .9, M["coat"][1], M["pants"], M["skin"], M["hat"], 1.08, ((2.5, .25), (.1, .2)))
    _man((-2.2, 5.4, .0), -.5, M["coat"][2], M["pants"], M["skin"], M["hat"], 1.08, ((.1, .2), (2.55, .2)))
    for x, y in ((3.25, .5), (3.6, .9), (-3.3, 2.2)):
        st.lathe("barrel", [(0, 0), (.25, 0), (.31, .40), (.25, .80), (0, .80)], boards, 28).location = (x, y, .2)
        for z in (.12, .62):
            st.lathe("hoop", [(.278, z), (.292, z), (.292, z + .05), (.278, z + .05)], iron, 28).location = (x, y, .2)
    st.world_stars(1.5, (.034, .010, .016) if red else (.008, .024, .026))
    aurora(ctx, RED if red else GREEN, 58, 6, 34, 4, .70, 12, 60)
    c = (1, .34, .28) if red else (.34, 1, .60)
    st.light("SUN", (1.0, 9, 9), (0, 0, 0), 1.7, c, .40)
    st.light("SUN", (-5, -6, 8), (0, 2, 0), .8, (1, .56, .46) if red else (.55, .95, .85), .5)
    st.light("AREA", (-4.0, -5.5, 4.6), (.2, 0, 1), 190, (1, .66, .50) if red else (.62, 1, .85), 3).visible_glossy = False
    st.light("POINT", (3.3, 1.9, 2.0), (0, 0, 0), 60, (1, .60, .26), .3)
    st.camera((-.5, -8.2, 2.0), (.12, 2, 2.45), ctx.move, ctx.amount, F, 30, (1.1, .1, 1.7), 5)
    st.grade((.16, .040, .038) if red else (.020, .075, .065), 14, 70, .45, .5, 1.0, .35)


def city_blackout(ctx):
    """A modern city from a rooftop. The aurora arrives, and district by district the lights go out."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2026)
    st.world_stars(1.5, (.008, .014, .026))
    groups = []
    for g in range(9):                                     # nine districts, each with its own switch
        m, n, b = st.material("facade%d" % g)
        co = n.add("ShaderNodeTexCoord").outputs["Object"]
        s = n.add("ShaderNodeSeparateXYZ", {0: co})
        nor = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Normal"]})
        along = n.math("ADD", n.math("MULTIPLY", s.outputs[0], n.math("ABSOLUTE", nor.outputs[1])), n.math("MULTIPLY", s.outputs[1], n.math("ABSOLUTE", nor.outputs[0])))
        rnd = n.add("ShaderNodeObjectInfo").outputs["Random"]
        u, v = n.math("MULTIPLY", along, 3.0 + g % 3), n.math("MULTIPLY", s.outputs[2], 2.6 + .3 * (g % 4))
        fu, fv = n.math("FRACT", n.math("ADD", u, 100.0)), n.math("FRACT", n.math("ADD", v, 100.0))
        win = n.math("MULTIPLY", n.math("MULTIPLY", n.math("GREATER_THAN", fu, .22), n.math("LESS_THAN", fu, .80)), n.math("MULTIPLY", n.math("GREATER_THAN", fv, .28), n.math("LESS_THAN", fv, .78)))
        win = n.math("MULTIPLY", win, n.math("LESS_THAN", n.math("ABSOLUTE", nor.outputs[2]), .5))
        cell = n.add("ShaderNodeCombineXYZ", {0: n.math("FLOOR", n.math("ADD", u, 100.0)), 1: n.math("FLOOR", n.math("ADD", v, 100.0)), 2: n.math("MULTIPLY", rnd, 50.0)}).outputs[0]
        wn = n.add("ShaderNodeTexWhiteNoise", {"Vector": cell})
        on = n.math("GREATER_THAN", wn.outputs["Value"], .52)
        tone = n.ramp(wn.outputs["Value"], [(.55, (1, .50, .18)), (.80, (1, .74, .42)), (.97, (.62, .82, 1))])
        gain = n.add("ShaderNodeMath", {0: n.math("MULTIPLY", win, on), 1: 1.0}, operation="MULTIPLY")
        n.link(tone, b.inputs["Emission Color"])
        n.link(gain.outputs[0], b.inputs["Emission Strength"])
        wall = [(.030, .034, .042), (.045, .042, .044), (.024, .030, .040)][g % 3]
        n.link(n.add("ShaderNodeMix", {0: win, 6: (*wall, 1), 7: (.012, .016, .024, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
        n.link(n.math("SUBTRACT", .75, n.math("MULTIPLY", win, .60)), b.inputs["Roughness"])
        off = 1.0 + g * .27
        for f in range(0, F + 1):
            t = f / fps
            k = 1.15 if t < off else (1.15 * (.15 if f % 3 else 1.1) if t < off + .30 else 0.0)
            if f == 0 or f == F or off - .1 < t < off + .4:
                gain.inputs[1].default_value = k
                gain.inputs[1].keyframe_insert("default_value", frame=f)
        for fc in m.node_tree.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
        groups.append(m)
    # streets below, then towers in rows, taller toward the middle
    st.box("streets", (160, 160, .1), (0, 60, -14.05), st.surface("street", (.010, .011, .013), (.030, .031, .034), (.5, .8), 1, .2), 0)
    for row in range(9):
        y = 15 + row * 7.5
        n = 8 + row * 2
        for i in range(n):
            x = (i - (n - 1) / 2) * 5.0 + r.uniform(-.8, .8) + (row % 2) * 2
            mid = math.exp(-((x - 3) / (11 + row)) ** 2)
            h = 11 + r.uniform(0, 5) + mid * r.uniform(5, 13) + row * .5
            w, d = r.uniform(2.6, 3.9), r.uniform(2.6, 3.6)
            m = groups[(8 - row + i % 2) % 9]
            st.box("tower", (w, d, h), (x, y, h / 2 - 14), m, 0)
            if r.random() < .5:
                st.box("tower", (w * .68, d * .68, 2.8), (x, y, h - 14 + 1.4), m, 0)
            if r.random() < .22:
                st.tube("mast", [(x, y, h - 14), (x, y, h - 12), (x, y, h - 9.5)], .07, bpy.data.materials["street"])
    # our roof: gravel, parapet, water tank, vents, an aerial
    st.box("roof", (15, 9, .3), (0, -1.6, -.15), st.surface("gravel", (.050, .050, .053), (.150, .148, .145), (.85, .97), 5, .9, 40), 0)
    con, metal = st.surface("parapet", (.120, .112, .100), (.260, .245, .220), (.8, .95), 1.6, .5, 14), st.surface("duct", (.16, .17, .18), (.36, .38, .40), (.3, .5), 4, .15, metallic=.7)
    st.box("wall", (15, .35, .78), (0, 2.8, .39), con, .03)
    st.box("cap", (15, .50, .10), (0, 2.8, .83), con, .03)
    wood = _panel("tank", (.070, .038, .022), (.190, .110, .066))
    tx, ty = 2.75, 1.0
    for a in range(4):
        st.tube("leg", [(tx + (.5 if a % 2 else -.5), ty + (.5 if a > 1 else -.5), 0), (tx + (.47 if a % 2 else -.47), ty + (.47 if a > 1 else -.47), .8), (tx + (.44 if a % 2 else -.44), ty + (.44 if a > 1 else -.44), 1.6)], .045, metal)
    for i in range(26):
        a = TAU * i / 26
        st.box("stave", (.175, .05, 1.55), (tx + .70 * math.cos(a), ty + .70 * math.sin(a), 2.42), wood, .012, (0, 0, a + math.pi / 2))
    for z in (1.85, 2.4, 2.95):
        st.lathe("hoop", [(.725, z - .02), (.742, z - .02), (.742, z + .02), (.725, z + .02)], metal, 40).location = (tx, ty, 0)
    st.lathe("tanktop", [(0, 3.72), (.80, 3.18), (.80, 3.14), (0, 3.14)], metal, 40).location = (tx, ty, 0)
    st.box("vent", (.9, .7, .75), (.55, 1.55, .38), metal, .03)
    for i in range(6):
        st.box("slat", (.80, .03, .06), (.55, 1.18, .16 + i * .10), con, 0, (.5, 0, 0))
    st.tube("aerial", [(-2.7, 1.7, 0), (-2.7, 1.7, 1.6), (-2.7, 1.7, 3.2)], .028, metal)
    for i in range(6):
        st.tube("rod", [(-3.1 + i * .02, 1.7, 2.35 + i * .15), (-2.7, 1.7, 2.35 + i * .15), (-2.3 - i * .02, 1.7, 2.35 + i * .15)], .012, metal)
    aurora(ctx, ((.24, 1, .46), (.40, .75, .60), (1, .14, .30)), 88, 11, 46, 4, .62, 21, 84)
    sky = st.light("SUN", (1, 9, 10), (0, 0, 0), .4, (.40, 1, .66), .5)
    fill = st.light("AREA", (-4.0, -6.0, 4.8), (.3, -1, .8), 130, (.66, .92, .90), 3)
    fill.visible_glossy = False
    town = st.light("AREA", (0, 6, 2.5), (0, 0, 1), 260, (1, .62, .32), 6)
    town.visible_glossy = False
    for f in range(0, F + 3, 3):                           # the city's own light dies, the sky takes over
        u = st.smooth((f / fps - 1.0) / 2.3)
        town.data.energy, sky.data.energy = 260 * (1 - u), .45 + 1.1 * u
        town.data.keyframe_insert("energy", frame=f)
        sky.data.keyframe_insert("energy", frame=f)
    st.camera((-.5, -8.0, 2.6), (.12, 2, 2.55), ctx.move, ctx.amount, F, 29, (.5, 8, 3), 6)
    st.grade((.012, .040, .046), 24, 110, .40, .5, 1.0, .35)


ALL = (aurora_camp, observatory, sun_storm, telegraph_office, aurora_town, city_blackout)
EMBER = ((1, .72, .46), (1, .42, .36), 1.0)
ROOM = ((1, .82, .62), (.55, .74, 1), .9)
COLD = ((.70, .95, .88), (.40, .95, .70), 1.0)
SETS = {
    "aurora_camp": dict(hero=(1.05, .1, 1.35), at=(-1.10, -2.5, None), scale=.80, yaw=28, look=(1.0, .4, 1.2), outfit="none", act="amazed", cam=((-.5, -8.4, 2.1), (.15, 1, 2.35), 30), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=EMBER),
    "observatory": dict(hero=(1.02, .35, 2.3), at=(-1.10, -2.3, 0), scale=.82, yaw=30, look=(1.0, .6, 2.6), outfit="none", act="point", cam=((-.4, -7.4, 2.3), (.15, 1, 2.35), 30), calm=.35, front=dict(at=(-.75, -2.8, 0), yaw=0), light=ROOM),
    "sun_storm": dict(hero=(.75, 5, 3.3), at=(-1.15, -2.5, None), scale=.80, yaw=26, look=(1.0, 3, 3.6), outfit="none", act="amazed", cam=((-.4, -8.4, 2.2), (.1, 0, 2.45), 32), calm=.35, front=dict(at=(-.8, -2.9, None), yaw=0), light=EMBER),
    "telegraph_office": dict(hero=(1.25, 1.1, 1.75), at=(-1.05, -1.5, 0), scale=.84, yaw=32, look=(1.0, 1.0, 1.5), outfit="none", act="lean_in", cam=((-.4, -7.0, 2.4), (.15, 1, 2.35), 31), calm=.35, front=dict(at=(-.75, -2.1, 0), yaw=0), light=ROOM),
    "aurora_town": dict(hero=(1.25, .2, 2.2), at=(-1.10, -2.6, None), scale=.80, yaw=26, look=(1.4, 3, 4.0), outfit="none", act="amazed", cam=((-.5, -8.2, 2.0), (.12, 2, 2.45), 30), calm=.35, front=dict(at=(-.85, -3.2, None), yaw=0), light=EMBER),
    "city_blackout": dict(hero=(.7, 6, 3.0), at=(-1.10, -2.3, 0), scale=.80, yaw=30, look=(1.2, 9, 4.0), outfit="none", act="amazed", cam=((-.5, -8.0, 2.6), (.12, 2, 2.55), 29), calm=.35, front=dict(at=(-.85, -2.9, 0), yaw=0), light=COLD),
}
