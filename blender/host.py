"""Milo, the channel's host: a small black cartoon cat who acts out each story and talks to the viewer.

Built from code, so he looks identical in every video and carries no third-party licence.
Blocky head whose top corners are his ears, big shiny eyes, white whiskers, barrel body, stubby legs.
Faces -Y (towards the usual camera) at rest. Height is about 1.85 units before scaling.
"""
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector

import studio as st
from studio import TAU

HIP = .30                       # height of the hip above the floor
HEAD_R = (.520, .410, .425)     # half width, depth, height without the ears
BOX = .56                       # below 1 squares off a ball
EYE = (.200, -.055)             # eye position on the face
SHOULDER = (.315, -.02, .40)


def _fur():
    """Near-black fur, greyer round the muzzle, with a cool sheen so he still reads in dark sets."""
    m, n, b = st.material("fur")
    muzzle = n.add("ShaderNodeAttribute", attribute_name="muzzle").outputs["Fac"]
    n.link(n.add("ShaderNodeMix", {0: muzzle, 6: (.0075, .0075, .010, 1), 7: (.120, .120, .130, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .74
    b.inputs["Specular IOR Level"].default_value = .30
    b.inputs["Sheen Weight"].default_value, b.inputs["Sheen Roughness"].default_value = .22, .35
    b.inputs["Sheen Tint"].default_value = (.55, .65, .85, 1)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    nz = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 170.0, "Detail": 3.0}).outputs[0]
    n.link(n.add("ShaderNodeBump", {"Height": nz, "Strength": .10, "Distance": .004}).outputs[0], b.inputs["Normal"])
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


def _boxy(p, e=BOX):
    return Vector([math.copysign(abs(c) ** e, c) for c in p])


def _puff(x, z):
    """How far the muzzle stands out at (x, z), 0 to 1: two cheeks that meet under the nose."""
    return min(1, sum(math.exp(-((x - s * .062) / .092) ** 2 - ((z + .235) / .088) ** 2) for s in (-1, 1)))


def _head_shape(p):
    """Rounded block with both top corners drawn up into pointed ears."""
    q = _boxy(p)
    for s in (-1, 1):
        ear = max(0, 1 - (p - Vector((s * .64, .03, .768))).length / .92) ** 1.75
        q += Vector((s * .10, .06, .66)) * ear
        q.y *= 1 - .35 * ear
    x, z = q.x * HEAD_R[0], q.z * HEAD_R[2]
    if q.y < 0:
        q.y -= .13 * _puff(x, z)
    return q


def _face_y(x, z):
    """Front surface depth of the head at (x, z), so features sit exactly on the fur."""
    k = 2 / BOX
    a, b = min(.97, abs(x) / HEAD_R[0]), min(.97, abs(z) / HEAD_R[2])
    return -HEAD_R[1] * (max(.02, 1 - a ** k - b ** k) ** (1 / k) + .13 * _puff(x, z))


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


def _elbow(a, c, l1, l2, bend):
    """Two-bone IK: joint position for a limb from a to c, bending towards `bend`."""
    d = c - a
    L = min(d.length, (l1 + l2) * .995)
    u = d.normalized()
    c = a + u * L
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = math.sqrt(max(0, l1 * l1 - x * x))
    side = (bend - u * bend.dot(u)).normalized()
    return a + u * x + side * h, c


class Host:
    def __init__(self, outfit="none"):
        self.outfit = outfit
        fur = _fur()
        self.root = st.empty("host")
        self.hip = st.empty("hip", (0, 0, HIP), self.root)
        self.chest = st.empty("chest", (0, 0, .06), self.hip)
        self.neck = st.empty("neck", (0, 0, .46), self.chest)
        # a barrel body and a tail that curls up behind him
        body = [(0, -.17), (.20, -.17), (.30, -.145), (.350, -.08), (.372, .04), (.372, .20), (.350, .36), (.300, .47), (.20, .53), (0, .54)]
        st.lathe("body", body, fur, 56, self.chest).scale = (1, .84, 1)
        self.tail = st.empty("tail", (0, .27, -.06), self.chest)
        st.tube("tailm", [(0, -.04, 0), (.10, .16, -.02), (.34, .24, .08), (.50, .22, .32), (.47, .20, .54), (.56, .20, .66)], .052, fur, self.tail, taper=lambda t: 1.1 - .35 * t)
        _ball("tailtip", .039, fur, (.56, .20, .66), self.tail, 24)
        # head
        self.head = st.empty("head", (0, -.02, .40), self.neck)
        self.skull = _ball("skull", HEAD_R, fur, (0, 0, 0), self.head, 176, _head_shape)
        at = self.skull.data.attributes.new("muzzle", "FLOAT", "POINT")
        for v, d in zip(self.skull.data.vertices, at.data):
            d.value = min(1, 1.1 * _puff(v.co.x, v.co.z)) if v.co.y < 0 else 0
        _ball("nose", (.036, .022, .024), _plain("nose", (.030, .024, .028), .30, .4), (0, _face_y(0, -.180) - .008, -.180), self.head, 24, lambda p: Vector((p.x * (.62 + .38 * p.z if p.z < 0 else 1), p.y, p.z)))
        whisker = _plain("whisker", (.85, .85, .88), .4)
        whisker.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (.8, .85, 1, 1)
        whisker.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .25
        for s in (-1, 1):
            for z, dz, L in ((-.195, .035, .27), (-.225, -.005, .30), (-.255, -.050, .28), (-.280, -.090, .22)):
                x0 = .118 + .018 * math.cos(z * 60)
                pts = [(s * (x0 + L * k), _face_y(x0 + L * k, z + dz * k) - .010 - .05 * k, z + dz * k + .014 * math.sin(math.pi * k)) for k in (0, .33, .66, 1)]
                st.tube("whisker", pts, .0042, whisker, self.head, taper=lambda t: 1.1 - .8 * t)
        # big shiny eyes: white rim, dark iris that is lighter at the bottom, one large highlight
        rim, dark = _plain("rim", (.92, .92, .94), .25, .6), _plain("iris", (.012, .012, .016), .08, 1)
        rim.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, 1, 1, 1)
        rim.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .22
        low, glint = _plain("irislow", (.16, .16, .19), .2, .8), st.glow("glint", (1, 1, 1), 1.5)
        self.eyes, self.brows = [], []
        for s in (-1, 1):
            eye = st.empty("eye", (s * EYE[0], _face_y(*EYE), EYE[1]), self.head)
            _ball("rim", (.104, .020, .094), rim, (0, .004, 0), eye, 44)
            _ball("iris", (.083, .020, .081), dark, (0, -.008, .002), eye, 40)
            _ball("irislow", (.054, .010, .036), low, (0, -.0205, -.032), eye, 28)
            _ball("glint", (.044, .007, .030), glint, (-.012, -.0265, .036), eye, 24)
            _ball("glint2", (.012, .005, .012), glint, (.036, -.0265, -.028), eye, 14)
            self.eyes.append((eye, s))
        self._mouth()
        if outfit == "helmet":
            brass = _plain("brass", (.80, .50, .18), .25)
            brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1
            self._helmet(brass)
        # stubby arms and legs with round paws
        self.L, self.fingers = {}, {"R": [], "L": []}
        for s, k in ((-1, "R"), (1, "L")):
            sh, hp = Vector((s * SHOULDER[0], SHOULDER[1], SHOULDER[2])), Vector((s * .165, 0, .0))
            self.L["arm" + k] = (Limb("arm", .098, .100, fur, self.chest, (sh, sh + Vector((s * .1, 0, -.2)), sh + Vector((s * .1, -.1, -.4)))), sh, s)
            self.L["leg" + k] = (Limb("leg", .140, .128, fur, self.root, (hp + Vector((0, 0, HIP)), Vector((s * .16, 0, .2)), Vector((s * .16, 0, .1)))), hp, s)
            _ball("shoulder", .100, fur, sh, self.chest, 28)
            hand, foot = st.empty("hand" + k, parent=self.chest), st.empty("foot" + k, parent=self.root)
            _ball("paw", (.103, .101, .106), fur, (0, 0, -.012), hand, 32)
            _ball("footm", (.142, .172, .098), fur, (0, -.030, 0), foot, 40, lambda p: _boxy(p, .72))
            setattr(self, "hand" + k, hand)
            setattr(self, "foot" + k, foot)

    # ---------------------------------------------------------------- parts
    def _mouth(self):
        """Cat mouth: a soft W that opens to speak. Shape keys are the phoneme and emotion controls."""
        inner, lipm, tongue = _plain("mouthin", (.13, .018, .022), .55), _plain("lips", (.004, .004, .005), .45), _plain("tongue", (.62, .17, .18), .4)
        N = 64

        def outline(w, up, dn, smile, off=0.0):
            pts = []
            for i in range(N):
                a = TAU * (i + .5) / N
                c, s = math.cos(a), math.sin(a)
                curl = -.020 * math.sin(math.pi * min(1, abs(c))) + smile * (abs(c) ** 2 - .3)
                z = (up + off if s > 0 else dn + off) * s * (1 if s < 0 else abs(s)) + curl * (1 if s > 0 else max(0, 1 - dn * 16))
                pts.append(((w + off) * c, z - .262))
            return pts

        def on_face(pts, push):
            return [(x, _face_y(x, z) - push, z) for x, z in pts]

        shapes = {"Basis": (.090, .0030, .0030, .012), "A": (.066, .004, .070, .006), "E": (.084, .004, .036, .012), "O": (.042, .010, .050, .0),
                  "Smile": (.104, .0034, .0040, .030), "Wow": (.046, .012, .062, .0), "Worry": (.072, .0032, .0032, -.022)}
        cavity = {k: on_face(outline(*v), .0050) for k, v in shapes.items()}
        # stitched top edge to bottom edge, because a W-shaped outline is not convex
        half = N // 2
        fc = [(i, i + 1, N - 2 - i, N - 1 - i) for i in range(half - 1)]
        cav = st.mesh_obj("cavity", cavity["Basis"], fc, inner, parent=self.head)
        lip_v = lambda k: on_face(outline(*shapes[k], -.001), .0056) + on_face(outline(*shapes[k], .0030), .0085) + on_face(outline(*shapes[k], .0062), .002)
        lips = st.mesh_obj("lips", lip_v("Basis"), [(r * N + i, r * N + (i + 1) % N, (r + 1) * N + (i + 1) % N, (r + 1) * N + i) for r in range(2) for i in range(N)], lipm, parent=self.head)

        def tong(k):
            w, up, dn, sm = shapes[k]
            pts = [(.62 * w * math.cos(TAU * i / 24), -.262 - dn * .70 + dn * .26 * math.sin(TAU * i / 24)) for i in range(24)]
            p = on_face(pts, .0058)
            return p + [tuple(sum(q[i] for q in p) / 24 for i in range(3))]
        tg = st.mesh_obj("tongue", tong("Basis"), [(i, (i + 1) % 24, 24) for i in range(24)], tongue, parent=self.head)
        st.tube("philtrum", [(0, _face_y(0, z) - .004, z) for z in (-.198, -.225, -.254)], .0042, lipm, self.head)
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
        o = _ball("bubble", .80, m, (0, 0, .10), self.head, 64)
        o.visible_shadow = False
        st.lathe("collar", [(.30, .40), (.40, .385), (.435, .42), (.43, .47), (.38, .50), (.30, .49)], brass, 56, self.chest)
        for i in range(8):
            a = TAU * i / 8
            _ball("bolt", .020, brass, (.435 * math.cos(a), .435 * math.sin(a), .445), self.chest, 12)

    # ---------------------------------------------------------------- acting
    def perform(self, frames, fps, action, talk, look, mood="curious", speech=None, seed=1, camera=None):
        """Key the whole performance.

        action: how the body plays the scene. talk: is he speaking to the viewer? look: world point he studies.
        speech: per-frame (openness, vowel) pairs measured from the recorded narration.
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
            op, vowel = speech[min(f, len(speech) - 1)] if speech else (0, "A")
            emph += (op - emph) * .16
            b1, b2 = math.sin(t * 2.1 + ph), math.sin(t * 1.3 + ph * 2)
            # where is he looking?  talkers hold the lens but glance at the subject now and then
            if talk:
                at_cam = not (1.55 < (t + ph) % 4.6 < 2.35 and t > 1.0 and dur > 3)
            else:  # study it, share a look with the viewer, then back to it
                at_cam = .46 * dur < t < .46 * dur + min(1.5, .34 * dur)
            bpy.context.scene.frame_set(f)
            if cam:
                cp = cam.matrix_world.translation
            else:
                cp = Vector((0, -6, 1.5))
            tgt = cp if at_cam else Vector(look)
            inv = self.root.matrix_world.inverted()
            hp = Vector((0, 0, 1.22))
            d = ((inv @ tgt) - hp).normalized()
            gaze = gaze.lerp(d, .16).normalized()
            yaw, pitch = math.atan2(gaze.x, -gaze.y), math.asin(max(-1, min(1, gaze.z)))
            yaw = max(-.80, min(.80, yaw))
            P = POSES[action](t, dur, b1, b2, emph, talk)
            self.root_offset(P, f)
            k = lambda o, p, v: (setattr(o, p, v), o.keyframe_insert(p, frame=f))
            cr = P.get("chest", (0, 0, 0))
            k(self.hip, "location", Vector((0, 0, HIP + P.get("bob", 0))) + Vector(P.get("shift", (0, 0, 0))))
            k(self.hip, "rotation_euler", Euler(P.get("hip", (0, 0, 0))))
            k(self.chest, "rotation_euler", Euler((cr[0], cr[1], cr[2] + yaw * .22)))
            nod = .055 * emph * math.sin(t * 7.3) + .05 * emph
            k(self.head, "rotation_euler", Euler((-pitch * .62 - cr[0] * .8 - P.get("hip", (0, 0, 0))[0] * .8 + nod + P.get("nod", 0), .045 * b2 + P.get("tilt", 0) + .05 * emph * b1, yaw * .60)))
            k(self.neck, "scale", Vector((1, 1, 1 + .008 * b1)))
            k(self.tail, "rotation_euler", Euler((.10 + .10 * b1 + P.get("flow", 0), .10 * b2, 0)))
            dart = .05 * math.sin(math.floor(t * 1.7 + ph) * 12.9)
            shut = max((math.exp(-((t - b) / .055) ** 2) for b in blinks), default=0)
            size = {"curious": 1.0, "amazed": 1.16, "worried": 1.06, "happy": .92}[mood] + .05 * emph
            for e, s in self.eyes:
                ex = s * EYE[0] + max(-.026, min(.026, yaw * .034 + (0 if at_cam else dart * .12)))
                ez = EYE[1] + max(-.016, min(.016, pitch * .03))
                k(e, "location", Vector((ex, _face_y(ex, ez), ez)))
                k(e, "rotation_euler", Euler((0, s * -.10, ex * .55)))
                k(e, "scale", Vector((1 + .12 * shut, 1, max(.07, size * (1 - .95 * shut)))))
            w = dict.fromkeys(("A", "E", "O", "Smile", "Wow", "Worry"), 0.0)
            speaking = speech is not None and talk
            if speaking:
                w[vowel] = min(1, op * 1.15)
                w["Smile"] = (.35 if mood in ("curious", "happy") else .1) * (1 - op)
            else:
                w["Wow" if mood == "amazed" else "Worry" if mood == "worried" else "Smile"] = .75 if mood != "worried" else .9
            self._m = getattr(self, "_m", w)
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
            h, bend, twist, curl = P["hand" + side]
            # poses are written for a slim body: carry the reach over to his own shoulders, clear of belly and big head
            h = Vector((SHOULDER[0] + h[0] - .145 + max(0, h[2] - .42) * .9, SHOULDER[1] + h[1] * .95 - .06, SHOULDER[2] + h[2] - .335))
            h.x *= s
            el, end = _elbow(sh, h, .215, .215, Vector((s * bend[0], bend[1], bend[2])))
            limb.pose(sh, el, end, f)
            hand = getattr(self, "hand" + side)
            q = (end - el).to_track_quat("-Z", "Y") @ Euler((0, 0, twist * s)).to_quaternion()
            hand.rotation_mode, hand.location, hand.rotation_quaternion = "QUATERNION", end, q
            hand.keyframe_insert("location", frame=f)
            hand.keyframe_insert("rotation_quaternion", frame=f)
            for i, j in enumerate(self.fingers[side]):
                c = curl[i] if isinstance(curl, tuple) else curl
                j.rotation_euler = (-c, 0, (i - 1) * .16 * (1 - min(1, c)))
                j.keyframe_insert("rotation_euler", frame=f)
            leg, hp, s = self.L["leg" + side]
            ft, tilt = P["foot" + side]
            top = Matrix.Translation(self.hip.location) @ self.hip.rotation_euler.to_matrix().to_4x4() @ hp
            end = Vector((s * (ft[0] + .045), ft[1], ft[2] + .098))
            leg.pose(top, top.lerp(end, .5), end, f)
            foot = getattr(self, "foot" + side)
            foot.location, foot.rotation_euler = end, Euler((tilt * .6, 0, s * .10))
            foot.keyframe_insert("location", frame=f)
            foot.keyframe_insert("rotation_euler", frame=f)


def _ease(t, a, b):
    return st.smooth((t - a) / max(.01, b - a))


REST = lambda b1: ((.30, -.06, .02 + .006 * b1), (.5, .6, 0), .2, .45)
FEET = {"footR": ((.12, .02, 0), 0), "footL": ((.13, -.04, 0), 0)}


def explain(t, dur, b1, b2, e, talk):
    """Talking to the viewer: open hands that beat with the voice."""
    a, w = _ease(t, .1, .7), math.sin(t * 3.4)
    return {**FEET, "chest": (.05 + .04 * e, .03 * b2, .05 * b1), "bob": .008 * b1, "shift": (.018 * b2, 0, 0),
            "handR": ((.27 + .05 * w * e, -.10 - .20 * a, .02 + (.17 + .10 * e + .04 * w) * a), (.7, .7, -.4), -.5, (.15, .2, .35)),
            "handL": ((.28 - .04 * w * e, -.08 - .16 * a * (e > .25 or a), .0 + (.10 + .13 * e - .04 * w) * a), (.7, .7, -.4), -.5, (.15, .2, .35))}


def point(t, dur, b1, b2, e, talk):
    """Shows the viewer the subject with an outstretched arm (his left, screen right)."""
    a = _ease(t, .25, .8)
    return {**FEET, "chest": (.03, -.05 * a, .22 * a + .03 * b1), "bob": .008 * b1, "shift": (.03 * a, 0, 0),
            "handL": ((.30 + .30 * a, -.08 - .10 * a, .02 + (.40 + .015 * b1) * a), (.2, .5, -1), .3, (1.35 * a, .08 + .3 * (1 - a), 1.35 * a)),
            "handR": ((.27, -.12 - .10 * e, .02 + .15 * e), (.7, .7, -.3), 0, .5)}


def lean_in(t, dur, b1, b2, e, talk):
    """Bends close to study something, hand to chin."""
    a = _ease(t, .1, 1.0)
    return {**FEET, "footL": ((.13, -.16, 0), 0), "hip": (.22 * a, 0, 0), "chest": (.20 * a, .02 * b2, 0), "bob": -.035 * a + .006 * b1, "shift": (0, -.05 * a, 0),
            "handR": ((.06 + .2 * (1 - a), -.19 * a - .08, .02 + .34 * a), (1, .2, -.8), .6, (.9, 1.0, 1.1)),
            "handL": ((.27, .02, .03), (.8, .7, 0), .2, .6)}


def amazed(t, dur, b1, b2, e, talk):
    """A step back, both hands up: he cannot believe it."""
    a = _ease(t, .15, .5)
    j = .05 * math.exp(-((t - .38) / .12) ** 2)
    return {**FEET, "footR": ((.15, .06 * a, 0), 0), "chest": (-.12 * a, 0, .03 * b2), "bob": j + .006 * b1, "shift": (0, .035 * a, 0), "nod": -.05 * a,
            "handR": ((.33, -.13 - .06 * a, .05 + .42 * a + .02 * b1), (1, .3, -.7), .5, .05), "handL": ((.33, -.13 - .06 * a, .05 + .40 * a - .02 * b1), (1, .3, -.7), .5, .05)}


def swim(t, dur, b1, b2, e, talk):
    """Weightless: drifting, sculling hands, slow flutter kick."""
    k, s = math.sin(t * 3.1), math.sin(t * 2.0)
    a = _ease(t, .8, 1.5) * (0 if talk else 1)
    return {"move": (.05 * b2, 0, .10 * math.sin(t * 1.1)), "body": (.26, .06 * b2, 0), "chest": (.05, .04 * b1, 0), "flow": .7 + .25 * k,
            "handR": ((.40 + .05 * s, -.10 + .09 * s, .14 + .08 * k), (.4, .8, -.3), .5, .12),
            "handL": ((.40 - .05 * s + .16 * a, -.10 - .09 * s, .14 - .08 * k * (1 - a) + .24 * a), (.3, .7, -.6), .4, (1.3 * a + .1, .1, 1.3 * a + .1)),
            "footR": ((.11, .10 + .13 * k, .06 + .03 * k), .75), "footL": ((.11, .10 - .13 * k, .06 - .03 * k), .75)}


def float_(t, dur, b1, b2, e, talk):
    """Weightless in space: slower, looser than swimming."""
    P = swim(t * .55, dur, b1, b2, e, talk)
    P["body"] = (.08, .16 * math.sin(t * .5), .10 * math.sin(t * .4))
    P["footR"], P["footL"] = ((.13, .05, .09), .4), ((.12, .14, .05), .6)
    return P


def brace(t, dur, b1, b2, e, talk):
    """On a pitching deck: wide stance, one hand on the hat."""
    r = math.sin(t * 1.25 + 1)
    return {"footR": ((.20, .04, 0), 0), "footL": ((.20, -.06, 0), 0), "bob": -.045 + .012 * b1, "shift": (.05 * r, 0, 0), "chest": (.10, .10 * r, 0), "flow": .5 + .3 * math.sin(t * 9),
            "handR": ((.27, -.10, .66), (1, .1, .1), .4, .55), "handL": ((.42, -.06 + .05 * r, .14 + .05 * r), (.6, .6, -.4), .2, .2)}


POSES = {"explain": explain, "point": point, "lean_in": lean_in, "amazed": amazed, "swim": swim, "float": float_, "brace": brace}
