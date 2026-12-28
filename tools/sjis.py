"""Game text codec.  cp932 plus {xxxx} for two-byte codes cp932 lacks (button and icon glyphs)."""
import re
def lead(c): return 0x81 <= c <= 0x9f or 0xe0 <= c <= 0xfc
def dec(b):
    o = []; i = 0; n = len(b)
    while i < n:
        c = b[i]
        if c < 0x80: o.append(chr(c)); i += 1
        elif lead(c):
            if i + 1 >= n: return None
            p = b[i:i + 2]
            if p[1] < 0x40 or p[1] in (0x7f, 0xfd, 0xfe, 0xff): return None
            try:
                u = p.decode('cp932'); o.append(u if not '\ue000' <= u <= '\uf8ff' and u.encode('cp932') == p else '{%02x%02x}' % (p[0], p[1]))
            except UnicodeError: o.append('{%02x%02x}' % (p[0], p[1]))
            i += 2
        elif 0xa1 <= c <= 0xdf: o.append(bytes([c]).decode('cp932')); i += 1
        elif c == 0xff and i + 1 < n: o.append('{ff%02x}' % b[i + 1]); i += 2      # script condition prefix
        else: return None
    return ''.join(o)
_t = re.compile(r'\{([0-9a-f]{4})\}')
def enc(s):
    o = b''; i = 0
    for m in _t.finditer(s): o += s[i:m.start()].encode('cp932') + bytes.fromhex(m[1]); i = m.end()
    return o + s[i:].encode('cp932')
