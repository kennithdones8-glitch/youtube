"""Toy worlds: bright, clean sets built from a few big glossy props, made to sit behind the owner's flat black cat.

Rules taken from the owner's own artwork: Milo is pure flat black; what stands behind him is always lighter than he is; props are simple,
rounded and strongly coloured; surfaces are clean plastic or paint, never grimy; one sun throws one crisp shadow to the left.
"""
import math

import bpy
from mathutils import Vector

import studio as st
from studio import TAU

RED, ORANGE, YELLOW, GREEN, BLUE, PINK, WHITE = (.80, .035, .02), (.95, .22, .025), (1, .56, .02), (.12, .50, .05), (.03, .22, .80), (.95, .16, .32), (.93, .93, .90)
GOLD, WOOD, DARKWOOD, SAND, CLAY = (1, .60, .03), (.62, .27, .08), (.36, .13, .04), (1, .80, .46), (.86, .25, .07)


def plastic(name, c, rough=.24, coat=.6, metal=0.0):
    m, _, b = st.material(name)
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = coat, .06
    return m


def matte(name, c):
    return plastic(name, c, .9, 0)


def backdrop(low, high, floor, bend=6.5, y=7.0):
    """One seamless sweep: floor rolling up into a wall whose colour fades upward."""
    n, w = 40, 40
    prof = [(-14, 0), (y - bend, 0)] + [(y - bend + bend * math.sin(a), bend - bend * math.cos(a)) for a in (math.pi / 2 * i / n for i in range(1, n + 1))] + [(y, 30)]
    v = [(x, a, b) for a, b in prof for x in (-w, w)]
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)]
    m, nn, b = st.material("backdrop")
    z = nn.add("ShaderNodeSeparateXYZ", {0: nn.add("ShaderNodeTexCoord").outputs["Object"]}).outputs[2]
    t = nn.add("ShaderNodeMapRange", {"Value": z, "From Min": 0, "From Max": 10}).outputs[0]
    nn.link(nn.ramp(t, [(.0, floor), (.10, low), (.75, high)]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .95, .1
    return st.mesh_obj("sweep", v, f, m)


def sun(world=(1, 1, 1), fill=.75, power=3.6):
    """Bright all round, plus one hard sun from the front right: the shadow falls back and to the left, as in the drawing."""
    st.world_color(world, fill)
    st.light("SUN", (5.5, -5.0, 6.2), (0, 0, 0), power, (1, .97, .92), .012)


def clean(exposure=0.0):
    s = bpy.context.scene
    s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = "Standard", "None", exposure
    s.use_nodes = False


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
    for n, ang, m in ((n0, None, gold), (12, 38, red), (10, 98, blue), (9, -36, green)):
        d = (n0 + n) * k + .015
        t = math.radians(ang or 0)
        x, z = (x0, z0) if ang is None else (x0 + d * math.cos(t), z0 + d * math.sin(t))
        hub = st.empty("spin", (x, -.34, z), rig)
        cog(n, k, m, 5 if n > 15 else 4).parent = hub
        puff("cap", (0, -.16, 0), n * k * .20, white, (1, .55, 1)).parent = hub
        turn = first if ang is None else st.mesh_phase(first, t, n0, n)
        ratio = 1 if ang is None else -n0 / n
        spin(hub, 1, -turn, -turn + ratio * ctx.frames / 95, ctx.frames)
    # a round woven rug, a shelf and small jars
    for i, (q, m) in enumerate(((2.35, red), (2.12, white), (1.95, blue), (1.35, plastic("rugyellow", YELLOW, .7, 0)), (1.15, red))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=q, depth=.05, location=(-.2, -1.9, .034 + .012 * i))
        bpy.context.object.data.materials.append(matte("rug%d" % i, m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3]))
        bpy.context.object.scale = (1, .8, 1)
    st.box("shelf", (2.3, .7, .13), (-2.35, 3.8, 2.75), wood, .05)
    for x, c, w, q in ((-3.05, blue, white, .42), (-2.35, red, white, .50), (-1.65, green, yellow, .40)):
        pot(x, 3.75, 2.81, q, c, w)
    pot(-2.5, 1.9, 0, 1.0, clay, blue)
    pot(-1.72, 2.7, 0, .72, blue, white)
    sun((1, .97, .93), .52, 2.6)
    clean()
    st.camera((0, -8.4, 1.75), (0, 0, 1.95), ctx.move, ctx.amount, ctx.frames, 35, focus=(0, -1.6, 1.4), fstop=5.6)


def reef(ctx):
    """The sea floor in bright morning light: a cheerful little shipwreck, coral, fish and lost jars."""
    backdrop((.10, .66, .84), (.01, .20, .62), (1.0, .70, .30), 4.2, 7.5)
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
        for a in range(7):
            t = TAU * a / 7
            r = .30 + .16 * (a % 3)
            st.tube("coral", [(x, y, 0), (x + .22 * r * math.cos(t) * k, y + .1 * math.sin(t), .5 * k), (x + r * 1.5 * math.cos(t) * k, y + .25 * math.sin(t), (.95 + .28 * (a % 2)) * k)], .085 * k, m)
            puff("tip", (x + r * 1.5 * math.cos(t) * k, y + .25 * math.sin(t), (.95 + .28 * (a % 2)) * k), .125 * k, m)
    for i, (x, y, h) in enumerate(((-3.35, 3.4, 2.7), (-3.0, 3.7, 2.0), (3.35, 3.4, 2.3), (3.7, 3.1, 3.0))):
        st.tube("weed", [(x + .16 * math.sin(k * 1.4 + i), y, h * k / 7) for k in range(8)], .10, green)
    for i, (x, y, z, k, m, d) in enumerate(((-1.9, 2.6, 3.9, 1.0, orange, 1), (-1.0, 3.3, 4.75, .7, yellow, 1), (-2.6, 3.4, 5.0, .62, pink, 1), (2.3, 4.2, 5.1, .75, orange, -1))):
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
    st.camera((0, -8.4, 1.9), (0, 0, 2.0), ctx.move, ctx.amount, ctx.frames, 35, focus=(0, -1.6, 1.4), fstop=5.6)


SETS = {"workshop": workshop, "reef": reef}
