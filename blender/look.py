"""The house look: one world, one light. Applied after the set and Milo are in place, so every scene gets it the same way.

"storybook" calms the set down to soft, hand-made shapes that match him; "cinema" keeps the detail and lets the lens do it.
"""

import math

import bpy
from mathutils import Vector

import studio as st


def _family(o):
    yield o
    for c in o.children:
        yield from _family(c)


def _mats(objs):
    return {m for o in objs if getattr(o, "data", None) and hasattr(o.data, "materials") for m in o.data.materials if m and m.use_nodes}


def velvet():
    """Milo as a soft black toy: still black, but the light of the set now runs along his edges and fills his shape."""
    for m in bpy.data.materials:
        if not m.name.startswith("fur") or not m.use_nodes:
            continue
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (.0026, .0026, .0034, 1)
        b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .50, .34
        b.inputs["Sheen Weight"].default_value, b.inputs["Sheen Roughness"].default_value = .045, .35
        e = b.inputs["Emission Color"]
        if e.is_linked:  # the drawn face: mostly lit by the set, with just enough glow of its own to read in the dark
            m.node_tree.links.new(e.links[0].from_socket, b.inputs["Base Color"])
            b.inputs["Emission Strength"].default_value = .60


def fuzz(mine, ctx):
    """Short plush fur (still pictures only for now: the bending arms and legs are frozen into meshes)."""
    bpy.context.scene.frame_set(ctx.only)
    hm = bpy.data.materials.new("plush")
    hm.use_nodes = True
    t = hm.node_tree
    h = t.nodes.new("ShaderNodeBsdfHairPrincipled")
    h.parametrization = "COLOR"
    h.inputs["Color"].default_value = (.012, .012, .016, 1)
    h.inputs["Roughness"].default_value, h.inputs["Radial Roughness"].default_value = .38, .5
    t.links.new(h.outputs[0], next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
    dg = bpy.context.evaluated_depsgraph_get()
    for o in list(mine):
        if o.type not in ("MESH", "CURVE") or not o.data.materials or not o.data.materials[0] or not o.data.materials[0].name.startswith("fur"):
            continue
        if o.type == "CURVE":
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            q = st.link(bpy.data.objects.new("limbfur", me), o.parent)
            q.matrix_world = o.matrix_world.copy()
            o.hide_render, o = True, q
        for pp in o.data.polygons:
            pp.use_smooth = True
        for m in o.data.materials:  # skin under the fur: as dark as the fur, so the face melts into it
            b = m.node_tree.nodes.get("Principled BSDF")
            if b:
                for ln in list(b.inputs["Base Color"].links):
                    m.node_tree.links.remove(ln)
                b.inputs["Base Color"].default_value = (.0035, .0035, .0045, 1)
                b.inputs["Specular IOR Level"].default_value = .12
                b.inputs["Emission Strength"].default_value = .5 if b.inputs["Emission Color"].is_linked else 0
        g = o.vertex_groups.new(name="len")
        for v in o.data.vertices:
            w = 1.0
            if o.name.startswith("skull") and v.co.y < -.1:  # shorter on the painted face, none over the eyes
                e = math.hypot(v.co.x / .40, (v.co.z + .20) / .235)  # the drawn face stays clear; fur thickens around it
                w = max(0, min(1, (e - .74) / .62))
            g.add([v.index], w, "REPLACE")
        area = sum(p.area for p in o.data.polygons)
        o.modifiers.new("fur", "PARTICLE_SYSTEM")
        ps = o.particle_systems[0]
        ps.vertex_group_length = ps.vertex_group_density = "len"
        s = ps.settings
        o.data.materials.append(hm)
        s.material = len(o.data.materials)
        s.type, s.count, s.hair_length, s.hair_step = "HAIR", int(9000 * area), .040, 3
        s.child_type, s.child_percent, s.rendered_child_count = "INTERPOLATED", 1, 14
        s.roughness_1, s.roughness_endpoint = .012, .02
        s.root_radius, s.tip_radius, s.radius_scale = .9, .15, .0032
        s.brownian_factor, s.tangent_factor = .006, .004
    bpy.context.view_layer.update()


def calm(mats, k):
    """Pull painted-on noise towards each material's own average colour and soften bumps."""
    for m in mats:
        for n in m.node_tree.nodes:
            if n.type == "VALTORGB":
                els = n.color_ramp.elements
                mean = [sum(e.color[i] for e in els) / len(els) for i in range(3)]
                for e in els:
                    e.color = [e.color[i] + (mean[i] - e.color[i]) * k for i in range(3)] + [e.color[3]]
            elif n.type == "BUMP":
                n.inputs["Strength"].default_value *= 1 - k


# extra exposure, strength of the light on the scenery, lens (bigger = more in focus)
NEW = {"mike_yard": (.05, .10, 7.0), "mike_table": (.05, .10, 6.0), "mike_barn": (.10, .10, 5.0), "mike_scale": (.05, .10, 6.0), "mike_stage": (.05, .10, 6.0), "mike_motel": (.05, .10, 8.0),
       "nz_hill": (.05, .10, 8.0), "nz_plain": (.05, .10, 14.0), "nz_make": (.05, .10, 8.0), "nz_weave": (.10, .10, 6.4), "nz_drone": (.10, .10, 8.0),
       "ly_pond": (.05, .10, 8.0), "ly_door": (.05, .10, 8.0), "ly_cave": (.10, .10, 9.0), "ly_carve": (.10, .10, 7.0), "ly_hill": (.05, .10, 8.0), "ly_pots": (.10, .10, 6.0),
       "decoy_lift": (.05, .10, 7.0), "decoy_field": (.05, .10, 7.0), "decoy_studio": (.10, .10, 6.0), "decoy_sound": (.12, .10, 6.0), "decoy_rhine": (.05, .10, 8.0), "decoy_medal": (.10, .10, 5.6),
       "eel_river": (.10, .10, 5.0), "eel_greek": (.05, .10, 6.0), "eel_lab": (.10, .10, 5.6), "eel_sargasso": (.10, .10, 5.0), "eel_map": (.10, .10, 7.0), "eel_deep": (.10, .10, 5.0),
       "hachi_station": (.10, .10, 6.0), "hachi_train": (.10, .10, 6.0), "hachi_news": (.10, .10, 6.0), "hachi_statue": (.05, .10, 6.0), "hachi_reunion": (.05, .10, 6.0),
       "hess_valley": (.10, .10, 7.0), "hess_farm": (.10, .10, 6.0), "hess_station": (.10, .10, 6.0), "hess_radar": (.05, .10, 5.0), "hess_battery": (.10, .10, 7.0), "hess_dust": (.05, .10, 4.5),
       "sam_plank": (.05, .10, 5.0), "sam_deck": (0, .10, 5.6), "sam_carrier": (.05, .10, 6.0), "sam_radio": (.05, .10, 5.0), "sam_files": (.05, .10, 5.0),
       "der_house": (.05, .10, 5.0), "der_city": (.05, .10, 8.0), "der_life": (.10, .10, 5.0), "der_door": (.10, .10, 5.0), "der_valley": (0, .10, 6.0),
       "frog_autumn": (0, .10, 4.0), "frog_frozen": (.05, .10, 4.5), "frog_cells": (.05, .10, 3.6), "frog_flatline": (.05, .10, 4.5), "frog_pond": (0, .10, 5.0),
       "goat_square": (.05, .10, 6.0), "goat_build": (0, .10, 6.0), "goat_cafe": (.05, .10, 5.0), "goat_arrow": (.05, .10, 5.0), "goat_birds": (0, .10, 5.6), "goat_court": (.05, .10, 5.0),
       "cen_street": (0, .10, 6.0), "cen_dump": (.05, .10, 5.0), "cen_seam": (.05, .10, 5.0), "cen_garden": (.05, .10, 4.5), "cen_road": (0, .10, 5.0), "cen_hole": (0, .10, 5.0),
       "mov_field": (0, .10, 5.0), "mov_shaft": (.05, .10, 5.0), "mov_lake": (.10, .10, 5.0), "mov_life": (.05, .10, 4.0), "mov_king": (.05, .10, 4.0), "mov_germs": (.05, .10, 3.6), "mov_lock": (.10, .10, 4.5),
       "voy_book": (.05, .10, 4.0), "voy_garden": (0, .10, 4.5), "voy_stars": (.05, .10, 5.0), "voy_gold": (.05, .10, 4.0), "voy_code": (.05, .10, 5.0), "voy_lab": (0, .10, 5.0),
       "flame_falls": (.05, .10, 5.0), "flame_inside": (.05, .10, 4.5), "flame_deep": (.10, .10, 5.0), "flame_tea": (.05, .10, 3.6), "flame_hill": (.10, .10, 5.0),
       "kettle_split": (0, .10, 5.6), "kettle_hole": (0, .10, 5.0), "kettle_under": (.10, .10, 4.5), "kettle_lake": (.05, .10, 5.6), "kettle_meter": (0, .10, 5.0),
       "bay_trapped": (0, .10, 6.3), "bay_hut": (.05, .10, 5.0), "bay_ghost": (.10, .10, 5.6), "bay_floe": (0, .10, 6.3), "bay_deck": (.05, .10, 5.0), "bay_mirage": (0, .10, 8.0),
       "fly_geyser": (0, .10, 5.6), "drill_1916": (0, .10, 5.6), "cap_1964": (0, .10, 5.0), "dead_cone": (0, .10, 5.0), "quartz_heart": (.05, .10, 4.0),
       "cicada_screen": (.10, .10, 3.2), "cicada_dark": (.05, .10, 4.0), "cicada_lamp": (.10, .10, 3.6), "cicada_world": (.05, .10, 4.0), "cicada_door": (.05, .10, 4.0),
       "argonne": (.0, .10, 4.0), "last_pigeon": (.10, .10, 3.2), "pigeon_flight": (.0, .10, 4.0), "pigeon_loft": (-.05, .10, 4.0), "pigeon_case": (.10, .10, 3.2),
       "oak_dig": (-.05, .10, 4.0), "pit_shaft": (.05, .10, 4.5), "stone_signs": (.10, .10, 3.2), "treasure_vault": (.10, .10, 3.2), "oak_today": (.05, .10, 5.0),
       "green_pit": (-.05, .10, 4.0), "green_hall": (.10, .10, 3.2), "green_land": (.05, .10, 4.0), "green_cave": (.10, .10, 3.6), "green_village": (.05, .10, 4.0),
       "fire_pit": (.10, .10, 5.0), "fire_fading": (.0, .10, 5.0), "rig_collapse": (-.05, .10, 4.0), "crater_floor": (.10, .10, 3.6), "photo_clue": (.10, .10, 3.6),
       "blue_world": (.05, .10, 5.0), "twin_globes": (.10, .10, 4.0), "glass_storm": (.0, .10, 4.0), "hubble_orbit": (.05, .10, 5.0), "rotten_egg": (.10, .10, 3.2),
       "fjord_boats": (.0, .10, 4.0), "rock_fall": (.05, .10, 5.0), "wave_climb": (.0, .10, 5.0), "wave_ride": (.08, .10, 4.0), "wave_surf": (.08, .10, 4.0),
       "nome_street": (.10, .10, 3.0), "pup_window": (-.10, .10, 3.2), "serum_map": (.10, .10, 3.2), "ice_crossing": (.05, .10, 3.0), "balto_statue": (-.05, .10, 3.2),
       "iran_road": (-.05, .10, 3.0), "bear_camp": (.0, .10, 3.0), "harbour_desk": (-.05, .10, 3.2), "mountain_guns": (.05, .10, 3.0), "bear_zoo": (-.05, .10, 3.2),
       "farm_shower": (-.05, .10, 3.2), "jelly_meadow": (.05, .10, 2.8), "meat_lab": (.05, .10, 2.4), "vulture_sky": (.0, .10, 3.5), "meat_jar": (.05, .10, 2.4),
       "race_start": (.0, .10, 3.2), "stuck_car": (-.05, .10, 3.2), "alaska_dogs": (-.05, .10, 3.2), "train_ride": (.0, .10, 3.2), "paris_night": (.0, .10, 2.4),
       "stilt_village": (.0, .10, 2.2), "river_storm": (.0, .10, 2.2), "storm_orbit": (.0, .08, 2.8), "night_winds": (.0, .10, 2.4), "lightning_boat": (.0, .10, 2.2),
       "spy_office": (.0, .10, 2.2), "cat_gadget": (.0, .10, 2.4), "park_bench": (.0, .08, 2.4), "spy_van": (.0, .12, 2.4), "cat_street": (.0, .08, 2.6), "cat_nap": (.0, .12, 2.2),
       "mine_break": (.0, .06, 2.2), "crystal_cave": (.0, .12, 2.4), "under_mountain": (.0, .10, 2.8), "ice_age": (.0, .08, 2.6), "crystal_sleepers": (.0, .12, 2.4),
       "news_street": (.0, .08, 2.4), "moon_valley": (.0, .12, 2.6), "giant_telescope": (.0, .10, 2.6), "news_office": (.0, .12, 2.2), "joke_desk": (.0, .12, 2.0), "real_moon": (.0, .06, 2.8),
       "ghost_ship": (.0, .08, 2.6), "harbor": (.0, .08, 2.4), "ship_cabin": (.0, .12, 2.0), "ship_hold": (.0, .12, 2.0), "ship_deck": (.0, .08, 2.4), "sea_monster": (.0, .08, 2.6), "lifeboat": (.0, .08, 2.4),
       "racetrack": (.0, .08, 2.6), "dust_devil": (.0, .08, 2.6), "gps_rocks": (.0, .08, 2.6), "frozen_playa": (.0, .08, 2.4), "rock_push": (.0, .08, 3.0),
       "cat_training": (.0, .12, 2.2), "rocket_launch": (.0, .08, 2.6), "space_capsule": (.0, .12, 2.0), "desert_landing": (.0, .08, 2.4), "quiet_room": (.0, .12, 1.8), "cat_stamps": (.0, .12, 2.6), "cat_statue": (.0, .12, 2.0),
       "hydrophone": (.1, .10, 2.4), "listening_room": (.0, .12, 1.9), "deep_monster": (.15, .10, 2.6), "blue_whale": (.1, .10, 3.2), "ice_ship": (.0, .08, 2.8), "iceberg": (.0, .08, 3.0),
       "molasses_tank": (.0, .08, 2.6), "molasses_wave": (.0, .08, 2.4), "warning_office": (.0, .12, 1.8), "molasses_after": (.0, .08, 2.2), "summer_street": (.0, .08, 2.0),
       "emu_field": (.0, .08, 2.4), "emu_ambush": (.0, .08, 2.2), "gun_truck": (.0, .08, 2.6), "war_map": (.0, .12, 1.8), "parliament": (.0, .12, 2.0), "emu_victory": (.0, .08, 2.4),
       "blood_falls": (.0, .08, 2.6), "ice_vein": (.0, .08, 2.6), "buried_lake": (.0, .06, 1.8), "microbes": (.0, .06, 1.6), "ice_probe": (.0, .08, 2.2), "europa": (.0, .05, 3),
       "taiga_sky": (.0, .08, 2.4), "trading_post": (.0, .08, 2.0), "fallen_forest": (.0, .08, 2.4), "bright_midnight": (.0, .10, 2.0), "air_burst": (.0, .03, 3), "asteroid_strike": (.0, .03, 3),
       "aurora_camp": (.0, .06, 2.2), "observatory": (.0, .12, 1.6), "sun_storm": (.0, .02, 3), "telegraph_office": (.0, .12, 1.6), "aurora_town": (.0, .06, 2.0), "city_blackout": (.0, .05, 3),
       "star_watch": (.1, .3, 2.0), "dance_canal": (.0, .08, 1.8), "dance_street": (.0, .08, 1.6), "dance_stage": (.0, .08, 1.8), "physicians": (.0, .15, 1.6), "mountain_shrine": (.0, .05, 1.8), "rye_bread": (.0, .1, 1.6),
       "big_ear": (.0, .05, 3), "radio_room": (.0, .2, 1.6), "printout": (.0, .15, 1.6), "hydrogen": (.0, .02, 3),
       "jelly_ocean": (.05, .12, 1.6), "jelly_size": (.0, .1, 1.6), "jelly_change": (.0, .1, 1.6), "jelly_cells": (.1, .1, 1.6), "sea_lab": (.1, .3, 1.6)}
REALSETS = {**NEW, "ancient_ship": (-.30, .10, 1.3), "desert_dig": (-.42, .10, 1.4), "giant_river": (.05, .25, 1.4), "dinosaur_valley": (.05, .25, 1.4), "temple": (.15, .6, 1.2),
            "gears_macro": (-.25, .15, 1.2), "eclipse": (.10, .3, 40), "orrery": (.25, .4, 40), "shipwreck": (-.12, .35, 1.6), "mechanism_assembly": (.02, .22, 1.0)}


DARK = ("eclipse", "orrery", "arms_hall", "skeleton_assembly", "fossil_shop", "big_ear", "hydrogen")  # black on black: a thin edge of light finds him


def sunny_sea():
    """Clear, sunlit water over warm rippled sand."""
    scn = bpy.context.scene
    m = bpy.data.materials.get("sand")
    if m:
        t = m.node_tree
        ramps = [n for n in t.nodes if n.type == "VALTORGB"]
        for n in ramps:
            e = n.color_ramp.elements
            e[0].color, e[-1].color = (.27, .165, .07, 1), (.56, .37, .17, 1)
        b = t.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value = (1, .88, .58, 1)
        n = st.Nodes(t)
        co = n.add("ShaderNodeTexCoord").outputs["Object"]
        wave = n.add("ShaderNodeTexWave", {"Vector": co, "Scale": 1.5, "Distortion": 5, "Detail": 3, "Detail Scale": 1.2}, bands_direction="Y").outputs[1]
        old = b.inputs["Normal"].links[0].from_socket if b.inputs["Normal"].links else None
        n.link(n.add("ShaderNodeBump", {"Height": wave, "Strength": .5, "Distance": .06, **({"Normal": old} if old else {})}).outputs[0], b.inputs["Normal"])
    for o in scn.objects:
        if o.type == "LIGHT":
            c = o.data.color
            o.data.color = (1, .93, .78) if o.data.type == "SUN" else tuple(v + (w - v) * .55 for v, w in zip(c, (1, .95, .86)))
    if scn.use_nodes:
        for n in scn.node_tree.nodes:
            if n.type == "MIX_RGB":
                n.inputs[2].default_value = (.012, .16, .27, 1)
            if n.type == "MATH" and n.operation == "MULTIPLY":
                n.inputs[1].default_value = .80
        ms = scn.world.mist_settings
        ms.start, ms.depth = ms.start + 1.5, ms.depth * 1.5


def outline(light, k):
    """A thin line of the set's own light along Milo's outline. It glows by itself, so it adds no lamp, no noise and no render time; his body stays flat black."""
    for m in bpy.data.materials:
        if not m.name.startswith("fur") or not m.use_nodes:
            continue
        t = m.node_tree
        out = next((n for n in t.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if not out or not out.inputs["Surface"].links:
            continue
        n, body = st.Nodes(t), out.inputs["Surface"].links[0].from_socket
        facing = n.add("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
        thin = n.add("ShaderNodeMath", {0: facing, 1: 5.0}, operation="POWER").outputs[0]
        thin = n.add("ShaderNodeMath", {0: thin, 1: .4}, operation="MINIMUM").outputs[0]  # a flat top seen from the side must not light up whole
        up = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]
        top = n.add("ShaderNodeMapRange", {0: up, 1: -.5, 2: .8, 3: .15, 4: 1.0}).outputs[0]  # from above, like real light
        glow = n.add("ShaderNodeMath", {0: thin, 1: top}, operation="MULTIPLY").outputs[0]
        power = n.add("ShaderNodeMath", {0: glow, 1: k}, operation="MULTIPLY").outputs[0]
        c = tuple(.3 + .7 * v for v in light[1])
        n.link(n.add("ShaderNodeAddShader", {0: body, 1: n.add("ShaderNodeEmission", {"Color": (*c, 1), "Strength": power}).outputs[0]}).outputs[0], out.inputs["Surface"])


def real(name, ctx, light, mine, root, cam, edge=0):
    """The detailed sets as they are, brighter and lit like a film, with the owner's flat black cat untouched."""
    scn = bpy.context.scene
    for m in bpy.data.materials:
        if m.name.startswith("fur") and m.use_nodes:
            b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (.0004, .0004, .0005, 1)
            b.inputs["Specular IOR Level"].default_value, b.inputs["Sheen Weight"].default_value = 0, .10 if name in DARK else 0
            b.inputs["Sheen Roughness"].default_value = .18
    if edge:
        outline(light, edge)
    g = bpy.data.materials.get("glass")
    if g:
        for n in g.node_tree.nodes:
            if n.type == "MATH" and n.operation == "MULTIPLY":
                n.inputs[1].default_value = .16
    ev, power, lens = REALSETS.get(name, (.30, 1, .9))
    if name == "shipwreck":
        sunny_sea()
    k = root.scale.x
    bpy.context.view_layer.update()
    c = root.matrix_world @ Vector((0, 0, 1.15))
    to = cam.matrix_world.translation - c
    dist = to.length
    to.normalize()
    side = Vector((-to.y, to.x, 0)).normalized()
    if name in DARK:
        for q, e in ((1, 260), (-1, 200)):
            a = st.light("AREA", c + (-to * 1.7 + side * q * 1.4 + Vector((0, 0, .8))) * k, c, e * k * k, tuple(.35 + .65 * v for v in light[1]), 1.1 * k)
            a.visible_glossy = False
    # a big soft window of light on the scene behind him, so the black shape always reads
    a = st.light("AREA", c + (side * 3.2 + to * 1.5 + Vector((0, 0, 3.6))) * k, c - to * 3.2 * k, 520 * power * max(.7, light[2]) * k * k, light[0], 1.6 * k)
    a.visible_glossy = False
    scn.view_settings.exposure += ev
    d = cam.data.dof
    d.use_dof = True
    if not cam.data.animation_data:
        d.focus_distance = dist
    d.aperture_fstop = lens * max(.4, dist / 5)


def apply(style, name, ctx, light, edge=0):
    scn, cam = bpy.context.scene, bpy.context.scene.camera
    root = bpy.data.objects.get("host")
    mine = set(_family(root)) if root else set()
    for o in list(scn.objects):
        if o.name.startswith("mote"):
            o.hide_render = True
    if not root:
        return
    if style.startswith("real"):
        return real(name, ctx, light, mine, root, cam, edge)
    velvet()
    g = bpy.data.materials.get("glass")  # clearer diving bubble: only its rim should show
    if g:
        for n in g.node_tree.nodes:
            if n.type == "MATH" and n.operation == "MULTIPLY":
                n.inputs[1].default_value = .16
    k = root.scale.x
    bpy.context.view_layer.update()
    c = root.matrix_world @ Vector((0, 0, 1.15))
    to = (cam.matrix_world.translation - c)
    dist = to.length
    to.normalize()
    side = Vector((-to.y, to.x, 0)).normalized()
    key, rim, power = light
    for sgn, col, e in ((1, rim, 210), (-1, key, 190)):  # both edges, from behind, in the colours of the set
        a = st.light("AREA", c + (-to * 1.7 + side * sgn * 1.35 + Vector((0, 0, .75))) * k, c, e * max(.7, power) * k * k, tuple(x ** 2.2 for x in col), 1.1 * k)
        a.visible_glossy = False
    f = st.light("AREA", c + (to * 1.6 + Vector((0, 0, -.95))) * k, c, 9 * max(.7, power) * k * k, key, 1.6 * k)  # bounce off the floor
    f.visible_glossy = False
    d = cam.data.dof
    d.use_dof = True
    if not cam.data.animation_data:
        d.focus_distance = dist
    calm(_mats(set(scn.objects) - mine), .55 if "story" in style else .30)
    d.aperture_fstop = (.75 if "story" in style else .55) * max(.4, dist / 5)
    if "fur" in style:
        fuzz(mine, ctx)


