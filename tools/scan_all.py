"""Rank extracted files by amount of Shift-JIS text: python scan_all.py [min_jp_chars]"""
import os, sys, glob, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
import armo
# kana/kanji/punctuation runs of 4+ double-byte characters containing kana
RX = re.compile(rb'(?:\x81[\x40-\x7e\x80-\xac]|\x82[\x4f-\x79\x81-\x9a\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]|[\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){4,}')
def one(p):
    d = open(p, 'rb').read(); n = c = 0; ex = ''
    for m in RX.finditer(d):
        s = m.group()
        try: t = s.decode('cp932')
        except UnicodeDecodeError: continue
        k = sum('\u3041' <= x <= '\u30fc' for x in t)
        if k * 3 < len(t) : continue
        n += 1; c += len(t); ex = ex or t[:24]
    return c, n, len(d), os.path.basename(p), ex
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    P0 = {os.path.basename(p)[:4] for p in glob.glob(armo.SRC + '/bank/*.bin')}
    ps = glob.glob(armo.SRC + '/bank/*.bin') + [p for p in glob.glob(armo.SRC + '/pack0/*.bin') if os.path.basename(p)[:4] not in {x[:4] for x in P0}]
    with Pool(8) as P: R = P.map(one, ps, 64)
    m = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    R = sorted((r for r in R if r[0] >= m), key=lambda r: r[3])
    print('files', len(ps), 'with text', len(R), 'chars', sum(r[0] for r in R))
    for c, n, l, f, ex in R: print(f, l, n, c, ex)
