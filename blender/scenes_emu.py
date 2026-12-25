"""The Emu War, 1932: wheat fields full of emus, the ambush by the dam, the truck chase, the war map, parliament, and the winners' podium."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_sky as sky
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau


class Emus:
    """One feathered emu, built once in parts and copied; every copy can stand, graze, walk or run."""

    def __init__(self, ctx):
        self.ctx, r = ctx, random.Random(32)
        plume = [st.surface("plume%d" % i, a, b, (.75, .95), 5, .5, 34) for i, (a, b) in enumerate((((.060, .042, .028), (.200, .150, .105)), ((.018, .014, .013), (.075, .058, .048))))]
        skin = st.surface("emublue", (.055, .085, .110), (.150, .215, .260), (.6, .8), 6, .4, 30)
        scale = st.surface("emuleg", (.060, .050, .042), (.185, .160, .135), (.6, .8), 8, .8, 40)
        beak, eye, pupil = st.surface("beak", (.020, .017, .015), (.060, .052, .046), (.35, .5), 5, .2), st.surface("amber", (.52, .16, .010), (.80, .32, .03), (.05, .1), 3, 0), st.surface("pupil", (.003, .003, .003), (.008, .008, .008), (.04, .08), 3, 0)
        self.bodies, self.necks = [], []
        for mat in plume:
            v, f = [], []

            def blade(p, d, w, L):
                d = Vector(d).normalized()
                s = d.cross(Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)))).normalized() * w
                p, k = Vector(p), len(v)
                m = p + d * L * .55 + Vector((0, 0, -.02))
                e = p + d * L + Vector((0, 0, -.30 * L))
                v.extend([tuple(p - s * .6), tuple(p + s * .6), tuple(m + s), tuple(e), tuple(m - s)])
                f.append((k, k + 1, k + 2, k + 3, k + 4))
            k0 = 26
            for j in range(15):                            # the solid body under the feathers
                e = math.pi * j / 14
                for i in range(k0):
                    a = TAU * i / k0
                    v.append((.225 * math.sin(e) * math.cos(a), .44 * -math.cos(e), 1.04 + .235 * math.sin(e) * math.sin(a) + .08 * math.cos(e) ** 2 * (1 if e < 1.5 else -1)))
            for j in range(14):
                for i in range(k0):
                    f.append((j * k0 + i, j * k0 + (i + 1) % k0, (j + 1) * k0 + (i + 1) % k0, (j + 1) * k0 + i))
            for _ in range(1500):
                y, a = r.uniform(-.42, .46), r.uniform(-.35, math.pi + .35)
                q = math.sqrt(max(.03, 1 - (y / .47) ** 2))
                p = (.215 * q * math.cos(a), y, 1.05 + .235 * q * math.sin(a))
                side = math.cos(a)
                blade(p, (.55 * side, .75, -.35 - .55 * abs(side)), r.uniform(.008, .016), r.uniform(.12, .25))
            for _ in range(220):                           # shaggy tail
                blade((r.uniform(-.13, .13), r.uniform(.32, .46), r.uniform(.96, 1.14)), (r.uniform(-.25, .25), .6, -.9), r.uniform(.010, .018), r.uniform(.22, .36))
            self.bodies.append(dr.hide(st.mesh_obj("emubody", v, f, mat, False)))
            parts = []
            pts = [(0, .06, -.08), (0, -.06, .12), (0, -.09, .34), (0, -.13, .56), (0, -.17, .68)]
            parts.append(st.tube("emuneck", pts, .066, skin, None, lambda u: 1.45 - .75 * u))
            v, f = [], []
            for _ in range(420):
                u = r.random() ** 1.3 * .82
                i = min(3, int(u * 4))
                c = Vector(pts[i]).lerp(Vector(pts[i + 1]), u * 4 - i)
                a, R = r.uniform(0, TAU), .062 * (1.4 - .72 * u)
                blade(c + Vector((R * math.cos(a), R * math.sin(a), 0)), (.5 * math.cos(a), .5 * math.sin(a) + .2, -.9), .008, r.uniform(.06, .13) * (1.2 - .6 * u))
            for _ in range(70):                            # untidy hair on the crown
                a = r.uniform(0, TAU)
                blade((.035 * math.cos(a), -.19 + .05 * math.sin(a), .775), (.6 * math.cos(a), .5 * math.sin(a) + .3, .9), .003, r.uniform(.04, .09))
            parts.append(st.mesh_obj("emufluff", v, f, mat, False))
            h = dr.ball("emuhead", .066, skin, (0, -.205, .725), None, 1, 20)
            h.scale = (.85, 1.35, .92)
            parts.append(h)
            b = st.lathe("emubeak", [(0, .165), (.012, .15), (.030, .06), (.040, 0), (0, 0)], beak, 14)
            b.location, b.rotation_euler, b.scale = (0, -.265, .712), (math.pi / 2 + .14, 0, 0), (1, .62, 1)
            parts.append(b)
            for s in (-1, 1):
                parts.append(dr.ball("emueye", .021, eye, (s * .047, -.235, .745), None, 1, 14))
                parts.append(dr.ball("emupupil", .012, pupil, (s * .062, -.241, .746), None, 1, 10))
            self.necks.append([(dr.hide(o), at) for o, at in [(o, tuple(o.location)) for o in parts]])
        v, f = [], []
        for _ in range(320):
            a, z = r.uniform(0, TAU), -r.uniform(0, .27)
            R = .105 * (1 + z * 1.9)
            blade((R * math.cos(a), R * math.sin(a), z), (.35 * math.cos(a), .35 * math.sin(a) + .2, -1), .012, r.uniform(.08, .15))
        self.thigh = [dr.hide(st.mesh_obj("emuthigh", v, f, plume[0], False)), dr.hide(st.tube("emudrum", [(0, 0, .05), (0, -.03, -.16), (0, -.05, -.34)], .088, plume[0], None, lambda u: 1.2 - .72 * u))]
        self.shin = [dr.hide(st.tube("emushin", [(0, 0, .02), (0, .04, -.10), (0, .10, -.21)], .034, scale, None, lambda u: 1.15 - .25 * u))]
        self.foot = [dr.hide(st.tube("emutarsus", [(0, 0, .02), (0, -.005, -.16), (0, -.01, -.335)], .024, scale, None, lambda u: 1.25 - .25 * u))]
        for a in (-.45, 0, .45):
            self.foot.append(dr.hide(st.tube("emutoe", [(0, -.01, -.33), (.07 * math.sin(a), -.07 * math.cos(a) - .01, -.335), (.15 * math.sin(a), -.15 * math.cos(a) - .01, -.35)], .017, scale, None, lambda u: 1.2 - .6 * u)))

    def __call__(self, loc, yaw, k=1.0, gait="stand", seed=0, dark=False, velocity=(0, 0, 0), ground=None, start=0.0, parent=None):
        """gait: stand (looks about), watch (tall and alert), graze, walk, run. velocity in units a second, from `start` seconds on."""
        ctx, r = self.ctx, random.Random(seed * 7 + 3)
        root = st.empty("emu", loc, parent)
        root.scale, root.rotation_euler = (k, k, k), (0, 0, yaw)
        bob = st.empty("bob", (0, 0, 0), root)
        dr.copy(self.bodies[int(dark)], (0, 0, 0), (0, 0, 0), 1, bob)
        neck = st.empty("neck", (0, -.36, 1.12), bob)
        for o, at in self.necks[int(dark)]:
            c = dr.copy(o, at, tuple(o.rotation_euler), 1, neck)
            c.scale = o.scale
        legs = []
        for s in (-1, 1):
            hip = st.empty("hip", (s * .115, .04, .93), bob)
            for o in self.thigh:
                dr.copy(o, (0, 0, 0), (0, 0, 0), 1, hip)
            knee = st.empty("knee", (0, -.05, -.33), hip)
            for o in self.shin:
                dr.copy(o, (0, 0, 0), (0, 0, 0), 1, knee)
            hock = st.empty("hock", (0, .10, -.21), knee)
            for o in self.foot:
                dr.copy(o, (0, 0, 0), (0, 0, 0), 1, hock)
            legs.append((hip, knee, hock))
        ph, moving = r.uniform(0, TAU), Vector(velocity).length > 0
        rate = {"run": 15.0, "walk": 6.0}.get(gait, 0)
        for f in range(0, ctx.frames + 2, 2):
            t = f / ctx.fps
            go = max(0.0, t - start)
            on = 1.0 if not start else st.smooth(go / .4)
            if moving:
                p = Vector(loc) + Vector(velocity) * go
                if ground:
                    p.z = ground(p.x, p.y)
                root.location = p
                root.keyframe_insert("location", frame=f)
            a = t * rate + ph
            swing = {"run": .72, "walk": .36}.get(gait, 0) * on
            for i, (hip, knee, hock) in enumerate(legs):
                b = a + math.pi * i
                hip.rotation_euler = (swing * math.sin(b) - .10 * swing, 0, 0)
                bend = swing * 1.25 * max(0, math.cos(b))
                knee.rotation_euler, hock.rotation_euler = (bend, 0, 0), (-.7 * bend - .1 * swing * math.sin(b), 0, 0)
                if swing or f == 0:
                    for q in (hip, knee, hock):
                        q.keyframe_insert("rotation_euler", frame=f)
            bob.location = (0, 0, .055 * swing * abs(math.sin(a)))
            bob.rotation_euler = ((.16 if gait == "run" else 0) * on, .05 * swing * math.sin(a), 0)
            if gait == "graze":
                u = .5 + .5 * math.sin(t * .9 + ph)
                peck = 1.55 + .32 * u + .10 * math.sin(t * 7 + ph) * u
                neck.rotation_euler = (peck, 0, .25 * math.sin(t * .5 + ph))
            elif gait == "run":
                neck.rotation_euler = (.50 * on + .10 * math.sin(a * 2), 0, .06 * math.sin(a))
            else:
                turn = math.sin(t * 1.1 + ph) + .5 * math.sin(t * 2.3 + ph)
                neck.rotation_euler = (-.04 + .06 * math.sin(t * 2.1 + ph) + (.14 * math.sin(a * 2) if gait == "walk" else 0), 0, (.45 if gait == "watch" else .60) * max(-1, min(1, turn * 1.4)))
            for q, c in ((bob, "location"), (bob, "rotation_euler"), (neck, "rotation_euler")):
                q.keyframe_insert(c, frame=f)
        root["neck"] = neck.name
        return root


def _wheat(ctx, area, n, skip=lambda x, y: False, ground=lambda x, y: 0, k=1.0, seed=1):
    r = random.Random(seed)
    gold = st.surface("wheat", (.30, .185, .055), (.66, .46, .175), (.7, .9), 3, .3, 20)
    clumps = []
    for c in range(5):
        v, f = [], []
        for _ in range(30):
            x, y, h, lean, a = r.gauss(0, .15), r.gauss(0, .15), r.uniform(.62, .88), r.uniform(.02, .20), r.uniform(0, TAU)
            tip = Vector((x + lean * math.cos(a), y + lean * math.sin(a), h))
            for u in (0, 1):                               # stalk: two crossed slivers
                w = Vector((math.cos(a + u * 1.57), math.sin(a + u * 1.57), 0)) * .0045
                i = len(v)
                b = Vector((x, y, 0))
                v += [tuple(b - w), tuple(b + w), tuple(tip + w * .7), tuple(tip - w * .7)]
                f.append((i, i + 1, i + 2, i + 3))
            d = (tip - Vector((x, y, 0))).normalized() * .115 + Vector((.05 * math.cos(a), .05 * math.sin(a), -.018))
            for u in range(3):                             # the ear
                w = Vector((math.cos(a + u * 1.05), math.sin(a + u * 1.05), 0)) * .017
                i = len(v)
                v += [tuple(tip), tuple(tip + d * .4 + w), tuple(tip + d), tuple(tip + d * .4 - w)]
                f.append((i, i + 1, i + 2, i + 3))
            for u in range(5):                             # the beard
                q = tip + d * r.uniform(.4, .9)
                w = d.normalized() * .10 + Vector((r.uniform(-.04, .04), r.uniform(-.04, .04), .01))
                i = len(v)
                v += [tuple(q), tuple(q + w), tuple(q + w * .5 + Vector((.003, .003, 0)))]
                f.append((i, i + 1, i + 2))
        clumps.append(dr.hide(st.mesh_obj("wheat", v, f, gold, False)))
    (x0, x1), (y0, y1) = area
    for i in range(n):
        y = y0 + (y1 - y0) * r.random() ** 1.5
        x = r.uniform(x0, x1) * (1 + .055 * max(0, y))
        if skip(x, y):
            continue
        o = dr.copy(clumps[i % 5], (x, y, ground(x, y) - .02), (0, 0, r.uniform(0, 6)), k * r.uniform(.85, 1.12))
        if y < 7 and i % 2:
            dr.swing(o, ctx, .045, 1.6, x * .8 + y * .5, 1, 8)


def _gum(loc, k, seed):
    """A eucalyptus: pale leaning trunk, sparse umbrella of leaves."""
    r = random.Random(seed)
    bark = st.surface("gumbark", (.20, .165, .125), (.50, .44, .36), (.7, .9), 1.6, .4, 14)
    leaf = st.surface("gumleaf", (.034, .050, .020), (.120, .145, .062), (.7, .9), 4, .3, 20)
    e = st.empty("gum", loc)
    e.scale, e.rotation_euler = (k, k, k), (0, 0, r.uniform(0, 6))
    top = Vector((.5, .1, 2.6))
    st.tube("trunk", [(0, 0, -.1), (.12, .05, 1.0), (.25, 0, 1.8), tuple(top)], .15, bark, e, lambda u: 1.2 - .5 * u)
    v, f = [], []
    for b in range(9):
        a, l = TAU * b / 9 + r.uniform(-.3, .3), r.uniform(.9, 1.7)
        c = top + Vector((l * math.cos(a), l * math.sin(a), r.uniform(.5, 1.5)))
        st.tube("limb", [tuple(top - Vector((0, 0, r.uniform(0, .8)))), tuple(top.lerp(c, .5) + Vector((0, 0, .1))), tuple(c)], .055, bark, e, lambda u: 1.2 - .85 * u)
        for _ in range(130):
            p = c + Vector((r.gauss(0, .42), r.gauss(0, .42), r.gauss(.1, .20)))
            d = Vector((r.uniform(-.5, .5), r.uniform(-.5, .5), -1)).normalized() * r.uniform(.12, .20)
            s = d.cross(Vector((r.random(), r.random(), .1))).normalized() * .022
            i = len(v)
            v += [tuple(p), tuple(p + d * .5 + s), tuple(p + d), tuple(p + d * .5 - s)]
            f.append((i, i + 1, i + 2, i + 3))
    st.mesh_obj("leaves", v, f, leaf, False, e)
    return e


def _pump(ctx, loc, k=1.0):
    """The iron wind pump that stands on every outback farm."""
    iron = st.surface("galv", (.17, .165, .155), (.40, .39, .37), (.35, .6), 4, .3, 18, metallic=.7)
    e = st.empty("pump", loc)
    e.scale = (k, k, k)
    H, w = 5.2, .75
    c = [(-w, -w), (w, -w), (w, w), (-w, w)]
    for x, y in c:
        st.tube("leg", [(x, y, 0), (x * .55, y * .55, H / 2), (x * .10, y * .10, H)], .04, iron, e)
    for q in range(1, 6):
        z, s = q * H / 6.5, 1 - .9 * q / 6.5
        for (xa, ya), (xb, yb) in zip(c, c[1:] + c[:1]):
            st.tube("rung", [(xa * s, ya * s, z), ((xa + xb) / 2 * s, (ya + yb) / 2 * s, z), (xb * s, yb * s, z)], .018, iron, e)
    hub = st.empty("hub", (0, -.30, H + .1), e)
    st.lathe("hubcap", [(0, -.1), (.12, -.1), (.12, .1), (0, .1)], iron, 20, hub).rotation_euler = (math.pi / 2, 0, 0)
    for i in range(16):
        a = TAU * i / 16
        v = [(.28 * math.cos(a), 0, .28 * math.sin(a)), (1.18 * math.cos(a - .12), .06, 1.18 * math.sin(a - .12)), (1.18 * math.cos(a + .15), -.06, 1.18 * math.sin(a + .15)), (.28 * math.cos(a + .25), 0, .28 * math.sin(a + .25))]
        st.mesh_obj("vane", v, [(0, 1, 2, 3)], iron, False, hub)
    st.key(hub, "rotation_euler", 0, 0, 1)
    st.key(hub, "rotation_euler", ctx.frames, 1.7 * ctx.frames / ctx.fps, 1)
    st.mesh_obj("tail", [(0, .2, H + .1), (0, 1.1, H + .4), (0, 1.7, H + .45), (0, 1.7, H - .25), (0, 1.1, H - .1)], [(0, 1, 2, 3, 4)], iron, False, e)
    return e


def _farmhouse(loc, k=1.0, yaw=0.0):
    e = st.empty("farmhouse", loc)
    e.scale, e.rotation_euler = (k, k, k), (0, 0, yaw)
    board = st.surface("weatherboard", (.30, .27, .22), (.55, .51, .43), (.65, .9), 1.6, .4, 16)
    tin = st.surface("tinroof", (.155, .050, .030), (.360, .150, .095), (.4, .7), 2, .5, 14, metallic=.35)
    dark = st.surface("shade", (.012, .012, .014), (.035, .032, .034), (.3, .6), 2, .1)
    for i in range(13):
        st.box("board", (4.6, .05, .20), (0, 0, .30 + i * .19), board, .008, (.08, 0, 0), e)
    st.box("body", (4.55, 3.2, 2.5), (0, 1.65, 1.4), board, 0, parent=e)
    for x in (-1.4, 1.4):
        st.box("window", (.8, .04, .95), (x, -.05, 1.55), dark, 0, parent=e)
        for dx, dz, sx, sz in ((0, .5, .95, .08), (0, -.5, .98, .09), (.42, 0, .07, 1), (-.42, 0, .07, 1), (0, 0, .035, .95)):
            st.box("trim", (sx, .08, sz), (x + dx, -.07, 1.55 + dz), board, .008, parent=e)
    st.box("door", (.85, .05, 1.9), (0, -.05, 1.25), dark, .01, parent=e)
    st.mesh_obj("roof", [(-2.7, -.3, 2.6), (2.7, -.3, 2.6), (1.5, 1.65, 3.9), (-1.5, 1.65, 3.9), (2.7, 3.6, 2.6), (-2.7, 3.6, 2.6)], [(0, 1, 2, 3), (1, 4, 2), (4, 5, 3, 2), (5, 0, 3)], tin, False, e)
    st.mesh_obj("verandah", [(-2.7, -1.6, 2.15), (2.7, -1.6, 2.15), (2.7, -.25, 2.62), (-2.7, -.25, 2.62)], [(0, 1, 2, 3)], tin, False, e)
    for i in range(28):
        x = -2.65 + i * .196
        st.tube("rib", [(x, -1.62, 2.17), (x, -.9, 2.41), (x, -.27, 2.65)], .022, tin, e)
    for x in (-2.55, -.85, .85, 2.55):
        st.tube("post", [(x, -1.5, 0), (x, -1.5, 1.1), (x, -1.5, 2.2)], .055, board, e)
    st.box("deck", (5.3, 1.5, .14), (0, -.8, .12), board, .02, parent=e)
    st.box("chimney", (.55, .55, 1.5), (1.9, 1.5, 3.8), dr.blocks("brickc", (.12, .045, .03), (.30, .125, .08), (.16, .14, .12), (3, 3, 3)), .01, parent=e)
    return e


def _digger(loc, yaw, k=1.0, arms=((.5, .9), (.5, .9)), parent=None):
    """An Australian soldier of 1932: khaki, slouch hat with one side pinned up."""
    khaki = st.surface("khaki", (.120, .092, .048), (.290, .230, .130), (.8, .95), 3, .5, 24)
    M = sun._folk()
    m, hands = sun._man((0, 0, 0), 0, khaki, khaki, M["skin"], M["hat"], 1.0, arms)
    m.location, m.rotation_euler, m.scale = loc, (0, 0, yaw), (k, k, k)
    if parent:
        m.parent = parent
    felt = st.surface("slouch", (.105, .080, .045), (.235, .185, .110), (.85, .95), 5, .4)
    for o in list(m.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    h = st.empty("cap", (0, -.015, 1.79), m)
    st.lathe("crown", [(0, .150), (.07, .165), (.115, .145), (.130, .03), (.132, 0), (0, 0)], felt, 30, h)
    st.lathe("band", [(.134, .012), (.139, .012), (.137, .045), (.133, .045)], M["hat"], 30, h)
    v, f, n = [], [], 36
    for i in range(n):
        a = TAU * i / n
        up = max(0, math.cos(a)) ** 3                      # pinned up on one side
        for q in range(4):
            R = .128 + .155 * q / 3 * (1 - .72 * up)
            v.append((R * math.cos(a), R * math.sin(a), .008 - .012 * q + .062 * q * up))
    for i in range(n):
        for q in range(3):
            f.append((i * 4 + q, i * 4 + q + 1, ((i + 1) % n) * 4 + q + 1, ((i + 1) % n) * 4 + q))
    st.mesh_obj("brim", v, f, felt, True, h).modifiers.new("t", "SOLIDIFY").thickness = .008
    belt = st.surface("webbing", (.085, .060, .030), (.200, .150, .085), (.6, .8), 4, .4)
    st.lathe("belt", [(.243, .90), (.258, .90), (.258, .97), (.243, .97)], belt, 30, m).scale = (1.10, .86, 1)
    return m, hands


def _gun(loc, yaw, parent=None):
    """The Lewis gun: fat cooling tube and a round pan on top, on a tripod."""
    steel, wood = st.surface("gunsteel", (.016, .017, .020), (.060, .063, .070), (.28, .5), 5, .2, metallic=.75), st.surface("gunwood", (.075, .038, .018), (.20, .110, .055), (.4, .6), 3, .4, 16)
    e = st.empty("gun", loc, parent)
    e.rotation_euler = (0, 0, yaw)
    g = st.empty("top", (0, 0, .62), e)
    st.lathe("jacket", [(0, 0), (.055, 0), (.058, .03), (.058, .60), (.048, .62), (.030, .64), (.030, .80), (.044, .82), (.044, .90), (0, .90)], steel, 28, g).rotation_euler = (math.pi / 2, 0, 0)
    st.box("receiver", (.075, .46, .10), (0, .22, 0), steel, .012, parent=g)
    st.lathe("pan", [(0, 0), (.150, 0), (.155, .012), (.155, .045), (.05, .055), (0, .055)], steel, 36, g).location = (0, .10, .055)
    for i in range(24):
        a = TAU * i / 24
        st.box("rib", (.010, .10, .008), (.10 * math.cos(a), .10 + .10 * math.sin(a), .108), steel, 0, (0, 0, a + math.pi / 2), g)
    st.box("stock", (.045, .34, .10), (0, .60, -.045), wood, .02, (.12, 0, 0), g)
    st.box("grip", (.035, .05, .13), (0, .38, -.10), wood, .012, (.3, 0, 0), g)
    for i in range(3):
        a = TAU * i / 3 + math.pi / 2
        st.tube("pod", [(0, .05, .60), (.22 * math.cos(a), .05 + .22 * math.sin(a), .30), (.42 * math.cos(a), .05 + .42 * math.sin(a), 0)], .018, steel, e)
    return e, g


def _dust(ctx, base, vel, n=16, seed=1, size=.5, power=.30):
    """Kicked-up dust trailing behind something that moves at `vel`."""
    r = random.Random(seed)
    j = [(r.random(), r.uniform(-1, 1), r.uniform(.6, 1.2)) for _ in range(n)]

    def place(i, t):
        u = (j[i][0] + t * .55) % 1
        birth = max(0, t - u * 1.8)
        return (base[0] + vel[0] * birth + j[i][1] * .25 * (1 + u), base[1] + vel[1] * birth + j[i][1] * .2, base[2] + .10 + .55 * u * j[i][2], size * (.35 + 1.5 * u), (1 - u) ** 1.2 * min(1, u * 8))
    sun._gas(ctx, n, place, 1.0, ((.86, .56, .32), (.92, .66, .42)), power, seed)


def _outback(top=(.020, .140, .520), low=(.62, .74, .86), strength=.72, ground=None):
    sky._daysky(top, low, strength, .45)
    red = st.surface("redearth", (.150, .052, .020), (.400, .175, .080), (.85, .97), 1.0, .9, 12)
    st.terrain("ground", 120, 260, ground or (lambda x, y: .05 * st.fbm(x, y, 2.2, 5, 1)), red, (0, 38))


def _scrub(n, seed, near=8, far=44):
    r = random.Random(seed)
    m = [st.surface("scrub%d" % i, a, b, (.8, .95), 3, .5, 14) for i, (a, b) in enumerate((((.050, .062, .026), (.150, .165, .078)), ((.105, .085, .038), (.260, .215, .110))))]
    t = [dr.hide(dr.tuft("scrub", m[i % 2], 60, .42, .55, i)) for i in range(6)]
    for i in range(n):
        y = r.uniform(near, far)
        dr.copy(t[i % 6], (r.uniform(-1, 1) * (6 + y * .7), y, 0), (0, 0, r.uniform(0, 6)), r.uniform(.8, 2.4))


def emu_field(ctx):
    """A West Australian wheat farm in the sun. show=raid: emus everywhere, eating the crop. show=leader: heads down, while one tall black-plumed emu keeps watch."""
    lead, F, r = ctx.p.get("show", "raid") == "leader", ctx.frames, random.Random(20000)
    _outback()
    E = Emus(ctx)
    path = lambda x, y: abs(x + .75 - .10 * y) < 1.35 + .02 * y or (y < 1.2 and x < 1.0) or y < -1.6 or (y < 2.2 and x < 2.4)
    _wheat(ctx, ((-6.2, 6.2), (-1.4, 24)), 2300, path)
    _pump(ctx, (4.4, 13, 0), .95)
    _farmhouse((-6.8, 21, 0), 1.15, .35)
    for i, (x, y, k) in enumerate(((9.5, 22, 1.5), (-12, 27, 1.7), (3.0, 31, 1.6), (-3.4, 34, 1.5), (14, 30, 1.7))):
        _gum((x, y, 0), k, i)
    _scrub(90, 4, 25, 60)
    if lead:
        E((1.45, .7, 0), -.45, 1.42, "watch", 1, True)
        spots = [(2.8, 3.0, 1.9), (-.2, 4.2, -1.2), (1.5, 5.0, 2.6), (3.6, 5.6, .7), (-2.7, 5.0, 1.4), (.6, 7.4, -.6), (-1.2, 8.6, 2.2), (2.6, 8.6, -2.0), (-3.8, 8.5, .4), (4.6, 9.0, 2.7)]
        for i, (x, y, a) in enumerate(spots):
            E((x, y, 0), a, r.uniform(.92, 1.05), "graze", i + 2)
    else:
        near = [(1.55, 1.3, .9, "graze"), (2.75, 2.5, -1.0, "stand"), (.55, 3.4, 2.4, "graze"), (-2.7, 3.6, -.9, "graze"), (3.6, 4.6, 2.0, "graze"), (1.6, 5.4, -.3, "stand"), (-.6, 6.4, 1.2, "walk"), (-3.6, 6.8, .7, "graze"), (2.7, 7.6, -2.4, "graze"), (.5, 9.0, .5, "stand")]
        for i, (x, y, a, g) in enumerate(near):
            E((x, y, 0), a, r.uniform(.95, 1.10), g, i, i % 6 == 4, (.25 * math.sin(a), -.25 * math.cos(a), 0) if g == "walk" else (0, 0, 0))
        for i in range(24):
            y = r.uniform(11, 26)
            E((r.uniform(-1, 1) * (3 + y * .33), y, 0), r.uniform(0, 6), r.uniform(.95, 1.1), "graze" if i % 3 else "stand", 30 + i)
    wood = st.surface("fencepost", (.12, .085, .055), (.33, .25, .175), (.8, .95), 2.4, .8, 16)
    wire = st.surface("fencewire", (.06, .055, .05), (.18, .17, .16), (.4, .6), 5, .1, metallic=.6)
    P = [(-4.7 + .15 * i, -1.2 + i * 2.2) for i in range(9)]
    for i, (x, y) in enumerate(P):
        lean = .22 if i in (2, 3) else .03
        st.tube("post", [(x, y, -.05), (x + lean * .5, y, .6), (x + lean, y, 1.2)], .055, wood)
    for z in (.4, .75, 1.08):
        for (xa, ya), (xb, yb) in zip(P, P[1:]):
            sag = .30 if abs(ya - 4.6) < 1.5 else .04       # flattened where they came through
            st.tube("wire", [(xa, ya, z), ((xa + xb) / 2, (ya + yb) / 2, z - sag), (xb, yb, z)], .008, wire)
    chaff = st.surface("chaff", (.45, .32, .13), (.74, .56, .27), (.7, .9), 4, 0)
    st.motes(150, ((-5, 5), (-4, 9), (.2, 4)), .011, chaff, F, (.35, 0, .04), 3)
    st.light("SUN", (-6, -4, 6.0), (0, 3, .5), 3.6, (1, .80, .54), .02)
    st.light("AREA", (4.8, -4.8, 4.8), (.6, 0, .9), 190, (.66, .82, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.0), (.15, 2, 2.30), ctx.move, ctx.amount, F, 30, (1.4, 1.2, 1.4), 6)
    st.grade((.78, .74, .68), 24, 110, .16, .6, 1.0, .10)


def emu_ambush(ctx):
    """Behind sandbags by a farm dam: two soldiers wait with their Lewis gun as a thousand emus come to drink. The gun jams, and the birds scatter."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1000)
    _outback((.075, .110, .300), (1, .52, .24), .74)
    E = Emus(ctx)
    m, n, b = st.material("dam")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.055, .035, .022, 1), .05
    w = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 3, "Detail": 4}).outputs[0]
    n.link(n.add("ShaderNodeBump", {"Height": w, "Strength": .15, "Distance": .05}).outputs[0], b.inputs["Normal"])
    st.mesh_obj("water", [(.6 + (6.4 + .5 * math.sin(3 * t)) * math.cos(t), 9.0 + (2.5 + .3 * math.cos(4 * t)) * math.sin(t), .10) for t in [TAU * i / 60 for i in range(60)]], [tuple(range(60))], m, False)
    burst = F / fps * .62                                  # the gun jams and they run
    for i in range(46):
        y = 6.0 + 1.0 * r.random() if i < 9 else r.uniform(12, 27)
        x = -4.2 + i * 1.02 + r.uniform(-.3, .3) if i < 9 else r.uniform(-1, 1) * (3.5 + y * .36)
        a = r.uniform(-.5, .5)
        out = Vector((x - .8 + r.uniform(-.4, .4), .8, 0)).normalized()
        if i % 3 == 0:
            E((x, y, 0), a, r.uniform(1.0, 1.15), "graze" if i < 9 else "stand", i)
        else:
            q = E((x, y, 0), a, r.uniform(1.0, 1.15), "run", i, i % 9 == 5, tuple(out * r.uniform(2.4, 4.0)), None, burst + r.uniform(0, .25))
            face = math.atan2(out.x, -out.y)
            for f, v in ((0, a), (round(burst * fps), a), (round((burst + .3) * fps), face)):
                q.rotation_euler = (0, 0, v)
                q.keyframe_insert("rotation_euler", frame=f)
    sack = st.surface("sandbag", (.175, .130, .078), (.400, .320, .210), (.85, .95), 2.6, .6, 26)
    for lv in range(4):
        for i in range(8 - lv // 2):
            o = st.rock("bag", (.27, .15, .10), sack, (lv * 9 + i) % 7, 4, .08)
            o.location = (.25 + lv % 2 * .22 + i * .47, 1.75 + .02 * r.random(), .10 + lv * .165)
            o.rotation_euler = (0, 0, r.uniform(-.10, .10))
    e, g = _gun((1.55, 1.18, .30), math.pi, None)
    for f in range(0, F + 1):                              # it rattles, then stops dead
        t = f / fps
        firing = burst - .9 < t < burst - .1
        g.location = (0, .018 * (f % 3) if firing else 0, .62)
        g.keyframe_insert("location", frame=f)
    flash = sky._core("muzzle", (1.55, 2.35, .92), 10, (1, .60, .22), .5)
    for f in range(0, F + 1):
        t = f / fps
        k = .10 + .05 * (f % 2) if burst - .9 < t < burst - .1 and f % 3 == 0 else .001
        flash.scale = (k, k, k)
        flash.keyframe_insert("scale", frame=f)
    sky._smoke(ctx, (1.55, 1.05, 1.02), 7, 1.1, (.62, .60, .58), .16, .22, 9)
    a, _ = _digger((1.50, .35, -.38), math.pi + .05, 1.10, ((1.35, .35), (1.35, .35)))
    c, h = _digger((2.55, .75, -.30), 2.35, 1.08, ((.7, 1.5), (2.3, .9)))
    dr.swing(c, ctx, .09, 2.2, 0, 2, base=2.35)
    dr.swing(a, ctx, .05, 1.7, 1, 2, base=math.pi)
    box = st.surface("ammobox", (.050, .058, .030), (.125, .140, .078), (.6, .85), 3, .4, 16)
    for i, (x, y, z, q) in enumerate(((3.35, .55, .14, .2), (3.30, .60, .41, -.1), (.35, .75, .14, .5))):
        st.box("ammo", (.52, .30, .25), (x, y, z), box, .015, (0, 0, q))
        st.box("lid", (.54, .32, .03), (x, y, z + .12), box, .008, (0, 0, q))
    brass = st.surface("brasscase", (.52, .30, .07), (.86, .58, .20), (.15, .3), 5, .1, metallic=1)
    for i in range(46):
        o = st.lathe("shell", [(0, 0), (.011, 0), (.011, .055), (.007, .065), (.007, .075), (0, .075)], brass, 10)
        o.location, o.rotation_euler = (1.55 + r.gauss(.25, .32), 1.0 + r.gauss(-.2, .25), .055), (math.pi / 2, r.uniform(0, 6), r.uniform(0, 6))
    for i, (x, y, k) in enumerate(((-5.4, 13, 1.25), (6.6, 15, 1.35), (-9, 25, 1.7), (10.5, 27, 1.7), (1.5, 33, 1.5))):
        _gum((x, y, 0), k, i + 20)
    _scrub(110, 8, 12, 60)
    dry = st.surface("drygrass", (.16, .105, .040), (.42, .30, .130), (.8, .95), 3, .3)
    for i in range(6):
        t = dr.hide(dr.tuft("drygrass", dry, 26, .32, .22, i))
        for _ in range(22):
            dr.copy(t, (r.uniform(-5, 5), r.uniform(-3.4, 6), 0), (0, 0, r.random() * 6), r.uniform(.6, 1.2))
    st.light("SUN", (7, 9, 4.2), (0, 0, .5), 3.4, (1, .60, .30), .03)
    st.light("AREA", (-4.2, -5.4, 4.6), (.6, .4, .8), 330, (1, .82, .62), 3).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 4.2), (1.6, .8, .8), 160, (.60, .76, 1), 2.4).visible_glossy = False
    st.camera((-.5, -8.0, 2.35), (.15, 2, 2.15), ctx.move, ctx.amount, F, 30, (1.6, 1.0, 1.1), 6)
    st.grade((.92, .52, .28), 16, 80, .42, .55, 1.0, .15)


def _wheel(e, x, y, R, tyre, hubm, ctx, speed):
    w = st.empty("wheel", (x, y, R), e)
    t = st.lathe("tyre", [(R * .74, -.07), (R * .97, -.075), (R, -.04), (R, .04), (R * .97, .075), (R * .74, .07), (R * .74, -.07)], tyre, 40, w)
    t.rotation_euler = (0, math.pi / 2, 0)
    for i in range(12):
        a = TAU * i / 12
        st.tube("spoke", [(0, .06 * math.cos(a), .06 * math.sin(a)), (0, R * .4 * math.cos(a), R * .4 * math.sin(a)), (0, R * .76 * math.cos(a), R * .76 * math.sin(a))], .017, hubm, w)
    st.lathe("cap", [(0, -.09), (.07, -.08), (.09, 0), (.07, .08), (0, .09)], hubm, 20, w).rotation_euler = (0, math.pi / 2, 0)
    st.key(w, "rotation_euler", 0, 0, 0)
    st.key(w, "rotation_euler", ctx.frames, speed * ctx.frames / ctx.fps / R, 0)


def gun_truck(ctx):
    """The truck chase: a 1930s army truck bounces over the paddock with the gun on its tray, and the emus are simply faster."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(77)
    _outback()
    E = Emus(ctx)
    paint, tyre = st.surface("truckgreen", (.050, .062, .032), (.130, .150, .082), (.30, .5), 2, .2, 12), st.surface("tyre", (.012, .011, .011), (.045, .040, .036), (.8, .95), 6, .6)
    hubm, black = st.surface("spokes", (.17, .13, .06), (.36, .29, .16), (.5, .7), 4, .2), st.surface("fender", (.008, .008, .009), (.028, .028, .030), (.18, .35), 3, .1)
    wood = sun._panel("tray", (.090, .055, .030), (.250, .165, .095))
    chrome = st.surface("chrome", (.42, .42, .42), (.72, .72, .70), (.10, .2), 5, 0, metallic=1)
    e = st.empty("truck", (0, 0, 0))
    body = st.empty("body", (0, 0, 0), e)                  # it drives toward -Y (local)
    for x in (-.72, .72):
        for y in (-1.25, 1.35):
            _wheel(e, x, y, .42, tyre, hubm, ctx, 5.0)
    st.box("frame", (.9, 3.9, .14), (0, .15, .55), black, .02, parent=body)
    st.box("hood", (.80, 1.15, .52), (0, -1.45, .98), paint, .12, parent=body)
    st.box("radiator", (.66, .10, .62), (0, -2.05, .98), chrome, .05, parent=body)
    st.box("grille", (.54, .04, .48), (0, -2.10, .97), black, .02, parent=body)
    for i in range(9):
        st.box("slat", (.018, .03, .46), (-.24 + i * .06, -2.125, .97), chrome, 0, parent=body)
    for s in (-1, 1):
        st.lathe("lamp", [(0, 0), (.10, .03), (.145, .15), (.15, .19), (0, .20)], chrome, 28, body).location = (s * .46, -1.92, 1.12)
        q = bpy.context.scene.collection.objects[-1]
        q.rotation_euler = (math.pi / 2, 0, 0)
        st.lathe("lens", [(0, .205), (.135, .20)], st.glow("lens", (1, .90, .68), .9), 24, q)
        st.tube("mudguard", [(s * .74, -1.85, .55), (s * .76, -1.62, .90), (s * .76, -1.22, 1.0), (s * .76, -.85, .82), (s * .76, -.55, .48)], .13, black, body)
        st.box("running", (.30, 1.0, .06), (s * .76, -.12, .44), black, .02, parent=body)
        st.tube("rearguard", [(s * .76, .88, .72), (s * .76, 1.1, .96), (s * .76, 1.4, .98), (s * .76, 1.7, .90), (s * .76, 1.88, .66)], .10, black, body)
    st.box("cowl", (1.10, .35, .75), (0, -.78, 1.02), paint, .08, parent=body)
    st.box("doors", (1.24, .95, .72), (0, -.20, .98), paint, .06, parent=body)
    st.box("roof", (1.30, 1.15, .09), (0, -.18, 2.04), black, .04, parent=body)
    for s in (-1, 1):
        for y in (-.72, .32):
            st.tube("pillar", [(s * .58, y, 1.30), (s * .59, y + .03, 1.7), (s * .60, y + .05, 2.02)], .032, black, body)
    ws = st.box("windscreen", (1.10, .02, .60), (0, -.74, 1.68), dr.glass("screen", (.75, .88, 1), .5), 0, parent=body)
    ws.visible_shadow = False
    st.box("deck", (1.72, 1.95, .08), (0, 1.28, 1.02), wood, .01, parent=body)
    for s in (-1, 1):
        for z in (1.16, 1.32):
            st.box("rail", (.05, 1.95, .12), (s * .86, 1.28, z), wood, .01, parent=body)
    d, _ = _digger((-.18, -.05, .42), .0, .92, ((1.25, .5), (1.25, .5)), body)
    _gun((0, .95, 1.06), 0, body)
    g, hands = _digger((.10, 1.72, 1.06), .05, .98, ((1.1, .7), (2.7, .3)), body)
    way = Vector((-.40, -1.0, 0)).normalized()
    e.rotation_euler = (0, 0, math.atan2(way.x, -way.y))
    x0 = Vector((2.55, 4.6, 0))
    for f in range(0, F + 1):
        t = f / fps
        e.location = x0 + way * (.32 * t)                  # the camera drives along; the ground streams by instead
        bump = abs(math.sin(t * 9.0)) * .16 + .07 * math.sin(t * 23)
        body.location = (0, 0, max(0, bump))
        body.rotation_euler = (.075 * math.sin(t * 9.0 + .7), .07 * math.sin(t * 6.3), 0)
        g.location = (.10, 1.72, 1.06 + .10 * abs(math.sin(t * 9.0 + 1.1)))
        g.rotation_euler = (.16 * math.sin(t * 9.0 + 2), .20 * math.sin(t * 6.3 + 1), .05 + .2 * math.sin(t * 4))
        for o, ps in ((e, ("location",)), (body, ("location", "rotation_euler")), (g, ("location", "rotation_euler"))):
            for p in ps:
                o.keyframe_insert(p, frame=f)
    for i, (x, y, k) in enumerate(((.55, 1.9, 1.12), (-.65, 3.3, 1.08), (-2.7, 2.2, 1.12), (2.55, .75, 1.10), (-1.9, 5.0, 1.05), (.1, 6.0, 1.05), (-3.6, 5.8, 1.05), (4.2, 6.6, 1.0), (-2.4, 8.4, 1.0), (.9, 9.2, 1.0), (4.0, 9.8, 1.0))):
        E((x, y, 0), math.atan2(way.x, -way.y) + r.uniform(-.10, .10), k, "run", i, i == 2, tuple(way * r.uniform(.42, .60)))
    _dust(ctx, (3.1, 6.2, 0), (way.x * .32, way.y * .32), 26, 3, .95, .24)
    for i, (x, y) in enumerate(((.6, 2.3), (-.6, 3.7), (-2.6, 2.6), (2.6, 1.1))):
        _dust(ctx, (x, y, 0), (way.x * .5, way.y * .5), 7, 10 + i, .34, .20)
    # the ground rushing past: tufts and stones slide by and come round again
    m = st.surface("drygrass", (.16, .105, .040), (.42, .30, .130), (.8, .95), 3, .3)
    stone = st.surface("redstone", (.115, .045, .022), (.300, .140, .075), (.8, .95), 2, .8, 12)
    t0 = [dr.hide(dr.tuft("drygrass", m, 30, .36, .25, i)) for i in range(4)] + [dr.hide(st.rock("stone", (.11, .10, .07), stone, i, 3, .3)) for i in range(2)]
    back, L = -way, 17.0
    for i in range(210):
        p = Vector((r.uniform(-9, 9), r.uniform(-6, 13), 0))
        o = dr.copy(t0[i % 6], p, (0, 0, r.uniform(0, 6)), r.uniform(.6, 1.4))
        s0 = r.uniform(0, L)
        for f in range(0, F + 2, 2):
            s = (s0 + 4.6 * f / fps) % L
            o.location = Vector((p.x, 0, 0)) - back * 7.5 + back * s
            fade = min(1, (L - s) / .6, s / .6)
            o.scale = (max(.01, fade),) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    for i, (x, y, k) in enumerate(((-8, 24, 1.6), (7.5, 26, 1.7), (-1, 32, 1.6), (13, 31, 1.7), (-14, 30, 1.8))):
        _gum((x, y, 0), k, i + 40)
    _scrub(120, 9, 17, 60)
    st.light("SUN", (-6, -4, 5.4), (0, 3, .5), 3.6, (1, .80, .54), .02)
    st.light("AREA", (4.8, -4.8, 4.8), (.8, .6, .9), 210, (.66, .82, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.15), (.15, 2, 2.20), ctx.move, ctx.amount, F, 30, (1.8, 2.5, 1.4), 7)
    st.grade((.78, .74, .68), 22, 110, .16, .6, 1.0, .10)


def war_map(ctx):
    """The major's table by lamplight: a sand map of the farms, two toy soldiers, and little emus breaking into groups and slipping past every arrow."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(5)
    st.world_color((.028, .022, .016), 1)
    canvas = st.surface("tentwall", (.200, .165, .105), (.420, .360, .250), (.85, .95), 1.2, .5, 14)
    v, k, j = [], 60, 16                                   # inside of a big tent
    for q in range(j + 1):
        for i in range(k + 1):
            x = -7 + 14 * i / k
            z = 9.0 * q / j
            v.append((x, 5.0 - .75 * max(0, z - 3.0) + .10 * math.sin(x * 2.1) + .05 * math.sin(x * 5 + z), z))
    st.mesh_obj("wall", v, [(q * (k + 1) + i, q * (k + 1) + i + 1, (q + 1) * (k + 1) + i + 1, (q + 1) * (k + 1) + i) for q in range(j) for i in range(k)], canvas)
    earth = st.surface("floor", (.085, .040, .020), (.230, .125, .068), (.85, .97), 1.1, .9, 12)
    st.terrain("ground", 24, 120, lambda x, y: .04 * st.fbm(x, y, 1.6, 4, 1), earth, (0, 2))
    pole = st.surface("tentpole", (.105, .065, .035), (.270, .180, .105), (.6, .8), 3, .5, 16)
    for x in (-3.6, 4.4):
        st.tube("pole", [(x, 4.2, 0), (x, 4.0, 3), (x, 3.4, 6.2)], .07, pole)
    wood = sun._panel("tabletop", (.080, .044, .022), (.225, .135, .072))
    X, Y, Z = 1.15, 1.05, 1.02
    W, D = 3.5, 2.1
    e = st.empty("tilt", (X, Y, Z))
    e.rotation_euler = (math.radians(17), 0, 0)            # tipped toward us so the map can be read
    st.box("top", (W + .24, D + .24, .10), (0, 0, -.05), wood, .02, parent=e)
    for x, y, sx, sy in ((0, D / 2 + .06, W + .24, .10), (0, -D / 2 - .06, W + .24, .10), (W / 2 + .06, 0, .10, D + .2), (-W / 2 - .06, 0, .10, D + .2)):
        st.box("rim", (sx, sy, .16), (x, y, .04), wood, .015, parent=e)
    for sx in (-1, 1):
        for sy in (-1, 1):
            st.tube("tleg", [(X + sx * 1.6, Y + sy * .85, 0), (X + sx * 1.55, Y + sy * .85, .5), (X + sx * 1.5, Y + sy * .85, .95 + sy * .25)], .055, wood)
    sand = st.surface("mapsand", (.36, .185, .080), (.66, .405, .205), (.85, .97), 3, .5, 40)
    hz = lambda x, y: .03 + .05 * max(0, st.fbm(x * 2.4, y * 2.4, 1.6, 4, 3)) + .10 * math.exp(-((x - 1.25) ** 2 + (y - .62) ** 2) / .05)
    t = st.terrain("map", 1, 110, lambda x, y: hz(x * W, y * D), sand, (0, 0))
    t.parent, t.scale = e, (W, D, 1)
    green = st.surface("mapwheat", (.42, .30, .07), (.74, .56, .18), (.8, .95), 9, .8, 60)
    for x, y, a, b in ((-1.05, .45, .62, .42), (-.15, .62, .50, .34), (.62, -.10, .52, .46), (-.95, -.35, .60, .40)):
        st.box("paddock", (a, b, .03), (x, y, .055), green, .006, parent=e)
        for q in range(7):
            st.box("furrow", (a, .012, .02), (x, y - b / 2 + (q + .5) * b / 7, .075), green, 0, parent=e)
    blue = st.surface("maplake", (.020, .110, .170), (.045, .200, .270), (.08, .15), 4, 0)
    st.mesh_obj("lake", [(.10 + .26 * math.cos(q) * (1 + .15 * math.sin(3 * q)), -.62 + .15 * math.sin(q), .085) for q in [TAU * i / 30 for i in range(30)]], [tuple(range(30))], blue, False, e)
    ribbon = st.surface("redtape", (.36, .015, .012), (.60, .045, .030), (.6, .8), 5, .1)
    for (xa, ya), (xb, yb), bend in (((1.35, -.80), (.25, .15), .20), ((1.45, -.55), (.55, .62), -.25)):
        P = [Vector((xa, ya)).lerp(Vector((xb, yb)), u) + Vector((yb - ya, xa - xb)) * bend * math.sin(math.pi * u) for u in [i / 12 for i in range(13)]]
        st.tube("arrow", [(p.x, p.y, .115) for p in P], .020, ribbon, e)
        q = (P[-1] - P[-3]).normalized()
        s = Vector((-q.y, q.x))
        tip = P[-1] + q * .14
        o = st.mesh_obj("head", [(tip.x, tip.y, .12), (P[-1].x + s.x * .08, P[-1].y + s.y * .08, .12), (P[-1].x - s.x * .08, P[-1].y - s.y * .08, .12)], [(0, 1, 2)], ribbon, False, e)
        o.modifiers.new("t", "SOLIDIFY").thickness = .03
    for x, y, a in ((1.42, -.92, 2.4), (1.60, -.68, 2.2)):
        _digger((x, y, .05), a, .24, ((1.3, .3), (1.3, .3)), e)
    _farm = _farmhouse((1.25, .30, .05), .075, -.4)
    _farm.parent = e
    E = Emus(ctx)
    split = min(1.4, F / fps * .3)
    for i in range(27):                                    # one mob becomes many
        g = i % 5
        a = [2.75, 1.9, 3.6, 4.4, .95][g] + r.uniform(-.12, .12)
        x, y = -.18 + r.uniform(-.24, .24), .10 + r.uniform(-.18, .18)
        d = Vector((math.cos(a), .72 * math.sin(a), 0)) * r.uniform(.16, .26)
        q = E((x, y, .07), 0, .17, "run", i, i < 5, tuple(d), None, split, e)
        for f, v in ((0, r.uniform(0, 6)), (round(split * fps), None), (round((split + .3) * fps), math.atan2(d.x, -d.y))):
            if v is None:
                v = q.rotation_euler[2]
            q.rotation_euler = (0, 0, v)
            q.keyframe_insert("rotation_euler", frame=f)
        for f in range(0, F + 3, 3):                       # they stop at the edge of the board
            t = min(max(0, f / fps - split), 4.6)
            q.location = (max(-1.66, min(1.62, x + d.x * t)), max(-.98, min(.98, y + d.y * t)), .075)
            q.keyframe_insert("location", frame=f)
    M = sun._folk()
    maj, _ = _digger((2.55, 2.55, 0), .55, 1.16, ((.9, 1.3), (.6, 1.6)))
    dr.swing(maj, ctx, .05, .9, 0, 2, base=.55)
    ser, _ = _digger((.55, 2.85, 0), -.25, 1.12, ((2.5, 1.2), (.4, .8)))
    dr.swing(ser, ctx, .05, 1.1, 2, 2, base=-.25)
    dr.hanging_lamp(ctx, (1.15, 1.35, 3.45), 6.2, 1, 120)
    mug = st.surface("enamelmug", (.44, .43, .40), (.66, .65, .61), (.15, .3), 4, .1)
    st.box("crate", (.8, .6, .75), (3.65, .35, .38), wood, .02, (0, 0, .2))
    st.lathe("mug", [(0, 0), (.055, 0), (.06, .11), (.052, .11), (.047, .01), (0, .01)], mug, 24).location = (3.55, .25, .76)
    st.box("papers", (.36, .26, .03), (3.80, .42, .775), st.surface("paper", (.56, .50, .38), (.74, .68, .54), (.85, .95), 2, .1), 0, (0, 0, .5))
    st.motes(120, ((-3, 4), (-2, 4), (.6, 4.5)), .009, st.glow("dust", (1, .76, .44), 1.6), F, (.10, 0, .05), 5)
    st.light("AREA", (1.1, .2, 4.3), (1.15, 1.0, 1.0), 230, (1, .74, .44), 1.0).visible_glossy = False
    st.light("AREA", (-4.0, -4.8, 4.4), (.2, .4, .9), 250, (1, .82, .60), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -2.8, 4.0), (1.6, .8, 1.0), 120, (.58, .76, 1), 1.8).visible_glossy = False
    st.camera((-.4, -6.9, 2.75), (.20, 1, 1.95), ctx.move, ctx.amount, F, 31, (1.0, .7, 1.15), 5)
    st.grade(bloom=.42, threshold=1.0, exposure=.30)


def parliament(ctx):
    """Australia's parliament in 1932: green benches, dark panelling, a politician on his feet, and everyone laughing."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1932)
    st.world_color((.026, .024, .022), 1)
    panel, trim = sun._panel("chamber", (.090, .048, .022), (.245, .145, .075)), sun._panel("trimwood", (.045, .021, .010), (.130, .067, .034))
    gold = st.bronze("gilding", .02, 5)
    carpet = st.surface("carpet", (.010, .055, .032), (.030, .115, .068), (.9, 1), 5, .5, 50)
    st.box("floor", (18, 18, .1), (0, 2, -.05), carpet, 0)
    st.box("wall", (16, .3, 10), (0, 7.5, 5), st.surface("cream", (.34, .315, .255), (.52, .49, .41), (.8, .95), 1.2, .2, 10), 0)
    for i in range(18):
        x = -6.4 + i * .76
        st.box("panel", (.62, .06, 2.0), (x, 7.31, 1.2), panel, .03)
        st.box("inset", (.42, .05, 1.6), (x, 7.27, 1.2), trim, .02)
        st.box("panel", (.62, .06, .85), (x, 7.31, 2.75), panel, .03)
    st.box("dado", (16, .18, .14), (0, 7.24, 3.28), trim, .03)
    for x in (-4.6, -1.9, 4.2, 6.9):                       # tall windows with daylight
        st.box("pane", (1.1, .05, 2.2), (x, 7.32, 4.9), st.glow("daywindow", (.66, .82, 1), 1.5), 0)
        for dx, dz, sx, sz in ((0, 1.14, 1.34, .13), (0, -1.14, 1.40, .15), (.6, 0, .12, 2.3), (-.6, 0, .12, 2.3), (0, 0, .05, 2.2), (0, .4, 1.1, .05), (0, -.4, 1.1, .05)):
            st.box("sash", (sx, .12, sz), (x + dx, 7.27, 4.9 + dz), trim, .012)
    # the Speaker's chair under a carved canopy
    sx, sy = 1.15, 6.1
    st.box("dais", (3.2, 2.0, .34), (sx, sy, .17), trim, .03)
    st.box("back", (1.5, .16, 3.5), (sx, sy + .55, 2.05), panel, .03)
    st.box("leather", (.95, .06, 1.35), (sx, sy + .44, 1.75), st.surface("greenleather", (.010, .060, .030), (.030, .140, .075), (.32, .5), 2.4, .5, 26), .04)
    st.box("canopy", (2.0, 1.1, .16), (sx, sy + .20, 3.85), trim, .03)
    st.lathe("crest", [(0, 0), (.42, 0), (.38, .08), (.20, .30), (.10, .50), (0, .60)], gold, 32).location = (sx, sy + .1, 3.95)
    for s in (-1, 1):
        st.tube("column", [(sx + s * .85, sy - .15, .34), (sx + s * .85, sy - .15, 2), (sx + s * .85, sy - .15, 3.8)], .07, trim)
        st.box("arm", (.14, .75, .10), (sx + s * .55, sy + .1, 1.18), trim, .02)
    st.box("desk", (1.9, .55, .95), (sx, sy - .75, .80), panel, .03)
    # the table with the mace
    st.box("table", (1.15, 2.1, .10), (sx + .1, 3.4, .95), trim, .02)
    st.box("tablebody", (.95, 1.9, .85), (sx + .1, 3.4, .48), panel, .03)
    m = st.lathe("mace", [(0, -.65), (.035, -.65), (.025, -.60), (.025, .30), (.05, .33), (.03, .37), (.09, .46), (.10, .56), (.05, .64), (.07, .70), (0, .76)], gold, 28)
    m.location, m.rotation_euler = (sx + .1, 3.3, 1.08), (-math.pi / 2, 0, .1)
    for i in range(4):
        st.box("book", (.26, .34, .08), (sx - .15 + .5 * (i % 2), 4.0 + .12 * (i // 2), 1.04 + .085 * (i // 2)), [trim, carpet][i % 2], .01, (0, 0, .1 * i))
    # benches down both sides, stepped, with members
    leather = bpy.data.materials["greenleather"]
    suits = [st.surface("suit%d" % i, a, b, (.75, .92), 3, .35, 34) for i, (a, b) in enumerate((((.016, .018, .024), (.055, .060, .075)), ((.050, .040, .032), (.135, .112, .090)), ((.040, .044, .050), (.115, .122, .135))))]
    M, hair = sun._folk(), [st.surface("hair%d" % i, a, b, (.6, .85), 10, .8) for i, (a, b) in enumerate((((.020, .013, .009), (.07, .045, .03)), ((.17, .16, .15), (.42, .40, .38)), ((.09, .05, .025), (.22, .13, .07))))]
    shirt, tie = st.surface("shirt", (.55, .54, .50), (.78, .77, .73), (.8, .95), 4, .1), st.surface("tie", (.16, .012, .014), (.32, .035, .035), (.6, .8), 6, .1)

    def member(loc, yaw, seed, arms, k=1.08):
        q = random.Random(seed)
        g, h = sun._man((0, 0, 0), 0, suits[seed % 3], suits[seed % 3], M["skin"], M["hat"], 1, arms)
        g.location, g.rotation_euler, g.scale = loc, (0, 0, yaw), (k, k, k)
        for o in list(g.children):
            if o.name.startswith("hat"):
                bpy.data.objects.remove(o)
        c = dr.ball("hair", .134, hair[seed % 3], (0, .012, 1.755), g, 1.0, 20)
        c.scale = (1.0, 1.02, .82)
        st.box("shirtfront", (.13, .02, .30), (0, -.183, 1.30), shirt, .008, (-.10, 0, 0), g)
        st.box("necktie", (.045, .02, .27), (0, -.198, 1.29), tie, .006, (-.10, 0, 0), g)
        if q.random() < .6:
            t = dr.ball("moustache", .032, hair[seed % 3], (0, -.135, 1.668), g, .45, 12)
            t.scale = (1.5, .7, 1)
        dr.swing(g, ctx, .07 if arms[0][0] < 2 else .03, 5.5 + q.random() * 2, seed, 0, 3)   # shaking with laughter
        return g
    for side in (-1, 1):
        for row in range(3):
            x, z = sx + side * (1.55 + row * 1.0), row * .32
            st.box("step", (1.0, 6.2, .32 + z), (x, 3.7, (.32 + z) / 2 - .16), trim, .02)
            st.box("seat", (.52, 5.6, .16), (x + side * .06, 3.7, z + .56), leather, .05)
            st.box("rest", (.14, 5.6, .72), (x + side * .36, 3.7, z + .92), leather, .05, (0, side * .10, 0))
            st.box("cap", (.12, 5.7, .08), (x + side * .42, 3.7, z + 1.32), trim, .02)
            for i in range(6):
                for h in (.78, 1.05):
                    dr.ball("button", .022, leather, (x + side * .285, 1.4 + i * .9, z + h), None, .5, 10)
            for i in range(4 if side < 0 else 5):
                y = 1.85 + i * 1.05 + r.uniform(-.15, .15)
                if side < 0 and row == 0 and i < 2:
                    continue
                a = r.random()
                member((x - side * .12, y, z - .06), -side * math.pi / 2 + r.uniform(-.25, .25), row * 5 + i + (20 if side > 0 else 0), ((.9, 1.6), (.9, 1.6)) if a < .5 else ((.5, 1.0), (2.2, .6)) if a < .75 else ((1.2, 1.9), (.4, .9)))
    sp = member((sx - .62, 2.05, 0), .62, 1, ((.6, .6), (2.0, .55)), 1.18)       # the one on his feet
    dr.swing(sp, ctx, .16, 1.7, 0, 2, base=.62)
    member((sx, sy - .1, .25), 0, 4, ((.8, 1.4), (.8, 1.4)), 1.1)
    for x in (-1.6, 3.9):                                  # brass chandeliers
        st.tube("chain", [(x, 4.4, 7), (x, 4.4, 6), (x, 4.4, 5.3)], .02, gold)
        st.lathe("bowl", [(0, 0), (.10, .03), (.16, .12), (.05, .20), (.03, .45), (0, .45)], gold, 28).location = (x, 4.4, 4.9)
        for i in range(6):
            a = TAU * i / 6
            st.tube("branch", [(x, 4.4, 5.0), (x + .35 * math.cos(a), 4.4 + .35 * math.sin(a), 4.88), (x + .55 * math.cos(a), 4.4 + .55 * math.sin(a), 5.05)], .018, gold)
            dr.ball("bulb", .065, st.glow("bulb", (1, .80, .50), 4), (x + .55 * math.cos(a), 4.4 + .55 * math.sin(a), 5.14), None, 1, 14)
        st.light("POINT", (x, 4.2, 4.7), (0, 0, 0), 95, (1, .74, .44), .4).visible_camera = False
    st.motes(110, ((-3, 4), (-2, 6), (.8, 5)), .008, st.glow("dust", (1, .86, .62), 1.4), F, (.08, 0, -.05), 5)
    st.light("AREA", (-.5, 6.6, 6.3), (1.0, 2.6, .8), 430, (.76, .88, 1), 3).visible_glossy = False
    st.light("AREA", (-3.8, -4.6, 4.8), (.4, .8, 1.0), 330, (1, .84, .64), 2.6).visible_glossy = False
    st.light("AREA", (4.6, -3.0, 4.6), (1.4, 2.0, 1.2), 210, (1, .74, .48), 2).visible_glossy = False
    st.camera((-.4, -7.2, 2.5), (.20, 2, 2.35), ctx.move, ctx.amount, F, 31, (.8, 2.2, 1.6), 5)
    st.grade(bloom=.36, threshold=1.0, exposure=.30)


def emu_victory(ctx):
    """The winners' ceremony that should have been: an emu on the top step with a gold medal, bunting, confetti and a cheering mob of emus."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1)
    _outback()
    E = Emus(ctx)
    white, red = st.surface("podium", (.46, .43, .37), (.70, .66, .58), (.5, .7), 1.6, .3, 14), st.surface("podiumcloth", (.30, .012, .014), (.50, .040, .036), (.6, .8), 3, .3, 26)
    gold, goldglow = st.surface("goldleaf", (.72, .42, .07), (1, .72, .20), (.14, .26), 5, .1, metallic=1), st.glow("goldglow", (1, .66, .16), .8)
    X, Y = 1.45, 1.6
    for n_, (x, h) in enumerate(((X, 1.05), (X - 1.22, .70), (X + 1.22, .48))):
        st.box("step", (1.20, 1.25, h), (x, Y, h / 2), white, .03)
        st.box("top", (1.24, 1.29, .06), (x, Y, h), red, .02)
        wow._text(str((1, 2, 3)[n_]), .46, goldglow, (x, Y - .64, h * .50 if h > .6 else .24), extrude=.015)
    a = E((X, Y, 1.08), .12, 1.06, "watch", 7, True)
    E((X - 1.22, Y + .05, .73), .35, .96, "stand", 8)
    E((X + 1.22, Y + .05, .51), -.30, .96, "stand", 9)
    # ribbon and medal, hanging on the chest
    ribbon = st.surface("medalribbon", (.020, .060, .240), (.050, .140, .430), (.5, .7), 6, .1)
    for s in (-1, 1):
        st.tube("ribbon", [(s * .085, -.30, 1.36), (s * .125, -.46, 1.24), (s * .07, -.56, 1.05), (0, -.575, .955)], .020, ribbon, a)
    st.tube("ribbon", [(-.085, -.30, 1.36), (0, -.24, 1.40), (.085, -.30, 1.36)], .020, ribbon, a)
    md = st.empty("medal", (0, -.60, .86), a)
    c = st.lathe("disc", [(0, -.014), (.100, -.014), (.112, -.006), (.112, .012), (.094, .017), (.090, .010), (0, .010)], gold, 44, md)
    c.rotation_euler = (math.pi / 2, 0, 0)
    pts = [((.070 if i % 2 == 0 else .030) * math.sin(TAU * i / 10), -.016, (.070 if i % 2 == 0 else .030) * math.cos(TAU * i / 10)) for i in range(10)]
    st.mesh_obj("star", pts, [tuple(range(10))], goldglow, False, md)
    dr.swing(md, ctx, .22, 2.4, 0, 1)
    # bunting between poles
    pole = st.surface("flagpole", (.42, .39, .33), (.62, .58, .50), (.5, .7), 3, .3)
    cols = [st.surface("bunt%d" % i, tuple(q * .5 for q in q0), q0, (.7, .85), 4, .1) for i, q0 in enumerate(((.62, .06, .05), (.80, .74, .62), (.05, .16, .42), (.86, .52, .08)))]
    P = [(-3.9, 4.2, 4.6), (-.9, 4.6, 4.9), (4.4, 4.2, 4.7)]
    for x, y, h in P:
        st.tube("pole", [(x, y, 0), (x, y, h / 2), (x, y, h)], .05, pole)
        dr.ball("knob", .09, gold, (x, y, h + .06), None, 1, 16)
    for (xa, ya, ha), (xb, yb, hb) in list(zip(P, P[1:])) + [((-3.9, 4.2, 4.0), (4.4, 4.2, 4.1))]:
        n_ = 15
        line = [Vector((xa, ya, ha - .1)).lerp(Vector((xb, yb, hb - .1)), u) - Vector((0, 0, .75 * 4 * u * (1 - u))) for u in [i / n_ for i in range(n_ + 1)]]
        st.tube("cord", [tuple(p) for p in line], .010, pole)
        for i in range(n_):
            p, q = line[i], line[i + 1]
            o = st.mesh_obj("flag", [(0, 0, 0), tuple((q - p) * .86), tuple((q - p) * .43 + Vector((0, 0, -.40)))], [(0, 1, 2)], cols[i % 4], False)
            o.location = p + (q - p) * .07
            dr.swing(o, ctx, .30, 3.0, i * .7, 0)
    for i in range(17):                                    # the crowd
        x = -4.6 + (i % 9) * 1.12 + r.uniform(-.2, .2)
        y = 5.4 + (i // 9) * 1.5 + r.uniform(-.3, .3)
        E((x, y, 0), r.uniform(-.35, .35), r.uniform(1.0, 1.15), "watch", 40 + i, i % 5 == 2)
    E((-2.75, 1.7, 0), .7, 1.05, "stand", 70)
    for i in range(230):                                   # confetti
        o = st.mesh_obj("confetti", [(-.030, -.016, 0), (.030, -.016, 0), (.030, .016, .006), (-.030, .016, 0)], [(0, 1, 2, 3)], cols[i % 4] if i % 5 else gold, False)
        x, y, z0, v, w, ph = r.uniform(-4.6, 4.8), r.uniform(-2.5, 6), r.uniform(0, 6.5), r.uniform(.55, 1.0), r.uniform(2, 6), r.uniform(0, 6)
        for f in range(0, F + 4, 4):
            t = f / fps
            z = (z0 - v * t) % 6.5
            o.location = (x + .28 * math.sin(t * 1.4 + ph), y + .15 * math.cos(t * 1.1 + ph), z)
            o.rotation_euler = (w * t + ph, w * .7 * t, ph)
            s = min(1, (6.5 - z) / .5, z / .1 + .01)
            o.scale = (s, s, s)
            for q in ("location", "rotation_euler", "scale"):
                o.keyframe_insert(q, frame=f)
    for i, (x, y, k) in enumerate(((-7.5, 17, 1.6), (8.5, 18, 1.6), (.5, 25, 1.6), (-14, 27, 1.8), (15, 28, 1.8))):
        _gum((x, y, 0), k, i + 60)
    _scrub(80, 12, 13, 50)
    st.light("SUN", (-6, -5, 5.6), (0, 3, .5), 3.5, (1, .80, .56), .02)
    st.light("AREA", (4.8, -4.6, 4.8), (1.2, .8, 1.2), 230, (.70, .84, 1), 3).visible_glossy = False
    st.light("AREA", (1.5, 6.5, 5.2), (1.4, 1.6, 1.8), 190, (1, .66, .34), 2).visible_glossy = False
    st.camera((-.4, -7.9, 2.2), (.18, 2, 2.40), ctx.move, ctx.amount, F, 30, (X, Y - .4, 2.0), 6)
    st.grade((.78, .74, .68), 22, 110, .16, .6, 1.0, .10)


ALL = (emu_field, emu_ambush, gun_truck, war_map, parliament, emu_victory)
DAY = ((1, .84, .62), (.66, .82, 1), .9)
DUSK = ((1, .78, .54), (1, .52, .28), 1.0)
ROOM = ((1, .82, .60), (.60, .78, 1), .9)
SETS = {
    "emu_field": dict(hero=(1.4, 1.2, 1.4), at=(-1.10, -2.6, None), scale=.80, yaw=26, look=(1.2, 1.4, 2.0), outfit="none", act="amazed", cam=((-.5, -8.2, 2.0), (.15, 2, 2.30), 30), calm=.35, front=dict(at=(-.85, -3.2, None), yaw=0), light=DAY),
    "emu_ambush": dict(hero=(1.6, 1.0, 1.2), at=(-1.10, -2.3, None), scale=.80, yaw=30, look=(1.2, 1.2, 1.4), outfit="none", act="lean_in", cam=((-.5, -8.0, 2.35), (.15, 2, 2.15), 30), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DUSK),
    "gun_truck": dict(hero=(1.8, 2.6, 1.4), at=(-1.15, -2.6, None), scale=.80, yaw=30, look=(1.4, 2.0, 1.6), outfit="none", act="amazed", cam=((-.5, -8.2, 2.15), (.15, 2, 2.20), 30), calm=.35, front=dict(at=(-.85, -3.2, None), yaw=0), light=DAY),
    "war_map": dict(hero=(1.1, .9, 1.2), at=(-1.10, -1.7, None), scale=.80, yaw=34, look=(1.0, .8, 1.2), outfit="none", act="lean_in", cam=((-.4, -6.9, 2.75), (.20, 1, 1.95), 31), calm=.35, front=dict(at=(-.8, -2.3, None), yaw=0), light=ROOM),
    "parliament": dict(hero=(.6, 2.1, 1.7), at=(-1.10, -1.9, 0), scale=.80, yaw=30, look=(.6, 2.0, 1.9), outfit="none", act="amazed", cam=((-.4, -7.2, 2.5), (.20, 2, 2.35), 31), calm=.35, front=dict(at=(-.8, -2.5, 0), yaw=0), light=ROOM),
    "emu_victory": dict(hero=(1.45, 1.4, 2.2), at=(-1.10, -2.3, None), scale=.80, yaw=30, look=(1.3, 1.5, 2.6), outfit="none", act="amazed", cam=((-.4, -7.9, 2.2), (.18, 2, 2.40), 30), calm=.35, front=dict(at=(-.85, -2.9, None), yaw=0), light=DAY),
}
