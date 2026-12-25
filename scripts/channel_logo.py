"""The channel's profile picture: Milo's face on amber. Run with Blender's Python: channel_logo.py OUT.png"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
import bpy  # noqa: E402
import host  # noqa: E402
import studio as st  # noqa: E402
from mathutils import Vector  # noqa: E402

sc = st.reset(1)
r = sc.render
r.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", 48, True
r.threads_mode, r.threads = "FIXED", 2
r.resolution_x = r.resolution_y = 800
st.world_color((1.0, .43, .035), 1.0)
m = host.Host()
m.perform(60, 30, "explain", True, None, "curious", None, 1)
st.light("AREA", (-3, -4, 4), (0, 0, 1.1), 170, (1, .93, .82), 2.5)
st.light("AREA", (3.2, 2.2, 3), (0, 0, 1.2), 160, (1, .72, .35), 1.6)
sc.frame_set(8)
cam = st.link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
cam.location = (0, -7, 1.32)
cam.rotation_euler = (Vector((0, 0, 1.13)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 138
sc.camera = cam
sc.view_settings.view_transform = "Standard"
r.filepath = str(Path(sys.argv[-1]).resolve())
bpy.ops.render.render(write_still=True)
