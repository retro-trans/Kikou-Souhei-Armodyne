"""For a global holding a resource pointer, list every constant offset the code applies to it.
usage: baseuse.py GLOBAL_HEX   -> offset: use sites   (linear forward scan, constants tracked per register)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mips
from mips import W, BASE, NT, s16
def scan(g, span=60):
    N = mips.notes(); out = {}
    for a, v in N.items():
        i = (a - BASE) // 4; w = W[i]
        if v != g or w >> 26 != 0x23: continue
        base = {w >> 16 & 31: 0}; const = {}
        # constants set just before the load
        rng = list(range(max(0, i - 12), i)) + list(range(i + 1, min(NT, i + span)))
        for j in rng:
            x = W[j]; op = x >> 26; rs, rt, rd, fn = x >> 21 & 31, x >> 16 & 31, x >> 11 & 31, x & 63; pc = BASE + 4 * j
            after = j > i
            if op == 0xf: const[rt] = (x & 0xffff) << 16; base.pop(rt, None) if after else 0; continue
            if op in (8, 9, 0x19):
                if after and rs in base: 
                    v2 = base[rs] + s16(x); base[rt] = v2; const.pop(rt, None); out.setdefault(v2, set()).add((pc, 'add')); continue
                if rs in const or rs == 0: const[rt] = const.get(rs, 0) + s16(x)
                else: const.pop(rt, None)
                if after: base.pop(rt, None)
                continue
            if op == 0xd:
                if rs in const or rs == 0: const[rt] = const.get(rs, 0) | (x & 0xffff)
                else: const.pop(rt, None)
                if after: base.pop(rt, None)
                continue
            if op == 0 and fn in (0x21, 0x2d):
                if after:
                    k = None
                    if rs in base: k = (rs, rt)
                    elif rt in base: k = (rt, rs)
                    if k:
                        b, o = k
                        if o == 0: base[rd] = base[b]
                        elif o in const: base[rd] = base[b] + const[o]; out.setdefault(base[rd], set()).add((pc, 'addu'))
                        else: base[rd] = base[b]             # variable index: keep the constant part
                        const.pop(rd, None); continue
                if rs in const and rt in const: const[rd] = const[rs] + const[rt]
                elif rt == 0 and rs in const: const[rd] = const[rs]
                elif (rs in const) != (rt in const) and after and False: pass
                else: const.pop(rd, None)
                if after: base.pop(rd, None)
                continue
            if op == 0:
                const.pop(rd, None); base.pop(rd, None) if after else 0
                if after and x == 0x03e00008: break
                continue
            if 0x20 <= op <= 0x3f or op in (0x1a, 0x1b, 0x1e):
                if after and rs in base: out.setdefault(base[rs] + s16(x), set()).add((pc, mips.ins(pc).split()[0]))
                if op in (0x20, 0x21, 0x23, 0x24, 0x25, 0x27, 0x37, 0x1a, 0x1b, 0x1e): const.pop(rt, None); base.pop(rt, None) if after else 0
                continue
            if op == 3 and after:
                for r in list(range(2, 16)) + [24, 25]:
                    pass                                    # cleared after the delay slot; kept: short windows
    return out
if __name__ == '__main__':
    o = scan(int(sys.argv[1], 16))
    for k in sorted(o): print(f'{k:06x}', ' '.join(f'{a:06x}:{t}' for a, t in sorted(o[k]))[:150])
