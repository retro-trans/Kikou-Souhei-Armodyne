"""Japanese text runs in every text file and the program, original disc vs. built disc.  coverage.py ISO [--list]
A run is 3+ characters of Shift-JIS holding kana.  Old strings stay in the file when the English is stored elsewhere;
they count as unreachable only if no pointer leads to them.  Every other run left in the built disc must be a documented skip (docs/coverage.md) or a bug."""
import collections, os, re, struct, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import armo, build, sjis, vm
C = rb'(?:[\x81-\x84\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])'
RUN = re.compile(rb'(?:' + C + rb'|[\x20-\x7e\n]){3,}')
def runs(d):
    out = []
    for m in RUN.finditer(d):
        try: s = m[0].decode('cp932')
        except UnicodeDecodeError: continue
        k = sum('\u3041' <= c <= '\u30fe' and c not in '・ー' for c in s); h = sum('\u4e00' <= c <= '\u9fff' for c in s)
        if k >= 2 and k + h >= .5 * len(s): out.append((m.start(), s))
    return out
def built(iso, files):
    with open(iso, 'rb') as f:
        lba = armo.packs(f)[0][0]; ix = armo.index0(f)
        def get(k): f.seek(lba * 2048 + ix[k][0]); return f.read(ix[k][1])
        banks = {b: get(b) for b in {v[0] for v in build.BANKS.values()}}
        f.seek(build.ELF_LBA * 2048); elf = f.read(1004488); r = {}
        for fk in files:
            if fk == 'elf': r[fk] = elf
            elif fk in build.BANKS:
                b, e = build.BANKS[fk]; o = build.bank_ends(banks[b]); x = banks[b][o[e]:o[e + 1]]; u = armo.unpack(x)[0]
                r[fk] = x if u is None or build.banks_method(b, e) == 0 else u
            else: r[fk] = armo.unpack(get(int(fk[1:], 16)))[0]
        r['pool'] = armo.unpack(get(0))[0][build.POOL_OFF:]
    return r
def live(d, rec):
    """offsets of old strings that some pointer in the built file still reaches: script operands (24-bit, relative to the operand end) and offset tables"""
    off = {r['off']: r for r in rec if r['kind'] in ('vm', 'tab16', 'tab32')}; hit = {}
    bases = {(r['kind'], r.get('base')) for r in rec if r['kind'] in ('tab16', 'tab32')}
    if any(r['kind'] == 'vm' for r in rec):
        for o in range(0, len(d) - 3, 4):
            w = struct.unpack_from('<I', d, o)[0]; t = o + 4 + vm.s24(w)
            if w & 0xff in (0x20, 0x30) and t in off: hit.setdefault(t, []).append(o)
    for k, base in bases:
        n, f = (2, '<H') if k == 'tab16' else (4, '<I')
        for r in rec:                                      # the whole table around the known slots
            if r['kind'] == k and r.get('base') == base:
                for o in r['refs']:
                    t = (o if base is None else base) + struct.unpack_from(f, d, o)[0]
                    if t in off and t == r['off'] : hit.setdefault(t, []).append(o)
    return hit
def main():
    R = build.load(); files = sorted({r['file'] for r in R}); A = built(armo.ISO, files); B = built(sys.argv[1], files); T = collections.Counter(); out = []
    print(f'{"file":6} {"records":>7} {"English":>7} {"JP runs before":>14} {"after":>5} {"unreachable":>11} {"left":>5}')
    for f in files + ['pool']:
        x = [r for r in R if r['file'] == f]; a, b = runs(A[f]), runs(B[f]); add = build.FOFF if f == 'elf' else 0; en = [r for r in x if r['en'] is not None]
        h = live(B[f], en) if f not in ('elf', 'pool') else {}
        dead = [(r['off'] + add, r['off'] + add + len(sjis.enc(r['jp']))) for r in en if r['kind'] in ('vm', 'tab16', 'tab32') and r['off'] not in h]
        left = [(o, s) for o, s in b if not any(p <= o < q or o <= p < o + 2 * len(s) for p, q in dead)]
        row = len(x), len(en), len(a), len(b), len(b) - len(left), len(left)
        for i, v in enumerate(row): T[i] += v
        if left or '--all' in sys.argv: print(f'{f:6} {row[0]:7} {row[1]:7} {row[2]:14} {row[3]:5} {row[4]:11} {row[5]:5}')
        for o, s in left: out.append(f'{f}:{o - add:x} {s[:70]!r}' + (f' <- {[hex(q) for q in h[o]][:3]}' if o in h else ''))
    print(f'{"total":6} {T[0]:7} {T[1]:7} {T[2]:14} {T[3]:5} {T[4]:11} {T[5]:5}')
    if '--list' in sys.argv: print('\n'.join(out))
if __name__ == '__main__': main()
