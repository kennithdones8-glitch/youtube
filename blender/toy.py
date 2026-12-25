"""Toy worlds: bright, clean sets built from a few big glossy props, made to sit behind the owner's flat black cat.

Rules taken from the owner's own artwork: Milo is pure flat black; what stands behind him is always lighter than he is; props are simple,
rounded and strongly coloured; surfaces are clean plastic or paint, never grimy; one sun throws one crisp shadow to the left.
"""
import math
import random

import bpy
from mathutils import Vector

import studio as st
from studio import TAU

RED, ORANGE, YELLOW, GREEN, BLUE, PINK, WHITE = (.80, .035, .02), (.95, .22, .025), (1, .56, .02), (.12, .50, .05), (.03, .22, .80), (.95, .16, .32), (.93, .93, .90)
GOLD, WOOD, DARKWOOD, SAND, CLAY = (1, .60, .03), (.62, .27, .08), (.36, .13, .04), (1, .80, .46), (.86, .25, .07)


TONES = {"pink": ((.42, .06, .12), (.86, .30, .34)), "purple": ((.16, .05, .30), (.46, .24, .66)), "orange": ((.50, .13, .02), (.95, .46, .14))}
REAL = [True]  # True: the same clean sets in real materials and film light. False: shiny plastic toys.


def mute(c, k=.30, dark=.72):
    g = .3 * c[0] + .59 * c[1] + .11 * c[2]
    return tuple((x + (g - x) * k) * dark for x in c)


def grain(name, c, along=0):
    """Real timber: long streaky grain, darker pores, satin finish."""
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    sc = [9, 9, 9]
    sc[along] = .7
    v = n.add("ShaderNodeMapping", {"Vector": co, "Scale": sc}).outputs[0]
    a = n.add("ShaderNodeTexNoise", {"Vector": v, "Scale": 1.6, "Detail": 9, "Roughness": .66, "Distortion": .7}).outputs[0]
    f = n.add("ShaderNodeTexNoise", {"Vector": v, "Scale": 7, "Detail": 5}).outputs[0]
    c = mute(c, .18, .62)
    n.link(n.ramp(a, [(.30, tuple(x * .38 for x in c)), (.50, c), (.72, tuple(min(1, x * 1.45) for x in c))]), b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": a, "To Min": .55, "To Max": .34}).outputs[0], b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": f, "Strength": .22, "Distance": .02}).outputs[0], b.inputs["Normal"])
    return m


def aged(name, c, rough=(.38, .62), scale=2.2, var=.30, bump=.12, coat=0.0):
    """Painted or fired surface with gentle, believable colour variation."""
    c = mute(c)
    m = st.surface(name, tuple(x * (1 - var) for x in c), tuple(min(1, x * (1 + var * .6)) for x in c), rough, scale, bump, scale * 9, 0, 6, .012)
    m.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = coat
    return m


def brass(name, c, patina=.0):
    """Polished old metal: smooth colour, soft wear, a little green in the hollows."""
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    big = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.5, "Detail": 9, "Roughness": .68}).outputs[0]
    e = .30 + patina * .45
    n.link(n.ramp(big, [(max(0, e - .12), (.10, .26, .20)), (e, tuple(x * .55 for x in c)), (min(1, e + .22), c)]), b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": big, "From Min": .3, "From Max": .7, "To Min": .55, "To Max": .27}).outputs[0], b.inputs["Roughness"])
    n.link(n.add("ShaderNodeMapRange", {"Value": big, "From Min": e - .1, "From Max": e + .05, "To Min": .2, "To Max": .85}).outputs[0], b.inputs["Metallic"])
    n.link(n.add("ShaderNodeBump", {"Height": big, "Strength": .12, "Distance": .03}).outputs[0], b.inputs["Normal"])
    return m


def swimmer(k, back, side, belly, y=0):
    """A real-shaped fish: tapered body, dark back, pale belly, soft fins, nose toward +x."""
    m, n, b = st.material("fishskin")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    z = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    t = n.add("ShaderNodeMapRange", {"Value": z, "From Min": -.22, "From Max": .24}).outputs[0]
    n.link(n.ramp(t, [(.12, belly), (.45, side), (.85, back)]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = .32, .25
    prof = ((-.62, .012, .045), (-.50, .03, .06), (-.30, .075, .13), (-.05, .115, .205), (.18, .12, .215), (.36, .10, .165), (.50, .06, .095), (.57, .02, .035))
    ring, v, f = 16, [], []
    for j, (x, w, h) in enumerate(prof):
        v += [(x, w * math.cos(TAU * q / ring), h * math.sin(TAU * q / ring)) for q in range(ring)]
        if j:
            f += [((j - 1) * ring + q, (j - 1) * ring + (q + 1) % ring, j * ring + (q + 1) % ring, j * ring + q) for q in range(ring)]
    f.append(tuple((len(prof) - 1) * ring + q for q in range(ring)))
    root = st.empty("fish")
    root.scale = (k, k, k)
    st.mesh_obj("fishbody", v, f, m, True, root).modifiers.new("s", "SUBSURF").render_levels = 2
    for pts in ([(-.58, 0, .02), (-.72, 0, .16), (-.88, 0, .24), (-.78, 0, 0), (-.88, 0, -.24), (-.72, 0, -.16), (-.58, 0, -.02)],
                [(.20, 0, .20), (.06, 0, .33), (-.16, 0, .29), (-.34, 0, .20), (-.32, 0, .11), (0, 0, .18)], [(-.05, 0, -.18), (-.20, 0, -.31), (-.34, 0, -.20), (-.28, 0, -.12)]):
        o = st.mesh_obj("fin", pts, [tuple(range(len(pts)))], m, False, root)
        o.modifiers.new("t", "SOLIDIFY").thickness = .012
    for q in (-1, 1):
        puff("fisheye", (.40, q * .083, .045), .032, plastic("eye", (.02, .02, .02))).parent = root
    return root


def shafts(color=(.42, .85, .90), power=.22):
    m, n, b = st.material("ray")
    sep = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Generated"]})
    edge = n.math("POWER", n.math("SINE", n.math("MULTIPLY", sep.outputs[0], math.pi)), 2.2)
    em = n.add("ShaderNodeEmission", {"Color": (*color, 1), "Strength": n.math("MULTIPLY", n.math("MULTIPLY", edge, n.math("POWER", sep.outputs[2], 1.3)), power)})
    n.link(n.add("ShaderNodeAddShader", {0: em.outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    for x, y, w in ((-3.2, 5.6, .7), (-1.7, 6.2, 1.1), (-.3, 5.2, .45), (.9, 6.0, .9), (2.6, 5.0, .6)):
        o = st.mesh_obj("ray", [(-w * .6, 0, 0), (w * .6, 0, 0), (w, 0, 12), (-w, 0, 12)], [(0, 1, 2, 3)], m, False)
        o.location, o.rotation_euler = (x, y, -.4), (0, math.radians(15), 0)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


def plastic(name, c, rough=.24, coat=.6, metal=0.0):
    if REAL[0]:
        if name in ("wood", "plank", "skirt") or name.startswith("plank"):
            return grain(name, c, 1 if name[-1].isdigit() else 0)
        if name in ("gold", "cogred", "cogblue", "coggreen"):
            return brass(name, *{"gold": ((1, .60, .16), 0), "cogred": ((.90, .34, .15), .08), "cogblue": ((.62, .60, .52), .30), "coggreen": ((.95, .52, .20), .42)}[name])
        return aged(name, c, coat=.25 if name in ("blue", "red", "green", "yellow") else 0)
    m, _, b = st.material(name)
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = coat, .06
    return m


def matte(name, c):
    if REAL[0]:
        return aged(name, c, (.85, .98), 5, .22, .5)
    return plastic(name, c, .9, 0)


def backdrop(low, high, floor, bend=6.5, y=7.0, water=False):
    """One seamless sweep: floor rolling up into a wall whose colour fades upward."""
    n, w = 40, 40
    if REAL[0]:
        low, high, floor = mute(low, .25, .62), mute(high, .25, .62), (.62, .40, .19) if water else mute(floor, .22, .80)
    prof = [(-14, 0), (y - bend, 0)] + [(y - bend + bend * math.sin(a), bend - bend * math.cos(a)) for a in (math.pi / 2 * i / n for i in range(1, n + 1))] + [(y, 30)]
    v = [(x, a, b) for a, b in prof for x in (-w, w)]
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)]
    m, nn, b = st.material("backdrop")
    z = nn.add("ShaderNodeSeparateXYZ", {0: nn.add("ShaderNodeTexCoord").outputs["Object"]}).outputs[2]
    t = nn.add("ShaderNodeMapRange", {"Value": z, "From Min": 0, "From Max": 10}).outputs[0]
    col = nn.ramp(t, [(.0, floor), (.10, low), (.75, high)])
    if REAL[0] and water:  # rippled sand with dancing light below, clear smooth water above
        co = nn.add("ShaderNodeTexCoord").outputs["Object"]
        up = nn.add("ShaderNodeMapRange", {"Value": z, "From Min": .02, "From Max": .5, "To Min": 1, "To Max": 0}).outputs[0]
        warp = nn.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .9, "Detail": 2}).outputs[1]
        vor = nn.add("ShaderNodeTexVoronoi", {"Vector": nn.add("ShaderNodeMix", {0: .3, 4: co, 5: warp}, data_type="VECTOR").outputs[1], "Scale": 1.7}, voronoi_dimensions="4D", feature="F1")
        st_w = vor.inputs["W"]
        for fr, val in ((0, 0), (300, 7)):
            st_w.default_value = val
            st_w.keyframe_insert("default_value", frame=fr)
        b.inputs["Emission Color"].default_value = (1, .92, .66, 1)
        nn.link(nn.math("MULTIPLY", up, nn.math("MULTIPLY", nn.math("POWER", vor.outputs["Distance"], 3.4), .42)), b.inputs["Emission Strength"])
        wave = nn.add("ShaderNodeTexWave", {"Vector": co, "Scale": 1.1, "Distortion": 5, "Detail": 3, "Detail Scale": 1.2}, bands_direction="Y").outputs[1]
        fine = nn.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 26, "Detail": 6}).outputs[0]
        nn.link(nn.add("ShaderNodeBump", {"Height": nn.math("ADD", wave, nn.math("MULTIPLY", fine, .5)), "Strength": nn.math("MULTIPLY", up, .45), "Distance": .06}).outputs[0], b.inputs["Normal"])
    elif REAL[0]:  # brushed plaster instead of a flat fill
        co = nn.add("ShaderNodeTexCoord").outputs["Object"]
        big = nn.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .8, "Detail": 9, "Roughness": .62}).outputs[0]
        fine = nn.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 9, "Detail": 8}).outputs[0]
        tone = nn.ramp(big, [(.30, (.66, .66, .66)), (.70, (1.18, 1.18, 1.18))])
        col = nn.add("ShaderNodeMix", {0: 1.0, 6: col, 7: tone}, data_type="RGBA", blend_type="MULTIPLY").outputs[2]
        nn.link(nn.add("ShaderNodeBump", {"Height": fine, "Strength": .35, "Distance": .05}).outputs[0], b.inputs["Normal"])
    nn.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .95, .1
    return st.mesh_obj("sweep", v, f, m)


def sun(world=(1, 1, 1), fill=.75, power=3.6):
    """Bright all round, plus one hard sun from the front right: the shadow falls back and to the left, as in the drawing."""
    if REAL[0]:  # late afternoon: a warmer, lower key, deeper shadows
        st.world_color(world, fill * .42)
        st.light("SUN", (5.5, -4.2, 4.6), (0, 0, 0), power * 1.35, (1, .80, .56) if world[0] > .95 else (.86, .97, 1), .03)
        # soft panels for the metal to mirror, and a glow from the back edge so shapes lift off the wall
        for loc, aim, e, size, c in (((2.6, -7.0, 6.4), (1, 2, 3), 60, 1.5, (1, .86, .66)), ((-3.6, -6.0, 3.4), (1, 2, 3), 45, .8, (.75, .88, 1)), ((3.9, 3.2, 6.8), (0, 0, 1.2), 80, 1.2, (1, .74, .44))):
            st.light("AREA", loc, aim, e, c, size)
        return
    st.world_color(world, fill)
    st.light("SUN", (5.5, -5.0, 6.2), (0, 0, 0), power, (1, .97, .92), .012)


def clean(exposure=0.0):
    s = bpy.context.scene
    s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = "Standard", "None", exposure
    s.use_nodes = False
    if REAL[0]:
        s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = "AgX", "AgX - High Contrast", exposure + .12


def puff(name, loc, r, mat, sq=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r, location=loc)
    o = bpy.context.object
    o.name, o.scale = name, sq
    o.data.materials.append(mat)
    o.data.shade_smooth()
    return o


def cloud(x, y, z, k, mat):
    for dx, dz, r in ((-.8, 0, .45), (-.25, .22, .62), (.42, .12, .52), (.95, -.05, .36)):
        puff("cloud", (x + dx * k, y, z + dz * k), r * k, mat, (1, .6, .9))


def pot(x, y, z, k, body, band, tilt=(0, 0, 0)):
    """A chunky two-handled Greek jar with one painted band."""
    root = st.empty("pot", (x, y, z))
    root.rotation_euler, root.scale = tilt, (k, k, k)
    prof = [(0, 0), (.20, 0), (.24, .05), (.18, .10), (.40, .42), (.52, .80), (.50, 1.05), (.34, 1.30), (.17, 1.42), (.16, 1.62), (.27, 1.70), (.27, 1.78), (.12, 1.78)]
    st.lathe("jar", [Vector(p) for p in prof], body, 64, root).modifiers.new("s", "SUBSURF").render_levels = 2
    st.lathe("band", [Vector(p) for p in ((.46, .66), (.525, .70), (.545, .80), (.535, .94), (.50, .98))], band, 64, root)
    for s in (-1, 1):
        st.tube("handle", [(s * .18, 0, 1.56), (s * .46, 0, 1.60), (s * .58, 0, 1.34), (s * .47, 0, 1.08)], .055, body, root)
    return root


def cog(n, k, mat, holes=5, thick=.30):
    """A thick, round-toothed toy gear with real round holes. k is the tooth size, so gears with the same k mesh."""
    R = n * k
    pts = []
    for i in range(n):
        for da, q in ((-.36, -.95), (-.24, .30), (-.13, .92), (.13, .92), (.24, .30), (.36, -.95)):
            a = TAU * (i + da) / n
            pts.append(((R + q * k) * math.cos(a), (R + q * k) * math.sin(a)))
    m = len(pts)
    o = st.mesh_obj("cog", [(x, -thick / 2, z) for x, z in pts] + [(x, thick / 2, z) for x, z in pts],
                    [tuple(range(m)), tuple(range(2 * m - 1, m - 1, -1))] + [((i + 1) % m, i, m + i, m + (i + 1) % m) for i in range(m)], mat, False)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    cut = []
    for i in range(holes):
        a = TAU * i / holes
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=R * .20, depth=1, location=(R * .52 * math.cos(a), 0, R * .52 * math.sin(a)), rotation=(math.pi / 2, 0, 0))
        cut.append(bpy.context.object)
    for c in cut:
        b = o.modifiers.new("hole", "BOOLEAN")
        b.object, b.solver, c.hide_render, c.hide_viewport = c, "EXACT", True, True
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = me
    for c in cut:
        bpy.data.objects.remove(c)
    b = o.modifiers.new("round", "BEVEL")
    b.width, b.segments, b.limit_method, b.angle_limit = .03, 3, "ANGLE", math.radians(50)
    return o


def spin(o, axis, a, b, frames):
    st.key(o, "rotation_euler", 0, a, axis)
    st.key(o, "rotation_euler", frames, b, axis)


def workshop(ctx):
    """An inventor's room in ancient Greece: the big golden machine, painted jars, a sunny window."""
    backdrop((.05, .50, .50), (.16, .72, .66), (.30, .13, .05), 1.2, 4.2)
    tones = [plastic("plank%d" % i, c, .42, .25) for i, c in enumerate(((.66, .30, .10), (.58, .25, .08), (.73, .35, .13)))]
    for i in range(17):  # wooden floor boards running toward us
        st.box("board", (.615, 14, .1), (-5 + i * .625, -3.0, -.03), tones[(i * 2 + i // 3) % 3], .018)
    st.box("skirting", (14, .12, .34), (0, 3.98, .17), plastic("skirt", WHITE, .5, .1), .03)
    gold, wood, blue, red, clay, white = plastic("gold", GOLD, .2, .6), plastic("wood", WOOD, .35), plastic("blue", BLUE), plastic("red", RED), plastic("clay", CLAY), plastic("white", WHITE, .5, .1)
    green, yellow = plastic("green", GREEN), plastic("yellow", YELLOW)
    sky = st.glow("sky", (.16, .56, 1), 1.0)
    # window
    st.mesh_obj("pane", [(-.85, 0, 0), (.85, 0, 0)] + [(.85 * math.cos(a), 0, 1.3 + .85 * math.sin(a)) for a in (math.pi * i / 30 for i in range(31))], [tuple(range(33))], sky, False).location = (-2.35, 4.06, 4.05)
    st.tube("sash", [(-3.2, 4.0, 4.05), (-3.2, 4.0, 5.35)] + [(-2.35 - .85 * math.cos(a), 4.0, 5.35 + .85 * math.sin(a)) for a in (math.pi * i / 14 for i in range(1, 14))] + [(-1.5, 4.0, 5.35), (-1.5, 4.0, 4.05)], .11, white)
    st.box("sill", (2.2, .5, .18), (-2.35, 3.9, 4.0), white, .06)
    cloud(-2.45, 3.98, 5.0, .42, st.glow("cloudlight", (1, 1, 1), 1.0))
    # the machine
    rig = st.empty("machine", (1.0, 2.1, 3.0))
    for s in (-1, 1):
        st.box("post", (.24, .8, 4.2), (s * 1.72, .1, -.25), wood, .08, parent=rig)
        st.box("beam", (3.60, .68, .24), (0, .1, s * 1.95 - .12), wood, .08, parent=rig)
    st.box("foot", (4.3, 1.3, .62), (0, .1, -2.66), wood, .08, parent=rig)
    k, first = .052, math.radians(8)
    x0, z0, n0 = -.38, -.30, 20
    for n, ang, m in ((n0, None, gold), (12, 38, plastic("cogred", RED)), (10, 98, plastic("cogblue", BLUE)), (9, -36, plastic("coggreen", GREEN))):
        d = (n0 + n) * k + .015
        t = math.radians(ang or 0)
        x, z = (x0, z0) if ang is None else (x0 + d * math.cos(t), z0 + d * math.sin(t))
        hub = st.empty("spin", (x, -.34, z), rig)
        cog(n, k, m, 5 if n > 15 else 4).parent = hub
        if REAL[0]:
            for q, th in ((.80, .035), (.27, .03)):
                bpy.ops.mesh.primitive_torus_add(major_radius=n * k * q, minor_radius=th * (.6 + n / 40), major_segments=72, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
                o = bpy.context.object
                o.data.materials.append(m)
                o.data.shade_smooth()
                o.parent, o.location = hub, (0, -.15, 0)
        puff("cap", (0, -.16, 0), n * k * .16, gold, (1, .55, 1)).parent = hub
        turn = first if ang is None else st.mesh_phase(first, t, n0, n)
        ratio = 1 if ang is None else -n0 / n
        spin(hub, 1, -turn, -turn + ratio * ctx.frames / 95, ctx.frames)
    # a round woven rug, a shelf and small jars
    for i, (q, m) in enumerate(((2.35, red), (2.12, white), (1.95, blue), (1.35, plastic("rugyellow", YELLOW, .7, 0)), (1.15, red))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=q, depth=.05, location=(-.2, -1.9, .034 + .012 * i))
        bpy.context.object.data.materials.append(matte("rug%d" % i, (RED, WHITE, BLUE, YELLOW, RED)[i]))
        bpy.context.object.scale = (1, .8, 1)
    st.box("shelf", (2.3, .7, .13), (-2.35, 3.8, 2.75), wood, .05)
    for x, c, w, q in ((-3.05, blue, white, .42), (-2.35, red, white, .50), (-1.65, green, yellow, .40)):
        pot(x, 3.75, 2.81, q, c, w)
    pot(-2.5, 1.9, 0, 1.0, clay, blue)
    pot(-1.72, 2.7, 0, .72, blue, white)
    sun((1, .97, .93), .52, 2.6)
    clean()
    st.camera((0, -8.4, 1.75), (0, 0, 1.95), ctx.move, ctx.amount, ctx.frames, 35, focus=(0, -1.6, 1.4), fstop=1.1 if REAL[0] else 5.6)


def reef(ctx):
    """The sea floor in bright morning light: a cheerful little shipwreck, coral, fish and lost jars."""
    backdrop((.10, .66, .84), (.01, .20, .62), (1.0, .70, .30), 4.2, 7.5, True)
    wood, plank, clay, white, pink, orange, green, purple, yellow = plastic("wood", WOOD, .4, .3), plastic("plank", DARKWOOD, .4, .3), plastic("clay", CLAY), plastic("white", WHITE), plastic("pink", PINK), plastic("orange", ORANGE), plastic("green", GREEN), plastic("purple", (.34, .08, .62)), plastic("yellow", YELLOW)
    for x, y, r, h in ((-3.4, 5.4, 2.4, .30), (3.6, 6.0, 3.0, .32), (.2, 6.6, 2.2, .22)):
        puff("dune", (x, y, -.2), r, matte("dune", SAND), (1, .8, h))
    ship = st.empty("ship", (1.15, 3.1, .25))
    ship.rotation_euler = (math.radians(-6), math.radians(-13), math.radians(-16))
    rows, cols, v = 7, 21, []
    for j in range(rows):
        for i in range(cols):
            u, t = 2 * i / (cols - 1) - 1, j / (rows - 1)
            v.append((u * (1.75 + .55 * t), -(.25 + .75 * math.sin(t * math.pi / 2)) * (1 - abs(u) ** 2.6), 1.7 * t + .55 * abs(u) ** 3 * t))
    for j in range(rows - 1):
        q = [Vector(v[(j + b) * cols + i]) for b in (0, 1) for i in range(cols)]
        o = st.mesh_obj("strake", q, [(i, i + 1, cols + i + 1, cols + i) for i in range(cols - 1) if not (j in (2, 3) and 11 <= i <= 14)], wood if j % 2 else plank, True, ship)
        s = o.modifiers.new("t", "SOLIDIFY")
        s.thickness, s.offset = .13, 0
        o.modifiers.new("b", "BEVEL").width = .035
    st.tube("mast", [(-.1, .1, .4), (-.1, .1, 2.6), (-.1, .1, 4.1)], .10, plank, ship)
    st.tube("yard", [(-1.1, .1, 3.35), (0, .1, 3.45), (1.0, .1, 3.35)], .075, plank, ship)
    st.mesh_obj("sail", [(-1.0 + i * .25, -.02 - .22 * math.sin(math.pi * i / 8) * math.sin(math.pi * k / 5), 3.35 - k * .28 - (.13 * (i % 2) if k == 5 else 0)) for k in range(6) for i in range(9)], [(k * 9 + i, k * 9 + i + 1, k * 9 + i + 10, k * 9 + i + 9) for k in range(5) for i in range(8)], white, True, ship).modifiers.new("t", "SOLIDIFY").thickness = .03
    pot(-2.0, 1.6, .22, .82, clay, white, (.2, 1.25, .5))
    pot(2.55, .7, .0, .62, clay, yellow, (0, -.22, 0))
    for x, y, m, k in ((-2.75, 2.6, pink, 1.15), (2.9, 2.2, purple, 1.0), (-1.35, 3.6, orange, .8)):
        if REAL[0]:  # branching staghorn coral
            rnd = random.Random(int(x * 10))
            skin = st.surface("coral", TONES[m.name.split(".")[0]][0], TONES[m.name.split(".")[0]][1], (.6, .85), 7, .8, 38, bump_dist=.03)
            def grow(p, d, size, depth):
                q = p + d * size
                st.tube("coral", [p, p + d * size * .5 + Vector((rnd.uniform(-.05, .05), 0, .03)), q], .085 * k * .80 ** (3 - depth), skin, None, lambda u: 1 - .38 * u)
                if depth:
                    for _ in range(3):
                        e = (d + Vector((rnd.uniform(-.85, .85), rnd.uniform(-.5, .5), rnd.uniform(-.05, .5)))).normalized()
                        grow(q - d * size * .08, e, size * rnd.uniform(.62, .86), depth - 1)
            for q in (-.35, 0, .35):
                grow(Vector((x + q * .5 * k, y, -.03)), Vector((q, 0, 1)).normalized(), .5 * k, 3)
            continue
        for a in range(7):
            t = TAU * a / 7
            r = .30 + .16 * (a % 3)
            st.tube("coral", [(x, y, 0), (x + .22 * r * math.cos(t) * k, y + .1 * math.sin(t), .5 * k), (x + r * 1.5 * math.cos(t) * k, y + .25 * math.sin(t), (.95 + .28 * (a % 2)) * k)], .085 * k, m)
            puff("tip", (x + r * 1.5 * math.cos(t) * k, y + .25 * math.sin(t), (.95 + .28 * (a % 2)) * k), .125 * k, m)
    for i, (x, y, h) in enumerate(((-3.35, 3.4, 2.7), (-3.0, 3.7, 2.0), (3.35, 3.4, 2.3), (3.7, 3.1, 3.0))):
        if REAL[0]:
            for w in range(4):
                rnd, pts = random.Random(i * 9 + w), []
                for q in range(13):
                    u = q / 12
                    cx, wd = x + (w - 1.5) * .16 + .20 * math.sin(u * 5 + w + i), .10 * math.sin(math.pi * min(1, u * .9 + .12)) + .012
                    pts += [(cx - wd, y + .12 * w, h * u * (.7 + .13 * w)), (cx + wd, y + .12 * w + .05 * math.sin(q * 1.9), h * u * (.7 + .13 * w))]
                blade = st.mesh_obj("kelp", pts, [(2 * q, 2 * q + 1, 2 * q + 3, 2 * q + 2) for q in range(12)], st.surface("kelp", (.05, .13, .02), (.22, .36, .06), (.35, .6), 4, .3), True)
                blade.modifiers.new("s", "SUBSURF").render_levels = 2
            continue
        st.tube("weed", [(x + .16 * math.sin(k * 1.4 + i), y, h * k / 7) for k in range(8)], .10, green)
    if REAL[0]:
        shafts()
        looks = (((.62, .16, .02), (.95, .42, .06), (1, .80, .50)), ((.05, .10, .16), (.42, .52, .56), (.85, .88, .85)), ((.55, .34, .02), (.95, .70, .10), (1, .92, .62)))
        spots = [(-2.0, 2.6, 3.9, 1.05, 0, 1), (2.35, 4.2, 5.2, .75, 0, -1), (-.9, 3.3, 4.8, .70, 2, 1)]
        spots += [(-2.9 + 1.7 * ((i * .618) % 1) + .3 * (i % 3), 5.0 + (i % 4) * .3, 5.2 + 1.3 * ((i * .37) % 1), .30 + .08 * (i % 3), 1, 1) for i in range(14)]
        for i, (x, y, z, k, c, d) in enumerate(spots):
            fish = swimmer(k, *looks[c])
            for o in fish.children:
                o.visible_shadow = False
            face = 0 if d > 0 else math.pi
            for fr in range(0, ctx.frames + 4, 4):
                t = fr / ctx.fps
                fish.location = (x + d * (.42 + .1 * (i % 3)) * t, y, z + .05 * math.sin(t * 2 + i))
                fish.rotation_euler = (0, 0, face + .16 * math.sin(t * 8 + i * 1.7))
                fish.keyframe_insert("location", frame=fr)
                fish.keyframe_insert("rotation_euler", frame=fr)
    for i, (x, y, z, k, m, d) in enumerate(() if REAL[0] else ((-1.9, 2.6, 3.9, 1.0, orange, 1), (-1.0, 3.3, 4.75, .7, yellow, 1), (-2.6, 3.4, 5.0, .62, pink, 1), (2.3, 4.2, 5.1, .75, orange, -1))):
        fish = st.empty("fish", (x, y, z))
        fish.scale = (k * d, k, k)
        for o in (puff("fishbody", (0, 0, 0), .42, m, (1.15, .42, .80)), puff("stripe", (.06, 0, 0), .345, white, (.26, .56, 1.0)), puff("fisheye", (.33, -.13, .09), .085, white), puff("pupil", (.36, -.19, .09), .045, plastic("ink", (.005, .005, .006)))):
            o.parent = fish
        t = st.mesh_obj("fin", [(-.38, 0, 0), (-.80, 0, .32), (-.70, 0, 0), (-.80, 0, -.32)], [(0, 1, 2, 3)], m, False, fish)
        t.modifiers.new("t", "SOLIDIFY").thickness = .07
        st.key(fish, "location", 0, (x - d * .5, y, z))
        st.key(fish, "location", ctx.frames, (x + d * .7, y, z + .12))
    for x, y, m, q in ((-2.3, -1.6, orange, .34), (1.75, -2.3, pink, .30)):  # starfish and pebbles close to us
        for a in range(5):
            t = TAU * a / 5 + .3
            st.tube("star", [(x, y, .07), (x + q * math.cos(t), y + q * math.sin(t), .05)], q * .30, m, None, lambda u: 1 - .55 * u)
    for i in range(16):
        x, y = -3.4 + 6.8 * ((i * .618) % 1), -2.6 + 4.2 * ((i * .37) % 1)
        if abs(x + .35) > 1.3:
            puff("pebble", (x, y, .03), .07 + .09 * ((i * .71) % 1), (white, purple, yellow, plank)[i % 4], (1.2, 1, .7))
    b, n, p = st.material("bubble")
    p.inputs["Base Color"].default_value, p.inputs["Alpha"].default_value, p.inputs["Roughness"].default_value = (1, 1, 1, 1), .28, .02
    for i in range(12):
        x, y, z = -3 + 6 * ((i * .618) % 1), 1.2 + 3 * ((i * .37) % 1), .8 + 4.6 * ((i * .79) % 1)
        o = puff("bubble", (x, y, z), .05 + .10 * ((i * .53) % 1), b)
        o.visible_shadow = False
        st.key(o, "location", 0, (x, y, z))
        st.key(o, "location", ctx.frames, (x + .1, y, z + 1.0))
    sun((.88, .97, 1), .56, 2.75)
    clean()
    st.camera((0, -8.4, 1.9), (0, 0, 2.0), ctx.move, ctx.amount, ctx.frames, 35, focus=(0, -1.6, 1.4), fstop=1.1 if REAL[0] else 5.6)


SETS = {"workshop": workshop, "reef": reef}
