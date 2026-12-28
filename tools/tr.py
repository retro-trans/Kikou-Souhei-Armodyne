"""Translation batches.
  tr.py show FILE[,FILE] [START [COUNT]]   untranslated records as  OFFSET [speaker] text   (Japanese on screen only)
  tr.py add FILE BATCH.txt                 lines  OFFSET<TAB>English  -> work/translation/en/FILE.en.json, with checks
  tr.py stat                               coverage per file group
Notation: see layout.py.  A record whose Japanese is identical to a translated one inherits it unless listed."""
import collections, json, os, re, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import armo, build, layout, sjis
def grp(f): return 'events' if f[0] == 'e' and f != 'elf' else 'b' if f[:2] == 'b_' else f
def ctl(s): return re.sub(r'<([0-9a-f]{1,2})>', lambda m: chr(int(m[1], 16)), s)      # <c> = control byte 0c
def check(r, en):
    p = []; jp = layout.show(r['jp']); T = lambda s: collections.Counter(re.findall(r'\{\w+\}|%[-_~z0-9]*[a-z]|[\x08\x0e].|[\x17\x18\x19][+-]?[\w%]*[/p]|[\x05\x0b-\x0d\x14-\x16]', s))
    a, b = T(jp), T(en); norm = lambda c: collections.Counter({k.replace('z', ''): v for k, v in c.items()})
    if norm(a) != norm(b): p.append(f'tokens {dict(a - b)} missing, {dict(b - a)} extra')
    if re.search('[\u3040-\u30ff\u4e00-\u9fff]', en): p.append('Japanese left')
    if '\n' in en and r['kind'] in ('vm', 'tab32') and '\n' not in r['jp']: p.append('newline')
    layout.PROB.clear()
    try: sjis.enc(layout.fit(r, en))
    except UnicodeEncodeError as e: p.append(str(e))
    p += [f'{k} {v}: {s!r}' for _, k, v, s in layout.PROB]
    return p
def main():
    R = build.load(); op = sys.argv[1]
    if op == 'stat':
        c = collections.defaultdict(lambda: [0, 0, 0])
        for r in R: x = c[grp(r['file'])]; x[0] += 1; x[1] += r['en'] is not None; x[2] += len(r['jp']) if r['en'] is None else 0
        for k, x in c.items(): print(f'{k:8} {x[1]:5}/{x[0]:5}  left {x[2]:6} chars')
        print('total', sum(x[1] for x in c.values()), '/', len(R))
    if op == 'show':
        fs = sys.argv[2].split(','); a = int(sys.argv[3]) if len(sys.argv) > 3 else 0; n = int(sys.argv[4]) if len(sys.argv) > 4 else 80
        seen = set(); L = []
        for r in R:
            if r['file'] not in fs or r['en'] is not None or r['jp'] in seen: continue
            seen.add(r['jp']); L.append(r)
        last = None
        for r in L[a:a + n]:
            s = r.get('spk'); h = ('@' if s == '#-1' else s) if s else ''
            print((f"{r['file']}:" if len(fs) > 1 else '') + f"{r['off']:x}" + (f' [{h}]' if h and h != last else '') + ' ' + layout.show(r['jp']).replace('\n', '' if r['kind'] in ('vm', 'tab32') and r['file'] != 'b_00' else '⏎')); last = h or last
        print(f'-- {min(a + n, len(L))} of {len(L)}')
    if op == 'add':                                        # FILE BATCH, or just BATCH with file:offset keys (e0e:4738)
        f, src = sys.argv[2:4] if len(sys.argv) > 3 else ('', sys.argv[2]); ix = {r['id']: r for r in R}; bad = n = 0; new = collections.defaultdict(dict)
        for l in open(src, encoding='utf-8'):
            l = l.rstrip('\n')
            if not l.strip() or l[0] == '#': continue
            k, _, en = l.partition('\t') if '\t' in l else l.partition(' '); fk, _, off = k.rpartition(':'); fk = fk or f; i = f'{fk}:{int(off, 16):05x}'
            if i not in ix: print('no record', l[:60]); bad += 1; continue
            en = ctl(en).replace('⏎', '\n').replace('\\n', '\n'); e = check(ix[i], en); new[fk][i] = en; n += 1
            for x in e: print(i, x); bad += 1
        for fk, d in new.items():
            p = f'{build.EN}/{fk}.en.json'; J = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}; J.update(d)
            json.dump(dict(sorted(J.items())), open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)
        print(f'{n} added, {bad} to check')
if __name__ == '__main__': main()
