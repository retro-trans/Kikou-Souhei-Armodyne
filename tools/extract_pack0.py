"""Extract pack 0 to work/source/pack0/NNNN.raw plus NNNN.bin (decompressed) and an index listing."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import armo
o = os.path.join(armo.SRC, 'pack0'); os.makedirs(o, exist_ok=True)
with open(armo.ISO, 'rb') as f, open(os.path.join(armo.SRC, 'pack0.txt'), 'w') as L:
    lba, size = armo.packs(f)[0]; ix = armo.index0(f)
    for i, (a, n) in enumerate(ix):
        f.seek(lba * 2048 + a); d = f.read(n); open(f'{o}/{i:04x}.raw', 'wb').write(d)
        u, used = armo.unpack(d)
        # accept only when the packed stream really ends where the file does (alignment padding allowed)
        ok = u is not None and 0 <= n - used < 64
        if ok: open(f'{o}/{i:04x}.bin', 'wb').write(u)
        L.write(f'{i:04x} {a:09x} {n:8d} {"m%d %8d" % (d[0], len(u)) if ok else "raw        -"} {(u if ok else d)[:16].hex()}\n')
