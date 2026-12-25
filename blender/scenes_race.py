"""The 1908 race from New York to Paris: the start in the snow, stuck in drifts and mud, Alaska, a ride on a train, and Paris by night."""
import math
import random

import bpy
from mathutils import Vector

import dressing as dr
import scenes_astrocat as ac
import scenes_boston as boston
import scenes_ghost as gs
import scenes_hoax as hoax
import scenes_ice as ice
import scenes_sky as sky
import scenes_sun as sun
import scenes_wow as wow
import studio as st

TAU = math.tau
PAINTS = {                                                 # shared materials: dark, light, roughness, then st.surface's own options
    "beady": ((.004, .003, .003), (.010, .008, .007), (.03, .06), 3, 0),
    "flred": ((.34, .010, .014), (.56, .028, .034), (.7, .9), 4, .2), "flwhite": ((.62, .62, .60), (.82, .82, .80), (.7, .9), 4, .2),
    "flblue": ((.012, .024, .110), (.030, .055, .210), (.7, .9), 4, .2), "flblack": ((.006, .006, .007), (.018, .018, .020), (.7, .9), 4, .2),
    "oldtyre": ((.21, .195, .17), (.42, .39, .345), (.8, .95), 5, .4), "spokewood": ((.170, .100, .040), (.400, .260, .120), (.4, .6), 5, .3),
    "balcony": ((.006, .006, .007), (.022, .022, .024), (.4, .6)), "carleather": ((.030, .014, .010), (.105, .050, .034), (.35, .55), 6, .5, 16),
    "signgold": ((.46, .30, .06), (.78, .57, .16), (.3, .45), 4, .1, None, .6), "bikeblack": ((.008, .008, .009), (.028, .028, .030), (.2, .35), 3, .1)}


def _mat(name):
    return bpy.data.materials.get(name) or st.surface(name, *PAINTS[name])


def _paint(i):
    a, b = (((.38, .37, .34), (.62, .61, .57)), ((.055, .062, .075), (.125, .140, .165)), ((.180, .018, .014), (.380, .050, .036)), ((.020, .070, .045), (.050, .160, .100)), ((.022, .045, .120), (.060, .110, .260)), ((.230, .140, .030), (.460, .300, .080)))[i % 6]
    return st.surface("racepaint%d" % i, a, b, (.30, .50), 3, .15)


def _flag(ctx, parent, loc, kind, W=.62, H=.40, seed=0):
    """A little flag streaming back from its pole: usa, germany (of 1908) or france."""
    e = st.empty("flag", loc, parent)
    red, white, blue, black = (_mat("fl" + n) for n in ("red", "white", "blue", "black"))
    n, wave = 16, lambda x, t: .07 * (x / W) * math.sin(x * 9 - t + seed)

    def strip(mat, x0, x1, z0, z1, off=0.0):
        v = []
        for z in (z0, z1):
            v += [(off, x0 + (x1 - x0) * i / n, z) for i in range(n + 1)]
        o = st.mesh_obj("strip", v, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], mat, True, e)
        base = [q.co.copy() for q in o.data.vertices]
        o.shape_key_add(name="flat")
        for q in range(6):
            s = o.shape_key_add(name="w%d" % q)
            for i, c in enumerate(base):
                s.data[i].co = (c.x + wave(c.y, q / 6 * TAU), c.y, c.z)
            for f in range(0, ctx.frames + 3, 3):
                u = (f / ctx.fps * 6.5 + seed) % 6
                d = min(abs(u - q), 6 - abs(u - q))
                s.value = max(0, 1 - d)
                s.keyframe_insert("value", frame=f)
    if kind == "usa":
        for i in range(13):
            strip(white if i % 2 else red, 0, W, H * (12 - i) / 13, H * (13 - i) / 13)
        strip(blue, 0, W * .42, H * 6 / 13, H, .006)
        strip(blue, 0, W * .42, H * 6 / 13, H, -.006)
    elif kind == "france":
        for i, m in enumerate((blue, white, red)):
            strip(m, W * i / 3, W * (i + 1) / 3, 0, H)
    else:
        for i, m in enumerate((black, white, red)):
            strip(m, 0, W, H * (2 - i) / 3, H * (3 - i) / 3)
    return e


def _driver(parent, loc, i, arms, k=.98, beard=False):
    """A seated figure in a heavy coat, cap and goggles; the legs are hidden inside the car."""
    M = sun._folk()
    coat = st.surface("raccoat%d" % (i % 3), *(((.085, .055, .032), (.245, .165, .100)), ((.050, .050, .048), (.150, .148, .140)), ((.110, .085, .050), (.280, .225, .145)))[i % 3], (.85, .97), 9, .9, 26)
    capm = st.surface("racecap", (.035, .026, .018), (.105, .080, .055), (.7, .9), 5, .4)
    g, h = sun._man(loc, 0, coat, M["pants"], M["skin"], capm, k, arms, M["beard"] if beard else None)
    g.parent = parent
    for o in list(g.children):
        if o.name.startswith(("leg", "boot")):
            dr.hide(o)
        if o.name.startswith("hat"):
            bpy.data.objects.remove(o, do_unlink=True)
    dr.ball("cap", .137, capm, (0, -.005, 1.765), g, .72, 22)
    st.lathe("peak", [(0, 0), (.13, -.012), (.135, -.02), (0, -.014)], capm, 24, g).location = (0, -.075, 1.765)
    for s in (-1, 1):
        dr.ball("earflap", .062, capm, (s * .118, .0, 1.69), g, 1.2, 14)
        q = dr.ball("goggle", .036, st.surface("goggles", (.02, .03, .035), (.05, .07, .08), (.04, .1)), (s * .046, -.118, 1.728), g, .9, 14)
        q.scale = (1, .5, .9)
    return g, h


def _flyer(ctx, loc, yaw=0.0, k=1.0, paint=0, flag="usa", crew=2, spin=0.0, lamps=True, load=True):
    """An open touring car of 1907, nose toward -Y: wooden wheels, brass radiator, canvas rolls and spare tyres strapped on behind."""
    e = st.empty("flyer", loc)
    e.rotation_euler, e.scale = (0, 0, yaw), (k, k, k)
    P = _paint(paint)
    brass, dark = st.bronze("carbrass", .03, 5), st.surface("carframe", (.012, .012, .013), (.040, .040, .042), (.45, .65), 4, .2, metallic=.4)
    tyre, spoke = _mat("oldtyre"), _mat("spokewood")
    leather, canvas, strap = _mat("carleather"), st.surface("carcanvas", (.150, .130, .085), (.330, .290, .205), (.85, .97), 6, .7, 24), st.surface("strapleather", (.05, .025, .013), (.13, .07, .04), (.5, .7))
    for s in (-1, 1):                                      # frame, springs, running boards, mudguards
        st.box("rail", (.09, 3.7, .13), (s * .40, .05, .62), dark, .02, parent=e)
        st.box("board", (.34, 1.35, .05), (s * .78, .15, .47), dark, .015, parent=e)
        for y0 in (-1.45, 1.45):
            pts = [(s * .80, y0 + .60 * math.sin(a), .50 + .62 * math.cos(a)) for a in [-1.25 + i * 2.5 / 16 for i in range(17)]]
            v = [(x + dx, y, z) for x, y, z in pts for dx in (-.16, .16)]
            q = st.mesh_obj("guard", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(16)], P, True, e)
            q.modifiers.new("t", "SOLIDIFY").thickness = .025
            st.tube("spring", [(s * .42, y0 - .5, .52), (s * .42, y0, .40), (s * .42, y0 + .5, .52)], .030, dark, e)
    R = .47
    for s in (-1, 1):
        for yy in (-1.45, 1.45):
            w = st.empty("wheel", (s * .80, yy, R), e)
            st.lathe("tyre", [(R - .10, -.03), (R - .06, -.055), (R - .015, -.045), (R, 0), (R - .015, .045), (R - .06, .055), (R - .10, .03), (R - .10, -.03)], tyre, 44, w).rotation_euler = (0, math.pi / 2, 0)
            st.lathe("felloe", [(R - .15, -.032), (R - .095, -.036), (R - .095, .036), (R - .15, .032), (R - .15, -.032)], spoke, 44, w).rotation_euler = (0, math.pi / 2, 0)
            st.lathe("hub", [(0, -.10), (.045, -.10), (.085, -.05), (.085, .05), (.045, .10), (0, .10)], brass, 24, w).rotation_euler = (0, math.pi / 2, 0)
            for i in range(12):
                a = TAU * i / 12
                st.tube("spoke", [(0, .06 * math.cos(a), .06 * math.sin(a)), (0, .2 * math.cos(a), .2 * math.sin(a)), (0, (R - .13) * math.cos(a), (R - .13) * math.sin(a))], .021, spoke, w)
            if spin:
                for f in (0, ctx.frames):
                    w.rotation_euler = (spin / (R * k) * f / ctx.fps, 0, 0)
                    w.keyframe_insert("rotation_euler", frame=f)
    for y in (-1.45, 1.45):
        st.tube("axle", [(-.8, y, R), (0, y, R - .04), (.8, y, R)], .035, dark, e)
    # bonnet, radiator
    pr = [(-.36, .66), (-.36, 1.02), (-.26, 1.16), (.26, 1.16), (.36, 1.02), (.36, .66)]
    v = [(x, y, z) for y, g in ((-1.62, .96), (-.62, 1.05)) for x, z in [(a * g, .66 + (b - .66) * g) for a, b in pr]]
    q = st.mesh_obj("bonnet", v, [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [(5, 4, 3, 2, 1, 0), (6, 7, 8, 9, 10, 11)], P, False, e)
    m = q.modifiers.new("b", "BEVEL")
    m.width, m.segments = .03, 3
    for s in (-1, 1):
        for i in range(7):
            st.box("louvre", (.02, .035, .24), (s * .366, -1.42 + i * .11, .84), dark, .004, parent=e)
        st.tube("strap", [(s * .02, -1.18, 1.175), (s * .29, -1.18, 1.16), (s * .375, -1.18, 1.0), (s * .375, -1.18, .68)], .014, strap, e)
    st.box("radshell", (.78, .13, .60), (0, -1.68, .90), brass, .05, parent=e)
    st.box("radcore", (.62, .05, .44), (0, -1.735, .88), dark, .02, parent=e)
    for i in range(9):
        st.box("fin", (.60, .012, .010), (0, -1.765, .69 + i * .047), brass, 0, parent=e)
    st.lathe("cap", [(0, .09), (.04, .08), (.05, .0), (0, 0)], brass, 20, e).location = (0, -1.68, 1.20)
    st.tube("crank", [(0, -1.78, .56), (0, -1.90, .56), (.14, -1.90, .56), (.14, -2.0, .56)], .016, dark, e)
    # scuttle, seats, wheel, levers
    st.box("scuttle", (.98, .10, .62), (0, -.58, .97), P, .03, parent=e)
    st.box("floor", (1.0, 2.5, .08), (0, .65, .70), P, .02, parent=e)
    for y, z in ((.18, .92), (1.02, .98)):
        st.box("seat", (1.04, .52, .24), (0, y, z), leather, .06, parent=e)
        st.box("back", (1.08, .15, .54), (0, y + .30, z + .28), leather, .06, (-.18, 0, 0), e)
        for s in (-1, 1):
            st.box("arm", (.08, .55, .34), (s * .54, y + .04, z + .10), P, .03, parent=e)
    st.tube("column", [(.24, -.50, 1.0), (.24, -.36, 1.17), (.24, -.22, 1.32)], .020, brass, e)
    q = st.lathe("steer", [(.165, -.012), (.190, -.012), (.190, .012), (.165, .012), (.165, -.012)], spoke, 30, e)
    q.location, q.rotation_euler = (.24, -.21, 1.33), (.72, 0, 0)
    for i in range(3):
        a = TAU * i / 3
        st.tube("arm3", [(.24, -.21, 1.33), (.24 + .08 * math.cos(a), -.21 + .06 * math.sin(a), 1.33 + .053 * math.sin(a)), (.24 + .17 * math.cos(a), -.21 + .128 * math.sin(a), 1.33 + .112 * math.sin(a))], .009, brass, e)
    st.tube("lever", [(.62, -.12, .75), (.64, -.18, 1.0), (.65, -.22, 1.2)], .014, brass, e)
    for s in (-1, 1):                                      # lamps
        L = st.empty("lampset", (s * .47, -1.66, .98), e)
        L.rotation_euler = (math.pi / 2, 0, 0)
        st.lathe("lampshell", [(0, -.17), (.07, -.15), (.125, -.03), (.135, .02), (.120, .02), (.105, -.03), (0, -.10)], brass, 30, L)
        dr.ball("glass", .112, st.glow("oldlamp", (1, .72, .36), 7) if lamps else st.surface("oldlampoff", (.10, .10, .095), (.20, .20, .19), (.05, .12)), (0, 0, .005), L, 1, 22).scale = (1, 1, .28)
        st.tube("bracket", [(s * .47, -1.62, .86), (s * .43, -1.60, .74), (s * .40, -1.58, .66)], .022, dark, e)
    if load:                                               # everything they had to carry
        for i in range(2):
            q = st.lathe("spare", [(.32, -.06), (.40, -.06), (.44, 0), (.40, .06), (.32, .06), (.32, -.06)], tyre, 40, e)
            q.location, q.rotation_euler = (0, 1.55 + i * .13, 1.02), (math.pi / 2 - .12, 0, 0)
        for i, (y, z, r_) in enumerate(((1.42, 1.52, .15), (1.62, 1.38, .13))):
            q = st.lathe("roll", [(0, -.48), (r_ * .9, -.48), (r_, -.44), (r_, .44), (r_ * .9, .48), (0, .48)], canvas, 26, e)
            q.location, q.rotation_euler = (0, y, z), (0, math.pi / 2, 0)
            for x in (-.25, .25):
                st.lathe("rollstrap", [(r_ + .006, -.02), (r_ + .012, -.02), (r_ + .012, .02), (r_ + .006, .02)], strap, 26, e).location = (x, y, z)
                bpy.context.scene.collection.objects[-1].rotation_euler = (0, math.pi / 2, 0)
        for s, z in ((-1, .62), (1, .60)):
            st.box("toolbox", (.28, .62, .24), (s * .78, .22, z), spoke, .02, parent=e)
        st.tube("shovel", [(-.60, -.35, .98), (-.62, .4, 1.06), (-.64, 1.2, 1.14)], .018, spoke, e)
        st.box("blade", (.02, .26, .20), (-.645, 1.32, 1.155), dark, .01, parent=e)
    if flag:
        st.tube("pole", [(-.50, 1.30, 1.0), (-.50, 1.34, 1.6), (-.50, 1.38, 2.35)], .014, spoke, e)
        _flag(ctx, e, (-.50, 1.37, 1.90), flag, .74, .44, paint)
    who = []
    for i in range(crew):
        x, y, z = ((.24, .16, .20), (-.26, .16, .20), (.0, 1.0, .28))[i]
        who.append(_driver(e, (x, y, z), i + paint, ((1.05, .55), (1.05, .55)) if i == 0 else ((.5, .8), (.4, .9)), .95, i == 1))
    return e, who


def _horse(ctx, loc, yaw, k=1.0, seed=0, coat=0, pull=True):
    """A heavy farm horse leaning into its collar."""
    B, L = ac._blob, ac._limb
    g = st.empty("horse", loc)
    g.scale, g.rotation_euler = (k, k, k), (0, 0, yaw)
    a, b = (((.050, .024, .012), (.165, .085, .042)), ((.030, .026, .024), (.095, .082, .074)), ((.190, .180, .168), (.420, .405, .380)))[coat % 3]
    fur, mane, hoof, strap = hoax._fur("horse%d" % (coat % 3), a, b, .8), hoax._fur("mane%d" % (coat % 3), tuple(c * .3 for c in a), tuple(c * .35 for c in b), 1.2), st.surface("hoof", (.018, .015, .014), (.05, .042, .038), (.4, .6)), st.surface("harness", (.018, .010, .007), (.060, .035, .022), (.35, .55))
    v, f = [], []
    B(v, f, (0, .50, 1.18), (.30, .42, .32))
    B(v, f, (0, .05, 1.14), (.29, .50, .31))
    B(v, f, (0, -.42, 1.18), (.27, .36, .34))
    r = random.Random(seed)
    for s in (-1, 1):
        d = r.uniform(-.16, .16)
        L(v, f, [(s * .16, -.52, 1.02), (s * .17, -.54 + d, .62), (s * .17, -.50 + d * .6, .34), (s * .17, -.54 + d * .8, .08)], [.125, .075, .050, .062])
        d = r.uniform(-.14, .14)
        L(v, f, [(s * .17, .62, 1.06), (s * .175, .58 + d, .72), (s * .175, .74 + d, .44), (s * .175, .70 + d, .08)], [.165, .095, .052, .062])
    hoax._skin("body", v, f, fur, g, .026, 6)
    for s in (-1, 1):
        for y in (-.55, .70):
            st.lathe("hoof", [(0, 0), (.080, 0), (.062, .10), (0, .10)], hoof, 16, g).location = (s * .172, y, 0)
    h = st.empty("neck", (0, -.62, 1.34), g)
    v, f = [], []
    L(v, f, [(0, .10, -.12), (0, -.14, .18), (0, -.32, .46)], [.215, .150, .115])
    B(v, f, (0, -.40, .52), (.105, .165, .125), .55)
    L(v, f, [(0, -.46, .47), (0, -.58, .30), (0, -.66, .20)], [.098, .074, .070])
    for s in (-1, 1):
        L(v, f, [(s * .06, -.30, .62), (s * .07, -.30, .72), (s * .068, -.32, .79)], [.030, .024, .008])
    hoax._skin("head", v, f, fur, h, .016, 6)
    v, f = [], []
    for i in range(15):
        u = i / 14
        B(v, f, (.03 * math.sin(i * 2.1), .20 - .46 * u, .14 + .52 * u), (.040, .080, .085))
    hoax._skin("mane", v, f, mane, h, .018, 3)
    v, f = [], []
    L(v, f, [(0, .92, 1.30), (0, 1.06, 1.12), (.03, 1.08, .74), (0, 1.04, .46)], [.05, .075, .075, .02])
    hoax._skin("tail", v, f, mane, g, .020, 4)
    hoax._eyes(h, -.455, .54, .088, .021)
    # collar, reins, traces
    q = st.lathe("collar", [(.24, -.05), (.32, -.06), (.36, 0), (.32, .06), (.24, .05), (.24, -.05)], strap, 34, g)
    q.location, q.rotation_euler, q.scale = (0, -.62, 1.22), (math.pi / 2 - .35, 0, 0), (.92, 1.18, 1)
    for s in (-1, 1):
        st.tube("trace", [(s * .32, -.60, 1.10), (s * .34, .2, 1.0), (s * .34, 1.05, .86)], .018, strap, g)
    q = st.lathe("girth", [(.315, -.03), (.325, -.03), (.325, .03), (.315, .03)], strap, 34, g)
    q.location, q.rotation_euler, q.scale = (0, .02, 1.14), (math.pi / 2, 0, 0), (.95, 1.03, 1)
    for f_ in range(0, ctx.frames + 3, 3):
        t = f_ / ctx.fps
        h.rotation_euler = ((.20 if pull else 0) + .10 * math.sin(t * 2.1 + seed), 0, .07 * math.sin(t * .8 + seed))
        h.keyframe_insert("rotation_euler", frame=f_)
        g.location = (loc[0], loc[1], loc[2] + .018 * abs(math.sin(t * 2.1 + seed)))
        g.keyframe_insert("location", frame=f_)
    return g


def _husky(ctx, loc, yaw, k=1.0, seed=0):
    B, L = ac._blob, ac._limb
    g = st.empty("husky", loc)
    g.scale, g.rotation_euler = (k, k, k), (0, 0, yaw)
    fur, pale = hoax._fur("huskyback%d" % (seed % 2), *(((.045, .048, .055), (.150, .158, .175)), ((.100, .065, .040), (.270, .190, .125)))[seed % 2]), hoax._fur("huskypale", (.42, .42, .42), (.76, .76, .75))
    v, f = [], []
    B(v, f, (0, .02, .50), (.135, .32, .145))
    B(v, f, (0, -.22, .52), (.140, .16, .165))
    L(v, f, [(0, -.28, .56), (0, -.38, .70), (0, -.42, .78)], [.12, .098, .085])
    L(v, f, [(0, .30, .58), (0, .42, .72), (0, .34, .84), (0, .22, .82)], [.045, .062, .062, .030])
    B(v, f, (0, -.45, .82), (.098, .105, .090))
    for s in (-1, 1):
        L(v, f, [(s * .062, -.42, .89), (s * .070, -.42, .96), (s * .072, -.425, 1.0)], [.034, .024, .008])
    hoax._skin("fur", v, f, fur, g, .015, 5)
    v, f = [], []
    B(v, f, (0, -.33, .50), (.090, .10, .150))
    L(v, f, [(0, -.52, .80), (0, -.60, .785), (0, -.635, .78)], [.058, .042, .034])
    for s in (-1, 1):
        B(v, f, (s * .050, -.525, .845), (.034, .026, .030))
        d = .07 * (1 if (seed + (s > 0)) % 2 else -1)
        L(v, f, [(s * .085, -.24, .44), (s * .085, -.25 + d, .24), (s * .085, -.25 + d * .6, .035)], [.058, .038, .036])
        L(v, f, [(s * .090, .24, .46), (s * .090, .27 - d, .26), (s * .090, .25 - d * .6, .035)], [.070, .038, .036])
    hoax._skin("belly", v, f, pale, g, .014, 5)
    dr.ball("nose", .017, _mat("beady"), (0, -.668, .792), g, .9, 12)
    hoax._eyes(g, -.545, .850, .042, .013)
    strap = st.surface("sledharness", (.24, .020, .016), (.44, .050, .040), (.6, .8))
    q = st.lathe("harness", [(.150, -.02), (.162, -.02), (.162, .02), (.150, .02)], strap, 28, g)
    q.location, q.rotation_euler = (0, -.16, .53), (math.pi / 2, 0, 0)
    for fr in range(0, ctx.frames + 3, 3):
        t = fr / ctx.fps
        g.location = (loc[0], loc[1], loc[2] + .02 * abs(math.sin(t * 3 + seed)))
        g.rotation_euler = (.03 * math.sin(t * 3 + seed), 0, yaw + .08 * math.sin(t * 1.1 + seed))
        g.keyframe_insert("location", frame=fr)
        g.keyframe_insert("rotation_euler", frame=fr)
    return g


def _snowfall(ctx, n=200, area=((-6, 7), (-4, 16), 7.5), seed=2, wind=.35, size=.016):
    m = st.surface("flake", (.75, .78, .82), (.90, .92, .95), (.8, .9))
    a = dr.hide(dr.ball("flake", 1, m, (0, 0, 0), None, .8, 8))
    r = random.Random(seed)
    H = area[2]
    for i in range(n):
        x, y, z0, v, s = r.uniform(*area[0]), r.uniform(*area[1]), r.uniform(0, H), r.uniform(.6, 1.1), r.uniform(.6, 1.4) * size
        o = dr.copy(a, (x, y, z0), (0, 0, 0), s)
        t1 = ctx.frames / ctx.fps
        # one straight fall; anything that would reach the ground starts higher up instead
        z0 = z0 + (v * t1 - z0 if z0 < v * t1 else 0) + .02
        for f, u in ((0, 0), (ctx.frames, t1)):
            o.location = (x + wind * u, y, z0 - v * u)
            o.keyframe_insert("location", frame=f)


def _bunting(p, q, n=11, sag=.6):
    cols = [_mat("fl" + c) for c in ("red", "white", "blue")]
    p, q = Vector(p), Vector(q)
    P = [p.lerp(q, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
    st.tube("string", [tuple(c) for c in P], .010, cols[1])
    for i, (a, b) in enumerate(zip(P, P[1:])):
        d = b - a
        st.mesh_obj("pennant", [tuple(a + d * .08), tuple(a + d * .92), tuple(a + d * .5 - Vector((0, 0, .42)))], [(0, 1, 2)], cols[i % 3], False)


def race_start(ctx):
    """Times Square on a snowy morning, 12 February 1908: the cars set off between two walls of people."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1908)
    sky._daysky((.080, .190, .420), (.76, .80, .86), .74, .62)
    snow = ice._snow("citysnow", .06)
    st.terrain("street", 46, 260, lambda x, y: .035 * st.fbm(x, y, 1.2, 5, 2) - .05 * sum(math.exp(-((x - c) / .11) ** 2) for c in (.75, 2.55, 1.0, 2.8)) + .10 * st.smooth((abs(x - 1.4) - 2.6) / .8), snow, (0, 18))
    car, who = _flyer(ctx, (1.75, 1.6, .0), .16, 1.06, 0, "usa", 2, 0)
    b, who2 = _flyer(ctx, (1.05, 7.0, .0), .06, 1.04, 1, "germany", 2, 0)
    _flyer(ctx, (2.2, 12.2, .0), .04, 1.02, 2, "france", 2, 0)
    for e, v, x, y in ((car, .20, 1.75, 1.9), (b, .20, 1.05, 7.2)):
        for f in range(0, F + 2, 2):
            t = f / fps
            e.location = (x, y - v * t, .012 * math.sin(t * 19 + x))
            e.keyframe_insert("location", frame=f)
        for w in e.children:
            if w.name.startswith("wheel"):
                for f in (0, F):
                    w.rotation_euler = (v / .49 * f / fps, 0, 0)
                    w.keyframe_insert("rotation_euler", frame=f)
    for g, h in (who[1], who2[1]):                         # the passengers wave
        for f in range(0, F + 3, 3):
            h[0].parent.rotation_euler = (-2.6, .15 + .22 * math.sin(f / fps * 5), 0)
            h[0].parent.keyframe_insert("rotation_euler", frame=f)
    # the crowd, waving
    M = sun._folk()
    for i in range(46):
        s = -1 if i % 2 else 1
        y = 1.8 + (i // 2) * .62 + r.uniform(-.2, .2)
        x = (1.4 + s * (2.55 + .55 * (i % 4 > 1) + r.uniform(-.1, .2))) if y > 3.2 or s > 0 else -2.4 - .3 * r.random()
        up = r.random() < .45
        g, h = boston._crowdfolk(M, (x, y, .05), s * -1.2 + r.uniform(-.3, .3), i, ((2.7, .2), (.3, .4)) if up else ((.4, .7), (.4, .7)), r.uniform(1.0, 1.12), i % 9 == 4)
        dr.swing(g, ctx, .07, 1.6 + r.random(), i, 2, base=g.rotation_euler.z)
        if up and i % 3 == 0:
            st.tube("stick", [(0, 0, -.28), (0, -.02, -.46), (0, -.04, -.66)], .008, M["hat"], h[0])
            _flag(ctx, h[0], (0, -.02, -.66), "usa", .26, .17, i)
    # Times Square: the newspaper's wedge-shaped tower in the middle, buildings down both sides
    stone, glassm = st.surface("towerstone", (.26, .22, .19), (.50, .44, .38), (.75, .92), 1.4, .4, 12), st.surface("towerglass", (.020, .026, .034), (.050, .062, .078), (.05, .12))
    TX, TY, TW, TH = 1.35, 27, 3.7, 11.5
    st.box("tower", (TW, 9, TH), (TX, TY + 4.5, TH / 2), stone, .05)
    st.box("turret", (2.0, 4, 4.0), (TX, TY + 3, TH + 2), stone, .05)
    for z, w in ((TH, TW + .35), (TH + 4, 2.3), (TH * .22, TW + .25)):
        st.box("ledge", (w, 9.4 if w > 3 else 4.4, .25), (TX, TY + (4.5 if w > 3 else 3), z), stone, .04)
    for fl in range(9):
        for i in range(4):
            x, z = TX - 1.32 + i * .88, 3.3 + fl * .92
            st.box("pane", (.46, .05, .62), (x, TY - .01, z), st.glow("lampglass", (1, .62, .30), .9) if r.random() < .16 else glassm, 0)
            st.box("sill", (.60, .14, .06), (x, TY - .05, z - .35), stone, .01)
    for i in range(2):
        st.box("pane", (.46, .05, 1.0), (TX - .4 + i * .8, TY + .98, TH + 1.9), glassm, 0)
    for s in (-1, 1):
        y = 5.5
        for i in range(4):
            w = r.uniform(4.2, 5.4)
            boston._tenement(1.4 + s * 5.0, y + w / 2, w, r.uniform(7.6, 11.4), -s * math.pi / 2, i * 2 + (s > 0) + 3, lit=.22)
            y += w
    _bunting((-3.4, 9, 6.4), (6.2, 9, 6.7), 16, 1.0)
    _bunting((-3.4, 15, 7.4), (6.2, 15, 7.0), 16, 1.0)
    _snowfall(ctx, 240, ((-6, 8), (-3, 16), 7.5), 3, .4, .017)
    st.light("AREA", (-4.0, -5.4, 5.6), (1, 1.5, 1), 560, (1, .88, .72), 3).visible_glossy = False
    st.light("AREA", (4.8, -4.0, 6.0), (1.4, 3, 1), 420, (.70, .82, 1), 3).visible_glossy = False
    st.light("SUN", (-3, -5, 8), (0, 4, 0), 1.5, (1, .95, .88), .25)
    st.camera((-.5, -8.1, 2.2), (.20, 2, 2.80), ctx.move, ctx.amount, F, 29, (1.7, 1.2, 1.2), 7)
    st.grade((.74, .78, .83), 14, 60, .42, .45, 1.0, .05)


def stuck_car(ctx):
    """ground=snow: buried to the axles in a drift while farm horses pull. ground=mud: sunk in a Siberian mudhole while the crew heave on planks."""
    mud, F, fps, r = ctx.p.get("ground", "snow") == "mud", ctx.frames, ctx.fps, random.Random(41)
    M = sun._folk()
    if mud:
        sky._daysky((.20, .25, .32), (.70, .69, .64), .60, .95)
        m, n, b = st.material("deepmud")
        co = n.add("ShaderNodeTexCoord").outputs["Object"]
        a = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": 1.1, "Detail": 10, "Roughness": .62}).outputs[0]
        z = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
        low = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", z, n.math("MULTIPLY", n.math("SUBTRACT", a, .5), .16)), "From Min": -.02, "From Max": .12}).outputs[0]
        n.link(n.add("ShaderNodeMix", {0: low, 6: (.030, .019, .012, 1), 7: n.ramp(a, [(.35, (.058, .038, .022)), (.65, (.165, .115, .070))])}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
        n.link(n.add("ShaderNodeMapRange", {"Value": low, "To Min": .16, "To Max": .72}).outputs[0], b.inputs["Roughness"])
        n.link(n.add("ShaderNodeBump", {"Height": a, "Strength": .7, "Distance": .14}).outputs[0], b.inputs["Normal"])

        def gz(x, y):
            road = math.exp(-((x - 1.6 - .10 * math.sin(y * .3)) / 2.6) ** 2)
            ruts = sum(math.exp(-((x - c) / .17) ** 2) for c in (.75, 2.45))
            pit = math.exp(-((x - 1.6) / 1.7) ** 2 - ((y - 2.4) / 2.0) ** 2)
            milo = math.exp(-((x + 1.1) / 1.0) ** 2 - ((y + 2.5) / 1.3) ** 2)
            return .16 + .13 * st.fbm(x, y, 1.1, 6, 5) * (1 - milo) - .16 * road - .12 * ruts * road - .16 * pit + .06 * milo
        st.terrain("mud", 90, 420, gz, m, (0, 30))
        st.box("puddle", (3.6, 26, .01), (1.6, 9, -.09), st.surface("puddlewater", (.020, .017, .013), (.045, .038, .030), (.03, .08), 2, .05), 0)
        grass = [dr.tuft("steppe%d" % i, st.surface("steppegrass", (.060, .070, .022), (.195, .190, .075), (.7, .9), 3, .3), 34, .42 + .1 * i, .22, i) for i in range(3)]
        for i in range(620):
            y = r.uniform(-2, 30)
            x = 1.6 + r.choice((-1, 1)) * (2.7 + abs(r.gauss(0, 5)))
            if abs(x + 1.1) < .8 and abs(y + 2.5) < 1:
                continue
            dr.copy(grass[i % 3], (x, y, gz(x, y) - .02), (0, 0, r.uniform(0, 6)), r.uniform(.6, 1.3))
        bark, leaf = st.surface("birchbark", (.30, .29, .27), (.66, .65, .61), (.6, .85), 1.8, .5, 9), st.surface("birchleaf", (.075, .120, .022), (.230, .310, .070), (.6, .85), 3, .3)
        kinds = []
        for q in range(3):
            v, f = [], []
            rr = random.Random(q)
            for i in range(5200):
                c = Vector((rr.gauss(0, .42), rr.gauss(0, .42), 3.9 + rr.gauss(0, .72)))
                a_ = rr.uniform(0, TAU)
                d, u = Vector((math.cos(a_), math.sin(a_), rr.uniform(-.7, .3))) * .060, Vector((-math.sin(a_), math.cos(a_), rr.uniform(-.5, .5))) * .038
                k = len(v)
                v += [tuple(c - d), tuple(c + u), tuple(c + d), tuple(c - u)]
                f.append((k, k + 1, k + 2, k + 3))
            kinds.append((dr.hide(st.mesh_obj("leaves", v, f, leaf, False)), dr.hide(st.tube("birch", [(0, 0, -.2), (.07, .03, 2.2), (.02, .05, 5.0)], .085, bark, None, lambda u: 1.2 - .85 * u))))
        for i in range(120):
            y = r.uniform(11, 34)
            x = r.uniform(-19, 22)
            if abs(x - 1.6) < 2.4:
                x += 5 * (1 if x > 1.6 else -1)
            for o in kinds[i % 3]:
                dr.copy(o, (x, y, 0), (0, 0, r.uniform(0, 6)), r.uniform(.9, 1.5))
        car, who = _flyer(ctx, (1.65, 2.6, -.40), .30, 1.08, 0, "usa", 1, 0)
        plank = gs._wood("plank", (.080, .050, .028), (.230, .155, .090))
        for i, (x, y, a) in enumerate(((.55, .5, .3), (1.55, .1, .2), (3.3, 2.0, .9))):
            st.box("plank", (.28, 2.1, .07), (x, y, .07 + .02 * i), plank, .01, (.05, .04, a))
        for i, (x, y, a) in enumerate(((.15, 3.4, -1.9), (3.35, 4.2, 2.5), (2.35, 4.95, 3.0))):
            g, h = sun._man((x, y, -.08), a, M["coat"][i], M["pants"], M["skin"], M["hat"], 1.08, ((1.35, .25), (1.35, .25)), M["beard"] if i == 1 else None)
            for f in range(0, F + 2, 2):
                u = math.sin(f / fps * 2.4)
                g.rotation_euler = (.24 + .07 * u, 0, a)
                g.keyframe_insert("rotation_euler", frame=f)
        spin = 7.0
    else:
        sky._daysky((.07, .20, .48), (.72, .80, .90), .82, .50)

        def gz(x, y):
            milo = math.exp(-((x + 1.1) / 1.1) ** 2 - ((y + 2.5) / 1.4) ** 2)
            car_ = math.exp(-((x - 2.20) / 1.5) ** 2 - ((y - 4.0) / 1.8) ** 2)
            path = math.exp(-((x - .9 - .22 * y) / 1.2) ** 2)
            return .30 + .22 * st.fbm(x, y, 2.6, 5, 7) * (1 - milo) - .22 * path + .22 * car_ - .10 * milo + max(0, abs(x) - 8) * .05
        st.terrain("drifts", 90, 380, gz, ice._snow("fieldsnow"), (0, 30))
        car, who = _flyer(ctx, (2.20, 4.0, -.16), -.50, 1.14, 0, "usa", 2, 0)
        for i, (dx, dy) in enumerate(((-.46, 0), (.46, .15))):
            X, Y = .72 + dx * .88, 1.05 + dy * .88 - dx * .48
            _horse(ctx, (X, Y, .02), -.46 + .03 * (i % 2), .98, i, (0, 1, 2, 0)[i])
        rope = st.surface("rope", (.20, .150, .085), (.40, .315, .195), (.85, .97), 8, .6)
        for dx in (-.3, .35):
            st.tube("tow", [(1.18 + dx * 1.2, 1.98 - dx * .6, .86), (1.24 + dx * 1.0, 2.15 - dx * .5, .62), (1.34 + dx * .8, 2.36 - dx * .4, .50)], .022, rope)
        for i, (x, y, a) in enumerate(((3.55, 2.5, -1.4), (-1.2, 4.2, 1.2), (.35, 5.2, .9))):
            g, h = sun._man((x, y, gz(x, y) - .10), a, M["coat"][i], M["pants"], M["skin"], M["hat"], 1.08, ((1.0, .7), (.8, .9)), M["beard"] if i == 0 else None)
            dr.swing(g, ctx, .07, 1.7, i, 2, base=a)
            st.tube("shovel", [(.0, -.30, .15), (.03, -.34, .7), (.06, -.38, 1.25)], .018, gs._wood("plank", (.080, .050, .028), (.230, .155, .090)), g)
        wood = gs._wood("fence", (.060, .048, .038), (.185, .150, .120))
        for i in range(13):
            x = -9 + i * 1.7
            st.box("post", (.12, .12, 1.3), (x, 12.0 + .2 * math.sin(i), .75), wood, .02)
            if i < 12:
                for z in (.75, 1.10):
                    st.box("railing", (1.75, .05, .13), (x + .85, 11.95, z), wood, .01, (0, .02 * math.sin(i), 0))
        # a farm, and bare trees
        barn = sun._panel("barnred", (.110, .018, .013), (.270, .055, .040))
        st.box("barn", (4.6, 3.4, 2.6), (-3.9, 20, 1.6), barn, .02)
        for s in (-1, 1):
            st.box("barnroof", (5.0, 2.3, .18), (-3.9, 20 + s * .95, 3.55), ice._snow("roofsnow"), .06, (s * -.62, 0, 0))
        st.mesh_obj("gable", [(-6.2, 18.3, 2.9), (-6.2, 21.7, 2.9), (-6.2, 20, 4.1)], [(0, 1, 2)], barn, False)
        st.box("barndoor", (1.2, .06, 1.7), (-3.6, 18.27, 1.25), wood, .01)
        bark = st.surface("baretree", (.022, .018, .016), (.075, .062, .055), (.85, .97), 4, .7, 12)
        for i in range(15):
            x, y = r.choice((r.uniform(-14, -7), r.uniform(3, 16))), r.uniform(14, 30)
            h_ = r.uniform(3.6, 5.6)
            st.tube("trunk", [(x, y, 0), (x + .1, y, h_ * .5), (x + r.uniform(-.3, .3), y, h_)], .13, bark, None, lambda u: 1.2 - 1.0 * u)
            for j in range(11):
                z = h_ * r.uniform(.35, .92)
                a = r.uniform(0, TAU)
                L = (h_ - z) * .55 + .35
                st.tube("branch", [(x, y, z), (x + L * .5 * math.cos(a), y + L * .4 * math.sin(a), z + L * .45), (x + L * math.cos(a), y + L * .8 * math.sin(a), z + L * .72)], .045, bark, None, lambda u: 1.1 - .9 * u)
        _snowfall(ctx, 220, ((-6, 8), (-3, 15), 7.5), 5, .9, .017)
        spin = 6.0
    for w in car.children:                                 # the back wheels spin and get nowhere
        if w.name.startswith("wheel") and w.location.y > 0:
            for f in (0, F):
                w.rotation_euler = (spin * f / fps, 0, 0)
                w.keyframe_insert("rotation_euler", frame=f)
    l0 = car.location.copy()
    for f in range(0, F + 2, 2):
        t = f / fps
        car.location = (l0.x, l0.y, l0.z + .02 * math.sin(t * 9) * math.sin(t * 1.3))
        car.rotation_euler = ((-.05 if mud else .03) + .015 * math.sin(t * 5), (.10 if mud else -.05) + .02 * math.sin(t * 2.4), .30 if mud else -.50)
        car.keyframe_insert("location", frame=f)
        car.keyframe_insert("rotation_euler", frame=f)
    st.light("SUN", (-4.6, -4.2, 5.2), (0, 3, 0), 2.6, (1, .90, .76), .06)
    st.light("AREA", (-4.0, -5.4, 5.2), (1, 1.5, 1), 300, (1, .88, .72), 3).visible_glossy = False
    st.light("AREA", (4.8, -4.0, 6.0), (1.4, 3, 1), 300, (.70, .82, 1), 3).visible_glossy = False
    st.camera((-.5, -8.1, 2.3), (.20, 2, 2.60), ctx.move, ctx.amount, F, 29, (1.6, 2.6, 1.2), 7)
    st.grade((.72, .77, .83) if not mud else (.70, .69, .65), 14, 80, .34, .45, 1.0, .02)


def alaska_dogs(ctx):
    """Valdez, April 1908: the car on the snow, the whole town staring at it, and a dog team waiting for the pieces."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(49)
    sky._daysky((.060, .190, .480), (.66, .78, .92), .90, .30)
    gz = lambda x, y: .10 * st.fbm(x, y, 2.4, 5, 9) * (1 - math.exp(-((x + 1.1) / 1.2) ** 2 - ((y + 2.5) / 1.4) ** 2)) + max(0, y - 15) * .05
    st.terrain("snowfield", 90, 320, gz, ice._snow("valdezsnow"), (0, 30))
    # steep white mountains straight behind the town
    m, n, b = st.material("alpine")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    nz = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .45, "Detail": 11, "Roughness": .68}).outputs[0]
    up = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]
    white = n.add("ShaderNodeMapRange", {"Value": n.math("ADD", up, n.math("MULTIPLY", n.math("SUBTRACT", nz, .5), 1.1)), "From Min": .46, "From Max": .60}).outputs[0]
    n.link(n.add("ShaderNodeMix", {0: white, 6: n.ramp(nz, [(.35, (.045, .050, .062)), (.65, (.150, .150, .165))]), 7: (.74, .80, .89, 1)}, data_type="RGBA").outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .82
    n.link(n.add("ShaderNodeBump", {"Height": nz, "Strength": .7, "Distance": .6}).outputs[0], b.inputs["Normal"])

    def peaks(x, y):
        u = st.smooth((y - 30) / 26)
        ridge = 1 - abs(st.fbm(x, y, 17, 7, 21)) * 2.2
        return -1 + u * (7.5 + 11 * max(0, ridge) ** 1.6 + 3.0 * math.exp(-((x - 7) / 9) ** 2) + 1.4 * st.fbm(x, y, 5, 6, 3))
    st.terrain("peaks", 130, 330, peaks, m, (0, 84))
    leaf, bark = st.surface("needles", (.006, .020, .012), (.026, .062, .034), (.8, .95), 2, .6, 9), st.surface("bark", (.030, .018, .010), (.10, .062, .036), (.85, .97), 4, .9, 18)
    kinds = [sun._pine(i, leaf, bark) for i in range(3)]
    for i in range(80):
        x, y = r.uniform(-20, 22), r.uniform(23, 36)
        k = r.uniform(.8, 1.4)
        for o in (kinds[i % 3] if isinstance(kinds[0], (list, tuple)) else (kinds[i % 3],)):
            dr.copy(o, (x, y, gz(x, y)), (0, 0, r.uniform(0, 6)), k)
    # wooden store fronts
    for i, (x, w, h) in enumerate(((-5.4, 3.6, 3.2), (-1.4, 3.2, 3.8), (2.4, 3.4, 3.0), (6.4, 3.8, 3.6))):
        y = 14.5 + .5 * (i % 2)
        wall = gs._planks("alaskawall%d" % i, *(((.110, .075, .045), (.300, .215, .140)), ((.060, .085, .095), (.170, .225, .245)), ((.135, .110, .080), (.340, .290, .225)), ((.120, .045, .032), (.290, .125, .090)))[i], .22)
        st.box("store", (w, 3, h), (x, y + 1.5, h / 2), wall, .02)
        st.box("front", (w + .1, .10, h * .42), (x, y - .04, h * .98), wall, .02)
        st.box("capsnow", (w + .24, .34, .16), (x, y, h * 1.20), ice._snow("roofsnow"), .06)
        st.box("door", (.8, .08, 1.7), (x, y - .03, .95), gs._wood("storedoor", (.045, .028, .018), (.140, .090, .058)), .01)
        for s in (-1, 1):
            st.box("win", (.8, .06, .9), (x + s * w * .32, y - .02, 1.35), st.glow("storelamp", (1, .66, .32), 1.1), .01)
            st.box("winbar", (.05, .09, .9), (x + s * w * .32, y - .03, 1.35), wall, 0)
        st.box("porch", (w, 1.0, .10), (x, y - .55, 2.15), ice._snow("roofsnow"), .04)
        for s in (-1, 1):
            st.tube("porchpost", [(x + s * w * .46, y - 1.0, 0), (x + s * w * .46, y - 1.0, 1), (x + s * w * .46, y - 1.0, 2.1)], .05, bark)
    car, who = _flyer(ctx, (2.25, 5.0, -.06), .55, 1.08, 0, "usa", 1, 0)
    # the town comes to look
    coats = ((.36, .045, .025), (.060, .105, .180), (.240, .160, .060), (.075, .120, .070))
    spots = ((-.15, 7.4, .5), (.75, 8.2, .3), (1.8, 8.9, .1), (2.9, 9.1, -.1), (4.0, 8.4, -.4), (4.6, 7.0, -.8), (-1.2, 8.6, .6), (3.4, 10.1, -.2), (-.2, 9.7, .3), (-2.6, 9.6, .7), (5.6, 9.6, -.6))
    for i, (x, y, a) in enumerate(spots):
        g = ice._parka(ctx, (x, y, gz(x, y) - .03), a, 1.05 - .28 * (i % 5 == 3), ((1.2, .9), (.4, .6)) if i % 3 == 0 else ((.4, .7), (.5, .8)), coats[i % 4])
        g = g[0] if isinstance(g, tuple) else g
        dr.swing(g, ctx, .09, .9 + .1 * (i % 3), i, 2, base=a)
    # the dog team and a sled carrying a wheel
    wood, rope = gs._wood("sledwood", (.120, .072, .036), (.320, .210, .115)), st.surface("sledharness", (.24, .020, .016), (.44, .050, .040), (.6, .8))
    e = st.empty("sled", (3.15, 2.35, .06))
    e.rotation_euler = (0, 0, .95)
    for s in (-1, 1):
        st.tube("runner", [(s * .28, 1.0, .04), (s * .28, -.2, .03), (s * .28, -.95, .06), (s * .28, -1.2, .28)], .028, wood, e)
        for y in (-.7, 0, .7):
            st.tube("strut", [(s * .28, y, .04), (s * .26, y, .18), (s * .24, y, .32)], .020, wood, e)
        st.tube("handle", [(s * .24, .9, .30), (s * .24, 1.05, .7), (s * .20, 1.15, 1.0)], .020, wood, e)
    st.tube("bar", [(-.20, 1.15, 1.0), (0, 1.16, 1.0), (.20, 1.15, 1.0)], .020, wood, e)
    for i in range(7):
        st.box("slat", (.56, .15, .025), (0, -.78 + i * .26, .33), wood, .005, parent=e)
    tyre, spoke = _mat("oldtyre"), _mat("spokewood")
    w = st.empty("sparewheel", (0, -.15, .44), e)
    w.rotation_euler = (.14, .10, 0)
    st.lathe("tyre", [(.37, -.03), (.41, -.055), (.455, -.045), (.47, 0), (.455, .045), (.41, .055), (.37, .03), (.37, -.03)], tyre, 40, w)
    st.lathe("felloe", [(.32, -.03), (.375, -.034), (.375, .034), (.32, .03), (.32, -.03)], spoke, 40, w)
    for i in range(12):
        a = TAU * i / 12
        st.tube("spoke", [(0, 0, 0), (.17 * math.cos(a), .17 * math.sin(a), 0), (.34 * math.cos(a), .34 * math.sin(a), 0)], .021, spoke, w)
    dr.ball("hub", .08, st.bronze("carbrass", .03, 5), (0, 0, 0), w, .8, 18)
    dogs = ((1.62, 1.72, 1.0), (1.80, 1.12, .92), (.72, 1.20, 1.02), (.92, .58, .90))
    for i, (x, y, a) in enumerate(dogs):
        _husky(ctx, (x, y, gz(x, y) - .02), a - 2.05 + .0, .98, i)
        st.tube("line", [(x + .15, y + .1, .50), ((x + 2.35) / 2, (y + 1.85) / 2, .36), (2.35, 1.80, .34)], .010, rope)
    _snowfall(ctx, 70, ((-6, 7), (-2, 14), 7), 8, .3, .012)
    st.light("SUN", (-4.8, -3.8, 4.8), (0, 3, 0), 3.0, (1, .88, .70), .03)
    st.light("AREA", (4.8, -4.4, 5.4), (1.4, 2, 1), 320, (.62, .78, 1), 3).visible_glossy = False
    st.camera((-.5, -8.1, 2.3), (.20, 2, 2.75), ctx.move, ctx.amount, F, 29, (1.6, 2.6, 1.0), 7)
    st.grade((.74, .82, .92), 22, 120, .26, .45, 1.0, -.06)


def train_ride(ctx):
    """The German car takes the train: chained to a flat wagon behind a steam engine, crossing the desert of Utah."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(15)
    sky._daysky((.075, .200, .480), (.90, .70, .48), .92, .35)
    m, n, b = st.material("redrock")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    z = n.add("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    nz = n.add("ShaderNodeTexNoise", {"Vector": co, "Scale": .5, "Detail": 10, "Roughness": .65}).outputs[0]
    band = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeCombineXYZ", {2: n.math("ADD", n.math("MULTIPLY", z, .9), n.math("MULTIPLY", nz, .7))}).outputs[0], "Scale": 1.7, "Detail": 5}).outputs[0]
    n.link(n.ramp(band, [(.30, (.170, .058, .028)), (.45, (.380, .150, .072)), (.55, (.250, .085, .042)), (.70, (.540, .290, .160))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .9
    n.link(n.add("ShaderNodeBump", {"Height": nz, "Strength": .8, "Distance": .4}).outputs[0], b.inputs["Normal"])

    def mesa(x, y):
        q = st.fbm(x, y, 13, 5, 31)
        top = st.smooth((q - .06) / .07) * 6.5 + st.smooth((q - .20) / .05) * 3.0
        return -.7 + st.smooth((y - 24) / 8) * (top + 1.1 * st.smooth((q + .1) / .2)) + .2 * st.fbm(x, y, 2, 5, 2)
    st.terrain("mesas", 130, 360, mesa, m, (0, 74))
    sand = st.surface("desertsand", (.200, .105, .055), (.460, .280, .165), (.85, .97), 1.2, .7, 14)
    st.terrain("desert", 60, 260, lambda x, y: .06 * st.fbm(x, y, 1.6, 5, 4) + .34 * math.exp(-((y - 4.6) / 1.7) ** 4) - .02, sand, (0, 18))
    # track
    steel, tie = st.surface("railsteel", (.13, .12, .115), (.34, .33, .32), (.2, .4), 4, .2, metallic=.8), gs._wood("railtie", (.050, .034, .024), (.150, .105, .075))
    for i in range(80):
        st.box("tie", (.24, 2.3, .14), (-22 + i * .56, 4.6, .36), tie, .02)
    for s in (-1, 1):
        st.box("rail", (46, .07, .13), (0, 4.6 + s * .72, .48), steel, .01)
    T = st.empty("train", (0, 0, 0))                       # it creeps past while the desert slides behind
    for f in (0, F):
        T.location = (-.55 + .22 * f / fps, 0, 0)
        T.keyframe_insert("location", frame=f)
    iron, brass, red = st.surface("lociron", (.010, .011, .012), (.036, .038, .041), (.32, .5), 3, .2, metallic=.5), st.bronze("carbrass", .03, 5), st.surface("locred", (.180, .018, .012), (.360, .042, .030), (.4, .6), 3, .2)

    def wheel(x, y, R, mat=iron, spokes=10):
        w = st.empty("trainwheel", (x, y, .545 + R), T)
        st.lathe("rim", [(R - .09, -.06), (R, -.06), (R, .05), (R + .03, .07), (R - .09, .07), (R - .09, -.06)], steel, 40, w).rotation_euler = (math.pi / 2, 0, 0)
        for i in range(spokes):
            a = TAU * i / spokes
            st.tube("spoke", [(0, 0, 0), (R * .45 * math.cos(a), 0, R * .45 * math.sin(a)), (R * .92 * math.cos(a), 0, R * .92 * math.sin(a))], .028, mat, w)
        dr.ball("hub", R * .22, mat, (0, -.03, 0), w, 1, 16)
        for f in (0, F):
            w.rotation_euler = (0, 3.0 / R * f / fps, 0)
            w.keyframe_insert("rotation_euler", frame=f)
        return w
    # flat wagon with the car on it
    wood = gs._planks("wagonplanks", (.075, .045, .026), (.225, .145, .088), .2)
    X = 1.35
    st.box("flat", (5.4, 2.3, .16), (X, 4.6, 1.30), wood, .02, parent=T)
    st.box("sole", (5.4, .14, .28), (X, 3.52, 1.14), red, .02, parent=T)
    for i in range(6):
        st.box("stake", (.10, .06, .34), (X - 2.4 + i * .96, 3.43, 1.18), iron, .01, parent=T)
    for dx in (-1.95, -1.25, 1.25, 1.95):
        for y in (3.88, 5.32):
            wheel(X + dx, y, .30, iron, 6)
    for dx in (-1.6, 1.6):
        st.box("bogie", (1.35, .12, .22), (X + dx, 3.70, .88), iron, .03, parent=T)
    car, who = _flyer(ctx, (X + .05, 4.55, 1.38), math.pi / 2 - .0, 1.02, 1, "germany", 2, 0)
    car.parent = T
    chain = st.surface("chain", (.06, .06, .062), (.18, .18, .185), (.4, .6), 6, .2, metallic=.7)
    for a, b_ in (((X - 1.15, 3.85, 1.85), (X - 2.3, 3.55, 1.40)), ((X + 1.35, 3.85, 1.85), (X + 2.4, 3.55, 1.40))):
        P = [Vector(a).lerp(Vector(b_), i / 14) for i in range(15)]
        for i, p in enumerate(P):
            q = st.lathe("link", [(.032, -.010), (.050, -.010), (.050, .010), (.032, .010), (.032, -.010)], chain, 14, T)
            q.location, q.rotation_euler = p, (math.pi / 2 * (i % 2) + .4, .5, .3)
    for dx in (-1.95, -.85, 1.0, 2.1):
        st.box("chock", (.22, .30, .16), (X + dx, 3.75, 1.46), wood, .02, (0, .5 if dx > 0 else -.5, 0), T)
    # tender and engine ahead, on the right; another wagon behind
    st.box("tender", (3.0, 2.1, 1.5), (X + 4.6, 4.6, 1.9), iron, .05, parent=T)
    st.box("tenderline", (2.8, .02, .06), (X + 4.6, 3.53, 2.45), brass, 0, parent=T)
    coal = st.surface("coal", (.004, .004, .005), (.022, .022, .024), (.25, .5), 7, 1.0, 18)
    for i in range(40):
        st.rock("coal", (.24, .24, .20), coal, i % 5, 2, .4, T).location = (X + 4.6 + r.uniform(-1.3, 1.3), 4.6 + r.uniform(-.8, .8), 2.68 + r.uniform(0, .16))
    for dx in (3.7, 4.6, 5.5):
        wheel(X + dx, 3.85, .36)
    boil = st.lathe("boiler", [(0, 0), (.70, 0), (.72, .1), (.72, 4.4), (.66, 4.5), (0, 4.55)], iron, 48, T)
    boil.location, boil.rotation_euler = (X + 8.2, 4.6, 2.35), (0, math.pi / 2, 0)
    st.box("cab", (1.7, 2.2, 2.0), (X + 7.4, 4.6, 2.5), red, .04, parent=T)
    st.box("cabroof", (2.1, 2.5, .10), (X + 7.4, 4.6, 3.55), iron, .04, parent=T)
    st.box("boxcar", (5.2, 2.2, 2.3), (X - 5.75, 4.6, 2.45), gs._planks("boxcarwood", (.130, .040, .024), (.300, .115, .072), .2), .03, parent=T)
    st.box("boxroof", (5.4, 2.5, .10), (X - 5.75, 4.6, 3.63), iron, .03, parent=T)
    st.box("boxdoor", (1.5, .08, 1.9), (X - 5.4, 3.47, 2.35), gs._planks("boxcardoor", (.105, .034, .020), (.245, .092, .058), .2), .02, parent=T)
    for dx in (-7.4, -6.7, -4.7, -4.0):
        wheel(X + dx, 3.88, .30, iron, 6)
    st.tube("coupler", [(X - 3.2, 4.6, 1.15), (X - 2.95, 4.6, 1.15), (X - 2.7, 4.6, 1.15)], .07, iron, T)
    st.tube("coupler", [(X + 2.7, 4.6, 1.15), (X + 2.95, 4.6, 1.15), (X + 3.2, 4.6, 1.15)], .07, iron, T)
    # smoke trailing back over the train
    sm, n, b = st.material("steam")
    a = n.add("ShaderNodeTexNoise", {"Vector": n.add("ShaderNodeTexCoord").outputs["Object"], "Scale": 1.5, "Detail": 8, "Roughness": .62}).outputs[0]
    fc = n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    al = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": a, "From Min": .38, "From Max": .72}).outputs[0], n.math("SUBTRACT", 1, n.math("POWER", fc, 1.2)))
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MULTIPLY", al, .55), 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: n.add("ShaderNodeBsdfDiffuse", {"Color": (.62, .58, .55, 1)}).outputs[0]}).outputs[0], sm.node_tree.nodes["Material Output"].inputs["Surface"])
    puff = dr.hide(dr.ball("smokepuff", 1, sm, (0, 0, 0), None, .8, 28))
    for i in range(17):
        x, s = 9.5 - i * .95, .55 + .07 * i
        o = dr.copy(puff, (x, 5.2, 5.6), (r.uniform(0, 6), r.uniform(0, 6), 0), (s * 1.3, s, s * .8))
        o.visible_shadow = False
        for f in (0, F):
            o.location = (x - .75 * f / fps, 5.2 + r.uniform(-.2, .2), 5.35 + .06 * i + .06 * f / fps)
            o.keyframe_insert("location", frame=f)
    # sagebrush and a few cactus-free rocks, near and far
    sage = [dr.tuft("sage%d" % i, st.surface("sagegreen", (.075, .085, .055), (.210, .225, .155), (.75, .92), 3, .3), 60, .34 + .06 * i, .20, i) for i in range(3)]
    for i in range(190):
        x, y = r.uniform(-12, 14), r.choice((r.uniform(-1.5, 2.4), r.uniform(7, 24)))
        if -2.4 < x < .2 and y < -.6:
            continue
        dr.copy(sage[i % 3], (x, y, 0), (0, 0, r.uniform(0, 6)), r.uniform(.7, 1.5))
    for i in range(22):
        q = r.uniform(.12, .5)
        st.rock("stone", (q, q * .8, q * .6), m, i % 6, 3, .35).location = (r.uniform(-9, 10), r.choice((r.uniform(.2, 2.4), r.uniform(8, 20))), .02)
    st.light("SUN", (-5.2, -3.4, 3.6), (0, 4, 1), 3.4, (1, .80, .56), .02)
    st.light("AREA", (4.4, -4.8, 4.8), (1, .8, 1), 280, (.64, .80, 1), 3).visible_glossy = False
    st.camera((-.5, -8.1, 2.3), (.20, 2, 2.70), ctx.move, ctx.amount, F, 29, (1.5, 3.8, 2.0), 7)
    st.grade((.88, .74, .60), 26, 130, .24, .5, 1.0, .0)


def _haussmann(x, y, w, h, yaw, seed, lit=.45):
    """A cream Paris building with tall shutters, iron balconies and a grey mansard roof."""
    r = random.Random(seed)
    e = st.empty("haussmann", (x, y, 0))
    e.rotation_euler = (0, 0, yaw)
    stone = dr.blocks("parisstone", (.270, .235, .180), (.470, .420, .335), (.20, .175, .135), (.9, .9, .9), 1.0, .35, (.7, .9))
    zinc, iron, dark = st.surface("zinc", (.050, .058, .070), (.140, .155, .180), (.35, .55), 3, .3, metallic=.4), _mat("balcony"), st.surface("nightglass", (.012, .016, .022), (.030, .038, .050), (.05, .12), 2, 0)
    glows = [st.glow("pariswin%d" % i, c, s) for i, (c, s) in enumerate((((1, .62, .28), 1.7), ((1, .74, .42), 1.1), ((1, .55, .22), .8)))]
    st.box("body", (w, 3, h), (0, 1.5, h / 2), stone, 0, parent=e)
    st.box("cornice", (w + .3, .5, .20), (0, -.08, h), stone, .04, parent=e)
    v = [(-w / 2, 0, h + .1), (w / 2, 0, h + .1), (w / 2, .75, h + 1.7), (-w / 2, .75, h + 1.7), (w / 2, 3, h + 1.7), (-w / 2, 3, h + 1.7)]
    st.mesh_obj("mansard", v, [(0, 1, 2, 3), (3, 2, 4, 5)], zinc, False, e)
    n = max(2, round(w / 1.05))
    fl = int((h - 2.6) / 1.5)
    for j in range(fl):
        z = 3.35 + j * 1.5
        for i in range(n):
            px = -w / 2 + (i + .5) * w / n
            st.box("pane", (.50, .03, 1.05), (px, -.02, z), glows[r.randrange(3)] if r.random() < lit else dark, 0, parent=e)
            for s in (-1, 1):
                st.box("shutter", (.17, .05, 1.08), (px + s * .36, -.04, z), stone if j % 2 else zinc, .008, parent=e)
            st.box("mid", (.03, .05, 1.05), (px, -.04, z), stone, 0, parent=e)
        if j in (0, fl - 1):
            st.box("slab", (w - .1, .34, .07), (0, -.18, z - .56), stone, .01, parent=e)
            st.box("toprail", (w - .1, .03, .03), (0, -.34, z - .16), iron, 0, parent=e)
            for i in range(int(w / .11)):
                st.box("baluster", (.014, .014, .36), (-w / 2 + .1 + i * .11, -.34, z - .35), iron, 0, parent=e)
    for i in range(n):
        px = -w / 2 + (i + .5) * w / n
        st.box("dormer", (.52, .55, .80), (px, .28, h + .72), stone, .03, parent=e)
        st.box("dormerpane", (.34, .03, .56), (px, -.005, h + .72), glows[i % 3] if r.random() < .5 else dark, 0, parent=e)
    return e


def _cafe(x, y, w, yaw, name, seed=0):
    """A glowing café front with an awning and little round tables."""
    e = st.empty("cafe", (x, y, 0))
    e.rotation_euler = (0, 0, yaw)
    wood, gold = st.surface("cafegreen", (.010, .040, .026), (.030, .095, .062), (.35, .55), 4, .2), _mat("signgold")
    st.box("glassfront", (w - .2, .05, 1.75), (0, -.06, 1.10), st.glow("cafeglow", (1, .66, .32), 2.1), 0, parent=e)
    for i in range(7):
        st.box("post", (.09, .12, 2.1), (-w / 2 + i * w / 6, -.10, 1.05), wood, .01, parent=e)
    st.box("panel", (w, .10, .45), (0, -.09, .22), wood, .01, parent=e)
    st.box("board", (w, .16, .46), (0, -.14, 2.30), wood, .02, parent=e)
    wow._text(name, .30, gold, (0, -.235, 2.30), parent=e, extrude=.01)
    red, cream = st.surface("awnred", (.200, .014, .014), (.380, .036, .034), (.75, .92), 4, .3), st.surface("awncream", (.44, .39, .30), (.66, .60, .49), (.75, .92), 4, .3)
    k = int(w / .32)
    for i in range(k):
        a, b_ = -w / 2 + i * w / k, -w / 2 + (i + 1) * w / k
        st.mesh_obj("awning", [(a, -.18, 2.06), (b_, -.18, 2.06), (b_, -1.15, 1.80), (a, -1.15, 1.80), (b_, -1.17, 1.64), (a, -1.17, 1.64)], [(0, 1, 2, 3), (3, 2, 4, 5)], red if i % 2 else cream, False, e)
    marble, iron = st.surface("cafemarble", (.42, .42, .41), (.68, .68, .66), (.12, .25), 3, .1), _mat("balcony")
    for i in range(3):
        px = -w / 2 + .7 + i * (w - 1.4) / 2
        st.lathe("table", [(0, .72), (.30, .72), (.30, .69), (.04, .67), (.03, .05), (.18, 0), (0, 0)], marble, 26, e).location = (px, -1.55, 0)
        st.lathe("glass", [(0, .72), (.03, .72), (.035, .84), (0, .84)], st.surface("wine", (.18, .008, .012), (.34, .02, .03), (.05, .1)), 14, e).location = (px + .08, -1.5, 0)
        for s in (-1, 1):
            q = st.empty("chair", (px + s * .48, -1.55, 0), e)
            st.lathe("seat", [(0, .44), (.17, .44), (.17, .41), (0, .41)], iron, 18, q)
            for a in range(4):
                st.tube("leg", [(.13 * math.cos(a * 1.57 + .8), .13 * math.sin(a * 1.57 + .8), .42), (.14 * math.cos(a * 1.57 + .8), .14 * math.sin(a * 1.57 + .8), .2), (.17 * math.cos(a * 1.57 + .8), .17 * math.sin(a * 1.57 + .8), 0)], .010, iron, q)
            st.tube("backrest", [(s * .15, -.14, .43), (s * .19, 0, .86), (s * .15, .14, .43)], .011, iron, q)
    return e


def _bicycle(ctx, loc, rot, k=1.0, parent=None, lamp=True):
    e = st.empty("bicycle", loc, parent)
    e.rotation_euler, e.scale = rot, (k, k, k)
    frame, tyre, steel = _mat("bikeblack"), st.surface("tyre", (.010, .010, .011), (.030, .030, .032), (.7, .9), 6, .4), st.surface("chrome", (.36, .37, .39), (.66, .67, .69), (.08, .18), 2, .05, metallic=1)
    R = .34
    for y in (-.52, .52):
        w = st.empty("bikewheel", (0, y, R), e)
        st.lathe("tyre", [(R - .03, -.016), (R - .005, -.014), (R, 0), (R - .005, .014), (R - .03, .016), (R - .03, -.016)], tyre, 44, w).rotation_euler = (0, math.pi / 2, 0)
        st.lathe("rim", [(R - .045, -.012), (R - .03, -.014), (R - .03, .014), (R - .045, .012), (R - .045, -.012)], steel, 44, w).rotation_euler = (0, math.pi / 2, 0)
        for i in range(18):
            a = TAU * i / 18
            st.tube("wire", [(0, 0, 0), (0, .15 * math.cos(a), .15 * math.sin(a)), (0, (R - .04) * math.cos(a), (R - .04) * math.sin(a))], .0026, steel, w)
    B, S, H = (0, .05, .28), (0, .20, .80), (0, -.36, .82)
    for a, b_ in ((B, S), (S, (0, -.35, .78)), (B, (0, -.40, .70)), (B, (0, .52, R)), (S, (0, .52, R)), (H, (0, -.52, R))):
        st.tube("pipe", [a, tuple((p + q) / 2 for p, q in zip(a, b_)), b_], .015, frame, e)
    st.tube("bars", [(-.26, -.22, .92), (-.16, -.36, .94), (0, -.37, .92), (.16, -.36, .94), (.26, -.22, .92)], .012, steel, e)
    q = dr.ball("saddle", .10, _mat("carleather"), (0, .22, .88), e, .35, 18)
    q.scale = (.75, 1.35, .5)
    st.lathe("chainring", [(.07, -.008), (.10, -.008), (.10, .008), (.07, .008), (.07, -.008)], steel, 26, e).location = (.03, .05, .28)
    bpy.context.scene.collection.objects[-1].rotation_euler = (0, math.pi / 2, 0)
    brass = st.bronze("carbrass", .03, 5)
    L = st.empty("bikelamp", (0, -.52, .84), e)
    L.rotation_euler = (math.pi / 2, 0, 0)
    st.lathe("shell", [(0, -.09), (.045, -.08), (.072, 0), (.078, .025), (.066, .025), (.05, -.02), (0, -.05)], brass, 26, L)
    dr.ball("lens", .066, st.glow("bikelight", (1, .84, .50), 30) if lamp else frame, (0, 0, .015), L, 1, 20).scale = (1, 1, .3)
    return e, L


def paris_night(ctx):
    """A lit boulevard near the Opéra. show=stop: a policeman halts the dark car. show=lamp: a bicycle with a lamp rides in the front seat, and the street cheers."""
    lamp, F, fps, r = ctx.p.get("show", "stop") == "lamp", ctx.frames, ctx.fps, random.Random(30)
    st.world_stars(.5, (.014, .022, .058))
    wet = boston._cobbles("pariscobbles")
    b = next(q for q in wet.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
    for l in list(b.inputs["Roughness"].links):
        wet.node_tree.links.remove(l)
    b.inputs["Roughness"].default_value = .34
    st.box("street", (60, 80, .1), (0, 30, -.05), wet, 0)
    walk = dr.blocks("flag", (.12, .112, .100), (.275, .260, .230), (.05, .046, .042), (1.0, 1.0, 1.0), 1.0, .5, (.6, .85))
    for s, x0 in ((-1, -3.4), (1, 6.2)):
        st.box("pavement", (2.4, 50, .14), (x0 + s * 1.0, 24, .05), walk, .02)
        y = 3.6
        for i in range(5):
            w = 5.4
            _haussmann(x0 + s * 1.9, y + w / 2, w - .02, r.uniform(7.0, 8.4), -s * math.pi / 2, i * 2 + (s > 0))
            _cafe(x0 + s * 1.88, y + w / 2, 4.6, -s * math.pi / 2, ("CAFE", "BRASSERIE", "CAFE", "THEATRE", "CAFE")[i], i)
            y += w
    # the opera house closing the view
    stone, gold, green = st.surface("operastone", (.34, .29, .20), (.60, .53, .39), (.7, .9), 2, .4, 14), st.surface("operagold", (.46, .30, .06), (.80, .58, .16), (.25, .4), 4, .2, metallic=.7), st.surface("operagreen", (.050, .130, .110), (.130, .270, .230), (.5, .7), 3, .3)
    OX, OY = 1.4, 34
    st.box("opera", (11, 6, 4.8), (OX, OY + 3, 2.4), stone, .05)
    st.box("attic", (11.4, 6.2, 1.1), (OX, OY + 3, 5.5), stone, .05)
    st.box("goldband", (11.5, .1, .30), (OX, OY - .14, 5.05), gold, .02)
    for i in range(9):
        x = OX - 4.8 + i * 1.2
        st.box("arch", (.72, .06, 1.5), (x, OY - .02, .95), st.glow("operaglow", (1, .66, .32), 1.7), .02)
        st.box("logia", (.72, .06, 1.9), (x, OY - .02, 3.45), st.glow("operaglow", (1, .66, .32), 1.7), .02)
        for dx in (-.48, -.62):
            st.lathe("column", [(.13, 0), (.10, .1), (.09, 2.2), (.14, 2.4), (0, 2.4)], stone, 16).location = (x + dx, OY - .32, 2.3)
    st.lathe("dome", [(3.1, 0), (3.1, .6), (2.9, 1.3), (2.1, 2.1), (1.0, 2.6), (.4, 2.8), (.35, 3.3), (0, 3.5)], green, 60).location = (OX, OY + 4, 6.0)
    for s in (-1, 1):
        dr.ball("group", .5, gold, (OX + s * 4.9, OY + .3, 6.6), None, 1.4, 20)
    # street lamps
    iron = _mat("balcony")
    for s, x in ((-1, -2.35), (1, 5.1)):
        for i in range(4):
            y = 3.4 + i * 6.2
            st.lathe("lampbase", [(0, 0), (.16, 0), (.14, .25), (.06, .5), (.045, 2.9), (0, 2.9)], iron, 18).location = (x, y, .1)
            for dx in (-.32, .32):
                st.tube("arm", [(x, y, 2.85), (x + dx * .7, y, 2.98), (x + dx, y, 3.05)], .02, iron)
                dr.ball("globe", .14, st.glow("gaslight", (1, .78, .46), 9), (x + dx, y, 3.24), None, 1.1, 20)
            dr.ball("globe", .15, st.glow("gaslight", (1, .78, .46), 9), (x, y, 3.42), None, 1.1, 20)
            if i < 2:
                q = st.light("POINT", (x, y - .1, 3.2), (0, 0, 0), 190, (1, .72, .40), .22)
                q.visible_camera = q.visible_glossy = False
    CX, CY, CA = 2.05, 3.1, -.42
    car, who = _flyer(ctx, (CX, CY, 0), CA, 1.10, 0, "usa", 1 if lamp else 2, 0, False)
    M = sun._folk()
    for f in range(0, F + 2, 2):
        car.location = (CX, CY, .008 * math.sin(f / fps * 17))
        car.keyframe_insert("location", frame=f)
    if lamp:                                               # the bicycle sits up in the passenger's seat
        e, L = _bicycle(ctx, (-.34, -.34, 1.16), (0, .06, -1.15), 1.22, car)
        L.scale = (1.7, 1.7, 1.7)
        L.rotation_euler = (math.pi / 2, 0, 1.15)        # the lamp looks straight ahead
        q = st.light("SPOT", (0, 0, .05), (0, 0, 1), 900, (1, .82, .50), .08, .9, .6)
        q.parent, q.rotation_euler, q.location = L, (math.pi - .16, 0, 0), (0, 0, .08)
        beam, n, b = st.material("lampbeam")
        u = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeTexCoord").outputs["Object"]}).outputs[2]
        fc = n.math("SUBTRACT", 1, n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"])
        fade = n.math("MULTIPLY", n.add("ShaderNodeMapRange", {"Value": u, "From Min": 0, "From Max": 2.6, "To Min": .16, "To Max": 0}).outputs[0], n.math("POWER", fc, 1.6))
        n.link(n.add("ShaderNodeAddShader", {0: n.add("ShaderNodeBsdfTransparent").outputs[0], 1: n.add("ShaderNodeEmission", {"Color": (1, .80, .48, 1), "Strength": fade}).outputs[0]}).outputs[0], beam.node_tree.nodes["Material Output"].inputs["Surface"])
        o = st.lathe("beam", [(.07, 0), (.62, 2.6)], beam, 48, L)
        o.visible_shadow = False
        spots = [(-.55, 5.0, .9), (-1.5, 6.4, .8), (.2, 6.9, .4), (4.45, 3.6, -1.1), (4.55, 5.6, -.8), (3.6, 7.6, -.4), (1.5, 8.2, .1), (-2.2, 4.4, 1.1), (-.9, 8.4, .5), (2.7, 9.2, -.1), (4.3, 9.0, -.5), (-1.9, 9.4, .5)]
    else:
        spots = [(-1.8, 7.2, .7), (4.55, 5.2, -1.0), (4.4, 6.8, -.8), (-2.3, 5.0, .9), (.0, 9.0, .3), (3.3, 9.6, -.3)]
        # the policeman, hand up, cape and flat kepi
        navy, white, gold2 = st.surface("gendarme", (.008, .013, .034), (.024, .036, .080), (.7, .9), 3, .4, 24), st.surface("whiteglove", (.55, .55, .53), (.80, .80, .78), (.7, .9)), _mat("signgold")
        g, h = sun._man((.10, 1.15, 0), 1.95, navy, navy, M["skin"], navy, 1.13, ((1.60, .05), (.15, .3)), None)
        for o in list(g.children):
            if o.name.startswith("hat"):
                bpy.data.objects.remove(o, do_unlink=True)
        st.lathe("kepi", [(0, .16), (.132, .15), (.138, .13), (.146, 0), (0, 0)], navy, 28, g).location = (0, -.01, 1.79)
        st.lathe("kepiband", [(.147, 0), (.151, 0), (.149, .035), (.145, .035)], gold2, 28, g).location = (0, -.01, 1.785)
        st.lathe("visor", [(0, 0), (.125, -.02), (.13, -.028), (0, -.01)], _mat("bikeblack"), 24, g).location = (0, -.095, 1.80)
        st.lathe("cape", [(.10, 1.52), (.24, 1.42), (.34, 1.12), (.38, .92), (.36, .92), (.30, 1.15), (.10, 1.48)], navy, 34, g).scale = (1.05, .9, 1)
        for a in h:
            dr.ball("glove", .056, white, (0, 0, -.31), a, 1.25, 14)
        for i in range(4):
            st.tube("finger", [(-.036 + .024 * i, 0, -.34), (-.038 + .025 * i, 0, -.38), (-.040 + .026 * i, 0, -.42)], .0125, white, h[0])
        h[0].rotation_euler.x = -.95
        dr.ball("moustache", .034, M["beard"], (0, -.150, 1.668), g, .5, 14).scale = (1.7, .7, .45)
        for f in range(0, F + 3, 3):
            t = f / fps
            g.rotation_euler = (0, .02 * math.sin(t * 1.4), 1.95 + .05 * math.sin(t * .9))
            h[0].parent.rotation_euler = (-1.60 + .06 * math.sin(t * 2.2), .10, 0)
            g.keyframe_insert("rotation_euler", frame=f)
            h[0].parent.keyframe_insert("rotation_euler", frame=f)
        e, L = _bicycle(ctx, (3.9, 1.0, 0), (0, .05, .7), 1.0)
        g2, h2 = sun._man((4.35, 1.3, 0), -.9, M["coat"][1], M["pants"], M["skin"], M["hat"], 1.08, ((.75, .5), (.3, .5)), None)
    for i, (x, y, a) in enumerate(spots):
        if i % 4 == 2:
            g = gs._lady((x, y, 0), a, 1.02, ((.24, .05, .08), (.07, .14, .16), (.26, .20, .10))[i % 3])
        else:
            up = lamp and i % 3 != 1
            g, h = boston._crowdfolk(M, (x, y, 0), a, i, ((2.8, .15), (2.6, .2)) if up else ((.4, .8), (.3, .6)), 1.08)
        dr.swing(g, ctx, .10 if lamp else .06, 1.8 if lamp else .9, i, 2, base=a)
    if lamp:
        r2 = random.Random(5)
        for i in range(90):                                # paper streamers and confetti
            c = _mat("fl" + ("red", "white", "blue")[i % 3])
            o = st.box("confetti", (.055, .035, .002), (0, 0, 0), c, 0)
            x, y, z, v = r2.uniform(-4, 6), r2.uniform(-1, 11), r2.uniform(2.6, 9), r2.uniform(.45, .8)
            for f in range(0, F + 5, 5):
                t = f / fps
                o.location = (x + .15 * math.sin(t * 2 + i), y, z - v * t if z - v * t > .02 else .02)
                o.rotation_euler = (t * 3 + i, t * 2.2 + i, i)
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("rotation_euler", frame=f)
    st.light("AREA", (-3.6, -4.8, 4.8), (.8, 1.5, 1), 330, (1, .80, .56), 2.6).visible_glossy = False
    st.light("AREA", (4.8, -3.0, 6.0), (1.8, 3.4, .9), 480, (.56, .68, 1), 3).visible_glossy = False
    st.camera((-.5, -8.1, 2.2), (.20, 2, 2.75), ctx.move, ctx.amount, F, 29, (1.5, 2.2, 1.3), 7)
    st.grade(bloom=.50, threshold=1.0, exposure=.24)


ALL = (race_start, stuck_car, alaska_dogs, train_ride, paris_night)
DAY = ((1, .88, .70), (.66, .80, 1), .95)
GOLD = ((1, .80, .56), (.62, .76, 1), 1.0)
LANTERN = ((1, .80, .56), (.50, .64, 1), .9)
SETS = {
    "race_start": dict(hero=(1.7, 1.2, 1.6), at=(-1.10, -2.5, None), scale=.80, yaw=28, look=(1.7, 1.4, 1.8), outfit="none", act="amazed", cam=((-.5, -8.1, 2.2), (.20, 2, 2.80), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=DAY),
    "stuck_car": dict(hero=(1.7, 2.8, 1.5), at=(-1.10, -2.5, None), scale=.80, yaw=28, look=(1.6, 2.4, 1.6), outfit="none", act="brace", cam=((-.5, -8.1, 2.3), (.20, 2, 2.60), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=DAY),
    "alaska_dogs": dict(hero=(1.7, 2.8, 1.2), at=(-1.10, -2.5, None), scale=.80, yaw=28, look=(1.6, 2.0, 1.2), outfit="none", act="lean_in", cam=((-.5, -8.1, 2.3), (.20, 2, 2.75), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=DAY),
    "train_ride": dict(hero=(1.5, 3.8, 2.2), at=(-1.10, -2.5, None), scale=.80, yaw=28, look=(1.5, 3.8, 2.6), outfit="none", act="point", cam=((-.5, -8.1, 2.3), (.20, 2, 2.70), 29), calm=.35, front=dict(at=(-.85, -3.1, None), yaw=0), light=GOLD),
    "paris_night": dict(hero=(1.6, 2.4, 1.6), at=(-1.10, -2.5, 0), scale=.80, yaw=28, look=(1.4, 1.8, 1.8), outfit="none", act="amazed", cam=((-.5, -8.1, 2.2), (.20, 2, 2.75), 29), calm=.35, front=dict(at=(-.85, -3.1, 0), yaw=0), light=LANTERN),
}
