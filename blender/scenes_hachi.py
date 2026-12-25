"""Hachiko, the dog who kept waiting. Shibuya station in the 1920s and 30s, the platform as the train pulls in, a news stand that made him famous, his bronze statue in cherry blossom and the plinth it left empty, and the statue that brought the two back together."""
import math
import random

import bpy

import dressing as dr
import scenes_centralia as ce
import scenes_falls as fa
import scenes_ghost as gs
import scenes_hess as hs
import scenes_sky as sky
import scenes_sun as sun
import scenes_togo as tg
import scenes_wow as wow
import studio as st

TAU = math.tau
_get, _bump = fa._get, fa._bump
tg.COATS.setdefault("cream", (((.40, .30, .185), (.74, .60, .42)), ((.62, .56, .46), (.88, .83, .74))))


def _pal():
    return dict(
        plaster=_get("oldplaster", (.40, .36, .28), (.68, .63, .52), (.8, .95), 2.2, .3, 20), timber=_get("greentimber", (.020, .045, .034), (.060, .110, .085), (.45, .7), 3, .4, 14),
        tile=_get("rooftile", (.045, .048, .055), (.150, .155, .170), (.5, .8), 5, .5), dark=_get("insidedark", (.010, .010, .012), (.030, .028, .026), (.6, .9), 3, .1),
        stone=_get("plinthstone", (.17, .165, .155), (.40, .39, .37), (.75, .95), 3, .7, 16), brass=_get("oldbrass", (.30, .19, .06), (.62, .43, .16), (.2, .4), 5, .3, metallic=.9),
        wood=gs._wood("gatewood", (.100, .055, .028), (.280, .175, .095)), iron=_get("blackiron", (.012, .012, .014), (.045, .045, .050), (.4, .65), 6, .4, metallic=.5), lit=st.glow("warmpane", (1, .66, .30), 2.6))


def _hipparoof(x0, x1, y0, y1, z, h, over, P):
    """A tiled gable roof along x with round ridge tiles running down it."""
    yc, w = (y0 + y1) / 2, (y1 - y0) / 2 + over
    a, L = math.atan2(h, w), math.hypot(h, w)
    for s in (-1, 1):
        st.box("roof", (x1 - x0 + 2 * over, L, .08), ((x0 + x1) / 2, yc + s * w / 2, z + h / 2), P["tile"], .01, (-s * a, 0, 0))
    n = int((x1 - x0 + 2 * over) / .20)
    for i in range(n + 1):                                    # round tiles on the side we see
        x = x0 - over + .20 * i
        st.tube("tilerow", [(x, yc - w, z + .05), (x, yc - w / 2, z + h / 2 + .05), (x, yc, z + h + .05)], .042, P["tile"])
    st.tube("ridge", [(x0 - over, yc, z + h + .08), ((x0 + x1) / 2, yc, z + h + .08), (x1 + over, yc, z + h + .08)], .10, P["tile"])
    for x in (x0, x1):
        st.mesh_obj("gable", [(x, y0, z), (x, y1, z), (x, yc, z + h)], [(0, 1, 2)], P["plaster"], False)


def _clock(x, y, z, r, P, hour=5.4):
    e = st.empty("clock", (x, y, z))
    q = st.lathe("clockrim", [(0, 0), (r * 1.12, 0), (r * 1.12, .10), (r, .12), (r, .09), (0, .09)], P["brass"], 48, e)
    q.rotation_euler = (math.pi / 2, 0, 0)
    q = st.lathe("clockface", [(0, .10), (r * .99, .10)], st.glow("clockglow", (1, .90, .70), 1.3), 48, e)
    q.rotation_euler = (math.pi / 2, 0, 0)
    for i in range(12):
        a = TAU * i / 12
        st.box("hourmark", (.022, .01, r * .16), (r * .82 * math.sin(a), -.108, r * .82 * math.cos(a)), P["iron"], 0, (0, a, 0), e)
    for a, L, w in ((TAU * hour / 12, .50, .035), (TAU * (hour % 1), .76, .022)):
        st.box("hand", (w, .01, r * L), (r * L / 2 * math.sin(a), -.118, r * L / 2 * math.cos(a)), P["iron"], 0, (0, a, 0), e)


def _station(P, y=6.0):
    """The wooden station: plaster walls, green timber, tiled roofs, a clock gable and a lit hall with ticket gates."""
    X = .9
    st.box("stationwall", (3.1, .3, 4.2), (X - 4.05, y, 2.1), P["plaster"], 0)
    st.box("stationwall", (3.1, .3, 4.2), (X + 4.05, y, 2.1), P["plaster"], 0)
    st.box("stationwall", (5.2, .3, 1.55), (X, y, 3.45), P["plaster"], 0)
    st.box("hallback", (6, .2, 3), (X, y + 3.4, 1.5), _get("hallwarm", (.30, .20, .10), (.50, .36, .20), (.7, .9), 2, .2), 0)
    st.box("hallfloor", (6, 3.4, .06), (X, y + 1.7, .04), P["stone"], 0)
    for s in (-1, 1):
        st.box("hallside", (.2, 3.4, 3), (X + s * 2.7, y + 1.7, 1.5), P["plaster"], 0)
    for x in (-5.4, -4.0, -2.55, 2.55, 4.0, 5.4):             # half timbering
        st.box("post", (.16, .10, 4.2), (X + x, y - .19, 2.1), P["timber"], .01)
    for z in (.10, 2.72, 4.12):
        for s in (-1, 1):
            st.box("rail", (3.1, .10, .15), (X + s * 4.05, y - .19, z), P["timber"], .01)
    st.box("rail", (5.2, .10, .15), (X, y - .19, 4.12), P["timber"], .01)
    for x in (-4.72, -3.28, 3.28, 4.72, -1.7, 0, 1.7):        # sash windows
        for z, h in (((1.65, 1.15), (3.42, .85)) if abs(x) > 2 else ((3.42, .85),)):
            st.box("pane", (.78, .04, h), (X + x, y - .17, z), P["lit"], 0)
            for q in (-.41, 0, .41):
                st.box("mullion", (.05 if q else .035, .07, h + .08), (X + x + q, y - .20, z), P["timber"], 0)
            for q in (-.5, 0, .5):
                st.box("mullion", (.86, .07, .06 if q else .035), (X + x, y - .20, z + q * h), P["timber"], 0)
    _hipparoof(X - 5.6, X + 5.6, y - .1, y + 4.2, 4.25, 1.5, .5, P)
    # clock gable
    w = 1.55
    st.mesh_obj("clockgable", [(X - w, y - .62, 4.0), (X + w, y - .62, 4.0), (X + w, y - .62, 4.9), (X, y - .62, 6.35), (X - w, y - .62, 4.9), (X - w, y + 1.6, 4.0), (X + w, y + 1.6, 4.0), (X + w, y + 1.6, 4.9), (X - w, y + 1.6, 4.9)], [(0, 1, 2, 3, 4), (0, 4, 8, 5), (1, 6, 7, 2), (0, 5, 6, 1)], P["plaster"], False)
    a, L = math.atan2(1.45, w), math.hypot(1.45, w) + .32
    for s in (-1, 1):
        st.box("gableroof", (L, 2.7, .09), (X + s * (w / 2 + .10), y + .45, 5.61), P["tile"], .01, (0, s * a, 0))
        st.box("bargeboard", (L, .07, .17), (X + s * (w / 2 + .10), y - .72, 5.53), P["timber"], .01, (0, s * a, 0))
    _clock(X, y - .64, 5.12, .46, P)
    # canopy, sign, gates
    st.box("canopy", (5.7, 1.9, .10), (X, y - 1.0, 2.86), P["tile"], .02, (.09, 0, 0))
    st.box("canopyedge", (5.7, .08, .20), (X, y - 1.95, 2.76), P["timber"], .01)
    for x in (-2.7, -.95, .95, 2.7):
        st.box("canopypost", (.13, .13, 2.75), (X + x, y - 1.85, 1.38), P["timber"], .01)
        st.box("postfoot", (.22, .22, .22), (X + x, y - 1.85, .11), P["stone"], .02)
        for s in (-1, 1):
            st.tube("brace", [(X + x, y - 1.85, 2.2), (X + x + s * .2, y - 1.85, 2.5), (X + x + s * .42, y - 1.85, 2.7)], .035, P["timber"])
    st.box("signboard", (2.7, .08, .50), (X, y - 2.02, 3.12), _get("signwhite", (.52, .50, .44), (.76, .74, .66), (.5, .7), 3, .1), .02)
    wow._text("SHIBUYA", .36, P["iron"], (X, y - 2.07, 3.12), extrude=.004)
    for i in range(5):
        x = X - 1.8 + .9 * i
        st.box("gatebox", (.16, .95, .95), (x, y + .6, .5), P["wood"], .02)
        st.tube("gaterail", [(x, y + .1, 1.0), (x, y + .6, 1.02), (x, y + 1.1, 1.0)], .035, P["brass"])
    q = st.light("AREA", (X, y + 1.2, 2.7), (X, y + 1.0, 0), 190, (1, .72, .40), 2.6)
    q.visible_camera = q.visible_glossy = False
    for x in (-1.85, 0, 1.85):                                # globes under the canopy
        st.tube("lampcord", [(X + x, y - 1.2, 2.85), (X + x, y - 1.2, 2.72), (X + x, y - 1.2, 2.62)], .012, P["iron"])
        dr.ball("globe", .13, st.glow("globe", (1, .78, .46), 7), (X + x, y - 1.2, 2.50), None, 1, 18)
        q = st.light("POINT", (X + x, y - 1.35, 2.3), (0, 0, 0), 46, (1, .72, .40), .15)
        q.visible_camera = q.visible_glossy = False


def _suit(loc, yaw, i, k=1.0, arms=((.15, .2), (.15, .2)), hat=True):
    M = sun._folk()
    cols = (((.030, .032, .040), (.095, .100, .120)), ((.075, .055, .038), (.190, .145, .105)), ((.050, .056, .050), (.150, .160, .140)), ((.018, .020, .030), (.060, .066, .090)))
    c = _get("woolsuit%d" % (i % 4), *cols[i % 4], (.8, .95), 5, .5, 30)
    g, hh = sun._man(loc, yaw, c, c, M["skin"], _get("feltgrey%d" % (i % 2), *(((.045, .042, .040), (.130, .120, .112)), ((.090, .070, .048), (.230, .185, .130)))[i % 2], (.85, .97), 5, .3), k, arms)
    if not hat:
        for o in list(g.children):
            if o.name.startswith("hat"):
                bpy.data.objects.remove(o)
        dr.ball("hair", .130, _get("blackhair", (.006, .006, .008), (.028, .026, .030), (.4, .7), 7, .5), (0, .018, 1.755), g, .95, 20)
    return g


def _kimono(loc, yaw, i, k=1.0, arms=((.35, .8), (.35, .8))):
    """A woman in kimono, wide sash and wooden sandals, hair up."""
    M = sun._folk()
    cols = (((.100, .030, .060), (.300, .110, .170)), ((.030, .060, .100), (.105, .180, .270)), ((.170, .110, .045), (.420, .300, .150)), ((.060, .085, .060), (.200, .260, .190)))
    c, o_ = _get("kimono%d" % (i % 4), *cols[i % 4], (.6, .85), 5, .4), _get("obi%d" % (i % 3), *(((.36, .24, .08), (.66, .50, .22)), ((.30, .05, .04), (.55, .13, .10)), ((.34, .34, .38), (.62, .62, .66)))[i % 3], (.4, .7), 6, .3)
    g = st.empty("lady", loc)
    g.rotation_euler, g.scale = (0, 0, yaw), (k,) * 3
    st.lathe("robe", [(.17, .06), (.185, .30), (.215, .72), (.20, 1.0), (.205, 1.22), (.185, 1.36), (.085, 1.46), (0, 1.46)], c, 30, g).scale = (1.05, .85, 1)
    st.lathe("obi", [(.19, .90), (.218, .91), (.222, 1.03), (.216, 1.16), (.19, 1.17)], o_, 30, g).scale = (1.05, .87, 1)
    st.box("obiknot", (.24, .10, .22), (0, .20, 1.06), o_, .04, parent=g)
    st.tube("neck", [(0, 0, 1.42), (0, -.01, 1.50), (0, -.01, 1.56)], .048, M["skin"], g)
    dr.ball("head", .112, M["skin"], (0, -.015, 1.65), g, 1.15, 20)
    h = _get("blackhair", (.006, .006, .008), (.028, .026, .030), (.4, .7), 7, .5)
    dr.ball("hair", .124, h, (0, .018, 1.68), g, .98, 20)
    dr.ball("bun", .070, h, (0, .085, 1.79), g, .9, 16)
    for s, (fwd, bend) in zip((-1, 1), arms):
        a = st.empty("shoulder", (s * .19, 0, 1.36), g)
        a.rotation_euler = (-fwd, -s * .12, 0)
        st.tube("sleeve", [(0, 0, .02), (0, 0, -.13), (0, 0, -.28)], .066, c, a)
        e = st.empty("elbow", (0, 0, -.27), a)
        e.rotation_euler = (-bend, 0, -s * .3)
        st.tube("fore", [(0, 0, .02), (0, 0, -.10), (0, 0, -.22)], .062, c, e)
        st.box("longsleeve", (.045, .20, .34), (0, .10, -.12), c, .02, parent=e)
        dr.ball("hand", .040, M["skin"], (0, 0, -.27), e, 1.1, 12)
    for s in (-1, 1):
        st.box("geta", (.09, .24, .05), (s * .09, -.03, .03), _get("getawood", (.24, .15, .08), (.50, .35, .20), (.6, .8), 5, .3), .01, parent=g)
    return g


def _hachi(ctx, loc, yaw, k=1.0, pose="sit", seed=1, collar=True):
    g, H = tg._dog(ctx, loc, yaw, k, "cream", seed, pose, False)[:2]
    nk, t_ = H.parent, H.parent.parent
    H.scale = (1.20, 1.10, 1.14)                               # an Akita: broad head, thick ruff, deep chest
    fur, pale = bpy.data.objects["sd_cream_body"].data.materials[0], bpy.data.objects["sd_cream_belly"].data.materials[0]
    dr.ball("ruff", .128, fur, (0, -.025, .055), nk, 1.15, 28)
    dr.ball("chest", .125, pale, (0, -.24, -.035), t_, 1.25, 28)
    if collar:
        o = st.lathe("collar", [(.125, -.018), (.138, -.014), (.138, .014), (.125, .018)], _get("redleather", (.20, .018, .014), (.42, .050, .036), (.4, .6), 4, .3), 30, nk)
        o.location, o.rotation_euler = (0, -.055, .100), (.55, 0, 0)
    return g, H


def _plaza(ctx, snow=False):
    h = lambda x, y: (.020 * st.fbm(x, y, 1.4, 6, 3) + (.05 * st.fbm(x, y, .7, 5, 6) + .06 if snow else 0)) * (1 - _bump(x, y, -1.1, -2.5, 1.3))
    m = ce._snowmat() if snow else _get("plazaearth", (.085, .068, .050), (.230, .190, .145), (.55, .95), 1.3, .5, 26)
    st.terrain("plaza", 34, 320, h, m, (0, 6))
    return h


def hachi_station(ctx):
    """Outside Shibuya station. show=meet: a warm autumn evening in 1924, the professor comes out to his cream dog. show=wait: dusk a year later, people hurry past and the dog sits alone watching the gate. show=snow: a winter night years on, still there."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1925)
    show = ctx.p.get("show", "wait")
    P = _pal()
    if show == "snow":
        st.world_color((.020, .028, .055), 1.0)
    elif show == "meet":
        sky._daysky((.115, .190, .360), (1.0, .60, .34), .95, .5)
    else:
        sky._daysky((.035, .060, .145), (.50, .30, .32), .65, .5)
    h = _plaza(ctx, show == "snow")
    _station(P)
    if show == "snow":
        sn = ce._snowmat()
        st.box("roofsnow", (12.0, 3.0, .15), (.9, 7.0, 5.05), sn, .05, (math.atan2(1.5, 2.65), 0, 0))
        st.box("canopysnow", (5.8, 1.95, .16), (.9, 5.0, 2.98), sn, .06, (.09, 0, 0))
        a = math.atan2(1.45, 1.55)
        for s in (-1, 1):
            st.box("gablesnow", (2.3, 2.7, .13), (.9 + s * .90, 6.4, 5.70), sn, .05, (0, s * a, 0))
    for x, y in ((-3.6, 3.0), (4.9, 2.4)):                    # street lamps
        st.lathe("lamppost", [(.17, 0), (.15, .12), (.07, .25), (.05, .5), (.045, 3.0), (.09, 3.05), (.09, 3.12), (0, 3.14)], P["iron"], 20).location = (x, y, h(x, y))
        dr.ball("lampglobe", .20, st.glow("streetglobe", (1, .80, .50), 6), (x, y, 3.34), None, 1.1, 20)
        q = st.light("POINT", (x, y - .1, 3.2), (0, 0, 0), 130, (1, .74, .44), .2)
        q.visible_camera = q.visible_glossy = False
    if show == "meet":
        g, H = _hachi(ctx, (1.0, .95, h(1, .95)), 2.62, 1.35, "stand", 1)
        dr.swing(g, ctx, .07, 5.0, 0, 2)
        p = _suit((1.62, 2.02, h(1.6, 2)), .50, 1, 1.12, ((.95, .45), (.10, .5)))
        p.rotation_euler.x = .22
        dr.swing(p, ctx, .04, 1.2, 0, 2)
        st.box("briefcase", (.12, .46, .32), (1.98, 1.95, .62), _get("caseleather", (.055, .026, .012), (.160, .085, .045), (.35, .6), 4, .4, 20), .03, (0, 0, .5))
    elif show == "wait":
        g, H = _hachi(ctx, (1.15, .70, h(1.15, .7)), 2.35, 1.42, "sit", 2)
        dr.swing(H, ctx, .16, .7, 1, 2)
    else:
        st.box("mat", (.95, .8, .05), (1.15, .75, h(1.15, .75) + .03), _get("strawmat", (.26, .19, .085), (.54, .43, .23), (.85, .97), 6, .6), .02)
        g, H = _hachi(ctx, (1.15, .70, h(1.15, .7) + .04), 2.35, 1.42, "sit", 2)
        dr.swing(H, ctx, .10, .5, 1, 2)
        for x, y, z, s in ((0, .16, .50, .10), (.02, .05, .62, .085), (0, -.12, .93, .055)):
            dr.ball("backsnow", s, ce._snowmat(), (x, y + .02, z), g, .35, 14)
    folk = [(-1.9, 4.2, .5, 0), (3.2, 3.6, -.7, 1), (4.0, 4.5, 2.4, 2), (-.2, 5.1, 3.0, 3), (2.4, 5.4, .2, 0), (-2.9, 3.4, 2.2, 1), (3.5, 3.1, 2.1, 2)][:7 if show != "snow" else 2]
    for i, (x, y, yaw, c) in enumerate(folk):
        z = h(x, y)
        p = _kimono((x, y, z), yaw, i, 1.06) if i % 2 else _suit((x, y, z), yaw, c, 1.08, ((.2, .4), (.5, .9)))
        dr.swing(p, ctx, .05, .7 + .1 * i, i, 2)
        if show == "snow":                                    # paper umbrellas
            st.lathe("umbrella", [(0, .26), (.30, .17), (.58, 0), (.56, 0), (.30, .14), (0, .22)], _get("oilpaper%d" % i, *(((.36, .07, .045), (.62, .16, .10)), ((.10, .14, .26), (.22, .28, .44)))[i % 2], (.5, .7), 3, .3), 18, p).location = (.1, -.12, 1.92)
            st.tube("handle", [(.1, -.12, 1.05), (.1, -.12, 1.6), (.1, -.12, 2.2)], .012, P["wood"], p)
    leafs = [dr.hide(ce._leafclump("fallleaf%d" % i, *c, 1, .001)) for i, c in enumerate((((.42, .16, .02), (.78, .36, .06)), ((.34, .06, .02), (.62, .15, .05))))]
    if show != "snow":
        for i in range(120):
            x, y = r.uniform(-5, 6), r.uniform(-3.4, 5)
            dr.copy(leafs[i % 2], (x, y, h(x, y) + .02), (r.uniform(-.3, .3), r.uniform(-.3, .3), r.uniform(0, 6)), r.uniform(.7, 1.4))
    else:
        hs._flakes(ctx, r, 130)
    warm = show == "meet"
    st.light("SUN", (-6, -4, 5), (1, 4, 1), 1.7 if warm else .35, (1, .74, .48) if warm else (.55, .68, 1), .06)
    st.light("AREA", (-3.4, -4.8, 4.6), (.2, .2, .8), 210 if warm else 150, (1, .88, .74) if warm else (.92, .90, 1), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -4.0, 5.0), (1.4, 1.2, .8), 170, (.60, .70, 1) if not warm else (1, .80, .62), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.35, 1.7, 2.55), ctx.move, ctx.amount, F, 28, (1.2, 1.6, 1.2), 7)
    st.grade((.060, .075, .150) if show == "snow" else (.80, .55, .40) if warm else (.22, .17, .24), 14, 60, .20, .7, 1.0, .10)


def hachi_train(ctx):
    """The platform at Shibuya: a brown 1920s electric train slides in and stops, lit windows full of people, while the cream dog watches from behind the ticket barrier."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(9)
    P = _pal()
    sky._daysky((.050, .085, .190), (.70, .42, .36), .75, .5)
    h = _plaza(ctx)
    st.box("platform", (34, 2.6, .55), (1, 5.0, .28), P["stone"], .03)
    st.box("platformedge", (34, .22, .02), (1, 6.15, .565), _get("edgewhite", (.46, .44, .38), (.70, .68, .60), (.7, .9), 5, .3), 0)
    car = st.empty("traincar", (0, 0, 0))
    brown, trim, roof = _get("trainbrown", (.060, .026, .014), (.150, .072, .040), (.25, .45), 2, .2), _get("traintrim", (.030, .013, .008), (.080, .038, .022), (.3, .5), 3, .2), _get("trainroof", (.060, .062, .066), (.170, .172, .180), (.6, .85), 4, .3)
    for c in range(2):
        X = c * 11.4
        st.box("carlower", (11, .12, 1.15), (X, 6.5, 1.15), brown, .02, parent=car)
        st.box("carupper", (11, .12, .42), (X, 6.5, 2.92), brown, .02, parent=car)
        st.box("carback", (11, .1, 2.6), (X, 8.9, 1.9), _get("hallwarm", (.30, .20, .10), (.50, .36, .20), (.7, .9), 2, .2), 0, parent=car)
        st.box("carfloor", (11, 2.4, .1), (X, 7.7, .62), trim, 0, parent=car)
        st.box("belt", (11, .16, .07), (X, 6.5, 1.75), trim, .01, parent=car)
        st.box("belt", (11, .16, .06), (X, 6.5, 2.70), trim, .01, parent=car)
        o = st.lathe("carroof", [(1.35, -5.6), (1.35, 5.6)], roof, 48, car)
        o.location, o.rotation_euler, o.scale = (X, 7.75, 2.98), (0, math.pi / 2, 0), (.42, 1, 1)
        for s in (-1, 1):
            st.box("carend", (.12, 2.4, 2.8), (X + s * 5.5, 7.7, 1.9), brown, .02, parent=car)
        for i in range(12):
            x = X - 5.1 + .93 * i
            st.box("winpost", (.13, .12, 1.0), (x - .46, 6.5, 2.22), brown, .01, parent=car)
            st.box("winbar", (.80, .05, .03), (x, 6.5, 2.38), trim, 0, parent=car)
            if i in (2, 6, 10):
                st.box("cardoor", (.80, .05, 2.05), (x, 6.42, 1.62), trim, .02, parent=car)
                st.box("doorglass", (.52, .02, .72), (x, 6.385, 2.18), P["lit"], 0, parent=car)
                st.tube("doorhandle", [(x + .30, 6.36, 1.45), (x + .30, 6.35, 1.55), (x + .30, 6.36, 1.65)], .014, P["brass"], car)
            else:
                p = _kimono((x + r.uniform(-.1, .1), 7.15, .62), r.uniform(-.6, .6), i, 1.02) if i % 2 else _suit((x + r.uniform(-.1, .1), 7.15, .62), r.uniform(-.8, .8), i // 2, 1.02)
                p.parent = car
        for x in (-3.6, -.2, 3.4):
            dr.ball("carlamp", .10, st.glow("globe", (1, .78, .46), 7), (X + x, 7.6, 2.85), car, 1, 14)
            q = st.light("POINT", (X + x, 7.3, 2.65), (0, 0, 0), 190, (1, .74, .42), .15)
            q.parent, q.visible_camera, q.visible_glossy = car, False, False
        for x in (-4.0, 4.0):
            for d in (-.75, .75):
                w = st.lathe("trainwheel", [(0, 0), (.36, 0), (.40, .03), (.40, .10), (0, .10)], P["iron"], 30, car)
                w.location, w.rotation_euler = (X + x + d, 6.55, .15), (math.pi / 2, 0, 0)
    for f in range(0, F + 3, 3):                              # rolls in and eases to a stop
        u = min(1, f / fps / 2.6)
        car.location = (-1.0 + 5.5 * (1 - u) ** 2.4, 0, 0)
        car.keyframe_insert("location", frame=f)
    # canopy over the platform
    for x in (-4.6, -1.3, 2.9, 6.6):
        st.box("canopypost", (.15, .15, 3.4), (x, 4.6, 2.2), P["timber"], .01)
        for s in (-1, 1):
            st.tube("brace", [(x, 4.6, 2.9), (x + s * .3, 4.6, 3.35), (x + s * .75, 4.6, 3.7)], .045, P["timber"])
    st.box("canopyroof", (34, 3.6, .10), (1, 4.7, 3.95), P["wood"], 0, (.06, 0, 0))
    st.box("valance", (34, .06, .32), (1, 2.95, 3.82), P["timber"], .01)
    for i in range(64):
        st.mesh_obj("scallop", [(-7.6 + .28 * i, 2.915, 3.67), (-7.32 + .28 * i, 2.915, 3.67), (-7.46 + .28 * i, 2.915, 3.50)], [(0, 1, 2)], P["timber"], False)
    for x in (-2.9, .8, 4.7):
        st.tube("lampcord", [(x, 3.7, 3.9), (x, 3.7, 3.6), (x, 3.7, 3.35)], .012, P["iron"])
        st.lathe("lampshade", [(.04, .16), (.12, .13), (.30, 0), (.28, 0), (.10, .10)], P["timber"], 26).location = (x, 3.7, 3.22)
        dr.ball("globe", .10, st.glow("globe", (1, .78, .46), 7), (x, 3.7, 3.20), None, 1, 16)
        q = st.light("POINT", (x, 3.6, 3.0), (0, 0, 0), 85, (1, .74, .42), .15)
        q.visible_camera = q.visible_glossy = False
    st.box("nameboard", (1.7, .08, .52), (.9, 2.88, 3.12), _get("signwhite", (.52, .50, .44), (.76, .74, .66), (.5, .7), 3, .1), .02)
    wow._text("SHIBUYA", .27, P["iron"], (.9, 2.83, 3.12), extrude=.004)
    for x in (.3, 1.5):
        st.tube("signchain", [(x, 2.9, 3.38), (x, 2.9, 3.6), (x, 2.9, 3.85)], .010, P["iron"])
    # barrier with an open gate
    for i in range(46):
        x = -5.6 + .27 * i
        if .55 < x < 1.75:
            continue
        st.box("picket", (.07, .05, 1.0), (x, 2.7, .52), P["wood"], .008)
    for x0, x1 in ((-5.7, .55), (1.75, 6.9)):
        for z in (.30, .92):
            st.box("fencerail", (x1 - x0, .06, .08), ((x0 + x1) / 2, 2.75, z), P["wood"], .008)
    for x in (.55, 1.75):
        st.box("gatepost", (.16, .16, 1.35), (x, 2.7, .68), P["wood"], .015)
        st.box("gatecap", (.22, .22, .06), (x, 2.7, 1.38), P["wood"], .015)
    for i, (x, y, yaw) in enumerate(((-1.6, 4.6, -.4), (2.4, 4.9, .3), (3.4, 4.4, 2.6), (4.6, 5.0, 0), (-.6, 5.1, .9))):
        p = _suit((x, y, .56), yaw, i, 1.05) if i % 2 == 0 else _kimono((x, y, .56), yaw, i, 1.03)
        dr.swing(p, ctx, .06, .8 + .1 * i, i, 2)
    g, H = _hachi(ctx, (1.15, 1.25, h(1.15, 1.25)), 2.55, 1.42, "sit", 2)
    dr.swing(H, ctx, .20, .8, 1, 2)
    st.light("AREA", (-3.4, -4.8, 4.6), (.2, .2, .8), 200, (1, .90, .80), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -4.0, 5.0), (1.3, 1.3, .8), 190, (.66, .74, 1), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.35, 1.7, 2.45), ctx.move, ctx.amount, F, 28, (1.2, 1.6, 1.2), 7)
    st.grade((.34, .24, .28), 14, 60, .16, .7, 1.0, .12)


def _frontpage(ctx, parent, w, h, seed, P, dogpic=True):
    """A newspaper front page: headline, columns of print and a picture of the dog."""
    r = random.Random(seed)
    paper, ink, grey = _get("newsprint", (.52, .48, .38), (.74, .70, .59), (.85, .97), 4, .2), _get("printink", (.012, .012, .014), (.040, .038, .040), (.7, .9), 5, .1), _get("printgrey", (.150, .145, .135), (.270, .260, .240), (.8, .95), 6, .1)
    st.box("sheet", (w, .012, h), (0, 0, 0), paper, 0, parent=parent)
    v, f = [], []

    def bar(x, z, a, b):
        k = len(v)
        v.extend([(x, -.010, z), (x + a, -.010, z), (x + a, -.010, z - b), (x, -.010, z - b)])
        f.append((k, k + 1, k + 2, k + 3))
    wow._text("HACHIKO", h * .135, ink, (0, -.012, h * .395), parent=parent, extrude=.0006)
    bar(-w * .45, h * .300, w * .90, h * .008)
    bar(-w * .45, h * .478, w * .90, h * .006)
    px, pz, pw, ph = w * .11, h * .02, w * .64, h * .46
    cols = 6
    cw = w * .90 / cols
    for c in range(cols):
        z = h * .272
        while z > -h * .46:
            x = -w * .45 + c * cw
            if not (dogpic and x + cw > px - pw / 2 and pz - ph / 2 - h * .02 < z < pz + ph / 2 + h * .02):
                bar(x + cw * .08, z, cw * .84 * (1 if r.random() < .86 else r.uniform(.3, .8)), h * .0085)
            z -= h * .019
    st.mesh_obj("print", v, f, ink, False, parent)
    if dogpic:
        st.box("photo", (pw, .004, ph), (px, -.008, pz), grey, 0, parent=parent)
        q = st.empty("photodog", (px - pw * .03, -.016, pz - ph * .46), parent)
        g, _ = tg._dog(ctx, (0, 0, 0), 0, ph * .92, "cream", 3, "sit", False, still=True)[:2]
        s = st.empty("squash", (0, 0, 0), q)
        s.scale = (1, .05, 1)
        g.parent, g.rotation_euler = s, (0, 0, -1.15)


def hachi_news(ctx):
    """An evening news stand in 1932: a big front page with the dog's picture, papers clipped along strings, stacks on the counter, a lantern, and people stopping to read."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1932)
    P = _pal()
    sky._daysky((.030, .052, .130), (.42, .26, .30), .6, .5)
    h = _plaza(ctx)
    wood = P["wood"]
    for i in range(7):                                        # street of shops behind
        x, H_ = -8.6 + 3.0 * i, 3.4 + .7 * ((i * 3) % 3)
        st.box("shop", (2.9, .3, H_), (x, 8.6, H_ / 2), P["plaster"] if i % 2 else wood, 0)
        st.box("shoproof", (3.2, 1.3, .10), (x, 8.1, 2.55), P["tile"], .02, (.28, 0, 0))
        st.box("shoproof", (3.2, 1.6, .12), (x, 8.4, H_ + .2), P["tile"], .02, (.40, 0, 0))
        for q in (-.72, .72):
            st.box("shopscreen", (1.2, .04, 1.7), (x + q, 8.42, 1.1), P["lit"], 0)
            for j in range(5):
                st.box("lattice", (.035, .06, 1.7), (x + q - .5 + .25 * j, 8.39, 1.1), wood, 0)
            for j in range(4):
                st.box("lattice", (1.2, .06, .03), (x + q, 8.39, .45 + .45 * j), wood, 0)
        st.box("upwin", (1.0, .04, .7), (x, 8.42, H_ - .65), P["lit"], 0)
        for j in range(5):
            st.box("lattice", (.03, .06, .7), (x - .4 + .2 * j, 8.39, H_ - .65), wood, 0)
        c = st.lathe("lantern", [(.10, .30), (.17, .24), (.20, 0), (.17, -.24), (.10, -.30)], st.glow("paperlantern", (1, .34, .14), 2.4), 22)
        c.location = (x + 1.4, 7.4, 2.15)
        q = st.light("POINT", (x + 1.4, 7.1, 2.1), (0, 0, 0), 34, (1, .48, .22), .2)
        q.visible_camera = q.visible_glossy = False
    # the stand
    X, Y = 1.75, 3.1
    st.box("counter", (3.3, .9, .95), (X, Y, .48), wood, .02)
    st.box("countertop", (3.5, 1.05, .07), (X, Y, .98), wood, .02)
    for i in range(12):
        st.box("slat", (.05, .03, .88), (X - 1.5 + .275 * i, Y - .47, .47), P["timber"], .01)
    for s in (-1, 1):
        for y in (-.4, .9):
            st.box("standpost", (.12, .12, 3.4), (X + s * 1.65, Y + y, 1.7), wood, .01)
    st.box("standback", (3.3, .08, 2.4), (X, Y + .95, 2.1), wood, 0)
    n = 14
    for i in range(n):                                        # striped awning
        c = _get("awningred", (.26, .028, .020), (.50, .070, .048), (.7, .9), 3, .4) if i % 2 else _get("awningcream", (.48, .43, .33), (.74, .69, .56), (.7, .9), 3, .4)
        x0, x1 = X - 1.9 + 3.8 * i / n, X - 1.9 + 3.8 * (i + 1) / n
        st.mesh_obj("awning", [(x0, Y + 1.0, 3.62), (x1, Y + 1.0, 3.62), (x1, Y - .95, 3.12), (x0, Y - .95, 3.12), (x1, Y - .97, 2.90), (x0, Y - .97, 2.90)], [(0, 1, 2, 3), (3, 2, 4, 5)], c, False)
    # the big page
    e = st.empty("bigpage", (X + .05, Y - .50, 2.06))
    e.rotation_euler = (-.06, 0, 0)
    st.box("pageboard", (1.86, .05, 2.06), (0, .035, -.02), P["dark"], .02, parent=e)
    _frontpage(ctx, e, 1.72, 1.92, 1, P)
    for s in (-1, 1):
        for k in range(3):                                    # smaller ones clipped at the sides
            q = st.empty("clip", (X + s * 1.32, Y - .52 + .04 * k, 2.62 - .62 * k))
            q.rotation_euler = (-.04, r.uniform(-.05, .05), 0)
            _frontpage(ctx, q, .50, .58, 5 + k, P, False)
            dr.swing(q, ctx, .035, .9, k + s, 0)
    for i in range(5):
        x = X - 1.35 + .68 * i
        for j in range(9 + (i * 5) % 6):
            st.box("stack", (.46, .34, .018), (x + r.uniform(-.012, .012), Y - .12 + r.uniform(-.012, .012), 1.03 + .020 * j), _get("newsprint", (.52, .48, .38), (.74, .70, .59), (.85, .97), 4, .2), 0, (0, 0, r.uniform(-.05, .05)))
        st.tube("twine", [(x, Y - .31, 1.02), (x, Y - .31, 1.12), (x, Y - .30, 1.22)], .006, wood)
    for x in (X - 1.72, X + 1.72):
        st.lathe("lantern", [(.09, .27), (.16, .20), (.19, 0), (.16, -.20), (.09, -.27)], st.glow("whitelantern", (1, .74, .42), 3.0), 24).location = (x, Y - 1.05, 2.62)
        q = st.light("POINT", (x, Y - 1.4, 2.4), (0, 0, 0), 60, (1, .70, .38), .2)
        q.visible_camera = q.visible_glossy = False
    q = st.light("AREA", (X, Y - 1.6, 3.3), (X, Y - .4, 1.9), 60, (1, .82, .56), 1.6)
    q.visible_camera = q.visible_glossy = False
    # readers
    for i, (x, y, yaw) in enumerate(((3.55, 1.55, -.55), (-.55, 3.3, .35), (-2.2, 5.0, -.4), (4.7, 3.4, .5))):
        k = 1.08 if i else 1.05
        p = _kimono((x, y, h(x, y)), yaw, i + 1, k, ((1.0, .9), (1.0, .9))) if i % 2 else _suit((x, y, h(x, y)), yaw, i, k, ((.85, 1.0), (.85, 1.0)))
        q = st.empty("readpage", (0, -.50, 1.32), p)
        q.rotation_euler = (.5, 0, 0)
        for s in (-1, 1):
            w = st.empty("half", (s * .155, -.03, 0), q)
            w.rotation_euler = (0, 0, s * .28)
            _frontpage(ctx, w, .32, .46, i + 3 + s, P, False)
        dr.swing(p, ctx, .04, .7, i, 2)
    st.light("AREA", (-3.4, -4.8, 4.6), (.2, .2, .8), 180, (1, .90, .80), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -4.0, 5.0), (1.5, 1.6, 1.2), 130, (.66, .74, 1), 3).visible_glossy = False
    st.camera((-.5, -7.8, 2.2), (.55, 1.7, 2.20), ctx.move, ctx.amount, F, 30, (X, Y - .5, 1.9), 7)
    st.grade((.20, .16, .25), 12, 50, .20, .7, 1.0, .10)


def _petals(ctx, r, n, col=((.72, .40, .46), (.94, .70, .74)), top=6.4, name="petal"):
    leaf = dr.hide(ce._leafclump(name, *col, 1, .001))
    for i in range(n):
        x, y, ph, sp = r.uniform(-4.5, 6), r.uniform(-3, 6), r.random(), r.uniform(.06, .11)
        o = dr.copy(leaf, (0, 0, 0), (0, 0, 0), r.uniform(.45, .8))
        for f in range(0, ctx.frames + 3, 3):
            u = (f / ctx.fps * sp + ph) % 1
            o.location = (x + .7 * math.sin(u * 9 + i) + .8 * u, y, top - (top - .05) * u)
            o.rotation_euler = (u * 22 + i, u * 15, i)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)


def _bronze():
    return _get("statuebronze", (.052, .036, .020), (.185, .125, .062), (.24, .46), 2.4, .5, 14, metallic=.75)


def _plinth(P, x, y, z):
    for w, d, h0, hh in ((2.0, 1.8, 0, .22), (1.65, 1.45, .22, .20), (1.15, 1.0, .42, 1.05), (1.32, 1.16, 1.47, .13)):
        st.box("plinth", (w, d, hh), (x, y, z + h0 + hh / 2), P["stone"], .025)
    st.box("plaque", (.74, .03, .36), (x, y - .51, z + .98), P["brass"], .01)
    wow._text("HACHIKO", .115, P["iron"], (x, y - .53, z + .98), extrude=.003)
    return z + 1.60


def hachi_statue(ctx):
    """In front of the station. show=unveil: April 1934, cherry blossom, bunting and a crowd round a new bronze statue, with the real dog sitting at its foot. show=empty: a grey wartime evening, only the bare plinth is left. show=new: the statue back, and people meeting beside it."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(1934)
    show = ctx.p.get("show", "unveil")
    P = _pal()
    sad = show == "empty"
    if sad:
        sky._daysky((.060, .068, .085), (.26, .26, .29), .65, 1.0)
    else:
        sky._daysky((.110, .230, .480), (.96, .86, .86), 1.0, .5)
    h = _plaza(ctx)
    _station(P, 8.6)
    X, Y = 1.55, 2.5
    top = _plinth(P, X, Y, h(X, Y))
    if not sad:
        tg._dog(ctx, (X, Y + .02, top), -.42, 1.62, "bronze", 1, "sit", False, mats=_bronze(), still=True)
    bloom = ce._leafclump("blossom", (.66, .34, .42), (.95, .72, .77), 60, .24)
    if not sad:
        for x, y, k, s in ((-2.9, 5.2, 1.30, 3), (5.4, 4.6, 1.35, 5), (-5.6, 8, 1.4, 7), (7.6, 7.4, 1.4, 8)):
            ce._tree(r, (x, y, 0), k, bloom, s)
        _petals(ctx, r, 90)
        pet = dr.hide(ce._leafclump("petalground", (.66, .36, .43), (.92, .70, .75), 1, .001))
        for i in range(260):
            x, y = r.uniform(-5, 6.5), r.uniform(-3.4, 6)
            dr.copy(pet, (x, y, h(x, y) + .012), (0, 0, r.uniform(0, 6)), r.uniform(.4, .8))
    else:
        for x, y, k, s in ((-2.9, 5.2, 1.30, 3), (5.4, 4.6, 1.35, 5)):
            ce._tree(r, (x, y, 0), k, None, s)
    if show == "unveil":
        red, white = _get("stripered", (.36, .020, .018), (.60, .050, .042), (.6, .85), 3, .3), _get("stripewhite", (.56, .54, .50), (.82, .80, .75), (.6, .85), 3, .3)
        for i in range(30):                                   # red and white ceremony curtain
            x = -3.6 + .32 * i
            pts = [(x + .32 * j / 6, 6.0 + .05 * math.sin(TAU * j / 6)) for j in range(7)]
            st.mesh_obj("curtain", [(a, b, z) for z in (.25, 1.95) for a, b in pts], [(j, j + 1, j + 8, j + 7) for j in range(6)], red if i % 2 else white, True)
        for x in (-3.7, 1.2, 6.0):
            st.box("curtainpost", (.09, .09, 2.2), (x, 6.08, 1.1), P["wood"], .01)
        st.tube("curtainrope", [(-3.7, 5.98, 1.98), (1.2, 5.98, 1.96), (6.0, 5.98, 1.98)], .022, white)
        g, H = _hachi(ctx, (X - .95, Y - 1.32, h(X - .95, Y - 1.32)), .55, 1.22, "sit", 3)
        dr.swing(H, ctx, .16, .8, 0, 2)
        spots = [(3.15, 2.0, 1.25), (3.75, 2.9, 1.1), (3.0, 3.6, .7), (4.4, 2.2, 1.35), (.1, 4.2, -.5), (.95, 4.6, -.2), (1.9, 4.7, .1), (2.7, 4.8, .4), (-.75, 3.6, -.9), (-1.6, 4.4, -.8), (4.0, 4.2, .9), (4.9, 3.5, 1.1), (-2.4, 3.5, -1.1), (3.4, 5.3, .5)]
        for i, (x, y, yaw) in enumerate(spots):
            kid = i in (0, 8)
            k = .74 if kid else r.uniform(1.0, 1.12)
            arms = ((.7, 1.5), (.7, 1.5)) if i % 3 == 0 else ((.2, .4), (.2, .4))
            p = _kimono((x, y, h(x, y)), yaw, i, k, arms) if i % 2 == 0 else _suit((x, y, h(x, y)), yaw, i, k, arms, i % 4 != 1)
            p.rotation_euler.z = math.atan2(X - x, -(Y - y))
            dr.swing(p, ctx, .05, .7 + .07 * i, i, 2)
    elif show == "new":
        for i, (x, y, yaw) in enumerate(((3.05, 1.7, .5), (3.6, 1.85, -.9), (-.7, 4.0, .6), (3.4, 4.4, .2), (.1, 3.3, -.7))):
            p = _kimono((x, y, h(x, y)), yaw, i, 1.05) if i % 2 else _suit((x, y, h(x, y)), yaw, i, 1.1)
            dr.swing(p, ctx, .06, .8, i, 2)
    else:
        for i in range(70):
            x, y = r.uniform(-5, 6), r.uniform(-1, 6)
            o = st.rock("rubble", (r.uniform(.02, .07),) * 3, P["stone"], i % 9, 2, .4)
            o.location = (x, y, h(x, y))
        mat = _get("raindrop", (.40, .46, .55), (.66, .72, .80), (.1, .2), 3, .1)
        drop = dr.hide(st.tube("raindrop", [(0, 0, 0), (0, 0, .11), (0, 0, .22)], .0045, mat))
        for i in range(150):
            x, y, ph = r.uniform(-4, 6), r.uniform(-3.5, 7), r.random()
            o = dr.copy(drop, (0, 0, 0))
            for f in range(0, F + 2, 1):
                u = (f / fps * 1.25 + ph) % 1
                o.location = (x + .3 * u, y, 7 - 7 * u)
                o.keyframe_insert("location", frame=f)
    if not sad:
        st.light("SUN", (-6, -5, 8), (1, 3, 1), 3.2, (1, .92, .80), .03)
        st.light("AREA", (-3.4, -4.8, 4.6), (.2, .2, .8), 240, (1, .94, .88), 2.4).visible_glossy = False
        st.light("AREA", (4.8, -4.0, 5.0), (1.5, 1.6, 1.4), 200, (.80, .88, 1), 3).visible_glossy = False
    else:
        st.light("AREA", (-3.4, -4.8, 4.6), (.2, .2, .8), 160, (.92, .92, 1), 2.4).visible_glossy = False
        st.light("AREA", (4.8, -4.0, 5.0), (1.5, 1.8, 1.4), 170, (.72, .78, .95), 3).visible_glossy = False
    st.camera((-.5, -8.0, 2.2), (.40, 1.7, 2.45), ctx.move, ctx.amount, F, 28, (X, Y - .3, 2.0), 7)
    st.grade((.24, .25, .28) if sad else (.86, .80, .84), 13, 60, .26 if sad else .16, .5, 1.0, .06)


def hachi_reunion(ctx):
    """The university garden in autumn: golden ginkgo trees over a bronze of the professor setting down his bag as his dog leaps up to meet him, at last."""
    F, fps, r = ctx.frames, ctx.fps, random.Random(2015)
    P = _pal()
    sky._daysky((.110, .220, .440), (1.0, .80, .58), 1.0, .4)
    h = lambda x, y: (.03 * st.fbm(x, y, 1.4, 6, 3) + .5 * st.smooth((y - 7) / 8)) * (1 - _bump(x, y, -1.1, -2.5, 1.3))
    st.terrain("lawn", 40, 320, h, _get("campuslawn", (.030, .050, .014), (.110, .135, .040), (.85, .98), 1.6, .8, 24), (0, 10))
    brick = _get("campusbrick", (.125, .060, .040), (.290, .155, .105), (.8, .95), 2.2, .6, 18)
    st.box("hall", (17, 2, 6.6), (1.5, 13.5, 3.6), brick, 0)
    for i in range(7):                                        # tall arched windows with buttresses
        x = -5.4 + 2.3 * i
        st.box("hallwin", (1.05, .1, 3.3), (x, 12.46, 2.9), _get("skyglass", (.050, .075, .105), (.150, .200, .260), (.05, .12), 1, .05), 0)
        o = st.lathe("arch", [(0, 0), (.525, 0), (.525, .1), (0, .1)], bpy.data.materials["skyglass"], 40)
        o.location, o.rotation_euler = (x, 12.51, 4.55), (math.pi / 2, 0, 0)
        for q in (-.175, .175):
            st.box("tracery", (.05, .06, 3.6), (x + q, 12.40, 3.0), P["stone"], 0)
        for q in range(5):
            st.box("tracery", (1.05, .06, .05), (x, 12.40, 1.6 + .7 * q), P["stone"], 0)
        st.box("buttress", (.42, .7, 6.4), (x + 1.15, 12.3, 3.4), brick, .02)
        st.box("buttresscap", (.52, .8, .22), (x + 1.15, 12.3, 6.65), P["stone"], .02)
    st.box("cornice", (17.4, 2.4, .3), (1.5, 13.4, 7.0), P["stone"], .03)
    leaf = ce._leafclump("ginkgo", (.62, .36, .020), (.94, .66, .085), 60, .24)
    for x, y, k, s in ((-3.0, 5.4, 1.45, 3), (5.4, 5.0, 1.5, 5), (-5.8, 9, 1.6, 7), (7.8, 8.6, 1.6, 8), (1.6, 9.6, 1.55, 11)):
        ce._tree(r, (x, y, h(x, y)), k, leaf, s)
    _petals(ctx, r, 80, ((.60, .36, .02), (.93, .66, .08)), 6.6, "ginkgoleaf")
    g0 = dr.hide(ce._leafclump("ginkgoground", (.56, .32, .02), (.90, .62, .08), 1, .001))
    for i in range(700):
        x, y = r.gauss(1, 3.2), r.uniform(-3.4, 9)
        dr.copy(g0, (x, y, h(x, y) + .02), (r.uniform(-.4, .4), r.uniform(-.4, .4), r.uniform(0, 6)), r.uniform(.6, 1.2))
    X, Y = 1.85, 2.2
    st.lathe("roundplinth", [(1.62, -.1), (1.62, .20), (1.56, .24), (1.40, .24), (1.40, .46), (1.35, .50), (0, .50)], P["stone"], 72).location = (X, Y, h(X, Y))
    z = h(X, Y) + .50
    b = _bronze()
    p, _ = sun._man((X + .42, Y + .10, z), -1.35, b, b, b, b, 1.30, ((1.05, .75), (.95, .85)))
    p.rotation_euler.x = .16
    st.lathe("coattail", [(.26, .70), (.30, .48), (.31, .42), (.27, .44)], b, 28, p).scale = (1.05, .85, 1)
    st.box("bronzebag", (.16, .52, .36), (X + .95, Y - .25, z + .19), b, .04, (0, 0, .3))
    st.tube("baghandle", [(X + .95, Y - .35, z + .37), (X + .95, Y - .25, z + .46), (X + .95, Y - .15, z + .37)], .016, b)
    d, H = tg._dog(ctx, (X - .62, Y - .06, z + .28), 1.70, 1.40, "bronze", 1, "leap", False, mats=b, still=True)[:2]
    d.rotation_euler.x = -.92
    for i, (x, y, k) in enumerate(((-.5, 4.0, 1.0), (4.0, 3.6, 1.05))):
        q = _suit((x, y, h(x, y)), 0, i + 2, k, ((.2, .3), (.5, 1.2)), False)
        q.rotation_euler.z = math.atan2(X - x, -(Y - y))
        dr.swing(q, ctx, .05, .7, i, 2)
    st.light("SUN", (-6, -4, 6), (1, 3, 1), 3.4, (1, .84, .62), .03)
    st.light("AREA", (-3.4, -4.8, 4.6), (.2, .2, .8), 230, (1, .92, .82), 2.4).visible_glossy = False
    st.light("AREA", (4.8, -3.6, 5.0), (1.5, 1.8, 1.4), 230, (1, .88, .74), 3).visible_glossy = False
    st.camera((-.5, -7.8, 2.1), (.45, 1.7, 2.25), ctx.move, ctx.amount, F, 29, (X, Y, 1.7), 6)
    st.grade((.92, .74, .52), 14, 60, .16, .55, 1.0, .06)


ALL = (hachi_station, hachi_train, hachi_news, hachi_statue, hachi_reunion)
DUSK = ((1, .90, .80), (.62, .72, 1), .9)
_S = dict(at=(-1.15, -2.4, None), scale=.80, yaw=28, outfit="none", calm=.35, front=dict(at=(-.85, -3.0, None), yaw=0), light=DUSK)
SETS = {
    "hachi_station": dict(_S, hero=(1.2, 1.2, 1.4), look=(1.2, 2.2, 1.7), act="lean_in", cam=((-.5, -8.0, 2.2), (.35, 1.7, 2.55), 28)),
    "hachi_train": dict(_S, hero=(1.2, 1.6, 1.5), look=(1.2, 4.0, 2.2), act="lean_in", cam=((-.5, -8.0, 2.2), (.35, 1.7, 2.45), 28)),
    "hachi_news": dict(_S, hero=(1.75, 2.6, 2.0), look=(1.75, 2.6, 2.2), act="point", cam=((-.5, -7.8, 2.2), (.55, 1.7, 2.20), 30)),
    "hachi_statue": dict(_S, hero=(1.55, 2.4, 2.4), look=(1.55, 2.4, 2.6), act="amazed", cam=((-.5, -8.0, 2.2), (.40, 1.7, 2.45), 28), light=((1, .96, .90), (.80, .88, 1), .95)),
    "hachi_reunion": dict(_S, hero=(1.85, 2.2, 1.7), look=(1.85, 2.2, 2.1), act="amazed", cam=((-.5, -7.8, 2.1), (.45, 1.7, 2.25), 29), light=((1, .93, .82), (1, .88, .74), .95)),
}
