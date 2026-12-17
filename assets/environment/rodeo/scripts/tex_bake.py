# Bakes the procedural Rodeo materials into Roblox-ready texture sets (Cycles).
#
# Tiled sets (MaterialVariant in Roblox): bake a patch of the shader onto a plane, then make it seamless
# (patches aligned to tile/grout grids are seamless by construction; stochastic ones get an offset-blend).
# Unique sets (SurfaceAppearance): bake one object region at full size, e.g. the book-matched wall.
#
# Output: assets/environment/rodeo/textures/<key>_{color,normal,roughness}.png  (+ textures/manifest.json)
import json
import math
import os

import bmesh
import bpy

TEX_DIR = r"C:\Users\blith\OneDrive\Documents\GitHub\larpville\assets\environment\rodeo\textures"

# key: (material name, plane, size_u, size_v, origin(u0, v0), seamless_blend, resolution, roblox base material)
TILES = {
    "floor_carrara": ("RD_FloorCarrara", "XY", 13.2, 13.2, (0.0, 0.0), False, 1024, "Marble"),
    "nero_marquina": ("RD_NeroMarquina", "XY", 12.0, 12.0, (3.0, 5.0), True, 1024, "Marble"),
    "limestone_ashlar": ("RD_LimestoneAshlar", "XZ", 10.0, 8.0, (0.0, 0.0), True, 1024, "Limestone"),
    "oak_dark": ("RD_FlutedOak", "XZ", 4.0, 8.0, (0.0, 0.0), True, 1024, "Wood"),
    "mahogany": ("RD_Mahogany", "XZ", 4.0, 8.0, (0.0, 0.0), True, 1024, "Wood"),
    "boucle_ivory": ("RD_BoucleIvory", "XY", 4.0, 4.0, (0.0, 0.0), True, 512, "Fabric"),
    "velvet_charcoal": ("RD_VelvetCharcoal", "XY", 4.0, 4.0, (0.0, 0.0), True, 512, "Fabric"),
    "leather_black": ("RD_LeatherBlack", "XY", 4.0, 4.0, (0.0, 0.0), True, 512, "Leather"),
    "plaster_ivory": ("RD_LimewashIvory", "XZ", 12.0, 12.0, (0.0, 0.0), True, 1024, "Plaster"),
    "wool_charcoal": ("RD_WoolCharcoal", "XY", 6.0, 6.0, (0.0, 0.0), True, 512, "Fabric"),
}
# unique: (material name, plane, u0, u1, v0, v1, fixed coordinate, resolution) ; plane XZ at y = fixed
UNIQUE = {
    "calacatta_feature_wall": ("RD_CalacattaBookmatch", "XZ", -11.0, 11.0, 1.5, 17.4, 34.7, 2048),
}

PASSES = (("color", "DIFFUSE", "sRGB"), ("roughness", "ROUGHNESS", "Non-Color"), ("normal", "NORMAL", "Non-Color"))


def bake_scene():
    sc = bpy.data.scenes.get("RD_Bake") or bpy.data.scenes.new("RD_Bake")
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 8
    sc.cycles.use_denoising = False
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        if prefs.has_active_device():
            sc.cycles.device = "GPU"
    except Exception:
        pass
    sc.render.bake.margin = 4
    sc.render.bake.use_pass_direct = False
    sc.render.bake.use_pass_indirect = False
    sc.render.bake.use_pass_color = True
    sc.render.bake.normal_space = "TANGENT"
    sc.render.bake.normal_g = "POS_Y"  # OpenGL convention (Roblox)
    return sc


def plane(sc, name, axes, u0, u1, v0, v1, fixed=0.0):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    pts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if axes == "XY":
        vs = [bm.verts.new((u, v, fixed)) for u, v in pts]
    else:  # XZ, facing -Y (toward the viewer of a wall)
        vs = [bm.verts.new((u, fixed, v)) for u, v in pts]
    f = bm.faces.new(vs if axes == "XY" else list(reversed(vs)))
    uv = bm.loops.layers.uv.new("UVMap")
    for loop, (u, v) in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)] if axes == "XY" else [(0, 1), (1, 1), (1, 0), (0, 0)]):
        loop[uv].uv = (u, v)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.get(name)
    if ob:
        bpy.data.objects.remove(ob, do_unlink=True)
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    return ob


def bake_one(sc, ob, mat, key, res):
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    nt = mat.node_tree
    paths = {}
    for suffix, kind, cs in PASSES:
        img_name = f"RD_bake_{key}_{suffix}"
        img = bpy.data.images.get(img_name)
        if img:
            bpy.data.images.remove(img)
        img = bpy.data.images.new(img_name, res, res, alpha=False, float_buffer=False)
        img.colorspace_settings.name = cs
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.nodes.active = tex
        vl = sc.view_layers[0]
        for o in sc.collection.objects:
            o.select_set(False, view_layer=vl)
        ob.select_set(True, view_layer=vl)
        vl.objects.active = ob
        bpy.ops.object.bake(type=kind, pass_filter={"COLOR"} if kind == "DIFFUSE" else set(), use_clear=True, margin=4)
        path = os.path.join(TEX_DIR, f"{key}_{suffix}.png")
        img.filepath_raw = path
        img.file_format = "PNG"
        img.save()
        nt.nodes.remove(tex)
        paths[suffix] = path
    return paths


def make_seamless(path):
    """Offset-blend: crossfade the image with itself rolled by half, so the edges wrap continuously."""
    import numpy as np

    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    # separable: make it wrap in X first, then in Y (a 2D mask leaves a seam where the axes cross)
    mx = (np.sin(np.linspace(0, math.pi, w)) ** 2)[None, :, None]
    a = a * mx + np.roll(a, w // 2, axis=1) * (1 - mx)
    my = (np.sin(np.linspace(0, math.pi, h)) ** 2)[:, None, None]
    out = (a * my + np.roll(a, h // 2, axis=0) * (1 - my)).astype(np.float32)
    out[..., 3] = 1.0
    img.pixels.foreach_set(out.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def run(keys=None):
    os.makedirs(TEX_DIR, exist_ok=True)
    sc = bake_scene()
    win = bpy.context.window_manager.windows[0]
    previous = win.scene
    win.scene = sc  # bake runs on the window's scene/view layer
    try:
        return _run(sc, keys)
    finally:
        win.scene = previous


def _run(sc, keys):
    manifest = {}
    for key, (mname, axes, su, sv, (u0, v0), blend, res, base) in TILES.items():
        if keys and key not in keys:
            continue
        mat = bpy.data.materials[mname]
        ob = plane(sc, f"RD_bakeplane_{key}", axes, u0, u0 + su, v0, v0 + sv)
        paths = bake_one(sc, ob, mat, key, res)
        if blend:
            for p in paths.values():
                make_seamless(p)
        manifest[key] = {"kind": "tiled", "studs_per_tile": su, "roblox_material": base, "maps": paths}
        bpy.data.objects.remove(ob, do_unlink=True)
    for key, (mname, axes, u0, u1, v0, v1, fixed, res) in UNIQUE.items():
        if keys and key not in keys:
            continue
        mat = bpy.data.materials[mname]
        ob = plane(sc, f"RD_bakeplane_{key}", axes, u0, u1, v0, v1, fixed)
        paths = bake_one(sc, ob, mat, key, res)
        manifest[key] = {"kind": "unique", "size_studs": [u1 - u0, v1 - v0], "maps": paths}
        bpy.data.objects.remove(ob, do_unlink=True)
    with open(os.path.join(TEX_DIR, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    return manifest
