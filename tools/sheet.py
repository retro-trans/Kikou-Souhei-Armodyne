"""sheet.py OUT.png COLS SCALE img...: contact sheet"""
import os, sys
from PIL import Image, ImageDraw
o, c, z = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); im = [(f, Image.open(f).convert('RGB')) for f in sys.argv[4:]]
w, h = int(640 * z), int(480 * z); s = Image.new('RGB', (w * min(c, len(im)), h * ((len(im) + c - 1) // c)))
for i, (f, x) in enumerate(im): x = x.resize((w, h), Image.LANCZOS); ImageDraw.Draw(x).text((3, 3), os.path.basename(f)[:-4], fill=(255, 255, 0)); s.paste(x, (i % c * w, i // c * h))
s.save(o)
