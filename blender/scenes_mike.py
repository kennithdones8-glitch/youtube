"""Mike, the rooster who lived 18 months without a head. The farmyard in Fruita, the supper table, the barn at night, the scale he grew on, the little stage and the motel. Gentle on purpose: his neck ends in a tuft of feathers and nothing is ever shown happening to him. Boards, ground, axe, stump and furniture are real scans or photographs."""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

import scenes_astrocat as ac
import dressing as dr
import scans as sc
import scenes_derin as der
import scenes_hell as hl
import scenes_hess as hs
import scenes_hoax as hoax
import scenes_longyou as ly
import scenes_nazca as nz
import scenes_stones as stones
import scenes_wow as wow
import studio as st

TAU = math.tau
_get, _wood = der._get, nz._wood


def _boards(name, mul=(1, 1, 1), *a):
    return hs._boards(name, mul, *a)


# ---------------------------------------------------------------- Mike
def _plume(name, base, edge, lace=.8, rough=.6, sheen=.3):
    """Feathers with a soft darker rim, the way a Wyandotte's are laced."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m, n, b = st.material(name)
    s = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeAttribute", attribute_name="fe").outputs["Vector"]}).outputs
    side = n.math("POWER", n.math("ABSOLUTE", s[0]), 3)
    rim = sc._ramp(n, n.math("MAXIMUM", side, n.math("POWER", s[1], 4)), .22, .80, 0, lace)
    tone = n.add("ShaderNodeHueSaturation", {"Value": n.math("ADD", .72, n.math("MULTIPLY", s[2], .5)), "Color": (*base, 1)}).outputs[0]
    root = sc._ramp(n, s[1], 0, .45, .62, 1)
    c = sc._mix(n, rim, sc._mix(n, root, sc._mul(n, tone, (.45, .36, .28)), tone), (*edge, 1))
    n.link(c, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Sheen Weight"].default_value = sheen
    return m


def _feather(v, f, at, r, c, t, no, L, w, u, curl=.0):
    """One feather: a cupped leaf lying along t."""
    s, q = no.cross(t), len(v)
    for j, (a, wd) in enumerate(((0, .40), (.30, .95), (.62, 1.0), (.88, .70), (1.0, .22))):
        p = c + t * L * a + no * (.002 + (.16 * (a - a * a) + curl * a * a) * L)
        for e, up in ((-1, -.06), (0, .05), (1, -.06)):
            v.append(p + s * w * wd * e + no * up * w)
            at.append((e, a, u))
        if j:
            k = q + 3 * (j - 1)
            f += [(k, k + 1, k + 4, k + 3), (k + 1, k + 2, k + 5, k + 4)]


def _coat(o, r, n, size, mat, flow, skip=None, wide=.27):
    """Lay rows of feathers over a skin. flow(point): which way they lie. size(point): length."""
    bpy.context.view_layer.update()
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q = ev.to_mesh()
    faces = [(p.center.copy(), p.normal.copy(), p.area) for p in q.polygons]
    ev.to_mesh_clear()
    v, f, at = [], [], []
    for c, no, _ in r.choices(faces, [x[2] for x in faces], k=n):
        if skip and skip(c):
            continue
        d = flow(c)
        t = d - no * d.dot(no)
        if t.length < .03:
            continue
        t.normalize()
        t = (t + no.cross(t) * r.gauss(0, .13)).normalized()
        L = size(c) * r.uniform(.8, 1.2)
        _feather(v, f, at, r, c, t, no, L, L * wide, r.random(), .06)
    return _fmesh("coat", v, f, at, mat, o.parent, o.matrix_local)


def _fmesh(name, v, f, at, mat, parent, M=None):
    w = st.mesh_obj(name, [tuple(p) for p in v], f, mat, True, parent)
    if M is not None:
        w.matrix_local = M.copy()
    w.data.attributes.new("fe", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [x for a in at for x in a])
    return w


def _sickle(v, f, at, pts, w, u, cup=.25):
    """A long tail or wing feather along a curve."""
    P = [Vector(p) for p in pts]
    N = len(P)
    for j, p in enumerate(P):
        t = (P[min(N - 1, j + 1)] - P[max(0, j - 1)]).normalized()
        s = t.cross(Vector((0, 0, 1)) if abs(t.z) < .95 else Vector((0, 1, 0)))
        s = (s.normalized() * .30 + Vector((0, t.z, -t.y)).normalized() * .95).normalized()
        no, a, q = s.cross(t), j / (N - 1), len(v)
        wd = w * min(1, .35 + 2.6 * a) * (1 - max(0, (a - .72) / .28) ** 2 * .9)
        for e in (-1, 0, 1):
            v.append(p + s * wd * e + no * (cup * wd if e == 0 else 0))
            at.append((e, a, u))
        if j:
            k = q - 3
            f += [(k, k + 1, q + 1, q), (k + 1, k + 2, q + 2, q + 1)]


L1, L2, HIP = .118, .128, .222


def _leg(dy, dz):
    """Two-bone leg: angles for thigh and shank so that the foot lands at (dy, dz) from the hip, hock pointing back."""
    D = max(.06, min(L1 + L2 - .002, math.hypot(dy, dz)))
    p = math.atan2(dy, -dz)
    a = p + math.acos(max(-1, min(1, (L1 * L1 + D * D - L2 * L2) / (2 * L1 * D))))
    return a, p - math.acos(max(-1, min(1, (L2 * L2 + D * D - L1 * L1) / (2 * L2 * D)))) - a


def _mike(ctx, k, where, act=None, seed=1, detail=1.0, shadowless=False):
    """The rooster. where(t): (x, y, z, yaw, speed) with speed in units a second. act(t): any of peck, neck (pitch, turn, roll), flap, sit, plump, wing."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(seed)
    B, L = ac._blob, ac._limb
    cream, dark = _plume("mikecream", (.56, .41, .25), (.120, .040, .014), .92), _plume("miketail", (.014, .026, .021), (.010, .010, .012), .5, .45, 0)
    gold = _plume("mikegold", (.58, .33, .080), (.20, .060, .014), .7)
    skin = _get("mikeskin", (.40, .28, .17), (.56, .42, .28), (.8, .95), 9, .3)
    leg = _get("mikeleg", (.50, .27, .045), (.78, .50, .12), (.40, .6), 14, .5, 60)
    g = st.empty("mike", (0, 0, 0))
    g.scale = (k,) * 3
    T = st.empty("trunk", (0, .03, HIP), g)
    P = st.empty("plumpness", (0, 0, .06), T)
    off = Vector((0, -.03, -HIP - .06))
    v, f = [], []
    for c, s in (((0, .02, .345), (.130, .185, .135)), ((0, -.105, .365), (.112, .105, .125)), ((0, .155, .395), (.080, .110, .088)), ((.070, .02, .245), (.052, .068, .070)), ((-.070, .02, .245), (.052, .068, .070))):
        B(v, f, tuple(Vector(c) + off), s)
    body = hoax._skin("mikebody", v, f, skin, P, .012, 5)
    _coat(body, r, int(5200 * detail), lambda c: .047 + .06 * max(0, c.y), cream, lambda c: Vector((0, 1, -.55 if c.y < .1 else .35)))
    N = st.empty("mikeneck", tuple(Vector((0, -.150, .425)) + off), P)
    v, f = [], []
    L(v, f, [(0, .035, -.075), (0, -.010, .045), (0, -.018, .125), (0, -.012, .165)], [.088, .066, .050, .036])
    neck = hoax._skin("mikeneckskin", v, f, skin, N, .010, 4)
    _coat(neck, r, int(2300 * detail), lambda c: .074 - .16 * max(0, c.z - .02), gold, lambda c: Vector((0, .12, -1)), None, .15)
    v, f, at = [], [], []                                     # the tuft: a neat whorl of small feathers, like a dandelion
    for ring, (n, tilt, ln) in enumerate(((13, 1.25, .066), (11, .85, .072), (8, .45, .070), (4, .12, .062))):
        for i in range(n):
            a = TAU * (i + .5 * (ring % 2)) / n + r.uniform(-.1, .1)
            t = Vector((math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)))
            no = Vector((-math.cos(a) * math.cos(tilt), -math.sin(a) * math.cos(tilt), math.sin(tilt)))
            _feather(v, f, at, r, Vector((0, -.012, .158)) + t * .012, t, no, ln * r.uniform(.9, 1.1), .017, r.random(), -.30)
    tuft = _fmesh("tuft", v, f, at, gold, N)
    v, f, at = [], [], []
    v2, f2, a2 = [], [], []
    for i in range(17):                                       # tail: a fan of dark sickles over shorter pale ones
        q = (i - 8) / 8
        lift, ln = 1.18 - .30 * abs(q) + r.uniform(-.08, .08), (.40 - .10 * abs(q)) * r.uniform(.9, 1.08)
        pts, p, d = [], Vector((.030 * q, .195, .435)) + off, lift
        for j in range(12):
            pts.append(tuple(p))
            p = p + Vector((.42 * q * (.4 + j * .07), math.cos(d), math.sin(d))) * ln / 11
            d -= .165 + .03 * abs(q)
        _sickle(v, f, at, pts, .024, r.random())
    for i in range(24):
        q, w = r.uniform(-1, 1), r.uniform(.4, 1.2)
        pts, p, d = [], Vector((.050 * q, .165, .42 + r.uniform(-.03, .03))) + off, w
        for j in range(7):
            pts.append(tuple(p))
            p = p + Vector((.5 * q, math.cos(d), math.sin(d))) * .15 / 6
            d -= .20
        _sickle(v2, f2, a2, pts, .021, r.random())
    tail = st.empty("tail", (0, 0, 0), P)
    _fmesh("sickles", v, f, at, dark, tail)
    _fmesh("tailcoverts", v2, f2, a2, cream, tail)
    W = {}
    for s in (-1, 1):
        e = W[s] = st.empty("mikewing", tuple(Vector((s * .112, -.085, .415)) + off), P)
        v, f = [], []
        B(v, f, (s * .012, .085, -.055), (.026, .125, .072))
        w = hoax._skin("wingskin", v, f, skin, e, .010, 4)
        _coat(w, r, int(900 * detail), lambda c: .048, cream, lambda c: Vector((0, 1, -.28)))
        v, f, at = [], [], []
        for i in range(9):
            z = -.02 - .012 * i
            _sickle(v, f, at, [(s * (.030 - .0008 * i), .05 + .035 * j, z - .006 * j - .0012 * j * j) for j in range(7 - i // 4)], .016, r.random())
        _fmesh("primaries", v, f, at, _plume("mikewingtip", (.50, .30, .14), (.05, .025, .015), .9), e)
    legs = []
    for s in (-1, 1):
        a = st.empty("hip", (s * .062, .03, HIP), g)
        th_ = st.tube("thigh", [(0, 0, .02), (0, 0, -.05), (0, 0, -L1)], .030, skin, a, lambda u: 1.25 - .85 * u)
        _coat(th_, r, int(420 * detail), lambda c: .034, cream, lambda c: Vector((0, 0, -1)), lambda c: c.z < -.095)
        b = st.empty("hock", (0, 0, -L1), a)
        st.tube("shank", [(0, 0, .004), (0, .001, -.06), (0, 0, -L2 + .008)], .0115, leg, b, lambda u: 1.15 - .25 * u + .15 * u * u)
        dr.ball("hockjoint", .0145, leg, (0, 0, 0), b, 1, 14)
        for j in range(8):                                    # scales up the front of the leg
            st.box("scute", (.0125, .005, .0100), (0, -.0105, -.020 - .0122 * j), leg, .002, (.10, 0, 0), b)
        c = st.empty("foot", (0, 0, -L2), b)
        for q, ln in ((-.50, .070), (0, .088), (.50, .070), (math.pi, .036)):
            p = [(math.sin(q) * ln * u, -math.cos(q) * ln * u, .006 + .010 * math.sin(math.pi * u) - .010 * u) for u in (0, .35, .7, 1)]
            st.tube("toe", p, .0088, leg, c, lambda u: 1.1 - .45 * u)
            e = Vector(p[-1])
            st.tube("claw", [tuple(e), tuple(e + Vector((math.sin(q) * .012, -math.cos(q) * .012, .001))), tuple(e + Vector((math.sin(q) * .020, -math.cos(q) * .020, -.006)))], .0050, _get("claw", (.06, .045, .03), (.12, .09, .06), (.3, .5)), c, lambda u: 1.1 - .9 * u)
        legs.append((s, a, b, c))
    far, C, duty = 0.0, .30, .62
    for fr in range(0, F + 2):
        t = fr / fps
        x, y, z, yaw, speed = where(t)
        A = {"peck": 0, "neck": (0, 0, 0), "flap": 0, "sit": 0, "plump": 1.0, "wing": (0, 0), **((act(t) if act else None) or {})}
        far += speed / fps / k
        go, ph = min(1, speed / (.12 * k)), far / C
        bob = go * .010 * math.cos(2 * TAU * ph)
        pk, sit = A["peck"], A["sit"]
        drop = .012 * go + .028 * pk + .150 * sit
        g.location, g.rotation_euler = (x, y, z), (0, 0, yaw)
        T.location = (go * .012 * math.sin(TAU * ph), .03, HIP - drop + bob)
        T.rotation_euler = (.62 * pk + .05 * math.sin(t * 1.7 + seed) * (1 - go) - .06 * go, go * .055 * math.sin(TAU * ph), go * .06 * math.sin(TAU * ph + .6))
        q = A["plump"] * (1 + .008 * math.sin(t * 5))
        P.scale = (q, 1 + (q - 1) * .75, 1 + (q - 1) * .85)
        a, b_, c_ = A["neck"]
        N.rotation_euler = (.85 * pk + a + go * .16 * math.sin(2 * TAU * ph + .8) + .05 * math.sin(t * 2.3 + seed), c_ + .05 * math.sin(t * 1.3), b_ + .22 * math.sin(t * .9 + seed) * (1 - .6 * go))
        tail.rotation_euler = (.05 * math.sin(t * 3.1) - .10 * pk, 0, .07 * math.sin(TAU * ph) * go + .04 * math.sin(t * 2))
        tuft.rotation_euler = (.06 * math.sin(t * 6), .06 * math.sin(t * 5 + 1), 0)
        objs = [(g, 3), (T, 3), (N, 2), (tail, 2), (tuft, 2), (P, 4)]
        for s, e in W.items():
            w = A["flap"] * (.55 + .55 * math.sin(t * 17)) + .03 * math.sin(t * 2 + s) + A["wing"][0 if s < 0 else 1]
            e.rotation_euler = (0, -s * 1.15 * w, s * .35 * w)
            objs.append((e, 2))
        for i, (s, a_, b, c) in enumerate(legs):
            u = (ph + .5 * i) % 1
            if u < duty:
                fy, lift = -.5 + u / duty, 0
            else:
                q = (u - duty) / (1 - duty)
                fy, lift = .5 - st.smooth(q), math.sin(math.pi * q)
            fy = fy * C * duty * go + (1 - go) * (.012 * s) + .02
            lift *= .050 * go
            hz = HIP - drop * .9 + bob
            a_.location = (s * .062, .03, hz)
            th, kn = _leg(fy - .03, -(hz - .012 - lift))
            a_.rotation_euler, b.rotation_euler, c.rotation_euler = (th, 0, 0), (kn, 0, 0), (-(th + kn) + .55 * lift / .05 * go, 0, 0)
            objs += [(a_, 3), (b, 2), (c, 2)]
        for o, w in objs:
            if w == 3:
                o.keyframe_insert("location", frame=fr)
            if w == 4:
                o.keyframe_insert("scale", frame=fr)
            else:
                o.keyframe_insert("rotation_euler", frame=fr)
    return g


def _view(ctx, at, lens=35, fstop=4.0, shift=-.06):
    """A camera of its own for the shots Milo is not in. at(u): (place, looks at)."""
    cd = bpy.data.cameras.new("cam")
    cam = st.link(bpy.data.objects.new("cam", cd))
    cd.lens, cd.shift_y, cd.clip_end = lens, shift, 2000
    cd.dof.use_dof, cd.dof.aperture_fstop = True, fstop
    bpy.context.scene.camera = cam
    cam.rotation_mode = "QUATERNION"
    for f in range(ctx.frames):
        u = f / max(1, ctx.frames - 1)
        p, t = (Vector(q) for q in at(u))
        p += Vector((math.sin(f * .021), 0, math.sin(f * .017 + 1))) * .008
        cam.location, cam.rotation_quaternion = p, (t - p).to_track_quat("-Z", "Y")
        cd.dof.focus_distance = (t - p).length
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cd.dof.keyframe_insert("focus_distance", frame=f)
    return cam


# ---------------------------------------------------------------- the farm
def _barn(x, y, z, yaw, k=1.0):
    """A big red barn with a bent roof, white trim and a hay door."""
    e = st.empty("barn", (x, y, z))
    e.rotation_euler, e.scale = (0, 0, yaw), (k,) * 3
    red, white = _boards("barnred", (.50, .070, .042), .95, .50, True), _boards("barnwhite", (.84, .78, .66), 1.0, .5)
    tin = hl._metal("barntin", (.60, .56, .52), .75, .5, shine=.55)
    W, D, H = 5.2, 7.0, 2.7
    prof = [(-W / 2, 0), (-W / 2, H), (-W * .36, H + 1.35), (0, H + 2.15), (W * .36, H + 1.35), (W / 2, H), (W / 2, 0)]
    n = len(prof)
    v = [(a, s * D / 2, b) for s in (-1, 1) for a, b in prof]
    st.mesh_obj("barnbody", v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1)), (0, n, n + 1, 1), (n - 2, 2 * n - 2, 2 * n - 1, n - 1)], red, False, e)
    for (a, b), (c, d) in zip(prof[1:5], prof[2:6]):
        q = math.atan2(d - b, c - a)
        st.box("barnroof", (math.hypot(c - a, d - b) + .22, D + .7, .09), ((a + c) / 2 - .05 * math.sin(q), 0, (b + d) / 2 + .05 * math.cos(q)), tin, .01, (0, -q, 0), e)
    f = -D / 2 - .03
    for (a, b), (c, d) in zip(prof[:-1], prof[1:]):           # white edge all round the front
        q = math.atan2(d - b, c - a)
        st.box("edge", (math.hypot(c - a, d - b) + .06, .07, .16), ((a + c) / 2 + .07 * math.sin(q), f, (b + d) / 2 - .07 * math.cos(q)), white, .005, (0, -q, 0), e)
    for s in (-1, 1):
        st.box("bigdoor", (1.12, .08, 2.25), (s * .58, f, 1.13), _boards("doorred", (.42, .052, .032), .8, .55, True), .01, parent=e)
        for bz in (.12, 1.13, 2.16):
            st.box("doorrail", (1.12, .05, .13), (s * .58, f - .06, bz), white, .005, parent=e)
        for bx in (.09, 1.07):
            st.box("doorstile", (.13, .05, 2.2), (s * bx, f - .06, 1.13), white, .005, parent=e)
        for bz in (.63, 1.65):
            st.box("doorbrace", (.10, .04, 1.32), (s * .58, f - .055, bz), white, .005, (0, s * .78, 0), e)
    st.box("haydoor", (1.0, .06, 1.05), (0, f, 3.45), _get("barndark", (.012, .008, .006), (.03, .02, .014), (.9, .98)), 0, parent=e)
    for bx, bz, sx, sz in ((0, .56, 1.2, .12), (0, -.56, 1.2, .12), (-.54, 0, .12, 1.1), (.54, 0, .12, 1.1)):
        st.box("hayframe", (sx, .08, sz), (bx, f - .03, 3.45 + bz), white, .005, parent=e)
    return e


def _straw():
    return _get("balestraw", (.36, .22, .060), (.74, .54, .22), (.75, .92), 26, .8, 60)


def _bale(r, at, yaw=0.0, k=1.0, tip=0.0):
    """A square bale: pressed straw with loose ends sticking out and two strings."""
    e = st.empty("bale", at)
    e.rotation_euler, e.scale = (tip, 0, yaw), (k,) * 3
    X, Y, Z = .50, .24, .22
    x = st.box("balecore", (2 * X, 2 * Y, 2 * Z), (0, 0, Z), _straw(), .05, parent=e)
    v, f = [], []
    for _ in range(2600):
        ax = r.choices((0, 1, 2), (Y * Z, X * Z * 2.4, X * Y * 2.4))[0]
        s, p = r.choice((-1, 1)), [r.uniform(-X, X), r.uniform(-Y, Y), r.uniform(-Z, Z)]
        p[ax] = s * (X, Y, Z)[ax]
        d = [r.gauss(0, 1) * (1.6, .5, .5)[i] for i in range(3)]
        d[ax] = s * abs(r.gauss(.12, .22))
        d, p = Vector(d).normalized(), Vector(p) + Vector((0, 0, Z))
        w, q, ln = d.cross(Vector((r.random(), r.random(), r.random()))).normalized() * .0035, len(v), r.uniform(.05, .16)
        p = p - d * ln * .3
        v += [tuple(p - w), tuple(p + w), tuple(p + d * ln + w), tuple(p + d * ln - w)]
        f.append((q, q + 1, q + 2, q + 3))
    st.mesh_obj("balestems", v, f, _get("straw", (.30, .195, .060), (.68, .50, .21), (.7, .9), 9, .4), False, e)
    for s in (-.24, .24):
        c = [(s, -Y, 0), (s, -Y - .004, Z), (s, -Y, 2 * Z), (s, 0, 2 * Z + .006), (s, Y, 2 * Z), (s, Y + .004, Z), (s, Y, 0)]
        st.tube("twine", c, .007, _get("twine", (.20, .13, .06), (.42, .30, .16), (.85, .97), 30, .5), e)
    return e


def _rails(a, b, n, h, k=1.0):
    """Post and rail fence, silvered by weather."""
    m = _boards("greyrail", (.70, .60, .50), .85, .8)
    A, B_ = Vector(a), Vector(b)
    for i in range(n + 1):
        p = A.lerp(B_, i / n)
        z = h(p.x, p.y)
        st.box("post", (.13 * k, .13 * k, 1.35 * k), (p.x, p.y, z + .55 * k), m, .02, (.03 * math.sin(i * 3), .03 * math.sin(i * 5), .2 * i))
        if i < n:
            q = A.lerp(B_, (i + 1) / n)
            zq = h(q.x, q.y)
            for j in range(3):
                hz = (.28 + .36 * j) * k
                st.tube("rail", [(p.x, p.y, z + hz + .02 * math.sin(i + j)), ((p.x + q.x) / 2, (p.y + q.y) / 2, (z + zq) / 2 + hz - .02), (q.x, q.y, zq + hz + .02 * math.sin(i * 2 + j))], .042 * k, m)


def _yard(ctx, r, keep, mood="gold", sun=None, barn=(-3.6, 13.0, .30), power=1.0, tree=True):
    """The farmyard: trodden dirt, dry grass at the edges, barn, fence, cottonwoods and the mesas behind."""
    sc.mood(mood, (1, 4, 1), sun, .75 * power)
    st.light("SUN", tuple(a + b for a, b in zip(sun, (1, 4, 1))), (1, 4, 1), 7.5, (1, .74, .46), .012)
    near = lambda x, y: math.exp(-(x / 5.5) ** 4 - ((y - .5) / 4.5) ** 4)
    h = lambda x, y: .035 * st.fbm(x, y, 1.2, 6, 4) * (1 - .7 * near(x, y)) + .010 * st.fbm(x, y, .35, 4, 8) + .30 * st.fbm(x, y, 9, 4, 2) * st.smooth((y - 7) / 14)
    st.terrain("yard", 90, 620, h, ly._mud("yarddirt", None, .92, (1.0, .84, .60)), (0, 36))
    stones._range((1.0, .80, .62), .95, 78, 10, 9)
    X, Y, a = barn
    _barn(X, Y, h(X, Y), a, 1.0)
    _rails((3.4, 9.5, 0), (12, 13.5, 0), 6, h)
    _rails((-7, 7.0, 0), (-3.6, 8.6, 0), 2, h)
    if tree:
        t = sc.load("tree_small_02", ["tree_small_02_LOD1"])[0]
        sc.tint(t, (1.25, 1.02, .55), .9, 1.05)
        for x, y, k, q in ((5.4, 14.5, 1.55, 1.0), (9.2, 18, 1.9, 2.4), (1.8, 21, 1.7, 4.0), (-9.5, 19, 1.9, .3), (-6.6, 25, 1.9, 3.0), (5.6, 27, 2.0, 5.2)):
            sc.put(t, (x, y, h(x, y) - .05), (0, 0, q), k)
    grass = sc.load("grass_medium_01", sc.GRASS)
    sc.tint(grass[0], (1.35, 1.05, .55), .85, 1.15)
    edge = lambda x, y: r.random() < .06 + st.smooth((abs(x - .5) - 2.2) / 1.6) + st.smooth((y - 3.6) / 4)
    sc.scatter(r, grass, 2600, lambda r: (lambda p: p if keep(*p) and edge(*p) else None)((r.uniform(-9, 11), r.uniform(-3.5, 14))), h, (.55, 1.5), .02)
    hl._stones(r, h, 160, ((-6, 8), (-3.5, 9)), keep, (.10, .45), (1.0, .84, .66), .6)
    der._hay(r, [(r.uniform(-4, 5), r.uniform(-2, 6), .5, 60) for _ in range(9)], h)
    return h


def _sign(x, y, z, yaw=0.0, k=1.0):
    e = st.empty("townsign", (x, y, z))
    e.rotation_euler, e.scale = (0, 0, yaw), (k,) * 3
    post, board = _boards("greyrail", (.70, .60, .50), .85, .8), _boards("signboard", (.88, .84, .74), 1.05, .6)
    for s in (-1, 1):
        st.box("signpost", (.11, .11, 2.0), (s * .78, .07, .90), post, .015, (0, .015 * s, 0), e)
    st.box("signplate", (1.95, .06, .98), (0, 0, 1.42), board, .015, parent=e)
    ink = _get("signink", (.030, .045, .035), (.075, .095, .075), (.7, .9), 14, .3)
    for q, w in ((.455, 1.86), (-.455, 1.86)):
        st.box("signline", (w, .012, .028), (0, -.032, 1.42 + q), ink, 0, parent=e)
    for t, s, dz in (("FRUITA", .40, .12), ("COLORADO", .235, -.24)):
        wow._text(t, s, ink, (0, -.034, 1.42 + dz), parent=e, extrude=.002).data.offset = 0
    return e


def mike_yard(ctx):
    """A farmyard in Fruita, Colorado, 1945. show=strut: Mike walks through it, close up, with no head. show=axe: an axe rests in a stump and Mike strolls away from it past the town sign. show=hens: he pecks about among the hens as if nothing had happened."""
    F, fps, show = ctx.frames, ctx.fps, ctx.p.get("show", "strut")
    r, dur = random.Random(1945), ctx.frames / ctx.fps
    if show == "strut":
        keep = lambda x, y: not (-3.4 < x < 3.4 and -1.5 < y < 1.6)
        h = _yard(ctx, r, keep, "desert", (-6.6, -4.6, 4.8))
        v, a = .62, .62
        d = Vector((math.sin(a), -math.cos(a)))
        go = lambda t: Vector((-.95, .75)) + d * v * t
        _mike(ctx, 1.9, lambda t: (*go(t), h(*go(t)), a, v), lambda t: {"flap": .55 * max(0, 1 - abs(t - 1.9) / .45)}, 1, 1.35)
        for i, (x, y, q) in enumerate(((-2.7, 4.2, .6), (2.6, 5.0, -.8), (3.5, 3.6, 2.2), (-.6, 6.2, 1.6))):
            der._hen(ctx, (x, y, h(x, y)), q, 1.5, i, True)
        _bale(r, (3.1, 6.6, h(3.1, 6.6)), .3, 1.5)
        _bale(r, (4.4, 6.4, h(4.4, 6.4)), -.2, 1.5)
        def at(u):
            p = go(u * dur * .92 + .10)
            return (p.x + .55 - .25 * u, p.y - 3.05 + .30 * u, .92 - .10 * u), (p.x + .02, p.y, .62)
        _view(ctx, at, 40, 5.0, -.07)
        st.light("AREA", (2.6, -4.6, 2.6), (.2, 0, .5), 90, (.80, .88, 1), 2.6).visible_glossy = False
    elif show == "axe":
        SX, SY = -.72, .55
        keep = lambda x, y: not (-2.6 < x < 3.6 and -3.2 < y < 1.9)
        h = _yard(ctx, r, keep, "desert", (-6.6, -4.6, 4.8), (-4.6, 14.0, .34))
        s = sc.load("tree_stump_01", ["tree_stump_01"])[0]
        sc.tint(s, (1.05, .92, .78), .75, .95)
        sc.put(s, (SX, SY, h(SX, SY) + .16), (0, 0, .8), 1.05)
        top = sc.top(SX, SY)
        q = sc.load("wooden_axe_03", ["wooden_axe_03"])[0]
        sc.put(q, (SX + .28, SY - .02, top + .74), (math.pi - .10, .48, math.pi / 2), 2.0)
        _sign(1.35, 3.1, h(1.35, 3.1), -.16, 1.12)
        v = .60
        a0 = lambda t: 1.15 - .50 * st.smooth(t / max(1, dur))
        P, p = [], Vector((.10, .35))
        for i in range(F + 40):
            P.append(p.copy())
            a = a0(i / fps)
            p = p + Vector((math.sin(a), -math.cos(a))) * v / fps
        w = lambda t: P[min(len(P) - 1, int(t * fps))]
        _mike(ctx, 1.65, lambda t: (*w(t), h(*w(t)), a0(t), v), None, 2, 1.0)
        der._hen(ctx, (3.1, 4.6, h(3.1, 4.6)), -1.2, 1.35, 0, True)
        der._hay(r, [(SX, SY - .6, .7, 160)], h)
        _view(ctx, lambda u: ((.45 + .45 * u, -5.2 + .5 * u, 1.35), (.42 + .40 * u, 1.0, 1.02)), 34, 5.6)
        st.FRAMING["hero"] = (SX + .1, SY, .80)
        st.light("AREA", (3.4, -4.8, 3.2), (.4, .4, .7), 90, (.80, .88, 1), 2.8).visible_glossy = False
    else:
        keep = lambda x, y: not (-2.4 < x < 3.6 and -3.6 < y < 2.2)
        h = _yard(ctx, r, keep, "desert", (-6.6, -4.6, 4.8), (-4.4, 14.0, .32))
        pk = lambda t: max(0, math.sin(t * 2.1 - .3)) ** .6 * (.80 + .20 * math.sin(t * 13))
        _mike(ctx, 2.05, lambda t: (.95, -.75, h(.95, -.75), .80 + .1 * math.sin(t), 0), lambda t: {"peck": pk(t)}, 3, 1.1)
        for i, (x, y, q, k) in enumerate(((2.55, 1.15, -.9, 1.45), (.05, 2.0, .5, 1.45), (2.05, 2.9, 1.9, 1.45), (3.2, 3.9, -2.0, 1.4), (-1.2, 4.6, .9, 1.4))):
            der._hen(ctx, (x, y, h(x, y)), q, k, i, True)
        _bale(r, (-1.42, -3.15, h(-1.4, -3.1) - .02), .10, 1.42)
        _bale(r, (-2.9, -2.6, h(-2.9, -2.6) - .02), .42, 1.42)
        corn = st.surface("corn", (.62, .32, .03), (.86, .55, .08), (.4, .6), 6, .2)
        for i in range(120):
            x, y = 1.30 + r.gauss(0, .55), -1.45 + r.gauss(0, .30)
            dr.ball("grain", .016, corn, (x, y, h(x, y) + .012), None, .8, 8)
        st.camera((-.4, -8.0, 2.0), (.35, 1.4, 1.35), ctx.move, ctx.amount, F, 31, (1.0, -.7, .6), 7)
        st.light("AREA", (4.4, -4.8, 3.8), (1.0, .4, .6), 150, (.80, .88, 1), 3).visible_glossy = False
    sc.finish("desert", .5, .08)


# ---------------------------------------------------------------- the kitchen
def _paper():
    """Faded flowered wallpaper from a photograph."""
    m, n, b = st.material("oldpaper")
    c, r, d = sc.photo(n, "decrepit_wallpaper", .42)
    n.link(sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": .9, "Value": 1.15, "Color": c}).outputs[0], (1.0, .90, .74)), b.inputs["Base Color"])
    n.link(r, b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": .5, "Distance": .01}).outputs[0], b.inputs["Normal"])
    return m


def _gingham():
    m, n, b = st.material("gingham")
    c, r, d = sc.photo(n, "gingham_check", 1.15)
    n.link(sc._mul(n, n.add("ShaderNodeHueSaturation", {"Saturation": 1.1, "Value": 1.0, "Color": c}).outputs[0], (1.0, .94, .86)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Sheen Weight"].default_value = .85, .3
    n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": .5, "Distance": .004}).outputs[0], b.inputs["Normal"])
    return m


def _china():
    m = bpy.data.materials.get("china")
    if not m:
        m, n, b = st.material("china")
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value = (.80, .77, .70, 1), .22, .4
    return m


def _plate(x, y, z, R, long=1.0, yaw=0.0):
    e = st.empty("plate", (x, y, z))
    e.rotation_euler, e.scale = (0, 0, yaw), (long, 1, 1)
    st.lathe("dish", [(0, .008), (R * .58, .008), (R * .66, .016), (R * .97, .036), (R, .041), (R * .98, .045), (R * .66, .025), (R * .57, .016), (0, .016)], _china(), 72, e)
    blue = st.surface("chinablue", (.020, .060, .200), (.040, .110, .320), (.2, .3), 6, .05)
    for q in (.74, .90):
        z_ = .0255 + (q - .66) / .32 * .020
        st.lathe("dishline", [(R * (q - .010), z_ - .0002), (R * q, z_ + .0016), (R * (q + .012), z_ + .0008)], blue, 72, e)
    return e


def _cutlery(x, y, z, kind, yaw=0.0):
    m = st.surface("tablesteel", (.42, .42, .42), (.66, .65, .62), (.16, .30), 5, .05, metallic=1)
    e = st.empty(kind, (x, y, z))
    e.rotation_euler = (0, 0, yaw)
    st.tube("handle", [(0, -.13, .006), (0, -.03, .010), (0, .04, .008)], .0085, m, e, lambda u: 1.3 - .75 * u).scale = (1, 1, .5)
    if kind == "knife":
        st.box("blade", (.020, .13, .003), (.003, .10, .008), m, .001, parent=e)
    else:
        st.box("forkroot", (.026, .03, .004), (0, .055, .010), m, .001, parent=e)
        for q in (-.0095, -.0032, .0032, .0095):
            st.tube("tine", [(q, .065, .010), (q, .10, .007), (q, .13, .013)], .0020, m, e)


def _cloth(X, Y, z, W, D):
    """A checked cloth with a soft fall over the edges."""
    x, y = np.meshgrid(np.linspace(-1.32, 1.32, 300), np.linspace(-1.42, 1.42, 260))
    a, b = np.abs(x) * W / 2 * 1.0, np.abs(y) * D / 2 * 1.0
    ox, oy = np.clip(np.abs(x) - 1, 0, 9) * W / 2, np.clip(np.abs(y) - 1, 0, 9) * D / 2
    px, py = np.sign(x) * np.minimum(a, W / 2), np.sign(y) * np.minimum(b, D / 2)
    fold = lambda s, o: .035 * np.sin(s * 17 + 1.3 * np.sin(s * 4)) * np.clip(o / .16, 0, 1)
    px = px + np.sign(x) * (.012 + fold(py, ox)) * (ox > 0)
    py = py + np.sign(y) * (.012 + fold(px, oy)) * (oy > 0)
    pz = z + .004 * sc.waves(px, py, 3, 14, 1.5, 9) * ((ox + oy) == 0) - np.maximum(ox, oy)
    sc.grid("tablecloth", np.stack([X + px, Y + py, pz], -1), None, _gingham())


def mike_table(ctx):
    """A farm kitchen in 1945 with the table laid for supper. show=dinner: everybody's place is set and the big platter in the middle is empty. show=ask: Milo behind that empty platter."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(9)
    ask = ctx.p.get("show", "dinner") == "ask"
    st.world_color((.040, .032, .026), .7)
    Y, TX, TY, TZ = 3.0, (.15 if ask else .30), (-.35 if ask else .55), 1.02
    WX, WZ = (1.72, 2.62) if ask else (1.25, 2.45)
    x, z = np.meshgrid(np.linspace(-5, 6, 500), np.linspace(1.18, 5.2, 260))
    hole = (np.abs(x - WX) < .62) & (np.abs(z - WZ) < .74)
    sc.grid("paperwall", np.stack([x, Y + 0 * x, z], -1), ~hole, _paper())
    cream, trim = _boards("wainscot", (.80, .76, .58), 1.35, .6, True), _boards("kitchentrim", (.80, .75, .62), 1.05, .6)
    for i in range(48):
        st.box("panelboard", (.222, .05, 1.2), (-5 + .23 * i, Y - .01, .60), cream, .012)
    st.box("dado", (11, .09, .10), (.5, Y - .04, 1.22), trim, .01)
    st.box("skirting", (11, .08, .18), (.5, Y - .05, .09), trim, .01)
    x, y = np.meshgrid(np.linspace(-6, 7, 40), np.linspace(-9, 3.2, 40))
    sc.grid("kitchenfloor", np.stack([x, y, 0 * x], -1), None, _wood("kitchenboards", (.86, .62, .42), .62, .45))
    st.box("ceiling", (13, 13, .1), (.5, -3, 4.9), _boards("kitchenceiling", (.72, .66, .54), .8, .6), 0)
    for bx, bz, sx, sz in ((0, .80, 1.50, .14), (0, -.80, 1.56, .12), (-.68, 0, .13, 1.6), (.68, 0, .13, 1.6), (0, 0, .05, 1.5), (0, 0, 1.25, .05)):
        st.box("windowframe", (sx, .16, sz), (WX + bx, Y - .02, WZ + bz), trim, .01)
    m, n, b = st.material("eveningview")                      # what is outside: evening sky over dark land
    q = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Position"]}).outputs[2]
    n.link(n.add("ShaderNodeEmission", {"Color": n.ramp(n.math("DIVIDE", n.math("SUBTRACT", q, 1.7), 1.8), [(.18, (.030, .020, .016)), (.22, (1.0, .36, .10)), (.45, (.95, .55, .30)), (.95, (.26, .34, .52))]), "Strength": 1.6}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    st.box("view", (2.6, .02, 2.4), (WX, Y + .7, WZ), m, 0)
    lace = _get("lacecurtain", (.52, .46, .36), (.82, .76, .64), (.85, .97), 26, .5, 60)
    for s in (-1, 1):
        a, u = np.meshgrid(np.linspace(0, 1, 90), np.linspace(0, 1, 60))
        w = .46 * (1 - .45 * np.sin(np.clip(u, 0, 1) * math.pi * .62) ** 2)
        sc.grid("curtain", np.stack([WX + s * (.78 - w * a), Y - .14 + .030 * np.sin(a * 24 + s) * (.4 + u), WZ + .86 - 1.75 * u], -1), None, lace)
    st.tube("curtainrod", [(WX - .92, Y - .15, WZ + .88), (WX, Y - .15, WZ + .88), (WX + .92, Y - .15, WZ + .88)], .018, _wood("darkwood", (.62, .44, .30), .5))
    # a shelf with crockery and a calendar for the month it happened
    CX = -1.15 if ask else -1.05
    st.box("calendar", (.62, .012, .86), (CX, Y - .02, 2.50), _get("calpaper", (.60, .53, .40), (.80, .74, .60), (.85, .95), 4, .1), 0)
    ink, red = st.surface("calink", (.03, .025, .02), (.06, .05, .04), (.7, .9)), st.surface("calred", (.36, .035, .02), (.52, .06, .035), (.6, .8))
    wow._text("SEPTEMBER", .092, red, (CX, Y - .030, 2.82), extrude=.001).data.offset = 0
    wow._text("1945", .080, ink, (CX, Y - .030, 2.70), extrude=.001).data.offset = 0
    for i in range(30):                                       # 1 September 1945 was a Saturday
        c, w = (i + 6) % 7, (i + 6) // 7
        wow._text(str(i + 1), .042, red if i == 9 else ink, (CX - .245 + .082 * c, Y - .030, 2.585 - .088 * w), extrude=.001).data.offset = 0
    ring = [(CX - .245 + .082 * ((9 + 6) % 7) + .040 * math.cos(q * TAU / 20), Y - .032, 2.585 - .088 * ((9 + 6) // 7) + .036 * math.sin(q * TAU / 20)) for q in range(21)]
    st.tube("ringed", ring, .0045, red)
    CK = 1.35
    if ask:
        st.box("milostool", (.62, .50, .76), (TX, TY + 1.07, .38), _wood("stoolwood", (.80, .58, .40), .6), .02)
    # the table
    st.box("tabletop", (2.35, 1.24, .05), (TX, TY, TZ - .035), _wood("tablewood", (.90, .66, .46), .7), .01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            st.box("tableleg", (.10, .10, TZ - .05), (TX + sx * 1.05, TY + sy * .50, (TZ - .05) / 2), _wood("tablewood"), .015)
    _cloth(TX, TY, TZ, 2.40, 1.28)
    t = TZ + .006
    _plate(TX, TY - (.10 if ask else 0), t, .31, 1.42)        # the big empty platter
    seats = ((-.80, -.36, 0), (.80, -.36, 0)) if ask else ((-.78, -.36, 0), (.78, -.36, 0), (-.78, .38, math.pi), (.78, .38, math.pi))
    for x, y, a in seats:
        c, s = math.cos(a), math.sin(a)
        _plate(TX + x, TY + y, t, .165)
        for d, kind in ((-.235, "fork"), (.235, "knife")):
            _cutlery(TX + x + c * d, TY + y + s * d, t, kind, a)
    chair = sc.load("painted_wooden_chair_01", ["painted_wooden_chair_01"])[0]
    for x, y, a in (((-1.9, .7, 1.2), (2.25, .9, -1.1)) if ask else ((-.78, 1.30, 0), (.78, 1.30, 0), (-1.75, .1, 1.45), (1.80, .1, -1.45))):
        sc.put(chair, (TX + x, TY + y, 0), (0, 0, a), CK)
    LX, LY = (TX + .98, TY + .30) if ask else (TX + .12, TY + .42)
    for q in sc.load("vintage_oil_lamp", ["vintage_oil_lamp", "vintage_oil_lamp_glass"]):
        sc.put(q, (LX, LY, t), (0, 0, .4), .92)
    sc.fire(ctx, [(LX, LY, t + .435, .085)], 5, .8, 0, 1.4)
    hl._glowlamp(ctx, (LX, LY - .10, t + .66), 34, .10, 2, (1, .66, .34), .05)
    wh = st.surface("enamel", (.62, .62, .58), (.80, .80, .76), (.2, .35), 5, .05)
    J = (TX - .98, TY + .30, t) if ask else (TX - .28, TY + .44, t)
    st.lathe("jug", [(0, 0), (.075, 0), (.098, .05), (.092, .14), (.060, .21), (.066, .255), (.060, .255), (.054, .21), (.084, .13), (0, .02)], wh, 48).location = J
    st.tube("jughandle", [(J[0] - .060, J[1], J[2] + .22), (J[0] - .125, J[1], J[2] + .19), (J[0] - .125, J[1], J[2] + .11), (J[0] - .090, J[1], J[2] + .07)], .010, wh)
    q = st.light("AREA", (WX - .4, Y + .5, WZ + .5), (TX, TY, .9), 230, (1, .60, .34), 1.0)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.0, -4.2, 4.0), (TX, TY, 1.0), 170, (1, .82, .60), 2.2).visible_glossy = False
    st.light("AREA", (3.8, -3.6, 3.6), (TX, TY + 1, 1.2), 110, (.62, .74, 1), 2.4).visible_glossy = False
    if ask:
        st.camera((.05, -5.6, 2.35), (.15, .2, 1.62), ctx.move, ctx.amount, F, 34, (TX, TY, TZ), 6)
    else:
        _view(ctx, lambda u: ((TX - .50 + .70 * u, TY - 3.75 + .70 * u, 2.55 - .16 * u), (TX, TY + .30, 1.26)), 32, 6.3)
        st.FRAMING["hero"] = (TX, TY, TZ + .05)
    st.grade((.085, .060, .042), 9, 40, .05, .5, 1.05, .62)


# ---------------------------------------------------------------- the barn at night
def mike_barn(ctx):
    """Inside the barn at night. Mike settles on a bale and tucks his neck under his wing to sleep, the way he always had; the hens doze on their perch."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(30)
    dur = F / fps
    st.world_color((.016, .022, .040), .8)
    Y = 3.4
    old, post = _boards("barnboards", (.60, .44, .32), .72, .55, True), _wood("barnpost", (.74, .54, .38), .55)
    for i in range(38):                                       # upright boards with gaps the moon comes through
        st.box("wallboard", (.262, .05, 6.4), (-4.6 + .28 * i, Y + r.uniform(-.012, .012), 3.0), old, .008, (0, r.uniform(-.004, .004), 0))
    for z in (1.0, 2.9):
        st.box("girt", (11, .15, .17), (.5, Y - .10, z), post, .02)
    for x in (-2.35, 1.95):
        st.box("barnpost", (.24, .24, 6), (x, Y - .30, 3.0), post, .03)
        st.box("knee", (.13, .14, 1.35), (x + .42, Y - .30, 3.55), post, .02, (0, .78, 0))
    for i in range(5):
        st.tube("rafter", [(-6, Y - .5 - 1.5 * i, 4.55), (1, Y - .5 - 1.5 * i, 4.50), (8, Y - .5 - 1.5 * i, 4.55)], .12, post)
    st.box("loft", (13, 10, .06), (.5, -1.2, 4.72), old, 0)
    h = lambda x, y: .030 * st.fbm(x, y, 1.0, 5, 3) + .010 * st.fbm(x, y, .3, 3, 6)
    st.terrain("barnfloor", 18, 320, h, ly._mud("barnearth", None, .85, (1.0, .78, .56)), (.6, -2.0))
    der._hay(r, [(r.uniform(-3.4, 4.0), r.uniform(-2.4, 2.8), .8, 300) for _ in range(13)], h)
    BX, BY, k = .30, .55, 1.42
    for x, y, z, a in ((BX, BY, 0, .10), (BX + 1.45, BY + .75, 0, -.22), (BX - 1.45, BY + 1.05, 0, .25), (BX + 1.62, BY + 1.0, .62, .12), (BX + 2.85, BY + 1.35, 0, .05), (BX + 2.9, BY + 1.35, .62, -.1), (BX - 2.7, BY + 1.5, 0, -.12)):
        _bale(r, (x, y, h(x, y) - .03 + z), a, k)
    top = .625 + h(BX, BY) - .03
    der._hay(r, [(BX, BY - .05, .28, 420)], lambda x, y: top)
    tuck = lambda t: st.smooth((t - .30 * dur) / (.34 * dur))
    def act(t):
        u = tuck(t)
        return {"sit": 1.0, "neck": (-1.35 * u, 2.05 * u, .55 * u), "wing": (0, .50 * math.sin(math.pi * min(1, u * 1.02)) + .20 * u), "plump": 1.04 + .018 * math.sin(t * 2.2)}
    _mike(ctx, 1.75, lambda t: (BX - .05, BY - .02, top - .045 * 1.75, .95, 0), act, 4, 1.35)
    st.tube("perch", [(-3.4, 2.35, 2.22), (-1.2, 2.33, 2.20), (1.2, 2.35, 2.23)], .045, post)
    for x in (-3.0, .95):
        st.box("perchpost", (.09, .09, 2.3), (x, 2.42, 1.15), post, .01)
    for i, (x, q) in enumerate(((-2.0, .5), (-1.25, -.3), (-.45, .2), (.35, -.5))):
        der._hen(ctx, (x, 2.33, 2.17), q, 1.15, i, False)
    ly._lantern(ctx, (BX - 1.15, BY + .72, .60 + h(BX, BY)), .5, 2.3, 26, 3, .12)
    lad = sc.load("wooden_ladder", ["wooden_ladder_supports", "wooden_ladder_steps"])
    for q in lad:
        sc.put(q, (3.35, 2.4, 1.1 * 1.35), (0, 0, 2.0), 1.35)
    b = sc.load("wooden_bucket_01", ["wooden_bucket_01", "wooden_bucket_01_handle"])
    for q in b:
        sc.put(q, (-1.05, -.55, h(-1.05, -.55) + (.32 * 1.15 if q.name.endswith("handle") else 0)), (0, 0, .4), 1.15)
    for i, (x, z) in enumerate(((-1.6, 4.0), (-.6, 4.15), (.9, 4.05))):
        ly._beam((x + .5, Y - .1, z), (x - .9, .5, .1), .05, .20, (.55, .72, 1), .060)
    st.light("AREA", (2.4, 2.9, 3.6), (BX, BY, .9), 70, (.50, .68, 1), .8).visible_glossy = False
    q = st.light("AREA", (-2.0, -2.6, 2.3), (BX, BY, .9), 90, (1, .70, .44), 1.0)
    q.visible_glossy = False
    st.light("AREA", (3.2, -3.4, 3.0), (BX, BY, .9), 46, (.46, .62, 1), 2.0).visible_glossy = False
    st.motes(120, ((-2.5, 3), (-1, 2.8), (.3, 3.8)), .006, st.glow("barndust", (.8, .86, 1), 1.4), F, (.02, 0, -.03), 5)
    _view(ctx, lambda u: ((BX - .45 + .35 * u, BY - 4.6 + .75 * u, 1.62 - .10 * u), (BX - .02, BY + .3, 1.14)), 34, 4.5)
    st.FRAMING["hero"] = (BX - .1, BY, top + .42)
    st.grade((.022, .030, .050), 8, 36, .14, .5, 1.1, .60)


# ---------------------------------------------------------------- the scale
def mike_scale(ctx):
    """Outside the barn, a farm scale with a big dial. A glass eyedropper lets drops fall into the tuft on Mike's neck, and he grows plumper while the needle climbs from 2.5 to almost 8 pounds."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(8)
    dur = F / fps
    keep = lambda x, y: not (-2.6 < x < 3.4 and -3.6 < y < 2.0)
    h = _yard(ctx, r, keep, "desert", (-6.6, -4.8, 4.8), (-3.9, 12.0, .34))
    X, Y = .10, .20
    st.box("crateboard", (2.2, 1.35, .07), (X + .1, Y, .74), _wood("benchwood", (.92, .70, .50), .78), .012)
    for sx in (-1, 1):
        for sy in (-1, 1):
            st.box("benchleg", (.13, .13, .72), (X + .1 + sx * .95, Y + sy * .52, .36), _wood("benchwood"), .015)
    st.box("benchrail", (1.9, .05, .15), (X + .1, Y - .56, .60), _wood("benchwood"), .01)
    z0 = .775
    green = hl._metal("scalegreen", (.30, .52, .40), 1.25, .7, shine=.25)
    steel = st.surface("scalesteel", (.34, .34, .33), (.60, .59, .56), (.22, .4), 5, .08, metallic=1)
    DX, DZ = X + .62, z0 + 1.02
    st.box("scalefoot", (1.55, .74, .16), (X + .12, Y, z0 + .08), green, .05)
    st.lathe("scalepan", [(0, 0), (.43, 0), (.46, .02), (.45, .035), (.42, .022), (0, .022)], steel, 72).location = (X - .22, Y - .02, z0 + .20)
    st.tube("panpost", [(X - .22, Y - .02, z0 + .12), (X - .22, Y - .02, z0 + .17), (X - .22, Y - .02, z0 + .21)], .07, steel)
    st.box("dialneck", (.26, .18, .62), (DX, Y + .14, z0 + .44), green, .04)
    d = st.lathe("dialcase", [(0, -.11), (.40, -.11), (.445, -.07), (.445, .05), (.415, .085), (.395, .07), (.395, .045), (0, .045)], green, 96)
    d.location, d.rotation_euler = (DX, Y + .10, DZ), (math.pi / 2, 0, 0)
    yf = Y + .10 - .050
    f = st.lathe("dialface", [(0, 0), (.394, 0)], _get("dialpaper", (.70, .64, .50), (.86, .81, .68), (.6, .8), 3, .05), 96)
    f.location, f.rotation_euler = (DX, yf, DZ), (math.pi / 2, 0, 0)
    ink, red = st.surface("dialink", (.02, .018, .015), (.05, .045, .04), (.6, .8)), st.surface("dialred", (.45, .025, .015), (.62, .05, .03), (.35, .5))
    ang = lambda lb: math.radians(225 - 27 * lb)
    for i in range(41):
        a, big = ang(i / 4), i % 4 == 0
        q = .345 if big else .358
        st.box("tick", (.036 if big else .018, .003, .008 if big else .004), (DX + q * math.cos(a), yf - .003, DZ + q * math.sin(a)), ink, 0, (0, -a, 0))
        if big:
            wow._text(str(i // 4), .078, ink, (DX + .275 * math.cos(a), yf - .004, DZ + .275 * math.sin(a)), extrude=.001).data.offset = 0
    wow._text("POUNDS", .052, ink, (DX, yf - .004, DZ - .17), extrude=.001).data.offset = 0
    H = st.empty("needle", (DX, yf - .014, DZ))
    st.mesh_obj("hand", [(-.05, 0, -.016), (-.05, 0, .016), (.10, 0, .011), (.335, 0, 0), (.10, 0, -.011)], [(0, 1, 2, 3, 4)], red, False, H)
    o = st.lathe("hub", [(0, .012), (.026, .010), (.030, 0)], steel, 30, H)
    o.rotation_euler = (math.pi / 2, 0, 0)
    grow = lambda t: st.smooth((t - .30 * dur) / (.45 * dur))
    for fr in range(F + 2):
        t = fr / fps
        lb = 2.5 + 5.3 * grow(t) + .10 * math.sin(t * 9) * math.exp(-((t - .5 * dur) / (.3 * dur)) ** 2) + .03 * math.sin(t * 7)
        H.rotation_euler = (0, -ang(lb), 0)
        H.keyframe_insert("rotation_euler", frame=fr)
    k, zp = 1.55, z0 + .228
    MX, MY, yaw = X - .20, Y - .02, .72
    size = lambda t: .80 + .42 * grow(t)
    hop = lambda t: .30 * max(0, 1 - abs(t - .80 * dur) / .4)
    _mike(ctx, k, lambda t: (MX, MY, zp, yaw, 0), lambda t: {"plump": size(t), "neck": (-.10, 0, 0), "flap": hop(t)}, 5, 1.35)
    # the eyedropper comes in from above; its drops fall on the tuft
    m, n, b = st.material("dropperglass")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Transmission Weight"].default_value, b.inputs["IOR"].default_value = (.93, .97, 1, 1), .03, .0, 1.25
    b.inputs["Alpha"].default_value = .22
    D = st.empty("dropper", (0, 0, 0))
    st.lathe("droptube", [(.013, 0), (.015, .06), (.052, .13), (.054, .60), (.048, .60), (.047, .135), (.009, .06), (.009, 0)], m, 48, D)
    milk = _get("milkmix", (.78, .70, .54), (.88, .82, .68), (.2, .35), 5, .05)
    st.lathe("dropfill", [(0, .06), (.008, .06), (.044, .14), (.045, .46), (0, .46)], milk, 40, D)
    st.lathe("dropbulb", [(.050, 0.57), (.074, 0.58), (.076, 0.63), (.058, 0.65), (.066, 0.69), (.100, 0.75), (.112, 0.82), (.106, 0.89), (.076, 0.95), (.030, 0.975), (0, 0.98)], st.surface("rubber", (.018, .017, .016), (.034, .032, .030), (.45, .65), 5, .1), 48, D)
    d2 = Vector((math.sin(yaw), -math.cos(yaw)))
    tx, ty = MX + d2.x * .165 * k, MY + d2.y * .165 * k
    tz = zp + k * .66
    for fr in range(F + 2):
        t = fr / fps
        come = st.smooth(t / .7)
        D.location = (tx + .07, ty, tz + .16 + .55 * (1 - come) + .015 * math.sin(t * 3))
        D.rotation_euler = (.10, .42 + .05 * math.sin(t * 2), 0)
        D.keyframe_insert("location", frame=fr)
        D.keyframe_insert("rotation_euler", frame=fr)
    for i in range(int(dur / .55)):
        o, t0 = dr.ball("milkdrop", .017, milk, (0, 0, -9), None, 1.35, 14), .75 + i * .55
        for fr in range(F + 2):
            t = fr / fps - t0
            z = tz + .15 - 2.2 * t * t if 0 <= t < .30 else -9
            o.location = (tx + .07 - .10 * max(0, t), ty, z)
            o.keyframe_insert("location", frame=fr)
        for c in dr_curves(o):
            for p in c.keyframe_points:
                p.interpolation = "CONSTANT"
    for q in sc.load("wooden_bucket_01", ["wooden_bucket_01", "wooden_bucket_01_handle"]):
        sc.put(q, (X - .92, Y + .30, z0 + (.32 if q.name.endswith("handle") else 0)), (0, 0, .9), 1.0)
    _bale(r, (2.1, 1.9, h(2.1, 1.9)), .3, 1.35)
    _bale(r, (-1.9, 2.3, h(-1.9, 2.3)), -.25, 1.35)
    der._hen(ctx, (2.2, .9, h(2.2, .9)), -1.0, 1.35, 0, True)
    der._hen(ctx, (1.9, 1.85, .60 + h(2.1, 1.9)), .5, 1.3, 2, True)
    st.light("AREA", (3.0, -4.4, 3.4), (X, Y, 1.4), 150, (.82, .90, 1), 2.6).visible_glossy = False
    _view(ctx, lambda u: ((X + .55 - .25 * u, Y - 5.0 + .55 * u, 1.95 - .05 * u), (X + .13, Y, 1.42)), 36, 5.6)
    st.FRAMING["hero"] = (X + .20, Y, z0 + .80)
    sc.finish("desert", .5, .08)


def dr_curves(o):
    """Every animation curve of an object."""
    a = o.animation_data and o.animation_data.action
    return list(a.fcurves) if a else []


# ---------------------------------------------------------------- the show
def _velvet():
    m, n, b = st.material("stagevelvet")
    c, r, d = sc.photo(n, "velour_velvet", .9)
    g = n.add("ShaderNodeHueSaturation", {"Saturation": 0, "Value": 1.5, "Color": c}).outputs[0]
    n.link(sc._mul(n, g, (.46, .016, .020)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Sheen Weight"].default_value, b.inputs["Sheen Roughness"].default_value = .8, .9, .35
    b.inputs["Sheen Tint"].default_value = (1, .30, .26, 1)
    n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": .4, "Distance": .005}).outputs[0], b.inputs["Normal"])
    return m


def _bulbs(ctx, pts, seed=0, size=.040):
    """Fairground bulbs that chase each other round a sign."""
    on, sock = st.glow("bulbwarm", (1, .66, .28), 9), st.surface("bulbsocket", (.05, .035, .02), (.12, .08, .05), (.4, .6), 5, .1)
    for i, p in enumerate(pts):
        o = dr.ball("bulb", size, on, p, None, 1.15, 12)
        dr.ball("socket", size * .8, sock, (p[0], p[1] + size, p[2]), None, 1, 10)
        for f in range(0, ctx.frames + 4, 4):
            s = 1.0 if (i + f // 8 + seed) % 3 else .72
            o.scale = (s, s, s * 1.15)
            o.keyframe_insert("scale", frame=f)


def mike_stage(ctx):
    """A small sideshow stage in 1945: red velvet, bulbs, a painted sign and Mike marching through the spotlight."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(25)
    dur = F / fps
    st.world_color((.020, .014, .016), .5)
    Y, Z = 2.6, .55
    vel = _velvet()
    x, z = np.meshgrid(np.linspace(-4.4, 4.8, 900), np.linspace(Z - .02, 5.6, 120))
    fold = .16 * np.sin(x * 8.5 + .8 * np.sin(x * 1.9)) + .05 * np.sin(x * 21 + 1) + .02 * sc.waves(x, z, 4, 12, .6, 5)
    sc.grid("backcurtain", np.stack([x, Y + fold * (.7 + .3 * (z / 5)), z], -1), None, vel)
    for s in (-1, 1):                                         # side curtains, tied back
        a, u = np.meshgrid(np.linspace(0, 1, 320), np.linspace(0, 1, 130))
        w = 1.05 - .62 * np.exp(-((u - .56) / .20) ** 2) + .10 * u
        X = .2 + s * (3.05 - w * a)
        sc.grid("sidecurtain", np.stack([X, .35 + .15 * np.sin(a * 34) * (.45 + .55 * w), 5.4 - (5.4 - Z) * u], -1), None, vel)
        st.tube("tieback", [(.2 + s * 3.1, .12, 2.74), (.2 + s * 2.82, .10, 2.64), (.2 + s * 2.55, .20, 2.72)], .035, st.surface("goldrope", (.42, .24, .05), (.80, .52, .16), (.4, .6), 30, .5))
    a, u = np.meshgrid(np.linspace(0, 1, 700), np.linspace(0, 1, 60))   # the short curtain across the top
    X = -3.2 + 6.8 * a
    drop = .62 + .26 * np.abs(np.sin(a * math.pi * 5)) ** .8
    sc.grid("pelmet", np.stack([X, .10 + .07 * np.sin(X * 17), 4.95 - drop * u], -1), None, vel)
    n_ = 90
    st.tube("fringe", [(-3.2 + 6.8 * q / n_, .06, 4.95 - (.62 + .26 * abs(math.sin(q / n_ * math.pi * 5)) ** .8)) for q in range(n_ + 1)], .035, st.surface("goldrope", (.42, .24, .05), (.80, .52, .16), (.4, .6), 30, .5))
    floor = _wood("stageboards", (.92, .62, .40), .85, .62)
    st.box("stage", (8.2, 5.4, .10), (.2, 1.0, Z - .05), floor, .01)
    front = _boards("stagefront", (.36, .050, .036), .9, .6, True)
    st.box("stagefront", (8.2, .06, Z), (.2, -1.68, Z / 2 - .05), front, .01)
    st.box("stagelip", (8.3, .10, .10), (.2, -1.70, Z - .03), _boards("liptrim", (.82, .56, .20), 1.0, .6), .01)
    st.box("ground", (20, 14, .1), (0, -5, -.06), ly._mud("fairdirt", None, .8, (1.0, .78, .58)), 0)
    _bulbs(ctx, [(-3.2 + .34 * i, -1.79, Z - .20) for i in range(21)], 1, .034)
    # the sign
    SX, SZ, W, H = .20, 3.42, 3.15, 1.12
    st.box("showsign", (W, .09, H), (SX, 1.55, SZ), _get("signcream", (.60, .47, .28), (.82, .70, .47), (.55, .8), 5, .25, 30), .02)
    for bx, bz, sx, sz in ((0, H / 2, W + .16, .11), (0, -H / 2, W + .16, .11), (-W / 2, 0, .11, H), (W / 2, 0, .11, H)):
        st.box("signframe", (sx, .13, sz), (SX + bx, 1.53, SZ + bz), _boards("signred", (.52, .040, .030), 1.0, .6), .01)
    red, ink = st.surface("signpaint", (.44, .025, .018), (.60, .055, .035), (.5, .75), 14, .2), st.surface("signdark", (.020, .022, .035), (.050, .050, .070), (.5, .75), 14, .2)
    wow._text("MIRACLE MIKE", .375, red, (SX, 1.50, SZ + .20), extrude=.004).data.offset = 0
    wow._text("THE HEADLESS WONDER", .185, ink, (SX, 1.50, SZ - .23), extrude=.003).data.offset = 0
    pts = [(SX - W / 2 + W * i / 12, 1.44, SZ + s * H / 2) for s in (1, -1) for i in range(13)] + [(SX + s * W / 2, 1.44, SZ - H / 2 + H * i / 5) for s in (-1, 1) for i in range(1, 5)]
    _bulbs(ctx, pts, 0, .042)
    for s in (-1, 1):
        st.tube("signchain", [(SX + s * 1.3, 1.55, SZ + H / 2), (SX + s * 1.3, 1.55, 4.8), (SX + s * 1.3, 1.55, 5.5)], .014, st.surface("chainiron", (.05, .05, .05), (.12, .12, .12), (.4, .6), 9, .2, metallic=1))
    # tickets, 25 cents
    T = st.empty("ticketboard", (-1.12, -.62, Z))
    T.rotation_euler = (-.10, 0, .24)
    st.box("easelboard", (.80, .05, .98), (0, 0, .66), _get("signcream"), .015, parent=T)
    for s in (-1, 1):
        st.box("easelleg", (.055, .06, 1.25), (s * .37, .05, .60), _wood("easelwood", (.62, .42, .26), .6), .008, parent=T)
    for t, s, dz, m in (("SEE HIM", .135, .98, ink), ("ALIVE!", .175, .79, red), ("25¢", .33, .47, red)):
        wow._text(t, s, m, (0, -.030, dz), parent=T, extrude=.002).data.offset = 0
    # the star
    v, yaw = .46, 1.02
    d = Vector((math.sin(yaw), -math.cos(yaw)))
    go = lambda t: Vector((-.55, .62)) + d * v * t
    _mike(ctx, 1.95, lambda t: (*go(t), Z, yaw, v), lambda t: {"flap": .85 * max(0, 1 - abs(t - .52 * dur) / .75)}, 6, 1.35)
    for i, (x, c) in enumerate(((-2.6, (1, .82, .58)), (2.9, (1, .88, .70)))):
        q = st.light("SPOT", (x, -4.6, 5.4), (.35, .35, Z + .4), 2300, c, .12, .30, .35)
        q.visible_camera = False
        ly._beam((x * .92, -1.0 - 2.0, 4.6), (.35, .35, Z + .1), .10, .62, c, .035)
    for x in (-1.9, 2.3):
        st.light("AREA", (x, -.3, 4.7), (x * .8, Y, 2.4), 24, (1, .50, .38), 1.0).visible_glossy = False
    st.light("AREA", (.2, .45, 4.25), (SX, 1.6, SZ), 60, (1, .84, .62), 1.2).visible_glossy = False
    st.light("AREA", (-3.4, -4.4, 2.6), (.2, .3, 1), 55, (.60, .70, 1), 2.4).visible_glossy = False
    st.motes(120, ((-2.5, 3), (-2, 2.4), (.8, 4.4)), .006, st.glow("stagedust", (1, .84, .62), 1.6), F, (.03, 0, -.03), 5)
    _view(ctx, lambda u: ((.45 - .40 * u, -7.0 + .60 * u, 1.75), (.14 + .10 * u, .8, 2.00)), 32, 5.6)
    st.FRAMING["hero"] = (.55, .2, Z + .62)
    st.grade((.050, .024, .022), 9, 40, .10, .55, 1.0, .30)


# ---------------------------------------------------------------- the motel
def _neon(name, col, k=9.0):
    return st.glow(name, col, k)


def _letters(word, x, y, z, s, mat, back, gap=.18):
    """Neon tube letters."""
    G = {"M": [[(0, 0), (0, 1), (.38, .42), (.76, 1), (.76, 0)]], "O": [[(.36 + .36 * math.cos(q * TAU / 24), .5 + .5 * math.sin(q * TAU / 24)) for q in range(25)]],
         "T": [[(0, 1), (.70, 1)], [(.35, 1), (.35, 0)]], "E": [[(.58, 1), (0, 1), (0, 0), (.58, 0)], [(0, .52), (.48, .52)]], "L": [[(0, 1), (0, 0), (.56, 0)]]}
    w = {"M": .76, "O": .72, "T": .70, "E": .58, "L": .56}
    total = sum(w[c] for c in word) + gap * (len(word) - 1)
    at = x - total * s / 2
    for c in word:
        for line in G[c]:
            P = [Vector((at + a * s, y, z + b * s)) for a, b in line]
            if len(P) < 20:
                Q = []
                for a, b in zip(P, P[1:]):
                    Q += [a + (b - a) * u for u in (.0, .04, .5, .96)]
                P = Q + [P[-1]]
            st.tube("neontube", [tuple(p) for p in P], .024 * s / .5, mat)
        at += (w[c] + gap) * s


def _saguaro(r, x, y, z, H, arms):
    m = _get("saguaro", (.035, .060, .030), (.095, .130, .065), (.7, .9), 6, .5)
    def limb(pts, R):
        P = [Vector(p) for p in pts]
        N, K = 60, 44
        Q = []
        for j in range(K):                                    # smooth along the points
            u = j / (K - 1) * (len(P) - 1)
            i = min(len(P) - 2, int(u))
            Q.append(P[i].lerp(P[i + 1], st.smooth(u - i) if len(P) > 2 else u - i))
        V = np.zeros((K, N + 1, 3))
        for j, p in enumerate(Q):
            t = (Q[min(K - 1, j + 1)] - Q[max(0, j - 1)]).normalized()
            s = t.cross(Vector((0, 1, 0))).normalized()
            n = s.cross(t)
            cap = math.sqrt(max(.0, 1 - max(0, (j / (K - 1) - .93) / .07) ** 2))
            for i in range(N + 1):
                a = TAU * i / N
                q = R * cap * (1 + .11 * abs(math.sin(a * 7.5)) - .05)
                V[j, i] = p + (s * math.cos(a) + n * math.sin(a)) * q
        sc.grid("cactus", V, None, m)
    limb([(x, y, z - .1), (x + .02, y, z + H * .5), (x, y, z + H)], .19)
    for s, h, L in arms:
        limb([(x, y, z + h), (x + s * .34, y, z + h + .02), (x + s * .52, y, z + h + .22), (x + s * .54, y, z + h + L)], .125)


def mike_motel(ctx):
    """A roadside motel in the Arizona desert, late at night. One window is lit under a buzzing neon sign. Then its lamp goes out."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1947)
    sc.mood("stars", (0, 4, 1), (-6, -5, 7), 1.0, .7)
    h = lambda x, y: .5 * st.fbm(x, y, 7, 5, 3) * st.smooth((abs(y - 1) - 7) / 6) + .02 * st.fbm(x, y, .6, 4, 2) * st.smooth((abs(y + 1) - 3.4) / 1.5)
    st.terrain("motelsand", 110, 460, h, hl._desert("motelground", tone=(1.0, .80, .62), val=.9), (0, 40))
    stones._range((.95, .74, .66), .75, 74, 11, 4)
    m, n, b = st.material("lot")
    c, q, d = sc.photo(n, "asphalt_02", .30)
    n.link(sc._mul(n, c, (.62, .60, .60)), b.inputs["Base Color"])
    n.link(q, b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": .8, "Distance": .02}).outputs[0], b.inputs["Normal"])
    st.box("parking", (22, 7.0, .06), (1, -.4, .012), m, .01)
    m, n, b = st.material("stucco")
    c, q, d = sc.photo(n, "white_stucco", .55)
    pos = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Position"]}).outputs[2]
    foot = sc._ramp(n, pos, .1, .9, .62, 1)
    n.link(sc._mul(n, sc._mix(n, foot, sc._mul(n, c, (.62, .54, .46)), c), (1.5, 1.12, .86)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .92
    n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": .8, "Distance": .02}).outputs[0], b.inputs["Normal"])
    stucco = m
    Y = 5.2
    st.box("innwall", (13, 3.4, 2.75), (2.0, Y + 1.7, 1.38), stucco, .05)
    wood, trim = _wood("motelbeam", (.60, .42, .30), .5), _boards("moteltrim", (.30, .52, .50), .9, .6)
    st.box("inneave", (13.6, 1.7, .10), (2.0, Y - .55, 2.62), wood, .01, (.05, 0, 0))
    for i in range(24):
        st.tube("viga", [(-4.0 + .55 * i, Y - 1.35, 2.52), (-4.0 + .55 * i, Y - .6, 2.54), (-4.0 + .55 * i, Y + .1, 2.56)], .055, wood)
    st.box("parapet", (13.2, .30, .40), (2.0, Y + .10, 2.92), stucco, .06)
    for x in (-2.9, .2, 3.3, 6.4):
        st.box("porchpost", (.13, .13, 2.55), (x + .02, Y - 1.25, 1.27), wood, .015)
    st.box("walkway", (13, 1.6, .12), (2.0, Y - .70, .08), _get("concrete", (.20, .18, .16), (.36, .33, .30), (.85, .97), 6, .5), .02)
    lit, OUT = .55, []
    amber = st.glow("roomlamp", (1, .60, .26), 3.4)
    for j, x in enumerate((-1.55, 1.55, 4.65)):
        st.box("inndoor", (.92, .07, 2.02), (x - .72, Y - .02, 1.14), trim, .01)
        st.box("doorframe", (1.08, .05, 2.14), (x - .72, Y + .01, 1.18), wood, .01)
        dr.ball("doorknob", .035, st.surface("knob", (.35, .24, .10), (.6, .42, .2), (.2, .3), 4, 0, metallic=1), (x - .38, Y - .08, 1.08), None, 1, 12)
        wow._text(str(j + 5), .17, st.surface("roomno", (.62, .52, .34), (.8, .7, .5), (.4, .5)), (x - .72, Y - .062, 1.80), extrude=.004).data.offset = 0
        pane = amber if j == 1 else stones._pane("motelpane", .25)
        w = st.box("roompane", (.96, .02, .92), (x + .42, Y - .01, 1.50), pane, 0)
        for bx, bz, sx, sz in ((0, .50, 1.14, .09), (0, -.50, 1.2, .10), (-.52, 0, .09, 1.0), (.52, 0, .09, 1.0), (0, 0, .045, .94)):
            st.box("roomframe", (sx, .09, sz), (x + .42 + bx, Y - .05, 1.50 + bz), trim, .008)
        if j == 1:
            glowing = st.glow("litcurtain", (1, .42, .14), 1.1)
            for s in (-1, 1):                                 # curtains, half drawn
                a, u = np.meshgrid(np.linspace(0, 1, 60), np.linspace(0, 1, 20))
                sc.grid("roomcurtain", np.stack([x + .42 + s * (.47 - .24 * a), Y - .035 + .010 * np.sin(a * 22), 1.95 - .90 * u], -1), None, glowing)
            q = st.light("AREA", (x + .42, Y - .10, 1.5), (x + .30, Y - 3.0, 0), 60, (1, .60, .28), .8)
            q.visible_camera = q.visible_glossy = False
            OUT.append(q)
    for name in ("roomlamp", "litcurtain"):                   # the lamp goes out
        e = bpy.data.materials[name].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        full, cut = e.default_value, int(F * lit)
        for f, k in ((0, 1), (cut, 1), (cut + 5, .012)):
            e.default_value = full * k
            e.keyframe_insert("default_value", frame=f)
    for q in OUT:
        full, cut = q.data.energy, int(F * lit)
        for f, k in ((0, 1), (cut, 1), (cut + 5, 0)):
            q.data.energy = full * k
            q.data.keyframe_insert("energy", frame=f)
    q = st.light("AREA", (1.6, Y - 2.4, 2.35), (1.6, Y, 1.2), 34, (.72, .78, 1), 3.2)
    q.visible_camera = q.visible_glossy = False
    # the sign by the road
    SX, SY = -.50, 1.9
    pole = hl._metal("signpole", (.45, .46, .48), .8, .5, shine=.5)
    for s in (-.55, .55):
        st.tube("signpole", [(SX + s, SY + .12, -.1), (SX + s, SY + .12, 2.4), (SX + s, SY + .12, 5.0)], .060, pole)
    st.box("neonboard", (2.35, .16, 1.02), (SX, SY, 4.35), hl._metal("neonback", (.10, .22, .24), .8, .7, shine=.2), .05)
    pink, aqua = _neon("neonpink", (1, .13, .16), 13), _neon("neonaqua", (.10, .85, .80), 8)
    _letters("MOTEL", SX, SY - .13, 4.10, .50, pink, None)
    ring = [(SX + 1.13 * max(-1, min(1, 1.35 * math.cos(a))), SY - .11, 4.35 + .44 * max(-1, min(1, 1.35 * math.sin(a)))) for a in (TAU * i / 64 for i in range(65))]
    st.tube("neonborder", ring, .016, aqua)
    st.box("vacancy", (1.45, .10, .34), (SX, SY, 3.55), bpy.data.materials["neonback"], .03)
    wow._text("VACANCY", .20, aqua, (SX, SY - .062, 3.55), extrude=.004).data.offset = 0
    for x, z, col, e in ((SX, 4.3, (1, .20, .22), 80), (SX, 3.6, (.2, .9, .85), 14)):
        q = st.light("AREA", (x, SY - .5, z), (x + .8, -1.0, 0), e, col, 1.0)
        q.visible_camera = q.visible_glossy = False
    _saguaro(r, 5.6, 2.6, h(5.6, 2.6), 3.3, ((-1, 1.25, .95), (1, 1.60, .85)))
    _saguaro(r, -4.6, 6.5, h(-4.6, 6.5), 3.9, ((1, 1.7, 1.0), (-1, 1.4, 1.3)))
    _saguaro(r, 9.8, 15, h(9.8, 15), 4.6, ((-1, 1.9, 1.4), (1, 2.3, 1.1)))
    keep = lambda x, y: abs(y + .4) > 3.8 and not (-5 < x < 9 and 3 < y < 9)
    hl._scrub(r, h, 90, ((-10, 12), (-6, 22)), keep, (.5, 1.4))
    hl._stones(r, h, 200, ((-9, 11), (-6, 14)), keep, (.2, 1.2), (1.0, .80, .64), .6)
    st.light("AREA", (4.5, -5.0, 5.5), (1.6, Y, 1.2), 330, (.50, .64, 1), 3).visible_glossy = False
    _view(ctx, lambda u: ((.85 + .15 * u, -6.6 + 1.0 * u, 1.75), (.92 + .22 * u, 4.0, 2.42 - .16 * u)), 27, 8.0)
    st.FRAMING["hero"] = (1.75, Y, 1.5)
    sc.finish("stars", .5, .10)


ALL = (mike_yard, mike_table, mike_barn, mike_scale, mike_stage, mike_motel)
SUN, LAMP = ((1, .78, .52), (1, .74, .46), .7), ((1, .84, .62), (.60, .74, 1), .85)
_O = dict(scale=.80, yaw=18, outfit="none", calm=.35)
SETS = {
    "mike_yard": dict(_O, at=(-1.35, -2.35, None), hero=(1.0, -.75, .65), look=(1.0, -.75, .7), act="amazed", cam=((-.4, -8.0, 2.0), (.35, 1.4, 1.35), 31), front=dict(at=(-1.30, -2.35, None), yaw=10), light=SUN),
    "mike_table": dict(_O, at=(.15, .72, .76), hero=(.15, -.45, 1.05), look=(.15, -.5, 1.0), act="lean_in", cam=((.05, -4.6, 2.45), (.15, .2, 1.56), 34), front=dict(at=(.15, .72, .76), yaw=0), light=LAMP),
    "mike_barn": dict(_O, at=(-1.3, -1.6, None), hero=(.2, .55, 1.05), look=(.3, .55, 1.0), act="lean_in", cam=((-.3, -6.6, 1.9), (.25, .8, 1.35), 31), front=dict(at=(-1.1, -2.2, None), yaw=0), light=((.62, .76, 1), (.55, .72, 1), .5)),
    "mike_scale": dict(_O, at=(-1.35, -1.9, None), hero=(.4, .2, 1.6), look=(0, .2, 1.4), act="amazed", cam=((-.2, -7.0, 2.1), (.15, .4, 1.5), 32), front=dict(at=(-1.2, -2.4, None), yaw=0), light=SUN),
    "mike_stage": dict(_O, at=(-1.25, -3.0, None), hero=(.5, .4, 1.2), look=(.5, .4, 1.3), act="celebrate", cam=((-.1, -8.4, 2.1), (.2, .8, 2.0), 31), front=dict(at=(-1.0, -3.4, None), yaw=0), light=LAMP),
    "mike_motel": dict(_O, at=(-1.2, -2.4, None), hero=(1.75, 5.2, 1.5), look=(1.8, 5.0, 1.6), act="point", cam=((.3, -7.8, 2.0), (.8, 4.0, 2.5), 28), front=dict(at=(-1.0, -2.8, None), yaw=0), light=((.66, .78, 1), (1, .40, .40), .6)),
}
