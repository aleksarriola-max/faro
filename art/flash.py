"""The lighthouse up close, with its lamp off and on. The site crosses between both to flash a family's signal.

  python art/flash.py OUT_DIR [WxH]
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
import coast  # noqa: E402

coast.build()
s = bpy.context.scene
for n in ("Reunion", "DotFrom", "DotTo"):
    bpy.data.objects[n].hide_render = True
pivot = bpy.data.objects["Beam pivot"]
pivot.animation_data_clear()
s.frame_set(14)
cam = bpy.data.cameras.new("Signal")
co = bpy.data.objects.new("Signal", cam)
bpy.context.collection.objects.link(co)
top = pivot.location
co.location = (top.x + 1.2, top.y - 13.5, top.z - 1.5)
look = Vector((top.x + 2.9, top.y, top.z - 1.35))
co.rotation_euler = (look - co.location).to_track_quat("-Z", "Y").to_euler()
cam.lens = 40
s.camera = co
coast.setup(*map(int, (sys.argv[2] if len(sys.argv) > 2 else "1440x810").split("x")), 48)
s.render.use_persistent_data = False  # the lamp must really go off between the two pictures
lamp = bpy.data.materials["lamp"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
level = next(n for n in bpy.data.materials["beam"].node_tree.nodes if n.type == "MATH" and n.operation == "MULTIPLY" and not n.inputs[1].is_linked)
spot = bpy.data.lights["Beam light"]
for db in (bpy.data.materials["beam"].node_tree, bpy.data.materials["lamp"].node_tree, spot):
    db.animation_data_clear()
halo = bpy.data.lights.new("Lamp room", "POINT")
halo.color, halo.shadow_soft_size = (1, 0.8, 0.5), 0.3
ho = bpy.data.objects.new("Lamp room", halo)
ho.location = top + Vector((0, -0.5, 0.1))
bpy.context.collection.objects.link(ho)
pivot.rotation_euler = (0, 0.02, math.radians(-6))
for name, on in (("signal-off", 0), ("signal-on", 1)):
    lamp.default_value, level.inputs[1].default_value, spot.energy, halo.energy = 0.3 + 40 * on, 1.7 * on, 21000 * on, 60 * on
    s.render.filepath = f"{sys.argv[1]}/{name}.png"
    bpy.ops.render.render(write_still=True)
