# Rodeo storefront kit: classical limestone boutiques for the Phase 1 benchmark block.
#
# Units: 1 Blender unit = 1 Roblox stud (GLB imports 1:1). Facade along X, centred on x = 0,
# street face at y = 0 looking -Y, building depth toward +Y, ground at z = 0.
# Original designs, original names. No external assets.
#
# Live:     exec(open(PATH).read(), {"__name__": "kit_live", "BUILD": ["maison_noir"]})
# Headless: blender -b --factory-startup --python storefront_kit.py -- maison_noir
import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

SCENE = "RodeoBlock"


# ---------------------------------------------------------------------------
# Scene / materials


def scene():
    sc = bpy.data.scenes.get(SCENE) or bpy.data.scenes.new(SCENE)
    wm = bpy.context.window_manager
    if wm and wm.windows and wm.windows[0].scene != sc:
        wm.windows[0].scene = sc
    return sc


def collection(name):
    coll = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if coll.name not in scene().collection.children:
        scene().collection.children.link(coll)
    return coll


def material(name, base, metallic=0.0, rough=0.5, emit=None, strength=0.0, alpha=1.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes") and not mat.use_nodes:
        mat.use_nodes = True
    b = mat.node_tree.nodes.get("Principled BSDF")
    for key, val in (("Base Color", (*base, 1)), ("Metallic", metallic), ("Roughness", rough), ("Alpha", alpha)):
        if key in b.inputs:
            b.inputs[key].default_value = val
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    mat.diffuse_color = (*(emit or base), alpha)
    if alpha < 1 and hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    return mat


def palette():
    return {
        "limestone": material("RD_Limestone", (0.80, 0.66, 0.46), 0.0, 0.75),
        "limestone_dk": material("RD_LimestoneShade", (0.68, 0.55, 0.38), 0.0, 0.8),
        "granite": material("RD_Granite", (0.05, 0.05, 0.055), 0.0, 0.35),
        "bronze": material("RD_Bronze", (0.32, 0.22, 0.12), 1.0, 0.32),
        "glass": material("RD_Glass", (0.05, 0.07, 0.08), 0.0, 0.03, alpha=0.28),
        "fabric": material("RD_AwningBlack", (0.02, 0.02, 0.022), 0.0, 0.8),
        "iron": material("RD_Iron", (0.03, 0.03, 0.03), 0.8, 0.45),
        "marble": material("RD_MarbleFloor", (0.85, 0.83, 0.80), 0.0, 0.2),
        "interior": material("RD_InteriorWall", (0.55, 0.50, 0.44), 0.0, 0.7),
        "lamp": material("RD_WarmLamp", (1, 0.85, 0.6), 0.0, 0.3, emit=(1.0, 0.78, 0.52), strength=6),
    }


# ---------------------------------------------------------------------------
# Mesh helpers (one bmesh per material group -> one MeshPart per group in Roblox)


class Groups:
    def __init__(self):
        self.bm = {}

    def get(self, key):
        if key not in self.bm:
            self.bm[key] = bmesh.new()
        return self.bm[key]

    def box(self, key, lo, hi):
        lo, hi = Vector(lo), Vector(hi)
        c, s = (lo + hi) / 2, hi - lo
        bmesh.ops.create_cube(self.get(key), size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((s.x, s.y, s.z, 1)))

    def extrude_x(self, key, x0, x1, prof):
        """Sweeps a (y, z) profile along X from x0 to x1, capped: cornices, mouldings, plinths."""
        bm = self.get(key)
        a = [bm.verts.new((x0, y, z)) for y, z in prof]
        b = [bm.verts.new((x1, y, z)) for y, z in prof]
        n = len(prof)
        for i in range(n - 1):
            bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
        bm.faces.new(list(reversed(a)))
        bm.faces.new(b)

    def finish(self, name, mats, coll):
        objs = []
        for key, bm in self.bm.items():
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            uv = bm.loops.layers.uv.verify()
            for f in bm.faces:  # box projection at 1 tile / 8 studs (texture scale for MaterialVariants)
                n = f.normal
                ax = max(range(3), key=lambda i: abs(n[i]))
                u_i, v_i = [(1, 2), (0, 2), (0, 1)][ax]
                for loop in f.loops:
                    loop[uv].uv = (loop.vert.co[u_i] / 8, loop.vert.co[v_i] / 8)
            me = bpy.data.meshes.new(f"{name}_{key}")
            bm.to_mesh(me)
            bm.free()
            old = bpy.data.objects.get(f"{name}_{key}")
            if old:
                bpy.data.objects.remove(old, do_unlink=True)
            ob = bpy.data.objects.new(f"{name}_{key}", me)
            ob.data.materials.append(mats[key])
            coll.objects.link(ob)
            objs.append(ob)
        return objs


def text_mesh(groups, key, body, size, at, depth=0.25):
    cu = bpy.data.curves.new("RD_tmp_text", "FONT")
    cu.body, cu.size, cu.extrude = body, size, depth
    cu.align_x, cu.align_y, cu.space_character, cu.resolution_u = "CENTER", "CENTER", 1.35, 2
    ob = bpy.data.objects.new("RD_tmp_text", cu)
    scene().collection.objects.link(ob)
    layer = scene().view_layers[0]
    layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(layer.depsgraph))
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.curves.remove(cu)
    me.transform(Matrix.Translation(at) @ Matrix.Rotation(math.pi / 2, 4, "X"))  # face -Y
    groups.get(key).from_mesh(me)
    bpy.data.meshes.remove(me)


# ---------------------------------------------------------------------------
# Storefront: classical two-storey limestone boutique


SPECS = {
    "maison_noir": {
        "title": "MAISON NOIR",
        "width": 44,
        "depth": 36,
        "ground": 18,  # ground storey height (studs)
        "upper": 14,
        "bays": ["window", "door", "window"],
        "upper_windows": 4,
    }
}


def storefront(spec_name):
    spec = SPECS[spec_name]
    mats = palette()
    coll = collection(f"RD_{spec_name}")
    for ob in list(coll.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    g = Groups()
    W, D, GH, UH = spec["width"], spec["depth"], spec["ground"], spec["upper"]
    hw = W / 2
    plinth = 1.5
    top = GH + UH  # underside of the cornice
    pier, door_w = 3.0, 9.0
    wall_t = 1.0

    # bays across the ground storey
    n_win = spec["bays"].count("window")
    win_w = (W - 2 * pier - (len(spec["bays"]) - 1) * pier - door_w) / n_win
    x = -hw + pier
    bays = []
    for kind in spec["bays"]:
        w = door_w if kind == "door" else win_w
        bays.append((kind, x, x + w))
        x += w + pier
    piers = [(-hw, -hw + pier)] + [(b[2], b[2] + pier) for b in bays[:-1]] + [(hw - pier, hw)]

    # --- ground storey: piers with pilasters, plinth, display windows, recessed entrance
    head = GH - 3.5  # opening head height
    for x0, x1 in piers:
        g.box("limestone", (x0, 0, 0), (x1, wall_t, GH))
        g.box("limestone", (x0 + 0.2, -0.6, plinth), (x1 - 0.2, 0, head))  # pilaster shaft
        g.box("limestone_dk", (x0, -0.8, plinth), (x1, 0, plinth + 1.0))  # pilaster base
        g.box("limestone_dk", (x0 - 0.1, -0.85, head - 1.0), (x1 + 0.1, 0, head))  # capital
        for zr in range(int(plinth) + 3, int(head) - 1, 2):  # rusticated joints
            g.box("limestone_dk", (x0 + 0.2, -0.65, zr), (x1 - 0.2, -0.55, zr + 0.18))
        g.box("lamp", (0.5 * (x0 + x1) - 0.35, -0.9, head - 4.2), (0.5 * (x0 + x1) + 0.35, -0.6, head - 2.8))  # sconce glow
        g.box("bronze", (0.5 * (x0 + x1) - 0.5, -1.0, head - 4.5), (0.5 * (x0 + x1) + 0.5, -0.6, head - 4.2))
    g.box("granite", (-hw, -0.35, 0), (hw, wall_t, plinth))  # stone plinth course
    g.box("limestone", (-hw, 0, head), (hw, wall_t, GH))  # lintel band over the openings

    for kind, x0, x1 in bays:
        if kind == "window":
            g.box("granite", (x0, -0.2, plinth), (x1, 0.6, plinth + 1.2))  # display sill
            fz0, fz1 = plinth + 1.2, head
            g.box("glass", (x0 + 0.3, 0.45, fz0), (x1 - 0.3, 0.55, fz1 - 0.3))
            for bx0, bx1, bz0, bz1 in (
                (x0, x0 + 0.35, fz0, fz1), (x1 - 0.35, x1, fz0, fz1),  # jambs
                (x0, x1, fz1 - 0.35, fz1), (x0, x1, fz0, fz0 + 0.35),  # head, sill
                ((x0 + x1) / 2 - 0.15, (x0 + x1) / 2 + 0.15, fz0, fz1),  # mullion
                (x0, x1, fz1 - 3.2, fz1 - 2.95),  # transom
            ):
                g.box("bronze", (bx0, 0.25, bz0), (bx1, 0.6, bz1))
        else:  # recessed entrance: reveals, soffit, granite floor, glass double doors
            rec = 4.0
            g.box("limestone", (x0, 0, plinth), (x0 + 0.6, rec, head))
            g.box("limestone", (x1 - 0.6, 0, plinth), (x1, rec, head))
            g.box("limestone_dk", (x0, 0, head - 0.4), (x1, rec, head))
            g.box("granite", (x0, -1.2, 0), (x1, rec, plinth))
            g.box("granite", (x0 - 0.8, -2.4, 0), (x1 + 0.8, -1.2, 0.5))  # entry step
            dz1 = plinth + 10.5
            g.box("glass", (x0 + 0.8, rec - 0.05, plinth), (x1 - 0.8, rec + 0.05, dz1))
            g.box("glass", (x0 + 0.8, rec - 0.05, dz1 + 0.3), (x1 - 0.8, rec + 0.05, head - 0.4))  # transom light
            for bx0, bx1, bz0, bz1 in (
                (x0 + 0.6, x0 + 0.95, plinth, head - 0.4), (x1 - 0.95, x1 - 0.6, plinth, head - 0.4),
                ((x0 + x1) / 2 - 0.12, (x0 + x1) / 2 + 0.12, plinth, dz1), (x0 + 0.6, x1 - 0.6, dz1, dz1 + 0.3),
            ):
                g.box("bronze", (bx0, rec - 0.2, bz0), (bx1, rec + 0.2, bz1))
            for sx in (-1, 1):  # pull handles
                hx = (x0 + x1) / 2 + sx * 0.6
                g.box("bronze", (hx - 0.08, rec - 0.5, plinth + 3.5), (hx + 0.08, rec - 0.25, plinth + 7.0))
            # canopy with bronze edge
            g.box("fabric", (x0 - 1.5, -3.2, head + 0.2), (x1 + 1.5, 0, head + 0.7))
            g.box("bronze", (x0 - 1.5, -3.3, head + 0.1), (x1 + 1.5, -3.2, head + 0.8))
            for sx in (x0 - 1.2, x1 + 1.2):  # tie rods
                g.box("iron", (sx - 0.06, -3.1, head + 0.7), (sx + 0.06, -0.2, head + 0.82 + 2.5 * 0))

    # --- entablature with the store name
    g.extrude_x("limestone", -hw, hw, [(0, GH - 0.2), (-0.5, GH - 0.2), (-0.5, GH + 0.2), (-0.9, GH + 0.5), (-0.9, GH + 0.8), (0, GH + 0.8)])
    text_mesh(g, "bronze", spec["title"], 2.2, Vector((0, -0.3, head + 1.8)), depth=0.2)

    # --- upper storey: wall with framed windows, sills, keystones, iron balconettes
    uz0, uz1 = GH + 0.8, top
    n_up = spec["upper_windows"]
    uw, uh = 5.0, 8.0
    centres = [-hw + (i + 0.5) * W / n_up for i in range(n_up)]
    wz0 = uz0 + 2.5
    edges = [-hw]
    for c in centres:
        edges += [c - uw / 2, c + uw / 2]
    edges.append(hw)
    for i in range(0, len(edges), 2):  # piers between windows
        g.box("limestone", (edges[i], 0, uz0), (edges[i + 1], wall_t, uz1))
    for c in centres:
        x0, x1 = c - uw / 2, c + uw / 2
        g.box("limestone", (x0, 0, uz0), (x1, wall_t, wz0))
        g.box("limestone", (x0, 0, wz0 + uh), (x1, wall_t, uz1))
        g.box("glass", (x0, 0.6, wz0), (x1, 0.7, wz0 + uh))
        g.box("bronze", (c - 0.1, 0.45, wz0), (c + 0.1, 0.7, wz0 + uh))
        for bx0, bx1, bz0, bz1 in ((x0 - 0.6, x0, wz0 - 0.3, wz0 + uh + 0.6), (x1, x1 + 0.6, wz0 - 0.3, wz0 + uh + 0.6), (x0 - 0.6, x1 + 0.6, wz0 + uh, wz0 + uh + 0.6)):
            g.box("limestone_dk", (bx0, -0.3, bz0), (bx1, 0, bz1))  # architrave
        g.box("limestone_dk", (x0 - 0.9, -0.7, wz0 - 0.6), (x1 + 0.9, 0.2, wz0))  # projecting sill
        g.box("limestone_dk", (c - 0.45, -0.45, wz0 + uh + 0.2), (c + 0.45, 0, wz0 + uh + 1.2))  # keystone
        # balconette: rails + balusters
        for z in (wz0 + 0.3, wz0 + 3.0):
            g.box("iron", (x0 - 0.6, -1.4, z), (x1 + 0.6, -1.25, z + 0.15))
        for bxi in range(9):
            bx = x0 - 0.5 + bxi * (uw + 1.0) / 8
            g.box("iron", (bx - 0.05, -1.38, wz0 + 0.3), (bx + 0.05, -1.27, wz0 + 3.1))

    # --- cornice, dentils, parapet with coping
    g.extrude_x("limestone", -hw - 0.6, hw + 0.6, [
        (0, top), (-0.3, top), (-0.3, top + 0.6), (-0.7, top + 0.9), (-1.6, top + 1.5), (-1.9, top + 2.0), (-1.9, top + 2.4), (0, top + 2.4),
    ])
    n_dent = int(W / 1.2)
    for i in range(n_dent):
        dx = -hw + 0.4 + i * (W - 0.8) / (n_dent - 1)
        g.box("limestone_dk", (dx - 0.25, -0.65, top + 0.3), (dx + 0.25, -0.3, top + 0.85))
    g.box("limestone", (-hw, 0, top + 2.4), (hw, wall_t, top + 5.0))
    g.extrude_x("limestone_dk", -hw - 0.2, hw + 0.2, [(wall_t + 0.2, top + 5.0), (-0.3, top + 5.0), (-0.3, top + 5.5), (wall_t + 0.2, top + 5.5)])

    # --- building volume (sides, roof, back) and the interior seen through the glass
    H = top + 5.5
    g.box("limestone", (-hw, wall_t, 0), (-hw + wall_t, D, H - 0.5))
    g.box("limestone", (hw - wall_t, wall_t, 0), (hw, D, H - 0.5))
    g.box("limestone", (-hw, D - wall_t, 0), (hw, D, H - 0.5))
    g.box("limestone_dk", (-hw, wall_t, top + 2.2), (hw, D, top + 2.6))  # roof slab
    g.box("marble", (-hw + wall_t, wall_t, 0), (hw - wall_t, D - wall_t, plinth))  # shop floor
    g.box("interior", (-hw + wall_t, D - wall_t - 0.2, plinth), (hw - wall_t, D - wall_t, GH))  # back wall
    g.box("interior", (-hw + wall_t, wall_t, GH - 0.6), (hw - wall_t, D - wall_t, GH))  # ceiling
    g.box("lamp", (-hw + 6, 8, GH - 0.9), (hw - 6, 9, GH - 0.6))  # ceiling light strip
    objs = g.finish(f"RD_{spec_name}", mats, coll)
    tris = 0
    for ob in objs:
        ob.data.calc_loop_triangles()
        tris += len(ob.data.loop_triangles)
    return {"objects": len(objs), "tris": tris, "height": H, "width": W}


# ---------------------------------------------------------------------------
# Review renders


def studio():
    sc = scene()
    coll = collection("RD_Studio")
    if not coll.objects:
        me = bpy.data.meshes.new("RD_Ground")
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=400)
        bm.to_mesh(me)
        bm.free()
        ground = bpy.data.objects.new("RD_Ground", me)
        ground.data.materials.append(material("RD_Pavers", (0.62, 0.58, 0.52), 0.0, 0.7))
        coll.objects.link(ground)
        sun = bpy.data.objects.new("RD_Sun", bpy.data.lights.new("RD_Sun", "SUN"))
        sun.data.energy = 4.0
        sun.data.angle = math.radians(2)
        sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
        coll.objects.link(sun)
        cam = bpy.data.objects.new("RD_Camera", bpy.data.cameras.new("RD_Camera"))
        cam.data.clip_end = 2000
        coll.objects.link(cam)
        world = bpy.data.worlds.get("RD_World") or bpy.data.worlds.new("RD_World")
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value = (0.55, 0.62, 0.75, 1)
        bg.inputs["Strength"].default_value = 0.9
        sc.world = world
    return sc


def render(path, loc, target, lens=35, res=(960, 540)):
    sc = studio()
    cam = bpy.data.objects["RD_Camera"]
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.camera = cam
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 16
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=sc.name)
    return path


if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else list(SPECS)
    for n in names:
        print(storefront(n))
elif __name__ == "kit_live":
    result = {n: storefront(n) for n in globals().get("BUILD", list(SPECS))}
