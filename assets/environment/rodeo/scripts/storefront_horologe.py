# Horologe: watch house for the Rodeo benchmark block. Loaded by storefront_kit.py (like interior_noir.py).
#
# Identity (different from Maison Noir's classical limestone): warm travertine ashlar, one tall bronze-finned
# portal with a deep recess, a large bronze-bezel clock as the signature, two deep-set jewel-box vitrines.
# Same frame as the kit: facade along X centred on x = 0, street face y = 0 looking -Y, ground z = 0.
# Original design and name.


def _prism_y(g, key, outline, y0, y1):
    """Extrude a closed (x, z) outline along Y from y0 to y1."""
    bm = g.get(key)
    a = [bm.verts.new((x, y0, z)) for x, z in outline]
    b = [bm.verts.new((x, y1, z)) for x, z in outline]
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(a)))
    bm.faces.new(b)


def _circle(cx, cz, r, seg=32, a0=0.0):
    return [(cx + r * math.cos(a0 + 2 * math.pi * i / seg), cz + r * math.sin(a0 + 2 * math.pi * i / seg)) for i in range(seg)]


def _annulus_y(g, key, cx, cz, r0, r1, y0, y1, seg=48):
    bm = g.get(key)
    rings = [[bm.verts.new((x, y, z)) for x, z in _circle(cx, cz, r, seg)] for r, y in ((r1, y0), (r0, y0), (r0, y1), (r1, y1))]
    for k in range(4):
        r_a, r_b = rings[k], rings[(k + 1) % 4]
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((r_a[i], r_a[j], r_b[j], r_b[i]))


def _bar_xz(g, key, p0, p1, w, y0, y1):
    """Flat bar in the facade plane from p0 to p1 (x, z): clock hands and ticks."""
    d = Vector((p1[0] - p0[0], p1[1] - p0[1]))
    n = Vector((-d.y, d.x)).normalized() * (w / 2)
    _prism_y(g, key, [(p0[0] + n.x, p0[1] + n.y), (p1[0] + n.x, p1[1] + n.y), (p1[0] - n.x, p1[1] - n.y), (p0[0] - n.x, p0[1] - n.y)], y0, y1)


def _subtract(rect, holes):
    """Axis rectangle (x0, x1, z0, z1) minus holes -> list of rectangles."""
    out = [rect]
    for hx0, hx1, hz0, hz1 in holes:
        nxt = []
        for x0, x1, z0, z1 in out:
            if hx1 <= x0 or hx0 >= x1 or hz1 <= z0 or hz0 >= z1:
                nxt.append((x0, x1, z0, z1))
                continue
            if hx0 > x0:
                nxt.append((x0, hx0, z0, z1))
            if hx1 < x1:
                nxt.append((hx1, x1, z0, z1))
            cx0, cx1 = max(x0, hx0), min(x1, hx1)
            if hz0 > z0:
                nxt.append((cx0, cx1, z0, hz0))
            if hz1 < z1:
                nxt.append((cx0, cx1, hz1, z1))
        out = nxt
    return out


def _ashlar(g, x0, x1, z0, z1, holes=(), fy=0.0, course=3.0, stone=6.0):
    """Travertine wall (front at y = fy, back at y = 1) with openings and fine staggered joints."""
    for a0, a1, b0, b1 in _subtract((x0, x1, z0, z1), holes):
        g.box("travertine", (a0, fy, b0), (a1, 1.0, b1))
    z = z0 + course
    while z < z1 - 0.2:
        for a0, a1, b0, b1 in _subtract((x0, x1, z - 0.04, z + 0.04), holes):
            g.box("travertine_dk", (a0, fy - 0.02, b0), (a1, fy, b1))
        z += course
    z, row = z0, 0
    while z < z1 - 0.2:
        x = x0 + (stone / 2 if row % 2 else stone)
        while x < x1 - 0.5:
            for a0, a1, b0, b1 in _subtract((x - 0.04, x + 0.04, z, min(z + course, z1)), holes):
                g.box("travertine_dk", (a0, fy - 0.02, b0), (a1, fy, b1))
            x += stone
        z += course
        row += 1


def horologe_facade(g, spec):
    LIGHTS.clear()
    W, D, H = spec["width"], spec["depth"], spec["height"]
    hw = W / 2
    plinth = 1.2
    px = 7.0  # portal half width
    pz = 17.0  # portal head
    rec = 3.5  # portal recess

    # --- base and wall
    fy, bx = -0.8, px + 2.6  # central frontispiece projects 0.8 and rises above the roofline
    g.box("granite", (-hw, -0.4, 0), (hw, 1.0, plinth))
    g.box("granite", (-bx - 0.2, fy - 0.4, 0), (bx + 0.2, 1.0, plinth))
    side_holes = []
    for sx in (-1, 1):
        cx = sx * 13.5
        side_holes += [(cx - 2.5, cx + 2.5, 4.5, 9.5), (cx - 0.7, cx + 0.7, 12.5, 20.0)]
    _ashlar(g, -hw, -bx, plinth, H - 2.0, side_holes)
    _ashlar(g, bx, hw, plinth, H - 2.0, side_holes)
    _ashlar(g, -bx, bx, plinth, H + 1.5, [(-px - 0.6, px + 0.6, plinth, pz + 0.6)], fy)
    g.box("travertine_dk", (-bx, fy, plinth), (-bx + 0.04, 1.0, H + 1.5))  # shadow line at the bay edges
    g.box("travertine_dk", (bx - 0.04, fy, plinth), (bx, 1.0, H + 1.5))
    g.extrude_x("travertine", -bx - 0.4, bx + 0.4, [(1.0, H + 1.5), (fy - 0.6, H + 1.5), (fy - 0.6, H + 2.6), (fy - 0.3, H + 3.0), (1.0, H + 3.0)])
    g.box("bronze", (-bx, fy - 0.25, H + 1.2), (bx, 1.0, H + 1.5))

    # --- portal: bronze frame, deep travertine reveals, finned glass screen, double doors
    for x0, x1 in ((-px - 0.6, -px), (px, px + 0.6)):
        g.box("bronze", (x0, fy - 0.35, 0), (x1, 0.2, pz + 0.6))
    g.box("bronze", (-px - 0.6, fy - 0.35, pz), (px + 0.6, 0.2, pz + 0.6))
    g.box("travertine_dk", (-px, fy, plinth), (-px + 0.5, rec, pz))  # reveals
    g.box("travertine_dk", (px - 0.5, fy, plinth), (px, rec, pz))
    g.box("bronze", (-px, fy, pz - 0.5), (px, rec, pz))  # bronze soffit
    for i in range(1, 8):  # recessed bronze coffers in the soffit
        cx = -px + i * (2 * px) / 8
        g.box("bronze", (cx - 0.08, 0.3, pz - 0.75), (cx + 0.08, rec - 0.1, pz - 0.5))
    g.box("granite", (-px - 1.2, fy - 1.6, 0), (px + 1.2, rec, plinth))  # entry threshold
    g.box("granite", (-px - 0.4, fy - 2.6, 0), (px + 0.4, fy - 1.6, 0.6))  # step
    door_hw, door_h = 3.0, plinth + 10.5
    g.box("glass", (-px + 0.5, rec - 0.05, plinth), (-door_hw, rec + 0.05, pz - 0.5))
    g.box("glass", (door_hw, rec - 0.05, plinth), (px - 0.5, rec + 0.05, pz - 0.5))
    g.box("glass", (-door_hw, rec - 0.05, door_h + 0.3), (door_hw, rec + 0.05, pz - 0.5))
    g.box("door_glass", (-door_hw, rec - 0.05, plinth), (door_hw, rec + 0.05, door_h))
    for fx in (-px + 0.65, -5.0, -door_hw, 0.0, door_hw, 5.0, px - 0.65):  # vertical bronze fins
        g.box("bronze", (fx - 0.14, rec - 0.6, plinth), (fx + 0.14, rec + 0.15, pz - 0.5))
    g.box("bronze", (-door_hw, rec - 0.25, door_h), (door_hw, rec + 0.15, door_h + 0.3))
    for sx in (-1, 1):  # tall pull bars
        g.box("bronze", (sx * 0.7 - 0.08, rec - 0.55, plinth + 3.0), (sx * 0.7 + 0.08, rec - 0.3, plinth + 8.0))

    # --- name band and the signature clock
    text_mesh(g, "bronze", spec["title"], 1.5, Vector((0, fy - 0.25, pz + 1.6)), depth=0.18)
    ccz, cr = pz + 5.0, 2.1
    _annulus_y(g, "bronze", 0, ccz, cr - 0.3, cr, fy - 0.5, fy + 0.05)  # bezel
    _annulus_y(g, "bronze", 0, ccz, cr - 0.42, cr - 0.3, fy - 0.25, fy + 0.05)  # inner step
    _prism_y(g, "enamel", _circle(0, ccz, cr - 0.3), fy - 0.12, fy + 0.05)  # recessed ivory dial
    for k in range(12):
        a = math.pi / 2 - 2 * math.pi * k / 12
        r_in = cr - (0.85 if k % 3 == 0 else 0.65)
        _bar_xz(g, "bronze", (r_in * math.cos(a), ccz + r_in * math.sin(a)), ((cr - 0.5) * math.cos(a), ccz + (cr - 0.5) * math.sin(a)), 0.14 if k % 3 == 0 else 0.08, fy - 0.2, fy - 0.1)
    for ang, length, w in ((math.radians(150), 0.95, 0.16), (math.radians(30), 1.35, 0.11)):  # hands at 10:10
        _bar_xz(g, "bronze", (0, ccz), (length * math.cos(ang), ccz + length * math.sin(ang)), w, fy - 0.3, fy - 0.18)
    _prism_y(g, "bronze", _circle(0, ccz, 0.16, 12), fy - 0.34, fy - 0.12)

    # --- jewel-box vitrines: small, deep, lit from above, one watch on a plinth each
    for sx in (-1, 1):
        cx, vw, z0, z1, deep = sx * 13.5, 5.0, 4.5, 9.5, 2.6
        x0, x1 = cx - vw / 2, cx + vw / 2
        g.box("granite", (x0 - 0.6, -0.5, z0 - 0.5), (x1 + 0.6, 0.2, z0))  # sill
        for bx0, bx1, bz0, bz1 in ((x0 - 0.45, x0, z0, z1 + 0.45), (x1, x1 + 0.45, z0, z1 + 0.45), (x0 - 0.45, x1 + 0.45, z1, z1 + 0.45)):
            g.box("bronze", (bx0, -0.3, bz0), (bx1, 0.3, bz1))
        g.box("glass", (x0, 0.25, z0), (x1, 0.32, z1))
        g.box("mahogany", (x0, deep, z0), (x1, deep + 0.2, z1))  # back
        g.box("mahogany", (x0 - 0.2, 0.3, z0 - 0.2), (x0, deep, z1 + 0.2))
        g.box("mahogany", (x1, 0.3, z0 - 0.2), (x1 + 0.2, deep, z1 + 0.2))
        g.box("leather", (x0, 0.3, z0 - 0.2), (x1, deep, z0))  # leather floor
        g.box("led", (x0 + 0.3, 0.6, z1 - 0.12), (x1 - 0.3, deep - 0.3, z1))  # light strip in the head
        g.box("mahogany", (x0, 0.3, z1), (x1, deep, z1 + 0.2))
        g.box("leather", (cx - 0.7, 1.0, z0), (cx + 0.7, 2.0, z0 + 1.2))  # plinth
        _annulus_y(g, "nickel", cx, z0 + 2.0, 0.38, 0.5, 1.25, 1.45, 24)  # watch case
        _prism_y(g, "enamel", _circle(cx, z0 + 2.0, 0.38, 24), 1.3, 1.45)
        g.box("leather", (cx - 0.16, 1.4, z0 + 1.2), (cx + 0.16, 1.5, z0 + 2.9))  # strap
        LIGHTS.append(("SPOT", (cx, 1.4, z1 - 0.3), {"energy": 60, "cone": 60}))
        # tall slot window above, for vertical rhythm
        g.box("glass", (cx - 0.7, 0.4, 12.5), (cx + 0.7, 0.5, 20.0))
        for bx0, bx1, bz0, bz1 in ((cx - 1.0, cx - 0.7, 12.2, 20.3), (cx + 0.7, cx + 1.0, 12.2, 20.3), (cx - 1.0, cx + 1.0, 12.2, 12.5), (cx - 1.0, cx + 1.0, 20.0, 20.3)):
            g.box("bronze", (bx0, -0.15, bz0), (bx1, 0.5, bz1))
        g.box("bronze", (sx * (px + 1.6) - 0.15, fy - 0.5, 6.0), (sx * (px + 1.6) + 0.15, fy, 14.0))  # light bar
        g.box("led", (sx * (px + 1.6) - 0.08, fy - 0.56, 6.3), (sx * (px + 1.6) + 0.08, fy - 0.5, 13.7))

    # --- crown: bronze band, travertine coping
    g.box("bronze", (-hw, -0.25, H - 2.0), (hw, 1.0, H - 1.7))
    g.extrude_x("travertine", -hw - 0.4, hw + 0.4, [(1.0, H - 1.7), (-0.6, H - 1.7), (-0.6, H - 0.4), (-0.3, H), (1.0, H)])

    # --- volume and the interior seen through the portal
    g.box("travertine", (-hw, 1.0, 0), (-hw + 1.0, D, H - 0.5))
    g.box("travertine", (hw - 1.0, 1.0, 0), (hw, D, H - 0.5))
    g.box("travertine", (-hw, D - 1.0, 0), (hw, D, H - 0.5))
    g.box("travertine_dk", (-hw, 1.0, H - 2.5), (hw, D, H - 2.0))
    horologe_salon(g, -hw + 1.0, hw - 1.0, rec + 0.1, D - 1.0, plinth, pz - 0.5)


def horologe_salon(g, X0, X1, Y0, Y1, F, C):
    g.box("marble_white", (X0, Y0, F - 0.4), (X1, Y1, F))
    g.box("white_paint", (X0, Y0, C), (X1, Y1, C + 0.4))
    g.box("mahogany", (X0, Y1 - 0.6, F), (X1, Y1, C))  # back wall panelling
    for i in range(5):  # lit wall niches
        nx = X0 + 4 + i * (X1 - X0 - 8) / 4
        g.box("leather", (nx - 1.3, Y1 - 1.4, F + 4.0), (nx + 1.3, Y1 - 0.6, F + 7.0))
        g.box("led", (nx - 1.2, Y1 - 1.35, F + 6.85), (nx + 1.2, Y1 - 0.7, F + 7.0))
        g.box("nickel", (nx - 0.25, Y1 - 1.1, F + 4.0), (nx + 0.25, Y1 - 0.9, F + 4.9))
    for cx, cy in ((-6, 10), (6, 10), (-6, 19), (6, 19)):  # display counters
        g.box("mahogany", (cx - 2.2, cy - 1.0, F), (cx + 2.2, cy + 1.0, F + 3.2))
        g.box("bronze", (cx - 2.3, cy - 1.1, F + 3.2), (cx + 2.3, cy + 1.1, F + 3.35))
        g.box("glass", (cx - 2.1, cy - 0.9, F + 3.35), (cx + 2.1, cy + 0.9, F + 4.8))
        g.box("led", (cx - 2.0, cy - 0.8, F + 3.35), (cx + 2.0, cy + 0.8, F + 3.4))
        LIGHTS.append(("POINT", (cx, cy, C - 1.0), {"energy": 220, "soft": 1.5}))
    for ly in (8, 14, 20, 26):  # linear ceiling lights
        g.box("led", (X0 + 4, ly - 0.15, C - 0.05), (X1 - 4, ly + 0.15, C))
    g.box("rug", (-4, 12, F), (4, 17, F + 0.05))


SPECS["horologe"] = {"title": "HOROLOGE", "width": 40, "depth": 38, "height": 26, "builder": "horologe"}


def horologe_build(spec_name):
    spec = SPECS[spec_name]
    mats = palette()
    mats.update(EXTRA_MATERIALS())
    mats["travertine"] = mat_simple("RD_Travertine", (0.74, 0.62, 0.45), 0.7)
    mats["travertine_dk"] = mat_simple("RD_TravertineJoint", (0.55, 0.45, 0.32), 0.85)
    mats["enamel"] = mat_simple("RD_EnamelIvory", (0.86, 0.83, 0.76), 0.25, coat=0.6)
    BEVEL.update({"travertine": (0.05, 1), "travertine_dk": (0.02, 1)})
    coll = collection(f"RD_{spec_name}")
    for ob in list(coll.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    g = Groups()
    horologe_facade(g, spec)
    objs = g.finish(f"RD_{spec_name}", mats, coll)
    POST_FINISH(objs)
    for ob in objs:
        ob.location.x = spec.get("offset_x", 0)
    layer = scene().view_layers[0]
    layer.update()
    tris = 0
    for ob in objs:
        me = ob.evaluated_get(layer.depsgraph).to_mesh()
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        ob.evaluated_get(layer.depsgraph).to_mesh_clear()
    return {"objects": len(objs), "tris": tris, "height": spec["height"], "width": spec["width"]}
