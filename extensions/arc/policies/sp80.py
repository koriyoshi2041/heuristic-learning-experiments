import numpy as np
from vision import parts
from itertools import groupby


def route(g):
    if (g == 15).any():
        yield from bends(g)
        return
    stride = next((h for y, x, h, w, c, n in parts(g, [9])), 0)
    if not stride:
        return
    offset = next(x for y, x, h, w, c, n in parts(g, [9])) % stride
    oy = next(y for y, x, h, w, c, n in parts(g, [9])) % stride
    while oy < 63 and (g[oy, :] == 1).all():
        oy += stride
    while offset < 63 and (g[1:63, offset] == 1).all():
        offset += stride
    if oy >= 63 or offset >= 63 or (g == 15).any():
        return
    b = g[oy + stride // 2 :: stride, offset + stride // 2 :: stride]
    H, W = b.shape
    while (b[-1] == 1).all():
        b = b[:-1]
        H -= 1
    while (b[:, -1] == 1).all():
        b = b[:, :-1]
        W -= 1
    top = 0 if (b[0] == 4).any() else H - 1
    dy = 1 if top == 0 else -1
    cups = {
        j
        for i in range(H)
        for j in range(1, W - 1)
        if b[i, j] == 12
        and 0 <= i + dy < H
        and b[i + dy, j] == b[i, j - 1] == b[i, j + 1] == 11
    }
    bars = []
    for y in range(H):
        col = 0
        while col < W:
            if b[y, col] not in (8, 9):
                col += 1
                continue
            x = col
            colour = int(b[y, col])
            while col < W and b[y, col] in (8, 9, 4):
                col += 1
            bars.append(
                (
                    y,
                    x,
                    col - x,
                    colour,
                    tuple(i - x for i in range(x, col) if b[y, i] == 4),
                )
            )
    bars.sort(key=lambda t: t[0] * dy)
    shifts = {}
    for j in range(len(bars) - 1):
        if bars[j][0] == bars[j + 1][0]:
            y, x, w, c, s = bars[j]
            shifts[x, y - 2 * dy] = y
            bars[j] = (y - 2 * dy, x, w, c, s)
    if not cups or not bars:
        return
    states = {frozenset(np.flatnonzero(b[top] == 4).tolist()): (0, [])}
    for y, kgroup in groupby(bars, key=lambda t: t[0]):
        group = list(kgroup)

        def locations(j, end, ops, n):
            if j == len(group):
                yield ops, n
                return
            _, x, w, c, s = group[j]
            for z in range(end, W + 1 - w):
                yield from locations(
                    j + 1, z + w + 1, ops + [z], n + abs(z - x) + (x != z and c == 8)
                )

        nxt = {}
        for starts, d in locations(0, 0, [], 0):
            regions = [
                (set(range(z, z + w)), {z - 1, z + w} - {-1, W}, {z + i for i in s})
                for z, (_, x, w, c, s) in zip(starts, group)
            ]
            for flow, (n, plan) in states.items():
                after = flow
                for area, side, src in regions:
                    if area & after:
                        after = (after - area) | side
                    after = after | src
                if after not in nxt or n + d < nxt[after][0]:
                    nxt[after] = n + d, plan + starts
        states = nxt
    if frozenset(cups) not in states:
        return
    _, plan = states[frozenset(cups)]
    for (y, x, w, c, s), z in sorted(zip(bars, plan), key=lambda t: -t[0][3]):
        old = shifts.get((x, y), y)
        if x == z and old == y:
            continue
        if c == 8:
            g = yield (stride * x + offset + 1, stride * old + oy + 1)
        for _ in range(abs(old - y)):
            g = yield (1 if old > y else 2)
        for _ in range(abs(x - z)):
            g = yield (3 if z < x else 4)
    yield 5


from collections import deque
from functools import lru_cache


def bends(g):
    y, x, h, w, c, _ = next(t for t in parts(g, [4]) if t[2] == t[3])
    oy, ox = np.argwhere(g == 12).min(0).tolist()
    b = g[oy + 1 : 62 : h, ox + 1 : 62 : h]
    while (b[-1] == 1).all():
        b = b[:-1]
    while (b[:, -1] == 1).all():
        b = b[:, :-1]
    H, W = b.shape
    region = b.copy()
    region[1:-1][region[1:-1] == 4] = 8
    region[np.isin(region, [15, 9])] = 8
    objects = sorted(parts(region, [8]))

    def pos(x, y):
        return x + 32 * y

    def area(s, p):
        return {p + u for u in s}

    empty = {pos(int(x), int(y)) for y, x in np.argwhere(np.isin(region, [8, 12]))}
    left = [
        i
        for i in range(1, H - 1)
        if b[i, 0] == 11 and b[i, 1] == 12 and b[i - 1, 1] == b[i + 1, 1] == 11
    ]
    keys = []
    shapes = []
    src = []
    dst = []
    if len(left) == 1:
        # One upward jet turns left, the other feeds two overlapping splits.
        a, m, z = np.where(b[0] == 11)[0][1::3].tolist()
        u, v = np.where(b[-1] == 4)[0].tolist()
        aims = {
            (2, 2, 0): (u, left[0] - 1),
            (1, m - a - 1, 0): (a + 1, left[0] - 4),
            (1, z - m - 1, 0): (m + 1, left[0] - 7),
            (1, 4, 0): (z - 5, left[0]),
        }
    else:
        right = next(
            i
            for i in range(1, H - 1)
            if b[i, -1] == 11 and b[i, -2] == 12 and b[i - 1, -2] == b[i + 1, -2] == 11
        )
        col = int(np.where(b[0] == 4)[0][0])
        aims = {
            (2, 2, 0): (col + 2, right),
            (2, 2, 1): (col - 3, right),
            (1, 5, 0): (col - 2, right - 3),
            (left[-1] - left[0] - 1, 1, 0): (col - 5, left[0] + 1),
        }
    for y, x, t, w, k, n in objects:
        shape = [
            pos(j, i) for i in range(t) for j in range(w) if region[y + i, x + j] == 8
        ]
        shapes.append(shape)
        src.append(pos(x, y))
        keys.append(
            None
            if 9 in b[y : y + t, x : x + w]
            else (ox + (x + shape[0] % 32) * h + 1, oy + (y + shape[0] // 32) * h + 1)
        )
        dst.append(pos(*aims[t, w, int(0 not in shape)]))

    @lru_cache(None)
    def solve(done):
        if len(done) == len(src):
            return []
        best = None
        for i, p in enumerate(src):
            if i in done:
                continue
            blocked = set().union(
                *(
                    area(s, dst[j] if j in done else src[j])
                    for j, s in enumerate(shapes)
                    if j != i
                )
            )
            permitted = empty - blocked
            q = deque([(p, [])])
            seen = {p}
            while q:
                z, path = q.popleft()
                if z == dst[i]:
                    rest = solve(done | {i})
                    if rest is None:
                        break
                    seq = ([keys[i]] if keys[i] or done else []) + path + rest
                    if best is None or len(seq) < len(best):
                        best = seq
                    break
                for a, d in enumerate([-32, 32, -1, 1], 1):
                    u = z + d
                    if u not in seen and area(shapes[i], u) <= permitted:
                        seen.add(u)
                        q.append((u, path + [a]))
        return best

    active = keys.index(None)
    path = solve(frozenset())
    if path is not None:
        for a in path:
            if a is None:
                z = src[active] + shapes[active][0]
                a = (ox + z % 32 * h + 1, oy + z // 32 * h + 1)
            g = yield a
        yield 5
