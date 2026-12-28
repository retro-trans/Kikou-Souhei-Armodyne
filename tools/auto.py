"""auto.py ISO STATE OUT CYCLES MACRO [COLS]: repeat MACRO, e.g. "cross:20 down:20 circle:40 circle:300" (button held 4 frames, then N neutral frames; none:N waits;
name! shoots after the step).  Saves OUT/end.p2s and a contact sheet of the ! frames (or of each cycle's end), at most 40 evenly spaced."""
import sys, os
sys.path.insert(0, r'E:\Projects\PCSX2\pcsx2-gsrunner')
from headless import Session
from pathlib import Path
from PIL import Image, ImageDraw
BIOS = Path(os.path.expanduser('~/Documents/PCSX2/bios/scph10000.bin'))
def main():
    iso, st, out, n, mac = sys.argv[1:6]; C = int((sys.argv[6:] or ['5'])[0]); out = Path(out).resolve(); out.mkdir(parents=True, exist_ok=True); S = []
    M = [(a.rstrip('!').partition(':'), a.endswith('!')) for a in mac.split()]; anyshot = any(s for _, s in M)
    with Session(BIOS, Path(iso).resolve()) as g:
        g.load_state(Path(st).resolve()); g.step(1)
        for i in range(int(n)):
            for (b, _, w), s in M:
                if b != 'none': g.step(4, b.split('+'))
                f = int(w or 20); im = None
                while f > 0: im = g.step(min(f, 600))[0]; f -= 600
                if (s or not anyshot and (b, _, w) == M[-1][0]) and im is not None: S.append((i, im.convert('RGB')))
        g.save_state(out / 'end.p2s')
    k = max(1, -(-len(S) // 40)); S = S[::k]; W, H = 1800 // C, 1800 // C * 3 // 4
    w = Image.new('RGB', (W * C, H * ((len(S) + C - 1) // C)))
    for k, (i, im) in enumerate(S): im.save(out / f'{k:02d}.png'); im = im.resize((W, H), Image.LANCZOS); ImageDraw.Draw(im).text((3, 3), str(k), fill=(255, 255, 0)); w.paste(im, (k % C * W, k // C * H))
    w.save(out / 'sheet.png')
main()
