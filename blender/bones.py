"""Fossil bones built from code: long bones, claws, the Deinocheirus arms, skull and full skeleton. Proportions follow the
published size (arms 2.4 m, body about 11 m); 1 unit is 1 metre before scaling. Faces -Y like every creature."""
import math

import bpy
from mathutils import Vector

import studio as st
from studio import TAU


def fossil(name="fossil", dark=(.10, .055, .030), light=(.42, .29, .17)):
    m = st.surface(name, dark, light, (.55, .85), 2.6, .8, 26, bump_dist=.02)
    return m


def bone(a, b, r, mat, parent=None, flare=1.75, sag=(0, 0, 0)):
    """One long bone: swollen ends, waisted shaft."""
    a, b, s = Vector(a), Vector(b), Vector(sag)
    pts = [a, a.lerp(b, .12), a.lerp(b, .35) + s, a.lerp(b, .65) + s, a.lerp(b, .88), b]
    o = st.tube("bone", pts, r, mat, parent, lambda t: 1 + (flare - 1) * abs(2 * t - 1) ** 3)
    knob = (r * flare * 1.04)
    for p in (a, b):
        k = st.lathe("knob", [(knob * math.sin(math.pi * i / 10), -knob * .82 * math.cos(math.pi * i / 10)) for i in range(11)], mat, 16, parent)
        k.location = p
    return o


def claw(root, tip, r, mat, parent=None, curl=(0, 0, 0)):
    a, b = Vector(root), Vector(tip)
    return st.tube("claw", [a, a.lerp(b, .3) + Vector(curl), a.lerp(b, .7) + Vector(curl) * .8, b], r, mat, parent, lambda t: 1.15 - 1.0 * t)


def arm(mat, s, parent=None, k=1.0):
    """The famous arm: s = -1 right, 1 left. Hangs from the shoulder at the origin, about 2.4 units shoulder to claw tip."""
    e = st.empty("arm", parent=parent)
    e.scale = (k,) * 3
    st.tube("scapula", [(0, 0, 0), (-s * .10, .22, .30), (-s * .20, .50, .62), (-s * .26, .74, .84)], .085, mat, e, lambda t: 1.25 - .5 * math.sin(math.pi * t) + .35 * t)
    elbow, wrist = Vector((s * .30, .16, -.88)), Vector((s * .20, -.46, -1.14))
    bone((0, 0, 0), elbow, .062, mat, e, 1.85)
    for d, r in ((-.055, .038), (.050, .046)):
        bone(elbow + Vector((s * d, 0, 0)), wrist + Vector((s * d, 0, 0)), r, mat, e, 1.45)
    hand = st.empty("hand", wrist, e)
    for i, dx in enumerate((-.105, 0, .105)):
        x = s * dx
        a, b, c = Vector((x * .7, 0, -.02)), Vector((x, -.18, -.22)), Vector((x * 1.35, -.26, -.47))
        bone(a, b, .032, mat, hand, 1.4)
        bone(b, c, .027, mat, hand, 1.4)
        claw(c, c + Vector((x * .25, .10, -.27)), .040, mat, hand, (0, -.055, 0))
    e["hand"] = hand.name
    return e, hand


def skull(mat, parent=None, k=1.0, jaw=.10):
    """Long low skull with a flared duck bill, deep lower jaw, no teeth. Snout to -Y, about 1 unit long."""
    from creature import _capsules
    e = st.empty("skull", parent=parent)
    e.scale = (k,) * 3

    def fuse(chains, vox):
        v, f = [], []
        for pts, sq in chains:
            cv, cf = _capsules(pts, sq)
            f += [tuple(i + len(v) for i in q) for q in cf]
            v += cv
        o = st.mesh_obj("skullp", v, f, mat, parent=e)
        m = o.modifiers.new("r", "REMESH")
        m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", vox, True
        s = o.modifiers.new("s", "SMOOTH")
        s.factor, s.iterations = .5, 3
        return o
    up = [([((0, .02, .14), .135), ((0, -.16, .15), .125), ((0, -.42, .10), .078), ((0, -.72, .065), .055)], .86), ([((0, -.66, .055), .040), ((0, -.84, .045), .036), ((0, -.94, .035), .024)], 3.0)]
    for s in (-1, 1):
        up += [([((s * .105, .06, .10), .030), ((s * .118, -.10, .045), .026), ((s * .085, -.32, .035), .026), ((s * .06, -.6, .035), .022)], 1), ([((s * .10, -.05, .235), .026), ((s * .115, -.16, .245), .022), ((s * .09, -.28, .215), .022)], 1)]
    top = fuse(up, .012)
    low = [([((0, -.70, -.035), .028), ((0, -.86, -.03), .024)], 3.0)]
    for s in (-1, 1):
        low += [([((s * .10, .07, .02), .034), ((s * .10, -.20, -.085), .055), ((s * .07, -.50, -.085), .048), ((s * .03, -.76, -.04), .026)], .55)]
    lo = fuse(low, .012)
    lo.rotation_euler = (jaw, 0, 0)
    dark = st.surface("socket", (.006, .004, .003), (.018, .012, .008))
    for s in (-1, 1):
        for y, z, r, q in ((-.155, .165, .062, 1.0), (-.36, .115, .036, 1.7), (-.62, .083, .020, 2.4), (.045, .165, .034, .8)):
            o = st.lathe("hole", [(r * math.sin(math.pi * i / 12), -r * math.cos(math.pi * i / 12)) for i in range(13)], dark, 20, e)
            wide = .098 if y > -.3 else .058 if y > -.5 else .043
            o.location, o.scale = (s * wide, y, z), (.42, q, 1)
    return e, top, lo


SPINE = [(0, -2.30, 4.05), (0, -2.15, 3.72), (0, -1.95, 3.35), (0, -1.65, 3.02), (0, -1.25, 2.84), (0, -.75, 2.86), (0, -.2, 2.95), (0, .35, 2.95), (0, .95, 2.80), (0, 1.7, 2.62), (0, 2.6, 2.48), (0, 3.6, 2.42), (0, 4.6, 2.45), (0, 5.6, 2.55)]


def along(t):
    """Smooth point on the backbone, t from 0 (skull) to 1 (tail tip)."""
    x = t * (len(SPINE) - 1)
    i = min(len(SPINE) - 2, int(x))
    p = [Vector(SPINE[max(0, min(len(SPINE) - 1, i + q))]) for q in (-1, 0, 1, 2)]
    u = x - i
    return .5 * ((2 * p[1]) + (p[2] - p[0]) * u + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * u * u + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * u ** 3)


def skeleton(mat, parent=None):
    """Every piece as its own object, so a scene can fly them together. Returns [(object, order 0-1)]."""
    root = st.empty("skeleton", parent=parent)
    parts = []

    def group(order):
        e = st.empty("part", parent=root)
        parts.append((e, order))
        return e
    n = 46
    for i in range(n):
        t = (i + .5) / n
        p, q = along(t), along(min(1, t + .01))
        d = (q - p).normalized()
        back = max(0, 1 - abs(t - .50) / .22)                      # where the tall spines stand
        r = (.055 + .075 * math.exp(-((t - .5) / .20) ** 2)) * (1 if t < .7 else max(.25, 1 - (t - .7) * 2.4))
        e = group(abs(t - .5) * 1.1)
        e.location = p
        e["home"] = tuple(p)
        ln = .085
        st.tube("vert", [d * -ln, Vector((0, 0, 0)), d * ln], r, mat, e, lambda u: 1.18 - .36 * math.sin(math.pi * u))
        h = .10 + 1.02 * st.smooth(back) + (.10 if t > .6 else 0) * (1 - t)
        lean = .10 * (t - .45) * 4
        st.box("spine", (.045, .11 + .06 * back, h), (0, lean * h * .5, r + h * .5), mat, .02, (-lean * .5, 0, 0), e)
        if .26 < t < .56:                                           # ribs
            k = math.sin(math.pi * (t - .26) / .30) ** .5
            for s in (-1, 1):
                st.tube("rib", [(s * .06, 0, .02), (s * .42 * k, .05, -.05), (s * .60 * k, .12, -.55 * k), (s * .50 * k, .10, -1.05 * k), (s * .20 * k, 0, -1.38 * k)], .026, mat, e, lambda u: 1.2 - .6 * u)
        elif t > .62:
            st.tube("chev", [(0, 0, -r), (0, .05, -r - .12), (0, .10, -r - .26 * (1.1 - t))], .02, mat, e)
    sk = group(.75)
    sk.location = Vector(SPINE[0]) + Vector((0, -.02, .02))
    sk["home"] = tuple(sk.location)
    skull(mat, sk, 1.12, .12)
    for s in (-1, 1):
        a = group(.35)
        a.location = (s * .40, -1.25, 2.45)
        a["home"] = tuple(a.location)
        arm(mat, s, a, .86)
        hip = group(.12)
        hip.location = (s * .22, .55, 2.75)
        hip["home"] = tuple(hip.location)
        st.tube("ilium", [(0, -.55, .10), (0, -.2, .24), (0, .25, .22), (0, .60, .05)], .10, mat, hip, lambda u: .7 + .7 * math.sin(math.pi * u))
        st.tube("pubis", [(0, -.05, -.1), (-s * .08, -.18, -.5), (-s * .14, -.35, -.95)], .06, mat, hip)
        st.tube("ischium", [(0, .15, -.1), (-s * .08, .40, -.45), (-s * .14, .62, -.80)], .05, mat, hip)
        lg = group(.50)
        lg.location = (s * .34, .52, 2.62)
        lg["home"] = tuple(lg.location)
        knee, ankle, toe = Vector((s * .10, -.52, -1.10)), Vector((s * .08, .18, -2.08)), Vector((s * .08, -.10, -2.48))
        bone((0, 0, 0), knee, .098, mat, lg, 1.6)
        bone(knee, ankle, .075, mat, lg, 1.6)
        bone(knee + Vector((s * .10, .03, -.05)), ankle + Vector((s * .06, 0, 0)), .028, mat, lg, 1.3)
        for dx in (-.10, 0, .10):
            bone(ankle + Vector((dx * .6, 0, -.03)), toe + Vector((dx, 0, 0)), .045, mat, lg, 1.35)
            bone(toe + Vector((dx, 0, 0)), toe + Vector((dx * 2.1, -.42, -.07)), .040, mat, lg, 1.3)
    return root, parts
