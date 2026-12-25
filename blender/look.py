"""The house look: one world, one light. Applied after the set and Milo are in place, so every scene gets it the same way.

"storybook" calms the set down to soft, hand-made shapes that match him; "cinema" keeps the detail and lets the lens do it.
"""

import math

import bpy
from mathutils import Vector

import studio as st


def _family(o):
    yield o
    for c in o.children:
        yield from _family(c)


def _mats(objs):
    return {m for o in objs if getattr(o, "data", None) and hasattr(o.data, "materials") for m in o.data.materials if m and m.use_nodes}


def velvet():
    """Milo as a soft black toy: still black, but the light of the set now runs along his edges and fills his shape."""
    for m in bpy.data.materials:
        if not m.name.startswith("fur") or not m.use_nodes:
            continue
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (.0026, .0026, .0034, 1)
        b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .50, .34
        b.inputs["Sheen Weight"].default_value, b.inputs["Sheen Roughness"].default_value = .045, .35
        e = b.inputs["Emission Color"]
        if e.is_linked:  # the drawn face: mostly lit by the set, with just enough glow of its own to read in the dark
            m.node_tree.links.new(e.links[0].from_socket, b.inputs["Base Color"])
            b.inputs["Emission Strength"].default_value = .60


def fuzz(mine, ctx):
    """Short plush fur (still pictures only for now: the bending arms and legs are frozen into meshes)."""
    bpy.context.scene.frame_set(ctx.only)
    hm = bpy.data.materials.new("plush")
    hm.use_nodes = True
    t = hm.node_tree
    h = t.nodes.new("ShaderNodeBsdfHairPrincipled")
    h.parametrization = "COLOR"
    h.inputs["Color"].default_value = (.012, .012, .016, 1)
    h.inputs["Roughness"].default_value, h.inputs["Radial Roughness"].default_value = .38, .5
    t.links.new(h.outputs[0], next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
    dg = bpy.context.evaluated_depsgraph_get()
    for o in list(mine):
        if o.type not in ("MESH", "CURVE") or not o.data.materials or not o.data.materials[0] or not o.data.materials[0].name.startswith("fur"):
            continue
        if o.type == "CURVE":
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            q = st.link(bpy.data.objects.new("limbfur", me), o.parent)
            q.matrix_world = o.matrix_world.copy()
            o.hide_render, o = True, q
        for pp in o.data.polygons:
            pp.use_smooth = True
        for m in o.data.materials:  # skin under the fur: as dark as the fur, so the face melts into it
            b = m.node_tree.nodes.get("Principled BSDF")
            if b:
                for ln in list(b.inputs["Base Color"].links):
                    m.node_tree.links.remove(ln)
                b.inputs["Base Color"].default_value = (.0035, .0035, .0045, 1)
                b.inputs["Specular IOR Level"].default_value = .12
                b.inputs["Emission Strength"].default_value = .5 if b.inputs["Emission Color"].is_linked else 0
        g = o.vertex_groups.new(name="len")
        for v in o.data.vertices:
            w = 1.0
            if o.name.startswith("skull") and v.co.y < -.1:  # shorter on the painted face, none over the eyes
                e = math.hypot(v.co.x / .40, (v.co.z + .20) / .235)  # the drawn face stays clear; fur thickens around it
                w = max(0, min(1, (e - .74) / .62))
            g.add([v.index], w, "REPLACE")
        area = sum(p.area for p in o.data.polygons)
        o.modifiers.new("fur", "PARTICLE_SYSTEM")
        ps = o.particle_systems[0]
        ps.vertex_group_length = ps.vertex_group_density = "len"
        s = ps.settings
        o.data.materials.append(hm)
        s.material = len(o.data.materials)
        s.type, s.count, s.hair_length, s.hair_step = "HAIR", int(9000 * area), .040, 3
        s.child_type, s.child_percent, s.rendered_child_count = "INTERPOLATED", 1, 14
        s.roughness_1, s.roughness_endpoint = .012, .02
        s.root_radius, s.tip_radius, s.radius_scale = .9, .15, .0032
        s.brownian_factor, s.tangent_factor = .006, .004
    bpy.context.view_layer.update()


def calm(mats, k):
    """Pull painted-on noise towards each material's own average colour and soften bumps."""
    for m in mats:
        for n in m.node_tree.nodes:
            if n.type == "VALTORGB":
                els = n.color_ramp.elements
                mean = [sum(e.color[i] for e in els) / len(els) for i in range(3)]
                for e in els:
                    e.color = [e.color[i] + (mean[i] - e.color[i]) * k for i in range(3)] + [e.color[3]]
            elif n.type == "BUMP":
                n.inputs["Strength"].default_value *= 1 - k


def apply(style, name, ctx, light):
    scn, cam = bpy.context.scene, bpy.context.scene.camera
    root = bpy.data.objects.get("host")
    mine = set(_family(root)) if root else set()
    for o in list(scn.objects):
        if o.name.startswith("mote"):
            o.hide_render = True
    if not root:
        return
    velvet()
    g = bpy.data.materials.get("glass")  # clearer diving bubble: only its rim should show
    if g:
        for n in g.node_tree.nodes:
            if n.type == "MATH" and n.operation == "MULTIPLY":
                n.inputs[1].default_value = .16
    k = root.scale.x
    bpy.context.view_layer.update()
    c = root.matrix_world @ Vector((0, 0, 1.15))
    to = (cam.matrix_world.translation - c)
    dist = to.length
    to.normalize()
    side = Vector((-to.y, to.x, 0)).normalized()
    key, rim, power = light
    for sgn, col, e in ((1, rim, 210), (-1, key, 190)):  # both edges, from behind, in the colours of the set
        a = st.light("AREA", c + (-to * 1.7 + side * sgn * 1.35 + Vector((0, 0, .75))) * k, c, e * max(.7, power) * k * k, tuple(x ** 2.2 for x in col), 1.1 * k)
        a.visible_glossy = False
    f = st.light("AREA", c + (to * 1.6 + Vector((0, 0, -.95))) * k, c, 9 * max(.7, power) * k * k, key, 1.6 * k)  # bounce off the floor
    f.visible_glossy = False
    d = cam.data.dof
    d.use_dof = True
    if not cam.data.animation_data:
        d.focus_distance = dist
    calm(_mats(set(scn.objects) - mine), .55 if "story" in style else .30)
    d.aperture_fstop = (.75 if "story" in style else .55) * max(.4, dist / 5)
    if "fur" in style:
        fuzz(mine, ctx)


