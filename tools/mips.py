"""EE (R5900) disassembly helpers for SCPS_151.14.  Load address 0x100000, file offset 0x1000.

  mips.py dump OUT                 whole .text, one line per instruction, with string/const notes
  mips.py fn ADDR                  the function containing ADDR (from the dump rules)
  mips.py refs ADDR [...]          code that builds ADDR (lui+lo or gp-relative) and data words
  mips.py callers ADDR [...]       jal sites
"""
import os, struct, sys
import capstone

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ELF = os.path.join(ROOT, 'work', 'source', 'SCPS_151.14')
BASE, FOFF, TEXT_END, FILE_END = 0x100000, 0x1000, 0x1d54b4, 0x1f40e0
IMG = open(ELF, 'rb').read()[FOFF:FOFF + FILE_END - BASE]
W = struct.unpack('<%dI' % (len(IMG) // 4), IMG[:len(IMG) // 4 * 4])
R = 'zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS64 | capstone.CS_MODE_LITTLE_ENDIAN)
NT = (TEXT_END - BASE) // 4
s16 = lambda x: (x & 0xffff) - ((x & 0x8000) << 1)

GP = 0x1f9e70   # crt0 at 1002c4: lui/addiu a0, then move gp, a0

def ins(a):
    w = W[(a - BASE) // 4]; op = w >> 26; rs, rt, rd = w >> 21 & 31, w >> 16 & 31, w >> 11 & 31
    if op == 0x1e: return f'lq {R[rt]}, {s16(w)}({R[rs]})'
    if op == 0x1f: return f'sq {R[rt]}, {s16(w)}({R[rs]})'
    if op == 0x1c: return f'mmi.{w&63:02x}.{w>>6&31:02x} {R[rd]}, {R[rs]}, {R[rt]}'
    if op == 0 and w & 63 == 0x18 and rd: return f'mult {R[rd]}, {R[rs]}, {R[rt]}'
    if w == 0: return 'nop'
    for x in md.disasm(struct.pack('<I', w), a): return f'{x.mnemonic} {x.op_str}'.replace('$', '')
    return f'.word 0x{w:08x}'

def cstr(a):
    o = a - BASE
    if not 0xd5500 <= o < len(IMG): return None
    e = IMG.find(b'\0', o, o + 80)
    if e - o < 3: return None
    try: s = IMG[o:e].decode('cp932')
    except UnicodeDecodeError: return None
    return s if all(c.isprintable() or c in '\r\n\t\u3000' for c in s) else None

def notes():
    """{address of low-half instruction: built address}"""
    out = {}; hi = {}
    for i in range(NT):
        w = W[i]; op = w >> 26; rs, rt = w >> 21 & 31, w >> 16 & 31; a = BASE + 4 * i
        if op == 0xf: hi[rt] = (w & 0xffff) << 16; continue
        if op in (9, 0xd, 0x19) or 0x1a <= op <= 0x1b or 0x1e <= op <= 0x3f:
            if rs == 28 and GP: out[a] = GP + s16(w)
            elif rs in hi: out[a] = hi[rs] + s16(w) if op != 0xd else hi[rs] | (w & 0xffff)
        if op in (8, 9, 0xa, 0xb, 0xc, 0xd, 0xe, 0x19, 0x1e) or 0x20 <= op <= 0x27 or op == 0x37: hi.pop(rt, None)
        elif op == 0 : hi.pop(w >> 11 & 31, None)
        if w == 0x03e00008: hi = {}
    return out

def dump(lo, hi, N=None):
    N = N or notes()
    for a in range(lo, hi, 4):
        t = ins(a); c = ''
        if a in N:
            s = cstr(N[a]); c = f'   ; {N[a]:06x}' + (f' {s!r}' if s else '')
        yield f'{a:06x}: {t}{c}'

def bounds(a):
    i = (a - BASE) // 4; s = i
    while s > 0 and W[s - 2] != 0x03e00008: s -= 1
    while W[s] == 0: s += 1
    e = i
    while e < NT and W[e] != 0x03e00008: e += 1
    return BASE + 4 * s, BASE + 4 * e + 8

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); c = sys.argv[1]
    if c == 'dump': open(sys.argv[2], 'w', encoding='utf-8').write('\n'.join(dump(BASE, TEXT_END)))
    elif c == 'fn':
        for a in sys.argv[2:]: print('\n'.join(dump(*bounds(int(a, 16)))), '\n')
    elif c == 'refs':
        N = notes()
        for t in sys.argv[2:]:
            t = int(t, 16); print(f'{t:06x}:', ' '.join(f'{a:06x}' for a, v in N.items() if v == t), '| data', ' '.join(f'{BASE+4*i:06x}' for i, w in enumerate(W) if w == t))
    elif c == 'callers':
        for t in sys.argv[2:]:
            j = 3 << 26 | int(t, 16) >> 2; print(t, ' '.join(f'{BASE+4*i:06x}' for i, w in enumerate(W[:NT]) if w == j))
