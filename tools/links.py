"""links.py: the manual's link table (bank file 0006_0032).  u16 at 0 = offset of the page offset table; page block = records (x, y, w, h, target page, K) + u16 end mark."""
import os, struct
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(): return open(ROOT + '/work/source/bank/0006_0032.bin', 'rb').read()
def parse(d):
    e = struct.unpack_from('<H', d)[0]; T = struct.unpack_from(f'<{(len(d) - e) // 2}H', d, e); R = []
    for i in range(156):
        a = T[i + 1]; b = T[i + 2] if i + 2 < len(T) else e; n = (b - a - 2) // 12; assert (b - a - 2) % 12 == 0
        R.append(([list(struct.unpack_from('<6H', d, a + 12 * k)) for k in range(n)], struct.unpack_from('<H', d, b - 2)[0]))
    return R
def pack(R):
    o = bytearray(4); T = [0]
    for recs, end in R: T.append(len(o)); o += b''.join(struct.pack('<6H', *r) for r in recs) + struct.pack('<H', end)
    struct.pack_into('<H', o, 0, len(o)); return bytes(o) + struct.pack(f'<{len(T)}H', *T)
if __name__ == '__main__':
    d = load(); R = parse(d); print('round trip', pack(R) == d, len(d), 'ends', {e for _, e in R}, 'K', {tuple(r[5] for r in q[:2]) for q, _ in R}, {r[5] for q, _ in R for r in q[2:]})
    print('to glossary', [(f'{0x601 + i:04x}', f'{0x601 + r[4]:04x}') for i, (q, _) in enumerate(R) for r in q[2:] if r[4] > 131]); print(sum(len(q) - 2 for q, _ in R), 'links')
    for i in (0, 1, 131, 132, 0x4f): print(f'{0x601 + i:04x}', [(r[0], r[1], r[2], r[3], f'{0x601 + r[4]:04x}') for r in R[i][0]])
