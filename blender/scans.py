"""Real scanned nature: photographed rocks, trees, ground and skies from Poly Haven (public domain, CC0).

The files live in data/scans (fetched once by scripts/scans.py, checked against their published checksums) and are never part of the repository.
A set asks for a mood (mist, gold, night, dusk), a ground, then scatters scans over it. sway() gives everything that grows a light wind.
"""
import glob
import math
import os
import random
from pathlib import Path

import bpy

import studio as st

LIB = Path(os.environ.get("UFILES_SCANS") or Path(__file__).resolve().parents[1] / "data" / "scans")
BIG = [f"rock_moss_set_01_rock0{i}" for i in range(1, 7)]
SMALL = [f"rock_moss_set_02_rock{i:02d}" for i in range(7, 14)]
FERNS = ["fern_02_" + q for q in "abcd"]
GRASS = [f"grass_medium_01_{q}_LOD0" for q in ("tall_a", "tall_b", "tall_c", "mid_a", "mid_b", "mid_c", "large_a", "large_b")]
WIND = {"fir_tree": .006, "sapling": .018, "fern": .050, "grass": .075}
MOODS = {
    "mist": dict(sky="misty_pines", power=.75, turn=40, sun=((-3, 14, 9), 1.6, (1, .93, .80), .06), fog=((.55, .62, .62), 10, 46, .66), ev=.35, warm=.2, light=((1, .93, .84), (.75, .90, 1), .45)),
    "gold": dict(sky="belfast_sunset_puresky", power=.80, turn=0, sun=((-9, -3.5, 5.5), 6.5, (1, .64, .34), .015), fog=((.95, .72, .50), 12, 60, .42), ev=.30, warm=1.3, light=((1, .78, .52), (1, .70, .40), .6)),
    "dusk": dict(sky="qwantani_sunset_puresky", power=.60, turn=0, sun=((-9, 3, 2.6), 3.2, (1, .50, .30), .03), fog=((.60, .40, .38), 16, 90, .42), ev=.30, warm=.8, light=((1, .76, .58), (.60, .66, 1), .6)),
    "night": dict(sky="qwantani_dusk_2_puresky", power=.20, turn=90, sun=((-6, -1, 9), 1.5, (.50, .68, 1), .02), fog=((.06, .11, .16), 9, 42, .62), ev=.95, warm=-1.6, light=((.62, .78, 1), (.55, .75, 1), .35)),
}


# ---------------------------------------------------------------- pieces
def load(asset, names):
    """Only the named pieces are read: a whole tree file holds gigabytes of parts we never use. Hidden originals; put() places copies that share their mesh."""
    have = {n: bpy.data.objects.get("src_" + n) for n in names}
    want = [n for n in names if not have[n]]
    if want:
        f = LIB / asset / f"{asset}.blend"
        if not f.exists():
            raise FileNotFoundError(f"The scan “{asset}” is missing. Run scripts/scans.py once to fetch it.")
        with bpy.data.libraries.load(str(f)) as (a, b):
            b.objects = [n for n in a.objects if n in want]
        for o in b.objects:
            q = st.link(bpy.data.objects.new("src_" + o.name, o.data))
            q.hide_render = q.hide_viewport = True
            have[o.name] = q
    return [have[n] for n in names]


def put(src, at, rot=(0, 0, 0), k=1.0):
    o = st.link(bpy.data.objects.new("scan", src.data))
    o["scan"] = src.name
    o.location, o.rotation_euler, o.scale = at, rot, (k,) * 3 if not isinstance(k, tuple) else k
    return o


def tint(src, mul=(1, 1, 1), sat=1.0, val=1.0, wet=None):
    """Grade a scan's photographed colour so pieces from different places belong together. wet: dark and shiny up to this height."""
    for m in src.data.materials:
        if m.get("graded"):
            continue
        m["graded"] = 1
        b = next((q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"), None)
        if not b or not b.inputs["Base Color"].links:
            continue
        n = st.Nodes(m.node_tree)
        s = n.add("ShaderNodeHueSaturation", {"Saturation": sat, "Value": val, "Color": b.inputs["Base Color"].links[0].from_socket}).outputs[0]
        s = _mul(n, s, mul)
        if wet is not None:
            z = n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Position"]}).outputs[2]
            w = _ramp(n, z, wet, wet + .35, 1, 0)
            s = _mix(n, n.math("MULTIPLY", w, .62), s, (.012, .012, .010, 1))
            r = b.inputs["Roughness"]
            n.link(n.add("ShaderNodeMix", {0: w, 2: r.links[0].from_socket if r.links else r.default_value, 3: .16}).outputs[0], r)
        n.link(s, b.inputs["Base Color"])


def _ramp(n, v, a, b, c=0.0, d=1.0):
    return n.add("ShaderNodeMapRange", {0: v, 1: a, 2: b, 3: c, 4: d}).outputs[0]


def _mix(n, f, p, q):
    return n.add("ShaderNodeMix", {0: f, 6: p, 7: q}, data_type="RGBA").outputs[2]


def _mul(n, s, c):
    return n.add("ShaderNodeMix", {0: 1.0, 6: s, 7: (*c, 1)}, data_type="RGBA", blend_type="MULTIPLY").outputs[2]


def photo(n, tex, scale, turn=0.0, at=None):
    """Colour, roughness and height of a photographed surface, laid on from three sides so walls never smear."""
    v = n.add("ShaderNodeMapping", {"Vector": at or n.add("ShaderNodeNewGeometry").outputs["Position"], "Scale": (scale,) * 3, "Rotation": (0, 0, turn)}).outputs[0]
    out = []
    for kind in ("Diffuse", "Rough", "Displacement"):
        f = glob.glob(str(LIB / tex / kind) + ".*")
        if not f:
            raise FileNotFoundError(f"The photographed surface “{tex}” is missing. Run scripts/scans.py once to fetch it.")
        im = bpy.data.images.load(f[0], check_existing=True)
        if kind != "Diffuse":
            im.colorspace_settings.name = "Non-Color"
        out.append(n.add("ShaderNodeTexImage", {"Vector": v}, image=im, projection="BOX", projection_blend=.3).outputs[0])
    return out


# ---------------------------------------------------------------- ground, rock, water
def ground(name="ground", water=-.12, rocky=0.0, stone="mossy_rock", dark=.6, moss=.75, cool=(1, 1, 1)):
    """Forest floor with leaves and moss that turns to wet pebbles at the water's edge and to bare rock where it is steep. rocky: share of open ground that is bare rock."""
    m, n, b = st.material(name)
    p = n.add("ShaderNodeNewGeometry")
    pos, z = p.outputs["Position"], None
    z = n.add("ShaderNodeSeparateXYZ", {0: pos}).outputs[2]
    big = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": .8, "Detail": 5}).outputs[0]
    c1, r1, d1 = photo(n, "forest_leaves_03", .42)
    c2, r2, d2 = photo(n, "river_small_rocks", .55, .5)
    c3, r3, d3 = photo(n, "forest_ground_04", .36, 1.1)
    c4, r4, d4 = photo(n, stone, .30)
    g = _ramp(n, big, .44, .56)
    bank = _ramp(n, n.math("ADD", z, n.math("MULTIPLY", big, .22)), water + .15, water + .28)
    wet = _ramp(n, z, water - .06, water + .18, 1, 0)
    fine = n.add("ShaderNodeTexNoise", {"Vector": pos, "Scale": 1.7, "Detail": 8, "Roughness": .7}).outputs[0]
    steep = _ramp(n, n.add("ShaderNodeSeparateXYZ", {0: p.outputs["True Normal"]}).outputs[2], .55, .80, 1, 0)
    if rocky:
        steep = n.math("MAXIMUM", steep, _ramp(n, fine, .62 - .32 * rocky, .68 - .32 * rocky))
    col = _mix(n, bank, _mul(n, c2, (.42, .40, .36)), _mix(n, g, c1, c3))
    col = _mix(n, n.math("MULTIPLY", n.math("MULTIPLY", _ramp(n, fine, .47, .56), bank), moss), col, _mul(n, c3, (.42, .62, .20)))
    c4 = _mul(n, n.add("ShaderNodeHueSaturation", {"Value": dark, "Color": c4}).outputs[0], cool)
    col = _mix(n, n.math("MULTIPLY", wet, .55), _mix(n, steep, col, c4), (.012, .011, .008, 1))
    n.link(col, b.inputs["Base Color"])
    n.link(_mix(n, wet, _mix(n, steep, _mix(n, bank, r2, _mix(n, g, r1, r3)), r4), (.14, .14, .14, 1)), b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": _mix(n, steep, _mix(n, bank, d2, _mix(n, g, d1, d3)), d4), "Strength": .9, "Distance": .10}).outputs[0], b.inputs["Normal"])
    return m


def rockskin(name, tex="mossy_rock", scale=.30, dark=.6, cool=(1, 1, 1), wet=None, rough=None):
    """Bare photographed rock for made shapes. wet: shiny and dark up to this height."""
    m, n, b = st.material(name)
    c, r, d = photo(n, tex, scale)
    c = _mul(n, n.add("ShaderNodeHueSaturation", {"Value": dark, "Color": c}).outputs[0], cool)
    if wet is not None:
        w = _ramp(n, n.add("ShaderNodeSeparateXYZ", {0: n.add("ShaderNodeNewGeometry").outputs["Position"]}).outputs[2], wet, wet + .5, 1, 0)
        c, r = _mix(n, n.math("MULTIPLY", w, .6), c, (.010, .010, .009, 1)), _mix(n, w, r, (.15, .15, .15, 1))
    n.link(c, b.inputs["Base Color"])
    n.link(r, b.inputs["Roughness"])
    n.link(n.add("ShaderNodeBump", {"Height": d, "Strength": 1.0, "Distance": .12}).outputs[0], b.inputs["Normal"])
    return m


def _run(ctx, m, node, speed, at=(0, 0, 0)):
    """Slide a pattern steadily for the whole shot."""
    s = node.inputs["Location"]
    for f in (0, ctx.frames):
        s.default_value = tuple(a + q * f / ctx.fps for a, q in zip(at, speed))
        s.keyframe_insert("default_value", frame=f)
    for c in m.node_tree.animation_data.action.fcurves:
        for q in c.keyframe_points:
            q.interpolation = "LINEAR"


def water(ctx, z, h, size=34, center=(0, 7), flow=(0, 1.0), foam=(), deep=(.014, .019, .014), rough=.42, res=200):
    """A running stream: two sizes of ripple, clear to the pebbles along the edge, foam only round the given (x, y, reach) points."""
    m, n, b = st.material("stream")
    p = n.add("ShaderNodeNewGeometry").outputs["Position"]
    m1 = n.add("ShaderNodeMapping", {"Vector": p, "Scale": (1.5, .75, 1)})
    m2 = n.add("ShaderNodeMapping", {"Vector": p, "Scale": (5.5, 3.2, 1)})
    _run(ctx, m, m1, (flow[0] * .9, flow[1] * .62, .18))
    _run(ctx, m, m2, (flow[0] * 3.4 + .15, flow[1] * 2.1, .5))
    a = n.add("ShaderNodeTexNoise", {"Vector": m1.outputs[0], "Scale": 1.0, "Detail": 4, "Roughness": .55, "Distortion": .7}).outputs[0]
    c = n.add("ShaderNodeTexNoise", {"Vector": m2.outputs[0], "Scale": 1.0, "Detail": 5, "Roughness": .6, "Distortion": .5}).outputs[0]
    near = None
    for x, y, reach in foam:
        q = _ramp(n, n.add("ShaderNodeVectorMath", {0: p, 1: (x, y, z)}, operation="DISTANCE").outputs["Value"], reach * .12, reach, 1, 0)
        near = q if near is None else n.math("MAXIMUM", near, q)
    f = 0.0
    if near is not None:
        f = _ramp(n, n.math("ADD", n.math("ADD", n.math("MULTIPLY", c, .6), n.math("MULTIPLY", a, .4)), n.math("MULTIPLY", near, .30)), .62, .86)
        f = n.math("MULTIPLY", f, n.math("POWER", near, .6))
    n.link(_mix(n, f, (*deep, 1), (.62, .68, .68, 1)), b.inputs["Base Color"])
    n.link(n.add("ShaderNodeMapRange", {0: f, 3: .05, 4: .7}).outputs[0], b.inputs["Roughness"])
    b.inputs["IOR"].default_value = 1.33
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", n.math("MULTIPLY", a, .72), n.math("MULTIPLY", c, .28)), "Strength": rough, "Distance": .15}).outputs[0], b.inputs["Normal"])
    see = _ramp(n, n.add("ShaderNodeAttribute", attribute_name="depth").outputs["Fac"], 0, .24, .30, 1)
    n.link(n.add("ShaderNodeMixShader", {0: n.math("MAXIMUM", see, f), 1: n.add("ShaderNodeBsdfTransparent", {0: (.62, .66, .56, 1)}).outputs[0], 2: b.outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    o = st.terrain("stream", size, res, lambda x, y: z + .018 * st.fbm(x, y, .9, 4, 3), m, center)
    q = o.data.attributes.new("depth", "FLOAT", "POINT")
    for i, v in enumerate(o.data.vertices):
        w = o.matrix_world @ v.co
        q.data[i].value = max(0, z - h(w.x, w.y))
    return o


def boil(ctx, x, y, z, reach=1.7, up=.16):
    """Water welling up from below: a low churning mound that melts into the stream, broken foam sliding outward over it."""
    N, R, vs, fs = 72, 40, [(0, 0, 0)], []
    for j in range(1, R + 1):
        for i in range(N):
            a, d = 2 * math.pi * i / N, reach * j / R
            vs.append((d * math.cos(a), d * .72 * math.sin(a), up * .55 * (1 - st.smooth(d / reach))))
    for i in range(N):
        fs.append((0, 1 + i, 1 + (i + 1) % N))
        for j in range(R - 1):
            a, b = 1 + j * N, 1 + (j + 1) * N
            fs.append((a + i, b + i, b + (i + 1) % N, a + (i + 1) % N))
    m, n, b = st.material("boilwater")
    q = n.add("ShaderNodeTexCoord").outputs["Object"]
    d = n.math("DIVIDE", n.add("ShaderNodeVectorMath", {0: n.add("ShaderNodeVectorMath", {0: q, 1: (1, 1.39, 0)}, operation="MULTIPLY").outputs[0]}, operation="LENGTH").outputs["Value"], reach)
    m1 = n.add("ShaderNodeMapping", {"Vector": q, "Scale": (1.7, 1.9, 1)})
    m2 = n.add("ShaderNodeMapping", {"Vector": q, "Scale": (6, 6.6, 1)})
    _run(ctx, m, m1, (0, .10, .75))                           # sliding through the noise in depth makes it churn on the spot
    _run(ctx, m, m2, (.1, .25, 1.6))
    big = n.add("ShaderNodeTexNoise", {"Vector": m1.outputs[0], "Scale": 1.0, "Detail": 5, "Roughness": .6, "Distortion": 1.6}).outputs[0]
    fine = n.add("ShaderNodeTexNoise", {"Vector": m2.outputs[0], "Scale": 1.0, "Detail": 6, "Roughness": .68, "Distortion": .9}).outputs[0]
    mid = _ramp(n, d, .15, 1.0, 1, 0)
    f = _ramp(n, n.math("ADD", n.math("ADD", n.math("MULTIPLY", big, .5), n.math("MULTIPLY", fine, .5)), n.math("MULTIPLY", mid, .16)), .50, .74)
    f = n.math("MULTIPLY", f, n.math("POWER", mid, .5))
    n.link(_mix(n, f, (.030, .052, .046, 1), (.66, .72, .72, 1)), b.inputs["Base Color"])
    n.link(_ramp(n, f, 0, 1, .06, .75), b.inputs["Roughness"])
    b.inputs["IOR"].default_value = 1.33
    n.link(n.add("ShaderNodeBump", {"Height": n.math("ADD", n.math("MULTIPLY", big, .5), n.math("MULTIPLY", fine, .5)), "Strength": .8, "Distance": .16}).outputs[0], b.inputs["Normal"])
    rim = n.math("MULTIPLY", _ramp(n, d, .62, .98, 1, 0), _ramp(n, n.math("ADD", big, _ramp(n, d, .4, 1, .5, -.1)), .35, .65))
    n.link(n.add("ShaderNodeMixShader", {0: rim, 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: b.outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
    o = st.mesh_obj("boil", vs, fs, m)
    o.location = (x, y, z)
    for g in o.data.polygons:
        g.use_smooth = True
    g = o.vertex_groups.new(name="mid")
    for i, v in enumerate(vs):
        g.add([i], 1 - st.smooth(math.hypot(v[0], v[1] / .72) / reach), "REPLACE")
    e = bpy.data.objects.new("boildrive", None)
    bpy.context.scene.collection.objects.link(e)
    for t in (0, ctx.frames):
        e.location = (x, y, z - .85 * t / ctx.fps)
        e.keyframe_insert("location", frame=t)
    for c in e.animation_data.action.fcurves:
        for k in c.keyframe_points:
            k.interpolation = "LINEAR"
    for size, amt in ((.62, up * 1.5), (.24, up * .6)):
        t = bpy.data.textures.new("boiltex", "CLOUDS")
        t.noise_scale, t.noise_depth = size, 3
        w = o.modifiers.new("churn", "DISPLACE")
        w.texture, w.texture_coords, w.texture_coords_object = t, "OBJECT", e
        w.strength, w.mid_level, w.direction, w.vertex_group = amt, .42, "Z", "mid"
    return o


def mist(ctx, p, wide=1.3, k=1.0, n_=9, thick=.34, tilt=78, seed=4, color=(.80, .85, .87)):
    """Spray drifting off the foot of a fall: soft cards facing the lens, feathered to nothing at the rim."""
    r = random.Random(seed)
    for i in range(n_):
        m, n, b = st.material("spraycard")
        uv = n.add("ShaderNodeTexCoord").outputs["Object"]
        mp = n.add("ShaderNodeMapping", {"Vector": uv})
        _run(ctx, m, mp, (.10, -.32, .15), (i * 3.1, 0, 0))
        ns = n.add("ShaderNodeTexNoise", {"Vector": mp.outputs[0], "Scale": 1.5, "Detail": 5, "Roughness": .55}).outputs[0]
        rim = n.add("ShaderNodeMapRange", {0: n.add("ShaderNodeVectorMath", {0: uv}, operation="LENGTH").outputs["Value"], 1: .1, 2: 1.0, 3: 1, 4: 0}, interpolation_type="SMOOTHSTEP").outputs[0]
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = (*color, 1), 1, 0
        n.link(n.add("ShaderNodeMixShader", {0: n.math("MULTIPLY", n.math("MULTIPLY", rim, _ramp(n, ns, .34, .70)), thick), 1: n.add("ShaderNodeBsdfTransparent").outputs[0], 2: b.outputs[0]}).outputs[0], m.node_tree.nodes["Material Output"].inputs["Surface"])
        o = st.mesh_obj("spraycard", [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], m)
        o.location = (p[0] + r.uniform(-wide, wide), p[1] - .18 * i * k, p[2] + r.uniform(.15, .75) * k)
        o.rotation_euler, o.scale, o.visible_shadow = (math.radians(tilt), 0, 0), (r.uniform(1.1, 1.9) * k, r.uniform(.6, 1.05) * k, 1), False


# ---------------------------------------------------------------- scattering
def rocks(wet=-.02, mul=(.74, .84, .78), sat=.70, val=.54):
    out = load("rock_moss_set_01", BIG) + load("rock_moss_set_02", SMALL)
    for q in (out[0], out[6]):
        tint(q, mul, sat, val, wet)
    return out


def face(wet=.25, mul=(.80, .84, .88), sat=.72, val=.62):
    q, = load("rock_face_02", ["rock_face_02"])
    tint(q, mul, sat, val, wet)
    return q


def firs():
    near = load("fir_tree_01", [f"fir_tree_01_{q}_LOD1" for q in "abc"])
    far = load("fir_tree_01", [f"fir_tree_01_{q}_LOD2" for q in "abc"])
    small = load("fir_sapling_medium", [f"fir_sapling_medium_{q}_LOD1" for q in "abc"])
    tint(near[0], (.92, 1, .88), .95, 1.25)
    tint(small[0], (.95, 1, .85), 1, 1.3)
    return near, far, small


def green():
    f, g = load("fern_02", FERNS), load("grass_medium_01", GRASS)
    tint(f[0], (1, 1, .8), .95, 1.15)
    tint(g[0], (1, 1, .8), .9, 1.0)
    return f, g


def scatter(r, src, n, spot, h, k, sink=.02, tip=0.0):
    """n tries: spot(r) gives (x, y) or None; sizes k = (small, large)."""
    for _ in range(n):
        p = spot(r)
        if p:
            put(src[r.randrange(len(src))], (*p, h(*p) - sink), (r.uniform(-tip, tip), r.uniform(-tip, tip), r.uniform(0, 6.3)), r.uniform(*k))


def woods(r, n, xs, ys, h, keep, k=(.45, .75), far=12):
    near, dist, _ = firs()
    done = tries = 0
    while done < n and tries < n * 12:
        tries += 1
        x, y = r.uniform(*xs), r.uniform(*ys)
        z = h(x, y)
        if keep(x, y, z):
            put((dist if y > far else near)[r.randrange(3)], (x, y, z - .15), (0, 0, r.uniform(0, 6.3)), r.uniform(*k))
            done += 1


def sway(ctx, power=1.0, near=4.0):
    """A light wind: everything that grows leans and comes back. Small plants far away are left still, nobody can see them move."""
    r = random.Random(8)
    for o in list(bpy.data.objects):
        a = next((v for q, v in WIND.items() if q in o.get("scan", "")), None)
        if a is None or a > .03 and o.location.y > near:
            continue
        a *= power
        rx, ry, ph, w = o.rotation_euler.x, o.rotation_euler.y, o.location.x * .7 + o.location.y * .4 + r.uniform(-.4, .4), r.uniform(1.5, 2.1) * (.55 if a < .01 else 1)
        for f in range(0, ctx.frames + 6, 6):
            u = f / ctx.fps
            o.rotation_euler.x = rx + a * .6 * math.sin(w * u + ph + .8)
            o.rotation_euler.y = ry + a * (math.sin(w * u + ph) + .35 * math.sin(2.3 * w * u + ph))
            o.keyframe_insert("rotation_euler", frame=f)


# ---------------------------------------------------------------- light
def mood(name, target=(1, 3, 1), sun=None, power=1.0):
    """Sky photograph and sun. Call finish(name) last for the haze and colour."""
    M = MOODS[name]
    scn = bpy.context.scene
    w = scn.world or bpy.data.worlds.new("sky")
    scn.world, w.use_nodes = w, True
    n = st.Nodes(w.node_tree)
    w.node_tree.nodes.clear()
    v = n.add("ShaderNodeMapping", {"Vector": n.add("ShaderNodeTexCoord").outputs["Generated"], "Rotation": (0, 0, math.radians(M["turn"]))}).outputs[0]
    f = LIB / M["sky"] / f"{M['sky']}.hdr"
    if not f.exists():
        raise FileNotFoundError(f"The sky “{M['sky']}” is missing. Run scripts/scans.py once to fetch it.")
    e = n.add("ShaderNodeTexEnvironment", {"Vector": v}, image=bpy.data.images.load(str(f), check_existing=True)).outputs[0]
    n.link(n.add("ShaderNodeBackground", {0: e, 1: M["power"] * power}).outputs[0], n.add("ShaderNodeOutputWorld").inputs[0])
    p, s, c, a = M["sun"]
    st.light("SUN", tuple(q + t for q, t in zip(sun or p, target)), target, s, c, a)


def finish(name, thin=1.0, ev=0.0):
    M = MOODS[name]
    c, a, b, d = M["fog"]
    st.grade(c, a, b, d * thin, .45, 1.1, M["ev"] + ev, M["warm"])
