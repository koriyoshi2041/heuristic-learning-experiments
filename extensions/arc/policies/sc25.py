import numpy as np
from vision import parts
from collections import deque

D = {1: (-1, 0), 2: (1, 0), 3: (0, -1), 4: (0, 1)}


def route(g):
    if (g[:10, :10] == 15).any():
        yield from spells(g)
        return
    tokens = list(parts(g, [9, 10]))
    if len(tokens) != 4:
        return
    y, x = next((y, x) for y, x, h, w, c, n in tokens if c == 10 and n == 16)
    player = [(r, j, h, w, c) for r, j, h, w, c, n in tokens if n == 8]
    if len(player) != 2:
        return
    i = min(t[0] for t in player)
    j = min(t[1] for t in player)

    def cast(g):
        for y0 in (50, 55, 60):
            for x0 in (25, 30, 35):
                if g[y0, x0] == 0:
                    g = yield (x0, y0)
        return g

    if g[51, 15] == 15:
        for _ in range(abs(j - x) // 4 - 2):
            g = yield 3
        g = yield from cast(g)
        for _ in range(6):
            g = yield 3
        return
    if (g[51:59, 12:20] == 11).any():
        g = yield from cast(g)
        i, j = next((r, s) for r, s, h, w, c, n in parts(g, [9]) if n == 8)
    elif (g[51:59, 12:20] == 6).any():
        ty, tx = next((r, s) for r, s, h, w, c, n in parts(g[:47], [6]) if n >= 8)
        while j < tx - 12:
            g = yield 4
            j += 4
        g = yield from cast(g)
    else:
        return
    q = deque([((i, j), [])])
    seen = set()
    while q:
        (r, s), steps = q.popleft()
        if (r, s) in seen:
            continue
        seen.add((r, s))
        if (r, s) == (y, x):
            for a in steps:
                yield a
            return
        for a, (dy, dx) in D.items():
            u, v = r + dy * 4, s + dx * 4
            if (
                0 <= u <= 43
                and 0 <= v <= 58
                and not np.isin(g[u : u + 4, v : v + 4], [5, 4, 13]).any()
            ):
                q.append(((u, v), steps + [a]))


def spells(g):
    # Each symbol on the left represents a pattern of clicks.
    book = {}
    for y in [1, 12, 23]:
        if g[y - 1, 0] != 3:
            continue
        for i in range(3):
            for j in range(3):
                c = int(g[y + 3 * i, 1 + 3 * j])
                if c in (11, 15, 6):
                    book.setdefault(c, []).append((25 + 5 * j, 50 + 5 * i))

    def cast(c):
        nonlocal g
        for p in book[c]:
            g = yield p

    def player():
        s = [(y, x, n) for y, x, h, w, c, n in parts(g[:47], [9, 10]) if n <= 8]
        return min(t[0] for t in s), min(t[1] for t in s), 4 if s[0][2] == 8 else 2

    def plan(ok):
        y, x, w = player()
        q = deque([(y, x, [])])
        seen = set()
        while q:
            r, s, path = q.popleft()
            if (r, s) in seen:
                continue
            seen.add((r, s))
            if ok(r, s, w):
                return path
            for a, (dy, dx) in D.items():
                i, j = r + w * dy, s + w * dx
                if (
                    0 <= i <= 47 - w
                    and 0 <= j <= 62 - w
                    and not np.isin(g[i : i + w, j : j + w], [5, 3, 13, 12, 4]).any()
                ):
                    q.append((i, j, path + [a]))
        return None

    def walk(path):
        nonlocal g
        for a in path:
            g = yield a

    def hit(y, x):
        # Fire along the corridor, with the whole beam fitting the passage.
        def aim(i, j, w):
            if i in range(y, y + 5 - w) and j != x:
                if not np.isin(
                    g[i : i + w, min(x + 4, j + w) : max(x, j)], [5, 3, 13, 12]
                ).any():
                    return 3 if x < j else 4
            if j in range(x, x + 5 - w) and i != y:
                if not np.isin(
                    g[min(y + 4, i + w) : max(y, i), j : j + w], [5, 3, 13, 12]
                ).any():
                    return 1 if y < i else 2
            return None

        path = plan(aim)
        if path is None:
            return
        yield from walk(path)
        a = aim(*player())
        if not path or path[-1] != a:
            yield from walk([a])
        yield from cast(6)

    def grow():
        def fits(i, j, w):
            for r in (i, i - 2):
                for s in (j, j - 2):
                    if not np.isin(g[r : r + 4, s : s + 4], [5, 4, 3, 13, 12]).any():
                        return True
            return False

        yield from walk(plan(fits))
        yield from cast(15)

    y, x = next((y, x) for y, x, h, w, c, n in parts(g, [10]) if n == 16)
    switches = sorted((j, i) for i, j, h, w, c, n in parts(g[:47], [6]) if n == 12)
    if 11 not in book:
        # Reach the mouth before shrinking.
        j, i = switches[0]
        path = plan(
            lambda r, s, w: r <= i + 2 < r + w
            and s - w < j + 24
            and 5 in g[r : r + 4, s - 1]
        )
        if path is None:
            return
        yield from walk(path)
        yield from cast(15)
        yield from hit(i, j)
        yield from grow()
    else:
        yield from cast(15)
        yield from cast(11)
        for j, i in switches:
            yield from hit(i, j)
        yield from grow()
        yield from cast(11)
        for j, i in switches:
            if g[i, j] == 6:
                # A different teleport landing can put the remaining switch in range.
                yield from hit(i, j)
                yield from cast(11)
    path = plan(lambda r, s, w: (r, s) == (y, x))
    if path:
        yield from walk(path)
