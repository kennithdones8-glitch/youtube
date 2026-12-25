"""Cher Ami, the pigeon of the Lost Battalion: the ravine, the last bird in the basket, the flight, the loft, and the glass case."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_ghost as gs
import scenes_green as gr
import scenes_sky as sky
import scenes_wojtek as woj
import scenes_wow as wow
import studio as st

TAU = math.tau


def _get(name, *a, **k):
    return bpy.data.materials.get(name) or st.surface(name, *a, **k)


def _flat(x, y):
    return 1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.4) / 1.3) ** 2)


def _plumage(name, dark, light, sheen=None):
    """Overlapping feathers with a soft edge; sheen: the green and violet shine of a pigeon's neck."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    vo = n.add("ShaderNodeTexVoronoi", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (13, 24, 24)}).outputs[0], "Scale": 1.0, "Randomness": .45}).outputs["Distance"]
    fine = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (9, 60, 60)}).outputs[0], "Scale": 2.0, "Detail": 6}).outputs[0]
    v = n.math("ADD", n.math("MULTIPLY", vo, .75), n.math("MULTIPLY", fine, .30))
    col = n.ramp(v, [(.18, light), (.62, dark)])
    if sheen:
        fc = n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
        k = n.math("ADD", fc, n.math("MULTIPLY", n.math("SUBTRACT", vo, .4), .3))
        col = n.add("ShaderNodeMix", {0: .72, 6: col, 7: n.ramp(k, [(.15, (.020, .200, .100)), (.45, (.030, .150, .130)), (.70, (.180, .050, .190))])}, data_type="RGBA").outputs[2]
        b.inputs["Metallic"].default_value = .35
    n.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .42 if sheen else .62
    n.link(n.add("ShaderNodeBump", {"Height": v, "Strength": .35, "Distance": .01}).outputs[0], b.inputs["Normal"])
    return m


def _bird(ctx, loc, yaw, k=1.0, pose="stand", legs=2, seed=0, note=False, still=False, red=False):
    """A homing pigeon facing +x, about .33 long at k=1. pose: stand or fly."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(seed)
    root = st.empty("pigeon", loc)
    root.rotation_euler, root.scale = (0, 0, yaw), (k,) * 3
    dark, light = ((.055, .062, .078), (.215, .235, .270)) if not red else ((.110, .050, .034), (.330, .185, .130))
    grey, neck, bar = _plumage("feathergrey%d" % red, dark, light), _plumage("featherneck", (.030, .036, .050), (.080, .095, .115), True), _plumage("featherdark", (.012, .013, .017), (.050, .054, .064))
    pale = _plumage("featherpale%d" % red, tuple(q * 2.0 for q in dark), tuple(min(.8, q * 2.0) for q in light))
    fly = pose == "fly"
    body = st.empty("body", (0, 0, .135 if not fly else 0), root)
    body.rotation_euler = (0, -.42 if not fly else .0, 0)

    def loft(name, secs, mat, par, n=18):
        v = []
        for x, z, a, b_ in secs:
            v += [(x, a * math.cos(TAU * i / n), z + b_ * math.sin(TAU * i / n)) for i in range(n)]
        f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(secs) - 1) for i in range(n)]
        f += [tuple(range(n))[::-1], tuple(range((len(secs) - 1) * n, len(secs) * n))]
        return st.mesh_obj(name, v, f, mat, True, par)
    loft("breast", [(-.135, .006, .008, .008), (-.115, .004, .026, .020), (-.07, .000, .045, .038), (-.01, -.004, .057, .052), (.045, -.002, .056, .054), (.085, .010, .044, .046), (.105, .022, .034, .036), (.118, .030, .020, .022)], grey, body)
    # tail: a fan of feathers with a dark band
    for i in range(9):
        a = (i - 4) * (.055 if not fly else .10)
        for x0, x1, m in ((-.115, -.205, grey), (-.205, -.232, bar), (-.232, -.240, pale)):
            w0, w1 = .010 + (-.115 - x0) * .05, .010 + (-.115 - x1) * .05
            st.mesh_obj("tailfeather", [((x0 + .115) * math.cos(a) - .115, (x0 + .115) * math.sin(a) + s * w, .004 - .001 * abs(i - 4)) for x0, w in ((x0, w0), (x1, w1)) for s in (-1, 1)], [(0, 1, 3, 2)], m, False, body)
    # head and neck
    hd = st.empty("headjoint", (.085, 0, .022), body)
    hd.rotation_euler = (0, .42 if not fly else .10, 0)
    up = 1.0 if not fly else .45
    st.tube("neck", [(-.02, 0, -.012), (.018, 0, .035 * up), (.030, 0, .078 * up + (.0 if not fly else .012))], .034, neck, hd, lambda u: 1.12 - .42 * u)
    hx, hz = (.034, .100) if not fly else (.060, .058)
    q = dr.ball("skull", .0245, grey, (hx, 0, hz), hd, 1, 22)
    q.scale = (1.18, .92, 1.0)
    beak = _get("beak", (.030, .026, .026), (.085, .075, .072), (.3, .5), 9, .2)
    st.tube("bill", [(hx + .022, 0, hz - .002), (hx + .036, 0, hz - .005), (hx + .047, 0, hz - .012)], .0062, beak, hd, lambda u: 1.3 - 1.0 * u)
    dr.ball("cere", .0062, _get("cere", (.46, .45, .43), (.72, .71, .68), (.6, .8)), (hx + .027, 0, hz + .003), hd, .8, 12)
    for s in (-1, 1):
        dr.ball("iris", .0056, _get("pigeoniris", (.50, .14, .015), (.78, .30, .05), (.08, .15)), (hx + .008, s * .0205, hz + .004), hd, 1, 14)
        dr.ball("pupil", .0033, _get("aperture", (.004, .004, .005), (.012, .012, .014), (.7, .9)), (hx + .009, s * .0246, hz + .0045), hd, 1, 12)
    foot = _get("birdfoot", (.300, .070, .055), (.520, .160, .130), (.5, .7), 12, .5)
    # legs
    if not fly:
        for j, s in enumerate((-1, 1)):
            if j >= legs:
                st.tube("stump", [(.0, s * .026, .098), (.002, s * .027, .080)] + [(.003, s * .027, .070)], .011, grey, root)
                continue
            st.tube("thigh", [(.0, s * .026, .105), (.004, s * .027, .078), (.0, s * .027, .056)], .0135, grey, root, lambda u: 1.2 - .7 * u)
            st.tube("shank", [(.0, s * .027, .060), (-.004, s * .027, .032), (.0, s * .027, .006)], .0046, foot, root)
            for a in (-.5, 0, .5, math.pi):
                L = .036 if a != math.pi else .020
                st.tube("toe", [(0, s * .027, .006), (L * .5 * math.cos(a), s * .027 + L * .5 * math.sin(a), .006), (L * math.cos(a), s * .027 + L * math.sin(a), .002)], .0034, foot, root, lambda u: 1.2 - .5 * u)
    else:
        for s in (-1, 1):
            st.tube("tucked", [(-.03, s * .020, -.040), (-.07, s * .022, -.044), (-.10, s * .022, -.036)], .0048, foot, body)
    if note:
        e = st.empty("capsule", (0, -.027, .036) if not fly else (-.075, -.022, -.050), root if not fly else body)
        e.rotation_euler = (0, 0 if not fly else 1.4, 0)
        st.lathe("tubebody", [(0, -.013), (.0075, -.013), (.0075, .013), (0, .013)], _get("oldsilver", (.34, .34, .33), (.66, .65, .62), (.2, .4), 5, .3, metallic=1), 18, e)
        st.lathe("tubering", [(.0082, .006), (.0090, .006), (.0090, .009), (.0082, .009)], _get("wellred", (.24, .020, .016), (.46, .050, .040), (.4, .6), 4, .3), 18, e)
    # wings
    if not fly:
        for s in (-1, 1):
            e = st.empty("wingfold", (.045, s * .046, .018), body)
            e.rotation_euler = (s * .20, .04, s * .10)
            v, f, n_, m_ = [], [], 18, 8
            for i in range(n_ + 1):
                u = i / n_
                x, h_ = .035 - .225 * u, .052 * math.sin(math.pi * min(1, u * .80 + .20)) ** .7 * (1 - .55 * u)
                for j in range(m_ + 1):
                    q = j / m_ * 2 - 1
                    v.append((x, s * (.016 * (1 - q * q) * (1 - .5 * u)), q * h_ + .010 * u))
            f = [(i * (m_ + 1) + j, (i + 1) * (m_ + 1) + j, (i + 1) * (m_ + 1) + j + 1, i * (m_ + 1) + j + 1) for i in range(n_) for j in range(m_)]
            st.mesh_obj("wing", v, f, pale, True, e).modifiers.new("t", "SOLIDIFY").thickness = .004
            for x, L in ((-.075, .034), (-.105, .028)):      # the two dark bars
                st.tube("wingbar", [(x + .012, s * .0165, L * .8), (x, s * .0185, 0), (x - .010, s * .0150, -L)], .0062, bar, e).scale = (1, 1, 1)
            for i in range(6):                              # folded flight feathers
                st.tube("primary", [(-.10 - .006 * i, s * (.010 + .001 * i), .016 - .006 * i), (-.16 - .004 * i, s * .008, .014 - .005 * i), (-.215 + .008 * i, s * .003, .010 - .004 * i)], .0058, bar, e, lambda u: 1.1 - .5 * u)
    else:
        for s in (-1, 1):
            sh = st.empty("shoulder", (.048, s * .038, .026), body)
            wr = st.empty("wrist", (.030, s * .115, .0), sh)

            def blade(p0, p1, w, m, par):
                d = (Vector(p1) - Vector(p0))
                sd = Vector((d.y, -d.x, 0)).normalized() * w * .5
                pts = [Vector(p0) - sd * .7, Vector(p0) + sd * .7, Vector(p0).lerp(Vector(p1), .55) + sd, Vector(p1) + sd * .25, Vector(p1) - sd * .25, Vector(p0).lerp(Vector(p1), .55) - sd]
                st.mesh_obj("quill", [tuple(q) for q in pts], [tuple(range(6))], m, False, par)
            for i in range(9):                              # inner wing
                u = i / 8
                p = (.004 + .020 * u, s * (.004 + .112 * u), -.0005 * i)
                blade(p, (p[0] - .125, p[1] + s * .012 * u, -.004), .024, grey, sh)
                blade((p[0], p[1], .003), (p[0] - .066, p[1] + s * .006 * u, .003), .024, pale, sh)
                blade((p[0] - .072, p[1] + s * .007, .002), (p[0] - .094, p[1] + s * .009, .001), .024, bar, sh)
            st.tube("armedge", [(.0, 0, 0), (.022, s * .06, .002), (.032, s * .118, 0)], .010, pale, sh, lambda u: 1.3 - .6 * u)
            for i in range(10):                             # flight feathers fan out
                u = i / 9
                a = 1.62 - 1.42 * u
                L = .125 + .055 * u
                p = (.002 + .010 * u, s * (.004 + .020 * u), -.0005 * i)
                blade(p, (p[0] - L * math.sin(a) + .03 * u, p[1] + s * L * math.cos(a), -.004), .021, grey if i < 3 else bar, wr)
                blade((p[0], p[1], .003), (p[0] - .06 * math.sin(a), p[1] + s * .06 * math.cos(a), .003), .021, pale, wr)
            if not still:
                for f_ in range(0, F + 1):
                    t = f_ / fps
                    a = t * TAU * 3.6 + seed
                    sh.rotation_euler = (s * (.10 + .72 * math.sin(a)), .10 * math.cos(a), 0)
                    wr.rotation_euler = (s * (-.10 + .55 * math.sin(a - .9)), 0, s * -.12 * math.cos(a))
                    sh.keyframe_insert("rotation_euler", frame=f_)
                    wr.keyframe_insert("rotation_euler", frame=f_)
    if not still:
        a, b_ = r.uniform(0, 6), r.uniform(.6, 1.2)
        for f_ in range(0, F + 3, 3):
            t = f_ / fps
            if fly:
                body.location = (0, 0, .010 * math.sin(t * TAU * 3.6 + seed + 1.6))
                body.keyframe_insert("location", frame=f_)
            else:                                           # pigeons look about in quick little turns
                w = math.sin(t * b_ + a) + .5 * math.sin(t * b_ * 2.3 + a)
                hd.rotation_euler = (0, .42 + .06 * math.sin(t * 2.1 + a), .55 * math.tanh(w * 3))
                hd.keyframe_insert("rotation_euler", frame=f_)
    return root, body, hd


def _stubs(r, spots, z, bark):
    """Shell-torn trees: broken trunks, a few bare limbs."""
    kinds = []
    for i in range(5):
        H = r.uniform(2.4, 5.6)
        parts = [st.tube("tornt", [(0, 0, -.3), (r.uniform(-.1, .1), .02, H * .4), (r.uniform(-.25, .25), .05, H)], .17, bark, None, lambda u: 1.5 - .8 * u)]
        for q in range(5):                                  # splinters at the break
            a = q * 1.3
            parts.append(st.tube("splinter", [(.06 * math.cos(a), .05 + .06 * math.sin(a), H - .25), (.08 * math.cos(a), .05 + .08 * math.sin(a), H + .05), (.10 * math.cos(a), .05 + .10 * math.sin(a), H + r.uniform(.15, .55))], .035, bark, None, lambda u: 1.1 - 1.0 * u))
        for q in range(4):
            a, h, L = r.uniform(0, TAU), H * r.uniform(.45, .92), r.uniform(.5, 1.5)
            parts.append(st.tube("deadlimb", [(0, .03, h), (L * .5 * math.cos(a), L * .5 * math.sin(a), h + L * .28), (L * math.cos(a + .3), L * math.sin(a + .3), h + L * .40)], .055, bark, None, lambda u: 1.1 - .85 * u))
        kinds.append([dr.hide(o) for o in parts])
    for i, (x, y, k) in enumerate(spots):
        a = r.uniform(0, TAU)
        for o in kinds[i % 5]:
            dr.copy(o, (x, y, z(x, y)), (0, 0, a), k)


def _smokemat(name, col, dens):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m, n, b = st.material(name)
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 1.9, "Detail": 9, "Roughness": .68}).outputs[0]
    fc = n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    al = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": a, "From Min": .22, "From Max": .74}).outputs[0], n.math("POWER", n.math("SUBTRACT", 1, fc), 1.4))
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MULTIPLY", al, dens), 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: n.add("ShaderNodeEmission", {"Color": n.ramp(a, [(.40, tuple(q * .62 for q in col)), (.66, tuple(min(1, q * 1.25) for q in col))]), "Strength": .9}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def _bursts(ctx, r, spots, mat, big=1.0, start=.0, gap=.9):
    """Shells landing far off: a fountain of earth and smoke that swells and drifts away, with a soft glow at the foot."""
    F, fps = ctx.frames, ctx.fps
    puff = dr.hide(dr.ball("shellpuff", 1, mat, (0, 0, 0), None, 1, 22))
    clod = dr.hide(st.rock("clodfly", (1, .8, .7), _get("mudclod", (.030, .022, .015), (.100, .076, .054), (.85, .98), 3, .6), 3, 2, .4))
    for i, (x, y, z) in enumerate(spots):
        t0 = start + gap * i
        for j in range(20):
            a, d, h, s = r.uniform(0, TAU), r.uniform(.1, .8), r.uniform(.2, 2.6), r.uniform(.45, .95) * big
            o = dr.copy(puff, (x, y, z - 30), (r.uniform(0, 6), r.uniform(0, 6), 0), .01)
            o.visible_shadow = False
            for f in range(0, F + 4, 4):
                t = f / fps - t0
                u = st.smooth(t / .9) if t > 0 else 0
                late = max(0, t - .5)
                k = max(.001, s * (.25 + .9 * u + .16 * late) * st.smooth(t / .12) * (1 - .6 * st.smooth((t - 4) / 4)))
                o.location = (x + big * d * u * math.cos(a) + .22 * late, y + big * d * u * math.sin(a), z + big * (h * u + .12 * late))
                o.scale = (k,) * 3
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("scale", frame=f)
        for j in range(18):
            a, v0, w0, s = r.uniform(0, TAU), r.uniform(.6, 2.2) * big, r.uniform(3.2, 6.2) * big ** .5, r.uniform(.03, .10) * big
            o = dr.copy(clod, (x, y, z - 30), (0, 0, 0), s)
            for f in range(0, F + 2, 2):
                t = f / fps - t0
                h = w0 * t - 4.6 * t * t
                o.location = (x + v0 * t * math.cos(a), y + v0 * t * math.sin(a), z + h) if t > 0 and h > -.4 else (x, y, z - 30)
                o.rotation_euler = (t * 5, t * 4, a)
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("rotation_euler", frame=f)
        q = st.light("POINT", (x, y - .6, z + .6), (0, 0, 0), 1, (1, .58, .26), .6)
        q.visible_camera = q.visible_glossy = False
        for f in range(0, F + 2, 2):                        # a slow swell of light, never a flash
            t = f / fps - t0
            q.data.energy = 260 * big * st.smooth(t / .35) * (1 - st.smooth((t - .35) / 1.1))
            q.data.keyframe_insert("energy", frame=f)


def argonne(ctx):
    """The Argonne forest, October 1918: a battalion pinned down in a torn, foggy ravine, men dug in under the bank. show=barrage: shells begin landing around them."""
    F, r, hit = ctx.frames, random.Random(1918), ctx.p.get("show", "trapped") == "barrage"
    sky._daysky((.150, .165, .185), (.52, .50, .46), .72, .75)
    mud = st.surface("argonnemud", (.040, .032, .020), (.145, .115, .072), (.75, .97), 1.0, 1.0, 13)

    def z(x, y):
        v = 5.2 * st.smooth((abs(x - .9 - .05 * y) - 3.4) / 7.5) * st.smooth((y + 1.0) / 5)
        holes = sum(-.42 * math.exp(-(((x - a) ** 2 + (y - b_) ** 2) / q) ** 1.4) + .10 * math.exp(-((math.hypot(x - a, y - b_) - q ** .5 * 1.25) / .2) ** 2) for a, b_, q in ((1.55, 1.7, .75), (3.2, 3.2, .8), (-.6, 4.6, .9), (4.4, .9, .5)))
        return (.16 * st.fbm(x, y, 1.6, 7, 5) + holes) * _flat(x, y) + v + max(0, y - 12) * .10
    st.terrain("ravine", 60, 640, z, mud, (0, 22))
    bark = _get("shellbark", (.026, .021, .017), (.105, .086, .068), (.85, .98), 5, 1.0, 14)
    sp = []
    while len(sp) < 74:
        x, y = r.uniform(-15, 17), r.uniform(4.5, 40)
        if abs(x - .9 - .05 * y) > 1.9 + (2.0 if y < 8 else 0):
            sp.append((x, y, r.uniform(.8, 1.4)))
    _stubs(r, sp, z, bark)
    leaf = _get("fallenleaf", (.110, .050, .014), (.300, .160, .045), (.75, .95), 3, .3)
    v, f = [], []
    for i in range(2600):                                    # fallen leaves
        x, y = r.uniform(-8, 9), -3.8 + 14 * r.random() ** 1.4
        a, s, h = r.uniform(0, TAU), r.uniform(.022, .050), z(x, y) + .012
        k = len(v)
        v += [(x + s * math.cos(a), y + s * math.sin(a), h + r.uniform(0, .02)), (x - .55 * s * math.sin(a), y + .55 * s * math.cos(a), h), (x - s * math.cos(a), y - s * math.sin(a), h + r.uniform(0, .02)), (x + .55 * s * math.sin(a), y - .55 * s * math.cos(a), h)]
        f.append((k, k + 1, k + 2, k + 3))
    st.mesh_obj("leaflitter", v, f, leaf, False)
    ferns = [dr.tuft("deadgrass%d" % i, _get("deadgrass", (.120, .090, .040), (.330, .260, .130), (.8, .95), 3, .3), 40, .22 + .08 * i, .2, i) for i in range(3)]
    for i in range(170):
        x, y = r.uniform(-8, 9), r.uniform(-3, 13)
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 > 1:
            dr.copy(ferns[i % 3], (x, y, z(x, y) - .02), (0, 0, r.uniform(0, 6)), r.uniform(.5, 1.2))
    for x0, y0, x1, y1 in ((-3.6, 2.6, -.9, 3.4), (2.5, 4.6, 5.2, 3.9)):    # fallen trunks used as cover
        st.tube("coverlog", [(x0, y0, z(x0, y0) + .14), ((x0 + x1) / 2, (y0 + y1) / 2, z((x0 + x1) / 2, (y0 + y1) / 2) + .20), (x1, y1, z(x1, y1) + .16)], .20, bark)
    # the men, in their holes behind sandbags and logs
    bag = _get("sandbag", (.190, .155, .095), (.390, .330, .215), (.9, 1), 4, .7, 34)
    for i, (x, y, a, sit) in enumerate(((1.35, 1.75, -.2, 0), (1.95, 1.65, .25, 0), (3.1, 3.2, -.4, 0), (-.75, 4.55, .5, 0), (-.25, 4.75, .1, 0), (3.6, 3.35, .2, 0))):
        g, hh = woj._soldier((x, y, z(x, y) - .30), a, i, 1.0, ((1.0, 1.4), (1.1, 1.3)), "helmet")
        gr._breathe(ctx, g, i, .03, .04)
    for cx, cy, n_ in ((1.6, 1.05, 6), (3.3, 2.45, 5), (-.5, 3.95, 5)):
        for row in range(2):
            for i in range(n_ - row):
                x = cx + (i - (n_ - row - 1) / 2) * .36
                o = dr.ball("bag", .19, bag, (x, cy + .05 * math.sin(i * 3), z(x, cy) + .08 + .16 * row), None, 1, 18)
                o.scale, o.rotation_euler = (1.05, .68, .48), (0, 0, .15 * math.sin(i * 5 + row))
    steel = _get("wellsteel", (.12, .125, .13), (.30, .31, .33), (.35, .6), 5, .3, metallic=.5)
    for x, y, a in ((.9, 1.3, .2), (2.35, 1.35, -.25), (3.9, 2.8, .1)):    # rifles leaning
        e = st.empty("rifle", (x, y, z(x, y)))
        e.rotation_euler = (-.35, a, 0)
        st.tube("stock", [(0, 0, 0), (0, .02, .30), (0, 0, .72)], .028, gs._wood("riflestock", (.055, .028, .014), (.165, .090, .048)), e, lambda u: 1.4 - .6 * u)
        st.tube("barrel", [(0, -.012, .35), (0, -.012, .8), (0, -.012, 1.18)], .012, steel, e)
    if hit:
        _bursts(ctx, r, ((4.6, 9.5, z(4.6, 9.5)), (-2.8, 11.5, z(-2.8, 11.5)), (1.4, 15.0, z(1.4, 15)), (6.8, 13.0, z(6.8, 13)), (-5.0, 8.0, z(-5, 8))), _smokemat("shellsmoke", (.260, .215, .165), .52), 1.15, .15, .85)
    mist = dr.hide(dr.ball("mistpuff", 1, _smokemat("ravinemist", (.62, .64, .64), .16), (0, 0, 0), None, 1, 20))
    for i in range(26):
        x, y, s = r.uniform(-9, 11), r.uniform(5, 32), r.uniform(2.0, 4.0)
        o = dr.copy(mist, (x, y, z(x, y) + .6), (0, 0, r.uniform(0, 6)), (s * 1.8, s, s * .42))
        o.visible_shadow = False
        for f_ in (0, F):
            o.location.x = x + .22 * f_ / ctx.fps
            o.keyframe_insert("location", frame=f_)
    st.light("SUN", (-4.0, -5.0, 6.0), (0, 3, 0), 1.6, (.94, .95, 1), .25)
    st.light("AREA", (-3.8, -4.8, 4.8), (.8, 1.2, .8), 280, (1, .92, .80), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -3.6, 5.2), (1.4, 1.5, .8), 300, (.66, .80, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.5), (.25, 1.7, 2.35), ctx.move, ctx.amount, F, 29, (1.6, 2.2, .9), 6)
    st.grade((.58, .59, .57), 13, 58, .42, .5, 1.0, .04)


def last_pigeon(ctx):
    """In a dugout, by candlelight: a wicker basket with one pigeon left, and a small note in pencil waiting to go in the capsule on its leg."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(6)
    st.world_color((.018, .020, .024), .35)
    earth, log = _get("dugsoil", (.055, .034, .018), (.190, .125, .072), (.88, .98), 1.8, 1.2, 14), gs._wood("oaklog", (.080, .050, .028), (.250, .165, .098))
    st.terrain("dugfloor", 24, 340, lambda x, y: .06 * st.fbm(x, y, .9, 6, 4) * _flat(x, y), earth, (0, 3))
    v = [(-6 + 13 * i / 110, 5.6 + .30 * st.fbm(i * .12, j * .1, .8, 6, 5), 6.0 * j / 60) for j in range(61) for i in range(111)]
    st.mesh_obj("earthwall", v, [(j * 111 + i, j * 111 + i + 1, (j + 1) * 111 + i + 1, (j + 1) * 111 + i) for j in range(60) for i in range(110)], earth)
    for x in (-3.6, -1.2, 1.2, 3.6, 5.6):
        st.tube("prop", [(x, 5.1, 0), (x + .03, 5.1, 2.4), (x, 5.1, 4.7)], .15, log)
    for i in range(10):
        st.tube("roof", [(-6, 5.4 - i * .62, 4.85), (.5, 5.4 - i * .62, 4.78), (7, 5.4 - i * .62, 4.85)], .19, log)
    for i in range(7):
        st.box("plank", (12, .06, .26), (.4, 5.28, .3 + i * .34), log, .01, (0, .01 * math.sin(i * 3), 0))
    # slit of daylight
    st.box("slit", (1.5, .06, .42), (-2.4, 5.12, 3.35), st.glow("slitlight", (.70, .80, .92), 2.2), 0)
    # ammunition crate as a table
    TX, TY, top = 1.25, 1.2, .92
    crate = gs._planks("cratewood", (.085, .058, .036), (.240, .175, .115), .16)
    st.box("crate", (3.3, 1.45, .10), (TX, TY, top - .05), crate, .02)
    for x in (-1.15, 1.15):
        st.box("crateleg", (.75, 1.15, top - .1), (TX + x, TY + .05, (top - .1) / 2), crate, .02)
    # the wicker basket, lid open; the bird stands large in the light in front of it
    wick = gs._wood("wicker", (.110, .068, .034), (.310, .210, .118))
    BX, BY = TX - .62, TY + .30
    W, D, H = 1.20, .62, .62
    for i in range(12):
        z_ = top + .05 + i * (H - .06) / 11
        w = .5 + .02 * math.sin(i * 1.7)
        pts = [(BX - W * w, BY - D / 2, z_), (BX, BY - D / 2 - .02 * (1 if i % 2 else -1), z_), (BX + W * w, BY - D / 2, z_), (BX + W * w + .02, BY, z_), (BX + W * w, BY + D / 2, z_), (BX, BY + D / 2, z_), (BX - W * w, BY + D / 2, z_), (BX - W * w - .02, BY, z_), (BX - W * w, BY - D / 2, z_)]
        if 3 < i < 9:                                        # an opening in front
            st.tube("weave", pts[2:], .020, wick)
        else:
            st.tube("weave", pts, .024, wick)
    for i in range(13):
        x = BX - W / 2 + W * i / 12
        for y in (BY - D / 2, BY + D / 2):
            if y < BY and 2 < i < 10 and i % 2:
                continue
            st.tube("stake", [(x, y, top), (x, y, top + H / 2), (x, y, top + H)], .015, wick)
    lid = st.empty("lid", (BX, BY + D / 2, top + H + .02))
    lid.rotation_euler = (1.15, 0, 0)
    for i in range(7):
        st.tube("lidweave", [(-W / 2, -D * i / 6, 0), (0, -D * i / 6, .02), (W / 2, -D * i / 6, 0)], .024, wick, lid)
    for i in range(9):
        st.tube("lidrib", [(-W / 2 + W * i / 8, 0, 0), (-W / 2 + W * i / 8, -D / 2, .02), (-W / 2 + W * i / 8, -D, 0)], .015, wick, lid)
    st.box("straw", (W * .94, D * .9, .04), (BX, BY, top + .03), _get("straw", (.30, .205, .070), (.62, .47, .215), (.8, .95), 6, .8, 30), .01)
    _bird(ctx, (TX + .42, TY - .10, top), -.55 + math.pi, 3.3, "stand", 2, 4, True)
    # the note
    paper, ink = _get("armyform", (.58, .54, .43), (.80, .76, .64), (.85, .97), 3, .1), _get("formink", (.016, .018, .040), (.045, .050, .095), (.7, .9))
    e = st.empty("fieldnote", (TX + 1.18, TY - .32, top + .01))
    e.rotation_euler, e.scale = (.62, 0, -.10), (1.15,) * 3
    st.box("sheet", (.62, .84, .008), (0, .36, 0), paper, .002, parent=e)
    for i, w in enumerate((.42, .50, .46, .50, .34, .48, .28)):
        pts = [(-.25 + w * q / 26, .66 - i * .092 + .012 * math.sin(q * 1.9 + i) * (1 if q % 4 else 2.0), .008) for q in range(27)]
        st.tube("pencilline", pts, .0052, ink, e)
    st.tube("pencil", [(TX + .72, TY - .56, top + .02), (TX + .90, TY - .50, top + .02), (TX + 1.05, TY - .44, top + .02)], .018, _get("wellyellow", (.40, .25, .020), (.68, .46, .060), (.4, .6), 4, .3))
    for x, y, i in ((TX - 1.45, TY - .30, 0), (TX + 1.52, TY + .42, 1)):    # candles in tins
        st.lathe("tin", [(0, 0), (.10, 0), (.10, .11), (.092, .11), (.09, .01)], _get("wellsteel", (.12, .125, .13), (.30, .31, .33), (.35, .6), 5, .3, metallic=.5), 26).location = (x, y, top)
        st.lathe("candle", [(0, .26), (.036, .26), (.040, .01), (0, .01)], _get("wax", (.62, .52, .34), (.80, .72, .54), (.4, .6)), 18).location = (x, y, top)
        dr.flame(ctx, (x, y, top + .26), .11, 34, None, i + 3)
    # two soldiers bending in
    for i, (x, y, a) in enumerate(((3.55, 2.35, -.85), (-.55, 3.1, .45))):
        g, hh = woj._soldier((x, y, 0), a, i, 1.12, ((.9, 1.2), (1.0, 1.1)), "helmet")
        for f in range(0, F + 4, 4):
            t = f / fps
            g.rotation_euler = (.18 + .03 * math.sin(t * 1.1 + i), .015 * math.sin(t * .8), a)
            g.keyframe_insert("rotation_euler", frame=f)
    helmet = _get("helmet", (.045, .048, .028), (.120, .125, .078), (.6, .85), 4, .4)
    st.lathe("brodie", [(0, .23), (.14, .21), (.25, .13), (.30, .03), (.43, -.024), (.432, -.04), (.29, 0), (0, .18)], helmet, 44).location = (-3.0, 3.6, .10)
    st.light("AREA", (-3.8, -4.4, 4.2), (.8, .8, .9), 230, (1, .82, .60), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -2.4, 4.4), (1.2, 1.6, 1.0), 200, (.56, .70, 1), 2.6).visible_glossy = False
    st.light("AREA", (1.3, -.6, 4.4), (1.4, 1.3, 1.0), 85, (1, .88, .68), .8).visible_glossy = False
    st.light("AREA", (0, 2.6, 4.5), (.4, 5.4, 1.8), 110, (1, .78, .50), 2).visible_glossy = False
    st.motes(70, ((-3, 5), (-1, 5), (.5, 4)), .005, st.glow("halldust", (1, .82, .55), 1.6), F, (.04, 0, .03), 5)
    st.camera((-.5, -7.8, 2.2), (.25, 1.7, 2.15), ctx.move, ctx.amount, F, 27, (1.4, 1.1, 1.3), 5)
    st.grade(bloom=.6, threshold=.95, exposure=.18)


def pigeon_flight(ctx):
    """Out of the smoke: the pigeon beats its way up over a torn forest, home far away, a small capsule on its leg. Milo watches from a broken wall."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(25)
    sky._daysky((.035, .110, .290), (.98, .68, .42), .85, .50)
    mud = st.surface("argonnemud", (.040, .032, .020), (.145, .115, .072), (.75, .97), 1.0, 1.0, 13)

    def z(x, y):
        return (.12 * st.fbm(x, y, 1.6, 6, 5) * _flat(x, y)) - 7.5 * st.smooth((y - 1.2 - .6 * st.fbm(x, 3, 2.2, 5, 6)) / 5.0) + st.smooth((y - 12) / 50) * (3.5 + 3.4 * st.fbm(x, y, 13, 6, 9))
    st.terrain("hilltop", 130, 640, z, mud, (0, 58))
    bark = _get("shellbark", (.026, .021, .017), (.105, .086, .068), (.85, .98), 5, 1.0, 14)
    sp = [(r.uniform(-40, 46), r.uniform(9, 78), r.uniform(.8, 1.5)) for _ in range(330)]
    _stubs(r, sp, z, bark)
    # ruined wall by the cat
    stone = dr.blocks("ruinstone", (.105, .095, .080), (.290, .265, .225), (.17, .15, .125), (2.4, 2.4, 2.4), 1.0, .8, (.85, .97))
    for x, y, w, h in ((3.6, .9, 1.5, .85), (4.7, 1.1, 1.2, 1.5), (-3.9, .8, 1.6, .7), (-5.0, 1.0, 1.3, 1.3)):
        st.box("ruin", (w, .45, h), (x, y, h / 2 - .1), stone, .03, (0, 0, .05 * math.sin(x * 3)))
        for i in range(6):
            q = r.uniform(.08, .22)
            st.rock("rubblestone", (q, q * .8, q * .7), stone, i, 2, .2).location = (x + r.uniform(-.9, .9), y - r.uniform(.3, 1.0), .05)
    for i in range(60):
        q = r.uniform(.03, .14)
        x, y = r.uniform(-6, 7), r.uniform(-3.6, 1.2)
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 > .9:
            st.rock("chip", (q, q * .8, q * .6), stone, i % 7, 2, .3).location = (x, y, z(x, y) + .01)
    ferns = [dr.tuft("deadgrass%d" % i, _get("deadgrass", (.120, .090, .040), (.330, .260, .130), (.8, .95), 3, .3), 40, .18 + .07 * i, .2, i) for i in range(3)]
    for i in range(150):
        x, y = r.uniform(-7, 8), r.uniform(-3.4, 1.6)
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 > .8:
            o = dr.copy(ferns[i % 3], (x, y, z(x, y) - .02), (0, 0, r.uniform(0, 6)), r.uniform(.5, 1.2))
            if i % 3 == 0:
                dr.swing(o, ctx, .05, 1.6, i, 1, 6)
    # the bird: large, close, climbing left to right
    b, body, hd = _bird(ctx, (0, 0, 0), .16, 6.2, "fly", 2, 2, True)
    T = F / fps
    for f in range(0, F + 2, 2):
        t = f / fps
        u = t / max(T, .1)
        b.location = (.55 + 1.15 * u, 2.2 - .15 * u, 3.55 + .75 * u + .07 * math.sin(t * 2.2))
        b.rotation_euler = (.14 * math.sin(t * 1.3), -.20 - .05 * math.sin(t * 1.8), .20 + .06 * math.sin(t * .9))
        b.keyframe_insert("location", frame=f)
        b.keyframe_insert("rotation_euler", frame=f)
    # drifting feathers and shell smoke below
    fe = _plumage("featherpale0", (.110, .124, .156), (.43, .47, .54))
    for i in range(4):
        o = st.mesh_obj("loosefeather", [(-.13, 0, 0), (-.05, .030, .01), (.08, .022, .018), (.13, 0, .012), (.08, -.022, .018), (-.05, -.030, .01)], [(0, 1, 2, 3, 4, 5)], fe, False)
        for f in range(0, F + 3, 3):
            t = f / fps
            o.location = (-.1 - .25 * i + .25 * math.sin(t * 1.6 + i * 2), 2.0 + .2 * i, 3.1 - .4 * i - .16 * t)
            o.rotation_euler = (.7 * math.sin(t * 1.6 + i), .5 * math.cos(t * 1.4 + i), i + .5 * t)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    _bursts(ctx, r, ((-7, 24, z(-7, 24)), (6, 32, z(6, 32)), (13, 25, z(13, 25)), (-1, 42, z(-1, 42))), _smokemat("shellsmoke", (.260, .215, .165), .52), 1.7, -1.2, 1.1)
    puff = dr.hide(dr.ball("flakpuff", 1, _smokemat("flak", (.230, .205, .190), .50), (0, 0, 0), None, 1, 20))
    for i in range(11):
        x, y, h, t0 = r.uniform(-9, 13), r.uniform(14, 30), r.uniform(4.5, 12), r.uniform(-3, 4)
        for q in range(8):
            o = dr.copy(puff, (x, y, h), (r.uniform(0, 6), 0, 0), .01)
            o.visible_shadow = False
            dx, dz = r.uniform(-.4, .4), r.uniform(-.3, .3)
            for f in range(0, F + 6, 6):
                t = f / fps - t0
                k = max(.001, .55 * st.smooth(t / .5) * (1 + .10 * max(0, t)) * (1 - st.smooth((t - 4) / 4)))
                o.location, o.scale = (x + dx + .2 * t, y, h + dz), (k,) * 3
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("scale", frame=f)
    st.light("SUN", (6.0, -3.0, 3.6), (0, 3, 1), 2.9, (1, .76, .50), .03)
    st.light("AREA", (-3.8, -4.8, 4.8), (.8, 1.4, 2.4), 330, (1, .90, .76), 2.6).visible_glossy = False
    st.light("AREA", (3.4, -2.4, 6.2), (1.2, 2.2, 3.7), 240, (.66, .80, 1), 2.4).visible_glossy = False
    st.camera((-.5, -8.0, 2.1), (.25, 1.7, 2.65), ctx.move, ctx.amount, F, 29, (1.0, 2.2, 3.7), 6)
    st.grade((.72, .58, .46), 34, 140, .14, .6, .95, .06)


def pigeon_loft(ctx):
    """Behind the lines: a mobile pigeon loft on wheels, birds along the ledge, and the soldier who runs to meet the one that made it home."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(9)
    sky._daysky((.050, .130, .330), (.95, .78, .56), .88, .40)
    grass = st.surface("campgrass", (.045, .062, .020), (.165, .185, .070), (.85, .98), 1.0, .9, 14)

    def z(x, y):
        return .07 * st.fbm(x, y, 1.6, 6, 3) * _flat(x, y) + max(0, y - 16) * .05
    st.terrain("camp", 90, 520, z, grass, (0, 34))
    tufts = [dr.tuft("turf%d" % i, _get("grassblade", (.060, .100, .022), (.190, .255, .065), (.6, .85), 3, .3), 40, .13 + .05 * i, .18, i) for i in range(3)]
    for i in range(520):
        x, y = r.uniform(-8, 10), -3.6 + 14 * r.random() ** 1.4
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 > .7:
            dr.copy(tufts[i % 3], (x, y, z(x, y) - .01), (0, 0, r.uniform(0, 6)), r.uniform(.5, 1.2))
    # the loft
    LX, LY = 1.9, 4.6
    e = st.empty("loft", (LX, LY, 0))
    e.rotation_euler = (0, 0, -.12)
    wall, trim, dark, wire = gs._planks("loftboards", (.052, .066, .038), (.150, .180, .105), .22), gs._wood("lofttrim", (.110, .075, .042), (.300, .215, .130)), _get("aperture", (.004, .004, .005), (.012, .012, .014), (.7, .9)), _get("wellsteel", (.12, .125, .13), (.30, .31, .33), (.35, .6), 5, .3, metallic=.5)
    st.box("loftbody", (5.4, 2.4, 2.0), (0, 1.2, 1.95), wall, .02, parent=e)
    v = [(sx * 2.85, 1.2 + 1.45 * math.cos(math.pi * i / 14), 2.95 + .58 * math.sin(math.pi * i / 14)) for i in range(15) for sx in (-1, 1)]
    st.mesh_obj("loftroof", v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(14)], _get("canvasroof", (.180, .160, .110), (.360, .325, .235), (.88, .98), 2, .4, 20), True, e).modifiers.new("t", "SOLIDIFY").thickness = .06
    st.box("chassis", (5.6, 1.6, .16), (0, 1.2, .86), wire, .02, parent=e)
    for x in (-1.9, 1.9):                                    # spoked wheels
        for y in (-.02, 2.42):
            w = st.empty("wheel", (x, y, .58), e)
            st.lathe("rim", [(.50, -.06), (.58, -.06), (.58, .06), (.50, .06), (.50, -.06)], trim, 48, w).rotation_euler = (math.pi / 2, 0, 0)
            st.lathe("hub", [(0, -.10), (.09, -.10), (.09, .10), (0, .10)], wire, 24, w).rotation_euler = (math.pi / 2, 0, 0)
            for i in range(10):
                a = TAU * i / 10
                st.tube("spoke", [(0, 0, 0), (.26 * math.cos(a), 0, .26 * math.sin(a)), (.52 * math.cos(a), 0, .52 * math.sin(a))], .026, trim, w)
    for i, x in enumerate((-1.75, 0, 1.75)):                 # windows with wire, landing boards
        st.box("hole", (1.30, .05, .86), (x, -.005, 2.15), dark, 0, parent=e)
        for s in (-1, 1):
            st.box("jamb", (.08, .08, 1.0), (x + s * .68, -.03, 2.15), trim, .01, parent=e)
            st.box("lintel", (1.44, .08, .08), (x, -.03, 2.15 + s * .46), trim, .01, parent=e)
        for q in range(9):
            st.box("wire", (.010, .012, .86), (x - .58 + q * .145, -.035, 2.15), wire, 0, parent=e)
        for q in range(5):
            st.box("wire", (1.30, .012, .010), (x, -.035, 1.82 + q * .165), wire, 0, parent=e)
    st.box("ledge", (5.5, .46, .06), (0, -.24, 1.62), trim, .01, parent=e)
    st.box("steps", (.8, .9, .10), (3.05, 1.0, .50), trim, .01, parent=e)
    wow._text("U.S. ARMY  PIGEONS", .24, _get("signwhite", (.52, .50, .44), (.72, .70, .62), (.7, .9)), (0, -.018, 1.30), (math.pi / 2, 0, 0), e, extrude=.004)
    for i in range(9):                                      # birds along the ledge and roof
        x = -2.4 + i * .60 + .1 * math.sin(i * 5)
        if abs(x - .1) < .35:
            continue
        b, _, _ = _bird(ctx, (0, 0, 0), -math.pi / 2 + .9 * math.sin(i * 2.7), 1.35, "stand", 2, i + 10, red=i in (2, 6))
        b.parent, b.location = e, (x, -.26, 1.655)
    for i in range(4):
        b, _, _ = _bird(ctx, (0, 0, 0), .8 * math.sin(i * 3.1) - 1.2, 1.35, "stand", 2, i + 30)
        b.parent, b.location = e, (-2.0 + i * 1.25, .85, 3.51)
    # the one that made it, on the soldier's hand
    g, hh = woj._soldier((1.15, 1.75, z(1.15, 1.75)), -.35, 1, 1.10, ((.3, .4), (1.15, .95)), "cap")
    hand = hh[1]
    b, _, _ = _bird(ctx, (0, 0, 0), math.pi * .9, 1.75, "stand", 1, 3, False)
    b.parent, b.location = hand, (0, -.05, -.34)
    b.rotation_euler = (2.05, 0, math.pi * .5)
    b.parent = None
    bpy.context.view_layer.update()
    p = hand.matrix_world @ Vector((0, 0, -.35))
    b.location, b.rotation_euler = (p.x, p.y, p.z + .02), (0, 0, math.pi * .92)
    g2, _ = woj._soldier((3.05, 2.05, z(3.05, 2.05)), -.9, 0, 1.08, ((.7, 1.7), (.3, .5)), "beret")
    gr._breathe(ctx, g2, 4, .02, .03)
    # more birds coming home across the sky
    for i in range(4):
        b, _, _ = _bird(ctx, (0, 0, 0), math.pi + .2, 2.2, "fly", 2, i + 50)
        x0, y0, h0 = 5.5 + 2.2 * i, 9 + 2 * i, 5.6 + .7 * (i % 3)
        for f in (0, F):
            b.location = (x0 - 1.25 * f / fps, y0, h0 + .06 * f / fps)
            b.keyframe_insert("location", frame=f)
    # tents, trees
    for x, y, k in ((-6.5, 13, 1.2), (-9.8, 15, 1.2), (8.6, 14, 1.2)):
        canvas = _get("canvasroof", (.180, .160, .110), (.360, .325, .235), (.88, .98), 2, .4, 20)
        t_ = st.empty("belltent", (x, y, z(x, y)))
        t_.scale = (k,) * 3
        st.lathe("tentwall", [(1.75, 0), (1.72, .7), (.08, 2.8), (0, 2.9)], canvas, 40, t_)
        st.mesh_obj("tentdoor", [(-.32, -1.76, .02), (.32, -1.76, .02), (.0, -1.05, 1.7)], [(0, 1, 2)], dark, False, t_)
    gr._woods(r, ((-13, 24, 1.2), (-7, 27, 1.35), (0, 29, 1.2), (6, 26, 1.35), (12, 25, 1.2), (16, 29, 1.4)), z, 4)
    st.light("SUN", (-5.0, -4.2, 4.6), (0, 3, 0), 3.2, (1, .86, .62), .02)
    st.light("AREA", (4.6, -4.4, 4.6), (1.2, 1.5, 1.2), 280, (.72, .84, 1), 3).visible_glossy = False
    st.light("AREA", (-3.8, -4.8, 4.8), (.8, 1.4, 1.2), 200, (1, .88, .68), 2.6).visible_glossy = False
    st.camera((-.5, -8.0, 2.3), (.25, 1.7, 2.30), ctx.move, ctx.amount, F, 29, (1.4, 2.4, 1.6), 6)
    st.grade((.86, .74, .56), 36, 160, .16, .5, 1.0, .02)


def pigeon_case(ctx):
    """A quiet museum gallery: in a tall glass case, on a round wooden stand, one small stuffed pigeon standing on one leg, a medal beside it."""
    F, r = ctx.frames, random.Random(1921)
    st.world_color((.020, .022, .028), .4)
    floor, wall, wood, brass = gs._planks("museumfloor", (.052, .030, .019), (.170, .106, .066), .26), st.surface("museumwall", (.045, .060, .078), (.105, .130, .160), (.85, .97), 1.2, .25), gs._wood("casewood", (.040, .022, .013), (.130, .078, .046)), _get("lampbrass", (.33, .21, .06), (.60, .42, .15), (.2, .35), 5, .2, metallic=1)
    b = floor.node_tree.nodes["Principled BSDF"]
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .4, .14
    st.box("floor", (18, 18, .1), (0, 3, -.05), floor, 0)
    st.box("wall", (18, .2, 9), (0, 7.6, 4.5), wall, 0)
    st.box("skirting", (18, .10, .34), (0, 7.45, .17), wood, .02)
    st.box("picturerail", (18, .08, .10), (0, 7.46, 5.4), wood, .02)
    CX, CY = 1.45, 1.6
    st.box("plinth", (1.75, 1.35, 1.10), (CX, CY, .55), wood, .03)
    st.box("plinthtop", (1.92, 1.52, .09), (CX, CY, 1.14), wood, .03)
    st.box("plinthfoot", (1.92, 1.52, .14), (CX, CY, .07), wood, .03)
    st.box("felt", (1.62, 1.22, .02), (CX, CY, 1.195), _get("casefelt", (.090, .012, .018), (.200, .030, .042), (.9, 1), 7, .4), 0)
    z0, z1, W, D = 1.19, 3.05, .84, .64
    for sx in (-1, 1):
        for sy in (-1, 1):
            st.box("caseedge", (.045, .045, z1 - z0), (CX + sx * W, CY + sy * D, (z0 + z1) / 2), brass, .005)
    for s in (-1, 1):
        for z in (z0 + .02, z1):
            st.box("caserail", (W * 2, .045, .045), (CX, CY + s * D, z), brass, .005)
            st.box("caserail", (.045, D * 2, .045), (CX + s * W, CY, z), brass, .005)
    m, n, _ = st.material("caseglass")                       # thin panes: clear, with a faint sheen
    fr = n.add("ShaderNodeFresnel", {"IOR": 1.25}).outputs[0]
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MULTIPLY", fr, .8), 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: n.add("ShaderNodeBsdfGlossy", {"Roughness": .03}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    for s in (-1, 1):
        for p in (st.box("pane", (W * 2 - .04, .006, z1 - z0 - .04), (CX, CY + s * D, (z0 + z1) / 2), m, 0), st.box("pane", (.006, D * 2 - .04, z1 - z0 - .04), (CX + s * W, CY, (z0 + z1) / 2), m, 0)):
            p.visible_shadow = False
    # the bird on its stand
    st.lathe("birdstand", [(0, .26), (.30, .26), (.32, .23), (.28, .18), (.25, .10), (.34, .05), (.36, 0), (0, 0)], wood, 48).location = (CX - .08, CY, z0 + .01)
    _bird(ctx, (CX - .10, CY, z0 + .27), math.pi - .45, 3.9, "stand", 1, 2, False, True)
    # medal: bronze cross on green and red ribbon
    e = st.empty("medal", (CX + .50, CY - .34, z0 + .02))
    e.rotation_euler = (.95, 0, -.08)
    st.box("medalcard", (.34, .52, .012), (0, .24, 0), _get("photopaper", (.40, .38, .33), (.56, .54, .48), (.4, .6)), .004, parent=e)
    for i in range(7):
        st.box("ribbon", (.022, .20, .010), (-.066 + i * .022, .38, .012), _get("ribbongreen", (.020, .110, .045), (.055, .220, .095), (.7, .9)) if i % 2 == 0 else _get("ribbonred", (.260, .020, .022), (.460, .055, .055), (.7, .9)), 0, parent=e)
    br = st.bronze("lampm", .2, 5)
    for a in range(4):
        q = st.mesh_obj("crossarm", [(-.016, .012, .02), (.016, .012, .02), (.040, .085, .02), (-.040, .085, .02)], [(0, 1, 2, 3)], br, False, e)
        q.location, q.rotation_euler = (0, .165, 0), (0, 0, a * math.pi / 2)
        q.modifiers.new("t", "SOLIDIFY").thickness = .012
    for s in (-1, 1):
        st.tube("sword", [(-.075 * s, .09, .014), (0, .165, .014), (.075 * s, .24, .014)], .006, br, e)
    dr.ball("crossdisc", .024, br, (0, .165, .026), e, .4, 18)
    # label
    st.box("label", (.86, .02, .30), (CX, CY - .69, .80), brass, .008)
    wow._text("CHER AMI", .135, _get("formink", (.016, .018, .040), (.045, .050, .095), (.7, .9)), (CX, CY - .705, .83), (math.pi / 2, 0, 0), extrude=.002)
    wow._text("1918", .085, _get("formink", (.016, .018, .040), (.045, .050, .095), (.7, .9)), (CX, CY - .705, .715), (math.pi / 2, 0, 0), extrude=.002)
    # framed prints, a uniform helmet, flags of light on the wall
    for i, (x, z, w, h) in enumerate(((-2.7, 3.5, 1.5, 1.1), (3.9, 3.6, 1.3, 1.7), (.55, 4.0, 1.9, 1.25))):
        st.box("frame", (w + .16, .07, h + .16), (x, 7.46, z), brass if i == 1 else wood, .02)
        mm, nn, bb = st.material("oldprint%d" % i)
        co = nn.add("ShaderNodeTexCoord").outputs["Generated"]
        zz = nn.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
        a = nn.add("ShaderNodeTexNoise", {"Vector": nn.add("ShaderNodeMapping", {"Vector": co, "Location": (i * 3, 0, 0), "Scale": (2, 1, 3)}).outputs[0], "Scale": 2.6, "Detail": 10, "Roughness": .62}).outputs[0]
        nn.link(nn.ramp(nn.math("ADD", nn.math("MULTIPLY", zz, .8), nn.math("MULTIPLY", nn.math("SUBTRACT", a, .5), .8)), [(.18, (.060, .046, .032)), (.38, (.190, .150, .105)), (.46, (.380, .320, .235)), (.80, (.560, .500, .400))]), bb.inputs["Base Color"])
        bb.inputs["Roughness"].default_value = .4
        st.box("print", (w, .03, h), (x, 7.41, z), mm, 0)
        q = st.light("SPOT", (x, 5.4, 6.0), (x, 7.4, z), 150, (1, .88, .68), .12)
        q.data.spot_size = .8
        q.visible_glossy = False
    st.box("bench", (1.9, .55, .10), (-2.9, 4.6, .50), wood, .03)
    for x in (-3.6, -2.2):
        st.box("benchleg", (.10, .48, .46), (x, 4.6, .23), wood, .02)
    q = st.light("SPOT", (CX - .5, CY - 1.5, 5.2), (CX, CY, 1.7), 520, (1, .90, .72), .10)
    q.data.spot_size = .62
    q.visible_glossy = False
    st.light("AREA", (-3.8, -4.6, 4.4), (.4, .6, 1.1), 170, (1, .84, .64), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -2.6, 4.8), (1.4, 1.6, 1.6), 200, (.52, .68, 1), 2.8).visible_glossy = False
    st.motes(60, ((-3, 5), (-1, 6), (.6, 5)), .005, st.glow("halldust", (1, .82, .55), 1.6), F, (.04, 0, .02), 5)
    st.camera((-.5, -7.6, 2.2), (.35, 1.7, 2.15), ctx.move, ctx.amount, F, 28, (1.4, 1.6, 1.9), 5)
    st.grade(bloom=.6, threshold=.95, exposure=.16)


ALL = (argonne, last_pigeon, pigeon_flight, pigeon_loft, pigeon_case)
WARM = ((1, .84, .62), (.56, .70, 1), .95)
SETS = {
    "argonne": dict(hero=(1.6, 2.2, 1.0), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.6, 2.2, 1.4), outfit="none", act="brace", cam=((-.5, -8.0, 2.5), (.25, 1.7, 2.35), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=((1, .94, .84), (.66, .80, 1), .90)),
    "last_pigeon": dict(hero=(1.4, 1.1, 1.3), at=(-1.25, -2.0, 0), scale=.80, yaw=30, look=(1.4, 1.1, 1.5), outfit="none", act="lean_in", cam=((-.5, -7.8, 2.2), (.25, 1.7, 2.15), 27), calm=.35, front=dict(at=(-.85, -2.7, 0), yaw=0), light=WARM),
    "pigeon_flight": dict(hero=(1.1, 2.2, 3.7), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.1, 2.2, 3.9), outfit="none", act="amazed", cam=((-.5, -8.0, 2.1), (.25, 1.7, 2.65), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=WARM),
    "pigeon_loft": dict(hero=(1.4, 2.4, 1.6), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.4, 2.4, 1.8), outfit="none", act="point", cam=((-.5, -8.0, 2.3), (.25, 1.7, 2.30), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=WARM),
    "pigeon_case": dict(hero=(1.4, 1.6, 1.8), at=(-1.25, -2.0, 0), scale=.80, yaw=30, look=(1.4, 1.6, 2.0), outfit="none", act="lean_in", cam=((-.5, -7.6, 2.2), (.35, 1.7, 2.15), 28), calm=.35, front=dict(at=(-.85, -2.7, 0), yaw=0), light=WARM),
}
