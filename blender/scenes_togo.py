"""Togo and the 1925 serum run: Nome in the snow, the pup who jumped through a window, the relay on a map, the sea ice, and Balto's statue."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_astrocat as ac
import scenes_ghost as gs
import scenes_hoax as hoax
import scenes_ice as ice
import scenes_race as race
import scenes_sky as sky
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau
COATS = {  # back, underside
    "togo": (((.060, .050, .042), (.200, .165, .130)), ((.33, .29, .24), (.66, .60, .52))),
    "grey": (((.050, .054, .062), (.165, .175, .195)), ((.42, .42, .42), (.76, .76, .75))),
    "red": (((.110, .066, .038), (.290, .195, .125)), ((.42, .40, .38), (.76, .73, .70))),
    "balto": (((.009, .009, .011), (.045, .045, .052)), ((.30, .29, .28), (.62, .61, .59))),
}


def _get(name, *a, **k):
    return bpy.data.materials.get(name) or st.surface(name, *a, **k)


def _parts(coat, mats=None):
    """The pieces of one dog, built once: body, neck and head, upper and lower legs, tail."""
    tag = "sd_" + coat
    if bpy.data.objects.get(tag + "_body"):
        return {k: bpy.data.objects[tag + "_" + k] for k in ("body", "belly", "neck", "head", "face", "upper", "lower", "haunch", "hock", "tail")}
    B, L = ac._blob, ac._limb
    if mats:
        fur = pale = mats
    else:
        a, b = COATS[coat]
        fur, pale = hoax._fur(tag + "fur", *a), hoax._fur(tag + "pale", *b)

    def make(k, mat, build, vox=.013, it=5):
        v, f = [], []
        build(v, f)
        o = hoax._skin(tag + "_" + k, v, f, mat, st.empty("sdpart", (0, 0, 0)), vox, it)
        o.name = tag + "_" + k
        return dr.hide(o)

    def body(v, f):
        B(v, f, (0, .20, .015), (.118, .21, .122))
        B(v, f, (0, -.02, .0), (.135, .22, .150))
        B(v, f, (0, -.20, .02), (.140, .16, .165))
        B(v, f, (0, .34, .02), (.108, .12, .118))

    def belly(v, f):
        B(v, f, (0, -.27, -.025), (.095, .11, .135))
        B(v, f, (0, -.05, -.075), (.098, .20, .090))

    def neck(v, f):
        L(v, f, [(0, .06, -.05), (0, -.04, .07), (0, -.09, .15)], [.120, .100, .086])

    def head(v, f):
        B(v, f, (0, .0, .0), (.094, .100, .084))
        for s in (-1, 1):
            L(v, f, [(s * .056, .025, .060), (s * .066, .025, .115), (s * .069, .020, .160)], [.034, .025, .008])

    def face(v, f):
        L(v, f, [(0, -.065, -.022), (0, -.140, -.036), (0, -.178, -.040)], [.056, .042, .033])
        for s in (-1, 1):
            B(v, f, (s * .050, -.052, -.022), (.042, .045, .046))
            B(v, f, (s * .034, -.084, .038), (.018, .014, .013))
    P = {"body": make("body", fur, body), "belly": make("belly", pale, belly), "neck": make("neck", fur, neck), "head": make("head", fur, head, .010), "face": make("face", pale, face, .010)}
    P["upper"] = make("upper", fur, lambda v, f: L(v, f, [(0, 0, .04), (0, .0, -.10), (0, .01, -.20)], [.066, .052, .037]))
    P["lower"] = make("lower", pale, lambda v, f: (L(v, f, [(0, 0, .02), (0, 0, -.12), (0, 0, -.225)], [.036, .030, .031]), B(v, f, (0, -.022, -.235), (.038, .052, .025))), .010)
    P["haunch"] = make("haunch", fur, lambda v, f: L(v, f, [(0, .0, .05), (0, -.02, -.09), (0, -.01, -.20)], [.086, .072, .040]))
    P["hock"] = make("hock", pale, lambda v, f: (L(v, f, [(0, 0, .02), (0, .055, -.09), (0, .040, -.225)], [.040, .030, .030]), B(v, f, (0, .018, -.235), (.038, .052, .025))), .010)
    P["tail"] = make("tail", fur, lambda v, f: L(v, f, [(0, 0, 0), (0, .12, .13), (0, .06, .26), (0, -.06, .25)], [.042, .064, .064, .028]))
    return P


def _dog(ctx, loc, yaw, k=1.0, coat="grey", seed=0, pose="run", harness=True, pup=False, mats=None, still=False, rate=9.0):
    """A sled dog facing -Y. pose: run (legs gallop), stand, sit or leap. Returns its root and head."""
    P = _parts(coat, mats)
    g = st.empty("sleddog", loc)
    g.scale, g.rotation_euler = (k, k, k), (0, 0, yaw)
    t_ = st.empty("trunk", (0, 0, .50), g)
    if pose == "sit":
        t_.rotation_euler, t_.location = (-.72, 0, 0), (0, .02, .42)
    for n_ in ("body", "belly"):
        dr.copy(P[n_], (0, 0, 0), parent=t_)
    nk = st.empty("sdneck", (0, -.27, .07), t_)
    dr.copy(P["neck"], (0, 0, 0), parent=nk)
    H = st.empty("sdhead", (0, -.115, .20), nk)
    H.scale = (1.42,) * 3 if pup else (1, 1, 1)
    dr.copy(P["head"], (0, 0, 0), parent=H)
    dr.copy(P["face"], (0, 0, 0), parent=H)
    if not mats:
        dr.ball("nose", .017, race._mat("beady"), (0, -.212, -.030), H, .9, 12)
        hoax._eyes(H, -.093, .012, .040, .0135)
        if pose in ("run", "leap"):
            dr.ball("tongue", .020, _get("dogtongue", (.36, .07, .08), (.58, .16, .17), (.25, .4)), (.018, -.150, -.085), H, 1.6, 12).scale = (.9, .5, 2.0)
    else:
        dr.ball("nose", .017, mats, (0, -.212, -.030), H, .9, 12)
    tl = st.empty("sdtail", (0, .42, .08), t_)
    dr.copy(P["tail"], (0, 0, 0), parent=tl)
    legs = []
    for y, up, lo, ph in ((-.24, "upper", "lower", 0.0), (.30, "haunch", "hock", 2.1)):
        for s in (-1, 1):
            a = st.empty("sdleg", (s * .085, y, -.05), t_)
            dr.copy(P[up], (0, 0, 0), parent=a)
            e = st.empty("sdknee", (0, 0, -.20), a)
            dr.copy(P[lo], (0, 0, 0), parent=e)
            legs.append((a, e, ph + (.55 if s > 0 else 0), y < 0))
            if pose == "stand":
                a.rotation_euler, e.rotation_euler = (.10 if y > 0 else 0, 0, 0), (-.10 if y > 0 else 0, 0, 0)
            elif pose == "sit":
                a.rotation_euler, e.rotation_euler = ((.72, 0, 0), (0, 0, 0)) if y < 0 else ((-.75, 0, s * -.12), (1.05, 0, 0))
            elif pose == "leap":
                a.rotation_euler, e.rotation_euler = ((-1.15, 0, 0), (.45, 0, 0)) if y < 0 else ((1.05, 0, 0), (-.25, 0, 0))
    if pose == "sit":
        nk.rotation_euler, H.rotation_euler = (.52, 0, 0), (.16, 0, 0)
        tl.rotation_euler = (-1.1, 0, 0)
    if harness:
        strap = _get("sledharness", (.24, .020, .016), (.44, .050, .040), (.6, .8))
        for y, z, r in ((-.16, .02, .162), (-.02, .0, .158)):
            q = st.lathe("harness", [(r - .010, -.018), (r, -.018), (r, .018), (r - .010, .018)], strap, 28, t_)
            q.location, q.rotation_euler = (0, y, z), (math.pi / 2, 0, 0)
        for s in (-1, 1):
            st.tube("trace", [(s * .150, -.15, .04), (s * .148, .10, .05), (s * .10, .40, .05)], .010, strap, t_)
    if still:
        return g, H
    F, fps = ctx.frames, ctx.fps
    step = 2 if pose == "run" else 3
    for f in range(0, F + step, step):
        t = f / fps
        if pose == "run":
            w = t * rate + seed * 1.7
            for a, e, ph, front in legs:
                q = math.sin(w + ph)
                a.rotation_euler = (-.62 * q - (.05 if front else -.08), 0, 0)
                lift = max(0, math.cos(w + ph))
                e.rotation_euler = ((1.05 if front else -.55) * lift + (.05 if front else 0), 0, 0)
                a.keyframe_insert("rotation_euler", frame=f)
                e.keyframe_insert("rotation_euler", frame=f)
            t_.location, t_.rotation_euler = (0, 0, .485 + .035 * math.sin(w + .8)), (.06 * math.sin(w), 0, 0)
            t_.keyframe_insert("location", frame=f)
            t_.keyframe_insert("rotation_euler", frame=f)
            nk.rotation_euler = (.42 - .07 * math.sin(w), 0, .06 * math.sin(t * 1.3 + seed))
            H.rotation_euler = (-.30, 0, 0)
            H.keyframe_insert("rotation_euler", frame=f)
        else:
            nk.rotation_euler = ((.52 if pose == "sit" else 0) + .06 * math.sin(t * 1.5 + seed), 0, .16 * math.sin(t * .8 + seed))
        nk.keyframe_insert("rotation_euler", frame=f)
        tl.rotation_euler = ((-1.1 if pose == "sit" else (-.5 if pose == "leap" else 0)), .18 * math.sin(t * (7 if pose != "run" else 4) + seed), 0)
        tl.keyframe_insert("rotation_euler", frame=f)
    return g, H


def _sled(parent, cargo=True):
    wood, rope = gs._wood("sledwood", (.120, .072, .036), (.320, .210, .115)), _get("tentrope", (.24, .20, .13), (.44, .38, .26), (.85, .97))
    for s in (-1, 1):
        st.tube("runner", [(s * .28, 1.25, .04), (s * .28, -.2, .03), (s * .28, -.95, .06), (s * .28, -1.2, .30)], .028, wood, parent)
        for y in (-.7, 0, .7):
            st.tube("strut", [(s * .28, y, .04), (s * .26, y, .18), (s * .24, y, .32)], .020, wood, parent)
        st.tube("handle", [(s * .24, .7, .30), (s * .24, .95, .75), (s * .20, 1.10, 1.02)], .022, wood, parent)
        st.tube("siderail", [(s * .24, -1.0, .34), (s * .26, .0, .52), (s * .24, .9, .70)], .016, wood, parent)
    st.tube("bar", [(-.20, 1.10, 1.02), (0, 1.11, 1.02), (.20, 1.10, 1.02)], .022, wood, parent)
    for i in range(7):
        st.box("slat", (.56, .15, .025), (0, -.78 + i * .26, .33), wood, .005, parent=parent)
    if cargo:
        fur = hoax._fur("cargofur", (.090, .058, .034), (.250, .180, .115))
        v, f = [], []
        ac._blob(v, f, (0, -.05, .47), (.25, .52, .17))
        ac._blob(v, f, (0, .32, .52), (.23, .26, .19))
        hoax._skin("cargo", v, f, fur, parent, .022, 5)
        box = gs._planks("serumwood", (.200, .140, .080), (.430, .325, .205), .10)
        st.box("serum", (.36, .30, .26), (0, -.12, .74), box, .012, parent=parent)
        red = race._mat("flred")
        st.box("cross", (.05, .012, .16), (0, -.275, .74), red, 0, parent=parent)
        st.box("cross", (.16, .014, .05), (0, -.275, .74), red, 0, parent=parent)
        for y in (-.5, -.12, .25):
            st.tube("lash", [(-.26, y, .36), (-.20, y, .60 + .28 * (y == -.12)), (0, y, .66 + .22 * (y == -.12)), (.20, y, .60 + .28 * (y == -.12)), (.26, y, .36)], .012, rope, parent)


def _team(ctx, loc, yaw, speed=.55, pairs=3, lead="togo", k=1.0, gap=1.12, ground=0.0, stopped=False, rate=9.0):
    """A dog team, sled and driver running toward -Y of the team's own frame, single leader in front."""
    T = st.empty("team", loc)
    T.rotation_euler, T.scale = (0, 0, yaw), (k, k, k)
    rope = _get("tentrope", (.24, .20, .13), (.44, .38, .26), (.85, .97))
    d, _ = _dog(ctx, (0, 0, ground), 0, 1.04, lead, 0, "stand" if stopped else "run", rate=rate)
    d.parent = T
    coats = ("grey", "red", "grey", "togo", "red", "grey", "grey", "red")
    for i in range(pairs * 2):
        x, y = (-.34 if i % 2 else .34), gap * (1 + i // 2)
        d, _ = _dog(ctx, (x, y, ground), 0, .97 + .02 * (i % 3), coats[i % 8], i + 1, "stand" if stopped else "run", rate=rate)
        d.parent = T
        st.tube("tug", [(x * .9, y + .34, .53), (x * .4, y + .72, .47), (0, y + 1.0, .44)], .010, rope, T)
    end = gap * pairs + 1.6
    st.tube("gangline", [(0, .42, .53), (0, end * .5, .45), (0, end, .32)], .014, rope, T)
    S = st.empty("sledbase", (0, end + 1.1, 0), T)
    _sled(S)
    p = ice._parka(ctx, (0, 1.55, .06), 0, 1.0, ((.95, .55), (.95, .55)), (.115, .078, .042))
    p = p[0] if isinstance(p, tuple) else p
    p.parent = S
    if not stopped:
        for f in range(0, ctx.frames + 3, 3):
            t = f / ctx.fps
            T.location = (loc[0] + math.sin(yaw) * speed * t, loc[1] - math.cos(yaw) * speed * t, loc[2])
            T.keyframe_insert("location", frame=f)
            S.rotation_euler = (.012 * math.sin(t * 6), .025 * math.sin(t * 2.3), .015 * math.sin(t * 1.7))
            S.keyframe_insert("rotation_euler", frame=f)
    return T


def _blizzard(ctx, n=420, speed=5.5, seed=4, area=((-8, 9), (-5, 16), 6.5), size=.012, low=.6):
    """Snow blown sideways: every flake is a short streak on a straight path."""
    a = dr.hide(dr.ball("driftflake", 1, st.surface("flake", (.75, .78, .82), (.90, .92, .95), (.8, .9)), (0, 0, 0), None, 1, 8))
    r, T = random.Random(seed), ctx.frames / ctx.fps
    span = speed * 1.2 * T + area[0][1] - area[0][0]
    for i in range(int(n * max(1, span / 30))):
        v = speed * r.uniform(.8, 1.2)
        z = area[2] * r.random() ** (1 + low)
        s = r.uniform(.6, 1.5) * size
        x0, y = area[0][1] - r.uniform(0, span), r.uniform(*area[1])
        o = dr.copy(a, (x0, y, z), (0, .08, 0), (s * 3.2, s, s))
        for f, t in ((0, 0), (ctx.frames, T)):
            o.location = (x0 + v * t, y, z + .10 * math.sin(i) * t)
            o.keyframe_insert("location", frame=f)


def _house(x, y, w, h, yaw, i, lamp=1.6, roof=1.1):
    """A small Alaskan frame house with a snow roof, lit windows and a smoking stovepipe."""
    e = st.empty("nomehouse", (x, y, 0))
    e.rotation_euler = (0, 0, yaw)
    pal = (((.110, .075, .045), (.300, .215, .140)), ((.060, .085, .095), (.170, .225, .245)), ((.135, .110, .080), (.340, .290, .225)), ((.120, .045, .032), (.290, .125, .090)))[i % 4]
    wall, snow = gs._planks("alaskawall%d" % (i % 4), *pal, .22), ice._snow("roofsnow")
    D = 3.4
    st.box("walls", (w, D, h), (0, D / 2, h / 2), wall, .02, parent=e)
    a, b = w / 2 + .25, roof + .0
    st.mesh_obj("gable", [(-w / 2, .0, h), (w / 2, .0, h), (0, .0, h + roof * w / (w + .5))], [(0, 1, 2)], wall, False, e)
    v = []
    for yy in (-.35, D + .3):
        for t in (0, .30):
            v += [(-a, yy, h - .10 + t * .8), (0, yy, h + b + t), (a, yy, h - .10 + t * .8)]
    o = st.mesh_obj("snowroof", v, [(0, 1, 4, 3), (1, 2, 5, 4), (6, 9, 10, 7), (7, 10, 11, 8), (3, 4, 10, 9), (4, 5, 11, 10), (0, 3, 9, 6), (2, 8, 11, 5), (0, 6, 7, 1), (1, 7, 8, 2)], snow, False, e)
    bv = o.modifiers.new("b", "BEVEL")
    bv.width, bv.segments = .09, 4
    door, trim = gs._wood("storedoor", (.045, .028, .018), (.140, .090, .058)), _get("housetrim", (.36, .36, .34), (.60, .60, .57), (.6, .8), 4, .3)
    st.box("door", (.85, .08, 1.75), (-w * .22, -.02, .95), door, .01, parent=e)
    st.box("doorframe", (1.02, .06, 1.90), (-w * .22, .0, .97), trim, .01, parent=e)
    g = st.glow("nomelamp", (1, .62, .28), lamp)
    st.box("pane", (.95, .06, .95), (w * .24, -.02, 1.45), g, .01, parent=e)
    for q in ((1.12, .10, .08, 0, .50), (1.12, .10, .08, 0, -.50), (.08, .10, 1.08, .52, 0), (.08, .10, 1.08, -.52, 0), (.045, .09, .95, 0, 0), (.95, .09, .045, 0, 0)):
        st.box("frame", q[:3], (w * .24 + q[3], -.035, 1.45 + q[4]), trim, .005, parent=e)
    st.box("sillsnow", (1.14, .16, .08), (w * .24, -.08, 2.05), snow, .03, parent=e)
    st.tube("stovepipe", [(w * .22, 1.6, h), (w * .22, 1.6, h + roof * .9), (w * .22, 1.6, h + roof + .8)], .09, _get("solboot", (.012, .009, .007), (.040, .030, .024), (.35, .55)), e)
    q = st.light("AREA", (w * .24, -.35, 1.45), (w * .24, -3, .2), 26 * lamp, (1, .62, .30), .9)
    q.parent = e
    q.visible_camera = q.visible_glossy = False
    return e, (w * .22, 1.6, h + roof + .9)


def _smoke(ctx, at, n=9, k=.22, drift=.45, seed=0):
    m = bpy.data.materials.get("housesmoke")
    if not m:
        m, nd, b = st.material("housesmoke")
        fc = nd.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
        a = nd.math("MULTIPLY", nd.math("SUBTRACT", 1, nd.math("POWER", fc, .9)), .16)
        nd.link(nd.add("ShaderNodeMixShader", {0: a, 1: nd.add("ShaderNodeBsdfTransparent").outputs[0], 2: nd.add("ShaderNodeBsdfDiffuse", {"Color": (.62, .66, .74, 1)}).outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    puff = bpy.data.objects.get("hsmoke") or dr.hide(dr.ball("hsmoke", 1, m, (0, 0, 0), None, 1, 20))
    for i in range(n):
        o = dr.copy(puff, at, (0, 0, i), k)
        o.visible_shadow = False
        for f in range(0, ctx.frames + 6, 6):
            u = ((f / ctx.fps) * .16 + i / n)
            c, u = int(u), u % 1
            s = k * (.5 + 3.2 * u) * st.smooth(u / .12) * st.smooth((1 - u) / .25) + .001
            o.location, o.scale = (at[0] + drift * 4 * u ** 1.3 + .10 * math.sin(i * 3 + u * 5), at[1], at[2] + 2.6 * u), (s, s, s)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)


def nome_street(ctx):
    """Nome, Alaska, winter 1925: snowed-in wooden houses with lit windows. show=doctor: the doctor hurries out with his bag and lantern under the northern lights. show=arrive: before dawn, the last team reaches him."""
    arrive, F, fps, r = ctx.p.get("show", "doctor") == "arrive", ctx.frames, ctx.fps, random.Random(1925)
    if arrive:
        sky._daysky((.030, .070, .200), (.80, .46, .34), .55, .55)
    else:
        st.world_stars(1.3, (.010, .022, .055))
        sun.aurora(ctx, sun.GREEN, 60, 9, 28, 3, .60, 6, 62)
    gz = lambda x, y: .10 * st.fbm(x, y, 2.0, 5, 9) * (1 - math.exp(-((x - .8) / 2.4) ** 2)) + .55 * st.smooth((abs(x - .9) - 2.7) / 1.4) * (y > 3.4) + max(0, y - 30) * .02
    st.terrain("snowstreet", 80, 330, gz, ice._snow("nomesnow"), (0, 28))
    tips = []
    for i, (x, y, w, h, a) in enumerate(((-4.35, 7.6, 3.6, 2.9, .28), (5.35, 6.6, 3.8, 3.1, -.32), (-4.7, 13.4, 3.4, 3.2, .18), (5.0, 12.8, 3.4, 2.8, -.20), (-4.2, 19.2, 3.4, 2.8, .10), (4.8, 19.0, 3.6, 3.3, -.12), (-4.8, 25, 3.6, 3, .05), (4.9, 25.4, 3.4, 2.8, -.06))):
        e, tip = _house(x, y, w, h, a, i, 1.7 if not arrive else 1.4)
        c, s = math.cos(a), math.sin(a)
        p = (x + tip[0] * c - tip[1] * s, y + tip[0] * s + tip[1] * c, tip[2])
        _smoke(ctx, p, 8, .20, .40, i)
    # the church with its spire at the end of the street
    white, snow = gs._planks("churchwall", (.300, .300, .290), (.560, .560, .540), .20), ice._snow("roofsnow")
    st.box("nave", (4.0, 6, 3.6), (.7, 34, 1.8), white, .02)
    st.mesh_obj("naveroof", [(-1.6, 30.9, 3.5), (.7, 30.9, 5.6), (3.0, 30.9, 3.5), (-1.6, 37, 3.5), (.7, 37, 5.6), (3.0, 37, 3.5)], [(0, 1, 4, 3), (1, 2, 5, 4), (0, 2, 1)], snow, False)
    st.box("tower", (1.5, 1.5, 6.4), (.7, 30.6, 3.2), white, .02)
    st.lathe("spire", [(0, 3.3), (1.15, 0), (0, 0)], _get("spireslate", (.050, .058, .070), (.140, .155, .180), (.6, .8), 2, .4), 4, None).location = (.7, 30.6, 6.4)
    for x, y, w, h in ((.7, 29.83, .7, 1.1),):
        st.box("belfry", (w, .06, h), (x, y, 5.2), st.glow("nomelamp", (1, .62, .28), 1.6), .01)
    st.box("churchdoor", (.9, .08, 1.7), (.7, 29.82, .95), gs._wood("storedoor", (.045, .028, .018), (.140, .090, .058)), .01)
    # telegraph poles down one side
    pole, wire = gs._wood("polewood", (.050, .034, .022), (.150, .105, .070)), _get("lorryblack", (.008, .008, .009), (.026, .026, .028), (.5, .8), 5, .3)
    ys = (4.6, 11.0, 17.4, 23.8, 30.2)
    for i, y in enumerate(ys):
        st.tube("pole", [(3.05, y, 0), (3.05, y, 2.8), (3.05, y, 5.4)], .075, pole)
        st.box("arm", (1.3, .09, .09), (3.05, y, 5.0), pole, .01)
        for s in (-.5, 0, .5):
            dr.ball("insulator", .045, _get("insul", (.20, .36, .32), (.40, .60, .54), (.1, .2)), (3.05 + s, y, 5.09), None, 1.3, 10)
            if i:
                p = ys[i - 1]
                st.tube("wire", [(3.05 + s, p, 5.12), (3.05 + s, (p + y) / 2, 4.82), (3.05 + s, y, 5.12)], .010, wire)
    M = sun._folk()
    coat = _get("doctorcoat", (.060, .042, .028), (.170, .125, .088), (.85, .97), 4, .6, 26)
    fx, fy, fa = (2.55, 1.9, -.85) if arrive else (1.35, 2.6, -.10)
    g, h = sun._man((fx, fy, gz(fx, fy)), fa, coat, M["pants"], M["skin"], _get("doctorhat", (.030, .024, .020), (.095, .078, .066), (.8, .95)), 1.14, ((1.05, .55), (.15, .15)) if not arrive else ((1.7, .4), (.5, .4)))
    scarf = race._mat("flred")
    st.lathe("scarf", [(.090, 0), (.125, .01), (.125, .07), (.090, .08)], scarf, 26, g).location = (0, -.01, 1.50)
    st.box("scarfend", (.10, .03, .42), (.07, -.19, 1.33), scarf, .02, (.12, 0, .1), g)
    lan = st.empty("lantern", (0, -.03, -.46), h[0])
    brass = _get("lampbrass", (.33, .21, .06), (.60, .42, .15), (.2, .35), 5, .2, metallic=1)
    st.lathe("lanbase", [(0, 0), (.075, 0), (.075, .03), (.05, .05), (0, .05)], brass, 24, lan).location = (0, 0, -.28)
    st.lathe("lantop", [(0, .09), (.03, .08), (.072, .02), (.072, 0), (0, 0)], brass, 24, lan).location = (0, 0, -.06)
    dr.ball("lanflame", .048, st.glow("lanflame", (1, .62, .24), 16), (0, 0, -.15), lan, 1.35, 14)
    for a in (0, TAU / 3, 2 * TAU / 3):
        st.tube("lanbar", [(.068 * math.cos(a), .068 * math.sin(a), -.24), (.072 * math.cos(a), .072 * math.sin(a), -.15), (.068 * math.cos(a), .068 * math.sin(a), -.05)], .006, brass, lan)
    st.tube("lanhook", [(-.06, 0, -.03), (0, 0, .07), (.06, 0, -.03)], .006, brass, lan)
    q = st.light("POINT", (0, -.12, -.15), (0, 0, 0), 46, (1, .62, .28), .06)
    q.parent = lan
    q.visible_camera = q.visible_glossy = False
    leather = _get("bagleather", (.030, .014, .008), (.105, .052, .030), (.35, .55), 5, .5)
    bag = st.empty("doctorbag", (0, 0, -.52), h[1])
    st.box("bag", (.22, .48, .28), (0, 0, -.14), leather, .07, parent=bag)
    st.box("bagclasp", (.235, .10, .04), (0, 0, -.01), brass, .01, parent=bag)
    st.tube("baghandle", [(0, -.12, .0), (0, 0, .10), (0, .12, .0)], .014, leather, bag)
    if arrive:
        dr.swing(g, ctx, .05, 1.6, 0, 2, base=fa)
        _team(ctx, (.70, .65, 0), .16, .10, 3, "balto", 1.28, 1.12, .0, rate=6.5)
        for i, (x, y, a, up) in enumerate(((-1.75, 5.2, .7, True), (-1.9, 6.3, .8, False), (3.2, 5.6, -.8, False), (2.9, 4.4, -.9, True), (-2.2, 7.9, .7, True))):
            c = ((.060, .055, .048), (.170, .155, .135)), ((.040, .050, .070), (.110, .135, .180)), ((.105, .075, .045), (.260, .195, .130))
            m = _get("civcoat%d" % (i % 3), *c[i % 3], (.85, .97), 4, .6, 26)
            p, hh = sun._man((x, y, gz(x, y)), a, m, M["pants"], M["skin"], _get("feltcap", (.10, .062, .035), (.24, .16, .095), (.8, .95)), 1.10, ((2.65, .25), (.4, .6)) if up else ((.5, .9), (.5, .9)))
            if up:
                for f in range(0, F + 2, 2):
                    hh[0].parent.rotation_euler = (-2.65, .25 * math.sin(f / fps * 5 + i), 0)
                    hh[0].parent.keyframe_insert("rotation_euler", frame=f)
            dr.swing(p, ctx, .06, 1.2, i, 2, base=a)
        st.light("SUN", (4.5, 7, 3.2), (0, 3, 0), 1.6, (1, .62, .42), .05)
        st.light("AREA", (-3.8, -4.8, 4.8), (.8, 1.2, .8), 420, (1, .82, .64), 2.6).visible_glossy = False
        st.light("AREA", (4.8, -3.6, 5.4), (1, 1.5, .6), 330, (.55, .70, 1), 3).visible_glossy = False
    else:
        for f in range(0, F + 2, 2):
            t = f / fps
            g.location = (fx - .10 * t, fy - .30 * t, gz(fx, fy) + .025 * abs(math.sin(t * 4.2)))
            g.rotation_euler = (0, .035 * math.sin(t * 4.2), fa)
            g.keyframe_insert("location", frame=f)
            g.keyframe_insert("rotation_euler", frame=f)
        st.light("AREA", (-3.8, -4.8, 4.8), (.8, 1.0, .8), 230, (1, .80, .58), 2.6).visible_glossy = False
        st.light("AREA", (4.8, -2.4, 6.0), (1, 3, .6), 420, (.45, .66, 1), 3).visible_glossy = False
        st.light("SUN", (-3, 6, 8), (0, 3, 0), .55, (.46, .66, 1), .05)
    race._snowfall(ctx, 150, ((-6, 7), (-4, 16), 7), 3, .35, .014)
    st.camera((-.5, -8.0, 2.2), (.25, 1.7, 2.45), ctx.move, ctx.amount, F, 29, (1.0, 2.0, 1.2), 5)
    st.grade(*((.40, .36, .44), 26, 110, .30) if arrive else ((.06, .10, .18), 26, 110, .25), bloom=.6, threshold=.95, exposure=.10 if arrive else .20)


def pup_window(ctx):
    """A log cabin in the snow on a bright winter day, in slow motion: a husky pup sails out through a bursting window toward the kennel he misses."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1913)
    sky._daysky((.030, .150, .470), (.70, .80, .92), .95, .30)
    gz = lambda x, y: .12 * st.fbm(x, y, 2.2, 5, 9) * (1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.5) / 1.3) ** 2)) + max(0, y - 14) * .06
    st.terrain("cabinsnow", 90, 320, gz, ice._snow("cabinsnow"), (0, 30))
    leaf, bark = st.surface("needles", (.006, .020, .012), (.026, .062, .034), (.8, .95), 2, .6, 9), st.surface("bark", (.030, .018, .010), (.10, .062, .036), (.85, .97), 4, .9, 18)
    kinds = [sun._pine(i, leaf, bark) for i in range(3)]
    for i in range(70):
        x, y = r.uniform(-16, 18), r.uniform(13, 30)
        k = r.uniform(.8, 1.5)
        for o in (kinds[i % 3] if isinstance(kinds[0], (list, tuple)) else (kinds[i % 3],)):
            dr.copy(o, (x, y, gz(x, y) - .1), (0, 0, r.uniform(0, 6)), k)
    # the cabin, its long wall facing us; logs with round ends
    log, chink, snow = st.surface("cabinlog", (.075, .046, .026), (.230, .155, .095), (.75, .92), 2, .7, 14), st.surface("chinking", (.28, .26, .22), (.46, .43, .37), (.85, .97), 5, .5), ice._snow("roofsnow")
    X0, X1, Y, H = -2.7, 5.4, 4.6, 3.05
    WX, WZ, W2, H2 = 1.75, 1.72, .78, .66              # window centre and half size
    for i in range(11):
        z = .14 + i * .28
        spans = ((X0 - .3, X1 + .3),) if abs(z - WZ) > H2 + .10 else ((X0 - .3, WX - W2 - .05), (WX + W2 + .05, X1 + .3))
        for a, b in spans:
            q = st.lathe("log", [(0, 0), (.150, 0), (.155, .1), (.150, (b - a) / 2), (.155, b - a - .1), (.150, b - a), (0, b - a)], log, 18)
            q.location, q.rotation_euler = (a, Y + .02 * math.sin(i * 5), z), (0, math.pi / 2, 0)
        q = st.lathe("sidelog", [(0, 0), (.150, 0), (.150, 4.4), (0, 4.4)], log, 18)
        q.location, q.rotation_euler = (X0, Y - .30, z + .14), (-math.pi / 2, 0, 0)
    for a, b, z0, z1 in ((X0, WX - W2, 0, H), (WX + W2, X1, 0, H), (WX - W2, WX + W2, 0, WZ - H2), (WX - W2, WX + W2, WZ + H2, H)):
        st.box("chink", (b - a, .10, z1 - z0), ((a + b) / 2, Y + .06, (z0 + z1) / 2), chink, 0)
    dark = st.surface("cabininside", (.050, .030, .018), (.140, .090, .055), (.8, .95), 2, .4)
    st.box("backwall", (3.4, .1, 2.6), (WX, Y + 2.6, 1.6), dark, 0)
    for x in (WX - 1.7, WX + 1.7):
        st.box("sidewall", (.1, 2.5, 2.6), (x, Y + 1.35, 1.6), dark, 0)
    st.box("ceil", (3.4, 2.5, .1), (WX, Y + 1.35, 2.95), dark, 0)
    q = st.light("POINT", (WX + .3, Y + 1.5, 2.3), (0, 0, 0), 130, (1, .66, .34), .12)
    q.visible_camera = q.visible_glossy = False
    dr.ball("cabinlamp", .08, st.glow("tentlamp", (1, .72, .36), 10), (WX + .35, Y + 1.9, 2.25), None, 1.4, 16)
    roof = st.mesh_obj("roof", [(X0 - .5, Y - .75, H - .05), (X1 + .5, Y - .75, H - .05), (X1 + .5, Y + 2.2, H + 1.5), (X0 - .5, Y + 2.2, H + 1.5)], [(0, 1, 2, 3)], snow, False)
    m = roof.modifiers.new("t", "SOLIDIFY")
    m.thickness, m.offset = .38, 1
    b_ = roof.modifiers.new("b", "BEVEL")
    b_.width, b_.segments = .15, 5
    icicle = dr.glass("icicle", (.86, .94, 1.0), .8)
    for i in range(34):
        L = r.uniform(.12, .55)
        st.tube("icicle", [(X0 - .4 + i * .265, Y - .74, H - .02), (X0 - .4 + i * .265, Y - .74, H - .02 - L * .5), (X0 - .4 + i * .265, Y - .74, H - .02 - L)], .035, icicle, None, lambda u: 1.1 - 1.0 * u)
    trim = _get("housetrim", (.36, .36, .34), (.60, .60, .57), (.6, .8), 4, .3)
    for q in ((2 * W2 + .26, .16, .13, 0, H2 + .06), (2 * W2 + .34, .24, .12, 0, -H2 - .06), (.13, .16, 2 * H2 + .1, W2 + .06, 0), (.13, .16, 2 * H2 + .1, -W2 - .06, 0)):
        st.box("winframe", q[:3], (WX + q[3], Y - .14, WZ + q[4]), trim, .012)
    st.box("sillsnow", (.5, .20, .07), (WX - W2 + .2, Y - .20, WZ - H2 + .04), snow, .03)
    door = gs._planks("cabindoor", (.110, .045, .030), (.290, .135, .090), .16)
    st.box("door", (1.05, .12, 2.1), (-1.05, Y - .16, 1.10), door, .015)
    for x in (-1.63, -.47):
        st.box("jamb", (.12, .16, 2.25), (x, Y - .15, 1.12), trim, .01)
    st.box("lintel", (1.30, .16, .13), (-1.05, Y - .15, 2.24), trim, .01)
    # jagged glass left in the frame, and shards flying
    glass = dr.glass("windowglass", (.82, .95, .96), .9)
    glint = st.surface("shardglint", (.55, .68, .72), (.80, .90, .93), (.05, .12), 3, 0)
    for i in range(22):
        a = TAU * i / 22
        ex, ez = max(-1, min(1, 1.5 * math.cos(a))) * W2, max(-1, min(1, 1.5 * math.sin(a))) * H2
        l_ = r.uniform(.25, .50)
        t = Vector((-ez, 0, ex)).normalized() * .13
        p = Vector((WX + ex, Y - .10, WZ + ez))
        st.mesh_obj("jag", [tuple(p - t), tuple(p + t), (WX + ex * (1 - l_), Y - .10, WZ + ez * (1 - l_))], [(0, 1, 2)], glint, False)
    for i in range(110):
        s = r.uniform(.025, .12)
        a = [r.uniform(0, TAU) for _ in range(3)]
        v = [(s * math.cos(q), r.uniform(-.004, .004), s * math.sin(q)) for q in (a[0], a[0] + r.uniform(1.6, 2.4), a[0] + r.uniform(3.2, 4.6))]
        o = st.mesh_obj("shard", v, [(0, 1, 2)], glint if i % 3 else glass, False)
        o.modifiers.new("t", "SOLIDIFY").thickness = .006
        p = Vector((WX + r.uniform(-W2, W2), Y - .15, WZ + r.uniform(-H2, H2)))
        d = Vector(((p.x - WX) * 1.2 + r.uniform(-.3, .3) - .5, -r.uniform(.6, 3.4), (p.z - WZ) * .9 + r.uniform(.1, .9)))
        for f in range(0, F + 4, 4):
            u = .30 + .55 * f / F
            q = p + d * u + Vector((0, 0, -1.6 * u * u))
            o.location, o.rotation_euler = (q.x, q.y, max(q.z, .12)), (a[0] + u * 3 * math.cos(i), a[1] + u * 3 * math.sin(i), a[2])
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    # the pup, mid-leap
    d, H_ = _dog(ctx, (WX, Y, WZ), -.42, 1.55, "togo", 0, "leap", False, True)
    for f in range(0, F + 2, 2):
        u = .22 + .62 * f / F
        rx = -.30 + .85 * u
        cx, cy, cz = WX - 1.05 * u, Y + .3 - 3.3 * u, WZ + .55 * u - 1.45 * u * u   # where his middle is
        d.rotation_euler = (rx, .06 * math.sin(u * 9), -.42)
        q = d.rotation_euler.to_matrix() @ Vector((0, 0, .5 * 1.55))
        d.location = (cx - q.x, cy - q.y, cz - q.z)
        d.keyframe_insert("location", frame=f)
        d.keyframe_insert("rotation_euler", frame=f)
    # sled, wood pile, and the way back to the kennels
    e = st.empty("parkedsled", (4.55, 3.1, gz(4.55, 3.1)))
    e.rotation_euler = (0, 0, 1.0)
    _sled(e, False)
    for i in range(16):
        q = st.lathe("firewood", [(0, -.35), (.10, -.35), (.10, .35), (0, .35)], log, 14)
        q.location, q.rotation_euler = (3.6 + (i % 6) * .21 + .1 * (i // 6 % 2), 4.15, .12 + (i // 6) * .19), (math.pi / 2, 0, 0)
    race._snowfall(ctx, 60, ((-6, 7), (-3, 10), 7), 3, .15, .012)
    st.light("SUN", (-5.0, -4.6, 4.6), (0, 3, 0), 2.9, (1, .88, .70), .02)
    st.light("AREA", (4.4, -4.8, 4.8), (1, .8, 1), 240, (.62, .80, 1), 3).visible_glossy = False
    st.camera((-.5, -7.8, 2.1), (.25, 1.5, 2.15), ctx.move, ctx.amount, F, 30, (1.2, 2.6, 1.7), 5)
    st.grade((.78, .84, .92), 36, 160, .10, .45, 1.0, -.03)


COAST = ((-141, 60.0), (-143.9, 60.0), (-146.5, 60.7), (-148.2, 60.0), (-150, 59.5), (-151.8, 59.2), (-151.6, 60.4), (-150.2, 61.1), (-151.8, 60.9), (-153.2, 59.6), (-154.2, 58.8), (-156, 57.6), (-158.3, 56.4), (-161, 55.4), (-162.8, 55.1), (-160.7, 55.9), (-158.5, 57.2), (-157.4, 58.7), (-159, 58.5), (-161.8, 58.7), (-162, 59.8), (-164.2, 60.0), (-165.3, 61.2), (-165.9, 62.0), (-164.8, 62.9), (-162.6, 63.5), (-161.0, 63.6), (-160.8, 64.1), (-161.4, 64.55), (-160.9, 64.8), (-162.2, 64.55), (-163.1, 64.45), (-164.9, 64.47), (-166.3, 64.6), (-166.6, 65.2), (-168.1, 65.65), (-166.2, 66.1), (-164, 66.6), (-162, 66.2), (-162.4, 67.0), (-164, 67.7), (-166.7, 68.35), (-163.8, 69.1), (-161.9, 70.3), (-156.7, 71.35), (-152.3, 70.9), (-147, 70.2), (-141, 69.65))
ROUTE = ((-149.09, 64.56), (-149.35, 65.15), (-150.6, 65.0), (-152.08, 65.17), (-153.6, 64.95), (-155.49, 64.74), (-156.93, 64.73), (-158.1, 64.72), (-158.72, 64.33), (-160.0, 64.0), (-160.79, 63.87), (-161.15, 64.33), (-161.75, 64.62), (-163.03, 64.54), (-163.75, 64.56), (-164.8, 64.46), (-165.41, 64.50))


def serum_map(ctx):
    """A lamplit map room: a carved relief of Alaska on a big table, and the relay route lighting up from the railway to Nome. Togo's stretch is gold."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(674)
    st.world_color((.03, .032, .040), .25)
    floor, wall = gs._planks("mapfloor", (.060, .034, .020), (.190, .120, .074), .24), st.surface("mapwall", (.028, .050, .058), (.075, .115, .125), (.8, .95), 1.4, .3)
    st.box("floor", (16, 16, .1), (0, 3, -.05), floor, 0)
    st.box("wall", (16, .2, 8), (0, 8.2, 4), wall, 0)
    st.box("dado", (16, .12, 1.2), (0, 8.05, .6), gs._wood("mapdado", (.055, .030, .017), (.170, .100, .058)), .02)
    TX, TY, TZ = 1.05, 2.9, 1.0
    wood = gs._wood("maptable", (.070, .036, .019), (.210, .120, .066))
    tilt = st.empty("maptilt", (TX, TY - 1.5, TZ))
    tilt.rotation_euler = (.62, 0, 0)
    W, D = 5.1, 3.6
    st.box("board", (W + .35, D + .35, .14), (0, D / 2, -.14), wood, .03, parent=tilt)
    for q in ((W + .5, .16, .22, 0, -.06), (W + .5, .16, .22, 0, D + .06), (.16, D + .28, .22, W / 2 + .17, D / 2), (.16, D + .28, .22, -W / 2 - .17, D / 2)):
        st.box("mapframe", q[:3], (q[3], q[4], -.03), wood, .03, parent=tilt)
    for x in (-W / 2 + .2, W / 2 - .2):
        for y, z in ((TY - 1.2, .95), (TY + 1.1, 2.4)):
            st.box("leg", (.14, .14, z), (TX + x, y, z / 2), wood, .02)
    # projection: middle of the map at 154W 64N
    def P(lon, lat):
        return ((lon + 154.6) * math.cos(math.radians(64)) * .335, (lat - 58.6) * .335 + .20 - .30)
    poly = [P(*c) for c in COAST]

    def inside(x, y):
        c = False
        for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                c = not c
        return c

    def edge(x, y):
        best = 9
        for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
            dx, dy = x2 - x1, y2 - y1
            u = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy + 1e-9)))
            best = min(best, math.hypot(x - x1 - u * dx, y - y1 - u * dy))
        return best
    route = [P(*c) for c in ROUTE]
    nx, ny = 230, 165
    Z = {}

    def height(x, y):
        s = edge(x, y) + .02 * st.fbm(x, y, .15, 4, 2)
        if not inside(x, y):
            return -.02
        lo, la = x / (.335 * math.cos(math.radians(64))) - 154.6, (y + .10) / .335 + 58.6
        rng = .95 * math.exp(-((la - 62.9 - .8 * math.cos((lo + 150) * .55)) / .75) ** 2) * (lo > -156) + .70 * math.exp(-((la - 68.3) / .8) ** 2) + .55 * math.exp(-((la - 61.0) / .5) ** 2) * (lo > -149)
        d = min(math.hypot(x - a, y - b) for a, b in route)
        return .035 + st.smooth(s / .12) * (.030 + .34 * rng * (1 - 1.8 * abs(st.fbm(x, y, .22, 6, 5))) * st.smooth((d - .05) / .22) + .020 * st.fbm(x, y, .10, 5, 3))
    v = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = -W / 2 + W * i / nx, D * j / ny
            Z[i, j] = height(x, y)
            v.append((x, y, Z[i, j]))
    m, n, b = st.material("mapland")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    z = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 9, "Detail": 8, "Roughness": .6}).outputs[0]
    n.link(n.ramp(n.math("ADD", n.math("MULTIPLY", z, 3.2), n.math("MULTIPLY", n.math("SUBTRACT", a, .5), .10)), [(.0, (.010, .060, .095)), (.055, (.020, .095, .135)), (.075, (.42, .36, .24)), (.20, (.34, .33, .22)), (.42, (.36, .27, .18)), (.62, (.80, .80, .78))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .55
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .25, .25
    st.mesh_obj("relief", v, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)], m, True, tilt)

    def zz(x, y):
        i, j = int((x + W / 2) / W * nx), int(y / D * ny)
        return Z.get((max(0, min(nx, i)), max(0, min(ny, j))), 0)
    # the route, as beads that light up one after another
    seg = []
    for (a, b_) in zip(range(len(route) - 1), range(1, len(route))):
        L = math.hypot(route[b_][0] - route[a][0], route[b_][1] - route[a][1])
        k = max(1, int(L / .040))
        seg += [(route[a][0] + (route[b_][0] - route[a][0]) * q / k, route[a][1] + (route[b_][1] - route[a][1]) * q / k, a) for q in range(k)]
    seg.append((*route[-1], len(route) - 1))
    cool, gold = st.glow("beadcool", (.30, .72, 1), 5), st.glow("beadgold", (1, .62, .14), 8)
    N = len(seg)
    for i, (x, y, a) in enumerate(seg):
        q = dr.ball("bead", .020 if not 10 < a < 13 else .028, gold if 10 < a < 13 else cool, (x, y, max(.045, zz(x, y)) + .022), tilt, .8, 10)
        f0 = int((.35 + 2.6 * i / N) * fps)
        for f, s in ((0, .001), (max(1, f0), .001), (f0 + 5, 1)):
            q.scale = (s,) * 3
            q.keyframe_insert("scale", frame=f)
    # pins with little flags and names
    brass = _get("lampbrass", (.33, .21, .06), (.60, .42, .15), (.2, .35), 5, .2, metallic=1)
    ink, paper = _get("formink", (.016, .018, .040), (.045, .050, .095), (.7, .9)), _get("armyform", (.58, .54, .43), (.80, .76, .64), (.85, .97), 3, .1)
    for (lo, la), t, dx, dy, w in (((-149.09, 64.56), "NENANA", .36, -.27, .86), ((-165.41, 64.50), "NOME", -.02, .42, .62)):
        x, y = P(lo, la)
        st.tube("pin", [(x, y, .04), (x, y, .2), (x, y, .34)], .010, brass, tilt)
        dr.ball("pinhead", .042, race._mat("flred"), (x, y, .36), tilt, 1, 16)
        st.box("label", (w, .22, .02), (x + dx, y + dy, .10), paper, .008, parent=tilt)
        q = wow._text(t, .155, ink, (x + dx, y + dy, .114), (0, 0, 0), tilt, extrude=.001)
    # a small carved dog team running along the gold part
    d, _ = _dog(ctx, (0, 0, 0), 0, .58, "togo", 0, "run", True)
    d.parent = tilt
    gx = [P(*c) for c in ROUTE[11:14]]
    for f in range(0, F + 3, 3):
        u = min(.999, max(0, (f / fps - 1.2) / max(1, F / fps - 1.4)))
        i = int(u * 2)
        w = u * 2 - i
        p, q = gx[i], gx[i + 1]
        x, y = p[0] + (q[0] - p[0]) * w, p[1] + (q[1] - p[1]) * w
        d.location, d.rotation_euler = (x, y + .02, .06), (.55, 0, -math.pi / 2 + .5)
        d.keyframe_insert("location", frame=f)
        d.keyframe_insert("rotation_euler", frame=f)
    # room dressing: hanging lamp, globe, shelves with books
    st.tube("lampcord", [(TX, 3.2, 8), (TX, 3.2, 6.6), (TX, 3.2, 5.2)], .015, _get("lorryblack", (.008, .008, .009), (.026, .026, .028), (.5, .8), 5, .3))
    st.lathe("shade", [(.10, .42), (.14, .42), (.80, .0), (.76, .0), (.10, .38)], _get("lampgreen", (.010, .060, .036), (.030, .130, .080), (.15, .3), 3, .1), 44).location = (TX, 3.2, 4.8)
    dr.ball("lampbulb", .15, st.glow("lampbulb", (1, .78, .46), 9), (TX, 3.2, 4.92), None, 1.1, 20)
    st.light("AREA", (TX, 3.0, 4.75), (TX, 2.6, 1), 135, (1, .78, .50), .9).visible_glossy = False
    bk = [_get("spine%d" % i, *c, (.6, .85), 5, .3) for i, c in enumerate((((.12, .020, .018), (.26, .055, .045)), ((.020, .045, .10), (.055, .105, .20)), ((.030, .065, .035), (.080, .145, .085)), ((.16, .11, .04), (.33, .24, .11)), ((.05, .035, .028), (.14, .10, .08))))]
    for z in (2.6, 3.5, 4.4, 5.3):
        for x0, x1 in ((-3.9, -1.3), (3.4, 5.6)):
            st.box("shelf", (x1 - x0 + .1, .42, .06), ((x0 + x1) / 2, 7.88, z), wood, .01)
            x = x0
            while x < x1 - .1:
                w, h = r.uniform(.05, .12), r.uniform(.42, .66)
                st.box("book", (w, .28, h), (x + w / 2, 7.85, z + .03 + h / 2), r.choice(bk), .008, (0, r.choice((0, 0, 0, .08)), 0))
                x += w + .012
    st.light("AREA", (-3.6, -4.6, 4.6), (.4, .4, 1), 210, (1, .84, .64), 2.6).visible_glossy = False
    st.light("AREA", (4.6, -2.0, 5.0), (1, 3, 1), 190, (.55, .72, 1), 3).visible_glossy = False
    st.light("AREA", (0, 5.0, 6.5), (.8, 8, 3.2), 150, (1, .72, .46), 2).visible_glossy = False
    st.motes(50, ((-3, 4), (-1, 5), (1, 4)), .005, st.glow("roomdust", (1, .85, .6), 1.6), F, (.05, 0, .03), 5)
    st.camera((-.5, -7.6, 2.9), (.30, 1.9, 2.15), ctx.move, ctx.amount, F, 30, (1.0, 2.6, 1.7), 6)
    st.grade(bloom=.6, threshold=.95, exposure=.16)


def _floes(ctx, m, n=60, seed=1, area=((-14, 16), (6, 44)), drift=.10, keep=None):
    """Broken plates of sea ice rocking on black water."""
    r = random.Random(seed)
    for i in range(n):
        x, y = r.uniform(*area[0]), r.uniform(*area[1])
        if keep and not keep(x, y):
            continue
        q = r.uniform(.5, 2.0)
        k = r.randint(6, 9)
        rim = [(q * r.uniform(.75, 1.1) * math.cos(TAU * j / k), q * r.uniform(.75, 1.1) * math.sin(TAU * j / k)) for j in range(k)]
        v = [(a * 1.03, b * 1.03, -.35) for a, b in rim] + [(a, b, 0) for a, b in rim]
        o = st.mesh_obj("floe", v, [tuple(range(k, 2 * k))] + [(j, (j + 1) % k, k + (j + 1) % k, k + j) for j in range(k)], m, False)
        bv = o.modifiers.new("b", "BEVEL")
        bv.width, bv.segments = .05, 3
        for f in range(0, ctx.frames + 6, 6):
            t = f / ctx.fps
            o.location = (x + drift * t, y + .3 * drift * t, .02 + .05 * math.sin(t * 1.1 + i))
            o.rotation_euler = (.030 * math.sin(t * .9 + i), .030 * math.cos(t * 1.0 + i * 2), i + .01 * t)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)


def ice_crossing(ctx):
    """The frozen sea of Norton Sound. show=run: Togo leads the team through a blizzard at dusk across cracking ice. show=gone: next morning, safe on the shore, they look out where the ice they crossed has broken up and blown away."""
    gone, F, fps, r = ctx.p.get("show", "run") == "gone", ctx.frames, ctx.fps, random.Random(20)
    m, n, b = st.material("seaice")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .55, "Detail": 9, "Roughness": .62}).outputs[0]
    c = n.add("ShaderNodeTexVoronoi", {"Vector": co, "Scale": .30}, feature="DISTANCE_TO_EDGE").outputs["Distance"]
    crack = n.add("ShaderNodeMapRange", {"Value": c, "From Min": .0, "From Max": .022}).outputs[0]
    bare = n.ramp(n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .22, "Detail": 7, "Roughness": .6}).outputs[0], [(.44, (0, 0, 0)), (.56, (1, 1, 1))])
    col = n.add("ShaderNodeMix", {0: bare, 6: (.160, .330, .420, 1), 7: n.ramp(a, [(.3, (.46, .55, .66)), (.7, (.74, .80, .87))])}, data_type="RGBA").outputs[2]
    n.link(n.add("ShaderNodeMix", {0: crack, 6: (.030, .085, .125, 1), 7: col}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {"Value": bare, "To Min": .16, "To Max": .80}).outputs[0], b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", a, n.math("MULTIPLY", crack, .35)), "Strength": .5, "Distance": .12}).outputs[0], b.inputs["Normal"])
    if gone:
        sky._daysky((.050, .130, .330), (.98, .66, .46), .80, .45)
        gs._ocean(ctx, -.42, 3.2, .10, .4, (.006, .028, .042), (.022, .075, .095), 3.6, size=30, res=9)
        shore = ice._snow("shoresnow")
        gz = lambda x, y: (.10 * st.fbm(x, y, 1.6, 5, 9) * (1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.5) / 1.3) ** 2)) + .02) - 1.4 * st.smooth((y - 5.2 - .7 * st.fbm(x, 3, 2.2, 4, 5)) / .8)
        st.terrain("shore", 60, 320, gz, shore, (0, 8))
        for i in range(26):                                # slabs pushed up along the beach
            q = r.uniform(.25, .75)
            x = -8 + i * .68
            o = st.box("slab", (q * 1.6, q * 1.3, .16), (x, 5.2 + r.uniform(-.5, .5), .05 + r.uniform(0, .25)), m, .04, (r.uniform(-.6, .6), r.uniform(-.6, .6), r.uniform(0, 3)))
        _floes(ctx, m, 120, 7, ((-20, 22), (7, 60)), .14)
        ice_blue = st.surface("trackblue", (.26, .36, .50), (.42, .52, .66), (.9, 1))
        for s in (-.28, .28):                              # sled tracks that end at the water
            st.tube("track", [(1.55 + s, 1.0, gz(1.55 + s, 1.0) + .004), (1.45 + s, 3.0, gz(1.45 + s, 3.0) + .004), (1.30 + s, 4.9, gz(1.30 + s, 4.9) + .01)], .035, ice_blue)
        d, H = _dog(ctx, (.55, 1.5, gz(.55, 1.5)), math.pi - .45, 1.16, "togo", 0, "sit", False)
        p = ice._parka(ctx, (1.50, 1.75, gz(1.5, 1.75) - .02), math.pi - .10, 1.12, ((.3, .4), (2.35, .55)), (.115, .078, .042))
        p = p[0] if isinstance(p, tuple) else p
        dr.swing(p, ctx, .04, .9, 0, 2, base=math.pi - .10)
        for i, (x, y, a_) in enumerate(((2.75, 2.3, 2.4), (3.45, 1.9, 2.9), (3.2, 3.1, 2.2), (4.2, 2.8, 2.6))):
            _dog(ctx, (x, y, gz(x, y)), a_, 1.05, ("grey", "red", "balto", "grey")[i], i + 2, "sit" if i % 2 else "stand")
        e = st.empty("restsled", (4.3, 4.0, gz(4.3, 4.0)))
        e.rotation_euler = (0, 0, 1.2)
        _sled(e)
        race._snowfall(ctx, 50, ((-6, 7), (-3, 12), 7), 3, .3, .012)
        st.light("SUN", (-5.6, 5.0, 3.0), (0, 3, 0), 2.2, (1, .74, .52), .03)
        st.light("AREA", (-3.8, -4.8, 4.8), (.8, 1.2, .8), 400, (1, .86, .70), 2.6).visible_glossy = False
        st.light("AREA", (4.8, -3.6, 5.4), (1, 1.5, .6), 330, (.62, .76, 1), 3).visible_glossy = False
        fog = ((.80, .64, .56), 34, 150, .22)
    else:
        sky._daysky((.030, .060, .125), (.215, .290, .390), .60, .95)
        gz = lambda x, y: .05 * st.fbm(x, y, 1.8, 5, 9) + .16 * max(0, st.fbm(x, y, 5, 5, 4)) * (y > 5)
        st.terrain("icefield", 90, 330, gz, m, (0, 30))
        for i in range(70):                                # pressure ridges
            x, y = r.uniform(-16, 18), r.choice((8.6, 13.5, 19, 26, 36)) + r.uniform(-.7, .7)
            if abs(x - 1.4 - (y - 2) * .30) < 1.5 and y < 14:
                continue
            q = r.uniform(.35, 1.0) * (1 + y * .015)
            st.box("ridge", (q * 1.4, q * 1.1, .20), (x, y, q * .28), m, .04, (r.uniform(-.9, .9), r.uniform(-.7, .7), r.uniform(0, 3)))
        # one lead of open water, widening as they pass
        dark = st.surface("blackwater", (.002, .008, .014), (.006, .020, .030), (.04, .10), 2, .2)
        for s, x0 in ((1, -2.6),):
            v = []
            for i in range(41):
                y = -4 + i * .75
                cx = x0 - .10 * y + .35 * st.fbm(3, y, 1.4, 4, 8)
                w = .16 + .05 * abs(st.fbm(5, y, .8, 4, 3)) * 6
                v += [(cx - w, y, .075 + gz(cx, y)), (cx + w, y, .075 + gz(cx, y))]
            o = st.mesh_obj("lead", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(40)], dark, False)
        _team(ctx, (.95, 1.55, .04), -.30 + .62, .30, 3, "togo", 1.12, 1.12, .0, rate=10)
        _blizzard(ctx, 380, 5.0, 4)
        lan = st.light("POINT", (2.8, 5.6, 1.6), (0, 0, 0), 60, (1, .66, .34), .2)
        lan.visible_camera = lan.visible_glossy = False
        st.light("AREA", (-3.8, -4.8, 4.8), (.8, 1.0, .8), 430, (1, .86, .70), 2.6).visible_glossy = False
        st.light("AREA", (4.8, -3.0, 6.0), (1, 2.0, .6), 640, (.55, .74, 1), 3).visible_glossy = False
        st.light("SUN", (-4, 6, 5), (0, 3, 0), .9, (.62, .78, 1), .15)
        fog = ((.30, .38, .48), 12, 60, .75)
    st.camera((-.5, -8.0, 2.1), (.25, 1.7, 2.2), ctx.move, ctx.amount, F, 30, (1.0, 1.8, 1.0), 5)
    st.grade(*fog, bloom=.5, threshold=1.0, exposure=.06)


def balto_statue(ctx):
    """Central Park, New York: the bronze statue of Balto on its rock, with admirers around it, while grey-muzzled Togo sits wearing his gold medal."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1929)
    sky._daysky((.035, .160, .450), (.82, .84, .82), .92, .40)
    grass = st.surface("autumngrass", (.050, .070, .016), (.150, .175, .050), (.85, .97), 1.2, .8, 14)
    gz = lambda x, y: (.06 * st.fbm(x, y, 1.6, 5, 3) if y > 1.5 else -.15) + max(0, y - 9) * .05
    st.terrain("park", 90, 260, gz, grass, (0, 30))
    st.box("path", (30, 6.0, .05), (0, -1.6, .02), dr.blocks("hexpath", (.140, .130, .118), (.300, .285, .260), (.07, .065, .055), (2.2, 2.2, 2.2), 1.0, .5, (.7, .92)), .01)
    # towers beyond the trees
    bark = st.surface("oakbark", (.040, .030, .022), (.130, .100, .074), (.85, .97), 4, .9, 14)
    for i, (x, w, h) in enumerate(((-14, 7, 18), (-8.2, 5.6, 25), (-2.2, 6.6, 20), (3.8, 5.4, 28), (9.6, 7, 21), (15.5, 6, 25))):
        y = 62 + 3 * (i % 2)
        stone = st.surface("towerstone%d" % (i % 3), *(((.20, .17, .14), (.36, .32, .27)), ((.24, .21, .17), (.42, .37, .31)), ((.17, .15, .14), (.31, .28, .26)))[i % 3], (.8, .95), .8, .3, 6)
        for z0, z1, k in ((0, .62, 1), (.62, .84, .74), (.84, 1.0, .46)):
            st.box("tower", (w * k, w * k, h * (z1 - z0)), (x, y, h * (z0 + z1) / 2), stone, .05)
        st.box("parapet", (w * .52, w * .52, .5), (x, y, h + .1), stone, .05)
        for q in (-.13, .13):
            st.lathe("watertank", [(0, 1.5), (.62, 1.05), (.55, 1.0), (.55, 0), (0, 0)], bark, 18).location = (x + q * w, y, h + .5)
        dk = _get("towerwin", (.030, .036, .045), (.075, .088, .105), (.2, .4))
        for a in range(int(w * 1.1)):
            st.box("winstrip", (.32, .1, h * .56), (x - w / 2 + .5 + a * .92, y - w / 2 - .02, h * .32), dk, 0)
    kinds = []
    for q, cs_ in enumerate((((.300, .110, .012), (.560, .270, .040)), ((.260, .040, .012), (.500, .120, .030)), ((.100, .120, .020), (.280, .270, .060)))):
        leaf = st.surface("autumnleaf%d" % q, *cs_, (.6, .85), 3, .3)
        v, f, rr = [], [], random.Random(q)
        cs = [Vector((rr.gauss(0, .95), rr.gauss(0, .95), 3.7 + rr.uniform(-.8, 1.7))) for _ in range(14)]
        for i in range(6500):
            c = cs[i % 14] + Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1))).normalized() * rr.uniform(.45, .85)
            a_ = rr.uniform(0, TAU)
            d, u = Vector((math.cos(a_), math.sin(a_), rr.uniform(-.7, .3))) * .085, Vector((-math.sin(a_), math.cos(a_), rr.uniform(-.5, .5))) * .055
            k = len(v)
            v += [tuple(c - d), tuple(c + u), tuple(c + d), tuple(c - u)]
            f.append((k, k + 1, k + 2, k + 3))
        kinds.append((dr.hide(st.mesh_obj("leaves", v, f, leaf, False)), dr.hide(st.tube("trunk", [(0, 0, -.2), (.06, .03, 1.7), (.0, .05, 3.9)], .19, bark, None, lambda u: 1.3 - .6 * u)), dr.hide(st.tube("bough", [(.03, .02, 2.0), (.6, .1, 2.9), (1.0, .2, 3.8)], .09, bark, None, lambda u: 1.2 - .7 * u))))
    for i, (x, y, k) in enumerate(((-5.4, 8.5, 1.15), (6.6, 9.0, 1.25), (-8.5, 14, 1.4), (4.2, 14.5, 1.3), (9.8, 15, 1.4), (-3.6, 16, 1.3), (.6, 20, 1.3), (-11, 21, 1.5), (7.0, 22, 1.5), (-6, 25, 1.5), (3, 28, 1.6))):
        for o in kinds[i % 3]:
            dr.copy(o, (x, y, gz(x, y) - .05), (0, 0, i * 2.1), k)
    lf = dr.hide(st.mesh_obj("fallen", [(-.05, 0, 0), (0, .03, .008), (.05, 0, 0), (0, -.03, .008)], [(0, 1, 2, 3)], bpy.data.materials["autumnleaf0"], False))
    lf2 = dr.hide(st.mesh_obj("fallen", [(-.05, 0, 0), (0, .03, .008), (.05, 0, 0), (0, -.03, .008)], [(0, 1, 2, 3)], bpy.data.materials["autumnleaf1"], False))
    for i in range(420):
        x, y = r.uniform(-6, 7), r.uniform(-4.4, 12)
        dr.copy(lf if i % 2 else lf2, (x, y, (.052 if y < 1.4 else gz(x, y) + .02)), (r.uniform(-.2, .2), r.uniform(-.2, .2), r.uniform(0, 6)), r.uniform(.8, 1.5))
    for i in range(26):
        x, y, z = r.uniform(-4, 5), r.uniform(-1, 9), r.uniform(1.5, 6)
        o = dr.copy(lf if i % 2 else lf2, (x, y, z), (0, 0, 0), 1.4)
        for f in range(0, F + 6, 6):
            t = f / fps
            o.location, o.rotation_euler = (x + .4 * math.sin(t * 1.3 + i), y, max(.08, z - .45 * t)), (t * 1.5 + i, t * 1.1, i)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    # the rock outcrop with the bronze dog on it
    schist = st.surface("schist", (.075, .070, .066), (.215, .205, .190), (.8, .95), 1.6, .9, 8)
    for i, (x, y, z, a, b_, c) in enumerate(((1.75, 4.2, .1, 1.9, 1.35, 1.30), (3.4, 4.9, .0, 1.5, 1.1, .85), (.35, 4.9, .0, 1.1, .9, .75), (2.1, 5.4, .2, 1.6, 1.0, 1.2))):
        o = st.rock("outcrop", (a, b_, c), schist, i + 3, 5, .22)
        o.location = (x, y, z)
        for v in o.data.vertices:
            v.co.z = min(v.co.z, 1.18 - z if i in (0, 3) else 1.0)
    bronze = _get("statuebronze", (.075, .038, .016), (.230, .125, .052), (.22, .42), 3, .3, metallic=.85)
    d, H = _dog(ctx, (1.78, 4.1, 1.17), .55, 2.45, "bronze", 0, "stand", True, False, bronze, True)
    for o in d.children_recursive:
        if o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(bronze)
    pl = _get("plaquebronze", (.16, .095, .035), (.36, .24, .10), (.3, .5), 5, .3, metallic=.8)
    st.box("plaque", (1.05, .07, .42), (1.70, 2.86, .62), pl, .02, (-.20, 0, 0))
    wow._text("BALTO", .21, _get("plaqueletters", (.42, .31, .15), (.66, .52, .28), (.25, .4), 4, .1, metallic=.8), (1.70, 2.80, .63), (math.pi / 2 - .20, 0, 0), extrude=.004)
    # Togo, grey round the muzzle, with his gold medal
    t, H = _dog(ctx, (.42, 1.10, .05), .35, 1.30, "togo", 1, "sit", False)
    blue = race._mat("flblue")
    q = st.lathe("medalribbon", [(.118, -.016), (.128, -.016), (.128, .016), (.118, .016)], blue, 28, t)
    q.location, q.rotation_euler = (0, -.155, .735), (.35, 0, 0)
    gold = _get("medalgold", (.62, .36, .06), (.86, .58, .14), (.12, .22), 4, .1, metallic=1)
    q = st.lathe("medal", [(0, 0), (.055, 0), (.062, .008), (.055, .018), (0, .014)], gold, 32, t)
    q.location, q.rotation_euler = (0, -.292, .625), (math.pi / 2 - .1, 0, 0)
    M = sun._folk()
    man, hh = sun._man((-.55, 2.6, .0), math.pi - .75, _get("civcoat0", (.060, .055, .048), (.170, .155, .135), (.85, .97), 4, .6, 26), M["pants"], M["skin"], _get("trilby0", (.045, .038, .032), (.130, .110, .092), (.8, .95)), 1.12, ((1.9, .3), (.3, .4)))
    dr.swing(man, ctx, .05, .9, 0, 2, base=math.pi - .75)
    lady = gs._lady((3.55, 2.35, .0), math.pi + .7, .64, (.10, .16, .22), True)
    dr.swing(lady, ctx, .08, 1.0, 0, 2, base=math.pi + .7)
    kid, kh = sun._man((2.95, 2.0, .0), math.pi + .45, _get("kidcoat", (.24, .040, .030), (.44, .090, .070), (.85, .97), 4, .5, 26), M["pants"], M["skin"], _get("feltcap", (.10, .062, .035), (.24, .16, .095), (.8, .95)), .74, ((2.2, .3), (.3, .4)))
    dr.swing(kid, ctx, .10, 1.8, 0, 2, base=math.pi + .45)
    iron = _get("zooiron", (.018, .030, .024), (.055, .080, .066), (.4, .6), 3, .2)
    st.lathe("parklamp", [(.16, 0), (.12, .3), (.05, .5), (.045, 3.2), (.10, 3.3), (0, 3.3)], iron, 24).location = (-2.55, 2.6, 0)
    dr.ball("lampglobe", .20, _get("lampmilk", (.62, .60, .54), (.84, .82, .76), (.15, .25), 3, 0), (-2.55, 2.6, 3.5), None, 1.2, 22)
    st.light("SUN", (-5.0, -4.2, 4.8), (0, 3, 0), 3.2, (1, .84, .62), .02)
    st.light("AREA", (4.4, -4.8, 4.8), (1, .8, 1), 290, (.68, .82, 1), 3).visible_glossy = False
    st.camera((-.5, -7.9, 2.2), (.25, 1.8, 2.45), ctx.move, ctx.amount, F, 30, (1.0, 2.0, 1.6), 6)
    st.grade((.86, .84, .80), 34, 150, .14, .45, 1.0, -.02)


ALL = (nome_street, pup_window, serum_map, ice_crossing, balto_statue)
DAY = ((1, .88, .68), (.68, .82, 1), .95)
NIGHT = ((1, .82, .60), (.50, .70, 1), 1.0)
SETS = {
    "nome_street": dict(hero=(1.2, 2.2, 1.5), at=(-1.15, -2.4, None), scale=.80, yaw=28, look=(1.2, 2, 1.8), outfit="none", act="brace", cam=((-.5, -8.0, 2.2), (.25, 1.7, 2.45), 29), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=NIGHT),
    "pup_window": dict(hero=(1.2, 2.6, 1.7), at=(-1.10, -2.4, None), scale=.80, yaw=30, look=(1.2, 2.6, 2.0), outfit="none", act="amazed", cam=((-.5, -7.8, 2.1), (.25, 1.5, 2.15), 30), calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DAY),
    "serum_map": dict(hero=(1.0, 2.6, 1.7), at=(-1.25, -1.9, 0), scale=.80, yaw=30, look=(1.0, 2.6, 1.8), outfit="none", act="point", cam=((-.5, -7.6, 2.9), (.30, 1.9, 2.15), 30), calm=.35, front=dict(at=(-.85, -2.6, 0), yaw=0), light=NIGHT),
    "ice_crossing": dict(hero=(1.0, 1.8, 1.2), at=(-1.25, -2.4, None), scale=.80, yaw=28, look=(1.0, 1.8, 1.5), outfit="none", act="brace", cam=((-.5, -8.0, 2.1), (.25, 1.7, 2.2), 30), calm=.35, front=dict(at=(-.95, -3.0, None), yaw=0), light=NIGHT),
    "balto_statue": dict(hero=(1.3, 3.0, 2.0), at=(-1.25, -2.3, None), scale=.80, yaw=28, look=(1.3, 3, 2.5), outfit="none", act="amazed", cam=((-.5, -7.9, 2.2), (.25, 1.8, 2.45), 30), calm=.35, front=dict(at=(-.95, -3.0, None), yaw=0), light=DAY),
}
