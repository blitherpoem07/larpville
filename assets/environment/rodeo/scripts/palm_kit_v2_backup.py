# Mexican fan palm (Washingtonia robusta) kit for the Rodeo block. Original asset, code-built in bpy
# (roblox-3d-model hard/plant route: real geometry, closed where it matters, front irrelevant for a tree).
#
# Units: 1 Blender unit = 1 Roblox stud. Trunk base at the origin, Z up.
# Two MeshParts per palm: Trunk (bark texture) and Crown (frond atlas: young / mid / old / dry bands).
# Live:  exec(open(PATH).read(), {"__name__": "palm_live", "BUILD": ["hollywood"]})
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

KIT_DIR = r"C:\Users\blith\OneDrive\Documents\GitHub\larpville\assets\environment\rodeo"
TEX_DIR = KIT_DIR + r"\textures"
SCENE = "PalmLab"

# Crown layers: count, elevation range (deg), segments, blade radius, petiole length, half spread (deg),
# pleat depth, blade droop, tip droop, atlas band. Middle layer carries the silhouette.
LAYERS = {  # v2: crown about 22 studs across on the 58-stud trunk; long petioles push blades clear of the trunk
    "young": (5, (55, 78), 14, 4.2, 3.6, 34, 0.10, 0.03, 0.20, 0),
    "mid": (12, (4, 36), 24, 6.0, 5.2, 70, 0.10, 0.05, 0.55, 1),
    "old": (10, (-34, -10), 20, 5.4, 2.6, 66, 0.09, 0.08, 0.70, 2),
    "dry": (10, (-72, -56), 12, 4.8, 2.2, 34, 0.06, 0.10, 0.6, 3),
}

SPECS = {  # trunk height, base radius, top radius, lean (studs), bend shape, crown scale, frond count scale
    "hollywood": {"H": 58, "rb": 1.25, "rt": 0.95, "lean": 1.6, "s": 0.0, "crown": 1.0, "fronds": 1.0, "seed": 11},
    "beverly": {"H": 42, "rb": 1.35, "rt": 1.05, "lean": 1.0, "s": 0.0, "crown": 1.0, "fronds": 1.0, "seed": 23},
    "curved": {"H": 46, "rb": 1.3, "rt": 1.0, "lean": 5.5, "s": 0.0, "crown": 0.95, "fronds": 0.95, "seed": 37},
    "short": {"H": 24, "rb": 1.5, "rt": 1.2, "lean": 0.6, "s": 0.0, "crown": 1.05, "fronds": 1.25, "seed": 41},
    "mature": {"H": 52, "rb": 1.45, "rt": 1.1, "lean": 2.2, "s": 0.6, "crown": 1.25, "fronds": 1.2, "seed": 53},
}


# ---------------------------------------------------------------------------
# Textures (numpy, deterministic; saved as PNG so Roblox gets the same maps)


def _save_png(name, arr):
    h, w, _ = arr.shape
    img = bpy.data.images.get(name) or bpy.data.images.new(name, w, h, alpha=True)
    if img.size[0] != w or img.size[1] != h:
        img.scale(w, h)
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = np.clip(arr, 0, 1)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = f"{TEX_DIR}\\{name}.png"
    img.file_format = "PNG"
    img.save()
    return img


def _noise(rng, shape, blur):
    a = rng.random(shape).astype(np.float32)
    for ax, n in enumerate(blur):  # cheap separable box blur, wraps (tiles)
        for _ in range(n):
            a = (a + np.roll(a, 1, ax) + np.roll(a, -1, ax)) / 3
    return (a - a.min()) / (np.ptp(a) + 1e-6)


def bark_maps(size=512):
    """Grey-brown fibrous bark, 4 leaf-scar rings per tile (1 tile = 1 stud tall), tiles in u and v."""
    rng = np.random.default_rng(7)
    v = np.linspace(0, 1, size, endpoint=False)[:, None]
    ring = np.abs(((v * 4) % 1.0) - 0.5) * 2  # 0 at the groove, 1 mid-band
    groove = np.exp(-((((v * 4) % 1.0) - 0.08) ** 2) / 0.0015)  # dark scar line near each ring base
    fibre = _noise(rng, (size, size), (2, 0))  # vertical streaks
    blot = _noise(rng, (size, size), (12, 12))
    height = 0.55 * ring + 0.30 * fibre - 0.55 * groove + 0.15 * blot
    base = np.array([0.44, 0.39, 0.33], np.float32)
    col = base * (0.50 + 0.70 * height[..., None]) * (0.92 + 0.12 * blot[..., None])
    col += np.array([0.03, 0.02, 0.0], np.float32) * fibre[..., None]
    gy, gx = np.gradient(height)
    nrm = np.dstack([0.5 - gx * 6, 0.5 - gy * 6, np.ones_like(height)])  # tangent-space, blue up
    return _save_png("palm_bark_color", col), _save_png("palm_bark_normal", np.clip(nrm, 0, 1))


def frond_atlas(size=512):
    """Four vertical bands (u): young, mid, old, dry. v runs base (0) to tip (1). Fine veins along v."""
    rng = np.random.default_rng(3)
    u = np.linspace(0, 1, size, endpoint=False)[None, :]
    v = np.linspace(0, 1, size, endpoint=False)[:, None]
    tones = [  # base, body, tip
        ((0.50, 0.55, 0.26), (0.36, 0.47, 0.17), (0.40, 0.50, 0.20)),
        ((0.42, 0.45, 0.20), (0.22, 0.34, 0.11), (0.24, 0.33, 0.12)),
        ((0.38, 0.38, 0.18), (0.17, 0.26, 0.09), (0.36, 0.32, 0.15)),
        ((0.50, 0.40, 0.25), (0.46, 0.35, 0.21), (0.38, 0.28, 0.17)),
    ]
    band = np.minimum((u * 4).astype(int), 3)
    col = np.zeros((size, size, 3), np.float32)
    for b, (c0, c1, c2) in enumerate(tones):
        c0, c1, c2 = (np.array(c, np.float32) for c in (c0, c1, c2))
        t = v[..., None]
        grad = np.where(t < 0.25, c0 + (c1 - c0) * (t / 0.25), c1 + (c2 - c1) * ((t - 0.25) / 0.75) ** 2)
        col = np.where((band == b)[..., None], grad, col)
    veins = 0.5 + 0.5 * np.cos(u * 2 * np.pi * 96)  # fine parallel veins
    mottle = _noise(rng, (size, size), (1, 6))
    col *= (0.86 + 0.10 * veins[..., None]) * (0.92 + 0.14 * mottle[..., None])
    return _save_png("palm_frond_atlas", col)


# ---------------------------------------------------------------------------
# Materials


def _img_mat(name, img, normal=None, rough=0.7, spec=0.25, translucent=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if translucent and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = translucent
    if normal:
        nt_img = nt.nodes.new("ShaderNodeTexImage")
        nt_img.image = normal
        normal.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 1.2
        nt.links.new(nt_img.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.use_backface_culling = False
    return mat


# ---------------------------------------------------------------------------
# Geometry


def trunk_axis(spec, t):
    """Centre line: gentle lean that grows with height, optional S."""
    H = spec["H"]
    x = spec["lean"] * t ** 1.8 + spec["s"] * math.sin(math.pi * t) * 1.5
    return Vector((x, 0.0, H * t))


def trunk_radius(spec, z):
    H = spec["H"]
    return spec["rt"] + (spec["rb"] - spec["rt"]) * (1 - z / H) + 0.9 * spec["rb"] * math.exp(-z / 1.3)


def build_trunk(spec, sides=12):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new()
    H = spec["H"]
    zs = [0, 0.3, 0.7, 1.2, 1.9, 2.8, 4.0]
    z = 5.4
    while z < H:
        zs.append(z)
        z += 1.4
    zs.append(H)
    rings = []
    for i, z in enumerate(zs):
        t = z / H
        c = trunk_axis(spec, t)
        r = trunk_radius(spec, z) * (1.035 if i % 2 and z > 4 else 1.0)  # leaf-scar ridges
        rings.append([bm.verts.new(c + Vector((r * math.cos(2 * math.pi * k / sides), r * math.sin(2 * math.pi * k / sides), 0))) for k in range(sides)])
    for i in range(len(rings) - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
            for lp, (kk, ii) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                lp[uv].uv = (3.0 * kk / sides, zs[ii])  # 3 tiles round, 1 tile per stud
    bm.faces.new(list(reversed(rings[0])))
    return bm


def _frame(F, outward):
    """Blade frame: y = forward, z = blade normal (as close to up as the frond allows), x = y cross z."""
    F = F.normalized()
    up = Vector((0, 0, 1)).lerp(outward, max(0.0, F.z) ** 2)
    N = (up - F * up.dot(F)).normalized()
    S = F.cross(N).normalized()
    return Matrix((S, F, N)).transposed()


def build_frond(bm, uv, rng, A, azim, elev, layer, scale):
    n, R, Lp, spread, fold, droop, tipd, band = layer
    R, Lp = R * scale * rng.uniform(0.88, 1.1), Lp * scale * rng.uniform(0.85, 1.1)
    spread = math.radians(spread * rng.uniform(0.9, 1.08))
    u0 = band * 0.25 + 0.01
    d = Vector((math.cos(azim) * math.cos(elev), math.sin(azim) * math.cos(elev), math.sin(elev)))
    outward = Vector((math.cos(azim), math.sin(azim), 0))
    sag = Lp * (0.10 + 0.25 * max(0.0, math.cos(elev)))

    # petiole: thin tapered 4-sided stalk with a gravity sag
    pts = [A + d * (Lp * s) - Vector((0, 0, sag * s * s)) for s in (0, 0.33, 0.66, 1.0)]
    prev = None
    for i, p in enumerate(pts):
        tng = (pts[min(i + 1, 3)] - pts[max(i - 1, 0)]).normalized()
        side = tng.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
        upv = side.cross(tng).normalized()
        w = 0.16 - 0.07 * i / 3
        ring = [bm.verts.new(p + side * (w * cx) + upv * (w * 0.6 * cy)) for cx, cy in ((1, 0), (0, 1), (-1, 0), (0, -1))]
        if prev:
            for k in range(4):
                f = bm.faces.new((prev[k], prev[(k + 1) % 4], ring[(k + 1) % 4], ring[k]))
                for lp in f.loops:
                    lp[uv].uv = (u0 + 0.02 * k, 0.02)
        prev = ring
    B = pts[-1]
    F = (pts[-1] - pts[-2]).normalized()
    F = (F - Vector((0, 0, 0.12 * max(0.0, math.cos(elev))))).normalized()  # blade tips over at the hastula
    M = _frame(F, outward)
    roll = rng.uniform(-0.25, 0.25)
    M = M @ Matrix.Rotation(roll, 3, "Y")
    split = rng.uniform(0.40, 0.50)  # deep split: long free segment tips, as in the reference
    fold *= rng.uniform(0.6, 1.3)
    tipd *= rng.uniform(0.75, 1.3)

    def P(r, phi, ridge, extra=0.0):
        rr = r / R
        x, y = r * math.sin(phi), r * math.cos(phi)
        z = (fold * R * rr if ridge else 0.0) * min(1.0, rr / 0.2)  # pleat grows from the base
        z += 0.10 * R * abs(phi) / spread * rr  # costapalmate cup
        z -= droop * R * rr * rr
        tip = max(0.0, rr - split)
        z -= tipd * R * (tip * tip) * (0.8 + 0.5 * abs(math.sin(phi))) * 2.0 + extra  # only the free tips hang
        return B + M @ Vector((x, y, z))

    lines = 2 * n + 1
    phis = [-spread + spread * 2 * j / (lines - 1) for j in range(lines)]
    centre = bm.verts.new(B)
    rows = []
    for r in (0.28 * R, split * R):
        rows.append([bm.verts.new(P(r, phi, j % 2 == 1)) for j, phi in enumerate(phis)])

    def face(vs, uvs):
        f = bm.faces.new(vs)
        for lp, (a, b) in zip(f.loops, uvs):
            lp[uv].uv = (u0 + 0.23 * a, b)

    for j in range(lines - 1):
        face((centre, rows[0][j], rows[0][j + 1]), ((0.5, 0.0), (j / (lines - 1), 0.28), ((j + 1) / (lines - 1), 0.28)))
        face((rows[0][j], rows[1][j], rows[1][j + 1], rows[0][j + 1]),
             ((j / (lines - 1), 0.28), (j / (lines - 1), split), ((j + 1) / (lines - 1), split), ((j + 1) / (lines - 1), 0.28)))
    # free, drooping segment tips beyond the split
    for k in range(n):
        jl, jc, jr = 2 * k, 2 * k + 1, 2 * k + 2
        L2, C2, R2 = rows[1][jl], rows[1][jc], rows[1][jr]
        r3 = R * (split + (1 - split) * 0.45)
        narrow = 0.55
        L3 = bm.verts.new(P(r3, phis[jc] + (phis[jl] - phis[jc]) * narrow, False))
        C3 = bm.verts.new(P(r3, phis[jc], True))
        R3 = bm.verts.new(P(r3, phis[jc] + (phis[jr] - phis[jc]) * narrow, False))
        T = bm.verts.new(P(R * rng.uniform(0.92, 1.08), phis[jc] + rng.uniform(-0.03, 0.03), False, rng.uniform(0, 0.25)))
        ul, uc, ur = jl / (lines - 1), jc / (lines - 1), jr / (lines - 1)
        v3 = split + (1 - split) * 0.45
        face((L2, L3, C3, C2), ((ul, split), (ul, v3), (uc, v3), (uc, split)))
        face((C2, C3, R3, R2), ((uc, split), (uc, v3), (ur, v3), (ur, split)))
        face((L3, T, C3), ((ul, v3), (uc, 0.99), (uc, v3)))
        face((C3, T, R3), ((uc, v3), (uc, 0.99), (ur, v3)))


def build_crown(spec):
    rng = random.Random(spec["seed"])
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new()
    H = spec["H"]
    top = trunk_axis(spec, 1.0)
    rt = trunk_radius(spec, H)
    # boot: fibrous swelling where old leaf bases wrap the trunk top (dry band of the atlas)
    prof = [(rt * 1.0, -0.4), (rt * 1.35, 0.6), (rt * 1.45, 1.4), (rt * 1.2, 2.1), (rt * 0.7, 2.6)]
    sides = 12
    rings = [[bm.verts.new(top + Vector((r * math.cos(2 * math.pi * k / sides), r * math.sin(2 * math.pi * k / sides), dz))) for k in range(sides)] for r, dz in prof]
    for i in range(len(rings) - 1):
        for k in range(sides):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))
            for lp, (a, b) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                lp[uv].uv = (0.76 + 0.22 * a / sides, 0.05 + 0.12 * b)
    f = bm.faces.new(rings[-1])
    for lp in f.loops:
        lp[uv].uv = (0.86, 0.1)
    # old petiole stubs criss-crossing the boot
    for i in range(14):
        a = 2 * math.pi * i / 14 + rng.uniform(-0.2, 0.2)
        z = rng.uniform(0.1, 1.6)
        base = top + Vector((rt * 1.3 * math.cos(a), rt * 1.3 * math.sin(a), z))
        tipv = base + Vector((math.cos(a) * 0.9, math.sin(a) * 0.9, rng.uniform(-0.2, 0.6)))
        side = Vector((-math.sin(a), math.cos(a), 0)) * 0.22
        vs = [bm.verts.new(p) for p in (base - side, base + side, tipv + side * 0.5, tipv - side * 0.5)]
        f = bm.faces.new(vs)
        for lp, (a_, b_) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            lp[uv].uv = (0.78 + 0.1 * a_, 0.05 + 0.1 * b_)
    # fronds, layer by layer, golden-angle azimuths so no two layers line up
    golden = math.pi * (3 - math.sqrt(5))
    az = rng.uniform(0, 6.28)
    count = 0
    for name, (cnt, (e0, e1), *rest) in LAYERS.items():
        n_f = max(3, round(cnt * spec["fronds"]))
        for i in range(n_f):
            az += golden + rng.uniform(-0.25, 0.25)
            elev = math.radians(rng.uniform(e0, e1))
            A = top + Vector((0.5 * math.cos(az), 0.5 * math.sin(az), 2.2 + rng.uniform(-0.3, 0.3) - {"old": 0.5, "dry": 1.6}.get(name, 0)))  # dry skirt hangs below the green
            build_frond(bm, uv, rng, A, az, elev, rest, spec["crown"])
            count += 1
    return bm, count


def _object(name, bm, mat, coll):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    ob = bpy.data.objects.new(name, me)
    me.materials.append(mat)
    coll.objects.link(ob)
    return ob


def scene():
    sc = bpy.data.scenes.get(SCENE) or bpy.data.scenes.new(SCENE)
    wm = bpy.context.window_manager
    if wm and wm.windows and wm.windows[0].scene != sc:
        wm.windows[0].scene = sc
    return sc


def build(name, x=0.0):
    spec = SPECS[name]
    sc = scene()
    coll = bpy.data.collections.get(f"Palm_{name}") or bpy.data.collections.new(f"Palm_{name}")
    if coll.name not in sc.collection.children:
        sc.collection.children.link(coll)
    bark_c, bark_n = bark_maps()
    atlas = frond_atlas()
    m_bark = _img_mat("Palm_Bark", bark_c, bark_n, rough=0.85, spec=0.15)
    m_frond = _img_mat("Palm_Frond", atlas, rough=0.6, spec=0.3, translucent=0.0)
    trunk = _object(f"Palm_{name}_Trunk", build_trunk(spec), m_bark, coll)
    bm, n_fronds = build_crown(spec)
    crown = _object(f"Palm_{name}_Crown", bm, m_frond, coll)
    for ob in (trunk, crown):
        ob.location.x = x
    tris = {ob.name: sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in (trunk, crown)}
    return {"fronds": n_fronds, "tris": tris}


# ---------------------------------------------------------------------------
# Review renders


def studio():
    sc = scene()
    coll = bpy.data.collections.get("Palm_Studio") or bpy.data.collections.new("Palm_Studio")
    if coll.name not in sc.collection.children:
        sc.collection.children.link(coll)
    if not coll.objects:
        me = bpy.data.meshes.new("Palm_Ground")
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=300)
        bm.to_mesh(me)
        bm.free()
        g = bpy.data.objects.new("Palm_Ground", me)
        m = bpy.data.materials.new("Palm_GroundMat")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.62, 0.59, 0.54, 1)
        me.materials.append(m)
        coll.objects.link(g)
        sun = bpy.data.objects.new("Palm_Sun", bpy.data.lights.new("Palm_Sun", "SUN"))
        sun.data.energy, sun.data.angle = 4.5, math.radians(1.5)
        sun.rotation_euler = (math.radians(48), 0, math.radians(35))
        coll.objects.link(sun)
        cam = bpy.data.objects.new("Palm_Cam", bpy.data.cameras.new("Palm_Cam"))
        cam.data.clip_end = 2000
        coll.objects.link(cam)
        w = bpy.data.worlds.new("Palm_Sky")
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.50, 0.66, 0.92, 1)
        w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
        sc.world = w
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 32
    try:
        sc.view_settings.view_transform = "AgX"
    except TypeError:
        pass
    return sc


def render(path, loc, target, lens=35, res=(640, 640)):
    sc = studio()
    cam = bpy.data.objects["Palm_Cam"]
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=sc.name)
    return path


if __name__ == "palm_live":
    result = {n: build(n) for n in globals().get("BUILD", ["hollywood"])}
