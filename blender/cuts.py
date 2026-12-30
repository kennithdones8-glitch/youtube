"""Extra camera angles inside one shot, so the picture changes every couple of seconds like a film."""
import bpy
from mathutils import Matrix, Vector

import studio as st


def _aim(cam, pos, at, f):
    cam.location, cam.rotation_euler = pos, (at - pos).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)


def _room(a, b):
    """How much of the way from a to b is open (0 to 1), stopping short of a wall. Small things such as snow or twigs do not count."""
    way = b - a
    L, at, gone = way.length, a.copy(), 0.0
    if L < 1e-4:
        return 1.0
    way.normalize()
    scn, deps = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    for _ in range(24):
        hit, where, _n, _i, o, _m = scn.ray_cast(deps, at, way, distance=L + .5 - gone)
        if not hit:
            return 1.0
        if max(o.dimensions) > 3:
            return max(0.0, min(1.0, ((where - a).length - .5) / L))
        at = where + way * .01
        gone = (at - a).length
        if gone > L + .5:
            break
    return 1.0


def build(plan, frames):
    """plan: [[first frame, "main" | "face" | "detail"], ...]. Returns the camera to use for each entry."""
    scn, main = bpy.context.scene, bpy.context.scene.camera
    root = bpy.data.objects.get("host")
    out = []
    for i, (f0, kind) in enumerate(plan):
        if kind == "main" or (kind == "face" and not root):
            out.append((f0, main))
            continue
        f1 = plan[i + 1][0] if i + 1 < len(plan) else frames
        cd = main.data.copy()
        cd.animation_data_clear()
        cam = st.link(bpy.data.objects.new("cut", cd))
        k = root.matrix_world.to_scale().x if root else 1.0
        cd.lens = 50 if kind == "face" else main.data.lens * 1.75
        scn.frame_set((f0 + f1) // 2)
        M = main.matrix_world.copy()
        hero0 = root.matrix_world @ Vector((0, 0, 1.2)) if root else M @ Vector((-1, 0, -4))  # without Milo: a step to the right
        goal = st.FRAMING.get("hero") or st.FRAMING.get("target")  # hero: what the detail angle centres on
        goal = Vector(goal) if goal else M @ Vector((0, .9, -8))
        detail, keep = [], 1.0
        for f in range(f0, f1 + 1, 2):
            scn.frame_set(min(f, frames - 1))
            u = (f - f0) / max(1, f1 - f0)
            if kind == "face":  # close on him, from a little to one side, easing in
                c = root.matrix_world @ Vector((0, 0, 1.30))
                d = M.translation - c
                d.z *= .55
                d = Matrix.Rotation(.22 if i % 2 else -.22, 3, "Z") @ d.normalized()
                pos = c + d * 5.0 * k * (1.06 - .12 * u)
                _aim(cam, pos, c, f)
            else:  # the thing the story is about, past his shoulder
                d = goal - M.translation
                side = d.cross(Vector((0, 0, 1))).normalized()
                s = -1 if (hero0 - M.translation).dot(side) > 0 else 1
                go = side * s * d.length * (.10 + .05 * u) + d * .06 * u
                keep = min(keep, _room(M.translation, M.translation + go))
                detail.append((f, M.translation.copy(), go, goal + side * s * d.length * .035))
        for f, a, go, at in detail:  # one share for the whole angle, so the move stays smooth: a wall in the way would make the picture black
            _aim(cam, a + go * keep, at, f)
        cd.dof.focus_object = None
        cd.dof.focus_distance = 5.0 * k if kind == "face" else (goal - M.translation).length
        cd.dof.aperture_fstop = main.data.dof.aperture_fstop * (1.6 if kind == "face" else 1.2)
        out.append((f0, cam))
    scn.camera = main
    scn.frame_set(0)
    return out


def camera_at(angles, f):
    return [c for f0, c in angles if f0 <= f][-1]


def cast(plan, root):
    """Returns a function that clears Milo from the frame during detail angles, where the edge would slice him in half."""
    mine, todo = [], [root] if root else []
    while todo:
        o = todo.pop()
        mine.append((o, o.hide_render))
        todo += o.children

    def at(f):
        off = [k for f0, k in plan if f0 <= f][-1] == "detail"
        for o, was in mine:
            o.hide_render = was or off
    return at
