"""Wojtek the soldier bear: an orphan cub in Iran, the camp, the harbour desk, the guns under Monte Cassino, and Edinburgh Zoo."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_astrocat as ac
import scenes_ghost as gs
import scenes_hoax as hoax
import scenes_race as race
import scenes_sky as sky
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau


def _get(name, *a, **k):
    return bpy.data.materials.get(name) or st.surface(name, *a, **k)


def _arm(g, at, s, fur, pad, rot, bend, k=1.0):
    """A thick foreleg on a shoulder that can move."""
    a = st.empty("bearshoulder", at, g)
    a.rotation_euler = rot
    v, f = [], []
    ac._limb(v, f, [(0, 0, .04), (0, 0, -.16 * k), (0, 0, -.32 * k)], [.135 * k, .115 * k, .100 * k])
    hoax._skin("upperarm", v, f, fur, a, .018, 5)
    e = st.empty("bearelbow", (0, 0, -.32 * k), a)
    e.rotation_euler = (bend, 0, 0)
    v, f = [], []
    ac._limb(v, f, [(0, 0, .03), (0, 0, -.16 * k), (0, 0, -.30 * k)], [.102 * k, .092 * k, .100 * k])
    ac._blob(v, f, (0, -.03 * k, -.35 * k), (.105 * k, .115 * k, .072 * k))
    hoax._skin("forearm", v, f, fur, e, .018, 5)
    claw = _get("bearclaw", (.030, .024, .020), (.110, .092, .075), (.25, .4))
    for i in range(5):
        x = (i - 2) * .040 * k
        st.tube("claw", [(x, -.115 * k, -.365 * k), (x, -.155 * k, -.385 * k), (x, -.175 * k, -.415 * k)], .012 * k, claw, e, lambda u: 1.15 - .9 * u)
    return a, e


def _bear(ctx, loc, yaw, k=1.0, pose="stand", arms=None, seed=0, nod=.10, tilt=0.0):
    """A Syrian brown bear with sandy fur, pale muzzle and round ears. pose: stand (upright), sit, or cub (a sitting baby)."""
    cub = pose == "cub"
    B, L = ac._blob, ac._limb
    g = st.empty("bear", loc)
    g.scale, g.rotation_euler = (k, k, k), (0, 0, yaw)
    fur = bpy.data.materials.get("bearfur") or hoax._fur("bearfur", (.120, .058, .024), (.360, .205, .098), .55)
    pale = bpy.data.materials.get("bearmuzzle") or hoax._fur("bearmuzzle", (.260, .160, .085), (.560, .390, .245), .7)
    pad = _get("bearpad", (.018, .012, .010), (.060, .042, .034), (.45, .65), 6, .5)
    up = .92 if pose == "stand" else .30                   # height of the hips
    v, f = [], []
    B(v, f, (0, .02, up + .10), (.345, .315, .300))
    B(v, f, (0, -.02, up + .40), (.335, .300, .320))
    B(v, f, (0, -.01, up + .68), (.300, .255, .240))
    B(v, f, (0, .05, up + .84), (.215, .195, .170))
    for s in (-1, 1):
        B(v, f, (s * .215, -.01, up + .72), (.135, .145, .150))
        if pose == "stand":
            L(v, f, [(s * .185, .02, up + .04), (s * .205, -.05, .52), (s * .205, .02, .16)], [.215, .160, .118])
            B(v, f, (s * .205, -.08, .075), (.112, .205, .078))
        else:
            L(v, f, [(s * .20, .0, .22), (s * .30, -.30, .24), (s * .30, -.54, .12)], [.200, .145, .100])
            B(v, f, (s * .30, -.60, .16), (.098, .082, .145))
    hoax._skin("bearbody", v, f, fur, g, .024, 7)
    if pose != "stand":
        for s in (-1, 1):                                  # soles
            dr.ball("sole", .062, pad, (s * .30, -.672, .145), g, 1.25, 18).scale = (1, .28, 1.2)
            for i in range(4):
                dr.ball("toe", .020, pad, (s * .30 + (i - 1.5) * .042, -.668, .262 - .010 * abs(i - 1.5)), g, 1, 12).scale = (1, .4, 1)
    else:
        claw = _get("bearclaw", (.030, .024, .020), (.110, .092, .075), (.25, .4))
        for s in (-1, 1):
            for i in range(5):
                x = s * .205 + (i - 2) * .040
                st.tube("claw", [(x, -.27, .07), (x, -.315, .06), (x, -.34, .025)], .012, claw, g, lambda u: 1.15 - .9 * u)
    # head
    hk = 1.42 if cub else 1.0
    h = st.empty("bearneck", (0, -.03, up + .92), g)
    H = st.empty("bearhead", (0, 0, 0), h)
    H.scale = (hk,) * 3
    v, f = [], []
    L(v, f, [(0, .05, -.10), (0, -.01, .08), (0, -.03, .16)], [.205, .180, .165])
    B(v, f, (0, -.05, .215), (.200, .190, .175))
    for s in (-1, 1):
        B(v, f, (s * .115, -.075, .165), (.095, .115, .095))
        B(v, f, (s * .158, .015, .362), (.066, .036, .070))
    hoax._skin("headfur", v, f, fur, H, .016, 6)
    for s in (-1, 1):
        dr.ball("innerear", .038, pale, (s * .158, -.018, .362), H, 1.05, 16).scale = (1, .35, 1.05)
    v, f = [], []
    L(v, f, [(0, -.17, .175), (0, -.27, .150), (0, -.335, .140)], [.108, .086, .070])
    hoax._skin("muzzle", v, f, pale, H, .013, 5)
    nose = _get("bearnose", (.004, .003, .003), (.018, .014, .013), (.12, .25), 5, .4)
    dr.ball("nose", .046, nose, (0, -.392, .178), H, .72, 20)
    st.tube("lip", [(0, -.405, .155), (0, -.405, .125), (0, -.395, .105)], .0065, nose, H)
    for s in (-1, 1):
        st.tube("lip", [(0, -.398, .108), (s * .040, -.372, .092), (s * .070, -.325, .100)], .0065, nose, H)
    hoax._eyes(H, -.212, .252, .078, .0215)
    for f_ in range(0, ctx.frames + 3, 3):
        t = f_ / ctx.fps
        h.rotation_euler = (.06 + nod * .6 * math.sin(t * 1.4 + seed), tilt + .06 * math.sin(t * .9 + seed), nod * 1.6 * math.sin(t * .7 + seed))
        h.keyframe_insert("rotation_euler", frame=f_)
    A = []
    rest = arms or (((-.35, -.18), -.55), ((-.35, .18), -.55))
    for s, (r_, bend) in zip((-1, 1), rest):
        A.append(_arm(g, (s * .275, -.02, up + .74), s, fur, pad, (r_[0], r_[1], 0), bend, .82 if cub else 1.0))
    return g, h, A


def _soldier(loc, yaw, i=0, k=1.06, arms=((.4, .6), (.4, .6)), head="beret", sit=False):
    """A Polish soldier in British battledress."""
    M = sun._folk()
    khaki = _get("battledress%d" % (i % 2), *(((.105, .080, .042), (.245, .195, .112)) if i % 2 else ((.085, .072, .044), (.215, .185, .120))), (.85, .97), 5, .7, 30)
    skin = _get("solskin%d" % (i % 3), *(((.33, .175, .11), (.55, .33, .225)), ((.28, .145, .09), (.48, .285, .19)), ((.36, .20, .135), (.60, .38, .27)))[i % 3], (.5, .7), 5, .1)
    g, h = sun._man(loc, yaw, khaki, khaki, skin, _get("solboot", (.012, .009, .007), (.040, .030, .024), (.35, .55)), k, arms, None)
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o, do_unlink=True)
        elif sit and o.name.startswith(("leg", "boot")):
            dr.hide(o)
    if sit:
        boot = _get("solboot", (.012, .009, .007), (.040, .030, .024), (.35, .55))
        for s in (-1, 1):
            st.tube("thigh", [(s * .10, 0, .80), (s * .14, -.24, .84), (s * .15, -.44, .80)], .088, khaki, g)
            st.tube("shin", [(s * .15, -.44, .80), (s * .15, -.46, .60), (s * .15, -.44, .42)], .072, khaki, g)
            dr.ball("boot", .080, boot, (s * .15, -.50, .39), g, .8, 14).scale = (.9, 1.7, 1)
    web = _get("webbing", (.150, .130, .080), (.310, .275, .180), (.85, .97), 8, .6, 30)
    st.lathe("belt", [(.262, .985), (.268, .985), (.268, 1.045), (.262, 1.045)], web, 34, g).scale = (1.02, .86, 1)
    for s in (-1, 1):
        st.box("pouch", (.10, .07, .15), (s * .13, -.215, 1.06), web, .015, parent=g)
        st.tube("strapfront", [(s * .13, -.185, 1.10), (s * .135, -.180, 1.30), (s * .12, -.05, 1.485)], .014, web, g)
    if head == "helmet":
        st.lathe("brodie", [(0, .115), (.07, .105), (.125, .065), (.150, .015), (.215, -.012), (.216, -.020), (.145, .0), (0, .09)], _get("helmet", (.045, .048, .028), (.120, .125, .078), (.6, .85), 4, .4), 40, g).location = (0, -.01, 1.795)
    else:
        q = dr.ball("beret", .138, khaki, (.025, .0, 1.795), g, .52, 26)
        q.rotation_euler = (0, .25, 0)
        st.lathe("beretband", [(.118, 0), (.124, 0), (.124, .025), (.118, .025)], _get("solboot", (.012, .009, .007), (.040, .030, .024), (.35, .55)), 26, g).location = (0, -.01, 1.765)
        dr.ball("eagle", .014, _get("capbadge", (.36, .37, .39), (.66, .67, .69), (.1, .2), metallic=1), (-.03, -.135, 1.80), g, 1.2, 10)
    dr.ball("hair", .124, M["beard"], (0, .018, 1.725), g, 1.05, 20)
    return g, h


def _emblem(loc, rot, R, parent=None):
    """The company's badge: a bear carrying a shell, in front of a steering wheel ring."""
    e = st.empty("emblem", loc, parent)
    e.rotation_euler = rot
    white, red, black = _get("embwhite", (.52, .51, .47), (.72, .71, .66), (.6, .8)), _get("embred", (.28, .014, .016), (.46, .032, .034), (.6, .8)), _get("embblack", (.010, .008, .007), (.030, .024, .020), (.6, .8))

    def disc(cx, cz, rx, rz, mat, y, a=0.0, n=40):
        v = [(cx, y, cz)] + [(cx + rx * math.cos(q) * math.cos(a) - rz * math.sin(q) * math.sin(a), y, cz + rx * math.cos(q) * math.sin(a) + rz * math.sin(q) * math.cos(a)) for q in [TAU * i / n for i in range(n)]]
        st.mesh_obj("emb", v, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], mat, False, e)
    disc(0, 0, R, R, red, 0)
    disc(0, 0, R * .90, R * .90, white, -.004)
    u = R
    disc(-.05 * u, -.10 * u, .25 * u, .37 * u, black, -.008, .22)         # body, leaning forward
    disc(.10 * u, .34 * u, .17 * u, .15 * u, black, -.009)                # head
    disc(.25 * u, .31 * u, .11 * u, .065 * u, black, -.010, -.15)
    disc(.01 * u, .48 * u, .055 * u, .055 * u, black, -.011)
    disc(-.20 * u, -.52 * u, .09 * u, .24 * u, black, -.012, .35)
    disc(.13 * u, -.50 * u, .09 * u, .24 * u, black, -.013, -.30)
    disc(.28 * u, .03 * u, .24 * u, .075 * u, black, -.014, .12)
    disc(.24 * u, -.12 * u, .22 * u, .070 * u, black, -.015, .25)
    disc(.52 * u, .16 * u, .085 * u, .30 * u, red, -.016, -.25)           # the shell
    return e


def _truck(loc, yaw, k=1.0, emblem=True, open_back=False):
    """A wartime lorry, nose toward -Y, with a canvas tilt over the back."""
    e = st.empty("lorry", loc)
    e.rotation_euler, e.scale = (0, 0, yaw), (k, k, k)
    paint, black, canvas = _get("lorrypaint", (.090, .078, .042), (.220, .195, .115), (.6, .85), 3, .4), _get("lorryblack", (.008, .008, .009), (.026, .026, .028), (.5, .8), 5, .3), _get("lorrycanvas", (.125, .108, .064), (.290, .255, .165), (.88, .98), 3, .9, 22)
    glass = _get("lorryglass", (.020, .026, .030), (.050, .062, .070), (.05, .12), 2, 0)
    st.box("chassis", (1.0, 5.4, .22), (0, .3, .78), black, .02, parent=e)
    st.box("bonnet", (1.05, 1.25, .72), (0, -1.95, 1.28), paint, .10, parent=e)
    st.box("grille", (.86, .06, .62), (0, -2.58, 1.24), black, .02, parent=e)
    for i in range(9):
        st.box("bar", (.030, .05, .60), (-.36 + i * .09, -2.61, 1.24), paint, .005, parent=e)
    st.box("bumper", (1.95, .12, .20), (0, -2.80, .72), paint, .03, parent=e)
    st.box("cab", (1.75, 1.15, 1.05), (0, -.78, 1.45), paint, .06, parent=e)
    st.box("cabtop", (1.70, 1.05, .85), (0, -.74, 2.25), paint, .08, parent=e)
    for s in (-1, 1):
        st.box("windscreen", (.70, .04, .50), (s * .39, -1.285, 2.26), glass, .02, parent=e)
        st.box("sidewin", (.04, .60, .48), (s * .855, -.80, 2.25), glass, .02, parent=e)
        st.box("doorline", (.02, .86, .03), (s * .885, -.78, 1.92), black, 0, parent=e)
        st.box("doorhandle", (.03, .14, .03), (s * .895, -.48, 1.75), black, 0, parent=e)
        L = st.lathe("headlamp", [(0, .0), (.10, .0), (.13, -.06), (.13, -.10), (.11, -.10), (0, -.07)], paint, 28, e)
        L.location, L.rotation_euler = (s * .66, -2.56, 1.40), (-math.pi / 2, 0, 0)
        q = dr.ball("lens", .108, _get("lorrylens", (.40, .42, .40), (.62, .64, .60), (.05, .1)), (s * .66, -2.655, 1.40), e, 1, 22)
        q.scale = (1, .22, 1)
        pts = [(s * .80, -1.95 + .62 * math.sin(a), .62 + .66 * math.cos(a)) for a in [-1.35 + i * 2.7 / 16 for i in range(17)]]
        v = [(x + dx, y, z) for x, y, z in pts for dx in (-.20, .20)]
        st.mesh_obj("wing", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(16)], paint, True, e).modifiers.new("t", "SOLIDIFY").thickness = .03
        for y in (-1.95, 1.05, 2.15):
            w = st.empty("lorrywheel", (s * .80, y, .52), e)
            st.lathe("tyre", [(.28, -.12), (.46, -.13), (.51, -.10), (.52, 0), (.51, .10), (.46, .13), (.28, .12), (.28, -.12)], black, 44, w).rotation_euler = (0, math.pi / 2, 0)
            for i in range(26):
                a = TAU * i / 26
                st.box("tread", (.24, .05, .035), (0, .515 * math.cos(a), .515 * math.sin(a)), black, .005, (a - math.pi / 2, 0, 0), w)
            st.lathe("disc", [(0, .10), (.09, .10), (.12, .05), (.24, .06), (.29, .10), (.30, .10), (.30, -.05), (0, -.05)], paint, 34, w).rotation_euler = (0, s * math.pi / 2, 0)
    st.box("bed", (2.05, 3.7, .12), (0, 1.55, 1.12), paint, .02, parent=e)
    for s in (-1, 1):
        st.box("sideboard", (.07, 3.7, .60), (s * 1.0, 1.55, 1.45), paint, .02, parent=e)
        for i in range(5):
            st.box("rib", (.05, .06, .60), (s * 1.045, -.15 + i * .85, 1.45), paint, .01, parent=e)
    n, m = 40, 18
    v = []
    for j in range(n + 1):
        y = -.28 + 3.66 * j / n
        sag = .055 * abs(math.sin(math.pi * j / n * 4))
        for i in range(m + 1):
            a = math.pi * i / m
            v.append((1.03 * math.copysign(abs(math.cos(a)) ** .55, math.cos(a)), y, 1.75 + (1.18 - sag) * math.sin(a) ** .55))
    st.mesh_obj("tilt", v, [(j * (m + 1) + i, j * (m + 1) + i + 1, (j + 1) * (m + 1) + i + 1, (j + 1) * (m + 1) + i) for j in range(n) for i in range(m)], canvas, True, e).modifiers.new("t", "SOLIDIFY").thickness = .03
    if not open_back:
        for y in (-.28, 3.38):
            st.box("flap", (1.98, .03, 1.15), (0, y, 2.28), canvas, .02, parent=e)
    if emblem:
        for s in (-1, 1):
            _emblem((s * .895, -.78, 1.42), (0, 0, s * math.pi / 2), .30, e)
    return e


def _tent(loc, yaw, k=1.0, lit=False):
    """A ridge tent of army canvas with guy ropes; lit: a lantern glows inside."""
    e = st.empty("armytent", loc)
    e.rotation_euler, e.scale = (0, 0, yaw), (k, k, k)
    canvas = _get("tentcanvas", (.190, .165, .105), (.400, .355, .240), (.88, .98), 2.5, .8, 24)
    rope, pole = _get("tentrope", (.24, .20, .13), (.44, .38, .26), (.85, .97)), gs._wood("tentpolewood", (.080, .055, .034), (.230, .165, .108))
    W, D, H = 1.75, 3.6, 2.35
    for s in (-1, 1):
        v = []
        for j in range(25):
            y = D * j / 24
            for i in range(13):
                u = i / 12
                v.append((s * W * u, y, H * (1 - u) + .12 - .13 * math.sin(math.pi * u) * (1 + .4 * math.cos(TAU * j / 8)) - .04 * math.sin(math.pi * j / 24)))
        st.mesh_obj("slope", v, [(j * 13 + i, j * 13 + i + 1, (j + 1) * 13 + i + 1, (j + 1) * 13 + i) for j in range(24) for i in range(12)], canvas, True, e).modifiers.new("t", "SOLIDIFY").thickness = .015
        # door flap folded back
        st.mesh_obj("flap", [(0, -.01, H + .05), (s * W, -.01, .10), (s * W * .42, -.05, .10), (s * W * .22, -.06, H * .62)], [(0, 1, 2, 3)], canvas, False, e)
        for y in (0, D / 2, D):
            st.tube("guy", [(s * W * .98, y, .18), (s * W * 1.25, y - .08, .08), (s * W * 1.5, y - .15, -.02)], .010, rope, e)
    st.mesh_obj("back", [(-W, D, .1), (W, D, .1), (0, D, H + .1)], [(0, 1, 2)], canvas, False, e)
    st.tube("ridge", [(0, -.12, H + .10), (0, D / 2, H + .07), (0, D + .1, H + .10)], .035, pole, e)
    st.tube("tentpole", [(0, -.02, 0), (0, -.02, H / 2), (0, -.02, H + .25)], .035, pole, e)
    if lit:
        q = st.light("POINT", (0, 1.6, 1.3), (0, 0, 0), 60, (1, .66, .32), .15)
        q.parent = e
        q.visible_camera = q.visible_glossy = False
        dr.ball("tentlamp", .07, st.glow("tentlamp", (1, .72, .36), 10), (0, 1.6, 1.62), e, 1.3, 16)
    return e


def _dryhills(name, cols, top=8.0, y0=22, seed=5, white=False):
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .35, "Detail": 12, "Roughness": .68}).outputs[0]
    col = n.ramp(a, [(.32, cols[0]), (.50, cols[1]), (.68, cols[2])])
    if white:
        zz = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
        w = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", zz, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), 9)), "From Min": top * .92, "From Max": top * 1.15}).outputs[0]
        col = n.add("ShaderNodeMix", {0: w, 6: col, 7: (.70, .74, .80, 1)}, data_type="RGBA").outputs[2]
    n.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .95
    n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": .8, "Distance": .7}).outputs[0], b.inputs["Normal"])

    def z(x, y):
        u = st.smooth((y - y0) / 26)
        ridge = max(0.0, 1 - 2.0 * abs(st.fbm(x, y, 34, 5, seed)))
        return -.6 + u * top * (.30 + .75 * ridge * ridge + .22 * st.fbm(x, y, 9, 6, 2) + .012 * (y - y0))
    return st.terrain("dryhills", 150, 340, z, m, (0, y0 + 60))


def iran_road(ctx):
    """A stony road in the hills of Iran, 1942: a soldier kneels down and gives an orphan bear cub milk from a bottle."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(42)
    sky._daysky((.040, .160, .470), (.96, .82, .62), .95, .25)
    _dryhills("iranhills", ((.150, .085, .048), (.330, .215, .130), (.500, .360, .235)), 10, 24, 5, True)
    sand = st.surface("iransand", (.210, .140, .080), (.460, .340, .215), (.85, .97), 1.3, .8, 14)

    def gz(x, y):
        return .08 * st.fbm(x, y, 1.5, 6, 4) * (1 - math.exp(-((x - 1.0) / 2.6) ** 2)) + .35 * st.smooth((abs(x - 1.0 - .04 * y) - 3.2) / 2)
    st.terrain("road", 80, 320, gz, sand, (0, 26))
    for i in range(150):
        q = r.uniform(.05, .30)
        x, y = r.uniform(-7, 9), r.uniform(-2, 20)
        if (abs(x - 1.2) < 2.6 and y < 7) or (x + 1.1) ** 2 + (y + 2.5) ** 2 < 1:
            q *= .25
        st.rock("stone", (q, q * .8, q * .6), sand, i % 7, 3, .35).location = (x, y, gz(x, y))
    scrub = [dr.tuft("scrub%d" % i, st.surface("scrubgreen", (.090, .095, .045), (.245, .240, .125), (.75, .92), 3, .3), 60, .34 + .08 * i, .22, i) for i in range(3)]
    for i in range(170):
        x, y = r.uniform(-9, 11), r.uniform(-1.5, 24)
        if abs(x - 1.0) < 2.8 or (x + 1.1) ** 2 + (y + 2.5) ** 2 < 1:
            continue
        dr.copy(scrub[i % 3], (x, y, gz(x, y) - .02), (0, 0, r.uniform(0, 6)), r.uniform(.7, 1.5))
    _truck((3.55, 8.4, 0), .38, 1.05, False)
    _truck((1.75, 15.5, 0), .25, 1.05, False)
    # the cub, on a folded blanket
    blanket = st.surface("blanket", (.075, .080, .072), (.190, .200, .180), (.9, 1), 8, .8, 34)
    st.box("blanketbase", (1.35, 1.05, .10), (1.05, .55, .05), blanket, .04, (0, 0, .15))
    st.box("blanketfold", (.55, 1.0, .10), (1.42, .60, .13), blanket, .04, (0, 0, .15))
    cub, h, A = _bear(ctx, (.98, .50, .12), .20, .92, "cub", (((-1.60, .22), -.95), ((-1.60, -.22), -.95)), 1, .05)
    # bottle held between them
    glass, milk = dr.glass("milkbottle", (.86, .96, .90), .9), st.surface("milk", (.70, .68, .62), (.86, .84, .78), (.2, .35), 3, 0)
    bt = st.empty("bottle", (.86, -.22, 1.40))
    bt.rotation_euler = (-1.05, .10, .15)
    st.lathe("bottlewall", [(0, 0), (.062, 0), (.068, .012), (.068, .20), (.026, .30), (.024, .38), (.032, .385), (.032, .40), (0, .40)], glass, 34, bt)
    st.lathe("bottlemilk", [(0, .01), (.058, .01), (.058, .19), (.020, .29), (.018, .37), (0, .37)], milk, 30, bt)
    for f in range(0, F + 3, 3):
        t = f / fps
        bt.rotation_euler = (-1.05 + .05 * math.sin(t * 3.2), .10, .15)
        bt.keyframe_insert("rotation_euler", frame=f)
    # the kneeling soldier: he leans in from the right
    g, hd = _soldier((2.02, .30, -.38), -1.25, 1, 1.10, ((.6, .5), (1.05, .45)), sit=True)
    M = bpy.data.materials["battledress1"]
    boot = bpy.data.materials["solboot"]
    for o in list(g.children):
        if o.name.startswith(("thigh", "shin", "boot")):
            dr.hide(o)
    st.tube("kneel", [(-.10, 0, .86), (-.12, -.30, .78), (-.12, -.44, .62)], .090, M, g)
    st.tube("kneelshin", [(-.12, -.44, .66), (-.12, -.44, .50), (-.12, -.42, .38)], .074, M, g)
    dr.ball("kboot", .080, boot, (-.12, -.48, .40), g, .8, 14).scale = (.9, 1.7, 1)
    st.tube("kneel2", [(.12, 0, .84), (.13, -.12, .56), (.13, -.16, .44)], .092, M, g)
    st.tube("kneelshin2", [(.13, -.16, .44), (.13, .10, .42), (.13, .34, .42)], .074, M, g)
    dr.ball("kboot2", .080, boot, (.13, .40, .43), g, .8, 14).scale = (.9, 1.2, 1.4)
    for f in range(0, F + 3, 3):
        t = f / fps
        g.rotation_euler = (.16 + .02 * math.sin(t * 1.1), 0, -1.25)
        g.keyframe_insert("rotation_euler", frame=f)
    # the others gather round
    for i, (x, y, a, arm) in enumerate(((2.45, 2.6, -.45, ((.5, .9), (.5, .9))), (.25, 2.9, .30, ((.2, .3), (1.0, 1.5))), (1.35, 3.3, .0, ((1.2, 1.2), (.3, .4))), (3.35, 3.4, -.5, ((.3, .4), (.3, .4))))):
        s, _ = _soldier((x, y, 0), a, i, 1.10, arm)
        dr.swing(s, ctx, .05, .9 + .1 * i, i, 2, base=a)
    # the shepherd boy who found it
    b, _ = sun._man((-.55, 1.9, 0), .55, st.surface("boyrobe", (.115, .150, .165), (.270, .335, .355), (.85, .97), 4, .5, 26), st.surface("boytrousers", (.30, .28, .23), (.52, .49, .42), (.85, .97)), _get("solskin1", (.28, .145, .09), (.48, .285, .19), (.5, .7), 5, .1), st.surface("feltcap", (.10, .062, .035), (.24, .16, .095), (.8, .95)), .84, ((.4, .8), (.4, .8)))
    dr.swing(b, ctx, .06, .8, 2, 2, base=.55)
    st.motes(80, ((-5, 6), (-1, 12), (.1, 3)), .008, st.glow("roaddust", (1, .85, .6), 1.2), F, (.30, 0, .03), 5)
    st.light("SUN", (-5.0, -3.8, 4.4), (0, 3, 0), 3.3, (1, .85, .64), .02)
    st.light("AREA", (4.4, -4.8, 4.0), (1, .8, 1), 280, (.68, .82, 1), 3).visible_glossy = False
    st.camera((-.5, -7.9, 2.2), (.25, 1.5, 2.25), ctx.move, ctx.amount, F, 30, (1.2, .5, 1.0), 6)
    st.grade((.92, .84, .74), 40, 200, .10, .45, 1.0, -.02)


def bear_camp(ctx):
    """An army camp in the desert. show=salute: the grown bear stands in line with the men and salutes. show=night: he sits by the fire among them under the stars."""
    night, F, fps, r = ctx.p.get("show", "salute") == "night", ctx.frames, ctx.fps, random.Random(22)
    if night:
        st.world_stars(1.5, (.012, .020, .052))
    else:
        sky._daysky((.040, .170, .480), (.94, .84, .68), .95, .25)
    _dryhills("camphills", ((.140, .085, .050), (.310, .215, .135), (.450, .330, .220)), 5.5, 30, 9)
    sand = st.surface("campsand", (.220, .150, .088), (.470, .350, .225), (.85, .97), 1.3, .8, 14)
    gz = lambda x, y: .06 * st.fbm(x, y, 1.4, 6, 4)
    st.terrain("sand", 80, 300, gz, sand, (0, 26))
    for i, (x, y, a) in enumerate(((-4.3, 6.5, .45), (4.9, 7.6, -.40), (-1.8, 11.8, .15), (2.2, 13.2, -.1), (-6.4, 15, .3), (6.6, 16, -.3))):
        _tent((x, y, 0), a, 1.10, night and i % 2 == 0)
    if not night:
        _truck((1.0, 19.5, 0), -.9, 1.05)
    pole = gs._wood("flagpolewood", (.110, .080, .052), (.290, .225, .155))
    st.tube("pole", [(-.95, 8.6, 0), (-.95, 8.6, 2.8), (-.95, 8.6, 5.6)], .045, pole)
    e = st.empty("polishflag", (-.92, 8.6, 4.5))
    e.rotation_euler = (0, 0, -math.pi / 2)
    white, red = race._mat("flwhite"), race._mat("flred")
    for m, z0, z1 in ((white, .5, 1.0), (red, 0, .5)):
        n = 24
        v = [(0, 1.6 * i / n, z) for z in (z0, z1) for i in range(n + 1)]
        o = st.mesh_obj("cloth", v, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], m, True, e)
        base = [q.co.copy() for q in o.data.vertices]
        o.shape_key_add(name="flat")
        for q in range(6):
            s = o.shape_key_add(name="w%d" % q)
            for i, c in enumerate(base):
                s.data[i].co = (.14 * c.y / 1.6 * math.sin(c.y * 5 - q / 6 * TAU), c.y, c.z)
            for f in range(0, F + 3, 3):
                u = (f / fps * 4.5) % 6
                d = min(abs(u - q), 6 - abs(u - q))
                s.value = max(0, 1 - d)
                s.keyframe_insert("value", frame=f)
    for i in range(50):
        q = r.uniform(.04, .16)
        x, y = r.uniform(-6, 7), r.uniform(-1.5, 16)
        if (x + 1.1) ** 2 + (y + 2.5) ** 2 < 1 or (abs(x - 1.4) < 2 and y < 5):
            continue
        st.rock("stone", (q, q * .8, q * .6), sand, i % 7, 3, .35).location = (x, y, gz(x, y))
    if night:
        FX, FY = 1.15, .35
        logs = st.surface("firelog", (.030, .020, .014), (.110, .072, .046), (.85, .97), 5, .9, 14)
        for i in range(7):
            a = TAU * i / 7
            st.tube("log", [(FX + .46 * math.cos(a), FY + .46 * math.sin(a), .05), (FX + .24 * math.cos(a), FY + .24 * math.sin(a), .13), (FX + .05 * math.cos(a), FY + .05 * math.sin(a), .24)], .050, logs)
        for i in range(11):
            a = TAU * i / 11
            st.rock("ringstone", (.13, .11, .09), sand, i % 5, 3, .3).location = (FX + .62 * math.cos(a), FY + .62 * math.sin(a), .04)
        dr.flame(ctx, (FX, FY, .16), .30, 210, seed=1)
        dr.flame(ctx, (FX + .13, FY + .08, .12), .22, 60, seed=4)
        dr.flame(ctx, (FX - .13, FY + .03, .12), .20, 40, seed=7)
        dr.embers(ctx, (FX, FY, .5), 36, 3)
        for x, y, a, L in ((2.75, 1.65, -.55, 1.9), (-.35, 2.0, .60, 1.7)):
            q = st.lathe("benchlog", [(0, -L / 2), (.19, -L / 2), (.20, 0), (.19, L / 2), (0, L / 2)], logs, 26)
            q.location, q.rotation_euler = (x, y, .20), (0, math.pi / 2, a)
        _bear(ctx, (1.35, 2.15, .0), -.05, 1.36, "sit", (((-.55, .30), -.75), ((-.95, -.30), -1.25)), 0, .09)
        for i, (x, y, a, arm) in enumerate(((2.55, 1.75, -.75, ((.7, .8), (1.0, 1.3))), (3.25, 1.35, -1.0, ((.6, .9), (.6, .9))), (-.15, 2.05, .75, ((1.0, 1.3), (.6, .8))))):
            g, h = _soldier((x, y, -.42), a, i, 1.08, arm, sit=True)
            dr.swing(g, ctx, .05, 1.0 + .1 * i, i, 2, base=a)
        for i, (x, y, a) in enumerate(((.35, 3.8, .2), (2.3, 4.0, -.2))):
            g, h = _soldier((x, y, 0), a, i, 1.08, ((.4, .9), (.3, .5)))
            dr.swing(g, ctx, .05, .8, i, 2, base=a)
        tin = _get("tinmug", (.30, .31, .32), (.55, .56, .58), (.15, .3), 4, .2, metallic=.9)
        for x, y in ((.45, 1.0), (1.95, .55)):
            st.lathe("mug", [(0, 0), (.055, 0), (.06, .11), (.054, .11), (.05, .01), (0, .01)], tin, 24).location = (x, y, .02)
        st.light("AREA", (-3.8, -4.8, 4.8), (.4, .5, .8), 170, (1, .78, .52), 2.6).visible_glossy = False
        st.light("AREA", (4.8, -2.4, 6.0), (1.6, 3, 1), 330, (.48, .62, 1), 3).visible_glossy = False
        st.light("SUN", (-3, 6, 7), (0, 3, 0), .45, (.50, .62, 1), .05)
    else:
        line = [(-.35, 2.6), (.50, 2.35), (2.35, 2.15), (3.15, 2.35)]
        for i, (x, y) in enumerate(line):
            g, h = _soldier((x, y, 0), .05 - .10 * (x - 1.4), i, 1.10, ((.05, .10), (1.35, 2.25)))
            h[1].parent.rotation_euler = (-1.25, .85, 0)
            dr.swing(g, ctx, .015, 1.0, i, 0)
        b, h, A = _bear(ctx, (1.42, 2.1, 0), -.03, 1.22, "stand", (((-.10, -.12), -.25), ((-1.50, 1.05), -2.05)), 0, .05)
        for f in range(0, F + 3, 3):                       # the paw goes up to his brow, a little late
            t = f / fps
            u = st.smooth((t - .5) / .7)
            A[1][0].rotation_euler = (-.10 - 1.75 * u + .03 * math.sin(t * 5) * u, .12 + .80 * u, 0)
            A[1][1].rotation_euler = (-.25 - 1.95 * u, 0, 0)
            A[1][0].keyframe_insert("rotation_euler", frame=f)
            A[1][1].keyframe_insert("rotation_euler", frame=f)
        _soldier((3.6, .2, 0), 2.35, 2, 1.12, ((.1, .2), (.1, .2)))
        st.light("SUN", (-5.0, -4.2, 4.8), (0, 3, 0), 3.3, (1, .87, .68), .02)
        st.light("AREA", (4.4, -4.8, 4.8), (1, .8, 1), 280, (.68, .82, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.35), ctx.move, ctx.amount, F, 30, (1.4, 2.0, 1.4), 6)
    st.grade(*(() if night else ((.92, .85, .76), 40, 200, .10)), bloom=.48, threshold=1.0, exposure=.24 if night else -.02)


def harbour_desk(ctx):
    """The port of Alexandria: a troopship at the quay, and a desk where a clerk stamps the bear's army papers."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(253)
    sky._daysky((.050, .180, .480), (.96, .86, .70), .95, .30)
    gs._ocean(ctx, -1.4, 4.0, .14, .5, (.010, .050, .062), (.040, .130, .140), 0, size=30, res=9)
    st.box("quay", (22, 13, .5), (0, .6, -.25), dr.blocks("quaystone", (.220, .190, .145), (.430, .385, .310), (.10, .09, .07), (.9, .9, .9), 1.0, .6, (.7, .92)), .03)
    # the ship
    hull, white, buff, black = st.surface("shiphull", (.075, .082, .090), (.165, .178, .190), (.5, .75), 1.2, .3, 9), st.surface("shipwhite", (.34, .35, .35), (.58, .59, .58), (.5, .75), 1.5, .3, 9), st.surface("shipbuff", (.34, .21, .07), (.56, .38, .15), (.5, .75), 2, .3), _get("lorryblack", (.008, .008, .009), (.026, .026, .028), (.5, .8), 5, .3)
    SY = 12.5
    v, f = [], []
    n = 60
    for j, (z, w) in enumerate(((-1.8, .7), (0, 1.0), (2.4, 1.08), (3.6, 1.14))):
        for i in range(n + 1):
            u = i / n
            x = -17 + 36 * u + (1.2 * (z + 1.8) / 5.4 if u > .97 else 0) - (1.2 * (z + 1.8) / 5.4 if u < .03 else 0)
            v.append((x, SY + 2.6 - 2.6 * w * min(1, math.sin(math.pi * min(.5, max(.0, min(u, 1 - u) * 2.6 + .02))) ** .6), z + (.5 * (2 * abs(u - .5)) ** 3 if j == 3 else 0)))
    f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(3) for i in range(n)]
    st.mesh_obj("hull", v, f, hull, True)
    st.box("strake", (33, .06, .16), (1, SY - .33, 3.35), white, 0)
    st.box("deckhouse", (22, 3.0, 1.5), (1, SY + 2.2, 4.4), white, .05)
    st.box("deck2", (17, 2.6, 1.3), (1, SY + 2.2, 5.8), white, .05)
    st.box("bridge", (4.6, 2.4, 1.3), (-4.4, SY + 2.1, 7.1), white, .05)
    glass = _get("lorryglass", (.020, .026, .030), (.050, .062, .070), (.05, .12), 2, 0)
    for i in range(28):
        q = st.lathe("port", [(0, 0), (.17, 0), (.20, .02), (.20, .05), (0, .03)], glass, 20)
        q.location, q.rotation_euler = (-9.5 + i * .78, SY - .30, 1.9), (math.pi / 2, 0, 0)
    for z, x0, m_, y in ((4.5, -9.3, 22, SY + .68), (5.9, -6.8, 17, SY + .88)):
        for i in range(m_):
            st.box("shipwin", (.42, .04, .50), (x0 + i * .97, y, z), glass, .01)
    for i in range(6):
        st.box("bridgewin", (.55, .04, .50), (-6.2 + i * .72, SY + .88, 7.25), glass, .01)
    for x in (-.8, 4.6):
        st.lathe("funnel", [(.95, 0), (.95, 2.5), (.88, 2.5), (.88, 0)], buff, 40).location = (x, SY + 2.2, 6.4)
        st.lathe("funneltop", [(.97, 2.2), (.97, 2.9), (.86, 2.9), (.86, 2.2)], black, 40).location = (x, SY + 2.2, 6.4)
    for x in (-10.5, 11.5):
        st.tube("mast", [(x, SY + 2.2, 3.8), (x, SY + 2.2, 8), (x, SY + 2.2, 12)], .12, buff)
        for s in (-1, 1):
            st.tube("boom", [(x, SY + 2.2, 5), (x + s * 2, SY + 2.2, 7.4), (x + s * 4, SY + 2.2, 9.6)], .07, buff)
            st.tube("stay", [(x, SY + 2.2, 11.8), (x + s * 3.2, SY + 2.2, 8.0), (x + s * 6.4, SY + 2.2, 4.2)], .018, black)
    for i in range(5):                                     # lifeboats
        q = dr.ball("lifeboat", .6, white, (-2.6 + i * 2.6, SY + .55, 5.05), None, .62, 24)
        q.scale = (1.75, .65, .62)
    for i in range(36):                                    # men along the rail
        x = -9 + i * .55 + r.uniform(-.1, .1)
        g, h = _soldier((x, SY - .05, 3.62), r.uniform(-.3, .3), i, 1.0, ((.5, .9), (.5, .9)) if i % 4 else ((.3, .5), (2.7, .2))) if i % 3 == 0 else (None, None)
    wood = gs._wood("gangwood", (.090, .060, .036), (.250, .180, .115))
    st.box("gangway", (.95, 7.2, .09), (-1.9, 9.4, 1.65), wood, .01, (.50, 0, 0))
    for s in (-1, 1):
        for z in (.45, .85):
            st.tube("gangrail", [(-1.9 + s * .46, 6.3, z), (-1.9 + s * .46, 9.4, 1.70 + z), (-1.9 + s * .46, 12.4, 3.35 + z)], .018, wood)
    for i, (y, a) in enumerate(((7.0, math.pi), (8.2, math.pi), (9.4, math.pi), (10.6, math.pi))):
        z = 1.70 + (y - 9.4) * .546
        g, h = _soldier((-1.9, y, z), a, i, 1.04, ((.2, .3), (.2, .3)))
        dr.ball("kitbag", .19, _get("webbing", (.150, .130, .080), (.310, .275, .180), (.85, .97), 8, .6, 30), (.20, .10, 1.46), g, 1.5, 18)
    # the desk
    desk = gs._wood("clerkdesk", (.060, .034, .019), (.185, .112, .064))
    DX, DY = 2.05, .55
    st.box("desktop", (1.85, .85, .07), (DX, DY, 1.02), desk, .015)
    for x in (-.8, .8):
        for y in (-.34, .34):
            st.box("deskleg", (.07, .07, 1.0), (DX + x, DY + y, .50), desk, .01)
    st.box("deskfront", (1.65, .03, .45), (DX, DY - .37, .78), desk, .01)
    paper, ink = st.surface("armyform", (.58, .54, .43), (.80, .76, .64), (.85, .97), 3, .1), st.surface("formink", (.016, .018, .040), (.045, .050, .095), (.7, .9))
    for i in range(6):
        st.box("form", (.30, .42, .006), (DX - .55 + .004 * i, DY - .03 + .003 * i, 1.060 + .007 * i), paper, 0, (0, 0, .06 * math.sin(i * 3)))
    # his paybook, held up big enough to read
    pb = st.empty("paybook", (DX + .30, DY - .30, 1.06))
    pb.rotation_euler = (-.30, 0, -.10)
    st.box("cover", (.66, .02, .84), (0, 0, .42), _get("bookcover", (.090, .055, .030), (.215, .145, .085), (.7, .9), 6, .5), .008, parent=pb)
    st.box("page", (.60, .012, .78), (0, -.014, .42), paper, 0, parent=pb)
    for z, t, sz in ((.70, "WOJTEK", .115), (.19, "No. 253", .085)):
        wow._text(t, sz, ink, (0, -.022, z), parent=pb, extrude=.001)
    fur = _get("photobear", (.140, .070, .032), (.300, .165, .080), (.8, .95))
    st.box("photo", (.27, .006, .27), (0, -.022, .44), _get("photopaper", (.40, .38, .33), (.56, .54, .48), (.4, .6)), 0, parent=pb)
    for x, z, a in ((0, .42, .085), (-.062, .497, .030), (.062, .497, .030)):
        dr.ball("pbear", a, fur, (x, -.030, z), pb, 1, 20).scale = (1, .10, 1)
    dr.ball("pmuzzle", .040, _get("photomuzzle", (.36, .25, .15), (.52, .38, .25), (.8, .95)), (0, -.040, .395), pb, 1, 16).scale = (1, .15, .8)
    for x in (-.03, .03):
        dr.ball("peye", .010, ink, (x, -.044, .445), pb, 1, 10)
    dr.ball("pnose", .013, ink, (0, -.048, .410), pb, .8, 10)
    st.box("inkpad", (.22, .15, .035), (DX - .12, DY + .12, 1.075), _get("solboot", (.012, .009, .007), (.040, .030, .024), (.35, .55)), .01)
    # clerk behind the desk, bringing the stamp down
    c, h = _soldier((DX - .15, DY + .92, 0), .0, 0, 1.12, ((.9, .75), (.7, .9)))
    stamp = st.empty("stamp", (0, 0, -.36), h[0])
    st.lathe("stamphandle", [(0, .10), (.03, .09), (.018, .05), (.022, .0), (.055, -.01), (.055, -.05), (0, -.05)], desk, 24, stamp)
    for f in range(0, F + 2, 2):
        t = (f / fps) % 1.6
        u = st.smooth(t / .5) * (1 - st.smooth((t - .75) / .14))
        h[0].parent.rotation_euler = (-.72 - .75 * u, .10, 0)
        h[0].parent.keyframe_insert("rotation_euler", frame=f)
    b, hb, A = _bear(ctx, (.55, 1.25, 0), .55, 1.20, "stand", (((-.25, -.12), -.45), ((-.90, .05), -.65)), 2, .08)
    for i, (x, y, a) in enumerate(((3.55, 2.3, -.5), (-1.35, 3.6, .5), (4.4, 3.6, -.6))):
        g, _ = _soldier((x, y, 0), a, i + 1, 1.10, ((.4, .7), (.4, .6)))
        dr.swing(g, ctx, .05, .9, i, 2, base=a)
    crate = gs._planks("cratewood", (.130, .090, .050), (.330, .245, .150), .16)
    for x, y, z, s, a in ((-3.6, 3.4, .45, .9, .2), (-4.3, 4.4, .45, .9, -.1), (-3.8, 3.9, 1.33, .85, .5), (5.4, 4.8, .5, 1.0, .1), (5.0, 5.6, 1.4, .8, .4)):
        st.box("crate", (s, s, s), (x, y, z), crate, .02, (0, 0, a))
    for i in range(3):
        gs._gull(ctx, (-4 + 3 * i, 9 + i, 7.4 + i * .8), 1.0, i)
    st.light("SUN", (-5.0, -4.0, 5.0), (0, 3, 0), 3.3, (1, .88, .70), .02)
    st.light("AREA", (4.4, -4.8, 4.8), (1, .8, 1), 280, (.68, .84, 1), 3).visible_glossy = False
    st.camera((-.5, -7.8, 2.3), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 30, (1.6, .8, 1.5), 6)
    st.grade((.86, .88, .90), 40, 180, .08, .45, 1.0, -.02)


def mountain_guns(ctx):
    """Below Monte Cassino, 1944: the ruined abbey on its hill, the guns flashing far off, and the bear with a crate of shells in his arms beside the company's lorry."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1944)
    sky._daysky((.060, .110, .260), (.98, .58, .34), .72, .70)
    m, n, b = st.material("scarredhill")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .42, "Detail": 12, "Roughness": .7}).outputs[0]
    n.link(n.ramp(a, [(.34, (.045, .042, .028)), (.50, (.135, .120, .080)), (.66, (.330, .300, .240))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .95
    n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": .9, "Distance": .7}).outputs[0], b.inputs["Normal"])
    HX, HY = -.4, 52
    hill = lambda x, y: -.7 + st.smooth((y - 22) / 20) * 2.2 + 12.5 * math.exp(-(((x - HX) / 15) ** 2 + ((y - HY) / 14) ** 2)) + 7 * math.exp(-(((x - 24) / 15) ** 2 + ((y - 66) / 16) ** 2)) + 6 * math.exp(-(((x + 27) / 14) ** 2 + ((y - 62) / 16) ** 2)) + (1.5 * st.fbm(x, y, 7, 7, 6) if y > 20 else 0)
    st.terrain("montecassino", 130, 340, hill, m, (0, 70))
    # broken walls of the abbey
    ruin, void = st.surface("ruinstone", (.30, .25, .18), (.56, .49, .38), (.8, .95), 1.6, .6, 12), _get("solboot", (.012, .009, .007), (.040, .030, .024), (.35, .55))
    top = hill(HX, HY)
    for i, (x, w, h) in enumerate(((-6.2, 2.4, 2.2), (-3.9, 2.2, 3.6), (-1.6, 2.4, 2.7), (.9, 2.6, 4.1), (3.4, 2.2, 1.9), (5.6, 2.2, 3.0))):
        nx = 24
        v = []
        for j in range(nx + 1):
            u = j / nx
            e_ = h * (.72 + .30 * st.fbm(x + u * w, i * 7, .8, 5, 3)) + (.35 * ((j * 7 + i) % 5 > 2))
            v += [(HX + x - w / 2 + w * u, HY - 3, top - 2.6), (HX + x - w / 2 + w * u, HY - 3, top + e_)]
        st.mesh_obj("ruin", v, [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(nx)], ruin, False).modifiers.new("t", "SOLIDIFY").thickness = .5
        for q in range(2):
            for z in (.4, 1.35):
                if z < h * .55:
                    st.box("gap", (.40, .7, .60), (HX + x - .5 + q, HY - 3.05, top + z - .3), void, .02)
    dirt = st.surface("gundirt", (.075, .055, .036), (.215, .165, .112), (.85, .97), 1.1, .9, 12)
    gz = lambda x, y: .08 * st.fbm(x, y, 1.3, 6, 7) * (1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.5) / 1.2) ** 2))
    st.terrain("battery", 56, 280, gz, dirt, (0, 18))
    for i in range(120):
        q = r.uniform(.04, .20)
        x, y = r.uniform(-7, 8), r.uniform(-2, 18)
        if (x + 1.1) ** 2 + (y + 2.5) ** 2 < .8 or (abs(x - 1.1) < .8 and y < 2.6):
            continue
        st.rock("rubble", (q, q * .8, q * .6), dirt, i % 7, 3, .35).location = (x, y, gz(x, y))
    bark = st.surface("baretree", (.022, .018, .016), (.075, .062, .055), (.85, .97), 4, .7, 12)
    for x, y, h in ((-5.0, 11, 3.6), (7.4, 14, 4.2), (-7.4, 17, 4.6)):   # shattered trees
        st.tube("stump", [(x, y, 0), (x + .1, y, h * .5), (x + .3, y, h)], .17, bark, None, lambda u: 1.2 - .75 * u)
        for j in range(3):
            st.tube("snag", [(x + .1, y, h * (.4 + .18 * j)), (x + (.6 if j % 2 else -.5), y, h * (.55 + .18 * j)), (x + (.9 if j % 2 else -.8), y, h * (.62 + .18 * j))], .055, bark, None, lambda u: 1.1 - .9 * u)
    _truck((3.55, 6.2, 0), -.72, 1.06)
    crate = gs._planks("ammowood", (.075, .078, .044), (.200, .205, .125), .10)
    metal = _get("crateiron", (.03, .03, .032), (.09, .09, .095), (.4, .6), 4, .2, metallic=.6)

    def ammo(loc, rot, parent=None, k=1.0):
        c = st.empty("ammobox", loc, parent)
        c.rotation_euler, c.scale = rot, (k, k, k)
        st.box("box", (.92, .40, .34), (0, 0, 0), crate, .012, parent=c)
        for x in (-.30, .30):
            st.box("band", (.05, .415, .355), (x, 0, 0), metal, .004, parent=c)
        for s in (-1, 1):
            st.tube("ropegrip", [(s * .47, -.09, .04), (s * .53, 0, .0), (s * .47, .09, .04)], .014, _get("tentrope", (.24, .20, .13), (.44, .38, .26), (.85, .97)), c)
        wow._text("25 PDR", .10, _get("stencil", (.48, .44, .32), (.66, .62, .48), (.8, .95)), (0, -.206, 0), parent=c, extrude=.0005)
        return c
    for x, y, z, a in ((3.55, 2.0, .18, .1), (3.45, 2.05, .53, -.05), (3.60, 2.6, .18, .0), (3.5, 2.05, .88, .15), (4.55, 2.2, .18, -.2), (4.5, 2.25, .53, .1), (-2.9, 3.4, .18, .3), (-2.8, 3.45, .53, .1), (-3.0, 4.2, .18, -.1)):
        ammo((x, y, z), (0, 0, a))
    # the bear, walking upright with a crate
    def path(t):
        return .62 + .10 * t, 1.75 - .16 * t
    x0, y0 = path(0)
    bb, hb, A = _bear(ctx, (x0, y0, 0), .30, 1.26, "stand", (((-1.02, .16), -.60), ((-1.02, -.16), -.60)), 3, .05)
    ammo((0, -.66, 1.40), (-.05, 0, 0), bb, .98)
    for f in range(0, F + 2, 2):
        t = f / fps
        x, y = path(t)
        s = math.sin(t * 3.6)
        bb.location, bb.rotation_euler = (x, y, .035 * abs(s)), (0, .055 * s, .30 + .04 * s)
        bb.keyframe_insert("location", frame=f)
        bb.keyframe_insert("rotation_euler", frame=f)
    for i, (x, y, a, arm) in enumerate(((2.45, 3.5, -.45, ((2.0, 1.2), (.3, .5))), (-1.3, 4.7, .5, ((.5, .8), (.5, .8))), (4.6, 4.0, -.7, ((.9, .7), (.9, .7))))):
        g, _ = _soldier((x, y, 0), a, i, 1.10, arm, "helmet")
        dr.swing(g, ctx, .06, 1.1, i, 2, base=a)
    # a field gun further back
    gun = st.surface("gunpaint", (.070, .070, .040), (.180, .180, .110), (.5, .75), 3, .3)
    e = st.empty("fieldgun", (-3.6, 9.2, 0))
    e.rotation_euler = (0, 0, -.35)
    tyre = _get("lorryblack", (.008, .008, .009), (.026, .026, .028), (.5, .8), 5, .3)
    for s in (-1, 1):
        q = st.lathe("gunwheel", [(.30, -.09), (.52, -.10), (.58, 0), (.52, .10), (.30, .09), (0, .06), (0, -.06), (.30, -.09)], tyre, 36, e)
        q.location, q.rotation_euler = (s * .85, 0, .58), (0, math.pi / 2, 0)
    st.box("shield", (1.6, .05, 1.0), (0, .12, 1.10), gun, .02, (-.2, 0, 0), e)
    st.tube("barrel", [(0, -.6, .85), (0, 1.0, 1.55), (0, 2.5, 2.2)], .085, gun, e, lambda u: 1.25 - .4 * u)
    st.tube("trail", [(0, 0, .6), (0, -1.0, .35), (0, -2.0, .08)], .09, gun, e)
    # far flashes behind the hills, soft and slow, and drifting smoke
    for i, (x, y) in enumerate(((-15, 50), (13, 54), (22, 60))):
        q = st.light("POINT", (x, y, 7.5), (0, 0, 0), 0, (1, .62, .30), 2.5)
        q.visible_camera = q.visible_glossy = False
        for f in range(0, F + 1, 2):
            t = (f / fps + 1.1 * i) % 3.1
            q.data.energy = 26000 * st.smooth(t / .2) * math.exp(-max(0, t - .2) * 2.6) if t < 2.6 else 0
            q.data.keyframe_insert("energy", frame=f)
    sm, n, b = st.material("battlesmoke")
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 1.4, "Detail": 8, "Roughness": .62}).outputs[0]
    fc = n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    al = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": a, "From Min": .38, "From Max": .72}).outputs[0], n.math("SUBTRACT", 1, n.math("POWER", fc, 1.2)))
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MULTIPLY", al, .5), 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: n.add("ShaderNodeBsdfDiffuse", {"Color": (.42, .36, .32, 1)}).outputs[0]}).outputs[0], sm.node_tree.nodes["Material Output"].inputs["Surface"])
    puff = dr.hide(dr.ball("smokepuff", 1, sm, (0, 0, 0), None, .8, 28))
    for i in range(16):
        k = i % 8
        x0, y0 = (-9, 46) if i < 8 else (12, 50)
        o = dr.copy(puff, (0, 0, 0), (r.uniform(0, 6), r.uniform(0, 6), 0), (1.2 + .35 * k, 1.1 + .3 * k, 1.1 + .3 * k))
        o.visible_shadow = False
        for f in (0, F):
            o.location = (x0 + 1.0 * k + .35 * f / fps, y0, 7 + 1.35 * k + .25 * f / fps)
            o.keyframe_insert("location", frame=f)
    st.light("SUN", (-5.6, -2.6, 3.0), (0, 3, 1), 3.0, (1, .72, .46), .03)
    st.light("AREA", (-3.8, -4.8, 4.6), (.8, 1.2, 1.2), 300, (1, .80, .58), 2.6).visible_glossy = False
    st.light("AREA", (4.6, -4.0, 5.0), (1, 1.5, 1), 340, (.58, .72, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.1), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 30, (1.0, 1.4, 1.5), 6)
    st.grade((.72, .56, .46), 32, 170, .17, .48, 1.0, .06)


def bear_zoo(ctx):
    """Edinburgh Zoo after the war: the old bear on his rocks, the castle on its hill beyond, and old soldiers at the rail calling to him in Polish."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1947)
    sky._daysky((.060, .170, .420), (.84, .84, .80), .88, .55)
    grass = st.surface("parkgrass", (.030, .070, .014), (.095, .165, .040), (.85, .97), 1.2, .8, 14)
    gz = lambda x, y: (.05 * st.fbm(x, y, 1.6, 5, 3) if y > 1.2 else -.12) + max(0, y - 12) * .04
    st.terrain("park", 90, 260, gz, grass, (0, 28))
    st.box("path", (30, 5.2, .06), (0, -2.0, .0), dr.blocks("zoopath", (.150, .138, .120), (.320, .300, .265), (.07, .065, .055), (1.3, 1.3, 1.3), 1.0, .5, (.7, .92)), .01)
    # castle rock far away
    crag = st.surface("castlerock", (.055, .055, .045), (.175, .170, .140), (.85, .97), .8, .9, 6)
    stone, slate = st.surface("castlestone", (.150, .130, .105), (.330, .295, .245), (.8, .95), 1.0, .5, 8), st.surface("castleroof", (.040, .046, .054), (.110, .122, .140), (.6, .8), 2, .4)
    CX, CY = -3.0, 58
    st.terrain("castlehill", 70, 260, lambda x, y: -.5 + 9.2 * st.smooth(1.55 - math.hypot((x - CX) / 13, (y - CY) / 10)) * (1 + .10 * st.fbm(x, y, 3.5, 6, 4)) + .5 * st.fbm(x, y, 6, 6, 1), crag, (CX, CY))
    for x, w, h, d in ((-6.5, 5.0, 3.0, 3), (-1.0, 6.0, 4.2, 4), (4.2, 4.2, 2.8, 3), (-9.5, 2.6, 2.2, 2.6), (7.6, 3.0, 2.0, 2.6)):
        st.box("keep", (w, d, h + 1.5), (CX + x, CY, 8.4 + h / 2), stone, .05)
        for i in range(int(w / .55)):
            st.box("merlon", (.30, d + .1, .36), (CX + x - w / 2 + .3 + i * .55, CY, 9.3 + h), stone, .02)
        for i in range(int(w / 1.1)):
            st.box("slit", (.22, .1, .60), (CX + x - w / 2 + .7 + i * 1.1, CY - d / 2 - .02, 8.8 + h * .5), slate, 0)
    for x, h in ((-4.0, 6.2), (1.8, 5.4)):
        st.lathe("tower", [(0, h), (1.25, h), (1.25, h - .5), (1.05, h - .6), (1.05, 0), (0, 0)], stone, 26).location = (CX + x, CY - 1.2, 8.0)
        st.lathe("spire", [(0, 1.7), (1.25, 0), (0, 0)], slate, 26).location = (CX + x, CY - 1.2, 8.0 + h)
    bark, leaf = st.surface("oakbark", (.040, .030, .022), (.130, .100, .074), (.85, .97), 4, .9, 14), st.surface("parkleaf", (.022, .060, .012), (.085, .165, .036), (.6, .85), 3, .3)
    kinds = []
    for q in range(3):
        v, f = [], []
        rr = random.Random(q)
        cs = [Vector((rr.gauss(0, .85), rr.gauss(0, .85), 3.4 + rr.uniform(-.7, 1.5))) for _ in range(13)]
        for i in range(6500):
            c = cs[i % 13] + Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1))).normalized() * rr.uniform(.45, .82)
            a_ = rr.uniform(0, TAU)
            d, u = Vector((math.cos(a_), math.sin(a_), rr.uniform(-.7, .3))) * .085, Vector((-math.sin(a_), math.cos(a_), rr.uniform(-.5, .5))) * .055
            k = len(v)
            v += [tuple(c - d), tuple(c + u), tuple(c + d), tuple(c - u)]
            f.append((k, k + 1, k + 2, k + 3))
        kinds.append((dr.hide(st.mesh_obj("leaves", v, f, leaf, False)), dr.hide(st.tube("trunk", [(0, 0, -.2), (.06, .03, 1.6), (.0, .05, 3.6)], .19, bark, None, lambda u: 1.3 - .6 * u))))
    for i, (x, y, k) in enumerate(((-6.5, 11, 1.2), (8.0, 12, 1.25), (-9.5, 17, 1.4), (5.6, 21, 1.3), (11.5, 20, 1.4), (-5.0, 24, 1.3), (1.5, 27, 1.2), (-13, 25, 1.5), (9.0, 30, 1.4))):
        for o in kinds[i % 3]:
            dr.copy(o, (x, y, gz(x, y)), (0, 0, i * 2.1), k)
    # his enclosure: a stone terrace, a pool, a tree trunk to climb
    rockm = st.surface("zoorock", (.150, .140, .120), (.360, .340, .300), (.85, .97), 1.1, .9, 9)
    for i, (x, y, z, a, b_, c) in enumerate(((1.55, 4.2, .05, 2.3, 1.5, .62), (3.5, 5.6, .5, 1.6, 1.2, 1.3), (-.6, 6.0, .3, 1.5, 1.1, .95), (1.6, 7.4, .9, 2.7, 1.2, 1.7), (4.9, 4.4, .1, .9, .8, .6), (-1.7, 4.9, .05, .8, .7, .45))):
        o = st.rock("terrace", (a, b_, c), rockm, i + 2, 5, .26)
        o.location = (x, y, z)
        if i == 0:
            for v in o.data.vertices:
                v.co.z = min(v.co.z, .47)
    trunk = st.surface("climbtrunk", (.110, .078, .050), (.290, .220, .150), (.8, .95), 3, .7, 14)
    st.tube("climbtree", [(3.6, 4.4, .6), (3.75, 4.5, 2.2), (3.6, 4.6, 3.9)], .19, trunk, None, lambda u: 1.2 - .4 * u)
    st.tube("climbbranch", [(3.70, 4.5, 2.6), (4.2, 4.4, 3.1), (4.75, 4.3, 3.35)], .10, trunk, None, lambda u: 1.1 - .5 * u)
    st.tube("climbbranch", [(3.70, 4.5, 2.0), (3.25, 4.4, 2.5), (2.95, 4.3, 2.75)], .09, trunk, None, lambda u: 1.1 - .5 * u)
    b, h, A = _bear(ctx, (1.45, 3.75, .50), -.05, 1.38, "sit", (((-.35, -.10), -.60), ((-2.45, .45), -.35)), 5, .10)
    for f in range(0, F + 2, 2):                           # he hears his language, and waves
        t = f / fps
        A[1][0].rotation_euler = (-2.45, .42 + .20 * math.sin(t * 4.4), 0)
        A[1][0].keyframe_insert("rotation_euler", frame=f)
    # the low rail and the visitors
    iron = _get("zooiron", (.018, .030, .024), (.055, .080, .066), (.4, .6), 3, .2)
    st.box("kerb", (18, .30, .34), (0, 2.0, .17), rockm, .03)
    for z in (.72, 1.05):
        st.tube("rail", [(-9, 2.0, z), (0, 2.0, z), (9, 2.0, z)], .026, iron)
    for i in range(19):
        st.tube("post", [(-9 + i, 2.0, .3), (-9 + i, 2.0, .7), (-9 + i, 2.0, 1.12)], .030, iron)
    M = sun._folk()
    for i, (x, y, a, up) in enumerate(((3.05, 1.25, 2.75, True), (3.75, 1.35, 2.95, False), (-.35, 1.35, -2.75, True))):
        coat = _get("civcoat%d" % i, *(((.060, .055, .048), (.170, .155, .135)), ((.040, .050, .070), (.110, .135, .180)), ((.105, .075, .045), (.260, .195, .130)))[i], (.85, .97), 4, .6, 26)
        g, hh = sun._man((x, y, .03), a, coat, M["pants"], M["skin"], _get("trilby%d" % i, (.045, .038, .032), (.130, .110, .092), (.8, .95)), 1.10, ((2.65, .25), (.4, .6)) if up else ((.4, .9), (.4, .9)))
        if up:
            for f in range(0, F + 2, 2):
                hh[0].parent.rotation_euler = (-2.65, .25 * math.sin(f / fps * 4.8 + i), 0)
                hh[0].parent.keyframe_insert("rotation_euler", frame=f)
        dr.swing(g, ctx, .05, 1.0, i, 2, base=a)
    lady = gs._lady((4.55, 1.2, .03), 2.8, .62, (.20, .06, .07), True)
    dr.swing(lady, ctx, .12, 1.6, 0, 2, base=2.8)
    st.box("signpost", (.08, .08, 1.5), (-2.35, 1.75, .75), trunk, .01)
    st.box("signboard", (1.05, .06, .55), (-2.35, 1.70, 1.50), _get("signgreen", (.010, .045, .026), (.030, .100, .060), (.5, .7)), .02)
    wow._text("WOJTEK", .20, _get("signcream", (.52, .48, .36), (.74, .70, .56), (.7, .9)), (-2.35, 1.66, 1.50), extrude=.004)
    st.light("SUN", (-4.8, -3.8, 5.4), (0, 3, 0), 3.0, (1, .90, .74), .03)
    st.light("AREA", (4.4, -4.8, 4.8), (1, .8, 1), 280, (.68, .82, 1), 3).visible_glossy = False
    st.light("AREA", (-1.8, -1.0, 4.4), (1.4, 3.7, 1.6), 190, (1, .88, .70), 1.6).visible_glossy = False
    st.camera((-.5, -7.9, 2.3), (.25, 1.8, 2.45), ctx.move, ctx.amount, F, 30, (1.4, 3.4, 1.7), 6)
    st.grade((.80, .85, .90), 34, 170, .13, .45, 1.0, .0)


ALL = (iran_road, bear_camp, harbour_desk, mountain_guns, bear_zoo)
DAY = ((1, .88, .68), (.68, .82, 1), .95)
DUSK = ((1, .78, .54), (.58, .70, 1), .95)
SETS = {
    "iran_road": dict(hero=(1.2, .8, 1.3), at=(-1.10, -2.4, None), scale=.80, yaw=30, look=(1.2, .6, 1.4), outfit="none", act="lean_in", cam=((-.5, -7.9, 2.2), (.25, 1.5, 2.25), 30), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY),
    "bear_camp": dict(hero=(1.4, 2, 1.8), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.4, 2, 2.4), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.35), 30), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY),
    "harbour_desk": dict(hero=(1.5, 1, 1.8), at=(-1.15, -2.3, 0), scale=.80, yaw=30, look=(1.5, 1, 1.9), outfit="none", act="point", cam=((-.5, -7.8, 2.3), (.25, 1.7, 2.45), 30), calm=.35, front=dict(at=(-.85, -2.9, 0), yaw=0), light=DAY),
    "mountain_guns": dict(hero=(1.0, 1.6, 1.9), at=(-1.20, -2.4, None), scale=.80, yaw=28, look=(1.0, 1.5, 2.2), outfit="none", act="brace", cam=((-.5, -8.0, 2.1), (.25, 1.7, 2.45), 30), calm=.35, front=dict(at=(-.95, -3.0, None), yaw=0), light=DUSK),
    "bear_zoo": dict(hero=(1.4, 3.4, 2.0), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.4, 3.6, 2.4), outfit="none", act="amazed", cam=((-.5, -7.9, 2.3), (.25, 1.8, 2.45), 30), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY),
}
