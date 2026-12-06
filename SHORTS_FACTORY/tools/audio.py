"""Sound for an episode: synthesised music + cartoon SFX placed from script.json cues and the word times, mixed under
the voice: voice 0 dB, music about -20 dB under it (ducked while the voice speaks), SFX about -12 dB under it.
Writes <episode>/audio/{music,sfx,mix}.wav.   Run: $SHORTS_PY tools/audio.py episodes/<name>"""
import json, os, re, subprocess, sys, wave
import numpy as np

EP = sys.argv[1]; SR = 48000
rng = np.random.default_rng(3)
S = json.load(open(os.path.join(EP, 'script.json'))); WJ = json.load(open(os.path.join(EP, 'work', 'words.json')))
WORDS = WJ['words']
def load(p):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(np.float64)
VO = load(os.path.join(EP, 'voice.wav')); VO = np.concatenate([VO, np.zeros(int(S.get('tail', 0) * SR))]); N = len(VO)   # tail: hold after the last word
norm = lambda s: re.sub(r"[^a-z0-9 ]", ' ', s.lower().replace("'", '')).split()
NORM = [''.join(norm(w['word'])) for w in WORDS]
def cue_index(cue, frm=0):
    toks = norm(str(cue))
    for i in range(frm, len(NORM)):
        if all(i + k < len(NORM) and NORM[i + k] == tk for k, tk in enumerate(toks)): return i
    raise SystemExit('cue not found: %r' % cue)
# scene starts, same rule as the compositor
starts, ptr = [], 0
for i, sc in enumerate(S['scenes']):
    idx = 0 if i == 0 else cue_index(sc['cue'], ptr); ptr = idx; starts.append((0.0 if i == 0 else WORDS[idx]['start'] - 0.06, idx))

def t_(d): return np.arange(max(1, int(d * SR))) / SR
def env(n, a, r):
    e = np.ones(n); a, r = max(1, int(a * SR)), max(1, int(r * SR)); e[:min(a, n)] = np.linspace(0, 1, min(a, n)); e[max(0, n - r):] *= np.linspace(1, 0, n - max(0, n - r)); return e
def box(x, k):
    if k <= 1: return x
    c = np.cumsum(np.concatenate([[0.0], x])); h = k // 2
    i0 = np.clip(np.arange(len(x)) - h, 0, len(x)); i1 = np.clip(np.arange(len(x)) - h + k, 0, len(x)); return (c[i1] - c[i0]) / np.maximum(1, i1 - i0)
def lp(x, fc, p=2):
    k = max(1, int(SR / fc / 2))
    for _ in range(p): x = box(x, k)
    return x
def hp(x, fc): return x - lp(x, fc)
def bp(x, a, b): return lp(hp(x, a), b)
def noise(d): return rng.standard_normal(int(d * SR))
def put(buf, x, at, g=1.0):
    i = int(at * SR)
    if i >= len(buf) or i + len(x) <= 0: return
    j = max(0, -i); x = x[j:]; i = max(0, i); n = min(len(x), len(buf) - i); buf[i:i + n] += x[:n] * g
mtof = lambda m: 440 * 2 ** ((m - 69) / 12)

# ---------------- instruments ----------------
def pluck(f, d=0.6): t = t_(d); return sum(np.sin(2 * np.pi * f * k * t) * 0.85 ** k * np.exp(-t * (4 + 2.5 * k)) for k in range(1, 7)) * env(len(t), 0.002, 0.05)
def kick(d=0.3): t = t_(d); f = 55 * (1 + 1.2 * np.exp(-t * 30)); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 10)
def snare(d=0.18): t = t_(d); return hp(noise(d), 1500) * np.exp(-t * 25) * 0.7 + np.sin(2 * np.pi * 200 * t) * np.exp(-t * 30) * 0.3
def taiko(d=0.6): t = t_(d); f = 70 * (1 + 0.5 * np.exp(-t * 12)); return (np.sin(2 * np.pi * np.cumsum(f) / SR) + lp(noise(d), 300) * 0.4) * np.exp(-t * 6)
def brass(f, d): t = t_(d); x = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 9)); return lp(x, 1400) * env(len(t), 0.05, 0.12)
def flute(f, d): t = t_(d); return (np.sin(2 * np.pi * f * t * (1 + 0.004 * np.sin(2 * np.pi * 5.5 * t))) + 0.1 * np.sin(4 * np.pi * f * t)) * env(len(t), 0.04, 0.08)

def music_march(dur, bpm):
    out = np.zeros(int(dur * SR)); beat = 60 / bpm
    PROG = [50, 45, 47, 43]; MEL = [74, 76, 77, 76, 74, 72, 74, 69, 74, 77, 79, 77, 76, 74, 72, 74]
    nb = int(dur / beat)
    for b in range(nb):
        tb = b * beat; bar = (b // 4) % 4
        if b % 2 == 0: put(out, kick(), tb, 0.9)
        else: put(out, snare(), tb, 0.6)
        put(out, snare(0.06), tb + beat / 2, 0.15)
        put(out, pluck(mtof(PROG[bar] - 12 + (7 if b % 2 else 0))), tb, 0.7)
        if b % 4 == 0: put(out, taiko(), tb, 0.5)
        if b % 4 == 1:
            for n in (PROG[bar] + 12, PROG[bar] + 16 - (1 if bar in (1, 2) else 0), PROG[bar] + 19): put(out, brass(mtof(n), beat * 0.45), tb, 0.08)
        if b % 2 == 0: put(out, flute(mtof(MEL[(b // 2) % 16]), beat * 1.7), tb, 0.12)
    return out

def sq(f, d, duty=0.5):                                   # a soft square-ish lead
    t = t_(d); x = np.sign(np.sin(2 * np.pi * f * t) - (1 - 2 * duty) * 0.0); return lp(x, 3500) * env(len(t), 0.005, 0.06)
def clap(d=0.2): t = t_(d); return bp(noise(d), 900, 4000) * (np.exp(-t * 30) + 0.5 * np.exp(-np.maximum(0, t - 0.012) * 40))


def music_bouncy(dur, bpm):
    """upbeat game-show bounce: four-on-the-floor kick, claps, an octave bass, a square-lead hook"""
    out = np.zeros(int(dur * SR)); beat = 60 / bpm
    PROG = [48, 45, 41, 43]                               # C Am F G
    HOOK = [72, 76, 79, 76, 77, 76, 74, 72, 69, 72, 76, 72, 71, 74, 79, 74]
    for b in range(int(dur / beat)):
        tb = b * beat; bar = (b // 4) % 4; root = PROG[bar]
        put(out, kick(0.25), tb, 0.85)
        if b % 2: put(out, clap(), tb, 0.45)
        put(out, snare(0.04), tb + beat / 2, 0.12)
        for k, off in enumerate((0, 0.5)): put(out, pluck(mtof(root - 12 + 12 * k), 0.3), tb + off * beat, 0.5)
        if b % 2 == 0: put(out, sq(mtof(HOOK[(b // 2) % 16]), beat * 0.9, 0.25), tb, 0.07)
        if b % 4 == 0:
            for n in (root + 12, root + 16 - (1 if bar == 1 else 0), root + 19): put(out, sq(mtof(n), beat * 3.6), tb, 0.025)
    return out


def hat(d=0.05): t = t_(d); return hp(noise(d), 7000) * np.exp(-t * 90)
def music_chill(dur, bpm):
    """lazy sunny-street groove: soft kick and rim, a warm electric-piano chord, a walking bass"""
    out = np.zeros(int(dur * SR)); beat = 60 / bpm
    PROG = [(41, [65, 69, 72, 76]), (40, [64, 67, 71, 74]), (38, [62, 65, 69, 72]), (43, [62, 67, 71, 74])]   # Fmaj7 Em7 Dm7 G
    for b in range(int(dur / beat)):
        tb = b * beat; root, ch = PROG[(b // 4) % 4]
        if b % 4 in (0, 2): put(out, kick(0.3), tb, 0.6)
        if b % 2: put(out, lp(snare(0.08), 3000), tb, 0.25)
        put(out, hat(), tb + beat * 0.5, 0.18); put(out, hat(), tb + beat * 0.83, 0.1)
        put(out, pluck(mtof(root - 12 + (0, 7, 12, 7)[b % 4]), beat * 0.9), tb, 0.45)
        if b % 4 == 0:
            for n in ch: put(out, lp(pluck(mtof(n), beat * 3.5), 1800), tb + 0.01 * (n % 3), 0.09)
    return out
def music_chase(dur, bpm):
    """the chase: driving kick, snare on 2 and 4, sixteenth hats, a minor octave bass ostinato, brass stabs"""
    out = np.zeros(int(dur * SR)); beat = 60 / bpm
    BASS = [38, 38, 50, 38, 41, 38, 48, 38]; STAB = [(62, 65, 69), (60, 63, 67), (58, 62, 65), (57, 61, 64)]
    for b in range(int(dur / beat)):
        tb = b * beat; bar = (b // 4) % 4
        put(out, kick(0.22), tb, 0.9)
        if b % 2: put(out, snare(0.16), tb, 0.55); put(out, clap(), tb, 0.25)
        for k in range(4): put(out, hat(), tb + k * beat / 4, 0.16 if k % 2 else 0.08)
        for k in range(2): put(out, lp(sq(mtof(BASS[(b * 2 + k) % 8] - 12), beat * 0.45), 900), tb + k * beat / 2, 0.32)
        if b % 4 == 0:
            for n in STAB[bar]: put(out, brass(mtof(n), beat * 0.35), tb, 0.13)
        if b % 4 == 3:
            for n in STAB[bar]: put(out, brass(mtof(n), beat * 0.2), tb + beat * 0.5, 0.1)
    return out
def pad(fs, d, cut=900):                                  # a slow detuned string-ish pad
    t = t_(d); x = sum(np.sin(2 * np.pi * f * t * (1 + dt)) for f in fs for dt in (-0.004, 0.0, 0.005)); return lp(x, cut) * env(len(t), d * 0.3, d * 0.3)
def music_dread(dur, bpm):
    """dystopian dread: a low drone, a slow heartbeat kick, a minor pad that shifts every 4 bars, high glassy tones"""
    out = np.zeros(int(dur * SR)); beat = 60 / bpm; t = t_(dur)
    out += (np.sin(2 * np.pi * 36.7 * t) * 0.5 + np.sin(2 * np.pi * 55 * t * (1 + 0.002 * np.sin(2 * np.pi * 0.1 * t))) * 0.3) * 0.5
    out += lp(noise(dur), 200) * 0.08
    CH = [(50, 53, 57), (49, 52, 56), (46, 50, 53), (48, 51, 55)]
    for b in range(int(dur / beat)):
        tb = b * beat
        if b % 2 == 0: put(out, kick(0.35), tb, 0.55); put(out, kick(0.3), tb + beat * 0.32, 0.3)
        if b % 16 == 0: put(out, pad([mtof(n) for n in CH[(b // 16) % 4]], beat * 16), tb, 0.12)
        if b % 8 == 6: put(out, ting(mtof(86 + (b // 8) % 3), 1.6), tb, 0.06)
    return out
def music_reveal(dur, bpm):
    """the twist: the drone drops out to a single high tone and a sub boom"""
    out = np.zeros(int(dur * SR)); t = t_(dur)
    out += np.sin(2 * np.pi * mtof(88) * t) * 0.05 * env(len(t), 0.5, 0.5); put(out, boom(1.8), 0, 0.6)
    out += lp(noise(dur), 120) * 0.12 * env(len(t), 0.2, 0.6); return out
def organ(f, d):                                          # an organ-ish additive tone (soft attack, long body)
    t = t_(d); x = sum(np.sin(2 * np.pi * f * h * t) / h ** 1.3 for h in (1, 2, 3, 4, 6)); return x * env(len(t), min(0.25, d * 0.3), min(0.6, d * 0.4))
def music_cosmic(dur, bpm):
    """space and time: slow organ chords, a soft repeating eighth-note figure, a quiet clock tick on the beat"""
    out = np.zeros(int(dur * SR)); beat = 60 / bpm
    CH = [(45, 57, 60, 64), (41, 57, 60, 65), (48, 55, 60, 64), (43, 55, 59, 62)]          # Am  F  C  G
    for b in range(int(dur / beat)):
        tb = b * beat; ch = CH[(b // 8) % 4]
        if b % 8 == 0:
            for n in ch: put(out, lp(organ(mtof(n), beat * 8.2), 2600), tb, 0.1 if n > 50 else 0.16)
        for k in range(2): put(out, lp(organ(mtof(ch[1 + (b * 2 + k) % 3] + 12), beat * 0.45), 3200), tb + k * beat / 2, 0.035)
        put(out, hp(noise(0.012), 3000) * env(int(0.012 * SR), 0.001, 0.008), tb, 0.12)
    return out
MUSIC = dict(march=music_march, bouncy=music_bouncy, chill=music_chill, chase=music_chase, dread=music_dread, reveal=music_reveal, cosmic=music_cosmic)

# ---------------- SFX ----------------
def whoosh(d=0.3): t = t_(d); n = noise(d); return (lp(n, 1500) * 0.7 + hp(n, 600) * 0.3) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
def boing(d=0.5): t = t_(d); f = 230 + 160 * np.sin(2 * np.pi * 7 * t) * np.exp(-t * 3); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4)
def knock(): out = np.zeros(int(0.5 * SR)); [put(out, lp(noise(0.06), 900) * np.exp(-t_(0.06) * 60) + np.sin(2 * np.pi * 180 * t_(0.06)) * np.exp(-t_(0.06) * 50) * 0.5, k * 0.14) for k in range(3)]; return out
def ting(f=2600, d=0.6): t = t_(d); return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t * 5) * 0.6
def gulp(d=0.3): t = t_(d); f = 300 - 220 * t / d; return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
def tada(): out = np.zeros(int(0.9 * SR)); [put(out, brass(mtof(n), 0.25), i * 0.09, 0.5) for i, n in enumerate([67, 72, 76, 79])]; return out
def sting(): out = np.zeros(int(1.0 * SR)); put(out, taiko(0.8), 0, 1.0); put(out, brass(mtof(62), 0.7), 0, 0.5); put(out, brass(mtof(69), 0.7), 0, 0.3); return out
def fuse(d=1.0): t = t_(d); return hp(noise(d), 3000) * (0.5 + 0.5 * (rng.random(len(t)) > 0.97)) * env(len(t), 0.02, 0.2) * 0.6
def volley(d=1.4):
    out = np.zeros(int(d * SR))
    for k in range(22): put(out, whoosh(0.35 + rng.random() * 0.3) * (0.4 + rng.random() * 0.5), rng.random() * 0.5)
    put(out, hp(noise(d), 2500) * env(int(d * SR), 0.05, 0.6) * 0.25, 0)
    return out
def boom(d=1.4): t = t_(d); f = 45 * (1 + 0.8 * np.exp(-t * 7)); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.5) + lp(noise(d), 250) * np.exp(-t * 4) * 0.7
def voiceish(f0, d, formants, vib=6):
    t = t_(d); f = f0 * (1 + 0.02 * np.sin(2 * np.pi * vib * t)); ph = 2 * np.pi * np.cumsum(f) / SR; x = np.zeros_like(t)
    for k in range(1, 26):
        w = sum(a * np.exp(-((f0 * k - F) / bw) ** 2) for F, bw, a in formants); x += np.sin(ph * k) * w / k ** 0.3
    return x * env(len(t), 0.05, 0.15)
def charge(d=1.6):
    out = np.zeros(int(d * SR))
    for k in range(14): put(out, voiceish(140 + rng.random() * 80, d * 0.7, [(700, 200, 1), (1200, 300, 0.6)], 7) * 0.35, rng.random() * d * 0.3)
    return out
def scramble(d=1.2):
    out = np.zeros(int(d * SR))
    for k in range(30): put(out, lp(noise(0.05), 700) * np.exp(-t_(0.05) * 60), k * 0.04 + rng.random() * 0.01, 0.7)
    for k in range(4): put(out, voiceish(260 + k * 40, 0.3, [(800, 200, 1), (1300, 300, 0.5)]) * 0.5, 0.1 + k * 0.25)
    return out
def sneeze():
    out = np.zeros(int(0.9 * SR)); put(out, voiceish(330, 0.3, [(900, 250, 1), (1500, 300, 0.5)]) * 0.6, 0)                   # "ah-"
    put(out, hp(noise(0.35), 1800) * np.exp(-t_(0.35) * 8) * 0.9 + voiceish(280, 0.35, [(400, 150, 1), (900, 200, 0.4)]) * 0.5, 0.38)   # "-CHOO"
    return out
def drums(d=2.5):
    out = np.zeros(int(d * SR))
    for k in range(6): put(out, taiko(), k * 0.36, 0.9 - k * 0.08)
    return out
def march_steps(d=2.0):
    out = np.zeros(int(d * SR))
    for k in range(int(d / 0.29)): put(out, lp(noise(0.08), 500) * np.exp(-t_(0.08) * 45), k * 0.29, 0.8)
    return out
def siren(d=3.0):
    t = t_(d); f = np.where((t % 1.1) < 0.55, 960, 770) * (1 + 0.004 * np.sin(2 * np.pi * 6 * t))     # two-tone wail
    x = sum(np.sin(2 * np.pi * np.cumsum(f * k) / SR) / k for k in (1, 2, 3)); return lp(x, 3000) * env(len(t), 0.3, 0.6) * 0.5
def engine(d=2.2):
    t = t_(d); f = 38 + 70 * (1 - np.exp(-t * 1.6)) + 6 * np.sin(2 * np.pi * 0.8 * t); ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sign(np.sin(ph)) * 0.5 + np.sin(ph * 2) * 0.4 + lp(noise(d), 400) * 0.5; return lp(x, 1600) * env(len(t), 0.04, 0.5)
def skid(d=1.0): t = t_(d); return bp(noise(d), 1800, 3500) * (0.6 + 0.4 * np.sin(2 * np.pi * 13 * t)) * env(len(t), 0.03, 0.35) * 0.9
def punch(): t = t_(0.3); return lp(noise(0.3), 1200) * np.exp(-t * 35) + np.sin(2 * np.pi * np.cumsum(90 * (1 + 2 * np.exp(-t * 40))) / SR) * np.exp(-t * 14)
def scratch(d=0.5): t = t_(d); f = 700 + 600 * np.sin(2 * np.pi * 3.2 * t); return bp(noise(d), 500, 2500) * np.abs(np.sin(2 * np.pi * np.cumsum(f) / SR / 40)) * env(len(t), 0.01, 0.1) * 1.4
def spawn(d=1.2): t = t_(d); f = 400 * 2 ** (t / d * 2.5); return (np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5 + hp(noise(d), 4000) * 0.3) * env(len(t), 0.6, 0.3) * 0.7
def crash(d=1.2): t = t_(d); return boom(d) * 0.8 + hp(noise(d), 2500) * np.exp(-t * 4) * 0.6 + bp(noise(d), 300, 1200) * np.exp(-t * 9) * 0.6
def cuffs(): out = np.zeros(int(0.5 * SR)); [(put(out, hp(noise(0.02), 3000) * np.exp(-t_(0.02) * 200), k * 0.06), put(out, ting(4200, 0.08) * 0.3, k * 0.06)) for k in range(4)]; return out
def pop(): t = t_(0.08); return np.sin(2 * np.pi * 900 * t * np.exp(-t * 20)) * np.exp(-t * 50)
def wind(d=4.0): t = t_(d); return bp(noise(d), 200, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.3 * t + 1)) * env(len(t), 0.8, 1.0)
def crackle(d=1.2): t = t_(d); x = bp(noise(d), 800, 3500) * (rng.random(len(t)) > 0.985) * 3 + bp(noise(d), 300, 3000) * 0.2; return x * env(len(t), 0.02, 0.2)
def alarm(d=1.6): t = t_(d); return np.sign(np.sin(2 * np.pi * 440 * t)) * (np.sin(2 * np.pi * 2 * t) > 0) * 0.35 * env(len(t), 0.01, 0.05)
def slam(): t = t_(0.9); return boom(0.9) * 0.7 + bp(noise(0.9), 600, 4000) * np.exp(-t * 9) * 0.8 + sum(np.sin(2 * np.pi * f * t) for f in (310, 523, 811)) * np.exp(-t * 5) * 0.15
def slams(d=1.8):                                          # a cascade of shutters, floor by floor
    out = np.zeros(int((d + 1.0) * SR)); [put(out, slam(), k * d / 13, 0.8 - 0.03 * k) for k in range(14)]; return out
def lock(): t = t_(0.4); return lp(noise(0.4), 2000) * np.exp(-t * 30) + np.sin(2 * np.pi * 140 * t) * np.exp(-t * 25) * 0.6
def locks(): out = np.zeros(int(0.8 * SR)); [put(out, lock(), k * 0.09, 1 - 0.15 * k) for k in range(3)]; return out
def beep(f=1320, d=0.12): t = t_(d); return np.sign(np.sin(2 * np.pi * f * t)) * 0.3 * env(len(t), 0.005, 0.02)
def counter(d=1.4): out = np.zeros(int((d + 0.2) * SR)); [put(out, beep(1320 + 40 * (k % 3), 0.05), k * d / 14, 0.6) for k in range(14)]; return out
def glitch(d=0.7): t = t_(d); x = np.sign(np.sin(2 * np.pi * (180 + 900 * rng.random(len(t)) * (rng.random(len(t)) > 0.97)).cumsum() / SR)); return x * (np.sin(2 * np.pi * 23 * t) > 0) * 0.4 * env(len(t), 0.005, 0.1)
def creak(d=1.4): t = t_(d); f = 160 + 60 * np.sin(2 * np.pi * 0.7 * t) + 25 * np.sin(2 * np.pi * 9 * t); return bp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), 300, 2400) * env(len(t), 0.1, 0.3) * 0.5
def hum(d=4.0): t = t_(d); return (np.sin(2 * np.pi * 120 * t) + 0.3 * np.sin(2 * np.pi * 240 * t)) * 0.2 * env(len(t), 0.3, 0.3)
def gust(d=2.5): t = t_(d); return lp(noise(d), 500) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
def rumble(d=2.0): t = t_(d); return lp(noise(d), 120, 3) * 2.2 * env(len(t), 0.15, 0.8)
def spin(d=3.0):                         # a small metal top whirring on a table: a thin tone with a fast flutter that slows
    t = t_(d); f = 760 - 60 * t / max(d, 0.1); ph = 2 * np.pi * np.cumsum(f) / SR; fl = 0.6 + 0.4 * np.sin(2 * np.pi * (22 - 6 * t / max(d, 0.1)) * t)
    return (np.sin(ph) * 0.25 + bp(noise(d), 2500, 6000) * 0.08) * fl * env(len(t), 0.05, 0.6)
def tick(d=0.05): return hp(noise(0.03), 2500) * env(int(0.03 * SR), 0.001, 0.02) + np.sin(2 * np.pi * 2400 * t_(0.03)) * np.exp(-t_(0.03) * 120) * 0.4
def bell(d=3.0):                         # a big town bell: inharmonic partials (hum, prime, tierce, quint, nominal), slow decay
    t = t_(d); f0 = 196.0; out = np.zeros(len(t))
    for r, a_, k in [(0.5, 0.5, 0.7), (1.0, 0.8, 1.0), (1.2, 0.5, 1.4), (1.5, 0.35, 1.8), (2.0, 0.6, 2.2), (2.5, 0.25, 3.0), (3.0, 0.2, 3.6)]:
        out += a_ * np.sin(2 * np.pi * f0 * r * t) * np.exp(-t * k)
    return out * env(len(t), 0.003, 0.3) * 0.45
def squeak(d=0.35):                      # a rodent squeak: a fast rising-falling chirp with vibrato
    t = t_(d); f = 2200 + 900 * np.sin(np.pi * t / d) + 120 * np.sin(2 * np.pi * 38 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) ** 0.6 * 0.5
def thud(d=0.9):                         # a giant footstep: a low thump plus ground rumble
    t = t_(d); return (np.sin(2 * np.pi * (48 - 18 * t) * t) * np.exp(-t * 7) * 1.4 + lp(noise(d), 90, 3) * 1.6 * np.exp(-t * 4))
def sniff(d=0.6):                        # two quick sniffs: band-passed noise bursts
    out = np.zeros(int(d * SR))
    for k in range(2): put(out, bp(noise(0.16), 900, 3500) * env(int(0.16 * SR), 0.02, 0.1) * 0.9, k * 0.2)
    return out
def chew(d=2.0):                         # crunchy chewing: noise crunches at about 3 per second with a low jaw thump
    out = np.zeros(int(d * SR)); n = int(d * 3.2)
    for k in range(n):
        at = k / 3.2 + rng.uniform(-0.03, 0.03); put(out, bp(noise(0.12), 1500, 6000) * env(int(0.12 * SR), 0.005, 0.08) * 0.7, at)
        put(out, np.sin(2 * np.pi * 110 * t_(0.08)) * np.exp(-t_(0.08) * 40) * 0.4, at)
    return out
def doorknock(d=0.6):                    # one heavy knuckle knock on a wooden door: a low body thump plus a short wood click
    t = t_(d); body = np.sin(2 * np.pi * (95 - 25 * t) * t) * np.exp(-t * 22) * 1.2
    click = bp(noise(d), 700, 3200) * np.exp(-t * 70) * 0.9; ring = np.sin(2 * np.pi * 210 * t) * np.exp(-t * 30) * 0.35
    return body + click + ring
def buzz(d=1.8):                         # a dying bulb: mains hum that stutters with dropouts and little clicks
    t = t_(d); x = (np.sin(2 * np.pi * 120 * t) + 0.5 * np.sign(np.sin(2 * np.pi * 240 * t)) * 0.3) * 0.3
    gate = np.repeat((rng.random(int(d * 40) + 1) > 0.35).astype(float), int(SR / 40) + 1)[:len(t)]
    clicks = bp(noise(d), 1500, 6000) * (rng.random(len(t)) > 0.9993) * 4
    return (x * gate + clicks) * env(len(t), 0.01, 0.05)
def scrape(d=2.0):                       # knuckles dragging on asphalt: rough band noise with a slow wobble
    t = t_(d); return bp(noise(d), 250, 2200) * (0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 0.9 * t))) * env(len(t), 0.2, 0.4) * 0.6
def powerdown(d=1.6):                    # the town's power failing: a falling hum and a thunk
    t = t_(d); f = 120 * np.exp(-t * 1.4) + 25; x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.01, 0.4) * 0.6
    x[:int(0.25 * SR)] += lp(noise(0.25), 200) * np.exp(-t_(0.25) * 12) * 1.5; return x
def trumpet(d=1.6):                      # an elephant trumpet: a brassy, buzzy tone that leaps up, wavers and falls, with breath noise
    t = t_(d); f = 330 + 420 * np.clip(t / 0.18, 0, 1) - 260 * np.clip((t - 0.9) / (d - 0.9), 0, 1) + 25 * np.sin(2 * np.pi * 9 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR; x = sum(np.sin(ph * k) / k ** 0.7 for k in range(1, 14))
    x = np.tanh(x * 1.6) * 0.5 + bp(noise(d), 1200, 4000) * 0.12
    return x * env(len(t), 0.03, 0.35)
def cheer(d=2.0):                        # a small crowd cheering: many voices rising, with clapping
    out = np.zeros(int(d * SR))
    for k in range(16):
        f0 = 180 + rng.random() * 220; dd = d * rng.uniform(0.6, 0.95)
        put(out, voiceish(f0, dd, [(750, 220, 1), (1250, 300, 0.6), (2600, 400, 0.2)], 6 + rng.random() * 3) * 0.3, rng.random() * 0.25)
    for k in range(int(d * 14)): put(out, bp(noise(0.03), 1200, 5000) * np.exp(-t_(0.03) * 90) * 0.5, rng.random() * (d - 0.05))
    return out * env(len(out), 0.08, 0.5)
def pour(d=2.0):                         # lots of peanuts rattling and pattering down: tiny dry clicks that thicken then thin out
    out = np.zeros(int(d * SR)); n = int(d * 70)
    for k in range(n):
        at = d * (rng.random() ** 0.8); put(out, bp(noise(0.012), 2000, 7000) * np.exp(-t_(0.012) * 300) * rng.uniform(0.3, 0.9), at)
    return out * env(len(out), 0.05, 0.4)
def thunder(d=3.0):                      # a lightning crack (bright noise burst) rolling into a long low rumble
    t = t_(d); crack = hp(noise(d), 1500) * np.exp(-t * 18) * 1.2
    roll = lp(noise(d), 180, 3) * 3.0 * (0.6 + 0.4 * np.sin(2 * np.pi * 1.7 * t + 1)) * env(len(t), 0.05, 1.2)
    return (crack + roll) * env(len(t), 0.002, 0.6)
def rain(d=6.0):                         # steady rain: soft band noise with fine random drops
    t = t_(d); x = bp(noise(d), 600, 6000) * 0.35 + bp(noise(d), 2000, 8000) * (rng.random(len(t)) > 0.996) * 1.5
    return x * env(len(t), 0.6, 0.8)
def inflate(d=2.6):                      # a big balloon pumped up: pump chuffs over a rising rubbery stretch tone
    t = t_(d); f = 90 + 260 * (t / d) ** 1.3 + 8 * np.sin(2 * np.pi * 7 * t)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.35 + np.sin(4 * np.pi * np.cumsum(f) / SR) * 0.12
    chuff = bp(noise(d), 400, 2500) * (np.sin(2 * np.pi * 5.0 * t) > 0.6) * 0.5
    return (lp(tone, 1800) + chuff) * env(len(t), 0.1, 0.3)
def chomp(d=1.0):                        # a colossal jaw snapping shut: teeth clack over a deep body thump
    t = t_(d); clack = bp(noise(d), 1500, 5000) * np.exp(-t * 60) * 1.4
    body = np.sin(2 * np.pi * np.cumsum(60 * (1 + np.exp(-t * 20))) / SR) * np.exp(-t * 5) * 1.2
    return clack + body + lp(noise(d), 300) * np.exp(-t * 7) * 0.6
def scream(d=1.6):                       # a crowd screaming: high voices sliding up, with breath
    out = np.zeros(int(d * SR))
    for k in range(12):
        f0 = 380 + rng.random() * 360; dd = d * rng.uniform(0.6, 0.95)
        put(out, voiceish(f0, dd, [(900, 250, 1), (1600, 350, 0.7), (3000, 500, 0.3)], 7 + rng.random() * 4) * 0.28, rng.random() * 0.15)
    return out * env(len(out), 0.04, 0.5)
SFX = dict(whoosh=whoosh, boing=boing, knock=knock, ting=ting, gulp=gulp, tada=tada, sting=sting, fuse=fuse, volley=volley, boom=boom,
           charge=charge, scramble=scramble, sneeze=sneeze, drums=drums, march=march_steps, pop=pop,
           siren=siren, engine=engine, skid=skid, punch=punch, scratch=scratch, spawn=spawn, crash=crash, cuffs=cuffs,
           wind=wind, crackle=crackle, alarm=alarm, slam=slam, slams=slams, lock=locks, beep=beep, counter=counter, glitch=glitch, creak=creak, hum=hum, gust=gust, rumble=rumble, spin=spin, tick=tick, bell=bell, squeak=squeak, thud=thud, sniff=sniff, chew=chew, doorknock=doorknock, buzz=buzz, scrape=scrape, powerdown=powerdown, trumpet=trumpet, cheer=cheer, pour=pour,
           thunder=thunder, rain=rain, inflate=inflate, chomp=chomp, scream=scream)

M = S.get('music', {})
if M.get('segments'):                                                    # several cues: [{style, bpm, from, to, gain}] (seconds), short fades
    music = np.zeros(N)
    for sg in M['segments']:
        a, b = sg.get('from', 0.0), min(N / SR, sg.get('to', N / SR))
        if sg.get('file'):                                               # a music track you supplied: {file, offset (s into the track)}
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(sg.get('offset', 0.0)), '-t', str(b - a), '-i', os.path.join(EP, sg['file']),
                                  '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
            x = np.frombuffer(raw, np.float32).astype(np.float64)[:int((b - a) * SR)]
        else: x = MUSIC[sg['style']](b - a + 0.1, sg.get('bpm', 110))[:int((b - a) * SR)]
        x = x * env(len(x), sg.get('fadeIn', 0.02), sg.get('fadeOut', 0.08)) * sg.get('gain', 1.0); put(music, x, a)
else:
    music = MUSIC[M.get('style', 'march')](N / SR + 1, M.get('bpm', 104))[:N]
sfx = np.zeros(N)
for i, sc in enumerate(S['scenes']):
    st, wi = starts[i]
    for c in sc.get('sfx', []):
        at = st + c['at'] if isinstance(c['at'], (int, float)) else WORDS[cue_index(c['at'], wi)]['start'] - 0.04
        put(sfx, SFX[c['type']](*([c['dur']] if 'dur' in c else [])), at, c.get('gain', 1.0))
    if sc.get('transition') in ('whip', 'zoom') and i + 1 < len(starts): put(sfx, whoosh(0.32), starts[i + 1][0] - 0.16, 0.8)
# levels: music ~-20 dB under the voice (ducked while speaking), SFX ~-12 dB
def grms(x):
    b, h = int(0.4 * SR), int(0.1 * SR); e = np.array([np.mean(x[i:i + b] ** 2) for i in range(0, max(1, len(x) - b), h)])
    e = e[e > 1e-7]; e = e[e > np.mean(e) * 0.1] if len(e) else e; return float(np.sqrt(np.mean(e))) if len(e) else 1e-9
rv = grms(VO)
level = S.get('music', {}).get('level_db', -20)
music *= 10 ** ((level + 2.5) / 20) * rv / grms(music)                     # about -17.5 dB in the gaps ...
ve = lp(np.abs(VO), 6, 3); ve = np.clip(ve / max(1e-9, np.percentile(ve, 95)), 0, 1)
music *= 1 - 0.37 * ve                                                     # ... about -20 dB under speech
sfx *= 10 ** (-12 / 20) * rv / max(1e-9, grms(sfx)); sfx = np.clip(sfx, -0.95 * np.abs(VO).max(), 0.95 * np.abs(VO).max())
mix = VO + music + sfx
def write(p, x):
    with wave.open(p, 'wb') as w: w.setnchannels(1); w.setsampwidth(4); w.setframerate(SR); w.writeframes((np.clip(x, -1.99, 1.99) / 2 * 2147483647).astype('<i4').tobytes())
os.makedirs(os.path.join(EP, 'audio'), exist_ok=True)
for n, x in [('music', music), ('sfx', sfx), ('mix', mix)]: write(os.path.join(EP, 'audio', n + '.wav'), x)
db = lambda v: 20 * np.log10(max(v, 1e-12))
print('music %.1f dB vs voice (gated), sfx %.1f dB vs voice' % (db(grms(music)) - db(rv), db(grms(sfx)) - db(rv)))
