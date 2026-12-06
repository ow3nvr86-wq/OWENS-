"""FLOATBURY (the town held up by balloons above the clouds): tools/floatbury_oneshot.py renders the 3D frames into oneshot/ (with
camera.json and steps.json, hard cuts). The compositor adds captions, a few bold callouts, the sound effects and the user's
music. Every time comes from a cue word in work/words.json or from the scene's own physics (pops, lightning, chomps).
Original designs; no logos or official avatars."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(HERE, 'script.json')
CJ = json.load(open(os.path.join(HERE, 'oneshot', 'camera.json'))); b = CJ['beats']
ST = json.load(open(os.path.join(HERE, 'oneshot', 'steps.json')))
WORDS = json.load(open(os.path.join(HERE, 'work', 'words.json'))); END = WORDS['duration'] + 1.8
FEAT = ST['featured']; CH1, CH2 = ST['chomp']

fx = [dict(type='callout', at=b['never'] - 0.05, dur=2.0, x=0.5, y=0.16, text='RULE #1', sub='NEVER POP A BALLOON', size=100, edge='#ffd21e'),
      dict(type='title', at=b['gulper'] - 0.05, untilAt=b['lake'] + 0.5, text='THE GULPER', size=130, y=0.17),
      dict(type='title', at=CH1 - 0.02, untilAt=CH1 + 0.45, text='CHOMP!', size=150, y=0.2),
      dict(type='flash', at=ST['flashes'][1], dur=0.16, amount=0.3)]
for k, (t, x) in enumerate(zip(FEAT, (0.3, 0.68, 0.45))):
    fx.append(dict(type='callout', at=t - 0.02, dur=0.42, x=x, y=0.2 + 0.05 * k, text='POP!', size=120, edge='#ff3b3b'))
fx += [dict(type='title', at=b['higher2'] - 0.05, untilAt=b['we'] - 0.1, text='HIGHER!', size=130, y=0.18),
       dict(type='darken', at=0.0, keys=[dict(at=END - 0.9, a=0.0), dict(at=END - 0.2, a=1.0)])]

sfx = [dict(type='whoosh', at=0.05, gain=0.35), dict(type='wind', at=0.0, dur=9.0, gain=0.12), dict(type='ting', at=b['never'], gain=0.3),
       dict(type='sting', at=b['under'], gain=0.4), dict(type='rumble', at=b['gulper'] - 0.1, dur=2.0, gain=0.55), dict(type='sting', at=b['gulper'], gain=0.5),
       dict(type='rumble', at=b['always1'], dur=2.6, gain=0.4), dict(type='whoosh', at=CH1 - 0.6, gain=0.3), dict(type='chomp', at=CH1, gain=0.9),
       dict(type='rain', at=b['but'] - 0.1, dur=b['we'] - b['but'] + 0.2, gain=0.22), dict(type='gust', at=b['storm'], dur=2.5, gain=0.4),
       dict(type='rumble', at=b['starts'], dur=2.0, gain=0.5), dict(type='whoosh', at=b['down'] - 0.1, gain=0.4), dict(type='sting', at=b['opens'], gain=0.6),
       dict(type='scream', at=b['everyone'] - 0.05, dur=1.8, gain=0.6), dict(type='scramble', at=b['runs'] - 0.2, dur=1.6, gain=0.4),
       dict(type='lock', at=b['T_LEV'], gain=0.8), dict(type='inflate', at=b['T_GB0'], dur=b['T_GB1'] - b['T_GB0'] + 0.3, gain=0.7),
       dict(type='whoosh', at=b['pulls'] - 0.1, gain=0.45), dict(type='chomp', at=CH2, gain=1.0), dict(type='gust', at=b['higher1'], dur=2.2, gain=0.45),
       dict(type='whoosh', at=b['burst2'] - 0.15, gain=0.55), dict(type='cheer', at=b['cheers'] - 0.5, dur=2.4, gain=0.7), dict(type='tada', at=b['cheers'] - 0.2, gain=0.3),
       dict(type='hum', at=b['moon'], dur=END - b['moon'] - 0.5, gain=0.35), dict(type='rumble', at=b['dark'] - 0.2, dur=2.0, gain=0.5),
       dict(type='sting', at=b['reaching'] - 0.1, gain=0.65), dict(type='creak', at=b['reaching'] + 0.3, dur=1.8, gain=0.35)]
sfx += [dict(type='thunder', at=t, dur=3.0, gain=0.7 if i == 1 else 0.5) for i, t in enumerate(ST['flashes'])]
sfx += [dict(type='pop', at=t, gain=1.0) for t in FEAT]
sfx += [dict(type='pop', at=t, gain=0.3) for t in ST['pops'] if all(abs(t - f) > 0.05 for f in FEAT)]

S_ = dict(title='Floatbury', fps=60, tail=1.8, charStyle='rc', sprites='props',
  features=dict(depth=False, motionBlur=False, rigV2=True, lipSync=False, crowdFX=False),
  caption_y=0.7, caption_case='lower', caption_size=80, grade='brightness(1.06) saturate(1.3) contrast(1.05)', thumbnail_cue=b['biggest'] + 0.8,
  music=dict(level_db=-25, segments=[dict(file='music/six_forty_seven.mp3', offset=0.0, fadeIn=0.8, fadeOut=1.5, **{'from': 0.0, 'to': END})]),
  cast={}, scenes=[dict(cue='I', bgseq=dict(dir='oneshot'), transition='cut', characters=[], fx=fx, sfx=sfx)])
json.dump(S_, open(P, 'w'), indent=1, ensure_ascii=False); print('1 scene,', len(fx), 'fx,', len(sfx), 'sfx; end', round(END, 2))
