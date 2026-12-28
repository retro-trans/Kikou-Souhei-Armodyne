"""Find which (base, width) turns table words into pointers at NUL-terminated string starts.
usage: ptrfind.py FILE TABLE_LO TABLE_HI TEXT_LO TEXT_HI [width=4] [align]"""
import sys, collections, numpy as np
def starts(d, lo, hi):
    s = []; o = lo
    while o < hi:
        while o < hi and d[o] == 0: o += 1
        if o >= hi: break
        s.append(o); e = d.find(b'\0', o); o = e if e >= 0 else hi
    return s
if __name__ == '__main__':
    f = sys.argv[1]; a = [int(x, 16) for x in sys.argv[2:6]]; w = int(sys.argv[6]) if len(sys.argv) > 6 else 4
    al = int(sys.argv[7]) if len(sys.argv) > 7 else w
    d = open(f, 'rb').read(); st = np.array(starts(d, a[2], a[3])); print('strings', len(st))
    n = (a[1] - a[0] - w) // al + 1
    raw = np.frombuffer(d, np.uint8); pos = a[0] + np.arange(n) * al
    v = sum(raw[pos + i].astype(np.int64) << (8 * i) for i in range(w))
    c = collections.Counter()
    sel = np.unique(v)
    for s in st[:: max(1, len(st) // 400)]:                     # sample strings, vote base = start - value
        b = s - sel; b = b[(b >= 0) & (b <= a[2])]
        c.update(b.tolist())
    ss = set(st.tolist())
    for b, k in c.most_common(6):
        hit = [int(p) for p, x in zip(pos, v) if int(x) + b in ss]; tg = {int(x) + b for x in v if int(x) + b in ss}
        print(f'base {b:#x} sampled {k}; pointers {len(hit)}, strings covered {len(tg)}/{len(st)}')
