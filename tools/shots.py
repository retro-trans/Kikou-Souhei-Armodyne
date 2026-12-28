"""shots.py SESSION_OUT_DIR OUT.png [N=6] [COLS=3] [SCALE=0.6]: contact sheet of the newest N screenshots, numbered."""
import glob, os, sys
from PIL import Image, ImageDraw
d, o = sys.argv[1:3]; n, c, z = (list(map(float, sys.argv[3:])) + [6, 3, .6][len(sys.argv) - 3:]); n, c = int(n), int(c)
fs = sorted(glob.glob(os.path.join(d, 'step-*.png')))[-n:]; im = [Image.open(f).convert('RGB') for f in fs]
w, h = int(640 * z), int(480 * z); s = Image.new('RGB', (w * min(c, len(im)), h * ((len(im) + c - 1) // c)))
for i, (f, x) in enumerate(zip(fs, im)):
    x = x.resize((w, h), Image.LANCZOS); ImageDraw.Draw(x).text((3, 3), os.path.basename(f)[5:9], fill=(255, 255, 0)); s.paste(x, (i % c * w, i // c * h))
s.save(o); print(o)
