"""dbg.py ISO STATE.p2s stack            return addresses on every EE stack (needs the headless PCSX2 fork)
   dbg.py ISO STATE.p2s mem ADDR LEN     hex dump
   dbg.py ISO STATE.p2s bp ADDR [N]      run to a breakpoint N times, print registers"""
import os, sys, struct
sys.path.insert(0, r'E:\Projects\PCSX2\pcsx2-gsrunner'); sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
from headless import Session
from pathlib import Path
BIOS = Path(os.path.expanduser('~/Documents/PCSX2/bios/scph10000.bin'))
def fn(a):
    import mips
    i = (a - 0x100000) // 4
    while i > 0 and mips.W[i - 1] != 0 and not (mips.W[i - 2] == 0x03e00008): i -= 1
    return 0x100000 + 4 * i
def walk(g):
    r = g.get_registers(); r = r.get('gpr', r) if isinstance(r, dict) else r; return r
def main():
    iso, st, op = sys.argv[1:4]; a = sys.argv[4:]
    with Session(BIOS, Path(iso)) as g:
        g.load_state(Path(st).resolve()); R = lambda o, n: g.read_memory(o, n)
        if op == 'mem': 
            d = R(int(a[0], 16), int(a[1], 16))
            for i in range(0, len(d), 16): print(f'{int(a[0], 16) + i:07x}', d[i:i + 16].hex(' ', 4), ''.join(chr(c) if 32 <= c < 127 else '.' for c in d[i:i + 16]))
        if op == 'stack':
            print(g.get_registers()); m = R(0, 0x2000000); import mips
            W = struct.unpack('<%dI' % (len(m) // 4), m); run = []
            for i in range(0, len(W), 2):
                v = W[i]
                if 0x100008 <= v < 0x1d54b0 and not v & 3 and W[i + 1] == 0 and mips.W[(v - 0x100008) // 4] >> 26 in (3,) or 0x100008 <= v < 0x1d54b0 and not v & 3 and W[i + 1] == 0 and mips.W[(v - 0x100008) // 4] & 0xfc1fffff == 0x0000f809: run.append((i * 4, v))
            for o, v in run: print(f'{o:07x} ret {v:06x} in {fn(v):06x}')
        if op == 'bp':
            t = int(a[0], 16); g.set_breakpoint(t)
            for _ in range(int(a[1]) if len(a) > 1 else 1): print(g.run_until_breakpoint(max_frames=600), g.get_registers()); g.step_instruction()
if __name__ == '__main__': main()
