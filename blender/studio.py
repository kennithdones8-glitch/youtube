"""Shared building blocks for every scene: materials, geometry, light, camera, grade.

Everything here is original procedural work, so rendered output carries no third-party asset licence.
Runs inside Blender 4.5 LTS (the last release for Intel Macs) through the `bpy` module.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector, noise

TAU = math.tau


# ---------------------------------------------------------------- scene
def reset(seed):
    random.seed(seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def link(obj, parent=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def empty(name="ctl", loc=(0, 0, 0), parent=None):
    o = link(bpy.data.objects.new(name, None), parent)
    o.location = loc
    return o


def mesh_obj(name, verts, faces, mat=None, smooth=True, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if smooth:
        me.shade_smooth()
    if mat:
        me.materials.append(mat)
    return link(bpy.data.objects.new(name, me), parent)


def key(obj, path, frame, value, index=-1, interp="LINEAR"):
    if index >= 0:
        getattr(obj, path)[index] = value
    else:
        setattr(obj, path, value)
    obj.keyframe_insert(path, frame=frame, index=index)
    act = obj.animation_data.action
    for fc in act.fcurves:
        if fc.data_path == path:
            for k in fc.keyframe_points:
                k.interpolation = interp


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * t * (t * (6 * t - 15) + 10)


# ---------------------------------------------------------------- materials
class Nodes:
    """Tiny helper so shader graphs read as code rather than as a wall of API calls."""

    def __init__(self, tree):
        self.t = tree

    def add(self, kind, inputs=None, **attrs):
        n = self.t.nodes.new(kind)
        for k, v in attrs.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            sock = n.inputs[k]
            if hasattr(v, "node"):
                self.t.links.new(v, sock)
            else:
                sock.default_value = v
        return n

    def link(self, a, b):
        self.t.links.new(a, b)

    def ramp(self, fac, stops):
        n = self.add("ShaderNodeValToRGB", {"Fac": fac})
        el = n.color_ramp.elements
        while len(el) < len(stops):
            el.new(0.5)
        for e, (p, c) in zip(el, stops):
            e.position = p
            e.color = c if len(c) == 4 else (*c, 1)
        return n.outputs["Color"]

    def math(self, op, a, b=0.0):
        return self.add("ShaderNodeMath", {0: a, 1: b}, operation=op).outputs[0]


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    return m, n, m.node_tree.nodes["Principled BSDF"]


def surface(name, dark, light, rough=(0.6, 0.9), scale=4.0, bump=0.4, bump_scale=None, metallic=0.0, detail=8, bump_dist=0.05):
    """Two-tone weathered surface: large-scale colour variation plus fine relief."""
    m, n, b = material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    big = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": scale, "Detail": detail, "Roughness": 0.62}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": bump_scale or scale * 5, "Detail": detail}).outputs[0]
    n.link(n.ramp(big, [(0.32, dark), (0.68, light)]), b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": fine, "To Min": rough[0], "To Max": rough[1]}).outputs[0], b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": fine, "Strength": bump, "Distance": bump_dist}).outputs[0], b.inputs["Normal"])
    b.inputs["Metallic"].default_value = metallic
    return m


def bronze(name="bronze", patina=0.25, scale=3.0):
    """Bronze that corrodes: patina 0 = workshop new, 1 = two thousand years under the sea."""
    m, n, b = material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    big = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": scale, "Detail": 10, "Roughness": 0.68}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": scale * 9, "Detail": 6}).outputs[0]
    edge = 0.78 - patina * 0.62
    mask = n.ramp(big, [(max(0, edge - 0.09), (0, 0, 0)), (min(1, edge + 0.09), (1, 1, 1))])
    metal = n.ramp(fine, [(0.3, (0.36, 0.17, 0.055)), (0.7, (0.78, 0.43, 0.16))])
    green = n.ramp(fine, [(0.3, (0.035, 0.12, 0.10)), (0.5, (0.10, 0.30, 0.24)), (0.72, (0.30, 0.42, 0.30))])
    n.link(n.add("ShaderNodeMix", {0: mask, 6: metal, 7: green}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": mask, "To Min": 1.0, "To Max": 0.05}).outputs[0], b.inputs["Metallic"])
    r = n.add("ShaderNodeMapRange", {"Value": fine, "To Min": 0.2, "To Max": 0.42}).outputs[0]
    n.link(n.math("MAXIMUM", r, n.math("MULTIPLY", mask, 0.88)), b.inputs["Roughness"])
    h = n.math("ADD", n.math("MULTIPLY", fine, 0.25 + patina), n.math("MULTIPLY", mask, 0.5))
    n.link(n.add("ShaderNodeBump", {"Height": h, "Strength": 0.25 + 0.5 * patina, "Distance": 0.03}).outputs[0], b.inputs["Normal"])
    return m


def glow(name, color, strength):
    m, n, b = material(name)
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


# ---------------------------------------------------------------- geometry
def gear(name, teeth, radius, thick=0.12, mat=None, spokes=4, hub=0.16, rim=0.2, tooth=None, parent=None, holes=True):
    """Triangular-toothed wheel, the tooth form cut by ancient Greek makers."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = thick / 2
    cu.bevel_depth = min(0.012, thick * 0.12)
    cu.bevel_resolution = 1
    h = tooth or (TAU * radius / teeth) * 0.42

    def loop(pts):
        s = cu.splines.new("POLY")
        s.points.add(len(pts) - 1)
        for p, (x, y) in zip(s.points, pts):
            p.co = (x, y, 0, 1)
        s.use_cyclic_u = True

    out = []
    for i in range(teeth):
        a = TAU * i / teeth
        for da, r in ((-0.5, radius - h), (-0.07, radius + h), (0.07, radius + h)):
            out.append(((r) * math.cos(a + da * TAU / teeth), r * math.sin(a + da * TAU / teeth)))
    loop(out)
    if holes and spokes:
        r0, r1 = radius * (hub + 0.1), radius * (1 - rim)
        w = radius * 0.085
        for s in range(spokes):
            a0, a1 = TAU * s / spokes, TAU * (s + 1) / spokes
            steps = 14
            pts = []
            for r, order in ((r1, range(steps + 1)), (r0, range(steps, -1, -1))):
                pad = math.asin(min(0.9, w / r))
                for k in order:
                    a = a0 + pad + (a1 - a0 - 2 * pad) * k / steps
                    pts.append((r * math.cos(a), r * math.sin(a)))
            loop(pts)
    if mat:
        cu.materials.append(mat)
    return link(bpy.data.objects.new(name, cu), parent)


def mesh_phase(phase, theta, n1, n2):
    """Rotation of a wheel with n2 teeth so it meshes with a wheel (n1 teeth, rotation `phase`) lying at angle theta."""
    return theta + math.pi - (phase - theta) * n1 / n2 - math.pi / n2


def lathe(name, profile, mat, steps=48, parent=None):
    """Surface of revolution from (radius, height) pairs."""
    v = [(r * math.cos(TAU * s / steps), r * math.sin(TAU * s / steps), z) for r, z in profile for s in range(steps)]
    f = [
        (i * steps + s, i * steps + (s + 1) % steps, (i + 1) * steps + (s + 1) % steps, (i + 1) * steps + s)
        for i in range(len(profile) - 1)
        for s in range(steps)
    ]
    return mesh_obj(name, v, f, mat, parent=parent)


def tube(name, pts, radius, mat, parent=None, taper=None):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    s = cu.splines.new("NURBS")
    s.points.add(len(pts) - 1)
    for i, (p, co) in enumerate(zip(s.points, pts)):
        p.co = (*co, 1)
        p.radius = taper(i / (len(pts) - 1)) if taper else 1
    s.use_endpoint_u = True
    s.order_u = min(4, len(pts))
    cu.materials.append(mat)
    return link(bpy.data.objects.new(name, cu), parent)


def box(name, size, loc, mat, bevel=0.03, rot=(0, 0, 0), parent=None):
    x, y, z = (s / 2 for s in size)
    v = [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh_obj(name, v, f, mat, smooth=False, parent=parent)
    o.location, o.rotation_euler = loc, rot
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments = bevel, 3
    return o


def terrain(name, size, res, height, mat, center=(0, 0)):
    """Grid whose height comes from a Python function, so other objects can be seated on it exactly."""
    v, f = [], []
    for j in range(res + 1):
        for i in range(res + 1):
            x, y = center[0] + (i / res - 0.5) * size, center[1] + (j / res - 0.5) * size
            v.append((x, y, height(x, y)))
    for j in range(res):
        for i in range(res):
            a = j * (res + 1) + i
            f.append((a, a + 1, a + res + 2, a + res + 1))
    return mesh_obj(name, v, f, mat)


def fbm(x, y, scale, octaves=5, seed=0.0):
    return noise.fractal(Vector((x / scale, y / scale, seed)), 1.0, 2.0, octaves)


def rock(name, size, mat, seed=0, detail=4, rough=0.35, parent=None):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=detail, radius=1)
    o = bpy.context.object
    o.name = name
    for v in o.data.vertices:
        d = v.co.normalized()
        k = 1 + rough * noise.fractal(d * 1.3 + Vector((seed * 7.1, 0, 0)), 1.0, 2.0, 5)
        v.co = Vector((d.x * size[0], d.y * size[1], d.z * size[2])) * k
    o.data.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def motes(count, bounds, size, mat, frames, drift=(0, 0, 0.2), seed=1):
    """Floating dust / plankton. One mesh, so thousands stay cheap."""
    rnd = random.Random(seed)
    v, f = [], []
    for _ in range(count):
        c = Vector([rnd.uniform(*b) for b in bounds])
        s = size * rnd.uniform(0.35, 1.0)
        i = len(v)
        v += [c + Vector(d) * s for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        f += [tuple(i + k for k in t) for t in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
    o = mesh_obj("motes", v, f, mat)
    o.visible_shadow = False
    key(o, "location", 0, (0, 0, 0))
    key(o, "location", frames, drift)
    return o


# ---------------------------------------------------------------- light
def light(kind, loc, target, energy, color=(1, 1, 1), size=1.0, spot=0.8, blend=0.6):
    d = bpy.data.lights.new(kind.lower(), kind)
    d.energy, d.color = energy, color
    if kind == "AREA":
        d.size = size
    elif kind == "SUN":
        d.angle = size
    else:
        d.shadow_soft_size = size
    if kind == "SPOT":
        d.spot_size, d.spot_blend = spot, blend
    o = link(bpy.data.objects.new(kind.lower(), d))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def world_color(color, strength=1.0):
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*color, 1)
    bg.inputs[1].default_value = strength
    return w, Nodes(w.node_tree), bg


def world_sky(elevation, rotation, strength=0.2, clouds=0.0):
    """Physical sky, optionally with soft procedural cloud."""
    w, n, bg = world_color((0, 0, 0), strength)
    sky = n.add("ShaderNodeTexSky", sky_type="NISHITA", sun_elevation=math.radians(elevation),
                sun_rotation=math.radians(rotation), sun_disc=False, dust_density=2.5).outputs[0]
    if clouds:
        co = n.add("ShaderNodeTexCoord").outputs["Generated"]
        mp = n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1.0, 1.0, 4.5)}).outputs[0]
        c = n.add("ShaderNodeTexNoise", {"Vector": mp, "Scale": 2.6, "Detail": 9, "Roughness": 0.6, "Distortion": 0.4}).outputs[0]
        mask = n.ramp(c, [(0.62 - clouds * 0.25, (0, 0, 0)), (0.82, (1, 1, 1))])
        lit = n.add("ShaderNodeMix", {0: 0.55, 6: sky, 7: (5.0, 3.1, 2.0, 1)}, data_type="RGBA").outputs[2]
        sky = n.add("ShaderNodeMix", {0: mask, 6: sky, 7: lit}, data_type="RGBA").outputs[2]
    n.link(sky, bg.inputs[0])


def world_stars(strength=1.0, tint=(0.01, 0.012, 0.03)):
    w, n, bg = world_color((0, 0, 0), 1.0)
    co = n.add("ShaderNodeTexCoord").outputs["Generated"]
    vor = n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 190.0})
    dot = n.math("LESS_THAN", vor.outputs["Distance"], 0.075)
    pick = n.add("ShaderNodeSeparateColor", {0: vor.outputs["Color"]})
    bright = n.math("MULTIPLY", dot, n.math("POWER", pick.outputs[0], 7.0))
    neb = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 2.2, "Detail": 9, "Roughness": 0.65, "Distortion": 0.7}).outputs[0]
    band = n.ramp(neb, [(0.42, (0.0015, 0.002, 0.006)), (0.62, tint), (0.8, tuple(4 * c for c in tint))])
    star = n.add("ShaderNodeMix", {0: 1.0, 6: band, 7: n.math("MULTIPLY", bright, 14.0 * strength)}, data_type="RGBA", blend_type="ADD")
    n.link(star.outputs[2], bg.inputs[0])


# ---------------------------------------------------------------- camera
FRAMING = {}  # set by the renderer when the host is on set: replaces the scene's own hero framing


def camera(pos, target, move, amount, frames, lens=35, focus=None, fstop=2.8, drop=0.06):
    """Place the camera and animate one cinematic move around its anchor.

    `pos`/`target` are the hero framing chosen by the scene; `move` is chosen by the director.
    `drop` shifts the subject up so captions in the lower third never cover it.
    """
    pos, target, lens = FRAMING.get("pos", pos), FRAMING.get("target", target), FRAMING.get("lens", lens)
    if FRAMING:
        focus, fstop, amount = FRAMING.get("focus", focus), max(fstop, FRAMING.get("fstop", 4)), amount * FRAMING.get("calm", .5)
    scn = bpy.context.scene
    cd = bpy.data.cameras.new("cam")
    cam = link(bpy.data.objects.new("cam", cd))
    cd.lens, cd.shift_y, cd.clip_end = lens, -drop, 2000
    scn.camera = cam
    p, t = Vector(pos), Vector(target)
    rel = p - t
    side = rel.cross(Vector((0, 0, 1))).normalized()
    last = max(1, frames - 1)
    for f in range(0, frames):
        u = f / last
        e = 0.75 * u + 0.25 * smooth(u)  # never fully stops: the shot is cut while still moving
        c = e - 0.5
        q, tt = p.copy(), t.copy()
        if move == "push_in":
            q = t + rel * (1 + 0.42 * amount * (0.6 - e))
        elif move == "pull_out":
            q = t + rel * (1 + 0.55 * amount * (e - 0.6))
        elif move == "orbit":
            q = t + Matrix.Rotation(0.75 * amount * c, 3, "Z") @ rel
        elif move == "track":
            q = p + side * rel.length * 0.45 * amount * c
            tt = t + side * rel.length * 0.22 * amount * c
        elif move == "crane":
            q = p + Vector((0, 0, rel.length * 0.4 * amount * (e - 0.45)))
        elif move == "reveal":
            q = t + Matrix.Rotation(0.4 * amount * c, 3, "Z") @ rel * (1 + 0.35 * amount * (0.55 - e))
            tt = t + Vector((0, 0, rel.length * 0.10 * amount * (0.5 - e)))
        # a breath of handheld life
        q += Vector((noise.noise(Vector((f * 0.02, 1, 0))), noise.noise(Vector((f * 0.02, 5, 0))), noise.noise(Vector((f * 0.02, 9, 0))))) * rel.length * 0.004
        cam.location = q
        cam.rotation_mode = "QUATERNION"
        cam.rotation_quaternion = (tt - q).to_track_quat("-Z", "Y")
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        if focus is not None:
            cd.dof.focus_distance = (Vector(focus) - q).length
            cd.dof.keyframe_insert("focus_distance", frame=f)
    if focus is not None:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
    return cam


# ---------------------------------------------------------------- grade
def grade(fog=None, start=5, depth=40, density=0.8, bloom=0.5, threshold=1.2, exposure=0.0, warm=1.0):
    """House look, applied in-camera to every scene: depth haze, soft bloom, teal shadows / amber highlights."""
    s = bpy.context.scene
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = exposure
    s.use_nodes = True
    n = Nodes(s.node_tree)
    s.node_tree.nodes.clear()
    rl = n.add("CompositorNodeRLayers")
    img = rl.outputs["Image"]
    if fog:
        s.view_layers[0].use_pass_mist = True
        ms = s.world.mist_settings
        ms.start, ms.depth, ms.falloff = start, depth, "LINEAR"
        # the haze layer comes out speckled wherever there is smoke, so it is cleaned like the picture itself
        mist = n.add("CompositorNodeDenoise", {"Image": rl.outputs["Mist"]}, use_hdr=False).outputs[0]
        fac = n.add("CompositorNodeMath", {0: mist, 1: density}, operation="MULTIPLY").outputs[0]
        img = n.add("CompositorNodeMixRGB", {0: fac, 1: img, 2: (*fog, 1)}).outputs[0]
    if bloom:
        g = n.add("CompositorNodeGlare", glare_type="BLOOM", quality="MEDIUM")
        g.inputs["Threshold"].default_value = threshold
        g.inputs["Strength"].default_value = bloom
        g.inputs["Size"].default_value = 0.6
        n.link(img, g.inputs["Image"])
        img = g.outputs["Image"]
    cb = n.add("CompositorNodeColorBalance", correction_method="LIFT_GAMMA_GAIN")
    n.link(img, cb.inputs["Image"])
    for sock in cb.inputs:
        if sock.type == "RGBA" and sock.name == "Lift":
            sock.default_value = (0.985, 1.0, 1.02, 1)
        if sock.type == "RGBA" and sock.name == "Gain":
            sock.default_value = (1 + 0.05 * warm, 1.01, 1 - 0.05 * warm, 1)
    out = n.add("CompositorNodeComposite")
    n.link(cb.outputs["Image"], out.inputs["Image"])
