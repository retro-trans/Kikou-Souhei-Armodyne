"""strip_jp.py [--check]: run before every commit.
Rewrites work/translation/en/*.en.json as plain {id: English}, dropping any Japanese source text, and scans every file git would take
(see .gitignore) for Japanese.  Names and interface terms (up to 12 characters in a row) are allowed; longer runs are reported and the script fails."""
import fnmatch, glob, json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); JP = re.compile(r'[\u3040-\u30ff\u3400-\u9fff\uff66-\uff9f\u30fb\u3001\u3002\uff01\uff1f]+')
def strip():
    for p in sorted(glob.glob(R + '/work/translation/en/*.en.json')):
        d = json.load(open(p, encoding='utf-8')); o = {}
        for k, v in d.items():
            if isinstance(v, dict): v = v.get('en')
            o[k] = v
        if o != d and '--check' not in sys.argv: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0); print('stripped', os.path.basename(p))
def ignored(rel, pats): return any(fnmatch.fnmatch(rel, q) or rel.startswith(q.rstrip('/') + '/') or fnmatch.fnmatch(os.path.basename(rel), q) for q in pats)
def main():
    strip(); pats = [l.strip().lstrip('/') for l in open(R + '/.gitignore', encoding='utf-8') if l.strip() and l[0] != '#']; bad = n = 0
    for dp, dn, fn in os.walk(R):
        rel = os.path.relpath(dp, R).replace('\\', '/'); rel = '' if rel == '.' else rel + '/'
        dn[:] = [x for x in dn if x != '.git' and not ignored(rel + x, pats)]
        for f in fn:
            if ignored(rel + f, pats) or not f.endswith(('.json', '.txt', '.md', '.py', '.sh')): continue
            n += 1; s = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read(); L = [m[0] for m in JP.finditer(s) if len(m[0]) > 12]
            if L: bad += 1; print(f'{rel}{f}: {len(L)} long Japanese runs, first of {len(L[0])} characters at line {s[:s.index(L[0])].count(chr(10)) + 1}')
    print(f'{n} files checked, {bad} with Japanese sentences'); return bad > 0
if __name__ == '__main__': sys.exit(main())
