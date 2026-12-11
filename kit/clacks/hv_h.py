"""Shared helpers for horizontal 1280x720 clips: cairo text, ffmpeg pipe, numpy audio mastering."""
import numpy as np, cairo, subprocess, math, wave
W, H, FPS, SR = 1280, 720, 30, 48000
FF = '/usr/local/bin/ffmpeg'

def ease(u):
    u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)

def lerp(a, b, u): return a + (b - a) * u

def text(c, s, x, y, size, rgba, font="Fira Sans", weight=1, align='c', stroke=None, maxw=1180):
    c.select_font_face(font, 0, weight); c.set_font_size(size); e = c.text_extents(s)
    if e.width > maxw:
        size *= maxw / e.width; c.set_font_size(size); e = c.text_extents(s)
    if align == 'c': x0 = x - e.width / 2 - e.x_bearing
    elif align == 'r': x0 = x - e.width - e.x_bearing
    else: x0 = x
    c.move_to(x0, y)
    if stroke is not None:
        c.text_path(s); c.set_source_rgba(*stroke); c.set_line_width(max(4, size * 0.14)); c.set_line_join(1)
        c.stroke_preserve(); c.set_source_rgba(*rgba); c.fill()
    else:
        c.set_source_rgba(*rgba); c.show_text(s); c.new_path()
    return e.width

def rrect(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def popup_alpha(T, t0, t1, fin=0.25, fout=0.35):
    if T < t0 or T > t1: return 0.0
    return min(ease((T - t0) / fin), 1 - ease((T - (t1 - fout)) / fout))

class Video:
    def __init__(self, path, nf):
        self.nf = nf
        self.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); self.c = cairo.Context(self.surf)
        self.p = subprocess.Popen([FF, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}',
                                   '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16',
                                   '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    def fade(self, f):
        T = f / FPS; dur = self.nf / FPS
        a = 1 - min(ease(T / 0.5), ease((dur - T) / 1.0) if dur - T < 1.0 else 1.0)
        if T < 0.5: a = 1 - T / 0.5
        elif dur - T < 1.0: a = 1 - max(dur - T - 1 / FPS, 0) / 1.0
        else: a = 0
        if a > 0:
            self.c.set_source_rgba(0, 0, 0, min(a, 1)); self.c.paint()
    def push(self, f):
        self.fade(f); self.surf.flush(); self.p.stdin.write(self.surf.get_data())
    def close(self):
        self.p.stdin.close(); self.p.wait()

def still(surf, path): surf.write_to_png(path)

class Audio:
    def __init__(self, dur):
        self.dur = dur; self.n = int(round(dur * SR)); self.L = np.zeros(self.n); self.R = np.zeros(self.n)
    def add(self, sig, t, a=1.0, pan=0.0):
        i = int(t * SR)
        if i >= self.n or i + len(sig) <= 0: return
        s = sig
        if i < 0: s = s[-i:]; i = 0
        j = min(self.n, i + len(s)); s = s[:j - i] * a
        gl = math.cos((pan + 1) * math.pi / 4) * 1.414; gr = math.sin((pan + 1) * math.pi / 4) * 1.414
        self.L[i:j] += s * gl; self.R[i:j] += s * gr
    def master(self, path, target_db=-18.0):
        x = np.stack([self.L, self.R], 1)
        rms = np.sqrt(np.mean(x ** 2)) + 1e-12
        x *= 10 ** (target_db / 20) / rms
        # soft limiter above 0.6
        thr = 0.6; a = np.abs(x); over = a > thr
        x[over] = np.sign(x[over]) * (thr + (0.89 - thr) * np.tanh((a[over] - thr) / (0.89 - thr)))
        n = len(x); t = np.arange(n) / SR
        g = np.minimum(1, t / 0.5) * np.minimum(1, np.maximum(0, (self.dur - t) / 1.0))
        x *= g[:, None]
        pk = np.max(np.abs(x))
        if pk > 0.89: x *= 0.89 / pk
        d = (x * 32767).astype(np.int16)
        with wave.open(path, 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())

def env_t(dur): return np.arange(int(dur * SR)) / SR

def bell(f, dur=1.2, dec=0.5, ratio=3.5, idx=1.2):
    t = env_t(dur); m = idx * np.exp(-t / (dec * 0.5)) * np.sin(2 * np.pi * f * ratio * t)
    return np.sin(2 * np.pi * f * t + m) * np.exp(-t / dec) * np.minimum(1, t / 0.004)

def pluck(f, dur=0.6, dec=0.18):
    t = env_t(dur)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) * np.exp(-t / (dec * 0.4)) + 0.12 * np.sin(6 * np.pi * f * t) * np.exp(-t / (dec * 0.25))
    return s * np.exp(-t / dec) * np.minimum(1, t / 0.003)

def thump(f=55, dur=0.5, dec=0.15):
    t = env_t(dur); ph = 2 * np.pi * np.cumsum(f * (1 + 1.5 * np.exp(-t / 0.03))) / SR
    return np.sin(ph) * np.exp(-t / dec) * np.minimum(1, t / 0.002)

def pad(freqs, dur, amp=1.0, att=1.5, rel=1.5):
    t = env_t(dur); s = np.zeros_like(t)
    for k, f in enumerate(freqs):
        s += np.sin(2 * np.pi * f * t + k) + 0.3 * np.sin(2 * np.pi * f * 2.003 * t) + 0.15 * np.sin(2 * np.pi * f * 0.5 * t)
    s /= max(1, len(freqs))
    e = np.minimum(1, t / att) * np.minimum(1, np.maximum(0, (dur - t) / rel))
    return s * e * amp

def nfreq(midi): return 440.0 * 2 ** ((midi - 69) / 12)
