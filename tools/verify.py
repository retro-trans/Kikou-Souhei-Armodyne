"""Check a built ISO against the source: re-extract it and compare.  verify.py ISO [--expect-original] [--text | --disc]   (--text takes seconds, --disc reads the whole image)
 - only the expected disc regions differ
 - every untouched pack-0 entry is unchanged; changed entries decompress
 - every script record resolves (through its own pointers and the \\x10 pool) to the text the build intended"""
import hashlib, json, os, struct, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
import armo, build, layout, sjis, vm
CH = 1 << 20
def hashes(p):
    """one digest per MiB; the source's list is cached in work/build"""
    with open(p, 'rb', buffering=0) as f, ThreadPoolExecutor(6) as P:
        fs = []
        while b := f.read(CH): fs.append(P.submit(lambda b: hashlib.blake2b(b, digest_size=16).hexdigest(), b)); len(fs) % 64 or fs[-60].result()
        return [x.result() for x in fs]
def differ(iso):
    c = os.path.join(armo.ROOT, 'work', 'build', 'source.hashes.json'); st = os.stat(armo.ISO); key = [st.st_size, st.st_mtime_ns]
    try: k, h = json.load(open(c)); assert k == key
    except (OSError, ValueError, AssertionError): h = hashes(armo.ISO); json.dump([key, h], open(c, 'w'))
    out = []
    with open(armo.ISO, 'rb') as x, open(iso, 'rb') as y:
        for i, (a, b) in enumerate(zip(h, hashes(iso))):
            if a == b: continue
            x.seek(i * CH); y.seek(i * CH); p, q = x.read(CH), y.read(CH)
            out += [i * 512 + s for s in range(512) if p[s * 2048:s * 2048 + 2048] != q[s * 2048:s * 2048 + 2048]]
    return out
def main():
    iso = sys.argv[1]; orig = '--expect-original' in sys.argv; R = build.load(); N = os.path.getsize(iso) // 2048; err = []
    assert os.path.getsize(iso) == os.path.getsize(armo.ISO)
    text_only, disc_only = '--text' in sys.argv, '--disc' in sys.argv; diff = [] if text_only else differ(iso)
    with open(iso, 'rb') as f:
        lba, size = armo.packs(f)[0]; ix = armo.index0(f); f0 = open(armo.ISO, 'rb'); l0, s0 = armo.packs(f0)[0]; i0 = armo.index0(f0)
        sl = {s for k in build.SLOTS for s in range(l0 + i0[k][0] // 2048, l0 + (i0[k][0] + i0[k][1] + 2047) // 2048)}
        m0 = armo.packs(f0)[2][0]; mv = {n: (m0 + o // 2048, m0 + (o + z + 2047) // 2048) for n, (o, z) in build.MOVIES.items()}
        ok = lambda s: s in sl or any(a <= s < b for a, b in mv.values()) or 590001 <= s < 590492 or s == 590628 or l0 <= s < l0 + (armo.N0 * 8 + 2047) // 2048 or build.TAIL <= s < build.TAIL_END
        bad = [s for s in diff if not ok(s)]; ch = [k for k in range(armo.N0) if ix[k] != i0[k]]
        if bad: err.append(f'unexpected sectors differ: {bad[:8]}')
        def get(k): f.seek(lba * 2048 + ix[k][0]); return f.read(ix[k][1])
        for k in ch:
            if ix[k][0] + ix[k][1] > size: err.append(f'entry {k:x} past pack end')
        f.seek(590001 * 2048); elf = f.read(1004488); raw = {k: get(k) for k in ch}
        if not text_only and not orig:                     # movies: bytes on disc are those movie.py wrote
            for n, (o, z) in build.MOVIES.items():
                p = f'{armo.ROOT}/work/build/movie/{n}.pss'; f.seek(m0 * 2048 + o); h = hashlib.blake2b()
                for _ in range(0, z, 1 << 22): h.update(f.read(min(1 << 22, z - _)))
                if h.digest() != hashlib.blake2b(open(p, 'rb').read()).digest(): err.append(f'movie {n} differs from the one built')
    if disc_only: print(f'{len(diff)} sectors differ, all in expected regions' if not err else '\n'.join(err)); return bool(err)
    cache = {}
    def data(fk):
        if fk in cache: return cache[fk]
        if fk == 'elf': d = elf
        elif fk in build.BANKS:
            b, e = build.BANKS[fk]
            if b not in raw: d = open(f'{armo.SRC}/bank/{b:04x}_{e:04x}.bin', 'rb').read()
            else: o = build.bank_ends(raw[b]); x = raw[b][o[e]:o[e + 1]]; u = armo.unpack(x)[0]; d = x if u is None or build.banks_method(b, e) == 0 else u
        else:
            k = int(fk[1:], 16); d = armo.unpack(raw[k])[0] if k in raw else open(f'{armo.SRC}/pack0/{k:04x}.bin', 'rb').read()
        cache[fk] = d; return d
    if not orig:                                           # pictures: each redrawn one is on the disc exactly as rendered
        P, B = build.pictures(); np = 0
        for k, p in P.items():
            np += 1
            if k not in raw or armo.unpack(raw[k])[0] != open(p, 'rb').read(): err.append(f'picture {k:x} is not the rendered one')
        for (b, e), p in B.items():
            build.BANKS['pic'] = b, e; np += 1
            if data('pic') != open(p, 'rb').read(): err.append(f'picture {b:x}_{e:x} is not the rendered one')
            cache.pop('pic')
        print(f'{np} pictures checked')
    blob = armo.unpack(raw[0])[0][build.POOL_OFF:] if 0 in raw else b''
    def text(d, o):
        if d[o] == 0x10: i = (d[o + 1] & 63) << 6 | d[o + 2] & 63; o = struct.unpack_from('<I', blob, 4 * i)[0]; d = blob
        return bytes(d[o:d.index(b'\0', o)])
    lists = {}
    for r in R:
        if r['kind'] == 'list' or r['kind'] == 'elist': lists.setdefault((r['file'], r.get('group')), []).append(r)
    where = {}
    for (fk, g), x in lists.items():                       # packed lists: position by ordinal in the source
        src = open(f'{armo.SRC}/bank/{build.BANKS[fk][0]:04x}_{build.BANKS[fk][1]:04x}.bin', 'rb').read() if fk != 'elf' else open(armo.SRC + '/SCPS_151.14', 'rb').read(); d = data(fk); add = 0 if fk != 'elf' else build.FOFF
        heads = {'6_36': [0x98, 0x68d8, 0x190e4], '8_db': [0x146]}.get(fk) or [g]
        for r in x:
            h = max(q for q in heads if q <= r['off']); n = src[h + add:r['off'] + add].count(0); o = h + add
            for _ in range(n): o = d.index(b'\0', o) + 1
            where[r['id']] = o
    # packed lists in the ELF are read by item number: every item up to the first empty one must still be there, also those we do not translate (song titles, icons)
    src = open(armo.SRC + '/SCPS_151.14', 'rb').read(); d = data('elf')
    for (fk, g), x in lists.items():
        if fk != 'elf': continue
        o = p = g + build.FOFF; n = 0; tr = {r['off'] + build.FOFF for r in x}
        while src[o] and (n == 0 or o % 8 or o - build.FOFF not in build.elf_refs()):
            e, q = src.index(b'\0', o), d.index(b'\0', p)
            if q == p or o not in tr and src[o:e] != d[p:q]: err.append(f'list {g:x}: item {n} is {bytes(d[p:q])!r}, not {src[o:e]!r}')
            o, p, n = e + 1, q + 1, n + 1
    good = 0; done = 0
    for r in R:
        want = sjis.enc(layout.fit(r, r['en'])) if r['en'] is not None and not orig else sjis.enc(r['jp']); d = data(r['file']); done += r['en'] is not None
        if r['kind'] == 'vm': P = [o + 4 + vm.s24(struct.unpack_from('<I', d, o)[0]) for o in r['refs']]
        elif r['kind'] in ('tab16', 'tab32'): P = [(o if r.get('base') is None else r['base']) + struct.unpack_from('<H' if r['kind'] == 'tab16' else '<I', d, o)[0] for o in r['refs']]
        elif r['id'] in where: P = [where[r['id']]]
        else: P = [r['off'] + (build.FOFF if r['file'] == 'elf' else 0)]
        for o in P:
            t = text(d, o)
            if t != want: err.append(f'{r["id"]}: {sjis.dec(t)!r} != {sjis.dec(want)!r}')
            else: good += 1
    print(f'{len(diff)} sectors differ, {len(ch)} index entries changed; {good} references resolve correctly over {len(R)} records ({done} English)'); print('\n'.join(err[:12]) or 'PASS', f'({len(err)} problems)'); return bool(err)
if __name__ == '__main__': sys.exit(main())
