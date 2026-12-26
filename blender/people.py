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

P = 2.35  # how square the heads are: 2 = ball
SKIN = {"deep": (.115, .043, .020), "brown": (.27, .115, .050), "tan": (.50, .25, .125), "light": (.78, .46, .30), "pink": (.86, .52, .38)}
EYES = {"brown": (.20, .075, .022), "green": (.09, .24, .07), "blue": (.08, .22, .42), "hazel": (.30, .17, .04), "grey": (.20, .27, .32)}
HAIR = {"black": (.012, .009, .009), "dark": (.045, .020, .010), "brown": (.13, .050, .018), "ginger": (.52, .13, .022), "blond": (.75, .45, .12), "grey": (.40, .39, .40)}

CAST = {
    "jay": dict(skin="brown", hair="black", style="twists", top=("hoodie", (.90, .43, .02)), legs=(.035, .055, .12), shoes=(.88, .86, .80), glasses=True, size=1.0),
    "moose": dict(eyes="blue", skin="light", hair="ginger", style="mop", top=("track", (.045, .30, .27)), legs=(.045, .30, .27), shoes=(.92, .20, .06), stache=True, band=(.92, .20, .06), freckles=True, size=1.06, wide=1.22),
    "nia": dict(eyes="hazel", skin="deep", hair="dark", style="buns", top=("jacket", (.30, .12, .55)), legs=(.02, .02, .03), shoes=(.95, .75, .10), lashes=True, size=.96),
    "pip": dict(eyes="hazel", skin="brown", hair="black", style="puffs", top=("overalls", (.85, .10, .16)), legs=(.05, .17, .48), shoes=(.95, .80, .20), lashes=True, gap=True, size=.70, big=1.12),
    "mom": dict(skin="brown", hair="dark", style="bob", top=("cardigan", (.05, .36, .22)), legs=(.33, .20, .11), shoes=(.75, .15, .12), lashes=True, size=1.02),
    "boss": dict(eyes="grey", skin="pink", hair="grey", style="bald", top=("shirt", (.55, .72, .90)), legs=(.10, .085, .07), shoes=(.05, .03, .02), stache=True, tie=(.70, .05, .05), size=1.04, wide=1.15),
    "teacher": dict(eyes="hazel", skin="tan", hair="dark", style="bob", top=("cardigan", (.50, .10, .22)), legs=(.05, .06, .10), shoes=(.05, .03, .02), glasses=True, lashes=True, size=1.0),
    "guy": dict(eyes="green", skin="tan", hair="brown", style="mop", top=("shirt", (.16, .36, .62)), legs=(.10, .10, .11), shoes=(.85, .85, .82), size=1.0),
    "lady": dict(eyes="green", skin="light", hair="blond", style="long", top=("shirt", (.86, .32, .36)), legs=(.06, .09, .20), shoes=(.9, .9, .88), lashes=True, size=.97),
    "kid": dict(skin="light", hair="brown", style="mop", top=("shirt", (.25, .58, .20)), legs=(.12, .16, .28), shoes=(.85, .25, .12), freckles=True, size=.70, big=1.12),
    "officer": dict(skin="deep", hair="black", style="buzz", top=("shirt", (.045, .085, .22)), legs=(.03, .045, .10), shoes=(.02, .02, .02), badge=True, hat="police", size=1.05, wide=1.1),
}
MOODS = {  # brow height, brow tilt (+ = angry), upper lid, lower lid, mouth curve, pupil size
    "neutral": (0, 0, .16, 0, .15, 1), "happy": (.35, -.08, .10, .22, .9, 1.04), "angry": (-.55, .42, .26, .10, -.7, .88), "smug": (.1, .16, .42, .12, .65, .95),
    "sad": (.25, -.40, .30, 0, -.75, 1.08), "shocked": (1.0, -.10, -.04, 0, -.15, .74), "deadpan": (-.12, 0, .46, .06, -.08, .95), "nervous": (.55, -.32, .02, .05, -.35, .82),
    "evil": (-.35, .50, .30, .18, 1.0, .90), "disgust": (-.25, .24, .36, .24, -.85, .92), "proud": (.45, .02, .34, .10, .8, 1),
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
    m = plastic(name, c, .82, 0, .35)
    n = st.Nodes(m.node_tree)
    b = m.node_tree.nodes["Principled BSDF"]
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    f = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 60, "Detail": 3}).outputs[0]
    fold = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 5.5, "Detail": 1.5, "Distortion": .8}).outputs[0]
    soft = n.add("ShaderNodeBump", {"Height": fold, "Strength": .55, "Distance": .035}).outputs[0]
    n.link(n.add("ShaderNodeBump", {"Height": f, "Strength": .28, "Distance": .01, "Normal": soft}).outputs[0], b.inputs["Normal"])
    n.link(n.add("ShaderNodeMixRGB", {"Fac": f, "Color1": (*(v * .72 for v in c), 1), "Color2": (*(min(1, v * 1.25) for v in c), 1)}).outputs[0], b.inputs["Base Color"])
    return m


def skin(who, c, freckles=False):
    """Skin with depth: light goes in, and cheeks, nose and ears are redder, painted in the material and not stuck on."""
    name = "skin_" + who
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = plastic(name, c, .46, .10, 0, .22)
    n, b = st.Nodes(m.node_tree), m.node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Scale"].default_value = .09
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    fine = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 5, "Detail": 4}).outputs[0]
    warm = tuple(min(1, x * k) for x, k in zip(c, (1.12, .80, .74)))
    n.link(n.add("ShaderNodeMixRGB", {"Fac": n.add("ShaderNodeMapRange", {0: fine, 1: .35, 2: .75, 3: 0, 4: .30}).outputs[0], "Color1": (*c, 1), "Color2": (*warm, 1)}).outputs[0], b.inputs["Base Color"])
    pores = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 70, "Detail": 2}).outputs[0]
    n.link(n.add("ShaderNodeBump", {"Height": pores, "Strength": .06, "Distance": .01}).outputs[0], b.inputs["Normal"])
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
    for spot, size, k in (((-.27, -.36, -.10), .17, .34), ((.27, -.36, -.10), .17, .34), ((0, -.44, -.07), .11, .20)):
        d = n.add("ShaderNodeVectorMath", {0: co, 1: spot}, operation="DISTANCE").outputs["Value"]
        base = n.add("ShaderNodeMixRGB", {"Fac": n.add("ShaderNodeMapRange", {0: d, 1: size, 2: .02, 3: 0, 4: k}, interpolation_type="SMOOTHSTEP").outputs[0], "Color1": base, "Color2": (*red, 1)}).outputs[0]
    n.link(base, b.inputs["Base Color"])
    return m


def iris(name, c):
    """An eyeball with a painted iris: rays, a dark edge, light that gathers at the bottom. The object's own "iris" number makes it wide or small."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = plastic(name, c, .12, .8)
    n, b = st.Nodes(m.node_tree), m.node_tree.nodes["Principled BSDF"]
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    s = n.add("ShaderNodeSeparateXYZ", {0: co})
    x, z = s.outputs[0], s.outputs[2]
    math_ = lambda op, a, b_=0.0: n.add("ShaderNodeMath", {0: a, 1: b_}, operation=op).outputs[0]  # noqa: E731
    wide = n.add("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="iris").outputs["Fac"]
    rad = math_("DIVIDE", math_("SQRT", math_("ADD", math_("MULTIPLY", x, x), math_("MULTIPLY", z, z))), wide)
    ray = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeCombineXYZ", {0: math_("MULTIPLY", math_("ARCTAN2", z, x), 5.0), 1: math_("MULTIPLY", rad, 9.0)}).outputs[0], "Scale": 2.2, "Detail": 2}).outputs[0]
    lit = math_("ADD", math_("MULTIPLY", ray, .9), math_("MULTIPLY", z, -6.5))
    col = n.add("ShaderNodeMixRGB", {"Fac": n.add("ShaderNodeMapRange", {0: lit, 1: .15, 2: .85}).outputs[0], "Color1": (*(v * .35 for v in c), 1), "Color2": (*(min(1, v * 1.9 + .04) for v in c), 1)}).outputs[0]
    col = n.add("ShaderNodeMixRGB", {"Fac": n.add("ShaderNodeMapRange", {0: rad, 1: .060, 2: .080}).outputs[0], "Color1": col, "Color2": (.012, .008, .008, 1)}).outputs[0]
    col = n.add("ShaderNodeMixRGB", {"Fac": n.add("ShaderNodeMapRange", {0: rad, 1: .044, 2: .040}).outputs[0], "Color1": col, "Color2": (.003, .003, .004, 1)}).outputs[0]
    white = n.add("ShaderNodeMapRange", {0: rad, 1: .081, 2: .085}).outputs[0]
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


def fur(o, mat, count, length, flow=(0, 0, -1), lift=.35, thick=.0032, curl=0.0, wild=.18, clump=.5, keep=None, seed=1):
    """Grow strands on a shape. flow: which way they are combed; lift: how far they stand off; keep: where they may grow."""
    me = o.data if o.type == "MESH" else bpy.data.meshes.new_from_object(o)  # tubes are curves
    me.calc_loop_triangles()
    co = np.array([v.co[:] for v in me.vertices])
    tri = np.array([q.vertices[:] for q in me.loop_triangles])
    rnd = np.random.default_rng(seed)
    A, B, C = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
    nrm = np.cross(B - A, C - A)
    area = np.linalg.norm(nrm, axis=1)
    nrm /= np.maximum(area, 1e-9)[:, None]
    mid = (A + B + C) / 3
    if (nrm * (mid - co.mean(0))).sum() < 0:
        nrm = -nrm
    i = rnd.choice(len(tri), count, p=area / area.sum())
    u, v = rnd.random(count), rnd.random(count)
    u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
    root, N = A[i] + (B - A)[i] * u[:, None] + (C - A)[i] * v[:, None], nrm[i]
    if keep:
        ok = np.array([keep(Vector(q)) for q in root])
        root, N = root[ok], N[ok]
    n, k = len(root), 6
    if not n:
        return None
    F = np.array([flow(Vector(q)) for q in root]) if callable(flow) else np.tile(np.array(flow, float), (n, 1))
    F = F - N * (F * N).sum(1)[:, None]
    F /= np.maximum(np.linalg.norm(F, axis=1), 1e-6)[:, None]
    # neighbours lean the same way, which makes locks
    cell = np.floor(root / max(.02, length * .32)).astype(int)
    h = (cell[:, 0] * 73856093 ^ cell[:, 1] * 19349663 ^ cell[:, 2] * 83492791) & 0xffff
    lock = np.random.default_rng(seed + 7).normal(size=(65536, 3))[h]
    D = F * (1 - lift) + N * lift + (lock * clump + rnd.normal(size=(n, 3)) * (1 - clump)) * wild
    D /= np.linalg.norm(D, axis=1)[:, None]
    side = np.cross(D, N)
    side /= np.maximum(np.linalg.norm(side, axis=1), 1e-6)[:, None]
    L = length * rnd.uniform(.65, 1.1, n)
    s = np.linspace(0, 1, k)
    ph = (h % 97) / 97 * TAU
    P_ = root[:, None] - N[:, None] * .004 + D[:, None] * (L[:, None] * s)[..., None] - N[:, None] * (L[:, None] * min(.22, 1.2 * lift) * s ** 2)[..., None]
    if curl:
        a = ph[:, None] + s * TAU * 1.15
        P_ += curl * (side[:, None] * (np.sin(a) * s ** .7)[..., None] + N[:, None] * ((1 - np.cos(a)) * .5 * s ** .7)[..., None])
    hc = bpy.data.hair_curves.new("fur")
    hc.add_curves([k] * n)
    hc.attributes["position"].data.foreach_set("vector", P_.astype(np.float32).ravel())
    rad = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
    rad.data.foreach_set("value", np.tile(thick * (1 - .75 * s ** 2), n).astype(np.float32))
    hc.materials.append(mat)
    h_ = st.link(bpy.data.objects.new("fur", hc), o)
    return h_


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
        self.who, self.w, self.big = who, c.get("wide", 1), c.get("big", 1)
        self.root = st.empty("person_" + who)
        self.root.scale = (c["size"],) * 3
        self.skin = skin(c["skin"], SKIN[c["skin"]])
        self.hairm = plastic("hair_" + c["hair"], HAIR[c["hair"]], .55, .12)
        kind, col = c["top"]
        self.top, self.legm, self.shoe = cloth(f"top_{who}", col), cloth(f"legs_{who}", c["legs"]), plastic(f"shoe_{who}", c["shoes"], .42)
        self.body(kind, col)
        self.face()
        self.hair(c["style"])
        self.extras()
        self.groom()

    def groom(self):
        """Strands on everything that is hair, and a soft nap on the clothes. Hair under a hat stays flat."""
        c, hc = self.c, HAIR[self.c["hair"]]
        hm, seed = strand("strand_" + c["hair"], hc), sum(map(ord, self.who))
        back = lambda p: Vector((p.x * 1.6, p.y + .55, -.35 - .6 * abs(p.x)))  # noqa: E731  combed away from the forehead
        away = lambda p: Vector((p.x * 1.2, .1, -.9))  # noqa: E731
        for k, o in enumerate(list(self.head.children_recursive)):
            kind, s = o.name.split(".")[0], seed + k
            if kind == "haircap" and not c.get("hat"):
                long_ = c["style"] in ("bob", "long")
                tight = c["style"] in ("twists", "buzz", "puffs", "buns")
                fur(o, hm, 9000 if tight else 34000 if long_ else 14000, .035 if tight else .16 if long_ else .10, away if long_ else back, .20 if tight else .05 if long_ else .10, .0021 if long_ else .0030, .006 if tight else 0, .30 if tight else .06 if long_ else .12, seed=s)
            elif kind == "lock":
                fur(o, hm, 2600, .11, lambda p: Vector((p.x, -.2, -p.z * .5)) + Vector((.6, 0, .2)), .22, .0036, .026, .22, .75, seed=s)
            elif kind == "twist":
                fur(o, hm, 420, .034, (.5, .5, .4), .30, .0032, .010, .4, .3, seed=s)
            elif kind in ("puff", "bun"):
                fur(o, hm, 700 if kind == "puff" else 5000, .045 if kind == "puff" else .05, (.4, .2, .6), .55 if kind == "puff" else .12, .0030, .016 if kind == "puff" else 0, .45, .3, seed=s)
            elif kind in ("side", "part", "back"):
                fur(o, hm, 9000, .20, lambda p: Vector((p.x * .2, 0, -1)), .07, .0021, 0, .05, .8, seed=s, keep=lambda p, low=min(v[2] for v in o.bound_box): p.z > low + .05)
            elif kind == "tuft":
                fur(o, hm, 1100, .07, (.2, .4, -.5), .45, .0030, .018, .4, .5, seed=s)
            elif kind == "browhair":
                fur(o, hm, 700, .038, (.8 if o.parent is self.brow[1] else -.8, 0, .35), .22, .0030, 0, .16, .6, seed=s)
            elif kind == "stache":
                fur(o, hm, 1500, .058, lambda p, q=1 if o.location.x > 0 else -1: Vector((q, 0, -.65)), .22, .0032, 0, .16, .7, seed=s)
            elif kind in ("brim", "pom"):
                fur(o, strand("fluff_white", (.93, .92, .90), .6), 5000, .05, (.3, .3, .4), .7, .0024, .012, .5, .3, seed=s)

    # ------------------------------------------------ body
    def body(self, kind, col):
        w = self.w
        self.hip = st.empty("hip", (0, 0, .72), self.root)
        self.chest = st.empty("chest", (0, 0, .06), self.hip)
        light, dark = tuple(min(1, x * 1.5 + .05) for x in col), tuple(x * .55 for x in col)
        trim, white = plastic(f"trim_{self.who}", dark, .7), plastic("trim_white", (.88, .87, .83), .6)
        prof = [(.0, -.17), (.20, -.17), (.285, -.10), (.315, .05), (.305, .24), (.265, .42), (.19, .54), (.10, .60), (.0, .61)]
        prof = [(max(1e-4, r * w), z) for r, z in prof]
        prof = [tuple(Vector(prof[i]).lerp(Vector(prof[i + 1]), k / 4)) for i in range(len(prof) - 1) for k in range(4)] + [prof[-1]]
        o = st.lathe("torso", prof, self.top, 40, self.chest)
        o.scale.y = .80
        s = o.modifiers.new("s", "SMOOTH")
        s.factor, s.iterations = .5, 6
        ball("seat", (.29 * w, .235 * w, .19), self.legm, (0, 0, -.06), self.hip)
        front = lambda z: -(.80 * w * .315) - .004 if z < .25 else -(.80 * w * .29)
        if kind in ("hoodie", "track"):
            for i in range(2 if kind == "hoodie" else 1):  # the hood lying on the shoulders, or a collar
                st.tube("hood", [((.21 + .03 * i) * w * math.cos(a), .02 + (.19 + .035 * i) * math.sin(a), .53 - .05 * i + .03 * math.sin(a)) for a in (TAU * k / 16 - .001 for k in range(18))], .062 - .012 * i, self.top, self.chest)
        if kind == "hoodie":
            for q in (-1, 1):
                st.tube("cord", [(q * .06, front(.4) + .035, .50), (q * .065, front(.4) - .015, .42), (q * .07, front(.3) - .012, .30)], .011, white, self.chest)
            ball("pocket", (.185 * w, .06, .10), self.top, (0, front(0) + .045, -.02), self.chest, 28, 4)
        if kind in ("track", "jacket"):
            st.tube("zip", [(0, front(.4) + .02, .50), (0, front(.3) - .012, .30), (0, front(.1) - .01, .1), (0, front(0) + .02, -.12)], .012, white, self.chest)
        if kind == "jacket":
            t = plastic("tee", (.92, .90, .85), .7)
            ball("tee", (.13, .05, .24), t, (0, front(.3) + .035, .28), self.chest)
        if kind == "cardigan":
            ball("blouse", (.12, .05, .30), plastic("cream", (.92, .84, .68), .7), (0, front(.3) + .03, .25), self.chest)
            for z in (.05, -.04):
                ball("button", .020, white, (.03, front(z) - .008, z), self.chest, 12)
        if kind == "overalls":
            den = self.legm
            ball("bib", (.21, .055, .19), den, (0, front(.2) + .035, .16), self.chest, p=3.5)
            for q in (-1, 1):
                st.tube("strap", [(q * .15, front(.3) - .008, .28), (q * .17, front(.4) + .02, .42), (q * .16, -.02, .57), (q * .13, .20, .44)], .028, den, self.chest)
                ball("clip", .028, plastic("goldclip", (.95, .60, .08), .3), (q * .145, front(.3) - .03, .29), self.chest, 12)
        if kind == "shirt":
            for q in (-1, 1):
                o = ball("collar", (.085, .03, .045), self.top, (q * .075, front(.4) + .055, .515), self.chest, 16)
                o.rotation_euler = (.5, q * .55, 0)
        if self.c.get("tie"):
            t = plastic("tie_" + self.who, self.c["tie"], .5)
            ball("knot", (.040, .03, .035), t, (0, front(.4) + .025, .475), self.chest, 16)
            ball("tie", (.052, .018, .20), t, (0, front(.3) - .002, .26), self.chest, 20, 2.4)
        if self.c.get("badge"):
            ball("badge", (.042, .018, .048), plastic("goldclip", (.95, .60, .08), .3), (.14 * w, front(.3) + .015, .34), self.chest, 12)
        if self.c.get("apron"):
            a = plastic("apron", self.c["apron"], .75)
            ball("apron", (.235 * w, .05, .30), a, (0, front(.1) + .035, .07), self.chest, p=3.5)
            tag = st.box("tag", (.13, .02, .06), (.12, front(.2) - .022, .27), white, .008, parent=self.chest)
            tag.rotation_euler.x = -.1
        self.arm = {q: Limb("arm", .088 * (1 + (w - 1) * .5), .30, .27, self.top, self.top, self.chest) for q in (-1, 1)}
        self.leg = {q: Limb("leg", .105 * (1 + (w - 1) * .5), .28, .30, self.legm, self.legm, self.root) for q in (-1, 1)}
        self.hand, self.foot = {}, {}
        for q in (-1, 1):
            h = self.hand[q] = st.empty("hand", (q * .42, 0, 0), self.chest)
            ball("palm", (.082, .062, .088), self.skin, (0, 0, -.055), h, 24)
            ball("thumb", (.030, .030, .050), self.skin, (-q * .066, -.022, -.045), h, 16).rotation_euler = (0, -q * .6, 0)
            for i in range(3):
                ball("finger", (.027, .034, .052), self.skin, ((i - 1) * .047, -.008, -.120), h, 16)
            o = self.aim = getattr(self, "aim", {})
            o[q] = capsule("aim", .028, .025, .12, self.skin, h, 14)
            o[q].location = (0, -.010, -.115)
            st.tube("cuff", [(.090 * math.cos(a), .090 * math.sin(a), .012) for a in (TAU * k / 12 for k in range(14))], .020, trim if kind != "shirt" else self.top, h)
            s = self.foot[q] = st.empty("foot", (q * .14, 0, 0), self.root)
            ball("shoe", (.112, .175, .092), self.shoe, (0, -.050, .070), s, 28, 2.6)
            ball("sole", (.120, .185, .035), white, (0, -.050, .026), s, 28, 3)

    # ------------------------------------------------ face
    def fy(self, x, z):
        a, b, c = self.R
        z = z + .02
        return -b * max(.02, 1 - abs(x / a) ** P - abs(z / c) ** P) ** (1 / P)

    def face(self):
        self.R = (.455, .425, .455)
        self.head = st.empty("head", (0, -.005, .60 + .40 * self.big), self.chest)
        self.head.scale = (self.big,) * 3
        ball("neck", (.13, .13, .13), self.skin, (0, 0, .60), self.chest, 20)
        ball("skull", self.R, face_skin(self.c["skin"], SKIN[self.c["skin"]]), (0, 0, -.02), self.head, 72, P)
        for q in (-1, 1):
            e = ball("ear", (.060, .078, .100), self.skin, (q * .455, .03, -.05), self.head, 20)
            e.rotation_euler = (0, q * .15, 0)
        ball("nose", (.052, .050, .042), self.skin, (0, self.fy(0, -.075) - .020, -.075), self.head, 20)
        ball_, glint = iris("iris_" + self.c.get("eyes", "brown"), EYES[self.c.get("eyes", "brown")]), st.glow("glint", (1, 1, 1), 2.2) if not bpy.data.materials.get("glint") else bpy.data.materials["glint"]
        lidm = self.skin
        self.eye, self.lid, self.low, self.brow = {}, {}, {}, {}
        for q in (-1, 1):
            x, z, r = q * .158, .055, .138
            hold = st.empty("eyehold", (x, self.fy(x, z) + .072, z), self.head)
            hold.rotation_euler.z = q * .16
            hold.scale = (1, .86, 1.10)
            e = self.eye[q] = st.empty("gaze", parent=hold)
            d = ball("eyeball", r, ball_, (0, 0, 0), e, 48)
            d["iris"] = 1.0
            ball("glint", (.021, .007, .021), glint, (-.028, -r + .004, .034), e, 14).visible_shadow = False
            ball("glint", (.009, .005, .009), glint, (.026, -r + .001, -.030), e, 10).visible_shadow = False
            self.pup = getattr(self, "pup", {})
            self.pup[q] = d
            for name, up in (("lid", 1), ("low", -1)):  # half shells that turn over the eye
                n = 28
                R = r * 1.045
                v = [(R * math.sin(math.pi / 2 * j / 9) * math.cos(TAU * i / n), R * math.sin(math.pi / 2 * j / 9) * math.sin(TAU * i / n), up * R * math.cos(math.pi / 2 * j / 9)) for j in range(1, 10) for i in range(n)] + [(0, 0, up * R)]
                f = [(len(v) - 1, i, (i + 1) % n) for i in range(n)] + [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(8) for i in range(n)]
                o = st.mesh_obj(name, v, f, lidm, parent=hold)
                m = o.modifiers.new("t", "SOLIDIFY")
                m.thickness, m.offset = .010, 1
                getattr(self, name)[q] = o
                if up > 0 and self.c.get("lashes"):
                    lash = plastic("lash", (.01, .008, .008), .5)
                    st.tube("lash", [(R * 1.03 * math.cos(a), R * 1.03 * math.sin(a), .002) for a in (math.radians(-160 + 140 * k / 10) for k in range(11))], .011, lash, o)
                    for k in range(2):
                        a = math.radians(-22 - 20 * k) if q > 0 else math.radians(-158 + 20 * k)
                        st.tube("lash", [(R * math.cos(a), R * math.sin(a), 0), (R * 1.30 * math.cos(a), R * 1.30 * math.sin(a), .03)], .009, lash, o)
            b = self.brow[q] = st.empty("brow", (x, self.fy(x, .235) - .012, .235), self.head)
            fat = .024 if self.c.get("lashes") else .034
            bw = [( q * t, self.fy(x + q * t, .235) - self.fy(x, .235), .030 - 3.0 * t * t) for t in (-.115, -.06, 0, .06, .115)]
            st.tube("browhair", bw, fat, self.hairm, b, lambda u: .62 + .5 * math.sin(math.pi * min(1, u + .12)))
        self.mouth()
        for q in (-1, 1):
            x = q * .275
            if self.c.get("freckles"):
                for i, (a, b) in enumerate(((.03, .02), (-.03, .025), (0, -.015))):
                    fx = x - q * .05 + a
                    ball("freckle", (.010, .006, .010), plastic("freckle", tuple(k * .55 for k in SKIN[self.c["skin"]]), .6, 0), (fx, self.fy(fx, b - .115) + .0045, b - .115), self.head, 8)

    def mouth(self):
        N, Z = 48, -.225
        inner, tongue, teeth, lip = plastic("mouthin", (.10, .008, .010), .6, 0), plastic("tongue", (.75, .14, .14), .45), plastic("teeth", (.93, .91, .86), .25, .4), plastic("lip_" + self.c["skin"], tuple(x * .42 for x in SKIN[self.c["skin"]]), .55)
        # width, how far the top goes up, how far the bottom goes down, curve
        S = {"Basis": (.080, .003, .003, 0), "A": (.098, .028, .100, 0), "E": (.128, .026, .048, .008), "O": (.056, .046, .062, 0), "Smile": (.112, .003, .003, .040), "Frown": (.092, .003, .003, -.036)}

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
            return ring(k, -.001, .005) + ring(k, .006, .014) + ring(k, .014, .001)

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
            for i in range(64):
                ph, th = math.acos(1 - .74 * (i + .5) / 64), i * 2.39996
                if ph > .80 and math.cos(th) < -.35:
                    continue
                p = on(th, ph, 1.07)
                d = Vector((p.x * .7, p.y * .7 + .04, p.z + .12)).normalized()
                o = capsule("twist", .046, .036, .085, m, h, 12)
                o.rotation_mode, o.location, o.rotation_quaternion = "QUATERNION", p + d * .075, (-d + Vector((rnd.uniform(-.25, .25), rnd.uniform(-.25, .25), 0))).to_track_quat("-Z", "Y")
        elif style in ("mop", "fringe"):
            cap(1.08, .27, -.20, -.02)
            for i, (x, z, r, rot) in enumerate(((-.27, .27, .125, .55), (-.12, .315, .14, .25), (.05, .325, .15, -.12), (.21, .29, .135, -.5), (.33, .22, .10, -.8), (-.36, .19, .09, .9))):
                o = ball("lock", (r, .085, r * .62), m, (x, self.fy(x, min(z, .32)) + .025, z), h, 20)
                o.rotation_euler = (.35, rot, 0)
            if style == "mop":
                for i, (x, y, z) in enumerate(((.02, -.06, .47), (-.16, .02, .45), (.18, .04, .44), (0, .16, .45), (-.08, -.16, .455))):
                    ball("lock", (.15, .15, .10), m, (x, y, z), h, 20).rotation_euler = (.2 * i, .3 * (i % 2), 0)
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
            cap(1.10, .29, -.33 if style == "bob" else -.40, -.12)
            for q in (-1, 1):
                for k in range(3):
                    L = .32 if style == "bob" else .58
                    o = capsule("side", .115, .085 if style == "bob" else .07, L, m, h, 18)
                    o.location, o.rotation_euler = (q * (.40 - .02 * k), -.10 + .16 * k, .12), (0, q * -.06, 0)
                o = ball("part", (.21, .10, .09), m, (q * .17, self.fy(q * .17, .29) + .03, .315), h, 24)
                o.rotation_euler = (.3, q * .48, 0)
            if style == "long":
                ball("back", (.40, .20, .50), m, (0, .24, -.25), h, 28)

    def extras(self):
        c, h = self.c, self.head
        if c.get("glasses"):
            m = plastic("frames_" + self.who, (.012, .010, .012), .28, .5)
            for q in (-1, 1):
                x, z = q * .158, .055
                st.tube("rim", [(x + .162 * math.cos(t), self.fy(x, z) - .072 + .10 * (q * .162 * math.cos(t)) , z + .160 * math.sin(t)) for t in (TAU * i / 24 for i in range(26))], .0135, m, h)
                st.tube("temple", [(q * .318, self.fy(.158, z) - .05, z + .03), (q * .44, -.12, z + .03), (q * .47, .05, z)], .012, m, h)
            st.tube("bridge", [(-.02, self.fy(0, .06) - .055, .075), (0, self.fy(0, .06) - .065, .085), (.02, self.fy(0, .06) - .055, .075)], .013, m, h)
        if c.get("stache"):
            for q in (-1, 1):
                o = ball("stache", (.075, .030, .026), self.hairm, (q * .058, self.fy(.06, -.145) - .014, -.146), h, 20)
                o.rotation_euler = (0, q * .28, q * .15)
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
    def perform(self, frames, fps, at, yaw, seat=None, mood="neutral", act="idle", look=None, talk=None, prop=None, seed=1, start=0.0):
        """at: (x, y); yaw 0 faces the camera, + turns to screen right. seat: height of what they sit on. look: a point, or None for the lens.
        talk: mouth opening for every frame, 0 to 1."""
        rnd = random.Random(f"{seed}{self.who}")
        ph, dur = rnd.uniform(0, 6), frames / fps
        blink, t = [], rnd.uniform(.4, 1.6)
        while t < dur:
            blink.append(t)
            t += rnd.uniform(1.7, 3.6)
        s = self.c["size"]
        self.root.location = (*at, 0)
        self.root.rotation_euler.z = yaw
        cam, scn = bpy.context.scene.camera, bpy.context.scene
        m = MOODS[mood]
        lips = dict.fromkeys(("A", "E", "O", "Smile", "Frown"), 0.0)
        emph = 0.0
        gx, gz = 0.0, 0.0
        for f in range(frames):
            t = f / fps
            loud = talk[min(f, len(talk) - 1)] if talk else 0
            emph += (loud - emph) * .22
            b1, b2 = math.sin(t * 2.2 + ph), math.sin(t * 1.25 + ph * 2)
            Q = ACTS[act](t, dur, b1, b2, emph)
            walk = Q.get("walk", 0)
            lift = abs(math.sin(walk)) * .05 if walk else 0
            jump = Q.get("jump", 0)
            root = Vector((*at, jump)) + Matrix.Rotation(yaw, 3, "Z") @ Vector(Q.get("move", (0, 0, 0)))
            _key(self.root, "location", root, f)
            hz = (seat / s + .10) if seat is not None else .72 - Q.get("squat", 0) + lift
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
            ty = max(-1.05 - yaw, min(1.05 - yaw, ty))  # never a full side view: the face is the joke
            gx, gz = (gx + (ty - gx) * .20, gz + (tz - gz) * .20) if f else (ty, tz)
            hd = Vector(Q.get("head", (0, 0, 0)))
            nod = .10 * emph * math.sin(t * 9 + ph) + .05 * emph
            hy = max(-.95, min(.95, gx * .72))
            _key(self.head, "rotation_euler", Euler((-gz * .55 + hd.x + nod - cr.x * .7, hd.y + .05 * b2 + .06 * emph * math.sin(t * 5 + ph), hy + hd.z - cr.z)), f)
            dart = (.05 * math.sin(math.floor(t * 1.3 + ph) * 12.9), .03 * math.sin(math.floor(t * 1.3 + ph) * 7.7))
            ex, ez = max(-.55, min(.55, (gx - hy) * 1.35 + dart[0])) + Q.get("eyes", (0, 0))[0], max(-.4, min(.4, gz * .5 + dart[1])) + Q.get("eyes", (0, 0))[1]
            shut = max((math.exp(-((t - b) / .060) ** 2) for b in blink), default=0)
            shut = max(shut, Q.get("shut", 0))
            up = m[2] + (1.02 - m[2]) * shut
            for q in (-1, 1):
                _key(self.eye[q], "rotation_euler", Euler((-ez, 0, ex - q * .16)), f)
                k = m[5] * (1 + .05 * emph)
                self.pup[q]["iris"] = k
                self.pup[q].keyframe_insert('["iris"]', frame=f)
                # the shells turn about x: 0 = hidden behind, 1 = closed
                _key(self.lid[q], "rotation_euler", Euler((math.radians(-52 + 74 * up), 0 if shut > .5 else -q * m[1] * .55 * min(1, up * 3), 0)), f)
                _key(self.low[q], "rotation_euler", Euler((math.radians(60 - 74 * max(m[3], .25 * shut)), 0, 0)), f)
                bh, bt = m[0] + .35 * emph + Q.get("brow", 0), m[1]
                _key(self.brow[q], "location", Vector((q * (.158 - .012 * max(0, bt)), self.fy(.158, .235 + .05 * bh) - .014, .238 + .055 * bh)), f)
                _key(self.brow[q], "rotation_euler", Euler((0, -q * bt * .95, 0)), f)
            # the mouth: opening follows the voice, its shape wanders between vowels
            v = .5 + .5 * math.sin(t * 11 + ph) if loud > .05 else 0
            w = {"A": loud * (1 - .55 * v), "E": loud * .55 * v, "O": loud * .55 * max(0, math.sin(t * 6.3 + ph)), "Smile": max(0, m[4]) * (1 - .6 * loud), "Frown": max(0, -m[4]) * (1 - .6 * loud)}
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
                    kb[k].value = lips[k]
                    kb[k].keyframe_insert("value", frame=f)
            self.limbs(Q, f, seat, b1, emph, walk, jump, cr, hz)

    def limbs(self, Q, f, seat, b1, emph, walk, jump, cr, hz):
        w = self.w
        for q, side in ((-1, "R"), (1, "L")):  # R is their right hand: screen left
            top = Vector((q * .275 * w, 0, .43))
            x, y, z, *more = Q.get("hand" + side, (.40, -.06, -.06))
            if seat is not None and "hand" + side not in Q:
                x, y, z = .17, -.36, .02
            z += .012 * b1
            end, d = self.arm[q].pose(top, (q * x * (w if x > .2 else 1), y, z), (q * .8, .7, -.5) if not more else (q * more[0], more[1], more[2]), f)
            h = self.hand[q]
            h.rotation_mode = "QUATERNION"
            _key(h, "location", end, f)
            _key(h, "rotation_quaternion", (d + Vector(Q.get("palm" + side, (0, 0, 0)))).to_track_quat("-Z", "Y"), f)
            _key(self.aim[q], "scale", Vector((1, 1, 1)) * (max(.01, Q.get("finger", 0)) if q < 0 else .01), f)
            hip = Vector((q * .135 * w + self.hip.location.x * .5, 0, hz - .06))
            if seat is not None:
                kick = .05 * math.sin(f * .12 + q) if self.c["size"] < .8 else 0
                ft = Vector((q * .16 * w, -.50 + kick, max(.12, hz - .10 - .58 * 0 - .56) if hz > .75 else .10))
                bend = (0, -1, .6)
            else:
                st_ = math.sin(walk + (0 if q > 0 else math.pi)) if walk else 0
                li = max(0, math.cos(walk + (0 if q > 0 else math.pi))) * .13 if walk else 0
                ft = Vector((q * (.150 * w + Q.get("stance", 0)), -st_ * .26, .115 + li + (.02 if jump else 0)))
                bend = (q * .25, -1, .1)
            e, d = self.leg[q].pose(hip, ft, bend, f)
            _key(self.foot[q], "location", Vector((e.x, e.y, e.z - .115)), f)
            _key(self.foot[q], "rotation_euler", Euler((-.35 if jump > .02 else 0, 0, q * .16)), f)


# ---------------------------------------------------------------- how they move
def ease(t, a, b):
    return st.smooth((t - a) / max(.01, b - a))


def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


REST = (.40, -.06, -.06)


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


def _still(t, d, b1, b2, e):
    return {}


ACTS = {k[1:]: v for k, v in list(globals().items()) if k.startswith("_") and k[1:] in
        ("idle", "explain", "point", "shrug", "facepalm", "headgrab", "crossed", "hips", "cheer", "laugh", "wave", "walk", "run", "hold", "phone", "lean", "stomp", "cower", "think", "still")}
