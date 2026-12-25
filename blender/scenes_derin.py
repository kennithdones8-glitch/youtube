"""Derinkuyu, the city under the houses. A cellar where the chickens keep vanishing, the whole city cut open like an ant farm, everyday life by lamplight, the rolling stone door, and the well that everybody used without knowing."""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

import dressing as dr
import scenes_centralia as ce
import scenes_falls as fa
import scenes_frog as fr
import scenes_ghost as gs
import scenes_hell as hl
import scenes_meat as me
import scenes_sky as sky
import scenes_sun as sun
import studio as st

TAU = math.tau
_get, _bump = fa._get, fa._bump


def _tuff(name="tuff", dark=(.120, .085, .062), light=(.385, .300, .220), picks=True):
    """Soft volcanic rock the colour of biscuit, scored all over by picks."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.3, "Detail": 10, "Roughness": .64}).outputs[0]
    lay = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (.5, .5, 4.5)}).outputs[0], "Scale": 1.4, "Detail": 7}).outputs[0]
    g = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Rotation": (.5, .7, .4), "Scale": (13, 5, 5)}).outputs[0], "Scale": 1, "Detail": 3, "Roughness": .5}).outputs[0]
    k = n.math("ADD", n.math("MULTIPLY", a, .55), n.math("MULTIPLY", lay, .45))
    col = n.ramp(k, [(.34, dark), (.52, tuple((p + q) / 2 for p, q in zip(dark, light))), (.66, light)])
    n.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .95
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", n.math("MULTIPLY", g, .55 if picks else .3), a), "Strength": .7, "Distance": .06}).outputs[0], b.inputs["Normal"])
    return m


def _grid(name, V, mask, mat):
    """Fast mesh from an (rows, cols, 3) array; mask picks the faces to keep."""
    J, I = V.shape[:2]
    idx = np.arange(J * I).reshape(J, I)
    q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    if mask is not None:
        q = q[mask[:-1, :-1].reshape(-1)]
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(J * I)
    mesh.vertices.foreach_set("co", V.reshape(-1).astype("f"))
    mesh.loops.add(len(q) * 4)
    mesh.loops.foreach_set("vertex_index", q.reshape(-1).astype("i"))
    mesh.polygons.add(len(q))
    mesh.polygons.foreach_set("loop_start", np.arange(len(q), dtype="i") * 4)
    mesh.update(calc_edges=True)
    mesh.shade_smooth()
    mesh.materials.append(mat)
    return st.link(bpy.data.objects.new(name, mesh))


def _waves(x, z, seed=1, n=26, lo=1.0, hi=22.0):
    """Cheap array noise: a sum of random waves."""
    r = random.Random(seed)
    o = np.zeros_like(x)
    for i in range(n):
        f = lo * (hi / lo) ** (i / n)
        a = r.uniform(0, TAU)
        o += np.sin(x * f * math.cos(a) + z * f * math.sin(a) + r.uniform(0, TAU)) / f ** .8
    return o * .30


def _villager(loc, yaw, i, k=.98, arms=((.5, .8), (.5, .8)), scarf=None):
    """Someone in a long tunic: scarf (women) or felt cap."""
    M = sun._folk()
    cols = (((.20, .055, .030), (.44, .150, .085)), ((.050, .070, .120), (.140, .190, .290)), ((.23, .150, .050), (.48, .340, .140)), ((.070, .100, .060), (.180, .240, .150)), ((.34, .28, .20), (.60, .52, .40)))
    cloth = _get("tunic%d" % (i % 5), *cols[i % 5], (.85, .97), 4, .5, 22)
    g, hh = sun._man(loc, yaw, cloth, cloth, M["skin"], M["hat"], k, arms)
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o)
    scarf = i % 2 == 0 if scarf is None else scarf
    if scarf:
        st.lathe("skirt", [(.20, 1.02), (.27, .7), (.33, .35), (.36, .06), (.33, .05), (0, .06)], cloth, 30, g)
        s = _get("scarf%d" % (i % 3), *(((.42, .36, .26), (.70, .63, .50)), ((.36, .060, .035), (.62, .155, .085)), ((.12, .16, .20), (.28, .36, .42)))[i % 3], (.85, .97), 4, .4, 24)
        o = dr.ball("shawl", .165, s, (0, .035, 1.745), g, 1.08, 24)
        st.lathe("shawlcape", [(.10, 1.62), (.19, 1.50), (.27, 1.36), (.25, 1.34), (0, 1.5)], s, 28, g)
    else:
        st.lathe("tunichem", [(.20, 1.02), (.25, .75), (.27, .52), (.24, .52), (0, .6)], cloth, 28, g)
        st.lathe("feltcap", [(.148, .02), (.145, .09), (.09, .165), (0, .18)], _get("feltcap%d" % (i % 2), *(((.10, .060, .035), (.25, .165, .105)), ((.26, .035, .022), (.48, .095, .060)))[i % 2], (.85, .97), 5, .5, 24), 26, g).location = (0, .0, 1.76)
        if i % 4 == 1:
            for q in range(9):
                dr.ball("beard", .042, _get("beardbrown", (.030, .018, .011), (.10, .062, .038), (.8, .95), 9, .7, 40), (-.08 + .02 * q, -.11 - .02 * math.sin(q), 1.63 - .03 * (q % 3)), g, 1, 10)
    return g


def _oillamp(ctx, loc, power=30, size=.10, seed=0, bowl=True):
    if bowl:
        clay = _get("lampclay", (.170, .070, .035), (.380, .180, .100), (.7, .9), 5, .4)
        st.lathe("lampbowl", [(0, 0), (.05, 0), (.095, .035), (.10, .06), (.085, .055), (0, .03)], clay, 24).location = loc
    dr.flame(ctx, (loc[0], loc[1], loc[2] + .06), size, power, None, seed)


def _pots(r, spots, mat=None):
    """Clay storage jars of all sizes. spots: (x, y, z, size)."""
    clay = mat or _get("jarclay", (.20, .085, .040), (.460, .235, .125), (.75, .95), 2.2, .5, 12)
    for i, (x, y, z, s) in enumerate(spots):
        w = r.uniform(.85, 1.15)
        prof = [(0, 0), (.16 * w, 0), (.30 * w, .16), (.36 * w, .40), (.30 * w, .66), (.15, .80), (.14, .88), (.19, .93), (.165, .94), (.115, .87), (0, .80)]
        o = st.lathe("storejar", [(a * s, b * s) for a, b in prof], clay, 34)
        o.location, o.rotation_euler = (x, y, z), (0, 0, r.uniform(0, 6))
        for t in (0, math.pi):
            if i % 2 == 0:
                c, q = math.cos(t), math.sin(t)
                st.tube("jarear", [(c * .15 * s, q * .15 * s, .80 * s), (c * .31 * s, q * .31 * s, .80 * s), (c * .33 * s, q * .33 * s, .60 * s)], .024 * s, clay, o)


def _chamber(X0, X1, Yb, H, holes=(), seed=2, rough=.10):
    """A room dug by hand: back wall with openings (cx, cz, w, h) and a softly vaulted roof meeting rounded sides. Openings are shallow niches unless deep."""
    m = _tuff()
    x, z = np.meshgrid(np.linspace(X0, X1, 420), np.linspace(-.1, H + 1.0, 260))
    y = Yb + rough * _waves(x, z, seed) - 1.3 * np.clip((z - H + 1.3) / 1.3, 0, 1) ** 2.2 - 1.0 * np.clip((np.abs(x - (X0 + X1) / 2) - (X1 - X0) / 2 + 1.0), 0, 1) ** 2 * 2
    for cx, cz, w, h, d in holes:
        top = cz + h - .45 * h * np.clip(np.abs(x - cx) / (w / 2), 0, 1.4) ** 2.6
        s = np.minimum(np.minimum(w / 2 - np.abs(x - cx), z - cz), top - z) + .010 * _waves(x, z, seed + 9, 14, 6, 30)
        y += d * np.clip(s / .06, 0, 1)
    _grid("backwall", np.stack([x, y, z], -1), None, m)
    u, v = np.meshgrid(np.linspace(X0, X1, 260), np.linspace(-6, Yb, 200))
    _grid("vault", np.stack([u, v, H + .55 - .030 * (u - (X0 + X1) / 2) ** 2 + .14 * _waves(u, v, seed + 4) - .8 * np.clip((v - Yb + 1.4) / 1.4, 0, 1) ** 2], -1), None, m)
    fl = _tuff("tufffloor", (.125, .090, .064), (.340, .265, .195), False)
    st.terrain("dirtfloor", 18, 300, lambda x, y: .035 * st.fbm(x, y, .9, 6, seed) * (1 - _bump(x, y, -1.1, -2.4, 1.2)), fl, ((X0 + X1) / 2, -.5))
    return m


def der_house(ctx):
    """A Turkish village house in 1963, the cellar being done up. show=chickens: hens file across the floor and vanish one by one into a crack in the wall. show=hole: the crack smashed open, dust in the air, the man with his lamp staring down a dark passage."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1963)
    st.world_color((.030, .024, .018), .6)
    hole = ctx.p.get("show", "chickens") == "hole"
    Y = 3.6
    # plastered stone wall with the opening
    x, z = np.meshgrid(np.linspace(-6, 9, 620), np.linspace(-.05, 6.2, 300))
    HX = 2.35
    n1 = _waves(x, z, 5, 26, 1.2, 26)
    if hole:
        s = 1 - np.sqrt(((x - HX) / 1.02) ** 2 + ((z - 1.35) / 1.52) ** 2) + .22 * n1
    else:
        s = (.17 - np.abs(x - HX - .16 * np.sin(z * 3.1) - .06 * np.sin(z * 9)) * np.clip(1.0 + z * .28, 1, 3) - np.clip(z - 1.0, 0, 9) * .16) * 2.2 + .05 * n1
    y = Y + .05 * _waves(x, z, 3) - .16 * np.clip(1 - np.abs(s) / .16, 0, 1) * (1 if hole else .3)
    wall = _get("oldplaster", (.34, .27, .18), (.62, .53, .39), (.88, .98), .9, .5, 9)
    mask = s < 0
    _grid("cellarwall", np.stack([x, y, z], -1), mask, wall)
    # thickness and passage behind
    P, K, v = 60, 46, []
    for j in range(K + 1):
        u = j / K
        for i in range(P):
            t = TAU * i / P
            w = (1.16 if hole else .62) * (1 + .08 * st.fbm(math.cos(t) * 2, math.sin(t) * 2 + u * 9, 1, 5, 4))
            v.append((HX + 1.02 * w * math.cos(t) - .55 * u * u, Y - .02 + 14 * u, max(-.02 - .16 * int(u * 16), 1.35 + 1.55 * w * math.sin(t) - 2.0 * u)))
    st.mesh_obj("passage", v, [(j * P + i, (j + 1) * P + i, (j + 1) * P + (i + 1) % P, j * P + (i + 1) % P) for j in range(K) for i in range(P)], _tuff(), True)
    st.box("floor", (18, 12, .1), (0, -1.5, -.05), _tuff("cellarfloor", (.17, .115, .075), (.40, .300, .205), False), 0)
    beam = gs._wood("oakdark", (.040, .022, .012), (.145, .084, .046))
    for i in range(6):
        st.tube("roofbeam", [(-7, 2.8 - 1.5 * i, 5.0), (1, 2.8 - 1.5 * i, 4.95), (10, 2.8 - 1.5 * i, 5.0)], .15, beam)
    st.box("ceiling", (18, 12, .1), (0, -1.5, 5.2), gs._planks("cellarceiling", (.050, .032, .020), (.150, .100, .062), .3), 0)
    # window with a shaft of daylight
    WX = -1.5
    st.box("daylight", (1.05, .06, .75), (WX, Y - .10, 3.7), st.glow("daywindow", (.80, .90, 1), 2.6), 0)
    for bx, bz, sx, sz in ((0, .42, 1.25, .11), (0, -.42, 1.35, .13), (-.57, 0, .11, .8), (.57, 0, .11, .8), (0, 0, .05, .75)):
        st.box("frame", (sx, .20, sz), (WX + bx, Y - .16, 3.7 + bz), beam, .01)
    q = st.light("SPOT", (WX - .3, Y - .3, 4.2), (.7, .2, 0), 900, (1, .90, .72), .12)
    q.data.spot_size, q.data.spot_blend, q.visible_camera = .62, .5, False
    # shelves, jars, tools, bricks, bucket, ladder
    st.box("shelf", (1.9, .34, .07), (-1.6, Y - .24, 2.35), beam, .01)
    _pots(r, [(-2.25, Y - .28, 2.39, .50), (-1.75, Y - .26, 2.39, .38), (-1.3, Y - .28, 2.39, .54), (-.95, Y - .26, 2.39, .34), (4.35, 2.7, 0, 1.25), (3.75, 2.95, 0, .85), (-.9, 3.1, 0, .9)])
    mud = dr.blocks("mudbrick", (.23, .13, .070), (.44, .29, .175), (.16, .12, .085), (1, 1, 1), .4, .02, (.9, .98))
    for i in range(14):
        st.box("brick", (.40, .20, .15), (3.55 + .43 * (i % 3) + .1 * (i // 6), 1.45 - .22 * ((i // 3) % 2), .08 + .155 * (i // 6)), mud, .015, (0, 0, r.uniform(-.06, .06)))
    steel = _get("toolsteel", (.13, .13, .135), (.34, .34, .35), (.35, .6), 7, .3, metallic=.85)
    o = st.lathe("bucket", [(0, 0), (.16, 0), (.22, .38), (.235, .39), (.215, .38), (.15, .03), (0, .03)], steel, 30)
    o.location = (.35, 2.6, 0)
    st.tube("bail", [(.13, 2.6, .38), (.2, 2.6, .60), (.35, 2.6, .68), (.5, 2.6, .60), (.57, 2.6, .38)], .010, steel)
    st.tube("shovel", [(.72, 3.3, 0), (.70, 3.40, .9), (.66, 3.50, 1.75)], .026, beam)
    # rubble
    for i in range(70 if hole else 16):
        s_ = r.uniform(.05, .20 if hole else .10)
        o = st.rock("rubble", (s_, s_ * .8, s_ * .7), wall if i % 2 else _tuff(), i % 12, 2, .3)
        o.location = (HX + r.gauss(0, .75 if hole else .3), Y - .2 - abs(r.gauss(0, .55 if hole else .18)), s_ * .35)
    if not hole:
        for i in range(4):                                    # hens walking into the crack
            t0, off = i * .27 + .02, r.uniform(-.1, .1)
            e = me._hen(ctx, (0, 0, 0), 0, 1.30, i, False)
            for f in range(0, F + 2, 2):
                u = f / F * .62 - t0 + .46
                a, b = Vector((-.55, .55, 0)), Vector((HX - .05, Y + .7, 0))
                u = max(-.35, u)
                p = a.lerp(b, u) + Vector((.45 * math.sin(max(0, min(1, u)) * math.pi), 0, 0))
                hop = .05 * abs(math.sin(f / fps * 7 + i))
                if u > 1:
                    p.z = -50
                e.location, e.rotation_euler = (p.x, p.y, (hop if p.z == 0 else -50)), (0, 0, math.atan2(b.x - a.x, -(b.y - a.y)) + .12 * math.sin(f / fps * 7 + i))
                e.keyframe_insert("location", frame=f)
                e.keyframe_insert("rotation_euler", frame=f)
        e = me._hen(ctx, (3.35, .7, 0), -1.0, 1.30, 7, True)
        for i in range(24):
            st.lathe("feather", [(0, 0), (.018, .03), (.012, .10), (0, .13)], _get("featherbuff", (.44, .25, .100), (.74, .52, .28), (.7, .9), 5, .3), 6).location = (HX + r.gauss(0, .6), Y - .3 - abs(r.gauss(0, .9)), .01)
            bpy.context.scene.collection.objects[-1].rotation_euler = (1.5, r.uniform(-.3, .3), r.uniform(0, 6))
        g = _villager((-.35, 2.75, 0), .95, 1, 1.02, ((1.9, 1.7), (.4, .6)), False)
        dr.swing(g, ctx, .06, 1.0, 0, 2)
    else:
        g = _villager((1.05, 2.35, 0), 2.35, 1, 1.02, ((1.7, .35), (.5, .8)), False)
        dr.swing(g, ctx, .05, .8, 0, 2)
        c = (1.72, 2.92, 1.45)
        st.lathe("lanternbase", [(0, 0), (.10, 0), (.11, .06), (.06, .09), (0, .09)], steel, 24).location = (c[0], c[1], c[2] - .22)
        st.lathe("lanternglass", [(.06, 0), (.09, .08), (.06, .20)], dr.glass("lampglass", (1, .96, .88), 1.2), 24).location = (c[0], c[1], c[2] - .13)
        st.lathe("lanterntop", [(.075, 0), (.05, .06), (0, .08)], steel, 24).location = (c[0], c[1], c[2] + .07)
        dr.flame(ctx, (c[0], c[1], c[2] - .11), .11, 34, None, 3)
        st.tube("lanternhandle", [(c[0] - .07, c[1], c[2] + .08), (c[0], c[1], c[2] + .24), (c[0] + .07, c[1], c[2] + .08)], .008, steel)
        q = st.light("POINT", (.9, 2.0, 1.9), (0, 0, 0), 26, (1, .70, .38), .1)
        q.visible_camera = q.visible_glossy = False
        st.tube("hammershaft", [(.45, 1.55, .04), (.90, 1.45, .05), (1.30, 1.35, .05)], .026, beam)
        st.box("hammerhead", (.16, .34, .16), (1.36, 1.34, .09), steel, .02, (0, 0, -.22))
        for yy, zz, p in ((9.5, 1.0, 9), (15.5, -.1, 26)):     # hint of light far down
            q = st.light("POINT", (HX - .1, yy, zz), (0, 0, 0), p, (1, .62, .28), .15)
            q.visible_camera = q.visible_glossy = False
        ce._steam(ctx, [(HX - .9, Y - .5, .2, .9), (HX + .9, Y - .5, .2, .9)], 6, .06, (.80, .66, .48), .35, 4.0, 3, .5, "plasterdust")
        e = me._hen(ctx, (3.3, .9, 0), 2.6, 1.30, 7, False)
        e = me._hen(ctx, (HX - .15, Y + .35, .0), .25, 1.25, 2, False)
    q = st.light("AREA", (HX - .6, -.6, 4.6), (HX, Y, 1.2), 130, (1, .82, .56), 1.6)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -4.6, 4.4), (-.2, .2, .8), 210, (1, .86, .64), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -3.6, 4.6), (1.6, 1.6, 1.4), 160, (.60, .74, 1), 2.8).visible_glossy = False
    st.motes(80, ((-3, 5), (-2, 3.4), (.3, 4.4)), .006, st.glow("dustgold", (1, .78, .45), 2.0), F, (.02, 0, .02), 5)
    st.camera((-.5, -7.6, 2.4), (.40, 1.5, 2.15), ctx.move, ctx.amount, F, 30, (1.8, 2.4, 1.3), 6)
    st.grade((.30, .22, .14), 9, 40, .16, .6, 1.0, .10)


def der_city(ctx):
    """The city cut open like an ant farm: ten floors of rooms, stairs and shafts under one small town, a lamp in every window of rock, hundreds of tiny people cooking, sleeping, herding, pressing wine, and a well running the whole way down."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(18)
    sky._daysky((.024, .050, .150), (1.0, .46, .22), .62, .45)
    CUT, TOP, L = 2.0, 6.05, 7
    X0, X1 = -5.2, 7.0
    dz = (TOP - .55) / L
    rooms, tunnels = [], []
    WELL, AIR = 1.12, (-1.9, 3.35)
    for j in range(L):                                        # floor plan, never crossing a shaft
        z = .30 + dz * j
        x = X0 + r.uniform(0, .4)
        while x < X1 - .3:
            w = r.choice((.62, .80, 1.0, 1.25, 1.6))
            if not any(x - .09 < s < x + w + .09 for s in (WELL, *AIR)):
                rooms.append((x + w / 2, z, w, dz * r.uniform(.66, .78), .55))
                gap = r.uniform(.10, .24)
                if r.random() < .55:
                    tunnels.append((x + w - .1, z + .02, x + w + gap + .1, z + .02, .115))
                x += w + gap
            else:
                x += .12
        for _ in range(3):                                    # sloping stairs to the floor above
            if j < L - 1:
                a = r.uniform(X0 + .5, X1 - .9)
                b = a + r.choice((-1, 1)) * r.uniform(.5, .8)
                if not any(min(a, b) - .12 < s < max(a, b) + .12 for s in (WELL, *AIR)):
                    tunnels.append((a, z + .10, b, z + dz + .10, .105))
    x, z = np.meshgrid(np.linspace(X0 - 1.5, X1 + 2, 1100), np.linspace(-.4, TOP, 700))
    top = lambda x: TOP + .10 * np.sin(x * .9) + .05 * np.sin(x * 2.3 + 1)
    z = -.4 + (z + .4) / (TOP + .4) * (top(x) + .4)
    n1 = _waves(x, z, 8, 26, 2, 40)
    s = np.full_like(x, -9.0)
    for cx, cz, w, h, d in rooms:
        t = cz + h - .42 * h * np.clip(np.abs(x - cx) / (w / 2), 0, 1.5) ** 3
        s = np.maximum(s, np.minimum(np.minimum(w / 2 - np.abs(x - cx), z - cz), t - z))
    for ax, az, bx, bz, w in tunnels:
        px, pz, L2 = bx - ax, bz - az, (bx - ax) ** 2 + (bz - az) ** 2
        u = np.clip(((x - ax) * px + (z - az) * pz) / L2, 0, 1)
        s = np.maximum(s, w - np.hypot(x - ax - u * px, (z - az - u * pz) * (.8 if abs(pz) < .01 else 1)))
    wells = np.minimum(.080 - np.abs(x - WELL), z - .02)
    for a in AIR:
        wells = np.maximum(wells, np.minimum(.048 - np.abs(x - a), z - (.35 + dz)))
    s = np.maximum(s, wells) + .010 * n1
    y = CUT + .10 * _waves(x, z, 3, 20, .8, 14) + .62 * np.clip(s / .020, 0, 1)
    _grid("citycut", np.stack([x, y, z], -1), None, _tuff("citytuff", (.105, .066, .042), (.300, .205, .130)))
    # ground in front, for the cat, and the town above
    st.terrain("ledge", 26, 260, lambda x, y: (.05 * st.fbm(x, y, 1.2, 6, 3)) * (1 - _bump(x, y, -1.1, -2.5, 1.4)) if y < CUT + .3 else -.6, _tuff("tufffloor", (.125, .090, .064), (.340, .265, .195), False), (0, -7))
    T = lambda x: TOP + .10 * math.sin(x * .9) + .05 * math.sin(x * 2.3 + 1)
    grass = _get("steppe", (.120, .095, .035), (.330, .270, .115), (.85, .98), 1.6, .8, 24)
    st.terrain("plateau", 44, 260, lambda x, y: T(x) + .10 * st.fbm(x, y, 1.6, 5, 4) * min(1, max(0, y - CUT) * 1.5) if y > CUT - .12 else T(x) - .02, grass, (0, CUT + 22 - .12))
    lamp = st.glow("roomlamp", (1, .62, .24), 9)
    clay = _get("jarclay", (.20, .085, .040), (.460, .235, .125), (.75, .95), 2.2, .5, 12)
    # people, cloned small
    kinds = [_villager((0, 0, -60), 0, i, 1, a, None) for i, a in enumerate((((.4, .6), (.4, .6)), ((1.5, .8), (.3, .5)), ((1.3, 1.2), (1.3, 1.2)), ((.3, .3), (2.4, .4)), ((.9, 1.3), (.9, 1.3)), ((.2, .3), (.2, .3))))]

    def clone(src, loc, yaw, k):
        e = st.empty("tiny", loc)
        e.rotation_euler, e.scale = (0, 0, yaw), (k,) * 3
        for o in src.children:
            c = o.copy()
            c.parent = e
            bpy.context.scene.collection.objects.link(c)
        return e
    beast = _ox((0, 0, -60), 0, 1.0)
    straw = _get("strawbed", (.30, .190, .050), (.66, .48, .18), (.85, .98), 6, .8, 26)
    jar = dr.hide(st.lathe("tinyjar", [(0, 0), (.04, 0), (.07, .05), (.075, .10), (.035, .16), (.045, .19), (0, .185)], clay, 14))
    shown = [q for q in rooms if -3.6 < q[0] < 5.0]
    for i, (cx, cz, w, h, d) in enumerate(shown):
        f_y = CUT + .30
        lit = r.random() < .86
        if lit:
            dr.ball("lampdot", .018, lamp, (cx + r.uniform(-.3, .3) * w, CUT + .54, cz + h * .66), None, 1.3, 8)
            q = st.light("POINT", (cx, CUT + .22, cz + h * .70), (0, 0, 0), 3.4 + 3.4 * w, (1, .66, .32), .06)
            q.visible_camera = q.visible_glossy = False
            q.data.keyframe_insert("energy", frame=0)
            e0 = q.data.energy
            for f in range(0, F + 5, 5):
                q.data.energy = e0 * (1 + .14 * math.sin(f / fps * 6 + i * 2))
                q.data.keyframe_insert("energy", frame=f)
        lev = round((cz - .30) / dz)
        n = max(1, int(w / .29))
        if lev == L - 1 or (lev == L - 2 and i % 3 == 0):      # animals live near the surface
            for q in range(max(1, int(w / .60))):
                e = clone(beast, (cx - w / 2 + .30 + .58 * q, f_y, cz), r.choice((1.3, -1.3)) + r.uniform(-.3, .3), .20)
                dr.swing(e, ctx, .05, .8, i + q, 2, 6)
            st.box("strawline", (w * .8, .3, .025), (cx, f_y, cz + .012), straw, .01)
            continue
        for q in range(n):
            px = cx + w * ((q + .5) / n - .5) * .82
            job = r.random()
            if job < .62:
                e = clone(kinds[r.randrange(6)], (px, f_y + r.uniform(-.12, .12), cz), r.uniform(-1.4, 1.4), .245 * r.choice((1, 1, .72)))
                dr.swing(e, ctx, .30, r.uniform(.7, 1.6), i + q, 2, 6)
            elif job < .88:
                for t in range(r.randint(1, 3)):
                    dr.copy(jar, (px + .07 * t - .05, f_y + .12, cz), (0, 0, 0), r.uniform(1.2, 2.0))
            else:
                st.box("pallet", (.24, .12, .035), (px, f_y, cz + .02), straw, .01)
    # walkers in the tunnels
    for i, (ax, az, bx, bz, w) in enumerate([t for t in tunnels if abs(t[3] - t[1]) > .1 and -3 < t[0] < 4.6][:18]):
        e = clone(kinds[i % 6], (ax, CUT + .25, az), 1.4 if bx > ax else -1.4, .19)
        sp, ph = r.uniform(.10, .2), r.random()
        for f in range(0, F + 3, 3):
            u = (f / fps * sp + ph) % 1
            e.location = (ax + (bx - ax) * u, CUT + .22, az + (bz - az) * u - .07 + .008 * abs(math.sin(f / fps * 9)))
            e.keyframe_insert("location", frame=f)
    # well: bucket on its rope, water at the bottom
    rope = _get("ropehemp", (.20, .14, .07), (.42, .32, .18), (.85, .97), 20, .4)
    B = st.lathe("pail", [(0, 0), (.040, 0), (.052, .08), (0, .08)], gs._wood("oakdark", (.040, .022, .012), (.145, .084, .046)), 14)
    R_ = st.box("wellrope", (.008, .008, 1), (0, 0, 0), rope, 0)
    for f in range(0, F + 2, 2):
        zb = .35 + (TOP - .3) * (.5 - .5 * math.cos(f / F * 2.6 + .5))
        B.location = (WELL, CUT + .22, zb)
        R_.location, R_.scale = (WELL, CUT + .22, (zb + TOP + .45) / 2), (1, 1, max(.01, TOP + .45 - zb))
        B.keyframe_insert("location", frame=f)
        R_.keyframe_insert("location", frame=f)
        R_.keyframe_insert("scale", frame=f)
    st.box("wellwater", (.16, .5, .14), (WELL, CUT + .30, .07), st.glow("wellblue", (.06, .30, .50), 1.0), 0)
    # town on top
    wall = _get("oldplaster", (.34, .27, .18), (.62, .53, .39), (.88, .98), .9, .5, 9)
    win = st.glow("windowlit", (1, .66, .30), 2.6)
    roof = _get("clayroof", (.22, .085, .040), (.44, .200, .110), (.8, .95), 3, .5, 16)
    for i in range(24):
        x_, y_ = -5.6 + .58 * i + r.uniform(-.1, .1), CUT + r.choice((.55, 1.3, 2.2))
        if abs(x_ - WELL) < .42 and y_ < CUT + 1:
            continue
        w, h = r.uniform(.42, .62), r.uniform(.34, .60)
        st.box("townhouse", (w, .5, h), (x_, y_ + .1, T(x_) + h / 2 - .02), wall, .01)
        if i % 3:
            st.mesh_obj("townroof", [(x_ - w / 2 - .03, y_ - .20, T(x_) + h - .02), (x_ + w / 2 + .03, y_ - .20, T(x_) + h - .02), (x_ + w / 2 + .03, y_ + .40, T(x_) + h - .02), (x_ - w / 2 - .03, y_ + .40, T(x_) + h - .02), (x_ - w / 2, y_ + .1, T(x_) + h + .17), (x_ + w / 2, y_ + .1, T(x_) + h + .17)], [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], roof, False)
        else:
            st.box("parapet", (w + .05, .55, .045), (x_, y_ + .1, T(x_) + h), wall, .005)
        for q in range(2):
            if r.random() < .7:
                st.box("townwindow", (.075, .02, .10), (x_ - w / 4 + q * w / 2, y_ - .16, T(x_) + h * .55), win, 0)
    st.lathe("wellhead", [(.13, 0), (.15, 0), (.15, .13), (.10, .13), (.10, 0)], wall, 20).location = (WELL, CUT + .24, T(WELL) - .02)
    wd = bpy.data.materials["oakdark"]
    for q in (-.17, .17):
        st.box("wellpost", (.03, .03, .42), (WELL + q, CUT + .24, T(WELL) + .2), wd, 0)
    st.tube("wellbar", [(WELL - .2, CUT + .24, T(WELL) + .39), (WELL, CUT + .24, T(WELL) + .39), (WELL + .2, CUT + .24, T(WELL) + .39)], .018, wd)
    clone(kinds[2], (WELL - .30, CUT + .30, T(WELL - .3)), 1.4, .19)
    for x_, y_, H, w in ((-3.8, 8, 2.6, 1.0), (4.9, 9, 3.0, 1.2), (6.6, 7.5, 2.2, .9), (-5.6, 10, 3.2, 1.2), (2.6, 13, 2.9, 1.2), (-1.4, 14, 2.5, 1.2), (.4, 16, 3.3, 1.3)):
        _chimney(r, (x_, y_, TOP - .1), H, w)
    st.light("SUN", (-7, -4, 5), (1, 3, 2), .55, (1, .66, .44), .05)
    st.light("AREA", (-3.4, -4.8, 4.8), (-.6, -1.4, .4), 120, (1, .84, .62), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (1.4, 1.4, 1.6), 130, (.54, .68, 1), 3).visible_glossy = False
    st.camera((-.5, -8.4, 3.2), (.55, 1.9, 3.65), ctx.move, ctx.amount, F, 27, (1.4, 2.0, 3.0), 9)
    st.grade((.60, .36, .30), 18, 90, .18, .7, 1.0, .06)


def _chimney(r, loc, H, w):
    """A fairy chimney: a leaning cone of pale tuff with a dark cap stone and a dug-out window or two."""
    e = st.empty("chimney", loc)
    ph = r.uniform(0, 9)
    A, K, v = 44, 40, []
    for j in range(K + 1):
        u = j / K
        q = w * ((1 - u) ** .75 * .92 + .17 + .10 * math.exp(-((u - .80) / .10) ** 2) - .14 * math.exp(-((u - .90) / .035) ** 2))
        for i in range(A):
            t = TAU * i / A
            k = q * (1 + .16 * st.fbm(math.cos(t) * 1.6 + ph, math.sin(t) * 1.6 + u * 2.4, 1, 5, 4) + .05 * math.sin(t * 9 + ph + u * 3) * (1 - u))
            v.append((k * math.cos(t) + .10 * w * math.sin(u * 2 + ph), k * math.sin(t), H * u * .86))
    st.mesh_obj("cone", v, [(j * A + i, j * A + (i + 1) % A, (j + 1) * A + (i + 1) % A, (j + 1) * A + i) for j in range(K) for i in range(A)], _tuff("chimneytuff", (.40, .285, .195), (.78, .620, .455), False), True, e)
    c = st.rock("capstone", (w * .36, w * .36, H * .085), _get("basaltcap", (.070, .050, .042), (.210, .160, .135), (.85, .97), 2, .8, 12), int(ph * 9), 4, .25, e)
    c.location = (.10 * w * math.sin(2 + ph), 0, H * .90)
    dark = _get("dughole", (.012, .008, .006), (.040, .028, .020), (.9, .98), 3, .3)
    for q in range(2):
        z = H * r.uniform(.18, .5)
        rad = w * ((1 - z / H / .86) ** .75 * .92 + .17)
        st.lathe("dugwindow", [(0, .03), (.075, .03), (.09, 0), (0, 0)], dark, 14, e)
        o = e.children[-1]
        o.location, o.rotation_euler, o.scale = (r.uniform(-.3, .3) * rad, -rad * .97, z), (math.pi / 2, 0, 0), (1, 1.5, 1)
    return e


def _ox(loc, yaw, k=1.0):
    """A stocky brown ox about 2 long and 1.3 tall, facing -y."""
    e = st.empty("ox", loc)
    e.rotation_euler, e.scale = (0, 0, yaw), (k,) * 3
    hide = _get("oxhide", (.085, .038, .018), (.250, .125, .062), (.75, .92), 1.8, .4, 26)
    P = [("e", (0, .25, .95), (.36, .78, .37), (0, 0, 0)), ("e", (0, -.42, 1.03), (.34, .40, .38), (0, 0, 0)), ("t", [(0, -.55, 1.12), (0, -.88, 1.20), (0, -1.05, 1.18)], (.27, .21, .16)), ("e", (0, -1.14, 1.10), (.155, .26, .17), (.55, 0, 0)), ("e", (0, -1.32, .96), (.115, .13, .10), (.4, 0, 0)), ("t", [(0, -.55, .85), (0, -.80, .82), (0, -.92, .95)], (.12, .10, .07))]
    for s in (-1, 1):
        P += [("t", [(s * .20, -.45, .85), (s * .20, -.44, .45), (s * .20, -.46, .06)], (.13, .080, .075)), ("t", [(s * .22, .82, .85), (s * .22, .92, .48), (s * .22, .84, .06)], (.17, .085, .075)), ("t", [(s * .13, -1.02, 1.22), (s * .32, -1.00, 1.20)], (.055, .035))]
    fr._blob("oxskin", P, hide, e, .036, 6)
    horn, pale = _get("oxhorn", (.38, .31, .20), (.66, .58, .42), (.4, .6), 5, .3), _get("oxmuzzle", (.34, .24, .19), (.56, .44, .36), (.6, .8), 5, .2)
    for s in (-1, 1):
        st.tube("horn", [(s * .10, -1.05, 1.30), (s * .27, -1.08, 1.36), (s * .32, -1.14, 1.54)], .034, horn, e, lambda u: 1.2 - .9 * u)
        dr.ball("oxeye", .026, _get("pupilblack", (.003, .003, .004), (.008, .008, .010), (.03, .06), 3, 0), (s * .135, -1.20, 1.18), e, 1, 12)
        st.lathe("hoof", [(0, 0), (.075, 0), (.065, .10), (0, .10)], _get("hoofwood", (.030, .016, .010), (.095, .055, .035), (.6, .8), 5, .4), 16, e).location = (s * .20, -.47, 0)
        st.lathe("hoof", [(0, 0), (.075, 0), (.065, .10), (0, .10)], bpy.data.materials["hoofwood"], 16, e).location = (s * .22, .83, 0)
    dr.ball("muzzle", .092, pale, (0, -1.40, .94), e, .8, 18)
    st.tube("oxtail", [(0, 1.0, 1.10), (0, 1.12, .75), (.04, 1.10, .42)], .026, hide, e)
    return e


def der_life(ctx):
    """Everyday life underground: a big chamber dug from rock, niches full of oil lamps, a woman baking flat bread at a glowing floor oven, a man treading grapes in a stone vat, children, jars, and an ox by the manger."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(20000)
    st.world_color((.028, .017, .010), .5)
    niches = [(-1.75, 2.1, .55, .60, .35), (.10, 2.45, .50, .60, .35), (3.6, 2.4, .50, .60, .35), (-.85, 1.25, .45, .50, .30), (1.55, 0, 1.25, 2.35, 2.4), (4.6, 0, 1.1, 1.9, 1.6), (-3.2, 0, 1.2, 2.0, 1.8), (2.75, 1.5, .42, .5, .3)]
    _chamber(-5.5, 7.5, 4.0, 4.5, niches, 6)
    for i, (x, z) in enumerate(((-1.75, 2.1), (.10, 2.45), (3.6, 2.4), (-.85, 1.25), (2.75, 1.5))):
        _oillamp(ctx, (x, 4.02, z + .02), 22, .13, i)
    for x, y, z, p in ((1.5, 5.6, 1.5, 24), (4.6, 5.0, 1.3, 16), (-3.2, 5.2, 1.3, 16)):
        q = st.light("POINT", (x, y, z), (0, 0, 0), p, (1, .60, .26), .15)
        q.visible_camera = q.visible_glossy = False
    # pillar
    A, K, v = 44, 30, []
    for j in range(K + 1):
        z = 4.9 * j / K
        for i in range(A):
            t = TAU * i / A
            w = .36 + .32 * abs(z / 2.45 - 1) ** 3 + .03 * st.fbm(math.cos(t) * 2, math.sin(t) * 2 + z, 1, 5, 3)
            v.append((4.05 + w * math.cos(t), 2.2 + w * math.sin(t), z))
    st.mesh_obj("pillar", v, [(j * A + i, j * A + (i + 1) % A, (j + 1) * A + (i + 1) % A, (j + 1) * A + i) for j in range(K) for i in range(A)], _tuff(), True)
    # tandoor: glowing hole in a clay rim
    TX, TY = .35, 1.55
    clay = _get("jarclay", (.20, .085, .040), (.460, .235, .125), (.75, .95), 2.2, .5, 12)
    st.lathe("tandoor", [(.62, 0), (.60, .16), (.50, .26), (.38, .27), (.34, .20), (.34, .06)], clay, 44).location = (TX, TY, 0)
    st.lathe("embers", [(0, .10), (.34, .10)], ce._burncoal("tandoorcoal", 1.0), 34).location = (TX, TY, 0)
    hl._glowlamp(ctx, (TX, TY, .42), 34, .3, 2, (1, .42, .12), .15)
    dr.embers(ctx, (TX, TY, .3), 30, 4)
    ce._steam(ctx, [(TX, TY, .5, .5)], 6, .10, (.70, .60, .50), 2.0, 3.6, 5, .2, "ovensmoke")
    bread = _get("flatbread", (.42, .24, .090), (.76, .53, .26), (.75, .92), 5, .6, 14)
    for i in range(5):
        o = st.lathe("lavash", [(0, .012), (.20, .016), (.225, .006), (.20, 0), (0, 0)], bread, 26)
        o.location, o.rotation_euler = (TX + .92 + r.uniform(-.03, .03), TY + .05, .16 + .024 * i), (r.uniform(-.06, .06), r.uniform(-.06, .06), 0)
    st.lathe("breadboard", [(0, 0), (.32, 0), (.32, .05), (0, .05)], gs._wood("oakdark", (.040, .022, .012), (.145, .084, .046)), 30).location = (TX + .92, TY + .05, .10)
    g = _villager((TX - .55, TY + .62, 0), 1.05, 0, .98, ((1.2, .5), (1.0, .7)), True)
    g.rotation_euler = (.22, 0, 1.05)
    dr.swing(g, ctx, .10, 1.3, 0, 2)
    # wine: vat with a man treading
    VX, VY = 2.55, 2.45
    st.lathe("vat", [(.80, 0), (.84, .55), (.80, .60), (.70, .58), (.68, .30), (0, .30)], _tuff("vattuff", (.25, .165, .105), (.55, .41, .28)), 40).location = (VX, VY, 0)
    grape = _get("grape", (.040, .008, .030), (.150, .030, .085), (.12, .3), 4, .1)
    st.lathe("must", [(0, .44), (.69, .42)], grape, 30).location = (VX, VY, 0)
    gb = dr.hide(dr.ball("grapeball", .045, grape, (0, 0, 0), None, 1, 10))
    for i in range(170):
        a, q = r.uniform(0, TAU), .66 * r.random() ** .5
        dr.copy(gb, (VX + q * math.cos(a), VY + q * math.sin(a), .45 + r.uniform(0, .05)), (0, 0, 0), r.uniform(.8, 1.2))
    g = _villager((VX, VY, .40), .25, 1, .98, ((.9, .9), (1.6, .5)), False)
    for f in range(0, F + 2, 2):
        t = f / fps
        g.location.z = .40 + .09 * abs(math.sin(t * 3.4))
        g.rotation_euler = (0, .07 * math.sin(t * 3.4), .25 + .25 * math.sin(t * .8))
        g.keyframe_insert("location", frame=f)
        g.keyframe_insert("rotation_euler", frame=f)
    st.tube("spout", [(VX - .3, VY - .72, .36), (VX - .34, VY - .95, .30), (VX - .36, VY - 1.05, .24)], .06, _tuff("vattuff"), None)
    st.tube("winestream", [(VX - .36, VY - 1.06, .26), (VX - .37, VY - 1.12, .16), (VX - .37, VY - 1.13, .04)], .016, grape)
    st.lathe("winebowl", [(0, 0), (.13, 0), (.22, .10), (.23, .13), (.20, .11), (0, .05)], clay, 30).location = (VX - .37, VY - 1.13, 0)
    # jars, sacks, children, ox
    _pots(r, [(-1.35, 3.45, 0, 1.20), (-.75, 3.5, 0, 1.0), (-1.95, 3.3, 0, .9), (3.35, 1.2, 0, .85), (3.75, 1.05, 0, .6), (-.4, 3.2, 0, .55), (.35, 3.5, 0, 1.1)])
    for i, (x, y) in enumerate(((1.35, .55), (1.80, .75))):
        g = _villager((x, y, 0), (-1.2, 1.3)[i], i * 3 + 2, .60, ((1.3, .8), (1.3, .8)), i == 0)
        dr.swing(g, ctx, .22, 2.2, i * 2, 2)
        for f in range(0, F + 3, 3):
            g.location.z = .10 * abs(math.sin(f / fps * 3.1 + i * 1.6))
            g.keyframe_insert("location", index=2, frame=f)
    ox = _ox((4.75, 2.9, 0), -.95, 1.10)
    dr.swing(ox, ctx, .035, .7, 0, 2)
    hay = _get("strawbed", (.30, .190, .050), (.66, .48, .18), (.85, .98), 6, .8, 26)
    for i in range(46):
        x, y = 4.3 + r.gauss(0, .5), 1.9 + r.gauss(0, .35)
        o = dr.tuft("hay%d" % i, hay, 14, .20, .10, i) if i < 4 else None
        if o:
            o.location = (x, y, 0)
            base = o
        else:
            dr.copy(base, (x, y, 0), (r.uniform(-.9, .9), r.uniform(-.9, .9), r.uniform(0, 6)), r.uniform(.7, 1.3))
    q = st.light("AREA", (1.2, -.6, 4.3), (1.6, 2.0, .5), 70, (1, .84, .62), .7)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -4.4, 3.9), (-.6, -1.2, .7), 120, (1, .82, .58), 1.6).visible_glossy = False
    st.light("AREA", (4.6, -3.6, 4.0), (1.6, 1.6, 1.0), 170, (.50, .66, 1), 2.4).visible_glossy = False
    st.motes(80, ((-3, 5), (-2, 3.6), (.3, 4)), .006, st.glow("dustgold", (1, .78, .45), 2.0), F, (.02, 0, .03), 5)
    st.camera((-.5, -7.4, 2.5), (.50, 1.6, 2.05), ctx.move, ctx.amount, F, 29, (1.5, 1.9, 1.2), 6)
    st.grade((.10, .06, .035), 9, 40, .10, .5, 1.1, .04)


def der_door(ctx):
    """War outside: a half-ton wheel of stone rolls across a low tunnel while two men heave at it. Torches gutter; through the little hole in its middle comes the light of enemies. A guard waits with a spear."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(500)
    st.world_color((.022, .014, .010), .5)
    DX, DW, DH = 1.75, 1.55, 2.45
    _chamber(-5.5, 7.5, 3.4, 4.1, [(DX, 0, DW, DH, 6.0), (-1.7, 1.7, .6, .7, .35)], 12)
    # corridor beyond, with raiders' torchlight
    m = _tuff()
    P, K, v = 50, 30, []
    for j in range(K + 1):
        u = j / K
        for i in range(P):
            t = TAU * i / P
            w = 1 + .10 * st.fbm(math.cos(t) * 2, math.sin(t) * 2 + u * 7, 1, 5, 5)
            v.append((DX + .92 * w * math.cos(t) + .8 * u * u, 3.5 + 7 * u, max(0, 1.15 + 1.35 * w * math.sin(t))))
    st.mesh_obj("corridor", v, [(j * P + i, (j + 1) * P + i, (j + 1) * P + (i + 1) % P, j * P + (i + 1) % P) for j in range(K) for i in range(P)], m, True)
    for i, (x, y) in enumerate(((1.7, 5.4), (2.05, 6.6), (1.55, 7.6))):
        g = _villager((x, y, 0), .05, 3 + i, .95, ((2.3, .5), (.4, .5)), False)
        dr.swing(g, ctx, .10, 2.0, i, 2)
        st.tube("torchstick", [(x - .22, y - .35, 1.3), (x - .22, y - .38, 1.6), (x - .22, y - .40, 1.85)], .022, gs._wood("oakdark", (.040, .022, .012), (.145, .084, .046)))
        dr.flame(ctx, (x - .22, y - .40, 1.85), .26, 90, None, 20 + i)
    # the millstone door in its slot
    R = 1.38
    prof = [(.155, -.17), (R - .06, -.17), (R, -.11), (R, .11), (R - .06, .17), (.155, .17), (.155, -.17)]
    stone = _tuff("doorstone", (.17, .145, .125), (.44, .395, .345))
    W = st.empty("wheeldoor", (0, 2.86, R))
    D = st.lathe("millstone", prof, stone, 96, W)
    D.rotation_euler = (math.pi / 2, 0, 0)
    for v_ in D.data.vertices:
        c = v_.co
        q = 1 + .018 * st.fbm(c.x * 2, c.y * 2, 1, 5, 7)
        v_.co = (c.x * q, c.y * q, c.z + .025 * st.fbm(c.x * 3, c.y * 3, 1, 5, 3))
    for i in range(11):                                       # scratches and chips so the rolling shows
        a, q = r.uniform(0, TAU), r.uniform(.45, 1.15)
        s = r.uniform(.05, .12)
        o = st.rock("chip", (s, .05, s), _tuff("doorchip", (.12, .10, .085), (.30, .265, .23)), i, 2, .3, W)
        o.location = (q * math.cos(a), -.17, q * math.sin(a))
    x0, x1 = DX + 2.75, DX + .02
    for f in range(0, F + 1):
        u = st.smooth(min(1, f / F / .72))
        x = x0 + (x1 - x0) * u
        W.location.x = x
        W.location.z = R + .01 * math.sin(x * 14) * (1 if u < 1 else 0)
        W.rotation_euler = (0, (x - x0) / R, 0)
        W.keyframe_insert("location", frame=f)
        W.keyframe_insert("rotation_euler", frame=f)
    st.box("slot", (6.2, .20, .16), (DX + 1.6, 2.54, .05), m, .05)
    for i in range(2):
        g = _villager((0, 0, 0), 0, 1 + i * 2, 1.0, ((1.55, .25), (1.45, .35)), False)
        for f in range(0, F + 2, 2):
            u = st.smooth(min(1, f / F / .72))
            x = x0 + (x1 - x0) * u + 1.60 + .40 * i
            st_ = abs(math.sin(f / fps * 5 + i * 1.5)) * (1 if u < .99 else 0)
            g.location = (x, 2.30 - .22 * i, .04 * st_)
            g.rotation_euler = (.30 if u < .99 else .08, 0, -math.pi / 2 - .15)
            g.keyframe_insert("location", frame=f)
            g.keyframe_insert("rotation_euler", frame=f)
    # guard with a spear, family behind
    g = _villager((.25, 2.15, 0), 1.9, 5, 1.02, ((1.3, .9), (1.0, 1.2)), False)
    dr.swing(g, ctx, .07, 1.0, 1, 2)
    st.tube("spear", [(-.35, 1.75, 1.05), (.55, 1.95, 1.22), (1.45, 2.2, 1.40)], .022, bpy.data.materials["oakdark"])
    o = st.lathe("spearhead", [(0, 0), (.05, .06), (.035, .16), (0, .30)], _get("toolsteel", (.13, .13, .135), (.34, .34, .35), (.35, .6), 7, .3, metallic=.85), 6)
    o.location = (1.45, 2.2, 1.40)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((.90, .25, .18)).to_track_quat("Z", "Y")
    ce._steam(ctx, [(DX + .4, 2.5, .15, .7), (DX + 1.5, 2.5, .15, .8), (DX - .5, 2.5, .15, .6)], 8, .15, (.66, .52, .36), .30, 3.6, 3, .5, "rolldust")
    _oillamp(ctx, (-1.7, 3.45, 1.72), 24, .15, 3)
    for i, (x, y, z) in enumerate(((-.35, 3.05, 2.35), (4.9, 2.6, 2.4))):    # wall torches
        st.tube("wallbracket", [(x, y + .25, z - .3), (x, y + .05, z - .15), (x, y, z)], .030, bpy.data.materials["toolsteel"])
        dr.flame(ctx, (x, y, z), .30, 60, None, 9 + i)
    _pots(r, [(-1.4, 2.85, 0, 1.0), (-2.0, 2.7, 0, .8), (-1.0, 2.7, 0, .6)])
    q = st.light("AREA", (1.0, -.8, 3.9), (DX, 2.6, 1.0), 95, (1, .84, .64), .8)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -4.4, 3.7), (-.6, -1.2, .7), 120, (1, .82, .58), 1.6).visible_glossy = False
    st.light("AREA", (4.6, -3.6, 3.8), (1.6, 1.6, 1.0), 120, (.52, .66, 1), 2.4).visible_glossy = False
    st.motes(80, ((-3, 5), (-2, 3.2), (.2, 3.8)), .007, st.glow("dustgold", (1, .78, .45), 2.0), F, (.03, 0, .02), 5)
    st.camera((-.5, -7.4, 2.2), (.50, 1.6, 1.95), ctx.move, ctx.amount, F, 30, (1.7, 2.6, 1.3), 6)
    st.grade((.10, .06, .035), 9, 40, .12, .5, 1.1, .06)


def der_valley(ctx):
    """Cappadocia at sunrise: a valley of fairy chimneys, hot air balloons drifting over, a village well where two women wind up a bucket, never guessing what it passed on the way. show=balloons: today. show=old: before the city was found, an empty sky."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(280)
    sky._daysky((.080, .170, .420), (1.0, .66, .40), .95, .55)
    earth = _tuff("valleyearth", (.33, .225, .140), (.66, .500, .345), False)
    h = lambda x, y: (.12 * st.fbm(x, y, 1.8, 6, 5)) * (1 - _bump(x, y, -1.1, -2.5, 1.5)) - 1.9 * st.smooth((y - 6) / 8) + 2.6 * st.smooth((y - 26) / 16) + .55 * st.fbm(x, y, 5, 5, 8) * st.smooth((y - 5) / 6)
    st.terrain("valley", 90, 420, h, earth, (0, 38))
    for x, y, H, w in ((-5.2, 9.5, 4.6, 1.35), (-3.4, 12, 5.4, 1.5), (6.8, 10.5, 5.2, 1.6), (4.4, 14, 5.0, 1.5), (-7.8, 15, 6.4, 1.9), (9.2, 16, 6.6, 1.9), (1.4, 17, 5.2, 1.6), (-1.6, 18, 6.0, 1.7), (-5, 21, 6.6, 1.9), (5.8, 21, 7.0, 2.0), (11.5, 23, 7.0, 2.1), (-10.5, 23, 7.2, 2.1), (2.4, 25, 7.2, 2.1), (-1.8, 27, 7.0, 2.0)):
        _chimney(r, (x, y, h(x, y) - .2), H, w)
    # balloons
    cols = (((.52, .040, .025), (.92, .60, .10)), ((.04, .16, .42), (.86, .84, .76)), ((.70, .24, .03), (.90, .82, .62)), ((.05, .30, .20), (.92, .72, .14)), ((.36, .05, .22), (.94, .56, .20)))
    for i, (x, y, z, s) in enumerate(((3.6, 15, 7.6, 1.35), (-2.6, 22, 9.4, 1.3), (.8, 30, 8.0, 1.3), (7.2, 28, 11.6, 1.4), (-7.6, 30, 12.6, 1.5), (3.0, 42, 13.2, 1.5), (-3.4, 46, 9.6, 1.4), (10, 44, 8.6, 1.4)) if ctx.p.get("show", "balloons") != "old" else ()):
        B = st.empty("balloon", (x, y, z), None)
        B.scale = (s,) * 3
        A, K, v = 48, 26, []
        for j in range(K + 1):
            u = j / K
            t = math.pi * (.06 + .94 * u)
            w = math.sin(t)
            zz = -math.cos(t) * 1.08 if u > .45 else -math.cos(t) * 1.42
            w = max(.16, w * (1 if u > .45 else (.55 + .45 * (u / .45) ** .6)))
            for q in range(A):
                a = TAU * q / A
                g_ = 1 - .035 * abs(math.sin(a * 8))
                v.append((w * g_ * math.cos(a), w * g_ * math.sin(a), zz))
        ob = st.mesh_obj("envelope", v, [(j * A + q, j * A + (q + 1) % A, (j + 1) * A + (q + 1) % A, (j + 1) * A + q) for j in range(K) for q in range(A)], None, True, B)
        for c in cols[i % 5]:
            nm = "balloon%.2f%.2f%.2f" % c
            ob.data.materials.append(_get(nm, tuple(q * .8 for q in c), c, (.5, .7), 2, .1))
        for f_ in ob.data.polygons:
            j, q = divmod(f_.index, A)
            f_.material_index = int(((q // 3) + (0 if i % 2 else j // 5)) % 2)
        wick = _get("basketwick", (.16, .085, .035), (.38, .230, .110), (.85, .97), 12, .6)
        st.box("basket", (.30, .30, .22), (0, 0, -1.95), wick, .03, parent=B)
        for q in range(4):
            sx, sy = (-1, 1)[q % 2] * .13, (-1, 1)[q // 2] * .13
            st.tube("basketline", [(sx, sy, -1.85), (sx * 1.1, sy * 1.1, -1.6), (sx * 1.2, sy * 1.2, -1.38)], .008, wick, B)
        fl = dr.ball("burner", .07, st.glow("burnerglow", (1, .50, .14), 14), (0, 0, -1.55), B, 1.8, 12)
        for f in range(0, F + 4, 4):
            t = f / fps
            B.location = (x + .16 * t, y, z + .10 * math.sin(t * .5 + i) + .05 * t)
            on = math.sin(t * 1.1 + i * 1.7) > .25
            fl.scale = (1, 1, 1) if on else (.01,) * 3
            B.keyframe_insert("location", frame=f)
            fl.keyframe_insert("scale", frame=f)
    # the well and two women
    X, Y = 1.55, 1.25
    stone = _tuff("wellstone", (.24, .185, .140), (.54, .450, .355))
    for j in range(4):
        for i in range(12):
            a = TAU * (i + .5 * (j % 2)) / 12
            o = st.box("wellblock", (.40, .24, .19), (X + .72 * math.cos(a), Y + .72 * math.sin(a), h(X, Y) + .09 + .195 * j), stone, .035, (0, 0, a + math.pi / 2))
    st.lathe("wellrim", [(.56, 0), (.90, 0), (.92, .09), (.58, .10), (.56, 0)], stone, 40).location = (X, Y, h(X, Y) + .78)
    st.lathe("welldark", [(0, 0), (.60, 0)], _get("dughole", (.012, .008, .006), (.040, .028, .020), (.9, .98), 3, .3), 30).location = (X, Y, h(X, Y) + .45)
    wood = gs._wood("wellwood", (.110, .066, .034), (.310, .205, .115))
    for s in (-1, 1):
        st.box("wellpost", (.12, .12, 1.9), (X + .86 * s, Y, h(X, Y) + 1.0), wood, .015)
    ax = st.empty("windlass", (X, Y, h(X, Y) + 1.72))
    st.tube("axle", [(-1.05, 0, 0), (0, 0, 0), (1.0, 0, 0)], .075, wood, ax)
    st.tube("crank", [(-1.05, 0, 0), (-1.08, .30, 0), (-1.28, .32, 0)], .024, _get("toolsteel", (.13, .13, .135), (.34, .34, .35), (.35, .6), 7, .3, metallic=.85), ax)
    rope = _get("ropehemp", (.20, .14, .07), (.42, .32, .18), (.85, .97), 20, .4)
    for i in range(9):
        st.lathe("coil", [(.080, -.02), (.10, 0), (.080, .02)], rope, 20, ax).rotation_euler = (0, math.pi / 2, 0)
        ax.children[-1].location = (-.18 + .045 * i, 0, 0)
    B = st.lathe("wellpail", [(0, 0), (.15, 0), (.19, .30), (.205, .31), (.18, .30), (.14, .03), (0, .03)], wood, 26)
    R_ = st.box("wellrope", (.026, .026, 1), (0, 0, 0), rope, 0)
    z1 = h(X, Y) + 1.66
    for f in range(0, F + 2, 2):
        u = st.smooth(f / F / .8)
        zb = h(X, Y) + .15 + .82 * u
        B.location = (X, Y - .08, zb)
        R_.location, R_.scale = (X, Y - .08, (zb + .30 + z1) / 2), (1, 1, z1 - zb - .30)
        ax.rotation_euler = (f / fps * 2.6 if u < 1 else F * .8 / fps * 2.6, 0, 0)
        for o in (B, R_, ax):
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    st.box("wellroofbar", (2.0, .10, .10), (X, Y, h(X, Y) + 1.98), wood, .01)
    g = _villager((X - 1.35, Y + .35, h(X - 1.35, Y + .35)), 1.55, 0, 1.02, ((1.5, .6), (1.4, .7)), True)
    dr.swing(g, ctx, .08, 2.6, 0, 0, 2)
    g = _villager((X + 1.45, Y - .05, h(X + 1.45, Y)), -1.1, 4, 1.02, ((.7, 1.2), (.7, 1.2)), True)
    dr.swing(g, ctx, .07, .9, 2, 2)
    _pots(r, [(X + .95, Y - .75, h(X + .95, Y - .75), .75), (X + 1.35, Y - .85, h(X + 1.35, Y - .85), .60), (X - .95, Y - .65, h(X - .95, Y - .65), .60)])
    tf = [dr.tuft("steppegrass%d" % i, _get("drygrass", (.170, .125, .035), (.44, .350, .130), (.7, .9), 5, .3), 24, .26, .13, i) for i in range(3)]
    for i in range(220):
        x, y = r.uniform(-5, 7), r.uniform(-3.5, 7)
        if math.hypot(x + 1.1, y + 2.4) < .7 or math.hypot(x - X, y - Y) < 1.05:
            continue
        dr.copy(tf[i % 3], (x, y, h(x, y) - .02), (0, 0, r.uniform(0, 6)), r.uniform(.6, 1.3))
    for o in tf:
        dr.hide(o)
    for i in range(3):
        x, y = (-.2, .85, 3.3)[i], (.2, -.35, .1)[i]
        me._hen(ctx, (x, y, h(x, y)), r.uniform(-2, 2), 1.0, i + 3, True)
    st.light("SUN", (-7, 3, 3.6), (1, 4, 1), 3.6, (1, .70, .42), .02)
    st.light("AREA", (-3.4, -4.8, 4.8), (.2, .2, .8), 330, (1, .86, .66), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.4, 5.0), (1.5, 1.2, 1), 250, (.60, .76, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.5), (.40, 1.7, 2.75), ctx.move, ctx.amount, F, 28, (1.4, 1.2, 1.3), 7)
    st.grade((.96, .70, .50), 16, 75, .30, .55, 1.0, .02)


ALL = (der_house, der_city, der_life, der_door, der_valley)
WARM = ((1, .84, .62), (.54, .68, 1), .9)
_S = dict(at=(-1.15, -2.4, None), scale=.80, yaw=28, outfit="none", calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=WARM)
_I = dict(_S, at=(-1.15, -2.2, 0), front=dict(at=(-.85, -2.8, 0), yaw=0))
SETS = {
    "der_house": dict(_I, hero=(1.8, 2.4, 1.2), look=(1.9, 2.4, 1.6), act="lean_in", cam=((-.5, -7.6, 2.4), (.40, 1.5, 2.15), 30)),
    "der_city": dict(_S, hero=(1.4, 2.0, 3.2), look=(1.5, 2.0, 4.0), act="amazed", cam=((-.5, -8.4, 3.2), (.55, 1.9, 3.65), 27)),
    "der_life": dict(_I, hero=(1.5, 1.9, 1.2), look=(1.6, 1.9, 1.7), act="point", cam=((-.5, -7.4, 2.5), (.50, 1.6, 2.05), 29)),
    "der_door": dict(_I, hero=(1.7, 2.6, 1.3), look=(2.0, 2.6, 1.7), act="brace", cam=((-.5, -7.4, 2.2), (.50, 1.6, 1.95), 30)),
    "der_valley": dict(_S, hero=(1.4, 1.2, 1.3), look=(1.8, 3.0, 3.0), act="amazed", cam=((-.5, -8.0, 2.5), (.40, 1.7, 2.75), 28), light=((1, .84, .62), (.60, .76, 1), 1.0)),
}
