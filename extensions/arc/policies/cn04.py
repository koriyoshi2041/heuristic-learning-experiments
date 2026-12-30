import numpy as np
from collections import Counter
from itertools import product


def plus(S, a, b):
    return frozenset((x + a, y + b) for x, y in S)


def rot(S, h):
    return frozenset((h - 1 - y, x) for x, y in S)


def parse(g):
    bg = Counter(g[1:].ravel().tolist()).most_common(1)[0][0]
    z = np.argwhere(g == 8)
    if not len(z):
        return
    y, x = z.min(0).tolist()
    s = next(k for k in range(1, 8) if g[y + k, np.where(g[y] == 8)[0][0]] != 8)
    ox, oy = x % s, y % s
    a = g[oy::s, ox::s]
    pts = set((int(j), int(i)) for i, j in np.argwhere(a != bg) if i * s + oy >= 1)
    pieces = []
    while pts:
        q = [pts.pop()]
        for x, y in q:
            for t in [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]:
                if t in pts:
                    q.append(t)
                    pts.remove(t)
        a0 = min(x for x, y in q)
        b0 = min(y for x, y in q)
        C = frozenset((x - a0, y - b0) for x, y in q if a[y, x] != 8)
        R = frozenset((x - a0, y - b0) for x, y in q if a[y, x] == 8)
        if not C:
            continue
        pieces.append((not any(a[y, x] == 0 for x, y in q), a0, b0, C, R))
    return sorted(pieces), s, ox, oy


def route(g):
    for _ in range(8):
        if not ((g[2:] == 0).sum() in (4, 9, 16) and 4 in g[2:]):
            break
        g = yield 5
    z = parse(g)
    if not z:
        return
    pieces, s, ox, oy = z
    if not 1 < len(pieces) <= 10:
        return
    if any(not m[-1] for m in pieces):
        info = []
        fixed = set()
        for t, (_, x, y, C, R) in enumerate(pieces):
            if not R:
                u, v = min(C)
                g = yield (s * (x + u) + ox + 1, s * (y + v) + oy + 1)
                if (g[2:] == 0).sum() == s * s:
                    fixed.add(t)
                    for i in range(10):
                        g = yield 5
                        if (g[2:] == 0).sum() != s * s:
                            break
                    cells = {
                        (int(j), int(i))
                        for i, j in np.argwhere(
                            (g[oy::s, ox::s] != 4) & (g[oy::s, ox::s] != g[1, 1])
                        )
                        if i * s + oy >= 2
                    }
                    x = min(u for u, v in cells)
                    y = min(v for u, v in cells)
                    C = plus(cells, -x, -y)
                R = frozenset(
                    (u, v) for u, v in C if g[(y + v) * s + oy, (x + u) * s + ox] == 8
                )
                C = C - R
            if not R:
                return
            info.append((True, x, y, C, R))
        pieces = info
    else:
        fixed = set()
    U = (64 - ox) // s
    V = (64 - oy) // s
    options = []
    for _, x, y, C, R in pieces:
        oo = []
        for _ in range(4):
            oo.append((C, R))
            h = max(y for x, y in C | R) + 1
            C, R = rot(C, h), rot(R, h)
        options.append(oo)
    best = None
    count = 0

    def search(C, R, open, remain, layout):
        nonlocal best, count
        count += 1
        if count > 30000:
            return
        if not remain:
            if open:
                return
            for r in range(4):
                pos = []
                for i, (a, b, k) in sorted(layout.items()):
                    S, T = options[i][k]
                    m, n = plus(S, a, b), plus(T, a, b)
                    for _ in range(r):
                        m, n = rot(m, 0), rot(n, 0)
                    pos.append(
                        (
                            min(x for x, y in m | n),
                            min(y for x, y in m | n),
                            (k + r) % 4,
                        )
                    )
                if any(pos[j][2] for j in fixed):
                    continue
                X = [x for x, y in C | R]
                Y = [y for x, y in C | R]
                for _ in range(r):
                    X, Y = [-1 - y for y in Y], X
                for dx in range(-min(X), U - max(X)):
                    for dy in range(-min(Y), V - max(Y)):
                        seq = [(a + dx, b + dy, k) for a, b, k in pos]
                        val = sum(
                            abs(x - a)
                            + abs(y - b)
                            + k
                            + int(off and (x != a or y != b or k))
                            for (a, b, k), (off, x, y, _, _) in zip(seq, pieces)
                        )
                        if best is None or val < best[0]:
                            best = val, seq
            return
        if not open:
            return
        x, y = min(open)
        for i in remain:
            for k, (S, T) in enumerate(options[i]):
                for u, v in T:
                    a, b = x - u, y - v
                    A, B = plus(S, a, b), plus(T, a, b)
                    if A & (C | R) or B & (C | (R - open)):
                        continue
                    search(
                        C | A, R | B, open ^ B, remain - {i}, layout | {i: (a, b, k)}
                    )

    C, R = options[0][0]
    search(C, R, R, set(range(1, len(pieces))), {0: (0, 0, 0)})
    if not best:
        return
    filled = set()
    for idx, ((a, b, k), (off, x, y, C, R)) in enumerate(zip(best[1], pieces)):
        if (x, y, 0) == (a, b, k):
            continue
        if off:
            u, v = min(C, key=lambda p: ((p[0] + x, p[1] + y) in filled, p))
            g = yield (s * (x + u) + ox + 1, s * (y + v) + oy + 1)
        for _ in range(k):
            g = yield 5
        for _ in range(abs(a - x)):
            g = yield (3 if x > a else 4)
        for _ in range(abs(b - y)):
            g = yield (1 if y > b else 2)
        S, T = options[idx][k]
        filled.update(plus(S | T, a, b))
