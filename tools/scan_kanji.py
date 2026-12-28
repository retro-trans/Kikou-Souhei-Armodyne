"""Second net for missed text: 2-12 character NUL-terminated runs of level-1 kanji/kana that no script.json record covers (fixed-width name fields etc).
Prints files where such runs are aligned or frequent; use after scan_miss.py."""
import glob, json, os, re, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
import armo
K = re.compile(rb'(?<=[\0-\x1f\xff])((?:[\x88-\x97][\x40-\x7e\x80-\xfc]|\x82[\x9f-\xf1]|\x83[\x40-\x96]|\x81[\x5b\x45]){2,12})\0\0')
def one(p):
    d = open(p, 'rb').read(); r = []
    for m in K.finditer(d):
        try: s = m.group(1).decode('cp932')
        except UnicodeDecodeError: continue
        r.append((m.start(1), s))
    return os.path.basename(p), len(d), r
if __name__ == '__main__':
    R = json.load(open(armo.SRC + '/script.json', encoding='utf-8')); cov = {}
    for r in R: cov.setdefault(r['file'], set()).add(r['off'])
    have = {r['jp'] for r in R}
    ps = sorted(glob.glob(armo.SRC + '/pack0/*.bin') + glob.glob(armo.SRC + '/pack0/*.raw') + glob.glob(armo.SRC + '/bank/*.bin') + [armo.SRC + '/SCPS_151.14'])
    with Pool(8) as P:
        for f, n, r in P.map(one, ps, 8):
            m = [(o, s) for o, s in r if s not in have]
            if m and len(m) * 30000 > n: print(f, n, len(m), '; '.join(f'{o:x}:{s}' for o, s in m[:40])[:500])
