"""Master the mix to about -14 LUFS (true peak <= -1.5 dBTP), encode final.mp4 (H.264 1080x1920 at script.json "fps", default 60, + AAC) from the
rendered frames, and save thumbnail.png (the frame at script.json "thumbnail_cue", or the middle of the video).
Run: $SHORTS_PY tools/finish.py episodes/<name>"""
import json, os, re, subprocess, sys
EP = sys.argv[1]; W = os.path.join(EP, 'work'); A = os.path.join(EP, 'audio')
S = json.load(open(os.path.join(EP, 'script.json'))); FPS = int(S.get('fps', 60)); WJ = json.load(open(os.path.join(W, 'words.json')))
run = lambda *a: subprocess.run(list(a), capture_output=True, text=True, check=True)
# two-pass loudnorm
m = run('ffmpeg', '-hide_banner', '-i', os.path.join(A, 'mix.wav'), '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-').stderr
j = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
af = ('loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:'
      'measured_thresh={input_thresh}:offset={target_offset},aresample=48000').format(**j)
run('ffmpeg', '-y', '-hide_banner', '-i', os.path.join(A, 'mix.wav'), '-af', af, '-ar', '48000', '-ac', '2', os.path.join(A, 'master.wav'))
# loudnorm can land short of the target (it falls back when the true-peak limit binds): measure, fix the gain, limit
def meas(path):
    r = run('ffmpeg', '-hide_banner', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-').stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
I0 = meas(os.path.join(A, 'master.wav'))
if abs(I0 + 14) > 0.4:
    run('ffmpeg', '-y', '-hide_banner', '-i', os.path.join(A, 'master.wav'), '-af', 'volume=%.2fdB,alimiter=limit=0.84:level=false' % (-14 - I0), '-ar', '48000', os.path.join(A, 'master2.wav'))
    os.replace(os.path.join(A, 'master2.wav'), os.path.join(A, 'master.wav'))
out = os.path.join(EP, 'final.mp4')
# SEGMENTS=<concat list> encodes from pre-encoded chunk videos instead of work/frames (when disk is too tight to hold every composited frame)
SEG = os.environ.get('SEGMENTS')
vin = ['-f', 'concat', '-safe', '0', '-i', SEG] if SEG else ['-framerate', str(FPS), '-i', os.path.join(W, 'frames', 'f%05d.jpg')]
run('ffmpeg', '-y', '-hide_banner', *vin, '-i', os.path.join(A, 'master.wav'),
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', '-r', str(FPS),
    '-vf', 'scale=1080:1920:flags=lanczos', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out)
# thumbnail
cue = S.get('thumbnail_cue'); t = WJ['duration'] / 2
if isinstance(cue, (int, float)): t = float(cue)
elif cue:
    for w in WJ['words']:
        if re.sub(r'[^a-z0-9]', '', w['word'].lower()) == re.sub(r'[^a-z0-9]', '', cue.lower()): t = w['start'] + 0.4; break
if SEG:
    f = round(t * FPS); run('ffmpeg', '-y', '-hide_banner', '-ss', '%.3f' % t, '-i', out, '-frames:v', '1', os.path.join(EP, 'thumbnail.png'))
else:
    f = min(len(os.listdir(os.path.join(W, 'frames'))) - 1, round(t * FPS))
    run('ffmpeg', '-y', '-hide_banner', '-i', os.path.join(W, 'frames', 'f%05d.jpg' % f), os.path.join(EP, 'thumbnail.png'))
r = run('ffmpeg', '-hide_banner', '-i', out, '-af', 'ebur128=peak=true', '-f', 'null', '-').stderr
print('final.mp4 %.1f MB' % (os.path.getsize(out) / 1e6), '| thumbnail frame', f)
print('\n'.join(l.strip() for l in r[r.rindex('Summary:'):].splitlines() if re.search(r'I:|Peak:', l)))
