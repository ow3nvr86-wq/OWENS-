"""GLOWMOOR (the porch-light town): a blocky block-game town story at night. tools/glowmoor_oneshot.py renders the 3D frames
into oneshot/ (with camera.json and steps.json, hard cuts). The compositor adds captions, a few bold callouts, the sound
effects and the user's music. Every time comes from a cue word in work/words.json. Original designs; no logos or official avatars."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(HERE, 'script.json')
CJ = json.load(open(os.path.join(HERE, 'oneshot', 'camera.json'))); b = CJ['beats']; shots = dict((n, s) for s, n in CJ['shots'])
STEPS = json.load(open(os.path.join(HERE, 'oneshot', 'steps.json')))['steps']
WORDS = json.load(open(os.path.join(HERE, 'work', 'words.json'))); END = WORDS['duration'] + 1.8

fx = [dict(type='callout', at=b['midnight'] - 0.05, dur=2.0, x=0.5, y=0.16, text='12:00 AM', sub='MIDNIGHT', size=96, edge='#7ad1ff'),
      dict(type='title', at=b['mister'] - 0.05, untilAt=b['taller'] + 1.0, text='MISTER KNOCK', size=140, y=0.17),
      dict(type='callout', at=b['nine'] - 0.05, dur=1.9, x=0.5, y=0.16, text='HOUSE #9', size=100, edge='#ffd21e'),
      dict(type='callout', at=b['in_m'] - 0.2, dur=2.0, x=0.5, y=0.16, text='THE NEXT MORNING', size=84, edge='#7ad1ff'),
      dict(type='flash', at=b['out2'] - 0.05, dur=0.15, amount=0.25),
      dict(type='darken', at=0.0, keys=[dict(at=END - 0.9, a=0.0), dict(at=END - 0.2, a=1.0)])]

knocks = [b[k] for k in ('k1', 'k2', 'k3', 'k4', 'k5', 'k6', 'k7', 'k8', 'k9')]
sfx = [dict(type='whoosh', at=0.05, gain=0.35), dict(type='ting', at=b['bulbs1'], gain=0.35), dict(type='sting', at=b['dont'], gain=0.35),
       dict(type='tick', at=b['midnight'] - 0.1, gain=0.7), dict(type='wind', at=b['the_w'], dur=3.0, gain=0.25),
       dict(type='sting', at=b['mister'], gain=0.55), dict(type='scrape', at=b['long'] - 0.1, dur=2.4, gain=0.55),
       dict(type='buzz', at=b['flickers'] - 0.05, dur=b['out1'] - b['flickers'] + 0.1, gain=0.6), dict(type='pop', at=b['out1'], gain=0.4),
       dict(type='creak', at=b['opens'] - 0.1, dur=1.6, gain=0.55), dict(type='gust', at=b['gone'] - 0.6, dur=2.0, gain=0.35),
       dict(type='wind', at=b['in_m'] - 0.2, dur=4.0, gain=0.12), dict(type='ting', at=b['its'] + 0.1, gain=0.3),
       dict(type='powerdown', at=b['out2'] - 0.35, dur=1.6, gain=0.8), dict(type='sting', at=b['downstairs'], gain=0.45),
       dict(type='creak', at=b['k9'] + 0.35, dur=1.4, gain=0.6), dict(type='sting', at=b['k9'] + 0.9, gain=0.55)]
sfx += [dict(type='doorknock', at=t, gain=1.0) for t in knocks]
sfx += [dict(type='thud', at=t, gain=0.55) for t in STEPS]

S_ = dict(title='Glowmoor', fps=60, tail=1.8, charStyle='rc', sprites='props',
  features=dict(depth=False, motionBlur=False, rigV2=True, lipSync=False, crowdFX=False),
  caption_y=0.7, caption_case='lower', caption_size=80, grade='brightness(1.06) saturate(1.3) contrast(1.05)', thumbnail_cue=b['mister'] + 0.6,
  music=dict(level_db=-25, segments=[dict(file='music/six_forty_seven.mp3', offset=0.0, fadeIn=0.8, fadeOut=1.5, **{'from': 0.0, 'to': END})]),
  cast={}, scenes=[dict(cue='Everyone', bgseq=dict(dir='oneshot'), transition='cut', characters=[], fx=fx, sfx=sfx)])
json.dump(S_, open(P, 'w'), indent=1, ensure_ascii=False); print('1 scene,', len(fx), 'fx,', len(sfx), 'sfx; end', round(END, 2))
