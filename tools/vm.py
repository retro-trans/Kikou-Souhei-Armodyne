"""Script VM (interpreter 0x17ac00).  32-bit words, `acc` + stack.
 low nibble 1/2: (push) acc=imm28; 3/4: (push) float; 0: by bits 4-7:
 0,1 ALU (sub-op bits 8-15) | 2/3 (push) acc=&pc+rel24 | 4/5 (push) acc=next word | 6/7 (push) float word
 8 jmp 9 jz a jnz | b push, call  c call | e/f (push) syscall id=word>>8"""
import struct
ALU = {1:'neg',2:'not',3:'inv',8:'pct',9:'mul',0xa:'div',0xb:'mod',0xc:'shr',0xd:'shl',0xe:'sar',0xf:'sub',0x10:'add',0x11:'eq',0x12:'ne',0x13:'lt',0x14:'gt~',0x15:'gt',0x16:'ge',
       0x1b:'and',0x1c:'xor',0x1d:'or',0x1e:'land',0x1f:'lor',0x20:'inc',0x21:'dec',0x22:'enter',0x23:'leave',0x24:'pushlocal',0x25:'setlocal',0x26:'local',0x27:'setup',0x28:'ret',0x29:'wait'}
def s24(w): return (w >> 8) - ((w >> 31) << 24)
def words(d, lo, hi): return struct.unpack_from('<%dI' % ((hi - lo) // 4), d, lo)
def strrefs(d, lo, hi):
    """(word offset, target) for every address-load word"""
    for i, w in enumerate(words(d, lo, hi)):
        if w & 0xff in (0x20, 0x30):
            o = lo + 4 * i; yield o, o + 4 + s24(w)
def dis(d, lo, hi, text=None):
    o = lo
    while o < hi:
        w = struct.unpack_from('<I', d, o)[0]; n = o + 4; k = w & 15; t = w >> 4 & 15; imm = (w >> 4) - ((w >> 31) << 28)
        if k in (1, 2): s = f'{"push " if k==1 else ""}{imm}'
        elif k in (3, 4): s = f'{"push " if k==3 else ""}float {imm}'
        elif k: s = f'?? {w:08x}'
        elif t < 2: s = ALU.get(w >> 8 & 255, f'alu{w>>8&255:x}') + (f' {(w >> 16) - ((w >> 31) << 16)}' if w >> 16 else '')
        elif t in (2, 3): a = n + s24(w); s = f'{"push " if t==2 else ""}&{a:x}' + (f'  {text(a)!r}' if text and text(a) else '')
        elif t in (4, 5, 6, 7) and n + 4 <= len(d): s = f'{"push " if t in(4,6) else ""}{"i32" if t<6 else "f32"} {struct.unpack_from("<i" if t<6 else "<f", d, n)[0]}'; n += 4
        elif t in (8, 9, 10): s = ('jmp', 'jz', 'jnz')[t - 8] + f' {n + s24(w):x}'
        elif t in (11, 12): s = f'call {n + s24(w):x}'
        elif t in (14, 15): s = f'{"push " if t==14 else ""}SYS {w >> 8:x}'
        else: s = f'?? {w:08x}'
        yield o, w, s; o = n
