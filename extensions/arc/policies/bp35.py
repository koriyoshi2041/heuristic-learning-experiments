import numpy as np
from heapq import heappush, heappop


def plan(g, up=True):
    m = g[3::6, 3::6].copy()
    for j in range(10):
        for i in range(10):
            patch = g[j * 6 : j * 6 + 6, i * 6 : i * 6 + 6]
            if 15 in patch:
                m[j, i] = 15
            if 12 in patch and (patch == 12).sum() < 15:
                m[j, i] = 16
    for j, i in zip(*np.where(m == 12)):
        if (g[j * 6 : j * 6 + 6, i * 6 : i * 6 + 6] == 12).sum() < 15:
            m[j, i] = 16
    if not up:
        m = m[::-1]

    def first(path):
        return next(
            (q[1:] for q in path if isinstance(q, tuple) and len(q) == 3), path[0]
        )

    xs = np.argwhere(m == 9)
    if len(xs) != 1:
        return
    y, x = map(int, xs[0])
    q = [(0, y, x, "", ())]
    seen = set()
    cand = []
    while q:
        cost, j, i, _, path = heappop(q)
        if (j, i) in seen:
            continue
        seen.add((j, i))
        if j > 0 and m[j - 1, i] == 15:
            continue
        if path and (j == 0 or m[j - 1, i] != 10):
            cand.append((j, cost, path))
        if m[j, i] == 7:
            return first(path)
        for dj, di, a in ((-1, 0, 0), (0, -1, 3), (0, 1, 4)):
            if a and j > 0 and m[j - 1, i] in (10, 7):
                continue
            u = j + dj
            v = i + di
            if not 0 <= v < m.shape[1] or u < 0 or m[u, v] not in (10, 14, 7, 12, 16):
                continue
            opt = ((v * 6 + 3, u * 6 + 3),) if m[u, v] in (14, 12) else ()
            if a and j and m[j - 1, i] == 16:
                opt += ((0, i * 6 + 3, (j - 1) * 6 + 3),)
            if a:
                opt += (a,)
            heappush(q, (cost + len(opt), u, v, str(path + opt), path + opt))
    if up and 8 in m[y + 1 :, :]:
        j, i = map(int, np.argwhere(m == 8)[-1])
        opts = []
        for k in range(x, m.shape[1]):
            if k != x and m[y, k] != 10:
                break
            if any(m[h, k] in (14, 12) for h in range(y + 1, j + 1)):
                opts.append(k)
        if opts:
            return 4 if x < min(opts) else (i * 6 + 3, j * 6 + 3)
    if 8 in m and (not cand or min(t[0] for t in cand) >= y):
        if 7 in m:
            h, k = map(int, np.argwhere(m == 7)[0])
            j, i = map(int, np.argwhere(m == 8)[0])
            if h > y:
                return (3 if k < x else 4) if x != k else (i * 6 + 3, j * 6 + 3)
        if 8 in m[y]:
            if m[y + 2, x] == 15:
                return 4
            return int(np.where(m[y] == 8)[0][0]) * 6 + 3, y * 6 + 3
        if not up and 16 in m[y + 1 :, x]:
            return x * 6 + 3, (int(np.where(m[y + 1 :, x] == 16)[0][0]) + y + 1) * 6 + 3
        if not up and 16 in m and 8 in m[:y]:
            h, k = map(int, np.argwhere(m == 8)[0])
            return k * 6 + 3, h * 6 + 3
        if up and 16 in m[y + 1 :] and 15 in m[y + 1 :]:
            if 15 in m[y + 1 :, x]:
                return 4
            j, i = map(int, np.argwhere(m == 8)[0])
            return i * 6 + 3, j * 6 + 3

        def solid(k):
            return next((h for h, c in enumerate(m[y + 1 :, k]) if c != 10), 20)

        for dx, a in [(1, 4), (-1, 3)]:
            if m[y, x + dx] == 10 and solid(x + dx) < solid(x):
                return a
        stop = next((int(c) for c in m[y + 1 :, x] if c != 10), 0)
        if stop == 15:
            for dx, a in [(1, 4), (-1, 3)]:
                if m[y, x + dx] == 10:
                    return a
        j, i = map(int, np.argwhere(m == 8)[0])
        return i * 6 + 3, j * 6 + 3
    if cand and not up:
        act = first(min(cand, key=lambda p: p[:2])[2])
        if act in (3, 4):
            k = x + (1 if act == 4 else -1)
            for j in range(y - 1, -1, -1):
                if m[j, k] == 16 and j <= 1:
                    return k * 6 + 3, j * 6 + 3
                if m[j, k] != 10:
                    break
    if cand:
        return first(min(cand, key=lambda p: p[:2])[2])


def route(g):
    if (
        np.sum(g[:, 3] == 8) > 0
        and np.sum(g[:, 3] == 8) < 15
        and 15 in g
        and not 12 in g
    ):
        yield from mine(g)
        return
    if 14 not in g and 8 not in g and 12 not in g and 15 in g:
        yield from tunnel(g)
        return
    if np.sum(g[:, 3] == 8) > 15:
        yield from ring(g)
        return
    up = True
    for _ in range(165):
        off = 0 if up else 2
        a = plan(np.roll(g, -off, axis=0), up)
        if a is None:
            return
        if isinstance(a, tuple):
            if not up:
                a = (a[0], min(63, 66 - a[1] + off))
            if g[a[1], a[0]] == 8:
                up = not up
        g = yield a


def board(g, d):
    # Collect the public map around the character and align viewport rows.
    m = {}
    off = 2 if d == 1 else 0
    for j in range(10):
        for i in range(10):
            patch = g[j * 6 + off : j * 6 + off + 6, i * 6 : i * 6 + 6]
            c = int(patch[3, 3])
            if 15 in patch:
                c = 15
            if 12 in patch:
                c = 16 if (patch == 12).sum() < 15 else 12
            m[i, j] = c
    return m


def descend(g, d, goal, exit=False):
    # Edges are whole falls. Close a support before stepping into a shaft.
    from itertools import count

    order = count()
    m = board(g, d)
    if 9 not in m.values():
        return
    x, y = next(p for p in m if m[p] == 9)
    m[x, y] = 10
    q = [(0, next(order), x, y, d, [])]
    visited = set()
    while q:
        cost, _, i, j, b, path = heappop(q)
        if (i, j, b) in visited:
            continue
        visited.add((i, j, b))
        if goal(i, j, b):
            return path
        for a, t, k in ((3, -1, b), (4, 1, b), (0, 0, -b), (6, 0, b)):
            h = i + t
            seq = []
            y0 = j
            if t and m.get((h, j)) not in (10, 12, 16, 7, 14):
                continue
            if t and m[h, j] in (12, 14):
                seq.append((h, j))
            while True:
                v = y0 + k
                u = m.get((h, v), 5)
                if u not in (10, 16, 12, 14, 7):
                    if u != 15 and (exit or 0 <= v <= 9 or goal(h, y0, k)):
                        step = seq + [a] if a != 6 else seq
                        if step:
                            heappush(
                                q,
                                (cost + len(step), next(order), h, y0, k, path + step),
                            )
                    break
                if u in (16, 12, 14):
                    step = seq + ([(h, v)] if u == 16 else []) + ([a] if a != 6 else [])
                    if step and not (a == 6 and (h, v) == (i, j + b) and u == 16):
                        heappush(
                            q, (cost + len(step), next(order), h, y0, k, path + step)
                        )
                    if u in (12, 14):
                        seq = seq + [(h, v)]
                y0 += k
                if u == 7:
                    return path + seq + ([a] if a != 6 else [])


def runroom(g, d, goal, limit=25):
    for _ in range(limit):
        path = descend(g, d, goal)
        if not path:
            return g, d
        a = path[0]
        if isinstance(a, tuple):
            a = (6 * a[0] + 3, 6 * a[1] + (5 if d == 1 else 3))
        if a == 0:
            if 8 not in board(g, d).values():
                return g, d
            x, y = max(u for u, c in board(g, d).items() if c == 8)
            a = x * 6 + 3, y * 6 + (5 if d == 1 else 3)
            d = -d
        g = yield a
    return g, d


def ring(g):
    d = -1
    # Pick a ledge at the mouth of each one-cell passage.
    for k, x, b in [
        (6, 6, 1),
        (6, 7, -1),
        (3, 8, -1),
        (8, 4, -1),
        (7, 4, 1),
        (6, 3, -1),
        (4, 2, -1),
    ]:
        g, d = yield from runroom(g, d, lambda i, j, r: i == x and r == b, k)
    for x, b in [(4, -1), (5, -1), (5, 1), (6, 1), (6, -1), (7, -1), (8, 1), (9, 1)]:
        g, d = yield from runroom(g, d, lambda i, j, r: i == x and b == r, 8)
    g, d = yield from runroom(g, d, lambda i, j, r: False)


def tunnel(g):
    # The square with a purple center makes four children, leaving its
    # own cell open. Move into that cell to bore a tunnel.
    d = -1

    def find(c):
        return sorted(u for u, v in board(g, d).items() if v == c)

    def player():
        return find(9)[0]

    def tap(x, y):
        return x * 6 + 3, y * 6 + (3 if d < 0 else 5)

    x, y = max(find(15), key=lambda t: t[1])
    edge = max(i for i, j in find(15))
    # Keep one clear row above the side exit.
    g = yield tap(x, y)
    for i in range(x, edge + 1):
        g = yield tap(i, y - 1)
    while player()[0] < edge + 2:
        g = yield 4
    x, y = player()
    door = max((i, j) for i, j in find(12) if j == y)
    g = yield tap(*door)
    while player()[0] >= door[0]:
        g = yield 3
    x, y = player()
    tip = min(find(15), key=lambda p: p[1])
    center = max(find(12))[0] // 2 + 1
    target = find(7)[-1][0] - 1
    for i in range(tip[0], center + 1):
        g = yield tap(i, tip[1])
    while player()[0] > center:
        g = yield 3
    for _ in range(24):
        if find(8):
            break
        i, j = player()
        g = yield tap(i, j - 1)
    # Turn beside the top spike and start a second shaft on the return.
    i, j = player()
    g = yield tap(i + 1, j)
    g = yield 4
    g = yield tap(*find(8)[0])
    d = 1
    for _ in range(24):
        i, j = player()
        if (i + 1, j) in find(7):
            g = yield 4
            return
        g = yield tap(i, j + 1)
        if i < target:
            i, j = player()
            g = yield tap(i + 1, j)
            g = yield 4


def mine(g):
    # Land under a child of the seed, then cut a right-angled tunnel
    # around the long wall. Orient taps using the live camera.
    d = -1

    def find(c):
        return sorted(u for u, v in board(g, d).items() if v == c)

    def player():
        return find(9)[0]

    def tap(x, y):
        return x * 6 + 3, y * 6 + (3 if d < 0 else 5)

    def walk(end):
        nonlocal g
        for _ in range(15):
            i, j = player()
            if i == end:
                return
            dx = 1 if i < end else -1
            if board(g, d)[i + dx, j] in (15, 12, 14):
                g = yield tap(i + dx, j)
            g = yield (4 if dx == 1 else 3)

    def drill(stop):
        nonlocal g
        for _ in range(30):
            i, j = player()
            if stop(i, j):
                return
            g = yield tap(i, j + d)

    def reverse():
        nonlocal g, d
        g = yield tap(*min(find(8)))
        d = -d

    x, y = find(15)[0]
    gap = min(
        i for i in range(x + 1) if board(g, d)[i, player()[1] - 1] == 10 and i >= 2
    )
    yield from walk(gap - 1)
    g = yield tap(x, y)
    yield from walk(gap)
    i, j = player()
    g = yield tap(i, j - 1)
    yield from walk(i - 1)
    # Remove the green cap before purple growth reaches it.
    lane = max(find(14))[0]
    g = yield tap(*max(find(14)))
    yield from drill(
        lambda i, j: board(g, d)[i + 1, j] == 15
        and board(g, d)[i + 1, j + 1] == 5
        and not find(14)
    )
    yield from walk(x)
    yield from reverse()
    yield from drill(lambda i, j: board(g, d)[i + 2, j] != 5)
    yield from walk(9)
    yield from reverse()
    yield from drill(lambda i, j: board(g, d)[i, j - 1] == 12)
    yield from walk(lane)
    i, j = player()
    g = yield tap(i, j - 1)
    seed = min((p for p in find(15) if p[1] == 0), default=None)
    if not seed:
        return
    for k in range(seed[0], lane - 1, -1):
        g = yield tap(k, seed[1])
    side = min(find(14))[0]
    yield from drill(lambda i, j: board(g, d)[side, j] == 14)
    yield from walk(0)
    # Clear the descending shaft one red stop at a time.
    for _ in range(18):
        if find(7):
            yield from walk(find(7)[0][0])
            return
        yield from reverse()
