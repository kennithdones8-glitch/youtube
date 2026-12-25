"""The Mary Celeste, 1872: the harbour, the empty ship, her deck, cabin and hold, the monster people imagined, and the little boat."""
import math
import random

import bpy
from mathutils import Vector, noise

import dressing as dr
import scenes_boston as boston
import scenes_sky as sky
import scenes_stones as stones
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau


def _ocean(ctx, z=-1.5, wind=9.0, height=.9, chop=1.0, dark=(.003, .016, .024), pale=(.018, .070, .085), foam=.35, size=34, res=11, seed=3, turn=.4, near=-1.5):
    """Real rolling waves from Blender's wave simulator, with foam on the crests."""
    F, fps = ctx.frames, ctx.fps
    me = bpy.data.meshes.new("ocean")
    o = bpy.data.objects.new("ocean", me)
    bpy.context.scene.collection.objects.link(o)
    q = o.modifiers.new("ocean", "OCEAN")
    q.show_viewport = False                                # only worked out for the finished picture: building the set stays quick
    q.geometry_mode, q.repeat_x, q.repeat_y = "GENERATE", 5, 5
    q.resolution = q.viewport_resolution = res
    q.spatial_size, q.size, q.random_seed = size, 1.0, seed
    q.wind_velocity, q.wave_scale, q.choppiness, q.wave_scale_min, q.wave_alignment, q.wave_direction = wind, height, chop, .02, .25, turn
    q.depth = 200
    q.use_normals = False
    q.use_foam, q.foam_coverage, q.foam_layer_name = True, foam, "foam"
    for f, t in ((0, 2.0), (F, 2.0 + 1.05 * F / fps)):
        q.time = t
        q.keyframe_insert("time", frame=f)
    st_curves(o)
    m, n, b = st.material("seawater")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, 2.0, 1)}).outputs[0], "W": 0.0, "Scale": 2.6, "Detail": 7, "Roughness": .6}, noise_dimensions="4D")
    for f in (0, F):
        a.inputs["W"].default_value = .7 * f / fps
        a.inputs["W"].keyframe_insert("default_value", frame=f)
    z_ = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    col = n.ramp(n.add("ShaderNodeMapRange", {"Value": z_, "From Min": -.55 * height, "From Max": .75 * height}).outputs[0], [(.15, dark), (.95, pale)])
    lace = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 5.5, "Detail": 9, "Roughness": .72}).outputs[0]
    fm = n.add("ShaderNodeAttribute", attribute_name="foam").outputs["Fac"]
    white = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", n.math("MULTIPLY", fm, .95), n.math("MULTIPLY", n.math("SUBTRACT", lace, .5), 1.5)), "From Min": .42, "From Max": .85}).outputs[0]
    white = n.math("MULTIPLY", white, n.add("ShaderNodeMapRange", {"Value": fm, "From Min": .02, "From Max": .30}).outputs[0])
    n.link(n.add("ShaderNodeMix", {0: white, 6: col, 7: (.72, .78, .80, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    n.link(n.math("ADD", .06, n.math("MULTIPLY", white, .6)), b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": a.outputs[0], "Strength": .55, "Distance": .12}).outputs[0], b.inputs["Normal"])
    me.materials.append(m)
    o.location = (-2 * size, size / 2 + near, z)            # copies are laid out from here to the right and away
    return o


def st_curves(o):
    """Time runs evenly, without easing in and out."""
    a = o.animation_data.action
    for c in getattr(a, "fcurves", []):
        for k in c.keyframe_points:
            k.interpolation = "LINEAR"


def _wood(name="shipwood", dark=(.050, .028, .015), light=(.165, .098, .055)):
    return sun._panel(name, dark, light)


def _planks(name, dark, light, w=.24):
    """Deck boards running away from us, with dark caulked seams."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    s = n.add("ShaderNodeSeparateXYZ", {0: co})
    u = n.math("DIVIDE", s.outputs[0], w)
    i = n.math("FLOOR", u)
    fr = n.math("SUBTRACT", u, i)
    rnd = n.add("ShaderNodeTexWhiteNoise", {"W": i}, noise_dimensions="1D").outputs[0]
    y2 = n.math("ADD", n.math("DIVIDE", s.outputs[1], 3.1), n.math("MULTIPLY", rnd, 7))
    fy = n.math("SUBTRACT", y2, n.math("FLOOR", y2))
    seam = n.math("MINIMUM", n.math("MINIMUM", fr, n.math("SUBTRACT", 1, fr)), n.math("MULTIPLY", n.math("MINIMUM", fy, n.math("SUBTRACT", 1, fy)), 9))
    gap = n.add("ShaderNodeMapRange", {"Value": seam, "From Min": .012, "From Max": .045}).outputs[0]
    g = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeCombineXYZ", {0: n.math("MULTIPLY", s.outputs[0], 26), 1: n.math("ADD", n.math("MULTIPLY", s.outputs[1], 1.5), n.math("MULTIPLY", rnd, 40)), 2: 0}).outputs[0], "Scale": 1, "Detail": 8, "Roughness": .62}).outputs[0]
    stain = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .9, "Detail": 7}).outputs[0]
    v = n.math("ADD", n.math("ADD", n.math("MULTIPLY", g, .55), n.math("MULTIPLY", rnd, .22)), n.math("MULTIPLY", stain, .30))
    col = n.ramp(v, [(.32, dark), (.75, light)])
    n.link(n.add("ShaderNodeMix", {0: gap, 6: (.010, .008, .006, 1), 7: col}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": stain, "From Min": .38, "From Max": .62, "To Min": .22, "To Max": .72}).outputs[0], b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", gap, n.math("MULTIPLY", g, .22)), "Strength": .6, "Distance": .02}).outputs[0], b.inputs["Normal"])
    return m


def _canvas(name="canvas", dark=(.30, .265, .205), light=(.60, .55, .455)):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.6, "Detail": 10, "Roughness": .66}).outputs[0]
    col = n.ramp(a, [(.32, dark), (.66, light)])
    d, t = n.add("ShaderNodeBsdfDiffuse", {"Color": col}), n.add("ShaderNodeBsdfTranslucent", {"Color": col})
    n.link(n.add("ShaderNodeMixShader", {0: .38, 1: d.outputs[0], 2: t.outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def _sail(corners, belly, mat, parent, torn=0.0, seed=0, n=22, ctx=None):
    """Canvas between four corners (bottom-left, bottom-right, top-right, top-left), filled by the wind; torn leaves holes and rags."""
    a, b, c, d = (Vector(p) for p in corners)
    nrm = Vector(belly)
    v, f = [], []
    for j in range(n + 1):
        for i in range(n + 1):
            u, w = i / n, j / n
            p = a.lerp(b, u).lerp(d.lerp(c, u), w)
            sag = math.sin(math.pi * u) ** .8 * math.sin(math.pi * min(1, w * .9 + .06)) ** .8
            wr = .05 * noise.noise(Vector((u * 5 + seed, w * 2.2, seed * 1.7)))
            v.append(p + nrm * (sag + wr))
    for j in range(n):
        for i in range(n):
            u, w = (i + .5) / n, (j + .5) / n
            h = noise.noise(Vector((u * 3.2 + seed * 3, w * 2.4, seed * 5.1))) + .45 * noise.noise(Vector((u * 11, w * 4 + seed, 2))) + .22 * noise.noise(Vector((u * 34, w * 9 + seed, 4)))
            if torn and h > .48 - torn * (1.15 - w):
                continue
            k = j * (n + 1) + i
            f.append((k, k + 1, k + n + 2, k + n + 1))
    o = st.mesh_obj("sail", v, f, mat, True, parent)
    if ctx:                                                # flaps and breathes
        o.shape_key_add(name="Basis")
        K = max(4, round(ctx.frames / 9))
        for s in range(K + 1):
            kb = o.shape_key_add(name="k%d" % s)
            for i, p in enumerate(v):
                u, w = (i % (n + 1)) / n, (i // (n + 1)) / n
                q = (1 - w) ** .7 * (.35 + torn * 1.6) * noise.noise(Vector((u * 2.6 - s * .55, w * 2.0, s * .45 + seed)))
                kb.data[i].co = p + nrm.normalized() * q * .55
            for g, val in ((s - 1, 0), (s, 1), (s + 1, 0)):
                if 0 <= g <= K:
                    kb.value = val
                    kb.keyframe_insert("value", frame=g * ctx.frames / K)
    return o


def _brig(ctx, loc, yaw=0.0, k=1.0, sails="torn", boat=False, lit=False, name=True, tilt=.05):
    """The brigantine: square sails on the foremast, a big fore-and-aft sail on the main. Bow toward +X. sails: torn | full | furled."""
    s = st.empty("brig", loc)
    s.scale, s.rotation_euler = (k, k, k), (0, 0, yaw)
    dr.swing(s, ctx, tilt, .85, 0, 0, 3)
    dr.swing(s, ctx, tilt * .55, .65, 1, 1, 3)
    hullm, white, brown, spar, rope = st.surface("brighull", (.010, .011, .012), (.036, .037, .038), (.35, .6), 1.5, .35, 14), st.surface("brigwhite", (.36, .35, .32), (.60, .585, .54), (.5, .7), 2, .3, 14), _wood("brigbrown"), _wood("spar", (.075, .040, .018), (.215, .125, .062)), st.surface("rigging", (.030, .022, .014), (.085, .064, .042), (.8, .95), 9, .4)
    copper, deckm = st.surface("copper", (.070, .036, .022), (.190, .098, .062), (.45, .65), 2, .3, 12, metallic=.4), _planks("brigdeck", (.13, .095, .062), (.33, .255, .175), .16)
    L, K, rows, W = 9.2, 72, 12, 1.12

    def hull(u, h):
        w = W * min(1, math.sin(math.pi * min(1, (1.012 - u) / .40) / 2) ** .72) * (1 - .24 * max(0, .22 - u) / .22)
        full = min(1, (1.0 - u) / .20)
        side = (.30 + .70 * h ** (.42 + .5 * (1 - full)))
        sheer = .50 * max(0, u - .45) ** 2 / .30 + .22 * max(0, .35 - u) ** 2 / .12
        return -L / 2 + L * u + .75 * h ** 1.5 * max(0, (u - .82) / .18) ** 2 - .35 * h * max(0, .06 - u) / .06, w * side, -.95 + 2.15 * h + sheer * h
    v, f, fm = [], [], []
    for sd in (-1, 1):
        for j in range(rows + 1):
            v += [(x, sd * y, z) for x, y, z in (hull(i / K, j / rows) for i in range(K + 1))]
    for q in range(2):
        o = q * (rows + 1) * (K + 1)
        for j in range(rows):
            for i in range(K):
                a = o + j * (K + 1) + i
                f.append((a, a + 1, a + K + 2, a + K + 1))
                fm.append(1 if j < 5 else 2 if j == 10 else 0)
    for j in range(rows):                                  # the flat stern
        a, b = j * (K + 1), (rows + 1) * (K + 1) + j * (K + 1)
        f.append((a, a + K + 1, b + K + 1, b))
        fm.append(1 if j < 5 else 0)
    h = st.mesh_obj("hull", v, f, hullm, True, s)
    h.data.materials.append(copper)
    h.data.materials.append(white)
    h.data.polygons.foreach_set("material_index", fm)
    D = .80                                                # deck level, inside the bulwarks
    rail = [hull(i / 40, 1) for i in range(41)]
    deck = [hull(i / 40, D) for i in range(41)]
    st.mesh_obj("deck", [(x, -y, z) for x, y, z in deck] + [(x, y, z) for x, y, z in deck], [(i, i + 1, 42 + i, 41 + i) for i in range(40)], deckm, False, s)
    for sd in (-1, 1):
        st.tube("rail", [(x, sd * y, z + .02) for x, y, z in rail], .040, brown, s)
        for i in range(2, 40, 2):
            x, y, z = hull(i / 40, .9)
            st.box("post", (.05, .05, .40), (x, sd * (y - .03), z - .02), white, .005, parent=s)
    if name:
        e = st.empty("stern", (hull(0, .78)[0] - .115, 0, hull(0, .80)[2] - .05), s)
        wow._text("MARY CELESTE", .165, st.surface("goldpaint", (.42, .28, .07), (.72, .52, .17), (.3, .45), 5, .1), (0, 0, 0), (math.pi / 2, 0, -math.pi / 2), e, extrude=.004)
    dz = lambda x: hull(min(1, max(0, (x + L / 2) / L)), D)[2]
    st.box("house", (1.75, 1.15, .55), (-2.55, 0, dz(-2.55) + .27), white, .03, parent=s)
    st.box("roof", (1.90, 1.30, .07), (-2.55, 0, dz(-2.55) + .57), brown, .02, parent=s)
    st.box("galley", (.95, 1.0, .60), (2.0, 0, dz(2.0) + .30), white, .03, parent=s)
    st.box("roof", (1.08, 1.12, .06), (2.0, 0, dz(2.0) + .62), brown, .02, parent=s)
    glass = st.glow("brigwindow", (1, .66, .28), 5) if lit else st.surface("darkwindow", (.006, .008, .010), (.018, .022, .026), (.08, .15))
    for x0, w0 in ((-2.55, .58), (2.0, .505)):
        for dx in (-.55, 0, .55) if x0 < 0 else (0,):
            for sd in (-1, 1):
                st.box("pane", (.24, .02, .20), (x0 + dx, sd * w0, dz(x0) + .34), glass, .01, parent=s)
    st.box("hatch", (.95, .85, .16), (-.25, 0, dz(-.25) + .08), brown, .02, parent=s)
    wh = st.empty("wheel", (-3.75, 0, dz(-3.75) + .52), s)
    st.lathe("rim", [(.24, -.025), (.28, -.025), (.28, .025), (.24, .025), (.24, -.025)], brown, 30, wh).rotation_euler = (0, math.pi / 2, 0)
    for i in range(8):
        a = TAU * i / 8
        st.tube("spoke", [(0, 0, 0), (0, .18 * math.cos(a), .18 * math.sin(a)), (0, .36 * math.cos(a), .36 * math.sin(a))], .013, brown, wh)
    dr.swing(wh, ctx, .7, .55, 2, 0)                       # nobody is steering
    if boat:
        _boat(s, (-.25, 0, dz(-.25) + .42), .62)
    # masts and spars
    fx, mx, ft, mt = 1.35, -1.25, 7.1, 7.6
    for x, t in ((fx, ft), (mx, mt)):
        st.tube("mast", [(x, 0, .2), (x, 0, t * .55), (x, 0, t)], .095, spar, s, lambda u: 1.15 - .65 * u)
        st.lathe("top", [(0, 0), (.24, 0), (.24, .05), (0, .05)], brown, 20, s).location = (x, 0, t * .55)
    st.tube("bowsprit", [(3.7, 0, 1.55), (5.2, 0, 2.05), (6.3, 0, 2.40)], .075, spar, s, lambda u: 1.1 - .6 * u)
    canvas = _canvas()
    yards = ((2.55, 1.55), (4.35, 1.35), (5.65, 1.05), (6.55, .72))
    swing = .28
    ca, sa = math.cos(swing), math.sin(swing)
    P = lambda y, z, fwd=0: (fx + .12 + fwd - y * sa, y * ca, z)
    for z, w in yards:
        st.tube("yard", [P(-w, z), P(0, z), P(w, z)], .045, spar, s, lambda u: 1.0 - .55 * abs(2 * u - 1))
        for sd in (-1, 1):
            st.tube("lift", [P(sd * w, z), (fx, 0, z + .5 * min(1, ft - z)), (fx, 0, z + min(1.0, ft - z))], .008, rope, s)
    for i, ((z0, w0), (z1, w1)) in enumerate(zip(yards, yards[1:])):
        torn = {"torn": (.30, .16, 9)[i], "full": 0, "furled": 9}[sails]
        if torn < 5:
            _sail([P(-w0 * .93, z0 + .10), P(w0 * .93, z0 + .10), P(w1 * .93, z1 - .05), P(-w1 * .93, z1 - .05)], (.42, .10, 0), canvas, s, torn, i + 1, ctx=ctx if torn else None)
        else:
            st.tube("furled", [P(-w1 * .9, z1 + .07, .05), P(0, z1 + .10, .06), P(w1 * .9, z1 + .07, .05)], .085, canvas, s, lambda u: 1.0 - .4 * abs(2 * u - 1))
    if sails != "furled":
        _sail([P(-1.42, 1.75), P(1.42, 1.75), P(1.45, 2.5), P(-1.45, 2.5)] if sails == "full" else [P(-.9, 1.6), P(.5, 1.9), P(1.45, 2.5), P(-1.45, 2.5)], (.25, .06, 0), canvas, s, .42 if sails == "torn" else 0, 8, ctx=ctx if sails == "torn" else None)
    boom = [(mx - .1, 0, 1.75), (mx - 1.7, -.22, 1.80), (mx - 3.3, -.45, 1.88)]
    gaff = [(mx - .1, 0, 5.0), (mx - 1.1, -.22, 5.45), (mx - 2.1, -.42, 5.9)]
    st.tube("boom", boom, .055, spar, s)
    st.tube("gaff", gaff, .045, spar, s)
    if sails == "furled":
        st.tube("furled", [tuple(Vector(p) + Vector((0, 0, .12))) for p in boom], .12, canvas, s)
    else:
        _sail([boom[2], boom[0], gaff[0], gaff[2]], (0, -.42, 0), canvas, s, .20 if sails == "torn" else 0, 12, ctx=ctx if sails == "torn" else None)
    for i, (x, z0, z1) in enumerate(((6.2, 2.38, 6.2), (5.3, 2.10, 5.0), (4.5, 1.85, 3.9))):   # stays and jibs
        st.tube("stay", [(x, 0, z0), ((x + fx) / 2, 0, (z0 + z1) / 2 - .04), (fx, 0, z1)], .012, rope, s)
        if sails == "full" or (sails == "torn" and i == 1):
            a, b = Vector((x - .15, 0, z0 + .15)), Vector((fx + .25, 0, z1 - .35))
            _sail([(fx + .55, -.25, z0 + .25 - .1 * i), tuple(a), tuple(b), tuple(b)], (0, -.25, 0), canvas, s, .25 if sails == "torn" else 0, 20 + i, 16, ctx if sails == "torn" else None)
    st.tube("stay", [(fx, 0, ft - .2), (0, 0, (ft + mt * .55) / 2), (mx, 0, mt * .55)], .012, rope, s)
    st.tube("stay", [(mx, 0, mt - .2), (.2, 0, 5.4), (fx, 0, ft * .55)], .012, rope, s)
    for x, t in ((fx, ft), (mx, mt)):                      # shrouds with rope ladders
        for sd in (-1, 1):
            feet = []
            for i in range(4):
                px = x - .55 + .32 * i - .1
                q = hull((px + L / 2) / L, 1)
                feet.append(Vector((px, sd * q[1], q[2])))
                st.tube("shroud", [tuple(feet[-1]), tuple(feet[-1].lerp(Vector((x, 0, t * .57)), .5)), (x, 0, t * .57)], .013, rope, s)
            for j in range(1, 11):
                u = j / 11.5
                st.tube("ratline", [tuple(p.lerp(Vector((x, 0, t * .57)), u)) for p in feet], .007, rope, s)
            st.tube("topstay", [(x - .3, sd * .24, t * .56), (x - .1, sd * .1, t * .75), (x, 0, t * .93)], .010, rope, s)
    if sails == "torn":                                    # loose ropes over the side
        r = random.Random(4)
        for i in range(9):
            x, sd = r.uniform(-3.4, 3.2), r.choice((-1, 1))
            q = hull((x + L / 2) / L, 1)
            e = st.empty("loose", (x, sd * q[1], q[2]), s)
            st.tube("rope", [(0, 0, 0), (.05, sd * .06, -.6), (r.uniform(-.2, .2), sd * .04, -1.5)], .014, rope, e)
            dr.swing(e, ctx, .12, 1.3, i, 1)
    return s


def _boat(parent, loc, k=1.0, yaw=0.0):
    """A small open ship's boat, about four metres long, pointed at +X."""
    e = st.empty("boat", loc, parent)
    e.scale, e.rotation_euler = (k, k, k), (0, 0, yaw)
    paint, wood = st.surface("boatwhite", (.38, .37, .34), (.62, .60, .55), (.45, .65), 2, .3, 14), _wood("boatwood", (.10, .058, .030), (.27, .170, .098))
    n, rows, L = 40, 8, 3.8

    def q(u, h):
        w = .72 * math.sin(math.pi * min(1, (1.02 - u) / .55) / 2) ** .8 * (1 - .25 * max(0, .2 - u) / .2)
        return -L / 2 + L * u + .15 * h * max(0, u - .85) / .15, w * (.22 + .78 * h ** .5), -.30 + .72 * h + .30 * h * (abs(u - .45) / .55) ** 2
    for inner, mat in ((0, paint), (.03, wood)):
        v, f = [], []
        for sd in (-1, 1):
            for j in range(rows + 1):
                v += [(x * (1 - inner * .6), sd * max(0, y - inner), z + inner) for x, y, z in (q(i / n, j / rows) for i in range(n + 1))]
        for a in range(2):
            o = a * (rows + 1) * (n + 1)
            f += [(o + j * (n + 1) + i, o + j * (n + 1) + i + 1, o + (j + 1) * (n + 1) + i + 1, o + (j + 1) * (n + 1) + i) for j in range(rows) for i in range(n)]
        f += [(i, i + 1, (rows + 1) * (n + 1) + i + 1, (rows + 1) * (n + 1) + i) for i in range(n)]
        f += [(j * (n + 1), (j + 1) * (n + 1), (rows + 1 + j + 1) * (n + 1), (rows + 1 + j) * (n + 1)) for j in range(rows)]
        st.mesh_obj("boathull", v, f, mat, True, e)
    for sd in (-1, 1):
        st.tube("gunwale", [(x, sd * y, z) for x, y, z in (q(i / 20, 1) for i in range(21))], .034, wood, e)
    for u in (.18, .40, .62, .80):
        x, y, z = q(u, .72)
        st.box("thwart", (.20, 2 * y - .04, .035), (x, 0, z), wood, .008, parent=e)
    return e


def _rescuer(ctx, z=0.0, rail=True):
    """The deck of the ship that found her: boards, a low rail and rope, where Milo stands."""
    st.box("ourdeck", (14, 7.0, .3), (0, -3.6, z - .15), _planks("ourdeck", (.105, .068, .040), (.30, .205, .130)), 0)
    wood, iron, rope = _wood("ourrail", (.050, .027, .014), (.150, .086, .046)), st.surface("pin", (.030, .030, .032), (.09, .09, .09), (.4, .6), 4, .2, metallic=.6), st.surface("coil", (.22, .165, .095), (.42, .33, .21), (.8, .95), 14, .6)
    st.box("waterway", (14, .22, .14), (0, -.16, z + .05), wood, .02)
    if rail:
        for x in range(-6, 8):
            if abs(x - 1.0) < 3.0:
                continue
            st.box("stanchion", (.12, .12, .62), (x, -.16, z + .40), wood, .02)
        for x0, x1 in ((-7, -1.6), (3.9, 8)):
            st.box("cap", (x1 - x0, .22, .08), ((x0 + x1) / 2, -.16, z + .74), wood, .02)
    q = [(1.9 + (.42 - .012 * i) * math.cos(i * .42), -1.25 + (.42 - .012 * i) * math.sin(i * .42), z + .05 + .040 * (i % 15) / 15 + .05 * (i // 15)) for i in range(34)]
    st.tube("coil", q, .038, rope)
    st.lathe("bollard", [(0, 0), (.15, 0), (.15, .34), (.20, .38), (.20, .46), (0, .50)], iron, 26).location = (2.9, -.55, z)


def ghost_ship(ctx):
    """The Mary Celeste adrift, seen from the deck of the ship that found her. time=fog: grey morning, torn sails. dawn: low gold light, sailing on by herself."""
    fog, F, fps, r = ctx.p.get("time", "fog") == "fog", ctx.frames, ctx.fps, random.Random(1872)
    if fog:
        sky._daysky((.26, .31, .35), (.62, .65, .66), .80, .85)
        _ocean(ctx, -1.6, 8.5, .75, 1.0, (.012, .030, .036), (.055, .100, .110), .25)
    else:
        sky._daysky((.070, .130, .300), (1, .56, .28), .85, .75)
        _ocean(ctx, -1.6, 7.5, .60, .9, (.006, .020, .032), (.050, .070, .080), .15)
    _rescuer(ctx)
    s = _brig(ctx, (2.05, 13.6, -1.45), -.55 if fog else .42, 1.12, "torn", False, False)
    for f in range(0, F + 6, 6):
        t = f / fps
        s.location = (2.05 + (.10 if fog else .16) * t, 13.6 + (0 if fog else .10 * t), -1.45 + .16 * math.sin(t * .8))
        s.keyframe_insert("location", frame=f)
    if fog:
        J = [(r.uniform(-14, 15), r.uniform(9, 40), r.uniform(-.8, 2.2), r.uniform(2.5, 5)) for _ in range(38)]
        stones._dirt(ctx, 38, lambda i, t: (J[i][0] + .22 * t, J[i][1], J[i][2], J[i][3], .30), 1.0, ((.50, .54, .56), (.66, .69, .70)), 3)
        st.light("SUN", (-5, 4, 5), (0, 3, 0), 1.5, (.86, .93, 1), .25)
    else:
        st.light("SUN", (6.5, 12, 2.6), (0, 3, 0), 3.6, (1, .62, .32), .02)
        for i in range(5):
            _gull(ctx, (-1.5 + 1.5 * i, 12 + 2 * i, 5.5 + .8 * (i % 3)), .5, i)
    st.light("AREA", (-3.8, -5.0, 4.8), (.6, .6, .9), 300, (1, .86, .68), 2.8).visible_glossy = False
    st.light("AREA", (4.6, -3.0, 4.4), (.8, 0, .8), 160, (.62, .80, 1), 2.4).visible_glossy = False
    st.camera((-.5, -8.2, 2.1), (.20, 2, 2.95), ctx.move, ctx.amount, F, 30, (2.0, 12, 2.5), 7)
    st.grade((.60, .65, .67) if fog else (1, .62, .36), 14 if fog else 26, 70 if fog else 130, .55 if fog else .30, .5, 1.0, .10)


def _gull(ctx, loc, k, seed):
    white, tip = st.surface("gull", (.50, .50, .50), (.78, .78, .77), (.7, .9), 6, .1), st.surface("gtip", (.03, .03, .035), (.07, .07, .075))
    g = st.empty("gull", loc)
    g.scale = (k, k, k)
    dr.ball("gb", .10, white, parent=g, squash=1).scale = (2.2, .8, .75)
    dr.ball("gh", .06, white, (.22, 0, .04), g)
    W = []
    for sd in (-1, 1):
        w = st.empty("w", (0, sd * .05, .03), g)
        st.mesh_obj("wing", [(.09, 0, 0), (-.10, 0, 0), (.11, sd * .34, .05), (-.07, sd * .34, .05), (.0, sd * .78, .0)], [(0, 1, 3, 2), (2, 3, 4)], white, parent=w)
        W.append((w, sd))
    for f in range(0, ctx.frames + 2, 2):
        t = f / ctx.fps
        for w, sd in W:
            w.rotation_euler = (sd * (.12 + .45 * math.sin(t * 6 + seed * 1.7)), 0, 0)
            w.keyframe_insert("rotation_euler", frame=f)
        g.location = (loc[0] + .7 * t, loc[1], loc[2] + .15 * math.sin(t * 1.5 + seed))
        g.keyframe_insert("location", frame=f)


def _lady(loc, yaw, k=1.0, dress=(.10, .035, .045), child=False):
    """A figure in a long 1870s dress and bonnet; child: a very small girl in a pale dress."""
    M = sun._folk()
    g = st.empty("lady", loc)
    g.scale, g.rotation_euler = (k, k, k), (0, 0, yaw)
    d = st.surface("dress%d" % round(sum(dress) * 1000), tuple(c * .5 for c in dress), tuple(min(1, c * 1.5) for c in dress), (.8, .95), 2.5, .4, 26)
    st.lathe("skirt", [(0, 0), (.36, 0), (.385, .03), (.31, .35), (.20, .72), (.135, .95), (.15, 1.10), (.185, 1.28), (.15, 1.40), (.06, 1.46), (0, 1.47)], d, 40, g)
    for sd in (-1, 1):
        st.tube("sleeve", [(sd * .17, 0, 1.36), (sd * .25, -.04, 1.14), (sd * .12, -.20, 1.02)], .055, d, g)
    dr.ball("face", .108, M["skin"], (0, -.01, 1.58), g, 1.1, 22)
    hair = st.surface("ladyhair", (.030, .016, .008), (.095, .055, .030), (.6, .85), 10, .8)
    dr.ball("hair", .122, hair, (0, .028, 1.60), g, 1.05, 22)
    if child:
        for sd in (-1, 1):
            dr.ball("curl", .055, hair, (sd * .11, .01, 1.50), g, 1.3, 14)
    else:
        q = st.lathe("bonnet", [(.10, 0), (.155, -.02), (.165, .01), (.135, .10), (0, .15)], d, 28, g)
        q.location, q.rotation_euler = (0, .015, 1.63), (.35, 0, 0)
    return g


def harbor(ctx):
    """New York, November 1872: barrels going aboard, and the captain's wife and small daughter on the pier."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(5)
    sky._daysky((.080, .190, .370), (1, .74, .50), .85, .65)
    _ocean(ctx, -1.5, 3.5, .12, .5, (.010, .024, .026), (.040, .070, .066), 0, size=26, res=9)
    st.box("pier", (18, 9.4, .35), (0, -2.0, -.175), _planks("pierplank", (.090, .066, .045), (.27, .205, .145), .34), 0)
    wood, iron = _wood("pile", (.040, .026, .016), (.125, .084, .052)), st.surface("harboriron", (.014, .015, .017), (.050, .053, .056), (.45, .65), 4, .3, metallic=.4)
    for x in (-5.4, -2.2, 3.9, 6.6):
        st.lathe("pile", [(0, -2), (.24, -2), (.23, .75), (.17, .82), (0, .84)], wood, 26).location = (x, 2.9, 0)
        st.tube("wrap", [(x + .26 * math.cos(a * .5), 2.9 + .26 * math.sin(a * .5), .38 + .011 * a) for a in range(40)], .034, st.surface("mooring", (.20, .155, .095), (.40, .32, .21), (.8, .95), 14, .6))
    _brig(ctx, (1.55, 6.6, -1.05), .06, 1.02, "furled", True, True, tilt=.012)
    # city behind the masts
    brick = [st.surface("ny%d" % i, d, l, (.75, .95), 1.4, .5, 14) for i, (d, l) in enumerate((((.110, .045, .030), (.235, .110, .075)), ((.150, .105, .070), (.290, .215, .150)), ((.075, .060, .052), (.175, .145, .125))))]
    pane, lit = st.surface("nypane", (.012, .016, .020), (.040, .050, .060), (.1, .2)), st.glow("nylit", (1, .68, .32), 2.0)
    x = -17
    for i in range(13):
        w, h = r.uniform(2.3, 3.4), r.uniform(4.2, 7.4)
        y = 27 + r.uniform(-1.5, 1.5)
        st.box("house", (w, 3, h), (x + w / 2, y, h / 2 - .6), brick[i % 3], 0)
        st.box("cornice", (w + .2, 3.2, .22), (x + w / 2, y, h - .55), iron, .02)
        for a in range(int(w / .7)):
            for b in range(int(h / 1.15)):
                st.box("w", (.30, .04, .55), (x + .45 + a * .7, y - 1.52, .5 + b * 1.12), lit if r.random() < .16 else pane, 0)
        if i % 3 == 0:
            st.lathe("stack", [(0, 0), (.34, 0), (.25, 3.4), (0, 3.4)], brick[0], 20).location = (x + w / 2, y, h - .8)
        x += w + .08
    st.box("quay", (60, 6, 1.4), (0, 27, -1.1), st.surface("quay", (.10, .095, .088), (.21, .20, .185), (.8, .95), 1, .5), 0)
    # cargo: barrels on the pier, one going up on the hoist
    for i, (x, y, z, rot) in enumerate(((3.05, .25, .46, (0, 0, 0)), (3.75, .45, .46, (0, 0, .5)), (3.40, .95, .46, (0, 0, 1)), (3.45, .55, 1.34, (0, 0, .3)), (4.4, 1.2, .46, (0, 0, .2)), (2.05, -.35, .33, (math.pi / 2, 0, 1.2)), (4.7, -.2, .46, (0, 0, .7)), (-3.4, 1.6, .46, (0, 0, 0)), (-4.0, 1.2, .46, (0, 0, 1)))):
        boston._barrel((x, y, z), rot, 1.05)
    rope = st.surface("hoist", (.16, .12, .07), (.32, .25, .16), (.8, .95), 9, .4)
    st.tube("derrick", [(2.6, 3.0, 0), (2.5, 3.4, 2.6), (2.3, 4.0, 4.9)], .085, wood)
    e = st.empty("hoist", (2.3, 4.0, 4.85))
    b = boston._barrel((0, 0, -2.4), (0, 0, 0), 1.0, e)
    st.tube("line", [(0, 0, 0), (0, 0, -1), (0, 0, -1.75)], .016, rope, e)
    for sd in (-1, 1):
        st.tube("sling", [(0, 0, -1.72), (sd * .22, 0, -1.95), (sd * .33, 0, -2.4), (sd * .20, 0, -2.80)], .013, rope, e)
    dr.swing(e, ctx, .07, 1.1, 0, 1)
    # family and dockers
    M = sun._folk()
    cap, _ = sun._man((1.05, 1.35, 0), .10, st.surface("captaincoat", (.008, .012, .024), (.028, .038, .064), (.8, .95), 2.5, .4, 26), M["pants"], M["skin"], M["hat"], 1.08, ((.4, .5), (.35, .5)), None)
    dr.swing(cap, ctx, .03, .9, 0, 2, base=.10)
    w = _lady((.38, 1.45, 0), .15, 1.05, (.15, .045, .055))
    dr.swing(w, ctx, .03, .8, 1, 2, base=.15)
    c = _lady((.72, 1.02, 0), .1, .52, (.56, .52, .46), True)
    for f in range(0, F + 3, 3):                           # the little one bounces
        t = f / fps
        c.location = (.72, 1.02, .045 * abs(math.sin(t * 4.2)))
        c.rotation_euler = (0, 0, .1 + .35 * math.sin(t * 1.6))
        c.keyframe_insert("location", frame=f)
        c.keyframe_insert("rotation_euler", frame=f)
    for i, (x, y, a) in enumerate(((4.15, 2.0, .7), (-2.7, 2.2, -.6), (-4.6, 2.3, .3))):
        g, _ = sun._man((x, y, 0), a, M["coat"][i % 3], M["pants"], M["skin"], M["hat"], 1.04, ((1.2, .5), (1.0, .7)))
        dr.swing(g, ctx, .06, 1.3, i, 2, base=a)
    # gas lamp
    st.tube("lamp", [(-2.35, -.1, 0), (-2.35, -.1, 1.5), (-2.35, -.1, 3.0)], .05, iron)
    st.lathe("lampbox", [(.09, 0), (.17, .32), (0, .33)], st.glow("gaslamp", (1, .70, .32), 5), 6).location = (-2.35, -.1, 3.02)
    st.lathe("lamptop", [(.20, 0), (.05, .17), (0, .24)], iron, 6).location = (-2.35, -.1, 3.35)
    for i in range(4):
        _gull(ctx, (-3 + 2 * i, 9 + i, 5.2 + .9 * (i % 2)), .42, i)
    st.light("SUN", (-6, -3.0, 3.2), (0, 3, 0), 3.2, (1, .74, .50), .02)
    st.light("AREA", (4.6, -4.8, 4.8), (1, .6, .9), 230, (.64, .80, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.20, 2, 2.75), ctx.move, ctx.amount, F, 30, (1.0, 1.4, 1.2), 6)
    st.grade((.92, .74, .58), 20, 80, .42, .5, 1.0, .10)


def ship_cabin(ctx):
    """The captain's cabin, rocking: charts on the floor, a lamp swinging, a small dress and a toy, and no one there."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(8)
    st.world_color((.030, .038, .045), 1)
    wall, dark, trim = sun._panel("cabinwall", (.105, .060, .032), (.270, .165, .095)), _wood("cabindark", (.030, .016, .009), (.095, .053, .029)), _wood("cabintrim", (.055, .028, .013), (.165, .088, .044))
    st.box("floor", (14, 14, .1), (0, 0, -.05), _planks("cabinfloor", (.085, .050, .027), (.245, .155, .090)), 0)
    Y = 4.3
    for i in range(24):                                    # upright boards
        st.box("board", (.485, .16, 7), (-6 + i * .5, Y + .1, 3.5), wall, .015)
    for z in (.12, 2.0, 4.72):
        st.box("mould", (13, .12, .16), (0, Y - .02, z), trim, .03)
    for i in range(8):
        st.box("beam", (14, .32, .36), (0, -5 + i * 1.5, 5.15), dark, .04)
    st.box("ceiling", (14, 14, .1), (0, 0, 5.40), wall, 0)
    # stern windows, grey sea tilting outside
    out = st.empty("outside", (0, 0, 0))
    m, n, b = st.material("greyday")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    z_ = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    cl = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, 1, 3.4)}).outputs[0], "Scale": .55, "Detail": 9, "Roughness": .62}).outputs[0]
    seaq = n.ramp(cl, [(.35, (.050, .085, .095)), (.62, (.135, .185, .195))])
    skyq = n.ramp(cl, [(.35, (.42, .47, .50)), (.66, (.76, .79, .80))])
    n.link(n.add("ShaderNodeEmission", {"Color": n.add("ShaderNodeMix", {0: n.add("ShaderNodeMapRange", {"Value": n.math("ADD", z_, n.math("MULTIPLY", cl, .16)), "From Min": .05, "From Max": .12}).outputs[0], 6: seaq, 7: skyq}, data_type="RGBA").outputs[2], "Strength": 1.5}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    p = st.mesh_obj("day", [(-9, 0, -6), (9, 0, -6), (9, 0, 7), (-9, 0, 7)], [(0, 1, 2, 3)], m, False, out)
    out.location = (1.4, 9, 3.0)
    dr.swing(out, ctx, .085, .85, 0, 1)
    for o in [o for o in bpy.context.scene.collection.objects if o.name.startswith("board")]:   # open the wall for three windows
        if -.3 < o.location.x < 3.3:
            o.scale.z, o.location.z = .335, 1.17
    st.box("lintel", (4.6, .16, 1.3), (1.4, Y + .02, 4.72), wall, .02)
    for x, w in ((-5.4, 9.9), (8.35, 9.9)):               # nothing shines between the boards
        st.box("backing", (w, .06, 7), (x, Y + .24, 3.5), dark, 0)
    for x in (-.55, .75, 2.05, 3.35):
        st.box("mullion", (.17, .22, 2.0), (x, Y + .05, 3.2), trim, .03)
    for x in (.10, 1.40, 2.70):
        st.box("bar", (.045, .10, 1.8), (x, Y + .05, 3.2), trim, .01)
        for z in (2.9, 3.5):
            st.box("bar", (1.2, .10, .045), (x, Y + .05, z), trim, .01)
    for z in (2.30, 4.10):
        st.box("sill", (4.15, .30, .14), (1.4, Y, z), trim, .03)
    # table with chart, dividers, a plate; papers on the floor
    paper, ink, red = st.surface("chartpaper", (.42, .355, .235), (.66, .585, .425), (.85, .95), 2.2, .2, 20), st.surface("chartink", (.030, .022, .016), (.075, .055, .040), (.8, .95)), st.surface("chartred", (.34, .030, .020), (.52, .065, .045), (.8, .95))
    X, Yt, T = 1.55, 1.75, 1.05
    st.box("table", (2.7, 1.35, .10), (X, Yt, T - .05), trim, .03)
    for sx in (-1.1, 1.1):
        for sy in (-.5, .5):
            st.lathe("leg", [(0, 0), (.06, 0), (.07, .3), (.045, .5), (.075, .75), (.06, .95), (0, .95)], dark, 20).location = (X + sx, Yt + sy, 0)

    def chart(loc, rot, w, h, seed, k=0.0):
        e = st.empty("chart", loc)
        e.rotation_euler = rot
        N = 20
        curl = lambda u, v: .02 * noise.noise(Vector((u * 3, v * 3, seed))) + .34 * k * max(0, u - .72) ** 2 * 8 + .02
        st.mesh_obj("sheet", [((u / N - .5) * w, (v / N - .5) * h, curl(u / N, v / N)) for v in range(N + 1) for u in range(N + 1)], [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(N) for i in range(N)], paper, True, e)
        lift = lambda x, y: curl(x / w + .5, y / h + .5) + .006
        for i in range(1, 6):
            a = (i / 6 - .5) * w
            st.tube("grid", [(a, y * h, lift(a, y * h)) for y in (-.46, -.23, 0, .23, .46)], .0022, ink, e)
            a = (i / 6 - .5) * h
            st.tube("grid", [(x * w, a, lift(x * w, a)) for x in (-.46, -.23, 0, .23, .46)], .0022, ink, e)
        for q in range(2):
            c = [(w * (-.30 + .55 * q + .13 * math.cos(TAU * i / 40) * (1 + .5 * noise.noise(Vector((math.cos(TAU * i / 40) * 2, math.sin(TAU * i / 40) * 2, seed + q))))), h * (.12 - .2 * q + .17 * math.sin(TAU * i / 40) * (1 + .6 * noise.noise(Vector((math.sin(TAU * i / 40) * 2, q * 4, math.cos(TAU * i / 40) * 2 + seed)))))) for i in range(41)]
            st.tube("coast", [(x, y, lift(x, y)) for x, y in c], .005, ink, e)
        return e
    chart((X - .1, Yt - .02, T + .005), (0, 0, .12), 1.5, 1.0, 1)
    chart((.45, -.35, .012), (0, 0, .7), 1.05, .75, 2, .6)
    chart((2.6, -.15, .012), (0, 0, -.5), .95, .70, 3, 1.0)
    chart((3.4, 1.3, .012), (0, 0, 1.3), .9, .65, 4, .5)
    route = [(-.62, .20), (-.35, .10), (-.05, .14), (.18, .03)]
    st.tube("route", [(X - .1 + x, Yt + y, T + .045) for x, y in route], .007, red)
    brass, china = st.bronze("cabinbrass", .02, 6), st.surface("china", (.48, .48, .45), (.72, .71, .67), (.10, .2), 3, .05)
    # an oil lamp on a chain, swinging with the sea
    e = st.empty("lamp", (.55, 1.9, 5.0))
    st.tube("chain", [(0, 0, 0), (0, 0, -.45), (0, 0, -.95)], .012, brass, e)
    for a in range(3):
        q = TAU * a / 3
        st.tube("arm", [(0, 0, -.95), (.20 * math.cos(q), .20 * math.sin(q), -1.15), (.19 * math.cos(q), .19 * math.sin(q), -1.50)], .010, brass, e)
    st.lathe("shade", [(.05, -.93), (.27, -1.13), (.265, -1.14), (.05, -.95)], brass, 36, e)
    st.lathe("font", [(0, -1.62), (.13, -1.60), (.18, -1.50), (.10, -1.42), (.05, -1.40), (0, -1.40)], brass, 36, e)
    st.lathe("chimney", [(.055, -1.40), (.085, -1.32), (.045, -1.18), (.04, -1.05)], dr.glass("chimney", (1, .93, .82), .6), 24, e).visible_shadow = False
    dr.ball("flame", .034, st.glow("oilflame", (1, .62, .22), 16), (0, 0, -1.33), e, 1.9, 14)
    q = st.light("POINT", (0, 0, -1.3), (0, 0, -2), 120, (1, .66, .34), .08)
    q.parent, q.visible_camera, q.visible_glossy = e, False, False
    dr.swing(e, ctx, .24, .85 * 1.0, 0, 1, 2)
    dr.swing(e, ctx, .10, .70, 1, 0, 2)
    # things that slide a little: a mug and a ball
    mug = st.lathe("mug", [(0, 0), (.07, 0), (.075, .15), (.066, .15), (.060, .02), (0, .02)], china, 28)
    ball = dr.ball("toyball", .13, st.surface("toyred", (.38, .030, .022), (.60, .070, .050), (.3, .5), 3, .2), (0, 0, .13), None, 1, 26)
    st.lathe("ring", [(.128, -.018), (.133, -.018), (.133, .018), (.128, .018)], china, 30, ball)
    for f in range(0, F + 2, 2):
        t = f / fps
        mug.location = (X + .85 + .05 * math.sin(t * .85), Yt - .35, T)
        x = 1.15 + .85 * math.sin(t * .85 - .5)
        ball.location, ball.rotation_euler = (x, -.85, .13), (0, (x - 1.15) / .13, 0)
        for o, a in ((mug, "location"), (ball, "location"), (ball, "rotation_euler")):
            o.keyframe_insert(a, frame=f)
    # rag doll on a chair, small coat on a peg, bunk
    st.box("seat", (.55, .50, .06), (3.15, 2.55, .58), dark, .02)
    for sx in (-.23, .23):
        for sy in (-.2, .2):
            st.tube("cl", [(3.15 + sx, 2.55 + sy, 0), (3.15 + sx, 2.55 + sy, .3), (3.15 + sx, 2.55 + sy, .58 if sy < 0 else 1.35)], .028, dark)
    for z in (.95, 1.15, 1.33):
        st.box("slat", (.50, .03, .09), (3.15, 2.76, z), dark, .01)
    d = _lady((3.15, 2.50, .60), -.35, .30, (.30, .10, .13), True)
    bunk, quilt, linen = dark, st.surface("quilt", (.050, .075, .120), (.125, .175, .250), (.85, .97), 3, .5, 26), st.surface("linen", (.46, .44, .39), (.70, .68, .61), (.85, .97), 3, .4, 26)
    st.box("bunk", (2.3, 1.3, .75), (-3.2, 3.4, .38), bunk, .03)
    st.box("mattress", (2.2, 1.2, .20), (-3.2, 3.4, .84), linen, .08)
    st.terrain("blanket", 1.22, 40, lambda x, y: .955 + .06 * noise.noise(Vector((x * 2.4, y * 2.4, 3))) + .035 * abs(noise.noise(Vector((x * 6, y * 5, 7)))), quilt, (-2.75, 3.4))
    st.box("pillow", (.55, .75, .18), (-4.0, 3.4, 1.02), linen, .08, (0, .1, 0))
    for i, (x, c, h) in enumerate(((-2.0, (.02, .026, .045), 1.25), (-1.35, (.42, .38, .32), .62))):   # his coat, her tiny one
        st.lathe("peg", [(0, 0), (.03, 0), (.02, .12), (.035, .14), (0, .15)], brass, 14).location = (x, Y - .02, 3.02)
        bpy.context.scene.collection.objects[-1].rotation_euler = (math.pi / 2, 0, 0)
        g = st.empty("coat", (x, Y - .14, 3.0))
        q = st.lathe("coat", [(.03, 0), (.16, -.10), (.20, -.3 * h), (.22, -.7 * h), (.27, -h), (.24, -h)], st.surface("hung%d" % i, tuple(a * .6 for a in c), tuple(min(1, a * 1.5) for a in c), (.85, .97), 3, .5, 26), 28, g)
        q.scale = (1, .45, 1)
        for sd in (-1, 1):
            st.tube("sleeve", [(sd * .14, -.02, -.10), (sd * .24, -.03, -.40 * h), (sd * .25, -.03, -.72 * h)], .055, q.data.materials[0], g)
        dr.swing(g, ctx, .09, .85, 0, 1)
    st.motes(100, ((-4, 5), (-3, 4), (.6, 4.6)), .007, st.glow("dust", (1, .84, .60), 1.4), F, (.05, 0, -.03), 5)
    st.light("AREA", (1.4, Y + .9, 3.5), (.8, -1.5, .2), 420, (.72, .87, 1), 2.6).visible_glossy = False
    st.light("AREA", (-3.6, -4.6, 4.4), (.5, .8, 1), 250, (1, .84, .62), 2.4).visible_glossy = False
    st.light("AREA", (4.4, -2.8, 4.0), (1.6, 1.5, 1), 130, (.60, .78, 1), 2).visible_glossy = False
    st.camera((-.4, -7.3, 2.35), (.20, 1, 2.40), ctx.move, ctx.amount, F, 30, (1.3, 1.4, 1.4), 5)
    st.grade(bloom=.38, threshold=1.0, exposure=.25)


def ship_hold(ctx):
    """Down in the hold: rows of barrels, one lantern, and dark water sloshing over the boards."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1701)
    st.world_color((.010, .014, .017), 1)
    rib, plank = _wood("holdrib", (.040, .023, .013), (.125, .075, .043)), sun._panel("holdplank", (.050, .029, .016), (.155, .094, .054))
    # curved ship's sides
    side = lambda a: (4.55 * math.sin(a) ** .55, 5.6 - 6.0 * math.cos(a) ** .9 if a < math.pi / 2 else 5.6)
    A = [math.pi / 2 * i / 14 for i in range(15)]
    for sd in (-1, 1):
        for a0, a1 in zip(A, A[1:]):
            (x0, z0), (x1, z1) = side(a0), side(a1)
            q = st.mesh_obj("strake", [(sd * x0, -9, z0), (sd * x0, 15, z0), (sd * (x1 - .015), 15, z1 - .015), (sd * (x1 - .015), -9, z1 - .015)], [(0, 1, 2, 3)], plank, False)
        for y in range(-3, 15, 2):
            st.tube("rib", [(sd * (side(a)[0] - .10), y, side(a)[1] + .08) for a in A], .13, rib)
    for y in range(-3, 15, 2):
        st.box("beam", (9.4, .30, .34), (0, y, 5.45), rib, .04)
    st.box("overhead", (10, 26, .1), (0, 3, 5.75), plank, 0)
    for y in (2.5, 8.5):
        st.lathe("pillar", [(0, 0), (.15, 0), (.13, 5.4), (0, 5.4)], rib, 20).location = (-1.55, y, 0)
    st.box("bulkhead", (10, .2, 7), (0, 12.2, 3), plank, 0)
    # daylight through the open hatch
    st.box("hatchglow", (1.9, 1.7, .04), (.9, 4.6, 5.66), st.glow("hatchglow", (.82, .92, 1), 7), 0)
    st.light("SPOT", (.9, 4.4, 5.5), (1.2, 3.2, 0), 1100, (.78, .90, 1), .7, 62, .8)
    # the cargo
    for i in range(6):
        for j in range(4):
            for lv in range(3 - (j > 2)):
                if lv == 2 and (i + j) % 3 == 0:
                    continue
                x = 1.35 + i * .72 + (.36 if lv % 2 else 0)
                y, z = 3.6 + j * 1.0, .42 + lv * .66
                if x > side(math.pi / 2)[0] - .2:
                    continue
                boston._barrel((x, y, z), (math.pi / 2, r.uniform(0, 6), r.uniform(-.03, .03)), 1.08)
    for i in range(3):
        for lv in range(3):
            boston._barrel((-3.75 + .72 * i + .36 * (lv % 2), 5.2 + .1 * i, .42 + lv * .66), (math.pi / 2, r.uniform(0, 6), 0), 1.08)
    boston._barrel((3.05, 1.5, .52), (0, 0, .4), 1.15)
    boston._barrel((3.75, 2.15, .52), (0, 0, 1.2), 1.15)
    boston._barrel((1.55, 1.05, .30), (math.pi / 2, .7, 1.1), 1.05)
    # sloshing water: a tilting, rippling sheet
    m, n, b = st.material("bilge")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "W": 0.0, "Scale": 1.7, "Detail": 6}, noise_dimensions="4D")
    for f in (0, F):
        a.inputs["W"].default_value = 1.4 * f / fps
        a.inputs["W"].keyframe_insert("default_value", frame=f)
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.010, .018, .018, 1), .04
    b.inputs["Specular IOR Level"].default_value = .8
    n.link(n.add("ShaderNodeBump", {"Height": a.outputs[0], "Strength": .7, "Distance": .14}).outputs[0], b.inputs["Normal"])
    w = st.box("bilge", (9.5, 13.2, .02), (0, 6.2, 0), m, 0)
    w.location.z = .13
    dr.swing(w, ctx, .020, .85, 0, 1, 3)
    # the walkway Milo stands on
    st.box("walk", (9.6, 5.4, .12), (0, -3.2, .20), _planks("walkway", (.060, .036, .020), (.185, .115, .066), .30), .01)
    for i, (x, y, k) in enumerate(((.2, 1.9, .5), (-1.0, 3.2, .4), (1.9, .25, .45))):   # bits of wood floating about
        o = st.box("drift", (.9 * k, .22 * k, .06), (x, y, .17), rib, .01)
        for f in range(0, F + 4, 4):
            t = f / fps
            o.location = (x + .30 * math.sin(t * .85 - .4), y, .17 + .02 * math.sin(t * 1.7 + i))
            o.rotation_euler = (.03 * math.sin(t * 1.3), .04 * math.sin(t * .85), .4 * i + .12 * math.sin(t * .5))
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    # a lantern left burning low
    iron = st.surface("lanterniron", (.016, .015, .014), (.055, .050, .045), (.45, .65), 5, .3, metallic=.5)
    e = st.empty("lantern", (-.25, 2.6, 5.2))
    st.tube("chain", [(0, 0, 0), (0, 0, -.6), (0, 0, -1.25)], .012, iron, e)
    st.lathe("cap", [(.05, -1.22), (.17, -1.36), (.17, -1.40), (0, -1.40)], iron, 24, e)
    st.lathe("base", [(0, -1.86), (.17, -1.86), (.17, -1.79), (0, -1.79)], iron, 24, e)
    for i in range(6):
        q = TAU * i / 6
        st.tube("bar", [(.155 * math.cos(q), .155 * math.sin(q), z) for z in (-1.38, -1.6, -1.82)], .010, iron, e)
    dr.ball("flame", .045, st.glow("lanternflame", (1, .58, .20), 22), (0, 0, -1.64), e, 1.8, 14)
    q = st.light("POINT", (0, 0, -1.62), (0, 0, -3), 240, (1, .60, .28), .10)
    q.parent, q.visible_camera, q.visible_glossy = e, False, False
    dr.swing(e, ctx, .20, .85, 0, 1, 2)
    st.motes(120, ((-3, 4), (-1, 8), (.6, 5)), .008, st.glow("dust", (.90, .95, 1), 1.5), F, (.04, 0, -.05), 5)
    st.light("AREA", (-3.4, -4.6, 4.4), (.5, 1.2, 1), 260, (1, .82, .58), 2.4).visible_glossy = False
    st.light("AREA", (3.9, -2.4, 4.4), (2.4, 3, .8), 210, (.60, .80, 1), 1.8).visible_glossy = False
    st.camera((-.4, -7.5, 2.55), (.20, 1, 2.45), ctx.move, ctx.amount, F, 30, (1.6, 3.4, 1.4), 5)
    st.grade(bloom=.42, threshold=1.0, exposure=.30)


def ship_deck(ctx):
    """On her deck: hatch open, a pump in pieces, ropes swinging, and an empty place where the boat should be."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(25)
    sky._daysky((.24, .30, .35), (.66, .67, .66), .82, .85)
    _ocean(ctx, -2.3, 8.5, .8, 1.0, (.012, .030, .036), (.055, .100, .110), .25)
    wood, white, spar, iron, rope = _wood("deckwood", (.050, .028, .015), (.155, .092, .050)), st.surface("deckwhite", (.32, .315, .29), (.56, .55, .51), (.5, .75), 2, .4, 14), _wood("deckspar", (.085, .046, .021), (.235, .138, .070)), st.surface("deckiron", (.016, .016, .017), (.062, .058, .055), (.45, .7), 4, .4, 14, metallic=.5), st.surface("deckrope", (.19, .145, .085), (.39, .31, .20), (.8, .95), 14, .6)
    v = lambda y: 3.7 - .035 * max(0, y) ** 1.35          # the deck narrows toward the stern
    ys = [-9 + .5 * i for i in range(45)]
    st.mesh_obj("deck", [(-v(y), y, .012 * max(0, y - 4) ** 1.5) for y in ys] + [(v(y), y, .012 * max(0, y - 4) ** 1.5) for y in ys], [(i, 45 + i, 46 + i, i + 1) for i in range(44)], _planks("deckplank", (.105, .078, .052), (.300, .235, .165), .23), False)
    for sd in (-1, 1):
        P = lambda z: [(sd * v(y), y, z + .012 * max(0, y - 4) ** 1.5) for y in ys]
        a, b = P(0), P(1.02)
        st.mesh_obj("bulwark", a + b, [(i, i + 1, 46 + i, 45 + i) for i in range(44)], white, False).modifiers.new("t", "SOLIDIFY").thickness = .08
        st.tube("caprail", P(1.06), .075, wood)
        for i in range(2, 44, 3):
            x, y, z = a[i]
            st.box("frame", (.13, .13, 1.0), (x - sd * .08, y, z + .5), white, .01)
        for i in (20, 23, 26, 29):                         # shrouds running up out of sight
            x, y, z = b[i]
            st.tube("shroud", [(x, y, z), (x * .62, 7.0 + (y - 7) * .4, 4.2), (x * .14, 7.4, 8.4)], .022, rope)
    # mainmast, boom and torn sail
    st.tube("mast", [(1.05, 6.4, 0), (1.05, 6.4, 5), (1.05, 6.4, 11)], .27, spar, None, lambda u: 1.05 - .35 * u)
    for z in (1.2, 1.35, 4.6):
        st.lathe("band", [(.275, z), (.31, z), (.31, z + .07), (.275, z + .07)], iron, 30).location = (1.05, 6.4, 0)
    canvas = _canvas()
    _sail([(-3.6, 5.4, 3.7), (2.7, 6.3, 3.3), (2.6, 7.2, 9.6), (-3.2, 6.6, 9.0)], (0, -.9, 0), canvas, None, .30, 6, 96, ctx)
    st.tube("yard", [(-3.9, 6.5, 9.1), (0, 7.0, 9.3), (3.6, 7.2, 9.7)], .10, spar)
    for i, (x, y, L) in enumerate(((-1.8, 5.0, 3.1), (-.6, 5.6, 2.3), (2.4, 4.6, 3.4), (3.0, 5.6, 2.6), (-2.9, 4.4, 3.6))):   # ropes swinging loose
        e = st.empty("loose", (x, y, 5.4))
        st.tube("rope", [(0, 0, 4), (0, 0, 0), (.08, 0, -L * .5), (-.05, .1, -L)], .024, rope, e)
        dr.swing(e, ctx, .13, .85, i * .6, 1, 3)
    # open hatch, its cover thrown aside, two empty chocks where the boat stood
    hx, hy = 1.25, 2.0
    for dx, dy, sx, sy in ((0, -.75, 2.1, .14), (0, .75, 2.1, .14), (-1.0, 0, .14, 1.5), (1.0, 0, .14, 1.5)):
        st.box("coaming", (sx, sy, .34), (hx + dx, hy + dy, .17), wood, .02)
    st.box("blackness", (1.9, 1.4, .02), (hx, hy, .06), st.glow("blackness", (.001, .001, .001), 1), 0)
    e = st.empty("cover", (3.05, 1.35, .32))
    e.rotation_euler = (.10, -.52, .35)
    for i in range(5):
        st.box("coverboard", (.29, 1.5, .07), (-.6 + .3 * i, 0, 0), wood, .01, parent=e)
    for y in (-.5, .5):
        st.box("batten", (1.5, .10, .06), (0, y, .06), wood, .01, parent=e)
    for y in (hy - .52, hy + .52):                         # chocks: a curved cradle across the hatch, holding nothing
        for sd in (-1, 1):
            st.box("chock", (.16, .14, .40), (hx + sd * .85, y, .52), white, .02, (0, sd * .25, 0))
    st.tube("lashing", [(hx - .9, hy - .55, .70), (hx - 1.05, hy - .80, .35), (hx - 1.3, hy - 1.05, .03), (hx - .9, hy - 1.35, .03), (hx - .2, hy - 1.25, .03)], .026, rope)
    # pump: one whole, one in pieces, and the measuring rod
    for i, x in enumerate((-1.75, -1.05)):
        st.lathe("pump", [(0, 0), (.17, 0), (.15, .10), (.12, .16), (.12, .82 if i else .60), (.16, .86 if i else .64), (.13, .92 if i else .66), (0, .92 if i else .60)], iron, 28).location = (x, 4.4, 0)
    st.tube("handle", [(-1.05, 4.4, .95), (-1.05, 4.1, 1.15), (-1.05, 3.5, 1.25)], .032, iron)
    st.tube("pumprod", [(.10, .10, .05), (-.25, .55, .05), (-.60, 1.0, .05)], .030, iron)
    st.lathe("leather", [(.06, 0), (.13, 0), (.13, .10), (.06, .10), (.06, 0)], st.surface("leather", (.050, .024, .012), (.130, .068, .036), (.5, .7), 4, .4), 24).location = (.32, .55, 0)
    st.lathe("valve", [(.05, 0), (.15, 0), (.15, .05), (.05, .05), (.05, 0)], iron, 24).location = (-.35, 1.55, 0)
    st.tube("sounding", [(.55, -.30, .03), (1.25, -.10, .03), (1.95, .10, .03)], .018, st.surface("rod", (.30, .22, .09), (.54, .42, .20), (.4, .6), 4, .2))
    # wheel turning by itself, compass stand
    y0, z0 = 13.0, .012 * 9 ** 1.5
    w = st.empty("wheel", (.35, y0, z0 + 1.0))
    st.lathe("rim", [(.50, -.05), (.60, -.05), (.60, .05), (.50, .05), (.50, -.05)], wood, 40, w).rotation_euler = (math.pi / 2, 0, 0)
    st.lathe("hub", [(0, -.08), (.13, -.08), (.13, .08), (0, .08)], iron, 24, w).rotation_euler = (math.pi / 2, 0, 0)
    for i in range(8):
        a = TAU * i / 8
        st.tube("spoke", [(0, 0, 0), (.4 * math.cos(a), 0, .4 * math.sin(a)), (.82 * math.cos(a), 0, .82 * math.sin(a))], .030, wood, w)
    dr.swing(w, ctx, 1.1, .6, 2, 1, 3)
    st.box("wheelbox", (1.1, .5, 1.0), (.35, y0 + .4, z0 + .5), white, .04)
    st.box("house", (2.6, 1.8, 1.05), (.4, 10.0, .17 + .52), white, .04)
    st.box("houseroof", (2.9, 2.1, .10), (.4, 10.0, 1.26), wood, .03)
    st.box("door", (.62, .04, .85), (.0, 9.09, .62), wood, .02)
    st.box("doorway", (.55, .03, .80), (.95, 9.09, .62), st.surface("doorway", (.004, .004, .005), (.010, .010, .012)), 0)
    J = [(r.uniform(-14, 15), r.uniform(14, 40), r.uniform(-1, 2.2), r.uniform(2.5, 5)) for _ in range(26)]
    stones._dirt(ctx, 26, lambda i, t: (J[i][0] + .25 * t, J[i][1], J[i][2], J[i][3], .30), 1.0, ((.50, .54, .56), (.66, .69, .70)), 3)
    st.light("SUN", (-5, -1.5, 6), (0, 3, 0), 1.9, (.95, .95, .95), .15)
    st.light("AREA", (-3.6, -5.0, 4.8), (.6, .6, .9), 300, (1, .86, .68), 2.8).visible_glossy = False
    st.light("AREA", (4.4, -3.0, 4.6), (1.4, 1.5, .5), 190, (.62, .80, 1), 2.4).visible_glossy = False
    st.camera((-.5, -7.9, 2.6), (.20, 2, 2.45), ctx.move, ctx.amount, F, 30, (1.3, 2, .8), 6)
    st.grade((.62, .66, .67), 16, 80, .45, .5, 1.0, .10)


def sea_monster(ctx):
    """The tall tale: a storm at night, and enormous arms rising round the ship. Only ever a rumour."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(13)
    sky._daysky((.010, .022, .040), (.055, .095, .115), .55, .9)
    _ocean(ctx, -1.7, 15, 1.7, 1.25, (.003, .014, .018), (.030, .085, .090), .55, size=40, res=11)
    _rescuer(ctx)
    s = _brig(ctx, (2.0, 15.0, -1.2), -.35, 1.05, "torn", False, True, tilt=.16)
    m, n, b = st.material("kraken")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 2.4, "Detail": 9, "Roughness": .64}).outputs[0]
    n.link(n.ramp(a, [(.32, (.045, .010, .012)), (.52, (.150, .036, .032)), (.70, (.310, .105, .080))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .32, .8, .10
    n.link(n.add("ShaderNodeBump", {"Height": n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 9}).outputs[0], "Strength": .5, "Distance": .06}).outputs[0], b.inputs["Normal"])
    cup = st.surface("sucker", (.30, .185, .150), (.56, .40, .33), (.25, .4), 5, .2)
    N, S = 54, 14

    def arm(base, H, lean, curl, w, ph, side):
        """One arm: rises, leans over the ship and rolls in at the tip."""
        def line(t):
            p, a_, out = Vector(base), math.pi / 2, []
            step = H / N
            for i in range(N + 1):
                u = i / N
                out.append((p.copy(), a_))
                a_ += side * step * (lean * (1 - u) * .55 + curl * u ** 3.2 + .22 * math.sin(3.4 * u - t * 1.25 + ph))
                p += Vector((math.cos(a_) * step, .05 * step * math.sin(t * .8 + 4 * u + ph), math.sin(a_) * step))
            return out

        def skin(t):
            v, c = [], []
            L = line(t)
            for i, (p, a_) in enumerate(L):
                u = i / N
                q = w * (1 - u) ** .82 + .035
                nx, nz = -math.sin(a_), math.cos(a_)
                for j in range(S):
                    e = TAU * j / S
                    v.append((p.x + nx * q * math.cos(e), p.y + q * math.sin(e), p.z + nz * q * math.cos(e)))
                if 4 < i < N - 2 and i % 2 == 0:           # two rows of suckers on the inner side
                    for sd in (-1, 1):
                        k = q * .34
                        o = Vector((p.x + side * nx * q * .80, p.y + sd * q * .52, p.z + side * nz * q * .80))
                        d = Vector((side * nx * .84, sd * .54, side * nz * .84))
                        x_ = Vector((math.cos(a_), 0, math.sin(a_)))
                        y_ = d.cross(x_)
                        for rr, h in ((1.0, 0), (1.0, .55), (.62, .62), (.45, .25)):
                            c += [tuple(o + (x_ * math.cos(TAU * g / 10) + y_ * math.sin(TAU * g / 10)) * k * rr + d * k * h) for g in range(10)]
            return v, c
        v, c = skin(0)
        body = st.mesh_obj("arm", v, [(i * S + j, i * S + (j + 1) % S, (i + 1) * S + (j + 1) % S, (i + 1) * S + j) for i in range(N) for j in range(S)], m)
        k = len(c) // 40
        cups = st.mesh_obj("cups", c, [(g * 40 + l_ * 10 + j, g * 40 + l_ * 10 + (j + 1) % 10, g * 40 + (l_ + 1) * 10 + (j + 1) % 10, g * 40 + (l_ + 1) * 10 + j) for g in range(k) for l_ in range(3) for j in range(10)], cup)
        K = max(5, round(F / 8))
        for o in (body, cups):
            o.shape_key_add(name="Basis")
        for q in range(K + 1):
            V = skin(q * F / K / fps)
            for o, co_ in zip((body, cups), V):
                kb = o.shape_key_add(name="k%d" % q)
                kb.data.foreach_set("co", [x for p in co_ for x in p])
                for g, val in ((q - 1, 0), (q, 1), (q + 1, 0)):
                    if 0 <= g <= K:
                        kb.value = val
                        kb.keyframe_insert("value", frame=g * F / K)
    arm((-3.3, 16.5, -3.0), 12.5, .10, 1.15, .82, 0, -1)
    arm((7.4, 15.5, -3.0), 13.5, .11, 1.05, .88, 2, 1)
    arm((.3, 11.6, -3.0), 6.2, .10, 1.9, .50, 1, -1)
    arm((5.6, 11.2, -3.0), 7.0, .12, 1.7, .52, 4, 1)
    arm((2.7, 21.0, -3.0), 14.0, .05, .95, .85, 3, -1)
    rain, n, b = st.material("rain")
    n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeEmission", {"Color": (.65, .80, .92, 1), "Strength": .10}).outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], rain.node_tree.nodes["Material Output"].inputs["Surface"])
    for g in range(3):                                     # sheets of rain, blowing
        v, f = [], []
        for i in range(330):
            x, y, z, L = r.uniform(-8, 9), r.uniform(0, 14), r.uniform(-2, 14), r.uniform(.35, .75)
            k = len(v)
            v += [(x, y, z), (x + .009, y, z), (x + .009 - .22 * L, y, z - L), (x - .22 * L, y, z - L)]
            f.append((k, k + 1, k + 2, k + 3))
        o = st.mesh_obj("rain", v, f, rain, False)
        o.visible_shadow = False
        for q in range(0, F + 1):
            u = (q / fps * 9 + g * 2.1) % 6
            o.location = (-.22 * u, 0, 3 - u)
            o.keyframe_insert("location", frame=q)
        a_ = o.animation_data.action
        for c in getattr(a_, "fcurves", []):
            for kp in c.keyframe_points:
                kp.interpolation = "CONSTANT"
    flash = st.light("AREA", (-6, 30, 15), (2, 12, 1), 0, (.72, .86, 1), 9)   # soft far lightning, gentle on the eyes
    flash.visible_glossy = False
    for f in range(0, F + 2, 2):
        t = f / fps
        flash.data.energy = 5200 * (.22 + .78 * max(0, math.sin(t * 1.15 + .5)) ** 6)
        flash.data.keyframe_insert("energy", frame=f)
    st.light("AREA", (-3.8, -5.0, 4.8), (.6, .6, .9), 260, (1, .84, .64), 2.6).visible_glossy = False
    st.light("AREA", (6.5, 3.0, 6.0), (2, 13, 1), 900, (.50, .76, .95), 4).visible_glossy = False
    st.light("AREA", (-7.5, 7.0, 5.0), (0, 15, 2), 700, (.48, .78, .86), 4).visible_glossy = False
    st.camera((-.5, -8.2, 2.1), (.20, 2, 2.95), ctx.move, ctx.amount, F, 30, (2.0, 12, 2.5), 7)
    st.grade((.10, .16, .18), 18, 90, .35, .55, 1.0, .35)


def lifeboat(ctx):
    """The likeliest ending: everyone in the little boat, one rope parted, and the ship sailing on without them."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(10)
    sky._daysky((.100, .160, .260), (.96, .66, .46), .80, .85)
    _ocean(ctx, -.75, 9.0, .62, 1.05, (.006, .024, .034), (.040, .095, .105), .30, size=30, near=-16)
    s = _brig(ctx, (3.4, 24, -.6), .55, 1.0, "torn", False, False, tilt=.06)
    for f in range(0, F + 6, 6):
        t = f / fps
        s.location = (3.1 + .30 * t, 23 + .75 * t, -.6 + .15 * math.sin(t * .8))
        s.keyframe_insert("location", frame=f)
    b = st.empty("yawl", (1.55, 4.6, -.45))
    _boat(b, (0, 0, .1), 1.05, .0)
    M = sun._folk()
    coats = [st.surface("oil%d" % i, a, c, (.6, .85), 2.5, .4, 22) for i, (a, c) in enumerate((((.012, .018, .034), (.036, .050, .080)), ((.17, .105, .030), (.32, .21, .070)), ((.060, .048, .036), (.140, .115, .090)), ((.030, .042, .036), (.080, .105, .092))))]
    seat = [(-1.45, -.05), (-.95, .28), (-.95, -.28), (-.35, .32), (-.35, -.32), (.25, .30), (.80, .26), (.80, -.26)]
    for i, (x, y) in enumerate(seat):
        g, _ = sun._man((0, 0, 0), 0, coats[i % 4], M["pants"], M["skin"], M["hat"], .80, ((.6, .9), (.5, .9)))
        g.parent, g.location, g.rotation_euler = b, (x, y * .8, -.13), (0, 0, 2.6 + .25 * math.sin(i * 2.1))
    w = _lady((0, 0, 0), 0, .60, (.15, .045, .055))        # the captain's wife with the child in front of her
    w.parent, w.location, w.rotation_euler = b, (.24, -.12, .02), (0, 0, 2.5)
    c = _lady((0, 0, 0), 0, .34, (.56, .52, .46), True)
    c.parent, c.location, c.rotation_euler = b, (.02, -.30, .22), (0, 0, 2.4)
    rope = st.surface("towrope", (.22, .17, .10), (.44, .35, .23), (.8, .95), 14, .6)
    st.tube("parted", [(1.95, 0, .42), (2.4, .1, .10), (2.9, .3, -.22), (3.4, .2, -.30), (3.8, .5, -.42)], .026, rope, b)
    for f in range(0, F + 3, 3):
        t = f / fps
        b.location = (1.55 - .05 * t, 4.6, -.56 + .13 * math.sin(t * 1.15))
        b.rotation_euler = (.09 * math.sin(t * 1.3 + .6), .07 * math.sin(t * 1.15 + 1.2), .28 + .05 * math.sin(t * .5))
        b.keyframe_insert("location", frame=f)
        b.keyframe_insert("rotation_euler", frame=f)
    # Milo rides a floating hatch cover
    wood = _wood("raftwood", (.060, .034, .018), (.185, .110, .062))
    e = st.empty("raft", (-.9, -2.6, 0))
    for i in range(9):
        st.box("raftboard", (.36, 3.0, .14), (-1.48 + .37 * i, 0, -.07), wood, .02, parent=e)
    for y in (-1.15, 1.15):
        st.box("raftbatten", (3.35, .20, .10), (0, y, .035), wood, .02, parent=e)
    boston._barrel((2.75, .35, -.35), (math.pi / 2, .4, .7), 1.0)
    st.light("SUN", (-6.5, 5.5, 3.0), (0, 3, 0), 3.0, (1, .68, .42), .02)
    st.light("AREA", (-3.8, -5.0, 4.8), (.5, .8, .8), 330, (1, .84, .64), 2.8).visible_glossy = False
    st.light("AREA", (4.6, -2.8, 4.6), (1.6, 4, .2), 330, (.62, .80, 1), 2.6).visible_glossy = False
    st.camera((-.5, -7.9, 2.5), (.20, 2, 2.35), ctx.move, ctx.amount, F, 30, (1.5, 4.6, .6), 6)
    st.grade((.92, .68, .50), 20, 110, .34, .5, 1.0, .15)


ALL = (ghost_ship, harbor, ship_cabin, ship_hold, ship_deck, sea_monster, lifeboat)
GREY = ((1, .88, .72), (.66, .82, 1), .9)
WARM = ((1, .80, .56), (.60, .78, 1), .9)
STORM = ((1, .84, .64), (.46, .74, .90), .9)
SETS = {
    "ghost_ship": dict(hero=(2.0, 13, 2.5), at=(-1.10, -2.5, 0), scale=.80, yaw=26, look=(2.0, 13, 3.0), outfit="none", act="point", cam=((-.5, -8.2, 2.1), (.20, 2, 2.95), 30), calm=.35, front=dict(at=(-.85, -3.1, 0), yaw=0), light=GREY),
    "harbor": dict(hero=(1.0, 1.6, 1.5), at=(-1.10, -2.4, 0), scale=.80, yaw=28, look=(1.0, 1.6, 1.6), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.20, 2, 2.75), 30), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=WARM),
    "ship_cabin": dict(hero=(1.4, 1.6, 1.6), at=(-1.05, -2.0, 0), scale=.80, yaw=32, look=(1.4, 1.5, 1.4), outfit="none", act="lean_in", cam=((-.4, -7.3, 2.35), (.20, 1, 2.40), 30), calm=.35, front=dict(at=(-.8, -2.6, 0), yaw=0), light=WARM),
    "ship_hold": dict(hero=(1.8, 3.4, 1.4), at=(-1.10, -2.0, .26), scale=.80, yaw=32, look=(1.8, 3.4, 1.4), outfit="none", act="amazed", cam=((-.4, -7.5, 2.55), (.20, 1, 2.45), 30), calm=.35, front=dict(at=(-.85, -2.6, .26), yaw=0), light=WARM),
    "ship_deck": dict(hero=(1.3, 2.0, .8), at=(-1.10, -2.4, 0), scale=.80, yaw=30, look=(1.3, 2.0, .6), outfit="none", act="amazed", cam=((-.5, -7.9, 2.6), (.20, 2, 2.45), 30), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=GREY),
    "sea_monster": dict(hero=(2.0, 13, 4), at=(-1.10, -2.5, 0), scale=.80, yaw=26, look=(2.0, 13, 4.5), outfit="none", act="brace", cam=((-.5, -8.2, 2.1), (.20, 2, 2.95), 30), calm=.35, front=dict(at=(-.85, -3.1, 0), yaw=0), light=STORM),
    "lifeboat": dict(hero=(1.5, 4.6, .8), at=(-1.05, -2.5, 0), scale=.78, yaw=30, look=(1.6, 4.6, .8), outfit="none", act="brace", cam=((-.5, -7.9, 2.5), (.20, 2, 2.35), 30), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=WARM),
}
