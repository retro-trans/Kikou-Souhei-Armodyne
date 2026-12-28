"""Image resources.  Header (0x20): u16 data offset, u16 flags (0x8000), u16 w, u16 h, u8 bpp (4/8/32), u8, u16 colours, ...
  gfx.py list            every image in work/source (pack0 + banks): name, size, bpp
  gfx.py sheet OUT.png NAME...   contact sheet
"""
import glob, os, struct, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
import armo
def head(d, o=0):
    if len(d) < o + 0x20: return None
    off, fl, w, h, bpp, x, nc = struct.unpack_from('<HHHHBBH', d, o)
    if not (fl & 0x8000) or not 0x10 <= off <= 0x100 or bpp not in (4, 8, 16, 24, 32) or not 1 <= w <= 2048 or not 1 <= h <= 2048: return None
    return off, fl, w, h, bpp, x, nc
def decode(d, o=0, palfirst=None):
    off, fl, w, h, bpp, x, nc = head(d, o); px = w * h * bpp // 8; p = o + off
    if bpp >= 16:
        a = np.frombuffer(d, np.uint8, px, p).reshape(h, w, bpp // 8)[:, :, :4].copy()
        return Image.fromarray(np.ascontiguousarray(a[:, :, :3]) if a.shape[2] >= 3 else np.zeros((h, w, 3), np.uint8), 'RGB').convert('RGBA')
    pal = np.frombuffer(d, np.uint8, nc * 4, p).reshape(-1, 4).copy(); idx = np.frombuffer(d, np.uint8, px, p + nc * 4)      # palette first
    if bpp == 4: idx = np.stack([idx & 15, idx >> 4], 1).reshape(-1)
    # the palette is stored in plain order (the game swizzles it when it uploads the CLUT)
    pal[:, 3] = np.minimum(pal[:, 3].astype(int) * 2, 255); return Image.fromarray(pal[np.minimum(idx, len(pal) - 1)].reshape(h, w, 4), 'RGBA')
def load(n):
    p = f'{armo.SRC}/{"bank" if "_" in n else "pack0"}/{n}'; p += '.bin' if os.path.exists(p + '.bin') else '.raw'; return open(p, 'rb').read()
def names():
    r = []
    for p in sorted(glob.glob(armo.SRC + '/pack0/*') + glob.glob(armo.SRC + '/bank/*.bin')):
        n = os.path.basename(p)[:-4]
        if p.endswith('.raw') and os.path.exists(p[:-3] + 'bin'): continue
        with open(p, 'rb') as f: h = head(f.read(0x20))
        if h: sz = os.path.getsize(p); need = h[0] + h[2] * h[3] * h[4] // 8 + h[6] * 4 * (h[4] <= 8); r.append((n, h, sz, need))
    return r
def sheet(out, ns, cols=6, cell=200):
    s = Image.new('RGB', (cols * cell, ((len(ns) + cols - 1) // cols) * (cell + 12)), (60, 0, 60)); dr = ImageDraw.Draw(s)
    for i, n in enumerate(ns):
        x, y = i % cols * cell, i // cols * (cell + 12)
        try: im = decode(load(n))
        except Exception as e: dr.text((x, y), f'{n} {e}'[:30]); continue
        im = im.copy(); dr.text((x, y), f'{n} {im.width}x{im.height}', fill=(255, 255, 0)); im.thumbnail((cell - 2, cell - 2)); s.paste(im, (x, y + 12), im)
    s.save(out)
if __name__ == '__main__':
    if sys.argv[1] == 'list':
        for n, h, sz, need in names(): print(n, f'{h[2]}x{h[3]}', h[4], h[6], hex(h[1]), sz, '' if sz == need else f'need {need}')
    else: sheet(sys.argv[2], sys.argv[3:])
