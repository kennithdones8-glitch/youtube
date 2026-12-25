"""Milo, the channel's host: an original cartoon explorer who acts out each story and talks to the viewer.

Built from code, so he looks identical in every video and carries no third-party licence.
Faces -Y (towards the usual camera) at rest. Height is about 1.75 units before scaling.
"""
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector

import studio as st
from studio import TAU

AMBER, TEAL = (.80, .30, .035), (.012, .20, .22)


def _skin():
    m, n, b = st.material("skin")
    b.inputs["Base Color"].default_value = (.60, .285, .165, 1)
    b.inputs["Roughness"].default_value = .48
    b.inputs["Subsurface Weight"].default_value = .22
    b.inputs["Subsurface Radius"].default_value = (.12, .045, .025)
    b.inputs["Coat Weight"].default_value = .06
    return m


def _cloth(name, c, weave=70, rough=.82):
    return st.surface(name, tuple(x * .72 for x in c), tuple(min(1, x * 1.15) for x in c), (rough - .08, rough + .08), 3, .18, weave, bump_dist=.01)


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


def _head_shape(p):
    """Smooth, slightly egg-shaped head. Deliberately plain: the eyes and brows do the acting."""
    q = p.copy()
    low = max(0.0, -p.z)
    q.x *= 1 - .13 * low ** 2 + .035 * math.exp(-((p.z + .28) / .30) ** 2)
    q.y *= 1 - .08 * low ** 2
    return q


HEAD_R = (.335, .325, .365)


def _face_y(x, z):
    """Front surface depth of the head at (x, z), so features sit exactly on the skin."""
    a, b = x / HEAD_R[0], z / HEAD_R[2]
    q = Vector((0, -1, 0))
    for _ in range(14):
        r2 = a * a + b * b
        if r2 > .97:
            a, b = a * math.sqrt(.97 / r2), b * math.sqrt(.97 / r2)
        q = _head_shape(Vector((a, -math.sqrt(1 - min(.97, a * a + b * b)), b)))
        a += (x - q.x * HEAD_R[0]) / HEAD_R[0]
        b += (z - q.z * HEAD_R[2]) / HEAD_R[2]
    return q.y * HEAD_R[1]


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
    def __init__(self, outfit="explorer"):
        self.outfit = outfit
        skin, white = _skin(), _plain("sclera", (.86, .85, .82), .16, .6)
        jacket, trouser, boot = _cloth("jacket", AMBER), _cloth("trouser", (.075, .085, .095)), _plain("boot", (.085, .036, .016), .5, .2)
        scarf, shirt, leather = _cloth("scarf", TEAL, 45), _cloth("shirt", (.62, .56, .45)), _plain("leather", (.13, .055, .022), .5, .15)
        hairm = _plain("hair", (.030, .013, .007), .42, .1)
        brass = _plain("brass", (.80, .50, .18), .25)
        brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1
        self.root = st.empty("host")
        self.hip = st.empty("hip", (0, 0, .62), self.root)
        self.chest = st.empty("chest", (0, 0, .10), self.hip)
        self.neck = st.empty("neck", (0, 0, .47), self.chest)
        # body ------------------------------------------------------------------
        torso = st.lathe("torso", [(0, -.14), (.15, -.14), (.215, -.10), (.232, .0), (.222, .12), (.215, .24), (.195, .35), (.145, .43), (.09, .47), (0, .48)], jacket, 40, self.chest)
        torso.scale = (1.06, .84, 1)
        st.lathe("hem", [(.224, -.115), (.248, -.105), (.248, -.055), (.226, -.045)], jacket, 40, self.chest).scale = (1.06, .84, 1)
        st.box("zip", (.010, .010, .44), (0, -.186, .13), leather, .003, (math.radians(-5), 0, 0), self.chest)
        pack = _ball("pack", (.19, .125, .235), _cloth("pack", (.10, .115, .05)), (0, .255, .17), self.chest, 32, lambda p: Vector([math.copysign(abs(c) ** .62, c) for c in p]))
        st.tube("roll", [(-.20, .25, .43), (0, .25, .43), (.20, .25, .43)], .062, scarf, self.chest)
        st.lathe("scarf", [(.075, .39), (.15, .385), (.178, .42), (.165, .465), (.125, .495), (.07, .49)], scarf, 40, self.chest).scale = (1.05, .98, 1)
        self.tail = st.empty("tail", (.075, -.155, .425), self.chest)
        st.mesh_obj("tailcloth", [(-.030, 0, .03), (.030, 0, .03), (.045, -.012, -.09), (-.045, -.012, -.09), (.052, -.004, -.20), (-.030, -.004, -.17)], [(0, 1, 2, 3), (3, 2, 4, 5)], scarf, False, self.tail).modifiers.new("s", "SOLIDIFY").thickness = .018
        st.lathe("pelvis", [(0, -.15), (.10, -.14), (.185, -.07), (.205, .0), (.20, .05), (0, .06)], trouser, 32, self.hip).scale = (1.04, .86, 1)
        # head ------------------------------------------------------------------
        self.head = st.empty("head", (0, -.01, .315), self.neck)
        st.tube("neckm", [(0, .01, -.06), (0, 0, .05), (0, 0, .12)], .075, skin, self.neck)
        self.skull = _ball("skull", HEAD_R, skin, (0, 0, 0), self.head, 72, _head_shape)
        for s in (-1, 1):
            _ball("ear", (.036, .055, .070), skin, (s * .325, .02, -.03), self.head, 24)
        _ball("nose", (.026, .024, .021), skin, (0, _face_y(0, -.070) - .004, -.070), self.head, 20)
        # simple glossy eyes that slide over the face to look around and squash to blink
        dark, glint = _plain("eye", (.010, .007, .006), .10, 1), st.glow("glint", (1, 1, 1), 1.6)
        self.eyes, self.brows = [], []
        for s in (-1, 1):
            eye = st.empty("eye", (s * .118, _face_y(s * .118, .015), .015), self.head)
            _ball("pupil", (.040, .016, .056), dark, (0, 0, 0), eye, 32)
            _ball("glint", (.0115, .005, .0125), glint, (-.012, -.0145, .021), eye, 14)
            self.eyes.append((eye, s))
            br = st.empty("brow", (s * .122, _face_y(s * .122, .125) - .004, .125), self.head)
            st.tube("browm", [(-s * .045, -.002, -.002), (-s * .015, -.006, .006), (s * .018, -.003, .006), (s * .050, .010, -.005)], .0105, hairm, br, taper=lambda t: 1.1 - .5 * t)
            self.brows.append((br, s))
        self._mouth(skin)
        self._hair(hairm)
        if outfit == "cap":
            self._cap(jacket)
        if outfit == "helmet":
            self._helmet(brass)
        # limbs -------------------------------------------------------------------
        self.L = {}
        for s, k in ((-1, "R"), (1, "L")):
            sh, hp = Vector((s * .205, .0, .335)), Vector((s * .095, 0, -.04))
            self.L["arm" + k] = (Limb("arm", .074, .060, jacket, self.chest, (sh, sh + Vector((s * .1, 0, -.2)), sh + Vector((s * .1, -.1, -.4)))), sh, s)
            self.L["leg" + k] = (Limb("leg", .094, .072, trouser, self.root, (hp + Vector((0, 0, .62)), Vector((s * .11, -.02, .33)), Vector((s * .11, 0, .10)))), hp, s)
            _ball("shoulder", (.088, .080, .088), jacket, sh, self.chest, 24)
            hand = st.empty("hand" + k, parent=self.chest)
            cuff = st.lathe("cuff", [(.050, .030), (.072, .026), (.076, -.012), (.052, -.018)], jacket, 28, hand)
            cuff.location.z = .012
            self._hand(hand, skin, s)
            foot = st.empty("foot" + k, parent=self.root)
            _ball("bootm", (.092, .150, .086), boot, (0, -.052, .0), foot, 36, lambda p: Vector((p.x * (1 + .10 * max(0, -p.y)), p.y, max(p.z, -.66))))
            _ball("solem", (.100, .160, .024), leather, (0, -.053, -.052), foot, 36, lambda p: Vector((p.x * (1 + .10 * max(0, -p.y)), p.y, max(-.8, min(.8, p.z)))))
            st.lathe("shaft", [(.076, -.02), (.088, .02), (.092, .12), (.098, .135), (.090, .15), (.070, .15)], boot, 28, foot)
            setattr(self, "hand" + k, hand)
            setattr(self, "foot" + k, foot)

    # ---------------------------------------------------------------- parts
    def _mouth(self, skin):
        """Dark cavity with lips, teeth and tongue; shape keys are the phoneme and emotion controls."""
        inner, lipm = _plain("mouthin", (.040, .006, .006), .6), _plain("lips", (.33, .10, .06), .5)
        tongue = _plain("tongue", (.42, .09, .08), .4)
        N = 40

        def outline(w, up, dn, smile, off=0.0):
            pts = []
            for i in range(N):
                a = TAU * i / N
                c, s = math.cos(a), math.sin(a)
                x = (w + off) * c
                z = (up + off if s > 0 else dn + off) * s * (1 - .25 * abs(c) ** 3) + smile * (abs(c) ** 1.7 - .35)
                pts.append((x, z - .165))
            return pts

        def on_face(pts, push):
            return [(x, _face_y(x, z) - push, z) for x, z in pts]

        shapes = {"Basis": (.046, .0030, .0030, .010), "A": (.040, .012, .036, .006), "E": (.052, .009, .016, .012), "O": (.022, .018, .022, .0),
                  "Smile": (.062, .0034, .0038, .024), "Wow": (.026, .022, .032, .0), "Worry": (.036, .0032, .0032, -.012)}
        cavity = {k: on_face(outline(*v), .0035) for k, v in shapes.items()}
        me_v = cavity["Basis"] + [tuple(sum(p[i] for p in cavity["Basis"]) / N for i in range(3))]
        cav = st.mesh_obj("cavity", me_v, [(i, (i + 1) % N, N) for i in range(N)], inner, parent=self.head)
        lip_v = lambda k: on_face(outline(*shapes[k]), .004) + on_face(outline(*shapes[k], .0022), .0050) + on_face(outline(*shapes[k], .0045), .001)
        lips = st.mesh_obj("lips", lip_v("Basis"), [(r * N + i, r * N + (i + 1) % N, (r + 1) * N + (i + 1) % N, (r + 1) * N + i) for r in range(2) for i in range(N)], lipm, parent=self.head)

        def bar(k, top):
            w, up, dn, sm = shapes[k]
            row, h = [], max(.0005, (up if top else dn) * (.55 if top else .62))
            for i in range(13):
                c = -1 + 2 * i / 12
                x = c * w * (.80 if top else .60)
                edge = (up if top else -dn) * math.sqrt(max(0, 1 - (x / w) ** 2)) * (1 - .25 * abs(x / w) ** 3) + sm * (abs(x / w) ** 1.7 - .35) - .165
                far = edge + (-h if top else h) * math.sqrt(max(0, 1 - (.98 * c) ** 2) if not top else 1 - .5 * c * c)
                row.append((x, edge, far))
            p = .0055 if top else .0050
            return [(x, _face_y(x, e) - p, e) for x, e, _ in row] + [(x, _face_y(x, f) - p, f) for x, _, f in row]

        fc = [(i, i + 1, i + 14, i + 13) for i in range(12)]
        tg = st.mesh_obj("tongue", bar("Basis", False), fc, tongue, parent=self.head)
        self.keys = []
        for o, fn in ((cav, lambda k: cavity[k] + [tuple(sum(p[i] for p in cavity[k]) / N for i in range(3))]), (lips, lip_v), (tg, lambda k: bar(k, False))):
            o.shape_key_add(name="Basis")
            for k in list(shapes)[1:]:
                kb = o.shape_key_add(name=k)
                for d, co in zip(kb.data, fn(k)):
                    d.co = co
            self.keys.append(o.data.shape_keys.key_blocks)

    def _hair(self, mat):
        """One clean sculpted shape: smooth cap, a hairline cut across the brow, and a side-swept fringe."""
        def shell(p):
            q = p * (1 + .05 * max(0, p.z))
            hair_z = .40 - .16 * p.x + .10 * p.x * p.x  # hairline, higher on one side
            if p.y < .10 and p.z < hair_z:
                q *= .80  # tuck under the skin
            elif p.y >= .10 and p.z < -.50:
                q *= .80
            return q
        _ball("hair", (HEAD_R[0] * 1.09, HEAD_R[1] * 1.10, HEAD_R[2] * 1.09), mat, (0, .006, .006), self.head, 128, shell).modifiers.new("s", "SMOOTH").iterations = 6
        for pts, r in (([(.20, -.205, .285), (.06, -.310, .285), (-.12, -.315, .215), (-.255, -.215, .115)], .066),
                       ([(.19, -.180, .315), (.03, -.270, .335), (-.14, -.265, .280), (-.285, -.150, .165)], .074),
                       ([(.15, -.230, .280), (.215, -.225, .225), (.270, -.175, .150), (.300, -.110, .070)], .050)):
            st.tube("sweep", pts, r, mat, self.head, taper=lambda t: 1.0 - .72 * t ** 1.6)

    def _cap(self, mat):
        hat = st.empty("cap", (0, .012, .10), self.head)
        hat.rotation_euler = (math.radians(-9), 0, 0)
        st.lathe("beanie", [(.366, .015), (.385, .03), (.385, .085), (.366, .10), (.362, .12), (.335, .20), (.27, .275), (.17, .325), (0, .345)], _cloth("beanie", TEAL, 45), 56, hat)

    def _helmet(self, brass):
        m, n, b = st.material("glass")
        lw = n.add("ShaderNodeLayerWeight", {"Blend": .22}).outputs["Facing"]
        g = n.add("ShaderNodeBsdfGlossy", {"Roughness": .03, "Color": (.75, .95, 1, 1)})
        mixf = n.math("ADD", n.math("MULTIPLY", n.math("POWER", lw, 2.0), .45), .015)
        mx = n.add("ShaderNodeMixShader", {0: mixf, 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: g.outputs[0]})
        n.link(mx.outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
        m.surface_render_method = "BLENDED"
        o = _ball("bubble", .500, m, (0, -.01, .03), self.head, 64)
        o.visible_shadow = False
        st.lathe("collar", [(.20, .40), (.29, .385), (.325, .42), (.32, .47), (.27, .495), (.20, .49)], brass, 48, self.chest)
        for i in range(8):
            a = TAU * i / 8
            _ball("bolt", .017, brass, (.325 * math.cos(a), .325 * math.sin(a), .445), self.chest, 12)
        for s in (-1, 1):
            st.lathe("tank", [(0, -.20), (.05, -.195), (.072, -.16), (.072, .14), (.05, .185), (.02, .20), (.02, .235), (0, .235)], brass, 28, self.chest).location = (s * .085, .36, .22)

    def _hand(self, hand, skin, s):
        _ball("palm", (.050, .034, .058), skin, (0, 0, -.060), hand, 24)
        self.fingers = getattr(self, "fingers", {})
        fs = []
        for i, x in enumerate((-.026, .0, .026)):
            j = st.empty("fj", (x, 0, -.103), hand)
            tip = -.064 - (.008 if i == 1 else 0)
            st.tube("finger", [(0, 0, .012), (0, -.004, -.030), (0, -.002, tip)], .0215, skin, j, taper=lambda t: 1.05 - .15 * t)
            _ball("tip", .0195, skin, (0, -.002, tip), j, 14)
            fs.append(j)
        t = st.empty("thumb", (-s * .044, -.010, -.052), hand)
        t.rotation_euler = (0, s * .75, 0)
        st.tube("thumbm", [(0, 0, .01), (0, -.006, -.026), (0, -.010, -.052)], .0195, skin, t, taper=lambda t: 1.05 - .15 * t)
        _ball("tip", .0177, skin, (0, -.010, -.052), t, 14)
        self.fingers["L" if s > 0 else "R"] = fs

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
            hp = Vector((0, 0, 1.55))
            d = ((inv @ tgt) - hp).normalized()
            gaze = gaze.lerp(d, .16).normalized()
            yaw, pitch = math.atan2(gaze.x, -gaze.y), math.asin(max(-1, min(1, gaze.z)))
            yaw = max(-.80, min(.80, yaw))
            P = POSES[action](t, dur, b1, b2, emph, talk)
            self.root_offset(P, f)
            k = lambda o, p, v: (setattr(o, p, v), o.keyframe_insert(p, frame=f))
            cr = P.get("chest", (0, 0, 0))
            k(self.hip, "location", Vector((0, 0, .62 + P.get("bob", 0))) + Vector(P.get("shift", (0, 0, 0))))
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
                ex = s * .118 + max(-.024, min(.024, yaw * .030 + (0 if at_cam else dart * .10)))
                ez = .015 + max(-.016, min(.016, pitch * .03))
                k(e, "location", Vector((ex, _face_y(ex, ez), ez)))
                k(e, "rotation_euler", Euler((0, 0, ex * 2.6)))
                k(e, "scale", Vector((1 + .12 * shut, 1, max(.07, size * (1 - .95 * shut)))))
            lift, ang = {"curious": (.016, .10), "amazed": (.046, .05), "worried": (.022, .34), "happy": (.022, .06)}[mood]
            for i, (br, s) in enumerate(self.brows):
                one = .020 * max(0, math.sin(t * .9 + ph)) * (i == 0) * (mood == "curious")
                k(br, "location", Vector((br.location.x, br.location.y, .125 + lift * .6 + one * .6 + .012 * emph)))
                k(br, "rotation_euler", Euler((0, s * ang * (1 if mood != "curious" else .6), 0)))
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
            h = Vector((h[0] * s, h[1], h[2]))
            el, end = _elbow(sh, h, .235, .235, Vector((s * bend[0], bend[1], bend[2])))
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
            ft = Vector((ft[0] * s, ft[1], ft[2]))
            top = Matrix.Translation(self.hip.location) @ self.hip.rotation_euler.to_matrix().to_4x4() @ hp
            kn, end = _elbow(top, ft + Vector((0, 0, .13)), .245, .25, Vector((s * .12, -1, .1)))
            leg.pose(top, kn, end, f)
            foot = getattr(self, "foot" + side)
            foot.location, foot.rotation_euler = end - Vector((0, 0, .055)), Euler((tilt, 0, s * .18))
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
