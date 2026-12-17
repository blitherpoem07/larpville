# Velmont Sovereign 600: original executive luxury SUV for MAYBACHS BOUNCING.
#
# Original geometry generated from code. No external models, textures or logos.
# The Velmont name and emblem are fictional and have not been legally cleared.
#
# Method: the body is an analytic surface. Side silhouette curves (bottom, rocker,
# shoulder, belt, roof) and plan-width curves drive a 14-point cross-section, which
# is spline-sampled to 23 rows and lofted over ~70 stations. Ends are rounded in
# plan and elevation and closed with planar strips. Every face carries a "region"
# attribute (hood, doors, bumpers, tailgate) so panels split along real seams.
#
# Units: metres while modelling (+X forward, +Y left, +Z up, ground z = 0).
# Export scales to studs (see EXPORT_STUDS_PER_M).
#
# Live (Blender MCP):  exec(open(PATH).read(), {"__name__": "s600_live", "STAGES": ["body"]})
# Headless:            blender -b --factory-startup --python sovereign600.py -- --stages all
import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

SCENE = "Sovereign600"
COLL = "Sovereign600"
EXPORT_STUDS_PER_M = 3.4  # ~17.9 studs long, ~6.3 studs tall: R15 avatars fit inside

# Design targets (fictional): 5.25 L x 2.03 W x 1.85 H, wheelbase 3.15, wheel 0.82
XF, XR = 2.555, -2.695
AXF, AXR = 1.575, -1.575
WHEEL_R = 0.41
TRACK = 0.865
ARCH_R = 0.475

ROWS = 23  # samples per half cross-section
# control segment sample counts -> row index of each control point
SEG_COUNTS = [2, 1, 1, 2, 2, 2, 1, 1, 1, 4, 1, 2, 2]
CREASE_CTRL = [0, 3, 6, 8, 11, 13]  # spline pieces break here (sharp lines)
CTRL_ROW = [0]
for _n in SEG_COUNTS:
    CTRL_ROW.append(CTRL_ROW[-1] + _n)
R_ROCKER, R_SHOULDER, R_BELT, R_GLASS0, R_GLASS1, R_ROOFEDGE = 4, 10, 12, 13, 17, 18
SHARP_ROWS = {R_ROCKER, R_SHOULDER, R_BELT, R_ROOFEDGE}

# Regions (face attribute "region")
MAIN, HOOD, FBUMPER, RBUMPER, TAILGATE, DOOR_FL, DOOR_FR, DOOR_RL, DOOR_RR = range(9)
REGION_NAMES = ["Body_Main", "Hood", "FrontBumper", "RearBumper", "Tailgate", "Door_FL", "Door_FR", "Door_RL", "Door_RR"]

# Panel layout along X
X_COWL = 1.18
DOOR_F = (0.03, 1.06)
DOOR_R = (-1.08, 0.03)
X_FBUMP, X_RBUMP = 2.06, -2.06
WINDOWS = {"F": (0.11, 1.09), "R": (-1.00, -0.05), "Q": (-2.22, -1.14)}
# (rear edge bottom, rear edge top, front edge bottom, front edge top): A and D pillars lean
WINDOW_SHAPE = {"F": (0.13, 0.13, 1.05, 0.66), "R": (-0.98, -0.98, -0.07, -0.07), "Q": (-2.20, -1.93, -1.16, -1.16)}
BLACK_GREENHOUSE = (-2.22, 1.10)  # glass band + B/C pillars in gloss black
WINDSHIELD = (0.27, 1.15)

# Body material slots
M_SILVER, M_OBSIDIAN, M_CHROME, M_TRIM = range(4)


# ---------------------------------------------------------------------------
# Curves


class Curve:
    """Monotone cubic (Fritsch-Carlson) through (x, value) keys: smooth, no overshoot."""

    def __init__(self, keys):
        keys = sorted(keys)
        self.x = [k[0] for k in keys]
        self.y = [k[1] for k in keys]
        n = len(keys)
        d = [(self.y[i + 1] - self.y[i]) / (self.x[i + 1] - self.x[i]) for i in range(n - 1)]
        m = [d[0]] + [0.0] * (n - 2) + [d[-1]]
        for i in range(1, n - 1):
            m[i] = 0.0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2
        for i in range(n - 1):
            if d[i] == 0:
                m[i] = m[i + 1] = 0.0
                continue
            a, b = m[i] / d[i], m[i + 1] / d[i]
            s = a * a + b * b
            if s > 9:
                t = 3 / math.sqrt(s)
                m[i], m[i + 1] = t * a * d[i], t * b * d[i]
        self.m = m

    def __call__(self, x):
        xs = self.x
        if x <= xs[0]:
            return self.y[0]
        if x >= xs[-1]:
            return self.y[-1]
        i = 0
        while xs[i + 1] < x:
            i += 1
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        t2, t3 = t * t, t * t * t
        return (
            (2 * t3 - 3 * t2 + 1) * self.y[i]
            + (t3 - 2 * t2 + t) * h * self.m[i]
            + (-2 * t3 + 3 * t2) * self.y[i + 1]
            + (t3 - t2) * h * self.m[i + 1]
        )


Z_BOT = Curve([(XR, 0.36), (-2.45, 0.27), (-2.05, 0.20), (2.0, 0.20), (2.33, 0.24), (XF, 0.29)])
Z_ROCK = Curve([(XR, 0.44), (-2.3, 0.38), (-2.0, 0.36), (2.0, 0.36), (2.3, 0.36), (XF, 0.37)])
Z_SHOULDER = Curve([(XR, 1.00), (-2.2, 1.005), (0.0, 0.975), (1.9, 0.94), (XF, 0.91)])
Z_BELT = Curve([(XR, 1.10), (-2.35, 1.13), (-1.4, 1.13), (0.4, 1.105), (1.15, 1.085), (2.0, 1.04), (XF, 0.985)])
Z_TOP = Curve(
    [
        (XR, 1.64),
        (-2.45, 1.77),
        (-2.2, 1.815),
        (-1.2, 1.84),
        (0.0, 1.85),
        (0.25, 1.80),
        (0.55, 1.63),
        (0.95, 1.32),
        (1.16, 1.115),
        (1.6, 1.075),
        (2.2, 1.035),
        (XF, 1.00),
    ]
)
W_MAX = Curve(
    [
        (XR, 0.975),
        (-2.3, 0.99),
        (AXR - 0.45, 0.995),
        (AXR, 1.012),
        (AXR + 0.45, 0.995),
        (0.0, 0.99),
        (AXF - 0.45, 0.995),
        (AXF, 1.012),
        (AXF + 0.4, 0.995),
        (XF, 0.975),
    ]
)
W_ROOF = Curve([(XR, 0.70), (-2.3, 0.75), (-1.0, 0.765), (0.3, 0.77), (1.2, 0.80), (XF, 0.80)])
# Fascia lean: where the end faces sit, by height (bumper proud, grille/hood edge set back)
X_FRONT_AT_Z = Curve([(0.20, 2.47), (0.42, 2.555), (0.65, 2.555), (0.95, 2.51), (1.00, 2.46)])
X_REAR_AT_Z = Curve([(0.30, -2.63), (0.55, -2.695), (1.10, -2.67), (1.70, -2.42)])

R_FRONT, R_REAR = 0.22, 0.25  # end rounding length
END = {  # plan corner radius, top roll, bottom lift
    "front": (0.20, 0.085, 0.03),
    "rear": (0.16, 0.08, 0.05),
}


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def control_section(x):
    """14 control points (y, z) from bottom centre round to roof centre."""
    w = W_MAX(x)
    zb, zr, zs, zbt, zt = Z_BOT(x), Z_ROCK(x), Z_SHOULDER(x), Z_BELT(x), Z_TOP(x)
    wr = W_ROOF(x)
    lower = [
        (0.0, zb),
        (w - 0.20, zb),
        (w - 0.07, zb + 0.07),
        (w - 0.03, zr),  # rocker crease
        (w - 0.008, zr + 0.30 * (zs - zr)),
        (w, zr + 0.62 * (zs - zr)),  # door belly: side panel bows out
        (w - 0.018, zs),  # shoulder crease
        (w - 0.04, zs + 0.55 * (zbt - zs)),
        (w - 0.07, zbt),  # beltline
    ]
    green = [
        (w - 0.09, zbt + 0.015),
        (wr + 0.03, zt - 0.085),  # tumblehome: glass leans in
        (wr, zt - 0.045),  # roof edge
        (wr * 0.55, zt - 0.008),
        (0.0, zt),
    ]
    rise = zt - zbt
    hood = [
        (w - 0.09, zbt + 0.004),
        (w * 0.72, zbt + 0.55 * rise),
        (w * 0.50, zbt + 0.82 * rise),
        (w * 0.25, zbt + 0.96 * rise),
        (0.0, zt),
    ]
    g = smoothstep((zt - zbt - 0.06) / 0.55)
    upper = [(lerp(h[0], gr[0], g), lerp(h[1], gr[1], g)) for h, gr in zip(hood, green)]
    return lower + upper


def _catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return tuple(
        0.5 * (2 * p1[i] + (-p0[i] + p2[i]) * t + (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * t2 + (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * t3)
        for i in range(2)
    )


def sample_section(ctrl):
    rows = []
    for c in range(len(ctrl) - 1):
        lo = max(k for k in CREASE_CTRL if k <= c)
        hi = min(k for k in CREASE_CTRL if k > c)
        p1, p2 = ctrl[c], ctrl[c + 1]
        p0 = ctrl[c - 1] if c - 1 >= lo else (2 * p1[0] - p2[0], 2 * p1[1] - p2[1])
        p3 = ctrl[c + 2] if c + 2 <= hi else (2 * p2[0] - p1[0], 2 * p2[1] - p1[1])
        n = SEG_COUNTS[c]
        for j in range(n):
            rows.append(_catmull(p0, p1, p2, p3, j / n))
    rows.append(ctrl[-1])
    return rows


def end_factor(x):
    """(which end, f) with f in 0..1: circular roll-off over the last R metres."""
    if x > XF - R_FRONT:
        d = min(1.0, (x - (XF - R_FRONT)) / R_FRONT)
        return "front", 1 - math.sqrt(max(0.0, 1 - d * d))
    if x < XR + R_REAR:
        d = min(1.0, ((XR + R_REAR) - x) / R_REAR)
        return "rear", 1 - math.sqrt(max(0.0, 1 - d * d))
    return None, 0.0


def section(x):
    """Final 3D points (x, y, z) of the +Y half section at nominal station x."""
    rows = sample_section(control_section(x))
    which, f = end_factor(x)
    w = W_MAX(x)
    out = []
    for k, (y, z) in enumerate(rows):
        px = x
        if which:
            corner, roll, lift = END[which]
            y = y - f * corner * (y / w)
            if k >= R_GLASS0:
                z -= f * roll * (k - R_BELT) / (ROWS - 1 - R_BELT)
            elif k <= 3:
                z += f * lift * (1 - k / 4)
            target = X_FRONT_AT_Z(z) - XF if which == "front" else X_REAR_AT_Z(z) - XR
            px = x + f * target
        out.append(Vector((px, y, z)))
    return out


def stations():
    xs = set()
    mid0, mid1 = XR + R_REAR, XF - R_FRONT
    n = int((mid1 - mid0) / 0.10)
    xs.update(mid0 + i * (mid1 - mid0) / n for i in range(n + 1))
    for d in (0.35, 0.6, 0.78, 0.9, 0.97, 1.0):
        xs.add(XF - R_FRONT + d * R_FRONT)
        xs.add(XR + R_REAR - d * R_REAR)
    keys = [X_COWL, *DOOR_F, *DOOR_R, X_FBUMP, X_RBUMP, *WINDSHIELD, *BLACK_GREENHOUSE]
    for a, b in WINDOWS.values():
        keys += [a, b]
    for kx in keys:
        xs = {x for x in xs if abs(x - kx) > 0.03}
        xs.add(kx)
    return sorted(xs)


# ---------------------------------------------------------------------------
# Scene, collections, materials


def scene():
    sc = bpy.data.scenes.get(SCENE)
    if not sc:
        sc = bpy.data.scenes.new(SCENE)
    wm = bpy.context.window_manager
    if wm and wm.windows and wm.windows[0].scene != sc:
        wm.windows[0].scene = sc
    return sc


def depsgraph():
    layer = scene().view_layers[0]
    layer.update()
    return layer.depsgraph


def collection(name=COLL):
    coll = bpy.data.collections.get(name)
    if not coll:
        coll = bpy.data.collections.new(name)
    if coll.name not in scene().collection.children:
        scene().collection.children.link(coll)
    return coll


def remove_object(name):
    obj = bpy.data.objects.get(name)
    if obj:
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if isinstance(data, bpy.types.Mesh) and data.users == 0:
            bpy.data.meshes.remove(data)


def new_object(name, mesh, mats, coll=COLL):
    remove_object(name)
    obj = bpy.data.objects.new(name, mesh)
    for m in mats:
        obj.data.materials.append(m)
    collection(coll).objects.link(obj)
    return obj


def _set(bsdf, name, value):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value


def material(name, base, metallic=0.0, rough=0.5, coat=0.0, emit=None, strength=0.0, alpha=1.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes") and not mat.use_nodes:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    _set(bsdf, "Base Color", (*base, 1.0))
    _set(bsdf, "Metallic", metallic)
    _set(bsdf, "Roughness", rough)
    _set(bsdf, "Coat Weight", coat)
    _set(bsdf, "Coat Roughness", 0.04)
    _set(bsdf, "Alpha", alpha)
    if emit:
        _set(bsdf, "Emission Color", (*emit, 1.0))
        _set(bsdf, "Emission Strength", strength)
    view = emit or tuple(min(1.0, c * (1.6 if metallic > 0.5 else 1.0)) for c in base)
    mat.diffuse_color = (*view, 1.0)
    mat.metallic = min(metallic, 0.3)
    mat.roughness = rough
    return mat


PAINTS = {  # name: (upper, lower) base colours
    "platinum_obsidian": ((0.62, 0.63, 0.65), (0.012, 0.012, 0.014)),
    "all_black": ((0.012, 0.012, 0.014), (0.012, 0.012, 0.014)),
    "pearl_white": ((0.85, 0.85, 0.83), (0.85, 0.85, 0.83)),
    "midnight_blue": ((0.012, 0.025, 0.07), (0.012, 0.025, 0.07)),
    "burgundy": ((0.16, 0.012, 0.025), (0.16, 0.012, 0.025)),
    "graphite": ((0.11, 0.115, 0.12), (0.11, 0.115, 0.12)),
    "champagne": ((0.55, 0.47, 0.36), (0.55, 0.47, 0.36)),
}


def materials(paint="platinum_obsidian"):
    upper, lower = PAINTS[paint]
    return {
        "silver": material("S600_PaintUpper", upper, 0.9, 0.28, 1.0),
        "obsidian": material("S600_PaintLower", lower, 0.6, 0.25, 1.0),
        "chrome": material("S600_Chrome", (0.93, 0.93, 0.95), 1.0, 0.12),
        "brushed": material("S600_BrushedMetal", (0.6, 0.6, 0.62), 1.0, 0.35),
        "trim": material("S600_GlossBlackPlastic", (0.012, 0.012, 0.014), 0.0, 0.25, 0.6),
        "matte": material("S600_MattePlastic", (0.02, 0.02, 0.022), 0.0, 0.7),
        "rubber": material("S600_Rubber", (0.022, 0.022, 0.024), 0.0, 0.88),
        "glass": material("S600_TintedGlass", (0.006, 0.008, 0.01), 0.0, 0.03, 1.0),
        "lens": material("S600_LampLens", (0.04, 0.045, 0.05), 0.0, 0.04, 1.0),
        "led_white": material("S600_LED_White", (1, 1, 1), 0.0, 0.2, emit=(1.0, 0.97, 0.92), strength=10.0),
        "led_red": material("S600_LED_Red", (0.5, 0, 0), 0.0, 0.2, emit=(1.0, 0.03, 0.02), strength=8.0),
        "red_lens": material("S600_RedLens", (0.12, 0.0, 0.004), 0.0, 0.06, 1.0),
        "disc": material("S600_BrakeDisc", (0.28, 0.28, 0.29), 1.0, 0.45),
    }


# ---------------------------------------------------------------------------
# Body


def face_region(xm, k, side, cap=None, zm=0.0):
    if cap == "front":
        return HOOD if k >= R_GLASS0 else (FBUMPER if k < 9 else MAIN)
    if cap == "rear":
        return TAILGATE if k >= 7 else RBUMPER
    if k >= R_GLASS0 and xm >= X_COWL:
        return HOOD
    if k < 9 and xm >= X_FBUMP:
        return FBUMPER
    if k < 7 and xm <= X_RBUMP:
        return RBUMPER
    if R_ROCKER <= k < R_GLASS0:
        if DOOR_F[0] <= xm <= DOOR_F[1]:
            return DOOR_FL if side > 0 else DOOR_FR
        if DOOR_R[0] <= xm <= DOOR_R[1]:
            return DOOR_RL if side > 0 else DOOR_RR
    return MAIN


def face_material(xm, k, cap=None):
    if k < 2:
        return M_TRIM
    if cap == "rear":
        return M_OBSIDIAN if k < R_BELT else M_TRIM
    if cap == "front":
        return M_OBSIDIAN if k < R_BELT else M_SILVER
    if k < R_BELT:
        return M_OBSIDIAN
    if R_GLASS0 <= k < WIN_R1 and in_dlo(xm, k + 0.5):
        return M_TRIM
    if k >= R_ROOFEDGE + 1 and WINDSHIELD[0] <= xm <= WINDSHIELD[1]:
        return M_TRIM  # under the windshield; rows 18-19 stay painted: visible A-pillars
    if k == R_BELT and BLACK_GREENHOUSE[0] <= xm <= BLACK_GREENHOUSE[1]:
        return M_CHROME  # window sill strip
    return M_SILVER


WIN_R0, WIN_R1 = R_GLASS0 + 0.3, R_GLASS1 - 1.0  # glass rows; above it a painted roof frame


def in_dlo(x, r):
    """True inside the daylight opening: any window outline, or the black B/C pillars."""
    v = max(0.0, min(1.0, (r - WIN_R0) / (WIN_R1 - WIN_R0)))
    for shape in WINDOW_SHAPE.values():
        if lerp(shape[0], shape[1], v) + 0.03 <= x <= lerp(shape[2], shape[3], v) - 0.03:  # stays under the glass
            return True
    b_pillar = WINDOW_SHAPE["R"][2] <= x <= WINDOW_SHAPE["F"][0]
    c_pillar = WINDOW_SHAPE["Q"][2] <= x <= WINDOW_SHAPE["R"][0]
    return b_pillar or c_pillar


def build_body(mats):
    xs = stations()
    secs = [section(x) for x in xs]
    bm = bmesh.new()
    region = bm.faces.layers.int.new("region")
    uv = bm.loops.layers.uv.new("UVMap")
    grid = {}  # (i, k, side) -> vert

    def vert(i, k, side):
        if k in (0, ROWS - 1):
            side = 1
        key = (i, k, side)
        if key not in grid:
            p = secs[i][k]
            grid[key] = bm.verts.new((p.x, p.y * side, p.z))
        return grid[key]

    def add_face(vs, reg, mat, uvs):
        try:
            f = bm.faces.new(vs)
        except ValueError:
            return None
        f[region] = reg
        f.material_index = mat
        for loop, co in zip(f.loops, uvs):
            loop[uv].uv = co
        return f

    sharp = []
    length = XF - XR
    for i in range(len(xs) - 1):
        xm = (xs[i] + xs[i + 1]) / 2
        for k in range(ROWS - 1):
            uvq = [((xs[i] - XR) / length, k / 22), ((xs[i + 1] - XR) / length, k / 22)]
            uvq = [uvq[0], (uvq[0][0], (k + 1) / 22), ((xs[i + 1] - XR) / length, (k + 1) / 22), uvq[1]]
            for side in (1, -1):
                a, b = vert(i, k, side), vert(i + 1, k, side)
                c, d = vert(i + 1, k + 1, side), vert(i, k + 1, side)
                quad = [a, d, c, b] if side > 0 else [a, b, c, d]
                uvs = uvq if side > 0 else [uvq[0], uvq[3], uvq[2], uvq[1]]
                if len(set(quad)) < 3:
                    continue
                quad = list(dict.fromkeys(quad))
                add_face(quad, face_region(xm, k, side), face_material(xm, k), uvs[: len(quad)])
        for k in SHARP_ROWS:
            sharp += [(vert(i, k, 1), vert(i + 1, k, 1)), (vert(i, k, -1), vert(i + 1, k, -1))]

    # End caps: planar horizontal strips from the outer ring to the centre line
    for which, i in (("front", len(xs) - 1), ("rear", 0)):
        ring = secs[i]
        centre = {0: vert(i, 0, 1), ROWS - 1: vert(i, ROWS - 1, 1)}
        for k in range(1, ROWS - 1):
            p = ring[k]
            centre[k] = bm.verts.new((p.x, 0.0, p.z))
        centre[1] = centre[0]
        for k in range(1, ROWS - 1):
            for side in (1, -1):
                rk, rk1 = vert(i, k, side), vert(i, k + 1, side)
                ck, ck1 = centre[k], centre[k + 1]
                quad = list(dict.fromkeys([rk, rk1, ck1, ck]))
                front_order = (which == "front") == (side > 0)
                if not front_order:
                    quad.reverse()
                uvs = [(v.co.y * 0.5 + 0.5, v.co.z / 2.0) for v in quad]
                add_face(quad, face_region(0, k, side, cap=which), face_material(0, k, cap=which), uvs)
            sharp += [(vert(i, k, 1), vert(i, k + 1, 1)), (vert(i, k, -1), vert(i, k + 1, -1))]

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for a, b in sharp:
        if a.is_valid and b.is_valid:
            e = bm.edges.get((a, b))
            if e:
                e.smooth = False
    mesh = bpy.data.meshes.new("S600_Body")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    body = new_object("Body", mesh, [mats["silver"], mats["obsidian"], mats["chrome"], mats["trim"]])
    return body


# ---------------------------------------------------------------------------
# Surface sampling (analytic, from the same section() the body is built from)

_SEC_CACHE = {}


def sec_at(x):
    key = round(x, 4)
    if key not in _SEC_CACHE:
        _SEC_CACHE[key] = section(x)
    return _SEC_CACHE[key]


def surf(x, r, side=1):
    """Body surface at station x, fractional row r, side +1 (left) / -1 (right)."""
    sec = sec_at(x)
    r = max(0.0, min(ROWS - 1.0, r))
    k = min(int(r), ROWS - 2)
    p = sec[k].lerp(sec[k + 1], r - k)
    return Vector((p.x, p.y * side, p.z))


def surf_n(x, r, side=1):
    px = surf(x + 0.01, r, side) - surf(x - 0.01, r, side)
    pr = surf(x, r + 0.05, side) - surf(x, r - 0.05, side)
    n = pr.cross(px)
    return (n.normalized() if n.length > 1e-9 else Vector((0, side, 0))) * side


def row_at_z(x, z, lo=1, hi=R_GLASS0):
    sec = sec_at(x)
    for k in range(lo, hi):
        z0, z1 = sec[k].z, sec[k + 1].z
        if z0 <= z <= z1 and z1 > z0:
            return k + (z - z0) / (z1 - z0)
    return float(lo if z < sec[lo].z else hi)


def side_at(x, z, side=1, off=0.0):
    r = row_at_z(x, z)
    return surf(x, r, side) + surf_n(x, r, side) * off


X_END_F = None  # filled by caps(): nominal x of the end stations
X_END_R = None


def cap_pt(which, z, s, off=0.0):
    """Point on an end cap at height z, s = -1..1 across its width; off = outward."""
    x0 = stations()[-1] if which == "front" else stations()[0]
    sec = sec_at(x0)
    k = None
    for j in range(1, ROWS - 1):
        if sec[j].z <= z <= sec[j + 1].z and sec[j + 1].z > sec[j].z:
            k = j
            break
    if k is None:
        k = 1 if z < sec[1].z else ROWS - 2
    a, b = sec[k], sec[k + 1]
    t = 0.0 if b.z == a.z else max(0.0, min(1.0, (z - a.z) / (b.z - a.z)))
    p = a.lerp(b, t)
    sign = 1 if which == "front" else -1
    return Vector((p.x + sign * off, p.y * s, z))


def cap_halfwidth(which, z):
    return abs(cap_pt(which, z, 1.0).y)


# ---------------------------------------------------------------------------
# Mesh helpers


def tube(bm, pts, a, b, up, mat=0, cap=True, closed=False):
    """Sweeps a rectangle (half size a along `up`, b across) along a polyline."""
    pts = [Vector(p) for p in pts if p is not None]
    if len(pts) < 2:
        return
    up = Vector(up)
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        if closed:
            t = pts[(i + 1) % n] - pts[(i - 1) % n]
        else:
            t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        t.normalize()
        side = t.cross(up)
        if side.length < 1e-6:
            side = t.cross(Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0)))
        side.normalize()
        u = side.cross(t).normalized()
        rings.append([bm.verts.new(p + u * da * a + side * db * b) for da, db in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for r0, r1 in pairs:
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((r0[k], r0[k2], r1[k2], r1[k])).material_index = mat
    if cap and not closed:
        bm.faces.new(list(reversed(rings[0]))).material_index = mat
        bm.faces.new(rings[-1]).material_index = mat


def patch(bm, grid, mat=0, flip=False):
    """grid: rows of points -> quads."""
    vs = [[bm.verts.new(p) for p in row] for row in grid]
    for r0, r1 in zip(vs, vs[1:]):
        for k in range(len(r0) - 1):
            q = (r0[k], r0[k + 1], r1[k + 1], r1[k])
            bm.faces.new(tuple(reversed(q)) if flip else q).material_index = mat
    return vs


def lathe(bm, prof, segs, mat=0, closed=False):
    rings = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        rings.append([bm.verts.new((r * math.cos(a), y, r * math.sin(a))) for r, y in prof])
    n = len(prof) if closed else len(prof) - 1
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % segs]
        for k in range(n):
            k2 = (k + 1) % len(prof)
            bm.faces.new((r0[k], r1[k], r1[k2], r0[k2])).material_index = mat


def span(a, b, n):
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def to_object(name, bm, slots, sharp_deg=35, coll=COLL, recalc=True):
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    limit = math.radians(sharp_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > limit:
            e.smooth = False
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:  # box projection: enough for flat colour/roughness maps
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        u_i, v_i = [(1, 2), (0, 2), (0, 1)][ax]
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co[u_i] * 0.5, loop.vert.co[v_i] * 0.5)
    mesh = bpy.data.meshes.new(f"S600_{name}")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    return new_object(name, mesh, slots, coll)


def text_into(bm, body, size, matrix, mat):
    curve = bpy.data.curves.new("S600_tmp_text", "FONT")
    curve.body = body
    curve.size = size
    curve.extrude = 0.002
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.space_character = 1.5
    curve.resolution_u = 2
    obj = bpy.data.objects.new("S600_tmp_text", curve)
    collection().objects.link(obj)
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph()))
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.curves.remove(curve)
    mesh.transform(matrix)
    mesh.polygons.foreach_set("material_index", [mat] * len(mesh.polygons))
    bm.from_mesh(mesh)
    bpy.data.meshes.remove(mesh)


FACE_FRONT = Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "Z")
FACE_REAR = Matrix.Rotation(-math.pi / 2, 4, "Y") @ Matrix.Rotation(-math.pi / 2, 4, "Z")


def emblem(bm, c, facing, size, mat):
    """Velmont mark: twin faceted blades forming a V, crowned by three short bars."""
    up = Vector((facing, 0, 0))

    def p(y, z):
        return Vector(c) + Vector((0, y * size, z * size))

    for sd in (-1, 1):
        tube(bm, [p(sd * 0.48, 0.40), p(sd * 0.04, -0.52)], 0.06 * size, 0.010, up, mat)
        tube(bm, [p(sd * 0.26, 0.40), p(sd * 0.02, -0.12)], 0.03 * size, 0.008, up, mat)
    for y in (-0.16, 0.0, 0.16):
        tube(bm, [p(y, 0.52), p(y, 0.74 if y == 0 else 0.66)], 0.03 * size, 0.008, up, mat)


# ---------------------------------------------------------------------------
# Front: grille, headlights, bumper details, hood emblem

GZ0, GZ1 = 0.52, 0.93
G_HALF_BOT, G_HALF_TOP, G_CORNER = 0.43, 0.38, 0.075


def grille_outline(n_side=6):
    """Rounded trapezoid in (y, z), counter-clockwise from bottom centre."""
    pts = []
    corners = [
        (G_HALF_BOT - G_CORNER, GZ0 + G_CORNER, -math.pi / 2, 0.0),
        (G_HALF_TOP - G_CORNER, GZ1 - G_CORNER, 0.0, math.pi / 2),
        (-(G_HALF_TOP - G_CORNER), GZ1 - G_CORNER, math.pi / 2, math.pi),
        (-(G_HALF_BOT - G_CORNER), GZ0 + G_CORNER, math.pi, 1.5 * math.pi),
    ]
    for cy, cz, a0, a1 in corners:
        for a in span(a0, a1, n_side):
            pts.append((cy + G_CORNER * math.cos(a), cz + G_CORNER * math.sin(a)))
    return pts


def grille_x(y, z, depth):
    """Grille surface: follows the fascia lean, bows forward at the centre."""
    base = cap_pt("front", z, 0.0).x
    return base + 0.022 + 0.035 * (1 - (y / 0.46) ** 2) + depth


def build_front(mats):
    chrome, trim, matte, lens, white, silver = range(6)
    slots = [mats[k] for k in ("chrome", "trim", "matte", "lens", "led_white", "silver")]
    out = {}

    # Grille: recessed dark field, fanned chrome slats with alternating depth, thick surround
    bm = bmesh.new()
    rows = []
    for z in span(GZ0 + 0.01, GZ1 - 0.01, 9):
        hw = lerp(G_HALF_BOT, G_HALF_TOP, (z - GZ0) / (GZ1 - GZ0)) - 0.02
        rows.append([Vector((grille_x(y, z, -0.03), y, z)) for y in span(-hw, hw, 17)])
    patch(bm, rows, trim)
    n_slats = 21
    for i in range(n_slats):
        f = -1 + 2 * (i + 0.5) / n_slats
        depth = 0.0 if i % 2 == 0 else -0.012
        pts = []
        for z in span(GZ0 + 0.025, GZ1 - 0.025, 6):
            hw = lerp(G_HALF_BOT, G_HALF_TOP, (z - GZ0) / (GZ1 - GZ0)) - 0.03
            y = f * hw
            pts.append(Vector((grille_x(y, z, depth - 0.008), y, z)))
        tube(bm, pts, 0.016, 0.0045, (1, 0, 0), chrome)
    outline = [Vector((grille_x(y, z, 0.004), y, z)) for y, z in grille_outline()]
    tube(bm, outline, 0.03, 0.02, (1, 0, 0), chrome, closed=True)
    out["Grille"] = to_object("Grille", bm, slots)

    # Hood emblem, centred above the surround
    bm = bmesh.new()
    top = cap_pt("front", 0.975, 0.0, 0.02)
    emblem(bm, top, 1, 0.075, chrome)
    out["Emblem_Front"] = to_object("Emblem_Front", bm, slots)

    # Headlights: wrap-around lens, three lozenge LED modules, hooked DRL, chrome bezel
    for sd, name in ((1, "Headlight_L"), (-1, "Headlight_R")):
        bm = bmesh.new()
        xs_side = span(stations()[-1], XF - R_FRONT * 0.85, 5)

        def path(u, z, off):
            if u <= 0.6:
                hw = cap_halfwidth("front", z)
                y0 = 0.47
                return cap_pt("front", z, sd * lerp(y0, hw, u / 0.6) / hw, off)
            x = lerp(xs_side[0], xs_side[-1], (u - 0.6) / 0.4)
            return side_at(x, z, sd, off)

        def zr(u):  # lens bottom / top along the path (tapers as it wraps)
            return lerp(0.80, 0.86, u), lerp(0.935, 0.915, u)

        us = span(0.0, 1.0, 13)
        grid = []
        for u in us:
            z0, z1 = zr(u)
            grid.append([path(u, z, 0.012) for z in span(z0, z1, 4)])
        patch(bm, grid, lens, flip=sd < 0)
        bez = [path(u, zr(u)[0] - 0.006, 0.014) for u in us] + [path(u, zr(u)[1] + 0.006, 0.014) for u in reversed(us)]
        tube(bm, bez, 0.006, 0.006, (1, 0, 0), chrome, closed=True)
        for u in (0.10, 0.24, 0.38):  # lozenge modules
            zc = sum(zr(u)) / 2 + 0.006
            c = path(u, zc, 0.02)
            ring = [c + Vector((0, sd * dy, dz)) for dy, dz in ((0.0, 0.03), (0.032, 0.0), (0.0, -0.03), (-0.032, 0.0))]
            tube(bm, ring, 0.004, 0.004, (1, 0, 0), chrome, closed=True)
            vs = [bm.verts.new(p + Vector((0.002, 0, 0))) for p in ring]
            bm.faces.new(vs if sd > 0 else list(reversed(vs))).material_index = white
        drl = [path(u, zr(u)[1] - 0.012, 0.018) for u in us]
        hook = [path(0.0, z, 0.018) for z in span(zr(0)[1] - 0.012, zr(0)[0] + 0.01, 4)]
        foot = [path(u, zr(u)[0] + 0.01, 0.018) for u in span(0.0, 0.5, 6)]
        tube(bm, list(reversed(drl)) + hook[1:] + foot[1:], 0.0045, 0.004, (1, 0, 0), white)
        out[name] = to_object(name, bm, slots)

    # Bumper details: lower intake, corner intakes with chrome blades, lip, chrome blade line
    bm = bmesh.new()
    rows = [[cap_pt("front", z, s, 0.004) for s in span(-0.62, 0.62, 13)] for z in span(0.34, 0.45, 3)]
    patch(bm, rows, matte)
    ring = [cap_pt("front", 0.335, s, 0.012) for s in span(-0.63, 0.63, 13)] + [
        cap_pt("front", 0.455, s, 0.012) for s in span(0.63, -0.63, 13)
    ]
    tube(bm, ring, 0.006, 0.008, (1, 0, 0), chrome, closed=True)
    tube(bm, [cap_pt("front", 0.49, s, 0.012) for s in span(-0.55, 0.55, 11)], 0.007, 0.008, (1, 0, 0), chrome)
    tube(bm, [cap_pt("front", 0.315, s, 0.02) for s in span(-0.8, 0.8, 15)], 0.012, 0.02, (1, 0, 0), matte)
    for sd in (1, -1):
        rows = [[cap_pt("front", z, sd * s, 0.004) for s in span(0.70, 0.94, 4)] for z in span(0.38, 0.64, 4)]
        patch(bm, rows, matte, flip=sd < 0)
        blade = [cap_pt("front", z, sd * 0.955, 0.012) for z in span(0.36, 0.66, 5)]
        tube(bm, blade, 0.006, 0.008, (0, sd, 0), chrome)
        tube(bm, [cap_pt("front", 0.37, sd * s, 0.012) for s in span(0.70, 0.955, 4)], 0.006, 0.008, (1, 0, 0), chrome)
    out["FrontBumper_Trim"] = to_object("FrontBumper_Trim", bm, slots)
    return out


# ---------------------------------------------------------------------------
# Rear: taillights, lettering, plate recess, chrome, exhaust surrounds, spoiler


def build_rear(mats):
    chrome, trim, matte, red_lens, red, silver = range(6)
    slots = [mats[k] for k in ("chrome", "trim", "matte", "red_lens", "led_red", "silver")]
    out = {}
    for sd, name in ((1, "Taillight_L"), (-1, "Taillight_R")):
        bm = bmesh.new()
        xs_side = span(stations()[0], XR + R_REAR * 0.9, 5)

        def path(u, z, off):
            if u <= 0.55:
                hw = cap_halfwidth("rear", z)
                return cap_pt("rear", z, sd * lerp(0.40, hw, u / 0.55) / hw, off)
            x = lerp(xs_side[0], xs_side[-1], (u - 0.55) / 0.45)
            return side_at(x, z, sd, off)

        us = span(0, 1, 12)
        z0, z1 = 0.985, 1.095
        grid = [[path(u, z, 0.008) for z in span(z0 + 0.01 * u, z1 - 0.01 * u, 4)] for u in us]
        patch(bm, grid, red_lens, flip=sd > 0)
        for j, dz in enumerate((0.075, 0.045, 0.015)):  # stepped LED bars
            u0 = 0.06 * j
            tube(bm, [path(u, z0 + dz + 0.005, 0.014) for u in span(u0, 0.96, 10)], 0.0045, 0.004, (-1, 0, 0), red)
        bez = [path(u, z0 - 0.004 + 0.01 * u, 0.01) for u in us] + [path(u, z1 + 0.004 - 0.01 * u, 0.01) for u in reversed(us)]
        tube(bm, bez, 0.005, 0.005, (-1, 0, 0), chrome, closed=True)
        out[name] = to_object(name, bm, slots)

    bm = bmesh.new()
    tube(bm, [cap_pt("rear", 0.965, s, 0.012) for s in span(-0.40, 0.40, 9)], 0.006, 0.006, (-1, 0, 0), chrome)
    text_into(bm, "VELMONT", 0.055, Matrix.Translation(cap_pt("rear", 1.03, 0.0, 0.006)) @ FACE_REAR, chrome)
    text_into(bm, "SOVEREIGN 600", 0.026, Matrix.Translation(cap_pt("rear", 0.915, -0.62, 0.006)) @ FACE_REAR, chrome)
    emblem(bm, cap_pt("rear", 1.165, 0.0, 0.014), -1, 0.06, chrome)
    # recessed plate area: dark field + chrome lid bar
    rows = [[cap_pt("rear", z, s, 0.003) for s in span(-0.30, 0.30, 7)] for z in span(0.63, 0.78, 3)]
    patch(bm, rows, matte, flip=True)
    tube(bm, [cap_pt("rear", 0.79, s, 0.012) for s in span(-0.31, 0.31, 7)], 0.008, 0.01, (-1, 0, 0), chrome)
    # lower chrome line, diffuser, exhaust surrounds
    tube(bm, [cap_pt("rear", 0.47, s, 0.012) for s in span(-0.80, 0.80, 15)], 0.007, 0.008, (-1, 0, 0), chrome)
    rows = [[cap_pt("rear", z, s, 0.004) for s in span(-0.5, 0.5, 9)] for z in span(0.34, 0.42, 2)]
    patch(bm, rows, matte, flip=True)
    for sd in (1, -1):
        c = cap_pt("rear", 0.39, sd * 0.66, 0.01)
        loop = []
        for a in span(0, 2 * math.pi, 17)[:-1]:
            cy, cz = math.cos(a), math.sin(a)
            sq = (abs(cy) ** 0.3) * (1 if cy >= 0 else -1), (abs(cz) ** 0.3) * (1 if cz >= 0 else -1)
            loop.append(c + Vector((0, sq[0] * 0.13, sq[1] * 0.04)))
        tube(bm, loop, 0.01, 0.012, (-1, 0, 0), chrome, closed=True)
        vs = [bm.verts.new(p + Vector((0.004, 0, 0))) for p in loop]
        bm.faces.new(vs).material_index = matte
    out["Rear_Trim"] = to_object("Rear_Trim", bm, slots)

    # roof spoiler: thin blade over the tailgate glass
    bm = bmesh.new()
    x0 = stations()[0]
    pts = []
    for y in span(-0.68, 0.68, 11):
        r = ROWS - 1 - abs(y) / 0.77 * (ROWS - 1 - R_ROOFEDGE)
        p = surf(x0, r, 1 if y >= 0 else -1)
        pts.append(Vector((p.x - 0.03, y, p.z - 0.01)))
    tube(bm, pts, 0.011, 0.07, (0, 0, 1), silver)
    out["Spoiler"] = to_object("Spoiler", bm, slots)
    return out


# ---------------------------------------------------------------------------
# Glass, chrome surrounds, mirrors, handles, sills, rails, seams


def window_pt(shape, u, v, r0, r1, side, off):
    """u 0..1 rear->front, v 0..1 bottom->top inside a window with leaning edges."""
    xa = lerp(shape[0], shape[1], v)
    xb = lerp(shape[2], shape[3], v)
    x = lerp(xa, xb, u)
    r = lerp(r0, r1, v)
    return surf(x, r, side) + surf_n(x, r, side) * off


def window_grid(shape, r0, r1, side, nx=8, nr=4, off=0.004):
    return [[window_pt(shape, u, v, r0, r1, side, off) for v in span(0, 1, nr)] for u in span(0, 1, nx)]


def build_glass(mats):
    glass, chrome, trim, matte, silver = range(5)
    slots = [mats[k] for k in ("glass", "chrome", "trim", "matte", "silver")]
    out = {}
    r0, r1 = WIN_R0, WIN_R1
    names = {"F": "Window_F", "R": "Window_R", "Q": "Window_Q"}
    for key, (x0, x1) in WINDOWS.items():
        for sd, sfx in ((1, "L"), (-1, "R")):
            bm = bmesh.new()
            shape = WINDOW_SHAPE[key]
            patch(bm, window_grid(shape, r0, r1, sd), glass, flip=sd < 0)
            e0, e1 = r0 - 0.15, r1 + 0.2
            edge = (
                [window_pt(shape, u, 0, e0, e1, sd, 0.006) for u in span(0, 1, 8)]
                + [window_pt(shape, 1, v, e0, e1, sd, 0.006) for v in span(0, 1, 5)[1:]]
                + [window_pt(shape, u, 1, e0, e1, sd, 0.006) for u in span(1, 0, 8)[1:]]
                + [window_pt(shape, 0, v, e0, e1, sd, 0.006) for v in span(1, 0, 5)[1:-1]]
            )
            tube(bm, edge, 0.006, 0.004, (0, sd, 0), chrome, closed=True)
            nm = names[key].replace("_F", "_F" + sfx).replace("_R", "_R" + sfx) if key != "Q" else "Window_Q" + sfx
            out[nm] = to_object(nm, bm, slots)
    # windshield across both halves
    bm = bmesh.new()
    grid = []
    for x in span(WINDSHIELD[0] + 0.03, WINDSHIELD[1] - 0.02, 8):
        row = []
        for s in span(-1, 1, 13):
            r = ROWS - 1 - abs(s) * (ROWS - 1 - (R_ROOFEDGE + 1.3))
            sd = 1 if s >= 0 else -1
            row.append(surf(x, r, sd) + surf_n(x, r, sd) * 0.004)
        grid.append(row)
    patch(bm, grid, glass)
    out["Windshield"] = to_object("Windshield", bm, slots)
    # rear window on the tailgate
    bm = bmesh.new()
    rows = [[cap_pt("rear", z, s, 0.005) for s in span(-0.86, 0.86, 11)] for z in span(1.17, 1.63, 5)]
    patch(bm, rows, glass, flip=True)
    out["RearWindow"] = to_object("RearWindow", bm, slots)
    return out


def build_fittings(mats):
    chrome, trim, matte, silver, glass = range(5)
    slots = [mats[k] for k in ("chrome", "trim", "matte", "silver", "glass")]
    out = {}
    for sd, sfx in ((1, "L"), (-1, "R")):
        bm = bmesh.new()
        base = surf(0.98, R_BELT + 0.5, sd)
        pod = Vector((0.93, base.y + sd * 0.15, base.z + 0.11))
        bmesh.ops.create_uvsphere(
            bm, u_segments=14, v_segments=8, radius=1.0, matrix=Matrix.Translation(pod) @ Matrix.Diagonal((0.085, 0.13, 0.068, 1))
        )
        for f in bm.faces:
            f.material_index = silver if f.calc_center_median().x > pod.x - 0.03 else trim
        tube(bm, [base + Vector((0, 0, 0.02)), pod - Vector((0, sd * 0.07, 0.03))], 0.025, 0.035, (0, 0, 1), trim)
        disc = [pod + Vector((-0.062, sd * 0.11 * math.cos(a), 0.05 * math.sin(a))) for a in span(0, 2 * math.pi, 13)[:-1]]
        vs = [bm.verts.new(p) for p in disc]
        bm.faces.new(vs).material_index = glass
        out["Mirror_" + sfx] = to_object("Mirror_" + sfx, bm, slots)

        # flush handles on each door
        for door, x0 in (("F", 0.32), ("R", -0.84)):
            bm = bmesh.new()
            pts = [side_at(x, Z_SHOULDER(x) - 0.04, sd, 0.004) for x in span(x0, x0 + 0.17, 4)]
            tube(bm, pts, 0.011, 0.005, (0, 0, 1), chrome)
            out[f"Handle_{door}{sfx}"] = to_object(f"Handle_{door}{sfx}", bm, slots)

    bm = bmesh.new()
    for sd in (1, -1):
        sill = [surf(x, 3.5, sd) + surf_n(x, 3.5, sd) * 0.004 for x in span(AXR + ARCH_R + 0.08, AXF - ARCH_R - 0.08, 14)]
        tube(bm, sill, 0.01, 0.004, (0, 0, 1), chrome)
        rail = [surf(x, 19.6, sd) + Vector((0, 0, 0.035)) for x in span(-2.1, -0.1, 12)]
        tube(bm, rail, 0.012, 0.014, (0, 0, 1), chrome)
        for x in (-2.1, -0.1):
            foot = surf(x, 19.6, sd)
            tube(bm, [foot, foot + Vector((0, 0, 0.04))], 0.022, 0.016, (1, 0, 0), chrome)
    out["Body_Trim"] = to_object("Body_Trim", bm, slots)

    # panel seams: thin dark lines exactly on the region boundaries
    bm = bmesh.new()
    lines = []
    for sd in (1, -1):
        for x in (DOOR_F[1], DOOR_F[0], DOOR_R[0]):
            lines.append([surf(x, r, sd) + surf_n(x, r, sd) * 0.0015 for r in span(R_ROCKER, R_GLASS0, 6)])
        lines.append([surf(x, R_ROCKER, sd) + surf_n(x, R_ROCKER, sd) * 0.0015 for x in span(DOOR_R[0], DOOR_F[1], 12)])
        lines.append([surf(x, R_GLASS0, sd) + surf_n(x, R_GLASS0, sd) * 0.0015 for x in span(X_COWL, stations()[-1], 10)])
        lines.append([surf(X_FBUMP, r, sd) + surf_n(X_FBUMP, r, sd) * 0.0015 for r in span(2, 9, 5)])
        lines.append([surf(x, 9, sd) + surf_n(x, 9, sd) * 0.0015 for x in span(X_FBUMP, stations()[-1], 6)])
        lines.append([surf(X_RBUMP, r, sd) + surf_n(X_RBUMP, r, sd) * 0.0015 for r in span(2, 7, 4)])
        lines.append([surf(x, 7, sd) + surf_n(x, 7, sd) * 0.0015 for x in span(stations()[0], X_RBUMP, 5)])
    lines.append([surf(X_COWL, ROWS - 1 - abs(s) * (ROWS - 1 - R_GLASS0), 1 if s >= 0 else -1) + Vector((0, 0, 0.0015)) for s in span(-1, 1, 11)])
    for ln in lines:
        tube(bm, ln, 0.0022, 0.0012, (0, 0, 1), matte)
    out["PanelSeams"] = to_object("PanelSeams", bm, slots)
    return out


# ---------------------------------------------------------------------------
# Wheels and arches

WHEEL_SLOTS = ["rubber", "chrome", "trim", "disc", "brushed"]


def build_wheel_mesh():
    rubber, chrome, trim, disc, brushed = range(5)
    bm = bmesh.new()
    tyre = [
        (0.292, -0.122), (0.335, -0.137), (0.385, -0.133), (0.410, -0.10), (0.410, -0.01),
        (0.404, 0.0), (0.410, 0.01), (0.410, 0.10), (0.385, 0.133), (0.335, 0.137), (0.292, 0.122),
    ]
    lathe(bm, tyre, 24, rubber)
    lathe(bm, [(0.292, -0.122), (0.292, 0.118), (0.301, 0.13), (0.29, 0.14), (0.276, 0.133)], 24, chrome)
    lathe(bm, [(0.276, 0.06), (0.09, 0.04)], 24, trim)  # dark dish behind the spokes
    for i in range(10):  # twin spokes, concave: hub sits deeper than the rim
        a = 2 * math.pi * i / 10
        for d in (-1, 1):
            pts = []
            for r, y, da in ((0.078, 0.075, 0.03), (0.18, 0.106, 0.055), (0.276, 0.124, 0.075)):
                aa = a + d * da
                pts.append(Vector((r * math.cos(aa), y, r * math.sin(aa))))
            tube(bm, pts, 0.008, 0.011, (0, 1, 0), chrome)
    lathe(bm, [(0.0, 0.092), (0.07, 0.09), (0.085, 0.072), (0.085, 0.05)], 20, chrome)
    lathe(bm, [(0.0, 0.0935), (0.05, 0.0925), (0.05, 0.090)], 20, trim)
    for sd in (-1, 1):  # centre cap V
        tube(bm, [Vector((sd * 0.026, 0.096, 0.03)), Vector((0.0, 0.096, -0.032))], 0.004, 0.0065, (0, 1, 0), chrome)
    lathe(bm, [(0.07, -0.02), (0.235, -0.02), (0.235, 0.004), (0.07, 0.004)], 16, disc, closed=True)
    cal = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.06, -0.01, 0.2)) @ Matrix.Rotation(-0.35, 4, "Y") @ Matrix.Diagonal((0.16, 0.055, 0.06, 1)))
    for v in cal["verts"]:
        for f in v.link_faces:
            f.material_index = brushed
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return bm


def build_wheels(mats):
    slots = [mats[k] for k in WHEEL_SLOTS]
    out = {}
    for name, x, sd in (("FL", AXF, 1), ("FR", AXF, -1), ("RL", AXR, 1), ("RR", AXR, -1)):
        obj = to_object(f"Wheel_{name}", build_wheel_mesh(), slots, recalc=False)
        obj.location = (x, sd * TRACK, WHEEL_R)  # origin = rotation centre
        if sd < 0:
            obj.rotation_euler = (0, 0, math.pi)
        out[name] = obj
    return out


def cut_arches(mats, body):
    for name, x in (("F", AXF), ("R", AXR)):
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, segments=48, radius1=ARCH_R, radius2=ARCH_R, depth=3.0,
            matrix=Matrix.Translation((x, 0, WHEEL_R)) @ Matrix.Rotation(math.pi / 2, 4, "X"),
        )
        me = bpy.data.meshes.new(f"S600_ArchCutter_{name}")
        bm.to_mesh(me)
        bm.free()
        cutter = new_object(f"ArchCutter_{name}", me, [], coll="S600_Helpers")
        mod = body.modifiers.new(f"Arch_{name}", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.object = cutter
        mod.solver = "EXACT"
    deps = depsgraph()
    mesh = bpy.data.meshes.new_from_object(body.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
    old = body.data
    body.modifiers.clear()
    body.data = mesh
    bpy.data.meshes.remove(old)
    mesh.name = "S600_Body"
    helpers = bpy.data.collections.get("S600_Helpers")
    for o in list(helpers.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    # liners + flared lips that follow the real surface
    obsidian, matte = 0, 1
    bm = bmesh.new()
    for x in (AXF, AXR):
        for sd in (1, -1):
            angles = span(-0.12, math.pi + 0.12, 18)
            lip = []
            for a in angles:
                px, pz = x + ARCH_R * math.cos(a), WHEEL_R + ARCH_R * math.sin(a)
                p = side_at(px, pz, sd, 0.008)
                p.x, p.z = px + 0.012 * math.cos(a), pz + 0.012 * math.sin(a)
                lip.append(p)
            tube(bm, lip, 0.016, 0.012, (0, sd, 0), obsidian)
            liner = []
            for a in angles:
                c, s_ = math.cos(a), math.sin(a)
                p_out = side_at(x + ARCH_R * c, WHEEL_R + ARCH_R * s_, sd, -0.01)
                liner.append([Vector((x + (ARCH_R - 0.004) * c, sd * yy, WHEEL_R + (ARCH_R - 0.004) * s_)) for yy in (0.52, abs(p_out.y))])
            patch(bm, liner, matte, flip=sd < 0)
    return to_object("ArchTrim", bm, [mats["obsidian"], mats["matte"]])


# ---------------------------------------------------------------------------
# Panels: split the body along its seams, set hinge origins, build hierarchy


def split_body(mats):
    body = bpy.data.objects["Body"]
    src = body.data
    parts = {}
    for reg, name in enumerate(REGION_NAMES):
        bm = bmesh.new()
        bm.from_mesh(src)
        layer = bm.faces.layers.int.get("region")
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[layer] != reg], context="FACES")
        if not bm.faces:
            bm.free()
            continue
        me = bpy.data.meshes.new(f"S600_{name}")
        bm.to_mesh(me)
        bm.free()
        obj = new_object(name, me, [mats["silver"], mats["obsidian"], mats["chrome"], mats["trim"]])
        parts[name] = obj
    remove_object("Body")

    def pivot(obj, where):
        vs = [v.co for v in obj.data.vertices]
        lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
        hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        c = (lo + hi) / 2
        if where == "front_edge":  # door hinge: front edge, outer skin, mid height
            yv = hi.y if c.y > 0 else lo.y
            p = Vector((hi.x, yv, c.z))
        elif where == "rear_edge":  # hood hinge at the cowl
            p = Vector((lo.x, 0.0, hi.z))
        elif where == "top_edge":  # tailgate hinge at the roof
            p = Vector((hi.x, 0.0, hi.z))
        else:
            p = Vector((c.x, 0.0, lo.z))
        obj.data.transform(Matrix.Translation(-p))
        obj.location = p

    for name, where in (
        ("Door_FL", "front_edge"), ("Door_FR", "front_edge"), ("Door_RL", "front_edge"), ("Door_RR", "front_edge"),
        ("Hood", "rear_edge"), ("Tailgate", "top_edge"), ("FrontBumper", "centre"), ("RearBumper", "centre"),
    ):
        if name in parts:
            pivot(parts[name], where)
    return parts


def parent_keep(child, parent):
    """Parent without moving: world matrices are refreshed first (new objects are stale)."""
    if child and parent:
        depsgraph()
        child.parent = parent
        child.matrix_parent_inverse = parent.matrix_world.inverted()


def build_chassis_and_collision(mats):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, 0.27)) @ Matrix.Diagonal((4.3, 1.5, 0.12, 1)))
    chassis = to_object("Chassis", bm, [mats["matte"]])
    bm = bmesh.new()
    for x in span(XR + 0.02, XF - 0.02, 9):
        for k in (0, 3, 10, 12, R_ROOFEDGE, ROWS - 1):
            for sd in (1, -1):
                bm.verts.new(surf(x, k, sd))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(4), verts=bm.verts, edges=bm.edges)
    col = to_object("Collision_Chassis", bm, [mats["matte"]], recalc=True)
    col.display_type = "WIRE"
    col.hide_render = True
    return chassis, col


def assemble():
    root = bpy.data.objects.get("VehicleRoot")
    if not root:
        root = bpy.data.objects.new("VehicleRoot", None)
        root.empty_display_type = "ARROWS"
        collection().objects.link(root)
    o = bpy.data.objects.get
    for door in ("FL", "FR", "RL", "RR"):
        d = o(f"Door_{door}")
        parent_keep(o(f"Window_{door}"), d)
        parent_keep(o(f"Handle_{door[0]}{door[1]}"), d)
    parent_keep(o("Mirror_L"), o("Door_FL"))
    parent_keep(o("Mirror_R"), o("Door_FR"))
    parent_keep(o("RearWindow"), o("Tailgate"))
    parent_keep(o("Spoiler"), o("Body_Main"))
    for obj in collection().objects:
        if obj is not root and obj.parent is None:
            parent_keep(obj, root)
    return root


# ---------------------------------------------------------------------------
# Viewing helpers


def reference_board():
    """Concept image on a board beside the car (viewport only, never rendered)."""
    import os

    here = globals().get("__file__") or ""
    base = os.path.dirname(os.path.dirname(os.path.abspath(here))) if here else REF_DIR
    path = os.path.join(base, "references", "sovereign600_concept.webp")
    if not os.path.exists(path) or bpy.data.objects.get("Ref_Concept"):
        return
    img = bpy.data.images.load(path, check_existing=True)
    ref = bpy.data.objects.new("Ref_Concept", None)
    ref.empty_display_type = "IMAGE"
    ref.data = img
    ref.empty_display_size = 7.0
    ref.location = (0.0, -6.0, 2.2)
    ref.rotation_euler = (math.pi / 2, 0, 0)
    ref.hide_render = True
    collection("S600_Reference").objects.link(ref)


REF_DIR = r"C:\Users\blith\OneDrive\Documents\GitHub\larpville\assets\vehicles\velmont_sovereign_600"


def frame_view(rot=(1.33, 0, 2.3), dist=8.0, loc=(0, 0, 0.9)):
    from mathutils import Euler

    wm = bpy.context.window_manager
    if not (wm and wm.windows):
        return
    for area in wm.windows[0].screen.areas:
        if area.type == "VIEW_3D":
            sp = area.spaces[0]
            sp.shading.type = "SOLID"
            sp.shading.color_type = "MATERIAL"
            sp.shading.light = "STUDIO"
            r3d = sp.region_3d
            r3d.view_perspective = "PERSP"
            r3d.view_location = Vector(loc)
            r3d.view_rotation = Euler(rot).to_quaternion()
            r3d.view_distance = dist
            area.tag_redraw()


# ---------------------------------------------------------------------------
# Studio renders (neutral lighting for geometry review)

VIEWS = {
    "front34": ((6.6, 4.6, 1.55), (0.25, 0.0, 0.85), 45, "PERSP"),
    "rear34": ((-6.4, 4.7, 1.8), (-0.3, 0.0, 0.9), 45, "PERSP"),
    "front": ((10.0, 0.0, 1.0), (0.0, 0.0, 0.95), 60, "PERSP"),
    "rear": ((-10.0, 0.0, 1.05), (0.0, 0.0, 0.95), 60, "PERSP"),
    "side": ((0.0, 12.0, 0.95), (0.0, 0.0, 0.95), 6.0, "ORTHO"),
    "top": ((0.0, 0.0, 12.0), (0.0, 0.0, 0.0), 6.0, "ORTHO"),
    "grille": ((4.4, 1.2, 0.95), (2.55, 0.0, 0.72), 50, "PERSP"),
    "wheel": ((2.6, 3.2, 0.55), (1.575, 0.9, 0.41), 50, "PERSP"),
    "headlight": ((3.8, 2.0, 1.05), (2.5, 0.65, 0.87), 55, "PERSP"),
}


def studio():
    coll = collection("S600_Studio")
    if coll.objects:
        return
    bm = bmesh.new()
    prof = [(-40, 0.0), (7, 0.0), (9.5, 0.5), (11, 2.0), (11.6, 9.0)]
    rows = [[bm.verts.new((-xv, yv, z)) for xv, z in prof] for yv in (-40, 40)]
    for k in range(len(prof) - 1):
        bm.faces.new((rows[0][k], rows[1][k], rows[1][k + 1], rows[0][k + 1]))
    me = bpy.data.meshes.new("S600_Cyclorama")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    floor = bpy.data.objects.new("Cyclorama", me)
    floor.data.materials.append(material("S600_Studio_Floor", (0.18, 0.18, 0.19), 0.0, 0.5))
    coll.objects.link(floor)
    for name, loc, size, energy in (
        ("Key", (3.0, 5.0, 6.0), 5.0, 900),
        ("Fill", (-3.0, -5.0, 5.0), 6.0, 500),
        ("Top", (0.0, 0.0, 7.0), 4.0, 700),
        ("Rim", (-7.0, 1.5, 3.0), 4.0, 600),
        ("Front", (8.0, -1.0, 2.5), 4.0, 500),
    ):
        light = bpy.data.lights.new(f"S600_{name}", "AREA")
        light.size, light.energy = size, energy
        obj = bpy.data.objects.new(f"Light_{name}", light)
        obj.location = loc
        obj.rotation_euler = (Vector((0, 0, 0.8)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        coll.objects.link(obj)
    cam = bpy.data.objects.new("S600_Camera", bpy.data.cameras.new("S600_Camera"))
    coll.objects.link(cam)
    world = bpy.data.worlds.get("S600_World") or bpy.data.worlds.new("S600_World")
    scene().world = world
    if hasattr(world, "use_nodes") and not world.use_nodes:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(coord.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.40, (0.10, 0.10, 0.11, 1)
    els[1].position, els[1].color = 0.56, (0.85, 0.85, 0.87, 1)
    els.new(0.75).color = (0.45, 0.45, 0.47, 1)
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.8
    nt.links.new(bg.outputs[0], out.inputs["Surface"])


def render_view(view, path, res=(800, 450), samples=16, engine="EEVEE"):
    studio()
    sc = scene()
    cam = bpy.data.objects["S600_Camera"]
    loc, target, lens, kind = VIEWS[view]
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.type = kind
    if kind == "ORTHO":
        cam.data.ortho_scale = lens
    else:
        cam.data.lens = lens
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    if engine == "WORKBENCH":
        sc.render.engine = "BLENDER_WORKBENCH"
        sc.display.shading.color_type = "MATERIAL"
        sc.display.shading.light = "STUDIO"
    else:
        sc.render.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = samples
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=sc.name)
    return path


def contact_sheet(paths, out_path, cols=2):
    import numpy as np

    imgs = []
    for p in paths:
        img = bpy.data.images.load(p, check_existing=False)
        w, h = img.size
        imgs.append(np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4))
        bpy.data.images.remove(img)
    h, w = imgs[0].shape[:2]
    rows = (len(imgs) + cols - 1) // cols
    sheet = np.zeros((rows * h, cols * w, 4), dtype=np.float32)
    sheet[..., 3] = 1.0
    for i, a in enumerate(imgs):
        r, c = rows - 1 - i // cols, i % cols
        sheet[r * h : (r + 1) * h, c * w : (c + 1) * w] = a
    out = bpy.data.images.new("S600_sheet", cols * w, rows * h)
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw = out_path
    out.file_format = "PNG"
    out.save()
    bpy.data.images.remove(out)
    return out_path


def render_set(prefix, views, res=(800, 450)):
    import os

    d = os.path.join(REF_DIR, "renders")
    paths = [render_view(v, os.path.join(d, f"{prefix}_{v}.png"), res) for v in views]
    return contact_sheet(paths, os.path.join(d, f"{prefix}_sheet.png"))


# ---------------------------------------------------------------------------
# Stages

STAGE_ORDER = ["body", "parts"]


def run(stages):
    if "all" in stages:
        stages = STAGE_ORDER
    mats = materials()
    report = {}
    if "body" in stages:
        for obj in list(collection().objects):
            remove_object(obj.name)
        body = build_body(mats)
        report["body_tris"] = sum(len(p.vertices) - 2 for p in body.data.polygons)
        reference_board()
    if "parts" in stages:
        body = bpy.data.objects["Body"]
        cut_arches(mats, body)
        for fn in (build_front, build_rear, build_glass, build_fittings, build_wheels):
            fn(mats)
        split_body(mats)
        build_chassis_and_collision(mats)
        assemble()
    deps = depsgraph()
    tris = 0
    for obj in collection().objects:
        if obj.type == "MESH" and not obj.name.startswith("Collision"):
            ev = obj.evaluated_get(deps).to_mesh()
            ev.calc_loop_triangles()
            tris += len(ev.loop_triangles)
            obj.evaluated_get(deps).to_mesh_clear()
    report["exterior_tris"] = tris
    return report


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    st = argv[argv.index("--stages") + 1].split(",") if "--stages" in argv else ["all"]
    print(run(st))
elif __name__ == "s600_live":
    result = run(globals().get("STAGES", ["all"]))
