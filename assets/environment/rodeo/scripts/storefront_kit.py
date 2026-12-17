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


def marble(name, base, vein, scale=0.08, rough=0.12):
    """Procedural marble preview: thin flowing veins (wave bands warped by noise), not blobs.
    Roblox gets baked maps later."""
    mat = material(name, base, 0.0, rough)
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    for n in [n for n in nt.nodes if n.name.startswith("RD_")]:
        nt.nodes.remove(n)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    coord.name = "RD_coord"
    warp = nt.nodes.new("ShaderNodeTexNoise")
    warp.name = "RD_warp"
    warp.inputs["Scale"].default_value = 0.2
    warp.inputs["Detail"].default_value = 3
    mix = nt.nodes.new("ShaderNodeVectorMath")
    mix.name = "RD_mix"
    mix.operation = "MULTIPLY_ADD"
    mix.inputs[1].default_value = (6.0, 6.0, 6.0)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.name = "RD_vein"
    wave.wave_type, wave.wave_profile = "BANDS", "SIN"
    wave.inputs["Scale"].default_value = scale
    wave.inputs["Distortion"].default_value = 2.0
    wave.inputs["Detail"].default_value = 2
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.name = "RD_ramp"
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (*base, 1)
    e[1].position, e[1].color = 0.955, (*base, 1)
    e.new(0.985).color = (*vein, 1)
    e.new(1.0).color = (*vein, 1)
    nt.links.new(coord.outputs["Object"], mix.inputs[2])
    nt.links.new(warp.outputs["Color"], mix.inputs[0])
    nt.links.new(mix.outputs[0], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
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
        "door_glass": material("RD_Glass", (0.05, 0.07, 0.08), 0.0, 0.03, alpha=0.28),
        "grout": material("RD_GroutLine", (0.08, 0.08, 0.085), 0.0, 0.9),
        # interior
        "marble_black": marble("RD_MarbleNero", (0.015, 0.015, 0.017), (0.42, 0.42, 0.43), scale=0.11),
        "marble_white": marble("RD_MarbleBianco", (0.86, 0.85, 0.83), (0.25, 0.25, 0.27), scale=0.13),
        "plaster": material("RD_LimewashIvory", (0.80, 0.75, 0.66), 0.0, 0.9),
        "oak": material("RD_FlutedOakDark", (0.07, 0.045, 0.03), 0.0, 0.45),
        "nickel": material("RD_PolishedNickel", (0.80, 0.78, 0.74), 1.0, 0.12),
        "brass": material("RD_Brass", (0.75, 0.55, 0.25), 1.0, 0.25),
        "boucle": material("RD_BoucleIvory", (0.82, 0.78, 0.70), 0.0, 0.95),
        "velvet": material("RD_VelvetCharcoal", (0.05, 0.05, 0.055), 0.0, 0.9),
        "rug": material("RD_WoolCharcoal", (0.10, 0.10, 0.10), 0.0, 1.0),
        "lacquer": material("RD_BlackLacquer", (0.01, 0.01, 0.012), 0.0, 0.08),
        "mannequin": material("RD_MannequinGloss", (0.01, 0.01, 0.012), 0.2, 0.1),
        "cloth_black": material("RD_ClothBlack", (0.02, 0.02, 0.022), 0.0, 0.85),
        "cloth_ivory": material("RD_ClothIvory", (0.80, 0.76, 0.68), 0.0, 0.85),
        "cloth_camel": material("RD_ClothCamel", (0.55, 0.38, 0.22), 0.0, 0.85),
        "leather": material("RD_LeatherBlack", (0.02, 0.018, 0.018), 0.0, 0.35),
        "photo": material("RD_PhotoBW", (0.35, 0.35, 0.36), 0.0, 0.6),
        "flower": material("RD_PetalWhite", (0.92, 0.92, 0.90), 0.0, 0.6),
        "stem": material("RD_Stem", (0.10, 0.20, 0.08), 0.0, 0.7),
        "white_paint": material("RD_CeilingWhite", (0.88, 0.87, 0.85), 0.0, 0.85),
        "led": material("RD_LEDGlow", (1, 0.9, 0.75), 0.0, 0.3, emit=(1.0, 0.86, 0.66), strength=3),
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

    def cyl(self, key, centre, r, h, seg=10, r2=None):
        m = Matrix.Translation(Vector(centre) + Vector((0, 0, h / 2)))
        bmesh.ops.create_cone(self.get(key), cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h, matrix=m)

    def sphere(self, key, centre, radii, seg=10):
        m = Matrix.Translation(centre) @ Matrix.Diagonal((*radii, 1))
        bmesh.ops.create_uvsphere(self.get(key), u_segments=seg, v_segments=max(4, seg // 2), radius=1.0, matrix=m)

    def ring(self, key, centre, radius, thick, seg=24):
        bm = self.get(key)
        rings = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            c, s_ = math.cos(a), math.sin(a)
            rings.append([bm.verts.new((centre[0] + (radius + dr) * c, centre[1] + (radius + dr) * s_, centre[2] + dz)) for dr, dz in ((-thick, -thick), (thick, -thick), (thick, thick), (-thick, thick))])
        for i in range(seg):
            r0, r1 = rings[i], rings[(i + 1) % seg]
            for k in range(4):
                bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))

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
        "interior": "noir_gallery",
    }
}


def noir_gallery(g, X0, X1, Y0, Y1, F, C):
    """Maison Noir interior (see documentation/maison_noir_interior_brief.md). F floor z, C ceiling z."""
    cx = (X0 + X1) / 2
    # --- floor: black marble with grout grid, white marble runner door -> cash wrap
    g.box("marble_black", (X0, Y0, F - 0.4), (X1, Y1, F))
    tile = 4.4
    x = X0 + tile
    while x < X1 - 0.5:
        g.box("grout", (x - 0.03, Y0, F), (x + 0.03, Y1, F + 0.01))
        x += tile
    y = Y0 + tile
    while y < Y1 - 0.5:
        g.box("grout", (X0, y - 0.03, F), (X1, y + 0.03, F + 0.01))
        y += tile
    g.box("marble_white", (cx - 2.2, Y0 + 3.2, F), (cx + 2.2, Y1 - 7.0, F + 0.02))
    # --- walls: book-matched white marble feature wall, ivory plaster sides, fluted oak wainscot
    g.box("marble_white", (cx - 11, Y1 - 0.3, F), (cx + 11, Y1, C))
    for xs, sgn in ((X0, 1), (X1, -1)):
        g.box("plaster", (xs - (0.3 if sgn < 0 else 0), Y0, F), (xs + (0.3 if sgn > 0 else 0), Y1, C))
        yy = Y0 + 0.5
        while yy < Y1 - 0.5:  # vertical flutes
            g.box("oak", (xs + sgn * 0.3 - (0.25 if sgn < 0 else 0), yy, F + 0.5), (xs + sgn * 0.3 + (0.25 if sgn > 0 else 0), yy + 0.42, F + 3.6))
            yy += 0.5
        g.box("nickel", (xs + sgn * 0.3 - (0.35 if sgn < 0 else 0), Y0, F + 3.6), (xs + sgn * 0.3 + (0.35 if sgn > 0 else 0), Y1, F + 3.8))
        g.box("marble_black", (xs + sgn * 0.3 - (0.3 if sgn < 0 else 0), Y0, F), (xs + sgn * 0.3 + (0.3 if sgn > 0 else 0), Y1, F + 0.5))  # skirting
    for xa, xb in ((X0, cx - 11), (cx + 11, X1)):
        g.box("plaster", (xa, Y1 - 0.3, F), (xb, Y1, C))
    g.box("marble_black", (X0, Y1 - 0.6, F), (X1, Y1 - 0.3, F + 0.5))
    # --- ceiling: white, two linear light slots, slot diffuser, detectors
    g.box("white_paint", (X0, Y0, C), (X1, Y1, C + 0.6))
    for sx in (cx - 9, cx + 9):
        g.box("lacquer", (sx - 0.6, Y0 + 1, C - 0.05), (sx + 0.6, Y1 - 1, C))
        g.box("lamp", (sx - 0.35, Y0 + 1, C - 0.1), (sx + 0.35, Y1 - 1, C - 0.05))
    g.box("lacquer", (cx - 0.15, Y0 + 6, C - 0.04), (cx + 0.15, Y1 - 8, C))  # HVAC slot
    g.cyl("white_paint", (cx + 4, Y0 + 14, C - 0.25), 0.3, 0.25, 8)  # smoke detector
    g.cyl("nickel", (cx - 4, Y0 + 20, C - 0.18), 0.12, 0.18, 6)  # sprinkler head

    def spot(px, py):
        g.cyl("lacquer", (px, py, C - 0.35), 0.35, 0.35, 8)
        g.cyl("lamp", (px, py, C - 0.37), 0.22, 0.03, 8)

    # --- wall hanging bays: backlit marble niche, nickel bar, garments
    def hanging_bay(xs, sgn, y0, y1, colours):
        inner = xs + sgn * 0.3
        g.box("marble_white", (min(inner, inner + sgn * 0.2), y0, F + 3.8), (max(inner, inner + sgn * 0.2), y1, F + 9.5))
        g.box("led", (min(inner + sgn * 0.2, inner + sgn * 0.3), y0 + 0.2, F + 9.2), (max(inner + sgn * 0.2, inner + sgn * 0.3), y1 - 0.2, F + 9.35))
        bx = inner + sgn * 1.0
        for yb in (y0 + 0.3, y1 - 0.3):  # brackets
            g.box("nickel", (min(inner, bx), yb - 0.08, F + 7.0), (max(inner, bx), yb + 0.08, F + 7.15))
        g.box("nickel", (bx - 0.07, y0 + 0.2, F + 7.05), (bx + 0.07, y1 - 0.2, F + 7.2))  # bar
        g.box("oak", (min(inner, inner + sgn * 1.6), y0, F + 9.5), (max(inner, inner + sgn * 1.6), y1, F + 9.75))  # top shelf
        n = 8
        for i in range(n):
            gy = y0 + 0.8 + i * (y1 - y0 - 1.6) / (n - 1)
            col = colours[i % len(colours)]
            length = 3.6 if col == "cloth_ivory" else 3.0
            g.box("lacquer", (bx - 0.05, gy - 0.05, F + 7.2), (bx + 0.05, gy + 0.05, F + 7.5))  # hook
            g.box("lacquer", (bx - 0.95, gy - 0.06, F + 6.85), (bx + 0.95, gy + 0.06, F + 7.0))  # hanger
            g.box(col, (bx - 0.9, gy - 0.16, F + 6.95 - length), (bx + 0.9, gy + 0.16, F + 6.95))
        for i in range(3):  # folded knitwear on the shelf
            fy = y0 + 1.2 + i * (y1 - y0 - 2.4) / 2
            g.box(colours[(i + 1) % len(colours)], (min(inner + sgn * 0.3, inner + sgn * 1.4), fy - 0.6, F + 9.75), (max(inner + sgn * 0.3, inner + sgn * 1.4), fy + 0.6, F + 10.25))
        spot(inner + sgn * 3, (y0 + y1) / 2)

    hanging_bay(X0, 1, Y0 + 7, Y0 + 14, ["cloth_black", "cloth_ivory", "cloth_black", "cloth_camel"])
    hanging_bay(X0, 1, Y0 + 16, Y0 + 23, ["cloth_camel", "cloth_black", "cloth_ivory"])
    hanging_bay(X1, -1, Y0 + 16, Y0 + 23, ["cloth_black", "cloth_black", "cloth_ivory"])
    # --- shoe wall: floating marble shelves with LED under-glow
    for k in range(4):
        z = F + 2.2 + k * 1.8
        g.box("marble_black", (X1 - 0.3 - 1.4, Y0 + 7, z), (X1 - 0.3, Y0 + 14, z + 0.25))
        g.box("led", (X1 - 0.3 - 1.3, Y0 + 7.1, z - 0.05), (X1 - 0.3 - 0.1, Y0 + 13.9, z))
        for j in range(3):
            sy = Y0 + 8.0 + j * 2.4
            for d in (0, 0.55):
                g.box("leather", (X1 - 1.4, sy + d, z + 0.25), (X1 - 0.6, sy + d + 0.42, z + 0.6))
    spot(X1 - 3, Y0 + 10.5)
    # --- window displays: mannequins on low plinths (behind each display window)
    def mannequin(px, py, outfit):
        g.cyl("nickel", (px, py, F + 0.6), 0.9, 0.12, 10)
        g.cyl("nickel", (px, py, F + 0.72), 0.06, 2.3, 6)
        g.sphere(outfit, Vector((px, py, F + 4.3)), (0.85, 0.5, 1.35), 16)  # torso in garment
        g.cyl(outfit, (px, py, F + 2.0), 0.75, 1.6, 16, r2=0.55)  # skirt/trousers
        g.cyl("mannequin", (px, py, F + 5.55), 0.18, 0.45, 6)  # neck
        g.sphere("mannequin", Vector((px, py, F + 6.35)), (0.38, 0.42, 0.5), 14)  # head

    for wx in (X0 + 6, X1 - 6):
        g.box("marble_black", (wx - 3.5, Y0 + 0.6, F), (wx + 3.5, Y0 + 4.0, F + 0.6))
        mannequin(wx - 1.5, Y0 + 2.3, "cloth_black")
        mannequin(wx + 1.6, Y0 + 2.5, "cloth_ivory" if wx < cx else "cloth_camel")
        spot(wx, Y0 + 2.3)
        g.box("brass", (wx - 4, Y0 + 4.2, F), (wx + 4, Y0 + 4.7, F + 0.02))  # floor grille
    # --- centre table, plinths, vitrines
    g.box("lacquer", (cx - 3.5, Y0 + 11, F + 2.2), (cx + 3.5, Y0 + 14, F + 2.4))
    g.box("nickel", (cx - 3.55, Y0 + 10.95, F + 2.1), (cx + 3.55, Y0 + 14.05, F + 2.2))
    for lx in (cx - 3.0, cx + 3.0):
        g.box("lacquer", (lx - 0.3, Y0 + 11.3, F), (lx + 0.3, Y0 + 13.7, F + 2.1))
    for i, colk in enumerate(("cloth_ivory", "cloth_black", "cloth_camel")):
        fx = cx - 2.2 + i * 2.2
        for layer in range(3):
            g.box(colk, (fx - 0.8, Y0 + 11.9, F + 2.4 + layer * 0.3), (fx + 0.8, Y0 + 13.1, F + 2.68 + layer * 0.3))
    spot(cx, Y0 + 12.5)

    def plinth(px, py, h, item):
        g.box("marble_black", (px - 1.1, py - 1.1, F + 0.15), (px + 1.1, py + 1.1, F + h))
        g.box("nickel", (px - 0.95, py - 0.95, F), (px + 0.95, py + 0.95, F + 0.15))  # shadow-gap base
        if item == "bag":
            g.box("leather", (px - 0.6, py - 0.3, F + h), (px + 0.6, py + 0.3, F + h + 0.9))
            g.box("brass", (px - 0.15, py - 0.32, F + h + 0.55), (px + 0.15, py - 0.29, F + h + 0.7))
            g.ring("leather", (px, py, F + h + 0.9), 0.35, 0.05, 12)
        else:
            g.box("leather", (px - 0.5, py - 0.2, F + h), (px - 0.05, py + 0.6, F + h + 0.35))
            g.box("leather", (px + 0.05, py - 0.2, F + h), (px + 0.5, py + 0.6, F + h + 0.35))
        spot(px, py)

    plinth(cx - 9, Y0 + 9, 2.0, "bag")
    plinth(cx + 9, Y0 + 9, 2.8, "shoe")
    plinth(cx - 6, Y0 + 19, 1.2, "shoe")
    plinth(cx + 6, Y0 + 19, 2.4, "bag")
    for vx in (cx - 7, cx + 7):
        g.box("nickel", (vx - 1.3, Y0 + 24, F), (vx + 1.3, Y0 + 26, F + 2.2))
        g.box("glass", (vx - 1.2, Y0 + 24.1, F + 2.2), (vx + 1.2, Y0 + 25.9, F + 3.5))
        g.box("led", (vx - 1.1, Y0 + 24.2, F + 3.4), (vx + 1.1, Y0 + 25.8, F + 3.45))
        for j in range(3):
            g.box("brass", (vx - 0.8 + j * 0.7, Y0 + 24.8, F + 2.2), (vx - 0.55 + j * 0.7, Y0 + 25.2, F + 2.35))
    # --- cash wrap: monolithic black marble, brass inlay, POS, orchids, bags
    g.box("marble_black", (cx - 4.5, Y1 - 6.5, F), (cx + 4.5, Y1 - 4.0, F + 3.3))
    g.box("brass", (cx - 4.52, Y1 - 6.52, F + 2.4), (cx + 4.52, Y1 - 6.45, F + 2.55))
    g.box("lacquer", (cx + 1.5, Y1 - 5.3, F + 3.3), (cx + 2.6, Y1 - 4.6, F + 3.9))  # POS tablet
    g.cyl("marble_white", (cx - 3.0, Y1 - 5.2, F + 3.3), 0.35, 0.8, 8)  # vase
    for k in range(5):
        a = k * 1.3
        g.cyl("stem", (cx - 3.0 + 0.1 * math.cos(a), Y1 - 5.2, F + 4.1), 0.03, 1.6 + 0.2 * k, 4)
        g.sphere("flower", Vector((cx - 3.0 + 0.35 * math.cos(a), Y1 - 5.2 + 0.25 * math.sin(a), F + 5.6 + 0.2 * k)), (0.22, 0.22, 0.14), 6)
    for k in range(3):  # stacked shopping bags behind the counter
        g.box("lacquer", (cx - 1.0 + k * 0.1, Y1 - 3.4, F + k * 1.25), (cx + 0.8 + k * 0.1, Y1 - 2.8, F + 1.2 + k * 1.25))
    g.box("white_paint", (cx + 4.0, Y1 - 0.35, F + 3.6), (cx + 4.4, Y1 - 0.3, F + 4.2))  # switch plate
    # --- lounge: rug, boucle sofa + chairs, round side table, chandelier, art
    lx0, ly0 = X0 + 1.5, Y1 - 10
    g.box("rug", (lx0, ly0, F), (lx0 + 10, ly0 + 8.5, F + 0.08))
    g.box("boucle", (lx0 + 1, Y1 - 3.2, F), (lx0 + 9, Y1 - 1.0, F + 1.6))  # sofa base + seat
    g.box("boucle", (lx0 + 1, Y1 - 1.6, F + 1.6), (lx0 + 9, Y1 - 0.8, F + 3.6))  # back
    for ax in (lx0 + 1, lx0 + 8.3):
        g.box("boucle", (ax, Y1 - 3.2, F), (ax + 0.7, Y1 - 0.8, F + 2.6))  # arms
    for cxh in (lx0 + 2.5, lx0 + 7.5):
        g.box("boucle", (cxh - 1.3, ly0 + 1.2, F), (cxh + 1.3, ly0 + 3.4, F + 1.6))
        g.box("boucle", (cxh - 1.3, ly0 + 0.6, F + 1.6), (cxh + 1.3, ly0 + 1.2, F + 3.2))
    g.cyl("marble_white", (lx0 + 5, ly0 + 4.6, F), 0.9, 1.9, 12)
    g.cyl("lacquer", (lx0 + 5.3, ly0 + 4.4, F + 1.9), 0.25, 0.4, 8)  # candle
    g.box("photo", (lx0 + 4.0, ly0 + 4.6, F + 1.9), (lx0 + 5.0, ly0 + 5.5, F + 2.05))  # magazines
    g.ring("nickel", (lx0 + 5, ly0 + 4.5, C - 3.0), 2.2, 0.12, 28)
    g.ring("lamp", (lx0 + 5, ly0 + 4.5, C - 3.15), 2.2, 0.07, 28)
    for k in range(3):
        a = 2 * math.pi * k / 3
        g.box("nickel", (lx0 + 5 + 2.2 * math.cos(a) - 0.03, ly0 + 4.5 + 2.2 * math.sin(a) - 0.03, C - 3.0), (lx0 + 5 + 2.2 * math.cos(a) + 0.03, ly0 + 4.5 + 2.2 * math.sin(a) + 0.03, C))
    for k, (ay, aw) in enumerate(((ly0 + 1.0, 3.0), (ly0 + 5.0, 2.2))):  # B/W photographs, thin black frames
        g.box("lacquer", (X0 + 0.3, ay, F + 5.0), (X0 + 0.45, ay + aw, F + 9.0 - k))
        g.box("photo", (X0 + 0.45, ay + 0.15, F + 5.15), (X0 + 0.5, ay + aw - 0.15, F + 8.85 - k))
    # --- fitting rooms (back right): partitions, velvet curtains on nickel track, mirrors, stools
    fx0 = X1 - 9.5
    for px in (fx0, fx0 + 4.75):
        g.box("plaster", (px - 0.2, Y1 - 6.5, F), (px + 0.2, Y1, C))
    for k in range(2):
        rx0 = fx0 + k * 4.75 + 0.2
        rx1 = rx0 + 4.35
        g.box("nickel", (rx0, Y1 - 6.55, F + 9.0), (rx1, Y1 - 6.45, F + 9.15))  # track
        for j in range(7):  # folded curtain pleats
            cxp = rx0 + 0.25 + j * 0.55
            g.box("velvet", (cxp, Y1 - 6.7 + 0.12 * (j % 2), F + 0.2), (cxp + 0.5, Y1 - 6.5 + 0.12 * (j % 2), F + 9.0))
        g.box("lacquer", (rx0 + 0.6, Y1 - 0.45, F + 0.3), (rx1 - 0.6, Y1 - 0.3, F + 9.5))  # mirror frame
        g.box("nickel", (rx0 + 0.8, Y1 - 0.5, F + 0.5), (rx1 - 0.8, Y1 - 0.45, F + 9.3))  # mirror glass
        g.box("brass", (rx0 + 0.2, Y1 - 3.5, F + 6.0), (rx0 + 0.4, Y1 - 3.3, F + 6.3))  # hook
        g.cyl("boucle", (rx0 + 3.2, Y1 - 3.0, F), 0.6, 1.5, 10)  # stool
    # --- entrance: slim security gates, door stops
    for sx in (cx - 3.8, cx + 3.8):
        g.box("nickel", (sx - 0.12, Y0 + 3.6, F), (sx + 0.12, Y0 + 4.2, F + 5.0))
        g.cyl("nickel", (sx * 0.4 + cx * 0.6, Y0 + 3.2, F), 0.12, 0.25, 6)


INTERIORS = {"noir_gallery": noir_gallery}

# v2 interiors/materials/edge treatment live in interior_noir.py (overrides noir_gallery when present)
import os as _os

KIT_DIR = r"C:\Users\blith\OneDrive\Documents\GitHub\larpville\assets\environment\rodeo\scripts"
_V2 = _os.path.join(KIT_DIR, "interior_noir.py")
if _os.path.exists(_V2):
    exec(compile(open(_V2, encoding="utf-8").read(), _V2, "exec"), globals())
    INTERIORS["noir_gallery"] = noir_gallery
_HOROLOGE = _os.path.join(KIT_DIR, "storefront_horologe.py")
if _os.path.exists(_HOROLOGE):
    exec(compile(open(_HOROLOGE, encoding="utf-8").read(), _HOROLOGE, "exec"), globals())


def storefront(spec_name):
    spec = SPECS[spec_name]
    if spec.get("builder") == "horologe":
        return horologe_build(spec_name)
    mats = palette()
    if "EXTRA_MATERIALS" in globals():
        mats.update(EXTRA_MATERIALS())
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
            g.box("door_glass", (x0 + 0.8, rec - 0.05, plinth), (x1 - 0.8, rec + 0.05, dz1))  # own object: slides open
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
    INTERIORS.get(spec.get("interior"), lambda *a: None)(g, -hw + wall_t, hw - wall_t, wall_t, D - wall_t, plinth, GH - 0.6)
    objs = g.finish(f"RD_{spec_name}", mats, coll)
    if "POST_FINISH" in globals():
        POST_FINISH(objs)
    layer = scene().view_layers[0]
    layer.update()
    tris = 0
    for ob in objs:  # count after modifiers (bevels/subsurf): the real export cost
        me = ob.evaluated_get(layer.depsgraph).to_mesh()
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        ob.evaluated_get(layer.depsgraph).to_mesh_clear()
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


def interior_lights(spec_name, points, energy=900):
    coll = collection(f"RD_{spec_name}_previewlights")
    for ob in list(coll.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for i, p in enumerate(points):
        lt = bpy.data.lights.new(f"RD_il{i}", "POINT")
        lt.energy, lt.color, lt.shadow_soft_size = energy, (1.0, 0.86, 0.68), 2.0
        ob = bpy.data.objects.new(f"RD_il{i}", lt)
        ob.location = p
        coll.objects.link(ob)


def render(path, loc, target, lens=35, res=(960, 540), rig=None):
    sc = studio()
    if "render_quality" in globals():
        render_quality(sc)
        if rig and LIGHTS:
            light_rig(collection, rig)
        sun = bpy.data.objects.get("RD_Sun")
        if sun:  # low afternoon sun from the street side so light streaks through the windows
            sun.rotation_euler = Vector((0.25, 0.8, -0.5)).normalized().to_track_quat("-Z", "Y").to_euler()
            sun.data.energy = 5.0
    cam = bpy.data.objects["RD_Camera"]
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.camera = cam
    if "render_quality" not in globals():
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
