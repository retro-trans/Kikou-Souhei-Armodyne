"""List NUL-delimited Japanese-looking strings in extracted files that script.json does not cover."""
import glob, json, os, re, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
import armo
K = re.compile(rb'\0((?:[\x20-\x7e\n\x07]|[\x81-\x84\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){3,200})(?=\0)')
def ok(s):
    j = sum('\u3041' <= c <= '\u30fe' for c in s); k = sum('\u4e00' <= c <= '\u9fff' for c in s); w = sum('\uff01' <= c <= '\uff5e' for c in s)
    odd = len(s) - j - k - w - sum(c.isascii() for c in s) - sum(c in '\u3000、。・ー「」…！？' for c in s)
    return j + w >= 3 and j + w >= k and not odd
def one(p):
    d = open(p, 'rb').read(); r = []
    for m in K.finditer(b'\0' + d):
        try: s = m.group(1).decode('cp932')
        except UnicodeDecodeError: continue
        if ok(s): r.append((m.start(1) - 1, s))
    return os.path.basename(p), r
if __name__ == '__main__':
    have = {r['jp'] for r in json.load(open(armo.SRC + '/script.json', encoding='utf-8'))}
    ps = sorted(glob.glob(armo.SRC + '/pack0/*.bin') + glob.glob(armo.SRC + '/bank/*.bin'))
    with Pool(8) as P:
        for f, r in P.map(one, ps, 8):
            m = [(o, s) for o, s in r if s not in have]
            if m: print(f, len(m), '; '.join(f'{o:x}:{s!r}' for o, s in m[:12])[:600])
