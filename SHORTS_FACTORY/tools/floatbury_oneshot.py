"""FLOATBURY (the town held up by balloons above the clouds). A blocky block-game town story rendered in Blender (Cycles) as a shot
list with hard cuts, timed to the user's voiceover (work/words.json). Original designs only: blocky avatars with face decals
(tools/blocky_faces.py), a blocky town on a floating island held up by hundreds of balloons over a sea of blocky clouds, the
Gulper (a lake-sized square mouth with block teeth and glowing eyes, waiting under the clouds) and a giant blocky hand at the end.
No logos or official avatars.
Physics: every balloon bunch is a damped spring pushed by the wind (gusty in the storm); popped balloons throw rubber scraps
that fly out, fall with drag and spin; the town's height follows a smooth curve (sinking as balloons burst, lifted by the giant
balloon); a crate falls ballistically into the mouth; cloud blocks are shoved aside where the island passes through.
Run: $BLENDER -b --factory-startup -P tools/floatbury_oneshot.py -- <out_dir> --words <words.json> --faces <dir>
     [--scale 0.5] [--spp 6] [--list f1,f2,...] [--listfile path]"""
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
rnd = random.Random(7)

# ---------------- beats from the voiceover ----------------
norm = lambda w: re.sub(r"[^a-z0-9]", '', w.lower())
CUES = [('i', 'i'), ('floats', 'floats'), ('its', 'its'), ('floatbury', 'floatbury'), ('held', 'held'), ('ten', 'ten'), ('balloons', 'balloons'),
        ('houses', 'houses'), ('shops', 'shops'), ('even', 'even'), ('school', 'school'), ('all', 'all'), ('string', 'string'), ('theres', 'theres'),
        ('rule', 'rule'), ('floatbury2', 'floatbury'), ('never', 'never'), ('pop0', 'pop'), ('balloon0', 'balloon'), ('because', 'because'),
        ('lives', 'lives'), ('under', 'under'), ('clouds1', 'clouds'), ('the_g', 'the'), ('grownups', 'grownups'), ('gulper', 'gulper'), ('a_m', 'a'),
        ('mouth', 'mouth'), ('lake', 'lake'), ('always1', 'always'), ('open', 'open'), ('always2', 'always'), ('waiting', 'waiting'), ('fall', 'fall'),
        ('but', 'but'), ('storm', 'storm'), ('hits', 'hits'), ('lightning', 'lightning'), ('pop1', 'pop'), ('pop2', 'pop'), ('pop3', 'pop'),
        ('one', 'one'), ('balloons2', 'balloons'), ('burst', 'burst'), ('the_w', 'the'), ('starts', 'starts'), ('sinking', 'sinking'), ('down', 'down'),
        ('clouds2', 'clouds'), ('the_g2', 'the'), ('gulper2', 'gulper'), ('opens', 'opens'), ('wide', 'wide'), ('everyone', 'everyone'),
        ('screams', 'screams'), ('so', 'so'), ('tilly', 'tilly'), ('runs', 'runs'), ('factory', 'factory'), ('turns', 'turns'), ('pump', 'pump'),
        ('full', 'full'), ('and_b', 'and'), ('blows', 'blows'), ('biggest', 'biggest'), ('seen', 'seen'), ('it', 'it'), ('pulls', 'pulls'),
        ('higher1', 'higher'), ('and_h', 'and'), ('higher2', 'higher'), ('we', 'we'), ('burst2', 'burst'), ('clouds3', 'clouds'), ('and_c', 'and'),
        ('cheers', 'cheers'), ('then', 'then'), ('moon', 'moon'), ('dark', 'dark'), ('i2', 'i'), ('look', 'look'), ('up', 'up'), ('and_s', 'and'),
        ('reaching', 'reaching'), ('strings', 'strings')]
b = {}; wi = 0
for key, cue in CUES:
    j = wi
    while norm(WORDS[j]['word']) != cue: j += 1
    b[key] = round(WORDS[j]['start'], 3); wi = j + 1
B = dict(b)

SHOTS = [(0.0, 'deck'), (b['floats'] - 0.25, 'reveal'), (b['its'] - 0.1, 'sign'), (b['held'] - 0.3, 'balloons'), (b['houses'] - 0.1, 'houses'),
         (b['shops'] - 0.1, 'candy'), (b['even'] - 0.1, 'school'), (b['all'] - 0.1, 'strings'), (b['theres'] - 0.1, 'rule'), (b['because'] - 0.1, 'edge'),
         (b['under'] - 0.1, 'under'), (b['the_g'] - 0.1, 'grownups'), (b['gulper'] - 0.1, 'gulper'), (b['a_m'] - 0.1, 'lake'), (b['always1'] - 0.1, 'teeth'),
         (b['always2'] - 0.1, 'eye'), (b['fall'] - 0.45, 'fall'), (b['but'] - 0.08, 'storm'), (b['lightning'] - 0.1, 'bolt'), (b['pop1'] - 0.08, 'pop1'),
         (b['pop2'] - 0.08, 'pop2'), (b['pop3'] - 0.08, 'pop3'), (b['one'] - 0.1, 'burst'), (b['the_w'] - 0.1, 'sink'), (b['down'] - 0.1, 'through'),
         (b['the_g2'] - 0.1, 'wide'), (b['everyone'] - 0.1, 'scream'), (b['so'] - 0.1, 'tilly'), (b['turns'] - 0.1, 'pumps'), (b['and_b'] - 0.1, 'inflate'),
         (b['biggest'] - 0.15, 'biggest'), (b['it'] - 0.1, 'up'), (b['higher1'] - 0.1, 'higher1'), (b['and_h'] - 0.08, 'higher2'), (b['we'] - 0.1, 'burstout'),
         (b['and_c'] - 0.05, 'cheer'), (b['then'] - 0.1, 'moon'), (b['i2'] - 0.1, 'lookup'), (b['and_s'] - 0.1, 'reach')]
def shot_at(t):
    k = 0
    for i, (s, n) in enumerate(SHOTS):
        if t >= s: k = i
    return k, SHOTS[k][1], SHOTS[k][0], (SHOTS[k + 1][0] if k + 1 < len(SHOTS) else DUR)
sh = {n: (s, e) for (n, s, e) in [(SHOTS[i][1], SHOTS[i][0], SHOTS[i + 1][0] if i + 1 < len(SHOTS) else DUR) for i in range(len(SHOTS))]}
TOD = {}
for n in ('deck', 'reveal', 'sign', 'balloons', 'houses', 'candy', 'school', 'strings', 'rule', 'edge', 'grownups'): TOD[n] = 'sunset'
for n in ('under', 'gulper', 'lake', 'teeth', 'eye', 'fall'): TOD[n] = 'below'
for n in ('storm', 'bolt', 'pop1', 'pop2', 'pop3', 'burst', 'sink'): TOD[n] = 'storm'
for n in ('through', 'wide', 'scream', 'tilly', 'pumps', 'inflate', 'biggest', 'up', 'higher1', 'higher2'): TOD[n] = 'deep'
for n in ('burstout', 'cheer', 'moon', 'lookup', 'reach'): TOD[n] = 'night'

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
    elif kind == 'ccube':                                                  # a soft cloud block (big bevel)
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; md = o.modifiers.new('bv', 'BEVEL'); md.width = 0.16; md.segments = 3; md.limit_method = 'NONE'
        bpy.ops.object.modifier_apply(modifier='bv')
    elif kind.startswith('cyl'): bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=1, vertices=int(kind[3:]))
    elif kind.startswith('cone'): bpy.ops.mesh.primitive_cone_add(radius1=1, radius2=0.0, depth=1, vertices=int(kind[4:]))
    elif kind.startswith('ico'): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=int(kind[3:]), radius=1)
    o = bpy.context.object; me = o.data; bpy.data.objects.remove(o)
    if kind.startswith(('cyl', 'ico', 'rcube', 'ccube')):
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
def ball(loc, rad, m, parent=None, sc_=(1, 1, 1), sub=3): return obj('ico%d' % sub, loc, (rad * sc_[0], rad * sc_[1], rad * sc_[2]), m, (0, 0, 0), parent)
def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; e.rotation_euler = rot
    if parent: e.parent = parent
    return e
def text(body, loc, size, m, rot=(math.pi / 2, 0, 0), extrude=0.12, parent=None):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    o = bpy.data.objects.new('txt', cu); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; o.data.materials.append(m)
    if parent: o.parent = parent
    return o
def stick(p0, p1, w, m, parent=None):
    """a thin box from p0 to p1 (local to parent)"""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
    o = box(tuple((p0 + p1) / 2), (w, w, L), m, parent=parent); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y'); return o
def world_studded(h, scale=0.25, rough=0.6, name=None):
    m = plastic(h, rough, name=name or 'wstud' + h); nt = m.node_tree; p = nt.nodes['Principled BSDF']
    gm = nt.nodes.new('ShaderNodeNewGeometry'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = STUD; ti.interpolation = 'Cubic'
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.35; bm.inputs['Distance'].default_value = 0.1
    nt.links.new(gm.outputs['Position'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], ti.inputs['Vector']); nt.links.new(ti.outputs['Color'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], p.inputs['Normal'])
    return m
def ss(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)
def lerp(a, c, u): return a + (c - a) * u
def L3(a, c, u): return tuple(lerp(a[i], c[i], u) for i in range(len(a)))
def face_dir(dx, dy): return math.atan2(dx, -dy)
frames = list(range(NF)); ts = [f / FPS for f in frames]
def bake_xyz(o, path, vals, interp='LINEAR'):
    for i in range(3): TP.keys(o, path, i, frames, [v[i] for v in vals], interp)
def sparse(o, path, idx, fv, interp='LINEAR'):
    fv = sorted(fv); TP.keys(o, path, idx, [f for f, v in fv], [v for f, v in fv], interp)
def keys_rle(o, path, idx, vals):
    """per-frame values, but only the frames where something changes (constant runs collapse to their ends)"""
    fr, vv = [], []
    for f, v in enumerate(vals):
        if 0 < f < len(vals) - 1 and abs(v - vals[f - 1]) < 1e-6 and abs(v - vals[f + 1]) < 1e-6: continue
        fr.append(f); vv.append(v)
    TP.keys(o, path, idx, fr, vv)
G = 24.5

# ================================================================== THE SEA OF CLOUDS (top at z = 0) ============
CLOUD_W = plastic('#fff6f2', 0.95, name='cloud'); CLOUD_P = plastic('#ffe4ec', 0.95, name='cloudp'); CLOUD_B = plastic('#f2e8ff', 0.95, name='cloudb')
HOLE = 70.0
for (cx, cy, sx, sy) in [(0, HOLE + 2000, 4000 + 2 * HOLE, 4000), (0, -HOLE - 2000, 4000 + 2 * HOLE, 4000), (HOLE + 2000, 0, 4000, 2 * HOLE), (-HOLE - 2000, 0, 4000, 2 * HOLE)]:
    box((cx, cy, -5.0), (sx, sy, 2.0), CLOUD_W)
for k in range(520):
    a = rnd.uniform(0, math.tau); r = HOLE + 10 + (rnd.random() ** 1.6) * 1800; s = rnd.uniform(18, 46) * (1 + r / 900)
    obj('ccube', (r * math.cos(a), r * math.sin(a), rnd.uniform(-4, 1.5)), (s, s * rnd.uniform(0.7, 1.2), s * rnd.uniform(0.22, 0.34)), rnd.choice((CLOUD_W, CLOUD_W, CLOUD_P, CLOUD_B)), (0, 0, rnd.uniform(0, 3)))
PUFFS = []                                                                         # the blocks over the hole (shoved aside when the island passes)
for k in range(90):
    while True:
        x, y = rnd.uniform(-HOLE - 6, HOLE + 6), rnd.uniform(-HOLE - 6, HOLE + 6)
        if math.hypot(x, y) < 96: break
    s = rnd.uniform(14, 24)
    o = obj('ccube', (x, y, rnd.uniform(-5, 1)), (s, s * rnd.uniform(0.8, 1.2), s * rnd.uniform(0.3, 0.45)), rnd.choice((CLOUD_W, CLOUD_P, CLOUD_B)), (0, 0, rnd.uniform(0, 3)))
    PUFFS.append((o, x, y, o.location.z))
# storm clouds (dark, high above; only during the storm)
STORMC = empty('stormclouds', (0, 0, -5000))
SCM = [plastic(c, 0.95) for c in ('#4a4a66', '#3c3c58', '#55557a')]
for k in range(70):
    a = rnd.uniform(0, math.tau); r = rnd.uniform(0, 700); s = rnd.uniform(60, 140)
    obj('ccube', (r * math.cos(a), r * math.sin(a), rnd.uniform(240, 300)), (s, s * rnd.uniform(0.7, 1.3), s * rnd.uniform(0.25, 0.4)), rnd.choice(SCM), (0, 0, rnd.uniform(0, 3)), STORMC)

# ================================================================== THE GULPER (under the clouds; the mouth faces up) ===
GZ = -170.0; LT, LH = 16.0, 7.0; W0, D0 = 110.0, 80.0
GSKIN, GLIP, GDARK = plastic('#7a4aa8', 0.6, name='gskin'), plastic('#b0306a', 0.45, name='glip'), plastic('#2a1a3a', 0.7, name='gdark')
TOOTH = plastic('#fffbe8', 0.3, name='tooth')
GULP = empty('gulper', (0, 0, GZ))
LIP = {k: empty('lip' + k, (0, 0, 0), GULP) for k in 'NSEW'}
SLAB = {}
for k in 'NS':
    box((0, 0, LH / 2), (1.0, LT, LH), GLIP, parent=LIP[k], r=True, name='lipbox' + k)
    sgn = 1 if k == 'N' else -1
    SLAB[k] = box((0, sgn * (LT / 2 + 700), -2.0), (3000, 1400, 4.0), GSKIN, parent=LIP[k])
for k in 'EW':
    box((0, 0, LH / 2 - 0.05), (LT, 1.0, LH - 0.1), GLIP, parent=LIP[k], r=True, name='lipbox' + k)
    sgn = 1 if k == 'E' else -1
    SLAB[k] = box((sgn * (LT / 2 + 700), 0, -2.0), (1400, D0 + 2 * LT, 4.0), GSKIN, parent=LIP[k])
LIPBOX = {k: bpy.data.objects['lipbox' + k] for k in 'NSEW'}
# teeth: square blocks along the inner edge of each lip (their positions follow the opening)
TEETH = []
for k, n in (('N', 15), ('S', 15), ('E', 11), ('W', 11)):
    for i in range(n):
        u = (i + 0.5) / n - 0.5; sgn = 1 if k in 'NE' else -1
        tz = rnd.uniform(5.5, 7.5); o = box((0, 0, LH + tz / 2 - 0.5), (4.2, 4.2, tz), TOOTH, parent=LIP[k], r=True); TEETH.append((o, k, u, sgn))
# the throat: a wide dark-red funnel with a glowing floor and a tongue
THR = plastic('#5a0f22', 0.6, name='throat')
for (x, y, sx, sy) in [(0, 82, 210, 4), (0, -82, 210, 4), (102, 0, 4, 164), (-102, 0, 4, 164)]:
    box((x, y, -80), (sx, sy, 160), THR, parent=GULP)
TFLOOR = emis_mat('#ff5a1f', 3.0, 'tfloor', base='#ff3a10'); box((0, 0, -160), (210, 168, 2), TFLOOR, parent=GULP)
TONGUE = box((0, -10, -150), (70, 90, 16), plastic('#ff6f8a', 0.35, name='tongue'), parent=GULP, r=True)
for k in range(10):
    s = rnd.uniform(6, 16); box((rnd.uniform(-90, 90), rnd.uniform(-70, 70), -155 + s * 0.3), (s, s, s * 0.6), THR, parent=GULP, r=True)
# eyes north of the mouth (on the north slab's lip, so they ride with it); glowing yellow, black slit pupils, lids, brows
EYE_Y = LT / 2 + 34; GEYES = []; GLIDS = []; GPUP = []
EYEM = emis_mat('#ffc400', 2.5, 'geye', base='#ffd000')
for sx in (-1, 1):
    e = empty('geye', (sx * 40, EYE_Y, 0.0), LIP['N']); box((0, 0, 1.0), (30, 18, 2.0), EYEM, parent=e, r=True)
    pu = empty('gpupil', (0, 0, 2.05), e); box((0, 0, 0), (4.2, 13, 0.4), plastic('#0c0a10', 0.3), parent=pu); GPUP.append(pu)
    ld = empty('glid', (0, 9.5, 2.2), e); box((0, -9.5, 0), (32, 19.5, 1.4), GSKIN, parent=ld); GLIDS.append(ld)
    box((0, 12.5, 3.2), (34, 4, 2.6), GDARK, parent=e, rot=(0, 0, -sx * 0.18))
    GEYES.append(e)
bpy.ops.object.light_add(type='AREA'); THL = bpy.context.object; THL.location = (0, 0, GZ - 150); THL.data.size = 160; THL.data.shape = 'RECTANGLE'; THL.data.size_y = 120
THL.data.color = (1.0, 0.36, 0.16); THL.data.energy = 0; THL.rotation_euler = (math.pi, 0, 0)
bpy.ops.object.light_add(type='AREA'); BFILL = bpy.context.object; BFILL.location = (0, -80, -30); BFILL.rotation_euler = (0.35, 0, 0); BFILL.data.size = 400; BFILL.data.color = (0.62, 0.5, 1.0); BFILL.data.energy = 0

# ================================================================== THE ISLAND + TOWN (deck-local, z = 0 is the deck) ==
TOWN = empty('town')
WOOD, WOOD2, TRIM = world_studded('#c8955a', 0.5, 0.6, 'wood'), plastic('#9a6a3a', 0.6), plastic('#ffffff', 0.35)
ROCK, ROCK2, GRASS = plastic('#8a6a4a', 0.8), plastic('#6f5238', 0.8), plastic('#5ccf4a', 0.6)
box((0, 0, -1.25), (72, 72, 2.5), WOOD, parent=TOWN)
box((0, 0, -2.9), (73, 73, 0.9), GRASS, parent=TOWN, r=True)
for (x, y, z, sx_, sy_, sz_, m) in [(0, 0, -5.6, 68, 68, 5, ROCK), (1, -1, -10.6, 54, 56, 6, ROCK2), (-3, 3, -15.6, 38, 34, 6, ROCK), (2, -2, -20.4, 20, 18, 5, ROCK2), (0, 1, -24.0, 8, 8, 4, ROCK)]:
    box((x, y, z), (sx_, sy_, sz_), m, parent=TOWN, r=True)
for k in range(26):
    a = rnd.uniform(0, math.tau); r = rnd.uniform(8, 30); s = rnd.uniform(3, 7)
    box((r * math.cos(a), r * math.sin(a), -6 - (30 - r) * 0.45 - s * 0.3), (s, s * rnd.uniform(0.8, 1.2), s), rnd.choice((ROCK, ROCK2)), (0, 0, rnd.uniform(0, 3)), TOWN, r=True)
box((0, -17, 0.04), (24, 28, 0.08), world_studded('#a6abb8', 0.5, 0.6, 'plaza'), parent=TOWN)
box((0, 12.5, 0.04), (36, 5, 0.08), plastic('#8a8f9c', 0.7), parent=TOWN)
for sx in (-1, 1):
    box((sx * 14, 0, 0.04), (4, 30, 0.08), plastic('#8a8f9c', 0.7), parent=TOWN)
# railing
for sx in (-1, 1):
    box((sx * 35.6, 0, 1.5), (0.4, 71.6, 0.35), WOOD2, parent=TOWN); box((0, sx * 35.6, 1.5), (71.6, 0.4, 0.35), WOOD2, parent=TOWN)
    for v in range(-35, 36, 4):
        box((sx * 35.6, v, 0.75), (0.4, 0.4, 1.5), WOOD2, parent=TOWN); box((v, sx * 35.6, 0.75), (0.4, 0.4, 1.5), WOOD2, parent=TOWN)
# buildings (front faces local -y; yaw turns it)
WINS = []
def gable(par, W, D, h, z0, m):
    me = bpy.data.meshes.new('roof'); bm_ = bmesh.new(); hx = W / 2 + 0.6; hy = D / 2 + 0.7
    V = [(-hx, -hy, 0), (-hx, hy, 0), (-hx, 0, h), (hx, -hy, 0), (hx, hy, 0), (hx, 0, h)]; vs = [bm_.verts.new(v) for v in V]
    for f in [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)]: bm_.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces); bm_.to_mesh(me); bm_.free()
    o = bpy.data.objects.new('roof', me); sc.collection.objects.link(o); o.location = (0, 0, z0); o.data.materials.append(m); o.parent = par; return o
def building(cx, cy, yaw, col, rcol, W=10, D=9, H=7.0, roof_h=4.0, door_x=0.0, wins=True, name='bld'):
    e = empty(name, (cx, cy, 0), TOWN, (0, 0, yaw)); fy = -D / 2
    box((0, 0, H / 2), (W, D, H), plastic(col, 0.42), parent=e)
    if roof_h: gable(e, W, D, roof_h, H, studded(rcol, 1.0, name='r' + rcol))
    else: box((0, 0, H + 0.3), (W + 0.6, D + 0.6, 0.6), plastic(rcol, 0.45), parent=e)
    box((door_x, fy - 0.06, 1.9), (2.6, 0.12, 3.8), TRIM, parent=e); box((door_x, fy - 0.14, 1.8), (2.1, 0.1, 3.5), plastic('#8a5a35', 0.5), parent=e)
    box((door_x + 0.7, fy - 0.22, 1.8), (0.3, 0.1, 0.3), plastic('#ffd21e', 0.3), parent=e)
    if wins:
        wm = emis_mat('#ffc36a', 0.0, 'win', base='#fff0c8'); WINS.append(wm)
        for dx in ([-W / 2 + 2.0, W / 2 - 2.0] if W < 13 else [-W / 2 + 2.0, -W / 6, W / 6, W / 2 - 2.0]):
            if abs(dx - door_x) < 2.2: continue
            box((dx, fy - 0.05, 4.4), (2.0, 0.12, 2.0), wm, parent=e); box((dx, fy - 0.1, 4.4), (2.4, 0.1, 0.25), TRIM, parent=e); box((dx, fy - 0.1, 4.4), (0.25, 0.1, 2.4), TRIM, parent=e)
    return e
FAC = building(0, 4, 0.0, '#ffd84a', '#e8352c', W=14, D=12, H=10.0, roof_h=0, door_x=4.6, name='factory')
box((0, -6.1, 8.3), (11.5, 0.2, 2.0), plastic('#e8352c', 0.4), parent=FAC)
text('BALLOONS', (0, -6.25, 8.3), 1.4, plastic('#ffffff', 0.3, 1.2), extrude=0.05, parent=FAC)
cyl((0, 0, 11.0), 1.7, 2.2, plastic('#9aa3b8', 0.3), parent=FAC); cyl((0, 0, 12.2), 2.1, 0.5, plastic('#e8352c', 0.35), parent=FAC)
PIST, NEEDLE = [], []
PIPE = plastic('#9aa3b8', 0.3)
for i, px in enumerate((-6.0, -3.5, -1.0)):
    box((px, -7.3, 0.25), (1.9, 1.9, 0.5), plastic('#30323a', 0.5), parent=FAC)
    cyl((px, -7.3, 2.6), 0.75, 4.2, plastic(('#3d8bff', '#5ccf4a', '#ff8f3d')[i], 0.35), parent=FAC)
    pe = empty('piston', (px, -7.3, 4.7), FAC); box((0, 0, 0.9), (0.3, 0.3, 1.8), PIPE, parent=pe); box((0, 0, 1.8), (2.0, 0.35, 0.35), plastic('#30323a', 0.4), parent=pe); PIST.append(pe)
    stick((px, -7.3, 3.4), (px, -6.25, 3.4), 0.45, PIPE, FAC); stick((px, -6.25, 3.4), (px, -6.25, 10.3), 0.45, PIPE, FAC)
    stick((px, -6.25, 10.3), (px, -0.2, 10.3), 0.45, PIPE, FAC)
    ge = empty('gauge', (px, -6.16, 6.4), FAC, (math.pi / 2, 0, 0)); cyl((0, 0, 0), 0.8, 0.2, plastic('#ffffff', 0.3), parent=ge, v=24)
    cyl((0, 0, 0.11), 0.85, 0.06, plastic('#30323a', 0.4), parent=ge, v=24)
    nd = empty('needle', (0, 0, 0.14), ge); box((0, 0.3, 0), (0.1, 0.65, 0.05), plastic('#e8352c', 0.3), parent=nd); NEEDLE.append(nd)
stick((-6.0, -0.2, 10.3), (0.0, -0.2, 10.3), 0.5, PIPE, FAC)
box((-8.3, -7.5, 0.5), (1.2, 1.2, 1.0), plastic('#30323a', 0.5), parent=FAC)
LEVER = empty('lever', (-8.3, -7.5, 1.0), FAC); box((0, 0, 1.5), (0.3, 0.3, 3.0), PIPE, parent=LEVER); ball((0, 0, 3.1), 0.45, plastic('#e8352c', 0.3), LEVER)
SCHOOL = building(0, 24, 0.0, '#e8463e', '#7a1f1a', W=16, D=10, H=9.0, roof_h=4.5, name='school')
box((0, -5.1, 7.8), (8.0, 0.2, 1.8), plastic('#1d2a6e', 0.4), parent=SCHOOL); text('SCHOOL', (0, -5.25, 7.8), 1.3, plastic('#ffffff', 0.3, 1.2), extrude=0.05, parent=SCHOOL)
CANDY = building(22, -10, -math.pi / 2, '#ff9fd0', '#ffffff', W=12, D=10, H=7.0, roof_h=0, door_x=0.0, name='candy')
for i in range(8): box((-5.25 + i * 1.5, -6.0, 5.8), (1.5, 2.6, 0.2), plastic('#e8352c' if i % 2 == 0 else '#ffffff', 0.4), rot=(math.radians(-20), 0, 0), parent=CANDY)
box((0, -5.1, 7.6), (9.6, 0.25, 1.8), plastic('#7a1f4f', 0.4), parent=CANDY); text('CANDY', (0, -5.3, 7.6), 1.4, plastic('#ffd21e', 0.3, 1.4), extrude=0.05, parent=CANDY)
cyl((0, 0, 10.0), 0.35, 5.0, plastic('#ffffff', 0.3), parent=CANDY)
LOLLI = empty('lolli', (0, 0, 13.2), CANDY, (math.pi / 2, 0, 0))
for i, (rr, c) in enumerate([(3.2, '#ff3b8a'), (2.5, '#ffffff'), (1.8, '#ff3b8a'), (1.1, '#ffffff'), (0.5, '#ff3b8a')]): cyl((0, 0, 0), rr, 0.8 + 0.02 * i, plastic(c, 0.3), parent=LOLLI)
HOUSE_C = [('#3d8bff', '#16336e'), ('#5ccf4a', '#245e1d'), ('#ff8f3d', '#7a3a12'), ('#b066ff', '#4a1d7a'), ('#2ed1c4', '#0f5a55')]
building(-22, -14, math.pi / 2, *HOUSE_C[0]); building(-22, 3, math.pi / 2, *HOUSE_C[1]); building(22, 8, -math.pi / 2, *HOUSE_C[2])
building(-21, 25, 0.0, *HOUSE_C[3]); building(21, 25, 0.0, *HOUSE_C[4])
# signs
RS = empty('rulesign', (-10.6, -13, 0), TOWN, (0, 0, math.pi / 2))
for dx in (-2.6, 2.6): box((dx, 0, 1.6), (0.35, 0.35, 3.2), WOOD2, parent=RS)
box((0, 0, 3.4), (6.4, 0.3, 2.6), plastic('#fff4d6', 0.5), parent=RS); box((0, 0.02, 3.4), (6.8, 0.25, 3.0), plastic('#e8352c', 0.5), parent=RS)
text('NEVER POP', (0, -0.2, 3.9), 0.85, plastic('#e8352c', 0.4), extrude=0.04, parent=RS); text('A BALLOON!', (0, -0.2, 2.9), 0.85, plastic('#e8352c', 0.4), extrude=0.04, parent=RS)
WS = empty('welcome', (-35.0, -14.0, 0), TOWN, (0, 0, -math.pi / 2))
for dx in (-7.2, 7.2): box((dx, 0, 2.6), (0.6, 0.6, 5.2), WOOD2, parent=WS)
box((0, 0, 4.6), (15.6, 0.45, 3.4), plastic('#3d8bff', 0.4), parent=WS); box((0, 0.05, 4.6), (16.4, 0.35, 4.0), plastic('#ffffff', 0.4), parent=WS)
text('FLOATBURY', (0, -0.3, 4.6), 2.0, plastic('#ffd21e', 0.3, 0.6), extrude=0.08, parent=WS)
for dx, c in ((-8.6, '#ff3b3b'), (8.6, '#2f8fff')):
    ball((dx, 0, 7.6), 1.1, plastic(c, 0.22), WS, (1, 1, 1.18)); stick((dx, 0, 5.2), (dx, 0, 6.3), 0.06, plastic('#ffffff', 0.4), WS)
# lanterns + flower boxes
LANT = emis_mat('#ffd27a', 0.0, 'lantern'); LANTL = []
for (lx, ly) in [(-8.5, -7.5), (8.5, -7.5), (-8.5, -22), (8.5, -22), (-9, -31.5), (9, -31.5)]:
    cyl((lx, ly, 2.6), 0.18, 5.2, plastic('#30323a', 0.4), parent=TOWN); box((lx, ly, 5.5), (0.9, 0.9, 1.0), LANT, parent=TOWN)
    bpy.ops.object.light_add(type='POINT', location=(0, 0, 0)); L_ = bpy.context.object; L_.parent = TOWN; L_.location = (lx, ly, 4.8)
    L_.data.energy = 0; L_.data.color = (1.0, 0.78, 0.5); L_.data.shadow_soft_size = 0.4; LANTL.append(L_)
for (fx_, fy_) in [(-5, -31.5), (5, -31.5), (-11.6, -18), (11.6, -18), (-11.6, -4), (11.6, -4)]:
    box((fx_, fy_, 0.5), (2.4, 1.2, 1.0), WOOD2, parent=TOWN)
    for j in range(3): ball((fx_ - 0.7 + 0.7 * j, fy_, 1.25), 0.38, plastic(rnd.choice(['#ff5fb4', '#ffd21e', '#ff3b3b', '#a259ff']), 0.4), TOWN, sub=2)
bpy.ops.object.light_add(type='AREA'); DFILL = bpy.context.object; DFILL.parent = TOWN; DFILL.location = (0, -10, 40); DFILL.data.energy = 0; DFILL.data.size = 60; DFILL.data.color = (0.75, 0.75, 1.0)

# ---- balloon bunches: posts round the edge, each a damped spring with its own balloons and strings
POSTS = [(-34, -34), (-20, -34), (20, -34), (34, -34), (34, -17), (34, 0), (34, 17), (34, 34), (17, 34), (0, 34), (-17, 34), (-34, 34), (-34, 17), (-34, 0), (-34, -17)]
BCOL = ['#ff3b3b', '#ff8f1f', '#ffd21e', '#3fd04a', '#2f8fff', '#a259ff', '#ff5fb4', '#22d3c5']
BMAT = {c: plastic(c, 0.2, name='bal' + c) for c in BCOL}
STRM = plastic('#ffffff', 0.5, name='string')
GROUPS = []; BALS = []
for (px, py) in POSTS:
    box((px, py, 2.4), (1.2, 1.2, 4.8), WOOD2, parent=TOWN, r=True); cyl((px, py, 4.3), 0.85, 0.5, plastic('#ffd21e', 0.4), parent=TOWN, v=16)
    GROUPS.append(empty('bunch', (px, py, 4.6), TOWN))
pts = []
for gi, (px, py) in enumerate(POSTS):
    ap = math.atan2(py - 4, px); n_ok = 0; tries = 0
    while n_ok < 20 and tries < 900:
        tries += 1; a = ap + rnd.uniform(-0.32, 0.32); r = rnd.uniform(29, 54); z = rnd.uniform(30, 80) - max(0, r - 44) * 0.8
        p = Vector((r * math.cos(a), 4 + r * math.sin(a), z))
        if any((p - q).length < 5.0 for q in pts): continue
        pts.append(p); n_ok += 1
        g = GROUPS[gi]; loc = p - Vector((px, py, 4.6)); c = rnd.choice(BCOL)
        be = empty('bal', tuple(loc), g); ball((0, 0, 0), 2.4, BMAT[c], be, (1, 1, 1.18), sub=2); obj('cone8', (0, 0, -2.95), (0.35, 0.35, 0.5), BMAT[c], (math.pi, 0, 0), be)
        st = stick((0, 0, 0), tuple(loc - Vector((0, 0, 3.1))), 0.07, STRM, g)
        BALS.append(dict(g=gi, e=be, s=st, loc=loc, col=c, deck=p))
NB = len(BALS)
GBAL = empty('giantbal', (0, 4, 12.45), TOWN); GBAL.scale = (0.001, 0.001, 0.001)
ball((0, 0, 1.0), 1.0, plastic('#ff2d3a', 0.18, name='giant'), GBAL, sub=4)
obj('cone16', (0, 0, 0.02), (0.12, 0.12, 0.12), plastic('#ff2d3a', 0.18, name='giant'), (math.pi, 0, 0), GBAL)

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
CAST = dict(you=Avatar('you', 'yellow', '#2f7fe0', '#1f2a55', hat='cap', hatcol='#ffd21e', scale=0.5),
            tilly=Avatar('tilly', 'light', '#ff5fb4', '#5a2a8a', hair='#8a4a1a', bun=True, scale=0.47),
            lady=Avatar('lady', 'light', '#a259ff', '#a259ff', hair='#e4e4ea', extra='dress', bun=True, scale=0.6),
            dad=Avatar('dad', 'tan', '#3fd04a', '#2a2a30', hair='#1d1c22', scale=0.62),
            mum=Avatar('mum', 'brown', '#ff8f1f', '#3a3a44', hair='#2a1a10', extra='sleeves', scale=0.6),
            res4=Avatar('res4', 'light', '#22d3c5', '#2a4a8a', hair='#c8702a', scale=0.6),
            res5=Avatar('res5', 'brown', '#ffd84a', '#3a3a44', hat='cap', hatcol='#3d6be0', scale=0.6))
for av in CAST.values(): av.root.parent = TOWN

# ================================================================== SKY THINGS: moon, the giant (head + arm + hand) =====
MOON_P = Vector((-525, -1125, 910))
MOON = ball(tuple(MOON_P), 60, emis_mat('#f4f1ff', 3.0, 'moon'))
GIANT_M = plastic('#3d3358', 0.6, name='giant_skin'); GIANT_D = plastic('#1c1628', 0.8)
HEADG = empty('ghead', (0, 0, -9000))
box((0, 0, 0), (300, 260, 300), plastic('#15111f', 0.8, name='giant_head'), parent=HEADG, r=True)
GEYEM = emis_mat('#ffd34a', 0.0, 'gianteye', base='#3a3020'); GE2 = []
for sx in (-1, 1): GE2.append(box((sx * 70, -131, 30), (70, 4, 30), GEYEM, parent=HEADG))
HAND = empty('hand', (0, 0, -9000)); HAND.rotation_mode = 'XYZ'; HAND.scale = (1.6, 1.6, 1.6)
box((0, 0, 0), (36, 12, 34), GIANT_M, parent=HAND, r=True)
FING = []
for i, fx_ in enumerate((-13.5, -4.5, 4.5, 13.5)):
    k1 = empty('fing', (fx_, 0, -17), HAND); box((0, 0, -7), (7.5, 9, 14), GIANT_M, parent=k1, r=True)
    k2 = empty('fing2', (0, 0, -14), k1); box((0, 0, -6), (7, 8.5, 12), GIANT_M, parent=k2, r=True); box((0, -3, -11.2), (5.5, 3, 2.4), GIANT_D, parent=k2)
    FING.append((k1, k2))
TH1 = empty('thumb', (-19, -3, -2), HAND, (0, 0.6, 0)); box((0, 0, -9), (7, 8, 18), GIANT_M, parent=TH1, r=True)
ARM = box((0, 0, -9000), (24, 22, 1.0), GIANT_M, r=True)
bpy.ops.object.light_add(type='AREA'); HANDL = bpy.context.object; HANDL.parent = HAND; HANDL.location = (0, -10, -70); HANDL.rotation_euler = (math.pi, 0, 0)
HANDL.data.size = 40; HANDL.data.color = (1.0, 0.75, 0.5); HANDL.data.energy = 60000
ARM.rotation_mode = 'QUATERNION'

# ================================================================== EFFECTS: shards, crate, bolts, rain =====
SHARDS = {c: [box((0, 0, -3000), (0.9, 0.7, 0.1), BMAT[c]) for _ in range(34)] for c in BCOL}
CRATE = empty('crate', (0, 0, -3000)); box((0, 0, 0), (5, 5, 5), WOOD2, parent=CRATE, r=True)
for z_ in (-1.6, 1.6): box((0, 0, z_), (5.2, 5.2, 0.6), plastic('#6a4220', 0.6), parent=CRATE)
BOLTM = emis_mat('#cfe0ff', 60.0, 'bolt', base='#ffffff')
def make_bolt(seed):
    r_ = random.Random(seed); e = empty('bolt', (0, 0, -9000)); p = Vector((0, 0, 0)); pts_ = [p.copy()]
    for k in range(16):
        p = p + Vector((r_.uniform(-14, 14), r_.uniform(-6, 6), -r_.uniform(14, 24))); pts_.append(p.copy())
    for a_, c_ in zip(pts_[:-1], pts_[1:]): stick(tuple(a_), tuple(c_), 1.3, BOLTM, e)
    q = pts_[6]
    for k in range(4):
        q2 = q + Vector((r_.uniform(10, 22), r_.uniform(-5, 5), -r_.uniform(12, 20))); stick(tuple(q), tuple(q2), 0.8, BOLTM, e); q = q2
    return e
BOLTS = [make_bolt(s) for s in (3, 8, 21)]
RAINM = emis_mat('#cfd8ff', 0.6, 'rain', base='#dfe6ff')
bpy.ops.object.camera_add(); cam = bpy.context.object; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.clip_start = 0.1; cam.data.clip_end = 9000; sc.camera = cam
RAIN = []; RH = 44.0
for s_i in range(4):
    me = bpy.data.meshes.new('rain'); bm_ = bmesh.new()
    for k in range(70):
        d = rnd.uniform(4, 40); x = rnd.uniform(-0.62, 0.62) * d; y = rnd.uniform(-RH / 2, RH * 1.5); L = rnd.uniform(1.2, 2.2)
        for v in bmesh.ops.create_cube(bm_, size=1.0)['verts']: v.co = Vector((v.co.x * 0.05 + x, v.co.y * L + y, v.co.z * 0.05 - d))
    bm_.to_mesh(me); bm_.free(); o = bpy.data.objects.new('rain', me); sc.collection.objects.link(o); o.data.materials.append(RAINM); o.parent = cam
    o.rotation_euler = (0, 0, 0.12); RAIN.append(o)

# ================================================================== LIGHT + SKY ===================================
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['From Min'].default_value = -0.2; rm.inputs['From Max'].default_value = 1.0
nt.links.new(sep.outputs['Z'], rm.inputs['Value'])
def ramp(stops):
    r_ = nt.nodes.new('ShaderNodeValToRGB'); el = r_.color_ramp.elements; el[0].position, el[0].color = stops[0][0], (*hexc(stops[0][1]), 1); el[1].position, el[1].color = stops[-1][0], (*hexc(stops[-1][1]), 1)
    for p_, c_ in stops[1:-1]: e = el.new(p_); e.color = (*hexc(c_), 1)
    nt.links.new(rm.outputs['Result'], r_.inputs['Fac']); return r_
SKY = dict(sunset=ramp([(0.0, '#ffb07a'), (0.2, '#ff8fa0'), (0.5, '#b071d8'), (1.0, '#4048b8')]), storm=ramp([(0.0, '#5a5a8a'), (0.45, '#3a3a64'), (1.0, '#1c1c3a')]),
           night=ramp([(0.0, '#3a46b8'), (0.4, '#26308c'), (1.0, '#0e1448')]))
vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 300; nt.links.new(tc.outputs['Generated'], vo.inputs['Vector'])
sr = nt.nodes.new('ShaderNodeMapRange'); sr.inputs['From Min'].default_value = 0.0; sr.inputs['From Max'].default_value = 0.05; sr.inputs['To Min'].default_value = 4.0; sr.inputs['To Max'].default_value = 0.0; sr.clamp = True
nt.links.new(vo.outputs['Distance'], sr.inputs['Value'])
mix = [nt.nodes.new('ShaderNodeMix') for _ in range(3)]
for m_ in mix: m_.data_type = 'RGBA'
nt.links.new(SKY['sunset'].outputs['Color'], mix[0].inputs[6]); nt.links.new(SKY['storm'].outputs['Color'], mix[0].inputs[7])
nt.links.new(mix[0].outputs[2], mix[1].inputs[6]); nt.links.new(SKY['night'].outputs['Color'], mix[1].inputs[7])
mix[2].blend_type = 'ADD'; nt.links.new(mix[1].outputs[2], mix[2].inputs[6]); nt.links.new(sr.outputs['Result'], mix[2].inputs[7])
nt.links.new(mix[2].outputs[2], bg.inputs['Color']); nt.links.new(bg.outputs[0], out.inputs['Surface'])
def sun(name, col, energy, rot):
    bpy.ops.object.light_add(type='SUN'); s_ = bpy.context.object; s_.name = name; s_.data.energy = energy; s_.data.color = col; s_.data.angle = math.radians(2)
    s_.rotation_euler = rot; return s_
SUN = sun('sun', (1.0, 0.66, 0.42), 0.0, (math.radians(74), 0, math.radians(-120)))
MOONL = sun('moonlight', (0.62, 0.68, 1.0), 0.0, (math.radians(40), 0, math.radians(200)))
FLASH = sun('flash', (0.8, 0.86, 1.0), 0.0, (math.radians(20), 0, math.radians(30)))
TODS = dict(sunset=dict(m=(0, 0), sun=3.0, moon=0.0, bg=1.1, stars=0.0, th=0.0, bf=0.0, df=500, win=0, rain=0, storm=0),
            below=dict(m=(0, 0), sun=0.0, moon=0.0, bg=0.5, stars=0.0, th=300000.0, bf=500000.0, df=0, win=0, rain=0, storm=0),
            storm=dict(m=(1, 0), sun=0.0, moon=1.6, bg=1.0, stars=0.0, th=0.0, bf=0.0, df=1600, win=1, rain=1, storm=1),
            deep=dict(m=(1, 0), sun=0.0, moon=0.0, bg=0.5, stars=0.0, th=300000.0, bf=250000.0, df=900, win=1, rain=1, storm=0),
            night=dict(m=(1, 1), sun=0.0, moon=3.2, bg=1.3, stars=1.0, th=0.0, bf=0.0, df=1500, win=1, rain=0, storm=0))

# ================================================================== MOTION ======================================
def pchip(xs, ys):
    xs = np.array(xs, float); ys = np.array(ys, float); h = np.diff(xs); d = np.diff(ys) / h; m = np.zeros_like(ys)
    for i in range(1, len(xs) - 1):
        if d[i - 1] * d[i] > 0: w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    def f(t):
        if t <= xs[0]: return float(ys[0])
        if t >= xs[-1]: return float(ys[-1])
        i = int(np.searchsorted(xs, t) - 1); u = (t - xs[i]) / h[i]
        h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
        return float(h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1])
    return f
T_SINK = b['the_w']; T_LIFT = b['pulls'] - 0.05
ZK = [(0, 70), (T_SINK, 70), (T_SINK + 1.5, 42), (b['clouds2'] + 0.1, 0), (b['opens'] + 0.6, -55), (b['everyone'] + 0.2, -90), (b['so'] + 0.5, -112),
      (b['seen'] + 0.2, -127), (T_LIFT, -128), (b['higher1'] + 0.1, -92), (b['burst2'] + 0.05, 0), (b['and_c'] + 0.3, 52), (b['cheers'] + 0.6, 68), (DUR, 71)]
ZF = pchip([k[0] for k in ZK], [k[1] for k in ZK])
def storm_amt(t): return ss((t - b['but'] + 0.2) / 1.0) * (1 - ss((t - b['burst2'] + 0.3) / 1.2))
def town_xf(t):
    z = ZF(t) + 0.8 * math.sin(0.6 * t); A = 0.010 + 0.03 * storm_amt(t)
    sink = ss((t - T_SINK) / 1.2) * (1 - ss((t - T_LIFT) / 2.5))
    rx = A * math.sin(0.9 * t) + 0.035 * sink * math.sin(1.7 * t + 0.4); ry = A * 0.8 * math.sin(0.71 * t + 1.3) + 0.03 * sink
    return z, rx, ry, 0.0
def town_mat(t):
    z, rx, ry, rz = town_xf(t); return Matrix.Translation((0, 0, z)) @ Euler((rx, ry, rz)).to_matrix().to_4x4()
TXF = [town_xf(t) for t in ts]
bake_xyz(TOWN, 'location', [(0, 0, v[0]) for v in TXF]); bake_xyz(TOWN, 'rotation_euler', [(v[1], v[2], v[3]) for v in TXF])

# ---- bunch springs (wind-driven); pops
GROT = []
for gi in range(len(GROUPS)):
    ph1, ph2 = rnd.uniform(0, 6), rnd.uniform(0, 6); th = [0.0, 0.0]; om = [0.0, 0.0]; K = (2 * math.pi * 0.32) ** 2; C = 1.3; R_ = []
    vz_prev = 0.0
    for f, t in enumerate(ts):
        A = 0.05 + 0.9 * storm_amt(t)
        vz = (TXF[min(NF - 1, f + 1)][0] - TXF[max(0, f - 1)][0]) * FPS / 2
        for k in range(4):
            tt = t + k / (FPS * 4)
            Fw = [A * (math.sin(1.3 * tt + ph1) + 0.6 * math.sin(2.9 * tt + ph2) + 0.4 * math.sin(5.3 * tt + ph1 * 2)),
                  A * (math.sin(1.1 * tt + ph2) + 0.5 * math.sin(3.7 * tt + ph1))]
            for i in range(2): om[i] += (-K * th[i] - C * om[i] + Fw[i]) / (FPS * 4); th[i] += om[i] / (FPS * 4)
        R_.append((th[0], th[1]))
    GROT.append(R_)
    TP.keys(GROUPS[gi], 'rotation_euler', 0, frames, [v[0] for v in R_]); TP.keys(GROUPS[gi], 'rotation_euler', 1, frames, [v[1] for v in R_])
def bal_world(i, t):
    f = min(NF - 1, max(0, F(t))); B_ = BALS[i]; px, py = POSTS[B_['g']]; rx, ry = GROT[B_['g']][f]
    return town_mat(t) @ (Matrix.Translation((px, py, 4.6)) @ Euler((rx, ry, 0)).to_matrix().to_4x4() @ B_['loc'])
# featured pops: three low balloons on the south-east side, then a sweep of bursts, then stragglers while sinking
cand = sorted(range(NB), key=lambda i: (BALS[i]['deck'].z) + 0.4 * abs(math.atan2(BALS[i]['deck'].y, BALS[i]['deck'].x) + 0.75) * 40)
FEAT = []
for i in cand:
    if BALS[i]['deck'].z < 52 and all((BALS[i]['deck'] - BALS[j]['deck']).length > 14 for j in FEAT): FEAT.append(i)
    if len(FEAT) == 3: break
POPT = {}
for k, i in enumerate(FEAT): POPT[i] = b['pop%d' % (k + 1)] + 0.02
rest = [i for i in range(NB) if i not in POPT]; rnd.shuffle(rest)
n1 = int(len(rest) * 0.55); n2 = int(len(rest) * 0.16)
sweep = sorted(rest[:n1], key=lambda i: math.atan2(BALS[i]['deck'].y - 4, BALS[i]['deck'].x))
t0_, t1_ = b['one'] - 0.05, b['the_w'] + 0.2
for k, i in enumerate(sweep): POPT[i] = t0_ + (t1_ - t0_) * (k / len(sweep)) ** 0.8 + rnd.uniform(-0.05, 0.05)
for i in rest[n1:n1 + n2]: POPT[i] = rnd.uniform(b['the_w'] + 0.3, b['everyone'])
POPS = []
for i, tp in POPT.items():
    TP.keys(BALS[i]['e'], 'scale', 0, [0, F(tp)], [1.0, 0.0], 'CONSTANT'); TP.keys(BALS[i]['e'], 'scale', 1, [0, F(tp)], [1.0, 0.0], 'CONSTANT')
    TP.keys(BALS[i]['e'], 'scale', 2, [0, F(tp)], [1.0, 0.0], 'CONSTANT')
    TP.keys(BALS[i]['s'], 'scale', 0, [0, F(tp)], [0.07, 0.0], 'CONSTANT'); TP.keys(BALS[i]['s'], 'scale', 1, [0, F(tp)], [0.07, 0.0], 'CONSTANT')
    POPS.append((tp, i))
POPS.sort()
# rubber scraps: fly out, drag + gravity, spin; pooled by colour
free_at = {c: [0.0] * len(SHARDS[c]) for c in BCOL}; SK = {}
for (tp, i) in POPS:
    c = BALS[i]['col']; P0 = bal_world(i, tp); n_ = 8 if i in FEAT else 2
    for _ in range(n_):
        pool = free_at[c]; j = min(range(len(pool)), key=lambda q: pool[q])
        if pool[j] > tp: continue
        pool[j] = tp + 1.45; o = SHARDS[c][j]; d = SK.setdefault(id(o), dict(o=o, L=[[], [], []], R=[[], [], []], S=[]))
        v = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.3, 1))).normalized() * rnd.uniform(7, 15); p = P0.copy(); f0 = F(tp)
        rr = [rnd.uniform(0, 3) for _ in range(3)]; ww = [rnd.uniform(-14, 14) for _ in range(3)]
        for i3 in range(3): d['L'][i3].append((f0 - 1, -3000.0 if i3 == 2 else 0.0))
        d['S'].append((f0 - 1, 0.0))
        tt = 0.0
        for st in range(14):
            dtt = 0.1
            if st > 0:
                for _ in range(10):
                    v.z -= 12.0 * dtt / 10; v *= math.exp(-2.2 * dtt / 10); p = p + v * (dtt / 10)
                tt += dtt
            ff = f0 + F(tt)
            for i3 in range(3): d['L'][i3].append((ff, p[i3])); d['R'][i3].append((ff, rr[i3] + ww[i3] * tt))
            d['S'].append((ff, 1.0 if tt < 1.25 else 0.0))
        for i3 in range(3): d['L'][i3].append((f0 + F(1.42), -3000.0 if i3 == 2 else 0.0))
        d['S'].append((f0 + F(1.42), 0.0))
for d in SK.values():
    for i3 in range(3):
        fv = {}
        for f_, v_ in d['L'][i3]: fv[f_] = v_
        sparse(d['o'], 'location', i3, list(fv.items()))
        if d['R'][i3]:
            fv = {}
            for f_, v_ in d['R'][i3]: fv[f_] = v_
            sparse(d['o'], 'rotation_euler', i3, list(fv.items()))
    fv = {}
    for f_, v_ in d['S']: fv[f_] = v_
    base = (0.9, 0.7, 0.1)
    for i3 in range(3): sparse(d['o'], 'scale', i3, [(f_, v_ * base[i3]) for f_, v_ in fv.items()], 'CONSTANT')

# ---- the giant balloon (pumped up in pulses), the pumps, the lever, the gauges
T_LEV = b['turns'] + 0.12; T_GB0, T_GB1 = b['and_b'] - 0.05, b['seen'] + 0.3; RMAX = 26.0
def gb_r(t):
    if t < T_GB0: return 0.001
    u = min(1.0, (t - T_GB0) / (T_GB1 - T_GB0)); base = RMAX * (1 - (1 - u) ** 1.6)
    pulse = 0.05 * math.sin(2 * math.pi * 5.0 * (t - T_GB0)) * (1 - u) * RMAX
    over = 1.0 + 0.04 * math.exp(-max(0, t - T_GB1) * 3) * math.sin(max(0, t - T_GB1) * 9) if t > T_GB1 else 1.0
    return max(0.001, (base + pulse) * over + 0.25 * math.sin(t * 1.3) * (u >= 1))
GR = [gb_r(t) for t in ts]
for i in range(3): TP.keys(GBAL, 'scale', i, frames, [r * (1.08 if i == 2 else 1.0) for r in GR])
for k, pe in enumerate(PIST):
    vals = []
    for t in ts:
        on = ss((t - T_LEV) / 0.4) * (1 - ss((t - b['it']) / 1.5))
        vals.append(4.7 + 0.15 * math.sin(t * 2.0 + k) * (1 - on) + on * (0.55 + 0.55 * math.sin(t * 2 * math.pi * 4.2 + k * 2.1)))
    TP.keys(pe, 'location', 2, frames, vals)
for k, nd in enumerate(NEEDLE):
    vals = []
    for t in ts:
        on = ss((t - T_LEV) / 0.8) * (1 - ss((t - b['it'] - 0.5) / 2.0))
        vals.append(lerp(1.9, -1.4 + 0.1 * math.sin(t * 31 + k), on))
    TP.keys(nd, 'rotation_euler', 2, frames, vals)
TP.keys(LEVER, 'rotation_euler', 0, frames, [lerp(-0.65, 0.75, ss((t - T_LEV) / 0.25)) for t in ts])

# ---- the Gulper: opening size (the lips slide), chomps, eyes, lids, pupils
T_CR0 = b['fall'] - 0.75; CR_P0 = Vector((14, -8, -40)); CR_V0 = -95.0
T_CH1 = None
for f in range(F(T_CR0), F(T_CR0 + 4)):
    tt = f / FPS - T_CR0
    if CR_P0.z + CR_V0 * tt - 0.5 * G * tt * tt < GZ + 1.0: T_CH1 = f / FPS; break
T_CH2 = b['higher1'] - 0.35
def mouth(t):
    W, D = W0, D0
    if T_CH1 is not None and T_CH1 - 0.02 <= t < T_CH1 + 1.2:
        u = ss((t - T_CH1 + 0.02) / 0.2); hold = T_CH1 + 0.3; v = u if t < hold else 1 - ss((t - hold) / 0.8)
        W, D = lerp(W0, 6.0, v), lerp(D0, 4.0, v)
    if t >= b['opens'] - 0.05:
        u = ss((t - b['opens'] + 0.05) / 0.9); W, D = lerp(W0, 190.0, u), lerp(D0, 150.0, u)
    if t >= T_CH2 - 0.02:
        hold = T_CH2 + 0.4
        if t < hold: u = ss((t - T_CH2 + 0.02) / 0.22); W, D = lerp(190.0, 6.0, u), lerp(150.0, 4.0, u)
        else: v = ss((t - hold) / 2.2); W, D = lerp(6.0, W0, v), lerp(4.0, D0, v)
    return W, D
MWD = [mouth(t) for t in ts]
keys_rle(LIP['N'], 'location', 1, [D / 2 + LT / 2 for W, D in MWD]); keys_rle(LIP['S'], 'location', 1, [-D / 2 - LT / 2 for W, D in MWD])
keys_rle(LIP['E'], 'location', 0, [W / 2 + LT / 2 for W, D in MWD]); keys_rle(LIP['W'], 'location', 0, [-W / 2 - LT / 2 for W, D in MWD])
keys_rle(LIPBOX['N'], 'scale', 0, [W + 2 * LT for W, D in MWD]); keys_rle(LIPBOX['S'], 'scale', 0, [W + 2 * LT for W, D in MWD])
keys_rle(LIPBOX['E'], 'scale', 1, [D for W, D in MWD]); keys_rle(LIPBOX['W'], 'scale', 1, [D for W, D in MWD])
for k in 'EW': keys_rle(SLAB[k], 'scale', 1, [D + 2 * LT for W, D in MWD])
for (o, k, u, sgn) in TEETH:
    if k in 'NS': keys_rle(o, 'location', 0, [u * (W - 4) for W, D in MWD]); o.location.y = -sgn * (LT / 2 - 2.4)
    else: keys_rle(o, 'location', 1, [u * (D - 4) for W, D in MWD]); o.location.x = -sgn * (LT / 2 - 2.4)
CRL = []
for t in ts:
    if T_CR0 <= t < (T_CH1 or 0) + 0.25:
        tt = t - T_CR0; CRL.append((CR_P0.x, CR_P0.y, CR_P0.z + CR_V0 * tt - 0.5 * G * tt * tt))
    else: CRL.append((0, 0, -3000))
bake_xyz(CRATE, 'location', CRL); TP.keys(CRATE, 'rotation_euler', 0, frames, [0.6 * t for t in ts]); TP.keys(CRATE, 'rotation_euler', 1, frames, [0.4 * t for t in ts])
def lid_open(t):
    v = 0.55
    if t >= sh['eye'][0]: v = lerp(0.55, 1.0, ss((t - b['waiting'] + 0.1) / 0.35))
    if t >= sh['storm'][0]: v = 0.6
    if t >= b['opens'] - 0.1: v = 1.0
    if t >= T_CH2 + 0.4: v = lerp(1.0, 0.45, ss((t - T_CH2 - 0.4) / 0.8))
    if (t * 0.23) % 1.0 < 0.03: v = 0.05
    return v
for ld in GLIDS: TP.keys(ld, 'scale', 1, frames, [max(0.02, 1.0 - lid_open(t)) for t in ts])
for sx, pu in zip((-1, 1), GPUP):
    vals = []
    for t in ts:
        v = 0.0
        if sh['eye'][0] <= t < sh['storm'][0]: v = -sx * 6.0 * ss((t - b['waiting']) / 0.3)
        if t >= b['opens'] - 0.1: v = -sx * 7.0
        vals.append(v)
    TP.keys(pu, 'location', 0, frames, vals)
# cloud blocks over the hole: shoved outward when the island passes through (down, then back up), drifting back slowly
T_PASS = []
for k, t in enumerate(ts[1:], 1):
    if (TXF[k - 1][0] - 8) * (TXF[k][0] - 8) <= 0: T_PASS.append(t)
for (o, x, y, z) in PUFFS:
    r = math.hypot(x, y) + 1e-3; ux, uy = x / r, y / r; push = max(0.0, 62 - r) * 0.9 + rnd.uniform(4, 10)
    L_ = [[(0, x)], [(0, y)], [(0, z)]]
    for tp in T_PASS:
        f0 = F(tp - 0.3); f1 = F(tp + 0.9); f2 = F(tp + 9.0)
        for i3, (a0, a1) in enumerate(((x, x + ux * push), (y, y + uy * push), (z, z + 4 * (1 if TXF[F(tp)][0] - TXF[F(tp) - 1][0] > 0 else -1)))):
            L_[i3] += [(f0, a0), (f1, a1), (f2, a0)]
    for i3 in range(3):
        fv = {}
        for f_, v_ in L_[i3]: fv[f_] = v_
        sparse(o, 'location', i3, list(fv.items()))

# ---- the giant: the head slides across the moon, the eyes light, the hand reaches down for the strings
mdir = (MOON_P - Vector((0, 0, 70))).normalized(); side = mdir.cross(Vector((0, 0, 1))).normalized()
HP_END = Vector((0, 0, 70)) + mdir * 850 - Vector((0, 0, 60))
T_E0, T_E1 = b['moon'] - 0.3, b['dark'] + 0.2
HL = []
for t in ts:
    if t < T_E0 - 0.5: HL.append((0, 0, -9000)); continue
    u = ss((t - T_E0) / (T_E1 - T_E0)); p = HP_END + side * lerp(420, 0, u) + Vector((0, 0, -10 * u))
    HL.append(tuple(p))
bake_xyz(HEADG, 'location', HL)
q = (Vector((0, 0, 70)) - HP_END); HEADG.rotation_euler = (0, 0, math.atan2(-q.x, q.y) + math.pi)
key_emis(GEYEM, [0, F(b['look'] - 0.1), F(b['look'] + 0.15)], [0.0, 0.0, 12.0], 'LINEAR')
T_H0 = sh['reach'][0] - 0.3
HAP = []; ARMP = []
for t in ts:
    if t < T_H0: HAP.append(((0, 0, -9000), (0, 0, 0))); continue
    u = ss((t - T_H0) / (DUR - T_H0 - 0.2)); p = town_mat(t) @ Vector((lerp(-40, -26, u), lerp(-70, -42, u), lerp(190, 112, u)))
    HAP.append((tuple(p), (lerp(-0.5, -0.2, u), 0.0, -0.6)))
bake_xyz(HAND, 'location', [h[0] for h in HAP]); bake_xyz(HAND, 'rotation_euler', [h[1] for h in HAP])
for i, (k1, k2) in enumerate(FING):
    TP.keys(k1, 'rotation_euler', 0, frames, [(-0.25 + 0.35 * ss((t - T_H0 - 1.2 - 0.12 * i) / 1.6)) if t >= T_H0 else 0 for t in ts])
    TP.keys(k2, 'rotation_euler', 0, frames, [(0.1 + 0.5 * ss((t - T_H0 - 1.4 - 0.12 * i) / 1.6)) if t >= T_H0 else 0 for t in ts])
AL_, AQ_, AS_ = [], [], []
for k, t in enumerate(ts):
    hp_ = Vector(HAP[k][0])
    if hp_.z < -5000: AL_.append((0, 0, -9000)); AQ_.append((1, 0, 0, 0)); AS_.append(1.0); continue
    sh_ = HP_END + Vector((0, 0, -40)); dv = sh_ - hp_; L = dv.length; qq = dv.to_track_quat('Z', 'Y')
    AL_.append(tuple(hp_ + dv / 2)); AQ_.append((qq.w, qq.x, qq.y, qq.z)); AS_.append(L)
bake_xyz(ARM, 'location', AL_)
for i in range(4): TP.keys(ARM, 'rotation_quaternion', i, frames, [q_[i] for q_ in AQ_])
TP.keys(ARM, 'scale', 2, frames, AS_)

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
S0, S1 = 0.0, sh['strings'][1]
# opening: the narrator and Tilly wave; townsfolk stroll
s_('you', *sh['deck'], stand((1.5, -20.0, 0), 0.0, 'wave', 'happy')); s_('tilly', *sh['deck'], stand((-0.6, -19.4, 0), face_dir(0.3, -1), 'wave', 'happy'))
s_('lady', S0, S1, walk_line((-7, -9, 0), (7, -9, 0), S0, S1 + 2, emo='happy'))
s_('res4', S0, S1, walk_line((8, -26, 0), (8, 8, 0), S0, S1 + 3, emo='smile'))
s_('res5', S0, sh['candy'][0], walk_line((-13.5, 10, 0), (-13.5, -20, 0), S0, sh['candy'][0] + 2, emo='smile'))
s_('dad', S0, S1, walk_line((-4, -30, 0), (-4, -14, 0), S0, S1 + 2, emo='smile')); s_('mum', S0, S1, walk_line((-2.6, -30.6, 0), (-2.6, -14.6, 0), S0, S1 + 2, emo='happy'))
s_('you', sh['reveal'][0], sh['school'][0], stand((-1.5, -33.2, 0), 0.0, 'wave', 'happy')); s_('tilly', sh['reveal'][0], sh['school'][0], stand((1.5, -33.2, 0), 0.0, 'wave', 'happy'))
s_('res5', sh['candy'][0], S1, stand((15.6, -12.2, 0), face_dir(-1, -0.4), 'cheer', 'happy', ph=1))
s_('you', *sh['school'], walk_line((-1.2, 10.5, 0), (-1.2, 17.8, 0), sh['school'][0] - 0.4, sh['school'][1] + 0.3, emo='happy'))
s_('tilly', *sh['school'], walk_line((1.0, 10.0, 0), (1.0, 17.4, 0), sh['school'][0] - 0.4, sh['school'][1] + 0.3, emo='smile'))
# the rule
s_('lady', *sh['rule'], lambda t: dict(pos=(-7.4, -13.0, 0), yaw=face_dir(1, 0), act='point', emo='talk' if (math.sin(t * 20) > 0 and t < b['balloon0'] + 0.5) else 'worried'))
s_('you', *sh['rule'], stand((-4.2, -15.0, 0), face_dir(-1, 0.4), 'idle', 'nervous')); s_('tilly', *sh['rule'], stand((-4.4, -11.4, 0), face_dir(-1, -0.4), 'idle', 'worried'))
# peeking over the edge
s_('you', *sh['edge'], stand((-12.8, -34.5, 0), 0.0, 'lean', 'scared')); s_('tilly', *sh['edge'], stand((-10.8, -34.5, 0), 0.0, 'lean', 'worried'))
s_('dad', *sh['grownups'], lambda t: dict(pos=(4.2, -18.0, 0), yaw=face_dir(1, 0), act='whisper', emo='talk' if math.sin(t * 22) > 0 else 'whisper', lean=12))
s_('mum', *sh['grownups'], stand((5.9, -18.0, 0), face_dir(-1, 0), 'idle', 'worried'))
# the storm: everyone hurries about, then the sinking lurch, the edge, the screaming
ST0, ST1 = sh['storm'][0], sh['through'][0]
STORMERS = [('you', (2, -12), (-3, -30)), ('tilly', (3.5, -11), (-1.5, -29)), ('lady', (-8, -24), (-6, -14)), ('dad', (8, -26), (6, -16)),
            ('mum', (6.5, -27), (4.5, -18)), ('res4', (-3, -6), (9, -24)), ('res5', (10, -10), (-9, -20))]
for i, (n, p0, p1) in enumerate(STORMERS):
    s_(n, ST0, sh['sink'][0], walk_line((*p0, 0), (*p1, 0), ST0, sh['sink'][0] + 0.6, emo='scared', act='run', after='idle'))
    def sinkfn(t, p1=p1, i=i):
        u = ss((t - sh['sink'][0]) / 0.3); ln = 18 * math.exp(-max(0.0, t - b['starts']) * 2.5) * math.sin(min(math.pi, max(0.0, t - b['starts']) * 5)) if t >= b['starts'] else 0.0
        return dict(pos=(p1[0], p1[1], 0), yaw=face_dir(0.2 * (i - 3), -1), act='idle', emo='shocked', lean=ln + 6 * u, shiver=True, headP=0.35 * u)
    s_(n, sh['sink'][0], ST1, sinkfn)
RAIL = [('you', -1.2), ('tilly', 0.9), ('lady', -5.2), ('dad', 4.6), ('mum', 2.8), ('res4', -3.2), ('res5', 6.6)]
for i, (n, xx) in enumerate(RAIL):
    s_(n, ST1, sh['tilly'][0], stand((xx, -34.5, 0), face_dir(0.1 * (i - 3), -1), 'lean', 'scared', shiver=True, headP=0.45))
    if n != 'tilly':
        s_(n, sh['tilly'][0], sh['higher2'][0], stand((xx, -34.5, 0), face_dir(0.1 * (i - 3), -1), 'lean', 'scared', shiver=True, headP=0.4))
# Tilly runs to the factory and pulls the lever
TPATH = [(sh['tilly'][0] - 0.1, 0.9, -34.0), (b['runs'] + 0.2, 0.9, -24.0), (b['factory'] + 0.2, -6.0, -14.0), (b['turns'] - 0.15, -8.3, -5.6)]
def tpos(t):
    for i in range(len(TPATH) - 1):
        if TPATH[i][0] <= t <= TPATH[i + 1][0]:
            u = (t - TPATH[i][0]) / (TPATH[i + 1][0] - TPATH[i][0])
            return (lerp(TPATH[i][1], TPATH[i + 1][1], u), lerp(TPATH[i][2], TPATH[i + 1][2], u)), (TPATH[i + 1][1] - TPATH[i][1], TPATH[i + 1][2] - TPATH[i][2])
    return (TPATH[-1][1], TPATH[-1][2]), (0.0, 1.0)
def tilly_fn(t):
    (x, y), (dx, dy) = tpos(t); moving = t < TPATH[-1][0]
    if moving: return dict(pos=(x, y, 0), yaw=face_dir(dx, dy), act='run', emo='smug' if t > b['runs'] else 'worried')
    if t < T_LEV + 0.4: return dict(pos=(x, y, 0), yaw=math.pi, act='pull', emo='smug', pull=ss((t - T_LEV + 0.15) / 0.3))
    return dict(pos=(x, y, 0), yaw=face_dir(0.5, 1), act='cheer' if t > b['and_b'] + 0.3 else 'idle', emo='happy', ph=2, headP=-0.45)
s_('tilly', sh['tilly'][0], sh['burstout'][0], tilly_fn)
# lifted: everyone hangs on and looks up at the giant balloon
for i, (n, xx) in enumerate(RAIL):
    if n == 'tilly': continue
    s_(n, sh['higher2'][0] - 0.01, sh['burstout'][0], stand((xx * 0.8, -26.0 + (i % 3) * 1.5, 0), math.pi + 0.15 * (i - 3), 'cheer', 'shocked', ph=i, headP=-0.55))
# the cheer (night), the moon, the look up
CH = [('tilly', 0.0, -27.5), ('you', 2.0, -30.5), ('lady', -3.6, -30.0), ('dad', 4.6, -29.2), ('mum', -1.8, -31.2), ('res4', 6.4, -30.6), ('res5', -5.8, -28.4)]
for i, (n, xx, yy) in enumerate(CH):
    s_(n, sh['burstout'][0], sh['moon'][0], lambda t, xx=xx, yy=yy, i=i: dict(pos=(xx, yy, 0), yaw=face_dir(-xx * 0.2, 1) if i else math.pi, act='cheer', emo='happy', ph=i))
    s_(n, sh['moon'][0], sh['lookup'][0] if n == 'you' else DUR + 1, lambda t, xx=xx, yy=yy, i=i: dict(pos=(xx, yy, 0), yaw=face_dir(-xx * 0.2, -1) if i else 0.0, act='idle',
                                                                  emo='happy' if t < b['dark'] else ('shocked' if t < b['and_s'] else 'scared'),
                                                                  headP=-0.5 * ss((t - b['moon']) / 0.6), shiver=t > b['and_s']))
s_('you', sh['lookup'][0] - 0.001, DUR + 1, lambda t: dict(pos=(2.0, -30.5, 0), yaw=0.0, act='idle', emo='scared' if t > b['up'] else 'worried', headP=-0.65 * ss((t - b['look'] + 0.1) / 0.5), shiver=t > b['and_s']))

def pose(act, t, d):
    P = dict(waist=0.0, armL=0.0, armR=0.0, armLz=0.0, armRz=0.0, legL=0.0, legR=0.0, headY=0.0, headP=0.0, bob=0.0)
    br = math.sin(t * 2.2) * 0.03
    P['armL'], P['armR'] = -br, br
    if act in ('walk', 'run'):
        fq, am = (1.9, 0.62) if act == 'walk' else (3.3, 0.95)
        ph = t * 2 * math.pi * fq; P['legL'], P['legR'] = math.sin(ph) * am, -math.sin(ph) * am
        P['armL'], P['armR'] = -math.sin(ph) * am * 0.9, math.sin(ph) * am * 0.9; P['bob'] = abs(math.cos(ph)) * (0.18 if act == 'walk' else 0.3)
        if act != 'walk': P['waist'] = math.radians(12)
    if act == 'wave': P['armR'] = -2.7 + math.sin(t * 11) * 0.35; P['armRz'] = math.sin(t * 11) * 0.3
    if act == 'point': P['armR'] = -2.75; P['armRz'] = 0.15 + 0.08 * math.sin(t * 6); P['armL'] = -0.3
    if act == 'whisper': P['armR'] = -2.3; P['armRz'] = 0.55; P['headY'] = 0.25
    if act == 'lean': P['armL'] = P['armR'] = -1.4; P['armLz'], P['armRz'] = -0.2, 0.2; P['waist'] = math.radians(10); P['headP'] = -0.08
    if act == 'pull':
        u = d.get('pull', 0.0); P['armL'] = P['armR'] = lerp(-2.6, -1.3, u); P['armLz'], P['armRz'] = -0.15, 0.15; P['waist'] = math.radians(lerp(-4, 22, u))
    if act == 'cheer':
        ph = t * 7.5 + d.get('ph', 0) * 1.3; P['armL'] = -2.9 + 0.25 * math.sin(ph); P['armR'] = -2.9 - 0.25 * math.sin(ph); P['armLz'], P['armRz'] = -0.35, 0.35
        P['bob'] = abs(math.sin(ph * 0.5)) * 1.1
    if d.get('look') is not None: P['headY'] = d['look']
    if d.get('headP') is not None: P['headP'] = d['headP']
    if d.get('shiver'): P['headY'] += math.sin(t * 40) * 0.03; P['armL'] += math.sin(t * 37) * 0.04; P['armR'] -= math.sin(t * 41) * 0.04
    P['waist'] += math.radians(d.get('lean', 0))
    return P
AVPOS = {}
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
    AVPOS[n] = LOC
    bake_xyz(av.root, 'location', LOC); bake_xyz(av.root, 'rotation_euler', ROT)
    TP.keys(av.waist, 'rotation_euler', 0, frames, W_)
    for k, A in (('L', AL), ('R', AR)): bake_xyz(av.arm[k], 'rotation_euler', A)
    TP.keys(av.leg['L'], 'rotation_euler', 0, frames, LL); TP.keys(av.leg['R'], 'rotation_euler', 0, frames, LR)
    TP.keys(av.neck, 'rotation_euler', 2, frames, HY); TP.keys(av.neck, 'rotation_euler', 0, frames, HP)
    for e, fo in av.faces.items():
        ch = [(f, 0.0 if EMO[f] == e else 1.0) for f in frames if f == 0 or EMO[f] != EMO[f - 1]]
        TP.keys(fo, 'hide_render', 0, [c[0] for c in ch], [c[1] for c in ch], 'CONSTANT')

# ---- lightning: flash times; the bolt for the "Lightning" shot strikes beside the balloons
FLASHES = [b['storm'] + 0.15, b['lightning'] - 0.02, b['one'] + 0.35, b['starts'] + 0.2, b['opens'] + 0.3, b['runs'] + 0.3, b['biggest'] + 0.2, b['higher2'] - 0.1]

# lights + time of day
tod_frames, tod_vals = [], []; prev = None
for f, t in zip(frames, ts):
    k = TOD[shot_at(t)[1]]
    if k != prev: tod_frames.append(f); tod_vals.append(k); prev = k
def tk(o, path, idx, key): TP.keys(o, path, idx, tod_frames, [TODS[v][key] for v in tod_vals], 'CONSTANT')
for i in range(2): TP.keys(nt, 'nodes["%s"].inputs[0].default_value' % mix[i].name, 0, tod_frames, [TODS[v]['m'][i] for v in tod_vals], 'CONSTANT')
TP.keys(nt, 'nodes["%s"].inputs[0].default_value' % mix[2].name, 0, tod_frames, [TODS[v]['stars'] for v in tod_vals], 'CONSTANT')
# background strength: the tod value, spiking with each lightning flash
fl_set = {}
for tf in FLASHES:
    for df, a in ((0, 1.6), (2, 0.5), (4, 1.2), (8, 0.0)): fl_set[F(tf) + df] = max(fl_set.get(F(tf) + df, 0.0), a)
bgk = sorted(set(tod_frames) | set(fl_set))
def tod_at(f):
    v = None
    for ff, vv in zip(tod_frames, tod_vals):
        if ff <= f: v = vv
    return v
TP.keys(nt, 'nodes["Background"].inputs[1].default_value', 0, bgk, [TODS[tod_at(f)]['bg'] * (1 + fl_set.get(f, 0.0)) for f in bgk], 'CONSTANT')
TP.keys(FLASH.data, 'energy', 0, [0] + sorted(fl_set), [0.0] + [3.0 * fl_set[f] for f in sorted(fl_set)], 'CONSTANT')
tk(SUN.data, 'energy', 0, 'sun')
mfr = sorted(set(tod_frames) | {F(b['moon'] - 0.2), F(b['dark'] + 0.25)})
def moon_e(f):
    t = f / FPS; return TODS[tod_at(f)]['moon'] * (1.0 - 0.85 * ss((t - b['moon'] + 0.2) / (b['dark'] - b['moon'] + 0.45)))
TP.keys(MOONL.data, 'energy', 0, mfr, [moon_e(f) for f in mfr], 'LINEAR')
tk(THL.data, 'energy', 0, 'th'); tk(BFILL.data, 'energy', 0, 'bf'); tk(DFILL.data, 'energy', 0, 'df')
key_emis(LANT, tod_frames, [1.5 + 6.5 * TODS[v]['win'] for v in tod_vals])
for L_ in LANTL: TP.keys(L_.data, 'energy', 0, tod_frames, [20 + 140 * TODS[v]['win'] for v in tod_vals], 'CONSTANT')
for wm in WINS: key_emis(wm, tod_frames, [1.5 + 2.5 * TODS[v]['win'] for v in tod_vals])
TP.keys(STORMC, 'location', 2, tod_frames, [0.0 if TODS[v]['storm'] else -5000.0 for v in tod_vals], 'CONSTANT')
TP.keys(MOON, 'location', 2, tod_frames, [MOON_P.z if v == 'night' else -5000.0 for v in tod_vals], 'CONSTANT')
key_emis(bpy.data.materials['moon'], [0, F(b['moon'] - 0.2), F(b['dark'] + 0.25)], [3.0, 3.0, 0.25], 'LINEAR')

# ================================================================== CAMERA ======================================
def gb_top(t): return town_mat(t) @ Vector((0, 4, 12.45 + 2.16 * gb_r(t)))
def resolve(v, t):
    if isinstance(v, str):
        kind, _, rest = v.partition(':'); c = Vector(tuple(float(q) for q in rest.split(','))) if rest else Vector((0, 0, 0))
        if kind == 'd': return town_mat(t) @ c
        if kind == 'w': return c
        if kind == 'g': return Vector((0, 0, GZ)) + c
        if kind in ('b1', 'b2', 'b3'): return bal_world(FEAT[int(kind[1]) - 1], min(t, POPT[FEAT[int(kind[1]) - 1]] - 0.01)) + c
        if kind == 'gb': return town_mat(t) @ Vector((0, 4, 12.45 + 1.08 * gb_r(t))) + c
        if kind == 'moon': return MOON_P + c
        if kind == 'hand': return Vector(HAP[min(NF - 1, F(t))][0]) + c
        if kind == 'tilly':
            p = AVPOS['tilly'][min(NF - 1, F(t))]; return town_mat(t) @ (Vector(p) + c)
    return Vector(v)
CAMS = {
  'deck':     [(0, 'd:1.4,-26.5,2.3', 'd:0.8,-19.6,1.9', 26), (1, 'd:1.3,-27.2,1.6', 'd:0.6,-19,5.0', 22)],
  'reveal':   [(0, 'd:110,-165,40', 'd:0,2,26', 22), (1, 'd:98,-148,36', 'd:0,2,28', 23)],
  'sign':     [(0, 'd:-56,-19,3.0', 'd:-35,-14,5.4', 22), (1, 'd:-53,-18,3.4', 'd:-35,-14,5.4', 23)],
  'balloons': [(0, 'd:6,-22,1.4', 'd:-10,-32,40', 16), (1, 'd:6,-21,1.4', 'd:10,-36,44', 16)],
  'houses':   [(0, 'd:-10,-28,3.4', 'd:-22,-2,3.4', 22), (1, 'd:-10.5,-26,3.4', 'd:-22,2,3.6', 22)],
  'candy':    [(0, 'd:8.0,-17.5,3.0', 'd:17,-10,4.5', 24), (1, 'd:9.0,-17.0,3.2', 'd:17,-9.5,5', 26)],
  'school':   [(0, 'd:5.0,11.6,2.4', 'd:-0.5,19,4.6', 22), (1, 'd:4.6,12.2,2.4', 'd:-0.5,19,4.8', 24)],
  'strings':  [(0, 'd:-14,-29,1.6', 'd:-20,-36,22', 20), (1, 'd:-14.5,-29.5,1.6', 'd:-22,-40,34', 20)],
  'rule':     [(0, 'd:1.0,-13.6,3.0', 'd:-9,-13,2.9', 22), (1, 'd:0.4,-13.6,3.0', 'd:-9,-13,3.0', 24)],
  'edge':     [(0, 'd:-11.8,-45,-1.0', 'd:-11.8,-35,2.4', 26), (1, 'd:-11.8,-44,-0.4', 'd:-11.8,-35,2.5', 30)],
  'under':    [(0, 'w:-60,-190,-30', 'g:0,0,0', 22), (1, 'w:-50,-170,-50', 'g:0,0,0', 22)],
  'grownups': [(0, 'd:5.0,-24.6,2.6', 'd:5.0,-18,2.3', 24), (1, 'd:5.0,-24.0,2.6', 'd:5.0,-18,2.3', 26)],
  'gulper':   [(0, 'g:0,-250,120', 'g:0,0,0', 22), (1, 'g:0,-220,105', 'g:0,0,0', 22)],
  'lake':     [(0, 'g:-80,-160,150', 'g:0,15,0', 18), (1, 'g:-70,-140,140', 'g:0,15,0', 18)],
  'teeth':    [(0, 'g:30,-80,26', 'g:0,-40,4', 24), (1, 'g:24,-76,24', 'g:0,-40,4', 26)],
  'eye':      [(0, 'g:30,-10,110', 'g:40,66,0', 28), (1, 'g:31,0,100', 'g:40,66,0', 30)],
  'fall':     [(0, 'g:40,-110,55', 'g:6,-4,12', 22), (1, 'g:38,-104,52', 'g:6,-4,4', 22)],
  'storm':    [(0, 'd:120,-130,24', 'd:0,0,32', 24), (1, 'd:110,-120,22', 'd:0,0,34', 25)],
  'bolt':     [(0, 'd:-80,-150,20', 'd:20,0,50', 20), (1, 'd:-78,-146,20', 'd:20,0,52', 20)],
  'pop1':     [(0, 'b1:9,-12,-4', 'b1:0,0,0', 30), (1, 'b1:8,-11,-4', 'b1:0,0,0', 32)],
  'pop2':     [(0, 'b2:-10,-12,-2', 'b2:0,0,0', 30), (1, 'b2:-9,-11,-2', 'b2:0,0,0', 32)],
  'pop3':     [(0, 'b3:6,-13,3', 'b3:0,0,0', 30), (1, 'b3:5,-12,3', 'b3:0,0,0', 32)],
  'burst':    [(0, 'd:-130,-110,60', 'd:0,0,40', 22), (1, 'd:-118,-100,56', 'd:0,0,38', 22)],
  'sink':     [(0, 'd:-8,-44,2.4', 'd:-2,-29,2.4', 22), (1, 'd:-8,-44.5,2.2', 'd:-2,-29,2.6', 22)],
  'through':  [(0, 'w:80,-100,-70', 'w:0,0,-2', 22), (1, 'w:74,-92,-74', 'w:0,0,-12', 22)],
  'wide':     [(0, 'd:6,-52,22', 'g:0,-30,0', 22), (1, 'd:6,-53,20', 'g:0,-30,0', 22)],
  'scream':   [(0, 'd:0.5,-42.5,1.6', 'd:0.5,-34.5,2.5', 24), (1, 'd:0.5,-41.5,1.7', 'd:0.5,-34.5,2.5', 27)],
  'tilly':    [(0, 'd:7,-30,3.2', 'tilly:0,0,2', 22), (1, 'd:4,-16,3.8', 'tilly:0,0,2', 22)],
  'pumps':    [(0, 'd:-0.6,-15.0,3.4', 'd:-5.6,-3.6,3.0', 24), (1, 'd:-0.8,-14.4,3.4', 'd:-5.6,-3.6,3.4', 25)],
  'inflate':  [(0, 'd:6,-24,1.2', 'd:0,4,18', 20), (1, 'd:6.5,-25,1.2', 'd:0,4,30', 18)],
  'biggest':  [(0, 'w:200,-170,-100', 'w:0,0,-95', 22), (1, 'w:190,-160,-96', 'w:0,0,-92', 22)],
  'up':       [(0, 'w:-170,-130,-150', 'w:0,0,-110', 22), (1, 'w:-170,-130,-150', 'w:0,0,-80', 22)],
  'higher1':  [(0, 'w:110,-160,-150', 'w:0,0,-55', 22), (1, 'w:110,-160,-150', 'w:0,0,-25', 22)],
  'higher2':  [(0, 'd:-6,-31,1.6', 'd:0,4,34', 18), (1, 'd:-5.5,-31,1.6', 'd:0,4,38', 18)],
  'burstout': [(0, 'w:120,-150,30', 'w:0,0,10', 22), (1, 'w:114,-142,34', 'w:0,0,30', 22)],
  'cheer':    [(0, 'd:0.5,-21.0,3.0', 'd:0,-29,2.5', 24), (1, 'd:0.5,-20.0,3.0', 'd:0,-29,2.6', 26)],
  'moon':     [(0, 'd:3,-22,2.0', 'moon:0,0,0', 22), (1, 'd:3,-22.5,2.0', 'moon:0,0,-40', 24)],
  'lookup':   [(0, 'd:2.2,-33.6,1.4', 'd:2.0,-30.5,2.2', 30), (1, 'd:2.2,-33.2,1.4', 'd:2.0,-30.5,2.3', 32)],
  'reach':    [(0, 'd:4,-20,1.4', 'hand:0,0,-55', 18), (1, 'd:4,-19.5,1.4', 'hand:0,0,-55', 20)],
}
FLASH_SHOTS = ('storm', 'bolt', 'burst', 'sink', 'wide', 'tilly', 'biggest', 'higher2')
def cam_at(t):
    k, name, s0, s1 = shot_at(t); K = CAMS[name]; u = ss((t - s0) / max(0.01, s1 - s0)) if len(K) > 1 else 0.0
    p = resolve(K[0][1], t).lerp(resolve(K[-1][1], t), u); l = resolve(K[0][2], t).lerp(resolve(K[-1][2], t), u); lens = lerp(K[0][3], K[-1][3], u)
    shake = 0.0
    for tc in (T_CH1, T_CH2):
        if tc and name in ('fall', 'up') and 0 <= t - tc - 0.18 < 0.8: shake += 1.4 * math.exp(-(t - tc - 0.18) * 6) * math.sin((t - tc) * 50)
    if name == 'sink' and t >= b['starts']: shake += 0.18 * math.exp(-(t - b['starts']) * 3) * math.sin((t - b['starts']) * 34)
    if name in ('bolt',) and t >= FLASHES[1]: shake += 0.8 * math.exp(-(t - FLASHES[1]) * 5) * math.sin((t - FLASHES[1]) * 45)
    if name in ('higher2', 'up', 'higher1'): shake += 0.05 * math.sin(t * 41)
    p = p + Vector((shake, 0.3 * shake, 0.6 * shake)); return p, l, lens
cam.rotation_mode = 'QUATERNION'; CP, CQ, CL_ = [], [], []; qprev = None
for t in ts:
    p, l, lens = cam_at(t); q = (l - p).to_track_quat('-Z', 'Y')
    if qprev is not None and qprev.dot(q) < 0: q = -q
    qprev = q; CP.append(tuple(p)); CQ.append((q.w, q.x, q.y, q.z)); CL_.append(lens)
bake_xyz(cam, 'location', CP)
for i in range(4): TP.keys(cam, 'rotation_quaternion', i, frames, [q[i] for q in CQ])
TP.keys(cam.data, 'lens', 0, frames, CL_)
# rain (camera-locked sheets falling in camera space), only in the storm
rain_on = [TODS[TOD[shot_at(t)[1]]]['rain'] for t in ts]
for s_i, o in enumerate(RAIN):
    ph = rnd.uniform(0, RH); spd = rnd.uniform(70, 90)
    TP.keys(o, 'location', 1, frames, [-((t * spd + ph) % RH) - (0 if rain_on[f] else 5000) for f, t in enumerate(ts)])
# bolts: placed where the camera sees them at each flash (the "Lightning" one strikes right beside the balloons)
for i, tf in enumerate(FLASHES):
    bo = BOLTS[i % 3]; f0 = F(tf); p, l, lens = cam_at(tf); fwd = (l - p).normalized(); rt = fwd.cross(Vector((0, 0, 1))).normalized()
    if i == 1: pos = town_mat(tf) @ Vector((48, -10, 330))
    else: pos = p + fwd * 320 + rt * rnd.uniform(-90, 90) + Vector((0, 0, 220))
    for i3 in range(3): sparse(bo, 'location', i3, [(f0 - 1, -9000.0 if i3 == 2 else 0.0), (f0, pos[i3]), (f0 + 8, pos[i3]), (f0 + 9, -9000.0 if i3 == 2 else 0.0)], 'CONSTANT')

track = []
for f in frames:
    p = Vector(CP[f]); q = Quaternion(CQ[f]); Mx = q.to_matrix()
    track.append(dict(C=[round(v, 4) for v in p], R=[[round(Mx[r][c], 5) for c in range(3)] for r in range(3)], tanh=round(12.0 / CL_[f], 6)))
B.update(T_CH1=round(T_CH1 or 0, 3), T_CH2=round(T_CH2, 3), T_LEV=round(T_LEV, 3), T_GB0=round(T_GB0, 3), T_GB1=round(T_GB1, 3), T_LIFT=round(T_LIFT, 3),
         T_PASS=[round(v, 3) for v in T_PASS])
json.dump(dict(fps=FPS, frames=NF, track=track, actors={}, vis={}, roll=[0.0] * NF, beats=B, flashes=[round(v, 3) for v in FLASHES], shots=[[s, n] for s, n in SHOTS]),
          open(os.path.join(OUT, 'camera.json'), 'w'))
json.dump(dict(pops=[round(tp, 3) for tp, i in POPS], featured=[round(POPT[i], 3) for i in FEAT], flashes=[round(v, 3) for v in FLASHES], chomp=[round(T_CH1 or 0, 3), round(T_CH2, 3)],
               crate=round(T_CR0, 3)), open(os.path.join(OUT, 'steps.json'), 'w'))
print('tracks written', NF, 'balloons', NB, 'pops', len(POPS), 'chomp', T_CH1, T_CH2, 'passes', T_PASS, flush=True)

sc.render.use_persistent_data = True
LIST = [int(v) for v in (arg('--list', '') or '').split(',') if v]
if arg('--listfile', ''): LIST = [int(v) for v in open(arg('--listfile', '')).read().split()]
if LIST:
    for f in LIST:
        fp = os.path.join(OUT, 'f%04d.jpg' % f)
        if os.path.exists(fp) and os.path.getsize(fp) > 0: continue
        sc.frame_set(f); sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
    print('list done', flush=True)
