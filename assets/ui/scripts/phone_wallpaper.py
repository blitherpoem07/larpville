# Phone home-screen wallpaper: the game's own palm v3, backlit at dusk over the hills.
# 560x1200 = 2x the 280x600 phone screen. Headless, opens palm_hero_v3.blend and adds a fresh scene:
#   blender -b assets/environment/rodeo/blender/palm_hero_v3.blend --python phone_wallpaper.py -- <out.png>
import math
import random
import sys

import bpy

OUT = sys.argv[sys.argv.index("--") + 1]
PALM = bpy.data.collections["Palm_hollywood"]

sc = bpy.data.scenes.new("Wallpaper")
bpy.context.window.scene = sc
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        sc.render.engine = eng
        break
    except TypeError:
        pass
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 560, 1200, 100
sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "Standard"
sc.eevee.taa_render_samples = 32


def emit_mat(name, rgb, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*rgb, 1)
    e.inputs[1].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def flat_mat(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = 1
    return m


# Sky: a vertical gradient in screen space, warm at the horizon to indigo at the top.
world = bpy.data.worlds.new("Dusk")
world.use_nodes = True
nt = world.node_tree
bg = nt.nodes["Background"]
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
ramp = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(tc.outputs["Window"], sep.inputs[0])
nt.links.new(sep.outputs["Y"], ramp.inputs[0])
# The camera sees the gradient; everything else is lit by a dim dusk so the palms read as silhouettes.
path = nt.nodes.new("ShaderNodeLightPath")
mix = nt.nodes.new("ShaderNodeMixRGB")
mix.inputs[1].default_value = (0.035, 0.022, 0.035, 1)
nt.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
nt.links.new(ramp.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], bg.inputs[0])
cr = ramp.color_ramp
cr.elements[0].position, cr.elements[0].color = 0.36, (0.92, 0.46, 0.30, 1)
cr.elements[1].position, cr.elements[1].color = 1.0, (0.05, 0.045, 0.11, 1)
mid = cr.elements.new(0.56)
mid.color = (0.40, 0.20, 0.30, 1)
bg.inputs[1].default_value = 1.0
sc.world = world


def add(obj):
    # bpy.ops adds into the file's original scene in background mode: move it here
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    sc.collection.objects.link(obj)
    return obj


cam = add(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")))
cam.data.lens = 35
cam.data.clip_end = 6000  # hills sit ~1500 away
cam.location = (0, -220, 8)
cam.rotation_euler = (math.radians(96), 0, 0)
sc.camera = cam

sun = add(bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")))
sun.data.energy = 1.2
sun.data.color = (1.0, 0.62, 0.42)
sun.rotation_euler = (math.radians(-80), 0, math.radians(10))  # low, from behind the palms

bpy.ops.mesh.primitive_plane_add(size=6000)
ground = add(bpy.context.active_object)
ground.data.materials.append(flat_mat("WP_Ground", (0.004, 0.003, 0.005)))

hill = flat_mat("WP_Hill", (0.035, 0.026, 0.04))
for x, y, sx, sz in ((-420, 1300, 700, 45), (380, 1500, 800, 60), (0, 1900, 1200, 85)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=(x, y, 0))
    h = add(bpy.context.active_object)
    h.scale = (sx, 180, sz)
    h.data.materials.append(hill)

lights = emit_mat("WP_CityLight", (1.0, 0.72, 0.38), 2.5)
rng = random.Random(7)
for _ in range(90):
    x = rng.uniform(-700, 700)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(1.2, 2.4), location=(x, 1120 + rng.uniform(0, 60), rng.uniform(2, 18)))
    add(bpy.context.active_object).data.materials.append(lights)

for x, y, s, yaw in (
    (-27, -70, 1.1, 20),
    (36, -20, 1.0, 140),
    (-10, 160, 0.9, 260),
    (58, 330, 0.85, 75),
    (-90, 420, 0.85, 320),
    (150, 640, 0.8, 200),
    (-210, 760, 0.8, 110),
):
    e = add(bpy.data.objects.new("Palm", None))
    e.instance_type = "COLLECTION"
    e.instance_collection = PALM
    e.location = (x, y, 0)
    e.scale = (s, s, s)
    e.rotation_euler = (0, 0, math.radians(yaw))

sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("WALLPAPER", OUT)
