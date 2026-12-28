"""Pixel widths as the game computes them (0x1017c8), after the space-width patch."""
import os, re, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import armo, sjis
F0, F1 = 0x20, 0x56930                       # font 0 = 18 px, font 1 = 16 px, inside pack0/0000.bin
SPACE = {F0: 4, F1: 3}                       # stored value; +2 px when drawn (was 9 / 7)
_d = open(os.path.join(armo.SRC, 'pack0', '0000.bin'), 'rb').read()
W = []
for f in (F0, F1):
    t = {c: _d[f + 2 * (c - 0x20) + 9] + 2 for c in range(0x20, 0x80)}; t[0x20] = SPACE[f] + 2; W.append(t)
FULL = [(_d[F0 + 5]), (_d[F1 + 5])]
TOK = re.compile(r'\{[0-9a-f]{4}\}|\x08.|\x0e.|\x03\d*/|[\x17\x18\x19][+-]?\d*[/p]|\x15|\x16|[\x01-\x1f]|.', re.S)
def toks(s): return TOK.findall(s)
def width(s, font=0, names=70):
    w = 0
    for t in toks(s):
        if t[0] == '\x03': w += names
        elif t[0] < ' ': continue
        elif t[0] == '{' and len(t) == 6: w += FULL[font]
        elif ord(t) < 0x80: w += W[font][ord(t)]
        elif '\uff61' <= t <= '\uff9f': w += FULL[font] // 2
        else: w += FULL[font]
    return w
def wrap(s, lim, font=0, names=70):
    """Greedy wrap of one line at spaces; explicit newlines are kept by the caller."""
    out = []; cur = ''
    for word in s.split(' '):
        t = cur + ' ' + word if cur else word
        if cur and width(t, font, names) > lim: out.append(cur); cur = word
        else: cur = t
    out.append(cur); return out
