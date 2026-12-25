"""Tunguska, 1908: the taiga under the fireball, the trading post, the flattened forest, a midnight as bright as day, the air burst, and a spacecraft hitting an asteroid."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_sun as sun
import studio as st

TAU = math.tau
FIRE = ((1, .30, .06), (1, .56, .18), (1, .15, .03), (.62, .24, .12))


def _needles():
    return st.surface("needles", (.012, .034, .014), (.052, .098, .034), (.8, .95), 2, .6, 9), st.surface("bark", (.055, .036, .024), (.170, .115, .076), (.85, .97), 4, .9, 18)


def _reindeer(ctx, loc, yaw, k=1.0, seed=0, graze=True):
    r = random.Random(seed)
    fur = st.surface("deerfur", (.075, .052, .036), (.215, .165, .120), (.85, .97), 7, .8, 30)
    pale = st.surface("deerneck", (.26, .23, .19), (.50, .46, .39), (.85, .97), 7, .8, 30)
    horn = st.surface("antler", (.13, .085, .050), (.32, .225, .140), (.5, .75), 5, .5, 20)
    e = st.empty("deer", loc)
    e.rotation_euler, e.scale = (0, 0, yaw), (k, k, k)
    b = dr.ball("body", .30, fur, (0, 0, .92), e, 1, 24)
    b.scale = (.80, 1.75, .92)
    c = dr.ball("chest", .25, pale, (0, -.42, .97), e, 1, 20)
    c.scale = (.80, .95, 1.05)
    dr.ball("rump", .17, pale, (0, .47, .96), e, 1, 16)
    for sx in (-1, 1):
        for y, bend in ((-.36, .02), (.36, .07)):
            st.tube("leg", [(sx * .13, y, .84), (sx * .14, y + bend, .46), (sx * .14, y - .01, .05)], .055, fur, e, lambda u: 1.35 - .75 * u)
            dr.ball("hoof", .045, horn, (sx * .14, y - .03, .035), e, .7, 10)
    n = st.empty("neck", (0, -.56, 1.05), e)
    down = graze and r.random() < .6
    base = .95 if down else -.15
    for f in range(0, ctx.frames + 6, 6):
        t = f / ctx.fps
        n.rotation_euler = (base + .09 * math.sin(t * 1.1 + seed), 0, .16 * math.sin(t * .7 + seed * 2))
        n.keyframe_insert("rotation_euler", frame=f)
    st.tube("neck", [(0, .06, -.06), (0, -.16, .17), (0, -.30, .36)], .125, pale, n, lambda u: 1.2 - .45 * u)
    h = dr.ball("head", .105, fur, (0, -.42, .39), n, 1, 18)
    h.scale, h.rotation_euler = (.80, 1.75, .92), (.35, 0, 0)
    dr.ball("nose", .055, horn, (0, -.58, .33), n, .9, 12)
    for s in (-1, 1):
        dr.ball("eye", .017, st.surface("deereye", (.004, .003, .002), (.012, .008, .006), (.05, .12), 3, 0), (s * .078, -.44, .43), n, 1, 10)
        o = dr.ball("ear", .055, fur, (s * .12, -.30, .47), n, .5, 12)
        o.scale, o.rotation_euler = (1.5, .6, .5), (0, -s * .5, 0)
        pts = [(s * .05, -.32, .47), (s * .20, -.18, .66), (s * .29, -.10, .90), (s * .22, -.20, 1.13)]
        st.tube("beam", pts, .018, horn, n, lambda u: 1.2 - .7 * u)
        for (x, y, z), (dx, dy, dz) in zip(pts[1:] + pts[1:3], ((-.02, -.18, .10), (.10, .05, .14), (-.08, -.10, .10), (s * .02, .14, .08), (-.04, -.17, .09))):
            st.tube("tine", [(x, y, z), (x + s * dx * .6, y + dy * .6, z + dz * .5), (x + s * dx, y + dy, z + dz)], .012, horn, n, lambda u: 1.1 - .7 * u)
    return e


def _tent(ctx, x, y, k, seed):
    """An Evenk chum: a cone of poles under sewn hides and birch bark."""
    r = random.Random(seed)
    pole = st.surface("tentpole", (.085, .058, .036), (.240, .170, .110), (.75, .92), 3, .7, 18)
    hide = [st.surface("hide%d" % i, a, b, (.8, .95), 2.2, .55, 14) for i, (a, b) in enumerate((((.17, .125, .080), (.36, .285, .200)), ((.115, .080, .050), (.27, .200, .135)), ((.24, .21, .165), (.46, .42, .34))))]
    e = st.empty("chum", (x, y, 0))
    e.scale, e.rotation_euler = (k, k, k), (0, 0, r.uniform(-.2, .2))
    H, R, n = 3.0, 1.55, 14
    for i in range(n):
        a, b = TAU * i / n - math.pi / 2, TAU * (i + 1) / n - math.pi / 2
        if i in (0, n - 1):
            continue                                       # the doorway
        for q in range(4):
            z0, z1 = q * .235, (q + 1) * .235 + .015
            v = []
            for u, z in ((0, z0), (1, z0), (1, z1), (0, z1)):
                t, sag = a + (b - a) * u, .03 * (1 - z)
                rr = R * (1 - z) + .03 + .012 * (3 - q)
                v.append(((rr - sag) * math.cos(t), (rr - sag) * math.sin(t), H * z))
            o = st.mesh_obj("panel", v, [(0, 1, 2, 3)], r.choice(hide), False, e)
            o.modifiers.new("t", "SOLIDIFY").thickness = .02
    for i in range(n):
        a = TAU * i / n - math.pi / 2
        st.tube("pole", [(R * math.cos(a), R * math.sin(a), 0), (.04 * math.cos(a), .04 * math.sin(a), H), (-.22 * math.cos(a), -.22 * math.sin(a), H * 1.15)], .024, pole, e)
    f = st.mesh_obj("flap", [(0, -R - .02, .04), (.62, -R * .82, .04), (.30, -.45, 1.9), (.02, -.50, 2.05)], [(0, 1, 2, 3)], hide[0], False, e)
    f.modifiers.new("t", "SOLIDIFY").thickness = .02
    st.light("POINT", (x, y - .5 * k, .6 * k), (0, 0, 0), 22, (1, .50, .20), .2)
    return e


def _smoke(ctx, base, n=7, height=3.0, tone=(.30, .28, .27), power=.35, wide=.5, seed=1):
    r = random.Random(seed)
    ph = [r.random() for _ in range(n)]

    def place(i, t):
        u = (ph[i] + t * .16) % 1
        return (base[0] + .5 * u * u + .12 * math.sin(t + i), base[1], base[2] + height * u, wide * (.35 + 1.3 * u), math.sin(math.pi * u) ** .7)
    sun._gas(ctx, n, place, 1.0, (tone,), power, seed)


def _daysky(top, low, strength, cloud=.35):
    """A painted sky: colour from the horizon up, with long soft streaks of cloud lit by the low colour."""
    w = bpy.context.scene.world or bpy.data.worlds.new("w")
    bpy.context.scene.world, w.use_nodes = w, True
    w.node_tree.nodes.clear()
    n = st.Nodes(w.node_tree)
    d = n.add("ShaderNodeTexCoord").outputs["Generated"]
    z = n.add("ShaderNodeSeparateXYZ", {0: d}).outputs[2]
    mid = tuple((a * .55 + b * .45) for a, b in zip(top, low))
    col = n.ramp(n.math("MAXIMUM", z, 0.0), [(0, low), (.16, mid), (.55, top)])
    c = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": d, "Scale": (1.6, 1.6, 9)}).outputs[0], "Scale": 1.9, "Detail": 9, "Roughness": .62, "Distortion": .5}).outputs[0]
    k = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": c, "From Min": .48, "From Max": .72}).outputs[0], cloud)
    lit = tuple(min(1, .25 + .85 * b) for b in low)
    mix = n.add("ShaderNodeMix", {0: k, 6: col, 7: (*lit, 1)}, data_type="RGBA").outputs[2]
    n.link(n.add("ShaderNodeBackground", {"Color": mix, "Strength": strength}).outputs[0], n.add("ShaderNodeOutputWorld").inputs[0])


def _core(name, loc, hot=9.0, halo=(1, .46, .14), spread=1.0):
    """White-hot heart of a fireball with a soft burning edge and a wide glow, always facing us. Radius 1 = the heart."""
    m, n, _ = st.material(name)
    g = n.add("ShaderNodeTexCoord").outputs["Object"]
    d = n.add("ShaderNodeVectorMath", {0: g}, operation="LENGTH").outputs["Value"]
    lick = n.add("ShaderNodeTexNoise", {"Vector": g, "Scale": 1.6, "Detail": 7, "Roughness": .65, "Distortion": 1.2}).outputs[0]
    e = n.math("ADD", d, n.math("MULTIPLY", n.math("SUBTRACT", lick, .5), .9))
    heart = n.add("ShaderNodeMapRange", {"Value": e, "From Min": 1.15, "From Max": .35}, interpolation_type="SMOOTHSTEP").outputs[0]
    glow = n.math("POWER", n.math("MAXIMUM", n.math("SUBTRACT", 1.0, n.math("DIVIDE", d, 5.0)), 0.0), 3.4)
    col = n.ramp(heart, [(.0, halo), (.45, (1, .50, .16)), (.9, (1, .90, .70))])
    k = n.math("ADD", n.math("MULTIPLY", heart, hot), n.math("MULTIPLY", glow, 1.5 * spread))
    n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeEmission", {"Color": col, "Strength": k}).outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    o = st.mesh_obj(name, [(-5, 0, -5), (5, 0, -5), (5, 0, 5), (-5, 0, 5)], [(0, 1, 2, 3)], m, False)
    o.location, o.visible_shadow, o.visible_diffuse, o.visible_glossy = loc, False, False, False
    return o


def _river(y0, y1, width=3.4):
    m, n, b = st.material("riverwater")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.012, .030, .034, 1), .06
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    w = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, .45, 1)}).outputs[0], "Scale": 3.2, "Detail": 5}).outputs[0]
    n.link(n.add("ShaderNodeBump", {"Height": w, "Strength": .22, "Distance": .06}).outputs[0], b.inputs["Normal"])
    v, f, k = [], [], 40
    for i in range(k + 1):
        u = i / k
        x, y = 2.2 * math.sin(u * 4.4 + .6) - .4, y0 + (y1 - y0) * u
        v += [(x - width * (1 - .3 * u), y, -.05), (x + width * (1 - .3 * u), y, -.05)]
        if i:
            f.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    st.mesh_obj("river", v, f, m)


def taiga_sky(ctx):
    """A reindeer herders' camp on a Siberian river at breakfast time. show=fireball: a burning streak crosses the whole sky. show=flash: it explodes over the forest. show=calm: a quiet morning today."""
    show, F, fps, r = ctx.p.get("show", "fireball"), ctx.frames, ctx.fps, random.Random(30)
    warm = show != "calm"
    _daysky((.050, .115, .300) if warm else (.09, .26, .60), (.95, .52, .27) if warm else (.62, .72, .80), .62)
    grass = st.surface("moss", (.030, .036, .014), (.135, .125, .050), (.85, .97), 1.1, .9, 12)
    st.terrain("ground", 90, 230, lambda x, y: .06 * st.fbm(x, y, 2.0, 5, 1) + .10 * max(0, y - 20) * .5 - .30 * math.exp(-((x - (2.2 * math.sin((y - 7) / 34 * 4.4 + .6) - .4)) / 3.4) ** 2) * st.smooth((y - 6) / 3), grass, (0, 28))
    _river(7, 41)
    leaf, bark = _needles()
    kinds = [sun._pine(i + 3, leaf, bark) for i in range(3)]
    for i in range(150):
        y = r.uniform(10, 46)
        c = 2.2 * math.sin((y - 7) / 34 * 4.4 + .6) - .4
        x = c + r.choice((-1, 1)) * r.uniform(3.6, 6 + y * .45)
        sun._plant(kinds[i % 3], (x, y, .05 * max(0, y - 20) - .1), r.uniform(.75, 1.45), r.uniform(0, 6))
    _tent(ctx, 2.7, 4.0, 1.0, 1)
    _tent(ctx, -3.3, 6.4, .95, 2)
    _smoke(ctx, (2.7, 4.0, 3.2), 6, 2.6, seed=3)
    for i, (x, y, a, k) in enumerate(((1.25, 1.15, 1.25, .92), (3.4, 1.0, -.7, .85), (-2.5, 3.6, 2.2, .85), (.2, 5.4, 1.8, .85), (.9, 7.0, -1.2, .8))):
        _reindeer(ctx, (x, y, 0), a, k, i, show == "calm" or i > 2)
    M = sun._folk()
    sun._man((2.05, 2.55, 0), -.35, M["coat"][2], M["pants"], M["skin"], M["hat"], 1.0, ((.2, .3), (2.5, .3)))
    dry = st.surface("sedge", (.060, .060, .022), (.205, .180, .075), (.8, .95), 3, .3)
    for i in range(6):
        t = dr.hide(dr.tuft("sedge", dry, 26, .30, .20, i))
        for _ in range(16):
            dr.copy(t, (r.uniform(-4.8, 4.8), r.uniform(-3.4, 6), 0), (0, 0, r.random() * 6), r.uniform(.6, 1.2))
    for i in range(16):
        st.rock("stone", (r.uniform(.08, .24),) * 3, st.surface("stone", (.07, .07, .068), (.23, .225, .215), (.8, .95), 2, .8, 12) if not i else bpy.data.materials["stone"], i, 3, .3).location = (r.uniform(-4.5, 4.5), r.uniform(-3, 7), .02)
    key = st.light("SUN", (6, 2, 7), (0, 2, 0), 2.6, (1, .78, .54), .03)
    st.light("AREA", (-4.4, -5.6, 4.8), (0, 0, .8), 230, (.70, .82, 1), 3).visible_glossy = False
    if show == "fireball":
        A, B = Vector((-17, 44, 26)), Vector((9.0, 40, 11.8))
        at = lambda t: A.lerp(B, min(1.0, .10 + t * .185))
        core = _core("fireball", A)
        lamp = st.light("SUN", (0, 30, 20), (0, 0, 0), .5, (1, .60, .28), .06)
        for f in range(0, F + 2, 2):
            core.location = at(f / fps)
            k = 1 + .10 * math.sin(f * 1.9)
            core.scale = (k, k, k)
            core.keyframe_insert("location", frame=f)
            core.keyframe_insert("scale", frame=f)
            lamp.data.energy = .6 + 2.4 * min(1, f / fps / 2.2) * k
            lamp.data.keyframe_insert("energy", frame=f)
        rr = random.Random(4)
        jit = [(rr.uniform(-1, 1), rr.uniform(-1, 1)) for _ in range(40)]

        def place(i, t):
            p, d = at(t), (B - A).normalized()
            u = i / 33
            q = p - d * (17 * u ** 1.15)
            w = .5 + 2.0 * u
            return (q.x + jit[i][0] * .5 * w * u, q.y + .05 * i, q.z + jit[i][1] * .5 * w * u + .7 * u, 1.35 + 1.9 * u, (1 - u) ** 1.1 * 1.15 + .10)
        sun._gas(ctx, 34, place, 1.0, FIRE, 2.6, 5)
    elif show == "flash":
        C = Vector((3.2, 46, 14.5))
        boom = 1.1
        core = _core("burst", C + Vector((0, -5, 0)), 6)
        lamp = st.light("SUN", tuple(C), (0, 0, 0), 0, (1, .74, .44), .05)
        for f in range(0, F + 2, 2):
            t = f / fps - boom
            k = max(.001, st.smooth((t + .1) / .3) * (2.7 - 1.1 * st.smooth((t - .4) / 2)))
            core.scale = (k, k, k * .92)
            core.keyframe_insert("scale", frame=f)
            lamp.data.energy = 0 if t < -.1 else 7.5 * math.exp(-max(0, t) * .9) + 1.8
            lamp.data.keyframe_insert("energy", frame=f)
        for i in range(1):                                 # one faint ring of cloud pushed outward by the blast
            m, n, _ = st.material("shock")
            g = n.add("ShaderNodeTexCoord").outputs["Object"]
            d = n.add("ShaderNodeVectorMath", {0: g}, operation="LENGTH").outputs["Value"]
            band = n.math("POWER", n.math("MAXIMUM", n.math("SUBTRACT", 1.0, n.math("MULTIPLY", n.math("ABSOLUTE", n.math("SUBTRACT", d, .86)), 9.0)), 0.0), 1.6)
            n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeEmission", {"Color": (1, .74, .50, 1), "Strength": n.math("MULTIPLY", band, .16)}).outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
            o = st.mesh_obj("shock", [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], m, False)
            o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
            o.location = C + Vector((0, -1 - i, 0))
            st.key(o, "scale", 0, (.001,) * 3)
            st.key(o, "scale", round((boom + .25 * i) * fps), (.001,) * 3)
            st.key(o, "scale", max(F, round((boom + 3) * fps)), (30 - 9 * i,) * 3)

        def place(i, t):
            u = st.smooth((t - boom - .012 * i) / 2.4)
            a, k = i * 2.399, math.sqrt((i + .5) / 30)
            up = max(0, i - 19) / 10
            return (C.x + 7.5 * u * k * math.cos(a) * (1 - .6 * up), C.y - .8 - .05 * i, C.z + 5.2 * u * k * math.sin(a) * (1 - up) + 11 * u * up, .8 + 5.2 * u, st.smooth((t - boom) / .25) * (.95 - .45 * u))
        sun._gas(ctx, 30, place, 1.0, FIRE, 1.5, 6)
    st.camera((-.5, -8.4, 2.05), (.15, 2, 2.65), ctx.move, ctx.amount, F, 29, (1.2, 1.2, 1.2), 6)
    st.grade((.30, .22, .16) if warm else (.30, .40, .48), 16, 80, .45, .55, 1.05, .15)


def trading_post(ctx):
    """The trading station at Vanavara as the shock wave hits: panes burst, barrels roll, a hot wind tears past the log house."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(65)
    hit = 1.1
    _daysky((.070, .080, .170), (1, .42, .15), .62, .5)
    earth = st.surface("yard", (.058, .042, .026), (.180, .135, .088), (.85, .97), 1.0, .9, 12)
    st.terrain("ground", 70, 210, lambda x, y: .05 * st.fbm(x, y, 1.6, 5, 1) + .05 * max(0, y - 16), earth, (0, 20))
    log = st.surface("log", (.062, .038, .022), (.205, .132, .078), (.78, .95), 1.6, .9, 16)
    end = st.surface("logend", (.17, .110, .062), (.36, .255, .155), (.8, .95), 6, .4, 20)
    trim = st.surface("shutter", (.050, .105, .115), (.120, .215, .225), (.65, .85), 2, .4, 16)
    X, Y, W, D, H = 2.55, 2.6, 5.4, 4.6, 2.75              # the house stands to the right, its porch facing us
    n = 13
    for i in range(n):
        z = .12 + i * .205
        for y in (Y, Y + D):
            st.tube("log", [(X - W / 2 - .28, y, z), (X, y, z), (X + W / 2 + .28, y, z)], .112, log)
        for x in (X - W / 2, X + W / 2):
            st.tube("log", [(x, Y - .28, z + .10), (x, Y + D / 2, z + .10), (x, Y + D + .28, z + .10)], .112, log)
            for y in (Y - .29,):
                st.lathe("cut", [(0, 0), (.108, 0)], end, 18).location = (x, y, z + .10)
                bpy.context.scene.collection.objects[-1].rotation_euler = (math.pi / 2, 0, 0)
    v = [(X - W / 2 - .55, Y - .9, H - .12), (X + W / 2 + .55, Y - .9, H - .12), (X + W / 2 + .55, Y + D / 2, H + 1.9), (X - W / 2 - .55, Y + D / 2, H + 1.9), (X - W / 2 - .55, Y + D + .6, H - .12), (X + W / 2 + .55, Y + D + .6, H - .12)]
    shingle = dr.blocks("shingle", (.045, .034, .026), (.150, .118, .092), (.012, .009, .007), (1.6, 1.6, 1.6), 1.0, .8, (.8, .95))
    roof = st.mesh_obj("roof", v, [(0, 1, 2, 3), (3, 2, 5, 4)], shingle, False)
    roof.modifiers.new("t", "SOLIDIFY").thickness = .12
    st.mesh_obj("gable", [(X - W / 2, Y + .02, H - .05), (X - W / 2, Y + D, H - .05), (X - W / 2, Y + D / 2, H + 1.75)], [(0, 1, 2)], log, False)
    st.box("porch", (W + .5, 1.5, .16), (X, Y - .85, .16), log, .02)
    for x in (X - W / 2 - .1, X - .3, X + W / 2):
        st.tube("post", [(x, Y - 1.45, .2), (x, Y - 1.45, 1.4), (x, Y - 1.42, H - .15)], .07, log)
    st.box("eave", (W + 1.1, .10, .14), (X, Y - 1.45, H - .12), log, .02)
    glow = st.glow("hearth", (1, .52, .20), .8)
    st.box("door", (.95, .10, 1.95), (X + .55, Y - .13, 1.22), trim, .02)
    glass = dr.glass("shard", (.85, .92, 1), 1.3)
    for wx in (X - 1.55, X + 1.95):
        st.box("dark", (.98, .06, 1.02), (wx, Y - .11, 1.55), glow, 0)
        for dx, dz, sx, sz in ((0, .56, 1.18, .12), (0, -.56, 1.24, .13), (.55, 0, .11, 1.1), (-.55, 0, .11, 1.1), (0, 0, .045, 1.05), (0, .1, 1.0, .045)):
            st.box("sash", (sx, .12, sz), (wx + dx, Y - .16, 1.55 + dz), trim, .012)
        for s in (-1, 1):
            o = st.box("shutter", (.50, .05, 1.08), (wx + s * .86, Y - .17, 1.55), trim, .015)
            for f in range(0, F + 3, 3):
                t = f / fps - hit
                o.rotation_euler = (0, 0, 0 if t < 0 else s * (.9 * math.exp(-t * .5) * abs(math.sin(t * 7 + wx)) + .12))
                o.keyframe_insert("rotation_euler", frame=f)
        for i in range(46):                                # the panes leave their frames
            s = r.uniform(.04, .13)
            p0 = Vector((wx + r.uniform(-.45, .45), Y - .20, 1.55 + r.uniform(-.48, .48)))
            o = st.mesh_obj("shard", [(0, 0, 0), (s, 0, r.uniform(-.3, .3) * s), (s * r.uniform(.2, .8), 0, s)], [(0, 1, 2)], glass, False)
            vel, w = Vector((r.uniform(-2.0, .8), r.uniform(-4.4, -1.4), r.uniform(-.3, 2.2))), [r.uniform(-9, 9) for _ in range(3)]
            for f in range(0, F + 2, 2):
                t = max(0, f / fps - hit)
                p = p0 + vel * t + Vector((0, 0, -3.4 * t * t))
                g = p.z < .03
                if g:
                    p.z = .03
                o.location = p
                if not g:
                    o.rotation_euler = [q * t for q in w]
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("rotation_euler", frame=f)
    # barrels and an axe by the porch: he was hooping a cask
    iron = st.surface("iron", (.020, .019, .019), (.080, .075, .070), (.45, .7), 6, .4, metallic=.5)
    for i, (x, y, go) in enumerate(((.05, .75, 1), (4.2, .5, 0), (-.55, 1.6, 0))):
        e = st.empty("cask", (x, y, .30 if go else .02))
        k = st.empty("spin", (0, 0, 0), e)
        c = st.lathe("cask", [(0, -.40), (.24, -.40), (.31, 0), (.24, .40), (0, .40)], log, 28, k)
        for z in (-.30, -.12, .12, .30):
            st.lathe("hoop", [(.31 - .18 * z * z * 3.2, z - .025), (.325 - .18 * z * z * 3.2, z - .025), (.325 - .18 * z * z * 3.2, z + .025), (.31 - .18 * z * z * 3.2, z + .025)], iron, 28, k)
        if go:
            for f in range(0, F + 2, 2):
                t = max(0, f / fps - hit)
                fall = st.smooth(t / .45)
                d = 1.5 * (1 - math.exp(-t * .9))
                e.location = (x - .15 * d, y - d * .75, .42 - .11 * fall)
                k.rotation_euler = (fall * math.pi / 2, 0, 0)
                e.rotation_euler = (0, 0, 1.3 * fall + d * .3)
                for q, p in ((e, "location"), (e, "rotation_euler"), (k, "rotation_euler")):
                    q.keyframe_insert(p, frame=f)
        else:
            k.location = (0, 0, .40)
    M = sun._folk()
    man, _ = sun._man((1.35, 1.35, .24), .75, M["coat"][0], M["pants"], M["skin"], M["hat"], 1.10, ((2.3, .5), (2.2, .7)), M["beard"])
    for f in range(0, F + 2, 2):                           # the blast lifts him off the porch and sits him down in the yard
        t = max(0, f / fps - hit)
        u = min(1, t / .85)
        man.location = (1.35 + .25 * u, 1.35 - 1.55 * u, .24 * (1 - u) + 1.5 * u * (1 - u) + .04 * u)
        man.rotation_euler = (-1.42 * st.smooth(u * 1.05), .15 * math.sin(math.pi * u), .75 - .55 * u)
        man.keyframe_insert("location", frame=f)
        man.keyframe_insert("rotation_euler", frame=f)
    leaf, bark = _needles()
    kinds = [sun._pine(i + 7, leaf, bark) for i in range(3)]
    for i in range(80):
        x, y = r.uniform(-22, 20), r.uniform(11, 34)
        if -1.0 < x < 6.4 and y < 13:
            continue
        for o in kinds[i % 3]:
            q = dr.copy(o, (x, y, .05 * max(0, y - 16) - .1), (0, 0, r.uniform(0, 6)), r.uniform(.8, 1.6))
            for f in range(0, F + 4, 4):
                t = f / fps - hit
                k = 0 if t < 0 else .34 * math.exp(-t * .55) * (1 + .35 * math.sin(t * 8 + i))
                q.rotation_euler = (k + .02 * math.sin(f / fps * 1.4 + i), 0, q.rotation_euler[2])
                q.keyframe_insert("rotation_euler", frame=f)
    fence = [(-4.6 + i * .62, 5.6 + .05 * i) for i in range(6)]
    for x, y in fence:
        st.tube("stake", [(x, y, 0), (x, y, .6), (x + .02, y, 1.15)], .05, log)
    for z in (.45, .9):
        st.tube("bar", [(fence[0][0], fence[0][1], z), (-3, 5.72, z + .03), (fence[-1][0], fence[-1][1], z)], .04, log)
    # the fire in the north, dust and torn needles in the wind
    C = Vector((-4.6, 48, 15.0))

    def place(i, t):
        a, k = i * 2.399, math.sqrt((i + .5) / 24)
        u = .55 + .10 * t
        return (C.x + 11 * u * k * math.cos(a), C.y + .05 * i, C.z + 7 * u * k * math.sin(a), 6.0 * u + 1.2, 1.0)
    sun._gas(ctx, 24, place, 1.0, FIRE, 1.1, 8)
    burst = _core("burst", C + Vector((0, -4, 0)), 5)
    burst.scale = (2.0, 2.0, 2.0)
    bit = st.surface("debris", (.06, .045, .025), (.20, .155, .085), (.8, .95), 4, .3)
    for i in range(150):
        s = r.uniform(.010, .034)
        o = st.box("bit", (s, s * r.uniform(2, 5), s * .5), (0, 0, 0), bit, 0)
        x, y0, z, v, w = r.uniform(-4.5, 4.5), r.uniform(1, 13), r.uniform(.1, 3.9), r.uniform(4, 10), r.uniform(3, 11)
        for f in range(0, F + 3, 3):
            t = max(0, f / fps - hit + .15)
            k = 7 * (1 - math.exp(-t * .55))
            o.location = (x + .25 * k * math.sin(i), y0 + 9 * (t <= 0) - v * .18 * k, z - .05 * k + .15 * math.sin(t * 3 + i))
            o.rotation_euler = (w * t, w * .7 * t, i)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    low = st.light("SUN", (-3.5, 40, 15), (0, 0, 0), 2.2, (1, .55, .24), .05)
    for f, e in ((0, 2.4), (round(hit * fps) - 4, 2.6), (round(hit * fps), 6.5), (round((hit + 1.2) * fps), 3.2)):
        low.data.energy = e
        low.data.keyframe_insert("energy", frame=f)
    st.light("AREA", (-4.2, -5.6, 4.8), (.4, 0, .8), 330, (1, .74, .52), 3).visible_glossy = False
    st.light("AREA", (4.6, -4.5, 4.4), (2, 1, 1), 170, (.62, .76, 1), 2.4).visible_glossy = False
    st.camera((-.5, -8.2, 2.0), (.15, 2, 2.35), ctx.move, ctx.amount, F, 30, (1.5, 1.0, 1.1), 6)
    st.grade((.46, .24, .12), 13, 70, .50, .5, 1.0, .25)


def fallen_forest(ctx):
    """Tunguska, 1927: millions of trunks lying in rows, all pointing away from one place. view=rows: Kulik's party looks over the hills. view=centre: the bare trees still standing upright, and no crater."""
    centre, F, r = ctx.p.get("view", "rows") == "centre", ctx.frames, random.Random(1927)
    _daysky((.085, .165, .330), (.95, .70, .46), .70, .75)
    peat = st.surface("peat", (.034, .030, .016), (.140, .120, .066), (.85, .97), 1.0, .9, 11)
    hill = lambda x, y: .07 * st.fbm(x, y, 2.0, 5, 1) + (2.6 * st.smooth((y - 9) / 26) + 1.6 * st.smooth((y - 14) / 20) * st.fbm(x, y, 13, 4, 6)) * (1 if not centre else .45)
    st.terrain("ground", 100, 260, hill, peat, (0, 34))
    dead = st.surface("deadwood", (.110, .098, .084), (.330, .305, .265), (.75, .92), 1.4, .9, 15)
    char = st.surface("charred", (.016, .014, .013), (.085, .075, .066), (.8, .95), 1.6, .9, 15)
    core = Vector((1.5, 62, 0)) if not centre else Vector((.5, 17, 0))

    def trunk(seed, mat, L):
        rr = random.Random(seed)
        o = [st.tube("fallen", [(0, 0, 0), (rr.uniform(-.06, .06), 0, L * .5), (0, 0, L)], .125, mat, None, lambda u: 1.15 - .85 * u)]
        for _ in range(9):
            z, a, l = rr.uniform(.35, .95) * L, rr.uniform(0, TAU), rr.uniform(.18, .55)
            o.append(st.tube("snag", [(0, 0, z), (l * .5 * math.cos(a), l * .5 * math.sin(a), z + .08), (l * math.cos(a), l * math.sin(a), z + .22)], .020, mat, None, lambda u: 1.1 - .8 * u))
        for i in range(8):                                 # roots torn out of the ground
            a, l = TAU * i / 8 + rr.uniform(-.2, .2), rr.uniform(.35, .75)
            o.append(st.tube("root", [(0, 0, .06), (l * .5 * math.cos(a), l * .5 * math.sin(a), -.06), (l * math.cos(a), l * math.sin(a), -.02 + rr.uniform(-.12, .16))], .045, mat, None, lambda u: 1.2 - .95 * u))
        bpy.ops.object.select_all(action="DESELECT")
        for q in o:
            q.select_set(True)
        bpy.context.view_layer.objects.active = o[0]
        bpy.ops.object.convert(target="MESH")
        bpy.ops.object.join()
        return dr.hide(bpy.context.view_layer.objects.active)
    lying = [trunk(i, dead if i % 3 else char, 4.6 + .6 * i) for i in range(5)]
    count = 620 if not centre else 230
    for i in range(count):
        y = 2.6 + 46 * r.random() ** 1.35
        x = r.uniform(-1, 1) * (4.5 + y * .62)
        if y < 5.2 and -2.4 < x < 2.9:
            continue
        if centre and (Vector((x, y, 0)) - core).length < 9:
            continue
        d = Vector((x, y, 0)) - core
        a = math.atan2(d.y, d.x) + r.uniform(-.10, .10)
        o = dr.copy(r.choice(lying), (x, y, hill(x, y) + .12), (0, math.pi / 2 - r.uniform(0, .05), 0), r.uniform(.7, 1.15))
        o.rotation_euler = (0, math.pi / 2 + r.uniform(-.07, .01), a)
    if centre:                                             # the telegraph-pole trees
        poles = []
        for i in range(4):
            rr, L = random.Random(i + 50), 5.4 + .7 * i
            o = [st.tube("bare", [(0, 0, -.3), (rr.uniform(-.1, .1), rr.uniform(-.1, .1), L * .5), (rr.uniform(-.12, .12), 0, L)], .135, char if i % 2 else dead, None, lambda u: 1.15 - .65 * u)]
            for _ in range(7):
                z, a, l = rr.uniform(.3, .95) * L, rr.uniform(0, TAU), rr.uniform(.10, .32)
                o.append(st.tube("stub", [(0, 0, z), (l * .6 * math.cos(a), l * .6 * math.sin(a), z + .05), (l * math.cos(a), l * math.sin(a), z + .12)], .024, char if i % 2 else dead, None, lambda u: 1.1 - .7 * u))
            poles.append([dr.hide(q) for q in o])
        for i in range(130):
            y = r.uniform(5.5, 30)
            x = r.uniform(-1, 1) * (3 + y * .55)
            if y < 8 and abs(x) < 1.4:
                continue
            a, s, tip = r.uniform(0, 6), r.uniform(.75, 1.25), (r.uniform(-.05, .05), r.uniform(-.05, .05))
            for q in poles[i % 4]:
                dr.copy(q, (x, y, hill(x, y)), (*tip, a), s)
        m, n, b = st.material("bog")
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.012, .014, .011, 1), .05
        for i in range(9):                                 # black pools where they hoped to find a crater
            x, y, s = r.uniform(-4, 4.5), 2.6 + i * 1.3, r.uniform(.6, 1.5)
            p = [(x + s * (1 + .2 * math.sin(3 * t + i)) * math.cos(t), y + .5 * s * (1 + .2 * math.cos(2 * t + i)) * math.sin(t), hill(x, y) + .05) for t in [TAU * q / 40 for q in range(40)]]
            st.mesh_obj("pool", p, [tuple(range(40))], m, False)
    M = sun._folk()
    kulik, _ = sun._man((1.42, .9, .02), .35 if not centre else .8, M["coat"][1], M["pants"], M["skin"], M["hat"], 1.10, ((.1, .2), (2.05, .25)) if not centre else ((1.0, .9), (.9, .9)), M["beard"])
    dr.swing(kulik, ctx, .03, .9, 0, 2, base=kulik.rotation_euler[2])
    sun._man((2.65, 2.1, .02), -.3, M["coat"][0], M["pants"], M["skin"], M["hat"], 1.05, ((.3, .9), (.2, .2)))
    brass = st.bronze("theodolite", .04, 6)
    wood = st.surface("tripodwood", (.10, .060, .032), (.26, .165, .092), (.6, .8), 3, .4, 16)
    tx, ty = 2.15, .15
    for i in range(3):
        a = TAU * i / 3 + .4
        st.tube("tripod", [(tx + .42 * math.cos(a), ty + .42 * math.sin(a), 0), (tx + .2 * math.cos(a), ty + .2 * math.sin(a), .65), (tx, ty, 1.28)], .024, wood)
    st.lathe("plate", [(0, 0), (.13, 0), (.13, .05), (.05, .08), (.05, .16), (0, .16)], brass, 28).location = (tx, ty, 1.27)
    sc = st.lathe("scope", [(0, -.24), (.035, -.24), (.045, .10), (.06, .12), (.06, .24), (0, .24)], brass, 24)
    sc.location, sc.rotation_euler = (tx, ty, 1.50), (-math.pi / 2 + .08, 0, -.3)
    st.lathe("pack", [(0, 0), (.26, .02), (.30, .22), (.24, .48), (.10, .56), (0, .57)], st.surface("canvas", (.13, .115, .070), (.30, .270, .175), (.85, .95), 2, .5, 18), 22).location = (3.35, .55, 0)
    dry = st.surface("sedge", (.060, .056, .024), (.215, .185, .090), (.8, .95), 3, .3)
    for i in range(6):
        t = dr.hide(dr.tuft("sedge", dry, 28, .34, .20, i))
        for _ in range(20):
            x, y = r.uniform(-5, 5), r.uniform(-3.4, 9)
            dr.copy(t, (x, y, hill(x, y)), (0, 0, r.random() * 6), r.uniform(.6, 1.3))
    if not centre:                                         # one great trunk close to us, roots and all
        o = dr.copy(lying[1], (-3.7, 2.3, .20), (0, 0, 0), 1.15)
        o.rotation_euler = (0, math.pi / 2 - .02, 1.9)
    st.light("SUN", (6, -2, 6), (0, 4, 0), 2.7, (1, .82, .60), .04)
    st.light("AREA", (-4.4, -5.6, 5), (0, 0, .8), 260, (.76, .86, 1), 3).visible_glossy = False
    st.camera((-.5, -8.4, 2.5), (.15, 2, 2.35), ctx.move, ctx.amount, F, 29, (1.5, .8, 1.2), 6)
    st.grade((.58, .48, .36), 14, 85, .32, .6, 1.0, .10)


def bright_midnight(ctx):
    """An English garden at midnight, 30 June 1908: the sky still burns pink and gold, and the astronomer cannot find a single star."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(630)
    _daysky((.070, .070, .260), (1, .42, .17), .80, .6)
    lawn = st.surface("lawn", (.012, .030, .012), (.052, .100, .034), (.85, .97), 1.4, .8, 16)
    st.terrain("ground", 80, 200, lambda x, y: .04 * st.fbm(x, y, 1.8, 4, 1), lawn, (0, 24))
    flag = dr.blocks("flagstones", (.11, .105, .095), (.28, .265, .240), (.05, .048, .042), (1.2, 1.2, 1.2), 1.0, .5, (.7, .9))
    st.box("terrace", (9, 6.4, .12), (0, -.6, .02), flag, .02)
    brick = dr.blocks("brick", (.115, .044, .030), (.29, .120, .080), (.17, .155, .135), (3.4, 3.4, 3.4), 1.0, .6, (.75, .92))
    stone = st.surface("coping", (.20, .19, .165), (.42, .40, .355), (.7, .9), 2, .4, 14)
    for x, w in ((-3.6, 4.2), (3.9, 3.6)):
        st.box("wall", (w, .30, .95), (x, 3.0, .5), brick, .01)
        st.box("coping", (w + .1, .42, .10), (x, 3.0, 1.02), stone, .02)
    for x in (-1.35, 1.95):
        st.box("pillar", (.46, .46, 1.35), (x, 3.0, .68), brick, .01)
        st.lathe("urn", [(0, 0), (.16, 0), (.08, .08), (.10, .14), (.24, .30), (.27, .44), (.22, .44), (0, .38)], stone, 32).location = (x, 3.0, 1.38)
    # rooftops and a church tower beyond, black against the glow
    dark = st.surface("roofdark", (.016, .016, .022), (.055, .050, .056), (.8, .95), 1.2, .5, 12)
    lit = st.glow("window", (1, .60, .26), 1.3)
    for i in range(20):
        x, y, w, h = -15 + i * 1.6 + r.uniform(-.3, .3), 15 + r.uniform(0, 7), r.uniform(1.8, 2.6), r.uniform(1.8, 3.2)
        st.box("house", (w, 2.2, h), (x, y, h / 2), dark, 0)
        st.mesh_obj("roof", [(x - w / 2 - .1, y - 1.2, h), (x + w / 2 + .1, y - 1.2, h), (x + w / 2 + .1, y + 1.2, h), (x - w / 2 - .1, y + 1.2, h), (x - w / 2, y, h + 1.1), (x + w / 2, y, h + 1.1)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], dark, False)
        st.box("chimney", (.32, .4, .9), (x + r.uniform(-.6, .6), y, h + 1.15), dark, 0)
        if r.random() < .5:
            st.box("pane", (.26, .04, .40), (x + r.uniform(-.5, .5), y - 1.13, h * .62), lit, 0)
    cx, cy = -2.4, 21
    st.box("tower", (2.1, 2.1, 7.6), (cx, cy, 3.8), dark, .02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            st.lathe("pinnacle", [(.16, 0), (.12, .7), (0, 1.7)], dark, 8).location = (cx + sx * .95, cy + sy * .95, 7.5)
    st.lathe("dial", [(0, 0), (.62, 0)], st.glow("dial", (1, .86, .62), .95), 40).location = (cx, cy - 1.08, 5.9)
    bpy.context.scene.collection.objects[-1].rotation_euler = (math.pi / 2, 0, 0)
    for L, w, a in ((.50, .07, .03), (.34, .09, -.02)):    # midnight exactly
        st.box("hand", (w, .03, L), (cx + L / 2 * math.sin(a), cy - 1.12, 5.9 + L / 2 * math.cos(a)), dark, 0, (0, a, 0))
    # noctilucent-looking bands: high thin cloud that keeps the light
    r2 = random.Random(8)
    P = [(r2.uniform(-26, 26), r2.uniform(5, 27), r2.uniform(4, 9)) for _ in range(20)]

    def place(i, t):
        return (P[i][0] + .25 * t, 60 + i * .1, P[i][1], P[i][2], .55 + .25 * math.sin(t * .6 + i))
    sun._gas(ctx, 20, place, 1.0, ((1, .56, .30), (1, .40, .36), (1, .76, .44), (.86, .50, .62)), .60, 9)
    for o in [q for q in bpy.context.scene.collection.objects if q.name.startswith("puff")]:
        o.data.transform(__import__("mathutils").Matrix.Diagonal((2.6, 1, .42, 1)))
        if o.animation_data:
            for fc in o.animation_data.action.fcurves:
                if fc.data_path == "rotation_euler":
                    for kp in fc.keyframe_points:
                        kp.co[1] = .10
    # the refractor on its iron stand, and the astronomer giving up
    brass, iron = st.bronze("refractor", .04, 5), st.surface("blackiron", (.010, .011, .012), (.042, .044, .046), (.35, .6), 5, .3, metallic=.6)
    tx, ty = 1.55, .85
    st.lathe("pillarstand", [(0, 0), (.46, 0), (.44, .06), (.18, .16), (.11, .34), (.095, 1.25), (.16, 1.32), (.16, 1.42), (0, 1.42)], iron, 36).location = (tx, ty, .08)
    for i in range(3):
        a = TAU * i / 3 + .5
        st.tube("claw", [(tx, ty, .40), (tx + .40 * math.cos(a), ty + .40 * math.sin(a), .26), (tx + .66 * math.cos(a), ty + .66 * math.sin(a), .10)], .05, iron)
    tel = st.empty("tel", (tx, ty, 1.66))
    tel.rotation_euler = (math.radians(-6), math.radians(-48), 0)
    st.lathe("tube", [(0, -1.05), (.055, -1.05), (.055, -.86), (.085, -.84), (.085, -.70), (.125, -.68), (.125, 1.02), (.16, 1.04), (.16, 1.36), (.14, 1.36), (.14, 1.10), (0, 1.08)], brass, 40, tel)
    for z in (-.55, 0, .62):
        st.lathe("ring", [(.124, z - .03), (.145, z - .025), (.145, z + .025), (.124, z + .03)], iron, 36, tel)
    st.lathe("finder", [(0, -.80), (.03, -.80), (.035, -.10), (0, -.10)], brass, 18, tel).location = (0, -.19, 0)
    for f in range(0, F + 4, 4):                           # still hunting for a star
        t = f / fps
        tel.rotation_euler = (math.radians(-6), math.radians(-48 + 7 * math.sin(t * .8)), .10 * math.sin(t * .5))
        tel.keyframe_insert("rotation_euler", frame=f)
    M = sun._folk()
    man, _ = sun._man((2.75, .55, .08), 1.25, M["coat"][1], M["pants"], M["skin"], M["hat"], 1.10, ((2.35, .9), (.5, 1.2)), M["beard"])
    dr.swing(man, ctx, .04, 1.0, 0, 2, base=1.25)
    # a small table: star chart, a watch, a cup of tea; roses along the wall
    wood = sun._panel("gardentable", (.060, .034, .020), (.175, .105, .062))
    st.lathe("table", [(0, .74), (.44, .74), (.45, .78), (0, .79)], wood, 40).location = (3.45, -.35, .08)
    st.tube("tleg", [(3.45, -.35, .1), (3.45, -.35, .5), (3.45, -.35, .84)], .05, iron)
    paper = st.surface("chart", (.045, .070, .150), (.090, .130, .240), (.85, .95), 3, .1)
    st.box("chart", (.46, .34, .008), (3.40, -.36, .885), paper, 0, (0, 0, .3))
    st.lathe("cup", [(0, 0), (.04, 0), (.065, .09), (.06, .09), (.035, .01), (0, .01)], stone, 24).location = (3.72, -.55, .87)
    leaf = st.surface("roseleaf", (.010, .034, .014), (.040, .095, .036), (.7, .9), 5, .4)
    rose = [st.surface("rose%d" % i, a, b, (.6, .8), 6, .5) for i, (a, b) in enumerate((((.30, .02, .035), (.62, .075, .10)), ((.55, .30, .28), (.85, .60, .55))))]
    v, f = [], []
    for i in range(1500):
        x = r.choice((r.uniform(-5.4, -1.7), r.uniform(2.3, 5.6)))
        y, z = 2.62 + r.gauss(0, .16), abs(r.gauss(.35, .34)) + .08
        a, s, tt = r.uniform(0, TAU), r.uniform(.05, .10), r.uniform(-.7, .7)
        k = len(v)
        v += [(x, y, z), (x + s * math.cos(a), y + s * math.sin(a) * .6, z + s * tt + .03), (x + 1.7 * s * math.cos(a + .3), y + s * math.sin(a + .3), z + s * tt), (x + s * math.cos(a + .8), y + s * math.sin(a + .8) * .6, z + s * tt - .02)]
        f.append((k, k + 1, k + 2, k + 3))
    st.mesh_obj("bush", v, f, leaf, False)
    for i in range(60):
        x = r.choice((r.uniform(-5.2, -1.8), r.uniform(2.4, 5.4)))
        o = st.rock("rose", (.065, .065, .055), rose[i % 2], i % 6, 3, .35)
        o.location = (x, 2.42 + r.uniform(-.08, .1), r.uniform(.2, .95))
    st.light("SUN", (-2, 24, 7), (0, 0, 0), 1.7, (1, .56, .34), .30)
    st.light("AREA", (-4.2, -5.6, 4.8), (.4, 0, .8), 250, (.78, .78, 1), 3).visible_glossy = False
    st.light("AREA", (4.8, -3.0, 4.2), (1.8, .5, 1.2), 150, (1, .70, .50), 2).visible_glossy = False
    st.camera((-.5, -8.0, 2.1), (.15, 2, 2.45), ctx.move, ctx.amount, F, 30, (1.7, .8, 1.5), 5)
    st.grade((.46, .25, .20), 14, 80, .40, .55, 1.0, .20)


def _asteroid(name, R, seed, loc, scale=(1, 1, 1), hot=False):
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    k = 1 / R
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 2.2 * k, "Detail": 11, "Roughness": .68}).outputs[0]
    v = n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 5.0 * k, "Randomness": 1.0}).outputs[0]
    n.link(n.ramp(n.math("ADD", n.math("MULTIPLY", a, .75), n.math("MULTIPLY", v, .25)), [(.30, (.030, .026, .024)), (.62, (.200, .180, .160)), (.80, (.34, .31, .28))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .95
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", a, n.math("MULTIPLY", v, .4)), "Strength": .9, "Distance": .12 * R}).outputs[0], b.inputs["Normal"])
    if hot:
        f = n.add("ShaderNodeLayerWeight", {"Blend": .45}).outputs["Facing"]
        crack = n.math("POWER", n.add("ShaderNodeMapRange", {"Value": v, "From Min": .42, "From Max": .05}).outputs[0], 3.0)
        n.link(n.ramp(f, [(.2, (1, .28, .05)), (.9, (1, .66, .24))]), b.inputs["Emission Color"])
        n.link(n.math("ADD", n.math("MULTIPLY", crack, 2.4), n.math("MULTIPLY", n.math("POWER", f, 2.4), 5.0)), b.inputs["Emission Strength"])
    o = st.rock(name, (R * scale[0], R * scale[1], R * scale[2]), m, seed, 6, .20)
    o.location = loc
    return o


def air_burst(ctx):
    """High over Siberia, the curve of the Earth below: an asteroid ploughs into the air, burns, and bursts before it reaches the ground."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(6)
    burst = max(1.7, F / fps * .50)
    st.world_stars(1.5, (.006, .012, .030))
    m, n, b = st.material("siberia")                       # land from above: forest, rivers, scattered cloud
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    q = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .16, "Detail": 12, "Roughness": .62}).outputs[0]
    riv = n.math("ABSOLUTE", n.math("SUBTRACT", n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .07, "Detail": 5, "Distortion": 1.4}).outputs[0], .5))
    cl = n.add("ShaderNodeMapRange", {"Value": n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .11, "Detail": 11, "Roughness": .66, "Distortion": .8}).outputs[0], "From Min": .53, "From Max": .70}).outputs[0]
    land = n.ramp(q, [(.35, (.012, .034, .016)), (.55, (.036, .062, .026)), (.72, (.110, .100, .055))])
    wet = n.add("ShaderNodeMix", {0: n.math("LESS_THAN", riv, .006), 6: land, 7: (.05, .10, .16, 1)}, data_type="RGBA").outputs[2]
    n.link(n.add("ShaderNodeMix", {0: cl, 6: wet, 7: (.82, .84, .88, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .85
    R = 120
    o = dr.ball("earth", R, m, (0, 62, -R - 9), None, 1, 160)
    st.key(o, "rotation_euler", 0, (.6, .3, 0))
    st.key(o, "rotation_euler", F, (.6 + .004 * F / fps, .3 + .006 * F / fps, 0))
    for k, (s, c, e) in enumerate(((1.010, (.30, .58, 1), 1.1), (1.030, (.16, .38, 1), .7))):
        a = dr.ball("air", R * s, dr.glass("air%d" % k, c, e), (0, 62, -R - 9), None, 1, 160)
        a.visible_shadow = False
    rock = st.surface("perch", (.050, .047, .046), (.19, .175, .165), (.85, .95), 1.6, .9, 9)
    st.rock("perch", (2.7, 1.8, 1.0), rock, 12, 5, .18).location = (-1.1, -2.2, -1.08)
    A, B = Vector((-3.4, 17, 12.2)), Vector((2.0, 14.5, 4.35))
    d = (B - A).normalized()
    at = lambda t: A.lerp(B, min(1, .12 + .88 * t / burst))
    body = _asteroid("bolide", 1.05, 3, A, (1.15, .95, .9), True)
    for f in range(0, F + 2, 2):
        t = f / fps
        body.location = at(t)
        k = 1 - st.smooth((t - burst + .05) / .25)
        body.scale, body.rotation_euler = (max(.001, k),) * 3, (t * 1.3, t * .9, t * .5)
        for p in ("location", "scale", "rotation_euler"):
            body.keyframe_insert(p, frame=f)
    jit = [(r.uniform(-1, 1), r.uniform(-1, 1), r.random()) for _ in range(60)]

    def trail(i, t):
        u = i / 27
        p = at(t) - d * (.3 + 12 * u ** 1.2)
        fade = 1 - .75 * st.smooth((t - burst) / 1.2)
        return (p.x + jit[i][0] * .8 * u, p.y - .4 + .03 * i, p.z + jit[i][1] * .8 * u, 1.35 + 1.0 * u, (1.25 * (1 - u) + .15) * fade)
    sun._gas(ctx, 28, trail, 1.0, FIRE, 2.3, 3)

    def boom(i, t):
        u = st.smooth((t - burst - .008 * i) / 1.7)
        a, k = i * 2.399, math.sqrt((i + .5) / 26)
        return (B.x + 3.9 * u * k * math.cos(a), B.y - 1.2 - .03 * i, B.z + 3.3 * u * k * math.sin(a), .3 + 2.7 * u, st.smooth((t - burst) / .15) * (1.7 - .95 * u))
    sun._gas(ctx, 26, boom, 1.0, FIRE, 2.2, 4)
    core = _core("flash", B + Vector((0, -2.4, 0)), 8, (1, .44, .14), .8)
    lamp = st.light("POINT", B + Vector((-1.5, -7, 0)), (0, 0, 0), 0, (1, .70, .40), 1.0)
    for f in range(0, F + 2, 2):
        t = f / fps - burst
        k = max(.001, st.smooth((t + .05) / .16) * (1.05 * math.exp(-max(0, t) * 1.0) + .22))
        core.scale = (k, k, k)
        core.keyframe_insert("scale", frame=f)
        lamp.data.energy = 200 + (0 if t < 0 else 3600 * math.exp(-t * 1.1))
        lamp.data.keyframe_insert("energy", frame=f)
    hot = st.glow("fragment", (1, .52, .16), 7)
    for i in range(44):                                    # splinters that burn out on the way down
        v = Vector((r.gauss(0, 1), r.gauss(-.4, .6), r.gauss(-.1, 1))).normalized() * r.uniform(1.2, 4.4) + d * 1.4
        s = r.uniform(.015, .05)
        o = st.box("fragment", (s, s, s * 7), B, hot, 0)
        o.visible_shadow = False
        o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
        life = r.uniform(1.0, 2.6)
        for f in range(0, F + 3, 3):
            t = max(0, f / fps - burst)
            o.location = B + v * (1 - math.exp(-t * .9)) * 1.3 + Vector((0, 0, -.18 * t * t))
            q = 0.001 if t <= 0 else max(.001, 1 - t / life)
            o.scale = (q, q, q)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    st.light("SUN", (-8, 2, 9), (0, 40, 0), 3.0, (1, .92, .80), .01)
    st.light("AREA", (-4.4, -5.4, 5), (-.8, -2, 0), 210, (.62, .76, 1), 2.6).visible_glossy = False
    st.light("AREA", (4.2, 1, 5), (-.6, -2, 0), 260, (1, .58, .28), 2).visible_glossy = False
    st.camera((-.4, -8.4, 2.4), (.15, 0, 2.55), ctx.move, ctx.amount, F, 31, (.8, 8, 4), 6)
    st.grade(bloom=.60, threshold=1.0, exposure=.15)


def asteroid_strike(ctx):
    """NASA's DART, 2022: a boxy spacecraft with two long roll-out solar wings flies straight into a small asteroid, and a fan of dust sprays out."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2022)
    hit = max(1.6, F / fps * .48)
    st.world_stars(1.7, (.010, .012, .020))
    rock = st.surface("perch", (.050, .047, .046), (.19, .175, .165), (.85, .95), 1.6, .9, 9)
    st.rock("perch", (2.7, 1.8, 1.0), rock, 21, 5, .18).location = (-1.1, -2.2, -1.08)
    big = _asteroid("didymos", 5.4, 8, (-6.8, 34, 13.5), (1.05, 1.05, .82))
    st.key(big, "rotation_euler", 0, 0, 2)
    st.key(big, "rotation_euler", F, .10 * F / fps, 2)
    C, R = Vector((2.35, 8.6, 4.6)), 1.75
    small = _asteroid("dimorphos", R, 11, C, (1.08, 1.0, .92))
    st.key(small, "rotation_euler", 0, 0, 2)
    st.key(small, "rotation_euler", F, .05 * F / fps, 2)
    stones = [dr.hide(st.rock("boulder", (1, .8, .7), rock, i, 3, .4)) for i in range(4)]
    for i in range(90):                                    # a rubble pile: boulders all over it
        a, u = r.uniform(0, TAU), r.uniform(-1, 1)
        p = Vector((math.cos(a) * math.sqrt(1 - u * u), math.sin(a) * math.sqrt(1 - u * u), u))
        dr.copy(r.choice(stones), C + Vector((p.x * R * 1.06, p.y * R * .98, p.z * R * .90)), (r.random() * 6, r.random() * 6, 0), R * r.uniform(.02, .10))
    P = C + Vector((-1.25, -1.10, .10))                    # where it strikes
    ship = st.empty("dart", (0, 0, 0))
    foil = st.surface("foil", (.30, .185, .045), (.72, .50, .16), (.18, .38), 7, .9, 22, metallic=.9)
    grey = st.surface("panelgrey", (.26, .27, .28), (.52, .53, .55), (.35, .55), 4, .2, metallic=.4)
    cell = dr.blocks("solarcell", (.012, .022, .070), (.030, .055, .150), (.20, .20, .22), (9, 9, 9), 1.0, .15, (.15, .3))
    st.box("bus", (.46, .46, .52), (0, 0, 0), foil, .03, parent=ship)
    for s in (-1, 1):
        st.box("side", (.47, .02, .40), (0, s * .24, 0), grey, .01, parent=ship)
        st.tube("yoke", [(0, s * .22, 0), (0, s * .32, 0), (0, s * .42, 0)], .025, grey, ship)
        st.box("wing", (.36, 1.75, .014), (0, s * 1.30, 0), cell, 0, (0, .45, 0), ship)
        for x in (-1, 1):
            st.tube("boom", [(x * .165, s * .42, -x * .08), (x * .165, s * 1.3, -x * .08), (x * .165, s * 2.18, -x * .08)], .012, grey, ship)
    st.lathe("eye", [(0, 0), (.10, 0), (.10, .16), (.085, .16), (.085, .05), (0, .05)], grey, 26, ship).location = (0, 0, .26)
    st.lathe("dish", [(0, .02), (.12, .05), (.17, .10), (.175, .10), (.12, .035), (0, 0)], grey, 30, ship).location = (.02, 0, -.34)
    A = Vector((-2.6, -1.4, 5.35))
    way = (P - A).normalized()
    ship.rotation_euler = way.to_track_quat("Z", "X").to_euler()
    for f in range(0, F + 2, 2):
        t = f / fps
        u = min(1, t / hit)
        ship.location = A.lerp(P, .06 + .94 * u ** 1.35)
        k = .95 if t < hit else .001
        ship.scale = (k, k, k)
        ship.keyframe_insert("location", frame=f)
        ship.keyframe_insert("scale", frame=f)
    flame = _core("impact", P + Vector((-.2, -.5, 0)), 9, (1, .66, .40), .7)
    lamp = st.light("POINT", P + Vector((-.5, -.9, .3)), (0, 0, 0), 0, (1, .90, .76), .3)
    for f in range(0, F + 1):
        t = f / fps - hit
        k = max(.001, st.smooth((t + .03) / .08) * .75 * math.exp(-max(0, t) * 2.6))
        flame.scale = (k, k, k)
        flame.keyframe_insert("scale", frame=f)
        lamp.data.energy = 0 if t < 0 else 900 * math.exp(-t * 2.0)
        lamp.data.keyframe_insert("energy", frame=f)
    nrm = (P - C).normalized()
    side = nrm.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(nrm).normalized()
    J = [(r.uniform(0, TAU), r.uniform(.45, 1.0), r.uniform(.5, 1.3)) for _ in range(30)]

    def ejecta(i, t):
        a, k, v = J[i]
        u = 1 - math.exp(-max(0, t - hit) * .75)
        p = P + (nrm * 1.5 + (side * math.cos(a) + up * math.sin(a)) * k * 1.7) * (2.3 * v * u)
        return (p.x, p.y, p.z, .16 + 1.5 * u, st.smooth((t - hit) / .15) * (1.35 - .8 * u))
    sun._gas(ctx, 30, ejecta, 1.0, ((.86, .80, .74), (.62, .66, .76), (1, .84, .64)), 1.15, 5)
    for i in range(110):
        a, k, v = r.uniform(0, TAU), r.uniform(.3, 1.1), r.uniform(.6, 3.2)
        vel = (nrm * 1.5 + (side * math.cos(a) + up * math.sin(a)) * k * 1.6) * v
        s = r.uniform(.012, .06)
        o = dr.copy(stones[i % 4], P, (0, 0, 0), s)
        for f in range(0, F + 3, 3):
            t = max(0, f / fps - hit)
            o.location = P - nrm * (.3 if t <= 0 else 0) + vel * t * .62
            o.rotation_euler = (t * (i % 7), t * (i % 5), 0)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    st.light("SUN", (-9, -5, 7), (0, 6, 1), 4.6, (1, .94, .86), .005)
    st.light("AREA", (-4.4, -5.4, 5), (-.8, -2, 0), 170, (.66, .78, 1), 2.6).visible_glossy = False
    st.light("AREA", (4.4, 0, 4), (-.6, -2, 0), 150, (1, .72, .46), 1.8).visible_glossy = False
    st.camera((-.4, -8.4, 2.4), (.15, 0, 2.55), ctx.move, ctx.amount, F, 31, tuple(P), 6)
    st.grade(bloom=.50, threshold=1.0, exposure=.20)


ALL = (taiga_sky, trading_post, fallen_forest, bright_midnight, air_burst, asteroid_strike)
DAY = ((1, .84, .64), (.62, .78, 1), .9)
HOT = ((1, .74, .50), (1, .48, .24), 1.0)
SPACE = ((.80, .88, 1), (1, .58, .30), 1.0)
SETS = {
    "taiga_sky": dict(hero=(1.2, 3, 2.6), at=(-1.10, -2.6, None), scale=.80, yaw=26, look=(1.2, 4, 4.4), outfit="none", act="amazed", cam=((-.5, -8.4, 2.05), (.15, 2, 2.65), 29), calm=.35, front=dict(at=(-.85, -3.2, None), yaw=0), light=DAY),
    "trading_post": dict(hero=(1.6, 1.0, 1.4), at=(-1.15, -2.3, None), scale=.80, yaw=30, look=(1.2, 1, 1.6), outfit="none", act="brace", cam=((-.5, -8.2, 2.0), (.15, 2, 2.35), 30), calm=.30, front=dict(at=(-.85, -3.0, None), yaw=0), light=HOT),
    "fallen_forest": dict(hero=(1.5, .8, 1.3), at=(-1.10, -2.6, None), scale=.80, yaw=26, look=(1.4, 3, 2.4), outfit="none", act="point", cam=((-.5, -8.4, 2.5), (.15, 2, 2.35), 29), calm=.35, front=dict(at=(-.85, -3.2, None), yaw=0), light=DAY),
    "bright_midnight": dict(hero=(1.6, .85, 1.8), at=(-1.10, -2.3, .08), scale=.80, yaw=28, look=(1.4, 1.5, 3.2), outfit="none", act="amazed", cam=((-.5, -8.0, 2.1), (.15, 2, 2.45), 30), calm=.35, front=dict(at=(-.85, -2.9, .08), yaw=0), light=HOT),
    "air_burst": dict(hero=(1.0, 8, 4.4), at=(-1.15, -2.6, None), scale=.80, yaw=26, look=(1.2, 5, 4.2), outfit="none", act="amazed", cam=((-.4, -8.4, 2.4), (.15, 0, 2.55), 31), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=SPACE),
    "asteroid_strike": dict(hero=(1.2, 7, 4.6), at=(-1.15, -2.6, None), scale=.80, yaw=28, look=(1.2, 5, 4.4), outfit="none", act="point", cam=((-.4, -8.4, 2.4), (.15, 0, 2.55), 31), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=SPACE),
}
