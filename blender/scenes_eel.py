"""The eel mystery. A river bed full of eels, a Greek marsh where they seem to crawl out of the mud, a student's lab in 1876, a research ship over drifting see-through larvae, the Atlantic with their route glowing across it, and a tagged eel heading into the dark."""
import math
import random

import bpy
import numpy as np

import dressing as dr
import scenes_centralia as ce
import scenes_falls as fa
import scenes_ghost as gs
import scenes_hachi as hc
import scenes_jelly as jl
import scenes_sky as sky
import scenes_sun as sun
import studio as st

TAU = math.tau
_get, _bump = fa._get, fa._bump
SMOOTH = st.smooth


def _eelskin(kind):
    """Slick skin: dark back, pale belly."""
    name = "eelskin" + kind
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    back, belly = dict(yellow=((.030, .034, .014), (.27, .235, .095)), silver=((.016, .020, .028), (.52, .56, .60)), bronze=((.030, .020, .010), (.24, .165, .080)))[kind]
    m, n, b = st.material(name)
    uv = n.add("ShaderNodeAttribute", attribute_name="tone").outputs["Fac"]
    no = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 9, "Detail": 6}).outputs[0]
    t = n.math("ADD", uv, n.math("MULTIPLY", n.math("SUBTRACT", no, .5), .35))
    n.link(n.ramp(t, [(.30, belly), (.62, back)]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .42
    b.inputs["Coat Weight"].default_value = .22
    return m


def _wavekeys(o, base, amp, k, w, ctx, phase):
    """Two shape keys whose mix is a wave travelling down the body: exact, and cheap to draw."""
    o.shape_key_add(name="Basis")
    for name, fn in (("s", math.sin), ("c", math.cos)):
        q = o.shape_key_add(name=name)
        q.slider_min, q.slider_max = -1, 1
        for i, (x, y, z, u) in enumerate(base):
            q.data[i].co = (x + amp(u) * fn(k * u), y, z)
    for f in range(0, ctx.frames + 2, 2):
        a = w * f / ctx.fps + phase
        for name, v in (("s", math.cos(a)), ("c", -math.sin(a))):
            q = o.data.shape_keys.key_blocks[name]
            q.value = v
            q.keyframe_insert("value", frame=f)


def _eel(ctx, loc, yaw, L=2.0, kind="yellow", seed=0, pitch=0.0, amp=.13, speed=4.2, bend=0.0, waves=1.5, parent=None, roll=0.0, fat=1.0):
    """An eel of length L with its head at `loc`, facing -Y at yaw 0, swimming with a travelling wave."""
    M, N = 96, 20
    base, f, tone = [], [], []
    R = .030 * L * fat
    for i in range(M + 1):
        u = i / M
        head = SMOOTH(u / .10)
        w = R * (.42 + .58 * head) * (1 - .10 * math.exp(-((u - .13) / .03) ** 2)) * (1 - SMOOTH((u - .42) / .58) * .86)
        t = R * (.38 + .62 * head) * (1 - .45 * SMOOTH((u - .55) / .45))
        if u < .02:
            w, t = w * math.sqrt(u / .02 + .02), t * math.sqrt(u / .02 + .02)
        if u > .97:
            t *= math.sqrt(max(.02, (1 - u) / .03))
        fin = R * .55 * SMOOTH((u - .32) / .12) * math.sqrt(max(0, 1 - max(0, (u - .9) / .1) ** 2))
        bx, by = (0, u * L) if not bend else (L / bend * (1 - math.cos(bend * u)), L / bend * math.sin(bend * u))
        for q in range(N):
            a = TAU * q / N
            c, s = math.cos(a), math.sin(a)
            top = max(0, s) ** 14 * fin + (max(0, -s) ** 14 * fin * .8 if u > .45 else 0)
            z = t * s + (top if s > 0 else -top)
            base.append((bx + w * c * (.35 if abs(s) > .985 and u > .4 else 1) * math.cos(bend * u), by - w * c * math.sin(bend * u) * (1 if bend else 0), z, u))
            tone.append(.5 + .5 * s)
    for i in range(M):
        for q in range(N):
            f.append((i * N + q, i * N + (q + 1) % N, (i + 1) * N + (q + 1) % N, (i + 1) * N + q))
    f += [tuple(range(N))[::-1], tuple(M * N + q for q in range(N))]
    o = st.mesh_obj("eel", [p[:3] for p in base], f, _eelskin(kind), True, parent)
    at = o.data.attributes.new("tone", "FLOAT", "POINT")
    at.data.foreach_set("value", tone)
    _wavekeys(o, base, lambda u: amp * L * SMOOTH((u - .06) / .5) * (.35 + .65 * u), TAU * waves, speed, ctx, seed * 1.9)
    o.location, o.rotation_euler = loc, (pitch, roll, yaw)
    eye, ring = _get("eelpupil", (.003, .003, .004), (.006, .006, .008), (.05, .1), 2, .02), _get("eeliris", (.42, .28, .06), (.72, .55, .20), (.15, .3), 8, .1, metallic=.4)
    big = 1.5 if kind == "silver" else 1
    for s in (-1, 1):
        dr.ball("eeliris", R * .20 * big, ring, (s * R * .60, L * .036, R * .22), o, 1, 14)
        dr.ball("eelpupil", R * .145 * big, eye, (s * R * .69, L * .034, R * .23), o, 1, 12)
        v = [(s * R * .82, L * .135, -R * .10), (s * R * 1.55, L * .160, R * .12), (s * R * 1.75, L * .190, -R * .05), (s * R * 1.45, L * .200, -R * .30), (s * R * .85, L * .155, -R * .35)]
        st.mesh_obj("pectoral", v, [(0, 1, 2, 3, 4)], _eelskin(kind), True, o)
    return o


def _larvamat():
    name = "larvaskin"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, _ = st.material(name)
    g = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Generated"]}).outputs
    fold = n.math("ABSOLUTE", n.math("SUBTRACT", g[2], .5))
    rib = n.math("POWER", n.math("ABSOLUTE", n.math("SINE", n.math("ADD", n.math("MULTIPLY", g[1], 150), n.math("MULTIPLY", fold, 34)))), 7)
    fac = n.math("POWER", n.add("ShaderNodeLayerWeight", {"Blend": .3}).outputs["Facing"], 2.0)
    rim = n.math("MULTIPLY", n.math("POWER", n.math("MULTIPLY", fold, 2), 7), .9)
    e = n.math("ADD", n.math("ADD", n.math("MULTIPLY", rib, .22), .10), n.math("ADD", rim, n.math("MULTIPLY", fac, .3)))
    em = n.add("ShaderNodeEmission", {"Color": (.62, .90, 1, 1), "Strength": e})
    out = next(q for q in m.node_tree.nodes if q.type == "OUTPUT_MATERIAL")
    n.link(n.add("ShaderNodeAddShader", {0: em.outputs[0], 1: n.add("ShaderNodeBsdfTransparent", {"Color": (.86, .93, .96, 1)}).outputs[0]}).outputs[0], out.inputs["Surface"])
    return m


def _larva(ctx, loc, rot, L=1.0, seed=0, speed=3.0):
    """A leptocephalus: a clear willow leaf with a tiny head, one dark eye and ribs you can count."""
    M, N = 60, 8
    base, f = [], []
    for i in range(M + 1):
        u = i / M
        hh = L * (.018 + .155 * math.sin(math.pi * min(1, max(0, (u - .05) / .95)) ** .85) ** .9) if u > .05 else L * .018 * math.sqrt(u / .05 + .05)
        for q in range(N):
            a = TAU * q / N
            base.append((L * .006 * math.cos(a), u * L, hh * math.sin(a), u))
    for i in range(M):
        for q in range(N):
            f.append((i * N + q, i * N + (q + 1) % N, (i + 1) * N + (q + 1) % N, (i + 1) * N + q))
    o = st.mesh_obj("larva", [p[:3] for p in base], f, _larvamat(), True)
    o.visible_shadow = False
    _wavekeys(o, base, lambda u: .055 * L * SMOOTH((u - .1) / .6), TAU * .9, speed, ctx, seed * 1.7)
    for s in (-1, 1):
        dr.ball("larvaeye", L * .0105, _get("eelpupil", (.003, .003, .004), (.006, .006, .008), (.05, .1), 2, .02), (s * L * .006, L * .030, L * .004), o, 1, 10)
    o.location, o.rotation_euler = loc, rot
    return o


def _weedbed(r, h, n=26, near=1.2):
    greens = [_get("rivergrass%d" % i, *c, (.45, .7), 4, .3) for i, c in enumerate((((.020, .060, .012), (.085, .175, .045)), ((.045, .055, .012), (.170, .180, .055))))]
    out = []
    for i in range(n):
        x, y = r.choice((-1, 1)) * r.uniform(2.4, 6) + 1, r.uniform(near, 9)
        e = st.empty("weed", (x, y, h(x, y) - .05))
        for q in range(9):
            H, a, dx, dy, v = r.uniform(1.0, 3.2), r.uniform(0, 6), r.gauss(0, .16), r.gauss(0, .16), []
            for k in range(13):
                u = k / 12
                w = .030 * math.sin(math.pi * min(1, u * .88 + .12)) + .004
                cx, cy = dx + .30 * u * u + .06 * math.sin(u * 6 + a), dy + .05 * math.cos(u * 5 + a)
                v += [(cx - w, cy, H * u), (cx + w, cy + .02, H * u)]
            st.mesh_obj("blade", v, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(12)], greens[(i + q) % 2], True, e)
        out.append(e)
    return out


def eel_river(ctx):
    """On a river bed. show=day: green sunlit water, eels gliding between stones and long weed. show=night: moonlit water, big silver eels slip past toward the sea."""
    F, r = ctx.frames, random.Random(3)
    night = ctx.p.get("show", "day") == "night"
    if night:
        jl._water(ctx, (.004, .016, .042), (.060, .115, .190), (.006, .026, .052), False, .9)
    else:
        jl._water(ctx, (.020, .070, .050), (.42, .52, .26), (.050, .110, .070), False, 1.0)
    h = lambda x, y: (.16 * st.fbm(x, y, 2.2, 5, 4) + .05 * st.fbm(x, y, .5, 4, 6) + .55 * SMOOTH((abs(x - 1) - 3.2) / 3) + .10 * max(0, y - 5)) * (1 - _bump(x, y, -1.1, -2.5, 1.2))
    st.terrain("riverbed", 40, 300, h, _get("riversand", (.060, .050, .030), (.200, .165, .095), (.75, .95), 1.6, .6, 22), (0, 9))
    stone = [_get("riverstone%d" % i, *c, (.35, .7), 3, .4) for i, c in enumerate((((.050, .052, .048), (.170, .170, .155)), ((.090, .070, .048), (.250, .200, .140)), ((.030, .036, .040), (.110, .125, .130))))]
    for i in range(230):
        x, y = r.uniform(-7, 8), r.uniform(-3.6, 12)
        s = r.uniform(.05, .20) if i > 26 else r.uniform(.30, .75)
        if math.hypot(x + 1.1, y + 2.5) < 1.0 + s or (s > .25 and y < 1.5) or (s > .25 and abs(x - 1.3) < 1.3):
            continue
        o = st.rock("riverstone", (s * 1.2, s, s * .62), stone[i % 3], i % 13, 3, .15)
        o.location, o.rotation_euler = (x, y, h(x, y) + s * .15), (0, 0, r.uniform(0, 6))
    for i, e in enumerate(_weedbed(r, h)):
        dr.swing(e, ctx, .07, .8, i, 1)
    k = "silver" if night else "yellow"
    log = _get("sunkenlog", (.022, .016, .011), (.095, .070, .046), (.7, .95), 3, .9, 12)
    st.tube("log", [(-.6, 4.6, .30), (1.6, 4.0, .55), (4.6, 3.2, .50)], .34, log, None, lambda u: 1.1 - .35 * u)
    st.tube("branch", [(2.2, 3.8, .7), (2.6, 3.5, 1.5), (3.3, 3.4, 2.1)], .10, log, None, lambda u: 1.1 - .7 * u)
    E = [((.35, .6, 1.55), -1.15, 2.7, 0, .11), ((1.1, 2.2, 2.75), -1.45, 2.8, .05, .12), ((-.1, 3.2, 3.8), -1.25, 2.6, 0, .12), ((1.9, 1.2, .62), 1.2, 2.1, 0, .09), ((2.2, 5.2, 4.7), -1.5, 2.8, 0, .12)]
    for i, (p, yaw, L, pit, am) in enumerate(E):
        o = _eel(ctx, p, yaw, L * 1.15, k, i, pit, am * 1.25, 4.6 - .4 * i, roll=(.95, .8, 1.0, .5, .9)[i], fat=1.15)
        d = (math.sin(yaw) * 1, -math.cos(yaw))
        for f in (0, F):
            t = f / ctx.fps
            q = .16 * (1 if i != 3 else .05) * (t - F / ctx.fps / 2)
            o.location = (p[0] + d[0] * q, p[1] + d[1] * q, p[2])
            o.keyframe_insert("location", frame=f)
    st.light("AREA", (-3.4, -4.8, 4.6), (.2, .2, .8), 170, (.92, .96, 1), 2.4).visible_glossy = False
    st.light("AREA", (1.6, -1.8, 6.8), (1.4, 2.0, 1.8), 420 if not night else 300, (.96, 1, .80) if not night else (.62, .78, 1), 2.6).visible_glossy = False
    if night:
        dr.ball("moonabove", 1.0, st.glow("moonwater", (.72, .84, 1), 2.2), (3.0, 20, 13.5), None, .8, 30)
    st.camera((-.5, -8.0, 2.1), (.35, 1.7, 2.35), ctx.move, ctx.amount, F, 29, (1.2, 1.4, 1.9), 5)
    st.grade((.008, .030, .062) if night else (.050, .120, .085), 8, 26, .60, .6, 1.0, .12)


def eel_greek(ctx):
    """Ancient Greece at golden hour: a philosopher and his student crouch over a muddy marsh where eels seem to crawl straight out of the wet earth. A small temple on the hill, olive trees, reeds."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(350)
    sky._daysky((.095, .200, .420), (1.0, .70, .42), 1.0, .5)
    pit = lambda x, y: math.hypot((x - 1.55) / 1.55, (y - 1.7) / 1.25)
    h = lambda x, y: (.10 * st.fbm(x, y, 1.8, 5, 4) + .04 * st.fbm(x, y, .4, 4, 6) - .42 * SMOOTH((1.15 - pit(x, y)) / .35) + 3.4 * SMOOTH((y - 8) / 12) * SMOOTH((x + 12) / 9) + .5 * st.fbm(x, y, 6, 5, 2) * SMOOTH((y - 7) / 5)) * (1 - _bump(x, y, -1.1, -2.5, 1.2))
    st.terrain("marsh", 60, 420, h, _get("greekearth", (.095, .070, .036), (.310, .235, .125), (.8, .97), 1.4, .8, 20), (0, 20))
    mud = _get("wetmud", (.022, .015, .009), (.085, .060, .038), (.10, .32), 2.0, .7, 14)
    st.terrain("mud", 3.6, 150, lambda x, y: -.20 + .06 * st.fbm(x, y, .5, 4, 3) if pit(x, y) < 1.12 else -.8, mud, (1.55, 1.7))
    for i, (x, y, yaw, L, p, b, a) in enumerate(((1.0, 1.15, .4, 1.35, -.98, .5, .05), (1.95, 1.0, -.5, 1.15, -.86, -.7, .06), (1.5, 1.9, 1.0, 1.55, -1.10, .8, .05), (2.45, 1.8, -1.0, 1.2, -.92, .6, .06), (.65, 2.0, 1.3, 1.1, -.80, -.6, .06), (1.6, .45, .1, 1.3, -.10, 1.2, .07), (2.3, 2.5, 2.4, 1.2, -.08, -1.5, .07))):
        H = L * .62 * math.sin(-p)
        o = _eel(ctx, (x, y, -.14 + H), yaw, L * 1.15, "silver" if i % 2 else "yellow", i, p, a * 2.2, 2.6 + .2 * i, b * 2.6, 1.0, fat=1.7)
        for f in range(0, F + 6, 6):
            o.location.z = -.14 + H + .07 * math.sin(f / fps * 1.3 + i)
            o.keyframe_insert("location", frame=f)
        if p < -.5:
            q = st.lathe("mudring", [(.05, .06), (.11, .07), (.20, .0), (.24, -.05)], mud, 24)
            q.location = (x + math.sin(yaw) * -L * .5 * math.cos(p), y + L * .5 * math.cos(p) * math.cos(yaw), -.17)
    for i in range(20):                                       # mud bubbles swelling
        x, y = 1.55 + r.uniform(-1.2, 1.2), 1.7 + r.uniform(-.9, .9)
        o = dr.ball("mudbubble", r.uniform(.04, .09), mud, (x, y, -.17), None, .7, 16)
        for f in range(0, F + 6, 6):
            o.scale.z = .5 + .3 * math.sin(f / fps * 1.4 + i)
            o.keyframe_insert("scale", frame=f)
    reed, tan = _get("reedgreen", (.050, .075, .018), (.180, .215, .065), (.6, .85), 5, .3), _get("reedtip", (.090, .046, .018), (.230, .130, .060), (.85, .97), 6, .5)
    for i in range(100):
        a = r.uniform(.15, math.pi - .15) if i % 5 else r.uniform(-.7, .1)
        x, y = 1.55 + 1.9 * r.uniform(.95, 1.35) * math.cos(a), 1.7 + 1.5 * r.uniform(1.0, 1.5) * math.sin(a)
        H, lx = r.uniform(1.0, 2.0), r.uniform(-.2, .3)
        e = st.empty("reed", (x, y, h(x, y) - .1))
        st.tube("reed", [(0, 0, 0), (lx * .3, 0, H * .5), (lx, 0, H)], .012, reed, e)
        st.tube("reedleaf", [(lx * .1, 0, H * .3), (lx * .3 + .14, 0, H * .62), (lx + .36, 0, H * .70)], .014, reed, e, lambda u: 1.2 - 1.1 * u)
        if i % 3 == 0:
            st.tube("reedtip", [(lx, 0, H - .04), (lx, 0, H + .08), (lx, 0, H + .20)], .034, tan, e)
        dr.swing(e, ctx, .03, 1.0, i, 1)
    leaf = ce._leafclump("olive", (.060, .075, .036), (.215, .240, .140), 60, .22)
    for x, y, k, s in ((-3.6, 6.5, 1.2, 4), (6.0, 6.8, 1.3, 9), (-6.4, 11, 1.4, 6), (8.4, 12, 1.4, 3)):
        ce._tree(r, (x, y, h(x, y)), k, leaf, s)
    # temple
    marble = _get("marblewarm", (.46, .38, .28), (.80, .70, .55), (.5, .8), 1.4, .35, 16)
    T = st.empty("temple", (2.7, 19.5, h(2.7, 19.5) - .55))
    T.rotation_euler = (0, 0, -.42)
    for i in range(3):
        st.box("step", (6.6 - .4 * i, 9 - .4 * i, .22), (0, 0, -.35 + .22 * i), marble, .02, parent=T)
    st.box("footing", (6.7, 9.1, 2.0), (0, 0, -1.4), marble, .02, parent=T)
    prof = [(.31, 0), (.30, .8), (.275, 1.8), (.24, 2.9), (.26, 2.95), (.36, 3.06), (.36, 3.16)]
    for i in range(6):
        for j in range(8):
            if i in (0, 5) or j in (0, 7):
                st.lathe("column", prof, marble, 20, T).location = (-2.6 + 1.04 * i, -3.8 + 1.08 * j, .15)
    st.box("entablature", (6.1, 8.5, .55), (0, 0, 3.58), marble, .02, parent=T)
    st.mesh_obj("pediment", [(-3.2, y, 3.85) for y in (-4.4, 4.4)] + [(3.2, y, 3.85) for y in (-4.4, 4.4)] + [(0, y, 5.1) for y in (-4.4, 4.4)], [(0, 2, 4), (1, 5, 3), (0, 4, 5, 1), (2, 3, 5, 4), (0, 1, 3, 2)], marble, False, T)
    # philosopher and student
    M = sun._folk()
    for i, (x, y, yaw, k, arms) in enumerate(((3.45, 2.2, -1.25, 1.12, ((1.15, .35), (.4, 1.3))), (3.35, 3.3, -.85, .92, ((.3, .5), (.7, 1.5))))):
        linen, cloak = _get("linen%d" % i, *(((.46, .42, .34), (.78, .73, .62)), ((.42, .30, .16), (.68, .52, .32)))[i], (.8, .95), 4, .5, 18), _get("cloak%d" % i, *(((.060, .100, .190), (.165, .240, .380)), ((.150, .055, .030), (.330, .140, .085)))[i], (.8, .95), 4, .6, 16)
        beard = _get("greybeard", (.30, .29, .27), (.62, .60, .56), (.8, .95), 9, .8) if not i else None
        g, hh = sun._man((x, y, h(x, y)), yaw, linen, M["skin"], M["skin"], M["hat"], k, arms, beard)
        for o in list(g.children):
            if o.name.startswith("hat"):
                bpy.data.objects.remove(o)
        dr.ball("hair", .130, beard or _get("blackhair", (.006, .006, .008), (.028, .026, .030), (.4, .7), 7, .5), (0, .025, 1.745), g, .92, 20)
        st.lathe("robe", [(.21, 1.05), (.235, .80), (.25, .45), (.27, .16), (.25, .15), (.22, .5)], linen, 30, g).scale = (1.05, .85, 1)
        st.tube("drape", [(-.24, -.05, 1.42), (-.05, -.20, 1.22), (.20, -.16, 1.02), (.27, .02, .92)], .075, cloak, g)
        st.lathe("cloakskirt", [(.24, 1.00), (.262, .80), (.275, .55), (.285, .38), (.262, .40), (.23, .8)], cloak, 30, g).scale = (1.05, .87, 1)
        g.rotation_euler.x = .16
        dr.swing(g, ctx, .05, .8, i, 2)
    st.light("SUN", (-7, -3, 4.5), (1, 3, 1), 3.4, (1, .80, .54), .03)
    st.light("AREA", (-3.4, -4.8, 4.6), (.2, .2, .8), 220, (1, .92, .80), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -3.8, 5.0), (1.5, 1.6, .4), 240, (1, .86, .66), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.9), (.45, 1.7, 2.15), ctx.move, ctx.amount, F, 28, (1.6, 1.8, .8), 6)
    st.grade((.98, .74, .50), 18, 90, .20, .6, 1.0, .06)


def eel_lab(ctx):
    """A marine lab in Trieste, 1876: shelves of preserved specimens, trays of eels, a brass microscope, a gas lamp, a harbour window, and a dark-bearded young student who has clearly had enough."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1876)
    P = hc._pal()
    st.world_color((.030, .030, .036), .5)
    wood = gs._wood("labwood", (.052, .029, .016), (.170, .098, .054))
    st.box("floor", (16, 16, .1), (0, 2, -.05), gs._planks("labplanks", (.050, .031, .019), (.160, .105, .066), .26), 0)
    wall = _get("labwall", (.060, .095, .085), (.150, .205, .185), (.8, .95), 1.6, .3, 14)
    st.box("wall", (16, .3, 9), (0, 5.2, 4.5), wall, 0)
    st.box("wainscot", (16, .1, 1.25), (0, 5.0, .62), wood, .01)
    room = set(bpy.data.objects)
    # window over the harbour
    WX, WZ = 2.75, 3.0
    st.box("harbour", (2.0, .04, 2.6), (WX, 5.02, WZ), st.glow("dusksky", (.98, .56, .30), .9), 0)
    st.box("sea", (2.0, .03, .85), (WX, 4.99, WZ - .88), st.glow("dusksea", (.30, .27, .33), .8), 0)
    dk = st.glow("silhouette", (.050, .045, .060), 1.0)
    for x, s in ((-.45, 1.0), (.35, .75)):                    # moored boats
        st.mesh_obj("boat", [(WX + x - .34 * s, 4.96, WZ - .62), (WX + x + .34 * s, 4.96, WZ - .62), (WX + x + .24 * s, 4.96, WZ - .78), (WX + x - .24 * s, 4.96, WZ - .78)], [(0, 1, 2, 3)], dk, False)
        st.box("mast", (.022, .01, 1.0 * s), (WX + x, 4.96, WZ - .62 + .5 * s), dk, 0)
        st.mesh_obj("sail", [(WX + x + .03, 4.955, WZ - .52), (WX + x + .30 * s, 4.955, WZ - .50), (WX + x + .03, 4.955, WZ + .32 * s)], [(0, 1, 2)], dk, False)
    for q in (-1, -.34, .34, 1):
        st.box("mullion", (.07, .1, 2.7), (WX + q, 4.94, WZ), wood, .01)
    for q in (-1.32, -.44, .44, 1.32):
        st.box("mullion", (2.1, .1, .07), (WX, 4.94, WZ + q), wood, .01)
    # shelves of jars
    fluid = [dr.glass("jarglass", (.90, .88, .66), .9), st.glow("brine", (.40, .34, .16), .32)]
    for z in (1.85, 2.80, 3.75):
        st.box("shelf", (3.9, .45, .07), (.10, 4.78, z), wood, .01)
        for x in (-1.75, 1.95):
            st.box("bracket", (.06, .36, .26), (x, 4.8, z - .16), wood, .01)
        for i in range(7):
            x, H, R = -1.55 + .56 * i, r.uniform(.45, .78), r.uniform(.13, .19)
            e = st.empty("jar", (x, 4.70, z + .04))
            st.lathe("brine", [(0, 0), (R * .92, 0), (R * .92, H * .84), (0, H * .84)], fluid[1], 26, e)
            st.lathe("jarglass", [(R, 0), (R, H * .92), (R * .86, H), (R * .9, H + .02)], fluid[0], 30, e)
            st.lathe("jarlid", [(0, .07), (R * .95, .06), (R * .95, 0), (0, 0)], P["dark"], 26, e).location = (0, 0, H)
            st.box("label", (R * 1.1, .006, .11), (0, -R - .004, H * .22), _get("labelpaper", (.50, .43, .30), (.74, .66, .50), (.8, .95), 5, .2), 0, parent=e)
            pts = [(R * .55 * math.cos(q * .55 + i), -R * .45 + R * .30 * math.sin(q * .55 + i), H * (.16 + .62 * q / 22)) for q in range(23)]
            st.tube("coiledeel", pts, R * .17, _eelskin("silver" if i % 2 else "bronze"), e, lambda u: 1.1 - .75 * u)
    # bench
    X, Y, T = 1.55, 2.3, 1.12
    st.box("benchtop", (4.4, 1.6, .10), (X, Y, T - .05), wood, .02)
    st.box("benchfront", (4.1, .08, .75), (X, Y - .62, T - .48), wood, .01)
    for i in range(4):
        st.box("drawer", (.92, .05, .30), (X - 1.53 + 1.02 * i, Y - .68, T - .30), wood, .015)
        dr.ball("drawerknob", .035, P["brass"], (X - 1.53 + 1.02 * i, Y - .73, T - .30), None, 1, 14)
    for x in (-1.95, 1.95):
        for y in (-.6, .6):
            st.box("benchleg", (.14, .14, T), (X + x, Y + y, T / 2), wood, .01)
    tin = _get("tintray", (.32, .33, .34), (.60, .61, .62), (.25, .45), 4, .2, metallic=.8)
    for i, (x, y, yaw, w) in enumerate(((X + .10, Y - .40, .04, 1.25), (X + 1.42, Y - .30, -.08, 1.15))):
        e = st.empty("tray", (x, y, T))
        e.rotation_euler = (.50, 0, yaw)                      # propped up at the back
        e.location.z += .19
        st.box("trayfloor", (w, .72, .02), (0, 0, .015), tin, .005, parent=e)
        for s in (-1, 1):
            st.box("trayedge", (w, .02, .09), (0, s * .36, .05), tin, .005, parent=e)
            st.box("trayedge", (.02, .72, .09), (s * w / 2, 0, .05), tin, .005, parent=e)
        for j in range(3):
            _eel(ctx, (w * .43 - .06 * j, -.20 + .20 * j, .075), 1.57 + .05 * j, w * .86, ("silver", "bronze", "yellow")[(i + j) % 3], j, 0, .045, .001, 0, 1.2 + .2 * j, e)
    b = P["brass"]
    e = st.empty("microscope", (X - .28, Y + .02, T))
    e.rotation_euler, e.scale = (0, 0, .5), (1.1,) * 3
    st.box("scopefoot", (.30, .36, .05), (0, 0, .025), P["iron"], .02, parent=e)
    st.tube("scopearm", [(0, .14, .05), (0, .17, .30), (0, .10, .52)], .028, b, e)
    st.box("stage", (.24, .22, .025), (0, -.02, .25), P["iron"], .005, parent=e)
    st.tube("scopetube", [(0, -.03, .32), (0, -.01, .52), (0, .02, .74)], .042, b, e)
    st.tube("eyepiece", [(0, .02, .74), (0, .022, .78), (0, .028, .82)], .052, P["iron"], e)
    st.lathe("focus", [(0, -.03), (.045, -.03), (.045, .03), (0, .03)], b, 24, e).location = (.06, .10, .46)
    dr.ball("mirror", .055, dr.glass("mirrorglass", (.9, .95, 1), 1.4), (0, -.04, .13), e, .3, 18)
    TX, TZ = X - 1.25, T                                      # a tank with a live eel
    glass = dr.glass("tankglass", (.70, .92, .86), .55)
    st.box("tankwater", (1.25, .55, .74), (TX, Y + .10, TZ + .41), dr.glass("tankwater", (.30, .62, .50), .35), 0)
    st.box("tankback", (1.25, .02, .74), (TX, Y + .40, TZ + .41), st.glow("tankback", (.10, .24, .19), .8), 0)
    st.box("tankglass", (1.32, .62, .86), (TX, Y + .10, TZ + .45), glass, 0)
    for x in (-.66, .66):
        for y in (-.31, .31):
            st.box("tankedge", (.035, .035, .90), (TX + x, Y + .10 + y, TZ + .45), b, 0)
    for z in (.02, .89):
        for y in (-.31, .31):
            st.box("tankedge", (1.35, .035, .04), (TX, Y + .10 + y, TZ + z), b, 0)
    for i in range(30):
        st.rock("tankpebble", (.05, .045, .035), P["stone"], i % 7, 2, .2).location = (TX + r.uniform(-.55, .55), Y + .1 + r.uniform(-.2, .2), TZ + .06)
    _eel(ctx, (TX + .48, Y - .02, TZ + .55), 1.45, 1.05, "yellow", 1, .16, .17, 3.4, roll=-1.2, fat=1.35)
    q = st.light("AREA", (TX, Y + .10, TZ + 1.5), (TX, Y + .1, TZ), 22, (.80, 1, .90), .9)
    q.visible_camera = q.visible_glossy = False
    # lamp, papers, ink, jar with live-looking eel
    LX, LY = X + 1.05, Y + .35
    st.lathe("lampbase", [(0, 0), (.15, 0), (.14, .04), (.05, .07), (.045, .24), (.13, .30), (.14, .38), (.07, .44), (0, .44)], b, 34).location = (LX, LY, T)
    st.lathe("chimney", [(.055, 0), (.085, .08), (.055, .20), (.045, .42)], dr.glass("lampglass", (1, .90, .72), .8), 28).location = (LX, LY, T + .45)
    dr.flame(ctx, (LX, LY, T + .47), .15, 80, None, 2)
    paper = _get("labelpaper", (.50, .43, .30), (.74, .66, .50), (.8, .95), 5, .2)
    ink = _get("printink", (.012, .012, .014), (.040, .038, .040), (.7, .9), 5, .1)
    for i in range(7):
        e = st.empty("sheet", (X + .75 + r.uniform(-.35, .3), Y - .52 + r.uniform(-.06, .06), T + .004 + .004 * i))
        e.rotation_euler = (0, 0, r.uniform(-.6, .6))
        st.box("sheet", (.34, .44, .003), (0, 0, 0), paper, 0, parent=e)
        for j in range(8):
            st.box("inkline", (.26 * r.uniform(.6, 1), .010, .001), (-.01, .17 - .045 * j, .003), ink, 0, parent=e)
    for i in range(16):                                       # crumpled notes on the floor
        x, y = r.uniform(-.2, 3.8), r.uniform(-1.2, 1.2)
        st.rock("crumple", (.09, .08, .075), paper, i % 7, 2, .5).location = (x, y, .06)
    # the student
    g = hc._suit((X + .42, Y + .98, 0), -.05, 3, 1.18, ((.95, 1.95), (.55, .75)), False)
    bh = bpy.data.materials["blackhair"]
    dr.ball("beard", .100, bh, (0, -.055, 1.630), g, 1.0, 18)
    st.box("collar", (.16, .05, .05), (0, -.075, 1.50), _get("stripewhite", (.56, .54, .50), (.82, .80, .75), (.6, .85), 3, .3), .01, parent=g)
    st.mesh_obj("bowtie", [(-.07, -.135, 1.50), (0, -.135, 1.475), (.07, -.135, 1.50), (.07, -.135, 1.44), (0, -.135, 1.465), (-.07, -.135, 1.44)], [(0, 1, 4, 5), (1, 2, 3, 4)], ink, False, g)
    g.rotation_euler.x = .10
    dr.swing(g, ctx, .06, .7, 0, 2)
    G = st.empty("furniture", (1.25 * -.5, 5.03 * -.5, 0))     # everything but the room itself, half as big again
    G.scale = (1.5,) * 3
    for o in set(bpy.data.objects) - room:
        if o.parent is None and o is not G and o.location.z > -400 and not o.users_scene == ():
            o.parent = G
    q = st.light("AREA", (3.2, 3.6, 4.6), (1.5, 0, .8), 130, (1, .62, .36), 1.8)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -4.6, 4.6), (-.2, .2, .8), 190, (1, .90, .74), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -3.4, 5.2), (1.6, 2.0, 1.4), 210, (1, .84, .62), 2.8).visible_glossy = False
    st.light("AREA", (.2, 2.4, 6.6), (.4, 4.6, 3.2), 90, (.80, .92, .90), 2).visible_glossy = False
    st.camera((-.5, -7.6, 3.3), (.45, 1.6, 2.25), ctx.move, ctx.amount, F, 29, (1.7, 1.2, 2.0), 6)
    st.grade(bloom=.45, threshold=1.0, exposure=.10)


def eel_sargasso(ctx):
    """Under the Sargasso Sea: golden rafts of weed float overhead beside the hull of an old research ship trailing a fine net, and clear leaf-shaped baby eels drift everywhere, smaller and smaller."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1922)
    jl._water(ctx, (.003, .040, .115), (.075, .42, .62), (.006, .080, .165), False, 1.0)
    h = lambda x, y: (.22 * st.fbm(x, y, 2.4, 5, 4) + .06 * st.fbm(x, y, .6, 4, 6) + .12 * max(0, y - 4)) * (1 - _bump(x, y, -1.1, -2.5, 1.2))
    st.terrain("seafloor", 40, 260, h, _get("deepsand", (.050, .075, .085), (.170, .220, .220), (.8, .95), 1.6, .6, 20), (0, 9))
    gold = _get("sargassum", (.150, .085, .010), (.500, .330, .060), (.5, .8), 5, .4)
    clump = dr.hide(ce._leafclump("sargclump", (.150, .085, .010), (.500, .330, .060), 70, .30))
    for i in range(30):
        cx, cy = r.uniform(-6, 7), r.uniform(1.5, 11)
        if 1.1 < cx < 5.5 and 4 < cy < 9.6:
            continue
        e = st.empty("weedraft", (cx, cy, 7.3 + .05 * cy))
        for q in range(9):
            dr.copy(clump, (r.gauss(0, .55), r.gauss(0, .55), r.gauss(-.05, .12)), (r.uniform(0, 6), r.uniform(0, 6), 0), r.uniform(.7, 1.3), e)
            dr.ball("floatbladder", .045, gold, (r.gauss(0, .5), r.gauss(0, .5), r.uniform(-.25, .05)), e, 1, 10)
        dr.swing(e, ctx, .05, .7, i, 1)
    # ship's hull from below
    hull, keel = _get("copperhull", (.040, .075, .062), (.150, .200, .165), (.5, .8), 2, .6, 12), _get("sunkenlog", (.022, .016, .011), (.095, .070, .046), (.7, .95), 3, .9, 12)
    S = st.empty("ship", (3.2, 7.2, 7.7))
    S.rotation_euler = (0, .02, .28)
    v = []
    NN, KK = 40, 16
    for i in range(NN + 1):
        u = i / NN
        w = 1.35 * math.sin(math.pi * min(1, .06 + u * .97)) ** .55
        for k in range(KK + 1):
            a = math.pi * k / KK
            v.append((-5.0 + 10 * u, w * math.cos(a), -1.75 * math.sin(a) ** .8 * (.35 + .65 * math.sin(math.pi * min(1, .1 + u * .9)) ** .5)))
    st.mesh_obj("hull", v, [(i * (KK + 1) + k, i * (KK + 1) + k + 1, (i + 1) * (KK + 1) + k + 1, (i + 1) * (KK + 1) + k) for i in range(NN) for k in range(KK)], hull, True, S)
    st.box("keel", (9.0, .14, .22), (0, 0, -1.80), keel, .02, parent=S)
    st.box("rudder", (.75, .10, 1.7), (4.95, 0, -.95), keel, .02, parent=S)
    pr = st.empty("propeller", (4.45, 0, -1.25), S)
    for i in range(3):
        o = dr.ball("blade", .30, hc._pal()["brass"], (0, .26 * math.cos(TAU * i / 3), .26 * math.sin(TAU * i / 3)), pr, 1, 18)
        o.scale, o.rotation_euler = (.12, .55, 1.0), (TAU * i / 3 - math.pi / 2, 0, .5)
    for f in (0, F):
        pr.rotation_euler = (f / fps * 2.4, 0, 0)
        pr.keyframe_insert("rotation_euler", frame=f)
    for c in pr.animation_data.action.fcurves:
        for q in c.keyframe_points:
            q.interpolation = "LINEAR"
    # plankton net on a line
    NX, NY, NZ = 2.95, 4.6, 3.9
    N = st.empty("net", (NX, NY, NZ))
    N.rotation_euler = (0, 1.05, .15)
    st.tube("netring", [(.62 * math.cos(TAU * i / 40), .62 * math.sin(TAU * i / 40), 0) for i in range(41)], .035, hc._pal()["brass"], N)
    mesh = _get("netthread", (.40, .40, .34), (.70, .70, .60), (.8, .95), 6, .2)
    prof = lambda t: (.62 * (1 - t) ** .8 + .07, -2.1 * t)
    for i in range(26):
        a = TAU * i / 26
        st.tube("netline", [(prof(t / 10)[0] * math.cos(a), prof(t / 10)[0] * math.sin(a), prof(t / 10)[1]) for t in range(11)], .006, mesh, N)
    for t in range(1, 20):
        R, z = prof(t / 20)
        st.tube("nethoop", [(R * math.cos(TAU * i / 26), R * math.sin(TAU * i / 26), z) for i in range(27)], .005, mesh, N)
    st.lathe("netcup", [(0, -.30), (.085, -.30), (.085, 0), (0, 0)], hc._pal()["brass"], 24, N).location = (0, 0, -2.08)
    for i in range(3):
        a = TAU * i / 3
        st.tube("bridle", [(.62 * math.cos(a), .62 * math.sin(a), 0), (.3 * math.cos(a), .3 * math.sin(a), .4), (0, 0, .85)], .012, mesh, N)
    N.keyframe_insert("rotation_euler", frame=0)
    dr.swing(N, ctx, .06, .8, 1, 2)
    st.tube("towline", [(NX + .74, NY + .1, NZ + .43), (NX + .5, NY + 1.2, NZ + 2.2), (2.6, 6.9, 6.2)], .018, mesh)
    # larvae, big and near to tiny and far
    big = [((.05, .3, 2.05), (.10, .10, -1.25), 1.75), ((1.25, 1.1, 3.35), (-.12, .15, -1.75), 1.5), ((.35, 1.8, 4.65), (.1, -.1, -1.2), 1.25), ((1.35, -.2, 1.05), (.12, .1, -1.6), 1.05), ((-1.6, 2.4, 3.5), (0, .1, -1.9), 1.2)]
    small = [((r.uniform(-3.4, 5), r.uniform(1.5, 8), r.uniform(1.0, 6.4)), (r.uniform(-.4, .4), r.uniform(-.2, .2), r.uniform(-2.3, -.8)), r.uniform(.28, .75)) for _ in range(34)]
    for i, (p, rot, L) in enumerate(big + small):
        o = _larva(ctx, p, rot, L, i, 3.4 - .3 * (i % 4))
        for f in range(0, F + 6, 6):
            t = f / fps
            o.location = (p[0] + .05 * t + .08 * math.sin(t * .7 + i), p[1], p[2] + .10 * math.sin(t * .6 + i * 1.3))
            o.keyframe_insert("location", frame=f)
    st.light("AREA", (-3.4, -4.8, 4.6), (.2, .2, .8), 190, (.86, .95, 1), 2.4).visible_glossy = False
    st.light("AREA", (2.6, 3.0, 9.2), (2.8, 6, 6), 700, (.80, .96, 1), 3).visible_glossy = False
    st.light("AREA", (1.5, .5, 1.0), (2.8, 6.5, 6.6), 260, (.50, .82, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 1.9), (.35, 1.7, 2.95), ctx.move, ctx.amount, F, 27, (1.0, .8, 2.6), 5)
    st.grade((.008, .080, .170), 9, 30, .60, .6, 1.0, .12)


AMERICA = ((-100, 60), (-78, 60), (-65, 59), (-61, 56), (-56, 52.5), (-60, 50.2), (-66, 50.2), (-64.5, 48.5), (-61, 46), (-66, 44), (-70, 43.5), (-70, 41.8), (-74, 40.5), (-76, 37), (-75.6, 35.3), (-79, 33.3), (-81.3, 31), (-80.2, 27), (-80.4, 25.2), (-81.8, 26), (-82.8, 28.5), (-84.2, 30), (-89, 30), (-94, 29.5), (-97.3, 27.5), (-97.5, 22), (-95.5, 18.5), (-91, 18.6), (-90, 21), (-87, 21.4), (-88, 16), (-83.5, 15), (-83.5, 11), (-80, 9), (-77, 8.5), (-75, 11), (-71.5, 12.3), (-64, 10.5), (-61, 10), (-57, 6), (-51, 4.5), (-50, 0), (-100, 0))
AFRICA = ((30, 0), (9, 0), (9.5, 4), (5, 5.5), (1, 6), (-4, 5.2), (-7.7, 4.4), (-13, 8.5), (-17, 12.5), (-17.4, 14.8), (-16.3, 19), (-17, 21), (-14.5, 26), (-10, 29.5), (-9.5, 32), (-6.3, 35.3), (-2, 35.2), (3, 36.8), (10, 37.2), (11, 34), (20, 32), (30, 31.5))
EUROPE = ((30, 41), (22, 37), (20, 40), (19.5, 42), (13.5, 45.5), (12.5, 44), (16, 42), (18.3, 40), (16.5, 39), (15.8, 38), (14, 41), (10.5, 43), (7, 43.7), (3.2, 43), (3, 41.8), (0, 39.5), (0, 38.6), (-2, 36.8), (-5.5, 36.3), (-9, 37), (-9.5, 38.7), (-9, 43), (-1.5, 43.4), (-1.2, 46), (-4.6, 48.2), (-1.5, 48.7), (-1.5, 49.7), (1.5, 50.8), (4.5, 52.5), (8.5, 54), (8.2, 57), (10.5, 57.6), (10.8, 54.4), (14, 54.2), (19, 54.5), (21.5, 57), (24, 59), (30, 60))
NORTH = ((30, 66), (24, 65.5), (21, 63.5), (17.2, 61.5), (18.8, 59.8), (16.5, 57), (14.3, 55.5), (12.8, 55.6), (11, 59), (8, 58), (5.3, 59), (5, 62), (12, 66), (17, 69), (30, 71))
BRITAIN = ((-5.5, 50.1), (1.3, 51.2), (1.7, 52.7), (0, 53.5), (-1.6, 55.5), (-3, 56), (-2, 57.6), (-4, 57.7), (-3.2, 58.6), (-5, 58.5), (-6, 56.7), (-4.8, 54.8), (-3, 54.5), (-3.2, 53.3), (-4.5, 53.2), (-4.2, 52.3), (-5.2, 51.8), (-3, 51.4))
SMALL = (((-6.3, 52.2), (-6, 53.5), (-5.7, 54.6), (-7.5, 55.3), (-8.6, 54.3), (-10, 53.6), (-10.2, 52), (-8.3, 51.7)), ((-22.5, 64), (-18.5, 63.4), (-14, 64.6), (-15, 66.2), (-20, 66), (-22.5, 66.3), (-24, 65.5)), ((-43.5, 60), (-49, 62), (-53, 67), (-54, 72), (-22, 72), (-26, 68.5), (-38, 65.8), (-42, 62)), ((-59, 47.7), (-53, 46.7), (-53, 48.5), (-55.5, 51.5), (-57, 50.8)), ((-85, 22), (-82, 23.1), (-77, 21.8), (-74.2, 20.2), (-77.5, 19.9), (-78, 20.7), (-82, 22)), ((-74.4, 18.4), (-73, 19.9), (-69, 19.5), (-68.5, 18.4), (-71, 18)))


def eel_map(ctx):
    """The Atlantic as a glowing model at night: Europe on one side, America on the other, and streams of tiny eels of light leaving the rivers of Europe and gathering in the Sargasso Sea."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(41)
    st.world_stars(1.5, (.006, .012, .040))
    h0 = lambda x, y: (.05 * st.fbm(x, y, 1.2, 5, 3)) * (1 - _bump(x, y, -1.1, -2.5, 1.2))
    st.terrain("darkledge", 26, 200, h0, _get("mapstone", (.016, .018, .026), (.070, .076, .100), (.55, .85), 1.8, .7, 14), (0, 0))
    T = st.empty("mapboard", (1.35, 1.9, .55))
    T.rotation_euler = (.92, 0, 0)
    K = 1.10
    Q = lambda lon, lat: ((lon + 34) * .058 * K, (lat - 7) * .078 * K)
    x0, y0 = Q(-92, 7)
    x1, y1 = Q(24, 66)
    nx, ny = 420, 300
    lon, lat = np.meshgrid(np.linspace(-92, 24, nx), np.linspace(7, 66, ny))
    polys = (AMERICA, AFRICA, EUROPE, NORTH, BRITAIN) + SMALL
    ins, dist = np.zeros(lon.shape, bool), np.full(lon.shape, 9.)
    jl_, jt_ = lon + .5 * np.sin(lat * 1.9) * np.cos(lon * 1.3), lat + .4 * np.sin(lon * 2.1)
    for poly in polys:
        p = np.array(poly)
        c = np.zeros(lon.shape, bool)
        for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, 0)):
            if by != ay:
                c ^= ((ay > jt_) != (by > jt_)) & (jl_ < (bx - ax) * (jt_ - ay) / (by - ay) + ax)
            dx, dy = bx - ax, by - ay
            u = np.clip(((jl_ - ax) * dx + (jt_ - ay) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
            dist = np.minimum(dist, np.hypot(jl_ - ax - u * dx, jt_ - ay - u * dy))
        ins |= c
    X, Y = (lon + 34) * .058 * K, (lat - 7) * .078 * K
    rough = sum(np.sin(lon * f + 1.7 * i) * np.cos(lat * f * 1.2 + i) / f for i, f in enumerate((.7, 1.6, 3.4, 6.1)))
    land = np.where(ins, .05 + np.clip(dist, 0, 5) * .012 + np.clip(rough, -.5, 1.4) * .035 * np.clip(dist, 0, 2), -.06)
    v = np.stack([X, Y, land], -1).reshape(-1, 3)
    idx = np.arange(nx * ny).reshape(ny, nx)
    a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]
    keep = ins[:-1, :-1] | ins[:-1, 1:] | ins[1:, 1:] | ins[1:, :-1]
    f = np.stack([a[keep], b[keep], c[keep], d[keep]], -1)
    st.mesh_obj("land", v.tolist(), f.tolist(), _get("mapland", (.040, .070, .036), (.215, .230, .120), (.75, .95), 1.6, .8, 9), True, T)
    # sea: dark glassy sheet with a slow swell of light
    m, n, bs = st.material("mapsea")
    bs.inputs["Base Color"].default_value = (.006, .030, .060, 1)
    bs.inputs["Roughness"].default_value = .22
    mp = n.add("ShaderNodeMapping", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"]})
    for q in (0, F):
        mp.inputs["Location"].default_value = (.10 * q / fps, .04 * q / fps, 0)
        mp.inputs["Location"].keyframe_insert("default_value", frame=q)
    no = n.add("ShaderNodeTexNoise", {"Vector": mp.outputs[0], "Scale": 5, "Detail": 7, "Distortion": .8}).outputs[0]
    n.link(n.ramp(no, [(.35, (.002, .018, .050)), (.62, (.008, .075, .130)), (.80, (.030, .170, .230))]), bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value = 1.0
    n.link(n.add("ShaderNodeBump", {"Height": no, "Strength": .4, "Distance": .05}).outputs[0], bs.inputs["Normal"])
    st.box("mapsea", (x1 - x0, y1 - y0, .08), ((x0 + x1) / 2, (y0 + y1) / 2, -.04), m, 0, parent=T)
    rim = hc._pal()["brass"]
    for q in ((x1 - x0 + .28, .14, .24, (x0 + x1) / 2, y0 - .06), (x1 - x0 + .28, .14, .24, (x0 + x1) / 2, y1 + .06), (.14, y1 - y0, .24, x0 - .06, (y0 + y1) / 2), (.14, y1 - y0, .24, x1 + .06, (y0 + y1) / 2)):
        st.box("maprim", q[:3], (q[3], q[4], -.02), rim, .03, parent=T)
    # the Sargasso, a slow golden whirl
    SX, SY = Q(-60, 26)
    gold = st.glow("sarglow", (1, .66, .20), 1.6)
    W = st.empty("whirl", (SX, SY, .03), T)
    for i in range(3):
        st.tube("whirlarm", [((.10 + .42 * q / 40) * math.cos(TAU * i / 3 + q * .13), (.08 + .30 * q / 40) * math.sin(TAU * i / 3 + q * .13), .0) for q in range(41)], .012, gold, W, lambda u: 1.3 - u)
    for q in (0, F):
        W.rotation_euler = (0, 0, .35 * q / fps)
        W.keyframe_insert("rotation_euler", frame=q)
    # eels of light
    hub = Q(-28, 37.5)
    ends = [Q(-1, 50.4), Q(-5.5, 53.5), Q(-1.8, 45), Q(-9.3, 40), Q(4, 58), Q(-6.5, 35.8), Q(-15, 63.6)]
    trail = st.glow("eeltrail", (.30, .78, 1), .9)
    worm = dr.hide(st.tube("lighteel", [(.10 * u - .05, .012 * math.sin(u * 9), 0) for u in (0, .15, .3, .45, .6, .75, .9, 1)], .012, st.glow("lighteel", (.80, .97, 1), 6), None, lambda u: .5 + .8 * u))
    for i, (ax, ay) in enumerate(ends):
        def path(u, ax=ax, ay=ay, i=i):
            k = 1 - u
            mx, my = hub[0] + .10 * (i - 3), hub[1] + .10 * (i - 3)
            return (k * k * k * ax + 3 * k * k * u * (ax * .45 + mx * .55) + 3 * k * u * u * mx + u ** 3 * SX, k * k * k * ay + 3 * k * k * u * (ay * .45 + my * .55) + 3 * k * u * u * (my * .5 + SY * .5) + u ** 3 * SY, .05)
        st.tube("eeltrail", [path(q / 40) for q in range(41)], .0065, trail, T)
        for j in range(7):
            o = dr.copy(worm, (0, 0, 0), (0, 0, 0), 1, T)
            for q in range(0, F + 3, 3):
                u = (j / 7 + .13 * i + q / fps * .055) % 1
                p, p2 = path(u), path(min(1, u + .01))
                o.location = p
                o.rotation_euler = (0, 0, math.atan2(p2[1] - p[1], p2[0] - p[0]) + .25 * math.sin(q / fps * 5 + j))
                s = 1.5 * SMOOTH(u / .05) * SMOOTH((1 - u) / .05) + .001
                o.scale = (s, s, s)
                for ch in ("location", "rotation_euler", "scale"):
                    o.keyframe_insert(ch, frame=q)
    st.light("SUN", (-6, -4, 8), (1, 4, 1), 1.5, (.92, .90, 1), .05)
    st.light("AREA", (-3.4, -4.8, 4.6), (.0, .2, .8), 170, (.94, .92, 1), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -3.8, 5.8), (1.5, 2.6, 2.4), 280, (.80, .88, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.6), (.62, 1.8, 2.45), ctx.move, ctx.amount, F, 28, (1.4, 3.0, 2.4), 7)
    st.grade((.010, .020, .050), 14, 70, .16, .75, 1.0, .12)


def eel_deep(ctx):
    """The open ocean at night. show=tag: a big silver eel swims past with a satellite tag on its back, its light glowing. show=dark: hundreds of metres down, eel shapes spiral into blackness lit by drifting sparks, where nobody has ever watched them."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2018)
    dark = ctx.p.get("show", "tag") == "dark"
    if dark:
        jl._water(ctx, (.0015, .006, .020), (.006, .040, .085), (.001, .004, .012), False, .55)
    else:
        jl._water(ctx, (.003, .024, .070), (.040, .200, .340), (.003, .024, .060), False, .9)
    h = lambda x, y: (.25 * st.fbm(x, y, 2.2, 6, 4) + .07 * st.fbm(x, y, .5, 4, 6) + .10 * max(0, y - 4)) * (1 - _bump(x, y, -1.1, -2.5, 1.2))
    st.terrain("abyss", 40, 300, h, _get("abyssrock", (.014, .018, .026), (.066, .078, .100), (.7, .92), 1.6, .9, 14), (0, 9))
    glows = [st.glow("sparkblue", (.25, .75, 1), 5), st.glow("sparkgreen", (.30, 1, .66), 5)]
    sp = [dr.hide(dr.ball("spark%d" % i, 1, m, (0, 0, 0), None, 1, 8)) for i, m in enumerate(glows)]
    for i in range(150 if dark else 50):
        x, y, z = r.uniform(-5, 6), r.uniform(-1.5, 9), r.uniform(.3, 8)
        o = dr.copy(sp[i % 2], (x, y, z), (0, 0, 0), r.uniform(.008, .024))
        for f in range(0, F + 8, 8):
            t = f / fps
            o.location = (x + .2 * math.sin(t * .5 + i), y, z + .10 * t + .1 * math.sin(t * .8 + i))
            o.keyframe_insert("location", frame=f)
    if not dark:
        E = _eel(ctx, (.15, .9, 2.55), -1.30, 3.7, "silver", 1, .04, .12, 3.6, roll=.55, fat=1.25)
        R = .030 * 3.7
        st.box("tagsaddle", (R * .9, .34, .03), (0, 1.02, R * 1.05), _get("tagblack", (.012, .012, .014), (.040, .040, .046), (.4, .6), 4, .1), .012, parent=E)
        tag = st.empty("sattag", (0, 1.02, R * 1.35), E)
        tag.rotation_euler = (-.22, 0, 0)
        st.tube("tether", [(0, 0, -.03), (0, .12, .02), (0, .24, .05)], .008, bpy.data.materials["tagblack"], tag)
        o = st.lathe("tagbody", [(0, 0), (.045, .03), (.060, .12), (.050, .26), (.095, .33), (.105, .42), (.075, .50), (0, .53)], _get("tagorange", (.52, .170, .012), (.86, .340, .040), (.3, .5), 3, .1), 30, tag)
        o.location, o.rotation_euler = (0, .24, .05), (-math.pi / 2, 0, 0)
        st.tube("antenna", [(0, .76, .05), (0, .98, .10), (0, 1.22, .20)], .007, bpy.data.materials["tagblack"], tag)
        dr.ball("tagled", .028, st.glow("tagled", (1, .30, .14), 9), (0, .62, .165), tag, 1, 12)
        q = st.light("POINT", (0, .62, .32), (0, 0, 0), 5, (1, .42, .20), .05)
        q.parent, q.visible_camera, q.visible_glossy = tag, False, False
        dr.swing(tag, ctx, .10, 2.4, 0, 2)
        for f in (0, F):
            q_ = .14 * (f / fps - F / fps / 2)
            E.location = (.15 - .96 * q_, .9 - .27 * q_, 2.55)
            E.keyframe_insert("location", frame=f)
        for i, (p, yaw, L) in enumerate((((2.6, 5.4, 4.5), -1.35, 2.6), ((-1.2, 6.6, 3.4), -1.2, 2.4), ((3.6, 7.6, 2.6), -1.4, 2.6))):
            _eel(ctx, p, yaw, L, "silver", i + 4, 0, .13, 3.4, roll=.9)
    else:
        C = st.empty("spiral", (1.5, 4.0, 0))
        for i in range(11):
            a, z, R = i * 1.45, 1.6 + .50 * i, 1.75 - .05 * i
            _eel(ctx, (R * math.cos(a), R * math.sin(a), z), a + math.pi, 2.5, "silver", i, -.12, .06, 3.0, -1.35, 1.2, C, fat=1.4)
        for f in (0, F):
            C.rotation_euler = (0, 0, -.20 * f / fps)
            C.keyframe_insert("rotation_euler", frame=f)
        for z, p, c in ((2.2, 60, (.30, .75, 1)), (4.6, 90, (.36, .80, 1)), (6.8, 60, (.40, .95, .85))):
            q = st.light("POINT", (1.5, 3.6, z), (0, 0, 0), p, c, .5)
            q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -4.8, 4.6), (.0, .2, .8), 150 if dark else 180, (.86, .94, 1), 2.4).visible_glossy = False
    st.light("AREA", (2.0, -2.2, 6.6), (1.2, 1.6, 2.5), 260 if dark else 520, (.62, .84, 1), 2.6).visible_glossy = False
    st.camera((-.5, -8.0, 2.1), (.40, 1.7, 2.65), ctx.move, ctx.amount, F, 28, (1.2, 1.2, 2.5) if not dark else (1.4, 3.0, 2.8), 5)
    st.grade((.001, .005, .015) if dark else (.004, .030, .072), 8, 26, .55, .7, 1.0, .14)


ALL = (eel_river, eel_greek, eel_lab, eel_sargasso, eel_map, eel_deep)
SEA = ((.90, .95, 1), (.50, .80, 1), .9)
_S = dict(at=(-1.15, -2.4, None), scale=.80, yaw=28, outfit="none", calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=SEA)
SETS = {
    "eel_river": dict(_S, hero=(1.2, 1.4, 2.0), look=(1.2, 1.4, 2.3), act="lean_in", cam=((-.5, -8.0, 2.1), (.35, 1.7, 2.35), 29)),
    "eel_greek": dict(_S, hero=(1.6, 1.8, 1.0), look=(1.6, 1.8, 1.2), act="lean_in", cam=((-.5, -8.0, 2.9), (.45, 1.7, 2.15), 28), light=((1, .92, .80), (1, .84, .62), .95)),
    "eel_lab": dict(_S, hero=(1.5, 1.0, 2.2), look=(1.5, 1.4, 2.6), act="point", cam=((-.5, -7.6, 3.3), (.45, 1.6, 2.25), 29), at=(-1.15, -2.2, 0), front=dict(at=(-.85, -2.8, 0), yaw=0), light=((1, .90, .74), (.80, .90, .90), .9)),
    "eel_sargasso": dict(_S, hero=(1.0, .8, 2.8), look=(1.0, .8, 3.4), act="amazed", cam=((-.5, -8.2, 1.9), (.35, 1.7, 2.95), 27)),
    "eel_map": dict(_S, hero=(1.4, 3.0, 2.4), look=(1.4, 3.0, 2.6), act="point", cam=((-.5, -8.2, 2.6), (.62, 1.8, 2.45), 28)),
    "eel_deep": dict(_S, hero=(1.2, 1.2, 2.6), look=(1.4, 1.6, 2.9), act="amazed", cam=((-.5, -8.0, 2.1), (.40, 1.7, 2.65), 28)),
}
