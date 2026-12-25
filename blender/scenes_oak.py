"""The Oak Island money pit: three friends digging in 1795, the shaft in cross-section, the stone with the signs, the treasure people dream of, and the island today."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_ghost as gs
import scenes_green as gr
import scenes_sky as sky
import scenes_sun as sun
import studio as st

TAU = math.tau


def _get(name, *a, **k):
    return bpy.data.materials.get(name) or st.surface(name, *a, **k)


def _flat(x, y):
    return 1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.4) / 1.3) ** 2)


def _digger(loc, yaw, i, k=1.05, arms=((.6, .8), (.9, .6))):
    M = sun._folk()
    shirt = _get("linen", (.42, .39, .33), (.68, .65, .58), (.85, .97), 5, .5, 30)
    return sun._man(loc, yaw, (shirt, M["coat"][1], M["coat"][2])[i % 3], M["pants"], M["skin"], M["hat"], k, arms)


def _spade(parent, loc=(0, 0, 0), rot=(0, 0, 0)):
    e = st.empty("spade", loc, parent)
    e.rotation_euler = rot
    st.tube("shaft", [(0, 0, .55), (0, 0, 0), (0, 0, -.55)], .018, gs._wood("deadbranch", (.060, .042, .030), (.180, .135, .100)), e)
    st.tube("tee", [(-.09, 0, .55), (0, 0, .56), (.09, 0, .55)], .018, gs._wood("deadbranch", (.060, .042, .030), (.180, .135, .100)), e)
    st.box("blade", (.19, .02, .30), (0, 0, -.68), _get("wellsteel", (.12, .125, .13), (.30, .31, .33), (.35, .6), 5, .3, metallic=.5), .01, parent=e)
    return e


def oak_dig(ctx):
    """Oak Island, summer 1795: under a great oak with a pulley on its branch, three friends dig into a strange round hollow."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1795)
    sky._daysky((.040, .150, .450), (.86, .86, .74), .90, .30)
    grass = st.surface("islegrass", (.040, .075, .018), (.135, .190, .058), (.85, .98), 1.0, .9, 14)
    PX, PY, PR = 1.75, 2.5, 1.7

    def z(x, y):
        d = math.hypot(x - PX, y - PY)
        k = st.smooth((PR - d) / .38)
        return (.08 * st.fbm(x, y, 1.6, 6, 3) * _flat(x, y) + max(0, y - 10) * .05) * (1 - k) - .75 * k - .10 * math.exp(-((d - PR - .5) / .6) ** 2)
    st.terrain("clearing", 60, 620, z, grass, (0, 22))
    soil = _get("dugsoil", (.055, .034, .018), (.190, .125, .072), (.88, .98), 1.8, 1.2, 14)
    st.lathe("dugface", [(PR + .02, .0), (PR - .16, -.35), (PR - .22, -.74), (0, -.73)], soil, 60).location = (PX, PY, .0)
    slab = _get("flagstone", (.075, .072, .066), (.190, .182, .165), (.7, .9), 1.6, .8)
    for i in range(11):                                      # the ring of flat stones they found first
        a, d = r.uniform(0, TAU), r.uniform(.2, 1.1)
        o = st.rock("flag", (.34, .26, .07), slab, i, 3, .12)
        o.location, o.rotation_euler = (PX + d * math.cos(a), PY + d * math.sin(a), -.68), (0, 0, r.uniform(0, 3))
    for x, y, h, w in ((3.95, 3.3, .75, 1.0), (-.6, 4.1, .55, .9)):    # heaps of soil
        st.terrain("heap", 2.6 * w, 60, lambda a, b, x=x, y=y, h=h, w=w: z(a, b) - .06 + h * math.exp(-(((a - x) / w) ** 2 + ((b - y) / w) ** 2) * 1.8) * (1 + .25 * st.fbm(a, b, .5, 5, 4)), soil, (x, y))
    tufts = [dr.tuft("turf%d" % i, _get("grassblade", (.060, .100, .022), (.190, .255, .065), (.6, .85), 3, .3), 40, .15 + .06 * i, .18, i) for i in range(3)]
    for i in range(720):
        x, y = r.uniform(-8, 10), -3.6 + 15 * r.random() ** 1.5
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 > .7 and math.hypot(x - PX, y - PY) > PR + .15:
            dr.copy(tufts[i % 3], (x, y, z(x, y) - .01), (0, 0, r.uniform(0, 6)), r.uniform(.5, 1.25))
    # the great oak, one bough reaching over the hollow
    bark = _get("oakbark", (.040, .030, .022), (.130, .100, .076), (.85, .98), 5, 1.0, 14)
    T = (-1.35, 5.6)
    st.tube("boletrunk", [(T[0], T[1], -.3), (T[0] + .1, T[1], 1.6), (T[0] + .05, T[1], 3.4), (T[0] - .1, T[1] + .1, 5.2)], .48, bark, None, lambda u: 1.45 - .6 * u + .5 * max(0, .12 - u) * 6)
    st.tube("bough", [(T[0] + .05, T[1], 3.2), (T[0] + 1.1, T[1] - 1.1, 4.0), (PX - .4, PY + .8, 4.35), (PX + .9, PY - .1, 4.55), (PX + 2.0, PY - .4, 5.0)], .20, bark, None, lambda u: 1.3 - .85 * u)
    for i, p in enumerate((((T[0], T[1], 4.2), (T[0] - 1.3, T[1] - .3, 5.6), (T[0] - 2.6, T[1] - .5, 6.4)), ((T[0], T[1], 4.8), (T[0] + .9, T[1] + .3, 6.4), (T[0] + 1.8, T[1] + .5, 7.4)), ((T[0] - .1, T[1], 5.1), (T[0] - .4, T[1] + .4, 6.8), (T[0] - .6, T[1] + .5, 8.0)))):
        st.tube("limb", p, .20, bark, None, lambda u: 1.2 - .8 * u)
    leaf = _get("summerleaf", (.030, .070, .012), (.110, .185, .040), (.55, .8), 4, .3)
    v, f = [], []
    for c in range(78):
        q = Vector((T[0] + r.gauss(.5, 1.9), T[1] + r.gauss(-.2, 1.3), r.uniform(5.3, 8.6))) if c < 60 else Vector((r.uniform(PX - .5, PX + 2.6), PY + r.uniform(-.8, .4), r.uniform(4.75, 5.6)))
        for _ in range(420):
            p = q + Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .6))) * .40
            a = r.uniform(0, TAU)
            s, u = Vector((math.cos(a), math.sin(a), r.uniform(-.6, .6))) * .075, Vector((-math.sin(a), math.cos(a), r.uniform(-.6, .6))) * .046
            k = len(v)
            v.extend((tuple(p - s), tuple(p + u), tuple(p + s), tuple(p - u)))
            f.append((k, k + 1, k + 2, k + 3))
    st.mesh_obj("bigcrown", v, f, leaf, False)
    # pulley, rope and a bucket going up and down
    rope, wood = _get("hemprope", (.180, .130, .070), (.420, .330, .200), (.85, .98), 14, .6), gs._wood("deadbranch", (.060, .042, .030), (.180, .135, .100))
    BX, BY, BZ = PX + .15, PY + .35, 4.42
    st.tube("strop", [(BX, BY - .16, BZ + .02), (BX, BY, BZ + .22), (BX, BY + .16, BZ + .02), (BX, BY, BZ - .18), (BX, BY - .16, BZ + .02)], .03, rope)
    st.box("blockbody", (.16, .22, .34), (BX, BY, BZ - .36), wood, .03)
    b = st.empty("bucket", (BX, BY, 1))
    st.lathe("pail", [(0, 0), (.15, 0), (.19, .32), (.175, .32), (.14, .03), (0, .03)], wood, 30, b)
    for q in (.07, .25):
        st.lathe("hoop", [(.150 + q * .125, q - .02), (.162 + q * .125, q - .02), (.162 + q * .125, q + .02), (.150 + q * .125, q + .02)], _get("wellsteel", (.12, .125, .13), (.30, .31, .33), (.35, .6), 5, .3, metallic=.5), 30, b)
    st.lathe("load", [(0, .40), (.08, .38), (.17, .30), (0, .28)], soil, 24, b)
    st.tube("bail", [(-.18, 0, .30), (-.10, 0, .52), (0, 0, .58), (.10, 0, .52), (.18, 0, .30)], .012, rope, b)
    line = st.tube("hoist", [(0, 0, 0), (0, 0, .5), (0, 0, 1)], .014, rope)
    for q in range(0, F + 3, 3):
        t = q / fps
        h = .55 + 1.1 * (.5 - .5 * math.cos(t * .95))
        b.location, b.rotation_euler = (BX + .03 * math.sin(t * 1.7), BY, h), (0, .03 * math.sin(t * 1.7), 0)
        line.location, line.scale = (BX, BY, h + .56), (1, 1, BZ - .5 - h - .56)
        b.keyframe_insert("location", frame=q)
        line.keyframe_insert("location", frame=q)
        line.keyframe_insert("scale", frame=q)
    st.tube("haul", [(BX, BY, BZ - .45), (BX + 1.0, BY + .3, 2.9), (3.45, 3.0, 1.30)], .014, rope)
    # three friends: two in the hollow, one on the rope
    for i, (x, y, a) in enumerate(((1.05, 2.05, .9), (2.45, 2.2, -.8))):
        g, hh = _digger((x, y, -.68), a, i)
        sp = _spade(hh[1], (.02, -.08, -.42), (.3, 0, 0))
        for q in range(0, F + 3, 3):
            u = math.sin(q / fps * 2.1 + i * 2.2)
            g.rotation_euler = (.30 + .16 * u, .05 * u, a)
            sp.rotation_euler = (.55 + .30 * u, 0, 0)
            for s, e in enumerate(hh):
                e.parent.rotation_euler = (-.75 - .30 * u, 0, 0)
                e.parent.keyframe_insert("rotation_euler", frame=q)
            g.keyframe_insert("rotation_euler", frame=q)
            sp.keyframe_insert("rotation_euler", frame=q)
    g, hh = _digger((3.65, 2.95, z(3.65, 2.95)), -1.3, 2, 1.05, ((1.3, .5), (1.6, .3)))
    for q in range(0, F + 3, 3):
        u = math.sin(q / fps * .95 * 2)
        g.rotation_euler = (-.10 + .06 * u, 0, -1.3)
        g.keyframe_insert("rotation_euler", frame=q)
    # spruce wood behind, a glimpse of sea
    kinds = [sun._pine(i, _get("sprucefir", (.012, .036, .016), (.045, .098, .040), (.7, .9), 3, .5), bark) for i in range(3)]
    for i in range(46):
        x, y, k = r.uniform(-15, 17), r.uniform(12, 27), r.uniform(.75, 1.25)
        for o in kinds[i % 3]:
            dr.copy(o, (x, y, z(x, y) - .1), (0, 0, r.uniform(0, 6)), k)
    # lantern, jug and coats on the grass
    st.lathe("jug", [(0, 0), (.10, 0), (.15, .10), (.14, .22), (.075, .32), (.085, .40), (.07, .40), (.06, .32), (0, .1)], dr.clay_mat(), 32).location = (.10, 1.0, z(.1, 1.0))
    _spade(None, (3.05, .75, .42), (0, 1.15, .4))
    st.light("SUN", (-5.0, -4.4, 5.0), (0, 3, 0), 3.5, (1, .88, .66), .02)
    st.light("AREA", (-3.8, -4.6, 4.6), (.8, 1, .8), 170, (1, .90, .72), 2.6).visible_glossy = False
    st.light("AREA", (4.6, -4.4, 4.6), (1.2, 1, .8), 280, (.72, .84, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 3.0), (.25, 1.7, 2.25), ctx.move, ctx.amount, F, 29, (1.6, 2.2, 1.0), 5)
    st.grade((.80, .84, .70), 34, 150, .16, .5, 1.0, .02)


def pit_shaft(ctx):
    """The money pit cut open like a slice of cake: grass and tiny diggers at the top, a shaft going down through layer after layer of oak logs. show=flood: seawater bursts in and climbs up it."""
    F, fps, r, flood = ctx.frames, ctx.fps, random.Random(90), ctx.p.get("show", "logs") == "flood"
    sky._daysky((.030, .100, .300), (.70, .72, .66), .60, .35)
    TOP, X0, X1, YF = 6.5, .45, 2.95, 2.6
    m, n, b = st.material("earthcut")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.7, "Detail": 12, "Roughness": .68}).outputs[0]
    z = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    h = n.math("MULTIPLY", n.math("ADD", z, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), .9)), 1 / 7.0)
    band = n.ramp(h, [(.0, (.075, .080, .088)), (.17, (.120, .118, .112)), (.22, (.155, .095, .055)), (.42, (.235, .150, .085)), (.47, (.300, .220, .140)), (.68, (.185, .110, .060)), (.90, (.070, .044, .026)), (.95, (.035, .024, .015))])
    spk = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 9.0, "Detail": 8, "Roughness": .7}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: .55, 6: band, 7: n.ramp(spk, [(.35, (.20, .20, .20)), (.65, (1.0, 1.0, 1.0))])}, data_type="RGBA", blend_type="MULTIPLY").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .92
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", a, spk), "Strength": .7, "Distance": .12}).outputs[0], b.inputs["Normal"])

    def face(x, zz):
        return YF + .22 * st.fbm(x, zz, 1.1, 6, 5) + .06 * st.fbm(x, zz, .3, 4, 6)
    for lo, hi, N in ((-9, X0, 130), (X1, 11, 110)):         # cut face either side of the shaft
        M_ = 110
        v = [(lo + (hi - lo) * i / N, face(lo + (hi - lo) * i / N, TOP * j / M_ - .2 * (1 - j / M_)), -.2 + (TOP + .2) * j / M_) for j in range(M_ + 1) for i in range(N + 1)]
        st.mesh_obj("cutface", v, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(M_) for i in range(N)], m)
    for x, s in ((X0, 1), (X1, -1)):                         # shaft sides and back
        v = [(x + .06 * st.fbm(q * .3, j * .2, .5, 4, 3 + s), YF - .1 + 2.4 * q / 12, -.2 + (TOP + .2) * j / 60) for j in range(61) for q in range(13)]
        st.mesh_obj("shaftside", v, [(j * 13 + q, j * 13 + q + 1, (j + 1) * 13 + q + 1, (j + 1) * 13 + q) for j in range(60) for q in range(12)], m)
    v = [(X0 + (X1 - X0) * i / 40, YF + 2.2 + .12 * st.fbm(i * .2, j * .2, .6, 5, 9), -.2 + (TOP + .2) * j / 90) for j in range(91) for i in range(41)]
    st.mesh_obj("shaftback", v, [(j * 41 + i, j * 41 + i + 1, (j + 1) * 41 + i + 1, (j + 1) * 41 + i) for j in range(90) for i in range(40)], m)
    grass = st.surface("islegrass", (.040, .075, .018), (.135, .190, .058), (.85, .98), 1.0, .9, 14)
    for lo, hi in ((-14, X0), (X1, 16)):
        st.box("turf", (hi - lo, 14, .16), ((lo + hi) / 2, YF + 7.0, TOP + .02), grass, .03)
    st.box("turf", (X1 - X0 + .1, 11.6, .16), ((X0 + X1) / 2, YF + 8.2, TOP + .02), grass, .03)
    tufts = [dr.tuft("turf%d" % i, _get("grassblade", (.060, .100, .022), (.190, .255, .065), (.6, .85), 3, .3), 40, .16 + .06 * i, .18, i) for i in range(3)]
    for i in range(170):
        x = r.uniform(-7, 9)
        y = YF + r.random() ** 2 * 5 + .1
        if not X0 - .1 < x < X1 + .1:
            dr.copy(tufts[i % 3], (x, y, TOP + .08), (0, 0, r.uniform(0, 6)), r.uniform(.5, 1.1))
    root = gs._wood("rootwood", (.055, .036, .022), (.170, .118, .075))
    for i in range(34):                                      # roots hanging out of the topsoil
        x = r.choice((r.uniform(-6, X0 - .2), r.uniform(X1 + .2, 8)))
        L = r.uniform(.3, 1.2)
        st.tube("root", [(x, face(x, TOP) + .1, TOP - .05), (x + r.uniform(-.2, .2), face(x, TOP) - .10, TOP - L * .5), (x + r.uniform(-.4, .4), face(x, TOP - L) - .05, TOP - L)], .022, root, None, lambda u: 1.3 - 1.1 * u)
    stone = _get("flagstone", (.075, .072, .066), (.190, .182, .165), (.7, .9), 1.6, .8)
    for i in range(70):                                      # boulders and pebbles held in the cut
        x, zz = r.choice((r.uniform(-7, X0 - .2), r.uniform(X1 + .2, 9))), r.uniform(.1, TOP - .7)
        q = r.choice((.06, .09, .14, .24)) * r.uniform(.8, 1.3)
        st.rock("held", (q, q * .7, q * .8), stone, i % 9, 3, .28).location = (x, face(x, zz) - .01, zz)
    # platforms of oak logs, one below another
    log, end = gs._wood("oaklog", (.080, .050, .028), (.250, .165, .098)), _get("logend", (.230, .155, .090), (.430, .320, .205), (.8, .95), 9, .4)
    levels = [5.45, 4.45, 3.45, 2.45, 1.45]
    broken = levels[-2:] if flood else ()
    for j, L in enumerate(levels):
        for i in range(8):
            y = YF - .02 + i * .27
            if L in broken and i % 3 != 2:
                continue
            q = .125 * r.uniform(.88, 1.08)
            tilt = r.uniform(-.02, .02)
            st.tube("log", [(X0 - .16, y, L - tilt), ((X0 + X1) / 2, y, L), (X1 + .16, y, L + tilt)], q, log)
    # diggers with a windlass on top
    st.tube("windlass", [(X0 - .3, YF + .9, TOP + 1.05), ((X0 + X1) / 2, YF + .9, TOP + 1.05), (X1 + .3, YF + .9, TOP + 1.05)], .10, log)
    for x in (X0 - .25, X1 + .25):
        for s in (-1, 1):
            st.tube("trestle", [(x, YF + .9 + s * .5, TOP + .05), (x, YF + .9 + s * .2, TOP + .65), (x, YF + .9 - s * .06, TOP + 1.18)], .055, log)
    crank = st.empty("crank", (X1 + .3, YF + .9, TOP + 1.05))
    st.tube("crankarm", [(0, 0, 0), (.06, 0, .15), (.08, 0, .32), (.28, 0, .33)], .025, _get("wellsteel", (.12, .125, .13), (.30, .31, .33), (.35, .6), 5, .3, metallic=.5), crank)
    st.key(crank, "rotation_euler", 0, 0, 0)
    st.key(crank, "rotation_euler", F, 1.9 * F / fps, 0)
    for i, (x, a) in enumerate(((X1 + .85, -1.5), (X0 - .9, 1.3))):
        g, hh = _digger((x, YF + .75, TOP + .09), a, i, .95, ((1.3, .4), (1.2, .5)))
        gr._breathe(ctx, g, i, .03, .05)
    rope = _get("hemprope", (.180, .130, .070), (.420, .330, .200), (.85, .98), 14, .6)
    CX = (X0 + X1) / 2
    # what is in the shaft
    if not flood:
        dz = levels[-1] + .13
        g, hh = _digger((CX - .45, YF + .75, dz), -.5, 0, .62)
        sp = _spade(hh[1], (.02, -.08, -.42), (.3, 0, 0))
        for q in range(0, F + 3, 3):
            u = math.sin(q / fps * 2.3)
            g.rotation_euler = (.28 + .16 * u, 0, -.5)
            for e in hh:
                e.parent.rotation_euler = (-.75 - .30 * u, 0, 0)
                e.parent.keyframe_insert("rotation_euler", frame=q)
            g.keyframe_insert("rotation_euler", frame=q)
        st.tube("line", [(CX + .55, YF + .9, TOP + 1.0), (CX + .55, YF + .9, 4), (CX + .55, YF + .9, dz + .95)], .014, rope)
        pail = st.empty("pail", (CX + .55, YF + .9, dz + .35))
        st.lathe("pailbody", [(0, 0), (.13, 0), (.17, .28), (.155, .28), (.12, .03), (0, .03)], log, 28, pail)
        st.tube("bail", [(-.16, 0, .27), (0, 0, .60), (.16, 0, .27)], .012, rope, pail)
        lamps = [(X1 - .28, YF + .35, L + .13) for L in levels]
    else:
        # sea water bursting from the side, filling the shaft from below
        wmat, wn, wb = st.material("shaftwater")
        wb.inputs["Base Color"].default_value = (.018, .105, .125, 1)
        wb.inputs["Roughness"].default_value = .08
        co = wn.add("ShaderNodeTexCoord").outputs["Object"]
        k = wn.add("ShaderNodeTexNoise", {"Vector": co, "W": 0.0, "Scale": 2.6, "Detail": 8, "Roughness": .62, "Distortion": .8}, noise_dimensions="4D")
        for q in (0, F):
            k.inputs["W"].default_value = .7 * q / fps
            k.inputs["W"].keyframe_insert("default_value", frame=q)
        foam = wn.add("ShaderNodeMapRange", {"Value": k.outputs[0], "From Min": .58, "From Max": .72}).outputs[0]
        wn.link(wn.add("ShaderNodeMix", {0: wn.math("MULTIPLY", foam, .30), 6: (.008, .046, .052, 1), 7: (.52, .68, .70, 1)}, data_type="RGBA").outputs[2], wb.inputs["Base Color"])
        wb.inputs["Alpha"].default_value = .72
        wn.link(wn.add("ShaderNodeBump", {"Height": k.outputs[0], "Strength": .4, "Distance": .15}).outputs[0], wb.inputs["Normal"])
        W, D = X1 - X0 - .10, 2.2
        N = 26
        v = [(X0 + .05 + W * i / N, YF + .02, (j / 12)) for j in range(13) for i in range(N + 1)] + [(X0 + .05 + W * i / N, YF + .02 + D * j / 10, 1.0) for j in range(11) for i in range(N + 1)]
        fc = [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(12) for i in range(N)]
        o0 = 13 * (N + 1)
        fc += [(o0 + j * (N + 1) + i, o0 + j * (N + 1) + i + 1, o0 + (j + 1) * (N + 1) + i + 1, o0 + (j + 1) * (N + 1) + i) for j in range(10) for i in range(N)]
        w = st.mesh_obj("water", v, fc, wmat)

        def level(t):
            return .9 + 3.7 * st.smooth(t / 6.5) + .05 * math.sin(t * 3)
        for q in range(0, F + 3, 3):
            w.scale = (1, 1, level(q / fps))
            w.keyframe_insert("scale", frame=q)
        # jets from both walls
        jet, jn, jb = st.material("jetwater")
        c = jn.add("ShaderNodeTexNoise", {"Vector": jn.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 6, "Detail": 7, "Roughness": .7}).outputs[0]
        jn.link(jn.ramp(c, [(.36, (.080, .240, .270)), (.58, (.620, .760, .780))]), jb.inputs["Base Color"])
        jb.inputs["Roughness"].default_value = .15
        drop = dr.hide(dr.ball("splashdrop", 1, jet, (0, 0, 0), None, 1, 10))
        for q, (x, s, zz) in enumerate(((X0, 1, 5.05), (X1, -1, 4.10), (X0, 1, 3.05))):
            pts = [(x + s * (1.05 * u - .05), YF + .35, zz + .1 - 2.9 * u ** 2.2) for u in [i / 10 for i in range(11)]]
            t_ = st.tube("jet", pts, .075, jet, None, lambda u: 1.3 - .75 * u)
            dr.swing(t_, ctx, .02, 5, q, 1)
            st.lathe("hole", [(0, .02), (.20, .02), (.24, 0), (0, 0)], _get("aperture", (.004, .004, .005), (.012, .012, .014), (.7, .9)), 24).location = (x, YF + .3, zz)
            for i in range(70):
                ph, v0 = r.random(), r.uniform(.8, 2.1)
                o = dr.copy(drop, (0, 0, 0), (0, 0, 0), .02)
                k_ = r.uniform(.012, .042)
                for f_ in range(0, F + 3, 3):
                    u = (f_ / fps * 1.3 + ph) % 1
                    o.location = (x + s * v0 * u * .9, YF - .05 + .3 * math.sin(i), zz + .12 + .5 * u - 2.6 * u * u)
                    e_ = k_ * st.smooth((1 - u) / .2) + .0005
                    o.scale = (e_, e_, e_ * 1.6)
                    o.keyframe_insert("location", frame=f_)
                    o.keyframe_insert("scale", frame=f_)
        for i in range(5):                                  # broken logs and a hat, riding up
            o = st.empty("floater", (0, 0, 0))
            if i < 4:
                st.tube("floatlog", [(-.55, 0, 0), (0, 0, .01), (.45, 0, 0)], .10, log, o)
            else:
                st.lathe("hat", [(0, .17), (.10, .165), (.125, .12), (.135, .02), (.25, .0), (.255, -.012), (0, -.012)], sun._folk()["hat"], 30, o)
            for q in range(0, F + 3, 3):
                t = q / fps
                o.location = (X0 + .6 + .42 * i % 1.6 + .05 * math.sin(t + i), YF + .4 + .35 * (i % 3), level(t) + .02 + .03 * math.sin(t * 2.6 + i))
                o.rotation_euler = (.1 * math.sin(t * 2 + i), .14 * math.sin(t * 1.7 + i), i * 1.1 + .1 * t)
                o.keyframe_insert("location", frame=q)
                o.keyframe_insert("rotation_euler", frame=q)
        lamps = [(X1 - .28, YF + .35, L + .13) for L in levels[:2]]
    for i, p in enumerate(lamps):
        st.lathe("lampbase", [(0, 0), (.07, 0), (.07, .03), (.05, .05), (.05, .20), (.07, .22), (.03, .28), (0, .28)], _get("lampbrass", (.33, .21, .06), (.60, .42, .15), (.2, .35), 5, .2, metallic=1), 20).location = p
        dr.flame(ctx, (p[0], p[1] - .06, p[2] + .06), .10, 26, None, i)
    if flood:
        q = st.light("POINT", (CX, YF - .5, 3.2), (0, 0, 0), 60, (.55, .85, 1), .5)
        q.visible_camera = q.visible_glossy = False
    # the floor we stand on: spilled earth
    fl = _get("dugsoil", (.055, .034, .018), (.190, .125, .072), (.88, .98), 1.8, 1.2, 14)
    st.terrain("spoil", 30, 420, lambda x, y: .10 * st.fbm(x, y, 1.3, 6, 4) * _flat(x, y) + .5 * st.smooth((y - 1.4) / 1.4) * (.5 + .5 * st.fbm(x, y, .9, 5, 7)) * (0 if X0 < x < X1 else 1), fl, (0, 2))
    for i in range(110):
        q = r.choice((.04, .07, .12, .22)) * r.uniform(.8, 1.3)
        x, y = r.uniform(-6, 8), r.uniform(-3.6, 2.2)
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 > 1:
            st.rock("clod", (q, q * .8, q * .7), fl if i % 3 else stone, i % 9, 3, .35).location = (x, y, .02)
    st.light("SUN", (-4.0, -5.0, 6.4), (0, 3, 1.5), 2.6, (1, .88, .70), .03)
    st.light("AREA", (-3.8, -4.8, 4.8), (.8, 1.4, 1.2), 330, (1, .84, .62), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -3.6, 5.4), (1.4, 2, 2.5), 330, (.62, .76, 1), 3).visible_glossy = False
    st.camera((-.5, -8.6, 2.6), (.40, 1.7, 3.05), ctx.move, ctx.amount, F, 27, (1.7, 2.6, 3.0), 7)
    st.grade((.60, .62, .58), 40, 160, .10, .5, 1.0, .06)


def stone_signs(ctx):
    """A bookbinder's shop by lamplight: the flat stone from the pit stands on the bench, covered in small carved signs nobody could check later."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(80)
    st.world_color((.028, .022, .018), .4)
    floor, wall, wood = gs._planks("mapfloor", (.060, .034, .020), (.190, .120, .074), .24), st.surface("shopwall", (.070, .100, .086), (.160, .205, .175), (.85, .97), 1.2, .3), gs._wood("benchoak", (.075, .046, .026), (.225, .150, .092))
    st.box("floor", (16, 16, .1), (0, 3, -.05), floor, 0)
    st.box("wall", (16, .2, 9), (0, 7.0, 4.5), wall, 0)
    st.box("dado", (16, .06, 1.2), (0, 6.88, .6), gs._wood("mapdado", (.055, .030, .017), (.170, .100, .058)), .01)
    TX, TY, top = 1.25, 1.9, .98
    st.box("bench", (4.6, 1.5, .12), (TX, TY, top - .06), wood, .02)
    for x in (-2.0, 2.0):
        for y in (-.55, .55):
            st.box("leg", (.15, .15, top - .1), (TX + x, TY + y, (top - .1) / 2), wood, .02)
    # the stone
    S_ = st.empty("signstone", (TX - .05, TY + .15, top))
    S_.rotation_euler = (-.16, 0, .05)
    sm = _get("porphyry", (.060, .066, .062), (.185, .195, .180), (.55, .8), 2.2, .7, 26)
    v, W, H = [], 1.18, 1.62
    N, M_ = 60, 44
    for j in range(M_ + 1):
        for i in range(N + 1):
            u, q = i / N * 2 - 1, j / M_
            ex = 1 + .035 * st.fbm(q * 4, 1 if u > 0 else 3, .5, 5, 4) - .10 * max(0, q - .8) ** 1.0 - .05 * max(0, .12 - q)
            zz = H * q * (1 + .04 * st.fbm(u * 2, 5, .5, 5, 6)) if q > .6 else H * q
            v.append((W * u * ex, -.11 + .012 * st.fbm(u * 4, q * 5, .3, 6, 2) + .10 * max(0, abs(u) - .93) / .07 + .10 * max(0, q - .95) / .05, zz))
    o = st.mesh_obj("slab", v, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(M_) for i in range(N)], sm, True, S_)
    q = o.modifiers.new("t", "SOLIDIFY")
    q.thickness, q.offset = .24, -1
    cut = _get("cutmark", (.300, .290, .250), (.520, .500, .430), (.8, .95), 9, .4)
    glow = st.glow("cutglow", (1, .66, .26), 1.5)
    s_ = .085

    def tri(up=1):
        return [[(-s_, -s_ * up), (s_, -s_ * up), (0, s_ * up), (-s_, -s_ * up)]]
    ring = [[(s_ * math.cos(TAU * i / 14), s_ * math.sin(TAU * i / 14)) for i in range(15)]]
    glyphs = [tri(), ring, [[(-s_, 0), (s_, 0)], [(0, -s_), (0, s_)]], [[(-s_, -s_), (s_, s_)], [(-s_, s_), (s_, -s_)]], tri(-1), ring + [[(-.01, 0), (.01, 0)]], [[(-s_, -s_), (s_, -s_), (s_, s_), (-s_, s_), (-s_, -s_)]], [[(-s_, s_ * .5), (s_, s_ * .5)], [(-s_, -s_ * .5), (s_, -s_ * .5)]], [[(-s_, s_), (-s_, -s_), (s_, -s_)]], [[(-.012, 0), (.012, 0)], [(-s_, 0), (-s_ + .02, 0)], [(s_ - .02, 0), (s_, 0)]], tri() + [[(-s_, s_ * 1.4), (s_, s_ * 1.4)]]]
    k = 0
    for row in range(4):
        for col_ in range(8):
            x, z = -.86 + .245 * col_ + .02 * r.uniform(-1, 1), 1.30 - .31 * row + .02 * r.uniform(-1, 1)
            if row == 3 and col_ > 5:
                continue
            t0 = .25 + .10 * k
            for path in glyphs[(k * 7 + row) % len(glyphs)]:
                pts = [(x + a, -.128, z + c) for a, c in path]
                if len(pts) == 2:
                    pts.insert(1, tuple((a + c) / 2 for a, c in zip(*pts)))
                st.tube("mark", pts, .013, cut, S_)
                g = st.tube("marklight", [(a, b_ - .006, c) for a, b_, c in pts], .0085, glow, S_)
                for f_, sc in ((0, .0), (max(1, int(t0 * fps)), .0), (int(t0 * fps) + 8, 1.0)):    # they light one after another
                    g.scale = (1, 1, 1) if sc else (.0001, .0001, .0001)
                    g.keyframe_insert("scale", frame=f_)
            k += 1
    for x in (-.8, .8):                                      # wooden wedges holding it up
        st.box("wedge", (.22, .55, .12), (TX - .05 + x, TY - .02, top + .06), wood, .02, (0, 0, .1 * x))
    # lamp, magnifier, books and tools
    brass = _get("lampbrass", (.33, .21, .06), (.60, .42, .15), (.2, .35), 5, .2, metallic=1)
    L = (TX + 1.75, TY - .15, top)
    st.lathe("oillamp", [(0, 0), (.16, 0), (.17, .03), (.06, .08), (.05, .16), (.13, .24), (.14, .30), (.06, .36), (.05, .40), (0, .40)], brass, 36).location = L
    st.lathe("chimney", [(.055, .40), (.085, .50), (.06, .66), (.045, .84)], dr.glass("labglass", (.88, .97, .95), .9), 30).location = L
    dr.flame(ctx, (L[0], L[1], L[2] + .43), .12, 60, None, 3)
    leather = [_get("leather%d" % i, a, b_, (.4, .7), 5, .5, 20) for i, (a, b_) in enumerate((((.110, .030, .018), (.260, .085, .050)), ((.030, .055, .040), (.090, .150, .110)), ((.120, .080, .035), (.300, .215, .110)), ((.030, .034, .060), (.095, .105, .175))))]
    page = _get("armyform", (.58, .54, .43), (.80, .76, .64), (.85, .97), 3, .1)

    def book(x, y, z, w, d, h, a, i, up=False):
        e = st.empty("book", (x, y, z))
        e.rotation_euler = (0, 0, a)
        if up:
            st.box("cover", (w, d, h), (0, 0, h / 2), leather[i % 4], .008, parent=e)
            for q in (.2, .5, .8):
                st.box("rib", (w * 1.02, .012, .012), (0, -d / 2, h * q), leather[(i + 1) % 4] if q == .5 else brass, 0, parent=e)
        else:
            st.box("cover", (w, d, h), (0, 0, h / 2), leather[i % 4], .008, parent=e)
            st.box("pages", (w * .97, d * .98, h * .72), (.012, -.012, h / 2), page, .004, parent=e)
    z = top
    for i in range(5):
        book(TX - 1.80 + .03 * math.sin(i * 3), TY + .05, z, .52, .38, .09 + .02 * (i % 3), .2 * math.sin(i * 2), i)
        z += .09 + .02 * (i % 3)
    book(TX + 1.15, TY - .45, top, .44, .32, .07, .4, 2)
    st.tube("awl", [(TX + .55, TY - .55, top + .02), (TX + .75, TY - .50, top + .02), (TX + .95, TY - .46, top + .02)], .016, brass)
    for i in range(6):
        st.box("paper", (.30, .42, .003), (TX - .9 + .28 * i * .6, TY - .50 + .04 * math.sin(i), top + .003 + .003 * i), page, 0, (0, 0, .4 * math.sin(i * 5)))
    g, hh = sun._man((3.75, 2.55, 0), -.95, _get("shopcoat", (.060, .045, .035), (.160, .125, .100), (.85, .97), 4, .5, 26), sun._folk()["pants"], sun._folk()["skin"], sun._folk()["hat"], 1.10, ((1.1, 1.2), (.5, .7)), sun._folk()["beard"])
    for o in list(g.children):
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o, do_unlink=True)
    dr.ball("hair", .132, _get("greyhair", (.24, .23, .21), (.46, .44, .41), (.7, .9), 20, .7), (0, .02, 1.76), g, 1.0, 22)
    st.lathe("lensrim", [(.10, -.012), (.12, -.012), (.12, .012), (.10, .012), (.10, -.012)], brass, 36, hh[0]).location = (0, -.10, -.42)
    gr._breathe(ctx, g, 2, .015, .04)
    for row in range(3):                                    # shelves of books behind
        z = 2.35 + row * .82
        st.box("shelf", (6.6, .36, .06), (.6, 6.72, z), wood, .01)
        x = -2.6
        while x < 3.8:
            w = r.uniform(.07, .16)
            book(x + w / 2, 6.70, z + .03, w, .28, r.uniform(.44, .64), 0, r.randrange(4), True)
            x += w + .006 + (.3 if r.random() < .06 else 0)
    st.box("press", (1.0, .8, .10), (-2.9, 5.2, .90), wood, .02)
    st.box("press", (1.0, .8, .10), (-2.9, 5.2, 1.45), wood, .02)
    for s in (-1, 1):
        st.tube("screw", [(-2.9 + s * .38, 5.2, .3), (-2.9 + s * .38, 5.2, 1.1), (-2.9 + s * .38, 5.2, 1.9)], .045, wood)
        st.box("pressleg", (.12, .7, .86), (-2.9 + s * .42, 5.2, .43), wood, .02)
    book(-2.9, 5.2, .95, .6, .45, .16, 0, 0)
    st.light("AREA", (-3.8, -4.4, 4.6), (.8, 1.2, 1.4), 220, (1, .82, .58), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -2.2, 5.2), (1.2, 2.2, 1.4), 200, (.52, .68, 1), 3).visible_glossy = False
    st.light("AREA", (-.2, 2.4, 5.4), (1.0, 6.8, 2.6), 170, (1, .78, .50), 2).visible_glossy = False
    st.motes(60, ((-3, 5), (-1, 6), (.6, 5)), .005, st.glow("halldust", (1, .82, .55), 1.6), F, (.05, 0, .02), 5)
    st.camera((-.5, -7.8, 2.2), (.25, 1.7, 2.25), ctx.move, ctx.amount, F, 28, (1.2, 1.9, 1.7), 5)
    st.grade(bloom=.6, threshold=.95, exposure=.16)


def treasure_vault(ctx):
    """What people imagine at the bottom: an oak-walled vault, chests spilling gold, a crown, a chalice and crates of books, lit by one lantern."""
    F, r = ctx.frames, random.Random(7)
    st.world_color((.014, .012, .010), .3)
    log, soil = gs._wood("oaklog", (.080, .050, .028), (.250, .165, .098)), _get("dugsoil", (.055, .034, .018), (.190, .125, .072), (.88, .98), 1.8, 1.2, 14)
    st.terrain("vaultfloor", 18, 300, lambda x, y: .07 * st.fbm(x, y, .9, 6, 4) * _flat(x, y), soil, (0, 3))
    for i in range(24):                                      # log walls and roof
        st.tube("walllog", [(-6, 6.6, .18 + i * .30), (.5, 6.6, .18 + i * .30), (7, 6.6, .18 + i * .30)], .165 * r.uniform(.94, 1.04), log)
        for x in (-4.4, 5.6):
            st.tube("sidelog", [(x, -6, .18 + i * .30), (x, 0, .18 + i * .30), (x, 7, .18 + i * .30)], .165, log)
    for i in range(13):
        st.tube("rooflog", [(-6, -4 + i * .9, 5.9), (.5, -4 + i * .9, 5.8), (7, -4 + i * .9, 5.9)], .22, log)
    for x in (-2.7, .6, 3.9):
        st.box("prop", (.34, .34, 5.9), (x, 6.1, 2.95), log, .04)
    gold = _get("gilt", (.46, .29, .06), (.80, .56, .17), (.18, .32), 4, .1, metallic=1)
    iron = _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4)
    coin = dr.hide(st.lathe("coin", [(0, .010), (.048, .010), (.052, .013), (.056, .010), (.056, -.010), (.052, -.013), (.048, -.010), (0, -.010)], gold, 20))
    silver = _get("oldsilver", (.34, .34, .33), (.66, .65, .62), (.2, .4), 5, .3, metallic=1)

    def chest(x, y, a, k, i, open_=1.9):
        e = st.empty("chest", (x, y, .03))
        e.rotation_euler, e.scale = (0, 0, a), (k,) * 3
        st.box("chestfront", (1.5, .06, .62), (0, -.42, .33), log, .015, parent=e)
        st.box("chestback", (1.5, .06, .62), (0, .42, .33), log, .015, parent=e)
        for s in (-1, 1):
            st.box("chestend", (.06, .84, .62), (s * .72, 0, .33), log, .015, parent=e)
        st.box("chestfloor", (1.45, .84, .05), (0, 0, .05), log, 0, parent=e)
        lid = st.empty("lid", (0, .44, .65), e)
        lid.rotation_euler = (-open_, 0, 0)
        n_ = 12
        v = [(sx * .77, -.90 * j / n_ + .0, .30 * math.sin(math.pi * j / n_) ** .7) for j in range(n_ + 1) for sx in (-1, 1)]
        o = st.mesh_obj("lidskin", v, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(n_)], log, True, lid)
        o.modifiers.new("t", "SOLIDIFY").thickness = .05
        for bx in (-.55, 0, .55):
            st.box("strap", (.09, .075, .64), (bx, -.42, .33), iron, .005, parent=e)
            st.tube("lidstrap", [(bx, -.90 * j / n_, .30 * math.sin(math.pi * j / n_) ** .7 + .012) for j in range(n_ + 1)], .028, iron, lid)
        st.box("lock", (.20, .05, .22), (0, -.475, .50), gold, .02, parent=e)
        for j in range(230):                                 # heaped coins
            u, q = r.uniform(-.64, .64), r.uniform(-.36, .36)
            z = .52 + .30 * (1 - (u / .72) ** 2) * (1 - (q / .46) ** 2) + r.uniform(-.03, .02)
            o = dr.copy(coin, (u, q, z), (r.uniform(-.7, .7), r.uniform(-.7, .7), r.uniform(0, 3)), 1.0)
            o.parent = e
            if j % 9 == 0:
                o.data = o.data.copy()
                o.data.materials.clear()
                o.data.materials.append(silver)
        st.box("fill", (1.3, .74, .36), (0, 0, .30), gold, .05, parent=e)
        return e
    chest(1.25, 1.55, -.12, 1.22, 0)
    chest(3.35, 3.1, -.5, 1.05, 1, 1.7)
    chest(-1.2, 4.4, .35, 1.0, 2, 2.0)
    for i in range(420):                                     # spilled over the floor
        a, d = r.uniform(0, TAU), 1.7 * r.random() ** .7
        x, y = 1.25 + d * 1.25 * math.cos(a), .75 + d * .75 * math.sin(a)
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 > 1:
            dr.copy(coin, (x, y, .05 + max(0, .16 * (1 - d / .9)) * r.random()), (r.uniform(-.35, .35), r.uniform(-.35, .35), 0), 1.0)
    # a crown, a chalice, goblets, candlesticks, pearls
    C = st.empty("crown", (.35, .50, .12))
    C.rotation_euler = (.16, -.12, .3)
    v, n_ = [], 48
    for j in range(n_):
        a = TAU * j / n_
        k = j % 6
        v += [(.20 * math.cos(a), .20 * math.sin(a), 0), (.225 * math.cos(a), .225 * math.sin(a), .15 + (.15 if k == 3 else .07 if k in (2, 4) else 0))]
    st.mesh_obj("crownband", v, [(2 * j, (2 * j + 2) % (2 * n_), (2 * j + 3) % (2 * n_), 2 * j + 1) for j in range(n_)], gold, False, C).modifiers.new("t", "SOLIDIFY").thickness = .012
    for j in range(8):
        a = TAU * (j * 6 + 3) / n_
        dr.ball("pearl", .022, _get("pearl", (.52, .50, .46), (.74, .72, .68), (.1, .2), 3, 0), (.228 * math.cos(a), .228 * math.sin(a), .315), C, 1, 12)
        dr.ball("gem", .026, _get("gem%d" % (j % 2), *(((.20, .004, .008), (.42, .015, .025)), ((.004, .05, .18), (.015, .13, .40)))[j % 2], (.02, .06)), (.216 * math.cos(a), .216 * math.sin(a), .06), C, 1, 12)
    st.lathe("chalice", [(0, .03), (.17, .025), (.18, 0), (.17, .04), (.05, .08), (.035, .20), (.06, .24), (.035, .28), (.06, .33), (.16, .42), (.185, .60), (.170, .60), (.145, .44), (0, .36)], gold, 44).location = (2.35, .25, .03)
    for x, y, a in ((2.75, .75, .6), (.0, 1.35, 2.2)):
        o = st.lathe("goblet", [(0, .02), (.10, .015), (.11, 0), (.03, .04), (.025, .16), (.10, .24), (.115, .36), (.105, .36), (.09, .25), (0, .19)], silver, 32)
        o.location, o.rotation_euler = (x, y, .13), (math.pi / 2 - .1, 0, a)
    for i in range(34):
        u = i / 34
        dr.ball("pearl", .024, _get("pearl", (.52, .50, .46), (.74, .72, .68), (.1, .2), 3, 0), (1.55 + .55 * u, -.05 + .22 * math.sin(u * 8), .055), None, 1, 12)
    # crates and barrels at the back
    for i, (x, y, z, s) in enumerate(((-2.9, 5.4, .45, .9), (-3.6, 4.6, .40, .8), (4.7, 5.2, .5, 1.0), (4.5, 5.3, 1.4, .8), (-2.8, 5.4, 1.3, .7))):
        st.box("crate", (s, s, s), (x, y, z), gs._planks("cratewood", (.085, .058, .036), (.240, .175, .115), .16), .02, (0, 0, .2 * math.sin(i * 3)))
    for x, y in ((2.1, 5.3), (1.3, 5.5)):
        st.lathe("barrel", [(0, 0), (.30, 0), (.38, .45), (.30, .92), (0, .92)], log, 36).location = (x, y, .02)
        for q, R in ((.10, .325), (.30, .37), (.64, .37), (.84, .325)):
            st.lathe("hoop", [(R, q - .025), (R + .012, q - .025), (R + .012, q + .025), (R, q + .025)], iron, 36).location = (x, y, .02)
    # one lantern, hanging
    st.tube("chain", [(1.55, 1.0, 4.0), (1.55, 1.0, 4.9), (1.55, 1.0, 5.8)], .012, iron)
    st.lathe("lantern", [(0, .62), (.06, .56), (.22, .46), (.20, .44), (0, .46)], iron, 6).location = (1.55, 1.0, 3.4)
    st.lathe("lanternfoot", [(0, .05), (.17, .04), (.17, 0), (0, 0)], iron, 6).location = (1.55, 1.0, 3.4)
    for i in range(6):
        a = TAU * i / 6
        st.tube("lanternbar", [(1.55 + .16 * math.cos(a), 1 + .16 * math.sin(a), 3.42), (1.55 + .18 * math.cos(a), 1 + .18 * math.sin(a), 3.64), (1.55 + .20 * math.cos(a), 1 + .20 * math.sin(a), 3.86)], .010, iron)
    dr.flame(ctx, (1.55, 1.0, 3.46), .20, 230, None, 4)
    st.light("AREA", (-3.6, -4.6, 4.4), (.4, .2, .7), 170, (1, .80, .54), 2.2).visible_glossy = False
    st.light("AREA", (4.4, -3.2, 4.8), (1.2, 1.6, .8), 150, (.50, .64, 1), 2.6).visible_glossy = False
    q = st.light("AREA", (1.2, -1.2, 4.6), (1.3, 1.6, .5), 160, (1, .86, .60), .9)
    q.visible_camera = False
    st.motes(90, ((-3, 5), (-1, 6), (.3, 5)), .006, st.glow("golddust", (1, .80, .40), 2.4), F, (.04, 0, .05), 5)
    st.camera((-.5, -8.0, 2.4), (.25, 1.7, 2.15), ctx.move, ctx.amount, F, 29, (1.3, 1.4, .9), 5)
    st.grade(bloom=.75, threshold=.9, exposure=.20)


def oak_today(ctx):
    """Oak Island today at sunset, seen from the shore: a low wooded island joined by a causeway, a crane and drill rig lit up over the pit."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2026)
    sky._daysky((.035, .075, .230), (1.0, .50, .24), .72, .48)
    gs._ocean(ctx, -.55, 3.0, .05, .5, (.004, .022, .032), (.030, .110, .130), .02, size=130, res=8)
    shore = st.surface("shorestone", (.075, .070, .062), (.220, .205, .185), (.6, .9), 1.1, 1.0, 14)

    def z(x, y):
        return .12 * st.fbm(x, y, 1.5, 6, 3) * _flat(x, y) - 1.3 * st.smooth((y - 1.6 - .5 * st.fbm(x, 2, 1.8, 5, 4)) / 3.0)
    st.terrain("shore", 40, 460, z, shore, (0, -2))
    for i in range(190):
        q = r.choice((.05, .09, .16, .30, .5)) * r.uniform(.8, 1.2)
        x, y = r.uniform(-7, 8), r.uniform(-3.8, 4.2)
        if (x + 1.1) ** 2 + (y + 2.4) ** 2 > 1.1 + q:
            st.rock("shorerock", (q, q * .8, q * .6), shore, i % 9, 3, .30).location = (x, y, z(x, y) + .02)
    turf = _get("islegrass", (.040, .075, .018), (.135, .190, .058), (.85, .98), 1.0, .9, 14)
    IX, IY = 3.4, 33

    def isle(x, y):
        d = math.hypot((x - IX) / 13.5, (y - IY) / 7.0) * (1 + .10 * st.fbm(x, y, 5, 5, 8))
        return -1.4 + 2.6 * st.smooth((1.05 - d) / .35) + 1.0 * st.smooth((.75 - d) / .6)
    st.terrain("isle", 40, 300, isle, turf, (IX, IY))
    bark = _get("oakbark", (.040, .030, .022), (.130, .100, .076), (.85, .98), 5, 1.0, 14)
    kinds = [sun._pine(i, _get("sprucefir", (.012, .036, .016), (.045, .098, .040), (.7, .9), 3, .5), bark) for i in range(3)]
    c = 0
    while c < 150:
        x, y = r.uniform(IX - 13, IX + 13), r.uniform(IY - 6.5, IY + 7)
        if isle(x, y) < .9 or (abs(x - 3.0) < 3.6 and y < IY + 1.5):
            continue
        k, a = r.uniform(.42, .72), r.uniform(0, 6)
        for o in kinds[c % 3]:
            dr.copy(o, (x, y, isle(x, y) - .1), (0, 0, a), k)
        c += 1
    # causeway from our shore round to the island
    road = _get("lane", (.060, .058, .056), (.170, .165, .158), (.8, .95), 1.4, .6, 16)
    P = [(9.5, 3.5), (10.2, 9), (9.6, 15), (8.4, 21), (7.4, 27)]
    v = []
    pts = [Vector((*p, 0)) for p in P]
    fine = [pts[min(int(u), 3)].lerp(pts[min(int(u), 3) + 1], u - min(int(u), 3)) for u in [i * 4 / 40 for i in range(41)]]
    for i, p in enumerate(fine):
        d = (fine[min(i + 1, 40)] - fine[max(i - 1, 0)]).normalized()
        s = Vector((-d.y, d.x, 0))
        v += [tuple(p + s * 1.9 + Vector((0, 0, -.9))), tuple(p + s * 1.1 + Vector((0, 0, .12))), tuple(p - s * 1.1 + Vector((0, 0, .12))), tuple(p - s * 1.9 + Vector((0, 0, -.9)))]
    st.mesh_obj("causeway", v, [(i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4) for i in range(40) for j in range(3)], road)
    for i in range(230):
        p = fine[r.randrange(40)]
        q = r.uniform(.14, .36)
        st.rock("riprap", (q, q * .8, q * .7), shore, i % 9, 2, .3).location = (p.x + r.choice((-1, 1)) * r.uniform(1.15, 1.8), p.y + r.uniform(-.4, .4), -.42 + r.uniform(0, .3))
    for i in range(1, 9):                                    # lamp-lit marker posts
        p = fine[i * 4]
        st.tube("marker", [(p.x - 1.1, p.y, .1), (p.x - 1.1, p.y, .5), (p.x - 1.1, p.y, .85)], .04, _get("signiron", (.008, .008, .009), (.028, .028, .030), (.35, .6), 6, .4, metallic=.4))
        dr.ball("markerlight", .07, st.glow("tentlamp", (1, .72, .36), 10), (p.x - 1.1, p.y, .92), None, 1, 10)
    # the dig: steel casing, a lattice crane, sheds, work lights
    red, yel, steel = _get("wellred", (.24, .020, .016), (.46, .050, .040), (.4, .6), 4, .3), _get("wellyellow", (.40, .25, .020), (.68, .46, .060), (.4, .6), 4, .3), _get("wellsteel", (.12, .125, .13), (.30, .31, .33), (.35, .6), 5, .3, metallic=.5)
    BX, BY = 2.6, 28.8
    g0 = isle(BX, BY)
    soil = _get("dugsoil", (.055, .034, .018), (.190, .125, .072), (.88, .98), 1.8, 1.2, 14)
    st.terrain("worksite", 7.5, 90, lambda x, y: isle(x, y) + .05 + .10 * st.fbm(x, y, .8, 5, 3), soil, (BX, BY))
    st.lathe("casing", [(.80, 0), (.92, 0), (.92, 1.5), (.80, 1.5)], steel, 40).location = (BX - .6, BY, g0)
    st.box("cranebody", (1.7, 1.3, 1.1), (BX + 1.8, BY, g0 + 1.0), yel, .06)
    st.box("cab", (.7, .8, .8), (BX + 1.2, BY - .5, g0 + 1.9), yel, .05)
    for s in (-1, 1):
        st.box("track", (2.3, .42, .5), (BX + 1.8, BY + s * .65, g0 + .28), _get("lorryblack", (.008, .008, .009), (.026, .026, .028), (.5, .8), 5, .3), .12)
    A, B = Vector((BX + 1.2, BY, g0 + 1.6)), Vector((BX - .6, BY, g0 + 10.2))
    d = (B - A).normalized()
    n1, n2 = Vector((d.z, 0, -d.x)) * .26, Vector((0, .26, 0))
    corners = [n1 + n2, n1 - n2, -n1 - n2, -n1 + n2]
    for q in corners:
        st.tube("boom", [tuple(A + q * .5), tuple(A.lerp(B, .5) + q), tuple(B + q * .4)], .05, red)
    for i in range(15):
        a_, b_ = A.lerp(B, i / 15), A.lerp(B, (i + 1) / 15)
        for j in range(4):
            st.tube("lace", [tuple(a_ + corners[j] * .9), tuple((a_ + b_) / 2 + (corners[j] + corners[(j + 1) % 4]) * .45), tuple(b_ + corners[(j + 1) % 4] * .9)], .026, red)
    hook = st.empty("hookload", tuple(B))
    st.tube("cable", [(0, 0, 0), (0, 0, -3), (0, 0, -6.4)], .025, steel, hook)
    st.lathe("clamshell", [(0, 0), (.42, -.15), (.36, -.62), (0, -.85)], steel, 20, hook).location = (0, 0, -6.3)
    dr.swing(hook, ctx, .03, .8, 0, 1)
    dr.ball("beacon", .12, st.glow("beaconred", (1, .06, .03), 14), tuple(B + Vector((0, 0, .3))), None, 1, 12)
    for x, y, a in ((-1.2, 27.9, .1), (6.4, 28.4, -.15)):
        zz = isle(x, y)
        st.box("shed", (2.3, 1.6, 1.4), (x, y, zz + .7), _get("cabinpaint", (.150, .210, .190), (.330, .420, .380), (.6, .85), 3, .4), .04, (0, 0, a))
        st.box("shedroof", (2.6, 1.9, .12), (x, y, zz + 1.46), steel, .02, (0, 0, a))
        for i in (-.6, .5):
            st.box("shedwindow", (.45, .03, .42), (x + i, y - .84, zz + .85), st.glow("tentlamp", (1, .72, .36), 10), 0, (0, 0, a))
    for x, y in ((.4, 27.6), (5.0, 27.8)):                  # floodlights
        zz = isle(x, y)
        st.tube("mast", [(x, y, zz), (x, y, zz + 1.6), (x, y, zz + 3.4)], .05, steel)
        st.box("flood", (.8, .10, .34), (x, y, zz + 3.5), st.glow("floodlamp", (1, .94, .80), 14), .02)
        q = st.light("SPOT", (x, y - .2, zz + 3.5), (BX, BY, g0 + .5), 1500, (1, .92, .76), .3)
        q.data.spot_size = 1.7
    for i, (x, y, s) in enumerate(((-7, 20, .7), (-4.4, 16.5, .8))):    # a pair of small boats
        o = st.empty("dinghy", (x, y, -.5))
        o.rotation_euler, o.scale = (0, 0, .5 + i), (s,) * 3
        v = [(1.6 * (j / 12 * 2 - 1), w * .62 * (1 - (j / 12 * 2 - 1) ** 2 * (.92 if j > 6 else .45)) ** .7, h_ + .16 * (j / 12) ** 2) for h_, wd in ((.55, 1), (.0, .55)) for j in range(13) for w in (-wd, wd)]
        st.mesh_obj("dinghyhull", v, [(2 * j + s_, 2 * j + 2 + s_, 26 + 2 * j + 2 + s_, 26 + 2 * j + s_) for j in range(12) for s_ in (0, 1)] + [(26 + 2 * j, 26 + 2 * j + 1, 26 + 2 * j + 3, 26 + 2 * j + 2) for j in range(12)] + [(0, 1, 27, 26)], _get("limewash0", (.36, .32, .25), (.60, .55, .45), (.88, .98), 1.4, .5, 12), False, o)
        dr.swing(o, ctx, .03, .9, i, 1)
    st.light("SUN", (-6.5, 14, 2.6), (0, 0, 1), 1.9, (1, .52, .26), .03)
    st.light("AREA", (-3.8, -4.8, 4.8), (1.0, 1.4, .8), 300, (1, .80, .58), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -3.4, 5.4), (1.4, 1.5, .8), 300, (.50, .64, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.8), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 29, (2.4, 24, 2), 7)
    st.grade((.86, .50, .34), 40, 170, .16, .6, .95, .10)


ALL = (oak_dig, pit_shaft, stone_signs, treasure_vault, oak_today)
WARM = ((1, .84, .60), (.56, .70, 1), .95)
SETS = {
    "oak_dig": dict(hero=(1.7, 2.4, 1.0), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.7, 2.4, 1.2), outfit="none", act="lean_in", cam=((-.5, -8.0, 3.0), (.25, 1.7, 2.25), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=WARM),
    "pit_shaft": dict(hero=(1.7, 2.6, 3.0), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(1.7, 2.6, 3.6), outfit="none", act="point", cam=((-.5, -8.6, 2.6), (.40, 1.7, 3.05), 27), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=WARM),
    "stone_signs": dict(hero=(1.2, 1.9, 1.7), at=(-1.25, -2.0, 0), scale=.80, yaw=30, look=(1.2, 1.9, 1.9), outfit="none", act="lean_in", cam=((-.5, -7.8, 2.2), (.25, 1.7, 2.25), 28), calm=.35, front=dict(at=(-.85, -2.7, 0), yaw=0), light=WARM),
    "treasure_vault": dict(hero=(1.3, 1.4, .9), at=(-1.10, -2.3, 0), scale=.80, yaw=28, look=(1.3, 1.4, 1.1), outfit="none", act="amazed", cam=((-.5, -8.0, 2.4), (.25, 1.7, 2.15), 29), calm=.35, front=dict(at=(-.85, -2.9, 0), yaw=0), light=WARM),
    "oak_today": dict(hero=(2.4, 24, 3), at=(-1.10, -2.4, None), scale=.80, yaw=28, look=(2.4, 24, 4), outfit="none", act="point", cam=((-.5, -8.0, 2.8), (.25, 1.7, 2.45), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=((1, .80, .58), (.50, .64, 1), .95)),
}
