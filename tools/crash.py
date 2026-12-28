"""crash.py ISO STATE.p2s [BUTTON]: find where the game dies after pressing BUTTON (default circle) in a save state.
Every function that is called by name gets a one-time breakpoint, so the log lists functions in the order they first run; the last lines are the code just before the crash.
(A pooled string in front of the choices of the "suspended data" popup was found this way.)"""
import os, sys
sys.path[:0] = [r'E:\Projects\PCSX2\pcsx2-gsrunner', os.path.dirname(os.path.abspath(__file__))]
from headless import Session
from pathlib import Path
import mips
BIOS = Path(os.path.expanduser('~/Documents/PCSX2/bios/scph10000.bin'))
def main():
    T = sorted({(w & 0x3ffffff) << 2 for w in mips.W if w >> 26 == 3 and 0x100000 <= (w & 0x3ffffff) << 2 < 0x1d54b0}); log = []
    try:
        with Session(BIOS, Path(sys.argv[1]).resolve()) as g:
            g.load_state(Path(sys.argv[2]).resolve()); g.step(2)
            for t in T: g.set_breakpoint(t)
            for pressed in (0, 1):                         # first drop what runs every frame anyway
                if pressed: g.step(2, sys.argv[3:4] or ['circle'])
                while True:
                    s = g.run_until_breakpoint(30 if pressed else 6)
                    if s['reason'] != 'breakpoint': break
                    r = g.get_registers(); log.append((pressed, s['ee'], r['ra'] & 0xffffffff, r['sp'] & 0xffffffff)); g.remove_breakpoint(s['ee'])
            print('stopped at', hex(s['ee']), '(ffffffff = jumped to a bad address)')
    except RuntimeError as e: print('emulator closed:', str(e)[:80])
    for p, a, ra, sp in [x for x in log if x[0]][-60:]: print(f'{a:06x} called from {ra - 8:06x}, sp {sp:07x}')
main()
