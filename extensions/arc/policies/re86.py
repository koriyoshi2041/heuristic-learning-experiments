import numpy as np
from collections import Counter, defaultdict


def shapes(g, y, x):
    def near(dy, dx):
        a, b = dy + y, dx + x
        return int(g[a, b]) if 0 <= a < 63 and 0 <= b < 64 else 5

    rays = defaultdict(list)
    for dy, dx in [(1, 1), (1, -1), (0, 1), (1, 0)]:
        c = near(dy, dx)
        if c < 6:
            continue
        r = 0
        while (
            near((r + 1) * dy, (r + 1) * dx) == c
            or near(-(r + 1) * dy, -(r + 1) * dx) == c
        ):
            r += 1
        if r >= 3:
            rays[c].extend((k * dy, k * dx) for k in range(-r, r + 1))
    diamonds = []
    for r in range(4, 23):
        pat = {(j, i) for j in range(-r, r + 1) for i in (r - abs(j), abs(j) - r)}
        c, n = Counter(near(*p) for p in pat).most_common(1)[0]
        if c >= 6 and n > len(pat) * 0.8:
            diamonds.append((c, pat))
    if diamonds:
        return diamonds[0]
    if rays:
        c = max(rays, key=lambda c: len(rays[c]))
        return c, set(rays[c])


def route(g):
    dots = [
        (int(y), int(x), int(g[y, x]))
        for y, x in zip(*np.where(g > 5))
        if np.sum(g[y - 1 : y + 2, x - 1 : x + 2] == 4) >= 6
    ]
    cursor = []
    for _ in range(9):
        loc = np.argwhere(g == 0).tolist()
        if len(loc) != 1:
            return
        y, x = loc[0]
        if (y, x) in cursor:
            break
        cursor.append((y, x))
        g = yield 5
    if (g[1:-1, 1:-1] == 1).sum() >= 30:
        import elastic

        yield from elastic.solve(g, cursor, dots)
        return
    models = [shapes(g, y, x) for y, x in cursor]
    if None in models:
        return
    if any(int(np.sum(g[y - 1 : y + 2, x - 1 : x + 2] == 4)) == 6 for y, x, c in dots):
        for (y, x), (c, pat) in zip(cursor, models):
            if any((i - y, j - x) in pat and t == c for i, j, t in dots):
                a = 1 if y >= 30 else 2
                b = 3 if x >= 30 else 4
                g = yield a
                g = yield b
                dots = [
                    (
                        i,
                        j,
                        int(g[i, j])
                        if np.sum(g[i - 1 : i + 2, j - 1 : j + 2] == 4) == 8
                        else t,
                    )
                    for i, j, t in dots
                ]
                g = yield 7 - b
                g = yield 3 - a
            g = yield 5
    dp = {0: []}
    for (y, x), (c, pat) in zip(cursor, models):
        new = {}
        for cover, path in paths(g, y, x, c, pat, dots).items():
            for mask, old in dp.items():
                m = mask | cover
                if m not in new or len(old) + len(path) < len(new[m]):
                    new[m] = old + path
        dp = new
    goal = (1 << len(dots)) - 1
    if goal in dp:
        for a in dp[goal][:-1]:
            yield a


from collections import deque
from vision import parts


def paths(g, y, x, c, pat, dots):
    stations = {}
    for j, i, h, w, k, n in parts(g, [2]):
        if h == w == 6:
            for a in range(j, j + h):
                for b in range(i, i + w):
                    stations[a, b] = int(g[j + 2, i + 2])
    hits = defaultdict(set)
    for (a, b), v in stations.items():
        for j, i in pat:
            if (a - j - y) % 3 == (b - i - x) % 3 == 0:
                hits[a - j, b - i].add(v)
    masks = defaultdict(int)
    for i, (ty, tx, t) in enumerate(dots):
        for dy, dx in pat:
            masks[ty - dy, tx - dx, t] |= 1 << i
    queue = deque([(y, x, c, [])])
    seen = set()
    best = {}
    while queue:
        a, b, v, path = queue.popleft()
        if (a, b, v) in seen:
            continue
        seen.add((a, b, v))
        m = masks.get((a, b, v), 0)
        if m not in best:
            best[m] = path + [5]
        for key, (j, i) in enumerate(
            [(a - 3, b), (a + 3, b), (a, b - 3), (a, b + 3)], 1
        ):
            if not (0 <= j <= 62 and 0 <= i <= 63):
                continue
            paints = hits.get((j, i), set())
            if len(paints) > 1:
                continue
            col = next(iter(paints), v)
            if (j, i, col) not in seen:
                queue.append((j, i, col, path + [key]))
    return best
