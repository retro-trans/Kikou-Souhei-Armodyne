"""replay.py ISO OUTDIR SCRIPT.txt [STATE.p2s]: run a list of play.py-style steps from a fresh boot (or a state).
Script lines: `step N buttons...`, `shot NAME`, `save NAME`.  Screenshots land in OUTDIR."""
import os, sys
sys.path.insert(0, r'E:\Projects\PCSX2\pcsx2-gsrunner')
from headless import Session
from pathlib import Path
BIOS = Path(os.path.expanduser('~/Documents/PCSX2/bios/scph10000.bin'))
def run(iso, out, lines, state=None, storage=None):
    out = Path(out).resolve(); out.mkdir(parents=True, exist_ok=True); im = None
    with Session(BIOS, Path(iso).resolve(), **({'storage': Path(storage).resolve()} if storage else {})) as g:
        if state: g.load_state(Path(state).resolve())
        for l in lines:
            a = l.split()
            if not a or a[0][0] == '#': continue
            if a[0] == 'step': im = g.step(int(a[1]), a[2:])[0]
            elif a[0] == 'shot':
                if im is None: im = g.step(1)[0]
                if im is not None: im.save(out / (a[1] + '.png'))
            elif a[0] == 'save': g.save_state(out / (a[1] + '.p2s'))
if __name__ == '__main__':
    import tempfile              # ARMO_CARD=DIR keeps the memory card between runs (never the user's own cards)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t: run(sys.argv[1], sys.argv[2], open(sys.argv[3]).read().splitlines(), *(sys.argv[4:5] or [None]), storage=os.environ.get('ARMO_CARD') or t)
