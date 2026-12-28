"""devmenu.py IN.iso OUT.iso FROM TO [FROM TO..]: private test copy in which pack-0 file FROM is replaced by file TO (hex numbers; index entries only).
"1e 49" makes the second mission (memory card work/build/cards/lanka) run the script of the final battle.  Never distribute the result."""
import os, shutil, struct, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import armo
def main():
    a, b, *p = sys.argv[1:]; p = [int(x, 16) for x in p]
    if not os.path.exists(b) or os.path.getmtime(b) < os.path.getmtime(a) or os.path.getsize(b) != os.path.getsize(a): shutil.copyfile(a, b)
    with open(a, 'rb') as g: src = armo.index0(g)
    with open(b, 'r+b') as f:
        ix = list(src); lba = armo.packs(f)[0][0]
        for x, y in zip(p[::2], p[1::2]): ix[x] = src[y]
        f.seek(lba * 2048); f.write(armo.crypt(b''.join(struct.pack('<II', *e) for e in ix), 1))
main()
