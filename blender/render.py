"""Render one shot: python render.py spec.json   (resumable: finished frames are never redone)

Prints one JSON line per frame so the production manager reports real progress.
"""
import json
import math
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import cuts  # noqa: E402
import dressing  # noqa: E402
import look  # noqa: E402
import scenes  # noqa: E402
import staging  # noqa: E402
import studio  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Vector  # noqa: E402


def graphics_card():
    """Switch Cycles to the graphics card. Returns its name, or None if this computer has none Blender can use."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
        except TypeError:  # not on this system
            continue
        prefs.get_devices()
        cards = [d for d in prefs.devices if d.type == kind]
        for d in prefs.devices:
            d.use = d.type == kind
        if cards:
            return cards[0].name
    return None


def main(spec):
    scn = studio.reset(spec.get("seed", 1))
    r = scn.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = spec["width"], spec["height"], 100  # framing depends on it
    frames = spec["frames"]
    if spec["template"] == "sitcom":
        import sitcom
        cam = sitcom.build(spec)
        if spec.get("look_only"):  # only what the lens would see, see sitcom.witness
            return
        return film(spec, scn, r, lambda f: cam)
    ctx = SimpleNamespace(frames=frames, fps=spec["fps"], p=spec.get("params", {}), move=spec.get("move", "push_in"),
                          amount=spec.get("amount", 1.0), seed=spec.get("seed", 1), picture=spec.get("picture"), only=(spec.get("only") or [0])[0])
    staging.frame(spec["template"], spec.get("host"))
    scenes.SCENES[spec["template"]](ctx)
    if spec.get("detail", True):
        dressing.dress(spec["template"], ctx)
    if spec.get("host"):
        ctx.hero = staging.enter(spec["template"], ctx, spec["host"])
    if spec.get("picture"):
        dressing.exhibit(ctx, spec["picture"], getattr(ctx, "hero", None))
    if spec.get("look"):
        look.apply(spec["look"], spec["template"], ctx, staging.SETS[spec["template"]]["light"], spec.get("edge", 0))
    plan = spec.get("cuts") or [[0, "main"]]
    angles, cast = cuts.build(plan, frames), cuts.cast(plan, bpy.data.objects.get("host"))
    camera = lambda f: (cuts.camera_at(angles, f), cast(f))[0]
    film(spec, scn, r, camera, quick(spec, scn, camera) if spec.get("host") and not spec.get("only") else {})


QUICK = .018  # of the picture's width: a face that moves further than this between two drawn frames smears when the one between is worked out


def too_far(a, b):
    """a, b: two drawn frames, each (which eyes show, [(x, y) of points on the face, as shares of the picture's width])."""
    seen = any(0 < x < 1 for x, _ in a[1] + b[1])
    return seen and (a[0] != b[0] or max(math.dist(p, q) for p, q in zip(a[1], b[1])) > QUICK)


def quick(spec, scn, camera):
    """{frame: (width, samples)}: the skipped frames in which Milo looks up, nods or blinks too fast to be worked out from their neighbours."""
    heads = [o for o in bpy.data.objects if o.name.split(".")[0] == "head" and any(c.name.startswith("eye") for c in o.children)]  # a hen has a head too: his is the one with his eyes on it
    head, res = heads[0] if heads else None, {}
    if not head:
        return res
    kinds, tall = spec.get("cuts") or [[0, "main"]], spec["height"] / spec["width"]
    eyes = [o for o in head.children if o.name.startswith(("eye", "lid"))]  # each is made tiny while the other kind shows

    def face(f):
        cam = camera(f)
        scn.frame_set(f)
        at = [world_to_camera_view(scn, cam, head.matrix_world @ Vector((x, -.42, .25))) for x in (-.2, .2)]
        return [o.scale.x > .3 for o in eyes], [(p.x, p.y * tall) for p in at]

    for a, b, step, w, n in spec.get("parts") or []:
        if step != 2 or [k for f, k in kinds if f <= a][-1] == "detail":  # he is not in those
            continue
        seen = {f: face(f) for f in range(a, b, 2)}
        res.update({f + 1: (w, n) for f in seen if f + 2 in seen and too_far(seen[f], seen[f + 2])})
    return res


def black(path):
    """Share of a picture that is pure black."""
    im = bpy.data.images.load(str(path), check_existing=False)
    a = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return float((a.reshape(-1, 4)[:, :3].max(1) < .012).mean())


def film(spec, scn, r, camera, extra=None):
    """Render the frames that are wanted. camera(f): the camera for frame f. extra: skipped frames to draw as well, kept apart in the folder fill."""
    frames = spec["frames"]
    r.fps = spec["fps"]
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.compression = "PNG", "RGB", 15
    r.use_persistent_data = True
    if spec.get("engine") == "eevee":
        r.engine = "BLENDER_EEVEE_NEXT"
        scn.eevee.taa_render_samples = spec["samples"]
        scn.eevee.use_raytracing = True
        for m in bpy.data.materials:  # pure see-through glows are blended; the default speckles them
            n = m.node_tree.nodes if m.node_tree else []
            if any(q.type == "BSDF_TRANSPARENT" for q in n) and not any(q.type == "BSDF_PRINCIPLED" and q.outputs[0].links for q in n):
                m.surface_render_method = "BLENDED"
    else:
        r.engine = "CYCLES"
        c = scn.cycles
        c.device, c.samples, c.use_adaptive_sampling = "CPU", spec["samples"], True
        if spec.get("engine") == "cycles_gpu":
            card = graphics_card()
            if not card:
                raise RuntimeError("No graphics card that Blender can use")
            c.device = "GPU"
        c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
        if spec["template"] == "sitcom":  # smooth toy surfaces: the quick cleaning looks the same and saves a third of every frame (measured)
            c.denoising_prefilter, c.denoising_quality = "FAST", "FAST"
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 4, 2, 3, 64
        if spec["template"] == "sitcom":
            c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 3, 1, 1  # matte clay: a tenth faster, same picture
        c.caustics_reflective = c.caustics_refractive = False
        c.sample_clamp_indirect = 4
        c.use_light_tree = False  # with glowing surfaces left out of lamp sampling: a fifth faster, same picture (measured)
        for m in bpy.data.materials:
            m.cycles.emission_sampling = "NONE"
        c.use_animated_seed = False  # steady grain denoises without shimmer
    out = Path(spec["out"])
    how = {f: (w, n) for a, b, step, w, n in spec.get("parts") or [] for f in range(a, b, step)}  # size and samples may differ within a shot
    out.mkdir(parents=True, exist_ok=True)
    todo = spec.get("only") or sorted(how) or list(range(0, frames, spec.get("step", 1)))
    extra = extra or {}
    how.update(extra)
    (out / "fill").mkdir(exist_ok=True) if extra else None
    last = None
    for f in sorted({*todo, *extra}):
        dst = out / ("fill" if f in extra else "") / f"{f:05d}.png"
        if dst.exists():
            continue
        t = time.time()
        if f in how:
            r.resolution_x, r.resolution_y = how[f][0], how[f][0] * 16 // 9
            if r.engine == "CYCLES":
                scn.cycles.samples = how[f][1]
        scn.camera = camera(f)
        scn.frame_set(f)
        tmp = out / f"tmp_{f:05d}.png"
        r.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        dark = black(tmp)
        if last is not None and dark > last + .12:  # kept data went bad: in a long run a whole floor once turned black and stayed so
            r.use_persistent_data = False  # start clean, and draw this one again
            bpy.ops.render.render(write_still=True)
            r.use_persistent_data = True
            print(json.dumps({"redrawn": f, "black": [round(dark, 2), round(black(tmp), 2)]}), flush=True)
            dark = black(tmp)
            if dark > .97 and last < .5:
                raise RuntimeError(f"Picture {f} stays black")
        last = dark
        os.replace(tmp, dst)  # a frame only gets its real name once it is complete
        print(json.dumps({"filled" if f in extra else "frame": f, "sec": round(time.time() - t, 2)}), flush=True)
        for n in spec.get("try") or []:  # the same picture with fewer samples, to see how few this scene needs
            scn.cycles.samples, r.filepath = n, str(out / f"try{n}.png")
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main(json.loads(Path(sys.argv[-1]).read_text()))
