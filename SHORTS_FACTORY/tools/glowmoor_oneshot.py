"""GLOWMOOR (the porch-light town). A blocky block-game town story at night, rendered in Blender (Cycles) as a shot list
with hard cuts, timed to the user's voiceover (work/words.json). Original designs only: blocky avatars with face decals
that change with each emotion (tools/blocky_faces.py), plastic studded baseplate, chunky houses with porch lights, and
Mister Knock, a very tall thin blocky figure with long dragging arms and two small glowing eyes. No logos or official avatars.
Physics: the hanging town sign is a damped pendulum kicked by each knock on its post; doors rattle on each knock (damped
spring); the porch bulb flickers on random dips before it dies; Mister Knock's leg phase follows the distance he covers
(footfalls exported for the sound), and his knuckles drag on the road.
Run: $BLENDER -b --factory-startup -P tools/glowmoor_oneshot.py -- <out_dir> --words <words.json> --faces <dir>
     [--scale 0.5] [--spp 6] [--list f1,f2,...] [--listfile path] [--tracks-only]"""
import bpy, bmesh, math, json, os, sys, random, re
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import toon_people as TP

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None, typ=str): return typ(argv[argv.index(k) + 1]) if k in argv else d
OUT = argv[0] if argv else 'oneshot'; os.makedirs(OUT, exist_ok=True)
WORDS = json.load(open(arg('--words')))['words']; FACES = arg('--faces')
SCALE, SPP = arg('--scale', 0.5, float), arg('--spp', 6, int)
FPS = 60; DUR = WORDS[-1]['end'] + 1.8; NF = int(DUR * FPS)
def F(t): return int(round(t * FPS))
rnd = random.Random(11)

# ---------------- beats from the voiceover ----------------
norm = lambda w: re.sub(r"[^a-z0-9]", '', w.lower())
CUES = [('everyone', 'everyone'), ('all', 'all'), ('every2', 'every'), ('you1', 'you'), ('the_old', 'the'), ('hands', 'hands'), ('bulbs1', 'bulbs'),
        ('whispers', 'whispers'), ('if', 'if'), ('dont', 'dont'), ('knock_q', 'knock'), ('at', 'at'), ('midnight', 'midnight'), ('the_w', 'the'),
        ('quiet', 'quiet'), ('then', 'then'), ('hear', 'hear'), ('k1', 'knock'), ('k2', 'knock'), ('k3', 'knock'), ('through', 'through'), ('see', 'see'),
        ('mister', 'mister'), ('taller', 'taller'), ('long', 'long'), ('dragging', 'dragging'), ('he1', 'he'), ('past', 'past'), ('he2', 'he'), ('look', 'look'),
        ('until', 'until'), ('nine', 'nine'), ('their', 'their'), ('flickers', 'flickers'), ('goes1', 'goes'), ('out1', 'out'), ('k4', 'knock'), ('k5', 'knock'),
        ('k6', 'knock'), ('the_d', 'the'), ('opens', 'opens'), ('and_g', 'and'), ('gone', 'gone'), ('in_m', 'in'), ('morning', 'morning'), ('nobody', 'nobody'),
        ('they', 'they'), ('buy', 'buy'), ('that', 'that'), ('check', 'check'), ('its', 'its'), ('you_s', 'you'), ('smile', 'smile'), ('go', 'go'), ('bed', 'bed'),
        ('then2', 'then'), ('power', 'power'), ('out2', 'out'), ('in_w', 'in'), ('whole2', 'whole'), ('and_d', 'and'), ('downstairs', 'downstairs'),
        ('k7', 'knock'), ('k8', 'knock'), ('k9', 'knock')]
b = {}; wi = 0
for key, cue in CUES:
    j = wi
    while norm(WORDS[j]['word']) != cue: j += 1
    b[key] = round(WORDS[j]['start'], 3); wi = j + 1
b['out1'] = max(b['out1'], b['goes1'] + 0.3)
B = dict(b)

SHOTS = [(0.0, 'sign'), (b['all'] - 0.1, 'row'), (b['you1'] - 0.1, 'arrive'), (b['the_old'] - 0.1, 'give'), (b['whispers'] - 0.1, 'whisper'),
         (b['dont'] - 0.12, 'never'), (b['at'] - 0.1, 'tower'), (b['the_w'] - 0.1, 'quiet'), (b['then'] - 0.1, 'hear'), (b['k1'] - 0.3, 'knock1'),
         (b['through'] - 0.1, 'blinds'), (b['mister'] - 0.08, 'reveal'), (b['taller'] - 0.08, 'lamps'), (b['long'] - 0.08, 'arms'), (b['he1'] - 0.08, 'past'),
         (b['he2'] - 0.08, 'nolook'), (b['until'] - 0.1, 'nine'), (b['their'] - 0.1, 'flicker'), (b['k4'] - 0.3, 'knock2'), (b['the_d'] - 0.08, 'opens'),
         (b['and_g'] - 0.08, 'gone'), (b['in_m'] - 0.05, 'morning'), (b['they'] - 0.08, 'bulbs'), (b['that'] - 0.1, 'check'), (b['its'] - 0.1, 'on'),
         (b['you_s'] - 0.08, 'smile'), (b['go'] - 0.05, 'bed'), (b['then2'] - 0.1, 'power'), (b['in_w'] - 0.08, 'dark'), (b['and_d'] - 0.08, 'stairs'),
         (b['k7'] - 0.3, 'door6')]
def shot_at(t):
    k = 0
    for i, (s, n) in enumerate(SHOTS):
        if t >= s: k = i
    return k, SHOTS[k][1], SHOTS[k][0], (SHOTS[k + 1][0] if k + 1 < len(SHOTS) else DUR)
sh = {n: (s, e) for (n, s, e) in [(SHOTS[i][1], SHOTS[i][0], SHOTS[i + 1][0] if i + 1 < len(SHOTS) else DUR) for i in range(len(SHOTS))]}
DUSK = ('sign', 'row', 'arrive', 'give', 'whisper', 'never'); DAY = ('morning', 'bulbs'); COZY = ('check', 'on', 'smile')
def tod(name): return 'dusk' if name in DUSK else 'day' if name in DAY else 'night'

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
def emis_mat(h, s, name, base=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*hexc(base or h), 1); p.inputs['Emission Color'].default_value = (*hexc(h), 1); p.inputs['Emission Strength'].default_value = s; return m
EMS = '"Principled BSDF"].inputs["Emission Strength"].default_value'
def key_emis(m, frames_, vals, interp='CONSTANT'): TP.keys(m.node_tree, 'nodes[' + EMS, 0, frames_, vals, interp)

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
def box(loc, size, m, rot=(0, 0, 0), parent=None, r=False, name=None): return obj('rcube' if r else 'cube', loc, size, m, rot, parent, name)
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
def point(loc, energy, col, soft=0.6):
    bpy.ops.object.light_add(type='POINT', location=loc); L = bpy.context.object; L.data.energy = energy; L.data.color = col; L.data.shadow_soft_size = soft; return L

# ================================================================== THE TOWN ======================================
C = dict(grass='#4fbf3a', road='#3b3f48', walk='#c9cdd6', curb='#f4f4f4', dash='#ffd21e', trim='#ffffff', lampPost='#30323a')
box((0, 120, -0.5), (900, 900, 1.0), studded(C['grass'], 0.5, name='grass'))
box((0, 120, 0.02), (24, 420, 0.06), plastic(C['road'], 0.7))
for k in range(40): box((0, -70 + k * 10, 0.07), (0.5, 4, 0.02), emis_mat(C['dash'], 0.4, 'dash'))
for sx in (-1, 1):
    box((sx * 15, 120, 0.18), (6, 420, 0.36), studded(C['walk'], 0.5, name='walk')); box((sx * 12.15, 120, 0.2), (0.3, 420, 0.42), plastic(C['curb']))

HOUSE_COL = [('#ff5a4f', '#7a1f1a'), ('#3d8bff', '#16336e'), ('#ffcf33', '#a3521a'), ('#5ccf4a', '#245e1d'), ('#ff8f3d', '#7a3a12'), ('#b066ff', '#4a1d7a'),
             ('#ff6fb0', '#7a1f4f'), ('#2ed1c4', '#0f5a55'), ('#7ad1ff', '#20507a'), ('#ffd84a', '#3a4a8a'), ('#ff7a5c', '#3a3a44'), ('#9be36b', '#5a2e1a')]
YS = [20 + 34 * k for k in range(6)]
HOUSES = {}
def roof(cx, cy, w, d, h, z0, m):
    me = bpy.data.meshes.new('roof'); bm_ = bmesh.new(); hw = d / 2 + 1.2; hl = w / 2 + 1.0
    V = [(-hw, -hl, 0), (hw, -hl, 0), (0, -hl, h), (-hw, hl, 0), (hw, hl, 0), (0, hl, h)]; vs = [bm_.verts.new(v) for v in V]
    for f in [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)]: bm_.faces.new([vs[i] for i in f])
    bm_.to_mesh(me); bm_.free(); o = bpy.data.objects.new('roof', me); sc.collection.objects.link(o); o.location = (cx, cy, z0); o.data.materials.append(m); return o
def house(num, side, y, solid=True):
    wall_h, roof_h, W, D = 13.0, 7.0, 20.0, 22.0
    cx = side * (23 + D / 2); fx = side * 23
    col, rcol = HOUSE_COL[(num - 1) % 12]; wall = plastic(col, 0.42); rm = studded(rcol, 0.5, name='roof%d' % num); trim = plastic(C['trim'], 0.35)
    wm = emis_mat('#ffc36a', 4.0, 'win%d' % num, base='#fff0c8')
    dy_door = 6.0 if num == 6 else 0.0; yd = y + dy_door
    H = dict(side=side, y=y, yd=yd, fx=fx, win=wm)
    if solid: box((cx, y, wall_h / 2), (D, W, wall_h), wall)
    roof(cx, y, W, D, roof_h, wall_h, rm)
    box((cx - side * 6, y + 5, wall_h + roof_h * 0.65 + 1.5), (2.2, 2.2, 5), plastic('#9a9aa6', 0.5))
    for dy in ((-6.2, 6.2) if num != 6 else ()):
        box((fx - side * 0.05, y + dy, 7.2), (0.2, 4.6, 4.2), wm); box((fx - side * 0.12, y + dy, 7.2), (0.16, 5.2, 0.35), trim)
        box((fx - side * 0.12, y + dy, 7.2), (0.16, 0.35, 4.8), trim); box((fx - side * 0.3, y + dy, 4.95), (0.6, 5.6, 0.4), trim)
    if num != 6: box((fx - side * 0.06, y, 4.0), (0.12, 5.2, 8.2), trim); box((fx - side * 0.13, y, 3.8), (0.03, 4.0, 7.6), plastic('#050507', 0.9))
    hinge = empty('hinge%d' % num, (fx - side * 0.15, yd - 2.0, 0.0))
    box((0, 2.0, 3.8), (0.35, 4.0, 7.6), plastic('#8a5a35', 0.5), parent=hinge); box((-side * 0.25, 3.3, 3.8), (0.2, 0.5, 0.5), plastic('#ffd21e', 0.25), parent=hinge)
    box((-side * 0.22, 2.0, 5.6), (0.12, 1.5, 1.5), plastic('#1d1c22', 0.4), parent=hinge)                         # number plate on the door
    text(str(num), (-side * 0.3, 2.0, 5.6), 1.1, plastic('#ffffff', 0.3, 1.5), rot=(math.pi / 2, 0, -side * math.pi / 2), extrude=0.04, parent=hinge)
    H['door'] = hinge
    box((fx - side * 1.4, yd, 0.35), (2.8, 6.0, 0.7), plastic('#b9bcc6', 0.6))                                        # doorstep
    # the porch light above the door: a dark housing, a glowing bulb, a real light
    box((fx - side * 0.45, yd, 9.3), (0.9, 1.5, 0.35), plastic('#2a2a30', 0.4)); box((fx - side * 0.2, yd, 9.0), (0.4, 0.4, 0.9), plastic('#2a2a30', 0.4))
    pm = emis_mat('#ffe2a0', 14.0, 'porch%d' % num, base='#fff4d8'); H['porchmat'] = pm
    H['bulb'] = box((fx - side * 0.55, yd, 8.75), (0.6, 0.75, 0.6), pm, r=True)
    H['plight'] = point((fx - side * 1.5, yd, 8.2), 260, (1.0, 0.8, 0.5), 0.3)
    for dyy in (-12.5, 12.5): box((side * 25.0, y + dyy, 1.2), (0.5, 0.5, 2.4), trim)
    box((side * 25.0, y, 2.0), (0.3, 25, 0.3), trim)
    HOUSES[num] = H; return H
for k, y in enumerate(YS):
    house(2 * k + 1, -1, y); house(2 * k + 2, +1, y, solid=(2 * k + 2 != 6))

# ---- house 6 (yours) is hollow: walls with a window (blinds) and a door, a bedroom inside
H6 = HOUSES[6]; y6 = H6['y']; wall6 = plastic(HOUSE_COL[5][0], 0.42); inner = plastic('#f3e3c3', 0.6); floor6 = plastic('#c58a52', 0.55)
x0, x1, yA, yB, hh = 23.0, 45.0, y6 - 10, y6 + 10, 13.0
box(((x0 + x1) / 2, y6, 0.15), (x1 - x0, 20, 0.3), floor6); box(((x0 + x1) / 2, y6, hh - 0.2), (x1 - x0, 20, 0.4), inner)
box((x1 - 0.3, y6, hh / 2), (0.6, 20, hh), wall6); box(((x0 + x1) / 2, yA + 0.3, hh / 2), (x1 - x0, 0.6, hh), wall6); box(((x0 + x1) / 2, yB - 0.3, hh / 2), (x1 - x0, 0.6, hh), wall6)
for (x_, y_, w_) in [(x1 - 0.65, y6, 20), ((x0 + x1) / 2, yA + 0.65, x1 - x0), ((x0 + x1) / 2, yB - 0.65, x1 - x0)]:
    box((x_, y_, hh / 2), (0.1 if w_ == 20 else w_, w_ if w_ == 20 else 0.1, hh), inner)
WIN6 = (y6 - 9.0, y6 - 2.0)
for (a, c, z0, z1) in [(yA, WIN6[0], 0, hh), (WIN6[0], WIN6[1], 0, 3.4), (WIN6[0], WIN6[1], 8.6, hh), (WIN6[1], y6 + 3.9, 0, hh), (y6 + 3.9, y6 + 8.1, 7.7, hh), (y6 + 8.1, yB, 0, hh)]:
    box((x0 + 0.3, (a + c) / 2, (z0 + z1) / 2), (0.6, c - a, z1 - z0), wall6); box((x0 + 0.65, (a + c) / 2, (z0 + z1) / 2), (0.1, c - a, z1 - z0), inner)
BLINDS = [box((x0 + 0.9, (WIN6[0] + WIN6[1]) / 2, 3.6 + k * 0.42), (0.08, WIN6[1] - WIN6[0] - 0.2, 0.28), plastic('#f6f6f2', 0.5), rot=(math.radians(-25), 0, 0)) for k in range(6, 12)]
H6['door'].location = (x0 + 0.2, y6 + 4.0, 0)
tr6 = plastic(C['trim'], 0.35); wy = (WIN6[0] + WIN6[1]) / 2
for (yy, zz, sy, sz) in [(wy, 3.3, WIN6[1] - WIN6[0] + 0.8, 0.4), (wy, 8.7, WIN6[1] - WIN6[0] + 0.8, 0.4), (WIN6[0] - 0.2, 6.0, 0.4, 5.6), (WIN6[1] + 0.2, 6.0, 0.4, 5.6)]: box((22.8, yy, zz), (0.3, sy, sz), tr6)
box((22.8, y6 + 6.0, 7.9), (0.3, 4.8, 0.4), tr6)
# the bed (head at the back wall), a bedside table and lamp, a rug, a picture
BEDY = y6 - 5.0
box((39.6, BEDY, 0.9), (7.6, 4.4, 1.2), plastic('#8a5a35', 0.5)); box((39.6, BEDY, 1.75), (7.4, 4.2, 0.5), plastic('#f4f4f8', 0.6))
box((43.6, BEDY, 2.6), (0.5, 4.6, 4.6), plastic('#8a5a35', 0.5)); box((42.4, BEDY, 2.25), (1.4, 2.6, 0.5), plastic('#ffffff', 0.6), r=True)
BLANKET = box((38.95, BEDY, 2.75), (4.5, 4.6, 1.3), plastic('#3d6be0', 0.7), r=True)
box((42.4, BEDY - 3.6, 1.3), (2.0, 2.0, 2.6), plastic('#c88a50', 0.5)); cyl((42.4, BEDY - 3.6, 3.0), 0.12, 1.0, plastic('#30323a'))
BEDLAMP = emis_mat('#ffd9a0', 0.0, 'bedLamp', base='#fff0d0'); obj('cone24', (42.4, BEDY - 3.6, 3.9), (0.9, 0.9, 1.2), BEDLAMP)
box((34, y6 - 3, 0.32), (9, 7, 0.06), plastic('#d84a4a', 0.8))
box((34, yB - 0.72, 7.5), (4.2, 0.08, 3.0), plastic('#2a2a30')); box((34, yB - 0.76, 7.5), (3.8, 0.06, 2.6), plastic('#7ad1ff', 0.3, 0.8))
box((43.2, y6 + 6.5, 4.0), (2.6, 4.0, 8), plastic('#c88a50', 0.5))                                                  # wardrobe
ROOM = point((40.5, BEDY - 3.0, 7.0), 0, (1.0, 0.78, 0.5), 1.2)
bpy.ops.object.light_add(type='AREA', location=(24.4, wy, 6.5), rotation=(0, math.radians(-80), 0)); WFILL = bpy.context.object; WFILL.data.energy = 0; WFILL.data.size = 5; WFILL.data.color = (0.5, 0.62, 1.0)
bpy.ops.object.light_add(type='AREA', location=(38.0, BEDY - 1.0, 9.0)); BFILL = bpy.context.object; BFILL.data.energy = 0; BFILL.data.size = 4; BFILL.data.color = (0.5, 0.6, 1.0)
bpy.ops.object.light_add(type='AREA', location=(30.0, y6 + 5.0, 9.0), rotation=(0, math.radians(-50), 0)); DFILL = bpy.context.object; DFILL.data.energy = 0; DFILL.data.size = 5; DFILL.data.color = (0.5, 0.6, 1.0)
# house 9: the family's things left on the step (seen once they are gone)
H9 = HOUSES[9]; y9 = H9['y']
CAPK = empty('kidcap', (-20.6, y9 + 1.6, 0.92)); cyl((0, 0, 0.0), 0.62, 0.38, plastic('#2fbf4a', 0.4), parent=CAPK); box((0, -0.72, -0.15), (1.1, 0.85, 0.1), plastic('#2fbf4a', 0.4), parent=CAPK)
CAPK.rotation_euler = (0.25, 0.1, 0.9)
TEDDY = empty('teddy', (-20.7, y9 - 1.6, 0.7)); tb = plastic('#a8723a', 0.7)
box((0, 0, 0.55), (0.9, 0.6, 1.0), tb, parent=TEDDY, r=True); box((0, 0, 1.4), (0.8, 0.7, 0.7), tb, parent=TEDDY, r=True)
for sx in (-1, 1): ball((sx * 0.33, 0.05, 1.8), 0.2, tb, TEDDY); box((sx * 0.6, -0.1, 0.6), (0.3, 0.3, 0.8), tb, parent=TEDDY, r=True)
box((0, -0.36, 1.33), (0.35, 0.1, 0.25), plastic('#f1d9b0', 0.6), parent=TEDDY)
for sx in (-1, 1): box((sx * 0.17, -0.36, 1.52), (0.09, 0.05, 0.09), plastic('#1d1c22', 0.3), parent=TEDDY)
TEDDY.rotation_euler = (0, 0, -1.2)
STEP9 = [CAPK, TEDDY]
bpy.ops.object.light_add(type='AREA', location=(-14.0, y9 - 2.0, 10.0), rotation=(0, math.radians(-40), 0)); FILL9 = bpy.context.object; FILL9.data.energy = 0; FILL9.data.size = 8; FILL9.data.color = (0.55, 0.62, 1.0)

# ---- street lamps (one material per row so they can go out street by street), trees, the sign, the clock tower, the moon
LAMPS = []; LAMP_MATS = []
for k in range(7):
    lm = emis_mat('#ffd27a', 8.0, 'lamp%d' % k); LAMP_MATS.append(lm)
    for sx in (-1, 1):
        y = 3 + k * 34; cyl((sx * 13.2, y, 4.5), 0.3, 9, plastic(C['lampPost'], 0.4)); box((sx * 12.4, y, 9.0), (1.8, 0.4, 0.4), plastic(C['lampPost'], 0.4))
        box((sx * 11.6, y, 8.6), (1.4, 1.4, 0.9), lm)
        LAMPS.append((k, y, point((sx * 11.6, y, 7.6), 900, (1.0, 0.78, 0.45), 0.8)))
for k in range(30):
    side = rnd.choice((-1, 1)); x = side * rnd.uniform(52, 90); y = rnd.uniform(-40, 260)
    box((x, y, 3), (1.6, 1.6, 6), plastic('#7a4a26', 0.6)); box((x, y, 8.5), (7, 7, 6), plastic(rnd.choice(['#3fae3a', '#58c94a', '#2e9a3a']), 0.5), r=True)
arch = plastic('#3d6be0', 0.4)
for sx in (-1, 1): box((sx * 14, -14, 8), (1.6, 1.6, 16), arch)
box((0, -14, 16.2), (30.5, 1.6, 1.2), arch)
SIGN = empty('signPivot', (0, -14, 15.6))
for sx in (-1, 1): box((sx * 9.0, 0, -0.9), (0.18, 0.18, 1.8), plastic('#9aa0aa', 0.3), parent=SIGN)
box((0, 0, -3.4), (22, 0.7, 3.4), plastic('#1d2a6e', 0.4), parent=SIGN, r=True)
text('GLOWMOOR', (0, -0.42, -3.4), 2.3, plastic('#ffd21e', 0.3, 1.6), rot=(math.pi / 2, 0, 0), extrude=0.15, parent=SIGN)
TW = (0.0, 250.0); tw = plastic('#c9b28a', 0.6)
box((TW[0], TW[1], 22), (12, 12, 44), studded('#c9b28a', 0.5, name='tower')); box((TW[0], TW[1], 47), (13.5, 13.5, 1.0), plastic('#7a3a2a'))
for sx in (-1, 1):
    for sy in (-1, 1): box((TW[0] + sx * 5.5, TW[1] + sy * 5.5, 51.5), (1.6, 1.6, 8), tw)
box((TW[0], TW[1], 56), (13.5, 13.5, 1.2), plastic('#7a3a2a')); obj('cone4', (TW[0], TW[1], 61), (10, 10, 9), plastic('#d8453a', 0.4), (0, 0, math.pi / 4))
cyl((TW[0], TW[1] - 6.1, 36), 4.2, 0.3, plastic('#fffaf0', 0.3, 0.6), (math.pi / 2, 0, 0), 40)
cyl((TW[0], TW[1] - 6.05, 36), 4.5, 0.25, plastic('#3a2a1e', 0.4), (math.pi / 2, 0, 0), 40)
for k in range(12):
    a = k / 12 * math.tau; box((TW[0] + 3.5 * math.sin(a), TW[1] - 6.3, 36 + 3.5 * math.cos(a)), (0.3, 0.1, 0.6 if k % 3 == 0 else 0.3), plastic('#1d1c22'), rot=(0, -a, 0))
box((TW[0], TW[1] - 6.35, 37.6), (0.4, 0.15, 3.2), plastic('#1d1c22'))                    # minute hand: 12
box((TW[0], TW[1] - 6.4, 37.1), (0.6, 0.15, 2.2), plastic('#1d1c22'))                     # hour hand: 12 (midnight)
MOON = ball((-180, 420, 160), 22, emis_mat('#f4f1ff', 3.0, 'moon'))
MOON2 = ball((90, -260, 120), 16, emis_mat('#f4f1ff', 3.0, 'moon2'))           # the same moon seen looking the other way (only in 'dark')

# ================================================================== THE CAST =====================================
SKIN = dict(yellow='#ffd23a', light='#f1c79e', tan='#d79b6a', brown='#9a5e3a')
def face_mat(name):
    m = bpy.data.materials.get('face_' + name)
    if m: return m
    m = bpy.data.materials.new('face_' + name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(os.path.join(FACES, name + '.png')); ti.extension = 'CLIP'
    nt.links.new(ti.outputs['Color'], p.inputs['Base Color']); nt.links.new(ti.outputs['Alpha'], p.inputs['Alpha']); p.inputs['Roughness'].default_value = 0.5
    return m
def face_patch(parent, mat, r=0.605, h=1.0, arc=1.7):
    me = bpy.data.meshes.new('face'); bm_ = bmesh.new(); uv = bm_.loops.layers.uv.new(); n = 12; rows = []
    for j in range(2):
        rows.append([bm_.verts.new((r * math.sin(-arc / 2 + arc * i / n), -r * math.cos(-arc / 2 + arc * i / n), -h / 2 + h * j)) for i in range(n + 1)])
    for i in range(n):
        f = bm_.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
        for lp, (u, v) in zip(f.loops, [(i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1)]): lp[uv].uv = (u, v)
    bm_.to_mesh(me); bm_.free(); o = bpy.data.objects.new('face', me); sc.collection.objects.link(o); o.data.materials.append(mat); o.parent = parent
    for p_ in me.polygons: p_.use_smooth = True
    return o
EMOS = ['smile', 'happy', 'blink', 'worried', 'scared', 'shocked', 'sad', 'whisper', 'talk', 'nervous', 'awkward', 'smug']
class Avatar:
    def __init__(s, name, skin, shirt, pants, hat=None, hair=None, extra=None, scale=1.0, hatcol='#e8352c', bun=False):
        s.name = name; s.scale = scale; s.root = empty(name); s.root.scale = (scale, scale, scale); s.waist = empty(name + '.waist', (0, 0, 2.0), s.root)
        sk, sh_, pa = plastic(SKIN.get(skin, skin), 0.42), plastic(shirt, 0.45), plastic(pants, 0.5)
        box((0, 0, 1.0), (2.0, 1.0, 2.0), sh_, parent=s.waist, r=True)
        s.neck = empty(name + '.neck', (0, 0, 2.0), s.waist)
        s.head = obj('cyl32', (0, 0, 0.62), (0.6, 0.6, 1.2), sk, parent=s.neck)
        md = s.head.modifiers.new('bv', 'BEVEL'); md.width = 0.12; md.segments = 4; md.limit_method = 'ANGLE'
        s.headc = empty(name + '.hc', (0, 0, 0.62), s.neck)
        s.faces = {e: face_patch(s.headc, face_mat(e)) for e in EMOS}
        s.arm = {}; s.leg = {}
        for sx, k in ((-1, 'L'), (1, 'R')):
            p_ = empty(name + '.sh' + k, (sx * 1.5, 0, 1.75), s.waist); box((0, 0, -0.75), (0.98, 0.98, 2.0), sh_ if extra == 'sleeves' else sk, parent=p_, r=True)
            if extra != 'sleeves': box((0, 0, 0.0), (1.0, 1.0, 0.7), sh_, parent=p_, r=True)
            s.arm[k] = p_
            q = empty(name + '.hip' + k, (sx * 0.5, 0, 2.0), s.root); box((0, 0, -1.0), (0.98, 0.98, 2.0), pa, parent=q, r=True); s.leg[k] = q
        if extra == 'dress': box((0, 0, 1.45), (2.3, 1.3, 1.0), sh_, parent=s.root, r=True)
        if hat == 'cap':
            cyl((0, 0, 1.25), 0.66, 0.42, plastic(hatcol, 0.4), parent=s.neck); box((0, -0.75, 1.1), (1.2, 0.9, 0.12), plastic(hatcol, 0.4), parent=s.neck)
        if hair:
            hm = plastic(hair, 0.55); box((0, 0.05, 1.3), (1.32, 1.32, 0.34), hm, parent=s.neck, r=True); box((0, 0.42, 0.75), (1.3, 0.5, 1.1), hm, parent=s.neck, r=True)
            if bun: ball((0, 0.55, 1.45), 0.42, hm, s.neck)
        if extra in ('glasses', 'dress'):
            gm = plastic('#1d1c22', 0.3)
            for sx in (-1, 1): cyl((sx * 0.24, -0.66, 0.72), 0.17, 0.05, gm, (math.pi / 2, 0, 0), 16, s.neck)
CAST = dict(you=Avatar('you', 'yellow', '#2f7fe0', '#1f2a55', hat='cap'),
            lady=Avatar('lady', 'light', '#d86aa8', '#d86aa8', hair='#e4e4ea', extra='dress', bun=True),
            dad=Avatar('dad', 'brown', '#ff8f3d', '#2a2a30', hair='#1d1c22'),
            mum=Avatar('mum', 'tan', '#2ed1c4', '#3a3a44', hair='#6a3a1a', extra='sleeves'),
            kid=Avatar('kid', 'yellow', '#ffd84a', '#3d6be0', hat='cap', hatcol='#2fbf4a', scale=0.72),
            res4=Avatar('res4', 'light', '#b066ff', '#2a4a8a', hair='#c8702a'),
            res5=Avatar('res5', 'brown', '#5ccf4a', '#3a3a44', hat='cap', hatcol='#3d6be0'))
BOXP = box((0, 0, 0), (2.2, 1.6, 1.6), plastic('#c8955a', 0.7))
def bulb_box(n=1):
    root = empty('bulbbox'); wht = plastic('#f6f6fa', 0.45); yel = plastic('#ffd21e', 0.3, 0.6)
    for i in range(n):
        box((0, 0, i * 0.95), (1.7, 1.1, 0.9), wht, parent=root, r=True); ball((0, -0.56, i * 0.95 + 0.05), 0.28, yel, root, (1, 0.25, 1.15))
    return root
BULBG = bulb_box(1); STACKS = {n: bulb_box(3) for n in ('res4', 'res5', 'lady')}

# ---- Mister Knock (front = -y): very tall, thin, hunched, with long arms that drag on the road
MK = empty('mk'); HUNCH = 0.18; SH_Z = 10.5 + 7.0 * math.cos(HUNCH); SH_F = 7.0 * math.sin(HUNCH); ARM_C = 16.0; HAND_F = 0.65
coat, dark, skinM = plastic('#2c2838', 0.55), plastic('#1c1924', 0.6), plastic('#3a3446', 0.5)
MKW = empty('mk.waist', (0, 0, 10.5), MK)
box((0, 0, 3.75), (3.6, 1.8, 7.5), coat, parent=MKW, r=True); box((0, 0, -1.6), (3.9, 2.0, 5.2), coat, parent=MKW, r=True)
box((0, -0.95, 4.2), (0.5, 0.1, 5.0), plastic('#4a4258', 0.5), parent=MKW)
MKN = empty('mk.neck', (0, 0, 7.5), MKW)
box((0, 0, 0.5), (1.0, 1.0, 1.2), dark, parent=MKN); box((0, 0, 2.6), (3.0, 2.6, 4.2), skinM, parent=MKN, r=True)
EYEM = emis_mat('#e8f4ff', 26.0, 'mkEye')
for sx in (-1, 1): box((sx * 0.7, -1.32, 2.9), (0.55, 0.1, 0.36), EYEM, parent=MKN)
MKA, MKL = {}, {}
for sx, k in ((-1, 'L'), (1, 'R')):
    a = empty('mk.sh' + k, (sx * 2.3, 0, 7.0), MKW); box((0, 0, 0.1), (1.3, 1.3, 1.3), coat, parent=a, r=True)
    box((0, 0, -7.5), (0.9, 0.9, 15.0), coat, parent=a, r=True); box((0, 0, -16.0), (1.7, 1.3, 2.4), skinM, parent=a, r=True)
    for fx_ in (-0.5, 0.0, 0.5): box((fx_, -0.1, -17.8), (0.35, 0.35, 1.4), skinM, parent=a, r=True)
    MKA[k] = a
    l = empty('mk.hip' + k, (sx * 1.0, 0, 10.5), MK); box((0, 0, -5.25), (1.3, 1.3, 10.5), dark, parent=l, r=True); box((0, -0.45, -10.2), (1.6, 2.6, 0.6), dark, parent=l, r=True)
    MKL[k] = l
# the face at the door at the very end (just the head and the eyes, peering in)
PEEK = empty('peek', (20.9, y6 + 6.4, 5.9)); PEEK.rotation_euler = (0.12, 0, math.atan2(1, 0))
box((0, 0, 0), (3.0, 2.6, 4.2), skinM, parent=PEEK, r=True)
PEEKEYE = emis_mat('#e8f4ff', 0.0, 'peekEye')
for sx in (-1, 1): box((sx * 0.7, -1.32, 0.3), (0.55, 0.1, 0.36), PEEKEYE, parent=PEEK)

# ================================================================== LIGHT + SKY ===================================
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['From Min'].default_value = -0.2; rm.inputs['From Max'].default_value = 1.0
nt.links.new(sep.outputs['Z'], rm.inputs['Value'])
def ramp(stops):
    r_ = nt.nodes.new('ShaderNodeValToRGB'); el = r_.color_ramp.elements; el[0].position, el[0].color = stops[0][0], (*hexc(stops[0][1]), 1); el[1].position, el[1].color = stops[-1][0], (*hexc(stops[-1][1]), 1)
    for p_, c_ in stops[1:-1]: e = el.new(p_); e.color = (*hexc(c_), 1)
    nt.links.new(rm.outputs['Result'], r_.inputs['Fac']); return r_
SKY = dict(dusk=ramp([(0.0, '#ff8a6a'), (0.3, '#9a5ac8'), (1.0, '#262a7a')]), night=ramp([(0.0, '#4a4ad8'), (0.35, '#3030b0'), (1.0, '#1a1a6a')]),
           day=ramp([(0.0, '#bfe8ff'), (0.5, '#6ec2ff'), (1.0, '#2f8ae8')]))
vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 300; nt.links.new(tc.outputs['Generated'], vo.inputs['Vector'])
sr = nt.nodes.new('ShaderNodeMapRange'); sr.inputs['From Min'].default_value = 0.0; sr.inputs['From Max'].default_value = 0.05; sr.inputs['To Min'].default_value = 4.0; sr.inputs['To Max'].default_value = 0.0; sr.clamp = True
nt.links.new(vo.outputs['Distance'], sr.inputs['Value'])
mix = [nt.nodes.new('ShaderNodeMix') for _ in range(3)]
for m_ in mix: m_.data_type = 'RGBA'
nt.links.new(SKY['dusk'].outputs['Color'], mix[0].inputs[6]); nt.links.new(SKY['night'].outputs['Color'], mix[0].inputs[7])
nt.links.new(mix[0].outputs[2], mix[1].inputs[6]); nt.links.new(SKY['day'].outputs['Color'], mix[1].inputs[7])
mix[2].blend_type = 'ADD'; nt.links.new(mix[1].outputs[2], mix[2].inputs[6]); nt.links.new(sr.outputs['Result'], mix[2].inputs[7])
nt.links.new(mix[2].outputs[2], bg.inputs['Color']); nt.links.new(bg.outputs[0], out.inputs['Surface'])
def sun(name, col, energy, elev, rot):
    bpy.ops.object.light_add(type='SUN'); s_ = bpy.context.object; s_.name = name; s_.data.energy = energy; s_.data.color = col; s_.data.angle = math.radians(2)
    s_.rotation_euler = (math.radians(90 - elev), 0, math.radians(rot)); return s_
SUN = sun('sun', (1.0, 0.62, 0.35), 0.0, 9, 210); MOONL = sun('moonlight', (0.6, 0.66, 1.0), 0.0, 32, 255)
TODS = dict(dusk=dict(m=(0, 0), sun=1.8, scol=(1.0, 0.5, 0.55), selev=3, moon=1.8, bg=1.1, stars=0.6),
            night=dict(m=(1, 0), sun=0.0, scol=(1, 1, 1), selev=20, moon=4.2, bg=1.35, stars=1.0),
            day=dict(m=(1, 1), sun=4.6, scol=(1.0, 0.95, 0.86), selev=38, moon=0.0, bg=1.0, stars=0.0))

# ================================================================== ANIMATION ====================================
def ss(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)
def lerp(a, c, u): return a + (c - a) * u
def L3(a, c, u): return tuple(lerp(a[i], c[i], u) for i in range(len(a)))
def face_dir(dx, dy): return math.atan2(dx, -dy)
HIDE = (0.0, -400.0, -200.0)
SCHED = {n: [] for n in CAST}
s_ = lambda n, t0, t1, fn: SCHED[n].append((t0, t1, fn))
def walk_line(p0, p1, t0, t1, emo='smile', act='walk', after='idle', **k):
    yaw = face_dir(p1[0] - p0[0], p1[1] - p0[1])
    def fn(t):
        u = (t - t0) / max(0.01, t1 - t0)
        return dict(pos=L3(p0, p1, min(max(u, 0), 1)), yaw=yaw, act=act if 0 <= u < 1 else after, emo=emo, **k)
    return fn
y4 = HOUSES[4]['y']
# dusk: the family of house 9 waves goodnight under their porch light
s_('dad', *sh['row'], lambda t: dict(pos=(-20.6, y9 - 2.6, 0.7), yaw=face_dir(1, 0.15), act='wave', emo='happy'))
s_('mum', *sh['row'], lambda t: dict(pos=(-20.6, y9 + 2.6, 0.7), yaw=face_dir(1, -0.1), act='idle', emo='smile'))
s_('kid', *sh['row'], lambda t: dict(pos=(-19.4, y9 + 0.2, 0.7), yaw=face_dir(1, 0), act='wave', emo='happy'))
# you arrive with a moving box
s_('you', *sh['arrive'], walk_line((14.5, y6 - 16, 0.36), (16.0, y6 - 4, 0.36), sh['arrive'][0], sh['arrive'][1] + 0.2, emo='happy', act='carrywalk', after='carry', prop=('box', True)))
GIVE_Y = y6 + 9.0
s_('you', *sh['give'], lambda t: dict(pos=(15.6, GIVE_Y - 2.6, 0.36), yaw=face_dir(-0.55, 1), act='give' if t > b['hands'] else 'idle', emo='smile' if t < b['bulbs1'] else 'happy', prop=('bulbs', t > b['bulbs1'] + 0.2)))
s_('lady', *sh['give'], lambda t: dict(pos=(15.6, GIVE_Y + 2.6, 0.36), yaw=face_dir(-0.55, -1), act='give' if t < b['bulbs1'] + 0.3 else 'idle', emo='worried', prop=('bulbs', t <= b['bulbs1'] + 0.2)))
s_('you', *sh['whisper'], lambda t: dict(pos=(15.6, GIVE_Y - 2.6, 0.36), yaw=face_dir(0, 1), act='carry', emo='smile', prop=('bulbs', True)))
s_('lady', *sh['whisper'], lambda t: dict(pos=(15.6, GIVE_Y + 2.2, 0.36), yaw=face_dir(-0.6, -1), act='whisper', emo='talk' if (b['if'] < t < b['dont'] - 0.3 and math.sin(t * 22) > 0) else 'whisper', lean=14))
s_('you', *sh['never'], lambda t: dict(pos=(15.6, GIVE_Y - 2.6, 0.36), yaw=face_dir(0, 1), act='carry', emo='nervous', prop=('bulbs', True)))
s_('lady', *sh['never'], lambda t: dict(pos=(15.6, GIVE_Y + 2.2, 0.36), yaw=face_dir(-0.6, -1), act='whisper', emo='talk' if (t < b['at'] - 0.4 and math.sin(t * 22) > 0) else 'whisper', lean=14))
# in bed (lying on your back, head to the back wall)
BED_POS = (37.4, BEDY, 2.45); BED_YAW = -math.pi / 2; LIE = -math.pi / 2
s_('you', *sh['hear'], lambda t: dict(pos=BED_POS, yaw=BED_YAW, tilt=LIE, act='lie', emo='worried' if t < b['hear'] + 0.2 else 'scared', look=0.0))
s_('you', *sh['blinds'], lambda t: dict(pos=(25.6, wy + 0.6, 0.3), yaw=face_dir(-1, -0.15), act='peek', emo='scared' if t > b['see'] else 'worried'))
# the morning: nobody talks about it; everyone carries home more light bulbs
s_('lady', *sh['morning'], walk_line((-15.0, y9 - 18, 0.36), (-15.0, y9 + 16, 0.36), sh['morning'][0] - 0.4, sh['morning'][1] + 1.2, emo='awkward', whistle=True))
s_('res4', *sh['morning'], walk_line((-15.6, y9 + 14, 0.36), (-15.6, y9 - 16, 0.36), sh['morning'][0], sh['morning'][1] + 1.4, emo='nervous'))
s_('res4', *sh['bulbs'], walk_line((14.6, 30, 0.36), (14.6, 58, 0.36), sh['bulbs'][0] - 0.6, sh['bulbs'][1] + 1.2, emo='awkward', act='carrywalk', prop=('stack_res4', True)))
s_('res5', *sh['bulbs'], walk_line((16.4, 22, 0.36), (16.4, 50, 0.36), sh['bulbs'][0] - 0.6, sh['bulbs'][1] + 1.2, emo='nervous', act='carrywalk', prop=('stack_res5', True)))
s_('lady', *sh['bulbs'], walk_line((15.2, 12, 0.36), (15.2, 40, 0.36), sh['bulbs'][0] - 0.6, sh['bulbs'][1] + 1.2, emo='worried', act='carrywalk', prop=('stack_lady', True)))
# that night: you check your porch light, it's on, you smile and go to bed... then the knocking
s_('you', *sh['check'], lambda t: dict(pos=(17.4, y6 + 3.0, 0.36), yaw=face_dir(5.0, 3.0), act='idle', emo='worried', headP=-0.3))
s_('you', *sh['smile'], lambda t: dict(pos=(19.4, y6 + 3.6, 0.7), yaw=face_dir(-1, -0.2), act='idle', emo='happy'))
s_('you', *sh['bed'], lambda t: dict(pos=BED_POS, yaw=BED_YAW, tilt=LIE, act='lie', emo='happy' if t < b['bed'] + 0.25 else 'blink'))
s_('you', *sh['stairs'], lambda t: dict(pos=BED_POS, yaw=BED_YAW, tilt=LIE, act='lie', emo='scared', shiver=True))

def held_prop(name, t):
    for n, av in CAST.items():
        for (t0, t1, fn) in SCHED[n]:
            if t0 <= t < t1:
                d = fn(t); p = d.get('prop')
                if p and p[0] == name and p[1]: return av, d
    return None, None
def pose(act, t, d):
    P = dict(waist=0.0, armL=0.0, armR=0.0, armLz=0.0, armRz=0.0, legL=0.0, legR=0.0, headY=0.0, headP=0.0, bob=0.0)
    br = math.sin(t * 2.2) * 0.03
    P['armL'], P['armR'] = -br, br
    if act in ('walk', 'carrywalk'):
        ph = t * 2 * math.pi * 1.9; P['legL'], P['legR'] = math.sin(ph) * 0.62, -math.sin(ph) * 0.62
        P['armL'], P['armR'] = -math.sin(ph) * 0.55, math.sin(ph) * 0.55; P['bob'] = abs(math.cos(ph)) * 0.18
    if act in ('carry', 'carrywalk'): P['armL'] = P['armR'] = -1.05
    if act == 'give': P['armR'] = -1.45; P['armL'] = -0.2
    if act == 'wave': P['armR'] = -2.7 + math.sin(t * 11) * 0.35; P['armRz'] = math.sin(t * 11) * 0.3
    if act == 'whisper': P['armR'] = -2.3; P['armRz'] = 0.55; P['headY'] = 0.25
    if act == 'peek': P['armL'] = P['armR'] = -1.75; P['armLz'], P['armRz'] = -0.25, 0.25; P['headP'] = 0.05
    if act == 'lie': P['armL'] = P['armR'] = 0.0
    if d.get('whistle'): P['headY'] = 0.45 * math.sin(t * 1.3)
    if d.get('look') is not None: P['headY'] = d['look']
    if d.get('headP') is not None: P['headP'] = d['headP']
    if d.get('shiver'): P['headY'] += math.sin(t * 40) * 0.03; P['armL'] += math.sin(t * 37) * 0.04; P['armR'] -= math.sin(t * 41) * 0.04
    P['waist'] += math.radians(d.get('lean', 0))
    return P

# ---- Mister Knock: where he is, which way he faces, what his arms do
def knock_angle(h):
    """forward arm angle (from straight down) that puts the knuckles at height h; returns (theta, forward reach from the root)"""
    lo, hi = 0.0, 1.5
    for _ in range(40):
        th = (lo + hi) / 2; z = SH_Z - ARM_C * math.cos(th) + HAND_F * math.sin(th)
        if z < h: lo = th
        else: hi = th
    th = (lo + hi) / 2; return th, SH_F + ARM_C * math.sin(th) + HAND_F * math.cos(th)
TH1, R1 = knock_angle(9.0)           # the sign post
TH2, R2 = knock_angle(5.4)           # door 9
K1POS = (-14.0 + 2.3, -14.8 - R1 - 0.02, math.pi)                  # facing +y, right hand (world -x side) on the left post
DOOR9_X = H9['fx'] + 0.15 + 0.175                                   # front face of door 9
K2POS = (DOOR9_X + R2 + 0.02, y9 + 0.5 + 2.3, 1.5 * math.pi)        # facing -x, right hand at y9 + 0.5
WALK = [(sh['blinds'][0], K1POS[0], K1POS[1]), (sh['reveal'][0], -4.0, 2.0), (sh['lamps'][0], -4.0, 22.0), (sh['arms'][0], -4.0, 44.0),
        (sh['past'][0], -4.0, 72.0), (sh['nolook'][0], -4.0, 108.0), (sh['nine'][0], -4.0, 128.0), (b['nine'] + 0.6, -6.5, 150.0), (sh['flicker'][0] - 0.1, K2POS[0], K2POS[1])]
DARKWALK = [(sh['dark'][0], 1.5, 4.0), (sh['dark'][1], 1.5, 18.0)]
def path_at(t, P):
    for i in range(len(P) - 1):
        if P[i][0] <= t <= P[i + 1][0]:
            u = (t - P[i][0]) / max(1e-6, P[i + 1][0] - P[i][0]); return lerp(P[i][1], P[i + 1][1], u), lerp(P[i][2], P[i + 1][2], u)
    return None
def knock_pull(t, ks):
    """0 = knuckles on the surface, 1 = drawn back; a quick strike at each knock time"""
    g = 1.0
    for tk in ks:
        if tk - 0.14 <= t < tk: g = min(g, 1 - ss((t - tk + 0.14) / 0.14))
        elif tk <= t < tk + 0.2: g = min(g, ss((t - tk) / 0.2))
    return g
def mk_state(t):
    """dict(x, y, yaw, moving, armL, armR (local angles), headY) or None"""
    drag = lambda: 0.37 - HUNCH
    if sh['knock1'][0] - 0.05 <= t < sh['blinds'][0]:
        ks = (b['k1'], b['k2'], b['k3']); armR = -(TH1 - 0.1 * knock_pull(t, ks)) - HUNCH
        return dict(x=K1POS[0], y=K1POS[1], yaw=K1POS[2], moving=False, armL=drag(), armR=armR, headY=0.0)
    if sh['blinds'][0] <= t < sh['flicker'][0] - 0.1:
        x, y = path_at(t, WALK); y2 = path_at(min(t + 0.05, sh['flicker'][0] - 0.1001), WALK)
        yaw = math.pi
        if t > b['nine'] + 0.6: yaw = lerp(math.pi, 1.5 * math.pi, ss((t - b['nine'] - 0.6) / (sh['flicker'][0] - 0.1 - b['nine'] - 0.6)))
        return dict(x=x, y=y, yaw=yaw, moving=True, armL=drag(), armR=drag(), headY=0.0)
    if sh['flicker'][0] - 0.1 <= t < sh['gone'][0]:
        ks = (b['k4'], b['k5'], b['k6']); wgt = ss((t - (b['k4'] - 0.75)) / 0.45) * (1 - ss((t - (b['k6'] + 0.45)) / 0.5))
        kn = -(TH2 - 0.1 * knock_pull(t, ks)) - HUNCH; armR = lerp(drag(), kn, wgt)
        return dict(x=K2POS[0], y=K2POS[1], yaw=K2POS[2], moving=False, armL=drag(), armR=armR, headY=0.0)
    if sh['dark'][0] <= t < sh['dark'][1]:
        x, y = path_at(t, DARKWALK); return dict(x=x, y=y, yaw=math.pi, moving=True, armL=drag(), armR=drag(), headY=0.0)
    return None

# ---- bake everything per frame
frames = list(range(NF)); ts = [f / FPS for f in frames]
def bake_xyz(o, path, vals, interp='LINEAR'):
    for i in range(3): TP.keys(o, path, i, frames, [v[i] for v in vals], interp)
for n, av in CAST.items():
    LOC, ROT, W_, AL, AR, LL, LR, HY, HP, EMO = [], [], [], [], [], [], [], [], [], []
    for t in ts:
        d = None
        for (t0, t1, fn) in SCHED[n]:
            if t0 <= t < t1: d = fn(t); break
        if d is None: LOC.append(HIDE); ROT.append((0, 0, 0)); W_.append(0); AL.append((0, 0, 0)); AR.append((0, 0, 0)); LL.append(0); LR.append(0); HY.append(0); HP.append(0); EMO.append('smile'); continue
        P = pose(d['act'], t, d); x, y, z = d['pos']
        LOC.append((x, y, z + P['bob'])); ROT.append((d.get('tilt', 0.0), 0, d['yaw'])); W_.append(P['waist'])
        AL.append((P['armL'], 0, P['armLz'])); AR.append((P['armR'], 0, P['armRz'])); LL.append(P['legL']); LR.append(P['legR']); HY.append(P['headY']); HP.append(P['headP'])
        e = d['emo']
        if e in ('smile', 'happy', 'worried', 'nervous', 'awkward', 'sad') and (t * 0.37 + len(n) * 0.13) % 1.0 < 0.05: e = 'blink'
        EMO.append(e)
    bake_xyz(av.root, 'location', LOC); bake_xyz(av.root, 'rotation_euler', ROT)
    TP.keys(av.waist, 'rotation_euler', 0, frames, W_)
    for k, A in (('L', AL), ('R', AR)): bake_xyz(av.arm[k], 'rotation_euler', A)
    TP.keys(av.leg['L'], 'rotation_euler', 0, frames, LL); TP.keys(av.leg['R'], 'rotation_euler', 0, frames, LR)
    TP.keys(av.neck, 'rotation_euler', 2, frames, HY); TP.keys(av.neck, 'rotation_euler', 0, frames, HP)
    for e, fo in av.faces.items():
        ch = [(f, 0.0 if EMO[f] == e else 1.0) for f in frames if f == 0 or EMO[f] != EMO[f - 1]]
        TP.keys(fo, 'hide_render', 0, [c[0] for c in ch], [c[1] for c in ch], 'CONSTANT')
def bake_prop(o, name, local=(0, -0.7, 0.0)):
    V, R = [], []
    for t in ts:
        av, d = held_prop(name, t)
        if av is None: V.append(HIDE); R.append((0, 0, 0)); continue
        P = pose(d['act'], t, d); x, y, z = d['pos']; yaw = d['yaw']
        M = Matrix.Translation((x, y, z + P['bob'])) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Translation((0, 0, 2.0)) @ Matrix.Rotation(P['waist'], 4, 'X') \
            @ Matrix.Translation((1.5, 0, 1.75)) @ Matrix.Rotation(P['armR'], 4, 'X') @ Matrix.Translation((-1.5 if d['act'] in ('carry', 'carrywalk') else 0, -0.05, -2.1))
        p_ = M @ Vector(local); V.append(tuple(p_)); R.append((0, 0, yaw))
    bake_xyz(o, 'location', V); bake_xyz(o, 'rotation_euler', R)
bake_prop(BOXP, 'box', (0, -0.9, -0.55)); bake_prop(BULBG, 'bulbs', (0, -0.75, -0.2))
for n, st in STACKS.items(): bake_prop(st, 'stack_' + n, (0, -0.95, -0.75))

# Mister Knock: leg phase from the distance covered, knuckles dragging, footfalls for the sound
ML, MR, MLEG, MARM, MHEAD, MB = [], [], [[], []], [[], []], [], []; dist = 0.0; prevp = None; STEPS = []; STRIDE = 2 * 10.5 * math.sin(0.42)
for t in ts:
    s = mk_state(t)
    if s is None:
        ML.append((0, -600, -300)); MR.append((0, 0, 0)); MLEG[0].append(0); MLEG[1].append(0); MARM[0].append(0); MARM[1].append(0); MHEAD.append(0); MB.append(0)
        prevp = None; continue
    if prevp is not None and s['moving']:
        d_ = math.hypot(s['x'] - prevp[0], s['y'] - prevp[1])
        if int((dist + d_) / (STRIDE / 2)) > int(dist / (STRIDE / 2)): STEPS.append(round(t, 3))
        dist += d_
    prevp = (s['x'], s['y']); ph = dist / (STRIDE / 2) * math.pi
    mv = 1.0 if s['moving'] else 0.0
    ML.append((s['x'], s['y'], abs(math.sin(ph)) * 0.35 * mv)); MR.append((0.03 * math.sin(ph) * mv, 0, s['yaw']))
    MLEG[0].append(math.sin(ph) * 0.42 * mv); MLEG[1].append(-math.sin(ph) * 0.42 * mv)
    MARM[0].append(s['armL'] + 0.05 * math.sin(ph) * mv); MARM[1].append(s['armR'] - 0.05 * math.sin(ph) * mv)
    MHEAD.append(s['headY'] + 0.04 * math.sin(ph * 0.5) * mv); MB.append(HUNCH + 0.03 * math.sin(ph * 2) * mv)
bake_xyz(MK, 'location', ML); bake_xyz(MK, 'rotation_euler', MR); TP.keys(MKW, 'rotation_euler', 0, frames, MB)
TP.keys(MKL['L'], 'rotation_euler', 0, frames, MLEG[0]); TP.keys(MKL['R'], 'rotation_euler', 0, frames, MLEG[1])
TP.keys(MKA['L'], 'rotation_euler', 0, frames, MARM[0]); TP.keys(MKA['R'], 'rotation_euler', 0, frames, MARM[1])
TP.keys(MKN, 'rotation_euler', 2, frames, MHEAD)

# the sign: a damped pendulum (theta'' = -(g/L) sin theta - c theta'), kicked by each knock on its post
th, om, TH = 0.0, 0.0, []; kicks = {F(b['k1']): 0.55, F(b['k2']): 0.55, F(b['k3']): 0.6}
for f in frames:
    om += kicks.get(f, 0.0)
    for _ in range(4): om += (-(9.81 / 3.4) * math.sin(th) - 0.7 * om) / (FPS * 4); th += om / (FPS * 4)
    TH.append(th + 0.02 * math.sin(f / FPS * 1.3))
TP.keys(SIGN, 'rotation_euler', 0, frames, TH)
# doors: open at dusk for the family; door 9 rattles on each knock (damped spring) then opens by itself; yours rattles at the end and creaks open
def rattle(t, ks, amp=0.05):
    v = 0.0
    for tk in ks:
        if 0 <= t - tk < 0.5: v += amp * math.sin((t - tk) * 55) * math.exp(-(t - tk) * 9)
    return v
for num, H in HOUSES.items():
    side = H['side']; A = []
    for t in ts:
        a = 0.0
        if num == 9:
            if sh['row'][0] <= t < sh['row'][1]: a = 1.25
            a += rattle(t, (b['k4'], b['k5'], b['k6']))
            if t >= b['opens'] - 0.1: a = 1.35 * ss((t - b['opens'] + 0.1) / 1.3) + 0.04 * math.sin((t - b['opens']) * 6) * math.exp(-(t - b['opens']) * 2) * (t < b['opens'] + 2)
        if num == 6:
            if sh['arrive'][0] <= t < sh['give'][0]: a = 1.0
            a += rattle(t, (b['k7'], b['k8'], b['k9']), 0.04)
            if t >= b['k9'] + 0.35: a += 0.95 * ss((t - b['k9'] - 0.35) / 1.1)
        A.append(-side * a)
    TP.keys(H['door'], 'rotation_euler', 2, frames, A)
for o in STEP9: TP.keys(o, 'location', 2, [0, F(sh['gone'][0])], [-300.0 + o.location.z, o.location.z], 'CONSTANT')

# lights. porch lights: on at dusk and night, off by day, out street by street when the power fails; house 9's flickers and dies
T_POWER = b['out2'] - 0.35
def wave_t(y): return T_POWER + (y + 20.0) / 230.0 * 0.95
rngf = random.Random(5)
FLICK = []                                                     # house 9's bulb, per frame: 1 = full, 0 = off
for t in ts:
    if t < b['flickers'] - 0.05: FLICK.append(1.0)
    elif t < b['out1']:
        u = (t - b['flickers']) / (b['out1'] - b['flickers'])
        FLICK.append(0.0 if rngf.random() < 0.25 + 0.5 * u else rngf.uniform(0.35, 1.0))
    else: FLICK.append(0.0)
for num, H in HOUSES.items():
    tw_ = wave_t(H['yd'])
    def porch(t):
        if tod(shot_at(t)[1]) == 'day': return 0.0
        if num == 9:
            return FLICK[min(F(t), NF - 1)] if t < sh['morning'][0] else 0.0
        if t >= tw_: return 0.0
        if tw_ - 0.12 <= t < tw_ - 0.06: return 0.15                 # a last flicker as the power fails
        return 1.0
    V = [porch(t) for t in ts]
    ch = [f for f in frames if f == 0 or V[f] != V[f - 1]]
    key_emis(H['porchmat'], ch, [14.0 * V[f] for f in ch]); TP.keys(H['plight'].data, 'energy', 0, ch, [260.0 * V[f] for f in ch], 'CONSTANT')
    def win(t):
        nm = shot_at(t)[1]
        if num == 9 and t >= sh['flicker'][0]: return 0.0
        return 4.0 if nm in DUSK + COZY else 0.0
    Wv = [win(t) for t in ts]; ch = [f for f in frames if f == 0 or Wv[f] != Wv[f - 1]]
    key_emis(H['win'], ch, [Wv[f] for f in ch])
for k, lm in enumerate(LAMP_MATS):
    y = 3 + k * 34; tw_ = wave_t(y)
    V = [0.0 if (tod(shot_at(t)[1]) == 'day' or t >= tw_) else (0.15 if tw_ - 0.12 <= t < tw_ - 0.06 else 1.0) for t in ts]
    ch = [f for f in frames if f == 0 or V[f] != V[f - 1]]
    key_emis(lm, ch, [8.0 * V[f] for f in ch])
    for (kk, yy, L) in LAMPS:
        if kk == k: TP.keys(L.data, 'energy', 0, ch, [900.0 * V[f] for f in ch], 'CONSTANT')
# inside house 6: the bedside lamp is on for "go to bed" until the power fails; cool moonlight fills otherwise
t6 = wave_t(y6)
TP.keys(ROOM.data, 'energy', 0, [0, F(sh['bed'][0]), F(t6)], [0, 1400, 0], 'CONSTANT'); key_emis(BEDLAMP, [0, F(sh['bed'][0]), F(t6)], [0, 3.0, 0])
TP.keys(WFILL.data, 'energy', 0, [0, F(sh['blinds'][0]), F(sh['reveal'][0])], [0, 250, 0], 'CONSTANT')
TP.keys(BFILL.data, 'energy', 0, [0, F(sh['hear'][0]), F(sh['knock1'][0]), F(sh['stairs'][0])], [0, 160, 0, 160], 'CONSTANT')
TP.keys(DFILL.data, 'energy', 0, [0, F(sh['door6'][0])], [0, 650], 'CONSTANT')
TP.keys(FILL9.data, 'energy', 0, [0, F(sh['knock2'][0]), F(sh['morning'][0])], [0, 700, 0], 'CONSTANT')
key_emis(PEEKEYE, [0, F(b['k9'] + 0.9)], [0.0, 26.0])
TP.keys(PEEK, 'location', 2, [0, F(sh['door6'][0])], [-300.0, PEEK.location.z], 'CONSTANT')
TP.keys(MOON2, 'location', 2, [0, F(sh['dark'][0]), F(sh['dark'][1])], [-500.0, MOON2.location.z, -500.0], 'CONSTANT')
# time of day
tod_frames, tod_vals = [], []; prev = None
for f, t in zip(frames, ts):
    k = tod(shot_at(t)[1])
    if k != prev: tod_frames.append(f); tod_vals.append(TODS[k]); prev = k
for i in range(2): TP.keys(nt, 'nodes["%s"].inputs[0].default_value' % mix[i].name, 0, tod_frames, [v['m'][i] for v in tod_vals], 'CONSTANT')
TP.keys(nt, 'nodes["%s"].inputs[0].default_value' % mix[2].name, 0, tod_frames, [v['stars'] for v in tod_vals], 'CONSTANT')
TP.keys(nt, 'nodes["Background"].inputs[1].default_value', 0, tod_frames, [v['bg'] for v in tod_vals], 'CONSTANT')
TP.keys(SUN.data, 'energy', 0, tod_frames, [v['sun'] for v in tod_vals], 'CONSTANT')
for i in range(3): TP.keys(SUN.data, 'color', i, tod_frames, [v['scol'][i] for v in tod_vals], 'CONSTANT')
TP.keys(SUN, 'rotation_euler', 0, tod_frames, [math.radians(90 - v['selev']) for v in tod_vals], 'CONSTANT')
TP.keys(MOONL.data, 'energy', 0, tod_frames, [v['moon'] for v in tod_vals], 'CONSTANT')

# ================================================================== CAMERA ======================================
def mk_root(t):
    s = mk_state(t)
    if s is None: return Vector((0, 0, 0))
    return Vector((s['x'], s['y'], 0.0))
def mk_head(t):
    s = mk_state(t)
    if s is None: return Vector((0, 0, 0))
    return Vector((s['x'], s['y'], 0)) + Matrix.Rotation(s['yaw'], 3, 'Z') @ Vector((0, -SH_F - 0.4, 20.6))
def resolve(v, t):
    if isinstance(v, str):
        if v.startswith('mkhead'): return mk_head(t) + Vector(tuple(float(c) for c in v[7:].split(','))) if len(v) > 6 else mk_head(t)
        if v.startswith('mk:'): return mk_root(t) + Vector(tuple(float(c) for c in v[3:].split(',')))
    return Vector(v)
yd9, yd6 = H9['yd'], H6['yd']
CAMS = {
  'sign':    [(0, (0, -62, 18), (0, 40, 8), 22), (1, (0, -38, 11), (0, 40, 8), 24)],
  'row':     [(0, (6, y9 - 26, 6), (-21, y9 + 1, 4.5), 24), (1, (4, y9 - 18, 5.5), (-21, y9 + 1, 4.2), 26)],
  'arrive':  [(0, (19.0, y6 + 3, 5.2), (15.0, y6 - 12, 4.2), 26), (1, (19.0, y6 + 1, 5.1), (15.6, y6 - 6, 4.4), 28)],
  'give':    [(0, (2.0, GIVE_Y, 5.6), (15.6, GIVE_Y, 4.2), 22), (1, (3.4, GIVE_Y, 5.4), (15.6, GIVE_Y, 4.3), 24)],
  'whisper': [(0, (12.6, GIVE_Y - 2.6, 4.9), (15.6, GIVE_Y + 2.2, 4.8), 30), (1, (12.9, GIVE_Y - 2.0, 4.9), (15.6, GIVE_Y + 2.2, 4.9), 34)],
  'never':   [(0, (11.6, GIVE_Y + 1.6, 5.4), (15.6, GIVE_Y - 2.6, 4.8), 34), (1, (12.2, GIVE_Y + 1.0, 5.3), (15.6, GIVE_Y - 2.6, 4.8), 40)],
  'tower':   [(0, (2, TW[1] - 46, 6), (0, TW[1], 38), 26), (1, (1.5, TW[1] - 36, 8), (0, TW[1], 42), 28)],
  'quiet':   [(0, (0, TW[1] - 14, 52), (0, 70, 0), 24), (1, (0, TW[1] - 24, 44), (0, 70, 0), 24)],
  'hear':    [(0, (39.6, BEDY - 2.8, 8.4), (42.0, BEDY, 2.7), 26), (1, (40.0, BEDY - 2.4, 8.0), (42.0, BEDY, 2.7), 30)],
  'knock1':  [(0, (3.0, -22.0, 3.5), (-9.0, -14.0, 10.0), 20), (1, (2.6, -21.4, 3.6), (-9.0, -14.0, 10.4), 21)],
  'blinds':  [(0, (17.0, wy + 2.0, 6.4), (25.6, wy + 0.6, 5.3), 30), (1, (17.8, wy + 1.6, 6.2), (25.6, wy + 0.6, 5.3), 36)],
  'reveal':  [(0, (6, 44, 1.6), 'mkhead,0,0,-2', 18), (1, (6.5, 46, 1.4), 'mkhead,0,0,-1', 18)],
  'lamps':   [(0, (14, -10, 2.5), (-6, 34, 10), 22), (1, (14, -6, 2.5), (-6, 38, 10), 22)],
  'arms':    [(0, 'mk:5.5,9,1.0', 'mk:-2,0,1.5', 20), (1, 'mk:5.0,9,1.1', 'mk:-2,0,1.8', 20)],
  'past':    [(0, 'mk:22,-14,8', 'mk:0,4,11', 20), (1, 'mk:22,-12,8', 'mk:0,6,11', 20)],
  'nolook':  [(0, 'mk:-13,15,13', 'mk:0,0,16.5', 24), (1, 'mk:-12.4,15.4,13', 'mk:0,0,16.8', 26)],
  'nine':    [(0, (-8, yd9 - 12, 3.0), (-23, yd9 + 0.5, 6.0), 24), (1, (-9, yd9 - 10, 3.2), (-23, yd9 + 0.5, 6.0), 26)],
  'flicker': [(0, (-17.5, yd9 - 4.2, 7.0), (-22.6, yd9, 8.7), 30), (1, (-17.8, yd9 - 3.6, 7.1), (-22.6, yd9, 8.7), 34)],
  'knock2':  [(0, (-14.5, yd9 - 6.5, 3.6), (-22.6, yd9 + 0.4, 5.4), 24), (1, (-15, yd9 - 6.0, 3.7), (-22.6, yd9 + 0.4, 5.4), 26)],
  'opens':   [(0, (-11, yd9 - 9, 2.8), (-23, yd9 + 0.5, 5.5), 22), (1, (-12, yd9 - 7.5, 2.9), (-23, yd9 + 0.5, 5.2), 24)],
  'gone':    [(0, (-6, yd9 - 14, 5.0), (-23, yd9 + 0.5, 3.5), 22), (1, (-9, yd9 - 10, 4.4), (-22, yd9 + 0.5, 2.8), 24)],
  'morning': [(0, (-2, yd9 - 18, 5.0), (-20, yd9 + 1, 3.0), 22), (1, (-3, yd9 - 15, 4.8), (-20, yd9 + 1, 3.0), 24)],
  'bulbs':   [(0, (9.5, 66, 4.6), (15.4, 44, 4.0), 24), (1, (9.8, 70, 4.6), (15.4, 50, 4.0), 24)],
  'check':   [(0, (21.4, y6 + 6.2, 1.2), (17.4, y6 + 3.0, 5.4), 20), (1, (21.3, y6 + 6.3, 1.3), (17.4, y6 + 3.0, 5.8), 22)],
  'on':      [(0, (18.6, yd6 - 3.4, 7.2), (22.4, yd6, 8.8), 30), (1, (18.8, yd6 - 3.0, 7.3), (22.4, yd6, 8.8), 34)],
  'smile':   [(0, (14.2, y6 + 2.4, 4.9), (19.4, y6 + 3.6, 4.6), 32), (1, (14.6, y6 + 2.5, 4.9), (19.4, y6 + 3.6, 4.6), 36)],
  'bed':     [(0, (37.0, BEDY - 3.4, 8.6), (41.2, BEDY, 2.6), 22), (1, (37.6, BEDY - 3.0, 8.2), (41.4, BEDY, 2.6), 24)],
  'power':   [(0, (0, TW[1] - 14, 52), (0, 60, 0), 24), (1, (0, TW[1] - 20, 47), (0, 60, 0), 24)],
  'dark':    [(0, (3, 120, 4.5), (0, 20, 12), 22), (1, (3, 116, 4.5), (0, 20, 12), 24)],
  'stairs':  [(0, (40.2, BEDY - 2.2, 7.8), (42.0, BEDY, 2.7), 32), (1, (40.6, BEDY - 1.8, 7.3), (42.0, BEDY, 2.7), 40)],
  'door6':   [(0, (33.0, y6 + 9.0, 5.6), (23.0, yd6, 4.8), 24), (1, (31.6, y6 + 8.6, 5.5), (23.0, yd6 - 0.4, 5.2), 26)],
}
def cam_at(t):
    k, name, s0, s1 = shot_at(t); K = CAMS[name]; u = ss((t - s0) / max(0.01, s1 - s0)) if len(K) > 1 else 0.0
    p = resolve(K[0][1], t).lerp(resolve(K[-1][1], t), u); l = resolve(K[0][2], t).lerp(resolve(K[-1][2], t), u); lens = lerp(K[0][3], K[-1][3], u)
    shake = 0.0
    if name in ('reveal', 'lamps', 'arms', 'past', 'nolook', 'nine', 'dark'):
        for st in STEPS:
            if 0 <= t - st < 0.45: shake += 0.12 * math.exp(-(t - st) * 9) * math.sin((t - st) * 70)
    if name in ('knock1', 'knock2', 'door6'):
        for tk in [b[k_] for k_ in ('k1', 'k2', 'k3', 'k4', 'k5', 'k6', 'k7', 'k8', 'k9')]:
            if 0 <= t - tk < 0.35: shake += 0.08 * math.exp(-(t - tk) * 12) * math.sin((t - tk) * 80)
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

track = []
for f in frames:
    p = Vector(CP[f]); q = Quaternion(CQ[f]); Mx = q.to_matrix()
    track.append(dict(C=[round(v, 4) for v in p], R=[[round(Mx[r][c], 5) for c in range(3)] for r in range(3)], tanh=round(12.0 / CL[f], 6)))
json.dump(dict(fps=FPS, frames=NF, track=track, actors={}, vis={}, roll=[0.0] * NF, beats=B, flashes=[], shots=[[s, n] for s, n in SHOTS]),
          open(os.path.join(OUT, 'camera.json'), 'w'))
json.dump(dict(steps=[s for s in STEPS if mk_state(s) is not None]), open(os.path.join(OUT, 'steps.json'), 'w'))
print('tracks written', NF, 'steps', len(STEPS), flush=True)

sc.render.use_persistent_data = True
LIST = [int(v) for v in (arg('--list', '') or '').split(',') if v]
if arg('--listfile', ''): LIST = [int(v) for v in open(arg('--listfile', '')).read().split()]
if LIST:
    for f in LIST:
        fp = os.path.join(OUT, 'f%04d.jpg' % f)
        if os.path.exists(fp) and os.path.getsize(fp) > 0: continue
        sc.frame_set(f); sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
    print('list done', flush=True)
