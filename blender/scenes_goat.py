"""The Christmas goat of Gävle: a straw giant that somebody keeps burning. The square whole, burning and in ashes, the day it is built, the guards in the warm café, Santa and the gingerbread man with a flaming arrow, the hungry birds, and the court with one cigarette lighter."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_centralia as ce
import scenes_falls as fa
import scenes_ghost as gs
import scenes_hell as hl
import scenes_sky as sky
import scenes_sun as sun
import studio as st

TAU = math.tau
_get, _bump = fa._get, fa._bump


def _strawmat(char=0.0):
    """Bundled straw: thousands of fine gold stalks along the length; char darkens it to burnt black."""
    name = "straw%d" % int(char * 10)
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    uv = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": uv, "Scale": (34, 34, 1.6)}).outputs[0], "Scale": 1, "Detail": 6, "Roughness": .7}).outputs[0]
    c = n.add("ShaderNodeTexNoise", {"Vector": uv, "Scale": 2.2, "Detail": 5}).outputs[0]
    k = n.math("ADD", n.math("MULTIPLY", a, .75), n.math("MULTIPLY", c, .25))
    q = 1 - .93 * char
    ramp = [(.36, (.17 * q, .090 * q, .022 * q)), (.50, (.47 * q, .295 * q, .085 * q)), (.64, (.80 * q, .60 * q, .26 * q))]
    n.link(n.ramp(k, ramp), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .62
    n.link(n.add("ShaderNodeBump", {"Height": k, "Strength": 1, "Distance": .05}).outputs[0], b.inputs["Normal"])
    return m


def _limb(e, pts, w, mat, fluff, r, taper=None, bands=(), k=1.0):
    """A thick straw bundle along pts, with loose stalks sticking out and red ribbon wound round it."""
    taper = taper or (lambda u: 1)
    # each bundle is its own object with its length on local z, so the stalks run along it
    for (a, b), i in zip(zip(pts, pts[1:]), range(len(pts))):
        A, B = Vector(a), Vector(b)
        L = (B - A).length
        n = len(pts) - 1
        q = st.empty("bundle", a, e)
        q.rotation_mode = "QUATERNION"
        q.rotation_quaternion = (B - A).to_track_quat("Z", "Y")
        w0, w1 = w * taper(i / n), w * taper((i + 1) / n)
        rows, seg, v = 6, 26, []
        for j in range(rows + 1):
            for s in range(seg):
                t = TAU * s / seg
                W = (w0 + (w1 - w0) * j / rows) * (1 + .05 * math.sin(t * 7 + i) + .03 * math.sin(t * 13))
                v.append((W * math.cos(t), W * math.sin(t), -.04 * w + (L + .08 * w) * j / rows))
        st.mesh_obj("strawskin", v, [(j * seg + s, j * seg + (s + 1) % seg, (j + 1) * seg + (s + 1) % seg, (j + 1) * seg + s) for j in range(rows) for s in range(seg)] + [tuple(range(seg))[::-1], tuple(range(rows * seg, (rows + 1) * seg))], mat, True, q)
        if fluff:
            for _ in range(int(26 * L * w * 6 / max(.2, k))):
                t, z = r.uniform(0, TAU), r.uniform(0, L)
                W = (w0 + (w1 - w0) * z / L) * .97
                o = dr.copy(fluff, (W * math.cos(t), W * math.sin(t), z), (r.uniform(-.5, .5), r.uniform(-.5, .5) + .3, t), r.uniform(.6, 1.2) * k, q)
                o.rotation_euler = (0, r.uniform(.2, .75), t)
    red = _get("ribbon", (.30, .010, .012), (.62, .040, .035), (.30, .5), 3, .2)
    P = [Vector(p) for p in pts]
    T = [0]
    for a, b in zip(P, P[1:]):
        T.append(T[-1] + (b - a).length)
    if mat.name == "straw0":
        for u in bands:
            d = u * T[-1]
            i = max(1, next((j for j in range(1, len(T)) if T[j] >= d), len(T) - 1))
            c = P[i - 1].lerp(P[i], (d - T[i - 1]) / (T[i] - T[i - 1]))
            q = st.empty("band", tuple(c), e)
            q.rotation_mode = "QUATERNION"
            q.rotation_quaternion = (P[i] - P[i - 1]).to_track_quat("Z", "Y")
            W, hh = w * taper(u) * 1.075, .055 * k + .12 * w
            st.lathe("ribbonband", [(W * .98, -hh), (W * 1.02, -hh * .7), (W * 1.02, hh * .7), (W * .98, hh)], red, 40, q)


def _stalks():
    if "strawstalks" in bpy.data.objects:
        return bpy.data.objects["strawstalks"]
    r, v, f = random.Random(2), [], []
    for i in range(9):
        x, y, L, a = r.uniform(-.03, .03), r.uniform(-.05, .05), r.uniform(.10, .26), r.uniform(-.35, .35)
        k = len(v)
        v += [(x, y - .004, 0), (x, y + .004, 0), (x + .03, y + a * L + .003, L), (x + .03, y + a * L - .003, L)]
        f.append((k, k + 1, k + 2, k + 3))
    return dr.hide(st.mesh_obj("strawstalks", v, f, _strawmat(), False))


def _goat(loc, yaw=0, k=1.0, char=0.0, fluff=True, seed=3, parts=1.0):
    """The Yule goat, about 5.4 units tall at k=1, facing +x: barrel body, four straight legs, tall neck, great curled horns, beard, red ribbons. parts<1 leaves the head off."""
    r = random.Random(seed)
    e = st.empty("goat", loc)
    e.rotation_euler, e.scale = (0, 0, yaw), (k,) * 3
    m, fl = _strawmat(char), _stalks() if fluff and char < .5 else None
    _limb(e, [(-1.25, 0, 2.35), (-.4, 0, 2.42), (.5, 0, 2.45), (1.15, 0, 2.55)], .62, m, fl, r, lambda u: .92 + .12 * math.sin(math.pi * u), (.12, .37, .62, .88))
    for x, y, d in ((-1.0, -.36, -.06), (-1.0, .36, -.10), (.92, -.36, .10), (.92, .36, .05)):
        _limb(e, [(x, y * .9, 2.2), (x + d, y, 1.1), (x + d * 1.4, y, .0)], .27, m, fl, r, lambda u: 1.1 - .22 * u, (.30, .58, .84))
        st.lathe("hoof", [(0, 0), (.27, 0), (.25, .16), (0, .18)], _get("hoofwood", (.030, .016, .010), (.095, .055, .035), (.6, .8), 5, .4), 24, e).location = (x + d * 1.4, y, 0)
    _limb(e, [(-1.35, 0, 2.55), (-1.72, 0, 2.95), (-1.80, 0, 3.30)], .16, m, fl, r, lambda u: 1.2 - .5 * u, (.45,))
    if parts < 1:
        return e
    _limb(e, [(1.0, 0, 2.65), (1.42, 0, 3.35), (1.62, 0, 4.05)], .43, m, fl, r, lambda u: 1.08 - .26 * u, (.25, .55, .82))
    _limb(e, [(1.45, 0, 4.22), (1.95, 0, 4.12), (2.42, 0, 3.86)], .33, m, fl, r, lambda u: 1.05 - .42 * u, (.42, .80))
    _limb(e, [(2.05, 0, 3.80), (2.02, 0, 3.45), (1.92, 0, 3.08)], .13, m, fl, r, lambda u: 1.1 - .7 * u)
    for s in (-1, 1):
        a = [(1.52, s * .16, 4.42), (1.42, s * .22, 4.86), (1.10, s * .30, 5.22), (.62, s * .38, 5.34), (.18, s * .46, 5.12), (.02, s * .52, 4.72), (.18, s * .56, 4.40)]
        _limb(e, a, .150, m, fl, r, lambda u: 1.15 - .60 * u, (.15, .32, .50, .68, .85))
        _limb(e, [(1.50, s * .24, 4.30), (1.30, s * .55, 4.28), (1.12, s * .78, 4.14)], .085, m, None, r, lambda u: 1.2 - .6 * u)
        dr.ball("eye", .060, _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4), (1.86, s * .29, 4.24), e, 1, 16)
    return e


def _wintersquare(ctx, r, day=False):
    """A snowy Swedish square: tall plaster houses in ochre and red with lit windows, lamps, spruces with lights. Returns the ground."""
    snow = ce._snowmat()
    h = lambda x, y: (.07 * st.fbm(x, y, 1.8, 5, 3) + .05 * st.fbm(x, y, .5, 4, 6)) * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("squaresnow", 44, 420, h, snow, (0, 12))
    tints = (((.42, .24, .070), (.62, .40, .15)), ((.32, .070, .045), (.50, .15, .10)), ((.46, .40, .28), (.66, .60, .46)), ((.18, .24, .26), (.32, .40, .42)))
    roof, trim = _get("copperroof", (.030, .030, .034), (.10, .10, .11), (.6, .85), 4, .3), _get("trimwhite", (.36, .34, .30), (.62, .60, .54), (.5, .7), 3, .2)
    lit, dim = st.glow("windowlit", (1, .66, .30), 1.0 if day else 2.6), _get("windowdark", (.010, .013, .018), (.030, .038, .050), (.08, .16), 2, .05)
    x = -9.5
    for i in range(7):
        w, H, y = r.uniform(2.6, 3.6), r.uniform(4.6, 6.4), 14.5 + r.uniform(-.3, .5)
        st.box("facade", (w, 3, H), (x + w / 2, y + 1.5, H / 2), _get("plaster%d" % (i % 4), *tints[i % 4], (.85, .97), 1.4, .3), .02)
        st.box("cornice", (w + .16, .3, .16), (x + w / 2, y - .05, H), trim, .02)
        a = math.atan2(1.5, 1.6)
        st.box("roofslope", (w + .1, 2.3, .10), (x + w / 2, y + .75, H + .78), roof, .01, (a, 0, 0))
        st.box("roofsnow", (w + .05, 2.2, .12), (x + w / 2, y + .72, H + .88), snow, .05, (a, 0, 0))
        n = int(w / .8)
        for q in range(n):
            for z in [1.3 + 1.35 * j for j in range(int((H - 1.2) / 1.35))]:
                wx = x + w * (q + .5) / n
                on = r.random() < .62
                st.box("pane", (.42, .04, .74), (wx, y - .02, z), lit if on else dim, 0)
                for bx, bz, sx, sz in ((0, .40, .54, .07), (0, -.40, .56, .08), (-.24, 0, .06, .78), (.24, 0, .06, .78), (0, 0, .03, .74), (0, .1, .42, .03)):
                    st.box("sash", (sx, .06, sz), (wx + bx, y - .05, z + bz), trim, 0)
                if z < 1.5 and on:                            # the Swedish window candle arch
                    for c in range(5):
                        dr.ball("starlight", .022, st.glow("archlight", (1, .82, .48), 6), (wx - .14 + .07 * c, y - .09, z - .22 + .10 * math.sin(math.pi * (c + .5) / 5)), None, 1, 8)
        x += w + .05
    iron = _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4)
    for x, y in ((-3.6, 5.2), (5.8, 5.0), (-5.6, 10.5), (7.6, 10.5)):
        st.tube("lamppost", [(x, y, 0), (x, y, 1.4), (x, y, 2.9)], .055, iron, None, lambda u: 1.4 - .5 * u)
        st.lathe("lantern", [(0, 0), (.12, .02), (.19, .32), (.0, .34)], st.glow("lampglow", (1, .74, .40), 1.2 if day else 5), 6).location = (x, y, 2.9)
        st.lathe("lampcap", [(.25, 0), (.0, .20)], iron, 6).location = (x, y, 3.22)
        dr.ball("capsnow", .12, snow, (x, y, 3.38), None, .5, 14)
        if not day:
            q = st.light("POINT", (x, y - .1, 3.0), (0, 0, 0), 105, (1, .70, .38), .15)
            q.visible_camera = q.visible_glossy = False
    green = _get("spruce", (.010, .026, .014), (.036, .080, .040), (.8, .95), 4, .7, 18)
    bulb = st.glow("fairy", (1, .80, .46), 6)
    for i, (x, y, k) in enumerate(((-4.9, 7.6, 1.25), (6.9, 7.8, 1.4), (-7.6, 12.2, 1.5), (3.9, 12.8, 1.3))):
        for t in range(6):
            q = st.lathe("sprucetier", [((.85 - .12 * t) * k, 0), ((.62 - .09 * t) * k, .10 * k), (.05, (.62 - .03 * t) * k)], green, 9)
            q.location, q.rotation_euler = (x, y, (.25 + .42 * t) * k), (0, 0, t * .5)
        for t in range(46):
            u = t / 46
            R = (.84 - .74 * u) * k
            dr.ball("fairylight", .024, bulb, (x + R * math.cos(t * 2.4), y + R * math.sin(t * 2.4), (.32 + 2.55 * u) * k), None, 1, 8)
    return h


def _snowfall(ctx, r, n=170, wind=.2):
    F, fps = ctx.frames, ctx.fps
    flake = dr.hide(dr.ball("flake", 1, st.glow("flakeglow", (.86, .92, 1), .9), (0, 0, 0), None, 1, 8))
    for i in range(n):
        x, y, ph, sp = r.uniform(-5, 7), r.uniform(-3, 9), r.random(), r.uniform(.10, .16)
        o = dr.copy(flake, (0, 0, 0), (0, 0, 0), r.uniform(.010, .022))
        o.visible_shadow = False
        for f in range(0, F + 3, 3):
            u = (f / fps * sp + ph) % 1
            o.location = (x + .3 * math.sin(u * 8 + i) + wind * 4 * u, y, 6.5 - 6.4 * u)
            o.keyframe_insert("location", frame=f)


def _goatfire(ctx, base, k, seed=4, power=1.0):
    """Flames all over the goat, embers and black smoke."""
    x, y, z = base
    r = random.Random(seed)
    pts = [(-1.2 + 2.3 * i / 11 + r.uniform(-.1, .1), r.uniform(-.35, .1), 2.0 + r.uniform(0, .5), r.uniform(1.3, 2.2)) for i in range(12)]
    pts += [(1.25 + .1 * i, -.2, 2.9 + .35 * i, 1.5) for i in range(4)] + [(2.0, -.2, 3.9, 1.2), (1.2, 0, 4.9, 1.2), (.5, 0, 5.0, 1.1), (.1, .1, 4.5, 1.0)]
    pts += [(-1.0, -.4, .4 + .5 * i, 1.0) for i in range(3)] + [(.95, -.4, .3 + .5 * i, 1.0) for i in range(3)]
    hl._fires(ctx, [(x + a * k, y + b * k - .25, z + c * k, s * k) for a, b, c, s in pts], seed)
    for i, (a, c, p) in enumerate(((-.6, 2.6, 900), (1.2, 3.6, 900), (.3, 1.2, 420))):
        hl._glowlamp(ctx, (x + a * k, y - 1.4, z + c * k), p * power, .9, i, (1, .46, .14), .12)
    dr.embers(ctx, (x + .4 * k, y, z + 3.4 * k), 110, 5)
    ce._steam(ctx, [(x - .5 * k, y + .5, z + 3.2 * k, 2.6 * k), (x + .8 * k, y + .5, z + 4.2 * k, 2.6 * k)], 14, .20, (.070, .056, .050), 1.9, 4.4, 7, .6, "goatsmoke")


def goat_square(ctx):
    """The town square at Christmas and its straw giant, taller than the lamp posts. show=whole: proud in the snow with a crowd. show=burning: a bonfire in the shape of a goat. show=ashes: morning after, a black skeleton of wood, smoke, a fence."""
    F, r = ctx.frames, random.Random(13)
    show = ctx.p.get("show", "whole")
    day = show == "ashes"
    if day:
        sky._daysky((.16, .22, .34), (.86, .72, .66), .85, .9)
    else:
        st.world_stars(1.3, (.008, .016, .050))
    h = _wintersquare(ctx, r, day)
    X, Y, k = .95, 5.6, 1.22
    G = (X, Y, h(X, Y))
    if show != "ashes":
        _goat(G, .16, k, .75 if show == "burning" else 0, show == "whole")
        if show == "burning":
            _goatfire(ctx, G, k)
    else:                                                     # the wooden frame that was inside
        e = st.empty("skeleton", G)
        e.rotation_euler, e.scale = (0, 0, .16), (k,) * 3
        burnt = ce._burncoal("burntframe", .35)
        for a, b in (((-1.0, -.36, 0), (-1.0, -.3, 2.4)), ((-1.0, .36, 0), (-1.05, .3, 2.3)), ((.92, -.36, 0), (.98, -.3, 2.5)), ((.95, .36, 0), (.92, .3, 2.4)), ((-1.3, 0, 2.3), (1.2, 0, 2.5)), ((-1.2, -.3, 2.1), (1.1, -.3, 2.3)), ((-1.2, .3, 2.1), (1.1, .3, 2.3)), ((1.0, 0, 2.4), (1.6, 0, 4.2)), ((1.4, 0, 4.1), (2.2, 0, 3.8)), ((-1.0, -.3, .9), (.95, .3, 1.6)), ((-1, .3, 1.4), (.95, -.3, .8))):
            m_ = tuple((p + q) / 2 + r.uniform(-.05, .05) for p, q in zip(a, b))
            st.tube("beam", [a, m_, b], .075, burnt, e)
        for x in (-.8, -.3, .2, .7):
            st.tube("hoop", [(x, .46 * math.cos(TAU * q / 24), 2.35 + .46 * math.sin(TAU * q / 24)) for q in range(int(r.uniform(14, 25)))], .030, burnt, e)
        st.terrain("ashpatch", 5.2, 150, lambda x, y: h(x, y) + .035 + .20 * max(0, 1 - ((x - X) / 2.0) ** 2 - ((y - Y) / 1.1) ** 2) * (1 + .5 * st.fbm(x, y, .5, 5, 3)) - (.3 if ((x - X) / 2.3) ** 2 + ((y - Y) / 1.35) ** 2 + .5 * st.fbm(x, y, .8, 5, 5) > 1 else 0), _get("ashheap", (.016, .013, .012), (.090, .072, .058), (.9, .98), 3, 1.0, 26), (X, Y))
        ce._steam(ctx, [(X - .8, Y, .3, 1.1), (X + .5, Y - .2, .3, 1.3), (X + 1.2, Y + .2, .3, 1.0)], 9, .10, (.55, .54, .55), 2.2, 4.8, 3, .5, "ashsmoke")
        for i in range(9):
            x = -2.2 + .78 * i
            o = st.tube("tape", [(x, 3.2, .9), (x + .39, 3.2, .84), (x + .78, 3.2, .9)], .022, _get("tapeyellow", (.60, .42, .02), (.85, .66, .06), (.4, .6), 14, .3))
            dr.swing(o, ctx, .02, 1.2, i, 0)
            st.tube("tapepole", [(x, 3.2, 0), (x, 3.2, .5), (x, 3.2, 1.0)], .028, _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4))
    # low fence and people
    if show != "ashes":
        wood = gs._wood("fencered", (.150, .026, .018), (.330, .080, .055))
        for i in range(17):
            x = -1.9 + .36 * i
            st.box("fencepost", (.10, .05, .66), (x, 3.5, .33), wood, .01)
            st.box("fencesnow", (.12, .07, .05), (x, 3.5, .68), ce._snowmat(), .02)
        for z in (.25, .50):
            st.box("fencerail", (6.0, .04, .08), (1.0, 3.53, z), wood, .01)
    M = sun._folk()
    coats = [_get("wintercoat%d" % i, a, b, (.8, .95), 4, .4, 20) for i, (a, b) in enumerate((((.20, .025, .025), (.42, .075, .065)), ((.020, .050, .110), (.065, .125, .240)), ((.10, .070, .035), (.26, .19, .11)), ((.030, .070, .050), (.085, .165, .125))))]
    crowd = ((-1.6, 2.6, 3.4), (-.95, 2.7, 3.0), (2.55, 2.4, 2.9), (3.15, 2.65, 3.3), (3.75, 2.5, 2.8)) if show != "ashes" else ((2.6, 2.2, 3.1), (3.3, 2.4, 2.6))
    for i, (x, y, yaw) in enumerate(crowd):
        arms = ((2.5, .5), (2.4, .5)) if show == "burning" and i % 2 == 0 else ((1.5, 1.3), (.3, .5)) if i % 2 else ((.35, .5), (.3, .4))
        g, hh = sun._man((x, y, h(x, y)), yaw, coats[i % 4], _get("suitgrey", (.036, .038, .044), (.105, .110, .125), (.8, .95), 4, .4, 26), M["skin"], M["hat"], .66 if i == 1 else .86, arms)
        for o in list(g.children):
            if o.name.startswith("hat"):
                bpy.data.objects.remove(o)
        cap = coats[(i + 1) % 4]
        dr.ball("knitcap", .172, cap, (0, .02, 1.84), g, .82, 24)
        dr.ball("pompom", .055, _get("trimwhite", (.36, .34, .30), (.62, .60, .54), (.5, .7), 3, .2), (0, .02, 2.0), g, 1, 14)
        dr.swing(g, ctx, .06 if show != "burning" else .10, 1.0, i, 2)
    _snowfall(ctx, r, 150 if not day else 60)
    if show == "whole":
        q = st.light("SPOT", (-2.6, .2, .6), (X, Y, 3.0), 1500, (1, .86, .62), .3)
        q.data.spot_size, q.data.spot_blend, q.visible_camera = 1.0, .9, False
        q = st.light("SPOT", (4.6, .6, .8), (X + .6, Y, 3.2), 1300, (1, .80, .54), .3)
        q.data.spot_size, q.data.spot_blend, q.visible_camera = 1.0, .9, False
    st.light("SUN", (-5, -4, 7), (1, 5, 1), 1.9 if day else .55, (1, .84, .72) if day else (.50, .66, 1), .05)
    st.light("AREA", (-3.4, -4.8, 4.8), (-.4, -.4, .6), 170, (1, .84, .66), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (1.4, 1.4, .8), 160, (.50, .66, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.0), (.35, 1.7, 2.75), ctx.move, ctx.amount, F, 27, (1.2, 4.6, 2.6), 7)
    st.grade((.70, .66, .66) if day else (.10, .12, .22) if show == "whole" else (.26, .13, .09), 14, 60, .30, .65, 1.0, .06)


def goat_build(ctx):
    """1966, a cold bright morning: firemen on ladders tie straw to the half-built giant, its head swinging in on a crane."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1966)
    sky._daysky((.090, .200, .440), (.92, .80, .68), .85, .5)
    h = _wintersquare(ctx, r, True)
    X, Y, k = .75, 4.6, .92
    _goat((X, Y, h(X, Y)), .16, k, 0, True, 3, .5)
    # the head on the hook
    H = st.empty("hanging", (2.05, Y - .1, 6.2))
    hd = st.empty("headpart", (0, 0, 0), H)
    hd.scale = (k,) * 3
    m, fl = _strawmat(), _stalks()
    sh = lambda pts: [(x - 1.62, y, z - 5.35) for x, y, z in pts]
    _limb(hd, sh([(1.0, 0, 2.95), (1.42, 0, 3.55), (1.62, 0, 4.15)]), .43, m, fl, r, lambda u: 1.08 - .26 * u, (.25, .55, .82))
    _limb(hd, sh([(1.45, 0, 4.22), (1.95, 0, 4.12), (2.42, 0, 3.86)]), .33, m, fl, r, lambda u: 1.05 - .42 * u, (.42, .80))
    _limb(hd, sh([(2.05, 0, 3.80), (2.02, 0, 3.45), (1.92, 0, 3.08)]), .13, m, fl, r, lambda u: 1.1 - .7 * u)
    for s in (-1, 1):
        _limb(hd, sh([(1.52, s * .16, 4.42), (1.42, s * .22, 4.86), (1.10, s * .30, 5.22), (.62, s * .38, 5.34), (.18, s * .46, 5.12), (.02, s * .52, 4.72)]), .15, m, fl, r, lambda u: 1.15 - .60 * u, (.15, .32, .50, .68, .85))
        dr.ball("eye", .060, bpy.data.materials["signiron"], (.24, s * .29, -1.11), hd, 1, 16)
    rope = _get("ropehemp", (.20, .14, .07), (.42, .32, .18), (.85, .97), 20, .4)
    st.tube("hook", [(0, 0, 0), (0, 0, 1.5), (0, 0, 3.4)], .020, rope, H)
    st.tube("sling", [(-.35, 0, -.75), (0, 0, 0), (.45, 0, -1.0)], .022, rope, H)
    for f in range(0, F + 3, 3):
        t = f / fps
        H.location.z = 6.35 - .55 * st.smooth(f / F)
        H.rotation_euler = (.03 * math.sin(t * .9), .05 * math.sin(t * 1.1), .16 + .22 * math.sin(t * .6))
        H.keyframe_insert("location", frame=f)
        H.keyframe_insert("rotation_euler", frame=f)
    red, iron = _get("rigred", (.200, .030, .018), (.460, .085, .050), (.4, .65), 3, .5), bpy.data.materials["signiron"]
    st.tube("boom", [(5.4, 6.4, 1.2), (4.0, 5.6, 5.4), (2.05, 4.5, 9.6)], .13, red)
    st.box("cranecab", (1.5, 2.0, 1.1), (5.5, 6.7, .95), red, .08)
    for x in (4.9, 6.1):
        for y in (6.0, 7.3):
            o = st.lathe("wheel", [(0, -.12), (.32, -.12), (.36, -.06), (.36, .06), (.32, .12), (0, .12)], _get("tyre", (.008, .008, .009), (.026, .026, .028), (.7, .9), 5, .3), 28)
            o.location, o.rotation_euler = (x, y, .36), (0, math.pi / 2, 0)
    wood = gs._wood("ladderwood", (.150, .095, .045), (.380, .270, .150))
    M = sun._folk()
    coat = _get("firecoat", (.030, .028, .026), (.095, .088, .076), (.5, .75), 4, .4, 18)
    for i, (x, y, top, lean) in enumerate(((-.75, 3.45, 2.7, .42), (1.75, 3.35, 3.1, .40))):
        for s in (-.17, .17):
            st.tube("ladderrail", [(x + s, y - .15, .02), (x + s, y - .15 + lean * .5, top / 2), (x + s, y - .15 + lean, top)], .026, wood)
        for q in range(9):
            u = (q + .6) / 9.5
            st.tube("rung", [(x - .17, y - .15 + lean * u, top * u), (x, y - .15 + lean * u, top * u), (x + .17, y - .15 + lean * u, top * u)], .016, wood)
        g, hh = sun._man((x, y - .22 + lean * .42, top * .40), math.pi + .1, coat, coat, M["skin"], M["hat"], .80, ((2.1, .7), (1.5, .9)))
        for o in list(g.children):
            if o.name.startswith("hat"):
                bpy.data.objects.remove(o)
        st.lathe("firehat", [(.27, -.03), (.26, .0), (.165, .02), (.15, .12), (.08, .19), (0, .20)], _get("firehatred", (.20, .020, .016), (.44, .055, .040), (.25, .45), 3, .2), 28, g).location = (0, .02, 1.83)
        dr.swing(g, ctx, .06, 1.2, i, 2)
    # straw heap, bales, a man carrying a bundle
    for i, (x, y, z) in enumerate(((3.4, 2.6, .22), (4.2, 2.7, .22), (3.8, 2.65, .66), (3.5, 1.9, .22))):
        st.box("bale", (.75, .46, .42), (x, y, z), _strawmat(), .05, (0, 0, r.uniform(-.2, .2)))
        for q in range(26):
            dr.copy(fl, (x + r.uniform(-.36, .36), y - .23, z + r.uniform(-.2, .2)), (1.4, r.uniform(-1, 1), 0), r.uniform(.4, .8))
    for i in range(150):
        x, y = r.uniform(-2, 4.6), r.uniform(1.0, 4.6)
        dr.copy(fl, (x, y, h(x, y) + .01), (1.45, r.uniform(-.1, .1), r.uniform(0, 6)), r.uniform(.5, 1.1))
    g, hh = sun._man((2.75, 1.9, h(2.75, 1.9)), 1.9, _get("wintercoat1", (.020, .050, .110), (.065, .125, .240), (.8, .95), 4, .4, 20), _get("suitgrey", (.036, .038, .044), (.105, .110, .125), (.8, .95), 4, .4, 26), M["skin"], M["hat"], .88, ((1.3, 1.0), (1.3, 1.0)))
    dr.swing(g, ctx, .05, .9, 5, 2)
    _snowfall(ctx, r, 40)
    st.light("SUN", (-7, -5, 6), (1, 5, 2), 2.8, (1, .84, .64), .03)
    st.light("AREA", (-3.4, -4.8, 4.8), (-.4, -.4, .6), 190, (1, .90, .78), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (1.4, 1.4, .8), 190, (.58, .74, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.0), (.35, 1.7, 2.85), ctx.move, ctx.amount, F, 27, (1.1, 4.2, 2.6), 7)
    st.grade((.76, .74, .76), 16, 80, .22, .55, 1.0, .02)


def goat_cafe(ctx):
    """2003: too cold outside, so the guards are warming up in a cosy café with buns and coffee. Behind them, through the big window, the goat is on fire."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2003)
    st.world_color((.014, .016, .030), .6)
    st.box("floor", (14, 9, .1), (0, -1.5, -.05), gs._planks("cafefloor", (.080, .048, .026), (.250, .160, .095), .24), 0)
    wall = _get("cafewall", (.120, .040, .030), (.265, .105, .075), (.8, .95), 1.4, .3)
    WX, WZ, WW, WH, Y = 1.55, 2.75, 4.0, 2.9, 2.9
    for sx, sz, x, z in ((8, 7, WX - WW / 2 - 4, 3.5), (8, 7, WX + WW / 2 + 4, 3.5), (WW, 2, WX, WZ - WH / 2 - 1.0), (WW, 3, WX, WZ + WH / 2 + 1.5)):
        st.box("wall", (sx, .25, sz), (x, Y, z), wall, 0)
    white = _get("trimwhite", (.36, .34, .30), (.62, .60, .54), (.5, .7), 3, .2)
    for bx, bz, sx, sz in ((0, WH / 2, WW + .3, .16), (0, -WH / 2, WW + .4, .18), (-WW / 2, 0, .16, WH), (WW / 2, 0, .16, WH), (0, 0, .09, WH), (0, .55, WW, .07)):
        st.box("frame", (sx, .30, sz), (WX + bx, Y - .05, WZ + bz), white, .02)
    st.box("sill", (WW + .5, .5, .08), (WX, Y - .30, WZ - WH / 2 - .06), white, .02)
    # outside: snow, houses, the goat alight
    snow = ce._snowmat()
    st.terrain("outsnow", 40, 160, lambda x, y: .1 + .10 * st.fbm(x, y, 1.8, 5, 3), snow, (0, 23.2))
    tints = (((.42, .24, .070), (.62, .40, .15)), ((.32, .070, .045), (.50, .15, .10)), ((.46, .40, .28), (.66, .60, .46)))
    lit = st.glow("windowlit", (1, .66, .30), 2.0)
    for i in range(6):
        x = -7 + 3.3 * i
        st.box("facade", (3.2, 2, 6.2), (x, 19, 3.1), _get("plaster%d" % (i % 3), *tints[i % 3], (.85, .97), 1.4, .3), .02)
        for q in range(3):
            for z in (1.5, 2.9, 4.3):
                if r.random() < .6:
                    st.box("pane", (.45, .04, .75), (x - 1 + q, 17.97, z), lit, 0)
    G = (1.75, 9.4, .1)
    _goat(G, .16, .74, .75, False)
    _goatfire(ctx, G, .74, 4, .8)
    flake = dr.hide(dr.ball("outflake", 1, st.glow("flakeglow", (.86, .92, 1), .9), (0, 0, 0), None, 1, 8))
    for i in range(140):
        x, y, ph, sp = r.uniform(-2, 6), r.uniform(3.4, 9), r.random(), r.uniform(.14, .22)
        o = dr.copy(flake, (0, 0, 0), (0, 0, 0), r.uniform(.012, .026))
        for f in range(0, F + 3, 3):
            u = (f / fps * sp + ph) % 1
            o.location = (x - 1.6 * u, y, 5.6 - 5.5 * u)
            o.keyframe_insert("location", frame=f)
    glass = bpy.data.materials.new("frost")
    glass.use_nodes = True
    n = st.Nodes(glass.node_tree)
    co = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Generated"]}).outputs
    e_ = n.math("MULTIPLY", n.math("ABSOLUTE", n.math("SUBTRACT", co[0], .5)), n.math("ABSOLUTE", n.math("SUBTRACT", co[2], .5)))
    ns = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 3.0, "Detail": 9, "Roughness": .72, "Distortion": 1.6}).outputs[0]
    k = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", n.math("MULTIPLY", e_, 4.4), n.math("MULTIPLY", ns, .5)), "From Min": .62, "From Max": 1.1, "To Max": .75}).outputs[0]
    n.link(n.add("ShaderNodeMixShader", {0: k, 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: n.add("ShaderNodeEmission", {"Color": (.62, .74, .95, 1), "Strength": .42}).outputs[0]}).outputs[0], next(q for q in glass.node_tree.nodes if q.type == "OUTPUT_MATERIAL").inputs["Surface"])
    st.box("glass", (WW, .01, WH), (WX, Y + .02, WZ), glass, 0).visible_shadow = False
    st.box("ceiling", (14, 10, .1), (0, -1.5, 5.75), _get("ceilingcream", (.30, .25, .18), (.48, .42, .32), (.85, .97), 1.2, .2), 0)
    for i in range(6):
        st.box("beam", (14, .24, .30), (0, 2.3 - 1.5 * i, 5.56), gs._wood("oakdark", (.040, .022, .012), (.145, .084, .046)), .02)
    # curtains, candle arch, hanging star lamp
    cloth = _get("checkred", (.300, .030, .025), (.560, .110, .085), (.8, .95), 8, .4, 20)
    for s in (-1, 1):
        N, K, v = 26, 14, []
        for j in range(K + 1):
            z = WZ + WH / 2 + .1 - (WH + .5) * j / K
            tie = 1 - .42 * math.exp(-((z - WZ + .2) / .7) ** 2)
            for i in range(N + 1):
                v.append((WX + s * (WW / 2 + .22 - .85 * tie * i / N), Y - .28 - .06 * math.sin(i * 1.5), z))
        st.mesh_obj("curtain", v, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(K) for i in range(N)], cloth, True)
    wood = gs._wood("pinewood", (.190, .115, .052), (.450, .310, .165))
    wax, bulb = _get("beeswax", (.52, .38, .18), (.76, .62, .38), (.35, .5), 3, .1), st.glow("archlight", (1, .82, .48), 6)
    ax, az = WX - .95, WZ - WH / 2 + .0
    for i in range(7):
        a = (i - 3) / 3
        z = .52 - .26 * a * a
        st.tube("arch", [(ax + .42 * a, Y - .34, az), (ax + .42 * a, Y - .34, az + z * .5), (ax + .42 * a, Y - .34, az + z)], .018, wood)
        st.lathe("archcandle", [(0, 0), (.022, 0), (.022, .13), (0, .13)], wax, 12).location = (ax + .42 * a, Y - .34, az + z)
        dr.ball("archbulb", .022, bulb, (ax + .42 * a, Y - .34, az + z + .15), None, 1.5, 10)
    S = st.empty("starlamp", (3.55, 1.6, 4.35))
    paper = st.glow("paperstar", (1, .52, .16), 3.0)
    for i in range(9):
        a = TAU * i / 9
        d = Vector((math.cos(a), .15 * math.sin(i * 2.1), math.sin(a)))
        t = Vector((-math.sin(a), 0, math.cos(a)))
        c = d * .15
        st.mesh_obj("ray", [tuple(c + t * .085), tuple(c + Vector((0, -.09, 0))), tuple(c - t * .085), tuple(c + Vector((0, .09, 0))), tuple(d * .52)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], paper, False, S)
    dr.ball("starcore", .17, paper, (0, 0, 0), S, 1, 16)
    st.tube("cord", [(0, 0, .3), (0, 0, 1.5), (0, 0, 3)], .008, bpy.data.materials.get("signiron") or _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4), S)
    dr.swing(S, ctx, .10, .7, 1, 2)
    q = st.light("POINT", (3.55, 1.3, 4.2), (0, 0, 0), 85, (1, .62, .28), .3)
    q.visible_camera = q.visible_glossy = False
    # table, coffee, saffron buns, two guards
    TX, TY, T = 1.55, .75, 1.12
    st.lathe("tabletop", [(0, 0), (1.12, 0), (1.15, .03), (1.12, .07), (0, .07)], wood, 60).location = (TX, TY, T - .07)
    st.lathe("tablebase", [(.52, 0), (.46, .06), (.12, .14), (.10, T - .1), (.3, T - .07)], wood, 32).location = (TX, TY, 0)
    china, coffee = _get("china", (.62, .60, .55), (.84, .82, .77), (.08, .16), 2, .03), _get("coffee", (.020, .009, .004), (.055, .026, .012), (.04, .1), 2, .02)
    for i, (x, y) in enumerate(((-.62, -.10), (.60, -.02))):
        c = (TX + x, TY + y, T)
        st.lathe("mug", [(0, 0), (.11, 0), (.125, .02), (.125, .24), (.112, .24), (.108, .03), (0, .03)], china, 36).location = c
        st.lathe("brew", [(0, .20), (.11, .20)], coffee, 24).location = c
        st.tube("mughandle", [(c[0] + .12, c[1], c[2] + .20), (c[0] + .20, c[1], c[2] + .13), (c[0] + .12, c[1], c[2] + .05)], .018, china)
        ce._steam(ctx, [(c[0], c[1], T + .22, .34)], 5, .12, (.86, .86, .88), 1.9, 3.0, 3 + i, .1, "coffeesteam%d" % i)
    bun = _get("saffronbun", (.44, .19, .030), (.76, .42, .095), (.28, .45), 4, .3)
    st.lathe("plate", [(0, .01), (.22, .01), (.36, .04), (.37, .055), (.22, .03), (0, .03)], china, 44).location = (TX, TY - .42, T)
    for i, (x, y, z) in enumerate(((-.13, -.03, .07), (.14, .02, .07), (0, .12, .07), (.02, -.02, .17))):
        e = st.empty("lussebulle", (TX + x, TY - .42 + y, T + z))
        e.rotation_euler = (0, 0, i * 1.1)
        for s in (-1, 1):
            st.tube("swirl", [(s * (.075 + .058 * math.cos(u * .75) * (1 - u / 12)), .058 * math.sin(u * .75) * (1 - u / 12), .0) for u in range(9)][::-1], .032, bun, e)
            dr.ball("raisin", .017, coffee, (s * .075, 0, .030), e, .8, 10)
        st.tube("swirlmid", [(-.12, -.03, 0), (0, 0, .006), (.12, .03, 0)], .034, bun, e)
    M = sun._folk()
    uni = _get("guarduniform", (.012, .020, .044), (.045, .066, .120), (.75, .92), 4, .4, 22)
    vis = st.glow("vesttape", (.86, 1, .24), .55)
    for i, (x, y, yaw, arms) in enumerate(((TX - 1.42, TY + .30, 1.15, ((1.35, 1.35), (.6, 1.1))), (TX + 1.45, TY + .25, -1.2, ((.7, 1.1), (1.5, 1.4))))):
        g, hh = sun._man((x, y, -.24), yaw, uni, uni, M["skin"], M["hat"], .98, arms)
        for o in list(g.children):
            if o.name.startswith("hat"):
                bpy.data.objects.remove(o)
        dr.ball("knitcap", .172, uni, (0, .02, 1.84), g, .82, 24)
        st.lathe("capband", [(.166, -.03), (.174, 0), (.166, .03)], vis, 28, g).location = (0, .02, 1.80)
        st.lathe("vestband", [(.27, -.03), (.275, 0), (.27, .03)], vis, 28, g).location = (0, 0, 1.18)
        dr.swing(g, ctx, .07, .9, i * 2, 2)
        st.box("stool", (.44, .44, .08), (x, y + .02, .62), wood, .03)
    dr.flame(ctx, (TX + .12, TY + .28, T + .28), .12, 60, None, 5)
    st.lathe("tablecandle", [(0, 0), (.09, 0), (.09, .02), (.030, .03), (.030, .26), (0, .26)], wax, 20).location = (TX + .12, TY + .28, T)
    # shelf with jars, a clock
    for z in (2.3, 3.3):
        st.box("shelf", (1.7, .32, .07), (-2.1, Y - .28, z), wood, .01)
        for q in range(5):
            st.lathe("jar", [(0, 0), (.12, 0), (.14, .05), (.14, .30), (.09, .37), (.10, .42), (0, .42)], _get("jar%d" % (q % 2), *(((.05, .10, .09), (.14, .24, .21)) if q % 2 else ((.20, .10, .04), (.42, .24, .12))), (.1, .3), 3, .1), 22).location = (-2.75 + .32 * q, Y - .28, z + .035)
    q = st.light("AREA", (TX - .4, -1.8, 4.6), (TX, TY, T), 120, (1, .78, .50), 1.6)
    q.visible_glossy = q.visible_camera = False
    st.light("AREA", (-3.4, -4.8, 4.2), (-.3, -.3, .8), 190, (1, .80, .56), 2.2).visible_glossy = False
    st.light("AREA", (4.6, -4.0, 4.6), (1.4, 1, 1), 130, (.62, .72, 1), 2.6).visible_glossy = False
    st.camera((-.5, -7.8, 2.4), (.40, 1.5, 2.35), ctx.move, ctx.amount, F, 30, (1.5, 1.6, 2.2), 7)
    st.grade(bloom=.6, threshold=1.0, exposure=.10)


def goat_arrow(ctx):
    """2005: on a snowy rooftop above the square, somebody dressed as Santa and somebody dressed as a gingerbread man. Santa draws a bow; the arrow is on fire, and it flies."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2005)
    st.world_stars(1.4, (.008, .016, .050))
    snow = ce._snowmat()
    flat = lambda x, y: (.10 * st.fbm(x, y, 1.5, 5, 3)) * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("roofdeck", 18, 300, lambda x, y: flat(x, y) if y < 3.4 else -6, snow, (0, -2))
    brick = dr.blocks("parapet", (.150, .050, .032), (.330, .130, .085), (.10, .09, .08), (2.2, 2.2, 5.0), 1.0, .5, (.85, .95))
    st.box("parapetwall", (18, .30, .72), (0, 3.45, .30), brick, 0)
    st.box("parapetsnow", (18, .40, .13), (0, 3.45, .71), snow, .05)
    for x, w, H in ((-2.9, .8, 1.9), (4.6, .9, 2.3)):
        st.box("chimneystack", (w, .7, H), (x, 2.7, H / 2), brick, .01)
        st.box("chimneycap", (w + .14, .84, .10), (x, 2.7, H), snow, .04)
        for q in (-.18, .18):
            st.lathe("pot", [(.10, 0), (.12, .05), (.09, .3), (.11, .34), (.08, .34)], _get("potclay", (.170, .070, .040), (.360, .170, .105), (.8, .95), 4, .4), 20).location = (x + q, 2.7, H + .05)
        ce._steam(ctx, [(x, 2.7, H + .3, .9)], 8, .10, (.50, .54, .62), 2.0, 4.2, int(x) + 9, .6, "chimneysmoke")
    # the square far below, with the goat lit up
    st.terrain("below", 60, 120, lambda x, y: -5.6, snow, (0, 34))
    tints = (((.42, .24, .070), (.62, .40, .15)), ((.32, .070, .045), (.50, .15, .10)), ((.46, .40, .28), (.66, .60, .46)), ((.18, .24, .26), (.32, .40, .42)))
    lit = st.glow("windowlit", (1, .66, .30), 2.4)
    roof = _get("copperroof", (.030, .030, .034), (.10, .10, .11), (.6, .85), 4, .3)
    x = -16
    for i in range(10):
        w, H = r.uniform(2.8, 4.0), r.uniform(5.0, 7.6)
        y = 24 + r.uniform(-.5, 1)
        st.box("facade", (w, 3, H), (x + w / 2, y + 1.5, -5.6 + H / 2), _get("plaster%d" % (i % 4), *tints[i % 4], (.85, .97), 1.4, .3), .02)
        st.box("roofslope", (w, 2.4, .12), (x + w / 2, y + .8, -5.6 + H + .8), snow, .02, (.76, 0, 0))
        for q in range(4):
            for z in range(int(H / 1.4)):
                if r.random() < .6:
                    st.box("pane", (.42, .04, .72), (x + w * (q + .5) / 4, y - .03, -4.6 + 1.35 * z), lit, 0)
        x += w + .05
    st.tube("steeple", [(8.5, 30, -5), (8.5, 30, 2), (8.5, 30, 4)], 1.0, _get("plaster2", *tints[2], (.85, .97), 1.4, .3))
    st.lathe("spire", [(1.3, 0), (.7, .9), (.2, 2.6), (.05, 5), (0, 5.1)], _get("coppergreen", (.040, .120, .095), (.110, .260, .210), (.6, .8), 3, .4), 8).location = (8.5, 30, 4)
    G = (-.9, 14.5, -3.9)
    _goat(G, .10, 1.25, 0, False)
    for lx, c in ((-4.6, (1, .86, .62)), (3.4, (1, .80, .54))):
        q = st.light("SPOT", (lx, 9.5, -3.6), (-.6, 14.5, .2), 2600, c, .4)
        q.data.spot_size, q.data.spot_blend, q.visible_camera = .9, .9, False
    # Santa with the bow
    M = sun._folk()
    red = _get("santared", (.33, .012, .012), (.66, .045, .040), (.75, .92), 4, .5, 20)
    fur = _get("santafur", (.62, .61, .60), (.88, .87, .85), (.9, .98), 9, 1.0, 40)
    SX, SY = 1.35, .35
    g, hh = sun._man((SX, SY, .02), 3.28, red, red, M["skin"], M["hat"], 1.12, ((1.62, .05), (1.55, 1.75)))
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    dr.ball("belly", .30, red, (0, -.05, 1.0), g, .95, 30)
    st.lathe("belt", [(.300, -.04), (.312, 0), (.300, .04)], bpy.data.materials.get("signiron") or _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4), 36, g).location = (0, -.02, .98)
    st.lathe("hem", [(.25, -.05), (.32, -.02), (.32, .03), (.25, .05)], fur, 32, g).location = (0, 0, .62)
    st.lathe("santahat", [(.175, 0), (.150, .13), (.090, .27), (.035, .38), (0, .40)], red, 28, g).location = (0, .02, 1.86)
    st.lathe("hatband", [(.16, -.045), (.205, -.02), (.205, .025), (.16, .045)], fur, 32, g).location = (0, .02, 1.87)
    dr.ball("hatball", .065, fur, (.03, .06, 2.27), g, 1, 16)
    for i in range(30):
        dr.ball("beard", r.uniform(.045, .075), fur, (r.uniform(-.13, .13), -.10 - r.uniform(0, .07), 1.70 - r.uniform(0, .26)), g, 1, 12)
    dr.swing(g, ctx, .025, .8, 0, 2)
    # bow and arrows, in world space ahead of him: he aims over the wall, down at the goat
    aim = (Vector((-.2, 14.2, -.6)) - Vector((SX - .10, SY + .7, 1.72)))
    aim.normalize()
    B = st.empty("bow", (SX - .10, SY + .66, 1.70))
    B.rotation_mode = "QUATERNION"
    B.rotation_quaternion = aim.to_track_quat("Y", "Z")
    st.tube("bowstave", [(0, -.24, -.72), (0, .0, -.42), (0, .08, 0), (0, .0, .42), (0, -.24, .72)], .026, gs._wood("bowwood", (.120, .060, .026), (.310, .175, .085)), B, lambda u: .7 + .9 * math.sin(math.pi * u))
    shaft, fuse = gs._wood("ladderwood", (.150, .095, .045), (.380, .270, .150)), .42
    st.tube("string", [(0, -.24, -.72), (0, -.24, 0), (0, -.24, .72)], .006, fur, B)
    for i in range(3):
        A = st.empty("arrow", (0, 0, 0))
        A.rotation_mode = "QUATERNION"
        st.tube("shaft", [(0, -.45, 0), (0, 0, 0), (0, .45, 0)], .012, shaft, A)
        for q in range(3):
            o = st.box("fletch", (.004, .16, .07), (0, -.40, 0), red, 0, parent=A)
            o.rotation_euler = (0, TAU * q / 3, 0)
        dr.ball("fireball", .075, st.glow("arrowfire", (1, .42, .08), 11), (0, .46, 0), A, 1.2, 14)
        for q in range(5):
            dr.ball("firetail", .060 - .009 * q, st.glow("arrowtail", (1, .26, .04), 5), (0, .40 - .10 * q, .02 * q), A, 1, 10)
        lamp = st.light("POINT", (0, .5, 0), (0, 0, 0), 60, (1, .46, .14), .1)
        lamp.parent, lamp.visible_camera, lamp.visible_glossy = A, False, False
        start = Vector(B.location) + aim * .22
        t0 = (fuse + i * .30) * F
        end = Vector((-.5 + .5 * i, 14.1, -.7 + .4 * i))
        for f in range(0, F + 1, 2):
            t = (f - t0) / fps
            if t < 0:
                gone = i > 0 and f < t0 - .16 * F
                p, d = start - aim * .28 * st.smooth(1 + t / 1.0) + (Vector((0, 0, -30)) if gone else Vector()), aim
            else:
                u = min(1, t / 1.25)
                p = start.lerp(end, u) + Vector((0, 0, 3.0 * u * (1 - u)))
                d = (end - start) + Vector((0, 0, 3.0 * (1 - 2 * u)))
            A.location, A.rotation_quaternion = p, d.to_track_quat("Y", "Z")
            A.keyframe_insert("location", frame=f)
            A.keyframe_insert("rotation_quaternion", frame=f)
    # the gingerbread man, delighted
    bread, ice = _get("gingerbread", (.170, .070, .022), (.390, .190, .075), (.75, .92), 3, .5, 16), _get("icing", (.74, .72, .68), (.92, .90, .87), (.35, .5), 4, .15)
    P = st.empty("gingerbreadman", (2.75, .75, .02))
    P.rotation_euler = (0, 0, -.42)
    out = []
    for cx, cz, R, a0, a1 in ((0, 1.62, .34, -50, 230), (-.62, 1.10, .15, 75, 285), (-.30, .14, .17, 150, 380), (.30, .14, .17, 160, 390), (.62, 1.10, .15, -105, 105)):
        out += [(cx + R * math.cos(math.radians(a0 + (a1 - a0) * q / 14)), cz + R * math.sin(math.radians(a0 + (a1 - a0) * q / 14))) for q in range(15)]
    n_ = len(out)
    o = st.mesh_obj("biscuit", [(x, -.09, z) for x, z in out] + [(x, .09, z) for x, z in out] + [(0, -.105, 1.0), (0, .105, 1.0)], [(i, (i + 1) % n_, n_ + (i + 1) % n_, n_ + i) for i in range(n_)] + [((i + 1) % n_, i, 2 * n_) for i in range(n_)] + [(n_ + i, n_ + (i + 1) % n_, 2 * n_ + 1) for i in range(n_)], bread, True, P)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method = .05, 3, "ANGLE"
    P2 = -.125
    for x in (-.12, .12):
        dr.ball("icingeye", .045, ice, (x, P2, 1.70), P, 1, 16)
    st.tube("icingsmile", [(-.15, P2, 1.55), (-.08, P2, 1.48), (0, P2, 1.46), (.08, P2, 1.48), (.15, P2, 1.55)], .020, ice, P)
    for z in (1.12, .92, .72):
        dr.ball("button", .050, red, (0, P2, z), P, 1, 16)
    for s in (-1, 1):
        for cx, cz, dx, dz in ((.60, 1.10, .045, .12), (.30, .20, .13, .02)):
            st.tube("icingcuff", [(s * cx - dx, P2, cz - dz), (s * cx - dx / 3, P2, cz + .025 - dz / 3), (s * cx + dx / 3, P2, cz - .025 + dz / 3), (s * cx + dx, P2, cz + dz)], .016, ice, P)
    for f in range(0, F + 3, 3):
        t = f / fps
        P.location.z = .02 + .16 * abs(math.sin(t * 4.2)) * st.smooth((f / F - .40) / .1)
        P.rotation_euler = (0, .07 * math.sin(t * 4.2), -.42)
        P.keyframe_insert("location", frame=f)
        P.keyframe_insert("rotation_euler", frame=f)
    _snowfall(ctx, r, 150)
    st.light("SUN", (6, 3, 8), (1, 2, 0), .75, (.52, .68, 1), .05)
    st.light("AREA", (-3.4, -4.8, 4.6), (1.2, .8, 1.2), 330, (1, .82, .62), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -3.8, 5.0), (2.2, 1.4, 1.2), 260, (.52, .68, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.9), (.40, 1.7, 1.95), ctx.move, ctx.amount, F, 29, (1.8, .5, 1.5), 7)
    st.grade((.10, .12, .22), 16, 80, .30, .65, 1.0, .10)


def goat_birds(ctx):
    """2023: the straw still had grain in it. A noisy cloud of jackdaws is eating the goat's face."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2023)
    sky._daysky((.12, .20, .36), (.84, .78, .74), .85, .8)
    h = _wintersquare(ctx, r, True)
    k = 1.15
    G = (-.55, 4.3, h(0, 4.3) - 1.0)
    st.terrain("closefield", 14, 160, lambda x, y: h(x, y) if y < 3.0 else -1.4, ce._snowmat(), (0, -2))
    g = _goat(G, .10, k, 0, True)
    fl = _stalks()
    # bald patches: tufts pulled out
    black, grey = _get("dawblack", (.006, .006, .009), (.026, .027, .036), (.28, .5), 5, .3, 20), _get("dawgrey", (.060, .064, .074), (.165, .172, .190), (.6, .8), 6, .4, 24)
    eye, beak = st.glow("daweye", (.80, .88, .92), .9), _get("dawbeak", (.008, .008, .009), (.026, .026, .028), (.25, .4), 5, .1)

    def daw(loc, yaw, s=1.0, fly=False, i=0):
        e = st.empty("jackdaw", loc)
        e.rotation_euler, e.scale = (0, 0, yaw), (s,) * 3
        b = st.empty("dawbody", (0, 0, 0), e)
        o = dr.ball("torso", .15, black, (0, 0, .16), b, .92, 24)
        o.scale[1] *= 1.75
        o.rotation_euler = (.45 if not fly else .05, 0, 0)
        hd = st.empty("dawhead", (0, -.22, .30 if not fly else .20), b)
        dr.ball("crown", .092, black, (0, 0, 0), hd, .95, 20)
        dr.ball("nape", .088, grey, (0, .045, -.012), hd, .95, 20)
        st.lathe("bill", [(.030, 0), (.022, .05), (.006, .12), (0, .125)], beak, 12, hd).rotation_euler = (math.pi / 2 + .15, 0, 0)
        hd.children[-1].location = (0, -.07, -.01)
        for sx in (-1, 1):
            dr.ball("dawiris", .016, eye, (sx * .070, -.045, .018), hd, 1, 10)
        st.mesh_obj("tail", [(-.05, .20, .12), (.05, .20, .12), (.085, .50, .04), (-.085, .50, .04)], [(0, 1, 2, 3)], black, False, b)
        for sx in (-1, 1):
            w = st.empty("wing", (sx * .10, -.02, .20), b)
            if fly:
                st.mesh_obj("feathers", [(0, -.12, 0), (sx * .30, -.16, .02), (sx * .62, -.02, 0), (sx * .60, .10, 0), (sx * .48, .15, 0), (sx * .36, .18, 0), (sx * .20, .20, 0), (0, .18, 0)], [tuple(range(8)) if sx > 0 else tuple(range(8))[::-1]], black, False, w)
                for f in range(0, F + 2, 2):
                    w.rotation_euler = (0, -sx * .85 * math.sin(f / fps * 15 + i * 1.3), 0)
                    w.keyframe_insert("rotation_euler", frame=f)
            else:
                q = dr.ball("folded", .10, black, (sx * .045, .06, -.05), w, .75, 16)
                q.scale[1] *= 2.1
                q.scale[0] *= .45
                q.rotation_euler = (.5, 0, 0)
                st.tube("dawleg", [(sx * .045, .02, .06), (sx * .05, .0, .0), (sx * .05, -.02, -.06)], .008, beak, b)
        return e, hd
    c, s_ = math.cos(.10), math.sin(.10)
    at = lambda x, y, z: (G[0] + k * (x * c - y * s_), G[1] + k * (x * s_ + y * c), G[2] + k * z)
    perch = [((2.25, -.05, 4.18), 1.2), ((1.75, -.10, 4.50), .3), ((1.10, -.25, 5.38), 2.2), ((.55, -.34, 5.50), .5), ((.10, -.4, 5.22), 5.2), ((.8, -.35, 3.10), .4), ((.2, -.3, 3.10), 5.8), ((-.5, -.25, 3.06), .2), ((1.0, .1, 3.2), 1.0), ((-1.0, -.1, 3.02), 5.4)]
    for i, (p, yaw) in enumerate(perch):
        e, hd = daw(at(*p), yaw, 1.18, False, i)
        for f in range(0, F + 2, 2):
            t = f / fps
            peck = max(0, math.sin(t * (4 + i % 3) + i * 1.7)) ** 2 * (math.sin(t * .9 + i) > -.3)
            hd.rotation_euler = (1.0 * peck, 0, .3 * math.sin(t * 1.3 + i))
            hd.location = (0, -.22 - .05 * peck, .30 - .15 * peck)
            hd.keyframe_insert("rotation_euler", frame=f)
            hd.keyframe_insert("location", frame=f)
    for i in range(13):
        R, w, z0, ph = r.uniform(1.3, 3.2), r.choice((-1, 1)) * r.uniform(.8, 1.3), r.uniform(3.2, 6.2), r.uniform(0, 6)
        e, hd = daw((0, 0, 0), 0, 1.25, True, i)
        for f in range(0, F + 2, 2):
            a = ph + w * f / fps
            e.location = (1.3 + R * math.cos(a), 3.9 + .55 * R * math.sin(a), z0 + .25 * math.sin(f / fps * 2 + i))
            e.rotation_euler = (0, -.3 * w, a + (math.pi if w > 0 else 0))
            e.keyframe_insert("location", frame=f)
            e.keyframe_insert("rotation_euler", frame=f)
    for i in range(5):                                        # some on the snow, eating what falls
        x, y = 1.0 + .7 * i, r.uniform(1.0, 2.3)
        e, hd = daw((x, y, h(x, y) + .05), r.uniform(0, 6), 1.1, False, i + 20)
        for f in range(0, F + 2, 2):
            peck = max(0, math.sin(f / fps * 5 + i * 2.1)) ** 2
            hd.rotation_euler, hd.location = (1.2 * peck, 0, 0), (0, -.22 - .06 * peck, .30 - .20 * peck)
            hd.keyframe_insert("rotation_euler", frame=f)
            hd.keyframe_insert("location", frame=f)
    for i in range(130):
        x, y = r.uniform(-1.5, 4.6), r.uniform(.4, 3.0)
        dr.copy(fl, (x, y, h(x, y) + .01), (1.45, r.uniform(-.1, .1), r.uniform(0, 6)), r.uniform(.5, 1.1))
    for i in range(60):                                       # stalks drifting down
        x, y, ph, sp = r.uniform(-.8, 3.4), r.uniform(2.6, 3.8), r.random(), r.uniform(.25, .4)
        o = dr.copy(fl, (0, 0, 0), (0, 0, 0), r.uniform(.4, .8))
        for f in range(0, F + 3, 3):
            u = (f / fps * sp + ph) % 1
            o.location, o.rotation_euler = (x + .3 * math.sin(u * 7 + i), y, 4.4 - 4.4 * u), (u * 8 + i, u * 5, i)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    st.light("SUN", (-7, -5, 7), (1, 4, 2), 2.5, (1, .88, .72), .04)
    st.light("AREA", (-3.4, -4.8, 4.8), (-.4, -.4, .6), 190, (1, .92, .82), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (1.4, 1.4, 1.6), 260, (.60, .76, 1), 3).visible_glossy = False
    st.camera((-.5, -7.8, 2.2), (.40, 1.6, 2.65), ctx.move, ctx.amount, F, 28, (1.5, 4.0, 3.2), 7)
    st.grade((.76, .74, .76), 14, 70, .26, .55, 1.0, .04)


def goat_court(ctx):
    """A Swedish courtroom in dark wood: a visitor in a baseball cap stands in the dock, the judge leans down, and on the table lies the evidence: one cigarette lighter, and a model goat, slightly singed."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2001)
    st.world_color((.022, .018, .016), .5)
    wood, light = gs._wood("courtoak", (.060, .030, .015), (.200, .115, .060)), gs._wood("pinewood", (.190, .115, .052), (.450, .310, .165))
    st.box("floor", (16, 20, .1), (0, 0, -.05), gs._planks("courtfloor", (.090, .056, .032), (.270, .180, .110), .22), 0)
    st.box("wall", (16, .3, 10), (0, 5.8, 5), _get("courtwall", (.190, .180, .150), (.360, .345, .300), (.85, .97), 1.2, .2), 0)
    for i in range(13):
        x = -6 + 1.05 * i
        st.box("panel", (.98, .10, 2.7), (x, 5.62, 1.35), wood, .02)
        st.box("panelinset", (.70, .06, 2.2), (x, 5.55, 1.35), wood, .03)
    st.box("panelrail", (14, .18, .12), (0, 5.58, 2.76), wood, .02)
    # three crowns on the wall
    gold = _get("coingold", (.52, .30, .050), (.90, .62, .18), (.16, .30), 6, .2, metallic=1)
    st.lathe("shield", [(0, .06), (.92, .06), (.98, .0), (0, 0)], _get("shieldblue", (.012, .050, .160), (.040, .120, .330), (.3, .5), 3, .2), 48).location = (1.5, 5.45, 4.55)
    o = next(q for q in bpy.data.objects if q.name.startswith("shield"))
    o.rotation_euler = (math.pi / 2, 0, 0)
    for cx, cz in ((1.12, 4.78), (1.88, 4.78), (1.5, 4.18)):
        pts = [(-.24, -.12), (-.28, .12), (-.14, .02), (0, .20), (.14, .02), (.28, .12), (.24, -.12)]
        st.mesh_obj("crown", [(cx + a, 5.36, cz + b) for a, b in pts], [tuple(range(7))], gold, False)
        for a, b in ((-.28, .14), (0, .23), (.28, .14)):
            dr.ball("crownball", .035, gold, (cx + a, 5.35, cz + b), None, 1, 12)
    # judge's bench
    BX, BY = 1.5, 3.9
    st.box("bench", (3.9, .9, 1.75), (BX, BY, .875), wood, .03)
    st.box("benchtop", (4.1, 1.1, .10), (BX, BY, 1.80), wood, .03)
    for i in range(4):
        st.box("benchpanel", (.80, .05, 1.2), (BX - 1.42 + .95 * i, BY - .47, .85), wood, .03)
    M = sun._folk()
    robe = _get("robe", (.014, .014, .018), (.048, .048, .058), (.75, .92), 4, .4, 22)
    g, hh = sun._man((BX + .1, BY + .75, .62), -.08, robe, robe, M["skin"], M["hat"], 1.05, ((.9, 1.2), (1.5, 1.2)))
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    silver = _get("hairsilver", (.26, .26, .27), (.52, .52, .54), (.6, .8), 6, .6, 30)
    dr.ball("hair", .158, silver, (0, .035, 1.82), g, .92, 24)
    for s in (-1, 1):
        dr.ball("hairside", .075, silver, (s * .13, .02, 1.70), g, 1.4, 16)
        st.tube("glasses", [(s * .05 + .045 * math.cos(TAU * q / 16), -.165, 1.745 + .045 * math.sin(TAU * q / 16)) for q in range(17)], .006, gold, g)
    st.box("bands", (.10, .02, .20), (0, -.20, 1.44), _get("trimwhite", (.36, .34, .30), (.62, .60, .54), (.5, .7), 3, .2), .005, parent=g)
    dr.swing(g, ctx, .05, .8, 1, 0)
    GV = st.empty("gavel", (BX - .75, BY - .15, 1.92))
    st.tube("gavelhandle", [(.0, -.05, .0), (.18, -.12, .02), (.38, -.2, .04)], .020, light, GV)
    o = st.lathe("gavelhead", [(0, -.12), (.07, -.12), (.075, -.08), (.055, -.05), (.055, .05), (.075, .08), (.07, .12), (0, .12)], light, 24, GV)
    o.rotation_euler = (1.0, 0, 0)
    st.lathe("gavelblock", [(0, 0), (.13, 0), (.13, .05), (0, .05)], wood, 28).location = (BX - .75, BY - .15, 1.85)
    for f in range(0, F + 1):
        t = (f / fps) % 2.4
        GV.location.z = 1.965 + .20 * max(0, math.sin(min(1, t / .5) * math.pi))
        GV.keyframe_insert("location", frame=f)
    # the visitor
    g, hh = sun._man((3.35, 2.15, .30), .75, _get("touristjacket", (.34, .060, .020), (.60, .160, .060), (.7, .9), 4, .4, 20), _get("jeans", (.022, .040, .085), (.070, .115, .205), (.85, .97), 5, .4, 26), M["skin"], M["hat"], .98, ((.75, 1.5), (.75, 1.5)))
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    blue = _get("capblue", (.02, .10, .22), (.06, .22, .42), (.3, .5), 3, .05)
    st.lathe("cap", [(.160, -.05), (.165, .02), (.140, .10), (.07, .15), (0, .16)], blue, 28, g).location = (0, .01, 1.82)
    st.box("brim", (.22, .20, .02), (0, -.21, 1.80), blue, .008, parent=g)
    dr.swing(g, ctx, .06, 1.3, 3, 2)
    st.box("dockfloor", (1.5, 1.5, .28), (3.4, 2.1, .14), wood, .02)
    for i in range(9):
        a = i / 8
        st.tube("baluster", [(2.65 + 1.5 * a, 1.38, .28), (2.65 + 1.5 * a, 1.38, .7), (2.65 + 1.5 * a, 1.38, 1.12)], .030, wood)
        st.tube("baluster", [(2.65, 1.38 + 1.4 * a, .28), (2.65, 1.38 + 1.4 * a, .7), (2.65, 1.38 + 1.4 * a, 1.12)], .030, wood)
    st.box("dockrail", (1.64, .13, .09), (3.4, 1.38, 1.16), wood, .02)
    st.box("dockrail", (.13, 1.5, .09), (2.65, 2.1, 1.16), wood, .02)
    # evidence table: the lighter, big and centre, and the little goat
    EX, EY, T = .85, .55, 1.02
    st.box("evtable", (1.9, .95, .08), (EX, EY, T - .04), light, .02)
    for x in (-.85, .85):
        for y in (-.38, .38):
            st.box("evleg", (.08, .08, T - .08), (EX + x, EY + y, (T - .08) / 2), light, .01)
    st.box("evcloth", (1.0, .80, .012), (EX + .28, EY, T + .006), _get("tablevelvet", (.020, .032, .100), (.066, .095, .260), (.75, .95), 3, .4, 14), 0)
    e = st.empty("lighter", (EX + .36, EY - .10, T + .012))
    e.rotation_euler = (0, 0, .3)
    st.box("lighterbody", (.20, .09, .34), (0, 0, .17), dr.glass("lighterred", (1, .10, .07), 1.25), .03, parent=e)
    st.box("lightercore", (.13, .045, .24), (0, 0, .14), _get("lighterfluid", (.42, .020, .014), (.72, .060, .040), (.15, .3), 2, .05), .015, parent=e)
    st.box("lightertop", (.19, .085, .09), (0, 0, .385), _get("boltsteel", (.30, .31, .32), (.55, .56, .57), (.2, .4), 5, .2, metallic=.9), .012, parent=e)
    o = st.lathe("sparkwheel", [(0, -.03), (.045, -.03), (.045, .03), (0, .03)], bpy.data.materials["boltsteel"], 22, e)
    o.location, o.rotation_euler = (.05, 0, .435), (math.pi / 2, 0, 0)
    tag = _get("trimwhite", (.36, .34, .30), (.62, .60, .54), (.5, .7), 3, .2)
    st.box("tag", (.30, .18, .008), (EX + .70, EY - .22, T + .02), tag, .004, (0, 0, -.25))
    _goat((EX - .52, EY + .02, T), -.5, .145, 0, True, 5)
    ce._steam(ctx, [(EX - .44, EY, T + .74, .30)], 5, .16, (.42, .40, .40), 1.8, 2.6, 2, .15, "singe")
    q = st.light("SPOT", (EX - .8, -2.2, 5.4), (EX + .1, EY, T), 620, (1, .90, .72), .15)
    q.data.spot_size, q.data.spot_blend, q.visible_camera = .40, .8, False
    # benches and tall windows with snow light
    for x in (-3.6, 5.4):
        st.box("tallwindow", (1.3, .06, 3.0), (x, 5.60, 4.6), st.glow("snowlight", (.72, .84, 1), 1.5), 0)
        for bx, bz, sx, sz in ((0, 1.5, 1.5, .12), (0, -1.5, 1.6, .14), (-.68, 0, .12, 3), (.68, 0, .12, 3), (0, 0, .06, 3), (0, .5, 1.3, .06), (0, -.5, 1.3, .06)):
            st.box("sash", (sx, .14, sz), (x + bx, 5.54, 4.6 + bz), tag, .01)
        q = st.light("AREA", (x, 5.2, 4.6), (x * .4, 1, .6), 150, (.72, .84, 1), 1.6)
        q.visible_camera = q.visible_glossy = False
    for x in (-1.6, 3.6):
        st.lathe("pendant", [(.04, .5), (.05, .3), (.30, .02), (.28, 0), (0, .06)], gold, 32).location = (x, 2.6, 5.6)
        dr.ball("pendantbulb", .11, st.glow("windowlit", (1, .66, .30), 2.6), (x, 2.6, 5.62), None, 1, 16)
        q = st.light("POINT", (x, 2.4, 5.3), (0, 0, 0), 150, (1, .78, .50), .3)
        q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -4.8, 4.6), (-.2, .2, .8), 190, (1, .84, .62), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -3.6, 5.0), (1.8, 2.4, 1.4), 230, (.60, .74, 1), 2.8).visible_glossy = False
    st.motes(50, ((-3, 5), (-2, 4), (.6, 5)), .005, st.glow("dustgold", (1, .78, .45), 2.0), F, (.02, 0, .02), 5)
    st.camera((-.5, -7.6, 2.7), (.40, 1.5, 2.15), ctx.move, ctx.amount, F, 30, (1.4, 1.8, 1.7), 6)
    st.grade(bloom=.45, threshold=1.0, exposure=.12)


ALL = (goat_square, goat_build, goat_cafe, goat_arrow, goat_birds, goat_court)
WARM = ((1, .84, .64), (.50, .66, 1), .9)
_S = dict(at=(-1.15, -2.4, None), scale=.80, yaw=28, outfit="none", calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=WARM)
IN_ = dict(_S, at=(-1.15, -2.2, 0), front=dict(at=(-.85, -2.8, 0), yaw=0))
SETS = {
    "goat_square": dict(_S, hero=(1.2, 4.4, 2.6), look=(1.4, 4.4, 3.4), act="amazed", cam=((-.5, -8.2, 2.0), (.35, 1.7, 2.75), 27)),
    "goat_build": dict(_S, hero=(1.1, 4.2, 2.6), look=(1.3, 4.2, 3.4), act="point", cam=((-.5, -8.2, 2.0), (.35, 1.7, 2.85), 27), light=((1, .90, .78), (.60, .76, 1), 1.0)),
    "goat_cafe": dict(IN_, hero=(1.5, 1.4, 2.2), look=(1.7, 2.6, 2.6), act="point", cam=((-.5, -7.8, 2.4), (.40, 1.5, 2.35), 30)),
    "goat_arrow": dict(_S, hero=(1.7, .5, 1.5), look=(1.7, .5, 2.0), act="amazed", cam=((-.5, -8.0, 2.9), (.40, 1.7, 1.95), 29)),
    "goat_birds": dict(_S, hero=(1.5, 3.8, 3.2), look=(1.5, 3.8, 3.8), act="amazed", cam=((-.5, -7.8, 2.2), (.40, 1.6, 2.65), 28), light=((1, .92, .82), (.60, .76, 1), 1.0)),
    "goat_court": dict(IN_, hero=(1.4, 1.8, 1.7), look=(1.2, 1.4, 1.7), act="lean_in", cam=((-.5, -7.6, 2.7), (.40, 1.5, 2.15), 30)),
}
