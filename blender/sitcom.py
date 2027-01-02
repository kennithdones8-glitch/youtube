"""One cut of a comedy story: a place, the people in it, what they do, and a camera on whoever matters."""
import math
import random

import bpy
from mathutils import Matrix, Quaternion, Vector, noise

import people
import places
import plays
import studio as st


MOODS = {  # how a scene is lit, beside the usual bright day: strength and colour of the main lamp and of the soft light around it
    "golden": (1.15, (1, .66, .34), .62, (1, .80, .62)),  # late sun, for a sweet or a proud moment
    "gloomy": (.42, (.80, .88, 1), .80, (.62, .70, .86)),  # rain outside, bad news
    "tense": (.72, (1, .80, .60), .08, (.40, .50, .95)),  # one hard lamp and dark corners, for a showdown
    "party": (.70, (1, .36, .72), .45, (.36, .50, 1)),
}


def _light(info, night, ctx):
    out = info.get("outside")
    mood = MOODS.get(ctx.get("light"))
    if out and not night:
        st.world_color((.50, .70, .95), .75)
        st.light("SUN", (-4, -6, 7), (0, 0, 0), 3.4, (1, .90, .74), .05)
    elif not out:
        st.world_color((.20, .22, .34) if night else (.80, .80, .95), .24 if night else .50)
    # one warm lamp, low and from the side, so faces have a bright and a dark half and shadows are long; cool light fills the rest
    k = .62 if out and not night else 1
    warm = (1, .80, .58) if not night else (1, .68, .44)
    for loc, to, e, c, size in (((-4.6, -4.4, 3.5), (.3, .2, 1.1), 620 * k, warm, .8), ((4.4, -4.4, 2.2), (0, 0, 1.2), (150 if night else 130) * k, (.66, .70, 1) if night else (.95, .86, .84), 3.5), ((2.6, 1.4, 4.4), (0, -.9, 1.3), 80, (1, .78, .56), .9), ((-2.6, 1.3, 4.4), (0, -.9, 1.3), 70, (.50, .66, 1), 1.0)):
        o = st.light("AREA", loc, to, e * (1.12 if e > 500 and not night else 1) * (.62 if info.get("inside_car") else 1), c, size)
        o.visible_glossy = size > 2
        if loc[1] > 0:
            o.data.spread = 1.6  # keep the back lights off the wall
        if mood:
            main, soft = mood[:2], mood[2:]
            k2, col = main if e > 500 else soft
            o.data.energy *= k2
            o.data.color = col if e > 500 else [a * b for a, b in zip(o.data.color, col)]
    if mood:
        for x in bpy.data.objects:
            if x.type == "LIGHT" and x.data.type == "SUN":
                x.data.energy *= mood[0]
                x.data.color = mood[1]
        bg = next((q for q in bpy.context.scene.world.node_tree.nodes if q.type == "BACKGROUND"), None)
        if bg:
            bg.inputs[1].default_value *= mood[2]
            bg.inputs[0].default_value = [a * b for a, b in zip(bg.inputs[0].default_value, (*mood[3], 1))]


def build(spec):
    scn = bpy.context.scene
    n, fps = spec["frames"], spec["fps"]
    night = bool(spec.get("night"))
    c = {"season": spec.get("season", ""), "night": night, "frames": n, "court": bool(spec.get("play")), **(spec.get("params") or {})}
    info = places.PLACES[spec["place"]](c)
    places.season(c["season"], info)
    _light(info, night, c)
    cd = bpy.data.cameras.new("cam")
    cam = st.link(bpy.data.objects.new("cam", cd))
    scn.camera = cam
    marks, spots, crew = info["marks"], {}, {}
    places.CARD = c.get("card") or places.CARD
    taken = set()
    for m in spec["cast"]:
        want = m.get("at") if m.get("at") in marks else next(k for k in ("left", "right", "center", "seat2", "seat3", "back", "far", "driver", "passenger") if k in marks and k not in taken)
        taken.add(want)
        x, y, yaw, seat = marks[want]
        lift = info.get("high", {}).get(want, 0)
        spots[m["who"]] = (x, y, math.radians(yaw), seat, lift)
    for m in spec["cast"]:  # people turn part of the way to whoever they look at
        who, t = m["who"], m.get("look", "camera")
        x, y, yaw, seat, lift = spots[who]
        if t in spots and t != who and seat is None and who != "biscuit" and m.get("act") not in ("walk", "run"):
            a = math.atan2(spots[t][0] - x, y - spots[t][1])
            spots[who] = (x, y, .45 * yaw + .40 * max(-1.0, min(1.0, a)), seat, lift)
    size = {m["who"]: (1.0 if m["who"] == "biscuit" else people.CAST[m["who"]]["size"]) for m in spec["cast"]}

    def face(who):
        x, y, yaw, seat, lift = spots[who]
        k = size[who]
        if who == "biscuit":
            return Vector((x, y - .3, .98 + (seat or 0) + lift))
        big = people.CAST[who].get("big", people.HEAD)
        base = (seat / k + .10) if seat is not None else people.HIP
        return Vector((x, y - .2 * k, (base + .06 + .60 + .37 * big) * k + lift))

    game = None
    if spec.get("play") and spec["place"] == "gym":
        g = spec["play"]
        game = plays.play(g["kind"], g["by"], g["on"], size, n / fps, spec.get("seed", 1))
        for i, m in enumerate(m for m in spec["cast"] if m["who"] not in (g["by"], g["on"])):  # everybody else stays off the court
            spots[m["who"]] = (-2.75, 1.1 - 1.25 * i, math.radians(82), None, 0)
        for w in (g["by"], g["on"]):
            x, y, _, a = game.way(w, 0)
            spots[w] = (x, y, a, None, 0)
    shot = spec["camera"]
    kind, on = shot["kind"], shot.get("on") if shot.get("on") in spots else spec["cast"][0]["who"]
    if kind in ("close", "low") and any(m["who"] == on and m.get("act") in people.BIG and m["act"] not in ("cheer", "flex") for m in spec["cast"]):
        kind = "full"  # nobody dances for a picture of their face
    pos, tgt, lens = (Vector(info["wide"][0]), Vector(info["wide"][1]), info["wide"][2])
    if kind == "close":
        f = face(on)
        k = max(.80, size[on])
        rnd = random.Random(spec.get("seed", 1))  # no two close-ups are framed quite alike
        near = rnd.choice((.86, 1.0, 1.0, 1.16))
        if next(m for m in spec["cast"] if m["who"] == on).get("act") in ("laugh", "cheer", "stomp", "headgrab", "score"):
            near = max(1.0, near)  # big gestures need room
        if any(m["who"] == on and m.get("act") == "flex" and m.get("swole") for m in spec["cast"]):  # both of those arms have to fit in
            near = 1.5
        if next(m for m in spec["cast"] if m["who"] == on).get("act") == "lean":  # the face comes along, so the picture does too
            near = max(1.0, near)
            f = f + Matrix.Rotation(spots[on][2], 3, "Z") @ Vector((.06, -.26, -.03)) * k
        yaw = spots[on][2] * .85 + rnd.uniform(.08, .24) * (1 if shot.get("side", 1) > 0 else -1)
        d = Matrix.Rotation(yaw, 3, "Z") @ Vector((0, -1, .045))
        lens, tgt = 60, f + Vector((0, 0, -.27 * k))
        tgt.z -= .10 * (near - 1) * 4 * k
        if next(m for m in spec["cast"] if m["who"] == on).get("prop") == "recap":  # the number on the card stays clear of the captions
            tgt += Matrix.Rotation(spots[on][2], 3, "Z") @ Vector((.10, -.45, 0)) * k  # and the whole card is in the picture
            tgt.z = f.z - .74 * k
        pos = tgt + d * 3.55 * k * near
        if info.get("inside_car"):
            pos = tgt + Vector(((-.45 if near < 1 else -.15 if near == 1 else -.85) * (math.copysign(1, f.x) if f.x else 1), -3.5 * near, .12))
        elif on == "biscuit":
            pos = tgt + d * 2.6
    elif kind == "two":
        who = [w for w in ([on, shot.get("with")] if shot.get("with") in spots else list(spots)[:2]) if w]
        fs = [face(w) for w in who]
        mid = sum(fs, Vector()) / len(fs)
        wide = max((abs(a.x - b.x) for a in fs for b in fs), default=0) + 1.25
        low = min(f.z for f in fs)
        lens = 48
        tgt = Vector((mid.x, mid.y, .5 * mid.z + .5 * low - .34))
        dist = max(4.4, wide / (36 * 9 / 16) * lens)
        if "beside" in [m.get("at") for m in spec["cast"]]:  # one holds something up right next to the other: both faces, close
            dist, tgt.z = 3.9, tgt.z + .06
        side = .10 if shot.get("side", 1) > 0 else -.10
        pos = tgt + Matrix.Rotation(side, 3, "Z") @ Vector((0, -dist, .22))
    elif kind == "wide":
        xs = [face(w).x for w in spots]
        tgt.x = pos.x = (min(xs) + max(xs)) / 2 * .6
    elif kind in info.get("views", {}):  # a look at something else than the people: they stand aside
        pos, tgt, lens = Vector(info["views"][kind][0]), Vector(info["views"][kind][1]), info["views"][kind][2]
    elif kind == "board":  # the big card in somebody's hands
        lens, tgt = 60, face(on) + Matrix.Rotation(spots[on][2], 3, "Z") @ Vector((.10, -.45, -.78)) * size[on]
        pos = tgt + Matrix.Rotation(spots[on][2] * .9, 3, "Z") @ Vector((0, -3.6, .10))
    elif kind == "full":  # one person from head to toe
        f = face(on)
        lens, tgt = 45, Vector((f.x * .9, f.y, .60 * f.z))
        pos = tgt + Vector((.25, -5.6 * max(.85, size[on]), .30))
        if any(m["who"] == on and m.get("act") == "down" for m in spec["cast"]):  # lying on the floor: from a bit above, all of them
            x = f.x - math.copysign(.60, f.x)
            tgt, pos, lens = Vector((x, f.y, .20)), Vector((x, f.y - 4.9, 2.5)), 50
    elif kind == "lift":  # from the shoes to the top of what they carry
        f = face(on)
        lens, tgt = 34, Vector((f.x * .55, f.y, 2.02))
        pos = tgt + Vector((.2, -6.5, -.55))
    elif kind == "aboard":  # the faces in the windows of the bus
        x, y = spots[on][:2]
        lens, tgt = 50, Vector((x + .02, y - .3, 2.26 * size[on]))
        pos = tgt + Vector((-.55, -4.7, .05))
    elif kind == "low":  # looking up at somebody powerful
        f = face(on)
        lens, tgt = 38, f + Vector((0, 0, -.42))
        pos = Vector((f.x + .35, f.y - 3.3, max(.35, f.z - 1.35)))
    move, last = shot.get("move", "push"), max(1, n - 1)
    rel = pos - tgt
    rel = Matrix.Rotation(math.radians(shot.get("turn", 0)), 3, "Z") @ rel * shot.get("back", 1)  # what the picture check or the owner asked for
    for f in range(n):
        u = f / last
        k = {"push": 1.03 - .07 * u, "pull": .96 + .10 * u, "crash": 1.10 - .30 * st.smooth(min(1, f / (fps * .28))), "hold": 1.0, "creep": 1.05 - .22 * u}.get(move, 1.0)
        q = tgt + rel * k
        amp = .003 + (.016 if move == "crash" and f < fps * .5 else 0) + (.010 if shot.get("shake") or move == "handheld" else 0)
        q += Vector([noise.noise(Vector((f * (.03 + 8 * amp), a, 0))) for a in (1, 5, 9)]) * rel.length * amp
        cam.location, cam.rotation_mode = q, "QUATERNION"
        cam.rotation_quaternion = (tgt - q).to_track_quat("-Z", "Y")
        if shot.get("roll"):  # a crooked picture for a crooked plan
            cam.rotation_quaternion = cam.rotation_quaternion @ Quaternion((0, 0, 1), math.radians(shot["roll"]) * (1 if shot.get("side", 1) > 0 else -1))
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
    cd.lens, cd.clip_end = lens, 300
    if game:  # from the side line, going along with the game
        far, kind = 7.4, "wide"
        for f in range(n):
            y, h, across = game.camera(f / fps)
            q, tgt = Vector((far, y - .35, h + .12)), Vector((0, y, h))
            cam.location, cam.rotation_quaternion = q, (tgt - q).to_track_quat("-Z", "Y")
            cd.lens = 20.25 * far / across
            cam.keyframe_insert("location", frame=f)
            cam.keyframe_insert("rotation_quaternion", frame=f)
            cd.keyframe_insert("lens", frame=f)
        rel, cd.dof.focus_distance = Vector((far, 0, 0)), 7.2
        st.light("AREA", (5.2, -3.4, 4.2), (0, 0, 1.2), 250, (1, .90, .76), 1.6)
        st.light("AREA", (-3.4, -1.0, 6.5), (-4.2, -2, 1), 70, (.95, .9, .9), 3)
    cd.dof.use_dof, cd.dof.focus_distance, cd.dof.aperture_fstop = True, rel.length * .985, 2.2 if kind == "close" else 4.5
    for who, at in info.get("crowd", ()):  # classmates in the background, wherever a seat is free
        if who not in spots and at in marks and at not in taken and kind != "low":
            x, y, yaw, seat = marks[at]
            spots[who], size[who] = (x, y, math.radians(yaw), seat, 0), people.CAST[who]["size"]
            crew_look = shot.get("on")
            spec["cast"].append({"who": who, "at": at, "act": "idle", "mood": "deadpan", "look": crew_look, **(spec.get("class") or {})})
    hidden = set(spots) if kind in info.get("views", {}) else set()
    if kind in ("close", "low", "board"):  # whoever would stand in front of the lens steps out of this cut
        a, b = Vector((pos.x, pos.y)), Vector(spots[on][:2])

        def blocks(at):
            v, ray = Vector(at) - a, b - a
            return v.dot(ray) / ray.length < ray.length - .25 and abs(v.x * ray.y - v.y * ray.x) / ray.length < .95
        hidden = {w for w, s in spots.items() if w != on and blocks(s[:2])}
        ray = (b - a).normalized()
        for w, s in spots.items():  # and nobody stands right behind them, or it looks like one person with two heads
            v = Vector(s[:2]) - a
            if w != on and w not in hidden and s[3] is None and v.length > (b - a).length and abs(v.x * ray.y - v.y * ray.x) / v.length < .15:
                hidden.add(w)
        for w, _ in info.get("crowd", ()):  # nobody sits exactly behind the head we look at
            if w in spots and w != on and w not in hidden:
                v = Vector(spots[w][:2]) - a
                if abs(v.x * ray.y - v.y * ray.x) / v.length < .13:
                    hidden.add(w)
        taken = [Vector(s[:2]) for w, s in spots.items() if w not in hidden and s[3] is not None]
        for x, y, objs in info.get("sets", ()):  # and so do empty desks and chairs
            if blocks((x, y)) and all((Vector((x, y)) - q).length > .3 for q in taken):
                for o in objs:
                    o.hide_render = True
    def face_of(who, t):
        x, y, z, _ = game.way(who, t)
        return Vector((x, y, z + 1.9 * size[who]))
    # the people
    things = {"monitor": info.get("monitor"), "tray": info.get("tray"), "camera": None}
    for i, m in enumerate(spec["cast"]):
        who = m["who"]
        if who in hidden:
            continue
        x, y, yaw, seat, lift = spots[who]
        t = m.get("look", "camera")
        other = next((w for w in spots if w != who), None)
        look = face(t) if t in spots and t != who else Vector(things[t]) if things.get(t) else (Vector((x + .6, y - 4, 2.9)) if t == "up" else Vector((x - .3, y - 1.2, .1)) if t == "down" else Vector((x + 5, y - 2.5, 1.7)) if t == "away" else None if t == "camera" or not other else face(other))
        if t in spots and t != who and kind == "close" and who == on:
            look = look.lerp(cam.location, .45)  # keep some of the face for the viewer
        if who == "biscuit":
            p = places.Dog(.95)
            p.perform(n, fps, (x, y), yaw, look, m.get("mood", "neutral"), i + 1)
            p.root.location.z = (seat or 0) + lift
            crew[who] = p
            continue
        if m.get("glance"):  # [where they look first, the second at which they turn]
            t0, at = m["glance"]
            first = face(t0) if t0 in spots else cam.location.copy() if t0 == "camera" else Vector((x - .3, y - 1.2, .1))
            look = lambda f, a=first, b=look or cam.location.copy(), at=at + .04 * (i % 4): a.lerp(b, st.smooth(min(1, max(0, (f / fps - at) / .17))))  # noqa: E731
        extra = {k: m[k] for k in ("hat", "apron", "hatcol", "glasses", "stache", "tie", "top", "gown", "style", "shaved", "swole", "stuffed") if m.get(k) is not None}
        if m.get("wears") and "top" not in extra:  # another shirt than last time
            extra["top"] = (people.CAST[who]["top"][0], tuple(m["wears"]))
        p = crew[who] = people.Person(who, extra)
        more = {}
        if game:
            more["front"] = plays.SIDE
            if who in (game.by, game.on):
                more.update(path=lambda t, w=who: game.way(w, t), pose=lambda t, w=who: game.pose(w, t))
            look = (lambda f, w=who: face_of(game.on if w != game.on else game.by, f / fps)) if not game.ball else lambda f, w=who: (plays.HOOP if w == game.by and game.kind != "cross" else face_of(game.by, f / fps) if w == game.on and f / fps < game.go else game.ball(f / fps))  # noqa: E731
        act = "fiver" if m.get("act") == "five" and x > 0 else m.get("act", "idle")  # with the hand on the side of the other one
        p.perform(n, fps, (x, y), yaw, seat, m.get("mood", "neutral"), act, look, m.get("talk"), lips=m.get("lips"), shout=bool(m.get("shout")), seed=spec.get("seed", 1) + i, tears=bool(m.get("tears")), **more)
        if m.get("bags"):  # the whole shop hangs on two arms and a neck
            places.hang_bags(p, m["bags"], n, fps, m.get("act") == "waddle", bool(m.get("neck", True)))
        if lift:
            for fc in p.root.animation_data.action.fcurves:
                if fc.data_path == "location" and fc.array_index == 2:
                    for k in fc.keyframe_points:
                        k.co.y += lift
                        k.handle_left.y += lift
                        k.handle_right.y += lift
        if game:
            pass
        elif m.get("act") in ("dribble", "shoot"):
            o = places.prop("basketball")
            o.parent, o.scale = p.root, (1.0, 1.0, 1.0)
            for f in range(n):
                o.location, o.rotation_euler = people.ball_at(m["act"], f / fps), (f * .22, 0, .4)
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("rotation_euler", frame=f)
        elif m.get("act") == "bonk":
            o, P = places.prop("basketball"), face(who) + Matrix.Rotation(yaw * .5, 3, "Z") @ Vector((0, -.50, .02)) * size[who]
            for f in range(n):
                q = P + people.bonk_at(f / fps)
                if q.z < .14:  # it bounces off, lower every time
                    q.z = .14 + abs(q.z - .14) % .5 * .35
                o.location, o.rotation_euler = q, (f * .30, 0, .4)
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("rotation_euler", frame=f)
        elif m.get("prop"):
            o = places.prop(m["prop"])
            o.parent = p.chest
            if m["prop"] == "pencil":  # in the right hand, point down on the paper, going along with it
                curves = [fc for fc in p.hand[-1].animation_data.action.fcurves if fc.data_path == "location"]
                o.rotation_euler = (math.pi - .55, -.45, 0) if m.get("act") in ("erase", "panic", "rub") else (.40, -.45, 0)  # the pink end down to rub something out
                for f in range(n):
                    o.location = Vector([fc.evaluate(f) for fc in curves]) + Vector((-.02, -.09, .10))
                    o.keyframe_insert("location", frame=f)
                continue
            one = m["prop"] in ("phone", "mic", "cup", "burger", "money", "slice", "flowers", "keys", "remote", "hotdog", "bag", "mug", "fry", "fries")
            if m["prop"] == "bus":  # carried over the head, a little askew
                for f in range(n):
                    o.location = (0, 0, 1.31 + .025 * math.sin(f / fps * 2.6))
                    o.rotation_euler = (0, .035 * math.sin(f / fps * 1.9), -.22)
                    o.keyframe_insert("location", frame=f)
                    o.keyframe_insert("rotation_euler", frame=f)
            elif m.get("act") == "score":  # the card rises with the hands
                for f in range(n):
                    o.location = (0, -.52, .0 + .24 * st.smooth(min(1, max(0, (f / fps - .08) / .22))))
                    o.keyframe_insert("location", frame=f)
            elif m.get("act", "idle") in ("hold", "phone", "sip"):
                o.location = (-.08, -.50, .30) if m["act"] == "phone" else (0, -.54 - (.07 if m["prop"] == "paper" else 0) - .12 * (m.get("swole") or 0), {"baby": .06, "plate": .30, "dish": .30, "locker": .06}.get(m["prop"], .24))  # a plate lies on the hands, not around them
                o.rotation_euler.x = -.25 if m["prop"] in ("phone", "paper") else 0
                if info.get("tray") and seat is not None:  # over what stands on the table
                    o.location.z += .16
                if m["act"] == "sip":
                    base = o.location.copy()
                    for f in range(n):
                        k = people.ease(f / fps, .55, .85)
                        o.location = base + Vector((.045 * k, -.04 * k, -.015 * k))
                        o.keyframe_insert("location", frame=f)
            else:  # in the left hand, whatever the arms do
                o.parent, o.location, o.scale = p.hand[1], (0, -.06, -.13), (.85, .85, .85)
                o.rotation_euler.x = math.pi if one else 0
            if m["prop"] == "phone":
                o.rotation_euler.z = math.pi if m.get("show") else 0
                if m.get("img"):  # what is on it
                    places.screen(m["img"], .15, .29, o, .0175, back=True)
    if game and game.ball:
        o = places.prop("basketball")
        for f in range(n):
            o.location, o.rotation_euler = game.ball(f / fps), (f * .22, 0, .4)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    if spec.get("item") and info.get("top"):  # something on the counter
        places.prop(spec["item"]).location = Vector(info["top"]) + Vector((0, 0, .14))
    st.grade(bloom=.22, threshold=1.6, exposure=-.22)
    scn.view_settings.look = "None"
    scn.view_settings.view_transform = "Khronos PBR Neutral"  # keeps the toy colours full
    scn.view_settings.exposure = -.15 if night else -.02  # deep colours, and whites that keep their shape
    if spec.get("hearts") and spec.get("out"):  # where everybody's head is on the screen, for what is drawn over the film
        import json
        from pathlib import Path
        from bpy_extras.object_utils import world_to_camera_view
        at = {w: [] for w in spec["hearts"] if w in crew and w != "biscuit"}
        for f in range(n):
            scn.frame_set(f)
            for w, v in at.items():
                p = world_to_camera_view(scn, cam, crew[w].head.matrix_world @ Vector((0, 0, .62)))
                v.append([round(p.x, 4), round(1 - p.y, 4)])
        Path(spec["out"]).mkdir(parents=True, exist_ok=True)
        (Path(spec["out"]) / "heads.json").write_text(json.dumps(at))
    if spec.get("out") and (spec.get("only") or spec.get("look_only")):  # a test picture
        witness(spec, scn, cam, crew, kind, hidden)
    scn.frame_set(0)
    return cam


def witness(spec, scn, cam, crew, kind, hidden):
    """What the lens really sees of everybody, for the picture check (eyes.py): where each head is, how big, and how much of the face something else covers."""
    import json
    from pathlib import Path
    from bpy_extras.object_utils import world_to_camera_view
    n, out = spec["frames"], {"kind": kind, "hidden": sorted(hidden), "at": []}
    for f in sorted({0, n // 4, int(n * .62), n - 1}):
        scn.frame_set(f)
        dg, eye, people_ = bpy.context.evaluated_depsgraph_get(), cam.matrix_world.translation, {}
        for who, p in crew.items():
            if who == "biscuit":
                continue
            M, big = p.head.matrix_world, p.big
            mid = world_to_camera_view(scn, cam, M.translation)
            top, side = (world_to_camera_view(scn, cam, M @ Vector(v)) for v in ((0, 0, big), (big, 0, 0)))
            cover = 0
            for a, b in ((-.18, .09), (.18, .09), (0, 0), (0, -.22), (-.18, -.12), (.18, -.12)):  # eyes, nose, mouth, cheeks
                P = M @ Vector((a, p.fy(a, b) - .02, b))
                ray = P - eye
                hit, _, _, _, o, _ = scn.ray_cast(dg, eye, ray.normalized(), distance=ray.length - .01)
                while hit and o and o.parent:
                    o = o.parent
                cover += bool(hit and o is not p.root)
            r = max(abs(top.y - mid.y) * 16 / 9, abs(side.x - mid.x), 1e-3)
            eyes = [world_to_camera_view(scn, cam, M @ Vector((a, p.fy(.26, .09), .09))).x for a in (-.30, .30)]
            people_[who] = {"eyes": [round(min(eyes), 3), round(max(eyes), 3)], "x": round(mid.x, 3), "y": round(1 - mid.y, 3), "r": round(r, 3), "far": round(mid.z, 2), "covered": round(cover / 6, 2)}
        out["at"].append({"frame": f, "who": people_})
    Path(spec["out"]).mkdir(parents=True, exist_ok=True)
    (Path(spec["out"]) / "seen.json").write_text(json.dumps(out))
