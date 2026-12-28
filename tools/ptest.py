"""ptest.py RUN NAME STATE|- "macro" [--card NAME] [--iso ISO] [--cols N] [--scale S]
Play a macro in the headless emulator and keep what was seen.  Words: button[+button]:N (held 4 frames, then N neutral frames), none:N, name! = take a picture, (w w w)*N repeats;
talk:N = read a conversation to its end, at most N pages, keeping a picture of every page; go:N = let the battle run at most N frames until the next Command Mode, reading conversations on the way;
at:COL,ROW = press the d-pad until the map cursor stands there (0,0 = far left corner of the Rearrange map).
STATE is NAME of an earlier run (its end state).  Writes RUN/raw/NAME/{NN.png,end.p2s,sheet.png,macro.txt}; the memory card is RUN/cards/CARD (one run at a time per card)."""
import argparse, os, re, sys
import cv2, numpy as np
sys.path.insert(0, r'E:\Projects\PCSX2\pcsx2-gsrunner')
from headless import Session
from pathlib import Path
from PIL import Image, ImageDraw
BIOS = Path(os.path.expanduser('~/Documents/PCSX2/bios/scph10000.bin')); ROOT = Path(__file__).resolve().parent.parent
TPL = ROOT / 'work/ui/match'
def talking(im):
    """The dialogue box is a grey gradient with fixed values."""
    a = np.asarray(im.convert('RGB')).astype(int); h, w, _ = a.shape; v = [a[int(h * y), int(w * .9)] for y in (.74, .78, .84, .90, .94)]
    return all(abs(int(c) - k) < 6 for p, k in zip(v, (108, 96, 72, 50, 57)) for c in p)
def sees(im, name, box=(0, 0, 300, 60), least=.9):
    t = cv2.imread(str(TPL / f'{name}.png'), 0); a = np.asarray(im.convert('L').crop(box)); return cv2.matchTemplate(a, t, cv2.TM_CCOEFF_NORMED).max() > least
def still(a, b):
    """Same picture apart from a blinking arrow or gauge."""
    x, y = (np.asarray(i.convert('L').resize((75, 56), Image.BOX)).astype(int) for i in (a, b)); return (np.abs(x - y) > 10).mean() < .015
def page(g, im, keep):
    """Wait until the page is written out, keep it, press the button."""
    old = None; f = lambda i: np.asarray(i.convert('L').crop((150, 330, 560, 420))).astype(int)
    for _ in range(40):
        n = f(im)
        if old is not None and np.abs(n - old).max() < 60: break
        old = n; im = g.step(12)[0]
    keep(im); g.step(4, ['circle']); return g.step(14)[0]
def expand(s):
    while '(' in s: s = re.sub(r'\(([^()]*)\)\*(\d+)', lambda m: ' '.join([m[1]] * int(m[2])), s)
    return s.split()
def play(g, out, macro, cols, scale):
    im = None; pics = []; talk = []; live = []
    def keep(i): i = i.convert('RGB'); i.save(out / f'talk{len(talk):03d}.png'); talk.append(i)
    def shot(i): i = i.convert('RGB'); i.save(out / f'{len(pics):02d}.png'); pics.append(i)
    for w in expand(macro):
        if w[:5] == 'talk:' or w[:3] == 'go:':
            n = int(w.split(':')[1]); quiet = 0; im = im or g.step(1)[0]
            while n > 0:
                if talking(im): im = page(g, im, keep); quiet = 0; n -= 1 if w[0] == 't' else 40; continue
                if w[0] == 't':
                    if quiet >= 90: break
                    quiet += 15; im = g.step(15)[0]; continue
                if sees(im, 'command_mode'): im = g.step(30)[0]; break
                if sees(im, 'results', (150, 80, 450, 140)): break
                old = im; im = g.step(15)[0]; n -= 15; quiet = quiet + 15 if still(old, im) else 0
                if quiet >= 75 or n % 180 < 15:
                    if not live or not still(live[-1], im): live.append(im.convert('RGB')); live[-1].save(out / f'live{len(live):03d}.png')
                if quiet >= 75: g.step(4, ['circle']); im = g.step(26)[0]; n -= 30; quiet = 0      # an Info box waits for the button
            print(w, 'left', n, 'pages so far', len(talk)); shot(im); continue
        if w[:3] == 'at:':
            import struct
            c, r = map(int, w[3:].rstrip('!').split(','))
            for _ in range(12):                                                       # the cursor glides 1 unit a frame, a square is 8 units; position in the EE memory
                x, _y, z = struct.unpack('<3f', g.read_memory(0x1637ee0, 12)); dx, dy = round(c * 8 - 116 - x), round(r * 8 - 76 - z)
                if not dx and not dy: break
                im = g.step(min(abs(dx or dy), 60), [('right' if dx > 0 else 'left') if dx else ('down' if dy > 0 else 'up')])[0]; im = g.step(8)[0]
            else: print(w, 'not reached')
            im = g.step(20)[0]
            if w[-1] == '!': shot(im)
            continue
        take = w.endswith('!'); b, _, n = w.rstrip('!').partition(':'); n = int(n or 20)
        if b != 'none': im = g.step(4, b.split('+'))[0]
        while n > 0: im = g.step(min(n, 600))[0]; n -= 600
        if take and im is not None: shot(im)
    for name, ps in (('sheet', pics), ('talk', talk), ('live', live)):
        if not ps: continue
        sc, cl = (scale, cols) if name == 'sheet' else (.42, 7); w, h = (round(v * sc) for v in ps[0].size); c = min(cl, len(ps)); s = Image.new('RGB', (c * w, (len(ps) + c - 1) // c * h))
        for i, x in enumerate(ps): t = x.resize((w, h), Image.LANCZOS); ImageDraw.Draw(t).text((2, 2), f'{i:02d}', fill=(255, 255, 0)); s.paste(t, (i % c * w, i // c * h))
        s.save(out / f'{name}.png')
def args(argv):
    p = argparse.ArgumentParser(); p.add_argument('run'); p.add_argument('name'); p.add_argument('state'); p.add_argument('macro')
    p.add_argument('--card', default='main'); p.add_argument('--iso', default=str(ROOT / 'work/output/Armodyne_EN_v0.1.2.iso')); p.add_argument('--cols', type=int, default=5); p.add_argument('--scale', type=float, default=.5); p.add_argument('--port', type=int, default=0); return p.parse_args(argv)
def one(g, a):
    """STATE '.' carries on from where the live session is."""
    raw = Path(a.run).resolve() / 'raw'; out = raw / a.name; out.mkdir(parents=True, exist_ok=True); (out / 'macro.txt').write_text(f'{a.iso}\n{a.state}\n{a.card}\n{a.macro}\n')
    if a.state not in '-.': g.load_state(raw / a.state / 'end.p2s')
    play(g, out, a.macro, a.cols, a.scale); g.save_state(out / 'end.p2s'); print(a.name, 'done')
def main():
    """--port N: send the job to a live session.  `ptest.py serve RUN CARD PORT [ISO]` starts one; the macro `quit` closes it."""
    import contextlib, io
    from multiprocessing.connection import Client, Listener
    if sys.argv[1] == 'serve':
        run, card, port = sys.argv[2:5]; iso = Path((sys.argv[5:] or [ROOT / 'work/output/Armodyne_EN_v0.1.2.iso'])[0]).resolve()
        with Session(BIOS, iso, storage=Path(run).resolve() / 'cards' / card) as g, Listener(('127.0.0.1', int(port))) as l:
            print('ready', flush=True)
            while True:
                with l.accept() as c:
                    argv = c.recv(); a = args(argv); a.card = card; a.iso = str(iso); o = io.StringIO()
                    if a.macro == 'quit': c.send('closed'); return
                    try:
                        with contextlib.redirect_stdout(o):
                            sys.path.insert(0, str(ROOT / 'tools')); import importlib, ptest; importlib.reload(ptest).one(g, a)   # picks up edits to this file
                    except Exception as e: o.write(f'ERROR {e!r}')
                    c.send(o.getvalue())
    a = args(sys.argv[1:])
    if a.port:
        with Client(('127.0.0.1', a.port)) as c: c.send(sys.argv[1:]); print(c.recv())
        return
    with Session(BIOS, Path(a.iso).resolve(), storage=Path(a.run).resolve() / 'cards' / a.card) as g: one(g, a)
if __name__ == '__main__': main()
