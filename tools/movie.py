"""movie.py N [--shots F,F,...]: replace the burned-in Japanese subtitles / credits of movie N (2 = opening narration, 3 = ending).

Text: work/translation/en/movie_N.txt.  The old strokes are found automatically, their soft shadow is divided out (model fitted from
the frames on either side of each cut), the strokes are inpainted, then English is drawn with the same kind of shadow.
The result is encoded as MPEG-2 with I pictures exactly where the original has them and muxed into the original program stream:
same file size, same packets, audio untouched, every GOP at its original position (zero stuffing, as the original does).
Output: work/build/movie/N.pss.  --shots writes the given frames to work/build/movie/N_shots.png instead."""
import os, re, struct, subprocess, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import armo, pss
W, H = 640, 448; R = armo.ROOT; MV = R + '/work/build/movie/'; Y0, Y1 = 328, 440; FD = 'C:/Windows/Fonts/'; RATE = {'2': 3000, '3': 3000}; FPS = '30000/1001'
CURVE = np.array([0.0, 0.04, 0.07, 0.12, 0.16, 0.21, 0.27, 0.32, 0.38, 0.41, 0.46, 0.5, 0.54, 0.56, 0.58, 0.61, 0.62, 0.65, 0.68, 0.7, 0.71, 0.73, 0.74]); EL = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
def script(n):
    subs, pages = [], []
    for l in open(f'{R}/work/translation/en/movie_{n}.txt', encoding='utf-8').read().splitlines():
        if not l or l[0] == '#': continue
        if m := re.match(r'page (\d+)-(\d+)$', l): pages.append([int(m[1]), int(m[2]), []])
        elif m := re.match(r'(\^?)(\d+),(\d+),(\d+) (.*)', l): pages[-1][2].append((bool(m[1]), int(m[2]), int(m[3]), int(m[4]), m[5]))
        elif m := re.match(r'(\d+)-(\d+)(?: fade (\d+)-(\d+))?( wide)? (.*)', l): subs.append([int(m[1]), int(m[4] or m[2]), m[6].split(' / '), int(m[3]) if m[3] else None, bool(m[5])])   # wide: also refill the surroundings of the strokes; fade A-B: opaque at A, gone at B
        else: raise SystemExit('bad line: ' + l)
    return subs, pages
def frames(n, a=0, b=None):
    vf = [] if b is None else ['-vf', f"select='between(n\\,{a}\\,{b})'"]
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f'{R}/work/source/movie/{n}.pss', *vf, '-pix_fmt', 'yuv420p', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, bufsize=1 << 24)
    s = W * H * 3 // 2
    while len(d := p.stdout.read(s)) == s: yield np.frombuffer(d, np.uint8).copy()
def planes(f): q = W * H // 4; return f[:W * H].reshape(H, W), f[W * H:W * H + q].reshape(H // 2, W // 2), f[W * H + q:].reshape(H // 2, W // 2)
def shade(m):
    """darkness (0..1) of the soft shadow around strokes m (0/1)"""
    g = cv2.GaussianBlur(cv2.dilate(m.astype(np.uint8), EL).astype(np.float32), (0, 0), 6); return np.interp(g, np.linspace(0, .92, len(CURVE)), CURVE).astype(np.float32)
def strokes(y): return cv2.morphologyEx(y, cv2.MORPH_TOPHAT, np.ones((7, 7), np.uint8)) > 60
def draw(items, w, h):
    """items: (centre?, x, baseline, size, text, font, stretch) -> coverage 0..1"""
    c = np.zeros((h, w), np.float32); z = 6
    for mid, x, y, s, t, f, k in items:
        F = ImageFont.truetype(FD + f, s * z); n = F.getlength(t); im = Image.new('L', (int(n) + 4 * z, (s * 2) * z)); ImageDraw.Draw(im).text((2 * z, int(s * 1.4) * z), t, 255, F, anchor='ls')
        im = im.resize((max(1, round(im.width / z * k)), s * 2), Image.LANCZOS); a = np.asarray(im, np.float32) / 255; X = round(x - a.shape[1] / 2) if mid else x - 2; T = y - int(s * 1.4); assert X >= 20 and X + a.shape[1] <= w - 10, (t, X, a.shape)
        yy = slice(max(T, 0), min(T + a.shape[0], h)); c[yy, X:X + a.shape[1]] = np.maximum(c[yy, X:X + a.shape[1]], a[yy.start - T:yy.stop - T])
    return c
class Sub:
    def __init__(s, a, b, lines, fade, wide): s.wide = wide; s.a, s.b, s.lines, s.fade, s.keep, s.out = a, b, lines, fade, [], []; s.last = fade or b
    def ready(s):
        y = np.stack(s.keep).astype(float); k = np.stack([strokes(q) for q in s.keep]); lo = y.min(0); m = (k.mean(0) > .5) & (np.median(y, 0) > 150) & (lo > 120)
        for o in s.out:                                                           # scenery that is just as bright without the subtitle
            m &= ~((o > 120) & (abs(o - np.median(y, 0)) < 14))
        m[:13] = 0; m[104:] = 0; m[:, :44] = 0; m[:, 598:] = 0; n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
        ok = (st[:, 2] <= 60) & (st[:, 3] <= 26) & (st[:, 4] >= 6); ok[0] = False; m = ok[lab]
        r = np.flatnonzero(m[:, 60:580].sum(1) > 6); band = np.zeros_like(m); c = np.flatnonzero(m.any(0)); band[max(r[0] - 4, 0):r[-1] + 5, max(c[0] - 16, 0):c[-1] + 50] = 1
        still = (lo > 150) & (k.mean(0) > .1)                                     # bright in every frame while the scenery moves
        for o in s.out: still &= abs(o - np.median(y, 0)) > 14
        L = ((k.mean(0) > .4) & (np.median(y, 0) > 105) | still) & band; n, lab, st, _ = cv2.connectedComponentsWithStats(L.astype(np.uint8), connectivity=8)
        for _ in range(4):                                                        # faint ends of strokes and marks next to the sure ones
            near = cv2.dilate(m.astype(np.uint8), np.ones((9, 49), np.uint8)) > 0
            ok = np.bincount(lab.ravel(), near.ravel(), n) > .5 * st[:, 4]; ok[0] = False; m |= (ok & (st[:, 2] <= 60) & (st[:, 3] <= 30))[lab]
        rows = np.flatnonzero(m[:, 60:580].sum(1) > 6); s.m = m; s.d = 1 / (1 - shade(m)); s.hole = cv2.dilate(m.astype(np.uint8), np.ones((15, 27) if s.wide else (5, 5), np.uint8)); s.core = cv2.erode(m.astype(np.uint8), np.ones((2, 2), np.uint8)) > 0
        s.ring = (cv2.dilate(m.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) & (s.hole == 0); y = [q.astype(float) for q in s.keep]; s.full = np.median([q[s.core].mean() for q in y]); s.con = np.median([q[s.core].mean() - q[s.ring].mean() for q in y])
        mid = (rows[0] + rows[-1]) / 2; n = len(s.lines); P = 23; base = round(mid - P * n / 2 + 18); base = min(base, 100 - P * (n - 1)); s.c = draw([(True, 320, base + i * P, 20, t, 'seguisb.ttf', 1) for i, t in enumerate(s.lines)], W, Y1 - Y0)
        s.sh = shade(s.c > .5)
    def alpha(s, t): return 1. if s.fade is None or t <= s.fade else (s.b - t) / (s.b - s.fade)
    def apply(s, f, t):
        A = s.alpha(t)
        if A <= 0: return
        Y, U, V = planes(f); y = Y[Y0:Y1]; d = 1 / (1 - (1 - 1 / s.d) * A); up = np.clip((y - 16.) * d + 16, 0, 255); sh = s.sh * A; c = s.c * A
        k = s.hole.copy(); dark = np.flatnonzero((np.median(y, 1) < 20)); edge = dark[0] if len(dark) and (np.median(y[dark[0]:], 1) < 24).all() else None
        src = up.astype(np.uint8)
        if edge is not None: src = src[:edge]; k = k[:edge]                          # letterbox: the picture ends here, below it is plain black
        r = cv2.inpaint(src, k, 4, cv2.INPAINT_TELEA) if len(src) else src
        o = np.full(y.shape, 16, np.float32); o[:len(r)] = r; o = 16 + (o - 16) * (1 - sh); Y[Y0:Y1] = np.clip(o * (1 - c) + 235 * c, 16, 235).round()
        d2, h2, s2, c2 = (cv2.resize(q.astype(np.float32), (W // 2, (Y1 - Y0) // 2), interpolation=cv2.INTER_AREA) for q in (d, s.hole, sh, c)); h2 = (h2 > .2).astype(np.uint8); e2 = None if edge is None else (edge + 1) // 2
        for C in (U, V):
            q = C[Y0 // 2:Y1 // 2]; u = np.clip((q - 128.) * np.minimum(d2, 2.5) + 128, 0, 255).astype(np.uint8); a = cv2.inpaint(u[:e2], h2[:e2], 3, cv2.INPAINT_TELEA) if e2 != 0 else u[:0]
            o = np.full(q.shape, 128, np.float32); o[:len(a)] = a; C[Y0 // 2:Y1 // 2] = (128 + (o - 128) * (1 - s2) * (1 - c2)).round()
class Page:
    def __init__(s, a, b, items): s.a, s.b = a, b; s.c = draw([(m, x, y, z, t, 'arial.ttf' if z > 19 else 'arial.ttf', 1.08) for m, x, y, z, t in items], W, H); s.y = None
def pages(P, t, f):
    Y, U, V = planes(f); o = np.zeros((H, W), np.float32); src = Y.astype(np.float32) - 16; keep = np.zeros((H, W), bool)
    for p in P:
        a = np.clip(src[p.uniq].mean() / (p.y[p.uniq].mean() - 16.), 0, 1); a = 0 if a < .015 else a; o = np.maximum(o, 219 * a * p.c); keep |= p.rule
    o[keep] = np.maximum(o[keep], src[keep]); Y[:] = np.clip(o + 16, 16, 235).round(); U[:] = 128; V[:] = 128
def prepare(n):
    S, P = script(n); S = [Sub(*x) for x in S]; P = [Page(*x) for x in P]; want = {}
    for s in S:
        for q in np.linspace(s.a + (s.last - s.a) * .03, s.a + (s.last - s.a) * .97, 11).astype(int): want.setdefault(int(q), []).append(s)
        for q in (s.a - 1, s.b + 1):
            if not any(x.a <= q <= x.b for x in S): want.setdefault(q, []).append((s,))
    for i, p in enumerate(P):          # a frame with this page alone: past the cross-fade from the page before, before the one to the next
        lo = P[i - 1].b if i and P[i - 1].b >= p.a else p.a + 14; hi = P[i + 1].a if i + 1 < len(P) and P[i + 1].a <= p.b else p.b - 14; p.mid = (lo + hi) // 2; want.setdefault(p.mid, []).append(p)
    for t, f in enumerate(frames(n)):
        for s in want.get(t, ()):
            if isinstance(s, tuple): s[0].out.append(planes(f)[0][Y0:Y1].astype(float))
            elif isinstance(s, Page): s.y = planes(f)[0].copy()
            else: s.keep.append(planes(f)[0][Y0:Y1].copy())
    for s in S: s.ready()
    for i, p in enumerate(P):
        b = p.y > 150; p.rule = np.zeros((H, W), bool)
        for y in np.flatnonzero(b.sum(1) > 420): p.rule[y - 1:y + 2, 40:620] = True
        near = [q for q in P[max(i - 1, 0):i + 2] if q is not p]; p.b0 = b & ~p.rule
        z = np.zeros((H, W), np.uint8)
        for q in near: z |= (q.y > 60).astype(np.uint8)
        p.uniq = p.b0 & (cv2.dilate(z, np.ones((3, 3), np.uint8)) == 0); assert p.uniq.sum() > 200, p.a
    return S, P
def edit(n, S, P, only=None):
    """yields (t, frame) of the finished movie"""
    byt = {}
    for s in S:
        for t in range(s.a, s.b + 1): byt[t] = s
    for t, f in enumerate(frames(n)):
        g = f; s = byt.get(t)
        if only is not None and t not in only: yield t, g; continue
        if s: s.apply(g, t)
        q = [p for p in P if p.a <= t <= p.b]
        if q: pages(q, t, g)
        yield t, g
def encode(n, S, P):
    ty = open(f'{MV}{n}.types').read().split(); I = [i for i, x in enumerate(ty) if x == 'I']; kf = ','.join(f'{(i - .25) * 1001 / 30000:.5f}' for i in I if i); r = RATE[n]; out = f'{MV}{n}.m2v'
    e = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', f'{W}x{H}', '-r', FPS, '-i', '-', '-c:v', 'mpeg2video', '-pix_fmt', 'yuv420p', '-bf', '2', '-b_strategy', '0', '-g', '600', '-sc_threshold', '1000000000',
        '-force_key_frames', kf, '-b:v', f'{r}k', '-maxrate', f'{r}k', '-bufsize', '1310720', '-mbd', 'rd', '-trellis', '2', '-qmin', '2', '-aspect', '10:7', '-f', 'mpeg2video', out], stdin=subprocess.PIPE)
    for t, f in edit(n, S, P): e.stdin.write(f.tobytes())
    e.stdin.close(); assert e.wait() == 0; return out
def gops(v):
    """[(offset, [picture offsets])] in stream order; a GOP starts at its (sequence +) GOP header"""
    U = pss.units(v); g = []; h = None
    for a, c in U:
        if c == 0xb3: h = a
        elif c == 0xb8: g.append([a if h is None else h, a, []]); h = None
        elif c == 0: g[-1][2].append(a)
    return g
def mux(n):
    d = bytearray(open(f'{R}/work/source/movie/{n}.pss', 'rb').read()); P, _ = pss.packets(d); v0 = pss.video(d, P); v1 = open(f'{MV}{n}.m2v', 'rb').read(); a, b = gops(v0), gops(v1)
    assert len(a) == len(b) and sum(len(x[2]) for x in a) == sum(len(x[2]) for x in b), 'picture groups differ'; end = len(v1) - 4 if v1[-4:] == b'\0\0\1\xb7' else len(v1); out = bytearray(len(v0)); pic = []; last = []; cut = np.cumsum([0] + [e - p for _, k, p, e in P if k == 0xe0])   # packet starts within the video data
    w = 0
    for i, g in enumerate(b):
        s = g[0] if i == 0 else g[1]; e = b[i + 1][0] if i + 1 < len(b) else end; o = a[i][0] if i == 0 else a[i][1]; lim = a[i + 1][1] if i + 1 < len(a) else len(v0) - 4      # one sequence header, as in the original
        q = g[2] + [e]; w = max(o, w); f = s                                              # each picture starts in a packet of its own, so that it carries its own time stamp
        for j in range(len(g[2])):
            u = q[j + 1] if j + 1 < len(g[2]) else e; x = v1[f:u]; assert w + len(x) <= lim + 40000, (n, i, j, w + len(x) - lim); out[w:w + len(x)] = x; pic.append(w + q[j] - f); last.append(w + len(x))
            nx = int(cut[np.searchsorted(cut, pic[-1], 'right')]); w += len(x); w = nx if nx > w and nx + e - u <= lim else w; f = u      # (unless the group is too full)
    out[-4:] = b'\0\0\1\xb7'
    # time stamps: decode order k is decoded at t0 + k * T and shown at t0 + (display + 1) * T
    T = 3003; pk = [x for x in P if x[1] == 0xe0]; t0 = pss.pts(d, pk[0][0] + 14); base = 0; disp = []; p0 = [q for g in a for q in g[2]]; m0 = pss.margin(d, P, p0[1:] + [len(v0) - 4], t0, T), pss.margin(d, P, last, t0, T)
    for g in b: r = [v1[q + 4] << 2 | v1[q + 5] >> 6 for q in g[2]]; disp += [base + x for x in r]; base += len(r)
    assert sorted(disp) == list(range(len(pic)))
    kind = [v1[q + 5] >> 3 & 7 for g in b for q in g[2]]; pos = k = 0
    def ts(m, x): return bytes([m << 4 | (x >> 30 & 7) << 1 | 1, x >> 22 & 255, (x >> 15 & 127) << 1 | 1, x >> 7 & 255, (x & 127) << 1 | 1])
    for o, _, p, e in pk:
        n1 = e - p; d[p:e] = out[pos:pos + n1]; j = k
        while k < len(pic) and pic[k] < pos + n1: k += 1
        h = p - 10 if o else None                                                 # 10 header bytes for time stamps (or stuffing) in every packet
        if j < k:
            D = t0 + j * T; X = t0 + (disp[j] + 1) * T; z, fl = (ts(3, X) + ts(1, D), 0xc0) if kind[j] != 3 else (ts(2, X) + b'\xff' * 5, 0x80)
        else: z, fl = b'\xff' * 10, 0
        if o == pk[0][0]: d[o + 9:o + 19] = z
        else: assert d[o + 8] == 10; d[o + 7] = fl; d[o + 9:o + 19] = z
        pos += n1
    assert pos == len(out) and k == len(pic); open(f'{MV}{n}.pss', 'wb').write(d); print(n, len(v1), 'video bytes in', len(v0), 'smallest arrival margin (90 kHz, picture): was %s, now %s' % m0)
if __name__ == '__main__':
    n = sys.argv[1]
    if '--mux' in sys.argv: mux(n); sys.exit()
    S, P = prepare(n)
    if '--shots' in sys.argv:
        F = [int(x) for x in sys.argv[sys.argv.index('--shots') + 1].split(',')]; F = F or None; G = []
        for t, f in edit(n, S, P, set(F)):
            if t in F: G.append((t, cv2.cvtColor(f.reshape(H * 3 // 2, W), cv2.COLOR_YUV2RGB_I420)))
            if t > max(F): break
        w = Image.new('RGB', (W * 3, H * ((len(G) + 2) // 3)))
        for i, (t, g) in enumerate(G): im = Image.fromarray(g); ImageDraw.Draw(im).text((3, 3), str(t), fill=(255, 255, 0)); w.paste(im, (i % 3 * W, i // 3 * H))
        w.save(f'{MV}{n}_shots.png')
    else: encode(n, S, P); mux(n)
