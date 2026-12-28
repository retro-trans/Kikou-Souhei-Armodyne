"""Unpack every bank in work/source/pack0: a table of 24-bit big-endian offsets, then entries.
Writes work/source/bank/FFFF_EEEE.bin (decompressed where packed) and bank.txt."""
import os, sys, glob; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
import armo

def split(d):
    """-> [offsets] when d is a bank, else None"""
    if len(d) < 6: return None
    o0 = int.from_bytes(d[:3], 'big')
    if o0 < 3 or o0 > len(d) or o0 > 0x3000 + 16: return None
    n = o0 // 3; t = [int.from_bytes(d[i * 3:i * 3 + 3], 'big') for i in range(n)]
    while t and t[-1] == 0: t.pop()                      # alignment padding of the table
    if any(b < a for a, b in zip(t, t[1:])) or t[-1] > len(d): return None
    return t

def one(p):
    k = os.path.basename(p)[:4]; b = p[:-4] + '.bin'; out = []
    d = open(b if os.path.exists(b) else p, 'rb').read(); t = split(d)
    if not t: return k, None
    for i, a in enumerate(t):
        e = next((x for x in t[i + 1:] if x > a), len(d)); r = d[a:e]
        u, used = armo.unpack(r); ok = u is not None and 0 <= len(r) - used < 64
        o = u if ok else r
        open(os.path.join(armo.SRC, 'bank', f'{k}_{i:04x}.bin'), 'wb').write(o)
        out.append(f'{k}_{i:04x} {a:07x} {len(r):7d} {"m%d" % r[0] if ok else "raw"} {len(o):7d} {o[:16].hex()}')
    return k, out

if __name__ == '__main__':
    os.makedirs(os.path.join(armo.SRC, 'bank'), exist_ok=True)
    ps = sorted(glob.glob(os.path.join(armo.SRC, 'pack0', '*.raw')))
    with Pool(8) as P: R = P.map(one, ps, 16)
    open(os.path.join(armo.SRC, 'bank.txt'), 'w').write('\n'.join('\n'.join(o) for k, o in R if o))
    print('banks', sum(1 for k, o in R if o), 'entries', sum(len(o) for k, o in R if o))
    rawno = [k for k, o in R if o is None and not os.path.exists(os.path.join(armo.SRC, 'pack0', k + '.bin'))]
    print('raw non-bank files', len(rawno), rawno[:60])
