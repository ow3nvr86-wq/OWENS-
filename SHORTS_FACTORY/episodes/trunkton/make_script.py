"""TRUNKTON (the town on the back of a giant elephant): tools/trunkton_oneshot.py renders the 3D frames into oneshot/ (with
camera.json and steps.json, hard cuts). The compositor adds captions, a few bold callouts, the sound effects and the user's
music. Every time comes from a cue word in work/words.json. Original designs; no logos or official avatars."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(HERE, 'script.json')
CJ = json.load(open(os.path.join(HERE, 'oneshot', 'camera.json'))); b = CJ['beats']
ST = json.load(open(os.path.join(HERE, 'oneshot', 'steps.json')))
WORDS = json.load(open(os.path.join(HERE, 'work', 'words.json'))); END = WORDS['duration'] + 1.8

fx = [dict(type='callout', at=b['never2'] - 0.05, dur=2.2, x=0.5, y=0.16, text='RULE #1', sub='NEVER STOP MOVING', size=100, edge='#ffd21e'),
      dict(type='title', at=b['crawlback'] - 0.05, untilAt=b['taller'] + 0.9, text='CRAWLBACK', size=140, y=0.17),
      dict(type='callout', at=b['tonight'] - 0.05, dur=1.6, x=0.5, y=0.16, text='TONIGHT...', size=96, edge='#7ad1ff'),
      dict(type='title', at=b['stomp'] - 0.02, untilAt=b['stomp'] + 0.85, text='STOMP!', size=170, y=0.2),
      dict(type='flash', at=b['stomp'] - 0.02, dur=0.18, amount=0.35),
      dict(type='callout', at=b['hundred'] - 0.05, dur=END - 1.0 - b['hundred'], x=0.5, y=0.16, text='100 MORE', size=110, edge='#ff5a4f'),
      dict(type='darken', at=0.0, keys=[dict(at=END - 0.9, a=0.0), dict(at=END - 0.2, a=1.0)])]

sfx = [dict(type='whoosh', at=0.05, gain=0.35), dict(type='wind', at=0.0, dur=7.0, gain=0.12), dict(type='trumpet', at=b['giant'] + 0.35, gain=0.45),
       dict(type='ting', at=b['never2'], gain=0.3), dict(type='sting', at=b['following'], gain=0.4), dict(type='sting', at=b['crawlback'], gain=0.55),
       dict(type='rumble', at=b['huge'] - 0.1, dur=1.6, gain=0.5), dict(type='scrape', at=b['long'] - 0.1, dur=2.4, gain=0.5),
       dict(type='wind', at=b['but'], dur=3.0, gain=0.15), dict(type='rumble', at=b['stops2'] - 0.1, dur=1.2, gain=0.55),
       dict(type='scramble', at=b['everyone'], dur=1.6, gain=0.5), dict(type='sting', at=b['coming'], gain=0.35),
       dict(type='sting', at=b['closer1'], gain=0.45), dict(type='sting', at=b['closer2'], gain=0.55), dict(type='whoosh', at=b['so'], gain=0.3),
       dict(type='pour', at=b['T_L'] + 0.1, dur=3.2, gain=0.6), dict(type='chew', at=b['eats'], dur=1.1, gain=0.6),
       dict(type='trumpet', at=b['up'] - 0.1, gain=0.85), dict(type='rumble', at=b['turns'], dur=3.2, gain=0.6),
       dict(type='boom', at=ST['hit'], gain=0.55), dict(type='boom', at=ST['stomp'], gain=1.0), dict(type='thud', at=ST['stomp'], gain=1.0),
       dict(type='cheer', at=b['cheers'] - 0.5, dur=2.4, gain=0.7), dict(type='trumpet', at=b['the_w'] + 0.5, gain=0.45),
       dict(type='wind', at=b['then'], dur=4.0, gain=0.2), dict(type='sting', at=b['hundred'], gain=0.65)]
sfx += [dict(type='bell', at=t, dur=2.5, gain=0.6 if i == 0 else 0.4) for i, t in enumerate(ST['bells'])]
sfx += [dict(type='thud', at=t, gain=0.7) for t in ST['esteps']]
sfx += [dict(type='thud', at=t, gain=0.4) for t in ST['steps']]

S_ = dict(title='Trunkton', fps=60, tail=1.8, charStyle='rc', sprites='props',
  features=dict(depth=False, motionBlur=False, rigV2=True, lipSync=False, crowdFX=False),
  caption_y=0.7, caption_case='lower', caption_size=80, grade='brightness(1.06) saturate(1.3) contrast(1.05)', thumbnail_cue=b['crawlback'] + 0.5,
  music=dict(level_db=-25, segments=[dict(file='music/six_forty_seven.mp3', offset=0.0, fadeIn=0.8, fadeOut=1.5, **{'from': 0.0, 'to': END})]),
  cast={}, scenes=[dict(cue='I', bgseq=dict(dir='oneshot'), transition='cut', characters=[], fx=fx, sfx=sfx)])
json.dump(S_, open(P, 'w'), indent=1, ensure_ascii=False); print('1 scene,', len(fx), 'fx,', len(sfx), 'sfx; end', round(END, 2))
