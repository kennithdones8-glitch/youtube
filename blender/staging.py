"""Where the host stands in every set, what he wears, how he plays it, and how the camera frames him.

Each entry: at, scale, yaw (degrees; 0 faces the camera, 90 faces screen right), look (what he studies), outfit, act (default action),
cam (pos, target, lens) for acting shots, front = overrides for shots where he faces the viewer, light = (key colour, rim colour, power).
"""
import math

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

import studio as st
import host
from host import Host

WARM, COOL, SEA = (1, .80, .60), (.35, .72, .90), (.60, .95, .92)
SETS = {
    "gears_macro": dict(at=(-.30, -2.75, -.57), scale=.66, yaw=30, look=(.6, -1.2, .2), outfit="none", act="point", cam=((.45, -6.6, 1.35), (.0, -1.6, .32), 40),
                        front=dict(at=(-.25, -3.0, -.57), yaw=4, cam=((.25, -6.0, .85), (-.08, -2.4, .28), 44)), light=(WARM, COOL, 1)),
    "shipwreck": dict(at=(-.72, -3.1, .50), scale=.55, yaw=10, look=(1.4, .6, .5), outfit="none", act="swim", cam=((-.7, -6.0, 1.7), (-.15, 1.0, 1.35), 30),
                      front=dict(at=(-.45, -2.0, .62), yaw=-6, cam=((-.55, -5.7, 1.65), (-.35, 0, 1.5), 34)), light=(SEA, SEA, 1.1)),
    "museum_artifact": dict(at=(-1.72, -1.0, -.78), scale=0.95, yaw=36, look=(-.1, -.2, 1.7), outfit="none", act="lean_in", cam=((-.2, -7.4, 1.75), (-.55, 0, 1.12), 42),
                            front=dict(at=(-1.15, -1.75, -.78), yaw=-4, cam=((-.35, -6.4, 1.45), (-.62, 0, 1.18), 44)), light=(WARM, COOL, .8)),
    "mechanism_assembly": dict(at=(-1.62, -1.5, -.30), scale=0.88, yaw=32, look=(0, 0, 1.6), outfit="none", act="point", cam=((-.1, -8.6, 2.1), (-.42, 0, 1.38), 40),
                               front=dict(at=(-1.05, -2.6, -.30), yaw=2, cam=((-.25, -7.7, 1.75), (-.45, 0, 1.45), 42)), light=(WARM, COOL, .8)),
    "eclipse": dict(at=(-.22, -7.35, -.92), scale=.37, yaw=6, look=(.6, -2, .9), outfit="none", act="float", cam=None, front=dict(at=(-.14, -7.55, -.98), yaw=0), light=((1, .86, .70), (.45, .62, 1), 2.6)),
    "temple": dict(at=(-2.45, -5.1, None), calm=.13, scale=.80, yaw=4, look=(2.5, -2.5, 4.2), outfit="none", act="point", cam=((-3.0, -10.4, 1.9), (-.9, 4, 2.7), 33),
                   front=dict(at=(-2.55, -6.3, None), yaw=-8, cam=((-2.7, -10.4, 2.0), (-1.2, 4, 2.7), 31)), light=((1, .74, .50), (.65, .75, 1), .9)),
    "ancient_ship": dict(at=(0.05, -2.6, 1.12), scale=.80, yaw=-22, look=(9, -12, 3.0), outfit="none", act="brace", ship=True, cam=((-2.2, -9.2, 3.6), (.75, -1.7, 2.45), 35),
                         front=dict(scale=1.0, yaw=-36, cam=((-2.3, -9.0, 2.9), (.95, -1.7, 2.45), 31)), light=((.95, .90, .85), COOL, 1.6)),
    "orrery": dict(at=(-.80, -5.2, -.12), calm=.16, scale=.80, yaw=22, look=(1.6, -3.5, 1.6), outfit="none", act="float", cam=((.2, -9.4, 2.1), (-.1, 0, .75), 33),
                   front=dict(at=(-.35, -5.3, .25), yaw=-3, cam=((.1, -9.0, 2.4), (-.1, 0, .55), 36)), light=(WARM, (.45, .65, 1), 2.6)),
    "dinosaur_valley": dict(at=(-1.15, -2.2, None), scale=.80, yaw=30, look=(3, -1.5, 2.6), outfit="none", act="point", cam=((-.7, -7.7, 1.75), (.25, 5, 2.55), 31),
                            front=dict(at=(-.95, -3.4, None), yaw=0, cam=((-.55, -7.6, 1.6), (.2, 5, 2.35), 34)), light=((1, .80, .56), (.65, .85, 1), .9)),
    "arms_hall": dict(at=(-1.15, -2.3, 0), scale=.92, yaw=30, look=(.6, .8, 3.4), outfit="none", act="point", cam=((-.35, -8.6, 1.7), (-.25, 0, 2.15), 35), calm=.35,
                      front=dict(at=(0, -2.7, 0), yaw=0, cam=((0, -8.8, 1.7), (0, 0, 2.25), 35)), light=(WARM, COOL, 1.1)),
    "desert_dig": dict(at=(-1.35, -2.2, None), scale=.85, yaw=30, look=(.6, 1.4, -.3), outfit="none", act="point", cam=((-.7, -7.6, 3.7), (.15, 2, 1.0), 33), calm=.3,
                       front=dict(at=(-.7, -3.0, None), yaw=0), light=((1, .84, .62), (.60, .78, 1), 1)),
    "fossil_shop": dict(at=(-1.10, -1.5, 0), scale=.88, yaw=36, look=(.9, 1.0, 1.5), outfit="none", act="lean_in", cam=((-.5, -6.9, 1.9), (-.12, 1, 1.75), 34), calm=.35,
                        front=dict(at=(-.7, -2.2, 0), yaw=0), light=(WARM, COOL, .9)),
    "skeleton_assembly": dict(at=(-1.55, -3.6, 0), scale=.80, yaw=26, look=(.4, 1, 2.6), outfit="none", act="amazed", cam=((-.2, -10.6, 2.0), (.0, 0, 2.05), 35), calm=.3,
                              front=dict(at=(-1.0, -4.2, 0), yaw=0), light=(WARM, COOL, 1.1)),
    "giant_river": dict(at=(-1.20, -2.6, None), scale=.82, yaw=30, look=(1.4, 3, 2.6), outfit="none", act="point", cam=((-.9, -8.2, 1.9), (.15, 3, 2.15), 31), calm=.3,
                        front=dict(at=(-.8, -3.3, None), yaw=0), light=((1, .80, .56), (.65, .85, 1), .9)),
    "white_stage": dict(at=(0, 0, 0), scale=1, yaw=0, look=(0, -8, 1.2), outfit="none", act="dance", cam=None, front={}, light=((1, 1, 1), (1, 1, 1), 0)),
    "map_flyover": dict(at=(-1.35, -1.75, -.06), scale=.80, yaw=36, look=(.3, -.8, .4), outfit="none", act="point", cam=((.35, -7.4, 4.0), (-.32, -.2, .55), 41),
                        front=dict(at=(-1.0, -2.3, -.06), yaw=2, cam=((.05, -7.2, 3.0), (-.25, -.4, .65), 38)), light=(WARM, COOL, .7)),
}

import scenes_jelly  # noqa: E402  (newer sets keep their staging next to the scene)
import scenes_wow  # noqa: E402
import scenes_dance  # noqa: E402
import scenes_sun  # noqa: E402
import scenes_sky  # noqa: E402
import scenes_ice  # noqa: E402
import scenes_emu  # noqa: E402
import scenes_boston  # noqa: E402
import scenes_bloop  # noqa: E402
import scenes_astrocat  # noqa: E402
import scenes_stones  # noqa: E402
import scenes_ghost  # noqa: E402
import scenes_hoax  # noqa: E402
import scenes_crystal  # noqa: E402
import scenes_spycat  # noqa: E402
import scenes_storm  # noqa: E402
import scenes_race  # noqa: E402
import scenes_meat  # noqa: E402
import scenes_wojtek  # noqa: E402
import scenes_togo  # noqa: E402
import scenes_wave  # noqa: E402
import scenes_glass  # noqa: E402
import scenes_hell  # noqa: E402
import scenes_green  # noqa: E402
import scenes_oak  # noqa: E402
import scenes_pigeon  # noqa: E402
import scenes_cicada  # noqa: E402
import scenes_fly  # noqa: E402
import scenes_bay  # noqa: E402
import scenes_falls  # noqa: E402
import scenes_flame  # noqa: E402
import scenes_voynich  # noqa: E402
import scenes_movile  # noqa: E402
import scenes_centralia  # noqa: E402
import scenes_goat  # noqa: E402
import scenes_frog  # noqa: E402
import scenes_derin  # noqa: E402
import scenes_sam  # noqa: E402
import scenes_hess  # noqa: E402
import scenes_hachi  # noqa: E402
import scenes_eel  # noqa: E402
import scenes_decoy  # noqa: E402
import scenes_longyou  # noqa: E402
import scenes_nazca  # noqa: E402
import scenes_mike  # noqa: E402

SETS.update({**scenes_jelly.SETS, **scenes_wow.SETS, **scenes_dance.SETS, **scenes_sun.SETS, **scenes_sky.SETS, **scenes_ice.SETS, **scenes_emu.SETS, **scenes_boston.SETS, **scenes_bloop.SETS, **scenes_astrocat.SETS, **scenes_stones.SETS, **scenes_ghost.SETS, **scenes_hoax.SETS, **scenes_crystal.SETS, **scenes_spycat.SETS, **scenes_storm.SETS, **scenes_race.SETS, **scenes_meat.SETS, **scenes_wojtek.SETS, **scenes_togo.SETS, **scenes_wave.SETS, **scenes_glass.SETS, **scenes_hell.SETS, **scenes_green.SETS, **scenes_oak.SETS, **scenes_pigeon.SETS, **scenes_cicada.SETS, **scenes_fly.SETS, **scenes_bay.SETS, **scenes_falls.SETS, **scenes_flame.SETS, **scenes_voynich.SETS, **scenes_movile.SETS, **scenes_centralia.SETS, **scenes_goat.SETS, **scenes_frog.SETS, **scenes_derin.SETS, **scenes_sam.SETS, **scenes_hess.SETS, **scenes_hachi.SETS, **scenes_eel.SETS, **scenes_decoy.SETS, **scenes_longyou.SETS, **scenes_nazca.SETS, **scenes_mike.SETS})


def _set(name, h):
    s = dict(SETS[name])
    if h["front"]:
        s.update(s["front"])
    return s


def frame(name, h):
    st.FRAMING.clear()
    if h:
        s = _set(name, h)
        if s["cam"]:
            p, t, lens = s["cam"]
            at = s["at"]
            st.FRAMING.update(pos=p, target=t, lens=lens, fstop=3.2, calm=s.get("calm", .38 if h["front"] else .5), hero=s.get("hero"))
            if not s.get("ship") and at[2] is not None:
                st.FRAMING["focus"] = (at[0], at[1], at[2] + 1.2 * s["scale"])


def keep_in_frame(hero, k, frames):
    """Slide him sideways, as seen by the camera, until his whole head and body fit in every part of the move."""
    scn, cam = bpy.context.scene, bpy.context.scene.camera
    lo, hi = 1.0, 0.0
    for f in (0, frames // 2, frames - 1):
        scn.frame_set(f)
        right = cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
        mid = hero.root.matrix_world @ Vector((0, 0, 1.1))
        a, b = (world_to_camera_view(scn, cam, mid + right * d * k).x for d in (-.70, .70))
        lo, hi = min(lo, a), max(hi, b)
        unit = (b - a) / (1.40 * k)
    move = max(0, .035 - lo) if hi < .965 else min(0, .965 - hi)
    if move:
        w = hero.root.matrix_world.copy()
        w.translation += Vector((right.x, right.y, 0)).normalized() * (move / unit)
        hero.root.matrix_world = w
        bpy.context.view_layer.update()
    scn.frame_set(0)


def enter(name, ctx, h):
    s = _set(name, h)
    x, y, z = s["at"]
    if z is None:  # stand on whatever ground the set has here
        bpy.context.view_layer.update()
        z, deps = 60, bpy.context.evaluated_depsgraph_get()
        while True:  # branches and leaves overhead are not ground
            ok, hit, _n, _i, o, _m = bpy.context.scene.ray_cast(deps, (x, y, z), (0, 0, -1))
            if not ok or not o.get("scan"):
                break
            z = hit.z - .001
        z = hit.z if ok else 0
    host.CUTOUT[0] = name == "white_stage"
    hero = Host(s["outfit"])
    k = s["scale"]
    hero.root.scale = (k, k, k)
    hero.root.location, hero.root.rotation_euler = (x, y, z), (0, 0, math.radians(s["yaw"] * (1 if s.get("ship") else .5)))
    if s.get("ship"):
        hero.root.parent = ctx.ship
    keep_in_frame(hero, k, ctx.frames)
    action = s["act"] if s["act"] in ("swim", "float", "brace") else h.get("action") or s["act"]  # water, space and rough seas dictate how he moves
    key, rim, power = s["light"]
    bpy.context.view_layer.update()
    c = hero.root.matrix_world @ Vector((0, 0, 1.25))
    cam = bpy.context.scene.camera.matrix_world.translation
    to = (cam - c).normalized()
    side = Vector((-to.y, to.x, 0)).normalized()
    # a small portrait rig that follows him: key by the lens, rim from behind
    a = st.light("AREA", c + (to * 1.9 - side * 1.5 + Vector((0, 0, 1.1))) * k, c, 62 * power * k * k, key, 1.1 * k)
    b = st.light("AREA", c + (-to * 1.5 + side * 1.2 + Vector((0, 0, 1.0))) * k, c, 95 * power * k * k, rim, .8 * k)
    for o in (a, b):
        o.visible_glossy = o is a and s["outfit"] != "helmet"
    if s["outfit"] == "helmet":  # no square lamp reflections in the glass
        for o in bpy.context.scene.objects:
            if o.type == "LIGHT" and o.data.type == "AREA":
                o.visible_glossy = False
    c = c.copy()
    hero.perform(ctx.frames, ctx.fps, action, h["front"], s["look"], h.get("mood", "curious"), h.get("meow"), ctx.seed)
    return c
