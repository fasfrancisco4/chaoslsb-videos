import cairo, numpy as np, subprocess, math, json, os, wave, sys
W, H, FPS, SR = 1280, 720, 30, 48000
B = '/home/claude/work/best'
ORDER = [('press', 'THE PRESS TEST'), ('absorb', 'BIGGER EATS SMALLER'), ('ring', 'THE RING THAT FILLS ITSELF'),
         ('ant', "LANGTON'S ANT"), ('magnet', 'THE MAGNETIC PENDULUM FRACTAL'), ('fliprace', 'THE DOUBLE PENDULUM FLIP RACE'),
         ('marblerace', 'THE MARBLE GRAND PRIX'), ('blackhole', 'BLACK HOLES ON REWIND'), ('pendulumwave', 'THE PENDULUM WAVE'),
         ('brachi', 'THE FASTEST SLIDE'), ('clacks', 'THE π CLACKS'), ('dominoes', 'THE GROWING DOMINOES')]
ACC = [(1.0, .62, .30), (.40, .85, .80), (.75, .55, 1.0), (.55, .90, .45), (1.0, .45, .55), (.45, .70, 1.0)]


def ss(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)


def txt(c, s, y, size, face, col, a, weight=1):
    c.select_font_face(face, 0, weight); c.set_font_size(size)
    e = c.text_extents(s); c.move_to(W / 2 - e.width / 2 - e.x_bearing, y)
    c.set_source_rgba(*col, a); c.show_text(s); c.new_path()


def card_frames(dur, draw):
    n = int(round(dur * FPS)); out = []
    for f in range(n):
        t = f / FPS
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
        g = cairo.RadialGradient(W / 2, H / 2, 50, W / 2, H / 2, 800)
        g.add_color_stop_rgb(0, .07, .08, .14); g.add_color_stop_rgb(1, .02, .02, .05)
        c.set_source(g); c.paint()
        fade = ss(t / 0.5) * ss((dur - t) / 0.5)
        draw(c, t, fade)
        s.flush(); out.append(bytes(s.get_data()))
    return out


def write_video(frames, path):
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    for fr in frames: p.stdin.write(fr)
    p.stdin.close(); p.wait()


def chime(dur, notes, seed):
    n = int(round(dur * SR)); t = np.arange(n) / SR; out = np.zeros((n, 2))
    # soft pad
    base = notes[0] / 2
    pad = sum(np.sin(2 * np.pi * base * m * t + k) / (k + 1) for k, m in enumerate([1, 1.5, 2, 3]))
    env = np.minimum(1, t / 0.6) * np.minimum(1, (dur - t) / 0.6)
    out += (0.07 * pad * env)[:, None]
    for i, (f0, t0) in enumerate(notes_times(notes)):
        m = t >= t0; tt = t[m] - t0
        tone = (np.sin(2 * np.pi * f0 * tt) + 0.3 * np.sin(2 * np.pi * 2 * f0 * tt) + 0.12 * np.sin(2 * np.pi * 3.01 * f0 * tt)) * np.exp(-tt * 2.2) * np.minimum(1, tt / 0.01)
        pan = 0.35 + 0.3 * (i % 2)
        out[m, 0] += 0.28 * tone * (1 - pan); out[m, 1] += 0.28 * tone * pan
    # simple reverb
    for d, g in [(0.071, .35), (0.113, .28), (0.173, .2), (0.241, .14)]:
        k = int(d * SR); out[k:, 0] += g * out[:-k, 1]; out[k:, 1] += g * out[:-k, 0]
    out *= np.minimum(1, (dur - t) / 0.4)[:, None]
    return out


def notes_times(notes):
    return [(f, 0.25 + 0.42 * i) for i, f in enumerate(notes)]


def write_wav(a, path):
    a = np.clip(a, -1, 1); d = (a * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())


def read_wav(path):
    with wave.open(path) as w:
        d = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2) / 32767.0
    return d


os.makedirs(f'{B}/cards', exist_ok=True)
SCALE = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25, 783.99, 880.0]
segs = []; audio = []
# title 5 s
def draw_title(c, t, a):
    txt(c, 'BEST OF', 250, 40, 'Fira Sans', (.8, .85, 1), a * ss((t - .2) / .6), 1)
    txt(c, 'THE CHAOS LAB', 350, 104, 'Anton', (1, 1, 1), a * ss((t - .4) / .6))
    txt(c, '12 physics experiments · re-rendered & extended', 430, 30, 'Fira Sans Light', (.75, .8, .9), a * ss((t - .9) / .6))
    c.set_source_rgba(1, .62, .3, a * ss((t - .6) / .8)); c.set_line_width(4)
    w = 260 * ss((t - .6) / .8); c.move_to(W / 2 - w, 385); c.line_to(W / 2 + w, 385); c.stroke()
if not os.path.exists(f'{B}/cards/title.mp4'):
    write_video(card_frames(5.0, draw_title), f'{B}/cards/title.mp4')
segs.append(f'{B}/cards/title.mp4'); audio.append(chime(5.0, [SCALE[2], SCALE[4], SCALE[5], SCALE[7]], 0))
chapters = [(0.0, 'Intro')]; T = 5.0
for i, (slug, name) in enumerate(ORDER):
    num = 12 - i; col = ACC[i % len(ACC)]
    def draw(c, t, a, num=num, name=name, col=col):
        txt(c, f'#{num}', 330, 150, 'Anton', col, a * ss((t - .1) / .5))
        txt(c, name, 420, 46, 'Fira Sans', (1, 1, 1), a * ss((t - .35) / .5), 1)
        txt(c, 'BEST OF THE CHAOS LAB', 640, 20, 'Fira Sans', (.6, .65, .75), a * 0.8, 0)
    p = f'{B}/cards/card{num:02d}.mp4'
    if not os.path.exists(p): write_video(card_frames(3.0, draw), p)
    segs.append(p); audio.append(chime(3.0, [SCALE[(num + 1) % 6], SCALE[(num + 1) % 6 + 2], SCALE[(num + 1) % 6 + 4]], num))
    chapters.append((T, f'#{num} {__import__("string").capwords(name.lower()).replace("Π", "π")}')); T += 3.0
    segs.append(f'{B}/{slug}/clip.mp4'); a = read_wav(f'{B}/{slug}/clip.wav')
    nv = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f'{B}/{slug}/clip.mp4']))
    ns = int(round(nv * SR)); a = a[:ns] if len(a) >= ns else np.vstack([a, np.zeros((ns - len(a), 2))])
    audio.append(a); T += nv
A = np.vstack(audio); pk = np.abs(A).max(); A *= min(1.0, 0.89 / pk)
write_wav(A, f'{B}/all.wav')
open(f'{B}/list.txt', 'w').write(''.join(f"file '{s}'\n" for s in segs))
json.dump(chapters, open(f'{B}/chapters.json', 'w'))
print(T, len(A) / SR)
for t, n in chapters: print(f'{int(t // 60):02d}:{int(t % 60):02d} {n}')
