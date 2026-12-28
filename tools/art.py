"""art.py: redraw the pictures with built-in words (stat icons, title buttons, title logo, battle panel, headings) in English.
Writes work/build/gfx/BBBB_KKKK.bin (bank items) and work/build/pages/XXXX.bin (pack-0 files); palettes are kept, only pixels change."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import armo, gfx, texscan
B = os.path.join(armo.ROOT, 'work', 'build'); F = 'C:/Windows/Fonts/'
def mask(t, size, font, wmax, w, h, base, sx=8, x=None):
    """coverage (0..1) of text centred in w x h, squeezed to wmax pixels"""
    f = ImageFont.truetype(F + font, size * sx); n = f.getlength(t); m = Image.new('L', (int(n) + 8 * sx, h * sx)); ImageDraw.Draw(m).text((4 * sx, base * sx), t, 255, f, anchor='ls')
    k = min(1, wmax * sx / n); m = m.resize((max(1, round(m.width * k / sx)), h), Image.LANCZOS); o = np.zeros((h, w)); a = np.asarray(m) / 255.; x = (w - a.shape[1]) // 2 if x is None else x - round(4 * k)
    lo = max(0, -x); hi = min(a.shape[1], w - x); o[:, x + lo:x + hi] = a[:, lo:hi]; return o
class Pic:
    def __init__(s, n, at=0, d=None):
        s.d = bytearray(gfx.load(n)) if d is None else d; s.at = at; s.hd = next(h for o, h, _ in texscan.scan(bytes(s.d)) if o == at); s.o, _, s.w, s.h, s.bpp, _, nc = s.hd; s.o += at; s.p = s.o + nc * 4
        s.pal = np.frombuffer(bytes(s.d), np.uint8, nc * 4, s.o).reshape(-1, 4).astype(float); q = np.frombuffer(bytes(s.d), np.uint8, s.w * s.h * s.bpp // 8, s.p)
        s.i = (np.stack([q & 15, q >> 4], 1).reshape(s.h, s.w) if s.bpp == 4 else q.reshape(s.h, s.w)).copy(); s.src = s.i.copy(); s.a = s.pal[s.i]
    def save(s, path):
        """changed pixels -> nearest palette entry (colour weighted by opacity)"""
        k = np.abs(s.a - s.pal[s.src]).sum(2) > .5; pre = lambda c: np.concatenate([c[:, :3] * c[:, 3:] / 128, c[:, 3:]], 1); a = pre(s.a[k]); P = pre(s.pal)
        s.i[k] = np.concatenate([((a[j:j + 4096, None] - P[None]) ** 2).sum(2).argmin(1) for j in range(0, len(a), 4096)]) if len(a) else 0
        q = s.i[:, ::2] | s.i[:, 1::2] << 4 if s.bpp == 4 else s.i; s.d[s.p:s.p + q.size] = q.astype(np.uint8).tobytes(); os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'wb').write(s.d)
        texscan.decode(bytes(s.d), s.at, s.hd).save(path[:-4] + (f'_{s.at:x}' if s.at else '') + '.png')
ICONS = {(1, 0): 'Limit', (2, 0): 'Move', (3, 0): 'Jump', (0, 1): 'Hit', (1, 1): 'Evade', (3, 1): 'Armor', (0, 2): 'Charm', (1, 2): 'Pers.', (2, 2): 'Trust', (3, 2): 'Repair',
         (0, 5): 'ATK', (1, 5): 'Area', (2, 5): 'Range', (3, 5): 'Uses', (0, 6, 3): 'Supply limit', (3, 6): 'Supply', (0, 7, 2): 'Rooms', (2, 7, 2): 'Hangar'}
def icons():
    p = Pic('0006_0002'); bg, ink = p.pal[15], np.array([1, 1, 1, 255.])
    p.pal[:, 3] = 255; p.a = p.pal[p.i]
    for (c, r, *n), t in ICONS.items():
        n = (n or [1])[0]; x, y, w = c * 32, r * 16, n * 32; m = mask(t, 12, 'arialbd.ttf', w - 4, w - 2, 14, 11)[:, :, None]
        p.a[y:y + 16, x:x + w] = p.pal[9]                    # old strokes ran into the frame
        p.a[y + 1:y + 15, x + 1:x + w - 1] = np.r_[bg[:3], 255] * (1 - m) + ink * m
    p.save(B + '/gfx/0006_0002.bin')
BUTTONS = ['New Game', 'Load', 'Battle', 'Manual', 'Sound', 'Stereo', 'Mono', 'Secret']
def buttons():
    p = Pic('0006_0011')
    for r, t in enumerate(BUTTONS):
        for x0, side in ((0, 0), (128, 1)):
            y0 = r * 48; c = p.a[y0:y0 + 48, x0:x0 + 128]; y1, y2 = 10, 37; m = mask(t, 19, 'arialbd.ttf', 92, 128, 48, 30)[y1:y2, :, None]
            z = c[y1:y2].reshape(-1, 4); l = z[:, :3].sum(1); k = z[:, 3] > 110; ink = np.median(z[k & (l < 220)], 0) if side else np.array([230, 105, 20, 128.])
            bg = c[y1:y2].copy(); bg[:, 13:115] = (c[y1:y2, 11:15].mean(1)[:, None] * np.linspace(1, 0, 102)[None, :, None] + c[y1:y2, 113:117].mean(1)[:, None] * np.linspace(0, 1, 102)[None, :, None])
            if not side: bg = c[y1:y2].copy(); bg[:, 17:111] = bg[:, 17:18]
            c[y1:y2] = bg * (1 - m) + ink * m
    p.save(B + '/gfx/0006_0011.bin')
def logo():
    p = Pic('00ca'); im = p.a[:, :, :3].astype(np.uint8); M = np.zeros(im.shape[:2], np.uint8); L = im.sum(2).astype(int)
    M[136:155, 465:565] = (L[136:155, 465:565] > 300); M = cv2.dilate(M, np.ones((5, 5), np.uint8)); out = cv2.inpaint(im, M, 5, cv2.INPAINT_TELEA).astype(float)
    q = im[70:144, 50:180]; k = cv2.morphologyEx(q, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (17, 9))); k = cv2.GaussianBlur(k, (0, 0), 2.5).astype(float)
    e = np.zeros(q.shape[:2], np.float32); e[13:61, 19:81] = 1; e = e[:, :, None]
    out[70:144, 50:180] = out[70:144, 50:180] * (1 - e) + k * e
    # the white band: rebuild behind the old characters from its clean columns on either side
    ink = np.array([0, 0, 0.])
    for t, y in (('KIKOU', 83), ('SOUHEI', 107)): m = mask(t, 20, 'ariblk.ttf', 60, 64, 24, 19)[:, :, None]; q = out[y:y + 24, 68:132]; q[:] = q * (1 - m) + ink * m
    p.a[:, :, :3][M > 0] = out[M > 0]; r = p.a[83:131, 68:132, :3]; r[:] = out[83:131, 68:132]; p.save(B + '/pages/00ca.bin')
def plate(p, x0, x1, y0, y1, t, size, font, base, ink, shadow=None, wmax=None):
    """wipe the words between the clean columns x0 and x1 (rows y0..y1) and write t centred there"""
    c = p.a[y0:y1]; n = x1 - x0; k = np.linspace(1, 0, n)[None, :, None]; c[:, x0:x1] = c[:, x0 - 3:x0].mean(1)[:, None] * k + c[:, x1:x1 + 3].mean(1)[:, None] * (1 - k)
    m = mask(t, size, font, wmax or n, n, y1 - y0, base - y0); q = c[:, x0:x1]
    if shadow is not None: z = np.zeros_like(m); z[1:, 1:] = m[:-1, :-1]; z = z[:, :, None]; q[:] = q * (1 - z) + np.array(shadow) * z
    m = m[:, :, None]; q[:] = q * (1 - m) + np.array(ink) * m
def panels():
    K, W = [0, 0, 0, 255.], [255, 255, 255, 255.]; G = B + '/gfx/'
    p = Pic('0008_000e', 0x2f0); q = p.a[100:114, 10:40]; bg = np.median(q[q[:, :, :3].sum(2) > 450], 0); m = mask('Move', 12, 'arialbd.ttf', 28, 30, 14, 11)[:, :, None]
    q[:] = bg * (1 - m) + np.r_[K[:3], bg[3]] * m; p.save(G + '0008_000e.bin')
    p = Pic('0008_0017', 0x310); L = p.a[:, :, :3].max(2) > 70; L = cv2.dilate(L.astype(np.uint8), np.ones((3, 3), np.uint8)); L[:, :8] = L[:, 120:] = 0
    for k in range(4): p.a[:, :, k][L > 0] = cv2.inpaint(p.a[:, :, k].astype(np.uint8), L, 5, cv2.INPAINT_TELEA)[L > 0]
    m = mask('LINKAGE', 36, 'timesbd.ttf', 102, 128, 64, 44)[:, :, None]; p.a[:, :, 3] = np.maximum(p.a[:, :, 3], cv2.GaussianBlur(cv2.dilate(m[:, :, 0].astype(np.float32), np.ones((5, 5))), (0, 0), 1.5) * 255); p.a = p.a * (1 - m) + np.array(W) * m; p.save(G + '0008_0017.bin')
    p = Pic('0008_0019', 0x580); plate(p, 26, 121, 1, 21, 'Victory', 17, 'arialbd.ttf', 17, K); plate(p, 37, 110, 135, 154, 'Any of these', 13, 'arialbd.ttf', 149, W); p.save(G + '0008_0019.bin')
    p = Pic('0008_0019', 0x590, p.d); plate(p, 26, 121, 1, 21, 'Defeat', 17, 'arialbd.ttf', 17, K); p.save(G + '0008_0019.bin')
    p = Pic('000b_0002', 0x2a0)
    for y, t in ((0, 'Team A'), (56, 'Team B'), (112, 'Rules')): plate(p, 9, 100, y + 2, y + 19, t, 16, 'arialbd.ttf', y + 16, K)
    p.save(G + '000b_0002.bin')
    p = Pic('00ce', 0x1a0); plate(p, 104, 196, 13, 40, 'Results', 22, 'arialbd.ttf', 32, W, K); p.save(B + '/pages/00ce.bin')
if __name__ == '__main__': icons(); buttons(); logo(); panels()
