"""Face decals for blocky avatars (original drawings in the classic block-game style): black marker eyes with a shine,
eyebrows that carry the emotion, a mouth, blush and sweat drops. Transparent PNGs, 512 px, one per expression.
Usage: $SHORTS_PY tools/blocky_faces.py <out_dir>"""
import math, os, sys
from PIL import Image, ImageDraw

S = 512; INK = (22, 18, 20, 255)
OUT = sys.argv[1] if len(sys.argv) > 1 else 'faces'


def new(): im = Image.new('RGBA', (S * 2, S * 2), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)


def eye(d, cx, cy, rx, ry, look=(0, 0), closed=False, shine=True, lid=0.0):
    k = 2; cx, cy, rx, ry = cx * k, cy * k, rx * k, ry * k
    if closed:
        d.arc([cx - rx, cy - ry * 0.6, cx + rx, cy + ry * 0.9], 200, 340, fill=INK, width=int(14 * k)); return
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=INK)
    if shine:
        sx, sy = cx - rx * 0.35 + look[0] * k, cy - ry * 0.45 + look[1] * k
        d.ellipse([sx - rx * 0.32, sy - rx * 0.32, sx + rx * 0.32, sy + rx * 0.32], fill=(255, 255, 255, 255))
        d.ellipse([cx + rx * 0.15, cy + ry * 0.2, cx + rx * 0.4, cy + ry * 0.45], fill=(255, 255, 255, 220))
    if lid > 0:                                   # a heavy upper lid (deadpan / sleepy / suspicious)
        d.rectangle([cx - rx - 4, cy - ry - 4, cx + rx + 4, cy - ry + 2 * ry * lid], fill=(0, 0, 0, 0))
        d.line([cx - rx - 6, cy - ry + 2 * ry * lid, cx + rx + 6, cy - ry + 2 * ry * lid], fill=INK, width=int(12 * k))


def brow(d, x0, y0, x1, y1, w=18):
    k = 2; d.line([x0 * k, y0 * k, x1 * k, y1 * k], fill=INK, width=w * k); [d.ellipse([x * k - w, y * k - w, x * k + w, y * k + w], fill=INK) for x, y in ((x0, y0), (x1, y1))]


def curve(d, pts, w=16, fill=None):
    k = 2; P = [(x * k, y * k) for x, y in pts]
    if fill: d.polygon(P, fill=fill)
    d.line(P + ([P[0]] if fill else []), fill=INK, width=w * k, joint='curve')


def arc_pts(cx, cy, rx, ry, a0, a1, n=24): return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def blush(d):
    for cx in (130, 382): d.ellipse([(cx - 46) * 2, (318 - 18) * 2, (cx + 46) * 2, (318 + 18) * 2], fill=(255, 110, 130, 110))


def sweat(d, x=420, y=150):
    k = 2; d.polygon([(x * k, (y - 40) * k), ((x - 22) * k, (y + 8) * k), ((x + 22) * k, (y + 8) * k)], fill=(120, 200, 255, 255))
    d.ellipse([(x - 22) * k, (y - 14) * k, (x + 22) * k, (y + 30) * k], fill=(120, 200, 255, 255)); d.ellipse([(x - 8) * k, (y - 2) * k, (x + 2) * k, (y + 10) * k], fill=(255, 255, 255, 255))


def face(name, f):
    im, d = new(); f(d); im = im.resize((S, S), Image.LANCZOS); im.save(os.path.join(OUT, name + '.png'))


E = dict(L=(178, 222), R=(334, 222))
def eyes(d, rx=30, ry=44, look=(0, 0), closed=False, lid=0.0, dy=0):
    for c in (E['L'], E['R']): eye(d, c[0] + look[0], c[1] + look[1] + dy, rx, ry, look, closed, lid=lid)


FACES = {
    'smile':   lambda d: (eyes(d), curve(d, arc_pts(256, 300, 70, 42, 15, 165))),
    'happy':   lambda d: (eyes(d, closed=False, ry=40), curve(d, arc_pts(256, 292, 84, 64, 0, 180) + [(172, 292)], 14, (60, 20, 30, 255)), blush(d)),
    'blink':   lambda d: (eyes(d, closed=True), curve(d, arc_pts(256, 300, 70, 42, 15, 165))),
    'worried': lambda d: (eyes(d, ry=40), brow(d, 140, 150, 210, 128), brow(d, 302, 128, 372, 150), curve(d, [(206, 330), (230, 318), (256, 330), (282, 318), (306, 330)], 12)),
    'scared':  lambda d: (eyes(d, rx=36, ry=52, dy=-6), brow(d, 140, 136, 212, 108), brow(d, 300, 108, 372, 136), d.ellipse([226 * 2, 300 * 2, 286 * 2, 372 * 2], fill=(60, 20, 30, 255), outline=INK, width=24), sweat(d)),
    'shocked': lambda d: (eyes(d, rx=38, ry=54, dy=-8), brow(d, 140, 118, 214, 112), brow(d, 298, 112, 372, 118), d.ellipse([232 * 2, 300 * 2, 280 * 2, 356 * 2], fill=(60, 20, 30, 255), outline=INK, width=24)),
    'sad':     lambda d: (eyes(d, ry=38, dy=6), brow(d, 140, 168, 212, 140), brow(d, 300, 140, 372, 168), curve(d, arc_pts(256, 352, 54, 30, 200, 340))),
    'angry':   lambda d: (eyes(d, ry=36, dy=8), brow(d, 140, 138, 214, 168), brow(d, 298, 168, 372, 138), curve(d, arc_pts(256, 350, 50, 24, 200, 340))),
    'whisper': lambda d: (eyes(d, look=(-14, 0), lid=0.3), brow(d, 140, 152, 214, 150), brow(d, 298, 150, 372, 152), d.ellipse([240 * 2, 318 * 2, 272 * 2, 342 * 2], fill=(60, 20, 30, 255), outline=INK, width=20)),
    'talk':    lambda d: (eyes(d, lid=0.15), brow(d, 140, 150, 214, 142), brow(d, 298, 142, 372, 150), d.ellipse([222 * 2, 304 * 2, 290 * 2, 352 * 2], fill=(60, 20, 30, 255), outline=INK, width=24)),
    'nervous': lambda d: (eyes(d, look=(10, 0), ry=40), brow(d, 140, 146, 212, 132), brow(d, 300, 132, 372, 146), curve(d, [(206, 322), (306, 322)], 12), sweat(d)),
    'smug':    lambda d: (eyes(d, lid=0.35), brow(d, 140, 148, 214, 148), brow(d, 298, 140, 372, 128), curve(d, [(212, 326), (262, 330), (302, 306)], 14)),
    'awkward': lambda d: (eyes(d, look=(16, -4), ry=40), brow(d, 140, 140, 212, 140), brow(d, 300, 134, 372, 140), curve(d, arc_pts(256, 316, 76, 26, 10, 170)), sweat(d)),
}

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for k, f in FACES.items(): face(k, f)
    print('faces:', ', '.join(FACES))
