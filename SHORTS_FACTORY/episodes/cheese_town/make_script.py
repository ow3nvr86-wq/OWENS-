"""BRICKHOLLOW (the cheese town): a blocky block-game town story. tools/cheese_oneshot.py renders the 3D frames into
oneshot/ (with camera.json, hard cuts, 60 fps). The compositor adds captions, a few bold callouts, the sound effects and
the user's music. Every time comes from a cue word in work/words.json. Original designs; no logos or official avatars."""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(HERE, 'script.json')
CJ = json.load(open(os.path.join(HERE, 'oneshot', 'camera.json'))); b = CJ['beats']
WORDS = json.load(open(os.path.join(HERE, 'work', 'words.json'))); END = WORDS['duration'] + 1.2

fx = [dict(type='callout', at=b['nine'] - 0.05, dur=2.0, x=0.5, y=0.16, text='9:00 PM', sub='THE BELL', size=96, edge='#ffd21e'),
      dict(type='title', at=b['whiskers1'] - 0.05, untilAt=b['taller'] + 0.9, text='OLD WHISKERS', size=150, y=0.17),
      dict(type='callout', at=b['seven'] - 0.05, dur=1.8, x=0.5, y=0.16, text='HOUSE #7', sub='NO CHEESE', size=100, edge='#ff4a3d'),
      dict(type='callout', at=b['morning'] - 0.3, dur=2.0, x=0.5, y=0.16, text='THE NEXT MORNING', size=84, edge='#7ad1ff'),
      dict(type='flash', at=b['gone'] - 0.1, dur=0.3, amount=0.55),
      dict(type='darken', at=0.0, keys=[dict(at=b['chewing'] + 0.9, a=0.0), dict(at=b['chewing'] + 1.7, a=1.0)])]

thuds = [b['then'] + 0.92 * k for k in range(40)]
thuds = [t for t in thuds if t < b['whole'] - 0.4 and not (b['stops'] < t < b['moves'])]
sfx = [dict(type='whoosh', at=0.05, gain=0.4), dict(type='pop', at=b['cheese1'] + 0.5, gain=0.4), dict(type='ting', at=b['cheddar'], gain=0.4),
       dict(type='bell', at=b['bell1'], gain=0.9), dict(type='slams', at=b['every2'] + 0.05, gain=0.6), dict(type='lock', at=b['locks'], gain=0.6),
       dict(type='crackle', at=b['light'], gain=0.25)]
sfx += [dict(type='thud', at=t, gain=0.85) for t in thuds]
sfx += [dict(type='squeak', at=b['squeak1'] + 0.55, gain=0.45), dict(type='squeak', at=b['squeak2'] + 0.55, gain=0.5), dict(type='creak', at=b['blinds'], gain=0.3),
        dict(type='sting', at=b['whiskers1'], gain=0.55), dict(type='sniff', at=b['sniffs1'], gain=0.7), dict(type='gulp', at=b['cheese2'] + 0.1, gain=0.6),
        dict(type='sting', at=b['seven'], gain=0.4), dict(type='sniff', at=b['sniffs2'], gain=0.7), dict(type='rumble', at=b['whole'] - 0.3, dur=2.2, gain=0.9),
        dict(type='whoosh', at=b['whole'] - 0.1, dur=1.2, gain=0.9), dict(type='crash', at=b['gone'], gain=0.6), dict(type='gulp', at=b['gone'] + 0.5, gain=0.7),
        dict(type='wind', at=b['morning'] - 0.3, dur=4.5, gain=0.15), dict(type='creak', at=b['that'], gain=0.3), dict(type='slam', at=b['lock'] - 0.1, gain=0.5),
        dict(type='lock', at=b['lock'] + 0.2, gain=0.6), dict(type='tick', at=b['lights'], gain=0.8), dict(type='bell', at=b['bell2'], gain=0.9),
        dict(type='sting', at=b['behind'], gain=0.5), dict(type='chew', at=b['hear'] + 0.1, dur=2.2, gain=0.8)]

S_ = dict(title='Brickhollow', fps=60, tail=1.2, charStyle='rc', sprites='props',
  features=dict(depth=False, motionBlur=False, rigV2=True, lipSync=False, crowdFX=False),
  caption_y=0.7, caption_case='lower', caption_size=80, grade='brightness(1.06) saturate(1.3) contrast(1.05)', thumbnail_cue=b['whiskers1'] + 0.6,
  music=dict(level_db=-25, segments=[dict(file='music/six_forty_seven.mp3', offset=0.0, fadeIn=0.8, fadeOut=1.5, **{'from': 0.0, 'to': END})]),
  cast={}, scenes=[dict(cue='Everyone', bgseq=dict(dir='oneshot'), transition='cut', characters=[], fx=fx, sfx=sfx)])
json.dump(S_, open(P, 'w'), indent=1, ensure_ascii=False); print('1 scene,', len(fx), 'fx,', len(sfx), 'sfx; end', round(END, 2))
