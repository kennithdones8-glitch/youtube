"""Everyday places for comedy stories. Each is a small stage seen from -y, with named marks where people stand or sit.

A place returns: marks {name: (x, y, yaw in degrees, seat height or None)}, wide (camera position, target, lens), light (key, fill, sky), and corners for seasonal things.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

import people as pe
import studio as st
from people import ball, capsule, cloth, plastic
from studio import TAU, box


def paint(c, rough=.55, coat=.05):
    return plastic("p%02d%02d%02d_%d" % (*(int(99 * x) for x in c), int(rough * 100)), c, rough, coat)


def soft(c):
    return cloth("s%02d%02d%02d" % tuple(int(99 * x) for x in c), c)


WOOD, DARK, CREAM, WHITE, STEEL, BLACK = (.52, .25, .095), (.21, .085, .035), (.86, .74, .54), (.88, .87, .84), (.45, .48, .52), (.02, .02, .025)
GOLD, RED, GREEN, TEAL, BLUE, PINK, ORANGE, PURPLE = (.95, .60, .08), (.72, .03, .03), (.05, .30, .10), (.03, .30, .30), (.04, .14, .48), (.90, .30, .42), (.90, .28, .03), (.26, .09, .46)


def planks(c, width=.34):
    m, n, b = st.material("planks")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    s = n.add("ShaderNodeSeparateXYZ", {0: co})
    co = n.add("ShaderNodeCombineXYZ", {0: s.outputs[1], 1: s.outputs[0]}).outputs[0]  # the boards run away from us
    t = n.add("ShaderNodeTexBrick", {"Vector": co, "Color1": (*c, 1), "Color2": (*(x * .95 for x in c), 1), "Mortar": (*(x * .50 for x in c), 1), "Scale": 1.0, "Mortar Size": .009, "Brick Width": 5.2, "Row Height": width}).outputs[0]
    n.link(t, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .42
    return m


def tiles(a, b_, size=.8):
    m, n, b = st.material("tiles")
    co = n.add("ShaderNodeTexCoord").outputs["Object"]
    n.link(n.add("ShaderNodeTexChecker", {"Vector": co, "Color1": (*a, 1), "Color2": (*b_, 1), "Scale": 1 / size}).outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .28
    return m


def words(text, size, loc, mat, rot=(math.pi / 2, 0, 0), parent=None, depth=.012):
    cu = bpy.data.curves.new("sign", "FONT")
    from pathlib import Path
    f = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "Anton-Regular.ttf"
    cu.font = bpy.data.fonts.load(str(f), check_existing=True)
    cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude = text, size, "CENTER", "CENTER", depth
    cu.materials.append(mat)
    o = st.link(bpy.data.objects.new("sign", cu), parent)
    o.location, o.rotation_euler = loc, rot
    return o


def room(wall, floor, w=9.0, d=6.2, back=2.6, h=9.0, skirt=WHITE, side=True, open_=False):
    grey = (.68, .65, .62)  # walls stay quiet, so that the people carry the colour
    wall = tuple(a * .42 + b * .58 for a, b in zip(wall, grey))
    f = box("floor", (w + 6, d + 8, .1), (0, back - d / 2 - 2, -.05), floor, 0)
    m = paint(wall, .8, 0)
    box("wall", (w + 6, .12, h), (0, back, h / 2), m, 0)
    box("skirting", (w + 6, .06, .22), (0, back - .08, .11), paint(skirt), .02)
    if side:
        for q in (-1,) if open_ else (-1, 1):  # open: the lens stands where the right wall was
            box("wall", (.12, d + 1, h), (q * w / 2, back - d / 2, h / 2), m, 0)
            box("skirting", (.06, d + 1, .22), (q * (w / 2 - .08), back - d / 2, .11), paint(skirt), .02)
    return f


def ceiling(z=4.35, back=2.6):
    """A white-grey ceiling with long lamps in it."""
    box("ceiling", (15, 5.2, .1), (0, back - 2.6, z), paint((.58, .50, .44), .9, 0), 0)
    lit = st.glow("panel", (1, .93, .72), 1.25)
    for y in (back - 1.0, back - 3.4):
        for x in (-3.4, 0, 3.4):
            box("panelframe", (1.9, .50, .06), (x, y, z - .06), paint((.62, .54, .46), .7), .01)
            o = box("panel", (1.74, .36, .03), (x, y, z - .10), lit, 0)
            o.visible_diffuse = False


def poster(text, x, z, y, w, h, c=(.03, .22, .24), d=(.88, .36, .10)):
    box("posterframe", (w + .12, .06, h + .12), (x, y - .05, z), paint((.22, .11, .06), .6), .015)
    box("poster", (w, .02, h), (x, y - .09, z), paint((.88, .80, .60), .8, 0), 0)
    ink = paint(c, .8, 0)
    words(text, w * .235, (x, y - .105, z + h * .37), ink, depth=.002)
    for r, m in ((.30, ink), (.22, paint(d, .8, 0)), (.13, paint((.92, .62, .20), .8, 0))):
        o = st.lathe("ring", [(1e-4, .004), (w * r, .004), (w * r, 0)], m, 40)
        o.rotation_euler, o.location = (math.pi / 2, 0, 0), (x, y - .100 - .08 * (.30 - r), z - h * .10)


def notes(x, z, y, w, h):
    """A cork board with papers on it."""
    box("corkframe", (w + .12, .06, h + .12), (x, y - .05, z), paint((.36, .17, .08), .6), .015)
    box("cork", (w, .03, h), (x, y - .08, z), paint((.58, .29, .12), .9, 0), 0)
    for i, (a, b, c) in enumerate(((-.36, .12, (.88, .80, .70)), (-.08, .18, (.45, .55, .46)), (.22, .06, (.88, .80, .70)))):
        o = box("note", (.30, .012, .38), (x + a * w, y - .105, z + b * h), paint(c, .9, 0), 0)
        o.rotation_euler.y = (-.05, .04, .03)[i]
        for k in range(3):
            box("line", (.20 - .04 * (k == 2), .004, .010), (x + a * w, y - .114, z + b * h + .06 - .06 * k), paint((.42, .40, .38), .9, 0), 0)
        ball("pin", .018, paint((.10, .10, .11), .4), (x + a * w, y - .12, z + b * h + .165), seg=12)


def window(x, z, y, w=1.7, h=1.7, night=False, snow=False, curtains=True):
    sky = st.glow("sky_n" if night else "sky_d", (.015, .03, .11) if night else (.66, .86, .92), 1.0 if night else 1.05)
    box("pane", (w, .03, h), (x, y - .07, z), sky, 0)
    fr = paint(WHITE)
    for a, b, c, e in ((w + .2, .12, 0, h / 2), (w + .2, .12, 0, -h / 2), (.12, h + .2, w / 2, 0), (.12, h + .2, -w / 2, 0), (.06, h, 0, 0), (w, .06, 0, 0)):
        box("frame", (a, .12, b), (x + c, y - .10, z + e), fr, .02)
    box("sill", (w + .4, .30, .08), (x, y - .18, z - h / 2 - .06), fr, .02)
    if not curtains:
        return
    cur = soft((.80, .30, .16))
    for q in (-1, 1):
        for i in range(4):
            ball("curtain", (.10, .07, h * .62), cur, (x + q * (w / 2 + .10 + .13 * i), y - .20 - .03 * (i % 2), z - .06), seg=16, p=3)
    st.tube("rod", [(x - w * .85, y - .22, z + h * .62), (x + w * .85, y - .22, z + h * .62)], .03, paint(DARK))


def picture(x, z, y, w, h, c, shape=0):
    box("frame", (w + .12, .06, h + .12), (x, y - .06, z), paint(DARK), .015)
    box("art", (w, .02, h), (x, y - .10, z), paint(c, .7), 0)
    lt = paint(tuple(min(1, k * 1.8 + .10) for k in c), .7)
    if shape == 0:
        ball("sun", (h * .20, .012, h * .20), lt, (x + w * .12, y - .115, z + h * .1), seg=24)
        ball("hill", (w * .36, .010, h * .20), paint(tuple(k * .5 for k in c), .7), (x - w * .06, y - .112, z - h * .26), seg=24)
    elif shape == 1:
        for i in range(3):
            box("bar", (w * .7, .01, h * .10), (x, y - .115, z + h * (.22 - .2 * i)), lt, 0)
    else:
        for i in range(5):
            a = TAU * i / 5 + .3
            ball("petal", (h * .11, .012, h * .11), lt, (x + h * .16 * math.cos(a), y - .115, z + h * .16 * math.sin(a)), seg=16)


def plant(x, y, k=1.0):
    st.lathe("pot", [(1e-4, 0), (.17 * k, 0), (.24 * k, .36 * k), (.27 * k, .36 * k), (.27 * k, .42 * k), (.20 * k, .42 * k), (.19 * k, .36 * k), (1e-4, .36 * k)], paint((.78, .30, .12), .7)).location = (x, y, 0)
    m, rnd = paint((.04, .24, .07), .4), random.Random(int(x * 10))
    for i in range(13):
        a, L = i * 2.4, rnd.uniform(.55, .95) * k
        d = Vector((math.cos(a) * .55, math.sin(a) * .55, 1)).normalized()
        o = ball("leaf", (.10 * k, .022 * k, L * .5), m, Vector((x, y, .40 * k)) + d * L * .5, seg=16)
        o.rotation_mode, o.rotation_quaternion = "QUATERNION", d.to_track_quat("Z", "Y")


def lamp(x, y, h=2.3):
    st.lathe("lampbase", [(1e-4, 0), (.24, 0), (.24, .05), (.03, .08), (.03, h), (1e-4, h)], paint(BLACK, .4)).location = (x, y, 0)
    st.lathe("shade", [(.34, h - .42), (.22, h + .02)], st.glow("shade", (1, .62, .28), 1.6)).location = (x, y, 0)
    st.light("POINT", (x, y - .1, h - .30), (0, 0, 0), 45, (1, .68, .36), .25)


def sofa(x, y, c, w=3.0):
    m = soft(c)
    seat = .62
    ball("sofabase", (w / 2, .56, .24), m, (x, y, .34), seg=48, p=6)
    for i in range(3):
        ball("cushion", (w / 6.2, .50, .15), m, (x + (i - 1) * w / 3.15, y - .08, seg_z := .55), seg=36, p=4)
        ball("backcushion", (w / 6.2, .20, .40), m, (x + (i - 1) * w / 3.15, y + .42, 1.0), seg=36, p=4)
    for q in (-1, 1):
        ball("armrest", (.20, .60, .40), m, (x + q * (w / 2 + .08), y, .52), seg=32, p=4)
        for d in (-.4, .4):
            box("foot", (.10, .10, .16), (x + q * w * .42, y + d, .08), paint(DARK), .02)
    return seat + .05


def chair(x, y, yaw, c, wheels=False, h=.62):
    e = st.empty("chair", (x, y, 0))
    e.rotation_euler.z = math.radians(yaw)
    m = soft(c)
    ball("chairseat", (.34, .32, .07), m, (0, 0, h - .05), e, 32, 4)
    ball("chairback", (.32, .07, .42), m, (0, .34, h + .48), e, 32, 4)
    leg = paint(BLACK if wheels else WOOD, .4)
    if wheels:
        st.tube("post", [(0, 0, .12), (0, 0, h - .08)], .04, leg, e)
        for i in range(5):
            a = TAU * i / 5
            st.tube("spoke", [(0, 0, .14), (.32 * math.cos(a), .32 * math.sin(a), .09)], .03, leg, e)
            ball("wheel", .055, leg, (.32 * math.cos(a), .32 * math.sin(a), .055), e, 14)
    else:
        for a in (-.27, .27):
            for b in (-.25, .27):
                st.tube("chairleg", [(a, b, 0), (a * .9, b * .9, h - .06)], .035, leg, e)
    return e


def table(x, y, w, d, h, c=WOOD):
    box("tabletop", (w, d, .08), (x, y, h), paint(c, .4), .03)
    for a in (-1, 1):
        for b in (-1, 1):
            box("tableleg", (.09, .09, h), (x + a * (w / 2 - .12), y + b * (d / 2 - .12), h / 2), paint(tuple(k * .7 for k in c), .5), .02)


def tree(x, y, k=1.0, c=(.05, .27, .08)):
    capsule("trunk", .12 * k, .17 * k, 1.5 * k, paint(DARK, .8)).location = (x, y, 1.5 * k)
    m = paint(c, .8, 0)
    for i, (a, b, z, r) in enumerate(((0, 0, 2.3, .85), (-.5, .1, 1.9, .6), (.55, 0, 1.95, .62), (.1, -.3, 2.8, .6), (-.25, 0, 2.9, .5))):
        ball("leaves", r * k, m, (x + a * k, y + b * k, z * k), seg=28)


# ---------------------------------------------------------------- the places
def living_room(c):
    room((.17, .36, .36), planks((.50, .24, .10)))
    window(-1.9, 2.35, 2.55, night=c["night"])
    picture(.55, 2.75, 2.55, 1.0, .75, (.80, .34, .10))
    picture(1.65, 2.55, 2.55, .6, .8, (.10, .18, .42), 2)
    st.lathe("rug", [(1e-4, .02), (2.2, .02), (2.25, .0)], soft((.82, .62, .36)), 64).location = (0, -.7, 0)
    seat = sofa(.1, 1.35, (.62, .12, .09))
    lamp(2.35, 1.6)
    plant(-2.75, 1.5, 1.2)
    if c.get("home"):
        lived_in(c)
    if c.get("hand"):
        handheld(c)
    if c.get("fire"):  # glow: it burns next door and only one of them has noticed; out: what is left of it
        if c["fire"] == "glow":
            flicker(st.light("AREA", (3.9, -1.2, 1.5), (0, .4, 1.3), 170, (1, .30, .05), 1.4), c["frames"])
        smoke(2.7, .9, 2.4, c["frames"], 14, .5, 1.05, -3.4, .9, .13)
    return dict(marks={"left": (-.82, -.75, 28, None), "right": (.82, -.75, -28, None), "center": (0, -.9, 0, None), "back": (.02, .30, 0, None), "far": (1.75, .2, -22, None), "front": (0, -2.0, 0, None),
                       "seat1": (-.85, 1.10, 0, seat), "seat2": (.1, 1.10, 0, seat), "seat3": (1.05, 1.10, 0, seat), "floor": (.05, -1.45, -6, None)},
                wide=((0, -7.4, 1.75), (0, 0, 1.08), 45), tree=(-2.35, .6), hang=(2.42, 3.75), gifts=(-1.9, -.1),
                views={"look": ((.9, -5.6, 1.5), (.1, 1.2, .85), 44), "phone": ((0, -8.6, 1.62), (0, -4.6, 1.47), 56)} if c.get("hand") else {"look": ((.9, -5.6, 1.5), (.1, 1.2, .85), 44)})  # the couch, which has done nothing wrong


def lived_in(c):
    """The living room with somebody living in it: shelves, a fish, a table full of snacks, a dog asleep."""
    rnd, n = random.Random(14), c.get("frames", 60)
    white, dark, wood, steel = paint(WHITE, .5), paint((.05, .05, .06), .5), paint((.36, .17, .07), .6), paint(STEEL, .25, .4)
    bright = [paint(k, .6) for k in ((.80, .14, .10), (.95, .62, .08), (.10, .45, .50), (.16, .28, .62), (.88, .82, .70), (.35, .55, .20), (.60, .25, .50))]
    # wallpaper over a low wooden wall
    stripe = paint((.30, .44, .44), .85, 0)
    for i in range(30):
        box("stripe", (.13, .012, 7.4), (-5.8 + .40 * i, 2.535, 5.0), stripe, 0)
    for i in range(20):
        box("wainscot", (.56, .05, .96), (-5.7 + .60 * i, 2.52, .68), paint((.80, .76, .68), .6), .03)
    box("dado", (12, .11, .09), (0, 2.50, 1.24), white, .02)
    # two shelves: books, a cup, a plant that hangs down, a goldfish
    for z, x0, x1 in ((2.28, -.60, .03), (3.06, -.60, .03)):
        box("shelf", (x1 - x0, .30, .06), ((x0 + x1) / 2, 2.38, z), wood, .01)
        for x in (x0 + .14, x1 - .14):
            box("bracket", (.04, .24, .12), (x, 2.42, z - .08), dark, .01)
    x = -.57
    for k in range(5):
        w, h = rnd.uniform(.045, .075), rnd.uniform(.24, .34)
        box("book", (w, .20, h), (x + w / 2, 2.38, 2.31 + h / 2), bright[k % 7], .008, rot=(0, .16 if k == 4 else 0, 0))
        box("band", (w * 1.02, .01, .02), (x + w / 2, 2.277, 2.31 + h * .78), paint(GOLD, .4, .3), 0)
        x += w + .006
    bowl = (-.12, 2.34, 2.44)
    ball("water", (.145, .125, .115), paint((.30, .62, .75), .05, .9), (bowl[0], bowl[1] + .05, bowl[2] - .02), seg=28)
    st.lathe("bowlrim", [(.10, .115), (.115, .13), (.10, .14)], steel, 30).location = (bowl[0], bowl[1] + .03, bowl[2] - .01)
    e = st.empty("fish")
    ball("fishbody", (.042, .016, .026), bright[1], (0, 0, 0), e, 16)
    st.mesh_obj("fishtail", [(.035, 0, 0), (.080, 0, .030), (.080, 0, -.030)], [(0, 1, 2)], bright[1], False, e)
    ball("fisheye", .007, dark, (-.026, -.014, .006), e, 8)
    for f in range(0, n + 1, 2):
        t = f / 30
        e.location = (bowl[0] + .07 * math.sin(t * 1.5), bowl[1] - .085, bowl[2] - .02 + .03 * math.sin(t * 2.3))
        e.rotation_euler.z = 0 if math.cos(t * 1.5) < 0 else math.pi * .96
        e.keyframe_insert("location", frame=f)
        e.keyframe_insert("rotation_euler", frame=f)
    cup = st.empty("cup", (-.45, 2.36, 3.09))
    st.lathe("trophy", [(1e-4, 0), (.07, 0), (.07, .04), (.02, .06), (.02, .13), (.09, .20), (.10, .30), (1e-4, .28)], paint(GOLD, .25, .6), 28, cup)
    words("8TH", .05, (0, -.074, .02), dark, parent=cup, depth=.002)
    ball("vinepot", (.10, .09, .09), bright[4], (-.14, 2.36, 3.18), seg=20, p=3)
    green = [paint(k, .7, 0) for k in ((.06, .28, .08), (.10, .38, .11), (.16, .46, .12))]
    for k in range(5):
        for j in range(9):
            a = -.30 + .075 * k
            o = ball("vineleaf", (.040, .014, .030), green[(j + k) % 3], (a + .022 * math.sin(j * 1.8 + k), 2.24 - .01 * k, 3.25 - (.050 + .008 * k) * j), seg=8)
            o.rotation_euler = (.3, rnd.uniform(-1, 1), rnd.uniform(-.5, .5))
    # more on the wall: a clock shaped like a cat, photographs, a light switch, a string of small lamps
    ck = st.empty("catclock", (1.13, 2.50, 3.22))
    ball("clockbody", (.10, .03, .14), dark, (0, 0, 0), ck, 24)
    ball("clockhead", (.11, .04, .095), dark, (0, -.01, .20), ck, 24)
    ball("clockface", (.075, .01, .075), white, (0, -.030, -.01), ck, 24)
    box("bighand", (.010, .006, .055), (0, -.044, .015), dark, 0, parent=ck)
    box("smallhand", (.040, .006, .010), (.018, -.044, -.01), dark, 0, parent=ck)
    for q_ in (-1, 1):
        st.mesh_obj("clockear", [(q_ * .03, 0, .27), (q_ * .11, 0, .24), (q_ * .09, 0, .345)], [(0, 1, 2)], dark, False, ck)
        ball("clockeye", (.034, .01, .030), white, (q_ * .045, -.046, .21), ck, 14)
        p = ball("clockpupil", (.014, .008, .018), dark, (q_ * .045, -.056, .21), ck, 10)
        for f in range(0, n + 1, 3):
            p.location.x = q_ * .045 + .016 * math.sin(f / 30 * math.pi)
            p.keyframe_insert("location", frame=f)
    tail = st.empty("clocktail", (0, 0, -.13), ck)
    st.tube("tail", [(0, 0, 0), (0, 0, -.12), (.02, 0, -.20), (.06, 0, -.22)], .014, dark, tail)
    for f in range(0, n + 1, 3):
        tail.rotation_euler.y = -.35 * math.sin(f / 30 * math.pi)
        tail.keyframe_insert("rotation_euler", frame=f)
    for k, (x, z, w, h) in enumerate(((-3.35, 2.75, .5, .62), (.18, 3.62, .55, .42), (2.35, 2.95, .5, .62), (1.02, 2.32, .34, .42), (2.30, 2.18, .42, .34))):
        picture(x, z, 2.55, w, h, ((.55, .18, .25), (.10, .36, .30), (.72, .45, .08), (.30, .20, .50), (.12, .30, .55))[k], k % 3)
    cols = ((1, .78, .35), (1, .45, .35), (.45, .80, 1), (.60, 1, .55))
    sag = lambda u: 3.92 - .20 * abs(math.sin(u * math.pi * 4))  # noqa: E731
    st.tube("wire", [(-3 + 6 * k / 50, 2.44, sag(k / 50)) for k in range(51)], .007, dark)
    for k in range(25):
        u = (k + .5) / 25
        ball("wallbulb", (.028, .028, .038), st.glow("wallbulb%d" % (k % 4), cols[k % 4], 1.8), (-3 + 6 * u, 2.43, sag(u) - .05), seg=12)
    # on the sofa: cushions, a blanket over the arm, what fell between the seats
    for x, m, tilt in ((-1.36, bright[1], .30), (1.50, bright[2], -.30)):
        o = ball("pillow", (.25, .11, .25), m, (x, 1.36, .98), seg=28, p=3)
        o.rotation_euler = (-.25, tilt, 0)
        for q_ in (-.09, 0, .09):
            box("pillowline", (.40, .005, .014), (x + q_ * .2, 1.245, .98 + q_ * 1.3), white, 0, rot=(-.25, tilt, 0))
    wool = [soft((.86, .78, .60)), soft((.70, .20, .14))]
    for k in range(7):
        box("blanket", (.075, .92, .05), (-1.66 + .075 * k - .10, 1.28, .945 - .012 * abs(k - 3)), wool[k % 2], .02)
        box("blanketfall", (.055, .05, .46), (-1.66 + .075 * k - .10, .80, .74), wool[k % 2], .02)
    # a low table in front: everything two people need for an evening
    tx, ty, tz = -.40, -.42, .40
    box("lowtable", (1.55, .66, .06), (tx, ty, tz), wood, .02)
    for a in (-.68, .68):
        for b in (-.25, .25):
            st.tube("lowleg", [(tx + a, ty + b, 0), (tx + a * .94, ty + b * .9, tz)], .028, dark)
    top = tz + .03
    ball("chipbowl", (.19, .19, .09), bright[2], (tx + .42, ty + .02, top + .06), seg=28)
    for k in range(34):
        a, b = k * 2.4, .020 * math.sqrt(k) * 1.5
        o = ball("chip", (.045, .035, .008), paint(((.95, .66, .18), (.88, .52, .10))[k % 2], .7), (tx + .42 + b * math.cos(a), ty + .02 + b * math.sin(a), top + .145 + .03 * (1 - b / .2)), seg=10)
        o.rotation_euler = (rnd.uniform(-.8, .8), rnd.uniform(-.8, .8), a)
    for x, y, m in ((.13, .14, bright[0]), (.04, -.16, bright[3]), (-.62, .15, bright[5])):
        st.lathe("can", [(1e-4, 0), (.045, 0), (.050, .015), (.050, .15), (.040, .165), (1e-4, .160)], m, 24).location = (tx + x, ty + y, top)
        st.lathe("canlid", [(1e-4, 0), (.040, 0), (.040, .006), (1e-4, .004)], steel, 20).location = (tx + x, ty + y, top + .163)
        box("canband", (.052, .004, .05), (tx + x, ty + y - .050, top + .08), white, 0)
    box("pizzabox", (.46, .46, .045), (tx - .33, ty - .02, top + .024), paint((.66, .45, .25), .9, 0), .008, rot=(0, 0, .12))
    box("pizzalid", (.46, .03, .44), (tx - .36, ty + .22, top + .24), paint((.72, .50, .29), .9, 0), .008, rot=(-.22, 0, .12))
    lid = st.empty("lidprint", (tx - .36, ty + .22, top + .24))
    lid.rotation_euler = (-.22, 0, .12)
    words("HOT", .15, (0, -.019, .09), bright[0], parent=lid, depth=.003)
    words("& late", .085, (0, -.019, -.035), dark, parent=lid, depth=.003)
    box("lidline", (.40, .004, .012), (0, -.018, -.095), bright[0], 0, parent=lid)
    for a, b, k in ((-.12, -.15, .030), (.05, -.16, .042), (.15, .15, .022)):
        ball("grease", (k, .003, k * .8), paint((.50, .31, .15), .5), (a, -.016, b), lid, 12)
    st.mesh_obj("pizza", [(tx - .48, ty - .12, top + .055), (tx - .22, ty - .16, top + .055), (tx - .30, ty + .14, top + .055)], [(0, 1, 2)], paint((.95, .66, .20), .5), False)
    for a, b in ((-.40, -.07), (-.29, -.09), (-.33, .02)):
        ball("salami", (.030, .030, .007), bright[0], (tx + a, ty + b, top + .060), seg=14)
    box("remote", (.055, .17, .022), (tx + .66, ty - .16, top + .012), dark, .008, rot=(0, 0, .5))
    # the floor: a game console with its cable, shoes, popcorn, a ball and the dog
    for k in range(3):
        st.lathe("rugring", [(.55 + .62 * k, .026), (.66 + .62 * k, .026)], soft(((.72, .22, .14), (.12, .40, .42), (.72, .22, .14))[k]), 64).location = (0, -.7, 0)
    for k in range(16):
        ball("popcorn", rnd.uniform(.016, .026), white, (rnd.uniform(-1.5, .9), rnd.uniform(-1.5, -.85), .045), seg=8)
    for x, y, a in ((.92, -.55, .4), (1.16, -.40, 1.1)):
        ball("sneaker", (.075, .15, .060), bright[3], (x, y, .075), seg=20).rotation_euler.z = a
        ball("sole", (.080, .158, .022), white, (x, y, .040), seg=20, p=3).rotation_euler.z = a
    if c.get("dog", True):
        d = Dog(.72)
        d.root.location, d.root.rotation_euler = (1.72, .05, 0), (0, 0, -.5)
        for f in range(0, n + 1, 3):
            d.tail.rotation_euler.z = .5 * math.sin(f / 30 * 9) * (math.sin(f / 30 * 1.3) > 0)
            d.tail.keyframe_insert("rotation_euler", frame=f)


def screen(img, w, h, parent, y, n=0, back=False):
    """A picture that shines, or a film when the name has %04d in it. back: it looks the other way."""
    m = bpy.data.materials.new("gallery")
    m.use_nodes = True
    nt = st.Nodes(m.node_tree)
    t = nt.add("ShaderNodeTexImage", {"Vector": nt.add("ShaderNodeUVMap", uv_map="p").outputs[0]})
    t.image = bpy.data.images.load(img % 0 if "%" in img else img)
    if "%" in img:
        t.image.source = "SEQUENCE"
        t.image_user.frame_duration, t.image_user.frame_start, t.image_user.frame_offset, t.image_user.use_auto_refresh = n + 1, 0, -1, True
    em = nt.add("ShaderNodeEmission", {"Color": t.outputs[0], "Strength": 1.0})
    nt.link(em.outputs[0], next(q for q in m.node_tree.nodes if q.type == "OUTPUT_MATERIAL").inputs["Surface"])
    a = -w / 2 if not back else w / 2
    p = st.mesh_obj("gallery", [(a, y, -h / 2), (-a, y, -h / 2), (-a, y, h / 2), (a, y, h / 2)], [(0, 1, 2, 3)], m, False, parent)
    for lp, uv in zip(p.data.uv_layers.new(name="p").data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp.uv = uv
    return p


def handheld(c):
    """Somebody else's phone, as seen by the one who was only supposed to look at one picture. hand: {"img": a picture, or one with %04d for every frame, "swipes": [seconds]}."""
    h, n, fps = c["hand"], c.get("frames", 60), 30
    e = st.empty("bigphone", (0, -4.6, 1.50))
    e.rotation_euler = (-.03, 0, .04)
    box("phonebody", (1.06, .10, 2.14), (0, 0, 0), paint((.03, .03, .04), .25, .6), .05, parent=e)
    box("phoneedge", (1.09, .07, 2.17), (0, .01, 0), paint((.55, .12, .10), .35, .5), .04, parent=e)
    for z, k in ((.55, .20), (.25, .14)):
        box("button", (.03, .04, k), (.555, 0, z), paint(STEEL, .25, .4), .01, parent=e)
    screen(h["img"], .97, 2.0, e, -.053, n)
    skin, sleeve = pe.skin(*people_skin(h.get("who", "moose"))), cloth("bigsleeve", h.get("sleeve", (.045, .30, .27)))
    for k in range(4):  # fingers round the left side
        o = capsule("finger", .098, .108, .34, skin, e)
        o.location, o.rotation_euler = (-.545 - .03 * abs(k - 1), -.09, .30 - .215 * k), (0, math.pi / 2 - .10 + .05 * k, 0)
    ball("palm", (.30, .26, .46), skin, (-.66, .20, -.20), e, 32)
    ball("cuff", (.40, .36, .42), sleeve, (-.86, .28, -.96), e, 32)
    th = st.empty("swiper", (.36, -.16, -.52), e)
    a = capsule("bigthumb", .125, .115, .62, skin, th)
    a.location, a.rotation_euler = (.20, -.02, -.26), (.10, -.62, 0)
    ball("nail", (.070, .030, .085), paint((.95, .74, .66), .35, .3), (.19, -.135, -.265), th, 18).rotation_euler.y = -.62
    ball("thumbbase", (.28, .22, .34), skin, (.52, .06, -.70), th, 28)
    ball("cuff2", (.36, .30, .40), sleeve, (.72, .14, -1.18), th, 28)
    for f in range(n + 1):
        u, x, all_ = f / fps, 0.0, sorted(h.get("swipes", []))
        for a, b in zip(all_, all_[1:] + [1e9]):  # over the glass to the left, and back through the air before the next one
            if a <= u < b:
                d = min(.15, .55 * (b - a))
                back = min(.20, b - a - d)
                x = -.52 * st.smooth(min(1, (u - a) / d)) if u < a + d else -.52 * (1 - st.smooth(min(1, (u - a - d) / back)))
        th.location = (.36 + max(-.56, x), -.16 - (.05 if x == 0 else 0), -.52 + .06 * x)
        th.keyframe_insert("location", frame=f)


def people_skin(who):
    return pe.CAST[who]["skin"], pe.SKIN[pe.CAST[who]["skin"]]


def bedroom(c):
    room((.20, .23, .42), planks((.44, .22, .10)))
    window(1.95, 2.45, 2.55, 1.4, 1.5, night=c["night"])
    picture(.05, 2.95, 2.55, .8, 1.0, (.75, .10, .20), 1)
    # the desk with the good monitor
    table(-1.75, 1.9, 2.3, .9, 1.02, (.10, .085, .08))
    e = st.empty("monitor", (-1.75, 2.0, 1.06))
    box("bezel", (1.30, .07, .78), (0, 0, .60), paint(BLACK, .3), .02, parent=e)
    if c.get("broken"):
        box("screen", (1.20, .02, .68), (0, -.035, .60), st.glow("dead", (.03, .02, .06), 1), 0, parent=e)
        rnd, cr, hot = random.Random(4), st.glow("crack", (.75, .85, 1), 2.2), Vector((.16, -.05, .66))
        for i in range(13):
            a, p = TAU * i / 13 + rnd.uniform(-.1, .1), hot.copy()
            pts = [p.copy()]
            for k in range(4):
                p += Vector((math.cos(a + rnd.uniform(-.4, .4)) * .15, 0, math.sin(a + rnd.uniform(-.4, .4)) * .13))
                p.x, p.z = max(-.59, min(.59, p.x)), max(.27, min(.93, p.z))
                pts.append(p.copy())
            st.tube("crack", pts, .0045, cr, e)
        for i, col in enumerate(((1, .1, .3), (.2, 1, .4), (.2, .4, 1), (1, .8, .1))):
            box("line", (.012, .01, .67), (-.48 + .07 * i, -.048, .60), st.glow(f"line{i}", col, 3), 0, parent=e)
    else:
        box("screen", (1.20, .02, .68), (0, -.035, .60), st.glow("screen", (.05, .28, .55), 1.6), 0, parent=e)
        ball("game", (.10, .012, .10), st.glow("g1", (1, .65, .1), 3), (-.2, -.05, .55), e, 20)
        for i in range(4):
            box("game", (.20, .012, .05), (-.4 + .27 * i, -.05, .36 + .05 * (i % 2)), st.glow("g2", (.2, .9, .4), 2), 0, parent=e)
    box("stand", (.10, .08, .24), (0, 0, .12), paint(BLACK), .01, parent=e)
    box("keys", (.72, .24, .04), (-1.80, 1.62, 1.08), paint((.05, .05, .06), .4), .015)
    for i in range(6):
        box("key", (.09, .16, .02), (-2.08 + .115 * i, 1.62, 1.105), st.glow(f"k{i}", ((1, .2, .4), (1, .6, .1), (.3, 1, .4), (.1, .7, 1), (.4, .3, 1), (1, .3, .9))[i], 1.6), .005)
    box("tower", (.30, .70, .74), (-3.10, 1.9, 1.43), paint(BLACK, .3), .03)
    for i in range(2):
        st.tube("fan", [(-3.10 + .10 * math.cos(a), 1.54, 1.27 + .32 * i + .10 * math.sin(a)) for a in (TAU * k / 16 for k in range(18))], .014, st.glow("fan", (.2, .8, 1), 4))
    chair(-1.0, .85, 40, (.70, .05, .07), True)
    # bed
    b, q = soft((.88, .86, .80)), soft((.14, .34, .60))
    box("bedframe", (2.0, 3.0, .34), (2.35, .95, .26), paint(WOOD, .5), .05)
    ball("mattress", (.96, 1.46, .20), b, (2.35, .92, .50), seg=40, p=6)
    ball("quilt", (1.02, 1.05, .19), q, (2.35, .42, .58), seg=40, p=5)
    ball("pillow", (.62, .28, .17), b, (2.35, 1.98, .78), seg=32, p=3)
    box("headboard", (2.1, .14, 1.2), (2.35, 2.42, .7), paint(WOOD, .5), .06)
    st.lathe("rug", [(1e-4, .02), (1.5, .02), (1.54, .0)], soft((.80, .46, .14)), 64).location = (-.2, -.9, 0)
    return dict(marks={"left": (-.82, -.75, 28, None), "right": (.82, -.75, -28, None), "center": (0, -.9, 0, None), "back": (-.2, .5, 10, None), "far": (1.0, .1, -20, None), "front": (0, -2.0, 0, None),
                       "seat1": (-1.0, .80, 30, .64), "seat2": (1.75, -.35, -15, .74), "seat3": (2.5, -.35, -20, .74), "floor": (.05, -1.45, -6, None)},
                wide=((0, -7.4, 1.80), (-.05, 0, 1.08), 45), tree=(.75, 1.9), hang=(2.42, 3.75), gifts=(.6, 1.2), monitor=(-1.75, 1.95, 1.66))


def flames(x, y, z, n, k=1.0, seed=1):
    """A fire that flickers: orange tongues, a yellow heart, and the light they throw."""
    rnd = random.Random(seed)
    for i in range(7):
        q, tall = (i - 3) / 3, rnd.uniform(.75, 1.15) * (1.25 - .55 * abs((i - 3) / 3))
        for name, col, power, s in (("flame", (1, .13, .004), .95, 1.0), ("flamecore", (1, .50, .03), 1.25, .55)):
            o = st.lathe(name, [(1e-4, 0), (.12 * s, .05), (.155 * s, .17), (.12 * s, .36 * s + .06), (.05 * s, .60 * s + .06), (1e-4, .78 * s + .06)], st.glow(name, col, power), 20)
            o.location, o.visible_shadow = (x + q * .42 * k, y - (.16 * k if s < 1 else 0) - .06 * (i % 2), z), False
            a, b = rnd.uniform(0, 6), rnd.uniform(.40, .60)
            for f in range(0, n + 1, 2):
                h = 1 + .20 * math.sin(f * b + a) + .10 * math.sin(f * b * 2.3 + a)
                st.key(o, "scale", f, (k * (1.08 - .12 * h), k * (1.08 - .12 * h), k * tall * h))
                st.key(o, "rotation_euler", f, (0, .16 * math.sin(f * b * .7 + a), 0))
    flicker(st.light("AREA", (x, y - .9, z + .7 * k), (x, y - 4, z), 60 * k, (1, .36, .08), .8), n)


def flicker(lamp, n):
    base = lamp.data.energy
    for f in range(0, n + 1, 2):
        lamp.data.energy = base * (1 + .22 * math.sin(f * .55) + .16 * math.sin(f * 1.31 + 1))
        lamp.data.keyframe_insert("energy", frame=f)


def smoke(x, y, z, n, count=9, wide=.5, k=1.0, drift=0.0, up=1.8, dark=.10):
    """Soft grey puffs on their way to the ceiling."""
    m, nt, bs = st.material("smoke")
    bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value, bs.inputs["Alpha"].default_value = (dark, dark, dark * 1.05, 1), 1, .30
    edge = nt.add("ShaderNodeLayerWeight").outputs["Facing"]  # thick in the middle, nothing at the edge
    nt.link(nt.add("ShaderNodeMapRange", {"Value": edge, "From Min": .15, "From Max": .85, "To Min": .42, "To Max": 0}).outputs[0], bs.inputs["Alpha"])
    rnd = random.Random(8)
    for i in range(count):
        o = ball("puff", (.30 * k, .22 * k, .26 * k), m, (x, y, z), seg=24)
        o.visible_shadow = False
        a, b = i / count, rnd.uniform(-wide, wide)
        for f in range(0, n + 1, 2):
            u = (a + f / 95) % 1
            s = (.35 + 1.5 * u) * min(1, (1 - u) * 6, u * 8)
            st.key(o, "location", f, (x + b * (.4 + u) + drift * u + .06 * math.sin(f / 9 + i), y, z + up * u))
            st.key(o, "scale", f, (s, s, s))


def kitchen(c):
    room((.80, .56, .26), tiles((.80, .78, .72), (.30, .42, .42), .9))
    window(-.35, 2.65, 2.55, 1.5, 1.2, night=c["night"])
    cab, top = paint((.10, .30, .32), .45), paint((.88, .85, .78), .3)
    for i in range(5):
        x = -2.7 + 1.0 * i
        box("cabinet", (.96, .9, 1.0), (x, 2.1, .52), cab, .03)
        ball("knob", .035, paint(GOLD, .3), (x + .33, 1.63, .80), seg=12)
        if i not in (2, 3):
            box("cupboard", (.96, .5, .95), (x, 2.3, 3.25), cab, .03)
            ball("knob", .035, paint(GOLD, .3), (x + .33, 2.03, 2.95), seg=12)
    box("worktop", (5.1, 1.0, .09), (-.7, 2.08, 1.07), top, .02)
    box("fridge", (1.15, 1.0, 2.8), (2.45, 2.05, 1.42), paint((.80, .20, .12), .3, .5), .10)
    for z, h in ((2.25, .55), (1.05, .8)):
        st.tube("handle", [(2.0, 1.50, z - h / 2), (2.0, 1.46, z), (2.0, 1.50, z + h / 2)], .03, paint(STEEL, .25))
    box("doorline", (1.12, .02, .03), (2.45, 1.545, 1.75), paint(BLACK), 0)
    box("stove", (.96, .92, 1.06), (-1.7, 2.09, .55), paint(STEEL, .3), .03)
    st.lathe("pan", [(1e-4, 0), (.24, 0), (.29, .10), (.27, .10), (.23, .02), (1e-4, .02)], paint(BLACK, .35)).location = (-1.7, 2.0, 1.13)
    st.lathe("kettle", [(1e-4, 0), (.18, 0), (.20, .12), (.13, .30), (.03, .34), (1e-4, .36)], paint((.85, .55, .06), .3, .5)).location = (.75, 2.05, 1.12)
    table(0, .1, 2.2, 1.0, 1.0)
    if c.get("fire"):  # nobody said anything
        n = c["frames"]
        flames(-1.7, 1.75, 1.10, n, 1.55, 1)
        flames(-.45, 1.85, 1.10, n, 1.05, 2)
        flames(-2.75, 1.85, 1.10, n, 1.0, 3)
        smoke(-1.6, 1.25, 2.1, n, 12, .9, 1.25)
    return dict(marks={"left": (-.82, -1.15, 28, None), "right": (.82, -1.15, -28, None), "center": (0, .85, 0, None), "back": (-.9, 1.0, 14, None), "far": (1.35, .95, -14, None), "front": (0, -1.9, 0, None),
                       "seat1": (-.6, .55, 5, .66), "seat2": (.6, .55, -5, .66), "seat3": (0, .55, 0, .66), "floor": (.05, -1.75, -6, None)},
                wide=((0, -7.6, 1.95), (0, 0, 1.08), 42), tree=(-3.1, .4), hang=(2.42, 4.0), gifts=(-2.6, -.4), top=(0, -.15, 1.05),
                views={"look": ((-1.0, -5.6, 1.85), (-1.35, 1.6, 1.75), 46)})


def burger(c):
    bare = c.get("bare")  # menu: somebody took one off the wall; all: there is one pen left
    room((.88, .60, .16), tiles((.85, .82, .76), (.60, .06, .05), .8))
    red, w = paint((.66, .035, .03), .35, .3), paint(WHITE, .3)
    box("counter", (6.6, .85, 1.12), (0, .35, .56), red, .05)
    box("counterstripe", (6.62, .87, .16), (0, .35, .74), w, .01)
    box("countertop", (6.8, 1.0, .09), (0, .33, 1.16), paint(STEEL, .25), .03)
    for i in range(3):
        x = (i - 1) * 2.0
        if bare == "all" or bare == "menu" and i == 1:  # the wall is lighter where it hung
            box("gone", (1.85, .02, 1.15), (x, 2.51, 3.45), paint((.97, .86, .58), .8), 0)
            for a in (-.8, .8):
                ball("screw", (.035, .03, .035), paint(STEEL, .3), (x + a, 2.49, 3.92), seg=10)
            continue
        box("menu", (1.85, .10, 1.15), (x, 2.4, 3.45), paint(BLACK, .4), .03)
        box("menulit", (1.72, .02, 1.02), (x, 2.34, 3.45), st.glow("menulit", (.95, .82, .55), .8), 0)
        for k in range(3):
            ball("bun", (.17, .02, .085), st.glow("mb", (.85, .36, .06), 1), (x - .55, 2.32, 3.75 - .30 * k), seg=20)
            box("line", (.80, .015, .055), (x + .22, 2.32, 3.77 - .30 * k), paint((.30, .04, .03)), 0)
    if bare == "all":
        words("BIG", .62, (-.42, 2.38, 4.42), st.glow("neon", (1, .24, .10), 2.4))
        words("N", .62, (.80, 2.38, 4.30), st.glow("neon", (1, .24, .10), 2.4), rot=(math.pi / 2, .5, 0))
        pen = capsule("pen", .022, .022, .30, paint(BLUE, .3), None)
        pen.location, pen.rotation_euler = (.62, -.02, 1.235), (0, math.pi / 2, .5)
        ball("pencap", (.03, .03, .03), paint(BLUE, .3), (.62, -.02, 1.235), seg=12)
    if bare != "all":
        reg = st.empty("register", (1.25, .30, 1.21))
        box("reg", (.52, .46, .22), (0, 0, .11), paint(BLACK, .4), .03, parent=reg)
        box("regscreen", (.46, .05, .34), (0, .12, .44), paint(BLACK, .4), .02, rot=(.25, 0, 0), parent=reg)
        box("regback", (.36, .01, .2), (0, .088, .44), st.glow("regs", (.2, .8, .6), 1.4), 0, rot=(.25, 0, 0), parent=reg)
        box("fryer", (1.6, .7, 1.3), (-2.2, 2.05, .65), paint(STEEL, .25), .04)
        for i in range(2):
            o = box("heat", (.6, .5, .30), (-2.55 + .75 * i, 2.0, 1.40), paint((.90, .62, .12), .6), .06)
        for i in range(3):
            st.lathe("cup", [(1e-4, 0), (.085, 0), (.115, .30), (.125, .31), (1e-4, .33)], w).location = (-1.75 + .32 * i, .35, 1.21)
    if c.get("diner"):
        diner(c)
    seats, more = {}, {}
    if c.get("table"):  # two friends at a table in front of the counter, with whatever is on the tray of the one on the right
        table(0, -1.72, 2.55, .74, .90, (.86, .80, .70))
        for x, turn in ((-.58, 10), (.58, -10)):
            chair(x, -1.02, turn, (.66, .035, .03), h=.62)
        seats = {"seat1": (-.58, -1.07, 13, .62), "seat2": (.58, -1.07, -13, .62)}
        spot = (.36, -1.80, .955)
        more = dict(tray=spot, views={"tray": ((.42, -4.2, 2.35), (.42, -1.76, 1.02), 58)})
        tray(c.get("tray"), spot, c.get("frames", 60))
    return dict(**more, marks={**seats, "left": (-.85, -.95, 26, None), "right": (.85, -.95, -26, None), "center": (0, -1.0, 0, None), "back": (-.35, 1.15, 0, None), "far": (1.25, 1.15, -6, None), "front": (0, -2.1, 0, None),
                       "behind": (0, 1.15, 0, None), "till": (1.2, 1.15, -8, None), "floor": (.05, -1.65, -6, None)}, high={"behind": .22, "till": .22, "back": .22, "far": .22},
                wide=((0, -7.6, 2.0), (0, 0, 1.36), 42), tree=(-2.75, -.6), hang=(2.42, 4.9), gifts=(-2.2, -1.2), top=(0, .1, 1.21))


def classroom(c):
    room((.70, .68, .68), planks((.80, .48, .30), .42), h=4.4)
    ceiling()
    window(-3.3, 2.45, 2.55, 1.9, 2.2, night=c["night"], curtains=False)
    box("blind", (2.2, .16, .55), (-3.3, 2.40, 3.55), paint((.55, .47, .40), .9), .02)
    notes(-1.25, 2.45, 2.54, 1.75, 1.10)
    poster(c.get("board") or "CHESS CLUB", .62, 2.62, 2.54, 1.15, 1.5)
    st.lathe("clock", [(1e-4, .06), (.23, .06), (.24, .075), (.28, .07), (.28, 0)], paint((.16, .10, .07), .5), 40).rotation_euler = (math.pi / 2, 0, 0)
    bpy.data.objects["clock"].location = (1.75, 2.54, 3.30)
    st.lathe("dial", [(1e-4, .01), (.23, .01), (.23, 0)], paint((.88, .82, .70), .6), 40).rotation_euler = (math.pi / 2, 0, 0)
    bpy.data.objects["dial"].location = (1.75, 2.475, 3.30)
    for a, L in ((.5, .16), (2.4, .11)):
        st.tube("hand", [(1.75, 2.45, 3.30), (1.75 + L * math.cos(a), 2.45, 3.30 + L * math.sin(a))], .011, paint(BLACK))
    box("doorframe", (1.36, .10, 2.75), (3.35, 2.52, 1.37), paint((.24, .15, .10), .6), .02)
    box("door", (1.16, .10, 2.62), (3.35, 2.48, 1.31), paint((.13, .20, .23), .6), .02)
    box("doorglass", (.40, .10, .85), (3.45, 2.455, 1.85), paint((.36, .48, .52), .2), .01)
    box("roomsign", (.52, .05, .26), (2.42, 2.52, 2.10), paint((.04, .16, .17), .7), .01)
    words("107", .16, (2.42, 2.485, 2.10), paint((.88, .82, .70), .8, 0), depth=.002)
    rnd = random.Random(3)
    for q in (-1, 1):  # what hangs and stands along the side walls
        for i, (y, col) in enumerate(((-.2, (.03, .22, .24)), (-1.7, (.80, .34, .12)))):
            box("sideframe", (.06, 1.05, 1.35), (q * 4.40, y, 2.75), paint((.22, .11, .06), .6), .015)
            box("sheet", (.02, .93, 1.23), (q * 4.355, y, 2.75), paint((.88, .80, .60), .8, 0), 0)
            for k in range(3):
                box("block", (.01, .62 - .12 * k, .20), (q * 4.34, y, 3.02 - .28 * k), paint(col if k != 1 else (.92, .62, .20), .8, 0), 0)
        for z in (.35, .95):
            box("shelf", (.42, 3.0, .05), (q * 4.18, -.95, z + .55), paint((.62, .36, .17), .5), .01)
            y = -2.35
            while y < .40:
                w, h = rnd.uniform(.06, .12), rnd.uniform(.30, .44)
                box("book", (.28, w, h), (q * 4.18, y + w / 2, z + h / 2 - .02), paint(rnd.choice(((.62, .16, .08), (.04, .24, .24), (.85, .48, .10), (.80, .70, .52), (.12, .14, .26))), .6), .008)
                y += w + .008
        box("shelfbase", (.42, 3.0, .32), (q * 4.18, -.95, .16), paint((.55, .31, .14), .5), .01)
    marks, sets = {}, []
    for i, (x, y) in enumerate(((-1.45, .05), (0, .05), (1.45, .05), (-.75, 1.65), (.75, 1.65))):
        old = set(bpy.data.objects)
        box("desktop", (1.0, .62, .07), (x, y - .55, .92), paint((.80, .52, .26), .5), .03)
        for q in (-1, 1):
            st.tube("deskleg", [(x + q * .42, y - .75, 0), (x + q * .42, y - .75, .88), (x + q * .42, y - .35, .88), (x + q * .42, y - .35, 0)], .025, paint((.10, .11, .13), .5))
        chair(x, y, 0, (.075, .085, .10), h=.60)
        sets.append((x, y, [o for o in bpy.data.objects if o not in old]))
        if i < 3:
            marks[f"seat{i + 1}"] = (x, y - .05, 0, .60)
        else:
            marks[f"seat{i + 1}"] = (x, y - .05, 0, .60)
    if c.get("exam"):  # everybody has the same test in front of them
        for i, (x, y, _) in enumerate(sets):
            a = (-.10, .07, -.05, .12, -.08)[i]
            box("test", (.42, .36, .006), (x, y - .62, .960), paint((.93, .91, .84), .9, 0), 0, rot=(0, 0, a))
            for k in range(4):
                box("testline", (.30 - .07 * (k % 2), .022, .004), (x - .02, y - .50 - .075 * k, .966), paint((.20, .22, .34), .9, 0), 0, rot=(0, 0, a))
    if c.get("gum"):  # the teacher's chair, and what somebody left on it
        chair(0, -1.75, 0, (.10, .22, .34), h=.62)
        pink = paint((.95, .22, .50), .22, .5)
        ball("gum", (.13, .10, .05), pink, (.02, -1.86, .70), seg=28)
        for a, r in ((.4, .11), (2.0, .10), (3.6, .12), (5.2, .10)):
            ball("gum", (.06, .05, .035), pink, (.02 + r * math.cos(a), -1.86 + r * .8 * math.sin(a), .69), seg=18)
        st.tube("strand", [(.02, -1.86, .72), (.05, -1.88, .84), (.03, -1.90, .95)], .014, pink)
    marks.update({"left": (-.66, -1.75, 20, None), "right": (.66, -1.75, -20, None), "center": (0, -1.5, 0, None), "back": (-1.75, -1.15, 24, None), "far": (1.8, -1.25, -24, None), "front": (0, -2.7, 0, None), "beside": (-.24, -1.6, 6, None), "teacher": (1.5, -1.5, -20, None), "floor": (1.5, -2.3, -25, None)})
    return dict(marks=marks, sets=sets, crowd=[("lady", "seat1"), ("guy", "seat5" if c.get("exam") else "seat3"), ("kid", "seat4")], wide=((0, -7.6, 1.65), (0, 0, 1.40), 34), tree=(-3.3, 1.8), hang=(2.42, 3.75), gifts=(-3.0, 1.0),
                views={"look": ((.55, -4.1, 1.75), (0, -1.75, .78), 40)} if c.get("gum") else {})


def store(c):
    room((.16, .40, .44), tiles((.84, .85, .84), (.74, .77, .78), 1.1), side=False)
    rnd = random.Random(7)
    cols = [RED, ORANGE, GOLD, GREEN, TEAL, BLUE, PINK, PURPLE, WHITE]

    def rack(x, y, yaw, n=4, w=2.6):
        e = st.empty("rack", (x, y, 0))
        e.rotation_euler.z = math.radians(yaw)
        box("rackback", (w, .08, 3.0), (0, .30, 1.5), paint((.60, .62, .62), .5), .01, parent=e)
        for k in range(n):
            z = .18 + .72 * k
            box("shelf", (w, .62, .06), (0, 0, z), paint(WHITE, .4), .01, parent=e)
            box("price", (w, .02, .10), (0, -.32, z), paint((.88, .66, .05), .4), 0, parent=e)
            t = -w / 2 + .16
            while t < w / 2 - .12:
                col, kind, r = rnd.choice(cols), rnd.random(), rnd.uniform(.10, .15)
                if kind < .55:
                    h = rnd.uniform(.32, .54)
                    box("goods", (r * 1.85, .30, h), (t + r, -.10, z + h / 2 + .03), paint(col, .4, .2), .015, parent=e)
                    box("goodslabel", (r * 1.3, .012, h * .35), (t + r, -.255, z + h * .55), paint(WHITE if col != WHITE else RED, .5), 0, parent=e)
                else:
                    o = st.lathe("can", [(1e-4, 0), (r * .9, 0), (r * .9, .34), (r * .5, .42), (1e-4, .43)], paint(col, .3, .3), 20, e)
                    o.location = (t + r, -.10, z + .03)
                t += r * 2.15
        return e
    for x in (-2.75, 0, 2.75):
        rack(x, 2.15, 0)
    rack(-3.6, -.1, 78)
    rack(3.6, -.1, -78)
    box("aisle", (1.9, .10, .62), (0, 1.4, 4.05), paint((.03, .28, .16), .4), .03)
    words(c.get("sign") or "AISLE 7", .40, (0, 1.33, 4.05), paint(WHITE, .5))
    for q in (-1, 1):
        st.tube("chain", [(q * .7, 1.4, 4.35), (q * .7, 1.4, 5.6)], .015, paint(STEEL, .3))
    return dict(marks={"left": (-.82, -.75, 28, None), "right": (.82, -.75, -28, None), "center": (0, -.9, 0, None), "back": (.02, .45, 0, None), "far": (1.4, .6, -20, None), "front": (0, -2.0, 0, None), "floor": (.05, -1.5, -6, None)},
                wide=((0, -7.4, 1.80), (0, 0, 1.10), 45), tree=(-2.3, 1.0), hang=(1.7, 3.35), gifts=(-1.7, .6))


def street(c):
    night = c["night"]
    g = box("grass", (40, 14, .1), (0, 4.0, -.06), paint((.16, .40, .08) if c["season"] != "christmas" and not c.get("snow") else (.86, .90, .96), .9, 0), 0)
    box("path", (40, 2.6, .1), (0, -1.2, -.05), paint((.60, .56, .52), .8, 0), .01)
    for i in range(14):
        box("crack", (.03, 2.6, .02), (-9.1 + 1.4 * i, -1.2, .0), paint((.40, .37, .35), .9, 0), 0)
    box("kerb", (40, .22, .14), (0, -2.6, -.03), paint((.72, .70, .66), .8, 0), .03)
    box("road", (40, 6, .1), (0, -5.7, -.12), paint((.10, .10, .115), .9, 0), 0)
    # the house
    wall, tr = paint((.86, .55, .30), .8, 0), paint(WHITE, .5)
    box("house", (6.4, 3, 3.6), (.6, 5.4, 1.8), wall, .02)
    for i in range(9):
        box("board", (6.42, 3.02, .025), (.6, 5.4, .4 * i + .2), paint((.70, .42, .21), .8, 0), 0)
    v = [(-3.1, 3.5, 3.5), (4.3, 3.5, 3.5), (4.3, 7.3, 3.5), (-3.1, 7.3, 3.5), (-3.1, 5.4, 5.6), (4.3, 5.4, 5.6)]
    st.mesh_obj("roof", v, [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)], paint((.30, .08, .07), .8, 0), False)
    box("door", (1.0, .10, 2.1), (.6, 3.86, 1.25), paint((.05, .26, .30), .4, .3), .03)
    ball("doorknob", .055, paint(GOLD, .3), (.95, 3.78, 1.2), seg=14)
    box("step", (1.9, 1.0, .20), (.6, 3.5, .10), paint((.62, .60, .57), .8, 0), .03)
    lit = st.glow("housewin", (1, .66, .28) if night else (.45, .65, .85), 2.2 if night else .9)
    for x in (-1.4, 2.7):
        box("housepane", (1.1, .05, 1.1), (x, 3.87, 1.9), lit, 0)
        for a, b, p, q in ((1.3, .12, 0, .58), (1.3, .12, 0, -.58), (.12, 1.2, .6, 0), (.12, 1.2, -.6, 0), (.06, 1.1, 0, 0), (1.1, .06, 0, 0)):
            box("frame", (a, .12, b), (x + p, 3.84 if a > b else 3.846, 1.9 + q), tr, .015)
    for x in (-1.4, 2.7):
        for i in range(3):
            ball("bush", (.48, .40, .42), paint((.05, .27, .07), .85, 0), (x - .5 + .5 * i, 3.4, .32), seg=20)
    tree(-3.9, 3.0, 1.25)
    tree(5.0, 4.2, 1.5)
    for i in range(12):  # fence
        x = -8.6 + .42 * i
        box("picket", (.22, .06, .95), (x, 1.9, .50), tr, .03) if x < -3.2 else None
    if not c.get("fans"):
        box("mailpost", (.09, .09, 1.0), (2.75, .35, .5), paint(WOOD, .7), .01)
        ball("mailbox", (.20, .34, .17), paint(BLUE, .35, .4), (2.75, .25, 1.12), seg=24, p=3)
    if c.get("snow"):  # and it is still coming down
        rnd, n = random.Random(8), c.get("frames", 60)
        white = paint((.90, .93, .98), .8, 0)
        box("roofsnow", (7.3, .30, .16), (.6, 3.55, 3.60), white, .07)
        for i in range(3):
            ball("bank", (1.5, .45, .26), white, (-3.4 + 3.6 * i, 2.7, .02), seg=24)
        for i in range(110):
            x, y, z, v = rnd.uniform(-4.5, 4.5), rnd.uniform(-3.4, 3.0), rnd.uniform(0, 5.5), rnd.uniform(.55, .95)
            o = ball("flake", rnd.uniform(.016, .032), white, (x, y, z), seg=8)
            for f in range(0, n + 6, 6):  # falls below the ground and starts again above the picture
                o.location = (x + .12 * math.sin(f * .06 + i), y, z - v * f / 30)
                o.keyframe_insert("location", frame=f)
    if night:
        st.world_color((.012, .02, .07), 1.0)
    if c.get("yard"):
        front_yard(c)
        more_yard(c)
    if c.get("car"):
        family_car(-1.95, .75)
    if c.get("jar"):  # what fell out on the way
        red = paint((.62, .05, .02), .25, .5)
        x, y, old = *c["jar"], set(bpy.data.objects)
        ball("sauce", (.34, .25, .020), red, (x, y, .012), seg=36)
        for i, (a, b, r) in enumerate(((.38, .10, .10), (-.36, -.10, .13), (.10, -.30, .09), (-.16, .26, .08), (.52, -.12, .05), (-.54, .06, .05))):
            ball("splat", (r, r * .8, .016), red, (x + a, y + b, .010), seg=20)
        ball("jarlow", (.10, .10, .07), paint((.70, .85, .85), .08, .8), (x - .03, y + .02, .06), seg=24, p=3)
        ball("jarlid", (.085, .085, .020), paint((.90, .75, .15), .3, .4), (x + .30, y - .16, .03), seg=24, p=4)
        for i in range(7):
            a = i * .95
            st.mesh_obj("shard", [(0, 0, 0), (.09, .01, .01), (.03, .02, .10)], [(0, 1, 2)], paint((.75, .92, .92), .06, .8), False).location = (x + (.16 + .05 * (i % 3)) * math.cos(a), y + .17 * math.sin(a), .02)
        if at := c.get("crash"):  # the second at which it hits the ground; until then it is still a whole jar
            hit, glass = round(at * 30), paint((.70, .85, .85), .08, .8)
            for o in set(bpy.data.objects) - old:
                size = o.scale.copy()
                for f, k in ((0, .001), (hit - 1, .001), (hit + (3 if o.name.startswith(("sauce", "splat")) else 1), 1)):
                    o.scale = size * k
                    o.keyframe_insert("scale", frame=f)
            e = st.empty("wholejar", (x, y, .75))
            ball("jar", (.10, .10, .13), red, (0, 0, 0), e, 24, 3)
            ball("jartop", (.088, .088, .03), paint((.90, .75, .15), .3, .4), (0, 0, .14), e, 24, 4)
            for f in range(0, hit + 2):
                k = max(0, f - (hit - 14)) / 14
                e.location, e.rotation_euler = (x - .22 * (1 - min(1, k)), y, .95 - .80 * min(1, k * k)), (1.9 * k, .6 * k, 0)
                e.scale = (1.35, 1.35, 1.35) if hit - 14 <= f < hit else (.001, .001, .001)
                e.keyframe_insert("location", frame=f)
                e.keyframe_insert("rotation_euler", frame=f)
                e.keyframe_insert("scale", frame=f)
    if c.get("heap"):  # all of it, on the ground, at once
        rnd = random.Random(4)
        for i in range(17):
            a, r = -3.1 + i * .40, .42 + .24 * (i % 3)
            e = grocery(i, None, True)
            e.location = (c["heap"][0] + r * 1.15 * math.cos(a), c["heap"][1] + .8 * r * math.sin(a) - .12, 0)
            e.scale = (1.35, 1.35, 1.35)
            e.rotation_euler = (rnd.uniform(-.15, .15), rnd.uniform(-.25, .25), rnd.uniform(-1.5, 1.5))
            if i % 4 == 1:
                e.rotation_euler.x, e.location.z = -1.35, .17
            if at := c.get("drop"):  # let go of at this second: they fall from his arms and bounce once
                end, turn = e.location.copy(), e.rotation_euler.copy()
                up = Vector((c["heap"][0] + (-1 if i % 2 else 1) * (.35 + .05 * (i % 5)), c["heap"][1] + .25, .55 + .06 * (i % 4)))
                for f in range(0, c.get("frames", 60) + 1):
                    u = (f / 30 - at - .012 * i) / .30
                    k = min(1, max(0, u))
                    hop = .10 * math.sin(math.pi * min(1, (u - 1) / .6)) if u > 1 else 0
                    e.location = (up.x + (end.x - up.x) * k, up.y + (end.y - up.y) * k, up.z + (end.z - up.z) * k * k + hop)
                    e.rotation_euler = [a * k for a in turn]
                    e.keyframe_insert("location", frame=f)
                    e.keyframe_insert("rotation_euler", frame=f)
        for i in range(9):  # oranges roll away
            o = ball("orange", .065, paint((.95, .42, .03), .5), (c["heap"][0] + rnd.uniform(-1.25, 1.25), c["heap"][1] - rnd.uniform(.55, 1.05), .065), seg=18)
            if at := c.get("drop"):
                end = o.location.copy()
                for f in range(0, c.get("frames", 60) + 1):
                    k = max(0, f / 30 - at - .22)
                    w = 1 - math.exp(-k * 2.2)
                    o.location = (c["heap"][0] + (end.x - c["heap"][0]) * (.35 + .65 * w), c["heap"][1] - .2 + (end.y - c["heap"][1] + .2) * w, .065)
                    o.scale = (1, 1, 1) if k > 0 else (.001, .001, .001)
                    o.keyframe_insert("location", frame=f)
                    o.keyframe_insert("scale", frame=f)
    if c.get("sign"):  # not a house today
        box("signboard", (2.9, .10, .72), (.6, 3.78, 2.86), paint((.04, .16, .34), .4, .2), .03)
        words(c["sign"], .46, (.6, 3.71, 2.86), paint((.95, .80, .40), .4))
    if c.get("fans"):  # the best party anybody has ever seen
        n = c.get("frames", 60)
        spots = [(-1.5, 1.15), (-.75, 1.45), (.05, 1.2), (.75, 1.55), (-2.15, 1.0), (-3.2, 2.5), (-2.5, 1.7), (-1.75, 2.6), (-1.1, 1.9), (1.35, 2.6), (1.95, 1.9), (3.35, 2.5), (-3.9, 1.6), (-.35, 2.9), (4.1, 1.8), (2.7, 3.0)]
        fans([(x, y, .58, -math.pi / 2) for x, y in spots], c, True)
        horse(2.75, .95, .95, .95, n)
        cols = ((1, .3, .5), (.3, .8, 1), (1, .8, .2), (.5, 1, .4))
        pts = [(-4.2 + .28 * i, 1.9, 3.15 - .24 * abs(math.sin(i * math.pi / 6))) for i in range(31)]
        st.tube("wire", pts, .012, paint(BLACK, .8, 0))
        for i, p in enumerate(pts):
            ball("bulb", (.06, .06, .08), st.glow(f"party{i % 4}", cols[i % 4], 5), (p[0], p[1], p[2] - .08), seg=10)
        for i, x in enumerate((-2.6, 1.0, 3.4)):
            st.light("POINT", (x, 1.4, 2.6), (x, 2, 0), 60, cols[i], .3)
    if c.get("search"):  # they brought the helicopter
        helicopter(c.get("frames", 60))
    if c.get("cop"):  # a police car on the lawn
        e = st.empty("policecar", (-2.75, 1.35, 0))
        body, white, dark = paint((.03, .04, .09), .25, .6), paint((.86, .87, .88), .3, .5), paint((.05, .06, .08), .15, .6)
        ball("body", (1.35, .62, .42), body, (0, 0, .62), e, 40, 5)
        ball("cabin", (.72, .54, .40), white, (.05, 0, 1.12), e, 36, 4)
        ball("glass", (.62, .56, .24), dark, (.05, 0, 1.18), e, 36, 4)
        box("doorwhite", (.95, 1.26, .42), (.05, 0, .68), white, .04, parent=e)
        for a in (-.82, .82):
            for q in (-1, 1):
                ball("wheel", (.27, .10, .27), dark, (a, q * .56, .27), e, 28, 3)
                ball("hub", (.12, .11, .12), white, (a, q * .565, .27), e, 18)
        for q, col in ((-1, (1, .06, .04)), (1, (.08, .20, 1))):
            ball("siren", (.17, .13, .09), st.glow(f"siren{q}", col, 7), (.05 + q * .20, 0, 1.56), e, 18)
            st.light("POINT", (-2.7 + q * .3, .7, 1.8), (0, 0, 0), 45, col, .2)
    return dict(marks={"left": (-.82, -.85, 28, None), "right": (.82, -.85, -28, None), "center": (0, -.9, 0, None), "back": (.02, .45, 0, None), "far": (1.8, .9, -20, None), "front": (0, -2.0, 0, None), "door": (.6, 3.25, 0, None), "boot": (.02, -.55, 6, None), "byboot": (1.55, -.50, -22, None), "way": (-.30, -1.75, 4, None), "behind": (.95, .30, -14, None), "doorl": (.10, 2.35, 12, None), "doorr": (1.55, 2.35, -20, None), "floor": (.05, -1.5, -6, None)},
                wide=((0, -7.8, 1.65), (0, 0, 1.12), 44), tree=(-2.2, 1.6), hang=(3.80, 3.5), gifts=(-1.7, 1.1), outside=True,
                views={"horse": ((2.9, -4.2, 1.70), (2.45, .8, 1.42), 46), "party": ((-.5, -4.6, 1.95), (-.4, 1.4, 1.22), 34)} if c.get("fans") else {"look": ((-.2, -10.2, 1.5), (.2, 0, 3.0), 34)} if c.get("search") else {})


def car(c):
    """Seen through the windscreen: two front seats, one in the back."""
    if c.get("roadside"):
        return roadside(c)
    night = c["night"]
    st.world_color((.012, .02, .07) if night else (.45, .68, .95), 1.0 if night else .9)
    body, inn, trim = paint((.70, .05, .05), .25, .6), soft((.20, .17, .16)), paint((.045, .045, .05), .5)
    # the street outside goes by
    e = st.empty("outside")
    box("road", (30, 60, .1), (0, 20, -.4), paint((.11, .11, .125), .9, 0), 0)
    for q in (-1, 1):
        for i in range(12):
            tree(q * (5.2 + (i % 3) * .7), 5 + i * 5.0, 1.2)
            for o in bpy.context.scene.collection.objects:
                if o.name.startswith(("trunk", "leaves")) and not o.parent:
                    o.parent = e
    grass = paint((.16, .40, .08), .9, 0)
    for q in (-1, 1):
        box("verge", (14, 60, .1), (q * 11, 20, -.36), grass, 0)
    st.key(e, "location", 0, (0, 0, 0))
    st.key(e, "location", c["frames"], (0, c["frames"] / 30 * 3.2, 0))
    seat = .58
    for x in (-.82, .82):
        ball("seat", (.52, .50, .20), inn, (x, .15, .40), seg=36, p=4)
        ball("seatback", (.50, .20, .72), inn, (x, .66, 1.05), seg=36, p=4)
        ball("rest", (.27, .13, .19), inn, (x, .72, 2.06), seg=28, p=3)
    ball("rear", (1.5, .45, .22), inn, (0, 1.75, .55), seg=40, p=6)
    ball("rearback", (1.5, .2, .55), inn, (0, 2.25, 1.15), seg=40, p=6)
    for q in (-1, 1):
        box("door", (.16, 3.4, .95), (q * 1.62, .7, .62), body, .06)
        box("doorin", (.05, 3.3, .8), (q * 1.52, .7, .62), trim, .02)
        for y0, y1 in ((-1.0, -.55), (1.05, 1.15), (2.35, 2.05)):
            st.tube("pillar", [(q * 1.60, y0, 1.05), (q * 1.36, y1, 2.75)], .075, body)
        st.tube("roofrail", [(q * 1.36, -.6, 2.76), (q * 1.36, 2.1, 2.76)], .09, body)
    ball("roof", (1.42, 1.5, .10), body, (0, .75, 2.82), seg=40, p=6)
    ball("dash", (1.58, .36, .20), trim, (0, -1.02, .84), seg=44, p=4)
    st.light("AREA", (0, .35, 2.55), (0, 1.75, 1.2), 26, (1, .90, .78), .8)  # so the back seat is not a cave
    # the bonnet: friendly round lights, a grille that smiles, a number plate
    ball("bonnet", (1.60, .72, .34), body, (0, -1.72, .52), seg=48, p=5)
    ball("nose", (1.62, .40, .40), body, (0, -2.06, .24), seg=48, p=5)
    ball("bumper", (1.66, .13, .11), paint((.62, .64, .68), .22, .5), (0, -2.46, .02), seg=40, p=5)
    for q in (-1, 1):
        ball("lamp", (.23, .10, .23), st.glow("lamp", (1, .86, .55), 1.6 if night else .75), (q * 1.12, -2.40, .40), seg=28)
        st.tube("lampring", [(q * 1.12 + .24 * math.cos(a), -2.43, .40 + .24 * math.sin(a)) for a in (TAU * k / 24 for k in range(26))], .030, paint((.62, .64, .68), .22, .5))
        o = capsule("tyre", .36, .36, .30, paint(BLACK, .8))
        o.rotation_euler, o.location = (0, math.pi / 2, 0), (q * 1.52 - .15, -1.72, -.02)
    st.tube("grille", [(.62 * math.cos(a), -2.47 + .05 * abs(math.cos(a)), .44 + .22 * math.sin(a)) for a in (math.pi + math.pi * k / 16 for k in range(17))], .035, trim)
    box("plate", (.56, .03, .17), (0, -2.60, .03), paint(WHITE, .5), .02)
    st.tube("wheel", [(-.82 + .33 * math.cos(a), -.66 - .10 * math.sin(a), 1.10 + .31 * math.sin(a)) for a in (TAU * k / 24 for k in range(26))], .042, paint(BLACK, .35))
    ball("hub", (.10, .05, .09), paint(BLACK, .35), (-.82, -.66, 1.10), seg=20)
    st.tube("hubbar", [(-1.12, -.66, 1.10), (-.52, -.66, 1.10)], .035, paint(BLACK, .35))
    box("mirror", (.50, .05, .15), (0, -.55, 2.50), trim, .03)
    ball("dice", .075, paint(PINK, .5), (0.02, -.55, 2.22), seg=16, p=5)
    st.tube("string", [(0, -.55, 2.44), (0.02, -.55, 2.28)], .006, paint(WHITE))
    return dict(marks={"driver": (-.82, .20, 0, seat), "seat1": (-.82, .20, 0, seat), "passenger": (.82, .20, 0, seat), "seat2": (.82, .20, 0, seat), "seat3": (0, 1.72, 0, .75), "back": (0, 1.72, 0, .75)},
                wide=((0, -6.4, 1.70), (0, 0, 1.38), 50), tree=None, hang=None, gifts=None, outside=True, inside_car=True)


def stands(c):
    """What the lens at the side of the court looks at: three rows of benches along the wall."""
    wood, dark = paint((.80, .46, .20), .4, .2), paint((.16, .17, .20), .6)
    box("pad", (.10, 11, 1.5), (-5.42, -2, .95), paint((.05, .13, .30), .6), .03)
    box("stripe", (.02, 11, .16), (-5.42, -2, 1.86), paint((.62, .06, .05), .5), 0)
    for i in range(3):
        box("bench", (.62, 8.6, .10), (-3.75 - .62 * i, -2.6, .42 + .42 * i), wood, .02)
        box("riser", (.05, 8.6, .40 + .42 * i), (-3.47 - .62 * i, -2.6, .20 + .21 * i), dark, 0)
    fans([(-3.80 - .62 * i, -6.4 + .84 * j, .47 + .42 * i, 0) for i in range(3) for j in range(10)], c)


def fans(seats, c, stand=False):
    """People who care a lot, on every (x, y, height, turn): in the stands, or on their feet at a party."""
    rnd = random.Random(8)
    skins = [(.80, .52, .36), (.42, .22, .12), (.62, .36, .20), (.88, .62, .46), (.26, .13, .07)]
    tops = [(.80, .10, .08), (.80, .10, .08), (.08, .22, .55), (.86, .84, .78), (.90, .55, .08), (.10, .40, .30)]
    hairs = [(.05, .03, .02), (.30, .14, .05), (.70, .42, .14), (.62, .20, .05)]
    eye, dot = paint((.90, .88, .85), .3), paint((.01, .01, .01), .3)
    n = c.get("frames", 60)
    for x, y, z, turn in seats:
        if rnd.random() > .16:
            o = st.empty("fan", (x, y, z))
            o.rotation_euler.z = turn + rnd.uniform(-.15, .15)
            skin, hair = paint(rnd.choice(skins), .5), paint(rnd.choice(hairs), .6)
            top = paint(rnd.choice(tops), .8)
            for r, m, at in (((.19, .23, .30), top, (0, 0, .28)), ((.27, .29, .29), skin, (0, 0, .82)), ((.30, .325, .27), hair, (-.075, 0, .955)), ((.13, .09, .09), top, (.12, .11, .06)), ((.13, .09, .09), top, (.12, -.11, .06))):
                ball("fan", r, m, at, o, 20)
            for q in (-1, 1):
                ball("fan", .062, eye, (.235, q * .095, .84), o, 12)
                ball("fan", .030, dot, (.288, q * .090, .845), o, 10)
            up = rnd.random() < .45
            for q in (-1, 1):
                a = ball("fan", (.065, .065, .20), top, (.04, q * (.27 if up else .23), .72 if up else .30), o, 12)
                a.rotation_euler.x = -q * (.35 if up else -.2)
            if stand:
                for q in (-1, 1):
                    ball("fan", (.085, .085, .36), paint(rnd.choice(((.05, .07, .16), (.10, .09, .08), (.30, .22, .13))), .8), (0, q * .11, -.22), o, 14)
            v, p = rnd.uniform(8, 13), rnd.uniform(0, 6)
            for f in range(0, n + 1, 1):
                o.location.z = z + (.07 if up else .02) * abs(math.sin(f / 30 * v + p))
                o.keyframe_insert("location", index=2, frame=f)


MARKS = {"driver": (-.82, .20, 0, .58), "seat1": (-.82, .20, 0, .58), "passenger": (.82, .20, 0, .58), "seat2": (.82, .20, 0, .58), "seat3": (0, 1.72, 0, .75), "back": (0, 1.72, 0, .75)}


def roadside(c):
    """What the people in the car see: a cow, a road sign or the light on the dashboard. Nobody from the cast is in it."""
    what, n = c["roadside"], c["frames"]
    if what == "fuel":
        trim, face_ = paint((.045, .045, .05), .5), paint((.012, .012, .016), .35)
        box("panel", (9, .3, 9), (0, .60, 1.4), paint((.10, .085, .08), .7), .05)
        ball("hood", (1.62, .55, 1.30), trim, (0, .42, 1.62), seg=48, p=4)
        ball("glass", (1.40, .10, 1.08), face_, (0, -.14, 1.62), seg=48, p=4)
        white, red = st.glow("tick", (.95, .95, .90), 1.1), st.glow("fuel", (1, .015, .01), 1.5)
        cx, cz, r = 0, 1.72, .78
        for i in range(9):  # E to F
            a = math.radians(160 - 17.5 * i)
            st.tube("tick", [(cx + q * math.cos(a), -.26, cz + q * math.sin(a)) for q in ((r - (.16 if i % 4 == 0 else .09)), r)], .020 if i % 4 else .030, red if i < 2 else white)
        words("E", .26, (-.52, -.27, 1.72), red)
        words("F", .26, (.52, -.27, 1.72), white)
        a = [math.radians(166), math.radians(163)]
        nd = st.empty("needle", (cx, -.30, cz))
        st.tube("needle", [(0, 0, 0), (.62, 0, 0)], .026, paint((.95, .35, .03), .4), nd)
        for f in range(0, n + 1, 3):  # it trembles at the very bottom
            st.key(nd, "rotation_euler", f, (0, -(a[0] if f // 3 % 2 else a[1]), 0))
        ball("cap", (.10, .07, .10), trim, (cx, -.32, cz), seg=20)
        e = st.empty("warning", (0, -.28, 1.22))
        box("pump", (.25, .03, .37), (-.46, 0, 0), red, .02, parent=e)
        box("pumpglass", (.15, .02, .12), (-.46, -.02, .09), face_, .005, parent=e)
        st.tube("hose", [(-.33, 0, .09), (-.25, 0, .03), (-.25, 0, -.12), (-.31, 0, -.15)], .02, red, e)
        words("FUEL", .62, (.20, 0, 0), red, parent=e)
        for f in range(0, n + 1):  # off for a moment, then it blinks
            on = f >= 8 and (f - 8) % 16 < 10
            e.scale = (1, 1, 1) if on else (.001, .001, .001)
            e.keyframe_insert("scale", frame=f)
        return dict(marks=MARKS, wide=((0, -5.2, 1.75), (0, 0, 1.50), 58), tree=None, hang=None, gifts=None, outside=False,
                    views={"look": ((.25, -5.0, 1.75), (0, 0, 1.20), 58)})
    grass, wood = paint((.16, .40, .08), .9, 0), paint((.60, .38, .19), .8)
    box("meadow", (60, 60, .1), (0, 24, -.05), grass, 0)
    box("road", (60, 3.0, .1), (0, -3.6, -.02), paint((.11, .11, .125), .9, 0), 0)
    for x, y, k in ((-5.0, 9, 1.5), (4.4, 10, 1.6), (-1.6, 14, 1.7), (8, 13, 1.7), (-9, 13, 1.7)):
        tree(x, y, k)
    if what == "sign":  # it says more than he wants to know
        blue, white = paint((.02, .13, .50), .35, .4), paint(WHITE, .4)
        for q in (-.85, .85):
            capsule("post", .07, .07, 2.2, paint(STEEL, .4)).location = (q, .12, 2.1)
        box("signedge", (3.02, .08, 1.62), (0, 0, 2.05), white, .10)
        box("signface", (2.88, .08, 1.48), (0, -.03, 2.05), blue, .08)
        words("BIENVENUE!", .86, (0, -.09, 2.36), white)
        words("VOUS \u00caTES PERDUS", .56, (0, -.09, 1.74), white)
        return dict(marks=MARKS, wide=((0, -7.6, 1.6), (0, 0, 1.55), 50), tree=None, hang=None, gifts=None, outside=True,
                    views={"look": ((-.5, -8.4, 1.35), (0, 0, 1.50), 50)})
    for x in range(-6, 7):  # a fence behind the cow
        box("fencepost", (.13, .13, 1.05), (x * 1.5, 2.3, .5), wood, .03)
    for z in (.45, .85):
        box("rail", (20, .07, .13), (0, 2.25, z), wood, .03)
    cow(.35, .4, n)
    return dict(marks=MARKS, wide=((0, -6.0, 1.7), (0, 0, 1.2), 50), tree=None, hang=None, gifts=None, outside=True,
                views={"look": ((-.40, -4.4, 1.55), (-.15, 0, 1.22), 50)})


def cow(x, y, n=60):
    """She watches the car go by, and she is not happy about it."""
    e = st.empty("cow", (x, y, 0))
    coat, patch, pink, dark, horn = paint((.90, .88, .83), .6), paint((.06, .045, .04), .65), paint((.92, .50, .46), .5), paint((.03, .025, .02), .7), paint((.80, .68, .48), .4)
    ball("barrel", (.92, .46, .50), coat, (.42, .25, 1.12), e, 40, 3)
    for q, z, r in ((.80, 1.28, .30), (.15, 1.00, .22), (1.12, .98, .19)):
        ball("patch", (r, .10, r * .85), patch, (q, -.165 + .10 * abs(q - .42), z), e, 24)
    for a, b in ((-.18, .02), (-.18, .48), (1.02, .02), (1.02, .48)):
        capsule("leg", .13, .10, .62, coat, e).location = (a, b, .82)
        ball("hoof", (.125, .13, .10), dark, (a, b, .10), e, 18)
    ball("udder", (.20, .16, .13), pink, (.80, .10, .66), e, 20)
    st.tube("tail", [(1.32, .3, 1.40), (1.46, .3, 1.20), (1.46, .3, .85)], .035, coat, e)
    ball("tuft", (.07, .07, .13), patch, (1.46, .3, .76), e, 16)
    h = st.empty("cowhead", (-.46, -.32, 1.62), e)
    ball("skull", (.33, .29, .36), coat, (0, 0, 0), h, 36)
    ball("blaze", (.20, .10, .24), patch, (.17, -.205, .12), h, 24)
    ball("muzzle", (.30, .22, .19), pink, (0, -.20, -.25), h, 32)
    for q in (-1, 1):
        ball("nostril", (.035, .02, .045), dark, (q * .11, -.405, -.21), h, 14)
        ball("eye", (.115, .07, .135), paint(WHITE, .2), (q * .155, -.265, .08), h, 24)
        ball("ear", (.20, .06, .10), coat, (q * .44, .02, .12), h, 20).rotation_euler.y = q * .30
        ball("earin", (.13, .03, .06), pink, (q * .45, -.045, .11), h, 16).rotation_euler.y = q * .30
        ball("horn", (.055, .055, .13), horn, (q * .20, .02, .38), h, 16).rotation_euler.y = q * .25
        st.tube("brow", [(q * .25, -.31, .225), (q * .16, -.335, .28), (q * .07, -.33, .325)], .022, dark, h)  # up in the middle: worried
    st.tube("mouth", [(.10 * math.cos(a), -.415 + .02 * abs(math.cos(a)), -.385 + .045 * math.sin(a)) for a in (math.pi * k / 10 for k in range(11))], .012, dark, h)
    pupils = [ball("pupil", (.058, .03, .072), paint(BLACK, .15), (q * .155, -.325, .07), h, 18) for q in (-1, 1)]
    shine = [ball("shine", (.018, .012, .022), st.glow("shine", (1, 1, 1), 1.0), (q * .155 - .02, -.352, .10), h, 10) for q in (-1, 1)]
    for f in range(0, n + 1, 2):  # the head follows the car from one side to the other
        u = st.smooth(min(1, max(0, f / max(1, n * .75))))
        st.key(h, "rotation_euler", f, (0, .05 * math.sin(f / 9), -.42 + .84 * u))
        for i, q in enumerate((-1, 1)):
            st.key(pupils[i], "location", f, (q * .155 - .04 + .08 * u, -.325, .07))
            st.key(shine[i], "location", f, (q * .155 - .06 + .08 * u, -.352, .10))
    return e


def helicopter(n):
    """Over the roof at night, with a light that looks for somebody."""
    e = st.empty("helicopter", (0, 1.9, 5.55))
    body, white, dark = paint((.06, .20, .62), .25, .6), paint((.86, .87, .88), .3, .5), paint((.16, .18, .22), .3, .6)
    st.light("AREA", (-1.5, -2.5, 7.5), (0, 2.2, 5.5), 160, (.75, .85, 1), 1.5)
    ball("cabin", (.95, .52, .52), body, (0, 0, 0), e, 40, 3)
    ball("glass", (.50, .46, .36), paint((.35, .55, .75), .08, .8), (-.55, -.06, .08), e, 32, 3)
    boom = capsule("boom", .17, .08, 1.75, body, e)
    boom.rotation_euler, boom.location = (0, -math.pi / 2, 0), (.65, 0, .14)
    box("fin", (.30, .06, .55), (2.42, 0, .32), white, .03, parent=e)
    box("stripe", (.9, 1.06, .10), (.12, 0, -.05), white, .02, parent=e)
    words("POLICE", .22, (.22, -.545, .14), white, parent=e)
    capsule("mast", .05, .05, .22, dark, e).location = (0, 0, .72)
    for q in (-1, 1):
        st.tube("skid", [(-.85, q * .42, -.66), (-.7, q * .42, -.74), (.7, q * .42, -.74)], .035, dark, e)
        for x in (-.4, .4):
            st.tube("strut", [(x, q * .28, -.42), (x, q * .42, -.74)], .028, dark, e)
        ball("nav", (.05, .05, .05), st.glow(f"nav{q}", (1, .05, .03) if q < 0 else (.1, 1, .2), 6), (0, q * .53, -.20), e, 10)
    rotor, tail = st.empty("rotor", (0, 0, .76), e), st.empty("tailrotor", (2.45, -.08, .30), e)
    box("blade", (4.0, .16, .025), (0, 0, 0), dark, .01, parent=rotor)
    box("blade", (.16, 4.0, .025), (0, 0, 0), dark, .01, parent=rotor)
    box("blade", (.07, .02, .70), (0, 0, 0), dark, .005, parent=tail)
    lamp = st.empty("searchlight", (-.35, -.20, -.55), e)
    ball("lamp", (.15, .15, .13), st.glow("search", (1, .97, .85), 9), (0, 0, 0), lamp, 18)
    m, nt, bs = st.material("beam")
    bs.inputs["Base Color"].default_value = (1, .96, .80, 1)
    bs.inputs["Emission Color"].default_value = (1, .95, .75, 1)
    bs.inputs["Emission Strength"].default_value = .35
    bs.inputs["Alpha"].default_value = .16
    st.lathe("beam", [(.12, 0), (1.25, -5.5)], m, parent=lamp).visible_shadow = False
    sp = st.light("SPOT", (0, 0, 0), (0, 0, -1), 1500, (1, .95, .80), .1, spot=.48)
    sp.parent = lamp
    for f in range(0, n + 1):
        st.key(e, "location", f, (.25 * math.sin(f / 38), 1.9, 5.55 + .08 * math.sin(f / 9)))
        st.key(e, "rotation_euler", f, (.02 * math.sin(f / 13), -.04, 0))
        st.key(rotor, "rotation_euler", f, (0, 0, f * .93))
        st.key(tail, "rotation_euler", f, (0, f * 1.1, 0))
        st.key(lamp, "rotation_euler", f, (-.34, .34 * math.sin(f / 20 - .9), 0))


def horse(x, y, turn=0.0, k=1.0, n=60):
    """There is no reason for the horse."""
    e = st.empty("horse", (x, y, 0))
    e.scale, e.rotation_euler.z = (k,) * 3, turn
    coat, dark, pale = paint((.36, .16, .06), .6, .1), paint((.05, .025, .015), .8), paint((.80, .66, .50), .6)
    ball("barrel", (.62, .30, .34), coat, (0, 0, 1.12), e, 36)
    for a, b in ((-.40, -.15), (-.40, .15), (.40, -.15), (.40, .15)):
        capsule("leg", .10, .065, .72, coat, e).location = (a, b, .92)
        ball("hoof", (.085, .085, .08), dark, (a, b, .08), e, 16)
    neck = capsule("neck", .22, .15, .62, coat, e)
    neck.location, neck.rotation_euler = (-.48, 0, 1.22), (0, math.radians(180 - 28), 0)
    h = st.empty("horsehead", (-.80, 0, 1.92), e)
    ball("skull", (.24, .17, .19), coat, (0, 0, 0), h, 28)
    ball("nose", (.19, .13, .13), pale, (-.27, 0, -.09), h, 24)
    for q in (-1, 1):
        ball("eye", (.055, .035, .06), paint(WHITE, .2), (-.10, q * .145, .07), h, 16)
        ball("pupil", (.030, .02, .035), paint(BLACK, .2), (-.115, q * .172, .07), h, 12)
        ball("ear", (.045, .035, .10), coat, (.08, q * .09, .22), h, 14)
        ball("nostril", .022, dark, (-.42, q * .055, -.07), h, 10)
    for i in range(7):
        ball("mane", (.10, .055, .13), dark, (.10 + .055 * i - .02, 0, .16 - .13 * i), h, 14)
    capsule("tail", .09, .04, .62, dark, e).location = (.62, 0, 1.22)
    for f in range(0, n + 1):  # nods along to the music
        h.rotation_euler.y = .12 * math.sin(f / 30 * 6)
        h.keyframe_insert("rotation_euler", index=1, frame=f)
    return e


def gym(c):
    """A school gym: a shining floor with lines, benches along the wall, a hoop and a scoreboard."""
    room((.62, .60, .56), planks((.62, .33, .13), .30), w=11.0, d=10.5 if c.get("court") else 6.2, back=3.4, open_=bool(c.get("court")))
    line, red = paint(WHITE, .4, .2), paint((.62, .06, .05), .5)
    for x in (-1.55, 1.55):
        box("lane", (.07, 3.4, .012), (x, 1.5, .004), line, 0)
    box("lane", (3.17, .07, .012), (0, -.20, .004), line, 0)
    box("key", (3.03, 3.35, .008), (0, 1.5, .003), paint((.60, .10, .06), .35, .3), 0)
    st.tube("arc", [(1.55 * math.cos(math.pi + a), -.20 + 1.35 * math.sin(math.pi + a), .008) for a in (math.pi * i / 24 for i in range(25))], .032, line)
    box("pad", (11, .10, 1.5), (0, 3.30, .95), paint((.05, .13, .30), .6), .03)
    for i in range(9):
        box("padseam", (.02, .02, 1.5), (-4.4 + 1.1 * i, 3.24, .95), paint((.02, .06, .16), .7), 0)
    box("stripe", (11, .02, .16), (0, 3.33, 1.86), red, 0)
    # the hoop
    box("backboard", (1.75, .07, 1.12), (0, 2.55, 3.42), paint((.86, .88, .90), .2, .5), .03)
    for a, b, x, z in ((1.75, .06, 0, 3.96), (1.75, .06, 0, 2.88), (.06, 1.12, -.86, 3.42), (.06, 1.12, .86, 3.42), (.62, .05, 0, 3.52), (.62, .05, 0, 3.08), (.05, .48, -.29, 3.30), (.05, .48, .29, 3.30)):
        box("boardline", (a, .02, b), (x, 2.505, z), red, 0)
    box("arm", (.14, .9, .14), (0, 3.0, 3.35), paint((.12, .12, .13), .5), .02)
    ring = [(.29 * math.cos(a), 2.16 + .29 * math.sin(a), 3.02) for a in (TAU * i / 28 for i in range(30))]
    st.tube("rim", ring, .024, paint((.95, .28, .04), .35, .3))
    for i in range(12):
        a, b = TAU * i / 12, TAU * (i + 1) / 12
        for s in (0, 1):
            p, q = (a, b) if s else (b, a)
            st.tube("net", [(.28 * math.cos(p), 2.16 + .28 * math.sin(p), 3.0), (.22 * math.cos((p + q) / 2), 2.16 + .22 * math.sin((p + q) / 2), 2.78), (.17 * math.cos(q), 2.16 + .17 * math.sin(q), 2.58)], .008, line)
    if c.get("finish"):  # a finish line, taped on by somebody who means it
        for i in range(22):
            for j in range(2):
                box("tape", (.25, .16, .012), (-2.625 + .25 * i, .82 + .16 * j, .012), paint(WHITE if (i + j) % 2 else BLACK, .5), 0)
    if c.get("court"):
        stands(c)
    # benches in steps on both sides
    for q in () if c.get("court") else (-1, 1):
        for i in range(3):
            box("bench", (2.1, .62, .10), (q * 3.95, 2.75 - .62 * (2 - i), .42 + .40 * i), paint((.80, .46, .20), .4, .2), .02)
            box("riser", (2.1, .05, .40 + .40 * i), (q * 3.95, 3.02 - .62 * (2 - i), .20 + .20 * i), paint((.16, .17, .20), .6), 0)
    box("scoreboard", (1.7, .12, .86), (-2.05, 3.28, 3.62), paint((.02, .03, .05), .5), .03)
    words("HOME   GUEST", .17, (-2.05, 3.20, 3.87), paint(WHITE, .6, 0), depth=.002)
    words(c.get("sign") or "02   58", .42, (-2.05, 3.20, 3.47), st.glow("digits", (1, .16, .04), 2.4), depth=.002)
    box("banner", (1.25, .04, 1.30), (1.95, 3.30, 3.50), red, .01)
    words(c.get("board") or "GO GEESE", .24 if len(c.get("board") or "GO GEESE") < 9 else .17, (1.95, 3.265, 3.50), paint(WHITE, .6, 0), depth=.002)
    if not c.get("court"):
        ball("spare", .19, paint((.80, .27, .05), .6), (3.0, .9, .19), seg=28)
    if c.get("fans") and not c.get("court"):
        fans([(q * (3.1 + .72 * k), 2.70 - .62 * (2 - i), .47 + .40 * i, -math.pi / 2) for q in (-1, 1) for i in range(3) for k in range(3)], c)
    return dict(marks={"left": (-.82, -.75, 28, None), "right": (.82, -.75, -28, None), "center": (0, -.9, 0, None), "back": (.02, .45, 0, None), "far": (1.75, .3, -20, None), "front": (0, -2.0, 0, None), "floor": (.05, -1.5, -6, None)},
                wide=((0, -7.6, 1.75), (0, 0, 1.46), 36), tree=(-2.6, 1.9), hang=(4.6, 4.2), gifts=(-2.2, 1.2))


def hallway(c):
    """A school hallway: lockers on both sides of a door, a shiny floor, posters nobody reads."""
    room((.74, .70, .58), tiles((.78, .74, .66), (.62, .60, .55), .9), h=4.4)
    ceiling()
    rnd = random.Random(5)
    for q in (-1, 1):
        for i in range(6):
            x = q * (.98 + .52 * i)
            col = (.045, .27, .30) if (i + (q > 0)) % 2 else (.055, .32, .35)
            if c.get("broken") and q < 0 and i == 2:  # somebody opened this one a little too hard
                box("inside", (.46, .10, 2.18), (x, 2.50, 1.24), paint((.012, .035, .04), .9), 0)
                for z in (1.0, 1.75):
                    box("shelf", (.46, .30, .03), (x, 2.34, z), paint((.03, .16, .18), .6), 0)
                for z, w in ((1.06, .30), (1.12, .26), (1.18, .28)):
                    box("book", (w, .22, .05), (x, 2.30, z), paint(((.70, .10, .06), (.85, .55, .08), (.10, .25, .60))[int(z * 100) % 3], .6), .006)
                continue
            box("locker", (.50, .40, 2.25), (x, 2.38, 1.24), paint(col, .45, .15), .02)
            for k in range(3):
                box("vent", (.26, .02, .025), (x, 2.175, 2.08 - .08 * k), paint((.02, .10, .12), .7), 0)
            box("handle", (.035, .04, .16), (x + .15, 2.165, 1.25), paint(STEEL, .3), .008)
            if rnd.random() < .4:
                box("sticker", (.15, .01, .15), (x - .04, 2.17, 1.62), paint(rnd.choice(((.95, .62, .10), (.85, .20, .14), (.90, .88, .80))), .7, 0), .004, rot=(0, rnd.uniform(-.3, .3), 0))
    box("lockertop", (3.2, .46, .06), (-2.28, 2.36, 2.40), paint((.03, .16, .18), .5), .01)
    box("lockertop", (3.2, .46, .06), (2.28, 2.36, 2.40), paint((.03, .16, .18), .5), .01)
    box("doorframe", (1.36, .12, 2.75), (0, 2.54, 1.37), paint((.24, .15, .10), .6), .02)
    box("door", (1.16, .10, 2.62), (0, 2.48, 1.31), paint((.62, .34, .15), .5), .02)
    box("doorglass", (.34, .10, .85), (.24, 2.455, 1.85), paint((.55, .68, .72), .2), .01)
    ball("knob", .05, paint(GOLD, .3), (-.42, 2.40, 1.25), seg=16)
    box("doorsign", (.98, .05, .26), (0, 2.50, 2.96), paint((.04, .16, .17), .7), .01)
    words(c.get("sign") or "OFFICE", .17, (0, 2.465, 2.96), paint((.92, .88, .76), .8, 0), depth=.002)
    poster(c.get("board") or "BAKE SALE", -2.2, 3.28, 2.54, 1.05, 1.45)
    poster("BE NICE", 2.2, 3.28, 2.54, 1.05, 1.45, (.80, .34, .12), (.95, .85, .60))
    return dict(marks={"left": (-.82, -.75, 28, None), "right": (.82, -.75, -28, None), "center": (0, -.9, 0, None), "back": (.02, .45, 0, None), "far": (1.75, .3, -20, None), "front": (0, -2.0, 0, None), "floor": (.05, -1.5, -6, None)},
                wide=((0, -7.6, 1.7), (0, 0, 1.34), 38), tree=(-2.2, 1.4), hang=(3.0, 3.9), gifts=(-1.9, 1.0),
                views={"look": ((-.5, -3.4, 1.6), (0, 2.4, 1.62), 44)})  # the door


PLACES = {k: v for k, v in list(globals().items()) if k in ("living_room", "bedroom", "kitchen", "burger", "classroom", "store", "street", "car", "gym", "hallway")}


# ---------------------------------------------------------------- seasons
def season(name, info):
    if name == "christmas" and info.get("tree"):
        x, y = info["tree"]
        g, rnd = paint((.03, .20, .08), .75, 0), random.Random(3)
        capsule("treetrunk", .10, .12, .5, paint(DARK, .8)).location = (x, y, .5)
        for i in range(4):
            r, z = .82 - .17 * i, .42 + .52 * i
            n, v = 60, []
            for k, (rr, zz) in enumerate(((1, 0), (.80, .16), (.42, .48), (.06, .80))):
                v += [(rr * r * (1 + (.09 if k == 0 else .05) * math.cos(12 * TAU * j / n)) * math.cos(TAU * j / n), rr * r * (1 + (.09 if k == 0 else .05) * math.cos(12 * TAU * j / n)) * math.sin(TAU * j / n), zz) for j in range(n)]
            f = [(a * n + j, a * n + (j + 1) % n, (a + 1) * n + (j + 1) % n, (a + 1) * n + j) for a in range(3) for j in range(n)] + [tuple(range(n))[::-1]]
            st.mesh_obj("fir", v, f, g).location = (x, y, z)
            for j in range(9 - i):
                a, h = TAU * j / (9 - i) + i, rnd.uniform(.08, .20)
                q = r * (1.0 - h * .85)
                col = (RED, GOLD, BLUE, WHITE)[j % 4]
                ball("bauble", .062, paint(col, .15, .6), (x + q * math.cos(a), y + q * math.sin(a), z + h), seg=14)
                ball("fairy", .026, st.glow(f"fairy{j % 3}", ((1, .55, .15), (1, .25, .2), (.35, .8, 1))[j % 3], 6), (x + q * math.cos(a + .35), y + q * math.sin(a + .35), z + h + .05), seg=8)
        o = st.mesh_obj("star", [(0.0 + r * math.sin(TAU * k / 10), dy, r * math.cos(TAU * k / 10)) for dy in (-.05, .05) for k, r in ((k, .20 if k % 2 == 0 else .085) for k in range(10))],
                        [tuple(range(10))[::-1], tuple(range(10, 20))] + [(k, (k + 1) % 10, 10 + (k + 1) % 10, 10 + k) for k in range(10)], st.glow("star", (1, .70, .15), 2.5), False)
        o.location = (x, y - .02, 2.92)
        gx, gy = info["gifts"]
        for i, (a, b, s, c, r) in enumerate(((0, 0, .46, RED, GOLD), (.50, -.10, .34, TEAL, WHITE), (.18, -.42, .28, GOLD, RED))):
            e = st.empty("gift", (gx + a, gy + b, 0))
            e.rotation_euler.z = .4 * i - .2
            box("gift", (s, s, s * .8), (0, 0, s * .4), paint(c, .4, .2), .02, parent=e)
            box("ribbon", (s * .18, s * 1.02, s * .82), (0, 0, s * .4), paint(r, .35, .3), .01, parent=e)
            box("ribbon", (s * 1.02, s * .18, s * .82), (0, 0, s * .4), paint(r, .35, .3), .01, parent=e)
            for q in (-1, 1):
                ball("bow", (s * .17, s * .08, s * .11), paint(r, .35, .3), (q * s * .15, 0, s * .88), e, 14)
    if name in ("christmas", "halloween", "birthday") and info.get("hang"):
        y, z = info["hang"]
        cols = {"christmas": ((1, .30, .12), (.30, 1, .35), (1, .72, .15), (.25, .60, 1)), "halloween": ((1, .32, .02), (.55, .15, 1)), "birthday": ((1, .3, .5), (.3, .8, 1), (1, .8, .2))}[name]
        pts = [(-4.2 + .28 * i, y - .06, z - .20 * abs(math.sin(i * math.pi / 6))) for i in range(31)]
        st.tube("wire", pts, .05 if name == "christmas" else .012, paint((.03, .20, .08) if name == "christmas" else BLACK, .8, 0))
        for i, p in enumerate(pts):
            ball("bulb", (.055, .055, .075), st.glow(f"bulb{i % len(cols)}", cols[i % len(cols)], 4), (p[0], p[1] - .06, p[2] - .07), seg=10)
    if name == "halloween" and info.get("gifts"):
        gx, gy = info["gifts"]
        for i, (a, b, s) in enumerate(((0, 0, .36), (.72, -.1, .26))):
            e = st.empty("pumpkin", (gx + a, gy + b, s * .75))
            for k in range(10):
                t = TAU * k / 10
                ball("rib", (s * .45, s * .45, s * .78), paint((.90, .27, .02), .45, .2), (s * .5 * math.cos(t), s * .5 * math.sin(t), 0), e, 18)
            capsule("stalk", s * .08, s * .12, s * .3, paint((.12, .22, .05), .8), e).location = (0, 0, s * 1.02)
            lit = st.glow("jack", (1, .55, .10), 5)
            for q in (-1, 1):
                st.mesh_obj("jackeye", [(q * s * .32 - s * .13, -s * .97, s * .10), (q * s * .32 + s * .13, -s * .97, s * .10), (q * s * .32, -s * .93, s * .36)], [(0, 1, 2)], lit, False, e)
            st.mesh_obj("jackmouth", [(s * x, -s * (1.0 - .14 * x * x), s * z) for x, z in ((-.5, -.10), (-.25, -.20), (0, -.16), (.25, -.20), (.5, -.10), (.3, -.38), (0, -.46), (-.3, -.38))], [tuple(range(8))], lit, False, e)


# ---------------------------------------------------------------- things people hold, and the dog
CARD = "RECAP"  # what the big card says that somebody holds up in this shot: "TITLE|row|row", see sitcom.build


def card(text, e, w=.98, h=.84):
    """A big presentation card. Every row is as big as it can be, to be read on a phone."""
    title, *rows = text.split("|")
    top = .25
    box("cardedge", (w + .05, .02, h + .05), (0, .012, 0), paint((.03, .07, .22), .6, 0), .02, parent=e)
    box("card", (w, .03, h), (0, 0, 0), paint((.95, .93, .86), .7, 0), .012, parent=e)
    box("cardtop", (w, .012, h * top), (0, -.014, h * (1 - top) / 2), paint((.03, .07, .22), .7, 0), 0, parent=e)
    fit = lambda s, most: min(most, w * .90 / (.40 * max(1, len(s))))  # noqa: E731  how big a line may be and still fit across
    words(title, fit(title, h * top * .80), (0, -.024, h * (1 - top) / 2), paint(WHITE, .7, 0), parent=e, depth=.002)
    each = h * (1 - top) / max(1, len(rows))
    for i, r in enumerate(rows):
        words(r, fit(r, each * .92), (0, -.020, h * (.5 - top) - each * (i + .5)), paint((.80, .10, .03) if i == len(rows) - 1 else (.03, .07, .22), .7, 0), parent=e, depth=.002)


def diner(c):
    """The same restaurant on a day when somebody looked after it: everything between the counter and the menus, and what goes on behind the people."""
    rnd, n = random.Random(21), c.get("frames", 60)
    white, steel, dark = paint(WHITE, .35, .3), paint(STEEL, .22, .4), paint((.05, .05, .06), .5)
    red, mustard, green = paint((.70, .04, .03), .35, .3), paint((.92, .58, .04), .4, .3), paint((.08, .36, .10), .6)
    bun, patty, fry, wood = paint((.80, .42, .12), .6), paint((.20, .08, .04), .7), paint((.96, .70, .22), .6), paint((.34, .17, .07), .6)
    # tiles up to the menus, with a red line on top
    for mat, pick in ((white, 0), (paint((.80, .76, .68), .3, .4), 1), (paint((.72, .22, .16), .3, .4), 2)):
        v, fc = [], []
        for r in range(12):
            for i in range(-15, 16):
                kind = 2 if r in (2, 10) else int((i * 7 + r * 13) % 5 == 0)
                if kind != pick:
                    continue
                x, z, k = .32 * i + (.16 if r % 2 else 0), 1.22 + .137 * r, len(v)
                v += [(x - .152, 2.525, z - .061), (x + .152, 2.525, z - .061), (x + .152, 2.525, z + .061), (x - .152, 2.525, z + .061)]
                fc.append((k, k + 1, k + 2, k + 3))
        st.mesh_obj("tiles", v, fc, mat, False)
    box("grout", (10, .01, 1.72), (0, 2.532, 1.97), paint((.50, .46, .42), .9, 0), 0)
    box("rail", (10, .07, .06), (0, 2.51, 2.83), red, .02)
    # the menus: a heading, prices, small bulbs round the edge
    ink, price = paint((.50, .03, .03), .7, 0), paint((.10, .09, .09), .7, 0)
    for i, head in enumerate(("BURGERS", "COMBOS", "SIDES")):
        x = (i - 1) * 2.0
        words(head, .15, (x, 2.315, 3.89), ink, depth=.002)
        for k in range(3):
            words(("4.99", "6.49", "2.99", "7.25", "9.50", "8.75", "1.99", "2.50", "3.25")[i * 3 + k], .10, (x + .72, 2.315, 3.77 - .30 * k), price, depth=.002)
            for j, w in enumerate((.62, .46)):
                box("small", (w, .01, .018), (x + .13 - (.62 - w) / 2, 2.318, 3.705 - .034 * j - .30 * k), paint((.52, .42, .30), .9, 0), 0)
            ball("lettuce", (.18, .018, .022), green, (x - .55, 2.312, 3.735 - .30 * k), seg=16)
            ball("meat", (.165, .018, .022), patty, (x - .55, 2.308, 3.705 - .30 * k), seg=16)
        for k in range(11):
            for z in (2.89, 4.01):
                ball("edge", .022, st.glow("edge", (1, .78, .35), 2.0), (x - .86 + .172 * k, 2.33, z), seg=8)
    # a hatch to the kitchen, and the cook in it
    for x, tone in ((-.22, .9), (2.05, .9)):
        box("hatch", (1.25, .03, .86), (x, 2.50, 2.10), st.glow("hatch", (1, .74, .40), tone), 0)
        for a, b, p, q_ in ((1.37, .09, 0, .46), (1.37, .09, 0, -.46), (.09, .95, .66, 0), (.09, .95, -.66, 0)):
            box("hatchframe", (a, .12, b), (x + p, 2.45, 2.10 + q_), steel, .015)
        box("hatchshelf", (1.40, .30, .05), (x, 2.36, 1.63), steel, .01)
        for k in range(5):  # orders waiting
            o = box("ticket", (.12, .008, .19 + .03 * (k % 2)), (x - .46 + .22 * k, 2.36, 2.44 - .015 * (k % 2)), paint((.94, .92, .85) if k % 3 else (.96, .88, .50), .9, 0), 0)
            for f in range(0, n + 1, 4):
                o.rotation_euler.x = .10 * math.sin(f / 30 * 2.2 + k)
                o.keyframe_insert("rotation_euler", frame=f)
    for x in (-.22, 2.05):  # shelves, pans and plates in there
        for z in (2.02, 2.28):
            box("backshelf", (1.22, .02, .022), (x, 2.478, z), paint((.45, .25, .10), .6), 0)
        for k in range(8):
            kind, a = (k * 5) % 3, x - .50 + .145 * k
            if kind == 0:
                ball("jarback", (.045, .010, .065), paint(((.55, .12, .06), (.30, .36, .12), (.60, .42, .10))[k % 3], .5), (a, 2.47, 2.355), seg=14, p=3.5)
            elif kind == 1:
                ball("canback", (.050, .010, .055), steel, (a, 2.47, 2.345), seg=14, p=4)
            else:
                ball("plateback", (.062, .008, .062), white, (a, 2.47, 2.350), seg=20)
            ball("panback", (.055, .008, .055), dark if k % 2 else steel, (a, 2.465, 2.18), seg=18)
            box("panhandle", (.014, .008, .07), (a, 2.465, 2.245), dark, 0)
    cook = st.empty("cook", (-.42, 2.44, 1.66))
    skin, shirt = paint((.72, .42, .26), .55), paint((.90, .90, .88), .7, 0)
    ball("cookbody", (.24, .03, .24), shirt, (0, 0, .12), cook, 24)
    ball("cookhead", (.15, .05, .15), skin, (0, -.01, .42), cook, 28)
    ball("cookhat", (.155, .05, .065), paint((.85, .10, .08), .6), (0, -.012, .56), cook, 24, 3)
    ball("moustache", (.065, .02, .018), dark, (0, -.06, .375), cook, 14)
    for q_ in (-1, 1):
        ball("cookeye", (.030, .012, .034), white, (q_ * .052, -.052, .445), cook, 14)
        ball("cookpupil", (.015, .008, .018), dark, (q_ * .052 + .008, -.064, .442), cook, 10)
    arm = st.empty("cookarm", (.20, -.03, .20), cook)
    st.tube("arm", [(0, 0, 0), (.14, -.01, -.03), (.25, -.02, .03)], .035, shirt, arm)
    ball("cookhand", .042, skin, (.27, -.02, .04), arm, 14)
    st.tube("spatula", [(.27, -.03, .04), (.46, -.03, .0)], .010, steel, arm)
    box("blade", (.13, .03, .016), (.52, -.03, -.008), steel, .004, parent=arm)
    meat = ball("flipped", (.085, .035, .026), patty, (.52, -.04, .22), cook, 20)
    for f in range(0, n + 1):
        t = (f / 30 + .45 * c.get("beat", 0)) % 1.7  # up it goes, over, and down again
        u = min(1, max(0, (t - .5) / .75))
        arm.rotation_euler.y = -.35 * math.exp(-((t - .5) / .10) ** 2) + .02 * math.sin(f * .2)
        arm.keyframe_insert("rotation_euler", frame=f)
        meat.location.z, meat.rotation_euler.y = .225 + .34 * 4 * u * (1 - u), TAU * u
        meat.keyframe_insert("location", frame=f)
        meat.keyframe_insert("rotation_euler", frame=f)
        cook.location.z = 1.66 + .012 * math.sin(f / 30 * 4)
        cook.keyframe_insert("location", frame=f)
        if f % 3 == 0:
            cook.rotation_euler.y = .03 * math.sin(f / 30 * 2)
            cook.keyframe_insert("rotation_euler", frame=f)
    for k in range(4):  # finished ones on the other hatch
        x = 1.62 + .28 * k
        ball("donebun", (.11, .09, .035), bun, (x, 2.34, 1.69), seg=20)
        ball("donemeat", (.115, .095, .022), patty, (x, 2.34, 1.725), seg=20)
        ball("donegreen", (.12, .10, .014), green, (x, 2.34, 1.75), seg=20)
        ball("donetop", (.11, .09, .065), bun, (x, 2.34, 1.785), seg=20)
    # lamps over the counter, swinging a little
    for i, x in enumerate((-2.1, -.05, 1.95)):
        e = st.empty("pendant", (x, .75, 4.6))
        st.tube("cord", [(0, 0, 0), (0, 0, -1.38)], .010, dark, e)
        st.lathe("shade", [(.03, .20), (.06, .19), (.22, .05), (.25, 0), (.235, 0), (.05, .16)], red, 36, e).location = (0, 0, -1.58)
        ball("shadebulb", .075, st.glow("shadebulb", (1, .82, .50), 3), (0, 0, -1.58), e, 16)
        for f in range(0, n + 1, 3):
            e.rotation_euler = (.012 * math.sin(f / 30 * 1.5 + i), .022 * math.sin(f / 30 * 1.2 + i * 2), 0)
            e.keyframe_insert("rotation_euler", frame=f)
    # on the counter
    top = 1.21
    for x in (-.05,):  # cakes under glass
        st.lathe("stand", [(1e-4, 0), (.10, 0), (.03, .03), (.03, .13), (.21, .15), (.21, .17), (1e-4, .17)], white, 36).location = (x, .34, top)
        for k in range(6):
            a = TAU * k / 6
            o = st.lathe("donut", [(.035, 0), (.055, .022), (.078, 0), (.055, -.022), (.035, 0)], paint(((.93, .40, .58), (.30, .13, .06), (.95, .80, .50))[k % 3], .4, .3), 18)
            o.location, o.rotation_euler = (x + .12 * math.cos(a), .34 + .12 * math.sin(a), top + .20), (.35 * math.sin(a), -.35 * math.cos(a), 0)
    st.lathe("tipjar", [(1e-4, 0), (.075, 0), (.08, .16), (.07, .18), (.07, .20), (1e-4, .20)], paint((.66, .80, .82), .1, .7), 28).location = (.45, .18, top)
    words("TIPS", .07, (.45, .095, top + .09), ink, depth=.002)
    for k in range(3):
        box("bill", (.07, .008, .11), (.42 + .03 * k, .18, top + .22), paint((.25, .50, .28), .8, 0), 0, rot=(.1, .3 - .3 * k, .4 * k))
    for x, m in ((-.62, red), (-.50, mustard)):
        st.lathe("bottle", [(1e-4, 0), (.045, 0), (.048, .17), (.018, .21), (.008, .28), (1e-4, .28)], m, 24).location = (x, .12, top)
    st.lathe("straws", [(1e-4, 0), (.06, 0), (.065, .16), (.055, .16), (1e-4, .02)], steel, 24).location = (.72, .15, top)
    for k in range(9):
        a = k * 2.4
        st.tube("straw", [(.72 + .02 * math.cos(a), .15 + .02 * math.sin(a), top + .02), (.72 + .055 * math.cos(a), .15 + .055 * math.sin(a), top + .30)], .009, (red, white, mustard)[k % 3])
    board = st.empty("board", (-1.74, .0, top))
    board.rotation_euler = (-.14, 0, .10)
    box("slate", (.50, .03, .38), (0, 0, .20), dark, .01, parent=board)
    for a, b, p, r_ in ((.55, .05, 0, .39), (.55, .05, 0, .01), (.05, .42, .26, .20), (.05, .42, -.26, .20)):
        box("slateframe", (a, .05, b), (p, 0, r_), wood, .01, parent=board)
    for k, (t, m) in enumerate((("NO FREE", white), ("FRIES", mustard))):
        words(t, .125, (0, -.024, .28 - .15 * k), m, parent=board, depth=.002)
    for k in range(15):  # keys on the till, and what the last one paid
        ball("till", (.020, .012, .016), (white, mustard, red)[(k // 5) % 3], (1.09 + .08 * (k % 5), .065, top + .06 + .055 * (k // 5)), seg=10, p=3)
    words("4.99", .13, (1.25, .37, top + .44), paint((.02, .12, .09), .6), rot=(math.pi / 2 + .25, 0, 0), depth=.002)
    # the drinks machine
    e = st.empty("soda", (-3.15, .45, top))
    box("sodabody", (.80, .50, .95), (0, 0, .48), steel, .04, parent=e)
    box("sodasign", (.74, .02, .24), (0, -.26, .80), st.glow("sodasign", (1, .30, .22), 1.5), .01, parent=e)
    words("COLD", .17, (0, -.28, .80), white, parent=e, depth=.004)
    for k in range(4):
        box("tap", (.10, .10, .12), (-.27 + .18 * k, -.28, .55), (red, mustard, green, paint(BLUE, .4))[k], .02, parent=e)
    # the front of the counter: panels, a strip of steel, stools
    for i in range(14):
        box("panel", (.38, .03, .46), (-2.99 + .46 * i, -.085, .36), paint((.56, .030, .026) if i % 2 else (.72, .045, .035), .4, .3), .03)
    for z in (.10, .64, .86, 1.06):
        box("strip", (6.62, .03, .022), (0, -.09, z), steel, .005)
    for x in (-2.45, -1.55, 1.55, 2.45):
        st.lathe("stool", [(1e-4, 0), (.20, 0), (.19, .03), (.035, .05), (.035, .62), (.19, .64), (.19, .67), (1e-4, .67)], steel, 32).location = (x, -.48, 0)
        ball("stoolseat", (.215, .215, .065), red, (x, -.48, .71), seg=28, p=3)
    # a gumball machine on one side, plants and a music box on the other
    st.lathe("gumfoot", [(1e-4, 0), (.18, 0), (.17, .04), (.04, .07), (.04, .62), (.15, .66), (.17, .95), (.10, .98), (1e-4, .98)], red, 32).location = (3.35, -.35, 0)
    for k in range(70):
        a, w, r_ = k * 2.4, rnd.uniform(-1, .75), .185
        u = math.sqrt(1 - w * w)
        ball("gum", .036, paint(((.9, .1, .1), (.95, .7, .05), (.15, .5, .85), (.2, .65, .25), (.9, .4, .65))[k % 5], .3, .4), (3.35 + r_ * u * math.cos(a), -.35 + r_ * u * math.sin(a), 1.18 + r_ * w), seg=10)
    ball("gumlid", (.13, .13, .05), red, (3.35, -.35, 1.40), seg=24)
    plant(-3.75, 1.5, 1.5)
    # the wall clock
    ck = (.98, 2.44, 2.42)
    for r_, m, y in ((.20, red, 0), (.170, white, -.012)):
        o = ball("clock", (r_, .02, r_), m, (ck[0], ck[1] + y, ck[2]), seg=36)
    for k in range(12):
        a = TAU * k / 12
        ball("tick", (.010, .006, .010), dark, (ck[0] + .135 * math.sin(a), ck[1] - .034, ck[2] + .135 * math.cos(a)), seg=8)
    for length, w, speed, m in ((.085, .018, .01, dark), (.125, .012, .05, dark), (.130, .007, TAU / 60, red)):
        h = st.empty("hand", (ck[0], ck[1] - .038, ck[2]))
        box("handbar", (w, .006, length), (0, 0, length / 2), m, 0, parent=h)
        for f in range(0, n + 1, 5 if speed > .06 else 30):
            h.rotation_euler.y = length * 30 + speed * int(f / 30 + .01) if speed > .06 else length * 30
            h.keyframe_insert("rotation_euler", frame=f)
    # pictures between the hatches and by the door
    for k, (x, z, t) in enumerate(((-1.95, 2.42, "HI"), (-2.05, 1.95, "YUM"), (3.15, 2.10, "EAT"))):
        box("sticker", (.50, .03, .38), (x, 2.49, z), wood, .01)
        box("stickerin", (.43, .02, .31), (x, 2.475, z), paint(((.10, .42, .46), (.90, .60, .10), (.80, .15, .12))[k], .7), 0)
        words(t, .19, (x, 2.46, z), paint((.96, .92, .82), .7), depth=.002)
    # the table: sauces, napkins, salt and pepper, a steel edge, and what the last ones left
    if c.get("table"):
        z = .942
        for x, m in ((-.20, red), (-.10, mustard)):
            st.lathe("sauce", [(1e-4, 0), (.036, 0), (.038, .13), (.014, .165), (.006, .215), (1e-4, .215)], m, 22).location = (x, -1.42, z)
            ball("label", (.030, .012, .030), white, (x, -1.452, z + .07), seg=14)
        box("napkinbox", (.13, .09, .14), (.02, -1.42, z + .07), steel, .015)
        box("napkins", (.09, .012, .12), (.02, -1.467, z + .078), white, 0)
        for x, m in ((.115, white), (.165, dark)):
            st.lathe("shaker", [(1e-4, 0), (.020, 0), (.020, .055), (1e-4, .055)], m, 16).location = (x, -1.43, z)
            ball("shakertop", (.021, .021, .016), steel, (x, -1.43, z + .060), seg=12)
        for y in (-2.096, -1.344):
            box("edgestrip", (2.50, .014, .050), (0, y, .902), steel, .004)
            for zz in (.890, .914):
                box("edgeline", (2.50, .018, .004), (0, y, zz), dark, 0)
        st.lathe("ring", [(.046, 0), (.050, .0015), (.055, 0)], paint((.60, .50, .38), .6), 28).location = (-1.02, -1.92, z)
        for k in range(14):
            ball("salt", rnd.uniform(.003, .006), white, (rnd.uniform(-1.15, -.30), rnd.uniform(-2.0, -1.5), z + .003), seg=6)
    # the floor, and the only one here who really is hungry
    for k in range(9):
        o = capsule("dropped", .020, .020, .10, fry, None)
        o.location, o.rotation_euler = (rnd.uniform(-1.9, 1.9), rnd.uniform(-2.5, -1.3), .022), (0, math.pi / 2, rnd.uniform(0, 3))
    o = ball("crumpled", (.09, .08, .05), paint((.92, .89, .82), .9, 0), (1.35, -1.75, .05), seg=12, p=1.6)
    for i, v in enumerate(o.data.vertices):
        v.co *= 1 + .16 * math.sin(i * 2.7)
    grey, ear = paint((.42, .40, .42), .85, 0), paint((.90, .55, .55), .7)
    e = st.empty("mouse")
    ball("mbody", (.13, .075, .075), grey, (0, 0, .08), e, 20)
    ball("mhead", (.070, .058, .058), grey, (.13, 0, .11), e, 18)
    ball("mnose", .014, ear, (.20, 0, .105), e, 8)
    for q_ in (-1, 1):
        ball("mear", (.014, .042, .042), grey, (.105, q_ * .050, .175), e, 14)
        ball("mearin", (.014, .028, .028), ear, (.113, q_ * .050, .175), e, 12)
        ball("meye", .012, dark, (.180, q_ * .032, .130), e, 8)
    st.tube("mtail", [(-.12, 0, .07), (-.22, .03, .05), (-.30, -.03, .09), (-.38, .02, .12)], .010, ear, e)
    f_ = capsule("mfry", .020, .020, .22, fry, e)
    f_.location, f_.rotation_euler = (.20, .11, .085), (math.pi / 2, 0, 0)
    for f in range(0, n + 1):
        t = f / 30
        run = 1.9 * max(0, t - .35) if t < .95 else 1.14 + 1.9 * max(0, t - 1.55)
        move = .35 < t < .95 or t > 1.55
        e.location = (-1.55 + run, -.78, .018 * abs(math.sin(t * 22)) if move else 0)
        e.rotation_euler = (0, .10 * math.sin(t * 22) if move else -.10, 0 if move else -.5)
        e.keyframe_insert("location", frame=f)
        e.keyframe_insert("rotation_euler", frame=f)


def tray(what, at, n=60):
    """Lunch on a tray. what: lands (full, and put down hard in the first moment), full (a burger, fries and a drink), going (the burger is gone already, and the fries are on their way), empty (somebody was quick), nodrink (empty, and the drink is in somebody's hands), or nothing at all."""
    if not what:
        return
    e = st.empty("tray", at)
    if what == "lands":
        for f in range(5):
            st.key(e, "location", f, (at[0], at[1], at[2] + .20 * (1 - min(1, f / 3)) ** 1.5))
    dark = paint((.10, .11, .13), .45, .2)
    box("traybase", (.98, .52, .025), (0, 0, 0), dark, .012, parent=e)
    for x, y, w, d in ((0, .25, .98, .03), (0, -.25, .98, .03), (-.475, 0, .03, .52), (.475, 0, .03, .52)):
        box("trayrim", (w, d, .055), (x, y, .018), dark, .012, parent=e)
    box("liner", (.80, .40, .004), (0, 0, .016), paint((.93, .90, .82), .85, 0), 0, rot=(0, 0, .05), parent=e)
    things = [("cup", (.33, .03, .20), 1.0)] if what != "nodrink" else []
    lands = what == "lands"
    if what in ("full", "lands"):
        things += [("burger", (-.27, -.02, .16), .95), ("fries", (.05, .02, .15), 1.0)]
    elif what == "going":
        things += [("fries", (-.27, .02, .15), 1.0)]
    else:
        things += [("friesbox", (.02, .03, .055), 1.0)]
        rnd = random.Random(5)
        for i in range(16):
            ball("crumb", rnd.uniform(.008, .017), paint((.74, .42, .13), .7), (rnd.uniform(-.40, .12), rnd.uniform(-.17, .10), .026), e, 10)
        wrap = ball("wrapper", (.11, .10, .065), paint((.95, .66, .10), .7, 0), (-.26, .02, .07), e, 14, 1.6)
        for i, v in enumerate(wrap.data.vertices):
            v.co *= 1 + .16 * math.sin(i * 2.7)
    for kind, loc, k in things:
        o = prop(kind)
        o.parent, o.location, o.scale = e, loc, (k,) * 3
        if lands:  # everything hops when the tray hits the table
            for f in range(min(n, 16)):
                u = max(0.0, (f - 3) / 9)
                st.key(o, "location", f, (loc[0], loc[1], loc[2] + (.055 * math.sin(math.pi * u) if u < 1 else 0)))
        if kind == "fries" and what == "going":  # somebody out of the picture pulls them over, in two tugs
            for f in range(n):
                t = f / 30
                x = .10 * st.smooth(min(1, max(0, (t - .75) / .18))) + .75 * st.smooth(min(1, max(0, (t - 1.45) / .40)))
                st.key(o, "location", f, (loc[0] - x, loc[1], loc[2]))
        if kind == "friesbox":  # tipped over
            o.rotation_euler = (math.pi / 2 - .1, 0, .5)


SHOP = ((.74, .73, .68), (.85, .36, .03), (.62, .45, .27), (.20, .52, .36), (.74, .73, .68), (.78, .12, .10), (.16, .36, .70))  # the colours of the carrier bags


def grocery(i, parent=None, standing=False, low=0.0):
    """A full carrier bag. Its origin is where the handles hang; standing: its origin is the ground."""
    e = st.empty("grocery", (0, 0, 0), parent)
    h = .44 if standing else 0
    col = paint(SHOP[i % len(SHOP)], .38, .25)
    wob = (.94, 1.06, 1.0, 1.12)[i % 4]
    ball("sack", (.165 * wob, .125, .165), col, (0, 0, h - .30), e, 32, 2.7)
    ball("sackneck", (.105 * wob, .075, .10), col, (0, 0, h - .175), e, 24, 2.4)
    for q in (-1, 1):
        st.tube("handle", [(q * .085, 0, h - .13), (q * .060, 0, h - .05), (0, 0, h + .015)], .017, col, e)
    if low:  # it hangs under the others
        st.tube("longhandle", [(0, 0, h), (0, 0, h + low)], .017, col, e)
    k = i % 5
    if k == 0:  # what sticks out
        st.tube("baguette", [(.04, .0, h - .22), (.10, .01, h - .02), (.15, .02, h + .14)], .042, paint((.78, .42, .13), .6), e)
    elif k == 1:
        for a in (-.05, .0, .05):
            st.tube("leek", [(-.06, 0, h - .2), (-.10 + a * .4, .0, h - .06), (-.13 + a * 1.6, .02, h + .09)], .020, paint((.16, .48, .08), .6), e)
    elif k == 2:
        box("cereal", (.15, .07, .22), (.03, .02, h - .12), paint((.85, .10, .07), .5), .01, rot=(0, .16, 0), parent=e)
        ball("bowl", (.045, .008, .045), paint((.98, .80, .15), .5), (.04, -.020, h - .09), e, 16)
    elif k == 3:
        ball("milk", (.058, .058, .10), paint(WHITE, .35, .3), (-.03, .01, h - .10), e, 20, 3)
        ball("milkcap", (.030, .030, .022), paint((.06, .25, .75), .4), (-.03, .01, h + .01), e, 16)
    return e


def hang_bags(p, count, n, fps, walking, neck=True):
    """count bags along both arms, always straight down, swinging when he walks."""
    for q in (-1, 1):
        curves = [fc for fc in p.hand[q].animation_data.action.fcurves if fc.data_path == "location"]
        top = Vector((q * .285 * p.w, 0, .455))
        each = count // 2 + (count % 2 if q < 0 else 0)
        for i in range(each):
            u = .99 - .62 * i / max(1, each - 1)
            e = grocery(i * 2 + (q > 0), p.chest, low=.22 if i % 3 == 2 else 0)
            k = 1.12 + .10 * (i * 7 % 3)
            e.scale = (k, k, k)
            for f in range(n):
                a = Vector([fc.evaluate(f) for fc in curves])
                t = f / fps
                sag = -.05 * math.sin(math.pi * min(1, u)) - .035
                e.location = top.lerp(a, u) + Vector((0, (-.13, .11, -.02)[i % 3], sag - (.0, .05, .27)[i % 3]))
                s = (.20 if walking else .035) * math.sin(t * (7 if walking else 5) + i * .5)
                e.rotation_euler = (s * .6, s, .5 * (i % 3 - 1))
                e.keyframe_insert("location", frame=f)
                e.keyframe_insert("rotation_euler", frame=f)
    if neck:
        e = grocery(2, p.chest)
        e.scale = (1.3, 1.3, 1.3)
        for f in range(0, n, 2):
            s = (.16 if walking else .03) * math.sin(f / fps * (7 if walking else 4))
            e.location, e.rotation_euler = (0, -.33, .36), (0, s, 0)
            e.keyframe_insert("rotation_euler", frame=f)
        e.location = (0, -.33, .36)
        st.tube("strap", [(-.07, -.33, .30), (-.19, -.21, .47), (-.17, .02, .56), (.17, .02, .56), (.19, -.21, .47), (.07, -.33, .30)], .020, paint(SHOP[2], .38, .25), p.chest)


def front_yard(c):
    """Everything that makes the street in front of the house look lived in: nothing here is needed for a story, all of it is seen."""
    rnd, n = random.Random(12), c.get("frames", 60)
    white, stone, dark = paint(WHITE, .5), paint((.52, .50, .47), .85, 0), paint((.06, .06, .07), .6)
    # the roof, one shingle at a time
    tones = [paint(k, .85, 0) for k in ((.30, .075, .065), (.25, .060, .055), (.35, .095, .075), (.28, .085, .08))]
    a = math.atan2(2.1, 1.9)
    for r in range(13):
        u = .03 + .075 * r
        for i in range(19):
            x = -3.15 + .41 * i + (.2 if r % 2 else 0)
            if -3.3 < x < 4.35:
                box("shingle", (.39, .25, .035), (x, 3.5 + 1.9 * u, 3.53 + 2.1 * u), rnd.choice(tones), .012, rot=(a - .07, 0, rnd.uniform(-.012, .012)))
    for x in (-3.24, 4.45):  # the edge of the roof
        box("verge", (.36, 2.95, .16), (x, 4.50, 4.66), white, .01, rot=(a, 0, 0))
    st.tube("gutter", [(-3.4, 3.44, 3.47), (4.55, 3.44, 3.47)], .065, white)
    st.tube("downpipe", [(4.15, 3.50, 3.45), (4.15, 3.80, 3.25), (4.15, 3.80, .15), (4.15, 3.62, .06)], .05, white)
    box("fascia", (7.5, .05, .16), (.6, 3.53, 3.37), white, .01)
    brick = paint((.45, .17, .11), .9, 0)
    box("chimney", (.62, .62, 1.5), (2.9, 5.1, 5.6), brick, .02)
    box("chimneytop", (.76, .76, .14), (2.9, 5.1, 6.36), stone, .03)
    # around the door
    for x in (.02, 1.18):
        box("doorpost", (.13, .14, 2.3), (x, 3.85, 1.30), white, .02)
    box("doorhead", (1.42, .18, .15), (.6, 3.84, 2.47), white, .02)
    for z, h in ((1.78, .62), (.78, .62)):
        for x in (.38, .82):
            box("doorpanel", (.30, .03, h), (x, 3.805, z), paint((.035, .20, .24), .4, .3), .02)
    box("letterslot", (.26, .03, .06), (.6, 3.785, 1.27), paint(GOLD, .3, .4), .01)
    words("24", .20, (1.42, 3.82, 1.98), paint((.05, .05, .06), .4))
    box("lampplate", (.10, .05, .22), (-.24, 3.86, 2.05), dark, .02)
    ball("porchlamp", (.085, .085, .12), st.glow("porch", (1, .80, .45), 1.5), (-.24, 3.74, 2.03), seg=20)
    ball("lampcap", (.10, .10, .035), dark, (-.24, 3.74, 2.15), seg=20)
    box("mat", (.95, .50, .035), (.6, 3.28, .215), paint((.33, .19, .09), .95, 0), .01)
    words("HI", .22, (.6, 3.26, .236), paint((.05, .04, .03), .9), rot=(0, 0, 0))
    clay_, leaf = paint((.60, .24, .11), .8), paint((.07, .33, .08), .8, 0)
    petals = [paint(k, .6) for k in ((.90, .12, .20), (.96, .62, .05), (.80, .30, .75), (.93, .90, .84))]
    for x in (-.42, 1.72):  # a pot on both sides
        ball("pot", (.17, .17, .17), clay_, (x, 3.30, .17), seg=24, p=3.2)
        ball("potrim", (.19, .19, .035), clay_, (x, 3.30, .32), seg=24, p=3)
        for i in range(9):
            b, r = i * 2.4, .05 + .016 * i
            p = (x + r * math.cos(b), 3.28 + r * math.sin(b), .48 + .09 * math.cos(i * 1.7))
            st.tube("stem", [(x, 3.30, .32), p], .010, leaf)
            ball("bloom", (.055, .055, .042), petals[i % 3], p, seg=14)
    for x in (-1.4, 2.7):  # shutters, a box of flowers and curtains at both windows
        for q in (-1, 1):
            box("shutter", (.30, .05, 1.36), (x + q * .84, 3.86, 1.9), paint((.05, .26, .30), .5, .1), .02)
            for k in range(9):
                box("slat", (.23, .03, .05), (x + q * .84, 3.825, 1.36 + .135 * k), paint((.035, .20, .24), .5, .1), .008)
            st.tube("curtain", [(x + q * .46, 3.835, 2.42), (x + q * .44, 3.83, 2.0), (x + q * .50, 3.835, 1.40)], .075, paint((.90, .84, .74), .9, 0))
        box("planter", (1.25, .22, .20), (x, 3.72, 1.16), paint((.42, .22, .10), .8), .02)
        for i in range(13):
            p = (x - .55 + .092 * i, 3.66 + .05 * math.sin(i * 2), 1.34 + .05 * math.sin(i * 3.1))
            ball("planterleaf", (.08, .08, .07), leaf, (p[0], p[1] + .03, p[2] - .06), seg=12)
            ball("planterbloom", (.050, .050, .042), petals[(i * 3) % 4], p, seg=12)
    fur, ear = paint((.85, .42, .10), .8), paint((.95, .65, .50), .7)
    cat = st.empty("windowcat", (-1.40, 3.80, 1.44))  # somebody is watching all of this
    ball("catbody", (.17, .05, .22), fur, (0, 0, .12), cat, 24)
    head = st.empty("cathead", (0, -.02, .36), cat)
    ball("cathead", (.145, .07, .125), fur, (0, 0, 0), head, 28)
    for q in (-1, 1):
        st.mesh_obj("catear", [(q * .03, 0, .09), (q * .135, 0, .06), (q * .105, -.01, .205)], [(0, 1, 2)], fur, False, head)
        ball("cateye", (.028, .012, .034), paint((.55, .80, .15), .2), (q * .058, -.066, .015), head, 14)
        ball("catpupil", (.011, .008, .028), dark, (q * .058, -.077, .015), head, 12)
    ball("catnose", (.018, .010, .013), ear, (0, -.072, -.028), head, 10)
    for f in range(0, n + 1, 3):
        t = f / 30
        head.rotation_euler = (0, .16 * math.sin(t * 1.1), .55 * math.sin(t * .8 + .5))
        head.keyframe_insert("rotation_euler", frame=f)
    # the lawn: thousands of blades in one piece, some daisies, a path to the door
    for shade, count in (((.13, .37, .07), 5200), ((.24, .50, .10), 3600)):
        v, fc = [], []
        for _ in range(count):
            x, y = rnd.uniform(-7, 7), .14 + 3.7 * rnd.random() ** 1.25
            if rnd.random() < .10:
                y = rnd.uniform(-2.95, -2.72)
            if y > 0 and ((abs(x - .6) < .48 and y < 3) or (c.get("car") and -3.9 < x < -.1 and y < 1.75) or (abs(x - .6) < 1 and y > 2.95)):
                continue
            h, w, b = rnd.uniform(.05, .125), rnd.uniform(.010, .018), rnd.uniform(0, math.pi)
            dx, dy, k = w * math.cos(b), w * math.sin(b), len(v)
            v += [(x - dx, y - dy, -.01), (x + dx, y + dy, -.01), (x + rnd.uniform(-.045, .045), y + rnd.uniform(-.03, .03), h)]
            fc.append((k, k + 1, k + 2))
        st.mesh_obj("blades", v, fc, paint(shade, .8, 0), False)
    for i in range(46):
        x, y = rnd.uniform(-5.5, 5.5), rnd.uniform(.35, 3.0)
        if abs(x - .6) < .6 or (c.get("car") and -3.9 < x < -.1 and y < 1.8):
            continue
        ball("daisy", (.040, .040, .014), petals[3 if i % 3 else 1], (x, y, .10), seg=10)
        ball("daisyeye", (.016, .016, .014), petals[1], (x, y - .006, .112), seg=8)
    for i in range(5):
        ball("slab", (.40 + .03 * (i % 2), .25, .035), stone, (.6 + .05 * (-1) ** i, .42 + .56 * i, .012), seg=28, p=3.5)
    if c.get("car"):
        box("driveway", (3.8, 1.75, .05), (-2.0, .90, -.012), paint((.50, .48, .46), .85, 0), .01)
        for x in (-3.2, -2.0, -.8):
            box("driveline", (.025, 1.75, .01), (x, .90, .014), paint((.34, .32, .31), .9, 0), 0)
        ball("oil", (.20, .13, .004), paint((.20, .19, .19), .5), (-1.2, .30, .016), seg=20)
    # things people leave lying around
    bin_, lid = paint((.10, .30, .16), .55, .1), paint((.07, .22, .12), .5, .1)
    for x, m, l in ((-2.72, bin_, lid), (-3.28, paint((.10, .20, .42), .55, .1), paint((.07, .14, .32), .5, .1))):
        box("bin", (.46, .46, .80), (x, 3.35, .46), m, .06)
        box("binlid", (.52, .52, .08), (x, 3.33, .90), l, .03)
        box("binhandle", (.30, .05, .05), (x, 3.07, .84), l, .015)
    hose = paint((.12, .45, .16), .45, .2)
    st.tube("hose", [(1.95 + (.15 + .0022 * k) * math.cos(k * .5), 3.80 - .004 * k, .88 + (.15 + .0022 * k) * math.sin(k * .5)) for k in range(44)], .020, hose)
    gn = st.empty("gnome", (2.25, 2.55, 0))  # the only one here with a plan
    gn.rotation_euler.z = -.25
    ball("gnomebody", (.15, .13, .19), paint((.10, .22, .60), .5), (0, 0, .17), gn, 24)
    ball("gnomehead", (.105, .10, .10), paint((.90, .58, .42), .5), (0, -.01, .40), gn, 24)
    ball("gnomebeard", (.10, .07, .13), paint((.90, .90, .88), .7), (0, -.075, .32), gn, 20)
    ball("gnomenose", .030, paint((.92, .42, .32), .5), (0, -.115, .41), gn, 14)
    st.mesh_obj("gnomehat", [(.125 * math.cos(TAU * i / 20), .12 * math.sin(TAU * i / 20), .44) for i in range(20)] + [(.02, .03, .78)], [(i, (i + 1) % 20, 20) for i in range(20)], paint((.75, .06, .05), .5), True, gn)
    for q in (-1, 1):
        ball("gnomeeye", .013, dark, (q * .038, -.10, .435), gn, 10)
    e = st.empty("football", (-1.25, 2.35, .15))
    ball("ball", .15, paint((.88, .87, .84), .45), (0, 0, 0), e, 28)
    for i in range(9):
        b, z = i * 2.4, 1 - 2 * (i + .5) / 9
        r = math.sqrt(1 - z * z)
        ball("patch", (.042, .042, .042), dark, (.115 * r * math.cos(b), .115 * r * math.sin(b), .115 * z), e, 12)
    for i in range(16):  # leaves on the path
        o = ball("fallenleaf", (.055, .032, .006), paint(rnd.choice(((.72, .30, .05), (.62, .42, .06), (.30, .42, .08))), .8, 0), (rnd.uniform(-3.5, 3.5), rnd.uniform(-1.75, .02), .016), seg=10)
        o.rotation_euler.z = rnd.uniform(0, 3)
    # the road
    for i in range(9):
        box("lane", (1.1, .13, .012), (-8.4 + 2.1 * i, -5.0, -.062), paint((.86, .70, .22), .8, 0), 0)
    ball("manhole", (.42, .42, .010), paint((.17, .17, .18), .5, .2), (.95, -3.55, -.064), seg=36)
    for k in range(5):
        box("grate", (.60 - .10 * abs(k - 2), .035, .010), (.95, -3.79 + .12 * k, -.052), paint((.08, .08, .085), .6), 0)
    st.tube("crack", [(-2.2, -2.9, -.068), (-1.7, -3.2, -.068), (-1.5, -3.15, -.068), (-1.0, -3.6, -.068), (-.6, -3.65, -.068)], .012, paint((.055, .055, .06), .9, 0))
    for x in (-4.6, -1.55, 1.95, 4.9):  # where people may park
        box("bay", (.09, 1.5, .012), (x, -3.75, -.063), paint((.78, .78, .75), .8, 0), 0)
    grit = [paint((k, k, k * 1.03), .9, 0) for k in (.20, .26, .06)]
    for i in range(170):
        k = rnd.uniform(.008, .022)
        ball("grit", (k, k, k * .5), grit[i % 3], (rnd.uniform(-3, 3), rnd.uniform(-4.6, -2.95), -.066), seg=6)
    box("drain", (.62, .26, .02), (-.75, -2.86, -.062), dark, .01)
    for k in range(7):
        box("drainbar", (.035, .22, .02), (-.99 + .08 * k, -2.86, -.050), paint((.30, .30, .31), .4, .2), 0)
    vine, green = paint((.22, .13, .06), .9, 0), [paint(k, .7, 0) for k in ((.05, .26, .06), (.09, .36, .09), (.14, .42, .10))]
    way = lambda u: (4.0 - 4.9 * u, 3.86, 2.98 + .13 * math.sin(u * 13) - .10 * u)  # ivy under the eaves, from the downpipe to over the door  # noqa: E731
    st.tube("ivy", [(3.95, 3.86, .3), (3.90, 3.86, 1.6)] + [way(u / 24) for u in range(25)], .018, vine)
    for i in range(230):
        x, y, z = way(rnd.random()) if i < 185 else (3.93, 3.86, rnd.uniform(.3, 2.9))
        drop = rnd.random() ** 2 * .34
        o = ball("ivyleaf", (.062, .016, .052), green[i % 3], (x + rnd.uniform(-.09, .09), y - rnd.uniform(.02, .09), z + .08 - drop), seg=8)
        o.rotation_euler = (rnd.uniform(-.5, .5), rnd.uniform(-1, 1), rnd.uniform(-.5, .5))
    # behind: the house next door, hedges, clouds
    for x, wall, roof in ((-9.3, (.55, .68, .72), (.20, .22, .27)), (10.2, (.80, .74, .62), (.25, .30, .22))):
        box("nexthouse", (6, 4, 3.4), (x, 11, 1.7), paint(wall, .8, 0), .02)
        v = [(x - 3.4, 8.7, 3.3), (x + 3.4, 8.7, 3.3), (x + 3.4, 13.3, 3.3), (x - 3.4, 13.3, 3.3), (x - 3.4, 11, 5.4), (x + 3.4, 11, 5.4)]
        st.mesh_obj("nextroof", v, [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)], paint(roof, .8, 0), False)
        for q in (-1.5, 1.5):
            box("nextwin", (1.0, .05, 1.1), (x + q, 8.97, 1.9), st.glow("nextwin", (.45, .65, .85), .8), 0)
            box("nextframe", (.07, .07, 1.1), (x + q, 8.94, 1.9), white, 0)
            box("nextframe", (1.0, .07, .07), (x + q, 8.94, 1.9), white, 0)
    for i in range(12):
        ball("hedge", (.62, .5, .62), paint((.05, .25, .06) if i % 2 else (.07, .30, .08), .9, 0), (-9.2 + .55 * i, 6.3, .45), seg=18)
    cloud = st.glow("cloud", (.96, .97, 1), .95)
    for x, y, z, k in ((-9, 34, 13.5, 1.5), (4, 40, 18, 1.9), (13, 36, 12.5, 1.5), (-3.5, 38, 21, 1.5)):
        e = st.empty("cloud", (x, y, z))
        for dx, dz, r in ((-1.5, -.1, .8), (-.6, .3, 1.15), (.5, .15, 1.0), (1.4, -.12, .7), (0, -.25, 1.0)):
            ball("puff", (r * k * 1.25, r * k * .6, r * k * .72), cloud, (dx * k, 0, dz * k), e, 20)
        st.key(e, "location", 0, (x, y, z))
        st.key(e, "location", n, (x + n / 30 * .10, y, z))
    st.tube("powerline", [(-14, 8, 6.2), (-7, 8, 5.9), (0, 8, 6.3)], .018, dark)
    # two birds on the gutter, and a butterfly
    for i, (x, col) in enumerate(((-1.95, (.14, .30, .62)), (-1.60, (.62, .25, .12)))):
        e = st.empty("bird", (x, 3.40, 3.60))
        e.rotation_euler.z = .5 - .9 * i
        m = paint(col, .7)
        ball("birdbody", (.075, .11, .085), m, (0, 0, .03), e, 18)
        ball("birdhead", .062, m, (0, -.07, .13), e, 18)
        st.mesh_obj("beak", [(-.018, -.12, .13), (.018, -.12, .13), (0, -.12, .15), (0, -.175, .13)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], petals[1], False, e)
        for q in (-1, 1):
            ball("birdeye", .011, dark, (q * .035, -.118, .145), e, 8)
        for f in range(0, n + 1, 2):
            e.location.z = 3.60 + .07 * max(0, math.sin(f / 30 * 5 + i * 2.2)) * (math.sin(f / 30 * 1.1 + i * 2) > .3)
            e.keyframe_insert("location", frame=f)
    e = st.empty("butterfly")
    wings = [st.mesh_obj("wing", [(0, 0, 0), (q * .09, .05, .0), (q * .11, -.01, 0), (q * .07, -.07, 0)], [(0, 1, 2, 3)], petals[1], False, e) for q in (-1, 1)]
    for f in range(0, n + 1):
        t = f / 30
        e.location = (1.95 + .35 * math.sin(t * .9), 2.5 + .2 * math.sin(t * 1.3), 1.15 + .16 * math.sin(t * 2.3))
        e.rotation_euler = (.7, 0, t)
        e.keyframe_insert("location", frame=f)
        e.keyframe_insert("rotation_euler", frame=f)
        for q, w in zip((-1, 1), wings):
            w.rotation_euler.y = -q * (.5 + .7 * math.sin(f * 1.9))
            w.keyframe_insert("rotation_euler", frame=f)


def more_yard(c):
    """The second look: what you only see when you watch it again."""
    rnd, n = random.Random(31), c.get("frames", 60)
    white, dark, leaf = paint(WHITE, .5), paint((.06, .06, .07), .6), paint((.07, .33, .08), .8, 0)
    steel, chalks = paint(STEEL, .3, .3), [paint(k, .95, 0) for k in ((.85, .10, .32), (.06, .38, .80), (.95, .58, .03), (.20, .55, .20))]
    greens = [paint(k, .75, 0) for k in ((.05, .25, .06), (.08, .33, .08), (.12, .41, .10))]
    petals = [paint(k, .6) for k in ((.90, .12, .20), (.96, .62, .05), (.80, .30, .75), (.93, .90, .84))]
    # leaves all over the bushes and the trees, and roses in the bushes
    def leaves(x, y, z, a, b, h, count, size, blooms=0):
        for i in range(count):
            t, w = rnd.uniform(0, TAU), rnd.uniform(-.25, 1)
            u = math.sqrt(1 - w * w)
            p = (x + a * u * math.cos(t), y - b * abs(u * math.sin(t)), z + h * w)
            o = ball("leaf", (size, size * .35, size * .72), greens[i % 3], p, seg=8)
            o.rotation_euler = (rnd.uniform(-.8, .8), rnd.uniform(-1, 1), rnd.uniform(-.8, .8))
            if i < blooms:
                ball("rose", (.058, .052, .055), petals[i % 3], (p[0] * 1.0, p[1] - .03, p[2]), seg=14)
                ball("roseheart", (.026, .02, .026), petals[3], (p[0], p[1] - .075, p[2]), seg=8)
    for x in (-1.4, 2.7):
        for i in range(3):
            leaves(x - .5 + .5 * i, 3.4, .32, .49, .41, .43, 60, .075, 5)
    leaves(-3.9, 3.0, 2.75, 1.05, 1.0, 1.0, 150, .12)
    # stones along the foot of the wall, and bricks that show through it
    for i in range(20):
        x = -2.45 + .325 * i
        if abs(x - .6) > .95:
            box("stone", (.30, .07, .24), (x, 3.87, .14), paint(rnd.choice(((.44, .42, .40), (.52, .49, .45), (.37, .36, .36))), .9, 0), .035)
            box("stone", (.30, .07, .22), (x + .14, 3.87, .38), paint(rnd.choice(((.44, .42, .40), (.52, .49, .45), (.37, .36, .36))), .9, 0), .035)
    for x, z in ((1.52, 2.66), (1.70, 1.42), (-.42, 2.52), (-.52, 1.10), (3.62, 2.35), (-2.38, 2.60)):
        for i, (a, b) in enumerate(((0, 0), (.21, 0), (.10, .10), (-.10, .10), (.10, -.10))):
            box("brick", (.19, .05, .08), (x + a, 3.885, z + b), paint(((.52, .20, .12), (.60, .26, .15))[i % 2], .9, 0), .012)
    # coloured bulbs under the gutter
    y, hang = 3.50, lambda u: 3.28 - .17 * abs(math.sin(u * math.pi * 5))
    st.tube("wire", [(-2.6 + 6.4 * k / 60, y, hang(k / 60)) for k in range(61)], .009, dark)
    cols = ((1, .25, .20), (1, .75, .20), (.25, .80, .40), (.30, .55, 1), (1, .40, .75))
    for k in range(26):
        u = (k + .5) / 26
        e = st.empty("bulb", (-2.6 + 6.4 * u, y, hang(u)))
        ball("bulbcap", (.018, .018, .022), dark, (0, 0, -.018), e, 10)
        ball("bulb", (.034, .034, .046), st.glow("bulb%d" % (k % 5), cols[k % 5], 1.6), (0, 0, -.072), e, 14)
        for f in range(0, n + 1, 4):
            e.rotation_euler = (.15 * math.sin(f / 30 * 2 + k), .22 * math.sin(f / 30 * 1.6 + k * .7), 0)
            e.keyframe_insert("rotation_euler", frame=f)
    # on the door: a wreath, and a bell next to it
    for i in range(34):
        a = TAU * i / 34
        q_ = .20 + .035 * math.sin(i * 2.3)
        o = ball("wreath", (.055, .022, .038), greens[i % 3], (.6 + q_ * math.cos(a), 3.765, 1.80 + q_ * math.sin(a)), seg=8)
        o.rotation_euler.y = -a + .6
        if i % 5 == 0:
            ball("berry", .024, petals[0], (.6 + .2 * math.cos(a), 3.735, 1.80 + .2 * math.sin(a)), seg=10)
    for q_ in (-1, 1):
        ball("bow", (.065, .02, .042), petals[0], (.6 + q_ * .06, 3.73, 1.60), seg=14).rotation_euler.y = q_ * .5
    box("bellplate", (.07, .03, .13), (1.34, 3.86, 1.45), white, .015)
    ball("bell", .019, paint((.9, .55, .15), .3), (1.34, 3.84, 1.45), seg=10)
    # a basket of flowers from the gutter, moving in the wind
    e = st.empty("basket", (3.35, 3.38, 3.36))
    for q_ in (-1, 0, 1):
        st.tube("chain", [(0, 0, 0), (q_ * .19, -.02, -.62)], .006, dark, e)
    ball("basketpot", (.21, .19, .15), paint((.45, .26, .12), .9, 0), (0, 0, -.68), e, 24)
    for i in range(26):
        a, b = i * 2.4, .05 + .008 * i
        ball("basketleaf", (.075, .05, .055), greens[i % 3], (b * math.cos(a), b * math.sin(a), -.56 - .9 * b * (i % 3 == 0)), e, 8)
        if i % 2:
            ball("basketbloom", (.05, .05, .042), petals[i % 4], (b * 1.1 * math.cos(a), b * 1.1 * math.sin(a) - .03, -.51 - .5 * b), e, 12)
    for f in range(0, n + 1, 3):
        e.rotation_euler = (.03 * math.sin(f / 30 * 1.4), .07 * math.sin(f / 30 * 1.9), 0)
        e.keyframe_insert("rotation_euler", frame=f)
    # on the roof: a window, a dish, what went up and never came down, and a squirrel with places to be
    a, up = math.atan2(2.1, 1.9), lambda u, h=0.0: (3.5 + 1.9 * u - .74 * h, 3.53 + 2.1 * u + .67 * h)  # noqa: E731
    yy, zz = up(.52, .05)
    box("skyframe", (.95, .95, .10), (1.95, yy, zz), white, .02, rot=(a, 0, 0))
    yy, zz = up(.52, .11)
    box("skyglass", (.80, .80, .02), (1.95, yy, zz), st.glow("sky", (.50, .70, .92), .9), .01, rot=(a, 0, 0))
    yy, zz = up(.52, .13)
    box("skybar", (.05, .80, .02), (1.95, yy, zz), white, 0, rot=(a, 0, 0))
    yy, zz = up(.33, .06)
    ball("frisbee", (.17, .17, .025), paint((.10, .65, .75), .4), (.75, yy, zz), seg=28).rotation_euler.x = a
    yy, zz = up(.24, .16)
    ball("lostball", .15, paint((.90, .35, .08), .6), (.05, yy, zz), seg=24)
    st.tube("dishpole", [(-2.55, 4.6, 4.7), (-2.55, 4.55, 5.25)], .025, steel)
    ball("dish", (.28, .07, .28), paint((.74, .75, .76), .4), (-2.50, 4.45, 5.30), seg=28).rotation_euler = (-.35, 0, .4)
    fur, belly = paint((.36, .17, .07), .85, 0), paint((.80, .62, .42), .85, 0)
    e = st.empty("squirrel")
    ball("sqbody", (.15, .075, .085), fur, (0, 0, .09), e, 20)
    ball("sqhead", (.075, .062, .066), fur, (.16, 0, .17), e, 18)
    ball("sqnose", .014, dark, (.235, 0, .165), e, 8)
    ball("sqeye", .014, dark, (.195, -.05, .19), e, 8)
    ball("sqear", (.016, .012, .035), fur, (.14, -.03, .245), e, 8)
    ball("sqbelly", (.10, .05, .05), belly, (.02, -.035, .07), e, 14)
    st.tube("sqtail", [(-.13, 0, .10), (-.25, 0, .16), (-.27, 0, .30), (-.19, 0, .38)], .060, fur, e)
    for f in range(0, n + 1):  # runs, stops, looks, runs
        t = f / 30
        run = max(0, t - .9) if t < 2.4 else 1.5 + max(0, t - 3.1)
        move = (.9 < t < 2.4) or t > 3.1
        yy, zz = up(.085, .03)
        e.location = (-1.0 + 1.05 * run, yy, zz + (.07 * abs(math.sin(t * 13)) if move else .008 * math.sin(t * 20)))
        e.rotation_euler = (0, .28 * math.cos(t * 13) if move else 0, 0)
        e.keyframe_insert("location", frame=f)
        e.keyframe_insert("rotation_euler", frame=f)
    # on the lawn
    pink = paint((.95, .30, .48), .5)
    for x, y_, turn in ((2.12, 1.75, 0), (2.62, 1.25, 1)):  # the neighbours have complained about these
        e = st.empty("flamingo", (x, y_, 0))
        e.scale = (-1 if turn else 1, 1, 1)
        for q_ in (-.035, .035):
            st.tube("flleg", [(q_, 0, 0), (q_, 0, .42)], .010, steel, e)
        ball("flbody", (.17, .085, .105), pink, (0, 0, .50), e, 22)
        ball("fltail", (.08, .05, .05), pink, (.16, 0, .54), e, 14)
        st.tube("flneck", [(-.13, 0, .53), (-.22, 0, .62), (-.17, 0, .74), (-.19, 0, .84)], .024, pink, e)
        ball("flhead", (.046, .036, .038), pink, (-.20, 0, .86), e, 14)
        ball("flbeak", (.035, .014, .016), dark, (-.255, 0, .845), e, 10)
        ball("fleye", .009, dark, (-.215, -.034, .87), e, 8)
        for f in range(0, n + 1, 3):
            e.rotation_euler = (0, .05 * math.sin(f / 30 * 1.7 + x), .12)
            e.keyframe_insert("rotation_euler", frame=f)
    for i in range(5):  # a little lamp at every stone
        for q_ in (-1, 1):
            x, y_ = .6 + q_ * .66, .50 + .56 * i
            if i in (2, 3):  # people stand here
                continue
            st.tube("lampstick", [(x, y_, 0), (x, y_, .20)], .012, dark)
            ball("pathlamp", (.036, .036, .045), st.glow("pathlamp", (1, .86, .55), 1.5), (x, y_, .22), seg=12)
            ball("lamphat", (.055, .055, .018), dark, (x, y_, .265), seg=14)
    moss, line = paint((.16, .34, .09), .95, 0), paint((.27, .26, .245), .95, 0)
    for i in range(5):  # moss and cracks on the stones
        x, y_ = .6 + .05 * (-1) ** i, .42 + .56 * i
        for k in range(4):
            b = rnd.uniform(0, TAU)
            ball("moss", (.07, .045, .012), moss, (x + .32 * math.cos(b), y_ + .19 * math.sin(b), .040), seg=10)
        st.tube("slabcrack", [(x - .28, y_ - .06, .046), (x - .10, y_ + .02, .049), (x - .02, y_ - .05, .049), (x + .12, y_ + .03, .048)], .005, line)
    for i in range(7):
        x, y_ = rnd.choice((-.75, 1.75)) + rnd.uniform(-.35, .35), rnd.uniform(.3, 2.2)
        ball("mushstem", (.022, .022, .05), petals[3], (x, y_, .05), seg=10)
        ball("mushroom", (.055, .055, .032), petals[0], (x, y_, .105), seg=14)
        ball("mushdot", (.012, .012, .008), petals[3], (x + .015, y_ - .030, .130), seg=6)
    # drawn on the pavement in chalk
    for k, (a, b) in enumerate(((0, 0), (.30, 0), (.60, .15), (.60, -.15), (.90, 0), (1.20, .15), (1.20, -.15))):
        x, y_, m = 1.15 + a, -1.95 + b, chalks[k % 4]
        for p in ([(-.13, -.13), (.13, -.13)], [(.13, -.13), (.13, .13)], [(.13, .13), (-.13, .13)], [(-.13, .13), (-.13, -.13)]):
            st.tube("chalk", [(x + i, y_ + j, .006) for i, j in p], .010, m)
        words(str(k + 1), .15, (x, y_, .008), m, rot=(0, 0, 0), depth=.001)
    sun = (-1.55, -1.95)
    st.tube("chalksun", [(sun[0] + .15 * math.cos(TAU * i / 20), sun[1] + .15 * math.sin(TAU * i / 20), .006) for i in range(21)], .011, chalks[2])
    for i in range(9):
        b = TAU * i / 9
        st.tube("chalkray", [(sun[0] + .20 * math.cos(b), sun[1] + .20 * math.sin(b), .006), (sun[0] + .30 * math.cos(b), sun[1] + .30 * math.sin(b), .006)], .010, chalks[2])
    words("ONE TRIP CLUB" if c.get("car") else "HI", .27, (-.08, -2.12, .006), chalks[1], rot=(0, 0, 0), depth=.001)
    # the gutter: a puddle with its owner, and a skateboard
    ball("puddle", (.52, .26, .006), paint((.16, .24, .32), .04, 1), (-.25, -3.45, -.066), seg=40)
    yel = paint((.98, .74, .06), .35, .5)
    e = st.empty("duck", (-.25, -3.45, -.05))
    ball("duckbody", (.11, .085, .07), yel, (0, 0, .05), e, 20)
    ball("duckhead", .060, yel, (-.06, -.01, .14), e, 18)
    ball("duckbeak", (.032, .024, .012), petals[1], (-.118, -.015, .135), e, 10)
    ball("duckeye", .009, dark, (-.085, -.055, .155), e, 8)
    for f in range(0, n + 1, 3):
        e.rotation_euler = (0, .08 * math.sin(f / 30 * 2.5), .5 * math.sin(f / 30 * .5))
        e.keyframe_insert("rotation_euler", frame=f)
    e = st.empty("skateboard", (-1.15, -3.55, -.07))
    e.rotation_euler.z = .35
    ball("deck", (.36, .10, .018), paint((.75, .12, .30), .5), (0, 0, .10), e, 28, 3)
    for a in (-.22, .22):
        for q_ in (-.07, .07):
            ball("wheel", (.035, .022, .035), petals[3], (a, q_, .045), e, 12)


def family_car(x, y, k=1.25):
    """Side on, the open boot on the right."""
    e = st.empty("familycar", (x, y, 0))
    e.scale = (k, k, k)
    body, dark, glass = paint((.10, .30, .62), .22, .7), paint((.03, .03, .035), .6), paint((.10, .16, .22), .12, .7)
    ball("carbody", (1.35, .62, .36), body, (0, 0, .58), e, 44, 5)
    ball("cabin", (.80, .54, .40), body, (-.05, 0, 1.06), e, 40, 4)
    for a, w in ((-.40, .27), (.27, .30)):
        box("carwindow", (w * 2, .06, .36), (a, -.53, 1.13), glass, .09, parent=e)
    for a in (-.82, .82):
        for q in (-1, 1):
            ball("tyre", (.27, .10, .27), dark, (a, q * .56, .27), e, 32, 3)
            ball("rim", (.14, .11, .14), paint(STEEL, .25, .4), (a, q * .568, .27), e, 20)
    box("handle", (.16, .03, .035), (.12, -.625, .76), paint(STEEL, .25, .4), .01, parent=e)
    ball("taillight", (.05, .10, .07), st.glow("tail", (1, .05, .03), 1.6), (1.33, -.42, .70), e, 18)
    box("bootfloor", (.74, .96, .05), (.98, 0, .93), dark, .03, parent=e)
    for a in (-.10, .60):  # doors, a sill, a mirror, a plate
        box("seam", (.014, .03, .56), (a, -.612, .66), dark, 0, parent=e)
    box("sill", (1.25, .04, .05), (0, -.60, .37), dark, .01, parent=e)
    ball("mirror", (.07, .07, .055), body, (-.66, -.66, .98), e, 18)
    ball("headlight", (.05, .11, .08), st.glow("headlight", (1, .95, .80), 1.2), (-1.32, -.40, .66), e, 18)
    st.tube("aerial", [(-.45, .2, 1.42), (-.30, .2, 1.85)], .010, dark, e)
    for a in (-.82, .82):
        for k in range(5):
            b = TAU * k / 5
            box("spoke", (.035, .02, .11), (a + .07 * math.cos(b), -.627, .27 + .07 * math.sin(b)), dark, .005, rot=(0, math.pi / 2 - b, 0), parent=e)
    for a in (-.45, .35):  # a rack with a surfboard nobody here has ever used
        box("rack", (.05, 1.0, .05), (a, 0, 1.48), dark, .01, parent=e)
    ball("surfboard", (1.05, .24, .035), paint((.93, .78, .45), .35, .4), (-.05, -.12, 1.545), e, 36)
    ball("surfstripe", (1.0, .05, .036), paint((.85, .20, .15), .35, .4), (-.05, -.12, 1.549), e, 30)
    for a, z, k in ((.92, .62, (.95, .75, .10)), (1.06, .70, (.20, .65, .35)), (1.00, .55, (.90, .25, .35))):
        ball("sticker", (.060, .012, .045), paint(k, .5), (a, -.612, z), e, 16, 4)
    for i in range(6):  # mud
        ball("mud", (.05 + .01 * (i % 3), .010, .035), paint((.25, .15, .07), .95, 0), (-.95 + .40 * i, -.612, .42 + .03 * (i % 2)), e, 10)
    lid = st.empty("lid", (.66, 0, 1.02), e)
    lid.rotation_euler.y = -1.12
    box("bootlid", (.72, 1.08, .07), (.36, 0, 0), body, .035, parent=lid)
    return e


def prop(kind, hand=None):
    """A thing around its own origin, to hold in front of the chest or put on a surface."""
    e = st.empty("prop_" + kind)
    if kind == "recap":
        card(CARD, e)
    elif kind == "baby":  # somebody's newborn, who looks like he is about to raise the rent
        skin, wrap = paint((.86, .52, .38), .5), soft((.42, .66, .90))
        ball("wrap", (.20, .17, .30), wrap, (0, 0, -.02), e, 32, 2.6)
        ball("fold", (.215, .18, .05), wrap, (0, 0, .16), e, 32, 3)
        ball("babyhead", (.215, .19, .20), skin, (0, -.01, .35), e, 36)
        ball("babynose", .032, paint((.90, .44, .32), .5), (0, -.205, .325), e, 16)
        for q in (-1, 1):
            ball("babyeye", (.044, .020, .040), paint(WHITE, .25), (q * .075, -.176, .378), e, 20)
            ball("babypupil", (.021, .012, .021), paint(BLACK, .2), (q * .072, -.194, .370), e, 14)
            ball("babylid", (.050, .026, .020), skin, (q * .075, -.180, .402), e, 18)
            st.tube("babybrow", [(q * .030, -.196, .428), (q * .118, -.168, .440)], .014, paint((.42, .40, .38), .8), e)
            ball("babyear", .042, skin, (q * .215, .01, .345), e, 14)
        st.tube("babymouth", [(-.045, -.186, .262), (0, -.194, .270), (.045, -.186, .262)], .010, paint((.30, .07, .06), .6), e)
    elif kind.startswith("score"):  # a judge's card: score7, score10
        box("card", (.50, .03, .56), (0, 0, .06), paint((.93, .90, .82), .7, 0), .03, parent=e)
        box("cardedge", (.54, .02, .60), (0, .012, .06), paint((.05, .30, .30), .6, 0), .03, parent=e)
        words(kind[5:] or "0", .50 if len(kind) < 7 else .40, (0, -.024, .06), paint((.80, .10, .05), .5), parent=e)
    elif kind == "slice":
        st.mesh_obj("cheese", [(0, -.03, -.24), (-.17, -.03, .16), (.17, -.03, .16), (0, .03, -.24), (-.17, .03, .16), (.17, .03, .16)], [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], paint((.95, .62, .12), .5, .1), False, e)
        st.tube("crust", [(-.19, 0, .18), (0, 0, .205), (.19, 0, .18)], .045, paint((.62, .30, .09), .7), e)
        for x, z in ((-.05, .09), (.07, .07), (.0, -.07)):
            ball("pepperoni", (.048, .012, .048), paint((.58, .07, .03), .5), (x, -.032, z), e, 16)
    elif kind == "phone":
        box("phone", (.17, .022, .32), (0, 0, 0), paint(BLACK, .2, .6), .02, parent=e)
        box("phonescreen", (.15, .006, .29), (0, .013, 0), st.glow("phonescreen", (.45, .75, 1), 2.0), 0, parent=e)
        ball("lens", (.022, .01, .022), paint(STEEL, .2), (-.045, -.013, .11), e, 12)
    elif kind == "burger":
        ball("bunlow", (.20, .20, .07), paint((.80, .38, .09), .5), (0, 0, -.09), e, 28, 2.6)
        ball("patty", (.215, .215, .045), paint((.12, .04, .018), .7), (0, 0, -.02), e, 28, 3)
        box("cheese", (.32, .32, .018), (0, 0, .025), paint((1, .55, .03), .4), .006, rot=(0, 0, .6), parent=e)
        ball("salad", (.225, .225, .025), paint((.20, .52, .06), .6), (0, 0, .05), e, 24)
        ball("bunhigh", (.205, .205, .13), paint((.82, .40, .10), .4, .2), (0, 0, .09), e, 28)
    elif kind == "paper":
        box("sheet", (.42, .012, .56), (0, 0, .05), paint((.92, .90, .84), .8, 0), 0, rot=(-.15, 0, 0), parent=e)
        for i in range(6):
            box("line", (.30 - .05 * (i % 3), .004, .020), (-.02 * (i % 3), -.020 + .012 * i - .03, .24 - .075 * i), paint((.20, .20, .28), .8, 0), 0, rot=(-.15, 0, 0), parent=e)
    elif kind == "keys":
        st.tube("ring", [(.09 * math.cos(a), 0, .10 + .09 * math.sin(a)) for a in (TAU * i / 20 for i in range(22))], .014, paint(STEEL, .2, .5), e)
        for i, (r, m) in enumerate(((-.45, paint(GOLD, .3, .4)), (.05, paint(STEEL, .25, .4)), (.5, paint(BLACK, .4)))):
            k = st.empty("key", (0, -.012 * i, .02), e)
            k.rotation_euler.y = r
            ball("bow", (.055, .014, .055), m, (0, 0, -.05), k, 18)
            box("blade", (.028, .012, .16), (0, 0, -.17), m, .004, parent=k)
    elif kind == "remote":
        box("remote", (.13, .05, .40), (0, 0, 0), paint((.05, .05, .06), .4, .2), .03, parent=e)
        ball("power", (.022, .012, .022), st.glow("power", (1, .10, .05), 1.6), (0, -.028, .15), e, 12)
        for i in range(8):
            ball("key", (.018, .010, .014), paint((.62, .62, .64), .5), (-.032 + .064 * (i % 2), -.027, .09 - .055 * (i // 2)), e, 10)
    elif kind in ("fry", "fries", "friesbox"):  # one single fry, a box of them, or only the box
        gold = paint((.96, .66, .16), .55)
        if kind == "fry":
            box("fry", (.045, .045, .30), (0, 0, .02), gold, .008, rot=(0, .10, 0), parent=e)
        else:
            red = paint((.72, .04, .03), .5)
            box("carton", (.24, .13, .20), (0, 0, -.03), red, .015, parent=e)
            box("cartonback", (.24, .02, .10), (0, .055, .10), red, .01, parent=e)
            box("band", (.245, .135, .05), (0, 0, -.04), paint(WHITE, .5), .012, parent=e)
        if kind == "fries":
            rnd = random.Random(4)
            for i in range(17):
                x = -.095 + .19 * (i % 6) / 5
                box("fry", (.032, .032, .24), (x, -.035 + .035 * (i // 6), .10 + rnd.uniform(-.02, .05)), gold, .006, rot=(rnd.uniform(-.12, .12), x * 1.6 + rnd.uniform(-.08, .08), 0), parent=e)
    elif kind == "hotdog":
        for q in (-1, 1):
            ball("bun", (.24, .06, .075), paint((.80, .44, .14), .55), (0, .045 * q, -.02), e, 28, 2.6)
        ball("sausage", (.28, .045, .05), paint((.58, .14, .06), .35, .3), (0, 0, .045), e, 28, 2.4)
        st.tube("mustard", [(-.20 + .04 * i, -.02 + .022 * (-1) ** i, .092) for i in range(11)], .013, paint((.95, .66, .04), .4, .2), e)
    elif kind == "bag":
        ball("sack", (.24, .19, .24), soft((.30, .20, .12)), (0, 0, -.04), e, 32, 2.6)
        ball("neck", (.12, .10, .09), soft((.30, .20, .12)), (0, 0, .22), e, 24)
        st.tube("rope", [(.115 * math.cos(a), .10 * math.sin(a), .20) for a in (TAU * i / 16 for i in range(18))], .018, paint((.80, .66, .38), .8), e)
    elif kind == "flowers":
        st.lathe("wrap", [(1e-4, -.30), (.05, -.30), (.17, .02), (.16, .03), (1e-4, .0)], paint((.90, .88, .82), .7, 0), 24, e)
        for i in range(11):
            a, r = 2.4 * i, .045 * math.sqrt(i) + .01
            x, y, z = r * math.cos(a), r * math.sin(a) * .8, .13 - r * .35
            for k in range(5):
                ball("petal", (.040, .040, .028), paint(((.86, .16, .26), (.95, .60, .66), (.95, .90, .80))[i % 3], .6), (x + .034 * math.cos(TAU * k / 5), y + .034 * math.sin(TAU * k / 5), z), e, 10)
            ball("heart", .022, paint(GOLD, .5), (x, y, z + .02), e, 10)
        for i in range(5):
            ball("leaf", (.07, .03, .05), paint((.10, .34, .10), .7), (.16 * math.cos(1.25 * i), .14 * math.sin(1.25 * i), .03), e, 12)
    elif kind == "pencil":  # a yellow one with a pink eraser
        capsule("pencil", .016, .016, .24, paint((.95, .62, .06), .45), e).location = (0, 0, .12)
        ball("eraser", (.020, .020, .024), paint((.92, .36, .42), .7), (0, 0, .13), e, 14)
        ball("lead", (.010, .010, .026), paint(BLACK, .5), (0, 0, -.13), e, 12)
    elif kind == "pen":
        o = capsule("pen", .022, .012, .26, paint((.04, .12, .42), .35, .3), e)
        o.location = (0, 0, .13)
        st.tube("chain", [(.0, 0, .14), (.06, 0, .22), (.10, 0, .12), (.16, 0, .16), (.20, 0, .02)], .010, paint(STEEL, .2, .5), e)
    elif kind == "marker":  # for writing a name: a fat white marker with a red cap end, a red band and a dark tip
        k = st.empty("marker", (0, 0, .04), e)
        k.rotation_euler.y = .4
        for n, r0, r1, l, top, c in (("body", .042, .042, .28, .14, (.92, .91, .88)), ("cap", .046, .046, .10, -.08, (.80, .06, .05)), ("band", .045, .045, .03, .11, (.80, .06, .05)), ("nose", .022, .034, .05, .20, (.80, .06, .05)), ("tip", .011, .011, .04, .245, (.03, .03, .04))):
            capsule(n, r0, r1, l, paint(c, .4, .15), k).location = (0, 0, top)
    elif kind == "gift":
        box("gift", (.40, .40, .34), (0, 0, 0), paint(RED, .4, .2), .02, parent=e)
        box("ribbon", (.08, .41, .35), (0, 0, 0), paint(GOLD, .3, .3), .01, parent=e)
        for q in (-1, 1):
            ball("bow", (.09, .05, .06), paint(GOLD, .3, .3), (q * .08, 0, .21), e, 14)
    elif kind in ("controller", "upsidedown"):
        ball("pad", (.17, .05, .085), paint((.88, .87, .84), .35, .2), (0, 0, 0), e, 28, 3)
        for q in (-1, 1):
            ball("grip", (.06, .05, .10), paint((.88, .87, .84), .35, .2), (q * .13, 0, -.07), e, 20)
            ball("stick", .025, paint(BLACK, .4), (q * .06, -.05, -.01), e, 12)
        if kind == "upsidedown":  # held the wrong way up, grips in the air
            for o in e.children:
                o.location.z, o.rotation_euler.x = -o.location.z, math.pi
    elif kind == "money":
        for i in range(5):
            box("note", (.34, .010, .16), (0, .004 * i, .02 * i), paint((.22, .46, .22), .8, 0), .002, rot=(0, .14 * (i - 2), 0), parent=e)
        ball("seal", (.045, .006, .045), paint((.55, .72, .50), .8, 0), (0, -.012, 0), e, 16)
    elif kind == "box":
        box("carton", (.52, .40, .40), (0, 0, 0), paint((.56, .33, .15), .85, 0), .015, parent=e)
        box("tape", (.09, .41, .41), (0, 0, 0), paint((.80, .62, .36), .4), .004, parent=e)
    elif kind == "cup":
        st.lathe("cup", [(1e-4, -.17), (.085, -.17), (.115, .13), (.125, .14), (1e-4, .16)], paint((.88, .10, .08), .4), 28, e)
        st.tube("straw", [(.03, 0, .10), (.05, 0, .34)], .013, paint(WHITE), e)
    elif kind == "mug":  # hot tea
        china = paint((.93, .92, .88), .25, .4)
        st.lathe("mug", [(1e-4, -.13), (.11, -.13), (.125, -.11), (.125, .12), (.112, .12), (.108, .07), (1e-4, .07)], china, 36, e)
        ball("tea", (.108, .108, .004), paint((.42, .17, .04), .15, .5), (0, 0, .085), e, 24)
        st.tube("handle", [(.12 + .075 * math.sin(a), 0, .075 * math.cos(a)) for a in (math.pi * i / 10 for i in range(11))], .018, china, e)
        for q in (-1, 1):
            st.tube("steam", [(q * .035 + .018 * math.sin(i * 1.3 + q), 0, .13 + .030 * i) for i in range(6)], .006, st.glow("steam", (.95, .95, .95), .8), e)
    elif kind == "trophy":
        st.lathe("trophy", [(1e-4, -.24), (.13, -.24), (.13, -.16), (.03, -.13), (.03, -.02), (.12, .06), (.15, .24), (.13, .24), (1e-4, .06)], paint(GOLD, .18, .6), 32, e)
    elif kind == "monitor":
        box("bezel", (.96, .06, .60), (0, 0, .1), paint(BLACK, .3), .02, parent=e)
        box("dead", (.88, .02, .52), (0, -.03, .1), st.glow("dead", (.03, .02, .06), 1), 0, parent=e)
        rnd = random.Random(2)
        for i in range(11):
            a, p = TAU * i / 11, Vector((.1, -.045, .14))
            pts = [p.copy()]
            for k in range(3):
                p += Vector((math.cos(a + rnd.uniform(-.4, .4)) * .15, 0, math.sin(a + rnd.uniform(-.4, .4)) * .10))
                p.x, p.z = max(-.43, min(.43, p.x)), max(-.15, min(.35, p.z))
                pts.append(p.copy())
            st.tube("crack", pts, .004, st.glow("crack", (.75, .85, 1), 2.2), e)
    elif kind == "basketball":
        ball("ball", .19, paint((.80, .27, .05), .6), (0, 0, 0), e, 36)
        for r in ((0, 0, 0), (math.pi / 2, 0, 0), (0, math.pi / 2, 0)):
            o = st.tube("seam", [(.190 * math.cos(a), .190 * math.sin(a), 0) for a in (TAU * i / 32 for i in range(34))], .006, paint(BLACK, .7), e)
            o.rotation_euler = r
    elif kind == "brownie":
        st.lathe("plate", [(1e-4, -.06), (.14, -.06), (.25, -.03), (.24, -.015), (1e-4, -.04)], paint(WHITE, .2, .5), 36, e)
        box("brownie", (.20, .16, .10), (0, 0, .015), paint((.10, .035, .014), .75), .02, rot=(0, 0, .3), parent=e)
    elif kind in ("plate", "dish"):  # a dish is an empty plate
        st.lathe("plate", [(1e-4, 0), (.16, 0), (.28, .04), (.27, .055), (.15, .02), (1e-4, .02)], paint(WHITE, .2, .5), 36, e)
        if kind == "plate":
            ball("food", (.13, .13, .06), paint((.70, .30, .06), .6), (0, 0, .06), e, 20)
    elif kind == "burntpan":  # what is left of dinner, still smoking
        black = paint((.018, .016, .016), .75)
        st.lathe("pan", [(1e-4, -.02), (.24, -.02), (.31, .09), (.29, .09), (.23, .01), (1e-4, .01)], paint(BLACK, .4, .3), 40, e)
        capsule("grip", .035, .030, .34, paint((.30, .08, .04), .5), e).rotation_euler = (0, math.pi / 2 + .15, 0)
        e.children[-1].location = (-.30, 0, .07)
        for x, y, r in ((0, 0, .13), (.10, .05, .09), (-.10, -.04, .10), (.02, -.10, .08)):
            ball("char", (r, r * .9, r * .7), black, (x, y, .07), e, 14)
        for q in (-1, 0, 1):
            st.tube("fume", [(q * .10 + .035 * math.sin(i * 1.1 + q), 0, .16 + .045 * i) for i in range(8)], .012, st.glow("fume", (.42, .42, .45), .55), e)
    elif kind == "clippers":  # for a haircut at home: a red body, a steel head with teeth, a cord
        box("body", (.115, .085, .26), (0, 0, -.02), paint((.80, .03, .02), .35), .035, parent=e)
        box("steel", (.125, .06, .07), (0, -.01, .145), paint(STEEL, .35, .2), .012, parent=e)
        for i in range(6):
            box("tooth", (.012, .03, .045), (-.05 + .02 * i, -.01, .195), paint(STEEL, .3, .2), .003, parent=e)
        st.tube("cord", [(0, 0, -.14), (.02, 0, -.22), (.10, .03, -.27), (.16, .08, -.22)], .012, paint(BLACK, .5), e)
    elif kind == "can":  # a tall energy drink: black with a green flash
        st.lathe("can", [(1e-4, -.17), (.065, -.17), (.08, -.15), (.08, .13), (.066, .155), (1e-4, .15)], paint((.02, .025, .03), .3, .4), 36, e)
        st.lathe("band", [(.082, -.07), (.082, .06)], paint((.10, .75, .05), .35, .3), 36, e)
        st.lathe("lid", [(1e-4, .156), (.064, .156), (.067, .163), (1e-4, .160)], paint(STEEL, .3, .2), 36, e)
    elif kind == "charger":  # a phone charger: a black plug with two gold pins, and its cable hanging down
        dark = paint((.03, .03, .035), .35, .3)
        box("brick", (.21, .15, .22), (0, 0, .05), dark, .04, parent=e)
        box("face", (.13, .01, .13), (0, -.075, .05), paint((.10, .10, .12), .4), .01, parent=e)
        for q in (-1, 1):
            box("pin", (.035, .03, .13), (q * .055, 0, .21), paint(GOLD, .25, .4), .006, parent=e)
        st.tube("cable", [(.05 * math.sin(i * .75), -.05, -.06 - .024 * i) for i in range(15)], .017, dark, e)
        box("end", (.055, .035, .09), (.05 * math.sin(10.5), -.05, -.44), paint(GOLD, .3, .3), .008, parent=e)
    elif kind == "bike":  # a blue bicycle seen from the side, standing on the floor in front of whoever holds it
        blue, black, steel = paint((.04, .20, .75), .3, .3), paint((.02, .02, .025), .7), paint(STEEL, .3, .3)
        w = st.empty("bike", (0, .10, -1.20), e)
        for x in (-.46, .46):
            c = st.empty("wheel", (x, 0, .33), w)
            c.rotation_euler.x = math.pi / 2
            st.lathe("tyre", [(.27, -.03), (.32, -.03), (.335, 0), (.32, .03), (.27, .03), (.27, -.03)], black, 40, c)
            for i in range(4):
                a = math.pi * i / 4
                st.tube("spoke", [(-.27 * math.cos(a), -.27 * math.sin(a), 0), (.27 * math.cos(a), .27 * math.sin(a), 0)], .008, steel, c)
        low, seat, bars = (-.04, 0, .30), (-.18, 0, .74), (.32, 0, .80)
        for a, b in ((low, seat), (seat, bars), (low, bars), (low, (-.46, 0, .33)), (seat, (-.46, 0, .33)), (bars, (.46, 0, .33))):
            st.tube("frame", [a, tuple((p + q) / 2 for p, q in zip(a, b)), b], .032, blue, w)
        ball("saddle", (.13, .06, .04), black, (-.20, 0, .80), w, 20)
        st.tube("bars", [(.32, 0, .78), (.31, 0, .93), (.40, -.02, .97), (.47, -.04, .93)], .022, steel, w)
        ball("grip", (.05, .035, .035), black, (.47, -.04, .93), w, 14)
        ball("pedal", (.06, .05, .02), black, (-.02, -.08, .22), w, 12)
    elif kind == "barbell":  # a steel bar with a big black and a small grey plate on each side
        bar = capsule("bar", .028, .028, 1.30, paint(STEEL, .25, .4), e)
        bar.rotation_euler.y, bar.location.x = math.pi / 2, .65  # it hangs down from its own origin, so it is turned to run from right to left
        for q in (-1, 1):
            for x, r in ((.47, .27), (.55, .21)):
                c = st.empty("side", (q * x, 0, 0), e)
                c.rotation_euler.y = math.pi / 2
                st.lathe("weight", [(1e-4, -.035), (r - .02, -.035), (r, -.02), (r, .02), (r - .02, .035), (1e-4, .035)], paint((.018, .018, .022) if r > .25 else (.30, .31, .34), .45, .2), 40, c)
    elif kind == "locker":  # the whole door of a school locker, in the colour of the wall it came from
        teal = paint((.055, .32, .35), .45, .15)
        box("door", (.56, .05, 1.28), (0, 0, 0), teal, .02, parent=e)
        box("panel", (.46, .02, 1.16), (0, -.026, 0), paint((.045, .27, .30), .45, .15), .02, parent=e)
        for k in range(4):
            box("vent", (.28, .02, .03), (0, -.040, .48 - .08 * k), paint((.02, .10, .12), .7), 0, parent=e)
        box("handle", (.045, .05, .18), (.18, -.05, .04), paint(STEEL, .3), .008, parent=e)
        for z in (-.42, .42):  # the hinges came along
            box("hinge", (.07, .04, .13), (-.30, 0, z), paint(STEEL, .35, .2), .008, rot=(0, .5 if z > 0 else -.3, 0), parent=e)
        box("sticker", (.15, .01, .15), (-.08, -.040, -.18), paint((.95, .62, .10), .7, 0), .004, rot=(0, .2, 0), parent=e)
    elif kind == "eggs":  # an open box of a dozen
        pulp, shell = paint((.36, .40, .46), .95, 0), paint((.90, .74, .58), .45)
        box("tray", (.56, .32, .10), (0, 0, .02), pulp, .03, parent=e)
        box("lid", (.56, .05, .26), (0, .185, .17), pulp, .03, rot=(-.25, 0, 0), parent=e)
        for i in range(5):
            for j in range(2):
                ball("egg", (.050, .050, .066), shell, (-.21 + .105 * i, -.075 + .14 * j, .105), e, 18)
    elif kind == "bus":  # a short yellow school bus with its passengers; its wheels are at the origin
        yellow, dark = paint((.95, .52, .02), .35, .3), paint((.03, .03, .035), .5)
        glass = paint((.20, .36, .44), .15, .4)
        ball("body", (1.32, .56, .50), yellow, (0, 0, .72), e, 48, 7)
        ball("nose", (.34, .50, .28), yellow, (1.42, 0, .48), e, 36, 5)
        ball("roof", (1.24, .50, .12), paint((.92, .90, .84), .4, .2), (0, 0, 1.22), e, 40, 5)
        for z in (.40, .60):
            box("stripe", (2.52, 1.13, .035), (0, 0, z), dark, .006, parent=e)
        for i in range(4):
            x = -.93 + .52 * i
            box("window", (.42, 1.135, .36), (x, 0, .90), glass, .02, parent=e)
            tone = [pe.SKIN[k] for k in ("light", "deep", "tan", "brown")][i]
            ball("kid", (.135, .06, .145), paint(tone, .5), (x, -.565, .87), e, 24)
            ball("kidhair", (.145, .06, .075), paint([pe.HAIR[k] for k in ("blond", "black", "brown", "ginger")][i], .7), (x, -.560, .985), e, 20)
            for q in (-1, 1):
                ball("kideye", (.036, .018, .042), paint(WHITE, .25), (x + q * .050, -.618, .89), e, 14)
                ball("kidpupil", (.018, .010, .022), paint(BLACK, .2), (x + q * .050, -.634, .888), e, 12)
            ball("kidmouth", (.030, .010, .036), paint((.25, .03, .03), .6), (x, -.622, .805), e, 12)
        words("SCHOOL BUS", .20, (0, -.572, .50), dark, parent=e, depth=.004)
        ball("lamp", (.05, .09, .09), st.glow("buslamp", (1, .90, .60), 2), (1.72, -.28, .50), e, 16)
        for x in (-.80, 1.02):
            for q in (-1, 1):
                ball("wheel", (.25, .10, .25), dark, (x, q * .50, .22), e, 28, 3)
                ball("hub", (.11, .115, .11), paint(STEEL, .4, .2), (x, q * .505, .22), e, 18)
    elif kind == "backpack":
        cloth, dark = soft((.80, .30, .04)), paint((.05, .05, .07), .7)
        ball("pack", (.25, .16, .29), cloth, (0, 0, -.02), e, 32, 3)
        ball("pocket", (.18, .08, .13), soft((.62, .20, .02)), (0, -.13, -.13), e, 28, 3)
        st.tube("zip", [(.17 * math.cos(a), -.155 - .02 * math.sin(a), .02 + .16 * math.sin(a)) for a in (math.pi * i / 12 for i in range(13))], .010, dark, e)
        st.tube("handle", [(.07 * math.cos(a), 0, .25 + .08 * math.sin(a)) for a in (math.pi * i / 10 for i in range(11))], .018, dark, e)
    elif kind == "note":  # a little handwritten sign: a big nine and a smiley face
        ink = paint((.05, .06, .20), .8, 0)
        box("sheet", (.56, .012, .40), (0, 0, .05), paint((.95, .93, .86), .8, 0), 0, parent=e)
        st.tube("nine", [(-.15 + .055 * math.cos(a), -.014, .11 + .055 * math.sin(a)) for a in (TAU * i / 16 for i in range(17))] + [(-.098, -.014, .04), (-.12, -.014, -.06)], .013, ink, e)
        st.tube("smiley", [(.11 + .115 * math.cos(a), -.014, .05 + .115 * math.sin(a)) for a in (TAU * i / 28 for i in range(29))], .011, ink, e)
        st.tube("smile", [(.11 + .065 * math.cos(a), -.014, .045 + .065 * math.sin(a)) for a in (math.pi + math.pi * i / 10 for i in range(11))], .011, ink, e)
        for q in (-1, 1):
            ball("dot", (.014, .010, .022), ink, (.11 + q * .040, -.014, .085), e, 12)
    elif kind == "volcano":  # the school project: a brown cone on a board, with lava running down
        box("board", (.46, .36, .03), (0, 0, -.12), paint((.62, .42, .22), .7), .01, parent=e)
        st.lathe("cone", [(.21, -.105), (.17, -.04), (.11, .06), (.065, .14), (.045, .14), (1e-4, .11)], paint((.20, .10, .05), .85), 40, e)
        ball("lava", (.055, .055, .03), paint((.95, .16, .01), .4), (0, 0, .135), e, 20)
        for x, y, z in ((.05, -.055, .09), (.08, -.09, .03), (-.04, -.085, .06), (-.06, -.125, -.01), (0, -.08, .09)):
            ball("lava", (.028, .028, .05), paint((.95, .16, .01), .4), (x, y, z), e, 14)
    elif kind == "photo":  # a family picture in a gold frame: mom, a boy with brown hair and the dog
        box("frame", (.56, .04, .44), (0, 0, 0), paint((.80, .48, .08), .35, .3), .02, parent=e)
        box("print", (.47, .02, .35), (0, -.018, 0), paint((.45, .70, .90), .7), .005, parent=e)
        for x, z, skin, hair, top in ((-.12, .03, (.30, .13, .06), (.06, .025, .012), (.02, .30, .14)), (.06, .03, (.90, .55, .38), (.20, .075, .025), (.02, .32, .26))):
            ball("torso", (.075, .012, .10), paint(top, .7), (x, -.034, z - .15), e, 20)
            ball("hair", (.075, .012, .075), paint(hair, .7), (x, -.034, z + .025), e, 20)
            ball("head", (.062, .014, .062), paint(skin, .6), (x, -.040, z), e, 20)
            for q in (-1, 1):
                ball("eye", (.011, .006, .014), paint(BLACK, .4), (x + q * .022, -.054, z + .005), e, 10)
        ball("dog", (.055, .014, .055), paint((.75, .73, .72), .8), (.18, -.036, -.09), e, 16)
        for q in (-1, 1):
            ball("dogear", (.016, .012, .032), paint((.23, .22, .25), .8), (.18 + q * .05, -.040, -.08), e, 10)
            ball("eye", (.009, .006, .011), paint(BLACK, .4), (.18 + q * .02, -.052, -.08), e, 10)
        ball("dognose", (.012, .008, .009), paint(BLACK, .4), (.18, -.053, -.10), e, 10)
    elif kind == "menu":  # the menu board, taken off the restaurant wall
        box("frame", (.78, .05, .50), (0, 0, 0), paint((.05, .03, .025), .5), .02, parent=e)
        box("card", (.70, .02, .42), (0, -.022, 0), paint((.88, .74, .48), .7), .005, parent=e)
        for i in range(3):
            ball("dish", (.055, .010, .034), paint((.85, .32, .04), .6), (-.23, -.036, .12 - .12 * i), e, 20)
            box("line", (.36 - .06 * (i % 2), .010, .022), (.08, -.034, .12 - .12 * i), paint((.35, .04, .03), .7), .004, parent=e)
    elif kind == "mic":
        capsule("mic", .035, .025, .26, paint(BLACK, .35), e)
        ball("micball", .065, paint(STEEL, .4), (0, 0, .05), e, 20)
    else:
        raise ValueError("No such thing: " + kind)
    return e


THINGS = ("recap", "phone", "burger", "paper", "gift", "controller", "money", "box", "cup", "trophy", "monitor", "plate", "burntpan", "mic", "baby", "slice", "score", "basketball", "brownie", "keys", "remote", "hotdog", "bag", "pen", "pencil", "flowers", "mug", "dish", "clippers", "can", "charger", "bike", "barbell", "backpack", "note", "volcano", "photo", "upsidedown", "menu", "marker", "locker", "eggs", "bus", "fry", "fries", "friesbox")


class Dog:
    """Biscuit: a round grey-and-white dog who has seen everything."""
    def __init__(self, k=1.0):
        self.root = st.empty("dog")
        self.root.scale = (k, k, k)
        g, w, dk = cloth("dog_grey", (.23, .22, .25)), cloth("dog_white", (.88, .85, .80)), plastic("dog_nose", (.012, .010, .012), .2, .6)
        self.body = st.empty("dogbody", (0, 0, 0), self.root)
        ball("rump", (.34, .36, .36), g, (0, .10, .34), self.body, 32)
        ball("dogchest", (.29, .26, .38), w, (0, -.10, .42), self.body, 32)
        for q in (-1, 1):
            capsule("foreleg", .085, .080, .30, w, self.body).location = (q * .15, -.24, .36)
            ball("paw", (.095, .13, .065), w, (q * .15, -.30, .06), self.body, 20)
            ball("thigh", (.14, .22, .20), g, (q * .28, .10, .20), self.body, 24)
            ball("hindpaw", (.09, .15, .06), w, (q * .30, -.12, .055), self.body, 20)
        self.tail = st.empty("tail", (0, .42, .34), self.body)
        capsule("tail", .065, .040, .30, g, self.tail).rotation_euler = (math.radians(130), 0, 0)
        h = self.head = st.empty("doghead", (0, -.10, .95), self.body)
        ball("dogskull", (.36, .32, .31), g, (0, 0, 0), h, 40, 2.3)
        ball("blaze", (.075, .06, .22), w, (0, -.285, .11), h, 24)
        ball("muzzle", (.23, .16, .145), w, (0, -.30, -.12), h, 32, 2.3)
        ball("dognose", (.085, .055, .060), dk, (0, -.455, -.055), h, 24)
        for q in (-1, 1):
            st.tube("jowl", [(0, -.465, -.115), (q * .06, -.46, -.175), (q * .13, -.42, -.165)], .010, dk, h)
            o = ball("dogear", (.10, .055, .20), g, (q * .335, -.02, .10), h, 24)
            o.rotation_euler = (0, q * -.42, 0)
            o.location.z = .02
        self.eye, self.lid, self.brow = {}, {}, {}
        for q in (-1, 1):
            e = st.empty("dogeye", (q * .155, -.255, .075), h)
            ball("white", (.092, .070, .096), plastic("eyewhite", (.93, .92, .90), .16, .6), (0, 0, 0), e, 28)
            p = self.eye[q] = st.empty("p", parent=e)
            ball("pupil", (.056, .020, .060), dk, (0, -.060, 0), p, 24)
            ball("glint", (.015, .008, .015), st.glow("glint", (1, 1, 1), 2.2), (-.016, -.080, .024), p, 10)
            l = self.lid[q] = st.empty("l", parent=e)
            ball("doglid", (.100, .080, .050), g, (0, -.004, .075), l, 24)
            self.brow[q] = ball("dogbrow", (.055, .020, .018), w, (q * .150, -.292, .215), h, 14)
        st.lathe("dogcollar", [(.245, -.03), (.275, 0), (.245, .03)], plastic("collar", (.75, .06, .05), .4), 36, self.body).location = (0, -.075, .70)
        ball("dogtag", (.045, .014, .050), plastic("goldclip", (.95, .60, .08), .3), (0, -.36, .635), self.body, 16)

    def perform(self, frames, fps, at, yaw, look=None, mood="neutral", seed=1, start=0):
        self.root.location, self.root.rotation_euler.z = (*at, 0), yaw
        cam = bpy.context.scene.camera
        lids = {"sad": .55, "deadpan": .75, "shocked": -.25, "happy": .2, "nervous": .1}.get(mood, .35)
        tilt = {"sad": -.5, "nervous": -.4, "angry": .4, "evil": .4}.get(mood, 0)
        for f in range(frames):
            t = f / fps
            bpy.context.scene.frame_set(f)
            g = Vector(look) if look is not None else cam.matrix_world.translation
            d = Matrix.Rotation(-yaw, 3, "Z") @ (g - self.root.location - Vector((0, 0, .95 * self.root.scale.x)))
            ty, tz = max(-1.1, min(1.1, math.atan2(d.x, -d.y))), max(-.5, min(.7, math.atan2(d.z, math.hypot(d.x, d.y))))
            pe._key(self.head, "rotation_euler", (-tz * .6 + .02 * math.sin(t * 2), .22 * st.smooth((t - .6) / .4) if mood in ("neutral", "sad") else .04 * math.sin(t * 1.7), ty * .75), f)
            pe._key(self.tail, "rotation_euler", (0, (.55 if mood == "happy" else .12) * math.sin(t * (16 if mood == "happy" else 4)), 0), f)
            pe._key(self.body, "scale", (1, 1, 1 + .012 * math.sin(t * 3)), f)
            b = max(math.exp(-(((t + seed * .37) % 2.7 - 1.3) / .06) ** 2), 0)
            for q in (-1, 1):
                pe._key(self.eye[q], "location", (max(-.03, min(.03, ty * .04)), 0, max(-.02, min(.025, tz * .05))), f)
                pe._key(self.lid[q], "location", (0, -.012 * max(lids, b), -.060 * max(lids, b * 1.6)), f)
                pe._key(self.brow[q], "rotation_euler", (0, -q * tilt, 0), f)
