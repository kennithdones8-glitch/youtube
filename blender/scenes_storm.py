"""Lake Maracaibo's everlasting storm: the village on stilts, the river mouth, the view from orbit, the winds that feed it, and the boat it guides."""
import math
import random

import bpy
from mathutils import Vector, noise

import dressing as dr
import scenes_astrocat as ac
import scenes_ghost as gs
import scenes_hoax as hoax
import scenes_stones as stones
import scenes_sun as sun
import studio as st

TAU = math.tau


def _cloudmat(name, dark, light, glow=(.35, .45, .80), power=.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.6, "Detail": 10, "Roughness": .62}).outputs[0]
    col = n.ramp(a, [(.32, dark), (.68, light)])
    n.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 1
    b.inputs["Specular IOR Level"].default_value = 0
    b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*glow, 1), power
    n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": .8, "Distance": .4}).outputs[0], b.inputs["Normal"])
    n.link(n.add("ShaderNodeMixShader", {0: .45, 1: b.outputs[0], 2: n.add("ShaderNodeBsdfTranslucent", {"Color": col}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def _puffs(mat, n=5):
    """Cauliflower lumps to build thunderheads from."""
    out = []
    for q in range(n):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1)
        o = bpy.context.object
        o.name = "puff%d" % q
        for v in o.data.vertices:
            d = v.co.normalized()
            k = 1 + .30 * noise.fractal(d * 1.4 + Vector((q * 5, 0, 0)), 1, 2, 3)
            k += .26 * (1 - min(1, noise.voronoi(d * 2.6 + Vector((q * 3, 0, 0)))[0][0] * 1.5)) + .10 * (1 - min(1, noise.voronoi(d * 6.5 + Vector((0, q, 0)))[0][0] * 1.6))
            v.co = d * k
        o.data.shade_smooth()
        o.data.materials.append(mat)
        out.append(dr.hide(o))
    return out


def _thunderhead(kinds, cx, cy, z0, w, h, seed, n=34, anvil=True):
    r = random.Random(seed)
    for i in range(n):
        u = r.random()
        k = (1 - .45 * math.sin(math.pi * min(1, u * 1.05))) if u < .8 else 1.35
        x, y = r.gauss(0, .42) * w * k, r.gauss(0, .25) * w
        s = r.uniform(.20, .34) * w * (1.15 - .35 * u)
        dr.copy(kinds[i % len(kinds)], (cx + x, cy + y, z0 + h * u + s * .4), (r.uniform(-.3, .3), r.uniform(-.3, .3), r.uniform(0, 6)), (s * 1.25, s, s * (.85 if u < .8 else .5)))
    if anvil:
        for i in range(12):
            s = r.uniform(.30, .48) * w
            dr.copy(kinds[i % len(kinds)], (cx + r.uniform(-1.1, 1.1) * w, cy + r.uniform(-.2, .3) * w, z0 + h * 1.02 + r.uniform(-.04, .06) * h), (0, 0, r.uniform(0, 6)), (s * 1.9, s * 1.2, s * .28))


def _jag(a, b, r, rough=.16, depth=6):
    pts = [Vector(a), Vector(b)]
    L = (pts[1] - pts[0]).length * rough
    for _ in range(depth):
        q = [pts[0]]
        for p, c in zip(pts, pts[1:]):
            q += [(p + c) / 2 + Vector((r.gauss(0, 1), r.gauss(0, .4), r.gauss(0, .5))) * L * .5, c]
        pts, L = q, L * .54
    return pts


def _strike(ctx, a, b, start, seed, k=.05, color=(.78, .80, 1), power=26, light=None, every=None):
    """One forked bolt. It brightens in a moment and dies away softly; it can come back every few seconds."""
    r = random.Random(seed)
    m, n, bb = st.material("bolt%d" % seed)
    e = n.add("ShaderNodeEmission", {"Color": (*color, 1), "Strength": 0.0})
    vis = n.add("ShaderNodeValue")
    n.link(n.add("ShaderNodeMixShader", {0: vis.outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: e.outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    main = _jag(a, b, r)
    parts = [st.tube("bolt", [tuple(p) for p in main], k, m, None, lambda u: 1.15 - .55 * u)]
    for i in range(7):
        j = r.randint(6, len(main) - 12)
        p = main[j]
        d = (Vector(b) - Vector(a)) * r.uniform(.12, .34) + Vector((r.choice((-1, 1)) * r.uniform(.12, .32) * (Vector(b) - Vector(a)).length, r.uniform(-.3, .3), 0))
        parts.append(st.tube("fork", [tuple(q) for q in _jag(p, p + d, r, .18, 4)], k * .45, m, None, lambda u: 1.1 - .95 * u))
    for o in parts:
        o.visible_shadow = False
    lamps = []
    if light:
        loc, en, size = light
        q = st.light("POINT", loc, (0, 0, 0), 0, (.72, .78, 1), size)
        q.visible_camera = q.visible_glossy = False
        lamps.append((q.data, en))
    F, fps = ctx.frames, ctx.fps
    t0 = start
    marks = []
    while t0 < F / fps + 1:
        marks.append(t0)
        if not every:
            break
        t0 += every
    for f in range(0, F + 1):
        t, v = f / fps, 0.0
        for s in marks:
            u = t - s
            if 0 <= u < 1.3:                           # up in a fifth of a second, so it never strobes
                v = max(v, st.smooth(u / .20) * math.exp(-max(0, u - .2) * 3.2) * (1 - st.smooth((u - .8) / .5)))
        e.inputs["Strength"].default_value = power * v + .001
        e.inputs["Strength"].keyframe_insert("default_value", frame=f)
        vis.outputs[0].default_value = min(1, v * 5)
        vis.outputs[0].keyframe_insert("default_value", frame=f)
        for d, en in lamps:
            d.energy = en * v
            d.keyframe_insert("energy", frame=f)
    return parts


def _lake(ctx, dark=(.004, .012, .024), rip=.32):
    """Flat calm water with little ripples: a mirror for the sky."""
    m, n, b = st.material("lakewater")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*dark, 1), .07
    co = n.add("ShaderNodeMapping", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": (1, 2.4, 1)}).outputs[0]
    w = n.add("ShaderNodeTexNoise", {"Vector": co, "W": 0.0, "Scale": 1.7, "Detail": 7, "Roughness": .6}, noise_dimensions="4D")
    for f in (0, ctx.frames):
        w.inputs["W"].default_value = .55 * f / ctx.fps
        w.inputs["W"].keyframe_insert("default_value", frame=f)
    n.link(n.add("ShaderNodeBump", {"Height": w.outputs[0], "Strength": rip, "Distance": .12}).outputs[0], b.inputs["Normal"])
    return m


def _hut(ctx, loc, yaw, k, seed, paint, lit=True, laundry=False):
    """A wooden house on stilts with a tin roof, a porch and a ladder down to the water."""
    r = random.Random(seed)
    e = st.empty("hut", loc)
    e.rotation_euler, e.scale = (0, 0, yaw), (k, k, k)
    c = (((.055, .170, .185), (.140, .360, .375)), ((.270, .095, .060), (.520, .225, .150)), ((.290, .215, .070), (.560, .440, .170)), ((.060, .130, .075), (.155, .300, .180)))[paint % 4]
    wall, wood, tin = gs._planks("hutwall%d" % (paint % 4), *c, .22), gs._wood("stilt", (.052, .040, .030), (.165, .130, .098)), st.surface("tinroof", (.090, .055, .040), (.260, .190, .150), (.4, .7), 1.6, .4, 9, metallic=.4)
    for x in (-1.5, -.5, .5, 1.5):
        for y in (-1.5, 0, 1.3):
            st.tube("stilt", [(x, y, -1.6), (x + .02, y, -.4), (x, y, .95)], .065, wood, e)
    st.box("deck", (3.7, 3.7, .10), (0, -.25, .98), wood, .02, parent=e)
    st.box("room", (3.0, 2.3, 1.85), (0, .35, 1.95), wall, .02, parent=e)
    st.box("doorway", (.66, .06, 1.45), (-.70, -.81, 1.76), st.glow("hutdoor", (1, .60, .26), 1.9) if lit else st.surface("hutdark", (.006, .006, .008), (.016, .016, .02)), .01, parent=e)
    for x in (.62,):
        st.box("win", (.70, .06, .62), (x, -.81, 2.05), st.glow("hutwindow", (1, .66, .30), 2.3) if lit else st.surface("hutdark", (.006, .006, .008), (.016, .016, .02)), .01, parent=e)
        for dx in (-.42, .42):
            st.box("shutter", (.14, .06, .70), (x + dx, -.85, 2.05), wood, .01, parent=e)
        st.box("cross", (.70, .08, .04), (x, -.84, 2.05), wood, 0, parent=e)
    n = 30
    v = []
    for y, z in ((-2.0, 2.82), (.35, 3.62), (1.75, 2.95)):  # corrugated sheets
        v += [(-1.85 + 3.7 * i / (n * 4), y, z + .028 * math.sin(i * TAU / 4)) for i in range(n * 4 + 1)]
    w = n * 4 + 1
    st.mesh_obj("roof", v, [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(2) for i in range(w - 1)], tin, True, e).modifiers.new("t", "SOLIDIFY").thickness = .03
    for s in (-1, 1):
        st.mesh_obj("gable", [(s * 1.49, -.8, 2.85), (s * 1.49, 1.5, 2.85), (s * 1.49, .35, 3.56)], [(0, 1, 2)], wall, False, e)
    for x in (-1.7, -.2, 1.7):
        st.tube("porchpost", [(x, -1.95, 1.0), (x, -1.95, 1.9), (x, -1.95, 2.80)], .040, wood, e)
    st.tube("rail", [(-.2, -1.95, 1.62), (.8, -1.95, 1.62), (1.7, -1.95, 1.62)], .028, wood, e)
    for i in range(5):
        st.tube("rung", [(-1.25, -2.2 - .02 * i, .78 - .30 * i), (-1.0, -2.2 - .02 * i, .78 - .30 * i), (-.75, -2.2 - .02 * i, .78 - .30 * i)], .022, wood, e)
    for x in (-1.25, -.75):
        st.tube("ladder", [(x, -2.08, 1.05), (x, -2.2, .2), (x, -2.34, -1.2)], .030, wood, e)
    if laundry:
        st.tube("line", [(-1.7, -1.95, 2.45), (-.95, -1.95, 2.36), (-.2, -1.95, 2.45)], .008, wood, e)
        for i in range(4):
            q = st.box("cloth", (.26, .012, .42), (-1.45 + .34 * i, -1.95, 2.17), st.surface("cloth%d" % i, *(((.30, .30, .28), (.62, .62, .58)), ((.20, .03, .03), (.46, .09, .08)), ((.05, .10, .24), (.12, .24, .48)), ((.34, .26, .05), (.66, .52, .14)))[i], (.85, .97), 3, .3), .004, parent=e)
            dr.swing(q, ctx, .16, 1.8, i, 0)
    return e


def _fisher(loc, yaw, k=1.0, arms=((.4, .6), (.4, .6)), i=0):
    M = sun._folk()
    shirt = [st.surface("fshirt%d" % q, a, b, (.8, .95), 3, .4, 24) for q, (a, b) in enumerate((((.30, .30, .27), (.60, .60, .55)), ((.045, .115, .150), (.115, .260, .320)), ((.26, .055, .035), (.50, .140, .095))))][i % 3]
    skin = st.surface("fskin", (.135, .062, .034), (.270, .140, .082), (.45, .65), 5, .1)
    g, h = sun._man(loc, yaw, shirt, M["pants"], skin, st.surface("fstraw", (.30, .22, .10), (.58, .45, .24), (.8, .95), 9, .7), k, arms)
    return g, h


def stilt_village(ctx):
    """A village on stilts in the middle of the lake. sky=storm: lightning all along the horizon. dark: a still, dry, empty night. flag: the storm is back and the state flag is flying."""
    mode, F, fps = ctx.p.get("sky", "storm"), ctx.frames, ctx.fps
    dry, r = mode == "dark", random.Random(40)
    st.world_stars(.9 if dry else .18, (.010, .016, .040) if dry else (.014, .020, .050))
    if dry:
        st.terrain("mud", 90, 300, lambda x, y: -.10 + .05 * st.fbm(x, y, 2.2, 5, 3), _mud(), (0, 34))
        for x, y, a, b in ((2.8, 9.5, 5.0, 1.5), (-6, 16, 6, 2.2), (4, 24, 10, 3)):   # the last puddles
            o = st.lathe("puddle", [(0, 0), (1, 0)], _lake(ctx, rip=.05), 80)
            o.location, o.scale = (x, y, -.045), (a, b, 1)
    else:
        st.box("lake", (120, 90, .02), (0, 37, -.12), _lake(ctx), 0)
    _hut(ctx, (2.05, 5.6, 0), -.28, 1.05, 1, 0, not dry, True)
    _hut(ctx, (-3.4, 10.5, 0), .35, 1.05, 2, 1, not dry)
    _hut(ctx, (5.6, 13.5, 0), -.45, 1.05, 3, 2, not dry)
    _hut(ctx, (.4, 17.5, 0), .10, 1.05, 4, 3, not dry)
    _hut(ctx, (-7.4, 18.5, 0), .4, 1.05, 5, 2, not dry)
    wood = gs._wood("pilewood", (.060, .046, .034), (.185, .145, .108))
    # the jetty Milo stands on
    st.box("jetty", (4.6, 7.4, .10), (-.4, -4.0, -.055), gs._planks("jettywood", (.055, .043, .033), (.180, .140, .105), .24), .01)
    for x in (-2.6, 1.8):
        for y in (-2.6, -.5):
            st.tube("pile", [(x, y, -1.2), (x, y, 0), (x, y, .42)], .09, wood)
    if dry:
        for x, y, a, i in ((.35, 2.4, .5, 0), (1.35, 2.9, -.15, 2), (-.55, 3.6, .8, 1)):
            g, _ = _fisher((x, y, -.08), math.pi + a, 1.08 - .3 * (i == 2), ((.2, .4), (.3, .5)), i)
            dr.swing(g, ctx, .08, .7, i, 2, base=math.pi + a)
        e = st.empty("dryboat", (3.1, 2.4, .12))
        e.rotation_euler = (.30, 0, .4)
        gs._boat(e, (0, 0, 0), 1.0)
        dr.ball("moon", 1.1, st.glow("drymoon", (.86, .88, .92), 1.5), (-6.5, 60, 30), None, 1, 40)
    else:
        for i, (x, y, a) in enumerate(((2.5, 1.35, .35), (-3.6, 4.6, 1.2))):   # canoes nodding at their ropes
            e = st.empty("canoe", (x, y, .0))
            gs._boat(e, (0, 0, .02), .92, a)
            for f in range(0, F + 6, 6):
                t = f / fps
                e.location = (x, y, .02 + .03 * math.sin(t * 1.3 + i))
                e.rotation_euler = (.05 * math.sin(t * 1.1 + i), .03 * math.sin(t * .9), 0)
                e.keyframe_insert("location", frame=f)
                e.keyframe_insert("rotation_euler", frame=f)
        kinds = _puffs(_cloudmat("stormcloud", (.060, .068, .105), (.260, .280, .370), power=.010))
        for i, (x, y, w, h) in enumerate(((-13, 50, 10, 15), (3, 56, 13, 19), (17, 52, 10, 14))):
            _thunderhead(kinds, x, y, 5.5, w, h, i)
        S = ((( -11, 44, 9), (-13, 43, 0), .25, 2.9), ((4.5, 48, 12), (6.5, 47, 0), 1.15, 3.1), ((-3.0, 47, 10), (-5.0, 46, 0), 2.0, 3.4), ((13, 45, 9), (11.5, 44, 0), 2.75, 3.3))
        for i, (a, b, t0, ev) in enumerate(S):
            _strike(ctx, a, b, t0, 10 + i, .085, power=20, light=((a[0], a[1] + 5, 15), 26000, 2.5), every=ev)
        for i, (x, y, z, c) in enumerate(((-13, 45, 17, (.50, .55, 1)), (3, 50, 20, (.72, .55, 1)), (17, 47, 15, (.50, .62, 1)))):
            q = st.light("POINT", (x, y, z), (0, 0, 0), 9000, c, 3)
            q.visible_camera = q.visible_glossy = False
        if mode == "flag":
            pole = st.surface("flagpole", (.30, .30, .31), (.55, .55, .56), (.3, .5), 3, .1, metallic=.6)
            st.tube("pole", [(.55, 1.2, -1), (.55, 1.2, 2), (.55, 1.2, 5.2)], .045, pole)
            dr.ball("finial", .09, st.bronze("finial", .02, 6), (.55, 1.2, 5.25), None, 1, 16)
            _zulia(ctx, (.60, 1.2, 3.55), 2.55, 1.55)
            st.light("SPOT", (-.5, -4, 1.0), (1.8, 1.2, 4.3), 900, (1, .90, .76), .3, .7, .7)
    st.motes(70, ((-5, 7), (0, 14), (.2, 3)), .010, st.glow("lakefly", (.8, 1, .5), 5), F, (.10, 0, .05), 5)
    if not dry:
        for x, y in ((2.7, 4.2), (-3.2, 9.2)):
            q = st.light("POINT", (x, y, 1.9), (0, 0, 0), 60, (1, .62, .28), .2)
            q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.8, -4.8, 4.8), (.6, 1.5, 1), 260 if not dry else 230, (1, .82, .60), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -2.4, 6.0), (2, 5, 1.6), 520 if not dry else 460, (.55, .68, 1), 3).visible_glossy = False
    st.light("SUN", (-4, -2, 7), (0, 5, 0), .35 if not dry else .55, (.55, .66, 1), .1)
    st.camera((-.5, -8.2, 2.1), (.20, 2, 2.80), ctx.move, ctx.amount, F, 29, (1.6, 4, 1.6), 7)
    st.grade(bloom=.50, threshold=1.0, exposure=.38)


def _mud():
    return stones._mud("lakebed", (.085, .070, .056), (.235, .200, .165))


def _zulia(ctx, loc, W, H):
    """The flag of the state of Zulia: blue over black, a yellow sun, and a lightning bolt across the middle."""
    e = st.empty("flag", loc)
    blue, black, gold, bolt = st.surface("zblue", (.006, .040, .190), (.018, .095, .380), (.7, .9), 4, .2), st.surface("zblack", (.004, .004, .005), (.014, .014, .016), (.7, .9), 4, .2), st.surface("zgold", (.62, .40, .012), (.88, .62, .040), (.6, .8), 4, .1), st.surface("zwhite", (.70, .70, .68), (.88, .88, .86), (.6, .8), 4, .1)
    nx, nz = 40, 14
    parts = []

    def ripple(x, t):
        u = x / W
        return .17 * u * math.sin(x * 3.0 - t * 4.6) + .05 * u * math.sin(x * 6.1 - t * 6.3 + 1)
    for mat, z0, z1 in ((blue, H / 2, H), (black, 0, H / 2)):
        v = [(W * i / nx, 0, z0 + (z1 - z0) * j / nz) for j in range(nz + 1) for i in range(nx + 1)]
        parts.append((st.mesh_obj("cloth", v, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)], mat, True, e), 0))
    cx, cz, R = W / 2, H / 2, H * .21
    v = [(cx, 0, cz)] + [(cx + R * math.cos(TAU * i / 48), 0, cz + R * math.sin(TAU * i / 48)) for i in range(48)]
    f = [(0, 1 + i, 1 + (i + 1) % 48) for i in range(48)]
    for i in range(12):
        a, k = TAU * i / 12, len(v)
        v += [(cx + R * 1.10 * math.cos(a - .15), 0, cz + R * 1.10 * math.sin(a - .15)), (cx + R * 1.10 * math.cos(a + .15), 0, cz + R * 1.10 * math.sin(a + .15)), (cx + R * 1.62 * math.cos(a), 0, cz + R * 1.62 * math.sin(a))]
        f.append((k, k + 1, k + 2))
    parts.append((st.mesh_obj("sunmark", v, f, gold, False, e), .012))
    z_ = [(.82, .93), (.40, .52), (.52, .55), (.18, .07), (.60, .48), (.48, .45)]
    v = [(W * (.5 + (x - .5) * .62), 0, H * z) for x, z in z_]
    parts.append((st.mesh_obj("boltmark", v, [(0, 1, 2), (0, 2, 4), (1, 5, 2), (2, 5, 4), (5, 3, 4)], bolt, False, e), .024))
    for o, off in parts:
        base = [w.co.copy() for w in o.data.vertices]
        o.shape_key_add(name="flat")
        N = 10
        for q in range(N):                                 # ten drawings of the wave, blended in a loop
            s = o.shape_key_add(name="w%d" % q)
            for i, c in enumerate(base):
                s.data[i].co = (c.x, ripple(c.x, q / N * TAU / 4.6) - off, c.z - .06 * (c.x / W) ** 2)
            step = TAU / 4.6 / N * ctx.fps
            for f_ in range(0, ctx.frames + 3, 3):
                u = (f_ / step) % N
                d = min(abs(u - q), N - abs(u - q))
                s.value = max(0, 1 - d)
                s.keyframe_insert("value", frame=f_)
    return e


def river_storm(ctx):
    """Where the Catatumbo river meets the lake: black palms, still water, and bolt after bolt standing over the marsh."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(280)
    st.world_stars(.12, (.020, .018, .050))
    st.box("water", (120, 80, .02), (0, 32, -.10), _lake(ctx, (.006, .010, .024), .26), 0)
    grass = st.surface("marsh", (.010, .022, .012), (.036, .062, .030), (.85, .97), 1.4, .9, 12)
    river = lambda y: 1.2 + 1.6 * math.sin(y * .16) - .02 * y
    st.terrain("banks", 60, 300, lambda x, y: -.42 + .62 * st.smooth((abs(x - river(y)) - (1.7 + .10 * max(0, y))) / 1.3) * (1 if y < 26 else max(0, 1 - (y - 26) / 5)) + .06 * st.fbm(x, y, 1.1, 5, 4) + .38 * math.exp(-((x + 1.0) / 1.9) ** 2 - ((y + 3.0) / 2.6) ** 2), grass, (0, 19))
    leaf, bark = st.surface("palmdark", (.006, .018, .010), (.022, .055, .028), (.45, .7), 3, .3), st.surface("palmbark", (.030, .024, .020), (.090, .074, .060), (.85, .97), 4, .7, 12)
    kinds = [_palm(i, leaf, bark) for i in range(4)]
    for i in range(46):
        y = r.uniform(4.5, 26)
        s = r.choice((-1, 1))
        x = river(y) + s * (2.8 + .10 * y + abs(r.gauss(0, 3.2)))
        if x > 2 and y < 6:
            continue
        k = r.uniform(.9, 1.45)
        e = st.empty("palmtree", (x, y, -.05))
        e.scale, e.rotation_euler = (k, k, k), (r.uniform(-.05, .05), r.uniform(-.05, .05), r.uniform(0, 6))
        for o in kinds[i % 4]:
            dr.copy(o, (0, 0, 0), parent=e)
    reed = [dr.tuft("reed%d" % i, st.surface("reedgreen", (.018, .040, .016), (.060, .105, .042), (.6, .85), 3, .3), 40, 1.1 + .2 * i, .28, i) for i in range(3)]
    for i in range(260):
        y = r.uniform(-1.0, 16)
        s = r.choice((-1, 1))
        x = river(y) + s * (1.9 + .10 * max(0, y) + abs(r.gauss(0, 1.2)))
        if -2.6 < x < .5 and y < .6:
            continue
        dr.copy(reed[i % 3], (x, y, -.12), (0, 0, r.uniform(0, 6)), r.uniform(.6, 1.25))
    pad = st.surface("lilypad", (.014, .050, .022), (.045, .120, .050), (.25, .45), 4, .2)
    for i in range(26):
        y = r.uniform(.5, 10)
        o = st.mesh_obj("pad", [(0, 0, 0)] + [(math.cos(a), math.sin(a), 0) for a in [.25 + (TAU - .5) * j / 20 for j in range(21)]], [(0, j, j + 1) for j in range(1, 21)], pad, False)
        o.location, o.scale, o.rotation_euler = (river(y) + r.uniform(-1.5, 1.5), y, -.075), (r.uniform(.12, .26),) * 3, (0, 0, r.uniform(0, 6))
    kinds2 = _puffs(_cloudmat("marshcloud", (.075, .060, .110), (.300, .250, .390), (.55, .38, .85), .012))
    for i, (x, y, w, h) in enumerate(((-9, 44, 11, 15), (8, 47, 13, 18), (24, 52, 10, 13))):
        _thunderhead(kinds2, x, y, 6.5, w, h, 20 + i)
    S = (((3.5, 38, 11.5), (2.0, 37, .2), .15, 2.4, .10), ((-6.5, 39, 10), (-8.5, 38, .2), .95, 2.6, .085), ((9.0, 40, 11), (11.0, 39, .2), 1.65, 2.8, .085), ((-1.5, 41, 11), (-3.0, 40, .2), 2.35, 3.0, .075))
    for i, (a, b, t0, ev, k) in enumerate(S):
        _strike(ctx, a, b, t0, 30 + i, k, (.86, .78, 1), 22, ((a[0], a[1] + 4, 15), 15000, 2.5), ev)
    for x, y, z, c in ((-9, 39, 16, (.72, .48, 1)), (8, 42, 19, (.50, .54, 1))):
        q = st.light("POINT", (x, y, z), (0, 0, 0), 13000, c, 3)
        q.visible_camera = q.visible_glossy = False
    heron, beak = st.surface("heronwhite", (.40, .42, .45), (.68, .70, .73), (.7, .9), 6, .4), st.surface("heronbeak", (.40, .26, .04), (.66, .46, .10), (.3, .5))
    h = st.empty("heron", (2.35, 2.6, -.08))
    v, f = [], []
    ac._blob(v, f, (0, 0, .98), (.13, .25, .13), .35)
    ac._limb(v, f, [(0, -.18, 1.08), (0, -.30, 1.30), (0, -.18, 1.50), (0, -.24, 1.68)], [.060, .036, .034, .040])
    ac._blob(v, f, (0, -.27, 1.70), (.045, .075, .045))
    hoax._skin("heron", v, f, heron, h, .016, 5)
    st.tube("beak", [(0, -.32, 1.70), (0, -.44, 1.69), (0, -.56, 1.67)], .016, beak, h, lambda u: 1.2 - 1.0 * u)
    for s in (-1, 1):
        st.tube("leg", [(s * .045, .02, .88), (s * .045, .05, .46), (s * .045, .0, 0)], .013, beak, h)
    dr.swing(h, ctx, .10, .8, 0, 2, base=.5)
    st.motes(90, ((-5, 6), (0, 12), (.1, 2.6)), .010, st.glow("marshfly", (.85, 1, .45), 7), F, (.12, 0, .05), 5)
    st.light("AREA", (-3.8, -4.8, 4.8), (.6, 1.5, 1), 270, (1, .82, .62), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -2.4, 6.0), (1.6, 5, 1), 760, (.60, .62, 1), 3).visible_glossy = False
    st.light("SUN", (3, -2, 7), (0, 5, 0), .35, (.62, .62, 1), .1)
    st.camera((-.5, -8.2, 2.2), (.20, 2, 2.85), ctx.move, ctx.amount, F, 29, (1.6, 4, 1.4), 7)
    st.grade(bloom=.52, threshold=1.0, exposure=.38)


def _palm(seed, leaf, bark):
    r = random.Random(seed)
    v, f = [], []
    H = 3.6 + r.random()
    top = Vector((r.uniform(-.5, .5), r.uniform(-.3, .3), H))
    for i in range(17):
        a, up = TAU * i / 17 + r.uniform(-.2, .2), r.uniform(.1, 1.1)
        L = r.uniform(1.2, 1.7)
        d, s_ = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        P = [top + d * L * u + Vector((0, 0, up * u - 1.5 * u * u)) for u in [j / 18 for j in range(19)]]
        for j, (p, q) in enumerate(zip(P, P[1:])):
            w = .36 * math.sin(math.pi * min(1, (j + 1.6) / 20)) ** .6
            for s in (-1, 1):
                k = len(v)
                v.extend((tuple(p), tuple(q), tuple(p.lerp(q, 1.3) + s_ * s * w - Vector((0, 0, w * .55)))))
                f.append((k, k + 1, k + 2))
    o = st.mesh_obj("fronds", v, f, leaf, False)
    t = st.tube("trunk", [(0, 0, -.3), (top.x * .25, top.y * .3, H * .5), tuple(top)], .10, bark, None, lambda u: 1.35 - .6 * u)
    return [dr.hide(o), dr.hide(t)]


def storm_orbit(ctx):
    """From a NASA satellite at night: the dark coast, the lights of towns, and one spot that never stops flashing."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(233)
    st.world_stars(.9, (.0, .001, .003))
    R, C = 34.0, Vector((1.0, 30.0, -29.5))
    m, n, b = st.material("nightearth")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    land = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .085, "Detail": 12, "Roughness": .58}).outputs[0]
    is_land = n.add("ShaderNodeMapRange", {"Value": land, "From Min": .495, "From Max": .505}).outputs[0]
    ground = n.ramp(n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .6, "Detail": 9}).outputs[0], [(.35, (.020, .036, .022)), (.65, (.070, .078, .045))])
    n.link(n.add("ShaderNodeMix", {0: is_land, 6: (.004, .014, .038, 1), 7: ground}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .55
    town = n.math("GREATER_THAN", n.math("MULTIPLY", n.math("SUBTRACT", .22, n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 3.2}).outputs[0]), n.add("ShaderNodeMapRange", {"Value": n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .34, "Detail": 4}).outputs[0], "From Min": .50, "From Max": .68}).outputs[0]), .055)
    b.inputs["Emission Color"].default_value = (1, .66, .28, 1)
    n.link(n.math("MULTIPLY", n.math("MULTIPLY", town, is_land), 2.8), b.inputs["Emission Strength"])
    dr.ball("earth", R, m, C, None, 1, 220)
    # thin cloud, and the blue edge of the air
    cl, n, b = st.material("nightclouds")
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": .20, "Detail": 12, "Roughness": .64, "Distortion": .8}).outputs[0]
    n.link(n.add("ShaderNodeMixShader", {0: n.add("ShaderNodeMapRange", {"Value": a, "From Min": .50, "From Max": .72, "To Max": .75}).outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: n.add("ShaderNodeBsdfDiffuse", {"Color": (.30, .34, .44, 1)}).outputs[0]}).outputs[0], cl.node_tree.nodes["Material Output"].inputs["Surface"])
    dr.ball("cloudshell", R * 1.004, cl, C, None, 1, 200)
    air, n, b = st.material("airglow")
    fc = n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeBsdfTransparent").outputs[0], 1: n.add("ShaderNodeEmission", {"Color": (.16, .46, 1, 1), "Strength": n.math("MULTIPLY", n.math("POWER", fc, 9), .55)}).outputs[0]}).outputs[0], air.node_tree.nodes["Material Output"].inputs["Surface"])
    o = dr.ball("air", R * 1.014, air, C, None, 1, 180)
    o.visible_shadow = False
    # the storm: cloud towers on the curve, lit from inside
    kinds = _puffs(_cloudmat("orbitcloud", (.110, .125, .175), (.340, .370, .470), power=.014))

    def on(x, y):
        q = Vector((x, y, 0)) - Vector((C.x, C.y, 0))
        return Vector((x, y, C.z + math.sqrt(max(0, R * R - q.length_squared))))
    SX, SY = 1.7, 15.5
    for i in range(70):
        a, d = r.uniform(0, TAU), abs(r.gauss(0, 1.35))
        p = on(SX + d * math.cos(a) * 1.35, SY + d * math.sin(a) * 1.7)
        s = r.uniform(.34, .72) * (1.25 - .18 * d)
        dr.copy(kinds[i % 5], p + Vector((0, 0, .15 * s)), (r.uniform(-.3, .3), r.uniform(-.3, .3), r.uniform(0, 6)), (s, s, s * r.uniform(.55, .95)))
    for i in range(13):                                    # flash after flash, here and there inside it
        a, d = r.uniform(0, TAU), abs(r.gauss(0, 1.0))
        p = on(SX + d * math.cos(a) * 1.2, SY + d * math.sin(a) * 1.4) + Vector((0, -.5, .85))
        q = st.light("POINT", p, (0, 0, 0), 0, (.66, .74, 1) if i % 3 else (.86, .70, 1), .30)
        q.visible_camera = q.visible_glossy = False
        s0, ev = r.uniform(0, 1.8), r.uniform(1.5, 2.6)
        for f in range(0, F + 1):
            u = (f / fps - s0) % ev if f / fps >= s0 else 9
            q.data.energy = 190 * (st.smooth(u / .18) * math.exp(-u * 3.2) if u < 1.5 else 0)
            q.data.keyframe_insert("energy", frame=f)
    # a ring drawn round the place
    ring = st.glow("markring", (1, .72, .22), 3.2)
    pts = [on(SX + 3.6 * math.cos(TAU * i / 80), SY + 4.4 * math.sin(TAU * i / 80)) + Vector((0, 0, .25)) for i in range(81)]
    for i in range(0, 80, 4):
        st.tube("dash", [tuple(p) for p in pts[i:i + 3]], .035, ring)
    # the satellite
    e = st.empty("satellite", (1.75, 3.0, 4.95))
    foil, cell, white = st.bronze("satfoil", 0, 3), st.surface("solarcell", (.006, .012, .050), (.018, .038, .130), (.10, .25), 3, .1), st.surface("satwhite", (.40, .41, .43), (.66, .67, .69), (.4, .6), 3, .2)
    st.box("bus", (.72, .62, .95), (0, 0, 0), foil, .04, parent=e)
    st.box("deckplate", (.80, .70, .06), (0, 0, -.50), white, .01, parent=e)
    st.lathe("camera", [(0, 0), (.13, 0), (.16, -.30), (.13, -.30), (.10, -.05)], st.surface("satblack", (.006, .006, .007), (.02, .02, .022), (.3, .5)), 30, e).location = (-.15, -.05, -.53)
    dr.ball("glass", .11, dr.glass("satlens", (.5, .8, 1), 1), (-.15, -.05, -.78), e, .5, 24)
    st.lathe("dish", [(.03, 0), (.20, .06), (.32, .17), (.31, .18), (.18, .08), (.03, .02)], white, 36, e).location = (.18, .0, .52)
    for s in (-1, 1):
        st.tube("arm", [(s * .36, 0, .05), (s * .60, 0, .05), (s * .80, 0, .05)], .025, white, e)
        for i in range(3):
            st.box("panel", (.66, .03, .92), (s * (1.14 + .70 * i), 0, .05), cell, .01, parent=e)
            for q in range(1, 4):
                st.box("grid", (.66, .036, .010), (s * (1.14 + .70 * i), 0, -.41 + .23 * q), white, 0, parent=e)
            st.box("grid", (.010, .036, .92), (s * (1.14 + .70 * i), 0, .05), white, 0, parent=e)
    dr.ball("beacon", .035, st.glow("satred", (1, .10, .06), 12), (0, -.33, .40), e, 1, 12)
    for f in range(0, F + 4, 4):
        t = f / fps
        e.rotation_euler = (-.42 + .04 * math.sin(t * .5), .10 * math.sin(t * .4), .34 + .10 * math.sin(t * .3))
        e.location = (1.75 + .05 * t, 3.0, 4.95 + .06 * math.sin(t * .7))
        e.keyframe_insert("rotation_euler", frame=f)
        e.keyframe_insert("location", frame=f)
    # Milo's perch: a small moon-grey rock floating along
    k = st.rock("perch", (1.9, 1.7, .55), st.surface("perchrock", (.060, .058, .064), (.200, .195, .205), (.85, .97), 1.4, .8, 9), 4, 5, .18)
    k.location = (-1.05, -2.6, -.48)
    for v in k.data.vertices:                              # flat on top
        v.co.z = min(v.co.z, .47)
    st.light("SUN", (6, -2, 5), (0, 3, 0), 1.0, (1, .95, .88), .01)
    st.light("AREA", (-3.8, -4.8, 4.8), (.6, 1.0, 1.4), 230, (1, .86, .68), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -2.4, 6.0), (1.8, 3, 4.5), 330, (.60, .76, 1), 2.6).visible_glossy = False
    st.camera((-.5, -8.2, 2.3), (.20, 2, 2.95), ctx.move, ctx.amount, F, 29, (1.6, 4, 3.5), 7)
    st.grade(bloom=.50, threshold=1.0, exposure=.30)


def night_winds(ctx):
    """How it works, as a model: a lake ringed by mountains, cool blue air sliding down the slopes, warm air rising off the water, and a thunderhead where they meet."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(9)
    st.world_stars(.5, (.010, .014, .036))
    X, Y, Z = 1.45, 6.0, 1.05
    earth_, n, b = st.material("modelland")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    s = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 3.2, "Detail": 9, "Roughness": .62}).outputs[0]
    h = n.math("ADD", s, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), .9))
    n.link(n.ramp(n.add("ShaderNodeMapRange", {"Value": h, "From Min": -.1, "From Max": 2.6}).outputs[0], [(.05, (.040, .085, .030)), (.30, (.085, .125, .050)), (.52, (.165, .125, .085)), (.74, (.150, .140, .140)), (.88, (.74, .77, .82))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .85
    n.link(n.add("ShaderNodeBump", {"Height": n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 11, "Detail": 7}).outputs[0], "Strength": .8, "Distance": .06}).outputs[0], b.inputs["Normal"])
    e = st.empty("model", (X, Y, Z + .35))
    e.rotation_euler = (.34, 0, 0)
    RR = 3.35

    def hz(x, y):
        d = math.hypot(x, y) / RR
        a_ = math.atan2(y, x)
        gap = math.exp(-((math.atan2(math.sin(a_ + math.pi / 2), math.cos(a_ + math.pi / 2))) / .85) ** 2)   # open toward us
        rim = math.exp(-((d - .78) / .20) ** 2) * (1 - .93 * gap)
        return -.16 + .16 * st.smooth((d - .42) / .10) + rim * (1.55 + .62 * noise.fractal(Vector((x * .9, y * .9, 3)), 1, 2, 7))
    v, f, M, N = [], [], 90, 200
    for j in range(M + 1):
        for i in range(N):
            q = RR * j / M
            x, y = q * math.cos(TAU * i / N), q * math.sin(TAU * i / N)
            v.append((x, y, hz(x, y)))
    f = [(j * N + i, (j + 1) * N + i, (j + 1) * N + (i + 1) % N, j * N + (i + 1) % N) for j in range(M) for i in range(N)]
    k = len(v)
    v += [(RR * .97 * math.cos(TAU * i / N), RR * .97 * math.sin(TAU * i / N), -.95 + .10 * noise.noise(Vector((i * .1, 0, 0)))) for i in range(N)]
    f += [(M * N + i, k + i, k + (i + 1) % N, M * N + (i + 1) % N) for i in range(N)]
    st.mesh_obj("land", v, f, earth_, True, e)
    w = st.lathe("lake", [(0, 0), (RR * .52, 0)], _lake(ctx, (.010, .060, .110), .22), 90, e)
    w.location = (0, 0, -.045)
    st.lathe("plinth", [(0, 0), (2.5, 0), (2.7, -.12), (2.7, -.45), (0, -.45)], gs._wood("plinthwood", (.045, .024, .013), (.140, .078, .043)), 80).location = (X, Y, .45)
    # winds: glowing threads that run along their paths
    def thread(name, path, color, sp, n_, wd):
        m, n, b = st.material(name)
        u = n.add("ShaderNodeAttribute", attribute_name="run").outputs["Fac"]
        ph = n.add("ShaderNodeValue").outputs[0]
        for fr in (0, F):
            ph.default_value = -sp * fr / fps
            ph.keyframe_insert("default_value", frame=fr)
        saw = n.math("FRACT", n.math("ADD", n.math("MULTIPLY", u, 1.6), ph))
        glow_ = n.math("MULTIPLY", n.math("POWER", saw, 2.2), n.math("MULTIPLY", n.math("MULTIPLY", u, n.math("SUBTRACT", 1, u)), 4))
        n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeBsdfTransparent").outputs[0], 1: n.add("ShaderNodeEmission", {"Color": (*color, 1), "Strength": n.math("MULTIPLY", glow_, 3.4)}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
        for i in range(n_):
            P = path(i / n_, i)
            K = len(P)
            v, f, run = [], [], []
            for j, p in enumerate(P):
                t = (P[min(j + 1, K - 1)] - P[max(j - 1, 0)]).normalized()
                side = t.cross(Vector((0, -1, .2))).normalized() * wd * (.4 + .6 * math.sin(math.pi * j / (K - 1)))
                v += [tuple(p - side), tuple(p + side)]
                run += [j / (K - 1)] * 2
            f = [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(K - 1)]
            o = st.mesh_obj("thread", v, f, m, True, e)
            at = o.data.attributes.new("run", "FLOAT", "POINT")
            at.data.foreach_set("value", run)
            o.visible_shadow = False

    def down(u, i):
        a_ = -.25 + (math.pi + .5) * u + .1 * math.sin(i * 3)
        P = []
        for j in range(30):
            q = 1 - j / 29
            d = RR * (.14 + .72 * q)
            aa = a_ + .55 * (1 - q)
            x, y = d * math.cos(aa), d * math.sin(aa)
            P.append(Vector((x, y, max(hz(x, y), -.02) + .14 + .10 * math.sin(i + j * .3))))
        return P

    def rise(u, i):
        a_, d = TAU * u * 2.4, .15 + .75 * ((i * .37) % 1)
        return [Vector((d * (1 - .35 * q) * math.cos(a_ + 1.7 * q), d * (1 - .35 * q) * math.sin(a_ + 1.7 * q), .05 + 2.35 * q)) for q in [j / 29 for j in range(30)]]
    thread("coolair", down, (.16, .56, 1), .60, 26, .045)
    thread("warmair", rise, (1, .40, .10), .55, 18, .042)
    # the thunderhead over the middle
    kinds = _puffs(_cloudmat("modelcloud", (.36, .39, .46), (.78, .80, .86), power=.05))
    q = st.empty("cloudgrp", (0, 0, 0), e)
    r2 = random.Random(4)
    for i in range(120):
        u = r2.random()
        s_ = r2.uniform(.17, .36)
        wd = (1.1 - .5 * u) if u < .7 else 1.75
        dr.copy(kinds[i % 5], (r2.gauss(0, .42) * wd, r2.gauss(0, .36) * wd, 2.45 + 1.55 * u), (r2.uniform(-.3, .3), r2.uniform(-.3, .3), r2.uniform(0, 6)), (s_ * 1.2, s_, s_ * (.85 if u < .75 else .42)), q)
    for i, (x, t0, ev) in enumerate(((-.30, .4, 2.2), (.38, 1.3, 2.4), (.05, 2.1, 2.7))):
        _strike(ctx, (X + x, Y - .75, Z + 2.75), (X + x * 1.7, Y - .30, Z + .32), t0, 50 + i, .020, (.90, .88, 1), 24, ((X + x, Y - .3, Z + 3.0), 130, .25), ev)
    for f in range(0, F + 6, 6):
        q.rotation_euler = (0, 0, .10 * f / fps)
        q.keyframe_insert("rotation_euler", frame=f)
    st.box("floor", (40, 40, .1), (0, 8, -.05), gs._planks("modelfloor", (.040, .026, .018), (.125, .084, .056), .3), 0)
    st.light("AREA", (X - 3.0, 2.2, 6.6), (X, Y, 1.6), 620, (.62, .76, 1), 2.4).visible_glossy = False
    st.light("AREA", (X + 4.2, 4.2, 5.0), (X, Y, 1.6), 520, (1, .74, .46), 2.0).visible_glossy = False
    st.light("AREA", (-3.8, -4.8, 4.8), (.6, 1.5, 1), 270, (1, .84, .64), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -2.4, 5.2), (1.6, 2, 1.4), 220, (.60, .76, 1), 2.6).visible_glossy = False
    st.motes(80, ((-3, 5), (0, 9), (.4, 6)), .008, st.glow("modeldust", (.8, .9, 1), 2), F, (.05, 0, .05), 5)
    st.camera((-.5, -8.1, 2.7), (.20, 2, 2.75), ctx.move, ctx.amount, F, 29, (1.4, 4.6, 2.2), 7)
    st.grade(bloom=.46, threshold=1.0, exposure=.26)


def lightning_boat(ctx):
    """Out on the open lake at night, a fisherman steers his little boat home by the flashes on the horizon."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(400)
    st.world_stars(1.5, (.010, .016, .042))
    st.box("lake", (160, 120, .02), (0, 52, -.42), _lake(ctx, (.004, .014, .030), .55), 0)
    # far off, low: the storm
    kinds = _puffs(_cloudmat("farcloud", (.070, .080, .125), (.270, .290, .390), power=.012))
    for i, (x, w, h) in enumerate(((1.0, 11, 13), (15, 9, 9), (-13, 9, 8))):
        _thunderhead(kinds, x, 82, 3.5, w, h, 60 + i, 30)
    for i, (x, t0, ev) in enumerate(((2.5, .2, 2.3), (-3.0, 1.0, 2.6), (8.0, 1.75, 2.9), (13.5, 2.5, 3.2))):
        _strike(ctx, (x, 74, 8.5), (x + r.uniform(-1.5, 1.5), 73, -.3), t0, 70 + i, .10, (.84, .84, 1), 22, ((x, 77, 11), 26000, 2.5), ev)
    for x, c in ((1, (.52, .58, 1)), (15, (.70, .54, 1)), (-13, (.52, .58, 1))):
        q = st.light("POINT", (x, 74, 13), (0, 0, 0), 7000, c, 3)
        q.visible_camera = q.visible_glossy = False
    # his boat
    B = st.empty("fisherboat", (1.55, 3.4, -.30))
    gs._boat(B, (0, 0, .12), 1.28, .55)
    wood, net = gs._wood("oarwood", (.10, .058, .030), (.27, .170, .098)), st.surface("net", (.10, .13, .10), (.24, .29, .23), (.85, .97), 14, 1.0, 30)
    g, h = _fisher((-.45, -.25, -.10), 2.35, 1.02, ((1.1, .6), (2.5, .15)), 1)
    g.parent = B
    st.lathe("netpile", [(0, .26), (.18, .23), (.33, .12), (.42, 0), (0, 0)], net, 30, B).location = (.75, .46, .04)
    st.tube("mastpole", [(1.15, .70, 0), (1.15, .70, .8), (1.15, .70, 1.55)], .028, wood, B)
    lamp = st.empty("lantern", (1.15, .70, 1.55), B)
    st.lathe("lampcap", [(0, .02), (.09, -.04), (.07, -.05), (0, -.03)], st.surface("lampiron", (.012, .012, .013), (.04, .04, .042), (.4, .6)), 20, lamp)
    st.lathe("lampbase", [(0, -.24), (.08, -.24), (.08, -.28), (0, -.28)], st.surface("lampiron", (.012, .012, .013), (.04, .04, .042), (.4, .6)), 20, lamp)
    dr.ball("flame", .055, st.glow("boatlamp", (1, .66, .26), 22), (0, 0, -.15), lamp, 1.4, 16)
    q = st.light("POINT", (0, 0, -.12), (0, 0, 0), 95, (1, .64, .28), .10)
    q.parent = lamp
    q.visible_camera = q.visible_glossy = False
    fish = st.surface("fishsilver", (.22, .25, .28), (.52, .57, .61), (.12, .25), 9, .2, metallic=.5)
    st.lathe("basket", [(0, 0), (.20, 0), (.26, .26), (.24, .26), (.18, .03), (0, .03)], st.surface("basket", (.16, .10, .045), (.38, .26, .13), (.8, .95), 9, .9, 24), 28, B).location = (.12, .42, .02)
    for i in range(7):
        v, f = [], []
        ac._blob(v, f, (0, 0, 0), (.13, .045, .032))
        k = len(v)
        v += [(.12, 0, 0), (.20, .055, 0), (.18, 0, 0), (.20, -.055, 0)]
        f += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
        o = st.mesh_obj("fish", v, f, fish, True, B)
        o.location, o.rotation_euler = (.12 + r.uniform(-.09, .09), .42 + r.uniform(-.09, .09), .24 + .02 * i), (r.uniform(-.5, .5), r.uniform(-.7, .7), r.uniform(0, 6))
    for f in range(0, F + 3, 3):
        t = f / fps
        B.location = (1.55 + .05 * t, 3.4 + .06 * t, -.30 + .05 * math.sin(t * 1.25))
        B.rotation_euler = (.050 * math.sin(t * 1.05), .035 * math.sin(t * .85 + 1), .03 * math.sin(t * .4))
        lamp.rotation_euler = (.14 * math.sin(t * 1.7), .10 * math.sin(t * 1.4), 0)
        h[1].rotation_euler = (-.15 + .06 * math.sin(t * 1.8), 0, -.25)
        B.keyframe_insert("location", frame=f)
        B.keyframe_insert("rotation_euler", frame=f)
        lamp.keyframe_insert("rotation_euler", frame=f)
        h[1].keyframe_insert("rotation_euler", frame=f)
    # Milo stands in the bow of a second boat, nearer us
    st.box("dock", (3.6, 7.0, .10), (-1.0, -4.4, -.055), gs._planks("jettywood", (.055, .043, .033), (.180, .140, .105), .24), .01)
    for x in (-2.6, .6):
        st.tube("pile", [(x, -1.1, -1.2), (x, -1.1, 0), (x, -1.1, .42)], .09, wood)
    st.light("AREA", (-3.8, -4.8, 4.8), (.4, .5, 1), 230, (1, .82, .60), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -2.0, 6.0), (1.6, 3.4, .6), 460, (.52, .66, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.1), (.20, 2, 2.75), ctx.move, ctx.amount, F, 29, (1.6, 3.4, 1.2), 7)
    st.grade(bloom=.52, threshold=1.0, exposure=.38)


ALL = (stilt_village, river_storm, storm_orbit, night_winds, lightning_boat)
LANTERN = ((1, .80, .56), (.50, .64, 1), .85)
SPACE = ((1, .88, .70), (.55, .72, 1), .9)
SETS = {
    "stilt_village": dict(hero=(1.8, 5, 1.8), at=(-1.10, -2.5, 0), scale=.80, yaw=28, look=(1.8, 6, 3.4), outfit="none", act="amazed", cam=((-.5, -8.2, 2.1), (.20, 2, 2.80), 29), calm=.35, front=dict(at=(-.85, -3.1, 0), yaw=0), light=LANTERN),
    "river_storm": dict(hero=(1.8, 6, 2.2), at=(-1.10, -2.5, None), scale=.80, yaw=28, look=(1.8, 7, 3.6), outfit="none", act="brace", cam=((-.5, -8.2, 2.2), (.20, 2, 2.85), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=LANTERN),
    "storm_orbit": dict(hero=(1.7, 5, 3.6), at=(-1.10, -2.5, 0), scale=.80, yaw=28, look=(1.7, 6, 3.2), outfit="none", act="point", cam=((-.5, -8.2, 2.3), (.20, 2, 2.95), 29), calm=.35, front=dict(at=(-.95, -2.8, 0), yaw=0), light=SPACE),
    "night_winds": dict(hero=(1.45, 5, 2.6), at=(-1.10, -2.4, 0), scale=.80, yaw=28, look=(1.45, 5, 2.8), outfit="none", act="point", cam=((-.5, -8.1, 2.7), (.20, 2, 2.75), 29), calm=.35, front=dict(at=(-.85, -3.0, 0), yaw=0), light=SPACE),
    "lightning_boat": dict(hero=(1.6, 3.4, 1.2), at=(-1.10, -2.5, 0), scale=.80, yaw=28, look=(1.6, 4, 2.6), outfit="none", act="amazed", cam=((-.5, -8.2, 2.1), (.20, 2, 2.75), 29), calm=.35, front=dict(at=(-.85, -3.1, 0), yaw=0), light=LANTERN),
}
