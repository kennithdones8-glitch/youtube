"""A cast of toy people for comedy stories: big round heads, large eyes, soft clothes, and mouths that follow the voice.

Every character is a recipe in CAST. They face -y, stand on z = 0 and are about 2.3 units tall. All shapes are made here.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import studio as st
from studio import TAU

HIP, HEAD = .98, .75  # leg length, and how large a grown-up's head is
P = 2.12  # how square the heads are: 2 = ball
SKIN = {"deep": (.185, .074, .036), "brown": (.37, .165, .078), "tan": (.50, .25, .125), "light": (.78, .46, .30), "pink": (.86, .52, .38)}
EYES = {"brown": (.20, .075, .022), "green": (.09, .24, .07), "blue": (.08, .22, .42), "hazel": (.30, .17, .04), "grey": (.20, .27, .32)}
HAIR = {"black": (.012, .009, .009), "dark": (.045, .020, .010), "brown": (.13, .050, .018), "ginger": (.52, .13, .022), "blond": (.75, .45, .12), "grey": (.40, .39, .40)}

CAST = {
    "jay": dict(skin="brown", hair="black", style="twists", top=("hoodie", (.90, .43, .02)), legs=(.035, .055, .12), shoes=(.88, .86, .80), glasses=True, size=1.0),
    "moose": dict(skin="light", hair="brown", style="mop", top=("hoodie", (.045, .30, .27)), legs=(.035, .05, .10), shoes=(.88, .86, .80), size=1.02),
    "nia": dict(eyes="hazel", skin="deep", hair="dark", style="buns", top=("jacket", (.30, .12, .55)), legs=(.02, .02, .03), shoes=(.95, .75, .10), lashes=True, size=.96),
    "pip": dict(eyes="hazel", skin="brown", hair="black", style="puffs", top=("overalls", (.85, .10, .16)), legs=(.05, .17, .48), shoes=(.95, .80, .20), lashes=True, gap=True, size=.72, big=.92),
    "mom": dict(skin="brown", hair="dark", style="bob", top=("cardigan", (.05, .36, .22)), legs=(.33, .20, .11), shoes=(.75, .15, .12), lashes=True, size=1.02),
    "boss": dict(eyes="grey", skin="pink", hair="grey", style="bald", top=("shirt", (.55, .72, .90)), legs=(.10, .085, .07), shoes=(.05, .03, .02), stache=True, tie=(.70, .05, .05), size=1.04, wide=1.15),
    "teacher": dict(eyes="hazel", skin="tan", hair="dark", style="bob", top=("cardigan", (.50, .10, .22)), legs=(.05, .06, .10), shoes=(.05, .03, .02), glasses=True, lashes=True, size=1.0),
    "guy": dict(eyes="green", skin="tan", hair="brown", style="mop", top=("shirt", (.16, .36, .62)), legs=(.10, .10, .11), shoes=(.85, .85, .82), size=1.0),
    "lady": dict(eyes="green", skin="light", hair="blond", style="long", top=("shirt", (.86, .32, .36)), legs=(.06, .09, .20), shoes=(.9, .9, .88), lashes=True, size=.97),
    "kid": dict(skin="light", hair="brown", style="mop", top=("shirt", (.25, .58, .20)), legs=(.12, .16, .28), shoes=(.85, .25, .12), freckles=True, size=.72, big=.92),
    "officer": dict(skin="deep", hair="black", style="buzz", top=("shirt", (.045, .085, .22)), legs=(.03, .045, .10), shoes=(.02, .02, .02), badge=True, hat="police", size=1.05, wide=1.1),
    "coach": dict(eyes="blue", skin="pink", hair="grey", style="buzz", top=("shirt", (.62, .06, .05)), legs=(.40, .30, .18), shoes=(.86, .86, .84), stache=True, hat="cap", hatcol=(.62, .06, .05), whistle=True, size=1.04, wide=1.24),
    "ollie": dict(eyes="green", skin="light", hair="brown", style="fringe", top=("cardigan", (.05, .10, .24)), legs=(.36, .29, .20), shoes=(.20, .09, .04), freckles=True, size=1.0),
    "tony": dict(skin="tan", hair="black", style="fringe", top=("track", (.70, .06, .05)), legs=(.03, .03, .04), shoes=(.90, .90, .88), stache=True, chain=True, size=1.0, wide=1.14),
    "nana": dict(eyes="hazel", skin="brown", hair="grey", style="buns", top=("cardigan", (.46, .16, .42)), legs=(.12, .10, .16), shoes=(.80, .72, .66), glasses=True, lashes=True, size=.90),
}
MOODS = {  # brow height, brow tilt (+ = angry), upper lid, lower lid, mouth curve, pupil size
    "neutral": (0, 0, .16, 0, .15, 1), "happy": (.35, -.08, .10, .22, .9, 1.04), "angry": (-.55, .42, .26, .10, -.7, .88), "smug": (.1, .16, .42, .12, .65, .95),
    "sad": (.25, -.40, .30, 0, -.75, 1.08), "shocked": (1.0, -.10, -.04, 0, -.15, .74), "deadpan": (-.12, 0, .46, .06, -.08, .95), "nervous": (.55, -.32, .02, .05, -.35, .82),
    "evil": (-.35, .50, .30, .18, 1.0, .90), "disgust": (-.25, .24, .36, .24, -.85, .92), "proud": (.45, .02, .34, .10, .8, 1),
    "dazed": (.40, -.16, .60, .20, .45, 1.22),
}


def plastic(name, c, rough=.48, coat=.10, sheen=0.0, sub=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m, n, b = st.material(name)
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = coat, .35
    b.inputs["Sheen Weight"].default_value, b.inputs["Sheen Roughness"].default_value = sheen, .4
    if sub:
        b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Radius"].default_value, b.inputs["Subsurface Scale"].default_value = sub, (1, .35, .2), .05
    return m


def cloth(name, c):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = plastic(name, c, .72, 0, .12)
    n = st.Nodes(m.node_tree)
    b = m.node_tree.nodes["Principled BSDF"]
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    fold = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 5.5, "Detail": 1.5, "Distortion": .8}).outputs[0]
    soft = n.add("ShaderNodeBump", {"Height": fold, "Strength": .30, "Distance": .03}).outputs[0]
    n.link(soft, b.inputs["Normal"])
    return m


def skin(who, c, freckles=False):
    """Skin with depth: light goes in, and cheeks, nose and ears are redder, painted in the material and not stuck on."""
    name = "skin_" + who
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = plastic(name, c, .58, .03, 0, .18)
    n, b = st.Nodes(m.node_tree), m.node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Scale"].default_value = .09
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    fine = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 5, "Detail": 4}).outputs[0]
    warm = tuple(min(1, x * k) for x, k in zip(c, (1.12, .80, .74)))
    n.link(n.add("ShaderNodeMixRGB", {"Fac": n.add("ShaderNodeMapRange", {0: fine, 1: .35, 2: .75, 3: 0, 4: .12}).outputs[0], "Color1": (*c, 1), "Color2": (*warm, 1)}).outputs[0], b.inputs["Base Color"])
    pores = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 70, "Detail": 2}).outputs[0]
    n.link(n.add("ShaderNodeBump", {"Height": pores, "Strength": .02, "Distance": .01}).outputs[0], b.inputs["Normal"])
    return m


def face_skin(who, c):
    """The same skin for the head, with a soft blush over the cheeks and the tip of the nose."""
    name = "face_" + who
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = skin(who, c).copy()
    m.name = name
    n, b = st.Nodes(m.node_tree), m.node_tree.nodes["Principled BSDF"]
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    base, red = b.inputs["Base Color"].links[0].from_socket, tuple(min(1, x * k) for x, k in zip(c, (1.25, .50, .46)))
    for spot, size, k in (((-.29, -.34, -.12), .15, .20), ((.29, -.34, -.12), .15, .20), ((0, -.44, -.07), .10, .10)):
        d = n.add("ShaderNodeVectorMath", {0: co, 1: spot}, operation="DISTANCE").outputs["Value"]
        base = n.add("ShaderNodeMixRGB", {"Fac": n.add("ShaderNodeMapRange", {0: d, 1: size, 2: .02, 3: 0, 4: k}, interpolation_type="SMOOTHSTEP").outputs[0], "Color1": base, "Color2": (*red, 1)}).outputs[0]
    n.link(base, b.inputs["Base Color"])
    return m


def iris(name, c):
    """An eyeball with a painted iris: rays, a dark edge, light that gathers at the bottom. The object's own "iris" number makes it wide or small."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = plastic(name, c, .30, .15)
    n, b = st.Nodes(m.node_tree), m.node_tree.nodes["Principled BSDF"]
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    s = n.add("ShaderNodeSeparateXYZ", {0: co})
    x, z = s.outputs[0], s.outputs[2]
    math_ = lambda op, a, b_=0.0: n.add("ShaderNodeMath", {0: a, 1: b_}, operation=op).outputs[0]  # noqa: E731
    wide = n.add("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="iris").outputs["Fac"]
    rad = math_("DIVIDE", math_("SQRT", math_("ADD", math_("MULTIPLY", x, x), math_("MULTIPLY", z, z))), wide)
    ray = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeCombineXYZ", {0: math_("MULTIPLY", math_("ARCTAN2", z, x), 5.0), 1: math_("MULTIPLY", rad, 9.0)}).outputs[0], "Scale": 2.2, "Detail": 2}).outputs[0]
    lit = math_("ADD", math_("MULTIPLY", ray, .9), math_("MULTIPLY", z, -6.5))
    col = n.add("ShaderNodeMixRGB", {"Fac": n.add("ShaderNodeMapRange", {0: lit, 1: .15, 2: .85}).outputs[0], "Color1": (*(v * .16 for v in c), 1), "Color2": (*(min(1, v * .85 + .01) for v in c), 1)}).outputs[0]
    col = n.add("ShaderNodeMixRGB", {"Fac": n.add("ShaderNodeMapRange", {0: rad, 1: .081, 2: .085}).outputs[0], "Color1": col, "Color2": (.012, .008, .008, 1)}).outputs[0]
    col = n.add("ShaderNodeMixRGB", {"Fac": n.add("ShaderNodeMapRange", {0: rad, 1: .080, 2: .077}).outputs[0], "Color1": col, "Color2": (.003, .003, .004, 1)}).outputs[0]
    white = n.add("ShaderNodeMapRange", {0: rad, 1: .085, 2: .088}).outputs[0]
    white = math_("MAXIMUM", white, math_("GREATER_THAN", s.outputs[1], 0.0))
    n.link(n.add("ShaderNodeMixRGB", {"Fac": white, "Color1": col, "Color2": (.90, .88, .85, 1)}).outputs[0], b.inputs["Base Color"])
    return m


def strand(name, c, rough=.38):
    """What hair and fluff are made of."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = plastic(name, c, rough, 0, .25)  # an ordinary surface: it keeps its colour in every light, and is quick
    n, b = st.Nodes(m.node_tree), m.node_tree.nodes["Principled BSDF"]
    h = n.add("ShaderNodeHairInfo")
    tone = n.add("ShaderNodeMapRange", {0: h.outputs["Random"], 3: .62, 4: 1.35}).outputs[0]
    tip = n.add("ShaderNodeMapRange", {0: h.outputs["Intercept"], 3: .55, 4: 1.25}).outputs[0]
    k = n.add("ShaderNodeMath", {0: tone, 1: tip}, operation="MULTIPLY").outputs[0]
    n.link(n.add("ShaderNodeVectorMath", {0: tuple(c), "Scale": k}, operation="SCALE").outputs[0], b.inputs["Base Color"])
    b.inputs["Specular IOR Level"].default_value = .7
    return m


def clay(name, c):
    """Hair as a sculptor makes it: smooth, one colour, a soft shine."""
    return plastic(name, c, .50, .06)


def lock(pts, nrm, w, thick, mat, parent, grooves=4, shape=None, deep=.16, name="lock_"):
    """One swept lock of modelled hair along a path: a wide, flat form with grooves in it, full at the root and closing at the tip."""
    n, K = 22, 26 + 6 * grooves
    P_, N = [Vector(p) for p in pts], [Vector(q) for q in nrm]

    def at(L, s):  # a smooth curve through the points
        x = s * (len(L) - 1)
        i = min(int(x), len(L) - 2)
        u, q = x - i, [L[max(0, min(len(L) - 1, i + d))] for d in (-1, 0, 1, 2)]
        return .5 * (2 * q[1] + (q[2] - q[0]) * u + (2 * q[0] - 5 * q[1] + 4 * q[2] - q[3]) * u * u + (3 * q[1] - q[0] - 3 * q[2] + q[3]) * u ** 3)
    shape = shape or (lambda s: min(1, .62 + 1.3 * s) * max(0, 1 - max(0, (s - .45) / .56) ** 2.2) ** .62)
    v = []
    for j in range(n):
        s = j / (n - 1)
        c, a = at(P_, s), at(N, s).normalized()
        d = (at(P_, min(1, s + .02)) - at(P_, max(0, s - .02))).normalized()
        b, k = d.cross(a).normalized(), max(.02, shape(s))
        for i in range(K):
            q = TAU * i / K
            x, up = math.cos(q), math.sin(q)
            h = thick * k ** .7 * (abs(up) ** .8) * (1 - deep * (1 - math.cos(math.pi * (grooves + 1) * (x + 1))) * min(1, 3 * s + .3)) if up > 0 else .55 * thick * k * up
            v.append(c + b * (w * k * x) + a * h)
    f = [(j * K + i, j * K + (i + 1) % K, (j + 1) * K + (i + 1) % K, (j + 1) * K + i) for j in range(n - 1) for i in range(K)] + [tuple(range(K)), tuple(range((n - 1) * K, n * K))]
    return st.mesh_obj(name, v, f, mat, parent=parent)


def ball(name, r, mat, loc=(0, 0, 0), parent=None, seg=32, p=2.0):
    """An ellipsoid; r is one radius or three. p > 2 squares it off."""
    r = (r, r, r) if isinstance(r, (int, float)) else r
    v, f, h = [], [], seg // 2
    e = 2 / p
    pw = lambda x: math.copysign(abs(x) ** e, x)
    for j in range(1, h):
        a = math.pi * j / h
        for i in range(seg):
            b = TAU * i / seg
            v.append((r[0] * pw(math.sin(a)) * pw(math.cos(b)), r[1] * pw(math.sin(a)) * pw(math.sin(b)), r[2] * pw(math.cos(a))))
    v += [(0, 0, r[2]), (0, 0, -r[2])]
    for j in range(h - 2):
        for i in range(seg):
            a, b = j * seg + i, j * seg + (i + 1) % seg
            f.append((a, a + seg, b + seg, b))
    m = (h - 2) * seg
    f += [(len(v) - 2, i, (i + 1) % seg) for i in range(seg)] + [(len(v) - 1, m + (i + 1) % seg, m + i) for i in range(seg)]
    o = st.mesh_obj(name, v, f, mat, parent=parent)
    o.location = loc
    return o


def capsule(name, r0, r1, length, mat, parent=None, seg=24):
    """From the origin along -z, with round ends."""
    prof = [(r0 * math.sin(a), r0 * math.cos(a)) for a in (math.pi / 2 * i / 6 for i in range(1, 7))] + [(r1 * math.cos(a), -length - r1 * math.sin(a)) for a in (math.pi / 2 * i / 6 for i in range(6))]
    prof = [(1e-4, r0)] + prof + [(1e-4, -length - r1)]
    return st.lathe(name, prof, mat, seg, parent)


class Limb:
    """Two capsules and a joint, bent by hand every frame."""
    def __init__(self, name, r, l1, l2, m1, m2, parent):
        self.l1, self.l2 = l1, l2
        self.a, self.b = capsule(name, r * 1.12, r, l1, m1, parent), capsule(name, r, r * .94, l2, m2, parent)

    def pose(self, top, end, bend, f):
        """top and end in the parent's space; bend says which way the joint points. Returns the end that was reached and the lower direction."""
        top, end, bend = Vector(top), Vector(end), Vector(bend)
        d = end - top
        k = max(1, min(1.7, d.length / (.94 * (self.l1 + self.l2))))  # toy arms stretch a little to reach a big head
        l1, l2 = self.l1 * k, self.l2 * k
        n = min(d.length, (l1 + l2) * .999)
        d = d.normalized()
        end = top + d * n
        x = (l1 ** 2 - l2 ** 2 + n * n) / (2 * n)
        h = math.sqrt(max(0, l1 ** 2 - x * x))
        side = (bend - d * bend.dot(d)).normalized()
        mid = top + d * x + side * h
        for o, p, q in ((self.a, top, mid), (self.b, mid, end)):
            o.rotation_mode, o.location, o.rotation_quaternion = "QUATERNION", p, (q - p).to_track_quat("-Z", "Y")
            o.keyframe_insert("location", frame=f)
            o.scale = (1, 1, k)
            o.keyframe_insert("rotation_quaternion", frame=f)
            o.keyframe_insert("scale", frame=f)
        return end, (end - mid).normalized()


def _key(o, path, v, f):
    setattr(o, path, v)
    o.keyframe_insert(path, frame=f)


class Person:
    def __init__(self, who, extra=None):
        c = self.c = {**CAST[who], **(extra or {})}
        self.who, self.w, self.big = who, c.get("wide", 1), c.get("big", HEAD)
        self.root = st.empty("person_" + who)
        self.root.scale = (c["size"],) * 3
        self.skin = skin(c["skin"], SKIN[c["skin"]])
        self.hairm = plastic("hair_" + c["hair"], HAIR[c["hair"]], .55, .12)
        kind, col = c["top"]
        if self.c.get("gown"):
            self.c["legs"] = self.c["gown"]
        self.top, self.legm, self.shoe = cloth(f"top_{who}", col), cloth(f"legs_{who}", c["legs"]), plastic(f"shoe_{who}", c["shoes"], .42)
        self.body(kind, col)
        self.face()
        self.hair(c["style"])
        self.extras()
        self.groom()

    def on_head(self, p, k=1.0):
        """The point of the skull (made k times larger) in the direction of p."""
        a, b, c = self.R
        p = Vector(p)
        return p * (k * (abs(p.x / a) ** P + abs(p.y / b) ** P + abs(p.z / c) ** P) ** (-1 / P))

    def groom(self):
        """Sculpted hair: broad grooved locks that sweep from a parting to the hairline."""
        c, h, rnd = self.c, self.head, random.Random("hair" + self.who)
        m = clay("clay_" + c["hair"], HAIR[c["hair"]])
        for o in h.children_recursive:
            if o.type in ("MESH", "CURVE") and o.data.materials and o.data.materials[0] == self.hairm:
                o.data.materials[0] = m
        style, hat = c["style"], c.get("hat")

        def sweep(start, end, w, thick, vol, side=0.0, flip=0.0, low=1.0, **k):
            a, b, pts, nrm = Vector(start), Vector(end), [], []
            for i in range(9):
                s = i / 8
                p = a.lerp(b, s) + Vector((0, 0, .10 * math.sin(math.pi * s)))
                p += Vector((-p.y, p.x, 0)) * side * math.sin(math.pi * s * .9)
                q = self.on_head(p, low + (vol - low) * math.sin(math.pi * min(1, .22 + .86 * s)) ** .8 + flip * max(0, s - .7) ** 2 * 11)
                pts.append(q)
                nrm.append(Vector((p.x, p.y, p.z)).normalized())
            if hat:  # only what comes out from under the hat
                keep = [i for i, q in enumerate(pts) if q.z < .30]
                if len(keep) < 4:
                    return
                pts, nrm = pts[keep[0]:], nrm[keep[0]:]
            lock(pts, nrm, w * rnd.uniform(.92, 1.08), thick, m, h, **k)

        ring = lambda deg, z: (.46 * math.sin(math.radians(deg)), .43 * math.cos(math.radians(deg)), z)  # noqa: E731  0 = back of the head, 180 = nose
        if style in ("mop", "fringe"):  # a side parting; the big side goes up and over
            px = -.17
            for deg, z, w, vol in ((8, -.20, .15, 1.13), (45, -.20, .15, 1.15), (80, -.12, .14, 1.17), (108, -.03, .13, 1.19), (128, .10, .125, 1.23), (142, .20, .12, 1.27)):
                sweep((px, .22 * math.cos(math.radians(deg)) - .04, .42), ring(deg, z), w, .085, vol, .10, .045, 1.05, grooves=1, deep=.07)
            for deg, z, w, vol in ((-30, -.20, .14, 1.12), (-66, -.18, .13, 1.12), (-98, -.07, .12, 1.13), (-124, .07, .105, 1.14), (-144, .20, .08, 1.13)):
                sweep((px, .22 * math.cos(math.radians(deg)) - .04, .42), ring(deg, z), w, .07, vol, -.05, .03, 1.05, grooves=1, deep=.07)
            for deg, z, w in ((62, .20, .12), (100, .27, .115), (134, .31, .10)):  # a second layer on top
                sweep((px + .04, .16 * math.cos(math.radians(deg)), .44), ring(deg, z), w, .075, 1.27, .16, .06, 1.14, grooves=1, deep=.07)
        elif style in ("bob", "long"):  # a middle parting, long smooth sides that turn in at the jaw
            z0 = -.36 if style == "bob" else -.62
            for q in (-1, 1):
                for deg, z, w, vol in ((14, z0, .15, 1.14), (45, z0, .15, 1.17), (76, z0 + .01, .14, 1.20), (104, z0 + .03, .125, 1.16), (124, z0 + .12, .10, 1.11)):
                    a, b, pts, nrm = Vector((q * .01, .24 * math.cos(math.radians(deg)) - .06, .44)), Vector(ring(q * deg, .02)), [], []
                    for i in range(6):
                        s = i / 5
                        p = a.lerp(b, s) + Vector((0, 0, .06 * math.sin(math.pi * s)))
                        pts.append(self.on_head(p, 1.05 + (vol - 1.05) * math.sin(math.pi / 2 * min(1, s * 1.3)))) 
                        nrm.append(p.normalized())
                    out, end = Vector((b.x, b.y, 0)).normalized(), pts[-1]
                    for s in (.4, .75, 1):
                        pts.append(Vector((end.x, end.y, end.z + (z - end.z) * s)) + out * (.035 * math.sin(math.pi * s) - .07 * s ** 3))
                        nrm.append(out + Vector((0, 0, -.7 * s ** 3)))
                    if hat:
                        keep = next(i for i, p in enumerate(pts) if p.z < .30)
                        pts, nrm = pts[keep:], nrm[keep:]
                    lock(pts, nrm, w * rnd.uniform(.94, 1.06), .075, m, h, 1, lambda s: min(1, .5 + 1.6 * s) * max(0, 1 - max(0, (s - .72) / .285) ** 2.6) ** .5)
        elif style in ("puffs", "buns"):  # combed back tight into the puffs, row by row
            to = (.36, .06, .36) if style == "puffs" else (.22, .06, .46)
            for q in (-1, 1):
                for deg, z in ((8, -.20), (38, -.20), (68, -.14), (98, .0), (122, .13), (143, .225), (162, .265), (177, .275)):
                    a, b = Vector((q * to[0], to[1], to[2])), Vector(ring(q * deg, z))
                    lock([self.on_head(a.lerp(b, i / 6) + Vector((0, 0, .05 * math.sin(math.pi * i / 6))), 1.035) for i in range(7)], [a.lerp(b, i / 6).normalized() for i in range(7)], .078, .034, m, h, 2, lambda s: .45 + .55 * min(1, 1.6 * s) if s < .9 else 1 - 5 * (s - .9))
        if c.get("shaved"):  # a haircut by a friend: one bald road over the middle of the head
            path = [Vector((-.06, .43 * math.cos(a), .46 * math.sin(a) + .02)) for a in (math.radians(25 + 137 * i / 14) for i in range(15))]
            lock([self.on_head(p, 1.048) for p in path], [p.normalized() for p in path], .115, .030, self.skin, h, 1, lambda s: 1, deep=0, name="road_")
        if c.get("stache"):
            for q in (-1, 1):
                pts = [(q * x, self.fy(q * x, z) - d, z) for x, z, d in ((.004, -.142, .016), (.05, -.136, .024), (.10, -.150, .020), (.150, -.178, .012), (.178, -.168, .006))]
                lock(pts, [(q * .2, -1, .15)] * 5, .036, .036, m, h, 3, name="stache_")

    # ------------------------------------------------ body
    def body(self, kind, col):
        w = self.w
        self.hip = st.empty("hip", (0, 0, HIP), self.root)
        self.chest = st.empty("chest", (0, 0, .06), self.hip)
        light, dark = tuple(min(1, x * 1.5 + .05) for x in col), tuple(x * .55 for x in col)
        trim, white = plastic(f"trim_{self.who}", dark, .7), plastic("trim_white", (.88, .87, .83), .6)
        o = ball("torso", (.262 * w, .185, .315), self.top, (0, 0, .235), self.chest, 48, 4.6)
        for x in o.data.vertices:  # a little narrower at the shoulders
            x.co.x *= 1 - .10 * max(0, x.co.z / .315)
        big = self.buff = self.c.get("swole") or 0  # 1 = after a very good winter: shoulders like a wardrobe, the same thin legs
        if big:
            for x in o.data.vertices:
                k = st.smooth((x.co.z + .26) / .42)
                x.co.x *= 1 + .58 * big * k
                x.co.y *= 1 + .30 * big * k
            for q in (-1, 1):
                ball("pec", (.176, .040, .095), self.top, (q * .178, -.212, .385), self.chest, 40, 3)  # flat and square, like armour
                ball("trap", (.17, .11, .085), self.skin, (q * .17, .02, .545), self.chest, 28)
        cream = plastic("cream", (.90, .80, .62), .75, 0)
        band = cloth(f"band_{self.who}", tuple(x * .62 for x in col))
        if kind != "overalls":
            ball("hem", (.270 * w, .193, .046), band, (0, 0, -.045), self.chest, 40, 5)
        ball("seat", (.235 * w, .165, .13), self.legm, (0, 0, -.03), self.hip, 32, 3.4)
        front = lambda z: -.186
        if kind in ("hoodie", "track"):
            for i in range(2 if kind == "hoodie" else 1):  # the hood lying on the shoulders, or a collar
                st.tube("hood", [((.150 + .025 * i) * math.cos(a), .02 + (.125 + .025 * i) * math.sin(a), .555 - .035 * i + .035 * math.sin(a)) for a in (TAU * k / 16 - .001 for k in range(18))], .046 - .006 * i, self.top if i == 0 else band, self.chest)
        if kind == "hoodie":
            for q in (-1, 1):
                st.tube("cord", [(q * .055, front(.4) + .02, .50), (q * .058, front(.4) - .012, .43), (q * .060, front(.3) - .012, .30)], .012, white, self.chest)
            ball("pocket", (.140 * w, .020, .065), band, (0, front(0) - .002, .09), self.chest, 28, 5)
        if kind in ("track", "jacket"):
            st.tube("zip", [(0, front(.4) + .02, .52), (0, front(.4) - .006, .46), (0, front(.3) - .006, .20)], .011, white, self.chest)
            ball("pull", (.017, .012, .026), white, (0, front(.3) - .014, .455), self.chest, 14, 4)
        if kind in ("jacket", "cardigan"):
            st.tube("neckline", [(.128 * math.cos(a), .01 + .118 * math.sin(a), .552 + .012 * math.sin(a)) for a in (TAU * k / 16 for k in range(18))], .034, cream if kind == "cardigan" else band, self.chest)
        if kind == "cardigan":
            for z in (.42, .30, .18):
                ball("button", .019, cream, (0, front(z) - .010, z), self.chest, 12)
        if kind in ("jacket", "cardigan"):
            o.data.materials.append(cream)
            for f in o.data.polygons:
                f.material_index = int(kind == "cardigan" and -.13 < f.center.z < -.07)
        if kind == "overalls":
            den = self.legm
            ball("bib", (.175, .030, .17), den, (0, front(.2) - .002, .13), self.chest, p=5)
            for q in (-1, 1):
                st.tube("strap", [(q * .13, front(.3) - .010, .27), (q * .14, front(.4) - .004, .42), (q * .14, -.10, .555), (q * .13, .06, .56), (q * .12, .19, .40)], .024, den, self.chest)
                ball("clip", .028, plastic("goldclip", (.95, .60, .08), .3), (q * .13, front(.3) - .034, .28), self.chest, 12)
        if kind == "shirt":
            for q in (-1, 1):
                o = ball("collar", (.075, .026, .040), self.top, (q * .066, -.125, .555), self.chest, 16)
                o.rotation_euler = (.5, q * .55, 0)
        if self.c.get("tie"):
            t = plastic("tie_" + self.who, self.c["tie"], .5)
            ball("knot", (.040, .03, .035), t, (0, front(.4) + .010, .505), self.chest, 16)
            ball("tie", (.052, .018, .20), t, (0, front(.3) - .006, .29), self.chest, 20, 2.4)
        if self.c.get("badge"):
            ball("badge", (.042, .018, .048), plastic("goldclip", (.95, .60, .08), .3), (.13 * w, front(.3) - .004, .38), self.chest, 12)
        if self.c.get("whistle") or self.c.get("chain"):
            gold = plastic("goldclip", (.95, .60, .08), .3)
            m = gold if self.c.get("chain") else plastic("lanyard", (.03, .03, .04), .6)
            st.tube("chain", [(q * .110, front(.4) + y, z) for q, y, z in ((-1, .06, .53), (-.8, -.012, .44), (-.35, -.016, .36), (0, -.018, .335), (.35, -.016, .36), (.8, -.012, .44), (1, .06, .53))], .013, m, self.chest)
            if self.c.get("whistle"):
                ball("whistle", (.040, .026, .030), plastic("steelbit", (.75, .76, .78), .25, .4), (0, front(.3) - .034, .30), self.chest, 18, 3)
        if self.c.get("gown"):  # a long dress, down to the shoes
            g, n = cloth("gown_" + self.who, self.c["gown"]), HIP - .07
            st.lathe("gown", [(.235 * w, .06), (.262 * w, -.02), (.30 * w, -.22), (.37 * w, -n * .7), (.43 * w, -n), (.40 * w, -n)], g, 48, self.hip).scale.y = .80
            for k in range(20):  # the seam at the bottom
                a = TAU * k / 20
                ball("lace", (.055, .045, .035), g, (.425 * w * math.cos(a), .80 * .425 * w * math.sin(a), -n + .01), self.hip, 14)
        if self.c.get("apron"):
            a = plastic("apron", self.c["apron"], .75)
            ball("apron", (.215 * w, .030, .30), a, (0, front(.1) - .002, .09), self.chest, p=3.5)
            tag = st.box("tag", (.13, .02, .06), (.12, front(.2) - .022, .27), white, .008, parent=self.chest)
            tag.rotation_euler.x = -.1
        bare = self.skin if kind in ("shirt", "overalls") and not self.c.get("tie") else self.top
        self.arm = {q: Limb("arm", .074 * (1 + (w - 1) * .4) * (1 + .45 * big), .32, .30, self.skin if big else self.top, bare, self.chest) for q in (-1, 1)}
        if big:
            for q in (-1, 1):
                ball("shoulder", (.150, .145, .150), self.skin, (0, 0, -.015), self.arm[q].a, 28)
                ball("biceps", (.138, .142, .150), self.skin, (0, 0, -.175), self.arm[q].a, 28)
                ball("forearm", (.112, .112, .135), self.skin, (0, 0, -.10), self.arm[q].b, 28)
        self.leg = {q: Limb("leg", .090 * (1 + (w - 1) * .4), .42, .42, self.legm, self.legm, self.root) for q in (-1, 1)}
        self.hand, self.foot = {}, {}
        for q in (-1, 1):
            h = self.hand[q] = st.empty("hand", (q * .42, 0, 0), self.chest)
            h.scale = (1 + .30 * big,) * 3
            ball("palm", (.078, .070, .082), self.skin, (0, 0, -.045), h, 28)
            ball("thumb", (.028, .028, .042), self.skin, (-q * .062, -.036, -.045), h, 16).rotation_euler = (0, -q * .6, 0)
            o = self.aim = getattr(self, "aim", {})
            o[q] = capsule("aim", .028, .025, .12, self.skin, h, 14)
            o[q].location = (0, -.010, -.115)
            if self.arm[q].b.data.materials[0] == self.top:
                ball("cuff", (.080, .080, .036), band, (0, 0, .030), h, 24, 3.5)
            elif not big:  # short sleeves: a stripe at the elbow
                ball("sleeve", (.086, .086, .11), self.top, (0, 0, -.25), self.arm[q].a, 24, 3.6)
                ball("stripe", (.0875, .0875, .010), cream, (0, 0, -.315), self.arm[q].a, 24, 3.6)
            s = self.foot[q] = st.empty("foot", (q * .14, 0, 0), self.root)
            ball("shoe", (.098, .155, .072), self.shoe, (0, -.055, .085), s, 32, 4)
            ball("ankle", (.090, .095, .075), self.shoe, (0, 0, .135), s, 28, 3.4)
            for k in range(2):
                st.tube("lace", [(-.045, -.118 - .035 * k, .152 - .004 * k), (0, -.120 - .035 * k, .160 - .004 * k), (.045, -.118 - .035 * k, .152 - .004 * k)], .007, cream, s)
            ball("sole", (.106, .166, .026), band if sum(self.c["shoes"]) > 2 else white, (0, -.055, .024), s, 32, 5)

    # ------------------------------------------------ face
    def fy(self, x, z):
        a, b, c = self.R
        z = z + .02
        return -b * max(.02, 1 - abs(x / a) ** P - abs(z / c) ** P) ** (1 / P)

    def face(self):
        self.R = (.450, .425, .475)
        self.head = st.empty("head", (0, -.005, .60 + .40 * self.big), self.chest)
        self.head.scale = (self.big,) * 3
        ball("neck", (.105, .105, .13), self.skin, (0, 0, .60), self.chest, 20)
        ball("skull", self.R, face_skin(self.c["skin"], SKIN[self.c["skin"]]), (0, 0, -.02), self.head, 72, P)
        for q in (-1, 1):
            e = ball("ear", (.060, .078, .100), self.skin, (q * .455, .03, -.05), self.head, 20)
            e.rotation_euler = (0, q * .15, 0)
        self.puffs = []
        if self.c.get("stuffed"):  # a whole lunch behind each cheek
            for q in (-1, 1):
                o = ball("puff", (.215, .215, .185), self.skin, (q * .280, self.fy(.24, -.20) + .150, -.205), self.head, 40, 2.2)
                self.puffs.append((q, o, o.scale.copy()))
        nose = plastic("nose_" + self.c["skin"], tuple(min(1, x * k) for x, k in zip(SKIN[self.c["skin"]], (1.06, .90, .86))), .55, .05, 0, .18)
        ball("nose", (.052, .055, .050), nose, (0, self.fy(0, -.080) - .024, -.080), self.head, 20)
        lidline = plastic("lidline", (.085, .018, .014), .6, 0)
        ball_, glint = iris("iris_" + self.c.get("eyes", "brown"), EYES[self.c.get("eyes", "brown")]), st.glow("glint", (1, 1, 1), 2.2) if not bpy.data.materials.get("glint") else bpy.data.materials["glint"]
        lidm = self.skin
        self.eye, self.lid, self.low, self.brow = {}, {}, {}, {}
        for q in (-1, 1):
            x, z, r = q * .184, .040, .138
            hold = st.empty("eyehold", (x, self.fy(x, z) + .050, z), self.head)
            hold.rotation_euler.z = q * .16
            hold.scale = (1, .92, 1.04)
            e = self.eye[q] = st.empty("gaze", parent=hold)
            d = ball("eyeball", r, ball_, (0, 0, 0), e, 48)
            d["iris"] = 1.0
            ball("glint", (.021, .006, .025), glint, (.032, -r + .008, .038), e, 14).visible_shadow = False
            self.pup = getattr(self, "pup", {})
            self.pup[q] = d
            for name, up in (("lid", 1), ("low", -1)):  # half shells that turn over the eye
                n = 28
                R = r * 1.045
                v = [(R * math.sin(math.pi / 2 * j / 9) * math.cos(TAU * i / n), R * math.sin(math.pi / 2 * j / 9) * math.sin(TAU * i / n), up * R * math.cos(math.pi / 2 * j / 9)) for j in range(1, 10) for i in range(n)] + [(0, 0, up * R)]
                f = [(len(v) - 1, i, (i + 1) % n) for i in range(n)] + [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(8) for i in range(n)]
                o = st.mesh_obj(name, v, f, lidm, parent=hold)
                m = o.modifiers.new("t", "SOLIDIFY")
                m.thickness, m.offset = .016, 1
                getattr(self, name)[q] = o
                if up > 0 and self.c.get("lashes"):  # the dark line where the lid ends
                    st.tube("lidline", [(R * 1.02 * math.cos(a), R * 1.02 * math.sin(a), .001) for a in (math.radians(-172 + 164 * k / 14) for k in range(15))], .0062, lidline, o)
                if up > 0 and self.c.get("lashes"):
                    lash = lidline
                    st.tube("lash", [(R * 1.03 * math.cos(a), R * 1.03 * math.sin(a), .002) for a in (math.radians(-160 + 140 * k / 10) for k in range(11))], .0095, lash, o)
                    for k in range(1):
                        a = math.radians(-22 - 20 * k) if q > 0 else math.radians(-158 + 20 * k)
                        st.tube("lash", [(R * math.cos(a), R * math.sin(a), 0), (R * 1.22 * math.cos(a), R * 1.22 * math.sin(a), .03)], .0075, lash, o)
            b = self.brow[q] = st.empty("brow", (x, self.fy(x, .235) - .012, .235), self.head)
            fat = .017 if self.c.get("lashes") else .026
            bx = [q * u for u in (-.082, -.04, 0, .04, .082)]
            lock([(u, self.fy(x + u, .235) - self.fy(x, .235), z) for u, z in zip(bx, (-.004, .003, .006, .003, -.004))], [(0, -1, .2)] * 5, fat, .026, clay("brow_" + self.c["hair"], tuple(v * .8 for v in HAIR[self.c["hair"]])), b, 1, lambda s: max(.02, 1 - abs(2 * s - 1) ** 5) ** .4, .0, "browhair")
        self.mouth()
        for q in (-1, 1):
            x = q * .275
            if self.c.get("freckles"):
                for i, (a, b) in enumerate(((.03, .02), (-.03, .025), (0, -.015))):
                    fx = x - q * .05 + a
                    ball("freckle", (.009, .006, .009), plastic("freckle", tuple(k * .55 for k in SKIN[self.c["skin"]]), .6, 0), (fx, self.fy(fx, b - .115) + .0045, b - .115), self.head, 8)

    def mouth(self):
        N, Z = 48, -.225
        inner, tongue, teeth, lip = plastic("mouthin", (.10, .008, .010), .6, 0), plastic("tongue", (.75, .14, .14), .45), plastic("teeth", (.93, .91, .86), .25, .4), plastic("lip_" + self.c["skin"], tuple(x * .12 + y for x, y in zip(SKIN[self.c["skin"]], (.035, .004, .008))), .6, 0)
        # width, how far the top goes up, how far the bottom goes down, curve
        S = {"Basis": (.074, .002, .002, 0), "A": (.098, .028, .100, 0), "E": (.128, .026, .048, .008), "O": (.056, .046, .062, 0), "Smile": (.120, .004, .012, .044), "Frown": (.092, .003, .003, -.036)}

        def ring(k, grow=0.0, push=.004):
            w, up, dn, cu = S[k]
            out = []
            for i in range(N):
                a = TAU * (i + .5) / N
                c, s = math.cos(a), math.sin(a)
                x = (w + grow) * c
                z = Z + ((up if s > 0 else dn) + grow) * math.copysign(abs(s) ** .8, s) + cu * (c * c - .35)
                out.append((x, self.fy(x, z) - push, z))
            return out

        half = N // 2
        fc = [(i, i + 1, N - 2 - i, N - 1 - i) for i in range(half - 1)]

        def lips(k):
            return ring(k, -.001, .005) + ring(k, .004, .010) + ring(k, .009, .001)

        def bar(k):  # upper teeth: a strip that hangs from the top of the mouth
            w, up, dn, cu = S[k]
            h = min(.030, (up + dn) * .42)
            pts = []
            for row in (0, 1):
                for i in range(13):
                    x = .80 * w * (i / 6 - 1)
                    c = i / 6 - 1
                    z = Z + (up * (1 - (c * .80) ** 2) ** .5 - .002 if row == 0 else up * (1 - (c * .80) ** 2) ** .5 - h * (1 - .35 * c * c)) + cu * (.64 * c * c - .35)
                    pts.append((x, self.fy(x, z) - .0062, z))
            return pts

        def tong(k):
            w, up, dn, cu = S[k]
            pts = [(.60 * w * math.cos(TAU * i / 20), Z - dn * .56 + dn * .34 * math.sin(TAU * i / 20) - cu * .3) for i in range(20)]
            p = [(x, self.fy(x, z) - .0068, z) for x, z in pts]
            return p + [tuple(sum(q[i] for q in p) / 20 for i in range(3))]
        parts = [("cavity", lambda k: ring(k), fc, inner), ("lips", lips, [(r * N + i, r * N + (i + 1) % N, (r + 1) * N + (i + 1) % N, (r + 1) * N + i) for r in range(2) for i in range(N)], lip),
                 ("teeth", bar, [(i, i + 1, 14 + i, 13 + i) for i in range(12) if not (self.c.get("gap") and i in (5, 6))], teeth), ("tongue", tong, [(i, (i + 1) % 20, 20) for i in range(20)], tongue)]
        self.keys = []
        for name, fn, faces, mat in parts:
            o = st.mesh_obj(name, fn("Basis"), faces, mat, parent=self.head)
            o.shape_key_add(name="Basis")
            for k in list(S)[1:]:
                for d, co in zip(o.shape_key_add(name=k).data, fn(k)):
                    d.co = co
            self.keys.append(o.data.shape_keys.key_blocks)

    # ------------------------------------------------ hair, hats, glasses
    def hair(self, style):
        h, m, rnd = self.head, self.hairm, random.Random(self.who)
        a, b, c = self.R
        on = lambda th, ph, k=1.0: Vector((a * k * math.sin(ph) * math.sin(th), b * k * math.sin(ph) * math.cos(th), c * k * math.cos(ph) - .02))  # th 0 = back

        def cap(k=1.06, line=.17, back=-.24, side=.02):
            """A shell over the skull whose edge runs from the hairline down behind the ears."""
            n, rows, v, f = 56, 14, [], []
            for i in range(n):
                th = TAU * i / n
                front = (1 - math.cos(th)) / 2
                edge = back * (1 - front) + line * front + side * math.sin(th) ** 2
                ph1 = math.acos(max(-.9, min(.95, edge / (c * k))))
                for j in range(rows):
                    ph = ph1 * (j + 1) / rows
                    s = (abs(math.sin(ph) * math.sin(th)) ** P + abs(math.sin(ph) * math.cos(th)) ** P + abs(math.cos(ph)) ** P) ** (-1 / P)
                    r = k if j < rows - 1 else .985
                    v.append(on(th, ph, r * s))
            v.append(Vector((0, 0, c * k - .02)))
            f = [(i * rows + j, i * rows + j + 1, ((i + 1) % n) * rows + j + 1, ((i + 1) % n) * rows + j) for i in range(n) for j in range(rows - 1)] + [(len(v) - 1, i * rows, ((i + 1) % n) * rows) for i in range(n)]
            return st.mesh_obj("haircap", v, f, m, parent=h)
        if self.c.get("hat") in ("santa", "beanie", "police", "cap"):
            style = {"twists": "buzz", "mop": "buzz" if self.c["hat"] in ("cap", "police") else "fringe", "puffs": "puffs", "buns": "buzz"}.get(style, style)
        if style == "buzz":
            cap(1.025, .24, -.22)
        elif style == "bald":
            for q in (-1, 1):
                for k in range(5):
                    p = on(q * (.35 + .28 * k), 1.45 + .05 * k, 1.05)
                    ball("tuft", (.095, .095, .10), m, p, h, 16)
        elif style == "twists":
            cap(1.03, .30, -.20)
            for i in range(30):
                ph, th = math.acos(1 - .74 * (i + .5) / 30), i * 2.39996
                if ph > .80 and math.cos(th) < -.35:
                    continue
                p = on(th, ph, 1.07)
                if self.c.get("shaved") and abs(p.x + .06) < .17:
                    continue
                d = Vector((p.x * .7, p.y * .7 + .04, p.z + .12)).normalized()
                o = capsule("twist", .100, .092, .050, m, h, 22)
                o.rotation_mode, o.location, o.rotation_quaternion = "QUATERNION", p + d * .075, (-d + Vector((rnd.uniform(-.25, .25), rnd.uniform(-.25, .25), 0))).to_track_quat("-Z", "Y")
        elif style in ("mop", "fringe"):
            cap(1.045, .375, -.20, -.04)
        elif style in ("puffs", "buns"):
            cap(1.045, .285, -.22)
            up, r = ((.35, .06, .33), .185) if style == "puffs" else ((.25, .06, .46), .145)
            band = plastic("scrunch_" + self.who, (.98, .62, .08) if style == "puffs" else (.95, .28, .45), .5)
            for q in (-1, 1):
                p = Vector((q * up[0], up[1], up[2]))
                if style == "puffs":
                    for i in range(26):
                        z = 1 - 2 * (i + .5) / 26
                        t, s = i * 2.4, math.sqrt(1 - z * z)
                        ball("puff", r * .42, m, p * 1.22 + Vector((s * math.cos(t), s * math.sin(t), z)) * r * .72, h, 14)
                else:
                    ball("bun", r, m, p * 1.05, h, 28)
                    for k in range(3):
                        st.tube("wrap", [p * 1.05 + Matrix.Rotation(k * .9, 3, "Z") @ Vector((r * .97 * math.cos(t), r * .55 * math.sin(t), r * .82 * math.sin(t))) for t in (TAU * i / 12 for i in range(14))], .020, m, h)
                o = st.lathe("scrunch", [(.075, -.03), (.115, 0), (.075, .03)], band, 20, h)
                o.location, o.rotation_mode, o.rotation_quaternion = p * .90, "QUATERNION", p.to_track_quat("Z", "Y")
        elif style in ("bob", "long"):
            cap(1.045, .375, -.30, -.12)
            if style == "long":
                ball("back", (.40, .20, .50), m, (0, .20, -.25), h, 28)

    def extras(self):
        c, h = self.c, self.head
        if c.get("glasses"):
            m = plastic("frames_" + self.who, (.012, .010, .012), .28, .5)
            for q in (-1, 1):
                x, z = q * .184, .040
                st.tube("rim", [(x + .158 * math.cos(t), self.fy(x, z) - .088 + .20 * (q * .158 * math.cos(t)), z + .158 * math.sin(t)) for t in (TAU * i / 24 for i in range(26))], .0135, m, h)
                st.tube("temple", [(q * .342, self.fy(.184, z) - .055, z + .03), (q * .44, -.12, z + .03), (q * .47, .05, z)], .012, m, h)
            st.tube("bridge", [(-.02, self.fy(0, .06) - .055, .075), (0, self.fy(0, .06) - .065, .085), (.02, self.fy(0, .06) - .055, .075)], .013, m, h)
        if c.get("band") and not c.get("hat"):
            m = cloth("band_" + self.who, c["band"])
            pts = []
            for i in range(41):
                t = TAU * i / 40
                z = .235 + .02 * math.cos(t)
                s = (1 - abs(z / self.R[2]) ** P) ** (1 / P) * 1.105
                k = (abs(math.sin(t)) ** P + abs(math.cos(t)) ** P) ** (-1 / P) * s
                pts += [(self.R[0] * k * math.sin(t), self.R[1] * k * math.cos(t), z + dz) for dz in (-.042, .042)]
            o = st.mesh_obj("band", pts, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(40)], m, parent=h)
            d = o.modifiers.new("t", "SOLIDIFY")
            d.thickness, d.offset = .03, 0
        hat = c.get("hat")
        if hat in ("santa", "beanie"):
            red, wh = cloth("hat_" + hat, (.72, .020, .025) if hat == "santa" else c.get("hatcol", (.90, .30, .05))), cloth("fluff", (.93, .92, .90))
            brim = [(.455 * math.cos(t), .435 * math.sin(t) + .015, .245 - .035 * math.sin(t)) for t in (TAU * i / 28 for i in range(30))]
            st.tube("brim", brim, .072, wh if hat == "santa" else red, h)
            if hat == "santa":
                v, f, n, pts = [], [], 32, [(0, .01, .22, .46), (0, .02, .36, .43), (.01, .04, .50, .35), (.05, .06, .62, .26), (.14, .08, .69, .18), (.26, .10, .66, .12), (.36, .11, .55, .075), (.40, .11, .44, .05)]
                for i, (x, y, z, r) in enumerate(pts):
                    q = Vector(pts[min(i + 1, 7)][:3]) - Vector(pts[max(i - 1, 0)][:3])
                    R = q.to_track_quat("Z", "Y").to_matrix()
                    v += [Vector((x, y, z)) + R @ Vector((r * math.cos(TAU * k / n), r * math.sin(TAU * k / n), 0)) for k in range(n)]
                f = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(7) for k in range(n)]
                o = st.mesh_obj("santahat", v, f, red, parent=h)
                o.modifiers.new("s", "SUBSURF").render_levels = 1
                ball("pom", .095, wh, (.42, .11, .38), h, 24)
            else:
                ball("dome", (.46, .43, .32), red, (0, .015, .24), h, 40, 2.2)
                ball("pom", .10, wh, (0, .02, .60), h, 24)
        if hat in ("police", "cap"):
            m = cloth("hat_" + self.who, c.get("hatcol", (.030, .050, .14)))
            ball("dome", (.46, .43, .24 if hat == "police" else .29), m, (0, .015, .25), h, 40, 2.4)
            if hat == "police":
                o = st.lathe("crown", [(1e-4, .13), (.44, .15), (.55, .08), (.47, 0), (.455, -.05)], m, 40, h)
                o.location, o.rotation_euler = (0, .01, .38), (-.08, 0, 0)
                ball("shield", (.05, .02, .055), plastic("goldclip", (.95, .60, .08), .3), (0, -.46, .40), h, 12)
            o = ball("peak", (.30, .22, .025), plastic("peak", (.02, .02, .03), .25, .5) if hat == "police" else m, (0, -.42, .265), h, 32, 2.4)
            o.rotation_euler = (.22, 0, 0)

    # ------------------------------------------------ acting
    def perform(self, frames, fps, at, yaw, seat=None, mood="neutral", act="idle", look=None, talk=None, prop=None, seed=1, start=0.0, tears=False, path=None, pose=None, front=0.0, lips=None, shout=False):
        """shout: the mouth goes as wide as it can.
        at: (x, y); yaw 0 faces the camera, + turns to screen right. seat: height of what they sit on. look: a point, or None for the lens.
        talk: mouth opening for every frame, 0 to 1. path, pose: where they are and what their body does at a moment, for a game that is really played.
        lips: one letter for every frame, the shape of what is said then: A, E, O wide or round, M closed, . nothing.
        front: the direction of the lens, when it is not in front of the room."""
        rnd = random.Random(f"{seed}{self.who}")
        ph, dur = rnd.uniform(0, 6), frames / fps
        blink, t = [], rnd.uniform(.4, 1.6)
        while t < dur:
            blink.append(t)
            t += rnd.uniform(1.7, 3.6)
        if act in ("stare", "blink"):
            blink = []
        drops = []
        if tears:
            wet = plastic("tear", (.45, .75, .95), .05, .8)
            wet.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (.35, .65, .95, 1)
            wet.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .25
            drops = [(q, k, ball("tear", (.021, .014, .030), wet, (0, 0, 0), self.head, 16)) for q in (-1, 1) for k in range(2)]
        s = self.c["size"]
        self.root.location = (*at, 0)
        self.root.rotation_euler.z = yaw
        cam, scn = bpy.context.scene.camera, bpy.context.scene
        m = MOODS[mood]
        says, lips = lips, dict.fromkeys(("A", "E", "O", "Smile", "Frown"), 0.0)
        emph = 0.0
        gx, gz = 0.0, 0.0
        for f in range(frames):
            t = f / fps
            loud = talk[min(f, len(talk) - 1)] if talk else 0
            emph += (loud - emph) * .22
            b1, b2 = math.sin(t * 2.2 + ph), math.sin(t * 1.25 + ph * 2)
            Q = pose(t) if pose else ACTS[act](t, dur, b1, b2, emph)
            high = 0
            if path:
                *at, high, yaw = path(t)
            walk = Q.get("walk", 0)
            lift = abs(math.sin(walk)) * .05 if walk else 0
            jump = Q.get("jump", 0) + high
            root = Vector((*at, jump)) + Matrix.Rotation(yaw, 3, "Z") @ Vector(Q.get("move", (0, 0, 0)))
            flip, tilt, spin, off = Q.get("flip", 0), Q.get("tilt", 0), Q.get("spin", 0), Q.get("off", 0)
            if off:  # past the edge of the picture on their own side
                way = -1 if at[0] < 0 else 1
                root.x += way * 1.9 * off
                spin += (-yaw + way * (1.1 if act == "leave" else -1.1)) * min(1, off * 5)
            if lay := Q.get("lay", 0):  # steps forward and lands across the picture, towards its middle
                way = -1 if at[0] < 0 else 1
                root += Vector((0, -.75 * lay, 0))
                spin += (-yaw + way * .55) * lay
            if flip:  # around the belly, not around the feet
                c_ = Vector((0, 0, 1.12 * s))
                root += Matrix.Rotation(yaw, 3, "Z") @ (c_ - Matrix.Rotation(flip, 3, "X") @ c_)
            _key(self.root, "location", root, f)
            _key(self.root, "rotation_euler", Euler((flip + tilt, 0, yaw + spin)), f)
            hz = (seat / s + .10) if seat is not None else HIP - Q.get("squat", 0) + lift
            _key(self.hip, "location", Vector((.02 * b2 * (seat is None) + Q.get("sway", 0), 0, hz + .006 * b1)), f)
            cr = Vector(Q.get("chest", (0, 0, 0)))
            _key(self.chest, "rotation_euler", Euler((cr.x + .03 * emph, cr.y + .02 * b2, cr.z)), f)
            _key(self.chest, "scale", Vector((1, 1 + .012 * b1, 1 + .008 * b1)), f)
            # head and eyes: the eyes go first, the head follows part of the way
            scn.frame_set(f)
            goal = look(f) if callable(look) else look
            goal = Vector(goal) if goal is not None else cam.matrix_world.translation
            d = (Matrix.Rotation(-yaw, 3, "Z") @ (goal - root - Vector((0, 0, (hz + .06 + .60 + .4 * self.big) * s)))).normalized()
            ty, tz = math.atan2(d.x, -d.y), math.asin(max(-1, min(1, d.z)))
            ty = max(-1.05 + front - yaw, min(1.05 + front - yaw, ty))  # never a full side view: the face is the joke
            gx, gz = (gx + (ty - gx) * .20, gz + (tz - gz) * .20) if f else (ty, tz)
            hd = Vector(Q.get("head", (0, 0, 0)))
            nod = .10 * emph * math.sin(t * 9 + ph) + .05 * emph
            hy = max(-.95, min(.95, gx * .72))
            _key(self.head, "rotation_euler", Euler((-gz * .55 + hd.x + nod - cr.x * .7, hd.y + .05 * b2 + .06 * emph * math.sin(t * 5 + ph), hy + hd.z - cr.z)), f)
            dart = (.05 * math.sin(math.floor(t * 1.3 + ph) * 12.9), .03 * math.sin(math.floor(t * 1.3 + ph) * 7.7))
            ex, ez = max(-.55, min(.55, (gx - hy) * 1.35 + dart[0])) + Q.get("eyes", (0, 0))[0], max(-.4, min(.4, gz * .5 + dart[1])) + Q.get("eyes", (0, 0))[1]
            shut = max((math.exp(-((t - b) / .060) ** 2) for b in blink), default=0)
            shut = max(shut, Q.get("shut", 0))
            for q, k, o in drops:
                u = (t * .75 + k * .5 + (q > 0) * .22) % 1
                x, z = q * (.20 + .05 * u), -.10 - .27 * u ** 1.4
                _key(o, "location", Vector((x, self.fy(x, z) - .006, z)), f)
                _key(o, "scale", Vector((1, 1, 1)) * max(.01, min(1, u * 7, (1 - u) * 9)), f)
            lid = min(m[2], .02) if Q.get("wide") else m[2]
            up = lid + (1.02 - lid) * shut
            for q in (-1, 1):
                _key(self.eye[q], "rotation_euler", Euler((-ez, 0, ex - q * .16)), f)
                k = m[5] * (1 + .05 * emph)
                self.pup[q]["iris"] = k
                self.pup[q].keyframe_insert('["iris"]', frame=f)
                # the shells turn about x: 0 = hidden behind, 1 = closed
                _key(self.lid[q], "rotation_euler", Euler((math.radians(-50 + 72 * up), 0 if shut > .5 else -q * m[1] * .55 * min(1, up * 3), 0)), f)
                _key(self.low[q], "rotation_euler", Euler((math.radians(50 - 64 * max(m[3], .25 * shut)), 0, 0)), f)
                bh, bt = m[0] + .35 * emph + Q.get("brow", 0), m[1]
                _key(self.brow[q], "location", Vector((q * (.178 - .012 * max(0, bt)), self.fy(.178, .235 + .05 * bh) - .012, .238 + .050 * bh)), f)
                _key(self.brow[q], "rotation_euler", Euler((0, -q * bt * .95, 0)), f)
            # the mouth: opening follows the voice, its shape wanders between vowels
            v = .5 + .5 * math.sin(t * 11 + ph) if loud > .05 else 0
            w = {"A": loud * (1 - .55 * v), "E": loud * .55 * v, "O": loud * .55 * max(0, math.sin(t * 6.3 + ph)), "Smile": max(0, m[4]) * (1 - .6 * loud), "Frown": max(0, -m[4]) * (1 - .6 * loud)}
            if says and loud > .05:
                c = says[min(f, len(says) - 1)]
                o = .35 + .65 * loud  # a vowel opens the mouth even when it is said softly
                w.update({"A": o * .15, "E": o * .15, "O": 0} if c == "." else {"A": 0, "E": 0, "O": 0} if c == "M" else {k: (o if k == c else 0) * (.85 if k == "A" else .95) for k in "AEO"})
            if shout and loud > .05:
                w.update(A=max(w["A"] * 1.75, 1.0 * loud), E=w["E"] * .8, O=w["O"] * 1.1, Smile=0, Frown=0)
            if mood == "shocked" and loud < .1:
                w["O"] = .75
            if mood in ("happy", "evil", "proud") and loud < .1 and act in ("laugh", "cheer"):
                w["A"], w["E"] = .5 + .3 * abs(math.sin(t * 9)), .3
            w.update(Q.get("mouth", {}))
            for k, x in w.items():
                lips[k] += (x - lips[k]) * (.62 if k in "AEO" else .3)
                if f == 0:
                    lips[k] = x
                for kb in self.keys:
                    if shout:
                        kb[k].slider_max = 2
                    kb[k].value = lips[k]
                    kb[k].keyframe_insert("value", frame=f)
            for q, o, size in self.puffs:  # chewing, first on one side and then on the other
                how = self.c["stuffed"]  # chew: all the time; once: caught, and then one slow bite; still: not at all
                k = .07 * math.sin(t * 13 + q * .9) if how in (1, "chew") else .11 * math.sin(math.pi * min(1, max(0, (t - 1.35) / .38))) if how == "once" else 0
                _key(o, "scale", Vector((size.x * (1 + k), size.y * (1 + k), size.z * (1 - k))), f)
            self.limbs(Q, f, seat, b1, emph, walk, jump, cr, hz, act)

    def limbs(self, Q, f, seat, b1, emph, walk, jump, cr, hz, act=""):
        w = self.w
        for q, side in ((-1, "R"), (1, "L")):  # R is their right hand: screen left
            top = Vector((q * (.285 * w + .150 * self.buff), 0, .455))
            x, y, z, *more = Q.get("hand" + side, REST)
            if seat is not None and ("hand" + side not in Q or act == "idle"):
                x, y, z = (.17, -.40, .24) if seat > .58 else (.17, -.36, .02)  # on the desk, or in the lap
            if z > .60:  # what reaches for the head follows its size
                x, y, z = x * .88, y * .80, .60 + (z - .60) * (self.big / .93)
            z += .012 * b1
            end, d = self.arm[q].pose(top, (q * x * (w + .42 * self.buff if x > .2 else 1), y - (.10 * self.buff if x <= .2 else 0), z), (q * .8, .7, -.5) if not more else (q * more[0], more[1], more[2]), f)
            h = self.hand[q]
            h.rotation_mode = "QUATERNION"
            _key(h, "location", end, f)
            _key(h, "rotation_quaternion", (d + Vector(Q.get("palm" + side, (0, 0, 0)))).to_track_quat("-Z", "Y"), f)
            _key(self.aim[q], "scale", Vector((1, 1, 1)) * (max(.01, Q.get("finger", 0)) if q < 0 else .01), f)
            hip = Vector((q * .128 * w + self.hip.location.x * .5, 0, hz - .06))
            if seat is not None:
                kick = .05 * math.sin(f * .12 + q) if self.c["size"] < .8 else 0
                ft = Vector((q * .16 * w, -.44 + kick, max(.12, hz - .10 - .58 * 0 - .56) if hz > .75 else .10))
                bend = (0, -1, .6)
            else:
                st_ = math.sin(walk + (0 if q > 0 else math.pi)) if walk else 0
                li = max(0, math.cos(walk + (0 if q > 0 else math.pi))) * .13 if walk else 0
                ft = Vector((q * (.138 * w + Q.get("stance", 0)), -st_ * .26, .115 + li + (.02 if jump else 0)))
                bend = (q * .25, -1, .1)
                if kn := Q.get("kneel", 0):  # shins on the floor, feet behind
                    ft += Vector((0, .46 * kn, -.02 * kn))
                    bend = (q * .15, -1, .1 - .9 * kn)
            e, d = self.leg[q].pose(hip, ft, bend, f)
            _key(self.foot[q], "location", Vector((e.x, e.y, e.z - .115)), f)
            _key(self.foot[q], "rotation_euler", Euler((-.35 if jump > .02 else 0, 0, q * .16)), f)


# ---------------------------------------------------------------- how they move
def ease(t, a, b):
    return st.smooth((t - a) / max(.01, b - a))


def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


REST = (.335, -.035, -.17)


def _idle(t, d, b1, b2, e):
    k = min(1, e * 1.6)
    return {"handR": mix(REST, (.42, -.34, .20 + .10 * b1), k * .9), "handL": mix(REST, (.40, -.26, .10 + .06 * b2), k * .5)}


def _explain(t, d, b1, b2, e):  # both hands up, palms open, beating time with the words
    k = ease(t, 0, .30)
    return {"handR": mix(REST, (.46, -.36, .26 + .10 * math.sin(t * 5)), k), "handL": mix(REST, (.46, -.36, .26 + .10 * math.sin(t * 5 + 1.1)), k), "palmR": (0, -.8, .3), "palmL": (0, -.8, .3), "chest": (.04, 0, .05 * b2)}


def _point(t, d, b1, b2, e):
    k = ease(t, .05, .28)
    return {"handR": mix(REST, (.34, -.62, .44 + .03 * math.sin(t * 10) * e), k), "chest": (.08 * k, 0, .10 * k), "finger": k}


def _shrug(t, d, b1, b2, e):
    k = ease(t, .1, .35) * (1 - .4 * ease(t, d - .4, d))
    return {"handR": mix(REST, (.52, -.26, .26), k), "handL": mix(REST, (.52, -.26, .26), k), "palmR": (0, -.6, .9), "palmL": (0, -.6, .9), "head": (0, .16 * k, 0), "brow": .4 * k, "squat": -.02 * k}


def _facepalm(t, d, b1, b2, e):
    k = ease(t, .1, .42)
    return {"handR": mix(REST, (.09, -.60, 1.06), k) + (1, -.8, -.5), "palmR": (-.5 * k, .3 * k, .2 * k), "head": (.22 * k, .04 * b2, 0), "shut": k, "chest": (.06 * k, 0, 0)}


def _headgrab(t, d, b1, b2, e):
    k = ease(t, .05, .30)
    s = .02 * math.sin(t * 16)
    return {"handR": mix(REST, (.52, -.20, 1.16), k) + (1, 0, .3), "handL": mix(REST, (.52, -.20, 1.16), k) + (1, 0, .3), "head": (-.06, s, s * 2), "sway": s * .5}


def _crossed(t, d, b1, b2, e):
    return {"handR": (-.10, -.33, .20, 1, -.4, -.8), "handL": (-.12, -.36, .27, 1, -.4, -.8), "head": (.03, .06, 0)}


def _hips(t, d, b1, b2, e):
    return {"handR": (.31, -.05, .02, 1, .25, 0), "handL": (.31, -.05, .02, 1, .25, 0), "chest": (-.05, 0, .04 * b2), "stance": .03}


def _cheer(t, d, b1, b2, e):
    j = abs(math.sin(t * 7)) * .16
    return {"handR": (.60, -.12, 1.10 + .06 * math.sin(t * 14)), "handL": (.60, -.12, 1.10 + .06 * math.sin(t * 14 + 1)), "jump": j, "head": (-.12, 0, 0)}


def _laugh(t, d, b1, b2, e):
    s = math.sin(t * 15)
    return {"handR": (.10, -.30, .10), "handL": (.36, -.10, -.02), "chest": (.10 + .05 * s, 0, 0), "head": (-.18 + .06 * s, .05, 0), "shut": .75}


def _wave(t, d, b1, b2, e):
    k = ease(t, .05, .3)
    return {"handR": mix(REST, (.52 + .07 * math.sin(t * 11), -.18, .92), k), "head": (0, .08, 0)}


def _walk(t, d, b1, b2, e):
    w = t * 8.5
    s = math.sin(w)
    return {"walk": w, "move": (0, -(t - d / 2) * .75, 0), "handR": (.38, -.06 - .26 * s, .0), "handL": (.38, -.06 + .26 * s, .0), "chest": (.04, 0, .08 * s)}


def _run(t, d, b1, b2, e):
    w = t * 15
    s = math.sin(w)
    return {"walk": w, "move": (0, -(t - d / 2) * 1.7, 0), "handR": (.34, -.16 - .30 * s, .22), "handL": (.34, -.16 + .30 * s, .22), "chest": (.20, 0, .10 * s), "jump": .05 * abs(s)}


def _hold(t, d, b1, b2, e):  # something in both hands, in front of the chest
    return {"handR": (.13, -.42, .20 + .02 * b1, 1, .1, -.6), "handL": (.13, -.42, .20 + .02 * b1, 1, .1, -.6), "head": (.04, 0, 0)}


def _sip(t, d, b1, b2, e):  # brings the straw up to the mouth and drinks
    k = ease(t, .55, .85)
    return {"handR": (.13, -.42, .25 + .02 * k, 1, .1, -.6), "handL": (.13, -.42, .25 + .02 * k, 1, .1, -.6), "head": (.04 + .05 * k, 0, 0), "mouth": {"A": 0, "E": 0, "O": .14 * k, "Smile": 0, "Frown": 0}}


def _phone(t, d, b1, b2, e):
    return {"handR": (.08, -.40, .34 + .01 * b1, 1, .1, -.7), "head": (.10, 0, 0)}


def _lean(t, d, b1, b2, e):  # in close, telling a secret
    k = ease(t, .05, .5)
    return {"chest": (.22 * k, 0, .10 * k), "handL": mix(REST, (.16, -.40, .72), k), "head": (-.10 * k, .06, 0)}


def _stomp(t, d, b1, b2, e):
    s = abs(math.sin(t * 9))
    return {"handR": (.38, -.10, -.16 + .06 * s), "handL": (.38, -.10, -.16 + .06 * s), "squat": .05 * s, "chest": (.12, 0, .05 * math.sin(t * 9)), "head": (-.10, 0, .06 * math.sin(t * 9))}


def _cower(t, d, b1, b2, e):
    s = .012 * math.sin(t * 34)
    return {"handR": (.13, -.34, .52, 1, 0, -.8), "handL": (.13, -.34, .52, 1, 0, -.8), "squat": .06, "sway": s, "chest": (.08, 0, 0), "head": (.05, s * 2, 0)}


def _think(t, d, b1, b2, e):
    k = ease(t, .05, .35)
    return {"handR": mix(REST, (.08, -.42, .60), k) + (1, .1, -.8), "handL": (.12, -.30, .16, 1, 0, -.6), "head": (-.05, .10, 0), "eyes": (.22, .22)}


def _zip(t, d, b1, b2, e):  # closes his mouth like a jacket, and throws away the key
    k, u, v = ease(t, .1, .45), ease(t, .55, 1.15), ease(t, 1.35, 1.65)
    hand = mix((-.13 + .27 * u, -.44, .70), (.52, -.34, .55), v)
    return {"handR": mix(REST, hand, k) + (1, .1, -.8), "head": (-.03, .06 - .12 * u, 0)}


def _knees(t, d, b1, b2, e):  # the legs give up first, then he asks the ceiling why
    k, u = ease(t, .15, .60), ease(t, .60, 1.05)
    return {"kneel": k, "squat": .40 * k, "handR": mix(REST, (.60, -.30, .86), u), "handL": mix(REST, (.60, -.30, .86), u), "palmR": (0, -.5, .9), "palmL": (0, -.5, .9), "chest": (-.10 * u, 0, 0), "head": (-.26 * u, .02 * math.sin(t * 14), 0)}


def _stare(t, d, b1, b2, e):  # locked on, leaning in, not one blink
    k = ease(t, 0, .7)
    return {"chest": (.10 * k, 0, 0), "head": (.05 * k, .008 * math.sin(t * 21), 0), "wide": 1, "handR": (.33, -.05, -.16), "handL": (.33, -.05, -.16)}


def _blink(t, d, b1, b2, e):  # holds it, holds it, and then one slow blink
    k = math.exp(-((t - d * .72) / .15) ** 6)  # shut for a moment, not a flutter
    return {"wide": 1, "shut": k, "chest": (.10, 0, 0), "head": (.05 + .06 * k, 0, 0)}


def _dance(t, d, b1, b2, e):  # two-step: hips one way, fists the other, a bounce on every beat
    w = t * 9.4
    s, c = math.sin(w), abs(math.cos(w))
    u = .5 + .5 * math.sin(w / 2)
    return {"handR": (.34 + .10 * s, -.34, .34 + .62 * u), "handL": (.34 - .10 * s, -.34, .34 + .62 * (1 - u)), "sway": .13 * s, "squat": .05 + .05 * c, "chest": (.04, -.16 * s, .22 * s), "head": (-.05 + .10 * c, .12 * s, 0), "walk": w, "stance": .05}


def _spin(t, d, b1, b2, e):  # winds up, turns twice, lands in a pose
    k = ease(t, .25, max(.9, d * .55))
    a = min(1, t / .25) * (1 - k)
    up = ease(k, .85, 1)
    return {"spin": -.5 * a + 4 * math.pi * k, "handR": mix((.16, -.36, .36), (.62, -.10, 1.10), up), "handL": mix((.16, -.36, .36), (.31, -.05, .02), up), "squat": .10 * a, "jump": .06 * math.sin(math.pi * k), "stance": .04 * up}


def _backflip(t, d, b1, b2, e):  # crouch, all the way round, arms up on the landing
    a, k = ease(t, .05, .40), st.smooth(max(0, min(1, (t - .45) / .62)))
    down, land = a * (1 - ease(t, .42, .55)), ease(t, 1.05, 1.25)
    return {"flip": -TAU * k, "jump": .95 * math.sin(math.pi * k), "squat": .26 * down + .16 * land * (1 - ease(t, 1.2, 1.55)), "handR": mix((.38, .10 * down, -.10), (.58, -.12, 1.12), max(land, .75 * k)), "handL": mix((.38, .10 * down, -.10), (.58, -.12, 1.12), max(land, .75 * k)), "head": (-.10 * land, 0, 0)}


def _fall(t, d, b1, b2, e):  # flails, goes over backwards, bounces once, stays down
    k = max(0, min(1, (t - .35) / .42)) ** 2
    hop = .10 * math.exp(-((t - .92) / .09) ** 2)
    f = math.sin(t * 24) * (1 - k)
    return {"lay": ease(t, .1, .5), "tilt": -1.50 * k + hop, "jump": .20 * k + hop, "handR": (.60, -.15, .70 + .25 * f), "handL": (.60, -.15, .70 - .25 * f), "wide": t < .8, "shut": .9 * ease(t, .85, 1.0), "chest": (-.10 * (1 - k), 0, 0)}


def _down(t, d, b1, b2, e):  # on the floor, and staying there
    return {"lay": 1, "tilt": -1.50, "jump": .20, "handR": (.60, -.15, .55 + .02 * b1), "handL": (.62, -.05, .40), "chest": (-.02 * b1, 0, 0), "head": (-.10, 0, .10 * b2)}


def _faint(t, d, b1, b2, e):  # the back of a hand to the forehead first, for the drama
    a, k = ease(t, .05, .40), st.smooth(max(0, min(1, (t - .75) / .65)))
    return {"lay": ease(t, .3, .9), "tilt": -1.50 * k, "jump": .20 * k, "handR": mix(mix(REST, (.10, -.56, 1.10), a), (.62, -.05, .40), k), "handL": mix(REST, (.62, -.05, .40), k), "head": (-.22 * a * (1 - k), .14 * a, 0), "shut": max(.6 * a, k), "sway": .03 * math.sin(t * 6) * (1 - k)}


def _flex(t, d, b1, b2, e):  # both arms, then the better one
    k, s = ease(t, .05, .3), math.sin(t * 5)
    return {"handR": mix(REST, (.60, -.12, .74 + .05 * s), k) + (.6, .2, -1), "handL": mix(REST, (.60, -.12, .74 - .05 * s), k) + (.6, .2, -1), "chest": (-.08 * k, .06 * s, .10 * s), "head": (-.08, .10 * s, 0), "stance": .05 * k}


def _lift(t, d, b1, b2, e):  # something enormous, held over the head like nothing
    s = .025 * math.sin(t * 2.6)
    return {"handR": (.50, -.04, 1.16 + s), "handL": (.50, -.04, 1.16 + s), "chest": (-.03, .02 * b2, 0), "stance": .06, "squat": -s * .4}


def _five(t, d, b1, b2, e, side="L"):  # a high five: the hand goes up, waits, and slaps at the very end of the picture
    up, k = ease(t, .05, .40), ease(t, d - .42, d - .24)
    return {"hand" + side: mix(mix(REST, (.46, .02, .92 + .03 * math.sin(t * 5)), up), (.64, -.46, .84), k), "chest": (.10 * k, 0, 0), "head": (-.05 * up, 0, 0)}


def _fiver(t, d, b1, b2, e):
    return _five(t, d, b1, b2, e, "R")


def _sneak(t, d, b1, b2, e):  # on tiptoe, hands like paws
    w = t * 4.6
    s = math.sin(w)
    return {"walk": w, "move": (0, -(t - d / 2) * .38, 0), "squat": .14, "chest": (.34, 0, .08 * s), "head": (-.24, 0, .22 * math.sin(t * 2.4)), "handR": (.22, -.42, .38 + .05 * s, 1, 0, -.6), "handL": (.22, -.42, .38 - .05 * s, 1, 0, -.6)}


def _enter(t, d, b1, b2, e):  # comes in from the side of the picture and stops at the mark
    k = min(1, t / max(.8, min(1.5, d * .6)))
    s = math.sin(t * 10) * (k < 1)
    return {"walk": t * 10 if k < 1 else 0, "off": 1 - k, "handR": (.38, -.06 - .26 * s, 0), "handL": (.38, -.06 + .26 * s, 0), "chest": (.05 * (k < 1), 0, .08 * s)}


def _leave(t, d, b1, b2, e):
    k = max(0, (t - .35) / max(.8, d - .35))
    s = math.sin(t * 10) * (k > 0)
    return {"walk": t * 10 if k > 0 else 0, "off": k, "handR": (.38, -.06 - .26 * s, 0), "handL": (.38, -.06 + .26 * s, 0), "chest": (.05 * (k > 0), 0, .08 * s)}


def _score(t, d, b1, b2, e):  # a card comes up with a number on it
    k = ease(t, .08, .30)
    z = -.14 + .24 * k
    return {"handR": (.19, -.42, z, 1, .1, -.6), "handL": (.19, -.42, z, 1, .1, -.6), "head": (.03, .05 * b2, 0)}


def _dribble(t, d, b1, b2, e):  # low and loose, one hand on the ball
    k = abs(math.cos(t * 9.4))  # 1 = the ball is in the hand
    return {"handR": (.40, -.40, -.06 + .16 * k), "handL": (.42, -.24, .16), "squat": .10, "chest": (.14, 0, .06 * b2), "head": (-.08, 0, 0), "sway": .05 * math.sin(t * 4.7), "stance": .05}


def _shoot(t, d, b1, b2, e):  # down, up, and the wrist stays there
    a, k = ease(t, .10, .45), ease(t, .50, .78)
    j = max(0, math.sin(math.pi * max(0, min(1, (t - .50) / .60))))
    return {"handR": mix(mix(REST, (.14, -.40, .22), a), (.56, -.24, 1.12), k), "handL": mix(mix(REST, (.14, -.40, .22), a), (.52, -.26, .62), k), "squat": .22 * a * (1 - ease(t, .45, .6)) + .10 * ease(t, 1.05, 1.15) * (1 - ease(t, 1.15, 1.4)), "jump": .34 * j, "head": (-.16 * k, 0, 0), "eyes": (0, .12 * k)}


def ball_at(act, t):
    """Where the basketball is, seen from the chest (dribble) or from the floor between the feet (shoot)."""
    if act == "dribble":
        k = abs(math.cos(t * 9.4))
        return Vector((-.44, -.50, .17 + (HIP - .17) * k ** .7 * .92))
    a, k, u = ease(t, .10, .45), ease(t, .50, .78), max(0, t - .74)
    if u:  # leaves the hand, and gravity does the rest
        return Vector((-.56 + .5 * u, -.42 - .5 * u, 2.62 + 4.6 * u - 2.6 * u * u))
    return Vector((-.02 - .54 * k, -.52 + .10 * k, mix((HIP + .16 - .20 * a,), (2.50,), k)[0]))


BONKS = (1.72, 2.45, 2.95, 3.45)  # when the ball meets the face


def _bonk(t, d, b1, b2, e):  # a ball in the face, four times, and not one hand comes up to stop it
    k = max((math.exp(-(t - h) / .13) * min(1, (t - h) / .03) for h in BONKS if t >= h), default=0)
    dizzy = ease(t, BONKS[-1] + .3, BONKS[-1] + .8)
    return {"head": (-.62 * k, .10 * dizzy * math.sin(t * 5), 0), "chest": (-.16 * k, 0, 0), "shut": min(1, 1.5 * k), "sway": .03 * dizzy * math.sin(t * 5)}


def bonk_at(t):
    """Where the ball is, seen from the face it keeps hitting: in from the left of the lens, back out, in again, and then away over the floor."""
    way = Vector((-.62, -.80, .10))
    if t < BONKS[0]:
        u = min(1, (BONKS[0] - t) / .42)
        return way * 4.2 * u + Vector((0, 0, .45 * math.sin(math.pi * u)))
    for a, b in zip(BONKS, BONKS[1:]):
        if t < b:
            u = (t - a) / (b - a)
            return way * 3.0 * u * (1 - u) + Vector((0, 0, 1.1 * u * (1 - u)))
    u = t - BONKS[-1]
    return way * 1.5 * u + Vector((-.5 * u, 0, .9 * u - 4.2 * u * u))


def _asleep(t, d, b1, b2, e):  # gone: the head has fallen to the side and the mouth is open
    k = .5 + .5 * math.sin(t * 2.1)
    return {"shut": 1, "head": (-.10, .30, .06), "chest": (-.05 + .03 * k, .05, 0), "mouth": {"A": 0, "E": 0, "O": .50 + .22 * k, "Smile": 0, "Frown": 0}}


def _loaded(t, d, b1, b2, e):  # far too many bags on both arms: everything shakes, nobody admits it
    j = .012 * math.sin(t * 31) + .008 * math.sin(t * 47)
    return {"handR": (.80, -.16, .17 + j + .02 * b1), "handL": (.80, -.16, .17 - j + .02 * b2), "squat": .05 + .012 * math.sin(t * 1.9), "sway": .02 * math.sin(t * 2.3) + j * .4, "stance": .06, "chest": (.05, .03 * math.sin(t * 2.3), 0), "brow": .2}


def _waddle(t, d, b1, b2, e):  # the same, and walking: side to side like a penguin
    w = t * 7.0
    s = math.sin(w)
    return {**_loaded(t, d, b1, b2, e), "walk": w, "move": (0, -(t - d / 2) * .42, 0), "sway": .07 * s, "chest": (.07, .10 * s, .05 * s), "stance": .09, "head": (0, -.06 * s, 0)}


def _still(t, d, b1, b2, e):
    return {}


def _write(t, d, b1, b2, e):  # head down over a test, small quick strokes
    return {"handR": (.10 + .035 * math.sin(t * 1.7), -.46 + .010 * math.sin(t * 13), .27 + .008 * math.sin(t * 17), .8, .3, -.6), "handL": (.20, -.42, .25, .9, .3, -.5), "chest": (.10, 0, 0), "head": (.20, .02 * math.sin(t * 1.7), 0)}


def _erase(t, d, b1, b2, e):  # rubbing an answer out as if somebody is chasing them
    r = math.sin(t * 24)
    return {"handR": (.10 + .075 * r, -.47, .27, .8, .3, -.6), "handL": (.20, -.42, .25, .9, .3, -.5), "chest": (.14, 0, .025 * r), "head": (.20, 0, .02 * r)}


def _panic(t, d, b1, b2, e):  # nobody moves, and then everybody rubs the answer out at once
    k = ease(t, .55, .70)
    q, r = _still(t, d, b1, b2, e), math.sin(t * 24) * k
    return {**q, "handR": (.10 + .075 * r, -.47, .27, .8, .3, -.6), "handL": (.20, -.42, .25, .9, .3, -.5), "chest": (.14 * k, 0, .025 * r), "head": (.20 * k, 0, .02 * r)}


def _rub(t, d, b1, b2, e):  # slowly rubs it out, beaten
    r = math.sin(t * 7)
    return {"handR": (.10 + .06 * r, -.47, .27, .8, .3, -.6), "handL": (.20, -.42, .25, .9, .3, -.5), "chest": (.10, 0, .012 * r), "head": (.16, .05, .01 * r)}


def _yell(t, d, b1, b2, e):  # leans over to the next desk with a hand at the mouth, as if this were a whisper
    k = ease(t, .02, .22)
    return {"chest": (.06 * k, .22 * k, .20 * k), "handL": mix((.20, -.42, .25), (.33, -.40, .66), k) + (.9, .2, -.6), "handR": (.17, -.42, .25, .9, .3, -.5), "head": (-.08 * k, .05 * e, 0)}


ACTS = {k[1:]: v for k, v in list(globals().items()) if k.startswith("_") and k[1:] in
        ("asleep", "idle", "explain", "point", "shrug", "facepalm", "headgrab", "crossed", "hips", "cheer", "laugh", "wave", "walk", "run", "hold", "phone", "lean", "stomp", "cower", "think", "zip", "knees", "stare", "blink", "still", "loaded", "waddle", "dance", "spin", "backflip", "fall", "down", "faint", "flex", "sneak", "enter", "leave", "score", "dribble", "shoot", "lift", "five", "fiver", "bonk", "write", "erase", "panic", "rub", "yell", "sip")}
BIG = ("dance", "spin", "backflip", "fall", "down", "faint", "flex", "sneak", "enter", "leave", "walk", "run", "cheer", "dribble", "shoot")  # moves that need the whole body in the picture
