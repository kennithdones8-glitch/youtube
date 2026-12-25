"""Milo, the channel's host: a small black cartoon cat who acts out each story while a narrator tells it. He never speaks; he meows now and then.

Built from code, so he looks identical in every video and carries no third-party licence.
Proportions and face follow the channel owner's own drawing: a solid black block of a head whose top corners
are his ears, a flat painted face, barrel body, stubby legs, and thick arms held up beside his head.
Faces -Y (towards the usual camera) at rest. Height is about 1.85 units before scaling.
"""
import math
import random
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

import studio as st
from studio import TAU

HIP = .22                       # height of the hip above the floor
U = .0019                       # one pixel of the reference drawing, in scene units
HEAD_Z = 1.238                  # head centre above the floor
HEAD_R = (.527, .43, .482)      # half width, depth, height without the ears
EYE = (.2166, -.124)            # eye position on the face
MOUTH = -.414
SHOULDER = (.31, .0, .535)      # arms go out from here, then bend up at the elbow
CUTOUT = [False]                # on plain white he is pure flat black, like the drawing
ASSETS = Path(__file__).parents[1] / "assets"
ART = ASSETS / "milo"        # made from the owner's artwork by scripts/milo_from_art.py
REAL = (ART / "milo_face.png").exists()
TONE = 1.22 if REAL else 1.0     # the film look lifts dark greys; this puts them back where the drawing has them
FACE = (ART if REAL else ASSETS) / "milo_face.png"  # otherwise the stand-in from scripts/draw_face.py


def _px(x, y):
    """Reference drawing (four times enlarged crop) to head space."""
    return (x - 908) * U / 4, (1150 - 490 - y / 4) * U - HEAD_Z


def _fur():
    """Flat, solid black. A whisper of sheen lets coloured rim light draw his outline in dark sets."""
    m, n, b = st.material("fur")
    b.inputs["Base Color"].default_value = (.0016, .0016, .0020, 1)
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .88, .08
    if CUTOUT[0]:
        b.inputs["Base Color"].default_value, b.inputs["Specular IOR Level"].default_value = (.0004, .0004, .0005, 1), 0
        return m
    b.inputs["Sheen Weight"].default_value, b.inputs["Sheen Roughness"].default_value = .030, .3
    return m


def _painted():
    """Black fur with the drawn face on its front, lit evenly like the drawing."""
    m = _fur()
    n, b = st.Nodes(m.node_tree), m.node_tree.nodes["Principled BSDF"]
    t = n.add("ShaderNodeTexImage", {"Vector": n.add("ShaderNodeUVMap", uv_map="face").outputs[0]}, extension="CLIP")
    t.image = bpy.data.images.load(str(FACE), check_existing=True)
    front = n.add("ShaderNodeAttribute", attribute_name="front").outputs["Fac"]
    n.link(n.add("ShaderNodeMix", {0: front, 6: (0, 0, 0, 1), 7: n.add("ShaderNodeGamma", {0: t.outputs[0], 1: TONE}).outputs[0]}, data_type="RGBA").outputs[2], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.2 if REAL else 1.35
    return m


def _flat(name, v, strength=.9):
    """Evenly lit paint, for the eyes."""
    v = v if isinstance(v, tuple) else (v, v, v)
    m = st.glow(name, v, strength)
    m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
    return m


def _plain(name, c, rough=.4, coat=0.0):
    m, _, b = st.material(name)
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    return m


def _ball(name, r, mat, loc, parent, seg=40, shape=None):
    """UV ball with optional sculpting function applied to each unit vertex."""
    rings = seg // 2
    v = [(math.sin(math.pi * i / rings) * math.cos(TAU * j / seg), math.sin(math.pi * i / rings) * math.sin(TAU * j / seg), math.cos(math.pi * i / rings)) for i in range(rings + 1) for j in range(seg)]
    f = [(i * seg + j, (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg, i * seg + (j + 1) % seg) for i in range(rings) for j in range(seg)]
    r = (r, r, r) if isinstance(r, (int, float)) else r
    pts = [Vector(p) for p in v]
    if shape:
        pts = [shape(p) for p in pts]
    o = st.mesh_obj(name, [(p.x * r[0], p.y * r[1], p.z * r[2]) for p in pts], f, mat, parent=parent)
    o.location = loc
    return o


def _boxy(p, e):
    return Vector([math.copysign(abs(c) ** e, c) for c in p])


def _outline(z):
    """Half width and depth of the head at normalised height z: straight sides, narrowing to the jaw."""
    if z >= 0:
        return 1 + .10 * z, 1.0
    z = min(.9999, -z)
    return (1 - .06 * z) * (1 - z ** 2.7) ** (1 / 2.7), (1 - z ** 7) ** (1 / 7)


def _puff(x, z):
    """How far the cheeks stand out at (x, z)."""
    return .045 * min(1, sum(math.exp(-((x - s * .069) / .095) ** 2 - ((z + .385) / .075) ** 2) for s in (-1, 1)))


def _face_y(x, z):
    """Front surface depth of the head at (x, z), so features sit exactly on the face."""
    z = max(z, -.42)  # an open mouth hangs in front of the chin
    w, d = _outline(z / HEAD_R[2])
    a = min(.97, abs(x) / (w * HEAD_R[0]))
    return -HEAD_R[1] * d * (1 - a ** 5) ** .2 - _puff(x, z)


def _head(mat, parent, seg=224):
    """Stack of rounded-square rings, closed by a top whose two side edges rise into pointed ears."""
    ring = []
    for j in range(seg):
        a = TAU * j / seg
        c, s = math.cos(a), math.sin(a)
        k = (abs(c) ** 5 + abs(s) ** 5) ** -.2
        ring.append((c * k, s * k))
    levels = [(-math.cos(math.pi / 2 * i / 60), 1.0) for i in range(1, 60)] + [(i / 40, 1.0) for i in range(0, 39)]
    levels += [(.965 + .035 * math.sin(math.pi / 2 * i / 6), .965 + .035 * math.cos(math.pi / 2 * i / 6)) for i in range(7)]
    levels += [(1.0, .965 * (1 - i / 34)) for i in range(1, 34)]
    v = []
    for z, r in levels:
        w, d = _outline(z)
        for cx, cy in ring:
            x, y = cx * r, cy * r
            top = st.smooth((z - .55) / .45)
            ear = top * abs(x) ** 2.6
            y2 = y * d * (1 - .80 * top * abs(x) ** 7)          # ears are thin at the tip
            zz = z * HEAD_R[2] + .150 * ear
            xx, yy = x * w * HEAD_R[0], y2 * HEAD_R[1]
            v.append((xx, yy - (_puff(xx, zz) if y < 0 and z < 0 else 0), zz))
    n = len(levels)
    f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n - 1) for j in range(seg)]
    v += [(0, 0, -HEAD_R[2]), (0, 0, HEAD_R[2])]
    f += [(len(v) - 2, (j + 1) % seg, j) for j in range(seg)] + [(len(v) - 1, (n - 1) * seg + j, (n - 1) * seg + (j + 1) % seg) for j in range(seg)]
    o = st.mesh_obj("skull", v, f, mat, parent=parent)
    uv = o.data.uv_layers.new(name="face")
    for lp in o.data.loops:
        x, _, z = v[lp.vertex_index]
        px, py = x * 4 / U + 908, (1150 - 490 - (z + HEAD_Z) / U) * 4
        uv.data[lp.index].uv = ((px + 250) / 2316, 1 - (py + 100) / 1236)
    front = o.data.attributes.new("front", "FLOAT", "POINT")
    for p, d in zip(v, front.data):
        d.value = 1.0 if p[1] < -.05 else 0.0
    return o


class Limb:
    """Smooth bending arm or leg: a tube through three moving points."""

    def __init__(self, name, r0, r1, mat, parent, pts):
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps, cu.resolution_u = "3D", 1.0, 6, True, 14
        s = cu.splines.new("NURBS")
        s.points.add(3)
        a, b, c = map(Vector, pts)
        for p, co, r in zip(s.points, (a, a.lerp(b, .72), b.lerp(c, .28), c), (r0, r0 * .97, (r0 + r1) / 2, r1)):
            p.co, p.radius = (*co, 1), r
        s.use_endpoint_u, s.order_u = True, 4
        cu.materials.append(mat)
        self.s, self.o = s, st.link(bpy.data.objects.new(name, cu), parent)

    def pose(self, a, b, c, f):
        for p, co in zip(self.s.points, (a, a.lerp(b, .72), b.lerp(c, .28), c)):
            p.co = (*co, 1)
            p.keyframe_insert("co", frame=f)


class Host:
    def __init__(self, outfit="none"):
        self.outfit = outfit
        fur = _fur()
        self.root = st.empty("host")
        self.hip = st.empty("hip", (0, 0, HIP), self.root)
        self.chest = st.empty("chest", (0, 0, .06), self.hip)
        self.neck = st.empty("neck", (0, 0, .46), self.chest)
        body = [(0, -.06), (.24, -.06), (.31, -.02), (.365, .06), (.395, .16), (.397, .30), (.388, .42), (.370, .53), (.33, .58), (0, .60)]
        P = [Vector((*p, 0)) for p in [body[0], *body, body[-1]]]
        curve = [q for a, b, c, d in zip(P, P[1:], P[2:], P[3:]) for q in (.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (0, .17, .33, .5, .67, .83))]
        st.lathe("body", [(max(0, q.x), q.y) for q in curve] + [body[-1]], fur, 72, self.chest).scale = (1, .82, 1)
        self.tail = st.empty("tail", (0, .27, -.06), self.chest)  # kept for the acting code; the drawing shows no tail
        self.head = st.empty("head", (0, 0, HEAD_Z - HIP - .52), self.neck)
        self.skull = _head(_painted(), self.head)
        self._art_eyes() if REAL else self._eyes()
        self._mouth()
        if outfit == "helmet":
            brass = _plain("brass", (.80, .50, .18), .25)
            brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1
            self._helmet(brass)
        # stubby arms and legs with round paws
        self.L = {}
        for s, k in ((-1, "R"), (1, "L")):
            sh, hp = Vector((s * SHOULDER[0], SHOULDER[1], SHOULDER[2])), Vector((s * .136, 0, .03))
            self.L["arm" + k] = (Limb("arm", .108, .110, fur, self.chest, (sh, sh + Vector((s * .1, 0, -.2)), sh + Vector((s * .1, -.1, -.4)))), sh, s)
            self.L["leg" + k] = (Limb("leg", .122, .122, fur, self.root, (hp + Vector((0, 0, HIP)), Vector((s * .16, 0, .2)), Vector((s * .16, 0, .1)))), hp, s)
            _ball("shoulder", .108, fur, sh, self.chest, 28)
            hand, foot = st.empty("hand" + k, parent=self.chest), st.empty("foot" + k, parent=self.root)
            _ball("paw", (.111, .111, .111), fur, (0, 0, 0), hand, 32)
            _ball("footm", (.134, .150, .120), fur, (0, -.01, .022), foot, 64, lambda p: _boxy(p, .55))
            setattr(self, "hand" + k, hand)
            setattr(self, "foot" + k, foot)

    # ---------------------------------------------------------------- parts
    def _art_eyes(self):
        """The owner's painted eyes, open and closed, on patches just in front of the face."""
        self.eyes, self.lids = [], []
        for s, side, (cx, cy) in ((-1, "L", (702, 405)), (1, "R", (1626, 397))):
            for kind, dy, home in (("open", 0, self.eyes), ("shut", 40, self.lids)):
                m = bpy.data.materials.new(f"eye_{kind}_{side}")
                m.use_nodes = True
                n = st.Nodes(m.node_tree)
                out = next(q for q in m.node_tree.nodes if q.type == "OUTPUT_MATERIAL")
                t = n.add("ShaderNodeTexImage", {"Vector": n.add("ShaderNodeUVMap", uv_map="eye").outputs[0]}, extension="CLIP")
                t.image = bpy.data.images.load(str(ART / f"milo_{kind}_{side}.png"), check_existing=True)
                e = n.add("ShaderNodeEmission", {"Color": n.add("ShaderNodeGamma", {0: t.outputs[0], 1: TONE}).outputs[0], "Strength": 1.2})
                n.link(n.add("ShaderNodeMixShader", {0: t.outputs[1], 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: e.outputs[0]}).outputs[0], out.inputs["Surface"])
                x, z = _px(cx - 250, cy + dy - 100)
                eye = st.empty("eye", (x, _face_y(x, z) - .006, z), self.head)
                # the patch bends with the face, so it never floats off at the cheek
                w, h, N = 310 * U / 4, 230 * U / 4, 16
                v, uv = [], []
                for j in range(N + 1):
                    for i in range(N + 1):
                        a, b = -w + 2 * w * i / N, -h + 2 * h * j / N
                        v.append((a, _face_y(x + a, z + b) - _face_y(x, z) - .012, b))
                        uv.append((i / N, j / N))
                f = [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(N) for i in range(N)]
                o = st.mesh_obj("eye", v, f, m, parent=eye)
                o.visible_shadow = False
                lay = o.data.uv_layers.new(name="eye")
                for lp in o.data.loops:
                    lay.data[lp.index].uv = uv[lp.vertex_index]
                home.append((eye, s) if kind == "open" else eye)
        self.eye_at = {s: tuple(e.location) for e, s in self.eyes}

    def _eyes(self):
        """Painted eyes: a white crescent open at the top, black round, grey below, one big highlight, a glint in the corner."""
        white, black, grey = _flat("eyewhite", .95), _flat("eyeblack", 0.0, 0), _flat("eyegrey", .055, 1)
        k = U / 4

        def decal(name, pts, mat, depth, eye, faces=None):
            v = [(x * k, -depth, -y * k) for x, y in pts]
            if faces is None:
                n = len(v)
                v.append((sum(p[0] for p in v) / n, -depth, sum(p[2] for p in v) / n))
                faces = [(i, (i + 1) % n, n) for i in range(n)]
            o = st.mesh_obj(name, v, faces, mat, parent=eye)
            o.visible_shadow = False

        oval = lambda x, y, rx, ry, n=56: [(x + rx * math.cos(TAU * i / n), y + ry * math.sin(TAU * i / n)) for i in range(n)]
        self.eyes, self.lids = [], []
        for s in (-1, 1):
            eye = st.empty("eye", (s * EYE[0], _face_y(*EYE) - .006, EYE[1]), self.head)
            decal("back", oval(0, -6, 176, 152), black, .001, eye)
            n, pts = 72, []
            for i in range(n + 1):  # crescent from upper outer edge, round the bottom, to upper inner edge
                t = i / n
                a = math.radians(-122 - 296 * t)
                fat = min(1, 7 * t, 7 * (1 - t)) ** .6
                c, q = math.cos(a), math.sin(a)
                thick = (54 + 12 * c * c * (1 if c < 0 else .3)) * fat
                pts += [(-s * -c * (152 + thick), q * (133 + thick * .80)), (-s * -c * 152, q * 133)]
            decal("crescent", pts, white, .003, eye, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)])
            low = [(118 * math.cos(math.radians(a)), 14 + 100 * math.sin(math.radians(a))) for a in range(8, 173, 4)] + [(100 * math.cos(math.radians(a)), 22 + 34 * math.sin(math.radians(a))) for a in range(172, 7, -4)]
            m = len(low) // 2
            decal("grey", low, grey, .003, eye, [(i, i + 1, 2 * m - 2 - i, 2 * m - 1 - i) for i in range(m - 1)])
            hi = [(-16 + 74 * math.cos(a) - 14 * math.sin(a), -50 + 50 * math.sin(a) - 10 * math.cos(a)) for a in (TAU * i / 40 for i in range(40))]
            decal("shine", hi, white, .0045, eye)
            decal("shine2", oval(48, 44, 19, 17, 20), white, .0045, eye)
            decal("tearback", oval(-s * 226, 122, 44, 44, 28), black, .0005, eye)
            decal("tear", oval(-s * 233, 134, 20, 20, 20), white, .003, eye)
            lid = st.empty("lid", eye.location, self.head)  # closed, happy: a pale line slanting in towards the nose
            n = 24
            line = [(s * (250 - 500 * i / n), -38 + 140 * (i / n) + 46 * math.sin(math.pi * i / n)) for i in range(n + 1)]
            w = [7 * math.sin(math.pi * min(1, .08 + i / n * .92)) ** .6 + 1 for i in range(n + 1)]
            strip = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]
            decal("lidline", [(x, y - a) for (x, y), a in zip(line, w)] + [(x, y + a) for (x, y), a in zip(line, w)], _flat("lidline", .20, .8), .004, lid, strip)
            self.eyes.append((eye, s))
            self.lids.append(lid)

    def _mouth(self):
        """Cat mouth: two soft curves falling away under the nose, opening to meow. Shape keys are the phoneme and emotion controls."""
        inner, lipm, tongue = _flat("mouthin", (.80, .70, .70), .8), _plain("lips", (.004, .004, .005), .6), _flat("tongue", (.60, .27, .30), .8)
        N = 64

        def outline(w, up, dn, smile, off=0.0):
            pts = []
            for i in range(N):
                a = TAU * (i + .5) / N
                c, s = math.cos(a), math.sin(a)
                curl = -.030 * math.sin(math.pi / 2 * min(1, 1.2 * abs(c))) + smile * (abs(c) ** 2 - .1)
                z = (up + off if s > 0 else dn + off) * s * (1 if s < 0 else abs(s)) + curl * (1 if s > 0 else max(0, 1 - dn * 16))
                pts.append(((w + off) * c, z + MOUTH))
            return pts

        def on_face(pts, push):
            return [(x, _face_y(x, z) - push, z) for x, z in pts]

        shapes = {"Basis": (.064, .0022, .0022, .0), "A": (.138, .003, .112, .0), "E": (.096, .003, .042, .004), "O": (.056, .006, .062, .0),
                  "Smile": (.074, .0024, .0026, .020), "Wow": (.038, .008, .050, .0), "Worry": (.056, .0022, .0022, -.010)}
        cavity = {k: on_face(outline(*v), .0050) for k, v in shapes.items()}
        # stitched top edge to bottom edge, because a W-shaped outline is not convex
        half = N // 2
        fc = [(i, i + 1, N - 2 - i, N - 1 - i) for i in range(half - 1)]
        cav = st.mesh_obj("cavity", cavity["Basis"], fc, inner, parent=self.head)
        lip_v = lambda k: on_face(outline(*shapes[k], -.001), .0056) + on_face(outline(*shapes[k], .0030), .0085) + on_face(outline(*shapes[k], .0062), .002)
        lips = st.mesh_obj("lips", lip_v("Basis"), [(r * N + i, r * N + (i + 1) % N, (r + 1) * N + (i + 1) % N, (r + 1) * N + i) for r in range(2) for i in range(N)], lipm, parent=self.head)

        def tong(k):
            w, up, dn, sm = shapes[k]
            pts = [(.74 * w * math.cos(TAU * i / 24), MOUTH - .012 - dn * .46 + dn * .34 * math.sin(TAU * i / 24)) for i in range(24)]
            p = on_face(pts, .016)
            return p + [tuple(sum(q[i] for q in p) / 24 for i in range(3))]
        tg = st.mesh_obj("tongue", tong("Basis"), [(i, (i + 1) % 24, 24) for i in range(24)], tongue, parent=self.head)
        self.mouth = (cav, lips, tg)
        self.keys = []
        for o, fn in ((cav, lambda k: cavity[k]), (lips, lip_v), (tg, tong)):
            o.shape_key_add(name="Basis")
            for k in list(shapes)[1:]:
                kb = o.shape_key_add(name=k)
                for d, co in zip(kb.data, fn(k)):
                    d.co = co
            self.keys.append(o.data.shape_keys.key_blocks)

    def _helmet(self, brass):
        m, n, b = st.material("glass")
        lw = n.add("ShaderNodeLayerWeight", {"Blend": .22}).outputs["Facing"]
        g = n.add("ShaderNodeBsdfGlossy", {"Roughness": .03, "Color": (.75, .95, 1, 1)})
        mixf = n.math("ADD", n.math("MULTIPLY", n.math("POWER", lw, 2.0), .45), .015)
        mx = n.add("ShaderNodeMixShader", {0: mixf, 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: g.outputs[0]})
        n.link(mx.outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
        m.surface_render_method = "BLENDED"
        o = _ball("bubble", .80, m, (0, 0, .03), self.head, 64)
        o.visible_shadow = False
        st.lathe("collar", [(.30, .40), (.40, .385), (.435, .42), (.43, .47), (.38, .50), (.30, .49)], brass, 56, self.chest)
        for i in range(8):
            a = TAU * i / 8
            _ball("bolt", .020, brass, (.435 * math.cos(a), .435 * math.sin(a), .445), self.chest, 12)

    # ---------------------------------------------------------------- acting
    def perform(self, frames, fps, action, front, look, mood="curious", meow=None, seed=1):
        """Key the whole performance.

        action: how the body plays the scene. front: does he mostly face the viewer? look: world point he studies.
        meow: second at which he meows, or None.
        """
        rnd = random.Random(seed)
        bpy.context.view_layer.update()
        blinks, t = [], rnd.uniform(.5, 1.4)
        while t < frames / fps:
            blinks.append(t)
            t += rnd.uniform(1.6, 3.8)
        dur = frames / fps
        ph = rnd.uniform(0, 6)
        cam = bpy.context.scene.camera
        base = self.root.matrix_world.copy()
        rest_yaw = self.root.rotation_euler.z
        gaze = Vector((0, -1, 0))
        emph = 0.0
        for f in range(0, frames, 1):
            t = f / fps
            op = math.sin(math.pi * min(1, max(0, (t - meow) / .46))) ** .7 if meow is not None else 0
            emph += (.35 * (1 + math.sin(t * 2.6 + ph)) - emph) * .10
            b1, b2 = math.sin(t * 2.1 + ph), math.sin(t * 1.3 + ph * 2)
            # where is he looking?  facing the viewer he holds the lens but glances at the subject now and then
            if front or op > 0:
                at_cam = op > 0 or not (1.55 < (t + ph) % 4.6 < 2.35 and t > 1.0 and dur > 3)
            else:  # study it, share a look with the viewer, then back to it
                at_cam = .46 * dur < t < .46 * dur + min(1.5, .34 * dur)
            bpy.context.scene.frame_set(f)
            if cam:
                cp = cam.matrix_world.translation
            else:
                cp = Vector((0, -6, 1.5))
            tgt = cp if at_cam else Vector(look)
            inv = self.root.matrix_world.inverted()
            hp = Vector((0, 0, 1.12))
            d = ((inv @ tgt) - hp).normalized()
            gaze = gaze.lerp(d, .16).normalized()
            yaw, pitch = math.atan2(gaze.x, -gaze.y), math.asin(max(-1, min(1, gaze.z)))
            P = POSES[action](t, dur, b1, b2, emph, front)
            yaw = 0 if P.get("ahead") else max(-.42, min(.42, yaw))  # his face is his charm: never turn it away
            self.root_offset(P, f)
            k = lambda o, p, v: (setattr(o, p, v), o.keyframe_insert(p, frame=f))
            cr = P.get("chest", (0, 0, 0))
            k(self.hip, "location", Vector((0, 0, HIP + P.get("bob", 0))) + Vector(P.get("shift", (0, 0, 0))))
            k(self.hip, "rotation_euler", Euler(P.get("hip", (0, 0, 0))))
            k(self.chest, "rotation_euler", Euler((cr[0], cr[1], cr[2] + yaw * .22)))
            nod = .02 * emph - .16 * op  # chin up for a meow
            k(self.head, "rotation_euler", Euler((min(.05 - cr[0] - P.get("hip", (0, 0, 0))[0] - P.get("body", (0, 0, 0))[0], -pitch * .62 - cr[0] * .8 - P.get("hip", (0, 0, 0))[0] * .8 + nod + P.get("nod", 0)), .045 * b2 + P.get("tilt", 0) + .05 * emph * b1, yaw * .60)))
            k(self.neck, "scale", Vector((1, 1, 1 + .008 * b1)))
            k(self.tail, "rotation_euler", Euler((.10 + .10 * b1 + P.get("flow", 0), .10 * b2, 0)))
            dart = .05 * math.sin(math.floor(t * 1.7 + ph) * 12.9)
            shut = max((math.exp(-((t - b) / .055) ** 2) for b in blinks), default=0)
            size = {"curious": 1.0, "amazed": 1.16, "worried": 1.06, "happy": .92}[mood] + .05 * emph
            shut = P.get("shut", shut)
            for (e, s), lid in zip(self.eyes, self.lids):
                x0, z0 = (self.eye_at[s][0], self.eye_at[s][2]) if REAL else (s * EYE[0], EYE[1])
                ex = x0 + max(-.026, min(.026, yaw * .034 + (0 if at_cam else dart * .12)))
                ez = z0 + max(-.016, min(.016, pitch * .03))
                k(e, "location", Vector((ex, _face_y(ex, ez), ez)))
                k(e, "rotation_euler", Euler((0, 0 if REAL else -s * .10, 0)))
                closed = shut > .5
                k(e, "scale", Vector((.001, .001, .001)) if closed else Vector((.5 + .5 * size, 1, size * (1 - .5 * shut))) if REAL else Vector((1.13, 1, 1.24 * size * (1 - .5 * shut))))
                k(lid, "scale", Vector((1, 1, 1)) if closed else Vector((.001, .001, .001)))
            w = dict.fromkeys(("A", "E", "O", "Smile", "Wow", "Worry"), 0.0)
            w["Wow" if mood == "amazed" else "Worry" if mood == "worried" else "Smile"] = .75 if mood != "worried" else .9
            if op > 0:
                w = {**dict.fromkeys(w, 0.0), "A": min(1, 1.1 * op)}
            w.update(P.get("mouth", {}) if not op else {})
            self._m = getattr(self, "_m", w)
            if REAL:  # closed, the painted mouth shows; the modelled one is there only while he meows
                for o in self.mouth:
                    k(o, "scale", Vector((1, 1, 1)) if op > .12 else Vector((.001, .001, .001)))
            for q in w:  # lips ease between shapes instead of snapping
                self._m[q] += (w[q] - self._m[q]) * .55
                for kb in self.keys:
                    kb[q].value = self._m[q]
                    kb[q].keyframe_insert("value", frame=f)
            self._limbs(P, f)
        del base, rest_yaw

    def root_offset(self, P, f):
        if not hasattr(self, "home"):
            self.home = (self.root.location.copy(), self.root.rotation_euler.copy(), self.root.scale.x)
        loc, rot, s = self.home
        self.root.location = loc + Matrix.Rotation(rot.z, 3, "Z") @ (Vector(P.get("move", (0, 0, 0))) * s)
        r = P.get("body", (0, 0, 0))
        self.root.rotation_euler = Euler((rot.x + r[0], rot.y + r[1], rot.z + r[2]))
        self.root.keyframe_insert("location", frame=f)
        self.root.keyframe_insert("rotation_euler", frame=f)

    def _limbs(self, P, f):
        for side in ("R", "L"):
            limb, sh, s = self.L["arm" + side]
            if "arms" in P:
                u, v, fwd = P["arms"][side]
            elif P.get("flap") is not None:  # his own move: elbows out, paws up, swinging from the elbow
                u, v, fwd = -4 + 5 * P["flap"], 52 + 26 * P["flap"] * (1 if side == "R" else .8), 0
            else:  # poses describe hanging hands: read them as raising, stretching or folding his bent arm
                h = P["hand" + side][0]
                dx, dz = max(0, h[0] - .28), h[2] - .04
                u, v, fwd = 8 * dz, max(-50, min(88, 45 + 120 * dz - 260 * dx)), max(0, -.09 - h[1])
            u, v = math.radians(u), math.radians(v)
            el = sh + Vector((s * .225 * math.cos(u), -.3 * fwd, .225 * math.sin(u)))
            end = el + Vector((s * .29 * math.cos(v), -.8 * fwd, .29 * math.sin(v)))
            limb.pose(sh, el, end, f)
            hand = getattr(self, "hand" + side)
            q = (end - el).to_track_quat("-Z", "Y")
            hand.rotation_mode, hand.location, hand.rotation_quaternion = "QUATERNION", end, q
            hand.keyframe_insert("location", frame=f)
            hand.keyframe_insert("rotation_quaternion", frame=f)
            leg, hp, s = self.L["leg" + side]
            ft, tilt = P["foot" + side]
            top = Matrix.Translation(self.hip.location) @ self.hip.rotation_euler.to_matrix().to_4x4() @ hp
            end = Vector((s * (ft[0] + .014), ft[1], ft[2] + .098))
            leg.pose(top, top.lerp(end, .5), end, f)
            foot = getattr(self, "foot" + side)
            foot.location, foot.rotation_euler = end, Euler((tilt * .6, 0, s * .10))
            foot.keyframe_insert("location", frame=f)
            foot.keyframe_insert("rotation_euler", frame=f)


BEAT = .46


def _ease(t, a, b):
    return st.smooth((t - a) / max(.01, b - a))


REST = lambda b1: ((.30, -.06, .02 + .006 * b1), (.5, .6, 0), .2, .45)
FEET = {"footR": ((.12, .02, 0), 0), "footL": ((.13, -.04, 0), 0)}


def _bounce(t, slow=1.0):
    """The happy flap of the owner's animation: a dip on every beat, paws swinging up."""
    n = t / (BEAT * slow)
    return {"flap": math.cos(TAU * n), "bob": -.014 + .028 * abs(math.sin(math.pi * n)), "tilt": .03 * math.sin(math.pi * n)}


def explain(t, dur, b1, b2, e, front):
    """Facing the viewer, bouncing and flapping gently."""
    a, w = _ease(t, .1, .7), math.sin(t * 3.4)
    return {**FEET, **_bounce(t, 1.5), "chest": (.05 + .04 * e, .03 * b2, .05 * b1), "shift": (.018 * b2, 0, 0),
            "handR": ((.27 + .05 * w * e, -.10 - .20 * a, .02 + (.17 + .10 * e + .04 * w) * a), (.7, .7, -.4), -.5, (.15, .2, .35)),
            "handL": ((.28 - .04 * w * e, -.08 - .16 * a * (e > .25 or a), .0 + (.10 + .13 * e - .04 * w) * a), (.7, .7, -.4), -.5, (.15, .2, .35))}


def point(t, dur, b1, b2, e, front):
    """Shows the viewer the subject with an outstretched arm (his left, screen right)."""
    a = _ease(t, .25, .8)
    return {**FEET, "chest": (.03, -.05 * a, .22 * a + .03 * b1), "bob": .008 * b1, "shift": (.03 * a, 0, 0),
            "handL": ((.30 + .30 * a, -.08 - .10 * a, .02 + (.40 + .015 * b1) * a), (.2, .5, -1), .3, (1.35 * a, .08 + .3 * (1 - a), 1.35 * a)),
            "handR": ((.27, -.12 - .10 * e, .02 + .15 * e), (.7, .7, -.3), 0, .5)}


def lean_in(t, dur, b1, b2, e, front):
    """Bends close to study something, hand to chin."""
    a = _ease(t, .1, 1.0)
    return {**FEET, "footL": ((.13, -.16, 0), 0), "hip": (.22 * a, 0, 0), "chest": (.20 * a, .02 * b2, 0), "bob": -.035 * a + .006 * b1, "shift": (0, -.05 * a, 0),
            "handR": ((.06 + .2 * (1 - a), -.19 * a - .08, .02 + .34 * a), (1, .2, -.8), .6, (.9, 1.0, 1.1)),
            "handL": ((.27, .02, .03), (.8, .7, 0), .2, .6)}


def amazed(t, dur, b1, b2, e, front):
    """A step back, both hands up: he cannot believe it."""
    a = _ease(t, .15, .5)
    j = .05 * math.exp(-((t - .38) / .12) ** 2)
    return {**FEET, "footR": ((.15, .06 * a, 0), 0), "chest": (-.12 * a, 0, .03 * b2), **_bounce(t), "shift": (0, .035 * a, 0), "nod": -.05 * a,
            "handR": ((.33, -.13 - .06 * a, .05 + .42 * a + .02 * b1), (1, .3, -.7), .5, .05), "handL": ((.33, -.13 - .06 * a, .05 + .40 * a - .02 * b1), (1, .3, -.7), .5, .05)}


def walk(t, dur, b1, b2, e, front):
    """Trots into the scene on stubby legs, then shows what he found."""
    go = min(1.7, .5 * dur)
    q = min(1, t / go)
    if q >= 1:
        P = point(t - go, dur - go, b1, b2, e, front)
        return P
    s = math.sin(t * 13)
    return {"move": (0, 1.15 * (1 - st.smooth(q)), 0), "bob": .035 * abs(s), "hip": (0, .07 * s, 0), "chest": (.05, 0, .06 * s),
            "footR": ((.12, -.13 * s, .07 * max(0, math.cos(t * 13))), 0), "footL": ((.12, .13 * s, .07 * max(0, -math.cos(t * 13))), 0),
            "arms": {"R": (-8 + 16 * s, 30 + 25 * s, 0), "L": (-8 - 16 * s, 30 - 25 * s, 0)}}


def celebrate(t, dur, b1, b2, e, front):
    """His happy dance: flapping, one full turn, flapping."""
    n, a = t / BEAT, .38 * dur
    P = {**FEET, "bob": -.018 + .036 * abs(math.sin(math.pi * n)), "tilt": .04 * math.sin(math.pi * n), "chest": (0, .05 * math.sin(math.pi * n), 0)}
    flap = 54 + 30 * math.cos(TAU * n)
    P["arms"] = {"R": (0, flap, 0), "L": (0, flap, 0)}
    if t < a:
        P["shut"], P["mouth"] = 1.0, {"A": .8, "Smile": 0, "Wow": 0, "Worry": 0}
    elif t < a + 1.1:
        P["body"], P["ahead"] = (0, 0, TAU * st.smooth((t - a) / 1.1)), True
    return P


def swim(t, dur, b1, b2, e, front):
    """Weightless: drifting, sculling hands, slow flutter kick."""
    k, s = math.sin(t * 3.1), math.sin(t * 2.0)
    a = _ease(t, .8, 1.5) * (0 if front else 1)
    return {"move": (.05 * b2, 0, .10 * math.sin(t * 1.1)), "body": (.12, .06 * b2, 0), "chest": (.05, .04 * b1, 0), "flow": .7 + .25 * k,
            "handR": ((.40 + .05 * s, -.10 + .09 * s, .14 + .08 * k), (.4, .8, -.3), .5, .12),
            "handL": ((.40 - .05 * s + .16 * a, -.10 - .09 * s, .14 - .08 * k * (1 - a) + .24 * a), (.3, .7, -.6), .4, (1.3 * a + .1, .1, 1.3 * a + .1)),
            "footR": ((.11, .10 + .13 * k, .06 + .03 * k), .75), "footL": ((.11, .10 - .13 * k, .06 - .03 * k), .75)}


def float_(t, dur, b1, b2, e, front):
    """Weightless in space: slower, looser than swimming."""
    P = swim(t * .55, dur, b1, b2, e, front)
    P["flap"] = math.sin(t * 2.6)
    P["body"] = (.08, .16 * math.sin(t * .5), .10 * math.sin(t * .4))
    P["footR"], P["footL"] = ((.13, .05, .09), .4), ((.12, .14, .05), .6)
    return P


def brace(t, dur, b1, b2, e, front):
    """On a pitching deck: wide stance, one hand on the hat."""
    r = math.sin(t * 1.25 + 1)
    return {"footR": ((.20, .04, 0), 0), "footL": ((.20, -.06, 0), 0), "bob": -.045 + .012 * b1, "shift": (.05 * r, 0, 0), "chest": (.10, .10 * r, 0), "flow": .5 + .3 * math.sin(t * 9),
            "handR": ((.27, -.10, .66), (1, .1, .1), .4, .55), "handL": ((.42, -.06 + .05 * r, .14 + .05 * r), (.6, .6, -.4), .2, .2)}


MOVES = [((0, 78), (0, 78)), ((-6, 30), (-6, 30)), ((-4, -6), (0, 62)), ((4, 60), (-14, -12)), ((6, 84), (-10, 14)), ((-10, -48), (-8, 0)), ((-4, -8), (4, 66)), ((-10, 12), (4, -4)),
         ((-14, -14), (0, 58)), ((0, 48), (-4, -10)), ((4, 84), (-10, 16)), ((8, -52), (-10, 6)), ((0, 56), (-6, -14)), ((-6, 6), (-8, 0))]


def dance(t, dur, b1, b2, e, front):
    """The owner's reference: jump in, happy flapping with eyes shut, loose swinging arms, a full turn, then right up to the lens."""
    n = t / BEAT
    i, k = int(n), st.smooth((n % 1) / .55)
    hop = abs(math.sin(math.pi * n))
    spin0, close0 = .56 * dur, .80 * dur
    P = {**FEET, "ahead": True, "bob": -.018 + .036 * hop, "chest": (0, .05 * math.sin(math.pi * n), 0), "shut": 0.0, "mouth": {"Smile": .6, "Wow": 0, "Worry": 0, "A": 0}, "tilt": .035 * math.sin(math.pi * n)}
    flap = 54 + 30 * math.cos(TAU * n)
    P["arms"] = {"R": (0, flap, 0), "L": (0, flap, 0)}
    if t < .45:  # jump in from below with his legs flying
        q = t / .45
        P["move"] = (0, 0, -1.6 * (1 - q) ** 2 + .30 * math.sin(math.pi * q))
        P["footR"], P["footL"] = ((.12 + .12 * (1 - q), 0, .02), 0), ((.13 + .12 * (1 - q), 0, .02), 0)
        P["arms"] = {"R": (10, 20 + 40 * q, 0), "L": (10, 20 + 40 * q, 0)}
        P["mouth"].update(A=1, Smile=0)
    elif t < .27 * dur:
        P["shut"] = 1.0
        P["mouth"].update(A=.85 + .15 * math.sin(TAU * n), Smile=0)
    elif t < spin0:
        a, b = MOVES[i % len(MOVES)], MOVES[(i + 1) % len(MOVES)]
        P["arms"] = {h: (a[j][0] + (b[j][0] - a[j][0]) * k, a[j][1] + (b[j][1] - a[j][1]) * k, 0) for j, h in enumerate("RL")}
        P["shift"] = (.03 * math.sin(math.pi * n), 0, 0)
    elif t < close0:
        q = (t - spin0) / (close0 - spin0)
        P["body"] = (0, 0, TAU * (st.smooth(q * 2.2) * .5 + st.smooth((q - .55) * 2.2) * .5))
        P["footR"], P["footL"] = ((.12, .05 * math.sin(TAU * n), .05 * max(0, math.sin(TAU * n))), 0), ((.12, -.05 * math.sin(TAU * n), .05 * max(0, -math.sin(TAU * n))), 0)
        P["shut"] = 1.0 if q > .85 else 0.0
    else:
        q = (t - close0) / max(.01, dur - close0)
        a = st.smooth(q / .55)
        P["move"] = (0, -6.3 * a, .10 * a + .05 * hop * (1 - a))
        P["arms"] = {"R": (-10 * a, flap * (1 - a) - 30 * a, .1 * a), "L": (-10 * a, flap * (1 - a) - 30 * a, .1 * a)}
        P["shut"] = 1.0 if q > .62 else 0.0
        P["mouth"].update(Smile=1)
    return P


POSES = {"dance": dance, "walk": walk, "celebrate": celebrate, "explain": explain, "point": point, "lean_in": lean_in, "amazed": amazed, "swim": swim, "float": float_, "brace": brace}
