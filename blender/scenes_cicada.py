"""Cicada 3301: the message on the screen, the insect hidden in the dark, the poster in the rain, the lights around the world, and the door that shut."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_ghost as gs
import scenes_wow as wow
import studio as st

TAU = math.tau


def _get(name, *a, **k):
    return bpy.data.materials.get(name) or st.surface(name, *a, **k)


def _black():
    return _get("aperture", (.004, .004, .005), (.012, .012, .014), (.7, .9))


def _wingpts(s, front=True, n=26):
    """Outline of a wing in the flat: long and rounded at the tip."""
    L, w, a = (1.30, .40, -1.16) if front else (.78, .34, -.86)
    out = []
    for i in range(n):
        u = i / (n - 1)
        if u < .5:
            t = u * 2
            p = (L * t, w * .42 * math.sin(math.pi * t ** 1.4) + .02)
        else:
            t = 2 - u * 2
            p = (L * t, -w * math.sin(math.pi * t ** 1.25) ** .85)
        x, y = p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a)
        out.append((s * (x + .17), y + (.42 if front else .30)))
    return out


def _cicada(ctx, loc, rot, k, body, wing, vein, parent=None, live=True):
    """A cicada seen from above, about 2 long: broad head, ribbed abdomen, long veined wings. Lies in its own xy plane, head at +y."""
    e = st.empty("cicada", loc, parent)
    e.rotation_euler, e.scale = rot, (k,) * 3
    prof = [(.0, -1.02), (.05, -.96), (.14, -.78), (.215, -.52), (.255, -.25), (.27, .02), (.285, .22), (.315, .38), (.30, .54), (.34, .66), (.33, .76), (.20, .86), (0, .90)]
    ab = st.lathe("insect", [(r_ * (1 + (.035 * math.sin(z * 46) if z < .05 else 0)), z) for r_, z in [(prof[i][0] + (prof[i + 1][0] - prof[i][0]) * q / 6, prof[i][1] + (prof[i + 1][1] - prof[i][1]) * q / 6) for i in range(len(prof) - 1) for q in range(6)] + [prof[-1]]], body, 40, e)
    ab.rotation_euler, ab.scale = (-math.pi / 2, 0, 0), (1, .62, 1)
    for s in (-1, 1):
        dr.ball("compound", .088, _get("cicadaeye", (.20, .012, .008), (.42, .045, .020), (.06, .15)), (s * .33, .73, .03), e, .9, 20)
        st.tube("antenna", [(s * .11, .86, .03), (s * .15, .98, .06), (s * .22, 1.08, .05)], .009, vein, e, lambda u: 1.3 - .8 * u)
        for j, (y0, a, L) in enumerate(((.58, .95, .44), (.40, .25, .50), (.22, -.45, .62))):
            p = Vector((s * .22, y0, -.10))
            q = p + Vector((s * L * .62 * math.cos(a), L * .62 * math.sin(a), .10))
            st.tube("leg", [tuple(p), tuple(q), tuple(q + Vector((s * L * .30 * math.cos(a - .8), L * .62 * math.sin(a - .8), -.16)))], .026, body, e, lambda u: 1.2 - .7 * u)
        for front in (False, True):
            h = st.empty("hinge", (0, 0, .12 if front else .06), e)
            pts = _wingpts(s, front)
            n = len(pts)
            c = (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)
            bow = lambda x, y: .10 * math.sin(min(1, abs(x) / .8) * math.pi * .5) * .6
            st.mesh_obj("membrane", [(c[0], c[1], bow(*c) + .02)] + [(x, y, bow(x, y)) for x, y in pts], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], wing, True, h)
            st.tube("wingedge", [(x, y, bow(x, y) + .004) for x, y in pts + pts[:1]], .014 if front else .011, vein, h)
            root = pts[0]
            for q in (3, 6, 9, 13, 17, 20, 23):                 # veins fan from the root
                x, y = pts[q]
                m = ((root[0] + x) / 2 + s * .02 * math.sin(q), (root[1] + y) / 2)
                st.tube("vein", [(root[0], root[1], .012), (m[0], m[1], bow(*m) + .012), (x, y, bow(x, y) + .008)], .0068, vein, h)
            for q in ((6, 20), (9, 17), (11, 15)):              # cross veins
                (x0, y0), (x1, y1) = pts[q[0]], pts[q[1]]
                f = .72
                a_, b_ = (root[0] + (x0 - root[0]) * f, root[1] + (y0 - root[1]) * f), (root[0] + (x1 - root[0]) * f, root[1] + (y1 - root[1]) * f)
                st.tube("vein", [(*a_, .05), ((a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2, .056), (*b_, .05)], .0055, vein, h)
            if live:
                for f in range(0, ctx.frames + 3, 3):
                    t = f / ctx.fps
                    h.rotation_euler = (0, s * (-.10 + .07 * math.sin(t * 1.8 + front)), s * .03 * math.sin(t * 1.1))
                    h.keyframe_insert("rotation_euler", frame=f)
    return e


def _wingmat():
    m = bpy.data.materials.get("cicadawing")
    if m:
        return m
    m, n, b = st.material("cicadawing")
    fc = n.add("ShaderNodeLayerWeight", {"Blend": .35}).outputs["Facing"]
    n.link(n.add("ShaderNodeMixShader", {0: n.math("ADD", .16, n.math("MULTIPLY", fc, .3)), 1: n.add("ShaderNodeBsdfTransparent", {"Color": (.86, .93, .90, 1)}).outputs[0], 2: n.add("ShaderNodeBsdfGlossy", {"Color": (.80, .92, .88, 1), "Roughness": .12}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def cicada_screen(ctx):
    """Two in the morning, a dark bedroom, rain on the window: one glowing screen with white words on black, and a faint insect hiding in the dark part. show=note: the message is already up and the insect glows out of the black."""
    note = ctx.p.get("show", "message") == "note"
    F, fps, r = ctx.frames, ctx.fps, random.Random(3301)
    st.world_color((.010, .013, .024), .4)
    wall, floor, desk = st.surface("roomwall", (.030, .036, .056), (.075, .090, .130), (.85, .97), 1.1, .25), gs._planks("roomfloor", (.040, .024, .016), (.130, .082, .054), .24), gs._wood("deskwood", (.070, .042, .025), (.215, .140, .086))
    st.box("floor", (18, 24, .1), (0, 0, -.05), floor, 0)
    st.box("wall", (14, .2, 8), (0, 5.6, 4), wall, 0)
    # window with a blurred city and running rain
    WX, WZ, WW, WH = -2.15, 3.35, 2.0, 2.3
    st.box("night", (WW, .04, WH), (WX, 5.47, WZ), st.glow("nightglass", (.018, .030, .070), 1.0), 0)
    for i in range(54):
        c = r.choice(((1, .62, .26), (1, .80, .50), (.55, .75, 1), (1, .30, .20)))
        q = dr.ball("citylight", r.uniform(.025, .075), st.glow("city%d" % int(c[1] * 100), c, 2.4), (WX + r.uniform(-.92, .92), 5.44, WZ - 1.05 + 1.1 * r.random() ** 1.5), None, 1, 14)
        q.scale.y = .1
    drop = dr.hide(dr.ball("raindrop", 1, dr.glass("dropglass", (.80, .90, 1), 1.2), (0, 0, 0), None, 1, 10))
    for i in range(80):
        x, z0, s, v = WX + r.uniform(-.95, .95), r.random(), r.uniform(.010, .024), r.uniform(.05, .32) if i % 3 == 0 else 0
        o = dr.copy(drop, (x, 5.42, WZ), (0, 0, 0), s)
        for f in range(0, F + 6, 6):
            u = (z0 + v * f / fps) % 1
            o.location.z, o.scale = WZ + WH * (.48 - .96 * u), (s, s * .5, s * (1.2 + 4 * v))
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    trim = _get("windowtrim", (.100, .105, .120), (.220, .230, .255), (.5, .7), 3, .2)
    for s in (-1, 1):
        st.box("trim", (.12, .14, WH + .24), (WX + s * (WW / 2 + .05), 5.42, WZ), trim, .02)
        st.box("trim", (WW + .24, .14, .12), (WX, 5.42, WZ + s * (WH / 2 + .05)), trim, .02)
    st.box("trim", (.06, .08, WH), (WX, 5.42, WZ), trim, .01)
    # desk and the big monitor
    DX, DY, top = 1.2, 1.9, 1.02
    st.box("desk", (4.2, 1.6, .10), (DX, DY, top - .05), desk, .02)
    for x in (-1.95, 1.95):
        st.box("deskleg", (.10, 1.4, top - .1), (DX + x, DY, (top - .1) / 2), desk, .01)
    blk = _get("plasticblack", (.010, .010, .012), (.030, .030, .034), (.35, .55), 3, .1)
    W, H, SZ, SY = 2.75, 1.72, top + 1.30, DY + .22
    st.box("monitor", (W + .12, .10, H + .12), (DX, SY + .06, SZ), blk, .03)
    st.box("stand", (.18, .10, .5), (DX, SY + .12, top + .28), blk, .02)
    st.box("foot", (.9, .45, .04), (DX, SY + .05, top + .02), blk, .02)
    st.box("screen", (W, .02, H), (DX, SY, SZ), st.glow("screenblack", (.0035, .004, .006), 1.0), 0)
    white = st.glow("messagewhite", (.86, .92, 1), 2.2)
    lines = ("Hello.", "We are looking for highly", "intelligent individuals.", "There is a message hidden", "in this image.")
    for i, tx in enumerate(lines):
        o = wow._text(tx, .150, white, (DX - W * .45, SY - .02, SZ + .62 - .20 * i - (.10 if i else 0) - (.10 if i > 2 else 0)), align="LEFT", extrude=.001)
        t0 = max(1, int((.15 + .55 * i) * fps))
        for f, s in (((0, 1),) if note else ((0, .0001), (t0, .0001), (t0 + 5, 1))):
            o.scale = (s, 1, 1)
            o.keyframe_insert("scale", frame=f)
    wow._text("3301", .19, white, (DX - W * .45, SY - .02, SZ - .68), align="LEFT", extrude=.001)
    faint = st.glow("faintgold", (.95, .52, .14), .0)          # the insect in the black, slowly showing itself
    em = faint.node_tree.nodes
    s_ = [n for n in em if "Strength" in n.inputs] or [n for n in em if "Emission Strength" in n.inputs]
    k_ = "Strength" if "Strength" in s_[0].inputs else "Emission Strength"
    for f, v in ((0, .25), (int(F * .4), 1.1), (F, 1.6)) if note else ((0, .02), (int(F * .45), .05), (F, .30)):
        s_[0].inputs[k_].default_value = v
        s_[0].inputs[k_].keyframe_insert("default_value", frame=f)
    _cicada(ctx, (DX + .88, SY - .02, SZ - .22), (math.pi / 2, 0, 0), .44, faint, st.glow("wingnone", (.10, .06, .02), .02), faint, live=False).scale = (.44, .44, .03)
    # keyboard, mouse, mug, notes
    st.box("keyboard", (1.35, .42, .045), (DX - .1, DY - .46, top + .025), blk, .015)
    key = dr.hide(st.box("key", (.066, .066, .022), (0, 0, 0), _get("keycap", (.028, .030, .036), (.075, .080, .092), (.5, .7), 4, .1), .006))
    lit = dr.hide(st.box("keylit", (.066, .066, .022), (0, 0, 0), st.glow("keylit", (.16, .55, .90), .7), .006))
    for i in range(15):
        for j in range(4):
            dr.copy(lit if (i * 7 + j * 3) % 11 == 0 else key, (DX - .74 + i * .0915, DY - .60 + j * .092, top + .058), (0, 0, 0), 1)
    st.box("mouse", (.13, .22, .055), (DX + .90, DY - .44, top + .03), blk, .025)
    st.lathe("mug", [(0, 0), (.095, 0), (.10, .02), (.10, .22), (.09, .22), (.088, .04), (0, .03)], _get("mugred", (.22, .025, .020), (.42, .070, .055), (.12, .25), 3, .05), 32).location = (DX + 1.45, DY - .30, top)
    st.tube("mughandle", [(DX + 1.545, DY - .30, top + .17), (DX + 1.63, DY - .30, top + .12), (DX + 1.545, DY - .30, top + .05)], .014, _get("mugred", (.22, .025, .020), (.42, .070, .055), (.12, .25), 3, .05))
    page, ink = _get("armyform", (.58, .54, .43), (.80, .76, .64), (.85, .97), 3, .1), _get("formink", (.016, .018, .040), (.045, .050, .095), (.7, .9))
    for i in range(5):
        e = st.empty("sheet", (DX - 1.55 + .16 * (i % 2), DY - .32 + .12 * i, top + .004 + .003 * i))
        e.rotation_euler = (0, 0, .5 * math.sin(i * 2.7))
        st.box("sheetpaper", (.36, .48, .003), (0, 0, 0), page, 0, parent=e)
        for q in range(6):
            st.box("scribble", (r.uniform(.14, .28), .010, .002), (-.02, .17 - q * .062, .003), ink, 0, parent=e)
    # chair, shelf, poster-less wall with sticky notes and red thread
    ch = _get("chaircloth", (.020, .026, .040), (.060, .075, .105), (.85, .97), 6, .5, 26)
    st.box("chairback", (.82, .14, 1.0), (DX + 1.95, DY - 1.2, 1.35), ch, .06, (0, 0, -.7))
    st.box("chairseat", (.82, .78, .14), (DX + 1.72, DY - 1.0, .72), ch, .06, (0, 0, -.7))
    st.tube("chairpost", [(DX + 1.72, DY - 1.0, .08), (DX + 1.72, DY - 1.0, .4), (DX + 1.72, DY - 1.0, .68)], .04, blk)
    for i in range(5):
        a = TAU * i / 5
        st.tube("chairfoot", [(DX + 1.72, DY - 1.0, .13), (DX + 1.72 + .2 * math.cos(a), DY - 1.0 + .2 * math.sin(a), .10), (DX + 1.72 + .38 * math.cos(a), DY - 1.0 + .38 * math.sin(a), .06)], .025, blk)
    notes = [st.surface("sticky%d" % i, a, b_, (.8, .95), 3, .1) for i, (a, b_) in enumerate((((.50, .40, .08), (.72, .60, .18)), ((.44, .16, .20), (.66, .30, .34)), ((.12, .34, .42), (.24, .52, .62))))]
    P = []
    for i in range(16):
        x, z = -.2 + 1.2 * (i % 4) + r.uniform(-.25, .25), 4.0 + .42 * (i // 4) + r.uniform(-.10, .10)
        P.append((x, 5.44, z))
        st.box("sticky", (.26, .012, .26), (x, 5.47, z), notes[i % 3] if i % 4 else page, 0, (0, .12 * math.sin(i * 3), 0))
        dr.ball("pin", .022, _get("wellred", (.24, .020, .016), (.46, .050, .040), (.4, .6), 4, .3), (x, 5.44, z + .09), None, 1, 10)
    for i in range(0, 14, 2):
        a, b_ = Vector(P[i]), Vector(P[(i * 5 + 3) % 16])
        st.tube("thread", [tuple(a + Vector((0, 0, .09))), tuple((a + b_) / 2 + Vector((0, 0, .05))), tuple(b_ + Vector((0, 0, .09)))], .006, _get("wellred", (.24, .020, .016), (.46, .050, .040), (.4, .6), 4, .3))
    q = st.light("AREA", (DX, SY - .25, SZ), (DX - .6, -3, .5), 95, (.62, .76, 1), 2.0)
    q.visible_glossy = q.visible_camera = False
    st.lathe("lampshade", [(.07, .26), (.09, .26), (.27, 0), (.25, 0), (.07, .23)], _get("lampgreen", (.010, .060, .036), (.030, .130, .080), (.15, .3), 3, .1), 36).location = (DX - 1.75, DY + .35, top + .62)
    st.tube("lampstem", [(DX - 1.75, DY + .35, top), (DX - 1.78, DY + .40, top + .4), (DX - 1.75, DY + .35, top + .84)], .018, blk)
    q = st.light("POINT", (DX - 1.75, DY + .30, top + .60), (0, 0, 0), 26, (1, .66, .32), .10)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.8, -4.4, 4.4), (.2, .4, .8), 110, (.72, .80, 1), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -2.2, 4.6), (1.2, 2.2, 1.4), 120, (.46, .56, 1), 2.6).visible_glossy = False
    st.light("AREA", (.8, 3.4, 5.6), (1.4, 5.5, 3.6), 60, (.70, .80, 1), 1.6).visible_glossy = False
    st.camera((-.5, -7.6, 2.3), (.35, 1.7, 2.30), ctx.move, ctx.amount, F, 27, (1.2, 2.0, 2.2), 5)
    st.grade(bloom=.6, threshold=.95, exposure=.24)


def cicada_dark(ctx):
    """Inside the picture: a wall of black tiles turns over, tile by tile, and a golden cicada as big as a door is waiting behind it."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(17)
    st.world_color((.006, .008, .014), .4)
    fl, n, b = st.material("mirrorfloor")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.060, .078, .112, 1), .16
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 1.2, "Detail": 8}).outputs[0]
    n.link(n.add("ShaderNodeMapRange", {"Value": a, "To Min": .16, "To Max": .46}).outputs[0], b.inputs["Roughness"])
    st.box("floor", (26, 26, .1), (0, 5, -.05), fl, 0)
    for i in range(-9, 11):                                   # thin glowing grid in the floor
        st.box("gridline", (.012, 26, .004), (i * 1.2, 5, .003), st.glow("gridblue", (.05, .22, .42), .55), 0)
    for j in range(20):
        st.box("gridline", (26, .012, .004), (0, -6 + j * 1.2, .003), st.glow("gridblue", (.05, .22, .42), .55), 0)
    CX, CZ, Y = 1.45, 3.35, 4.2
    face, edge, bk = _get("tileface", (.010, .012, .018), (.034, .040, .056), (.18, .34), 2, .1), st.glow("tileedge", (.06, .30, .55), .8), _get("tileback", (.050, .034, .012), (.150, .105, .040), (.25, .4), 3, .2, metallic=.8)
    tile = dr.hide(st.box("tile", (.52, .05, .52), (0, 0, 0), face, .012))
    back = dr.hide(st.box("tilerear", (.50, .012, .50), (0, 0, 0), bk, 0))
    glyph = [st.glow("glyph%d" % i, c, 1.5) for i, c in enumerate(((.25, .80, 1), (1, .72, .28)))]
    for i in range(15):
        for j in range(13):
            x, z = CX - 3.92 + i * .56, .30 + j * .56
            d = math.hypot((x - CX) / .92, z - CZ)
            open_ = d < 2.15
            e = st.empty("tilehinge", (x, Y, z))
            for o in (dr.copy(tile, (0, 0, 0), (0, 0, 0), 1), dr.copy(back, (0, .034, 0), (0, 0, 0), 1)):
                o.parent = e
            if (i * 5 + j * 3) % 7 == 0 and not open_:
                wow._text(r.choice("0123456789ABCDEF"), .26, glyph[(i + j) % 5 == 0], (0, -.032, 0), parent=e)
            if open_:
                t0 = .15 + .75 * d + .25 * r.random()
                for f in range(0, F + 3, 3):
                    u = st.smooth((f / fps - t0) / .8)
                    e.rotation_euler = (0, 0, u * math.pi * .5)
                    e.scale = (1 - .985 * st.smooth((u - .55) / .45),) * 3
                    e.keyframe_insert("rotation_euler", frame=f)
                    e.keyframe_insert("scale", frame=f)
    gold, gv = _get("cicadagold", (.42, .24, .045), (.82, .56, .16), (.16, .30), 5, .4, metallic=1), st.glow("goldvein", (1, .62, .18), 1.8)
    c = _cicada(ctx, (CX, Y + 1.1, CZ - .05), (math.pi / 2, 0, 0), 1.62, gold, _wingmat(), gv)
    for f in range(0, F + 4, 4):
        t = f / fps
        c.rotation_euler = (math.pi / 2 + .06 * math.sin(t * .8), 0, .05 * math.sin(t * .6))
        c.keyframe_insert("rotation_euler", frame=f)
    m, n, b = st.material("niche")
    d = n.add("ShaderNodeVectorMath", {0: n.add("ShaderNodeTexCoord").outputs["Generated"], 1: (.5, .5, .5)}, operation="DISTANCE").outputs["Value"]
    n.link(n.add("ShaderNodeEmission", {"Color": n.ramp(d, [(.0, (.60, .30, .07)), (.22, (.21, .085, .02)), (.50, (.012, .010, .016))]), "Strength": .9}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    st.box("nicheback", (9.5, .05, 9.5), (CX, Y + 2.4, CZ), m, 0)
    for s in (-1, 1):
        st.light("AREA", (CX + s * 2.4, Y + .1, CZ + 1.8), (CX, Y + 1.1, CZ), 170, (1, .80, .46), 1.2).visible_glossy = True
    q = st.light("AREA", (CX, Y + .4, CZ), (-.6, -2.4, .6), 210, (1, .72, .36), 2.0)
    q.visible_camera = q.visible_glossy = False
    q = st.light("SPOT", (-1.0, 1.6, 6.4), (-.9, .4, 0), 900, (.52, .74, 1), 1.2)
    q.data.spot_size, q.data.spot_blend = .95, 1.0
    q.visible_glossy = False
    st.motes(90, ((-3, 5.5), (-1, 7), (.3, 6)), .008, st.glow("golddust", (1, .80, .40), 2.4), F, (.03, 0, .10), 5)
    st.light("AREA", (-3.6, -4.6, 4.4), (-.4, -.6, .8), 150, (.90, .92, 1), 2.2).visible_glossy = False
    st.light("AREA", (4.4, -3.2, 4.8), (1, 1.6, .8), 170, (.36, .60, 1), 2.6).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.55), ctx.move, ctx.amount, F, 29, (1.4, 4.6, 3.2), 6)
    st.grade(bloom=.75, threshold=.9, exposure=.12)


def _puzzlecode(parent, loc, size, dark, seed=1, n=25):
    """A square of black and white blocks in the style of a phone code. Random: it does not scan to anything."""
    r = random.Random(seed)
    v, f = [], []
    k = size / n

    def cell(i, j):
        a = len(v)
        x, z = loc[0] - size / 2 + i * k, loc[2] - size / 2 + j * k
        v.extend(((x, loc[1], z), (x + k, loc[1], z), (x + k, loc[1], z + k), (x, loc[1], z + k)))
        f.append((a, a + 1, a + 2, a + 3))
    for i in range(n):
        for j in range(n):
            corner = [(i, j), (i, n - 1 - j), (n - 1 - i, n - 1 - j)]
            hit = None
            for p, q in corner:
                if p < 8 and q < 8:
                    hit = (p < 7 and q < 7) and (p in (0, 6) or q in (0, 6) or (2 <= p <= 4 and 2 <= q <= 4))
            if hit if hit is not None else r.random() < .48:
                cell(i, j)
    return st.mesh_obj("codeblocks", v, f, dark, False, parent)


def cicada_lamp(ctx):
    """A rainy city street at night: taped to a lamp post, a paper sign with a cicada and a square code. Wet cobbles, neon in the puddles."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(52)
    st.world_color((.012, .016, .030), .55)
    m, n, b = st.material("wetstreet")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    vo = n.add("ShaderNodeTexVoronoi", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (3.2, 4.6, 1)}).outputs[0], "Scale": 1.0, "Randomness": .55}, feature="DISTANCE_TO_EDGE").outputs["Distance"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .55, "Detail": 8, "Roughness": .6}).outputs[0]
    gap = n.add("ShaderNodeMapRange", {"Value": vo, "From Min": .02, "From Max": .10}).outputs[0]
    pud = n.add("ShaderNodeMapRange", {"Value": a, "From Min": .50, "From Max": .60}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: gap, 6: (.010, .010, .012, 1), 7: n.ramp(a, [(.35, (.042, .044, .052)), (.65, (.115, .118, .130))])}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": pud, "To Min": .30, "To Max": .035}).outputs[0], b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": n.math("MULTIPLY", gap, n.math("SUBTRACT", 1, pud)), "Strength": .55, "Distance": .05}).outputs[0], b.inputs["Normal"])
    st.box("street", (40, 60, .1), (0, 22, -.05), m, 0)
    # houses down both sides, windows lit here and there
    brick = [dr.blocks("nightbrick%d" % i, a_, b_, (.05, .045, .04), (2.6, 2.6, 2.6), 1.0, .6, (.7, .9)) for i, (a_, b_) in enumerate((((.080, .034, .026), (.190, .090, .068)), ((.055, .058, .066), (.150, .155, .170)), ((.095, .072, .046), (.225, .180, .125))))]
    stone, dark = _get("sillstone", (.120, .115, .105), (.270, .260, .240), (.7, .9), 2, .4), _get("cabinglass", (.020, .026, .032), (.050, .062, .072), (.05, .12), 2, .02)
    glows = [st.glow("window%d" % i, c, s) for i, (c, s) in enumerate((((1, .66, .30), 1.8), ((1, .80, .50), 1.4), ((.60, .75, 1), 1.0)))]
    for side, x0 in ((-1, -4.7), (1, 6.1)):
        y = 2.5
        i = 0
        while y < 44:
            w, h = r.uniform(4.2, 6.5), r.uniform(7.5, 12)
            st.box("terrace", (5, w, h), (x0 + side * 2.5, y + w / 2, h / 2), brick[(i + (side > 0)) % 3], .02)
            st.box("cornice", (5.3, w, .30), (x0 + side * 2.5, y + w / 2, h), stone, .03)
            for lv in range(int((h - 1) / 2.4)):
                for q in range(3):
                    yy, zz = y + w * (q + .5) / 3, 1.7 + lv * 2.4
                    st.box("sill", (.16, 1.0, .10), (x0 - side * .04, yy, zz - .72), stone, .01)
                    st.box("windowpane", (.06, .82, 1.3), (x0 - side * .012, yy, zz), glows[r.randrange(3)] if r.random() < .34 else dark, 0)
                    st.box("sash", (.08, .82, .05), (x0 - side * .03, yy, zz), stone, 0)
            y += w
            i += 1
    # neon and far lights
    for x, y, z, c, tx in ((-4.60, 9.0, 3.3, (1, .12, .30), "BAR"), (5.98, 13.0, 3.6, (.15, .80, 1), "HOTEL")):
        wow._text(tx, .85, st.glow("neon" + tx, c, 5), (x - (.02 if x > 0 else -.02), y, z), (math.pi / 2, 0, math.pi / 2 if x < 0 else -math.pi / 2), extrude=.03)
        q = st.light("POINT", (x + (.8 if x < 0 else -.8), y, z), (0, 0, 0), 90, c, .5)
        q.visible_camera = q.visible_glossy = False
    # lamp post with the sign
    iron = _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4)

    def lamp(x, y, power):
        st.lathe("lampbase", [(.24, 0), (.24, .12), (.17, .22), (.15, .75), (.18, .80), (.10, .90), (.085, 1.2), (.065, 4.1), (.10, 4.15), (0, 4.2)], iron, 28).location = (x, y, 0)
        st.lathe("lantern", [(0, 1.02), (.05, .92), (.34, .74), (.31, .70), (0, .72)], iron, 6).location = (x, y, 4.1)
        st.lathe("lanternglass", [(0, .70), (.28, .69), (.16, .06), (0, .05)], st.glow("lanternlight", (1, .74, .36), 6), 6).location = (x, y, 4.1)
        q = st.light("POINT", (x, y - .1, 4.4), (0, 0, 0), power, (1, .72, .38), .25)
        q.visible_camera = q.visible_glossy = False
    PX, PY = 1.55, 1.7
    lamp(PX, PY, 420)
    for i, (x, y) in enumerate(((-3.3, 10), (4.7, 17), (-3.3, 25), (4.7, 33))):
        lamp(x, y, 260)
    e = st.empty("sign", (PX, PY - .16, 2.38))
    e.scale = (1.25,) * 3
    paper = _get("wetpaper", (.52, .50, .44), (.72, .70, .63), (.5, .8), 3, .2)
    N, M_ = 14, 20
    bend = lambda x: .10 * x * x
    v = [(-.52 + 1.04 * i / N, bend(-.52 + 1.04 * i / N) + (.05 * max(0, .15 - j / M_) * (i / N)), -.74 + 1.48 * j / M_) for j in range(M_ + 1) for i in range(N + 1)]
    st.mesh_obj("poster", v, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(M_) for i in range(N)], paper, True, e)
    ink = _get("posterink", (.006, .006, .008), (.018, .018, .022), (.6, .8))
    _cicada(ctx, (0, -.012, .36), (math.pi / 2, 0, 0), .30, ink, paper, ink, e, False).scale = (.30, .30, .05)
    _puzzlecode(e, (0, -.010, -.36), .56, ink, 11)
    tape = _get("ducttape", (.18, .19, .20), (.36, .37, .39), (.25, .45), 4, .3)
    for z in (.72, -.72):
        st.box("tape", (1.24, .016, .11), (0, -.004, z), tape, .003, parent=e)
    # rain: fine streaks, ripples in the puddles
    streak = dr.hide(st.box("rain", (.0045, .0045, .30), (0, 0, 0), st.glow("rainglow", (.62, .74, .92), .55), 0))
    for i in range(330):
        x, y, z0, v_ = r.uniform(-4.5, 6), r.uniform(-3.5, 16), r.random(), r.uniform(6.5, 8.5)
        if abs(x + .6) < 1.0 and y < -2.2:
            continue
        o = dr.copy(streak, (x, y, 0), (.05, .04, 0), r.uniform(.7, 1.3) * (1 + max(0, y) * .05))
        o.visible_shadow = False
        H, ph = 8.0, z0 * 8.0 / v_
        P = H / v_
        t = -ph
        while t < F / fps + P:
            for u, z in ((0, H), (.999, 0)):
                o.location = (x - .3 * u, y, z)
                o.keyframe_insert("location", frame=(t + P * u) * fps)
            t += P
    ring = dr.hide(st.lathe("ripple", [(.94, 0), (.97, .02), (1.0, 0)], st.glow("ripplelight", (.50, .60, .78), .35), 24))
    for i in range(46):
        x, y, ph = r.uniform(-4, 5.4), r.uniform(-3.4, 8), r.random()
        o = dr.copy(ring, (x, y, .006), (0, 0, 0), .01)
        for f in range(0, F + 2, 2):
            u = (f / fps * 1.5 + ph) % 1
            o.scale = (.03 + .20 * u, .03 + .20 * u, .25 * (1 - u))
            o.keyframe_insert("scale", frame=f)
    car = _get("carpaint", (.012, .018, .030), (.030, .042, .066), (.08, .2), 2, .02)
    for x, y in ((4.6, 7.5), (-3.7, 15.5)):
        st.box("carlower", (1.7, 4.0, .62), (x, y, .62), car, .18)
        st.box("carcabin", (1.45, 2.1, .60), (x, y + .15, 1.16), dark, .20)
        for s in (-1, 1):
            st.box("tail", (.30, .05, .12), (x + s * .6, y - 2.01, .74), st.glow("taillight", (1, .06, .03), 4), .01)
            for q in (-1.25, 1.25):
                w = st.lathe("tyre", [(0, -.10), (.30, -.10), (.32, 0), (.30, .10), (0, .10)], _black(), 28)
                w.location, w.rotation_euler = (x + s * .80, y + q, .32), (0, math.pi / 2, 0)
    st.light("AREA", (-3.6, -4.8, 4.8), (.8, 1.0, 1.6), 260, (1, .84, .66), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -3.6, 5.2), (1.2, 1.5, 1.6), 260, (.46, .60, 1), 2.8).visible_glossy = False
    st.camera((-.5, -8.0, 2.0), (.25, 1.7, 2.50), ctx.move, ctx.amount, F, 29, (1.5, 1.6, 2.4), 5)
    st.grade((.050, .060, .100), 14, 55, .45, .75, .9, .16)


def cicada_world(ctx):
    """The hunt goes worldwide: a dark glass globe hangs in a black room, city lights on it, and glowing pins light up one after another, joined by threads of light."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(8)
    st.world_stars(.5, (.002, .003, .008))
    fl, n, b = st.material("mirrorfloor")
    b.inputs["Base Color"].default_value = (.060, .078, .112, 1)
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 1.2, "Detail": 8}).outputs[0]
    n.link(n.add("ShaderNodeMapRange", {"Value": a, "To Min": .16, "To Max": .46}).outputs[0], b.inputs["Roughness"])
    st.box("floor", (40, 40, .1), (0, 12, -.05), fl, 0)
    C, R = Vector((1.55, 4.4, 3.65)), 2.15
    G = st.empty("worldglobe", tuple(C))
    m, n, b = st.material("nightglobe")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    land = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .62, "Detail": 12, "Roughness": .56}).outputs[0]
    isl = n.add("ShaderNodeMapRange", {"Value": land, "From Min": .515, "From Max": .528}).outputs[0]
    edge = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": land, "From Min": .505, "From Max": .521}).outputs[0], n.add("ShaderNodeMapRange", {"Value": land, "From Min": .540, "From Max": .521}).outputs[0])
    n.link(n.add("ShaderNodeMix", {0: isl, 6: (.004, .012, .030, 1), 7: (.018, .040, .062, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .22
    town = n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 13.0}).outputs["Distance"]
    crowd = n.add("ShaderNodeMapRange", {"Value": n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 2.4, "Detail": 4}).outputs[0], "From Min": .48, "From Max": .64}).outputs[0]
    li = n.math("MULTIPLY", n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": town, "From Min": .16, "From Max": .02}).outputs[0], crowd), isl)
    n.link(n.add("ShaderNodeMix", {0: li, 6: (.05, .35, .62, 1), 7: (1, .66, .28, 1)}, data_type="RGBA").outputs[2], b.inputs["Emission Color"])
    n.link(n.math("ADD", n.math("MULTIPLY", edge, .55), n.math("MULTIPLY", li, 4.0)), b.inputs["Emission Strength"])
    dr.ball("globeball", R, m, (0, 0, 0), G, 1, 150)
    from scenes_glass import _halo
    dr.ball("globeair", R * 1.03, _halo("globehalo", (.16, .50, 1.0), 1.0), (0, 0, 0), G, 1, 100).visible_shadow = False
    ringm = st.glow("ringblue", (.10, .45, .80), .9)
    for k in range(1, 6):                                    # lines of latitude and longitude, thin as hair
        z = R * 1.006 * math.cos(math.pi * k / 6)
        q = R * 1.006 * math.sin(math.pi * k / 6)
        st.tube("parallel", [(q * math.cos(TAU * i / 60), q * math.sin(TAU * i / 60), z) for i in range(61)], .0035, ringm, G)
    for k in range(6):
        a = math.pi * k / 6
        st.tube("meridian", [(R * 1.006 * math.sin(TAU * i / 60) * math.cos(a), R * 1.006 * math.sin(TAU * i / 60) * math.sin(a), R * 1.006 * math.cos(TAU * i / 60)) for i in range(61)], .0035, ringm, G)
    pin, arc = st.glow("pingold", (1, .62, .18), 9), st.glow("arcgold", (1, .60, .22), 2.6)
    spots = []
    for lon, lat in ((-1.95, .55), (-1.25, .85), (-1.55, .12), (-.75, .35), (-2.45, -.10), (-1.05, -.45), (-1.85, -.60), (-.45, .75), (-2.55, .62), (-1.60, 1.05)):
        spots.append(Vector((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat))))
    for i, p in enumerate(spots):
        e = st.empty("pin", tuple(p * R), G)
        e.rotation_euler = p.to_track_quat("Z", "Y").to_euler()
        st.tube("pinstem", [(0, 0, 0), (0, 0, .13), (0, 0, .26)], .012, arc, e)
        dr.ball("pinhead", .060, pin, (0, 0, .30), e, 1, 18)
        st.lathe("pinring", [(.13, 0), (.145, .006), (.16, 0), (.145, -.004)], arc, 32, e).location = (0, 0, .015)
        t0 = max(1, int((.2 + .33 * i) * fps))
        for f, s in ((0, .0001), (t0, .0001), (t0 + 5, 1.25), (t0 + 9, 1)):
            e.scale = (s,) * 3
            e.keyframe_insert("scale", frame=f)
        if i:
            q0 = spots[i - 1]
            w = q0.angle(p)
            pts = [((q0 * math.sin(w * (1 - u)) + p * math.sin(w * u)) / math.sin(w)) * (R * (1.01 + .16 * w * math.sin(math.pi * u))) for u in [j / 30 for j in range(31)]]
            o = st.tube("arc", [tuple(q) for q in pts], .011, arc, G)
            for f, s in ((0, .0001), (t0, .0001), (t0 + 3, 1)):
                o.scale = (s,) * 3
                o.keyframe_insert("scale", frame=f)
    G.rotation_euler = (.10, 0, 0)
    for f in (0, F):
        G.rotation_euler = (.18, .06, -.10 + .055 * f / fps)
        G.keyframe_insert("rotation_euler", frame=f)
    brass = _get("lampbrass", (.33, .21, .06), (.60, .42, .15), (.2, .35), 5, .2, metallic=1)
    st.lathe("globefoot", [(0, .9), (.05, .9), (.06, .30), (.30, .22), (.80, .10), (.95, .04), (.98, 0), (0, 0)], brass, 60).location = (C.x, C.y, 0)
    st.tube("cradle", [(C.x + (R + .28) * math.sin(a), C.y, C.z - (R + .28) * math.cos(a)) for a in [-1.9 + 3.8 * i / 40 for i in range(41)]], .045, brass)
    st.tube("neckrod", [(C.x, C.y, .8), (C.x, C.y, 1.0), (C.x, C.y, C.z - R - .26)], .05, brass)
    # screens of drifting code far behind
    for i in range(11):
        x = -8 + i * 1.75
        for j in range(15):
            if r.random() < .75:
                wow._text("".join(r.choice("01") for _ in range(4)), .24, st.glow("farcode%d" % (j % 3), (.06, .42, .55), (.16, .30, .55)[j % 3]), (x, 13, .7 + j * .52), extrude=0)
    q = st.light("AREA", (C.x, C.y - 2.6, C.z), (-.6, -2.4, .6), 60, (.55, .75, 1), 2.0)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (C.x - 3.4, C.y - 3.4, C.z + 3.2), tuple(C), 210, (.70, .84, 1), 1.6).visible_glossy = False
    st.light("AREA", (-3.6, -4.6, 4.4), (-.4, -.8, .8), 160, (1, .90, .78), 2.2).visible_glossy = False
    st.light("AREA", (4.4, -3.2, 4.8), (1, 1.6, .8), 180, (.36, .60, 1), 2.6).visible_glossy = False
    q = st.light("SPOT", (-1.0, 1.6, 6.4), (-.9, .4, 0), 900, (.52, .74, 1), 1.2)
    q.data.spot_size, q.data.spot_blend = .95, 1.0
    q.visible_glossy = False
    st.motes(70, ((-3, 6), (-1, 8), (.3, 6)), .006, st.glow("bluedust", (.45, .75, 1), 2.0), F, (.03, 0, .04), 5)
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.55), ctx.move, ctx.amount, F, 29, (1.5, 3.2, 3.4), 6)
    st.grade(bloom=.75, threshold=.9, exposure=.14)


def cicada_door(ctx):
    """A stone hall with a towering black door carrying a golden cicada. Its two leaves slowly close on a blade of white light, and the message is over."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2)
    st.world_color((.012, .014, .022), .4)
    stone = dr.blocks("hallstone", (.050, .052, .060), (.150, .155, .170), (.030, .030, .034), (.72, .72, .72), 1.0, .5, (.6, .85))
    flag, n, b = st.material("polishedflag")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    bk = n.add("ShaderNodeTexBrick", {"Vector": co, "Scale": .55, "Mortar Size": .008, "Color1": (.030, .032, .040, 1), "Color2": (.052, .055, .066, 1), "Mortar": (.006, .006, .008, 1), "Brick Width": 1.0, "Row Height": 1.0})
    n.link(bk.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .20
    st.box("floor", (22, 22, .1), (0, 3, -.05), flag, 0)
    DX, DY, W, H = 1.35, 5.2, 3.3, 6.4
    for s in (-1, 1):
        st.box("wallside", (8, .9, 11), (DX + s * (W / 2 + 4), DY + .45, 5.5), stone, .02)
    st.box("walltop", (W + .02, .9, 4), (DX, DY + .45, H + 2), stone, .02)
    dark, gold = _get("doorblack", (.010, .010, .013), (.036, .037, .044), (.25, .45), 3, .3, 18, metallic=.5), _get("cicadagold", (.42, .24, .045), (.82, .56, .16), (.16, .30), 5, .4, metallic=1)
    for j in range(3):                                       # stepped surround
        w = W / 2 + .12 + .20 * j
        for s in (-1, 1):
            st.box("jamb", (.22, .24, H + .2 + .2 * j), (DX + s * w, DY - .02 - .10 * (2 - j), (H + .2 + .2 * j) / 2), stone, .02)
        st.box("lintel", (2 * w + .22, .24, .22), (DX, DY - .02 - .10 * (2 - j), H + .20 + .2 * j), stone, .02)
    white = st.glow("beyond", (.92, .96, 1), 7.5)
    st.box("light", (W, .05, H), (DX, DY + 1.6, H / 2), white, 0)
    q = st.light("AREA", (DX, DY + .9, 3.0), (DX - 1.2, -3.0, .4), 1600, (.86, .92, 1), 1.0)
    q.data.shape, q.data.size, q.data.size_y = "RECTANGLE", .7, 5.5
    q.visible_camera = q.visible_glossy = False
    hall = []
    for s in (-1, 1):
        e = st.empty("leaf", (DX + s * W / 2, DY + .25, 0))
        st.box("doorleaf", (W / 2, .16, H), (-s * W / 4, 0, H / 2), dark, .02, parent=e)
        for z in (.55, 1.75, 4.75, 5.85):
            st.box("panel", (W / 2 - .34, .05, .86 if z in (.55, 1.75) else .80), (-s * W / 4, -.09, z), dark, .03, parent=e)
        for z in (1.18, 4.25, 5.30):
            st.box("band", (W / 2 - .04, .035, .07), (-s * W / 4, -.09, z), gold, .005, parent=e)
        for i in range(12):
            dr.ball("stud", .040, gold, (-s * (W / 2 - .10), -.09, .30 + i * .53), e, .6, 14)
        st.lathe("knocker", [(.13, -.018), (.16, -.018), (.16, .018), (.13, .018), (.13, -.018)], gold, 32, e).location = (-s * (W / 2 - .36), -.13, 1.75)
        e.children[-1].rotation_euler = (math.pi / 2, 0, 0)
        # half of the insect on each leaf
        c = _cicada(ctx, (-s * W / 2, -.10, 3.10), (math.pi / 2, 0, 0), 1.15, gold, _get("doorwing", (.120, .070, .018), (.300, .190, .060), (.25, .4), 4, .3, metallic=.9), gold, e, False)
        c.scale = (1.15, 1.15, .26)
        for o in list(c.children_recursive):
            if o.type != "MESH" and o.type != "CURVE":
                continue
            nm = o.name.split(".")[0]
            if nm in ("insect",):
                continue
            p = o.parent if o.parent is not c else o
            loc = sum((Vector(q_) for q_ in o.bound_box), Vector()) / 8 + (o.location if p is o else Vector())
            if loc.x * -s < 0:
                hall.append(o)
        body = next(o for o in c.children if o.name.startswith("insect"))
        me = body.data                                       # keep only this side's half of the body
        keep = [p.index for p in me.polygons if (p.center.x * -s) >= -.012]
        v2 = [tuple(v.co) for v in me.vertices]
        half = st.mesh_obj("halfbody", v2, [tuple(me.polygons[i].vertices) for i in keep], gold, True, c)
        half.rotation_euler, half.scale = body.rotation_euler, body.scale
        hall.append(body)
        for f in range(0, F + 3, 3):
            u = st.smooth(f / max(1, F) * 1.12)
            e.rotation_euler = (0, 0, s * (.62 - .545 * u))
            e.keyframe_insert("rotation_euler", frame=f)
    for o in hall:
        bpy.data.objects.remove(o, do_unlink=True)
    # steps, columns, torches
    for i in range(3):
        st.box("step", (W + 2.6 - .5 * i, .5, .16), (DX, DY - 1.55 + .45 * i, .08 + .16 * i), stone, .02)
    for x in (DX - 3.55, DX + 3.55):
        st.lathe("column", [(.52, 0), (.52, .25), (.42, .35), (.36, .55), (.32, 8.5), (.45, 8.7), (.5, 9), (0, 9)], stone, 40).location = (x, 4.0, 0)
        st.lathe("sconce", [(0, -.22), (.05, -.20), (.13, .0), (.15, .06), (.12, .06), (0, .0)], gold, 24).location = (x, 3.50, 2.9)
        dr.flame(ctx, (x, 3.50, 2.92), .30, 90, None, int(x * 3))
    wow._text("3301", .42, gold, (DX, DY - .28, H + .86), extrude=.02)
    st.motes(110, ((-3, 5), (-2, 6), (.2, 5)), .007, st.glow("whitemote", (.86, .92, 1), 3.0), F, (-.03, -.08, .02), 5)
    st.light("AREA", (-3.6, -4.6, 4.4), (-.2, .4, 1.4), 190, (1, .84, .64), 2.2).visible_glossy = False
    st.light("AREA", (4.4, -3.2, 5.4), (1.2, 4.6, 2.6), 260, (.46, .62, 1), 2.6).visible_glossy = False
    st.light("AREA", (-1.4, .4, 6.0), (DX, DY, 3.2), 620, (1, .82, .56), 1.6).visible_glossy = False
    st.camera((-.5, -8.0, 2.0), (.25, 1.7, 2.75), ctx.move, ctx.amount, F, 28, (1.4, 5.0, 3.0), 6)
    st.grade(bloom=.8, threshold=.9, exposure=.18)


ALL = (cicada_screen, cicada_dark, cicada_lamp, cicada_world, cicada_door)
NIGHT = ((1, .88, .74), (.44, .60, 1), .95)
SETS = {
    "cicada_screen": dict(hero=(1.2, 2.0, 2.2), at=(-1.25, -1.9, 0), scale=.80, yaw=30, look=(1.2, 2.0, 2.4), outfit="none", act="lean_in", cam=((-.5, -7.6, 2.3), (.35, 1.7, 2.30), 27), calm=.35, front=dict(at=(-.85, -2.6, 0), yaw=0), light=((.78, .84, 1), (.44, .54, 1), .95)),
    "cicada_dark": dict(hero=(1.4, 4.6, 3.2), at=(-1.15, -2.4, 0), scale=.80, yaw=28, look=(1.4, 4.6, 3.6), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.55), 29), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=NIGHT),
    "cicada_lamp": dict(hero=(1.5, 1.6, 2.4), at=(-1.15, -2.4, 0), scale=.80, yaw=28, look=(1.5, 1.6, 2.8), outfit="none", act="point", cam=((-.5, -8.0, 2.0), (.25, 1.7, 2.50), 29), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=NIGHT),
    "cicada_world": dict(hero=(1.5, 3.4, 3.4), at=(-1.15, -2.4, 0), scale=.80, yaw=28, look=(1.5, 3.4, 3.6), outfit="none", act="amazed", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.55), 29), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=NIGHT),
    "cicada_door": dict(hero=(1.4, 5.0, 3.0), at=(-1.15, -2.4, 0), scale=.80, yaw=28, look=(1.4, 5.0, 3.4), outfit="none", act="brace", cam=((-.5, -8.0, 2.0), (.25, 1.7, 2.75), 28), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=NIGHT),
}
