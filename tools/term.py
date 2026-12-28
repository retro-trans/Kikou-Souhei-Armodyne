"""term.py JP... : English of up to 3 script records that contain each Japanese term (working aid)."""
import json, glob, sys, re
E = {}
for p in glob.glob('work/translation/en/*.en.json'): E.update(json.load(open(p, encoding='utf-8')))
R = json.load(open('work/source/script.json', encoding='utf-8'))
for t in sys.argv[1:]:
    h = sorted((r for r in R if t in r['jp']), key=lambda r: len(r['jp'])); print('==', t, len(h))
    for r in h[:3]: print('  ', r['id'], (E.get(r['id']) or '-')[:170].replace('\n', '/'))
