"""texscan.py OUT.png PATTERN... [min=32] [new]: every picture found anywhere inside the matching source files (also textures embedded in scenes) on contact sheets
A picture table is a run of 16-byte entries: u24 offset (from the entry itself), u8 flags (0x80 on the last), u16 w, u16 h, u8 bpp, 0x20, u16 colours, 4 zero bytes.
Palette (32-bit colours) first, then pixels.   texscan.py list PATTERN...: names, offsets, sizes only.   new: skip single-picture tables"""
import glob, os, re, struct, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, gfx, armo
from PIL import Image, ImageDraw
ENT = re.compile(rb'(?=(...)([\0\x80])(..)(..)([\x04\x08\x10\x20])\x20(\x10\0|\0\x01|\0\0|\x20\0|\x40\0|\x80\0)\0{4})', re.S)
def scan(d):
    """[(entry offset, (data offset, flags, w, h, bpp, 0, colours), size from the entry)]"""
    r = []
    for m in ENT.finditer(d):
        o = m.start(); off = int.from_bytes(m[1], 'little'); w, h, nc = (int.from_bytes(m[k], 'little') for k in (3, 4, 6)); bpp = m[5][0]
        if o % 4 or not 1 <= w <= 1024 or not 1 <= h <= 1024 or off < 0x10 or off % 4: continue
        n = off + w * h * bpp // 8 + (nc * 4 if bpp <= 8 else 0)
        if o + n <= len(d) and (nc or bpp > 8): r.append((o, (off, m[2][0], w, h, bpp, 0, nc), n))
    return r
def decode(d, o, h):
    off, fl, w, hh, bpp, x, nc = h; p = o + off; px = w * hh * bpp // 8
    if bpp == 32: a = np.frombuffer(d, np.uint8, px, p).reshape(hh, w, 4).copy()
    elif bpp == 16: v = np.frombuffer(d, '<u2', w * hh, p).reshape(hh, w); a = np.stack([(v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3, (v >> 15) * 128], 2).astype(np.uint8)
    else:
        pal = np.frombuffer(d, np.uint8, nc * 4, p).reshape(-1, 4); i = np.frombuffer(d, np.uint8, px, p + nc * 4)
        if bpp == 4: i = np.stack([i & 15, i >> 4], 1).reshape(-1)
        a = pal[np.minimum(i, nc - 1)].reshape(hh, w, 4).copy()
    a[..., 3] = np.minimum(a[..., 3].astype(int) * 2, 255); return Image.fromarray(a, 'RGBA')
if __name__ == '__main__':
    a = sys.argv[1:]; new = 'new' in a; a = [x for x in a if x != 'new']; mw = int(next((x[4:] for x in a if x.startswith('min=')), 32)); pg = int(next((x[5:] for x in a if x.startswith('page=')), 0)); a = [x for x in a if '=' not in x]; out = a[0]
    F = sorted({p for q in a[1:] for p in glob.glob(armo.SRC + '/' + q)}); W, HM = 1800, 1900; x = y = mh = 0; w = Image.new('RGB', (W, HM), (60, 60, 90)); n = k = 0; seen = set()
    def flush():
        global w, k, x, y, mh
        w.save(out[:-4] + f'_{k}.png'); k += 1; w = Image.new('RGB', (W, HM), (60, 60, 90)); x = y = mh = 0
    for p in F:
        d = open(p, 'rb').read(); nm = os.path.relpath(p, armo.SRC).replace('\\', '/').split('/')[1][:-4]
        for o, h, sz in scan(d):
            if h[2] < mw or new and h[0] == 0x20 and h[1] == 0x80: continue
            key = hash(d[o:o + sz])
            if key in seen: continue
            seen.add(key); n += 1
            if out == 'list': print(nm, hex(o), h[2:5]); continue
            im = decode(d, o, h); s = min(1, 256 / im.width, 256 / im.height); im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s)))); cw = max(im.width, 78)
            if x + cw > W: x = 0; y += mh + 13; mh = 0
            if y + im.height + 11 > HM: flush()
            w.paste(im.convert('RGB'), (x, y + 11)); ImageDraw.Draw(w).text((x, y), f'{nm}:{o:x}', fill=(255, 255, 0)); x += cw + 3; mh = max(mh, im.height)
    if out != 'list': flush()
    print(n, 'different pictures on', k, 'sheets')
