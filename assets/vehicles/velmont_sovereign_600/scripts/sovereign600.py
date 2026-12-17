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
XF, XR = 2.55, -2.62  # 5.17 m; overhangs 0.98 / 1.05 (executive SUV class)
AXF, AXR = 1.63, -1.52  # GLS-class split: short front overhang 0.92, long rear 1.10
WHEEL_R = 0.41
TRACK = 0.85
ARCH_R = 0.455  # ~0.045 m tyre-to-arch gap

ROWS = 23  # samples per half cross-section
# control segment sample counts -> row index of each control point
SEG_COUNTS = [2, 1, 1, 2, 2, 2, 1, 1, 1, 4, 1, 2, 2]
CREASE_CTRL = [0, 3, 4, 6, 8, 11, 13]  # spline pieces break here (sharp lines)
CTRL_ROW = [0]
for _n in SEG_COUNTS:
    CTRL_ROW.append(CTRL_ROW[-1] + _n)
R_ROCKER, R_LOWER, R_SHOULDER, R_BELT, R_GLASS0, R_GLASS1, R_ROOFEDGE = 4, 6, 10, 12, 13, 17, 18
SHARP_ROWS = {R_ROCKER, R_LOWER, R_SHOULDER, R_BELT, R_ROOFEDGE}

# Regions (face attribute "region")
MAIN, HOOD, FBUMPER, RBUMPER, TAILGATE, DOOR_FL, DOOR_FR, DOOR_RL, DOOR_RR = range(9)
REGION_NAMES = ["Body_Main", "Hood", "FrontBumper", "RearBumper", "Tailgate", "Door_FL", "Door_FR", "Door_RL", "Door_RR"]

# Panel layout along X
X_COWL = 1.00  # windshield base ~0.58 m behind the front axle: long hood
DOOR_F = (-0.06, 1.06)
DOOR_R = (-1.03, -0.06)
X_FBUMP, X_RBUMP = 2.08, -2.10
WINDOWS = {"F": (0.0, 1.02), "R": (-0.98, -0.13), "Q": (-2.20, -1.12)}
# (rear edge bottom, rear edge top, front edge bottom, front edge top): A and D pillars lean
WINDOW_SHAPE = {"F": (0.0, 0.0, 1.0, 0.24), "R": (-0.98, -0.98, -0.13, -0.13), "Q": (-2.22, -1.97, -1.12, -1.12)}  # D-pillar leans forward
BLACK_GREENHOUSE = (-2.22, 1.02)  # chrome window sill span
WINDSHIELD = (0.15, 1.00)
REAR_GLASS = (-2.49, -2.24)  # tailgate glass, down to just above the lamps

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


Z_BOT = Curve([(XR, 0.40), (-2.35, 0.30), (-2.05, 0.22), (2.0, 0.22), (2.3, 0.25), (XF, 0.27)])
Z_ROCK = Curve([(XR, 0.50), (-2.3, 0.42), (-2.0, 0.38), (2.0, 0.38), (2.3, 0.38), (XF, 0.38)])
Z_LOWER = Curve([(XR, 0.70), (-1.6, 0.66), (0.0, 0.62), (1.6, 0.58), (XF, 0.56)])  # lower door line, rising rearward
# tall body, shallow glass: belt ~1.25 m, roof 1.84 m
Z_SHOULDER = Curve([(XR, 1.10), (-2.0, 1.16), (0.0, 1.145), (1.6, 1.075), (XF, 0.99)])  # ~12 cm under the glass
Z_BELT = Curve([(XR, 1.24), (-2.3, 1.29), (-1.9, 1.30), (-1.0, 1.285), (0.0, 1.265), (1.0, 1.235), (1.6, 1.18), (2.2, 1.11), (XF, 1.07)])
Z_TOP = Curve(
    [
        (XR, 1.29),
        (-2.50, 1.32),
        (-2.42, 1.45),
        (-2.32, 1.63),
        (-2.22, 1.77),  # roof runs long; upright executive tailgate glass (~58 deg)
        (-2.05, 1.81),
        (-1.6, 1.83),
        (-0.6, 1.84),
        (0.0, 1.84),
        (0.15, 1.815),  # windshield top
        (0.35, 1.70),
        (0.65, 1.47),
        (1.00, 1.25),  # cowl: windshield ~33 deg
        (1.3, 1.228),
        (1.8, 1.18),
        (2.2, 1.12),
        (XF, 1.08),  # hood falls to a low rounded nose
    ]
)
W_MAX = Curve(
    [
        (XR, 0.965),
        (-2.3, 0.975),
        (AXR - 0.55, 0.978),
        (AXR, 0.992),  # gentle haunch; the flare lip is built in by arch_flare()
        (AXR + 0.55, 0.978),
        (0.0, 0.978),
        (AXF - 0.55, 0.978),
        (AXF, 0.992),
        (AXF + 0.45, 0.978),
        (XF, 0.96),
    ]
)
W_ROOF = Curve([(XR, 0.62), (-2.2, 0.70), (-1.0, 0.74), (0.3, 0.745), (1.2, 0.78), (XF, 0.80)])
# Fascia lean: where the end faces sit, by height (bumper proud, grille/hood edge set back)
X_FRONT_AT_Z = Curve([(0.25, 2.40), (0.45, 2.47), (0.62, 2.47), (0.75, 2.45), (0.95, 2.425), (1.08, 2.365)])  # rounded nose
# Plan bow of the end faces: how far the centre sits ahead of the corners, by height
BOW_FRONT = Curve([(0.25, 0.05), (0.45, 0.10), (0.70, 0.095), (0.95, 0.07), (1.10, 0.04)])
BOW_REAR = Curve([(0.35, 0.04), (0.6, 0.06), (1.0, 0.055), (1.3, 0.035)])
CAP_COLS = 6
X_REAR_AT_Z = Curve([(0.38, -2.51), (0.6, -2.57), (1.0, -2.565), (1.3, -2.53)])

R_FRONT, R_REAR = 0.34, 0.24  # end rounding length
END = {  # plan corner radius, top roll, bottom lift
    "front": (0.18, 0.045, 0.04),  # squarer plan corners: room for the lamp face  # tighter hood front edge
    "rear": (0.20, 0.03, 0.06),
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
    zl = Z_LOWER(x)
    wr = W_ROOF(x)
    lower = [
        (0.0, zb),
        (w - 0.20, zb),
        (w - 0.07, zb + 0.07),
        (w - 0.03, zr),  # rocker crease
        (w - 0.020, zl),  # lower character line: surface below steps in
        (w - 0.008, zl + 0.5 * (zs - zl)),  # door belly: tucked under the shoulder
        (w, zs),  # shoulder crease: the widest, sharpest highlight on the side
        (w - 0.032, zs + 0.55 * (zbt - zs)),
        (w - 0.055, zbt),  # beltline
    ]
    green = [
        (w - 0.09, zbt + 0.015),
        (wr + 0.03, zt - 0.085),  # tumblehome: glass leans in
        (wr, zt - 0.045),  # roof edge
        (wr * 0.55, zt - 0.008),
        (0.0, zt),
    ]
    rise = zt - zbt
    hood = [  # shut line inboard of the fender peak, twin raised ridges, soft centre
        (w - 0.20, zbt - 0.008),
        (0.54, zt - 0.003),
        (0.40, zt + 0.006),
        (0.20, zt + 0.001),
        (0.0, zt + 0.003),
    ]
    g = smoothstep((zt - zbt - 0.06) / 0.55)
    upper = [(lerp(h[0], gr[0], g), lerp(h[1], gr[1], g)) for h, gr in zip(hood, green)]
    return lower + upper, g


def _catmull(p0, p1, p2, p3, t):
    """Centripetal Catmull-Rom (alpha 0.5): never overshoots on unevenly spaced points."""
    def tj(ti, a, b):
        return ti + max(1e-6, math.hypot(b[0] - a[0], b[1] - a[1])) ** 0.5

    t0 = 0.0
    t1 = tj(t0, p0, p1)
    t2 = tj(t1, p1, p2)
    t3 = tj(t2, p2, p3)
    u = t1 + (t2 - t1) * t

    def mix(a, b, ta, tb):
        k = (u - ta) / (tb - ta)
        return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)

    a1, a2, a3 = mix(p0, p1, t0, t1), mix(p1, p2, t1, t2), mix(p2, p3, t2, t3)
    b1, b2 = mix(a1, a2, t0, t2), mix(a2, a3, t1, t3)
    return mix(b1, b2, t1, t2)


def sample_section(ctrl, g=1.0):
    # over the hood (g ~ 0) the roof-edge crease would kink the ridge: sample it as one smooth piece
    creases = CREASE_CTRL if g > 0.5 else [k for k in CREASE_CTRL if k != 11]
    rows = []
    for c in range(len(ctrl) - 1):
        lo = max(k for k in creases if k <= c)
        hi = min(k for k in creases if k > c)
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


FLARE_H, FLARE_W, FLARE_OFF = 0.0, 0.065, 0.04  # section flare off: arch_flare_pass() shapes the arches on a denser mesh
ARCH_FLARE_H = 0.03  # flare height at the arch edge
ARCH_FLARE_FLAT = 0.03  # plateau width beyond the cut
ARCH_FLARE_FALL = 0.075  # roll-off back into the panel


def arch_flare(x, k, y, z):
    """Pushes side rows outward in a smooth band just outside each wheel opening."""
    if not (1 <= k <= R_BELT) or z < 0.12:
        return (y, z)
    bump = 0.0
    for ax in (AXF, AXR):
        d = math.hypot(x - ax, z - WHEEL_R)
        bump = max(bump, FLARE_H * math.exp(-(((d - (ARCH_R + FLARE_OFF)) / FLARE_W) ** 2)))
    return (y + bump, z)


def section(x):
    """Final 3D points (x, y, z) of the +Y half section at nominal station x."""
    ctrl, g = control_section(x)
    rows = sample_section(ctrl, g)
    rows = [arch_flare(x, k, y, z) for k, (y, z) in enumerate(rows)]
    which, f = end_factor(x)
    w = W_MAX(x)
    out = []
    for k, (y, z) in enumerate(rows):
        px = x
        if which:
            corner, roll, lift = END[which]
            y = y - f * corner * (y / w)
            if k >= R_SHOULDER:
                z -= f * roll  # fender top and hood roll together: no pillow over the lamps
            elif k > 6:
                z -= f * roll * (k - 6) / (R_SHOULDER - 6)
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
    xs = {x for x in xs if all(abs(x - ax) > 0.66 for ax in (AXF, AXR))}
    for ax in (AXF, AXR):
        xs.update(ax + 0.66 * (i / 11) for i in range(-11, 12))  # 0.06 m spacing over the arch
    for d in (0.35, 0.6, 0.78, 0.9, 0.97, 1.0):
        xs.add(XF - R_FRONT + d * R_FRONT)
        xs.add(XR + R_REAR - d * R_REAR)
    keys = [X_COWL, *DOOR_F, *DOOR_R, X_FBUMP, X_RBUMP, *WINDSHIELD, *REAR_GLASS]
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
    mat.diffuse_color = (*view, alpha)
    if alpha < 1.0 and hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"  # smooth transparency (dithered is noisy at low samples)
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
        "chrome": material("S600_Chrome", (0.95, 0.95, 0.96), 1.0, 0.06),
        "brushed": material("S600_BrushedMetal", (0.6, 0.6, 0.62), 1.0, 0.35),
        "trim": material("S600_GlossBlackPlastic", (0.012, 0.012, 0.014), 0.0, 0.25, 0.6),
        "matte": material("S600_MattePlastic", (0.02, 0.02, 0.022), 0.0, 0.7),
        "rubber": material("S600_Rubber", (0.022, 0.022, 0.024), 0.0, 0.88),
        "glass": material("S600_TintedGlass", (0.006, 0.008, 0.01), 0.0, 0.03, 1.0),
        "lens": material("S600_LampLens", (0.85, 0.88, 0.92), 0.0, 0.0, 0.0, alpha=0.08),  # clear polycarbonate
        "led_amber": material("S600_LED_Amber", (0.6, 0.3, 0), 0.0, 0.2, emit=(1.0, 0.45, 0.02), strength=6.0),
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
    if k >= R_ROOFEDGE and xm <= REAR_GLASS[1]:
        return TAILGATE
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
    if k >= R_ROOFEDGE + 1 and (WINDSHIELD[0] <= xm <= WINDSHIELD[1] or REAR_GLASS[0] <= xm <= REAR_GLASS[1]):
        return M_TRIM  # under the windshield; rows 18-19 stay painted: visible A-pillars
    if k >= R_GLASS0 + 3 and REAR_GLASS[0] <= xm <= REAR_GLASS[1]:
        return M_TRIM  # tailgate glass runs out toward the D-pillars: slim painted pillars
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


def bow_at(which, z, kf):
    """Plan bow of an end face at height z / fractional row kf (fades out at bottom and top)."""
    b = (BOW_FRONT if which == "front" else BOW_REAR)(z)
    # fades out below the hood shut line: the hood's top band stays clean (no plan ripple)
    return b * max(0.0, min(1.0, (kf - 1) / 2)) * max(0.0, min(1.0, (R_BELT + 0.5 - kf) / 2.5))


def cap_point(which, ring, k, s):
    p = ring[k]
    sign = 1 if which == "front" else -1
    return Vector((p.x + sign * bow_at(which, p.z, k) * (1 - s * s), s * p.y, p.z))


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
            if k == R_ROOFEDGE and xs[i] >= X_COWL - 0.05:
                continue  # hood ridge stays soft
            sharp += [(vert(i, k, 1), vert(i + 1, k, 1)), (vert(i, k, -1), vert(i + 1, k, -1))]

    # End caps: a bowed surface from the outer ring to the centre line (round in plan)
    for which, i in (("front", len(xs) - 1), ("rear", 0)):
        ring = secs[i]
        cols = [j / CAP_COLS for j in range(CAP_COLS, -1, -1)]  # s = 1 (ring) .. 0 (centre)
        cap_v = {}

        def cvert(k, j, side):
            if j == 0:
                return vert(i, k, side)
            if k in (0, ROWS - 1):
                return vert(i, k, 1)
            if j == CAP_COLS:
                side = 1
            if k == 1 and j == CAP_COLS:
                return vert(i, 0, 1)  # bottom centre closes onto row 0
            key = (k, j, side)
            if key not in cap_v:
                p = cap_point(which, ring, k, cols[j])
                cap_v[key] = bm.verts.new((p.x, p.y * side, p.z))
            return cap_v[key]

        for k in range(1, ROWS - 1):
            for j in range(CAP_COLS):
                for side in (1, -1):
                    quad = list(dict.fromkeys([cvert(k, j, side), cvert(k + 1, j, side), cvert(k + 1, j + 1, side), cvert(k, j + 1, side)]))
                    if len(quad) < 3:
                        continue
                    if (which == "front") != (side > 0):
                        quad.reverse()
                    uvs = [(v.co.y * 0.5 + 0.5, v.co.z / 2.0) for v in quad]
                    add_face(quad, face_region(0, k, side, cap=which), face_material(0, k, cap=which), uvs)
            sharp += [(vert(i, k, 1), vert(i, k + 1, 1)), (vert(i, k, -1), vert(i, k + 1, -1))]
        for j in range(CAP_COLS):  # close the bottom between row 0 and the cap's first row
            for side in (1, -1):
                tri = list(dict.fromkeys([vert(i, 0, 1), cvert(1, j + 1, side), cvert(1, j, side)]))
                if len(tri) == 3:
                    if (which == "front") != (side > 0):
                        tri.reverse()
                    add_face(tri, face_region(0, 1, side, cap=which), M_TRIM, [(0, 0)] * 3)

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
    bow = bow_at(which, z, k + t) * (1 - s * s)
    return Vector((p.x + sign * (bow + off), p.y * s, z))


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

GZ0, GZ1 = 0.60, 0.985  # wide, low grille: about 1.2 m x 0.39 m
G_HALF_BOT, G_HALF_TOP = 0.535, 0.605  # sides bow out and narrow toward the bottom
G_RB, G_RT = 0.15, 0.07  # big lower corners, tight upper corners
FRONT_T0 = 0.8  # fascia parameter t: 0..FRONT_T0 lies on the end cap, beyond wraps round the corner
FRONT_WRAP_BACK = 0.46  # how far back along the fender the wrap runs


def g_side(z):
    t = max(0.0, min(1.0, (z - GZ0) / (GZ1 - GZ0)))
    return lerp(G_HALF_BOT, G_HALF_TOP, t ** 0.7) + 0.012 * math.sin(math.pi * t)


def grille_half(z, inset=0.0):
    """Half width of the grille opening at height z, rounded corners, shrunk by inset."""
    z0, z1 = GZ0 + inset, GZ1 - inset
    if z < z0 or z > z1:
        return 0.0
    hw = g_side(z) - inset
    rb, rt = max(0.01, G_RB - inset), max(0.01, G_RT - inset)
    if z < z0 + rb:
        dz = z0 + rb - z
        hw = hw - rb + math.sqrt(max(0.0, rb * rb - dz * dz))
    elif z > z1 - rt:
        dz = z - (z1 - rt)
        hw = hw - rt + math.sqrt(max(0.0, rt * rt - dz * dz))
    return hw


def grille_loop(inset, n=28):
    zs = [GZ0 + inset + (GZ1 - GZ0 - 2 * inset) * (1 - math.cos(math.pi * u)) / 2 for u in span(0, 1, n)]
    return [(grille_half(z, inset), z) for z in zs] + [(-grille_half(z, inset), z) for z in reversed(zs)]


def grille_x(y, z, depth):
    """Grille surface = the fascia surface itself (integrated), plus depth."""
    hw = cap_halfwidth("front", z)
    return cap_pt("front", z, max(-1.0, min(1.0, y / hw))).x + depth


def front_pt(t, z, off=0.0):
    """Fascia point: t in -1..1; |t| <= FRONT_T0 sits on the end cap, beyond it wraps back along the fender."""
    sd = 1 if t >= 0 else -1
    a = abs(t)
    if a <= FRONT_T0:
        return cap_pt("front", z, sd * a / FRONT_T0, off)
    x = lerp(stations()[-1], XF - FRONT_WRAP_BACK, (a - FRONT_T0) / (1 - FRONT_T0))
    return side_at(x, z, sd, off)


def t_of_y(y, z):
    return FRONT_T0 * y / cap_halfwidth("front", z)


def hl_zr(u):
    """Headlight bottom / top along its run: tall inner end, bottom sweeping up toward the tail."""
    return lerp(0.815, 0.915, u ** 1.3), lerp(1.0, 0.978, u)


def hl_path(sd, u, z, off):
    return front_pt(sd * lerp(t_of_y(0.64, 0.92), 1.0, u), z, off)


def hl_normal(sd, u, z):
    return (hl_path(sd, u, z, 0.01) - hl_path(sd, u, z, 0.0)) / 0.01


HL_US = span(0.0, 1.0, 16)


def hl_rim(sd, off):
    us = HL_US
    return (
        [hl_path(sd, u, hl_zr(u)[0], off) for u in us]
        + [hl_path(sd, 1.0, lerp(hl_zr(1.0)[0], hl_zr(1.0)[1], v), off) for v in span(0, 1, 4)[1:]]
        + [hl_path(sd, u, hl_zr(u)[1], off) for u in reversed(us[:-1])]
        + [hl_path(sd, 0.0, lerp(hl_zr(0.0)[0], hl_zr(0.0)[1], v), off) for v in span(1, 0, 6)[1:-1]]
    )


HL_DEPTH = 0.035  # housing recess behind the body surface


def build_front(mats):
    chrome, trim, matte, lens, white, silver = range(6)
    slots = [mats[k] for k in ("chrome", "trim", "matte", "lens", "led_white", "silver")]
    out = {}

    # Grille: dark field, fine vertical chrome bars, thick polished surround, wordmark on the top bar
    bm = bmesh.new()
    rows = []
    for z in span(GZ0 + 0.012, GZ1 - 0.012, 15):
        hw = grille_half(z, 0.012)
        rows.append([Vector((grille_x(y, z, -0.01), y, z)) for y in span(-hw, hw, 21)])
    patch(bm, rows, trim)
    n_bars = 27
    inset = 0.03
    for i in range(n_bars):
        y = -0.57 + 1.14 * (i + 0.5) / n_bars
        zs = [z for z in span(GZ0, GZ1, 80) if grille_half(z, inset) >= abs(y)]
        if len(zs) < 2:
            continue
        pts = [Vector((grille_x(y, z, 0.012), y, z)) for z in span(zs[0], zs[-1], 6)]
        centre = i == n_bars // 2
        tube(bm, pts, 0.012, 0.0055 if centre else 0.004, (1, 0, 0), chrome)
    outline = [Vector((grille_x(y, z, 0.018), y, z)) for y, z in grille_loop(0.0)]
    tube(bm, outline, 0.022, 0.024, (1, 0, 0), chrome, closed=True)
    text_into(bm, "VELMONT", 0.026, Matrix.Translation(Vector((grille_x(0, GZ1, 0.042), 0, GZ1 - 0.001))) @ FACE_FRONT, trim)
    out["Grille"] = to_object("Grille", bm, slots)

    # Standing hood ornament: Velmont V on a short stem, set back from the nose
    bm = bmesh.new()
    xo = XF - 0.16
    top = surf(xo, ROWS - 1)
    tube(bm, [top, top + Vector((0, 0, 0.04))], 0.006, 0.006, (1, 0, 0), chrome)
    emblem(bm, top + Vector((0, 0, 0.085)), 1, 0.07, chrome)
    out["Emblem_Front"] = to_object("Emblem_Front", bm, slots)

    # Headlights: recessed housings in a real body opening, near-flush domed lens over chrome internals
    for sd, name in ((1, "Headlight_L"), (-1, "Headlight_R")):
        bm = bmesh.new()

        def path(u, z, off, sd=sd):
            return hl_path(sd, u, z, off)

        zr, us = hl_zr, HL_US

        def layer(off_fn, nv=6):
            return [[path(u, lerp(zr(u)[0], zr(u)[1], v), off_fn(v)) for v in span(0, 1, nv)] for u in us]

        patch(bm, layer(lambda v: -HL_DEPTH), trim)  # black housing floor
        inner, outer = hl_rim(sd, -HL_DEPTH), hl_rim(sd, 0.0015)
        vi = [bm.verts.new(p) for p in inner]
        vo = [bm.verts.new(p) for p in outer]
        for a in range(len(vi)):  # housing walls fill the body opening
            b = (a + 1) % len(vi)
            f = bm.faces.new((vi[a], vi[b], vo[b], vo[a]))
            f.material_index = trim
        patch(bm, layer(lambda v: 0.003 + 0.009 * math.sin(math.pi * v), 7), lens)  # domed clear lens, flush at the edge
        tube(bm, hl_rim(sd, 0.002), 0.0025, 0.003, (1, 0, 0), chrome, closed=True)  # fine chrome lens bead

        def frame(u, zc, half_h, off, a, b, mat):
            n = hl_normal(sd, u, zc)
            tube(bm, [path(u, zc - half_h, off), path(u, zc + half_h, off)], a, b, tuple(n), mat)

        for u in (0.05, 0.15, 0.25):  # three vertical LED modules: black cup, chrome frame, bright lozenge
            zb, zt = zr(u)
            zc = (zb + zt) / 2 - 0.008
            frame(u, zc, 0.05, -0.024, 0.008, 0.019, trim)
            frame(u, zc, 0.055, -0.014, 0.0025, 0.022, chrome)
            frame(u, zc, 0.042, -0.01, 0.003, 0.0095, white)
        u = 0.4  # main projector: stepped chrome cup + lens, built square to the local surface
        zc = sum(zr(u)) / 2 - 0.004
        n = hl_normal(sd, u, zc).normalized()
        e1 = n.orthogonal().normalized()
        e2 = n.cross(e1).normalized()
        c = path(u, zc, -HL_DEPTH)
        for r, d, w in ((0.042, 0.012, 0.007), (0.032, 0.022, 0.004)):
            ring = [c + n * d + (e1 * math.cos(a) + e2 * math.sin(a)) * r for a in span(0, 2 * math.pi, 21)[:-1]]
            tube(bm, ring, 0.006, w, tuple(n), chrome, closed=True)
        disc = [bm.verts.new(c + n * 0.026 + (e1 * math.cos(a) + e2 * math.sin(a)) * 0.028) for a in span(0, 2 * math.pi, 21)[:-1]]
        f = bm.faces.new(disc)
        f.material_index = white
        if f.normal.dot(n) < 0:
            f.normal_flip()
        for v in (0.32, 0.62):  # outer tail: two thin chrome blades running back to the tip
            tube(bm, [path(u2, lerp(zr(u2)[0], zr(u2)[1], v), -0.016) for u2 in span(0.5, 0.95, 8)], 0.003, 0.004, (1, 0, 0), chrome)
        # Velmont signature DRL: eyebrow just inside the lens top, hooking down the inner end
        brow = [path(u, zr(u)[1] - 0.012, -0.006) for u in us]
        fang = [path(0.0, z, -0.006) for z in span(zr(0)[1] - 0.012, zr(0)[0] + 0.02, 5)]
        tube(bm, list(reversed(brow)) + fang[1:], 0.0045, 0.004, (1, 0, 0), white)
        out[name] = to_object(name, bm, slots)

    # Lower fascia: full-width diamond mesh (thin centre band, taller side pods), chrome on the pod tops
    # and outer edges, silver skid plate with three openings, parking sensors
    bm = bmesh.new()
    Q = 0.95  # mesh space: q in -Q..Q maps to t = q / Q

    def i_top(q):
        return lerp(0.565, 0.665, smoothstep((abs(q) - 0.40) / 0.22)) - 0.03 * smoothstep((abs(q) - 0.82) / 0.13)

    def i_bot(q):
        return lerp(0.525, 0.40, smoothstep((abs(q) - 0.34) / 0.16)) + 0.03 * smoothstep((abs(q) - 0.85) / 0.1)

    def fp(q, z, off):
        return front_pt(q / Q * 0.995, z, off)

    qs = span(-Q, Q, 41)
    patch(bm, [[fp(q, lerp(i_bot(q), i_top(q), v), 0.0015) for q in qs] for v in span(0, 1, 4)], matte)
    pitch = 0.045
    for sign in (1, -1):
        c = -Q - 0.5
        while c < Q + 0.5:
            seg = []
            for q in span(-Q, Q, 110):
                z = sign * (q - c) * 0.42 + 0.53
                if i_bot(q) + 0.006 < z < i_top(q) - 0.006:
                    seg.append(fp(q, z, 0.006))
                    continue
                if len(seg) >= 2:
                    tube(bm, seg, 0.0032, 0.0035, (1, 0, 0), chrome, cap=False)
                seg = []
            if len(seg) >= 2:
                tube(bm, seg, 0.0032, 0.0035, (1, 0, 0), chrome, cap=False)
            c += pitch
    for sd in (1, -1):  # chrome: along each pod top, round the outer corner, down the outer edge
        qa = [sd * q for q in span(0.40, Q, 22)]
        line = [fp(q, i_top(q) + 0.008, 0.012) for q in qa]
        line += [fp(sd * Q, z, 0.012) for z in span(i_top(Q), i_bot(Q) + 0.02, 5)[1:]]
        tube(bm, line, 0.009, 0.011, (1, 0, 0), chrome)
    # skid plate: silver band, three dark openings with chrome lips
    S0, S1 = 0.285, 0.39
    patch(bm, [[cap_pt("front", z, s, 0.012) for s in span(-0.86, 0.86, 25)] for z in span(S0, S1, 4)], silver)
    tube(bm, [cap_pt("front", S1, s, 0.016) for s in span(-0.86, 0.86, 25)], 0.004, 0.006, (1, 0, 0), chrome)
    for s0, s1 in ((-0.80, -0.30), (-0.24, 0.24), (0.30, 0.80)):
        patch(bm, [[cap_pt("front", z, s, 0.014) for s in span(s0, s1, 8)] for z in span(0.30, 0.355, 3)], matte)
        tube(bm, [cap_pt("front", 0.30, s, 0.017) for s in span(s0, s1, 8)], 0.004, 0.006, (1, 0, 0), chrome)
    for q in (-0.86, -0.62, 0.62, 0.86):  # parking sensors on the bumper face above the pods
        c3 = fp(q, 0.70, 0.002)
        ring = [c3 + Vector((0, 0.016 * math.cos(a), 0.016 * math.sin(a))) for a in span(0, 2 * math.pi, 13)[:-1]]
        vs = [bm.verts.new(p) for p in ring]
        bm.faces.new(vs).material_index = trim
    out["FrontBumper_Trim"] = to_object("FrontBumper_Trim", bm, slots)
    return out


# ---------------------------------------------------------------------------
# Rear: taillights, lettering, plate recess, chrome, exhaust surrounds, spoiler


def build_rear(mats):
    chrome, trim, matte, red_lens, red, silver, brushed = range(7)
    slots = [mats[k] for k in ("chrome", "trim", "matte", "red_lens", "led_red", "silver", "brushed")]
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
        z0, z1 = 1.10, 1.215
        grid = [[path(u, z, 0.008) for z in span(z0 + 0.01 * u, z1 - 0.01 * u, 4)] for u in us]
        patch(bm, grid, red_lens, flip=sd > 0)
        for j, dz in enumerate((0.075, 0.045, 0.015)):  # stepped LED bars
            u0 = 0.06 * j
            tube(bm, [path(u, z0 + dz + 0.005, 0.014) for u in span(u0, 0.96, 10)], 0.0045, 0.004, (-1, 0, 0), red)
        bez = [path(u, z0 - 0.004 + 0.01 * u, 0.01) for u in us] + [path(u, z1 + 0.004 - 0.01 * u, 0.01) for u in reversed(us)]
        tube(bm, bez, 0.005, 0.005, (-1, 0, 0), chrome, closed=True)
        out[name] = to_object(name, bm, slots)

    bm = bmesh.new()
    hw = cap_halfwidth("rear", 1.095)
    tube(bm, [cap_pt("rear", 1.095, s, 0.014) for s in span(-0.41 / hw, 0.41 / hw, 15)], 0.009, 0.012, (-1, 0, 0), chrome)  # bar joining the lamps
    emblem(bm, cap_pt("rear", 1.27, 0.0, 0.012), -1, 0.05, chrome)
    text_into(bm, "VELMONT", 0.028, Matrix.Translation(cap_pt("rear", 1.25, 0.56, 0.024)) @ FACE_REAR, chrome)
    text_into(bm, "SOVEREIGN 600", 0.02, Matrix.Translation(cap_pt("rear", 1.25, -0.56, 0.03)) @ FACE_REAR, chrome)
    # plate recess on the tailgate, right under the bar
    patch(bm, [[cap_pt("rear", z, s, 0.003) for s in span(-0.27, 0.27, 7)] for z in span(0.93, 1.065, 3)], matte, flip=True)
    # bumper: chrome strip with red reflectors at the ends
    tube(bm, [cap_pt("rear", 0.80, s, 0.012) for s in span(-0.9, 0.9, 21)], 0.008, 0.012, (-1, 0, 0), chrome)
    for sd in (1, -1):
        patch(bm, [[cap_pt("rear", z, sd * s, 0.022) for s in span(0.70, 0.88, 4)] for z in (0.792, 0.808)], red_lens, flip=sd > 0)
    # chrome diffuser with two large trapezoid outlets
    D0, D1 = 0.41, 0.56
    patch(bm, [[cap_pt("rear", z, s, 0.01) for s in span(-0.84, 0.84, 25)] for z in span(D0, D1, 4)], brushed, flip=True)
    tube(bm, [cap_pt("rear", D1, s, 0.014) for s in span(-0.84, 0.84, 25)], 0.004, 0.006, (-1, 0, 0), chrome)  # polished top lip
    for sd in (1, -1):  # two large trapezoid outlets, built on the surface so they sit proud of the panel
        zc, sc = 0.483, sd * 0.6
        hw = cap_halfwidth("rear", zc)

        def op(ny, nz, off, w, h):
            sy = (abs(ny) ** 0.25) * (1 if ny >= 0 else -1)
            sz = (abs(nz) ** 0.25) * (1 if nz >= 0 else -1)
            taper = 1.0 - 0.12 * (sz + 1) / 2  # narrower at the top
            return cap_pt("rear", zc + sz * h, sc + sy * w * taper / hw, off)

        angs = span(0, 2 * math.pi, 29)[:-1]
        loop = [op(math.cos(a), math.sin(a), 0.03, 0.125, 0.048) for a in angs]
        tube(bm, loop, 0.012, 0.012, (-1, 0, 0), chrome, closed=True)
        hole = [bm.verts.new(op(math.cos(a), math.sin(a), 0.026, 0.108, 0.034)) for a in angs]
        f = bm.faces.new(hole)
        f.material_index = trim
        if f.normal.x > 0:
            f.normal_flip()
        for y in span(-0.08, 0.08, 4):  # inner fins
            tube(bm, [cap_pt("rear", zc - 0.026, sc + y / hw, 0.028), cap_pt("rear", zc + 0.026, sc + y / hw, 0.028)], 0.006, 0.002, (-1, 0, 0), brushed)
    out["Rear_Trim"] = to_object("Rear_Trim", bm, slots)

    # roof spoiler: thin blade over the tailgate glass
    bm = bmesh.new()
    x0 = REAR_GLASS[1] - 0.02
    wr = W_ROOF(x0)
    pts = []
    for y in span(-wr + 0.04, wr - 0.04, 11):
        r = ROWS - 1 - abs(y) / wr * (ROWS - 1 - R_ROOFEDGE)
        p = surf(x0, r, 1 if y >= 0 else -1)
        pts.append(Vector((p.x - 0.05, y, p.z + 0.006)))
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
            tube(bm, edge, 0.004, 0.004, (0, sd, 0), trim, closed=True)  # rubber seal
            nm = names[key].replace("_F", "_F" + sfx).replace("_R", "_R" + sfx) if key != "Q" else "Window_Q" + sfx
            out[nm] = to_object(nm, bm, slots)
    # one continuous chrome surround round the whole side glass, corners rounded (Chaikin)
    bm = bmesh.new()
    e0, e1 = r0 - 0.15, r1 + 0.2
    F, Q = WINDOW_SHAPE["F"], WINDOW_SHAPE["Q"]
    for sd in (1, -1):
        loop = (
            [window_pt(F, 1, v, e0, e1, sd, 0.008) for v in span(0, 1, 8)]  # up the A-pillar
            + [surf(x, e1, sd) + surf_n(x, e1, sd) * 0.008 for x in span(F[3] - 0.04, Q[1] + 0.04, 30)]  # along the roof
            + [window_pt(Q, 0, v, e0, e1, sd, 0.008) for v in span(1, 0, 8)]  # down the swept D-pillar
            + [surf(x, e0, sd) + surf_n(x, e0, sd) * 0.008 for x in span(Q[0] + 0.04, F[2] - 0.04, 30)]  # belt line
        )
        for _ in range(2):
            n = len(loop)
            loop = [q for i in range(n) for q in (loop[i].lerp(loop[(i + 1) % n], 0.25), loop[i].lerp(loop[(i + 1) % n], 0.75))]
        tube(bm, loop, 0.004, 0.009, (0, sd, 0), chrome, closed=True)
        R = WINDOW_SHAPE["R"]
        grid = [[window_pt((R[2], R[3], F[0], F[1]), u, v, e0 + 0.15, e1 - 0.2, sd, 0.007) for v in span(0, 1, 4)] for u in span(0.15, 0.85, 3)]
        patch(bm, grid, chrome, flip=sd < 0)  # bright B-pillar applique
    out["DLO_Chrome"] = to_object("DLO_Chrome", bm, slots)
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
    def across(x0, x1, r_edge, nx=7):
        grid = []
        for x in span(x0, x1, nx):
            row = []
            for s in span(-1, 1, 13):
                r = ROWS - 1 - abs(s) * (ROWS - 1 - r_edge)
                sd = 1 if s >= 0 else -1
                row.append(surf(x, r, sd) + surf_n(x, r, sd) * 0.004)
            grid.append(row)
        return grid

    bm = bmesh.new()
    patch(bm, across(REAR_GLASS[0] + 0.02, REAR_GLASS[1] - 0.01, R_GLASS0 + 3.4), glass)  # near full-width tailgate glass
    out["RearWindow"] = to_object("RearWindow", bm, slots)
    bm = bmesh.new()
    patch(bm, across(-1.35, 0.0, ROWS - 1 - 2.2, nx=8), glass)
    out["PanoramicRoof"] = to_object("PanoramicRoof", bm, slots)
    return out


def build_fittings(mats):
    chrome, trim, matte, silver, glass, amber, rubber = range(7)
    slots = [mats[k] for k in ("chrome", "trim", "matte", "silver", "glass", "led_amber", "rubber")]
    out = {}
    for sd, sfx in ((1, "L"), (-1, "R")):
        bm = bmesh.new()
        base = surf(0.93, R_BELT + 0.5, sd)
        pod = Vector((0.90, sd * 0.985, base.z + 0.10))  # outer edge at |y| 1.08: 2.16 m over mirrors
        bmesh.ops.create_uvsphere(
            bm, u_segments=16, v_segments=10, radius=1.0, matrix=Matrix.Translation(pod) @ Matrix.Diagonal((0.10, 0.095, 0.062, 1))
        )
        for v in bm.verts:
            v.co.x = max(v.co.x, pod.x - 0.045)  # flat back for the glass
        for f in bm.faces:
            f.material_index = silver if f.calc_center_median().z > pod.z - 0.006 else trim
        tube(bm, [Vector((0.95, sd * (abs(base.y) - 0.01), base.z + 0.02)), Vector((0.92, sd * 0.93, pod.z - 0.03))], 0.018, 0.03, (0, 0, 1), trim)
        disc = [pod + Vector((-0.046, sd * (0.012 + 0.07 * math.cos(a)), 0.05 * math.sin(a))) for a in span(0, 2 * math.pi, 15)[:-1]]
        vs = [bm.verts.new(p) for p in disc]
        bm.faces.new(vs).material_index = glass
        ind = [pod + Vector((dx, sd * (0.08 - 0.3 * max(0.0, dx)), -0.038)) for dx in span(0.07, -0.02, 5)]
        tube(bm, ind, 0.004, 0.004, (0, 0, 1), amber)
        out["Mirror_" + sfx] = to_object("Mirror_" + sfx, bm, slots)

        # flush handles on each door
        for door, x0 in (("F", 0.32), ("R", -0.84)):
            bm = bmesh.new()
            pts = [side_at(x, Z_SHOULDER(x) - 0.04, sd, 0.004) for x in span(x0, x0 + 0.17, 4)]
            tube(bm, pts, 0.011, 0.005, (0, 0, 1), chrome)
            out[f"Handle_{door}{sfx}"] = to_object(f"Handle_{door}{sfx}", bm, slots)

    for sd, sfx in ((1, "L"), (-1, "R")):
        bm = bmesh.new()
        prof = [(0.80, 0.255), (0.985, 0.26), (1.012, 0.276), (0.99, 0.296), (0.80, 0.30)]
        xs_rb = span(AXR + ARCH_R + 0.08, AXF - ARCH_R - 0.08, 12)
        grid = []
        for x in xs_rb:
            end = min(x - xs_rb[0], xs_rb[-1] - x)
            taper = min(1.0, 0.45 + end / 0.12)  # rounded tapered ends
            grid.append([Vector((x, sd * (0.80 + (y - 0.80) * taper), z)) for y, z in prof])
        vs = patch(bm, grid, rubber)
        bm.faces.new(vs[0]).material_index = rubber
        bm.faces.new(list(reversed(vs[-1]))).material_index = rubber
        tube(bm, [Vector((x, sd * (0.80 + 0.208 * min(1.0, 0.45 + min(x - xs_rb[0], xs_rb[-1] - x) / 0.12)), 0.277)) for x in xs_rb], 0.012, 0.005, (0, 0, 1), chrome)
        for yy in (0.87, 0.94):  # chrome tread strips on the rubber
            tube(bm, [Vector((x, sd * yy, 0.302)) for x in span(xs_rb[1], xs_rb[-2], 6)], 0.002, 0.006, (0, 0, 1), chrome)
        out["RunningBoard_" + sfx] = to_object("RunningBoard_" + sfx, bm, slots)

    bm = bmesh.new()
    for sd in (1, -1):
        sill = [surf(x, 3.5, sd) + surf_n(x, 3.5, sd) * 0.004 for x in span(AXR + ARCH_R + 0.08, AXF - ARCH_R - 0.08, 14)]
        tube(bm, sill, 0.01, 0.004, (0, 0, 1), chrome)
        rail = [surf(x, 19.6, sd) + Vector((0, 0, 0.035)) for x in span(-1.85, 0.15, 12)]
        tube(bm, rail, 0.012, 0.014, (0, 0, 1), chrome)
        for x in (-1.85, 0.15):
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


WHEEL_SEGS = 72  # silhouette stays round in close-ups; Roblox export gets its own reduced copy
BLADES = 14  # original Velmont "turbine" forged wheel: swept blades, polished faces, dark pockets


def tyre_profile():
    """Section from outer bead, over the crown, to inner bead. Order sets normals outward (see lathe)."""
    side = [(0.292, 0.124), (0.301, 0.133), (0.309, 0.131), (0.318, 0.136), (0.352, 0.140), (0.383, 0.135), (0.400, 0.121), (0.408, 0.104)]
    crown = [(0.411, 0.088)]
    for gy in (0.060, 0.025, -0.025, -0.060):  # four circumferential grooves
        crown += [(0.411, gy + 0.006), (0.404, gy + 0.005), (0.404, gy - 0.005), (0.411, gy - 0.006)]
    crown.append((0.411, -0.088))
    return side + crown + [(r, -y) for r, y in reversed(side)]


def solid(bm, build):
    """Run build(bm) and point the normals of the closed pieces it makes outward."""
    before = set(bm.faces)
    build(bm)
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f not in before])


def blade(bm, a0, face, pocket):
    """One swept blade: 5-vertex section (raised centre ridge), polished top, dark sides."""
    secs = []
    for t in span(0.0, 1.0, 6):
        r = 0.090 + (0.284 - 0.090) * t
        a = a0 + 0.18 * t * t  # sweep grows toward the rim
        hw = (0.014 + 0.010 * t) / r
        y = 0.092 + 0.036 * t - 0.010 * t * (1 - t)  # concave face rising to the lip
        p = lambda da, yy, k=1.0: Vector((r * math.cos(a + da * k), yy, r * math.sin(a + da * k)))
        secs.append([bm.verts.new(v) for v in (p(-hw, y), p(0, y + 0.004), p(hw, y), p(hw, y - 0.024, 0.8), p(-hw, y - 0.024, 0.8))])
    for s0, s1 in zip(secs, secs[1:]):
        for k in range(5):
            bm.faces.new((s0[k], s0[(k + 1) % 5], s1[(k + 1) % 5], s1[k])).material_index = face if k < 2 else pocket
    bm.faces.new(list(reversed(secs[0]))).material_index = pocket
    bm.faces.new(secs[-1]).material_index = pocket


def prism(bm, centre, radius, y0, y1, sides, mat):
    ring0 = [bm.verts.new((centre[0] + radius * math.cos(2 * math.pi * i / sides), y0, centre[1] + radius * math.sin(2 * math.pi * i / sides))) for i in range(sides)]
    ring1 = [bm.verts.new((v.co.x, y1, v.co.z)) for v in ring0]
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i])).material_index = mat
    bm.faces.new(ring0).material_index = mat
    bm.faces.new(list(reversed(ring1))).material_index = mat


def build_wheel_mesh():
    rubber, chrome, trim, disc, brushed = range(5)
    bm = bmesh.new()
    n = WHEEL_SEGS
    lathe(bm, tyre_profile(), n, rubber)
    lathe(bm, [(0.286, -0.110), (0.286, 0.118)], n, trim)  # deep dark barrel seen through the pockets
    lathe(bm, [(0.286, 0.118), (0.291, 0.131), (0.299, 0.141), (0.305, 0.138), (0.303, 0.127), (0.293, 0.121)], n, chrome)  # polished lip
    for i in range(BLADES):
        solid(bm, lambda b, a=2 * math.pi * i / BLADES: blade(b, a, brushed, trim))  # machined faces
    lathe(bm, [(0.050, 0.097), (0.078, 0.096), (0.088, 0.098), (0.096, 0.094), (0.096, 0.080)], 48, chrome)  # hub ring
    lathe(bm, [(0.0, 0.107), (0.030, 0.106), (0.046, 0.102), (0.050, 0.097)], 32, trim)  # dark centre cap
    for k in range(5):  # five polished wheel bolts on the hub ring
        a = 2 * math.pi * k / 5 + math.pi / 2
        solid(bm, lambda b, a=a: prism(b, (0.067 * math.cos(a), 0.067 * math.sin(a)), 0.0075, 0.094, 0.103, 6, chrome))
    for sd in (-1, 1):  # centre cap V
        tube(bm, [Vector((sd * 0.024, 0.109, 0.028)), Vector((0.0, 0.109, -0.030))], 0.003, 0.006, (0, 1, 0), chrome)
    solid(bm, lambda b: lathe(b, [(0.07, -0.02), (0.235, -0.02), (0.235, 0.004), (0.07, 0.004)], 48, disc, closed=True))

    def caliper(b):  # curved four-piston caliper hugging the disc, top-rear
        prof = [(0.198, -0.048), (0.262, -0.048), (0.266, 0.016), (0.200, 0.016)]
        rings = [[b.verts.new((r * math.cos(a), y, r * math.sin(a))) for r, y in prof] for a in span(1.45, 2.15, 8)]
        for r0, r1 in zip(rings, rings[1:]):
            for k in range(4):
                b.faces.new((r0[k], r1[k], r1[(k + 1) % 4], r0[(k + 1) % 4])).material_index = brushed
        b.faces.new(rings[0]).material_index = brushed
        b.faces.new(list(reversed(rings[-1]))).material_index = brushed

    solid(bm, caliper)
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


def arch_flare_pass(body):
    """Subdivide the panel band round each arch, then raise a crisp flare: plateau at the edge, smooth fall-off."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    reach = ARCH_R + ARCH_FLARE_FLAT + ARCH_FLARE_FALL + 0.03

    def near(co):
        return abs(co.y) > 0.5 and any(math.hypot(co.x - ax, co.z - WHEEL_R) < reach for ax in (AXF, AXR))

    faces = [f for f in bm.faces if near(f.calc_center_median())]
    edges = list({e for f in faces for e in f.edges})
    bmesh.ops.subdivide_edges(bm, edges=edges, cuts=2, use_grid_fill=True)
    band_faces = [f for f in bm.faces if near(f.calc_center_median())]
    for f in band_faces:
        f.smooth = True  # grid-filled faces come out flat-shaded
    band = list({v for f in band_faces for v in f.verts})
    inner = [v for v in band if not v.is_boundary and all(near(f.calc_center_median()) for f in v.link_faces)]
    for _ in range(4):  # relax the old facets out of the band (y only, keeps the panel's plan shape)
        bmesh.ops.smooth_vert(bm, verts=inner, factor=0.5, use_axis_x=False, use_axis_y=True, use_axis_z=False)
    for v in bm.verts:
        co = v.co
        if abs(co.y) < 0.5 or co.z < 0.12 or co.z > Z_BELT(co.x) - 0.03:
            continue
        bump = 0.0
        for ax in (AXF, AXR):
            d0 = math.hypot(co.x - ax, co.z - WHEEL_R) - ARCH_R
            if d0 > -0.06:
                bump = max(bump, ARCH_FLARE_H * (1 - smoothstep((d0 - ARCH_FLARE_FLAT) / ARCH_FLARE_FALL)))
        co.y += math.copysign(bump, co.y)
    bm.to_mesh(body.data)
    bm.free()


def cut_arches(mats, body):
    arch_flare_pass(body)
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
    for sd, name in ((1, "HL_L"), (-1, "HL_R")):  # headlight openings: prism along the surface normal
        bm = bmesh.new()
        ra = [bm.verts.new(p) for p in hl_rim(sd, 0.08)]
        rb = [bm.verts.new(p) for p in hl_rim(sd, -0.06)]
        m = len(ra)
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
        for ring in (ra, rb):
            ctr = bm.verts.new(sum((v.co for v in ring), Vector()) / m)
            for i in range(m):
                bm.faces.new((ring[i], ring[(i + 1) % m], ctr))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f"S600_Cutter_{name}")
        bm.to_mesh(me)
        bm.free()
        cutter = new_object(f"Cutter_{name}", me, [], coll="S600_Helpers")
        mod = body.modifiers.new(f"Cut_{name}", "BOOLEAN")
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
                p = side_at(px, pz, sd, 0.001)
                p.x, p.z = px + 0.004 * math.cos(a), pz + 0.004 * math.sin(a)
                lip.append(p)
            # no separate ring: the flare lip is part of the body surface (arch_flare)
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
    "headlight": ((3.6, 1.8, 1.08), (2.45, 0.62, 0.94), 55, "PERSP"),
    "arch": ((2.4, 2.9, 0.75), (1.575, 0.95, 0.55), 45, "PERSP"),
    "hood": ((4.3, 1.9, 2.3), (1.7, 0.0, 1.12), 40, "PERSP"),
    "mirror": ((1.9, 2.0, 1.55), (0.9, 0.98, 1.33), 50, "PERSP"),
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


def clay(on=True):
    layer = scene().view_layers[0]
    layer.material_override = material("S600_Clay", (0.55, 0.55, 0.56), 0.0, 0.45) if on else None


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
