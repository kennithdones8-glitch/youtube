"""The wood frog that freezes solid. Autumn leaves and the first frost, the frozen frog under the snow, sugar and ice inside its body, the flat line, the thaw that starts at the heart, and the noisy spring pond."""
import math
import random

import bpy
from mathutils import Matrix, Vector

import dressing as dr
import scenes_bay as by
import scenes_centralia as ce
import scenes_falls as fa
import scenes_ghost as gs
import scenes_sky as sky
import scenes_wow as wow
import studio as st

TAU = math.tau
_get, _bump = fa._get, fa._bump


def _skin(kind="live"):
    """Frog skin. live: bronze, pebbled and damp with a pale belly. ice: the same frog frosted blue-white and glassy."""
    name = "frog" + kind
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    tc = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": tc, "Scale": 3.2, "Detail": 7, "Roughness": .62}).outputs[0]
    peb = n.add("ShaderNodeTexVoronoi", {"Vector": tc, "Scale": 26}).outputs["Distance"]
    z = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]
    under = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", z, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), .8)), "From Min": -.45, "From Max": .05}).outputs[0]
    back = n.ramp(a, [(.32, (.085, .036, .013)), (.52, (.290, .140, .052)), (.70, (.470, .270, .115))])
    col = n.add("ShaderNodeMix", {0: under, 6: (.62, .53, .36, 1), 7: back}, data_type="RGBA").outputs[2]
    rough = .30
    if kind == "ice":
        fr = n.add("ShaderNodeTexNoise", {"Vector": tc, "Scale": 5, "Detail": 10, "Roughness": .74, "Distortion": .8}).outputs[0]
        up = n.math("ADD", n.math("MULTIPLY", z, .22), fr)
        k = n.add("ShaderNodeMapRange", {"Value": up, "From Min": .42, "From Max": .72, "To Min": .30, "To Max": .95}).outputs[0]
        col = n.add("ShaderNodeMix", {0: k, 6: col, 7: (.66, .80, .95, 1)}, data_type="RGBA").outputs[2]
        rough = .20
        b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .8, .08
    n.link(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Subsurface Weight"].default_value = rough, .12
    b.inputs["Subsurface Radius"].default_value = (.10, .05, .02)
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", n.math("MULTIPLY", peb, -.5), a), "Strength": .45, "Distance": .03}).outputs[0], b.inputs["Normal"])
    return m


def _blob(name, parts, mat, parent, vox=.028, smooth=7):
    """One sculpted skin over many ellipsoids and tapered limbs. parts: ("e", centre, (rx, ry, rz), euler) or ("t", points, radii)."""
    v, f = [], []

    def add(vs, fs):
        k = len(v)
        v.extend(vs)
        f.extend(tuple(k + i for i in q) for q in fs)
    A, B = 18, 11
    for p in parts:
        if p[0] == "e":
            R = Matrix.Rotation(p[3][2], 3, "Z") @ Matrix.Rotation(p[3][1], 3, "Y") @ Matrix.Rotation(p[3][0], 3, "X")
            vs = [(0, 0, -1)] + [(math.cos(TAU * i / A) * math.sin(math.pi * j / B), math.sin(TAU * i / A) * math.sin(math.pi * j / B), -math.cos(math.pi * j / B)) for j in range(1, B) for i in range(A)] + [(0, 0, 1)]
            vs = [tuple(R @ Vector((x * p[2][0], y * p[2][1], z * p[2][2])) + Vector(p[1])) for x, y, z in vs]
            top = len(vs) - 1
            add(vs, [(0, 1 + (i + 1) % A, 1 + i) for i in range(A)] + [(1 + j * A + i, 1 + j * A + (i + 1) % A, 1 + (j + 1) * A + (i + 1) % A, 1 + (j + 1) * A + i) for j in range(B - 2) for i in range(A)] + [(top, 1 + (B - 2) * A + i, 1 + (B - 2) * A + (i + 1) % A) for i in range(A)])
        else:
            for (a, b), (r0, r1) in zip(zip(p[1], p[1][1:]), zip(p[2], p[2][1:])):
                a, b = Vector(a), Vector(b)
                q = (b - a).to_track_quat("Z", "Y").to_matrix()
                rows = [(-.7 * r0, .7 * r0), (0, r0), ((b - a).length * .5, (r0 + r1) / 2), ((b - a).length, r1), ((b - a).length + .7 * r1, .7 * r1)]
                vs = [tuple(q @ Vector((w * math.cos(TAU * i / 12), w * math.sin(TAU * i / 12), z)) + a) for z, w in rows for i in range(12)]
                add(vs, [(j * 12 + i, j * 12 + (i + 1) % 12, (j + 1) * 12 + (i + 1) % 12, (j + 1) * 12 + i) for j in range(4) for i in range(12)] + [tuple(range(12))[::-1], tuple(range(48, 60))])
    o = st.mesh_obj(name, v, f, mat, True, parent)
    q = o.modifiers.new("skin", "REMESH")
    q.mode, q.voxel_size, q.use_smooth_shade = "VOXEL", vox, True
    q = o.modifiers.new("soft", "SMOOTH")
    q.iterations, q.factor = smooth, .5
    return o


def _frog(loc, yaw=0, k=1.0, kind="live", pose="sit", parent=None):
    """A wood frog about 2 units long at k=1, facing -y. pose: sit, tuck (huddled, frozen, eyes shut to slits) or leap."""
    e = st.empty("frog", loc, parent)
    e.rotation_euler, e.scale = (0, 0, yaw), (k,) * 3
    skin = _skin(kind)
    tilt = -.34 if pose == "sit" else (-.10 if pose == "tuck" else -.55)
    B = st.empty("frogbody", (0, 0, 0), e)
    zz = {"sit": 0, "tuck": -.10, "leap": .2}[pose]
    P = [("e", (0, .28, .52 + zz), (.46, .66, .36), (tilt, 0, 0)), ("e", (0, -.18, .66 + zz * 1.3), (.40, .46, .32), (tilt * .8, 0, 0)), ("e", (0, -.62, .80 + zz * 1.5), (.35, .40, .21), (.08, 0, 0)), ("e", (0, -.88, .76 + zz * 1.5), (.23, .22, .13), (.12, 0, 0)), ("e", (0, -.52, .62 + zz * 1.5), (.30, .34, .18), (0, 0, 0)), ("e", (0, .78, .36 + zz), (.24, .26, .20), (tilt, 0, 0))]
    for s in (-1, 1):
        P += [("e", (s * .215, -.58, .97 + zz * 1.5), (.135, .155, .125), (0, 0, 0)), ("t", [(s * .30, -.40, .92 + zz * 1.4), (s * .335, .05, .84 + zz * 1.2), (s * .25, .62, .54 + zz)], (.045, .045, .030))]
        if pose == "leap":
            P += [("t", [(s * .30, .70, .45), (s * .48, 1.15, .20), (s * .34, 1.62, .02), (s * .42, 2.05, -.22)], (.22, .17, .10, .060)), ("t", [(s * .32, -.25, .60), (s * .46, -.55, .45), (s * .42, -.95, .42)], (.12, .08, .055))]
            foot, hand = (s * .42, 2.05, -.22), (s * .42, -.95, .42)
            for a in (-.5, -.2, .1, .4):
                P.append(("t", [foot, (foot[0] + .42 * math.sin(a), foot[1] + .42 * math.cos(a), foot[2] - .10)], (.035, .022)))
            for a in (-.7, -.2, .3, .8):
                P.append(("t", [hand, (hand[0] + .20 * math.sin(a), hand[1] - .20 * math.cos(a), hand[2])], (.030, .022)))
        else:
            t = 1 if pose == "sit" else .84
            P += [("e", (s * .50 * t, .42, .36 + zz * .6), (.20, .50, .25), (.30, 0, s * .34)), ("t", [(s * .62 * t, .06, .44 + zz * .5), (s * .66 * t, .45, .20), (s * .56 * t, .86, .10)], (.15, .11, .075)), ("t", [(s * .56 * t, .86, .08), (s * .64 * t, .40, .055), (s * .78 * t, .02, .050)], (.075, .060, .048))]
            for a in (-.55, -.2, .15, .5, .85):
                L = .46 - .10 * abs(a - .15)
                x0, y0 = s * .77 * t, .05
                P.append(("t", [(x0, y0, .045), (x0 + s * L * .5 * math.sin(a), y0 - L * .5 * math.cos(a), .055), (x0 + s * L * math.sin(a), y0 - L * math.cos(a), .030)], (.036, .026, .028)))
            hx, hy = (s * .44, -.62) if pose == "sit" else (s * .30, -.52)
            P.append(("t", [(s * .33, -.22, .55 + zz), (s * .50 * t, -.26, .30 + zz * .4), (hx, hy, .06)], (.13, .085, .060)))
            for a in (-.7, -.2, .35, .9):
                P.append(("t", [(hx, hy, .045), (hx + s * .24 * math.sin(a), hy - .24 * math.cos(a), .028)], (.034, .026)))
    _blob("frogskin", P, skin, B)
    z = zz * 1.5
    mask = _get("frogmask", (.010, .006, .004), (.045, .026, .016), (.3, .5), 8, .3, 20) if kind == "live" else _get("frogmaskice", (.10, .13, .17), (.30, .38, .48), (.2, .4), 8, .3, 20)
    lip = _get("froglip", (.50, .44, .30), (.74, .68, .50), (.35, .5), 5, .1)
    for s in (-1, 1):
        st.tube("mask", [(s * .16, -1.045, .79 + z), (s * .275, -.88, .82 + z), (s * .345, -.66, .845 + z), (s * .375, -.42, .80 + z), (s * .37, -.24, .74 + z)], .052, mask, B, lambda u: .45 + 1.0 * math.sin(math.pi * min(1, u * .85 + .12)))
        st.tube("lipline", [(s * .02, -1.105, .715 + z), (s * .20, -1.01, .705 + z), (s * .33, -.74, .705 + z), (s * .375, -.42, .69 + z)], .017, lip, B)
        c = (s * .285, -.625, .985 + z)
        if kind == "ice":
            dr.ball("eyeice", .112, _get("eyewhite", (.60, .68, .76), (.86, .92, .97), (.06, .16), 3, .05), c, B, 1, 24)
            dr.ball("pupilice", .052, _get("pupilice", (.34, .42, .52), (.55, .64, .74), (.1, .2), 3, .05), (c[0] + s * .068, c[1] - .028, c[2] + .01), B, .75, 18)
        else:
            dr.ball("eyegold", .112, _get("eyegold", (.34, .17, .030), (.74, .45, .095), (.05, .12), 14, .1, 20), c, B, 1, 24)
            o = dr.ball("pupil", .070, _get("pupilblack", (.003, .003, .004), (.008, .008, .010), (.03, .06), 3, 0), (c[0] + s * .054, c[1] - .022, c[2] + .005), B, .70, 20)
            o.scale[1] *= 1.25
            dr.ball("glint", .017, st.glow("eyeglint", (1, 1, 1), 3.0), (c[0] + s * .105, c[1] - .050, c[2] + .052), B, 1, 10)
        dr.ball("nostril", .014, mask, (s * .075, -1.065, .845 + z), B, 1, 8)
    return e, B


def _breath(ctx, B, amp=.014, rate=5.5):
    for f in range(0, ctx.frames + 2, 2):
        q = 1 + amp * math.sin(f / ctx.fps * rate)
        B.scale = (q, 1, 1 + (q - 1) * .8)
        B.keyframe_insert("scale", frame=f)


def _leaves(ctx, r, n, area, z, size=(.7, 1.5), frost=0.0, name="litter"):
    """Big fallen leaves with a lobed outline, midrib and curl, some rimmed with frost."""
    kinds = []
    for i, (a, b) in enumerate((((.20, .060, .012), (.50, .190, .040)), ((.26, .150, .020), (.62, .420, .085)), ((.090, .048, .022), (.260, .150, .075)), ((.23, .032, .012), (.48, .095, .035)))):
        m = _get("%sleaf%d" % (name, i), a, b, (.45, .75), 5, .5, 12)
        if frost:
            m = _get("%sfrost%d" % (name, i), tuple(q * .7 + .24 * frost for q in a), tuple(q * .5 + f_ * frost for q, f_ in zip(b, (.40, .46, .54))), (.45, .75), 9, .6, 20)
        v, f, K = [], [], 18
        for j in range(K + 1):
            u = j / K
            w = .30 * math.sin(math.pi * u ** .85) * (1 + .28 * math.cos(u * 21 + i))
            for s in (-1, -.5, 0, .5, 1):
                v.append((s * w, u, .16 * abs(s) * w * 2 + .10 * math.sin(u * 2.6 + i)))
        for j in range(K):
            for q in range(4):
                f.append((j * 5 + q, j * 5 + q + 1, (j + 1) * 5 + q + 1, (j + 1) * 5 + q))
        o = st.mesh_obj("%sshape%d" % (name, i), v, f, m, True)
        st.tube("rib", [(0, -.18, -.02), (0, .3, .10), (0, .95, .06)], .010, m, o, lambda u: 1.3 - .8 * u)
        kinds.append(o)
    base = [(dr.hide(o), list(o.children)) for o in kinds]
    for i in range(n):
        x, y = r.uniform(*area[0]), r.uniform(*area[1])
        if math.hypot(x + 1.1, y + 2.4) < .62:
            continue
        o, kids = base[i % 4]
        k = r.uniform(*size) * .36
        c = dr.copy(o, (x, y, z(x, y) + r.uniform(.01, .05)), (r.uniform(-.35, .35), r.uniform(-.35, .35), r.uniform(0, 6)), k)
        for q in kids:
            dr.copy(q, (0, 0, 0), (0, 0, 0), 1, c)


def _bigtrees(r, spots, h, bark=None, snow=False):
    """Near trunks with ridged bark and flared roots, for a frog's-eye forest."""
    bark = bark or _get("bigbark", (.026, .018, .013), (.125, .090, .064), (.85, .97), 1.4, 1.0, 9)
    for i, (x, y, R) in enumerate(spots):
        A, K, v = 40, 30, []
        for j in range(K + 1):
            z = -.3 + 24 * (j / K) ** 1.7
            for q in range(A):
                a = TAU * q / A
                w = R * (1 + .9 * math.exp(-max(0, z) / (.5 * R + .2)) * (.5 + .5 * math.cos(a * 5 + i)) + .10 * st.fbm(math.cos(a) * 3 + i, math.sin(a) * 3 + z * .35, 1, 5, 4)) * (1 - .022 * z)
                v.append((x + w * math.cos(a) + .03 * z * math.sin(i * 2), y + w * math.sin(a), z + h(x, y)))
        st.mesh_obj("trunk", v, [(j * A + q, j * A + (q + 1) % A, (j + 1) * A + (q + 1) % A, (j + 1) * A + q) for j in range(K) for q in range(A)], bark, True)


def frog_autumn(ctx):
    """An October forest floor in low gold light: a bronze frog with a black mask sits among giant fallen leaves, breathing, while frost creeps along the leaf edges and the first flakes fall."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(10)
    sky._daysky((.085, .150, .300), (1.0, .66, .38), .85, .5)
    ground = _get("forestfloor", (.030, .019, .011), (.120, .080, .045), (.8, .97), 1.6, .9, 20)
    h = lambda x, y: (.13 * st.fbm(x, y, 1.6, 6, 4) + .35 * _bump(x, y, 1.6, 1.4, 1.7) + 1.2 * st.smooth((y - 9) / 9)) * (1 - _bump(x, y, -1.1, -2.5, 1.3))
    st.terrain("floor", 46, 420, h, ground, (0, 16))
    _bigtrees(r, [(-3.2, 5.0, .62), (5.2, 6.2, .80), (.2, 11, .9), (-6.6, 12, 1.0), (9, 14, 1.1), (3.6, 17, 1.0), (-2.6, 18, 1.0)], h)
    _leaves(ctx, r, 330, ((-4.6, 6), (-3.4, 7)), h, (.8, 2.0))
    _leaves(ctx, r, 60, ((-3, 5), (-3, 4)), h, (.8, 1.7), 1.0, "rime")
    gold = ce._leafclump("goldleaf", (.30, .16, .016), (.74, .46, .070), 22, .30)
    for i, (x, y, k) in enumerate(((-4.4, 9, 1.5), (4.4, 10, 1.5), (1.6, 13, 1.7), (-8, 15, 1.8), (8.4, 16, 1.8), (-1.6, 16, 1.7))):
        ce._tree(r, (x, y, h(x, y)), k, gold, i + 31)
    e, B = _frog((1.40, 1.15, h(1.4, 1.15) - .04), -.55, 1.45)
    _breath(ctx, B)
    moss = _get("mosspatch", (.020, .048, .008), (.090, .160, .028), (.85, .98), 5, 1.0, 26)
    for x, y, s in ((3.5, 2.2, .75), (-1.9, 1.7, .5), (3.0, -.2, .28)):
        o = st.rock("mossrock", (s, s * .85, s * .65), moss, int(s * 100), 4, .25)
        o.location = (x, y, h(x, y) + s * .2)
    cap, stalk = _get("mushcap", (.34, .090, .022), (.64, .24, .065), (.25, .4), 3, .2), _get("mushstalk", (.48, .42, .32), (.74, .68, .56), (.6, .8), 4, .3)
    for x, y, s in ((2.95, .45, .60), (3.25, .15, .40), (-.55, 1.4, .50), (-.3, 1.15, .30)):
        z = h(x, y)
        st.tube("stalk", [(x, y, z - .05), (x + .03, y, z + .5 * s), (x, y, z + s)], .075 * s + .02, stalk)
        st.lathe("cap", [(0, .30 * s), (.22 * s, .25 * s), (.42 * s, .05 * s), (.46 * s, -.06 * s), (.38 * s, -.02 * s), (0, .04 * s)], cap, 36).location = (x, y, z + s * .95)
    lf = _get("litterleaf1", (.26, .150, .020), (.62, .420, .085), (.45, .75), 5, .5, 12)
    fall = dr.hide(st.mesh_obj("fallleaf", [(0, -.14, 0), (.07, -.03, .02), (.05, .08, .01), (0, .15, 0), (-.05, .08, .02), (-.07, -.03, .03)], [(0, 1, 2, 3, 4, 5)], lf, False))
    for i in range(26):
        x, y, ph, sp = r.uniform(-3, 5), r.uniform(.5, 8), r.random(), r.uniform(.12, .2)
        o = dr.copy(fall, (0, 0, 0), (0, 0, 0), r.uniform(.8, 1.4))
        for f in range(0, F + 3, 3):
            u = (f / fps * sp + ph) % 1
            o.location, o.rotation_euler = (x + .6 * math.sin(u * 9 + i), y, 6.5 - 6.4 * u), (u * 12 + i, u * 7, i)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    flake = dr.hide(dr.ball("flake", 1, st.glow("flakeglow", (.86, .92, 1), .9), (0, 0, 0), None, 1, 8))
    for i in range(60):
        x, y, ph, sp = r.uniform(-4, 6), r.uniform(-3, 7), r.random(), r.uniform(.10, .16)
        o = dr.copy(flake, (0, 0, 0), (0, 0, 0), r.uniform(.010, .020))
        for f in range(0, F + 3, 3):
            u = (f / fps * sp + ph) % 1
            o.location = (x + .3 * math.sin(u * 8 + i), y, 6.5 - 6.4 * u)
            o.keyframe_insert("location", frame=f)
    st.light("SUN", (-6, 6, 4), (1.4, 1.5, .6), 3.4, (1, .70, .40), .03)
    st.light("AREA", (-3.4, -4.6, 4.6), (.6, .4, .6), 380, (1, .86, .66), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.0, 5.0), (1.5, 1.2, .8), 260, (.58, .74, 1), 3).visible_glossy = False
    st.motes(70, ((-4, 6), (-1, 6), (.3, 5)), .008, st.glow("pollen", (1, .78, .42), 2.0), F, (.03, 0, .03), 5)
    st.camera((-.5, -7.4, 2.2), (.40, 1.5, 1.95), ctx.move, ctx.amount, F, 31, (1.4, .9, 1.2), 4)
    st.grade((.72, .50, .34), 12, 60, .20, .55, 1.0, .02)


def _icecrystal(name="icecrystal"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, n, b = st.material(name)
    b.inputs["Base Color"].default_value = (.66, .86, 1, 1)
    b.inputs["Roughness"].default_value, b.inputs["Transmission Weight"].default_value, b.inputs["IOR"].default_value = .10, .55, 1.31
    b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (.40, .70, 1, 1), .16
    return m


def _spike(r, L, w, mat, parent, loc, d):
    """One six-sided needle of ice growing along d."""
    e = st.empty("spike", loc, parent)
    e.rotation_mode = "QUATERNION"
    e.rotation_quaternion = Vector(d).to_track_quat("Z", "Y")
    a0 = r.uniform(0, 1)
    v = [(q * w * math.cos(TAU * i / 6 + a0), q * w * math.sin(TAU * i / 6 + a0), z) for z, q in ((-.05, .8), (L * .72, 1), (L * .74, .96)) for i in range(6)] + [(0, 0, L)]
    st.mesh_obj("needle", v, [(j * 6 + i, j * 6 + (i + 1) % 6, (j + 1) * 6 + (i + 1) % 6, (j + 1) * 6 + i) for j in range(2) for i in range(6)] + [(12 + i, 12 + (i + 1) % 6, 18) for i in range(6)], mat, False, e)
    return e


def frog_frozen(ctx):
    """Deep winter, cut open like a cake: snow above, a nest of frosted leaves below, and in it the frog, white-eyed and hard as a stone. show=night: aurora over the snow. show=sun: a warm beam and drips, the thaw begins, a red glow in its chest."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(8)
    warm = ctx.p.get("show", "night") == "sun"
    if warm:
        sky._daysky((.10, .26, .52), (.96, .84, .66), .95, .4)
    else:
        st.world_stars(1.5, (.004, .014, .034))
    snow = ce._snowmat()
    CUT = 1.0
    front = lambda x, y: .06 * st.fbm(x, y, 1.6, 6, 5) * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    st.terrain("snowfront", 40, 260, lambda x, y: front(x, y) if y < CUT + .5 else -.5, snow, (0, -10))
    top = lambda x: 3.15 + .30 * st.fbm(x, 0, 3.0, 5, 4) + .10 * math.sin(x * .7)
    st.terrain("snowtop", 60, 240, lambda x, y: top(x) + .20 * st.fbm(x, y, 3.2, 5, 6) * st.smooth((y - CUT) / 2) + 1.4 * st.smooth((y - 14) / 12) if y > CUT - .1 else top(x), snow, (0, 30 + CUT))
    # cut face: snow in layers over frozen soil, with the hollow
    HX, HZ = 1.42, 1.12
    hole = lambda x, z: ((x - HX) / 1.92) ** 2 + ((z - HZ) / 1.02) ** 2 + .22 * st.fbm(x, z, .8, 4, 8)
    m, n, b = st.material("snowcut")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeMapping", {"Vector": co, "Scale": (.5, .5, 5)}).outputs[0], "Scale": 1.6, "Detail": 9, "Roughness": .66}).outputs[0]
    g = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 16, "Detail": 7, "Roughness": .7}).outputs[0]
    z_ = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    k = n.math("ADD", z_, n.math("MULTIPLY", n.math("SUBTRACT", g, .5), .5))
    sn = n.ramp(a, [(.35, (.36, .50, .70)), (.50, (.62, .74, .88)), (.62, (.86, .92, .98))])
    so = n.ramp(g, [(.35, (.030, .020, .014)), (.55, (.110, .076, .050)), (.72, (.34, .36, .40))])
    n.link(n.add("ShaderNodeMix", {0: n.add("ShaderNodeMapRange", {"Value": k, "From Min": .60, "From Max": .74}).outputs[0], 6: so, 7: sn}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Subsurface Weight"].default_value = .6, .15
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", a, g), "Strength": .9, "Distance": .06}).outputs[0], b.inputs["Normal"])
    N, K, v, fc = 280, 90, [], []
    for j in range(K + 1):
        for i in range(N + 1):
            x = -8 + 18 * i / N
            z = -.4 + (top(x) + .4) * j / K
            v.append((x, CUT + .14 * st.fbm(x, z, 1.0, 5, 6) - .10 * math.exp(-((hole(x, z) - 1) / .25) ** 2), z))
    inside = [hole(p[0], p[2]) < 1 for p in v]
    snap = set()
    for j in range(K):
        for i in range(N):
            c = (j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i)
            if not all(inside[q] for q in c):
                fc.append(c)
                snap.update(q for q in c if inside[q])
    for q in snap:                                            # slide the rim onto the hole's true outline, so it is a curve and not steps
        x, _, z = v[q]
        for _ in range(8):
            h = hole(x, z) - 1
            gx, gz = (hole(x + .01, z) - 1 - h) / .01, (hole(x, z + .01) - 1 - h) / .01
            d = max(-.03, min(.03, h / max(.2, math.hypot(gx, gz))))
            L = math.hypot(gx, gz) or 1
            x, z = x - d * gx / L, z - d * gz / L
        v[q] = (x, CUT + .14 * st.fbm(x, z, 1.0, 5, 6) - .10, z)
    st.mesh_obj("cutface", v, fc, m, True)
    A, q_, v = 80, 18, []
    for j in range(q_ + 1):
        u = j / q_
        for i in range(A):
            t = TAU * i / A
            w = 1.10 * math.sqrt(max(0, 1 - u ** 3)) * (1 + .12 * st.fbm(math.cos(t) * 2, math.sin(t) * 2 + u * 3, 1, 5, 5)) + .02
            v.append((HX + 1.96 * w * math.cos(t), CUT - .04 + 2.3 * u, max(.16, HZ + 1.06 * w * math.sin(t))))
    st.mesh_obj("hollow", v, [(j * A + i, (j + 1) * A + i, (j + 1) * A + (i + 1) % A, j * A + (i + 1) % A) for j in range(q_) for i in range(A)], m, True)
    nest = lambda x, y: .20 + .10 * ((x - HX) / 1.2) ** 2 + .04 * st.fbm(x, y, .5, 4, 3)
    _leaves(ctx, r, 95, ((HX - 1.65, HX + 1.65), (.75, 2.9)), nest, (.9, 1.8), 1.0, "rime")
    _leaves(ctx, r, 24, ((HX - 1.5, HX + 1.5), (.7, 2.2)), nest, (.9, 1.6))
    e, B = _frog((HX + .02, 1.62, .24), -.42, 1.12, "live" if warm else "ice", "tuck")
    ice = _icecrystal()
    if not warm:
        for i in range(46):                                   # frost needles on frog and leaves
            a = r.uniform(0, TAU)
            d = (math.cos(a) * .7, -.5 - r.random() * .3, .5 + r.random())
            x, y = HX + 1.35 * math.cos(a) * r.uniform(.5, 1), 1.15 + .7 * r.random()
            _spike(r, r.uniform(.10, .30), r.uniform(.010, .022), ice, None, (x, y, nest(x, y) + .06), d)
        for i in range(40):
            x = HX + r.uniform(-1.7, 1.7)
            z = HZ + 1.00 * math.sqrt(max(0, 1 - ((x - HX) / 1.95) ** 2))
            L = r.uniform(.10, .42)
            st.lathe("icicle", [(.036, 0), (.024, -L * .5), (.008, -L * .9), (0, -L)], ice, 12).location = (x, CUT + r.uniform(.05, .8), z + .05)
    else:
        _breath(ctx, B, .018, 4.0)
        heart = st.glow("frogheart", (1, .10, .05), 5.0)
        H = dr.ball("heart", .12, heart, (0, -.34, .30), B, 1.15, 20)
        q = st.light("POINT", (HX - .25, .92, .72), (0, 0, 0), 10, (1, .24, .12), .15)
        q.visible_camera = q.visible_glossy = False
        for f in range(0, F + 1):
            t = (f / fps * 1.25) % 1
            p = math.exp(-((t - .12) / .07) ** 2) + .6 * math.exp(-((t - .34) / .08) ** 2)
            H.scale = (1 + .35 * p,) * 3
            H.keyframe_insert("scale", frame=f)
            q.data.energy = 9 + 30 * p
            q.data.keyframe_insert("energy", frame=f)
        drop = dr.hide(dr.ball("drip", 1, st.glow("dropglow", (.90, .95, 1), 1.0), (0, 0, 0), None, 1, 8))
        for i in range(34):
            x, y, ph, sp = HX + r.uniform(-1.6, 1.6), CUT + r.uniform(-.1, .7), r.random(), r.uniform(.5, .9)
            z = HZ + 1.0 * math.sqrt(max(0, 1 - ((x - HX) / 1.95) ** 2))
            o = dr.copy(drop, (x, y, z), (0, 0, 0), .02)
            for f in range(0, F + 2, 2):
                u = (f / fps * sp + ph) % 1
                o.location.z = z - (z - .2) * u * u
                o.scale = (.012, .012, .015 + .05 * u)
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("scale", frame=f)
    # winter wood above
    bark = _get("bigbark", (.026, .018, .013), (.125, .090, .064), (.85, .97), 1.4, 1.0, 9)
    for i in range(24):
        x, y = r.uniform(-11, 13), r.uniform(4, 20)
        k_, z = r.uniform(1.6, 2.6), top(x) - .1
        green = _get("spruce", (.010, .026, .014), (.036, .080, .040), (.8, .95), 4, .7, 18)
        st.tube("trunkline", [(x, y, z), (x, y, z + .6), (x, y, z + 1.2)], .10, bark)
        for t in range(6):
            for mt, s, dz in ((green, 1, 0), (snow, .80, .13)):
                q = st.lathe("sprucetier", [((.85 - .12 * t) * k_ * s * .7, 0), ((.62 - .09 * t) * k_ * s * .7, .14 * k_), (.03, (.62 - .03 * t) * k_)], mt, 9)
                q.location, q.rotation_euler = (x, y, z + (.25 + .42 * t) * k_ + dz), (0, 0, t * .5 + i)
    if not warm:
        by._aurora(ctx, r)
    flake = dr.hide(dr.ball("flake", 1, st.glow("flakeglow", (.86, .92, 1), .9), (0, 0, 0), None, 1, 8))
    for i in range(0 if warm else 150):
        x, y, ph, sp = r.uniform(-5, 7), r.uniform(-3, 7), r.random(), r.uniform(.10, .16)
        o = dr.copy(flake, (0, 0, 0), (0, 0, 0), r.uniform(.010, .020))
        o.visible_shadow = False
        for f in range(0, F + 3, 3):
            u = (f / fps * sp + ph) % 1
            o.location = (x + .3 * math.sin(u * 8 + i), y, 7.0 - 6.9 * u)
            o.keyframe_insert("location", frame=f)
    q = st.light("AREA", (HX - .6, -1.4, 2.4), (HX, 1.6, .7), 62 if not warm else 90, (.60, .80, 1) if not warm else (1, .84, .58), .8)
    q.visible_camera = q.visible_glossy = False
    st.light("SUN", (-5, -4, 7), (1.5, 1.5, 1), 2.6 if warm else .8, (1, .84, .58) if warm else (.50, .68, 1), .04)
    st.light("AREA", (-3.4, -4.6, 4.6), (-.2, .2, .8), 170, (1, .92, .82) if warm else (.76, .86, 1), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -4.2, 5.0), (1.5, 1.2, 1.6), 190, (.50, .68, 1), 3).visible_glossy = False
    st.camera((-.5, -7.8, 2.4), (.40, 1.5, 2.45), ctx.move, ctx.amount, F, 29, (1.4, 1.4, 1.4), 5)
    st.grade((.80, .82, .86) if warm else (.07, .13, .22), 15, 70, .24, .6, 1.0, .06)


def frog_cells(ctx):
    """Inside the frog, shrunk down among its cells: soft amber globes brimming with syrup glow like lanterns, while blades of blue ice grow in the gaps between them, never inside."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(65)
    st.world_color((.030, .014, .020), .8)
    h = lambda x, y: (.22 * st.fbm(x, y, 1.5, 6, 3) + .7 * st.smooth((y - 6) / 6)) * (1 - _bump(x, y, -1.1, -2.5, 1.5))
    flesh = _get("tissue", (.200, .050, .045), (.480, .170, .130), (.28, .5), 1.6, .5, 8)
    next(q for q in flesh.node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Subsurface Weight"].default_value = .3
    st.terrain("tissuefloor", 40, 320, h, flesh, (0, 10))
    m, n, b = st.material("cellwall")                         # soft shell, brighter at the rim, syrup inside
    lw = n.add("ShaderNodeLayerWeight", {"Blend": .42}).outputs["Facing"]
    b.inputs["Base Color"].default_value = (.95, .50, .14, 1)
    b.inputs["Roughness"].default_value, b.inputs["Transmission Weight"].default_value, b.inputs["IOR"].default_value = .10, .65, 1.12
    n.link(n.ramp(lw, [(0, (.95, .38, .060)), (.6, (1, .56, .16)), (1, (1, .82, .48))]), b.inputs["Emission Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": lw, "To Min": .16, "To Max": 1.0}).outputs[0], b.inputs["Emission Strength"])
    core = _get("nucleus", (.32, .060, .050), (.66, .190, .120), (.3, .5), 3, .3, 9)
    sugar = st.glow("sugarbead", (1, .74, .28), 3.6)
    bead = dr.hide(dr.ball("bead", 1, sugar, (0, 0, 0), None, 1, 10))
    cells = [(1.45, 1.7, 2.35, 1.25), (3.55, 3.2, 1.7, 1.10), (-.55, 3.5, 2.9, 1.10), (3.2, 3.6, 4.2, 1.15), (.9, 4.6, 5.0, 1.2), (-2.6, 5.0, 1.6, 1.2), (5.6, 5.2, 3.2, 1.3), (-2.9, 6.0, 4.6, 1.3), (1.5, 6.6, 1.7, 1.4), (5.0, 7.0, 6.0, 1.4), (-.8, 7.6, 6.6, 1.5)]
    for i, (x, y, z, R) in enumerate(cells):
        e = st.empty("cell", (x, y, z))
        v, A_, B_ = [], 40, 24
        for j in range(B_ + 1):
            for q in range(A_):
                a, t = TAU * q / A_, math.pi * j / B_
                w = R * (1 + .07 * st.fbm(math.sin(t) * math.cos(a) * 1.6 + i, math.sin(t) * math.sin(a) * 1.6 + math.cos(t), 1, 3, i + 2))
                v.append((w * math.sin(t) * math.cos(a), w * math.sin(t) * math.sin(a), w * math.cos(t)))
        st.mesh_obj("cellskin", v, [(j * A_ + q, (j + 1) * A_ + q, (j + 1) * A_ + (q + 1) % A_, j * A_ + (q + 1) % A_) for j in range(B_) for q in range(A_)], m, True, e)
        o = dr.ball("nucleusball", R * .34, core, (R * .12, .1, -R * .1), e, .95, 26)
        for q in range(26 if i < 5 else 9):                   # sugar swirling in
            a, p, w = r.uniform(0, TAU), r.uniform(.4, 2.7), R * r.uniform(.45, .85)
            c = dr.copy(bead, (w * math.sin(p) * math.cos(a), w * math.sin(p) * math.sin(a), w * math.cos(p)), (0, 0, 0), r.uniform(.022, .050), e)
            c.visible_shadow = False
        for f in range(0, F + 4, 4):
            t = f / fps
            e.rotation_euler = (.12 * math.sin(t * .6 + i), .10 * math.sin(t * .5 + i * 2), .22 * t + i)
            q = 1 + .018 * math.sin(t * 1.4 + i)
            e.scale = (q, q, 2 - q)
            e.keyframe_insert("rotation_euler", frame=f)
            e.keyframe_insert("scale", frame=f)
    ice = _icecrystal("bodyice")
    seeds = [(.25, 2.4, 1.0), (2.65, 2.3, .8), (2.4, 3.0, 3.1), (.35, 3.6, 4.0), (-1.7, 3.6, .8), (4.7, 3.6, .6), (1.9, 4.4, 6.0), (-2.0, 4.6, 6.0)]
    for i, (x, y, z) in enumerate(seeds):                     # stars of ice in the gaps
        g = st.empty("icestar", (x, y, z))
        for q in range(20):
            d = Vector((r.gauss(0, 1), r.gauss(0, .7), r.gauss(0, 1))).normalized()
            p = Vector((x, y, z))
            L = r.uniform(.35, 1.0)
            for cx, cy, cz, R in cells:                       # stop short of every cell
                while L > .12 and any((p + d * L * s - Vector((cx, cy, cz))).length < R * 1.07 for s in (.5, .8, 1)):
                    L *= .82
            _spike(r, L, r.uniform(.028, .065), ice, g, (0, 0, 0), d)
        for f in range(0, F + 4, 4):
            q = .45 + .55 * st.smooth((f / F - .05 * i) / .7)
            g.scale = (q,) * 3
            g.keyframe_insert("scale", frame=f)
        q = st.light("POINT", (x, y - .5, z), (0, 0, 0), 16, (.36, .68, 1), .2)
        q.visible_camera = q.visible_glossy = False
    for i in range(60):
        x, y, s = r.uniform(-4, 6), r.uniform(-.2, 6), r.uniform(.10, .34)
        if math.hypot(x + 1.1, y + 2.4) > 1.6:
            _spike(r, s * 1.5, s * .13, ice, None, (x, y, h(x, y)), (r.uniform(-.5, .5), r.uniform(-.5, .3), 1))
    for x, y, z, p in ((1.4, .2, 2.6, 60), (3.4, 2.0, 3.2, 60), (-.6, 2.2, 3.4, 50)):
        q = st.light("POINT", (x, y, z), (0, 0, 0), p, (1, .58, .24), .4)
        q.visible_camera = q.visible_glossy = False
    st.light("AREA", (1.4, 8.5, 5.0), (1.4, 2, 2.4), 170, (1, .46, .30), 3).visible_glossy = False
    st.light("AREA", (-3.4, -4.4, 4.6), (-.2, .2, .8), 200, (1, .80, .62), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -3.6, 5.0), (1.6, 1.6, 1.4), 220, (.46, .68, 1), 3)
    st.motes(90, ((-5, 7), (-2, 8), (.2, 6)), .010, st.glow("microgold", (1, .76, .44), 1.4), F, (.03, 0, .03), 5)
    st.camera((-.5, -7.8, 2.3), (.35, 1.7, 2.45), ctx.move, ctx.amount, F, 29, (1.45, 1.5, 2.2), 4.5)
    st.grade((.20, .065, .060), 7, 24, .50, .6, 1.0, .06)


def frog_flatline(ctx):
    """A winter research hut: the frozen frog lies in a glass dish on ice, wires on its chest, and the big green screen shows a flat line. A thermometer reads far below freezing; snow blows past the window."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(193)
    st.world_color((.016, .022, .034), .5)
    pine = gs._wood("cabinpine", (.120, .070, .034), (.330, .215, .118))
    st.box("floor", (16, 20, .1), (0, 0, -.05), gs._planks("cabinfloor", (.055, .034, .020), (.180, .118, .070), .26), 0)
    for i in range(26):                                       # log wall
        st.tube("log", [(-8, 4.9, .22 + .42 * i), (0, 4.9, .22 + .42 * i), (9, 4.9, .22 + .42 * i)], .225, pine)
    snow = ce._snowmat()
    WX, WZ = -1.75, 3.5
    st.box("night", (1.7, .10, 1.6), (WX, 4.66, WZ), st.glow("nightwindow", (.035, .080, .190), 1.0), 0)
    for bx, bz, sx, sz in ((0, .85, 1.95, .13), (0, -.85, 2.05, .15), (-.9, 0, .13, 1.7), (.9, 0, .13, 1.7), (0, 0, .06, 1.6), (0, 0, 1.7, .06)):
        st.box("sash", (sx, .16, sz), (WX + bx, 4.56, WZ + bz), pine, .015)
    st.box("sillsnow", (1.7, .10, .22), (WX, 4.57, WZ - .68), snow, .08)
    flake = dr.hide(dr.ball("paneflake", 1, st.glow("flakeglow", (.86, .92, 1), .9), (0, 0, 0), None, 1, 8))
    for i in range(46):
        ph, z0, sp = r.random(), r.uniform(-.7, .75), r.uniform(.5, .9)
        o = dr.copy(flake, (0, 0, 0), (0, 0, 0), r.uniform(.010, .020))
        for f in range(0, F + 2, 2):
            u = (f / fps * sp + ph) % 1
            o.location = (WX - .84 + 1.68 * u, 4.58, WZ + z0 - .35 * u)
            o.keyframe_insert("location", frame=f)
    # monitor
    X, Y, T = 1.45, 1.25, 1.30
    blk, steel = _get("plasticblack", (.010, .010, .012), (.030, .030, .034), (.35, .55), 3, .1), _get("boltsteel", (.30, .31, .32), (.55, .56, .57), (.2, .4), 5, .2, metallic=.9)
    MX, MZ, MW, MH = 1.75, 4.05, 3.7, 2.1
    case = _get("caseputty", (.24, .235, .20), (.44, .43, .38), (.45, .65), 2, .1)
    st.box("monitor", (MW + .5, .9, MH + .55), (MX, 4.0, MZ), case, .10)
    st.box("screen", (MW, .04, MH), (MX, 3.53, MZ), st.glow("scopescreen", (.004, .024, .012), 1.0), .02)
    dim, line, red = st.glow("scopegrid", (.02, .12, .05), .8), st.glow("scopeline", (.20, 1, .42), 4.0), st.glow("scopered", (1, .14, .08), 3.0)
    for i in range(15):
        st.box("grid", (.006, .006, MH - .1), (MX - MW / 2 + .125 + i * .2465, 3.505, MZ), dim, 0)
    for i in range(9):
        st.box("grid", (MW - .1, .006, .006), (MX, 3.505, MZ - MH / 2 + .13 + i * .23), dim, 0)
    # earlier beats scroll away to the left, then only the flat line is left
    S = st.empty("trace", (MX, 3.49, MZ - .15))
    pts, x = [], -9.0
    while x < 2.6:
        w = (x + 9.0) % .95 if x < -1.3 else 9
        y = 0
        if w <= .50:
            y = .10 * math.exp(-((w - .08) / .03) ** 2) - .16 * math.exp(-((w - .17) / .016) ** 2) + .78 * math.exp(-((w - .21) / .018) ** 2) - .26 * math.exp(-((w - .26) / .016) ** 2) + .16 * math.exp(-((w - .40) / .04) ** 2)
        pts.append((x, 0, y))
        x += .012
    for i in range(0, len(pts) - 1, 24):                      # short pieces, hidden once off the glass
        seg = pts[i:i + 25]
        o = st.tube("beam", seg, .016, line, S)
        for f in range(0, F + 2, 2):
            dx = 5.2 - 4.4 * f / fps if F / fps < 3 else 5.0 - 5.0 * min(1, f / F / .55)
            on = -MW / 2 < seg[0][0] + dx and seg[-1][0] + dx < MW / 2
            o.hide_render = not on
            o.keyframe_insert("hide_render", frame=f)
    for f in range(0, F + 2, 2):
        S.location.x = MX + (5.2 - 4.4 * f / fps if F / fps < 3 else 5.0 - 5.0 * min(1, f / F / .55))
        S.keyframe_insert("location", frame=f)
    st.box("baseline", (MW - .1, .008, .026), (MX, 3.488, MZ - .15), st.glow("scopefaint", (.10, .55, .22), .9), 0)
    wow._text("HEART RATE", .15, line, (MX - 1.05, 3.485, MZ + .82), extrude=.001)
    o = wow._text("0", .52, red, (MX + 1.42, 3.485, MZ + .66), extrude=.001)
    for f, s in ((0, .0001), (int(F * .55), .0001), (int(F * .55) + 4, 1)):
        o.scale = (s, s, 1)
        o.keyframe_insert("scale", frame=f)
    for i in range(4):
        q = st.lathe("knob", [(0, 0), (.07, 0), (.065, .07), (0, .08)], blk, 22)
        q.location, q.rotation_euler = (MX + 1.0 + .2 * i, 3.55, MZ - MH / 2 - .13), (math.pi / 2, 0, 0)
    st.box("cabinet", (4.6, 1.3, 2.55), (MX, 4.1, 1.35), pine, .03)
    # bench, dish of ice, frog, wires
    st.box("bench", (4.1, 1.7, .11), (X, Y, T - .055), pine, .02)
    for x in (-1.8, 1.8):
        for y in (-.65, .65):
            st.box("benchleg", (.14, .14, T - .1), (X + x, Y + y, (T - .1) / 2), pine, .01)
    D = (X - .05, Y - .10)
    st.lathe("dish", [(0, 0), (1.06, 0), (1.12, .05), (1.14, .26), (1.10, .26), (1.07, .06), (0, .05)], dr.glass("dishglass", (.80, .95, 1), 1.3), 72).location = (*D, T)
    ice = _icecrystal()
    for i in range(90):
        a, q = r.uniform(0, TAU), 1.0 * r.random() ** .5
        s = r.uniform(.07, .15)
        o = st.rock("icechip", (s, s, s * .8), ice, i % 9, 2, .3)
        o.location = (D[0] + q * math.cos(a), D[1] + q * math.sin(a), T + .10 + r.uniform(0, .08))
    e, B = _frog((D[0], D[1] + .08, T + .13), -.50, .90, "ice", "tuck")
    for i, (dx, dy) in enumerate(((-.20, -.14), (.12, .30))):
        mt = _get("valvered", (.30, .022, .016), (.56, .055, .040), (.25, .45), 4, .2) if i == 0 else blk
        p = (D[0] + dx, D[1] + dy, T + .73 - .04 * i)
        st.lathe("pad", [(0, 0), (.075, 0), (.06, .03), (0, .04)], mt, 20).location = p
        st.tube("wire", [p, (p[0] + .5, p[1] + .3, p[2] + .55), (p[0] + 1.3, p[1] + .8, p[2] - .3), (X + 1.75 + .1 * i, 2.1, T + .05), (X + 1.6 + .1 * i, 3.4, 2.75)], .014, mt)
    # cold air sinking off the dish
    ce._steam(ctx, [(D[0] - .7, D[1] - .5, T + .32, .55), (D[0] + .6, D[1] - .5, T + .32, .55), (D[0], D[1] + .6, T + .34, .5)], 8, .07, (.72, .84, .96), -.55, 4.0, 4, .5, "coldair")
    # thermometer on a stand: red column far down
    TX, TY = X - 1.62, Y + .15
    st.box("thermoback", (.34, .05, 1.75), (TX, TY, T + .98), _get("labwhite", (.52, .54, .56), (.74, .76, .78), (.25, .4), 1, .03), .04)
    st.box("thermofoot", (.60, .40, .08), (TX, TY, T + .05), pine, .02)
    st.tube("thermoglass", [(TX - .04, TY - .05, T + .30), (TX - .04, TY - .05, T + .9), (TX - .04, TY - .05, T + 1.72)], .034, dr.glass("tubeglass", (.92, .97, 1), 1.2))
    st.tube("mercury", [(TX - .04, TY - .05, T + .28), (TX - .04, TY - .05, T + .45), (TX - .04, TY - .05, T + .62)], .022, red)
    dr.ball("mercurybulb", .065, red, (TX - .04, TY - .05, T + .24), None, 1, 18)
    ink = _get("posterink", (.006, .006, .008), (.018, .018, .022), (.6, .8))
    for i in range(14):
        st.box("tick", (.10 if i % 2 else .14, .008, .010), (TX + .08, TY - .030, T + .34 + .10 * i), ink, 0)
    st.box("zeroline", (.20, .010, .020), (TX + .06, TY - .032, T + 1.04), st.glow("zeroblue", (.10, .38, 1), 1.2), 0)
    wow._text("32F", .085, ink, (TX + .08, TY - .034, T + 1.12), extrude=.0005)
    # lamp, notebook, mug, boots, lantern
    st.tube("lamparm", [(X + 1.75, Y + .5, T), (X + 1.8, Y + .5, T + .85), (X + 1.2, Y + .1, T + 1.45)], .026, steel)
    o = st.lathe("lampshade", [(.05, .20), (.09, .16), (.24, 0), (.22, 0), (.07, .15), (0, .17)], _get("lampgreen", (.010, .060, .036), (.030, .130, .080), (.15, .3), 3, .1), 32)
    o.location, o.rotation_euler = (X + 1.10, Y + .05, T + 1.35), (0, .5, 0)
    q = st.light("SPOT", (X + 1.02, Y + .02, T + 1.34), (*D, T + .3), 95, (1, .84, .58), .06)
    q.data.spot_size, q.data.spot_blend, q.visible_camera, q.visible_glossy = 1.7, .6, False, False
    st.box("notebook", (.62, .44, .03), (X + 1.55, Y - .45, T + .015), _get("paperwarm", (.52, .48, .38), (.76, .72, .60), (.8, .95), 3, .1), .01, (0, 0, -.2))
    for i in range(7):
        st.box("scribble", (r.uniform(.28, .48), .010, .002), (X + 1.53, Y - .30 - .045 * i, T + .032), ink, 0, (0, 0, -.2))
    q = st.light("AREA", (X - .8, -1.4, 4.2), (X, Y, T + .3), 105, (.86, .93, 1), 1.2)
    q.visible_camera = q.visible_glossy = False
    q = st.light("AREA", (MX, 3.2, MZ), (MX - .5, -1, 1), 46, (.32, 1, .50), 2.2)
    q.visible_camera = q.visible_glossy = False
    q = st.light("POINT", (4.6, 2.6, 4.9), (0, 0, 0), 170, (1, .66, .34), .3)
    q.visible_camera = q.visible_glossy = False
    st.light("AREA", (-3.4, -4.6, 4.4), (-.2, .2, .8), 210, (1, .84, .62), 2.4).visible_glossy = False
    st.light("AREA", (4.6, -3.6, 5.0), (1.6, 1.6, 1.4), 180, (.56, .72, 1), 2.8).visible_glossy = False
    st.camera((-.5, -7.6, 2.9), (.40, 1.5, 2.35), ctx.move, ctx.amount, F, 30, (1.4, 1.1, 1.8), 5)
    st.grade(bloom=.5, threshold=1.0, exposure=.10)


def frog_pond(ctx):
    """Spring: a melt pool in the woods with the last snow round it. One big frog hops for the water, and dozens more float, call and splash among pale reeds and first flowers."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(4)
    sky._daysky((.085, .250, .560), (.90, .90, .78), .95, .5)
    bank = _get("springbank", (.034, .040, .014), (.140, .150, .050), (.8, .97), 1.5, .9, 20)
    PX, PY = 1.7, 5.2
    pool = lambda x, y: ((x - PX) / 4.3) ** 2 + ((y - PY) / 3.5) ** 2 + .30 * st.fbm(x, y, 1.6, 5, 4)
    h = lambda x, y: ((.26 + .14 * st.fbm(x, y, 1.6, 6, 3)) * (1 - _bump(x, y, -1.1, -2.5, 1.5)) + .02 - .75 * st.smooth((1.12 - pool(x, y)) / .35) + 1.8 * st.smooth((y - 13) / 9))
    st.terrain("bank", 50, 480, h, bank, (0, 16))
    fa._river(ctx, "meltpool", 11, (PX, PY), .0, (.05, .03), (), (.012, .026, .022), True)
    snow = ce._snowmat()
    patch = lambda x, y: st.fbm(x, y, 2.3, 5, 12) + .10 * st.smooth((y - 8) / 4)
    cover = lambda x, y: min((patch(x, y) - .12) / .25, (pool(x, y) - 1.35) / .5, (math.hypot(x + 1.1, y + 2.4) - 2.2) / .6, (y - 1.6) / 2.0)
    st.terrain("oldsnow", 44, 420, lambda x, y: h(x, y) - .12 + .24 * st.smooth(.5 + 1.2 * cover(x, y)), snow, (0, 14))
    bark = _get("bigbark", (.026, .018, .013), (.125, .090, .064), (.85, .97), 1.4, 1.0, 9)
    _bigtrees(r, [(-4.6, 6.4, .5), (7.4, 8.0, .6), (-2.6, 12.4, .6), (3.4, 13.4, .7), (8.2, 15, .8), (-7.4, 13, .8)], h, bark)
    bud = ce._leafclump("budleaf", (.090, .150, .020), (.300, .420, .080), 20, .24)
    for i, (x, y, k) in enumerate(((-3.2, 9.5, 1.3), (5.8, 10.5, 1.4), (.6, 12, 1.5), (-6, 10, 1.4), (9.6, 11, 1.4))):
        ce._tree(r, (x, y, h(x, y)), k, bud, i + 21)
    reed = _get("reedpale", (.22, .17, .070), (.52, .43, .21), (.6, .85), 5, .3)
    for i in range(90):
        a = r.uniform(0, TAU)
        x, y = PX + 4.35 * math.cos(a) * r.uniform(.9, 1.06), PY + 3.5 * math.sin(a) * r.uniform(.9, 1.06)
        if y < 3.4 and -.4 < x < 3.8:
            continue
        H, b_ = r.uniform(.7, 1.7), r.uniform(-.25, .25)
        o = st.tube("reed", [(0, 0, -.3), (b_ * .3, 0, H * .5), (b_, 0, H)], .016, reed, None, lambda u: 1.2 - .8 * u)
        o.location = (x, y, 0)
        dr.swing(o, ctx, .04, 1.1, i, 1, 4)
        if i % 5 == 0:
            st.lathe("cattail", [(0, 0), (.045, .02), (.05, .12), (.045, .26), (0, .29)], _get("cattail", (.060, .030, .014), (.180, .100, .050), (.85, .97), 6, .5), 14, o).location = (b_, 0, H - .1)
    petal, heart, leaf = _get("anemone", (.66, .66, .74), (.92, .92, .96), (.5, .7), 3, .2), _get("anemoneheart", (.60, .40, .03), (.88, .66, .10), (.5, .7), 5, .3), _get("springleafgreen", (.030, .090, .020), (.110, .240, .055), (.45, .7), 4, .3)
    for i in range(46):
        x, y = r.uniform(-3.6, 5.4), r.uniform(-1.6, 2.4)
        if pool(x, y) < 1.35 or math.hypot(x + 1.1, y + 2.4) < .95 or (abs(x + .6) < .9 and y < -.4):
            continue
        e = st.empty("flower", (x, y, h(x, y)))
        H, s = r.uniform(.22, .42), r.uniform(.8, 1.3)
        st.tube("flowerstem", [(0, 0, -.03), (.02, 0, H * .6), (.0, -.02, H)], .010, leaf, e)
        for q in range(6):
            a = TAU * q / 6
            st.mesh_obj("anemonepetal", [(0, -.02, H), (.055 * s * math.cos(a - .4), -.02 + .055 * s * math.sin(a - .4), H + .02), (.12 * s * math.cos(a), -.03 + .12 * s * math.sin(a), H + .035), (.055 * s * math.cos(a + .4), -.02 + .055 * s * math.sin(a + .4), H + .02)], [(0, 1, 2, 3)], petal, False, e)
        dr.ball("flowerheart", .026 * s, heart, (0, -.02, H + .012), e, .7, 12)
        for q in range(3):
            a = TAU * q / 3 + i
            st.mesh_obj("flowerleaf", [(0, 0, H * .45), (.09 * math.cos(a - .5), .09 * math.sin(a - .5), H * .52), (.19 * math.cos(a), .19 * math.sin(a), H * .40), (.09 * math.cos(a + .5), .09 * math.sin(a + .5), H * .52)], [(0, 1, 2, 3)], leaf, False, e)
        dr.swing(e, ctx, .05, 1.4, i, 1, 4)
    # the star: sits, then leaps for the water
    x0, y0 = .95, .95
    e1, B1 = _frog((x0, y0, h(x0, y0) - .03), 2.1, 1.05)
    e2, B2 = _frog((0, 0, -50), 2.75, 1.05, "live", "leap")
    _breath(ctx, B1)
    J, D_ = int(F * .52), max(6, int(fps * .62))
    x1, y1 = 2.75, 3.0
    for f in range(0, F + 1):
        u = (f - J) / D_
        if u < 0:
            c = st.smooth((f - J + 7) / 7) if f > J - 7 else 0
            e1.location, e1.scale = (x0, y0, h(x0, y0) - .03 - .08 * c), (1.05, 1.05, 1.05 * (1 - .14 * c))
            e2.location = (0, 0, -50)
        elif u < 1:
            e1.location = (0, 0, -50)
            e2.location = (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, h(x0, y0) + .1 + 3.6 * u * (1 - u) - .25 * u)
            e2.rotation_euler = (.35 + .75 * u, 0, 2.12)
        else:
            e2.location = (0, 0, -50)
        for o in (e1, e2):
            o.keyframe_insert("location", frame=f)
        e1.keyframe_insert("scale", frame=f)
        e2.keyframe_insert("rotation_euler", frame=f)
    drop = dr.hide(dr.ball("splashdrop", 1, st.glow("dropglow", (.90, .95, 1), 1.0), (0, 0, 0), None, 1, 8))
    for i in range(46):
        a, v_, w = r.uniform(0, TAU), r.uniform(2.0, 4.6), r.uniform(.3, 1.3)
        o = dr.copy(drop, (0, 0, -50), (0, 0, 0), r.uniform(.018, .045))
        for f in range(max(0, J + D_ - 2), min(F, J + D_ + fps) + 1):
            t = (f - J - D_) / fps
            z = v_ * t - 4.9 * t * t
            o.location = (x1 + w * t * math.cos(a), y1 + w * t * math.sin(a), z) if t >= 0 and z > -.05 else (0, 0, -50)
            o.keyframe_insert("location", frame=f)
    ringm = st.glow("ripple", (.70, .84, .95), .55)
    spots = [(3.6, 3.2), (.2, 4.4), (3.0, 5.4), (5.0, 4.8), (-1.2, 5.6), (1.4, 6.6), (4.2, 7.0), (-.6, 7.4)]
    for i, (x, y) in enumerate(spots):                        # neighbours floating and calling
        e, B = _frog((x, y, -.42), r.uniform(-1.2, 1.2), .62)
        sac = _get("throatsac", (.52, .46, .36), (.78, .72, .60), (.2, .35), 2, .1)
        for s in (-1, 1):
            q = dr.ball("sac", .17, sac, (s * .33, -.42, .62), B, 1, 18)
            for f in range(0, F + 2, 2):
                p = max(0, math.sin(f / fps * 5.2 + i * 1.9)) ** 2 * (math.sin(f / fps * .8 + i) > -.4)
                q.scale = (.35 + .85 * p,) * 3
                q.keyframe_insert("scale", frame=f)
        dr.swing(e, ctx, .03, 1.6, i, 0, 4)
        for w in range(2):
            o = st.tube("ring", [(math.cos(TAU * q / 40), math.sin(TAU * q / 40), 0) for q in range(41)], .012, ringm)
            for f in range(0, F + 3, 3):
                u = (f / fps * .5 + w * .5 + i * .37) % 1
                s = .5 + 1.0 * u
                o.location, o.scale = (x, y, .012 if u < .9 else -5), (s, s * .8, max(.05, 1 - u))
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("scale", frame=f)
    st.motes(70, ((-4, 6), (-1, 8), (.3, 5)), .010, st.glow("gnat", (1, .92, .66), 1.8), F, (.05, 0, .04), 5)
    st.light("SUN", (-6, -3, 7), (1.5, 3, 0), 3.3, (1, .90, .70), .03)
    st.light("AREA", (-3.4, -4.6, 4.6), (.4, .2, .5), 230, (1, .94, .82), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -4.2, 5.0), (1.5, 1.4, .5), 220, (.60, .78, 1), 3).visible_glossy = False
    st.camera((-.5, -7.8, 2.7), (.40, 1.6, 1.95), ctx.move, ctx.amount, F, 29, (1.5, 1.4, .9), 5)
    st.grade((.80, .86, .84), 12, 55, .30, .55, 1.0, .02)


ALL = (frog_autumn, frog_frozen, frog_cells, frog_flatline, frog_pond)
COOL = ((.94, .97, 1), (.56, .74, 1), .95)
_S = dict(at=(-1.15, -2.4, None), scale=.80, yaw=28, outfit="none", calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=COOL)
_I = dict(_S, at=(-1.15, -2.2, 0), front=dict(at=(-.85, -2.8, 0), yaw=0))
SETS = {
    "frog_autumn": dict(_S, hero=(1.4, 1.0, 1.1), look=(1.4, 1.0, 1.6), act="lean_in", cam=((-.5, -7.4, 2.2), (.40, 1.5, 1.95), 31), at=(-1.20, -2.1, None), light=((1, .86, .64), (.58, .74, 1), 1.0)),
    "frog_frozen": dict(_S, hero=(1.4, 1.4, 1.2), look=(1.4, 1.4, 1.3), act="lean_in", cam=((-.5, -7.8, 2.4), (.40, 1.5, 2.45), 29)),
    "frog_cells": dict(_I, hero=(1.45, 1.6, 2.3), look=(1.45, 1.6, 2.8), act="amazed", cam=((-.5, -7.8, 2.3), (.35, 1.7, 2.45), 29), light=((1, .84, .66), (.50, .70, 1), .95)),
    "frog_flatline": dict(_I, hero=(1.4, 1.2, 1.7), look=(1.5, 1.6, 2.4), act="lean_in", cam=((-.5, -7.6, 2.9), (.40, 1.5, 2.35), 30), light=((1, .88, .70), (.54, .72, 1), .9)),
    "frog_pond": dict(_S, hero=(1.5, 1.4, .9), look=(1.6, 1.6, 1.3), act="amazed", cam=((-.5, -7.8, 2.7), (.40, 1.6, 1.95), 29), light=((1, .94, .82), (.60, .78, 1), 1.0)),
}
