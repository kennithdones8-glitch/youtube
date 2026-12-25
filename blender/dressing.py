"""Life and detail for every set: things in front, around and behind the subject, and nearly all of it moving.

Scenes build the subject; this file builds the world it lives in. Repeated things share one mesh, so they cost little to render.
"""
import math
import random

import bpy
from mathutils import Vector

import studio as st
from studio import TAU


# ---------------------------------------------------------------- pieces
def copy(o, loc, rot=(0, 0, 0), scale=1.0, parent=None):
    c = st.link(bpy.data.objects.new(o.name, o.data), parent)
    c.location, c.rotation_euler = loc, rot
    c.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return c


def hide(o):
    o.location = (0, 0, -500)
    return o


def swing(o, ctx, amp, speed, phase=0.0, axis=0, step=4, base=None):
    """Rock an object about one axis. Turning about the upright axis keeps the way it already faces."""
    if base is None:
        base = o.rotation_euler[2] if axis == 2 else 0.0
    for f in range(0, ctx.frames + step, step):
        o.rotation_euler[axis] = base + amp * math.sin(f / ctx.fps * speed + phase)
        o.keyframe_insert("rotation_euler", index=axis, frame=f)


def ball(name, r, mat, loc=(0, 0, 0), parent=None, squash=1.0, seg=24):
    o = st.lathe(name, [(r * math.sin(math.pi * i / 16), -r * squash * math.cos(math.pi * i / 16)) for i in range(17)], mat, seg, parent)
    o.location = loc
    return o


def flame(ctx, loc, size=.2, power=40, parent=None, seed=0, light=True):
    """A live flame: bright heart in an orange tongue, dancing, with a light that flickers along."""
    root = st.empty("flame", loc, parent)
    tongue = [(0, 0), (.30, .10), (.42, .32), (.34, .62), (.17, .95), (.05, 1.25), (0, 1.38)]
    outer = st.glow("fire", (1, .30, .045), 6)
    inner = st.glow("heart", (1, .72, .26), 16)
    for m, k in ((outer, 1.0), (inner, .55)):
        o = st.lathe("tongue", [(r * size * k, z * size * k) for r, z in tongue], m, 14, root)
        o.visible_shadow = False
    lamp = None
    if light:
        d = bpy.data.lights.new("fire", "POINT")
        d.color, d.shadow_soft_size = (1, .50, .18), size * .8
        lamp = st.link(bpy.data.objects.new("fire", d), root)
        lamp.location = (0, 0, size * .9)
    r = random.Random(seed)
    a, b = r.uniform(0, 9), r.uniform(0, 9)
    for f in range(0, ctx.frames + 2, 2):
        t = f / ctx.fps
        w = math.sin(t * 11 + a) * .5 + math.sin(t * 17.3 + b) * .3 + math.sin(t * 5.1 + b) * .4
        root.scale = (1 - .08 * w, 1 - .08 * w, 1 + .20 * w)
        root.rotation_euler = (.10 * math.sin(t * 7 + a), .12 * math.sin(t * 6.1 + b), 0)
        root.keyframe_insert("scale", frame=f)
        root.keyframe_insert("rotation_euler", frame=f)
        if lamp:
            lamp.data.energy = power * (1 + .16 * w)
            lamp.data.keyframe_insert("energy", frame=f)
    return root


def clay_mat():
    return st.surface("clayd", (.20, .10, .06), (.44, .26, .16), (.7, .95), 3.5, .5, 16)


def hanging_lamp(ctx, loc, top, seed=0, power=45):
    m = st.bronze("lampm", .2, 5)
    st.tube("chain", [(loc[0], loc[1], loc[2] + .12), (loc[0], loc[1], (loc[2] + top) / 2), (loc[0], loc[1], top)], .012, m)
    b = st.lathe("lamp", [(0, -.10), (.10, -.09), (.17, -.02), (.18, .03), (.14, .05), (.05, .055), (0, .05)], m, 24)
    b.location = loc
    flame(ctx, (loc[0], loc[1], loc[2] + .05), .17, power, None, seed)


def brazier(ctx, loc, h=1.1, size=.34, power=90, seed=0):
    m = st.bronze("braz", .35, 4)
    for i in range(3):
        a = TAU * i / 3 + .4
        st.tube("leg", [(loc[0] + .30 * math.cos(a), loc[1] + .30 * math.sin(a), loc[2]), (loc[0] + .13 * math.cos(a), loc[1] + .13 * math.sin(a), loc[2] + h * .55), (loc[0] + .24 * math.cos(a), loc[1] + .24 * math.sin(a), loc[2] + h)], .024, m)
    b = st.lathe("bowl", [(0, -.16), (.16, -.13), (.30, .0), (.33, .06), (.29, .06), (.12, -.04), (0, -.06)], m, 32)
    b.location = (loc[0], loc[1], loc[2] + h)
    flame(ctx, (loc[0], loc[1], loc[2] + h - .02), size, power, None, seed)
    for k in range(2):
        flame(ctx, (loc[0] + (.13 if k else -.14), loc[1] + .04, loc[2] + h - .02), size * .62, 0, None, seed + 3 + k, False)
    embers(ctx, (loc[0], loc[1], loc[2] + h + .2), 26, seed)


def embers(ctx, loc, n=30, seed=0, color=(1, .42, .10)):
    m = st.glow("ember", color, 9)
    for i in range(3):
        o = st.motes(n // 3, ((-.18, .18), (-.18, .18), (-.4, 1.0)), .011, m, ctx.frames, (0, 0, 0), seed * 7 + i)
        for f in range(0, ctx.frames + 6, 6):
            t = f / ctx.fps
            o.location = (loc[0] + .12 * math.sin(t * 2.1 + i * 2), loc[1] + .1 * math.cos(t * 1.7 + i), loc[2] + .42 * t)
            o.keyframe_insert("location", frame=f)


def blocks(name, dark, light, joint, scale=(1, 1, 1), size=1.0, bump=.7, rough=(.7, .95), rot=(0, 0, 0)):
    """Laid stone: separate blocks with their own tone, mortar joints and worn faces."""
    m, n, b = st.material(name)
    co = n.add("ShaderNodeMapping", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Rotation": rot, "Scale": scale}).outputs[0]
    wob = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": size * 1.7, "Detail": 3}).outputs[1]
    bent = n.add("ShaderNodeMix", {0: .07, 4: co, 5: wob}, data_type="VECTOR").outputs[1]
    k = n.add("ShaderNodeTexBrick", {"Vector": bent, "Color1": (*dark, 1), "Color2": (*light, 1), "Mortar": (*joint, 1), "Scale": size, "Mortar Size": .018, "Mortar Smooth": .5, "Bias": -.1, "Brick Width": .9, "Row Height": .42})
    big = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": size * 2.6, "Detail": 10, "Roughness": .7}).outputs[0]
    tone = n.ramp(big, [(.25, (.45, .45, .48)), (.75, (1.25, 1.2, 1.1))])
    n.link(n.add("ShaderNodeMix", {0: 1.0, 6: k.outputs["Color"], 7: tone}, data_type="RGBA", blend_type="MULTIPLY").outputs[2], b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": big, "To Min": rough[0], "To Max": rough[1]}).outputs[0], b.inputs["Roughness"])
    h = n.math("SUBTRACT", n.math("MULTIPLY", big, .55), n.math("MULTIPLY", k.outputs["Fac"], .9))
    n.link(n.add("ShaderNodeBump", {"Height": h, "Strength": bump, "Distance": .07}).outputs[0], b.inputs["Normal"])
    return m


def glass(name, tint, edge=1.0):
    """Bubble or jelly skin: clear in the middle, bright at the rim. Much cheaper than real refraction."""
    m, n, _ = st.material(name)
    m.surface_render_method = "BLENDED"
    f = n.add("ShaderNodeLayerWeight", {"Blend": .32}).outputs["Facing"]
    e = n.add("ShaderNodeEmission", {"Color": (*tint, 1), "Strength": n.math("MULTIPLY", n.math("POWER", f, 2.0), edge)})
    n.link(n.add("ShaderNodeAddShader", {0: e.outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    return m


def tuft(name, mat, blades=26, h=.32, spread=.16, seed=0):
    r = random.Random(seed)
    v, f = [], []
    for _ in range(blades):
        a, d, hh, lean, w = r.uniform(0, TAU), r.uniform(0, spread), h * r.uniform(.5, 1.1), r.uniform(.1, .7), .008
        x, y, c, s = d * math.cos(a), d * math.sin(a), math.cos(a), math.sin(a)
        k = len(v)
        for q in (0, .5, 1):
            o = lean * hh * q * q
            ww = w * (1 - q * .9)
            v += [(x + c * o - s * ww, y + s * o + c * ww, hh * q), (x + c * o + s * ww, y + s * o - c * ww, hh * q)]
        f += [(k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 5, k + 4)]
    return hide(st.mesh_obj(name, v, f, mat))


def ground_z(x, y):
    bpy.context.view_layer.update()
    ok, hit, *_ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), (x, y, 40), (0, 0, -1))
    return hit.z if ok else 0.0


def ground_many(pts):
    bpy.context.view_layer.update()
    dg, scn, out = bpy.context.evaluated_depsgraph_get(), bpy.context.scene, []
    for x, y in pts:
        ok, hit, _, _, ob, _ = scn.ray_cast(dg, (x, y, 40), (0, 0, -1))
        out.append((hit.z, ob.name.split(".")[0]) if ok else (0.0, ""))
    return out


# ---------------------------------------------------------------- worlds
def workshop(ctx):
    """A bronze-worker's shop at night: stone walls, moonlit window, shelves of finds, oil lamps."""
    r = random.Random(ctx.seed)
    wall = blocks("wall", (.060, .046, .036), (.150, .112, .080), (.022, .018, .015), rot=(math.pi / 2, 0, 0), size=1.25, bump=1.0)
    st.box("wallb", (16, .3, 12), (0, 3.6, 4), wall, 0)
    st.box("walls", (.3, 12, 12), (-4.6, 0, 4), blocks("walls", (.050, .038, .030), (.120, .090, .065), (.02, .016, .013), rot=(math.pi / 2, 0, math.pi / 2), size=1.25, bump=1.0), 0)
    fl = blocks("flags", (.030, .026, .024), (.075, .062, .052), (.010, .008, .007), size=.95, bump=.8, rough=(.18, .5))
    st.box("flags", (30, 30, .1), (0, 0, -.345), fl, 0)
    wood = st.surface("beam", (.055, .028, .014), (.17, .09, .045), (.55, .8), 1.6, .7, 12)
    for x in (-3.0, -.9, 1.2, 3.3):
        st.box("beam", (.26, 9, .30), (x, 0, 6.15), wood, .03)
    st.box("lintel", (14, .30, .34), (0, 3.35, 5.75), wood, .03)
    # window onto the night
    m, n, b = st.material("night")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    v = n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 7.0})
    stars = n.math("MULTIPLY", n.math("LESS_THAN", v.outputs["Distance"], .07), 5.0)
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    n.link(n.add("ShaderNodeMix", {0: 1.0, 6: (.05, .13, .30, 1), 7: stars}, data_type="RGBA", blend_type="ADD").outputs[2], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    arch = [(-.62, 0), (.62, 0)] + [(.62 * math.cos(a * math.pi / 18), 1.25 + .62 * math.sin(a * math.pi / 18)) for a in range(19)]
    wx, wz = 1.05, 3.75
    st.mesh_obj("sky", [(wx + x, 3.40, wz + z) for x, z in arch], [tuple(range(len(arch)))], m, False)
    st.tube("archstone", [(wx + x, 3.36, wz + z) for x, z in [(-.70, -.05)] + [(.70 * math.cos(math.pi - a * math.pi / 18), 1.25 + .70 * math.sin(a * math.pi / 18)) for a in range(19)] + [(.70, -.05)]], .10, wall)
    st.box("sill", (1.7, .36, .12), (wx, 3.28, wz - .08), wall, .02)
    ball("moon", .17, st.glow("moonl", (.92, .95, 1), 6), (wx + .18, 3.32, wz + 1.18))
    st.light("AREA", (wx, 3.1, wz + .8), (-.6, -2, 0), 170, (.35, .58, 1), 1.0).visible_glossy = False
    # shelves
    from scenes import amphora
    clay, pale = clay_mat(), st.surface("scroll", (.40, .31, .20), (.66, .55, .39), (.8, .95), 6, .2, 30)
    jar = hide(amphora(clay))
    jar_h = hide(st.lathe("pot", [(0, 0), (.13, 0), (.20, .12), (.19, .24), (.10, .33), (.12, .37), (.09, .37), (.07, .32)], clay, 28))
    roll = hide(st.lathe("roll", [(0, -.24), (.045, -.24), (.045, .24), (0, .24)], pale, 16))
    cog = [hide(st.gear("cog", t, rr, .05, st.bronze("cogm", .3, 5), 4)) for t, rr in ((28, .20), (40, .28))]
    for z in (.85, 2.05, 3.2):
        for x0, x1 in ((-4.4, -.4), (.5, 4.2)):
            if z > 3 and x0 > 0:
                continue
            st.box("shelf", (x1 - x0, .52, .07), ((x0 + x1) / 2, 3.18, z), wood, .012)
            x = x0 + .3
            while x < x1 - .2:
                k = r.random()
                if k < .34:
                    copy(jar, (x, 3.18, z + .035 + .78 * .52), (0, 0, r.uniform(0, 6)), .52)
                    x += .42
                elif k < .58:
                    copy(jar_h, (x, 3.12, z + .035), (0, 0, r.uniform(0, 6)), r.uniform(.8, 1.25))
                    x += .46
                elif k < .82:
                    for q in range(5):
                        copy(roll, (x + (q % 3) * .095 + (.05 if q > 2 else 0), 3.1, z + .08 + (.082 if q > 2 else 0)), (math.pi / 2, 0, r.uniform(-.08, .08)))
                    x += .46
                else:
                    copy(cog[r.random() < .5], (x + .08, 3.12, z + .28), (math.pi / 2 - .2, 0, r.uniform(0, 1)))
                    x += .62
    # bench with tools at the right, sacks and jars at the left
    st.box("bench", (1.7, .8, .09), (2.35, .7, .62), wood, .015)
    for x, y in ((1.65, .4), (3.05, .4), (1.65, 1.0), (3.05, 1.0)):
        st.box("leg", (.10, .10, .95), (x, y, .13), wood, .01)
    iron = st.surface("iron", (.05, .05, .055), (.16, .155, .15), (.3, .5), 6, .2, metallic=.9)
    for i in range(4):
        st.tube("tool", [(1.75 + i * .14, .42, .68), (1.78 + i * .14, .62, .68), (1.80 + i * .14, .86, .69)], .014 + .005 * (i % 2), iron if i % 2 else wood)
    copy(cog[1], (2.55, .72, .70), (0, 0, .3))
    copy(cog[0], (2.92, .62, .69), (0, 0, 0))
    for x, y, s in ((-3.55, 1.7, 1.15), (-3.0, 2.35, .95), (-2.35, 2.5, .8), (2.5, 2.5, 1.05)):
        copy(jar, (x, y, -.30 + .78 * s), (.06, .05, x), s)
    for i, (x, y, z) in enumerate(((-2.25, 1.4, 4.25), (2.0, 1.7, 3.35))):
        hanging_lamp(ctx, (x, y, z), 6.1, i, 70)
    st.light("AREA", (-1.5, 1.6, 5.6), (0, 3.6, 2.4), 90, (1, .60, .28), 2.5).visible_glossy = False


def reef(ctx):
    """The wreck becomes a living reef: kelp, corals, bubbles, jellyfish and a passing turtle."""
    r = random.Random(ctx.seed + 9)
    F = ctx.frames
    # kelp
    leaf = [st.surface("kelp", (.010, .060, .022), (.05, .20, .06), (.45, .7), 4, .2), st.surface("kelp2", (.045, .060, .012), (.17, .19, .04), (.45, .7), 4, .2)]
    kinds = []
    for q in range(4):
        v, f, n, hh = [], [], 22, r.uniform(1.6, 2.6)
        for i in range(n + 1):
            u = i / n
            w = .085 * (1 - u) ** .5 + .01
            x, y = .12 * math.sin(u * 7 + q), .10 * math.cos(u * 5.3 + q * 2)
            t = u * 3 + q
            v += [(x - w * math.cos(t), y - w * math.sin(t), hh * u), (x, y + .015, hh * u), (x + w * math.cos(t), y + w * math.sin(t), hh * u)]
            if i:
                k = 3 * i
                f += [(k - 3, k - 2, k + 1, k), (k - 2, k - 1, k + 2, k + 1)]
        kinds.append(hide(st.mesh_obj("kelp", v, f, leaf[q % 2])))
    clumps = [(-2.55, .3), (-3.2, 2.2), (2.3, .2), (3.1, 1.6), (2.7, 3.6), (-2.2, 5.2), (3.8, 6.2), (-4.2, 6.5)]
    pts = [(x + r.gauss(0, .22), y + r.gauss(0, .22), i) for i, (x, y) in enumerate(clumps) for _ in range(7)]
    for (x, y, i), (z, _) in zip(pts, ground_many([(p[0], p[1]) for p in pts])):
        o = copy(r.choice(kinds), (x, y, z - .05), (0, 0, r.uniform(0, 6)), r.uniform(.6, 1.15))
        swing(o, ctx, .13, 1.3, x * .8 + y, 1, 5, .05)
        swing(o, ctx, .08, .9, y, 0, 5)
    # corals: branching fans, brains and tubes
    tints = [((.42, .07, .05), (.80, .24, .14)), ((.40, .10, .26), (.78, .32, .50)), ((.46, .24, .04), (.85, .55, .14)), ((.16, .08, .34), (.42, .28, .70))]
    fans = []
    for q, (d, l) in enumerate(tints):
        m = st.surface("coral", d, l, (.6, .85), 7, .5, 30)
        cu = bpy.data.curves.new("fan", "CURVE")
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", .026, 2

        def grow(p, a, ln, w, depth):
            e = p + Vector((math.sin(a) * ln, r.uniform(-.03, .03), math.cos(a) * ln))
            s = cu.splines.new("POLY")
            s.points.add(1)
            s.points[0].co, s.points[1].co = (*p, 1), (*e, 1)
            s.points[0].radius, s.points[1].radius = w, w * .75
            if depth:
                for da in (-.42, .38) if depth > 1 else (-.35, .05, .4):
                    grow(e, a + da * r.uniform(.6, 1.2), ln * r.uniform(.72, .9), w * .74, depth - 1)
        for a in (-.4, 0, .4):
            grow(Vector((0, 0, 0)), a, .20, 1.3, 4)
        cu.materials.append(m)
        fans.append(hide(st.link(bpy.data.objects.new("fan", cu))))
        brain = st.rock("brain", (.26, .26, .19), st.surface("brain", d, l, (.7, .9), 9, 1.0, 22, bump_dist=.06), q, 4, .12)
        fans.append(hide(brain))
    spots = [(-1.75, -1.2), (.75, -1.6), (1.15, -.6), (-2.1, .6), (1.75, .9), (-.1, 1.1), (.9, 1.9), (2.4, 2.4), (-1.3, 2.6), (-2.9, 3.6), (1.6, -2.3), (-1.9, -2.3), (.35, .3), (3.2, 4.2)]
    for i, ((x, y), (z, _)) in enumerate(zip(spots, ground_many(spots))):
        copy(fans[(i * 3 + i // 8) % len(fans)], (x, y, z - .03), (0, 0, r.uniform(-.7, .7)), r.uniform(.6, 1.05) * (.75 if y < -1 else 1))
        copy(fans[(i * 5 + 1) % len(fans)], (x + r.uniform(-.4, .4), y + .25, z - .03), (0, 0, r.uniform(-1, 1)), r.uniform(.4, .75))
    star = st.surface("star", (.50, .12, .05), (.85, .34, .14), (.7, .9), 12, .6, 40)
    for (x, y), (z, _) in zip(((-1.1, -2.75), (1.0, -2.6), (.2, -1.9)), ground_many([(-1.1, -2.75), (1.0, -2.6), (.2, -1.9)])):
        v = [(0, 0, .045)] + [((.16 if i % 2 == 0 else .06) * math.cos(TAU * i / 10), (.16 if i % 2 == 0 else .06) * math.sin(TAU * i / 10), .012) for i in range(10)]
        st.mesh_obj("star", v, [(0, i + 1, (i + 1) % 10 + 1) for i in range(10)], star).location = (x, y, z + .01)
    # bubbles in rising chains
    skin = glass("bubble", (.65, 1, .97), 2.4)
    b0 = hide(ball("bubble", 1, skin, seg=20))
    for c, (x, y) in enumerate(((-1.55, -.8), (1.35, .2), (.15, 2.0), (-2.4, 2.4), (.9, -2.4))):
        for i in range(9):
            o = copy(b0, (x, y, 0), (0, 0, 0), r.uniform(.018, .055))
            ph = i / 9 * 5 + r.uniform(0, .3)
            for f in range(0, F + 5, 5):
                z = (ph + f / ctx.fps * .85) % 5
                o.location = (x + .10 * math.sin(z * 4 + i), y + .07 * math.cos(z * 3.3 + i), z)
                o.keyframe_insert("location", frame=f)
            for fc in o.animation_data.action.fcurves:
                for a, b in zip(fc.keyframe_points, list(fc.keyframe_points)[1:]):
                    a.interpolation = "CONSTANT" if fc.array_index == 2 and b.co[1] < a.co[1] else "LINEAR"
    # jellyfish
    jm = glass("jelly", (.95, .55, .85), 1.7)
    for i, (x, y, z, s) in enumerate(((1.55, 2.6, 3.0, .30), (-2.5, 4.2, 3.6, .38), (2.6, 5.5, 4.4, .42))):
        j = st.empty("jelly", (x, y, z))
        st.lathe("bell", [(0, .55), (.45, .48), (.82, .22), (1, -.10), (.93, -.18), (.80, -.05), (.5, .15), (0, .25)], jm, 32, j)
        for q in range(9):
            a = TAU * q / 9
            t = st.tube("arm", [(.72 * math.cos(a), .72 * math.sin(a), -.1)] + [(.62 * math.cos(a + .1 * k) + .10 * math.sin(k * 1.3 + q), .62 * math.sin(a + .1 * k), -.1 - .42 * k) for k in range(1, 6)], .022, jm, j, lambda t: 1 - .8 * t)
            t.visible_shadow = False
        for f in range(0, F + 3, 3):
            t = f / ctx.fps * 3 + i * 2
            p = math.sin(t)
            j.scale = (s * (1 + .13 * p), s * (1 + .13 * p), s * (1 - .16 * p))
            j.location = (x + .1 * math.sin(t * .3), y, z + .16 * f / ctx.fps - .05 * p)
            j.keyframe_insert("scale", frame=f)
            j.keyframe_insert("location", frame=f)
    # sea turtle crossing behind him
    shell, skin2 = st.surface("shell", (.050, .055, .020), (.20, .17, .06), (.4, .6), 5, .6, 14), st.surface("tskin", (.07, .11, .06), (.24, .30, .17), (.6, .8), 9, .3)
    tu = st.empty("turtle")
    body = st.rock("shell", (.52, .42, .20), shell, 2, 4, .04, tu)
    body.location = (0, 0, .03)
    ball("belly", .40, skin2, (0, 0, -.04), tu, .35)
    ball("thead", .14, skin2, (.62, 0, .05), tu, .85)
    for s in (-1, 1):
        ball("teye", .022, st.glow("teye", (.01, .01, .01), 0), (.70, s * .09, .09), tu)
        fl = st.empty("fl", (.28, s * .30, 0), tu)
        w = st.rock("flip", (.13, .36, .035), skin2, 5, 3, .06, fl)
        w.location, w.rotation_euler = (-.06, s * .32, 0), (0, 0, s * .45)
        bk = st.rock("flipb", (.12, .15, .03), skin2, 6, 3, .06, tu)
        bk.location = (-.48, s * .24, -.02)
        for f in range(0, F + 2, 2):
            fl.rotation_euler = (s * .55 * math.sin(f / ctx.fps * 3.2), 0, s * .15 * math.cos(f / ctx.fps * 3.2))
            fl.keyframe_insert("rotation_euler", frame=f)
    T = F / ctx.fps
    for f in range(0, F + 3, 3):
        t = f / ctx.fps
        tu.location = (2.9 - .42 * t, 1.7, 2.75 + .10 * math.sin(t * 3.2 - .6) + .05 * t)
        tu.rotation_euler = (.10, -.10, math.pi + .15)
        tu.keyframe_insert("location", frame=f)
        tu.keyframe_insert("rotation_euler", frame=f)
    del T


def engine_room(ctx):
    """Inside the machine: a wall of great turning wheels, lamp glow between them, sparks in the air."""
    r = random.Random(ctx.seed)
    back = st.bronze("backp", .45, .8)
    st.box("back", (40, .3, 24), (0, 9.5, 6), back, 0)
    mats = [st.bronze(f"w{i}", p, 1.3) for i, p in enumerate((.08, .28, .5))]
    T = ctx.frames / ctx.fps
    lay = [(-2.6, 7.6, 2.5, 2.5, 56, 6), (1.9, 8.2, 2.0, 1.9, 44, 5), (.1, 8.6, 5.3, 2.4, 60, 5), (3.7, 7.4, 4.3, 1.6, 36, 4), (-3.4, 8.8, 6.3, 1.9, 40, 6), (2.6, 8.9, 7.3, 1.8, 40, 5), (-1.0, 7.0, .5, 1.2, 30, 4), (3.3, 6.6, .9, 1.3, 32, 5)]
    for i, (x, y, z, rad, teeth, sp) in enumerate(lay):
        g = st.gear(f"wall{i}", teeth, rad, .34, mats[i % 3], sp, .14, .16)
        g.location = (x, y, z)
        d = (1 if i % 2 else -1) * .95 / rad
        for f in (0, ctx.frames):
            g.rotation_euler = (math.pi / 2, 0, 0)
            st.key(g, "rotation_euler", f, i + d * f / ctx.fps, 1)
        a = st.lathe("boss", [(0, .5), (rad * .10, .48), (rad * .16, .34), (rad * .20, .1), (rad * .20, -.6)], mats[(i + 1) % 3], 28)
        a.location, a.rotation_euler = (x, y, z), (math.pi / 2, 0, 0)
    for x, z, k, c in ((-1.0, 3.7, 330, (1, .50, .18)), (3.0, 2.6, 220, (1, .56, .24)), (.6, 7.2, 200, (1, .46, .16)), (-4.0, 4.6, 300, (.25, .62, .85))):
        d = st.light("AREA", (x, 9.0, z), (x * .6, 0, z * .6), k, c, 1.2)
        d.visible_camera = False
        st.light("POINT", (x, 8.2, z), (0, 0, 0), k * .4, c, .4)
    for i, (x, y) in enumerate(((-1.7, 1.6), (1.55, 2.3), (-2.3, 4.2), (2.6, 4.6))):  # posts and pinions standing on the plate
        st.lathe("post", [(.22, 0), (.17, .1), (.12, .3), (.12, 1.5 + i * .25), (.2, 1.6 + i * .25), (0, 1.7 + i * .25)], mats[1], 24).location = (x, y, -.1)
        g = st.gear("pin", 24, .55, .12, mats[(i + 2) % 3], 4)
        g.location = (x, y, 1.1 + .25 * i)
        st.key(g, "rotation_euler", 0, 0, 2)
        st.key(g, "rotation_euler", ctx.frames, (-1) ** i * 1.4 * T, 2)
    for i in range(3):
        embers(ctx, (r.uniform(-1.6, 1.6), r.uniform(.5, 3), .2 + .6 * i), 48, i + 4)


def orbit_view(ctx):
    """Above the Earth in the Moon's shadow: blue limb, cloud bands, prominences round the hidden Sun, shooting stars."""
    F = ctx.frames
    m, n, b = st.material("earthbig")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    land = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .13, "Detail": 12, "Roughness": .62}).outputs[0]
    cl = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, 1.5, 2.2)}).outputs[0], "Scale": .20, "Detail": 14, "Roughness": .66, "Distortion": 1.1}).outputs[0]
    base = n.ramp(land, [(.47, (.004, .022, .060)), (.51, (.010, .055, .10)), (.525, (.055, .060, .030)), (.68, (.13, .10, .055))])
    n.link(n.add("ShaderNodeMix", {0: n.ramp(cl, [(.50, (0, 0, 0)), (.70, (1, 1, 1))]), 6: base, 7: (.55, .60, .68, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .55
    face = n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    b.inputs["Emission Color"].default_value = (.10, .38, 1, 1)
    n.link(n.math("MULTIPLY", n.math("POWER", face, 9.0), 2.6), b.inputs["Emission Strength"])
    R = 40
    e = st.lathe("earthbig", [(R * math.sin(math.pi * i / 160), -R * math.cos(math.pi * i / 160)) for i in range(161)], m, 200)
    e.location = (3, 22, -R - 4.4)
    st.key(e, "rotation_euler", 0, 1.0, 2)
    st.key(e, "rotation_euler", F, 1.0 + .02 * F / ctx.fps, 2)
    air = glass("air", (.18, .50, 1), 1.0)
    a = st.lathe("air", [(R * 1.012 * math.sin(math.pi * i / 160), -R * 1.012 * math.cos(math.pi * i / 160)) for i in range(161)], air, 200)
    a.location, a.visible_shadow = e.location, False
    st.light("SUN", (-10, -8, 14), (3, 22, -4), 1.5, (.65, .80, 1), .02)
    pm = st.glow("prom", (1, .16, .22), 5)
    r = random.Random(ctx.seed)
    for ang in (.35, 1.15, 2.3, 3.5, 4.6, 5.5):
        h, w = r.uniform(.07, .17), r.uniform(.04, .09)
        pts = [((1.0 + h * math.sin(math.pi * q / 8)) * math.cos(ang - w + 2 * w * q / 8), -.05, (1.0 + h * math.sin(math.pi * q / 8)) * math.sin(ang - w + 2 * w * q / 8)) for q in range(9)]
        st.tube("prom", pts, .012, pm)
    for i, (f0, x, z) in enumerate(((.18, -5, 7.5), (.52, 4.5, 8.5), (.80, -2, 6.5))):
        o = st.mesh_obj("meteor", [(0, 0, 0), (1.9, 0, .55), (0, 0, .035)], [(0, 1, 2)], st.glow("met", (.85, .93, 1), 7), False)
        at = int(f0 * F)
        for f, s, d in ((0, 0, 0), (at - 1, 0, 0), (at, 1, 0), (at + 9, 1, 1), (at + 10, 0, 1)):
            o.scale = (s, s, s)
            o.location = (x - 4.4 * d, 14, z - 1.3 * d)
            o.keyframe_insert("scale", frame=max(0, f))
            o.keyframe_insert("location", frame=max(0, f))
    rk = st.surface("aster", (.05, .045, .04), (.17, .15, .13), (.85, 1), 5, 1, 14)
    k = [hide(st.rock("ast", (1, .8, .7), rk, i, 4, .4)) for i in range(3)]
    for i in range(16):
        x, y, z = r.uniform(-3.4, 3.4), r.uniform(1, 8), r.uniform(-2.4, 4.6)
        o = copy(r.choice(k), (x, y, z), (r.random() * 6, r.random() * 6, 0), r.uniform(.03, .13))
        st.key(o, "rotation_euler", 0, 0, 2)
        st.key(o, "rotation_euler", F, r.uniform(-2, 2), 2)


def festival_night(ctx):
    """The sanctuary on a festival night: braziers, fires among the columns, grass, olive trees, fireflies, a town on the hills."""
    r = random.Random(ctx.seed + 5)
    F = ctx.frames
    for i, (x, y, s) in enumerate(((-3.95, -3.4, .30), (-.55, -3.6, .32), (-3.9, .2, .34))):
        brazier(ctx, (x, y, ground_z(x, y)), 1.15, s, 130 if y < -2 else 170, i)
    T = Vector((.6, 4.6, .84))
    c, s = math.cos(math.radians(27)), math.sin(math.radians(27))
    for i, (x, y) in enumerate(((-1.9, -4.0), (1.9, -4.0), (-2.2, -1.5), (-2.2, 1.6), (0, -4.0))):
        flame(ctx, (T.x + x * c - y * s, T.y + x * s + y * c, T.z + .35), .42, 120, None, i + 20)
    # grass and flowers
    g = [tuft("tuft", st.surface(f"gr{i}", d, l, (.7, .95), 6, .1), 34, .34, .17, i) for i, (d, l) in enumerate((((.030, .055, .018), (.10, .15, .045)), ((.070, .065, .020), (.20, .17, .06))))]
    pts = [(r.uniform(-6.5, 3.5), r.uniform(-9.2, 2.5)) for _ in range(900)]
    for (x, y), (z, on) in zip(pts, ground_many(pts)):
        if on == "ground" and not (-3.2 < x < -1.4 and y < -4.2):
            copy(r.choice(g), (x, y, z - .01), (r.uniform(-.1, .1), r.uniform(-.1, .1), r.uniform(0, 6)), r.uniform(.45, 1.15))
    # olive trees: twisted trunk under a cloud of leaves
    bark = st.surface("bark", (.05, .038, .028), (.17, .13, .09), (.85, 1), 6, 1, 20)
    lv = [st.surface("olive", (.030, .050, .024), (.13, .17, .09), (.6, .85), 7, .2), st.surface("olive2", (.055, .075, .04), (.20, .24, .14), (.6, .85), 7, .2)]
    crowns = []
    for q in range(2):
        v, f = [], []
        for _ in range(2600):
            d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .8))).normalized() * r.uniform(.55, 1.05)
            k = 1 + .25 * math.sin(d.x * 6 + q) * math.cos(d.z * 5)
            p, a, b = d * k, Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(), Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
            i0 = len(v)
            v += [p - a * .085, p + b * .024, p + a * .085, p - b * .024]
            f.append((i0, i0 + 1, i0 + 2, i0 + 3))
        crowns.append(hide(st.mesh_obj("crown", v, f, lv[q], False)))
    for i, (x, y, k) in enumerate(((-5.2, -.8, 1.0), (-7.0, 4.5, 1.4), (5.0, -.6, 1.1), (-4.9, 9.5, 1.5))):
        z = ground_z(x, y)
        for a in (-.25, .28):
            st.tube("olivet", [(x, y, z - .2), (x + .10 * k, y, z + .5 * k), (x + a * k * .5, y + .1, z + 1.0 * k), (x + a * 2.2 * k, y, z + 1.7 * k)], .15 * k, bark, None, lambda t: 1.25 - .8 * t)
        for a, zz, ss in ((-.5, 1.95, .85), (.55, 1.85, .8), (0, 2.45, .8)):
            o = copy(crowns[i % 2], (x + a * k, y + .1, z + zz * k), (0, 0, r.uniform(0, 6)), ss * k)
            swing(o, ctx, .035, 1.1, x + a, 0, 6)
    # fireflies
    ff = st.glow("firefly", (.85, 1, .30), 22)
    dot = hide(ball("fly", .016, ff, seg=8))
    for i in range(34):
        x, y, z = r.uniform(-5, 2), r.uniform(-7.5, 1), r.uniform(.2, 2.6)
        o, a, b = copy(dot, (x, y, z)), r.uniform(0, 9), r.uniform(.5, 1.3)
        for f in range(0, F + 4, 4):
            t = f / ctx.fps
            o.location = (x + .4 * math.sin(t * b + a), y + .3 * math.cos(t * b * .8 + a), z + .2 * math.sin(t * b * 1.4 + a))
            k = max(.02, math.sin(t * 2.2 * b + a)) ** .6
            o.scale = (k, k, k)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    # far hills with the lamps of a town, and the Moon
    hill = st.surface("hill", (.010, .016, .032), (.022, .034, .060), (.95, 1), .1, .2)
    lamp = hide(ball("win", .16, st.glow("win", (1, .58, .22), 9), seg=8))
    for x, y, w, h in ((-26, 70, 22, 9), (6, 85, 30, 12), (34, 78, 22, 8), (-8, 60, 16, 4.5)):
        k = st.rock("hill", (w, 8, h), hill, x, 5, .22)
        k.location = (x, y, -2)
        for _ in range(16):
            copy(lamp, (x + r.gauss(0, w * .30), y - 9.5, -.5 + r.uniform(.2, h * .30)), scale=r.uniform(.5, 1.1))
    ball("moonbig", 3.0, st.glow("moonb", (.95, .93, .82), 2.2), (-22, 95, 47), seg=48)
    drum = st.surface("drum", (.45, .38, .30), (.72, .65, .55), (.6, .85), 2, .5, 12)
    for x, y, a, l in ((-3.7, -6.6, .4, .55), (-.35, -5.2, 1.2, .7)):
        o = st.lathe("drum", [(0, -l / 2), (.30, -l / 2), (.29, l / 2), (0, l / 2)], drum, 40)
        o.location, o.rotation_euler = (x, y, ground_z(x, y) + .22), (math.pi / 2, .1, a)


def gallery(ctx):
    """A museum hall at night, a scanning beam, and the hidden letters rising out of the bronze."""
    r = random.Random(ctx.seed)
    F, T = ctx.frames, ctx.frames / ctx.fps
    wall = st.surface("gwall", (.030, .055, .062), (.055, .090, .098), (.7, .9), .8, .15, 30)
    trim = st.surface("trim", (.10, .085, .06), (.20, .17, .12), (.4, .6), 3, .15)
    st.box("gwall", (16, .2, 9), (0, 5.1, 3.6), wall, 0)
    for x in (-4.1, -1.35, 1.35, 4.1):
        st.box("pil", (.42, .30, 7.2), (x, 4.95, 2.8), trim, .03)
        st.box("cap", (.60, .42, .22), (x, 4.93, 5.6), trim, .03)
        st.box("base", (.60, .42, .30), (x, 4.93, -.62), trim, .03)
    st.box("cornice", (16, .5, .26), (0, 4.9, 5.9), trim, .04)
    st.box("skirt", (16, .16, .34), (0, 4.98, -.6), trim, .02)
    parquet = blocks("parquet", (.040, .022, .012), (.095, .055, .030), (.010, .006, .004), size=1.6, bump=.12, rough=(.10, .26))
    st.box("parquet", (30, 30, .1), (0, 0, -.822), parquet, 0)
    # lit finds in glass cases along the wall
    from scenes import amphora
    clay, marble, brass = clay_mat(), st.surface("gm", (.52, .48, .42), (.80, .76, .69), (.4, .6), 2, .15), st.bronze("gb", .1, 6)
    pane = glass("pane", (.50, .85, .95), .35)
    for i, x in enumerate((-2.75, 0.02, 2.75)):
        st.box("ped", (.95, .75, 1.25), (x, 3.9, -.16), marble, .02)
        st.box("case", (.92, .72, 1.75), (x, 3.9, 1.36), pane, 0).visible_shadow = False
        if i == 0:
            a = amphora(clay)
            a.location, a.scale = (x, 3.9, 1.22), (.85,) * 3
        elif i == 1:
            g = st.gear("show", 50, .48, .06, brass, 5)
            g.location, g.rotation_euler = (x, 3.9, 1.1), (math.pi / 2, 0, 0)
            st.key(g, "rotation_euler", 0, 0, 1)
            st.key(g, "rotation_euler", F, .5 * T, 1)
        else:
            h = st.lathe("helm", [(.30, 0), (.31, .25), (.29, .48), (.20, .66), (.08, .74), (0, .75)], brass, 40)
            h.location = (x, 3.9, .75)
            c = st.lathe("crest", [(.30, -.02), (.42, -.02), (.42, .02), (.30, .02), (.30, -.02)], st.surface("crest", (.25, .02, .02), (.5, .06, .05)), 40)
            c.location, c.rotation_euler = (x, 3.9, 1.18), (math.pi / 2, 0, math.pi / 2)
        st.light("SPOT", (x, 2.7, 5.0), (x, 3.9, 1.1), 420, (1, .82, .58), .12, .32, .6)
    haze = glass("haze", (1, .80, .52), .10)
    for x, y, rr, zt, zb in ((-2.75, 3.75, .75, 5.6, 1.0), (.02, 3.75, .75, 5.6, 1.0), (2.75, 3.75, .75, 5.6, 1.0)):
        k = st.lathe("beam", [(.08, zt), (rr, zb)], haze, 32)
        k.location, k.visible_shadow = (x, y, 0), False
    # the scanner: a ring of light that travels down the fragment
    cy = (.12, .95, 1)
    ring = st.empty("scan", (0, .02, 1.7))
    st.lathe("ring", [(1.42, .018), (1.47, .018), (1.47, -.018), (1.42, -.018), (1.42, .018)], st.glow("scanr", cy, 9), 96, ring)
    sm, n, _ = st.material("sheet")
    sm.surface_render_method = "BLENDED"
    d = n.add("ShaderNodeVectorMath", {0: n.add("ShaderNodeTexCoord").outputs["Object"]}, operation="LENGTH").outputs["Value"]
    e = n.add("ShaderNodeEmission", {"Color": (*cy, 1), "Strength": n.math("MULTIPLY", n.math("POWER", n.math("DIVIDE", d, 1.45), 3.0), .55)})
    n.link(n.add("ShaderNodeAddShader", {0: e.outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], sm.node_tree.nodes["Material Output"].inputs["Surface"])
    k = 64
    sh = st.mesh_obj("sheet", [(1.42 * math.cos(TAU * i / k), 1.42 * math.sin(TAU * i / k), 0) for i in range(k)], [tuple(range(k))], sm, False, ring)
    sh.visible_shadow = False
    dl = bpy.data.lights.new("scan", "POINT")
    dl.energy, dl.color, dl.shadow_soft_size = 55, cy, .3
    st.link(bpy.data.objects.new("scan", dl), ring).location = (0, -1.3, 0)
    for f in range(0, F + 2, 2):
        ring.location.z = 1.72 + 1.0 * math.cos(f / ctx.fps * 1.35)
        ring.keyframe_insert("location", index=2, frame=f)
    # letters
    lm = st.glow("letter", (.25, 1, .90), 5)
    pic = ctx.picture
    chars = "ΑΒΓΔΕΖΗΘΛΞΠΣΦΨΩΚΜΝΡΤ"
    for i in range(46):
        cu = bpy.data.curves.new("ltr", "FONT")
        cu.body, cu.size, cu.align_x, cu.extrude = chars[i % len(chars)], r.uniform(.09, .20), "CENTER", .004
        cu.materials.append(lm)
        o = st.link(bpy.data.objects.new("ltr", cu))
        o.visible_shadow = False
        x, z, y, ph, sp = r.uniform(-.75, .85), r.uniform(1.0, 2.4), -.42 - r.uniform(0, .5), r.uniform(0, 1), r.uniform(.16, .30)
        for f in range(0, F + 3, 3):
            u = (ph + f / ctx.fps * sp) % 1
            s = max(.001, min(1, u * 6, (1 - u) * 3)) if f / ctx.fps > .25 * T * (i % 3 > 0) else .001
            o.location = (x * (1 + 1.0 * u) + .08 * math.sin(u * 9 + i), y - .5 * u, z + 1.5 * u)
            o.rotation_euler = (math.pi / 2, .3 * math.sin(u * 5 + i), .4 * math.sin(u * 4 + i))
            if pic:  # never in front of the real scan: decoration must not look like evidence
                s *= max(.001, 1 - st.smooth((f - pic["from"] + 8) / 8) * (1 - st.smooth((f - pic["to"]) / 6)))
            o.scale = (s, s, s)
            for q in ("location", "rotation_euler", "scale"):
                o.keyframe_insert(q, frame=f)
        for fc in o.animation_data.action.fcurves:
            for a in fc.keyframe_points:
                a.interpolation = "LINEAR"


def deep_sky(ctx):
    """Behind the orrery: star pictures joined by lines, an asteroid belt, a comet, coloured dust clouds."""
    r = random.Random(ctx.seed)
    F, T = ctx.frames, ctx.frames / ctx.fps
    line, star = st.glow("cline", (.35, .60, 1), .8), st.glow("cstar", (.85, .93, 1), 12)
    dot = hide(ball("cstar", .10, star, seg=10))
    figs = [([(0, 0), (1.1, .5), (2.0, .2), (2.9, .9), (3.7, .5), (4.4, 1.6), (3.3, 2.0)], [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 3)]),
            ([(0, 0), (.5, 1.2), (1.6, 1.5), (2.4, .7), (2.1, -.5), (.9, -.8), (3.6, 1.2)], [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0), (3, 6)]),
            ([(0, 0), (.4, 1.5), (.9, 3.0), (2.0, 3.3), (1.7, 1.7), (1.5, .2), (.4, 1.5)], [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (1, 4)])]
    for (pts, ed), (x, z, s) in zip(figs, ((-7.6, 7.3, 1.25), (1.8, 8.6, 1.3), (4.4, 1.2, 1.0))):
        P = [Vector((x + a * s, 17, z + b * s)) for a, b in pts]
        for p in P:
            copy(dot, p, scale=r.uniform(.7, 1.3))
        for a, b in ed:
            st.tube("cline", [P[a], P[a].lerp(P[b], .5), P[b]], .018, line)
    rk = st.surface("belt", (.10, .075, .05), (.30, .23, .16), (.8, 1), 5, 1, 14)
    k = [hide(st.rock("rock", (1, .8, .7), rk, i, 3, .4)) for i in range(4)]
    belt = st.empty("belt")
    belt.rotation_euler = (math.radians(20), math.radians(9), 0)
    spin = st.empty("spin", parent=belt)
    for _ in range(420):
        a, d = r.uniform(0, TAU), r.gauss(4.55, .20)
        copy(r.choice(k), (d * math.cos(a), d * math.sin(a), r.gauss(0, .06)), (r.random() * 6, r.random() * 6, 0), r.uniform(.012, .055), spin)
    st.key(spin, "rotation_euler", 0, 0, 2)
    st.key(spin, "rotation_euler", F, .10 * T, 2)
    # comet
    co = st.empty("comet")
    ball("nucleus", .10, st.glow("nuc", (.80, .95, 1), 14), parent=co)
    tm, n, _ = st.material("tail")
    tm.surface_render_method = "BLENDED"
    s = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Generated"]})
    e = n.add("ShaderNodeEmission", {"Color": (.35, .70, 1, 1), "Strength": n.math("MULTIPLY", n.math("POWER", s.outputs[2], 2.4), .9)})
    n.link(n.add("ShaderNodeAddShader", {0: e.outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], tm.node_tree.nodes["Material Output"].inputs["Surface"])
    for w in (.10, .20, .34):
        t = st.lathe("tail", [(w * 1.6, -3.2), (w * 1.1, -1.6), (w * .5, -.3), (0, .06)], tm, 24, co)
        t.visible_shadow = False
    co.rotation_euler = (0, math.radians(-118), 0)
    for f in (0, F):
        st.key(co, "location", f, (3.6 - 4.4 * f / F, 7, 5.3 - 1.6 * f / F))
    for c, loc, w in (((.30, .08, .42), (-5, 24, 4), 9), ((.05, .22, .42), (7, 26, 9), 11), ((.40, .16, .06), (2, 25, -5), 8)):
        m, n, _ = st.material("neb")
        m.surface_render_method = "BLENDED"
        g = n.add("ShaderNodeTexCoord").outputs["Object"]
        rad = n.add("ShaderNodeVectorMath", {0: g}, operation="LENGTH").outputs["Value"]
        cloud = n.add("ShaderNodeTexNoise", {"Vector": g, "Scale": .32, "Detail": 9, "Roughness": .62, "Distortion": 1.2}).outputs[0]
        fall = n.add("ShaderNodeMapRange", {"Value": rad, "From Min": w * .15, "From Max": w * .95, "To Min": 1, "To Max": 0}).outputs[0]
        e = n.add("ShaderNodeEmission", {"Color": (*c, 1), "Strength": n.math("MULTIPLY", n.math("POWER", cloud, 2.6), n.math("MULTIPLY", fall, 1.7))})
        n.link(n.add("ShaderNodeAddShader", {0: e.outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
        st.mesh_obj("neb", [(-w, 0, -w), (w, 0, -w), (w, 0, w), (-w, 0, w)], [(0, 1, 2, 3)], m, False).location = loc


def open_sea(ctx):
    """Company at sea: gulls, leaping dolphins, islands, distant sails, a pennant and a swinging lantern."""
    r = random.Random(ctx.seed)
    F = ctx.frames
    cam = bpy.context.scene.camera
    bpy.context.scene.frame_set(F // 2)
    M, L, sy = cam.matrix_world.copy(), cam.data.lens, cam.data.shift_y

    def seen(u, v, dist=None):
        """The point shown at (u, v) of the picture, 0-1 from the top left: at a distance, or where it meets the water."""
        ray = M.to_3x3() @ Vector(((u - .5) * 36 / L * 9 / 16, (.5 - v + sy) * 36 / L, -1))
        return M.translation + ray * (dist if dist else -M.translation.z / min(-.001, ray.z))
    white, tip = st.surface("gull", (.62, .62, .62), (.86, .86, .85), (.7, .9), 6, .1), st.surface("gtip", (.03, .03, .035), (.07, .07, .075))
    for i, (x, y, z, s, v) in enumerate((*seen(u, v, k), s, w) for u, v, k, s, w in ((.86, .20, 11, .55, -.25), (.80, .33, 15, .6, -.22), (.97, .27, 17, .6, -.3), (.90, .40, 20, .6, .2), (.78, .11, 13, .5, .25), (1.05, .15, 12, .55, -.35))):
        g = st.empty("gull", (x, y, z))
        ball("gb", .10, white, parent=g, squash=1).scale = (2.2, .8, .75)
        ball("gh", .06, white, (.22, 0, .04), g)
        wings = []
        for sd in (-1, 1):
            w = st.empty("w", (0, sd * .05, .03), g)
            st.mesh_obj("wing", [(.09, 0, 0), (-.10, 0, 0), (.11, sd * .34, .05), (-.07, sd * .34, .05)], [(0, 1, 3, 2)], white, parent=w)
            q = st.empty("w2", (0, sd * .34, .05), w)
            st.mesh_obj("wingt", [(.11, 0, 0), (-.07, 0, 0), (-.02, sd * .38, -.02), (-.08, sd * .36, -.02)], [(0, 1, 3, 2)], white, parent=q)
            st.mesh_obj("wingp", [(.005, sd * .28, -.012), (-.075, sd * .26, -.012), (-.02, sd * .39, -.021), (-.08, sd * .37, -.021)], [(0, 1, 3, 2)], tip, parent=q)
            wings.append((w, q, sd))
        g.scale = (s * 1.6,) * 3
        for f in range(0, F + 2, 2):
            t = f / ctx.fps
            b = math.sin(t * 6.2 + i * 1.7) * (.35 + .65 * (math.sin(t * .8 + i) > -.2))
            for w, q, sd in wings:
                w.rotation_euler = (sd * (.12 + .50 * b), 0, 0)
                q.rotation_euler = (sd * (-.25 + .35 * math.sin(t * 6.2 + i * 1.7 - .8)), 0, 0)
                w.keyframe_insert("rotation_euler", frame=f)
                q.keyframe_insert("rotation_euler", frame=f)
            g.location = (x + v * t * 1.6, y - .2 * t, z + .12 * math.sin(t * 1.6 + i) + .03 * b)
            g.rotation_euler = (.15 * math.sin(t * .9 + i), 0, math.pi if v < 0 else .2)
            g.keyframe_insert("location", frame=f)
            g.keyframe_insert("rotation_euler", frame=f)
    # dolphins
    dm = st.surface("dolph", (.07, .10, .125), (.20, .25, .29), (.15, .3), 2, .05)
    prof = [(-1.0, .02), (-.86, .05), (-.6, .12), (-.25, .20), (.1, .235), (.42, .21), (.66, .15), (.74, .085), (.90, .06), (1.0, .02)]
    for i in range(3):
        d = st.empty("dolphin")
        seg, v, f = 20, [], []
        for j, (x, rr) in enumerate(prof):
            v += [(x, rr * .85 * math.cos(TAU * q / seg), rr * math.sin(TAU * q / seg) - .16 * x * x) for q in range(seg)]
            if j:
                f += [((j - 1) * seg + q, (j - 1) * seg + (q + 1) % seg, j * seg + (q + 1) % seg, j * seg + q) for q in range(seg)]
        st.mesh_obj("db", v, f, dm, parent=d)
        st.mesh_obj("fin", [(.12, .012, .20), (-.18, .012, .17), (-.20, 0, .42), (.12, -.012, .20), (-.18, -.012, .17)], [(0, 1, 2), (3, 2, 4), (0, 2, 3)], dm, False, d)
        for sd in (-1, 1):
            st.mesh_obj("fl", [(.35, sd * .15, -.06), (.12, sd * .15, -.08), (.05, sd * .42, -.22)], [(0, 1, 2)], dm, False, d)
            st.mesh_obj("fk", [(-.95, 0, -.15), (-1.18, sd * .30, -.20), (-1.02, sd * .05, -.17)], [(0, 1, 2)], dm, False, d)
        (x0, y0, _), ph, per = seen(1.12 - .27 * i, .93 + .02 * (i % 2)), .15 + .55 * i, 2.1
        for fr in range(0, F + 1):
            t = fr / ctx.fps
            u = ((t - ph) / per) % 1
            hop = math.floor((t - ph) / per)
            a = min(1, u / .62)
            d.location = (x0 - .9 * (t * .5) - 1.5 * (a - .5) + .15 * hop, y0, -.62 + 1.0 * math.sin(math.pi * a) if u < .62 else -2.2)
            d.rotation_euler = (0, .95 * (1 - 2 * a) * -1, math.pi + .25)
            d.keyframe_insert("location", frame=fr)
            d.keyframe_insert("rotation_euler", frame=fr)
        d.scale = (.50,) * 3
    # islands and other ships
    isl = st.surface("island", (.11, .085, .060), (.30, .23, .15), (.9, 1), .35, 1, 2.2, bump_dist=.4)
    grn = st.surface("isl2", (.05, .065, .028), (.15, .16, .075), (.9, 1), .4, 1, 2.5, bump_dist=.4)
    for i, (x, y, w, h) in enumerate((*seen(u, .5, k).xy, w, h) for u, k, w, h in ((.98, 62, 9, 7.5), (1.25, 80, 14, 11), (.72, 95, 11, 6), (.05, 80, 14, 8))):
        k = st.rock("island", (w, w * .5, h), isl if i % 2 == 0 else grn, i + 2, 6, .42)
        k.location = (x, y, -.6)
    house = st.surface("house", (.62, .55, .46), (.85, .79, .69), (.8, .95), 2, .1)
    for i in range(12):
        p = seen(r.uniform(.84, 1.02), .5, 56 + r.uniform(0, 1.2))
        st.box("house", (.8, .8, r.uniform(.7, 1.3)), (p.x, p.y, .8 + r.uniform(0, 1.6)), house, .02)
    cloth, hull = st.surface("farsail", (.50, .36, .24), (.80, .66, .48)), st.surface("farhull", (.05, .028, .016), (.13, .075, .04))
    for i, (x, y, s) in enumerate((*seen(u, .5, k).xy, s) for u, k, s in ((.90, 27, 1.0), (.76, 45, 1.15))):
        b = st.empty("far", (x, y, 0))
        b.scale = (s,) * 3
        st.rock("fh", (1.9, .5, .45), hull, 1, 4, .03, b).location = (0, 0, .25)
        st.tube("fm", [(0, 0, .3), (0, 0, 2), (0, 0, 3.7)], .05, hull, b)
        st.mesh_obj("fs", [(-1.3 + 2.6 * q / 8, -.10 - .42 * math.sin(math.pi * q / 8), z) for z in (1.0, 2.2, 3.4) for q in range(9)], [(j * 9 + q, j * 9 + q + 1, (j + 1) * 9 + q + 1, (j + 1) * 9 + q) for j in range(2) for q in range(8)], cloth, parent=b)
        for f in range(0, F + 6, 6):
            t = f / ctx.fps
            b.location = (x - .12 * t, y, .06 * math.sin(t * 1.1 + i))
            b.rotation_euler = (0, .035 * math.sin(t * .9 + i), 0)
            b.keyframe_insert("location", frame=f)
            b.keyframe_insert("rotation_euler", frame=f)
    # on board: lantern, coiled ropes, baskets of cargo
    sh, brass, rope = ctx.ship, st.bronze("lant", .15, 6), st.surface("coil", (.20, .14, .08), (.42, .32, .20), (.9, 1), 12, .8, 40)
    for x, y in ((.55, -1.3), (-.55, .55)):
        cu = [(x + (.17 + .02 * (q // 16)) * math.cos(q * TAU / 16), y + (.17 + .02 * (q // 16)) * math.sin(q * TAU / 16), .69 + .028 * q / 16) for q in range(80)]
        st.tube("coil", cu, .022, rope, sh)
    for x, y, s in ((.62, .5, .30), (.30, 1.0, .26), (-.62, 1.0, .28)):
        b = st.lathe("basket", [(0, 0), (s * .8, 0), (s, .22), (s * 1.05, .42), (s * .95, .42), (s * .8, .30), (0, .28)], rope, 32, sh)
        b.location = (x, y, .66)
    la = st.empty("lantern", (.42, -.35, 3.0), sh)
    st.tube("lr", [(0, 0, 0), (0, 0, -.12), (0, 0, -.25)], .008, brass, la)
    st.lathe("lcap", [(0, -.22), (.09, -.28), (.10, -.30), (.0, -.30)], brass, 20, la)
    st.lathe("lbase", [(0, -.56), (.09, -.56), (.09, -.52), (0, -.52)], brass, 20, la)
    for q in range(4):
        a = TAU * q / 4 + .4
        st.tube("lbar", [(.085 * math.cos(a), .085 * math.sin(a), -.30), (.085 * math.cos(a), .085 * math.sin(a), -.42), (.085 * math.cos(a), .085 * math.sin(a), -.54)], .007, brass, la)
    flame(ctx, (0, 0, -.51), .12, 22, la, 3)
    swing(la, ctx, .20, 1.7, .4, 0, 3)
    swing(la, ctx, .16, 1.35, 1.4, 1, 3)


WORLDS = {"mechanism_assembly": workshop, "shipwreck": reef, "gears_macro": engine_room, "eclipse": orbit_view, "temple": festival_night, "museum_artifact": gallery, "orrery": deep_sky, "ancient_ship": open_sea}


def dress(name, ctx):
    if name in WORLDS:
        WORLDS[name](ctx)


# ---------------------------------------------------------------- the real picture, as an object in the scene
def exhibit(ctx, pic, hero=None):
    """Hangs the real photograph in the set in a bronze frame. It swings in, drifts with the air, and lights Milo."""
    scn, cam = bpy.context.scene, bpy.context.scene.camera
    f0, f1 = pic["from"], pic["to"]
    scn.frame_set(min(ctx.frames - 1, (f0 + f1) // 2))
    M = cam.matrix_world.copy()
    d = cam.data
    dist = (hero - M.translation).length * .97 if hero else 5.0
    tall = 36.0 / d.lens * dist                              # height of the picture field at that distance
    wide = tall * scn.render.resolution_x / scn.render.resolution_y
    im = bpy.data.images.load(pic["file"])
    ratio = im.size[0] / im.size[1]
    w = min(.74 * wide, .285 * tall * ratio)
    h = w / ratio
    at = M @ Vector((0, (.5 - .290 + d.shift_y) * tall, -dist))
    root = st.empty("exhibit", at)
    root.rotation_mode = "XYZ"
    face = M.to_euler("XYZ")
    m = bpy.data.materials.new("photo")
    m.use_nodes = True
    n = st.Nodes(m.node_tree)
    t = n.add("ShaderNodeTexImage", {"Vector": n.add("ShaderNodeUVMap", uv_map="p").outputs[0]})
    t.image = im
    e = n.add("ShaderNodeEmission", {"Color": n.add("ShaderNodeGamma", {0: t.outputs[0], 1: 1.18}).outputs[0], "Strength": 1.15 / 2 ** scn.view_settings.exposure})
    n.link(e.outputs[0], next(q for q in m.node_tree.nodes if q.type == "OUTPUT_MATERIAL").inputs["Surface"])
    p = st.mesh_obj("photo", [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [(0, 1, 2, 3)], m, False, root)
    lay = p.data.uv_layers.new(name="p")
    for lp, uv in zip(lay.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp.uv = uv
    fr, b = st.bronze("frame", .12, 9 / w), .045 * w
    for x, y, sx, sy in ((0, h / 2 + b / 2, w + 2 * b, b), (0, -h / 2 - b / 2, w + 2 * b, b), (-w / 2 - b / 2, 0, b, h), (w / 2 + b / 2, 0, b, h)):
        st.box("fr", (sx, sy, .06 * w), (x, y, 0), fr, .010 * w, parent=root)
    st.box("bk", (w, h, .01 * w), (0, 0, -.02 * w), fr, 0, parent=root)
    # plaque
    pl = st.surface("plaque", (.012, .016, .020), (.022, .028, .034), (.4, .6), 5)
    pw, ph = max(.62 * w, .44 * wide), .040 * tall
    st.box("plaque", (pw, ph, .04 * w), (0, h / 2 + b + ph * .42, .02 * w), pl, .006 * w, parent=root)
    cu = bpy.data.curves.new("label", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = pic["label"], ph * .80, "CENTER", "CENTER"
    if pic.get("font"):
        cu.font = bpy.data.fonts.load(pic["font"])
    cu.materials.append(st.glow("label", (1, .60, .14), 1.5))
    tx = st.link(bpy.data.objects.new("label", cu), root)
    tx.location = (0, h / 2 + b + ph * .42, .043 * w)
    li = bpy.data.lights.new("photo", "AREA")
    li.shape, li.size, li.size_y, li.color = "RECTANGLE", w, h, (.85, .93, 1)
    lo = st.link(bpy.data.objects.new("photo", li), root)
    lo.location, lo.rotation_euler, lo.visible_camera, lo.visible_glossy = (0, 0, .05 * w), (-.55, 0, 0), False, False
    for o in (*root.children,):
        o.visible_shadow = False
    grow, gone = max(5, round(.42 * ctx.fps)), max(3, round(.24 * ctx.fps))
    for f in range(0, ctx.frames):
        q = st.smooth((f - f0) / grow) * (1 - st.smooth((f - f1 + gone) / gone))
        tt = f / ctx.fps
        s = max(.001, q * (1 + .06 * math.sin(math.pi * min(1, max(0, (f - f0) / (grow * 1.6))))))
        root.scale = (s, s, s)
        root.location = at + Vector((0, 0, tall * (.010 * math.sin(tt * 1.7) + .05 * (1 - q))))
        root.rotation_euler = (face.x + .035 * math.sin(tt * 1.3), face.y + .03 * math.sin(tt * .9) - .5 * (1 - q), face.z + .13 * math.sin(tt * .8 + 1) + 1.1 * (1 - q))
        li.energy = max(.001, pic.get("power", 9) * dist * w * q)
        for c in ("scale", "location", "rotation_euler"):
            root.keyframe_insert(c, frame=f)
        li.keyframe_insert("energy", frame=f)
    scn.frame_set(0)
