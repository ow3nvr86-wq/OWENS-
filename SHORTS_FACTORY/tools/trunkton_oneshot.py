"""TRUNKTON (the town on the back of a giant elephant). A blocky block-game town story rendered in Blender (Cycles) as a shot
list with hard cuts, timed to the user's voiceover (work/words.json). Original designs only: blocky avatars with face decals
(tools/blocky_faces.py), a whole blocky town roped onto the back of Big Mama (a giant blocky elephant with an expressive face,
flapping ears and a segmented trunk) crossing a desert, and Crawlback, a tall hunched blocky monster with a huge square mouth and
long arms that drag through the sand. No logos or official avatars.
Physics: leg phase follows the distance walked (both giants), footfalls kick up blocky dust and are exported for the sound;
the town bell is a damped pendulum; the peanuts are thrown off the deck as ballistic bodies that bounce and settle in the sand;
the stomp throws a burst of dust and shakes the camera.
Run: $BLENDER -b --factory-startup -P tools/trunkton_oneshot.py -- <out_dir> --words <words.json> --faces <dir>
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
CUES = [('i', 'i'), ('giant', 'giant'), ('her', 'her'), ('ever', 'ever'), ('stops1', 'stops'), ('houses', 'houses'), ('shops', 'shops'), ('school', 'school'),
        ('all', 'all'), ('tied', 'tied'), ('theres', 'theres'), ('rule', 'rule'), ('trunkton', 'trunkton'), ('never2', 'never'), ('because', 'because'),
        ('following', 'following'), ('the_g', 'the'), ('crawlback', 'crawlback'), ('taller', 'taller'), ('trees', 'trees'), ('a_h', 'a'), ('huge', 'huge'),
        ('square', 'square'), ('mouth', 'mouth'), ('long', 'long'), ('drag', 'drag'), ('as', 'as'), ('keeps', 'keeps'), ('he', 'he'), ('catch', 'catch'),
        ('but', 'but'), ('tonight', 'tonight'), ('big3', 'big'), ('stops2', 'stops'), ('shes', 'shes'), ('she2', 'she'), ('eaten', 'eaten'), ('the_b', 'the'),
        ('bells', 'bells'), ('everyone', 'everyone'), ('back_w', 'back'), ('crawl2', 'crawlback'), ('coming', 'coming'), ('closer1', 'closer'), ('and_c', 'and'),
        ('closer2', 'closer'), ('so', 'so'), ('milo', 'milo'), ('grabs', 'grabs'), ('every', 'every'), ('peanut1', 'peanut'), ('peanut2', 'peanut'),
        ('shop', 'shop'), ('and_d', 'and'), ('dumps', 'dumps'), ('trunk', 'trunk'), ('big4', 'big'), ('eats', 'eats'), ('her2', 'her'), ('ears', 'ears'),
        ('up', 'up'), ('she3', 'she'), ('turns', 'turns'), ('and_ch', 'and'), ('charges', 'charges'), ('stomp', 'stomp'), ('the_w', 'the'), ('cheers', 'cheers'),
        ('then', 'then'), ('look', 'look'), ('again', 'again'), ('and_t', 'and'), ('hundred', 'hundred'), ('more', 'more')]
b = {}; wi = 0
for key, cue in CUES:
    j = wi
    while norm(WORDS[j]['word']) != cue: j += 1
    b[key] = round(WORDS[j]['start'], 3); wi = j + 1
B = dict(b)

SHOTS = [(0.0, 'deck'), (b['giant'] - 0.25, 'reveal'), (b['her'] - 0.1, 'mama'), (b['ever'] - 0.1, 'feet'), (b['houses'] - 0.1, 'houses'),
         (b['all'] - 0.1, 'ropes'), (b['theres'] - 0.1, 'rule'), (b['because'] - 0.1, 'follow'), (b['the_g'] - 0.1, 'grownups'),
         (b['crawlback'] - 0.08, 'crawl'), (b['taller'] - 0.08, 'taller'), (b['a_h'] - 0.1, 'mouth'), (b['long'] - 0.1, 'arms'), (b['as'] - 0.1, 'gap'),
         (b['but'] - 0.1, 'night'), (b['big3'] - 0.1, 'stop'), (b['shes'] - 0.1, 'tired'), (b['the_b'] - 0.1, 'bells'), (b['everyone'] - 0.1, 'run'),
         (b['crawl2'] - 0.1, 'coming'), (b['closer1'] - 0.08, 'closer1'), (b['and_c'] - 0.05, 'closer2'), (b['so'] - 0.1, 'milo'),
         (b['and_d'] - 0.1, 'dump'), (b['big4'] - 0.1, 'eats'), (b['her2'] - 0.08, 'ears'), (b['she3'] - 0.08, 'turn'), (b['and_ch'] - 0.05, 'charge'),
         (b['stomp'] - 0.15, 'stomp'), (b['the_w'] - 0.1, 'cheer'), (b['then'] - 0.1, 'look'), (b['and_t'] - 0.1, 'hundred')]
def shot_at(t):
    k = 0
    for i, (s, n) in enumerate(SHOTS):
        if t >= s: k = i
    return k, SHOTS[k][1], SHOTS[k][0], (SHOTS[k + 1][0] if k + 1 < len(SHOTS) else DUR)
sh = {n: (s, e) for (n, s, e) in [(SHOTS[i][1], SHOTS[i][0], SHOTS[i + 1][0] if i + 1 < len(SHOTS) else DUR) for i in range(len(SHOTS))]}
T_NIGHT = sh['night'][0]
def tod(name): return 'night' if sh[name][0] >= T_NIGHT else 'dusk'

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

def world_studded(h, scale=0.25, rough=0.6, name=None):
    """studs from world position (so huge planes still read as a plastic baseplate)"""
    m = plastic(h, rough, name=name or 'wstud' + h); nt = m.node_tree; p = nt.nodes['Principled BSDF']
    gm = nt.nodes.new('ShaderNodeNewGeometry'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = STUD; ti.interpolation = 'Cubic'
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.35; bm.inputs['Distance'].default_value = 0.1
    nt.links.new(gm.outputs['Position'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], ti.inputs['Vector']); nt.links.new(ti.outputs['Color'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], p.inputs['Normal'])
    return m

# ================================================================== THE DESERT ====================================
SAND = '#f2c46a'
box((0, 300, -0.5), (4000, 4000, 1.0), world_studded(SAND, 0.25, name='sand'))
DUNE_C = ['#eab45a', '#f5cf7d', '#e6a94f', '#f0c070']
for k in range(70):
    side = rnd.choice((-1, 1)); x = side * rnd.uniform(70, 700); y = rnd.uniform(-700, 1400); s = rnd.uniform(30, 90)
    obj('ico2', (x, y, -s * 0.05), (s, s * rnd.uniform(0.6, 1.2), s * rnd.uniform(0.12, 0.22)), plastic(rnd.choice(DUNE_C), 0.7), (0, 0, rnd.uniform(0, 3)))
def cactus(x, y, s=1.0):
    g = plastic(rnd.choice(['#3faa48', '#2e9a3a', '#58c94a']), 0.5)
    box((x, y, 6 * s), (2.6 * s, 2.6 * s, 12 * s), g, r=True)
    for sx in (-1, 1):
        if rnd.random() < 0.8:
            h = rnd.uniform(4, 7) * s; box((x + sx * 2.6 * s, y, h), (2.6 * s, 1.8 * s, 1.8 * s), g, r=True); box((x + sx * 3.6 * s, y, h + 2.0 * s), (1.8 * s, 1.8 * s, 4.4 * s), g, r=True)
    box((x, y, 12.3 * s), (1.0 * s, 1.0 * s, 0.6 * s), plastic('#ff6fb0', 0.4))
def palm(x, y, s=1.0):
    tr = plastic('#a8723a', 0.6); lf = plastic(rnd.choice(['#3fbf3a', '#2fae3f']), 0.5); px, py, z = x, y, 0.0; lean = rnd.uniform(-0.25, 0.25)
    for i in range(6):
        box((px, py, z + 2.0 * s), (2.2 * s, 2.2 * s, 4.0 * s), tr, rot=(0, lean * 0.3, 0), r=True); z += 3.8 * s; px += lean * 1.2 * s
    for k in range(6):
        a = k / 6 * math.tau; box((px + math.cos(a) * 4.0 * s, py + math.sin(a) * 4.0 * s, z - 0.6 * s), (9 * s, 2.6 * s, 0.5 * s), lf, rot=(0, 0.35, a))
    for k in range(3): ball((px + math.cos(k * 2.1) * 1.2 * s, py + math.sin(k * 2.1) * 1.2 * s, z - 1.4 * s), 0.9 * s, plastic('#6a4a22', 0.5))
    return z
for k in range(90):
    side = rnd.choice((-1, 1)); x = side * rnd.uniform(48, 420); y = rnd.uniform(-600, 1300); cactus(x, y, rnd.uniform(0.7, 1.4))
for k in range(36):
    side = rnd.choice((-1, 1)); x = side * rnd.uniform(52, 400); y = rnd.uniform(-600, 1300); palm(x, y, rnd.uniform(0.9, 1.3))
for k in range(60):
    side = rnd.choice((-1, 1)); x = side * rnd.uniform(45, 500); y = rnd.uniform(-600, 1300); s = rnd.uniform(2, 7)
    box((x, y, s * 0.35), (s * 1.4, s, s * 0.9), plastic(rnd.choice(['#c8875a', '#b06e48', '#d89a6a']), 0.6), rot=(0, 0, rnd.uniform(0, 3)), r=True)
SUNDISC = ball((520, 1500, 70), 60, emis_mat('#ffb060', 6.0, 'sundisc'))
MOON = ball((-420, 1300, 260), 40, emis_mat('#f4f1ff', 3.0, 'moon'))
MOON_B = ball((300, -900, 220), 34, emis_mat('#f4f1ff', 3.0, 'moonB'))           # the same moon seen looking back (night shots facing -y)

TALLPALMS = []
# ================================================================== BIG MAMA (front = +y) =========================
EG, EGD, EPK, EWH = plastic('#9aa3b8', 0.5), plastic('#7f879c', 0.5), plastic('#f29db0', 0.5), plastic('#fbf6ea', 0.3)
ELE = empty('ele'); EB = empty('ele.body', (0, -26, 40), ELE)                         # body pivot at the rear hips (rears up for the stomp)
def EBp(x, y, z): return (x, y + 26, z - 40)
box(EBp(0, 0, 57), (44, 80, 36), EG, parent=EB, r=True)
box(EBp(0, -40.4, 58), (2.0, 1.4, 14), EGD, parent=EB)                               # tail
box(EBp(0, -40.6, 50), (2.6, 2.0, 3.0), plastic('#4a4a58', 0.6), parent=EB)
HEAD = empty('ele.head', EBp(0, 40, 62), EB)
box((0, 10, 0), (30, 22, 30), EG, parent=HEAD, r=True)
EARS = {}
for sx in (-1, 1):
    e = empty('ele.ear', (sx * 15.5, 12, 6), HEAD); box((sx * 1.4, -10, -3), (2.4, 20, 26), EG, parent=e, r=True)
    box((sx * 0.1, -10, -3.5), (0.3, 16, 21), EPK, parent=e); EARS[sx] = e
LIDS, BROWS = {}, {}
for sx in (-1, 1):
    box((sx * 7.5, 21.1, 5), (5.4, 0.6, 5.6), EWH, parent=HEAD); box((sx * 7.1, 21.45, 4.6), (2.8, 0.4, 3.2), plastic('#15141a', 0.3), parent=HEAD)
    box((sx * 6.4, 21.7, 5.7), (0.9, 0.2, 0.9), EWH, parent=HEAD)
    l = empty('ele.lid', (sx * 7.5, 21.8, 7.9), HEAD); box((0, 0, -2.9), (6.0, 0.7, 5.8), EG, parent=l); LIDS[sx] = l
    bw = empty('ele.brow', (sx * 7.5, 21.7, 9.6), HEAD); box((0, 0, 0), (6.6, 0.8, 1.2), plastic('#5d647a', 0.5), parent=bw); BROWS[sx] = bw
    box((sx * 11.2, 21.25, -0.5), (3.2, 0.3, 1.7), plastic('#ff9fb4', 0.5), parent=HEAD)                    # cheeks
    obj('cone12', (sx * 6.5, 21.5, -9.5), (1.7, 1.7, 10), EWH, (math.radians(-118), 0, 0), HEAD)             # tusks
box((0, 18.8, -12.6), (8, 3.0, 2.4), plastic('#4a1e2a', 0.6), parent=HEAD)                                   # mouth
TRUNK = []; par = empty('ele.trunk0', (0, 19.5, -1.0), HEAD); TRUNK.append(par)
TL = [7.5, 7.2, 6.9, 6.6, 6.3, 6.0, 5.7, 5.4, 5.1]; TW_ = [9.0, 8.4, 7.8, 7.2, 6.6, 6.0, 5.4, 4.9, 4.4]
for i, (L_, w_) in enumerate(zip(TL, TW_)):
    box((0, 0, -L_ / 2), (w_, w_ * 0.92, L_ + 0.8), EG, parent=TRUNK[-1], r=True)
    if i < len(TL) - 1: TRUNK.append(empty('ele.trunk%d' % (i + 1), (0, 0, -L_), TRUNK[-1]))
box((0, 0, -TL[-1] - 0.1), (4.8, 4.4, 0.6), EGD, parent=TRUNK[-1])
LEGS = {}
for sx in (-1, 1):
    for sy in (-1, 1):
        lg = empty('ele.leg', EBp(sx * 14, sy * 26, 42), EB); box((0, 0, -20), (13, 13, 42), EG, parent=lg, r=True)
        box((0, 0, -40.4), (13.8, 13.8, 1.6), EGD, parent=lg)
        for nx in (-3.6, 0, 3.6): box((nx, sy * 0 + 6.7, -39.0), (2.6, 0.5, 2.4), EWH, parent=lg)
        LEGS[(sx, sy)] = lg
# the saddle cloth and the ropes that tie the town on
CLOTH, GOLD, ROPE = plastic('#e0383e', 0.5), plastic('#ffd21e', 0.35), plastic('#8a5a2a', 0.7)
for sx in (-1, 1):
    box(EBp(sx * 22.25, 0, 66), (0.6, 74, 18), CLOTH, parent=EB); box(EBp(sx * 22.45, 0, 57.4), (0.4, 74, 1.4), GOLD, parent=EB)
    for yy in (-30, -10, 10, 30): box(EBp(sx * 22.7, yy, 58), (0.7, 1.4, 34), ROPE, parent=EB)
for yy in (-30, -10, 10, 30): box(EBp(0, yy, 38.6), (44, 1.4, 0.7), ROPE, parent=EB)

# ================================================================== THE TOWN ON HER BACK (deck-local, z = 0 is the deck) ===
DECK = empty('deck', EBp(0, 0, 75), EB)
WOOD, WOOD2, TRIM = world_studded('#c8955a', 0.5, 0.6, 'wood'), plastic('#9a6a3a', 0.6), plastic('#ffffff', 0.35)
box((0, 0, -1.0), (50, 88, 2.0), WOOD, parent=DECK)
box((0, 0, 0.02), (8, 84, 0.06), plastic('#8a8f9c', 0.7), parent=DECK)                                     # the main street
for sx in (-1, 1):
    box((sx * 24.6, 0, 0.9), (0.6, 86, 0.3), WOOD2, parent=DECK)
    for yy in range(-42, 44, 6): box((sx * 24.6, yy, 0.45), (0.5, 0.5, 0.9), WOOD2, parent=DECK)
box((0, 43.6, 0.9), (50, 0.6, 0.3), WOOD2, parent=DECK)
for xx in range(-24, 25, 6): box((xx, 43.6, 0.45), (0.5, 0.5, 0.9), WOOD2, parent=DECK)
WALLY = -40.0                                                                                               # the back wall
WALLM = plastic('#d8c3a0', 0.6)
box((0, WALLY, 0.95), (50, 1.4, 1.9), WALLM, parent=DECK)
for xx in range(-24, 25, 3): box((xx, WALLY, 2.2), (1.4, 1.4, 0.7), WALLM, parent=DECK)
WINS = []
def deck_roof(cx, cy, w, d, h, z0, m):
    me = bpy.data.meshes.new('roof'); bm_ = bmesh.new(); hw = d / 2 + 0.7; hl = w / 2 + 0.6
    V = [(-hw, -hl, 0), (hw, -hl, 0), (0, -hl, h), (-hw, hl, 0), (hw, hl, 0), (0, hl, h)]; vs = [bm_.verts.new(v) for v in V]
    for f in [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)]: bm_.faces.new([vs[i] for i in f])
    bm_.to_mesh(me); bm_.free(); o = bpy.data.objects.new('roof', me); sc.collection.objects.link(o); o.location = (cx, cy, z0); o.data.materials.append(m); o.parent = DECK; return o
def building(cx, cy, face, col, rcol, W=12, D=10, H=7.5, roof_h=4.0, door=True, wins=True):
    """face = +1: the front looks along +x (left side of the street); -1: along -x"""
    fx = cx + face * D / 2
    box((cx, cy, H / 2), (D, W, H), plastic(col, 0.42), parent=DECK)
    if roof_h: deck_roof(cx, cy, W, D, roof_h, H, studded(rcol, 1.0, name='r' + rcol))
    else: box((cx, cy, H + 0.3), (D + 0.6, W + 0.6, 0.6), plastic(rcol, 0.45), parent=DECK)
    if door:
        box((fx + face * 0.06, cy, 1.9), (0.12, 2.6, 3.8), TRIM, parent=DECK); box((fx + face * 0.14, cy, 1.8), (0.1, 2.1, 3.5), plastic('#8a5a35', 0.5), parent=DECK)
        box((fx + face * 0.22, cy + 0.7, 1.8), (0.1, 0.3, 0.3), plastic('#ffd21e', 0.3), parent=DECK)
    if wins:
        wm = emis_mat('#ffc36a', 0.0, 'win', base='#fff0c8'); WINS.append(wm)
        for dy in (-3.6, 3.6):
            box((fx + face * 0.05, cy + dy, 4.6), (0.12, 2.2, 2.0), wm, parent=DECK); box((fx + face * 0.1, cy + dy, 4.6), (0.1, 2.6, 0.25), TRIM, parent=DECK)
            box((fx + face * 0.1, cy + dy, 4.6), (0.1, 0.25, 2.4), TRIM, parent=DECK)
    return fx
# left side (fronts face +x): school, bell tower, houses; right side (fronts face -x): the peanut shop, houses
SCH = building(-14, 30, +1, '#e8463e', '#7a1f1a', W=14, D=10, H=9.0, roof_h=4.5)
text('SCHOOL', (SCH + 0.2, 30, 8.0), 1.3, plastic('#ffffff', 0.3, 1.2), rot=(math.pi / 2, 0, math.pi / 2), extrude=0.05, parent=DECK)
box((SCH + 0.12, 30, 8.0), (0.12, 7.6, 1.8), plastic('#1d2a6e', 0.4), parent=DECK)
PSHOP = building(14, 30, -1, '#ffd84a', '#c8702a', W=12, D=10, H=7.0, roof_h=0)
for i in range(8): box((PSHOP - 1.2, 30 - 5.25 + i * 1.5, 6.1), (2.6, 1.5, 0.2), plastic('#e8352c' if i % 2 == 0 else '#ffffff', 0.4), rot=(0, math.radians(-20), 0), parent=DECK)
box((PSHOP - 0.15, 30, 7.9), (0.3, 9.6, 1.9), plastic('#7a3a12', 0.4), parent=DECK)
text('PEANUTS', (PSHOP - 0.32, 30, 7.9), 1.25, plastic('#ffd21e', 0.3, 1.4), rot=(math.pi / 2, 0, -math.pi / 2), extrude=0.05, parent=DECK)
PEANUT_M = plastic('#d6a25e', 0.55)
def peanut(loc, parent=None, s=1.0, rot=(0, 0, 0)):
    p = empty('peanut', loc, parent); p.rotation_euler = rot
    obj('ico2', (-0.42 * s, 0, 0), (0.62 * s, 0.55 * s, 0.55 * s), PEANUT_M, parent=p); obj('ico2', (0.42 * s, 0, 0), (0.58 * s, 0.5 * s, 0.5 * s), PEANUT_M, parent=p)
    return p
for k in range(2):                                                                                          # crates of peanuts by the shop
    cy = 30 + (-5.5 if k == 0 else 5.5); box((PSHOP - 1.6, cy, 0.8), (2.2, 2.2, 1.6), WOOD2, parent=DECK)
    for j in range(5): peanut((PSHOP - 1.6 + rnd.uniform(-0.6, 0.6), cy + rnd.uniform(-0.6, 0.6), 1.75), DECK, 0.9, (0, 0, rnd.uniform(0, 3)))
# bell tower (left, y = 14)
TOWER = (-14, 14); tm = plastic('#7ad1ff', 0.45)
box((TOWER[0], TOWER[1], 7), (6, 6, 14), tm, parent=DECK)
for sx in (-1, 1):
    for sy in (-1, 1): box((TOWER[0] + sx * 2.6, TOWER[1] + sy * 2.6, 17), (0.8, 0.8, 6), plastic('#ffffff', 0.4), parent=DECK)
box((TOWER[0], TOWER[1], 20.3), (7, 7, 0.6), plastic('#20507a', 0.4), parent=DECK)
o_ = obj('cone4', (TOWER[0], TOWER[1], 22.6), (5.2, 5.2, 4.0), plastic('#e8352c', 0.4), (0, 0, math.pi / 4)); o_.parent = DECK
BELL = empty('bell', (TOWER[0], TOWER[1], 19.6), DECK)
obj('cone24', (0, 0, -1.6), (1.7, 1.7, 2.6), plastic('#ffcf33', 0.2), parent=BELL); cyl((0, 0, -2.9), 1.75, 0.4, plastic('#ffcf33', 0.2), parent=BELL)
ball((0, 0, -3.3), 0.4, plastic('#8a5a2a', 0.4), BELL); box((0, 0, -0.2), (0.3, 0.3, 0.6), plastic('#30323a'), parent=BELL)
HOUSE_C = [('#3d8bff', '#16336e'), ('#5ccf4a', '#245e1d'), ('#ff8f3d', '#7a3a12'), ('#b066ff', '#4a1d7a'), ('#ff6fb0', '#7a1f4f'), ('#2ed1c4', '#0f5a55')]
building(14, 14, -1, *HOUSE_C[0]); building(-14, -2, +1, *HOUSE_C[1]); building(14, -2, -1, *HOUSE_C[2])
building(-14, -18, +1, *HOUSE_C[3]); building(14, -18, -1, *HOUSE_C[4])
# lanterns along the street
LANT = emis_mat('#ffd27a', 0.0, 'lantern'); LANTL = []
for (lx, ly) in [(-5.5, 22), (5.5, 6), (-5.5, -10), (5.5, -26), (-5.5, -30)]:
    cyl((lx, ly, 2.6), 0.18, 5.2, plastic('#30323a', 0.4), parent=DECK); box((lx, ly, 5.5), (0.9, 0.9, 1.0), LANT, parent=DECK)
    bpy.ops.object.light_add(type='POINT', location=(0, 0, 0)); L_ = bpy.context.object; L_.parent = DECK; L_.location = (lx, ly, 4.8)
    L_.data.energy = 0; L_.data.color = (1.0, 0.78, 0.5); L_.data.shadow_soft_size = 0.4; LANTL.append(L_)
bpy.ops.object.light_add(type='AREA'); DFILL = bpy.context.object; DFILL.parent = DECK; DFILL.location = (0, -4, 34); DFILL.data.energy = 0; DFILL.data.size = 50; DFILL.data.color = (0.62, 0.7, 1.0)
# Milo's peanut cart (deck-local; follows Milo)
CART = empty('cart', (0, 0, -300), DECK); CARTB = empty('cart.bed', (0, 0, 1.3), CART)
box((0, 0, 0.0), (2.4, 3.0, 1.2), plastic('#e8352c', 0.4), parent=CARTB, r=True)
for sx in (-1, 1):
    for sy in (-1, 1): cyl((sx * 1.3, sy * 1.0, -0.9), 0.45, 0.3, plastic('#30323a', 0.5), (0, math.pi / 2, 0), 16, CART)
box((0, -1.9, 0.6), (2.0, 0.2, 0.2), plastic('#30323a'), parent=CARTB)
CARTPILE = empty('cart.pile', (0, 0, 0.6), CARTB)
obj('ico2', (0, 0, 0.1), (1.1, 1.4, 0.7), PEANUT_M, parent=CARTPILE)
for j in range(10): peanut((rnd.uniform(-0.8, 0.8), rnd.uniform(-1.1, 1.1), 0.5 + rnd.uniform(0, 0.3)), CARTPILE, 0.8, (0, 0, rnd.uniform(0, 3)))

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
CAST = dict(you=Avatar('you', 'yellow', '#2f7fe0', '#1f2a55', hat='cap', scale=0.5),
            milo=Avatar('milo', 'brown', '#5ccf4a', '#2a2a30', hair='#ff8f3d', scale=0.5),
            lady=Avatar('lady', 'light', '#d86aa8', '#d86aa8', hair='#e4e4ea', extra='dress', bun=True, scale=0.6),
            dad=Avatar('dad', 'tan', '#ff8f3d', '#2a2a30', hair='#1d1c22', scale=0.62),
            mum=Avatar('mum', 'light', '#2ed1c4', '#3a3a44', hair='#6a3a1a', extra='sleeves', scale=0.6),
            res4=Avatar('res4', 'light', '#b066ff', '#2a4a8a', hair='#c8702a', scale=0.6),
            res5=Avatar('res5', 'brown', '#ffd84a', '#3a3a44', hat='cap', hatcol='#3d6be0', scale=0.6))
for av in CAST.values(): av.root.parent = DECK

# ================================================================== CRAWLBACK (front = -y, like the avatars) ===========
CB = empty('cb'); CBH = 0.45; CB_HIP = 16.0; CB_SH = 16.0; CB_ARM = 31.0
cbBody, cbDark, cbSkin = plastic('#4f5e4a', 0.55), plastic('#36412f', 0.6), plastic('#66775f', 0.5)
CBW = empty('cb.waist', (0, 0, CB_HIP), CB)
box((0, 0, 9), (11, 6.5, 18.5), cbBody, parent=CBW, r=True); box((0, -3.3, 8), (6, 0.3, 12), plastic('#7d8f72', 0.5), parent=CBW)
CBN = empty('cb.neck', (0, 0, 18), CBW)
box((0, 0, 0.8), (3, 3, 2), cbDark, parent=CBN)
box((0, -0.6, 6.8), (12, 10, 7.2), cbSkin, parent=CBN, r=True)                                             # upper head (above the mouth)
box((0, 0.4, 2.0), (11.6, 8.0, 3.4), plastic('#5a0f1a', 0.6), parent=CBN)                                  # inside the mouth
for i in range(6): box((-4.6 + i * 1.84, -4.95, 2.7), (1.3, 0.9, 1.5), plastic('#fffbe8', 0.3), parent=CBN)  # upper teeth
JAW = empty('cb.jaw', (0, 3.6, 2.6), CBN)
box((0, -4.2, -1.3), (12, 9.0, 2.8), cbSkin, parent=JAW, r=True)
for i in range(6): box((-4.6 + i * 1.84, -8.35, 0.4), (1.3, 0.9, 1.4), plastic('#fffbe8', 0.3), parent=JAW)   # lower teeth
CBEYE = emis_mat('#ffe066', 14.0, 'cbEye', base='#ffe9a0'); CBEYES = []
for sx in (-1, 1):
    e = empty('cb.eye', (sx * 2.9, -5.65, 8.2), CBN); box((0, 0, 0), (2.4, 0.4, 1.4), CBEYE, parent=e); CBEYES.append(e)
CBBROW = empty('cb.brow', (0, -5.75, 9.9), CBN)
for sx in (-1, 1): box((sx * 2.9, 0, 0), (3.2, 0.6, 0.9), cbDark, parent=CBBROW, rot=(0, sx * 0.3, 0))
CBA, CBL = {}, {}
for sx, k in ((-1, 'L'), (1, 'R')):
    a = empty('cb.sh' + k, (sx * 7.2, 0, CB_SH), CBW); box((0, 0, 0.2), (3.4, 3.4, 3.4), cbBody, parent=a, r=True)
    box((0, 0, -13), (2.3, 2.3, 26), cbBody, parent=a, r=True); box((0, 0, -27.0), (3.6, 3.0, 3.4), cbSkin, parent=a, r=True)
    for fx_ in (-1.1, 0.0, 1.1): box((fx_, -0.2, -29.6), (0.8, 0.8, 2.4), cbSkin, parent=a, r=True)
    CBA[k] = a
    l = empty('cb.hip' + k, (sx * 2.8, 0, CB_HIP), CB); box((0, 0, -8), (3.6, 3.6, 16), cbDark, parent=l, r=True); box((0, -1.0, -15.6), (4.0, 6.0, 1.0), cbDark, parent=l, r=True)
    CBL[k] = l
# sand grooves the knuckles drag behind him
GROOVE = [box((0, 0, -300), (2.6, 1.0, 0.12), plastic('#c98f45', 0.8)) for _ in range(2)]
# the hundred more on the horizon (simple copies: body, head, glowing eyes, long arms)
HORDE = empty('horde', (0, 0, -900))
hb = [plastic(c, 0.6) for c in ('#3f4c3b', '#4a5845', '#36412f')]
for k in range(100):
    row = k // 20; x = rnd.uniform(-90 - row * 70, 90 + row * 70); y = -190 - row * 55 - rnd.uniform(0, 30); s = rnd.uniform(1.2, 1.6); m = rnd.choice(hb)
    g = empty('h%d' % k, (x, y, 0), HORDE); g.scale = (s, s, s); g.rotation_euler = (0, 0, math.pi + rnd.uniform(-0.25, 0.25))
    box((0, -4, 24), (11, 8, 20), m, parent=g, rot=(CBH, 0, 0)); box((0, -10, 37), (12, 10, 10), m, parent=g)
    for sx in (-1, 1):
        box((sx * 2.9, -15.1, 38.5), (2.4, 0.5, 1.4), CBEYE, parent=g); box((sx * 7.5, -6, 15), (2.4, 2.4, 28), m, parent=g, rot=(-0.2, 0, 0))
        box((sx * 2.8, 0, 8), (3.6, 3.6, 16), m, parent=g)
# thrown peanuts (ballistic bodies), dust cubes (footfalls) and the stomp burst
NPEA = 56
PEAS = [peanut((0, 0, -300), None, 1.7) for _ in range(NPEA)]
DUSTM = [plastic(c, 0.8) for c in ('#f5d590', '#eec070', '#f8e0a8')]
DUST = [box((0, 0, -300), (1, 1, 1), DUSTM[k % 3], r=True) for k in range(96)]
BURST = [box((0, 0, -300), (1, 1, 1), DUSTM[k % 3], r=True) for k in range(72)]

# ================================================================== LIGHT + SKY ===================================
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['From Min'].default_value = -0.2; rm.inputs['From Max'].default_value = 1.0
nt.links.new(sep.outputs['Z'], rm.inputs['Value'])
def ramp(stops):
    r_ = nt.nodes.new('ShaderNodeValToRGB'); el = r_.color_ramp.elements; el[0].position, el[0].color = stops[0][0], (*hexc(stops[0][1]), 1); el[1].position, el[1].color = stops[-1][0], (*hexc(stops[-1][1]), 1)
    for p_, c_ in stops[1:-1]: e = el.new(p_); e.color = (*hexc(c_), 1)
    nt.links.new(rm.outputs['Result'], r_.inputs['Fac']); return r_
SKY = dict(dusk=ramp([(0.0, '#ffb070'), (0.22, '#ff7a7a'), (0.55, '#a45ac8'), (1.0, '#34349a')]), night=ramp([(0.0, '#4a4ad8'), (0.35, '#3030b0'), (1.0, '#1a1a6a')]),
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
SUN.rotation_euler = (math.radians(90 - 12), 0, math.radians(135)); MOONL.rotation_euler = (math.radians(90 - 35), 0, math.radians(200))
TODS = dict(dusk=dict(m=(0, 0), sun=3.2, moon=0.6, bg=1.15, stars=0.25), night=dict(m=(1, 0), sun=0.0, moon=4.0, bg=1.35, stars=1.0))
bpy.ops.object.light_add(type='AREA'); FACEL = bpy.context.object; FACEL.parent = HEAD; FACEL.location = (0, 70, 10); FACEL.rotation_euler = (-math.pi / 2, 0, 0)
FACEL.data.energy = 0; FACEL.data.size = 40; FACEL.data.color = (0.75, 0.8, 1.0)

# ================================================================== MOTION ======================================
def ss(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)
def lerp(a, c, u): return a + (c - a) * u
def L3(a, c, u): return tuple(lerp(a[i], c[i], u) for i in range(len(a)))
def face_dir(dx, dy): return math.atan2(dx, -dy)
frames = list(range(NF)); ts = [f / FPS for f in frames]
G = 24.5                                                    # gravity in scene units (1 unit ~ 0.4 m)
V = 7.0                                                     # Big Mama's walking speed
T_s0, T_s1 = b['big3'] - 0.5, b['stops2'] + 0.45            # she slows to a stop
Y_STOP = V * T_s0 + V * (T_s1 - T_s0) / 2
T_t0, T_t1 = b['turns'] - 0.05, b['and_ch'] - 0.1          # she turns around
T_c0, T_st = b['and_ch'] - 0.05, b['stomp']                 # the charge, the stomp
T_new = sh['look'][0]; Y2 = Y_STOP + 330                    # after the cheer: walking on, somewhere further along
# Crawlback: keeps pace 190 behind, keeps coming after she stops, slows, freezes when she turns
CBY = []; y_ = -190.0
for t in ts:
    v_ = V if t < b['so'] else (3.5 if t < b['turns'] - 0.2 else 0.0)
    CBY.append(y_); y_ += v_ / FPS
CB_Y = CBY[min(NF - 1, int((b['turns']) * FPS))]
def ele_pos(t):
    if t >= T_new: return 0.0, Y2 + V * (t - T_new), 0.0
    if t < T_s0: y = V * t
    elif t < T_s1: d = t - T_s0; D = T_s1 - T_s0; y = V * T_s0 + V * (d - d * d / (2 * D))
    else: y = Y_STOP
    x, yaw = 0.0, 0.0
    if t >= T_t0: yaw = math.pi * ss((t - T_t0) / (T_t1 - T_t0))
    if t >= T_c0:
        u = min(1.0, (t - T_c0) / (T_st - T_c0)); y = lerp(Y_STOP, CB_Y + 1.0, u ** 1.7); x = lerp(0.0, -14.0, ss(u))
    return x, y, yaw
T_HIT = T_st - 0.3
for f in range(int(T_c0 * FPS), int(T_st * FPS) + 1):
    if ele_pos(f / FPS)[1] - 61.0 <= CB_Y + 9.0: T_HIT = f / FPS; break
def cb_state(t):
    """Crawlback's root (x, y), tilt (fall), flatten, arms, jaw, eyes, or None when he is not in the world"""
    if t >= T_new: return None
    f = min(NF - 1, int(round(t * FPS))); y = CBY[f]; tilt = 0.0; flat = 1.0
    drag = 0.2 - CBH; armL = armR = drag; jaw = 0.14; eye = 1.0; brow = 0.0
    if sh['mouth'][0] <= t < sh['mouth'][1]: jaw = 0.14 + 0.5 * ss((t - b['huge'] + 0.1) / 0.5) - 0.3 * ss((t - b['mouth'] - 0.6) / 0.6)
    if t >= b['turns'] - 0.2:
        u = ss((t - b['turns'] + 0.2) / 0.5); armL = lerp(drag, -2.3, u); armR = lerp(drag, -2.1, u); jaw = lerp(0.14, 0.62, u); eye = lerp(1.0, 1.7, u); brow = u
    if t >= T_HIT:
        u = min(1.0, (t - T_HIT) / 0.42); tilt = -(math.pi / 2 - 0.06) * u * u; y -= 3.0 * ss(u)
    if t >= T_st: flat = lerp(1.0, 0.24, ss((t - T_st) / 0.07))
    return dict(x=0.0, y=y, yaw=math.pi, tilt=tilt, flat=flat, armL=armL, armR=armR, jaw=jaw, eye=eye, brow=brow, moving=(t < b['turns'] - 0.2))

# ---- elephant expression: lids (0 open .. 1 closed), brows, ears, head, trunk
def ele_face(t, ph, mv):
    d = dict(lid=0.12, brow=0.0, browz=0.0, ear=0.9 + 0.12 * math.sin(t * 1.6), eartilt=0.0, nod=0.03 * math.sin(ph) * mv, yaw=0.0, trunk='idle')
    if (t * 0.31) % 1.0 < 0.035: d['lid'] = 1.0
    if b['stops2'] - 0.2 <= t < sh['eats'][0]:
        u = ss((t - b['stops2'] + 0.2) / 0.8); d.update(lid=lerp(0.12, 0.58, u), brow=0.28 * u, ear=lerp(d['ear'], 0.55, u), eartilt=-0.25 * u, nod=-0.16 * u, trunk='droop')
    if sh['eats'][0] <= t < b['ears']:
        u = ss((t - sh['eats'][0]) / 0.4); d.update(lid=0.82 if t > b['eats'] + 0.15 else 0.45, brow=0.1, ear=0.75, nod=-0.22 * u, yaw=-0.32 * u, trunk='eat')
    if t >= b['ears'] - 0.05:
        u = ss((t - b['ears'] + 0.05) / 0.45); d.update(lid=lerp(0.4, 0.0, u), brow=-0.05, browz=0.9 * u, ear=lerp(0.75, 1.55, u) + 0.06 * math.sin(t * 9), nod=lerp(-0.2, 0.06, u), trunk='idle')
    if t >= b['turns'] - 0.1:
        u = ss((t - b['turns'] + 0.1) / 0.5); d.update(lid=0.22, brow=lerp(-0.05, -0.32, u), browz=lerp(0.9, -0.3, u), ear=1.35 + 0.22 * math.sin(t * 14), trunk='charge')
    if t >= T_st + 0.25:
        d.update(lid=0.12, brow=0.0, browz=0.0, ear=1.1 + 0.2 * math.sin(t * 5), trunk='trumpet' if t < T_new else 'idle')
    if t >= T_new: d.update(lid=0.12 if (t * 0.31) % 1.0 > 0.035 else 1.0, brow=0.0, browz=0.0, ear=0.9 + 0.12 * math.sin(t * 1.6), trunk='idle')
    return d
def trunk_angles(t, ph, mv, mode):
    X, Y = [], []
    for i in range(len(TRUNK)):
        x = 0.07 + 0.05 * math.sin(t * 1.3 - i * 0.5) + 0.05 * math.sin(ph + i * 0.4) * mv; y = 0.05 * math.sin(t * 0.9 - i * 0.6)
        if mode == 'droop': x, y = 0.015 + 0.01 * math.sin(t - i), 0.0
        if mode == 'eat':
            ua = ss((t - sh['eats'][0]) / 0.45); ub = ss((t - b['eats'] - 0.2) / 0.5)
            x = lerp(lerp(x, 0.0, ua), -0.5 if i >= 2 else 0.05, ub); y = lerp(-0.07 * ua, -0.02, ub)
        if mode == 'charge': x, y = (0.22 if i < 4 else 0.12) + 0.04 * math.sin(t * 12 + i), 0.0
        if mode == 'trumpet': x, y = 0.42 + 0.05 * math.sin(t * 3 + i), 0.0
        X.append(x); Y.append(y)
    return X, Y

# ---- bake Big Mama: root path, gait from the distance covered, stomp leg, rear-up, face, trunk; footfalls + dust
HALF = 2 * 41.0 * math.sin(0.26)
EL, ER, EBZ, EBP, LEGV = [], [], [], [], {k: [] for k in LEGS}; HD = [[], [], []]; LIDV = []; BRV = [[], []]; EARV = [[], []]; TRX = [[] for _ in TRUNK]; TRY = [[] for _ in TRUNK]
dist = 0.0; prev = None; ESTEPS = []; EFOOT = []
for t in ts:
    x, y, yaw = ele_pos(t)
    if prev is not None and abs(t - T_new) > 0.6 / FPS:
        dd = math.hypot(x - prev[0], y - prev[1]) + abs(yaw - prev[2]) * 30.0
        if int((dist + dd) / HALF) > int(dist / HALF) and dd > 0.01: ESTEPS.append(round(t, 3)); EFOOT.append((t, int((dist + dd) / HALF) % 2, x, y, yaw))
        dist += dd; spd = dd * FPS
    else: spd = V if t > 0.5 else V
    prev = (x, y, yaw)
    charging = T_c0 <= t < T_st
    mv = min(1.0, spd / V) if spd > 0.05 else 0.0
    if T_t0 <= t < T_t1: mv = 0.8
    amp = 0.4 if charging else 0.26
    ph = dist / HALF * math.pi
    EL.append((x, y, 0.0)); ER.append((0.0, 0.0, yaw))
    bob = 0.55 * abs(math.sin(ph)) * mv; pitch = 0.0
    if T_st - 0.55 <= t < T_st: pitch = 0.13 * math.sin(min(1.0, (t - T_st + 0.55) / 0.55) * math.pi)
    EBZ.append(40.0 + bob); EBP.append(pitch)
    for (sx, sy) in LEGS:
        a = amp * math.sin(ph) * mv * (1 if sx * sy < 0 else -1)
        if (sx, sy) == (-1, 1) and T_st - 0.55 <= t < T_st + 0.4:
            if t < T_st - 0.12: a = lerp(a, 0.95, ss((t - T_st + 0.55) / 0.3))
            elif t < T_st: a = lerp(0.95, 0.0, ((t - T_st + 0.12) / 0.12) ** 2)
            else: a = 0.0
        if t >= T_st and t < T_new: a = 0.0
        LEGV[(sx, sy)].append(a)
    fd = ele_face(t, ph, mv)
    HD[0].append(fd['nod']); HD[1].append(0.0); HD[2].append(fd['yaw'])
    LIDV.append(fd['lid']); BRV[0].append(fd['brow']); BRV[1].append(fd['browz']); EARV[0].append(fd['ear']); EARV[1].append(fd['eartilt'])
    X_, Y_ = trunk_angles(t, ph, mv, fd['trunk'])
    for i in range(len(TRUNK)): TRX[i].append(X_[i]); TRY[i].append(Y_[i])
def bake_xyz(o, path, vals, interp='LINEAR'):
    for i in range(3): TP.keys(o, path, i, frames, [v[i] for v in vals], interp)
bake_xyz(ELE, 'location', EL); bake_xyz(ELE, 'rotation_euler', ER)
TP.keys(EB, 'location', 2, frames, EBZ); TP.keys(EB, 'rotation_euler', 0, frames, EBP)
for k, lg in LEGS.items(): TP.keys(lg, 'rotation_euler', 0, frames, LEGV[k])
for i in range(3): TP.keys(HEAD, 'rotation_euler', i, frames, HD[i])
for sx in (-1, 1):
    TP.keys(LIDS[sx], 'scale', 2, frames, [max(0.02, v) for v in LIDV])
    TP.keys(BROWS[sx], 'rotation_euler', 1, frames, [sx * v for v in BRV[0]]); TP.keys(BROWS[sx], 'location', 2, frames, [9.6 + v for v in BRV[1]])
    TP.keys(EARS[sx], 'rotation_euler', 2, frames, [sx * v for v in EARV[0]]); TP.keys(EARS[sx], 'rotation_euler', 0, frames, EARV[1])
for i, tk in enumerate(TRUNK): TP.keys(tk, 'rotation_euler', 0, frames, TRX[i]); TP.keys(tk, 'rotation_euler', 1, frames, TRY[i])
# world position of a foot (for dust)
def foot_world(x, y, yaw, sx, sy):
    c, s_ = math.cos(yaw), math.sin(yaw); lx, ly = sx * 14, sy * 26
    return x + c * lx - s_ * ly, y + s_ * lx + c * ly
def sparse(o, path, idx, fv):
    fv = sorted(fv); TP.keys(o, path, idx, [f for f, v in fv], [v for f, v in fv])
DK = {k: dict(loc=[[], [], []], sca=[]) for k in range(len(DUST))}; di = 0
for (t, pair, x, y, yaw) in EFOOT:
    legs = [(-1, 1), (1, -1)] if pair == 0 else [(1, 1), (-1, -1)]
    for (sx, sy) in legs:
        fx_, fy_ = foot_world(x, y, yaw, sx, sy)
        for j in range(4):
            a = rnd.uniform(0, math.tau); r0 = 7.5; f0 = F(t); f1 = F(t + rnd.uniform(0.6, 0.9)); s0 = rnd.uniform(1.6, 2.6)
            d_ = DK[di % len(DUST)]; di += 1
            p0 = (fx_ + r0 * math.cos(a), fy_ + r0 * math.sin(a), 0.6); p1 = (fx_ + (r0 + 5) * math.cos(a), fy_ + (r0 + 5) * math.sin(a), rnd.uniform(2.5, 5))
            for i in range(3): d_['loc'][i] += [(f0 - 1, p0[i]), (f0, p0[i]), (f1, p1[i])]
            d_['sca'] += [(f0 - 1, 0.0), (f0, s0), (f1, 0.0)]
for k, o in enumerate(DUST):
    d_ = DK[k]
    if not d_['sca']: continue
    for i in range(3): sparse(o, 'location', i, d_['loc'][i]); sparse(o, 'scale', i, d_['sca'])
# the stomp burst
cbx0 = 0.0; cby_fall = CB_Y - 3.0 - 25.0
for k, o in enumerate(BURST):
    a = k / len(BURST) * math.tau + rnd.uniform(-0.1, 0.1); sp = rnd.uniform(30, 64); up = rnd.uniform(14, 34); f0 = F(T_st); fr = []
    P0 = (cbx0 + 8 * math.cos(a), cby_fall + 8 * math.sin(a), 1.0); s0 = rnd.uniform(3.0, 6.0)
    L_ = [[], [], []]; S_ = []
    for j, tt in enumerate([0.0, 0.15, 0.3, 0.5, 0.75, 1.1]):
        z = max(0.8, P0[2] + up * tt - 0.5 * 14 * tt * tt)
        p = (P0[0] + sp * tt * math.cos(a) / (1 + tt), P0[1] + sp * tt * math.sin(a) / (1 + tt), z)
        for i in range(3): L_[i].append((f0 + F(tt), p[i]))
        S_.append((f0 + F(tt), s0 * (1.0 - tt / 1.1) if tt < 1.1 else 0.0))
    for i in range(3): sparse(o, 'location', i, [(f0 - 1, P0[i])] + L_[i]); sparse(o, 'scale', i, [(f0 - 1, 0.0)] + S_)

yT = CBY[F(b['taller'] + 0.4)]
for (px_, py_, ps_) in [(-15, yT + 8, 1.25), (17, yT - 4, 1.3), (-24, yT - 16, 1.15), (26, yT + 18, 1.2)]: palm(px_, py_, ps_)
# ---- bake Crawlback: gait from distance, knuckles dragging (grooves in the sand), the fall, the flattening; footfalls
CHALF = 2 * CB_HIP * math.sin(0.42)
CL, CR, CS, CW, CLEG, CARM, CJ, CE, CBRZ = [], [], [], [], [[], []], [[], []], [], [], []
dist = 0.0; prevp = None; CSTEPS = []; GR = [[], []]; GROOVE_Y0 = CBY[0]
for t in ts:
    s = cb_state(t)
    if s is None:
        CL.append((0, -900, -400)); CR.append((0, 0, 0)); CS.append(1.0); CW.append(CBH); CLEG[0].append(0); CLEG[1].append(0); CARM[0].append(0); CARM[1].append(0)
        CJ.append(0.1); CE.append(1.0); CBRZ.append(0.0); GR[0].append(None); prevp = None; continue
    if prevp is not None and s['moving']:
        d_ = abs(s['y'] - prevp)
        if int((dist + d_) / CHALF) > int(dist / CHALF): CSTEPS.append(round(t, 3))
        dist += d_
    prevp = s['y']; ph = dist / CHALF * math.pi; mv = 1.0 if s['moving'] else 0.0
    CL.append((s['x'], s['y'], abs(math.sin(ph)) * 0.6 * mv)); CR.append((s['tilt'], 0.03 * math.sin(ph) * mv, s['yaw'])); CS.append(s['flat'])
    CW.append(CBH + 0.04 * math.sin(ph * 2) * mv if s['tilt'] == 0 else CBH * 0.3)
    CLEG[0].append(math.sin(ph) * 0.42 * mv); CLEG[1].append(-math.sin(ph) * 0.42 * mv)
    CARM[0].append(s['armL'] + 0.06 * math.sin(ph) * mv); CARM[1].append(s['armR'] - 0.06 * math.sin(ph) * mv)
    CJ.append(s['jaw']); CE.append(s['eye']); CBRZ.append(s['brow']); GR[0].append(s['y'])
bake_xyz(CB, 'location', CL); bake_xyz(CB, 'rotation_euler', CR); TP.keys(CB, 'scale', 1, frames, CS)
TP.keys(CBW, 'rotation_euler', 0, frames, CW)
TP.keys(CBL['L'], 'rotation_euler', 0, frames, CLEG[0]); TP.keys(CBL['R'], 'rotation_euler', 0, frames, CLEG[1])
TP.keys(CBA['L'], 'rotation_euler', 0, frames, CARM[0]); TP.keys(CBA['R'], 'rotation_euler', 0, frames, CARM[1])
TP.keys(JAW, 'rotation_euler', 0, frames, [-v for v in CJ])
for e in CBEYES:
    for i in (0, 2): TP.keys(e, 'scale', i, frames, CE)
TP.keys(CBBROW, 'location', 2, frames, [9.9 + 0.9 * v for v in CBRZ])
# the two grooves: from far behind him up to his trailing knuckles (hands trail ~6 behind the root, at x = +-7.2)
for gi, sx in enumerate((-1, 1)):
    LOC, SCY = [], []
    for k, t in enumerate(ts):
        yy = GR[0][k]
        if yy is None or t >= b['turns']: LOC.append((0, 0, -300)); SCY.append(1.0); continue
        y0 = yy - 400.0; y1 = yy - 6.5; LOC.append((sx * 7.2, (y0 + y1) / 2, 0.05)); SCY.append(y1 - y0)
    bake_xyz(GROOVE[gi], 'location', LOC); TP.keys(GROOVE[gi], 'scale', 1, frames, SCY)

# ---- peanuts: Milo tips the cart over the front corner rail; each peanut flies, bounces, rolls and settles in the sand
T_L = b['and_d'] - 0.05
ex_, ey_, _ = ele_pos(T_L)
LAUNCH = (ex_ + 22.4, ey_ + 41.2, 75.0 + 2.6)
PV = []
for k in range(NPEA):
    t0 = T_L + 0.08 + k * 0.016; p = list(LAUNCH); p[0] += rnd.uniform(-0.6, 0.6); p[1] += rnd.uniform(-0.8, 0.8)
    v = [rnd.uniform(0.2, 1.6), rnd.uniform(5.5, 9.5), rnd.uniform(3.0, 8.5)]; rot = [rnd.uniform(0, 3)] * 3; w = [rnd.uniform(-9, 9) for _ in range(3)]
    PV.append(dict(t0=t0, p=p, v=v, r=rot, w=w, rest=False, land=None))
T_EAT0, T_EAT1 = b['eats'] - 0.05, b['eats'] + 0.65
order = list(range(NPEA)); rnd.shuffle(order); EATEN = {k: T_EAT0 + (T_EAT1 - T_EAT0) * i / NPEA for i, k in enumerate(order)}
PL = {k: [[], [], []] for k in range(NPEA)}; PR = {k: [[], [], []] for k in range(NPEA)}; LANDS = []
fA, fB = F(T_L) - 1, F(T_EAT1) + 2; SUB = 8; dt = 1.0 / (FPS * SUB)
for f in range(fA, fB + 1):
    t = f / FPS
    for k, q in enumerate(PV):
        for _ in range(SUB):
            tt = t - (SUB - 1 - _) * dt
            if tt < q['t0'] or q['rest']: continue
            q['v'][2] -= G * dt
            for i in range(3): q['p'][i] += q['v'][i] * dt; q['r'][i] += q['w'][i] * dt
            if q['p'][2] < 0.62:
                q['p'][2] = 0.62
                if q['land'] is None: q['land'] = tt; LANDS.append(round(tt, 3))
                if abs(q['v'][2]) < 2.0: q['v'] = [q['v'][0] * 0.9, q['v'][1] * 0.9, 0.0]; q['w'] = [w_ * 0.9 for w_ in q['w']]
                else: q['v'] = [q['v'][0] * 0.55, q['v'][1] * 0.55, -q['v'][2] * 0.3]; q['w'] = [w_ * 0.6 for w_ in q['w']]
                if math.hypot(q['v'][0], q['v'][1]) < 0.3 and q['v'][2] == 0.0: q['rest'] = True; q['r'][0] = 0.0; q['r'][1] = 0.0
        if t < q['t0'] or t >= EATEN[k]: pos = (0, 0, -300)
        else: pos = tuple(q['p'])
        for i in range(3): PL[k][i].append(pos[i]); PR[k][i].append(q['r'][i])
for k, o in enumerate(PEAS):
    fr = list(range(fA, fB + 1))
    for i in range(3): TP.keys(o, 'location', i, fr, PL[k][i]); TP.keys(o, 'rotation_euler', i, fr, PR[k][i])
PILE = (sum(q['p'][0] for q in PV) / NPEA, sum(q['p'][1] for q in PV) / NPEA)
print('peanut pile at', [round(v, 1) for v in PILE], 'elephant', round(ex_, 1), round(ey_, 1), 'landing', min(LANDS) if LANDS else None, max(LANDS) if LANDS else None, flush=True)

# ---- the townsfolk (deck-local positions; z = 0 is the deck)
HIDE = (0.0, -400.0, -200.0)
SCHED = {n: [] for n in CAST}
s_ = lambda n, t0, t1, fn: SCHED[n].append((t0, t1, fn))
def walk_line(p0, p1, t0, t1, emo='smile', act='walk', after='idle', **k):
    yaw = face_dir(p1[0] - p0[0], p1[1] - p0[1])
    def fn(t):
        u = (t - t0) / max(0.01, t1 - t0)
        return dict(pos=L3(p0, p1, min(max(u, 0), 1)), yaw=yaw, act=act if 0 <= u < 1 else after, emo=emo, **k)
    return fn
def stand(p, yaw, act='idle', emo='smile', **k): return lambda t: dict(pos=p, yaw=yaw, act=act, emo=emo, **k)
FW = WALLY + 1.3                                           # where people stand at the back wall
S0 = sh['deck'][0]; S1 = sh['houses'][1]
s_('you', S0, sh['deck'][1], stand((2.2, 8.0, 0), 0.0, 'wave', 'happy'))
s_('milo', S0, sh['deck'][1], stand((-1.6, 12.5, 0), face_dir(0.3, -1), 'wave', 'happy'))
s_('res4', S0, S1, walk_line((-2.2, 20, 0), (-2.2, -8, 0), S0, S1, emo='smile'))
s_('lady', S0, S1, walk_line((-3.8, 24, 0), (-3.8, -6, 0), S0, S1 + 1, emo='happy'))
s_('res5', S0, S1, walk_line((1.2, 26, 0), (1.2, 2, 0), S0 - 1, S1 + 1, emo='smile'))
s_('dad', S0, S1, stand((-3.0, -24, 0), face_dir(1, 0), 'idle', 'happy'))
s_('mum', S0, S1, stand((-1.2, -24, 0), face_dir(-1, 0), 'idle', 'smile'))
s_('you', sh['reveal'][0], S1, stand((2.0, -6, 0), face_dir(-1, 0.2), 'wave', 'happy'))
s_('milo', sh['reveal'][0], S1, stand((0.4, -5.4, 0), face_dir(1, -0.2), 'wave', 'happy'))
# the rule
s_('lady', *sh['rule'], lambda t: dict(pos=(-1.2, -6.0, 0), yaw=face_dir(1, 0), act='point', emo='talk' if (math.sin(t * 20) > 0 and t < b['never2'] + 1.0) else 'worried'))
s_('you', *sh['rule'], stand((1.7, -7.2, 0), face_dir(-1, 0.2), 'idle', 'nervous'))
s_('milo', *sh['rule'], stand((1.7, -4.8, 0), face_dir(-1, -0.2), 'idle', 'worried'))
s_('you', *sh['follow'], stand((0.8, FW, 0), 0.0, 'lean', 'scared'))
s_('dad', *sh['grownups'], lambda t: dict(pos=(-1.3, -31.0, 0), yaw=face_dir(1, 0), act='whisper', emo='talk' if math.sin(t * 22) > 0 else 'whisper', lean=12))
s_('mum', *sh['grownups'], stand((1.3, -31.0, 0), face_dir(-1, 0), 'idle', 'worried'))
# the stop: everyone lurches
def lurch(p0, p1, emo):
    yaw = face_dir(p1[0] - p0[0], p1[1] - p0[1])
    def fn(t):
        u = min(1.0, (t - sh['stop'][0]) / max(0.01, b['stops2'] - sh['stop'][0])); walking = t < b['stops2']
        ln = 28 * math.exp(-max(0.0, t - b['stops2']) * 4) * math.sin(min(math.pi, max(0.0, t - b['stops2']) * 6)) if t >= b['stops2'] else 0.0
        return dict(pos=L3(p0, p1, u), yaw=yaw, act='walk' if walking else 'idle', emo=emo if walking else 'shocked', lean=ln)
    return fn
s_('res4', *sh['stop'], lurch((-2.2, 2, 0), (-2.2, 7, 0), 'smile')); s_('res5', *sh['stop'], lurch((2.0, 12, 0), (2.0, 8, 0), 'smile'))
s_('lady', *sh['stop'], lurch((0.4, 4, 0), (0.4, 8, 0), 'smile')); s_('milo', *sh['stop'], lurch((3.2, 0, 0), (3.2, 4, 0), 'happy'))
# everyone runs to the back wall, then stares out
RUNNERS = [('you', 0.6, -12), ('milo', 2.4, -16), ('lady', -2.4, -14), ('dad', -4.4, -19), ('mum', 4.2, -20), ('res4', -0.8, -22), ('res5', -5.8, -10)]
for i, (n, xx, y0) in enumerate(RUNNERS):
    s_(n, *sh['run'], walk_line((xx, y0, 0), (xx, FW, 0), sh['run'][0] - 0.2 - 0.05 * i, sh['run'][1] - 0.1, emo='scared', act='run', after='lean'))
    s_(n, sh['coming'][0], sh['milo'][0], stand((xx, FW, 0), 0.0, 'lean', 'scared', shiver=True))
    if n != 'milo': s_(n, sh['milo'][0], sh['cheer'][0], stand((xx, FW, 0), 0.0, 'lean', 'scared'))
    s_(n, *sh['cheer'], lambda t, xx=xx, i=i: dict(pos=(xx, FW + 1.2, 0), yaw=math.pi, act='cheer', emo='happy', ph=i))
# Milo and the peanut cart: out of the shop, round to the front corner, tip it over the rail
MPATH = [(sh['milo'][0] - 0.3, 5.0, 28.0), (b['every'], 5.0, 37.5), (b['shop'] + 0.3, 9.0, 41.0), (b['and_d'] - 0.35, 17.6, 41.0)]
def mpos(t):
    for i in range(len(MPATH) - 1):
        if MPATH[i][0] <= t <= MPATH[i + 1][0]:
            u = (t - MPATH[i][0]) / (MPATH[i + 1][0] - MPATH[i][0]); return (lerp(MPATH[i][1], MPATH[i + 1][1], u), lerp(MPATH[i][2], MPATH[i + 1][2], u)), (MPATH[i + 1][1] - MPATH[i][1], MPATH[i + 1][2] - MPATH[i][2])
    return (MPATH[-1][1], MPATH[-1][2]), (1.0, 0.05)
def milo_fn(t):
    (x, y), (dx, dy) = mpos(t); moving = t < MPATH[-1][0]
    return dict(pos=(x, y, 0), yaw=face_dir(dx, dy), act='pushrun' if moving else ('push' if t < T_L + 0.6 else 'cheer'), emo='smug' if moving else 'happy', ph=2)
s_('milo', sh['milo'][0], sh['cheer'][0], milo_fn)
CARTL, CARTR, CARTT = [], [], []
for t in ts:
    if sh['milo'][0] - 0.3 <= t < sh['eats'][0]:
        (x, y), (dx, dy) = mpos(t); n_ = math.hypot(dx, dy) or 1.0; ux, uy = dx / n_, dy / n_
        CARTL.append((x + ux * 2.4, y + uy * 2.4, 0.0)); CARTR.append(math.atan2(-ux, uy))
        CARTT.append(-0.95 * ss((t - T_L) / 0.3) if t >= T_L else 0.0)
    else: CARTL.append((0, 0, -300)); CARTR.append(0.0); CARTT.append(0.0)
bake_xyz(CART, 'location', CARTL); TP.keys(CART, 'rotation_euler', 2, frames, CARTR); TP.keys(CARTB, 'rotation_euler', 0, frames, CARTT)
TP.keys(CARTPILE, 'location', 2, [0, F(T_L + 0.2)], [0.6, -300.0], 'CONSTANT')
# the look back, and the hundred more
s_('you', *sh['look'], walk_line((0.6, -31.5, 0), (0.6, FW, 0), sh['look'][0], b['again'] + 0.2, emo='happy', after='lean'))
s_('you', *sh['hundred'], lambda t: dict(pos=(0.6, FW, 0), yaw=0.0, act='lean', emo='shocked'))
s_('milo', *sh['look'], stand((-3.0, -33.5, 0), face_dir(0.4, -1), 'cheer', 'happy', ph=3))

def pose(act, t, d):
    P = dict(waist=0.0, armL=0.0, armR=0.0, armLz=0.0, armRz=0.0, legL=0.0, legR=0.0, headY=0.0, headP=0.0, bob=0.0)
    br = math.sin(t * 2.2) * 0.03
    P['armL'], P['armR'] = -br, br
    if act in ('walk', 'run', 'pushrun'):
        fq, am = (1.9, 0.62) if act == 'walk' else (3.3, 0.95)
        ph = t * 2 * math.pi * fq; P['legL'], P['legR'] = math.sin(ph) * am, -math.sin(ph) * am
        P['armL'], P['armR'] = -math.sin(ph) * am * 0.9, math.sin(ph) * am * 0.9; P['bob'] = abs(math.cos(ph)) * (0.18 if act == 'walk' else 0.3)
        if act != 'walk': P['waist'] = math.radians(12)
    if act in ('push', 'pushrun'): P['armL'] = P['armR'] = -1.35; P['armLz'], P['armRz'] = -0.15, 0.15
    if act == 'wave': P['armR'] = -2.7 + math.sin(t * 11) * 0.35; P['armRz'] = math.sin(t * 11) * 0.3
    if act == 'point': P['armR'] = -2.75; P['armRz'] = 0.15 + 0.08 * math.sin(t * 6); P['armL'] = -0.3
    if act == 'whisper': P['armR'] = -2.3; P['armRz'] = 0.55; P['headY'] = 0.25
    if act == 'lean': P['armL'] = P['armR'] = -1.4; P['armLz'], P['armRz'] = -0.2, 0.2; P['waist'] = math.radians(10); P['headP'] = -0.08
    if act == 'cheer':
        ph = t * 7.5 + d.get('ph', 0) * 1.3; P['armL'] = -2.9 + 0.25 * math.sin(ph); P['armR'] = -2.9 - 0.25 * math.sin(ph); P['armLz'], P['armRz'] = -0.35, 0.35
        P['bob'] = abs(math.sin(ph * 0.5)) * 1.1
    if d.get('look') is not None: P['headY'] = d['look']
    if d.get('headP') is not None: P['headP'] = d['headP']
    if d.get('shiver'): P['headY'] += math.sin(t * 40) * 0.03; P['armL'] += math.sin(t * 37) * 0.04; P['armR'] -= math.sin(t * 41) * 0.04
    P['waist'] += math.radians(d.get('lean', 0))
    return P
for n, av in CAST.items():
    LOC, ROT, W_, AL, AR, LL, LR, HY, HP, EMO = [], [], [], [], [], [], [], [], [], []
    for t in ts:
        d = None
        for (t0, t1, fn) in SCHED[n]:
            if t0 <= t < t1: d = fn(t); break
        if d is None: LOC.append(HIDE); ROT.append((0, 0, 0)); W_.append(0); AL.append((0, 0, 0)); AR.append((0, 0, 0)); LL.append(0); LR.append(0); HY.append(0); HP.append(0); EMO.append('smile'); continue
        P = pose(d['act'], t, d); x, y, z = d['pos']
        LOC.append((x, y, z + P['bob'] * av.scale)); ROT.append((0.0, 0, d['yaw'])); W_.append(P['waist'])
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

# the town bell: a damped pendulum (theta'' = -(g/L) sin theta - c theta'), pulled hard on "bells" and kept ringing
th, om, TH = 0.0, 0.0, []; BELLK = [b['bells'] - 0.05 + 0.55 * k for k in range(6)]; kicks = {F(t): 1.4 if i == 0 else 0.9 for i, t in enumerate(BELLK)}
for f in frames:
    om += kicks.get(f, 0.0) * (1 if th <= 0 else -1)
    for _ in range(4): om += (-(G / 3.0) * math.sin(th) - 0.5 * om) / (FPS * 4); th += om / (FPS * 4)
    TH.append(th)
TP.keys(BELL, 'rotation_euler', 0, frames, TH)
HORDE_POS = (0.0, Y2, 0.0)
TP.keys(HORDE, 'location', 2, [0, F(T_new)], [-900.0, 0.0], 'CONSTANT'); HORDE.location.x, HORDE.location.y = 0.0, Y2 - 0.0
TP.keys(HORDE, 'location', 1, [F(T_new), NF - 1], [Y2 + 30.0, Y2 + 30.0 + 6.0 * (DUR - T_new)])

# lights + time of day
tod_frames, tod_vals = [], []; prev = None
for f, t in zip(frames, ts):
    k = tod(shot_at(t)[1])
    if k != prev: tod_frames.append(f); tod_vals.append(k); prev = k
for i in range(2): TP.keys(nt, 'nodes["%s"].inputs[0].default_value' % mix[i].name, 0, tod_frames, [TODS[v]['m'][i] for v in tod_vals], 'CONSTANT')
TP.keys(nt, 'nodes["%s"].inputs[0].default_value' % mix[2].name, 0, tod_frames, [TODS[v]['stars'] for v in tod_vals], 'CONSTANT')
TP.keys(nt, 'nodes["Background"].inputs[1].default_value', 0, tod_frames, [TODS[v]['bg'] for v in tod_vals], 'CONSTANT')
TP.keys(SUN.data, 'energy', 0, tod_frames, [TODS[v]['sun'] for v in tod_vals], 'CONSTANT')
TP.keys(MOONL.data, 'energy', 0, tod_frames, [TODS[v]['moon'] for v in tod_vals], 'CONSTANT')
NIGHT = [1.0 if v == 'night' else 0.0 for v in tod_vals]
key_emis(LANT, tod_frames, [1.5 + 6.5 * n for n in NIGHT])
for L_ in LANTL: TP.keys(L_.data, 'energy', 0, tod_frames, [20 + 140 * n for n in NIGHT], 'CONSTANT')
for wm in WINS: key_emis(wm, tod_frames, [2.0 + 2.0 * n for n in NIGHT])
TP.keys(DFILL.data, 'energy', 0, tod_frames, [500 + 1500 * n for n in NIGHT], 'CONSTANT')
TP.keys(FACEL.data, 'energy', 0, tod_frames, [0 + 9000 * n for n in NIGHT], 'CONSTANT')
TP.keys(SUNDISC, 'location', 2, tod_frames, [70 if n == 0 else -500 for n in NIGHT], 'CONSTANT')
TP.keys(MOON, 'location', 2, tod_frames, [-500 if n == 0 else 260 for n in NIGHT], 'CONSTANT')
TP.keys(MOON_B, 'location', 2, tod_frames, [-500 if n == 0 else 220 for n in NIGHT], 'CONSTANT')

# ================================================================== CAMERA ======================================
def ele_mat(t):
    x, y, yaw = ele_pos(t); return Matrix.Translation((x, y, 0)) @ Matrix.Rotation(yaw, 4, 'Z')
def cb_root(t):
    s = cb_state(t)
    return Vector((0, 0, 0)) if s is None else Vector((s['x'], s['y'], 0))
def cb_head(t):
    s = cb_state(t)
    if s is None: return Vector((0, 0, 0))
    return Vector((s['x'], s['y'], 0)) + Matrix.Rotation(s['yaw'], 3, 'Z') @ Vector((0, -(18 + 6) * math.sin(CBH), CB_HIP + (18 + 6) * math.cos(CBH)))
def resolve(v, t):
    if isinstance(v, str):
        kind, _, rest = v.partition(':'); c = Vector(tuple(float(q) for q in rest.split(','))) if rest else Vector((0, 0, 0))
        if kind == 'e': return ele_mat(t) @ c
        if kind == 'd': return ele_mat(t) @ (c + Vector((0, 0, 75.0)))
        if kind == 'cb': return cb_root(t) + c
        if kind == 'cbh': return cb_head(t) + c
        if kind == 'pile': return Vector((PILE[0], PILE[1], 0)) + c
    return Vector(v)
CAMS = {
  'deck':     [(0, 'd:2.0,2.6,1.8', 'd:2.2,8,1.6', 26), (1, 'd:1.8,0.2,2.6', 'd:2.1,8,1.9', 24)],
  'reveal':   [(0, 'e:175,95,22', 'e:0,8,58', 22), (1, 'e:160,85,24', 'e:0,8,60', 23)],
  'mama':     [(0, 'e:44,135,26', 'e:0,58,62', 28), (1, 'e:38,125,28', 'e:0,58,64', 30)],
  'feet':     [(0, 'e:34,78,3.5', 'e:10,22,12', 20), (1, 'e:32,72,3.5', 'e:10,18,12', 21)],
  'houses':   [(0, 'd:34,-62,46', 'd:0,4,0', 24), (1, 'd:26,-54,40', 'd:0,6,0', 25)],
  'ropes':    [(0, 'e:88,-62,96', 'e:16,0,68', 24), (1, 'e:82,-56,94', 'e:16,2,68', 25)],
  'rule':     [(0, 'd:4.4,-13.0,2.5', 'd:-0.2,-5.8,2.0', 22), (1, 'd:4.0,-12.2,2.5', 'd:-0.4,-5.8,2.1', 25)],
  'follow':   [(0, 'd:2.8,-35.0,4.8', 'cbh:0,0,-14', 34), (1, 'd:2.6,-36.0,4.7', 'cbh:0,0,-12', 46)],
  'grownups': [(0, 'd:0.4,-23.6,2.8', 'd:0,-31,2.4', 22), (1, 'd:0.3,-24.6,2.8', 'd:0,-31,2.5', 24)],
  'crawl':    [(0, 'cb:16,48,5', 'cb:0,4,24', 22), (1, 'cb:14,44,5', 'cb:0,4,24', 22)],
  'taller':   [(0, 'cb:34,44,1.5', 'cb:0,0,22', 18), (1, 'cb:32,42,1.5', 'cb:0,0,23', 18)],
  'mouth':    [(0, 'cbh:7,34,-4', 'cbh:0,0,-3', 28), (1, 'cbh:5,28,-4', 'cbh:0,0,-3', 30)],
  'arms':     [(0, 'cb:24,-34,5', 'cb:5,-4,9', 22), (1, 'cb:22,-30,5', 'cb:5,-4,10', 22)],
  'gap':      [(0, 'cb:-8,-42,50', 'e:0,0,52', 24), (1, 'cb:-7,-38,50', 'e:0,0,52', 26)],
  'night':    [(0, 'e:70,150,10', 'e:0,20,62', 22), (1, 'e:62,140,10', 'e:0,20,64', 23)],
  'stop':     [(0, 'd:5.4,-4.5,2.9', 'd:0,6,1.8', 22), (1, 'd:5.4,-4.5,2.9', 'd:0,6,1.8', 22)],
  'tired':    [(0, 'e:12,104,60', 'e:0,60,62', 30), (1, 'e:10,98,59', 'e:0,60,61', 34)],
  'bells':    [(0, 'd:3,14,18.6', 'd:-14,14,18.2', 32), (1, 'd:2,14,18.8', 'd:-14,14,18.3', 36)],
  'run':      [(0, 'd:-7.5,-42.5,4.6', 'd:0,-28,1.8', 22), (1, 'd:-7.0,-42.5,4.4', 'd:0,-30,1.6', 24)],
  'coming':   [(0, 'd:1.0,-35.4,9.2', 'cbh:0,0,-10', 30), (1, 'd:1.0,-35.8,9.0', 'cbh:0,0,-10', 34)],
  'closer1':  [(0, 'd:-10.5,-40.6,4.2', 'cbh:0,0,-3', 50), (1, 'd:-10.5,-40.7,4.2', 'cbh:0,0,-3', 58)],
  'closer2':  [(0, 'd:-10.5,-40.8,4.2', 'cbh:0,0,0', 85), (1, 'd:-10.5,-40.8,4.2', 'cbh:0,0,0', 100)],
  'milo':     [(0, 'd:-3.0,27,3.4', 'd:5,34,1.5', 24), (1, 'd:-2.0,31,4.2', 'd:12,40,1.4', 24)],
  'dump':     [(0, 'e:52,98,5', 'e:20,58,34', 22), (1, 'e:50,96,5', 'e:22,62,24', 22)],
  'eats':     [(0, 'e:52,96,14', 'e:14,62,24', 22), (1, 'e:50,94,18', 'e:10,60,34', 24)],
  'ears':     [(0, 'e:0,128,64', 'e:0,55,64', 24), (1, 'e:0,122,64', 'e:0,55,65', 26)],
  'turn':     [(0, (170, Y_STOP - 40, 80), (0, Y_STOP - 46, 30), 18), (1, (165, Y_STOP - 46, 76), (0, Y_STOP - 52, 30), 18)],
  'charge':   [(0, 'cb:-150,62,22', 'cb:0,52,32', 20), (1, 'cb:-140,40,20', 'cb:0,22,30', 20)],
  'stomp':    [(0, 'cb:-52,-46,7', 'cb:0,-24,12', 20), (1, 'cb:-50,-46,7', 'cb:0,-24,11', 20)],
  'cheer':    [(0, 'd:0,-27.5,3.0', 'd:0,-37,2.0', 24), (1, 'd:0,-28.5,3.0', 'd:0,-37,2.1', 26)],
  'look':     [(0, 'd:2.4,-28.5,3.3', 'd:0.6,-40,2.2', 26), (1, 'd:2.0,-31.5,3.3', 'd:0.6,-40,2.2', 26)],
  'hundred':  [(0, 'd:2.0,-34.4,3.8', 'd:-6,-260,-36', 24), (1, 'd:1.7,-35.6,3.7', 'd:-6,-260,-36', 30)],
}
def cam_at(t):
    k, name, s0, s1 = shot_at(t); K = CAMS[name]; u = ss((t - s0) / max(0.01, s1 - s0)) if len(K) > 1 else 0.0
    p = resolve(K[0][1], t).lerp(resolve(K[-1][1], t), u); l = resolve(K[0][2], t).lerp(resolve(K[-1][2], t), u); lens = lerp(K[0][3], K[-1][3], u)
    shake = 0.0
    if name in ('reveal', 'mama', 'feet', 'night', 'turn', 'charge', 'dump', 'ears'):
        for st in ESTEPS:
            if 0 <= t - st < 0.5: shake += 0.25 * math.exp(-(t - st) * 8) * math.sin((t - st) * 60)
    if name in ('crawl', 'taller', 'arms', 'closer2', 'coming', 'closer1'):
        for st in CSTEPS:
            if 0 <= t - st < 0.4: shake += (0.04 if name in ('closer1', 'closer2', 'coming') else 0.14) * math.exp(-(t - st) * 9) * math.sin((t - st) * 70)
    if name == 'stop' and t >= b['stops2']: shake += 0.35 * math.exp(-(t - b['stops2']) * 5) * math.sin((t - b['stops2']) * 40)
    if name == 'stomp' and t >= T_st: shake += 1.6 * math.exp(-(t - T_st) * 5) * math.sin((t - T_st) * 55)
    if name == 'stomp' and T_HIT <= t < T_st: shake += 0.4 * math.exp(-(t - T_HIT) * 6) * math.sin((t - T_HIT) * 50)
    p = p + Vector((shake, 0.3 * shake, 0.6 * shake)); return p, l, lens
bpy.ops.object.camera_add(); cam = bpy.context.object; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.clip_start = 0.1; cam.data.clip_end = 5000; sc.camera = cam
cam.rotation_mode = 'QUATERNION'; CP, CQ, CL_ = [], [], []; qprev = None
for t in ts:
    p, l, lens = cam_at(t); q = (l - p).to_track_quat('-Z', 'Y')
    if qprev is not None and qprev.dot(q) < 0: q = -q
    qprev = q; CP.append(tuple(p)); CQ.append((q.w, q.x, q.y, q.z)); CL_.append(lens)
bake_xyz(cam, 'location', CP)
for i in range(4): TP.keys(cam, 'rotation_quaternion', i, frames, [q[i] for q in CQ])
TP.keys(cam.data, 'lens', 0, frames, CL_)

track = []
for f in frames:
    p = Vector(CP[f]); q = Quaternion(CQ[f]); Mx = q.to_matrix()
    track.append(dict(C=[round(v, 4) for v in p], R=[[round(Mx[r][c], 5) for c in range(3)] for r in range(3)], tanh=round(12.0 / CL_[f], 6)))
B.update(T_HIT=round(T_HIT, 3), T_ST=round(T_st, 3), T_L=round(T_L, 3), T_s0=round(T_s0, 3), T_s1=round(T_s1, 3))
json.dump(dict(fps=FPS, frames=NF, track=track, actors={}, vis={}, roll=[0.0] * NF, beats=B, flashes=[], shots=[[s, n] for s, n in SHOTS]),
          open(os.path.join(OUT, 'camera.json'), 'w'))
json.dump(dict(steps=[s for s in CSTEPS], esteps=ESTEPS, bells=[round(v, 3) for v in BELLK], lands=sorted(LANDS)[:1] + sorted(LANDS)[len(LANDS) // 2:len(LANDS) // 2 + 1] if LANDS else [],
               hit=round(T_HIT, 3), stomp=round(T_st, 3)), open(os.path.join(OUT, 'steps.json'), 'w'))
print('tracks written', NF, 'csteps', len(CSTEPS), 'esteps', len(ESTEPS), 'CB_Y', round(CB_Y, 1), 'Y_STOP', round(Y_STOP, 1), 'hit', round(T_HIT, 2), flush=True)

sc.render.use_persistent_data = True
LIST = [int(v) for v in (arg('--list', '') or '').split(',') if v]
if arg('--listfile', ''): LIST = [int(v) for v in open(arg('--listfile', '')).read().split()]
if LIST:
    for f in LIST:
        fp = os.path.join(OUT, 'f%04d.jpg' % f)
        if os.path.exists(fp) and os.path.getsize(fp) > 0: continue
        sc.frame_set(f); sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
    print('list done', flush=True)
