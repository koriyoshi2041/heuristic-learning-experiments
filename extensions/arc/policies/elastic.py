import numpy as np
from vision import parts
from collections import deque, defaultdict
from itertools import permutations
from functools import lru_cache


def solve(g, cursor, dots):
    targets = defaultdict(int)
    for i, (y, x, c) in enumerate(dots):
        targets[c] |= 1 << i
    stations = [
        (x, y, x + w - 1, y + h - 1, int(g[y + 2, x + 2]))
        for y, x, h, w, c, n in parts(g, [2])
        if w == h and w >= 5
    ]
    barrier = [
        (x, y, x + w - 1, y + h - 1) for y, x, h, w, c, n in parts(g, [1]) if w > 4
    ]

    def touches(seg, r):
        x, y, u, v = seg
        return x <= r[2] and y <= r[3] and u >= r[0] and v >= r[1]

    @lru_cache(None)
    def info(seg):
        if any(touches(seg, b) for b in barrier):
            return None
        paint = set(c for *r, c in stations if touches(seg, r))
        mask = sum(
            1 << i for i, (y, x, c) in enumerate(dots) if touches(seg, (x, y, x, y))
        )
        return mask, paint

    shapes = []
    for c in range(6, 16):
        rows, cols = [np.where((ar == c).sum(1) > 5)[0].tolist() for ar in (g, g.T)]
        if len(rows) == len(cols) == 2:
            shapes.append((c, (cols[0], rows[0], cols[-1], rows[-1]), 0))
        if len(rows) == len(cols) == 1:
            x, y = cols[0], rows[0]
            r = max(abs(int(i) - x) for i in np.where(g[y] == c)[0])
            rv = max(abs(int(i) - y) for i in np.where(g[:, x] == c)[0])
            shapes.append((c, (x, y, x, y), (r, rv)))
    if len(shapes) != len(cursor):
        return
    shapes.sort(
        key=lambda s: min(
            range(len(cursor)),
            key=lambda i: abs(cursor[i][1] * 2 - s[1][0] - s[1][2])
            + abs(cursor[i][0] * 2 - s[1][1] - s[1][3]),
        )
    )
    dirs = [(0, -3), (0, 3), (-3, 0), (3, 0)]

    def search(c, state, r):
        @lru_cache(None)
        def line(x, y, h):
            if not (0 <= x < 64 and 0 <= y < 63):
                return None
            return info((x - r[0], y, x + r[0], y) if h else (x, y - r[1], x, y + r[1]))

        @lru_cache(None)
        def box(x, y, u, v):
            if u <= x or v <= y or min(x, y) < 0 or max(u, v) > 63:
                return None
            segs = [
                info(a)
                for a in ((x, y, u, y), (x, v, u, v), (x, y, x, v), (u, y, u, v))
            ]
            if None in segs:
                return None
            z, b = 0, set()
            for m, co in segs:
                z |= m
                b.update(co)
            return z, b

        plans = {}
        start = (*state, c)
        q = deque([start])
        parent = {start: None}
        while q:
            old = q.popleft()
            x, y, u, v, color = old
            for a, (dx, dy) in enumerate(dirs, 1):
                i, j, k, l = x + dx, y + dy, u + dx, v + dy
                if r:
                    h = line(i, j, True)
                    w = line(k, l, False)
                    if h is None:
                        i, j = x, y
                        h = line(i, j, True)
                    if w is None:
                        k, l = u, v
                        w = line(k, l, False)
                    if h is None or w is None or abs(i - k) > r[0] or abs(j - l) > r[1]:
                        continue
                    mask = h[0] | w[0]
                    paints = h[1] | w[1]
                else:
                    opt = box(i, j, k, l)
                    if opt is None:
                        if dx:
                            if x + dx < 0 or u + dx > 63:
                                continue
                            if dx < 0:
                                i = x
                            else:
                                k = u
                            if (v - y) % 6 == 0:
                                j -= 3
                            else:
                                l += 3
                        else:
                            if y + dy < 0 or v + dy > 63:
                                continue
                            if dy < 0:
                                j = y
                            else:
                                l = v
                            if (u - x) % 6 == 0:
                                i -= 3
                            else:
                                k += 3
                        opt = box(i, j, k, l)
                    if opt is None:
                        continue
                    mask, paints = opt
                if len(paints) > 1:
                    continue
                nc = next(iter(paints), color)
                new = i, j, k, l, nc
                if new in parent:
                    continue
                parent[new] = old, a
                if (
                    nc in targets
                    and nc not in plans
                    and mask & targets[nc] == targets[nc]
                ):
                    path = []
                    t = new
                    while parent[t]:
                        t, b = parent[t]
                        path.append(b)
                    plans[nc] = path[::-1]
                    if len(plans) == len(targets) or not stations:
                        return plans
                q.append(new)
            if len(parent) > 300000:
                break
        return plans

    choices = []
    for st in shapes:
        choices.append(search(*st))
    paths = [
        sum((p[c] + [5] for c, p in zip(perm, choices)), [])
        for perm in permutations(targets)
        if len(perm) == len(shapes) and all(c in p for c, p in zip(perm, choices))
    ]
    if paths:
        path = min(paths, key=len)[:-1]
        for a in path:
            yield a
