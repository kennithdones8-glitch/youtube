"""Centralia, the town on fire underground: the street then and now, the dump that lit it, the burning coal, the garden that grew tomatoes at Christmas, the broken highway, and the hole in the back yard."""
import math
import random

import bpy

import dressing as dr
import scenes_falls as fa
import scenes_ghost as gs
import scenes_hell as hl
import scenes_pigeon as pg
import scenes_sky as sky
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau
_get, _bump = fa._get, fa._bump


def _boards(name, a, b, pitch=9.0):
    """Painted clapboard: level boards with shadow lines, dirt and flaking."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, p = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    d = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 2.2, "Detail": 9, "Roughness": .66}).outputs[0]
    f = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (2, 2, 30)}).outputs[0], "Scale": 2, "Detail": 5}).outputs[0]
    saw = n.math("FRACT", n.math("MULTIPLY", n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2], pitch))
    col = n.ramp(n.math("ADD", n.math("MULTIPLY", d, .75), n.math("MULTIPLY", f, .25)), [(.36, a), (.60, b)])
    lip = n.ramp(saw, [(0, (.30, .30, .30)), (.10, (.85, .85, .85)), (1, (1, 1, 1))])
    n.link(n.add("ShaderNodeMix", {0: .8, 6: col, 7: lip}, data_type="RGBA", blend_type="MULTIPLY").outputs[2], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = .72
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", saw, n.math("MULTIPLY", d, .3)), "Strength": .7, "Distance": .03}).outputs[0], p.inputs["Normal"])
    return m


PAINT = (((.34, .31, .25), (.62, .58, .49)), ((.13, .19, .24), (.26, .35, .42)), ((.34, .24, .10), (.60, .46, .23)), ((.26, .075, .050), (.45, .16, .11)), ((.16, .22, .14), (.31, .40, .27)))


def _house(loc, yaw=0, w=2.0, d=2.2, H=2.3, tint=0, lit=True, porch=True, snow=False, seed=1):
    """A narrow wooden miner's house: clapboard, gable roof, sash windows with curtains and light, a front porch and a brick chimney. It faces -y."""
    r = random.Random(seed)
    e = st.empty("house", loc)
    e.rotation_euler = (0, 0, yaw)
    wall, trim = _boards("paint%d" % (tint % 5), *PAINT[tint % 5]), _get("trimwhite", (.36, .34, .30), (.62, .60, .54), (.5, .7), 3, .2)
    roof = _get("shingles", (.030, .028, .030), (.115, .105, .100), (.85, .97), 6, .8, 24)
    v = [(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0), (-w / 2, -d / 2, H), (w / 2, -d / 2, H), (w / 2, d / 2, H), (-w / 2, d / 2, H), (0, -d / 2, H + w * .46), (0, d / 2, H + w * .46)]
    st.mesh_obj("walls", v, [(0, 1, 5, 8, 4), (1, 2, 6, 5), (3, 7, 9, 6, 2), (0, 4, 7, 3)], wall, False, e)
    for s in (-1, 1):
        a = math.atan2(w * .46, w / 2)
        L = math.hypot(w / 2, w * .46) + .20
        cx, cz = s * (w / 4 + .06), H + w * .23 - .02
        st.box("roof", (L, d + .36, .07), (cx, 0, cz + .03), roof, .01, (0, s * a, 0), e)
        if snow:
            st.box("roofsnow", (L * .98, d + .34, .11), (cx, 0, cz + .115), bpy.data.materials["townsnow"], .05, (0, s * a, 0), e)
    st.box("chimney", (.24, .24, .85), (w * .24, d * .22, H + w * .40), _get("chimneybrick", (.120, .036, .022), (.300, .110, .070), (.85, .95), 6, .6, 20), .01, parent=e)
    if snow:
        st.box("chimneysnow", (.27, .27, .07), (w * .24, d * .22, H + w * .40 + .45), bpy.data.materials["townsnow"], .03, parent=e)
    glow = st.glow("windowlit", (1, .66, .30), 2.6) if lit else _get("windowdark", (.010, .013, .018), (.030, .038, .050), (.08, .16), 2, .05)

    def window(x, z, y, ww=.36, hh=.58, face=None):
        q = st.empty("window", (x, y, z), e)
        q.rotation_euler = (0, 0, face or 0)
        st.box("pane", (ww, .02, hh), (0, -.005, 0), glow, 0, parent=q)
        for bx, bz, sx, sz in ((0, hh / 2, ww + .12, .06), (0, -hh / 2, ww + .14, .07), (-ww / 2, 0, .06, hh), (ww / 2, 0, .06, hh), (0, 0, ww, .035), (0, 0, .025, hh)):
            st.box("sash", (sx, .05, sz), (bx, -.03, bz), trim, .006, parent=q)
        if lit:
            for s in (-1, 1):
                st.box("curtain", (ww * .24, .01, hh * .92), (s * ww * .36, -.017, 0), _get("curtain", (.42, .30, .20), (.70, .56, .42), (.8, .95), 6, .3), 0, parent=q)
    for x in (-w * .26, w * .26):
        window(x, H * .78, -d / 2)
    window(-w * .24, H * .30, -d / 2)
    window(0, H + w * .17, -d / 2, .26, .32)
    for y in (-d * .22, d * .22):
        for s, f in ((-1, -math.pi / 2), (1, math.pi / 2)):
            window(s * w / 2, H * .75, y, face=f)
            window(s * w / 2, H * .30, y, face=f)
    st.box("door", (.44, .05, .98), (w * .24, -d / 2 - .02, .52), _get("doorgreen", (.018, .050, .034), (.050, .115, .080), (.4, .6), 3, .2), .01, parent=e)
    st.box("doorframe", (.56, .04, 1.08), (w * .24, -d / 2 - .005, .55), trim, .01, parent=e)
    if porch:
        st.box("porchfloor", (w, .72, .10), (0, -d / 2 - .36, .05), gs._wood("porchwood", (.075, .058, .042), (.215, .175, .130)), .01, parent=e)
        st.box("porchroof", (w + .20, .86, .06), (0, -d / 2 - .40, H * .54), roof, .01, (.16, 0, 0), e)
        if snow:
            st.box("porchsnow", (w + .18, .84, .09), (0, -d / 2 - .40, H * .54 + .07), bpy.data.materials["townsnow"], .04, (.16, 0, 0), e)
        for x in (-w / 2 + .06, 0, w / 2 - .06):
            st.tube("porchpost", [(x, -d / 2 - .68, .05), (x, -d / 2 - .68, .6), (x, -d / 2 - .68, H * .50)], .032, trim, e)
        for z in (.30, .46):
            st.tube("porchrail", [(-w / 2 + .06, -d / 2 - .68, z), (-w * .2, -d / 2 - .68, z), (w * .06, -d / 2 - .68, z)], .017, trim, e)
        st.box("step", (.60, .26, .06), (w * .24, -d / 2 - .84, .02), _get("curb", (.130, .125, .115), (.300, .290, .270), (.85, .95), 3, .4), .01, parent=e)
    return e


def _steam(ctx, spots, n=9, dens=.10, tint=(.80, .83, .86), rise=1.7, T=4.2, seed=1, drift=.4, name="groundsteam"):
    """Soft vapour from cracks: spots are (x, y, z, size)."""
    fps, r = ctx.fps, random.Random(seed)
    puff = dr.hide(dr.ball(name + "ball", 1, pg._smokemat(name, tint, dens), (0, 0, 0), None, 1, 20))
    for x, y, z, s in spots:
        for i in range(n):
            a, ph, dx = r.uniform(0, 6), (i + r.random() * .6) / n, r.uniform(-.2, .2)
            o = dr.copy(puff, (x, y, z), (a, a * 2, 0), .01)
            o.visible_shadow = False
            for f in range(0, ctx.frames + 3, 3):
                u = (f / fps / T + ph) % 1
                o.location = (x + (dx + drift * u) * s + .10 * s * math.sin(a + 4 * u), y + .1 * math.sin(a), z + rise * s * u ** .85)
                o.scale = (max(.001, s * (.12 + .42 * u) * st.smooth(u / .15) * st.smooth((1 - u) / .55)),) * 3
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("scale", frame=f)


def _snowmat():
    if "townsnow" in bpy.data.materials:
        return bpy.data.materials["townsnow"]
    m = _get("townsnow", (.50, .57, .68), (.82, .86, .92), (.55, .75), 1.0, .5, 6)
    next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Subsurface Weight"].default_value = .15
    return m


def _asphalt():
    return _get("asphalt", (.026, .026, .028), (.090, .088, .086), (.75, .95), 1.6, .5, 40)


def _tree(r, loc, k=1.0, leaves=None, seed=1):
    """A bare or autumn yard tree with real branching."""
    e = st.empty("tree", loc)
    bark = _get("bark", (.030, .020, .013), (.120, .085, .058), (.85, .97), 5, .9, 20)
    q = random.Random(seed)

    def limb(p, d, L, w, depth):
        a = [(p[0] + d[0] * L * t + q.uniform(-.05, .05) * L, p[1] + d[1] * L * t + q.uniform(-.05, .05) * L, p[2] + d[2] * L * t) for t in (0, .5, 1)]
        a[0] = p
        st.tube("limb", a, w, bark, e, lambda u: 1.15 - .5 * u)
        if depth == 0:
            return
        for _ in range(3 if depth > 1 else 2):
            t = q.uniform(0, TAU)
            s = q.uniform(.45, .85)
            nd = (d[0] + s * math.cos(t), d[1] + s * math.sin(t), d[2] * .8 + .25)
            m = math.sqrt(sum(c * c for c in nd))
            limb(a[2], tuple(c / m for c in nd), L * q.uniform(.60, .80), w * .56, depth - 1)
        if leaves and depth <= 2:
            for _ in range(5):
                dr.copy(leaves, (a[2][0] + q.gauss(0, .3) * k, a[2][1] + q.gauss(0, .3) * k, a[2][2] + q.gauss(.1, .22) * k), (q.uniform(0, 6), q.uniform(0, 6), 0), q.uniform(.6, 1.1), e)
    limb((0, 0, -.1), (.04, 0, 1), 1.25 * k, .115 * k, 4)
    return e


def _leafclump(name, a, b, n=26, size=.20):
    r = random.Random(4)
    m, v, f = _get(name + "mat", a, b, (.6, .85), 4, .2), [], []
    for i in range(n):
        p = [r.gauss(0, size) for _ in range(3)]
        u = [r.uniform(-1, 1) * .055 for _ in range(3)]
        w = [r.uniform(-1, 1) * .055 for _ in range(3)]
        k = len(v)
        v += [tuple(p[j] - u[j] for j in range(3)), tuple(p[j] + w[j] for j in range(3)), tuple(p[j] + u[j] for j in range(3)), tuple(p[j] - w[j] for j in range(3))]
        f.append((k, k + 1, k + 2, k + 3))
    return dr.hide(st.mesh_obj(name, v, f, m, False))


def cen_street(ctx):
    """One small-town street, two times. show=then: 1962, rows of painted wooden houses, porch lights, a parked car, a church on the hill. show=now: the same street with every house gone but one, steps that lead to nothing, grass, and steam from the ground."""
    F, r = ctx.frames, random.Random(1962)
    now = ctx.p.get("show", "then") == "now"
    if now:
        sky._daysky((.130, .160, .200), (.62, .64, .66), .85, .9)
    else:
        sky._daysky((.075, .140, .320), (1.0, .66, .42), .85, .5)
    grass = _get("yarddry", (.075, .068, .032), (.240, .215, .105), (.85, .98), 1.6, .8, 18) if now else _get("yardgreen", (.032, .062, .018), (.115, .175, .052), (.85, .98), 1.6, .8, 18)
    h = lambda x, y: (.03 * st.fbm(x, y, 1.6, 5, 3) + .06 * st.smooth((abs(x - 1.2) - 1.5) / .3)) + 6.0 * st.smooth((y - 22) / 26) + .5 * st.fbm(x, y, 6, 4, 2) * st.smooth((y - 18) / 6) - .05 * (abs(x - 1.2) < 1.4 and y > -1.2)
    st.terrain("yards", 90, 420, h, grass, (0, 38))
    road = _asphalt()
    N, K, v = 26, 200, []
    for j in range(K + 1):
        y = -7 + 36 * j / K
        for i in range(N + 1):
            x = 1.2 + 1.5 * (2 * i / N - 1)
            crack = (.10 * max(0, 1 - abs(x - 1.35 - .35 * math.sin(y * .9) - .2 * st.fbm(0, y, .8, 4, 3)) / .10) if now and y > .4 else 0)
            v.append((x, y, .055 + .035 * (1 - ((x - 1.2) / 1.5) ** 2) - crack + (.06 * st.fbm(x, y, 1.6, 5, 7) if now else 0) + max(0, h(1.2, y))))
    st.mesh_obj("road", v, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(K) for i in range(N)], road, True)
    line = _get("roadline", (.38, .32, .14), (.66, .58, .30), (.7, .9), 6, .3, 24)
    for j in range(12):
        if not now or r.random() < .45:
            st.box("dash", (.07, .9, .006), (1.2, -5 + 2.3 * j, .098 if not now else .094), line, 0)
    curb = _get("curb", (.130, .125, .115), (.300, .290, .270), (.85, .95), 3, .4)
    for s in (-1, 1):
        for j in range(26):
            if not now or r.random() < .7:
                st.box("curbstone", (.12, 1.15, .13), (1.2 + s * 1.57, -6 + 1.18 * j, .06), curb, .02, (0, r.uniform(-.04, .04) if now else 0, r.uniform(-.03, .03) if now else 0))
    # telegraph poles
    wood, wire = gs._wood("polewood", (.042, .030, .020), (.145, .105, .070)), _get("polewire", (.010, .010, .012), (.030, .030, .034), (.5, .7))
    P = [(3.15, 1.2 + 5.2 * i) for i in range(5)]
    for i, (x, y) in enumerate(P):
        z = h(x, y)
        st.tube("pole", [(x, y, z - .1), (x + .02, y, z + 2.2), (x + (.12 if now and i == 1 else .03), y, z + 4.6)], .068, wood)
        for q in (4.25, 3.95):
            st.box("arm", (.95, .07, .07), (x + .03, y, z + q), wood, .01)
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        for dx in (-.4, .4):
            if not now:
                st.tube("wire", [(x0 + dx, y0, h(x0, y0) + 4.3), ((x0 + x1) / 2 + dx, (y0 + y1) / 2, (h(x0, y0) + h(x1, y1)) / 2 + 4.02), (x1 + dx, y1, h(x1, y1) + 4.3)], .010, wire)
    lots = [(-1.75, 3.6), (-1.75, 6.6), (-1.75, 9.6), (-1.75, 12.8), (-1.75, 16.0), (4.35, 5.0), (4.35, 8.0), (4.35, 11.2), (4.35, 14.4), (4.35, 17.6)]
    foundation = _get("oldblock", (.090, .085, .078), (.240, .230, .210), (.85, .97), 3, .6, 14)
    for i, (x, y) in enumerate(lots):
        s = 1 if x < 0 else -1
        if not now or i == 7:
            _house((x, y, h(x, y) + .02), s * math.pi / 2, 1.9 + .2 * (i % 2), 2.2, 2.2 + .25 * (i % 3), i, not now or i == 7, True, False, i)
        else:                                                 # steps to nowhere, a rim of cellar wall
            for q in range(3):
                st.box("lonestep", (.28, .8, .14 * (q + 1)), (x + s * (1.25 - .28 * q), y + .4, h(x, y) + .07 * (q + 1)), foundation, .015, (0, r.uniform(-.03, .03), r.uniform(-.05, .05)))
            for dx, dy, sx, sy in ((0, -1, 1.7, .16), (-s * .85, 0, .16, 2.0)):
                st.box("cellarrim", (sx, sy, .22), (x + dx, y + dy, h(x, y) + .08), foundation, .03, (r.uniform(-.03, .03), r.uniform(-.03, .03), 0))
    # church on the hill
    cx, cy = 1.6, 34.0
    cz = h(cx, cy)
    white = _boards("churchwhite", (.44, .44, .42), (.72, .72, .69))
    st.box("nave", (3.6, 5, 3.0), (cx, cy + 2, cz + 1.5), white, .02)
    for s in (-1, 1):
        st.box("naveroof", (2.7, 5.3, .12), (cx + s * 1.0, cy + 2, cz + 3.65), _get("churchblue", (.030, .070, .140), (.080, .160, .280), (.5, .7), 3, .3), .02, (0, s * .72, 0))
    st.box("tower", (1.3, 1.3, 5.0), (cx, cy - .8, cz + 2.5), white, .02)
    st.lathe("dome", [(.95, 0), (1.0, .15), (.98, .5), (.70, .95), (.30, 1.25), (.16, 1.6), (.05, 1.75), (0, 1.76)], bpy.data.materials["churchblue"], 32).location = (cx, cy - .8, cz + 5.0)
    gold = _get("lampbrass", (.33, .21, .06), (.60, .42, .15), (.2, .35), 5, .2, metallic=1)
    st.tube("cross", [(cx, cy - .8, cz + 6.7), (cx, cy - .8, cz + 7.2), (cx, cy - .8, cz + 7.8)], .05, gold)
    st.tube("cross", [(cx - .28, cy - .8, cz + 7.4), (cx, cy - .8, cz + 7.4), (cx + .28, cy - .8, cz + 7.4)], .05, gold)
    leaf = _leafclump("yardleaf", (.10, .040, .012), (.42, .20, .050)) if now else _leafclump("yardleaf", (.020, .060, .014), (.090, .180, .040))
    for i, (x, y, k) in enumerate(((-3.7, 5.2, 1.1), (6.4, 6.6, 1.2), (-4.2, 11.0, 1.4), (7.0, 13, 1.5), (-1.7, 19.5, 1.3), (4.6, 21, 1.4)) + (((-2.0, 7.6, .9), (4.8, 6.2, 1.0), (-2.4, 14, 1.2)) if now else ())):
        _tree(r, (x, y, h(x, y)), k, leaf if not now or i % 2 else None, i + 3)
    back = _get("farhill", (.020, .034, .020), (.075, .095, .048), (.9, .98), .5, .6, 8)
    st.terrain("ridge", 150, 160, lambda x, y: -3 + 12 * st.smooth((y - 48) / 30) + 2.4 * st.fbm(x, y, 9, 6, 4), back, (0, 90))
    tuf = [dr.tuft("yardtuft%d" % i, grass, 50, .34 if now else .12, .15, i) for i in range(2)]
    for i in range(360):
        x, y = r.choice((-1, 1)) * r.uniform(1.75, 7) + 1.2, -1.5 + 22 * r.random() ** 1.4
        if math.hypot(x + 1.1, y + 2.4) > .9 and not (x < 0 and y < -1):
            dr.copy(tuf[i % 2], (x, y, h(x, y) - .02), (0, 0, r.uniform(0, 6)), r.uniform(.5, 1.3))
    if now:
        _steam(ctx, [(1.3, 4.0, .05, 1.0), (1.55, 7.5, .05, 1.3), (-1.4, 6.0, .1, .9), (3.9, 9.4, .1, 1.0), (.9, 12, .05, 1.6), (-3.0, 9.0, .1, 1.1), (2.6, 16, .1, 1.8)], 9, .11, seed=5)
    else:
        # a rounded family car of the time, parked
        paint, chrome, glass, tyre = _get("carblue", (.030, .115, .150), (.070, .215, .265), (.10, .2), 2, .05), _get("boltsteel", (.30, .31, .32), (.55, .56, .57), (.2, .4), 5, .2, metallic=.9), _get("windowdark", (.010, .013, .018), (.030, .038, .050), (.08, .16), 2, .05), _get("tyre", (.008, .008, .009), (.026, .026, .028), (.7, .9), 5, .3)
        C = st.empty("car", (2.25, 5.0, .09))
        prof = [(-1.05, .24), (-1.08, .42), (-.98, .52), (-.40, .56), (-.18, .86), (.42, .88), (.70, .60), (1.02, .56), (1.10, .40), (1.06, .24)]
        W_ = .42
        n_ = len(prof)
        v = [(s * W_ * (.80 if z > .7 else 1), y, z) for s in (-1, 1) for y, z in prof]
        o = st.mesh_obj("carbody", v, [(i, i + 1, n_ + i + 1, n_ + i) for i in range(n_ - 1)] + [tuple(range(n_))[::-1], tuple(range(n_, 2 * n_)), (n_ - 1, 0, n_, 2 * n_ - 1)], paint, False, C)
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments = .07, 4
        st.box("windscreen", (.60, .02, .24), (0, -.30, .71), glass, .02, (-.62, 0, 0), C)
        for s in (-1, 1):
            st.box("sideglass", (.02, .52, .18), (s * .375, .12, .73), glass, .02, (0, s * .28, 0), C)
            for y in (-.68, .70):
                w_ = st.lathe("wheel", [(0, -.07), (.17, -.07), (.20, -.04), (.20, .04), (.17, .07), (0, .07)], tyre, 28, C)
                w_.location, w_.rotation_euler = (s * .40, y, .20), (0, math.pi / 2, 0)
                w_ = st.lathe("hub", [(0, 0), (.10, 0), (.08, .03), (0, .035)], chrome, 20, C)
                w_.location, w_.rotation_euler = (s * .47, y, .20), (0, s * math.pi / 2, 0)
            dr.ball("headlight", .065, st.glow("carlamp", (1, .92, .72), .9), (s * .28, -1.06, .42), C, 1, 16)
        st.tube("bumper", [(-.44, -1.10, .27), (0, -1.14, .27), (.44, -1.10, .27)], .035, chrome, C)
        M = sun._folk()
        for i, (x, y, yaw, arms) in enumerate(((-.62, 3.2, 1.2, ((.3, .4), (1.6, .8))), (-.55, 4.0, 2.2, ((.4, .6), (.3, .5))))):
            g, hh = sun._man((x, y, h(x, y) + .02), yaw, _get("townfolk%d" % i, *((((.13, .035, .030), (.31, .105, .085)) if i else ((.05, .07, .11), (.13, .17, .24)))), (.8, .95), 4, .4, 20), _get("suitgrey", (.036, .038, .044), (.105, .110, .125), (.8, .95), 4, .4, 26), M["skin"], M["hat"], .82, arms)
            dr.swing(g, ctx, .05, .8, i, 2)
        st.light("SUN", (-7, -6, 5), (1, 6, 1), 2.6, (1, .76, .50), .03)
    if now:
        st.light("SUN", (-6, -5, 8), (1, 6, 1), 1.5, (.86, .92, 1), .2)
    st.light("AREA", (-3.4, -4.8, 4.8), (.4, .4, .6), 260 if not now else 200, (1, .84, .64) if not now else (.90, .94, 1), 2.8).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (1.4, 1.4, .6), 210, (.58, .74, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.8), (.55, 2.7, 2.35), ctx.move, ctx.amount, F, 29, (1.3, 5.5, 1.8), 7)
    st.grade((.70, .72, .74) if now else (.88, .62, .44), 13, 75, .42 if now else .28, .6, 1.0, .06 if now else .02)


def cen_dump(ctx):
    """May 1962, dusk: the town dump in an old mine pit, burning on purpose. Volunteers with a hose stand by, and in the pit wall behind the flames an old hole glows."""
    F, r = ctx.frames, random.Random(527)
    sky._daysky((.050, .070, .180), (.96, .46, .28), .62, .5)
    soil = _get("pitsoil", (.030, .024, .020), (.130, .100, .076), (.85, .98), 1.2, .9, 16)
    HX, HZ = 2.35, 1.35

    def h(x, y):
        q = y + 1.0 * st.fbm(x, y, 2.6, 5, 4)
        wall = st.smooth((q - 4.6) / 1.5) + st.smooth((abs(x - 1.0) - 4.4 + .3 * (y - 4)) / 1.6) * st.smooth((y + 2) / 4)
        z = 3.6 * min(1.15, wall) + .14 * st.fbm(x, y, 1.0, 6, 6)
        z = fa._step(z, .55, .8) * .5 + z * .5
        return z * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("pit", 44, 520, h, soil, (0, 14))
    dark = _get("holeblack", (.004, .003, .003), (.018, .012, .010), (.9, .98))
    A, v = 40, []
    for j in range(9):
        u = j / 8
        for i in range(A):
            a = TAU * i / A
            q = (1 - .5 * u) * (1 + .13 * st.fbm(math.cos(a) * 2, math.sin(a) * 2 + u, 1, 4, 3))
            v.append((HX + .85 * q * math.cos(a), 4.35 + 1.6 * u - .15 * (j == 0), HZ - .2 + .72 * q * math.sin(a)))
    st.mesh_obj("oldhole", v, [(j * A + i, j * A + (i + 1) % A, (j + 1) * A + (i + 1) % A, (j + 1) * A + i) for j in range(8) for i in range(A)], dark, True)
    rim = [(HX + .95 * math.cos(TAU * i / 16), 4.30, HZ - .2 + .84 * math.sin(TAU * i / 16)) for i in range(16)]
    for i, p in enumerate(rim):
        s = r.uniform(.22, .36)
        st.rock("rimrock", (s, s, s * .9), soil, i, 3, .3).location = p
    ember = hl._glowlamp(ctx, (HX, 5.2, HZ - .35), 130, .3, 2, (1, .32, .07), .14)
    ember.visible_glossy = False
    st.mesh_obj("emberwall", [(HX - .5, 5.85, HZ - .75), (HX + .5, 5.85, HZ - .75), (HX + .35, 5.9, HZ + .2), (HX - .35, 5.9, HZ + .2)], [(0, 1, 2, 3)], st.glow("coalglow", (1, .22, .03), 5.0), False)
    # rubbish: crates, tyres, tins, a pram wheel, a sofa
    tin, wood, tyre = _get("rusttin", (.110, .050, .024), (.330, .185, .110), (.4, .7), 4, .5, 14, metallic=.6), gs._wood("cratewood", (.080, .050, .028), (.250, .165, .100)), _get("tyre", (.008, .008, .009), (.026, .026, .028), (.7, .9), 5, .3)
    paper = _get("trashpaper", (.36, .32, .26), (.66, .62, .52), (.85, .97), 3, .3)
    heap = lambda x, y: 1.05 * max(0, 1 - ((x - 1.45) / 2.3) ** 2 - ((y - 2.9) / 1.2) ** 2) ** .6
    st.terrain("heap", 7, 160, lambda x, y: max(-.3, heap(x, y - 0) + h(x, y) * .3 + .16 * st.fbm(x, y, .5, 5, 8) - (.25 if heap(x, y) == 0 else 0)), _get("ashheap", (.016, .013, .012), (.090, .072, .058), (.9, .98), 3, 1.0, 26), (1.45, 2.9))
    for i in range(120):
        a, q = r.uniform(0, TAU), r.random() ** .5
        x, y = 1.45 + 2.2 * q * math.cos(a), 2.7 + 1.1 * q * math.sin(a)
        z, t = heap(x, y) + .06, i % 6
        rot = tuple(r.uniform(-.8, .8) for _ in range(2)) + (r.uniform(0, 6),)
        if t == 0:
            o = st.box("crate", (.36, .26, .22), (x, y, z), wood, .01, rot)
        elif t == 1:
            o = st.lathe("tyre", [(.13, -.06), (.22, -.06), (.25, -.03), (.25, .03), (.22, .06), (.13, .06), (.13, -.06)], tyre, 24)
            o.location, o.rotation_euler = (x, y, z), rot
        elif t in (2, 3):
            o = st.lathe("can", [(0, 0), (.07, 0), (.07, .2), (.055, .2), (.055, .03)], tin, 16)
            o.location, o.rotation_euler = (x, y, z), rot
        else:
            s = r.uniform(.08, .20)
            o = st.rock("bag", (s, s, s * .7), paper if t == 4 else tin, i, 2, .4)
            o.location = (x, y, z)
    spots = [(1.45 + r.gauss(0, .8), 2.75 + r.gauss(0, .30), .0, r.uniform(.8, 1.7)) for _ in range(20)]
    hl._fires(ctx, [(x, y, heap(x, y) - .05, s) for x, y, _, s in spots], 4)
    hl._glowlamp(ctx, (1.4, 1.9, 1.7), 520, .8, 3, (1, .46, .14), .12)
    dr.embers(ctx, (1.4, 2.7, 1.4), 70, 5)
    _steam(ctx, [(.9, 3.3, .9, 2.3), (1.6, 3.4, 1.0, 2.8), (2.3, 3.4, .9, 2.3)], 16, .17, (.085, .070, .064), 2.0, 5.2, 7, .55, "dumpsmoke")
    # volunteers with a hose
    M = sun._folk()
    coat = _get("firecoat", (.030, .028, .026), (.095, .088, .076), (.5, .75), 4, .4, 18)
    for i, (x, y, yaw, arms) in enumerate(((3.55, 1.75, -1.9, ((1.1, .5), (1.25, .5))), (4.1, 2.5, -1.6, ((.5, .8), (.4, .6))))):
        g, hh = sun._man((x, y, h(x, y)), yaw, coat, coat, M["skin"], M["hat"], .98, arms)
        for o in list(g.children):
            if o.name.startswith("hat"):
                bpy.data.objects.remove(o)
        st.lathe("firehat", [(.27, -.03), (.26, .0), (.165, .02), (.15, .12), (.08, .19), (0, .20)], _get("firehatred", (.20, .020, .016), (.44, .055, .040), (.25, .45), 3, .2), 28, g).location = (0, .02, 1.83)
        dr.swing(g, ctx, .05, .8, i, 2)
    st.tube("hose", [(3.15, 1.65, 1.10), (3.5, 1.5, .85), (4.0, 1.3, .08), (5.2, 1.0, .06), (6.4, 1.6, .06)], .045, _get("hosecanvas", (.20, .165, .11), (.42, .36, .26), (.8, .95), 4, .4, 20))
    water = dr.hide(dr.ball("waterdrop", 1, st.glow("hosewater", (.80, .88, 1), .9), (0, 0, 0), None, 1, 8))
    for i in range(90):
        ph, dx, dz = r.random(), r.gauss(0, .10), r.gauss(0, .08)
        o = dr.copy(water, (0, 0, 0), (0, 0, 0), .01)
        o.visible_shadow = False
        for f in range(0, F + 2, 2):
            u = (f / ctx.fps * 1.5 + ph) % 1
            o.location = (3.12 - 1.05 * u + dx * u, 1.67 + 1.0 * u, 1.13 + .95 * u - 1.05 * u * u + dz * u)
            o.scale = (.018 + .02 * u,) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    st.light("AREA", (-3.4, -4.8, 4.6), (-.2, -.4, .8), 150, (1, .72, .48), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (1.4, 1.4, .8), 210, (.42, .54, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.5), (.35, 1.7, 2.30), ctx.move, ctx.amount, F, 29, (1.5, 2.8, 1.6), 6)
    st.grade((.50, .26, .20), 12, 60, .30, .7, 1.0, .06)


def _burncoal(name="burncoal", heat=1.0):
    """Coal alight from inside: black, glossy and broken, with cracks that glow red to yellow."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    wa = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.4, "Detail": 6}).outputs[0]
    big = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .55, "Detail": 4}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 7, "Detail": 9, "Roughness": .72, "Distortion": 1.2}).outputs[0]
    col = n.ramp(fine, [(.35, (.006, .006, .007)), (.60, (.030, .028, .030)), (.75, (.075, .070, .068))])
    n.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .32
    k = n.math("ADD", n.math("MULTIPLY", wa, .45), n.math("ADD", n.math("MULTIPLY", big, .75), n.math("MULTIPLY", fine, .30)))
    g = n.add("ShaderNodeMapRange", {"Value": k, "From Min": .78, "From Max": .98}).outputs[0]
    n.link(n.ramp(g, [(0, (0, 0, 0)), (.25, (.35, .015, .002)), (.6, (1, .14, .010)), (1, (1, .52, .10))]), b.inputs["Emission Color"])
    n.link(n.math("MULTIPLY", n.math("POWER", g, 1.6), 5.5 * heat), b.inputs["Emission Strength"])
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", fine, wa), "Strength": 1, "Distance": .12}).outputs[0], b.inputs["Normal"])
    return m


def cen_seam(ctx):
    """In the old mine under the town: wooden props and a cart rail run into the dark, and the coal walls themselves are burning, cracked with red and gold."""
    F, r = ctx.frames, random.Random(1000)
    st.world_color((.012, .006, .004), .4)
    coal = _burncoal()
    A, v, rows = 100, [], 110
    for j in range(rows + 1):
        y = -8 + 26 * j / rows
        for i in range(A):
            a = TAU * i / A
            q = 1 / (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** .25
            q *= 1 + .13 * st.fbm(math.cos(a) * 2.2, math.sin(a) * 2.2 + y * .55, 1, 6, 4) + .05 * st.fbm(math.cos(a) * 8, y * 2 + math.sin(a) * 8, 1, 4, 5)
            w = 3.6 if y > -2 else 3.6 + (-2 - y) * .5
            v.append((1.0 + .5 * math.sin((y - 2) * .16) * st.smooth(y / 6) + w * q * math.cos(a), y, max(-.3, 2.35 + (2.65 if y > -2 else 2.65 + (-2 - y) * .5) * q * math.sin(a))))
    st.mesh_obj("gallery", v, [(j * A + i, j * A + (i + 1) % A, (j + 1) * A + (i + 1) % A, (j + 1) * A + i) for j in range(rows) for i in range(A)], coal, True)
    ash = _get("mineash", (.026, .022, .020), (.120, .100, .088), (.88, .98), 1.4, .8, 22)
    h = lambda x, y: (.12 * st.fbm(x, y, 1.1, 6, 3) + .5 * st.smooth((abs(x - 1.0) - 2.3) / 1.2)) * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("minefloor", 26, 320, h, ash, (0, 4))
    wood, iron = gs._wood("charredprop", (.014, .010, .008), (.080, .050, .032)), _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4)
    for i in range(7):
        y = 1.6 + 2.0 * i
        cx = 1.0 + .5 * math.sin((y - 2) * .16) * st.smooth(y / 6)
        tilt = r.uniform(-.06, .06)
        for s in (-1, 1):
            st.tube("prop", [(cx + s * 2.0, y, -.1), (cx + s * (1.95 + tilt), y, 1.6), (cx + s * 1.85, y, 3.65)], .15, wood)
        st.tube("lintel", [(cx - 2.3, y, 3.72), (cx, y, 3.80 - (.35 if i == 2 else 0)), (cx + 2.3, y, 3.70)], .16, wood)
        for q in (-1.4, -.5, .5, 1.4):
            st.box("lagging", (.24, 1.9, .05), (cx + q, y + 1, 3.93), wood, .01, (0, r.uniform(-.06, .06), 0))
    for s in (-.42, .42):
        st.tube("rail", [(1.0 + s, y, .10) for y in (-1.4, 2, 5, 8)] + [(1.3 + s, 12, .10)], .035, iron)
    for i in range(16):
        st.box("sleeper", (1.25, .16, .07), (1.0, -1.1 + .75 * i, .05), wood, .01, (0, 0, r.uniform(-.06, .06)))
    # a forgotten coal cart
    C = st.empty("cart", (1.0, 3.3, .14))
    st.mesh_obj("cartbox", [(-.42, -.6, .22), (.42, -.6, .22), (.42, .6, .22), (-.42, .6, .22), (-.58, -.74, .95), (.58, -.74, .95), (.58, .74, .95), (-.58, .74, .95)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0)], _get("cartrust", (.050, .022, .012), (.185, .090, .050), (.6, .85), 4, .6, 14, metallic=.4), False, C)
    for x, y in ((-.42, -.38), (.42, -.38), (-.42, .38), (.42, .38)):
        w = st.lathe("cartwheel", [(0, -.04), (.17, -.04), (.19, 0), (.17, .04), (0, .04)], iron, 26, C)
        w.location, w.rotation_euler = (x, y, .15), (0, math.pi / 2, 0)
    for i in range(38):
        s = r.uniform(.09, .20)
        st.rock("coallump", (s, s, s * .8), coal, i, 3, .4, C).location = (r.uniform(-.42, .42), r.uniform(-.56, .56), .92 + r.uniform(0, .12))
    for i in range(70):
        x, y, s = r.uniform(-2.2, 4.3), r.uniform(-.6, 9), r.uniform(.06, .32)
        if abs(x - 1.0) > .75 and math.hypot(x + 1.1, y + 2.4) > 1.4:
            st.rock("coallump", (s, s * .9, s * .8), coal, i, 3, .4).location = (x, y, h(x, y) + s * .3)
    spots = [(x, y, .05, s) for x, y, s in ((-1.75, 3.0, 1.2), (-1.7, 5.2, 1.4), (3.9, 2.4, 1.3), (3.8, 4.6, 1.2), (-1.3, 8.4, 1.6), (3.6, 7.6, 1.6), (1.4, 14.5, 2.6))]
    hl._fires(ctx, spots, 6)
    for i, (x, y, z, p) in enumerate(((-1.6, 2.4, 1.6, 230), (3.7, 2.6, 1.8, 250), (1.2, 7.5, 2.2, 420), (1.4, 13, 2.2, 700))):
        hl._glowlamp(ctx, (x, y, z), p, .7, i, (1, .36, .09), .12)
    dr.embers(ctx, (1.0, 3.0, 1.0), 90, 4)
    st.light("AREA", (-3.0, -4.8, 4.0), (-.2, -.4, .8), 95, (1, .66, .42), 2.2).visible_glossy = False
    st.light("AREA", (4.2, -4.4, 4.4), (1.4, 1.4, 1), 95, (.46, .54, 1), 2.6).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.35), ctx.move, ctx.amount, F, 28, (1.2, 3.2, 1.6), 6)
    st.grade((.20, .055, .020), 9, 34, .36, .75, 1.0, .10)


def cen_garden(ctx):
    """Christmas in Centralia: deep snow everywhere, coloured lights on the house, and one garden bed that is bare, warm and steaming, with ripe red tomatoes on the vines."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1225)
    st.world_stars(1.2, (.008, .016, .050))
    snow = _snowmat()
    GX, GY, GW, GD = 1.45, .75, 1.75, 1.05
    bed = lambda x, y: st.smooth((1 - max(abs(x - GX) / GW, abs(y - GY) / GD) + .10 * st.fbm(x, y, .6, 4, 3)) / .22 + .3)

    def h(x, y):
        z = .20 + .16 * st.fbm(x, y, 2.4, 5, 5) + 3.2 * st.smooth((y - 14) / 16)
        z = z * (1 - _bump(x, y, -1.1, -2.5, 1.5)) + .02 * _bump(x, y, -1.1, -2.5, 1.5)
        return z * (1 - bed(x, y)) - .06 * bed(x, y)
    st.terrain("snowyard", 60, 640, h, snow, (0, 24))
    soil = _get("warmsoil", (.020, .012, .008), (.090, .056, .036), (.55, .85), 2, 1.0, 20)
    st.terrain("bed", 4.6, 240, lambda x, y: (.04 + .08 * math.cos((x - GX) * TAU / .85) ** 2 + .05 * st.fbm(x, y, .3, 4, 4)) if bed(x, y) > .5 else -.3, soil, (GX, GY))
    stem, leaf = _get("vine", (.026, .060, .016), (.090, .165, .045), (.5, .7), 4, .3), _get("tomatoleaf", (.018, .066, .016), (.075, .200, .045), (.45, .7), 4, .4, 12)
    red, grn, cane = _get("tomato", (.46, .018, .010), (.78, .070, .030), (.10, .20), 2, .04), _get("tomatogreen", (.16, .26, .040), (.34, .46, .10), (.12, .22), 2, .04), gs._wood("cane", (.120, .080, .042), (.330, .245, .140))
    for i in range(10):
        x, y = GX - 1.28 + .64 * (i % 5), GY + (.38 if i < 5 else -.42)
        e = st.empty("tomatoplant", (x + r.uniform(-.06, .06), y, .02))
        H = r.uniform(1.15, 1.45) if i < 5 else r.uniform(.95, 1.2)
        st.tube("caneline", [(0, .04, -.1), (.01, .04, H * .6), (.02, .04, H + .18)], .016, cane, e)
        pts = [(.05 * math.sin(q * 1.4 + i), .03 * math.cos(q * 1.7), H * q / 9) for q in range(10)]
        st.tube("vine", pts, .017, stem, e, lambda u: 1.2 - .6 * u)
        for q in range(13):
            p, a = pts[1 + int(q * .62)], q * 2.4 + i
            L = r.uniform(.20, .34)
            b = st.empty("frond", p, e)
            b.rotation_euler = (r.uniform(-.3, .2), r.uniform(-.2, .2), a)
            st.tube("frondrib", [(0, 0, 0), (L * .5, 0, .05), (L, 0, -.02)], .006, stem, b)
            v, f = [], []
            for w in range(4):
                u = .3 + .23 * w
                for s in (-1, 1):
                    k = len(v)
                    z = .05 * math.sin(u * 3)
                    d = .11 * (1.1 - .5 * u)
                    v += [(L * u, 0, z), (L * u + .05, s * d * .6, z + .015), (L * u + .06, s * d * 1.25, z - .02), (L * u - .01, s * d * .7, z)]
                    f.append((k, k + 1, k + 2, k + 3))
            st.mesh_obj("leaflets", v, f, leaf, False, b)
            dr.swing(b, ctx, .05, 1.2, q + i, 1, 4)
        for q in range(r.randrange(4, 7)):
            p, a = pts[2 + q], r.uniform(0, 6)
            s = r.uniform(.065, .105)
            loc = (p[0] + .13 * math.cos(a), p[1] - abs(.13 * math.sin(a)) - .03, p[2] - .05)
            st.tube("truss", [p, ((p[0] + loc[0]) / 2, (p[1] + loc[1]) / 2, p[2] + .02), (loc[0], loc[1], loc[2] + s * .8)], .006, stem, e)
            dr.ball("fruit", s, red if q % 5 or i % 2 else grn, loc, e, .86, 26)
            for w in range(5):
                t = TAU * w / 5
                st.mesh_obj("sepal", [(loc[0], loc[1], loc[2] + s * .84), (loc[0] + s * .3 * math.cos(t - .4), loc[1] + s * .3 * math.sin(t - .4), loc[2] + s * .86), (loc[0] + s * .75 * math.cos(t), loc[1] + s * .75 * math.sin(t), loc[2] + s * .74), (loc[0] + s * .3 * math.cos(t + .4), loc[1] + s * .3 * math.sin(t + .4), loc[2] + s * .86)], [(0, 1, 2, 3)], stem, False, e)
    _steam(ctx, [(GX - 1.0, GY, .05, .85), (GX, GY + .2, .05, .95), (GX + 1.0, GY, .05, .85), (GX + .4, GY - .5, .05, .7)], 9, .085, (.86, .90, .96), 1.9, 4.6, 4, .25)
    # the house with lights along its eaves
    hx, hy = 1.2, 7.2
    _house((hx, hy, h(hx, hy) - .05), .10, 3.2, 2.8, 2.7, 3, True, True, True, 4)
    bulbs = [st.glow("bulb%d" % i, c, 7.0) for i, c in enumerate(((1, .08, .04), (.10, 1, .22), (.12, .34, 1), (1, .62, .10)))]
    c_, s_ = math.cos(.10), math.sin(.10)
    at = lambda x, y, z: (hx + x * c_ - y * s_, hy + x * s_ + y * c_, h(hx, hy) - .05 + z)
    for i in range(37):
        u = i / 18 - 1
        dr.ball("light", .042, bulbs[i % 4], at(u * 1.72, -1.64, 2.7 + 1.47 * (1 - abs(u)) - .13), None, 1, 12)
        dr.ball("light", .034, bulbs[(i + 1) % 4], at(u * 1.6, -2.22, 1.36 - .04 * abs(math.sin(i * .9))), None, 1, 12)
    for x, c in ((-.9, (1, .4, .2)), (.9, (.4, .7, 1))):
        q = st.light("POINT", at(x, -2.8, 2.2), (0, 0, 0), 34, c, .5)
        q.visible_camera = q.visible_glossy = False
    _house((-4.4, 11, h(-4.4, 11) - .05), .2, 2.2, 2.4, 2.4, 1, True, True, True, 7)
    _house((6.6, 11.5, h(6.6, 11.5) - .05), -.2, 2.2, 2.4, 2.5, 2, True, True, True, 8)
    # fence with snow caps, a snow shovel nobody needs
    wood = gs._wood("fencegrey", (.070, .060, .050), (.210, .185, .155))
    for i in range(21):
        x = -4.2 + .52 * i
        if .4 < x < 2.2:
            continue
        z = h(x, 3.6)
        st.box("picket", (.13, .03, .85), (x, 3.6, z + .36), wood, .01)
        st.box("picketsnow", (.15, .06, .05), (x, 3.6, z + .81), snow, .02)
    for i, (x, y, k) in enumerate(((-3.2, 6.0, 1.15), (5.4, 6.4, 1.3))):
        _tree(r, (x, y, h(x, y)), k, None, i + 11)
    flake = dr.hide(dr.ball("flake", 1, st.glow("flakeglow", (.86, .92, 1), .9), (0, 0, 0), None, 1, 8))
    for i in range(170):
        x, y, ph, sp = r.uniform(-5, 7), r.uniform(-3, 9), r.random(), r.uniform(.10, .16)
        o = dr.copy(flake, (0, 0, 0), (0, 0, 0), r.uniform(.010, .022))
        o.visible_shadow = False
        for f in range(0, F + 3, 3):
            u = (f / fps * sp + ph) % 1
            o.location = (x + .3 * math.sin(u * 8 + i), y, 6.5 - 6.4 * u)
            o.keyframe_insert("location", frame=f)
    q = st.light("SPOT", (GX - 1.6, GY - 3.6, 4.4), (GX, GY, .5), 620, (1, .86, .66), .25)
    q.data.spot_size, q.data.spot_blend, q.visible_camera, q.visible_glossy = .72, .8, False, False
    hl._glowlamp(ctx, (GX, GY + .1, .22), 22, .8, 4, (1, .44, .16), .10)
    st.light("SUN", (-5, -2, 8), (1.5, 3, 0), .75, (.52, .68, 1), .05)
    st.light("AREA", (-3.4, -4.8, 4.6), (-.4, -.6, .6), 150, (.86, .90, 1), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -4.2, 4.8), (1.4, 1.0, .6), 130, (.50, .66, 1), 2.8).visible_glossy = False
    st.camera((-.5, -7.6, 2.7), (.40, 1.5, 2.05), ctx.move, ctx.amount, F, 30, (1.4, .8, .9), 5)
    st.grade((.10, .14, .26), 14, 70, .30, .6, 1.0, .10)


def cen_road(ctx):
    """The old highway out of town: asphalt split and buckled like a loaf of bread, painted lines snapped in two, hot steam and a red glow in the crack."""
    F, r = ctx.frames, random.Random(61)
    sky._daysky((.110, .130, .200), (.90, .60, .44), .72, .8)
    X = 1.35
    crackx = lambda y: X + .55 * math.sin(y * .55 + .6) + .28 * st.fbm(0, y, 1.1, 5, 4)

    def rd(x, y):
        c = crackx(y)
        d = x - c
        w = .17 + .11 * st.fbm(3, y, .7, 4, 6) + .12 * math.exp(-((y - 2.4) / 1.6) ** 2)
        side = .24 * (1 if d > 0 else -.35) * math.exp(-abs(d) * .9) * (1 + .6 * math.sin(y * 1.1))
        z = .06 + side + .05 * st.fbm(x, y, 1.4, 5, 3)
        k2 = .035 * max(0, 1 - abs(math.sin(y * 1.15 + .8 * st.fbm(x, y, 1.2, 4, 8)) + .35 * math.sin(x * 1.6)) / .05)
        z = z - k2 - 1.1 * st.smooth((w - abs(d)) / .05)
        return z * (1 - _bump(x, y, -1.1, -2.5, 1.5)) + (.05 * _bump(x, y, -1.1, -2.5, 1.5))
    N, K, v = 340, 560, []
    for j in range(K + 1):
        y = -6.5 + 30 * (j / K) ** 1.35
        for i in range(N + 1):
            x = X + 3.4 * (2 * i / N - 1)
            v.append((x, y, rd(x, y)))
    m = _asphalt()
    road = m.copy()
    road.name = "highwaypaint"
    n = st.Nodes(road.node_tree)
    b = next(q for q in road.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
    old = b.inputs["Base Color"].links[0].from_socket
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    sx = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[0]
    worn = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 5, "Detail": 8, "Roughness": .7}).outputs[0]
    stripe = lambda at_, hw: n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", sx, at_)), hw)
    keep = n.math("GREATER_THAN", worn, .44)
    mix = n.add("ShaderNodeMix", {0: n.math("MULTIPLY", n.math("ADD", stripe(X - .13, .055), stripe(X + .13, .055)), keep), 6: old, 7: (.52, .36, .060, 1)}, data_type="RGBA").outputs[2]
    mix = n.add("ShaderNodeMix", {0: n.math("MULTIPLY", n.math("ADD", stripe(X - 2.9, .06), stripe(X + 2.9, .06)), keep), 6: mix, 7: (.55, .54, .50, 1)}, data_type="RGBA").outputs[2]
    n.link(mix, b.inputs["Base Color"])
    st.mesh_obj("highway", v, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(K) for i in range(N)], road, True)
    st.tube("fire", [(crackx(y), y, -.62) for y in [q * .5 for q in range(-1, 40)]], .20, _burncoal("crackcoal", 1.5))
    for i in range(7):
        y = .8 + 1.5 * i
        hl._glowlamp(ctx, (crackx(y), y, -.10), 42, .12, i, (1, .34, .07), .16)
    # broken slabs thrown up along the crack
    for i in range(46):
        y = r.uniform(-.2, 11)
        s = r.uniform(.07, .26)
        side = r.choice((-1, 1))
        x = crackx(y) + side * r.uniform(.24, .62)
        o = st.rock("slabchunk", (s, s * r.uniform(.6, 1), s * .42), m, i, 2, .35)
        o.location, o.rotation_euler = (x, y, rd(x, y) + s * .20), (r.uniform(-.4, .4), r.uniform(-.4, .4), r.uniform(0, 6))
    grass = _get("yarddry", (.075, .068, .032), (.240, .215, .105), (.85, .98), 1.6, .8, 18)
    verge = lambda x, y: (.02 + .28 * st.smooth((abs(x - X) - 3.4) / 1.6) + .2 * st.fbm(x, y, 2, 5, 3) * st.smooth((abs(x - X) - 3.3) / 1) + 4.5 * st.smooth((abs(x - X) - 6 + .06 * y) / 9) * st.smooth((y - 3) / 14)) if abs(x - X) > 3.3 else -.5
    st.terrain("verge", 60, 380, verge, grass, (0, 24))
    leaf = _leafclump("roadleaf", (.12, .040, .010), (.50, .22, .045))
    for i in range(30):
        s, y = r.choice((-1, 1)), 3.5 + 24 * r.random()
        x = X + s * r.uniform(4.0, 9)
        _tree(r, (x, y, verge(x, y)), r.uniform(1.0, 1.7), leaf if i % 3 else None, i % 6)
    tuf = [dr.tuft("roadtuft%d" % i, grass, 50, .36, .15, i) for i in range(2)]
    for i in range(300):
        s, y = r.choice((-1, 1)), -2 + 20 * r.random() ** 1.3
        x = X + s * r.uniform(3.4, 7)
        dr.copy(tuf[i % 2], (x, y, verge(x, y) - .02), (0, 0, r.uniform(0, 6)), r.uniform(.6, 1.4))
    for i in range(26):
        y = r.uniform(.4, 14)
        dr.copy(tuf[i % 2], (crackx(y) + r.choice((-1, 1)) * r.uniform(.3, .4), y, .10), (0, 0, r.uniform(0, 6)), r.uniform(.3, .6))
    # a warning sign, leaning
    S = st.empty("sign", (4.55, 5.6, .1))
    S.rotation_euler = (0, .10, -.25)
    st.tube("signpost", [(0, .04, -.1), (0, .04, 1.2), (0, .04, 2.3)], .045, _get("signsteel", (.16, .16, .16), (.36, .36, .35), (.4, .6), 4, .4, metallic=.7), S)
    st.box("signboard", (1.25, .04, .95), (0, 0, 2.0), _get("signred", (.32, .030, .020), (.52, .070, .045), (.4, .6), 3, .3), .03, parent=S)
    white = _get("signwhite", (.60, .58, .54), (.80, .78, .73), (.5, .7), 4, .3)
    for t, s, z in (("DANGER", .28, 2.20), ("UNDERGROUND", .135, 1.97), ("MINE FIRE", .17, 1.76)):
        wow._text(t, s, white, (0, -.026, z), parent=S, extrude=.002)
    _steam(ctx, [(crackx(y), y, -.1, s) for y, s in ((.6, .8), (2.2, 1.2), (3.6, 1.2), (5.4, 1.4), (7.6, 1.6), (10, 2.0), (13, 2.4))], 10, .13, (.86, .82, .80), 1.9, 4.0, 6, .45)
    st.light("SUN", (-7, 5, 4), (1.5, 3, 0), 1.9, (1, .72, .50), .04)
    st.light("AREA", (-3.4, -4.8, 4.6), (-.2, -.2, .4), 230, (1, .86, .70), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (1.4, 1.4, .4), 210, (.54, .68, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 3.1), (.35, 1.7, 1.85), ctx.move, ctx.amount, F, 28, (1.4, 2.6, .5), 6)
    st.grade((.72, .56, .48), 12, 60, .36, .6, 1.0, .04)


def cen_hole(ctx):
    """A back yard, 1981: the lawn has opened into a hole breathing hot white steam. A boy in an orange cap hangs on to a tree root at its edge, and his cousin runs and reaches down for him."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1981)
    sky._daysky((.110, .230, .420), (.84, .84, .80), .85, .6)
    X, Y, R = 1.35, 1.35, .95
    grass = _get("lawn", (.038, .066, .020), (.135, .185, .062), (.85, .98), 1.6, .8, 20)

    def h(x, y):
        d = math.hypot(x - X, (y - Y) * 1.0) + .16 * st.fbm(x, y, .7, 5, 4)
        z = .05 * st.fbm(x, y, 1.6, 5, 3) * (1 - _bump(x, y, -1.1, -2.5, 1.5)) + 2.0 * st.smooth((y - 14) / 14)
        return z - .16 * math.exp(-max(0, d - R) / .25) - 4.2 * st.smooth((R - d) / .13)
    st.terrain("lawnside", 60, 200, lambda x, y: h(x, y) if y > 6 or abs(x) > 5 else -5, grass, (0, 26))
    N, v = 420, []
    for j in range(N + 1):
        for i in range(N + 1):
            x, y = -5.2 + 11 * i / N, -7 + 13.4 * j / N
            v.append((x, y, h(x, y)))
    m, n, b = st.material("lawnhole")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.8, "Detail": 9, "Roughness": .65}).outputs[0]
    g = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 22, "Detail": 6}).outputs[0]
    zz = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    k = n.math("ADD", zz, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), .35))
    gr = n.ramp(n.math("ADD", n.math("MULTIPLY", a, .6), n.math("MULTIPLY", g, .4)), [(.36, (.034, .062, .018)), (.62, (.135, .190, .060))])
    er = n.ramp(n.math("ADD", n.math("MULTIPLY", a, .6), n.math("MULTIPLY", g, .4)), [(.36, (.050, .026, .014)), (.62, (.190, .110, .064))])
    n.link(n.add("ShaderNodeMix", {0: n.add("ShaderNodeMapRange", {"Value": k, "From Min": -.18, "From Max": -.08}).outputs[0], 6: er, 7: gr}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .92
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", a, g), "Strength": .9, "Distance": .06}).outputs[0], b.inputs["Normal"])
    st.mesh_obj("lawn", v, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(N) for i in range(N)], m, True)
    # the tree and its roots at the edge
    leaf = _leafclump("springleaf", (.030, .075, .016), (.140, .230, .050))
    _tree(r, (2.95, 2.65, h(2.95, 2.65)), 1.55, leaf, 5)
    bark = bpy.data.materials["bark"]
    for i, pts in enumerate(([(2.85, 2.5, .10), (2.3, 2.1, .03), (1.95, 1.75, -.08), (1.62, 1.55, -.32), (1.45, 1.42, -.62)], [(2.8, 2.6, .10), (2.2, 2.45, .02), (1.7, 2.25, -.06), (1.35, 2.05, -.30), (1.1, 1.9, -.62)], [(2.9, 2.4, .10), (2.7, 1.8, .03), (2.35, 1.35, -.05), (2.1, 1.1, -.35)])):
        st.tube("root", pts, .070 - .012 * i, bark, None, lambda u: 1.35 - .9 * u)
    # the boy: head, arms and chest above the rim, holding the root
    M = sun._folk()
    shirt, jeans = _get("boyshirt", (.36, .20, .030), (.68, .44, .090), (.8, .95), 4, .4, 20), _get("jeans", (.022, .040, .085), (.070, .115, .205), (.85, .97), 5, .4, 26)
    B = st.empty("boy", (1.42, 1.18, -.78))
    g_, hh = sun._man((0, 0, 0), .5, shirt, jeans, M["skin"], M["hat"], .72, ((2.55, .35), (2.35, .55)))
    g_.parent = B
    for o in list(g_.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    orange = _get("caporange", (.52, .13, .010), (.86, .28, .035), (.7, .9), 3, .3, 14)
    st.lathe("cap", [(.155, -.05), (.160, .02), (.135, .10), (.07, .15), (0, .16)], orange, 28, g_).location = (0, .01, 1.82)
    st.box("brim", (.20, .18, .02), (0, -.20, 1.80), orange, .008, parent=g_)
    for f in range(0, F + 2, 2):
        t = f / fps
        up = .42 * st.smooth((f / F - .45) / .5)
        B.location = (1.42 + .02 * math.sin(t * 3.1), 1.18, -.78 + up + .03 * math.sin(t * 2.3))
        B.rotation_euler = (.05 * math.sin(t * 2.6), .07 * math.sin(t * 2.1), 0)
        B.keyframe_insert("location", frame=f)
        B.keyframe_insert("rotation_euler", frame=f)
    c, hh = sun._man((.25, 2.35, 0), 0, _get("cousinshirt", (.050, .115, .060), (.130, .255, .150), (.8, .95), 4, .4, 20), jeans, M["skin"], M["hat"], .88, ((1.75, .15), (1.55, .25)))
    for o in list(c.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    dr.ball("hair", .152, _get("hairdark", (.022, .014, .010), (.080, .052, .036), (.6, .8), 5, .6, 30), (0, .035, 1.80), c, .92, 24)
    for f in range(0, F + 2, 2):
        u = st.smooth(f / F / .42)
        c.location = (-.75 + 1.05 * u, 2.75 - .55 * u, .02 + .05 * abs(math.sin(f / fps * 7)) * (1 - u))
        c.rotation_euler = (.55 * u, 0, .75 + .1 * math.sin(f / fps * 2))
        c.keyframe_insert("location", frame=f)
        c.keyframe_insert("rotation_euler", frame=f)
    _steam(ctx, [(X - .45, Y + .1, -.9, 1.35), (X + .45, Y + .35, -.9, 1.35), (X, Y - .4, -.9, 1.1), (X - .1, Y + .6, -.8, 1.5)], 11, .16, (.92, .92, .92), 2.1, 3.0, 8, .30)
    hl._glowlamp(ctx, (X, Y + .1, -2.6), 120, .5, 2, (1, .40, .12), .14)
    _house((-2.9, 8.6, h(-2.9, 8.6)), .35, 2.4, 2.6, 2.6, 0, False, True, False, 3)
    _house((2.9, 11.5, h(2.9, 11.5)), -.1, 2.4, 2.6, 2.6, 2, False, True, False, 5)
    wood = gs._wood("fencegrey", (.070, .060, .050), (.210, .185, .155))
    for i in range(28):
        x = -5.6 + .46 * i
        st.box("picket", (.13, .03, .80), (x, 5.6, h(x, 5.6) + .38), wood, .01)
    # washing line
    for x in (-3.6, -.7):
        st.tube("linepost", [(x, 4.6, 0), (x, 4.6, .9), (x, 4.6, 1.75)], .035, wood)
    st.tube("line", [(-3.6, 4.6, 1.70), (-2.15, 4.6, 1.60), (-.7, 4.6, 1.70)], .008, wood)
    for i, (x, col) in enumerate(((-3.1, "trimwhite"), (-2.3, "cousinshirt"), (-1.5, "trimwhite"))):
        o = st.box("washing", (.46, .01, .55), (x, 4.6, 1.35), bpy.data.materials[col], 0)
        dr.swing(o, ctx, .12, 1.3, i, 0)
    tuf = [dr.tuft("lawntuft%d" % i, grass, 50, .12, .14, i) for i in range(2)]
    for i in range(380):
        x, y = r.uniform(-5, 6), -2 + 9 * r.random() ** 1.2
        if math.hypot(x - X, y - Y) > R + .22 and math.hypot(x + 1.1, y + 2.4) > .9:
            dr.copy(tuf[i % 2], (x, y, h(x, y) - .01), (0, 0, r.uniform(0, 6)), r.uniform(.5, 1.3))
    st.light("SUN", (-6, -5, 8), (1.5, 2, 0), 2.6, (1, .92, .78), .04)
    st.light("AREA", (-3.4, -4.8, 4.8), (-.2, -.2, .4), 230, (1, .92, .80), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (1.4, 1.2, .4), 220, (.62, .78, 1), 3).visible_glossy = False
    st.camera((-.5, -7.6, 3.6), (.40, 1.5, 1.65), ctx.move, ctx.amount, F, 30, (1.35, 1.4, .4), 5)
    st.grade((.80, .84, .86), 16, 80, .24, .55, 1.0, .04)


ALL = (cen_street, cen_dump, cen_seam, cen_garden, cen_road, cen_hole)
FIRE = ((1, .72, .46), (.46, .58, 1), .85)
_S = dict(at=(-1.15, -2.4, None), scale=.80, yaw=28, outfit="none", calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0))
SETS = {
    "cen_street": dict(_S, hero=(1.3, 5.0, 1.6), look=(1.3, 5.5, 2.0), act="point", cam=((-.5, -8.0, 2.8), (.55, 2.7, 2.35), 29), light=((1, .86, .68), (.56, .74, 1), .95)),
    "cen_dump": dict(_S, hero=(1.5, 2.8, 1.5), look=(1.6, 2.8, 1.8), act="amazed", cam=((-.5, -8.0, 2.5), (.35, 1.7, 2.30), 29), light=FIRE),
    "cen_seam": dict(_S, hero=(1.2, 3.2, 1.5), look=(1.2, 3.4, 2.0), act="brace", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.35), 28), light=FIRE, at=(-1.15, -2.4, 0), front=dict(at=(-.85, -3.0, 0), yaw=0)),
    "cen_garden": dict(_S, hero=(1.4, .8, .9), look=(1.4, .8, 1.0), act="amazed", cam=((-.5, -7.6, 2.7), (.40, 1.5, 2.05), 30), light=((1, .88, .74), (.50, .66, 1), .9), at=(-1.20, -2.2, None), front=dict(at=(-.85, -2.8, None), yaw=0)),
    "cen_road": dict(_S, hero=(1.4, 2.6, .5), look=(1.4, 2.4, .9), act="lean_in", cam=((-.5, -8.0, 3.1), (.35, 1.7, 1.85), 28), light=((1, .84, .68), (.54, .70, 1), .95)),
    "cen_hole": dict(_S, hero=(1.35, 1.4, .4), look=(1.35, 1.4, .8), act="brace", cam=((-.5, -7.6, 3.6), (.40, 1.5, 1.65), 30), light=((1, .94, .82), (.60, .78, 1), 1.0), at=(-1.20, -2.2, None), front=dict(at=(-.85, -2.8, None), yaw=0)),
}
