import numpy as np
from collections import deque

directions = {1: (-1, 0), 2: (1, 0), 3: (0, -1), 4: (0, 1)}


def route(g):
    y, x = np.where(g == 9)
    r, c = np.where(g == 14)
    start = ((int(y.min()) + int(y.max())) // 2, (int(x.min()) + int(x.max())) // 2)
    goal = ((int(r.min()) + int(r.max())) // 2, (int(c.min()) + int(c.max())) // 2)
    n = int(x.max() - x.min() + 1)
    d = 2 * n

    def target(i, j, dy, dx):
        z, w = i + d * dy, j + d * dx
        if (
            0 <= z < 63
            and 0 <= w < 64
            and g[i + n * dy, j + n * dx] != 5
            and g[z, w] != 5
        ):
            return z, w

    enemies = []
    for yy, xx in np.argwhere(g == 15):
        i, j = int(yy), int(xx)
        u = start[0] + round((i - start[0]) / d) * d
        v = start[1] + round((j - start[1]) / d) * d
        enemies.append((u, v, int(np.sign(i - u)), int(np.sign(j - v)), int(g[u, v])))
    from functools import lru_cache

    @lru_cache(None)
    def tick(enemy, t):
        u, v, r, c, color = enemy[:5]
        if color == 8:
            return enemy
        if color == 13:
            p = (u, v)
            path = []
            while p:
                p = target(*p, r, c)
                path.append(p)
                if p == t:
                    return (u, v, r, c, 11, tuple(path))
            return enemy
        if color == 11:
            trail = enemy[-1] + (t,)
            pos = trail[0]
            next_pos = trail[1]
            return (
                *pos,
                (next_pos[0] - pos[0]) // d,
                (next_pos[1] - pos[1]) // d,
                11,
                trail[1:],
            )
        t = target(u, v, r, c)
        if t is None:
            r, c = -r, -c
            t = target(u, v, r, c)
        if t is None:
            return enemy
        u, v = t
        if target(u, v, r, c) is None:
            r, c = -r, -c
        return u, v, r, c, color

    e0 = tuple(enemies)
    queue = deque([(start, e0, [])])
    seen = {(start, e0)}
    while queue and len(seen) < 100000:
        (i, j), enemies, p = queue.popleft()
        if (i, j) == goal:
            return p
        blocked = {target(*e[:4]) for e in enemies}
        for a, (dy, dx) in directions.items():
            t = target(i, j, dy, dx)
            if t is None or t in blocked:
                continue
            es = tuple(tick(e, t) for e in enemies if e[:2] != t)
            if any(q[:2] == t for q in es):
                continue
            key = t, es
            if key in seen:
                continue
            queue.append((t, es, p + [a]))
            seen.add(key)
    return []
