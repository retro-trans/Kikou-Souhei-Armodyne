"""subs_find.py N Y0 Y1: find burned-in subtitles of movie N (stable thin bright strokes) -> work/build/movie/N.seg.json + montage"""
import json, subprocess, sys
import cv2, numpy as np
n, y0, y1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); H = y1 - y0; src = f'work/source/movie/{n}.pss'; out = f'work/build/movie/{n}'
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-vf', f'crop=640:{H}:0:{y0}', '-pix_fmt', 'gray', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, bufsize=1 << 24)
K = np.ones((7, 7), np.uint8); prev = None; C = []; S = []; keep = []
while len(b := p.stdout.read(640 * H)) == 640 * H:
    a = np.frombuffer(b, np.uint8).reshape(H, 640); m = cv2.morphologyEx(a, cv2.MORPH_TOPHAT, K) > 70; c = int(m.sum())
    i = 0. if prev is None else (m & prev).sum() / max(1, (m | prev).sum()); C.append(c); S.append(float(i)); prev = m; keep.append(np.packbits(m))
C = np.array(C); S = np.array(S); N = len(C); seg = []; t = 0
def M(k): return np.unpackbits(keep[k])[:640 * H].reshape(H, 640).astype(bool)
# a subtitle: a run of >= 15 frames whose strokes stay put
while t < N:
    if C[t] > 150 and t + 1 < N and S[t + 1] > .6:
        u = t + 1
        while u < N and S[u] > .6 and C[u] > 150: u += 1
        if u - t >= 15: seg.append([t, u - 1])
        t = u
    else: t += 1
# join pieces with the same strokes
J = []
for s in seg:
    if J:
        a, b = M((J[-1][0] + J[-1][1]) // 2), M((s[0] + s[1]) // 2)
        if (a & b).sum() / (a | b).sum() > .45: J[-1][1] = s[1]; continue
    J.append(s)
json.dump(dict(frames=N, count=C.tolist(), sim=[round(x, 3) for x in S], seg=J), open(out + '.seg.json', 'w'))
print(n, N, 'frames', len(J), 'subtitles'); print(J)
