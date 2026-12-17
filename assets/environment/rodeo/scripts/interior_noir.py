# Maison Noir interior v2: photo-quality pass (see documentation/maison_noir_interior_brief.md).
#
# Loaded by storefront_kit.py (exec'd into the same globals). Adds:
#   - real PBR materials: tiled Carrara floor with per-tile variation and hairline grout, book-matched
#     Calacatta feature wall, Nero Marquina stone, grained mahogany/oak, boucle, velvet, leather, linen glow,
#     transmissive glass, brass and nickel
#   - edge treatment (bevel + harden normals + weighted normals) so every edge catches light
#   - furniture with real shapes: tub chairs on brass trumpet pedestals, cushioned sofa, soft garments,
#     smooth mannequins, jewellery vitrines with ivory busts, inset-top plinths, recessed downlights
#   - a lighting rig that matches the fixtures (slot areas, spot cones, chandelier, sun through the glass)
# Procedural materials are for review renders. Roblox gets baked ColorMap/NormalMap/RoughnessMap.
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

LIGHTS = []  # (kind, location, params) collected while building; turned into lights for renders

# ---------------------------------------------------------------------------
# Node helpers


def _sock(sockets, name, kind=None):
    for s in sockets:
        if s.name == name and (kind is None or s.type == kind) and s.enabled:
            return s
    for s in sockets:
        if s.name == name and (kind is None or s.type == kind):
            return s
    raise KeyError(name)


def new_mat(name):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if hasattr(mat, "use_nodes") and not mat.use_nodes:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return mat, nt, b


def setv(b, name, v):
    if name in b.inputs:
        b.inputs[name].default_value = v


def node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        if k.startswith("_"):
            setattr(n, k[1:], v)
        else:
            n.inputs[k].default_value = v
    return n


def coords(nt, mirror_x=None, scale=(1, 1, 1)):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    v = tc.outputs["Object"]
    if mirror_x is not None:  # book-match: mirror the pattern about x = mirror_x
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(v, sep.inputs[0])
        sub = node(nt, "ShaderNodeMath", _operation="SUBTRACT")
        nt.links.new(sep.outputs["X"], sub.inputs[0])
        sub.inputs[1].default_value = mirror_x
        ab = node(nt, "ShaderNodeMath", _operation="ABSOLUTE")
        nt.links.new(sub.outputs[0], ab.inputs[0])
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(ab.outputs[0], comb.inputs["X"])
        nt.links.new(sep.outputs["Y"], comb.inputs["Y"])
        nt.links.new(sep.outputs["Z"], comb.inputs["Z"])
        v = comb.outputs[0]
    if scale != (1, 1, 1):
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = scale
        nt.links.new(v, mp.inputs["Vector"])
        v = mp.outputs[0]
    return v


def mix_rgb(nt, fac, a, b):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    if isinstance(fac, float):
        _sock(m.inputs, "Factor", "VALUE").default_value = fac
    else:
        nt.links.new(fac, _sock(m.inputs, "Factor", "VALUE"))
    for sock, val in ((_sock(m.inputs, "A", "RGBA"), a), (_sock(m.inputs, "B", "RGBA"), b)):
        if isinstance(val, tuple):
            sock.default_value = (*val, 1) if len(val) == 3 else val
        else:
            nt.links.new(val, sock)
    return _sock(m.outputs, "Result", "RGBA")


def vein_mask(nt, vec, scale, width, detail=8, rough=0.62, distortion=0.0):
    """Ridged noise: thin, branching, irregular lines (the classic marble vein)."""
    n = node(nt, "ShaderNodeTexNoise", Scale=scale, Detail=detail, Roughness=rough, Distortion=distortion)
    nt.links.new(vec, n.inputs["Vector"])
    sub = node(nt, "ShaderNodeMath", _operation="SUBTRACT")
    nt.links.new(n.outputs["Fac"], sub.inputs[0])
    sub.inputs[1].default_value = 0.5
    ab = node(nt, "ShaderNodeMath", _operation="ABSOLUTE")
    nt.links.new(sub.outputs[0], ab.inputs[0])
    mr = node(nt, "ShaderNodeMapRange")
    nt.links.new(ab.outputs[0], mr.inputs["Value"])
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, width
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 1.0, 0.0
    return mr.outputs["Result"]


def marble_color(nt, vec, base, cloud, vein, cloud_scale, vein_scale, vein_w, vein_strength, speck=0.0):
    clouds = node(nt, "ShaderNodeTexNoise", Scale=cloud_scale, Detail=5, Roughness=0.55)
    nt.links.new(vec, clouds.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.35, (*base, 1)
    e[1].position, e[1].color = 0.75, (*cloud, 1)
    nt.links.new(clouds.outputs["Fac"], ramp.inputs["Fac"])
    col = ramp.outputs["Color"]
    m1 = vein_mask(nt, vec, vein_scale, vein_w)
    m2 = vein_mask(nt, vec, vein_scale * 3.1, vein_w * 0.55, detail=6)
    k1 = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    nt.links.new(m1, k1.inputs[0])
    k1.inputs[1].default_value = vein_strength
    k2 = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    nt.links.new(m2, k2.inputs[0])
    k2.inputs[1].default_value = vein_strength * 0.45
    col = mix_rgb(nt, k1.outputs[0], col, vein)
    col = mix_rgb(nt, k2.outputs[0], col, vein)
    if speck > 0:  # fine dark flecks (Carrara)
        sp = node(nt, "ShaderNodeTexNoise", Scale=cloud_scale * 40, Detail=1, Roughness=0.5)
        nt.links.new(vec, sp.inputs["Vector"])
        mr = node(nt, "ShaderNodeMapRange")
        nt.links.new(sp.outputs["Fac"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.7, 0.75
        k3 = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
        nt.links.new(mr.outputs["Result"], k3.inputs[0])
        k3.inputs[1].default_value = speck
        col = mix_rgb(nt, k3.outputs[0], col, vein)
    return col, m1


def bump(nt, b, height, strength, distance=0.02):
    bp = node(nt, "ShaderNodeBump", Strength=strength, Distance=distance)
    nt.links.new(height, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])


# ---------------------------------------------------------------------------
# Materials


def mat_floor():
    """Large-format honed Carrara, hairline grout, per-tile tint/rotation variation, polished glare."""
    mat, nt, b = new_mat("RD_FloorCarrara")
    vec = coords(nt)
    brick = node(nt, "ShaderNodeTexBrick", Scale=1.0, **{"Mortar Size": 0.035, "Mortar Smooth": 0.2, "Brick Width": 4.4, "Row Height": 4.4, "Bias": 0.0})
    brick.offset, brick.offset_frequency = 0.0, 2  # grid layout: tiles bake seamlessly (seams on grout)
    brick.inputs["Color1"].default_value = (0.0, 0.0, 0.0, 1)
    brick.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1)
    nt.links.new(vec, brick.inputs["Vector"])
    # per-tile offset so neighbouring tiles don't continue the same veins
    off = node(nt, "ShaderNodeVectorMath", _operation="MULTIPLY_ADD")
    nt.links.new(brick.outputs["Color"], off.inputs[0])
    off.inputs[1].default_value = (37.0, 19.0, 0.0)
    nt.links.new(vec, off.inputs[2])
    col, veins = marble_color(nt, off.outputs[0], (0.86, 0.86, 0.85), (0.74, 0.75, 0.76), (0.36, 0.37, 0.40), 0.22, 0.09, 0.010, 0.5, speck=0.3)
    tint = mix_rgb(nt, 0.06, col, brick.outputs["Color"])  # tiny tile-to-tile tone shift
    grout = mix_rgb(nt, brick.outputs["Fac"], tint, (0.55, 0.55, 0.56))
    nt.links.new(grout, b.inputs["Base Color"])
    rmix = node(nt, "ShaderNodeMapRange")
    nt.links.new(brick.outputs["Fac"], rmix.inputs["Value"])
    rmix.inputs["To Min"].default_value, rmix.inputs["To Max"].default_value = 0.09, 0.6
    nt.links.new(rmix.outputs["Result"], b.inputs["Roughness"])
    setv(b, "Coat Weight", 0.35)
    setv(b, "Coat Roughness", 0.05)
    bump(nt, b, brick.outputs["Fac"], 0.25, 0.03)
    mat.diffuse_color = (0.85, 0.85, 0.84, 1)
    return mat


def mat_calacatta(mirror_x=0.0):
    mat, nt, b = new_mat("RD_CalacattaBookmatch")
    vec = coords(nt, mirror_x=mirror_x, scale=(1.0, 1.0, 0.75))
    col, _ = marble_color(nt, vec, (0.90, 0.89, 0.86), (0.84, 0.83, 0.80), (0.33, 0.31, 0.29), 0.12, 0.045, 0.02, 0.95)
    nt.links.new(col, b.inputs["Base Color"])
    setv(b, "Roughness", 0.1)
    setv(b, "Coat Weight", 0.4)
    mat.diffuse_color = (0.9, 0.89, 0.86, 1)
    return mat


def mat_nero():
    mat, nt, b = new_mat("RD_NeroMarquina")
    vec = coords(nt)
    col, _ = marble_color(nt, vec, (0.012, 0.012, 0.013), (0.03, 0.03, 0.032), (0.78, 0.78, 0.76), 0.3, 0.09, 0.0045, 0.8)
    nt.links.new(col, b.inputs["Base Color"])
    setv(b, "Roughness", 0.07)
    setv(b, "Coat Weight", 0.5)
    mat.diffuse_color = (0.02, 0.02, 0.022, 1)
    return mat


def mat_wood(name, dark, light, grain_scale=0.6, rough=0.32):
    mat, nt, b = new_mat(name)
    vec = coords(nt, scale=(1.0, 1.0, 0.12))  # stretch along Z: long vertical grain
    wn = node(nt, "ShaderNodeTexNoise", Scale=1.2, Detail=3, Roughness=0.5)
    nt.links.new(vec, wn.inputs["Vector"])
    warp = node(nt, "ShaderNodeVectorMath", _operation="MULTIPLY_ADD")
    nt.links.new(wn.outputs["Color"], warp.inputs[0])
    warp.inputs[1].default_value = (0.35, 0.35, 0.0)
    nt.links.new(vec, warp.inputs[2])
    wave = node(nt, "ShaderNodeTexWave", Scale=grain_scale * 4, Distortion=0.8, Detail=3, _wave_type="BANDS")
    wave.bands_direction = "X"
    nt.links.new(warp.outputs[0], wave.inputs["Vector"])
    fib = node(nt, "ShaderNodeTexNoise", Scale=60.0, Detail=2, Roughness=0.6)  # fine fibres
    nt.links.new(vec, fib.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.25, (*dark, 1)
    e[1].position, e[1].color = 0.8, (*light, 1)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    col = mix_rgb(nt, 0.18, ramp.outputs["Color"], fib.outputs["Color"])
    col = mix_rgb(nt, 0.82, col, ramp.outputs["Color"])
    nt.links.new(col, b.inputs["Base Color"])
    setv(b, "Roughness", rough)
    setv(b, "Coat Weight", 0.35)
    bump(nt, b, wave.outputs["Fac"], 0.08)
    mat.diffuse_color = (*light, 1)
    return mat


def mat_fabric(name, base, rough=0.95, sheen=0.6, bump_scale=60.0, bump_strength=0.5):
    mat, nt, b = new_mat(name)
    vec = coords(nt)
    n = node(nt, "ShaderNodeTexNoise", Scale=bump_scale, Detail=3, Roughness=0.7)
    nt.links.new(vec, n.inputs["Vector"])
    c = mix_rgb(nt, n.outputs["Fac"], tuple(x * 0.85 for x in base), tuple(min(1, x * 1.08) for x in base))
    nt.links.new(c, b.inputs["Base Color"])
    setv(b, "Roughness", rough)
    setv(b, "Sheen Weight", sheen)
    bump(nt, b, n.outputs["Fac"], bump_strength, 0.05)
    mat.diffuse_color = (*base, 1)
    return mat


def mat_simple(name, base, rough, metal=0.0, coat=0.0, emit=None, strength=0.0, transmission=0.0):
    mat, nt, b = new_mat(name)
    setv(b, "Base Color", (*base, 1))
    setv(b, "Roughness", rough)
    setv(b, "Metallic", metal)
    setv(b, "Coat Weight", coat)
    if transmission:  # thin clear glass: alpha-blended + glossy (refraction through thick boxes smears in Eevee)
        setv(b, "Alpha", 0.08)
        setv(b, "IOR", 1.5)
        setv(b, "Coat Weight", 1.0)
        setv(b, "Coat Roughness", 0.0)
        try:
            mat.surface_render_method = "BLENDED"
            mat.use_backface_culling = False
        except (AttributeError, TypeError):
            pass
    if emit:
        setv(b, "Emission Color", (*emit, 1))
        setv(b, "Emission Strength", strength)
    mat.diffuse_color = (*(emit or base), 0.3 if transmission else 1)
    return mat


def mat_print(name, seed):
    """Original abstract B/W 'architecture' print: hard-edged light planes + film grain."""
    mat, nt, b = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = node(nt, "ShaderNodeTexVoronoi", _voronoi_dimensions="4D", Scale=0.9, Randomness=0.9)
    vor.inputs["W"].default_value = float(seed)  # W only exists once the node is 4D
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    grad = nt.nodes.new("ShaderNodeTexGradient")
    nt.links.new(tc.outputs["Object"], grad.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.03, 0.03, 0.03, 1)
    e[1].position, e[1].color = 1.0, (0.85, 0.85, 0.85, 1)
    ramp.color_ramp.interpolation = "CONSTANT"
    e.new(0.55).color = (0.35, 0.35, 0.35, 1)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    grain = node(nt, "ShaderNodeTexNoise", Scale=180.0, Detail=1)
    nt.links.new(tc.outputs["Object"], grain.inputs["Vector"])
    col = mix_rgb(nt, 0.08, ramp.outputs["Color"], grain.outputs["Color"])
    nt.links.new(col, b.inputs["Base Color"])
    setv(b, "Roughness", 0.5)
    mat.diffuse_color = (0.4, 0.4, 0.4, 1)
    return mat


def mat_limestone():
    """Coursed limestone ashlar: block joints, per-block tone, fossil flecks, grime toward the base."""
    mat, nt, b = new_mat("RD_LimestoneAshlar")
    vec = coords(nt)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs[0])
    xy = node(nt, "ShaderNodeMath", _operation="ADD")  # blocks run along the facade (x) and up (z)
    nt.links.new(sep.outputs["X"], xy.inputs[0])
    nt.links.new(sep.outputs["Y"], xy.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(xy.outputs[0], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    brick = node(nt, "ShaderNodeTexBrick", Scale=1.0, **{"Mortar Size": 0.05, "Mortar Smooth": 0.3, "Brick Width": 5.0, "Row Height": 2.0})
    brick.inputs["Color1"].default_value = (0.78, 0.65, 0.46, 1)
    brick.inputs["Color2"].default_value = (0.84, 0.71, 0.52, 1)
    nt.links.new(comb.outputs[0], brick.inputs["Vector"])
    fl = node(nt, "ShaderNodeTexNoise", Scale=3.0, Detail=6, Roughness=0.7)
    nt.links.new(vec, fl.inputs["Vector"])
    col = mix_rgb(nt, 0.15, brick.outputs["Color"], fl.outputs["Color"])
    col = mix_rgb(nt, brick.outputs["Fac"], col, (0.62, 0.53, 0.40))
    gz = node(nt, "ShaderNodeMapRange")  # grime / splash-back near the ground
    nt.links.new(sep.outputs["Z"], gz.inputs["Value"])
    gz.inputs["From Min"].default_value, gz.inputs["From Max"].default_value = 0.0, 4.0
    gz.inputs["To Min"].default_value, gz.inputs["To Max"].default_value = 0.35, 0.0
    col = mix_rgb(nt, gz.outputs["Result"], col, (0.45, 0.38, 0.30))
    nt.links.new(col, b.inputs["Base Color"])
    setv(b, "Roughness", 0.82)
    bump(nt, b, brick.outputs["Fac"], 0.5, 0.06)
    mat.diffuse_color = (0.8, 0.67, 0.48, 1)
    return mat


def mat_plaster():
    mat, nt, b = new_mat("RD_LimewashIvory")
    vec = coords(nt)
    n = node(nt, "ShaderNodeTexNoise", Scale=0.35, Detail=6, Roughness=0.6)
    nt.links.new(vec, n.inputs["Vector"])
    c = mix_rgb(nt, n.outputs["Fac"], (0.74, 0.69, 0.60), (0.84, 0.80, 0.72))
    nt.links.new(c, b.inputs["Base Color"])
    setv(b, "Roughness", 0.92)
    mat.diffuse_color = (0.8, 0.75, 0.66, 1)
    return mat


def mat_linen_glow():
    mat, nt, b = new_mat("RD_LinenBacklit")
    vec = coords(nt, scale=(40, 40, 8))
    n = node(nt, "ShaderNodeTexNoise", Scale=1.0, Detail=2)
    nt.links.new(vec, n.inputs["Vector"])
    c = mix_rgb(nt, n.outputs["Fac"], (0.80, 0.72, 0.60), (0.92, 0.86, 0.76))
    nt.links.new(c, b.inputs["Base Color"])
    nt.links.new(c, b.inputs["Emission Color"])
    setv(b, "Emission Strength", 1.4)
    setv(b, "Roughness", 0.9)
    mat.diffuse_color = (0.95, 0.88, 0.75, 1)
    return mat


def EXTRA_MATERIALS():
    return {
        "floor": mat_floor(),
        "marble_white": mat_calacatta(0.0),
        "marble_black": mat_nero(),
        "oak": mat_wood("RD_FlutedOak", (0.035, 0.022, 0.014), (0.11, 0.07, 0.045), 0.8),
        "oak_flute": mat_wood("RD_FlutedOakPanel", (0.035, 0.022, 0.014), (0.11, 0.07, 0.045), 0.8),
        "mahogany": mat_wood("RD_Mahogany", (0.10, 0.03, 0.015), (0.30, 0.10, 0.05), 0.9, 0.28),
        "plaster": mat_plaster(),
        "boucle": mat_fabric("RD_BoucleIvory", (0.80, 0.76, 0.68), 0.98, 0.5, 90, 0.9),
        "boucle_shell": mat_fabric("RD_BoucleIvoryShell", (0.80, 0.76, 0.68), 0.98, 0.5, 90, 0.9),
        "velvet": mat_fabric("RD_VelvetCharcoal", (0.045, 0.045, 0.05), 0.55, 1.0, 120, 0.2),
        "rug": mat_fabric("RD_WoolCharcoal", (0.09, 0.09, 0.09), 1.0, 0.3, 40, 0.8),
        "leather": mat_fabric("RD_LeatherBlack", (0.025, 0.02, 0.02), 0.38, 0.0, 70, 0.15),
        "cloth_black": mat_fabric("RD_ClothBlack", (0.025, 0.025, 0.028), 0.85, 0.4, 50, 0.3),
        "cloth_ivory": mat_fabric("RD_ClothIvory", (0.80, 0.76, 0.68), 0.85, 0.4, 50, 0.3),
        "cloth_camel": mat_fabric("RD_ClothCamel", (0.55, 0.38, 0.22), 0.85, 0.4, 50, 0.3),
        "suede": mat_fabric("RD_SuedeIvory", (0.82, 0.78, 0.70), 0.9, 0.3, 80, 0.2),
        "linen_glow": mat_linen_glow(),
        "glass": mat_simple("RD_Glass", (0.82, 0.93, 0.90), 0.02, transmission=1.0),  # faint green edge tint
        "photo": mat_print("RD_PrintA", 1.3),
        "photo_b": mat_print("RD_PrintB", 7.7),
        "mat_board": mat_simple("RD_MatBoard", (0.9, 0.89, 0.86), 0.9),
        "limestone": mat_limestone(),
        "perfume": mat_simple("RD_PerfumeGlass", (0.9, 0.75, 0.45), 0.02, transmission=1.0),
        "ceramic": mat_simple("RD_Ceramic", (0.9, 0.89, 0.86), 0.25, coat=0.6),
        "door_glass": mat_simple("RD_DoorGlass", (0.95, 0.97, 0.97), 0.02, transmission=1.0),
        "brass": mat_simple("RD_Brass", (0.86, 0.64, 0.32), 0.17, metal=1.0),
        "nickel": mat_simple("RD_PolishedNickel", (0.86, 0.84, 0.80), 0.09, metal=1.0),
        "lacquer": mat_simple("RD_BlackLacquer", (0.008, 0.008, 0.009), 0.12, coat=1.0),
        "mannequin": mat_simple("RD_MannequinGloss", (0.012, 0.012, 0.013), 0.18, coat=1.0),
        "white_paint": mat_simple("RD_CeilingWhite", (0.86, 0.85, 0.83), 0.85),
    }


# ---------------------------------------------------------------------------
# Shape helpers


def lathe(bm, prof, centre, segs=16, sy=1.0, arc=(0.0, 2 * math.pi), cap=True):
    """Revolves (r, z) points around a vertical axis at centre (x, y, z0)."""
    cx, cy, cz = centre
    full = abs(arc[1] - arc[0] - 2 * math.pi) < 1e-6
    n = segs if full else segs + 1
    rings = []
    for i in range(n):
        a = arc[0] + (arc[1] - arc[0]) * i / segs
        rings.append([bm.verts.new((cx + r * math.cos(a), cy + sy * r * math.sin(a), cz + z)) for r, z in prof])
    pairs = [(rings[i], rings[(i + 1) % n]) for i in range(n if full else n - 1)]
    for r0, r1 in pairs:
        for k in range(len(prof) - 1):
            if prof[k][0] < 1e-6 and prof[k + 1][0] < 1e-6:
                continue
            q = list(dict.fromkeys([r0[k], r1[k], r1[k + 1], r0[k + 1]]))
            if len(q) >= 3:
                try:
                    bm.faces.new(q)
                except ValueError:
                    pass


def prism(bm, outline_xz, y0, y1, x_off=0.0, z_off=0.0, plane="XZ"):
    """Extrudes a 2D outline. plane XZ: outline in (x, z), thickness along y."""
    if plane == "XZ":
        f = [bm.verts.new((x_off + u, y0, z_off + v)) for u, v in outline_xz]
        k = [bm.verts.new((x_off + u, y1, z_off + v)) for u, v in outline_xz]
    else:  # YZ: outline in (y, z), thickness along x
        f = [bm.verts.new((y0, x_off + u, z_off + v)) for u, v in outline_xz]
        k = [bm.verts.new((y1, x_off + u, z_off + v)) for u, v in outline_xz]
    n = len(outline_xz)
    bm.faces.new(f)
    bm.faces.new(list(reversed(k)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((f[i], k[i], k[j], f[j]))


# ---------------------------------------------------------------------------
# Edge treatment and lights


BEVEL = {  # key: (width studs, segments)
    "marble_black": (0.05, 1), "marble_white": (0.04, 1), "lacquer": (0.05, 1), "nickel": (0.03, 1),
    "brass": (0.025, 1), "mahogany": (0.05, 1), "oak": (0.04, 1), "leather": (0.12, 2),
    "boucle": (0.3, 2), "velvet": (0.06, 1), "cloth_black": (0.1, 1), "cloth_ivory": (0.1, 1),
    "cloth_camel": (0.1, 1), "suede": (0.05, 1), "limestone": (0.06, 1), "limestone_dk": (0.05, 1),
    "granite": (0.05, 1), "bronze": (0.03, 1), "iron": (0.02, 1),
}
SUBSURF = {"mannequin": 1, "boucle_shell": 1, "suede": 1}
SOLIDIFY = {"boucle_shell": 0.22}
NO_SHADOW = {"glass", "door_glass", "lamp", "led", "linen_glow"}


def POST_FINISH(objs):
    for ob in objs:
        key = ob.name.split("_", 2)[-1]
        for k in list(BEVEL) + list(SUBSURF) + list(SOLIDIFY) + list(NO_SHADOW):
            if ob.name.endswith("_" + k):
                key = k
        if key in SOLIDIFY:
            m = ob.modifiers.new("Solidify", "SOLIDIFY")
            m.thickness, m.offset = SOLIDIFY[key], -1
        if key in BEVEL:
            w, segs = BEVEL[key]
            m = ob.modifiers.new("Bevel", "BEVEL")
            m.width, m.segments, m.limit_method = w, segs, "ANGLE"
            m.angle_limit = math.radians(30)
            m.harden_normals = True
            m.miter_outer = "MITER_ARC"
        if key in SUBSURF:
            m = ob.modifiers.new("Subsurf", "SUBSURF")
            m.levels = m.render_levels = SUBSURF[key]
        if key in BEVEL or key in SUBSURF:
            ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL").keep_sharp = True
        for p in ob.data.polygons:
            p.use_smooth = True
        if key in NO_SHADOW:
            ob.visible_shadow = False


def light_rig(collection_fn, name="maison_noir"):
    coll = collection_fn(f"RD_{name}_lights")
    for ob in list(coll.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for i, (kind, loc, p) in enumerate(LIGHTS):
        lt = bpy.data.lights.new(f"RD_L{i}", kind)
        lt.color = p.get("color", (1.0, 0.85, 0.68))
        lt.energy = p["energy"]
        if kind == "SPOT":
            lt.spot_size, lt.spot_blend, lt.shadow_soft_size = math.radians(p.get("cone", 42)), 0.45, 0.25
        elif kind == "AREA":
            lt.shape, lt.size, lt.size_y = "RECTANGLE", p["sx"], p["sy"]
        else:
            lt.shadow_soft_size = p.get("soft", 1.0)
        ob = bpy.data.objects.new(f"RD_L{i}", lt)
        ob.location = loc
        coll.objects.link(ob)


def render_quality(sc):
    sc.render.engine = "BLENDER_EEVEE"
    ee = sc.eevee
    for attr, val in (("use_raytracing", True), ("ray_tracing_method", "SCREEN"), ("use_shadows", True),
                      ("shadow_ray_count", 2), ("shadow_step_count", 8), ("use_fast_gi", True), ("taa_render_samples", 48)):
        try:
            setattr(ee, attr, val)
        except (AttributeError, TypeError):
            pass
    try:
        ee.ray_tracing_options.resolution_scale = "1"
    except (AttributeError, TypeError):
        pass
    vs = sc.view_settings
    try:
        vs.view_transform = "AgX"
        vs.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    vs.exposure = -0.2


# ---------------------------------------------------------------------------
# The interior


def noir_gallery(g, X0, X1, Y0, Y1, F, C):
    LIGHTS.clear()
    cx = (X0 + X1) / 2

    # floor: honed Carrara field with a Nero Marquina border band (inlay)
    g.box("floor", (X0 + 1.2, Y0 + 1.2, F - 0.4), (X1 - 1.2, Y1 - 1.2, F))
    for lo, hi in (((X0, Y0, F - 0.4), (X1, Y0 + 1.2, F)), ((X0, Y1 - 1.2, F - 0.4), (X1, Y1, F)),
                   ((X0, Y0 + 1.2, F - 0.4), (X0 + 1.2, Y1 - 1.2, F)), ((X1 - 1.2, Y0 + 1.2, F - 0.4), (X1, Y1 - 1.2, F))):
        g.box("marble_black", lo, hi)
    g.box("brass", (X0 + 1.2, Y0 + 1.2, F - 0.02), (X1 - 1.2, Y0 + 1.3, F + 0.005))  # brass inlay strip at the border

    # walls: book-matched Calacatta feature wall, limewash sides, fluted oak wainscot, nero skirting
    g.box("marble_white", (cx - 11, Y1 - 0.3, F), (cx + 11, Y1, C))
    g.box("nickel", (cx - 11.15, Y1 - 0.4, F), (cx - 11, Y1, C))
    g.box("nickel", (cx + 11, Y1 - 0.4, F), (cx + 11.15, Y1, C))
    for xs, sgn in ((X0, 1), (X1, -1)):
        lo_x, hi_x = (xs, xs + 0.3) if sgn > 0 else (xs - 0.3, xs)
        g.box("plaster", (lo_x, Y0, F), (hi_x, Y1, C))
        wx = xs + sgn * 0.3
        yy = Y0 + 0.4
        while yy < Y1 - 0.6:
            a, b = (wx, wx + 0.22) if sgn > 0 else (wx - 0.22, wx)
            g.box("oak_flute", (a, yy, F + 0.5), (b, yy + 0.4, F + 3.6))
            yy += 0.48
        a, b = (wx, wx + 0.36) if sgn > 0 else (wx - 0.36, wx)
        g.box("nickel", (a, Y0, F + 3.6), (b, Y1, F + 3.78))
        g.box("marble_black", (wx - 0.32 if sgn < 0 else wx, Y0, F), (wx if sgn < 0 else wx + 0.32, Y1, F + 0.5))
    for xa, xb in ((X0, cx - 11.15), (cx + 11.15, X1)):
        g.box("plaster", (xa, Y1 - 0.3, F), (xb, Y1, C))
    g.box("marble_black", (X0, Y1 - 0.62, F), (cx - 11.15, Y1 - 0.3, F + 0.5))
    g.box("marble_black", (cx + 11.15, Y1 - 0.62, F), (X1, Y1 - 0.3, F + 0.5))

    # ceiling: white, two recessed light slots, shadow-gap at the walls, HVAC slot, detectors
    g.box("white_paint", (X0, Y0, C), (X1, Y1, C + 0.6))
    for sx in (cx - 9, cx + 9):
        g.box("lacquer", (sx - 0.6, Y0 + 1, C - 0.04), (sx + 0.6, Y1 - 1, C))
        g.box("lamp", (sx - 0.36, Y0 + 1, C - 0.08), (sx + 0.36, Y1 - 1, C - 0.04))
        LIGHTS.append(("AREA", (sx, (Y0 + Y1) / 2, C - 0.2), {"energy": 5200, "sx": 0.7, "sy": Y1 - Y0 - 2}))
    g.box("lacquer", (cx - 0.14, Y0 + 6, C - 0.03), (cx + 0.14, Y1 - 8, C))
    g.cyl("white_paint", (cx + 4, Y0 + 14, C - 0.22), 0.3, 0.22, 12)
    g.cyl("nickel", (cx - 4, Y0 + 20, C - 0.16), 0.11, 0.16, 8)

    def downlight(px, py, energy=2600, cone=38):
        g.ring("nickel", (px, py, C - 0.03), 0.42, 0.05, 16)
        g.cyl("lacquer", (px, py, C - 0.3), 0.36, 0.3, 14)
        g.cyl("lamp", (px, py, C - 0.32), 0.2, 0.02, 12)
        LIGHTS.append(("SPOT", (px, py, C - 0.45), {"energy": energy, "cone": cone}))

    # wall hanging bays: backlit linen niche in a nero frame, nickel bar + brackets, soft garments
    def garment(key, bx, gy, top, length, width, sgn):
        hw = width / 2
        bot = top - length
        waist = top - length * 0.45
        outline = [
            (-0.18, top + 0.02), (0.18, top + 0.02), (hw * 0.62, top - 0.12), (hw * 0.92, top - 0.3), (hw, top - 0.55),
            (hw * 0.86, waist), (hw * 0.93, bot + 0.2), (hw * 0.9, bot), (-hw * 0.9, bot), (-hw * 0.93, bot + 0.2),
            (-hw * 0.86, waist), (-hw, top - 0.55), (-hw * 0.92, top - 0.3), (-hw * 0.62, top - 0.12),
        ]
        bm = g.get(key)
        prism(bm, outline, gy - 0.13, gy + 0.13, x_off=bx)
        for sd in (-1, 1):  # sleeves hang just in front of the body, slightly tapered
            sx = bx + sd * (hw * 0.8)
            sl = [(-0.2, top - 0.42), (0.2, top - 0.42), (0.16, top - 0.42 - length * 0.62), (-0.16, top - 0.42 - length * 0.62)]
            prism(bm, sl, gy - 0.2, gy - 0.13, x_off=sx)
        g.box("lacquer", (bx - 0.03, gy - 0.15, top - 0.05), (bx + 0.03, gy - 0.131, top - length * 0.5))  # placket line
        for sd in (-1, 1):  # lapels: narrow folded panels from collar to the first button
            lap = [(0.0, top - 0.02), (sd * 0.42, top - 0.25), (sd * 0.3, top - length * 0.42), (0.0, top - length * 0.5)]
            if sd > 0:
                lap.reverse()
            prism(bm, lap, gy - 0.16, gy - 0.13, x_off=bx)
        g.box("lacquer", (bx - 0.95, gy - 0.05, top + 0.0), (bx + 0.95, gy + 0.05, top + 0.12))  # hanger
        g.box("nickel", (bx - 0.03, gy - 0.03, top + 0.12), (bx + 0.03, gy + 0.03, top + 0.4))  # hook

    def hanging_bay(xs, sgn, y0, y1, colours):
        wall = xs + sgn * 0.3
        a, b = (wall, wall + 0.25) if sgn > 0 else (wall - 0.25, wall)
        g.box("linen_glow", (a, y0 + 0.3, F + 4.0), (b, y1 - 0.3, F + 9.4))
        for (ya, yb) in ((y0, y0 + 0.3), (y1 - 0.3, y1)):
            g.box("marble_black", (wall - 0.45 if sgn < 0 else wall, ya, F + 3.8), (wall if sgn < 0 else wall + 0.45, yb, F + 9.75))
        bx = wall + sgn * 1.1
        for yb in (y0 + 0.45, y1 - 0.45):
            g.box("nickel", (min(wall, bx), yb - 0.07, F + 7.0), (max(wall, bx), yb + 0.07, F + 7.14))
        g.box("nickel", (bx - 0.06, y0 + 0.35, F + 7.04), (bx + 0.06, y1 - 0.35, F + 7.18))
        g.box("oak", (min(wall, wall + sgn * 1.7), y0, F + 9.5), (max(wall, wall + sgn * 1.7), y1, F + 9.78))
        n = 7
        for i in range(n):
            gy = y0 + 1.0 + i * (y1 - y0 - 2.0) / (n - 1)
            col = colours[i % len(colours)]
            length = (3.7, 2.8, 3.2)[i % 3]
            width = (1.95, 1.8, 1.85)[i % 3]
            garment(col, bx, gy, F + 6.75, length, width, sgn)
        for i in range(3):  # folded knitwear stacks on the oak shelf
            fy = y0 + 1.3 + i * (y1 - y0 - 2.6) / 2
            for layer in range(3):
                lo = (min(wall + sgn * 0.3, wall + sgn * 1.45), fy - 0.62, F + 9.78 + layer * 0.24)
                hi = (max(wall + sgn * 0.3, wall + sgn * 1.45), fy + 0.62, F + 9.99 + layer * 0.24)
                g.box(colours[(i + layer) % len(colours)], lo, hi)
        downlight(wall + sgn * 3.2, (y0 + y1) / 2, 2200, 46)

    hanging_bay(X0, 1, Y0 + 7, Y0 + 14, ["cloth_black", "cloth_ivory", "cloth_camel"])
    hanging_bay(X0, 1, Y0 + 16, Y0 + 23, ["cloth_camel", "cloth_black", "cloth_ivory"])
    hanging_bay(X1, -1, Y0 + 16, Y0 + 23, ["cloth_black", "cloth_ivory", "cloth_black"])

    # shoe wall: floating nero shelves, LED under-glow, pairs of shoes (heel + toe shape)
    for k in range(4):
        z = F + 2.2 + k * 1.8
        g.box("marble_black", (X1 - 1.75, Y0 + 7, z), (X1 - 0.3, Y0 + 14, z + 0.24))
        g.box("led", (X1 - 1.65, Y0 + 7.1, z - 0.04), (X1 - 0.4, Y0 + 13.9, z))
        for j in range(3):
            sy = Y0 + 8.0 + j * 2.3
            for d in (0.0, 0.5):
                g.box("leather", (X1 - 1.5, sy + d, z + 0.24), (X1 - 0.7, sy + d + 0.4, z + 0.42))  # sole/vamp
                g.box("leather", (X1 - 0.95, sy + d + 0.05, z + 0.42), (X1 - 0.7, sy + d + 0.35, z + 0.75))  # heel counter
    downlight(X1 - 3.2, Y0 + 10.5, 2200, 46)

    # window displays: smooth mannequins in dresses on inset-top plinths, spotlit
    def mannequin(px, py, dress):
        bm = g.get("mannequin")
        lathe(bm, [(0.0, 6.92), (0.2, 6.85), (0.33, 6.55), (0.34, 6.3), (0.22, 5.98), (0.12, 5.9), (0.0, 5.88)], (px, py, F + 0.35), 12, sy=0.92)  # head
        lathe(bm, [(0.13, 5.95), (0.16, 5.55)], (px, py, F + 0.35), 10)  # neck
        for sd in (-1, 1):  # arms, slightly away from the body
            for (r0, z0, r1, z1, dx0, dx1) in ((0.13, 5.25, 0.09, 4.0, 0.58, 0.66), (0.09, 4.0, 0.07, 3.1, 0.66, 0.70)):
                seg = 8
                rings = []
                for z, r, dx in ((z1, r1, dx1), (z0, r0, dx0)):
                    rings.append([bm.verts.new((px + sd * dx + r * math.cos(2 * math.pi * i / seg), py + r * math.sin(2 * math.pi * i / seg), F + 0.35 + z)) for i in range(seg)])
                for i in range(seg):
                    j = (i + 1) % seg
                    bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
            lathe(bm, [(0.15, 1.6), (0.12, 0.6), (0.09, 0.25), (0.0, 0.22)], (px + sd * 0.22, py, F + 0.35), 8)  # legs under the hem
            g.sphere("mannequin", Vector((px + sd * 0.6, py, F + 0.35 + 5.22)), (0.17, 0.15, 0.15), 10)  # shoulder joint
            g.sphere("mannequin", Vector((px + sd * 0.71, py + 0.03, F + 0.35 + 2.92)), (0.07, 0.11, 0.2), 8)  # hand
        dbm = g.get(dress)
        lathe(dbm, [(0.17, 5.6), (0.6, 5.28), (0.66, 5.05), (0.6, 4.55), (0.46, 4.0), (0.62, 3.55), (0.72, 2.7), (0.84, 1.62), (0.0, 1.6)], (px, py, F + 0.35), 18, sy=0.68)
        g.cyl("nickel", (px, py, F + 0.2), 0.75, 0.12, 20)
        g.cyl("nickel", (px, py, F + 0.32), 0.05, 1.3, 8)

    def inset_plinth(px, py, w, d, h, key="marble_black"):
        g.box(key, (px - w / 2, py - d / 2, F), (px + w / 2, py + d / 2, F + h - 0.08))
        for (a, b) in (((px - w / 2, py - d / 2), (px + w / 2, py - d / 2 + 0.2)), ((px - w / 2, py + d / 2 - 0.2), (px + w / 2, py + d / 2)),
                       ((px - w / 2, py - d / 2), (px - w / 2 + 0.2, py + d / 2)), ((px + w / 2 - 0.2, py - d / 2), (px + w / 2, py + d / 2))):
            g.box(key, (a[0], a[1], F + h - 0.08), (b[0], b[1], F + h))  # raised rim: inset top
        g.box("nickel", (px - w / 2 + 0.2, py - d / 2 + 0.2, F + h - 0.1), (px + w / 2 - 0.2, py + d / 2 - 0.2, F + h - 0.08))

    for wx in (X0 + 6, X1 - 6):
        inset_plinth(wx, Y0 + 2.4, 7.0, 3.4, 0.6)
        mannequin(wx - 1.5, Y0 + 2.3, "cloth_black")
        mannequin(wx + 1.6, Y0 + 2.5, "cloth_ivory" if wx < cx else "cloth_camel")
        downlight(wx - 1.5, Y0 + 2.6, 2600, 30)
        downlight(wx + 1.6, Y0 + 2.6, 2600, 30)
        g.box("brass", (wx - 4, Y0 + 4.3, F - 0.01), (wx + 4, Y0 + 4.8, F + 0.01))  # floor grille
        for k in range(14):
            gx = wx - 3.8 + k * 0.56
            g.box("lacquer", (gx, Y0 + 4.36, F + 0.005), (gx + 0.3, Y0 + 4.74, F + 0.012))

    # centre table: black lacquer slab on two nero pedestals, nickel edge, folded stacks, books, tray
    g.box("lacquer", (cx - 3.6, Y0 + 11, F + 2.2), (cx + 3.6, Y0 + 14, F + 2.42))
    g.box("nickel", (cx - 3.62, Y0 + 10.98, F + 2.14), (cx + 3.62, Y0 + 14.02, F + 2.2))
    for lx in (cx - 2.6, cx + 2.6):
        g.box("marble_black", (lx - 0.55, Y0 + 11.4, F), (lx + 0.55, Y0 + 13.6, F + 2.14))
    for i, colk in enumerate(("cloth_ivory", "cloth_black", "cloth_camel")):
        fx = cx - 2.3 + i * 2.3
        for layer in range(3):
            g.box(colk, (fx - 0.78, Y0 + 11.9, F + 2.42 + layer * 0.28), (fx + 0.78, Y0 + 13.1, F + 2.68 + layer * 0.28))
    for k, (bw, bh) in enumerate(((1.1, 0.16), (1.0, 0.13), (1.15, 0.18))):  # coffee-table books
        g.box(("lacquer", "suede", "marble_black")[k], (cx + 2.4, Y0 + 11.3, F + 2.42 + k * 0.18), (cx + 2.4 + bw, Y0 + 12.1, F + 2.42 + k * 0.18 + bh))
    downlight(cx, Y0 + 12.5, 2400, 40)

    # plinths with bags and shoes
    def bag(px, py, z):
        g.box("leather", (px - 0.62, py - 0.28, z), (px + 0.62, py + 0.28, z + 0.95))
        g.box("brass", (px - 0.16, py - 0.31, z + 0.58), (px + 0.16, py - 0.27, z + 0.74))
        g.ring("leather", (px, py, z + 0.95), 0.38, 0.05, 14)

    for (px, py, h, item) in ((cx - 9, Y0 + 9, 2.0, "bag"), (cx + 9, Y0 + 9, 2.8, "shoe"), (cx - 6, Y0 + 19, 1.2, "shoe"), (cx + 6, Y0 + 19, 2.4, "bag")):
        inset_plinth(px, py, 2.3, 2.3, h)
        if item == "bag":
            bag(px, py, F + h - 0.1)
        else:
            for d in (-0.32, 0.32):
                g.box("leather", (px + d - 0.2, py - 0.5, F + h - 0.1), (px + d + 0.2, py + 0.5, F + h + 0.12))
                g.box("leather", (px + d - 0.17, py + 0.2, F + h + 0.12), (px + d + 0.17, py + 0.5, F + h + 0.45))
        downlight(px, py, 2000, 30)

    # jewellery vitrines: mahogany base, brass-edged glass case, ivory suede deck, busts with gold chains
    for vx in (cx - 7, cx + 7):
        vy0, vy1 = Y0 + 24, Y0 + 26.2
        g.box("mahogany", (vx - 1.4, vy0, F), (vx + 1.4, vy1, F + 2.3))
        g.box("brass", (vx - 1.42, vy0 - 0.02, F + 0.0), (vx + 1.42, vy1 + 0.02, F + 0.12))  # kick plate
        g.box("suede", (vx - 1.3, vy0 + 0.1, F + 2.3), (vx + 1.3, vy1 - 0.1, F + 2.4))
        g.box("glass", (vx - 1.32, vy0 + 0.08, F + 2.4), (vx + 1.32, vy1 - 0.08, F + 3.9))
        for (x0e, y0e, x1e, y1e) in ((vx - 1.34, vy0 + 0.06, vx + 1.34, vy0 + 0.12), (vx - 1.34, vy1 - 0.12, vx + 1.34, vy1 - 0.06)):
            g.box("brass", (x0e, y0e, F + 3.88), (x1e, y1e, F + 3.94))
            g.box("brass", (x0e, y0e, F + 2.38), (x1e, y1e, F + 2.44))
        for ex in (vx - 1.34, vx + 1.28):
            g.box("brass", (ex, vy0 + 0.06, F + 2.38), (ex + 0.06, vy1 - 0.06, F + 3.94))
        for k in range(2):
            bx = vx - 0.6 + k * 1.2
            lathe(g.get("suede"), [(0.0, 1.05), (0.12, 1.02), (0.13, 0.75), (0.42, 0.55), (0.45, 0.2), (0.3, 0.0), (0.0, 0.0)], (bx, vy0 + 1.1, F + 2.4), 12, sy=0.45)
            g.ring("brass", (bx, vy0 + 1.05, F + 3.05), 0.16, 0.018, 16)
        g.box("led", (vx - 1.2, vy0 + 0.3, F + 3.86), (vx + 1.2, vy0 + 0.4, F + 3.88))

    # cash wrap: monolithic nero, brass inlay, POS, orchids in a stone vase, stacked bags
    g.box("marble_black", (cx - 4.5, Y1 - 6.5, F), (cx + 4.5, Y1 - 4.0, F + 3.3))
    g.box("brass", (cx - 4.52, Y1 - 6.53, F + 2.4), (cx + 4.52, Y1 - 6.46, F + 2.55))
    g.box("lacquer", (cx + 1.5, Y1 - 5.25, F + 3.3), (cx + 2.6, Y1 - 4.6, F + 3.95))
    lathe(g.get("marble_white"), [(0.0, 0.0), (0.3, 0.0), (0.38, 0.35), (0.3, 0.8), (0.2, 0.85), (0.0, 0.85)], (cx - 3.0, Y1 - 5.2, F + 3.3), 14)
    for k in range(6):
        a = k * 1.05
        g.cyl("stem", (cx - 3.0 + 0.08 * math.cos(a), Y1 - 5.2 + 0.06 * math.sin(a), F + 4.1), 0.025, 1.4 + 0.18 * k, 5)
        for j in range(3):
            g.sphere("flower", Vector((cx - 3.0 + (0.3 + 0.1 * j) * math.cos(a), Y1 - 5.2 + 0.25 * math.sin(a), F + 5.2 + 0.18 * k - 0.25 * j)), (0.2, 0.2, 0.09), 8)
    for k in range(3):
        g.box("lacquer", (cx - 1.0 + k * 0.08, Y1 - 3.4, F + k * 1.22), (cx + 0.8 + k * 0.08, Y1 - 2.85, F + 1.18 + k * 1.22))
        g.ring("nickel", (cx - 0.1 + k * 0.08, Y1 - 3.12, F + 1.18 + k * 1.22), 0.25, 0.02, 10)  # rope handles
    g.box("white_paint", (cx + 4.0, Y1 - 0.34, F + 3.6), (cx + 4.4, Y1 - 0.3, F + 4.25))
    downlight(cx - 2.2, Y1 - 5.3, 2400, 40)
    downlight(cx + 2.2, Y1 - 5.3, 2400, 40)

    # lounge: rug, cushioned boucle sofa, two tub chairs on brass trumpet pedestals, side table, chandelier
    lx0, ly0 = X0 + 1.5, Y1 - 10
    g.box("rug", (lx0, ly0, F), (lx0 + 10, ly0 + 8.3, F + 0.1))
    g.box("boucle", (lx0 + 1, Y1 - 3.3, F + 0.32), (lx0 + 9, Y1 - 0.9, F + 1.15))  # sofa base
    g.box("boucle", (lx0 + 1.3, Y1 - 1.25, F + 1.15), (lx0 + 8.7, Y1 - 0.7, F + 3.0))  # back frame
    for s0 in (lx0 + 1.75, lx0 + 5.05):
        g.box("boucle", (s0, Y1 - 3.45, F + 1.1), (s0 + 3.2, Y1 - 1.3, F + 1.82))  # seat cushion
        for zz in (F + 1.12, F + 1.8):  # piping along the cushion front edges
            pip = g.get("cloth_ivory")
            prism(pip, [(-0.05, -0.05), (0.05, -0.05), (0.05, 0.05), (-0.05, 0.05)], s0 + 0.15, s0 + 3.05, x_off=Y1 - 3.46, z_off=zz, plane="YZ")
        sh = g.get("boucle")  # back cushion, leaning back 18 degrees
        prism(sh, [(Y1 - 1.55, F + 1.75), (Y1 - 1.0, F + 1.75), (Y1 - 0.75, F + 3.55), (Y1 - 1.25, F + 3.6)], s0, s0 + 3.2, plane="YZ")
    for ax in (lx0 + 1.0, lx0 + 8.35):  # rolled arms: lathed bolster on a plinth
        g.box("boucle", (ax, Y1 - 3.3, F + 0.32), (ax + 0.65, Y1 - 0.85, F + 2.0))
        arm = g.get("boucle")
        rings = []
        for j in range(9):
            yy = Y1 - 3.35 + j * (2.5 / 8)
            rings.append([arm.verts.new((ax + 0.33 + 0.42 * math.cos(2 * math.pi * i / 12), yy, F + 2.05 + 0.42 * math.sin(2 * math.pi * i / 12))) for i in range(12)])
        for r0, r1 in zip(rings, rings[1:]):
            for i in range(12):
                arm.faces.new((r0[i], r0[(i + 1) % 12], r1[(i + 1) % 12], r1[i]))
        arm.faces.new(list(reversed(rings[0])))
        arm.faces.new(rings[-1])
    for fx in (lx0 + 1.3, lx0 + 8.7):  # slim brass legs
        for fy in (Y1 - 3.1, Y1 - 1.1):
            g.cyl("brass", (fx, fy, F), 0.08, 0.32, 8)

    def tub_chair(px, py, facing):
        shell = g.get("boucle_shell")
        segs, rows = 14, 5
        grid = []
        for i in range(segs + 1):
            a = facing + math.radians(-125 + 250 * i / segs)
            t = abs(i / segs - 0.5) * 2
            top = 3.35 - 0.9 * t * t
            grid.append([shell.verts.new((px + 1.25 * math.cos(a), py + 1.25 * math.sin(a), F + 1.35 + (top - 1.35) * k / rows)) for k in range(rows + 1)])
        for i in range(segs):
            for k in range(rows):
                shell.faces.new((grid[i][k], grid[i + 1][k], grid[i + 1][k + 1], grid[i][k + 1]))
        lathe(g.get("boucle"), [(0.0, 1.75), (1.05, 1.75), (1.18, 1.62), (1.18, 1.38), (1.05, 1.3), (0.0, 1.3)], (px, py, F), 18)  # seat cushion
        lathe(g.get("brass"), [(0.0, 0.0), (0.95, 0.0), (0.95, 0.05), (0.32, 0.16), (0.14, 0.5), (0.11, 1.05), (0.28, 1.25), (0.0, 1.3)], (px, py, F), 24)

    tub_chair(lx0 + 2.6, ly0 + 2.4, math.radians(-90))
    tub_chair(lx0 + 7.4, ly0 + 2.4, math.radians(-90))
    lathe(g.get("marble_white"), [(0.0, 1.9), (0.9, 1.9), (0.9, 1.78), (0.35, 1.7), (0.3, 0.12), (0.6, 0.05), (0.6, 0.0), (0.0, 0.0)], (lx0 + 5, ly0 + 4.6, F), 20)
    g.cyl("lacquer", (lx0 + 5.3, ly0 + 4.4, F + 1.9), 0.25, 0.42, 12)
    g.box("suede", (lx0 + 4.1, ly0 + 4.6, F + 1.9), (lx0 + 5.0, ly0 + 5.5, F + 2.0))
    g.ring("brass", (lx0 + 5, ly0 + 4.5, C - 3.0), 2.2, 0.1, 40)
    g.ring("lamp", (lx0 + 5, ly0 + 4.5, C - 3.13), 2.2, 0.06, 40)
    for k in range(3):
        a = 2 * math.pi * k / 3
        px, py = lx0 + 5 + 2.2 * math.cos(a), ly0 + 4.5 + 2.2 * math.sin(a)
        g.cyl("brass", (px, py, C - 3.0), 0.025, 3.0, 6)
    LIGHTS.append(("POINT", (lx0 + 5, ly0 + 4.5, C - 3.4), {"energy": 900, "soft": 2.0}))
    for k, (ay, aw) in enumerate(((ly0 + 0.8, 3.0), (ly0 + 4.9, 2.4))):  # framed prints: frame, mat, print, glass
        zt = F + 9.0 - k * 0.8
        g.box("lacquer", (X0 + 0.3, ay, F + 5.0), (X0 + 0.48, ay + aw, zt))
        g.box("mat_board", (X0 + 0.48, ay + 0.12, F + 5.12), (X0 + 0.5, ay + aw - 0.12, zt - 0.12))
        g.box("photo" if k == 0 else "photo_b", (X0 + 0.5, ay + 0.45, F + 5.5), (X0 + 0.52, ay + aw - 0.45, zt - 0.45))

    # fitting rooms: plaster partitions, velvet curtains in soft folds on a nickel track, mirrors, stools
    fx0 = X1 - 9.5
    for px in (fx0, fx0 + 4.75):
        g.box("plaster", (px - 0.2, Y1 - 6.5, F), (px + 0.2, Y1, C))
    for k in range(2):
        rx0 = fx0 + k * 4.75 + 0.2
        rx1 = rx0 + 4.35
        g.box("nickel", (rx0, Y1 - 6.56, F + 9.0), (rx1, Y1 - 6.44, F + 9.14))
        vel = g.get("velvet")  # curtain: one sheet with sinusoidal folds
        cols = 22
        top, bot = F + 9.0, F + 0.15
        sheet = []
        for i in range(cols + 1):
            xx = rx0 + 0.1 + (rx1 - rx0 - 0.6) * i / cols
            yy = Y1 - 6.6 + 0.16 * math.sin(i * math.pi / 2)
            sheet.append((vel.verts.new((xx, yy, bot)), vel.verts.new((xx, yy, top))))
        for i in range(cols):
            vel.faces.new((sheet[i][0], sheet[i + 1][0], sheet[i + 1][1], sheet[i][1]))
        g.box("lacquer", (rx0 + 0.6, Y1 - 0.45, F + 0.3), (rx1 - 0.6, Y1 - 0.3, F + 9.5))
        g.box("nickel", (rx0 + 0.75, Y1 - 0.5, F + 0.45), (rx1 - 0.75, Y1 - 0.45, F + 9.35))
        g.box("brass", (rx0 + 0.2, Y1 - 3.5, F + 6.0), (rx0 + 0.4, Y1 - 3.3, F + 6.3))
        lathe(g.get("boucle"), [(0.0, 1.5), (0.62, 1.5), (0.66, 1.3), (0.6, 0.0), (0.0, 0.0)], (rx0 + 3.2, Y1 - 3.0, F), 16)
        downlight((rx0 + rx1) / 2, Y1 - 3.0, 1600, 50)

    # small details
    tx, ty, tz = cx + 3.0, Y1 - 5.6, F + 3.3  # brass perfume tray with three bottles on the cash wrap
    g.box("brass", (tx - 0.9, ty - 0.4, tz), (tx + 0.9, ty + 0.4, tz + 0.05))
    for k, h in enumerate((0.55, 0.7, 0.45)):
        lathe(g.get("perfume"), [(0.0, 0.0), (0.16, 0.0), (0.18, h * 0.8), (0.07, h * 0.85), (0.06, h), (0.0, h)], (tx - 0.55 + k * 0.55, ty, tz + 0.05), 10)
        g.cyl("lacquer", (tx - 0.55 + k * 0.55, ty, tz + 0.05 + h), 0.09, 0.18, 8)  # caps
    g.box("ceramic", (cx + 3.4, Y1 - 4.5, F + 3.3), (cx + 4.2, Y1 - 4.1, F + 3.62))  # tissue box
    g.box("mat_board", (cx + 3.55, Y1 - 4.45, F + 3.62), (cx + 4.05, Y1 - 4.15, F + 3.75))  # tissue
    for ox in (cx + 5.2, X0 + 8.0):  # duplex outlets at skirting height
        g.box("white_paint", (ox, Y1 - 0.34, F + 1.0), (ox + 0.35, Y1 - 0.3, F + 1.6))
    for (a, b) in (((lx0, ly0), (lx0 + 10, ly0 + 0.25)), ((lx0, ly0 + 8.05), (lx0 + 10, ly0 + 8.3)),
                   ((lx0, ly0), (lx0 + 0.25, ly0 + 8.3)), ((lx0 + 9.75, ly0), (lx0 + 10, ly0 + 8.3))):
        g.box("leather", (a[0], a[1], F), (b[0], b[1], F + 0.12))  # leather-bound rug edge

    # entrance: slim nickel security pedestals, door stops
    for sx in (cx - 3.8, cx + 3.8):
        g.box("nickel", (sx - 0.12, Y0 + 3.6, F), (sx + 0.12, Y0 + 4.2, F + 5.0))
        g.cyl("nickel", (sx * 0.4 + cx * 0.6, Y0 + 3.2, F), 0.12, 0.25, 8)
