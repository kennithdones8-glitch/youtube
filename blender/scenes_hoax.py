"""The Great Moon Hoax, 1835: the news in the street, the Moon as the paper told it, the giant telescope, the office, the joker's desk, and the real Moon."""
import math
import random

import bpy
from mathutils import Vector, noise

import dressing as dr
import scenes_astrocat as ac
import scenes_boston as boston
import scenes_ghost as gs
import scenes_sky as sky
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau


def _fur(name, dark, light, k=1.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    hair = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, 1, .25)}).outputs[0], "Scale": 60 * k, "Detail": 5}).outputs[0]
    n.link(n.ramp(hair, [(.30, dark), (.72, light)]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Sheen Weight"].default_value, b.inputs["Sheen Roughness"].default_value = .65, .5, .4
    n.link(n.add("ShaderNodeBump", {"Height": hair, "Strength": .6, "Distance": .015}).outputs[0], b.inputs["Normal"])
    return m


def _skin(name, v, f, mat, parent, vox=.016, sm=8):
    """One soft body grown over many simple shapes."""
    o = st.mesh_obj(name, v, f, mat, True, parent)
    q = o.modifiers.new("r", "REMESH")
    q.mode, q.voxel_size, q.use_smooth_shade = "VOXEL", vox, True
    q = o.modifiers.new("s", "SMOOTH")
    q.factor, q.iterations = .5, sm
    return o


def _eyes(parent, y, z, dx, r, seed=0):
    dark = st.surface("beady", (.004, .003, .003), (.010, .008, .007), (.03, .06), 3, 0)
    for s in (-1, 1):
        dr.ball("eye", r, dark, (s * dx, y, z), parent, 1, 18)
        dr.ball("glint", r * .28, st.glow("glint", (1, 1, 1), 4), (s * dx + r * .3, y - r * .88, z + r * .38), parent, 1, 8)


def _beaver(ctx, loc, yaw, k=1.0, seed=0, baby=False, walk=0.0):
    """A beaver on two feet, as the paper told it: no tail, and carrying its young in its arms."""
    B, L = ac._blob, ac._limb
    g = st.empty("beaver", loc)
    g.scale, g.rotation_euler = (k, k, k), (0, 0, yaw)
    fur, pale = _fur("beaverfur", (.075, .036, .016), (.270, .145, .070)), _fur("beaverpale", (.20, .125, .070), (.46, .33, .21))
    v, f = [], []
    B(v, f, (0, .02, .42), (.215, .200, .27))
    B(v, f, (0, -.01, .68), (.150, .140, .16))
    B(v, f, (0, -.03, .90), (.145, .150, .130))
    B(v, f, (0, -.150, .865), (.090, .085, .068))
    for s in (-1, 1):
        B(v, f, (s * .070, -.120, .860), (.062, .062, .058))
        B(v, f, (s * .115, .015, 1.005), (.042, .022, .042))
        if baby:
            L(v, f, [(s * .155, -.02, .70), (s * .225, -.13, .56), (s * .07, -.225, .54)], [.055, .050, .040])
        else:
            L(v, f, [(s * .155, -.02, .70), (s * .245, -.08, .55), (s * .195, -.20, .50)], [.055, .048, .036])
    _skin("body", v, f, fur, g)
    v, f = [], []
    B(v, f, (0, -.105, .44), (.135, .105, .20))
    _skin("belly", v, f, pale, g, .018)
    dr.ball("nose", .030, st.surface("wetnose", (.010, .008, .008), (.030, .022, .020), (.1, .2)), (0, -.236, .900), g, .8, 16)
    _eyes(g, -.150, .945, .066, .0205)
    for s in (-1, 1):                                      # those teeth
        st.box("tooth", (.026, .014, .052), (s * .0145, -.218, .806), st.surface("tooth", (.62, .52, .32), (.82, .73, .52), (.2, .35), 4, .1), .004, parent=g)
    feet = []
    for s in (-1, 1):
        e = st.empty("leg", (s * .105, 0, .26), g)
        v, f = [], []
        L(v, f, [(0, 0, 0), (s * .01, -.01, -.19)], [.085, .060])
        B(v, f, (s * .015, -.075, -.225), (.066, .125, .034))
        _skin("foot", v, f, fur, e, .015)
        feet.append(e)
    if baby:
        _pup(g, (0, -.235, .60))
    ph = seed * 1.7
    for fr in range(0, ctx.frames + 2, 2):
        t = fr / ctx.fps
        a = t * 5.2 + ph if walk else 0
        for i, e in enumerate(feet):
            e.rotation_euler = (.55 * math.sin(a + math.pi * i) if walk else 0, 0, 0)
            e.keyframe_insert("rotation_euler", frame=fr)
        g.rotation_euler = (.03 * math.sin(t * 1.4 + ph), .085 * math.sin(a) if walk else .035 * math.sin(t * 1.7 + ph), yaw)
        d = walk * t
        g.location = (loc[0] + d * math.sin(yaw), loc[1] - d * math.cos(yaw), loc[2] + (.022 * abs(math.cos(a)) if walk else 0))
        g.keyframe_insert("rotation_euler", frame=fr)
        g.keyframe_insert("location", frame=fr)
    return g


def _pup(parent, loc):
    B = ac._blob
    e = st.empty("pup", loc, parent)
    v, f = [], []
    B(v, f, (0, 0, 0), (.078, .070, .095))
    B(v, f, (0, -.015, .115), (.066, .066, .058))
    B(v, f, (0, -.065, .098), (.038, .036, .030))
    for s in (-1, 1):
        B(v, f, (s * .052, 0, .163), (.019, .011, .019))
    _skin("pup", v, f, _fur("beaverpale", (0, 0, 0), (0, 0, 0)), e, .009, 5)
    dr.ball("nose", .013, st.surface("wetnose", (0, 0, 0), (0, 0, 0)), (0, -.103, .112), e, .8, 12)
    _eyes(e, -.066, .135, .030, .0095)
    return e


def _unicorn(ctx, loc, yaw, k=1.0, seed=0):
    """The paper's blue goat with a single horn."""
    B, L = ac._blob, ac._limb
    g = st.empty("unicorn", loc)
    g.scale, g.rotation_euler = (k, k, k), (0, 0, yaw)
    fur, hoof, horn = _fur("bluegoat", (.095, .130, .185), (.30, .37, .47), .8), st.surface("hoof", (.018, .015, .014), (.05, .042, .038), (.4, .6)), st.surface("ivory", (.52, .44, .30), (.80, .73, .56), (.25, .4), 5, .3)
    v, f = [], []
    B(v, f, (0, .28, .78), (.185, .25, .200))
    B(v, f, (0, -.12, .80), (.180, .26, .205))
    for s in (-1, 1):
        for y, b in ((-.26, 1), (.42, -1)):
            L(v, f, [(s * .10, y, .72), (s * .105, y + .03 * b, .40), (s * .105, y, .08)], [.085, .046, .034])
    L(v, f, [(0, .50, .88), (0, .60, .92), (0, .64, .84)], [.045, .042, .025])
    _skin("body", v, f, fur, g, .020)
    for s in (-1, 1):
        for y in (-.26, .42):
            st.lathe("hoof", [(0, 0), (.044, 0), (.038, .085), (0, .085)], hoof, 16, g).location = (s * .105, y, 0)
    h = st.empty("neck", (0, -.30, .88), g)
    v, f = [], []
    L(v, f, [(0, .05, -.05), (0, -.09, .22), (0, -.14, .38)], [.125, .090, .075])
    B(v, f, (0, -.20, .43), (.078, .130, .088), .35)
    B(v, f, (0, -.315, .375), (.048, .070, .048), .35)
    for s in (-1, 1):
        B(v, f, (s * .105, -.13, .475), (.062, .022, .030))
    L(v, f, [(0, -.30, .335), (0, -.295, .27), (0, -.28, .215)], [.032, .024, .010])
    _skin("head", v, f, fur, h, .012)
    pts = [(0, -.235 - .26 * u, .505 + .46 * u) for u in [i / 12 for i in range(13)]]
    st.tube("horn", pts, .030, horn, h, lambda u: 1.05 - .95 * u)
    st.tube("twist", [(.030 * (1 - u) * math.cos(u * 34), -.235 - .26 * u + .026 * (1 - u) * math.sin(u * 34), .505 + .46 * u + .014 * (1 - u) * math.sin(u * 34)) for u in [i / 90 for i in range(86)]], .0055, st.surface("ivoryline", (.30, .23, .13), (.46, .37, .23)), h)
    _eyes(h, -.232, .468, .068, .0175)
    for fr in range(0, ctx.frames + 3, 3):
        t = fr / ctx.fps
        h.rotation_euler = (.10 * math.sin(t * .9 + seed), 0, .22 * math.sin(t * .55 + seed * 2))
        h.keyframe_insert("rotation_euler", frame=fr)
    return g


def _batman(ctx, path, k=1.0, seed=0, ground=False):
    """One of the paper's 'innocent and happy' winged people. path(t) -> (x, y, z, yaw)."""
    B, L = ac._blob, ac._limb
    g = st.empty("batfolk", path(0)[:3])
    g.scale = (k, k, k)
    fur, face = _fur("copperfur", (.150, .062, .024), (.46, .225, .095)), st.surface("batface", (.33, .20, .115), (.52, .35, .22), (.5, .7), 5, .2)
    m, n, b = st.material("membrane")
    v_ = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 5, "Detail": 6}).outputs[0]
    c_ = n.ramp(v_, [(.35, (.120, .040, .035)), (.65, (.330, .130, .090))])
    n.link(n.add("ShaderNodeMixShader", {0: .5, 1: n.add("ShaderNodeBsdfDiffuse", {"Color": c_}).outputs[0], 2: n.add("ShaderNodeBsdfTranslucent", {"Color": c_}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    v, f = [], []
    B(v, f, (0, 0, .62), (.115, .085, .17))
    B(v, f, (0, 0, .42), (.100, .080, .10))
    B(v, f, (0, -.005, .96), (.098, .100, .115))
    L(v, f, [(0, 0, .74), (0, 0, .86)], [.055, .050])
    for s in (-1, 1):
        L(v, f, [(s * .055, 0, .40), (s * .070, -.03 if ground else .06, .22), (s * .065, 0 if ground else .20, .04)], [.062, .046, .032])
        B(v, f, (s * .067, -.04 if ground else .19, .025), (.034, .070, .024))
        L(v, f, [(s * .115, 0, .73), (s * .20, -.05, .58), (s * .16, -.17, .52)], [.042, .035, .028])
        L(v, f, [(s * .070, .0, 1.045), (s * .105, .005, 1.125)], [.030, .008])
    _skin("body", v, f, fur, g, .0135)
    q = dr.ball("face", .082, face, (0, -.040, .950), g, 1.05, 24)
    q.scale = (1, .85, 1.05)
    dr.ball("nose", .014, face, (0, -.113, .940), g, 1, 12)
    _eyes(g, -.100, .972, .034, .0135)
    st.tube("smile", [(-.032, -.098, .915), (-.015, -.108, .904), (0, -.110, .901), (.015, -.108, .904), (.032, -.098, .915)], .0035, st.surface("smile", (.10, .03, .02), (.16, .05, .04)), g)
    W = []
    for s in (-1, 1):
        w = st.empty("wing", (s * .07, .06, .76), g)
        tips = [(s * .30, 0, .30), (s * .86, .04, .40), (s * .98, .06, .02), (s * .72, .05, -.30), (s * .36, .03, -.42)]
        for p in tips[1:]:
            st.tube("bone", [tips[0], tuple((Vector(tips[0]) + Vector(p)) / 2 + Vector((0, -.02, .02))), p], .011, fur, w, lambda u: 1.2 - .7 * u)
        st.tube("bone", [(0, 0, 0), (s * .17, -.02, .18), tips[0]], .020, fur, w)
        edge = []
        ring = tips[1:] + [(0, 0, -.30)]
        for p, q_ in zip(ring, ring[1:]):                  # scalloped hem
            for i in range(8):
                u = i / 8
                a = Vector(p).lerp(Vector(q_), u)
                edge.append(tuple(a + (Vector(tips[0]) - a) * .20 * math.sin(math.pi * u)))
        edge.append(ring[-1])
        v = [tips[0], *edge, (0, 0, 0)]
        st.mesh_obj("membrane", v, [(0, i, i + 1) for i in range(1, len(v) - 1)], m, False, w)
        W.append((w, s))
    for fr in range(0, ctx.frames + 2, 2):
        t = fr / ctx.fps
        for w, s in W:
            a = (.10 + .10 * math.sin(t * 1.6 + seed)) if ground else (.10 + .62 * math.sin(t * 5.4 + seed))
            w.rotation_euler = (0, -s * a, s * (.55 if ground else .10))
            w.keyframe_insert("rotation_euler", frame=fr)
        x, y, z, yaw = path(t)
        g.location = (x, y, z + (0 if ground else -.05 * k * math.sin(t * 5.4 + seed)))
        g.rotation_euler = (0 if ground else .55, .06 * math.sin(t * 1.3 + seed), yaw)
        g.keyframe_insert("location", frame=fr)
        g.keyframe_insert("rotation_euler", frame=fr)
    return g


def _crystal(x, y, z, h, r, seed, lean=(0, 0)):
    """An amethyst obelisk: six-sided, faceted, with light caught deep inside."""
    m, n, b = st.material("amethyst")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    s = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.6, "Detail": 8, "Distortion": 1.2}).outputs[0]
    n.link(n.ramp(s, [(.30, (.070, .012, .150)), (.55, (.260, .070, .480)), (.72, (.620, .380, .860))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value = .10, 1
    n.link(n.ramp(s, [(.30, (.10, .01, .26)), (.7, (.65, .26, 1))]), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = .34
    R = random.Random(seed)
    v, k = [], 6
    for q, zz in ((1.0, -.3), (.92, h * .80)):
        v += [(r * q * math.cos(TAU * i / k), r * q * math.sin(TAU * i / k), zz + (R.uniform(-.06, .06) * h if zz > 0 else 0)) for i in range(k)]
    v.append((R.uniform(-.2, .2) * r, 0, h))
    o = st.mesh_obj("crystal", v, [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [(k + i, k + (i + 1) % k, 2 * k) for i in range(k)], m, False)
    o.location, o.rotation_euler = (x, y, z), (lean[0], lean[1], R.uniform(0, 3))
    o.modifiers.new("b", "BEVEL").width = .02
    return o


def _moonpalm(seed, leaf, bark):
    """A tall, feathery tree nobody has ever seen."""
    r = random.Random(seed)
    v, f, mi = [], [], []

    def tri(a, b, c):
        k = len(v)
        v.extend((a, b, c))
        f.append((k, k + 1, k + 2))
    H = 2.6 + .8 * r.random()
    top = Vector((.3 * r.uniform(-1, 1), 0, H))
    for i in range(15):
        a, up = TAU * i / 15 + r.uniform(-.2, .2), r.uniform(.2, 1.0)
        L = r.uniform(1.1, 1.6)
        d, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        P = [top + d * L * u + Vector((0, 0, up * u - 1.25 * u * u)) for u in [j / 16 for j in range(17)]]
        for j, (p, q) in enumerate(zip(P, P[1:])):
            w = .30 * math.sin(math.pi * min(1, (j + 1.4) / 17)) ** .7
            for s in (-1, 1):
                tri(p, q, p.lerp(q, .8) + side * s * w - Vector((0, 0, w * .45)))
    o = st.mesh_obj("palm", v, f, leaf, False)
    t = st.tube("trunk", [(0, 0, -.2), (top.x * .3, 0, H * .5), tuple(top)], .085, bark, o, lambda u: 1.3 - .6 * u)
    return o


def moon_valley(ctx):
    """The Moon as the newspaper told it: woods, a river, purple crystals. show=beavers: beavers walking on two feet and blue unicorns. bats: winged people over a sapphire temple."""
    bats, F, fps, r = ctx.p.get("show", "beavers") == "bats", ctx.frames, ctx.fps, random.Random(1835)
    st.world_stars(1.5, (.030, .036, .090) if not bats else (.060, .030, .085))
    sun._earth((-3.2, 60, 32) if bats else (9.6, 60, 31), 6.2, F, fps)
    # a glow of imagined air along the horizon
    m, n, b = st.material("moonair")
    z = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Object"]}).outputs[2]
    n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeEmission", {"Color": (1, .50, .42, 1) if bats else (.38, .66, 1, 1), "Strength": n.math("MULTIPLY", .62, n.math("POWER", 2.718, n.math("DIVIDE", z, -9.0)))}).outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    st.mesh_obj("air", [(-120, 57, 0), (120, 57, 0), (120, 57, 60), (-120, 57, 60)], [(0, 1, 2, 3)], m, False)
    river = lambda y: 1.1 + 1.9 * math.sin(y * .24 + 1.0) + .05 * y

    def gz(x, y):
        d = abs(x - river(y)) / (.75 + .035 * max(0, y))
        bank = -.42 * math.exp(-d ** 4) if y > 3.0 else -.42 * math.exp(-d ** 4) * st.smooth((y - 1.8) / 1.2)
        rim = 9.5 * st.smooth((math.hypot(x * .8, y - 12) - 22) / 16) * (.75 + .5 * noise.noise(Vector((x * .09, y * .09, 2)))) if y > 8 else 0
        crat = 0
        for cx, cy, cr in ((-5.5, 14, 2.2), (6.5, 19, 2.8), (-2.6, 5.4, .9)):
            q = math.hypot(x - cx, y - cy) / cr
            crat += .30 * cr * (math.exp(-((q - 1) / .20) ** 2) * .55 - math.exp(-q ** 4 * 1.2) * .55)
        return .05 * st.fbm(x, y, 1.1, 5, 3) + bank + rim + crat * min(1, max(0, (y - 2) / 2))
    g_, n, b = st.material("moss")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    s = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .8, "Detail": 10, "Roughness": .65}).outputs[0]
    moss = n.ramp(a, [(.32, (.020, .050, .034)), (.52, (.055, .120, .062)), (.72, (.190, .210, .105))])
    rocky = n.ramp(a, [(.3, (.085, .075, .105)), (.7, (.290, .265, .310))])
    n.link(n.add("ShaderNodeMix", {0: n.add("ShaderNodeMapRange", {"Value": n.math("ADD", s, n.math("MULTIPLY", a, 1.6)), "From Min": 1.1, "From Max": 2.2}).outputs[0], 6: moss, 7: rocky}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .9
    n.link(n.add("ShaderNodeBump", {"Height": n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 14, "Detail": 7}).outputs[0], "Strength": .7, "Distance": .06}).outputs[0], b.inputs["Normal"])
    st.terrain("valley", 92, 360, gz, g_, (0, 34))
    w, n, b = st.material("moonriver")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.010, .055, .090, 1), .04
    q = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "W": 0.0, "Scale": 3.0, "Detail": 5}, noise_dimensions="4D")
    for f in (0, F):
        q.inputs["W"].default_value = 1.2 * f / fps
        q.inputs["W"].keyframe_insert("default_value", frame=f)
    n.link(n.add("ShaderNodeBump", {"Height": q.outputs[0], "Strength": .3, "Distance": .06}).outputs[0], b.inputs["Normal"])
    st.box("river", (30, 36, .01), (0, 21, -.19), w, 0)
    # crystals, trees, flowers
    for i, (x, y, h, k) in enumerate(((4.6, 7.0, 3.1, .42), (5.3, 7.7, 2.1, .34), (4.0, 7.8, 1.5, .28), (-4.9, 8.6, 3.8, .50), (-4.1, 9.3, 2.3, .36), (-5.7, 9.4, 2.0, .34), (3.0, 15.0, 4.8, .62), (3.9, 15.8, 3.2, .5), (-1.4, 21, 6.0, .8), (-.2, 22, 4.0, .6), (3.35, 2.1, .62, .13), (3.60, 2.35, .42, .10), (-3.2, 3.1, .75, .15), (-3.0, 3.4, .45, .10))):
        _crystal(x, y, gz(x, y), h, k, i, (r.uniform(-.12, .12), r.uniform(-.14, .14)))
    leaf = [st.surface("moonleaf%d" % i, a_, b_, (.5, .75), 3, .2) for i, (a_, b_) in enumerate((((.010, .060, .055), (.045, .190, .150)), ((.060, .030, .085), (.185, .095, .235))))]
    bark = st.surface("moonbark", (.085, .060, .070), (.225, .170, .180), (.8, .95), 4, .6, 12)
    kinds = [_moonpalm(i, leaf[i % 2], bark) for i in range(4)]
    spots = [(-3.7, 6.0, 1.05), (5.9, 5.2, 1.05), (-6.4, 7.4, 1.3), (6.9, 9.4, 1.3), (-3.2, 12.2, 1.2)] + [(r.choice((-1, 1)) * r.uniform(4.5, 15), r.uniform(11, 30), r.uniform(1.1, 1.7)) for _ in range(34)]
    for i, (x, y, k) in enumerate(spots):
        if abs(x - river(y)) < 1.5:
            continue
        o = kinds[i % 4]
        c = dr.copy(o, (x, y, gz(x, y)), (0, 0, r.uniform(0, 6)), k)
        for ch in o.children:
            dr.copy(ch, (0, 0, 0), parent=c)
    for o in kinds:
        for ch in o.children:
            ch.parent = None
            dr.hide(ch)
        dr.hide(o)
    poppy, stem = [st.surface("moonpoppy%d" % i, a_, b_, (.5, .7), 8, .2) for i, (a_, b_) in enumerate((((.42, .030, .035), (.74, .090, .070)), ((.55, .20, .42), (.84, .46, .68))))], st.surface("moonstem", (.02, .06, .04), (.05, .14, .08))
    bloom = []
    for i in range(2):
        v, f = [], []
        for p in range(6):
            a = TAU * p / 6
            k = len(v)
            v += [(0, 0, 0), (.055 * math.cos(a - .5), .055 * math.sin(a - .5), .035), (.095 * math.cos(a), .095 * math.sin(a), .055), (.055 * math.cos(a + .5), .055 * math.sin(a + .5), .035)]
            f.append((k, k + 1, k + 2, k + 3))
        bloom.append(st.mesh_obj("bloom", v, f, poppy[i], False))
        dr.hide(bloom[-1])
    for i in range(150):
        x, y = r.uniform(-6, 7.5), r.uniform(-1.2, 13)
        if abs(x - river(y)) < 1.1 or (-2.2 < x < .2 and y < -.4):
            continue
        h, z = r.uniform(.14, .34), gz(x, y)
        st.tube("stem", [(x, y, z), (x + .02, y, z + h * .5), (x, y, z + h)], .006, stem)
        dr.copy(bloom[i % 2], (x, y, z + h), (r.uniform(-.4, .4), r.uniform(-.4, .4), r.uniform(0, 6)), r.uniform(.8, 1.5))
    if bats:
        # the temple: sapphire pillars, golden roof
        blue, gold = st.surface("sapphire", (.010, .040, .210), (.045, .150, .520), (.05, .12), 1.6, .05), st.bronze("templegold", .0, 5)
        X, Y = 1.9, 8.4
        Z = .05
        for i, q in enumerate((2.35, 2.15, 1.95)):
            st.lathe("step", [(0, 0), (q, 0), (q, .16), (0, .16)], st.surface("templestone", (.32, .32, .38), (.56, .55, .62), (.3, .5), 1.5, .2), 64).location = (X, Y, Z + i * .16 - .1)
        for i in range(10):
            a = TAU * i / 10
            p = (X + 1.62 * math.cos(a), Y + 1.62 * math.sin(a), Z + .38)
            st.lathe("pillar", [(.20, 0), (.20, .10), (.145, .16), (.125, 1.2), (.120, 2.1), (.18, 2.22), (.20, 2.34), (0, 2.34)], blue, 30).location = p
        st.lathe("ringbeam", [(1.40, 0), (1.86, 0), (1.92, .16), (1.86, .30), (1.40, .30)], gold, 72).location = (X, Y, Z + 2.72)
        st.lathe("dome", [(1.84, 0), (1.74, .45), (1.42, .92), (.90, 1.26), (.30, 1.42), (.14, 1.60), (.10, 2.0), (0, 2.25)], gold, 72).location = (X, Y, Z + 3.02)
        dr.ball("heart", .42, st.glow("heartfire", (1, .58, .22), 5), (X, Y, Z + 1.1), None, 1, 24)
        st.light("POINT", (X, Y, Z + 1.4), (0, 0, 0), 420, (1, .62, .30), .4)
        circ = lambda cx, cy, cz, R, w_, ph, ry=.55: (lambda t: (cx + R * math.cos(w_ * t + ph), cy + ry * R * math.sin(w_ * t + ph), cz + .28 * math.sin(t * .9 + ph), math.atan2(-R * w_ * math.sin(w_ * t + ph), -ry * R * w_ * math.cos(w_ * t + ph))))
        _batman(ctx, circ(1.5, 5.4, 4.0, 2.1, .50, .5), 1.25, 0)
        _batman(ctx, circ(1.6, 7.6, 6.2, 2.9, -.42, 2.4), 1.2, 2)
        _batman(ctx, circ(-1.8, 9.5, 5.2, 2.0, .46, 4.0), 1.15, 4)
        _batman(ctx, circ(3.4, 12, 7.6, 3.2, .36, 1.2), 1.2, 1)
        _batman(ctx, lambda t: (3.45, 2.6, gz(3.45, 2.6), -.45 + .1 * math.sin(t)), 1.25, 3, True)
    else:
        _beaver(ctx, (.95, 1.75, gz(.95, 1.75)), -.10, 1.32, 0, True, 0)
        _beaver(ctx, (3.55, 4.1, gz(3.4, 3.6)), -.75, 1.22, 1, False, .22)
        _beaver(ctx, (-1.7, 6.4, gz(-1.7, 6.2)), .55, 1.18, 2, False, .20)
        _beaver(ctx, (2.35, 1.05, gz(2.35, 1.05)), -.45, .70, 3, False, 0)
        _unicorn(ctx, (4.6, 5.8, gz(4.6, 5.8)), -.95, 1.45, 0)
        _unicorn(ctx, (-3.3, 7.8, gz(-3.3, 7.8)), .85, 1.35, 2)
        _unicorn(ctx, (.4, 13.0, gz(.4, 13)), 1.2, 1.4, 4)
    J = [(r.uniform(-5, 6), r.uniform(0, 11), r.uniform(.3, 3.4), r.uniform(0, 6)) for _ in range(46)]
    fly = st.glow("moonfly", (.62, 1, .78) if not bats else (1, .80, .52), 9)
    for x, y, z, p in J:
        o = dr.ball("fly", .013, fly, (x, y, z), None, 1, 8)
        for f in range(0, F + 10, 10):
            t = f / fps
            o.location = (x + .25 * math.sin(t * .8 + p), y, z + .20 * math.sin(t * 1.1 + p * 2))
            o.keyframe_insert("location", frame=f)
    st.light("SUN", (-5.5, -2.0, 4.6), (0, 3, 0), 2.1, (1, .80, .66) if bats else (.92, .92, 1), .03)
    st.light("AREA", (-3.8, -4.8, 4.8), (.6, .8, .8), 250, (1, .84, .66), 2.6).visible_glossy = False
    st.light("AREA", (5.0, -2.0, 5.2), (1.6, 2.4, .8), 340, (.60, .72, 1), 2.8).visible_glossy = False
    st.light("AREA", (2, 12, 9), (1, 4, 1), 620, (.66, .56, 1), 5).visible_glossy = False
    st.camera((-.5, -8.2, 2.1), (.20, 2, 2.75 if bats else 2.45), ctx.move, ctx.amount, F, 29, (1.5, 2.6, 1.4), 7)
    st.grade(bloom=.48, threshold=1.0, exposure=.22)


def _paper(name="newsprint"):
    return st.surface(name, (.44, .41, .33), (.68, .65, .55), (.85, .95), 2.4, .2, 24)


def _newspaper(loc, rot, k=1.0, parent=None, big=False):
    """The Sun, 25 August 1835, with its real headline."""
    e = st.empty("newspaper", loc, parent)
    e.rotation_euler, e.scale = rot, (k, k, k)
    ink = st.surface("newsink", (.012, .011, .010), (.040, .037, .034), (.7, .9))
    st.box("sheet", (.62, .012, .86), (0, 0, 0), _paper(), .002, parent=e)
    y = -.0085
    wow._text("The Sun", .115, ink, (0, y, .345), parent=e, extrude=.0008)
    st.box("rule", (.56, .002, .005), (0, y, .285), ink, 0, parent=e)
    if big:
        for i, t in enumerate(("GREAT", "ASTRONOMICAL", "DISCOVERIES")):
            wow._text(t, .062, ink, (0, y, .240 - .066 * i), parent=e, extrude=.0008)
        z0 = .055
        for i, (x, z, q) in enumerate(((0, -.03, .075),)):
            o = st.lathe("moonpic", [(0, 0), (q, 0), (q, .001), (0, .001)], ink, 30, e)
            o.location, o.rotation_euler = (x, y, z), (math.pi / 2, 0, 0)
        rows = range(11)
    else:
        wow._text("ASTRONOMICAL", .058, ink, (0, y, .235), parent=e, extrude=.0008)
        wow._text("DISCOVERIES", .058, ink, (0, y, .175), parent=e, extrude=.0008)
        z0, rows = .12, range(15)
    for c in range(3):
        for i in rows:
            z = (-.13 if big else z0) - i * (.026 if big else .034)
            st.box("line", (.165 if (i + c) % 5 else .105, .001, .008), (-.19 + .19 * c, y, z), ink, 0, parent=e)
    return e


def news_street(ctx):
    """New York, August 1835: a newsboy on a crate, and a street full of people who cannot stop reading."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(25)
    sky._daysky((.050, .190, .520), (.74, .84, .96), .85, .42)
    st.box("street", (40, 60, .1), (0, 20, -.05), boston._cobbles(), 0)
    walk = dr.blocks("flag", (.12, .112, .100), (.275, .260, .230), (.05, .046, .042), (1.0, 1.0, 1.0), 1.0, .5, (.6, .85))
    for s in (-1, 1):
        st.box("pavement", (1.3, 50, .16), (s * 4.6, 18, .06), walk, .02)
        y = 1.4
        for i in range(6):
            w = r.uniform(3.6, 4.6)
            boston._tenement(s * 5.25, y + w / 2, w, r.uniform(5.4, 7.6), -s * math.pi / 2, i * 2 + (s > 0) + 10, lit=.12)
            y += w
    boston._tenement(.2, 27, 7.0, 7.4, 0, 77, lit=.15)
    wood, iron, gold = gs._wood("signwood", (.040, .021, .011), (.120, .066, .034)), st.surface("streetiron", (.012, .012, .013), (.045, .045, .046), (.45, .65), 4, .3, metallic=.5), st.surface("signgold", (.46, .30, .06), (.78, .57, .16), (.3, .45), 5, .1)
    # the newspaper's sign, hanging over the street
    e = st.empty("sign", (3.95, 6.0, 4.55))
    st.tube("bracket", [(5.0, 6.0, 4.62), (4.4, 6.0, 4.62), (2.75, 6.0, 4.62)], .035, iron)
    st.box("board", (1.9, .10, 1.0), (-.25, 0, -.65), wood, .03, parent=e)
    for x in (-1.0, .5):
        st.tube("chain", [(x, 0, .06), (x, 0, -.05), (x, 0, -.17)], .014, iron, e)
    wow._text("THE SUN", .40, gold, (-.25, -.06, -.66), parent=e, extrude=.012)
    dr.swing(e, ctx, .05, 1.1, 0, 0)
    # the boy on his crate
    M = sun._folk()
    X, Y = 1.55, 1.1
    for i in range(4):
        st.box("crate", (.92, .72, .13), (X, Y, .08 + i * .15), wood, .015)
    st.box("cratetop", (.96, .76, .04), (X, Y, .62), wood, .01)
    vest, cap = st.surface("boyvest", (.075, .042, .022), (.175, .105, .058), (.85, .95), 2.5, .4, 26), st.surface("boycap", (.055, .055, .050), (.140, .138, .125), (.8, .95), 5, .5)
    b, hands = sun._man((X, Y, .64), -.10, vest, M["pants"], M["skin"], cap, .86, ((2.75, .15), (.55, 1.1)))
    q = _newspaper((0, -.06, -.52), (math.pi, 0, 0), 1.35, hands[0], True)
    q.rotation_euler = (2.55, 0, 0)
    _newspaper((.02, -.12, -.30), (1.0, 0, .15), .80, hands[1])
    for f in range(0, F + 2, 2):
        t = f / fps
        b.rotation_euler = (0, .05 * math.sin(t * 3.4), -.10 + .22 * math.sin(t * 1.7))
        b.location = (X, Y, .64 + .03 * abs(math.sin(t * 3.4)))
        b.keyframe_insert("rotation_euler", frame=f)
        b.keyframe_insert("location", frame=f)
    st.box("stack", (.62, .46, .42), (2.75, .75, .21), _paper(), .02)
    st.box("string", (.03, .475, .43), (2.75, .75, .21), vest, 0)
    _newspaper((2.75, .74, .43), (-math.pi / 2, 0, .1), .70)
    # readers, noses in their papers
    folk = ((.15, 3.1, .35), (2.75, 3.0, -.35), (3.55, 2.2, -.75), (-2.5, 3.5, .7), (-3.1, 5.4, 1.0), (1.15, 5.2, .1), (2.3, 6.0, -.3), (-.8, 6.6, .3), (3.4, 7.6, -.6), (-2.2, 8.4, .5), (.6, 9.4, 0))
    for i, (x, y, a) in enumerate(folk):
        if i in (0, 5, 8):
            g = gs._lady((x, y, 0), a, 1.0, ((.10, .16, .24), (.26, .12, .06), (.10, .20, .12))[i % 3])
            p = _newspaper((0, -.34, 1.18), (-.35, 0, 0), .72, g)
        else:
            g, h = sun._man((x, y, 0), a, M["coat"][i % 3], M["pants"], M["skin"], M["hat"], 1.05 + .04 * (i % 3), ((.75, .85), (.75, .85)), M["beard"] if i % 4 == 1 else None)
            p = _newspaper((0, -.50, 1.22), (-.35, 0, 0), .75, g)
        dr.swing(g, ctx, .06, 1.0 + .1 * (i % 4), i, 2, base=a)
    for i, y in enumerate((4.6, 11.5)):
        for s in (-1, 1):
            st.tube("lamp", [(s * 3.85, y, 0), (s * 3.85, y, 1.6), (s * 3.85, y, 3.1)], .045, iron)
            st.lathe("lampbox", [(.09, 0), (.17, .32), (0, .33)], st.surface("lampglass", (.40, .42, .40), (.62, .64, .60), (.05, .1)), 6).location = (s * 3.85, y, 3.12)
            st.lathe("lamptop", [(.20, 0), (.05, .17), (0, .24)], iron, 6).location = (s * 3.85, y, 3.45)
    for i in range(9):                                     # loose sheets on the wind
        o = st.mesh_obj("loose", [((u / 6 - .5) * .5, (w_ / 4 - .5) * .66, .06 * math.sin(u * 1.1 + w_)) for w_ in range(5) for u in range(7)], [(a * 7 + c, a * 7 + c + 1, a * 7 + c + 8, a * 7 + c + 7) for a in range(4) for c in range(6)], _paper())
        x0, y0, z0, v = r.uniform(-5, 2), r.uniform(2, 9), r.uniform(1.6, 4.6), r.uniform(.6, 1.2)
        for f in range(0, F + 3, 3):
            t = f / fps
            o.location = (x0 + v * t, y0, z0 + .45 * math.sin(t * 1.3 + i))
            o.rotation_euler = (1.1 * math.sin(t * 1.1 + i), .9 * math.sin(t * .9 + 2 * i), t * .7 + i)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    st.light("SUN", (-4.5, -3.6, 5.2), (0, 3, 0), 3.1, (1, .84, .62), .02)
    st.light("AREA", (4.4, -4.8, 4.8), (1, .8, 1), 260, (.64, .80, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.20, 2, 2.70), ctx.move, ctx.amount, F, 29, (1.5, 1.2, 1.7), 6)
    st.grade((.86, .88, .92), 26, 110, .24, .5, 1.0, .06)


def giant_telescope(ctx):
    """The telescope the paper invented: a lens as wide as a house, on the Cape of Good Hope. time=night: aimed at the Moon. morning: the real astronomer enjoying the joke."""
    night, F, fps, r = ctx.p.get("time", "night") == "night", ctx.frames, ctx.fps, random.Random(24)
    grass = st.surface("capegrass", (.034, .048, .020), (.130, .140, .062), (.85, .97), .9, .8, 14)
    if night:
        st.world_stars(2.2, (.012, .020, .052))
        moon = dr.ball("moon", 3.0, _moonskin(), (-4.2, 46, 25.0), None, 1, 64)
        moon.visible_shadow = False
    else:
        sky._daysky((.050, .190, .520), (.80, .84, .92), .85, .40)
    st.terrain("ground", 110, 260, lambda x, y: .05 * st.fbm(x, y, 1.6, 5, 4) * min(1, abs(y + 2) / 3 + .3) + .5 * st.smooth((y - 14) / 20), grass, (0, 44))
    table = st.surface("tablerock", (.045, .042, .045) if night else (.120, .095, .080), (.120, .115, .125) if night else (.310, .255, .215), (.85, .97), .35, .8, 5)
    st.terrain("tablemountain", 130, 300, lambda x, y: -.5 + (11.5 + .5 * noise.noise(Vector((x * .2, y * .2, 5)))) * st.smooth((y - 50 + 2.6 * noise.noise(Vector((x * .22, 0, 3)))) / 7) * st.smooth((34 - abs(x + 2)) / 13) + 1.0 * st.smooth((y - 40) / 10) * (1 + noise.noise(Vector((x * .1, y * .1, 1)))), table, (0, 84))
    timber, iron, brass, tubem = gs._wood("scaffold", (.070, .040, .021), (.215, .130, .074)), st.surface("teleiron", (.016, .017, .019), (.060, .062, .066), (.4, .6), 4, .3, metallic=.6), st.bronze("telebrass", .03, 5), st.surface("teletube", (.045, .055, .060), (.120, .140, .150), (.35, .55), 1.2, .3, 12, metallic=.3)
    X, Y = 1.75, 9.5
    st.lathe("rail", [(3.25, 0), (3.40, 0), (3.40, .14), (3.25, .14), (3.25, 0)], iron, 90).location = (X, Y, .03)
    st.lathe("base", [(0, 0), (3.9, 0), (3.9, .08), (0, .08)], st.surface("gravel", (.14, .125, .105), (.31, .285, .245), (.85, .97), 6, .8, 30), 80).location = (X, Y, 0)
    turn = st.empty("turn", (X, Y, .20))
    turn.rotation_euler = (0, 0, .38)
    for f in range(0, F + 6, 6):
        turn.rotation_euler = (0, 0, .38 - (.05 if night else .02) * f / fps * .5)
        turn.keyframe_insert("rotation_euler", frame=f)
    top = {}
    for sx in (-1, 1):                                     # two great A-frames, laced together
        for sy in (-1, 1):
            a, b = Vector((sx * 2.05, sy * 2.35, 0)), Vector((sx * 1.55, sy * .25, 6.6))
            st.tube("mast", [tuple(a), tuple(a.lerp(b, .5)), tuple(b)], .095, timber, turn)
            for i in range(1, 9):
                p = a.lerp(b, i / 9)
                top[(sx, sy, i)] = p
            st.tube("wheel", [(a.x - .06, a.y, -.02), (a.x, a.y, -.02), (a.x + .06, a.y, -.02)], .20, iron, turn)
        for i in range(1, 9):
            p, q = top[(sx, -1, i)], top[(sx, 1, i)]
            st.tube("rung", [tuple(p), tuple(p.lerp(q, .5)), tuple(q)], .045, timber, turn)
            if i < 8:
                q = top[(sx, 1 if i % 2 else -1, i + 1)]
                p = top[(sx, -1 if i % 2 else 1, i)]
                st.tube("cross", [tuple(p), tuple(p.lerp(q, .5)), tuple(q)], .030, timber, turn)
    for z in (6.6, 4.4):
        for sy in (-.25, .25):
            st.tube("beam", [(-1.6, sy * (1 if z > 5 else 3.2), z), (0, sy * (1 if z > 5 else 3.2), z), (1.6, sy * (1 if z > 5 else 3.2), z)], .07, timber, turn)
    tube = st.empty("tube", (0, .2, 3.3), turn)
    tube.rotation_euler = (math.radians(38), 0, 0) if night else (math.radians(52), 0, 0)
    prof = [(1.02, -3.2), (1.12, -3.2), (1.12, 3.9), (1.24, 3.95), (1.24, 4.25), (1.04, 4.25), (1.04, 3.2), (1.02, -3.2)]
    st.lathe("barrel", prof, tubem, 72, tube)
    for z in (-3.1, -1.9, -.7, .5, 1.7, 2.9):
        st.lathe("hoop", [(1.11, z), (1.17, z), (1.17, z + .12), (1.11, z + .12)], brass, 72, tube)
    g = st.lathe("lens", [(0, .22), (.4, .19), (.8, .10), (1.05, 0), (.8, -.10), (.4, -.19), (0, -.22)], dr.glass("greatlens", (.70, .88, 1), .9), 72, tube)
    g.location, g.visible_shadow = (0, 0, 4.10), False
    dr.ball("sheen", .98, st.glow("sheen", (.34, .56, .95), .7 if night else .35), (0, 0, 3.6), tube, .06, 40)
    st.lathe("cap", [(0, -3.25), (1.1, -3.25), (1.1, -3.1), (0, -3.1)], brass, 60, tube)
    st.lathe("eyepiece", [(.16, -3.9), (.20, -3.9), (.20, -3.2), (.16, -3.2)], brass, 28, tube)
    for sx in (-1, 1):                                     # hoisting ropes
        st.tube("hoist", [(sx * 1.2, .25, 6.6), (sx * 1.16, -.9, 5.7), (sx * 1.12, -1.6, 5.2)], .020, st.surface("teleRope", (.18, .14, .08), (.36, .29, .18)), turn)
    # the astronomer, his table and his notes
    M = sun._folk()
    coat = st.surface("herschelcoat", (.022, .014, .040), (.070, .048, .110), (.85, .95), 2.5, .4, 26)
    white = st.surface("whitehair", (.40, .39, .37), (.70, .69, .66), (.7, .9), 10, .8)
    h, hands = sun._man((.75, 1.75, 0), .20, coat, M["pants"], M["skin"], M["hat"], 1.10, ((2.4, .25), (.55, 1.2)) if night else ((.5, 1.4), (.6, 1.3)))
    for o in list(h.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    q = dr.ball("hair", .150, white, (0, .018, 1.755), h, 1, 22)
    q.scale = (1.1, 1.02, .85)
    for s in (-1, 1):
        dr.ball("tuft", .070, white, (s * .125, .02, 1.70), h, 1.1, 14)
    for f in range(0, F + 2, 2):
        t = f / fps
        laugh = 0 if night else 1                          # shoulders going up and down
        h.rotation_euler = ((-.10 - .05 * math.sin(t * 2.0)) * laugh, .02 * math.sin(t * 1.1), .20 + .10 * math.sin(t * .8))
        h.location = (.75, 1.75, .028 * abs(math.sin(t * 8.5)) * laugh * (.4 + .6 * abs(math.sin(t * .9))))
        h.keyframe_insert("rotation_euler", frame=f)
        h.keyframe_insert("location", frame=f)
    st.box("desk", (1.35, .75, .07), (2.45, 1.75, .92), timber, .02)
    for sx in (-.58, .58):
        for sy in (-.3, .3):
            st.tube("dl", [(2.45 + sx, 1.75 + sy, 0), (2.45 + sx, 1.75 + sy, .45), (2.45 + sx, 1.75 + sy, .9)], .035, timber)
    if night:
        for i in range(3):
            st.box("notes", (.40, .30, .010), (2.25 + .28 * i, 1.70 + .06 * i, .965 + .012 * i), _paper(), 0, (0, 0, .3 * i - .2))
        dr.flame(ctx, (2.88, 1.82, 1.10), .10, 45)
        st.lathe("candle", [(0, 0), (.035, 0), (.035, .15), (0, .15)], st.surface("wax", (.62, .56, .42), (.82, .77, .63)), 16).location = (2.88, 1.82, .955)
    else:
        _newspaper((2.35, 1.62, 1.20), (-.42, 0, .12), .78, None, True)
        _newspaper((0, -.10, -.30), (.9, 0, 0), .62, hands[0])
    hut = st.surface("hutwhite", (.34, .33, .31), (.58, .57, .53), (.8, .95), 1.5, .5, 14)
    st.box("hut", (2.6, 2.4, 1.9), (-4.4, 11.0, .95), hut, .04)
    st.mesh_obj("thatch", [(-5.95, 9.55, 1.85), (-2.85, 9.55, 1.85), (-2.85, 11, 3.15), (-5.95, 11, 3.15), (-5.95, 12.45, 1.85), (-2.85, 12.45, 1.85)], [(0, 1, 2, 3), (3, 2, 5, 4)], st.surface("thatch", (.095, .068, .036), (.245, .185, .105), (.9, 1), 3, .9, 26), False).modifiers.new("t", "SOLIDIFY").thickness = .16
    st.box("hutwin", (.55, .05, .60), (-3.9, 9.78, 1.1), st.glow("hutglow", (1, .64, .28), 4.5) if night else st.surface("hutdark", (.01, .012, .015), (.03, .035, .04)), .01)
    st.box("hutdoor", (.70, .05, 1.35), (-4.9, 9.78, .70), timber, .02)
    if night:
        st.motes(60, ((-5, 6), (-2, 9), (.3, 3)), .010, st.glow("firefly", (1, .86, .42), 7), F, (.05, 0, .04), 5)
        st.light("SUN", (-4, 9, 9), (0, 3, 0), 1.25, (.60, .74, 1), .03)
        st.light("AREA", (5.5, 2.5, 6.5), (1.8, 9, 3), 1500, (.55, .72, 1), 4).visible_glossy = False
        st.light("AREA", (-3.8, -4.8, 4.8), (.8, 1, .9), 280, (1, .82, .60), 2.6).visible_glossy = False
        st.grade(bloom=.45, threshold=1.0, exposure=.34)
    else:
        st.light("SUN", (-6, -2.6, 3.8), (0, 3, 0), 3.3, (1, .78, .54), .02)
        st.light("AREA", (4.6, -4.8, 4.8), (1.2, 1, 1), 260, (.64, .80, 1), 3).visible_glossy = False
        st.grade((.84, .87, .94), 40, 170, .24, .5, 1.0, .06)
    st.camera((-.5, -8.2, 2.1), (.20, 2, 2.95), ctx.move, ctx.amount, F, 29, (1.4, 4, 1.8), 7)


def _moonskin():
    m, n, b = st.material("moonskin")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .55, "Detail": 9, "Roughness": .6}).outputs[0]
    v = n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 1.9}).outputs[0]
    col = n.ramp(a, [(.40, (.30, .31, .33)), (.56, (.74, .73, .69)), (.70, (.92, .91, .86))])
    e = n.add("ShaderNodeEmission", {"Color": col, "Strength": n.math("ADD", .85, n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": v, "From Min": .0, "From Max": .16, "To Min": 1, "To Max": 0}).outputs[0], .7))})
    n.link(e.outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def news_office(ctx):
    """Inside the newspaper: the press thumping, and three professors in tall hats being sent from door to door."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(16)
    st.world_color((.030, .028, .025), 1)
    wall, wood, dark = st.surface("officewall", (.150, .125, .085), (.275, .235, .165), (.85, .95), 1, .2, 10), gs._wood("officewood", (.055, .029, .014), (.165, .092, .047)), gs._wood("officedark", (.026, .014, .008), (.085, .047, .025))
    st.box("floor", (16, 16, .1), (0, 0, -.05), gs._planks("officefloor", (.075, .046, .026), (.215, .140, .083), .3), 0)
    Y = 6.4
    st.box("wall", (18, .2, 8), (0, Y + .1, 4), wall, 0)
    st.box("wainscot", (18, .10, 1.2), (0, Y - .02, .6), wood, .02)
    st.box("rail", (18, .16, .10), (0, Y - .05, 1.22), dark, .02)
    for i in range(7):
        st.box("beam", (18, .3, .34), (0, -4 + 1.9 * i, 5.85), dark, .03)
    st.box("ceiling", (18, 18, .1), (0, 0, 6.1), wall, 0)
    gold = st.surface("doorgold", (.46, .30, .06), (.78, .57, .16), (.3, .45), 5, .1)
    for x, t in ((-3.0, "EDITOR"), (3.95, "PRINTING")):    # two doors, each pointing at the other
        st.box("frame", (1.45, .22, 2.9), (x, Y - .05, 1.45), dark, .03)
        st.box("door", (1.15, .12, 2.65), (x, Y - .16, 1.34), wood, .03)
        for z in (.75, 1.85):
            st.box("doorpanel", (.80, .04, .75), (x, Y - .24, z), dark, .02)
        dr.ball("knob", .05, st.bronze("knob", .02, 6), (x + .42, Y - .28, 1.25), None, 1, 14)
        st.box("plate", (1.35, .06, .34), (x, Y - .10, 3.12), dark, .02)
        wow._text(t, .20, gold, (x, Y - .14, 3.12), extrude=.006)
    # tall window
    st.box("window", (1.7, .05, 2.5), (.55, Y - .01, 3.05), st.glow("officeday", (.90, .95, 1), 1.7), 0)
    for x in (-.32, .27, .83, 1.42):
        st.box("bar", (.07, .12, 2.6), (x, Y - .06, 3.05), wood, .01)
    for z in (1.8, 2.65, 3.45, 4.30):
        st.box("bar", (1.85, .12, .07), (.55, Y - .06, z), wood, .01)
    # the press: iron frame, big wheel, rising platen
    iron, brass = st.surface("pressiron", (.012, .013, .015), (.050, .053, .058), (.35, .55), 3, .3, 14, metallic=.5), st.bronze("pressbrass", .02, 5)
    X, Yp = 2.75, 3.5
    for sx in (-.85, .85):
        st.box("upright", (.24, .42, 2.7), (X + sx, Yp, 1.35), iron, .05)
        st.lathe("ball", [(0, 0), (.16, .0), (.20, .14), (.12, .28), (0, .32)], brass, 28).location = (X + sx, Yp, 2.72)
    st.box("crown", (2.1, .5, .42), (X, Yp, 2.55), iron, .10)
    st.lathe("medal", [(0, .03), (.30, .03), (.34, 0), (0, 0)], brass, 44).location = (X, Yp - .26, 2.55)
    bpy.context.scene.collection.objects[-1].rotation_euler = (math.pi / 2, 0, 0)
    wow._text("SUN", .20, iron, (X, Yp - .30, 2.55), extrude=.008)
    st.box("bed", (1.45, 2.0, .16), (X, Yp - .15, .98), iron, .02)
    for sx in (-.6, .6):
        for sy in (-.85, .75):
            st.box("leg", (.14, .14, .92), (X + sx, Yp - .15 + sy, .46), iron, .02)
    st.box("sheet", (1.1, 1.3, .012), (X, Yp - .35, 1.07), _paper(), 0)
    platen = st.empty("platen", (X, Yp, 1.6))
    st.box("platen", (1.30, .95, .16), (0, 0, 0), iron, .02, parent=platen)
    st.lathe("screw", [(0, 0), (.11, 0), (.11, .85), (0, .85)], brass, 24, platen)
    wheel = st.empty("wheel", (X + 1.25, Yp, 1.5))
    st.lathe("rim", [(.86, -.06), (.98, -.06), (.98, .06), (.86, .06), (.86, -.06)], iron, 56, wheel).rotation_euler = (0, math.pi / 2, 0)
    for i in range(6):
        a = TAU * i / 6
        st.tube("spoke", [(0, 0, 0), (0, .45 * math.cos(a), .45 * math.sin(a)), (0, .9 * math.cos(a), .9 * math.sin(a))], .035, iron, wheel)
    for f in range(0, F + 2, 2):
        t = f / fps
        wheel.rotation_euler = (2.6 * t, 0, 0)
        platen.location = (X, Yp, 1.42 + .22 * math.cos(2.6 * t))
        wheel.keyframe_insert("rotation_euler", frame=f)
        platen.keyframe_insert("location", frame=f)
    for i, (x, y, n_) in enumerate(((1.15, 5.4, 7), (1.75, 5.5, 4), (-1.5, 5.6, 5), (4.55, 2.0, 6))):   # bundles
        for j in range(n_):
            st.box("bundle", (.55, .42, .15), (x + r.uniform(-.02, .02), y + r.uniform(-.02, .02), .08 + j * .155), _paper(), .01, (0, 0, r.uniform(-.06, .06)))
    line = [Vector((-4.8 + 9.6 * u, 4.6, 4.75 - .30 * 4 * u * (1 - u))) for u in [i / 24 for i in range(25)]]
    st.tube("dryline", [tuple(p) for p in line], .010, dark)
    for i in range(3, 23, 3):                              # fresh pages drying
        e = _newspaper(tuple(line[i] - Vector((0, 0, .40))), (0, 0, 0), .92, None, i % 2 == 0)
        dr.swing(e, ctx, .06, 1.3, i, 0)
    # three professors and one very helpful clerk
    M = sun._folk()
    blk, tall = st.surface("profcoat", (.010, .012, .020), (.036, .042, .062), (.85, .95), 2.5, .4, 26), st.surface("tophat", (.006, .006, .007), (.022, .022, .024), (.25, .4), 5, .1)
    hairs = [st.surface("profhair%d" % i, a, b, (.7, .9), 10, .8) for i, (a, b) in enumerate((((.30, .29, .27), (.58, .57, .54)), ((.030, .018, .010), (.095, .060, .035)), ((.13, .12, .11), (.32, .30, .28))))]
    for i, (x, y, a, arms) in enumerate(((.45, 1.75, .55, ((.9, 1.3), (.35, .5))), (1.10, 2.35, .30, ((.5, .8), (1.5, .4))), (-.35, 2.70, .70, ((.35, .5), (.7, 1.4))))):
        g, h = sun._man((x, y, 0), a, blk, M["pants"], M["skin"], tall, 1.08 + .05 * (i == 1), arms, hairs[i] if i != 1 else None)
        for o in list(g.children):
            if o.name.startswith("hat"):
                bpy.data.objects.remove(o)
        st.lathe("tophat", [(0, .36), (.150, .36), (.142, .20), (.138, .02), (.23, .012), (.235, -.004), (0, -.004)], tall, 36, g).location = (0, -.015, 1.79)
        for s in (-1, 1):
            st.lathe("glasses", [(.036, 0), (.044, 0), (.044, .006), (.036, .006), (.036, 0)], brass, 20, g).location = (s * .048, -.150, 1.735)
            bpy.context.scene.collection.objects[-1].rotation_euler = (math.pi / 2, 0, 0)
        dr.swing(g, ctx, .20, .9, i * 1.3, 2, base=a)
        if i == 0:
            q = st.empty("glass", (0, -.10, -.34), h[0])
            st.lathe("ring", [(.10, -.01), (.125, -.01), (.125, .01), (.10, .01), (.10, -.01)], brass, 32, q)
            st.tube("grip", [(0, .12, 0), (0, .2, 0), (0, .29, 0)], .014, wood, q)
    clerk, _ = sun._man((-2.0, 3.6, 0), .9, st.surface("clerkvest", (.12, .045, .025), (.25, .105, .060), (.85, .95), 2.5, .4, 26), M["pants"], M["skin"], M["hat"], 1.02, ((1.5, .05), (.3, .6)))
    for o in list(clerk.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    dr.ball("hair", .136, hairs[1], (0, .014, 1.75), clerk, .86, 20)
    st.box("apron", (.34, .03, .62), (0, -.20, .98), st.surface("apron", (.34, .33, .29), (.56, .54, .48), (.85, .97), 3, .4, 24), .02, parent=clerk)
    dr.swing(clerk, ctx, .10, 1.4, 0, 2, base=.9)
    st.motes(110, ((-4, 5), (-3, 5), (.6, 5)), .007, st.glow("dust", (1, .88, .66), 1.5), F, (.06, 0, -.03), 5)
    st.light("AREA", (.55, Y - .3, 3.2), (.6, 0, .4), 420, (.84, .92, 1), 2.4).visible_glossy = False
    st.light("AREA", (-3.8, -4.8, 4.8), (.6, 1.5, 1), 330, (1, .84, .62), 2.6).visible_glossy = False
    st.light("AREA", (4.6, -2.0, 5.0), (1.8, 2.5, 1.2), 300, (1, .78, .50), 2.4).visible_glossy = False
    st.camera((-.4, -7.6, 2.4), (.20, 1, 2.60), ctx.move, ctx.amount, F, 30, (.9, 2.2, 1.6), 5)
    st.grade(bloom=.36, threshold=1.0, exposure=.25)


def joke_desk(ctx):
    """Late at night: the reporter with a quill and a grin, his made-up creatures pinned to the wall and hanging on strings."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(40)
    st.world_color((.016, .018, .026), 1)
    wall, wood, dark = st.surface("studywall", (.045, .060, .075), (.100, .125, .145), (.85, .95), 1, .2, 10), gs._wood("studywood", (.055, .028, .013), (.170, .094, .046)), gs._wood("studydark", (.026, .014, .008), (.085, .047, .025))
    st.box("floor", (16, 16, .1), (0, 0, -.05), gs._planks("studyfloor", (.070, .040, .021), (.205, .125, .070), .28), 0)
    Y = 4.6
    st.box("wall", (18, .2, 9), (0, Y + .1, 4.5), wall, 0)
    st.box("skirting", (18, .10, .35), (0, Y - .02, .17), dark, .02)
    ink, paper = st.surface("sketchink", (.030, .018, .012), (.080, .050, .032), (.8, .95)), _paper("sketchpaper")
    brass = st.bronze("deskbrass", .02, 6)

    def pin(x, z, w, h, rot, strokes, title=None):
        e = st.empty("sketch", (x, Y - .03, z))
        e.rotation_euler = (0, rot, 0)
        st.box("card", (w, .014, h), (0, 0, 0), paper, .003, parent=e)
        dr.ball("pin", .028, brass, (0, -.02, h / 2 - .05), e, 1, 12)
        for pts, k in strokes:
            st.tube("ink", [(px * w * .5, -.012, pz * h * .5) for px, pz in pts], .0085 * k, ink, e)
        if title:
            wow._text(title, .085, ink, (0, -.010, -h / 2 + .09), parent=e, extrude=.001)
    ring = lambda cx, cz, rx, rz, a0=0, a1=TAU, n=28: [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cz + rz * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    bat = [(ring(0, .45, .13, .11), 1), (ring(0, .05, .13, .28), 1), ([(-.05, -.22), (-.10, -.45), (-.09, -.62)], 1), ([(.05, -.22), (.10, -.45), (.09, -.62)], 1)]
    for s in (-1, 1):
        bat += [([(s * .10, .22), (s * .35, .62), (s * .85, .60), (s * .80, .10), (s * .62, .22), (s * .46, -.10), (s * .30, .08), (s * .12, -.10)], 1), ([(s * .35, .62), (s * .55, .40), (s * .62, .22)], .6), ([(s * .35, .62), (s * .40, .30), (s * .46, -.10)], .6), ([(s * .06, .54), (s * .11, .68), (s * .13, .50)], .8)]
    pin(.65, 3.65, 1.75, 1.30, -.05, bat, "BAT-MEN?")
    goat = [(ring(.05, -.02, .42, .20), 1), ([(-.32, .08), (-.48, .36), (-.62, .42), (-.72, .30), (-.55, .24), (-.40, .02)], 1), ([(-.55, .42), (-.62, .66), (-.68, .84)], 1.3)] + [([(x, -.16), (x + .02, -.40), (x, -.64)], 1) for x in (-.26, -.14, .28, .40)] + [([(.46, .06), (.60, .14), (.62, .0)], .8), ([(-.66, .28), (-.64, .14), (-.60, .22)], .7)]
    pin(2.45, 3.95, 1.35, 1.10, .07, goat)
    beav = [(ring(0, -.12, .26, .40), 1), (ring(0, .48, .20, .20), 1), (ring(-.17, .68, .07, .07), .8), (ring(.17, .68, .07, .07), .8), (ring(0, .40, .10, .06), .7), ([(-.04, .34), (-.04, .22), (0, .22), (0, .34), (0, .22), (.04, .22), (.04, .34)], .7), (ring(-.07, .54, .015, .015), 1), (ring(.07, .54, .015, .015), 1), ([(-.24, .08), (-.36, -.10), (-.14, -.12)], .9), ([(.24, .08), (.36, -.10), (.14, -.12)], .9), (ring(0, -.02, .10, .12), .8), ([(-.14, -.50), (-.30, -.60), (-.08, -.62)], 1), ([(.14, -.50), (.30, -.60), (.08, -.62)], 1)]
    pin(2.55, 2.55, 1.05, 1.30, -.06, beav)
    pin(-1.35, 4.05, 1.25, 1.25, .06, [(ring(0, .06, .62, .62), 1.2), (ring(-.22, .24, .15, .13), .8), (ring(.25, .02, .20, .17), .8), (ring(-.12, -.28, .11, .09), .8), (ring(.12, .40, .07, .06), .7)])
    pin(3.75, 3.35, 1.0, 1.2, .10, [([(-.2, -.62), (-.24, .30), (0, .72), (.20, .34), (.24, -.62)], 1), ([(0, .72), (.02, .3), (0, -.62)], .7), ([(-.55, -.62), (-.60, -.05), (-.42, .20), (-.26, -.02)], 1), ([(.26, -.20), (.45, .06), (.60, -.16), (.58, -.62)], 1), ([(-.8, -.62), (0, -.64), (.8, -.62)], 1)])
    # desk, heaped with pages
    X, Yd, T = 1.65, 1.75, 1.08
    st.box("desk", (3.1, 1.35, .10), (X, Yd, T - .05), wood, .03)
    for sx in (-1.2, 1.2):
        st.box("drawers", (.62, 1.15, T - .1), (X + sx, Yd, (T - .1) / 2), dark, .03)
        for z in (.24, .52, .80):
            st.box("drawer", (.50, .04, .22), (X + sx, Yd - .59, z), wood, .02)
            dr.ball("knob", .028, brass, (X + sx, Yd - .63, z), None, 1, 12)
    for i in range(16):
        st.box("page", (.36, .48, .008), (X + r.uniform(-.75, .35), Yd + r.uniform(-.30, .30), T + .006 + .009 * i), paper, 0, (0, 0, r.uniform(-.6, .6)))
    for i in range(1):
        for j in range(5):
            st.box("book", (.62, .44, .11), (X + 1.12, Yd + .25, T + .06 + .115 * j), (dark, wood, st.surface("bookred", (.13, .020, .016), (.27, .050, .038), (.5, .7)))[j % 3], .015, (0, 0, .1 * (j % 3 - 1)))
    for i in range(11):                                    # crumpled ideas on the floor
        x, y = r.uniform(-.2, 3.6), r.uniform(-1.4, .5)
        o = st.rock("crumple", (.11, .10, .09), paper, i, 3, .9)
        o.data.shade_flat()
        o.location = (x, y, .08)
    for i, x in enumerate((X - .95, X + .62)):             # candles
        st.lathe("stick", [(0, 0), (.12, 0), (.12, .02), (.03, .05), (.025, .20), (.055, .23), (0, .23)], brass, 28).location = (x, Yd + .38, T)
        st.lathe("candle", [(0, 0), (.034, 0), (.032, .24 - .08 * i), (0, .24 - .08 * i)], st.surface("wax", (.62, .56, .42), (.82, .77, .63)), 18).location = (x, Yd + .38, T + .22)
        dr.flame(ctx, (x, Yd + .38, T + .51 - .08 * i), .13, 90, None, i)
    st.lathe("inkpot", [(0, 0), (.09, 0), (.09, .10), (.045, .13), (.05, .16), (0, .14)], st.surface("inkglass", (.004, .006, .012), (.012, .018, .032), (.05, .1)), 28).location = (X - .45, Yd - .35, T)
    # the reporter, facing us across the desk
    M = sun._folk()
    g, hands = sun._man((X - .05, Yd + 1.10, -.16), 0, st.surface("lockecoat", (.040, .060, .040), (.105, .140, .095), (.85, .95), 2.5, .4, 26), M["pants"], M["skin"], M["hat"], 1.18, ((.85, .75), (.95, .55)))
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    hair = st.surface("lockehair", (.045, .022, .009), (.150, .078, .036), (.6, .85), 10, .8)
    q = dr.ball("hair", .145, hair, (0, .030, 1.775), g, 1, 22)
    q.scale = (1.06, 1.0, .80)
    for s in (-1, 1):
        dr.ball("whisker", .045, hair, (s * .118, -.015, 1.66), g, 1.6, 12)
        dr.ball("eyewhite", .021, st.surface("eyewhite", (.6, .6, .58), (.8, .8, .78), (.1, .2)), (s * .046, -.122, 1.735), g, 1, 14)
        dr.ball("pupil", .011, st.surface("pupil", (.006, .005, .005), (.012, .010, .010), (.05, .1)), (s * .044, -.140, 1.732), g, 1, 10)
        st.tube("brow", [(s * .022, -.140, 1.770), (s * .048, -.143, 1.787), (s * .078, -.125, 1.778)], .007, hair, g)
    st.tube("grin", [(-.055, -.118, 1.665), (-.03, -.137, 1.645), (0, -.143, 1.640), (.03, -.137, 1.645), (.055, -.118, 1.665)], .007, st.surface("grin", (.16, .040, .032), (.26, .075, .060)), g)
    st.lathe("cravat", [(.06, .06), (.085, .04), (.09, 0), (.07, -.03)], paper, 24, g).location = (0, -.01, 1.52)
    feather = st.empty("quill", (0, -.03, -.33), hands[0])
    feather.rotation_euler = (-1.1, .25, 0)
    white = st.surface("feather", (.55, .54, .50), (.80, .79, .74), (.6, .8), 6, .3)
    st.tube("shaft", [(0, 0, -.12), (0, .01, .15), (0, .06, .45)], .006, white, feather)
    st.mesh_obj("vane", [(0, .008, .10), (.05, .03, .20), (.055, .05, .34), (0, .06, .47), (-.045, .05, .34), (-.04, .03, .20)], [(0, 1, 2, 3), (0, 3, 4, 5)], white, False, feather)
    for f in range(0, F + 2, 2):
        t = f / fps
        hands[0].rotation_euler = (-.75 + .05 * math.sin(t * 9), .06 * math.sin(t * 7), .25 + .16 * math.sin(t * 2.2))
        hands[0].keyframe_insert("rotation_euler", frame=f)
        g.rotation_euler = (.05 + .02 * math.sin(t * 1.1), .03 * math.sin(t * .9), .08 * math.sin(t * .7))
        g.location = (X - .05, Yd + 1.10, -.16 + .012 * abs(math.sin(t * 7.5)) * (math.sin(t * .8) > 0))   # a chuckle now and then
        g.keyframe_insert("rotation_euler", frame=f)
        g.keyframe_insert("location", frame=f)
    # paper bat-men on strings
    card = st.surface("cutout", (.10, .040, .026), (.21, .095, .060), (.8, .95))
    for i, (x, y, z, k) in enumerate(((-.55, 1.6, 4.55, 1.0), (.95, 2.4, 5.15, .85), (3.25, 1.5, 4.85, 1.0), (-2.0, 2.9, 5.0, .9))):
        e = st.empty("mobile", (x, y, 7.2))
        st.tube("string", [(0, 0, 0), (0, 0, -.8), (0, 0, z - 7.2 + .20 * k)], .004, paper, e)
        b_ = st.empty("cut", (0, 0, z - 7.2), e)
        b_.scale = (k, k, k)
        half = [(0, .30), (.05, .36), (.06, .28), (.05, .20), (.20, .34), (.52, .36), (.62, .10), (.46, .14), (.38, -.04), (.24, .04), (.10, -.06), (.09, -.22), (.06, -.42), (.02, -.42), (0, -.16)]
        pts = [(x_, 0, z_) for x_, z_ in half] + [(-x_, 0, z_) for x_, z_ in half[-2:0:-1]]
        st.mesh_obj("cutout", pts, [tuple(range(len(pts)))], card, False, b_).modifiers.new("t", "SOLIDIFY").thickness = .012
        for f in range(0, F + 4, 4):
            t = f / fps
            b_.rotation_euler = (0, 0, .7 * math.sin(t * .6 + i * 1.5))
            b_.keyframe_insert("rotation_euler", frame=f)
        dr.swing(e, ctx, .03, 1.1, i, 1)
    # window with the real Moon looking in
    st.box("night", (1.5, .04, 2.0), (-3.25, Y - .01, 3.0), st.glow("nightpane", (.018, .035, .095), 1), 0)
    o = dr.ball("moon", .42, _moonskin(), (-3.15, Y - .04, 3.35), None, 1, 40)
    o.scale = (1, .06, 1)
    for x in (-4.0, -3.25, -2.5):
        st.box("bar", (.08, .12, 2.1), (x, Y - .07, 3.0), wood, .01)
    for z in (1.98, 3.0, 4.02):
        st.box("bar", (1.6, .12, .08), (-3.25, Y - .07, z), wood, .01)
    st.motes(90, ((-3, 4), (-2, 4), (.8, 5)), .006, st.glow("dust", (1, .80, .50), 1.6), F, (.03, 0, .03), 5)
    st.light("AREA", (-3.6, -4.6, 4.4), (.7, 1.2, 1.2), 250, (1, .82, .58), 2.4).visible_glossy = False
    st.light("AREA", (4.4, -2.4, 4.6), (1.7, 2.2, 1.4), 230, (1, .72, .42), 2).visible_glossy = False
    st.light("AREA", (-3.0, 2.6, 4.4), (.8, 3.5, 2.0), 140, (.46, .62, 1), 2).visible_glossy = False
    st.camera((-.4, -7.3, 2.4), (.20, 1, 2.60), ctx.move, ctx.amount, F, 30, (1.6, 2.2, 1.6), 5)
    st.grade(bloom=.40, threshold=1.0, exposure=.34)


def real_moon(ctx):
    """The Moon as it is: grey dust, sharp shadows, a black sky with the Earth in it, a lander and one astronaut."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1969)
    st.world_stars(.35, (.0, .0, .0))
    sun._earth((-4.4, 70, 40), 3.6, F, fps)
    C = [(r.uniform(-14, 16), r.uniform(4, 44), r.uniform(.4, 2.6)) for _ in range(46)] + [(3.7, .9, .55), (-3.0, 2.2, .7), (1.0, 4.4, .5), (-1.9, -.2, .22), (2.4, -1.0, .20)]

    def gz(x, y):
        h = .055 * st.fbm(x, y, .9, 6, 7)
        for cx, cy, cr in C:
            d = math.hypot(x - cx, y - cy) / cr
            if d < 1.9:
                h += .26 * cr * (.42 * math.exp(-((d - 1) / .22) ** 2) - .62 * max(0, 1 - d * d) ** 1.3)
        return h + 5.5 * st.smooth((y - 34) / 24) * (.5 + .7 * max(0, noise.noise(Vector((x * .055, y * .04, 3)))) + .3)
    m, n, b = st.material("regolith")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.1, "Detail": 12, "Roughness": .68}).outputs[0]
    g = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 42, "Detail": 5}).outputs[0]
    n.link(n.ramp(n.math("ADD", n.math("MULTIPLY", a, .7), n.math("MULTIPLY", g, .3)), [(.32, (.085, .083, .080)), (.68, (.275, .268, .256))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 1
    b.inputs["Specular IOR Level"].default_value = .1
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", n.math("MULTIPLY", a, .8), n.math("MULTIPLY", g, .35)), "Strength": .9, "Distance": .06}).outputs[0], b.inputs["Normal"])
    st.terrain("near", 26, 420, gz, m, (0, 4))
    st.terrain("far", 120, 300, lambda x, y: gz(x, y) - (.25 if abs(x) < 12.6 and -8.6 < y < 16.6 else 0), m, (0, 50))
    for i in range(120):
        x, y = r.uniform(-8, 9), r.uniform(-1.5, 18)
        s = r.uniform(.02, .09) * (1 + (r.random() < .08) * 3)
        o = st.rock("moonrock", (s, s * .9, s * .7), m, i % 9, 2, .5)
        o.location = (x, y, gz(x, y) + s * .3)
    # bootprints leading past us
    pr = st.surface("print", (.050, .049, .047), (.120, .117, .112), (.95, 1), 20, .4)
    for i in range(16):
        u = i / 15
        x, y = 3.9 - 3.0 * u + .16 * (1 if i % 2 else -1), 6.2 - 6.6 * u
        z = gz(x, y) + .012
        e = st.empty("print", (x, y, z))
        e.rotation_euler = (0, 0, -.42 + .1 * math.sin(i))
        st.lathe("sole", [(0, .002), (.095, .002), (.105, .012), (.12, .0)], pr, 24, e).scale = (.85, 1.75, 1)
        for j in range(7):
            st.box("tread", (.13, .018, .012), (0, -.13 + .042 * j, .006), m, .003, parent=e)
    # the lander
    foil, silver, black = st.bronze("goldfoil", .0, 2), st.surface("lmsilver", (.22, .22, .22), (.50, .50, .49), (.3, .5), 2, .3, 12, metallic=.5), st.surface("lmblack", (.010, .010, .011), (.036, .036, .038), (.5, .7), 3, .3)
    m2, n, b = st.material("crinkle")
    c = n.add("ShaderNodeTexVoronoi", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 5.5}).outputs
    n.link(n.ramp(n.add("ShaderNodeSeparateColor", {0: c[1]}).outputs[0], [(.0, (.36, .17, .035)), (1, (.78, .46, .13))]), b.inputs["Base Color"])
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = 1, .26
    n.link(n.add("ShaderNodeBump", {"Height": c[0], "Strength": .9, "Distance": .12}).outputs[0], b.inputs["Normal"])
    X, Y = 2.7, 10.5
    L = st.empty("lander", (X, Y, gz(X, Y) + .95))
    L.rotation_euler = (0, 0, .35)
    st.lathe("descent", [(0, 0), (1.55, 0), (1.55, 1.05), (0, 1.05)], m2, 8, L).rotation_euler = (0, 0, math.pi / 8)
    st.lathe("bell", [(.18, 0), (.42, -.55), (.40, -.55), (.14, 0)], black, 36, L)
    for i in range(4):
        a = TAU * i / 4 + math.pi / 4
        d = Vector((math.cos(a), math.sin(a), 0))
        foot = d * 2.75 + Vector((0, 0, -.88))
        st.tube("leg", [tuple(d * 1.40 + Vector((0, 0, .95))), tuple(d * 2.1 + Vector((0, 0, .05))), tuple(foot)], .075, m2, L)
        for s in (-1, 1):
            q = Vector((-d.y, d.x, 0)) * s
            st.tube("strut", [tuple(d * 1.40 + q * .55 + Vector((0, 0, .1))), tuple(d * 1.85 + q * .28 + Vector((0, 0, .0))), tuple(d * 2.25 + Vector((0, 0, -.15)))], .038, m2, L)
        st.lathe("pad", [(0, 0), (.36, 0), (.42, .08), (0, .05)], silver, 32, L).location = tuple(foot)
    for (sx, sy, sz), (x, y, z), t in (((1.7, 1.5, 1.35), (0, 0, 1.78), silver), ((1.05, .5, 1.0), (0, -.92, 1.72), black), ((.7, 1.0, .9), (1.05, .1, 1.65), silver), ((.6, .95, .8), (-1.02, .15, 1.6), black), ((1.1, .9, .5), (.05, .1, 2.65), silver)):
        st.box("ascent", (sx, sy, sz), (x, y, z), t, .16, parent=L)
    for s in (-1, 1):
        st.mesh_obj("lmwin", [(s * .16, -1.19, 1.98), (s * .46, -1.19, 2.08), (s * .40, -1.19, 1.70)], [(0, 1, 2)], st.glow("lmglow", (1, .82, .5), .8), False, L)
    st.box("hatch", (.46, .03, .46), (0, -1.185, 1.42), silver, .02, parent=L)
    for s in (-.22, .22):
        st.tube("ladder", [(s, -1.35, 1.0), (s, -1.9, .1), (s, -2.4, -.75)], .025, silver, L)
    for i in range(8):
        u = i / 8
        st.tube("rung", [(-.22, -1.35 - 1.05 * u, 1.0 - 1.75 * u), (0, -1.35 - 1.05 * u, 1.0 - 1.75 * u), (.22, -1.35 - 1.05 * u, 1.0 - 1.75 * u)], .016, silver, L)
    st.lathe("dish", [(.05, 0), (.30, .08), (.45, .22), (.44, .23), (.28, .10), (.04, .02)], silver, 36, L).location = (.6, .2, 3.15)
    bpy.context.scene.collection.objects[-1].rotation_euler = (-.6, .5, 0)
    # the astronaut
    B, Lm = ac._blob, ac._limb
    suit = st.surface("spacesuit", (.44, .44, .43), (.68, .68, .66), (.7, .9), 3, .6, 14)
    ax, ay = 1.35, 2.3
    A = st.empty("astronaut", (ax, ay, gz(ax, ay)))
    A.scale = (1.02, 1.02, 1.02)
    v, f = [], []
    B(v, f, (0, 0, 1.18), (.27, .22, .34))
    B(v, f, (0, 0, .90), (.24, .20, .18))
    for s in (-1, 1):
        Lm(v, f, [(s * .13, 0, .86), (s * .16, -.02, .50), (s * .16, 0, .14)], [.150, .118, .108])
        B(v, f, (s * .16, -.05, .07), (.105, .175, .075))
    Lm(v, f, [(-.27, 0, 1.36), (-.40, -.06, 1.12), (-.34, -.24, .98)], [.110, .092, .080])
    _skin("suit", v, f, suit, A, .022, 6)
    arm = st.empty("arm", (.27, 0, 1.36), A)               # he waves
    v, f = [], []
    Lm(v, f, [(0, 0, 0), (.16, -.02, .16), (.20, -.05, .42)], [.110, .092, .080])
    B(v, f, (.205, -.055, .52), (.070, .050, .085))
    _skin("sleeve", v, f, suit, arm, .020, 6)
    dr.ball("helmet", .205, suit, (0, 0, 1.66), A, 1.05, 32)
    q = dr.ball("visor", .180, st.surface("visorgold", (.42, .24, .055), (.62, .38, .11), (.03, .06), 1, 0, metallic=1), (0, -.058, 1.665), A, 1, 32)
    q.scale = (.98, .90, .86)
    st.box("pack", (.50, .24, .72), (0, .27, 1.26), suit, .07, parent=A)
    st.box("chestbox", (.25, .10, .19), (0, -.235, 1.20), silver, .02, parent=A)
    for s in (-1, 1):
        st.tube("hose", [(s * .08, -.26, 1.16), (s * .20, -.30, 1.05), (s * .26, .02, 1.02), (s * .20, .24, 1.10)], .020, black, A)
    st.box("patch", (.10, .012, .065), (-.33, -.105, 1.24), st.surface("patchred", (.35, .03, .03), (.55, .07, .06)), .004, parent=A)
    for fr in range(0, F + 2, 2):                          # a slow, floating bob
        t = fr / fps
        A.location = (ax, ay, gz(ax, ay) + .10 * max(0, math.sin(t * 1.7)) ** 1.0)
        A.rotation_euler = (.03 * math.sin(t * .9), .04 * math.sin(t * .85), -.22 + .10 * math.sin(t * .5))
        arm.rotation_euler = (0, .30 * math.sin(t * 2.6), 0)
        A.keyframe_insert("location", frame=fr)
        A.keyframe_insert("rotation_euler", frame=fr)
        arm.keyframe_insert("rotation_euler", frame=fr)
    st.light("SUN", (-7, -3.4, 3.6), (0, 3, 0), 4.6, (1, .98, .94), .005)
    st.light("AREA", (4.6, -4.8, 4.8), (.8, .8, .8), 130, (.62, .76, 1), 3).visible_glossy = False
    st.camera((-.5, -8.1, 2.1), (.20, 2, 2.60), ctx.move, ctx.amount, F, 29, (1.4, 2.4, 1.3), 7)
    st.grade(bloom=.30, threshold=1.0, exposure=.20)


ALL = (news_street, moon_valley, giant_telescope, news_office, joke_desk, real_moon)
WARM = ((1, .82, .60), (.62, .80, 1), .9)
DREAM = ((1, .84, .66), (.62, .60, 1), 1.0)
STARK = ((1, .97, .92), (.62, .76, 1), .8)
SETS = {
    "news_street": dict(hero=(1.5, 1.2, 1.7), at=(-1.10, -2.5, 0), scale=.80, yaw=28, look=(1.5, 1.2, 2.0), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.20, 2, 2.70), 29), calm=.35, front=dict(at=(-.85, -3.1, 0), yaw=0), light=WARM),
    "moon_valley": dict(hero=(1.5, 3, 1.6), at=(-1.10, -2.5, None), scale=.80, yaw=28, look=(1.5, 3, 2.0), outfit="none", act="amazed", cam=((-.5, -8.2, 2.1), (.20, 2, 2.60), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=DREAM),
    "giant_telescope": dict(hero=(1.6, 7, 3.4), at=(-1.10, -2.5, None), scale=.80, yaw=26, look=(1.6, 8, 4.0), outfit="none", act="point", cam=((-.5, -8.2, 2.1), (.20, 2, 2.95), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=DREAM),
    "news_office": dict(hero=(.9, 2.2, 1.6), at=(-1.10, -2.3, 0), scale=.80, yaw=30, look=(.9, 2.2, 1.8), outfit="none", act="lean_in", cam=((-.4, -7.6, 2.4), (.20, 1, 2.60), 30), calm=.35, front=dict(at=(-.8, -2.9, 0), yaw=0), light=WARM),
    "joke_desk": dict(hero=(1.6, 2.4, 1.6), at=(-1.05, -2.0, 0), scale=.80, yaw=32, look=(1.6, 2.6, 1.9), outfit="none", act="point", cam=((-.4, -7.3, 2.4), (.20, 1, 2.60), 30), calm=.35, front=dict(at=(-.8, -2.6, 0), yaw=0), light=WARM),
    "real_moon": dict(hero=(1.4, 2.4, 1.3), at=(-1.10, -2.5, None), scale=.80, yaw=28, look=(1.4, 2.3, 1.6), outfit="none", act="amazed", cam=((-.5, -8.1, 2.1), (.20, 2, 2.60), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=STARK),
}
