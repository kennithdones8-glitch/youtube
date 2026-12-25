"""Blood Falls: the red cascade on Taylor Glacier, the crack that feeds it, the sealed lake beneath, what lives there, the melting probe, and Europa."""
import math
import random

import bpy
from mathutils import Vector, noise

import dressing as dr
import scenes_sky as sky
import scenes_sun as sun
import studio as st

TAU = math.tau


def _snow(name="snow", dirt=.0):
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .8, "Detail": 9, "Roughness": .62}).outputs[0]
    f = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 34, "Detail": 3}).outputs[0]
    n.link(n.ramp(a, [(.35, (.42 - dirt, .50 - dirt, .62 - dirt)), (.62, (.80 - dirt, .84 - dirt, .90 - dirt))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .72
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", a, n.math("MULTIPLY", f, .14)), "Strength": .55, "Distance": .12}).outputs[0], b.inputs["Normal"])
    return m


def _ice(name="ice", glow=.05, deep=(.045, .20, .34), pale=(.52, .74, .86), scale=1.0):
    """Old blue ice: darker in the hollows, pale and bubbly on the ridges, a little light inside."""
    m, n, b = st.material(name)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (1, 1, .35)}).outputs[0], "Scale": 1.1 * scale, "Detail": 10, "Roughness": .62, "Distortion": .6}).outputs[0]
    v = n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 2.4 * scale}, feature="DISTANCE_TO_EDGE").outputs[0]
    col = n.ramp(a, [(.34, deep), (.50, tuple((x + y) / 2 for x, y in zip(deep, pale))), (.66, pale)])
    n.link(col, b.inputs["Base Color"])
    n.link(col, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = glow
    b.inputs["Roughness"].default_value = .24
    b.inputs["Specular IOR Level"].default_value = .6
    h = n.math("ADD", a, n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": v, "From Min": 0, "From Max": .06}).outputs[0], .10))
    n.link(n.add("ShaderNodeBump", {"Height": h, "Strength": .7, "Distance": .22}).outputs[0], b.inputs["Normal"])
    return m, n, b, a


def _parka(ctx, loc, yaw, k=1.0, arms=((.4, .6), (.4, .6)), color=(.42, .035, .020)):
    """A scientist in a hooded polar parka."""
    red = st.surface("parka" + str(round(color[0] * 100)), tuple(c * .55 for c in color), color, (.7, .85), 3, .5, 20)
    black = st.surface("snowpants", (.012, .013, .016), (.045, .048, .055), (.7, .85), 3, .4, 20)
    ruff = st.surface("ruff", (.16, .125, .090), (.42, .35, .27), (.9, 1), 12, 1.0, 40)
    e = st.empty("parka", loc)
    e.rotation_euler, e.scale = (0, 0, yaw), (k, k, k)
    for s in (-1, 1):
        st.tube("leg", [(s * .12, 0, .86), (s * .13, -.01, .45), (s * .13, 0, .10)], .115, black, e, lambda u: 1.12 - .15 * u)
        o = dr.ball("boot", .115, black, (s * .13, -.06, .08), e, .8, 14)
        o.scale = (.95, 1.6, .85)
    st.lathe("coat", [(0, 1.56), (.13, 1.54), (.25, 1.42), (.29, 1.15), (.28, .92), (.31, .74), (.29, .70), (0, .72)], red, 30, e).scale = (1.06, .90, 1)
    for z in (1.02, 1.24):
        st.tube("quilt", [(.292 * 1.06 * math.cos(a), .292 * .9 * math.sin(a), z) for a in [TAU * i / 28 for i in range(29)]], .012, red, e)
    dr.ball("hood", .185, red, (0, .02, 1.72), e, 1.12, 24)
    st.tube("ruff", [(.135 * math.cos(a), -.125 - .02 * math.sin(a), 1.72 + .155 * math.sin(a)) for a in [TAU * i / 24 for i in range(25)]], .042, ruff, e)
    dr.ball("face", .115, st.surface("skin", (.36, .19, .12), (.58, .35, .24), (.5, .7), 5, .1), (0, -.085, 1.71), e, 1.15, 18)
    st.box("goggles", (.17, .05, .075), (0, -.195, 1.745), st.surface("goggles", (.10, .035, .008), (.22, .08, .02), (.05, .12), 3, 0), .02, parent=e)
    for s, (fwd, bend) in zip((-1, 1), arms):
        a = st.empty("sh", (s * .27, 0, 1.42), e)
        a.rotation_euler = (-fwd, -s * .16, 0)
        st.tube("sleeve", [(0, 0, .04), (0, 0, -.14), (0, 0, -.31)], .100, red, a, lambda u: 1.05 - .12 * u)
        q = st.empty("el", (0, 0, -.31), a)
        q.rotation_euler = (-bend, 0, s * -.2)
        st.tube("fore", [(0, 0, .02), (0, 0, -.12), (0, 0, -.25)], .088, red, q, lambda u: 1.05 - .18 * u)
        dr.ball("mitt", .082, black, (0, 0, -.31), q, 1.15, 14)
    dr.swing(e, ctx, .03, 1.0, loc[0] * 3, 2, base=yaw)
    return e


def _cliff(name, x0, x1, z1, y, mat, seed, nx=230, nz=110, lean=.16, flute=1.0, top=None):
    """A glacier front: fluted, bulging, broken along the top."""
    v, f = [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, w = x0 + (x1 - x0) * i / nx, j / nz
            t = z1 * (1 + .10 * noise.noise(Vector((x * .35, seed, 0))) + .05 * noise.noise(Vector((x * 1.5, seed, 4))))
            z = t * w - .3
            col = noise.noise(Vector((x * 1.25, z * .13, seed))) * .75 + noise.noise(Vector((x * 3.6, z * .28, seed + 5))) * .28
            lump = noise.noise(Vector((x * .8, z * .8, seed + 9))) * .45 + noise.noise(Vector((x * 5, z * 5, seed + 2))) * .05
            v.append((x, y + lean * z - (col * flute + lump) + (.9 * max(0, w - .93) / .07), z))
    f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]
    return st.mesh_obj(name, v, f, mat)


def blood_falls(ctx):
    """The front of Taylor Glacier: a five-storey wall of blue ice with a red cascade frozen down it. year=1911: explorers with a sledge. year=now: scientists in red parkas."""
    old, F, r = ctx.p.get("year", "now") == "1911", ctx.frames, random.Random(1911)
    sky._daysky((.050, .165, .420), (.62, .74, .84), .75, .55)
    X, Y = 1.35, 11.0
    m, n, b, a = _ice("glacier", .045)
    co = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Object"]})
    x, z = co.outputs[0], co.outputs[2]
    wob = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeCombineXYZ", {0: n.math("MULTIPLY", x, .55), 1: 0.0, 2: n.math("MULTIPLY", z, .22)}).outputs[0], "Scale": 1.3, "Detail": 7, "Roughness": .6}).outputs[0]
    drip = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeCombineXYZ", {0: n.math("MULTIPLY", x, 5.0), 1: 0.0, 2: n.math("MULTIPLY", z, .40)}).outputs[0], "Scale": 1.0, "Detail": 6}).outputs[0]
    wide = n.math("ADD", 2.65, n.math("MULTIPLY", z, -.27))   # wide apron below, narrow at the crack
    off = n.math("ABSOLUTE", n.math("ADD", n.math("SUBTRACT", x, X), n.math("MULTIPLY", n.math("SUBTRACT", wob, .5), 3.6)))
    d = n.math("ADD", n.math("SUBTRACT", wide, off), n.math("MULTIPLY", n.math("SUBTRACT", drip, .5), 2.6))
    red = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": d, "From Min": -.25, "From Max": .75}, interpolation_type="SMOOTHSTEP").outputs[0], n.add("ShaderNodeMapRange", {"Value": z, "From Min": 7.6, "From Max": 6.3}).outputs[0])
    tone = n.ramp(drip, [(.32, (.105, .006, .003)), (.52, (.36, .032, .008)), (.70, (.62, .145, .035))])
    for sock in ("Base Color", "Emission Color"):
        cur = b.inputs[sock].links[0].from_socket
        n.link(n.add("ShaderNodeMix", {0: red, 6: cur, 7: tone}, data_type="RGBA").outputs[2], b.inputs[sock])
    n.link(n.math("ADD", .20, n.math("MULTIPLY", red, .06)), b.inputs["Roughness"])
    _cliff("glacier", -26, 26, 9.4, Y, m, 5, 330, 120)
    # the ice sheet rolling away behind, and bare brown mountains
    snow = _snow()
    st.terrain("sheet", 90, 120, lambda xx, yy: 9.0 + .16 * max(0, yy - 14) + .5 * st.fbm(xx, yy, 9, 5, 3), snow, (0, 58))
    sun._hills(sun._rockwall("drymountain"), 62, 27, 9, 170)
    # frozen lake: cracked blue ice, stained where the falls run out
    lake, n, b, a = _ice("lake", .03, (.030, .135, .215), (.36, .54, .62), .55)
    co = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Object"]})
    dx, dy = n.math("SUBTRACT", co.outputs[0], X - .2), n.math("MULTIPLY", n.math("SUBTRACT", co.outputs[1], Y - .5), .62)
    dist = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", dx, dx), n.math("MULTIPLY", dy, dy)))
    s = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", dist, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), 6.5)), "From Min": 5.0, "From Max": 2.6}, interpolation_type="SMOOTHSTEP").outputs[0]
    n.link(n.add("ShaderNodeMix", {0: s, 6: b.inputs["Base Color"].links[0].from_socket, 7: (.34, .050, .014, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    st.terrain("lake", 60, 160, lambda xx, yy: .05 * st.fbm(xx, yy, 1.2, 4, 7), lake, (0, 10))
    ice2, *_ = _ice("block", .05)
    for i in range(46):                                    # fallen blocks at the foot
        xx = r.uniform(-9, 9)
        if abs(xx - X) < 1.6 and i % 3:
            continue
        q = r.uniform(.16, .75) * (1.25 if i % 5 == 0 else .8)
        o = st.rock("block", (q, q * .8, q * .75), ice2 if i % 4 else snow, i % 9, 3, .30)
        o.location, o.rotation_euler = (xx, r.uniform(7.0, 9.4), q * .25), (r.random(), r.random(), r.random() * 6)
    for i in range(26):
        q = r.uniform(.05, .20)
        st.rock("stone", (q, q, q * .7), st.surface("morraine", (.045, .038, .033), (.17, .145, .12), (.85, .95), 2, .8, 12) if not i else bpy.data.materials["morraine"], i % 7, 3, .3).location = (r.uniform(-4.6, 4.6), r.uniform(-3, 7), .03)
    for i in range(12):
        dx = r.uniform(-2.2, 2.4)
        st.rock("drift", (r.uniform(.8, 1.8), r.uniform(.4, .8), .12), snow, i % 5, 4, .12).location = (dx * 2.1, r.uniform(-1, 6.5), .02)
    if old:
        M = sun._folk()
        sun._man((1.35, 1.5, .03), .35, M["coat"][0], M["pants"], M["skin"], M["hat"], 1.12, ((.1, .3), (2.35, .2)), M["beard"])
        sun._man((2.35, 1.9, .03), -.1, M["coat"][1], M["pants"], M["skin"], M["hat"], 1.08, ((1.1, 1.3), (1.1, 1.3)), M["beard"])
        wood = st.surface("ash", (.115, .070, .038), (.31, .205, .118), (.6, .8), 3, .4, 16)
        bag = st.surface("sailcloth", (.23, .20, .145), (.47, .42, .325), (.85, .95), 2, .5, 18)
        e = st.empty("sledge", (2.75, .1, .02))
        e.rotation_euler = (0, 0, .55)
        for sx in (-.27, .27):
            st.tube("runner", [(sx, 1.1, .05), (sx, .2, .03), (sx, -.8, .04), (sx, -1.15, .16), (sx, -1.25, .34)], .028, wood, e)
            for y in (-.7, 0, .7):
                st.tube("strut", [(sx, y, .05), (sx * .95, y, .16), (sx * .9, y, .27)], .022, wood, e)
        for i in range(9):
            st.box("slat", (.60, .09, .025), (0, -.85 + i * .22, .29), wood, .006, parent=e)
        for i, (y, h) in enumerate(((-.55, .30), (.05, .40), (.62, .28))):
            q = st.rock("load", (.27, .29, h * .55), bag, i, 4, .10, e)
            q.location = (0, y, .30 + h * .5)
            st.tube("lash", [(-.29, y, .30), (-.18, y, .34 + h), (.18, y, .34 + h), (.29, y, .30)], .012, wood, e)
        st.tube("ski", [(.52, .5, .02), (.62, .55, .9), (.72, .60, 1.85)], .024, wood, e)
    else:
        _parka(ctx, (1.55, 1.7, .03), .35, 1.05, ((.1, .3), (2.3, .3)))
        _parka(ctx, (2.55, 2.2, .03), -.35, 1.02, ((1.0, 1.1), (1.0, 1.1)), (.42, .17, .012))
        case = st.surface("case", (.36, .135, .010), (.62, .27, .030), (.4, .6), 3, .2)
        for i, (xx, yy, s) in enumerate(((2.75, .45, .5), (3.25, .8, .42))):
            st.box("case", (s * 1.5, s, s * .7), (xx, yy, s * .36), case, .04, (0, 0, .3 * i + .2))
            st.box("latch", (s * 1.52, s * 1.02, .03), (xx, yy, s * .52), st.surface("latch", (.012, .012, .014), (.04, .04, .045), (.4, .6)), .005, (0, 0, .3 * i + .2))
    flake = st.surface("flake", (.75, .80, .88), (.92, .95, 1), (.6, .8), 4, 0)
    st.motes(170, ((-5, 5), (-4, 8), (.1, 6)), .013, flake, F, (-1.1, .2, -.25), 3)
    st.light("SUN", (-6, -5, 6.5), (0, 6, 2), 3.3, (1, .88, .72), .02)
    st.light("AREA", (4.8, -4.6, 5), (.5, 1, 1), 190, (.60, .80, 1), 3).visible_glossy = False
    st.camera((-.5, -8.4, 2.0), (.15, 2, 2.75), ctx.move, ctx.amount, F, 29, (1.6, 5, 2.4), 6)
    st.grade((.46, .60, .72), 14, 90, .32, .65, 1.0, .10)


def ice_vein(ctx):
    """A glacier cut open like a cake: salty water climbs a crack from the hidden lake, clear below, and rusts red where it meets the air."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(8)
    sky._daysky((.035, .115, .310), (.44, .62, .76), .60, .4)
    snow = _snow()
    st.terrain("ground", 60, 150, lambda x, y: .06 * st.fbm(x, y, 2.4, 5, 1) + .25 * st.smooth((y - 5) / 4), snow, (0, 14))
    CX, Y = .95, 2.6
    # crack path, from the lake up to the outlet on the left face
    main = [Vector(p) for p in ((1.55, 0, 1.02), (1.35, 0, 1.55), (1.62, 0, 2.05), (1.18, 0, 2.60), (1.30, 0, 3.15), (.72, 0, 3.70), (.55, 0, 4.20), (-.10, 0, 4.62))]
    side = [[main[2], Vector((2.15, 0, 2.55)), Vector((2.05, 0, 3.10)), Vector((2.45, 0, 3.55))], [main[4], Vector((1.85, 0, 3.62)), Vector((1.78, 0, 4.10))], [main[3], Vector((.70, 0, 2.62)), Vector((.42, 0, 2.95))]]
    m, n, b, a = _ice("cutice", .11, (.050, .235, .385), (.42, .68, .82), 1.0)
    # outline of the slab: stepped rock below, lumpy ice top, an overhanging snout on the left
    top = [(3.45, 4.95), (2.9, 5.08), (2.2, 5.0), (1.5, 5.12), (.8, 4.98), (.25, 4.90), (-.15, 4.62), (-.42, 4.10), (-.55, 3.3), (-.70, 2.3), (-.80, 1.4), (-.82, .62)]
    out = [(3.45, .62)] + top
    fine = []
    for (x0, z0), (x1, z1) in zip(out, out[1:]):
        for q in range(8):
            u = q / 8
            fine.append((x0 + (x1 - x0) * u + .05 * noise.noise(Vector((x0 * 3 + u * 4, z0 * 3, 1))), z0 + (z1 - z0) * u + .05 * noise.noise(Vector((x0 * 3, z0 * 3 + u * 5, 7)))))
    fine.append(out[-1])

    def slab(name, pts, y0, y1, mat, bevel=.05):
        k = len(pts)
        v = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
        o = st.mesh_obj(name, v, [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)], mat, False)
        w = o.modifiers.new("b", "BEVEL")
        w.width, w.segments, w.limit_method = bevel, 3, "ANGLE"
        return o
    slab("ice", fine, Y, Y + 3.4, m)
    cap = [(x, z + .02) for x, z in fine[8:57]]
    slab("cap", cap + [(x + .02, z + .17 + .04 * math.sin(x * 4)) for x, z in reversed(cap)], Y - .06, Y + 3.45, snow, .03)
    rock, rn, rb = st.material("bed")
    rc = rn.add("ShaderNodeTexCoord").outputs["Object"]
    ra = rn.add("ShaderNodeTexNoise", {"Vector": rn.add("ShaderNodeMapping", {"Vector": rc, "Scale": (.6, .6, 3.0)}).outputs[0], "Scale": 1.8, "Detail": 9, "Roughness": .62}).outputs[0]
    rn.link(rn.ramp(ra, [(.34, (.035, .024, .018)), (.52, (.135, .088, .058)), (.68, (.27, .195, .135))]), rb.inputs["Base Color"])
    rb.inputs["Roughness"].default_value = .88
    rn.link(rn.add("ShaderNodeBump", {"Height": ra, "Strength": .8, "Distance": .12}).outputs[0], rb.inputs["Normal"])
    slab("bed", [(3.55, -.3), (3.55, .72), (3.1, .74), (2.75, .62), (2.4, .38), (1.6, .30), (.8, .36), (.45, .60), (.05, .74), (-.5, .70), (-1.0, .52), (-1.05, -.3)], Y - .10, Y + 3.5, rock, .06)
    # the hidden lake: a dark lens between rock and ice
    lm, ln, lb = st.material("brine")
    lz = ln.add("ShaderNodeSeparateXYZ", {0: ln.add("ShaderNodeTexCoord").outputs["Object"]}).outputs[2]
    ln.link(ln.ramp(ln.math("SUBTRACT", lz, .2), [(.10, (.045, .014, .006)), (.75, (.24, .085, .020))]), lb.inputs["Base Color"])
    lb.inputs["Roughness"].default_value = .08
    lb.inputs["Emission Color"].default_value, lb.inputs["Emission Strength"].default_value = (.42, .16, .035, 1), .10
    lens = [(.42 + 2.35 * u, .62 - .30 * math.sin(math.pi * u) ** .6) for u in [i / 24 for i in range(25)]]
    lens += [(2.77 - 2.35 * u, .62 + .44 * math.sin(math.pi * u) ** .7 + .03 * math.sin(u * 19)) for u in [i / 24 for i in range(1, 24)]]
    slab("lake", lens, Y - .13, Y + .3, lm, .02)
    # cracks: colour runs from amber to rust red with height
    cm, cn, cb = st.material("vein")
    cz = cn.add("ShaderNodeSeparateXYZ", {0: cn.add("ShaderNodeNewGeometry").outputs["Position"]}).outputs[2]
    cc = cn.ramp(cn.math("DIVIDE", cz, 5.0), [(.20, (.34, .22, .09)), (.55, (.50, .19, .035)), (.80, (.50, .055, .012)), (.95, (.42, .020, .006))])
    cn.link(cc, cb.inputs["Base Color"])
    cn.link(cc, cb.inputs["Emission Color"])
    cb.inputs["Emission Strength"].default_value, cb.inputs["Roughness"].default_value = .55, .15

    def smoothpath(P, k=7):
        out = []
        for i in range(len(P) - 1):
            p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
            for q in range(k):
                t = q / k
                out.append(.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
        return out + [P[-1]]
    path = smoothpath(main)
    for P, w in ((path, .085), *((smoothpath(q), .045) for q in side)):
        st.tube("vein", [(p.x + .02 * math.sin(i * 2.1), Y - .02, p.z) for i, p in enumerate(P)], w, cm, None, lambda u: 1.15 - .35 * u + .15 * math.sin(u * 17))
    drop = st.glow("drop", (1, .50, .13), 1.2)
    rdrop = st.glow("rdrop", (1, .10, .03), 1.8)
    for i in range(16):                                    # water on its way up
        ph = i / 16
        for mat, hot in ((drop, 0), (rdrop, 1)):
            o = dr.ball("bead", .048 + .014 * (i % 3), mat, (0, 0, 0), None, 1, 14)
            o.visible_shadow = False
            for f in range(0, F + 2, 2):
                u = (ph + f / fps * .16) % 1
                p = path[min(len(path) - 1, int(u * (len(path) - 1)))].lerp(path[min(len(path) - 1, int(u * (len(path) - 1)) + 1)], u * (len(path) - 1) % 1)
                on = (p.z > 3.3) == bool(hot)
                o.location, o.scale = (p.x, Y - .10, p.z), (1, 1, 1.3) if on else (.001,) * 3
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("scale", frame=f)
    # the red cascade down the snout
    rm = st.surface("rust", (.085, .005, .003), (.46, .055, .012), (.12, .34), 2.4, .5, 10)
    for i in range(44):
        y = Y + .02 + 1.6 * r.random()
        w = r.uniform(.022, .060)
        L = r.uniform(.4, 1.0)
        pts = [(-.12, 4.60), (-.44, 4.08), (-.58, 3.3), (-.74, 2.3), (-.85, 1.4), (-.90, .75), (-1.25, .50), (-1.7, .22)]
        pts = pts[:max(3, round(len(pts) * L))]
        st.tube("run", [(x - .02 - .10 * r.random(), y + .06 * math.sin(z * 2 + i) + (.5 - r.random()) * .05 - .35 * max(0, 1 - z) * r.random(), z) for x, z in pts], w, rm, None, lambda u: 1 + .5 * u)
    pool = [(-1.65 + (1.15 + .2 * math.sin(3 * t)) * math.cos(t), Y + .35 + (.95 + .15 * math.cos(4 * t)) * math.sin(t), .15) for t in [TAU * i / 44 for i in range(44)]]
    st.mesh_obj("pool", pool, [tuple(range(44))], rm, False)
    ic, *_ = _ice("shard", .06)
    for i in range(20):
        q = r.uniform(.08, .26)
        o = st.rock("shard", (q, q * .8, q), ic, i % 6, 3, .35)
        o.location = (r.choice((r.uniform(-3.6, -1.6), r.uniform(2.6, 4.6))), r.uniform(1.0, 4.5), q * .3)
    sun._hills(sun._rockwall("farmountain"), 34, 13, 4, 110)
    st.light("SUN", (-6, -6, 7), (0, 2, 2), 2.7, (1, .90, .76), .03)
    st.light("AREA", (2.2, 5.0, 6.8), (1.2, 2.6, 2.4), 260, (.45, .78, 1), 3).visible_glossy = False
    st.light("AREA", (4.6, -4.6, 4.8), (1, 1, 2), 220, (.72, .86, 1), 3).visible_glossy = False
    st.camera((-.4, -8.2, 2.4), (.20, 1, 2.60), ctx.move, ctx.amount, F, 30, (1.0, 2.5, 2.8), 7)
    st.grade((.36, .52, .66), 12, 70, .32, .65, 1.0, .10)


def buried_lake(ctx):
    """The sealed lake under the glacier: a low ice roof, black-red water like a mirror, no light but Milo's. show=dark: nothing stirs. show=life: tiny lights drift up from the water."""
    life, F, fps, r = ctx.p.get("show", "dark") == "life", ctx.frames, ctx.fps, random.Random(2)
    st.world_color((.004, .008, .012), 1)
    m, n, b, a = _ice("roof", .085, (.012, .075, .125), (.17, .36, .46), .8)
    v, nx, ny = [], 170, 150                               # the roof: scalloped, sagging, coming down at the back and sides
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = -13 + 26 * i / nx, -7 + 34 * j / ny
            h = 5.3 - 2.9 * st.smooth((abs(x) - 2.6) / 7) - 2.6 * st.smooth((y - 9) / 14)
            s = abs(noise.noise(Vector((x * .52, y * .52, 3)))) * 1.5 + abs(noise.noise(Vector((x * 1.35, y * 1.35, 8)))) * .55 + noise.noise(Vector((x * 4, y * 4, 1))) * .07
            v.append((x, y, h - 1.35 + 1.25 * s))
    st.mesh_obj("roof", v, [(j * (nx + 1) + i, (j + 1) * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1, j * (nx + 1) + i + 1) for j in range(ny) for i in range(nx)], m)
    ic, *_ = _ice("spike", .06, (.02, .12, .19), (.30, .54, .66), 1.4)
    for i in range(74):                                    # icicles
        x, y = r.uniform(-6.5, 6.5), r.uniform(.8, 13)
        z = 5.3 - 2.9 * st.smooth((abs(x) - 2.6) / 7) - 2.6 * st.smooth((y - 9) / 14) - .55
        L = r.uniform(.3, 1.5) * (1.2 if i % 6 == 0 else .7)
        st.tube("spike", [(x, y, z + .5), (x + .02, y, z - L * .4), (x + r.uniform(-.05, .05), y, z - L)], r.uniform(.05, .13), ic, None, lambda u: 1.25 - 1.2 * u)
    wm, n, b = st.material("brine")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.120, .010, .004, 1), .045
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    w = n.add("ShaderNodeTexNoise", {"Vector": co, "W": 0.0, "Scale": 1.5, "Detail": 4}, noise_dimensions="4D")
    for f in (0, F):
        w.inputs["W"].default_value = .35 * f / fps
        w.inputs["W"].keyframe_insert("default_value", frame=f)
    n.link(n.add("ShaderNodeBump", {"Height": w.outputs[0], "Strength": .10, "Distance": .06}).outputs[0], b.inputs["Normal"])
    st.box("water", (40, 40, .02), (0, 14, -.16), wm, 0)
    bed = st.surface("shore", (.030, .018, .013), (.130, .080, .055), (.55, .85), 1.0, .9, 10)
    st.terrain("shore", 26, 200, lambda x, y: .10 - .50 * st.smooth((y + 1.7 + .5 * math.sin(x * .8) + .3 * math.sin(x * 2.1)) / 2.6) + .05 * st.fbm(x, y, 1.0, 5, 4), bed, (0, 0))
    for i in range(40):
        x, y, q = r.uniform(-5, 5), r.uniform(-3, 5), r.uniform(.05, .32)
        if abs(x + 1.1) < .8 and y < -1.4:
            continue
        st.rock("stone", (q, q * .8, q * .6), bed, i % 8, 3, .3).location = (x, y, .06 - .28 * st.smooth((y + 1.7) / 2.6))
    crust = st.surface("saltcrust", (.38, .20, .12), (.74, .56, .42), (.7, .9), 7, .9, 30)
    for i in range(70):                                    # a salt line along the water
        x = r.uniform(-5, 5)
        q = r.uniform(.03, .11)
        st.rock("salt", (q, q, q * .5), crust, i % 5, 2, .5).location = (x, -.35 - .5 * math.sin(x * .8) - .3 * math.sin(x * 2.1) + r.uniform(-.2, .2), -.12)
    # an old crack in the roof lets one blue thread of light through
    beam, n, _ = st.material("beam")
    g = n.add("ShaderNodeTexCoord").outputs["Generated"]
    s = n.add("ShaderNodeSeparateXYZ", {0: g})
    e = n.math("POWER", n.math("SUBTRACT", 1.0, n.math("ABSOLUTE", n.math("SUBTRACT", n.math("MULTIPLY", s.outputs[0], 2.0), 1.0))), 2.0)
    n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeEmission", {"Color": (.30, .74, 1, 1), "Strength": n.math("MULTIPLY", e, n.math("ADD", .02, n.math("MULTIPLY", s.outputs[2], .15 if not life else .07)))}).outputs[0], 1: n.add("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0], beam.node_tree.nodes["Material Output"].inputs["Surface"])
    for i, (x, w0) in enumerate(((1.9, .5), (2.2, .9), (1.7, 1.3))):
        o = st.mesh_obj("beam", [(x - w0 * .35, 6.5 + i * .5, 5.2), (x + w0 * .35, 6.5 + i * .5, 5.2), (x + w0 - .7, 6.5 + i * .5, -.1), (x - w0 - .7, 6.5 + i * .5, -.1)], [(0, 1, 2, 3)], beam, False)
        o.visible_shadow = False
    st.light("SPOT", (2.0, 6.5, 5.6), (1.2, 6.6, -.1), 2600 if not life else 1300, (.42, .80, 1), .3, 58, .9)
    st.light("AREA", (1.6, 12, 1.0), (.8, 9, 4), 520, (.26, .66, .95), 4).visible_glossy = False
    st.light("AREA", (-4.4, -5.2, 3.7), (.2, .4, .3), 260, (1, .80, .60), 2.2).visible_glossy = False
    st.light("AREA", (4.4, -2.4, 3.4), (.6, 2.2, .4), 230, (.45, .78, 1), 1.8).visible_glossy = False
    if life:
        cols = [st.glow("spark%d" % i, c, 9) for i, c in enumerate(((1, .52, .16), (.34, 1, .74), (1, .76, .36)))]
        for i in range(190):
            x, y, q = r.uniform(-5, 5.5), r.uniform(1.4, 12), r.uniform(.018, .050)
            o = dr.ball("glowlife", q, cols[i % 3], (0, 0, 0), None, 1, 8)
            o.visible_shadow = False
            ph, sp, hh = r.random(), r.uniform(.05, .12), r.uniform(1.2, 3.7)
            for f in range(0, F + 4, 4):
                t = f / fps
                u = (ph + t * sp) % 1
                k = max(.001, math.sin(math.pi * u) ** .6)
                o.location, o.scale = (x + .28 * math.sin(t * .8 + i), y + .2 * math.sin(t * .6 + i * 2), -.12 + hh * u), (k, k, k)
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("scale", frame=f)
        for x, y, c in ((2.4, 4.4, (1, .52, .20)), (-1.4, 7.0, (.36, 1, .74)), (1.0, 9.5, (1, .70, .34))):
            o = st.light("POINT", (x, y, .9), (0, 0, 0), 60, c, .5)
            o.visible_camera = o.visible_glossy = False
    st.camera((-.4, -7.6, 1.9), (.15, 1, 2.05), ctx.move, ctx.amount, F, 30, (1.2, 4, 1.4), 5)
    st.grade((.010, .030, .042), 10, 45, .45, .6, 1.0, .45)


def microbes(ctx):
    """Inside one drop of the brine, thousands of times larger: living rods with whipping tails, chains and spheres, among crystals of salt and iron."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(17)
    st.world_color((.012, .004, .002), 1)

    def cell(name, body, core, rim):
        """Jelly: see-through in the middle, bright at the edge."""
        m, n, _ = st.material(name)
        f = n.math("POWER", n.add("ShaderNodeLayerWeight", {"Blend": .42}).outputs["Facing"], 1.7)
        t = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 7, "Detail": 5}).outputs[0]
        e = n.add("ShaderNodeEmission", {"Color": n.ramp(f, [(0, body), (.8, rim)]), "Strength": n.math("ADD", n.math("MULTIPLY", f, .95), n.math("MULTIPLY", n.math("POWER", t, 3.0), core * .7))})
        gl = n.add("ShaderNodeBsdfGlossy", {"Color": (1, 1, 1, 1), "Roughness": .12})
        tr = n.add("ShaderNodeBsdfTransparent", {"Color": (.80, .74, .70, 1)})
        a = n.add("ShaderNodeMixShader", {0: .10, 1: tr.outputs[0], 2: gl.outputs[0]})
        n.link(n.add("ShaderNodeAddShader", {0: a.outputs[0], 1: e.outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
        return m
    kinds = [cell("rodcell", (.10, .42, .30), 1.0, (.40, 1, .72)), cell("chaincell", (.45, .20, .05), 1.2, (1, .62, .22)), cell("roundcell", (.10, .24, .46), .9, (.38, .72, 1)), cell("pinkcell", (.42, .08, .14), 1.0, (1, .40, .46))]
    dna = [st.glow("nucleoid%d" % i, c, .75) for i, c in enumerate(((.52, 1, .70), (1, .74, .34), (.55, .82, 1), (1, .56, .60)))]

    def capsule(e, R, L, mat, dn, sd):
        k = 9
        prof = [(max(.0, R * math.sin(math.pi / 2 * i / k)), -L / 2 - R * math.cos(math.pi / 2 * i / k)) for i in range(k + 1)]
        prof += [(R * math.cos(math.pi / 2 * i / k), L / 2 + R * math.sin(math.pi / 2 * i / k)) for i in range(k + 1)]
        o = st.lathe("cell", prof, mat, 28, e)
        o.visible_shadow = False
        q = random.Random(sd)
        st.tube("dna", [(R * .38 * math.sin(i * 1.3 + q.random()), R * .38 * math.cos(i * 1.7), -L * .42 + L * .84 * i / 13) for i in range(14)], R * .06, dn, e).visible_shadow = False
        return o

    def swimmer(loc, R, L, kind, seed, way, speed, tail=True):
        e = st.empty("bug", loc)
        q = random.Random(seed)
        way = Vector(way).normalized()
        base = way.to_track_quat("Z", "Y").to_euler()
        capsule(e, R, L, kinds[kind], dna[kind], seed)
        for i in range(60 if R > .2 else 0):               # fine hairs
            a, z = q.uniform(0, TAU), q.uniform(-L / 2, L / 2)
            h = st.tube("hair", [(R * math.cos(a), R * math.sin(a), z), (R * 1.22 * math.cos(a + .1), R * 1.22 * math.sin(a + .1), z - .05 * R), (R * 1.42 * math.cos(a + .1), R * 1.42 * math.sin(a + .1), z - .22 * R)], R * .013, dna[kind], e)
            h.visible_shadow = False
        whips = []
        if tail:
            for w in range(1):
                p = st.empty("whip", (0, 0, -L / 2 - R * .92), e)
                st.tube("tail", [(R * .34 * min(1, i / 5) * math.sin(i * .62 + w * 3), R * .34 * min(1, i / 5) * math.cos(i * .62 + w * 3), -i * R * .23) for i in range(26)], R * .055, dna[kind], p, lambda u: 1.1 - .7 * u).visible_shadow = False
                whips.append(p)
        ph = q.uniform(0, 6)
        for f in range(0, F + 3, 3):
            t = f / fps
            e.location = Vector(loc) + way * speed * t + Vector((.10 * math.sin(t * 1.1 + ph), .08 * math.sin(t * .9 + ph), .12 * math.sin(t * 1.3 + ph)))
            e.rotation_euler = (base.x + .10 * math.sin(t * 1.5 + ph), base.y + .10 * math.sin(t * 1.2 + ph), base.z)
            e.keyframe_insert("location", frame=f)
            e.keyframe_insert("rotation_euler", frame=f)
            for p in whips:
                p.rotation_euler = (0, 0, t * 7)
                p.keyframe_insert("rotation_euler", frame=f)
    swimmer((1.35, 2.4, 3.25), .52, 1.25, 0, 1, (-.8, -.15, .42), .16)
    swimmer((-1.5, 4.6, 4.75), .36, .95, 1, 2, (.9, -.1, -.22), .20)
    swimmer((2.6, 1.3, 1.45), .27, .60, 3, 3, (-.5, .1, .8), .14)
    swimmer((-2.5, 5.2, 2.6), .30, .85, 0, 4, (.6, .1, .75), .18)
    for i in range(26):
        y = r.uniform(5, 17)
        swimmer((r.uniform(-1, 1) * (3 + y * .3), y, r.uniform(.4, 7.5)), r.uniform(.12, .30), r.uniform(.3, 1.0), i % 4, 20 + i, (r.uniform(-1, 1), r.uniform(-.3, .3), r.uniform(-.8, .8)), r.uniform(.08, .3), i % 3 > 0)
    for c in range(5):                                     # little chains and clusters of round cells
        cx, cy, cz = r.uniform(-3.4, 3.6), r.uniform(3.2, 9), r.uniform(1.4, 6)
        e = st.empty("chain", (cx, cy, cz))
        p = Vector((0, 0, 0))
        for i in range(8):
            o = dr.ball("round", .16 + .03 * (i % 3), kinds[2 if c % 2 else 3], p, e, 1, 22)
            o.visible_shadow = False
            dr.ball("seed", .06, dna[2 if c % 2 else 3], p, e, 1, 10)
            p = p + Vector((r.uniform(-.25, .3), r.uniform(-.2, .2), r.uniform(-.18, .28))).normalized() * .27
        dr.swing(e, ctx, .25, .7, c, 1)
    # ground: a grain of rock crusted with salt cubes and iron needles
    grain = st.surface("grain", (.055, .020, .010), (.260, .105, .045), (.35, .7), 1.3, .9, 9)
    st.terrain("ground", 40, 200, lambda x, y: .18 * st.fbm(x, y, 1.6, 6, 3) - .03 * max(0, y - 3) ** 1.4 * .5, grain, (0, 9))
    cube = dr.glass("saltcube", (1, .74, .50), 1.0)
    for i in range(30):
        x, y, s = r.choice((r.uniform(-5, -2.0), r.uniform(1.0, 5))), r.uniform(-1.5, 6), r.uniform(.10, .50)
        o = st.box("cube", (s, s, s), (x, y, s * .38), cube, .015, (r.uniform(-.3, .3), r.uniform(-.3, .3), r.random() * 3))
        o.visible_shadow = False
    iron = st.surface("ironneedle", (.17, .030, .008), (.52, .135, .030), (.25, .45), 4, .3)
    for c in range(12):
        x, y = r.choice((r.uniform(-4.4, -2.1), r.uniform(.9, 4.4))), r.uniform(-.8, 6.5)
        for i in range(16):
            a, l, tilt = r.uniform(0, TAU), r.uniform(.18, .62), r.uniform(.1, .8)
            st.tube("needle", [(x, y, 0), (x + l * tilt * .5 * math.cos(a), y + l * tilt * .5 * math.sin(a), l * .5), (x + l * tilt * math.cos(a), y + l * tilt * math.sin(a), l)], .016, iron, None, lambda u: 1.2 - 1.0 * u)
    st.motes(240, ((-5, 5), (-3, 12), (0, 7)), .016, st.glow("bit", (1, .54, .22), 2.2), F, (.10, 0, .10), 5)
    st.light("AREA", (1.4, 9, 7.5), (.4, 2, 1), 620, (1, .56, .24), 4).visible_glossy = False
    st.light("AREA", (-4.2, -5.0, 4.4), (0, 0, .8), 210, (1, .80, .62), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -2.0, 4.0), (.6, 1, .8), 170, (.40, .95, .78), 2).visible_glossy = False
    st.camera((-.4, -7.8, 2.2), (.15, 1, 2.60), ctx.move, ctx.amount, F, 31, (1.3, 2.4, 3.0), 4)
    st.grade((.060, .017, .006), 8, 26, .50, .6, 1.0, .25)


def ice_probe(ctx):
    """Scientists on the glacier send a copper-tipped melting probe down into the ice, beside bright tents and a helicopter."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2014)
    sky._daysky((.045, .160, .430), (.72, .78, .82), .78, .55)
    snow = _snow()
    st.terrain("ground", 80, 220, lambda x, y: .06 * st.fbm(x, y, 2.6, 5, 1) + .9 * st.smooth((y - 14) / 16) * (1 + st.fbm(x, y, 9, 4, 3)), snow, (0, 24))
    sun._hills(sun._rockwall("rangewall"), 40, 15, 12, 130)
    alu, dark = st.surface("alu", (.30, .31, .33), (.56, .58, .60), (.25, .42), 4, .15, metallic=.85), st.surface("rubber", (.010, .010, .012), (.034, .035, .038), (.5, .7), 4, .2)
    orange = st.surface("tentorange", (.42, .085, .008), (.74, .215, .020), (.6, .8), 2, .4, 16)
    copper = st.surface("copper", (.42, .135, .055), (.80, .36, .18), (.16, .30), 5, .1, metallic=1)
    # the hole: steaming melt ringed with slush
    px, py = 1.35, .7
    ice, *_ = _ice("holeice", .10, (.05, .24, .38), (.45, .70, .84), 2)
    st.lathe("rim", [(.34, -.6), (.36, .02), (.44, .10), (.62, .06), (.80, -.03)], ice, 44).location = (px, py, .03)
    st.lathe("dark", [(0, -.1), (.36, -.1)], st.surface("meltwater", (.004, .020, .032), (.010, .045, .062), (.03, .08), 3, 0), 40).location = (px, py, .06)
    # square tower of aluminium truss with the probe sliding down inside
    H = 3.3
    legs = [(px + sx * .42, py + sy * .42) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for x, y in legs:
        st.tube("mast", [(x, y, 0), (x, y, H / 2), (x, y, H)], .032, alu)
        st.box("foot", (.26, .26, .04), (x, y, .05), dark, .01)
    for q in range(6):
        z0, z1 = q * H / 6 + .15, (q + 1) * H / 6 + .1
        for i in range(4):
            (xa, ya), (xb, yb) = legs[i], legs[(i + 1) % 4]
            if i == 0 and q < 4:
                continue                                   # open toward us so the probe can be seen
            st.tube("brace", [(xa, ya, z0), ((xa + xb) / 2, (ya + yb) / 2, (z0 + z1) / 2), (xb, yb, z1)], .014, alu)
            st.tube("rung", [(xa, ya, z1), ((xa + xb) / 2, (ya + yb) / 2, z1), (xb, yb, z1)], .014, alu)
    st.box("head", (1.05, 1.05, .12), (px, py, H + .05), alu, .02)
    wheel = st.lathe("sheave", [(.10, -.05), (.24, -.05), (.20, 0), (.24, .05), (.10, .05), (.10, -.05)], dark, 40)
    wheel.location, wheel.rotation_euler = (px, py, H + .32), (math.pi / 2, 0, 0)
    pr = st.empty("probe", (px, py, 0))
    st.box("body", (.27, .27, 1.55), (0, 0, 1.15), alu, .035, parent=pr)
    for z in (.62, 1.12, 1.62):
        st.box("band", (.285, .285, .07), (0, 0, z), orange, .02, parent=pr)
    st.box("tip", (.29, .29, .24), (0, 0, .28), copper, .05, parent=pr)
    st.tube("screw", [(.05 * math.cos(i * .9) * (1 - i / 26), .05 * math.sin(i * .9) * (1 - i / 26), .16 - i * .012) for i in range(25)], .016, copper, pr)
    st.lathe("screwcore", [(0, .16), (.035, .16), (.012, -.12), (0, -.13)], copper, 16, pr)
    st.tube("cable", [(0, 0, 1.92), (.01, 0, 2.6), (0, 0, 5.0)], .024, dark, pr)
    for f in (0, F):
        pr.location = (px, py, .78 - .62 * f / F)
        pr.keyframe_insert("location", frame=f)
        wheel.rotation_euler = (math.pi / 2, .0, 0)
    sky._smoke(ctx, (px, py - .15, .15), 9, 1.7, (.78, .88, .98), .17, .34, 4)
    # winch and control case
    st.box("case", (.86, .52, .40), (2.55, .10, .26), orange, .05, (0, 0, -.2))
    st.box("lid", (.86, .05, .48), (2.60, .36, .68), dark, .03, (-.25, 0, -.2))
    st.box("screen", (.62, .02, .30), (2.595, .325, .69), st.glow("screen", (.20, .72, 1), 1.6), 0, (-.25, 0, -.2))
    st.tube("hose", [(2.2, .15, .3), (1.95, .1, .10), (1.75, .5, .08), (1.8, 1.0, .10)], .03, dark)
    drum = st.lathe("drum", [(0, -.32), (.40, -.32), (.40, -.27), (.24, -.26), (.24, .26), (.40, .27), (.40, .32), (0, .32)], dark, 36)
    drum.location, drum.rotation_euler = (2.75, 1.75, .48), (0, math.pi / 2, .2)
    st.lathe("wound", [(.33, -.25), (.34, 0), (.33, .25)], orange, 36).location = (2.75, 1.75, .48)
    bpy.context.scene.collection.objects[-1].rotation_euler = (0, math.pi / 2, .2)
    st.tube("line", [(2.72, 1.72, .84), (2.1, 1.2, 2.6), (px + .15, py, H + .55)], .018, dark)
    _parka(ctx, (2.15, 1.15, .03), .6, 1.05, ((1.1, .8), (1.0, .9)))
    _parka(ctx, (3.25, .55, .03), -1.0, 1.0, ((.9, 1.0), (.9, 1.0)), (.42, .17, .012))
    _parka(ctx, (-2.7, 6.0, .03), .8, 1.0, ((.3, .4), (.3, .4)))
    # dome tents
    for x, y, s in ((-3.0, 3.9, 1.1), (3.9, 6.4, 1.15), (-.4, 8.6, 1.1)):
        v, k, j = [], 26, 10
        for q in range(j + 1):
            e = math.pi / 2 * q / j
            for i in range(k):
                a = TAU * i / k
                R = 1.15 * (1 - .06 * abs(math.sin(3 * a)) * math.cos(e))
                v.append((x + s * R * math.cos(a) * math.cos(e), y + s * R * math.sin(a) * math.cos(e), s * 1.15 * math.sin(e)))
        st.mesh_obj("dome", v, [(q * k + i, q * k + (i + 1) % k, (q + 1) * k + (i + 1) % k, (q + 1) * k + i) for q in range(j) for i in range(k)], orange)
        for a0 in (0, math.pi / 3, 2 * math.pi / 3):
            st.tube("hoop", [(x + s * 1.17 * math.cos(a0) * math.cos(e), y + s * 1.17 * math.sin(a0) * math.cos(e), s * 1.17 * math.sin(e)) for e in [math.pi * i / 16 for i in range(17)]], .022, dark)
        st.mesh_obj("door", [(x + s * .42 * math.cos(t), y - s * 1.10 + s * .28 * (.5 + .5 * math.sin(t)), s * (.42 + .40 * math.sin(t))) for t in [TAU * i / 20 for i in range(20)]], [tuple(range(20))], dark, False)
    # helicopter
    h = st.empty("heli", (1.0, 13.5, .45))
    h.rotation_euler, h.scale = (0, 0, -.55), (1.25,) * 3
    red = st.surface("helired", (.34, .018, .012), (.56, .050, .030), (.18, .3), 3, .1)
    c = dr.ball("cabin", 1.0, red, (0, 0, 1.15), h, .92, 32)
    c.scale = (1.55, .95, .92)
    dr.ball("glass", .80, st.surface("canopy", (.010, .020, .030), (.030, .050, .070), (.04, .1), 2, 0), (-.92, 0, 1.20), h, .9, 28)
    st.tube("boom", [(1.0, 0, 1.35), (2.6, 0, 1.55), (4.2, 0, 1.75)], .24, red, h, lambda u: 1.2 - .75 * u)
    st.box("fin", (.55, .06, 1.1), (4.2, 0, 2.05), red, .03, (0, .35, 0), h)
    for s in (-1, 1):
        st.tube("skid", [(-1.5, s * .8, .12), (-1.2, s * .8, 0), (1.2, s * .8, 0)], .045, alu, h)
        for x in (-.7, .6):
            st.tube("strut", [(x, s * .45, .55), (x, s * .7, .3), (x, s * .8, 0)], .035, alu, h)
    st.tube("shaft", [(0, 0, 1.9), (0, 0, 2.2), (0, 0, 2.45)], .06, dark, h)
    rot = st.empty("rotor", (0, 0, 2.45), h)
    for i in range(4):
        st.box("blade", (3.6, .16, .025), (1.8 * math.cos(i * math.pi / 2), 1.8 * math.sin(i * math.pi / 2), 0), dark, 0, (0, 0, i * math.pi / 2), rot)
    st.key(rot, "rotation_euler", 0, 0.3, 2)
    st.key(rot, "rotation_euler", F, .3 + .5 * F / fps, 2)
    for i in range(7):                                     # flags on canes
        x, y = -4.2 + i * 1.5, 5.4 + .5 * math.sin(i * 2)
        st.tube("cane", [(x, y, 0), (x, y, .6), (x, y, 1.25)], .014, dark)
        fl = st.mesh_obj("flag", [(0, 0, 0), (.34, .03, -.03), (.34, .03, -.24), (0, 0, -.22)], [(0, 1, 2, 3)], orange, False)
        fl.location = (x, y, 1.24)
        dr.swing(fl, ctx, .45, 4.5, i, 2)
    flake = st.surface("flake", (.75, .80, .88), (.92, .95, 1), (.6, .8), 4, 0)
    st.motes(150, ((-5, 5), (-4, 8), (.1, 5)), .012, flake, F, (-1.3, .2, -.2), 3)
    st.light("SUN", (-6, -5, 6), (0, 4, 1), 3.2, (1, .87, .70), .02)
    st.light("AREA", (4.8, -4.6, 5), (.8, 0, 1), 190, (.62, .82, 1), 3).visible_glossy = False
    st.camera((-.5, -8.2, 2.1), (.15, 2, 2.35), ctx.move, ctx.amount, F, 30, (px, py, 1.4), 6)
    st.grade((.56, .66, .76), 16, 80, .30, .7, 1.0, .05)


def europa(ctx):
    """The surface of Jupiter's moon Europa: cracked white ice with rust-coloured lines, a plume of water rising, and Jupiter filling the sky."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(4)
    st.world_stars(1.8, (.012, .012, .020))
    m, n, b, a = _ice("shell", .02, (.16, .24, .32), (.70, .77, .82), .5)
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    line = 0.0
    for i, (sc, w, an) in enumerate(((.10, .012, .5), (.17, .016, -.6), (.30, .018, 1.3))):
        q = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Rotation": (0, 0, an), "Scale": (1, .32, 1), "Location": (i * 7, 3 * i, 0)}).outputs[0], "Scale": sc * 2.2, "Detail": 3, "Distortion": .5}).outputs[0]
        line = n.math("MAXIMUM", line, n.add("ShaderNodeMapRange", {"Value": n.math("ABSOLUTE", n.math("SUBTRACT", q, .5)), "From Min": w, "From Max": w * .25}).outputs[0])
    n.link(n.add("ShaderNodeMix", {0: n.math("MULTIPLY", line, .85), 6: b.inputs["Base Color"].links[0].from_socket, 7: (.30, .105, .040, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])

    def land(x, y):
        rd = 0
        for k, (ax, ay, c, h) in enumerate(((.30, .95, 4.6, .55), (-.55, .83, 9.5, .9), (.10, .99, 15, 1.2), (.75, .66, 13, .8))):   # double ridges
            d = ax * x + ay * y - c + .5 * math.sin((ay * x - ax * y) * .35 + k)
            rd += h * (math.exp(-((d - .55) / .34) ** 2) + math.exp(-((d + .55) / .34) ** 2))
        return rd * (.75 + .5 * st.fbm(x, y, 2.2, 5, 2)) + .10 * st.fbm(x, y, 1.4, 5, 5) - .0016 * y * y
    st.terrain("ice", 90, 300, land, m, (0, 34))
    ic, *_ = _ice("tower", .05, (.10, .24, .34), (.62, .76, .84), 1.2)
    for i in range(54):
        y = r.uniform(.8, 26)
        x = r.uniform(-1, 1) * (4.5 + .5 * y)
        if abs(x + 1.1) < 1.0 and y < 2:
            continue
        s = r.uniform(.12, .55) * (1.7 if i % 7 == 0 else 1)
        o = st.rock("chunk", (s * .7, s * .6, s * 1.25), ic, i % 9, 3, .38)
        o.location, o.rotation_euler = (x, y, land(x, y) + s * .3), (r.uniform(-.4, .4), r.uniform(-.4, .4), r.random() * 6)
    # Jupiter
    J, R = Vector((8.5, 74, 27)), 21.0
    jm, n, _ = st.material("jupiter")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    s = n.add("ShaderNodeSeparateXYZ", {0: co})
    lat = n.math("DIVIDE", s.outputs[2], R)
    sw = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (.6, .6, 3.4)}).outputs[0], "Scale": .16, "Detail": 9, "Roughness": .6, "Distortion": 1.6}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (.25, .25, 5)}).outputs[0], "Scale": .34, "Detail": 7}).outputs[0]
    v = n.math("ADD", n.math("ADD", n.math("MULTIPLY", lat, .5), .5), n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", sw, .5), .085), n.math("MULTIPLY", n.math("SUBTRACT", fine, .5), .05)))
    cream, tan, rust, pale = (.80, .70, .56), (.56, .37, .22), (.40, .165, .070), (.90, .84, .74)
    col = n.ramp(v, [(.02, (.30, .25, .22)), (.18, tan), (.26, cream), (.33, (.62, .45, .30)), (.38, pale), (.41, rust), (.47, (.50, .24, .12)), (.50, pale), (.57, cream), (.60, rust), (.66, tan), (.71, pale), (.80, (.52, .40, .30)), (.93, (.28, .25, .25))])
    sx, sz = n.math("DIVIDE", n.math("SUBTRACT", s.outputs[0], -R * .34), R * .20), n.math("DIVIDE", n.math("SUBTRACT", s.outputs[2], -R * .30), R * .105)
    e = n.math("ADD", n.math("SQRT", n.math("ADD", n.math("MULTIPLY", sx, sx), n.math("MULTIPLY", sz, sz))), n.math("MULTIPLY", n.math("SUBTRACT", sw, .5), .5))
    spot = n.add("ShaderNodeMapRange", {"Value": e, "From Min": 1.0, "From Max": .72}).outputs[0]
    halo = n.add("ShaderNodeMapRange", {"Value": n.math("ABSOLUTE", n.math("SUBTRACT", e, 1.18)), "From Min": .22, "From Max": .05}).outputs[0]
    front = n.math("LESS_THAN", s.outputs[1], 0.0)
    col = n.add("ShaderNodeMix", {0: n.math("MULTIPLY", halo, n.math("MULTIPLY", front, .7)), 6: col, 7: (*pale, 1)}, data_type="RGBA").outputs[2]
    col = n.add("ShaderNodeMix", {0: n.math("MULTIPLY", spot, front), 6: col, 7: (.58, .150, .055, 1)}, data_type="RGBA").outputs[2]
    nr = n.add("ShaderNodeNewGeometry").outputs["Normal"]
    sunv = Vector((-.72, -.62, .30)).normalized()
    lit = n.add("ShaderNodeMapRange", {"Value": n.add("ShaderNodeVectorMath", {0: nr, 1: tuple(sunv)}, operation="DOT_PRODUCT").outputs["Value"], "From Min": -.10, "From Max": .95}, interpolation_type="SMOOTHSTEP").outputs[0]
    n.link(n.add("ShaderNodeEmission", {"Color": col, "Strength": n.math("MULTIPLY", lit, 1.15)}).outputs[0], jm.node_tree.nodes["Material Output"].inputs["Surface"])
    j = dr.ball("jupiter", R, jm, J, None, 1, 128)
    j.scale, j.rotation_euler, j.visible_shadow, j.visible_diffuse = (1, 1, .935), (0, .10, 0), False, False
    io = dr.ball("io", .55, st.surface("io", (.42, .30, .06), (.72, .60, .22), (.8, .9), 3, .4), (-7.6, 46, 21.5), None, 1, 32)
    st.key(io, "location", 0, (-7.6, 46, 21.5))
    st.key(io, "location", F, (-7.6 + .35 * F / fps, 46, 21.5))
    # plumes
    for k, (x, y, s, seed) in enumerate(((-3.6, 21, 1.0, 1), (2.7, 14, .62, 2))):
        q = random.Random(seed)
        J2 = [(q.random(), q.uniform(-1, 1)) for _ in range(22)]

        def place(i, t, x=x, y=y, s=s, J2=J2):
            u = (J2[i][0] + t * .22) % 1
            h = 7.8 * s * (1 - (1 - u) ** 1.7)
            return (x + J2[i][1] * s * 2.3 * u ** 1.5, y + .05 * i, land(x, y) + .1 + h, s * (.30 + 1.7 * u), (1 - u) ** .75 * min(1, u * 9))
        sun._gas(ctx, 22, place, 1.0, ((.72, .86, 1), (.90, .95, 1)), .62, 10 + seed)
    frost = st.surface("frost", (.70, .78, .88), (.90, .95, 1), (.4, .6), 4, 0)
    st.motes(120, ((-5, 5), (-3, 9), (.2, 6)), .011, frost, F, (.05, 0, -.16), 3)
    st.light("SUN", (-8, -7, 5.5), (0, 6, 1), 3.4, (1, .95, .88), .006)
    st.light("AREA", (2.8, 8, 7), (0, 1, .6), 230, (1, .72, .48), 4).visible_glossy = False
    st.light("AREA", (4.4, -4.4, 4.4), (0, -1, .8), 120, (.60, .74, 1), 2.4).visible_glossy = False
    st.camera((-.5, -8.2, 2.0), (.15, 2, 2.75), ctx.move, ctx.amount, F, 29, (1.2, 6, 2.4), 6)
    st.grade(bloom=.35, threshold=1.1, exposure=.10)


ALL = (blood_falls, ice_vein, buried_lake, microbes, ice_probe, europa)
DAY = ((1, .88, .72), (.58, .80, 1), .9)
DEEP = ((1, .84, .66), (.40, .78, 1), 1.1)
AMBER = ((1, .78, .54), (.42, 1, .78), 1.0)
SETS = {
    "blood_falls": dict(hero=(1.5, 5, 2.6), at=(-1.10, -2.6, None), scale=.80, yaw=26, look=(1.2, 6, 3.4), outfit="none", act="amazed", cam=((-.5, -8.4, 2.0), (.15, 2, 2.75), 29), calm=.35, front=dict(at=(-.85, -3.2, None), yaw=0), light=DAY),
    "ice_vein": dict(hero=(1.0, 2.5, 2.8), at=(-1.25, -2.5, None), scale=.78, yaw=28, look=(1.0, 2, 3.0), outfit="none", act="point", cam=((-.4, -8.2, 2.4), (.20, 1, 2.60), 30), calm=.35, front=dict(at=(-.9, -3.1, None), yaw=0), light=DAY),
    "buried_lake": dict(hero=(1.2, 4, 1.2), at=(-1.05, -2.3, .09), scale=.80, yaw=30, look=(1.4, 4, 1.8), outfit="none", act="amazed", cam=((-.4, -7.6, 1.9), (.15, 1, 2.05), 30), calm=.35, front=dict(at=(-.8, -2.9, .09), yaw=0), light=DEEP),
    "microbes": dict(hero=(1.3, 2.4, 3.1), at=(-1.10, -2.3, None), scale=.80, yaw=28, look=(1.2, 2.4, 3.3), outfit="none", act="amazed", cam=((-.4, -7.8, 2.2), (.15, 1, 2.60), 31), calm=.35, front=dict(at=(-.85, -2.9, None), yaw=0), light=AMBER),
    "ice_probe": dict(hero=(1.35, .7, 1.6), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.3, .7, 1.5), outfit="none", act="lean_in", cam=((-.5, -8.2, 2.1), (.15, 2, 2.35), 30), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY),
    "europa": dict(hero=(1.0, 6, 3.2), at=(-1.10, -2.5, None), scale=.80, yaw=26, look=(1.6, 8, 4.4), outfit="none", act="amazed", cam=((-.5, -8.2, 2.0), (.15, 2, 2.75), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=DEEP),
}
