"""The sailing stones of Death Valley: the dry lake and its trails, a dust devil, the tracked rocks, the frozen pond, and the ice that does the pushing."""
import math
import random

import bpy
import numpy as np
from mathutils import Vector, noise

import dressing as dr
import scenes_sky as sky
import scenes_sun as sun
import studio as st

TAU = math.tau


def _mud(name="playa", dark=(.235, .165, .105), light=(.47, .37, .26), rough=(.72, .92), wet=0.0):
    """Dried lake mud: small many-sided plates with hairline cracks; the 'trail' attribute makes a smooth, paler, scraped path."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    wob = n.add("ShaderNodeVectorMath", {0: co, 1: n.add("ShaderNodeVectorMath", {0: n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 5, "Detail": 3}).outputs[1], 1: (.055, .055, .055)}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]
    edge = lambda k: n.add("ShaderNodeTexVoronoi", {"Vector": wob, "Scale": k}, feature="DISTANCE_TO_EDGE").outputs[0]
    big, small = n.add("ShaderNodeMapRange", {"Value": edge(4.2), "From Min": .0, "From Max": .055}).outputs[0], n.add("ShaderNodeMapRange", {"Value": edge(10.5), "From Min": .0, "From Max": .10, "To Min": .55}).outputs[0]
    trail = n.add("ShaderNodeAttribute", attribute_name="trail").outputs["Fac"]
    crack = n.math("MAXIMUM", n.math("MULTIPLY", big, small), n.math("MULTIPLY", trail, .93))
    tone = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .55, "Detail": 9, "Roughness": .62}).outputs[0]
    grain = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 60, "Detail": 3}).outputs[0]
    col = n.ramp(n.math("ADD", n.math("MULTIPLY", tone, .75), n.math("MULTIPLY", grain, .25)), [(.30, dark), (.70, light)])
    col = n.add("ShaderNodeMix", {0: n.math("MULTIPLY", trail, .62), 6: col, 7: (*[min(1, c * 1.42) for c in light], 1)}, data_type="RGBA").outputs[2]
    col = n.add("ShaderNodeMix", {0: crack, 6: (*[c * .30 for c in dark], 1), 7: col}, data_type="RGBA").outputs[2]
    n.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = sum(rough) / 2
    if wet:
        b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = wet, .06
    h = n.math("ADD", n.math("MULTIPLY", crack, 1.0), n.math("MULTIPLY", grain, .25))
    n.link(n.add("ShaderNodeBump", {"Height": h, "Strength": .75, "Distance": .022}).outputs[0], b.inputs["Normal"])
    return m


def _playa(paths, mat, x=(-8, 10), y=(-9, 27), step=.055, width=.125):
    """The lakebed near the camera with every trail really pressed into it, and flat mud beyond. paths: [(points, width factor)]."""
    nx, ny = int((x[1] - x[0]) / step), int((y[1] - y[0]) / step)
    X, Y = np.meshgrid(np.linspace(*x, nx + 1), np.linspace(*y, ny + 1))
    Z, T = np.zeros_like(X), np.zeros_like(X)
    rng = np.random.default_rng(5)
    for pts, k in paths:
        D = np.full_like(X, 9.0)
        for a, b in zip(pts, pts[1:]):
            ab = np.array(b) - np.array(a)
            u = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1]) / (ab @ ab), 0, 1)
            D = np.minimum(D, np.hypot(X - a[0] - u * ab[0], Y - a[1] - u * ab[1]))
        w = width * k
        g = min(k, 1.0 + .18 * k)
        Z += -.020 * g * np.exp(-(D / w) ** 4) + .015 * g * np.exp(-((D - 1.35 * w) / (.35 * w)) ** 2) * (.7 + .6 * rng.random(X.shape))
        T = np.maximum(T, np.exp(-(D / (1.15 * w)) ** 6))
    Z += .010 * np.sin(X * 1.3 + 2 * np.sin(Y * .4)) * np.sin(Y * .9)
    fade = np.minimum(1, np.minimum.reduce([X - x[0], x[1] - X, Y - y[0], y[1] - Y]) / .8)
    Z *= fade
    me = bpy.data.meshes.new("lakebed")
    q = np.arange((nx + 1) * (ny + 1)).reshape(ny + 1, nx + 1)
    F = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4)
    me.vertices.add(X.size)
    me.vertices.foreach_set("co", np.stack([X, Y, Z], -1).astype(np.float32).ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.attributes.new("trail", "FLOAT", "POINT").data.foreach_set("value", T.astype(np.float32).ravel())
    me.materials.append(mat)
    me.shade_smooth()
    o = bpy.data.objects.new("lakebed", me)
    bpy.context.scene.collection.objects.link(o)
    a, b_, c, d = *x, *y
    B = 160
    st.mesh_obj("beyond", [(-B, d, 0), (B, d, 0), (B, B, 0), (-B, B, 0), (-B, -40, 0), (a, -40, 0), (a, d, 0), (b_, -40, 0), (B, -40, 0), (b_, d, 0), (b_, c, 0), (a, c, 0)], [(0, 1, 2, 3), (4, 5, 6, 0), (7, 8, 1, 9), (5, 7, 10, 11)], mat, False)
    return o


def _boulder(size, seed, mat, loc=(0, 0, 0), yaw=0.0, parent=None):
    """An angular block of dolomite: flat broken faces, worn edges. size = half-extents; it sits on z = loc z."""
    r = random.Random(seed)
    P = [(Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .8))).normalized(), r.uniform(.72, .98)) for _ in range(13)] + [(Vector((r.uniform(-.2, .2), r.uniform(-.2, .2), 1)).normalized(), .78), (Vector((0, 0, -1)), .70)]
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1)
    o = bpy.context.object
    o.name = "stone"
    for v in o.data.vertices:
        d = v.co.normalized()
        k = [h / max(.05, d.dot(n_)) for n_, h in P if d.dot(n_) > .05]
        q = (sum(x ** -14 for x in k)) ** (-1 / 14)
        q *= 1 + .035 * noise.fractal(d * 2.6 + Vector((seed * 3.3, 0, 0)), 1.0, 2.0, 5)
        v.co = Vector((d.x * size[0], d.y * size[1], d.z * size[2])) * q
    low = min(v.co.z for v in o.data.vertices)
    for v in o.data.vertices:
        v.co.z -= low * .93
    o.data.shade_smooth()
    o.data.materials.append(mat)
    o.location, o.rotation_euler, o.parent = loc, (0, 0, yaw), parent
    return o


def _dolomite():
    if "dolomite" in bpy.data.materials:
        return bpy.data.materials["dolomite"]
    m, n, b = st.material("dolomite")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 3.2, "Detail": 12, "Roughness": .68}).outputs[0]
    v = n.add("ShaderNodeTexVoronoi", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Rotation": (.5, .3, .2), "Scale": (1, 1, 3.2)}).outputs[0], "Scale": 1.7}, feature="DISTANCE_TO_EDGE").outputs[0]
    col = n.ramp(a, [(.28, (.045, .037, .032)), (.50, (.135, .112, .095)), (.72, (.31, .265, .22))])
    vein = n.add("ShaderNodeMapRange", {"Value": v, "From Min": .0, "From Max": .022, "To Min": .75, "To Max": 0}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: vein, 6: col, 7: (.44, .38, .31, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .78
    n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": .8, "Distance": .05}).outputs[0], b.inputs["Normal"])
    return m


def _range(dark=(.060, .036, .026), light=(.235, .150, .105), snow=False, y=58, h=11, seed=3):
    """Bare desert mountains with deep gullies round the lake."""
    m = st.surface("gullies", dark, light, (.85, .97), .5, .7, 5)

    def z(x, yy):
        u = st.smooth((yy - (y - 12)) / 22)
        a = 1 - abs(noise.noise(Vector((x * .045, yy * .03, seed))))
        g = 1 - abs(noise.noise(Vector((x * .20, yy * .055, seed + 7))))
        f = noise.fractal(Vector((x * .13, yy * .13, seed + 3)), 1.0, 2.0, 6)
        return -.3 + h * u * (a ** 3 * 1.05 + .28 * g ** 2 + .11 * f)
    st.terrain("range", 130, 300, z, m, (0, y + 48))


def _path(r, x, y, n=5, far=24, lean=.0):
    """A trail that ends at (x, y): long straight runs with sudden bends, as the real ones have."""
    p = [(x, y)]
    a = math.pi / 2 + lean
    while p[-1][1] < far and len(p) < n:
        L = r.uniform(2.4, 6)
        p.append((p[-1][0] + L * math.cos(a), p[-1][1] + L * math.sin(a)))
        a = math.pi / 2 + lean + r.uniform(-.55, .55)
    return p


def _milky():
    """The Milky Way standing over the valley."""
    m, n, b = st.material("milkyway")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    s = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeMapping", {"Vector": co, "Location": (-14, 0, 0), "Rotation": (0, .55, 0)}).outputs[0]})
    cloud = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .15, "Detail": 13, "Roughness": .72}).outputs[0]
    lane = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .075, "Detail": 12, "Roughness": .70, "Distortion": .5}).outputs[0]
    off = n.math("ADD", s.outputs[0], n.math("MULTIPLY", n.math("SUBTRACT", lane, .5), 20))
    band = n.math("POWER", 2.718, n.math("MULTIPLY", -1, n.math("POWER", n.math("ABSOLUTE", n.math("DIVIDE", off, 10.5)), 2)))
    dust = n.math("POWER", 2.718, n.math("MULTIPLY", -1, n.math("POWER", n.math("ABSOLUTE", n.math("DIVIDE", n.math("ADD", off, 1), 2.6)), 2)))
    glow = n.math("MULTIPLY", band, n.math("MULTIPLY", n.math("POWER", cloud, 2.6), n.math("SUBTRACT", 1, n.math("MULTIPLY", dust, .72))))
    pts = n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 1.5}).outputs
    star = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": pts[0], "From Min": .15, "From Max": .02}).outputs[0], n.math("POWER", n.add("ShaderNodeSeparateColor", {0: pts[1]}).outputs[0], 3))
    col = n.ramp(cloud, [(.35, (.30, .42, .85)), (.55, (.85, .72, .78)), (.72, (1, .80, .58))])
    e = n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeEmission", {"Color": col, "Strength": n.math("MULTIPLY", glow, 1.35)}).outputs[0], 1: n.add("ShaderNodeEmission", {"Color": (.86, .92, 1, 1), "Strength": n.math("MULTIPLY", star, n.math("ADD", 3.5, n.math("MULTIPLY", band, 3)))}).outputs[0]}).outputs[0]
    n.link(n.add("ShaderNodeAddShader", {0: e, 1: n.add("ShaderNodeEmission", {"Color": (.010, .018, .050, 1), "Strength": 1.0}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    st.mesh_obj("sky", [(-120, 140, -4), (120, 140, -4), (120, 140, 130), (-120, 140, 130)], [(0, 1, 2, 3)], m, False)


def racetrack(ctx):
    """The dry lake in Death Valley with its long trails. show=trails: low gold light. giant: one enormous stone. night: under the Milky Way."""
    show, F, r = ctx.p.get("show", "trails"), ctx.frames, random.Random(7)
    stone = _dolomite()
    night = show == "night"
    if night:
        st.world_color((.012, .020, .050), 1)
        _milky()
        mud = _mud("playa_night", (.16, .135, .12), (.36, .32, .29))
    else:
        sky._daysky((.050, .150, .400) if show == "trails" else (.035, .160, .470), (1, .62, .36) if show == "trails" else (.80, .80, .78), .80, .22)
        mud = _mud()
    _range(*(((.010, .012, .020), (.035, .040, .060)) if night else ((.075, .040, .027), (.29, .165, .105))))
    if show == "giant":
        X, Y = 1.75, 2.9
        paths = [([(X, Y), (X + .2, Y + 3.2), (X - 1.6, Y + 8), (X - 1.0, 26)], 4.0), (_path(r, -3.4, 7.5, lean=.1), 1.3), (_path(r, 5.8, 9.0, lean=-.1), 1.4)]
        _playa(paths, mud)
        _boulder((1.40, 1.12, 1.62), 11, stone, (X, Y, -.10), .25)
        for i, (x, y) in enumerate(((-3.4, 7.5), (5.8, 9.0))):
            _boulder((.32, .27, .24), 3 + i, stone, (x, y, -.03), i)
    else:
        ends = [(1.55, .55, 1.5, .0), (-1.95, 4.6, 1.0, .06), (3.6, 4.2, 1.1, -.05), (.35, 7.0, .9, .05), (5.4, 8.6, 1.2, -.06), (-4.6, 9.6, 1.1, .04), (2.4, 11.5, 1.0, .0)]
        paths = [(_path(random.Random(40 + i), x, y, lean=a), k) for i, (x, y, k, a) in enumerate(ends)]
        paths[0] = ([(1.55, .55), (1.95, 3.7), (.75, 6.6), (1.45, 12.5), (.9, 25)], 1.5)
        _playa(paths, mud)
        for i, (x, y, k, a) in enumerate(ends):
            _boulder((.30 * k + .06, .25 * k + .05, .25 * k + .06), 20 + i, stone, (x, y, -.045), r.uniform(0, 6))
    for i in range(46):
        x, y = r.uniform(-9, 11), r.uniform(1, 26)
        s = r.uniform(.02, .06)
        _p = st.rock("pebble", (s, s, s * .7), stone, i % 6, 2, .4)
        _p.location = (x, y, s * .4)
    if night:
        st.light("AREA", (-3.8, -4.8, 4.8), (.8, 1, .8), 210, (1, .84, .66), 2.4).visible_glossy = False
        st.light("AREA", (4.8, 3.6, 5.0), (1, 1, .3), 420, (.50, .66, 1), 3).visible_glossy = False
        st.light("SUN", (6, 8, 7), (0, 3, 0), .55, (.52, .68, 1), .03)
        st.grade(bloom=.42, threshold=1.0, exposure=.38)
    else:
        st.light("SUN", (-7, 1.0, 2.7) if show == "trails" else (-6, -2.8, 4.4), (0, 3, 0), 3.7, (1, .70, .42) if show == "trails" else (1, .86, .66), .015)
        st.light("AREA", (4.4, -5.0, 4.8), (.6, .6, .8), 260, (.66, .80, 1), 3).visible_glossy = False
        st.motes(80, ((-5, 6), (-4, 11), (.05, 2.6)), .007, st.surface("mote_dust", (.5, .36, .22), (.8, .6, .4)), F, (.5, 0, .02), 3)
        st.grade((.98, .72, .50) if show == "trails" else (.80, .80, .80), 30, 150, .24, .55, 1.0, .05)
    st.camera((-.5, -7.9, 2.35), (.20, 2, 2.35 if show != "giant" else 2.55), ctx.move, ctx.amount, F, 29, (1.5, 1.2, .6), 6)


def _dirt(ctx, n_, place, size, colors, seed=2):
    """Puffs of real dust: they block the light instead of glowing. place(i, t) -> x, y, z, size, strength."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(seed)
    bpy.context.scene.cycles.min_transparent_bounces = 128   # every layer is counted, so thin dust has no speckle
    m, n, b = st.material("dirt%d" % seed)
    oi = n.add("ShaderNodeObjectInfo").outputs
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    d = n.add("ShaderNodeVectorMath", {0: co}, operation="LENGTH").outputs["Value"]
    q = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeVectorMath", {0: co, 1: n.add("ShaderNodeVectorMath", {0: oi["Location"], 1: (.13, .13, .13)}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0], "Scale": 1.7, "Detail": 7, "Roughness": .62}).outputs[0]
    a = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": n.math("ADD", d, n.math("MULTIPLY", n.math("SUBTRACT", q, .5), 1.5)), "From Min": .95, "From Max": .12}).outputs[0], n.add("ShaderNodeSeparateColor", {0: oi["Color"]}).outputs[0])
    col = n.ramp(q, [(.35, colors[0]), (.65, colors[1])])
    skin = n.add("ShaderNodeEmission", {"Color": col, "Strength": .95}).outputs[0]   # already lit: keeps thin dust free of speckle
    n.link(n.add("ShaderNodeMixShader", {0: a, 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: skin}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    for i in range(n_):
        o = st.mesh_obj("puff", [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], m, False)
        o.visible_shadow, sp = False, r.uniform(0, TAU)
        for f in range(0, F + 3, 3):
            x, y, z, s, k = place(i, f / fps)
            o.location, o.scale, o.rotation_euler, o.color = (x, y, z), (s * size,) * 3, (0, sp + .5 * f / fps, 0), (k, k, k, 1)
            for w in ("location", "scale", "rotation_euler", "color"):
                o.keyframe_insert(w, frame=f)


def dust_devil(ctx):
    """One old idea: a storm did it. A tall dust devil walks over the lake; at a stone's foot, a slick of green algae."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(9)
    sky._daysky((.150, .165, .190), (.78, .52, .33), .60, .85)
    stone = _dolomite()
    _range((.060, .038, .030), (.200, .130, .095))
    _playa([([(1.75, 1.0), (1.9, 4.4), (3.4, 9), (3.0, 24)], 1.9), (_path(r, -2.8, 6.5), 1.1)], _mud("playa_storm", (.20, .135, .085), (.41, .30, .20)))
    _boulder((.62, .52, .56), 5, stone, (1.75, 1.0, -.05), .4)
    _boulder((.34, .28, .28), 8, stone, (-2.8, 6.5, -.04), 1.2)
    slime, n, b = st.material("algae")                     # a slick film round the stone
    q = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 5, "Detail": 6}).outputs[0]
    n.link(n.ramp(q, [(.3, (.010, .040, .012)), (.7, (.060, .150, .030))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value = .12, 1
    n.link(n.add("ShaderNodeBump", {"Height": q, "Strength": .5, "Distance": .05}).outputs[0], b.inputs["Normal"])
    rim = [(1.62 + (1.12 + .30 * noise.noise(Vector((math.cos(TAU * i / 60) * 1.6, math.sin(TAU * i / 60) * 1.6, 4)))) * math.cos(TAU * i / 60), .80 + (.78 + .25 * noise.noise(Vector((math.cos(TAU * i / 60) * 2, math.sin(TAU * i / 60) * 2, 8)))) * math.sin(TAU * i / 60), .022) for i in range(60)]
    st.mesh_obj("film", rim, [tuple(range(60))], slime, False)
    J = [(r.uniform(0, TAU), r.random(), r.uniform(.75, 1.25), r.random()) for _ in range(230)]
    cx = lambda t: 2.4 + .22 * t
    lean = lambda z, t: .9 * math.sin(z * .30 + t * .5) + .06 * z

    def funnel(i, t):
        a, u0, w, v = J[i]
        z = 11.5 * ((u0 + .10 * t) % 1) ** 1.25
        q = (.38 + .15 * z + .010 * z * z) * (.75 + .35 * v)
        a += t * (5.2 / (.8 + .22 * z))
        return (cx(t) + lean(z, t) + q * math.cos(a), 13 + q * math.sin(a), z + .12, (.42 + .11 * z) * w, .34 * (1 - (z / 11.8) ** 2) * min(1, z + .3))
    _dirt(ctx, 150, funnel, 1.45, ((.120, .062, .032), (.50, .315, .185)), 5)

    def skirt(i, t):
        a, u0, w, v = J[i]
        u = (u0 + .5 * t) % 1
        q = .6 + 2.8 * u
        a += t * 2.4 - u * 2
        return (cx(t) + q * math.cos(a), 13 + .8 * q * math.sin(a), .25 + .55 * u, (.5 + .8 * u) * w, .34 * math.sin(math.pi * u))
    _dirt(ctx, 60, skirt, 1.2, ((.22, .125, .068), (.50, .32, .19)), 6)
    twig = st.surface("twig", (.12, .070, .032), (.30, .19, .095), (.8, .95))
    for i in range(4):                                     # tumbleweeds bowling past
        e = st.empty("weed", (0, 0, 0))
        k = .34 + .10 * r.random()
        for j in range(30):
            d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
            s = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).cross(d).normalized()
            st.tube("w", [tuple(k * (d * math.cos(u) + s * math.sin(u))) for u in (0, .5, 1.0, 1.5)], .008, twig, e)
        x0, y0, v = -5 - 1.6 * i, 3.2 + 1.5 * i, 2.3 + .4 * (i % 2)
        for f in range(0, F + 2, 2):
            t = f / fps
            e.location = (x0 + v * t, y0, k * .9 + .30 * abs(math.sin(t * 3.1 + i)))
            e.rotation_euler = (0, v * t / k, .3 * i)
            e.keyframe_insert("location", frame=f)
            e.keyframe_insert("rotation_euler", frame=f)
    grain = st.surface("grain", (.45, .30, .17), (.75, .54, .34), (.8, .95))
    st.motes(420, ((-7, 7), (-4, 12), (.03, 3.2)), .009, grain, F, (3.4, -.1, .10), 3)
    st.light("SUN", (-6, -2.4, 4.2), (0, 3, 0), 2.6, (1, .78, .54), .06)
    st.light("AREA", (4.6, -4.8, 4.8), (1, .6, .9), 240, (.70, .82, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.1), (.20, 2, 2.75), ctx.move, ctx.amount, F, 29, (1.6, 1.0, .8), 6)
    st.grade((.80, .58, .41), 20, 110, .34, .5, 1.0, .08)


def _station(ctx, x, y, H=3.7):
    """The weather station: guyed mast, spinning cups, wind vane, sun panel and logger box."""
    steel, white, black = st.surface("maststeel", (.26, .27, .28), (.52, .53, .54), (.25, .4), 4, .1, metallic=.8), st.surface("loggerwhite", (.50, .50, .48), (.74, .74, .71), (.4, .6), 2, .1), st.surface("stationblack", (.010, .012, .016), (.035, .040, .050), (.2, .4), 4, .1)
    for a in range(3):
        q = TAU * a / 3 + .5
        st.tube("leg", [(x, y, 1.1), (x + .32 * math.cos(q), y + .32 * math.sin(q), .5), (x + .62 * math.cos(q), y + .62 * math.sin(q), 0)], .026, steel)
        st.tube("guy", [(x, y, H - .5), (x + .9 * math.cos(q), y + .9 * math.sin(q), H * .45), (x + 1.7 * math.cos(q), y + 1.7 * math.sin(q), 0)], .006, steel)
    st.tube("mast", [(x, y, .3), (x, y, H / 2), (x, y, H)], .034, steel)
    st.tube("yard", [(x - .62, y, H - .05), (x, y, H - .05), (x + .62, y, H - .05)], .020, steel)
    e = st.empty("cups", (x - .62, y, H + .20))
    st.tube("pin", [(x - .62, y, H - .05), (x - .62, y, H + .08), (x - .62, y, H + .2)], .014, steel)
    for i in range(3):
        q = TAU * i / 3
        st.tube("spoke", [(0, 0, 0), (.13 * math.cos(q), .13 * math.sin(q), 0), (.25 * math.cos(q), .25 * math.sin(q), 0)], .009, black, e)
        c = st.lathe("cup", [(0, -.075), (.05, -.055), (.075, 0), (.070, 0), (.045, -.048), (0, -.066)], black, 20, e)
        c.location, c.rotation_euler = (.25 * math.cos(q), .25 * math.sin(q), 0), (math.pi / 2, 0, q)
    for f in range(0, ctx.frames + 2):
        e.rotation_euler = (0, 0, 6.5 * f / ctx.fps)
        e.keyframe_insert("rotation_euler", frame=f)
    v = st.empty("vane", (x + .62, y, H + .16))
    st.tube("pin", [(x + .62, y, H - .05), (x + .62, y, H + .05), (x + .62, y, H + .16)], .014, steel)
    st.tube("shaft", [(-.26, 0, 0), (0, 0, 0), (.24, 0, 0)], .010, black, v)
    st.mesh_obj("tail", [(.14, 0, .02), (.34, 0, .13), (.34, 0, -.11), (.14, 0, -.02)], [(0, 1, 2, 3)], black, False, v)
    dr.swing(v, ctx, .22, 1.1, 1, 2, base=-.35)
    st.box("logger", (.46, .24, .56), (x, y - .10, 1.62), white, .03)
    st.box("panel", (.78, .04, .52), (x, y - .30, 2.45), black, .01, (-.75, 0, 0))
    for i in range(5):
        st.box("cell", (.006, .008, .50), (x - .30 + .15 * i, y - .325, 2.45 + .004), steel, 0, (-.75, 0, 0))
    st.lathe("shield", [(0, 0)] + [p for i in range(6) for p in ((.13, .05 * i), (.13, .05 * i + .012), (.07, .05 * i + .03))] + [(0, .32)], white, 28).location = (x + .24, y - .05, 2.85)


def gps_rocks(ctx):
    """The patient experiment: stones with a tracker sunk into the top, a weather station, and two people about to wait a very long time."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(15)
    sky._daysky((.050, .160, .420), (1, .74, .52), .80, .35)
    _range((.075, .045, .034), (.27, .165, .115))
    _playa([(_path(r, -4.2, 9.5), 1.0)], _mud())
    pale = st.surface("limestone", (.27, .25, .22), (.50, .47, .42), (.75, .92), 2.2, .7, 9)
    _station(ctx, 3.55, 5.0)
    metal, dark, blue = st.surface("gpsmetal", (.28, .29, .30), (.56, .57, .58), (.2, .35), 5, .1, metallic=.9), st.surface("gpsdark", (.010, .011, .013), (.035, .037, .042), (.35, .55), 4, .1), st.surface("gpsblue", (.015, .070, .180), (.040, .150, .330), (.3, .45), 4, .1)

    def tracked(x, y, s, seed, yaw, k):
        e = st.empty("tracked", (x, y, 0))
        e.rotation_euler = (0, 0, yaw)
        o = st.box("limeblock", (1.0 * s, .82 * s, .66 * s), (0, 0, .31 * s), pale, .05 * s, parent=e)
        o.modifiers.new("d", "SUBSURF").levels = 4
        o.modifiers["d"].subdivision_type, o.modifiers["d"].render_levels = "SIMPLE", 4
        tx = bpy.data.textures.new("chip%d" % seed, "CLOUDS")
        tx.noise_scale, tx.noise_depth = .32 * s, 5
        q = o.modifiers.new("w", "DISPLACE")
        q.texture, q.strength, q.texture_coords = tx, .13 * s, "GLOBAL"
        top = .67 * s
        st.lathe("well", [(0, .004), (.20 * s, .004), (.20 * s, .05 * s), (.235 * s, .06 * s), (.235 * s, 0)], metal, 40, e).location = (0, 0, top - .01)
        st.lathe("disc", [(0, .035 * s), (.175 * s, .035 * s), (.19 * s, .015 * s), (.19 * s, 0)], blue, 40, e).location = (0, 0, top + .01)
        st.lathe("aerial", [(0, .11 * s), (.055 * s, .10 * s), (.075 * s, .04 * s), (.075 * s, 0)], dark, 24, e).location = (-.05 * s, 0, top + .03)
        g = st.glow("led%d" % seed, (.25, 1, .45), 8)
        dr.ball("led", .020 * s + .006, g, (.10 * s, -.06 * s, top + .055 * s), e, 1, 12)
        for nd in g.node_tree.nodes:                       # slow, patient blink
            if nd.type == "EMISSION":
                for f in range(0, F + 3, 3):
                    nd.inputs["Strength"].default_value = 11 if (f / fps + k) % 1.5 < .35 else .4
                    nd.inputs["Strength"].keyframe_insert("default_value", frame=f)
        return e
    tracked(1.45, .75, 1.35, 1, .30, 0)
    for i, (x, y, s) in enumerate(((3.6, 2.6, .62), (-1.8, 5.2, .60), (.4, 6.6, .66), (5.3, 7.4, .62), (-3.6, 8.6, .58), (1.6, 9.8, .62))):
        tracked(x, y, s, 2 + i, r.uniform(-.6, .6), .22 * i)
    M = sun._folk()
    khaki, cap = st.surface("fieldshirt", (.20, .15, .085), (.37, .29, .175), (.85, .95), 2.5, .4, 26), st.surface("fieldhat", (.30, .25, .17), (.52, .45, .32), (.7, .9), 5, .4)
    shirt2 = st.surface("fieldred", (.24, .045, .030), (.42, .10, .065), (.85, .95), 2.5, .4, 26)
    for i, (x, y, a, c) in enumerate(((.55, 4.4, -.5, khaki), (2.35, 4.9, .4, shirt2))):   # folding chairs, two very patient people
        for sx in (-.26, .26):
            st.tube("chair", [(x + sx, y - .26, 0), (x + sx, y, .27), (x + sx, y + .28, .56)], .015, metal)
            st.tube("chair", [(x + sx, y + .26, 0), (x + sx, y, .27), (x + sx, y - .26, .54)], .015, metal)
            st.tube("chair", [(x + sx, y + .26, .52), (x + sx, y + .33, .8), (x + sx, y + .40, 1.08)], .015, metal)
        st.box("seat", (.52, .50, .03), (x, y, .56), dark, .01)
        st.box("rest", (.52, .03, .42), (x, y + .36, .90), dark, .01, (-.2, 0, 0))
        g, _ = sun._man((x, y - .02, -.27), 0, c, M["pants"], M["skin"], cap, 1.0, ((.35, .9), (.35, .9)))
        dr.swing(g, ctx, .05, .8, i, 2, base=a * .4)
    st.box("cooler", (.62, .42, .42), (1.45, 5.0, .21), blue, .04)
    st.box("lid", (.64, .44, .08), (1.45, 5.0, .45), st.surface("coolerlid", (.52, .52, .50), (.76, .76, .73), (.4, .6)), .03)
    # small tent
    fab = st.surface("tentfabric", (.46, .17, .030), (.70, .32, .070), (.7, .9), 2, .3, 26)
    X, Y = -3.3, 13.5
    dome = [(X + 1.5 * math.cos(TAU * i / 40) * math.cos(j * math.pi / 24), Y + 1.3 * math.sin(TAU * i / 40) * math.cos(j * math.pi / 24), 1.35 * math.sin(j * math.pi / 24)) for j in range(13) for i in range(40)]
    st.mesh_obj("tent", dome, [(j * 40 + i, j * 40 + (i + 1) % 40, (j + 1) * 40 + (i + 1) % 40, (j + 1) * 40 + i) for j in range(12) for i in range(40)], fab)
    st.light("SUN", (-7, -2.6, 3.4), (0, 3, 0), 3.4, (1, .74, .48), .015)
    st.light("AREA", (4.6, -4.8, 4.8), (1, .6, .8), 260, (.66, .80, 1), 3).visible_glossy = False
    st.motes(70, ((-5, 6), (-4, 11), (.05, 2.6)), .007, st.surface("mote_dust", (.5, .36, .22), (.8, .6, .4)), F, (.4, 0, .02), 3)
    st.camera((-.5, -7.9, 2.35), (.20, 2, 2.40), ctx.move, ctx.amount, F, 29, (1.45, .8, .8), 6)
    st.grade((.98, .78, .58), 30, 150, .22, .5, 1.0, .08)


def _cells(points, box, gap):
    """Voronoi plates: each point's own patch, shrunk to leave open water between."""
    out = []
    for i, p in enumerate(points):
        poly = [(box[0], box[2]), (box[1], box[2]), (box[1], box[3]), (box[0], box[3])]
        near = sorted((q for j, q in enumerate(points) if j != i), key=lambda q: (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2)[:16]
        for q in near:
            nx, ny = q[0] - p[0], q[1] - p[1]
            L = math.hypot(nx, ny)
            nx, ny = nx / L, ny / L
            c = nx * p[0] + ny * p[1] + L / 2 - gap / 2
            new = []
            for a, b in zip(poly, poly[1:] + poly[:1]):
                da, db = nx * a[0] + ny * a[1] - c, nx * b[0] + ny * b[1] - c
                if da <= 0:
                    new.append(a)
                if da * db < 0:
                    u = da / (da - db)
                    new.append((a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1])))
            poly = new
            if len(poly) < 3:
                break
        if len(poly) >= 3:
            out.append((p, poly))
    return out


def _pane(name="windowpane", frost=.5, tint=(.60, .74, .82)):
    """Ice a few millimetres thick: glassy, with frost ferns and trapped air, showing the dark water through it."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.5, "Detail": 10, "Roughness": .66, "Distortion": .9}).outputs[0]
    v = n.add("ShaderNodeTexVoronoi", {"Vector": n.add("ShaderNodeVectorMath", {0: co, 1: n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.2, "Detail": 4}).outputs[1]}, operation="ADD").outputs[0], "Scale": 1.3}, feature="DISTANCE_TO_EDGE").outputs[0]
    crack = n.add("ShaderNodeMapRange", {"Value": v, "From Min": 0, "From Max": .018, "To Min": 1, "To Max": 0}).outputs[0]
    f = n.math("MINIMUM", 1, n.math("ADD", n.math("MULTIPLY", crack, .7), n.add("ShaderNodeMapRange", {"Value": a, "From Min": .36, "From Max": .72, "To Min": .10, "To Max": .10 + frost}).outputs[0]))
    b.inputs["Base Color"].default_value = (*tint, 1)
    b.inputs["Roughness"].default_value = .13
    n.link(n.math("ADD", .05, n.math("MULTIPLY", f, .30)), b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = .8
    n.link(n.add("ShaderNodeBump", {"Height": f, "Strength": .25, "Distance": .02}).outputs[0], b.inputs["Normal"])
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MINIMUM", 1, n.math("ADD", f, .18)), 1: n.add("ShaderNodeBsdfTransparent", {"Color": (.86, .93, .96, 1)}).outputs[0], 2: b.outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def _pond(ctx, name="pondwater", bed=(.085, .060, .038), ripple=.35):
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    w = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, 2.4, 1)}).outputs[0], "W": 0.0, "Scale": 3.4, "Detail": 5}, noise_dimensions="4D")
    for f in (0, ctx.frames):
        w.inputs["W"].default_value = 1.1 * f / ctx.fps
        w.inputs["W"].keyframe_insert("default_value", frame=f)
    silt = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .8, "Detail": 6}).outputs[0]
    n.link(n.ramp(silt, [(.3, tuple(c * .6 for c in bed)), (.7, tuple(c * 1.5 for c in bed))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .05, .7
    n.link(n.add("ShaderNodeBump", {"Height": w.outputs[0], "Strength": ripple, "Distance": .06}).outputs[0], b.inputs["Normal"])
    return m


def frozen_playa(ctx):
    """The lake that is hardly ever wet. state=night: one sheet of window-thin ice under the stars. state=melt: morning sun, the sheet breaks, and stones start to slide."""
    melt, F, fps, r = ctx.p.get("state", "night") == "melt", ctx.frames, ctx.fps, random.Random(20)
    stone = _dolomite()
    if melt:
        sky._daysky((.060, .200, .460), (1, .80, .60), .85, .20)
    else:
        st.world_color((.012, .022, .055), 1)
        _milky()
    _range(*(((.075, .045, .034), (.27, .165, .120)) if melt else ((.012, .015, .025), (.045, .055, .085))))
    shore = -.95                                           # dry mud where Milo stands, water beyond
    _playa([], _mud("playa_wet", (.105, .070, .043), (.235, .170, .115), wet=.5), y=(-9, shore + .6), step=.08)
    edge = lambda x: shore + .22 * noise.noise(Vector((x * .8, 0, 3))) + .10 * math.sin(x * 1.7)
    N = 90
    xs = [-90, -30] + [-12 + 26 * i / N for i in range(N + 1)] + [32, 90]
    st.mesh_obj("pond", [(x, edge(x), .012) for x in xs] + [(x, 130, .012) for x in xs], [(i, i + 1, len(xs) + i + 1, len(xs) + i) for i in range(len(xs) - 1)], _pond(ctx, "pond" + str(melt), ripple=.35 if melt else .02), False)
    ice = _pane("pane" + str(melt), .62 if melt else .50, (.74, .82, .86) if melt else (.50, .64, .82))
    drift = lambda t: .17 * t * st.smooth(t / 1.0)
    root = st.empty("floes", (0, 0, 0))
    if melt:
        P = [(x * 1.42 + r.uniform(-.55, .55), .9 + y * 1.30 + r.uniform(-.5, .5)) for x in range(-8, 9) for y in range(15)]
        ps = _cells(P, (-12, 13, -.55, 22), .10)
    else:
        P = [(r.uniform(-14, 16), r.uniform(0, 26)) for _ in range(26)]
        ps = _cells(P, (-26, 30, shore + .30, 60), .022)
    for i, ((px, py), poly) in enumerate(ps):
        if melt and (r.random() < .17 or (abs(px) < 9 and py < .9 and r.random() < .5)):
            continue
        k = r.uniform(.86, 1.0) if melt else 1
        q = [((x - px) * k, (y - py) * k) for x, y in poly]
        o = st.mesh_obj("sheet", [(x, y, .050) for x, y in q] + [(x, y, .016) for x, y in q], [tuple(range(len(q)))] + [(j, (j + 1) % len(q), len(q) + (j + 1) % len(q), len(q) + j) for j in range(len(q))], ice, False, root)
        o.location = (px, py, 0)
        if melt and py < 9:
            for f in range(0, F + 8, 8):
                t = f / fps
                o.rotation_euler = (.004 * math.sin(t * 1.2 + i), .004 * math.sin(t + i * 2), .010 * t * (1 if i % 2 else -1))
                o.keyframe_insert("rotation_euler", frame=f)
    spots = ((1.65, 1.25, .50), (3.7, 3.4, .36), (-1.9, 4.2, .34), (.5, 5.6, .32), (5.0, 6.8, .38), (-4.4, 7.6, .34), (2.4, 9.0, .36))
    stones = [_boulder((s * 1.1, s * .92, s * 1.0), 30 + i, stone, (x, y, -.03), r.uniform(0, 6)) for i, (x, y, s) in enumerate(spots)]
    if melt:
        for f in range(0, F + 3, 3):
            d = drift(f / fps)
            root.location = (d, -.18 * d, 0)
            root.keyframe_insert("location", frame=f)
            for o, (x, y, s) in zip(stones, spots):
                o.location = (x + d, y - .18 * d, -.03)
                o.keyframe_insert("location", frame=f)
        heap = _pane("heap", .85, (.84, .90, .92))
        for o, (x, y, s) in zip(stones, spots):            # broken slivers piling on the pushed side
            for j in range(9 if y < 5 else 4):
                w = s * r.uniform(.25, .60)
                g = st.mesh_obj("sliver", [(-w, -w * .5, 0), (w * .7, -w * .6, 0), (w, w * .4, 0), (-w * .5, w * .7, 0)], [(0, 1, 2, 3)], heap, False, root)
                g.location, g.rotation_euler = (x - s * (1.05 + .35 * r.random()), y + r.uniform(-.75, .75) * s, .07 + .20 * s * r.random()), (r.uniform(-.5, .5), r.uniform(-1.0, -.2), r.uniform(0, 3))
        st.light("SUN", (-7, 6.5, 4.0), (0, 3, 0), 3.4, (1, .80, .56), .012)
        st.light("AREA", (-3.8, -5.0, 4.8), (.8, .8, .8), 330, (1, .88, .72), 3).visible_glossy = False
        st.motes(60, ((-5, 6), (-2, 11), (.1, 2.2)), .006, st.glow("glitter", (1, .95, .85), 2.2), F, (.6, 0, 0), 3)
        st.grade((.98, .84, .70), 30, 150, .22, .55, 1.0, .06)
    else:
        frost = st.glow("glitter", (.80, .90, 1), 1.8)
        st.motes(110, ((-5, 6), (-2, 9), (.08, 3.0)), .006, frost, F, (.03, 0, -.10), 5)
        st.light("AREA", (-3.8, -4.8, 4.8), (.8, .8, .7), 230, (1, .84, .66), 2.4).visible_glossy = False
        st.light("AREA", (5.0, 4.4, 5.0), (1.4, 1.6, .3), 520, (.46, .64, 1), 3).visible_glossy = False
        st.light("SUN", (6, 9, 6), (0, 3, 0), .8, (.52, .68, 1), .02)
        st.grade(bloom=.45, threshold=1.0, exposure=.36)
    st.camera((-.5, -7.9, 2.35), (.20, 2, 2.35), ctx.move, ctx.amount, F, 29, (1.6, 1.2, .6), 6)


def rock_push(ctx):
    """The answer, cut open like a cake: mud, a few inches of water, thin ice on top, and the ice leaning on a stone until it slides."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(4)
    sky._daysky((.060, .190, .440), (1, .82, .64), .80, .30)
    _range((.075, .045, .034), (.27, .165, .120))
    _playa([], _mud("playa_wet", (.125, .085, .053), (.265, .195, .130), wet=.25), step=.09)
    X0, X1, Y0, Y1, B, D = -5.5, 4.2, 1.7, 4.6, .62, .56   # the slab: width, depth, mud height, water depth
    X, Y, W, L = (X0 + X1) / 2, (Y0 + Y1) / 2, X1 - X0, Y1 - Y0
    m, n, b = st.material("cutmud")                        # layered silt on the cut face
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    z = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1.1, 1.1, 5)}).outputs[0], "Scale": 1.4, "Detail": 12, "Roughness": .7}).outputs[0]
    n.link(n.ramp(z, [(.30, (.060, .034, .018)), (.48, (.175, .110, .062)), (.62, (.33, .235, .150)), (.75, (.135, .082, .046))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .85
    n.link(n.add("ShaderNodeBump", {"Height": z, "Strength": .7, "Distance": .05}).outputs[0], b.inputs["Normal"])
    st.box("slab", (W, L, B), (X, Y, B / 2), m, .02)
    st.box("bed", (W - .02, L - .02, .012), (X, Y, B + .004), _mud("playa_bed", (.200, .135, .082), (.40, .300, .200)), 0)
    water, n, b = st.material("slabwater")
    fr = n.add("ShaderNodeFresnel", {"IOR": 1.33}).outputs[0]
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MINIMUM", 1, n.math("ADD", fr, .10)), 1: n.add("ShaderNodeBsdfTransparent", {"Color": (.66, .90, .97, 1)}).outputs[0], 2: n.add("ShaderNodeBsdfGlossy", {"Roughness": .04, "Color": (.80, .95, 1, 1)}).outputs[0]}).outputs[0], water.node_tree.nodes["Material Output"].inputs["Surface"])
    o = st.box("water", (W, L, D), (X, Y, B + D / 2 + .01), water, 0)
    o.visible_shadow = False
    line = st.surface("waterline", (.45, .66, .74), (.72, .88, .94), (.1, .2))
    st.tube("rimline", [(X0, Y0 - .004, B + D + .01), (X, Y0 - .004, B + D + .01), (X1, Y0 - .004, B + D + .01)], .010, line)
    sx, sy = .15, Y - .45                                   # where the stone starts
    go = lambda t: 1.9 * st.smooth((t - .4) / max(1.5, F / fps - .7))
    stone = _boulder((.66, .56, .92), 11, _dolomite(), (0, 0, 0), .3)
    ice, thick = _pane("slabice", .70, (.80, .90, .95)), .075
    floes = st.empty("floes", (0, 0, 0))
    P = [(X0 + .3 + i * .95 + r.uniform(-.25, .25), Y0 + .35 + j * .95 + r.uniform(-.2, .2)) for i in range(6) for j in range(4)]
    for (px, py), poly in _cells(P, (X0, sx - .60, Y0 + .01, Y1 - .02), .035):
        nq = len(poly)
        st.mesh_obj("pane", [(x, y, B + D + thick) for x, y in poly] + [(x, y, B + D - .01) for x, y in poly], [tuple(range(nq)), tuple(range(2 * nq - 1, nq - 1, -1))] + [(j, nq + j, nq + (j + 1) % nq, (j + 1) % nq) for j in range(nq)], ice, False, floes)
    heap = _pane("heap", .85, (.84, .90, .92))
    for j in range(17):
        w = r.uniform(.12, .30)
        g = st.mesh_obj("sliver", [(-w, -w * .5, 0), (w * .7, -w * .6, 0), (w, w * .4, 0), (-w * .5, w * .7, 0)], [(0, 1, 2, 3)], heap, False, floes)
        g.modifiers.new("t", "SOLIDIFY").thickness = .022
        g.location, g.rotation_euler = (sx - .60 + r.uniform(-.20, .10), sy + r.uniform(-.52, .52), B + D + .10 + .28 * r.random()), (r.uniform(-.5, .5), r.uniform(-1.1, -.3), r.uniform(0, 3))
    # the groove grows behind the stone
    gm = st.surface("groove", (.36, .265, .175), (.55, .43, .30), (.7, .9), 6, .5, 26)
    v, f, k = [], [], 24
    for i in range(k + 1):
        for j, (dy, dz) in enumerate(((-.50, .012), (-.43, .075), (-.36, .020), (0, .012), (.36, .020), (.43, .075), (.50, .012))):
            v.append((i / k, dy + .02 * noise.noise(Vector((i * .6, j, 0))), dz * (1 + .4 * noise.noise(Vector((i * .9, j * 3, 5))))))
    f = [(i * 7 + j, (i + 1) * 7 + j, (i + 1) * 7 + j + 1, i * 7 + j + 1) for i in range(k) for j in range(6)]
    trail = st.mesh_obj("groove", v, f, gm)
    trail.location = (X0 + .02, sy, B + .012)
    bow = st.mesh_obj("bow", [(.52 * math.cos(a) * q, .60 * math.sin(a) * q, h) for a in [(-1.25 + 2.5 * i / 18) for i in range(19)] for q, h in ((1.0, .02), (1.13, .12), (1.30, .0))], [(i * 3 + j, (i + 1) * 3 + j, (i + 1) * 3 + j + 1, i * 3 + j + 1) for i in range(18) for j in range(2)], gm)
    for fr_ in range(0, F + 2, 2):
        d = go(fr_ / fps)
        stone.location, bow.location, floes.location = (sx + d, sy, B - .035), (sx + d, sy, B + .010), (d, 0, 0)
        trail.scale = (sx + d - X0, 1, 1)
        for o, p in ((stone, "location"), (bow, "location"), (floes, "location"), (trail, "scale")):
            o.keyframe_insert(p, frame=fr_)
    st.motes(130, ((-3, 6), (0, 6), (1.7, 3.6)), .008, st.glow("breeze", (.90, .96, 1), 1.6), F, (1.5, 0, 0), 7)   # the light breeze
    st.light("SUN", (-6.5, -2.6, 5.2), (0, 3, 0), 3.0, (1, .82, .58), .015)
    st.light("AREA", (4.6, -4.6, 4.8), (1.8, 2, 1.2), 300, (.66, .82, 1), 3).visible_glossy = False
    st.light("AREA", (3.4, 6.4, 4.2), (1.8, 3, 1.4), 260, (.80, .92, 1), 2).visible_glossy = False
    st.camera((-.4, -6.9, 3.7), (.35, 2, 1.75), ctx.move, ctx.amount, F, 30, (1.6, 2.6, 1.5), 7)
    st.grade((.98, .84, .70), 30, 150, .22, .5, 1.0, .08)


ALL = (racetrack, dust_devil, gps_rocks, frozen_playa, rock_push)
GOLD = ((1, .74, .48), (.62, .80, 1), .9)
SETS = {
    "racetrack": dict(hero=(1.6, 1.2, .8), at=(-1.10, -2.4, None), scale=.80, yaw=30, look=(1.5, 1.0, .6), outfit="none", act="amazed", cam=((-.5, -7.9, 2.35), (.20, 2, 2.35), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=GOLD),
    "dust_devil": dict(hero=(2.4, 9, 4), at=(-1.10, -2.5, None), scale=.80, yaw=26, look=(2.4, 9, 4.5), outfit="none", act="brace", cam=((-.5, -8.2, 2.1), (.20, 2, 2.75), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=GOLD),
    "gps_rocks": dict(hero=(1.45, .8, .9), at=(-1.10, -2.4, None), scale=.80, yaw=30, look=(1.45, .8, .9), outfit="none", act="point", cam=((-.5, -7.9, 2.35), (.20, 2, 2.40), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=GOLD),
    "frozen_playa": dict(hero=(1.6, 1.2, .6), at=(-1.10, -2.5, None), scale=.80, yaw=30, look=(1.6, 1.2, .6), outfit="none", act="amazed", cam=((-.5, -7.9, 2.35), (.20, 2, 2.35), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=GOLD),
    "rock_push": dict(hero=(1.6, 3, 1.6), at=(-1.00, -1.8, None), scale=.80, yaw=32, look=(1.6, 3, 1.6), outfit="none", act="point", cam=((-.4, -6.9, 3.7), (.35, 2, 1.75), 30), calm=.35, front=dict(at=(-.8, -2.5, None), yaw=0), light=GOLD),
}
