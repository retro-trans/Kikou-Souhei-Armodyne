"""menus.py: every fixed-width list box in the ELF (calls to 0x109d68: a1 = width, a3 = row height) with the entry tables given to it
(0x10a9d8: 12-byte entries, string pointer first); prints the widest English entry against the box."""
import os, re, struct, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import armo, build, fontw
L = [l.rstrip() for l in open(armo.SRC + '/elf.asm', encoding='utf-8')]; d = open(armo.SRC + '/SCPS_151.14', 'rb').read(); u = lambda a: struct.unpack_from('<I', d, a - 0xff000)[0]
T = {int(r['id'][4:], 16): r['en'] for r in build.load() if r['file'] == 'elf' and r['en']}; box = None
for i, l in enumerate(L):
    m = re.search(r'jal (0x109d68|0x10a9d8)$', l)
    if not m: continue
    if m[1] == '0x109d68':
        near = [x for x in L[max(0, i - 14):i + 2] if re.search(r' a1, ', x)]; k = re.search(r'zero, (-?0x[0-9a-f]+|\d+)$', near[-1]) if near else None
        box = (l[:6], int(k[1], 0) if k else None); print(f'{l[:6]} box width {box[1]}' + ('' if k else '  ' + (near[-1][8:] if near else '?')))
    else:
        t = [re.search(r'; ([0-9a-f]{6})', x) for x in L[max(0, i - 8):i + 2] if re.search(r'addiu a1, ', x)]; t = [x for x in t if x]
        if not t: print('   ', l[:6], 'table ?'); continue
        a = int(t[-1][1], 16); E = []
        while len(E) < 40 and 0x1d0000 < u(a) < 0x1f8000 and u(a) != 0x1f3c50: E.append(T.get(u(a), '?')); a += 12
        w = [(fontw.width(e, 0), e) for e in E]; b = max(w, default=(0, '')); print('   ', l[:6], 'table', t[-1][1], len(E), 'entries, widest', b, 'OVER' if box and box[1] and b[0] > box[1] else '')
