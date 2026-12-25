"""The Bloop, 1997: an underwater microphone, the listening room, what people imagined, a blue whale, the ship in the ice, and the iceberg that did it."""
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector, noise

import dressing as dr
import scenes_ice as ice
import scenes_sky as sky
import scenes_sun as sun
import studio as st

TAU = math.tau
REAL = Path(__file__).resolve().parent.parent / "assets" / "pictures" / "bloop_spectrum.png"  # drawn from NOAA's own recording


def _deep(ctx, top=(.030, .170, .270), low=(.003, .016, .036), seed=1, sand=True, rays=True, fog=(.012, .070, .115), far=42):
    """Open water: light from above fading into the dark, rippled sand, slanting rays, drifting specks."""
    F, r = ctx.frames, random.Random(seed)
    w = bpy.context.scene.world or bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    n = st.Nodes(w.node_tree) if hasattr(st, "Nodes") else None
    t = w.node_tree
    t.nodes.clear()
    out, bg, ramp = t.nodes.new("ShaderNodeOutputWorld"), t.nodes.new("ShaderNodeBackground"), t.nodes.new("ShaderNodeValToRGB")
    sep, co, mr = t.nodes.new("ShaderNodeSeparateXYZ"), t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeMapRange")
    t.links.new(co.outputs["Generated"], sep.inputs[0])
    t.links.new(sep.outputs[2], mr.inputs["Value"])
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -.05, .75
    t.links.new(mr.outputs[0], ramp.inputs[0])
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*low, 1), (*top, 1)
    t.links.new(ramp.outputs[0], bg.inputs[0])
    t.links.new(bg.outputs[0], out.inputs[0])
    if sand:
        m = st.surface("deepsand", (.105, .090, .070), (.300, .265, .205), (.85, .97), 1.4, .6, 14)
        st.terrain("seabed", 90, 260, lambda x, y: .10 * st.fbm(x, y, 2.6, 5, seed) + .025 * math.sin(y * 5.5 + 1.4 * math.sin(x * .9)) + .6 * max(0, noise.noise(Vector((x * .10, y * .10, seed)))) * min(1, max(0, y - 5) / 8), m, (0, 28))
        for i in range(34):
            x, y, q = r.uniform(-7, 7), r.uniform(-1, 15), r.uniform(.08, .5)
            if abs(x) < 2.6 and y < 5:
                q *= .4
            st.rock("stone", (q, q * .8, q * .6), st.surface("deepstone", (.030, .034, .036), (.110, .115, .110), (.7, .95), 2, .7, 12), i % 8, 3, .35).location = (x, y, q * .15)
    if rays:
        m, nn, _ = st.material("ray")
        s = nn.add("ShaderNodeSeparateXYZ", {0: nn.add("ShaderNodeTexCoord").outputs["Generated"]})
        e = nn.math("POWER", nn.math("SUBTRACT", 1.0, nn.math("ABSOLUTE", nn.math("SUBTRACT", nn.math("MULTIPLY", s.outputs[0], 2.0), 1.0))), 2.0)
        nn.link(nn.add("ShaderNodeAddShader", {0: nn.add("ShaderNodeEmission", {"Color": (.34, .78, 1, 1), "Strength": nn.math("MULTIPLY", e, nn.math("MULTIPLY", s.outputs[2], .085))}).outputs[0], 1: nn.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
        for i in range(11):
            x, y, q = r.uniform(-7, 7), r.uniform(6, 17), r.uniform(.25, 1.0)
            o = st.mesh_obj("ray", [(-q * .4, 0, 11), (q * .4, 0, 11), (q - 1.8, 0, -.5), (-q - 1.8, 0, -.5)], [(0, 1, 2, 3)], m, False)
            o.location, o.visible_shadow = (x, y, 0), False
            dr.swing(o, ctx, .05, .5, i, 1, 8)
    st.motes(230, ((-6, 6), (-4, 13), (0, 8)), .011, st.glow("speck", (.62, .84, .92), .55), F, (.05, 0, -.07), seed)
    st.grade(fog, 7, far, .72, .5, 1.0, .35)


def _rings(ctx, at, color=(.35, .85, 1), n=5, speed=1.1, reach=7.0, power=1.5, face=(math.pi / 2, 0, 0)):
    """Sound, drawn as rings running out through the water and fading."""
    m = [st.material("ring%d" % i) for i in range(n)]
    for i in range(n):
        mat, nn, _ = m[i]
        em = nn.add("ShaderNodeEmission", {"Color": (*color, 1)})
        node = em if hasattr(em, "inputs") else em.node
        nn.link(nn.add("ShaderNodeAddShader", {0: node.outputs[0], 1: nn.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], mat.node_tree.nodes["Material Output"].inputs["Surface"])
        o = st.tube("ring", [(math.cos(TAU * k / 90), math.sin(TAU * k / 90), 0) for k in range(91)], .0045, mat)
        o.location, o.rotation_euler, o.visible_shadow = at, face, False
        for f in range(0, ctx.frames + 2, 2):
            u = (f / ctx.fps * speed / reach * 2 + i / n) % 1
            k = .05 + reach * u
            o.scale = (k, k, max(.4, 1.6 - u))
            node.inputs["Strength"].default_value = power * (1 - u) ** 1.6 * min(1, u * 9)
            o.keyframe_insert("scale", frame=f)
            node.inputs["Strength"].keyframe_insert("default_value", frame=f)


def _fish(ctx, at, n, seed, k=1.0, vel=(.5, 0, 0)):
    r = random.Random(seed)
    m = st.surface("silverfish", (.10, .16, .19), (.42, .52, .55), (.25, .45), 6, .2, metallic=.3)
    pr = [(0, -.30), (.018, -.26), (.050, -.12), (.058, 0), (.038, .13), (.012, .22), (0, .23)]
    b = st.lathe("fish", pr, m, 14)
    b.scale = (.55, 1, 1)
    base = dr.hide(b)
    tail = dr.hide(st.mesh_obj("fishtail", [(0, 0, 0), (0, .13, .09), (0, .08, 0), (0, .13, -.09)], [(0, 1, 2), (0, 2, 3)], m, False))
    yaw = math.atan2(vel[0], -vel[1])
    for i in range(n):
        p = Vector(at) + Vector((r.gauss(0, .8), r.gauss(0, .7), r.gauss(0, .42))) * k
        e = st.empty("f", p)
        e.rotation_euler, s = (0, 0, yaw), r.uniform(.7, 1.15) * k
        c = dr.copy(base, (0, 0, 0), (math.pi / 2, 0, 0), 1, e)
        c.scale = (.55, 1, 1)
        q = dr.copy(tail, (0, .21, 0), (0, 0, 0), 1, e)
        e.scale = (s, s, s)
        dr.swing(q, ctx, .55, 11, i, 2, 2)
        for f in range(0, ctx.frames + 4, 4):
            t = f / ctx.fps
            e.location = p + Vector(vel) * t + Vector((0, 0, .06 * math.sin(t * 1.4 + i)))
            e.keyframe_insert("location", frame=f)


def hydrophone(ctx):
    """An underwater microphone moored to the bottom of the Pacific, and a sound rolling in from the dark."""
    F, r = ctx.frames, random.Random(97)
    _deep(ctx, seed=4)
    yellow, steel, black = st.surface("hydroyellow", (.46, .22, .012), (.80, .46, .045), (.28, .5), 2.4, .3, 14), st.surface("hydrosteel", (.16, .17, .18), (.42, .43, .44), (.25, .45), 4, .3, metallic=.8), st.surface("rubber", (.008, .008, .009), (.028, .028, .030), (.5, .7), 5, .3)
    rust, rope = st.surface("anchoriron", (.045, .026, .018), (.170, .085, .050), (.7, .95), 3, .9, 14), st.surface("moorrope", (.13, .11, .075), (.32, .28, .20), (.8, .95), 8, .5, 40)
    X, Y = 1.55, 1.7
    for i in range(3):                                     # railway-wheel anchor
        st.lathe("anchor", [(0, 0), (.52, 0), (.56, .05), (.56, .14), (.40, .17), (.14, .20), (0, .20)], rust, 44).location = (X, Y, -.02 + i * .17)
    links = st.tube("chain", [(X, Y, .5), (X + .01, Y, .8), (X, Y, 1.05)], .035, steel)
    e = st.empty("mooring", (X, Y, 1.0))
    dr.swing(e, ctx, .035, .9, 0, 1)
    dr.swing(e, ctx, .025, .7, 1, 0)
    st.tube("line", [(0, 0, 0), (0, 0, .4), (0, 0, .72)], .022, rope, e)
    # the instrument: a pressure case in a cage, with the listening element on top
    st.lathe("case", [(0, .70), (.17, .70), (.20, .74), (.20, 1.62), (.17, 1.66), (0, 1.66)], yellow, 44, e)
    for z in (.80, 1.18, 1.55):
        st.lathe("band", [(.202, z - .03), (.218, z - .03), (.218, z + .03), (.202, z + .03)], steel, 44, e)
    for i in range(4):
        a = TAU * i / 4 + .4
        st.tube("cage", [(.05 * math.cos(a), .05 * math.sin(a), .55), (.30 * math.cos(a), .30 * math.sin(a), .72), (.31 * math.cos(a), .31 * math.sin(a), 1.2), (.30 * math.cos(a), .30 * math.sin(a), 1.68), (.06 * math.cos(a), .06 * math.sin(a), 2.0)], .018, steel, e)
    for z in (.95, 1.42):
        st.tube("hoop", [(.31 * math.cos(TAU * i / 40), .31 * math.sin(TAU * i / 40), z) for i in range(41)], .014, steel, e)
    st.lathe("ear", [(0, 1.66), (.05, 1.66), (.05, 1.74), (.085, 1.78), (.095, 1.90), (.085, 2.02), (.03, 2.07), (0, 2.07)], black, 30, e)
    dr.ball("status", .024, st.glow("status", (.25, 1, .45), 9), (-.09, -.185, 1.50), e, 1, 12)
    st.box("plate", (.18, .02, .24), (0, -.205, 1.18), st.surface("label", (.52, .50, .44), (.74, .72, .66), (.4, .6), 3, .1), .01, parent=e)
    for i in range(5):
        st.box("text", (.13 - .03 * (i % 2), .012, .013), (0, -.217, 1.255 - i * .035), black, 0, parent=e)
    st.tube("line2", [(0, 0, 2.05), (0, 0, 2.6), (0, 0, 3.0)], .022, rope, e)
    orange = st.surface("float", (.52, .10, .012), (.86, .24, .035), (.3, .5), 3, .25)
    for i, z in enumerate((3.2, 3.62, 4.04)):              # glass floats in plastic hats
        b = dr.ball("float", .23, orange, (0, 0, z), e, .92, 30)
        st.lathe("rim", [(.225, z - .025), (.275, z - .025), (.275, z + .025), (.225, z + .025)], orange, 34, e)
    _rings(ctx, (X + 1.6, 13, 3.6), (.30, .80, 1), 6, 2.0, 9.5, 2.2)
    _fish(ctx, (-2.4, 7, 3.6), 34, 5, 1.0, (.42, -.05, 0))
    _fish(ctx, (3.6, 9, 5.2), 22, 6, .9, (-.35, 0, .02))
    star = st.surface("starfish", (.30, .070, .030), (.62, .200, .090), (.7, .9), 6, .7)
    for i, (x, y) in enumerate(((.35, .5), (2.7, .2), (-2.6, 2.2))):
        for q in range(5):
            a = TAU * q / 5 + i
            st.tube("arm", [(x, y, .07), (x + .09 * math.cos(a), y + .09 * math.sin(a), .065), (x + .19 * math.cos(a), y + .19 * math.sin(a), .035)], .042, star, None, lambda u: 1.1 - .8 * u)
    st.light("SUN", (-2, 6, 12), (0, 2, 0), 1.3, (.50, .84, 1), .3)
    st.light("AREA", (-3.8, -5, 5), (.8, 1, 1.2), 420, (.72, .92, 1), 3).visible_glossy = False
    st.light("AREA", (4.6, -2, 4.2), (X, Y, 1.8), 200, (1, .82, .58), 1.6).visible_glossy = False
    st.light("AREA", (3.6, 6, 6), (X, Y, 2.2), 330, (.30, .74, 1), 2).visible_glossy = False
    st.camera((-.5, -8.2, 2.0), (.15, 2, 2.55), ctx.move, ctx.amount, F, 30, (X, Y - .3, 2.2), 5)


def listening_room(ctx):
    """An ocean sound laboratory in 1997: beige computers, tape reels, and the real Bloop glowing on the screens."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1997)
    st.world_color((.010, .013, .018), 1)
    beige, dark, grey = st.surface("beigeplastic", (.31, .28, .215), (.47, .435, .345), (.45, .65), 2, .15, 14), st.surface("rackblack", (.012, .013, .015), (.040, .042, .046), (.35, .55), 4, .2), st.surface("rackgrey", (.075, .080, .086), (.170, .180, .190), (.4, .6), 3, .2, 12)
    st.box("wall", (18, .2, 8), (0, 4.4, 4), st.surface("labwall", (.065, .095, .115), (.115, .155, .180), (.8, .95), 1.2, .1, 10), 0)
    st.box("floor", (18, 16, .1), (0, 0, -.05), dr.blocks("lino", (.095, .110, .118), (.175, .195, .205), (.05, .055, .06), (1.4, 1.4, 1.4), 1.0, .1, (.25, .45)), 0)
    st.box("ceiling", (18, 16, .1), (0, 0, 6.0), dr.blocks("tiles", (.17, .18, .185), (.25, .26, .265), (.08, .085, .09), (1.2, 1.2, 1.2), 1.0, .1), 0)
    img = bpy.data.images.load(str(REAL), check_existing=True)

    def screen(name, u0, u1, scroll, strength):
        m, n, b = st.material(name)
        uv = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Generated"]})
        sh = n.add("ShaderNodeValue")
        val = (sh.node if hasattr(sh, "node") else sh).outputs[0]
        for f, v in ((0, u0), (F, u0 + scroll)):
            val.default_value = v
            val.keyframe_insert("default_value", frame=f)
        u = n.math("FRACT", n.math("ADD", val, n.math("MULTIPLY", uv.outputs[0], u1 - u0)))
        t = n.add("ShaderNodeTexImage", {"Vector": n.add("ShaderNodeCombineXYZ", {0: u, 1: uv.outputs[2], 2: 0.0}).outputs[0]})
        tex = t.node if hasattr(t, "node") else t
        tex.image = img
        line = n.math("ADD", .82, n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", uv.outputs[2], 700.0)), .18))
        n.link(n.add("ShaderNodeEmission", {"Color": tex.outputs[0], "Strength": n.math("MULTIPLY", line, strength)}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
        return m

    def crt(x, y, z, w, h, yaw, mat):
        e = st.empty("crt", (x, y, z))
        e.rotation_euler = (0, 0, yaw)
        st.box("shell", (w + .22, .50, h + .24), (0, .30, 0), beige, .05, parent=e)
        st.box("tail", (w * .8, .45, h * .8), (0, .72, 0), beige, .12, parent=e)
        for dx, dz, sx, sz in ((0, h / 2 + .06, w + .22, .11), (0, -h / 2 - .06, w + .22, .11), (w / 2 + .055, 0, .10, h), (-w / 2 - .055, 0, .10, h)):
            st.box("bezel", (sx, .10, sz), (dx, .02, dz), beige, .02, parent=e)
        st.box("glass", (w, .02, h), (0, .05, 0), mat, 0, parent=e)
        dr.ball("led", .012, st.glow("led", (.2, 1, .3), 6), (w / 2 + .02, -.035, -h / 2 - .06), e, 1, 8)
        return e
    # desk along the wall with the big screen
    top = st.surface("desktop", (.24, .20, .145), (.38, .325, .245), (.35, .55), 1.5, .1, 12)
    X, Y, T = 1.35, 2.2, 1.12
    st.box("desk", (5.4, 1.5, .08), (X, Y, T - .04), top, .02)
    for x in (-1.2, .55, 2.3, 3.9):
        st.box("leg", (.08, 1.4, T), (x, Y, T / 2), grey, .01)
    main = screen("bloopscreen", .12, .72, .12, 1.7)
    crt(X, Y + .05, T + .86, 1.72, 1.16, 0, main)
    st.box("stand", (.9, .6, .14), (X, Y + .35, T + .08), beige, .04)
    crt(X + 1.75, Y + .15, T + .56, .86, .66, -.38, screen("sidescreen", .20, .50, .10, 1.4))
    st.box("pcase", (1.0, .8, .20), (X + 1.75, Y + .45, T + .10), beige, .02)
    wave = st.glow("wavegreen", (.20, 1, .42), 3.5)
    e = crt(X - 1.72, Y + .15, T + .50, .78, .60, .38, st.surface("darkglass", (.004, .012, .008), (.010, .024, .015), (.08, .15), 3, 0))
    o = st.tube("trace", [((i / 160 - .5) * .72, .03, .05 * math.sin(i * .9) * (.25 + 3.2 * math.exp(-((i - 92) / 13) ** 2)) + .012 * math.sin(i * 2.7)) for i in range(161)], .006, wave, e)
    dr.swing(o, ctx, .05, 9, 0, 0, 2)
    kb = st.box("keyboard", (.92, .32, .05), (X, Y - .50, T + .035), beige, .015, (.08, 0, 0))
    for i in range(4):
        for q in range(15):
            st.box("key", (.045, .05, .025), (X - .385 + q * .055, Y - .61 + i * .065, T + .066 + i * .005), grey if q in (0, 14) else beige, .006)
    st.box("mouse", (.10, .16, .05), (X + .66, Y - .50, T + .03), beige, .02)
    mug = st.surface("bluemug", (.020, .060, .140), (.045, .115, .230), (.12, .25), 4, .1)
    st.lathe("mug", [(0, 0), (.075, 0), (.08, .17), (.070, .17), (.065, .01), (0, .01)], mug, 26).location = (X - .82, Y - .42, T)
    paper = st.surface("paper", (.56, .55, .50), (.76, .75, .70), (.85, .95), 2, .1)
    for i in range(5):
        st.box("sheet", (.40, .30, .006), (X - 1.45 + .05 * i, Y - .48 + .02 * i, T + .008 + i * .007), paper, 0, (0, 0, .15 * i - .2))
    # racks of recorders with turning reels
    tape, silver = st.surface("tape", (.030, .014, .008), (.070, .035, .022), (.25, .4), 8, .1), st.surface("reel", (.30, .31, .32), (.58, .59, .60), (.18, .32), 5, .1, metallic=.9)
    for k_, x in enumerate((-3.55, 4.65)):
        st.box("rack", (1.35, .9, 4.3), (x, 3.7, 2.15), dark, .03)
        for i in range(6):
            z = .55 + i * .68
            st.box("unit", (1.20, .05, .60), (x, 3.23, z), grey, .015)
            if i in (3, 4):
                for s in (-1, 1):
                    q = st.empty("reel", (x + s * .30, 3.17, z))
                    st.lathe("t", [(.07, -.02), (.19 if s > 0 else .23, -.02), (.19 if s > 0 else .23, .02), (.07, .02)], tape, 36, q).rotation_euler = (math.pi / 2, 0, 0)
                    for a in range(3):
                        st.box("spoke", (.05, .012, .46), (0, -.03, 0), silver, .005, (0, TAU * a / 6, 0), q)
                    st.key(q, "rotation_euler", 0, 0, 1)
                    st.key(q, "rotation_euler", F, 2.4 * F / fps, 1)
            else:
                for q in range(7):
                    dr.ball("lamp", .017, st.glow("lamp%d" % (q % 3), ((.2, 1, .35), (1, .55, .12), (1, .16, .10))[q % 3], 5), (x - .45 + q * .15, 3.195, z + .16), None, 1, 8)
                    st.lathe("knob", [(0, 0), (.035, 0), (.030, .05), (0, .05)], dark, 16).location = (x - .45 + q * .15, 3.20, z - .08)
                    bpy.context.scene.collection.objects[-1].rotation_euler = (math.pi / 2, 0, 0)
    # a chart of the Pacific on the wall
    sea, land, red = st.surface("chartsea", (.13, .27, .35), (.21, .37, .45), (.7, .9), 2, .1), st.surface("chartland", (.40, .34, .20), (.55, .48, .31), (.7, .9), 4, .2), st.glow("pin", (1, .16, .08), 3)
    cx, cz = 1.35, 4.35
    st.box("chart", (3.6, .04, 1.75), (cx, 4.27, cz), sea, .01)
    st.box("chartframe", (3.76, .03, 1.91), (cx, 4.285, cz), dark, .02)
    for sx, pts in ((1, [(1.8, .87), (.95, .87), (1.02, .55), (1.22, .30), (1.50, .10), (1.36, -.12), (1.50, -.42), (1.44, -.70), (1.55, -.72), (1.8, -.30)]), (-1, [(-1.8, .87), (-1.05, .87), (-1.20, .55), (-1.45, .35), (-1.8, .20)]), (-2, [(-1.75, -.10), (-1.35, .0), (-1.10, -.25), (-1.28, -.52), (-1.75, -.42)]), (3, [(-1.8, -.87), (1.8, -.87), (1.8, -.76), (1.1, -.79), (.4, -.76), (-.4, -.80), (-1.8, -.77)])):
        o = st.mesh_obj("land", [(cx + a, 4.243, cz + b) for a, b in pts], [tuple(range(len(pts)))], land, False)
    for a, b in ((.45, -.45), (-.55, .10), (.30, .22), (-.10, -.12)):
        dr.ball("pin", .035, red if (a, b) == (.45, -.45) else st.glow("pin2", (.3, .9, 1), 2.5), (cx + a, 4.22, cz + b), None, 1, 12)
    for i in range(3):
        q = .12 + .12 * i
        st.tube("circle", [(cx + .45 + q * math.cos(TAU * a / 40), 4.235, cz - .45 + q * .8 * math.sin(TAU * a / 40)) for a in range(41)], .006, red)
    # the scientist, headphones on, leaning toward the screen
    M = sun._folk()
    jumper = st.surface("jumper", (.075, .110, .060), (.170, .230, .135), (.85, .95), 6, .6, 50)
    g, h = sun._man((X + .55, Y - 1.15, .0), math.pi - .30, jumper, st.surface("jeans", (.018, .035, .075), (.050, .085, .155), (.8, .95), 5, .4, 40), M["skin"], M["hat"], 1.05, ((1.0, 1.0), (1.2, 1.5)))
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    c = dr.ball("hair", .140, st.surface("brownhair", (.045, .022, .012), (.120, .062, .036), (.6, .85), 10, .8), (0, .018, 1.745), g, 1, 24)
    c.scale = (1.02, 1.04, .92)
    st.tube("headband", [(.145 * math.cos(a), 0, 1.70 + .185 * math.sin(a)) for a in [math.pi * i / 16 for i in range(17)]], .016, dark, g)
    for s in (-1, 1):
        q = st.lathe("cup", [(0, 0), (.060, 0), (.066, .03), (.05, .06), (0, .06)], dark, 24, g)
        q.location, q.rotation_euler = (s * .125, 0, 1.69), (0, s * math.pi / 2, 0)
    dr.swing(g, ctx, .05, 1.3, 0, 2, base=math.pi - .30)
    st.light("AREA", (X, Y - .25, T + .9), (X - .6, -3, .8), 30, (1, .55, .40), 1.4).visible_camera = False
    st.light("AREA", (-3.6, -4.6, 4.8), (.4, .8, 1.0), 250, (.62, .80, 1), 2.6).visible_glossy = False
    st.light("AREA", (4.6, -2.8, 4.4), (1.6, 1.4, 1.2), 190, (1, .74, .48), 2).visible_glossy = False
    st.light("AREA", (1.0, 2.4, 5.8), (1.0, 3.4, 2), 150, (.80, .90, 1), 3).visible_glossy = False
    st.camera((-.4, -7.0, 2.4), (.22, 1, 2.40), ctx.move, ctx.amount, F, 31, (X, Y, 2.0), 5)
    st.grade(bloom=.44, threshold=1.0, exposure=.32)


def deep_monster(ctx):
    """What people imagined: a small submarine's headlight finds an enormous squid rising out of the dark."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(40)
    _deep(ctx, (.012, .070, .125), (.001, .007, .018), 6, True, False, (.005, .030, .055), 40)
    skin, n, b = st.material("squidskin")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.6, "Detail": 7, "Roughness": .6}).outputs[0]
    dots = n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 13.0}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: n.add("ShaderNodeMapRange", {"Value": dots, "From Min": .12, "From Max": .30}).outputs[0], 6: (.17, .012, .010, 1), 7: n.ramp(a, [(.35, (.34, .055, .035)), (.55, (.60, .17, .10)), (.72, (.78, .40, .27))])}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value = .28, .5
    b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Radius"].default_value = .25, (.30, .08, .05)
    n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": .35, "Distance": .08}).outputs[0], b.inputs["Normal"])
    e = st.empty("squid", (1.75, 6.6, 3.55))
    e.scale = (1.22, 1.22, 1.08)
    for f in range(0, F + 4, 4):
        t = f / fps
        e.location = (1.75 + .08 * math.sin(t * .7), 6.6 - .22 * t, 3.55 + .14 * math.sin(t * 1.1))
        e.rotation_euler = (.30 + .03 * math.sin(t * .9), -.42 + .03 * math.sin(t * .8), 0)
        e.keyframe_insert("location", frame=f)
        e.keyframe_insert("rotation_euler", frame=f)
    st.lathe("mantle", [(0, 4.1), (.10, 3.95), (.34, 3.35), (.60, 2.5), (.76, 1.6), (.80, .9), (.74, .38), (.60, .30), (.0, .34)], skin, 60, e)
    for s in (-1, 1):                                      # fins rippling at the tip
        v, k = [], 24
        for i in range(k + 1):
            for q in range(6):
                u = i / k
                w = 1.25 * math.sin(math.pi * u ** .8) ** .8 * q / 5
                v.append((s * (.08 + .50 * u + w), .10 * math.sin(u * 9 + q), 3.95 - 1.7 * u + .25 * q / 5))
        o = st.mesh_obj("fin", v, [(i * 6 + q, i * 6 + q + 1, (i + 1) * 6 + q + 1, (i + 1) * 6 + q) for i in range(k) for q in range(5)], skin, True, e)
        o.modifiers.new("t", "SOLIDIFY").thickness = .05
        dr.swing(o, ctx, .022, 2.2, s, 1)
    hd = dr.ball("head", .56, skin, (0, 0, .02), e, 1.0, 40)
    hd.scale = (1.0, .92, .95)
    gold, blk = st.surface("squidiris", (.42, .28, .06), (.84, .66, .24), (.08, .15), 9, .1), st.surface("squidpupil", (.002, .002, .003), (.006, .006, .008), (.03, .06), 3, 0)
    for s in (-1, 1):                                      # eyes as big as dinner plates
        d = Vector((s * .72, -.62, .10)).normalized()
        c = Vector((0, 0, .02)) + d * .50
        dr.ball("lid", .215, skin, c, e, 1, 28)
        dr.ball("iris", .190, gold, c + d * .055, e, 1, 32)
        dr.ball("pupil", .120, blk, c + d * .140, e, 1, 28)
        dr.ball("shine", .024, st.glow("eyeshine", (.8, .95, 1), 5), c + d * .235 + Vector((.05, 0, .06)), e, 1, 10)
    suck = st.surface("sucker", (.52, .30, .24), (.82, .62, .54), (.35, .55), 5, .2)
    rings = 14
    for i in range(10):                                    # eight arms and two long tentacles, each a curling chain
        long, a0 = i in (2, 7), TAU * i / 10 + .3
        L, segs = (6.6 if long else r.uniform(3.2, 4.2)), 40
        poses = []
        for s in range(rings + 1):
            t, p, pts = s / rings * F / fps, Vector((.34 * math.cos(a0), .34 * math.sin(a0), -.28)), []
            out = Vector((math.cos(a0), math.sin(a0) * .8 - .28, 0))
            for q in range(segs + 1):
                u = q / segs
                pts.append(p.copy())
                bend = .25 + 1.1 * math.sin(u * 3.0 - t * 1.4 + i * 1.7) * u + (.5 if not long else -.15)
                side = Vector((-out.y, out.x, 0)) * (.55 * math.sin(u * 4.2 + t * 1.1 + i * 2.3) * u)
                p = p + (out * bend * .55 + side + Vector((0, 0, -1.0 + .75 * u * math.sin(i * 1.3 + t * .5)))).normalized() * (L / segs)
            poses.append(pts)
        rad = lambda u: (.150 * (1 - u) ** .8 + .014) if not long else (.075 if u < .84 else .075 + .07 * math.sin((u - .84) / .16 * math.pi))
        k = 14

        def skinning(pts):
            v = []
            for q, p in enumerate(pts):
                d = (pts[min(q + 1, segs)] - pts[max(q - 1, 0)]).normalized()
                x = d.cross(Vector((0, 1, .01))).normalized()
                y = d.cross(x)
                v += [p + (x * math.cos(TAU * j / k) + y * math.sin(TAU * j / k)) * rad(q / segs) for j in range(k)]
            return v
        o = st.mesh_obj("arm", [tuple(p) for p in skinning(poses[0])], [(q * k + j, q * k + (j + 1) % k, (q + 1) * k + (j + 1) % k, (q + 1) * k + j) for q in range(segs) for j in range(k)], skin, True, e)
        o.shape_key_add(name="Basis")
        for s, pts in enumerate(poses):
            kb = o.shape_key_add(name="s%d" % s)
            for j, p in enumerate(skinning(pts)):
                kb.data[j].co = p
        for s in range(rings + 1):
            kb = o.data.shape_keys.key_blocks["s%d" % s]
            for q, val in ((s - 1, 0), (s, 1), (s + 1, 0)):
                if 0 <= q <= rings:
                    kb.value = val
                    kb.keyframe_insert("value", frame=q * F / rings)
    # the submarine
    hull, dark = st.surface("subhull", (.42, .30, .035), (.72, .54, .085), (.25, .45), 2, .25, 12), st.surface("subdark", (.012, .013, .015), (.040, .042, .046), (.4, .6), 4, .2)
    s = st.empty("sub", (-2.5, 6.4, 5.2))
    s.rotation_euler = (0, .12, 0)
    for f in range(0, F + 4, 4):
        t = f / fps
        s.location = (-2.5 + .10 * t, 6.4, 5.2 + .06 * math.sin(t))
        s.keyframe_insert("location", frame=f)
    q = st.lathe("hull", [(0, -1.05), (.16, -1.0), (.34, -.70), (.40, -.2), (.40, .45), (.32, .85), (.14, 1.05), (0, 1.08)], hull, 44, s)
    q.rotation_euler = (0, math.pi / 2, 0)
    st.box("tower", (.55, .26, .40), (-.05, 0, .50), hull, .08, parent=s)
    st.tube("scope", [(-.05, 0, .65), (-.05, 0, .92), (.05, 0, .96)], .022, dark, s)
    for x in (-.45, 0, .45):
        dr.ball("port", .075, st.glow("porthole", (1, .74, .36), 3), (x, -.365, .06), s, .9, 18)
        st.tube("portrim", [(x + .085 * math.cos(TAU * i / 24), -.385, .06 + .085 * math.sin(TAU * i / 24)) for i in range(25)], .014, dark, s)
    prop = st.empty("prop", (-1.12, 0, 0), s)
    for i in range(3):
        st.box("blade", (.03, .07, .50), (0, 0, 0), dark, .01, (TAU * i / 6, .5, 0), prop)
    st.key(prop, "rotation_euler", 0, 0, 0)
    st.key(prop, "rotation_euler", F, 8 * F / fps, 0)
    dr.ball("headlamp", .10, st.glow("headlamp", (1, .95, .80), 14), (1.06, -.05, .02), s, 1, 18)
    beam, nn, _ = st.material("lampbeam")
    g = nn.add("ShaderNodeSeparateXYZ", {0: nn.add("ShaderNodeTexCoord").outputs["Generated"]})
    edge = nn.math("SUBTRACT", 1.0, nn.add("ShaderNodeLayerWeight", {"Blend": .35}).outputs[1])
    nn.link(nn.add("ShaderNodeAddShader", {0: nn.add("ShaderNodeEmission", {"Color": (1, .92, .72, 1), "Strength": nn.math("MULTIPLY", edge, nn.math("MULTIPLY", nn.math("POWER", nn.math("SUBTRACT", 1.0, g.outputs[2]), 1.6), .11))}).outputs[0], 1: nn.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], beam.node_tree.nodes["Material Output"].inputs["Surface"])
    c = st.lathe("beam", [(.09, 0), (1.25, 4.6)], beam, 40, s)
    c.location, c.rotation_euler, c.visible_shadow = (1.1, -.05, .02), (0, math.pi / 2 + .22, 0), False
    lamp = st.light("SPOT", (-1.3, 6.2, 5.2), (2.0, 6.0, 3.9), 3000, (1, .90, .70), .1, 46, .7)
    st.light("AREA", (4.8, 1.5, 6.4), (1.8, 6, 3.6), 720, (.30, .70, 1), 2.4).visible_glossy = False
    st.light("AREA", (-.4, 1.0, 1.0), (1.8, 6, 3.8), 260, (.46, .86, .92), 2.4).visible_glossy = False
    st.light("AREA", (-3.8, -5, 4.6), (.2, .2, .8), 300, (.66, .90, 1), 2.6).visible_glossy = False
    st.camera((-.5, -8.4, 1.95), (.18, 2, 2.95), ctx.move, ctx.amount, F, 29, (1.4, 5, 3.4), 6)


def blue_whale(ctx):
    """The loudest animal we know, a blue whale, gliding overhead with its call spreading out around it."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(190)
    _deep(ctx, (.055, .270, .400), (.006, .034, .066), 9)
    skin, n, b = st.material("whaleskin")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 5.5, "Detail": 6, "Roughness": .7}).outputs[0]
    n.link(n.ramp(a, [(.38, (.050, .080, .105)), (.52, (.105, .155, .190)), (.66, (.230, .290, .320))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .42
    z = n.add("ShaderNodeSeparateXYZ", {0: co})
    pleat = n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", n.add("ShaderNodeMath", {0: z.outputs[1], 1: z.outputs[2]}, operation="ARCTAN2").outputs[0], 52.0)), n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": z.outputs[2], "From Min": -.12, "From Max": -.40}).outputs[0], n.add("ShaderNodeMapRange", {"Value": z.outputs[0], "From Min": .4, "From Max": -.6}).outputs[0]))
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", n.math("MULTIPLY", a, .4), pleat), "Strength": .55, "Distance": .06}).outputs[0], b.inputs["Normal"])
    # head toward -X; body eleven units long; flukes sweep up and down
    L, nx, k, steps = 11.0, 80, 40, 14
    prof = lambda u: 1.16 * (math.sin(math.pi * min(1, u / .62) / 2) ** .62 if u < .40 else (.965 * (1 - ((u - .40) / .62) ** 1.55) + .055))
    e = st.empty("whale", (1.6, 10.5, 5.1))
    e.scale = (1.12, 1.35, 1.35)
    e.rotation_euler = (.10, .02, .72)
    wave = lambda u, t: .85 * max(0, u - .35) ** 1.7 * math.sin(t * 1.5 - u * 2.4)

    def body(t):
        v = []
        for i in range(nx + 1):
            u = i / nx
            R = prof(u)
            jaw = max(0, 1 - u / .34)
            for j in range(k):
                q = TAU * j / k
                y, zz = R * math.cos(q) * (1 + .16 * jaw), R * math.sin(q)
                zz = zz * (.62 if zz > 0 else 1.02) * (1 - .30 * jaw * (zz > 0))
                y *= 1 - .45 * max(0, u - .6) / .4
                v.append((-L * .42 + L * u, y, zz + wave(u, t)))
        return v
    steps_t = [s / steps * F / fps for s in range(steps + 1)]

    def morph(o, fn):
        o.shape_key_add(name="Basis")
        for s, t in enumerate(steps_t):
            kb = o.shape_key_add(name="s%d" % s)
            for j, p in enumerate(fn(t)):
                kb.data[j].co = p
        for s in range(steps + 1):
            kb = o.data.shape_keys.key_blocks["s%d" % s]
            for q, val in ((s - 1, 0), (s, 1), (s + 1, 0)):
                if 0 <= q <= steps:
                    kb.value = val
                    kb.keyframe_insert("value", frame=q * F / steps)
    o = st.mesh_obj("body", body(0), [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(nx) for j in range(k)] + [tuple(range(k))], skin, True, e)
    morph(o, body)
    for s in (-1, 1):                                      # flukes
        out = [(0, 0), (.35, .55), (1.05, 1.45), (1.35, 1.85), (1.30, 1.30), (1.05, .70), (.92, .10), (.80, 0)]

        def fluke(t, s=s):
            base = L * .565
            return [(base + x - .25, s * y, wave(1.0, t) + .50 * x * math.cos(t * 1.5 - 2.4) + d) for d in (.05, -.05) for x, y in out]
        nn = len(out)
        o = st.mesh_obj("fluke", fluke(0), [tuple(range(nn)), tuple(range(2 * nn - 1, nn - 1, -1))] + [(i, (i + 1) % nn, nn + (i + 1) % nn, nn + i) for i in range(nn)], skin, True, e)
        morph(o, fluke)
        p = st.lathe("flipper", [(0, 0), (.20, .12), (.25, .6), (.17, 1.3), (.05, 1.75), (0, 1.8)], skin, 24, e)
        p.scale, p.location = (1, .26, 1), (-1.6, s * .95, -.42)
        p.rotation_euler = (s * 2.05, .62, 0)
        dr.swing(p, ctx, .12, 1.2, 0, 0, base=s * 2.05)
        ey = dr.ball("eye", .070, st.surface("whaleeye", (.004, .004, .005), (.012, .012, .014), (.04, .08), 3, 0), (-3.05, s * .97, -.26), e, 1, 16)
        st.tube("mouth", [(-4.55, s * .30, -.05), (-4.1, s * .82, .02), (-3.5, s * 1.05, -.02), (-3.1, s * 1.09, -.18)], .020, st.surface("whaleline", (.020, .030, .038), (.045, .062, .075), (.6, .8)), e)
    d = st.lathe("dorsal", [(0, 0), (.20, .0), (.10, .20), (.02, .32), (0, .33)], skin, 16, e)
    d.location, d.scale = (L * .33, 0, .42), (1.3, .25, 1)
    for f in range(0, F + 4, 4):
        t = f / fps
        e.location = (2.1 - .26 * t, 9.6 - .22 * t, 4.9 + .12 * math.sin(t * .8))
        e.keyframe_insert("location", frame=f)
    _rings(ctx, (-1.6, 5.4, 4.6), (.45, .95, .92), 5, 1.3, 5.2, 1.3)
    _fish(ctx, (3.0, 5.2, 2.0), 30, 15, .8, (-.40, .02, 0))
    weed = st.surface("seagrass", (.020, .075, .040), (.070, .190, .095), (.6, .85), 4, .3)
    t0 = [dr.hide(dr.tuft("seagrass", weed, 24, .75, .22, i)) for i in range(4)]
    for i in range(46):
        x, y = r.choice((r.uniform(-5, -2.2), r.uniform(.9, 5.5))), r.uniform(-.5, 8)
        o = dr.copy(t0[i % 4], (x, y, 0), (0, 0, r.random() * 6), r.uniform(.6, 1.3))
        dr.swing(o, ctx, .13, 1.1, x, 1, 6)
    st.light("SUN", (-2, 3, 12), (0, 5, 0), 2.4, (.60, .90, 1), .2)
    st.light("AREA", (-3.8, -5, 4.8), (.6, 1, 1), 380, (.78, .94, 1), 3).visible_glossy = False
    st.light("AREA", (0, 4, .6), (0, 10, 5), 420, (.40, .74, .86), 5).visible_glossy = False
    st.camera((-.5, -8.4, 1.9), (.18, 2, 3.0), ctx.move, ctx.amount, F, 29, (0, 9, 4.6), 7)


def _sea(ctx, dark=(.004, .024, .036), pale=(.030, .100, .125), amp=.10, y0=-30, size=140, scale=.55):
    F, fps = ctx.frames, ctx.fps
    m, n, b = st.material("polarsea")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, 1.9, 1)}).outputs[0], "W": 0.0, "Scale": scale, "Detail": 9, "Roughness": .58}, noise_dimensions="4D")
    for f in (0, F):
        a.inputs["W"].default_value = .42 * f / fps
        a.inputs["W"].keyframe_insert("default_value", frame=f)
    n.link(n.ramp(a.outputs[0], [(.40, dark), (.66, pale)]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .07
    n.link(n.add("ShaderNodeBump", {"Height": a.outputs[0], "Strength": .75, "Distance": amp * 3}).outputs[0], b.inputs["Normal"])
    return st.box("sea", (size, size, .02), (0, size / 2 + y0, -.22), m, 0)


def _floe(ctx, x, y, w, seed, snow, mat, bob=True):
    k, r = 22, random.Random(seed)
    rim = [(w * (1 + .30 * noise.noise(Vector((math.cos(TAU * i / k) * 1.4, math.sin(TAU * i / k) * 1.4, seed * 3.1)))) * math.cos(TAU * i / k), .70 * w * (1 + .30 * noise.noise(Vector((math.sin(TAU * i / k) * 1.4, seed * 2.3, math.cos(TAU * i / k) * 1.4)))) * math.sin(TAU * i / k)) for i in range(k)]
    e = st.empty("floe", (x, y, 0))
    v = [(px * .96, py * .96, .10 + .03 * r.random()) for px, py in rim] + [(px, py, .02) for px, py in rim] + [(px * .97, py * .97, -.30) for px, py in rim]
    st.mesh_obj("edge", v, [(q * k + i, q * k + (i + 1) % k, (q + 1) * k + (i + 1) % k, (q + 1) * k + i) for q in range(2) for i in range(k)], mat, False, e)
    st.mesh_obj("top", [(px * .965, py * .965, .105 + .03 * math.sin(i * 1.7)) for i, (px, py) in enumerate(rim)] + [(0, 0, .16)], [(i, (i + 1) % k, k) for i in range(k)], snow, True, e)
    if bob:
        dr.swing(e, ctx, .018, .9, seed, 0, 8)
        dr.swing(e, ctx, .015, .7, seed * 2, 1, 8)
    return e


def ice_ship(ctx):
    """A red research ship among the ice floes off Antarctica, lowering a yellow microphone over the side."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2005)
    sky._daysky((.060, .170, .380), (.86, .74, .64), .80, .6)
    _sea(ctx)
    snow = ice._snow()
    im, *_ = ice._ice("floeice", .05, (.030, .20, .30), (.45, .70, .80), .8)
    _floe(ctx, -.9, -2.6, 2.9, 3, snow, im, False)
    for i, (x, y, w) in enumerate(((4.4, .3, 1.5), (-4.8, 2.6, 1.7), (.9, 3.4, .75), (5.4, 5.0, 1.6), (-3.6, 7.6, 1.8), (-7.4, 11, 2.6), (7.6, 14, 2.6), (.2, 17, 2.0), (-2.4, 21, 3.0), (5.0, 24, 3.4), (-9.5, 24, 3.6), (2.8, .9, .5), (-2.2, 4.4, .55))):
        _floe(ctx, x, y, w, i + 5, snow, im)
    ice._cliff("shelf", -48, 48, 5.6, 46, im, 11, 260, 50)
    red, white, dark = st.surface("shipred", (.30, .022, .012), (.56, .060, .034), (.3, .5), 1.4, .25, 10), st.surface("shipwhite", (.52, .52, .50), (.76, .76, .73), (.35, .55), 1.4, .2, 10), st.surface("shipglass", (.010, .016, .024), (.030, .044, .060), (.05, .1), 2, 0)
    steel, yel = st.surface("shipsteel", (.10, .11, .12), (.28, .29, .30), (.4, .6), 3, .3, metallic=.5), st.surface("craneyellow", (.46, .24, .015), (.78, .46, .05), (.3, .5), 2, .2)
    s = st.empty("ship", (2.0, 11.0, 0))
    s.rotation_euler = (0, 0, -.42)
    dr.swing(s, ctx, .020, .9, 0, 0)
    dr.swing(s, ctx, .012, .7, 1, 1)
    # hull: bow toward -X
    L, k, rows = 9.6, 60, 9
    v = []
    for j in range(rows + 1):
        h = j / rows
        for sd in (-1, 1):
            for i in range(k + 1):
                u = i / k
                w = 1.22 * min(1, (math.sin(math.pi * min(1, (u + .02) / .46) / 2)) ** .75) * (1 - .16 * max(0, u - .8) / .2)
                flare = (.62 + .38 * h ** .7) if u < .3 else (.86 + .14 * h ** .5)
                rake = -.95 * h * max(0, 1 - u / .22)
                v.append((-L * .5 + L * u + rake, sd * w * flare, -.6 + 2.35 * h + .50 * h * max(0, 1 - u / .35) ** 1.5))
    f, wd = [], k + 1
    for j in range(rows):
        for q in range(2):
            a0, a1 = (2 * j + q) * wd, (2 * j + 2 + q) * wd
            f += [(a0 + i, a0 + i + 1, a1 + i + 1, a1 + i) for i in range(k)]
        f.append(((2 * j) * wd + k, (2 * j + 1) * wd + k, (2 * j + 3) * wd + k, (2 * j + 2) * wd + k))
    st.mesh_obj("hull", v, f, red, True, s)
    top = 2 * rows * wd
    st.mesh_obj("deck", [(*v[top + i][:2], v[top + i][2] - .22) for i in range(wd)] + [(*v[top + wd + i][:2], v[top + wd + i][2] - .22) for i in range(wd)], [(i, i + 1, wd + i + 1, wd + i) for i in range(k)], st.surface("shipdeck", (.050, .085, .065), (.110, .165, .130), (.7, .9), 3, .2), False, s)
    for q in range(2):
        st.tube("rail", [(v[top + q * wd + i][0], v[top + q * wd + i][1] * .99, v[top + q * wd + i][2] + .02) for i in range(0, wd, 3)], .035, white, s)
        st.tube("stripe", [(v[(2 * (rows - 2) + q) * wd + i][0], v[(2 * (rows - 2) + q) * wd + i][1] * 1.005, v[(2 * (rows - 2) + q) * wd + i][2]) for i in range(0, wd, 3)], .040, white, s)
    for i, (x, w, d, z, h) in enumerate(((-.7, 2.7, 2.0, 2.20, 1.1), (-.8, 2.3, 1.85, 3.15, .9), (-1.0, 1.9, 2.15, 3.98, .85))):
        st.box("house", (w, d, h), (x, 0, z), white, .06, parent=s)
        for q in range(int(w / .34)):
            px = x - w / 2 + .22 + q * .34
            for sd in (-1, 1):
                st.box("window", (.22, .03, .30 if i == 2 else .22), (px, sd * (d / 2 + .005), z + .08), dark if r.random() < .55 else st.glow("cabin", (1, .74, .40), 1.6), .01, parent=s)
        for q in range(5):
            st.box("window", (.03, .28, .32), (x - w / 2 - .005, -.72 + q * .36, z + .08), dark, .01, parent=s)
    st.box("bridgeroof", (2.15, 2.35, .08), (-1.0, 0, 4.45), red, .02, parent=s)
    st.lathe("funnel", [(0, 0), (.36, 0), (.32, 1.0), (.27, 1.0), (.27, .9), (0, .9)], red, 30, s).location = (.55, 0, 3.55)
    st.tube("mast", [(-1.2, 0, 4.5), (-1.2, 0, 5.4), (-1.2, 0, 6.3)], .05, white, s)
    for z, w in ((5.2, .6), (5.8, .4)):
        st.tube("yard", [(-1.2, -w, z), (-1.2, 0, z), (-1.2, w, z)], .025, white, s)
    rad = st.box("radar", (.08, 1.1, .12), (-1.2, 0, 5.05), white, .02, parent=s)
    st.key(rad, "rotation_euler", 0, 0, 2)
    st.key(rad, "rotation_euler", F, 1.9 * F / fps, 2)
    dr.ball("dome", .26, white, (-.45, .45, 4.72), s, 1, 24)
    for y in (-.75, .75):                                  # the A-frame at the stern
        st.tube("aframe", [(3.6, y, 1.5), (3.95, y * .95, 2.8), (4.5, y * .8, 3.9)], .085, yel, s)
    st.tube("across", [(4.5, -.62, 3.9), (4.5, 0, 3.95), (4.5, .62, 3.9)], .085, yel, s)
    boom = st.tube("boom", [(1.5, -.4, 1.7), (1.5, -1.0, 3.5), (1.35, -2.5, 4.1)], .10, yel, s)
    st.lathe("cranebase", [(0, 0), (.26, 0), (.24, .5), (0, .5)], yel, 24, s).location = (1.5, -.4, 1.45)
    # the hydrophone on its wire, going down
    w = st.empty("load", (1.35, -2.5, 4.05), s)
    unit = st.empty("unit", (0, 0, 0), w)
    st.lathe("case", [(0, 0), (.16, .0), (.19, .05), (.19, .85), (.15, .92), (.05, .95), (.05, 1.05), (0, 1.05)], yel, 30, unit)
    dr.ball("float", .24, st.surface("floatorange", (.52, .10, .012), (.86, .24, .035), (.3, .5), 3, .2), (0, 0, 1.38), unit, .95, 24)
    wire = st.tube("wire", [(0, 0, 0), (0, 0, -.5), (0, 0, -1)], .016, steel, w)
    for f in range(0, F + 2, 2):
        d = 2.6 + 1.1 * st.smooth(f / max(1, F))
        unit.location, wire.scale = (0, 0, -d - 1.0), (1, 1, max(.1, d - .55))
        unit.keyframe_insert("location", frame=f)
        wire.keyframe_insert("scale", frame=f)
    dr.swing(w, ctx, .035, 1.5, 0, 1)
    M = sun._folk()
    for i, (x, y, a) in enumerate(((2.2, -.85, 0), (.95, -.95, .2), (2.9, -.7, -.3))):
        g = ice._parka(ctx, (0, 0, 0), a, .58, ((.9, .7), (1.1, .5)), ((.80, .36, .02), (.42, .035, .020), (.80, .36, .02))[i])
        g = g[0] if isinstance(g, tuple) else g
        g.parent, g.location = s, (x, y, 1.60)
    pen, belly = st.surface("penguin", (.008, .009, .012), (.026, .028, .034), (.5, .7), 5, .3), st.surface("penguinbelly", (.62, .61, .56), (.84, .83, .78), (.6, .8), 5, .2)
    for i, (x, y, a) in enumerate(((4.1, .2, -.6), (4.7, .5, -.2), (4.45, -.15, .4), (-4.6, 2.5, .8), (-4.1, 2.8, .5))):
        p = st.empty("penguin", (x, y, .13))
        p.scale, p.rotation_euler = (.9, .9, .9), (0, 0, a)
        st.lathe("body", [(0, 0), (.12, .02), (.16, .20), (.13, .42), (.075, .52), (.085, .60), (.06, .68), (0, .71)], pen, 26, p)
        q = st.lathe("belly", [(0, .04), (.10, .06), (.135, .20), (.11, .38), (0, .46)], belly, 24, p)
        q.location, q.scale = (0, -.045, 0), (1, .9, 1)
        b = st.lathe("beak", [(0, .11), (.018, .02), (.024, 0), (0, 0)], yel, 12, p)
        b.location, b.rotation_euler = (0, -.07, .61), (math.pi / 2, 0, 0)
        for sd in (-1, 1):
            o = st.box("wing", (.03, .10, .30), (sd * .16, 0, .30), pen, .015, (0, -sd * .30, 0), p)
            dr.swing(o, ctx, .22, 3.0, i, 1, base=-sd * .30)
        dr.swing(p, ctx, .06, 2.2, i, 1)
    st.motes(120, ((-5, 5), (-4, 9), (0, 6)), .011, st.surface("flake", (.75, .80, .88), (.92, .95, 1), (.6, .8), 4, 0), F, (.22, 0, -.16), 3)
    st.light("SUN", (-6, -3, 4.2), (0, 6, 1), 3.4, (1, .82, .62), .02)
    st.light("AREA", (4.8, -4.8, 4.8), (.6, .2, .8), 200, (.64, .82, 1), 3).visible_glossy = False
    st.camera((-.5, -8.4, 2.0), (.16, 2, 2.70), ctx.move, ctx.amount, F, 30, (2.0, 9, 2.2), 7)
    st.grade((.62, .68, .74), 26, 120, .30, .5, 1.0, .05)


def iceberg(ctx):
    """show=calve: a tower of ice as tall as a cathedral splits from the glacier and slides into the sea. show=below: under the water, bright cracks race through the berg and the sound rolls out."""
    below, F, fps, r = ctx.p.get("show", "calve") == "below", ctx.frames, ctx.fps, random.Random(53)
    if below:
        _deep(ctx, (.060, .300, .400), (.004, .026, .050), 12)
        im, n, b, a = ice._ice("berg", .10, (.015, .16, .26), (.42, .74, .84), .7)
        crack = n.add("ShaderNodeTexVoronoi", {"Vector": n.add("ShaderNodeVectorMath", {0: n.add("ShaderNodeTexCoord").outputs["Object"], 1: n.add("ShaderNodeVectorMath", {0: n.add("ShaderNodeTexNoise", {"Scale": 1.1, "Detail": 5}).outputs[1], 3: 1.7}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0], "Scale": .62}, feature="DISTANCE_TO_EDGE").outputs[0]
        grow = n.add("ShaderNodeValue")
        g = (grow.node if hasattr(grow, "node") else grow).outputs[0]
        for f in range(0, F + 2, 2):                       # each jolt opens the cracks further
            t = f / fps
            g.default_value = .001 + .0045 * st.smooth(t / (F / fps) * 1.15) + .003 * max(0, math.sin(t * 5.2)) ** 6
            g.keyframe_insert("default_value", frame=f)
        some = n.add("ShaderNodeMapRange", {"Value": n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": .55, "Detail": 3}).outputs[0], "From Min": .44, "From Max": .58}).outputs[0]
        lit = n.math("MULTIPLY", some, n.math("LESS_THAN", crack, g))
        soft = n.math("MULTIPLY", some, n.math("POWER", n.math("MAXIMUM", n.math("SUBTRACT", 1.0, n.math("DIVIDE", crack, n.math("MULTIPLY", g, 7.0))), 0.0), 3.0))
        n.link(n.add("ShaderNodeMix", {0: n.math("MINIMUM", n.math("ADD", lit, soft), 1.0), 6: b.inputs["Emission Color"].links[0].from_socket, 7: (.55, .95, 1, 1)}, data_type="RGBA").outputs[2], b.inputs["Emission Color"])
        n.link(n.math("ADD", .06, n.math("ADD", n.math("MULTIPLY", lit, 2.4), n.math("MULTIPLY", soft, .30))), b.inputs["Emission Strength"])
        v, k, rows = [], 110, 90
        for j in range(rows + 1):                          # the keel of the berg hanging down into the picture
            w = j / rows
            for i in range(k):
                q = TAU * i / k
                R = 5.4 * (1 - w ** 2.4) ** .62 + .02
                R *= 1 + .26 * noise.noise(Vector((math.cos(q) * 1.6, math.sin(q) * 1.6, w * 2.6))) + .10 * noise.noise(Vector((math.cos(q) * 5, math.sin(q) * 5, w * 9)))
                v.append((1.6 + R * math.cos(q), 11.5 + .8 * R * math.sin(q), 11.0 - 8.2 * w + .3 * math.sin(q * 3)))
        o = st.mesh_obj("berg", v, [(j * k + i, (j + 1) * k + i, (j + 1) * k + (i + 1) % k, j * k + (i + 1) % k) for j in range(rows) for i in range(k)], im)
        for f in range(0, F + 2, 2):
            t = f / fps
            jolt = .05 * max(0, math.sin(t * 5.2)) ** 6
            o.location = (jolt * math.sin(f * 2.3), jolt * math.cos(f * 1.7), 0)
            o.keyframe_insert("location", frame=f)
        chip, *_ = ice._ice("chip", .10, (.03, .22, .32), (.50, .80, .88), 1.6)
        for i in range(46):                                # pieces breaking off, drifting up as ice does
            q = r.uniform(.05, .34) * (1.5 if i % 9 == 0 else 1)
            c = st.rock("chip", (q, q * .8, q * .7), chip, i % 9, 3, .5)
            x, y, z0, sp, w = r.uniform(-3.6, 5.2), r.uniform(5, 10), r.uniform(.6, 5.4), r.uniform(.12, .42), r.uniform(-.8, .8)
            for f in range(0, F + 4, 4):
                t = f / fps
                c.location, c.rotation_euler = (x + .1 * math.sin(t + i), y, z0 + sp * t), (w * t + i, w * .7 * t, i)
                c.keyframe_insert("location", frame=f)
                c.keyframe_insert("rotation_euler", frame=f)
        bub = st.surface("bubble", (.45, .70, .78), (.75, .92, .96), (.02, .06), 4, 0)
        for i in range(120):
            x, y, sp, ph, q = r.uniform(-3.4, 5.4), r.uniform(4, 10), r.uniform(.7, 1.6), r.random() * 6, r.uniform(.012, .045)
            o = dr.ball("bubble", q, bub, (0, 0, 0), None, 1, 10)
            for f in range(0, F + 3, 3):
                t = f / fps
                o.location = (x + .08 * math.sin(t * 5 + i), y, (ph + sp * t) % 6.0)
                o.keyframe_insert("location", frame=f)
        _rings(ctx, (1.5, 7.6, 4.0), (.45, .95, 1), 6, 2.2, 8.5, 2.6)
        st.light("SUN", (-2, 4, 12), (0, 6, 0), 2.0, (.60, .92, 1), .2)
        st.light("AREA", (-3.8, -5, 4.8), (.6, 1, 1), 380, (.78, .94, 1), 3).visible_glossy = False
        st.light("AREA", (4.4, 2.0, 2.0), (1.6, 11, 5.5), 900, (.36, .78, 1), 4).visible_glossy = False
        st.camera((-.5, -8.4, 1.9), (.18, 2, 2.95), ctx.move, ctx.amount, F, 29, (1.2, 7, 3.6), 7)
        return
    sky._daysky((.050, .160, .400), (.84, .76, .68), .80, .55)
    _sea(ctx, amp=.12)
    snow = ice._snow()
    im, *_ = ice._ice("wall", .06, (.020, .17, .28), (.50, .75, .84), .55)
    fl, *_ = ice._ice("floeice", .05, (.030, .20, .30), (.45, .70, .80), .8)
    _floe(ctx, -.9, -2.6, 2.9, 3, snow, fl, False)
    ice._cliff("glacier", -34, 34, 8.6, 19, im, 21, 330, 120, .10, 1.3)
    when = F / fps * .16
    # the falling tower, in three slabs that lean out one after another
    for q, (x, w, h, lag) in enumerate(((1.0, 2.7, 8.3, 0), (3.6, 2.4, 7.8, .35), (-1.3, 1.9, 7.4, .6))):
        v, nx, nz = [], 44, 64
        for j in range(nz + 1):
            for i in range(nx * 2):
                a = TAU * i / (nx * 2)
                sx, sy = math.copysign(abs(math.cos(a)) ** .45, math.cos(a)), math.copysign(abs(math.sin(a)) ** .45, math.sin(a))
                z = h * j / nz
                g = 1 + .22 * noise.noise(Vector((sx * 2 + q * 7, sy * 2, z * .35))) + .10 * noise.noise(Vector((sx * 6, sy * 6 + q, z * 1.4)))
                v.append((w / 2 * sx * g, .95 * sy * g, z + (.8 * noise.noise(Vector((sx * 2, sy * 2, q * 5))) if j > nz - 4 else 0)))
        o = st.mesh_obj("slab", v, [(j * nx * 2 + i, j * nx * 2 + (i + 1) % (nx * 2), (j + 1) * nx * 2 + (i + 1) % (nx * 2), (j + 1) * nx * 2 + i) for j in range(nz) for i in range(nx * 2)] + [tuple(nz * nx * 2 + i for i in range(nx * 2))], im)
        for f in range(0, F + 2, 2):
            t = max(0, f / fps - when - lag)
            u = min(1.15, .04 * t + .085 * t * t)
            o.location = (x + .15 * u, 16.2 - 2.4 * u, -.5 - 6.6 * u ** 1.3)
            o.rotation_euler = (.62 * u, (.16, -.22, .28)[q] * u, 0)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    white = st.surface("splash", (.72, .82, .87), (.93, .97, .99), (.4, .6), 6, .2)
    for i in range(420):                                   # the splash: water thrown up along the foot of the ice
        x, lag, q = 1.3 + r.gauss(0, 1.9), r.uniform(.5, 3.4), .03 + .13 * r.random() ** 2.2
        vx, vy, vz = (x - 1.3) * .32 + r.uniform(-.5, .5), -r.uniform(.2, 2.6), r.uniform(1.6, 5.2) * math.exp(-((x - 1.3) / 3.2) ** 2)
        o = dr.ball("drop", q, white, (0, 0, 0), None, 1.3, 8)
        for f in range(0, F + 2, 2):
            t = f / fps - when - lag
            z = .1 + vz * t - 2.6 * t * t
            k = 1 if t > 0 and z > -.2 else .001
            o.location, o.scale = (x + vx * max(0, t), 14.2 + vy * max(0, t), z if t > 0 else -2), (k, k, k)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    J = [(r.uniform(-1, 1), r.random(), r.uniform(.6, 1.4), r.uniform(.8, 1.8)) for _ in range(40)]

    def spray(i, t):
        x, u0, w, up = J[i]
        t = max(0, t - when - .7 - 1.6 * u0)
        u = min(1, t / 3)
        return (1.3 + x * 3.2 * (1 + .6 * u), 13.6 - 1.4 * u * w, .1 + up * 2.0 * u * (1 - .4 * u), (.6 + 2.0 * u) * w, (1 - u) ** .8 * min(1, t * 4))
    sun._gas(ctx, 40, spray, 1.0, ((.90, .96, 1), (.78, .90, 1)), .85, 5)
    chip, *_ = ice._ice("chip", .06, (.03, .22, .32), (.55, .80, .88), 1.6)
    for i in range(80):                                    # blocks tumbling down the face
        q = r.uniform(.05, .32)
        c = st.rock("chip", (q, q * .8, q * .8), chip, i % 9, 3, .5)
        x, z0, d, vy, w = r.uniform(-2.8, 5.2), r.uniform(4, 8.6), r.uniform(0, F / fps * .7), -r.uniform(.4, 1.6), r.uniform(-4, 4)
        for f in range(0, F + 2, 2):
            t = max(0, f / fps - when * .5 - d)
            z = z0 - 3.4 * t * t
            c.location, c.rotation_euler = (x, 15.6 + vy * t, max(-.8, z)), (w * t, w * .6 * t, i)
            k = 1 if t > 0 else .001
            c.scale = (k, k, k)
            for p in ("location", "rotation_euler", "scale"):
                c.keyframe_insert(p, frame=f)
    foam = st.surface("foam", (.70, .80, .85), (.90, .95, .97), (.7, .9), 6, .5)
    for w0, amp in ((0, .55), (1.2, .38), (2.3, .28)):     # rings of swell running out toward us
        v, nx = [], 120
        prof = [(-.9, 0), (-.5, .35), (-.15, .9), (.10, 1), (.3, .7), (.6, .2), (.9, 0)]
        for i in range(nx + 1):
            x = -11 + 24 * i / nx
            for a, h in prof:
                v.append((x, a + .10 * (x - 1.4) ** 2 * .28 + .12 * math.sin(x * 2.3 + w0), amp * h * (1 + .3 * math.sin(x * 1.3 + w0)) - .24))
        k = len(prof)
        o = st.mesh_obj("swell", v, [(i * k + q, i * k + q + 1, (i + 1) * k + q + 1, (i + 1) * k + q) for i in range(nx) for q in range(k - 1)], bpy.data.materials["polarsea"])
        for f in range(0, F + 2, 2):
            t = max(0, f / fps - when - .7 - w0)
            o.location, o.scale = (0, 14.2 - 2.3 * t, 0), (1, 1, st.smooth(t / .8) + .001)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    for i, (x, y, w) in enumerate(((4.6, .6, 1.5), (-5.0, 3.2, 1.6), (1.6, 3.4, .8), (5.8, 6.0, 1.5), (-3.8, 8.0, 1.5), (2.8, 9.0, .9), (-7.5, 11, 2.0), (8.4, 11.5, 2.0), (2.9, 1.0, .45), (-2.4, 5.0, .6))):
        e = _floe(ctx, x, y, w, i + 5, snow, fl)
        for f in range(0, F + 3, 3):
            t = max(0, f / fps - when - .7 - (14 - y) / 2.3)
            e.location = (x, y, .26 * math.exp(-t * .5) * math.sin(t * 3) if t > 0 else 0)
            e.keyframe_insert("location", frame=f)
    bird = st.surface("gull", (.55, .56, .57), (.80, .81, .82), (.7, .9))
    for i in range(9):
        e = st.empty("gull", (r.uniform(-4, 5), r.uniform(9, 13), r.uniform(4.5, 7.6)))
        p, d = e.location.copy(), r.uniform(.6, 1.2) * r.choice((-1, 1))
        for f in range(0, F + 4, 4):
            e.location = p + Vector((d * f / fps, -.25 * f / fps, .1 * math.sin(f / fps + i)))
            e.keyframe_insert("location", frame=f)
        for sd in (-1, 1):
            o = st.mesh_obj("wing", [(0, -.05, 0), (sd * .20, -.08, .05), (sd * .42, .02, .02), (sd * .20, .05, .05), (0, .06, 0)], [(0, 1, 2, 3, 4)], bird, False, e)
            dr.swing(o, ctx, .5, 8, i, 1, 2)
    st.motes(130, ((-5, 5), (-4, 11), (0, 7)), .012, st.surface("flake", (.75, .80, .88), (.92, .95, 1), (.6, .8), 4, 0), F, (.18, -.1, -.22), 3)
    st.light("SUN", (-6, -3, 5.0), (0, 8, 2), 3.4, (1, .84, .66), .02)
    st.light("AREA", (4.8, -4.8, 4.8), (.6, .2, .8), 200, (.64, .82, 1), 3).visible_glossy = False
    st.camera((-.5, -8.4, 2.0), (.18, 2, 2.95), ctx.move, ctx.amount, F, 29, (1.4, 12, 3.6), 8)
    st.grade((.62, .70, .78), 24, 120, .30, .5, 1.0, .05)


ALL = (hydrophone, listening_room, deep_monster, blue_whale, ice_ship, iceberg)
SEA = ((.72, .92, 1), (.36, .78, 1), .9)
LAB = ((.80, .88, 1), (1, .56, .52), .9)
POLAR = ((1, .86, .68), (.64, .82, 1), .9)
SETS = {
    "hydrophone": dict(hero=(1.5, 1.7, 2.2), at=(-1.10, -2.5, None), scale=.80, yaw=28, look=(1.5, 1.6, 2.4), outfit="none", act="lean_in", cam=((-.5, -8.2, 2.0), (.15, 2, 2.55), 30), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=SEA),
    "listening_room": dict(hero=(1.35, 2.2, 1.9), at=(-1.05, -1.8, 0), scale=.80, yaw=32, look=(1.2, 2.0, 2.0), outfit="none", act="lean_in", cam=((-.4, -7.0, 2.4), (.22, 1, 2.40), 31), calm=.35, front=dict(at=(-.8, -2.5, 0), yaw=0), light=LAB),
    "deep_monster": dict(hero=(1.7, 6, 3.6), at=(-1.10, -2.6, None), scale=.80, yaw=26, look=(1.4, 5, 3.8), outfit="none", act="brace", cam=((-.5, -8.4, 1.95), (.18, 2, 2.95), 29), calm=.30, front=dict(at=(-.85, -3.2, None), yaw=0), light=SEA),
    "blue_whale": dict(hero=(0, 9, 4.6), at=(-1.10, -2.6, None), scale=.80, yaw=24, look=(.4, 8, 5.0), outfit="none", act="amazed", cam=((-.5, -8.4, 1.9), (.18, 2, 3.0), 29), calm=.35, front=dict(at=(-.85, -3.2, None), yaw=0), light=SEA),
    "ice_ship": dict(hero=(1.8, 9, 2.0), at=(-1.10, -2.6, .15), scale=.80, yaw=26, look=(1.4, 6, 2.4), outfit="none", act="point", cam=((-.5, -8.4, 2.0), (.16, 2, 2.70), 30), calm=.35, front=dict(at=(-.85, -3.0, .15), yaw=0), light=POLAR),
    "iceberg": dict(hero=(1.4, 12, 3.6), at=(-1.10, -2.6, .15), scale=.80, yaw=26, look=(1.4, 8, 4.0), outfit="none", act="amazed", cam=((-.5, -8.4, 2.0), (.18, 2, 2.95), 29), calm=.30, front=dict(at=(-.85, -3.0, .15), yaw=0), light=POLAR),
}
