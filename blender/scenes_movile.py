"""Movile Cave: a world sealed under a Romanian field for millions of years. The drill that broke in, the rope down, the lake with living film on it, the pale eyeless animals, the centipede called the king of the cave, the germs that eat gas, and the lock."""
import math
import random

import bpy
from mathutils import Matrix, Vector

import dressing as dr
import scenes_falls as fa
import scenes_flame as fl
import scenes_ghost as gs
import scenes_pigeon as pg
import scenes_sky as sky
import scenes_sun as sun
import studio as st

TAU = math.tau
_get, _bump = fa._get, fa._bump


def _limestone(name="cavestone", wet=.18):
    return fl._shale(name, (.070, .048, .028), (.380, .285, .185), 0, 2.6, wet)


def _cavern(rings, c, rock, seed=4, rough=.18, step=.40, low=-.4, squash=.9):
    """A cave as one bent tube round (cx, cz): rings are (radius, y)."""
    A, M, v = 110, [], []
    for (R0, y0), (R1, y1) in zip(rings, rings[1:]):
        M += [(R0 + (R1 - R0) * q / 14, y0 + (y1 - y0) * q / 14) for q in range(14)]
    M.append(rings[-1])
    for R, y in M:
        for i in range(A):
            a = TAU * i / A
            q = R * (1 + rough * st.fbm(math.cos(a) * 1.9 + y * .12, math.sin(a) * 1.9 + y * .30, 1, 6, seed) + .05 * st.fbm(math.cos(a) * 9, y * 1.4 + math.sin(a) * 9, 1, 4, seed + 1))
            z = c[1] + q * squash * math.sin(a)
            z = fa._step(z, step, .8) * .45 + z * .55
            v.append((c[0] + q * math.cos(a), y, max(z, low)))
    return st.mesh_obj("cavern", v, [(j * A + i, j * A + (i + 1) % A, (j + 1) * A + (i + 1) % A, (j + 1) * A + i) for j in range(len(M) - 1) for i in range(A)], rock, True)


def _caver(loc, yaw, seed=0, arms=((.7, 1.0), (.7, 1.0)), lamp=True):
    """A person in a red caving suit with a lit helmet."""
    M = sun._folk()
    suit = _get("cavesuit%d" % (seed % 2), *((((.24, .030, .016), (.52, .085, .045))) if seed % 2 == 0 else (((.030, .080, .190), (.080, .190, .380)))), (.5, .75), 4, .4, 18)
    g, hh = sun._man(loc, yaw, suit, suit, M["skin"], M["hat"], 1.06, arms)
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    dr.ball("helmet", .168, _get("helmetyellow", (.42, .28, .020), (.74, .54, .060), (.2, .4), 3, .1), (0, .01, 1.82), g, .86, 28)
    if lamp:
        dr.ball("lampbulb", .040, st.glow("headlamp", (1, .93, .78), 14), (0, -.160, 1.86), g, 1, 14)
    return g, hh


def mov_field(ctx):
    """1986: a bare field near the Black Sea at sunset. A drill tower has punched through the ground, and below, in the cut-open earth, a dark cave with a glimmering pool lies waiting."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1986)
    sky._daysky((.070, .130, .300), (1.0, .58, .32), .85, .5)
    grass = _get("steppe", (.105, .080, .030), (.330, .265, .110), (.85, .98), 1.6, .9, 18)
    X, CUT = 1.45, 1.2
    flat = lambda x, y: 2.55 + .10 * st.fbm(x, y, 2.4, 5, 3) + .5 * st.smooth((y - 16) / 12)
    # the ground is cut open in front of the tower: a wall of earth layers, with the cave in it
    front = lambda x, y: (.10 * st.fbm(x, y, 1.6, 6, 5)) * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("cutfloor", 40, 300, lambda x, y: front(x, y) if y < CUT + .3 else -.4, _get("darksoil", (.040, .025, .014), (.150, .100, .058), (.85, .98), 1.2, .8, 16), (0, -10))
    st.terrain("steppe", 60, 260, lambda x, y: flat(x, y) if y > CUT - .02 else flat(x, CUT), grass, (0, 30 + CUT))
    m, n, b = st.material("earthcut")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.3, "Detail": 10, "Roughness": .66}).outputs[0]
    zz = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    k = n.math("ADD", zz, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), .9))
    g_ = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 14, "Detail": 6}).outputs[0]
    lay = n.add("ShaderNodeMapRange", {"Value": k, "From Min": -.2, "From Max": 2.7}).outputs[0]
    col = n.ramp(lay, [(0, (.235, .175, .115)), (.40, (.330, .255, .170)), (.52, (.265, .125, .055)), (.80, (.190, .082, .038)), (.90, (.055, .034, .020)), (1, (.040, .026, .014))])
    n.link(n.add("ShaderNodeMix", {0: .55, 6: col, 7: n.ramp(g_, [(.3, (.25, .25, .25)), (.7, (.85, .85, .85))])}, data_type="RGBA", blend_type="MULTIPLY").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .9
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", a, n.math("MULTIPLY", g_, .3)), "Strength": 1, "Distance": .12}).outputs[0], b.inputs["Normal"])
    hx, hz = X + .05, .92                                     # the cave's mouth in the cut
    inside = lambda x, z: ((x - hx) / 1.75) ** 2 + ((z - hz) / .74) ** 2 + .35 * st.fbm(x, z, .9, 4, 8)
    N, K, v, fc = 260, 70, [], []
    for j in range(K + 1):
        for i in range(N + 1):
            x = -8 + 18 * i / N
            z = -.4 + (flat(x, CUT) + .4) * j / K
            v.append((x, CUT + .16 * st.fbm(x, z, .9, 5, 6) - .02, z))
    for j in range(K):
        for i in range(N):
            x, z = v[j * (N + 1) + i][0] + .035, v[j * (N + 1) + i][2] + .02
            if inside(x, z) > 1:
                fc.append((j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i))
    st.mesh_obj("cut", v, fc, m, True)
    rock = _limestone()
    A, q_, v = 70, 16, []
    for j in range(q_ + 1):
        u = j / q_
        for i in range(A):
            t = TAU * i / A
            w = 1.10 * math.sqrt(max(.0, 1 - u ** 3)) * (1 + .14 * st.fbm(math.cos(t) * 2, math.sin(t) * 2 + u * 3, 1, 5, 5)) + .02
            v.append((hx + 1.80 * w * math.cos(t), CUT - .02 + 3.2 * u, max(.12, hz + .80 * w * math.sin(t))))
    st.mesh_obj("pocket", v, [(j * A + i, (j + 1) * A + i, (j + 1) * A + (i + 1) % A, j * A + (i + 1) % A) for j in range(q_) for i in range(A)], rock, True)
    fa._river(ctx, "pocketlake", 3.3, (hx, CUT + 1.6), .20, (.02, .02), (), (.010, .070, .070), True)
    q = st.light("POINT", (hx - .3, CUT + 1.1, .85), (0, 0, 0), 26, (.35, .95, .88), .2)
    q.visible_camera = q.visible_glossy = False
    # drill tower on top, the hole, the beam of light
    steel, red = _get("rigsteel", (.090, .095, .100), (.250, .255, .260), (.35, .6), 3, .5, metallic=.6), _get("rigred", (.200, .030, .018), (.460, .085, .050), (.4, .65), 3, .5)
    TX, TY, TZ = X + .2, CUT + .95, flat(X + .2, CUT + .95)
    H = 3.7
    for sx in (-1, 1):
        for sy in (-1, 1):
            st.tube("rigleg", [(TX + sx * .55, TY + sy * .45, TZ - .05), (TX + sx * .36, TY + sy * .29, TZ + H * .5), (TX + sx * .16, TY + sy * .13, TZ + H)], .042, red)
    for i in range(6):
        z0, z1 = H * i / 6, H * (i + 1) / 6
        w0, w1 = .55 - .39 * i / 6, .55 - .39 * (i + 1) / 6
        for s in (-1, 1):
            st.tube("rigbrace", [(TX - w0, TY + s * w0 * .82, TZ + z0), (TX, TY + s * (w0 + w1) / 2 * .82, TZ + (z0 + z1) / 2), (TX + w1, TY + s * w1 * .82, TZ + z1)], .020, red)
            st.tube("rigbrace", [(TX + s * w0, TY - w0 * .82, TZ + z0), (TX + s * (w0 + w1) / 2, TY, TZ + (z0 + z1) / 2), (TX + s * w1, TY + w1 * .82, TZ + z1)], .020, red)
            st.tube("rigbrace", [(TX - w1, TY + s * w1 * .82, TZ + z1), (TX, TY + s * w1 * .82, TZ + z1), (TX + w1, TY + s * w1 * .82, TZ + z1)], .022, red)
    st.box("rigcrown", (.44, .40, .12), (TX, TY, TZ + H + .05), steel, .02)
    D = st.empty("drill", (TX, TY, 0))
    st.tube("drillpipe", [(0, 0, 1.30), (0, 0, 3.6), (0, 0, TZ + H)], .052, steel, D)
    st.lathe("collar", [(0, -.10), (.13, -.10), (.13, .10), (0, .10)], steel, 24, D).location = (0, 0, TZ + .62)
    for i in range(3):
        st.box("fin", (.34, .05, .10), (0, 0, TZ + .62), steel, .01, (0, 0, i * 1.05), D)
    for f in range(0, F + 2, 2):
        D.rotation_euler = (0, 0, f / fps * 2.4)
        D.keyframe_insert("rotation_euler", frame=f)
    st.box("hutbox", (1.7, 1.2, 1.2), (4.8, 4.0, flat(4.8, 4.0) + .6), steel, .06, (0, 0, .2))
    M = sun._folk()
    for i, (x, y, yaw, arms) in enumerate(((X - 1.15, CUT + .75, 2.2, ((1.3, .7), (.3, .5))), (X + 1.35, CUT + .85, -2.1, ((.4, .7), (.9, 1.2))))):
        g, hh = sun._man((x, y, flat(x, y)), yaw, _get("overall%d" % i, *((((.05, .07, .11), (.13, .17, .24)) if i else ((.12, .075, .030), (.29, .19, .085)))), (.8, .95), 4, .4, 20), _get("suitgrey", (.036, .038, .044), (.105, .110, .125), (.8, .95), 4, .4, 26), M["skin"], M["hat"], .92, arms)
        dr.swing(g, ctx, .05, .8, i, 2)
    tuf = [dr.tuft("drygrass%d" % i, grass, 50, .30, .15, i) for i in range(2)]
    for i in range(260):
        x, y = r.uniform(-9, 11), CUT + .1 + 13 * r.random() ** 1.6
        if math.hypot(x - TX, y - TY) > .9:
            dr.copy(tuf[i % 2], (x, y, flat(x, y) - .02), (0, 0, r.uniform(0, 6)), r.uniform(.5, 1.2))
    for i in range(26):
        x, s = r.uniform(-5, 7), r.uniform(.07, .26)
        y = r.uniform(.2, .95)
        if abs(x + 1.1) > .9 and abs(x - hx) > 1.0:
            o = st.rock("clod", (s, s, s * .7), m, i, 3, .3)
            o.location = (x, y, front(x, y) + s * .2)
    st.light("SUN", (-7, -4, 4), (1.4, 2, 2), 2.7, (1, .74, .48), .03)
    st.light("AREA", (-3.4, -4.8, 4.6), (.6, 1.4, 1.4), 190, (1, .82, .62), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (1.6, 1.4, 1.4), 190, (.55, .70, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.5), (.35, 1.7, 2.75), ctx.move, ctx.amount, F, 28, (1.5, 1.4, 2.4), 6)
    st.grade((.86, .56, .38), 14, 70, .26, .6, 1.0, .02)


def mov_shaft(ctx):
    """Down the narrow shaft: a caver in a red suit hangs on a rope, headlamp glowing, dropping into hot, wet darkness between yellow stone walls."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(30)
    st.world_color((.010, .008, .006), .4)
    rock = _limestone()
    _cavern(((8.5, -8), (5.6, -3), (3.9, 0), (3.1, 2.4), (3.0, 4.6), (2.2, 6.0), (.2, 6.8)), (1.0, 2.9), rock, 9, .20, .42, -.35, 1.05)
    h = lambda x, y: (.16 * st.fbm(x, y, 1.3, 6, 3) + .9 * st.smooth((abs(x - .9) - 2.3) / 1.6)) * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("shaftfloor", 22, 380, h, rock, (0, 0))
    for i in range(46):
        x, y, s = r.uniform(-3.5, 5), r.uniform(.4, 4.6), r.uniform(.08, .46)
        o = st.rock("fallen", (s, s * .85, s * .7), rock, i, 3, .35)
        o.location = (x, y, h(x, y) + s * .2)
    # daylight far above, through the shaft
    q = st.light("SPOT", (1.55, 2.6, 9.4), (1.5, 1.9, 0), 2100, (.72, .88, 1), .3)
    q.data.spot_size, q.data.spot_blend, q.visible_camera = .52, .7, False
    bm = bpy.data.materials.new("shaftbeam")
    bm.use_nodes = True
    n = st.Nodes(bm.node_tree)
    out = next(q for q in bm.node_tree.nodes if q.type == "OUTPUT_MATERIAL")
    fr = n.add("ShaderNodeLayerWeight", {"Blend": .35}).outputs["Facing"]
    ns = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 1.2, "Detail": 5}).outputs[0]
    k = n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", 1, fr), 2.2), n.math("MULTIPLY", ns, .26))
    n.link(n.add("ShaderNodeMixShader", {0: k, 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: n.add("ShaderNodeEmission", {"Color": (.62, .82, 1, 1), "Strength": .9}).outputs[0]}).outputs[0], out.inputs["Surface"])
    o = st.lathe("beam", [(1.35, 0), (.95, 4.6), (.62, 9.2)], bm, 48)
    o.location, o.visible_shadow = (1.52, 2.1, .05), False
    # the caver on the rope
    e = st.empty("rope", (1.50, 1.7, 9.6))
    st.tube("ropeline", [(0, 0, 0), (0, 0, -3), (0, 0, -9.4)], .018, _get("ropeblue", (.06, .16, .30), (.55, .60, .62), (.7, .9), 30, .4), e)
    g, hh = _caver((0, 0, 0), .55, 0, ((2.75, .25), (1.0, 1.5)))
    g.parent = e
    for f in range(0, F + 2, 2):
        t = f / fps
        g.location = (.03, .10, -6.95 - .85 * st.smooth(f / F) - .05 * abs(math.sin(t * 2.6)))
        g.rotation_euler = (.13 * math.sin(t * .9), .05, .55 + .5 * math.sin(t * .55))
        g.keyframe_insert("location", frame=f)
        g.keyframe_insert("rotation_euler", frame=f)
        e.rotation_euler = (.012 * math.sin(t * .8), .016 * math.sin(t * .6 + 1), 0)
        e.keyframe_insert("rotation_euler", frame=f)
    q = st.light("SPOT", (.9, .6, 3.6), (-.6, .3, .2), 480, (1, .88, .66), .12)
    q.data.spot_size, q.data.spot_blend, q.visible_camera, q.visible_glossy = 1.1, .8, False, False
    for x, y, z in ((-1.7, 2.2, 2.0), (3.9, 2.3, 3.4)):
        q = st.light("POINT", (x, y, z), (0, 0, 0), 95, (1, .72, .42), .4)
        q.visible_camera = q.visible_glossy = False
    drop = dr.hide(dr.ball("drip", 1, st.glow("dropglow", (.90, .95, 1), 1.0), (0, 0, 0), None, 1, 8))
    for i in range(30):
        x, y, ph, sp = r.uniform(-1, 4), r.uniform(.8, 3.8), r.random(), r.uniform(.5, .8)
        o = dr.copy(drop, (x, y, 5), (0, 0, 0), .02)
        for f in range(0, F + 2, 2):
            u = (f / fps * sp + ph) % 1
            o.location.z = 6.8 - 6.8 * u * u
            o.scale = (.011, .011, .02 + .10 * u)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    st.motes(110, ((-2, 5), (-2, 4), (.3, 7)), .007, st.glow("cavedust", (.86, .93, 1), 1.8), F, (.02, 0, -.04), 5)
    st.light("AREA", (-3.4, -4.6, 4.4), (-.2, .2, .8), 210, (1, .78, .52), 2.2).visible_glossy = False
    st.light("AREA", (4.4, -4.0, 5.0), (1.4, 2, 2), 200, (.50, .66, 1), 2.6).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.75), ctx.move, ctx.amount, F, 28, (1.5, 1.7, 2.8), 6)
    st.grade(bloom=.5, threshold=1.0, exposure=.12)


def _livingfilm(ctx, center, size, z, seed=1):
    """The mat: a wrinkled cream film of germs floating on the lake, torn into islands, bubbles under it."""
    m, n, b = st.material("mat")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    big = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .55, "Detail": 8, "Roughness": .58, "Distortion": .9}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 4.5, "Detail": 9, "Roughness": .68, "Distortion": 1.6}).outputs[0]
    k = n.math("ADD", n.math("MULTIPLY", big, .72), n.math("MULTIPLY", fine, .28))
    n.link(n.ramp(k, [(.46, (.300, .250, .150)), (.54, (.560, .500, .350)), (.68, (.780, .740, .620))]), b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": k, "From Min": .480, "From Max": .505}).outputs[0], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = .42
    b.inputs["Subsurface Weight"].default_value = .15
    n.link(n.add("ShaderNodeBump", {"Height": k, "Strength": 1, "Distance": .20}).outputs[0], b.inputs["Normal"])
    N = 90
    v = [(center[0] + size * (i / N - .5), center[1] + size * (j / N - .5), z + .035 * st.fbm(i * .3, j * .3, 1, 4, seed)) for j in range(N + 1) for i in range(N + 1)]
    o = st.mesh_obj("film", v, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(N) for i in range(N)], m, True)
    for f in (0, ctx.frames):
        o.location = (.10 * f / max(1, ctx.frames), -.04 * f / max(1, ctx.frames), 0)
        o.keyframe_insert("location", frame=f)
    return o


def mov_lake(ctx):
    """The hidden lake: warm, milky-green water smelling of rotten eggs, a pale living film floating on it like wet tissue, and bubbles of gas rising. show=people: two cavers wade in with headlamps. show=empty: nobody, and a faint glow."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(55)
    show = ctx.p.get("show", "people")
    st.world_color((.008, .012, .012), .4)
    rock = _limestone()
    _cavern(((9, -8), (6.2, -3), (5.2, .5), (4.9, 3.5), (4.4, 6.5), (3.0, 9.0), (1.3, 10.5), (.1, 11.2)), (1.1, 2.3), rock, 5, .17, .45, -.6, .74)
    shore = lambda x: -.30 + .35 * math.sin(x * .8) + .3 * st.fbm(x, 0, 1.5, 4, 3)
    h = lambda x, y: (.10 * st.fbm(x, y, 1.0, 6, 3) + .10) * (1 - _bump(x, y, -1.1, -2.5, 1.5)) - .75 * st.smooth((y - shore(x)) / .8)
    st.terrain("shore", 26, 380, h, rock, (0, 0))
    fa._river(ctx, "sulfurlake", 14, (1.1, 6.2), -.03, (.03, .02), (), (.012, .060, .050), True)
    _livingfilm(ctx, (1.1, 5.0), 10.5, .0, 3)
    for i in range(18):                                       # stone teeth
        x, y, s = r.uniform(-3.4, 5.8), r.uniform(2.0, 8.0), r.uniform(.4, 1.3)
        if .2 < x < 2.8 and y < 6:
            continue
        o = st.lathe("tooth", [(.22 * s, 0), (.15 * s, -.5 * s), (.09 * s, -1.1 * s), (.03 * s, -1.6 * s), (0, -1.7 * s)], rock, 18)
        o.location = (x, y, 5.6 - .16 * abs(x - 1.1) ** 1.5)
    for x, y, s in ((-2.7, 1.2, 1.0), (4.4, 1.5, 1.3), (3.9, .5, .55), (-3.3, .2, .7), (5.0, 3.0, 1.0)):
        o = st.rock("boulder", (s, s * .8, s * .75), rock, int(x * 10) % 50, 4, .3)
        o.location = (x, y, .05)
    bub = dr.hide(dr.ball("gasbubble", 1, dr.glass("bubbleglass", (.80, 1, .92), 1.25), (0, 0, 0), None, 1, 18))
    for i in range(80):
        x, y = r.choice(((1.0, 2.2), (2.6, 3.6), (-.6, 3.2))) 
        x, y, ph, s = x + r.gauss(0, .5), y + r.gauss(0, .4), r.random(), r.uniform(.025, .075)
        o = dr.copy(bub, (x, y, 0), (0, 0, 0), .01)
        for f in range(0, F + 2, 2):
            u = (f / fps * .55 + ph) % 1
            o.scale = (max(.001, s * st.smooth(u / .5) * (1 if u < .92 else .01)),) * 3
            o.keyframe_insert("scale", frame=f)
    if show == "people":
        for i, (x, y, yaw, arms) in enumerate(((1.0, 3.7, 2.5, ((1.15, .5), (.5, 1.0))), (2.35, 4.5, -2.6, ((.9, .8), (1.5, .4))))):
            g, hh = _caver((x, y, -.58), yaw, i, arms)
            dr.swing(g, ctx, .06, .7, i * 2, 2)
            dx, dy = math.sin(yaw), -math.cos(yaw)
            q = st.light("SPOT", (x + .2 * dx, y + .2 * dy, 1.45), (x + 3.0 * dx, y + 3.0 * dy, .6), 520, (1, .90, .70), .06)
            q.data.spot_size, q.data.spot_blend, q.visible_camera, q.visible_glossy = 1.15, .6, False, False
            q = st.light("POINT", (x, y - .5, 2.2), (0, 0, 0), 48, (1, .84, .60), .2)
            q.visible_camera = q.visible_glossy = False
        o = dr.copy(dr.hide(st.lathe("sampletube", [(0, 0), (.05, 0), (.05, .26), (0, .26)], dr.glass("vialglass", (.8, 1, .9), 1.3), 18)), (.70, 3.2, .95), (.2, 0, 0), 1)
    for x, y, z, p, c in ((1.2, 7.8, 1.6, 230, (.42, .95, .78)), (-1.6, 3.4, 2.6, 110, (1, .74, .44)), (4.2, 3.4, 2.8, 110, (1, .76, .48))):
        q = st.light("POINT", (x, y, z), (0, 0, 0), p, c, .5)
        q.visible_camera = q.visible_glossy = False
    q = st.light("AREA", (1.1, 3.0, 4.2), (1.1, 4.0, 0), 190, (.80, 1, .90), 2.4)
    q.visible_glossy = q.visible_camera = False
    st.motes(60, ((-3, 5), (-1, 7), (.3, 4)), .007, st.glow("steamspeck", (.80, 1, .92), 1.2), F, (.02, 0, .05), 5)
    st.light("AREA", (-3.4, -4.6, 4.4), (-.2, .2, .6), 190, (1, .80, .54), 2.2).visible_glossy = False
    st.light("AREA", (4.4, -4.0, 5.0), (1.6, 1.6, .6), 170, (.50, .78, 1), 2.6).visible_glossy = False
    st.camera((-.5, -8.0, 2.7), (.30, 1.7, 2.10), ctx.move, ctx.amount, F, 28, (1.4, 3.4, .8), 6)
    st.grade((.10, .16, .13), 9, 26, .28, .5, 1.0, .12)


def _pale(name="palebug", a=(.42, .31, .19), b=(.76, .64, .46), sss=.35, rough=(.22, .38)):
    m = _get(name, a, b, rough, 3, .15, 14)
    p = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
    p.inputs["Subsurface Weight"].default_value = sss
    p.inputs["Subsurface Radius"].default_value = (.12, .06, .03)
    return m


def _legs(parent, ctx, spots, mat, thick, amp=.10, sp=2.0):
    """Jointed legs: each spot is (hip, knee, foot) in the parent's frame; they shuffle a little."""
    for i, (a, b, c) in enumerate(spots):
        e = st.empty("hip", a, parent)
        rel = lambda p: tuple(Vector(p) - Vector(a))
        st.tube("leg", [(0, 0, 0), rel(b), tuple((Vector(rel(b)) + Vector(rel(c))) / 2 + Vector((0, 0, .02))), rel(c)], thick, mat, e, lambda u: 1.25 - .85 * u)
        dr.swing(e, ctx, amp, sp, i * 1.7, 2, 3)


def mov_life(ctx):
    """On a wet ledge: a blind spider hangs in its web, a water scorpion with no eyes grips the pool edge, and glassy pillbugs graze the pale film. All of them the colour of milk tea and ghosts."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(33)
    st.world_color((.010, .009, .008), .4)
    rock = _limestone()
    _cavern(((9, -8), (6.4, -3), (5.0, 1), (4.2, 4), (3.0, 6.2), (.2, 7.2)), (1.1, 2.7), rock, 12, .20, .42, -.5, .95)
    X, Y, T = 1.35, 1.1, 1.05

    def h(x, y):
        z = .14 * st.fbm(x, y, 1.1, 6, 3)
        s = st.smooth((y - .1 - .3 * st.fbm(x, 0, 1.4, 4, 5)) / .5) * st.smooth((x + 1.4) / .8)
        z += (T + .16 * st.fbm(x, y, .7, 5, 7)) * s
        pool = _bump(x, y, 2.05, 1.05, .95)
        z = z * (1 - pool) + (T - .30) * pool if s > .5 else z
        return z * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("ledge", 22, 620, h, rock, (0, 0))
    fa._river(ctx, "ledgepool", 2.1, (2.05, 1.05), T - .13, (.03, .02), (), (.012, .060, .050), True)
    _livingfilm(ctx, (.55, 1.35), 2.2, T + .13, 6)
    pale, amber = _pale(), _pale("amberbug", (.46, .24, .08), (.80, .52, .24), .25)
    # water scorpion at the pool: flat leaf body, grasping arms, a breathing tail
    W = st.empty("waterscorpion", (1.62, .62, T + .22))
    W.rotation_euler, W.scale = (.42, .10, 2.55), (.98,) * 3
    out = [(0, -.62), (.12, -.55), (.17, -.38), (.30, -.22), (.36, .10), (.33, .42), (.20, .68), (0, .80)]
    ring = out + [(-x, y) for x, y in out[::-1][1:-1]]
    n_ = len(ring)
    v = [(x, y, 0) for x, y in ring] + [(x * .80, y * .88, .12) for x, y in ring] + [(x * .3, y * .5, .17) for x, y in ring] + [(x * .8, y * .9, -.05) for x, y in ring]
    o = st.mesh_obj("scorpionbody", v, [(i, (i + 1) % n_, n_ + (i + 1) % n_, n_ + i) for i in range(n_)] + [(n_ + i, n_ + (i + 1) % n_, 2 * n_ + (i + 1) % n_, 2 * n_ + i) for i in range(n_)] + [tuple(range(2 * n_, 3 * n_))] + [((i + 1) % n_, i, 3 * n_ + i, 3 * n_ + (i + 1) % n_) for i in range(n_)], amber, True, W)
    o.modifiers.new("s", "SUBSURF").render_levels = 2
    st.tube("seam", [(0, -.22, .175), (0, .2, .18), (0, .62, .10)], .012, _pale("darkseam", (.20, .10, .04), (.36, .20, .09), .1), W)
    for s in (-1, 1):
        st.tube("seam", [(s * .02, -.05, .18), (s * .16, .16, .16), (s * .08, .42, .14)], .009, bpy.data.materials["darkseam"], W)
    st.tube("snorkel", [(0, .76, .04), (0, 1.1, .08), (.02, 1.45, .16)], .020, amber, W, lambda u: 1.2 - .7 * u)
    _legs(W, ctx, [((s * .10, -.52, .06), (s * .42, -.78, .24), (s * .16, -1.10, .04)) for s in (-1, 1)], amber, .042, .10, 1.4)
    _legs(W, ctx, [((s * .24, y, .02), (s * .62, y + dy, .26), (s * .86, y + 1.7 * dy, -.16)) for s in (-1, 1) for y, dy in ((-.15, -.08), (.22, .16))], amber, .026, .07, 1.4)
    # orb web between two stones, with springtails caught, and the spider
    for x, z, s in ((-.55, 0, .75), (.95, 0, .62)):
        o = st.rock("webstone", (s * .55, s * .5, 1.5), rock, int(x * 9 + 20), 4, .25)
        o.location = (x - .25, 2.55, T + .9)
    C = st.empty("web", (.25, 2.0, T + 1.95))
    C.rotation_euler = (.08, 0, .05)
    silk = st.glow("silk", (.92, .94, 1), .55)
    A = 15
    rad = [1.02 + .16 * math.sin(i * 2.3) for i in range(A)]
    pt = lambda i, q: (rad[i % A] * q * math.cos(TAU * i / A), .03 * math.sin(i * 3 + q * 5), rad[i % A] * q * math.sin(TAU * i / A) * 1.05)
    for i in range(A):
        st.tube("thread", [pt(i, 0), pt(i, .5), pt(i, 1.12)], .0040, silk, C)
    for k in range(14):
        q = .14 + .062 * k
        pts = []
        for i in range(A):
            a, b = Vector(pt(i, q)), Vector(pt(i + 1, q))
            pts += [tuple(a), tuple((a + b) / 2 * .965)]
        st.tube("thread", pts + pts[:1], .0030, silk, C)
    dew = dr.hide(dr.ball("dew", 1, st.glow("dewglow", (.95, .98, 1), 2.6), (0, 0, 0), None, 1, 8))
    for i in range(80):
        o = dr.copy(dew, pt(r.randrange(A), .14 + .062 * r.randrange(14)), (0, 0, 0), r.uniform(.006, .013), C)
    dr.swing(C, ctx, .018, 1.2, 1, 0, 3)
    P = st.empty("spider", (.05, -.10, .10), C)
    P.rotation_euler, P.scale = (-math.pi / 2, 0, .3), (1.25,) * 3
    dr.ball("abdomen", .19, pale, (0, .22, .03), P, 1.12, 32).scale[1] *= 1.18
    dr.ball("cephalo", .115, amber, (0, -.06, .02), P, .85, 28)
    for s in (-1, 1):
        st.tube("palp", [(s * .04, -.15, .02), (s * .07, -.24, .05), (s * .04, -.31, .01)], .016, amber, P)
    spots = []
    for s in (-1, 1):
        for q, (a, L) in enumerate(((-1.05, .86), (-.42, .70), (.32, .66), (.92, .88))):
            hip = (s * .09, -.06 + .05 * a, .02)
            spots.append((hip, (s * (.09 + .42 * L * math.cos(a)), -.06 + .48 * L * math.sin(a), .22), (s * (.09 + .92 * L * math.cos(a)), -.06 + 1.08 * L * math.sin(a), -.06)))
    _legs(P, ctx, spots, amber, .026, .05, 1.6)
    # pillbugs grazing the film
    for i in range(9):
        x, y = (r.uniform(-.55, 1.25), r.uniform(.72, 1.75))
        e = st.empty("pillbug", (x, y, h(x, y) + .06))
        yaw, k = r.uniform(0, 6), r.uniform(.55, .95)
        e.rotation_euler, e.scale = (0, 0, yaw), (k,) * 3
        for q in range(9):
            u = q / 8 - .5
            o = dr.ball("plate", .115 * math.sqrt(max(.1, 1 - 2.9 * u * u)), pale if i % 3 else amber, (0, u * .40, .015), e, .72, 22)
            o.scale[1] *= .50
        for s in (-1, 1):
            st.tube("feeler", [(s * .03, -.20, .03), (s * .09, -.31, .08), (s * .14, -.42, .02)], .007, amber, e)
            for q in range(6):
                st.tube("pleg", [(s * .07, -.14 + .06 * q, .0), (s * .16, -.15 + .065 * q, .02), (s * .19, -.15 + .07 * q, -.06)], .007, pale, e)
        for f in range(0, F + 6, 6):
            t = f / fps * .05 + .02 * math.sin(f * .1 + i)
            px, py = x + math.sin(yaw) * t, y - math.cos(yaw) * t
            e.location = (px, py, h(px, py) + .06)
            e.keyframe_insert("location", frame=f)
    for x, y, z, p, c in ((.3, 3.6, 3.4, 130, (1, .78, .50)), (3.8, 2.6, 2.6, 80, (.45, .92, .85)), (-2.2, 2.6, 2.4, 60, (1, .70, .42))):
        q = st.light("POINT", (x, y, z), (0, 0, 0), p, c, .3)
        q.visible_camera = q.visible_glossy = False
    q = st.light("SPOT", (-1.6, -3.4, 3.8), (1.1, 1.3, T + .7), 1100, (1, .92, .76), .25)
    q.data.spot_size, q.data.spot_blend, q.visible_glossy, q.visible_camera = .72, .8, False, False
    st.light("AREA", (-3.4, -4.6, 4.4), (-.4, -.6, .8), 85, (1, .80, .54), 2.0).visible_glossy = False
    st.light("AREA", (4.4, -3.4, 4.6), (1.6, 1.2, 1.2), 120, (.50, .74, 1), 2.4).visible_glossy = False
    st.motes(50, ((-3, 5), (-1, 4), (.3, 5)), .006, st.glow("cavedust", (.86, .93, 1), 1.8), F, (.02, 0, .02), 5)
    st.camera((-.5, -7.0, 2.9), (.40, 1.5, 2.05), ctx.move, ctx.amount, F, 33, (1.2, 1.3, 1.9), 4.5)
    st.grade(bloom=.4, threshold=1.0, exposure=.16)


def _centipede(ctx, path, k=1.0, segs=21, speed=.05, u0=.0):
    """A cave centipede crawling along path(u) -> (point, up); legs row in a travelling wave. Honey-coloured and half see-through."""
    F, fps = ctx.frames, ctx.fps
    mb, ml, dk = _pale("honeybug", (.50, .22, .040), (.92, .56, .16), .30, (.16, .30)), _pale("honeyleg", (.62, .40, .12), (.95, .76, .36), .30), _pale("honeyseam", (.30, .11, .020), (.52, .22, .055), .1)
    gap = .150 * k
    parts = []
    for i in range(segs + 1):
        e = st.empty("seg", (0, 0, 0))
        w = k * (.150 if i == 0 else .135 * (1 - .22 * max(0, (i - segs * .7) / (segs * .3))) + .012 * math.sin(i * 1.3))
        o = dr.ball("tergite", 1, mb, (0, 0, 0), e, 1, 34)
        o.scale = (w, gap * (.70 if i else .82), w * .50)
        o = dr.ball("collar", 1, dk, (0, gap * .55, -.004 * k), e, 1, 24)
        o.scale = (w * .86, gap * .22, w * .44)
        hips = []
        for s in (-1, 1):
            if i == 0:                                        # antennae
                a = st.empty("antenna", (s * .07 * k, -.10 * k, .02 * k), e)
                st.tube("whip", [(0, 0, 0), (s * .20 * k, -.26 * k, .10 * k), (s * .46 * k, -.40 * k, .06 * k), (s * .72 * k, -.36 * k, -.02 * k)], .020 * k, ml, a, lambda u: 1.3 - .9 * u)
                dr.swing(a, ctx, .22, 2.4, s, 2, 3)
                st.tube("fang", [(s * .10 * k, -.02 * k, -.03 * k), (s * .12 * k, -.16 * k, -.05 * k), (s * .03 * k, -.21 * k, -.05 * k)], .026 * k, dk, e, lambda u: 1.2 - .9 * u)
                continue
            q = st.empty("hip", (s * w * .82, 0, -.02 * k), e)
            L = k * (.30 if i < segs else .52)
            if i < segs:
                st.tube("cleg", [(0, 0, 0), (s * L * .55, .02 * k, .10 * k), (s * L * .95, .06 * k, .03 * k), (s * L * 1.25, .12 * k, -.085 * k)], .021 * k, ml, q, lambda u: 1.25 - .8 * u)
            else:                                             # the long last legs trail behind
                st.tube("cleg", [(0, 0, 0), (s * .06 * k, L * .5, .05 * k), (s * .15 * k, L * 1.0, .04 * k), (s * .20 * k, L * 1.45, -.03 * k)], .028 * k, ml, q, lambda u: 1.25 - .7 * u)
            hips.append((q, s))
        parts.append((e, hips))
    for f in range(0, F + 2, 2):
        t = f / fps
        for i, (e, hips) in enumerate(parts):
            u = u0 + speed * t - gap * i
            p, up = path(u)
            p2, _ = path(u + .02)
            d = (Vector(p2) - Vector(p)).normalized()
            side = d.cross(Vector(up)).normalized()
            zed = side.cross(d).normalized()
            m = Matrix((side, -d, zed)).transposed()
            e.location = Vector(p) + zed * .075 * k
            e.rotation_euler = m.to_euler()
            e.keyframe_insert("location", frame=f)
            e.keyframe_insert("rotation_euler", frame=f)
            for q, s in hips:
                ph = t * 7.0 - i * .75 + (math.pi if s > 0 else 0)
                q.rotation_euler = (0, -s * .16 * max(0, math.cos(ph)), s * .34 * math.sin(ph))
                q.keyframe_insert("rotation_euler", frame=f)


def mov_king(ctx):
    """The king of the cave: a honey-gold centipede, drawn enormous, pours over a boulder with its legs rippling, feelers testing the dark."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(46)
    st.world_color((.010, .009, .008), .4)
    rock = _limestone()
    _cavern(((9, -8), (6.6, -3), (5.4, 1), (4.6, 4.4), (3.4, 7), (.2, 8.4)), (1.1, 2.9), rock, 15, .20, .42, -.5, .95)
    B = (1.45, 2.9)
    hill = lambda x, y: 2.75 * max(0, 1 - ((x - B[0]) / 2.75) ** 2 - ((y - B[1]) / 2.75) ** 2) ** .80 + .10 * st.fbm(x, y, .9, 5, 4)
    h = lambda x, y: max(.14 * st.fbm(x, y, 1.2, 6, 3) * (1 - _bump(x, y, -1.1, -2.5, 1.5)), hill(x, y) - .02)
    st.terrain("kingrock", 22, 560, h, rock, (0, 0))
    k = 1.55

    # over the crown and down the near face in an S, measured along its length
    way = [(3.6, 4.4), (2.9, 3.6), (1.9, 2.9), (.95, 2.35), (.55, 1.85), (1.0, 1.42), (1.8, 1.30), (2.45, 1.05), (2.45, .62), (1.8, .35), (1.0, .20), (.3, .1)]
    fine = []
    for q in range(1, len(way) - 2):
        a, b, c, d = way[q - 1:q + 3]
        for j in range(24):
            t = j / 24
            x, y = (.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3) for i in (0, 1))
            fine.append(Vector((x, y, h(x, y))))
    dist = [0]
    for a, b in zip(fine, fine[1:]):
        dist.append(dist[-1] + (b - a).length)

    def path(u):
        u = min(max(u, 0), dist[-1] - .001)
        i = next(j for j in range(1, len(dist)) if dist[j] > u)
        p = fine[i - 1].lerp(fine[i], (u - dist[i - 1]) / (dist[i] - dist[i - 1]))
        e = .22
        up = Vector((-(h(p.x + e, p.y) - h(p.x - e, p.y)) / (2 * e), -(h(p.x, p.y + e) - h(p.x, p.y - e)) / (2 * e), 1)).normalized()
        return p, up
    _centipede(ctx, path, k, 21, .22, dist[-1] - .45 - .22 * F / fps)
    for i in range(50):
        x, y, s = r.uniform(-4, 6), r.uniform(.2, 5), r.uniform(.06, .36)
        if ((x - B[0]) / 2.8) ** 2 + ((y - B[1]) / 2.8) ** 2 < 1.05:
            continue
        o = st.rock("fallen", (s, s * .85, s * .7), rock, i, 3, .35)
        o.location = (x, y, h(x, y) + s * .2)
    for x in (-2.6, -1.8, 3.9, 4.7):
        s = r.uniform(.8, 1.4)
        st.lathe("spire", [(.34 * s, -.1), (.24 * s, .5 * s), (.14 * s, 1.1 * s), (.05 * s, 1.6 * s), (0, 1.66 * s)], rock, 22).location = (x, 3.6 + r.uniform(-.6, 1), 0)
    q = st.light("SPOT", (-1.4, -2.6, 5.6), (1.35, 1.6, 1.2), 1500, (1, .93, .80), .20)
    q.data.spot_size, q.data.spot_blend, q.visible_camera = .75, .85, False
    q = st.light("AREA", (3.6, 5.0, 4.4), (1.35, 2.0, 1.5), 70, (.45, .85, 1), 1.4)
    q.visible_camera = False
    for x, y, z, p, c in ((-2.4, 3.2, 1.8, 80, (1, .68, .38)), (4.8, 2.8, 1.8, 70, (.40, .90, .90))):
        q = st.light("POINT", (x, y, z), (0, 0, 0), p, c, .4)
        q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -4.6, 4.4), (-.4, -.6, .8), 105, (1, .80, .54), 2.0).visible_glossy = False
    st.motes(70, ((-3, 5), (-1, 4), (.3, 5)), .006, st.glow("cavedust", (.86, .93, 1), 1.8), F, (.02, 0, .02), 5)
    st.camera((-.5, -7.6, 2.9), (.40, 1.5, 2.05), ctx.move, ctx.amount, F, 31, (1.35, 1.4, 1.4), 4.5)
    st.grade(bloom=.4, threshold=1.0, exposure=.16)


def mov_germs(ctx):
    """Shrunk to the size of a germ, on the living film: threads and rods in cream and green, glowing beads of gas drifting up from the water and being swallowed."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(3)
    st.world_color((.012, .040, .040), .7)
    h = lambda x, y: (.28 * st.fbm(x, y, 1.6, 6, 3) + .8 * st.smooth((y - 5) / 5)) * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("film", 34, 360, h, _pale("filmskin", (.26, .30, .19), (.60, .62, .44), .25, (.25, .5)), (0, 8))
    mats = [_pale("germ0", (.62, .54, .34), (.90, .84, .66), .35), _pale("germ1", (.10, .34, .22), (.30, .64, .42), .35), _pale("germ2", (.60, .28, .10), (.90, .54, .26), .35)]
    # long threads, waving
    for i in range(44):
        x, y = r.uniform(-6, 8), r.uniform(1.6, 10)
        if abs(x + .9) < .8 and y < 2:
            continue
        L, lean = r.uniform(2.4, 7.0), r.uniform(-.6, .6)
        e = st.empty("thread", (x, y, h(x, y) - .1))
        n_ = 12
        w = r.uniform(.07, .16)
        pts = [(lean * (q / n_) ** 2 * L * .5 + .12 * math.sin(q * .9 + i), .1 * math.sin(q * .7 + i * 2), L * q / n_) for q in range(n_ + 1)]
        st.tube("strand", pts, w, mats[i % 2], e)
        for q in range(1, n_):
            dr.ball("cell", w * 1.16, mats[i % 2], pts[q], e, .62, 14)
        dr.swing(e, ctx, .10, .8, i, 1, 4)
    # rods and little sulphur-filled balls
    rod = [dr.hide(st.lathe("rod%d" % i, [(0, -.5), (.10, -.47), (.17, -.38), (.19, -.25), (.19, .25), (.17, .38), (.10, .47), (0, .5)], m_, 24)) for i, m_ in enumerate(mats)]
    seeds = st.glow("sulfurbead", (1, .86, .30), 1.6)
    for i in range(130):
        x, y, s = r.uniform(-4.6, 6.6), r.uniform(-.8, 7), r.uniform(.25, .62)
        if math.hypot(x + 1.1, y + 2.4) < 1.5:
            continue
        o = dr.copy(rod[i % 3], (x, y, h(x, y) + .13 * s), (math.pi / 2 + r.uniform(-.4, .4), r.uniform(-.2, .2), r.uniform(0, 6)), s)
        dr.swing(o, ctx, .10, 1.4, i, 2, 4)
        if i % 4 == 0:
            for q in range(3):
                dr.copy(bpy.data.objects.get("sulfurdot") or dr.hide(dr.ball("sulfurdot", 1, seeds, (0, 0, 0), None, 1, 12)), (x + r.uniform(-.1, .1) * s, y - .10 * s, h(x, y) + .22 * s + .05 * q * s), (0, 0, 0), .035 * s + .012)
    # the giants in the middle: three fat germs swallowing gas
    big = [(1.40, 1.6, 2.35, 1.75, 1), (3.5, 3.6, 2.0, 1.5, 0), (-.15, 4.0, 3.3, 1.45, 2)]
    for i, (x, y, z, k, c) in enumerate(big):
        e = st.empty("giant", (x, y, z + h(x, y)))
        st.lathe("giantrod", [(0, -.72), (.20, -.68), (.36, -.52), (.42, -.30), (.42, .30), (.36, .52), (.20, .68), (0, .72)], mats[c], 48, e)
        e.scale = (k,) * 3
        for q in range(26):
            a, zz = r.uniform(0, TAU), r.uniform(-.5, .5)
            R = .42 if abs(zz) < .3 else .36
            dr.ball("granule", r.uniform(.030, .065), seeds, (R * math.cos(a), R * math.sin(a), zz), e, 1, 14)
        for q in range(16):
            a = TAU * q / 16 * 2.4
            zz = -.55 + 1.1 * q / 15
            R = .40 if abs(zz) < .3 else .33
            st.tube("hair", [(R * math.cos(a), R * math.sin(a), zz), ((R + .18) * math.cos(a + .2), (R + .18) * math.sin(a + .2), zz + .04), ((R + .36) * math.cos(a + .5), (R + .36) * math.sin(a + .5), zz + .02)], .010, mats[c], e)
        for f in range(0, F + 4, 4):
            t = f / fps
            e.rotation_euler = (.5 + .10 * math.sin(t * .9 + i), .35 + .08 * math.sin(t * .7 + i), .25 * t + i)
            e.location.z = z + h(x, y) + .10 * math.sin(t * .8 + i * 2)
            e.keyframe_insert("rotation_euler", frame=f)
            e.keyframe_insert("location", frame=f)
    gas = [dr.hide(dr.ball("gas%d" % i, 1, st.glow("gasglow%d" % i, c, 3.4), (0, 0, 0), None, 1, 14)) for i, c in enumerate(((.35, 1, .75), (.40, .80, 1)))]
    for i in range(150):
        x, y, z, k, c = big[i % 3]
        x0, y0, ph, sp, s = x + r.gauss(0, 1.5), y + r.gauss(0, 1.0) - .3, r.random(), r.uniform(.14, .22), r.uniform(.022, .060)
        o = dr.copy(gas[i % 2], (0, 0, 0), (0, 0, 0), .01)
        o.visible_shadow = False
        for f in range(0, F + 2, 2):
            u = (f / fps * sp + ph) % 1
            w = u ** 1.8
            o.location = (x0 + (x - x0) * w + .15 * math.sin(u * 9 + i) * (1 - u), y0 + (y - y0) * w, h(x0, y0) + (z + h(x, y) - h(x0, y0)) * u ** .8)
            o.scale = (max(.001, s * st.smooth(u / .1) * st.smooth((1 - u) / .06)),) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    st.light("AREA", (2.6, 6.5, 6.0), (1.3, 2.2, 1.4), 620, (.50, 1, .84), 3)
    st.light("AREA", (-3.4, -3.4, 5.2), (1.2, 2.0, 1.4), 440, (1, .86, .62), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -3.4, 4.6), (1.6, 2.0, 1.0), 240, (.40, .72, 1), 2.6).visible_glossy = False
    st.motes(120, ((-5, 7), (-2, 8), (.2, 6)), .010, st.glow("microspeck", (.75, 1, .90), 1.2), F, (.04, 0, .04), 5)
    st.camera((-.5, -7.8, 2.3), (.35, 1.7, 2.15), ctx.move, ctx.amount, F, 30, (1.45, 1.8, 1.6), 4.5)
    st.grade((.03, .13, .13), 8, 26, .55, .55, 1.0, .10)


def mov_lock(ctx):
    """Today: a lonely iron hatch in an empty field under the stars, locked, with warm mist leaking round its edge."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(100)
    st.world_stars(3.0, (.008, .016, .044))
    grass = _get("steppenight", (.050, .052, .026), (.180, .170, .080), (.85, .98), 1.6, .9, 18)
    h = lambda x, y: (.12 * st.fbm(x, y, 2.0, 6, 3) + 1.6 * st.smooth((y - 12) / 14)) * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("steppe", 70, 380, h, grass, (0, 28))
    conc, iron = _get("concrete", (.120, .115, .105), (.300, .290, .265), (.8, .95), 2.2, .5, 12), _get("hatchiron", (.050, .052, .056), (.165, .160, .155), (.35, .6), 3, .6, 12, metallic=.5)
    rust = _get("hatchrust", (.110, .038, .014), (.300, .130, .055), (.7, .9), 4, .7, 14)
    X, Y = 1.45, 1.4
    st.lathe("rim", [(1.45, -.3), (1.45, .52), (1.38, .60), (1.12, .60), (1.12, .30), (0, .30)], conc, 64).location = (X, Y, 0)
    H = st.empty("hatch", (X, Y, .62))
    H.rotation_euler = (.0, 0, .25)
    st.lathe("lid", [(0, .13), (.55, .12), (1.02, .06), (1.14, .02), (1.14, -.04), (0, -.04)], iron, 64, H)
    for i in range(8):
        a = TAU * i / 8
        dr.ball("rivet", .055, rust, (1.02 * math.cos(a), 1.02 * math.sin(a), .07), H, .7, 16)
    for a in (0, math.pi / 2):
        st.box("lidbar", (1.9, .12, .06), (0, 0, .13), rust, .015, (0, 0, a), H)
    st.lathe("wheelhub", [(0, .1), (.14, .1), (.13, .36), (0, .38)], iron, 28, H)
    st.tube("wheel", [(.46 * math.cos(TAU * i / 40), .46 * math.sin(TAU * i / 40), .34) for i in range(41)], .038, rust, H)
    for i in range(4):
        a = TAU * i / 4 + .3
        st.tube("spoke", [(.1 * math.cos(a), .1 * math.sin(a), .30), (.28 * math.cos(a), .28 * math.sin(a), .32), (.46 * math.cos(a), .46 * math.sin(a), .34)], .024, rust, H)
    # hasp and padlock hanging on the front
    brass = _get("lampbrass", (.33, .21, .06), (.60, .42, .15), (.2, .35), 5, .2, metallic=1)
    L = st.empty("padlock", (X - .15, Y - 1.48, .50))
    st.box("hasp", (.20, .12, .40), (X - .15, Y - 1.40, .55), iron, .02)
    st.box("lockbody", (.34, .15, .30), (0, -.05, -.24), brass, .03, parent=L)
    st.tube("shackle", [(-.11, -.05, -.10), (-.11, -.05, .06), (0, -.05, .15), (.11, -.05, .06), (.11, -.05, -.10)], .028, iron, L)
    st.box("keyhole", (.035, .01, .09), (0, -.13, -.25), _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4), .004, parent=L)
    dr.swing(L, ctx, .05, 1.1, 2, 1)
    # warm light and breath from the crack
    st.tube("crack", [(1.150 * math.cos(TAU * i / 60), 1.150 * math.sin(TAU * i / 60), -.035) for i in range(61)], .010, st.glow("crackglow", (.45, 1, .74), 3.0), H)
    puff = dr.hide(dr.ball("breathball", 1, pg._smokemat("hatchbreath", (.55, .80, .72), .075), (0, 0, 0), None, 1, 20))
    for i in range(34):
        a, ph = r.uniform(0, TAU), i / 34
        o = dr.copy(puff, (0, 0, 0), (a, a, 0), .01)
        o.visible_shadow = False
        for f in range(0, F + 3, 3):
            u = (f / fps * .20 + ph) % 1
            o.location = (X + (1.15 + .5 * u) * math.cos(a), Y + (1.15 + .5 * u) * math.sin(a), .60 + 1.0 * u)
            o.scale = (max(.001, (.18 + .55 * u) * st.smooth(u / .2) * st.smooth((1 - u) / .5)),) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    wood, wire = gs._wood("fencepost", (.050, .036, .024), (.170, .125, .085)), _get("fencewire", (.16, .16, .17), (.34, .34, .35), (.4, .6), 5, .2, metallic=.7)
    P = [(-4.6 + 2.0 * i, 5.2 + .25 * math.sin(i)) for i in range(7)]
    for i, (x, y) in enumerate(P):
        o = st.tube("post", [(0, 0, -.2), (.02, 0, .8), (.05 * math.sin(i * 2), 0, 1.55)], .065, wood)
        o.location = (x, y, h(x, y))
    for z in (.55, .95, 1.35):
        for (x0, y0), (x1, y1) in zip(P, P[1:]):
            st.tube("wire", [(x0, y0, h(x0, y0) + z), ((x0 + x1) / 2, (y0 + y1) / 2, (h(x0, y0) + h(x1, y1)) / 2 + z - .06), (x1, y1, h(x1, y1) + z)], .010, wire)
    tuf = [dr.tuft("nightgrass%d" % i, grass, 50, .34, .16, i) for i in range(2)]
    for i in range(420):
        x, y = r.uniform(-9, 11), -1.6 + 15 * r.random() ** 1.5
        if math.hypot(x - X, y - Y) > 1.5 and math.hypot(x + 1.1, y + 2.4) > 1.1 and not (abs(x + .7) < .8 and y < .2):
            dr.copy(tuf[i % 2], (x, y, h(x, y) - .02), (0, 0, r.uniform(0, 6)), r.uniform(.5, 1.4))
    q = st.light("POINT", (X, Y - .2, 1.5), (0, 0, 0), 26, (.45, 1, .76), .3)
    q.visible_camera = q.visible_glossy = False
    dr.ball("moon", 1.5, st.glow("moonface", (.90, .92, 1), 2.6), (9.5, 58, 27), None, 1, 40)
    st.light("SUN", (-5, 2, 7), (1.5, 2, 0), 1.7, (.60, .74, 1), .03)
    st.light("AREA", (-3.4, -4.6, 4.8), (.8, .4, .4), 330, (.72, .84, 1), 2.6).visible_glossy = False
    st.light("AREA", (4.6, -4.0, 4.6), (1.5, 1.2, .5), 300, (1, .80, .58), 2.6).visible_glossy = False
    st.camera((-.5, -8.0, 2.9), (.30, 1.7, 1.85), ctx.move, ctx.amount, F, 30, (1.4, 1.2, .8), 5)
    st.grade((.05, .08, .15), 20, 90, .16, .6, 1.0, .12)


ALL = (mov_field, mov_shaft, mov_lake, mov_life, mov_king, mov_germs, mov_lock)
LAMP = ((1, .84, .60), (.46, .70, 1), .85)
_S = dict(at=(-1.15, -2.4, 0), scale=.80, yaw=28, outfit="none", calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=LAMP)
SETS = {
    "mov_field": dict(_S, hero=(1.5, 1.6, 2.4), look=(1.5, 1.4, 2.2), act="point", cam=((-.5, -8.2, 2.5), (.35, 1.7, 2.75), 28), light=((1, .82, .60), (.55, .72, 1), 1.0)),
    "mov_shaft": dict(_S, hero=(1.5, 1.8, 2.8), look=(1.5, 1.8, 3.4), act="amazed", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.75), 28)),
    "mov_lake": dict(_S, hero=(1.4, 3.4, .8), look=(1.4, 3.4, 1.2), act="amazed", cam=((-.5, -8.0, 2.7), (.30, 1.7, 2.10), 28)),
    "mov_life": dict(_S, hero=(1.2, 1.4, 1.9), look=(1.2, 1.3, 1.9), act="lean_in", cam=((-.5, -7.0, 2.9), (.40, 1.5, 2.05), 33), at=(-1.10, -1.9, 0), front=dict(at=(-.80, -2.5, 0), yaw=0)),
    "mov_king": dict(_S, hero=(1.45, 1.3, 1.5), look=(1.45, 1.3, 1.6), act="brace", cam=((-.5, -7.6, 2.9), (.40, 1.5, 2.05), 31), at=(-1.15, -2.1, 0), front=dict(at=(-.80, -2.7, 0), yaw=0)),
    "mov_germs": dict(_S, hero=(1.45, 1.7, 2.3), look=(1.45, 1.7, 2.8), act="amazed", cam=((-.5, -7.8, 2.3), (.35, 1.7, 2.15), 30), at=(-1.15, -2.2, 0), front=dict(at=(-.80, -2.8, 0), yaw=0)),
    "mov_lock": dict(_S, hero=(1.4, 1.3, .9), look=(1.4, 1.2, 1.0), act="lean_in", cam=((-.5, -8.0, 2.9), (.30, 1.7, 1.85), 30), light=((.86, .90, 1), (.55, .70, 1), .9)),
}
