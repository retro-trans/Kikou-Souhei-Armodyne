"""Armodyne disc access: raw packs behind the ISO filesystem, the encrypted index and the decompressors.

Disc: sector 590628 holds three (LBA, size) pairs.  Pack 0 starts with 0x74F (offset, size) entries, each
word offset by a PRNG (0x176c90/0x176c9c, seed 0).  Packs 1 and 2 (voice/streams, movies) are not encrypted.
"""
import ctypes, os, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
ISO = os.path.join(ROOT, 'Kikou Souhei Armodyne (Japan) [PS2].iso')
SRC = os.path.join(ROOT, 'work', 'source')
HDR_LBA, N0 = 590628, 0x74f
_dll = None

def lib():
    global _dll
    if _dll is None: _dll = ctypes.CDLL(os.path.join(HERE, 'native', 'unpack.dll'))
    return _dll

def prng(seed=0):
    s = seed
    while True:
        s = (s * 5 + 0x35733573) & 0xffffffff; yield s

def crypt(b, sign=-1):
    """sign=-1 decrypts, +1 encrypts (the game subtracts the stream)."""
    g = prng(); n = len(b) // 4
    return struct.pack('<%dI' % n, *((w + sign * next(g)) & 0xffffffff for w in struct.unpack('<%dI' % n, b[:n * 4])))

def packs(f):
    f.seek(HDR_LBA * 2048); h = struct.unpack('<6I', f.read(24))
    return [(h[i], h[i + 1]) for i in (0, 2, 4)]

def index0(f):
    lba, _ = packs(f)[0]; f.seek(lba * 2048); d = crypt(f.read(N0 * 8))
    return [struct.unpack_from('<II', d, i * 8) for i in range(N0)]

def size_of(b):
    n = ctypes.c_int(); h = lib().header(bytes(b[:8]), min(len(b), 8), ctypes.byref(n))
    return (h, n.value) if h > 0 else (-1, -1)

def unpack(b, limit=64 << 20):
    """-> (data, bytes used) or (None, 0)"""
    b = bytes(b); h, n = size_of(b)
    if h < 0 or b[0] not in (0, 3, 4, 7, 8, 9, 12) or n == 0 or n > limit: return None, 0
    out = ctypes.create_string_buffer(n + 1024); u = ctypes.c_int()
    r = lib().unpack(b, len(b), out, n + 1024, ctypes.byref(u))
    return (out.raw[:n], u.value) if r == n else (None, 0)

_pk = None
def pack(b, method=8):
    """Compress; falls back to a stored block (method 0) when that is smaller."""
    global _pk
    if _pk is None: _pk = ctypes.CDLL(os.path.join(HERE, 'native', 'pack.dll'))
    b = bytes(b); n = len(b); cap = n + n // 4 + 4096; o = ctypes.create_string_buffer(cap)
    r = _pk.pack(b, n, o, cap, method); assert r > 0
    out = o.raw[:r]; u, _ = unpack(out); assert u == b, 'pack round trip failed'
    return out
