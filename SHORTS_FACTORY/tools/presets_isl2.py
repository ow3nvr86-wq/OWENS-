"""Human-scale 3D sets for "Interstellar in a Minute" (v2), in the illustrated-history Shorts style the user picked
(see LOOK.md): detailed textured 3D (planks, wallpaper, concrete, corn, water, ice), strong warm key light with real
shadows, soft ink outlines (Freestyle) so the 2D characters sit in them, and a little glow. Original designs only:
no ship, robot or set from the film is copied.
  i_porch     a farmhouse porch at golden hour, dusty yard, truck and dead corn beyond
  i_corn      an aisle through dying corn, a dust storm wall rolling in
  i_bedroom   a kid's bedroom: bookshelf wall, window sun beams, dust stripes on the floorboards
  i_hangar    a secret base: a rocket on its stand, catwalks, consoles, a holo model of a ringed planet
  i_cabin     inside a small spaceship cabin: panels, glowing screens, a big window onto a ringed planet
  i_space     open space: a ringed planet, a glowing wormhole sphere, a ring ship
  i_miller    a shallow ocean planet: knee-deep water to the horizon, a mountain-high wave, a lander
  i_ice       a frozen planet: ice ground, ice cliffs, frozen clouds, a small habitat
  i_garg      a giant black hole with its glowing disk, a tiny ship in front
  i_tess      inside a lattice of bookshelf rooms with glowing gold strings
  i_hospital  a bright hospital room in a space station, the curved station world through the window
  i_station   inside a spinning cylinder station: houses and fields curving up overhead
Run: $BLENDER -b --factory-startup -P tools/bg_blender.py -- <out> i_porch ... --layers --extra tools/presets_isl2.py"""
import bpy, math, random, os, importlib.util
from mathutils import Vector

_d = os.path.dirname(os.path.abspath(__file__))
def _load(n):
    sp = importlib.util.spec_from_file_location(n, os.path.join(_d, n + '.py')); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
ISL = _load('presets_island'); FN2 = _load('presets_fn2')
box, cyl, cone, ball, m_emis, sunlight, _T = ISL.box, ISL.cyl, ISL.cone, ISL.ball, ISL.m_emis, ISL.sunlight, ISL._T
m_glow = ISL.m_glow
m_brick, m_planks, m_noise, m_plain, plane, outlines, glow = FN2.m_brick, FN2.m_planks, FN2.m_noise, FN2.m_plain, FN2.plane, FN2.outlines, FN2.glow
NAMES = ['i_porch', 'i_corn', 'i_bedroom', 'i_hangar', 'i_cabin', 'i_space', 'i_miller', 'i_ice', 'i_garg', 'i_tess', 'i_hospital', 'i_station']


# ---------------- worlds ----------------
def grad_world(sc, stops, strength=1.0, stars=0.0):
    """sky from a vertical colour ramp (stops: [(pos 0..1 bottom->top, (r,g,b))]); stars > 0 adds a star field"""
    w = bpy.data.worlds.new('isl'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['From Min'].default_value = -1; rm.inputs['From Max'].default_value = 1
    nt.links.new(sep.outputs['Z'], rm.inputs['Value'])
    rp = nt.nodes.new('ShaderNodeValToRGB'); el = rp.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1); el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p_, c_ in stops[1:-1]: e = el.new(p_); e.color = (*c_, 1)
    nt.links.new(rm.outputs['Result'], rp.inputs['Fac']); col = rp.outputs['Color']
    if stars:
        vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 260; nt.links.new(tc.outputs['Generated'], vo.inputs['Vector'])
        sr = nt.nodes.new('ShaderNodeMapRange'); sr.inputs['From Min'].default_value = 0.0; sr.inputs['From Max'].default_value = 0.045
        sr.inputs['To Min'].default_value = stars; sr.inputs['To Max'].default_value = 0.0; sr.clamp = True
        nt.links.new(vo.outputs['Distance'], sr.inputs['Value'])
        add = nt.nodes.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'; add.inputs['Factor'].default_value = 1.0
        nt.links.new(col, add.inputs[6]); nt.links.new(sr.outputs['Result'], add.inputs[7]); col = add.outputs[2]
    nt.links.new(col, bg.inputs['Color']); bg.inputs['Strength'].default_value = strength; nt.links.new(bg.outputs[0], out.inputs['Surface'])


def area(loc, energy, size, col, rot=(0, 0, 0)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot); L = bpy.context.object; L.data.energy = energy; L.data.size = size; L.data.color = col; return L


def point(loc, energy, col, r=0.3):
    bpy.ops.object.light_add(type='POINT', location=loc); L = bpy.context.object; L.data.energy = energy; L.data.color = col; L.data.shadow_soft_size = r; return L


def mesh_from(verts, faces, m, name='mesh', smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update(); o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o); o.data.materials.append(m)
    if smooth:
        for p_ in me.polygons: p_.use_smooth = True
    return o


def ringdisk(loc, r0, r1, m, rot=(0, 0, 0), seg=96):
    v, f = [], []
    for i in range(seg):
        a = math.tau * i / seg; v += [(math.cos(a) * r0, math.sin(a) * r0, 0), (math.cos(a) * r1, math.sin(a) * r1, 0)]
    for i in range(seg): j = (i + 1) % seg; f.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
    o = mesh_from(v, f, m, 'ring', smooth=False); o.location = loc; o.rotation_euler = rot; return o


def m_radial(name, inner, outer, strength=3.0):
    """emission ramp along the object's radius (for planet rings and the black-hole disk)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission'); tc = nt.nodes.new('ShaderNodeTexCoord')
    gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'; mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 1.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], gr.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeValToRGB'); el = rp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (*outer, 1); el[1].position, el[1].color = 1.0, (*inner, 1)
    nz = nt.nodes.new('ShaderNodeTexWave'); nz.wave_type = 'RINGS'; nz.inputs['Scale'].default_value = 6; nz.inputs['Distortion'].default_value = 2
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.35
    nt.links.new(gr.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], mx.inputs[6]); nt.links.new(nz.outputs['Color'], mx.inputs[7])
    nt.links.new(mx.outputs[2], e.inputs['Color']); e.inputs['Strength'].default_value = strength; nt.links.new(e.outputs[0], out.inputs['Surface'])
    return m


def m_banded(name, cols, scale=6.0, emis=0.0):
    """a gas giant: soft horizontal bands"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; tc = nt.nodes.new('ShaderNodeTexCoord')
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = scale; wv.inputs['Distortion'].default_value = 3; wv.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeValToRGB'); el = rp.color_ramp.elements; el[0].color = (*cols[0], 1); el[1].color = (*cols[-1], 1)
    for i, c_ in enumerate(cols[1:-1]): e = el.new((i + 1) / (len(cols) - 1)); e.color = (*c_, 1)
    nt.links.new(wv.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.9
    if emis: nt.links.new(rp.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emis
    return m


def m_water(name, col, rough=0.08):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = 0.6
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 1.6; wv.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector']); bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.25; bm.inputs['Distance'].default_value = 0.4
    nt.links.new(wv.outputs['Fac'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], b.inputs['Normal']); return m


def noink(sc, objs):
    """keep these out of the ink outlines (thin leaves, dust, glow): Freestyle would turn them into black scribbles"""
    col = bpy.data.collections.get('noink') or bpy.data.collections.new('noink')
    if col.name not in sc.collection.children: sc.collection.children.link(col)
    for o in objs:
        for c_ in list(o.users_collection): c_.objects.unlink(o)
        col.objects.link(o)
    ls = sc.view_layers[0].freestyle_settings.linesets[0]; ls.select_by_collection = True; ls.collection = col; ls.collection_negation = 'EXCLUSIVE'


def since(n0): return [o for o in bpy.context.scene.objects if o.get('_n', 0) >= n0]


# ---------------- props ----------------
PAL = None
def palette():
    global PAL
    if PAL is None:
        cols = [(0.62, 0.12, 0.1), (0.1, 0.3, 0.6), (0.85, 0.6, 0.12), (0.15, 0.42, 0.25), (0.45, 0.15, 0.45), (0.85, 0.82, 0.72), (0.12, 0.12, 0.16), (0.7, 0.35, 0.1), (0.2, 0.55, 0.6)]
        PAL = [m_plain('book%d' % i, c, 0.55) for i, c in enumerate(cols)]
    return PAL


def bookshelf(x0, y, z0, w, h, depth, wood, rows=5, face=-1, seed=3):
    """an open bookshelf against a wall (front faces -y when face=-1), packed with books"""
    rnd = random.Random(seed); t = 0.05
    for sx in (0, 1): box((x0 + sx * w, y, z0 + h / 2), (t, depth, h), wood)
    box((x0 + w / 2, y - face * depth / 2, z0 + h / 2), (w, 0.02, h), wood)
    for r in range(rows + 1): box((x0 + w / 2, y, z0 + r * h / rows), (w, depth, t), wood)
    for r in range(rows):
        x = x0 + t; zb = z0 + r * h / rows + t / 2
        while x < x0 + w - 0.06:
            bw = rnd.uniform(0.025, 0.06); bh = rnd.uniform(0.6, 0.92) * (h / rows - t)
            if rnd.random() < 0.08: x += bw; continue
            box((x + bw / 2, y + face * rnd.uniform(0, 0.03), zb + bh / 2), (bw * 0.92, depth * 0.85, bh), rnd.choice(palette()), (0, rnd.uniform(-0.05, 0.05) if rnd.random() < 0.1 else 0, 0))
            x += bw


def corn(x, y, h, stalk, leaf, rnd, lean=0.0):
    out = [cyl((x, y, h / 2), 0.03, h, stalk, (lean, rnd.uniform(-0.1, 0.1), 0), 6)]
    for k in range(5):
        a = rnd.uniform(0, math.tau); z = h * (0.25 + 0.15 * k)
        out.append(box((x + math.cos(a) * 0.3, y + math.sin(a) * 0.3, z - 0.08), (0.62, 0.11, 0.015), leaf, (0.0, rnd.uniform(0.25, 0.7), a)))
    return out


def house(x, y, w, d, h, wall, roof, win, rot=0.0):
    box((x, y, h / 2), (w, d, h), wall, (0, 0, rot)); cone((x, y, h + w * 0.28), w * 0.75, w * 0.56, roof, 4, (0, 0, rot + math.pi / 4))
    c, s = math.cos(rot), math.sin(rot)
    for dx in (-w * 0.25, w * 0.25): box((x + dx * c - (-d / 2 - 0.02) * s, y + dx * s + (-d / 2 - 0.02) * c, h * 0.55), (w * 0.2, 0.05, h * 0.28), win, (0, 0, rot))


def truck(x, y, rot, col, dark, glass):
    m = m_plain('truck', col, 0.45); c, s = math.cos(rot), math.sin(rot)
    def P(dx, dy, z): return (x + dx * c - dy * s, y + dx * s + dy * c, z)
    box(P(0, 0.6, 0.8), (1.9, 2.0, 0.8), m, (0, 0, rot)); box(P(0, -0.1, 1.45), (1.8, 1.3, 0.7), m, (0, 0, rot)); box(P(0, -0.12, 1.5), (1.82, 1.1, 0.45), glass, (0, 0, rot))
    box(P(0, -1.6, 0.85), (1.9, 2.2, 0.55), m, (0, 0, rot)); box(P(0, -2.65, 1.0), (1.9, 0.1, 0.4), dark, (0, 0, rot))
    for dx in (-0.95, 0.95):
        for dy in (1.1, -1.8): cyl(P(dx, dy, 0.38), 0.38, 0.3, dark, (0, math.pi / 2, rot), 16)


def lander(x, y, z, scale, white, dark, glow_):
    s = scale
    box((x, y, z + 1.2 * s), (3.2 * s, 6.0 * s, 1.6 * s), white); box((x, y + 2.2 * s, z + 1.9 * s), (2.6 * s, 1.6 * s, 0.6 * s), dark)
    box((x, y - 2.9 * s, z + 1.2 * s), (2.2 * s, 0.4 * s, 1.0 * s), dark)
    for sx in (-1, 1):
        box((x + sx * 2.0 * s, y - 0.5 * s, z + 1.0 * s), (0.9 * s, 4.0 * s, 0.35 * s), white); cyl((x + sx * 1.3 * s, y, z + 0.3 * s), 0.12 * s, 0.9 * s, dark, v=8)
    for k in range(4): box((x + 1.61 * s, y - 1.5 * s + k * 0.9 * s, z + 1.5 * s), (0.05, 0.5 * s, 0.35 * s), glow_)


def ringship(c, r, mod, dark, glow_, tilt=(0.4, 0.0, 0.3)):
    root = bpy.data.objects.new('ringship', None); bpy.context.collection.objects.link(root); root.location = c; root.rotation_euler = tilt
    def add(o): o.parent = root; return o
    for k in range(10):
        a = math.tau * k / 10; add(box((math.cos(a) * r, math.sin(a) * r, 0), (r * 0.42, r * 0.3, r * 0.22), mod, (0, 0, a + math.pi / 2)))
        add(cyl((math.cos(a) * r * 0.5, math.sin(a) * r * 0.5, 0), r * 0.03, r * 0.9, dark, (math.pi / 2, 0, a + math.pi / 2), 8))
        add(box((math.cos(a) * r * 1.0, math.sin(a) * r * 1.0, r * 0.12), (r * 0.2, r * 0.05, r * 0.02), glow_, (0, 0, a + math.pi / 2)))
    add(cyl((0, 0, 0), r * 0.16, r * 0.4, mod, v=16))
    return root


def stars_far(n, R, m, rnd):
    for _ in range(n):
        a, b = rnd.uniform(0, math.tau), rnd.uniform(-1, 1); q = math.sqrt(1 - b * b)
        ball((R * q * math.cos(a), R * q * math.sin(a), R * b), rnd.uniform(0.6, 2.0) * R / 2000, m, 1)


# ---------------- presets ----------------
def build(preset, sc, M, Hh):
    if preset not in NAMES: return False
    global PAL
    _T.clear(); PAL = None; rnd = random.Random(11); random.seed(11)
    cam = Hh['cam']; sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = 0.3
    outlines(sc, thickness=1.5, col=(0.1, 0.07, 0.08))
    sc.view_layers[0].freestyle_settings.linesets[0].linestyle.alpha = 0.6
    dark = m_plain('dark', (0.04, 0.035, 0.045), 0.7); glass = m_plain('glass', (0.18, 0.26, 0.36), 0.08)
    wood = m_planks('wood', (0.36, 0.2, 0.1), (0.3, 0.16, 0.08), 2.0); woodL = m_planks('woodL', (0.55, 0.36, 0.2), (0.48, 0.3, 0.16), 2.4)
    winW = m_emis('winWarm', (1.0, 0.72, 0.35), 3.0, (0.9, 0.7, 0.4))
    if preset == 'i_porch':                        # porch at golden hour, the dusty yard and dead corn beyond
        grad_world(sc, [(0.0, (0.55, 0.32, 0.16)), (0.5, (0.95, 0.55, 0.22)), (0.56, (0.98, 0.72, 0.4)), (0.75, (0.62, 0.55, 0.5)), (1.0, (0.3, 0.36, 0.5))], 1.0)
        deck = m_planks('deck', (0.42, 0.26, 0.13), (0.36, 0.21, 0.1), 1.6)
        siding = m_brick('siding', (0.82, 0.78, 0.68), (0.78, 0.74, 0.64), (0.5, 0.46, 0.4), 1.6, 4.0, 0.16)
        dirt = m_noise('yard', (0.42, 0.28, 0.15), (0.6, 0.42, 0.24), 2.5, 0.95, 0.4)
        plane((0, 60, -0.6), (400, 400), dirt)
        box((0.2, 2.0, -0.3), (5.2, 14, 0.6), deck)                                  # the porch deck
        box((-2.4, 2.0, 2.0), (0.2, 14, 4.6), siding)                                # the house wall (left)
        box((-2.28, 1.2, 1.1), (0.08, 1.0, 2.2), m_noise('door', (0.25, 0.3, 0.35), (0.3, 0.36, 0.4), 30, 0.6, 0.1))
        for y in (-2.6, 4.5): box((-2.28, y, 1.6), (0.06, 1.2, 1.3), winW); box((-2.25, y, 1.6), (0.1, 1.36, 0.08), woodL); box((-2.25, y, 1.6), (0.1, 0.08, 1.44), woodL)
        box((0.4, 2.0, 3.2), (5.6, 14.4, 0.15), m_plain('roofP', (0.3, 0.17, 0.1), 0.8))
        for y in (-4.6, -1.0, 2.6, 6.2): box((2.6, y, 1.4), (0.18, 0.18, 3.4), woodL)
        box((2.6, 2.0, 0.9), (0.08, 14, 0.1), woodL); box((2.6, 2.0, 0.25), (0.08, 14, 0.08), woodL)
        for k in range(40): box((2.6, -4.8 + k * 0.35, 0.55), (0.05, 0.05, 0.7), woodL)
        cyl((-1.3, -1.6, 0.45), 0.35, 0.9, m_plain('barrel', (0.3, 0.2, 0.12), 0.8), v=16)
        box((-1.8, 4.0, 0.5), (0.6, 1.6, 0.06), woodL); box((-1.8, 4.0, 0.95), (0.06, 1.6, 0.8), woodL)    # a bench
        truck(9.0, 10.0, 0.5, (0.32, 0.42, 0.45), dark, glass)
        stalk = m_plain('stalk', (0.55, 0.45, 0.22), 0.9); leaf = m_plain('leafD', (0.62, 0.5, 0.25), 0.9)
        CORN = []
        for r_ in range(16):
            for k in range(30): CORN += corn(14 + r_ * 1.1 + rnd.uniform(-0.15, 0.15), -10 + k * 1.4 + rnd.uniform(-0.3, 0.3), rnd.uniform(1.6, 2.3), stalk, leaf, rnd, rnd.uniform(-0.15, 0.15))
        noink(sc, CORN)
        for k in range(30): box((6 + k * 0.0, -12 + k * 2.4, 0.5), (0.08, 0.08, 1.0), woodL)
        box((6, 24, 0.85), (0.05, 72, 0.06), woodL)
        cyl((-30, 70, 9), 0.25, 18, dark, v=8)                                       # a water tower on the horizon
        cyl((-30, 70, 18), 2.4, 3.2, m_plain('tank', (0.5, 0.48, 0.45), 0.6), v=20); cone((-30, 70, 20.2), 2.6, 1.2, dark, 20)
        noink(sc, [ball((rnd.uniform(-80, 140), rnd.uniform(120, 260), rnd.uniform(4, 14)), rnd.uniform(14, 30), m_glow('haze%d' % k, (0.95, 0.65, 0.35), 0.4, 0.12), 2, (2.2, 1, 0.6)) for k in range(14)])
        sunlight(9, 55, 5.5, (1.0, 0.64, 0.34)); area((0.5, 0.5, 3.0), 160, 3.0, (1.0, 0.78, 0.55)); sc.view_settings.exposure = 0.8
        cam(sc, (0.4, -6.2, 1.5), (2.6, 8.0, 1.2), lens=19, focus=5.0, fstop=4)
    elif preset == 'i_corn':                       # an aisle through dying corn, a dust storm wall on the horizon
        grad_world(sc, [(0.0, (0.5, 0.33, 0.18)), (0.5, (0.86, 0.6, 0.32)), (0.62, (0.82, 0.6, 0.38)), (1.0, (0.45, 0.42, 0.45))], 1.0)
        dirt = m_noise('cornDirt', (0.38, 0.24, 0.12), (0.58, 0.42, 0.24), 4, 0.95, 0.5)
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=100, y_subdivisions=100, size=500, location=(0, 200, 0)); gnd = bpy.context.object
        for v in gnd.data.vertices: x, y = v.co.x, v.co.y + 200; v.co.z = 0.12 * math.sin(x * 1.6) + 0.6 * math.sin(y * 0.02) * math.cos(x * 0.03)
        gnd.data.materials.append(dirt)
        stalk = m_plain('stalkC', (0.55, 0.46, 0.22), 0.9); leafs = [m_plain('leafC%d' % i, c, 0.9) for i, c in enumerate([(0.66, 0.55, 0.26), (0.56, 0.42, 0.18), (0.5, 0.55, 0.22), (0.4, 0.5, 0.2)])]; CORN = []
        for sx in (-1, 1):
            for r_ in range(9):
                x0 = sx * (1.5 + r_ * 0.95)
                for k in range(46):
                    y = -6 + k * 1.05 + rnd.uniform(-0.2, 0.2); h = rnd.uniform(1.7, 2.4) * (0.6 if rnd.random() < 0.15 else 1)
                    CORN += corn(x0 + rnd.uniform(-0.15, 0.15), y, h, stalk, rnd.choice(leafs), rnd, rnd.uniform(-0.2, 0.2))
        for k in range(30): ball((rnd.uniform(-1.2, 1.2), rnd.uniform(-2, 40), 0.05), rnd.uniform(0.05, 0.14), m_plain('clod', (0.35, 0.22, 0.12), 0.95), 1, (1.4, 1, 0.5))
        storm = [m_glow('storm%d' % i, c, 0.9, 0.55) for i, c in enumerate([(0.55, 0.36, 0.2), (0.48, 0.3, 0.16), (0.62, 0.42, 0.24)])]
        for k in range(110):
            x = -300 + k * 5.5 + rnd.uniform(-3, 3); CORN.append(ball((x, 230 + rnd.uniform(-25, 25), rnd.uniform(-10, 80)), rnd.uniform(22, 44), rnd.choice(storm), 3))
        for k in range(30): CORN.append(ball((rnd.uniform(-200, 200), rnd.uniform(150, 200), rnd.uniform(0, 20)), rnd.uniform(14, 26), m_glow('dustH%d' % k, (0.85, 0.6, 0.35), 0.35, 0.18), 2, (2, 1, 0.6)))
        noink(sc, CORN)
        house(-34, 120, 10, 8, 6, m_brick('farmW', (0.8, 0.76, 0.66), (0.75, 0.7, 0.6), (0.5, 0.45, 0.4), 1.6, 4.0, 0.16), m_plain('farmR', (0.35, 0.18, 0.1), 0.8), winW, 0.3)
        sunlight(14, 25, 5.0, (1.0, 0.68, 0.38)); sunlight(40, 200, 0.8, (0.6, 0.6, 0.8)); sc.view_settings.exposure = 0.6
        cam(sc, (0.2, -8, 1.55), (0.0, 60, 4.0), lens=20, focus=6.0, fstop=4)
    elif preset == 'i_bedroom':                    # a kid's room: bookshelf wall, sun beams through the window, dust stripes
        grad_world(sc, [(0.0, (0.6, 0.45, 0.3)), (1.0, (0.9, 0.7, 0.45))], 0.6)
        floor = m_planks('floorB', (0.45, 0.28, 0.15), (0.38, 0.23, 0.12), 2.2)
        paper = m_brick('wallpaper', (0.86, 0.78, 0.6), (0.82, 0.74, 0.56), (0.76, 0.66, 0.5), 3.0, 0.08, 1.0)
        box((0, 2, -0.05), (7, 10, 0.1), floor); box((0, 4.6, 1.5), (7, 0.1, 3.2), paper); box((-3.4, 2, 1.5), (0.1, 10, 3.2), paper); box((0, 2, 3.05), (7, 10, 0.1), m_plain('ceil', (0.85, 0.8, 0.7), 0.8))
        box((3.4, 1.0, 0.35), (0.1, 10, 0.7), paper); box((3.4, 1.0, 2.85), (0.1, 10, 0.5), paper)
        box((3.4, -2.6, 1.6), (0.1, 3.0, 2.1), paper); box((3.4, 4.2, 1.6), (0.1, 2.0, 2.1), paper)      # the window gap (y -1.1..3.2)
        box((3.42, 1.05, 1.6), (0.06, 0.08, 2.1), woodL); box((3.42, 1.05, 1.6), (0.06, 4.3, 0.08), woodL)
        bookshelf(-2.9, 4.38, 0.0, 3.4, 2.5, 0.38, wood, 6, -1, 5)                   # the bookshelf wall
        box((-1.2, 4.2, 2.6), (0.5, 0.25, 0.25), m_plain('toyLander', (0.85, 0.85, 0.8), 0.4))       # a toy lander on top
        bed = m_planks('bedF', (0.42, 0.22, 0.12), (0.36, 0.18, 0.1), 1.0); quilt = m_brick('quilt', (0.35, 0.55, 0.8), (0.9, 0.75, 0.3), (0.95, 0.92, 0.85), 2.2, 0.5, 0.5)
        box((1.9, 3.0, 0.3), (2.2, 3.0, 0.6), bed); box((1.9, 3.0, 0.68), (2.1, 2.9, 0.2), quilt); box((1.9, 4.35, 0.8), (2.2, 0.12, 1.4), bed); ball((1.9, 4.0, 0.86), 0.32, m_plain('pillow', (0.95, 0.94, 0.9), 0.8), 2, (2, 1, 0.45))
        cyl((-2.8, 0.2, 0.4), 0.3, 0.8, wood, v=16); cyl((-2.8, 0.2, 1.05), 0.03, 0.5, dark, v=8); cone((-2.8, 0.2, 1.38), 0.22, 0.25, m_emis('lampB', (1.0, 0.8, 0.5), 2.0), 16)
        sand = m_noise('dustSand', (0.5, 0.36, 0.22), (0.6, 0.45, 0.3), 60, 0.95, 0.2); DUST = []
        for k, on in enumerate([1, 0, 1, 1, 0, 1, 0, 0, 1, 1, 1, 0, 1]):
            w_ = 0.09 if on else 0.03; DUST.append(box((-1.6 + k * 0.26, 1.0, 0.004), (w_, 3.0, 0.004), sand))
        noink(sc, DUST)
        noink(sc, [ball((rnd.uniform(-2, 3), rnd.uniform(-1, 3), rnd.uniform(0.3, 2.6)), 0.008, m_emis('mote', (1.0, 0.85, 0.6), 4), 1) for k in range(120)])
        sunlight(24, 95, 7.0, (1.0, 0.7, 0.4)); area((3.9, 1.0, 1.7), 900, 2.5, (1.0, 0.78, 0.5), (0, math.radians(-90), 0)); area((0, 1, 2.9), 120, 2.5, (1.0, 0.85, 0.7)); sc.view_settings.exposure = 0.7
        cam(sc, (0.6, -3.4, 1.35), (-0.6, 4.4, 1.0), lens=17, focus=4.5, fstop=4)
    elif preset == 'i_hangar':                     # the secret base
        grad_world(sc, [(0.0, (0.02, 0.02, 0.03)), (1.0, (0.05, 0.06, 0.08))], 0.5)
        conc = m_noise('concrete', (0.32, 0.32, 0.33), (0.44, 0.44, 0.45), 6, 0.8, 0.2); panel = m_brick('panelH', (0.28, 0.3, 0.33), (0.24, 0.26, 0.29), (0.14, 0.15, 0.17), 0.6, 0.5, 0.5)
        steel = m_plain('steel', (0.45, 0.47, 0.5), 0.35, 0.7); yellow = m_brick('hazard', (0.9, 0.7, 0.1), (0.08, 0.08, 0.08), (0.9, 0.7, 0.1), 2.0, 0.5, 4)
        box((0, 30, -0.05), (60, 80, 0.1), conc); box((0, 52, 15), (60, 0.5, 30), panel); box((-24, 30, 15), (0.5, 80, 30), panel); box((24, 30, 15), (0.5, 80, 30), panel)
        for k in range(8): box((0, 2 + k * 7, 29), (60, 0.5, 1.2), steel); box((-20 + k * 5.7, 30, 28.4), (0.4, 80, 0.4), steel)
        for k in range(6):
            for j in range(3): box((-14 + j * 14, 6 + k * 8, 27.6), (2.4, 0.8, 0.12), m_emis('hl%d%d' % (k, j), (0.85, 0.9, 1.0), 12))
        white = m_plain('rocketWh', (0.9, 0.9, 0.88), 0.35); band = m_plain('rocketBand', (0.08, 0.08, 0.1), 0.5)
        cyl((0, 34, 13), 2.4, 22, white, v=32); cone((0, 34, 27.5), 2.4, 7, white, 32)
        for z in (6, 12, 18, 23): cyl((0, 34, z), 2.45, 0.5, band, v=32)
        for sx in (-1, 1): cyl((sx * 3.6, 34, 8), 1.0, 14, white, v=20); cone((sx * 3.6, 34, 16), 1.0, 3, white, 20)
        for k in range(4): cone((math.cos(k * 1.57) * 1.6, 34 + math.sin(k * 1.57) * 1.6, 1.2), 0.9, 2.0, dark, 16, (math.pi, 0, 0))
        for sx in (-1, 1):                       # the launch frame
            for z in range(0, 26, 4): box((sx * 6.5, 34, z + 2), (0.3, 6, 0.3), steel)
            for sy in (-1, 1): box((sx * 6.5, 34 + sy * 3, 14), (0.4, 0.4, 28), steel)
        box((0, 34, 0.4), (16, 12, 0.8), yellow)
        for k in range(5): box((-14 + k * 1.8, 12, 0.6), (1.4, 0.9, 1.2), panel); box((-14 + k * 1.8, 11.7, 1.25), (1.1, 0.05, 0.5), m_emis('scr%d' % k, (0.2, 0.9, 0.6) if k % 2 else (0.3, 0.6, 1.0), 2.5))
        box((3.6, 4.0, 0.5), (2.2, 1.6, 1.0), steel)                                  # the holo table, right
        cyl((3.6, 4.0, 1.02), 0.9, 0.05, m_emis('holoBase', (0.3, 0.8, 1.0), 4), v=32)
        ball((3.6, 4.0, 2.0), 0.42, m_banded('holoPlanet', [(1.0, 0.75, 0.4), (0.9, 0.55, 0.25), (1.0, 0.85, 0.6)], 6, 1.6), 3)
        ringdisk((3.6, 4.0, 2.0), 0.55, 0.95, m_glow('holoRing', (1.0, 0.8, 0.5), 3.0, 0.6), (math.radians(70), 0, 0.3))
        ball((2.7, 4.0, 2.4), 0.16, m_glow('holoWorm', (0.6, 0.8, 1.0), 6, 0.8), 3)
        for k in range(10): box((2.4 + k * 0.25, 4.0, 1.0 + k * 0.1), (0.02, 0.02, 0.02), m_emis('hp%d' % k, (0.4, 0.9, 1.0), 6))
        area((0, 20, 26), 6000, 20, (0.9, 0.95, 1.0)); point((3.6, 4.0, 2.0), 300, (0.5, 0.85, 1.0), 0.5); point((-14, 11, 2), 200, (0.4, 1.0, 0.7), 1)
        sunlight(30, 140, 0.6, (1.0, 0.8, 0.6))
        cam(sc, (1.2, -6.5, 1.5), (0.8, 30, 7.0), lens=17, focus=7.0, fstop=4)
    elif preset == 'i_cabin':                      # inside a small spaceship cabin, a big window on a ringed planet
        grad_world(sc, [(0.0, (0.0, 0.0, 0.01)), (1.0, (0.01, 0.01, 0.03))], 1.0, stars=6.0)
        panel = m_brick('panelC', (0.62, 0.6, 0.56), (0.56, 0.54, 0.5), (0.25, 0.24, 0.22), 1.2, 0.6, 0.4); floor = m_brick('floorC', (0.2, 0.21, 0.23), (0.17, 0.18, 0.2), (0.1, 0.1, 0.12), 3, 0.5, 0.5)
        box((0, 2, -0.05), (4.4, 8, 0.1), floor); box((0, 2, 2.6), (4.4, 8, 0.1), panel)
        for sx in (-1, 1): box((sx * 2.2, 2, 1.3), (0.1, 8, 2.6), panel)
        box((0, 5.5, 0.4), (4.4, 0.1, 0.8), panel); box((0, 5.5, 2.35), (4.4, 0.1, 0.5), panel)
        for sx in (-1, 1): box((sx * 1.85, 5.5, 1.35), (0.7, 0.1, 1.4), panel)
        for sx in (-1, 0, 1): box((sx * 0.75, 5.45, 1.35), (0.08, 0.14, 1.4), dark)
        for k in range(4):
            for sx in (-1, 1): box((sx * 2.13, 0.2 + k * 1.2, 1.4), (0.05, 0.8, 0.5), m_emis('cs%d%d' % (k, sx), [(0.2, 0.9, 0.5), (1.0, 0.6, 0.2), (0.3, 0.6, 1.0), (0.9, 0.3, 0.3)][(k + sx) % 4], 2.2))
        box((0, 4.9, 0.55), (3.6, 0.8, 0.12), panel); box((0, 4.6, 0.75), (3.0, 0.1, 0.35), m_emis('dash', (0.3, 0.9, 0.7), 1.5))
        sat = m_banded('saturnC', [(0.86, 0.7, 0.45), (0.75, 0.58, 0.36), (0.95, 0.85, 0.62), (0.8, 0.65, 0.4)], 7, 0.0)
        ball((24, 200, 30), 80, sat, 4); ringdisk((24, 200, 30), 100, 170, m_radial('satRing', (0.95, 0.85, 0.65), (0.5, 0.42, 0.3), 1.2), (math.radians(76), 0, math.radians(-14)))
        sunlight(12, 20, 5.0, (1.0, 0.92, 0.8)); area((0, 2, 2.5), 220, 2.0, (1.0, 0.8, 0.55)); point((0, 4.6, 1.0), 60, (0.3, 0.9, 0.7), 0.5); point((-1.6, 1.0, 2.0), 80, (1.0, 0.6, 0.3), 0.3); sc.view_settings.exposure = 0.5
        cam(sc, (0.3, -1.4, 1.45), (0.0, 6.0, 1.3), lens=16, focus=4.0, fstop=4)
    elif preset == 'i_space':                      # a ringed planet, a wormhole, a ring ship
        grad_world(sc, [(0.0, (0.0, 0.0, 0.01)), (1.0, (0.01, 0.0, 0.03))], 1.0, stars=7.0)
        sat = m_banded('saturnS', [(0.86, 0.7, 0.45), (0.75, 0.58, 0.36), (0.95, 0.85, 0.62), (0.8, 0.65, 0.4)], 7, 0.0)
        ball((-170, 950, -170), 150, sat, 4); ringdisk((-170, 950, -170), 190, 330, m_radial('satRingS', (0.95, 0.85, 0.65), (0.45, 0.38, 0.28), 1.4), (math.radians(14), math.radians(-8), 0))
        ball((60, 300, 110), 22, m_glow('worm', (0.55, 0.75, 1.0), 6, 0.55), 4); ball((60, 300, 110), 30, m_glow('worm2', (0.45, 0.6, 1.0), 3, 0.18), 3)
        ringdisk((60, 300, 110), 24, 34, m_glow('wormRing', (0.8, 0.9, 1.0), 6, 0.35), (math.radians(80), 0, 0.2))
        ringship((-4, 60, 4), 3.0, m_plain('shipW', (0.88, 0.88, 0.86), 0.4), dark, m_emis('shipG', (1.0, 0.8, 0.4), 5), (math.radians(65), 0.15, 0.4))
        sunlight(20, 40, 6.0, (1.0, 0.93, 0.82))
        cam(sc, (0, -6, 2), (0, 200, 30), lens=22, focus=30, fstop=11)
    elif preset == 'i_miller':                     # knee-deep ocean, a mountain-high wave far off, the lander
        grad_world(sc, [(0.0, (0.25, 0.35, 0.42)), (0.5, (0.62, 0.72, 0.78)), (0.62, (0.55, 0.64, 0.72)), (1.0, (0.24, 0.3, 0.42))], 1.1)
        water = m_water('sea', (0.12, 0.3, 0.36)); sandb = m_noise('seabed', (0.45, 0.42, 0.34), (0.55, 0.52, 0.42), 2, 0.9, 0.3)
        plane((0, 200, -0.5), (900, 900), sandb)
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=200, y_subdivisions=200, size=900, location=(0, 300, 0)); sea = bpy.context.object
        for v in sea.data.vertices: x, y = v.co.x, v.co.y + 300; v.co.z = 0.05 * math.sin(x * 2.1 + y * 0.7) + 0.04 * math.cos(y * 1.7 - x * 0.4)
        sea.data.materials.append(water)
        wav = m_water('waveFace', (0.1, 0.3, 0.38), 0.15); foam = m_noise('foam', (0.85, 0.9, 0.92), (1.0, 1.0, 1.0), 6, 0.6, 0.4)
        verts, faces, NX, NZ = [], [], 120, 30
        for i in range(NX + 1):
            x = -500 + i * 1000 / NX
            for j in range(NZ + 1):
                u = j / NZ; h = 140 * math.sin(u * math.pi / 2) ** 1.4; y = 420 - 60 * u ** 3 + 18 * math.sin(x * 0.02)
                verts.append((x, y, h * (1 - 0.1 * math.cos(x * 0.013))))
        for i in range(NX):
            for j in range(NZ): a = i * (NZ + 1) + j; faces.append((a, a + NZ + 1, a + NZ + 2, a + 1))
        mesh_from(verts, faces, wav, 'wave')
        for k in range(60): x = -480 + k * 16 + rnd.uniform(-6, 6); ball((x, 362 + 18 * math.sin(x * 0.02), 132 * (1 - 0.1 * math.cos(x * 0.013))), rnd.uniform(8, 14), foam, 2, (1.4, 1, 0.6))
        lander(9, 26, 0.0, 1.25, m_plain('landerW', (0.88, 0.88, 0.85), 0.35), dark, m_emis('landerG', (1.0, 0.75, 0.35), 4))
        ball((-120, 900, 330), 70, m_plain('gargB', (0.0, 0.0, 0.0), 1.0), 3); ringdisk((-120, 900, 330), 75, 150, m_radial('gargDiskM', (1.0, 0.95, 0.85), (0.9, 0.5, 0.2), 2.0), (math.radians(8), 0, 0.1)); ringdisk((-120, 904, 330), 71, 98, m_radial('gargLensM', (1.0, 0.95, 0.85), (0.9, 0.5, 0.2), 1.6), (math.radians(90), 0, 0))
        sunlight(35, 200, 3.0, (0.95, 0.95, 1.0)); sunlight(12, 30, 1.2, (1.0, 0.8, 0.6))
        cam(sc, (0.5, -6, 1.5), (2, 60, 8), lens=19, focus=6.0, fstop=4)
    elif preset == 'i_ice':                        # the frozen planet
        grad_world(sc, [(0.0, (0.55, 0.62, 0.7)), (0.5, (0.78, 0.84, 0.9)), (1.0, (0.35, 0.45, 0.62))], 1.0)
        ice = m_noise('iceG', (0.72, 0.8, 0.88), (0.9, 0.94, 0.98), 3, 0.35, 0.6); cliff = m_noise('iceC', (0.55, 0.66, 0.8), (0.82, 0.9, 0.96), 1.2, 0.3, 0.8)
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=140, y_subdivisions=140, size=500, location=(0, 220, 0)); gnd = bpy.context.object
        for v in gnd.data.vertices: x, y = v.co.x, v.co.y + 220; v.co.z = 0.3 * math.sin(x * 0.7) * math.cos(y * 0.5) + max(0, y - 60) * 0.05
        gnd.data.materials.append(ice)
        for k in range(26): x = -160 + k * 13 + rnd.uniform(-4, 4); cone((x, 140 + rnd.uniform(-20, 30), 0), rnd.uniform(10, 22), rnd.uniform(25, 70), cliff, 5, (0, 0, rnd.random()))
        for k in range(16): box((rnd.uniform(-120, 120), rnd.uniform(60, 200), rnd.uniform(30, 70)), (rnd.uniform(20, 50), rnd.uniform(10, 30), rnd.uniform(3, 8)), m_noise('fcloud%d' % (k % 3), (0.8, 0.85, 0.92), (0.95, 0.97, 1.0), 0.5, 0.4, 0.3), (rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), rnd.random()))
        for k in range(40): cone((rnd.uniform(-14, 14), rnd.uniform(4, 40), 0), rnd.uniform(0.3, 1.2), rnd.uniform(0.8, 3.5), cliff, 5, (rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), rnd.random()))
        hab = m_plain('habW', (0.9, 0.9, 0.88), 0.4)
        box((-9, 22, 1.4), (6, 4, 2.8), hab); ball((-5, 22, 0.4), 2.6, hab, 3, (1, 1, 0.8)); box((-9, 19.95, 1.6), (1.0, 0.1, 1.6), winW)
        for k in range(3): box((-11 + k * 2, 19.95, 2.2), (0.8, 0.08, 0.4), m_emis('habL%d' % k, (0.6, 0.9, 1.0), 3))
        cyl((-12, 22, 4), 0.08, 3, dark, v=8); ball((-12, 22, 5.6), 0.15, m_emis('beacon', (1.0, 0.2, 0.1), 10), 1)
        sunlight(14, 210, 4.0, (1.0, 0.85, 0.7)); sunlight(50, 30, 1.0, (0.6, 0.75, 1.0))
        cam(sc, (0.6, -6, 1.5), (-1, 50, 6), lens=19, focus=6.0, fstop=4)
    elif preset == 'i_garg':                       # the black hole
        grad_world(sc, [(0.0, (0.0, 0.0, 0.0)), (1.0, (0.01, 0.005, 0.02))], 1.0, stars=7.0)
        bh = m_plain('bh', (0.0, 0.0, 0.0), 1.0); bh.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.0
        C = Vector((0, 400, 30))
        ball(tuple(C), 60, bh, 4)
        ringdisk(tuple(C), 66, 200, m_radial('disk', (1.0, 0.96, 0.85), (0.85, 0.32, 0.06), 4.0), (math.radians(7), 0, math.radians(-6)))
        ringdisk(tuple(C + Vector((0, 6, 0))), 61, 86, m_radial('lens', (1.0, 0.95, 0.85), (0.9, 0.45, 0.12), 3.0), (math.radians(90), 0, 0))
        ringship((10, 40, -6), 3.2, m_plain('shipW2', (0.88, 0.88, 0.86), 0.4), dark, m_emis('shipG2', (1.0, 0.8, 0.4), 5), (math.radians(60), 0.2, -0.6))
        bpy.ops.object.light_add(type='POINT', location=tuple(C + Vector((0, -80, 0)))); L = bpy.context.object; L.data.energy = 4.0e6; L.data.color = (1.0, 0.75, 0.45); L.data.shadow_soft_size = 40
        cam(sc, (0, -10, 0), (0, 400, 26), lens=20, focus=40, fstop=11)
    elif preset == 'i_tess':                       # inside a lattice of bookshelf rooms with glowing strings
        grad_world(sc, [(0.0, (0.02, 0.02, 0.06)), (1.0, (0.06, 0.04, 0.12))], 1.0)
        gold = m_emis('string', (1.0, 0.75, 0.3), 9); gold2 = m_emis('string2', (1.0, 0.85, 0.5), 5)
        S_ = 6.0
        for i in range(-3, 4):
            for j in range(0, 6):
                for k in range(-2, 3):
                    c = Vector((i * S_, j * S_, k * S_))
                    if c.length > 34: continue
                    bookshelf(c.x - 1.3, c.y + 1.2, c.z - 1.0, 2.6, 1.8, 0.3, wood, 4, -1, 7 + i * 31 + j * 7 + k)
                    box((c.x, c.y + 1.35, c.z - 1.05), (3.4, 0.6, 0.08), woodL)
        for i in range(-3, 4):
            for k in range(-2, 3): cyl((i * S_ + 2.2, 15, k * S_ + 1.8), 0.018, 80, gold, (math.pi / 2, 0, 0), 6)
        for j in range(0, 6):
            for k in range(-2, 3): cyl((0, j * S_ - 0.6, k * S_ + 2.4), 0.014, 60, gold2, (0, math.pi / 2, 0), 6)
        for j in range(0, 6):
            for i in range(-3, 4): cyl((i * S_ - 2.4, j * S_ - 0.3, 0), 0.012, 40, gold2, (0, 0, 0), 6)
        point((0, 6, 1), 600, (1.0, 0.8, 0.5), 1.0); point((-6, 18, 4), 900, (1.0, 0.75, 0.4), 2.0); point((8, 14, -4), 700, (0.6, 0.7, 1.0), 2.0)
        cam(sc, (0.4, -3.2, 0.4), (-0.4, 14, 0.2), lens=17, focus=4.5, fstop=4)
    elif preset == 'i_hospital':                   # a bright station hospital room
        grad_world(sc, [(0.0, (0.55, 0.75, 0.55)), (1.0, (0.85, 0.92, 1.0))], 1.0)
        wallH = m_brick('wallH', (0.9, 0.92, 0.93), (0.87, 0.89, 0.9), (0.8, 0.82, 0.84), 1.0, 1.2, 0.6); floorH = m_brick('floorH', (0.72, 0.76, 0.78), (0.68, 0.72, 0.74), (0.55, 0.58, 0.6), 1.6, 0.5, 0.5)
        box((0, 2, -0.05), (7, 9, 0.1), floorH); box((-3.5, 2, 1.6), (0.1, 9, 3.2), wallH); box((0, 2, 3.25), (7, 9, 0.1), wallH)
        box((0, 5.5, 0.45), (7, 0.1, 0.9), wallH); box((0, 5.5, 2.95), (7, 0.1, 0.5), wallH); box((-2.9, 5.5, 1.8), (1.2, 0.1, 1.8), wallH); box((2.9, 5.5, 1.8), (1.2, 0.1, 1.8), wallH)
        for x in (-2.3, 0.0, 2.3): box((x, 5.48, 1.8), (0.08, 0.14, 1.8), m_plain('mullion', (0.8, 0.82, 0.84), 0.4))
        bedM = m_plain('bedMetal', (0.78, 0.8, 0.84), 0.3, 0.5); sheet = m_noise('sheet', (0.9, 0.93, 0.97), (0.8, 0.86, 0.94), 6, 0.8, 0.2); blanket = m_brick('blanketH', (0.55, 0.72, 0.9), (0.75, 0.86, 0.96), (0.9, 0.94, 0.98), 2.0, 0.5, 0.5)
        box((-0.6, 2.8, 0.45), (2.4, 1.2, 0.18), bedM); box((-0.6, 2.8, 0.62), (2.3, 1.1, 0.16), sheet); box((0.1, 2.8, 0.74), (1.3, 1.14, 0.12), blanket)
        box((-1.85, 2.8, 0.9), (0.06, 1.2, 0.9), bedM); box((0.65, 2.8, 0.6), (0.06, 1.2, 0.5), bedM)
        for sx in (-1, 1):
            for sy in (-1, 1): cyl((-0.6 + sx * 1.1, 2.8 + sy * 0.5, 0.18), 0.03, 0.36, bedM, v=8)
        ball((-1.5, 2.8, 0.8), 0.24, m_plain('pillowH', (0.97, 0.97, 0.98), 0.8), 2, (0.8, 1.8, 0.5))
        box((1.7, 3.0, 0.4), (0.6, 0.6, 0.8), m_plain('nightst', (0.6, 0.62, 0.66), 0.5)); cyl((1.7, 3.0, 0.95), 0.1, 0.3, glass, v=12)
        for k in range(5): ball((1.7 + rnd.uniform(-0.12, 0.12), 3.0 + rnd.uniform(-0.12, 0.12), 1.15 + rnd.uniform(0, 0.12)), 0.07, m_plain('flower%d' % k, [(0.95, 0.3, 0.4), (1.0, 0.8, 0.2), (0.95, 0.5, 0.7)][k % 3], 0.6), 1)
        box((-2.6, 2.0, 1.2), (0.5, 0.4, 0.4), m_plain('mon', (0.3, 0.32, 0.36), 0.4)); box((-2.36, 2.0, 1.2), (0.02, 0.32, 0.28), m_emis('monS', (0.3, 1.0, 0.6), 2))
        cyl((-2.6, 2.0, 0.5), 0.03, 1.0, bedM, v=8)
        # the station world through the window: the ground curving up
        R = 60.0; g_ = m_noise('stGrass', (0.25, 0.52, 0.2), (0.38, 0.66, 0.28), 0.5, 0.9, 0.0)
        verts, faces, NA, NL = [], [], 72, 30
        for i in range(NA + 1):
            a = -math.pi / 2 + (i / NA - 0.5) * math.radians(200)
            for j in range(NL + 1): verts.append((R * math.cos(a), -40 + j * 12, R + R * math.sin(a) - 1.0))
        for i in range(NA):
            for j in range(NL): q = i * (NL + 1) + j; faces.append((q, q + NL + 1, q + NL + 2, q + 1))
        mesh_from(verts, faces, g_, 'curve')
        walls_ = [m_plain('hw%d' % i, c, 0.7) for i, c in enumerate([(0.95, 0.9, 0.8), (0.85, 0.75, 0.6), (0.7, 0.8, 0.9)])]; roofs = [m_plain('hr%d' % i, c, 0.7) for i, c in enumerate([(0.6, 0.2, 0.15), (0.25, 0.3, 0.45)])]
        for k in range(70):
            a = -math.pi / 2 + rnd.uniform(-1.6, 1.6); y = rnd.uniform(15, 300)
            if abs(a + math.pi / 2) < 0.12 and y < 40: continue
            p_ = Vector((R * math.cos(a) * 0.985, y, R + R * math.sin(a) * 0.985 - 1.0)); up = Vector((-math.cos(a), 0, -math.sin(a)))
            o = box(tuple(p_ + up * 1.5), (5, 6, 3), rnd.choice(walls_)); o.rotation_euler = (0, -(a + math.pi / 2), 0)
            o2 = box(tuple(p_ + up * 3.4), (5.6, 6.6, 0.8), rnd.choice(roofs)); o2.rotation_euler = (0, -(a + math.pi / 2), 0)
        cyl((0, 120, R - 1), 1.2, 400, m_emis('sunline', (1.0, 0.95, 0.85), 6), (math.pi / 2, 0, 0), 16)
        area((0, 4.5, 2.6), 160, 4.0, (1.0, 0.92, 0.82), (math.radians(-80), 0, 0)); area((0, 1, 3.1), 60, 3.0, (1.0, 0.9, 0.8)); sunlight(30, 160, 1.5, (1.0, 0.9, 0.78)); sc.view_settings.exposure = -0.2
        cam(sc, (1.6, -2.6, 1.45), (-0.6, 5.0, 1.15), lens=18, focus=4.5, fstop=4)
    elif preset == 'i_station':                    # inside the spinning cylinder: houses and fields curving overhead
        grad_world(sc, [(0.0, (0.7, 0.8, 0.95)), (1.0, (0.85, 0.9, 1.0))], 1.0)
        R = 60.0; grass = m_noise('cylG', (0.25, 0.55, 0.2), (0.4, 0.7, 0.3), 0.3, 0.9, 0.1); road = m_noise('road', (0.3, 0.3, 0.32), (0.4, 0.4, 0.42), 2, 0.8, 0.1)
        verts, faces, NA, NL = [], [], 120, 50
        for i in range(NA):
            a = math.tau * i / NA
            for j in range(NL + 1): verts.append((R * math.sin(a), -20 + j * 10, R - R * math.cos(a)))
        for i in range(NA):
            for j in range(NL): q = i * (NL + 1) + j; q2 = ((i + 1) % NA) * (NL + 1) + j; faces.append((q, q2, q2 + 1, q + 1))
        mesh_from(verts, faces, grass, 'cyl')
        walls_ = [m_plain('sw%d' % i, c, 0.7) for i, c in enumerate([(0.95, 0.9, 0.8), (0.85, 0.75, 0.6), (0.7, 0.8, 0.9), (0.95, 0.85, 0.6)])]; roofs = [m_plain('sr%d' % i, c, 0.7) for i, c in enumerate([(0.6, 0.2, 0.15), (0.25, 0.3, 0.45), (0.35, 0.25, 0.2)])]
        trunk = m_plain('trunkS', (0.3, 0.2, 0.12), 0.9); leafS = m_plain('leafS', (0.18, 0.45, 0.15), 0.8)
        for k in range(260):
            a = rnd.uniform(0, math.tau); y = rnd.uniform(-10, 480)
            if abs(math.sin(a / 2)) < 0.07 and y < 30: continue
            n = Vector((-math.sin(a), 0, math.cos(a))); p_ = Vector((R * math.sin(a), y, R - R * math.cos(a))) * 1.0
            if rnd.random() < 0.65:
                o = box(tuple(p_ + n * 1.5), (5, 6, 3), rnd.choice(walls_)); o.rotation_euler = (0, -a, 0)
                o2 = box(tuple(p_ + n * 3.3), (5.6, 6.6, 0.7), rnd.choice(roofs)); o2.rotation_euler = (0, -a, 0)
            else:
                o = cyl(tuple(p_ + n * 1.2), 0.25, 2.4, trunk, (0, -a, 0), 6); o3 = ball(tuple(p_ + n * 3.2), 1.8, leafS, 2)
        for a in (0.0, math.pi / 2, math.pi, 3 * math.pi / 2):
            for j in range(48): o = box((R * math.sin(a) * 0.999, -15 + j * 10, R - R * math.cos(a) * 0.999), (4, 10, 0.1), road); o.rotation_euler = (0, -a, 0)
        cyl((0, 220, R), 1.0, 520, m_emis('axis', (1.0, 0.96, 0.85), 10), (math.pi / 2, 0, 0), 16)
        sunlight(80, 0, 2.0, (1.0, 0.96, 0.9)); point((0, 40, R), 40000, (1.0, 0.95, 0.85), 3); point((0, 160, R), 60000, (1.0, 0.95, 0.85), 3)
        cam(sc, (0, -14, 1.6), (0, 60, 18), lens=16, focus=8.0, fstop=5.6)
    glow(sc)
    return True
