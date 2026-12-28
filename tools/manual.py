"""manual.py [IDS...]: redraw the 156 manual pages (0601-069c) in English and rebuild the link table.
Text: work/translation/en/pages_man1..3.txt (boxes) and pages_glo.txt (glossary, re-sorted alphabetically).  Output: work/build/pages/ID.bin/.png and links.bin.
Line = "N[+M..][>dx] text" (box numbers of seg.json, dx = keep the icon at the left) or "=x0,y0,x1,y1 text".
Marks: [link] *bold* #bold-line !red! {g}{p}{k} colours {s} small {tN} tab {G}..{E}{i1}{d1}{bars} icons; prefix "- " bullet, "> " arrow links, "^" centre, "}" right; " // " line break."""
import json, os, re, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np
from PIL import Image, ImageDraw
import links, pages
from pages import Page, ROOT, OUT, W, H, font
INK = (8, 8, 8); BLUE = (33, 65, 203); RED = (240, 24, 24); COL = {'g': (0, 128, 0), 'p': (190, 60, 190), 'k': INK}
SPR = dict(G=('0674', 46, 111, 68, 128), F=('0674', 134, 111, 156, 128), S=('0674', 230, 111, 252, 128), A=('0674', 334, 111, 356, 128), B=('0674', 418, 111, 440, 128), M=('0674', 125, 316, 147, 333), N=('0674', 232, 316, 254, 333),
    E=('0674', 367, 316, 389, 333), i1=('0688', 62, 171, 83, 191), i2=('068a', 62, 347, 83, 366), i3=('068e', 62, 249, 83, 269), i4=('0694', 62, 313, 83, 332), i5=('069c', 62, 171, 83, 190), d1=('0688', 61, 334, 83, 355), d2=('0693', 61, 91, 84, 112),
    d3=('0695', 61, 265, 84, 286), bars=('067d', 185, 112, 232, 127), bullet=('0648', 57, 85, 67, 94), arrow=('0647', 346, 296, 361, 306))
_s = {}; FR = ('r', 'n'); FB = ('b', 'nb')
SIZES = [(15, 0), (14, 0), (13, 0), (12, 0), (14, 1), (13, 1), (12, 1), (11, 0), (11, 1), (10, 0)]
def sprite(k):
    if k not in _s:
        n, *b = SPR[k]; a = np.asarray(Image.open(f'{ROOT}/work/build/img/{n}.png').convert('RGB').crop(b)).astype(int); bg = a[0, 0] if k != 'bars' else np.array([220] * 3); m = abs(a - bg).max(2) > 22
        ys = np.flatnonzero(m.any(1)); xs = np.flatnonzero(m.any(0)); c = slice(ys[0], ys[-1] + 1), slice(xs[0], xs[-1] + 1); _s[k] = Image.fromarray(a[c].astype(np.uint8)), Image.fromarray((m[c] * 255).astype(np.uint8))
    return _s[k]
TOK = re.compile(r'\{(\w+)\}|\[([^\]]+)\]|!([^!\]]{1,20})!|(\*)|([^{\[!*]+|[!{\[])')
def runs(t, sz, bold=False, nar=False):
    """line -> [(kind, value, font, colour)], with styles resolved"""
    out = []; b = t.startswith('#') or bold; t = t.lstrip('#'); col = INK; z = sz
    for m in TOK.finditer(t):
        k, l, r, st, x = m.groups()
        if k:
            if k in COL: col = COL[k]
            elif k == 's': z = min(sz, 12)
            elif k[0] == 't' and k[1:].isdigit(): out.append(('tab', int(k[1:]), None, None))
            else: out.append(('spr', k, None, None))
        elif l: out.append(('link', l, font(FB[nar] if b else FR[nar], z), BLUE))
        elif r: out.append(('text', r, font(FB[nar], z), RED))
        elif st: b = not b
        else:
            for q in re.findall('[△□○×・→⇒]|[^△□○×・→⇒]+', x): out.append(('text', q, font('j', z - 1) if q in '△□○・→⇒' else font(FB[nar] if b else FR[nar], z), col))
    return out
def width(R):
    x = 0
    for k, v, f, c in R: x = max(x, v) if k == 'tab' else x + (sprite(v)[0].width + 2 if k == 'spr' else f.getlength(v))
    return x
def draw(p, x, y, R):
    """y = baseline; returns link rectangles"""
    d = ImageDraw.Draw(p.im); x0 = x; L = []
    for k, v, f, c in R:
        if k == 'tab': x = max(x, x0 + v)
        elif k == 'spr': s, m = sprite(v); p.im.paste(s, (round(x) + 1, y - 5 - s.height // 2), m); x += s.width + 2
        else:
            d.text((x, y), v, font=f, fill=c, anchor='ls'); w = f.getlength(v)
            if k == 'link': L.append((round(x) - 1, y - 13, round(w) + 3, 17, v))
            x += w
    return L
def clean(p, x0, y0, x1, y1, light=False, pad=24):
    """remove the glyphs in a box: only pixels that differ from the background of their own row are replaced; long rules stay"""
    a = p.a; X0, X1 = max(x0 - (0 if light else pad), 0), min(x1 + (0 if light else 24), W); ru = p.rule[y0:y1, X0:X1] & (not light); r = a[y0:y1, X0:X1]; L = r.sum(2); cuts = [0] + [int(c) for c in np.flatnonzero(ru.mean(0) > .8)] + [X1 - X0]
    for c0, c1 in zip(cuts, cuts[1:]):
        c0, c1 = max(c0, 0), c1
        if c1 - c0 < 4 or c1 + X0 <= x0 or c0 + X0 >= x1: continue
        l = L[:, c0:c1]; bg = []                                                   # background of a row = its most common bright value (the glyphs have dark ink and bright halos)
        for q, k in zip(l, ru[:, c0:c1]):
            v = q[~k] if (~k).any() else q; v = v[v <= np.quantile(v, .55)] if light else v[v > .72 * v.max()]; w, n = np.unique(v // 6, return_counts=True); bg.append(np.median(v) if light else np.median(v[v // 6 == w[n.argmax()]]))
        bg = np.array(bg); sm = np.array([np.median(bg[max(0, i - 2):i + 3]) for i in range(len(bg))]); bg = np.where(abs(bg - sm) > 24, sm, bg)
        ink = (abs(l - bg[:, None]) > (30 if light else 9)) & ~ru[:, c0:c1]; ink = cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~ru[:, c0:c1]; ink[:, :max(0, x0 - X0 - c0)] = False; ink[:, max(0, x1 - X0 - c0):] = False
        for y in range(y1 - y0):
            ok = (abs(l[y] - bg[y]) <= (30 if light else 9)) & ~ru[y, c0:c1]
            if ink[y].any(): r[y, c0:c1][ink[y]] = np.median(r[y, c0:c1][ok], 0) if ok.any() else bg[y] / 3
def free(p, b, others):
    """how far the box may grow to the right / down over empty background"""
    x0, y0, x1, y1 = b; a = p.a; ref = np.median(a[y0:y1, max(x1 - 1, 0):x1 + 1], 1) if x1 < W - 2 else None; x = x1
    while x < 611 and (abs(a[y0:y1, x] - ref).mean() < 7 and abs(a[y0:y1, x] - ref).max() < 60) and p.rule[y0:y1, x].mean() < .6: x += 1
    y = y1
    while y < 398 and (np.ptp(a[y, x0:max(x1, x0 + 20)].astype(int), 0).max() < 26) and abs(a[y, x0].astype(int) - a[y1 - 1 if y1 < H else y, x0]).max() < 26 and not any(o[1] <= y < o[3] and o[0] < x and o[2] > x0 for o in others): y += 1
    return (x if x >= 611 else max(x - 5, x1)), (y - 2 if y > y1 + 2 else y1)
def left(p, b):
    x = b[0]; ref = p.a[b[1]:b[3], x]
    while x > 24 and abs(p.a[b[1]:b[3], x - 1] - ref).mean() < 7 and p.rule[b[1]:b[3], x - 1].mean() < .6: x -= 1
    return min(b[0], x + 3)
def rewrap(t, sz, nar, w):
    out = []; cur = ''; bold = False
    for q in re.findall(r'(?:\[[^\]]*\]|[^ \[])+', t):                          # links are never split
        c = (cur + ' ' + q).strip()
        if width(runs(c, sz, nar=nar)) <= w or not cur: cur = c
        else: out.append(cur); cur = q
    return out + [cur]
def banner(p, t, sec, mid=''):
    a = np.asarray(p.im).copy()
    for x0, x1, y0, y1 in ((14, 398, 21, 55), (398, 516, 20, 36), (398, 442, 20, 55), (520, 556, 21, 55), (579, 615, 21, 55)): a[y0:y1, x0:x1] = a[53 if x0 >= 398 else 20, x0:x1][None]
    for x0, x1 in ((223, 284), (316, 352), (386, 418), (452, 487), (573, 608)): a[404:426, x0:x1] = a[403, x0:x1][None]
    if p.part: a[402:425, 25:105] = (238, 238, 238)
    p.im = Image.fromarray(a); f = 26
    while font('b', f).getlength(t) > (290 if mid else 366): f -= 1
    p.text(26, 46, t, font('b', f), (255, 255, 255), shadow=(16, 28, 60)); f = 14
    while font('r', f).getlength(sec) > 104: f -= 1
    p.text(500, 33, sec, font('r', f), (246, 246, 246), 'rs')
    if mid: p.text(388, 46, mid, font('r', 15), (246, 246, 246), 'rs')
    for x, w in ((522, 'Prev'), (581, 'Next')): p.text(x, 49, w, font('r', 15), (246, 246, 246))
    for x, w in ((226, 'Cursor'), (318, 'Go'), (386, 'Back'), (453, 'Exit'), (574, 'Index')): p.text(x, 421, w, font('b', 14), (240, 240, 244))
    if p.part: p.text(28, 421, p.part, font('b', 15 if len(p.part) > 8 else 17), (45, 59, 92))
def start(n):
    p = Page(n); k = int(n, 16); p.part = 'Management' if 0x60c <= k <= 0x644 else 'Mission' if 0x645 <= k <= 0x66b else ''; p.a = p.src.astype(int).copy()
    if n == '0601':                                                               # Contents: the two "Management" buttons were made for two characters, widen them
        for x in (246, 446): cap = p.a[70:101, x + 56:x + 68].copy(); p.a[70:101, x + 56:x + 82] = p.a[70:101, x + 6:x + 7]; p.a[70:101, x + 82:x + 94] = cap
    L = p.a.sum(2).astype(np.float32); c = cv2.morphologyEx(L, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); ink = ((c - L) > 60).astype(np.uint8)
    hz = cv2.morphologyEx(((c - L) > 90).astype(np.uint8), cv2.MORPH_OPEN, np.ones((1, 85), np.uint8)); p.rule = hz.astype(bool); nc, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((17, 1), np.uint8)))
    V = []
    for i in range(1, nc):                                                        # vertical rules: long, or running from one horizontal rule to the next in two rows or more
        x, y, w, h, _a = st[i]; t = lambda q: p.rule[max(q - 3, 0):q + 4, x:x + w].any()
        if w <= 4 and h >= 60: p.rule |= lab == i
        elif w <= 4 and t(y) and t(y + h - 1) and np.median(L[lab == i]) > 330 and ink[y + 2:y + h - 2, [max(x - 2, 0), min(x + w + 1, W - 1)]].mean() < .1: V.append((x, h, i))
    for x, h, i in V:
        if sum(k for q, k, _ in V if abs(q - x) <= 1) >= 34: p.rule |= lab == i
    return p
def page(a):
    BAR = []; ICO = []; n, head, body, seg, recs = a; t, sec = head.split(' | '); p = start(n); B = []
    for l in body:
        h, tx = l.split(' ', 1); dx = 0
        if h[0] in '=~': b = [int(v) for v in h[1:].split(',')]
        else:
            if '>' in h: h, dx = h.split('>'); dx = int(dx)
            q = [seg[int(i)] for i in h.split('+')]; b = [min(v[0] for v in q) + dx, min(v[1] for v in q), max(v[2] for v in q), max(v[3] for v in q)]
        if dx: ICO.append(b)
        g = p.a[b[1]:b[3], b[0]:b[2]].sum(2); m = (g.max(1, keepdims=True) - g > 90); c = m.mean(0)            # heading on a bar: skip the bar's own edge
        if h[0] not in '=~' and '>' not in h and tx[0] != '^' and b[3] - b[1] >= 14 and c[0] > .8 and len(c) > 8:
            q = (g.max(1, keepdims=True) - g > 170); k = 1 + int(np.flatnonzero(q[:, 1:].any(0))[0]) if q[:, 1:].any() else 0
            if k >= 4:
                e = np.array([np.median(np.sort(r)[len(r) // 2:]) for r in p.a[b[1]:b[3], b[2] + 6:b[2] + 40].sum(2)]); b[0] += k                       # a bar has a vertical shade, a table cell does not
                if np.ptp(e[3:-3]) > 24: tx = tx if tx[0] in '#*' else '#' + tx.replace('*', ''); BAR.append(b)
        if h[0] == '=' or tx[0] != '^':
            while p.rule[b[1] + 3:b[3] - 3, max(b[0] - 3, 0):b[0] + 1].mean(0).max() > .7: b[0] += 1
        if h[0] == '~': b.append(1)
        B.append((b, tx))
    for b, tx in B:
        num = re.match(r'\*\d\*', tx); L4 = len(b) > 4
        clean(p, max(b[0] - (9 if num else 1), 0), b[1] - (0 if L4 else 2), b[2] + (0 if L4 else 2), b[3] + (0 if L4 else 2), L4, 1 if b in ICO else 24)
    todo = []
    for b, tx in B:
        ctr = tx[0] == '^'; rt = tx[0] == '}'; bul = tx[:2] == '- '; arr = tx[:2] == '> '; s = tx[1:] if ctr or rt else tx[2:] if bul or arr else tx; ind = 15 if bul or arr else 0; s = re.sub(' > ', ' {arrow} ', s) if arr else s
        oth = [o[:4] for o, _ in B if o != b]; fx, fy = (b[2], b[3]) if rt or len(b) > 4 else free(p, list(b[:4]), oth); fx = max(fx, min(598, b[0] + 240)) if b in BAR else fx; av = fx - b[0] - ind; hav = max(fy, b[3]) - b[1] + 1
        if ctr: x = b[0]; ref = p.a[b[1]:b[3], b[0]]; x = left(p, b); av = b[2] - b[0] + 2 * min(b[0] - x, fx - b[2])
        if rt: av = b[2] - b[0]
        todo.append((b, ctr, rt, bul, arr, s, ind, av, hav))
    def fit(s, av, hav, top, flow):
        L = s.split(' // ')
        for sz, nar in SIZES:
            if sz > top: continue
            for M in ([L] if '{t' in s or not flow else [L, sum((rewrap(l, sz, nar, av) for l in re.split(r' // (?=[*・-])|(?<=\*) // ', s) for l in [l.replace(' // ', ' ')]), [])]):
                R = [runs(l, sz, nar=nar) for l in M]; lh = 16 if len(M) == 1 else min(16 if sz > 13 else 15, hav / len(M))
                if max(map(width, R)) <= av and lh >= sz * .98 and (not nar or len(M) == 1 or sz >= 12): return sz, R, lh
        p.log.append(f'{n}: "{s[:50]}" {max(map(width, R)):.0f}>{av} px, {len(M)} lines in {hav} px'); return sz, R, lh
    fits = [fit(q[5], q[7], q[8], 15, not q[1]) for q in todo]; z = [f[0] for f, q in zip(fits, todo) if not q[5].startswith('#') and len(q[5]) > 24]; cap = max(12, int(np.percentile(z, 25))) if z else 15
    p.im = Image.fromarray(p.a.astype(np.uint8)); banner(p, t, sec); K = []
    for (b, ctr, rt, bul, arr, s, ind, av, hav), f in zip(todo, fits):
        top = max(cap, 14) if s.startswith('#') else cap; sz, R, lh = f if f[0] <= top else fit(s, av, hav, top, not ctr); y = b[1] + 13 if len(R) > 1 or b[3] - b[1] > 24 else (b[1] + b[3]) // 2 + 5
        if ctr and len(R) == 1: y = (b[1] + b[3]) // 2 + 5
        if bul: s, m = sprite('bullet'); p.im.paste(s, (b[0] + 1, y - 9), m)
        if arr: s, m = sprite('arrow'); p.im.paste(s, (b[0] + 1, y - 8), m)
        for i, r in enumerate(R):
            x = b[0] + ind; wr = width(r)
            if ctr: x = (b[0] + b[2] - wr) / 2
            if rt: x = b[2] - wr
            if len(b) > 4: r = [(k, v, f, (238, 238, 240) if c == INK else (240, 120, 120) if c == RED else (40, 240, 130) if c == COL['g'] else c) for k, v, f, c in r]; draw(p, x + 1, round(y + i * lh) + 1, [(k, v, f, (30, 34, 60)) for k, v, f, c in r])
            K += [(k, b) for k in draw(p, x, round(y + i * lh), r)]
    p.log += place(n, K, recs); p.save(); return n, p.log, recs, cap
def place(n, K, recs):
    """give every link record the rectangle of its English word: the record belongs to the box that held the Japanese word"""
    E = []; left = list(range(len(K)))
    if len(K) != len(recs) - 2: return [f'{n}: {len(K)} links, table has {len(recs) - 2}']
    for r in recs[2:]:
        x, y = r[0] + 4, r[1] + r[3] // 2; c = [i for i in left if K[i][1][0] - 16 <= x <= K[i][1][2] + 16 and K[i][1][1] - 6 <= y <= K[i][1][3] + 6]
        if not c: E.append(f'{n}: no English link for record {r}'); continue
        i = c[0]; left.remove(i); r[:4] = [int(v) for v in K[i][0][:4]]; LAB.append((r[4], K[i][0][4]))
    return E
LAB = []
def texts():
    T = {}
    for f in ('man1', 'man2', 'man3'):
        for b in re.split(r'^@', open(f'{ROOT}/work/translation/en/pages_{f}.txt', encoding='utf-8').read(), flags=re.M)[1:]: h, *q = b.strip().split('\n'); T[h[:4]] = h[5:], q
    return T

# ---- glossary: 100 entries, re-sorted, four or so to a page ---------------------------------------------------------------------------
def entries(R):
    G = []
    for b in re.split(r'^@', open(f'{ROOT}/work/translation/en/pages_glo.txt', encoding='utf-8').read(), flags=re.M)[1:]:
        n, rest = b.split('\n', 1); rec = iter(sorted(R[int(n, 16) - 0x601][0][2:], key=lambda r: (r[1], r[0])))
        for e in re.split(r'^= ', rest, flags=re.M)[1:]: t, d, *l = e.strip().split('\n'); G.append(dict(t=t, d=d, l=[(w, next(rec)[4]) for w in l[0][2:].split(' | ')] if l else []))
        assert next(rec, None) is None, n
    return sorted(G, key=lambda g: g['t'].lower())
def wrap(t, sz, w):
    out = []; cur = ''
    for q in t.split(' '):
        c = (cur + ' ' + q).strip()
        if width(runs(c, sz)) <= w: cur = c
        else: out.append(cur); cur = q
    return out + [cur]
def layout(G, sz=14, n=25, room=338):
    for g in G: g['w'] = wrap(g['d'], sz, 550); g['h'] = 23 + 15 * len(g['w']) + (15 if g['l'] else 0) + 3
    c = np.r_[0, np.cumsum([g['h'] for g in G])]; N = len(G); best = {(0, 0): (0, None)}         # split into exactly n pages, evenly
    for k in range(1, n + 1):
        for j in range(k, N + 1):
            o = [(best[k - 1, i][0] + (room - (c[j] - c[i])) ** 2, i) for i in range(max(k - 1, j - 7), j) if (k - 1, i) in best and c[j] - c[i] <= room]
            if o: best[k, j] = min(o)
    cut = [N]
    for k in range(n, 0, -1): cut.append(best[k, cut[-1]][1])
    cut.reverse(); return [G[a:b] for a, b in zip(cut, cut[1:])]
def glossary(a):
    n, ents, where, first2 = a; p = start(n); p.a[58:399] = 220; p.a[396:434, 18:149] = 220; k = int(n, 16); bar = Page('0684').src[64:87, 20:620].astype(int).copy(); bar[4:19, 14:80] = bar[4:19, 100:101]
    p.im = Image.fromarray(p.a.astype(np.uint8)); r = (ents[0]['t'][:2].strip('. '), ents[-1]['t'][:2].strip('. ')); banner(p, 'Glossary', 'Glossary', f'{r[0]} - {r[1]}'); recs = first2; y = 64; gap = min(12, (338 - sum(e['h'] for e in ents)) // max(1, len(ents)))
    for e in ents:
        p.im.paste(Image.fromarray(bar.astype(np.uint8)), (20, y)); p.text(35, y + 16, e['t'], font('r', 15), INK); y += 23
        for l in e['w']: draw(p, 60, y + 13, runs(l, 14)); y += 15
        x = 68
        for w, tgt in e['l']:
            if tgt >= 131: tgt = where[w]
            s, m = sprite('arrow'); p.im.paste(s, (x, y + 4), m); q = draw(p, x + 15, y + 12, runs(f'[{w}]', 13))[0]; recs.append([x - 1, y, q[2] + 17, 15, tgt, 0]); x += q[2] + 28
        y += (15 if e['l'] else 0) + 3 + gap
    if y - gap > 401: p.log.append(f'{n}: glossary page too long {y - gap}')
    u, k2 = np.unique(np.asarray(p.im).reshape(-1, 3), axis=0, return_counts=True); u = np.repeat(u, np.ceil(k2 ** .45).astype(int), 0); u = np.concatenate([u, np.tile(u[-1:], (-len(u) % 64, 1))]); q = Image.fromarray(u.reshape(-1, 64, 3)).quantize(256, dither=Image.Dither.NONE); pal = np.array(q.getpalette()[:768] + [0] * 768, np.uint8)[:768].reshape(256, 3)      # new palette: the entries (and their icons) moved here from other pages
    d = bytearray(p.d); o = p.off; e = np.frombuffer(p.d, np.uint8, 1024, o).reshape(256, 4).copy(); e[:, :3] = pal; d[o:o + 1024] = e.tobytes(); p.d = bytes(d); p.pal = pal.astype(int); p.src = np.full((H, W, 3), -1); p.save(); return n, p.log, recs, 14
def main(ids=None):
    from concurrent.futures import ProcessPoolExecutor
    R = links.parse(links.load()); S = json.load(open(ROOT + '/work/ui/manual/text_boxes.json')); T = texts(); G = layout(entries(R)); where = {e['t']: 131 + i for i, g in enumerate(G) for e in g}
    J = [(n, T[n][0], T[n][1], S[n], R[int(n, 16) - 0x601][0]) for n in sorted(T) if not ids or n in ids]; Q = [(f'{0x684 + i:04x}', g, where, R[131 + i][0][:2]) for i, g in enumerate(G)]
    with ProcessPoolExecutor(8) as P: O = list(P.map(page, J, chunksize=4)) + (list(P.map(glossary, Q)) if not ids or 'glo' in ids else [])
    for n, log, recs, _ in O:
        R[int(n, 16) - 0x601] = recs, 65535
        for l in log: print(l)
    if not ids: d = links.pack(R); print(len(O), 'pages; link table', len(d), 'bytes, was', len(links.load())); open(OUT + '/links.bin', 'wb').write(d)
    import collections; print('body sizes', collections.Counter(o[3] for o in O))
if __name__ == '__main__': main(sys.argv[1:])
