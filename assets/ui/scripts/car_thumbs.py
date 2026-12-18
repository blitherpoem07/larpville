# Renders Car Index thumbnails: one transparent 3/4-front PNG per car (336x184 = 4x the 84x46 phone slot).
# Run headless: blender -b <cars.blend> --python car_thumbs.py -- <out_dir> [prefix|*|coll:<Name>] [+Y]
#   prefix: object-name prefix per car (street kit "<cid>."), "*" renders every visible mesh as one car,
#   "coll:<Name>" renders one collection (in a fresh scene) as one car, skipping collision/cutter helpers.
import math
import sys

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1 :]
OUT, ONLY = args[0], (args[1] if len(args) > 1 else None)
FRONT_Y = -1 if len(args) < 3 or args[2] != "+Y" else 1  # Sovereign 600 blend faces +Y
W, H = 336, 184

sc = bpy.context.scene
if ONLY and ONLY.startswith("coll:"):
    sc = bpy.data.scenes.new("ThumbScene")
    bpy.context.window.scene = sc
    sc.collection.children.link(bpy.data.collections[ONLY[5:]])
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        sc.render.engine = eng
        break
    except TypeError:
        pass
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"

world = bpy.data.worlds.new("ThumbWorld")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.55, 0.6, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
sc.world = world

for o in list(sc.objects):
    if o.type in ("LIGHT", "CAMERA"):
        o.hide_render = True


def light(name, rot, energy):
    d = bpy.data.lights.new(name, "SUN")
    d.energy = energy
    o = bpy.data.objects.new(name, d)
    o.rotation_euler = [math.radians(a) for a in rot]
    sc.collection.objects.link(o)


light("ThumbKey", (50, 0, -35), 3.5)
light("ThumbRim", (60, 0, 160), 1.5)

cam_data = bpy.data.cameras.new("ThumbCam")
cam_data.lens = 70
cam = bpy.data.objects.new("ThumbCam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam

meshes = [o for o in sc.objects if o.type == "MESH" and not o.hide_render]
HELPER = ("Collision", "Cutter", "Audit")
meshes = [o for o in meshes if not any(h in o.name for h in HELPER)]
if ONLY == "*" or (ONLY and ONLY.startswith("coll:")):
    groups = {"car": meshes}
else:
    groups = {}
    for o in meshes:
        cid = o.name.split(".")[0]
        if ONLY is None or cid == ONLY:
            groups.setdefault(cid, []).append(o)

for cid, objs in groups.items():
    for o in meshes:
        o.hide_render = o not in objs
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    centre = (lo + hi) / 2
    size = (hi - lo).length
    # camera ahead of the front, to its left and a little high
    d = Vector((-0.62 * -FRONT_Y, 0.78 * FRONT_Y, 0.22)).normalized()
    cam.location = centre + d * size * 1.85
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{OUT}/{cid}.png"
    bpy.ops.render.render(write_still=True)
    print("THUMB", cid, sc.render.filepath)
