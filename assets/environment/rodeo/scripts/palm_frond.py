# One Washingtonia robusta (Mexican fan palm) frond, built on its own for review before any crown work.
# Uses palm_kit.py only for the frond atlas, materials and the review studio; palm_kit itself is untouched.
#
# Shape (from the LARPVILLE construction reference, panel 2):
#   - one continuous pleated fan surface from the hastula out to ~55% of the radius
#   - beyond that the fan splits into tapered segments; neighbours share the split vertex, so the
#     leaf stays one connected surface (no loose spikes)
#   - V pleats (segment edges up, centres down), a gentle downward arch, sides and tips droop more
#   - a thin petiole that curves up into the blade
# Live: exec(open(PATH).read(), {"__name__": "frond_live"})  -> result = {"tris": ..}
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

KIT = r"C:\Users\blith\OneDrive\Documents\GitHub\larpville\assets\environment\rodeo\scripts\palm_kit.py"
lib = {"__name__": "palm_lib"}
exec(compile(open(KIT, encoding="utf-8").read(), KIT, "exec"), lib)

P = {
    "R": 5.0,  # blade radius, studs
    "n": 40,  # segments
    "spread": 104,  # half-angle of the fan, degrees (a near three-quarter circle)
    "split": 0.50,  # where segments separate, fraction of R
    "pleat": 0.05,  # V pleat depth, fraction of R
    "arch": 0.16,  # whole-blade downward bend
    "side_droop": 0.22,  # extra droop toward the fan's sides
    "tip_droop": 0.42,  # free segment hang, fraction of its length
    "tilt": 28,  # blade plane tilted forward, degrees
    "stem": 6.0,  # petiole length
    "band": 2,  # atlas band (palm_kit BANDS)
    "seed": 9,
}


def frond(bm, uv, p, origin=Vector((0, 0, 0))):
    rng = random.Random(p["seed"])
    R, n = p["R"], p["n"]
    Phi = math.radians(p["spread"])
    hw = Phi / n  # angular half width of one segment slot
    bw = 1.0 / lib["BANDS"]
    u0 = p["band"] * bw
    rs = p["split"] * R
    tilt = Matrix.Rotation(math.radians(-p["tilt"]), 3, "X")

    def place(x, y, z):
        return origin + tilt @ Vector((x, y, z))

    def P_(r, phi, dz=0.0):
        rr = r / R
        z = -p["arch"] * R * rr * rr - p["side_droop"] * R * rr * rr * (abs(phi) / Phi) ** 2 + dz
        return place(r * math.sin(phi), r * math.cos(phi), z)

    def uvp(r, phi):
        return (u0 + bw * (0.04 + 0.92 * (phi + Phi) / (2 * Phi)), min(0.99, r / R))

    def face(vs, uvs):
        f = bm.faces.new(vs)
        for lp, a in zip(f.loops, uvs):
            lp[uv].uv = a
        return f

    # pleat lines: even = segment edge (ridge, up), odd = segment centre (valley, down)
    lines = 2 * n + 1
    phis = [-Phi + 2 * Phi * j / (lines - 1) for j in range(lines)]
    jit = [0.0] + [rng.uniform(-0.12, 0.12) * hw for _ in range(lines - 2)] + [0.0]

    def pleat(j, r):
        a = p["pleat"] * R * min(1.0, r / (0.3 * R))
        return 0.5 * a if j % 2 == 0 else -0.5 * a

    # continuous fan body
    radii = [0.06 * R, 0.16 * R, 0.28 * R, 0.42 * R, rs]
    hub = bm.verts.new(place(0, 0, 0))
    rows = [[bm.verts.new(P_(r, phis[j] + jit[j], pleat(j, r))) for j in range(lines)] for r in radii]
    for j in range(lines - 1):
        a, b = phis[j] + jit[j], phis[j + 1] + jit[j + 1]
        face((hub, rows[0][j], rows[0][j + 1]), (uvp(0, 0), uvp(radii[0], a), uvp(radii[0], b)))
        for i in range(len(radii) - 1):
            face((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]),
                 (uvp(radii[i], a), uvp(radii[i + 1], a), uvp(radii[i + 1], b), uvp(radii[i], b)))

    # free tapered segments; edges start on the shared ridge vertices, so the leaf is one surface
    for k in range(n):
        c = 2 * k + 1
        pc = phis[c] + jit[c]
        L = R * rng.uniform(0.95, 1.15) - rs
        wander = rng.uniform(-0.8, 0.8) * hw
        twist = rng.uniform(-0.35, 0.35)
        side = (abs(pc) / Phi) ** 2
        hang = p["tip_droop"] * L * (0.6 + 0.9 * side) * rng.uniform(0.8, 1.2)
        prev = (rows[-1][c - 1], rows[-1][c], rows[-1][c + 1])
        puv = (uvp(rs, phis[c - 1]), uvp(rs, pc), uvp(rs, phis[c + 1]))
        for s in (0.25, 0.5, 0.75):
            r = rs + L * s
            ph = pc + wander * s * s
            half = rs * hw * 0.62 * (1 - s ** 2.2) / r  # V notch at the split, then a narrow ribbon that tapers late
            depth = pleat(1, r) * (1 - s)  # the V flattens toward the tip
            dz = -hang * s * s
            tw = twist * half * r * s
            Lv = bm.verts.new(P_(r, ph - half, dz - depth * 0 - tw))
            Cv = bm.verts.new(P_(r, ph, dz + depth))
            Rv = bm.verts.new(P_(r, ph + half, dz + tw))
            nuv = (uvp(r, ph - half), uvp(r, ph), uvp(r, ph + half))
            face((prev[0], Lv, Cv, prev[1]), (puv[0], nuv[0], nuv[1], puv[1]))
            face((prev[1], Cv, Rv, prev[2]), (puv[1], nuv[1], nuv[2], puv[2]))
            prev, puv = (Lv, Cv, Rv), nuv
        T = bm.verts.new(P_(rs + L, pc + wander, -hang))
        tuv = uvp(rs + L, pc)
        face((prev[0], T, prev[1]), (puv[0], tuv, puv[1]))
        face((prev[1], T, prev[2]), (puv[1], tuv, puv[2]))

    # petiole: thin 6-sided stalk, curving up into the hastula (blade origin)
    L = p["stem"]
    base = place(0, -L * 0.75, -L * 0.55)
    ctrl = place(0, -L * 0.25, -L * 0.45)
    end = origin
    prev_ring = None
    for i in range(11):
        t = i / 10
        q = (1 - t) ** 2 * base + 2 * (1 - t) * t * ctrl + t * t * end
        dq = (2 * (1 - t) * (ctrl - base) + 2 * t * (end - ctrl)).normalized()
        a1 = dq.cross(Vector((1, 0, 0))).normalized()
        a2 = dq.cross(a1).normalized()
        rad = 0.16 - 0.07 * t
        ring = [bm.verts.new(q + (a1 * math.cos(2 * math.pi * k / 6) + a2 * math.sin(2 * math.pi * k / 6)) * rad) for k in range(6)]
        if prev_ring:
            for k in range(6):
                face((prev_ring[k], prev_ring[(k + 1) % 6], ring[(k + 1) % 6], ring[k]), [(u0 + bw * 0.5, 0.02)] * 4)
        prev_ring = ring
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def build(p=P, name="Frond_v5"):
    sc = lib["scene"]()
    lib["studio"]()
    coll = bpy.data.collections.get("Palm_FrondLab") or bpy.data.collections.new("Palm_FrondLab")
    if coll.name not in sc.collection.children:
        sc.collection.children.link(coll)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new()
    frond(bm, uv, p, Vector((0, 0, 8)))
    mat = lib["_img_mat"]("Palm_Frond", lib["frond_atlas"](), rough=0.6, spec=0.3)
    ob = lib["_object"](name, bm, mat, coll)
    return ob


def wire_copy(ob):
    """Dark wireframe shell over a light copy, for geometry review."""
    w = bpy.data.objects.get(ob.name + "_wire")
    if w:
        bpy.data.objects.remove(w, do_unlink=True)
    w = ob.copy()
    w.data = ob.data.copy()
    w.name = ob.name + "_wire"
    ob.users_collection[0].objects.link(w)
    m = w.modifiers.new("wire", "WIREFRAME")
    m.thickness = 0.03
    m.use_replace = True
    dark = bpy.data.materials.get("WireDark") or bpy.data.materials.new("WireDark")
    dark.use_nodes = True
    dark.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)
    w.data.materials.clear()
    w.data.materials.append(dark)
    return w


def shoot(path, loc, target, up=(0, 0, 1), lens=50, res=(480, 420)):
    """Render with an explicit image-up vector (palm_kit.render keeps world Z up)."""
    sc = lib["studio"]()
    cam = bpy.data.objects["Palm_Cam"]
    loc, target, up = Vector(loc), Vector(target), Vector(up)
    z = (loc - target).normalized()
    x = up.cross(z).normalized()
    y = z.cross(x)
    cam.matrix_world = Matrix((x, y, z)).transposed().to_4x4() @ Matrix.Identity(4)
    cam.location = loc
    cam.data.lens = lens
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=sc.name)


if __name__ == "frond_live":
    ob = build()
    result = {"tris": sum(len(f.vertices) - 2 for f in ob.data.polygons)}
