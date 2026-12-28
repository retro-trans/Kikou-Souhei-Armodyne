"""PlayStation 2 .pss (MPEG program stream) access: packets, video elementary stream, pictures."""
import struct
def packets(d):
    """-> [(offset, stream id, payload offset, end)] ; pack headers have id 0xba"""
    i = 0; r = []; n = len(d)
    while i + 4 <= n:
        if d[i:i + 3] != b'\0\0\1': break
        s = d[i + 3]
        if s == 0xba: r.append((i, s, i + 14, i + 14 + (d[i + 13] & 7))); i = r[-1][3]; continue
        if s == 0xb9: r.append((i, s, i + 4, i + 4)); i += 4; continue
        l = struct.unpack_from('>H', d, i + 4)[0]; e = i + 6 + l; r.append((i, s, i + 9 + d[i + 8] if s == 0xbd or 0xc0 <= s < 0xf0 else i + 6, e)); i = e
    return r, i
def pts(d, i):
    b = d[i:i + 5]; return (b[0] >> 1 & 7) << 30 | b[1] << 22 | (b[2] >> 1) << 15 | b[3] << 7 | b[4] >> 1
def video(d, P): return b''.join(d[p:e] for _, s, p, e in P if s == 0xe0)
def units(v):
    """start codes of sequence/GOP/picture headers: [(offset, code)]"""
    r = []; i = v.find(b'\0\0\1')
    while i >= 0:
        if v[i + 3] in (0, 0xb3, 0xb7, 0xb8): r.append((i, v[i + 3]))
        i = v.find(b'\0\0\1', i + 3)
    return r
def scr(d, i):
    """system clock (90 kHz) of the pack header at i"""
    b = int.from_bytes(d[i + 4:i + 10], 'big'); return (b >> 43 & 7) << 30 | (b >> 27 & 0x7fff) << 15 | b >> 11 & 0x7fff
def margin(d, P, ends, t0, T):
    """smallest time (90 kHz) between the arrival of a picture's last byte (end offset in the video data, decode order) and its decoding"""
    import bisect
    at = []; pos = []; s = q = 0
    for o, k, p, e in P:
        if k == 0xba: s = scr(d, o)
        elif k == 0xe0: q += e - p; at.append(s); pos.append(q)
    return min((t0 + k * T - at[min(bisect.bisect_left(pos, x), len(at) - 1)], k) for k, x in enumerate(ends))
