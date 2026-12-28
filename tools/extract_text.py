"""Extract every translatable string to work/source/script.json (Japanese: never commit).

Record: id, file, off, kind, jp, spk (character name when known), refs, room
 kind vm    : NUL string addressed by script words (opcode 0x20/0x30, rel24); refs = word offsets
      tab32 : u32 offset table entry relative to `base`;  refs = entry offsets
      tab16 : u16 offset table entry relative to `base`
      list  : NUL-separated list expanded at load time (0x179860); order matters, position does not
      field : fixed-size field inside a record; room = bytes including the NUL
      elf   : string in SCPS_151.14; refs = ('hi/lo' instruction address or data word address)
"""
import glob, json, os, re, struct, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import armo, vm, mips, sjis
S = armo.SRC; OUT = []
CTL = '\n\r\t' + ''.join(map(chr, range(1, 9))) + ''.join(map(chr, range(0xb, 0x1a)))
JP = re.compile('[\u3041-\u30ff\u4e00-\u9fff\uff01-\uff5e\u25a0-\u266f\u2460-\u2473]')
PAUSE = re.compile('[\u2025\u2026\u3001\u3002]')         # silent lines (dots and a full stop) in scripts and tables
BRANCH = {0x1e5b78, 0x1e5b98, 0x1f31e0, 0x1f31e8}     # executable strings whose address pair is split by a branch (no refs found)
rd = lambda p: open(os.path.join(S, p), 'rb').read()

def cs(d, o, lim=4096):
    e = d.find(b'\0', o, o + lim)
    return None if e < 0 else sjis.dec(bytes(d[o:e]))

def add(f, o, kind, jp, **k):
    if jp and (JP.search(jp) or kind in ('vm', 'tab16', 'tab32') and PAUSE.search(jp)): OUT.append(dict(id=f'{f}:{o:05x}', file=f, off=o, kind=kind, jp=jp, **{a: b for a, b in k.items() if b is not None}))

DB = rd('bank/0006_0036.bin')
def person(i):
    if i == -1 or not 0 <= i < 872: return None
    return cs(DB, 0xb6e4 + i * 0x40 + 2, 14)

def vmfile(f, d, lo, hi, tmax=1 << 30):
    n = len(d) // 4 * 4; W = {}
    for o, t in vm.strrefs(d, lo, min(hi, n)):
        if 0 < t < min(len(d), tmax) and (d[t - 1] == 0 or t == 4) and d[t]:
            s = cs(d, t)
            if s and (JP.search(s) or PAUSE.search(s)) and all(c >= ' ' or c in '\n\x01\x02\x03\x04\x05\x06\x07\x0b\x0c\x0d\x0e\x15\x16\x17\x18\x19' for c in s): W.setdefault(t, []).append(o)
    u = lambda o: struct.unpack_from('<I', d, o)[0]
    for t in sorted(W):
        o = W[t][0]; spk = use = None
        for j in range(o + 4, min(o + 48, n), 4):             # consuming syscall
            if u(j) & 0xef == 0xe0: use = u(j) >> 8; break
        if use == 0x62:                                          # nearest preceding SYS 63 with id 16390
            for j in range(o - 4, max(o - 120, lo), -4):
                if u(j) & 0xef == 0xe0 and u(j) >> 8 == 0x63 and u(j - 16) >> 4 == 16390:
                    w = u(j - 12); i = (w >> 4) - ((w >> 31) << 28); spk = person(i) or f'#{i}'; break
        add(f, t, 'vm', cs(d, t), refs=W[t], use=use, spk=spk)

def tab(f, d, base, tlo, thi, w, step=0, lo=0):
    seen = {}; lo = lo or thi
    for o in range(tlo, thi, step or w):
        v = int.from_bytes(d[o:o + w], 'little'); a = (o if base is None else base) + v
        if lo <= a < len(d) and d[a - 1] == 0 or a == lo: seen.setdefault(a, []).append(o)
    for a in sorted(seen): add(f, a, f'tab{w*8}', cs(d, a), refs=seen[a], base=base)

def lst(f, d, o, n):
    for i in range(n):
        s = cs(d, o); add(f, o, 'list', s, idx=i); o = d.index(b'\0', o) + 1

def field(f, d, o, stride, n, at, room, tag):
    for i in range(n):
        a = o + i * stride + at; s = cs(d, a, room); add(f, a, 'field', s, room=room, tag=tag, idx=i)

def main():
    d = rd('bank/0007_0020.bin'); f = '7_20'
    field(f, d, 0, 16, 0x2e, 0, 14, 'trait'); tab(f, d, 0x2e0, 0x2e2, 0x40e, 2)
    vmfile(f, d, 0x17c0, 0x1c5a0, 0x42da8); tab(f, d[:0x44850], 0x42da8, 0x42da8, 0x43098, 2); tab(f, d, 0x44850, 0x44850, 0x462c0, 4)
    d = DB; f = '6_36'
    tab(f, d, None, 0, 0x28, 2, 4, 0x2c)                    # region names, self-relative
    nm = next(i for i in range(200) if not struct.unpack_from('<I', d, 0x3a20 + i * 0x90)[0])
    t = 0x3a20 + nm * 0x90 + 4; e = t
    while struct.unpack_from('<I', d, e)[0]: e += 4
    tab(f, d, 0x3a20, t, e, 4, 4, 0x3a20 + struct.unpack_from('<I', d, t)[0])   # victory / defeat conditions
    lst(f, d, 0x98, 0xaa); lst(f, d, 0x68d8, 0x13c); lst(f, d, 0x190e4, 0x2e2)
    field(f, d, 0xea0, 0x80, 87, 0, 20, 'event'); field(f, d, 0xea0, 0x80, 87, 0x18, 0x68, 'eventdesc')
    field(f, d, 0x3a20, 0x90, nm, 8, 32, 'mission'); field(f, d, 0x3a20, 0x90, nm, 0x28, 0x50, 'missiondesc')
    field(f, d, 0xb6e4, 0x40, 872, 2, 14, 'person'); field(f, d, 0x23500, 0x20, 32, 0, 12, 'terrain')
    vmfile('8_db', rd('bank/0008_00db.bin'), 0x1c8, 1 << 30)
    d = rd('bank/0008_00db.bin'); lst('8_db', d, 0x146, 13)
    d = rd('bank/0007_0010.bin'); tab('7_10', d, None, 0, 0x42c, 2, 6, 0x42e)      # database entry names
    for k in range(0x13, 0x23): d = rd(f'bank/000b_{k:04x}.bin'); vmfile(f'b_{k:02x}', d, 0, len(d))
    d = rd('bank/000b_0000.bin'); f = 'b_00'
    field(f, d, 0xc, 0x30, 15, 0, 0x20, 'rule'); tab(f, d, 0, 0x2dc, 0x31c, 4)
    for o in struct.unpack_from('<9I', d, 0x488): field(f, d, o, 1, 1, 0, 32, 'maptitle'); field(f, d, o, 1, 1, 32, 32, 'mapsys')
    for p in sorted(glob.glob(os.path.join(S, 'pack0', '00*.bin'))):
        k = int(os.path.basename(p)[:4], 16)
        if 0xd <= k <= 0xcf: d = open(p, 'rb').read(); vmfile(f'e{k:02x}', d, 0, len(d))
    # executable
    img = mips.IMG; N = {}
    for a, v in mips.notes().items(): N.setdefault(v, []).append(a)
    for i, w in enumerate(mips.W):
        if 0x1d5500 <= w < 0x1f40e0: N.setdefault(w, []).append(0x100000 + 4 * i)
    img = img[:0xf3900]; o = 0xe3c90; prev = head = None        # before 1e3c90: codec tables, kana maps, vtables
    while o < len(img):
        if img[o] == 0: o += 1; continue
        s = cs(img, o); e = img.find(b'\0', o); e = len(img) if e < 0 else e; v = 0x100000 + o
        if not s or not all(c >= ' ' or c in CTL for c in s) or len(s) < 2 and not JP.search(s): prev = None; o = e + 1; continue
        cont = prev == o and (o % 8 or v not in N)            # no padding before it: item of a packed list
        if not cont: head = v
        if v >= 0x1e8390 and v < 0x1f3130: o = e + 1; continue        # code tables
        if cont or v in N or v in BRANCH or sum('\u3041' <= c <= '\u9fff' for c in s) > 2:
            k = 'elist' if cont or img[e + 1:e + 2] != b'\0' and (e + 1) % 8 else 'elf'
            add('elf', v, k, s, refs=N.get(v, []), room=(e - o + 8) // 8 * 8 if k == 'elf' else e - o + 1, group=head if k == 'elist' else None)
        prev = e + 1; o = e + 1
    json.dump(OUT, open(os.path.join(S, 'script.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    import collections
    c = collections.Counter(); ch = collections.Counter()
    for r in OUT:
        g = (r['file'] if r['file'][0] != 'e' or r['file'] == 'elf' else 'events', r.get('tag') or r['kind']); c[g] += 1; ch[g] += len(r['jp'])
    for g in c: print(*g, c[g], ch[g])
    print('total', len(OUT), 'chars', sum(ch.values()), 'unique', len({r['jp'] for r in OUT}))
if __name__ == '__main__': main()
