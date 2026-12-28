"""segment.py: find the text lines of the manual pages (0601-069c).  Writes work/build/seg.json {page: [[x0,y0,x1,y1,kind], ...]} (reading order)
and numbered sheets work/build/img/seg_NN.png (6 pages each) that the English in work/translation/en/pages_man.txt refers to."""
import json, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def seg(n):
    im = np.asarray(Image.open(f'{ROOT}/work/build/img/{n}.png').convert('RGB')); g = im.min(2)[58:398].astype(np.uint8)
    bg = cv2.medianBlur(cv2.dilate(g, np.ones((9, 9), np.uint8)), 21).astype(int); ink = ((bg - g > 45) & (bg > 120)).astype(np.uint8)
    nc, lab, st, _ = cv2.connectedComponentsWithStats(ink, connectivity=8); keep = np.zeros_like(ink); pics = [st[i] for i in range(1, nc) if st[i][2] > 40 and st[i][3] > 30 and st[i][4] > .3 * st[i][2] * st[i][3]]
    pics = [(x, y, x + w, y + h) for x, y, w, h, a in pics]
    rule = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((1, 41), np.uint8)) | cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((23, 1), np.uint8)); ink = ink & (1 - rule)      # frames and rules touch the text
    nc, lab, st, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    for i in range(1, nc):
        x, y, w, h, a = st[i]
        if (w <= 34 and h <= 24 or w <= 110 and h <= 19 and a > .12 * w * h) and not (w > 18 and h <= 3) and not (h > 18 and w <= 2): keep[lab == i] = 1
    for x0, y0, x1, y1 in pics: keep[y0:y1, x0:x1] = 0
    m = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((1, 15), np.uint8)); m = cv2.dilate(m, np.ones((3, 1), np.uint8)); nc, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8); B = []
    for i in range(1, nc):
        x, y, w, h, a = st[i]; q = keep[y:y + h, x:x + w] & (lab[y:y + h, x:x + w] == i)
        if q.sum() < 12: continue
        ys = np.flatnonzero(q.any(1)); xs = np.flatnonzero(q.any(0)); B.append([x + xs[0], y + ys[0] + 58, x + xs[-1] + 1, y + ys[-1] + 59])
    ch = True
    while ch:                                                  # join pieces on the same line (accents, dakuten, small gaps)
        ch = False
        for i in range(len(B)):
            for j in range(i + 1, len(B)):
                a, b = B[i], B[j]; ov = min(a[3], b[3]) - max(a[1], b[1]); gx = max(a[0], b[0]) - min(a[2], b[2])
                if ov >= .5 * min(a[3] - a[1], b[3] - b[1]) and gx <= 7 and max(a[3], b[3]) - min(a[1], b[1]) <= 26: B[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]; del B[j]; ch = True; break
            if ch: break
    B = [b for b in B if b[3] - b[1] >= 7 and b[2] - b[0] >= 6]
    B.sort(key=lambda b: ((b[1] + b[3]) // 2 // 9, b[0])); return n, [[int(v) for v in b] for b in B]
if __name__ == '__main__':
    ns = ['%04x' % i for i in range(0x601, 0x69d)]
    with ProcessPoolExecutor(8) as P: S = dict(P.map(seg, ns, chunksize=8))
    json.dump(S, open(f'{ROOT}/work/build/seg.json', 'w')); f = ImageFont.truetype('arialbd.ttf', 10); print(sum(map(len, S.values())), 'lines on', len(ns), 'pages')
    for k in range(0, len(ns), 6):
        s = Image.new('RGB', (1280, 1344))
        for i, n in enumerate(ns[k:k + 6]):
            im = Image.open(f'{ROOT}/work/build/img/{n}.png').convert('RGB'); d = ImageDraw.Draw(im)
            for q, b in enumerate(S[n]):
                d.rectangle([b[0] - 2, b[1] - 2, b[2] + 1, b[3] + 1], outline=(255, 0, 200)); t = str(q); w = f.getlength(t); x = b[0] - 3 - w if b[0] > 16 else b[2] + 3
                d.rectangle([x - 1, b[1] - 1, x + w, b[1] + 9], fill=(255, 255, 0)); d.text((x, b[1] - 2), t, font=f, fill=(200, 0, 0))
            d.text((250, 0), n, font=f, fill=(255, 0, 0)); s.paste(im, (i % 2 * 640, i // 2 * 448))
        s.save(f'{ROOT}/work/build/img/seg_{k // 6:02d}.png')
