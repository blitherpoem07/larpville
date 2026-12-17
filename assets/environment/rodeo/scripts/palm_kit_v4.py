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
    """Grey-brown fibrous bark with irregular leaf scars. 1 tile = 1 stud tall, 3 tiles round; tiles in u and v."""
    rng = np.random.default_rng(7)
    u = np.linspace(0, 1, size, endpoint=False)[None, :]
    v = np.linspace(0, 1, size, endpoint=False)[:, None]
    wob = _noise(rng, (size, size), (24, 24))  # scar lines wander gently, differently on every ring
    phase = v * 3 + 0.22 * wob
    f = phase % 1.0
    scar_w = 0.010 + 0.025 * _noise(rng, (size, size), (4, 10))  # scar thickness varies
    scar = np.exp(-((f - 0.12) ** 2) / scar_w)
    lip = np.exp(-((f - 0.20) ** 2) / 0.004) * 0.5  # raised lip above each scar
    fibre = _noise(rng, (size, size), (3, 0))
    cross = _noise(rng, (size, size), (0, 2))
    blot = _noise(rng, (size, size), (14, 14))
    height = 0.45 * (1 - f) * 0.6 + 0.35 * fibre + 0.10 * cross + lip - 0.45 * scar + 0.25 * blot
    base = np.array([0.50, 0.44, 0.36], np.float32)
    col = base * (0.55 + 0.6 * height[..., None])
    col *= 0.85 + 0.25 * blot[..., None]  # weathering patches
    beige = np.array([0.60, 0.53, 0.42], np.float32)
    col = col * (1 - 0.5 * blot[..., None]) + beige * 0.5 * blot[..., None] * (0.6 + 0.6 * height[..., None])
    col += np.array([0.04, 0.025, 0.0], np.float32) * (fibre[..., None] - 0.5)
    gy, gx = np.gradient(height)
    nrm = np.dstack([0.5 - gx * 5, 0.5 - gy * 5, np.ones_like(height)])  # tangent-space, blue up
    _save_png("palm_bark_roughness", np.repeat((0.78 + 0.18 * (1 - height)).clip(0, 1)[..., None], 3, 2))
    return _save_png("palm_bark_color", col), _save_png("palm_bark_normal", np.clip(nrm, 0, 1))


BANDS = 8  # frond atlas columns: 0-1 young, 2-4 healthy, 5 old, 6-7 dry
TONES = [  # (base near hastula, body, tip)
    ((0.73, 0.78, 0.38), (0.57, 0.66, 0.26), (0.61, 0.68, 0.28)),  # young yellow-green
    ((0.61, 0.66, 0.31), (0.45, 0.55, 0.21), (0.50, 0.57, 0.22)),  # light olive
    ((0.52, 0.57, 0.26), (0.31, 0.45, 0.15), (0.33, 0.44, 0.15)),  # mid green
    ((0.47, 0.52, 0.24), (0.21, 0.35, 0.12), (0.25, 0.35, 0.12)),  # deep green
    ((0.52, 0.53, 0.26), (0.32, 0.38, 0.15), (0.39, 0.40, 0.18)),  # olive deep
    ((0.52, 0.50, 0.26), (0.35, 0.37, 0.17), (0.59, 0.52, 0.26)),  # old, yellowing tips
    ((0.58, 0.48, 0.31), (0.55, 0.45, 0.29), (0.47, 0.37, 0.23)),  # dry tan
    ((0.46, 0.36, 0.23), (0.42, 0.32, 0.20), (0.34, 0.26, 0.16)),  # dry brown
]


def frond_atlas(size=512):
    """BANDS vertical bands (u). v runs hastula (0) to tip (1). Radial veins along v, mottling, fold shading."""
    rng = np.random.default_rng(3)
    u = np.linspace(0, 1, size, endpoint=False)[None, :]
    v = np.linspace(0, 1, size, endpoint=False)[:, None]
    band = np.minimum((u * BANDS).astype(int), BANDS - 1)
    col = np.zeros((size, size, 3), np.float32)
    t = v[..., None]
    for b, (c0, c1, c2) in enumerate(TONES):
        c0, c1, c2 = (np.array(c, np.float32) for c in (c0, c1, c2))
        grad = np.where(t < 0.2, c0 + (c1 - c0) * (t / 0.2), c1 + (c2 - c1) * np.clip((t - 0.2) / 0.8, 0, 1) ** 1.5)
        col = np.where((band == b)[..., None], grad, col)
    veins = 0.5 + 0.5 * np.cos(u * 2 * np.pi * BANDS * 28)
    mottle = _noise(rng, (size, size), (2, 5))
    streak = _noise(rng, (size, size), (12, 1))  # long tonal streaks along segments
    col *= (0.90 + 0.07 * veins[..., None]) * (0.88 + 0.16 * mottle[..., None]) * (0.92 + 0.12 * streak[..., None])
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
    """Centre line: lean growing with height, optional S, and a small irregular wander."""
    H, sd = spec["H"], spec["seed"]
    x = spec["lean"] * t ** 1.8 + spec["s"] * math.sin(math.pi * t) * 1.5 + 0.25 * math.sin(t * 7.0 + sd)
    y = 0.20 * math.sin(t * 5.0 + sd * 1.7)
    return Vector((x, y, H * t))


def trunk_radius(spec, z):
    H, sd = spec["H"], spec["seed"]
    r = spec["rt"] + (spec["rb"] - spec["rt"]) * (1 - z / H) + 0.9 * spec["rb"] * math.exp(-z / 1.3)
    return r * (1 + 0.035 * math.sin(z * 0.31 + sd) + 0.02 * math.sin(z * 1.13 + 2 * sd))


def build_trunk(spec, sides=14):
    rng = random.Random(spec["seed"] + 1)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new()
    H = spec["H"]
    zs = [0, 0.3, 0.7, 1.2, 1.9, 2.8, 4.0]
    z = 5.4
    while z < H:
        zs.append(z)
        z += rng.uniform(1.6, 2.6)  # rings now live in the texture; geometry only carries the bends
    zs.append(H)
    rings = []
    for z in zs:
        c = trunk_axis(spec, z / H)
        r = trunk_radius(spec, z)
        rings.append([bm.verts.new(c + Vector((r * math.cos(2 * math.pi * k / sides), r * math.sin(2 * math.pi * k / sides), 0))) for k in range(sides)])
    for i in range(len(rings) - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
            for lp, (kk, ii) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                lp[uv].uv = (2.0 * kk / sides, zs[ii] / 2.0)  # 1 tile = 2 studs: scars about 1.5 per stud
    bm.faces.new(list(reversed(rings[0])))
    return bm


def _frame(F, outward):
    """Blade frame: y = forward, z = blade normal (as close to up as the frond allows), x = y cross z."""
    F = F.normalized()
    up = Vector((0, 0, 1)).lerp(outward, max(0.0, F.z) ** 2)
    N = up - F * up.dot(F)
    N = N.normalized() if N.length > 1e-3 else outward
    S = F.cross(N).normalized()
    return Matrix((S, F, N)).transposed()


def build_frond(bm, uv, rng, A, azim, elev, p):
    """One Washingtonia leaf: petiole, a broad continuous pleated fan to about half its radius,
    then separate ribbon segments that keep their width, taper to a point, twist and hang.
    p: n (segments), R (blade radius), Lp (petiole), spread (half angle, deg), fold, droop, tipd, band."""
    n, R, Lp = p["n"], p["R"], p["Lp"]
    spread = math.radians(p["spread"])
    bw = 1.0 / BANDS
    u0 = p["band"] * bw
    d = Vector((math.cos(azim) * math.cos(elev), math.sin(azim) * math.cos(elev), math.sin(elev)))
    outward = Vector((math.cos(azim), math.sin(azim), 0))
    sag = Lp * (0.08 + 0.22 * max(0.0, math.cos(elev)))

    # petiole: tapered 4-sided stalk with a gravity sag
    pts = [A + d * (Lp * s) - Vector((0, 0, sag * s * s)) for s in (0, 0.33, 0.66, 1.0)]
    prev = None
    for i, q in enumerate(pts):
        tng = (pts[min(i + 1, 3)] - pts[max(i - 1, 0)]).normalized()
        side = tng.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
        upv = side.cross(tng).normalized()
        w = 0.17 - 0.07 * i / 3
        ring = [bm.verts.new(q + side * (w * cx) + upv * (w * 0.6 * cy)) for cx, cy in ((1, 0), (0, 1), (-1, 0), (0, -1))]
        if prev:
            for k in range(4):
                f = bm.faces.new((prev[k], prev[(k + 1) % 4], ring[(k + 1) % 4], ring[k]))
                for lp in f.loops:
                    lp[uv].uv = (u0 + bw * 0.5, 0.03)
        prev = ring
    B = pts[-1]
    F = (pts[-1] - pts[-2]).normalized()
    F = (F - Vector((0, 0, 0.12 * max(0.0, math.cos(elev))))).normalized()
    M = _frame(F, outward) @ Matrix.Rotation(rng.uniform(-0.3, 0.3), 3, "Y")
    split = rng.uniform(0.50, 0.60)
    fold, droop, tipd = p["fold"] * rng.uniform(0.7, 1.3), p["droop"], p["tipd"] * rng.uniform(0.8, 1.25)
    hw = spread / n

    def P(r, phi, lift):
        rr = r / R
        x, y = r * math.sin(phi), r * math.cos(phi)
        z = lift
        z += 0.12 * R * (abs(phi) / spread) ** 1.5 * rr  # costapalmate cup: sides rise a little
        z -= droop * R * rr * rr
        return B + M @ Vector((x, y, z))

    def uvp(r, phi):
        return (u0 + bw * (0.04 + 0.92 * (phi + spread) / (2 * spread)), min(0.99, r / R))

    def face(vs, uvs):
        f = bm.faces.new(vs)
        for lp, a in zip(f.loops, uvs):
            lp[uv].uv = a

    # fan body: valleys on segment edges, ridges on segment centres, pleat depth grows from the hastula
    lines = 2 * n + 1
    phis = [-spread + spread * 2 * j / (lines - 1) for j in range(lines)]
    jit = [rng.uniform(-0.15, 0.15) * hw for _ in phis]
    jit[0] = jit[-1] = 0.0
    body_r = [0.14 * R, 0.33 * R, split * R]
    centre = bm.verts.new(B)
    rows = []
    for r in body_r:
        k = min(1.0, r / (0.35 * R))
        rows.append([P(r, phi + jit[j], (fold * r * k if j % 2 else 0.0)) for j, phi in enumerate(phis)])
    vrows = [[bm.verts.new(q) for q in row] for row in rows]
    for j in range(lines - 1):
        a, b = phis[j] + jit[j], phis[j + 1] + jit[j + 1]
        face((centre, vrows[0][j], vrows[0][j + 1]), ((u0 + bw * 0.5, 0.0), uvp(body_r[0], a), uvp(body_r[0], b)))
        for i in range(2):
            face((vrows[i][j], vrows[i + 1][j], vrows[i + 1][j + 1], vrows[i][j + 1]),
                 (uvp(body_r[i], a), uvp(body_r[i + 1], a), uvp(body_r[i + 1], b), uvp(body_r[i], b)))

    # free segments: ribbons of near-full width that taper late, twist, bend sideways and hang
    for k in range(n):
        jc = 2 * k + 1
        pc = phis[jc] + jit[jc]
        Lr = R * rng.uniform(0.9, 1.4) - split * R  # long free ribbons, uneven
        bend = rng.uniform(-1.2, 1.2) * hw
        twist = rng.uniform(-1.1, 1.1)
        wk = rng.uniform(0.42, 0.62)
        hang = tipd * R * (0.7 + 0.6 * (abs(pc) / spread) ** 2)  # side segments hang more
        rs = split * R
        prevL, prevC, prevR = vrows[2][jc - 1], vrows[2][jc], vrows[2][jc + 1]
        pl, pcv, pr = (rs, phis[jc - 1] + jit[jc - 1]), (rs, pc), (rs, phis[jc + 1] + jit[jc + 1])
        for s in (0.38, 0.72):
            r = rs + Lr * s
            ph = pc + bend * s * s
            w = hw * wk * (1 - s ** 2.4) * rs / r  # thin ribbon, varied width  # keeps its stud width, narrows near the tip
            lift = fold * rs * (0.6 - 0.4 * s)  # crease fades along the ribbon
            hz = -hang * s * s
            tw = twist * w * r * s
            Lv = bm.verts.new(P(r, ph - w, hz - tw))
            Cv = bm.verts.new(P(r, ph, hz + lift))
            Rv = bm.verts.new(P(r, ph + w, hz + tw))
            face((prevL, Lv, Cv, prevC), (uvp(*pl), uvp(r, ph - w), uvp(r, ph), uvp(*pcv)))
            face((prevC, Cv, Rv, prevR), (uvp(*pcv), uvp(r, ph), uvp(r, ph + w), uvp(*pr)))
            prevL, prevC, prevR = Lv, Cv, Rv
            pl, pcv, pr = (r, ph - w), (r, ph), (r, ph + w)
        r = rs + Lr
        T = bm.verts.new(P(r, pc + bend, -hang))
        face((prevL, T, prevC), (uvp(*pl), uvp(r, pc), uvp(*pcv)))
        face((prevC, T, prevR), (uvp(*pcv), uvp(r, pc), uvp(*pr)))


def frond_params(age, rng, scale):
    """Continuous maturity 0 (spear, upright) to 1 (dead, hanging). Returns elevation (rad) and blade params."""
    if age < 0.15:
        band, elev = rng.choice((0, 0, 1)), rng.uniform(68, 86)
    elif age < 0.72:
        band, elev = rng.choice((1, 1, 2, 2, 3, 4)), 62 - 80 * ((age - 0.15) / 0.57) ** 1.3 + rng.uniform(-12, 12)
    elif age < 0.86:
        band, elev = rng.choice((4, 5)), rng.uniform(-50, -28)
    else:
        band, elev = rng.choice((6, 7)), rng.uniform(-82, -66)
    young = age < 0.15
    dry = age >= 0.86
    size = (0.65 if young else 0.8 if dry else 1.0) * scale * rng.uniform(0.85, 1.12)
    return math.radians(elev), {
        "n": 14 if (young or dry) else 21,
        "R": 5.6 * size,
        "Lp": (2.4 if young else 1.8 if dry else 3.6 - 1.6 * max(0.0, age - 0.5)) * size,
        "spread": (45 if young else 50 if dry else 95) * rng.uniform(0.9, 1.08),
        "fold": 0.10 if not dry else 0.05,
        "droop": 0.05 if not dry else 0.12,
        "tipd": 0.08 if young else 0.5 if dry else 0.20 + 0.2 * age,
        "band": band,
    }


def build_crown(spec):
    """Two meshes (each under 10k tris): upper (young + healthy) and lower (old + dry)."""
    rng = random.Random(spec["seed"])
    H = spec["H"]
    top = trunk_axis(spec, 1.0)
    rt = trunk_radius(spec, H)
    out = []
    for _ in range(2):
        bm = bmesh.new()
        out.append((bm, bm.loops.layers.uv.new()))
    bm, uv = out[1]
    # small boot where old leaf bases wrap the trunk top (kept tight so little brown shows)
    prof = [(rt * 1.0, -0.4), (rt * 1.15, 0.5), (rt * 1.2, 1.3), (rt * 1.0, 2.0), (rt * 0.55, 2.5)]
    sides = 12
    rings = [[bm.verts.new(top + Vector((r * math.cos(2 * math.pi * k / sides), r * math.sin(2 * math.pi * k / sides), dz))) for k in range(sides)] for r, dz in prof]
    for i in range(len(rings) - 1):
        for k in range(sides):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))
            for lp, (a, b) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                lp[uv].uv = ((6 + 0.9 * a / sides) / BANDS, 0.05 + 0.1 * b)
    f = bm.faces.new(rings[-1])
    for lp in f.loops:
        lp[uv].uv = (6.5 / BANDS, 0.1)
    # fronds on a golden-angle spiral; maturity rises down the crown shaft, with jitter so no clean rings
    golden = math.pi * (3 - math.sqrt(5))
    total = round(44 * spec["fronds"])
    az = rng.uniform(0, 6.28)
    counts = [0, 0]
    for i in range(total):
        age = min(0.999, max(0.0, i / (total - 1) + rng.uniform(-0.06, 0.06)))
        az += golden + rng.uniform(-0.3, 0.3)
        elev, p = frond_params(age, rng, spec["crown"])
        rad = 0.35 + 0.5 * age
        A = top + Vector((rad * math.cos(az), rad * math.sin(az), 2.6 - 3.2 * age + rng.uniform(-0.6, 0.6)))  # staggered attachments
        part = 0 if age < 0.53 else 1  # balances the two MeshParts under 10k each
        build_frond(out[part][0], out[part][1], rng, A, az, elev, p)
        counts[part] += 1
    return [b for b, _ in out], counts


def frond_test():
    """One healthy frond alone, for checking against the reference sheet before building a crown."""
    sc = scene()
    coll = bpy.data.collections.get("Palm_FrondTest") or bpy.data.collections.new("Palm_FrondTest")
    if coll.name not in sc.collection.children:
        sc.collection.children.link(coll)
    rng = random.Random(5)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new()
    p = frond_params(0.35, rng, 1.0)[1]
    p["band"] = 2
    build_frond(bm, uv, rng, Vector((0, 0, 8)), math.pi / 2, math.radians(18), p)
    m = _img_mat("Palm_Frond", frond_atlas(), rough=0.6, spec=0.3)
    ob = _object("Palm_FrondTest", bm, m, coll)
    return sum(len(f.vertices) - 2 for f in ob.data.polygons)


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
    m_bark = _img_mat("Palm_Bark", bark_c, bark_n, rough=0.85, spec=0.15)
    m_frond = _img_mat("Palm_Frond", frond_atlas(), rough=0.6, spec=0.3)
    obs = [_object(f"Palm_{name}_Trunk", build_trunk(spec), m_bark, coll)]
    (upper, lower), counts = build_crown(spec)
    obs.append(_object(f"Palm_{name}_Crown", upper, m_frond, coll))
    obs.append(_object(f"Palm_{name}_CrownLower", lower, m_frond, coll))
    for ob in obs:
        ob.location.x = x
    tris = {ob.name: sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in obs}
    assert all(t < 10000 for t in tris.values()), tris  # roblox-3d-model budget per MeshPart
    return {"fronds": counts, "tris": tris}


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
