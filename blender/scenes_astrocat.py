"""Félicette, 1963: the training room, the launch in the Sahara, the capsule above the Earth, the landing, a quiet room, the stamps, and the statue."""
import math
import random

import bpy
from mathutils import Vector, noise

import dressing as dr
import scenes_ice as ice
import scenes_sky as sky
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau


def _blob(v, f, c, r, rot=0.0, n=16, m=12):
    """An ellipsoid added to a mesh; rot tilts it in the side view."""
    k, (cx, cy, cz), (rx, ry, rz) = len(v), c, r
    ca, sa = math.cos(rot), math.sin(rot)
    for j in range(m + 1):
        e = math.pi * j / m
        for i in range(n):
            a = TAU * i / n
            x, y, z = rx * math.sin(e) * math.cos(a), ry * math.sin(e) * math.sin(a), rz * math.cos(e)
            v.append((cx + x, cy + y * ca - z * sa, cz + y * sa + z * ca))
    for j in range(m):
        for i in range(n):
            f.append((k + j * n + i, k + (j + 1) * n + i, k + (j + 1) * n + (i + 1) % n, k + j * n + (i + 1) % n))


def _limb(v, f, pts, radii):
    for (a, ra), (b, rb) in zip(zip(pts, radii), list(zip(pts, radii))[1:]):
        a, b = Vector(a), Vector(b)
        n = max(3, int((b - a).length / (min(ra, rb) * .45)))
        for i in range(n + 1):
            u = i / n
            q = ra + (rb - ra) * u
            _blob(v, f, tuple(a.lerp(b, u)), (q, q, q), 0, 12, 8)


COATS = {  # back, underside; None = no white
    "tuxedo": (((.010, .010, .011), (.040, .039, .040)), (.86, .84, .80)),
    "grey": (((.075, .078, .085), (.200, .205, .215)), None),
    "ginger": (((.26, .105, .030), (.52, .25, .090)), (.84, .78, .70)),
    "tabby": (((.060, .042, .028), (.215, .160, .110)), (.70, .62, .52)),
}


def _coat(kind):
    name = "coat_" + kind
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    (a, b_), white = COATS[kind]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    hair = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, 1, .22)}).outputs[0], "Scale": 75, "Detail": 4}).outputs[0]
    col = n.ramp(hair, [(.30, a), (.72, b_)])
    if kind == "tabby":
        s = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, 3.2, 3.4)}).outputs[0], "Scale": 3.0, "Detail": 2, "Distortion": .8}).outputs[0]
        col = n.add("ShaderNodeMix", {0: n.add("ShaderNodeMapRange", {"Value": s, "From Min": .50, "From Max": .56}).outputs[0], 6: col, 7: (.022, .015, .011, 1)}, data_type="RGBA").outputs[2]
    if white:                                              # bib, muzzle, belly and socks; the edge is ragged like real fur
        x = n.add("ShaderNodeSeparateXYZ", {0: co})
        rag = n.math("MULTIPLY", n.math("SUBTRACT", n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 26, "Detail": 3}).outputs[0], .5), .11)
        ax = n.math("ABSOLUTE", x.outputs[0])

        def inside(cx, cy, cz, rx, ry, rz):
            p = [n.math("DIVIDE", n.math("SUBTRACT", s_, c), r_) for s_, c, r_ in ((ax, cx, rx), (x.outputs[1], cy, ry), (x.outputs[2], cz, rz))]
            d = n.math("SQRT", n.math("ADD", n.math("ADD", n.math("MULTIPLY", p[0], p[0]), n.math("MULTIPLY", p[1], p[1])), n.math("MULTIPLY", p[2], p[2])))
            return n.add("ShaderNodeMapRange", {"Value": n.math("ADD", d, n.math("MULTIPLY", rag, 3.0)), "From Min": 1.05, "From Max": .90}).outputs[0]
        w = n.math("MAXIMUM", n.math("MAXIMUM", inside(0, -.235, .49, .085, .20, .20), inside(0, -.395, .752, .052, .09, .055)), n.math("MAXIMUM", inside(0, -.385, .85, .016, .10, .09), inside(.085, -.24, 0, .10, .16, .13)))
        col = n.add("ShaderNodeMix", {0: w, 6: col, 7: (*white, 1)}, data_type="RGBA").outputs[2]
    n.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .62
    b.inputs["Sheen Weight"].default_value = .35
    b.inputs["Sheen Roughness"].default_value = .4
    n.link(n.add("ShaderNodeBump", {"Height": hair, "Strength": .55, "Distance": .012}).outputs[0], b.inputs["Normal"])
    return m


def _cat(ctx, loc, yaw=0.0, k=1.0, kind="tuxedo", seed=0, mat=None, look=0.0, collar=None, parent=None, up=0.0):
    """A sitting cat, one unit high, looking toward -Y: sculpted from soft shapes, then short fur, eyes and whiskers. mat: cast it in that material instead."""
    r = random.Random(seed)
    root = st.empty("cat", loc, parent)
    root.scale, root.rotation_euler = (k, k, k), (0, 0, yaw)
    coat = mat or _coat(kind)

    def solid(name, v, f, par, sm=9, vox=.0135):
        o = st.mesh_obj(name, v, f, coat, True, par)
        q = o.modifiers.new("r", "REMESH")
        q.mode, q.voxel_size, q.use_smooth_shade = "VOXEL", vox, True
        q = o.modifiers.new("s", "SMOOTH")
        q.factor, q.iterations = .5, sm
        return o
    v, f = [], []
    _blob(v, f, (0, .10, .235), (.205, .235, .235), .15)   # haunches
    _limb(v, f, [(0, .06, .30), (0, -.05, .46), (0, -.135, .60), (0, -.19, .70)], [.185, .155, .118, .095])
    _blob(v, f, (0, -.155, .47), (.118, .105, .165), .12)  # chest
    for s in (-1, 1):
        _blob(v, f, (s * .150, .055, .165), (.082, .165, .150), .1)
        _limb(v, f, [(s * .150, -.02, .055), (s * .150, -.165, .042)], [.055, .047])  # hind paws
        _limb(v, f, [(s * .075, -.165, .45), (s * .078, -.215, .24), (s * .075, -.225, .06)], [.062, .046, .042])
        _limb(v, f, [(s * .075, -.225, .045), (s * .076, -.275, .038)], [.046, .044])  # front paws
    tail = [(0, .28, .10), (.10, .34, .055), (.22, .26, .045), (.285, .10, .045), (.27, -.07, .045), (.19, -.17, .045)]
    _limb(v, f, tail, [.052, .048, .045, .042, .040, .032])
    solid("catbody", v, f, root)
    head = st.empty("cathead", (0, -.21, .765), root)
    P = lambda x, y, z: (x, y + .21, z - .765)
    v, f = [], []
    _blob(v, f, P(0, -.235, .815), (.130, .122, .112))
    for s in (-1, 1):
        _blob(v, f, P(s * .072, -.285, .775), (.060, .060, .052))   # cheeks
        _blob(v, f, P(s * .027, -.348, .754), (.034, .038, .028))   # whisker pads
        base = len(v)
        ear = [(s * .040, -.225, .895), (s * .118, -.215, .868), (s * .080, -.170, .872), (s * .094, -.232, 1.012)]
        v += [P(*p) for p in ear]
        f += [(base, base + 1, base + 3), (base + 1, base + 2, base + 3), (base + 2, base, base + 3), (base, base + 2, base + 1)]
        _limb(v, f, [P(s * .076, -.205, .885), P(s * .091, -.226, .985)], [.036, .011])
    _blob(v, f, P(0, -.330, .785), (.030, .050, .036))              # nose bridge
    _blob(v, f, P(0, -.332, .728), (.028, .030, .020))              # chin
    h = solid("catskull", v, f, head, 5, .0095)
    if mat is None and kind in COATS and COATS[kind][1]:
        pass
    pink, line = st.surface("catnose", (.28, .100, .085), (.46, .200, .170), (.4, .55), 20, .2), st.surface("catline", (.010, .007, .007), (.022, .016, .015), (.5, .7), 9, 0)
    iris, slit = st.material("catiris" + str(seed)), st.surface("catslit", (.001, .001, .001), (.003, .003, .003), (.02, .04), 3, 0)
    iris[2].inputs["Base Color"].default_value = ((.30, .50, .085, 1), (.62, .40, .050, 1), (.42, .52, .12, 1))[seed % 3]
    iris[2].inputs["Roughness"].default_value, iris[2].inputs["Coat Weight"].default_value = .10, 1
    iris[2].inputs["Emission Color"].default_value, iris[2].inputs["Emission Strength"].default_value = iris[2].inputs["Base Color"].default_value, .10
    for s in (-1, 1):
        c, d = Vector(P(s * .052, -.318, .822)), Vector((s * .30, -1, .06)).normalized()
        dr.ball("rim", .0345, mat or line, c, head, 1, 20).scale = (1, 1, .86)
        dr.ball("iris", .0305, mat or iris[0], c + d * .0085, head, 1, 24)
        if not mat:
            q = dr.ball("slit", .0215, slit, c + d * .0208, head, 1, 16)
            q.scale = (.40, .9, .98)
            dr.ball("glint", .0050, st.glow("glint", (1, 1, 1), 4), c + d * .0405 + Vector((.009, 0, .011)), head, 1, 8)
        if not mat:                                        # inner ear
            st.mesh_obj("earin", [P(s * .052, -.250, .905), P(s * .106, -.248, .890), P(s * .093, -.247, .985)], [(0, 1, 2)], pink, False, head)
            for q in range(5):                             # whiskers
                a = -.16 + .11 * q
                st.tube("whisker", [P(s * .045, -.365, .756 + .004 * q), P(s * .13, -.40, .757 + .13 * a), P(s * .235, -.375, .745 + .30 * a)], .0013, st.surface("whisker", (.55, .55, .53), (.85, .85, .82), (.3, .5)), head, lambda u: 1.2 - .9 * u)
    nose = dr.ball("nose", .0135, mat or pink, P(0, -.383, .775), head, .75, 14)
    nose.scale = (1.15, .8, .8)
    if not mat:
        st.tube("mouth", [P(-.030, -.372, .740), P(-.012, -.386, .743), P(0, -.387, .757), P(.012, -.386, .743), P(.030, -.372, .740)], .0022, line, head)
    if collar:
        st.tube("collar", [(.103 * math.cos(TAU * i / 40), -.150 + .098 * math.sin(TAU * i / 40), .640 + .030 * math.sin(TAU * i / 40)) for i in range(41)], .012, collar, root)
    if ctx and not mat:                                    # she looks about, tilts her head, flicks an ear
        ph = r.uniform(0, TAU)
        for fr in range(0, ctx.frames + 3, 3):
            t = fr / ctx.fps
            head.rotation_euler = (-up + .05 * math.sin(t * .9 + ph), .09 * math.sin(t * .7 + ph * 2), look + .30 * math.sin(t * .62 + ph) * abs(math.sin(t * .4 + ph)))
            head.keyframe_insert("rotation_euler", frame=fr)
    else:
        head.rotation_euler = (-up, 0, look)
    return root


def cat_training(ctx):
    """Paris, 1963: a spinning arm like the ones astronauts train on, dials on the wall, and a row of patient cats waiting their turn."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(14)
    st.world_color((.020, .024, .028), 1)
    st.box("floor", (18, 18, .1), (0, 2, -.05), dr.blocks("labtile", (.24, .25, .24), (.38, .39, .37), (.09, .095, .09), (1.5, 1.5, 1.5), 1.0, .15, (.18, .35)), 0)
    st.box("ceiling", (18, 18, .1), (0, 2, 7.0), st.surface("labceiling", (.26, .28, .27), (.38, .40, .39), (.8, .95), 1, .1), 0)
    st.box("wall", (18, .3, 8), (0, 7.6, 4), st.surface("mintwall", (.130, .200, .175), (.215, .300, .265), (.7, .9), 1.0, .15, 10), 0)
    st.box("lowerwall", (18, .05, 1.7), (0, 7.43, .85), dr.blocks("whitetile", (.40, .41, .39), (.56, .57, .54), (.16, .17, .16), (3.2, 3.2, 3.2), 1.0, .1, (.12, .25)), 0)
    steel, dark = st.surface("whitesteel", (.38, .39, .39), (.58, .59, .58), (.28, .45), 2, .15, 12), st.surface("darksteel", (.022, .025, .028), (.070, .076, .082), (.35, .55), 3, .2, 12, metallic=.4)
    red, chrome = st.surface("signalred", (.34, .020, .014), (.56, .050, .036), (.3, .5), 2, .2), st.surface("chrome", (.42, .42, .42), (.72, .72, .70), (.10, .2), 5, 0, metallic=1)
    X, Y = 1.35, 3.9
    # the centrifuge
    st.lathe("foot", [(0, 0), (1.05, 0), (1.05, .10), (.55, .20), (.42, .95), (.50, 1.05), (0, 1.05)], dark, 56).location = (X, Y, 0)
    for i in range(12):
        a = TAU * i / 12
        st.lathe("bolt", [(0, .10), (.05, .10), (.05, .15), (0, .16)], chrome, 6).location = (X + .90 * math.cos(a), Y + .90 * math.sin(a), 0)
    arm = st.empty("arm", (X, Y, 1.35))
    st.lathe("hub", [(0, -.30), (.34, -.30), (.38, -.2), (.38, .25), (.24, .38), (0, .40)], red, 44, arm)
    for z in (-.13, .13):
        st.box("beam", (4.7, .11, .07), (.15, 0, z), steel, .015, parent=arm)
    for i in range(11):
        x = -1.9 + i * .4
        st.tube("lace", [(x, 0, -.12), (x + .1, 0, 0), (x + .2, 0, .12)] if i % 2 else [(x, 0, .12), (x + .1, 0, 0), (x + .2, 0, -.12)], .022, steel, arm)
    st.box("weight", (.55, .75, .62), (-2.2, 0, 0), dark, .05, parent=arm)
    pod = st.empty("pod", (2.45, 0, 0), arm)
    pod.rotation_euler = (0, -.5, 0)                       # swings outward as it turns
    q = st.lathe("shell", [(0, -.62), (.30, -.60), (.43, -.42), (.46, 0), (.43, .38), (.28, .58), (0, .62)], steel, 48, pod)
    for z in (-.34, .32):
        st.lathe("ring", [(.445, z - .03), (.475, z - .03), (.475, z + .03), (.445, z + .03)], red, 48, pod)
    for a in (-math.pi / 2, math.pi / 2):
        o = st.lathe("port", [(.17, 0), (.21, 0), (.21, .05), (.17, .05)], chrome, 32, pod)
        o.location, o.rotation_euler = (.43 * math.cos(a), .43 * math.sin(a), 0), (math.pi / 2, 0, 0 if a < 0 else math.pi)
        dr.ball("glow", .165, st.glow("podlight", (1, .82, .50), 1.6), (.36 * math.cos(a), .36 * math.sin(a), 0), pod, 1, 20)
    for f in range(0, F + 2):
        t = f / fps
        arm.rotation_euler = (0, 0, -.7 + 2.5 * t)
        arm.keyframe_insert("rotation_euler", index=2, frame=f)
    # control desk and dials
    st.box("panel", (4.8, .22, 1.75), (1.6, 7.28, 3.05), steel, .03)
    face, needle = st.surface("dialface", (.60, .58, .50), (.78, .76, .68), (.4, .6), 3, .1), st.surface("needle", (.24, .012, .010), (.40, .025, .020), (.4, .6))
    for i in range(12):
        x, z = -.4 + (i % 6) * .80, 3.42 - (i // 6) * .76
        o = st.lathe("dial", [(0, .03), (.27, .03), (.27, .05), (.31, .05), (.31, 0), (0, 0)], chrome, 40)
        o.location, o.rotation_euler = (x, 7.16, z), (math.pi / 2, 0, 0)
        o = st.lathe("face", [(0, .0), (.265, .0)], face, 36)
        o.location, o.rotation_euler = (x, 7.118, z), (math.pi / 2, 0, 0)
        for q in range(9):
            a = math.pi * (1.12 - 1.24 * q / 8)
            st.box("tick", (.012, .006, .045), (x + .22 * math.cos(a), 7.112, z + .22 * math.sin(a)), dark, 0, (0, math.pi / 2 - a, 0))
        e = st.empty("n", (x, 7.105, z))
        st.box("needle", (.014, .006, .20), (0, 0, .085), needle, 0, parent=e)
        dr.swing(e, ctx, .35, 1.8 + .3 * (i % 5), i, 1, 3, -.5 + .2 * (i % 6))
    # clock and photographs of the class
    o = st.lathe("clock", [(0, .02), (.38, .02), (.38, .05), (.43, .05), (.43, 0), (0, 0)], face, 48)
    o.location, o.rotation_euler = (-2.4, 7.34, 4.15), (math.pi / 2, 0, 0)
    for a, L in ((2.2, .19), (.5, .30)):
        st.box("hand", (.022, .01, L), (-2.4 + L / 2 * math.sin(a), 7.27, 4.15 + L / 2 * math.cos(a)), dark, 0, (0, a, 0))
    # the class: cats on numbered stools
    vinyl = [st.surface("stool%d" % i, a, b, (.35, .55), 2, .2) for i, (a, b) in enumerate((((.05, .16, .26), (.10, .28, .40)), ((.38, .22, .03), (.62, .40, .08)), ((.30, .05, .04), (.48, .11, .08))))]
    for i, (x, y, kind, a, k) in enumerate(((1.10, .35, "tuxedo", -.20, 1.0), (2.25, .75, "grey", -.45, .96), (3.25, 1.45, "ginger", -.60, .96), (-2.55, 1.9, "tabby", .55, .94), (-3.45, 3.2, "grey", .75, .92))):
        h = .74
        st.lathe("seat", [(0, h - .13), (.33, h - .13), (.36, h - .10), (.36, h - .03), (.32, h), (0, h)], vinyl[i % 3], 40).location = (x, y, 0)
        for q in range(4):
            b = TAU * q / 4 + .4
            st.tube("leg", [(x + .20 * math.cos(b), y + .20 * math.sin(b), h - .12), (x + .25 * math.cos(b), y + .25 * math.sin(b), h / 2), (x + .30 * math.cos(b), y + .30 * math.sin(b), 0)], .020, chrome)
        _cat(ctx, (x, y + .04, h), a, k, kind, i, look=.1 * (i % 3 - 1))
    M = sun._folk()
    coat = st.surface("labcoat", (.46, .46, .44), (.68, .68, .65), (.85, .95), 2.5, .4, 26)
    for i, (x, y, a) in enumerate(((-1.35, 5.6, .5), (4.2, 5.4, -.7))):
        g, h = sun._man((x, y, 0), a, coat, M["pants"], M["skin"], M["hat"], 1.10, ((.9, 1.4), (1.1, 1.2)))
        for o in list(g.children):
            if o.name.startswith("hat"):
                bpy.data.objects.remove(o)
        c = dr.ball("hair", .134, st.surface("hair%d" % i, *(((.020, .013, .009), (.07, .045, .03)), ((.14, .13, .12), (.36, .34, .32)))[i], (.6, .85), 10, .8), (0, .012, 1.755), g, 1, 20)
        c.scale = (1.0, 1.02, .82)
        b = st.box("clipboard", (.30, .03, .40), (0, -.34, 1.18), dark, .01, (-.7, 0, 0), g)
        st.box("paper", (.26, .01, .35), (0, -.362, 1.19), face, 0, (-.7, 0, 0), g)
        dr.swing(g, ctx, .04, 1.2, i, 2, base=a)
    for x in (-3.0, 1.0, 5.0):
        st.box("lamp", (2.6, .30, .10), (x, 4.2, 6.2), st.glow("strip", (.92, .98, 1), 3.2), .02)
    st.light("AREA", (1.0, 3.6, 6.0), (1.0, 3.0, 0), 420, (.90, .97, 1), 4).visible_glossy = False
    st.light("AREA", (-3.8, -4.8, 4.8), (.6, .8, 1), 340, (1, .86, .68), 2.6).visible_glossy = False
    st.light("AREA", (4.6, -3.0, 4.2), (1.8, 1.0, 1), 200, (.64, .84, 1), 2).visible_glossy = False
    st.camera((-.4, -7.6, 2.3), (.20, 1, 2.35), ctx.move, ctx.amount, F, 30, (1.1, .4, 1.4), 5)
    st.grade(bloom=.32, threshold=1.0, exposure=.22)


def _veronique(parent, k=1.0):
    """The Véronique sounding rocket: a slim white pencil with four fins."""
    white, black, red, steel = st.surface("rocketwhite", (.46, .46, .44), (.70, .70, .67), (.3, .5), 1.4, .15, 10), st.surface("rocketblack", (.012, .012, .014), (.040, .040, .044), (.3, .5), 3, .1), st.surface("rocketred", (.38, .018, .014), (.62, .050, .038), (.3, .5), 2, .1), st.surface("rocketsteel", (.20, .20, .21), (.46, .46, .47), (.25, .4), 4, .2, metallic=.8)
    e = st.empty("rocket", (0, 0, 0), parent)
    e.scale = (k, k, k)
    st.lathe("tube", [(0, .35), (.30, .35), (.32, .45), (.32, 4.6), (.32, 4.65), (.30, 5.1), (.22, 5.9), (.10, 6.5), (0, 6.75)], white, 52, e)
    for z, h, m in ((.9, .30, black), (2.4, .10, steel), (3.3, .32, black), (4.52, .14, red), (5.15, .03, steel)):
        q = .324 if z < 4.7 else .300
        st.lathe("band", [(q - .02, z), (q + .004, z), (q + .004, z + h), (q - .02, z + h)], m, 52, e)
    st.lathe("tip", [(.115, 6.42), (.06, 6.62), (0, 6.80)], red, 36, e)
    st.lathe("nozzle", [(.16, .36), (.24, .02), (.22, .02), (.14, .36)], steel, 40, e)
    for i in range(4):
        a = TAU * i / 4 + math.pi / 4
        c, s = math.cos(a), math.sin(a)
        p = [(.30, 1.45), (.95, .55), (.95, .12), (.30, .40)]
        o = st.mesh_obj("fin", [(x * c, x * s, z) for x, z in p], [(0, 1, 2, 3)], red if i % 2 else white, False, e)
        o.modifiers.new("t", "SOLIDIFY").thickness = .04
    return e


def _dunes(ctx, top=(.045, .160, .420), low=(1, .70, .44), strength=.78):
    sky._daysky(top, low, strength, .25)
    m = st.surface("sahara", (.34, .185, .085), (.62, .390, .205), (.85, .97), .7, .35, 24)
    st.terrain("sand", 160, 320, lambda x, y: .03 * st.fbm(x, y, 1.4, 4, 5) + .012 * math.sin(y * 9 + 2.2 * math.sin(x * .7)) + 3.8 * max(0, noise.noise(Vector((x * .055, y * .075, 3))) + .10) * st.smooth((y - 13) / 14), m, (0, 62))


def rocket_launch(ctx):
    """The Sahara at dawn: the slim white rocket on its stand. state=pad: waiting, steam drifting. state=fly: it leaves on a pillar of fire."""
    fly, F, fps, r = ctx.p.get("state", "fly") == "fly", ctx.frames, ctx.fps, random.Random(1963)
    _dunes(ctx)
    X, Y = 1.55, 8.0
    steel, dark, conc = st.surface("standsteel", (.090, .095, .100), (.250, .255, .260), (.45, .7), 3, .4, 14, metallic=.5), st.surface("standdark", (.016, .017, .019), (.050, .052, .056), (.5, .7), 4, .3), st.surface("concrete", (.21, .195, .170), (.38, .36, .32), (.8, .95), 1.2, .4, 14)
    st.lathe("pad", [(0, 0), (2.6, 0), (2.6, .10), (2.4, .16), (0, .16)], conc, 60).location = (X, Y, 0)
    for i in range(4):
        a = TAU * i / 4
        st.tube("legs", [(X + 1.0 * math.cos(a), Y + 1.0 * math.sin(a), .1), (X + .62 * math.cos(a), Y + .62 * math.sin(a), .55), (X + .42 * math.cos(a), Y + .42 * math.sin(a), .86)], .07, steel)
    st.lathe("table", [(.30, .82), (.58, .82), (.58, .95), (.30, .95)], steel, 48).location = (X, Y, 0)
    # service mast beside it
    mx = X + 1.55
    dr_red = st.surface("collarred", (.36, .020, .014), (.60, .055, .036), (.4, .6), 2, .2)
    for dx, dy in ((-.3, -.3), (.3, -.3), (.3, .3), (-.3, .3)):
        st.tube("mast", [(mx + dx, Y + dy, 0), (mx + dx, Y + dy, 3.8), (mx + dx, Y + dy, 7.6)], .035, steel)
    v = []
    for j in range(16):
        z = j * .475
        for (xa, ya), (xb, yb) in zip([(-.3, -.3), (.3, -.3), (.3, .3), (-.3, .3)], [(.3, -.3), (.3, .3), (-.3, .3), (-.3, -.3)]):
            st.tube("cross", [(mx + xa, Y + ya, z), (mx + (xa + xb) / 2, Y + (ya + yb) / 2, z + .24), (mx + xb, Y + yb, z + .475)], .018, steel)
    for z in (3.0, 5.4):                                   # arms that swing away
        e = st.empty("arm", (mx - .3, Y - .25, z))
        st.box("arm", (.95, .10, .10), (-.42, 0, 0), st.surface("armred", (.36, .020, .014), (.60, .055, .036), (.4, .6), 2, .2), .02, parent=e)
        for f in range(0, F + 4, 4):
            e.rotation_euler = (0, 0, -1.5 * st.smooth((f / fps) / .7) if fly else 0)
            e.keyframe_insert("rotation_euler", frame=f)
    root = st.empty("fly", (X, Y, .92))
    _veronique(root)
    go = .5
    path = lambda t: .92 + .75 * max(0, t - go) ** 2.1
    for f in range(0, F + 2):
        t = f / fps
        shake = .010 * math.sin(f * 2.7) if fly and t > .15 else 0
        root.location = (X + shake, Y, path(t) if fly else .92)
        root.keyframe_insert("location", frame=f)
    if fly:
        flame, n, b = st.material("rocketflame")
        s = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Generated"]}).outputs[2]
        nz = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "W": 0.0, "Scale": 3.4, "Detail": 3}, noise_dimensions="4D")
        for f in (0, F):
            nz.inputs["W"].default_value = 5 * f / fps
            nz.inputs["W"].keyframe_insert("default_value", frame=f)
        edge = n.math("POWER", n.math("SUBTRACT", 1.0, n.add("ShaderNodeLayerWeight", {"Blend": .45}).outputs[1]), 1.5)
        power = n.math("MULTIPLY", edge, n.math("MULTIPLY", n.math("POWER", s, .9), n.math("ADD", 4.0, n.math("MULTIPLY", nz.outputs[0], 9.0))))
        n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeEmission", {"Color": n.ramp(s, [(.0, (1, .16, .02)), (.55, (1, .46, .10)), (.92, (1, .86, .55))]), "Strength": power}).outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], flame.node_tree.nodes["Material Output"].inputs["Surface"])
        for w, L in ((1, 3.2), (.55, 2.2)):
            o = st.lathe("flame", [(.02, -L), (.20 * w, -L * .72), (.32 * w, -L * .36), (.28 * w, -.12), (.19 * w, 0)], flame, 36, root)
            o.visible_shadow = False
            for f in range(0, F + 2, 2):
                k = (.92 + .14 * math.sin(f * 1.9)) * min(1, f / fps / .3 + .05)
                o.scale = (1, 1, k)
                o.keyframe_insert("scale", frame=f)
        lamp = st.light("POINT", (0, 0, -.8), (0, 0, 0), 1700, (1, .56, .20), .5)
        lamp.parent, lamp.visible_camera, lamp.visible_glossy = root, False, False
        J = [(r.uniform(0, TAU), r.random(), r.uniform(.7, 1.3), r.uniform(-1, 1)) for _ in range(70)]

        def ground(i, t):                                  # dust and smoke rolling out over the sand
            a, u0, w, _ = J[i]
            t = max(0, t - .15 - u0 * .9)
            d = 3.6 * w * (1 - math.exp(-t * 1.1))
            return (X + d * math.cos(a), Y + .7 * d * math.sin(a), .30 + .34 * d * w * .5, (.35 + .50 * d) * w * .9, min(1, t * 4) * math.exp(-t * .16))
        sun._gas(ctx, 46, ground, 1.0, ((.95, .72, .48), (.80, .60, .44)), .42, 8)

        def trail(i, t):                                   # the column under the rocket
            u = (J[i][1] + .02 * i) % 1
            z = path(t) - 1.2
            zz = .4 + (z - .4) * u
            old = max(0, z - zz)
            return (X + J[i][3] * (.08 + .07 * old), Y, zz, .28 + .15 * old, .75 * min(1, max(0, z) / 1.0))
        sun._gas(ctx, 40, trail, 1.0, ((1, .80, .56), (.90, .74, .60)), .40, 9)
    else:
        J = [(r.random(), r.uniform(-1, 1), r.uniform(.6, 1.3)) for _ in range(26)]

        def steam(i, t):
            u = (J[i][0] + t * .22) % 1
            return (X - .35 - 1.7 * u, Y - .3 + J[i][1] * .2, 2.2 + 1.4 * (i % 2) - .7 * u + .1 * J[i][1], .10 + .7 * u * J[i][2], (1 - u) ** 1.3 * min(1, u * 8))
        sun._gas(ctx, 26, steam, 1.0, ((1, .88, .76), (.86, .84, .90)), .34, 8)
        st.box("table2", (1.0, .6, .06), (1.05, .75, .72), dark, .01)
        for sx in (-1, 1):
            for sy in (-1, 1):
                st.tube("tl", [(1.05 + sx * .42, .75 + sy * .22, 0), (1.05 + sx * .42, .75 + sy * .22, .35), (1.05 + sx * .42, .75 + sy * .22, .7)], .018, steel)
        _cat(ctx, (1.05, .78, .75), -.25, 1.15, "tuxedo", 0, collar=dr_red)
    # bunker, truck, crew looking on
    st.box("bunker", (2.6, 1.8, 1.1), (-4.9, 12.4, .5), conc, .08)
    st.box("slit", (1.8, .05, .22), (-4.9, 11.48, .75), dark, 0)
    khaki = st.surface("truckkhaki", (.16, .125, .065), (.32, .26, .150), (.5, .7), 2, .3, 14)
    t = st.empty("truck", (5.0, 6.8, 0))
    t.rotation_euler = (0, 0, .5)
    st.box("bed", (1.3, 2.6, .9), (0, .5, 1.05), khaki, .06, parent=t)
    st.box("cab", (1.25, .9, 1.0), (0, -1.25, 1.05), khaki, .10, parent=t)
    st.box("glass", (1.05, .04, .40), (0, -1.71, 1.32), dark, .02, parent=t)
    st.box("nose", (1.05, .6, .55), (0, -1.9, .82), khaki, .08, parent=t)
    for sx in (-.62, .62):
        for y in (-1.6, .1, 1.2):
            o = st.lathe("tyre", [(.16, -.11), (.36, -.11), (.40, -.06), (.40, .06), (.36, .11), (.16, .11), (.16, -.11)], dark, 32, t)
            o.location, o.rotation_euler = (sx, y, .40), (0, math.pi / 2, 0)
    M = sun._folk()
    white = st.surface("whitecoat", (.44, .43, .40), (.66, .65, .61), (.85, .95), 2.5, .4, 26)
    for i, (x, y, a) in enumerate(((-2.7, 5.2, 2.3), (-3.4, 5.9, 2.2), (3.7, 4.4, -2.9))):
        g, _ = sun._man((x, y, 0), a, [white, khaki, white][i], M["pants"], M["skin"], st.surface("sunhat", (.34, .28, .18), (.58, .50, .34), (.7, .9), 5, .4), 1.06, ((2.4, .9), (.4, .7)) if i != 1 else ((.4, .5), (2.6, .6)))
        dr.swing(g, ctx, .04, 1.1, i, 2, base=a)
    st.light("SUN", (-6, -3.4, 3.4), (0, 3, .5), 3.3, (1, .74, .48), .02)
    st.light("AREA", (4.8, -4.8, 4.8), (.8, .4, .9), 220, (.62, .80, 1), 3).visible_glossy = False
    st.camera((-.5, -8.4, 2.0), (.18, 2, 2.95), ctx.move, ctx.amount, F, 29, (1.4, 3, 2.4), 7)
    st.grade((.96, .70, .48), 24, 120, .30, .6, 1.0, .05)


def space_capsule(ctx):
    """Inside the nose cone, almost a hundred miles up: a round window full of Earth, everything floating, and a small tuxedo cat in her harness."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(341)
    st.world_stars(1.8, (.004, .006, .014))
    pad, metal, dark = st.surface("padding", (.27, .285, .29), (.41, .425, .43), (.35, .55), 1.6, .12, 12, metallic=.25), st.surface("capsulemetal", (.20, .21, .22), (.42, .43, .44), (.3, .5), 3, .3, 14, metallic=.6), st.surface("capsuledark", (.014, .016, .018), (.045, .048, .052), (.4, .6), 4, .2)
    orange, brass = st.surface("webbing", (.48, .15, .015), (.76, .30, .045), (.7, .9), 8, .5, 50), st.bronze("capsulebrass", .02, 6)
    # a wall with a big round window in it
    X, Z, R, W, n = 1.05, 3.55, 1.85, 4.6, 72
    v = [(X + R * math.cos(TAU * i / n), W, Z + R * math.sin(TAU * i / n)) for i in range(n)]
    for i in range(n):
        a = TAU * i / n
        k = 1 / max(abs(math.cos(a)) / 8, abs(math.sin(a)) / 6)
        v.append((X + k * math.cos(a), W - 1.2 * (min(k, 7) / 7) ** 3, Z + k * math.sin(a)))
    st.mesh_obj("wall", v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], pad, True)
    for q, d, m in ((R + .22, .20, metal), (R + .06, .26, dark)):
        st.lathe("frame", [(q - .20, 0), (q, 0), (q, d), (q - .20, d)], m, 80).location = (X, W, Z)
        bpy.context.scene.collection.objects[-1].rotation_euler = (math.pi / 2, 0, 0)
    for i in range(24):
        a = TAU * i / 24
        o = st.lathe("bolt", [(0, .04), (.045, .04), (.045, 0), (0, 0)], brass, 6)
        o.location, o.rotation_euler = (X + (R + .12) * math.cos(a), W - .20, Z + (R + .12) * math.sin(a)), (math.pi / 2, 0, 0)
    sun._earth((3.2, 42, -21.5), 27, F, fps)
    # ribs, pipes, instrument boxes
    for x in (-3.6, -2.3, 4.3, 5.4):
        st.box("rib", (.16, .22, 9), (x, W - .35, 3.5), metal, .03)
    for i, z in enumerate((.9, 1.15, 5.9)):
        st.tube("pipe", [(-6, W - .55, z), (0, W - .55, z + .05), (7, W - .55, z)], .055 + .02 * (i % 2), (brass, metal, dark)[i])
    st.box("floor", (14, 14, .1), (0, 0, -.05), st.surface("deckplate", (.085, .095, .105), (.185, .195, .205), (.28, .48), 2.2, .15, 14, metallic=.5), 0)
    for i in range(17):
        st.box("deckseam", (.025, 14, .012), (-6.4 + i * .8, 0, .002), dark, 0)
    for i in range(12):
        st.box("deckseam", (14, .025, .012), (0, -6 + i * 1.0, .002), dark, 0)
    for a in range(16):
        q = TAU * a / 16
        b_ = st.box("panelseam", (.035, .05, 3.6), (X + (R + 2.2) * math.cos(q), W - .16 - .10 * (abs(math.cos(q)) > .5), Z + (R + 2.2) * math.sin(q)), metal, .01, (0, math.pi / 2 - q, 0))
    for x, z in ((-3.0, 2.6), (-3.0, 4.0), (4.85, 2.5), (4.85, 3.9)):
        st.box("box", (1.0, .5, 1.1), (x, W - .65, z), dark, .04)
        st.box("scope", (.62, .03, .42), (x, W - .915, z + .22), st.surface("tube", (.004, .014, .010), (.010, .028, .018), (.08, .15)), .02)
        o = st.tube("pulse", [((i / 60 - .5) * .56, 0, .11 * max(0, 1 - abs(i % 20 - 10) / 2) - .02) for i in range(61)], .007, st.glow("pulse", (.25, 1, .45), 5))
        o.location = (x, W - .94, z + .20)
        for q in range(5):
            dr.ball("lamp", .030, st.glow("cl%d" % (q % 3), ((.25, 1, .4), (1, .6, .15), (1, .2, .12))[q % 3], 4), (x - .32 + q * .16, W - .92, z - .30), None, 1, 10)
    # the passenger, floating in a loose harness
    e = st.empty("float", (1.45, 1.6, 1.75))
    for f in range(0, F + 4, 4):
        t = f / fps
        e.location = (1.45 + .06 * math.sin(t * .7), 1.6, 1.75 + .13 * math.sin(t * .9))
        e.rotation_euler = (.10 * math.sin(t * .6), .16 * math.sin(t * .5) - .08, -.15 + .15 * math.sin(t * .4))
        e.keyframe_insert("location", frame=f)
        e.keyframe_insert("rotation_euler", frame=f)
    _cat(ctx, (0, 0, -.45), 0, 1.75, "tuxedo", 0, parent=e, up=.10)
    for z, w, d, y in ((.46, .300, .285, -.10), (.245, .390, .455, .13)):   # harness straps round chest and hips
        st.tube("strap", [(w * math.cos(TAU * i / 48), y + d * math.sin(TAU * i / 48), z * 1.75 - .45 + .06 * math.sin(TAU * i / 48)) for i in range(49)], .028, orange, e)
    st.lathe("buckle", [(0, 0), (.07, 0), (.07, .03), (0, .03)], brass, 24, e).location = (0, -.395, .33)
    bpy.context.scene.collection.objects[-1].rotation_euler = (math.pi / 2, 0, 0)
    for i, (x, y, z) in enumerate(((3.6, 3.6, 4.7), (-.9, 3.9, 5.0), (3.4, 3.4, .5), (-1.0, 3.6, .7))):   # tethers drifting to the walls
        s = (1 if x > 1 else -1)
        a = Vector((1.45 + s * .45, 1.7, 2.0 + (.25 if z > 2 else -.4)))
        b = Vector((x, y, z))
        o = st.tube("tether", [tuple(a), tuple(a.lerp(b, .33) + Vector((0, -.35, .42))), tuple(a.lerp(b, .66) + Vector((0, -.2, -.36))), tuple(b)], .018, orange)
    # weightless odds and ends
    pencil, crumb = st.surface("pencil", (.55, .34, .03), (.80, .55, .08), (.4, .6)), st.surface("biscuit", (.24, .12, .045), (.44, .25, .11), (.7, .9), 9, .5)
    for i in range(30):
        p = Vector((r.uniform(-2.6, 4.0), r.uniform(-.2, 3.4), r.uniform(.7, 5.4)))
        if abs(p.x - 1.45) < .9 and abs(p.z - 1.9) < 1.2 or p.x < -.2 and p.y < .8:
            continue
        if i % 5 == 0:
            o = st.tube("pencil", [(0, 0, -.17), (0, 0, 0), (0, 0, .17)], .018, pencil)
        elif i % 5 == 1:
            o = st.lathe("nut", [(.03, -.02), (.06, -.02), (.06, .02), (.03, .02), (.03, -.02)], brass, 6)
        else:
            o = st.rock("biscuit", (.05, .05, .032), crumb, i % 5, 2, .3)
        w = [r.uniform(-1, 1) for _ in range(3)]
        for f in range(0, F + 6, 6):
            t = f / fps
            o.location = p + Vector((.10 * math.sin(t * .6 + i), 0, .14 * math.sin(t * .5 + i * 2)))
            o.rotation_euler = [q * t + i for q in w]
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    st.light("AREA", (X, W - .45, Z - .2), (.6, -1, .8), 520, (.55, .78, 1), 2.8).visible_glossy = False
    st.light("AREA", (-3.8, -4.6, 4.6), (.8, 1, 1.4), 320, (1, .84, .64), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -2.4, 4.6), (1.5, 1.5, 1.8), 230, (1, .72, .46), 1.6).visible_glossy = False
    st.camera((-.4, -7.4, 2.3), (.20, 1, 2.60), ctx.move, ctx.amount, F, 30, (1.4, 1.3, 2.2), 5)
    st.grade(bloom=.42, threshold=1.0, exposure=.25)


def desert_landing(ctx):
    """Back on the sand: the nose cone under its striped parachute, a helicopter coming in low, and a small face at the hatch."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(13)
    _dunes(ctx, (.035, .150, .440), (.92, .74, .54), .80)
    white, red, dark, steel = st.surface("conewhite", (.40, .39, .36), (.64, .63, .59), (.35, .6), 1.6, .3, 12), st.surface("conered", (.36, .020, .015), (.58, .052, .038), (.35, .55), 2, .2), st.surface("conedark", (.012, .012, .014), (.040, .040, .044), (.4, .6), 4, .2), st.surface("conesteel", (.18, .18, .19), (.42, .42, .43), (.3, .45), 4, .3, metallic=.7)
    # the cone lies tilted in a scrape of sand; its hatch is open toward us
    e = st.empty("cone", (1.65, 1.5, .55))
    e.rotation_euler, e.scale = (.10, .55, .15), (1.5, 1.5, 1.5)
    st.lathe("shell", [(0, -.55), (.62, -.55), (.66, -.50), (.60, .15), (.44, .85), (.20, 1.45), (.08, 1.66), (0, 1.70)], white, 60, e)
    for z, q, m in ((-.44, .662, red), (.12, .606, dark), (.80, .462, red)):
        st.lathe("band", [(q - .03, z), (q + .004, z), (q - .012, z + .09), (q - .05, z + .09)], m, 60, e)
    st.lathe("tip", [(.115, 1.60), (.06, 1.72), (0, 1.80)], red, 30, e)
    o = st.lathe("hatch", [(0, 0), (.36, 0), (.38, .02), (.38, .10), (.31, .12), (.31, .03), (0, .03)], dark, 44, e)
    o.location, o.rotation_euler = (0, -.55, -.12), (math.pi / 2 - .10, 0, 0)
    lid = st.lathe("lid", [(0, 0), (.36, 0), (.36, .05), (.30, .08), (0, .08)], white, 44)
    lid.location, lid.rotation_euler = (.55, .15, .16), (.55, -.1, .4)
    _cat(ctx, (1.42, .50, -.06), -.12, 1.55, "tuxedo", 0, look=.12, up=.04)
    # parachute lying across the sand, lifting in the wind
    ora, whi = st.surface("chuteorange", (.52, .16, .015), (.86, .34, .045), (.75, .92), 1.2, .5, 14), st.surface("chutewhite", (.52, .50, .46), (.80, .78, .73), (.75, .92), 1.2, .5, 14)
    gores, rad, C = 20, 16, Vector((4.0, 5.6, 0))
    for part in range(2):
        v, faces = [], []
        for g in range(gores):
            if g % 2 != part:
                continue
            for a_ in range(5):
                a = TAU * (g + a_ / 4) / gores
                for q in range(rad + 1):
                    u = q / rad
                    d = 3.5 * u
                    x, y = d * math.cos(a) * 1.15, d * math.sin(a) * .85
                    z = 1.55 * math.exp(-((x + .9) ** 2 + (y - .3) ** 2) / 2.2) + .55 * abs(noise.noise(Vector((x * .6, y * .6, 2)))) + .16 * noise.noise(Vector((x * 1.7, y * 1.7, 5))) + .10 * u * math.sin(math.pi * a_ / 4)
                    v.append((x, y, .10 + z * (1 - u ** 3)))
            k = len(v) - 5 * (rad + 1)
            faces += [(k + i * (rad + 1) + q, k + (i + 1) * (rad + 1) + q, k + (i + 1) * (rad + 1) + q + 1, k + i * (rad + 1) + q + 1) for i in range(4) for q in range(rad)]
        o = st.mesh_obj("chute", v, faces, (ora, whi)[part])
        o.location = C
        o.shape_key_add(name="Basis")
        for s in range(9):
            kb = o.shape_key_add(name="s%d" % s)
            for i, p in enumerate(v):
                w = noise.noise(Vector((p[0] * .8 - s * .6, p[1] * .8, s * .5)))
                kb.data[i].co = (p[0], p[1], p[2] + .24 * w * min(1, p[2]))
            for q, val in ((s - 1, 0), (s, 1), (s + 1, 0)):
                if 0 <= q <= 8:
                    kb.value = val
                    kb.keyframe_insert("value", frame=q * F / 8)
    line = st.surface("shroud", (.42, .39, .32), (.62, .58, .50), (.8, .95))
    for i in range(9):
        a = math.pi + .7 * (i / 8 - .5) * 2
        q = C + Vector((3.7 * math.cos(a), 2.8 * math.sin(a), .12))
        s = Vector((2.9, 2.2, 1.6))
        st.tube("shroudline", [tuple(s), tuple(s.lerp(q, .5) + Vector((0, 0, -.35))), tuple(q)], .010, line)
    # the helicopter
    h = st.empty("heli", (-1.8, 13, 5.0))
    h.scale = (1.25, 1.25, 1.25)
    for f in range(0, F + 3, 3):
        t = f / fps
        h.location = (-2.1 + .22 * t, 13.5 - .55 * t, 5.7 - .20 * t + .06 * math.sin(t * 2))
        h.rotation_euler = (.10 + .02 * math.sin(t * 1.7), .04 * math.sin(t * 1.3), .55)
        h.keyframe_insert("location", frame=f)
        h.keyframe_insert("rotation_euler", frame=f)
    body = st.surface("helibody", (.045, .085, .060), (.125, .190, .140), (.35, .55), 2, .2, 12)
    glass = dr.glass("heliglass", (.60, .82, .95), .9)
    o = dr.ball("bubble", .78, glass, (0, -.55, 0), h, 1, 40)
    o.visible_shadow = False
    st.box("cabin", (1.15, 1.05, .95), (0, .35, .02), body, .18, parent=h)
    st.box("cabinfloor", (1.1, 1.8, .10), (0, -.2, -.52), body, .03, parent=h)
    for s in (-1, 1):
        dr.ball("pilot", .17, st.surface("helmet", (.40, .39, .36), (.62, .61, .57), (.3, .5)), (s * .26, -.45, .24), h, 1, 18)
        st.box("torso", (.32, .24, .45), (s * .26, -.38, -.12), dark, .08, parent=h)
        st.tube("skid", [(s * .72, -1.25, -.86), (s * .72, -1.0, -1.0), (s * .72, .2, -1.0), (s * .72, 1.0, -1.0)], .038, steel, h)
        for y in (-.6, .55):
            st.tube("strut", [(s * .45, y, -.52), (s * .62, y, -.78), (s * .72, y, -1.0)], .030, steel, h)
    for a, b in (((-.38, .28), (-.08, .12)), ((.38, .28), (.08, .12)), ((0, -.35), (0, .02))):   # lattice tail
        st.tube("boom", [(a[0], .8, a[1]), ((a[0] + b[0]) / 2, 2.4, (a[1] + b[1]) / 2 + .10), (b[0], 4.0, b[1] + .22)], .028, steel, h)
    for i in range(9):
        y = 1.0 + i * .34
        u = (y - .8) / 3.2
        c = [(-.38 + .30 * u, .28), (.38 - .30 * u, .28), (0, -.35 + .55 * u)]
        for p, q in ((0, 1), (1, 2), (2, 0)):
            st.tube("web", [(c[p][0], y, c[p][1]), ((c[p][0] + c[q][0]) / 2, y + .17, (c[p][1] + c[q][1]) / 2), (c[q][0], y + .34, c[q][1])], .014, steel, h)
    st.lathe("mastpole", [(0, .45), (.07, .45), (.05, .95), (0, .95)], steel, 20, h)
    rotor = st.empty("rotor", (0, .1, .95), h)
    for i in range(3):
        b = st.empty("b", (0, 0, 0), rotor)
        b.rotation_euler = (0, 0, TAU * i / 3)
        st.box("blade", (3.1, .16, .025), (1.6, 0, 0), dark, .008, (0, -.03, 0), b)
    tr = st.empty("tailrotor", (.10, 4.0, .34), h)
    st.box("tb", (.02, .10, .95), (0, 0, 0), dark, .005, parent=tr)
    for f in range(0, F + 1):
        rotor.rotation_euler, tr.rotation_euler = (0, 0, f * 1.23), (f * 1.9, 0, 0)
        rotor.keyframe_insert("rotation_euler", frame=f)
        tr.keyframe_insert("rotation_euler", frame=f)
    J = [(r.uniform(0, TAU), r.random(), r.uniform(.7, 1.3)) for _ in range(44)]

    def wash(i, t):                                        # sand blown out under the rotor
        a, u0, w = J[i]
        u = (u0 + t * .38) % 1
        d = .8 + 4.6 * u
        return (-1.9 + d * math.cos(a), 11.5 + .7 * d * math.sin(a), .25 + .7 * u, (.4 + 1.0 * u) * w, math.sin(math.pi * u) ** 1.2)
    sun._gas(ctx, 44, wash, 1.0, ((1, .74, .46), (.92, .68, .46)), .30, 8)
    grain = st.surface("grain", (.45, .28, .13), (.75, .52, .30), (.8, .95))
    st.motes(200, ((-5, 6), (-4, 11), (.05, 2.6)), .010, grain, F, (1.1, -.3, .05), 3)
    st.light("SUN", (-6, -3.4, 5.4), (0, 3, .5), 3.4, (1, .82, .58), .02)
    st.light("AREA", (4.8, -4.8, 4.8), (1.2, .4, .9), 230, (.62, .80, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.0), (.15, 2, 2.40), ctx.move, ctx.amount, F, 30, (1.4, .6, 1.2), 6)
    st.grade((.92, .74, .54), 22, 110, .26, .5, 1.0, .05)


def quiet_room(ctx):
    """A laboratory at night, everyone gone home: an empty cushion in the lamplight, a tag that says C 341, and the stars in the window."""
    F, r = ctx.frames, random.Random(2)
    st.world_stars(1.5, (.006, .010, .026))
    wall, trim, wood = st.surface("nightwall", (.055, .075, .085), (.105, .135, .150), (.8, .95), 1.2, .15, 10), st.surface("nighttrim", (.11, .115, .115), (.21, .215, .21), (.5, .7), 2, .2), sun._panel("bench", (.085, .046, .022), (.225, .130, .068))
    X0, X1, Z0, Z1, W = -.4, 3.0, 2.25, 5.3, 4.2
    for x, z, sx, sz in ((-4.7, 4.2, 8.6, 9.6), (7.0, 4.2, 8.0, 9.6), ((X0 + X1) / 2, Z0 / 2, X1 - X0, Z0), ((X0 + X1) / 2, 6.85, X1 - X0, 3.1)):
        st.box("wall", (sx, .2, sz), (x, W, z), wall, 0)
    for x, z, sx, sz in (((X0 + X1) / 2, Z0, X1 - X0 + .35, .16), ((X0 + X1) / 2, Z1, X1 - X0 + .35, .16), (X0, 3.8, .16, 3.2), (X1, 3.8, .16, 3.2), ((X0 + X1) / 2, 3.8, .08, 3.0), ((X0 + X1) / 2, 4.1, X1 - X0, .08)):
        st.box("sash", (sx, .22, sz), (x, W - .06, z), trim, .015)
    st.box("floor", (18, 16, .1), (0, 0, -.05), dr.blocks("nighttile", (.10, .11, .115), (.175, .19, .195), (.04, .045, .048), (1.5, 1.5, 1.5), 1.0, .15, (.2, .4)), 0)
    moon = dr.ball("moon", 1.5, st.glow("moonglow", (.92, .95, 1), 1.5), (2.35, 26, 12.2), None, 1, 48)
    roof = st.surface("roofs", (.006, .008, .013), (.016, .020, .030), (.8, .95))
    for i in range(14):                                    # Paris rooftops outside
        x, w, h = -6 + i * 1.5, r.uniform(1.2, 1.9), r.uniform(2.6, 4.3)
        st.box("house", (w, 1, h), (x, 16 + r.uniform(-1, 1), h / 2), roof, 0)
        st.box("chimney", (.16, .16, .6), (x + r.uniform(-.4, .4), 16, h + .3), roof, 0)
        if i % 3 == 0:
            st.box("lit", (.18, .02, .26), (x, 14.6, h - .7), st.glow("farwindow", (1, .66, .30), 2.4), 0)
    X, Y, T = 1.45, 1.6, 1.15
    st.box("bench", (4.4, 1.5, .12), (X, Y, T - .06), wood, .03)
    for x in (-.55, 3.45):
        st.box("side", (.12, 1.35, T - .1), (x, Y, (T - .1) / 2), wood, .02)
    st.box("shelf", (4.0, 1.2, .07), (X, Y, .36), wood, .02)
    # an empty cushion, still pressed in the middle
    cloth, blanket = st.surface("cushion", (.17, .050, .040), (.33, .115, .090), (.85, .97), 3, .5, 40), st.surface("blanket", (.30, .275, .22), (.50, .47, .39), (.9, 1), 5, .6, 40)
    v, nr, na = [(0, 0, .13)], 14, 60
    for i in range(1, nr + 1):
        u = i / nr
        z = .07 + .15 * math.exp(-((u - .74) / .17) ** 2) - .16 * max(0, u - .84) / .16
        for a in range(na):
            q = TAU * a / na
            v.append((.92 * u * math.cos(q), .62 * u * math.sin(q), z + .020 * noise.noise(Vector((u * 5 * math.cos(q), u * 5 * math.sin(q), 1)))))
    f = [(0, 1 + a, 1 + (a + 1) % na) for a in range(na)] + [(1 + (i - 1) * na + a, 1 + i * na + a, 1 + i * na + (a + 1) % na, 1 + (i - 1) * na + (a + 1) % na) for i in range(1, nr) for a in range(na)]
    cu = st.mesh_obj("cushion", v, f, cloth)
    cu.location, cu.rotation_euler = (X - .15, Y - .05, T + .06), (.16, 0, 0)
    hair = st.surface("hairs", (.02, .02, .02), (.05, .05, .05))
    for i in range(16):                                    # a few black hairs left behind
        x, y, a = X - .15 + r.gauss(0, .22), Y - .10 + r.gauss(0, .14), r.uniform(0, 6)
        st.tube("hair", [(x, y, T + .095), (x + .05 * math.cos(a), y + .05 * math.sin(a), T + .115), (x + .10 * math.cos(a + .5), y + .10 * math.sin(a + .5), T + .095)], .0016, hair)
    # her tag on its ribbon
    red, brass = st.surface("tagribbon", (.34, .018, .014), (.56, .046, .034), (.6, .8)), st.surface("tagbrass", (.50, .33, .11), (.74, .53, .22), (.45, .6), 5, .1)
    tx, ty = X + .30, Y - .76
    st.tube("ribbon", [(tx - .45, ty + .35, T + .02), (tx - .50, ty + .10, T + .015), (tx - .25, ty + .12, T + .02), (tx - .05, ty + .02, T + .02)], .018, red)
    tag = st.empty("tag", (tx + .10, ty + .02, T + .27))
    tag.rotation_euler, tag.scale = (-.30, 0, -.06), (1.75, 1.75, 1.75)
    o = st.lathe("disc", [(0, -.015), (.185, -.015), (.200, -.005), (.200, .010), (.180, .018), (0, .018)], brass, 48, tag)
    o.rotation_euler, o.scale = (math.pi / 2, 0, 0), (1.25, .82, 1)
    wow._text("C 341", .135, st.surface("engrave", (.020, .010, .005), (.045, .024, .012), (.6, .8)), (0, -.021, 0), (math.pi / 2, 0, 0), tag, extrude=.002)
    # a bowl, a lamp, a small vase
    enamel = st.surface("enamel", (.48, .49, .47), (.68, .69, .66), (.12, .25), 3, .1)
    st.lathe("bowl", [(0, .02), (.13, .02), (.20, .12), (.215, .12), (.15, 0), (0, 0)], enamel, 40).location = (X + 1.05, Y - .30, T)
    steel = st.surface("lampsteel", (.020, .050, .045), (.055, .110, .098), (.3, .5), 3, .2)
    lx, ly = X - 1.35, Y + .30
    st.lathe("base", [(0, 0), (.20, 0), (.20, .04), (.04, .07), (0, .07)], steel, 36).location = (lx, ly, T)
    st.tube("neck", [(lx, ly, T + .05), (lx - .06, ly, T + .60), (lx + .10, ly, T + 1.10), (lx + .42, ly - .05, T + 1.22)], .024, steel)
    s = st.lathe("shade", [(.05, .16), (.10, .14), (.24, -.08), (.23, -.09), (.09, .12), (.05, .14)], steel, 40)
    s.location, s.rotation_euler = (lx + .52, ly - .07, T + 1.14), (0, -.35, 0)
    dr.ball("bulb", .07, st.glow("bulb", (1, .76, .44), 9), (lx + .54, ly - .07, T + 1.08), None, 1, 16)
    st.light("SPOT", (lx + .56, ly - .10, T + 1.05), (X - .05, Y - .2, T), 420, (1, .72, .42), .10, 105, .8)
    st.lathe("vase", [(0, 0), (.09, 0), (.12, .12), (.05, .28), (.065, .34), (.05, .34), (.035, .28), (0, .05)], enamel, 32).location = (X + 1.55, Y + .22, T)
    stem, bloom = st.surface("stem", (.02, .05, .02), (.05, .11, .04), (.7, .9)), st.surface("bloom", (.46, .52, .66), (.72, .78, .90), (.6, .8), 6, .4)
    for i in range(3):
        a = -.7 + .7 * i
        p = (X + 1.55 + .22 * math.sin(a), Y + .20, T + .72 + .06 * (i == 1))
        st.tube("stem", [(X + 1.55, Y + .22, T + .25), (X + 1.55 + .08 * math.sin(a), Y + .21, T + .5), p], .008, stem)
        for q in range(7):
            b = TAU * q / 7
            dr.ball("petal", .036, bloom, (p[0] + .045 * math.cos(b), p[1] - .01, p[2] + .045 * math.sin(b)), None, 1, 10)
        dr.ball("centre", .026, st.surface("pollen", (.50, .34, .04), (.76, .56, .10), (.7, .9)), (p[0], p[1] - .035, p[2]), None, 1, 10)
    st.box("folded", (.75, .55, .10), (X - 1.25, Y - .30, T + .05), blanket, .04, (0, 0, .15))
    st.motes(90, ((-3, 4), (-2, 4), (.8, 5)), .007, st.glow("dust", (.80, .86, 1), .9), F, (.05, 0, -.05), 5)
    st.light("AREA", ((X0 + X1) / 2, W - .3, 4.0), (.2, -2.2, 0), 260, (.46, .64, 1), 2.8).visible_glossy = False
    st.light("AREA", (-3.8, -4.6, 4.6), (.4, .4, .9), 170, (.80, .84, 1), 2.6).visible_glossy = False
    st.light("AREA", (4.4, -2.8, 3.8), (X, Y, 1.2), 90, (1, .72, .46), 1.6).visible_glossy = False
    st.camera((-.4, -6.9, 2.4), (.20, 1, 2.40), ctx.move, ctx.amount, F, 31, (1.4, 1.2, 1.4), 4)
    st.grade(bloom=.40, threshold=1.0, exposure=.55)


def cat_stamps(ctx):
    """A stamp collector's desk, giant-sized: bright stamps with a space cat on them, and every one has her name wrong."""
    F, r = ctx.frames, random.Random(1992)
    st.world_color((.030, .025, .020), 1)
    st.box("desk", (26, 26, .1), (0, 6, -.05), sun._panel("deskwood", (.060, .030, .014), (.175, .095, .048)), 0)
    st.box("back", (26, .2, 14), (0, 12, 7), st.surface("studywall", (.050, .070, .062), (.105, .135, .120), (.85, .95), .8, .2, 10), 0)
    felt = st.surface("album", (.018, .030, .045), (.048, .072, .100), (.85, .97), 5, .5, 40)
    page = st.surface("albumpage", (.44, .41, .33), (.60, .57, .48), (.85, .95), 1.5, .2, 20)
    st.box("album", (8.2, .5, 6.3), (1.5, 6.0, 2.95), felt, .08, (-.16, 0, 0))
    st.box("page", (7.7, .06, 5.8), (1.5, 5.72, 2.95), page, .02, (-.16, 0, 0))
    paper, black = st.surface("stamppaper", (.62, .60, .54), (.80, .78, .72), (.8, .95), 2, .15, 30), st.surface("stampblack", (.008, .008, .010), (.022, .022, .026), (.6, .8))
    flat = {k: st.surface("ink_" + k, tuple(q * .82 for q in c), c, (.7, .9), 3, .05) for k, c in dict(night=(.030, .055, .20), sky=(.10, .34, .56), sun=(.86, .54, .08), red=(.62, .07, .045), sand=(.74, .47, .20), green=(.05, .30, .20), cream=(.80, .76, .66), pink=(.80, .36, .34)).items()}

    def stamp(loc, rot, w, h, bg, art, price):
        e = st.empty("stamp", loc)
        e.rotation_euler = rot
        n, m, rim = round(w / .16), round(h / .16), []
        for a, b, k in (((-w / 2, -h / 2), (w / 2, -h / 2), n), ((w / 2, -h / 2), (w / 2, h / 2), m), ((w / 2, h / 2), (-w / 2, h / 2), n), ((-w / 2, h / 2), (-w / 2, -h / 2), m)):
            d, s = ((b[0] - a[0]) / k, (b[1] - a[1]) / k), 1 / math.hypot(b[0] - a[0], b[1] - a[1])
            nx, ny = -(b[1] - a[1]) * s, (b[0] - a[0]) * s
            for i in range(k):                             # perforated edge
                for u in range(6):
                    t = i + u / 6
                    q = .042 * max(0, math.sin(math.pi * ((t % 1) - .2) / .6)) if .2 < t % 1 < .8 else 0
                    rim.append((a[0] + d[0] * t + nx * q, 0, a[1] + d[1] * t + ny * q))
        o = st.mesh_obj("stamp", rim, [tuple(range(len(rim)))], paper, False, e)
        o.modifiers.new("t", "SOLIDIFY").thickness = .03
        L = lambda i: -.030 - .010 * i                     # printed layers, back to front
        plate = lambda name, pts, i, mat: st.mesh_obj(name, [(x, L(i), z) for x, z in pts], [tuple(range(len(pts)))], mat, False, e)
        disc = lambda x, z, q, i, mat, sx=1.0: plate("disc", [(x + q * sx * math.cos(TAU * k / 40), z + q * math.sin(TAU * k / 40)) for k in range(40)], i, mat)
        W, H = w / 2 - .13, h / 2 - .13
        plate("ground", [(-W, -H), (W, -H), (W, H), (-W, H)], 0, flat[bg])
        if art == "cat":                                   # her portrait in a space helmet
            disc(0, .10 * h, .40 * w, 1, flat["cream"])
            disc(0, .10 * h, .365 * w, 2, flat["sky"])
            q = .22 * w
            disc(0, .06 * h, q, 3, black, 1.10)
            for s in (-1, 1):
                plate("ear", [(s * q * .25, .06 * h + q * .80), (s * q * 1.02, .06 * h + q * .35), (s * q * .92, .06 * h + q * 1.55)], 3, black)
                plate("inear", [(s * q * .48, .06 * h + q * .85), (s * q * .88, .06 * h + q * .62), (s * q * .83, .06 * h + q * 1.25)], 4, flat["pink"])
                disc(s * q * .42, .06 * h + q * .18, q * .23, 4, flat["sun"])
                disc(s * q * .42, .06 * h + q * .18, q * .19, 5, black, .45)
            disc(0, .06 * h - q * .38, q * .38, 4, flat["cream"], 1.2)
            plate("nose", [(-q * .12, .06 * h - q * .16), (q * .12, .06 * h - q * .16), (0, .06 * h - q * .32)], 5, flat["pink"])
        elif art == "rocket":
            disc(.22 * w, .24 * h, .15 * w, 1, flat["sun"])
            plate("dune", [(-W, -H), (W, -H), (W, -.22 * h), (.1 * w, -.14 * h), (-.2 * w, -.25 * h), (-W, -.17 * h)], 1, flat["sand"])
            plate("flame", [(-.10 * w, -.10 * h), (.02 * w, -.10 * h), (-.04 * w, -.31 * h)], 2, flat["sun"])
            plate("body", [(-.11 * w, -.10 * h), (.03 * w, -.10 * h), (.03 * w, .22 * h), (-.04 * w, .37 * h), (-.11 * w, .22 * h)], 3, flat["cream"])
            plate("fin", [(-.11 * w, -.02 * h), (-.21 * w, -.15 * h), (-.11 * w, -.10 * h)], 3, flat["red"])
            plate("fin", [(.03 * w, -.02 * h), (.13 * w, -.15 * h), (.03 * w, -.10 * h)], 3, flat["red"])
            disc(-.04 * w, .14 * h, .045 * w, 4, black)
        else:                                              # Earth and stars
            disc(.05 * w, -.40 * h, .52 * w, 1, flat["sky"])
            disc(-.10 * w, -.26 * h, .16 * w, 2, flat["green"], 1.5)
            for i in range(9):
                disc(W * .85 * math.sin(i * 2.4), .05 * h + .30 * h * abs(math.sin(i * 1.7)), .018 * w, 1, flat["cream"])
            q = .11 * w
            disc(-.02 * w, .16 * h, q, 3, black)
            for s in (-1, 1):
                plate("ear", [(-.02 * w + s * q * .2, .16 * h + q * .8), (-.02 * w + s * q, .16 * h + q * .3), (-.02 * w + s * q * .9, .16 * h + q * 1.5)], 3, black)
                disc(-.02 * w + s * q * .4, .16 * h + q * .15, q * .2, 4, flat["sun"])
        plate("ribbon", [(-W, -H), (W, -H), (W, -H + .19 * h), (-W, -H + .19 * h)], 6, flat["red"] if bg != "red" else flat["night"])
        wow._text("FELIX", .135 * h, flat["cream"], (0, L(7), -H + .095 * h), parent=e, extrude=.002)
        wow._text(price, .085 * h, flat["cream"], (-W + .17 * w, L(7), H - .075 * h), parent=e, extrude=.002)
        return e
    tilt = -.16
    stamp((1.15, 5.52, 3.45), (tilt, 0, 0), 2.35, 3.0, "night", "cat", "1963")
    stamp((3.65, 5.70, 4.35), (tilt, .03, 0), 1.75, 2.2, "sky", "rocket", "50")
    stamp((3.70, 5.32, 1.85), (tilt, -.04, 0), 1.75, 2.2, "red", "earth", "25")
    stamp((-1.05, 5.72, 4.75), (tilt, -.03, 0), 1.55, 1.95, "green", "rocket", "10")
    stamp((1.95, 1.35, .10), (-math.pi / 2 + .10, 0, .25), 1.35, 1.7, "sky", "cat", "75")
    # brass magnifier leaning on the page, tweezers, ink pad and postmark
    brass, wood, steel = st.bronze("lensbrass", .02, 6), sun._panel("handle", (.045, .018, .010), (.130, .060, .032)), st.surface("tweezersteel", (.30, .30, .31), (.60, .60, .61), (.12, .25), 6, .1, metallic=1)
    m = st.empty("lens", (3.35, 2.75, 1.15))
    m.rotation_euler = (-.38, .60, -.2)
    st.lathe("ring", [(.78, -.07), (.88, -.07), (.88, .07), (.78, .07), (.78, -.07)], brass, 64, m).rotation_euler = (math.pi / 2, 0, 0)
    g = st.lathe("glass", [(0, -.05), (.4, -.035), (.79, 0), (.4, .035), (0, .05)], dr.glass("lens", (.85, .95, 1), .7), 56, m)
    g.rotation_euler, g.visible_shadow = (math.pi / 2, 0, 0), False
    st.tube("neck", [(0, 0, -.86), (0, 0, -1.0), (0, 0, -1.12)], .055, brass, m)
    st.lathe("grip", [(0, -2.2), (.09, -2.18), (.12, -1.9), (.085, -1.5), (.10, -1.15), (0, -1.10)], wood, 30, m)
    for s in (-1, 1):
        st.tube("tweezer", [(.05 + s * .010, 2.6, .05), (-.40 + s * .07, 2.0, .08), (-.62 + s * .02, 1.45, .04)], .022, steel)
    st.lathe("inkpad", [(0, 0), (.55, 0), (.55, .16), (.50, .18), (.48, .13), (0, .13)], st.surface("inktin", (.11, .020, .018), (.24, .055, .045), (.25, .45), 3, .2), 48).location = (-2.7, 3.4, 0)
    st.lathe("postmark", [(0, 0), (.27, 0), (.27, .16), (.10, .24), (.075, .55), (.17, .85), (.15, 1.05), (0, 1.12)], wood, 40).location = (-2.65, 3.4, .14)
    for i in range(7):                                     # a loose stack of envelopes
        st.box("envelope", (2.0, 1.3, .035), (-3.4 + .05 * i, 5.0 - .04 * i, .03 + i * .042), (page, paper)[i % 2], .005, (0, 0, .12 * i - .3))
    st.motes(100, ((-3, 5), (-3, 5), (.5, 6)), .008, st.glow("dust", (1, .84, .58), 1.6), F, (.08, 0, -.05), 5)
    st.light("AREA", (-2.8, -1.0, 7.0), (1.5, 5, 3), 640, (1, .82, .58), 2.4).visible_glossy = False
    st.light("AREA", (-3.8, -5.2, 4.4), (.4, .6, .8), 270, (1, .84, .64), 2.6).visible_glossy = False
    st.light("AREA", (5.4, .4, 5.0), (2, 4, 2.4), 270, (.58, .78, 1), 2.4).visible_glossy = False
    st.camera((-.4, -7.6, 2.4), (.22, 1, 2.65), ctx.move, ctx.amount, F, 30, (1.2, 5, 3.0), 6)
    st.grade(bloom=.30, threshold=1.0, exposure=.22)


def cat_statue(ctx):
    """The hall where she is remembered: a bronze cat sitting on top of the world, looking up at the stars."""
    F, r = ctx.frames, random.Random(2019)
    st.world_stars(2.4, (.010, .016, .045))
    stone, dark, gold = st.surface("hallstone", (.105, .110, .120), (.215, .225, .240), (.10, .25), 1.1, .1, 14), st.surface("mullion", (.022, .025, .030), (.065, .072, .082), (.35, .55), 3, .2, metallic=.4), st.glow("goldletters", (1, .68, .26), 1.5)
    st.box("floor", (22, 22, .1), (0, 4, -.05), stone, 0)
    for i in range(11):                                    # a glass wall onto the night
        x = -6.6 + i * 1.45
        st.box("mullion", (.10, .30, 10), (x, 8.4, 5), dark, .01)
    for z in (.1, 2.7, 5.3, 7.9):
        st.box("transom", (16, .22, .10), (0, 8.4, z), dark, .01)
    hill = st.surface("nighthill", (.006, .010, .016), (.018, .026, .036), (.9, 1))
    st.terrain("outside", 80, 60, lambda x, y: -.4 + 1.6 * max(0, noise.noise(Vector((x * .07, y * .07, 4)))) * st.smooth((y - 16) / 14), hill, (0, 54))
    for i in range(60):
        x, y = r.uniform(-22, 24), r.uniform(24, 60)
        dr.ball("citylight", r.uniform(.03, .075), st.glow("citylight%d" % (i % 3), ((1, .66, .30), (1, .82, .56), (.7, .84, 1))[i % 3], 5), (x, y, r.uniform(.1, 1.2)), None, 1, 8)
    X, Y = 1.35, 3.0
    st.lathe("step", [(0, 0), (1.55, 0), (1.55, .16), (1.50, .20), (0, .20)], dark, 72).location = (X, Y, 0)
    st.lathe("plinth", [(0, .20), (.92, .20), (.95, .24), (.88, .34), (.82, 1.15), (.90, 1.25), (.90, 1.32), (0, 1.32)], stone, 72).location = (X, Y, 0)
    e = st.empty("plaque", (X, Y - .865, .76))
    st.box("plate", (.98, .04, .46), (0, 0, 0), st.bronze("plaquebrass", .05, 5), .015, (-.075, 0, 0), e)
    ink = st.surface("engraving", (.035, .018, .008), (.070, .038, .018), (.5, .7))
    wow._text("FÉLICETTE", .125, ink, (0, -.026, .085), (math.pi / 2 - .075, 0, 0), e, extrude=.003)
    wow._text("FIRST CAT IN SPACE", .058, ink, (0, -.030, -.055), (math.pi / 2 - .075, 0, 0), e, extrude=.002)
    wow._text("1963", .070, ink, (0, -.036, -.150), (math.pi / 2 - .075, 0, 0), e, extrude=.002)
    br = st.surface("statuebronze", (.20, .100, .038), (.46, .255, .105), (.34, .52), 3.5, .35, 30, metallic=.75)
    R, C = .92, Vector((X, Y, 2.16))
    m, n, b = st.material("globebronze")                   # continents raised on the globe
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    land = n.add("ShaderNodeMapRange", {"Value": n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.9, "Detail": 9, "Roughness": .55}).outputs[0], "From Min": .50, "From Max": .53}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: land, 6: (.105, .050, .020, 1), 7: (.62, .34, .125, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = .7
    n.link(n.math("SUBTRACT", .50, n.math("MULTIPLY", land, .16)), b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": land, "Strength": .8, "Distance": .05}).outputs[0], b.inputs["Normal"])
    dr.ball("globe", R, m, C, None, 1, 72)
    for i in range(6):                                     # meridians
        a = math.pi * i / 6
        st.tube("meridian", [(C.x + (R + .004) * math.sin(TAU * q / 60) * math.cos(a), C.y + (R + .004) * math.sin(TAU * q / 60) * math.sin(a), C.z + (R + .004) * math.cos(TAU * q / 60)) for q in range(61)], .007, br)
    _cat(None, (X, Y + .05, C.z + R - .055), .22, 2.05, "tuxedo", 0, br, look=.20, up=.38)
    # visitors, a rope, flowers
    M = sun._folk()
    for i, (x, y, a, k) in enumerate(((3.55, 2.3, -1.9, 1.05), (4.25, 3.2, -1.6, .72), (-2.7, 5.4, 2.0, 1.05), (-1.9, 5.9, 2.2, 1.0))):
        g, _ = sun._man((x, y, 0), a, M["coat"][i % 3], M["pants"], M["skin"], M["hat"], k, ((.35, .4), (2.1, .7)) if i == 1 else ((.4, .9), (.3, .4)))
        for o in list(g.children):
            if o.name.startswith("hat"):
                bpy.data.objects.remove(o)
        c = dr.ball("hair", .136, st.surface("vh%d" % i, *(((.020, .013, .009), (.07, .045, .03)), ((.20, .11, .045), (.40, .25, .12)), ((.09, .05, .025), (.22, .13, .07)), ((.14, .13, .12), (.36, .34, .32)))[i], (.6, .85), 10, .8), (0, .014, 1.75), g, 1, 20)
        c.scale = (1.0, 1.02, .86)
        dr.swing(g, ctx, .04, 1.0, i, 2, base=a)
    chrome, rope = st.surface("postchrome", (.45, .42, .36), (.76, .70, .58), (.08, .16), 5, 0, metallic=1), st.surface("velvetrope", (.18, .010, .014), (.36, .030, .034), (.8, .95), 6, .4)
    P = [(X - 1.75, Y - .55), (X - .85, Y - 1.65), (X + .85, Y - 1.65), (X + 1.75, Y - .55)]
    for x, y in P:
        st.lathe("post", [(0, 0), (.17, 0), (.17, .03), (.035, .06), (.030, .82), (.055, .86), (.045, .93), (0, .95)], chrome, 32).location = (x, y, 0)
    for i in (0, 2):
        a, b_ = Vector((*P[i], .82)), Vector((*P[i + 1], .82))
        st.tube("rope", [tuple(a.lerp(b_, u) - Vector((0, 0, .85 * u * (1 - u)))) for u in [q / 12 for q in range(13)]], .026, rope)
    stem, petals = st.surface("stem", (.02, .06, .02), (.05, .13, .045), (.7, .9)), [st.surface("petal%d" % i, a, b, (.6, .8), 6, .3) for i, (a, b) in enumerate((((.55, .20, .10), (.85, .42, .22)), ((.62, .58, .50), (.86, .83, .76)), ((.48, .10, .20), (.78, .26, .38))))]
    for i in range(17):
        x, y = X - .45 + r.gauss(0, .30), Y - 1.30 + r.gauss(0, .08)
        z = .10 + .12 * r.random()
        st.tube("stem", [(x + r.uniform(-.2, .2), y + .28, .03), (x, y + .1, z * .7), (x, y, z)], .008, stem)
        for q in range(6):
            a = TAU * q / 6
            dr.ball("petal", .030, petals[i % 3], (x + .034 * math.cos(a), y - .02, z + .034 * math.sin(a)), None, 1, 8)
    st.motes(120, ((-4, 5), (-2, 7), (.6, 6)), .007, st.glow("dust", (1, .86, .62), 1.5), F, (.05, 0, .05), 5)
    st.light("SPOT", (X - 2.6, Y - 4.0, 7.2), (X, Y, 3.4), 1500, (1, .82, .56), .3, 34, .6)
    st.light("SPOT", (X + 3.0, Y + 3.2, 6.6), (X, Y, 3.6), 1300, (.52, .72, 1), .4, 40, .6)
    st.light("AREA", (X - 1.6, Y - 3.6, 4.6), (X, Y, 3.5), 380, (1, .84, .62), 1.8).visible_glossy = False
    st.light("AREA", (-3.8, -4.8, 4.8), (.4, .6, 1), 270, (1, .86, .68), 2.6).visible_glossy = False
    st.camera((-.5, -8.0, 1.95), (.18, 2, 2.75), ctx.move, ctx.amount, F, 30, (X, Y - .5, 3.2), 5)
    st.grade(bloom=.40, threshold=1.0, exposure=.30)


ALL = (cat_training, rocket_launch, space_capsule, desert_landing, quiet_room, cat_stamps, cat_statue)
LAB = ((1, .88, .70), (.70, .88, 1), .9)
DAWN = ((1, .78, .54), (.60, .78, 1), .9)
SPACE = ((1, .84, .66), (.50, .74, 1), 1.0)
NIGHT = ((.86, .88, 1), (.46, .64, 1), 1.0)
SETS = {
    "cat_training": dict(hero=(1.2, .6, 1.5), at=(-1.10, -2.2, 0), scale=.80, yaw=30, look=(1.2, .6, 1.5), outfit="none", act="amazed", cam=((-.4, -7.6, 2.3), (.20, 1, 2.35), 30), calm=.35, front=dict(at=(-.8, -2.8, 0), yaw=0), light=LAB),
    "rocket_launch": dict(hero=(1.5, 6, 3.0), at=(-1.10, -2.6, None), scale=.80, yaw=26, look=(1.4, 5, 3.6), outfit="none", act="amazed", cam=((-.5, -8.4, 2.0), (.18, 2, 2.95), 29), calm=.35, front=dict(at=(-.85, -3.2, None), yaw=0), light=DAWN),
    "space_capsule": dict(hero=(1.45, 1.6, 2.3), at=(-1.05, -1.9, .35), scale=.80, yaw=30, look=(1.4, 1.4, 2.5), outfit="none", act="amazed", cam=((-.4, -7.4, 2.3), (.20, 1, 2.60), 30), calm=.35, front=dict(at=(-.8, -2.6, .35), yaw=0), light=SPACE),
    "desert_landing": dict(hero=(1.4, .6, 1.3), at=(-1.10, -2.5, None), scale=.80, yaw=30, look=(1.4, .6, 1.4), outfit="none", act="amazed", cam=((-.5, -8.2, 2.0), (.15, 2, 2.40), 30), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=DAWN),
    "quiet_room": dict(hero=(1.3, 1.4, 1.4), at=(-1.05, -1.8, 0), scale=.80, yaw=36, look=(1.2, 1.4, 1.3), outfit="none", act="lean_in", cam=((-.4, -6.9, 2.4), (.20, 1, 2.40), 31), calm=.25, front=dict(at=(-.8, -2.4, 0), yaw=0), light=NIGHT),
    "cat_stamps": dict(hero=(1.2, 5.4, 3.3), at=(-1.10, -2.2, 0), scale=.80, yaw=26, look=(1.2, 4, 3.0), outfit="none", act="point", cam=((-.4, -7.6, 2.4), (.22, 1, 2.65), 30), calm=.35, front=dict(at=(-.8, -2.8, 0), yaw=0), light=LAB),
    "cat_statue": dict(hero=(1.35, 2.8, 3.4), at=(-1.10, -2.4, 0), scale=.80, yaw=28, look=(1.3, 2.6, 3.8), outfit="none", act="amazed", cam=((-.5, -8.0, 1.95), (.18, 2, 2.75), 30), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=SPACE),
}
