import numpy as np
from collections import deque
from itertools import product


def pieces(A):
    while A:
        cells = {A.pop()}
        stack = list(cells)
        while stack:
            y, x = stack.pop()
            for t in product(range(y - 1, y + 2), range(x - 1, x + 2)):
                if t in A:
                    A.remove(t)
                    cells.add(t)
                    stack.append(t)
        yield cells


def route(g):
    v = g[:63:3, :63:3]
    markers = g[1::3, 1::3]
    axes = [(j, int(i)) for j in (0, 1) for i in np.where((v == 10).sum(1 - j) >= 8)[0]]
    shapes = list(pieces(set(map(tuple, np.argwhere(v == 5).tolist()))))
    targets = set(map(tuple, np.argwhere(v == 11).tolist()))
    if not axes or not targets or not shapes:
        return
    if len(axes) > 1:
        yield from multi(g, axes, targets, shapes, v, markers)
        return
    j, orig = axes[0]

    def mirror(p, k):
        y, x = p
        return (2 * k - y, x) if j == 0 else (y, 2 * k - x)

    def shifts(S, k):
        moves = {}
        for p in targets:
            for z in (p, mirror(p, k)):
                for d in S:
                    moves[z[0] - d[0], z[1] - d[1]] = None
        out = []
        for dy, dx in moves:
            cells = {(y + dy, x + dx) for y, x in S}
            if min(min(c) for c in cells) < 0 or max(max(c) for c in cells) >= 21:
                continue
            cover = targets.intersection(cells.union(mirror(c, k) for c in cells))
            if len(cover) * 2 >= len(S):
                out.append((len(cover), abs(dx) + abs(dy), dy, dx, cover))
        return out

    best = None
    for k in range(21) if np.any(markers[v == 10] != 10) else [orig]:
        opts = [shifts(S, k) for S in shapes]
        if any(not o for o in opts) or sum(max(u[0] for u in o) for o in opts) < len(
            targets
        ):
            continue
        for combo in product(*opts):
            if set().union(*(s[-1] for s in combo)) != targets:
                continue
            cost = sum(s[1] for s in combo) + abs(k - orig)
            if best is None or cost < best[0]:
                best = cost, k, combo
    if not best:
        return
    _, k, combo = best
    if orig != k:
        a, b = next(tuple(map(int, t)) for t in np.argwhere(v == 10))
        if markers[a, b] != 0:
            g = yield (3 * b + 1, 3 * a + 1)
        for _ in range(abs(orig - k)):
            g = yield (1 if k < orig else 2) + 2 * j
    for s, (_, _, dy, dx, _) in zip(shapes, combo):
        a, b = min(s)
        if g[3 * a + 1, 3 * b + 1] != 0:
            g = yield (3 * b + 1, 3 * a + 1)
        for _ in range(abs(dy)):
            g = yield (1 if dy < 0 else 2)
        for _ in range(abs(dx)):
            g = yield (3 if dx < 0 else 4)


def multi(g, axes, targets, shapes, v, markers):
    if len(axes) != 2 or axes[0][0] == axes[1][0]:
        return
    A, B = axes[0][1], axes[1][1]
    bits = {p: 1 << i for i, p in enumerate(targets)}
    cells = {}
    options = []
    for s in shapes:
        ops = []
        for dy in range(-min(y for y, x in s), 21 - max(y for y, x in s)):
            for dx in range(-min(x for y, x in s), 21 - max(x for y, x in s)):
                points = [(y + dy, x + dx) for y, x in s]
                base = sum(bits.get(p, 0) for p in points)
                rows = [
                    sum(bits.get((2 * a - y, x), 0) for y, x in points)
                    for a in range(21)
                ]
                cols = [
                    sum(bits.get((y, 2 * b - x), 0) for y, x in points)
                    for b in range(21)
                ]
                ops.append((dy, dx, base, rows, cols))
        options.append(ops)
    best = None
    for a in range(21):
        for b in range(21):
            section = []
            for s, ops in zip(shapes, options):
                hits = []
                for y, x, base, rows, cols in ops:
                    mask = base | rows[a] | cols[b]
                    if mask.bit_count() + len(s) < len(targets) - sum(
                        4 * len(t) for t in shapes if t != s
                    ):
                        continue
                    mask |= sum(
                        bits.get((2 * a - y - i, 2 * b - x - j), 0) for i, j in s
                    )
                    if mask.bit_count() >= len(s):
                        hits.append((mask, abs(y) + abs(x), y, x))
                section.append(hits)
            if any(not h for h in section) or sum(
                max(p[0].bit_count() for p in h) for h in section
            ) < len(targets):
                continue
            for combo in product(*section):
                m = 0
                for p in combo:
                    m |= p[0]
                if m.bit_count() != len(targets):
                    continue
                cost = abs(a - A) + abs(b - B) + sum(u[1] for u in combo)
                if best is None or cost < best[0]:
                    best = cost, a, b, combo
    if not best:
        return
    _, a, b, combo = best
    for axis, orig, new in [(0, A, a), (1, B, b)]:
        if orig == new:
            continue
        for i in range(21):
            r, c = (orig, i) if axis == 0 else (i, orig)
            if g[r * 3, c * 3] == 10:
                break
        if g[3 * r + 1, 3 * c + 1] != 0:
            g = yield (3 * c + 1, 3 * r + 1)
        for _ in range(abs(orig - new)):
            g = yield (1 if new < orig else 2) + 2 * axis
    for s, (_, _, dy, dx) in zip(shapes, combo):
        r, c = min(s)
        if g[3 * r + 1, 3 * c + 1] != 0:
            g = yield (3 * c + 1, 3 * r + 1)
        for _ in range(abs(dy)):
            g = yield (1 if dy < 0 else 2)
        for _ in range(abs(dx)):
            g = yield (3 if dx < 0 else 4)
