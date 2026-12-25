"""Acoustikitty, 1964-67: the office with the plan, the wired-up cat, the park bench, the listening van, the street, and the nap."""
import math
import random

import bpy
from mathutils import Vector, noise

import dressing as dr
import scenes_astrocat as ac
import scenes_boston as boston
import scenes_ghost as gs
import scenes_hoax as hoax
import scenes_sky as sky
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau


def _suit(i=0):
    c = (((.030, .032, .038), (.085, .090, .105)), ((.075, .062, .045), (.190, .160, .118)), ((.032, .040, .055), (.085, .108, .140)))[i % 3]
    return st.surface("spysuit%d" % (i % 3), *c, (.8, .95), 3, .5, 24)


def _agent(loc, yaw, i=0, k=1.08, arms=((.4, .6), (.4, .6)), hat=True, shades=True, phones=False):
    """A man of 1964 in a long coat, narrow-brimmed hat and dark glasses."""
    M = sun._folk()
    g, hands = sun._man(loc, yaw, _suit(i), st.surface("spypants", (.022, .023, .026), (.060, .062, .070), (.8, .95), 4, .5, 26), M["skin"], st.surface("spyshoe", (.008, .007, .007), (.022, .020, .019), (.2, .35), 4, .1), k, arms)
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    hair = st.surface("spyhair%d" % (i % 2), *(((.018, .012, .008), (.060, .040, .026)), ((.10, .070, .040), (.24, .175, .105)))[i % 2], (.5, .8), 10, .6)
    q = dr.ball("hair", .134, hair, (0, .020, 1.752), g, 1, 22)
    q.scale = (1.0, 1.0, .82)
    if hat:
        felt, band = st.surface("fedora%d" % (i % 3), *(((.030, .031, .036), (.080, .083, .095)), ((.070, .055, .038), (.175, .140, .100)), ((.036, .040, .048), (.095, .108, .128)))[i % 3], (.75, .92), 5, .4), st.surface("hatband", (.006, .006, .007), (.018, .018, .020), (.4, .6))
        st.lathe("fedora", [(0, .125), (.055, .135), (.095, .155), (.118, .125), (.137, .02), (.205, .006), (.222, .016), (.218, -.002), (0, -.006)], felt, 36, g).location = (0, -.012, 1.79)
        st.lathe("band", [(.139, .012), (.134, .050), (.128, .050), (.130, .012)], band, 36, g).location = (0, -.012, 1.79)
    if shades:
        blk = st.surface("shades", (.003, .003, .004), (.010, .010, .012), (.03, .07), 1, 0)
        for s in (-1, 1):
            dr.ball("lens", .036, blk, (s * .046, -.122, 1.725), g, .75, 16).scale = (1, .45, .75)
        st.tube("bridge", [(-.02, -.138, 1.730), (0, -.142, 1.732), (.02, -.138, 1.730)], .005, blk, g)
    white, tie = st.surface("spyshirt", (.50, .50, .48), (.74, .74, .71), (.7, .9), 4, .2), st.surface("spytie", (.09, .012, .012), (.21, .035, .032), (.4, .6), 6, .2)
    st.mesh_obj("shirt", [(-.075, -.150, 1.475), (.075, -.150, 1.475), (0, -.188, 1.20)], [(0, 1, 2)], white, False, g)
    st.mesh_obj("tie", [(-.020, -.165, 1.470), (.020, -.165, 1.470), (.026, -.196, 1.25), (0, -.200, 1.215), (-.026, -.196, 1.25)], [(0, 1, 2, 3, 4)], tie, False, g)
    if phones:
        pad = st.surface("earpad", (.010, .010, .011), (.032, .032, .035), (.6, .8))
        for s in (-1, 1):
            dr.ball("pad", .055, pad, (s * .137, -.01, 1.715), g, 1, 18).scale = (.55, 1, 1.15)
        st.tube("headband", [(.145 * math.cos(math.pi * u / 14), -.01, 1.745 + .175 * math.sin(math.pi * u / 14)) for u in range(15)], .012, pad, g)
    return g, hands


def _walkcat(ctx, path, k=1.0, kind="grey", seed=0, speed=1.0, head_yaw=0.0):
    """The cat out for a stroll, tail up. path(t) -> (x, y, z, yaw)."""
    g = st.empty("strollcat", path(0)[:3])
    g.scale = (k, k, k)
    c = ac._cat(ctx, (0, 0, 0), 0, 1.0, kind, seed, look=head_yaw, parent=g)
    for o in list(c.children):
        if o.name.startswith("catbody"):
            bpy.data.objects.remove(o)
    c.location = (0, -.13, -.165)
    coat = ac._coat(kind)
    B, L = ac._blob, ac._limb
    v, f = [], []
    L(v, f, [(0, .36, .415), (0, .14, .400), (0, -.12, .420)], [.128, .122, .125])
    B(v, f, (0, .37, .400), (.125, .150, .135))
    B(v, f, (0, -.16, .425), (.115, .125, .130))
    L(v, f, [(0, -.18, .46), (0, -.26, .53), (0, -.31, .58)], [.105, .090, .085])
    hoax._skin("body", v, f, coat, g, .013, 7)
    tail = st.empty("tailroot", (0, .49, .46), g)
    v, f = [], []
    L(v, f, [(0, 0, 0), (0, .10, .10), (0, .12, .26), (0, .07, .41), (0, .02, .49)], [.040, .038, .036, .034, .026])
    hoax._skin("tail", v, f, coat, tail, .010, 5)
    legs = []
    for i, (sx, y) in enumerate(((-1, -.17), (1, -.17), (-1, .38), (1, .38))):
        e = st.empty("leg", (sx * .068, y, .36), g)
        v, f = [], []
        if i < 2:
            L(v, f, [(0, 0, .02), (0, .01, -.16), (0, 0, -.31)], [.056, .042, .036])
        else:
            L(v, f, [(0, 0, .04), (0, -.05, -.12), (0, .04, -.21), (0, .0, -.31)], [.082, .056, .038, .035])
        B(v, f, (0, -.030, -.325), (.040, .058, .032))
        hoax._skin("legm", v, f, coat, e, .010, 5)
        legs.append(e)
    F, fps = ctx.frames, ctx.fps
    for fr in range(0, F + 2, 2):
        t = fr / fps
        x, y, z, yaw = path(t)
        x1, y1 = path(t + .1)[:2]
        v_ = min(1, math.hypot(x1 - x, y1 - y) / .1 / .25)
        a = t * 5.6 * speed
        g.location = (x, y, z + .010 * k * abs(math.sin(a)) * v_)
        g.rotation_euler = (0, .03 * math.sin(a) * v_, yaw)
        g.keyframe_insert("location", frame=fr)
        g.keyframe_insert("rotation_euler", frame=fr)
        for i, e in enumerate(legs):
            e.rotation_euler = (.48 * math.sin(a + (0, math.pi, math.pi * .55, math.pi * 1.55)[i]) * v_, 0, 0)
            e.keyframe_insert("rotation_euler", frame=fr)
        tail.rotation_euler = (.10 * math.sin(t * 1.4), .26 * math.sin(t * 1.9), 0)
        tail.keyframe_insert("rotation_euler", frame=fr)
    return g


def _napcat(ctx, loc, yaw, k, kind="grey", parent=None):
    """The same cat, curled up and fast asleep."""
    g = st.empty("napcat", loc, parent)
    g.scale, g.rotation_euler = (k, k, k), (0, 0, yaw)
    coat = ac._coat(kind)
    c = ac._cat(None, (0, 0, 0), 0, 1.0, kind, 3, parent=g)
    head = None
    for o in list(c.children):
        if o.name.startswith("catbody"):
            bpy.data.objects.remove(o)
        elif o.name.startswith("cathead"):
            head = o
    line = st.surface("catline", (0, 0, 0), (0, 0, 0))
    for o in list(head.children):
        if o.name.split(".")[0] in ("rim", "iris", "slit", "glint"):
            bpy.data.objects.remove(o)
    P = lambda x, y, z: (x, y + .21, z - .765)
    for s in (-1, 1):
        st.tube("shut", [P(s * .024, -.348, .822), P(s * .040, -.352, .810), P(s * .058, -.346, .808), P(s * .076, -.332, .818)], .0042, line, head)
    c.location, c.rotation_euler = (-.02, -.055, -.60), (0, 0, 0)
    head.rotation_euler = (.30, .16, -.18)
    B, L = ac._blob, ac._limb
    v, f = [], []
    ring = [(.235 * math.cos(a), .10 + .20 * math.sin(a), .150) for a in [-.75 + 4.6 * i / 9 for i in range(10)]]
    L(v, f, ring, [.120, .135, .148, .155, .155, .150, .142, .132, .120, .105])
    B(v, f, (0, .10, .11), (.22, .20, .11))
    L(v, f, [(.20, -.05, .07), (.12, -.20, .055), (-.05, -.26, .050), (-.20, -.20, .048)], [.050, .046, .042, .034])
    body = hoax._skin("curl", v, f, coat, g, .013, 8)
    for fr in range(0, ctx.frames + 3, 3):                 # breathing
        q = math.sin(fr / ctx.fps * 1.9)
        body.scale = (1 + .010 * q, 1 + .010 * q, 1 + .045 * q)
        c.location = (-.02, -.055, -.60 + .010 * q)
        body.keyframe_insert("scale", frame=fr)
        c.keyframe_insert("location", frame=fr)
    return g


def _car(loc, yaw, paint, k=1.0, taxi=False, lit=True, van=False):
    """A big American car of the early sixties, nose toward -Y: chrome, fins, whitewalls."""
    e = st.empty("car", loc)
    e.rotation_euler, e.scale = (0, 0, yaw), (k, k, k)
    chrome, tyre, dark, glass = st.surface("chrome", (.36, .37, .39), (.66, .67, .69), (.08, .18), 2, .05, metallic=1), st.surface("tyre", (.010, .010, .011), (.030, .030, .032), (.7, .9), 6, .4), st.surface("carblack", (.004, .004, .005), (.012, .012, .014), (.3, .5)), st.surface("carglass", (.010, .016, .022), (.030, .042, .055), (.03, .08), 1, 0)

    def loft(name, prof, wide, mat, bev=.07):
        n = len(prof)
        v = [(-w, y, z) for (y, z), w in zip(prof, wide)] + [(w, y, z) for (y, z), w in zip(prof, wide)]
        f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        o = st.mesh_obj(name, v, f, mat, True, e)
        q = o.modifiers.new("b", "BEVEL")
        q.width, q.segments, q.limit_method, q.angle_limit = bev, 4, "ANGLE", .4
        q = o.modifiers.new("n", "WEIGHTED_NORMAL")
        return o
    if van:
        loft("vanbody", [(-2.15, .36), (-2.25, .95), (-2.05, 1.18), (-1.75, 2.05), (-1.5, 2.22), (2.2, 2.22), (2.25, .36)], [.92, .94, .95, .88, .86, .86, .94], paint, .10)
        loft("windscreen", [(-2.09, 1.24), (-1.81, 1.98), (-1.70, 1.98), (-1.95, 1.24)], [.80, .74, .74, .80], glass, .03)
        for s in (-1, 1):
            st.box("sidewin", (.02, .75, .55), (s * .925, -1.15, 1.62), glass, .04, parent=e)
    else:
        loft("lower", [(-2.55, .42), (-2.62, .70), (-2.45, .90), (-1.10, .99), (1.15, .98), (2.55, .93), (2.66, .72), (2.52, .42)], [.90, .92, .93, .95, .95, .93, .92, .90], paint, .08)
        loft("cabin", [(-.98, .95), (-.42, 1.44), (.98, 1.46), (1.62, .95)], [.84, .66, .66, .82], glass, .05)
        loft("roof", [(-.44, 1.40), (-.36, 1.50), (.92, 1.52), (1.04, 1.41)], [.70, .66, .66, .70], paint, .04)
        for s in (-1, 1):
            for a, b in (((-.98, .96), (-.42, 1.44)), ((.30, .97), (.27, 1.46)), ((1.62, .96), (.98, 1.46))):
                w = lambda z: .845 - .175 * (z - .95) / .5
                st.tube("pillar", [(s * w(a[1]), a[0], a[1]), (s * w((a[1] + b[1]) / 2), (a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (s * w(b[1]), b[0], b[1])], .030, paint, e)
            st.tube("strip", [(s * .955, -2.3, .73), (s * .972, 0, .75), (s * .955, 2.4, .73)], .016, chrome, e)
            st.box("handle", (.03, .16, .03), (s * .965, .15, .86), chrome, .01, parent=e)
            st.mesh_obj("fin", [(s * .93, 1.2, .97), (s * .93, 2.6, .92), (s * .90, 2.62, 1.12), (s * .86, 2.55, .92)], [(0, 1, 2), (1, 3, 2), (0, 2, 3)], paint, True, e)
            dr.ball("mirror", .06, chrome, (s * 1.0, -.72, 1.03), e, 1, 14)
    y = -2.62 if not van else -2.27
    st.box("bumper", (1.94, .14, .16), (0, y - .04, .46), chrome, .05, parent=e)
    st.box("bumper", (1.94, .14, .16), (0, 2.68 if not van else 2.3, .46), chrome, .05, parent=e)
    st.box("grille", (1.05, .05, .20), (0, y + .0, .70), dark, .02, parent=e)
    for i in range(5):
        st.box("bar", (1.02, .03, .014), (0, y - .035, .62 + .04 * i), chrome, .004, parent=e)
    for s in (-1, 1):
        for x in ((.62, .82) if not van else (.70,)):
            st.lathe("ring", [(.095, 0), (.110, 0), (.110, .03), (.095, .03), (.095, 0)], chrome, 24, e).location = (s * x, y - .02, .71)
            bpy.context.scene.collection.objects[-1].rotation_euler = (math.pi / 2, 0, 0)
            dr.ball("lamp", .092, st.glow("headlight", (1, .88, .66), 9) if lit else st.surface("lampoff", (.4, .42, .42), (.6, .62, .62), (.05, .1)), (s * x, y - .02, .71), e, 1, 18).scale = (1, .35, 1)
        for yy in (-1.62, 1.62):
            q = st.lathe("tyre", [(.17, -.10), (.33, -.11), (.36, -.06), (.36, .06), (.33, .11), (.17, .10)], tyre, 36, e)
            q.location, q.rotation_euler = (s * .84, yy, .36), (0, math.pi / 2, 0)
            q = st.lathe("whitewall", [(.235, .113), (.30, .114), (.30, .118), (.235, .118)], st.surface("whitewall", (.50, .49, .46), (.70, .69, .66)), 36, e)
            q.location, q.rotation_euler = (s * .84, yy, .36), (0, s * math.pi / 2, 0)
            q = st.lathe("hub", [(0, .150), (.10, .145), (.20, .115), (.225, .10), (0, .10)], chrome, 30, e)
            q.location, q.rotation_euler = (s * .84, yy, .36), (0, s * math.pi / 2, 0)
    if taxi:
        blk = st.surface("checker", (.008, .008, .009), (.020, .020, .022), (.3, .5))
        for s in (-1, 1):
            for i in range(26):
                st.box("check", (.012, .075, .055), (s * .962, -1.0 + i * .085, .865 + (.055 if i % 2 else 0)), blk, 0, parent=e)
        st.box("sign", (.62, .20, .19), (0, .10, 1.62), st.glow("taxisign", (1, .80, .36), 2.0), .04, parent=e)
        wow._text("TAXI", .15, blk, (0, -.008, 1.62), parent=e, extrude=.004)
    return e


def _reel(ctx, loc, R, parent, speed, seed=0):
    """A turning tape reel, facing -Y."""
    e = st.empty("reel", loc, parent)
    alu, tape = st.surface("reelalu", (.40, .41, .42), (.66, .67, .68), (.15, .28), 3, .1, metallic=.9), st.surface("tape", (.040, .018, .010), (.095, .048, .028), (.2, .35), 2, .1)
    q = st.lathe("tape", [(0, 0), (R * .72, 0), (R * .72, .035), (0, .035)], tape, 44, e)
    q.rotation_euler = (math.pi / 2, 0, 0)
    for i in range(3):
        a = TAU * i / 3
        v = [(R * .20 * math.cos(a - .9), -.045, R * .20 * math.sin(a - .9)), (R * math.cos(a - .42), -.045, R * math.sin(a - .42)), (R * 1.0 * math.cos(a), -.045, R * 1.0 * math.sin(a)), (R * math.cos(a + .42), -.045, R * math.sin(a + .42)), (R * .20 * math.cos(a + .9), -.045, R * .20 * math.sin(a + .9))]
        st.mesh_obj("flange", v, [(0, 1, 2, 3, 4)], alu, False, e)
    q = st.lathe("rim", [(R * .93, 0), (R, 0), (R, .012), (R * .93, .012), (R * .93, 0)], alu, 48, e)
    q.location, q.rotation_euler = (0, -.036, 0), (math.pi / 2, 0, 0)
    dr.ball("hub", R * .16, alu, (0, -.045, 0), e, 1, 18).scale = (1, .5, 1)
    for f in range(0, ctx.frames + 6, 6):
        e.rotation_euler = (0, speed * f / ctx.fps + seed, 0)
        e.keyframe_insert("rotation_euler", frame=f)
    return e


def _recorder(ctx, loc, k=1.0, yaw=0.0, parent=None):
    """A big reel-to-reel machine standing upright."""
    e = st.empty("recorder", loc, parent)
    e.scale, e.rotation_euler = (k, k, k), (0, 0, yaw)
    case, face, dark = st.surface("deckcase", (.028, .030, .034), (.080, .085, .094), (.45, .65), 3, .3, 18), st.surface("deckface", (.22, .225, .23), (.42, .43, .44), (.25, .4), 2, .1, metallic=.6), st.surface("deckdark", (.006, .006, .007), (.018, .018, .020), (.3, .5))
    st.box("case", (1.15, .42, 1.25), (0, 0, .625), case, .03, parent=e)
    st.box("face", (1.05, .02, 1.15), (0, -.215, .625), face, .01, parent=e)
    for s in (-1, 1):
        _reel(ctx, (s * .26, -.235, .86), .235, e, -1.9, s)
    st.box("heads", (.34, .05, .10), (0, -.24, .52), dark, .02, parent=e)
    st.tube("run", [(-.26, -.265, .625), (-.12, -.27, .54), (0, -.275, .52), (.12, -.27, .54), (.26, -.265, .625)], .006, dark, e)
    for s in (-1, 1):                                      # VU meters
        st.box("vu", (.32, .015, .17), (s * .24, -.232, .33), st.glow("vuglow", (1, .82, .50), 1.6), .01, parent=e)
        n = st.empty("needle", (s * .24, -.246, .262), e)
        st.box("hand", (.006, .004, .125), (0, 0, .062), dark, 0, parent=n)
        for f in range(0, ctx.frames + 2, 2):
            t = f / ctx.fps
            n.rotation_euler = (0, -.25 + .55 * abs(math.sin(t * 6 + s) * math.sin(t * 2.3 + s * 2)), 0)
            n.keyframe_insert("rotation_euler", frame=f)
    for i in range(6):
        q = st.lathe("knob", [(0, .05), (.030, .05), (.036, 0), (0, 0)], dark, 20, e)
        q.location, q.rotation_euler = (-.40 + .16 * i, -.225, .13), (math.pi / 2, 0, 0)
    dr.ball("rec", .022, st.glow("recred", (1, .05, .03), 9), (0, -.235, .44), e, 1, 12)
    return e


def _autumn(n, seed, near=9, far=30, skip=lambda x, y: False, z=lambda x, y: 0):
    """Park trees in October."""
    r = random.Random(seed)
    bark = st.surface("parkbark", (.050, .038, .028), (.150, .115, .085), (.85, .97), 3, .8, 14)
    leaf = [st.surface("fall%d" % i, a, b, (.7, .9), 5, .5) for i, (a, b) in enumerate((((.24, .070, .012), (.58, .220, .040)), ((.36, .180, .020), (.74, .450, .080)), ((.19, .032, .016), (.48, .100, .045)), ((.10, .115, .025), (.26, .270, .075))))]
    kinds = []
    for q in range(4):
        v, f = [], []
        R = random.Random(q + 40)
        for i in range(2600):
            a, e, d = R.uniform(0, TAU), math.asin(R.uniform(-.65, 1)), R.uniform(.55, 1.0) ** .5
            c = Vector((d * 1.55 * math.cos(a) * math.cos(e), d * 1.55 * math.sin(a) * math.cos(e), 3.35 + 1.45 * d * math.sin(e)))
            if noise.noise(c * 1.25 + Vector((q * 9, 0, 0))) < -.10:
                continue
            u, w = Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized(), Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized()
            s = R.uniform(.07, .13)
            k = len(v)
            v += [tuple(c + u * s), tuple(c + w * s * .7), tuple(c - u * s), tuple(c - w * s * .7)]
            f.append((k, k + 1, k + 2, k + 3))
        o = st.mesh_obj("crown", v, f, leaf[q], False)
        parts = [st.tube("trunk", [(0, 0, -.2), (.05, 0, 1.2), (0, .05, 2.6)], .17, bark, None, lambda u: 1.3 - .6 * u)]
        for i in range(6):
            a = i * 1.05 + q
            parts.append(st.tube("branch", [(0, .02, 1.7 + .15 * i), (.4 * math.cos(a), .4 * math.sin(a), 2.5 + .1 * i), (.95 * math.cos(a), .95 * math.sin(a), 3.3 + .1 * i)], .06, bark, None, lambda u: 1.2 - .9 * u))
        kinds.append([dr.hide(x) for x in (o, *parts)])
    for i in range(n):
        x, y = r.uniform(-13, 14), r.uniform(near, far)
        if skip(x, y):
            continue
        s, a = r.uniform(.9, 1.45), r.uniform(0, 6)
        e = st.empty("tree", (x, y, z(x, y)))
        e.scale, e.rotation_euler = (s, s, s), (0, 0, a)
        for o in kinds[i % 4]:
            dr.copy(o, (0, 0, 0), parent=e)
    return leaf


def _falling(ctx, leaf, n, area, seed=3):
    r = random.Random(seed)
    for i in range(n):
        s = r.uniform(.035, .06)
        o = st.mesh_obj("leaf", [(0, -s, 0), (s * .7, 0, .01), (0, s, 0), (-s * .7, 0, .01)], [(0, 1, 2, 3)], leaf[i % 4], False)
        x, y, z, sp, p = r.uniform(*area[0]), r.uniform(*area[1]), r.uniform(0, 6), r.uniform(.35, .7), r.uniform(0, 6)
        for f in range(0, ctx.frames + 4, 4):
            t = f / ctx.fps
            o.location = (x + .35 * math.sin(t * 1.3 + p) + .15 * t, y, .1 + (z - sp * t) % 6)
            o.rotation_euler = (t * 1.7 + p, .8 * math.sin(t * 2 + p), t + p)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    v, f = [[] for _ in range(4)], [[] for _ in range(4)]
    for i in range(1500):
        x, y, s, a = r.uniform(-9, 10), r.uniform(-7, 14), r.uniform(.04, .075), r.uniform(0, 6)
        q = i % 4
        k, c, d = len(v[q]), math.cos(a) * s, math.sin(a) * s
        z = .025 + r.uniform(0, .02)
        v[q] += [(x + c, y + d, z), (x - d * .6, y + c * .6, z + .02), (x - c, y - d, z), (x + d * .6, y - c * .6, z + .015)]
        f[q].append((k, k + 1, k + 2, k + 3))
    for q in range(4):
        st.mesh_obj("fallen", v[q], f[q], leaf[q], False)


def spy_office(ctx):
    """A windowless room in 1964: a wall map full of string, men in dark suits, and the new recruit sitting on the table."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1964)
    st.world_color((.012, .013, .016), 1)
    wall, wood, dark = st.surface("hqwall", (.075, .085, .080), (.150, .165, .155), (.85, .95), 1, .2, 10), gs._wood("hqwood", (.050, .026, .012), (.160, .088, .044)), gs._wood("hqdark", (.022, .012, .007), (.070, .038, .021))
    Y = 6.0
    st.box("floor", (18, 18, .1), (0, 0, -.05), dr.blocks("lino", (.075, .080, .078), (.170, .178, .172), (.030, .032, .031), (1.0, 1.0, 1.0), .75, .1, (.18, .35)), 0)
    st.box("wall", (20, .2, 8), (0, Y + .1, 4), wall, 0)
    st.box("skirt", (20, .1, .3), (0, Y - .02, .15), dark, .02)
    st.box("ceiling", (20, 18, .1), (0, 0, 6.6), wall, 0)
    # the wall map
    sea, land, line, red = st.surface("mapsea", (.10, .20, .26), (.20, .34, .40), (.6, .8), 2, .1), st.surface("mapland", (.34, .30, .18), (.60, .54, .36), (.7, .9), 6, .2), st.surface("mapline", (.05, .05, .05), (.09, .09, .09)), st.surface("mapstring", (.42, .012, .012), (.72, .045, .038), (.6, .8))
    MX, MZ, W, H = 1.35, 3.95, 5.4, 2.7
    st.box("frame", (W + .22, .10, H + .22), (MX, Y - .04, MZ), dark, .03)
    st.box("sea", (W, .02, H), (MX, Y - .10, MZ), sea, 0)
    blobs = ((-1.75, .55, .95, .52), (-1.35, .05, .32, .24), (-1.0, -.55, .42, .72), (.15, .62, .42, .30), (.30, -.25, .52, .68), (1.25, .60, 1.15, .52), (1.35, .05, .45, .34), (2.05, -.72, .42, .28), (-.72, 1.02, .30, .20))
    for i, (x, z, a, b) in enumerate(blobs):
        pts = []
        for j in range(44):
            t = TAU * j / 44
            k = 1 + .40 * noise.fractal(Vector((math.cos(t) * 1.1 + i * 7, math.sin(t) * 1.1, 1)), 1, 2, 4)
            pts.append((MX + max(-W / 2 + .04, min(W / 2 - .04, x + a * k * math.cos(t))), Y - .118, MZ + max(-H / 2 + .04, min(H / 2 - .04, z + b * k * math.sin(t)))))
        st.mesh_obj("land", [(px, Y - .112 - .0016 * i, pz) for px, _, pz in [(MX + x, 0, MZ + z)] + pts], [(0, 1 + (j + 1) % 44, 1 + j) for j in range(44)], land, False)
    for i in range(1, 9):
        st.box("lon", (.006, .003, H), (MX - W / 2 + W * i / 9, Y - .134, MZ), line, 0)
    for i in range(1, 5):
        st.box("lat", (W, .003, .006), (MX, Y - .134, MZ - H / 2 + H * i / 5), line, 0)
    pins = [(-1.35, .35), (.22, .70), (1.15, .85), (.45, -.35), (1.65, .30), (-.95, -.45), (.05, .45), (2.0, -.65)]
    for x, z in pins:
        dr.ball("pin", .045, red, (MX + x, Y - .16, MZ + z), None, 1, 14)
    for a, b in ((0, 1), (0, 6), (1, 2), (2, 4), (1, 3), (0, 5), (4, 7)):
        p, q = [(MX + x, Y - .17, MZ + z) for x, z in (pins[a], pins[b])]
        st.tube("string", [p, tuple((c + d) / 2 - (.04 if i == 2 else 0) for i, (c, d) in enumerate(zip(p, q))), q], .008, red)
    for i, (x, z, w_, h_) in enumerate(((-2.9, 4.5, .62, .78), (-2.15, 4.65, .55, .70), (-2.75, 3.55, .70, .56), (-1.98, 3.72, .46, .60))):   # photos pinned beside it
        e = st.empty("photo", (x, Y - .03, z))
        e.rotation_euler = (0, r.uniform(-.08, .08), 0)
        st.box("print", (w_, .01, h_), (0, 0, 0), st.surface("photopaper", (.46, .45, .42), (.66, .65, .61), (.3, .5)), .003, parent=e)
        st.box("shot", (w_ - .08, .004, h_ - .12), (0, -.008, .02), st.surface("photodark%d" % i, (.03, .03, .03), (.22, .22, .21), (.2, .4), 2.5 + i, .1), 0, parent=e)
        dr.ball("pin", .024, red, (0, -.02, h_ / 2 - .04), e, 1, 10)
    # the table, and who is on it
    TX, TY, T = 1.45, 1.45, .92
    st.box("table", (3.5, 1.5, .10), (TX, TY, T - .05), wood, .03)
    for sx in (-1.5, 1.5):
        for sy in (-.55, .55):
            st.box("leg", (.12, .12, T - .1), (TX + sx, TY + sy, (T - .1) / 2), dark, .02)
    ac._cat(ctx, (TX + .12, TY - .20, T), -.10, 1.25, "grey", 4)
    fold, paper = st.surface("folder", (.30, .20, .085), (.52, .37, .185), (.7, .9), 3, .2), hoax._paper("spypaper")
    for i, (x, y, a) in enumerate(((-1.10, -.30, .22), (-.95, .25, -.15), (1.05, -.25, -.20))):
        e = st.empty("folder", (TX + x, TY + y, T + .012))
        e.rotation_euler = (0, 0, a)
        st.box("card", (.62, .46, .02), (0, 0, 0), fold, .004, parent=e)
        wow._text("SECRET" if i else "TOP\nSECRET", .105, red, (0, 0, .012), (0, 0, 0), e, extrude=.001)
    st.lathe("mug", [(0, .01), (.075, .0), (.080, .17), (.068, .17), (.062, .02), (0, .02)], st.surface("mugwhite", (.45, .45, .42), (.66, .66, .62), (.1, .2)), 28).location = (TX + 1.42, TY + .30, T)
    st.lathe("ashtray", [(0, .01), (.10, .0), (.13, .05), (.10, .05), (.08, .02), (0, .02)], dr.glass("ashglass", (.6, .7, .7), 1.0), 28).location = (TX - .55, TY - .45, T)
    a, _ = _agent((TX - 1.10, TY + 1.15, 0), .45, 0, 1.16, ((1.0, .7), (.4, .7)), hat=False, shades=False)
    b, _ = _agent((TX + 1.35, TY + 1.20, 0), -.55, 1, 1.18, ((.3, .4), (1.15, .55)), hat=False)
    c, _ = _agent((TX + 2.35, TY + 2.75, 0), -.9, 2, 1.14, ((.4, 1.6), (.5, 1.5)))
    for i, (g, y0) in enumerate(((a, .45), (b, -.55), (c, -.9))):
        dr.swing(g, ctx, .10, .8 + .15 * i, i * 1.7, 2, base=y0)
    # the lamp over the table, swaying a little
    e = st.empty("lamp", (TX, TY, 6.55))
    st.tube("cord", [(0, 0, 0), (0, 0, -.8), (0, 0, -1.70)], .012, dark, e)
    st.lathe("shade", [(.05, .10), (.10, .06), (.62, -.24), (.60, -.25), (.08, .03), (.04, .05)], st.surface("lampgreen", (.010, .060, .035), (.030, .140, .085), (.15, .3), 2, .1), 48, e).location = (0, 0, -1.72)
    dr.ball("bulb", .10, st.glow("hqbulb", (1, .84, .56), 14), (0, 0, -1.90), e, 1, 18)
    dr.swing(e, ctx, .035, 1.3, 0, 1)
    q = st.light("SPOT", (TX, TY, 4.62), (TX, TY, 0), 1100, (1, .82, .54), .12, 1.9, .6)
    q.visible_camera = False
    st.box("cabinet", (.9, .7, 2.0), (-3.9, 5.1, 1.0), st.surface("filegreen", (.050, .062, .055), (.115, .135, .122), (.4, .6), 3, .2, metallic=.4), .02)
    for z in (.35, .85, 1.35, 1.80):
        st.box("drawer", (.80, .03, .40 if z < 1.7 else .26), (-3.9, 4.74, z), st.surface("filegreen2", (.065, .080, .070), (.140, .165, .150), (.4, .6), 3, .2, metallic=.4), .02)
        st.box("pull", (.18, .05, .03), (-3.9, 4.71, z), st.surface("chrome", (0, 0, 0), (0, 0, 0)), .008)
    st.motes(130, ((-3, 5), (-1, 5), (.8, 5)), .006, st.glow("smokemote", (1, .88, .66), 1.5), F, (.06, 0, .06), 5)
    st.light("AREA", (MX, 3.6, 6.2), (MX, Y, MZ), 520, (1, .88, .70), 2.4).visible_glossy = False
    st.light("AREA", (-3.8, -4.8, 4.8), (.6, 1.5, 1), 420, (1, .86, .66), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -2.4, 4.8), (1.6, 2.4, 1.2), 420, (.62, .82, 1), 2.4).visible_glossy = False
    st.camera((-.45, -7.8, 2.3), (.20, 1, 2.65), ctx.move, ctx.amount, F, 29, (1.4, 2.2, 1.5), 5)
    st.grade(bloom=.38, threshold=1.0, exposure=.38)


def cat_gadget(ctx):
    """The plan on the drawing board: a glowing see-through cat with a microphone in one ear, a transmitter under the skin and an aerial woven to the tail."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(3)
    st.world_color((.004, .010, .022), 1)
    grid, n, b = st.material("blueprint")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    s = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs
    lines = 0.0
    for q, step, w in ((0, .5, .010), (2, .5, .010), (0, 2.5, .022), (2, 2.5, .022)):
        d = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("FRACT", n.math("DIVIDE", n.math("ADD", s[q], 50), step)), .5))
        lines = n.math("MAXIMUM", lines, n.math("GREATER_THAN", d, .5 - w / step))
    n.link(n.add("ShaderNodeMix", {0: lines, 6: (.006, .034, .105, 1), 7: (.080, .260, .520, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMix", {0: lines, 6: (.004, .022, .070, 1), 7: (.10, .38, .80, 1)}, data_type="RGBA").outputs[2], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value, b.inputs["Roughness"].default_value = .55, .8
    st.box("board", (22, .1, 16), (0, 8, 4), grid, 0)
    st.box("floor", (22, 20, .1), (0, 0, -.05), st.surface("labfloor", (.010, .020, .040), (.030, .055, .095), (.12, .28), 1, .2), 0)
    # turntable
    X, Y = 1.45, 3.4
    met, rim = st.surface("standmetal", (.05, .06, .075), (.16, .18, .21), (.2, .35), 2, .1, metallic=.8), st.glow("standrim", (.20, .70, 1), 6)
    st.lathe("stand", [(0, 0), (1.75, 0), (1.75, .30), (1.60, .40), (0, .40)], met, 72).location = (X, Y, 0)
    st.lathe("standglow", [(1.66, .355), (1.70, .325), (1.72, .345), (1.68, .375)], rim, 90).location = (X, Y, 0)
    e = st.empty("turn", (X, Y, .40))
    m, n, b = st.material("ghostcat")
    face = n.add("ShaderNodeLayerWeight", {"Blend": .42}).outputs["Facing"]
    n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeBsdfTransparent", {"Color": (.82, .93, 1, 1)}).outputs[0], 1: n.add("ShaderNodeEmission", {"Color": (.24, .68, 1, 1), "Strength": n.math("ADD", .035, n.math("MULTIPLY", n.math("POWER", face, 2.6), 1.5))}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    K = 3.55
    c = ac._cat(None, (0, 0, 0), 0, K, mat=m, parent=e)
    for q in (c, *c.children_recursive):
        q.visible_shadow = False
    copper, hot, box, wire = st.surface("gadgetcopper", (.50, .22, .08), (.82, .44, .20), (.18, .3), 3, .1, metallic=.9), st.glow("gadgethot", (1, .42, .10), 10), st.surface("gadgetbox", (.16, .17, .18), (.34, .35, .37), (.25, .4), 3, .1, metallic=.7), st.glow("aerial", (1, .66, .20), 5)
    # microphone in the right ear, transmitter behind the neck, aerial down the back to the tail tip
    mic = Vector((.090, -.232, .945)) * K
    st.lathe("mic", [(0, .10), (.065, .10), (.080, .06), (.080, -.10), (0, -.10)], copper, 28, e).location = mic
    dr.ball("mictip", .058, hot, tuple(mic + Vector((0, -.02, .10))), e, 1, 18)
    tx = Vector((0, -.055, .70)) * K
    st.box("tx", (.42, .16, .30), tuple(tx), box, .03, parent=e)
    for i in range(3):
        st.box("chip", (.08, .03, .08), (tx.x - .12 + .12 * i, tx.y - .09, tx.z + .04), copper, .008, parent=e)
    dr.ball("txlight", .040, hot, (tx.x + .13, tx.y - .10, tx.z - .08), e, 1, 14)
    st.tube("lead", [tuple(mic + Vector((0, 0, -.08))), tuple(mic.lerp(tx, .5) + Vector((.10, .20, .06))), tuple(tx + Vector((.10, 0, .13)))], .017, copper, e)
    spine = [Vector(p) * K for p in ((0, .02, .665), (0, .10, .52), (0, .215, .40), (0, .30, .26), (.02, .335, .12), (.10, .345, .060), (.22, .265, .048), (.285, .10, .048), (.27, -.07, .048), (.19, -.17, .048))]
    st.tube("aerial", [tuple(p) for p in spine], .016, wire, e)
    pulse = [dr.ball("pulse", .050, hot, (0, 0, 0), e, 1, 14) for _ in range(4)]
    for f in range(0, F + 2, 2):                           # signal running down the wire; the stand turns slowly
        t = f / fps
        e.rotation_euler = (0, 0, -.55 + .20 * math.sin(t * .55))
        e.keyframe_insert("rotation_euler", frame=f)
        for i, o in enumerate(pulse):
            u = ((t * .42 + i / 4) % 1) * (len(spine) - 1)
            j = min(int(u), len(spine) - 2)
            o.location = spine[j].lerp(spine[j + 1], u - j)
            o.keyframe_insert("location", frame=f)
    # labels with leader lines, on glass in front
    ink = st.glow("label", (.80, .94, 1), 2.6)
    for text, x, z, (px, py, pz) in (("MICROPHONE", -1.55, 5.10, (X - .10, Y - .7, .4 + .96 * K)), ("TRANSMITTER", 3.02, 4.55, (X + .25, Y - .3, .4 + .70 * K)), ("ANTENNA", 3.30, 2.05, (X + .72, Y, .4 + .33 * K))):
        wow._text(text, .235, ink, (x, 3.0, z), extrude=.002)
        s_ = 1 if x < px else -1
        st.tube("leader", [(x + s_ * .10 * len(text), 3.0, z - .02), ((x + px) / 2 + s_ * .35, 3.0, (z + pz) / 2), (px, 3.0, pz)], .008, ink)
    # a workbench of parts at the side
    bench = st.surface("benchtop", (.030, .034, .040), (.085, .092, .105), (.3, .5), 2, .2)
    st.box("bench", (2.2, .95, .08), (-2.95, 4.9, 1.0), bench, .02)
    for sx in (-.95, .95):
        st.box("benchleg", (.10, .8, .96), (-2.95 + sx, 4.9, .48), bench, .02)
    _recorder(ctx, (-3.0, 5.0, 1.04), .95, .15)
    st.motes(120, ((-3, 5), (0, 7), (.4, 6)), .008, st.glow("bluedust", (.42, .78, 1), 2.6), F, (.03, 0, .08), 5)
    for p, en, c_ in (((X - 2.6, 1.6, 5.2), 260, (.40, .72, 1)), ((X + 2.6, 5.5, 4.2), 300, (.55, .40, 1))):
        o = st.light("POINT", p, (0, 0, 0), en, c_, .6)
        o.visible_camera = o.visible_glossy = False
    st.light("AREA", (-3.8, -4.8, 4.8), (.6, 1.2, 1), 210, (1, .84, .64), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -2.4, 5.0), (1.5, 3, 1.8), 240, (.55, .80, 1), 2.4).visible_glossy = False
    st.camera((-.45, -8.0, 2.4), (.20, 1, 2.85), ctx.move, ctx.amount, F, 29, (1.4, 3.0, 2.6), 6)
    st.grade(bloom=.52, threshold=1.0, exposure=.22)


def park_bench(ctx):
    """An October park across from an embassy: two men talking quietly on a bench, and a grey cat who seems to be listening."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(66)
    sky._daysky((.050, .190, .520), (.90, .86, .80), .95, .40)
    grass = st.surface("parkgrass", (.050, .078, .022), (.165, .200, .062), (.85, .97), 1.0, .8, 16)
    st.terrain("lawn", 90, 260, lambda x, y: .03 * st.fbm(x, y, 1.6, 4, 2) + .012, grass, (0, 34))
    path = dr.blocks("parkpath", (.190, .165, .130), (.360, .320, .260), (.090, .078, .060), (1.0, 1.0, 1.0), .45, .5, (.7, .9))
    st.box("path", (30, 3.6, .04), (0, .2, .035), path, .01)
    st.box("kerb", (30, .12, .10), (0, 2.05, .05), st.surface("kerbstone", (.20, .19, .17), (.40, .38, .34), (.75, .9)), .02)
    # the embassy behind the trees
    stone, slate, glass = st.surface("embassy", (.300, .270, .215), (.540, .495, .410), (.75, .92), 1.2, .4, 12), st.surface("slate", (.050, .058, .068), (.120, .135, .155), (.5, .7), 2, .4), st.surface("embglass", (.020, .030, .040), (.060, .080, .100), (.05, .12), 1, 0)
    E = st.empty("embassy", (2.6, 27, 0))
    st.box("body", (14, 6, 7.6), (0, 3, 3.8), stone, .03, parent=E)
    st.box("cornice", (14.5, 6.5, .35), (0, 3, 7.5), stone, .05, parent=E)
    st.mesh_obj("roof", [(-7.2, -.2, 7.7), (7.2, -.2, 7.7), (6.2, 1.6, 9.6), (-6.2, 1.6, 9.6), (6.2, 4.6, 9.6), (-6.2, 4.6, 9.6)], [(0, 1, 2, 3), (3, 2, 4, 5)], slate, False, E)
    for i in range(7):
        for z in (1.7, 4.0, 6.1):
            if i == 3 and z < 2:
                continue
            st.box("surround", (1.05, .16, 1.55), (-5.7 + 1.9 * i, -.03, z), stone, .03, parent=E)
            st.box("pane", (.78, .06, 1.28), (-5.7 + 1.9 * i, -.10, z), glass, .01, parent=E)
            st.box("mull", (.05, .06, 1.28), (-5.7 + 1.9 * i, -.14, z), stone, 0, parent=E)
    st.box("door", (1.3, .2, 2.5), (0, -.06, 1.25), slate, .03, parent=E)
    for s in (-1, 1):
        st.lathe("column", [(.26, 0), (.26, .2), (.19, .3), (.17, 3.0), (.26, 3.2), (.26, 3.35), (0, 3.35)], stone, 28, E).location = (s * 1.2, -1.2, 0)
    st.box("porch", (3.4, 1.6, .35), (0, -.7, 3.5), stone, .04, parent=E)
    st.tube("pole", [(3.6, -.9, 0), (3.6, -.9, 5.5), (3.6, -.9, 10.6)], .05, st.surface("poleiron", (.05, .05, .055), (.14, .14, .15), (.4, .6)), E)
    flag = st.surface("redflag", (.36, .012, .012), (.62, .040, .032), (.7, .9), 4, .3)
    nx, nz = 16, 8
    fl = [(3.65 + 2.1 * i / nx, -.9 + .16 * math.sin(i * .8) * i / nx, 9.0 + 1.35 * j / nz) for j in range(nz + 1) for i in range(nx + 1)]
    q = st.mesh_obj("flag", fl, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)], flag, True, E)
    w = q.modifiers.new("w", "WAVE")
    w.use_x, w.use_y, w.use_normal, w.height, w.width, w.narrowness, w.speed = True, False, False, .12, .9, 1.4, .10
    w.use_normal = True
    leaf = _autumn(26, 5, 7.5, 24, lambda x, y: abs(x - 2.4) < 2.2 and y < 13)
    _falling(ctx, leaf, 60, ((-5, 6), (-2, 10)))
    # iron lamp and bench
    iron, slat = st.surface("parkiron", (.010, .022, .016), (.035, .062, .048), (.35, .55), 3, .3, metallic=.5), gs._wood("benchslat", (.075, .036, .016), (.230, .120, .060))
    st.tube("lamppost", [(4.0, 3.0, 0), (4.0, 3.0, 2.0), (4.0, 3.0, 3.9)], .06, iron)
    dr.ball("globe", .24, st.surface("globe", (.62, .60, .52), (.82, .80, .72), (.1, .2), 2, 0), (4.0, 3.0, 4.1), None, 1.1, 28)
    BX, BY = 1.75, 2.75
    for i in range(4):
        st.box("seat", (2.7, .12, .045), (BX, BY - .22 + .14 * i, .56), slat, .012)
    for i in range(3):
        st.box("back", (2.7, .04, .12), (BX, BY + .33 + .03 * i, .78 + .17 * i), slat, .012, (-.16, 0, 0))
    for sx in (-1.2, 0, 1.2):
        st.tube("frame", [(BX + sx, BY - .28, 0), (BX + sx, BY - .25, .50), (BX + sx, BY + .26, .50), (BX + sx, BY + .42, 1.25)], .030, iron)
        st.tube("foot", [(BX + sx, BY + .34, 0), (BX + sx, BY + .28, .28), (BX + sx, BY + .24, .52)], .030, iron)
    # two men, seated: coat and bent legs built for it
    M = sun._folk()
    for i, (x, yaw, c) in enumerate(((-.55, .50, 1), (.55, -.50, 0))):
        g, h = _agent((BX + x, BY + .08, -.34), yaw, c, 1.06, ((.5, .9), (.9, .7)) if i == 0 else ((.9, .8), (.4, 1.0)), shades=i == 1)
        for o in list(g.children):
            if o.name.startswith(("leg", "boot")):
                bpy.data.objects.remove(o)
        tr, sh = st.surface("spypants", (0, 0, 0), (0, 0, 0)), st.surface("spyshoe", (0, 0, 0), (0, 0, 0))
        for s in (-1, 1):
            st.tube("thigh", [(s * .10, 0, .92), (s * .11, -.26, .93), (s * .11, -.50, .90)], .088, tr, g)
            st.tube("shin", [(s * .11, -.50, .90), (s * .11, -.52, .62), (s * .11, -.50, .39)], .066, tr, g)
            q = dr.ball("shoe", .078, sh, (s * .11, -.56, .37), g, .7, 14)
            q.scale = (.85, 1.8, .75)
        dr.swing(g, ctx, .10, 1.5, i * 2, 2, base=yaw)
    # the listener
    ac._cat(ctx, (.15, 1.05, .06), -.80, 1.18, "grey", 4, look=-.25)
    ring = [st.lathe("wave", [(.985, -.010), (1.0, 0), (.985, .010), (.970, 0), (.985, -.010)], _fade("soundwave%d" % i), 64) for i in range(4)]
    for i, o in enumerate(ring):                           # their words, floating over to one grey ear
        o.rotation_euler = (math.pi / 2 - .1, 0, .75)
        o.visible_shadow = False
        em = bpy.data.materials["soundwave%d" % i].node_tree.nodes["Emission"].inputs["Strength"]
        for f in range(0, F + 2, 2):
            u = (f / fps * .45 + i / 4) % 1
            o.location = (BX - .75 - .62 * u, BY - .75 - .52 * u, 1.36 - .36 * u)
            k = .26 - .18 * u
            o.scale = (k, k, k)
            em.default_value = .75 * math.sin(math.pi * u)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
            em.keyframe_insert("default_value", frame=f)
    st.light("SUN", (-5.5, -3.4, 4.6), (0, 3, 0), 3.2, (1, .80, .54), .02)
    st.light("AREA", (4.6, -4.8, 4.8), (1, 1, 1), 250, (.64, .80, 1), 3).visible_glossy = False
    st.camera((-.5, -8.1, 2.1), (.20, 2, 2.65), ctx.move, ctx.amount, F, 29, (1.4, 2.2, 1.2), 6)
    st.grade((.92, .88, .82), 24, 110, .28, .5, 1.0, .16)


def _fade(name):
    m, n, b = st.material(name)
    e = n.add("ShaderNodeEmission", {"Color": (1, .84, .42, 1), "Strength": 1.0})
    e.name = "Emission"
    n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeBsdfTransparent").outputs[0], 1: e.outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def spy_van(ctx):
    """Inside the listening van: tape reels turning, headphones on, and through the window their spy is walking off the wrong way."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(7)
    sky._daysky((.050, .170, .440), (.95, .86, .72), .8, .4)
    steel, dark, felt = st.surface("vansteel", (.055, .066, .070), (.125, .145, .152), (.35, .55), 1.5, .2, 14, metallic=.4), st.surface("vandark", (.010, .011, .013), (.032, .034, .038), (.5, .7), 3, .3), st.surface("vanfoam", (.030, .032, .036), (.080, .084, .092), (.9, 1), 8, .9, 30)
    Y = 5.2
    st.box("floor", (12, 18, .1), (0, -1, -.05), st.surface("vanfloor", (.030, .032, .034), (.085, .088, .092), (.35, .6), 5, .6, 30, metallic=.4), 0)
    for s in (-1, 1):                                      # ribbed walls curving into the roof
        N = 18
        for (nm, mat, off) in (("skin", steel, 0),):
            v = [(s * (4.6 - .55 * (i / N) ** 3 - (1.4 * max(0, (i / N - .80) / .2) ** 2)), y, 5.6 * i / N) for y in (-9, Y) for i in range(N + 1)]
            st.mesh_obj(nm, v, [(i, i + 1, N + 2 + i, N + 1 + i) for i in range(N)], mat)
        for y in range(-6, 5, 2):
            st.tube("rib", [(s * (4.56 - .55 * (i / N) ** 3 - (1.4 * max(0, (i / N - .80) / .2) ** 2)), y + .6, 5.6 * i / N) for i in range(N + 1)], .055, dark)
    st.box("roof", (7, 15, .1), (0, -2, 5.62), steel, 0)
    # back wall with two windows onto the park
    WIN = ((.95, 3.35, 2.0, 1.35), (3.35, 3.35, 1.65, 1.35))
    xs, zs = [-5, -.05, 1.95, 2.525, 4.175, 5], [0, 2.675, 4.025, 5.7]
    for i in range(5):
        for j in range(3):
            if j == 1 and i in (1, 3):
                continue
            st.box("back", (xs[i + 1] - xs[i], .12, zs[j + 1] - zs[j]), ((xs[i] + xs[i + 1]) / 2, Y, (zs[j] + zs[j + 1]) / 2), steel, 0)
    for x, z, w, h in WIN:
        for dx, dz, sx, sz in ((0, h / 2, w + .14, .09), (0, -h / 2, w + .14, .09), (-w / 2, 0, .09, h + .14), (w / 2, 0, .09, h + .14)):
            st.box("gasket", (sx, .20, sz), (x + dx, Y - .02, z + dz), dark, .02)
    # outside: lawn, trees, a sunny path, and the cat strolling away
    grass = st.surface("parkgrass", (.050, .078, .022), (.165, .200, .062), (.85, .97), 1.0, .8, 16)
    st.terrain("outside", 60, 160, lambda x, y: 2.72 + .055 * (y - 6) + .03 * st.fbm(x, y, 1.6, 4, 2), grass, (0, 36.2))
    zz = lambda y: 2.72 + .055 * (y - 6)
    _autumn(18, 11, 16, 30, z=lambda x, y: zz(y) - .1)
    st.mesh_obj("walk", [(-12, 8.4, zz(8.4) + .05), (14, 8.4, zz(8.4) + .05), (14, 9.9, zz(9.9) + .05), (-12, 9.9, zz(9.9) + .05)], [(0, 1, 2, 3)], st.surface("gravelwalk", (.24, .20, .15), (.46, .40, .31), (.85, .97), 5, .5))
    _walkcat(ctx, lambda t: (.15 + .40 * t, 9.0, zz(9.0) + .02, math.pi / 2 + .12 * math.sin(t)), 1.45, "grey", 4, 1.0)
    st.light("SUN", (-4, 2, 6), (1, 12, 0), 3.0, (1, .84, .60), .02)
    # console and machines
    st.box("console", (6.4, 1.0, .10), (1.6, 4.45, 1.32), dark, .03)
    st.box("consolefront", (6.4, .10, 1.28), (1.6, 4.05, .64), steel, .02)
    _recorder(ctx, (-.55, 4.62, 1.37), .92, .06)
    _recorder(ctx, (4.05, 4.62, 1.37), .80, -.12)
    amp, glow = st.surface("ampface", (.050, .054, .060), (.120, .128, .140), (.3, .5), 3, .2, metallic=.5), st.glow("vuglow", (1, .82, .50), 1.6)
    st.box("scope", (.95, .55, .75), (1.15, 4.65, 1.75), amp, .04)
    st.lathe("tubeface", [(0, .02), (.24, .01), (.28, 0), (0, 0)], st.surface("scopedark", (.003, .016, .010), (.006, .030, .018), (.05, .1)), 40).location = (1.0, 4.36, 1.80)
    bpy.context.scene.collection.objects[-1].rotation_euler = (math.pi / 2, 0, 0)
    trace = []
    for q in range(6):                                     # green waveform, six drawings shown in turn
        o = st.tube("trace", [(1.0 - .22 + .44 * i / 40, 4.335, 1.80 + .11 * math.sin(i * .9 + q) * math.sin(i * .23 + q * 1.7) * (.3 + .7 * abs(math.sin(q * 2.1)))) for i in range(41)], .0065, st.glow("tracegreen", (.20, 1, .42), 7))
        trace.append(o)
    for f in range(0, F + 3, 3):
        for q, o in enumerate(trace):
            o.location = (0, 0, 0 if (f // 3) % 6 == q else -50)
            o.keyframe_insert("location", frame=f)
    for o in trace:
        for c in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
            for k in c.keyframe_points:
                k.interpolation = "CONSTANT"
    for i in range(3):
        q = st.lathe("knob", [(0, .05), (.040, .05), (.046, 0), (0, 0)], dark, 20)
        q.location, q.rotation_euler = (1.45, 4.36, 1.60 + .17 * i), (math.pi / 2, 0, 0)
    st.box("radio", (.80, .5, .52), (2.55, 4.65, 1.63), amp, .03)
    st.box("dial", (.60, .02, .16), (2.55, 4.39, 1.72), glow, .01)
    for i in range(4):
        q = st.lathe("knob", [(0, .05), (.034, .05), (.040, 0), (0, 0)], dark, 20)
        q.location, q.rotation_euler = (2.28 + .18 * i, 4.39, 1.50), (math.pi / 2, 0, 0)
    for i in range(7):                                     # cables looping down
        x = -.4 + .75 * i
        st.tube("cable", [(x, 4.3, 1.30), (x + .10, 3.92, .75 + .1 * (i % 3)), (x + .5, 3.90, .55 + .12 * (i % 2)), (x + .8, 4.02, 1.25)], .022, dark)
    # two agents: one points at the window, one has his head in his hand
    a, h = _agent((1.55, 2.95, 0), math.pi - .25, 0, 1.10, ((.7, 1.0), (1.95, .15)), hat=False, shades=False, phones=True)
    b, h2 = _agent((3.05, 2.55, 0), -.65, 1, 1.10, ((.5, .9), (2.1, 1.75)), hat=False, shades=False, phones=True)
    dr.swing(a, ctx, .10, 1.8, 0, 2, base=math.pi - .25)
    for f in range(0, F + 3, 3):                           # shaking his head at it all
        t = f / fps
        b.rotation_euler = (.04, .02 * math.sin(t * 2), -.65 + .13 * math.sin(t * 2.6))
        b.keyframe_insert("rotation_euler", frame=f)
    st.lathe("cup", [(0, .01), (.055, .0), (.070, .15), (.062, .15), (.05, .02), (0, .02)], hoax._paper("papercup"), 24).location = (3.25, 4.18, 1.37)
    q = st.light("AREA", (1.6, 2.8, 5.3), (1.6, 3.6, 1.2), 420, (1, .80, .52), 1.4)
    q.visible_glossy = q.visible_camera = False
    st.box("striplamp", (1.8, .20, .08), (1.4, 3.0, 5.52), st.glow("vanlamp", (1, .84, .60), 5), .02)
    st.light("AREA", (-3.4, -4.8, 4.6), (.6, 1.5, 1), 380, (1, .86, .68), 2.4).visible_glossy = False
    st.light("AREA", (3.6, -2.4, 4.8), (1.6, 3, 1.4), 400, (.62, .82, 1), 2).visible_glossy = False
    st.camera((-.45, -7.6, 2.4), (.20, 1, 2.65), ctx.move, ctx.amount, F, 29, (1.5, 3.4, 2.1), 5)
    st.grade(bloom=.38, threshold=1.0, exposure=.36)


def cat_street(ctx):
    """A sixties street. show=stroll: the cat heads for the fish stall while two agents run after it. taxi: a yellow cab has stopped, and the cat walks past, tail up."""
    taxi, F, fps, r = ctx.p.get("show", "stroll") == "taxi", ctx.frames, ctx.fps, random.Random(61)
    sky._daysky((.030, .150, .500), (.60, .76, .98), .95, .30)
    tar = st.surface("asphalt", (.030, .030, .032), (.088, .087, .088), (.7, .9), .9, .5, 40)
    st.box("street", (40, 70, .1), (0, 25, -.05), tar, 0)
    white = st.surface("roadpaint", (.42, .41, .38), (.66, .65, .61), (.6, .85), 7, .3)
    walk = dr.blocks("sidewalk", (.17, .165, .155), (.330, .320, .300), (.075, .072, .068), (1.0, 1.0, 1.0), 1.1, .4, (.7, .9))
    for s in (-1, 1):
        st.box("pavement", (2.2, 60, .16), (s * 5.3, 22, .07), walk, .02)
        y = 2.0
        for i in range(7):
            w = r.uniform(3.6, 4.8)
            boston._tenement(s * 6.4, y + w / 2, w, r.uniform(6.4, 10.5), -s * math.pi / 2, i * 2 + (s > 0) + 100, lit=.10)
            y += w
    boston._tenement(-.5, 36, 9, 10, 0, 131, lit=.1)
    if taxi:
        for i in range(9):                                 # the crossing
            st.box("zebra", (.52, 2.3, .012), (-4 + 1.0 * i, 1.9, .006), white, 0)
        yel = st.surface("cabyellow", (.62, .33, .010), (.86, .52, .035), (.12, .22), .8, .05)
        c = _car((2.35, 6.3, 0), -.10, yel, 1.08, True)
        c.rotation_euler = (-.018, 0, -.10)
        for f in range(0, F + 2, 2):                       # rocking on its springs after the stop
            t = f / fps
            c.rotation_euler = (-.030 * math.exp(-t * .8) * math.cos(t * 6), 0, -.10)
            c.keyframe_insert("rotation_euler", frame=f)
        _agent((-.45, 5.0, 0), .55, 0, 1.08, ((2.7, .3), (2.6, .4)))
        g, h = _agent((4.45, 4.4, .15), -.35, 1, 1.06, ((.6, 1.9), (.6, 1.9)), shades=False)
        for s in (-.33, .33):
            st.tube("skid", [(2.7 + s * 2.4, 13.5, .008), (2.55 + s * 2.4, 11, .008), (2.45 + s * 2.4, 8.2, .008)], .05, st.surface("skid", (.006, .006, .006), (.014, .014, .014))).scale = (1, 1, .1)
        _walkcat(ctx, lambda t: (.55 + .20 * t, 2.35, .012, math.pi / 2 - .30), 1.55, "grey", 4, .85, -.55)
    else:
        for i in range(10):
            st.box("dash", (.14, 1.6, .012), (-.2, 1 + 3.6 * i, .006), white, 0)
        for x, y, col in ((-3.35, 8.5, ((.020, .055, .070), (.055, .125, .155))), (-3.35, 15.5, ((.13, .015, .013), (.28, .040, .034))), (3.4, 18, ((.09, .10, .10), (.24, .26, .26)))):
            _car((x, y, 0), 0, st.surface("paint%d" % int(y), *col, (.10, .2), .8, .05), 1.02, lit=False)
        # the fish stall
        SX, SY = 3.35, 3.6
        wood, ice = gs._wood("stallwood", (.060, .060, .055), (.175, .180, .165)), st.surface("crushedice", (.52, .62, .68), (.82, .88, .90), (.08, .2), 14, .9, 30)
        e = st.empty("stall", (SX, SY, 0))
        e.rotation_euler = (0, 0, -.28)
        st.box("counter", (2.6, 1.0, .85), (0, 0, .43), wood, .03, parent=e)
        st.box("tray", (2.5, .95, .12), (0, -.02, .92), ice, .03, (.22, 0, 0), e)
        stripes = [st.surface("stripe%d" % i, tuple(q * .6 for q in c), c, (.75, .92), 3, .3, 26) for i, c in enumerate(((.05, .24, .42), (.78, .77, .72)))]
        for i in range(8):
            x = -1.4 + .35 * i
            st.mesh_obj("awn", [(x, -.95, 2.35), (x + .35, -.95, 2.35), (x + .35, .55, 2.85), (x, .55, 2.85)], [(0, 1, 2, 3)], stripes[i % 2], False, e).modifiers.new("t", "SOLIDIFY").thickness = .02
            st.mesh_obj("frill", [(x, -.95, 2.35), (x + .35, -.95, 2.35), (x + .175, -.96, 2.12)], [(0, 1, 2)], stripes[i % 2], False, e)
        for sx in (-1.35, 1.35):
            for sy, z in ((-.9, 2.35), (.5, 2.82)):
                st.tube("post", [(sx, sy, 0), (sx, sy, 1.2), (sx, sy, z)], .030, wood, e)
        st.box("sign", (1.5, .05, .42), (0, -.99, 2.62), st.surface("signblue", (.012, .050, .11), (.030, .10, .20), (.3, .5)), .02, parent=e)
        wow._text("FISH", .32, white, (0, -1.02, 2.62), parent=e, extrude=.008)
        silver = [st.surface("fishskin%d" % i, a, b, (.12, .25), 9, .2, metallic=.5) for i, (a, b) in enumerate((((.16, .20, .24), (.46, .52, .56)), ((.30, .12, .09), (.62, .34, .27))))]
        for i in range(17):
            v, f = [], []
            ac._blob(v, f, (0, 0, 0), (.17, .062, .040))
            k = len(v)
            v += [(.155, 0, 0), (.265, .075, .0), (.235, 0, 0), (.265, -.075, 0)]
            f += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
            o = st.mesh_obj("fish", v, f, silver[i % 5 == 0], True, e)
            o.location, o.rotation_euler, o.scale = (-1.05 + .26 * (i % 9), -.30 + .38 * (i // 9), .94 + .10 * (i // 9) + .02), (.22, 0, 1.25 + r.uniform(-.2, .2)), (1.25,) * 3
        M = sun._folk()
        g, h = sun._man((SX + .25, SY + .95, 0), -.28, st.surface("fishapron", (.42, .43, .42), (.66, .67, .65), (.8, .95), 3, .4, 20), M["pants"], M["skin"], st.surface("strawhat", (.36, .27, .13), (.62, .49, .27), (.8, .95), 6, .6), 1.12, ((.8, .9), (2.6, .3)), M["beard"])
        dr.swing(h[1], ctx, .35, 5, 0, 2)
        dr.swing(g, ctx, .08, 1.3, 1, 2, base=-.28)
        _walkcat(ctx, lambda t: (.35 + .30 * t, 2.55 - .03 * t, .012, math.pi / 2 - .15), 1.45, "grey", 4, 1.05, -.40)
        for i, (x, y, v_, c) in enumerate(((-1.35, 4.6, .34, 0), (-2.35, 6.0, .36, 1))):   # agents on the run
            g, h = _agent((x, y, 0), 1.15, c, 1.10, ((1.5, .7), (-.5, 1.1)))
            legs = [o for o in g.children if o.name.startswith(("leg", "boot"))]
            hips = []
            for q in range(2):
                e = st.empty("hip", (0, 0, .92), g)
                for o in legs[q * 2:q * 2 + 2]:
                    o.parent = e
                    o.location.z -= .92
                hips.append(e)
            sh = [q for q in g.children if q.name.startswith("shoulder")]
            for f in range(0, F + 2, 2):
                t = f / fps
                a = t * 7.5 + i
                g.location = (x + v_ * t, y - .10 * t, .055 * abs(math.sin(a)))
                g.rotation_euler = (.24, 0, 1.15)
                g.keyframe_insert("location", frame=f)
                g.keyframe_insert("rotation_euler", frame=f)
                for q, e in enumerate(hips):
                    e.rotation_euler = (.75 * math.sin(a + math.pi * q), 0, 0)
                    e.keyframe_insert("rotation_euler", frame=f)
                for q, e in enumerate(sh):
                    e.rotation_euler = (-.4 - .8 * math.sin(a + math.pi * (1 - q)) * -1, 0, 0)
                    e.keyframe_insert("rotation_euler", frame=f)
    iron, red = st.surface("streetiron", (.012, .012, .013), (.045, .045, .046), (.45, .65), 4, .3, metallic=.5), st.surface("hydrant", (.30, .020, .016), (.56, .060, .045), (.3, .5), 4, .3)
    st.lathe("hydrant", [(0, .92), (.07, .90), (.14, .82), (.16, .72), (.12, .70), (.12, .18), (.17, .16), (.17, 0), (0, 0)], red, 28).location = (-4.5, 3.0, .14)
    for y in (7.0, 17.0):
        for s in (-1, 1):
            st.tube("lamp", [(s * 4.45, y, 0), (s * 4.45, y, 3.2), (s * 4.45, y, 5.4), (s * 4.05, y, 5.9), (s * 3.4, y, 5.95)], .055, iron)
            dr.ball("head", .20, iron, (s * 3.3, y, 5.90), None, .5, 18)
    st.motes(50, ((-4, 5), (0, 9), (.3, 4)), .008, st.glow("citydust", (1, .9, .7), 1.6), F, (.2, 0, .05), 5)
    st.light("SUN", (-4.2, -4.4, 6.0), (0, 3, 0), 3.4, (1, .88, .68), .02)
    st.light("AREA", (4.6, -4.8, 4.8), (1, 1, 1), 250, (.64, .80, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.1), (.20, 2, 2.60), ctx.move, ctx.amount, F, 29, (1.4, 2.6, 1.0), 6)
    st.grade((.62, .76, .95), 26, 110, .24, .5, 1.0, .06)


def cat_nap(ctx):
    """Retired: a warm room on a rainy night, the secret memo on the desk, and the cat fast asleep on top of the spy machine."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(67)
    st.world_color((.014, .014, .020), 1)
    wall, wood, dark = st.surface("denwall", (.060, .072, .058), (.130, .150, .122), (.85, .95), 1, .2, 10), gs._wood("denwood", (.060, .030, .014), (.190, .105, .052)), gs._wood("dendark", (.024, .013, .008), (.078, .042, .024))
    st.box("floor", (16, 16, .1), (0, 0, -.05), gs._planks("denfloor", (.060, .034, .018), (.180, .108, .060), .28), 0)
    Y = 4.8
    WX, WZ, WW, WH = -.1, 4.15, 2.5, 2.3
    for x0, x1, z0, z1 in ((-9, WX - WW / 2, 0, 9), (WX + WW / 2, 9, 0, 9), (WX - WW / 2, WX + WW / 2, 0, WZ - WH / 2), (WX - WW / 2, WX + WW / 2, WZ + WH / 2, 9)):
        st.box("wall", (x1 - x0, .2, z1 - z0), ((x0 + x1) / 2, Y + .1, (z0 + z1) / 2), wall, 0)
    st.box("ceiling", (18, 16, .1), (0, -3, 7.2), wall, 0)
    st.box("skirt", (18, .10, .35), (0, Y - .02, .17), dark, .02)
    # rainy window over the city
    for x in (WX - WW / 2, WX, WX + WW / 2):
        st.box("bar", (.10, .16, WH + .1), (x, Y, WZ), wood, .02)
    for z in (WZ - WH / 2, WZ, WZ + WH / 2):
        st.box("bar", (WW + .1, .16, .10), (WX, Y, z), wood, .02)
    st.box("sill", (WW + .5, .42, .10), (WX, Y - .16, WZ - WH / 2 - .08), wood, .03)
    st.box("nightsky", (40, .1, 26), (0, 40, 9), st.glow("nightcity", (.030, .050, .120), .9), 0)
    blk = st.surface("skyline", (.004, .005, .010), (.012, .015, .026))
    for i in range(26):
        x, w, h = -12 + i * .95, r.uniform(.8, 1.5), r.uniform(3.5, 9.5)
        st.box("tower", (w, 1, h), (x, 26 + (i % 3) * 2, h / 2 - .5), blk, 0)
        for q in range(14):
            if r.random() < .7:
                st.box("lit", (.13, .02, .18), (x + r.choice((-.3, 0, .3)) * w, 25.45 + (i % 3) * 2, r.uniform(1.5, h - .8)), st.glow("cityglow", (1, .70, .34), 5), 0)
    drop = dr.glass("raindrop", (.8, .9, 1), 1.0)
    for i in range(90):
        x, z = WX + r.uniform(-.48, .48) * WW, WZ + r.uniform(-.5, .5) * WH
        o = dr.ball("drop", r.uniform(.010, .022), drop, (x, Y + .06, z), None, 1.4, 10)
        o.visible_shadow = False
        if i % 3 == 0:
            sp = r.uniform(.15, .5)
            for f in range(0, F + 4, 4):
                o.location = (x + .01 * math.sin(f * .2 + i), Y + .06, WZ - WH / 2 + (z - WZ + WH / 2 - sp * f / fps) % WH)
                o.keyframe_insert("location", frame=f)
    # sideboard, the machine, and its new owner
    X, Yd, T = 1.65, 3.55, 1.12
    st.box("top", (3.7, 1.15, .10), (X, Yd, T - .05), wood, .03)
    st.box("body", (3.5, 1.0, T - .30), (X, Yd + .02, (T - .30) / 2 + .20), dark, .03)
    for i in range(3):
        st.box("front", (1.08, .04, T - .46), (X - 1.15 + 1.15 * i, Yd - .49, (T - .46) / 2 + .27), wood, .02)
        dr.ball("knob", .032, st.bronze("denknob", .02, 6), (X - .75 + 1.15 * i, Yd - .53, .72), None, 1, 14)
    for sx in (-1.6, 1.6):
        for sy in (-.4, .4):
            st.tube("foot", [(X + sx, Yd + sy, .24), (X + sx, Yd + sy, .12), (X + sx * 1.02, Yd + sy, 0)], .04, dark)
    rec = _recorder(ctx, (X + .25, Yd + .05, T), 1.12, -.06)
    st.box("blanket", (1.30, .62, .05), (X + .25, Yd + .04, T + 1.42), st.surface("plaid", (.20, .030, .022), (.42, .085, .060), (.85, .97), 5, .6, 20), .02, (0, 0, -.06))
    _napcat(ctx, (X + .25, Yd - .02, T + 1.445), -.10, 1.75, "grey")
    # the memo
    e = st.empty("memo", (X - 1.15, Yd - .12, T + .50))
    e.rotation_euler = (-.28, 0, .16)
    paper, ink, red = hoax._paper("memopaper"), st.surface("memoink", (.012, .012, .012), (.035, .035, .035)), st.surface("stampred", (.45, .015, .015), (.75, .05, .04))
    st.box("sheet", (.80, .012, 1.04), (0, 0, 0), paper, .003, parent=e)
    wow._text("SECRET", .135, red, (0, -.010, .40), parent=e, extrude=.001)
    wow._text("TRAINED CATS", .078, ink, (0, -.010, .255), parent=e, extrude=.001)
    for i in range(13):
        if i in (2, 3, 7, 10):
            st.box("redact", (.60 if i != 7 else .34, .003, .036), (0 if i != 7 else -.13, -.009, .16 - .046 * i), ink, 0, parent=e)
        else:
            st.box("line", (r.uniform(.42, .62), .002, .009), (-.02, -.009, .16 - .046 * i), ink, 0, parent=e)
    wow._text("1967", .085, ink, (.22, -.010, -.455), parent=e, extrude=.001)
    # lamp, armchair corner, rug, a bowl
    brass = st.bronze("denbrass", .02, 6)
    st.lathe("lampfoot", [(0, .03), (.17, .02), (.18, 0), (0, 0)], brass, 36).location = (X + 1.45, Yd + .1, T)
    st.tube("stem", [(X + 1.45, Yd + .1, T), (X + 1.45, Yd + .1, T + .4), (X + 1.45, Yd + .1, T + .82)], .022, brass)
    st.lathe("shade", [(.24, .42), (.42, 0), (.41, 0), (.23, .42)], st.glow("denshade", (1, .62, .28), 1.9), 44).location = (X + 1.45, Yd + .1, T + .72)
    o = st.light("POINT", (X + 1.45, Yd - .2, T + .95), (0, 0, 0), 130, (1, .66, .34), .3)
    o.visible_camera = o.visible_glossy = False
    st.lathe("rug", [(0, .02), (2.3, .02), (2.35, .01), (2.3, 0)], st.surface("rug", (.115, .030, .022), (.270, .085, .058), (.95, 1), 1.6, .9, 40), 80).location = (.6, .6, .002)
    st.lathe("rugring", [(1.75, .026), (1.95, .026), (1.95, .02), (1.75, .02)], st.surface("rugcream", (.32, .25, .15), (.52, .43, .29), (.95, 1), 3, .8, 40), 80).location = (.6, .6, .002)
    st.lathe("bowl", [(0, .03), (.16, .03), (.20, .12), (.235, .12), (.27, 0), (0, 0)], st.surface("bowlred", (.32, .025, .020), (.58, .07, .05), (.1, .2)), 40).location = (1.75, 1.35, .025)
    for i in range(26):
        o = st.rock("kibble", (.030, .030, .020), st.surface("kibble", (.12, .055, .020), (.26, .130, .055), (.8, .95)), i % 4, 1, .3)
        o.location = (1.75 + r.uniform(-.13, .13), 1.35 + r.uniform(-.13, .13), .125 + r.uniform(0, .03))
    st.lathe("ball", [(0, 0)] + [(.13 * math.sin(math.pi * i / 16), .13 - .13 * math.cos(math.pi * i / 16)) for i in range(1, 16)] + [(0, .26)], st.surface("yarn", (.05, .20, .24), (.13, .40, .46), (.9, 1), 14, .9, 40), 32).location = (.75, .85, .025)
    for i, (x, z, w, h) in enumerate(((3.15, 4.55, .95, 1.15), (4.15, 4.15, .72, .85))):   # framed medals and a portrait of the agent
        st.box("frame", (w, .07, h), (x, Y - .04, z), dark, .02)
        st.box("mount", (w - .14, .02, h - .14), (x, Y - .085, z), paper, .005)
        if i == 0:
            hoaxcat = ac._cat(None, (x, Y - .20, z - .36), 0, .72, "grey", 4)
            hoaxcat.scale = (.72, .14, .72)
        else:
            st.lathe("medal", [(0, .02), (.13, .02), (.15, 0), (0, 0)], brass, 30).location = (x, Y - .10, z - .10)
            bpy.context.scene.collection.objects[-1].rotation_euler = (math.pi / 2, 0, 0)
            st.mesh_obj("ribbon", [(x - .09, Y - .10, z + .25), (x + .09, Y - .10, z + .25), (x + .03, Y - .10, z + .03), (x - .03, Y - .10, z + .03)], [(0, 1, 2, 3)], red, False)
    st.motes(80, ((-3, 4), (-1, 4), (.8, 5)), .006, st.glow("dendust", (1, .80, .50), 1.6), F, (.03, 0, .03), 5)
    st.light("AREA", (-3.6, -4.6, 4.4), (.7, 1.5, 1.2), 230, (1, .82, .58), 2.4).visible_glossy = False
    st.light("AREA", (4.4, -2.4, 5.0), (1.8, 3.2, 1.8), 250, (1, .74, .46), 2).visible_glossy = False
    st.light("AREA", (WX, Y - .5, WZ), (.2, 0, 0), 90, (.42, .60, 1), 2).visible_glossy = False
    st.camera((-.4, -7.5, 2.4), (.20, 1, 2.60), ctx.move, ctx.amount, F, 30, (1.7, 3.2, 2.1), 5)
    st.grade(bloom=.40, threshold=1.0, exposure=.30)


ALL = (spy_office, cat_gadget, park_bench, spy_van, cat_street, cat_nap)
ROOM = ((1, .84, .62), (.62, .82, 1), .9)
OCT = ((1, .82, .58), (.62, .80, 1), .95)
BLUE = ((1, .84, .64), (.45, .75, 1), .9)
SETS = {
    "spy_office": dict(hero=(1.5, 2.3, 1.5), at=(-1.10, -2.3, 0), scale=.80, yaw=30, look=(1.5, 2.3, 1.7), outfit="none", act="lean_in", cam=((-.45, -7.8, 2.3), (.20, 1, 2.65), 29), calm=.35, front=dict(at=(-.8, -2.9, 0), yaw=0), light=ROOM),
    "cat_gadget": dict(hero=(1.45, 3.2, 2.4), at=(-1.10, -2.4, 0), scale=.80, yaw=28, look=(1.45, 3.2, 2.8), outfit="none", act="amazed", cam=((-.45, -8.0, 2.4), (.20, 1, 2.85), 29), calm=.35, front=dict(at=(-.8, -3.0, 0), yaw=0), light=BLUE),
    "park_bench": dict(hero=(1.3, 2.3, 1.2), at=(-1.10, -2.5, None), scale=.80, yaw=28, look=(1.3, 2.3, 1.4), outfit="none", act="lean_in", cam=((-.5, -8.1, 2.1), (.20, 2, 2.65), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=OCT),
    "spy_van": dict(hero=(1.5, 4.2, 2.4), at=(-1.10, -2.2, 0), scale=.80, yaw=28, look=(1.5, 4.5, 3.0), outfit="none", act="point", cam=((-.45, -7.6, 2.4), (.20, 1, 2.65), 29), calm=.35, front=dict(at=(-.8, -2.8, 0), yaw=0), light=ROOM),
    "cat_street": dict(hero=(1.3, 2.5, 1.0), at=(-1.10, -2.5, 0), scale=.80, yaw=28, look=(1.3, 2.4, 1.1), outfit="none", act="point", cam=((-.5, -8.0, 2.1), (.20, 2, 2.60), 29), calm=.35, front=dict(at=(-.85, -3.1, 0), yaw=0), light=OCT),
    "cat_nap": dict(hero=(1.7, 3.2, 2.2), at=(-1.05, -2.0, 0), scale=.80, yaw=30, look=(1.7, 3.3, 2.9), outfit="none", act="lean_in", cam=((-.4, -7.5, 2.4), (.20, 1, 2.60), 30), calm=.35, front=dict(at=(-.8, -2.6, 0), yaw=0), light=ROOM),
}
