"""Creature engine: describe an animal as limbs of (point, radius) and get one seamless, rigged, animated body.

Limbs are fused by voxel remeshing, so joints look sculpted rather than assembled. Skin weights come from
distance to each bone, which keeps the result identical every time.
"""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

import studio as st
from studio import TAU


def _capsules(chain, squash, seg=20):
    """Overlapping rings and end caps along one limb."""
    v, f = [], []
    pts = [(Vector(p), r) for p, r in chain]
    path = []
    for (a, ra), (b, rb) in zip(pts, pts[1:]):
        n = max(3, int((b - a).length / max(.03, min(ra, rb)) * 3))
        path += [(a.lerp(b, i / n), ra + (rb - ra) * st.smooth(i / n)) for i in range(n)]
    path.append(pts[-1])
    a, b = path[0], path[-1]
    d0, d1 = (path[1][0] - a[0]).normalized(), (b[0] - path[-2][0]).normalized()
    path = [(a[0] - d0 * a[1] * k, a[1] * math.sqrt(1 - k * k)) for k in (.98, .8, .5)] + path + [(b[0] + d1 * b[1] * k, b[1] * math.sqrt(1 - k * k)) for k in (.5, .8, .98)]
    for i, (p, r) in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)][0] - path[max(i - 1, 0)][0]).normalized()
        side = t.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > .2 else Vector((1, 0, 0))
        up = side.cross(t)
        v += [p + side * r * squash * math.cos(TAU * j / seg) + up * r * math.sin(TAU * j / seg) for j in range(seg)]
        if i:
            f += [((i - 1) * seg + j, (i - 1) * seg + (j + 1) % seg, i * seg + (j + 1) % seg, i * seg + j) for j in range(seg)]
    f += [tuple(reversed(range(seg))), tuple(range(len(v) - seg, len(v)))]
    return v, f


class Creature:
    def __init__(self, name, chains, mat, voxel=.05, smooth=6):
        """chains: {limb: dict(pts=[(point, radius)...], squash=1, on=(limb, joint) or None)}"""
        v, f, self.bones, self.order = [], [], {}, []
        for c in chains.values():
            cv, cf = _capsules(c["pts"], c.get("squash", 1))
            f += [tuple(i + len(v) for i in q) for q in cf]
            v += cv
        o = st.mesh_obj(name, v, f, mat)
        m = o.modifiers.new("r", "REMESH")
        m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", voxel, True
        s = o.modifiers.new("s", "SMOOTH")
        s.factor, s.iterations = .5, smooth
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        o.modifiers.clear()
        o.data = me
        if not me.materials:
            me.materials.append(mat)
        me.shade_smooth()
        self.obj = o
        arm = bpy.data.armatures.new(name + "rig")
        self.rig = st.link(bpy.data.objects.new(name + "rig", arm))
        bpy.context.view_layer.objects.active = self.rig
        bpy.ops.object.mode_set(mode="EDIT")
        segs = []
        for limb, c in chains.items():
            prev = None
            for i, ((a, ra), (b, rb)) in enumerate(zip(c["pts"], c["pts"][1:])):
                e = arm.edit_bones.new(f"{limb}.{i}")
                e.head, e.tail = a, b
                e.parent = prev or (arm.edit_bones.get(f"{c['on'][0]}.{c['on'][1]}") if c.get("on") else None)
                prev = e
                segs.append((f"{limb}.{i}", Vector(a), Vector(b), ra, rb))
        bpy.ops.object.mode_set(mode="OBJECT")
        groups = {n: o.vertex_groups.new(name=n) for n, *_ in segs}
        for vert in me.vertices:
            w = []
            for n, a, b, ra, rb in segs:
                ab = b - a
                t = max(0, min(1, (vert.co - a).dot(ab) / ab.length_squared))
                d = (vert.co - a - ab * t).length / (ra + (rb - ra) * t)  # in units of limb thickness
                w.append((1 / (d + .08) ** 6, n))
            w = sorted(w, reverse=True)[:3]
            tot = sum(x for x, _ in w)
            for x, n in w:
                if x / tot > .02:
                    groups[n].add([vert.index], x / tot, "REPLACE")
        o.parent = self.rig
        o.modifiers.new("a", "ARMATURE").object = self.rig
        self.rest = {b.name: b.bone.matrix_local.to_quaternion() for b in self.rig.pose.bones}

    def turn(self, bone, axis, angle, frame):
        """Rotate a joint about a creature-space axis (x = side, z = up)."""
        b, q = self.rig.pose.bones[bone], self.rest[bone]
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = q.inverted() @ Quaternion(axis, angle) @ q
        b.keyframe_insert("rotation_quaternion", frame=frame)

    def attach(self, obj, bone):
        """Pin a hard part (eye, tooth, claw) placed in creature space to a joint."""
        obj.parent, obj.parent_type, obj.parent_bone = self.rig, "BONE", bone
        b = self.rig.data.bones[bone]
        obj.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()


def hide(name, dark, light, belly, scale=3.0):
    """Scaly skin: cell relief, broken-up colour, paler underside."""
    m = st.surface(name, dark, light, (.5, .75), scale, .35, 26, bump_dist=.03)
    n, b = st.Nodes(m.node_tree), m.node_tree.nodes["Principled BSDF"]
    base = b.inputs["Base Color"].links[0].from_socket
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    nz = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]
    under = n.add("ShaderNodeMapRange", {"Value": nz, "From Min": -.15, "From Max": -.85}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: under, 6: base, 7: (*belly, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    vor = n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 22.0}, feature="DISTANCE_TO_EDGE").outputs[0]
    old = b.inputs["Normal"].links[0].from_node
    n.link(n.add("ShaderNodeBump", {"Height": n.math("MINIMUM", vor, .12), "Strength": .55, "Distance": .05, "Normal": old.outputs[0]}).outputs[0], b.inputs["Normal"])
    return m


def _eye(cr, at, r, bone, iris=(.75, .38, .03)):
    dark = st.glow("pupil", (0, 0, 0), 0)
    m, _, b = st.material("eye")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value = (*iris, 1), .1, 1
    for s in (-1, 1):
        for rr, off, mt in ((r, 0, m), (r * .55, .58, dark)):
            prof = [(rr * math.sin(math.pi * i / 16), -rr * math.cos(math.pi * i / 16)) for i in range(17)]
            e = st.lathe("eye", prof, mt, 24)
            e.location = (s * (at[0] + off * r), at[1], at[2])
            cr.attach(e, bone)


def trex(mat):
    """Faces -Y. About 4 units tall, 9 long: horizontal spine, deep skull, tiny two-fingered arms."""
    leg = lambda s: dict(on=("spine", 0), squash=.72, pts=[((s * .42, .15, 2.45), .56), ((s * .62, -.38, 1.62), .36), ((s * .60, .34, .82), .19), ((s * .60, .02, .20), .16)])
    foot = lambda s, dx: dict(on=("leg" + s, 2), pts=[(((1 if s == "L" else -1) * .60, .04, .16), .13), (((1 if s == "L" else -1) * (.60 + dx), -.52, .09), .075)])
    c = {"spine": dict(squash=.86, pts=[((0, .55, 2.65), .72), ((0, -.55, 2.68), .80), ((0, -1.45, 2.95), .52), ((0, -1.95, 3.50), .36), ((0, -2.25, 3.75), .36)]),
         "skull": dict(on=("spine", 3), squash=.74, pts=[((0, -2.20, 3.86), .42), ((0, -2.75, 3.88), .36), ((0, -3.45, 3.78), .23)]),
         "jaw": dict(on=("spine", 3), squash=.86, pts=[((0, -2.25, 3.52), .20), ((0, -2.80, 3.33), .15), ((0, -3.32, 3.30), .10)]),
         "tail": dict(on=("spine", 0), squash=.85, pts=[((0, .70, 2.65), .64), ((0, 1.9, 2.72), .42), ((0, 3.1, 2.85), .25), ((0, 4.3, 2.95), .12), ((0, 5.2, 3.0), .04)])}
    for k, s in (("L", 1), ("R", -1)):
        c["leg" + k] = leg(s)
        for i, dx in enumerate((-.20, .0, .20)):
            c[f"toe{k}{i}"] = foot(k, dx)
        c["arm" + k] = dict(on=("spine", 1), pts=[((s * .36, -1.40, 2.55), .13), ((s * .44, -1.42, 2.20), .085), ((s * .40, -1.72, 2.12), .055)])
    cr = Creature("trex", c, mat, .055, 7)
    ivory, claw = st.surface("ivory", (.55, .45, .28), (.80, .72, .54), (.25, .4), 6), st.surface("claw", (.02, .015, .012), (.08, .06, .045), (.25, .45), 5)
    cone = lambda r, h, mt: st.lathe("spike", [(r, 0), (r * .72, h * .5), (0, h)], mt, 10)
    for i in range(11):
        t = i / 10
        for s in (-1, 1):
            w, y = .235 - .10 * t, -2.62 - .92 * t
            for up in (True, False):
                k = cone(.026, (.15 + .05 * math.sin(i * 2.3)) * (1 if up else .75), ivory)
                k.location = (s * w * (1 if up else .78), y + (0 if up else .06), (3.64 - .05 * t) if up else (3.42 - .03 * t))
                k.rotation_euler = (math.pi if up else 0, 0, 0)
                cr.attach(k, "skull.1" if up else "jaw.1")
    for k, s in (("L", 1), ("R", -1)):
        for i, dx in enumerate((-.20, .0, .20)):
            q = cone(.055, .20, claw)
            q.location, q.rotation_euler = (s * .60 + s * dx * 1.05, -.54, .09), (math.radians(100), 0, 0)
            cr.attach(q, f"toe{k}{i}.0")
    _eye(cr, (.285, -2.52, 4.02), .060, "skull.0")
    return cr


def sauropod(mat):
    """Long-necked giant, faces -Y. About 7 units tall at the head."""
    c = {"spine": dict(squash=.90, pts=[((0, 1.3, 2.75), 1.05), ((0, .1, 2.80), 1.22), ((0, -1.2, 3.0), .95)]),
         "neck": dict(on=("spine", 1), pts=[((0, -1.35, 3.1), .82), ((0, -2.15, 4.0), .47), ((0, -2.65, 5.1), .34), ((0, -3.05, 6.1), .27), ((0, -3.45, 6.75), .23)]),
         "head": dict(on=("neck", 3), squash=.85, pts=[((0, -3.50, 6.85), .25), ((0, -3.95, 6.76), .20), ((0, -4.20, 6.70), .15)]),
         "tail": dict(on=("spine", 0), pts=[((0, 1.6, 2.75), .90), ((0, 3.2, 2.35), .48), ((0, 5.0, 1.9), .24), ((0, 6.8, 1.75), .11), ((0, 8.4, 1.9), .03)])}
    for k, s in (("L", 1), ("R", -1)):
        c["fore" + k] = dict(on=("spine", 1), pts=[((s * .62, -1.0, 2.5), .50), ((s * .72, -.95, 1.35), .30), ((s * .72, -1.0, .25), .30)])
        c["hind" + k] = dict(on=("spine", 0), pts=[((s * .66, 1.35, 2.4), .62), ((s * .76, 1.20, 1.25), .36), ((s * .76, 1.35, .25), .33)])
    cr = Creature("sauropod", c, mat, .085, 6)
    _eye(cr, (.185, -3.68, 6.93), .045, "head.0", (.30, .14, .04))
    return cr


def deinocheirus(mat, plume=None):
    """Faces -Y. The real owner of the giant arms: duck bill, tall ridge of a back, pot belly, huge hands, tail fan."""
    c = {"spine": dict(squash=.92, pts=[((0, .70, 2.42), .78), ((0, -.10, 2.36), .92), ((0, -1.05, 2.52), .62), ((0, -1.62, 2.98), .33), ((0, -1.98, 3.62), .24), ((0, -2.22, 4.02), .22)]),
         "hump": dict(on=("spine", 0), squash=.34, pts=[((0, 1.15, 3.02), .36), ((0, .55, 3.52), .50), ((0, -.10, 3.60), .50), ((0, -.72, 3.12), .36)]),
         "skull": dict(on=("spine", 4), squash=.80, pts=[((0, -2.22, 4.14), .235), ((0, -2.55, 4.12), .175), ((0, -2.98, 4.02), .125)]),
         "bill": dict(on=("skull", 1), squash=2.5, pts=[((0, -2.90, 4.00), .080), ((0, -3.14, 3.95), .072), ((0, -3.26, 3.92), .048)]),
         "jaw": dict(on=("spine", 4), squash=.95, pts=[((0, -2.24, 3.92), .15), ((0, -2.60, 3.80), .135), ((0, -2.98, 3.84), .075)]),
         "jawtip": dict(on=("jaw", 1), squash=2.4, pts=[((0, -2.92, 3.85), .055), ((0, -3.18, 3.83), .040)]),
         "tail": dict(on=("spine", 0), squash=.88, pts=[((0, .95, 2.45), .66), ((0, 1.9, 2.42), .42), ((0, 2.9, 2.42), .27), ((0, 3.9, 2.50), .16), ((0, 4.8, 2.62), .08)])}
    for k, s in (("L", 1), ("R", -1)):
        c["leg" + k] = dict(on=("spine", 0), squash=.80, pts=[((s * .44, .35, 2.25), .56), ((s * .60, -.15, 1.42), .33), ((s * .60, .42, .72), .19), ((s * .60, .15, .18), .16)])
        for i, dx in enumerate((-.20, .0, .20)):
            c[f"toe{k}{i}"] = dict(on=("leg" + k, 2), pts=[((s * .60, .15, .16), .13), ((s * .60 + dx, -.36, .10), .095)])
        c["arm" + k] = dict(on=("spine", 1), pts=[((s * .48, -1.10, 2.35), .22), ((s * .74, -.92, 1.62), .145), ((s * .66, -1.50, 1.36), .105), ((s * .64, -1.72, 1.16), .095)])
        for i, dx in enumerate((-.10, 0, .10)):
            c[f"finger{k}{i}"] = dict(on=("arm" + k, 2), pts=[((s * .64 + dx * .8, -1.72, 1.14), .058), ((s * .64 + dx * 1.4, -1.86, .84), .042)])
    cr = Creature("deinocheirus", c, mat, .050, 6)
    dark = st.surface("claw", (.02, .015, .012), (.10, .075, .055), (.25, .45), 5)
    for k, s in (("L", 1), ("R", -1)):
        for i, dx in enumerate((-.10, 0, .10)):
            x = s * .64 + dx * 1.4
            q = st.tube("claw", [(x, -1.86, .84), (x, -1.93, .72), (x, -1.90, .60), (x, -1.80, .52)], .040, dark, None, lambda t: 1.1 - 1.0 * t)
            cr.attach(q, f"finger{k}{i}.0")
        for i, dx in enumerate((-.20, 0, .20)):
            q = st.tube("hoof", [(s * .60 + dx, -.38, .10), (s * .60 + dx, -.47, .08), (s * .60 + dx, -.54, .05)], .075, dark, None, lambda t: 1.0 - .55 * t)
            cr.attach(q, f"toe{k}{i}.0")
    if plume:
        import random
        r = random.Random(3)

        def feather(a, d, ln, w):
            a, d = Vector(a), Vector(d).normalized()
            side = d.cross(Vector((0, 0, 1))).normalized()
            v = [a, a + d * ln * .35 + side * w, a + d * ln * .8 + side * w * .8, a + d * ln, a + d * ln * .8 - side * w * .8, a + d * ln * .35 - side * w]
            return v
        def fan(name, fs, bone):
            v, f = [], []
            for q in fs:
                f.append(tuple(range(len(v), len(v) + 6)))
                v += q
            cr.attach(st.mesh_obj(name, v, f, plume, False), bone)
        fan("tailfan", [feather((0, 4.55 + .02 * abs(i), 2.60 + .004 * i), (math.sin(i * .115), math.cos(i * .115), .10 + .05 * math.cos(i * .3)), 1.05 - .010 * i * i * .3, .085) for i in range(-9, 10)], "tail.3")
        for k, s in (("L", 1), ("R", -1)):
            fan("cuff", [feather((s * (.76 - .10 * u), -.92 - .58 * u, 1.62 - .26 * u), (s * .35 + r.uniform(-.1, .1), .9, -.75), .46 - .14 * u, .045) for u in [i / 12 for i in range(13)]], f"arm{k}.1")
        fan("crest", [feather((r.uniform(-.03, .03), -1.70 - .52 * u, 3.28 + .98 * u), (r.uniform(-.25, .25), .8, .75), .26, .026) for u in [i / 22 for i in range(23)]], "spine.3")
    _eye(cr, (.165, -2.36, 4.24), .042, "skull.0", (.62, .30, .03))
    return cr


X, Z = (1, 0, 0), (0, 0, 1)


def roar(cr, frames, fps, at=.35):
    """T. rex: weight shift, breathing, a slow look, then the roar."""
    for f in range(0, frames + 1, 2):
        t = f / fps
        u = t - at * frames / fps
        r = st.smooth((u + .5) / .5) * (1 - st.smooth((u - 1.3) / .6))
        shake = r * .035 * math.sin(t * 34)
        b = math.sin(t * 1.9)
        cr.turn("spine.1", X, .02 * b - .05 * r, f)
        cr.turn("spine.2", X, .03 * b + .13 * r, f)
        cr.turn("spine.3", X, -.06 * r + .02 * b, f)
        cr.turn("skull.0", Z, .16 * math.sin(t * .8) * (1 - r) + shake, f)
        cr.turn("jaw.0", X, .10 + .02 * b + .42 * r, f)
        for i in range(4):
            cr.turn(f"tail.{i}", Z, (.07 + .04 * i) * math.sin(t * 1.3 - i * .7), f)
        for s in "LR":
            cr.turn(f"arm{s}.1", X, .12 * math.sin(t * 2.4 + (s == "L")), f)


def graze(cr, frames, fps, phase=0.0):
    """Sauropod: slow swaying neck and tail."""
    for f in range(0, frames + 1, 3):
        t = f / fps + phase
        for i in range(4):
            cr.turn(f"neck.{i}", Z, .07 * math.sin(t * .55 - i * .35), f)
            cr.turn(f"tail.{i}", Z, .10 * math.sin(t * .7 - i * .6), f)
        cr.turn("neck.1", X, .05 * math.sin(t * .4), f)
        cr.turn("head.0", X, .10 * math.sin(t * .9), f)


def forage(cr, frames, fps, phase=0.0, show=False):
    """Deinocheirus: wades, sweeps those hands through the weeds, dips the bill, lifts it dripping to look around."""
    for f in range(0, frames + 1, 2):
        t = f / fps + phase
        dip = .5 + .5 * math.sin(t * .95 - 1.2)
        dip = st.smooth(dip) * (.30 if show else 1)
        b = math.sin(t * 1.7)
        cr.turn("spine.0", X, .02 * b + .06 * dip, f)
        cr.turn("spine.1", X, .10 * dip, f)
        cr.turn("spine.2", X, .28 * dip + .02 * b, f)
        cr.turn("spine.3", X, .34 * dip, f)
        cr.turn("spine.4", X, .22 * dip, f)
        cr.turn("spine.3", Z, .12 * math.sin(t * .6), f) if show else None
        cr.turn("skull.0", X, -.38 * dip + .05 * b, f)
        cr.turn("jaw.0", X, -.38 * dip + .05 * b + .10 + .10 * max(0, math.sin(t * 5.2)) * (1 - dip * .5), f)
        for i in range(4):
            cr.turn(f"tail.{i}", Z, (.06 + .04 * i) * math.sin(t * 1.1 - i * .6), f)
        for s, q in (("L", 0), ("R", math.pi * .8)):
            w = math.sin(t * 1.5 + q)
            cr.turn(f"arm{s}.0", X, -.22 - .26 * w, f)
            cr.turn(f"arm{s}.1", X, -.20 + .30 * math.sin(t * 1.5 + q - .7), f)
            cr.turn(f"arm{s}.2", X, .20 * math.sin(t * 1.5 + q - 1.4), f)
            for i in range(3):
                cr.turn(f"finger{s}{i}.0", X, .22 * math.sin(t * 1.5 + q - 1.9 - .15 * i), f)
