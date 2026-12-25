"""Lituya Bay, Alaska, 1958: a calm fjord, the falling mountain, the tallest wave on record, and two small boats that rode it."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_ghost as gs
import scenes_ice as ice
import scenes_sky as sky
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau


def _get(name, *a, **k):
    return bpy.data.materials.get(name) or st.surface(name, *a, **k)


def _pines():
    leaf, bark = st.surface("needles", (.007, .024, .013), (.032, .075, .040), (.8, .95), 2, .6, 9), st.surface("bark", (.030, .018, .010), (.10, .062, .036), (.85, .97), 4, .9, 18)
    return [sun._pine(i, leaf, bark) for i in range(3)]


def _forest(kinds, r, n, xs, ys, z, keep, k=(.35, .6)):
    """Pines scattered over a slope wherever keep(x, y, z) says yes."""
    c = 0
    for i in range(n * 8):
        if c >= n:
            break
        x, y = r.uniform(*xs), r.uniform(*ys)
        h = z(x, y)
        if keep(x, y, h):
            s, a = r.uniform(*k), r.uniform(0, 6)
            for o in kinds[i % 3]:
                dr.copy(o, (x, y, h - .1), (0, 0, a), s)
            c += 1


def _alp(name, line=9.0, bald=None):
    """Mountain rock: green low down, grey cliffs, snow on whatever is high and flat enough. bald: scoured pale below this height."""
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .42, "Detail": 12, "Roughness": .68}).outputs[0]
    up = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]
    z = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    rough = n.math("SUBTRACT", a, .5)
    rock = n.ramp(a, [(.34, (.050, .052, .056)), (.50, (.130, .128, .124)), (.66, (.265, .255, .235))])
    green = n.ramp(a, [(.35, (.020, .040, .016)), (.65, (.085, .125, .045))])
    low = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", z, n.math("MULTIPLY", rough, 7)), "From Min": line * .62, "From Max": line * .40}).outputs[0]
    col = n.add("ShaderNodeMix", {0: n.math("MULTIPLY", low, n.add("ShaderNodeMapRange", {"Value": up, "From Min": .30, "From Max": .55}).outputs[0]), 6: rock, 7: green}, data_type="RGBA").outputs[2]
    if bald is not None:
        s = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", z, n.math("MULTIPLY", rough, 2.4)), "From Min": bald + .12, "From Max": bald - .12}).outputs[0]
        col = n.add("ShaderNodeMix", {0: s, 6: col, 7: n.ramp(a, [(.35, (.215, .165, .110)), (.65, (.430, .360, .270))])}, data_type="RGBA").outputs[2]
    w = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": n.math("ADD", z, n.math("MULTIPLY", rough, 9)), "From Min": line * .95, "From Max": line * 1.15}).outputs[0], n.add("ShaderNodeMapRange", {"Value": n.math("ADD", up, n.math("MULTIPLY", rough, .9)), "From Min": .36, "From Max": .55}).outputs[0])
    n.link(n.add("ShaderNodeMix", {0: w, 6: col, 7: (.74, .79, .87, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .9
    n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": .8, "Distance": .6}).outputs[0], b.inputs["Normal"])
    return m


def _fjord(name="fjordrock", bald=None, seed=4, trees=700, r=None, water=-1.5):
    """Steep forested walls left and right of a long bay, with a glacier and white peaks closing the far end. Returns the height function."""
    def z(x, y):
        c = 1.2 + 1.6 * math.sin(y * .05)
        side = st.smooth((abs(x - c) - 7.5 - y * .055 + 2.0 * st.fbm(x, y, 9, 4, seed)) / 13)
        end = st.smooth((y - 74) / 26)
        ridge = max(0, 1 - 2 * abs(st.fbm(x, y, 26, 6, seed + 1)))
        h = side * (7 + 9 * ridge + .06 * y) + end * (7 + 21 * ridge * ridge + 5 * math.exp(-((x + 8) / 14) ** 2)) + (side + end) * 1.1 * st.fbm(x, y, 4, 6, 2)
        return water - 1.2 + min(h, 34)
    o = st.terrain(name, 150, 380, z, _alp(name, 13, bald), (0, 72))
    # the glacier coming down between the peaks
    g = ice._snow("glacierice") if not bpy.data.materials.get("glacierice") else bpy.data.materials["glacierice"]
    v, n, mm = [], 60, 14
    for j in range(n + 1):
        u = j / n
        y = 72 + 34 * u
        for i in range(mm + 1):
            s = i / mm * 2 - 1
            x = 2.5 + 3 * math.sin(u * 3) + s * (4.6 - 1.4 * u)
            v.append((x, y, water + (1.7 if j else -.4) + 13 * u ** 1.25 - .9 * s * s + .35 * abs(st.fbm(x, y, .9, 5, 3)) * 3))
    st.mesh_obj("glacier", v, [(j * (mm + 1) + i, j * (mm + 1) + i + 1, (j + 1) * (mm + 1) + i + 1, (j + 1) * (mm + 1) + i) for j in range(n) for i in range(mm)], g, True)
    if trees:
        lo = bald if bald is not None else water
        _forest(_pines(), r or random.Random(seed), trees, (-24, 26), (14, 76), z, lambda x, y, h: lo + .5 < h < 7.0 + 1.5 * math.sin(x), (.24, .42))
    return z


def _fishboat(ctx, loc, yaw, k=1.0, name="EDRIE", crew=1, lamps=True, bob=True, hull=((.30, .31, .30), (.56, .57, .55))):
    """A wooden salmon troller about twelve metres long, bow toward -Y, with a wheelhouse and tall fishing poles."""
    e = st.empty("fishboat", loc)
    e.rotation_euler, e.scale = (0, 0, yaw), (k, k, k)
    white, trim, wood, black = _get("trollerhull" + name, *hull, (.4, .65), 2, .3, 12), _get("trollertrim", (.020, .065, .110), (.060, .150, .220), (.4, .6), 3, .3), gs._wood("trollerdeck", (.120, .078, .045), (.320, .225, .140)), _get("lorryblack", (.008, .008, .009), (.026, .026, .028), (.5, .8), 5, .3)
    n, rows = 44, 9

    def q(u, h):                                            # u 0 stern .. 1 bow, h 0 keel .. 1 rail
        w = 1.02 * (math.sin(math.pi * min(1, (1.03 - u) / .62) / 2) ** .8) * (.86 + .14 * min(1, u / .2))
        return w * (.10 + .90 * h ** .55), 2.6 - 5.2 * u - .55 * h * max(0, u - .8) / .2, -.75 + 1.35 * h + .62 * h * max(0, u - .35) ** 1.6
    v = [(sd * q(i / n, j / rows)[0], *q(i / n, j / rows)[1:]) for sd in (-1, 1) for j in range(rows + 1) for i in range(n + 1)]
    f = [(o + j * (n + 1) + i, o + j * (n + 1) + i + 1, o + (j + 1) * (n + 1) + i + 1, o + (j + 1) * (n + 1) + i) for o in (0, (rows + 1) * (n + 1)) for j in range(rows) for i in range(n)]
    f += [(j * (n + 1), (j + 1) * (n + 1), (rows + 1 + j + 1) * (n + 1), (rows + 1 + j) * (n + 1)) for j in range(rows)]
    st.mesh_obj("troller", v, f, white, True, e)
    dk = [(sd * max(0, q(i / n, .86)[0] - .03), q(i / n, .86)[1], q(i / n, .80)[2]) for i in range(n + 1) for sd in (-1, 1)]
    st.mesh_obj("deck", dk, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], wood, False, e)
    for sd in (-1, 1):
        st.tube("rail", [(sd * q(i / 24, 1)[0], *q(i / 24, 1)[1:]) for i in range(25)], .040, trim, e)
        st.tube("wale", [(sd * (q(i / 24, .72)[0] + .015), *q(i / 24, .72)[1:]) for i in range(25)], .024, trim, e)
        a = Vector(q(.86, .62))
        a.x *= sd
        wow._text(name, .17, trim, (a.x * 1.05 + sd * .015, a.y + .22, a.z + .08), (math.pi / 2 - .1, 0, sd * 1.13), e, extrude=.002)
    st.box("house", (1.10, 1.45, 1.05), (0, -.25, .92), white, .05, parent=e)
    st.box("roof", (1.30, 1.75, .09), (0, -.28, 1.49), trim, .03, parent=e)
    pane = st.glow("cabinpane", (1, .70, .36), 1.6 if lamps else .1)
    for x in (-.33, 0, .33):
        st.box("window", (.26, .03, .34), (x, -.985, 1.12), pane, .01, parent=e)
    for sd in (-1, 1):
        for y in (-.62, -.10):
            st.box("window", (.03, .36, .34), (sd * .555, y, 1.12), pane, .01, parent=e)
    st.box("hatch", (.75, .75, .22), (0, 1.25, .46), wood, .02, parent=e)
    st.tube("exhaust", [(.35, .35, 1.4), (.35, .35, 1.8), (.35, .35, 2.15)], .045, black, e)
    st.tube("mast", [(0, .62, .3), (0, .62, 2.2), (0, .62, 4.1)], .050, wood, e, lambda u: 1.2 - .5 * u)
    for sd in (-1, 1):
        st.tube("pole", [(sd * .85, .55, .5), (sd * 1.10, .55, 2.6), (sd * 1.45, .55, 4.8)], .032, wood, e, lambda u: 1.2 - .7 * u)
        st.tube("stay", [(0, .62, 4.0), (sd * .5, .6, 3.4), (sd * 1.22, .55, 3.3)], .008, black, e)
    st.tube("stay", [(0, .62, 4.05), (0, -1.3, 2.6), (0, -2.95, 1.15)], .008, black, e)
    st.tube("stay", [(0, .62, 4.05), (0, 1.6, 2.3), (0, 2.5, .65)], .008, black, e)
    dr.ball("mastlamp", .06, st.glow("mastlamp", (1, .86, .62), 9 if lamps else .5), (0, .55, 3.2), e, 1, 14)
    M = sun._folk()
    yellow = _get("oilskin", (.40, .25, .020), (.68, .46, .060), (.35, .55), 4, .2)
    if crew:
        p, _ = sun._man((.0, 1.05, .36), .0, yellow, yellow, M["skin"], M["beard"], .92, ((1.0, .5), (2.4, .4)))
        p.parent = e
        dr.swing(p, ctx, .08, 1.4, 0, 2)
        if crew > 1:                                        # the boy, holding on beside his father
            c, _ = sun._man((.46, .95, .36), .1, _get("kidcoat", (.24, .040, .030), (.44, .090, .070), (.85, .97), 4, .5, 26), M["pants"], M["skin"], M["beard"], .62, ((1.3, .5), (1.5, .6)))
            c.parent = e
            dr.swing(c, ctx, .08, 1.6, 1, 2, base=.1)
    if lamps:
        l_ = st.light("POINT", (0, -1.5, 1.6), (0, 0, 0), 24, (1, .72, .40), .2)
        l_.parent = e
        l_.visible_camera = l_.visible_glossy = False
    if bob:
        for f in range(0, ctx.frames + 6, 6):
            t = f / ctx.fps
            e.location = (loc[0], loc[1], loc[2] + .05 * math.sin(t * 1.0))
            e.rotation_euler = (.018 * math.sin(t * .9), .030 * math.sin(t * .75 + 1), yaw + .02 * math.sin(t * .3))
            e.keyframe_insert("location", frame=f)
            e.keyframe_insert("rotation_euler", frame=f)
    return e


def _spray(name="whitespray", strength=.55):
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 2.2, "Detail": 9, "Roughness": .7}).outputs[0]
    fc = n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    al = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": a, "From Min": .36, "From Max": .66}).outputs[0], n.math("SUBTRACT", 1, n.math("POWER", fc, 1.1)))
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MULTIPLY", al, strength), 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: n.add("ShaderNodeBsdfDiffuse", {"Color": (.74, .79, .82, 1)}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def _wall_of_water(ctx, y0, H, width=70, base=-1.5, speed=.5, yaw=0.0, foam=.55, seed=3, dark=(.004, .026, .032), pale=(.040, .170, .160)):
    """One huge smooth-backed wave with a steep, veined face and a torn white crest, coming toward -Y."""
    e = st.empty("greatwave", (0, y0, base))
    e.rotation_euler = (0, 0, yaw)
    prof = [(-.95, .0), (-.70, .03), (-.50, .10), (-.36, .22), (-.27, .38), (-.21, .55), (-.18, .72), (-.17, .86), (-.14, .96), (-.06, 1.0), (.08, .97), (.35, .80), (.75, .52), (1.3, .24), (2.0, .06), (2.6, .0)]
    # a smooth curve through those points
    P = []
    for a, b in zip(prof, prof[1:]):
        for q in range(7):
            u = q / 7
            P.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    P.append(prof[-1])
    for _ in range(6):
        P = [P[0]] + [((P[i - 1][0] + 2 * P[i][0] + P[i + 1][0]) / 4, (P[i - 1][1] + 2 * P[i][1] + P[i + 1][1]) / 4) for i in range(1, len(P) - 1)] + [P[-1]]
    nx, ny = 240, len(P)
    v = []
    for i in range(nx + 1):
        x = -width / 2 + width * i / nx
        k = .90 + .16 * st.fbm(x, 1, 11, 4, seed)
        sh = 1.1 * st.fbm(x, 5, 9, 4, seed + 1)
        for a, b in P:
            c = b * (.03 * H * st.fbm(x * 1.3, a * 9, 1.1, 5, seed + 2) + .05 * H * max(0, b - .8) * 5 * abs(st.fbm(x, 9, .9, 5, seed + 3)))
            v.append((x, a * H + sh * b + c, b * H * k + .10 * st.fbm(x, a * H, 1.3, 5, seed + 4)))
    m, n, b = st.material("wavewall")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    zz = n.math("DIVIDE", n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2], H)
    mp = n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1.0, 1.0, .16)})
    for f in (0, ctx.frames):
        mp.inputs["Location"].default_value = (0, 0, -.42 * f / ctx.fps)
        mp.inputs["Location"].keyframe_insert("default_value", frame=f)
    vein = n.add("ShaderNodeTexNoise", {"Vector": mp.outputs[0], "Scale": 1.5, "Detail": 10, "Roughness": .68, "Distortion": .6}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 3.4, "Detail": 9, "Roughness": .7}).outputs[0]
    col = n.ramp(n.math("ADD", zz, n.math("MULTIPLY", n.math("SUBTRACT", vein, .5), .35)), [(.05, dark), (.60, tuple((a_ + b_) / 2 for a_, b_ in zip(dark, pale))), (.95, pale)])
    white = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", n.math("MULTIPLY", n.math("POWER", n.math("MAXIMUM", zz, .001), 3.0), foam), n.math("MULTIPLY", n.math("SUBTRACT", n.math("ADD", n.math("MULTIPLY", vein, .6), n.math("MULTIPLY", fine, .4)), .5), 1.9)), "From Min": .30, "From Max": .56}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: white, 6: col, 7: (.72, .79, .81, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    n.link(n.math("ADD", .10, n.math("MULTIPLY", white, .6)), b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", vein, n.math("MULTIPLY", fine, .4)), "Strength": .6, "Distance": .25}).outputs[0], b.inputs["Normal"])
    b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Radius"].default_value = .10, (.2, .8, .7)
    st.mesh_obj("wavebody", v, [(i * ny + j, i * ny + j + 1, (i + 1) * ny + j + 1, (i + 1) * ny + j) for i in range(nx) for j in range(ny - 1)], m, True, e)
    # torn spray along the crest
    puff = dr.hide(dr.ball("crestspray", 1, _spray(), (0, 0, 0), None, .8, 24))
    r = random.Random(seed)
    for i in range(80):
        x = r.uniform(-width * .42, width * .42)
        s = H * r.uniform(.06, .15)
        o = dr.copy(puff, (x, 0, 0), (0, 0, r.uniform(0, 6)), (s * 1.6, s, s * .9), e)
        o.visible_shadow = False
        ph, k = r.uniform(0, 1), .90 + .16 * st.fbm(x, 1, 11, 4, seed)
        for f in range(0, ctx.frames + 6, 6):
            u = f / ctx.fps * .35 + ph
            o.location = (x + .3 * math.sin(u * 3), -.16 * H + .10 * H * math.sin(u * TAU), H * k * (.97 + .07 * math.sin(u * TAU + 1)))
            o.keyframe_insert("location", frame=f)
    drop = dr.hide(dr.ball("wavedrop", 1, _get("dropwhite", (.62, .70, .72), (.82, .88, .90), (.2, .4), 3, 0), (0, 0, 0), None, 1, 8))
    for i in range(260):
        x, ph, s = r.uniform(-width * .3, width * .3), r.random(), r.uniform(.012, .045) * (H / 9) ** .5
        o = dr.copy(drop, (0, 0, 0), (0, 0, 0), s, e)
        k = .90 + .16 * st.fbm(x, 1, 11, 4, seed)
        for f in range(0, ctx.frames + 5, 5):
            u = (f / ctx.fps * .30 + ph)
            u = u - int(u)
            o.location = (x, -.17 * H - .22 * H * u, H * k * (1 + .28 * u - .75 * u * u))
            o.scale = (s * math.sin(math.pi * min(1, u * 1.02)),) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    for f in (0, ctx.frames):
        t = f / ctx.fps
        e.location = (speed * math.sin(yaw) * t, y0 - speed * math.cos(yaw) * t, base)
        e.keyframe_insert("location", frame=f)
    return e


def _ledge(seed=2, top=0.0):
    """A mossy rock shelf high above the bay for Milo to stand on."""
    m, n, b = st.material("ledgerock")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.5, "Detail": 11, "Roughness": .68}).outputs[0]
    up = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]
    moss = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", up, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), 1.6)), "From Min": .72, "From Max": .98}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: moss, 6: n.ramp(a, [(.32, (.060, .058, .055)), (.66, (.265, .250, .225))]), 7: n.ramp(a, [(.4, (.040, .062, .016)), (.62, (.120, .150, .042))])}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .92
    n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": .8, "Distance": .15}).outputs[0], b.inputs["Normal"])

    def z(x, y):
        edge = 1.0 + .5 * st.fbm(x, 2, 1.7, 5, seed) - .10 * max(0, x - 1)
        return top + .07 * st.fbm(x, y, 1.4, 6, seed) * (1 - math.exp(-((x + 1.15) / 1.1) ** 2 - ((y + 2.4) / 1.2) ** 2)) - 9 * st.smooth((y - edge) / 1.9)
    st.terrain("ledge", 16, 260, z, m, (0, -2.5))
    g = [dr.tuft("ledgegrass%d" % i, st.surface("ledgeblade", (.060, .085, .022), (.175, .205, .070), (.75, .92), 3, .3), 50, .20 + .05 * i, .14, i) for i in range(3)]
    r = random.Random(seed)
    for i in range(60):
        x, y = r.uniform(-4.5, 5), r.uniform(-4, .8)
        if (x + 1.15) ** 2 + (y + 2.4) ** 2 > .8:
            dr.copy(g[i % 3], (x, y, z(x, y) - .02), (0, 0, r.uniform(0, 6)), r.uniform(.7, 1.3))
    return z


def _eveninglight(k=1.0):
    st.light("SUN", (-5.6, -2.4, 2.8), (0, 3, 1), 2.7 * k, (1, .74, .50), .03)
    st.light("AREA", (-3.8, -4.8, 4.8), (.8, 1.0, .8), 300, (1, .84, .64), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -3.6, 5.4), (1, 1.5, .6), 330, (.56, .72, 1), 3).visible_glossy = False


def fjord_boats(ctx):
    """Lituya Bay from a pebble beach. show=calm: a still July evening, fishing boats at anchor. show=after: years later, a clean line on the mountains where every tree below was torn away."""
    after, F, r = ctx.p.get("show", "calm") == "after", ctx.frames, random.Random(1958)
    sky._daysky(*(((.040, .160, .440), (.78, .82, .84), .90, .35) if after else ((.075, .130, .330), (1.0, .62, .40), .80, .45)))
    _fjord("fjordrock", 3.2 if after else None, 4, 900, r)
    gs._ocean(ctx, -1.5, 2.6, .07, .3, (.008, .040, .050), (.030, .095, .105), .02, size=30, res=9)
    pebble = st.surface("pebblebeach", (.070, .066, .062), (.260, .245, .225), (.7, .92), 9, .9, 40)
    gz = lambda x, y: .06 * st.fbm(x, y, 1.0, 5, 4) * (1 - math.exp(-((x + 1.1) / 1.1) ** 2 - ((y + 2.4) / 1.2) ** 2)) - 2.3 * st.smooth((y - .8 - .5 * st.fbm(x, 2, 2.4, 4, 3)) / 6)
    st.terrain("beach", 40, 320, gz, pebble, (0, -4))
    for i in range(170):
        q = r.uniform(.04, .16) * (1 + (i % 17 == 0) * 2.2)
        x, y = r.uniform(-6, 7), r.uniform(-4.6, 4.5)
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 > .8:
            st.rock("cobble", (q, q * .85, q * .55), pebble, i % 9, 3, .2).location = (x, y, gz(x, y))
    drift = gs._wood("driftwood", (.190, .165, .135), (.400, .360, .305))
    for i in range(16 if after else 4):
        x, y, L = r.uniform(-5, 6.5), r.uniform(.2, 3.8), r.uniform(1.2, 3.2)
        if after or x > 2.6 or x < -2.6:
            q = st.tube("driftlog", [(0, 0, 0), (L / 2, .05, .05), (L, 0, 0)], .13, drift, None, lambda u: 1.15 - .5 * u)
            q.location, q.rotation_euler = (x, y, gz(x, y) + .10), (0, 0, r.uniform(-.5, .5) + (3.1 if i % 2 else 0))
    if after:
        _fishboat(ctx, (2.6, 14.5, -1.42), 1.05, 1.0, "HOPE", 1, False)
        for i in range(3):
            gs._gull(ctx, (-3 + 3 * i, 10 + 2 * i, 4.2 + i), 1.0, i)
        st.light("SUN", (-5.0, -4.0, 5.0), (0, 3, 0), 3.1, (1, .90, .74), .03)
        st.light("AREA", (4.4, -4.8, 4.8), (1, .8, 1), 280, (.68, .84, 1), 3).visible_glossy = False
        fog = ((.70, .78, .86), 40, 190, .30)
    else:
        _fishboat(ctx, (1.55, 9.0, -1.42), .95, 1.12, "EDRIE", 2)
        _fishboat(ctx, (-3.3, 18.5, -1.42), -.8, 1.12, "BADGER", 1, hull=((.10, .16, .13), (.22, .33, .27)))
        _fishboat(ctx, (5.4, 25, -1.42), 1.9, 1.12, "SUNMORE", 0, hull=((.26, .20, .10), (.50, .40, .22)))
        _eveninglight()
        fog = ((.74, .60, .54), 40, 190, .34)
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.55), ctx.move, ctx.amount, F, 29, (1.5, 8, .8), 6)
    st.grade(*fog, bloom=.5, threshold=1.0, exposure=.03)


def rock_fall(ctx):
    """The head of the bay during the earthquake: a whole mountainside breaks loose and crashes into the water, throwing up a white explosion."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(40)
    sky._daysky((.075, .120, .290), (.98, .60, .42), .75, .55)
    CX, CY, W0 = 1.6, 44, -4.5

    def z(x, y):
        u = st.smooth((y - 34 - 2.0 * st.fbm(x, 1, 8, 4, 3)) / 17)
        ridge = max(0, 1 - 2 * abs(st.fbm(x, y, 17, 6, 8)))
        scar = math.exp(-((x - CX - .1 * (y - CY)) / 4.8) ** 2) * st.smooth((y - 35) / 5) * st.smooth((60 - y) / 8)
        return W0 - 1 + u * (17 + 9 * ridge + 5 * math.exp(-((x - 4) / 12) ** 2) + 1.6 * st.fbm(x, y, 3.2, 6, 5)) - 2.4 * scar
    m = _alp("cliffrock", 11)
    st.terrain("mountain", 96, 400, z, m, (0, 62))
    _forest(_pines(), r, 420, (-26, 28), (34, 50), z, lambda x, y, h: W0 + .3 < h < 6 and abs(x - CX) > 6, (.30, .5))
    gs._ocean(ctx, W0, 6.0, .35, .9, (.008, .036, .046), (.032, .100, .110), .45, size=36, res=10)
    raw = st.surface("rawrock", (.135, .105, .080), (.360, .300, .240), (.85, .97), 1.4, .9, 7)
    kinds = [dr.hide(st.rock("slab", (1, .8, .7), raw, i, 4, .4)) for i in range(5)]
    for i in range(150):                                    # rock pouring down the scar
        ph, x0, s, sp = r.random(), CX + r.gauss(0, 2.3), r.choice((.25, .35, .5, .7, 1.0, 1.7)) * r.uniform(.7, 1.2), r.uniform(.14, .20)
        o = dr.copy(kinds[i % 5], (0, 0, 0), (0, 0, 0), s)
        for f in range(0, F + 4, 4):
            u = f / fps * sp + ph
            u -= int(u)
            y = 56 - 21.5 * u ** 1.25
            x = x0 * (1 + .25 * u) - .25 * CX * u
            o.location = (x, y, max(W0 - 1.5, z(x, y) + s * .5 + .5 * abs(math.sin(u * 22 + i)) * u))
            o.rotation_euler = (u * (9 + i % 5), i + u * 3, i * 2)
            o.scale = (s * st.smooth(u / .08) * st.smooth((1 - u) / .04) + .001,) * 3
            for c in ("location", "rotation_euler", "scale"):
                o.keyframe_insert(c, frame=f)
    dust = _spray("rockdust", .62)
    dust.node_tree.nodes["Diffuse BSDF"].inputs["Color"].default_value = (.46, .38, .31, 1)
    puff, white = dr.hide(dr.ball("dustpuff", 1, dust, (0, 0, 0), None, .85, 26)), dr.hide(dr.ball("splashpuff", 1, _spray("splashwhite", .85), (0, 0, 0), None, .9, 26))
    for i in range(44):
        y = r.uniform(36, 56)
        x, s = CX + r.gauss(0, 3.0), r.uniform(1.0, 2.6)
        o = dr.copy(puff, (0, 0, 0), (r.uniform(0, 6), r.uniform(0, 6), 0), s)
        o.visible_shadow = False
        for f in range(0, F + 8, 8):
            t = f / fps
            o.location = (x + .30 * t * (1 if x > CX else -1), y - .35 * t, z(x, y) + 1.2 + .30 * t + .3 * math.sin(i + t))
            o.scale = (s * (1 + .06 * t),) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    for i in range(70):                                     # the splash at its foot
        a, k = r.uniform(-1, 1), r.random()
        s = r.uniform(.7, 1.7)
        o = dr.copy(white, (0, 0, 0), (r.uniform(0, 6), r.uniform(0, 6), 0), s)
        o.visible_shadow = False
        for f in range(0, F + 6, 6):
            t = f / fps
            g = st.smooth(t / 3.5)
            h = (1.2 + 6.8 * k * (1 - a * a * .75)) * (.55 + .45 * g)
            o.location = (CX + a * (4.2 + 3.2 * g), 33.5 - 2.0 * k - 1.5 * g, W0 + h + .5 * math.sin(t * 1.4 + i))
            o.scale = (s * (.8 + .5 * g), s * (.8 + .5 * g), s * (1.0 + .7 * k))
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    drop = dr.hide(dr.ball("bigdrop", 1, _get("dropwhite", (.62, .70, .72), (.82, .88, .90), (.2, .4), 3, 0), (0, 0, 0), None, 1, 8))
    for i in range(300):
        ph, a, h, s = r.random(), r.uniform(-1, 1), r.uniform(4, 13), r.uniform(.04, .14)
        o = dr.copy(drop, (0, 0, 0), (0, 0, 0), s)
        for f in range(0, F + 5, 5):
            u = f / fps * .34 + ph
            u -= int(u)
            o.location = (CX + a * (2.5 + 5.5 * u), 32.5 - 3 * u, W0 + .3 + h * 4 * u * (1 - u) * (1 - .5 * a * a))
            o.scale = (s * min(1, 6 * u, 6 * (1 - u)) + .0005,) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    lz = _ledge(3)
    for i in range(14):                                     # pebbles hopping on the shaking ledge
        x, y, s = r.uniform(-.2, 3.4), r.uniform(-3, .4), r.uniform(.03, .08)
        o = st.rock("hop", (s, s * .8, s * .7), raw, i, 3, .3)
        for f in range(0, F + 2, 2):
            t = f / fps
            o.location = (x, y, lz(x, y) + s * .4 + .10 * abs(math.sin(t * 6.5 + i * 1.3)))
            o.rotation_euler = (t * 2 * (i % 3 - 1), i, t)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    _eveninglight(1.05)
    st.camera((-.5, -8.0, 2.4), (.25, 1.7, 2.65), ctx.move, ctx.amount, F, 29, (1.6, 30, 2), 6)
    st.grade((.72, .58, .52), 44, 190, .30, .5, 1.0, .05)


def _empire(loc, H, yaw=0.0):
    """The Empire State Building, H tall to the tip of its antenna."""
    e = st.empty("empire", loc)
    e.scale, e.rotation_euler = (H,) * 3, (0, 0, yaw)
    stone, win, metal = st.surface("limestone", (.34, .31, .26), (.56, .52, .45), (.7, .9), 2, .2, 9), _get("towerwin", (.030, .036, .045), (.075, .088, .105), (.2, .4)), _get("mastmetal", (.36, .37, .39), (.62, .63, .66), (.2, .35), 4, .1, metallic=.8)
    for w, d, z0, z1 in ((.300, .150, 0, .055), (.235, .135, .055, .150), (.200, .125, .150, .215), (.165, .112, .215, .655), (.135, .098, .655, .720), (.105, .082, .720, .860), (.070, .060, .860, .878)):
        st.box("block", (w, d, z1 - z0), (0, 0, (z0 + z1) / 2), stone, .003, parent=e)
        n = max(3, int(w / .017))
        for i in range(n):
            x = -w / 2 + w * (i + .5) / n
            for s in (-1, 1):
                st.box("strip", (w / n * .42, .002, (z1 - z0) * .94), (x, s * (d / 2 + .0006), (z0 + z1) / 2), win, 0, parent=e)
        n = max(2, int(d / .017))
        for i in range(n):
            y = -d / 2 + d * (i + .5) / n
            for s in (-1, 1):
                st.box("strip", (.002, d / n * .42, (z1 - z0) * .94), (s * (w / 2 + .0006), y, (z0 + z1) / 2), win, 0, parent=e)
    st.lathe("mast", [(.024, .86), (.022, .915), (.018, .930), (.012, .938), (.005, .943), (.003, .97), (.0012, 1.0), (0, 1.0)], metal, 24, e)
    for i in range(4):
        st.box("fin", (.004, .058, .045), (0, 0, .885), metal, .001, (0, 0, i * math.pi / 4), e)
    return e


def wave_climb(ctx):
    """How high it reached: white water climbs a forested mountainside to a gold line at 1,720 feet, with the Empire State Building standing in the bay for size."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1720)
    sky._daysky((.050, .150, .400), (.90, .76, .62), .88, .40)
    W0, L = -4.0, 13.0                                      # sea level, and the height of the line above it

    def z(x, y):
        u = st.smooth((y - 32 - 1.6 * st.fbm(x, 1, 9, 4, 6)) / 19)
        ridge = max(0, 1 - 2 * abs(st.fbm(x, y, 19, 6, 12)))
        return W0 - 1 + u * (17.5 + 6 * ridge + 5.5 * math.exp(-((x - 5) / 11) ** 2) + 1.2 * st.fbm(x, y, 3.4, 6, 5))
    st.terrain("spur", 96, 400, z, _alp("spurrock", 17), (0, 62))
    _forest(_pines(), r, 1100, (-22, 26), (33, 56), z, lambda x, y, h: W0 + .3 < h < W0 + L + 2.5, (.26, .42))
    gs._ocean(ctx, W0, 5.0, .28, .8, (.008, .040, .050), (.032, .105, .115), .25, size=36, res=10)
    # the sheet of water: the same slope lifted over the treetops, drawn only below the rising edge
    m, n, b = st.material("climbwater")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    zz = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    mp = n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, .35, .35)})
    lv = n.add("ShaderNodeValue")
    for f in range(0, F + 4, 4):
        t = f / fps
        lv.outputs[0].default_value = W0 + .8 + (L - .4) * st.smooth(t / 3.0)
        lv.outputs[0].keyframe_insert("default_value", frame=f)
        mp.inputs["Location"].default_value = (0, 0, -.5 * t)
        mp.inputs["Location"].keyframe_insert("default_value", frame=f)
    a = n.add("ShaderNodeTexNoise", {"Vector": mp.outputs[0], "Scale": .75, "Detail": 11, "Roughness": .68, "Distortion": .5}).outputs[0]
    e_ = n.math("SUBTRACT", n.math("ADD", lv.outputs[0], n.math("MULTIPLY", n.math("SUBTRACT", a, .5), 3.0)), zz)
    n.link(n.add("ShaderNodeMapRange", {"Value": e_, "From Min": .0, "From Max": .35}).outputs[0], b.inputs["Alpha"])
    white = n.math("MAXIMUM", n.add("ShaderNodeMapRange", {"Value": e_, "From Min": 3.4, "From Max": .4}).outputs[0], n.add("ShaderNodeMapRange", {"Value": a, "From Min": .50, "From Max": .62}).outputs[0])
    n.link(n.add("ShaderNodeMix", {0: white, 6: (.035, .135, .145, 1), 7: (.74, .80, .82, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .45
    n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": .8, "Distance": .5}).outputs[0], b.inputs["Normal"])
    st.terrain("sheet", 60, 300, lambda x, y: z(x, y) + 1.7 * st.smooth((z(x, y) - W0) / 1.5) + .4 * st.fbm(x, y, 2, 5, 4), m, (0, 47))
    # the line, and its label
    gold = st.glow("goldline", (1, .60, .14), 3.2)
    pts = []
    for i in range(61):
        x = -15 + i * .55
        y = 30
        while z(x, y) < W0 + L and y < 66:
            y += .15
        pts.append((x, y - 2.2, W0 + L + .3))
    pts = [pts[0]] + [tuple((a_[k] + b_[k] + c_[k]) / 3 for k in range(3)) for a_, b_, c_ in zip(pts, pts[1:], pts[2:])] + [pts[-1]]
    st.tube("heightline", pts, .085, gold)
    wow._text("1,720 FT", 1.75, gold, (6.4, 33.0, W0 + L + 1.7), extrude=.05)
    _empire((-3.4, 29.5, W0 - .1), L * 1454 / 1720, .55)
    _ledge(5)
    st.light("SUN", (-5.0, -4.0, 4.4), (0, 3, 0), 3.1, (1, .84, .64), .03)
    st.light("AREA", (4.4, -4.8, 4.8), (1, .8, 1), 280, (.68, .82, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.4), (.25, 1.7, 2.75), ctx.move, ctx.amount, F, 29, (1, 30, 3), 6)
    st.grade((.76, .74, .74), 44, 200, .28, .5, 1.0, .02)


def wave_ride(ctx):
    """The wave meets the boats: seen from a deck, a father and son's little boat in front of a dark wall of water."""
    surf, F, fps, r = ctx.p.get("show", "wall") == "surf", ctx.frames, ctx.fps, random.Random(75)
    sky._daysky((.070, .115, .270), (.96, .62, .46), .72, .60)
    if surf:
        def z(x, y):
            return -5.2 + .5 * st.fbm(x, y, 4, 5, 3) + 1.1 * math.exp(-((y - 15) / 5) ** 2)
        soil = st.surface("spitground", (.060, .055, .040), (.190, .170, .125), (.85, .97), 1.2, .8, 12)
        st.terrain("spit", 70, 200, z, soil, (0, 22))
        _forest(_pines(), r, 240, (-13, 15), (7.5, 17.5), z, lambda x, y, h: True, (.62, .92))
        _wall_of_water(ctx, 24.5, 9.2, 60, -5.2, .32, .10, .55, 6)
        b = _fishboat(ctx, (1.5, 21.4, 4.2), math.pi + .55, 1.45, "BADGER", 1, True, False, ((.10, .16, .13), (.22, .33, .27)))
        for f in range(0, F + 4, 4):
            t = f / fps
            b.location = (1.5 + .10 * t, 21.9 - .32 * t, 4.35 + .16 * math.sin(t * 1.3))
            b.rotation_euler = (.20 + .05 * math.sin(t * 1.1), .10 * math.sin(t * .9), math.pi + .55 + .06 * math.sin(t * .6))
            b.keyframe_insert("location", frame=f)
            b.keyframe_insert("rotation_euler", frame=f)
        w = dr.hide(dr.ball("bowwash", 1, _spray("bowspray", .8), (0, 0, 0), None, .7, 24))
        for i in range(12):
            o = dr.copy(w, (0, 0, 0), (0, 0, i), r.uniform(.45, .9))
            o.visible_shadow = False
            a = TAU * i / 12
            for f in range(0, F + 6, 6):
                t = f / fps
                o.location = (1.5 + .10 * t + 2.3 * math.cos(a) + .15 * math.sin(t * 2 + i), 21.7 - .32 * t + 2.6 * math.sin(a), 3.55 + .15 * math.sin(t * 2.2 + i))
                o.keyframe_insert("location", frame=f)
        _ledge(7)
        focus, fog = (1.5, 18, 4), ((.64, .54, .52), 44, 170, .30)
        tgt = (.25, 1.7, 2.75)
    else:
        gs._ocean(ctx, -1.6, 5.0, .30, .9, (.006, .028, .036), (.026, .085, .095), .30, size=30, res=10)
        gs._rescuer(ctx)
        _wall_of_water(ctx, 32, 14.5, 90, -1.7, .75, -.06, .50, 3)
        b = _fishboat(ctx, (1.75, 9.2, -1.45), math.pi - .75, 1.25, "EDRIE", 2, True, False)
        for f in range(0, F + 4, 4):
            t = f / fps
            b.location = (1.75, 9.2, -1.45 + .10 * math.sin(t * 1.5) + .06 * t)
            b.rotation_euler = (-.05 - .012 * t + .05 * math.sin(t * 1.2), .06 * math.sin(t * .95), math.pi - .75 + .03 * math.sin(t * .5))
            b.keyframe_insert("location", frame=f)
            b.keyframe_insert("rotation_euler", frame=f)
        focus, fog = (1.7, 8, 1), ((.56, .52, .54), 26, 120, .34)
        tgt = (.25, 1.7, 2.6)
    _eveninglight(1.0)
    st.camera((-.5, -8.0, 2.3), tgt, ctx.move, ctx.amount, F, 29, focus, 6)
    st.grade(*fog, bloom=.5, threshold=1.0, exposure=.06)


def wave_surf(ctx):
    """A fishing boat rides backward on the crest of the giant wave, high above the treetops, like a surfboard."""
    ctx.p["show"] = "surf"
    wave_ride(ctx)


ALL = (fjord_boats, rock_fall, wave_climb, wave_ride, wave_surf)
DUSK = ((1, .80, .58), (.56, .70, 1), .95)
DAY = ((1, .88, .68), (.68, .82, 1), .95)
SETS = {
    "fjord_boats": dict(hero=(1.5, 8.5, .8), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.5, 6, 1.2), outfit="none", act="point", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.55), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DUSK),
    "rock_fall": dict(hero=(1.6, 20, 2.5), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.6, 12, 2.6), outfit="none", act="brace", cam=((-.5, -8.0, 2.4), (.25, 1.7, 2.65), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DUSK),
    "wave_climb": dict(hero=(1.0, 20, 3.0), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.0, 12, 3.0), outfit="none", act="amazed", cam=((-.5, -8.0, 2.4), (.25, 1.7, 2.75), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY),
    "wave_ride": dict(hero=(1.7, 9, 2.0), at=(-1.15, -2.4, 0), scale=.80, yaw=28, look=(1.7, 9, 2.4), outfit="none", act="brace", cam=((-.5, -8.0, 2.3), (.25, 1.7, 2.6), 29), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=DUSK),
    "wave_surf": dict(hero=(1.7, 9, 3.0), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.7, 9, 3.6), outfit="none", act="amazed", cam=((-.5, -8.0, 2.3), (.25, 1.7, 2.75), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DUSK),
}
