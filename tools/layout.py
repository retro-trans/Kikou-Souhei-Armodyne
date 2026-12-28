"""Turn a translator's line into game text: tokens, prefixes and suffixes, wrapping, limits.

Notation in the .en.json files:  | wait for button (07)   \\n forced line break   {1} runtime name (03 '1/')
{ef58} icon code.  Script prefixes ({ff02}) and the trailing wait / 06 of the Japanese line are added here,
so translators leave them out.  Dialogue is wrapped here; do not break it by hand.
"""
import re, sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fontw
LIM = {}                 # kind -> (font, px, lines); filled from measured windows
DLG = (0, 424, 3)        # window rectangle at 0x1f1fc8: 424 x 74, letter spacing patched to 0
BUB = (0, 396, 3)
PROB = []
def rule(r):
    k, u = r['kind'], r.get('use')
    if k == 'vm': return BUB if u == 0x5b or r['file'] == '8_db' else DLG
    if k == 'tab32' and r['file'] == '7_20': return DLG
    return LIM.get((r['file'], r.get('tag') or k))
def show(jp):
    """Japanese as the translator sees it"""
    s = re.sub(r'^\{ff..\}', '', jp); s = re.sub(r'[\x07\x06]+$', '', s)
    s = re.sub(r'\x03(\d+)/', r'{\1}', s).replace('\x07', '|'); return s
def fit(r, en):
    s = en.replace('|', '\x07'); s = re.sub(r'\{(\d+)\}', lambda m: '\x03' + m[1] + '/', s)
    s = s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"').replace('\u2014', '--').replace('\u2026', '...')
    for a, b in (('\xe9', 'e'), ('\xfc', 'u'), ('\xf6', 'o'), ('\xe4', 'a')): s = s.replace(a, b)
    jp = r['jp']; pre = re.match(r'(\{ff..\})?', jp)[0]; suf = re.search(r'[\x07\x06]*$', jp)[0]
    L = rule(r)
    if L:
        f, px, n = L; pages = []
        for pg in s.split('\x07'):
            ln = [x for l in pg.split('\n') for x in fontw.wrap(l, px, f)]
            if len(ln) > n: PROB.append((r['id'], 'lines', len(ln), pg))
            for l in ln:
                if fontw.width(l, f) > px: PROB.append((r['id'], 'width', fontw.width(l, f), l))
            if r['kind'] in ('vm', 'tab32'):              # split an overfull window instead of losing lines
                while len(ln) > n: pages.append('\n'.join(ln[:n])); ln = ln[n:]
            pages.append('\n'.join(ln))
        s = '\x07'.join(pages)
    return pre + s + suf
