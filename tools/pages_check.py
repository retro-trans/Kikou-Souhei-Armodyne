"""pages_check.py OUT.png COLS ID...: contact sheet of redrawn pages"""
import sys; from PIL import Image
o, c, *ns = sys.argv[1:]; c = int(c); s = Image.new('RGB', (640 * c, 448 * -(-len(ns) // c)))
for i, n in enumerate(ns): s.paste(Image.open(f'work/build/pages/{n}.png'), (i % c * 640, i // c * 448))
s.save(o)
