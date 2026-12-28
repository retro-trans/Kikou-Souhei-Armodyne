"""hot.py OLD.iso NEW.iso STATE.p2s OUT.p2s: carry a save state over to a newer build by writing the program bytes that differ between the two builds into memory.
For debugging only: text and pictures already loaded stay old.  Play the result with the NEW iso; final checks need a fresh boot."""
import os, sys
sys.path.insert(0, r'E:\Projects\PCSX2\pcsx2-gsrunner')
from headless import Session
from pathlib import Path
BIOS = Path(os.path.expanduser('~/Documents/PCSX2/bios/scph10000.bin')); LBA, SIZE, BASE = 590001, 0xf5000, 0xff000
def elf(p):
    with open(p, 'rb') as f: f.seek(LBA * 2048); return f.read(SIZE)
def main():
    a, b = elf(sys.argv[1]), elf(sys.argv[2]); n = 0
    with Session(BIOS, Path(sys.argv[2]).resolve()) as g:
        g.load_state(Path(sys.argv[3]).resolve()); i = 0x1000
        while i < SIZE:
            if a[i:i + 4] == b[i:i + 4]: i += 4; continue
            j = i
            while j < SIZE and a[j:j + 4] != b[j:j + 4]: j += 4
            if g.read_memory(BASE + i, j - i) == a[i:j]: g.write_memory(BASE + i, b[i:j]); n += 1
            else: print('not as in OLD (changed at run time?):', hex(BASE + i), j - i)
            i = j
        g.save_state(Path(sys.argv[4]).resolve()); print(n, 'places updated')
main()
