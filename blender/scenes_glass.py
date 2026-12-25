"""HD 189733 b: the blue planet, its twin-looking Earth, the glass storm, Hubble at work, and the smell of rotten eggs."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_ghost as gs
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau


def _get(name, *a, **k):
    return bpy.data.materials.get(name) or st.surface(name, *a, **k)


def _bluemat(name, scale=1.0, glow=.0):
    """Cobalt cloud bands, torn and curled by wind, with pale streaks of glassy cloud."""
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Generated"]
    c = n.add("ShaderNodeVectorMath", {0: co, 1: (.5, .5, .5)}, operation="SUBTRACT").outputs[0]
    warp = n.add("ShaderNodeTexNoise", {"Vector": c, "Scale": 4.2 * scale, "Detail": 9, "Roughness": .62, "Distortion": 1.6}).outputs["Color"]
    c2 = n.add("ShaderNodeVectorMath", {0: c, 1: n.add("ShaderNodeVectorMath", {0: warp, "Scale": .085}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0]
    band = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": c2, "Scale": (1.0, 1.0, 11.0)}).outputs[0], "Scale": 1.5 * scale, "Detail": 10, "Roughness": .60, "Distortion": .5}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": c2, "Scale": (3.0, 3.0, 34.0)}).outputs[0], "Scale": 2.2 * scale, "Detail": 8, "Roughness": .66}).outputs[0]
    v = n.math("ADD", n.math("MULTIPLY", band, .72), n.math("MULTIPLY", fine, .28))
    col = n.ramp(v, [(.34, (.004, .016, .095)), (.44, (.010, .055, .260)), (.52, (.024, .135, .480)), (.60, (.110, .330, .720)), (.70, (.560, .740, .900))])
    n.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .62
    n.link(n.add("ShaderNodeBump", {"Height": v, "Strength": .22, "Distance": .06}).outputs[0], b.inputs["Normal"])
    if glow:
        n.link(col, b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = glow
    return m


def _halo(name, col, power, sharp=5.0):
    m, n, b = st.material(name)
    fc = n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    # brightest just inside the rim, fading to nothing at the edge
    k = n.math("MULTIPLY", n.math("POWER", fc, sharp), n.math("SUBTRACT", 1, n.math("POWER", fc, 40)))
    n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeBsdfTransparent").outputs[0], 1: n.add("ShaderNodeEmission", {"Color": (*col, 1), "Strength": n.math("MULTIPLY", k, power)}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def _planet(ctx, C, R, spin=.05, tilt=.22, glow=0.0, name="blueworld"):
    e = st.empty(name, C)
    e.rotation_euler = (.10, tilt, 0)
    p = dr.ball(name + "ball", R, _bluemat(name + "mat", 1.0, glow), (0, 0, 0), e, 1, 160)
    for f in (0, ctx.frames):
        p.rotation_euler = (0, 0, spin * f / ctx.fps)
        p.keyframe_insert("rotation_euler", frame=f)
    h = dr.ball(name + "air", R * 1.035, _halo(name + "halo", (.20, .52, 1.0), 1.5), (0, 0, 0), e, 1, 120)
    h.visible_shadow = False
    return e


def _moonrock(seed=2, tone=((.060, .062, .070), (.250, .250, .262)), edge=3.2):
    """A cratered grey foreground to stand on, dropping away to open space."""
    m = st.surface("moonletrock", *tone, (.88, .98), 1.5, .9, 12)
    r = random.Random(seed)
    pits = [(r.uniform(-7, 8), r.uniform(-4.5, 5), r.choice((.18, .25, .4, .6, .95))) for _ in range(46)]
    pits = [p for p in pits if (p[0] + 1.1) ** 2 + (p[1] + 2.4) ** 2 > (p[2] + .8) ** 2]

    def z(x, y):
        h = .10 * st.fbm(x, y, 1.8, 7, seed) * (1 - math.exp(-((x + 1.1) / 1.0) ** 2 - ((y + 2.4) / 1.1) ** 2))
        for a, b, q in pits:
            d = math.hypot(x - a, y - b) / q
            if d < 1.6:
                h += q * (.30 * (d * d - 1) if d < 1 else .16 * math.exp(-((d - 1) / .22) ** 2) - .0) * (1 if d < 1 else .9)
        return h - 10 * st.smooth((y - edge - .8 * st.fbm(x, 1, 2.6, 5, seed)) / 4.0)
    st.terrain("moonlet", 22, 420, z, m, (0, 0))
    for i in range(60):
        q = r.uniform(.03, .20)
        x, y = r.uniform(-6, 7), r.uniform(-4.4, 3)
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 > .8:
            st.rock("chip", (q, q * .8, q * .65), m, i % 7, 3, .35).location = (x, y, z(x, y) + q * .2)
    return z


def blue_world(ctx):
    """The deep blue planet HD 189733 b hanging huge over a cratered moonlet, its orange star blazing close beside it."""
    F, fps = ctx.frames, ctx.fps
    st.world_stars(1.2, (.0, .001, .004))
    _moonrock(2)
    _planet(ctx, (2.2, 31, 5.4), 8.2, .045, .30)
    # the star, close and orange, seething
    m, n, b = st.material("orangestar")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "W": 0.0, "Scale": 2.6, "Detail": 9, "Roughness": .66, "Distortion": .6}, noise_dimensions="4D")
    for f in (0, F):
        a.inputs["W"].default_value = .09 * f / fps
        a.inputs["W"].keyframe_insert("default_value", frame=f)
    col = n.ramp(a.outputs[0], [(.34, (.75, .14, .015)), (.52, (1.0, .36, .06)), (.68, (1.0, .74, .32))])
    n.link(n.add("ShaderNodeEmission", {"Color": col, "Strength": 3.4}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    dr.ball("star", 2.3, m, (-9.0, 44, 17.0), None, 1, 90)
    c = dr.ball("corona", 4.4, _halo("coronaglow", (1, .42, .12), .0001), (-9.0, 44, 17.0), None, 1, 60)
    c.visible_shadow = False
    cm = c.data.materials[0]
    nd = st.Nodes(cm.node_tree)
    fc = nd.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    em = nd.add("ShaderNodeEmission", {"Color": (1, .42, .12, 1), "Strength": nd.math("MULTIPLY", nd.math("POWER", nd.math("SUBTRACT", 1, fc), 2.6), .85)}).outputs[0]
    nd.link(nd.add("ShaderNodeAddShader", {0: nd.add("ShaderNodeBsdfTransparent").outputs[0], 1: em}).outputs[0], cm.node_tree.nodes["Material Output"].inputs["Surface"])
    st.light("SUN", (-7.0, -1.0, 8.0), (2.2, 9, 0), 3.4, (1, .72, .46), .01)
    st.light("AREA", (4.6, -4.4, 4.8), (.8, 0, .6), 260, (.36, .56, 1), 3).visible_glossy = False
    st.light("AREA", (-3.8, -5.0, 4.4), (-.4, -1, .8), 150, (1, .84, .66), 2.4).visible_glossy = False
    st.camera((-.5, -8.0, 2.0), (.25, 1.7, 2.65), ctx.move, ctx.amount, F, 29, (1.5, 20, 4), 8)
    st.grade(bloom=.75, threshold=.95, exposure=.12)


def twin_globes(ctx):
    """A dark planetarium hall: Earth and HD 189733 b hang side by side as two great blue globes, almost the same colour."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(63)
    st.world_color((.012, .016, .030), .4)
    floor, wall, brass = gs._planks("hallfloor", (.045, .026, .018), (.150, .092, .060), .28), st.surface("hallwall", (.012, .018, .036), (.038, .052, .090), (.7, .9), 1.2, .3), _get("lampbrass", (.33, .21, .06), (.60, .42, .15), (.2, .35), 5, .2, metallic=1)
    b = floor.node_tree.nodes["Principled BSDF"]
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .5, .12
    st.box("floor", (20, 20, .1), (0, 4, -.05), floor, 0)
    # a round room under a dome pricked with stars
    st.lathe("drum", [(11.2, 0), (11.2, 4.6), (11.0, 4.7), (10.9, 4.9)], wall, 96).location = (.6, .5, 0)
    st.lathe("dome", [(10.9 * math.cos(a), 4.9 + 7.2 * math.sin(a)) for a in [i * math.pi / 2 / 24 for i in range(25)]], wall, 96).location = (.6, .5, 0)
    st.lathe("cornice", [(11.05, 4.55), (10.8, 4.62), (10.75, 4.80), (11.05, 4.90)], brass, 96).location = (.6, .5, 0)
    dot = dr.hide(dr.ball("domestar", 1, st.glow("domestar", (.82, .90, 1), 3.2), (0, 0, 0), None, 1, 8))
    for i in range(420):
        a, u = r.uniform(.05, math.pi - .05), r.random()
        e = u * math.pi / 2 * .96
        s = r.choice((.012, .015, .018, .032))
        dr.copy(dot, (.6 + 10.7 * math.cos(e) * math.cos(a), .5 + 10.7 * math.cos(e) * math.sin(a), 4.95 + 7.05 * math.sin(e)), (0, 0, 0), s)
    for i in range(9):                                      # tall pilasters
        a = math.radians(25 + i * 16.25)
        st.box("pilaster", (.50, .25, 4.5), (.6 + 11.0 * math.cos(a), .5 + 11.0 * math.sin(a), 2.25), _get("pilaster", (.030, .040, .070), (.080, .100, .155), (.5, .7), 2, .2), .03, (0, 0, a - math.pi / 2))
    # Earth
    m, n, b = st.material("globeearth")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    land = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .95, "Detail": 12, "Roughness": .56}).outputs[0]
    isl = n.add("ShaderNodeMapRange", {"Value": land, "From Min": .535, "From Max": .548}).outputs[0]
    ground = n.ramp(n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 3.0, "Detail": 9}).outputs[0], [(.36, (.045, .100, .030)), (.52, (.165, .190, .070)), (.68, (.420, .330, .190))])
    zz = n.math("ABSOLUTE", n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2])
    cap = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", zz, n.math("MULTIPLY", n.math("SUBTRACT", land, .5), .7)), "From Min": 1.20, "From Max": 1.26}).outputs[0]
    base = n.add("ShaderNodeMix", {0: isl, 6: (.010, .060, .230, 1), 7: ground}, data_type="RGBA").outputs[2]
    base = n.add("ShaderNodeMix", {0: cap, 6: base, 7: (.78, .82, .88, 1)}, data_type="RGBA").outputs[2]
    cloud = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, 1, 2.2)}).outputs[0], "Scale": 1.25, "Detail": 12, "Roughness": .64, "Distortion": 1.1}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: n.add("ShaderNodeMapRange", {"Value": cloud, "From Min": .52, "From Max": .68, "To Max": .92}).outputs[0], 6: base, 7: (.80, .84, .88, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": isl, "To Min": .28, "To Max": .75}).outputs[0], b.inputs["Roughness"])
    ring = _get("ringsteel", (.20, .21, .23), (.42, .44, .48), (.2, .35), 4, .1, metallic=.9)
    for x, y, z, R, kind in ((-1.35, 6.6, 3.55, 1.28, "earth"), (2.35, 5.6, 3.35, 1.62, "blue")):
        if kind == "earth":
            e = st.empty("earthglobe", (x, y, z))
            e.rotation_euler = (.12, .40, 0)
            p = dr.ball("earthball", R, m, (0, 0, 0), e, 1, 130)
            for f in (0, F):
                p.rotation_euler = (0, 0, .6 + .10 * f / fps)
                p.keyframe_insert("rotation_euler", frame=f)
            dr.ball("earthair", R * 1.03, _halo("earthhalo", (.25, .55, 1.0), 1.1), (0, 0, 0), e, 1, 90).visible_shadow = False
        else:
            _planet(ctx, (x, y, z), R, .16, .20, .05)
        st.tube("hangrod", [(x, y, z + R), (x, y, z + R + 2), (x, y, z + R + 6)], .018, ring)
        st.lathe("plinth", [(0, .42), (.62, .42), (.66, .38), (.66, .10), (.80, .05), (.80, 0), (0, 0)], _get("pilaster", (.030, .040, .070), (.080, .100, .155), (.5, .7), 2, .2), 60).location = (x, y - .3, 0)
        st.lathe("plinthrim", [(.63, .43), (.67, .43), (.67, .39), (.63, .39)], brass, 60).location = (x, y - .3, 0)
        g = st.glow("nameglow", (.95, .82, .55), 2.4)
        wow._text("EARTH" if kind == "earth" else "HD 189733 b", .30 if kind == "earth" else .27, g, (x, y - 1.30, 1.28), (math.pi / 2, 0, 0), extrude=.006)
        q = st.light("SPOT", (x - 2.6, y - 3.4, z + 2.4), (x, y, z), 620 if kind == "earth" else 900, (1, .93, .84), .3)
        q.data.spot_size = .85
        q.visible_glossy = False
    # rope barrier
    rope = _get("velvet", (.10, .012, .020), (.24, .035, .050), (.6, .85), 7, .4)
    xs = (-3.2, -1.3, .6, 2.5, 4.4)
    for i, x in enumerate(xs):
        st.lathe("stand", [(0, .98), (.045, .95), (.03, .90), (.022, .88), (.022, .06), (.16, .03), (.17, 0), (0, 0)], brass, 28).location = (x, 2.9, 0)
        if i:
            p = xs[i - 1]
            st.tube("velvetrope", [(p, 2.9, .86), ((p + x) / 2, 2.9, .56), (x, 2.9, .86)], .030, rope)
    st.light("AREA", (-3.8, -4.6, 4.4), (-.2, -.6, .9), 170, (1, .82, .62), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -2.0, 5.4), (1, 3, 1), 240, (.40, .58, 1), 3).visible_glossy = False
    st.motes(60, ((-4, 5), (-1, 7), (.5, 5)), .005, st.glow("halldust", (.7, .85, 1), 1.6), F, (.05, 0, .02), 5)
    st.camera((-.5, -7.8, 2.1), (.25, 1.7, 2.55), ctx.move, ctx.amount, F, 29, (.8, 5.5, 2.8), 7)
    st.grade(bloom=.6, threshold=.95, exposure=.42)


def glass_storm(ctx):
    """In the upper air of the blue planet: glowing cobalt clouds tear past, and splinters of glass fly sideways through the wind past a railed platform."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(5400)
    # sky: deep blue above, white hot haze low down
    w = bpy.context.scene.world or bpy.data.worlds.new("w")
    bpy.context.scene.world, w.use_nodes = w, True
    w.node_tree.nodes.clear()
    n = st.Nodes(w.node_tree)
    d = n.add("ShaderNodeTexCoord").outputs["Generated"]
    mp = n.add("ShaderNodeMapping", {"Vector": d, "Scale": (.55, 1.0, 5.2)})
    for f in (0, F):
        mp.inputs["Location"].default_value = (-.085 * f / fps, 0, .010 * f / fps)
        mp.inputs["Location"].keyframe_insert("default_value", frame=f)
    if w.node_tree.animation_data:
        st_linear(w.node_tree)
    a = n.add("ShaderNodeTexNoise", {"Vector": mp.outputs[0], "Scale": 2.1, "Detail": 12, "Roughness": .62, "Distortion": 1.1}).outputs[0]
    z = n.add("ShaderNodeSeparateXYZ", {0: d}).outputs[2]
    k = n.math("ADD", n.math("MULTIPLY", a, 1.05), n.math("MULTIPLY", z, -.75))
    col = n.ramp(k, [(.12, (.001, .005, .034)), (.36, (.004, .026, .150)), (.50, (.012, .085, .360)), (.62, (.060, .230, .600)), (.80, (.380, .620, .850))])
    n.link(n.add("ShaderNodeBackground", {"Color": col, "Strength": .75}).outputs[0], n.add("ShaderNodeOutputWorld").inputs["Surface"])
    # banks of cloud below and beside, streaming to the right
    m, nd, b = st.material("cobaltcloud")
    co = nd.add("ShaderNodeTexCoord").outputs["Object"]
    a = nd.add("ShaderNodeTexNoise", {"Vector": nd.add("ShaderNodeMapping", {"Vector": co, "Scale": (.6, 1, 1.5)}).outputs[0], "Scale": 1.7, "Detail": 10, "Roughness": .66, "Distortion": .7}).outputs[0]
    fc = nd.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    al = nd.math("MULTIPLY", nd.add("ShaderNodeMapRange", {"Value": a, "From Min": .34, "From Max": .66}).outputs[0], nd.math("SUBTRACT", 1, nd.math("POWER", fc, 1.0)))
    cc = nd.ramp(a, [(.36, (.004, .030, .170)), (.54, (.020, .115, .420)), (.74, (.200, .430, .740))])
    lit = nd.add("ShaderNodeAddShader", {0: nd.add("ShaderNodeBsdfDiffuse", {"Color": cc}).outputs[0], 1: nd.add("ShaderNodeEmission", {"Color": cc, "Strength": .14}).outputs[0]}).outputs[0]
    nd.link(nd.add("ShaderNodeMixShader", {0: nd.math("MULTIPLY", al, .85), 1: nd.add("ShaderNodeBsdfTransparent").outputs[0], 2: lit}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    puff = dr.hide(dr.ball("streampuff", 1, m, (0, 0, 0), None, .8, 32))
    T = F / fps
    for i in range(64):
        y = r.uniform(7, 48)
        s, v = r.uniform(1.4, 3.6) * (1 + y * .02), r.uniform(.9, 1.7) * (1.3 if y < 16 else 1)
        zc = r.uniform(-5.5, -1.2) - y * .02 + (r.uniform(6, 15) if i % 4 == 0 else 0)
        x0 = r.uniform(-24, 20)
        o = dr.copy(puff, (0, 0, 0), (r.uniform(-.2, .2), r.uniform(-.1, .1), r.uniform(-.3, .3)), (s * 2.3, s, s * .62))
        o.visible_shadow = False
        for f in (0, F):
            o.location = (x0 + v * f / fps, y, zc)
            o.keyframe_insert("location", frame=f)
    # the glass: long bright slivers on flat, fast paths, tumbling
    g1, g2 = dr.glass("stormglass", (.80, .93, 1.0), 1.0), st.surface("glassglint", (.50, .72, .90), (.86, .95, 1.0), (.03, .08), 3, 0)
    hot = st.glow("glassglow", (.60, .86, 1), 2.6)
    kinds = []
    for i in range(9):
        L, w_ = r.uniform(1.0, 2.2), r.uniform(.07, .17)
        v = [(-L / 2, 0, 0), (-L * .1, w_, .02), (L / 2, 0, 0), (-L * .05, -w_ * .7, -.02), (-L * .05, .0, w_ * .7), (0, 0, -w_ * .5)]
        kinds.append(dr.hide(st.mesh_obj("sliver", v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)], (g2, g1, g2, hot, g2, g1, g2, g2, g1)[i], False)))
    for i in range(900):
        y = -4.6 + 24 * r.random() ** 1.3
        s = r.uniform(.12, .55) * (1 + max(0, y) * .07)
        v = r.uniform(4.2, 7.5)
        span = v * T + 16 + y * .8
        x0, z0 = 9 + y * .4 - r.uniform(0, span), r.uniform(.15, 7.5 + y * .25)
        if y < -1.2 and abs(z0 - 1.2) < 1.3:
            z0 += 2.6                                       # keep the air in front of the cat clear
        o = dr.copy(kinds[i % 9], (0, 0, 0), (0, 0, 0), s)
        for f, t in ((0, 0), (F, T)):
            o.location = (x0 + v * t, y, z0 - .05 * v * t)
            o.rotation_euler = (i + (3 + i % 6) * t, .05 + .10 * math.sin(i), .10 * math.sin(i * 2))
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    # the platform: riveted deck, rail, lamp, and an umbrella that has had a bad day
    deck, steel, brass = _get("deckplate", (.060, .066, .078), (.170, .180, .200), (.35, .55), 5, .4, 14, metallic=.6), _get("ringsteel", (.20, .21, .23), (.42, .44, .48), (.2, .35), 4, .1, metallic=.9), _get("lampbrass", (.33, .21, .06), (.60, .42, .15), (.2, .35), 5, .2, metallic=1)
    st.box("deck", (11, 6.6, .22), (.3, -2.0, -.11), deck, .02)
    for i in range(8):
        st.box("seam", (.025, 6.5, .012), (-5 + i * 1.5, -2.0, .003), steel, 0)
    for j in range(4):
        st.box("seam", (11, .025, .012), (.3, -4.6 + j * 1.75, .003), steel, 0)
    for i in range(8):
        for j in range(4):
            for a_, b_ in ((.12, .12), (1.38, .12), (.12, 1.6), (1.38, 1.6)):
                if j < 3:
                    dr.ball("rivet", .026, steel, (-5 + i * 1.5 + a_, -4.6 + j * 1.75 + b_, .008), None, .5, 8)
    for z_ in (.50, .92):
        st.tube("rail", [(-5, 1.2, z_), (.3, 1.2, z_), (5.8, 1.2, z_)], .030, brass if z_ > .6 else steel)
    for i in range(8):
        st.tube("post", [(-5 + i * 1.5, 1.2, 0), (-5 + i * 1.5, 1.2, .5), (-5 + i * 1.5, 1.2, .95)], .032, steel)
    u = st.empty("umbrella", (1.95, 1.10, .95))
    red = _get("brollyred", (.24, .016, .020), (.46, .045, .045), (.6, .85), 5, .4)
    st.tube("stick", [(0, 0, -.6), (0, 0, .5), (0, 0, 1.55)], .020, steel, u)
    st.tube("hook", [(0, 0, -.6), (.02, 0, -.72), (.09, 0, -.74), (.13, 0, -.65)], .024, gs._wood("hookwood", (.06, .03, .015), (.18, .10, .05)), u)
    for i in range(8):
        a0, a1 = TAU * i / 8, TAU * (i + 1) / 8
        st.tube("rib", [(0, 0, 1.52), (.50 * math.cos(a0), .50 * math.sin(a0), 1.36), (.92 * math.cos(a0), .92 * math.sin(a0), 1.02)], .008, steel, u)
        N = 9
        v, f_ = [], []
        for p in range(N + 1):
            for q in range(N + 1):
                rr, aa = .92 * p / N, a0 + (a1 - a0) * q / N
                v.append((rr * math.cos(aa), rr * math.sin(aa), 1.52 - .16 * (rr / .5) ** 1.75 * (1 if rr < .5 else 1.0) + .03 * math.sin(math.pi * q / N) * p / N))
        rr2 = random.Random(i)
        hole = [(rr2.uniform(2, 8), rr2.uniform(1, 8), rr2.uniform(1.0, 2.2)) for _ in range(2)]
        for p in range(N):
            for q in range(N):
                if all(math.hypot(p + .5 - h[0], q + .5 - h[1]) > h[2] for h in hole):
                    k_ = p * (N + 1) + q
                    f_.append((k_, k_ + 1, k_ + N + 2, k_ + N + 1))
        st.mesh_obj("brolly", v, f_, red, True, u)
    for f in range(0, F + 2, 2):
        t = f / fps
        u.rotation_euler = (.10 + .06 * math.sin(t * 9), .55 + .09 * math.sin(t * 7.3), .2 * math.sin(t * 3))
        u.keyframe_insert("rotation_euler", frame=f)
    st.light("SUN", (-6.0, -3.0, 4.2), (0, 3, 1), 2.3, (.80, .91, 1), .02)
    st.light("AREA", (-3.8, -4.8, 4.6), (.4, .6, .8), 240, (.86, .94, 1), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -2.6, 5.0), (1, 1.5, .8), 320, (.42, .66, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.1), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 29, (1.0, 2.0, 1.8), 6)
    st.grade((.025, .10, .34), 18, 80, .45, .6, .95, .04)


def st_linear(tree):
    """Keep a drifting pattern moving at one even speed."""
    ad = tree.animation_data
    act = ad.action if ad else None
    if not act:
        return
    try:
        curves = act.fcurves
    except AttributeError:
        return
    for c in curves:
        for k in c.keyframe_points:
            k.interpolation = "LINEAR"


def hubble_orbit(ctx):
    """The Hubble Space Telescope high over the blue curve of Earth, its open end pointed at one distant orange star."""
    F, fps = ctx.frames, ctx.fps
    st.world_stars(1.1, (.0, .001, .003))
    _moonrock(9, edge=2.2)
    sun._earth((3.0, 60, -47), 47, F, fps)
    H = st.empty("hubble", (1.75, 9.5, 4.2))
    foil, dark, gold, orange = _get("mli", (.46, .47, .49), (.80, .81, .83), (.16, .30), 6, .9, 10, metallic=.92), _get("aperture", (.004, .004, .005), (.012, .012, .014), (.7, .9)), _get("goldfoil", (.42, .26, .06), (.78, .54, .20), (.15, .3), 6, 1.0, 9, metallic=.95), _get("panelgold", (.18, .085, .015), (.42, .235, .055), (.25, .4), 3, .2, metallic=.5)
    st.lathe("tube", [(0, -2.6), (.86, -2.6), (.92, -2.5), (.92, -.9), (.88, -.85), (.70, -.75), (.70, 1.95), (.73, 1.97), (.73, 2.12), (.66, 2.12), (.64, 1.4), (0, 1.35)], foil, 72, H)
    st.lathe("inside", [(.655, 2.10), (.635, 1.40), (0, 1.37)], dark, 60, H)
    for z in (-2.35, -1.75, -1.15, -.55, .0, .55, 1.1, 1.65):
        R = .925 if z < -.9 else .705
        st.lathe("ring", [(R, z - .025), (R + .022, z - .025), (R + .022, z + .025), (R, z + .025)], _get("ringsteel", (.20, .21, .23), (.42, .44, .48), (.2, .35), 4, .1, metallic=.9), 60, H)
    for i in range(12):
        a = TAU * i / 12
        st.box("bay", (.34, .035, .52), (.925 * math.sin(a), -.925 * math.cos(a), -1.45), gold if i % 3 == 0 else foil, .01, (0, 0, a), H)
    for i in range(4):
        a = TAU * i / 4 + .4
        st.tube("handrail", [(.75 * math.cos(a), .75 * math.sin(a), -.5), (.77 * math.cos(a), .77 * math.sin(a), .4), (.75 * math.cos(a), .75 * math.sin(a), 1.4)], .014, _get("handyellow", (.45, .30, .03), (.72, .52, .10), (.4, .6)), H)
    door = st.lathe("door", [(0, 0), (.74, 0), (.75, .03), (.74, .06), (0, .06)], foil, 60, H)
    door.location, door.rotation_euler = (0, .76, 2.85), (math.pi / 2 - .12, 0, 0)
    st.tube("hinge", [(-.2, .72, 2.10), (0, .74, 2.12), (.2, .72, 2.10)], .03, foil, H)
    for s in (-1, 1):                                       # solar wings
        st.tube("mast", [(s * .70, 0, -.3), (s * 1.0, 0, -.3), (s * 1.35, 0, -.3)], .045, foil, H)
        st.box("wing", (1.15, .035, 3.3), (s * 1.95, 0, -.3), orange, .005, parent=H)
        for i in range(5):
            st.box("cell", (1.13, .045, .018), (s * 1.95, 0, -1.65 + i * .675), foil, 0, parent=H)
        for i in range(4):
            st.box("cell", (.014, .045, 3.28), (s * (1.5 + i * .3), 0, -.3), foil, 0, parent=H)
        st.tube("dishmast", [(0, s * .70, -.6), (0, s * 1.2, -.6), (0, s * 1.75, -.5)], .022, foil, H)
        q = st.lathe("dish", [(0, .0), (.16, .025), (.30, .10), (.31, .10), (.16, .010), (0, -.015)], foil, 36, H)
        q.location, q.rotation_euler = (0, s * 1.8, -.48), (s * -.9, 0, 0)
    for f in range(0, F + 6, 6):
        t = f / fps
        H.location = (1.75, 9.5, 4.25 + .10 * math.sin(t * .6))
        H.rotation_euler = (-.38 + .012 * t, .62 + .02 * math.sin(t * .5), -.55 + .018 * t)
        H.keyframe_insert("location", frame=f)
        H.keyframe_insert("rotation_euler", frame=f)
    s = st.glow("targetstar", (1, .55, .20), 26)
    dr.ball("target", .16, s, (12.5, 70, 38), None, 1, 14)
    for i in range(4):
        a = math.pi / 4 * i
        st.box("glint", (2.3 if i % 2 == 0 else 1.0, .01, .018), (12.5, 70, 38), st.glow("glintglow", (1, .62, .30), 5), 0, (0, a, 0))
    st.light("SUN", (-6.0, -4.0, 4.6), (0, 6, 1), 3.6, (1, .95, .88), .005)
    st.light("AREA", (4.6, -3.4, 2.0), (1.2, 6, 3), 420, (.36, .60, 1), 3).visible_glossy = False
    st.light("AREA", (-3.8, -5.0, 4.4), (-.4, -1, .8), 130, (1, .90, .78), 2.4).visible_glossy = False
    st.camera((-.5, -8.0, 2.0), (.25, 1.7, 2.65), ctx.move, ctx.amount, F, 29, (1.6, 9, 4), 8)
    st.grade(bloom=.6, threshold=1.0, exposure=.06)


def rotten_egg(ctx):
    """A space lab at night: a cracked egg under a glass dome leaks green stink, while the wall screen shows the Webb telescope's bumpy line of light."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2024)
    st.world_color((.020, .024, .034), .4)
    floor, wall, desk = st.surface("labtile", (.060, .068, .080), (.150, .165, .185), (.2, .4), 1.2, .1), st.surface("labwall", (.050, .072, .090), (.120, .160, .190), (.7, .9), 1.1, .2), gs._wood("labbench", (.090, .050, .027), (.250, .155, .088))
    st.box("floor", (16, 16, .1), (0, 3, -.05), floor, 0)
    for i in range(12):
        st.box("grout", (.02, 16, .004), (-8 + i * 1.4, 3, .002), _get("lorryblack", (.008, .008, .009), (.026, .026, .028), (.5, .8), 5, .3), 0)
        st.box("grout", (16, .02, .004), (0, -5 + i * 1.4, .002), _get("lorryblack", (.008, .008, .009), (.026, .026, .028), (.5, .8), 5, .3), 0)
    st.box("wall", (16, .2, 9), (0, 7.2, 4.5), wall, 0)
    # the screen
    steel = _get("ringsteel", (.20, .21, .23), (.42, .44, .48), (.2, .35), 4, .1, metallic=.9)
    SX, SY, SZ, SW, SH = 1.15, 7.0, 4.55, 5.0, 2.9
    st.box("bezel", (SW + .24, .12, SH + .24), (SX, SY, SZ), _get("aperture", (.004, .004, .005), (.012, .012, .014), (.7, .9)), .04)
    st.box("screen", (SW, .03, SH), (SX, SY - .07, SZ), st.glow("screenblue", (.010, .035, .085), .9), 0)
    grid, line, hot = st.glow("screengrid", (.10, .28, .48), .55), st.glow("screenline", (.35, .85, 1), 3.4), st.glow("screenhot", (.55, 1, .22), 3.6)
    for i in range(1, 8):
        st.box("grid", (.010, .01, SH * .92), (SX - SW / 2 + SW * i / 8, SY - .09, SZ), grid, 0)
    for i in range(1, 5):
        st.box("grid", (SW * .96, .01, .010), (SX, SY - .09, SZ - SH / 2 + SH * i / 5), grid, 0)

    def curve(u):
        b = .10 * math.sin(u * 5) + .30 * math.exp(-((u - .16) / .05) ** 2) + .38 * math.exp(-((u - .34) / .06) ** 2) + .50 * math.exp(-((u - .84) / .06) ** 2) + .62 * math.exp(-((u - .60) / .055) ** 2)
        return SZ - .85 + 1.35 * b + .05 * st.fbm(u * 30, 1, 1, 4, 3)
    pts = [(SX - SW * .45 + SW * .9 * i / 120, SY - .11, curve(i / 120)) for i in range(121)]
    st.tube("spectrum", pts, .022, line)
    st.tube("stinkpeak", pts[62:83], .034, hot)
    for i in range(0, 121, 5):
        x, y, z = pts[i]
        dr.ball("datum", .035, st.glow("datum", (1, .92, .70), 3), (x, y - .02, z + .05 * math.sin(i * 5)), None, 1, 10)
    wow._text("H2S", .30, hot, (pts[72][0], SY - .12, pts[72][2] + .33), extrude=.003)
    wow._text("HD 189733 b", .20, st.glow("screentext", (.75, .90, 1), 1.8), (SX - SW * .28, SY - .12, SZ + SH * .39), extrude=.002)
    # bench and egg
    BX, BY, BZ = 1.35, 2.9, .92
    st.box("bench", (4.6, 1.5, .10), (BX, BY, BZ), desk, .02)
    for x in (-2.1, 2.1):
        for y in (-.6, .6):
            st.box("benchleg", (.09, .09, BZ), (BX + x, BY + y, BZ / 2), steel, .01)
    top = BZ + .05
    EX, EY = 1.25, 2.62
    st.lathe("plate", [(0, .10), (.70, .10), (.80, .14), (.82, .12), (.72, .05), (.30, .0), (0, .0)], _get("china", (.52, .53, .54), (.76, .77, .78), (.08, .16), 3, .05), 70).location = (EX, EY, top)
    shell = _get("eggshell", (.46, .38, .26), (.70, .62, .47), (.45, .65), 8, .25, 30)
    egg = st.empty("egg", (EX, EY, top + .60))
    egg.rotation_euler = (.05, -.16, 0)
    prof = [(.46 * math.sin(a) * (1 - .10 * math.cos(a)), -.60 * math.cos(a) * (1.06 if a > math.pi / 2 else 1)) for a in [i * math.pi / 34 for i in range(35)]]
    n_, seg = 24, 72                                          # lower shell with a jagged top edge, open on our side
    v, f_ = [], []
    for i in range(n_ + 1):
        for j in range(seg):
            q, z = prof[i]
            a = TAU * j / seg
            if i == n_:
                z += .075 * (1 if j % 6 < 3 else -1) * (.6 + .4 * math.sin(j * 2.3)) - .14 * max(0, -math.sin(a))
            v.append((q * math.cos(a), q * math.sin(a), z))
    f_ = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n_) for j in range(seg)]
    st.mesh_obj("lowershell", v, f_, shell, True, egg).modifiers.new("t", "SOLIDIFY").thickness = .018
    goo, n2, b2 = st.material("eggoo")
    b2.inputs["Base Color"].default_value = (.110, .230, .020, 1)
    b2.inputs["Roughness"].default_value, b2.inputs["Subsurface Weight"].default_value = .12, .3
    b2.inputs["Emission Color"].default_value, b2.inputs["Emission Strength"].default_value = (.28, .85, .06, 1), .55
    dr.ball("goo", .40, goo, (0, 0, .23), egg, .42, 40)
    for j, (a, L) in enumerate(((-1.9, .62), (-1.3, .85), (-.7, .5))):
        q0 = [(.40 * math.cos(a), .40 * math.sin(a), .20), (.485 * math.cos(a), .485 * math.sin(a), .02), (.47 * math.cos(a), .47 * math.sin(a), .14 - L)]
        st.tube("drip", q0, .040, goo, egg, lambda u: .8 + .9 * u * u)
        dr.ball("dripend", .060, goo, q0[-1], egg, 1.2, 16)
    cap = st.empty("capshell", (EX + .72, EY - .28, top + .27))
    cap.rotation_euler = (.2, 2.45, .3)
    v = []
    for i in range(12):
        for j in range(seg):
            q, z = prof[34 - i]
            a = TAU * j / seg
            v.append((q * math.cos(a), q * math.sin(a), z - .42 - (.07 * (1 if j % 6 < 3 else -1) if i == 11 else 0)))
    st.mesh_obj("uppershell", v, [(i * seg + (j + 1) % seg, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg) for i in range(11) for j in range(seg)], shell, True, cap).modifiers.new("t", "SOLIDIFY").thickness = .018
    # green stink curling up
    m, nd, b = st.material("stink")
    co = nd.add("ShaderNodeTexCoord").outputs["Object"]
    a = nd.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.6, "Detail": 8, "Roughness": .62}).outputs[0]
    fc = nd.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    al = nd.math("MULTIPLY", nd.add("ShaderNodeMapRange", {"Value": a, "From Min": .38, "From Max": .72}).outputs[0], nd.math("SUBTRACT", 1, nd.math("POWER", fc, .9)))
    nd.link(nd.add("ShaderNodeMixShader", {0: nd.math("MULTIPLY", al, .36), 1: nd.add("ShaderNodeBsdfTransparent").outputs[0], 2: nd.add("ShaderNodeEmission", {"Color": (.30, .78, .12, 1), "Strength": .55}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    puff = dr.hide(dr.ball("stinkpuff", 1, m, (0, 0, 0), None, 1, 26))
    for i in range(34):
        ph = i / 34
        o = dr.copy(puff, (0, 0, 0), (r.uniform(0, 6), r.uniform(0, 6), 0), .1)
        o.visible_shadow = False
        for f in range(0, F + 5, 5):
            u = (f / fps * .13 + ph) % 1
            a = u * 7 + (i % 2) * math.pi
            s = (.10 + .42 * u) * st.smooth(u / .10) * st.smooth((1 - u) / .28) + .001
            o.location = (EX - .05 + (.06 + .42 * u) * math.cos(a), EY + (.06 + .30 * u) * math.sin(a), top + .85 + 2.0 * u)
            o.scale = (s, s, s * 1.25)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    q = st.light("POINT", (EX, EY - .35, top + 1.35), (0, 0, 0), 22, (.45, 1, .20), .2)
    q.visible_camera = q.visible_glossy = False
    # lab things: microscope lamp, flasks, notes, a small Webb model
    glass = dr.glass("labglass", (.88, .97, .95), .9)
    for x, y, k, c in ((-.45, 3.2, 1.0, (.05, .30, .62)), (-.02, 3.35, .8, (.55, .16, .05)), (2.75, 3.25, 1.05, (.36, .10, .52))):
        e = st.empty("flask", (x, y, top))
        e.scale = (k,) * 3
        st.lathe("flaskglass", [(0, 0), (.20, 0), (.22, .03), (.075, .34), (.070, .50), (.090, .52)], glass, 40, e)
        liquid = _get("liquid%d" % int(k * 100), c, tuple(min(1, q * 1.7) for q in c), (.05, .12), 2, 0)
        st.lathe("liquid", [(0, .012), (.195, .012), (.205, .035), (.135, .185), (0, .185)], liquid, 40, e)
    W = st.empty("webbmodel", (3.15, 2.55, top))
    st.lathe("webbstand", [(0, .03), (.16, .03), (.17, 0), (0, 0)], steel, 30, W)
    st.tube("webbpost", [(0, 0, 0), (0, 0, .2), (0, 0, .42)], .014, steel, W)
    gm = _get("mirrorgold", (.62, .38, .09), (.90, .64, .24), (.05, .12), 3, .02, metallic=1)
    for i in range(5):
        v = [(-.52 + .02 * i, -.24 - .0 * i, .40 + .03 * i), (0, -.32, .40 + .03 * i), (.52 - .02 * i, -.24, .40 + .03 * i), (.52 - .02 * i, .24, .40 + .03 * i), (0, .32, .40 + .03 * i), (-.52 + .02 * i, .24, .40 + .03 * i)]
        st.mesh_obj("shield", v, [tuple(range(6))], _get("mliviolet", (.36, .30, .42), (.66, .56, .72), (.12, .25), 5, .3, metallic=.9), False, W)
    for qx in range(-2, 3):
        for qz in range(-2, 3):
            if abs(qx + qz) <= 2 and (qx, qz) != (0, 0):
                x, z = .105 * (qx + qz / 2), .091 * qz
                h = st.lathe("hexmirror", [(0, .012), (.056, .012), (.058, 0), (0, 0)], gm, 6, W)
                h.location, h.rotation_euler = (x, -.02, .84 + z), (math.pi / 2, 0, 0)
    for s in (-1, 1):
        st.tube("boom", [(s * .22, -.02, .72), (s * .10, -.22, .78), (0, -.40, .84)], .008, steel, W)
    st.tube("boom", [(0, -.02, 1.08), (0, -.22, .96), (0, -.40, .84)], .008, steel, W)
    dr.ball("secondary", .035, gm, (0, -.40, .84), W, 1, 14)
    for i in range(4):
        st.box("paper", (.32, .44, .004), (-.35 + .24 * i * (i % 2), 2.45 + .05 * i, top + .004 + .004 * i), _get("armyform", (.58, .54, .43), (.80, .76, .64), (.85, .97), 3, .1), 0, (0, 0, .3 * math.sin(i * 4)))
    for z in (1.9, 2.55):                                    # wall shelf at left
        st.box("shelf", (2.6, .35, .06), (-3.3, 6.95, z + .5), desk, .01)
        for i in range(9):
            h = r.uniform(.25, .46)
            st.lathe("jar", [(0, 0), (.09, 0), (.095, .02), (.095, h), (.06, h + .04), (0, h + .04)], _get("jar%d" % (i % 4), *(((.02, .10, .16), (.06, .22, .32)), ((.20, .08, .02), (.42, .20, .06)), ((.04, .14, .06), (.10, .30, .15)), ((.16, .15, .13), (.34, .32, .28)))[i % 4], (.08, .2)), 20).location = (-4.4 + i * .27, 6.92, z + .53)
    st.lathe("lampshade", [(.08, .30), (.10, .30), (.52, 0), (.49, 0), (.08, .27)], _get("lampgreen", (.010, .060, .036), (.030, .130, .080), (.15, .3), 3, .1), 40).location = (BX, 2.9, 6.6)
    st.light("AREA", (BX, 2.7, 4.0), (BX, 2.6, 1), 150, (1, .84, .62), .7).visible_glossy = False
    st.light("AREA", (-3.8, -4.6, 4.4), (.2, .2, .9), 230, (1, .85, .66), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -2.0, 5.4), (1, 3, 1), 230, (.48, .66, 1), 3).visible_glossy = False
    st.camera((-.5, -7.8, 2.2), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 30, (1.3, 2.6, 1.7), 6)
    st.grade(bloom=.6, threshold=.95, exposure=.14)


ALL = (blue_world, twin_globes, glass_storm, hubble_orbit, rotten_egg)
SPACE = ((1, .84, .66), (.45, .62, 1), .95)
SETS = {
    "blue_world": dict(hero=(1.6, 10, 3.5), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.6, 10, 4.0), outfit="none", act="amazed", cam=((-.5, -8.0, 2.0), (.25, 1.7, 2.65), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=SPACE),
    "twin_globes": dict(hero=(.8, 5, 2.8), at=(-1.15, -2.2, 0), scale=.80, yaw=28, look=(.8, 5, 3.2), outfit="none", act="point", cam=((-.5, -7.8, 2.1), (.25, 1.7, 2.55), 29), calm=.35, front=dict(at=(-.85, -2.8, 0), yaw=0), light=SPACE),
    "glass_storm": dict(hero=(1.4, 1.5, 1.8), at=(-1.15, -2.3, 0), scale=.80, yaw=28, look=(1.4, 1.5, 2.2), outfit="none", act="brace", cam=((-.5, -8.0, 2.1), (.25, 1.7, 2.45), 29), calm=.35, front=dict(at=(-.85, -2.9, 0), yaw=0), light=((.86, .93, 1), (.42, .66, 1), .95)),
    "hubble_orbit": dict(hero=(1.6, 8, 3.6), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.6, 8, 4.0), outfit="none", act="point", cam=((-.5, -8.0, 2.0), (.25, 1.7, 2.65), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=SPACE),
    "rotten_egg": dict(hero=(1.3, 2.6, 1.7), at=(-1.25, -2.0, 0), scale=.80, yaw=30, look=(1.3, 2.6, 1.8), outfit="none", act="lean_in", cam=((-.5, -7.8, 2.2), (.25, 1.7, 2.45), 30), calm=.35, front=dict(at=(-.85, -2.7, 0), yaw=0), light=((1, .85, .66), (.48, .66, 1), .95)),
}
