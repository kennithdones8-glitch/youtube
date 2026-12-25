"""The Wow! signal: the Big Ear telescope in Ohio, its 1977 control room, the printout, hydrogen."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import studio as st
from studio import TAU


def _text(body, size, mat, loc, rot=(math.pi / 2, 0, 0), parent=None, align="CENTER", spacing=1.0, extrude=0.0):
    cu = bpy.data.curves.new("text", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y, cu.space_line, cu.extrude = body, size, align, "CENTER", spacing, extrude
    cu.offset, cu.space_character = size * .014, 1.12
    cu.materials.append(mat)
    o = st.link(bpy.data.objects.new("text", cu), parent)
    o.location, o.rotation_euler = loc, rot
    return o


def _lattice(name, x0, x1, z1, back, mat, bays):
    """Open steel framework behind a reflector, as one mesh of thin struts."""
    v, f = [], []

    def bar(a, b, w=.030):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        p = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized() * w
        q = d.cross(p).normalized() * w
        k = len(v)
        v.extend([a + p, a + q, a - p, a - q, b + p, b + q, b - p, b - q])
        f.extend([(k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4, k + 4 + i) for i in range(4)])
    for i in range(bays + 1):
        x = x0 + (x1 - x0) * i / bays
        for lv in range(4):
            za, zb = z1 * lv / 4, z1 * (lv + 1) / 4
            ya, yb = back * (1 - lv / 4), back * (1 - (lv + 1) / 4)
            bar((x, ya, za), (x, yb, zb))
            bar((x, 0, za), (x, 0, zb))
            bar((x, 0, za), (x, ya, za))
            bar((x, 0, zb), (x, ya, za), .02)
            if i < bays:
                n = x0 + (x1 - x0) * (i + 1) / bays
                bar((x, ya, za), (n, ya, za))
                bar((x, ya, za), (n, yb, zb), .02)
    return st.mesh_obj(name, v, f, mat, False)


def big_ear(ctx):
    """Two enormous standing reflectors facing each other over an aluminium field. time=day/night, signal=yes sends a pulse down from the stars."""
    night, hit = ctx.p.get("time", "night") == "night", ctx.p.get("signal") == "yes"
    F, r = ctx.frames, random.Random(4)
    grass = st.surface("field", (.030, .055, .018), (.10, .16, .050), (.8, .95), .8, .8, 14)
    st.terrain("ground", 120, 200, lambda x, y: -.06 + .05 * st.fbm(x, y, 3, 4, 1) + max(0, math.hypot(x, y - 10) - 24) * .05, grass, (0, 20))
    alu = st.surface("plane", (.20, .23, .26), (.42, .46, .50), (.16, .34), 1.6, .15, 9, .85)
    st.box("groundplane", (17, 22, .06), (0, 9.5, .0), alu, 0)
    for i in range(12):
        st.box("seam", (17, .035, .012), (0, -1.0 + i * 1.9, .036), st.surface("seamdark", (.05, .05, .05), (.12, .12, .12)), 0)
    steel, mesh = st.surface("steelwork", (.22, .23, .24), (.48, .49, .50), (.35, .55), 5, .1, metallic=.6), st.surface("reflector", (.34, .36, .38), (.62, .64, .65), (.28, .45), 1.2, .15, 40, .7)
    # far side: the tall flat reflector, tipped back toward the sky
    flat = st.empty("flat", (0, 19.5, 0))
    flat.rotation_euler = (math.radians(-20), 0, 0)
    for i in range(14):
        st.box("panel", (1.17, .07, 8.6), (-7.95 + i * 1.223, -.06, 4.4), mesh, .012, parent=flat)
        for z in (.9, 2.4, 3.9, 5.4, 6.9, 8.4):
            st.box("rib", (1.18, .03, .05), (-7.95 + i * 1.223, -.11, z), steel, 0, parent=flat)
    _lattice("flatback", -8.6, 8.6, 8.4, 4.2, steel, 14).location = (0, 19.7, 0)
    # near side, on the right: the end of the curved reflector, seen from inside its sweep
    pts, seg = [], 30
    for i in range(seg + 1):
        t = -1 + 2 * i / seg
        pts.append((6.4 - 1.9 * t * t, 9.4 + t * 8.6))
    v = [(x, y, z) for x, y in pts for z in (0, 4.4)]
    st.mesh_obj("curved", v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(seg)], mesh).modifiers.new("t", "SOLIDIFY").thickness = .09
    for i in range(0, seg + 1, 2):
        x, y = pts[i]
        for a, b, w in (((x + .1, y, 0), (x + .1, y, 4.5), .05), ((x + .1, y, 4.3), (x + 2.6, y, 0), .045), ((x + .1, y, 2.6), (x + 1.35, y, 2.6), .03)):
            st.tube("strut", [a, tuple((p + q) / 2 for p, q in zip(a, b)), b], w, steel)
        if i:
            for z in (1.0, 2.0, 3.0, 4.0):
                st.tube("rail", [(pts[i - 2][0] - .05, pts[i - 2][1], z), (pts[i - 1][0] - .05, pts[i - 1][1], z), (x - .05, y, z)], .018, steel)
    # the two horns that do the listening, on their little hut
    st.box("hut", (2.5, 1.5, .85), (1.75, 5.2, .45), st.surface("hut", (.30, .27, .22), (.52, .48, .40), (.6, .85), 2, .3), .03)
    horn = st.surface("horn", (.45, .20, .07), (.78, .42, .18), (.28, .45), 3, .1, metallic=.7)
    for x in (1.2, 2.3):
        a, b, y0, y1, z = .16, .44, 5.3, 4.1, 1.35
        o = st.mesh_obj("horn", [(x - a, y0, z - a), (x + a, y0, z - a), (x + a, y0, z + a), (x - a, y0, z + a), (x - b, y1, z - b), (x + b, y1, z - b), (x + b, y1, z + b), (x - b, y1, z + b)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (0, 3, 2, 1)], horn, False)
        o.modifiers.new("t", "SOLIDIFY").thickness = .04
        st.box("hornfoot", (.3, .3, .3), (x, 5.2, 1.0), steel, .02)
        dr.ball("receiver", .06, st.glow("receiver", (1, .25, .10), 5), (x, 5.05, 1.62))
    # woods
    leaf = [st.surface("tree%d" % i, *c, (.8, .95), 1.2, .9, 5) for i, c in enumerate((((.010, .030, .010), (.040, .085, .025)), ((.016, .034, .010), (.060, .095, .028))))]
    kinds = [dr.hide(st.rock("tree", (1.3, 1.3, 1.7), leaf[i % 2], i, 4, .55)) for i in range(4)]
    for i in range(70):
        a = r.uniform(.12, math.pi - .12)
        d = r.uniform(27, 42)
        s = r.uniform(1.3, 2.6)
        dr.copy(kinds[i % 4], (d * math.cos(a), 6 + d * math.sin(a), 1.2 + (d - 24) * .05 + s * .6), (0, 0, r.uniform(0, 6)), s)
    for i in range(9):
        x, y = r.choice((-1, 1)) * r.uniform(1.8, 4.5), r.uniform(-4.0, -1.8)
        dr.tuft("grass", grass, 22, .30, .2, i).location = (x, y, 0)
    if night:
        st.world_stars(3.0, (.014, .022, .070))
        st.light("SUN", (-6, -5, 9), (0, 8, 0), 1.25, (.52, .68, 1), .03)
        st.light("SPOT", (-3.5, 2.5, .4), (-1, 19, 3.6), 9500, (1, .58, .26), .3, 1.1, .8)
        st.light("SPOT", (3.0, 1.0, .4), (9, 9, 2.4), 2600, (1, .58, .26), .3, 1.3, .8)
        st.light("SPOT", (4.5, 13, .4), (1, 19, 6), 5200, (.35, .62, 1), .3, 1.1, .8)
        st.light("AREA", (-2.5, -6, 4.5), (0, 0, .5), 140, (.60, .75, 1), 3).visible_glossy = False
        st.light("POINT", (1.75, 4.3, 1.2), (0, 0, 0), 30, (1, .62, .32), .3)
    else:
        st.world_sky(34, 200, .13, .75)
        st.light("SUN", (-7, -7, 8), (0, 8, 0), 3.6, (1, .90, .74), .02)
    if hit:
        ring = st.glow("pulse", (.45, .95, 1), 3.2)
        path = [Vector((-2.6, 30, 24)), Vector((0, 18.4, 3.4)), Vector((1.75, 5.0, 1.4))]
        for i in range(7):
            o = st.tube("pulse", [(math.cos(TAU * q / 24), math.sin(TAU * q / 24), 0) for q in range(25)], .035, ring)
            o.visible_shadow = False
            for f in range(0, F + 3, 3):
                u = (f / ctx.fps * .55 + i / 7) % 1
                leg = 0 if u < .62 else 1
                w = u / .62 if leg == 0 else (u - .62) / .38
                a, b = path[leg], path[leg + 1]
                o.location, o.rotation_euler = a.lerp(b, w), (b - a).to_track_quat("Z", "Y").to_euler()
                s = (1.9 if leg == 0 else 1.9 - 1.5 * w) * min(1, w * 5 if leg == 0 else 1)
                o.scale = (s, s, s)
                for c in ("location", "rotation_euler", "scale"):
                    o.keyframe_insert(c, frame=f)
    st.camera((-1.2, -8.6, 3.3), (.45, 7, 2.6), ctx.move, ctx.amount, F, 30, (0, 6, 3), 5)
    if night:
        st.grade((.010, .016, .036), 14, 60, .45, .55, 1.0, .45, .3)
    else:
        st.grade((.42, .58, .74), 18, 110, .35, .3, 1.3, .05, .6)


def radio_room(ctx):
    """The control room, 1977: racks, a computer console, a line printer chattering. signal=loud makes the trace leap."""
    loud, F, fps, r = ctx.p.get("signal", "loud") == "loud", ctx.frames, ctx.fps, random.Random(7)
    st.world_color((.020, .021, .026), 1)
    panel = st.surface("woodwall", (.090, .045, .020), (.24, .125, .058), (.38, .6), 1.6, .3, 16)
    for i in range(14):
        st.box("panelwall", (.96, .14, 7.5), (-6.4 + i * .98, 3.4, 3.75), panel, .015)
    lino = dr.blocks("tilefloor", (.10, .10, .085), (.24, .23, .19), (.05, .05, .045), size=.5, bump=.1, rough=(.18, .36))
    st.box("floor", (16, 16, .1), (0, -1, -.05), lino, 0)
    beige, grey, black = st.surface("beige", (.38, .34, .25), (.58, .53, .41), (.4, .6), 3, .12), st.surface("rackgrey", (.055, .065, .075), (.13, .145, .16), (.35, .55), 4, .15), st.surface("black", (.008, .008, .009), (.025, .025, .028), (.3, .5), 4, .1)
    lights = [st.glow("lamp%d" % i, c, 4) for i, c in enumerate(((1, .20, .08), (1, .68, .16), (.25, 1, .45), (.35, .75, 1)))]
    for q, x in enumerate((-2.9, -1.75, 3.05, 4.2)):
        st.box("rack", (1.08, .9, 4.3), (x, 2.7, 2.15), grey, .04)
        for lv in range(6):
            z = .55 + lv * .66
            st.box("unit", (.95, .06, .58), (x, 2.22, z), black if (lv + q) % 2 else beige, .015)
            for b in range(8):
                kind = (b + lv + q) % 4
                if (lv + q) % 3 == 0:
                    o = dr.ball("led", .028, lights[kind], (x - .38 + b * .108, 2.17, z + .10 * (1 if b % 2 else -1)), None, 1, 10)
                    ph = r.randrange(9)
                    for f in range(0, F + 1, 9):
                        o.hide_render = (f // 9 + ph) % (3 + kind) == 0
                        o.keyframe_insert("hide_render", frame=f)
                else:
                    st.lathe("knob", [(0, .05), (.040, .05), (.048, 0)], beige if (lv + q) % 2 else black, 16).location = (x - .38 + b * .108, 2.18, z)
                    bpy.context.scene.collection.objects[-1].rotation_euler = (math.pi / 2, 0, 0)
        if q % 2 == 0:  # tape reels
            for s in (-1, 1):
                e = st.empty("reel", (x + s * .24, 2.13, 3.62))
                w = st.lathe("reel", [(0, .03), (.20, .03), (.215, 0), (.20, -.03), (0, -.03)], beige, 32, e)
                w.rotation_euler = (math.pi / 2, 0, 0)
                for a in range(3):
                    st.box("spoke", (.05, .02, .15), (.11 * math.sin(TAU * a / 3), -.04, .11 * math.cos(TAU * a / 3)), black, .01, (0, TAU * a / 3, 0), e)
                st.key(e, "rotation_euler", 0, 0, 1)
                st.key(e, "rotation_euler", F, 3.2 * F / fps, 1)
    # the big trace: a strip of green light across a dark screen
    X, Z = .65, 3.15
    st.box("monitor", (2.55, .5, 1.95), (X, 2.9, Z), beige, .10)
    st.box("bezel", (2.28, .06, 1.68), (X, 2.63, Z), black, .05)
    face = st.glow("screen", (.010, .075, .045), .8)
    st.box("screen", (2.12, .03, 1.52), (X, 2.59, Z), face, .02)
    grid = st.glow("gridline", (.03, .24, .14), .8)
    for i in range(1, 8):
        st.box("grid", (.006, .006, 1.5), (X - 1.06 + i * .265, 2.565, Z), grid, 0)
    for i in range(1, 6):
        st.box("grid", (2.1, .006, .006), (X, 2.565, Z - .76 + i * .253), grid, 0)
    n, trace = 120, st.glow("trace", (.35, 1, .55), 5.0)
    cu = bpy.data.curves.new("trace", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", .013, 1
    s = cu.splines.new("POLY")
    s.points.add(n - 1)
    cu.materials.append(trace)
    st.link(bpy.data.objects.new("trace", cu)).visible_shadow = False
    for f in range(0, F + 2, 2):
        t = f / fps
        q = random.Random(f)
        up = st.smooth((t - .5) / .9) if loud else 0
        for i, p in enumerate(s.points):
            u = i / (n - 1)
            z = .045 * q.uniform(-1, 1) + up * 1.12 * math.exp(-((u - .50) / .085) ** 2)
            p.co = (X - 1.03 + 2.06 * u, 2.55, Z - .55 + z, 1)
            p.keyframe_insert("co", frame=f)
    gl = st.light("AREA", (X, 2.4, Z), (X - .3, -3, .8), 60, (.35, 1, .6), 1.6)
    gl.visible_glossy = False
    if loud:
        for f in range(0, F + 4, 4):
            gl.data.energy = 40 + 190 * st.smooth((f / fps - .5) / .9)
            gl.data.keyframe_insert("energy", frame=f)
    # console desk and the line printer
    st.box("desk", (2.7, 1.0, .10), (X, 1.7, 1.42), beige, .03)
    st.box("deskbody", (2.6, .85, 1.35), (X, 1.75, .70), grey, .03)
    slope = st.empty("slope", (X, 1.50, 1.50))
    slope.rotation_euler = (math.radians(24), 0, 0)
    st.box("keys", (2.2, .55, .10), (0, 0, .05), grey, .02, parent=slope)
    for a in range(18):
        for b in range(3):
            st.box("key", (.085, .10, .06), (-.98 + a * .115, -.17 + b * .15, .13), (beige, black, lights[(a // 6) % 4])[0 if (a * 5 + b) % 11 else 2], .015, parent=slope)
    P = (2.72, .55)
    st.box("printer", (1.35, .95, 1.25), (P[0], P[1] + .2, .63), beige, .07)
    st.box("printertop", (1.25, .55, .22), (P[0], P[1] + .35, 1.35), grey, .06)
    paper = st.surface("greenbar", (.72, .74, .66), (.86, .87, .80), (.8, .95), 2, .05)
    bar = st.surface("greenstripe", (.42, .62, .44), (.52, .72, .54), (.8, .95), 2, .05)
    e = st.empty("feed", (P[0], P[1] - .02, 1.30))
    for i in range(34):                                 # fan-fold paper climbing out and falling forward
        def at(k):
            u = k / 33
            a = u * 2.9
            return (-.42 * math.sin(a) - .05 * u, .50 * math.sin(a * .9) - max(0, u - .55) * 2.7)
        (y0, z0), (y1, z1) = at(i), at(i + 1)
        o = st.mesh_obj("sheet", [(-.52, y0, z0), (.52, y0, z0), (.52, y1, z1), (-.52, y1, z1)], [(0, 1, 2, 3)], bar if i % 2 else paper, False, e)
    for f in range(0, F + 2, 2):
        e.location = (P[0] + .006 * (f // 2 % 2), P[1] - .02, 1.30)
        e.keyframe_insert("location", frame=f)
    _text("OSU RADIO OBSERVATORY", .17, st.glow("sign", (1, .80, .50), .7), (X, 3.30, 4.62))
    st.lathe("clock", [(0, 0), (.36, 0), (.40, .05), (.38, .08), (0, .06)], beige, 40).location = (-1.15, 3.30, 5.15)
    bpy.context.scene.collection.objects[-1].rotation_euler = (math.pi / 2, 0, 0)
    for L, w, a in ((.20, .022, 5.2), (.29, .015, 1.7)):
        st.box("hand", (w, .01, L), (-1.15 + L / 2 * math.sin(a), 3.20, 5.15 + L / 2 * math.cos(a)), black, 0, (0, a, 0))
    st.light("AREA", (-3.0, -4.2, 6), (0, 1, 1.4), 330, (1, .84, .62), 2.2).visible_glossy = False
    st.light("AREA", (4.8, -.5, 5.5), (1.6, 1.4, 1.6), 260, (1, .80, .55), 1.6).visible_glossy = False
    st.camera((-.4, -7.3, 2.2), (.1, 1, 2.05), ctx.move, ctx.amount, F, 32, (.6, 2.0, 2.4), 4)
    st.grade(bloom=.5, threshold=1.0, exposure=.25)


def printout(ctx):
    """The strip of paper itself, larger than Milo: a sea of small numbers, six characters circled in red, and one word."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1977)
    st.world_color((.030, .028, .026), 1)
    wood = st.surface("deskwood", (.080, .036, .016), (.23, .115, .052), (.26, .45), 1.1, .35, 11)
    st.box("desk", (26, 26, .2), (0, 4, -.10), wood, 0)
    st.box("backwall", (26, .2, 14), (0, 9, 7), st.surface("room", (.035, .040, .050), (.075, .082, .098), (.8, .95), 1, .2), 0)
    root = st.empty("paper", (.35, 1.9, .10))
    root.rotation_euler = (math.radians(-16), 0, math.radians(-2))
    paper, bar = st.surface("listing", (.70, .69, .61), (.84, .83, .75), (.8, .95), 1.5, .08), st.surface("listingbar", (.52, .66, .53), (.62, .75, .62), (.8, .95), 1.5, .08)
    W, H, rows, cols = 4.5, 6.2, 21, 13
    lift = lambda z: -.20 * math.exp(-z / .55) + .035 * math.sin(z * 1.3)  # the sheet curls out of the desk
    for i in range(rows):
        z0, z1 = H * i / rows, H * (i + 1) / rows
        st.mesh_obj("strip", [(-W / 2, lift(z0), z0), (W / 2, lift(z0), z0), (W / 2, lift(z1), z1), (-W / 2, lift(z1), z1)], [(0, 1, 2, 3)], bar if (i // 2) % 2 else paper, False, root).visible_shadow = True
    hole = st.surface("hole", (.02, .015, .01), (.05, .035, .025))
    for i in range(rows):
        for s in (-1, 1):
            o = st.lathe("hole", [(0, 0), (.042, 0)], hole, 14, root)
            o.location, o.rotation_euler = (s * (W / 2 - .10), lift(H * (i + .5) / rows) - .006, H * (i + .5) / rows), (math.pi / 2, 0, 0)
    ink = st.surface("print", (.030, .030, .050), (.060, .060, .085), (.7, .9), 8, 0)
    code, col, top = "6EQUJ5", 4, 5
    step = H / rows
    for c in range(cols):
        chars = []
        for q in range(rows):
            if c == col and top <= q < top + 6:
                chars.append(code[q - top])
            else:
                chars.append(r.choices((" ", "1", "2", "3"), (.52, .33, .12, .03))[0])
        for q, ch in enumerate(chars):
            if ch != " ":
                z = H - (q + .5) * step
                big = c == col and top <= q < top + 6
                _text(ch, .36 if big else .235, ink, (-W / 2 + .55 + c * .285, lift(z) - .012, z), parent=root)
    # the red pen: a loop round the six characters, then the word
    red = st.surface("redpen", (.62, .010, .012), (.85, .030, .028), (.35, .5), 6, 0)
    cx, z1, z0 = -W / 2 + .55 + col * .285, H - top * step + .10, H - (top + 6) * step - .10
    mz, hz = (z0 + z1) / 2, (z1 - z0) / 2

    def pen(pts, start, dur, w=.022):
        o = st.tube("pen", [(x, lift(z) - .028, z) for x, z in pts], w, red, root)
        o.data.bevel_factor_mapping_end = "SPLINE"
        for f, v in ((0, 0.0), (round(start * fps), 0.0), (round((start + dur) * fps), 1.0)):
            o.data.bevel_factor_end = v
            o.data.keyframe_insert("bevel_factor_end", frame=f)
    loop = [(cx + .27 * math.cos(a) + .015 * math.sin(a * 3), mz + hz * 1.04 * math.sin(a)) for a in (1.5 + TAU * 1.06 * i / 34 for i in range(35))]
    pen(loop, .5, .8)
    k, ox, oz = .50, -W / 2 + .62, mz + .02
    strokes = [([(0, 1), (.10, .45), (.22, 0), (.34, .40), (.44, .72), (.54, .35), (.66, 0), (.80, .50), (.92, 1.05)], 1.4, .45),
               ([(1.22 + .19 * math.cos(a), .26 + .25 * math.sin(a)) for a in (1.6 + TAU * i / 16 for i in range(18))], 1.85, .25),
               ([(1.48, .55), (1.55, .25), (1.64, .02), (1.74, .26), (1.82, .44), (1.90, .24), (2.00, .02), (2.10, .28), (2.20, .60)], 2.1, .35),
               ([(2.46, 1.10), (2.44, .75), (2.40, .32)], 2.45, .12), ([(2.385, .06), (2.39, .03), (2.395, .0)], 2.6, .06)]
    # the word is written across the clear margin and over the pale numbers, large, tilted up a little
    for pts, a, d in strokes:
        pen([(ox + 1.72 + (x * .80) * k * 1.9, oz - .42 + z * k * 1.65 + x * .06) for x, z in pts], a, d, .036)
    p = st.empty("pencil", (2.6, -.35, .12))
    p.rotation_euler = (0, math.pi / 2, .5)
    st.lathe("penbody", [(0, -.9), (.03, -.86), (.075, -.68), (.085, -.6), (.085, .85), (.06, .95), (0, .96)], st.surface("penred", (.45, .01, .01), (.7, .03, .03), (.2, .3), 4, 0), 24, p)
    mug = st.surface("mug", (.50, .46, .38), (.72, .68, .58), (.25, .4), 3, .08)
    st.lathe("mug", [(0, 0), (.34, 0), (.37, .06), (.37, .85), (.34, .86), (.32, .80), (.32, .10), (0, .10)], mug, 48).location = (2.9, 1.4, 0)
    st.lathe("coffee", [(0, .70), (.32, .70)], st.surface("coffee", (.018, .008, .003), (.04, .018, .008), (.05, .1), 3, 0), 40).location = (2.9, 1.4, 0)
    st.light("SPOT", (-3.4, -2.8, 7.4), (.3, 1.7, 2.6), 1500, (1, .80, .54), .35, 1.0, .7)
    st.light("AREA", (3.8, -4.5, 4.5), (.3, 1.5, 2.8), 190, (.62, .80, 1), 2.2).visible_glossy = False
    st.light("SPOT", (5.5, 5.5, .6), (1.5, 9, 4.5), 900, (1, .62, .32), .5, 1.3, .8)
    st.camera((-.35, -8.4, 2.3), (.05, 0, 2.45), ctx.move, ctx.amount, F, 33, (.3, 1.2, 3), 4)
    st.grade(bloom=.3, threshold=1.15, exposure=.10)


def hydrogen(ctx):
    """show=atom: one hydrogen atom ringing out its note. show=cloud: a cold cloud between the stars that suddenly lights up."""
    cloud, F, fps, r = ctx.p.get("show") == "cloud", ctx.frames, ctx.fps, random.Random(12)
    st.world_stars(1.7, (.014, .016, .050))
    rock = st.surface("moonlet", (.060, .058, .062), (.20, .19, .19), (.85, .95), 1.6, .9, 9)
    o = st.rock("moonlet", (3.0, 1.9, 1.1), rock, 7, 5, .18)
    o.location = (-1.0, -2.0, -1.16)
    kinds = [dr.hide(st.rock("bit", (1, .8, .7), rock, i, 3, .4)) for i in range(3)]
    for i in range(26):
        dr.copy(r.choice(kinds), (r.uniform(-5, 5), r.uniform(-2, 10), r.uniform(-3.5, -1.0)), (r.random() * 6, r.random() * 6, 0), r.uniform(.04, .22))
    if cloud:
        for i in range(26):
            m, n, b = st.material("gas")
            g = n.add("ShaderNodeTexCoord").outputs["Generated"]
            sub = n.add("ShaderNodeVectorMath", {0: g, 1: (.5, .5, .5)}, operation="SUBTRACT").outputs[0]
            d = n.add("ShaderNodeVectorMath", {0: sub}, operation="LENGTH").outputs["Value"]
            soft = n.math("POWER", n.math("MAXIMUM", n.math("SUBTRACT", 1.0, n.math("MULTIPLY", d, 2.05)), 0.0), 1.5)
            nz = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": g, "Location": (i * 1.7, i * .9, 0)}).outputs[0], "Scale": 2.6, "Detail": 9, "Roughness": .62, "Distortion": 1.1}).outputs[0]
            wisp = n.math("POWER", n.add("ShaderNodeMapRange", {"Value": nz, "From Min": .36, "From Max": .74}).outputs[0], 1.6)
            c = ((.95, .16, .22), (.35, .30, 1), (1, .46, .30), (.18, .55, 1))[i % 4]
            e = n.add("ShaderNodeEmission", {"Color": (*c, 1), "Strength": 0.0})
            s = n.math("MULTIPLY", n.math("MULTIPLY", soft, wisp), 1.0)
            n.link(s, e.inputs["Strength"])
            gain = s.node.inputs[1]
            for f in range(0, F + 3, 3):
                t = f / fps
                gain.default_value = .55 + 2.6 * st.smooth((t - 1.2) / .45) * math.exp(-max(0, t - 1.8) * .28)
                gain.keyframe_insert("default_value", frame=f)
            n.link(n.add("ShaderNodeAddShader", {0: e.outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
            w = r.uniform(1.6, 3.4)
            x, y, z = .7 + r.gauss(0, 1.25), 5 + r.uniform(0, 4), 3.6 + r.gauss(0, 1.05)
            q = st.mesh_obj("gas", [(-w, 0, -w), (w, 0, -w), (w, 0, w), (-w, 0, w)], [(0, 1, 2, 3)], m, False)
            q.location, q.rotation_euler = (x, y, z), (0, r.uniform(0, 6), 0)
            q.visible_shadow = q.visible_diffuse = q.visible_glossy = False
            a = r.uniform(0, 6)
            st.key(q, "rotation_euler", 0, a, 1)
            st.key(q, "rotation_euler", F, a + r.choice((-1, 1)) * .05 * F / fps, 1)
        flash = st.light("POINT", (.7, 3.5, 3.6), (0, 0, 0), 60, (1, .42, .42), 1.5)
        for f in range(0, F + 3, 3):
            t = f / fps
            flash.data.energy = 90 + 1500 * st.smooth((t - 1.2) / .45) * math.exp(-max(0, t - 1.8) * .28)
            flash.data.keyframe_insert("energy", frame=f)
    else:
        C = Vector((.75, .9, 3.05))
        core = st.surface("proton", (.72, .10, .035), (1, .34, .12), (.25, .4), 3, .25)
        b = core.node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (1, .25, .08, 1), .5
        dr.ball("proton", .42, core, C, None, 1, 48)
        halo = dr.ball("cloudshell", 1.45, dr.glass("orbital", (.28, .62, 1), .55), C, None, 1, 64)
        halo.visible_shadow = False
        e = st.empty("orbit", C)
        e.rotation_euler = (.45, .35, 0)
        st.tube("track", [(1.45 * math.cos(TAU * i / 48), 1.45 * math.sin(TAU * i / 48), 0) for i in range(49)], .010, st.glow("track", (.35, .70, 1), 1.4), e).visible_shadow = False
        arm = st.empty("arm", (0, 0, 0), e)
        dr.ball("electron", .13, st.glow("electron", (.45, .85, 1), 5), (1.45, 0, 0), arm)
        st.key(arm, "rotation_euler", 0, 0, 2)
        st.key(arm, "rotation_euler", F, 4.2 * F / fps, 2)
        wave = st.glow("wave", (1, .80, .36), 2.6)
        for i in range(5):                                  # its note, going out as rings
            o = st.tube("wave", [(math.cos(TAU * q / 40), 0, math.sin(TAU * q / 40)) for q in range(41)], .012, wave)
            o.location, o.visible_shadow = C + Vector((0, .3, 0)), False
            for f in range(0, F + 3, 3):
                u = (f / fps * .34 + i / 5) % 1
                s = 1.5 + 5.0 * u
                o.scale = (s, s, s)
                o.data.bevel_depth = .016 * (1 - u) / s * 1.6
                o.keyframe_insert("scale", frame=f)
                o.data.keyframe_insert("bevel_depth", frame=f)
        _text("HYDROGEN", .40, st.glow("name", (1, .88, .62), 1.6), (C.x, C.y - .5, 1.02), extrude=.02)
        st.light("POINT", C - Vector((.2, 1.2, 0)), (0, 0, 0), 130, (1, .52, .30), .5)
    st.light("AREA", (-4.2, -5, 5.5), (-.6, -2, 0), 210, (.62, .78, 1), 2.4).visible_glossy = False
    st.light("AREA", (4.5, -1, 4.5), (0, -1.5, 0), 190, (1, .55, .42), 1.8).visible_glossy = False
    st.camera((-.4, -8.4, 2.2), (.1, 0, 2.45), ctx.move, ctx.amount, F, 33, (.6, .6, 3), 5)
    st.grade(bloom=.75, threshold=.95, exposure=.35)


def star_watch(ctx):
    """A homemade radio dish in a back garden, listening while the stars wheel round the sky, night after night."""
    F, r = ctx.frames, random.Random(8)
    grass = st.surface("lawn", (.022, .048, .016), (.080, .135, .042), (.8, .95), .9, .8, 14)
    st.terrain("ground", 90, 200, lambda x, y: .05 * st.fbm(x, y, 2.5, 4, 1) * min(1, abs(y) / 3) + max(0, math.hypot(x, y) - 17) * .10, grass, (0, 14))
    steel, wire = st.surface("pipe", (.20, .21, .22), (.46, .47, .48), (.35, .55), 5, .1, metallic=.6), st.surface("dishmesh", (.34, .36, .38), (.64, .66, .68), (.28, .45), 2, .15, 40, .7)
    wood = st.surface("shedwood", (.085, .042, .024), (.23, .125, .070), (.65, .9), 2.0, .7, 16)
    # the dish: petals, ribs, rim, a receiver on three legs, on a timber and pipe mount
    st.box("pad", (1.9, 1.7, .16), (1.25, 1.6, .06), st.surface("concrete", (.22, .21, .19), (.42, .40, .36), (.8, .95), 1.5, .5), .03)
    for a in range(4):
        x, y = 1.25 + (.62 if a % 2 else -.62), 1.6 + (.55 if a > 1 else -.55)
        st.tube("mount", [(x, y, .1), ((x + 1.25) / 2, (y + 1.6) / 2, 1.05), (1.25, 1.6, 2.0)], .055, steel)
    for z, k in ((.70, .68), (1.30, .37)):
        c = [(1.25 + .62 * k * i, 1.6 + .55 * k * j, z) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
        for p, q in zip(c, c[1:]):
            st.tube("brace", [p, tuple((a + b) / 2 for a, b in zip(p, q)), q], .028, steel)
    dr.ball("joint", .16, steel, (1.25, 1.6, 2.05), None, 1, 20)
    dish = st.empty("dish", (1.25, 1.6, 2.15))
    dish.rotation_euler = (math.radians(38), 0, math.radians(-24))
    R, D = 1.62, .52
    st.lathe("bowl", [(R * i / 14, D * (i / 14) ** 2 + .10) for i in range(15)], wire, 48, dish).modifiers.new("t", "SOLIDIFY").thickness = .025
    st.tube("rim", [(R * math.cos(TAU * a / 40), R * math.sin(TAU * a / 40), D + .10) for a in range(41)], .042, steel, dish)
    dark = st.surface("rib", (.06, .06, .065), (.15, .15, .16), (.4, .6))
    for a in range(12):
        c, s = math.cos(TAU * a / 12), math.sin(TAU * a / 12)
        st.tube("rib", [(R * u * c, R * u * s, D * u * u + .125) for u in (.06, .3, .55, .8, .99)], .014, dark, dish)
        st.tube("backrib", [(R * u * c, R * u * s, D * u * u + .05) for u in (.06, .3, .55, .8, .99)], .024, steel, dish)
    for a in range(3):
        c, s = math.cos(TAU * a / 3 + .5), math.sin(TAU * a / 3 + .5)
        st.tube("leg", [(R * .92 * c, R * .92 * s, D + .02), (R * .5 * c, R * .5 * s, 1.02), (.10 * c, .10 * s, 1.50)], .022, steel, dish)
    st.lathe("feed", [(0, .22), (.11, .22), (.13, .12), (.17, -.10), (.13, -.10), (0, .04)], st.surface("copper", (.42, .17, .06), (.74, .38, .16), (.28, .45), 3, .1, metallic=.7), 28, dish).location = (0, 0, 1.50)
    dr.ball("lamp", .045, st.glow("feedlamp", (1, .22, .08), 6), (.0, 0, 1.76), dish)
    for f in range(0, F + 6, 6):                           # it follows one patch of sky
        dish.rotation_euler = (math.radians(38 + 5 * math.sin(f / F * 2.2)), 0, math.radians(-30 + 22 * f / F))
        dish.keyframe_insert("rotation_euler", frame=f)
    # a cable to the shed, a warm window, and the receiver on a table outside
    st.tube("cable", [(1.25, 1.5, 1.9), (1.0, 1.2, .5), (.9, 1.6, .06), (0, 3.0, .05), (-1.9, 5.0, .06), (-2.3, 5.9, .8)], .024, dark)
    shed = st.empty("shed", (-3.1, 6.3, 0))
    shed.rotation_euler = (0, 0, .30)
    for i in range(12):
        st.box("clad", (3.6, .08, .23), (0, 0, .14 + i * .205), wood, .012, (.05, 0, 0), shed)
        st.box("clad", (.08, 3.0, .23), (1.8, 1.5, .14 + i * .205), wood, .012, parent=shed)
    st.mesh_obj("gable", [(-1.8, .02, 2.5), (1.8, .02, 2.5), (0, .02, 3.6)], [(0, 1, 2)], wood, False, shed)
    tar = st.surface("felt", (.035, .032, .035), (.095, .085, .085), (.85, .97), 3, .8, 16)
    st.mesh_obj("roof", [(-2.15, -.35, 2.32), (0, -.35, 3.72), (0, 3.3, 3.72), (-2.15, 3.3, 2.32), (2.15, -.35, 2.32), (2.15, 3.3, 2.32)], [(0, 1, 2, 3), (1, 4, 5, 2)], tar, False, shed).modifiers.new("t", "SOLIDIFY").thickness = .10
    st.box("window", (1.15, .05, .95), (.55, -.06, 1.55), st.glow("shedwindow", (1, .60, .24), 2.6), .01, parent=shed)
    for x in (-.03, .55, 1.13):
        st.box("frame", (.06, .10, 1.05), (x, -.08, 1.55), st.surface("frame", (.45, .42, .36), (.70, .66, .58)), .01, parent=shed)
    for z in (1.05, 1.55, 2.05):
        st.box("frame", (1.22, .10, .06), (.55, -.08, z), st.surface("frame", (.45, .42, .36), (.70, .66, .58)), .01, parent=shed)
    st.light("POINT", (-2.2, 5.0, 1.5), (0, 0, 0), 70, (1, .58, .24), .3)
    # fence and trees round the garden
    for i in range(46):
        st.box("fence", (.30, .05, 1.35), (-9 + i * .40, 12.5 + .15 * math.sin(i), .75), wood, .015)
    leaf = [st.surface("tree%d" % i, *c, (.8, .95), 1.2, .9, 5) for i, c in enumerate((((.008, .024, .010), (.032, .070, .024)), ((.012, .026, .010), (.045, .075, .026))))]
    kinds = [dr.hide(st.rock("tree", (1.3, 1.3, 1.7), leaf[i % 2], i, 4, .55)) for i in range(4)]
    for i in range(26):
        s = r.uniform(1.1, 1.9)
        dr.copy(kinds[i % 4], (-15 + i * 1.2 + r.uniform(-.5, .5), r.uniform(15, 20), 1.1 + s * .55), (0, 0, r.uniform(0, 6)), s)
    for i in range(22):
        x, y = r.uniform(-4, 4), r.uniform(-4.5, 6)
        if not (abs(x + 1.1) < 1 and y < -1.2):
            dr.tuft("grass", grass, 20, .22, .18, i).location = (x, y, 0)
    # the turning sky: long star trails round the pole
    st.world_stars(2.4, (.012, .020, .066))
    sky = st.empty("sky", (-1.5, 90, 34))
    sky.rotation_euler = (math.radians(90), 0, 0)
    tint = [st.glow("trail%d" % i, c, e) for i, (c, e) in enumerate((((.70, .84, 1), 1.5), ((1, .86, .66), 1.3), ((.85, .92, 1), .8)))]
    for i in range(110):
        rad, a0, ln = 2.5 + 62 * r.random() ** .75, r.uniform(0, TAU), r.uniform(.22, .50)
        st.tube("trail", [(rad * math.cos(a0 + ln * q / 12), rad * math.sin(a0 + ln * q / 12), 0) for q in range(13)], r.uniform(.045, .10), tint[i % 3], sky, lambda u: .15 + .95 * u).visible_shadow = False
    for f in (0, F):
        sky.rotation_euler = (math.radians(90), 0, .55 * f / F)
        sky.keyframe_insert("rotation_euler", frame=f)
    st.light("SUN", (-6, -5, 9), (0, 4, 0), 1.2, (.52, .68, 1), .03)
    st.light("AREA", (3.8, -3.5, 4.0), (1.2, 1.4, 2.2), 260, (.62, .78, 1), 2).visible_glossy = False
    st.light("AREA", (-2.0, .4, .8), (1.2, 1.6, 2.4), 90, (1, .62, .32), 1).visible_glossy = False
    st.camera((-.5, -8.4, 2.0), (.1, 1, 2.5), ctx.move, ctx.amount, F, 32, (1.25, 1.2, 2.3), 5)
    st.grade(bloom=.45, threshold=1.0, exposure=.35)


ALL = (big_ear, star_watch, radio_room, printout, hydrogen)
NIGHT = ((1, .82, .62), (.45, .66, 1), 1.1)
SETS = {
    "big_ear": dict(at=(-1.55, -2.9, None), scale=.80, yaw=26, look=(2, 6, 4), outfit="none", act="point", cam=((-1.2, -8.6, 3.3), (.45, 7, 2.6), 29), calm=.3, front=dict(at=(-1.15, -3.5, None), yaw=0), light=NIGHT),
    "star_watch": dict(hero=(1.0, 1, 2.6), at=(-1.20, -2.7, None), scale=.80, yaw=28, look=(1.6, 2.2, 3.4), outfit="none", act="amazed", cam=((-.5, -8.4, 2.0), (.1, 1, 2.5), 32), calm=.35, front=dict(at=(-.85, -3.2, None), yaw=0), light=NIGHT),
    "radio_room": dict(at=(-1.15, -1.7, 0), scale=.86, yaw=32, look=(1.5, 2.4, 3.0), outfit="none", act="lean_in", cam=((-.4, -7.3, 2.2), (.1, 1, 2.05), 32), calm=.35, front=dict(at=(-.75, -2.2, 0), yaw=0), light=((1, .82, .62), (.40, .85, .70), .9)),
    "printout": dict(hero=(.85, 0, 2.75), at=(-1.30, -2.4, 0), scale=.80, yaw=32, look=(1.0, 2.0, 3.0), outfit="none", act="point", cam=((-.35, -8.4, 2.3), (.05, 0, 2.45), 33), calm=.35, front=dict(at=(-.85, -2.9, 0), yaw=0), light=((1, .82, .62), (.45, .70, .95), .9)),
    "hydrogen": dict(hero=(.66, 0, 2.5), at=(-1.15, -2.5, None), scale=.80, yaw=26, look=(1.6, 2.4, 3.4), outfit="none", act="amazed", cam=((-.4, -8.4, 2.2), (.1, 0, 2.45), 33), calm=.35, front=dict(at=(-.8, -2.9, None), yaw=0), light=NIGHT),
}
