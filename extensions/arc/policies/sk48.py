import numpy as np
from vision import parts
from collections import deque


def read(g):
    y, x, h, w, k, n = max(parts(g[:53], [4]), key=lambda z: z[-1])
    W, H = w // 6, h // 6
    cy = next(u for u, v, a, b, k, n in parts(g[:53], [6]) if a == b == 6 and v < x)
    T = tuple(
        c
        for x, c in sorted(
            (v, k)
            for u, v, a, b, k, n in parts(g[54:], range(6, 16))
            if a == b == 4 and n == 16
        )
    )
    B = tuple(
        sorted(
            ((v - x) // 6, (u - y) // 6, k)
            for u, v, a, b, k, n in parts(g[:53], range(6, 16))
            if a == b == 4 and n == 16
        )
    )
    pins = {
        (i, j)
        for i in range(W)
        if 11 in g[:y, x + i * 6 : x + i * 6 + 6]
        for j in range(H)
        if g[y + j * 6, x + i * 6 + 2] in (2, 3)
    }
    return W, H, T, pins, ((cy - y) // 6, 1, 0, B)


def run(s, W, H, T, pins):
    y, l, k, b = s
    locked = any((i, y) in pins for i in range(l - k, l))
    if l > k and not locked:
        yield 3, (y, l - 1, k, b)
    if l < W and not locked:
        r = {i: c for i, j, c in b if j == y}
        h = l
        while h in r and (h, y) not in pins:
            h += 1
        if h < W and h not in r:
            yield (
                4,
                (
                    y,
                    l + 1,
                    k,
                    tuple(
                        sorted((x + int(j == y and l <= x < h), j, c) for x, j, c in b)
                    ),
                ),
            )
        elif r[l] == T[k]:
            yield 4, (y, l + 1, k + 1, tuple(t for t in b if t[:2] != (l, y)))
    for d in [-1, 1]:
        if not 0 <= y + d < H:
            continue
        push = set()
        for x, j, c in sorted(b, key=lambda t: t[1] * d):
            if x < l and (j == y + d or (x, j - d) in push):
                if not 0 <= j + d < H:
                    break
                push.add((x, j))
        else:
            yield (
                (1 if d < 0 else 2),
                (
                    y + d,
                    l,
                    k,
                    tuple((x, j + d if (x, j) in push else j, c) for x, j, c in b),
                ),
            )


def plan(g):
    W, H, T, pins, s = read(g)
    if not T or len(T) > len(s[3]):
        return []
    for k in range(len(T)):
        q = deque([(s, [])])
        seen = {s}
        while q and len(seen) < 30000:
            r, seq = q.popleft()
            if r[2] > k:
                s = r
                for a in seq:
                    yield a
                break
            for a, u in run(r, W, H, T, pins):
                if u in seen:
                    continue
                seen.add(u)
                q.append((u, seq + [a]))
        else:
            return


def route(g):
    if 6 in extract(g)[3] and 15 in extract(g)[3]:
        for a in dual(g):
            yield a
        return
    for a in solve(g) if 6 not in extract(g)[3] or extract(g)[-1][1] > 1 else plan(g):
        yield a


import heapq


def extract(g):
    y, x, h, w, k, n = max(parts(g[:53], [4]), key=lambda z: z[-1])
    W, H = w // 6, h // 6
    cy = next(u for u, v, a, b, k, n in parts(g[:53], [6]) if a == b == 6 and v < x)
    row = (cy - y) // 6
    B = sorted(
        (k, (v - x) // 6, (u - y) // 6)
        for u, v, a, b, k, n in parts(g[:53], range(6, 16))
        if a == b == 4 and n == 16
    )
    arm = max([0] + [i + 1 for i in range(W) if g[cy + 2, x + 6 * i] in [1, 2]])
    pins = {}
    for u, v, a, b, k, n in parts(g[:y], range(6, 16)):
        if n == 4:
            i = (v - x) // 6
            pins[i] = (k, sum(g[y + j * 6, x + i * 6 + 2] in (2, 3) for j in range(H)))
    targets = {}
    for v, c, z in sorted(
        (v, k, n)
        for u, v, a, b, k, n in parts(g[54:], range(6, 16))
        if n in (4, 12, 16, 18)
    ):
        if z not in (12, 16):
            targets.setdefault(c, [])
            key = c
        else:
            targets[key].append(c)
    return (
        W,
        H,
        pins,
        targets,
        tuple(t[0] for t in B),
        (row, arm, tuple((i, j) for _, i, j in B)),
    )


def moves(s, W, H, posts, walls=set()):
    y, l, B = s
    b = set(B)
    for d in [-1, 1]:
        if 0 <= y + d < H and not any((i, y + d) in walls for i in range(l)):
            push = set()
            for x, j in sorted(B, key=lambda t: t[1] * d):
                if x < l and (j == y + d or (x, j - d) in push):
                    if not 0 <= j + d < H or (x, j + d) in walls:
                        break
                    push.add((x, j))
            else:
                yield (
                    (1 if d < 0 else 2),
                    (
                        y + d,
                        l,
                        tuple(
                            (x, j + d)
                            if (x, j) in push or (j == y and x < l)
                            else (x, j)
                            for x, j in B
                        ),
                    ),
                )
    if l:
        moved = set()
        for i in range(l):
            if (
                (i, y) in b
                and (i, y) not in posts
                and (i - 1, y) not in posts
                and (i - 1, y) not in walls
                and i > 0
                and ((i - 1, y) not in b or i - 1 in moved)
            ):
                moved.add(i)
        yield (
            3,
            (
                y,
                l - 1,
                tuple((i - 1, j) if j == y and i in moved else (i, j) for i, j in B),
            ),
        )
    if l < W and (l, y) not in walls:
        h = l
        while (h, y) in b:
            h += 1
        moved = set()
        for i in range(h - 1, -1, -1):
            if (
                (i, y) in b
                and (i, y) not in posts
                and (i + 1, y) not in posts
                and (i + 1, y) not in walls
                and i < W - 1
                and ((i + 1, y) not in b or i + 1 in moved)
            ):
                moved.add(i)
        yield (
            4,
            (
                y,
                l + 1,
                tuple((i + 1, j) if j == y and i in moved else (i, j) for i, j in B),
            ),
        )


def solve(g, limit=60000):
    W, H, pins, targets, colors, root = extract(g)
    y, x, *_ = max(parts(g[:53], [4]), key=lambda z: z[-1])
    walls = {
        (i, j)
        for i in range(W)
        for j in range(H)
        if g[y + j * 6 + 1, x + i * 6 + 1] == 5
    }
    posts = {(i, y) for i, (c, h) in pins.items() for y in range(h)}

    def value(s):
        y, l, B = s
        penalty = 0
        for k, order in targets.items():
            if k == 6:
                actual = [
                    c
                    for i, j, c in sorted(
                        (i, j, c) for (i, j), c in zip(B, colors) if j == y and i < l
                    )
                ]
            else:
                if not any(c == k for c, h in pins.values()):
                    return 999
                x = next(i for i, (c, h) in pins.items() if c == k)
                actual = [
                    c
                    for j, c in sorted(
                        (j, c)
                        for (i, j), c in zip(B, colors)
                        if i == x and (i, j) in posts
                    )
                ]
            if k == 6:
                for i, a in enumerate(order):
                    if len(actual) <= i or actual[i] != a:
                        penalty += 4 * (len(order) - i)
                        break
                if actual != order:
                    penalty += 2 * max(
                        0, len(actual) - sum(a == b for a, b in zip(order, actual))
                    )
            penalty += max(len(order), len(actual)) - sum(
                a == b for a, b in zip(order, actual)
            )
        return penalty

    q = [(0, 0, root)]
    seen = {root: (0, None, None)}
    while q and len(seen) < limit:
        f, d, s = heapq.heappop(q)
        if not value(s):
            path = []
            while seen[s][1] != None:
                _, s, a = seen[s]
                path.append(a)
            return path[::-1]
        for a, v in moves(s, W, H, posts, walls):
            if v in seen and seen[v][0] <= d + 1:
                continue
            seen[v] = (d + 1, s, a)
            heapq.heappush(q, (d + 1 + 8 * value(v), d + 1, v))
    return []


def dual(g, limit=85000):
    W, H, pins, T, C, (hy, hl, B) = extract(g)
    y, x, *_ = max(parts(g[:53], [4]), key=lambda z: z[-1])
    walls = {
        (i, j)
        for i in range(W)
        for j in range(H)
        if g[y + j * 6 + 1, x + i * 6 + 1] == 5
    }
    vx, (purple, vl) = next(iter(pins.items()))
    hrail = {i for i in range(H) if g[y + i * 6 + 2, x - 3] != 5} | {hy}
    vrail = {i for i in range(W) if g[y - 3, x + i * 6 + 2] != 5} | {vx}
    root = (hy, hl, vx, vl, B, 0)

    def moves2(s):
        h, l, v, r, B, o = s
        for a, (i, j, D) in moves((h, l, B), W, H, {(v, b) for b in range(r)}, walls):
            if i in hrail:
                yield (a, 0), (i, j, v, r, D, 0)
        for a, (i, j, D) in moves(
            (v, r, tuple((j, i) for i, j in B)),
            H,
            W,
            {(h, b) for b in range(l)},
            {(j, i) for i, j in walls},
        ):
            if i in vrail:
                yield (
                    ((3, 4, 1, 2)[a - 1], 1),
                    (h, l, i, j, tuple((j, i) for i, j in D), 1),
                )

    def value(s):
        h, l, v, r, B, o = s
        Hs = sorted((i, c) for (i, j), c in zip(B, C) if j == h and i < l)
        Vs = sorted((j, c) for (i, j), c in zip(B, C) if i == v and j < r)
        dist = 0
        if set(T[6]) & set(T[purple]):
            c = next(iter(set(T[6]) & set(T[purple])))
            x, y = B[C.index(c)]
            dx = sorted((i, j) for (i, j), k in zip(B, C) if k in T[6] and k != c)
            dy = sorted((j, i) for (i, j), k in zip(B, C) if k in T[purple] and k != c)
            cost = 0
            for z, w, k, u, t in [(dx, x, y, h, l), (dy, y, x, v, r)]:
                cost += abs(k - u) + max(0, max(w, z[-1][0]) + 1 - t)
                cost += 3 * sum(abs(j - k) for i, j in z) + 5 * (
                    max(0, z[0][0] - w + 1) + max(0, w + 1 - z[-1][0])
                )
            return cost * 2
        for z, order in [(Hs, T[6]), (Vs, T[purple])]:
            dist += 10 * (
                max(len(order), len(z)) - sum(a == b for a, (_, b) in zip(order, z))
            )
        if not dist:
            return 0
        for (i, j), c in zip(B, C):
            if c in T[6] and c not in T[purple]:
                dist += abs(h - j) + max(0, i + 1 - l)
            elif c in T[purple] and c not in T[6]:
                dist += abs(v - i) + max(0, j + 1 - r)
        return dist

    q = [(0, 0, root)]
    seen = {root: (0, None, None)}
    while q and len(seen) < limit:
        _, d, s = heapq.heappop(q)
        if not value(s):
            path = []
            while seen[s][1] != None:
                _, s, (a, i) = seen[s]
                path.append(a)
                if i != s[-1]:
                    path.append(
                        (x + s[2] * 6 + 3, y - 3) if i else (x - 3, y + s[0] * 6 + 3)
                    )
            return path[::-1]
        for a, v in moves2(s):
            dd = d + 1 + (a[1] != s[-1])
            if v in seen and seen[v][0] <= dd:
                continue
            seen[v] = (dd, s, a)
            heapq.heappush(q, (dd + value(v), dd, v))
    return []
