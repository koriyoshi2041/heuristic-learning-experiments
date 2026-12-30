import numpy as np

def parts(g, colors):
    pts = set(zip(*np.where(np.isin(g, colors))))
    while pts:
        y, x = pts.pop()
        q = [(y, x)]
        for i, j in q:
            for a, b in [(i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)]:
                if (a, b) in pts and g[a, b] == g[y, x]:
                    q.append((a, b))
                    pts.remove((a, b))
        r, c = zip(*q)
        yield (
            int(min(r)),
            int(min(c)),
            int(max(r) + 1 - min(r)),
            int(max(c) + 1 - min(c)),
            int(g[y, x]),
            len(q),
        )

def segments(mask):
    a = np.diff(np.r_[0, mask, 0])
    return list(zip(np.where(a == 1)[0].tolist(), np.where(a == -1)[0].tolist()))
