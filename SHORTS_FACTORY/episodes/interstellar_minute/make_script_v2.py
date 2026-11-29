"""Interstellar in a Minute, v2: the illustrated-history Shorts style the user asked for (LOOK.md): rc characters
(round white heads, bean torsos, long stick legs, deadpan faces) big in frame, human-scale textured 3D sets
(tools/presets_isl2.py), close wide-lens framing, handwritten paper cards, lowercase captions, the house grade.
Physics in the effects: dust falling under gravity + drag into stripes, a book tipping off a shelf and bouncing,
the ark lifting off at a = (T/m - g). Original character designs, not the film's actors or costumes.
Writes script.json (the 3D one-shot version is in git history)."""
import json, os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'script.json')
HD = 468                                           # rc character: feet-to-head-centre in body units
def feet(scale, head_y): return round(head_y + HD * scale / 1920, 3)
def mv(f=None, **k): d = dict(k); d['from'] = f; return d
sc = []
def S(**k): sc.append(k)
def card(at, text, y=0.15, until=None, dur=None, sub=None, size=96, rot=-0.035, x=0.5):
    d = dict(type='card', at=at, text=text, y=y, x=x, size=size, rot=rot, z='screen')
    if until: d['untilAt'] = until
    if dur: d['dur'] = dur
    if sub: d['sub'] = sub
    return d

# 1  To save humanity, he had to leave his daughter.
S(cue='To', loc='i_porch', camera=dict(move='push', focus=[0.5, 0.45]), transition='cut',
  characters=[dict(id='murph', cast='murphK', x=0.27, y=0.97, scale=1.25, z='fg', mood='worried', lookAt='cooper', keys=[dict(cue='leave', mood='sad')]),
              dict(id='cooper', cast='cooper', x=0.68, y=feet(2.0, 0.4), scale=2.0, z='fg', flip=True, mood='sad', lookAt='camera', keys=[dict(cue='daughter', lookAt='murph')])],
  fx=[card(0.15, 'Interstellar (2014)', 0.13, dur=2.75, size=88)],
  sfx=[dict(type='whoosh', at=0.0, gain=0.4)])
# 2  He promised he'd come back.
S(cue='He promised', loc='i_porch', camera=dict(move='push', amount=1.2, focus=[0.5, 0.38]), transition='cut',
  characters=[dict(id='cooper', cast='cooper', x=0.5, y=feet(2.4, 0.4), scale=2.4, z='fg', mood='determined', lookAt='camera', keys=[dict(cue='back', mood='happy')])],
  sfx=[dict(type='ting', at='back', gain=0.4)])
# 3  Earth is dying:
S(cue='Earth', loc='i_corn', camera=dict(move='push', focus=[0.5, 0.5]), transition='whip',
  characters=[dict(id='cooper', cast='cooper', x=0.52, y=0.95, scale=1.0, z='fg', mood='worried', lookAt='up', keys=[dict(cue='dying', mood='sad', lookAt='camera')])],
  sfx=[dict(type='whoosh', at=0.0)])
# 4  dust storms,
S(cue='dust', loc='i_corn', camera=dict(move='punch', amount=0.5, focus=[0.5, 0.5]), transition='cut',
  characters=[dict(id='cooper', cast='cooper', x=0.15, y=0.97, scale=1.1, z='fg', action='run', mood='scared', move=mv(x=0.85, f=0, to='failing'))],
  sfx=[dict(type='whoosh', at='storms', gain=0.7)])
# 5  failing crops.
S(cue='failing', loc='i_corn', camera=dict(move='push', focus=[0.5, 0.4]), transition='cut',
  characters=[dict(id='cooper', cast='cooper', x=0.5, y=feet(2.1, 0.42), scale=2.1, z='fg', action='shrug', mood='sad', lookAt='down')],
  sfx=[dict(type='gulp', at='crops', gain=0.5)])
# 6  Cooper, a farmer and ex-NASA pilot,
S(cue='Cooper', loc='i_porch', camera=dict(move='push', focus=[0.5, 0.4]), transition='cut',
  characters=[dict(id='cooper', cast='cooper', x=0.5, y=feet(2.2, 0.44), scale=2.2, z='fg', action='crossed', mood='smug', lookAt='camera', keys=[dict(cue='exNASA', action='present', mood='determined', lookAt='right')])],
  fx=[card('Cooper', 'Cooper', 0.13, size=100, until='finds', sub='farmer + ex-NASA pilot')],
  sfx=[dict(type='pop', at='Cooper', gain=0.5), dict(type='ting', at='exNASA', gain=0.4)])
# 7  finds a code in the dust in his daughter Murph's room.
S(cue='finds', loc='i_bedroom', camera=dict(move='push', focus=[0.5, 0.75]), transition='whip',
  characters=[dict(id='cooper', cast='cooper', x=0.25, y=0.99, scale=1.35, z='fg', mood='neutral', lookAt='down', keys=[dict(cue='code', mood='shocked')]),
              dict(id='murph', cast='murphK', x=0.8, y=0.97, scale=0.95, z='fg', flip=True, mood='worried', lookAt='down')],
  fx=[dict(type='dustfall', at=0.0, n=300, x0=0.32, x1=0.72, yTop=0.12, yFloor=0.9, stripes=[0.05, 0.16, 0.24, 0.45, 0.55, 0.78, 0.9], spread=1.4, ppm=500, vt=0.7, z='mid'),
      card('code', 'a code in the dust', 0.13, until='She', size=84)],
  sfx=[dict(type='whoosh', at=0.0, gain=0.3), dict(type='ting', at='code', gain=0.4)])
# 8  She calls it a ghost.
S(cue='She', loc='i_bedroom', camera=dict(move='push', amount=1.2, focus=[0.45, 0.4]), transition='cut',
  characters=[dict(id='murph', cast='murphK', x=0.62, y=feet(2.0, 0.42), scale=2.0, z='fg', flip=True, action='point', mood='worried', lookAt='left', keys=[dict(cue='ghost', mood='scared', lookAt='camera')])],
  fx=[dict(type='fallbook', at='calls', x=0.2, y=0.36, yFloor=0.9, dir=1, col='#3a6ab0', z='mid'), card('ghost', '"a ghost"', 0.13, dur=1.0, size=92)],
  sfx=[dict(type='knock', at='calls', gain=0.6), dict(type='sting', at='ghost', gain=0.5)])
# 9  It leads to a secret NASA base,
S(cue='It leads', loc='i_hangar', camera=dict(move='push', focus=[0.5, 0.55]), transition='whip',
  characters=[dict(id='cooper', cast='cooper', x=0.3, y=0.95, scale=1.15, z='fg', mood='neutral', lookAt='up', enter='slide', keys=[dict(cue='base', mood='shocked')]),
              dict(id='murph', cast='murphK', x=0.48, y=0.96, scale=0.85, z='fg', mood='shocked', lookAt='up', enter='slide')],
  fx=[card('secret', 'secret NASA base', 0.12, until='and a', size=86)],
  sfx=[dict(type='whoosh', at=0.0), dict(type='sting', at='base', gain=0.6)])
# 10 and a wormhole near Saturn.
S(cue='and a', loc='i_hangar', camera=dict(move='push', focus=[0.62, 0.55]), transition='cut',
  characters=[dict(id='prof', cast='prof', x=0.28, y=feet(1.9, 0.46), scale=1.9, z='fg', action='present', mood='determined', lookAt='right'),
              dict(id='cooper', cast='cooper', x=0.86, y=feet(1.7, 0.5), scale=1.7, z='fg', flip=True, mood='shocked', lookAt='left')],
  fx=[card('wormhole', 'a wormhole', 0.12, size=92, until='Murph', sub='near Saturn')],
  sfx=[dict(type='ting', at='wormhole', gain=0.6)])
# 11 Murph begs him to stay.
S(cue='Murph begs', loc='i_bedroom', camera=dict(move='push', amount=1.2, focus=[0.5, 0.42]), transition='cut',
  characters=[dict(id='murph', cast='murphK', x=0.6, y=feet(2.1, 0.44), scale=2.1, z='fg', flip=True, action='flail', mood='angry', lookAt='left', keys=[dict(cue='stay', action='idle', mood='sad', lookAt='camera')]),
              dict(id='cooper', cast='cooper', x=0.02, y=feet(2.3, 0.4), scale=2.3, z='near', mood='sad', lookAt='right')],
  sfx=[dict(type='gulp', at='stay', gain=0.5)])
# 12 Cooper leaves her his watch and goes.
S(cue='Cooper leaves', loc='i_bedroom', camera=dict(move='push', focus=[0.5, 0.5]), transition='cut',
  characters=[dict(id='murph', cast='murphK', x=0.72, y=0.98, scale=1.3, z='fg', flip=True, mood='sad', lookAt='cooper', keys=[dict(cue='watch', action='hold', prop='watch', lookAt='down')]),
              dict(id='cooper', cast='cooper', x=0.32, y=0.99, scale=1.5, z='fg', action='present', prop='watch', mood='sad', lookAt='murph',
                   keys=[dict(cue='watch', action='idle', prop=None), dict(cue='goes', flip=True, lookAt='left')], move=mv(x=-0.35, f='goes', to=1.1))],
  sfx=[dict(type='ting', at='watch', gain=0.5), dict(type='whoosh', at='goes', gain=0.4)])
# 13 Miller's planet: one hour there is seven years on Earth.
S(cue="Miller's", loc='i_miller', camera=dict(move='push', focus=[0.5, 0.55]), transition='whip',
  characters=[dict(id='brand', cast='brand', x=0.2, y=1.0, scale=1.05, z='fg', mood='neutral', lookAt='right'),
              dict(id='doyle', cast='doyle', x=0.82, y=1.0, scale=1.0, z='fg', flip=True, mood='neutral', lookAt='left'),
              dict(id='cooper', cast='cooperS', x=0.5, y=feet(1.6, 0.5), scale=1.6, z='fg', mood='determined', lookAt='camera', keys=[dict(cue='seven', mood='shocked')])],
  fx=[card("Miller's", "Miller's planet", 0.12, until='one', size=90), card('one', '1 hour here', 0.11, until='A giant', size=92, sub='= 7 years on Earth')],
  sfx=[dict(type='whoosh', at=0.0), dict(type='ting', at='seven', gain=0.6)])
# 14 A giant wave kills Doyle,
S(cue='A giant', loc='i_miller', camera=dict(move='punch', amount=0.7, focus=[0.5, 0.4]), transition='cut',
  characters=[dict(id='cooper', cast='cooperS', x=0.62, y=0.99, scale=1.2, z='fg', flip=True, action='run', mood='scared', move=mv(x=0.08, f=0.15, to='Doyle')),
              dict(id='doyle', cast='doyle', x=0.82, y=0.99, scale=1.1, z='fg', flip=True, mood='shocked', lookAt='up', keys=[dict(cue='kills', ragdoll=True, mood='scared')], move=mv(x=1.4, y=0.6, f='kills', to=0.95))],
  fx=[dict(type='bigwave', at=0.0, yH=0.46, d0=420, A=120, h=30, f=900, z='far'), dict(type='flash', at='kills', dur=0.25, amount=0.5), dict(type='impactframe', at='kills')],
  sfx=[dict(type='boom', at='wave'), dict(type='whoosh', at='kills')])
# 15 and twenty-three years are gone.
S(cue='and twentythree', loc='i_cabin', camera=dict(move='push', amount=1.2, focus=[0.5, 0.42]), transition='cut',
  characters=[dict(id='cooper', cast='cooperX', x=0.5, y=feet(2.2, 0.44), scale=2.2, z='fg', mood='shocked', lookAt='camera', keys=[dict(cue='gone', mood='sad', lookAt='down')])],
  fx=[dict(type='cardcount', at='twentythree', keys=[dict(at='twentythree', n=0), dict(at='gone', n=23)], suffix=' years', y=0.13, size=110, untilAt='Then', sub='gone', z='screen')],
  sfx=[dict(type='gulp', at='gone', gain=0.6)])
# 16 Then Dr. Mann.
S(cue='Then', loc='i_ice', camera=dict(move='push', focus=[0.62, 0.45]), transition='whip',
  characters=[dict(id='cooper', cast='cooperS', x=0.2, y=0.98, scale=1.1, z='fg', mood='neutral', lookAt='mann'),
              dict(id='mann', cast='mann', x=0.66, y=feet(1.9, 0.46), scale=1.9, z='fg', flip=True, action='wave', mood='happy', lookAt='camera')],
  fx=[card('Mann', 'Dr. Mann', 0.12, size=96, until='He')],
  sfx=[dict(type='pop', at='Mann', gain=0.5)])
# 17 He faked his data to get rescued,
S(cue='He faked', loc='i_ice', camera=dict(move='push', amount=1.2, focus=[0.5, 0.4]), transition='cut',
  characters=[dict(id='mann', cast='mann', x=0.5, y=feet(2.3, 0.42), scale=2.3, z='fg', action='hold', prop='papers', mood='smug', lookAt='camera', keys=[dict(cue='rescued', lookAt='left')])],
  fx=[card('faked', 'faked data', 0.12, size=96, until='and tries')],
  sfx=[dict(type='sting', at='faked', gain=0.5)])
# 18 and tries to kill Cooper.
S(cue='and tries', loc='i_ice', camera=dict(move='push', focus=[0.5, 0.5]), transition='cut',
  characters=[dict(id='mann', cast='mann', x=0.3, y=0.98, scale=1.4, z='fg', mood='angry', lookAt='cooper', keys=[dict(cue='kill', action='punch')]),
              dict(id='cooper', cast='cooperS', x=0.62, y=0.98, scale=1.4, z='fg', flip=True, mood='neutral', lookAt='mann', keys=[dict(cue='kill', mood='shocked', ragdoll=True)], move=mv(x=1.25, y=0.9, f='kill', to=0.9))],
  fx=[dict(type='flash', at='kill', dur=0.2, amount=0.5), dict(type='impactframe', at='kill')],
  sfx=[dict(type='boom', at='kill', gain=0.8)])
# 19 Low on fuel,
S(cue='Low', loc='i_cabin', camera=dict(move='push', focus=[0.5, 0.5]), transition='whip',
  characters=[dict(id='brand', cast='brandX', x=0.3, y=feet(1.6, 0.5), scale=1.6, z='fg', mood='worried', lookAt='right'),
              dict(id='cooper', cast='cooperX', x=0.72, y=feet(1.7, 0.5), scale=1.7, z='fg', flip=True, mood='worried', lookAt='camera')],
  fx=[dict(type='fuel', at='Low', **{'from': 0.35}, to=0.05, dur=0.9, y=0.15, untilAt='Cooper', z='screen')],
  sfx=[dict(type='gulp', at='fuel', gain=0.5)])
# 20 Cooper detaches and falls into the black hole, Gargantua,
S(cue='Cooper detaches', loc='i_garg', camera=dict(move='push', amount=1.3, focus=[0.5, 0.42]), transition='cut',
  fx=[dict(type='spinfall', at='detaches', cast='cooperS', x=0.62, y=0.72, tx=0.5, ty=0.36, scale=0.6, dur=2.9, z='mid'),
      card('Gargantua', 'Gargantua', 0.12, size=100, until='so', sub='a black hole')],
  sfx=[dict(type='whoosh', at='detaches'), dict(type='sting', at='Gargantua', gain=0.6)])
# 21 so Brand can make it.
S(cue='so', loc='i_cabin', camera=dict(move='push', amount=1.2, focus=[0.5, 0.42]), transition='cut',
  characters=[dict(id='brand', cast='brandX', x=0.5, y=feet(2.2, 0.44), scale=2.2, z='fg', mood='sad', lookAt='camera', keys=[dict(cue='make', mood='determined')])],
  sfx=[])
# 22 Inside, he sees Murph's bedroom across all of time.
S(cue='Inside', loc='i_tess', camera=dict(move='push', focus=[0.5, 0.45]), transition='whip',
  characters=[dict(id='cooper', cast='cooperS', x=0.5, y=0.82, scale=1.5, z='fg', action='float', mood='shocked', lookAt='left', air=[dict(at=0, h=0.04), dict(at='time', h=0.08)], keys=[dict(cue='bedroom', lookAt='right'), dict(cue='time', lookAt='camera')])],
  fx=[card('across', 'every moment', 0.12, size=90, until='He', sub="of Murph's room")],
  sfx=[dict(type='whoosh', at=0.0)])
# 23 He was the ghost.
S(cue='He was', loc='i_tess', camera=dict(move='punch', amount=0.6, focus=[0.45, 0.45]), transition='cut',
  characters=[dict(id='cooper', cast='cooperS', x=0.62, y=feet(2.0, 0.44), scale=2.0, z='fg', flip=True, action='knock', mood='shocked', lookAt='left', keys=[dict(cue='ghost', mood='sad', lookAt='camera')])],
  fx=[dict(type='fallbook', at='was', x=0.2, y=0.42, yFloor=0.95, dir=-1, col='#a83a2a', z='mid'), card('ghost', 'he was the ghost', 0.12, size=88, until='He ticks')],
  sfx=[dict(type='knock', at='was', gain=0.6), dict(type='sting', at='ghost', gain=0.6)])
# 24 He ticks the data into her watch in Morse code.
S(cue='He ticks', loc='i_tess', camera=dict(move='push', focus=[0.5, 0.45]), transition='cut',
  characters=[dict(id='cooper', cast='cooperS', x=0.5, y=feet(2.2, 0.44), scale=2.2, z='fg', action='knock', mood='determined', lookAt='right')],
  fx=[card('Morse', 'Morse code', 0.12, size=96, until='Murph', sub='in the second hand')],
  sfx=[dict(type='tick', at='ticks', gain=0.5), dict(type='tick', at='data', gain=0.5), dict(type='tick', at='watch', gain=0.5), dict(type='tick', at='Morse', gain=0.5)])
# 25 Murph cracks gravity,
S(cue='Murph cracks', loc='i_bedroom', camera=dict(move='push', amount=1.2, focus=[0.5, 0.42]), transition='whip',
  characters=[dict(id='murph', cast='murphA', x=0.5, y=feet(2.2, 0.44), scale=2.2, z='fg', action='hold', prop='watch', mood='shocked', lookAt='down', keys=[dict(cue='gravity', action='cheer', prop=None, mood='happy', lookAt='camera')])],
  fx=[card('gravity', 'gravity: solved', 0.12, size=92, until='and humanity'), dict(type='confetti', at='gravity')],
  sfx=[dict(type='tada', at='gravity', gain=0.5)])
# 26 and humanity leaves Earth.
S(cue='and humanity', loc='i_corn', camera=dict(move='tilt_up', amount=1.0, focus=[0.5, 0.45]), transition='cut',
  characters=[dict(id='murph', cast='murphA', x=0.24, y=feet(1.6, 0.58), scale=1.6, z='fg', mood='happy', lookAt='up')],
  fx=[dict(type='ark', at='leaves', x=0.58, y=0.6, scale=0.55, thrust=1.5, ppm=9, z='mid')],
  sfx=[dict(type='boom', at='leaves', gain=0.6), dict(type='whoosh', at='Earth')])
# 27 Cooper wakes on a station by Saturn.
S(cue='Cooper wakes', loc='i_station', camera=dict(move='tilt_up', amount=1.0, focus=[0.5, 0.4]), transition='whip',
  characters=[dict(id='cooper', cast='cooperG', x=0.5, y=feet(1.8, 0.52), scale=1.8, z='fg', mood='shocked', lookAt='up', keys=[dict(cue='Saturn', mood='happy', lookAt='camera')])],
  fx=[card('station', 'a station', 0.12, size=96, until='Murph', sub='by Saturn')],
  sfx=[dict(type='whoosh', at=0.0), dict(type='ting', at='station', gain=0.5)])
# 28 Murph is old now, and sends him to find Brand.
S(cue='Murph is', loc='i_hospital', camera=dict(move='push', focus=[0.45, 0.5]), transition='cut',
  characters=[dict(id='murph', cast='murphO', x=0.3, y=0.74, scale=1.15, z='fg', action='sit', mood='happy', lookAt='cooper', keys=[dict(cue='sends', action='point', lookAt='right')]),
              dict(id='cooper', cast='cooperG', x=0.76, y=feet(1.7, 0.5), scale=1.7, z='fg', flip=True, mood='sad', lookAt='murph', keys=[dict(cue='find', mood='determined', lookAt='camera')])],
  sfx=[])
# 29 Would you have stayed?
S(cue='Would', loc='i_porch', camera=dict(move='push', amount=1.2, focus=[0.5, 0.4]), transition='zoom',
  characters=[dict(id='cooper', cast='cooper', x=0.5, y=feet(2.3, 0.42), scale=2.3, z='fg', mood='sad', lookAt='camera')],
  fx=[dict(type='darken', at=0, keys=[dict(at='stayed', a=0.0), dict(at=2.2, a=0.0), dict(at=2.7, a=1.0)], z='screen')],
  sfx=[])

S_ = dict(title='Interstellar in a Minute', fps=60, charStyle='rc', sprites='props',
  features=dict(depth=True, motionBlur=True, rigV2=True, lipSync=False, crowdFX=True), motion_blur=dict(samples=8, shutter=0.5),
  caption_y=0.68, caption_case='lower', caption_size=78, caption_swaps={'twenty-three': '23', 'ex-nasa': 'ex-nasa'},
  grade='brightness(1.12) saturate(1.3) contrast(1.06)', thumbnail_cue='wave', tail=0.6,
  music=dict(style='cosmic', level_db=-24),
  cast=dict(cooper=dict(costume='workshirt_blue', hat='cap', hair='#5a3a22', mood='neutral'),
            cooperS=dict(costume='space_white', hat='space_helmet', hair='#5a3a22', mood='neutral'),
            cooperX=dict(costume='space_white', hair='#5a3a22', mood='neutral'),
            cooperG=dict(costume='workshirt_blue', hair='#6a4a32', mood='neutral'),
            murphK=dict(costume='kid_yellow', hairLong='#7a4a2a', hair='#7a4a2a', mood='neutral'),
            murphA=dict(costume='cardigan_green', hairLong='#8a4a2a', hair='#8a4a2a', mood='neutral'),
            murphO=dict(costume='gown_blue', hairLong='#ebe8e2', hair='#ebe8e2', mood='neutral'),
            brand=dict(costume='space_white_b', hat='space_helmet', hairLong='#b88a50', hair='#b88a50', mood='neutral'),
            brandX=dict(costume='space_white_b', hairLong='#b88a50', hair='#b88a50', mood='neutral'),
            doyle=dict(costume='space_white_b', hat='space_helmet', hair='#2a1a10', mood='neutral'),
            mann=dict(costume='space_white', hat='space_helmet', hair='#a8a296', facial='beard', mood='smug'),
            prof=dict(costume='suit_grey', hair='#e6e3dc', facial='moustache', mood='neutral')),
  scenes=sc)
json.dump(S_, open(P, 'w'), indent=1); print(len(sc), 'scenes')
