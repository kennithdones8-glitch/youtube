"""The immortal jellyfish: open sea, its real size, shrinking to a blob, the cells inside, growing back, the lab that noticed."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import studio as st
from studio import TAU


def _skin(name, dark, light, rough=.4, emit=0.0, scale=5):
    m = st.surface(name, dark, light, (rough, min(1, rough + .2)), scale, .3, scale * 5)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = .35
    if emit:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*light, 1), emit
    return m


def medusa(ctx, loc, k=1.0, seed=0, arms=44, rise=.25, still=False):
    """Turritopsis: a thimble of clear jelly, a red stomach showing through it, and a fringe of fine white tentacles."""
    r, F = random.Random(seed), ctx.frames
    root = st.empty("medusa", loc)
    root.scale = (k, k, k)
    clear = dr.glass("bell", (.62, .86, 1), 1.0)
    prof = [(0, 1.02), (.18, 1.00), (.34, .92), (.45, .76), (.50, .52), (.50, .28), (.47, .08), (.45, 0), (.40, .02), (.42, .28), (.41, .52), (.34, .70), (.20, .80), (0, .82)]
    bell = st.empty("bellmove", (0, 0, 0), root)
    b = st.lathe("bell", prof, clear, 48, bell)
    b.modifiers.new("s", "SUBSURF").render_levels = 1
    b.visible_shadow = False
    red = _skin("stomach", (.42, .015, .01), (.95, .12, .05), .35, .55)
    for i in range(4):
        a = TAU * i / 4 + .4
        dr.ball("lobe", .125, red, (.085 * math.cos(a), .085 * math.sin(a), .60), bell, 1.35)
    dr.ball("mouth", .085, red, (0, 0, .40), bell, 1.6)
    glow = st.glow("tentacle", (.86, .93, 1), .62)
    tips = st.empty("fringe", (0, 0, .03), bell)
    cu = bpy.data.curves.new("tentacles", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", .0085, 1
    for i in range(arms):
        a, L, w = TAU * i / arms, r.uniform(.55, 1.05), r.uniform(0, 6)
        s = cu.splines.new("NURBS")
        s.points.add(6)
        for q, p in enumerate(s.points):
            u = q / 6
            d = .46 + .26 * u * L + .05 * math.sin(u * 6 + w)
            p.co = (d * math.cos(a + .10 * math.sin(u * 5 + w)), d * math.sin(a + .10 * math.sin(u * 5 + w)), -.92 * u * L + .10 * u * u, 1)
            p.radius = 1.25 - .8 * u
        s.use_endpoint_u, s.order_u = True, 4
    cu.materials.append(glow)
    t = st.link(bpy.data.objects.new("tentacles", cu), tips)
    t.visible_shadow = False
    spots = st.glow("eyespot", (1, .16, .05), 1.4)
    for i in range(0, arms, 2):
        a = TAU * i / arms
        dr.ball("spot", .014, spots, (.485 * math.cos(a), .485 * math.sin(a), .01), bell, 1, 8)
    ph = r.uniform(0, 6)
    for f in range(0, F + 3, 3):
        tt = f / ctx.fps
        p = .5 + .5 * math.sin(tt * 3.4 + ph)
        bell.scale = (1 - .13 * p, 1 - .13 * p, 1 + .08 * p)
        tips.scale = (1 + .22 * p, 1 + .22 * p, 1 - .10 * p)
        bell.keyframe_insert("scale", frame=f)
        tips.keyframe_insert("scale", frame=f)
        if not still:
            root.location = Vector(loc) + Vector((.10 * math.sin(tt * .7 + ph), 0, rise * tt * .5 + .05 * math.sin(tt * 3.4 + ph - 1)))
            root.rotation_euler = (.12 * math.sin(tt * .8 + ph), .16 * math.sin(tt * .6 + ph), .3 * tt)
            root.keyframe_insert("location", frame=f)
            root.keyframe_insert("rotation_euler", frame=f)
    root["bell"], root["tips"] = bell.name, tips.name
    return root


def polyp(ctx, loc, k, seed, delay=0.0, grow=True, bud=False):
    """A colony stem: thin brown stalk, pale pink head, a crown of blunt tentacles."""
    r, F = random.Random(seed), ctx.frames
    root = st.empty("polyp", loc)
    stalk = _skin("stalk", (.20, .10, .045), (.46, .27, .13), .6)
    head = _skin("polyphead", (.70, .22, .16), (1, .58, .46), .4, .10)
    lean = r.uniform(-.25, .25)
    st.tube("stalk", [(0, 0, -.05), (lean * .3, 0, .4), (lean, .05, .95)], .040, stalk, root)
    c = Vector((lean, .05, 1.12))
    dr.ball("head", .125, head, c, root, 1.75)
    for i in range(16):
        a, z = TAU * i * .618, -.10 + .30 * (i / 15)
        d = Vector((math.cos(a), math.sin(a), .55 + z))
        q = c + Vector((.10 * math.cos(a), .10 * math.sin(a), z))
        st.tube("arm", [q, q + d * .15, q + d * .24 + Vector((0, 0, .05))], .017, head, root, lambda u: 1.1 - .45 * u)
    if bud:
        for s in (-1, 1):
            dr.ball("bud", .095, dr.glass("budskin", (.8, .9, 1), .9), (lean * .8 + s * .13, 0, .74), root, 1.2)
            dr.ball("budred", .040, _skin("stomach", (.42, .015, .01), (.95, .12, .05), .35, .55), (lean * .8 + s * .13, 0, .75), root)
    for f in range(0, F + 3, 3):
        t = f / ctx.fps
        g = max(.001, st.smooth((t - delay) / 1.5)) if grow else 1
        root.scale = (k * (.5 + .5 * g) * min(1, g * 4), k * (.5 + .5 * g) * min(1, g * 4), k * g)
        root.rotation_euler = (.05 * math.sin(t * 1.3 + seed), .08 * math.sin(t * 1.0 + seed * 2), seed * 1.3)
        root.keyframe_insert("scale", frame=f)
        root.keyframe_insert("rotation_euler", frame=f)
    return root


def _rays(n, color, power, seed=3, spread=(-6, 6), y=(3.5, 10), tilt=15):
    m, no, b = st.material("ray")
    sep = no.add("ShaderNodeSeparateXYZ", {0: no.add("ShaderNodeTexCoord").outputs["Generated"]})
    edge = no.math("POWER", no.math("SINE", no.math("MULTIPLY", sep.outputs[0], math.pi)), 2.2)
    em = no.add("ShaderNodeEmission", {"Color": (*color, 1), "Strength": no.math("MULTIPLY", no.math("MULTIPLY", edge, no.math("POWER", sep.outputs[2], 1.5)), power)})
    no.link(no.add("ShaderNodeAddShader", {0: em.outputs[0], 1: no.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    r = random.Random(seed)
    for _ in range(n):
        w = r.uniform(.3, 1.1)
        o = st.mesh_obj("ray", [(-w * .5, 0, 0), (w * .5, 0, 0), (w, 0, 14), (-w, 0, 14)], [(0, 1, 2, 3)], m, False)
        o.location, o.rotation_euler = (r.uniform(*spread), r.uniform(*y), -.4), (0, math.radians(tilt), 0)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


def _water(ctx, deep=(.004, .055, .125), top=(.03, .30, .46), haze=(.012, .13, .22), floor=True, bright=1.0):
    """Sunlit water: a graded far wall, rays, drifting specks, and a rippled sandy floor with rocks."""
    r = random.Random(ctx.seed + 5)
    m, n, b = st.material("waterwall")
    z = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Object"]}).outputs[2]
    t = n.add("ShaderNodeMapRange", {"Value": z, "From Min": -2, "From Max": 13}).outputs[0]
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    n.link(n.ramp(t, [(0, haze), (.35, deep), (1, top)]), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0 * bright
    st.mesh_obj("wall", [(-40, 22, -6), (40, 22, -6), (40, 22, 30), (-40, 22, 30)], [(0, 1, 2, 3)], m, False).visible_shadow = False
    h = lambda x, y: .30 * st.fbm(x, y, 5, 4, 2) + .05 * st.fbm(x, y, 1.1, 4, 5) + max(0, y - 5) * .10
    if floor:
        sand = st.surface("seabed", (.20, .125, .060), (.46, .31, .155), (.8, .95), 1.5, .4, 16)
        nn, bb = st.Nodes(sand.node_tree), sand.node_tree.nodes["Principled BSDF"]
        co = nn.add("ShaderNodeTexCoord").outputs["Object"]
        wave = nn.add("ShaderNodeTexWave", {"Vector": co, "Scale": 1.4, "Distortion": 5, "Detail": 3, "Detail Scale": 1.2}, bands_direction="Y").outputs[1]
        nn.link(nn.add("ShaderNodeBump", {"Height": wave, "Strength": .5, "Distance": .05, "Normal": bb.inputs["Normal"].links[0].from_socket}).outputs[0], bb.inputs["Normal"])
        vor = nn.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 1.8}, voronoi_dimensions="4D")
        for f, v in ((0, 0), (ctx.frames, .75 * ctx.frames / ctx.fps)):
            vor.inputs["W"].default_value = v
            vor.inputs["W"].keyframe_insert("default_value", frame=f)
        bb.inputs["Emission Color"].default_value = (1, .90, .62, 1)
        nn.link(nn.math("MULTIPLY", nn.math("POWER", vor.outputs["Distance"], 3.2), .30 * bright), bb.inputs["Emission Strength"])
        st.terrain("floor", 44, 220, h, sand, (0, 10))
        crust = st.surface("reefrock", (.050, .060, .055), (.22, .21, .17), (.8, .95), 2, .9, 9)
        for i in range(15):
            x, y = r.uniform(-8, 8), r.uniform(2.5, 14)
            s = r.uniform(.3, 1.3) * (1 + y / 16)
            if abs(x) < 2.2 and y < 6:
                continue
            st.rock("rock", (s, s * .9, s * .75), crust, i, 4).location = (x, y, h(x, y))
        weed = [st.surface("kelp%d" % i, *c, (.4, .7), 4, .2) for i, c in enumerate((((.02, .09, .02), (.13, .30, .06)), ((.08, .05, .01), (.30, .22, .05))))]
        for i in range(16):
            x, y = r.choice((-1, 1)) * r.uniform(2.2, 5.5), r.uniform(1.0, 8)
            H, a, v = r.uniform(1.0, 2.8), r.uniform(0, 6), []
            for q in range(15):
                u = q / 14
                w = .075 * math.sin(math.pi * min(1, u * .9 + .12)) + .008
                cx, cy = .16 * math.sin(u * 5 + a), .10 * math.cos(u * 4 + a)
                v += [(cx - w, cy, H * u), (cx + w, cy + .04 * math.sin(q * 1.7), H * u)]
            o = st.mesh_obj("kelp", v, [(2 * q, 2 * q + 1, 2 * q + 3, 2 * q + 2) for q in range(14)], weed[i % 2])
            o.location = (x, y, h(x, y) - .05)
            dr.swing(o, ctx, .07, 1.1, a, 1, 6)
    _rays(9, (.42, .82, .95), .20 * bright)
    st.motes(320, ((-5, 5), (-3, 8), (0, 7)), .010, st.glow("speck", (.6, .88, 1), .9), ctx.frames, (.25, .1, .25))
    st.world_color((.020, .095, .150), 1.0 * bright)
    st.light("SUN", (3, -2, 11), (0, 2, 0), 3.2 * bright, (1, .95, .82), .10)
    st.light("AREA", (-4, -5, 6), (0, 1, 1.5), 240 * bright, (.55, .85, 1), 4).visible_glossy = False
    return h


def jelly_ocean(ctx):
    """show=one: a single glowing jellyfish rises past Milo. show=many: the water is full of them."""
    many = ctx.p.get("show") == "many"
    h = _water(ctx)
    medusa(ctx, (.95, .4, 2.35), 1.45, 1)
    r = random.Random(8)
    spots = [(-2.0, 4.6, 5.2, .55), (3.0, 6.0, 4.2, .5)]
    if many:
        spots += [(r.uniform(-4.2, 4.2), r.uniform(2.5, 11), r.uniform(1.8, 8), r.uniform(.35, .95)) for _ in range(20)]
    for i, (x, y, z, k) in enumerate(spots):
        medusa(ctx, (x, y, z), k, 10 + i, 22, .3)
    st.light("POINT", (.95, .1, 2.9), (0, 0, 0), 26, (1, .45, .32), .5)
    st.camera((-.5, -8.2, 1.9), (.05, 0, 2.3), ctx.move, ctx.amount, ctx.frames, 33, (.9, .4, 2.8), 4)
    st.grade((.010, .12, .21), 9, 26, .72, .55, 1.0, .15, .2)


def jelly_size(ctx):
    """The whole animal beside the nail of a little finger."""
    _water(ctx, bright=.95)
    skin = _skin("fingerskin", (.42, .20, .13), (.68, .38, .26), .5, 0, 3)
    root = st.empty("finger", (3.1, .9, 2.0))
    root.rotation_euler = (0, math.radians(-6), math.radians(4))
    prof = [(-2.42, 0), (-2.40, .16), (-2.30, .32), (-2.10, .46), (-1.80, .56), (-1.40, .60), (-.95, .585), (-.55, .60), (-.05, .635), (.6, .65), (1.6, .68), (3.4, .74)]
    ring, v, f = 40, [], []
    for j, (x, w) in enumerate(prof):
        for q in range(ring):
            a = TAU * q / ring
            flat = 1 - .10 * max(0, math.sin(a)) * st.smooth((-1.0 - x) / .8)
            v.append((x, w * 1.03 * math.cos(a), w * .90 * math.sin(a) * flat))
        if j:
            f += [((j - 1) * ring + q, (j - 1) * ring + (q + 1) % ring, j * ring + (q + 1) % ring, j * ring + q) for q in range(ring)]
    fo = st.mesh_obj("fingertip", v, f, skin, True, root)
    fo.modifiers.new("s", "SUBSURF").render_levels = 2
    # the nail lies over the top, turned a little to the camera
    nail = _skin("nail", (.80, .50, .42), (.95, .72, .64), .18, 0, 2)
    nail.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = .8
    v, f, nx, ny = [], [], 16, 14
    for i in range(nx + 1):
        u = i / nx
        half = 1.00 * max(.02, 1 - (1 - min(1, u / .34)) ** 2.4) ** .5 * (1 - .28 * max(0, (u - .72) / .28) ** 2.5)
        for q in range(ny + 1):
            a = math.pi / 2 + (q / ny - .5) * 2 * half * .95
            x = -2.34 + 1.10 * u
            w = .50 + .095 * st.smooth(.25 + u / .6)
            v.append((x, w * 1.05 * math.cos(a), w * .90 * math.sin(a) + .028))
    for i in range(nx):
        f += [(i * (ny + 1) + q, i * (ny + 1) + q + 1, (i + 1) * (ny + 1) + q + 1, (i + 1) * (ny + 1) + q) for q in range(ny)]
    no = st.mesh_obj("nail", v, f, nail, True, root)
    s = no.modifiers.new("t", "SOLIDIFY")
    s.thickness = .035
    root.rotation_euler.x = math.radians(38)
    for q in range(0, ctx.frames + 6, 6):
        root.location.z = 2.0 + .03 * math.sin(q / ctx.fps * 1.4)
        root.keyframe_insert("location", frame=q)
    medusa(ctx, (.42, .45, 2.95), .62, 2, 40, .03)
    st.light("AREA", (1.2, -4.2, 5.0), (1.3, .8, 2.2), 230, (1, .88, .74), 1.6).visible_glossy = False
    st.camera((-.5, -8.2, 1.9), (.1, 0, 2.2), ctx.move, ctx.amount, ctx.frames, 33, (.9, .4, 2.6), 4)
    st.grade((.010, .12, .21), 9, 26, .72, .5, 1.05, .1, .3)


def jelly_change(ctx):
    """step=shrink: it folds in on itself. blob: it settles as a cyst. polyp: stems grow from it. release: new jellyfish swim off."""
    step, F, fps = ctx.p.get("step", "shrink"), ctx.frames, ctx.fps
    h = _water(ctx, bright=.92)
    crust = st.surface("perch", (.060, .055, .045), (.26, .21, .15), (.8, .95), 3, .9, 12)
    P = Vector((.95, .3, 0))
    rock = st.rock("perch", (1.25, .95, .62), crust, 4, 5, .22)
    rock.location = (P.x, P.y, .25)
    top = Vector((P.x, P.y - .1, .84))
    cyst = _skin("cyst", (.45, .12, .07), (.95, .46, .30), .35, .16)
    if step == "shrink":
        o = medusa(ctx, (P.x, .2, 2.6), 1.5, 1, still=True)
        bell, tips = bpy.data.objects[o["bell"]], bpy.data.objects[o["tips"]]
        for a in (bell, tips):
            a.animation_data_clear()
        for f in range(0, F + 3, 3):
            u, t = st.smooth((f / F - .12) / .78), f / fps
            w = .5 + .5 * math.sin(t * 3.4)
            bell.scale = (1 - .42 * u - .10 * w * (1 - u), 1 - .42 * u - .10 * w * (1 - u), (1 - .58 * u) + .06 * w * (1 - u))
            q = max(.02, 1 - 1.02 * u)
            tips.scale = (.45 + .55 * q + .15 * w * (1 - u), .45 + .55 * q + .15 * w * (1 - u), q)
            o.location = (P.x + .05 * math.sin(t), .2, 2.7 - .75 * u)
            o.rotation_euler = (.25 * u, .55 * u + .06 * math.sin(t * 1.2), .2 * t)
            for a, c in ((bell, "scale"), (tips, "scale"), (o, "location"), (o, "rotation_euler")):
                a.keyframe_insert(c, frame=f)
    else:
        b = dr.ball("cyst", .30, cyst, top, None, .82, 40)
        skin = dr.ball("cystskin", .36, dr.glass("cystglass", (1, .75, .62), .8), top, None, .82, 40)
        skin.visible_shadow = False
        for f in range(0, F + 3, 3):
            t = f / fps
            if step == "blob":
                u = min(1, t / 1.7)
                z = top.z + .10 + 2.2 * (1 - u) ** 1.6
                s = 1 + .10 * math.exp(-max(0, t - 1.7) * 3) * math.sin(max(0, t - 1.7) * 11) + .025 * math.sin(t * 2.2)
                for a in (b, skin):
                    a.location = (top.x + .25 * math.sin(t * 2) * (1 - u), top.y, z)
                    a.scale = (1.25 * s, 1.25 * s, 1.25 * .82 / s)
            else:
                s = 1 + .03 * math.sin(t * 2.4)
                for a in (b, skin):
                    a.scale = (s * 1.05, s * 1.05, .60 * s)
            for a in (b, skin):
                a.keyframe_insert("location", frame=f)
                a.keyframe_insert("scale", frame=f)
        if step == "blob":
            dust = st.glow("puff", (.8, .7, .5), .25)
        if step in ("polyp", "release"):
            for i, (dx, dy, k) in enumerate(((0, 0, 1.55), (-.42, .10, 1.15), (.44, .05, 1.25), (-.20, -.22, .85), (.24, .22, 1.0), (.66, -.16, .75), (-.66, .16, .78))):
                polyp(ctx, (top.x + dx, top.y + dy, top.z - .06 - .10 * abs(dx)), k, i + 1, .15 + .22 * i, step == "polyp", step == "release" and i < 3)
        if step == "release":
            for i, (dx, z, k, late) in enumerate(((.15, 2.5, .50, 0), (-.45, 3.3, .42, .2), (.75, 3.7, .46, .3), (-1.0, 4.5, .40, .1), (.35, 4.8, .38, .4))):
                medusa(ctx, (top.x + dx, top.y + .1 * i, z), k, 30 + i, 18, .55)
    st.light("AREA", (1.6, -3.6, 4.2), (P.x, 0, 1.6), 150, (1, .86, .70), 1.2).visible_glossy = False
    st.camera((-.5, -7.9, 2.1), (.1, 0, 1.75), ctx.move, ctx.amount, F, 34, (P.x, .2, 1.8), 4)
    st.grade((.010, .12, .21), 9, 26, .72, .5, 1.05, .15, .25)


def jelly_cells(ctx):
    """Inside the blob: red, grown-up cells round off and turn into bright young ones, one after another."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(5)
    st.world_color((.030, .012, .028), 1)
    m, n, b = st.material("flesh")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .35, "Detail": 7, "Distortion": 1.2}).outputs[0]
    b.inputs["Base Color"].default_value = (.02, .005, .01, 1)
    n.link(n.ramp(a, [(.30, (.030, .006, .020)), (.52, (.20, .030, .040)), (.75, (.50, .14, .08))]), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = .55
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=16, location=(0, 4, 2))
    w = bpy.context.object
    w.data.shade_smooth()
    w.data.materials.append(m)
    w.visible_shadow = False
    old, new = (.80, .075, .040), (.10, .72, .78)
    spots = [(.15, .2, 2.7, .62), (1.45, .5, 2.1, .56), (1.30, .1, 3.5, .60), (.25, .9, 1.35, .52), (-.65, 1.0, 3.7, .56), (2.2, 1.4, 3.0, .58), (.65, .9, 4.5, .56), (1.75, 1.3, .9, .52), (-1.2, 1.8, 2.4, .55), (1.9, 1.6, 4.8, .58), (-.7, 1.9, 4.9, .56), (-1.9, 2.4, 3.6, .56)]
    spots += [(r.uniform(-5, 5), r.uniform(3.4, 9), r.uniform(-1.5, 8.5), r.uniform(.5, .8)) for _ in range(34)]
    for i, (x, y, z, R) in enumerate(spots):
        mm, nn, bb = st.material("cellbody")
        nn.link(nn.add("ShaderNodeBump", {"Height": nn.add("ShaderNodeTexNoise", {"Vector": nn.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 7, "Detail": 6}).outputs[0], "Strength": .35, "Distance": .06}).outputs[0], bb.inputs["Normal"])
        bb.inputs["Roughness"].default_value, bb.inputs["Coat Weight"].default_value, bb.inputs["Subsurface Weight"].default_value = .34, .7, .4
        o = dr.ball("cell", R, mm, (x, y, z), None, 1, 40)
        nuc = dr.ball("nucleus", R * .34, st.glow("nucleus", (1, .82, .45), .9), (-.10 * R, -R * .80, .14 * R), o, 1, 20)
        when = .9 + .22 * i if i < 12 else r.uniform(.8, max(1.2, F / fps - .6))
        ph = r.uniform(0, 6)
        for f in range(0, F + 4, 4):
            t = f / fps
            u = st.smooth((t - when) / .8)
            c = tuple(p + (q - p) * u for p, q in zip(old, new))
            bb.inputs["Base Color"].default_value = (*c, 1)
            bb.inputs["Emission Color"].default_value = (*c, 1)
            bb.inputs["Emission Strength"].default_value = .10 + .55 * math.exp(-((t - when - .4) / .35) ** 2) + .10 * u
            pop = 1 + .16 * math.exp(-((t - when - .4) / .28) ** 2)
            o.scale = ((1.22 - .22 * u) * pop, pop, (.74 + .26 * u) * pop)  # stretched adult cells round off
            o.location = (x + .07 * math.sin(t * .9 + ph), y, z + .07 * math.sin(t * 1.1 + ph * 2))
            o.rotation_euler = (0, .35 * math.sin(ph) * (1 - u), 0)
            for s in ("Base Color", "Emission Color", "Emission Strength"):
                bb.inputs[s].keyframe_insert("default_value", frame=f)
            for s in ("scale", "location", "rotation_euler"):
                o.keyframe_insert(s, frame=f)
    ground = st.surface("membrane", (.16, .022, .030), (.42, .09, .07), (.25, .45), 1.4, .6, 5)
    st.terrain("membrane", 30, 160, lambda x, y: .22 * st.fbm(x, y, 2.4, 4, 3) + max(0, y - 4) * .16, ground, (0, 7))
    st.motes(300, ((-4, 4), (-3, 6), (0, 6)), .013, st.glow("speck", (1, .70, .45), 1.6), F, (.2, 0, .5))
    st.light("AREA", (-3.4, -4, 6), (.6, 0, 2.6), 420, (1, .80, .62), 2).visible_glossy = False
    st.light("AREA", (4.2, 1.5, 5.2), (.6, .4, 2.4), 300, (.45, .85, 1), 1.6).visible_glossy = False
    st.camera((-.4, -8.2, 2.2), (.1, 0, 2.35), ctx.move, ctx.amount, F, 33, (.6, .2, 2.6), 4)
    st.grade((.10, .018, .03), 9, 24, .6, .6, 1.0, .25, .8)


def sea_lab(ctx):
    """Two students' bench, 1980s: glass dishes of polyps under a lamp, a microscope, and a notebook left open."""
    F = ctx.frames
    st.world_color((.020, .026, .034), 1)
    tile = dr.blocks("labwall", (.30, .36, .34), (.46, .52, .48), (.12, .13, .12), size=.16, bump=.2, rough=(.18, .35))
    st.box("wall", (16, .3, 10), (0, 3.4, 5), tile, 0)
    lino = st.surface("lino", (.060, .070, .062), (.14, .15, .13), (.25, .45), 3, .15)
    st.box("floor", (16, 16, .1), (0, -1, -.05), lino, 0)
    wood, dark = st.surface("benchtop", (.13, .060, .026), (.30, .16, .075), (.28, .5), 2.4, .35, 18), st.surface("benchside", (.050, .060, .052), (.10, .115, .10), (.4, .6), 3, .2)
    st.box("bench", (7, 1.7, .12), (1.1, 1.5, 1.42), wood, .02)
    for x in (-1.6, .1, 1.8, 3.5):
        st.box("door", (1.60, .08, 1.25), (x, .78, .70), dark, .03)
        st.box("knob", (.22, .05, .04), (x, .71, 1.12), st.surface("steel", (.2, .2, .2), (.5, .5, .5), (.2, .3), 5, .1, metallic=1), .01)
    pane, sea = dr.glass("tank", (.62, .90, 1), .75), dr.glass("seawater", (.20, .62, .72), .30)
    # the tank
    X, Z = .95, 1.48
    glowback = st.glow("tankback", (.05, .36, .46), .85)
    st.box("tankback", (1.95, .03, 1.45), (X, 2.02, Z + .74), glowback, 0)
    st.box("tank", (2.0, 1.0, 1.5), (X, 1.5, Z + .75), pane, .01).visible_shadow = False
    sand = st.surface("tanksand", (.26, .18, .09), (.52, .38, .20), (.8, .95), 6, .5, 30)
    st.box("tanksand", (1.94, .95, .14), (X, 1.5, Z + .09), sand, .03)
    for x in (-1.0, 1.0):
        for y in (1.0, 2.0):
            st.box("edge", (.045, .045, 1.52), (X + x, y, Z + .76), dark, .01)
    for z in (0, 1.52):
        for y in (1.0, 2.0):
            st.box("edge", (2.05, .05, .05), (X, y, Z + z), dark, .01)
    for i in range(6):
        polyp(ctx, (X - .75 + .30 * i, 1.35 + .1 * (i % 2), Z + .15), .42 + .08 * (i % 3), i + 1, 0, False)
    for i, (dx, dz, k) in enumerate(((-.45, .62, .30), (.30, .80, .34), (.68, .50, .24), (-.08, .95, .22))):
        medusa(ctx, (X + dx, 1.30, Z + dz), k, 40 + i, 18, .05)
    # dishes, microscope, lamp, notebook
    steel, black = bpy.data.materials["steel"], st.surface("scope", (.012, .013, .015), (.035, .037, .040), (.25, .4), 5, .1)
    for i, (x, y) in enumerate(((-.62, 1.0), (-.98, 1.35), (2.35, 1.0))):
        st.lathe("dish", [(0, 0), (.21, 0), (.215, .10), (.20, .10), (.195, .015), (0, .015)], pane, 40).location = (x, y, Z)
        st.lathe("dishwater", [(0, .05), (.195, .05)], sea, 40).location = (x, y, Z)
        dr.ball("dot", .030, _skin("cyst", (.45, .12, .07), (.95, .46, .30), .35, .3), (x + .03, y, Z + .05))
    e = st.empty("scope", (2.95, 1.35, Z))
    e.rotation_euler = (0, 0, .5)
    st.box("base", (.42, .55, .07), (0, 0, .035), black, .03, parent=e)
    st.tube("arm", [(0, .20, .05), (0, .28, .45), (0, .12, .85), (0, -.02, .90)], .06, black, e)
    st.box("stage", (.36, .34, .04), (0, -.05, .36), black, .01, parent=e)
    for a, b, rr, mt in (((0, -.05, .45), (0, -.05, .70), .035, steel), ((0, -.04, .70), (0, .02, 1.02), .065, black), ((0, .02, 1.02), (0, -.12, 1.24), .055, steel)):
        st.tube("optic", [a, tuple((p + q) / 2 for p, q in zip(a, b)), b], rr, mt, e)
    paper = st.surface("paper", (.62, .58, .48), (.82, .78, .66), (.8, .95), 2, .1)
    ink = st.surface("ink", (.02, .03, .08), (.04, .05, .14), (.6, .8), 5, 0)
    for s in (-1, 1):
        st.box("page", (.36, .50, .02), (-1.75 + s * .185, .98, Z + .012), paper, .004, (0, -s * .06, 0))
        for q in range(9):
            st.box("line", (.27 - .05 * ((q * 7) % 3), .010, .002), (-1.75 + s * .185, .80 + q * .045, Z + .028), ink, 0, (0, -s * .06, 0))
    st.tube("lampstem", [(-.15, 2.0, Z), (-.35, 2.05, Z + 1.3), (-.45, 1.8, Z + 2.0), (-.20, 1.45, Z + 2.12)], .028, steel)
    st.lathe("shade", [(.06, .22), (.10, .20), (.30, -.05), (.31, -.06), (.28, -.05), (.08, .18)], st.surface("shade", (.35, .05, .02), (.60, .12, .05), (.3, .5), 4, .1), 40).location = (-.15, 1.40, Z + 2.02)
    dr.ball("bulb", .085, st.glow("bulb", (1, .80, .50), 9), (-.15, 1.40, Z + 1.99))
    st.light("SPOT", (-.15, 1.38, Z + 1.95), (-.4, 1.0, Z), 210, (1, .74, .44), .08, 2.0, .7)
    # shelf of jars and a poster of the life cycle
    st.box("shelf", (4.4, .5, .07), (-1.6, 3.0, 4.15), wood, .02)
    for i in range(9):
        k = .20 + .05 * (i % 3)
        x = -3.5 + i * .46
        st.lathe("jar", [(0, 0), (k * .8, 0), (k * .82, .04), (k * .82, k * 2.1), (k * .55, k * 2.4), (k * .55, k * 2.6)], pane, 28).location = (x, 3.0, 4.19)
        st.lathe("fill", [(0, .03), (k * .76, .03), (k * .76, k * 1.5), (0, k * 1.5)], st.surface("fill%d" % (i % 3), *(((.10, .20, .10), (.20, .34, .18)), ((.30, .14, .05), (.55, .30, .10)), ((.06, .18, .24), (.12, .34, .42)))[i % 3], (.1, .3), 4, .1), 24).location = (x, 3.0, 4.19)
    st.box("poster", (1.25, .03, 1.65), (2.55, 3.22, 4.75), paper, .004)
    ring = _skin("posterred", (.5, .06, .03), (.8, .16, .08), .7)
    for i in range(4):
        a = TAU * i / 4 + .78
        c = (2.55 + .36 * math.cos(a), 3.19, 4.75 + .50 * math.sin(a))
        dr.ball("stage", .085, ring if i % 2 else ink, c, None, 1.2 - .2 * i, 20)
        st.tube("arrow", [(2.55 + .42 * math.cos(a + q), 3.19, 4.75 + .55 * math.sin(a + q)) for q in (.45, .78, 1.1)], .012, ink)
    st.light("AREA", (-3.5, -4.5, 6), (0, 1, 2), 620, (1, .82, .60), 2.5).visible_glossy = False
    st.light("AREA", (4.5, -1, 5.5), (1, 1.5, 2.2), 170, (.55, .85, 1), 2).visible_glossy = False
    st.light("AREA", (X, .6, Z + 1.9), (X, 1.4, Z), 45, (.55, .92, 1), 1.0).visible_glossy = False
    st.camera((-.4, -7.2, 2.2), (0, 1, 2.0), ctx.move, ctx.amount, F, 33, (.6, 1.2, 2.2), 4)
    st.grade(bloom=.45, threshold=1.05, exposure=.30)


ALL = (jelly_ocean, jelly_size, jelly_change, jelly_cells, sea_lab)
SETS = {
    "jelly_ocean": dict(hero=(.85, 0, 2.6), at=(-1.15, -2.6, None), scale=.80, yaw=26, look=(1.4, 1.5, 3.6), outfit="none", act="point", cam=((-.5, -8.2, 1.9), (.05, 0, 2.3), 33), calm=.35, front=dict(at=(-.75, -3.2, None), yaw=0), light=((.95, .95, .85), (.55, .85, 1), .9)),
    "jelly_size": dict(hero=(.85, 0, 2.3), at=(-1.15, -2.6, None), scale=.80, yaw=28, look=(1.6, 2.0, 2.8), outfit="none", act="lean_in", cam=((-.5, -8.2, 1.9), (.1, 0, 2.2), 33), calm=.35, front=dict(at=(-.75, -3.2, None), yaw=0), light=((.95, .95, .85), (.55, .85, 1), .9)),
    "jelly_change": dict(at=(-1.15, -2.5, None), scale=.80, yaw=30, look=(1.7, 1.5, 1.6), outfit="none", act="lean_in", cam=((-.5, -7.9, 2.1), (.1, 0, 1.75), 34), calm=.35, front=dict(at=(-.75, -3.1, None), yaw=0), light=((.95, .95, .85), (.55, .85, 1), .9)),
    "jelly_cells": dict(at=(-1.15, -2.5, .08), scale=.76, yaw=26, look=(1.6, 2, 3), outfit="none", act="amazed", cam=((-.4, -8.2, 2.2), (.1, 0, 2.35), 33), calm=.35, front=dict(at=(-.75, -3.1, .08), yaw=0), light=((1, .80, .62), (.5, .85, 1), 1)),
    "sea_lab": dict(hero=(.8, 1, 2.2), at=(-1.15, -1.7, 0), scale=.86, yaw=34, look=(1.6, 2.0, 2.3), outfit="none", act="lean_in", cam=((-.4, -7.2, 2.2), (.05, 1, 2.0), 33), calm=.35, front=dict(at=(-.75, -2.2, 0), yaw=0), light=((1, .80, .60), (.35, .72, .90), .9)),
}
