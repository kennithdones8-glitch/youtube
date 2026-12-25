"""Strasbourg, 1518: the street, the crowd, the stage in the market, the physicians' room, the mountain shrine, the bread."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import studio as st
from studio import TAU

CLOTH = [((.18, .030, .022), (.38, .075, .050)), ((.030, .060, .13), (.075, .13, .25)), ((.20, .125, .035), (.42, .28, .090)), ((.045, .085, .035), (.11, .19, .080)), ((.13, .085, .060), (.28, .20, .145)), ((.11, .035, .095), (.24, .090, .20))]


def _mats():
    return dict(
        cloth=[st.surface("cloth%d" % i, a, b, (.8, .95), 3, .5, 22) for i, (a, b) in enumerate(CLOTH)],
        linen=st.surface("linen", (.46, .41, .32), (.70, .65, .54), (.8, .95), 4, .4, 26),
        skin=st.surface("skin", (.36, .19, .12), (.58, .35, .24), (.5, .7), 5, .1),
        hair=st.surface("hair", (.030, .016, .008), (.10, .055, .025), (.6, .8), 14, .5),
        shoe=st.surface("shoe", (.030, .018, .010), (.080, .050, .028), (.5, .7), 6, .3),
        red=st.surface("redshoe", (.45, .012, .010), (.75, .040, .030), (.35, .5), 5, .15))


def person(ctx, M, loc, seed, energy=1.0, yaw=None, k=1.0, step=4, hold=None, shoes=None):
    """A townsperson in period dress: gown or tunic, apron, coif or cap; jointed arms and legs, dancing on their own beat."""
    r, F, fps = random.Random(seed), ctx.frames, ctx.fps
    woman = r.random() < .55
    cloth, other = r.sample(M["cloth"], 2)
    root = st.empty("person", loc)
    k *= r.uniform(.93, 1.06)
    root.scale = (k, k, k)
    yaw = r.uniform(0, TAU) if yaw is None else yaw
    body = st.empty("body", (0, 0, .95), root)
    if woman:
        st.lathe("skirt", [(.02, .06), (.17, .04), (.20, -.10), (.27, -.42), (.36, -.86), (.35, -.87), (.24, -.42), (.12, -.10)], cloth, 28, body)
        o = st.lathe("apron", [(.185, .02), (.215, -.10), (.285, -.42), (.36, -.76)], M["linen"], 9, body)
        o.scale = (.72, 1.03, 1)
    else:
        st.lathe("tunic", [(.02, .06), (.165, .04), (.19, -.08), (.25, -.40), (.24, -.41), (.16, -.10)], cloth, 28, body)
    st.lathe("torso", [(0, -.02), (.165, 0), (.155, .10), (.185, .30), (.195, .42), (.13, .52), (.06, .56), (0, .57)], cloth, 28, body).scale = (1.10, .78, 1)
    st.lathe("belt", [(.172, .0), (.182, .02), (.182, .06), (.172, .08)], M["shoe"], 28, body).scale = (1.10, .80, 1)
    head = st.empty("head", (0, 0, .60), body)
    dr.ball("neck", .062, M["skin"], (0, 0, .0), head, 1.4, 16)
    f = dr.ball("face", .118, M["skin"], (0, 0, .155), head, 1.22, 28)
    dr.ball("nose", .022, M["skin"], (0, -.122, .150), head, 1.3, 10)
    for s in (-1, 1):
        dr.ball("eye", .0125, M["hair"], (s * .043, -.108, .180), head, 1.2, 10)
        dr.ball("ear", .024, M["skin"], (s * .117, 0, .155), head, 1.4, 10)
    st.box("brow", (.105, .012, .010), (0, -.112, .212), M["hair"], .004, parent=head)
    dr.ball("mouth", .016, M["shoe"], (0, -.112, .098), head, .8, 10)
    if woman:
        c = st.lathe("coif", [(.10, -.02), (.135, .06), (.142, .16), (.125, .26), (.07, .315), (0, .33)], M["linen"], 28, head)
        c.location, c.rotation_euler = (0, .035, .02), (-.28, 0, 0)
    elif r.random() < .6:
        dr.ball("hair", .126, M["hair"], (0, .020, .175), head, 1.15, 24)
        st.lathe("cap", [(0, .10), (.12, .09), (.155, .04), (.16, 0), (.125, -.01)], other, 26, head).location = (.01, .01, .235)
    else:
        dr.ball("hair", .128, M["hair"], (0, .026, .178), head, 1.18, 24)
    arms, legs = [], []
    for s in (-1, 1):
        a = st.empty("shoulder", (s * .185, 0, .455), body)
        st.tube("sleeve", [(0, 0, 0), (0, 0, -.15), (0, 0, -.30)], .058, cloth, a, lambda u: 1.15 - .15 * u)
        e = st.empty("elbow", (0, 0, -.30), a)
        st.tube("fore", [(0, 0, 0), (0, 0, -.13), (0, 0, -.25)], .046, M["linen"] if woman else cloth, e, lambda u: 1.1 - .25 * u)
        dr.ball("hand", .044, M["skin"], (0, 0, -.30), e, 1.25, 14)
        if hold and s == 1:
            hold(e)
        arms.append((s, a, e))
        g = st.empty("hip", (s * .085, 0, -.02), body)
        st.tube("leg", [(0, 0, 0), (0, 0, -.21), (0, 0, -.42)], .066, other if not woman else M["linen"], g, lambda u: 1.1 - .25 * u)
        n = st.empty("knee", (0, 0, -.42), g)
        st.tube("shin", [(0, 0, 0), (0, 0, -.20), (0, 0, -.42)], .050, other if not woman else M["linen"], n, lambda u: 1.1 - .3 * u)
        foot = dr.ball("shoe", .062, shoes or M["shoe"], (0, -.055, -.455), n, .75, 16)
        foot.scale = (.85, 1.95, 1)
        legs.append((s, g, n))
    ph, sp, turn, wild = r.uniform(0, TAU), r.uniform(5.2, 6.8), r.uniform(-1.1, 1.1), r.uniform(.8, 1.2)
    for q in range(0, F + step, step):
        t = q / fps
        w = t * sp + ph
        E = energy
        root.location = Vector(loc) + Vector((.10 * E * math.sin(w * .5), .08 * E * math.cos(w * .37), .085 * E * abs(math.sin(w))))
        root.rotation_euler = (0, 0, yaw + E * (turn * t * .9 + .35 * math.sin(w * .5)))
        body.rotation_euler = (E * .13 * math.sin(w * .5 + 1), E * .20 * math.sin(w), E * .18 * math.sin(w * .5))
        head.rotation_euler = (E * .22 * math.sin(w + 1), E * .24 * math.sin(w * .5 + 2), 0)
        root.keyframe_insert("location", frame=q)
        for o in (root, body, head):
            o.keyframe_insert("rotation_euler", frame=q)
        for s, a, e in arms:
            lift = .20 + E * wild * (1.55 + .75 * math.sin(w + s * 1.2 + ph))
            a.rotation_euler = (E * .55 * math.sin(w * .5 + s), -s * lift, 0)
            e.rotation_euler = (-(.35 + E * .55 * (1 + math.sin(w + s))), -s * E * .55, 0)
            a.keyframe_insert("rotation_euler", frame=q)
            e.keyframe_insert("rotation_euler", frame=q)
        for s, g, n in legs:
            up = max(0, math.sin(w * 1.0 + (0 if s > 0 else math.pi)))
            g.rotation_euler = (-E * .95 * up, -s * E * .20 * up, 0)
            n.rotation_euler = (E * 1.25 * up, 0, 0)
            g.keyframe_insert("rotation_euler", frame=q)
            n.keyframe_insert("rotation_euler", frame=q)
    return root


def house(x, y, w, h, M, seed, yaw=0.0, depth=3.0, lit=.5):
    """Half-timbered Alsatian house: stone foot, jettied plaster floors, dark oak frame, steep tiled roof."""
    r = random.Random(seed)
    e = st.empty("house", (x, y, 0))
    e.rotation_euler = (0, 0, yaw)
    wall, oak, tile, stone = M["plaster"][seed % len(M["plaster"])], M["oak"], M["tile"], M["stone"]
    st.box("foot", (w, depth, .9), (0, depth / 2, .45), stone, .03, parent=e)
    floors = max(2, round(h / 2.1))
    fh, z, out = (h - .9) / floors, .9, 0.0
    for lv in range(floors):
        out = .16 * lv
        st.box("floor", (w + out, depth + out, fh), (0, depth / 2 - out / 2, z + fh / 2), wall, .01, parent=e)
        yy, W = -out - .015, w + out
        st.box("beam", (W + .10, .12, .17), (0, yy, z + .02), oak, .015, parent=e)
        n = max(3, round(W / .95))
        for i in range(n + 1):
            xx = -W / 2 + W * i / n
            st.box("post", (.13, .10, fh), (xx * .985, yy, z + fh / 2), oak, .012, parent=e)
        for i in range(n):
            a, b = -W / 2 + W * i / n, -W / 2 + W * (i + 1) / n
            c = (a + b) / 2
            if (i + lv + seed) % 2 == 0:
                on = r.random() < lit
                st.box("window", ((b - a) * .56, .05, fh * .46), (c, yy + .03, z + fh * .56), M["glow"] if on else M["dark"], .005, parent=e)
                st.box("sill", ((b - a) * .70, .16, .06), (c, yy - .02, z + fh * .30), oak, .01, parent=e)
                st.box("mullion", (.035, .07, fh * .46), (c, yy + .01, z + fh * .56), oak, 0, parent=e)
                st.box("mullion", ((b - a) * .56, .07, .035), (c, yy + .01, z + fh * .56), oak, 0, parent=e)
                for s in (-1, 1):
                    st.box("shutter", ((b - a) * .20, .05, fh * .50), (c + s * (b - a) * .39, yy - .045, z + fh * .56), M["shutter"][(seed + lv) % 3], .008, parent=e)
            else:
                d, L = (1 if i % 2 else -1), math.hypot(b - a, fh)
                st.box("brace", (.10, .09, L * .94), (c, yy, z + fh / 2), oak, .01, (0, d * math.atan2(b - a, fh), 0), e)
        z += fh
    W, D, H = w + out + .5, depth + out + .3, w * .82
    v = [(-W / 2, -out - .28, z), (W / 2, -out - .28, z), (W / 2, D, z), (-W / 2, D, z), (0, -out - .28, z + H), (0, D, z + H)]
    st.mesh_obj("gable", [(-W / 2 + .25, -out, z), (W / 2 - .25, -out, z), (0, -out, z + H - .25)], [(0, 1, 2)], wall, False, e)
    for q in (-1, 1):
        st.box("rafter", (.13, .12, math.hypot(W / 2, H)), (q * W / 4, -out - .10, z + H / 2), oak, .01, (0, -q * math.atan2(W / 2, H), 0), e)
    st.box("king", (.12, .10, H * .9), (0, -out - .03, z + H * .45), oak, .01, parent=e)
    st.box("collar", (W * .5, .10, .12), (0, -out - .03, z + H * .46), oak, .01, parent=e)
    o = st.mesh_obj("roof", v, [(0, 4, 5, 3), (1, 2, 5, 4)], tile, False, e)
    o.modifiers.new("t", "SOLIDIFY").thickness = .14
    st.box("chimney", (.5, .5, 1.5), (W * .22, D * .6, z + H * .85), stone, .02, parent=e)
    door = -w * .22
    st.box("door", (.86, .08, 1.65), (door, -.03, .83), oak, .02, parent=e)
    return e


def _town(ctx, time="day"):
    """Street materials, cobbles and sky for old Strasbourg."""
    M = _mats()
    M["plaster"] = [st.surface("plaster%d" % i, a, b, (.85, .97), 1.4, .45, 12) for i, (a, b) in enumerate((((.40, .33, .22), (.64, .56, .42)), ((.36, .20, .10), (.58, .36, .20)), ((.42, .38, .31), (.68, .63, .54)), ((.30, .25, .13), (.52, .45, .25))))]
    M["oak"] = st.surface("oak", (.030, .017, .009), (.095, .056, .030), (.7, .9), 3, .7, 18)
    M["stone"] = dr.blocks("townstone", (.12, .10, .08), (.30, .26, .20), (.05, .042, .034), size=.30, bump=.8)
    M["tile"] = dr.blocks("rooftile", (.17, .050, .026), (.38, .13, .065), (.05, .015, .010), size=.16, bump=.9)
    M["dark"] = st.surface("pane", (.012, .018, .022), (.035, .050, .058), (.08, .2), 5, .1)
    M["glow"] = st.glow("lit", (1, .58, .22), 1.5 if time == "day" else 3.0)
    M["shutter"] = [st.surface("shutter%d" % i, *c, (.6, .85), 4, .4) for i, c in enumerate((((.05, .10, .07), (.12, .21, .14)), ((.16, .035, .025), (.32, .085, .055)), ((.05, .075, .11), (.11, .16, .22))))]
    stone = st.surface("cobble", (.095, .080, .066), (.27, .235, .195), (.35, .7), 2.2, .45, 20)
    n, b = st.Nodes(stone.node_tree), stone.node_tree.nodes["Principled BSDF"]
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    vor = n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 5.8}, feature="DISTANCE_TO_EDGE").outputs[0]
    dome = n.add("ShaderNodeMapRange", {"Value": vor, "From Max": .22}, interpolation_type="SMOOTHSTEP").outputs[0]
    old = b.inputs["Base Color"].links[0].from_socket
    n.link(n.add("ShaderNodeMix", {0: dome, 6: (.030, .024, .018, 1), 7: old}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    n.link(n.add("ShaderNodeBump", {"Height": dome, "Strength": .95, "Distance": .07, "Normal": b.inputs["Normal"].links[0].from_socket}).outputs[0], b.inputs["Normal"])
    st.terrain("street", 60, 160, lambda x, y: .05 * st.fbm(x, y, 4, 3, 1), stone, (0, 16))
    return M


def _minster(x, y, M, k=1.0):
    """The cathedral with its one tall spire, hazy above the roofs."""
    s = st.surface("minster", (.22, .105, .075), (.42, .23, .17), (.85, .97), .6, .7, 5)
    e = st.empty("minster", (x, y, 0))
    e.scale = (k, k, k)
    st.box("nave", (9, 14, 13), (0, 8, 6.5), s, .1, parent=e)
    st.box("front", (10.5, 3, 15), (0, 0, 7.5), s, .1, parent=e)
    st.box("tower", (4.4, 3.6, 10), (-3.0, 0, 20), s, .1, parent=e)
    dark = st.surface("lancet", (.03, .02, .02), (.07, .05, .045))
    for i in range(4):
        st.box("lancet", (.5, .2, 5), (-4.2 + i * .8, -1.75, 20.5), dark, .1, parent=e)
    for i in range(7):
        st.box("lancet", (.45, .2, 6), (-4.2 + i * 1.4, -1.55, 6), dark, .1, parent=e)
    r = st.lathe("rose", [(0, .1), (1.7, .1), (1.9, 0)], dark, 32, e)
    r.location, r.rotation_euler = (0, -1.55, 11.6), (math.pi / 2, 0, 0)
    for i in range(8):
        z, w = 25 + i * 1.5, 1.95 * (1 - i / 8.5)
        o = st.lathe("spire", [(w, 0), (w * .80, 1.5), (0, 1.5)], s, 8, e)
        o.location = (-3.0, 0, z)
        for a in range(4):
            st.lathe("pinnacle", [(.18, 0), (.14, .8), (0, 1.9)], s, 6, e).location = (-3.0 + w * 1.05 * math.cos(TAU * a / 4 + .78), w * 1.05 * math.sin(TAU * a / 4 + .78), z)
    st.lathe("tip", [(.14, 0), (.03, 2.4), (0, 2.5)], s, 8, e).location = (-3.0, 0, 37)


def _sun(time):
    if time == "dusk":
        st.world_sky(5, 95, .14, .6)
        st.light("SUN", (-9, -5, 4.6), (0, 4, 0), 2.5, (1, .52, .24), .03)
        st.light("AREA", (4, -6, 6), (0, 1, 1), 260, (.45, .60, 1), 4).visible_glossy = False
    else:
        st.world_sky(38, 150, .13, .85)
        st.light("SUN", (-6.5, -6, 8), (0, 4, 0), 3.5, (1, .86, .66), .02)


def dance_street(ctx):
    """A narrow cobbled street. dancers=one: a woman steps out and begins. few: neighbours join. many: the whole street is caught."""
    who, dusk = ctx.p.get("dancers", "one"), ctx.p.get("time") == "dusk"
    M, r = _town(ctx, "dusk" if dusk else "day"), random.Random(6)
    y = 0.0
    for i, (w, h) in enumerate(((3.6, 6.4), (3.2, 5.6), (3.8, 7.0), (3.4, 6.0), (3.6, 6.8))):
        house(-5.6 - .12 * i, y, w, h, M, i + 1, math.pi / 2, 3.2)
        house(5.6 + .10 * i, y + .5, w, h * .95, M, i + 7, -math.pi / 2, 3.2)
        y += w + .15
    house(-2.7, 19.0, 4.4, 6.6, M, 3)
    house(2.3, 19.6, 4.0, 5.8, M, 5)
    _minster(3.0, 48, M, 1.0)
    # barrels, a cart, laundry between the houses
    hoop = st.surface("hoop", (.04, .036, .03), (.12, .105, .09), (.35, .55), 6, .2, metallic=.8)
    for x, yy, k in ((3.15, -.6, 1), (3.25, .35, .85), (-3.3, 2.8, 1)):
        st.lathe("barrel", [(0, 0), (.30, 0), (.38, .30), (.40, .48), (.38, .66), (.30, .96), (.27, .96), (.27, .90), (0, .90)], M["oak"], 32).location = (x, yy, 0)
        for z in (.16, .48, .80):
            st.lathe("hoop", [(.355 + .055 * (1 - abs(z - .48) / .4), z - .03), (.36 + .055 * (1 - abs(z - .48) / .4), z + .03)], hoop, 32).location = (x, yy, 0)
    for q, yy in enumerate((5.5, 10.5)):
        z = 4.6 + q * .5
        st.tube("line", [(-3.8, yy, z + .3), (0, yy, z - .1), (3.8, yy, z + .3)], .014, M["oak"])
        for i in range(6):
            o = st.box("wash", (.62, .02, .80), (-2.8 + i * 1.1, yy, z - .42 - .03 * (i % 2)), [M["linen"], M["cloth"][i % 6]][i % 2], .005)
            dr.swing(o, ctx, .10, 1.4, i, 0, 6)
    n = {"one": 0, "few": 9, "many": 34}[who]
    red = M["cloth"][0]
    lead = person(ctx, {**M, "cloth": [red, M["cloth"][4]]}, (.95, .2, 0), 4, 1.0, 0.2, 1.42, 3)
    if who == "one":                                     # faces at the edges, only watching
        for i, (x, yy, a) in enumerate(((-3.2, 5.0, 1.2), (3.1, 4.4, -1.2), (2.7, 6.4, -.8), (-2.6, 7.4, .9))):
            person(ctx, M, (x, yy, 0), 40 + i, .06, a, 1.25, 10)
    near = [(-.55, 2.6), (2.35, 2.2), (.6, 4.2), (2.0, 5.0), (-1.7, 4.6), (-.4, 6.2), (1.5, 7.4), (2.9, 6.6), (-2.6, 6.8)]
    for i in range(n):
        x, yy = near[i] if i < len(near) else (r.uniform(-3.2, 3.2), r.uniform(7.5, 17.5))
        person(ctx, M, (x, yy, 0), 60 + i, .95, None, 1.36, 4 if i < 9 else 6)
    _sun("dusk" if dusk else "day")
    st.light("AREA", (2.6, -5.0, 4.0), (.8, 0, 1.4), 150, (1, .82, .62), 1.8).visible_glossy = False
    st.motes(160, ((-3, 3), (-3, 8), (0, 5)), .009, st.glow("dust", (1, .82, .55), 1.4), ctx.frames, (.3, 0, .3))
    st.camera((-.5, -8.2, 2.0), (.1, 2, 2.2), ctx.move, ctx.amount, ctx.frames, 31, (.6, .4, 1.6), 4)
    st.grade((.36, .50, .72) if not dusk else (.62, .28, .20), 16, 80, .42, .4, 1.1, .10, .8)


def dance_canal(ctx):
    """The canal quarter: timber houses standing in still water, dancers strung along the quay and over the stone bridge."""
    many, dusk = ctx.p.get("dancers", "few") == "many", ctx.p.get("time") == "dusk"
    M, r = _town(ctx, "dusk" if dusk else "day"), random.Random(12)
    bpy.data.objects.remove(next(o for o in bpy.context.scene.objects if o.name.startswith("street")))
    cobble = next(m for m in bpy.data.materials if m.name.startswith("cobble"))
    # the near quay, then the canal running away behind it
    st.box("quay", (30, 7.4, .5), (0, -4.4, -.25), cobble, .04)
    for i in range(15):
        st.box("kerb", (.98, .40, .26), (-7 + i * 1.0, -.75, .08), M["stone"], .05)
    water = st.surface("canal", (.006, .020, .020), (.018, .045, .042), (.03, .08), 1.2, .0)
    n, b = st.Nodes(water.node_tree), water.node_tree.nodes["Principled BSDF"]
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    wv = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeVectorMath", {0: co, 1: (1, 2.6, 1)}, operation="MULTIPLY").outputs[0], "Scale": 1.7, "Detail": 3}, noise_dimensions="4D")
    for f, val in ((0, 0), (ctx.frames, ctx.frames / ctx.fps * .35)):
        wv.inputs["W"].default_value = val
        wv.inputs["W"].keyframe_insert("default_value", frame=f)
    n.link(n.add("ShaderNodeBump", {"Height": wv.outputs[0], "Strength": .16, "Distance": .10}).outputs[0], b.inputs["Normal"])
    st.mesh_obj("water", [(-30, -.8, -.75), (30, -.8, -.75), (30, 60, -.75), (-30, 60, -.75)], [(0, 1, 2, 3)], water)
    y = 2.6
    for i, (w, h) in enumerate(((3.4, 5.6), (3.8, 6.8), (3.2, 5.9), (3.7, 6.5), (3.4, 5.8))):
        for s in (-1, 1):
            house(s * (5.3 + .15 * i), y + (.6 if s > 0 else 0), w, h * (1 if s < 0 else .94), M, i + (2 if s < 0 else 9), -s * math.pi / 2, 3.0)
        y += w + .2
    for s in (-1, 1):
        st.box("footing", (3.2, 21, 1.5), (s * 6.85, 11.2, -.72), M["stone"], .04)
    house(-1.9, 25, 4.2, 6.4, M, 4)
    house(2.4, 25.6, 4.4, 5.8, M, 8)
    _minster(3.5, 54, M, 1.0)
    # the bridge: one low stone arch from bank to bank
    By, half, wide = 5.2, 5.4, 1.9
    deck = lambda x: .30 + 1.05 * math.cos(math.pi * .5 * x / half) ** 1.3 if abs(x) < half else .30
    arch = lambda x: -.95 + 1.75 * math.sqrt(max(0, 1 - (x / 3.1) ** 2)) if abs(x) < 3.1 else -.95
    xs = [-half + 2 * half * i / 48 for i in range(49)]
    for y0 in (By - wide / 2, By + wide / 2):
        v = [(x, y0, z) for x in xs for z in (arch(x), deck(x))]
        st.mesh_obj("bridgeside", v, [(2 * q, 2 * q + 2, 2 * q + 3, 2 * q + 1) for q in range(48)], M["stone"], False)
        for q in range(24):
            x = (xs[2 * q] + xs[2 * q + 2]) / 2
            st.box("parapet", (.47, .24, .46), (x, y0, deck(x) + .22), M["stone"], .03, (0, -math.atan2(deck(x + .2) - deck(x - .2), .4), 0))
        for q in range(17):
            a = math.pi * q / 16
            st.box("voussoir", (.47, .10, .36), (3.25 * math.cos(a), y0 - (.04 if y0 < By else -.04), -.95 + 1.90 * math.sin(a)), M["plaster"][2], .02, (0, math.pi / 2 - a, 0))
    for f in (deck, arch):
        v = [(x, By + s * wide / 2, f(x)) for x in xs for s in (-1, 1)]
        st.mesh_obj("bridgedeck", v, [(2 * q, 2 * q + 2, 2 * q + 3, 2 * q + 1) for q in range(48)], cobble if f is deck else M["stone"])
    # a flat boat on the water
    boat = st.empty("boat", (-1.9, 1.7, -.70))
    boat.rotation_euler = (0, 0, .9)
    v, L = [], 9
    for i in range(L):
        u = i / (L - 1) * 2 - 1
        w0, lift = .46 * (1 - .75 * u ** 4), .34 * u * u
        v += [(-w0, u * 1.7, .42 + lift), (-w0 * .7, u * 1.6, lift), (w0 * .7, u * 1.6, lift), (w0, u * 1.7, .42 + lift)]
    st.mesh_obj("hull", v, [(4 * i + a, 4 * i + a + 1, 4 * i + a + 5, 4 * i + a + 4) for i in range(L - 1) for a in range(3)], M["oak"], False, boat).modifiers.new("t", "SOLIDIFY").thickness = .06
    for y0 in (-.6, .5):
        st.box("thwart", (.78, .22, .05), (0, y0, .34), M["oak"], .01, parent=boat)
    dr.swing(boat, ctx, .035, 2.6, 0, 1, 5)
    # dancers: over the bridge, and beside us on the quay
    span = [(-3.4 + i * (.92 if not many else .62)) for i in range(8 if not many else 12)]
    for i, x in enumerate(span):
        person(ctx, M, (x, By + (.35 if i % 2 else -.3), deck(x) + .02), 120 + i, .95, None, 1.18, 4)
    for i, (x, yy) in enumerate(((1.05, -1.75), (2.35, -1.35))[: 2 if many else 1]):
        person(ctx, {**M, "cloth": [M["cloth"][1 + 4 * i], M["cloth"][2]]}, (x, yy, 0), 140 + i, 1.0, .2, 1.25, 3)
    if many:
        for i in range(12):
            s = r.choice((-1, 1))
            person(ctx, M, (r.uniform(-3.5, 3.5), 23.2 + r.uniform(0, 1.4), .1), 160 + i, .95, None, 1.2, 6)
        st.box("farquay", (14, 5, 1), (0, 24.6, -.45), cobble, .04)
    _sun("dusk" if dusk else "day")
    st.light("AREA", (2.8, -6.0, 4.0), (.9, 1, 1.3), 170, (1, .82, .62), 2).visible_glossy = False
    st.motes(140, ((-3, 3), (-3, 8), (0, 5)), .009, st.glow("dust", (1, .82, .55), 1.4), ctx.frames, (.3, 0, .3))
    st.camera((-.5, -8.6, 2.5), (.1, 2, 2.0), ctx.move, ctx.amount, ctx.frames, 31, (.9, 2, 1.6), 4)
    st.grade((.36, .50, .72) if not dusk else (.62, .28, .20), 18, 86, .42, .4, 1.1, .10, .8)


def dance_stage(ctx):
    """The horse market: a timber stage put up by the city, musicians along the back, dancers above the crowd. state=empty: only the boards are left."""
    M, r = _town(ctx), random.Random(3)
    empty = ctx.p.get("state") == "empty"
    for i in range(6):
        house(-10.5 + i * 4.1, 14 + .5 * (i % 2), 3.7, 6.0 + .8 * (i % 3), M, i + 2)
    _minster(-6.5, 46, M, .95)
    plank = st.surface("stageplank", (.17, .10, .050), (.40, .26, .14), (.65, .85), 2.4, .6, 18)
    X, Y, W, D, H = .9, 3.0, 5.6, 3.4, 1.15
    for i in range(16):
        if not (empty and i in (4, 5, 11)):
            st.box("board", (W / 16 - .015, D, .09), (X - W / 2 + (i + .5) * W / 16, Y, H), plank, .012)
    for x in (-W / 2 + .1, -W / 6, W / 6, W / 2 - .1):
        for y in (-D / 2 + .1, D / 2 - .1):
            st.box("leg", (.15, .15, H), (X + x, Y + y, H / 2), M["oak"], .015)
    for i in range(3):
        a = X - W / 2 + (i + .5) * W / 3
        for s in (-1, 1):
            st.box("cross", (.07, .06, 2.05), (a, Y - D / 2 + .08, H / 2), M["oak"], .01, (0, s * 1.05, 0))
    for x in (-W / 2, W / 2):                             # poles with a striped cloth and garlands
        st.tube("pole", [(X + x, Y + D / 2, 0), (X + x, Y + D / 2, 2.5), (X + x, Y + D / 2, 4.9)], .055, M["oak"])
    if not empty:
        for i in range(14):
            x0 = X - W / 2 + i * W / 14
            v = [(x0 + W / 14 * a, Y + D / 2 - .02 + .05 * math.sin((x0 + a) * 5 + q), 4.75 - q * .33) for q in range(3) for a in (0, 1)]
            st.mesh_obj("cloth", v, [(0, 1, 3, 2), (2, 3, 5, 4)], M["cloth"][0] if i % 2 else M["linen"])
        def drum(e):
            st.lathe("drum", [(0, .16), (.20, .16), (.21, 0), (.20, -.16), (0, -.16)], M["linen"], 28, e).location = (-.20, -.30, -.30)
            st.lathe("drumband", [(.215, .17), (.222, .12), (.215, .07)], M["cloth"][0], 28, e).location = (-.20, -.30, -.30)
        def pipe(e):
            o = st.tube("pipe", [(0, 0, 0), (0, -.25, .05), (0, -.5, .08)], .024, plank, e, lambda u: .8 + .7 * u * u)
            o.location = (-.05, -.02, -.32)
        def horn(e):
            o = st.tube("horn", [(0, 0, 0), (.02, -.25, -.06), (.02, -.50, .03), (.0, -.62, .22)], .055, st.bronze("hornbrass", .05, 6), e, lambda u: .35 + 1.5 * u * u)
            o.location = (-.06, -.02, -.30)
        for i, h in enumerate((drum, pipe, horn, drum, pipe)):
            person(ctx, M, (X - 2.2 + i * 1.1, Y + 1.15, H + .05), 20 + i, .34, .1 * (i - 2), 1.10, 3, h)
        for i, (x, y) in enumerate(((-1.7, -.7), (-.55, -1.0), (.65, -.6), (1.8, -.95), (-1.1, .25), (1.2, .3))):
            person(ctx, M, (X + x, Y + y, H + .05), 30 + i, 1.05, None, 1.16, 3)
        for i in range(16):
            a = r.uniform(-1, 1)
            person(ctx, M, (X + a * 5.0, 6.8 + r.uniform(0, 4), 0), 70 + i, r.choice((.10, .9)), None, 1.25, 8)
    else:
        for i in range(7):
            o = st.box("loose", (W / 16, D * .8, .08), (-2.0 + .5 * i + r.uniform(-.2, .2), .2 + r.uniform(-.4, .4), .10 + .08 * (i % 3)), plank, .012)
            o.rotation_euler = (0, 0, r.uniform(-1.4, 1.4))
    _sun("day")
    st.light("AREA", (2.8, -4.5, 5.0), (.9, 2.4, 1.8), 260, (1, .82, .62), 2).visible_glossy = False
    st.motes(200, ((-4, 4), (-2, 8), (0, 6)), .009, st.glow("dust", (1, .82, .55), 1.4), ctx.frames, (.4, 0, .3))
    st.camera((-.6, -8.4, 2.3), (.2, 2, 2.35), ctx.move, ctx.amount, ctx.frames, 31, (.8, 2, 2), 4)
    st.grade((.36, .50, .72), 16, 84, .42, .4, 1.15, .10, .8)


def physicians(ctx):
    """The physicians' chamber: candle, great books, flasks of red, and a chart of the four humours."""
    F = ctx.frames
    st.world_color((.022, .017, .014), 1)
    M = _mats()
    wall, oak = st.surface("limewash", (.20, .155, .10), (.38, .31, .215), (.85, .97), 1.1, .6, 9), st.surface("darkoak", (.045, .024, .012), (.14, .080, .040), (.4, .65), 2.2, .6, 16)
    st.box("wall", (16, .3, 9), (0, 3.6, 4.5), wall, 0)
    for i in range(20):
        st.box("floorboard", (.55, 14, .1), (-5.2 + i * .56, 0, -.05), oak, .012)
    for x in (-4.6, -1.6, 1.4, 4.4):
        st.box("beam", (.22, .10, 9), (x, 3.42, 4.5), oak, .02)
    st.box("lintel", (16, .16, .26), (0, 3.40, 5.6), oak, .02)
    for x in (-3, 0, 3):
        st.box("joist", (.30, 9, .34), (x, 0, 6.6), oak, .03)
    # table
    st.box("table", (3.7, 1.35, .13), (1.15, 1.5, 1.45), oak, .03)
    for x in (-.45, 2.75):
        st.box("trestle", (.16, 1.1, 1.4), (x, 1.5, .70), oak, .03)
    st.box("runner", (1.3, 1.40, .015), (1.25, 1.49, 1.525), M["cloth"][0], .004)
    paper, leather, gold = st.surface("vellum", (.50, .41, .26), (.74, .65, .46), (.8, .95), 3, .3), st.surface("leather", (.10, .035, .016), (.24, .095, .045), (.4, .6), 5, .5), st.bronze("gilt", .03, 7)
    # open folio with a figure drawn on it
    for s in (-1, 1):
        for q in range(4):
            st.box("leaf", (.56, .74, .02), (1.2 + s * (.29 - .01 * q), 1.30, 1.55 + q * .018), paper, .004, (0, -s * (.10 - .015 * q), 0))
        ink = st.surface("inkline", (.05, .025, .012), (.09, .045, .022))
        for q in range(8):
            st.box("ink", (.42 - .1 * ((q * 5) % 3), .014, .003), (1.2 + s * .29, 1.04 + q * .072, 1.635 + .018 * (s * 0)), ink, 0, (0, -s * .055, 0))
    # flasks: the famous hot blood
    glass, blood = dr.glass("flask", (1, .82, .70), .8), st.surface("blood", (.24, .006, .004), (.50, .020, .012), (.05, .15), 3, .1)
    b = blood.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (.9, .04, .02, 1), .35
    for x, y, k in ((2.15, 1.35, 1.35), (2.68, 1.55, .95), (-.12, 1.65, .85)):
        st.lathe("flask", [(0, 0), (.12, 0), (.20, .08), (.225, .19), (.18, .31), (.075, .40), (.065, .58), (.095, .62)], glass, 40).location = (x, y, 1.52)
        bpy.context.scene.collection.objects[-1].scale = (k,) * 3
        o = st.lathe("blood", [(0, .012), (.11, .012), (.185, .08), (.205, .18), (.19, .235), (0, .235)], blood, 40)
        o.location, o.scale = (x, y, 1.52), (k,) * 3
        for i in range(6):                                 # it simmers
            q = dr.ball("bubble", .020 * k, glass, (x, y, 1.6), None, 1, 10)
            for f in range(0, F + 3, 3):
                u = (f / ctx.fps * .9 + i / 6) % 1
                q.location = (x + .09 * k * math.sin(i * 2.4), y - .10 * k, 1.52 + k * (.06 + .19 * u))
                q.scale = (.4 + u,) * 3
                q.keyframe_insert("location", frame=f)
                q.keyframe_insert("scale", frame=f)
    st.light("POINT", (2.15, .95, 1.9), (0, 0, 0), 14, (1, .20, .10), .2)
    # candles
    for x, y, h in ((.35, 1.25, .42), (.10, 1.10, .26), (2.95, 1.15, .36)):
        st.lathe("stick", [(0, 0), (.13, 0), (.12, .03), (.03, .06), (.03, .14), (.07, .17), (.05, .18)], gold, 28).location = (x, y, 1.52)
        st.lathe("candle", [(0, .17), (.042, .17), (.040, .17 + h), (0, .165 + h)], paper, 20).location = (x, y, 1.52)
        dr.flame(ctx, (x, y, 1.52 + .20 + h), .11, 38, None, int(x * 10))
    # chart of the humours on the wall
    st.box("chart", (1.9, .04, 2.15), (1.25, 3.33, 3.85), paper, .01)
    st.tube("rod", [(.22, 3.28, 4.95), (1.25, 3.28, 4.96), (2.28, 3.28, 4.95)], .035, oak)
    tint = [M["cloth"][0], M["cloth"][2], M["cloth"][1], M["cloth"][3]]
    for i in range(4):
        a = TAU * i / 4 + .78
        c = (1.25 + .50 * math.cos(a), 3.29, 3.82 + .56 * math.sin(a))
        o = st.lathe("humour", [(0, .02), (.30, .02), (.31, 0)], tint[i], 36)
        o.location, o.rotation_euler = c, (math.pi / 2, 0, 0)
        st.tube("ring", [(c[0] + .335 * math.cos(q * TAU / 28), 3.27, c[2] + .335 * math.sin(q * TAU / 28)) for q in range(29)], .012, ink)
    body = [(1.25, 3.25, 3.35), (1.25, 3.25, 3.70), (1.25, 3.25, 4.02)]
    st.tube("figure", body, .075, ink, None, lambda u: .8 + .4 * math.sin(u * 3))
    dr.ball("figurehead", .09, ink, (1.25, 3.25, 4.18), None, 1.1, 20)
    for s in (-1, 1):
        st.tube("figarm", [(1.25, 3.25, 3.98), (1.25 + s * .22, 3.25, 3.95), (1.25 + s * .44, 3.25, 4.12)], .030, ink)
        st.tube("figleg", [(1.25, 3.25, 3.42), (1.25 + s * .12, 3.25, 3.15), (1.25 + s * .20, 3.25, 2.95)], .036, ink)
    # shelves of jars and books
    jar = [st.surface("jar%d" % i, *c, (.15, .35), 4, .15) for i, c in enumerate((((.30, .24, .15), (.55, .46, .31)), ((.05, .10, .12), (.12, .21, .24)), ((.22, .07, .03), (.42, .16, .07))))]
    r = random.Random(5)
    for z in (2.5, 3.5, 4.5):
        st.box("shelf", (2.6, .5, .08), (-2.9, 3.2, z), oak, .015)
        x = -4.05
        while x < -1.8:
            if r.random() < .5:
                w = r.uniform(.07, .13)
                st.box("book", (w, .34, r.uniform(.42, .62)), (x + w / 2, 3.18, z + .30), [leather, M["cloth"][1], M["cloth"][3]][r.randrange(3)], .012, (0, r.uniform(-.05, .05), 0))
                x += w + .015
            else:
                k = r.uniform(.15, .20)
                st.lathe("jar", [(0, 0), (k * .75, 0), (k, k * .5), (k, k * 1.5), (k * .6, k * 2.0), (k * .7, k * 2.2), (0, k * 2.3)], jar[r.randrange(3)], 28).location = (x + k, 3.15, z + .04)
                x += 2 * k + .05
    st.light("AREA", (-3.6, -4.0, 5.2), (0, 1, 1.8), 210, (1, .70, .42), 2).visible_glossy = False
    st.light("AREA", (4.8, 0, 5.2), (1, 1.6, 2.2), 130, (.45, .60, 1), 1.8).visible_glossy = False
    st.motes(150, ((-3, 3), (-3, 3), (0, 5)), .008, st.glow("dust", (1, .72, .4), 1.6), F, (.2, 0, .3))
    st.camera((-.4, -7.3, 2.3), (.1, 1, 2.15), ctx.move, ctx.amount, F, 32, (.9, 1.4, 2.2), 4)
    st.grade(bloom=.6, threshold=.95, exposure=.40)


def mountain_shrine(ctx):
    """A small chapel high in the hills at first light; a wagon on the path and a row of red shoes on the step."""
    F, r = ctx.frames, random.Random(9)
    M = _mats()

    def h(x, y):
        path = math.exp(-((x - .7 - .10 * y) / 1.5) ** 2)
        return .22 * st.fbm(x, y, 3.5, 4, 2) * (1 - .8 * path) + .05 * st.fbm(x, y, .8, 4, 3) + st.smooth((y - 1) / 7) * .9 - st.smooth((y - 13) / 7) * 9 - .10 * path
    grass = st.surface("alp", (.035, .060, .018), (.13, .17, .055), (.8, .95), .7, .9, 13)
    st.terrain("ground", 46, 230, h, grass, (0, 10))
    dirt = st.surface("path", (.13, .090, .055), (.30, .22, .14), (.85, .97), 1.4, .8, 14)
    st.mesh_obj("path", [(.7 + .10 * y + s * (.78 + .12 * math.sin(y * 2.1 + s)), y, h(.7 + .10 * y + s * .78, y) + .035) for y in [q * .25 - 5 for q in range(50)] for s in (-1, -.33, .33, 1)], [(4 * q + a, 4 * q + a + 1, 4 * q + a + 5, 4 * q + a + 4) for q in range(49) for a in range(3)], dirt)
    # layers of blue hills
    for i in range(5):
        c = .035 + .035 * i
        m = st.surface("hill%d" % i, (c * .75, c * 1.0, c * 1.35), (c, c * 1.35, c * 1.8), (.95, 1), .3, 0)
        y = 34 + i * 16
        n, top = 90, [6.5 * st.fbm(x * 1.0, i * 37.0, 26, 4, i) + 1.0 + i * 1.8 for x in range(-90, 90, 2)]
        st.mesh_obj("hills", [(-90 + 2 * q, y, z) for q in range(n) for z in (-22, top[q])], [(2 * q, 2 * q + 2, 2 * q + 3, 2 * q + 1) for q in range(n - 1)], m)
    # chapel
    stone, tile, oak = dr.blocks("chapelstone", (.26, .22, .17), (.50, .44, .35), (.12, .10, .08), size=.34, bump=.7), dr.blocks("chapeltile", (.10, .055, .040), (.24, .14, .10), (.03, .016, .012), size=.15, bump=.9), st.surface("oak", (.040, .022, .012), (.12, .070, .038), (.6, .85), 3, .7, 18)
    e = st.empty("chapel", (1.55, 6.8, h(1.5, 7) - .1))
    e.rotation_euler = (0, 0, -.16)
    st.box("body", (3.3, 4.8, 2.9), (0, 2.4, 1.45), stone, .03, parent=e)
    st.mesh_obj("gable", [(-1.65, 0, 2.9), (1.65, 0, 2.9), (0, 0, 5.0), (-1.65, 4.8, 2.9), (1.65, 4.8, 2.9), (0, 4.8, 5.0)], [(0, 1, 2), (4, 3, 5)], stone, False, e)
    o = st.mesh_obj("roof", [(-1.95, -.3, 2.55), (0, -.3, 5.12), (0, 5.1, 5.12), (-1.95, 5.1, 2.55), (1.95, -.3, 2.55), (1.95, 5.1, 2.55)], [(0, 1, 2, 3), (1, 4, 5, 2)], tile, False, e)
    o.modifiers.new("t", "SOLIDIFY").thickness = .13
    for s in (-1, 1):
        st.box("belfrypost", (.10, .10, .95), (s * .32, .3, 5.35), oak, .01, parent=e)
    st.lathe("cap", [(.62, 0), (0, .85)], tile, 4, e).location = (0, .3, 5.80)
    bell = st.lathe("bell", [(0, 0), (.09, -.02), (.12, -.18), (.19, -.32), (.17, -.32), (.10, -.18), (0, -.06)], st.bronze("bell", .15, 6), 28, e)
    bell.location = (0, .3, 5.85)
    dr.swing(bell, ctx, .45, 3.0, 0, 1, 3)
    st.box("cross", (.07, .07, .70), (0, .3, 7.05), oak, .005, parent=e)
    st.box("cross", (.40, .07, .07), (0, .3, 7.15), oak, .005, parent=e)
    arch = [(-.55, -.03, 0), (.55, -.03, 0)] + [(.55 * math.cos(a), -.03, 1.45 + .65 * math.sin(a)) for a in (math.pi * i / 16 for i in range(17))]
    st.mesh_obj("doorglow", arch, [tuple(range(len(arch)))], st.glow("doorlight", (1, .56, .20), 3.2), False, e)
    st.tube("doorarch", [(-.62, -.05, 0), (-.62, -.05, 1.45)] + [(-.62 * math.cos(a), -.05, 1.45 + .74 * math.sin(a)) for a in (math.pi * i / 12 for i in range(1, 12))] + [(.62, -.05, 1.45), (.62, -.05, 0)], .10, stone, e)
    for s in (-1, 1):
        st.box("slit", (.20, .05, .85), (s * 1.1, -.02, 1.75), st.glow("slit", (1, .60, .25), 2.4), .02, parent=e)
    st.box("step", (2.2, .8, .16), (0, -.45, .10), stone, .03, parent=e)
    st.box("step", (2.8, .8, .16), (0, -.95, .0), stone, .03, parent=e)
    st.light("POINT", tuple(Vector((1.35, 5.6, h(1.4, 5.6) + 1.2))), (0, 0, 0), 110, (1, .56, .22), .4)
    # the red shoes, in a row on a flat stone near us
    sx, sy = .95, -.2
    slab = st.rock("slab", (1.15, .48, .22), st.surface("slab", (.15, .135, .115), (.34, .31, .265), (.8, .95), 2.4, .8, 12), 3, 5, .12)
    slab.location = (sx, sy, h(sx, sy) + .08)
    zt = h(sx, sy) + .27
    for i in range(4):
        for s in (-1, 1):
            q = st.empty("shoe", (sx - .72 + i * .48 + s * .085, sy - .08, zt))
            q.rotation_euler, q.scale = (0, 0, s * -.10 + .06 * (i - 1.5)), (1.25,) * 3
            v, f, ring = [], [], 18
            for j, (y, w, t) in enumerate(((.13, .035, .085), (.10, .052, .105), (.03, .055, .095), (-.04, .056, .066), (-.12, .058, .052), (-.18, .046, .040), (-.225, .012, .034))):
                v += [(w * math.cos(TAU * a / ring), y, max(.0, t * (.5 + .5 * math.sin(TAU * a / ring)))) for a in range(ring)]
                if j:
                    f += [((j - 1) * ring + a, (j - 1) * ring + (a + 1) % ring, j * ring + (a + 1) % ring, j * ring + a) for a in range(ring)]
            st.mesh_obj("redshoe", v, f, M["red"], True, q).modifiers.new("s", "SUBSURF").render_levels = 2
            hole = dr.ball("inside", .040, M["shoe"], (0, .065, .094), q, .25, 18)
            hole.scale = (.95, 1.35, 1)
    # the wagon that brought them
    w = st.empty("wagon", (-2.75, 4.0, h(-2.75, 4.0)))
    w.rotation_euler = (0, 0, .65)
    st.box("bed", (1.4, 2.5, .10), (0, 0, .82), oak, .015, parent=w)
    for s in (-1, 1):
        for q in range(3):
            st.box("rail", (.05, 2.5, .13), (s * (.70 + .05 * q), 0, .98 + .19 * q), oak, .01, parent=w)
        for y in (-.8, .85):
            c = Vector((s * .86, y, .52))
            st.tube("rim", [c + Vector((0, .52 * math.cos(TAU * a / 24), .52 * math.sin(TAU * a / 24))) for a in range(25)], .05, oak, w)
            for a in range(4):
                d = Vector((0, .5 * math.cos(math.pi * a / 4), .5 * math.sin(math.pi * a / 4)))
                st.tube("spoke", [c - d, c, c + d], .024, oak, w)
            dr.ball("hub", .09, oak, c, w, 1, 16)
    st.tube("shaft", [(0, -1.25, .75), (0, -2.0, .5), (0, -2.9, .12)], .05, oak, w)
    straw = st.surface("straw", (.28, .19, .06), (.56, .42, .17), (.8, .95), 9, .8, 40)
    b = st.rock("strawbed", (.62, 1.1, .22), straw, 2, 4, .3, w)
    b.location = (0, 0, .95)
    # quiet pilgrims at the door
    for i, (x, y) in enumerate(((.35, 4.7), (1.95, 4.5), (2.75, 4.9))):
        person(ctx, M, (x, y, h(x, y)), 80 + i, .05, math.pi + .25 * (i - 1), 1.05, 10, None, M["red"])
    # firs
    needle = st.surface("fir", (.010, .028, .012), (.038, .078, .030), (.8, .95), 3, .8, 20)
    for i in range(24):
        s = r.choice((-1, 1))
        x, y = (s * r.uniform(4.6, 11), r.uniform(4, 14))
        k = r.uniform(1.0, 1.9)
        t = st.empty("fir", (x, y, h(x, y)))
        t.scale = (k, k, k)
        st.tube("trunk", [(0, 0, 0), (0, 0, 1), (0, 0, 2.6)], .07, oak, t, lambda u: 1.2 - .9 * u)
        for q in range(7):
            w0 = .98 * (1 - q / 7.6)
            pts = []
            for a in range(26):
                rr = w0 * (1 if a % 2 else .66) * r.uniform(.88, 1.08)
                pts.append((rr * math.cos(TAU * a / 26), rr * math.sin(TAU * a / 26), .45 + q * .40))
            st.mesh_obj("branches", pts + [(0, 0, 1.05 + q * .42)], [(a, (a + 1) % 26, 26) for a in range(26)], needle, False, t)
    for i in range(16):
        x, y = r.uniform(-4, 4.5), r.uniform(-4, 4)
        if abs(x - .8) > 1.3:
            dr.tuft("grass", grass, 20, .26, .18, i).location = (x, y, h(x, y))
    st.world_sky(7, 60, .13, .75)
    st.light("SUN", (9, 5, 4.4), (0, 3, 0), 3.4, (1, .62, .34), .03)
    st.light("AREA", (-4.0, -6, 5.0), (.4, 0, .8), 330, (.72, .80, 1), 3).visible_glossy = False
    st.light("AREA", (2.8, -3.0, 2.8), (sx, sy, zt), 60, (1, .82, .62), 1).visible_glossy = False
    st.motes(120, ((-4, 4), (-3, 6), (0, 5)), .010, st.glow("dust", (1, .80, .5), 1.4), F, (.5, 0, .2))
    st.camera((-.5, -8.0, 2.3), (.2, 2, 2.15), ctx.move, ctx.amount, F, 31, (.9, .4, 1.2), 4)
    st.grade((.78, .46, .36), 16, 120, .50, .45, 1.1, .12, .8)


def rye_bread(ctx):
    """A farmhouse table: a dark rye loaf, ears of rye, and the black spurs of ergot growing among the grain."""
    F, r = ctx.frames, random.Random(2)
    st.world_color((.024, .020, .017), 1)
    wall, oak = st.surface("limewash", (.16, .12, .08), (.32, .255, .175), (.85, .97), 1.1, .7, 9), st.surface("tableoak", (.10, .054, .026), (.27, .16, .085), (.5, .75), 1.7, .7, 15)
    st.box("wall", (18, .3, 11), (0, 5.4, 5), wall, 0)
    for i in range(17):
        st.box("tabletop", (18, .78, .3), (0, -10.0 + i * .80, -.15), oak, .025)
    st.box("windowglow", (1.7, .06, 2.2), (-2.6, 5.2, 5.4), st.glow("daywindow", (.70, .84, 1), 1.7), .02)
    for x in (-3.45, -2.6, -1.75):
        st.box("frame", (.10, .16, 2.3), (x, 5.12, 5.4), oak, .01)
    for z in (4.25, 5.4, 6.55):
        st.box("frame", (1.9, .16, .10), (-2.6, 5.12, z), oak, .01)
    crust = st.surface("crust", (.075, .030, .011), (.27, .125, .050), (.65, .9), 2.2, .9, 9)
    crumb = st.surface("crumb", (.20, .125, .065), (.40, .275, .155), (.85, .97), 9, 1.0, 26, bump_dist=.09)
    loaf = st.rock("loaf", (1.22, 1.0, .74), crust, 6, 5, .10)
    loaf.location = (1.35, 2.5, .62)
    flour = st.surface("flour", (.55, .48, .38), (.80, .73, .62), (.9, 1), 7, .4)
    for i in range(4):
        st.tube("score", [(1.35 - .62 + i * .40, 1.95, 1.12), (1.35 - .56 + i * .40, 2.45, 1.37), (1.35 - .50 + i * .40, 3.0, 1.18)], .045, flour, None, lambda u: math.sin(math.pi * min(.96, max(.04, u))) + .1)
    for i in range(2):                                     # two cut slices leaning on it
        s = st.lathe("slice", [(0, .07), (.60, .07), (.66, .05)], crumb, 48)
        c = st.lathe("slicecrust", [(.655, .085), (.70, .06), (.70, -.06), (.655, -.085)], crust, 48)
        for o in (s, c):
            o.location, o.rotation_euler, o.scale = (.42 - .30 * i, 1.55 - .28 * i, .50), (math.pi / 2 - .42, 0, .20), (1, .78, 1)
    board = st.lathe("board", [(0, 0), (1.95, 0), (2.0, .04), (1.95, .10), (0, .10)], st.surface("boardwood", (.17, .092, .045), (.38, .23, .125), (.5, .7), 1.6, .5, 14), 64)
    board.location, board.scale = (1.1, 2.1, .0), (1, .78, 1)
    # ears of rye standing in a jug, with ergot
    grain, stem = st.surface("grain", (.30, .20, .065), (.62, .46, .19), (.6, .8), 6, .4), st.surface("ryestem", (.26, .20, .075), (.52, .42, .18), (.7, .9), 5, .3)
    ergot = st.surface("ergot", (.010, .005, .012), (.045, .022, .045), (.35, .55), 6, .4)
    kern, spur = dr.hide(dr.ball("kern", .050, grain, (0, 0, 0), None, 2.1, 10)), dr.hide(st.tube("spur", [(0, 0, -.05), (.02, 0, .12), (.07, 0, .27), (.14, 0, .38)], .050, ergot, None, lambda u: .55 + 1.1 * math.sin(math.pi * (.12 + .82 * u))))

    def ear(parent, base, d, L, sick):
        d, tip = d.normalized(), None
        q = d.to_track_quat("Z", "Y").to_euler()
        e = st.empty("ear", base, parent)
        e.rotation_euler = q
        st.tube("stalk", [(0, 0, 0), (.02, 0, L * .5), (0, 0, L)], .017, stem, e)
        for i in range(13):
            for s in (-1, 1):
                z = L + i * .062
                k = 1 - .45 * abs(i / 13 - .4)
                dr.copy(kern, (s * .048 * k, 0, z), (0, s * .38, 0), k, e)
                st.tube("awn", [(s * .06, 0, z + .06), (s * .12, 0, z + .25), (s * .15, 0, z + .46)], .0045, stem, e)
        for i in sick:
            dr.copy(spur, (.05 if i % 2 else -.05, -.03, L + i * .062), (0, .25 if i % 2 else -.25, 0 if i % 2 else math.pi), .95, e)
        return e
    jug = st.surface("jug", (.13, .15, .16), (.30, .33, .33), (.2, .4), 3, .25)
    st.lathe("jug", [(0, 0), (.36, 0), (.50, .28), (.52, .60), (.40, .95), (.28, 1.12), (.32, 1.26), (.28, 1.25), (.24, 1.10), (.30, .9)], jug, 56).location = (2.95, 3.3, 0)
    for i in range(12):
        a = TAU * i * .618
        o = ear(None, Vector((2.95 + .12 * math.cos(a), 3.3 + .12 * math.sin(a), .8)), Vector((.36 * math.cos(a), .28 * math.sin(a), 1)), r.uniform(1.1, 1.7), (3, 8) if i % 2 else ())
        dr.swing(o, ctx, .015, 1.1, i, 1, 8, o.rotation_euler.y)
    # one large ear held up close, so the black spurs are unmistakable
    big = ear(None, Vector((.10, .55, .16)), Vector((1, -.10, .16)), .55, (1, 4, 6, 9, 11))
    big.scale = (1.55,) * 3
    for i in range(60):
        dr.copy(kern, (r.uniform(-.6, 2.6), r.uniform(-.5, 1.2), .035), (math.pi / 2, 0, r.uniform(0, 6)), r.uniform(.6, .9))
    for i in range(7):
        dr.copy(spur, (r.uniform(.2, 2.4), r.uniform(-.7, .3), .05), (math.pi / 2, r.uniform(0, 6), 0), .75)
    # knife and candle
    st.box("blade", (1.0, .16, .02), (-.2, 2.6, .05), st.surface("blade", (.25, .25, .25), (.5, .5, .5), (.2, .35), 6, .1, metallic=1), .008, (0, 0, .5))
    st.lathe("candle", [(0, 0), (.13, 0), (.12, .9), (0, .88)], flour, 24).location = (-.05, 3.9, 0)
    dr.flame(ctx, (-.05, 3.9, .95), .20, 110, None, 3)
    st.light("AREA", (-4.6, 1.5, 6.0), (.8, 1.8, .4), 720, (.74, .85, 1), 1.6)
    st.light("AREA", (3.4, -4.4, 4.6), (1.0, 1.0, .6), 230, (1, .72, .44), 1.6).visible_glossy = False
    st.motes(150, ((-3, 3), (-3, 4), (0, 5)), .009, st.glow("dust", (1, .86, .62), 1.4), F, (.2, 0, .25))
    st.camera((-.4, -8.0, 2.9), (.15, 1, 1.6), ctx.move, ctx.amount, F, 33, (.9, 1.5, .9), 4)
    st.grade(bloom=.45, threshold=1.05, exposure=.30)


ALL = (dance_street, dance_canal, dance_stage, physicians, mountain_shrine, rye_bread)
DAY = ((1, .84, .64), (.62, .78, 1), .9)
SETS = {
    "dance_canal": dict(at=(-1.15, -3.1, None), scale=.80, yaw=28, look=(1.5, 3.0, 2.2), outfit="none", act="amazed", cam=((-.5, -8.6, 2.5), (.1, 2, 2.0), 31), calm=.3, front=dict(at=(-.85, -3.6, None), yaw=0), light=DAY),
    "dance_street": dict(at=(-1.15, -2.6, None), scale=.80, yaw=28, look=(1.5, 2.0, 2.2), outfit="none", act="amazed", cam=((-.5, -8.2, 2.0), (.1, 2, 2.2), 31), calm=.3, front=dict(at=(-.85, -3.2, None), yaw=0), light=DAY),
    "dance_stage": dict(hero=(.8, 2, 2.35), at=(-1.30, -2.7, None), scale=.80, yaw=26, look=(1.5, 4.0, 3.0), outfit="none", act="point", cam=((-.6, -8.4, 2.3), (.2, 2, 2.35), 31), calm=.3, front=dict(at=(-.9, -3.3, None), yaw=0), light=DAY),
    "physicians": dict(hero=(1.35, 1, 2.35), at=(-1.15, -1.7, 0), scale=.86, yaw=32, look=(1.8, 2.4, 2.4), outfit="none", act="lean_in", cam=((-.4, -7.3, 2.3), (.1, 1, 2.15), 32), calm=.35, front=dict(at=(-.75, -2.2, 0), yaw=0), light=((1, .72, .45), (.45, .62, 1), .9)),
    "mountain_shrine": dict(at=(-1.20, -2.5, None), scale=.80, yaw=28, look=(1.6, 2.0, 1.4), outfit="none", act="lean_in", cam=((-.5, -8.0, 2.3), (.2, 2, 2.15), 31), calm=.3, front=dict(at=(-.85, -3.1, None), yaw=0), light=((1, .80, .62), (.60, .75, 1), .9)),
    "rye_bread": dict(hero=(1.35, 1, 1.5), at=(-1.30, -2.0, 0), scale=.84, yaw=32, look=(1.6, 2.5, .8), outfit="none", act="lean_in", cam=((-.4, -8.0, 2.9), (.15, 1, 1.6), 33), calm=.35, front=dict(at=(-.85, -2.7, 0), yaw=0), light=((1, .80, .58), (.55, .75, 1), .9)),
}
