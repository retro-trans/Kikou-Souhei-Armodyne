"""prepare.py: make the local working files (work/source, page images, movie data) from your own disc image.  Run once before build.py.

Put "Kikou Souhei Armodyne (Japan) [PS2].iso" (SCPS-15114) in the project folder.  Needs ffmpeg and ffprobe on PATH for the two movies.
  prepare.py            everything that build.py, art.py, manual.py, pages.py and movie.py read
  prepare.py --all      the same, then run those four and build work/build/en.iso (movies: several minutes each)
Nothing it writes may be committed or shared: it is game data (work/source and work/build are ignored by git)."""
import hashlib, os, subprocess, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
import armo
SIZE, SHA1 = 2144141312, '3353684fc67641cfea1a08ba73799d039946d800'; ELF = 590001, 1004488      # sector, bytes
MOVIES = {2: (0x3bd1000, 155779076), 3: (0xd061800, 169263108)}                                  # as in build.py
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(armo.ROOT, 'work', 'build')
def run(name, *a): print('>', name, *a, flush=True); subprocess.run([sys.executable, os.path.join(T, name), *a], check=True, cwd=armo.ROOT, env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
def check():
    if not os.path.exists(armo.ISO): sys.exit('missing: ' + armo.ISO)
    h = hashlib.sha1()
    with open(armo.ISO, 'rb') as f:
        while b := f.read(1 << 24): h.update(b)
    if os.path.getsize(armo.ISO) != SIZE or h.hexdigest() != SHA1: sys.exit(f'this is not the supported disc image (SHA-1 {h.hexdigest()}, expected {SHA1})')
def copy(f, o, n, p):
    os.makedirs(os.path.dirname(p), exist_ok=True); f.seek(o)
    with open(p, 'wb') as g:
        while n: b = f.read(min(n, 1 << 22)); assert b; g.write(b); n -= len(b)
def types(n):
    """picture types (I/P/B) in display order; movie.py puts its I pictures in the same places"""
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'frame=pict_type', '-of', 'csv=p=0', f'{armo.SRC}/movie/{n}.pss'], capture_output=True, text=True, check=True).stdout
    os.makedirs(B + '/movie', exist_ok=True); open(f'{B}/movie/{n}.types', 'w').write('\n'.join(x.strip(', ') for x in r.split() if x.strip(', ')) + '\n')
def images():
    """the manual's page images as PNG: manual.py cuts its button icons from them"""
    import gfx
    os.makedirs(B + '/img', exist_ok=True)
    for i in range(0x601, 0x74f):
        n = f'{i:04x}'; d = gfx.load(n)
        if gfx.head(d): gfx.decode(d).convert('RGB').save(f'{B}/img/{n}.png')
def main():
    check()
    with open(armo.ISO, 'rb') as f:
        copy(f, ELF[0] * 2048, ELF[1], armo.SRC + '/SCPS_151.14'); m = armo.packs(f)[2][0] * 2048
        for n, (o, z) in MOVIES.items(): copy(f, m + o, z, f'{armo.SRC}/movie/{n}.pss')
    run('extract_pack0.py'); run('extract_banks.py'); run('extract_text.py'); run('mips.py', 'dump', armo.SRC + '/elf.asm'); images()
    with ThreadPoolExecutor(2) as P: list(P.map(types, MOVIES))
    print('ready')
    if '--all' in sys.argv:
        for t in ('art.py', 'pages.py', 'manual.py'): run(t)
        with ThreadPoolExecutor(2) as P: list(P.map(lambda n: run('movie.py', str(n)), MOVIES))
        run('build.py', '--out', 'work/build/en.iso')
if __name__ == '__main__': main()
