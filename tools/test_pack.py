"""Round-trip every compressed pack-0 file through our encoder and the game's decoder port."""
import glob, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
import armo
def one(p):
    r = open(p, 'rb').read(); u = open(p[:-3] + 'bin', 'rb').read()
    try: return len(r), len(armo.pack(u, r[0])), ''
    except AssertionError as e: return len(r), 0, os.path.basename(p) + str(e)
if __name__ == '__main__':
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    ps = [p for p in sorted(glob.glob(armo.SRC + '/pack0/*.raw')) if os.path.exists(p[:-3] + 'bin')][::k]
    with Pool(8) as P: R = P.map(one, ps, 4)
    print(len(R), 'files; original', sum(r[0] for r in R), 'ours', sum(r[1] for r in R), 'failures', [r[2] for r in R if r[2]][:8])
