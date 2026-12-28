"""Print runs of printable ASCII / Shift-JIS text in a file: offset, length, text.
usage: sjis_scan.py FILE [minlen] [--jp]   (--jp: only runs holding 2-byte characters)"""
import sys

def runs(d, minlen=4):
    i, n = 0, len(d)
    while i < n:
        s = i; two = 0
        while i < n:
            c = d[i]
            if 0x20 <= c < 0x7f or c in (9, 10, 13) or 0xa1 <= c <= 0xdf: i += 1
            elif (0x81 <= c <= 0x9f or 0xe0 <= c <= 0xea) and i + 1 < n and (0x40 <= d[i+1] <= 0x7e or 0x80 <= d[i+1] <= 0xfc): i += 2; two += 1
            else: break
        if i - s >= minlen: yield s, two, d[s:i]
        i = max(i, s + 1)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    d = open(sys.argv[1], 'rb').read()
    m = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 4
    for o, two, t in runs(d, m):
        if '--jp' in sys.argv and two < 2: continue
        try: s = t.decode('cp932')
        except UnicodeDecodeError: continue
        print(f'{o:07x} {len(t):4d} {s!r}')
