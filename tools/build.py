"""Build the English disc.

  build.py [--out ISO] [--baseline] [--limit KIND:PX ...]

Reads work/source/script.json (Japanese, local only) and work/translation/en/*.en.json ({id: English}).
Rebuilds text resources with relocated strings, re-packs them, writes changed pack-0 files into the
unused tail of the disc and re-encrypts the pack-0 index.  Everything else stays byte-identical.
--baseline rebuilds and re-packs every text file with the original text (pipeline check).
"""
import argparse, glob, hashlib, json, os, shutil, struct, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ProcessPoolExecutor
import armo, sjis, fontw, asm, layout
OUT = os.path.join(armo.ROOT, 'work', 'output', 'Armodyne_EN.iso'); EN = os.path.join(armo.ROOT, 'work', 'translation', 'en')
SLOTS = [0xca, 0xcd, 0xce, *range(0x601, 0x74f)]
TAIL, TAIL_END = 1034652, 1046900            # free sectors (all zero); the UDF anchor is at 1046943
ELF_LBA, FOFF = 590001, 0x1000 - 0x100000
POOL, POOL_OFF, HEAP = 0xe73b00, 0xa2a50, 0x1859a0 - 0x14   # heap base is built at 0x18598c
JOINS = (0x10871c, 0x108728, 0x108ba8, 0x108c60, 0x108f3c, 0x108fc0, 0x1098e4, 0x1098f0, 0x114198, 0x117a7c, 0x117aac, 0x118780, 0x118804, 0x1189cc, 0x119108, 0x14ca00,
         0x14d730, 0x14d7d0, 0x150a14, 0x1cb5ec, 0x1cc0d4, 0x1cc140, 0x1cc1a8, 0x1cc8e0, 0x1ccd80, 0x1cd560, 0x1cd598, 0x1ce290,
         0x114140, 0x117bf4, 0x117c40, 0x15206c)
CAVE, CAVE_END = 0x11c148, 0x11c2a8          # unreferenced constructor
BANKS = {'6_36': (6, 0x36), '7_20': (7, 0x20), '7_10': (7, 0x10), '8_db': (8, 0xdb), 'b_00': (0xb, 0)}
for k in range(0x13, 0x23): BANKS[f'b_{k:02x}'] = (0xb, k)

class Pool:
    """Long strings for fixed-size places: `\\x10 hi lo` in the text jumps here (hook at 0x178f5c)."""
    def __init__(s): s.ix = {}; s.items = []
    def esc(s, b):
        if b not in s.ix: s.ix[b] = len(s.items); s.items.append(b)
        i = s.ix[b]; assert i < 4096; return bytes([0x10, 0x40 | i >> 6, 0x40 | i & 63])
    def blob(s):
        o = 4 * len(s.items); t = b''; d = b''
        for b in s.items: t += struct.pack('<I', o + len(d)); d += b + b'\0'
        return t + d

MOVIES = {2: (0x3bd1000, 155779076), 3: (0xd061800, 169263108)}   # offset in pack 2, size: movies with burned-in subtitles, redone by movie.py
def load():
    R = json.load(open(armo.SRC + '/script.json', encoding='utf-8')); T = {}
    for p in sorted(glob.glob(EN + '/*.en.json')):
        for k, v in json.load(open(p, encoding='utf-8')).items():
            assert k not in T, f'{k} translated twice ({p})'; T[k] = v
    ids = {r['id'] for r in R}; bad = [k for k in T if k not in ids]; assert not bad, bad[:5]
    by = {}
    for r in R:
        if r['id'] in T: by.setdefault(r['jp'], T[r['id']])
    for r in R: r['en'] = T.get(r['id'], by.get(r['jp']))
    return R

def group(R):
    g = {}
    for r in R: g.setdefault(r['file'], []).append(r)
    return g

def patch_refs(d, r, t):
    for o in r['refs']:
        if r['kind'] == 'vm': w = struct.unpack_from('<I', d, o)[0]; struct.pack_into('<I', d, o, ((t - o - 4) & 0xffffff) << 8 | w & 0xff)
        else:
            b = o if r.get('base') is None else r['base']; v = t - b
            if r['kind'] == 'tab16': assert 0 <= v < 65536, (r['id'], hex(v)); struct.pack_into('<H', d, o, v)
            else: struct.pack_into('<I', d, o, v)

def packed(d, rs, room, pool, rep):
    """NUL-separated list in a fixed area: longest items move to the pool until the rest fits."""
    it = [(r, r['b']) for r in rs]; b = [x for _, x in it]
    while sum(len(x) + 1 for x in b) > room:
        i = max(range(len(b)), key=lambda i: len(b[i]) if b[i][:1] != b'\x10' else 0)
        assert len(b[i]) > 3, rs[0]['id']; b[i] = pool.esc(b[i])
    return b

def lists(d, spec, R, pool):
    """spec: (offset, count, end)"""
    m = {r['off']: r for r in R}
    for o0, n, end in spec:
        o = o0; items = []
        for i in range(n): e = d.index(b'\0', o); r = m.get(o); items.append(dict(id=hex(o), b=r['b'] if r else bytes(d[o:e]))); o = e + 1
        tail = bytes(d[o:end]) if d[o] == 0xff else b''; tail = tail[:1]
        b = packed(d, items, end - o0 - len(tail), pool, None); z = b''.join(x + b'\0' for x in b) + tail
        d[o0:end] = z + bytes(end - o0 - len(z))

def build_file(f, d, rs, pool, same):
    d = bytearray(d); rel = [r for r in rs if r['kind'] in ('vm', 'tab16', 'tab32') and r['ch']]
    if f == '6_36': lists(d, [(0x98, 0xaa, 0xca0), (0x68d8, 0x13c, 0x9064), (0x190e4, 0x2e2, 0x1ea04)], [r for r in rs if r['kind'] == 'list'], pool)
    if f == '8_db': lists(d, [(0x146, 13, 0x1c8)], [r for r in rs if r['kind'] == 'list'], pool)
    for r in rs:
        if r['kind'] == 'field' and r['ch']:
            b = r['b'] if len(r['b']) < r['room'] else pool.esc(r['b']); d[r['off']:r['off'] + r['room']] = b.ljust(r['room'], b'\0')
    free = []
    if f in ('7_20', '6_36'):                              # resident all game (or 16-bit offsets): reuse the old text areas
        for r in sorted(rel, key=lambda r: r['off']):
            n = len(sjis.enc(r['jp'])) + 1
            if free and free[-1][1] == r['off']: free[-1][1] += n
            else: free.append([r['off'], r['off'] + n])
    at = {}
    if f == '7_20' and len(d) % 4: d += bytes(-len(d) % 4)
    for r in sorted(rel, key=lambda r: ({'tab16': 0, 'tab32': 1, 'vm': 2}[r['kind']], -len(r['b']))):
        b = r['b'] + b'\0'; k = (r['kind'] if r['kind'] != 'vm' else '', b); lo = r.get('base') or 0
        if k not in at:
            c = None
            for x in free:
                if x[1] - x[0] >= len(b) and x[0] >= lo and (r['kind'] != 'tab16' or x[0] - lo < 0xff00 - len(b)) and (c is None or x[1] - x[0] < c[1] - c[0]): c = x
            if c: at[k] = c[0]; d[c[0]:c[0] + len(b)] = b; c[0] += len(b)
            else:
                if r['kind'] == 'tab16' and len(d) - lo > 0xff00:      # out of 16-bit reach: a 3-byte pool reference always fits
                    b = pool.esc(r['b']) + b'\0'; c = next(x for x in free if x[1] - x[0] >= 4 and lo <= x[0] < lo + 0xff00); at[k] = c[0]; d[c[0]:c[0] + 4] = b; c[0] += 4
                else: at[k] = len(d); d += b
        patch_refs(d, r, at[k])
    if rel and len(d) % 4: d += bytes(-len(d) % 4)
    return bytes(d)

REFS = set()
def elf_refs():
    """Every address the code or the data tables of the original ELF point at."""
    if not REFS: import mips; REFS.update(mips.notes().values()); REFS.update(w for w in mips.W if 0x1d5500 <= w < 0x1f40e0)
    return REFS

def build_elf(rs, pool):
    d = bytearray(open(armo.SRC + '/SCPS_151.14', 'rb').read()); g = {}
    for r in rs:
        if r['kind'] == 'elist': g.setdefault(r['group'], []).append(r); continue
        if not r['ch']: continue
        o = r['off'] + FOFF; b = r['b'] if len(r['b']) < r['room'] else pool.esc(r['b']); d[o:o + r['room']] = b.ljust(r['room'], b'\0')
    for a, x in g.items():
        if not any(r['ch'] for r in x): continue
        # items between translated ones may be plain ASCII/icons: take the whole contiguous run
        o0 = a + FOFF; end = max(r['off'] + FOFF + r['room'] for r in x)
        while d[end] and (end % 8 or end - FOFF not in elf_refs()): end = d.index(b'\0', end) + 1        # the list goes on with items we do not translate (song titles, icons)
        m = {r['off'] + FOFF: r for r in x}; o = o0; it = []
        while o < end: e = d.index(b'\0', o); r = m.get(o); it.append(dict(id=hex(o), b=r['b'] if r else bytes(d[o:e]))); o = e + 1
        z = b''.join(y + b'\0' for y in packed(d, it, end - o0, pool, None)); assert z.count(b'\0') == bytes(d[o0:end]).count(b'\0'); d[o0:end] = z + bytes(end - o0 - len(z))
    return d

EVBUF = 0x6a00 + 0x10000
def event_buffer(d):
    """Event scripts unpack into a fixed area at the end of a 0x1a208-byte block (allocated at 0x10d18c): add 64 KB."""
    o = 0x10d18c + FOFF; assert struct.unpack_from('<I', d, o)[0] == 0x3c040001; struct.pack_into('<I', d, o, 0x3c040002)

def hooks(d, blob):
    def put(a, lines, end=None):
        b = asm.asm(lines, a); assert end is None or a + len(b) <= end; d[a + FOFF:a + FOFF + len(b)] = b; return a + len(b)
    def expect(a, w): v = struct.unpack_from('<I', d, a + FOFF)[0]; assert v == w, (hex(a), hex(v))
    n = (len(blob) + 0xffff) & ~0xffff or 0x10000                  # heap base moves up by whole 64 KB steps
    expect(0x18598c, 0x3c0f00e7); struct.pack_into('<I', d, 0x18598c + FOFF, 0x3c0f00e7 + (n >> 16))
    A = CAVE; L = {}
    def sub(name, lines): nonlocal A; L[name] = A; A = put(A, lines, CAVE_END)
    sub('res', ['lbu t7, 0(t8)', 'addiu t6, zero, 0x10', 'bne t7, t6, ret', 'lbu t7, 1(t8)', 'lbu t6, 2(t8)', 'andi t7, t7, 0x3f', 'sll t7, t7, 6',
                'andi t6, t6, 0x3f', 'or t7, t7, t6', 'sll t7, t7, 2', f'lui t6, {POOL >> 16}', f'ori t6, t6, {POOL & 0xffff}', 'addu t7, t6, t7', 'lw t7, 0(t7)',
                'jr ra', 'addu t8, t6, t7', 'ret:', 'jr ra', 'nop'])
    sub('nc', ['move t9, ra', f'jal {L["res"]}', 'nop', 'move ra, t9', 'move s0, t8', 'jr ra', 'lbu s1, 0(s0)'])
    sub('sp', ['move t9, ra', f'jal {L["res"]}', 'move t8, a1', 'move ra, t9', 'jr ra', 'sw t8, 4(sp)'])
    sub('arg', ['move t9, ra', f'jal {L["res"]}', 'nop', 'move ra, t9', 'move t6, t8', 'jr ra', 'sll t7, a3, 1'])
    sub('load', ['addiu sp, sp, -0x10', 'sd ra, 0(sp)', f'lui a0, {POOL >> 16}', f'ori a0, a0, {POOL & 0xffff}', f'lui a1, {POOL_OFF >> 16}', f'ori a1, a1, {POOL_OFF & 0xffff}',
                 'addu a1, s0, a1', f'lui a2, {len(blob) >> 16}', f'jal {0x1867c8}', f'ori a2, a2, {len(blob) & 0xffff}', 'ld ra, 0(sp)', 'move a0, s0', f'j {0x177e40}', 'addiu sp, sp, 0x10'])
    expect(0x178f5c, 0x8c900000); expect(0x178f60, 0x92110000); put(0x178f5c, [f'jal {L["nc"]}', 'lw t8, 0(a0)'])
    expect(0x17a3d0, 0xafa50004); expect(0x17a3d4, 0xafa60008); put(0x17a3d0, [f'jal {L["sp"]}', 'sw a2, 8(sp)'])
    expect(0x17a218, 0xdd0e0000); expect(0x17a21c, 0x00077840); put(0x17a218, [f'jal {L["arg"]}', 'ld t8, 0(t0)'])
    # plain copies (strcpy) whose end pointer is used to append more text: a pooled string there would hide everything after it, so copy its full text.
    # (the "There is suspended data" popup lost its two choices this way and crashed)
    sub('cpy', ['move t9, ra', f'jal {L["res"]}', 'move t8, a1', 'move ra, t9', f'j {0x186a84}', 'move a1, t8'])
    for a in JOINS: expect(a, 0x0c000000 | 0x186a84 >> 2); struct.pack_into('<I', d, a + FOFF, 0x0c000000 | L['cpy'] >> 2)
    expect(0x109848, 0x0c000000 | 0x186a84 >> 2); struct.pack_into('<I', d, 0x109848 + FOFF, 0x0c000000 | L['cpy'] >> 2)      # popup text: end pointer kept in the struct
    expect(0x106690, 0x240f0001); struct.pack_into('<I', d, 0x106690 + FOFF, 0x240f0000)      # dialogue letter spacing 1 -> 0
    # save headers: the name field (+0x10) has 32 bytes.  The original stores the captain's name there in two-byte letters and rejects anything else as
    # "Corrupted"; one-byte names need neither, so copy it as it is and only check that the field ends with a zero (old saves still pass)
    expect(0x110840, 0x26050010); put(0x110840, ['addiu a0, s0, 0x10', 'nop', 'jal 0x186a84', 'move a1, s1'])
    expect(0x110a44, 0x24840010); put(0x110a44, ['lbu v0, 0x2f(a0)', 'sltiu v0, v0, 1', 'nop'])
    # team save title on the memory card: names there must be two-byte letters, so append the name through the converter (as the captain's title does)
    sub('team', ['addiu sp, sp, -0x20', 'sd ra, 0(sp)', 'sw a3, 8(sp)', 'sw zero, 0xc(sp)', 'jal 0x17a444', 'addiu a3, sp, 0xc', 'lw a0, 8(sp)', 'move a1, v0', 'jal 0x1791b4', 'addiu a2, zero, 1',
                 'ld ra, 0(sp)', 'jr ra', 'addiu sp, sp, 0x20'])
    expect(0x10be0c, 0x0c05e911); put(0x10be0c, [f'jal {L["team"]}'])
    # battle scene: modifier labels ("Terrain -2") sit in 90-pixel boxes 100 apart, with a full-width space on the outer side
    expect(0x1d6338, 0x0012005a); struct.pack_into('<H', d, 0x1d6338 + FOFF, 96)
    for a, old, new in ((0x1e3630, b'\x81\x40%s\x0b%s%-d\r', b'%s\x0b%s%-d\r'), (0x1e3640, b'%s\x0b%s%-d\x81\x40\r', b'%s\x0b%s%-d\r')):
        assert d[a + FOFF:a + FOFF + len(old)] == old, d[a + FOFF:a + FOFF + 16]; d[a + FOFF:a + FOFF + len(old)] = new.ljust(len(old), b'\0')
    # ... and rest with their centres at x 40 / 600; without those spaces they rest 20 pixels further in (they move 10 pixels a frame)
    expect(0x12f070, 0x24050064); struct.pack_into('<H', d, 0x12f070 + FOFF, 124)      # Database menu 100 -> 124 pixels wide ("World Affairs")
    expect(0x101d28, 0x31ef0001); struct.pack_into('<I', d, 0x101d28 + FOFF, 0x240f0001)      # automatic line breaks: always at the last space (the engine's own word-wrap flag, off in most boxes)
    # ... it breaks at +0xc24, which the engine clears at a line end but not when it only flushes what is on the line: a stale value made the letter count negative
    expect(0x10207c, 0x11e0001e); struct.pack_into('<I', d, 0x10207c + FOFF, 0x11e0001d)
    # dialogue is flushed letter by letter, so a word that does not fit has to be seen before it starts: at a space, measure the next word (names included)
    # and turn the space into a line break; on the last line that means the usual wait for the button, and the text goes on after the space
    put(0x120884, ['addiu t7, zero, 0x20', 'beq a1, t7, space', 'nop', 'j 0x101c4c', 'nop', 'space:', 'addiu sp, sp, -0x50', 'sd ra, 0x10(sp)', 'sd s0, 0x18(sp)', 'sd s1, 0x20(sp)', 'sd s2, 0x28(sp)',
        'lw t7, 0xc28(a0)', 'lw t6, 0xc2c(a0)', 'lbu t5, 0xc41(a0)', 'lw t4, 0(a2)', 'sw t7, 0x38(sp)', 'sw t6, 0x3c(sp)', 'sw t5, 0x40(sp)', 'sw t4, 0(sp)', 'move s0, a0', 'move s1, a2', 'move s2, zero',
        'loop:', 'move a0, s0', 'jal 0x101978', 'move a1, sp', 'addiu t7, zero, 3', 'bne v0, t7, letter', 'sltiu t7, v0, 0x21', 'move a0, s0', 'move a1, sp', 'jal 0x1025ec', 'addiu a2, zero, 3', 'b loop', 'nop',
        'letter:', 'bnez t7, done', 'move a1, v0', 'lbu a2, 0xc42(s0)', 'jal 0x1017c8', 'lw a0, 0x1c(s0)', 'b loop', 'addu s2, s2, v0',
        'done:', 'lw t7, 0x38(sp)', 'lw t6, 0x3c(sp)', 'lw t5, 0x40(sp)', 'sw t7, 0xc28(s0)', 'sw t6, 0xc2c(s0)', 'sb t5, 0xc41(s0)', 'addiu a1, zero, 0x20', 'lbu a2, 0xc42(s0)', 'jal 0x1017c8', 'lw a0, 0x1c(s0)',
        'lh t6, 0xc(s0)', 'addu s2, s2, v0', 'lh t7, 8(s0)', 'addu s2, s2, t6', 'slt t7, t7, s2', 'beqz t7, draw', 'addiu a1, zero, 0x20', 'addiu a1, zero, 0xa', 'draw:', 'move a0, s0', 'jal 0x101c4c', 'move a2, s1',
        'addiu t7, zero, 1', 'bne v0, t7, out', 'nop', 'lw s4, 0(s1)', 'addiu v0, zero, 2', 'out:', 'ld ra, 0x10(sp)', 'ld s0, 0x18(sp)', 'ld s1, 0x20(sp)', 'ld s2, 0x28(sp)', 'jr ra', 'addiu sp, sp, 0x50'], 0x1209c4)
    expect(0x1068d4, 0x0c040713); put(0x1068d4, ['jal 0x120884'])
    for a, old, new in ((0x1e4550, b'FamilyName', b'Family Name'), (0x1e70a8, b'VersusMode', b'Versus Mode'), (0x1e7058, b'ItemStock', b'Item Stock')):       # the game's own English tabs
        assert d[a + FOFF:a + FOFF + 12] == old.ljust(12, b'\0'); d[a + FOFF:a + FOFF + 12] = new.ljust(12, b'\0')
    # battle turn order: name tags rest at x 510 (490 for the acting side) instead of 560 / 540, so "NAS Soldier A" keeps its letter on screen
    for a, old, new in ((0x13a4f4, 0x24120028, 60), (0x13a4f8, 0x24130258, 580), (0x139bc4, 0x240c0230, 510), (0x139bcc, 0x240c021c, 490)):
        expect(a, old); struct.pack_into('<I', d, a + FOFF, old & 0xffff0000 | new)
    expect(0x100430, 0x0c05df90); put(0x100430, [f'jal {L["load"]}'])

def name_entry(d):
    """Captain/team name entry: open on the ABC page, store plain one-byte letters (12 instead of 6 wide ones).
    Code goes into constructors/destructors nothing refers to: 11d918, 11db28, 11da30, 11dc40."""
    def put(a, lines, end): b = asm.asm(lines, a); assert a + len(b) <= end, hex(a + len(b)); d[a + FOFF:a + FOFF + len(b)] = b
    def was(a, *w): assert struct.unpack_from('<%dI' % len(w), d, a + FOFF) == w, hex(a)
    for t in (0x1d5be8, 0x1d5bf8): x, y = struct.unpack_from('<2I', d, t + FOFF); struct.pack_into('<2I', d, t + FOFF, y, x)       # tab order: ABC, kana, kanji
    o = 0x1f31d8 + FOFF; assert d[o:o + 6] == b'%s\xa5%s\0'; d[o + 2] = 0x20                 # "given family" with a space
    o = 0x1f31d0 + FOFF; assert d[o:o + 8] == b'%c\xa5%s\0\0\0'; d[o:o + 8] = b'%c. %s\0\0'    # recruits made at random: "X. Miller" (at most 11 letters, the field holds 13)
    # insert: wide A-Z a-z 0-9 and space become ASCII
    was(0x11d4ec, 0x8e2e0060, 0x01ee7823); put(0x11d4ec, ['j 0x11db28', 'nop'], 0x11d4f4)
    put(0x11db28, ['lw t5, 0x60(s1)', 'lh t4, 0x5c(s1)', 'addiu t6, s0, -0x8000', 'addiu t6, t6, -0x24f', 'sltiu t7, t6, 10', 'bnez t7, put', 'addiu t8, t6, 0x30',
        'addiu t6, t6, -0x11', 'sltiu t7, t6, 26', 'bnez t7, put', 'addiu t8, t6, 0x41', 'addiu t6, t6, -0x21', 'sltiu t7, t6, 26', 'bnez t7, put', 'addiu t8, t6, 0x61',
        'ori t7, zero, 0x8140', 'beq s0, t7, put', 'addiu t8, zero, 0x20', 'sltiu t7, s0, 0x100', 'bnez t7, put', 'move t8, s0',
        'addiu t7, t5, 2', 'slt t7, t4, t7', 'bnez t7, full', 'move t6, t5', 'j 0x11d4f4', 'subu t7, t4, t5', 'full:', 'j 0x11d524', 'nop', 'put:', 'j 0x11da30', 'nop'], 0x11dbb4)
    put(0x11da30, ['slt t7, t5, t4', 'beqz t7, 0x11d524', 'addu a1, s1, t5', 'move s0, t8', 'addiu a0, a1, 0xd', 'subu a2, t4, t5', 'addiu a2, a2, -1', 'jal 0x1867a8', 'addiu a1, a1, 0xc',
        'lw t5, 0x60(s1)', 'lh t4, 0x5c(s1)', 'addu t7, s1, t5', 'sb s0, 0xc(t7)', 'addiu t5, t5, 1', 'sw t5, 0x60(s1)', 'addu t4, s1, t4', 'j 0x11d564', 'sb zero, 0xc(t4)'], 0x11da80)
    # delete: one character of one or two bytes
    was(0x11d370, 0x29cf0002); put(0x11d370, ['j 0x11d918', 'nop'], 0x11d378)
    put(0x11d918, ['lw t5, 0x60(s1)', 'beqz t5, none', 'move t6, zero', 'loop:', 'addu t7, s1, t6', 'lbu t7, 0xc(t7)', 'move t4, t6', 'xori t7, t7, 0x20', 'addiu t7, t7, -0xa1', 'sltiu t7, t7, 0x2f',
        'addiu t6, t6, 1', 'addu t6, t6, t7', 'slt t7, t6, t5', 'bnez t7, loop', 'nop', 'sw t4, 0x60(s1)', 'addu a0, s1, t4', 'addiu a0, a0, 0xc', 'addu a1, s1, t5', 'jal 0x186a84', 'addiu a1, a1, 0xc',
        'j 0x11d564', 'nop', 'none:', 'j 0x11d570', 'move v0, zero'], 0x11d9a4)
    # captain's names: 10 letters each, so that "given family" fits the 64-byte save title in two-byte letters
    for t in (0x11da0c, 0x11dc1c): was(t, 0x2405000c); struct.pack_into('<I', d, t + FOFF, 0x2405000a)
    # the field is drawn with fixed 9 px letters (0e 40), which is what its cursor counts in
    was(0x11d8e8, 0x25c6000c, 0x2405000b); put(0x11d8e8, ['jal 0x11dc40', 'addiu a2, t6, 0xc'], 0x11d8f0)
    put(0x11dc40, ['lui t5, 0x11', 'ori t5, t5, 0xdc78', 'ori t7, zero, 0x400e', 'sh t7, 0(t5)', 'loop:', 'lbu t7, 0(a2)', 'addiu a2, a2, 1', 'sb t7, 2(t5)', 'bnez t7, loop', 'addiu t5, t5, 1',
        'lui a2, 0x11', 'ori a2, a2, 0xdc78', 'jr ra', 'addiu a1, zero, 0xb'], 0x11dc78)

def _pk(a): k, b, m = a; return k, (armo.pack(b, m) if m else bytes(b))

GFX = os.path.join(armo.ROOT, 'work', 'build')
def pictures():
    """Redrawn pictures: ({pack-0 entry: file} for pages/XXXX.bin, {(bank, item): file} for gfx/BBBB_KKKK.bin and the manual's link table)."""
    P = {int(os.path.basename(p)[:4], 16): p for p in glob.glob(GFX + '/pages/0*.bin')}
    B = {tuple(int(x, 16) for x in os.path.basename(p)[:9].split('_')): p for p in glob.glob(GFX + '/gfx/*_*.bin')}
    if os.path.exists(GFX + '/pages/links.bin'): B[6, 0x32] = GFX + '/pages/links.bin'
    return P, B
def _pic(a):
    """pack a picture (method 12), keeping the result next to it until the picture changes"""
    k, p = a; b = open(p, 'rb').read(); h = hashlib.sha1(b).digest(); c = p[:-3] + 'pk'
    if os.path.exists(c) and (z := open(c, 'rb').read())[:20] == h: return k, z[20:]
    z = armo.pack(b, 12); assert armo.unpack(z)[0] == b, p; open(c, 'wb').write(h + z); return k, z

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default=OUT); ap.add_argument('--baseline', action='store_true'); ap.add_argument('--only', default='', help='debug: comma-separated file keys to change (ev = all event files)'); A = ap.parse_args()
    R = load(); only = set(filter(None, A.only.split(','))); g = group([r for r in R if not only or r['file'] in only or 'ev' in only and r['file'][0] == 'e' and r['file'] != 'elf']); pool = Pool(); files = {}; stat = {}
    for r in R:
        en = r['en'] if not A.baseline else None; r['ch'] = en is not None or A.baseline and r['kind'] in ('vm', 'tab32')
        r['b'] = sjis.enc(layout.fit(r, en) if en is not None else r['jp'])
    jobs = []; banks = {}
    for f, rs in g.items():
        if f == 'elf' or not any(r['ch'] for r in rs): continue
        if f in BANKS: b, k = BANKS[f]; src = f'{armo.SRC}/bank/{b:04x}_{k:04x}.bin'
        else: b, k = None, int(f[1:], 16); src = f'{armo.SRC}/pack0/{k:04x}.bin'
        new = build_file(f, open(src, 'rb').read(), rs, pool, A.baseline)
        if b is None: m = open(src[:-3] + 'raw', 'rb').read(1)[0]
        else: m = banks_method(b, k)
        if f == '6_36' and not A.baseline:                 # new-game defaults set by the script: team name, then given and family name in one block
            for x, y in (('おれチーム', b'My Team'), ('アレク\0ランドー', b'Alec\0Landau')):
                x = x.encode('cp932') + b'\0'; assert new.count(x) == 1; new = new.replace(x, y.ljust(len(x), b'\0'))
        assert (b is not None and b != 0xb) or k in (0,) or len(new) <= EVBUF, (f, len(new))
        jobs.append(((b, k), new, m)); files[f] = new
    elf = build_elf(g.get('elf', []), pool); blob = pool.blob(); event_buffer(elf)
    if not A.baseline and not A.only: name_entry(elf)
    if not A.baseline or blob:
        hooks(elf, blob); font = bytearray(open(armo.SRC + '/pack0/0000.bin', 'rb').read()); assert len(font) == POOL_OFF
        for o, v in fontw.SPACE.items(): font[o + 9] = v
        jobs.append(((None, 0), bytes(font) + blob, 12))
    pics, bpics = ({}, {}) if A.baseline or A.only else pictures(); seen = {k for k, _, _ in jobs}
    for k, p in bpics.items():
        assert k not in seen, k; b = open(p, 'rb').read(); assert len(b) == os.path.getsize(f'{armo.SRC}/bank/{k[0]:04x}_{k[1]:04x}.bin'), p; jobs.append((k, b, banks_method(*k)))
    with ProcessPoolExecutor(8) as P: done = dict(P.map(_pk, jobs, chunksize=4)); slot = dict(P.map(_pic, sorted(pics.items()), chunksize=8))
    P0 = {}
    for (b, k), v in done.items():
        if b is None: P0[k] = v
        else: banks.setdefault(b, {})[k] = v
    for b, ch in banks.items(): P0[b] = join_bank(open(f'{armo.SRC}/pack0/{b:04x}.raw', 'rb').read(), ch)
    os.makedirs(os.path.dirname(os.path.abspath(A.out)), exist_ok=True)
    # an earlier build only differs in regions rewritten below, so it is updated in place (verify.py checks the whole disc)
    if not (os.path.exists(A.out) and os.path.getsize(A.out) == os.path.getsize(armo.ISO)): shutil.copyfile(armo.ISO, A.out)
    with open(A.out, 'r+b') as f:
        f0 = open(armo.ISO, 'rb'); lba, size = armo.packs(f0)[0]; ix = armo.index0(f0); room = {}
        for k in SLOTS: f0.seek(lba * 2048 + ix[k][0]); room[k] = f0.read(ix[k][1])
        for n in MOVIES:                                   # same size, same place
            p = f'{armo.ROOT}/work/build/movie/{n}.pss'; o, z = MOVIES[n]; p = p if not A.baseline and not A.only and os.path.exists(p) else f'{armo.ROOT}/work/source/movie/{n}.pss'
            assert os.path.getsize(p) == z; o += armo.packs(f0)[2][0] * 2048; g = open(p, 'rb')
            for i in range(0, z, 1 << 22):                 # write only what differs
                b = g.read(1 << 22); f.seek(o + i)
                if f.read(len(b)) != b: f.seek(o + i); f.write(b)
        for k in SLOTS:                                    # pictures go back into their own slot; one that grew goes to the tail and its slot keeps the original
            v = slot.get(k, room[k]); o, n = ix[k]
            if len(v) > n: P0[k] = v; v = room[k]
            else: ix[k] = o, len(v)
            f.seek(lba * 2048 + o); f.write(v + bytes(n - len(v)))
        s = TAIL
        for k, v in sorted(P0.items()):
            f.seek(s * 2048); f.write(v + bytes(-len(v) % 2048)); e = ((s - lba) * 2048, len(v)); ix[k] = e
            if k == 0: ix[1] = e                          # entries 0 and 1 are the same file
            s += (len(v) + 2047) // 2048
        assert s <= TAIL_END, 'disc tail overflow'; f.seek(s * 2048); f.write(bytes((TAIL_END - s) * 2048))
        f.seek(lba * 2048); f.write(armo.crypt(b''.join(struct.pack('<II', *e) for e in ix), 1))
        f.seek(armo.HDR_LBA * 2048 + 4); f.write(struct.pack('<I', (s - lba) * 2048))
        f.seek(ELF_LBA * 2048); f.write(elf)
    print(f'{A.out}\n{len(slot)} pictures + {len(bpics)} in banks; {len(P0)} files, {s - TAIL} of {TAIL_END - TAIL} tail sectors, pool {len(blob)} bytes / {len(pool.items)} strings; '
          f'7_20 {len(files.get("7_20", b""))} bytes (was {os.path.getsize(armo.SRC + "/bank/0007_0020.bin")}); {sum(r["en"] is not None for r in R)} of {len(R)} records English')

def bank_offsets(raw):
    n = 0; o = []
    while True:
        v = int.from_bytes(raw[3 * n:3 * n + 3], 'big')
        if o and v < o[-1]: break
        o.append(v); n += 1
        if 3 * n + 3 > o[0]: break
    return o
def bank_ends(raw): o = bank_offsets(raw); return o if o[-1] == len(raw) else o + [len(raw)]
def bank_index(b):
    if b not in _bi: raw = open(f'{armo.SRC}/pack0/{b:04x}.raw', 'rb').read(); _bi[b] = raw, bank_ends(raw)
    return _bi[b]
_bi = {}
def banks_method(b, k): raw, o = bank_index(b); m = raw[o[k]]; return m if m in (8, 12) and armo.unpack(raw[o[k]:o[k + 1]])[0] is not None else 0
def join_bank(raw, ch):
    o = bank_ends(raw); parts = [ch.get(i, raw[a:b]) for i, (a, b) in enumerate(zip(o, o[1:]))]
    p = o[0]; h = b''                                       # raw entries are used in place (16-byte aligned): keep every entry's alignment
    for i in range(len(parts) - 1): parts[i] += bytes((o[i + 1] - p - len(parts[i])) % 16); p += len(parts[i])
    p = o[0]
    for x in parts: h += p.to_bytes(3, 'big'); p += len(x)
    if len(parts) < len(bank_offsets(raw)): h += p.to_bytes(3, 'big')      # table ends with the total size
    return h + raw[len(h):o[0]] + b''.join(parts)
if __name__ == '__main__': main()
