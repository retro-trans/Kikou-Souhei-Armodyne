"""pages.py [IDS...]: redraw the picture pages (database, captain's log, manual) in English on the original artwork.
Text: work/translation/en/pages_*.txt ("@id title", "#heading", paragraphs).  Output: work/build/pages/ID.bin (same format and size as the source image),
plus ID.png for checking.  The palette is never changed: new pixels take the nearest of the page's own 256 colours."""
import glob, os, re, struct, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import armo, gfx
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = ROOT + '/work/build/pages'; W, H = 640, 448
_f = {}
def font(name, size):
    k = name, size
    if k not in _f: _f[k] = ImageFont.truetype({'r': 'arial.ttf', 'b': 'arialbd.ttf', 'v': 'verdana.ttf', 'n': 'ARIALN.TTF', 'nb': 'ARIALNB.TTF', 'j': 'meiryo.ttc'}[name], size)
    return _f[k]
class Page:
    def __init__(s, n):
        s.n = n; s.d = gfx.load(n); s.off = gfx.head(s.d)[0]; s.pal = np.frombuffer(s.d, np.uint8, 1024, s.off).reshape(-1, 4)[:, :3].astype(int)
        s.idx = np.frombuffer(s.d, np.uint8, W * H, s.off + 1024).reshape(H, W).copy(); s.src = s.pal[s.idx].astype(np.uint8); s.im = Image.fromarray(s.src.copy()); s.log = []
    def lum(s): return np.asarray(s.im.convert('L')).astype(int)
    def erase(s, x0, y0, x1, y1, dark=True, thr=24):
        """remove text on a smooth panel: every row takes the row's own background (median of its lightest / darkest part)"""
        a = np.asarray(s.im).copy(); r = a[y0:y1, x0:x1]; g = r.astype(int).sum(2)
        bg = np.zeros((y1 - y0, 3))
        for y in range(y1 - y0):
            q = np.quantile(g[y], .8 if dark else .2); m = abs(g[y] - q) <= thr; bg[y] = np.median(r[y][m], 0) if m.any() else r[y][abs(g[y] - q).argmin()]
        a[y0:y1, x0:x1] = bg[:, None, :]; s.im = Image.fromarray(a)
    def erase_mask(s, x0, y0, x1, y1, grow=1, thr=40):
        """remove text but keep a horizontal gradient: masked pixels are interpolated along the row"""
        a = np.asarray(s.im).astype(float); r = a[y0:y1, x0:x1]; L = r.sum(2); xs = np.arange(x1 - x0)
        for y in range(y1 - y0):
            med = np.median(L[y]); m = abs(L[y] - med) > thr
            for _ in range(grow): m = m | np.r_[m[1:], False] | np.r_[False, m[:-1]]
            if m.any() and not m.all():
                for c in range(3): r[y, m, c] = np.interp(xs[m], xs[~m], r[y, ~m, c])
        s.im = Image.fromarray(a.astype(np.uint8))
    def text(s, x, y, t, f, col, anchor='ls', shadow=None):
        d = ImageDraw.Draw(s.im)
        if shadow:
            for dx, dy in ((2, 2), (1, 2), (2, 1), (1, 1)): d.text((x + dx, y + dy), t, font=f, fill=shadow, anchor=anchor)
        d.text((x, y), t, font=f, fill=col, anchor=anchor)
    def save(s):
        a = np.asarray(s.im).astype(int); ch = (a != s.src).any(2); idx = s.idx.copy()
        if ch.any():
            c, inv = np.unique(a[ch], axis=0, return_inverse=True); w = np.array([3, 5, 2]); near = np.concatenate([(((c[i:i + 512, None, :] - s.pal[None]) ** 2) * w).sum(2).argmin(1) for i in range(0, len(c), 512)])
            idx[ch] = near[inv.reshape(-1)]
        os.makedirs(OUT, exist_ok=True); o = s.off + 1024
        open(f'{OUT}/{s.n}.bin', 'wb').write(s.d[:o] + idx.tobytes() + s.d[o + W * H:]); Image.fromarray(s.pal[idx].astype(np.uint8)).save(f'{OUT}/{s.n}.png'); return s.log

def wrap(t, f, wid):
    """greedy wrap; wid(line number) -> pixels"""
    out = []; cur = ''
    for w in t.split(' '):
        n = (cur + ' ' + w).strip()
        if f.getlength(n) <= wid(len(out)) or not cur: cur = n
        else: out.append(cur); cur = w
    return out + [cur]
def flow(p, paras, box, sizes=(15, 14, 13, 12), holes=(), col=(16, 16, 20), indent=0, gap=0.25, head=None):
    """fill box with paragraphs, around the picture rectangles in holes; largest size that fits"""
    x0, y0, x1, y1 = box
    for fam, sz, gap in [('r', z, g) for z in sizes for g in (gap, .08)] + [('n', sizes[-1] + 1, .08), ('n', sizes[-1], .08)]:
        f = font(fam, sz); lh = sz + (3 if sz > 12 else 2); y = y0; L = []; ok = True
        def span(y):
            a, b = x0, x1
            for hx0, hy0, hx1, hy1 in holes:
                if y < hy1 and y + lh > hy0:
                    if hx0 - x0 > x1 - hx1: b = min(b, hx0)
                    else: a = max(a, hx1)
            return a, b
        for q in paras:
            bold = q.startswith('#'); ff = font('b', sz) if bold else f; ws = q.lstrip('#').split(' '); first = indent if not bold else 0
            while ws:
                a, b = span(y); a += first; first = 0; k = 1
                while k < len(ws) and ff.getlength(' '.join(ws[:k + 1])) <= b - a: k += 1
                L.append((a, y, ' '.join(ws[:k]), ff)); ok &= ff.getlength(L[-1][2]) <= b - a; ws = ws[k:]; y += lh
            y += round(lh * gap)
        if ok and y - round(lh * gap) <= y1 + 1: break
    else: p.log.append(f'{p.n}: text does not fit by {y - y1} px')
    for a, yy, t, ff in L: p.text(a, yy + sz - 1, t, ff, col)
    p.used = f'{fam}{sz} {y - y1}'

def title(p, t, x1=400):
    """white shadowed title in the banner (rows 18-55); the banner is a horizontal gradient, so row 20 is copied down"""
    a = np.asarray(p.im).copy(); L = a.astype(int).sum(2); w = np.flatnonzero((L[24:53, 14:470] > 700).any(0)); e = w.max() + 14 + 6
    sub = [x for x in range(e, 600) if L[24:36, x].min() < L[20, x] - 120]; sub = min(sub) if sub else 640
    f = font('b', 26)
    if 26 + f.getlength(t) > sub - 6: e = 620                   # the long title replaces the small English one
    a[21:54, 14:e] = a[20, 14:e][None]; p.im = Image.fromarray(a); p.text(26, 46, t, f, (255, 255, 255), shadow=(40, 44, 60))
def footer(p):
    a = np.asarray(p.im).copy()
    for x0, x1 in ((446, 488), (552, 606)): a[404:426, x0:x1] = a[403, x0:x1][None]
    p.im = Image.fromarray(a)
    for x, t in ((449, 'Move'), (555, 'Back')): p.text(x, 419, t, font('b', 14), (240, 240, 244))

# ---- database -------------------------------------------------------------------------------------------------------------------
UI = 'NAS  United Industry'; AM = 'Mars  Arsia Mechanics'; HC = 'WES  Huron Cybernetics'; EB = 'WES  Eizenbein'; GG = 'WES  Garber&Gardner'; DD = 'NAS  Delta Defense'; DU = 'EES  Dulan'; CY = 'Mars  Cydonia Dynamics'
FD = 'EES  Fujidyna'; MO = 'EES  Molotov'; CH = 'WES  Cheiron'; CI = 'SAS  Citadel Electronics'; SE = 'OCS  Selwin'; CB = 'SAS  Centro Bahia'
MAKER = dict(zip(range(0x69d, 0x6f8), [FD, FD, FD, EB, EB, MO, UI, DU, DU, DU, UI, UI, UI, EB, EB, EB, MO, UI, CH, CH, CI, HC, HC, HC, UI, UI, UI, CI, 'Unknown', HC, AM, AM, AM, AM, AM, SE,
    SE] + [AM] * 9 + [DD, DD, 'WES  Cheiron (current) and others', DU, GG, GG, GG, AM, 'EES  Staniv', SE, AM, AM, UI, AM, CY, 'Unknown', UI, 'WES  Wasson Aero', 'WES  Newcomb CC', CY, CY,
    GG, GG, DD, CB, AM, CH, DU, DU, DU, CH, AM, DD, DD, GG, 'AFS  Mweru', AM, FD, CB, UI, UI, MO, MO, DD, SE]))
NOSPACE = {0x69d, 0x69e, 0x69f, 0x6a3, 0x6a4, 0x6a5, 0x6a6, 0x6a7, 0x6a8, 0x6a9, 0x6ad, 0x6af, 0x6b0, 0x6b1, 0x6b8, 0x6c0, 0x6c1}
LENGTH = {0x6cb, 0x6cc, 0x6cd, 0x6ce, 0x6cf, 0x6d0, 0x6d1, 0x6d5, 0x6db, 0x6dc, 0x6dd, 0x6de, 0x6df}; COMBAT = {0x6cd, 0x6cf, 0x6d0, 0x6d1, 0x6d2, 0x6d3}
WEAPON = {k: v.split() for k, v in zip(range(0x6e0, 0x6f7), 'Med Short Tiny|Low Med Med|Med Med High|High Med High|High Med Low|Med Short High|Med Short Med|Med Short High|Med Short High|Med Short Med|High Short Low|'
    'Med Med Low|Low Med High|Low Long High|Low Long High|Med Med Med|Repair Short|Supply Short|Low Short Low|Low Med Low|Med Long High|Med Med Low|Med Med High'.split('|'))}
HOLES = {'0718': [(418, 72, 640, 276)], '0719': [(0, 72, 290, 246), (420, 248, 640, 390)], '071a': [(368, 72, 640, 336)], '071b': [(448, 72, 640, 252)], '071c': [(448, 88, 640, 266)], '071d': [(0, 72, 210, 302)],
         '071e': [(368, 72, 640, 262)], '071f': [(334, 72, 640, 262)], '0720': [(368, 90, 640, 348)], '0721': [(208, 72, 640, 272)], '0722': [(258, 72, 640, 338)], '0723': [(368, 72, 640, 330)],
         '0724': [(0, 72, 290, 332)], '0725': [(0, 72, 330, 376)], '0726': [(0, 72, 250, 174), (408, 230, 640, 378)], '0727': [(334, 72, 640, 228)]}
def lines(p, x0=332, x1=606, y0=68, y1=240):
    """rows of the horizontal rules in the text panel"""
    L = p.lum(); r = []
    for y in range(y0, y1):
        a = L[y, x0:x1]; n = np.minimum(L[y - 2, x0:x1], L[y + 2, x0:x1])
        if (a < 200).mean() > .97 and (n > a + 8).mean() > .5 and not (r and y - r[-1] < 3): r.append(y)
    return r
def cell(p, x0, y0, x1, y1, t, ctr=False, sz=13):
    p.erase(x0, y0, x1, y1); f = font('r', sz)
    while f.getlength(t) > x1 - x0 - 3: sz -= 1; f = font('r', sz) if sz > 10 else font('n', sz + 2)
    p.text((x0 + x1) // 2 if ctr else x0 + 4, (y0 + y1) // 2 + 5, t, f, (16, 16, 20), 'ms' if ctr else 'ls')
def clusters(p, y0, y1, x0, x1, gap):
    m = (p.lum()[y0:y1, x0:x1] < 170).any(0); r = []; s = None; e = 0
    for x in np.flatnonzero(m):
        if s is None or x - e > gap:
            if s is not None: r.append((s + x0, e + x0 + 1))
            s = x
        e = x
    return r + ([(s + x0, e + x0 + 1)] if s is not None else [])
def database(p, t, paras):
    k = int(p.n, 16); title(p, t); footer(p)
    if k >= 0x718: p_box = (42, 73, 616, 387); wipe(p, p_box, HOLES[p.n]); return flow(p, paras, p_box, (15, 14, 13, 12), HOLES[p.n])
    R = lines(p); p.rules = R; f = font('r', 14); ink = (16, 16, 20)
    if k < 0x6cb: rows = R[:5]
    elif 0x6e0 <= k <= 0x6f7: rows = R[:-1]
    else: rows = []
    if rows:
        c = [329, 407, 470, 549, 612]; lab = lambda r, i, t, ctr=False: cell(p, c[i] + 1, rows[r] + 2, c[i + 1] - 1, rows[r + 1] - 1, t, ctr)
        if k < 0x6cb:
            lab(0, 0, 'Type'); lab(0, 2, 'Grade'); cell(p, 331, rows[1] + 2, 468, rows[2] - 1, 'Not for space' if k in NOSPACE else 'Space OK', True)
            for r, a, b in ((1, None, 'Durability'), (2, 'Move', 'Jump'), (3, 'Hit mod.', 'Evade mod.')):
                if a: lab(r, 0, a)
                lab(r, 2, b)
        elif k == 0x6f7: lab(0, 0, 'Type'); cell(p, 471, rows[0] + 2, 610, rows[1] - 1, 'All', True)
        else:
            v = WEAPON[k]; lab(0, 0, 'Type'); lab(1, 0, 'Hit' if len(v) == 3 else 'Effect'); lab(1, 1, v[0], True); lab(1, 2, 'Range'); lab(1, 3, v[1], True)
            if len(v) == 3: lab(2, 0, 'Attack'); lab(2, 1, v[2], True); lab(2, 2, 'Attribute')
    rest = R[len(rows):]
    if k < 0x6e0:                                             # size and weight line, maker line
        y = rest[0] - 17; q = clusters(p, y, rest[0] - 1, 326, 612, 6); w = [a for a in q if 56 <= a[1] - a[0] <= 72 and a[0] > 440]
        if not w or q[0][1] > 366: p.log.append(f'{p.n}: size line {q}')
        else:
            for (a, b), t in ((q[0], 'Length' if k in LENGTH else 'Height'), (w[0], 'Combat wt.' if k in COMBAT else 'Weight')): p.erase_box(a - 1, y - 1, b + 1, rest[0]); p.text(a, rest[0] - 4, t, f, ink)
        ly = rest[1]
        if k == 0x6d6:
            q = clusters(p, rest[2] - 17, rest[2] - 1, 326, 612, 6); p.erase_box(q[0][0] - 1, rest[2] - 18, q[0][1] + 1, rest[2]); p.text(q[0][0], rest[2] - 4, 'Flight length', f, ink)
        p.erase_box(326, ly - 18, 613, ly); p.text(328, ly - 4, 'Maker', f, ink); g = 14
        while font('r', g).getlength(MAKER[k]) > 204: g -= 1
        p.text(406, ly - 4, MAKER[k], font('r', g), ink)
    elif k < 0x6f8: ly = rest[-1]; p.erase_box(326, ly - 18, 613, ly); p.text(328, ly - 4, 'Main maker', f, ink); p.text(412, ly - 4, MAKER[k], f, ink)
    y = R[-1] + 3 if R else 103; box = (328, y + 2, 616, 386); wipe(p, (326, y, 616, 384), ()); flow(p, paras, box, (15, 14, 13, 12))
def wipe(p, box, holes):
    """blank panel: each row gets its own background colour, smoothed over the neighbouring rows"""
    x0, y0, x1, y1 = box; a = np.asarray(p.im).copy(); m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True
    for h in holes: m[max(h[1], 0):h[3], max(h[0], 0):h[2]] = False
    g = a.astype(int).sum(2); bg = []; ys = [y for y in range(y0, y1) if m[y].any()]
    for y in ys:
        r = m[y]; q = np.quantile(g[y][r], .75); s = r & (abs(g[y] - q) <= 12); bg.append(np.median(a[y][s], 0))
    bg = np.array(bg)
    for i, y in enumerate(ys): a[y][m[y]] = np.median(bg[max(0, i - 5):i + 6], 0)
    p.im = Image.fromarray(a)
def _eb(p, x0, y0, x1, y1):
    """erase a word, with the background sampled from the whole row of the panel"""
    a = np.asarray(p.im).copy(); g = a.astype(int).sum(2)
    for y in range(y0, y1):
        r = g[y, 326:616]; q = np.quantile(r, .8); s = abs(r - q) <= 18; a[y, x0:x1] = np.median(a[y, 326:616][s], 0)
    p.im = Image.fromarray(a)
Page.erase_box = _eb
def log_page(p, t, paras): title(p, t, 370); footer(p); box = (42, 73, 616, 388); wipe(p, (37, 71, 616, 388), ()); flow(p, paras, box, (15, 14, 13, 12), gap=0.2)

def texts():
    T = {}
    for f in ('db1', 'db2', 'db3', 'db4', 'log'):
        for b in re.split(r'^@', open(f'{ROOT}/work/translation/en/pages_{f}.txt', encoding='utf-8').read(), flags=re.M)[1:]:
            h, *q = b.strip().split('\n'); n, t = h.split(' ', 1); T[n] = f, t, q
    return T
def job(a):
    n, (f, t, q) = a; p = Page(n)
    try: (log_page if f == 'log' else database)(p, t, q)
    except Exception as e: import traceback; p.log.append(f'{n}: {traceback.format_exc()[-300:]}')
    return n, getattr(p, 'used', ''), p.save(), getattr(p, 'rules', '')
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    T = texts(); ids = sys.argv[1:] or sorted(T)
    with ProcessPoolExecutor(8) as P: R = list(P.map(job, [(n, T[n]) for n in ids], chunksize=4))
    import collections; print(len(R), 'pages', collections.Counter(r[1].split()[0] if r[1] else '-' for r in R)); print('rules', collections.Counter(len(r[3]) for r in R))
    for r in R:
        for l in r[2]: print(l)
