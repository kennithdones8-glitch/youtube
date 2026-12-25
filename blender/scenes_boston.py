"""Boston, January 1919: the leaking steel tank, the wave of molasses, the warning nobody heard, the rescue, and the street on a summer day long after."""
import math
import random

import bpy
from mathutils import Vector, noise

import dressing as dr
import scenes_sky as sky
import scenes_sun as sun
import studio as st

TAU = math.tau


def _syrup():
    m, n, b = st.material("molasses")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, .5, 1)}).outputs[0], "Scale": 1.3, "Detail": 5, "Distortion": 1.8}).outputs[0]
    n.link(n.ramp(a, [(.35, (.020, .006, .002)), (.55, (.075, .024, .006)), (.72, (.200, .075, .018))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .09
    b.inputs["Coat Weight"].default_value = .6
    b.inputs["Coat Roughness"].default_value = .04
    n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": .30, "Distance": .10}).outputs[0], b.inputs["Normal"])
    return m


def _brick(i=0):
    a, b = (((.085, .030, .020), (.235, .090, .060)), ((.115, .055, .036), (.290, .155, .105)), ((.060, .038, .032), (.170, .110, .088)))[i % 3]
    return dr.blocks("brick%d" % i, a, b, (.15, .135, .115), (3.2, 3.2, 3.2), 1.0, .6, (.75, .92))


def _tenement(x, y, w, h, yaw, seed, d=3.4, lit=.3):
    """A brick North End building: sash windows with stone sills, cornice, a shop below."""
    r = random.Random(seed)
    e = st.empty("tenement", (x, y, 0))
    e.rotation_euler = (0, 0, yaw)
    stone, frame = st.surface("sandstone", (.17, .145, .115), (.36, .32, .26), (.75, .92), 2, .4, 14), st.surface("sashpaint", (.055, .070, .055), (.130, .155, .125), (.5, .7), 3, .2)
    dark, glow = st.surface("nightglass", (.012, .016, .022), (.030, .038, .050), (.05, .12), 2, 0), st.glow("lampglass", (1, .62, .30), .9)
    st.box("body", (w, d, h), (0, d / 2, h / 2), _brick(seed), 0, parent=e)
    st.box("cornice", (w + .24, .34, .22), (0, -.06, h - .02), stone, .03, parent=e)
    for i in range(int(w / .42)):
        st.box("dentil", (.13, .16, .14), (-w / 2 + .22 + i * .42, -.10, h - .22), stone, .01, parent=e)
    n = max(2, round(w / 1.15))
    for fl in range(int((h - 2.3) / 1.55)):
        for i in range(n):
            px, pz = -w / 2 + (i + .5) * w / n, 3.05 + fl * 1.55
            st.box("pane", (.62, .03, 1.0), (px, -.02, pz), glow if r.random() < lit else dark, 0, parent=e)
            st.box("sill", (.82, .16, .09), (px, -.06, pz - .55), stone, .015, parent=e)
            st.box("lintel", (.82, .08, .16), (px, -.03, pz + .58), stone, .015, parent=e)
            for dx, dz, sx, sz in ((.31, 0, .05, 1.0), (-.31, 0, .05, 1.0), (0, 0, .62, .05), (0, .48, .62, .05)):
                st.box("sash", (sx, .06, sz), (px + dx, -.04, pz + dz), frame, .006, parent=e)
    st.box("shop", (w - .5, .05, 1.35), (0, -.03, 1.25), glow if r.random() < .4 else dark, 0, parent=e)
    for i in range(5):
        st.box("mullion", (.07, .09, 1.5), (-w / 2 + .25 + i * (w - .5) / 4, -.06, 1.25), frame, .01, parent=e)
    st.box("fascia", (w - .2, .14, .36), (0, -.08, 2.15), frame, .02, parent=e)
    st.box("plinth", (w - .1, .14, .52), (0, -.06, .26), stone, .02, parent=e)
    return e


def _tank(ctx, x, y, burst=None):
    """The tank: seven rings of riveted steel plates, fifty feet high. burst: second at which the plates fly."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1915)
    R, H = 4.6, 7.4
    m, n, b = st.material("tanksteel")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .9, "Detail": 9, "Roughness": .65}).outputs[0]
    s = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (3, 3, .16)}).outputs[0], "Scale": 1.6, "Detail": 6}).outputs[0]
    paint = n.ramp(a, [(.35, (.050, .058, .064)), (.60, (.140, .150, .155)), (.74, (.170, .085, .045))])
    run = n.add("ShaderNodeMapRange", {"Value": s, "From Min": .56, "From Max": .70}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: run, 6: paint, 7: (.045, .016, .005, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    n.link(n.math("SUBTRACT", .62, n.math("MULTIPLY", run, .48)), b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = .35
    n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": .25, "Distance": .05}).outputs[0], b.inputs["Normal"])
    rows, cols = 7, 18
    C = Vector((x, y, 0))
    rv, rf = [], []                                        # all rivets in one mesh, for the plates that never move
    for j in range(rows):
        z0, z1 = j * H / rows, (j + 1) * H / rows
        for i in range(cols):
            a0, a1 = TAU * (i + .5 * (j % 2)) / cols, TAU * (i + 1 + .5 * (j % 2)) / cols
            mid = (a0 + a1) / 2
            c = Vector((R * math.cos(mid), R * math.sin(mid), (z0 + z1) / 2))
            front = math.sin(mid) < .35                    # the side that faces us
            v, f = [], []
            for q in range(7):
                t = a0 + (a1 - a0) * q / 6
                for z in (z0 - .03, z1 + .03):
                    v.append((R * math.cos(t) - c.x, R * math.sin(t) - c.y, z - c.z))
                if q:
                    f.append((2 * q - 2, 2 * q, 2 * q + 1, 2 * q - 1))
            fly = burst is not None and front
            riv = []
            if front:
                for q in range(13):
                    t = a0 + (a1 - a0) * q / 12
                    riv += [(t, z0 + .10), (t, z0 + .22)]
                for q in range(7):
                    riv.append((a0 + .012, z0 + (z1 - z0) * (q + .5) / 7))
            tv, tf = (v, f) if fly else (rv, rf)
            for t, z in riv:                               # a rivet: small four-sided stud
                o = Vector((math.cos(t), math.sin(t), 0))
                tg = Vector((-math.sin(t), math.cos(t), 0)) * .034
                p = Vector((R * math.cos(t), R * math.sin(t), z)) - (c if fly else Vector((0, 0, 0)))
                k = len(tv)
                tv += [tuple(p + tg), tuple(p + Vector((0, 0, .034))), tuple(p - tg), tuple(p - Vector((0, 0, .034))), tuple(p + o * .035)]
                tf += [(k, k + 1, k + 4), (k + 1, k + 2, k + 4), (k + 2, k + 3, k + 4), (k + 3, k, k + 4)]
            o = st.mesh_obj("plate", v, f, m, False)
            o.modifiers.new("t", "SOLIDIFY").thickness = .05
            o.location = C + c
            if fly:
                out = Vector((math.cos(mid), math.sin(mid), 0))
                vel = out * r.uniform(3.2, 6.2) + Vector((r.uniform(-.6, .6), 0, r.uniform(.6, 3.2) * (1 - j / 9)))
                w = (r.uniform(-2.2, 2.2), r.uniform(-1.6, 1.6), r.uniform(-1.5, 1.5))
                dl = burst + .05 * j + .02 * abs(i - 13)
                for fr in range(0, F + 2, 2):
                    t = max(0, fr / fps - dl)
                    p = C + c + vel * t + Vector((0, 0, -3.6 * t * t))
                    land = p.z < .5
                    p.z = max(p.z, .5)
                    o.location = p
                    o.keyframe_insert("location", frame=fr)
                    if not land or t == 0:
                        o.rotation_euler = [q * t for q in w]
                        o.keyframe_insert("rotation_euler", frame=fr)
    if rv:
        st.mesh_obj("rivets", rv, rf, m, False).location = C
    iron = st.surface("ladderiron", (.016, .016, .018), (.055, .055, .060), (.5, .7), 5, .3, metallic=.5)
    if burst is None:
        st.lathe("roof", [(0, H + .85), (2.2, H + .62), (R + .12, H + .05), (R + .12, H - .06), (0, H - .06)], m, 72).location = (x, y, 0)
        a = -math.pi / 2 - .62                             # ladder on the near side
        o, tg = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        for s_ in (-1, 1):
            p = C + o * (R + .22) + tg * .20 * s_
            st.tube("rail", [(p.x, p.y, 0), (p.x, p.y, H / 2), (p.x, p.y, H + .6)], .024, iron)
        for i in range(26):
            p = C + o * (R + .22) + Vector((0, 0, .25 + i * .29))
            st.tube("rung", [tuple(p - tg * .2), tuple(p), tuple(p + tg * .2)], .016, iron)
        for i in range(30):                                # rail round the top
            t = TAU * i / 30
            st.tube("stanchion", [(x + R * math.cos(t), y + R * math.sin(t), H), (x + R * math.cos(t), y + R * math.sin(t), H + .3), (x + R * math.cos(t), y + R * math.sin(t), H + .55)], .016, iron)
        st.tube("toprail", [(x + R * math.cos(TAU * i / 48), y + R * math.sin(TAU * i / 48), H + .55) for i in range(49)], .018, iron)
    return R, H


def _railway(x0, x1, y, z=4.3):
    """The elevated railway: riveted columns, lattice girders, sleepers and a train car."""
    iron = st.surface("eliron", (.030, .040, .036), (.090, .110, .098), (.55, .8), 3, .4, 16, metallic=.35)
    tie = st.surface("sleeper", (.040, .028, .020), (.120, .085, .060), (.8, .95), 3, .6, 16)
    n = int((x1 - x0) / 3.6)
    for i in range(n + 1):
        x = x0 + i * 3.6
        for dy in (-.9, .9):
            st.box("column", (.26, .26, z - .3), (x, y + dy, (z - .3) / 2), iron, .02)
            st.box("foot", (.52, .52, .18), (x, y + dy, .09), iron, .02)
            for s in (-1, 1):
                st.tube("brace", [(x, y + dy, z - 1.2), (x + s * .35, y + dy, z - .75), (x + s * .85, y + dy, z - .38)], .045, iron)
        st.box("cross", (.22, 2.3, .30), (x, y, z - .30), iron, .02)
    L = x1 - x0
    for dy in (-1.0, 1.0):
        for dz in (-.34, .16):
            st.box("chord", (L, .12, .10), ((x0 + x1) / 2, y + dy, z + dz), iron, .01)
        k = int(L / .5)
        for i in range(k):
            xa = x0 + i * L / k
            st.tube("web", [(xa, y + dy, z - .32), (xa + .25, y + dy, z - .09), (xa + .5, y + dy, z + .14)] if i % 2 else [(xa, y + dy, z + .14), (xa + .25, y + dy, z - .09), (xa + .5, y + dy, z - .32)], .022, iron)
    for i in range(int(L / .4)):
        st.box("tie", (.16, 2.5, .10), (x0 + i * .4, y, z + .26), tie, .01)
    for dy in (-.55, .55):
        st.box("rail", (L, .06, .10), ((x0 + x1) / 2, y + dy, z + .36), iron, 0)


def _wagon(x, y, yaw, broken=False):
    wood, iron = sun._panel("wagonwood", (.075, .040, .022), (.215, .130, .075)), st.surface("wheeliron", (.02, .02, .022), (.07, .07, .075), (.5, .7), 5, .3, metallic=.5)
    e = st.empty("wagon", (x, y, .0))
    e.rotation_euler = (0, .42 if broken else 0, yaw)
    st.box("bed", (1.1, 2.1, .10), (0, 0, .78), wood, .01, parent=e)
    for s in (-1, 1):
        for z in (.93, 1.12):
            st.box("side", (.05, 2.1, .15), (s * .54, 0, z), wood, .01, parent=e)
        for yy, R in ((-.75, .42), (.70, .50)):
            w = st.empty("w", (s * .68, yy, R), e)
            st.lathe("rim", [(R * .86, -.04), (R, -.04), (R, .04), (R * .86, .04), (R * .86, -.04)], iron, 36, w).rotation_euler = (0, math.pi / 2, 0)
            st.lathe("hub", [(0, -.10), (.08, -.09), (.08, .09), (0, .10)], wood, 16, w).rotation_euler = (0, math.pi / 2, 0)
            for i in range(10):
                a = TAU * i / 10
                st.tube("spoke", [(0, 0, 0), (0, R * .45 * math.cos(a), R * .45 * math.sin(a)), (0, R * .9 * math.cos(a), R * .9 * math.sin(a))], .020, wood, w)
    return e


def _barrel(loc, rot=(0, 0, 0), k=1.0, parent=None):
    wood, iron = sun._panel("stave", (.090, .050, .026), (.245, .150, .085)), st.surface("hoopiron", (.02, .02, .022), (.07, .07, .075), (.5, .7), 5, .3, metallic=.5)
    e = st.empty("barrel", loc, parent)
    e.rotation_euler, e.scale = rot, (k, k, k)
    st.lathe("barrel", [(0, -.42), (.25, -.42), (.30, -.2), (.32, 0), (.30, .2), (.25, .42), (0, .42)], wood, 26, e)
    for z in (-.34, -.15, .15, .34):
        q = .32 - .40 * z * z
        st.lathe("hoop", [(q, z - .024), (q + .014, z - .024), (q + .014, z + .024), (q, z + .024)], iron, 26, e)
    return e


def _cobbles(name="cobbles"):
    return dr.blocks(name, (.062, .060, .060), (.190, .182, .175), (.030, .027, .024), (2.3, 2.3, 2.3), 1.0, .8, (.55, .85))


def _crowdfolk(M, loc, yaw, seed, arms, k=1.08, child=False):
    r = random.Random(seed)
    return sun._man(loc, yaw, M["coat"][seed % 3], M["pants"], M["skin"], M["hat"], (k * .66 if child else k), arms, M["beard"] if not child and r.random() < .35 else None)


def molasses_tank(ctx):
    """The five-storey steel tank by Boston harbour. state=leak: brown syrup weeps from the seams and children catch it in cups. state=burst: rivets fly and the front of the tank opens."""
    burst, F, fps, r = ctx.p.get("state", "leak") == "burst", ctx.frames, ctx.fps, random.Random(12)
    when = F / fps * .30 if burst else None
    sky._daysky((.090, .170, .330), (.80, .70, .58), .72, .6)
    st.box("street", (60, 60, .1), (0, 20, -.05), _cobbles(), 0)
    syrup = _syrup()
    TX, TY = 1.7, 9.6
    R, H = _tank(ctx, TX, TY, when)
    for i, (x, w, h) in enumerate(((-6.4, 4.4, 7.4), (-10.6, 4.0, 6.0), (9.4, 4.4, 6.9), (13.9, 4.2, 8.2))):
        _tenement(x, 11.5 + (i % 2) * .8, w, h, 0, i + 3)
    _railway(-16, 18, 17.2, 5.2)
    # harbour cranes and masts behind
    iron = st.surface("mastwood", (.045, .035, .030), (.120, .095, .080), (.7, .9), 3, .5, 14)
    for i, (x, h) in enumerate(((-3.9, 9.5), (-2.6, 10.6), (7.2, 10.2))):
        st.tube("mast", [(x, 24, 0), (x, 24, h / 2), (x, 24, h)], .11, iron)
        for z in (.55, .78):
            st.tube("yard", [(x - 1.4 * (1.2 - z), 24, h * z), (x, 24, h * z + .05), (x + 1.4 * (1.2 - z), 24, h * z)], .05, iron)
    snow = st.surface("slush", (.32, .34, .37), (.60, .63, .67), (.6, .85), 2, .5, 12)
    for i in range(16):
        q = r.uniform(.3, .9)
        o = st.rock("slush", (q, q * .55, .09), snow, i % 7, 3, .25)
        o.location = (r.choice((r.uniform(-5, -2.6), r.uniform(2.6, 5.2))), r.uniform(-1.5, 4.6), .0)
    M = sun._folk()
    if burst:
        J = [(r.uniform(-1, 1), r.random(), r.uniform(.7, 1.3)) for _ in range(150)]
        # the syrup itself: a bulging front that pours out toward us
        nu, nv = 90, 46
        v = [(0, 0, 0)] * ((nu + 1) * (nv + 1))
        o = st.mesh_obj("syrup", [(i, j, 0) for j in range(nv + 1) for i in range(nu + 1)], [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)], syrup)
        o.shape_key_add(name="Basis")
        steps = 16
        for s in range(steps + 1):
            t = max(0, s / steps * F / fps - when)
            g = 1 - math.exp(-t * .75)                     # how far it has come
            kb = o.shape_key_add(name="s%d" % s)
            top = H * .92 * math.exp(-t * .62)
            reach = 6.2 * g
            for j in range(nv + 1):
                w = j / nv
                for i in range(nu + 1):
                    a = math.pi + math.pi * i / nu         # half circle facing us
                    d = w * (R - .12 + reach * (1 + .10 * math.sin(a * 7 + 1) + .06 * math.sin(a * 13)))
                    edge = max(0, 1 - w ** (2 + 3 * (1 - g)))
                    z = top * edge ** .45 * (1 - .55 * g * w) + (.42 * g * edge ** .3)
                    z += .16 * g * noise.noise(Vector((d * math.cos(a) * .8, d * math.sin(a) * .8 + t * 1.5, t * .5))) * (edge > 0)
                    kb.data[j * (nu + 1) + i].co = (TX + d * math.cos(a) * (1 + .20 * g), TY + d * math.sin(a), max(-.03, z - .02))
        keys = o.data.shape_keys.key_blocks
        for s in range(steps + 1):
            for q, val in ((s - 1, 0), (s, 1), (s + 1, 0)):
                if 0 <= q <= steps:
                    keys["s%d" % s].value = val
                    keys["s%d" % s].keyframe_insert("value", frame=q * F / steps)
        st.lathe("inside", [(0, 0), (R - .1, 0), (R - .1, H * .5), (0, H * .5)], syrup, 60).location = (TX, TY + .15, .02)
        q = bpy.context.scene.collection.objects[-1]
        for fr in range(0, F + 4, 4):
            t = max(0, fr / fps - when)
            q.scale = (1, 1, max(.06, math.exp(-t * .8)))
            q.keyframe_insert("scale", frame=fr)
        for i, (jx, u, w) in enumerate(J):                 # splashes and flying rivets
            b = dr.ball("gob", .035 + .075 * u ** 3, syrup, (0, 0, 0), None, 1.2, 10)
            p0 = Vector((TX + jx * R * .8, TY - R * .92, .5 + H * .75 * u))
            vel = Vector((jx * 2.6 + r.uniform(-.8, .8), -r.uniform(2.0, 5.6) * w, r.uniform(.5, 4.0)))
            for fr in range(0, F + 3, 3):
                t = max(0, fr / fps - when - .25 * (1 - u))
                p = p0 + vel * t + Vector((0, 0, -4.0 * t * t))
                b.location = p
                k = 1 if 0 < t and p.z > .02 else .001
                b.scale = (k, k, k)
                b.keyframe_insert("location", frame=fr)
                b.keyframe_insert("scale", frame=fr)
        for i, (x, y, a) in enumerate(((3.6, 1.9, .4), (.55, 2.6, -.5), (-3.0, 3.6, -.9))):
            g_, _ = _crowdfolk(M, (x, y, 0), a, i, ((2.6, .5), (2.4, .7)))
            way = Vector((.5 * (1 if x > 0 else -1), -1, 0)).normalized()
            for fr in range(0, F + 3, 3):
                t = max(0, fr / fps - when - .15)
                g_.location = Vector((x, y, .05 * abs(math.sin(t * 9)))) + way * min(4.2, t * 2.1)
                g_.keyframe_insert("location", frame=fr)
        sky._smoke(ctx, (TX, TY - R, 1.0), 9, 4.0, (.62, .56, .50), .16, 1.5, 5)
    else:
        for i in range(44):                                # syrup running down from the seams, in pools at the foot
            a = -math.pi / 2 + r.uniform(-1.0, 1.0)
            z = r.choice([H * q / 7 + .1 for q in range(1, 6)])
            L = r.uniform(.5, 2.4)
            p = lambda zz, k: (TX + (R + .045) * math.cos(a + .008 * math.sin(zz * 5 + i)), TY + (R + .045) * math.sin(a + .008 * math.sin(zz * 5 + i)), max(.02, zz))
            st.tube("weep", [p(z - L * q / 6, q) for q in range(7)], r.uniform(.016, .042), syrup, None, lambda u: .7 + .7 * u)
        for x, y, s in ((.9, 4.7, .95), (2.7, 4.75, .7), (-.6, 5.15, .5)):
            st.mesh_obj("pool", [(x + s * (1 + .2 * math.sin(3 * t + x)) * math.cos(t), y + .42 * s * (1 + .2 * math.cos(4 * t)) * math.sin(t), .012) for t in [TAU * i / 40 for i in range(40)]], [tuple(range(40))], syrup, False)
        tin = st.surface("tincup", (.32, .32, .32), (.60, .60, .58), (.2, .35), 5, .15, metallic=.9)
        for i, (x, y, a, arms) in enumerate(((.75, 4.05, math.pi - .2, ((.3, .4), (1.7, .4))), (1.75, 4.15, math.pi + .25, ((1.9, .2), (.4, .6))), (2.65, 3.4, -.3, ((.5, 1.7), (.9, 1.8))))):
            g_, h = _crowdfolk(M, (x, y, 0), a, i, arms, child=True)
            dr.swing(g_, ctx, .07, 1.6, i, 2, base=a)
            c = st.lathe("cup", [(0, 0), (.075, 0), (.085, .15), (.076, .15), (.066, .01), (0, .01)], tin, 24, h[1 if i != 1 else 0])
            c.location, c.rotation_euler = (0, -.05, -.42), (sum(arms[1 if i != 1 else 0]), 0, 0)
        for i in range(7):                                 # slow drips off one seam into the cups
            b = dr.ball("drip", .030, syrup, (0, 0, 0), None, 1.5, 12)
            x, y = TX + (R + .06) * math.cos(-math.pi / 2 - .17 + .02 * (i % 2)), TY + (R + .06) * math.sin(-math.pi / 2 - .17)
            for fr in range(0, F + 2, 2):
                u = (fr / fps * .45 + i / 7) % 1
                b.location = (x, y - .02, 1.95 - 1.05 * u * u)
                b.keyframe_insert("location", frame=fr)
        g_, _ = _crowdfolk(M, (4.3, 3.2, 0), -.6, 4, ((.2, .3), (.3, .3)))
    _wagon(-3.5, 5.4, .5)
    for i, (x, y, z) in enumerate(((-2.35, 5.0, .43), (-2.0, 5.7, .43), (-2.2, 5.3, 1.29), (4.7, 4.9, .43), (5.3, 4.5, .43))):
        _barrel((x, y, z), (0, 0, i))
    st.light("SUN", (-6, -4, 5.4), (0, 4, 1), 3.1, (1, .84, .64), .03)
    st.light("AREA", (4.8, -4.8, 4.8), (.8, 1, 1.4), 230, (.64, .80, 1), 3).visible_glossy = False
    st.camera((-.5, -8.4, 2.0), (.18, 2, 2.95), ctx.move, ctx.amount, F, 29, (1.3, 4, 2), 6)
    st.grade((.62, .56, .48), 16, 80, .34, .6, 1.0, .15)


def molasses_wave(ctx):
    """A North End street as the wave arrives: a wall of dark syrup two storeys high, carrying barrels and planks, a streetcar knocked off its rails."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(25)
    sky._daysky((.100, .180, .330), (.84, .68, .50), .70, .6)
    st.box("street", (40, 60, .1), (0, 20, -.05), _cobbles(), 0)
    walk = dr.blocks("flag", (.11, .105, .098), (.255, .245, .225), (.05, .046, .042), (1.0, 1.0, 1.0), 1.0, .5, (.6, .85))
    for s in (-1, 1):
        st.box("pavement", (1.3, 50, .16), (s * 4.15, 18, .06), walk, .02)
        y = .5
        for i in range(6):
            w = r.uniform(3.6, 4.6)
            _tenement(s * 4.8, y + w / 2, w, r.uniform(6.4, 9.0), -s * math.pi / 2, i * 2 + (s > 0), lit=.4)
            y += w
    _railway(-9, 9, 25, 5.6)
    iron = st.surface("tramrail", (.12, .12, .12), (.30, .30, .30), (.2, .35), 5, .1, metallic=.9)
    for x in (-.55, .55, 1.65, 2.75):
        st.box("rail", (.06, 50, .02), (x, 18, .008), iron, 0)
    syrup = _syrup()
    # the wave: a cresting wall that comes up the street
    nu, nv = 110, 60
    o = st.mesh_obj("wave", [(i, j, 0) for j in range(nv + 1) for i in range(nu + 1)], [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)], syrup)
    o.shape_key_add(name="Basis")
    steps, HT = 14, 3.35
    front = lambda t: 13.0 - 2.05 * t

    def shape(x, u, t):
        """u 0..1 runs from the lip over the crest and back along the street."""
        lead = .55 * math.sin(x * 1.1 + t * 1.6) + .30 * math.sin(x * 2.7 - t * 2.1) - .10 * x * x * .5
        h = HT * (1 - .05 * abs(x)) * (1 + .13 * math.sin(x * 1.7 + t * 2.0) + .08 * math.sin(x * 4.1 - t * 3))
        if u < .34:                                        # steep belly, leaning over us at the top
            q = u / .34
            z = h * q ** .85
            y = lead + 1.25 * (1 - q) ** 1.6 * .4 - .95 * math.sin(math.pi * .5 * q) ** 3 + (.55 * math.sin(math.pi * q))
        else:
            q = (u - .34) / .66
            z = h * (1 - .42 * q ** .7) + .10 * math.sin(q * 26 + t * 5 + x)
            y = lead - .95 + 26 * q ** 1.5
        z += (.22 * noise.noise(Vector((x * 1.1, y * .8 - t * 2, t))) + .08 * noise.noise(Vector((x * 3.2, y * 2.5 - t * 3, t * 1.5)))) * min(1, z)
        return y, z
    for s in range(steps + 1):
        t = s / steps * F / fps
        kb = o.shape_key_add(name="s%d" % s)
        for j in range(nv + 1):
            for i in range(nu + 1):
                x = -4.75 + 9.5 * i / nu
                y, z = shape(x, j / nv, t)
                kb.data[j * (nu + 1) + i].co = (x, front(t) + y, max(-.04, z - .03))
    keys = o.data.shape_keys.key_blocks
    for s in range(steps + 1):
        for q, val in ((s - 1, 0), (s, 1), (s + 1, 0)):
            if 0 <= q <= steps:
                keys["s%d" % s].value = val
                keys["s%d" % s].keyframe_insert("value", frame=q * F / steps)
    # planks, barrels and a signboard riding in it
    wood = sun._panel("plank", (.090, .050, .028), (.245, .155, .090))
    for i in range(26):
        x, u, ph = r.uniform(-4.2, 4.2), r.uniform(.14, .46), r.uniform(0, 6)
        if i % 3 == 0:
            e = _barrel((0, 0, 0), (0, 0, 0), r.uniform(.8, 1.05))
        else:
            e = st.box("plank", (r.uniform(.12, .24), r.uniform(.9, 2.0), .05), (0, 0, 0), wood, .01)
        w = (r.uniform(-.8, .8), r.uniform(-.8, .8), r.uniform(-.8, .8))
        for fr in range(0, F + 3, 3):
            t = fr / fps
            y, z = shape(x, u, t)
            e.location = (x, front(t) + y - .08, z + .10 + .08 * math.sin(t * 3 + ph))
            e.rotation_euler = (ph + w[0] * t, ph * .5 + w[1] * t, ph + w[2] * t)
            e.keyframe_insert("location", frame=fr)
            e.keyframe_insert("rotation_euler", frame=fr)
    for i in range(130):                                   # spray thrown off the lip
        x, u, sp = r.uniform(-4.4, 4.4), r.random(), r.uniform(.6, 1.1)
        b = dr.ball("gob", .025 + .075 * r.random() ** 2.5, syrup, (0, 0, 0), None, 1.25, 10)
        for fr in range(0, F + 2, 2):
            t = fr / fps
            q = (u + t * sp) % 1
            t0 = t - q / sp
            y, z = shape(x, .32, t0)
            b.location = (x + .3 * math.sin(i) * q, front(t0) + y - 2.9 * q, z + 1.0 * q - 3.6 * q * q)
            k = min(1, q * 8) if b.location[2] > 0 else .001
            b.scale = (k, k, k)
            b.keyframe_insert("location", frame=fr)
            b.keyframe_insert("scale", frame=fr)
    # the streetcar, shoved off its rails
    green, cream = st.surface("tramgreen", (.018, .060, .040), (.050, .135, .092), (.25, .45), 2, .2, 12), st.surface("tramcream", (.36, .32, .22), (.56, .51, .38), (.3, .5), 2, .2, 12)
    dark, lamp = st.surface("tramglass", (.018, .022, .028), (.045, .052, .062), (.05, .1), 2, 0), st.glow("tramlamp", (1, .72, .40), 1.1)
    e = st.empty("tram", (2.15, 5.2, 0))
    st.box("lower", (1.75, 4.6, .95), (0, 0, .98), green, .06, parent=e)
    st.box("stripe", (1.79, 4.64, .10), (0, 0, 1.38), cream, .02, parent=e)
    st.box("upper", (1.70, 4.5, .95), (0, 0, 1.90), lamp, .02, parent=e)
    for y in [-2.28 + i * .57 for i in range(9)]:
        st.box("post", (1.78, .09, 1.0), (0, y, 1.90), cream, .015, parent=e)
    for x in (-.84, -.28, .28, .84):
        st.box("post", (.09, 4.60, 1.0), (x, 0, 1.90), cream, .015, parent=e)
    st.box("roof", (1.95, 4.9, .14), (0, 0, 2.45), green, .06, parent=e)
    st.box("clerestory", (1.1, 4.2, .24), (0, 0, 2.62), cream, .05, parent=e)
    st.lathe("headlamp", [(0, 0), (.13, .0), (.15, .10), (0, .11)], st.glow("headlamp", (1, .88, .62), 4), 24, e).location = (0, -2.42, 1.0)
    bpy.context.scene.collection.objects[-1].rotation_euler = (math.pi / 2, 0, 0)
    st.box("sign", (1.0, .05, .20), (0, -2.33, 2.24), dark, .01, parent=e)
    for x in (-.55, .55):
        for y in (-1.5, 1.5):
            st.lathe("wheel", [(0, -.05), (.32, -.05), (.32, .05), (0, .05)], iron, 28, e).location = (x, y, .32)
            bpy.context.scene.collection.objects[-1].rotation_euler = (0, math.pi / 2, 0)
    hit = max(.6, F / fps * .28)
    for fr in range(0, F + 2, 2):
        t = max(0, fr / fps - hit)
        u = st.smooth(t / 1.1)
        e.rotation_euler = (.03 * u * math.sin(t * 7), .26 * u + .035 * math.sin(t * 5) * u, -.20 * u)
        e.location = (2.15 + .15 * u, 5.2 - .55 * (1 - math.exp(-t * .5)), .12 * u)
        e.keyframe_insert("rotation_euler", frame=fr)
        e.keyframe_insert("location", frame=fr)
    M = sun._folk()
    for i, (x, y, a) in enumerate(((.45, 3.1, .15), (-2.7, 4.2, .35), (-.55, 5.0, -.1))):   # people already running clear
        g, _ = _crowdfolk(M, (x, y, 0), a, i, ((2.5, .5), (1.2, 1.2)) if i % 2 else ((1.1, 1.3), (2.3, .7)))
        for fr in range(0, F + 3, 3):
            t = fr / fps
            g.location = (x - .10 * t, y - .62 * t, .06 * abs(math.sin(t * 9 + i)))
            g.rotation_euler = (.20, .06 * math.sin(t * 9 + i), a)
            g.keyframe_insert("location", frame=fr)
            g.keyframe_insert("rotation_euler", frame=fr)
    hatm = M["hat"]
    st.lathe("losthat", [(0, .17), (.10, .165), (.125, .12), (.135, .02), (.25, .0), (0, -.012)], hatm, 30).location = (1.0, -.6, .02)
    st.light("SUN", (-3, -6, 6.2), (0, 5, 1), 2.6, (1, .82, .60), .04)
    st.light("AREA", (-3.6, -4.8, 4.8), (.4, 1.5, 1), 340, (1, .84, .66), 3).visible_glossy = False
    st.light("AREA", (0, 8.5, 7.4), (0, 10, 2.4), 420, (.74, .86, 1), 4)
    st.camera((-.4, -8.0, 1.9), (.15, 2, 2.55), ctx.move, ctx.amount, F, 29, (1.0, 5, 1.8), 6)
    st.grade((.58, .50, .42), 15, 60, .42, .55, 1.0, .25)


def warning_office(ctx):
    """The company treasurer's office: a worker lays shards of steel from the tank on the desk, and the man behind it shrugs."""
    F, r = ctx.frames, random.Random(29)
    st.world_color((.026, .022, .018), 1)
    paper_, panel, trim = st.surface("wallpaper", (.070, .105, .080), (.145, .195, .150), (.8, .95), 1.4, .2, 12), sun._panel("officepanel", (.072, .036, .017), (.205, .115, .058)), sun._panel("officetrim", (.036, .016, .008), (.110, .053, .026))
    brass = st.bronze("officebrass", .03, 5)
    X0, X1, Z0, Z1, W = 1.0, 3.7, 1.75, 4.45, 4.2
    for x, z, sx, sz in ((-3.5, 3.5, 9.0, 7), (7.2, 3.5, 7.0, 7), ((X0 + X1) / 2, Z0 / 2, X1 - X0, Z0), ((X0 + X1) / 2, 5.7, X1 - X0, 2.5)):
        st.box("wall", (sx, .2, sz), (x, W, z), paper_, 0)
    for i in range(15):
        x = -5.4 + i * .82
        if X0 - .3 < x < X1 + .3:
            continue
        st.box("panel", (.70, .06, 1.25), (x, W - .12, .78), panel, .03)
        st.box("inset", (.48, .05, .95), (x, W - .16, .78), trim, .02)
    for x0, x1 in ((-6, X0), (X1, 8)):
        st.box("dado", (x1 - x0, .16, .12), ((x0 + x1) / 2, W - .14, 1.48), trim, .02)
    st.box("floor", (16, 14, .1), (0, 0, -.05), sun._panel("officefloor", (.055, .028, .014), (.155, .085, .044)), 0)
    for i in range(30):
        st.box("gap", (.014, 14, .01), (-6 + i * .42, 0, .003), trim, 0)
    st.box("ceiling", (16, 14, .1), (0, 0, 5.75), st.surface("ceiling", (.24, .225, .19), (.38, .36, .31), (.85, .95), 1.5, .1), 0)
    rug, rug2 = st.surface("rug", (.085, .012, .012), (.180, .036, .030), (.9, 1), 4, .5, 40), st.surface("rugband", (.22, .150, .065), (.38, .275, .140), (.9, 1), 4, .5, 40)
    st.box("rug", (5.2, 3.8, .03), (.6, -.3, .012), rug2, .01)
    st.box("rug", (4.9, 3.5, .03), (.6, -.3, .016), rug, .01)
    st.box("rug", (4.5, 3.1, .03), (.6, -.3, .019), rug2, .01)
    st.box("rug", (4.4, 3.0, .03), (.6, -.3, .023), rug, .01)
    for x, z, sx, sz in (((X0 + X1) / 2, Z0, X1 - X0 + .3, .16), ((X0 + X1) / 2, Z1, X1 - X0 + .3, .16), (X0, 3.1, .15, 2.8), (X1, 3.1, .15, 2.8), ((X0 + X1) / 2, 3.1, .07, 2.7), ((X0 + X1) / 2, 3.35, X1 - X0, .07)):
        st.box("sash", (sx, .18, sz), (x, W - .06, z), trim, .015)
    # through the window: the tank itself
    sky._daysky((.12, .19, .32), (.74, .68, .58), .75, .6)
    _tank(ctx, 3.6, 19.5)
    _tenement(-1.2, 17, 4.4, 5.6, 0, 4)
    # the desk
    dx, dy, T = 1.55, 1.15, 1.10
    st.box("desk", (2.7, 1.25, .10), (dx, dy, T - .05), trim, .03)
    st.box("leather", (2.3, .92, .012), (dx, dy, T + .004), st.surface("deskleather", (.050, .014, .010), (.120, .036, .026), (.35, .5), 3, .3, 26), .01)
    for sx in (-1, 1):
        st.box("pedestal", (.62, 1.10, 1.0), (dx + sx * 1.0, dy, .50), panel, .03)
        for q in range(3):
            st.box("drawer", (.50, .04, .25), (dx + sx * 1.0, dy - .57, .22 + q * .30), trim, .02)
            dr.ball("pull", .025, brass, (dx + sx * 1.0, dy - .61, .22 + q * .30), None, 1, 12)
    st.box("modesty", (1.4, .05, .80), (dx, dy - .40, .60), panel, .02)
    # shards of rusty steel on a cloth
    rust, cloth = st.surface("rustplate", (.050, .034, .028), (.240, .110, .055), (.55, .85), 3.5, .9, 18, metallic=.35), st.surface("cloth", (.25, .235, .20), (.44, .42, .37), (.9, 1), 5, .6, 30)
    o = st.rock("cloth", (.50, .34, .025), cloth, 3, 4, .10)
    o.location = (dx - .55, dy - .10, T + .015)
    for i in range(9):
        k = r.randint(5, 7)
        s = r.uniform(.07, .17)
        p = [(s * r.uniform(.6, 1.2) * math.cos(TAU * q / k), s * r.uniform(.6, 1.2) * math.sin(TAU * q / k), 0) for q in range(k)]
        o = st.mesh_obj("shard", p, [tuple(range(k))], rust, False)
        o.modifiers.new("t", "SOLIDIFY").thickness = .022
        o.location, o.rotation_euler = (dx - .55 + r.uniform(-.34, .34), dy - .10 + r.uniform(-.20, .20), T + .055 + .012 * i), (r.uniform(-.3, .3), r.uniform(-.3, .3), r.uniform(0, 6))
    # lamp, inkstand, telephone, ledgers
    st.lathe("lampbase", [(0, 0), (.14, 0), (.15, .03), (.04, .07), (.03, .42), (0, .42)], brass, 32).location = (dx + .85, dy + .20, T)
    shade = st.surface("greenshade", (.010, .110, .050), (.030, .230, .115), (.08, .16), 3, 0)
    st.lathe("shade", [(.07, .56), (.17, .52), (.25, .42), (.24, .41), (.16, .50), (.07, .54)], shade, 40).location = (dx + .85, dy + .20, T)
    dr.ball("bulb", .055, st.glow("bulb", (1, .80, .50), 6), (dx + .85, dy + .20, T + .44), None, 1.2, 16)
    st.light("POINT", (dx + .85, dy + .20, T + .38), (0, 0, 0), 26, (1, .72, .40), .08).visible_camera = False
    black = st.surface("bakelite", (.006, .006, .007), (.020, .020, .022), (.10, .2), 5, 0)
    st.lathe("phone", [(0, 0), (.11, 0), (.12, .03), (.035, .07), (.028, .30), (.05, .33), (0, .35)], black, 32).location = (dx + .42, dy + .28, T)
    h = st.lathe("mouthpiece", [(.02, 0), (.03, .04), (.065, .12), (.055, .12), (.02, .04)], black, 24)
    h.location, h.rotation_euler = (dx + .42, dy + .24, T + .36), (math.pi / 2 - .2, 0, 0)
    book = [st.surface("ledger%d" % i, a, b, (.6, .8), 4, .3, 24) for i, (a, b) in enumerate((((.060, .015, .012), (.150, .045, .035)), ((.014, .030, .055), (.040, .075, .125)), ((.050, .040, .020), (.135, .110, .060))))]
    for i in range(4):
        st.box("ledger", (.40, .30, .06), (dx + 1.05, dy - .28, T + .035 + i * .063), book[i % 3], .008, (0, 0, .12 * (i % 3) - .1))
    st.box("shelf", (1.5, .42, 3.0), (-2.7, W - .36, 1.5), trim, .02)
    for q in range(5):
        st.box("board", (1.36, .40, .05), (-2.7, W - .40, .25 + q * .58), panel, .008)
        x = -3.32
        while x < -2.10:
            w, hh = r.uniform(.05, .11), r.uniform(.34, .48)
            st.box("book", (w, .28, hh), (x + w / 2, W - .46, .28 + q * .58 + hh / 2), r.choice(book), .006, (0, r.uniform(-.03, .03), 0))
            x += w + .006
    M = sun._folk()
    suit = st.surface("bosssuit", (.020, .021, .026), (.062, .066, .080), (.7, .9), 3, .4, 34)
    boss, _ = sun._man((dx + .35, dy + 1.02, .12), -.25, suit, suit, M["skin"], M["hat"], 1.12, ((1.0, 1.5), (1.0, 1.5)))
    for o in list(boss.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    hair = st.surface("greyhair", (.17, .16, .15), (.42, .40, .38), (.6, .85), 10, .8)
    c = dr.ball("hair", .134, hair, (0, .012, 1.755), boss, 1, 20)
    c.scale = (1, 1.02, .80)
    t = dr.ball("moustache", .040, hair, (0, -.135, 1.668), boss, .45, 12)
    t.scale = (1.7, .7, 1)
    st.box("shirtfront", (.13, .02, .30), (0, -.183, 1.30), st.surface("shirt", (.55, .54, .50), (.78, .77, .73), (.8, .95), 4, .1), .008, (-.10, 0, 0), boss)
    dr.swing(boss, ctx, .035, .9, 0, 2, base=-.25)
    man, _ = sun._man((dx - 1.62, dy + .38, 0), 1.25, M["coat"][0], M["pants"], M["skin"], M["hat"], 1.08, ((1.0, .8), (1.15, .5)), M["beard"])
    dr.swing(man, ctx, .05, 1.5, 1, 2, base=1.25)
    st.motes(120, ((-3, 4), (-2, 4), (.6, 5)), .008, st.glow("dust", (1, .84, .58), 1.5), F, (.08, 0, -.05), 5)
    st.light("AREA", ((X0 + X1) / 2, W - .25, 3.2), (.9, -1.0, .4), 330, (.86, .90, 1), 2.2).visible_glossy = False
    st.light("AREA", (-3.8, -4.6, 4.6), (.6, .6, 1.0), 260, (1, .82, .60), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -2.6, 4.2), (1.6, 1, 1.2), 150, (1, .70, .42), 1.8).visible_glossy = False
    st.camera((-.4, -7.0, 2.4), (.22, 1, 2.35), ctx.move, ctx.amount, F, 31, (1.3, 1.1, 1.5), 5)
    st.grade(bloom=.40, threshold=1.0, exposure=.30)


def molasses_after(ctx):
    """The next day. mode=still: the drowned street lies dark and quiet, a broken wagon and a lantern left burning. mode=wash: sailors and firemen hose salt water over the wreck."""
    wash, F, fps, r = ctx.p.get("mode", "still") == "wash", ctx.frames, ctx.fps, random.Random(150)
    sky._daysky((.090, .110, .190), (.60, .46, .38) if not wash else (.80, .70, .58), .55 if not wash else .72, .7)
    syrup = _syrup()
    v, nx, ny = [], 170, 190
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = -8 + 16 * i / nx, -7 + 34 * j / ny
            shore = st.smooth((y + .6 + .7 * math.sin(x * .9) + .3 * math.sin(x * 2.3)) / 1.5)
            v.append((x, y, -.06 + .24 * shore + .05 * shore * noise.noise(Vector((x * .7, y * .7, 2))) + .02 * noise.noise(Vector((x * 2.4, y * 1.3, 5)))))
    st.mesh_obj("flood", v, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)], syrup)
    st.box("street", (40, 60, .1), (0, 20, -.05), _cobbles(), 0)
    for s in (-1, 1):
        y = 2.0
        for i in range(4):
            w = r.uniform(3.8, 4.8)
            _tenement(s * (4.9 + .2 * i), y + w / 2, w, r.uniform(5.6, 8.4), -s * math.pi / 2, i * 2 + (s > 0) + 20, lit=.10)
            y += w + .2
    _railway(-10, 10, 23, 5.4)
    steel = st.surface("tornsteel", (.050, .052, .056), (.200, .160, .135), (.5, .8), 2.4, .8, 12, metallic=.4)
    for i in range(9):                                     # torn plates of the tank
        w, h, b = r.uniform(1.4, 2.8), r.uniform(1.2, 2.2), r.uniform(.25, .7)
        k = 14
        vv = [(w * (q / k - .5), b * math.sin(math.pi * q / k) + .10 * noise.noise(Vector((q * .7, z * 3, i))), h * z + (.16 * noise.noise(Vector((q * 1.1, i * 3, 1))) if z else 0)) for z in (0, 1) for q in range(k + 1)]
        o = st.mesh_obj("torn", vv, [(q, q + 1, q + k + 2, q + k + 1) for q in range(k)], steel, True)
        o.modifiers.new("t", "SOLIDIFY").thickness = .035
        o.location, o.rotation_euler = (r.uniform(-3.6, 3.8), r.uniform(8.5, 16), -.1), (r.uniform(-.9, .3), r.uniform(-.5, .5), r.uniform(-1, 1))
    wood = sun._panel("plank", (.090, .050, .028), (.245, .155, .090))
    for i in range(46):
        x, y = r.uniform(-4, 4.2), r.uniform(3.2, 15)
        st.box("plank", (r.uniform(.10, .24), r.uniform(.8, 2.4), .05), (x, y, r.uniform(.14, .5)), wood, .01, (r.uniform(-.5, .5), r.uniform(-.3, .3), r.uniform(0, 3)))
    _wagon(2.55, 4.4, .7, True)
    for i, (x, y, z, a) in enumerate(((-2.6, 3.6, .28, 1.4), (.9, 5.6, .30, 1.5), (3.9, 2.4, .26, 1.45), (-.9, 7.4, .3, 1.5))):
        _barrel((x, y, z), (a, .2, i * 1.3))
    M = sun._folk()
    if wash:
        navy, white = st.surface("navy", (.010, .016, .040), (.030, .045, .095), (.75, .92), 3, .4, 30), st.surface("sailorwhite", (.50, .49, .46), (.72, .71, .68), (.8, .95), 4, .2)
        brass, hosem = st.bronze("nozzle", .02, 6), st.surface("firehose", (.115, .085, .055), (.280, .215, .150), (.8, .95), 5, .5, 30)
        crew = (((1.25, 1.35, .02), math.pi - .25, 0), ((2.55, 1.9, .05), math.pi + .15, 1), ((-2.9, 4.9, .1), 2.2, 2))
        for loc, a, i in crew:
            g, hands = sun._man(loc, a, navy, navy, M["skin"], M["hat"], 1.10, ((1.15, .55), (1.25, .45)))
            for o in list(g.children):
                if o.name.startswith("hat"):
                    bpy.data.objects.remove(o)
            st.lathe("sailorcap", [(0, .11), (.10, .105), (.135, .06), (.125, .0), (0, 0)], white, 28, g).location = (0, -.01, 1.80)
            dr.swing(g, ctx, .06, 1.6, i, 2, base=a)
            if i == 2:
                continue
            d = Vector((math.sin(a), -math.cos(a), 0))     # the way he faces
            tip = Vector(loc) + d * .95 + Vector((0, 0, 1.32))
            q = st.lathe("nozzle", [(0, 0), (.055, 0), (.050, .12), (.026, .40), (.030, .44), (0, .44)], brass, 24)
            q.location, q.rotation_euler = tip - d * .40, (d + Vector((0, 0, .28))).to_track_quat("Z", "Y").to_euler()
            st.tube("hose", [tuple(tip - d * .40), tuple(Vector(loc) - d * .1 + Vector((.32, 0, .95))), tuple(Vector(loc) - d * .8 + Vector((.35, 0, .12))), (loc[0] + 1.0, loc[1] - 2.0, .06), (loc[0] + 2.8, loc[1] - 2.4, .06)], .055, hosem)
            jet = random.Random(i)
            J = [(jet.random(), jet.uniform(-1, 1), jet.uniform(-1, 1)) for _ in range(34)]

            def place(n_, t, tip=tip, d=d, J=J):
                u = (J[n_][0] + t * 1.1) % 1
                p = tip + d * 5.2 * u + Vector((0, 0, 1.9 * u - 3.0 * u * u))
                w = .05 + .55 * u
                return (p.x + J[n_][1] * w * .5, p.y, max(.15, p.z + J[n_][2] * w * .4), .13 + .75 * u, (1 - .75 * u))
            sun._gas(ctx, 34, place, 1.0, ((.80, .90, 1), (.95, .98, 1)), .62, 30 + i)
    else:
        lx, ly = 1.35, 1.5
        iron = st.surface("lanterniron", (.012, .012, .014), (.045, .045, .050), (.4, .6), 5, .3, metallic=.6)
        _barrel((lx, ly, .42), (0, 0, .5), 1.0)
        st.lathe("lbase", [(0, 0), (.12, 0), (.12, .05), (.05, .08), (0, .08)], iron, 26).location = (lx, ly, .84)
        dr.flame(ctx, (lx, ly, .95), .13, 95, None, 3)
        st.lathe("lglass", [(.07, 0), (.105, .10), (.085, .24), (.06, .28)], dr.glass("lglass", (1, .80, .50), .5), 26).location = (lx, ly, .92)
        st.lathe("ltop", [(.075, 0), (.09, .02), (.05, .09), (.03, .12), (0, .12)], iron, 26).location = (lx, ly, 1.20)
        st.tube("lbail", [(lx - .11, ly, .92), (lx - .13, ly, 1.25), (lx, ly, 1.48), (lx + .13, ly, 1.25), (lx + .11, ly, .92)], .009, iron)
        for i in range(4):                                 # a few flowers left beside it
            a = .5 * i - .6
            st.tube("stem", [(lx - .22, ly - .26, .88), (lx - .30 + .10 * i, ly - .34, 1.02), (lx - .38 + .16 * i, ly - .40, 1.15)], .008, st.surface("stem", (.02, .05, .02), (.05, .11, .04), (.7, .9)))
            o = st.rock("bloom", (.05, .05, .042), st.surface("bloom", (.50, .47, .42), (.80, .77, .70), (.6, .8), 6, .4), i, 3, .35)
            o.location = (lx - .38 + .16 * i, ly - .40, 1.17)
        for i, (x, y, a) in enumerate(((2.7, 2.6, 2.6), (-2.6, 5.6, 1.9))):
            g, _ = _crowdfolk(M, (x, y, .05), a, i, ((.35, .9), (.35, .9)))
            dr.swing(g, ctx, .02, .7, i, 2, base=a)
        flake = st.surface("flake", (.75, .80, .88), (.92, .95, 1), (.6, .8), 4, 0)
        st.motes(190, ((-5, 5), (-4, 9), (0, 7)), .014, flake, F, (.06, 0, -.38), 3)
    if wash:
        st.light("SUN", (-5, -4, 5.6), (0, 4, 1), 2.8, (1, .84, .64), .03)
    else:
        st.light("SUN", (4, 14, 4.4), (0, 2, 0), 1.35, (1, .62, .44), .06)
    st.light("AREA", (-4.0, -5.0, 4.8), (.4, 1, .8), 260 if wash else 190, (1, .84, .66) if wash else (.62, .76, 1), 3).visible_glossy = False
    st.light("AREA", (0, 9, 8), (.4, 6, 0), 330 if wash else 210, (.74, .86, 1), 5).visible_glossy = False
    st.camera((-.5, -8.0, 2.1), (.15, 2, 2.30), ctx.move, ctx.amount, F, 30, (1.3, 2.4, 1.3), 6)
    st.grade((.44, .38, .36) if not wash else (.60, .55, .48), 12, 60, .42, .55, 1.0, .30 if not wash else .15)


def summer_street(ctx):
    """The same street on a hot summer evening years later: ice-cream cart, washing on the lines, a golden haze, and a sweet smell nobody can explain."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1949)
    sky._daysky((.050, .150, .420), (1, .66, .34), .80, .5)
    st.box("street", (40, 60, .1), (0, 20, -.05), _cobbles(), 0)
    walk = dr.blocks("flag", (.12, .112, .100), (.275, .260, .230), (.05, .046, .042), (1.0, 1.0, 1.0), 1.0, .5, (.6, .85))
    for s in (-1, 1):
        st.box("pavement", (1.3, 50, .16), (s * 4.15, 18, .06), walk, .02)
        y = 1.2
        for i in range(6):
            w = r.uniform(3.6, 4.6)
            _tenement(s * 4.8, y + w / 2, w, r.uniform(5.8, 8.6), -s * math.pi / 2, i * 2 + (s > 0) + 40, lit=.25)
            y += w
    awn = [st.surface("awn%d" % i, tuple(q * .55 for q in c), c, (.75, .92), 3, .3, 26) for i, c in enumerate(((.62, .10, .07), (.74, .68, .54), (.08, .30, .22)))]
    for i, (s, y) in enumerate(((-1, 3.2), (1, 3.4), (-1, 7.6), (1, 8.0), (1, 12.4))):
        for q in range(8):
            a = st.mesh_obj("awning", [(s * 4.72, y - 1.4 + q * .35, 2.7), (s * 4.72, y - 1.4 + (q + 1) * .35, 2.7), (s * 3.55, y - 1.4 + (q + 1) * .35, 2.15), (s * 3.55, y - 1.4 + q * .35, 2.15)], [(0, 1, 2, 3)], awn[1 if q % 2 else (0 if i % 2 else 2)], False)
            a.modifiers.new("t", "SOLIDIFY").thickness = .02
    cloth = [st.surface("cloth%d" % i, tuple(q * .6 for q in c), c, (.85, .97), 3, .4, 22) for i, c in enumerate(((.78, .76, .70), (.62, .20, .16), (.24, .40, .60), (.80, .64, .26)))]
    rope = st.surface("rope", (.20, .16, .10), (.40, .34, .24), (.8, .95))
    for k_, (y, z) in enumerate(((6.4, 4.9), (10.5, 5.6), (15, 5.1))):
        pts = [Vector((-4.7 + 9.4 * u, y, z - .55 * 4 * u * (1 - u))) for u in [i / 20 for i in range(21)]]
        st.tube("line", [tuple(p) for p in pts], .012, rope)
        for i in range(2, 18, 2):
            p, w, h = pts[i], r.uniform(.45, .75), r.uniform(.6, 1.05)
            n = 7
            v = [((q / n - .5) * w, .05 * math.sin(q * 1.6 + j), -h * j / 5) for j in range(6) for q in range(n + 1)]
            o = st.mesh_obj("wash", v, [(j * (n + 1) + q, j * (n + 1) + q + 1, (j + 1) * (n + 1) + q + 1, (j + 1) * (n + 1) + q) for j in range(5) for q in range(n)], cloth[(i // 2 + k_) % 4])
            o.location = p
            dr.swing(o, ctx, .13, 1.7, i * .8, 0)
    # the ice-cream cart
    white, red, brass = st.surface("cartwhite", (.52, .50, .44), (.76, .73, .66), (.25, .45), 2, .2, 12), awn[0], st.bronze("cartbrass", .02, 6)
    e = st.empty("cart", (1.75, 1.9, 0))
    e.rotation_euler = (0, 0, -.18)
    st.box("body", (1.7, .85, .80), (0, 0, .95), white, .06, parent=e)
    st.box("band", (1.74, .89, .12), (0, 0, 1.28), red, .02, parent=e)
    st.box("top", (1.84, .97, .06), (0, 0, 1.38), brass, .02, parent=e)
    for x in (-.45, .05, .55):
        st.lathe("lid", [(0, .20), (.03, .19), (.03, .13), (.15, .09), (.18, .0), (0, 0)], brass, 28, e).location = (x, 0, 1.41)
    for x in (-.62, .62):
        for s in (-1, 1):
            w = st.empty("w", (x, s * .50, .40), e)
            st.lathe("rim", [(.34, -.03), (.40, -.03), (.40, .03), (.34, .03), (.34, -.03)], red, 36, w).rotation_euler = (math.pi / 2, 0, 0)
            for i in range(10):
                a = TAU * i / 10
                st.tube("spoke", [(0, 0, 0), (.18 * math.cos(a), 0, .18 * math.sin(a)), (.36 * math.cos(a), 0, .36 * math.sin(a))], .013, red, w)
    st.tube("umbrella", [(.1, 0, 1.4), (.1, 0, 2.2), (.1, 0, 3.0)], .03, brass, e)
    for i in range(12):
        a0, a1 = TAU * i / 12, TAU * (i + 1) / 12
        st.mesh_obj("gore", [(.1, 0, 3.05), (.1 + .7 * math.cos(a0), .7 * math.sin(a0), 2.88), (.1 + 1.3 * math.cos(a0), 1.3 * math.sin(a0), 2.48), (.1 + 1.3 * math.cos(a1), 1.3 * math.sin(a1), 2.48), (.1 + .7 * math.cos(a1), .7 * math.sin(a1), 2.88)], [(0, 1, 4), (1, 2, 3, 4)], awn[1] if i % 2 else red, True, e)
    M = sun._folk()
    shirt = st.surface("whiteshirt", (.46, .45, .42), (.70, .69, .65), (.8, .95), 3, .3, 24)
    sun._man((1.95, 2.85, 0), -.1, shirt, M["pants"], M["skin"], st.surface("straw", (.34, .25, .12), (.60, .47, .26), (.7, .9), 6, .5), 1.10, ((.9, 1.2), (1.1, .9)))
    cone, scoop = st.surface("cone", (.30, .16, .06), (.54, .33, .15), (.7, .9), 9, .5), st.surface("scoop", (.60, .30, .30), (.86, .56, .54), (.4, .6), 5, .3)
    for i, (x, y, a, arms) in enumerate(((.55, 1.05, 1.9, ((.4, .5), (1.2, 1.2))), (2.9, .75, -2.4, ((.4, .4), (1.3, 1.1))), (-2.5, 3.8, .6, ((.3, .4), (1.3, 1.2))))):
        g, h = sun._man((x, y, 0), a, [shirt, cloth[1], cloth[2]][i], M["pants"], M["skin"], M["hat"], .74, arms)
        dr.swing(g, ctx, .07, 1.7, i, 2, base=a)
        c = st.empty("ice", (0, -.03, -.36), h[1])
        c.rotation_euler = (sum(arms[1]), 0, 0)
        st.lathe("cone", [(0, -.14), (.045, .02), (0, .02)], cone, 18, c)
        dr.ball("scoop", .055, scoop, (0, 0, .05), c, 1, 16)
    for i, (x, y, z) in enumerate(((-3.75, 2.2, .57), (-3.9, 3.0, .57), (-3.8, 2.6, 1.42))):
        _barrel((x, y, z), (0, 0, i))
    # the sweet smell: amber wisps curling out of the cobbles
    J = [(r.random(), r.uniform(-3.6, 3.8), r.uniform(.8, 9)) for _ in range(26)]

    def wisp(i, t):
        u = (J[i][0] + t * .13) % 1
        return (J[i][1] + .35 * math.sin(t * .8 + i + u * 5), J[i][2], .1 + 2.0 * u, .35 + .7 * u, math.sin(math.pi * u) ** 1.3)
    sun._gas(ctx, 26, wisp, 1.0, ((1, .52, .16), (1, .68, .30)), .30, 8)
    st.motes(150, ((-4, 4), (-3, 9), (.2, 5)), .010, st.glow("pollen", (1, .74, .38), 2.2), F, (.08, 0, .06), 3)
    st.light("SUN", (3.4, 20, 7.5), (0, 0, 0), 3.4, (1, .64, .32), .03)
    st.light("AREA", (-4.0, -5.0, 4.8), (.6, 1, 1), 360, (1, .84, .66), 3).visible_glossy = False
    st.light("AREA", (4.6, -4.4, 4.4), (1.6, 1.4, 1), 170, (.66, .80, 1), 2.6).visible_glossy = False
    st.camera((-.5, -8.0, 2.0), (.15, 2, 2.40), ctx.move, ctx.amount, F, 30, (1.6, 1.8, 1.4), 6)
    st.grade((1, .66, .36), 14, 60, .50, .5, 1.0, .10)


ALL = (molasses_tank, molasses_wave, warning_office, molasses_after, summer_street)
DAY = ((1, .84, .64), (.62, .80, 1), .9)
ROOM = ((1, .82, .60), (.62, .78, 1), .9)
GOLD = ((1, .82, .58), (1, .62, .32), 1.0)
SETS = {
    "molasses_tank": dict(hero=(1.3, 4, 2.4), at=(-1.10, -2.6, None), scale=.80, yaw=26, look=(1.2, 5, 3.4), outfit="none", act="amazed", cam=((-.5, -8.4, 2.0), (.18, 2, 2.95), 29), calm=.35, front=dict(at=(-.85, -3.2, None), yaw=0), light=DAY),
    "molasses_wave": dict(hero=(1.0, 5, 2.0), at=(-1.10, -2.5, None), scale=.80, yaw=26, look=(.8, 5, 2.8), outfit="none", act="brace", cam=((-.4, -8.0, 1.9), (.15, 2, 2.55), 29), calm=.30, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY),
    "warning_office": dict(hero=(1.3, 1.1, 1.6), at=(-1.05, -1.9, 0), scale=.82, yaw=32, look=(1.0, 1.0, 1.5), outfit="none", act="lean_in", cam=((-.4, -7.0, 2.4), (.22, 1, 2.35), 31), calm=.35, front=dict(at=(-.8, -2.5, 0), yaw=0), light=ROOM),
    "molasses_after": dict(hero=(1.3, 2.2, 1.4), at=(-1.10, -2.6, 0), scale=.80, yaw=28, look=(1.2, 2.0, 1.4), outfit="none", act="lean_in", cam=((-.5, -8.0, 2.1), (.15, 2, 2.30), 30), calm=.35, front=dict(at=(-.85, -3.1, 0), yaw=0), light=DAY),
    "summer_street": dict(hero=(1.6, 1.8, 1.6), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.2, 1.6, 1.8), outfit="none", act="point", cam=((-.5, -8.0, 2.0), (.15, 2, 2.40), 30), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=GOLD),
}
