"""BRICKHOLLOW (the cheese town). A blocky block-game town story, rendered in Blender (Cycles) as one shot list with hard
cuts, 60 fps, timed to the user's voiceover (work/words.json). Original designs only: blocky avatars (classic 5-stud
build: 1-stud head, 2x2 torso, 1x2 limbs) with face decals that change with each emotion (tools/blocky_faces.py),
plastic studded baseplate, chunky houses, Old Whiskers the giant blocky rat. No logos or official avatars.
Physics: Old Whiskers' tail is a rope that follows the body and drags on the ground; the bell is a damped pendulum kicked
on each ring; house 7 is ~300 blocks pulled into the rat's mouth by a suction force; cheese plates hop on each footstep.
Run: $BLENDER -b --factory-startup -P tools/cheese_oneshot.py -- <out_dir> --words <words.json> --faces <dir>
     [--scale 0.5] [--spp 8] [--start 0] [--end N] [--list f1,f2,...]"""
import bpy, bmesh, math, json, os, sys, random, re
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import toon_people as TP

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None, typ=str): return typ(argv[argv.index(k) + 1]) if k in argv else d
OUT = argv[0] if argv else 'oneshot'; os.makedirs(OUT, exist_ok=True)
WORDS = json.load(open(arg('--words')))['words']; FACES = arg('--faces')
SCALE, SPP = arg('--scale', 0.5, float), arg('--spp', 8, int)
FPS = 60; DUR = WORDS[-1]['end'] + 1.25; NF = int(DUR * FPS)
START, END = arg('--start', 0, int), min(arg('--end', NF - 1, int), NF - 1)
def F(t): return int(round(t * FPS))
rnd = random.Random(7)

# ---------------- beats from the voiceover ----------------
norm = lambda w: re.sub(r"[^a-z0-9]", '', w.lower())
CUES = [('everyone', 'everyone'), ('cheese1', 'cheese'), ('every1', 'every'), ('you1', 'you'), ('your', 'your'), ('hands', 'hands'), ('cheddar', 'cheddar'),
        ('whispers', 'whispers'), ('before', 'before'), ('never', 'never'), ('forget', 'forget'), ('at', 'at'), ('nine', 'nine'), ('bell1', 'bell'), ('rings1', 'rings'),
        ('every2', 'every'), ('locks', 'locks'), ('every3', 'every'), ('light', 'light'), ('out1', 'out'), ('then', 'then'), ('street', 'street'), ('shake', 'shake'),
        ('squeak1', 'squeak'), ('squeak2', 'squeak'), ('through', 'through'), ('blinds', 'blinds'), ('see', 'see'), ('old1', 'old'), ('whiskers1', 'whiskers'),
        ('taller', 'taller'), ('tail', 'tail'), ('main', 'main'), ('it', 'it'), ('stops', 'stops'), ('sniffs1', 'sniffs'), ('takes', 'takes'), ('cheese2', 'cheese'),
        ('moves', 'moves'), ('until', 'until'), ('seven', 'seven'), ('their', 'their'), ('plate', 'plate'), ('empty', 'empty'), ('old2', 'old'), ('sniffs2', 'sniffs'),
        ('door2', 'door'), ('whole', 'whole'), ('gone', 'gone'), ('morning', 'morning'), ('hole', 'hole'), ('nobody', 'nobody'), ('that', 'that'), ('put', 'put'),
        ('cheese3', 'cheese'), ('early', 'early'), ('lock', 'lock'), ('turn', 'turn'), ('lights', 'lights'), ('the_b', 'the'), ('bell2', 'bell'), ('rings2', 'rings'),
        ('and_k', 'and'), ('kitchen', 'kitchen'), ('behind', 'behind'), ('hear', 'hear'), ('chewing', 'chewing')]
b = {}; wi = 0
for key, cue in CUES:
    j = wi
    while norm(WORDS[j]['word']) != cue: j += 1
    b[key] = round(WORDS[j]['start'], 3); wi = j + 1
b['in_m'] = b['morning'] - 0.72                      # "In the morning" (the aligner put "In" early)
B = dict(b)

# ---------------- shot list: (start, name) — hard cuts, no camera travel between shots ----------------
SHOTS = [(0.0, 'sign'), (b['cheese1'] - 0.08, 'place'), (b['every1'] - 0.1, 'row'), (b['you1'] - 0.12, 'arrive'), (b['your'] - 0.1, 'give'),
         (b['whispers'] - 0.1, 'whisper'), (b['never'] - 0.1, 'never'), (b['at'] - 0.1, 'tower'), (b['every2'] - 0.08, 'doors'), (b['every3'] - 0.08, 'lights'),
         (b['then'] - 0.1, 'plate'), (b['squeak1'] - 0.1, 'far'), (b['through'] - 0.1, 'blinds'), (b['old1'] - 0.08, 'reveal'), (b['tail'] - 0.08, 'tail'),
         (b['it'] - 0.08, 'stop'), (b['sniffs1'] - 0.1, 'sniff'), (b['until'] - 0.1, 'seven'), (b['their'] - 0.1, 'empty'), (b['old2'] - 0.1, 'sniff7'),
         (b['whole'] - 0.35, 'gone'), (b['in_m'] - 0.05, 'morning'), (b['nobody'] - 0.1, 'nobody'), (b['that'] - 0.1, 'putout'), (b['lock'] - 0.12, 'lockdoor'),
         (b['turn'] - 0.1, 'switch'), (b['the_b'] - 0.08, 'face'), (b['behind'] - 0.12, 'eyes'), (b['chewing'] - 0.05, 'chew')]
def shot_at(t):
    k = 0
    for i, (s, n) in enumerate(SHOTS):
        if t >= s: k = i
    return k, SHOTS[k][1], SHOTS[k][0], (SHOTS[k + 1][0] if k + 1 < len(SHOTS) else DUR)
def tod(name):                                       # time of day per shot
    if name in ('sign', 'place', 'row'): return 'sunset'
    if name in ('arrive', 'give', 'whisper', 'never'): return 'dusk'
    if name in ('morning', 'nobody'): return 'day'
    if name in ('putout',): return 'dusk'
    return 'night'

# ================================================================== SCENE ==========================================
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transparent_max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = int(1080 * SCALE), int(1920 * SCALE)
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = 0.35
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92; sc.render.fps = FPS
sc.render.use_motion_blur = False
sc.frame_start, sc.frame_end = 0, NF - 1

def hexc(h): h = h.lstrip('#'); return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))
MATS = {}
def plastic(h, rough=0.38, emis=0.0, name=None):
    k = (h, rough, emis, name)
    if k in MATS: return MATS[k]
    m = bpy.data.materials.new(name or 'p' + h); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*hexc(h), 1); p.inputs['Roughness'].default_value = rough; p.inputs['Specular IOR Level'].default_value = 0.55
    if emis: p.inputs['Emission Color'].default_value = (*hexc(h), 1); p.inputs['Emission Strength'].default_value = emis
    MATS[k] = m; return m
def emis_mat(h, s, name):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*hexc(h), 1); p.inputs['Emission Color'].default_value = (*hexc(h), 1); p.inputs['Emission Strength'].default_value = s; return m

# studs: a 64 px height map tiled over the baseplate (bump only)
def stud_image():
    n = 64; yy, xx = np.mgrid[0:n, 0:n]; r = np.hypot(xx - n / 2 + 0.5, yy - n / 2 + 0.5) / (n / 2)
    h = np.clip((0.62 - r) * 12, 0, 1) * 0.8 + np.clip((0.62 - r) * 3, 0, 1) * 0.2
    im = bpy.data.images.new('stud', n, n); px = np.ones((n, n, 4), np.float32); px[..., 0] = px[..., 1] = px[..., 2] = h; im.pixels.foreach_set(px.ravel()); im.pack(); return im
STUD = stud_image()
def studded(h, scale=0.5, rough=0.4, name=None):
    m = plastic(h, rough, name=name or 'stud' + h); nt = m.node_tree; p = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = STUD; ti.interpolation = 'Cubic'
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.45; bm.inputs['Distance'].default_value = 0.08
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], ti.inputs['Vector']); nt.links.new(ti.outputs['Color'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], p.inputs['Normal'])
    return m

# ---------------- primitives (shared meshes) ----------------
_MESH = {}
def _mesh(kind):
    if kind in _MESH: return _MESH[kind]
    if kind == 'cube': bpy.ops.mesh.primitive_cube_add(size=1)
    elif kind == 'rcube':
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; md = o.modifiers.new('bv', 'BEVEL'); md.width = 0.06; md.segments = 3; md.limit_method = 'NONE'
        bpy.ops.object.modifier_apply(modifier='bv')
    elif kind.startswith('cyl'): bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=1, vertices=int(kind[3:]))
    elif kind.startswith('cone'): bpy.ops.mesh.primitive_cone_add(radius1=1, radius2=0.0, depth=1, vertices=int(kind[4:]))
    elif kind.startswith('ico'): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=int(kind[3:]), radius=1)
    o = bpy.context.object; me = o.data; bpy.data.objects.remove(o)
    if kind.startswith(('cyl', 'ico', 'rcube')):
        for pl in me.polygons: pl.use_smooth = True
    _MESH[kind] = me; return me
def obj(kind, loc, size, m, rot=(0, 0, 0), parent=None, name=None):
    o = bpy.data.objects.new(name or kind, _mesh(kind)); sc.collection.objects.link(o)
    o.location = loc; o.scale = size; o.rotation_euler = rot
    if len(o.material_slots) == 0: o.data.materials.append(None)
    o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = m
    if parent: o.parent = parent
    return o
def box(loc, size, m, rot=(0, 0, 0), parent=None, r=False): return obj('rcube' if r else 'cube', loc, size, m, rot, parent)
def cyl(loc, rad, d, m, rot=(0, 0, 0), v=24, parent=None): return obj('cyl%d' % v, loc, (rad, rad, d), m, rot, parent)
def ball(loc, rad, m, parent=None, sc_=(1, 1, 1)): return obj('ico3', loc, (rad * sc_[0], rad * sc_[1], rad * sc_[2]), m, (0, 0, 0), parent)
def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc
    if parent: e.parent = parent
    return e
def text(body, loc, size, m, rot=(math.pi / 2, 0, 0), extrude=0.12, parent=None):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    o = bpy.data.objects.new('txt', cu); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; o.data.materials.append(m)
    if parent: o.parent = parent
    return o
def wedge(loc, s, m, yaw=0.0, parent=None):          # a cheese wedge: a triangular prism
    me = bpy.data.meshes.new('wedge'); bm_ = bmesh.new()
    P = [(-1, -0.6), (1, -0.6), (-1, 0.75)]; vs = [bm_.verts.new((x * s, y * s, z)) for z in (0, 0.9 * s) for x, y in P]
    bm_.faces.new(vs[0:3][::-1]); bm_.faces.new(vs[3:6])
    for i in range(3): j = (i + 1) % 3; bm_.faces.new((vs[i], vs[j], vs[j + 3], vs[i + 3]))
    bm_.to_mesh(me); bm_.free(); o = bpy.data.objects.new('cheese', me); sc.collection.objects.link(o); o.data.materials.append(m)
    o.location = loc; o.rotation_euler = (0, 0, yaw)
    if parent: o.parent = parent
    hole = plastic('#d49a10', 0.6)
    for (hx, hy, hz, hr) in [(0.2, -0.61, 0.45, 0.17), (-0.45, -0.61, 0.25, 0.12), (0.6, -0.61, 0.55, 0.1), (-0.3, -0.61, 0.62, 0.09)]:
        cyl((hx * s, hy * s, hz * s), hr * s, 0.05 * s, hole, (math.pi / 2, 0, 0), 12, o)
    return o

# ================================================================== THE TOWN ======================================
C = dict(grass='#4fbf3a', road='#3b3f48', walk='#c9cdd6', curb='#f4f4f4', dash='#ffd21e', trim='#ffffff', dark='#1d1c22', wood='#8a5a35',
         cheese='#ffc61a', plate='#f7f7fa', lampPost='#30323a', glass='#a8d8ff')
ground = box((0, 120, -0.5), (900, 900, 1.0), studded(C['grass'], 0.5, name='grass'))
box((0, 120, 0.02), (24, 420, 0.06), plastic(C['road'], 0.7))
for k in range(40): box((0, -70 + k * 10, 0.07), (0.5, 4, 0.02), emis_mat(C['dash'], 0.4, 'dash'))
for sx in (-1, 1):
    box((sx * 15, 120, 0.18), (6, 420, 0.36), studded(C['walk'], 0.5, name='walk')); box((sx * 12.15, 120, 0.2), (0.3, 420, 0.42), plastic(C['curb']))

HOUSE_COL = [('#ff5a4f', '#7a1f1a'), ('#3d8bff', '#16336e'), ('#ffcf33', '#a3521a'), ('#5ccf4a', '#245e1d'), ('#ff8f3d', '#7a3a12'), ('#b066ff', '#4a1d7a'),
             ('#ff6fb0', '#7a1f4f'), ('#2ed1c4', '#0f5a55'), ('#ffd84a', '#3a4a8a'), ('#7ad1ff', '#20507a'), ('#ff7a5c', '#3a3a44'), ('#9be36b', '#5a2e1a')]
YS = [20 + 34 * k for k in range(6)]
HOUSES = {}           # number -> dict(side, y, door (obj), win_mat, plate, cheese, ...)
win_mats = []
def roof(cx, cy, w, d, h, z0, m, side):             # a pitched roof (ridge along y)
    me = bpy.data.meshes.new('roof'); bm_ = bmesh.new(); hw = d / 2 + 1.2; hl = w / 2 + 1.0
    V = [(-hw, -hl, 0), (hw, -hl, 0), (0, -hl, h), (-hw, hl, 0), (hw, hl, 0), (0, hl, h)]; vs = [bm_.verts.new(v) for v in V]
    for f in [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)]: bm_.faces.new([vs[i] for i in f])
    bm_.to_mesh(me); bm_.free(); o = bpy.data.objects.new('roof', me); sc.collection.objects.link(o); o.location = (cx, cy, z0); o.data.materials.append(m); return o
def house(num, side, y, solid=True):
    wall_h, roof_h, W, D = 13.0, 7.0, 20.0, 22.0
    cx = side * (23 + D / 2); fx = side * 23                     # front face at x = +-23, facing the street
    col, rcol = HOUSE_COL[(num - 1) % 12]; wall = plastic(col, 0.42); rm = studded(rcol, 0.5, name='roof%d' % num); trim = plastic(C['trim'], 0.35)
    wm = emis_mat('#ffc36a', 4.0, 'win%d' % num); wm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*hexc('#fff0c8'), 1); win_mats.append(wm)
    H = dict(side=side, y=y, fx=fx, win=wm, parts=[])
    if solid: H['parts'].append(box((cx, y, wall_h / 2), (D, W, wall_h), wall))
    H['parts'].append(roof(cx, y, W, D, roof_h, wall_h, rm, side))
    H['parts'].append(box((cx - side * 6, y + 5, wall_h + roof_h * 0.65 + 1.5), (2.2, 2.2, 5), plastic('#9a9aa6', 0.5)))       # chimney
    for dy in ((-6.2, 6.2) if num != 6 else ()):                # windows with white frames
        H['parts'] += [box((fx - side * 0.05, y + dy, 7.2), (0.2, 4.6, 4.2), wm), box((fx - side * 0.12, y + dy, 7.2), (0.16, 5.2, 0.35), trim),
                       box((fx - side * 0.12, y + dy, 7.2), (0.16, 0.35, 4.8), trim), box((fx - side * 0.3, y + dy, 4.95), (0.6, 5.6, 0.4), trim)]
    if num != 6: H['parts'].append(box((fx - side * 0.06, y, 4.0), (0.12, 5.2, 8.2), trim))     # door frame
    hinge = empty('hinge%d' % num, (fx - side * 0.15, y - 2.0, 0.0))
    door = box((0, 2.0, 3.8), (0.35, 4.0, 7.6), plastic('#8a5a35', 0.5), parent=hinge); box((-side * 0.25, 3.3, 3.8), (0.2, 0.5, 0.5), plastic('#ffd21e', 0.25), parent=hinge)
    H['door'] = hinge
    H['parts'].append(box((fx - side * 0.2, y + (6.0 if num == 6 else 0), 9.2), (0.2, 2.6, 1.8), plastic('#1d1c22', 0.4)))
    H['parts'].append(text(str(num), (fx - side * 0.36, y + (6.0 if num == 6 else 0), 9.15), 1.5, plastic('#ffffff', 0.3, 1.5), rot=(math.pi / 2, 0, -side * math.pi / 2), extrude=0.05))
    box((fx - side * 1.4, y, 0.35), (2.8, 6.0, 0.7), plastic('#b9bcc6', 0.6))        # doorstep
    pl = cyl((side * 19.6, y, 0.48), 1.35, 0.2, plastic(C['plate'], 0.25), v=32); H['plate'] = pl
    H['cheese'] = wedge((side * 19.6, y - 0.1, 0.6), 0.9, plastic(C['cheese'], 0.35, 0.35), yaw=rnd.uniform(-0.4, 0.4))
    for dy in (-12.5, 12.5): box((side * 25.0, y + dy, 1.2), (0.5, 0.5, 2.4), trim)                 # little fence posts
    box((side * 25.0, y, 2.0), (0.3, 25, 0.3), trim)
    HOUSES[num] = H; return H
for k, y in enumerate(YS):
    house(2 * k + 1, -1, y, solid=(2 * k + 1 != 7)); house(2 * k + 2, +1, y, solid=(2 * k + 2 != 6))

# ---- house 6 (the player's) is hollow: walls with a window (blinds) and a door, a living room and a kitchen
H6 = HOUSES[6]; y6 = H6['y']; wall6 = plastic(HOUSE_COL[5][0], 0.42); inner = plastic('#f3e3c3', 0.6); floor6 = plastic('#c58a52', 0.55)
x0, x1, yA, yB, hh = 23.0, 45.0, y6 - 10, y6 + 10, 13.0
box(((x0 + x1) / 2, y6, 0.15), (x1 - x0, 20, 0.3), floor6); box(((x0 + x1) / 2, y6, hh - 0.2), (x1 - x0, 20, 0.4), inner)
box((x1 - 0.3, y6, hh / 2), (0.6, 20, hh), wall6); box(((x0 + x1) / 2, yA + 0.3, hh / 2), (x1 - x0, 0.6, hh), wall6); box(((x0 + x1) / 2, yB - 0.3, hh / 2), (x1 - x0, 0.6, hh), wall6)
for (x_, y_, w_) in [(x1 - 0.65, y6, 20), ((x0 + x1) / 2, yA + 0.65, x1 - x0), ((x0 + x1) / 2, yB - 0.65, x1 - x0)]:
    box((x_, y_, hh / 2), (0.1 if w_ == 20 else w_, w_ if w_ == 20 else 0.1, hh), inner)
WIN6 = (y6 - 9.0, y6 - 2.0)                            # window opening (y range), sill 3.4 .. top 8.6; door at y6 + 4 .. y6 + 8
def wall_pieces():
    segs = [(yA, WIN6[0], 0, hh), (WIN6[0], WIN6[1], 0, 3.4), (WIN6[0], WIN6[1], 8.6, hh), (WIN6[1], y6 + 3.9, 0, hh), (y6 + 3.9, y6 + 8.1, 7.7, hh), (y6 + 8.1, yB, 0, hh)]
    for (a, c, z0, z1) in segs:
        box((x0 + 0.3, (a + c) / 2, (z0 + z1) / 2), (0.6, c - a, z1 - z0), wall6); box((x0 + 0.65, (a + c) / 2, (z0 + z1) / 2), (0.1, c - a, z1 - z0), inner)
wall_pieces()
BLINDS = [box((x0 + 0.9, (WIN6[0] + WIN6[1]) / 2, 3.6 + k * 0.42), (0.08, WIN6[1] - WIN6[0] - 0.2, 0.28), plastic('#f6f6f2', 0.5), rot=(math.radians(-25), 0, 0)) for k in range(12)]
H6['door'].location = (x0 + 0.2, y6 + 4.0, 0)       # the door sits in the opening
tr6 = plastic(C['trim'], 0.35); wy = (WIN6[0] + WIN6[1]) / 2
for (yy, zz, sy, sz) in [(wy, 3.3, WIN6[1] - WIN6[0] + 0.8, 0.4), (wy, 8.7, WIN6[1] - WIN6[0] + 0.8, 0.4), (WIN6[0] - 0.2, 6.0, 0.4, 5.6), (WIN6[1] + 0.2, 6.0, 0.4, 5.6)]: box((22.8, yy, zz), (0.3, sy, sz), tr6)
box((22.8, y6 + 6.0, 7.9), (0.3, 4.8, 0.4), tr6)
# living room + kitchen
box((38.5, y6 - 7.0, 1.4), (4.0, 7.5, 2.2), plastic('#4a6ad8', 0.7)); box((40.2, y6 - 7.0, 3.0), (1.0, 7.5, 2.6), plastic('#4a6ad8', 0.7))     # couch
box((33, y6 - 3, 0.32), (9, 7, 0.06), plastic('#d84a4a', 0.8))                                                                          # rug
cyl((26, y6 + 1, 2.6), 0.15, 5.2, plastic('#30323a')); LAMP_SHADE = cyl((26, y6 + 1, 5.6), 0.9, 1.2, emis_mat('#ffd9a0', 2.0, 'lampShade'), v=20)
COUNTER = box((43.0, y6 + 1.0, 2.0), (3.4, 14, 4.0), plastic('#e8e8ee', 0.4)); box((43.0, y6 + 1.0, 4.1), (3.6, 14.2, 0.3), plastic('#5a5f6e', 0.35))
box((43.2, y6 - 7.5, 5.0), (3.0, 3.6, 10), plastic('#f4f6fa', 0.3)); box((41.6, y6 - 6.0, 6.0), (0.2, 0.3, 2.0), plastic('#9aa0aa', 0.3))                 # fridge
for k in range(3): box((44.6, y6 - 2 + k * 3.0, 8.0), (0.6, 2.6, 2.4), plastic('#c88a50', 0.5))                                         # cabinets
box((28.5, yB - 0.75, 6.5), (0.6, 0.1, 1.0), plastic('#ffffff', 0.3)); SWITCH = box((28.5, yB - 0.82, 6.6), (0.18, 0.06, 0.4), plastic('#d0d0d0', 0.3))
box((34, yB - 0.72, 7.5), (4.2, 0.08, 3.0), plastic('#2a2a30')); box((34, yB - 0.76, 7.5), (3.8, 0.06, 2.6), plastic('#7ad1ff', 0.3, 0.8))                 # a picture
BOLT = box((x0 + 1.0, y6 + 7.4, 4.0), (0.3, 0.9, 0.3), plastic('#ffd21e', 0.25))
bpy.ops.object.light_add(type='POINT', location=(34, y6, 10.5)); ROOM = bpy.context.object; ROOM.data.energy = 0; ROOM.data.color = (1.0, 0.82, 0.6); ROOM.data.shadow_soft_size = 1.5
bpy.ops.object.light_add(type='AREA', location=(24.2, y6 - 5.5, 6.5), rotation=(0, math.radians(-75), 0)); WFILL = bpy.context.object; WFILL.data.energy = 0; WFILL.data.size = 4; WFILL.data.color = (0.55, 0.65, 1.0)
KCHEESE = wedge((41.5, y6 + 2.7, 4.25), 0.7, plastic(C['cheese'], 0.35, 0.3), yaw=0.6)

# ---- house 7 as ~300 blocks (it gets eaten)
H7 = HOUSES[7]; y7 = H7['y']; BRICKS = []
w7 = plastic(HOUSE_COL[6][0], 0.42); r7 = plastic(HOUSE_COL[6][1], 0.45)
cx7 = -(23 + 11)
for ix in range(11):
    for iz in range(7):
        for (bx, by) in [(-23 - 1 - ix * 2, y7 - 9), (-23 - 1 - ix * 2, y7 + 9)]: BRICKS.append(box((bx, by, 1 + iz * 1.86), (1.96, 1.96, 1.82), w7, r=True))
for iy in range(10):
    for iz in range(7):
        for bx in (-24.05, -44.1): BRICKS.append(box((bx, y7 - 9 + iy * 2, 1 + iz * 1.86), (1.96, 1.96, 1.82), w7, r=True))
for o in H7['parts']:
    if o.name == 'roof': o.hide_render = True
for iy in range(10):
    for k in range(6): BRICKS.append(box((-23 - 2 - k * 3.6, y7 - 9 + iy * 2, 13.5 + (k if k < 3 else 5 - k) * 2.2), (3.4, 1.96, 1.6), r7, r=True))
SEVEN_PARTS = [o for o in H7['parts'] if o.name != 'roof'] + [H7['door']] + list(H7['door'].children)
# the hole left behind (seen from the morning on)
HOLE = [box((cx7, y7, 0.05), (21, 19, 0.12), plastic('#120d0a', 0.95))]
for k in range(40):
    a = k / 40 * math.tau; HOLE.append(box((cx7 + 11.5 * math.cos(a) * 1.0, y7 + 10.2 * math.sin(a), 0.3), (rnd.uniform(1.2, 2.4), rnd.uniform(1.2, 2.4), rnd.uniform(0.4, 1.0)), plastic('#7a5232', 0.8), rot=(0, 0, rnd.random())))
for k in range(4): HOLE.append(obj('cone12', (cx7 + 12.5, y7 - 8 + k * 5.3, 1.0), (0.7, 0.7, 2.0), plastic('#ff7a1a', 0.4)))
HOLE_ROOT = empty('holeRoot'); [setattr(o, 'parent', HOLE_ROOT) for o in HOLE]

# ---- street lamps, trees, the sign, the bell tower, the moon
lamp_mat = emis_mat('#ffd27a', 8.0, 'lampGlow'); LAMPS = []
for k in range(7):
    for sx in (-1, 1):
        y = 3 + k * 34; cyl((sx * 13.2, y, 4.5), 0.3, 9, plastic(C['lampPost'], 0.4)); box((sx * 12.4, y, 9.0), (1.8, 0.4, 0.4), plastic(C['lampPost'], 0.4))
        box((sx * 11.6, y, 8.6), (1.4, 1.4, 0.9), lamp_mat)
        bpy.ops.object.light_add(type='POINT', location=(sx * 11.6, y, 7.6)); L = bpy.context.object; L.data.energy = 900; L.data.color = (1.0, 0.78, 0.45); L.data.shadow_soft_size = 0.8; LAMPS.append(L)
for k in range(30):
    side = rnd.choice((-1, 1)); x = side * rnd.uniform(52, 90); y = rnd.uniform(-40, 260)
    box((x, y, 3), (1.6, 1.6, 6), plastic('#7a4a26', 0.6)); box((x, y, 8.5), (7, 7, 6), plastic(rnd.choice(['#3fae3a', '#58c94a', '#2e9a3a']), 0.5), r=True)
arch = plastic('#ff4a3d', 0.4)
for sx in (-1, 1): box((sx * 14, -14, 7), (1.6, 1.6, 14), arch)
box((0, -14, 14.6), (30.5, 1.8, 3.4), arch); text('BRICKHOLLOW', (0, -15.0, 14.6), 2.4, plastic('#ffd21e', 0.3, 1.2), rot=(math.pi / 2, 0, 0), extrude=0.25)
TW = (0.0, 250.0); tw = plastic('#c9b28a', 0.6)
box((TW[0], TW[1], 22), (12, 12, 44), studded('#c9b28a', 0.5, name='tower')); box((TW[0], TW[1], 47), (13.5, 13.5, 1.0), plastic('#7a3a2a'))
for sx in (-1, 1):
    for sy in (-1, 1): box((TW[0] + sx * 5.5, TW[1] + sy * 5.5, 51.5), (1.6, 1.6, 8), tw)
box((TW[0], TW[1], 56), (13.5, 13.5, 1.2), plastic('#7a3a2a')); obj('cone4', (TW[0], TW[1], 61), (10, 10, 9), plastic('#d8453a', 0.4), (0, 0, math.pi / 4))
cyl((TW[0], TW[1] - 6.1, 36), 4.2, 0.3, plastic('#fffaf0', 0.3, 0.6), (math.pi / 2, 0, 0), 40)
cyl((TW[0], TW[1] - 6.05, 36), 4.5, 0.25, plastic('#3a2a1e', 0.4), (math.pi / 2, 0, 0), 40)
box((TW[0], TW[1] - 6.35, 37.6), (0.4, 0.15, 3.2), plastic('#1d1c22'))                    # minute hand: 12
box((TW[0] - 1.25, TW[1] - 6.38, 36), (2.5, 0.15, 0.5), plastic('#1d1c22'))                 # hour hand: 9
BELL = empty('bellPivot', (TW[0], TW[1], 55.0))
cone = obj('cyl32', (0, 0, -2.4), (1.6, 1.6, 2.6), plastic('#e8b23a', 0.25), parent=BELL); obj('cyl32', (0, 0, -4.2), (2.6, 2.6, 1.2), plastic('#e8b23a', 0.25), parent=BELL)
cone.data.materials  # keep reference
RINGS = [obj('cyl48', (TW[0], TW[1], 51), (1, 1, 0.05), emis_mat('#fff2b0', 4.0, 'ring%d' % k)) for k in range(2)]
for o in RINGS: o.hide_render = True
MOON = ball((-180, 420, 160), 22, emis_mat('#f4f1ff', 3.0, 'moon'))

# ================================================================== THE CAST =====================================
SKIN = dict(yellow='#ffd23a', light='#f1c79e', tan='#d79b6a', brown='#9a5e3a')
def face_mat(name):
    m = bpy.data.materials.get('face_' + name)
    if m: return m
    m = bpy.data.materials.new('face_' + name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(os.path.join(FACES, name + '.png')); ti.extension = 'CLIP'
    nt.links.new(ti.outputs['Color'], p.inputs['Base Color']); nt.links.new(ti.outputs['Alpha'], p.inputs['Alpha']); p.inputs['Roughness'].default_value = 0.5
    return m
def face_patch(parent, mat, r=0.605, h=1.0, arc=1.7):        # a curved decal that sits on the cylinder head
    me = bpy.data.meshes.new('face'); bm_ = bmesh.new(); uv = bm_.loops.layers.uv.new(); n = 12; rows = []
    for j in range(2):
        rows.append([bm_.verts.new((r * math.sin(-arc / 2 + arc * i / n), -r * math.cos(-arc / 2 + arc * i / n), -h / 2 + h * j)) for i in range(n + 1)])
    for i in range(n):
        f = bm_.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
        for lp, (u, v) in zip(f.loops, [(i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1)]): lp[uv].uv = (u, v)
    bm_.to_mesh(me); bm_.free(); o = bpy.data.objects.new('face', me); sc.collection.objects.link(o); o.data.materials.append(mat); o.parent = parent
    for p_ in me.polygons: p_.use_smooth = True
    return o
EMOS = ['smile', 'happy', 'blink', 'worried', 'scared', 'shocked', 'sad', 'whisper', 'talk', 'nervous', 'awkward', 'smug', 'angry']
class Avatar:
    def __init__(s, name, skin, shirt, pants, hat=None, hair=None, extra=None):
        s.name = name; s.root = empty(name); s.waist = empty(name + '.waist', (0, 0, 2.0), s.root)
        sk, sh, pa = plastic(SKIN.get(skin, skin), 0.42), plastic(shirt, 0.45), plastic(pants, 0.5)
        box((0, 0, 1.0), (2.0, 1.0, 2.0), sh, parent=s.waist, r=True)                                         # torso (2 x 1 x 2)
        s.neck = empty(name + '.neck', (0, 0, 2.0), s.waist)
        s.head = obj('cyl32', (0, 0, 0.62), (0.6, 0.6, 1.2), sk, parent=s.neck)                               # the cylinder head
        md = s.head.modifiers.new('bv', 'BEVEL'); md.width = 0.12; md.segments = 4; md.limit_method = 'ANGLE'
        s.headc = empty(name + '.hc', (0, 0, 0.62), s.neck)
        s.faces = {e: face_patch(s.headc, face_mat(e)) for e in EMOS}
        s.arm = {}; s.leg = {}
        for sx, k in ((-1, 'L'), (1, 'R')):
            p_ = empty(name + '.sh' + k, (sx * 1.5, 0, 1.75), s.waist); box((0, 0, -0.75), (0.98, 0.98, 2.0), sh if extra == 'sleeves' else sk, parent=p_, r=True)
            if extra != 'sleeves': box((0, 0, 0.0), (1.0, 1.0, 0.7), sh, parent=p_, r=True)                  # short sleeves
            s.arm[k] = p_
            q = empty(name + '.hip' + k, (sx * 0.5, 0, 2.0), s.root); box((0, 0, -1.0), (0.98, 0.98, 2.0), pa, parent=q, r=True); s.leg[k] = q
        if hat == 'cap':
            cyl((0, 0, 1.25), 0.66, 0.42, plastic('#e8352c', 0.4), parent=s.neck); box((0, -0.75, 1.1), (1.2, 0.9, 0.12), plastic('#e8352c', 0.4), parent=s.neck)
        if hair:
            hm = plastic(hair, 0.55); box((0, 0.05, 1.3), (1.32, 1.32, 0.34), hm, parent=s.neck, r=True); box((0, 0.42, 0.75), (1.3, 0.5, 1.1), hm, parent=s.neck, r=True)
        if extra == 'glasses':
            gm = plastic('#1d1c22', 0.3)
            for sx in (-1, 1): cyl((sx * 0.24, -0.66, 0.72), 0.17, 0.05, gm, (math.pi / 2, 0, 0), 16, s.neck)
        s.hold = empty(name + '.hold', (0, -0.05, -1.95), s.arm['R'])                                          # right hand
CAST = dict(you=Avatar('you', 'yellow', '#2f7fe0', '#1f2a55', hat='cap'),
            neighbor=Avatar('neighbor', 'light', '#8a5a35', '#5a5f6e', hair='#d8d8de', extra='glasses'),
            res1=Avatar('res1', 'brown', '#b066ff', '#2a2a30', hair='#1d1c22'),
            res2=Avatar('res2', 'tan', '#2ed1c4', '#3a3a44', hair='#6a3a1a', extra='sleeves'),
            res3=Avatar('res3', 'yellow', '#ff8f3d', '#2a4a8a'))
BOXP = box((0, 0, 0), (2.2, 1.6, 1.6), plastic('#c8955a', 0.7))
CHED = box((0, 0, 0), (1.6, 1.0, 0.8), plastic(C['cheese'], 0.35, 0.3))
PLATE_P = cyl((0, 0, 0), 1.35, 0.2, plastic(C['plate'], 0.25), v=32); CHEESE_P = wedge((0, 0, 0), 0.9, plastic(C['cheese'], 0.35, 0.35))

# ---- Old Whiskers: a giant blocky rat (front = -y), ~1.35x house height
RS = 1.35
RAT = empty('rat'); RAT.scale = (RS, RS, RS)
fur, fur2, pink = plastic('#8d93a3', 0.6), plastic('#b9bfcc', 0.6), plastic('#ff8fb0', 0.45)
RBODY = empty('rat.body', (0, 0, 0), RAT)
box((0, 0, 11), (10, 16, 9), fur, parent=RBODY, r=True); box((0, -1, 7.6), (7.5, 12, 2.4), fur2, parent=RBODY, r=True)
RHEAD = empty('rat.head', (0, -7.5, 13), RBODY)
box((0, -3.5, 0), (8, 8, 7), fur, parent=RHEAD, r=True); box((0, -9, -1.4), (5.4, 6, 4.2), fur, parent=RHEAD, r=True)
RNOSE = ball((0, -12.2, -0.6), 1.0, pink, parent=RHEAD)
for sx in (-1, 1):
    cyl((sx * 3.6, -2.0, 4.6), 2.8, 0.7, fur, (math.pi / 2, 0, 0), 24, RHEAD); cyl((sx * 3.6, -2.4, 4.6), 2.0, 0.3, pink, (math.pi / 2, 0, 0), 24, RHEAD)
    for k in range(3): cyl((sx * 4.4, -10.8, -1.0 + k * 0.5 - 0.5), 0.07, 5.0, plastic('#f4f4f4', 0.4), (0, math.pi / 2, sx * (0.25 - k * 0.25)), 6, RHEAD)
    box((sx * 0.55, -11.8, -3.6), (0.9, 0.4, 1.6), plastic('#fffbe8', 0.3), parent=RHEAD)
EYE_MAT = emis_mat('#ff1e1e', 30.0, 'ratEye')
REYES = [ball((sx * 2.5, -7.4, 1.6), 1.05, EYE_MAT, parent=RHEAD) for sx in (-1, 1)]
RLEGS = []
for (sx, sy) in [(-1, -5), (1, -5), (-1, 5.5), (1, 5.5)]:
    p_ = empty('rat.leg', (sx * 3.9, sy, 8.0), RAT); box((0, 0, -4.0), (2.6, 3.0, 8.0), fur, parent=p_, r=True); box((0, -0.8, -7.7), (2.8, 4.2, 0.8), pink, parent=p_, r=True); RLEGS.append(p_)
NT = 18; TAIL = [obj('cyl12', (0, 0, -300), (0.9 * RS * (1 - i / NT * 0.65), 0.9 * RS * (1 - i / NT * 0.65), 2.7 * RS), pink) for i in range(NT)]
# the small one in the kitchen at the end (same design, cat-sized), mostly in shadow
KRAT = empty('krat', (42.6, y6 + 5.6, 4.25)); KRAT.scale = (0.22, 0.22, 0.22); KRAT.rotation_euler = (0, 0, face_dir(-0.4, -1)) if False else (0, 0, math.atan2(-0.4, 1))
box((0, 0, 11), (10, 16, 9), fur, parent=KRAT, r=True); kh = empty('krat.head', (0, -7.5, 13), KRAT); box((0, -3.5, 0), (8, 8, 7), fur, parent=kh, r=True); box((0, -9, -1.4), (5.4, 6, 4.2), fur, parent=kh, r=True)
KEYE = emis_mat('#ff1e1e', 0.0, 'kratEye'); KEYES = [ball((sx * 2.5, -7.4, 1.6), 1.05, KEYE, parent=kh) for sx in (-1, 1)]
for sx in (-1, 1): cyl((sx * 3.6, -2.0, 4.6), 2.8, 0.7, fur, (math.pi / 2, 0, 0), 24, kh)

# ================================================================== LIGHT + SKY ===================================
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['From Min'].default_value = -0.2; rm.inputs['From Max'].default_value = 1.0
nt.links.new(sep.outputs['Z'], rm.inputs['Value'])
def ramp(stops):
    r_ = nt.nodes.new('ShaderNodeValToRGB'); el = r_.color_ramp.elements; el[0].position, el[0].color = stops[0][0], (*hexc(stops[0][1]), 1); el[1].position, el[1].color = stops[-1][0], (*hexc(stops[-1][1]), 1)
    for p_, c_ in stops[1:-1]: e = el.new(p_); e.color = (*hexc(c_), 1)
    nt.links.new(rm.outputs['Result'], r_.inputs['Fac']); return r_
SKY = dict(sunset=ramp([(0.0, '#ff9a4a'), (0.25, '#ff6a7a'), (0.55, '#a05ad8'), (1.0, '#3a3ab0')]), dusk=ramp([(0.0, '#ff8a6a'), (0.3, '#9a5ac8'), (1.0, '#262a7a')]),
           night=ramp([(0.0, '#4a4ad8'), (0.35, '#3030b0'), (1.0, '#1a1a6a')]), day=ramp([(0.0, '#bfe8ff'), (0.5, '#6ec2ff'), (1.0, '#2f8ae8')]))
vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 300; nt.links.new(tc.outputs['Generated'], vo.inputs['Vector'])
sr = nt.nodes.new('ShaderNodeMapRange'); sr.inputs['From Min'].default_value = 0.0; sr.inputs['From Max'].default_value = 0.05; sr.inputs['To Min'].default_value = 4.0; sr.inputs['To Max'].default_value = 0.0; sr.clamp = True
nt.links.new(vo.outputs['Distance'], sr.inputs['Value'])
mix = [nt.nodes.new('ShaderNodeMix') for _ in range(4)]
for m_ in mix: m_.data_type = 'RGBA'
nt.links.new(SKY['sunset'].outputs['Color'], mix[0].inputs[6]); nt.links.new(SKY['dusk'].outputs['Color'], mix[0].inputs[7])
nt.links.new(mix[0].outputs[2], mix[1].inputs[6]); nt.links.new(SKY['night'].outputs['Color'], mix[1].inputs[7])
nt.links.new(mix[1].outputs[2], mix[2].inputs[6]); nt.links.new(SKY['day'].outputs['Color'], mix[2].inputs[7])
mix[3].blend_type = 'ADD'; nt.links.new(mix[2].outputs[2], mix[3].inputs[6]); nt.links.new(sr.outputs['Result'], mix[3].inputs[7])
nt.links.new(mix[3].outputs[2], bg.inputs['Color']); nt.links.new(bg.outputs[0], out.inputs['Surface'])
def sun(name, col, energy, elev, rot):
    bpy.ops.object.light_add(type='SUN'); s_ = bpy.context.object; s_.name = name; s_.data.energy = energy; s_.data.color = col; s_.data.angle = math.radians(2)
    s_.rotation_euler = (math.radians(90 - elev), 0, math.radians(rot)); return s_
SUN = sun('sun', (1.0, 0.62, 0.35), 4.0, 9, 210); MOONL = sun('moonlight', (0.6, 0.66, 1.0), 0.0, 32, 255)
TODS = dict(sunset=dict(m=(0, 0, 0), sun=4.2, scol=(1.0, 0.6, 0.35), selev=9, moon=0.0, bg=1.0, stars=0.0, lamps=0.0, win=0.0),
            dusk=dict(m=(1, 0, 0), sun=1.8, scol=(1.0, 0.5, 0.55), selev=3, moon=1.8, bg=1.1, stars=0.6, lamps=1.0, win=1.0),
            night=dict(m=(1, 1, 0), sun=0.0, scol=(1, 1, 1), selev=20, moon=4.2, bg=1.35, stars=1.0, lamps=1.0, win=1.0),
            day=dict(m=(1, 1, 1), sun=4.6, scol=(1.0, 0.95, 0.86), selev=38, moon=0.0, bg=1.0, stars=0.0, lamps=0.0, win=0.0))

# ================================================================== ANIMATION ====================================
def ss(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)
def lerp(a, c, u): return a + (c - a) * u
def L3(a, c, u): return tuple(lerp(a[i], c[i], u) for i in range(len(a)))
def face_dir(dx, dy): return math.atan2(dx, -dy)
HIDE = (0.0, -400.0, -200.0)

# per-character schedule: list of spans (t0, t1, fn(t) -> dict(pos, yaw, act, emo, ...))
def place_fn(pos, yaw, emo='smile', act='idle', **k):
    return lambda t: dict(pos=pos, yaw=yaw, act=act, emo=emo, **k)
SCHED = {n: [] for n in CAST}
s_ = lambda n, t0, t1, fn: SCHED[n].append((t0, t1, fn))
def walk_line(p0, p1, t0, t1, emo='smile', act='walk', after='idle', **k):
    yaw = face_dir(p1[0] - p0[0], p1[1] - p0[1])
    def fn(t):
        u = (t - t0) / max(0.01, t1 - t0)
        return dict(pos=L3(p0, p1, min(max(u, 0), 1)), yaw=yaw, act=act if 0 <= u < 1 else after, emo=emo, **k)
    return fn
sh = {n: (s, e) for (n, s, e) in [(SHOTS[i][1], SHOTS[i][0], SHOTS[i + 1][0] if i + 1 < len(SHOTS) else DUR) for i in range(len(SHOTS))]}
y3 = HOUSES[3]['y']; y5 = HOUSES[5]['y']; y4 = HOUSES[4]['y']
# shot "place": a resident (house 3) bends and sets a cheese plate on the doorstep
s_('res1', *sh['place'], lambda t: dict(pos=(-21.4, y3, 0.7), yaw=face_dir(1, 0), act='place' if t > b['cheese1'] + 0.1 else 'carry', emo='happy', prop=('plate', t < b['cheese1'] + 0.55)))
s_('res2', *sh['place'], walk_line((15.0, y3 - 6, 0.2), (15.0, y3 + 10, 0.2), sh['place'][0], sh['place'][1] + 0.6, emo='smile'))
# "row": townsfolk at their doors waving goodnight
s_('res1', *sh['row'], lambda t: dict(pos=(-21.2, y5 + 3.0, 0.7), yaw=face_dir(1, 0), act='wave', emo='happy'))
s_('res3', *sh['row'], lambda t: dict(pos=(-21.2, HOUSES[9]['y'] + 3.0, 0.7), yaw=face_dir(1, 0), act='wave', emo='smile'))
# "arrive": you walk up with a moving box
s_('you', *sh['arrive'], walk_line((14.5, y6 - 16, 0.36), (16.0, y6 - 4, 0.36), sh['arrive'][0], sh['arrive'][1] + 0.2, emo='happy', act='carrywalk', after='carry', prop=('box', True)))
# "give": the neighbor hands you a block of cheddar
GIVE_Y = y6 + 9.0
s_('you', *sh['give'], lambda t: dict(pos=(15.6, GIVE_Y - 2.6, 0.36), yaw=face_dir(-0.55, 1), act='give' if t > b['cheddar'] else 'idle', emo='smile' if t < b['cheddar'] else 'happy', prop=('ched', t > b['cheddar'] + 0.25)))
s_('neighbor', *sh['give'], lambda t: dict(pos=(15.6, GIVE_Y + 2.6, 0.36), yaw=face_dir(-0.55, -1), act='give' if t < b['cheddar'] + 0.35 else 'idle', emo='worried', prop=('ched', t <= b['cheddar'] + 0.25)))
s_('you', *sh['whisper'], lambda t: dict(pos=(15.6, GIVE_Y - 2.6, 0.36), yaw=face_dir(0, 1), act='carry', emo='smile', prop=('ched', True)))
s_('neighbor', *sh['whisper'], lambda t: dict(pos=(15.6, GIVE_Y + 2.2, 0.36), yaw=face_dir(-0.6, -1), act='whisper', emo='talk' if (b['before'] < t < b['bell1'] - 0.3 and math.sin(t * 22) > 0) else 'whisper', lean=14))
s_('you', *sh['never'], lambda t: dict(pos=(15.6, GIVE_Y - 2.6, 0.36), yaw=face_dir(0, 1), act='carry', emo='nervous', prop=('ched', True)))
s_('neighbor', *sh['never'], lambda t: dict(pos=(15.6, GIVE_Y + 2.2, 0.36), yaw=face_dir(-0.6, -1), act='whisper', emo='talk' if (t < b['at'] - 0.5 and math.sin(t * 22) > 0) else 'whisper', lean=14))
# inside your house at night
s_('you', *sh['blinds'], lambda t: dict(pos=(25.6, (WIN6[0] + WIN6[1]) / 2 + 0.6, 0.3), yaw=face_dir(-1, -0.15), act='peek', emo='scared' if t > b['see'] else 'worried'))
# the morning: nobody talks about it
s_('res2', *sh['morning'], walk_line((-15.0, y7 - 16, 0.36), (-15.0, y7 + 20, 0.36), sh['morning'][0], sh['nobody'][1], emo='awkward', act='walk', whistle=True))
s_('res3', *sh['nobody'], walk_line((-14.0, y7 + 18, 0.36), (-14.0, y7 - 12, 0.36), sh['nobody'][0] - 0.3, sh['nobody'][1] + 0.5, emo='awkward'))
s_('neighbor', *sh['nobody'], lambda t: dict(pos=(-17.0, y7 - 5.0, 0.36), yaw=face_dir(1, 0.3), act='idle', emo='awkward', look=0.6))
s_('you', *sh['nobody'], lambda t: dict(pos=(-15.6, y7 - 10.0, 0.36), yaw=face_dir(-0.6, 1), act='idle', emo='nervous', look=-0.5))
# that night: cheese out early, lock the door, lights off, the bell, the chewing
s_('you', *sh['putout'], lambda t: dict(pos=(21.3, y6, 0.7), yaw=face_dir(-1, 0), act='place' if t > b['cheese3'] - 0.2 else 'carry', emo='nervous', prop=('plate', t < b['cheese3'] + 0.3)))
s_('you', *sh['lockdoor'], lambda t: dict(pos=(25.0, y6 + 5.2, 0.3), yaw=face_dir(-1, 0.6), act='lock', emo='worried'))
s_('you', *sh['switch'], lambda t: dict(pos=(29.6, yB - 2.6, 0.3), yaw=face_dir(-0.5, 1), act='switch' if t < b['lights'] + 0.3 else 'idle', emo='worried'))
s_('you', *sh['face'], lambda t: dict(pos=(27.4, y6 - 4.6, 0.3), yaw=face_dir(-1, 0), act='idle', emo='scared', shiver=True))
s_('you', *sh['eyes'], lambda t: dict(pos=(27.4, y6 - 4.6, 0.3), yaw=face_dir(-1, 0), act='idle', emo='scared', shiver=True))

# cheese plates that are not on doorsteps: the resident's, yours
def held_prop(name, t):
    for n, av in CAST.items():
        for (t0, t1, fn) in SCHED[n]:
            if t0 <= t < t1:
                d = fn(t); p = d.get('prop')
                if p and p[0] == name and p[1]: return av, d
    return None, None

# poses: rotations (rad) for waist pitch (+ = bend forward), arms (- = forward), legs, head yaw/pitch
def pose(act, t, d):
    P = dict(waist=0.0, armL=0.0, armR=0.0, armLz=0.0, armRz=0.0, legL=0.0, legR=0.0, headY=0.0, headP=0.0, bob=0.0)
    br = math.sin(t * 2.2) * 0.03
    P['armL'], P['armR'] = -br, br
    if act in ('walk', 'carrywalk'):
        ph = t * 2 * math.pi * 1.9; P['legL'], P['legR'] = math.sin(ph) * 0.62, -math.sin(ph) * 0.62
        P['armL'], P['armR'] = -math.sin(ph) * 0.55, math.sin(ph) * 0.55; P['bob'] = abs(math.cos(ph)) * 0.18
    if act in ('carry', 'carrywalk'): P['armL'] = P['armR'] = -1.05
    if act == 'place': P['waist'] = 0.85; P['armL'] = P['armR'] = -0.6; P['legL'] = P['legR'] = -0.25
    if act == 'give': P['armR'] = -1.45; P['armL'] = -0.2
    if act == 'wave': P['armR'] = -2.7 + math.sin(t * 11) * 0.35; P['armRz'] = math.sin(t * 11) * 0.3
    if act == 'whisper': P['armR'] = -2.3; P['armRz'] = 0.55; P['headY'] = 0.25
    if act == 'peek': P['armL'] = P['armR'] = -1.75; P['armLz'], P['armRz'] = -0.25, 0.25; P['headP'] = 0.05
    if act == 'lock': P['armR'] = -1.5 + math.sin(t * 9) * 0.08
    if act == 'switch': P['armR'] = -1.6
    if d.get('whistle'): P['headY'] = 0.45 * math.sin(t * 1.3)
    if d.get('look') is not None: P['headY'] = d['look']
    if d.get('shiver'): P['headY'] += math.sin(t * 40) * 0.025; P['armL'] += math.sin(t * 37) * 0.04; P['armR'] -= math.sin(t * 41) * 0.04
    P['waist'] += math.radians(d.get('lean', 0))
    return P

# ---- the rat: path and behaviour
def rat_state(t):
    """(x, y, yaw, speed, headDown 0..1, sniff 0/1) or None"""
    if t < b['then'] - 0.2 or t >= b['in_m'] - 0.05: return None
    t0, tA, tB = b['then'] - 0.2, b['stops'], b['moves']
    PY, MX = math.pi, 1.5 * math.pi
    tM = b['old1'] - 0.1
    if t < tM:                                                   # walking in from the sign end up Main Street
        u = (t - t0) / (tM - t0); y = lerp(-55, 40, u); return (0.0, y, PY, 95 / (tM - t0), 0.0, 0)
    if t < tA:
        u = (t - tM) / (tA - tM); y = lerp(40, y5 - 20, u); return (0.0, y, PY, (y5 - 60) / (tA - tM), 0.0, 0)
    if t < tB:                                                   # at house 5: turn to the door, sniff, take the cheese
        turn = ss((t - tA) / 0.7); x = lerp(0.0, 5.0, turn); yaw = lerp(PY, MX, turn)
        down = ss((t - b['takes'] + 0.25) / 0.4) * (1 - ss((t - b['cheese2'] - 0.35) / 0.4)) * 0.9 + 0.25 * ss((t - b['sniffs1'] + 0.3) / 0.3) * (1 - ss((t - b['takes'] + 0.2) / 0.2))
        return (x, lerp(y5 - 20, y5, turn), yaw, 0.0, down, 1 if b['sniffs1'] - 0.1 < t < b['takes'] else 0)
    tC = b['seven'] + 0.2                                        # on to house 7
    if t < tC:
        u = ss((t - tB) / (tC - tB)); y = lerp(y5, y7 - 14, u)
        yaw = lerp(MX, PY, ss((t - tB) / 0.5)); return (5.0, y, yaw, 22.0 * (1 - abs(2 * u - 1)) + 4, 0.0, 0)
    turn = ss((t - tC) / 0.8); yaw = lerp(PY, MX, turn)
    down = 0.4 * ss((t - b['sniffs2'] + 0.3) / 0.4)
    return (5.0, lerp(y7 - 14, y7, turn), yaw, 0.0, down, 1 if b['sniffs2'] - 0.1 < t < b['whole'] else 0)

# ---- bake everything per frame
frames = list(range(NF)); ts = [f / FPS for f in frames]
def bake_xyz(o, path, vals, interp='LINEAR'):
    for i in range(3): TP.keys(o, path, i, frames, [v[i] for v in vals], interp)
# characters
for n, av in CAST.items():
    LOC, ROT, W_, AL, AR, LL, LR, HY, HP, EMO = [], [], [], [], [], [], [], [], [], []
    for t in ts:
        d = None
        for (t0, t1, fn) in SCHED[n]:
            if t0 <= t < t1: d = fn(t); break
        if d is None: LOC.append(HIDE); ROT.append((0, 0, 0)); W_.append(0); AL.append((0, 0, 0)); AR.append((0, 0, 0)); LL.append(0); LR.append(0); HY.append(0); HP.append(0); EMO.append('smile'); continue
        P = pose(d['act'], t, d); x, y, z = d['pos']
        LOC.append((x, y, z + P['bob'])); ROT.append((0, 0, d['yaw'])); W_.append(P['waist'])
        AL.append((P['armL'], 0, P['armLz'])); AR.append((P['armR'], 0, P['armRz'])); LL.append(P['legL']); LR.append(P['legR']); HY.append(P['headY']); HP.append(P['headP'])
        e = d['emo']
        if e in ('smile', 'happy', 'worried', 'nervous', 'awkward', 'sad') and (t * 0.37 + len(n) * 0.13) % 1.0 < 0.05: e = 'blink'
        EMO.append(e)
    bake_xyz(av.root, 'location', LOC); bake_xyz(av.root, 'rotation_euler', ROT)
    TP.keys(av.waist, 'rotation_euler', 0, frames, W_)
    for k, A in (('L', AL), ('R', AR)): bake_xyz(av.arm[k], 'rotation_euler', A)
    TP.keys(av.leg['L'], 'rotation_euler', 0, frames, LL); TP.keys(av.leg['R'], 'rotation_euler', 0, frames, LR)
    TP.keys(av.neck, 'rotation_euler', 2, frames, HY); TP.keys(av.neck, 'rotation_euler', 0, frames, HP)
    for e, fo in av.faces.items():                       # only the current expression renders
        ch = [(f, 0.0 if EMO[f] == e else 1.0) for f in frames if f == 0 or EMO[f] != EMO[f - 1]]
        TP.keys(fo, 'hide_render', 0, [c[0] for c in ch], [c[1] for c in ch], 'CONSTANT')
# held props: the moving box, the cheddar, plates/cheese carried by hand
def bake_prop(o, name, local=(0, -0.7, 0.0), rot=(0, 0, 0)):
    V, R = [], []
    for t in ts:
        av, d = held_prop(name, t)
        if av is None: V.append(HIDE); R.append((0, 0, 0)); continue
        P = pose(d['act'], t, d); x, y, z = d['pos']; yaw = d['yaw']
        M = Matrix.Translation((x, y, z + P['bob'])) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Translation((0, 0, 2.0)) @ Matrix.Rotation(P['waist'], 4, 'X') \
            @ Matrix.Translation((1.5, 0, 1.75)) @ Matrix.Rotation(P['armR'], 4, 'X') @ Matrix.Translation((-1.5 if d['act'] in ('carry', 'carrywalk', 'place') else 0, -0.05, -2.1))
        p_ = M @ Vector(local); V.append(tuple(p_)); R.append((0, 0, yaw + rot[2]))
    bake_xyz(o, 'location', V); bake_xyz(o, 'rotation_euler', R)
bake_prop(BOXP, 'box', (0, -0.9, -0.55)); bake_prop(CHED, 'ched', (0, -0.7, 0.3)); bake_prop(PLATE_P, 'plate', (0, -0.9, 0.0)); bake_prop(CHEESE_P, 'plate', (0, -0.9, 0.12))

# doorstep cheese: on every doorstep at night, except 7 (empty plate) and yours until you put it out; house 5's is eaten
def step_cheese_vis(num, t):
    if num == 7: return False
    if num == 3 and t < b['cheese1'] + 0.55: return False
    if num == 6: return t >= b['cheese3'] + 0.3
    if num == 5 and b['cheese2'] + 0.1 <= t < b['in_m']: return False
    if b['in_m'] - 0.05 <= t < b['that'] - 0.1: return False         # the morning: plates cleared
    return True
for num, H in HOUSES.items():
    ch_, pl_ = H['cheese'], H['plate']; base_c, base_p = tuple(ch_.location), tuple(pl_.location)
    VC, VP = [], []
    for f, t in zip(frames, ts):
        vis = step_cheese_vis(num, t); hop = 0.0
        if b['then'] <= t < b['in_m']:                              # every giant footstep makes plates hop
            ph = ((t - b['then']) % 0.92) / 0.92; hop = 0.5 * max(0.0, math.sin(ph * math.pi * 2.6)) * math.exp(-ph * 5) * (1.0 if (b['then'] <= t < b['old2']) else 0)
        if num == 5 and b['takes'] - 0.05 <= t < b['cheese2'] + 0.1:  # grabbed: rises toward the rat's mouth
            u = ss((t - b['takes'] + 0.05) / 0.5); VC.append((lerp(base_c[0], -20.0, u), lerp(base_c[1], y5, u), lerp(base_c[2], 8.0, u))); VP.append((base_p[0], base_p[1], base_p[2] + hop)); continue
        VC.append((base_c[0], base_c[1], base_c[2] + hop * 1.3) if vis else HIDE)
        VP.append((base_p[0], base_p[1], base_p[2] + hop) if (num != 7 or t < b['whole']) and (num != 6 or t >= b['cheese3'] + 0.3) and not (num == 3 and t < b['cheese1'] + 0.55) and not (b['in_m'] - 0.05 <= t < b['that'] - 0.1) else HIDE)
    bake_xyz(ch_, 'location', VC); bake_xyz(pl_, 'location', VP)
# doors: open in the evening, slam shut one after another on "Every door locks"; yours closes at "You lock the door"
for i, (num, H) in enumerate(sorted(HOUSES.items(), key=lambda kv: kv[1]['y'])):
    side = H['side']; tc_ = b['every2'] + 0.06 * i + 0.05; A = []
    for t in ts:
        if num == 6: open_ = (b['that'] - 0.1 <= t < b['lock'] - 0.05)
        else: open_ = (b['cheese1'] - 0.1 <= t < tc_) and num != 7
        a = 1.25 if open_ else 0.0
        if not open_ and tc_ <= t < tc_ + 0.25 and num != 6: a = 1.25 * (1 - ss((t - tc_) / 0.12)) + 0.08 * math.sin((t - tc_) * 60) * math.exp(-(t - tc_) * 18)
        A.append(-side * a)
    TP.keys(H['door'], 'rotation_euler', 2, frames, A)
TP.keys(BOLT, 'location', 1, frames, [y6 + 7.4 - (0.8 if t >= b['lock'] + 0.2 else 0.0) for t in ts])
# lights: windows + lamps on in the evening, out in a wave on "Every light goes out"; on again the second evening, out on the bell
order = sorted(HOUSES.items(), key=lambda kv: -kv[1]['y'])
for i, (num, H) in enumerate(order):
    toff = b['light'] + 0.07 * i; toff2 = b['bell2'] - 0.2 + 0.05 * i
    pts = [(0, 0.0), (F(sh['arrive'][0]), 4.0), (F(toff), 0.0), (F(b['that'] - 0.1), 3.5 if num != 7 else 0.0), (F(toff2 if num != 6 else b['lights'] + 0.05), 0.0)]
    TP.keys(H['win'].node_tree, 'nodes["Principled BSDF"].inputs["Emission Strength"].default_value', 0, [p[0] for p in pts], [p[1] for p in pts], 'CONSTANT')
lamp_pts = [(0, 0.0), (F(sh['arrive'][0]), 1.0), (F(b['light'] + 0.45), 0.0), (F(b['that'] - 0.1), 1.0), (F(b['bell2']), 0.0)]
TP.keys(lamp_mat.node_tree, 'nodes["Principled BSDF"].inputs["Emission Strength"].default_value', 0, [p[0] for p in lamp_pts], [8.0 * p[1] for p in lamp_pts], 'CONSTANT')
for L in LAMPS: TP.keys(L.data, 'energy', 0, [p[0] for p in lamp_pts], [900 * p[1] for p in lamp_pts], 'CONSTANT')
room_pts = [(0, 0.0), (F(sh['blinds'][0]), 0.0), (F(b['that'] - 0.1), 2500.0), (F(b['lights'] + 0.05), 0.0)]
TP.keys(ROOM.data, 'energy', 0, [p[0] for p in room_pts], [p[1] for p in room_pts], 'CONSTANT')
TP.keys(LAMP_SHADE.material_slots[0].material.node_tree, 'nodes["Principled BSDF"].inputs["Emission Strength"].default_value', 0, [p[0] for p in room_pts], [0, 0, 2.0, 0], 'CONSTANT')
TP.keys(WFILL.data, 'energy', 0, [0, F(sh['blinds'][0]), F(sh['reveal'][0]), F(sh['face'][0])], [0, 250, 0, 220], 'CONSTANT')
bpy.ops.object.light_add(type='POINT', location=(40.6, y6 + 3.0, 7.0)); KGLOW = bpy.context.object; KGLOW.data.energy = 0; KGLOW.data.color = (1.0, 0.15, 0.1); KGLOW.data.shadow_soft_size = 0.2
bpy.ops.object.light_add(type='AREA', location=(40.0, y6 + 3.0, 10.0)); KFILL = bpy.context.object; KFILL.data.energy = 0; KFILL.data.size = 3; KFILL.data.color = (0.5, 0.6, 1.0)
TP.keys(KGLOW.data, 'energy', 0, [0, F(b['behind'] + 0.25)], [0, 8], 'CONSTANT'); TP.keys(KFILL.data, 'energy', 0, [0, F(sh['eyes'][0])], [0, 60], 'CONSTANT')
# kitchen eyes + the cheese being chewed at the end
TP.keys(KEYE.node_tree, 'nodes["Principled BSDF"].inputs["Emission Strength"].default_value', 0, [0, F(b['behind'] + 0.25)], [0.0, 22.0], 'CONSTANT')
KC = []
for t in ts:
    if t < b['hear']: KC.append(1.0)
    else: KC.append(max(0.25, 1.0 - 0.75 * ss((t - b['hear']) / 1.6) - 0.05 * (math.sin(t * 20) > 0.6)))
TP.keys(KCHEESE, 'scale', 0, frames, KC); TP.keys(KCHEESE, 'scale', 1, frames, KC)
TP.keys(kh, 'rotation_euler', 0, frames, [0.15 * max(0, math.sin(t * 20)) if t >= b['hear'] else 0.0 for t in ts])
# time of day: sky mix, sun, moon, stars, lamps handled above
tod_frames, tod_vals = [], []
prev = None
for f, t in zip(frames, ts):
    k = tod(shot_at(t)[1])
    if k != prev: tod_frames.append(f); tod_vals.append(TODS[k]); prev = k
for i, key in enumerate(('m0', 'm1', 'm2')):
    TP.keys(nt, 'nodes["%s"].inputs[0].default_value' % mix[i].name, 0, tod_frames, [v['m'][i] for v in tod_vals], 'CONSTANT')
TP.keys(nt, 'nodes["%s"].inputs[0].default_value' % mix[3].name, 0, tod_frames, [v['stars'] for v in tod_vals], 'CONSTANT')
TP.keys(nt, 'nodes["Background"].inputs[1].default_value', 0, tod_frames, [v['bg'] for v in tod_vals], 'CONSTANT')
TP.keys(SUN.data, 'energy', 0, tod_frames, [v['sun'] for v in tod_vals], 'CONSTANT')
for i in range(3): TP.keys(SUN.data, 'color', i, tod_frames, [v['scol'][i] for v in tod_vals], 'CONSTANT')
TP.keys(SUN, 'rotation_euler', 0, tod_frames, [math.radians(90 - v['selev']) for v in tod_vals], 'CONSTANT')
TP.keys(MOONL.data, 'energy', 0, tod_frames, [v['moon'] for v in tod_vals], 'CONSTANT')
# the bell: a damped pendulum kicked on each ring (theta'' = -(g/L) sin theta - c theta')
th, om, TH = 0.0, 0.0, []; gl, cdamp = 9.81 / 3.0, 0.9; kicks = {F(b['bell1']), F(b['bell2'])}
for f in frames:
    if f in kicks: om += 2.6
    for _ in range(4): om += (-gl * math.sin(th) - cdamp * om) / (FPS * 4); th += om / (FPS * 4)
    TH.append(th)
TP.keys(BELL, 'rotation_euler', 0, frames, TH)
for k, ring in enumerate(RINGS):                         # a sound ring expanding from the belfry on each toll
    t0 = b['bell1'] if k == 0 else b['bell2']; S = []
    for t in ts:
        u = (t - t0) / 1.2; S.append(1 + 60 * u if 0 <= u < 1 else 0.001)
    TP.keys(ring, 'scale', 0, frames, S); TP.keys(ring, 'scale', 1, frames, S)
    ring.hide_render = False
    mt = ring.material_slots[0].material; TP.keys(mt.node_tree, 'nodes["Principled BSDF"].inputs["Emission Strength"].default_value', 0, frames, [4.0 * max(0, 1 - (t - t0) / 1.2) if 0 <= t - t0 < 1.2 else 0.0 for t in ts])
# Old Whiskers
RL, RR, RB, HD, LEGS, NOSE = [], [], [], [], [[], [], [], []], []
tail = None; TAILP = [[] for _ in range(NT)]; TAILQ = [[] for _ in range(NT)]; dist = 0.0; prevp = None
for f, t in zip(frames, ts):
    s = rat_state(t)
    if s is None:
        RL.append((0, -600, -300)); RR.append((0, 0, 0)); RB.append(0.0); HD.append(0.0); NOSE.append(1.0)
        for k in range(4): LEGS[k].append(0.0)
        for i in range(NT): TAILP[i].append((0, -600, -300)); TAILQ[i].append((0, 0, 0))
        tail = None; prevp = None; continue
    x, y, yaw, spd, down, sniff = s
    if prevp is not None: dist += math.hypot(x - prevp[0], y - prevp[1])
    prevp = (x, y); ph = dist / (6.0 * RS) * math.pi
    RL.append((x, y, 0.0)); RR.append((0, 0, yaw)); RB.append(abs(math.sin(ph)) * 0.35 * (1 if spd > 0.5 else 0)); HD.append(-0.55 * down + (0.05 * math.sin(t * 25) if sniff else 0))
    for k in range(4): LEGS[k].append(math.sin(ph + (math.pi if k in (1, 2) else 0)) * 0.45 * (1 if spd > 0.5 else 0.0))
    NOSE.append(1.0 + (0.25 * max(0, math.sin(t * 30)) if sniff else 0.0))
    # tail: a rope from the rump, each link keeps its length and rests on the ground (follow-the-leader)
    Mr = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Diagonal((RS, RS, RS, 1))
    anchor = Mr @ Vector((0, 8.2, 10.0)); Lk = 2.7 * RS
    if tail is None: back = (Mr.to_3x3() @ Vector((0, 1, 0))).normalized(); tail = [anchor + back * Lk * (i + 1) for i in range(NT)]
    prv = anchor
    for i in range(NT):
        p = tail[i]; p.z = max(0.6, p.z - 0.9); d_ = p - prv
        if d_.length < 1e-6: d_ = Vector((0, 1, 0))
        side = (Mr.to_3x3() @ Vector((1, 0, 0))) * math.sin(t * 2.2 - i * 0.5) * 0.08 * i
        tail[i] = prv + (d_.normalized() + side).normalized() * Lk; tail[i].z = max(0.6, tail[i].z)
        mid = (prv + tail[i]) / 2; q = (tail[i] - prv).to_track_quat('Z', 'Y').to_euler()
        TAILP[i].append(tuple(mid)); TAILQ[i].append(tuple(q)); prv = tail[i]
bake_xyz(RAT, 'location', RL); bake_xyz(RAT, 'rotation_euler', RR); TP.keys(RBODY, 'location', 2, frames, RB); TP.keys(RHEAD, 'rotation_euler', 0, frames, HD)
for k, Lg in enumerate(RLEGS): TP.keys(Lg, 'rotation_euler', 0, frames, LEGS[k])
for i in range(3): TP.keys(RNOSE, 'scale', i, frames, NOSE)
for i, seg in enumerate(TAIL): bake_xyz(seg, 'location', TAILP[i]); bake_xyz(seg, 'rotation_euler', TAILQ[i])
# house 7 gets eaten: every block is pulled into the mouth (a = k (M - p)/|M - p| (1 + 30/|M - p|)), shrinking as it goes in
tg0 = b['whole'] - 0.25; mouth = None
for f, t in zip(frames, ts):
    if t >= tg0: s = rat_state(t); Mr = Matrix.Translation((s[0], s[1], 0)) @ Matrix.Rotation(s[2], 4, 'Z') @ Matrix.Diagonal((RS, RS, RS, 1)); mouth = Mr @ Vector((0, -19.5, 12.0)); break
P0 = np.array([tuple(o.location) for o in BRICKS]); NB = len(BRICKS); M_ = np.array(tuple(mouth)) if mouth is not None else np.zeros(3)
dist0 = np.linalg.norm(P0 - M_, axis=1); delay = 0.45 * (dist0 - dist0.min()) / max(1e-6, np.ptp(dist0)) + np.array([rnd.uniform(0, 0.12) for _ in range(NB)])
pos, vel = P0.copy(), np.zeros_like(P0); alive = np.ones(NB, bool); spin = np.array([[rnd.uniform(-8, 8) for _ in range(3)] for _ in range(NB)])
BL, BRt, BS = [[] for _ in range(NB)], [[] for _ in range(NB)], [[] for _ in range(NB)]
for f, t in zip(frames, ts):
    if t >= tg0 and t < b['in_m']:
        dt = 1 / FPS; act_ = (t - tg0) >= delay
        if t < tg0 + 0.18: pos = P0 + (np.random.default_rng(f).random(P0.shape) - 0.5) * 0.25     # the house shudders first
        d_ = M_ - pos; r_ = np.linalg.norm(d_, axis=1, keepdims=True) + 1e-6
        acc = 260.0 * d_ / r_ * (1 + 30 / r_)
        vel[act_] += acc[act_] * dt; vel *= 0.985; pos[act_] += vel[act_] * dt
        alive &= (r_[:, 0] > 2.5)
    for i in range(NB):
        if t >= b['in_m'] or not alive[i]: BL[i].append((0, -600, -300)); BRt[i].append((0, 0, 0)); BS[i].append(0.001); continue
        BL[i].append(tuple(pos[i])); a_ = max(0.0, t - tg0 - delay[i]) if t >= tg0 else 0.0
        BRt[i].append(tuple(spin[i] * a_ * 0.6)); rr = float(np.linalg.norm(M_ - pos[i]))
        BS[i].append(1.0 if t < tg0 else max(0.05, min(1.0, rr / 14.0)))
for i, o in enumerate(BRICKS):
    sz = tuple(o.scale); bake_xyz(o, 'location', BL[i]); bake_xyz(o, 'rotation_euler', BRt[i])
    bake_xyz(o, 'scale', [(sz[0] * s_, sz[1] * s_, sz[2] * s_) for s_ in BS[i]])
for o in SEVEN_PARTS:                                    # the door, frame, windows and plaque of 7 vanish with it
    TP.keys(o, 'hide_render', 0, [0, F(b['whole'] + 0.05)], [0.0, 1.0], 'CONSTANT')
TP.keys(HOLE_ROOT, 'location', 2, [0, F(b['in_m'] - 0.05)], [-300.0, 0.0], 'CONSTANT')

# ================================================================== CAMERA ======================================
def head_of(n, t):
    for (t0, t1, fn) in SCHED[n]:
        if t0 <= t < t1: d = fn(t); return Vector((d['pos'][0], d['pos'][1], d['pos'][2] + 4.7))
    return Vector((0, 0, 0))
def rat_head(t, dz=0.0):
    s = rat_state(t) or (0, 0, 0, 0, 0, 0); Mr = Matrix.Translation((s[0], s[1], 0)) @ Matrix.Rotation(s[2], 4, 'Z') @ Matrix.Diagonal((RS, RS, RS, 1)); return Mr @ Vector((0, -14, 14 + dz))
CAMS = {   # name: list of (u 0..1 within shot, pos, look, lens)
  'sign':    [(0, (0, -70, 30), (0, 40, 8), 22), (1, (0, -36, 15), (0, 30, 9), 24)],
  'place':   [(0, (-8.5, y3 - 9, 4.2), (-20, y3 + 1.0, 1.5), 24), (1, (-9.5, y3 - 6.5, 3.4), (-20.5, y3 + 1.5, 1.4), 26)],
  'row':     [(0, (6, y3 - 14, 5.5), (-20, y5 + 6, 2.5), 22), (1, (6, y5 - 6, 5.5), (-20, HOUSES[9]['y'] + 2, 2.5), 22)],
  'arrive':  [(0, (19.0, y6 + 3, 5.2), (15.0, y6 - 12, 4.2), 26), (1, (19.0, y6 + 1, 5.1), (15.6, y6 - 6, 4.4), 28)],
  'give':    [(0, (2.0, GIVE_Y, 5.6), (15.6, GIVE_Y, 4.2), 22), (1, (3.4, GIVE_Y, 5.4), (15.6, GIVE_Y, 4.3), 24)],
  'whisper': [(0, (12.6, GIVE_Y - 2.6, 4.9), (15.6, GIVE_Y + 2.2, 4.8), 30), (1, (12.9, GIVE_Y - 2.0, 4.9), (15.6, GIVE_Y + 2.2, 4.9), 34)],
  'never':   [(0, (11.6, GIVE_Y + 1.6, 5.4), (15.6, GIVE_Y - 2.6, 4.8), 34), (1, (12.2, GIVE_Y + 1.0, 5.3), (15.6, GIVE_Y - 2.6, 4.8), 40)],
  'tower':   [(0, (2, TW[1] - 46, 6), (0, TW[1], 38), 26), (1, (1.5, TW[1] - 36, 8), (0, TW[1], 44), 26)],
  'doors':   [(0, (-4, y3 - 18, 5), (-23, y5, 4), 24), (1, (-3, y3 - 8, 5), (-23, y7, 4), 24)],
  'lights':  [(0, (0, TW[1] - 14, 52), (0, 60, 0), 24), (1, (0, TW[1] - 20, 46), (0, 60, 0), 24)],
  'plate':   [(0, (-14.6, y5 - 6.5, 1.3), (-19.6, y5, 0.7), 30), (1, (-15.2, y5 - 5.5, 1.2), (-19.6, y5, 0.7), 34)],
  'far':     [(0, (6, y5 + 6, 3), (0, -40, 13), 30), (1, (5, y5 + 2, 3.2), (0, -30, 13), 34)],
  'blinds':  [(0, (31.5, y6 + 5.0, 6.0), (0, 40, 12), 24), (1, (30.5, y6 + 4.4, 5.9), (0, 42, 13), 25)],
  'reveal':  [(0, (-7, y5 + 10, 2.0), 'rat+4', 20), (1, (-8, y5 + 12, 1.6), 'rat+6', 20)],
  'tail':    [(0, (14, y5 - 40, 2.2), 'tail', 22), (1, (13.5, y5 - 34, 2.0), 'tail', 24)],
  'stop':    [(0, (12, y5 - 20, 6), (-12, y5 - 2, 10), 22), (1, (11, y5 - 16, 6), (-12, y5, 10), 24)],
  'sniff':   [(0, (-8.5, y5 - 17, 4.0), (-17.5, y5 + 0.5, 11.0), 19), (1, (-9, y5 - 16, 3.8), (-17.5, y5 + 0.5, 10.5), 20)],
  'seven':   [(0, (-6, y7 - 12, 4.5), (-23, y7, 6), 24), (1, (-10, y7 - 8, 4.5), (-23, y7, 6), 28)],
  'empty':   [(0, (-15.6, y7 - 4.5, 1.6), (-19.6, y7, 0.4), 30), (1, (-16.4, y7 - 3.8, 1.6), (-19.6, y7, 0.5), 34)],
  'sniff7':  [(0, (8, y7 - 16, 9), (-20, y7 - 1, 9), 22), (1, (7, y7 - 13, 9), (-20, y7, 9), 24)],
  'gone':    [(0, (14, y7 - 24, 14), (-24, y7 + 2, 8), 20), (1, (15, y7 - 26, 15), (-24, y7 + 2, 8), 20)],
  'morning': [(0, (-4, y7 - 22, 16), (-33, y7 + 1, -1), 22), (1, (-6, y7 - 16, 12), (-33, y7 + 1, -1), 24)],
  'nobody':  [(0, (-8, y7 - 15, 5.3), (-15.6, y7 - 6, 4.4), 26), (1, (-8.4, y7 - 13, 5.2), (-15.6, y7 - 5, 4.4), 28)],
  'putout':  [(0, (13.5, y6 - 5, 3.2), (20.5, y6, 2.4), 28), (1, (14.2, y6 - 4.0, 3.0), (20.5, y6, 2.2), 30)],
  'lockdoor':[(0, (31.5, y6 + 8.4, 6.2), (24.2, y6 + 6.0, 4.2), 24), (1, (31.2, y6 + 8.2, 6.1), (24.2, y6 + 6.2, 4.1), 26)],
  'switch':  [(0, (25.6, yB - 2.4, 6.0), (29.4, yB - 2.0, 5.4), 22), (1, (25.8, yB - 2.6, 6.0), (29.4, yB - 2.0, 5.5), 24)],
  'face':    [(0, (23.9, y6 - 4.6, 5.2), (27.4, y6 - 4.6, 4.9), 30), (1, (24.0, y6 - 4.6, 5.15), (27.4, y6 - 4.6, 4.9), 34)],
  'eyes':    [(0, (24.0, y6 - 4.6, 5.15), (40, y6 + 2.5, 4.6), 30), (1, (24.2, y6 - 3.6, 5.1), (41, y6 + 4.5, 4.9), 34)],
  'chew':    [(0, (34.8, y6 - 0.8, 6.4), (41.8, y6 + 3.6, 5.4), 28), (1, (35.6, y6 - 0.2, 6.3), (41.8, y6 + 3.6, 5.4), 32)],
}
THUDS = [b['then'] + 0.92 * k for k in range(40) if b['then'] + 0.92 * k < b['whole'] - 0.4 and not (b['stops'] < b['then'] + 0.92 * k < b['moves'])]
def resolve(v, t):
    if isinstance(v, str):
        if v.startswith('rat'): return rat_head(t, float(v[4:]) if len(v) > 3 else 0.0)
        if v == 'tail': s = rat_state(t) or (0, 0, 0); return Vector((s[0], s[1] - 8, 3.0))
    return Vector(v)
def cam_at(t):
    k, name, s0, s1 = shot_at(t); K = CAMS[name]; u = ss((t - s0) / max(0.01, s1 - s0)) if len(K) > 1 else 0.0
    p = resolve(K[0][1], t).lerp(resolve(K[-1][1], t), u); l = resolve(K[0][2], t).lerp(resolve(K[-1][2], t), u); lens = lerp(K[0][3], K[-1][3], u)
    shake = 0.0
    if name in ('plate', 'far', 'blinds', 'reveal', 'tail', 'stop', 'sniff', 'seven', 'empty', 'sniff7', 'street'):
        for th_ in THUDS:
            if 0 <= t - th_ < 0.5: shake += 0.22 * math.exp(-(t - th_) * 9) * math.sin((t - th_) * 70)
    if name == 'gone' and t > b['whole'] - 0.3: shake += 0.35 * math.sin(t * 53) * max(0, 1 - (t - b['whole']) / 1.6)
    p = p + Vector((shake, 0.3 * shake, 0.6 * shake)); return p, l, lens
bpy.ops.object.camera_add(); cam = bpy.context.object; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.clip_start = 0.1; cam.data.clip_end = 3000; sc.camera = cam
cam.rotation_mode = 'QUATERNION'; CP, CQ, CL = [], [], []; qprev = None
for t in ts:
    p, l, lens = cam_at(t); q = (l - p).to_track_quat('-Z', 'Y')
    if qprev is not None and qprev.dot(q) < 0: q = -q
    qprev = q; CP.append(tuple(p)); CQ.append((q.w, q.x, q.y, q.z)); CL.append(lens)
bake_xyz(cam, 'location', CP)
for i in range(4): TP.keys(cam, 'rotation_quaternion', i, frames, [q[i] for q in CQ])
TP.keys(cam.data, 'lens', 0, frames, CL)

# camera.json for the compositor (captions only; no ghost actors)
track = []
for f in frames:
    p = Vector(CP[f]); q = Quaternion(CQ[f]); Mx = q.to_matrix()
    track.append(dict(C=[round(v, 4) for v in p], R=[[round(Mx[r][c], 5) for c in range(3)] for r in range(3)], tanh=round(12.0 / CL[f], 6)))
json.dump(dict(fps=FPS, frames=NF, track=track, actors={}, vis={}, roll=[0.0] * NF, beats=B, flashes=[], shots=[[s, n] for s, n in SHOTS]),
          open(os.path.join(OUT, 'camera.json'), 'w'))
print('tracks written', NF, flush=True)

sc.render.use_persistent_data = True
LIST = [int(v) for v in (arg('--list', '') or '').split(',') if v]
if arg('--listfile', ''): LIST = [int(v) for v in open(arg('--listfile', '')).read().split()]
if LIST:
    for f in LIST:
        fp = os.path.join(OUT, 'f%04d.jpg' % f)
        if os.path.exists(fp) and os.path.getsize(fp) > 0: continue      # resumable
        sc.frame_set(f); sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
    print('list done', flush=True)
elif '--tracks-only' not in argv:
    sc.frame_start, sc.frame_end = START, END
    sc.render.use_overwrite = False; sc.render.use_placeholder = True; sc.render.filepath = os.path.join(OUT, 'f####'); bpy.ops.render.render(animation=True); print('sequence done', flush=True)
