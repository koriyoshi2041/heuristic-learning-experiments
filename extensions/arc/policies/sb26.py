import numpy as np
from collections import defaultdict, deque
from vision import parts


def read(g):
    target = [
        int(g[1, x]) for x in range(1, 64) if g[1, x] not in (4, 5) and g[1, x - 1] == 5
    ]
    if np.sum(g[8] == 5) > 5:
        target += [
            int(g[8, x])
            for x in range(1, 64)
            if g[8, x] not in (4, 5) and g[8, x - 1] == 5
        ]
    bins = defaultdict(deque)
    for y, x, h, w, c, _ in sorted(parts(g, range(6, 16))):
        if y >= 54:
            bins[c if g[y + 1, x + 1] == c else -c].append((x + 1, y + 1))
    groups = {}
    for y in range(8, 46):
        for x in range(1, 62):
            c = int(g[y, x])
            if c < 6 or g[y, x + 1] != c or g[y + 1, x] != c or g[y + 9, x] != c:
                continue
            for r in range(x + 9, 64, 6):
                if not (g[y, r] == g[y + 1, r] == g[y + 9, r] == g[y + 8, r] == c):
                    continue
                if (
                    np.sum(g[y : y + 10, x] == c) < 8
                    or np.sum(g[y : y + 10, r] == c) < 8
                ):
                    continue
                slots = []
                for v in range(x + 4, r, 6):
                    p = int(g[y + 3, v - 1])
                    if g[y + 4, v] == 2:
                        slots.append((v, y + 4))
                    elif p >= 6:
                        slots.append(-p if g[y + 4, v] == 4 else p)
                    else:
                        break
                else:
                    groups[c] = slots
                    if g[y - 1, x] == 0:
                        root = c
                    break
    return target, bins, groups, root


def route(g):
    target, bins, groups, root = read(g)

    def match(todo, i, used, actions, vis):
        if i == len(target) and sum(used.values()) == sum(map(len, bins.values())):
            yield actions + [5]
            return
        if not todo:
            if i == len(target):
                yield actions + [5]
            return
        item, *tail = todo
        if isinstance(item, int):
            if item < 0:
                if len(todo) > 48:
                    return
                yield from match(groups[-item] + tail, i, used, actions, vis)
            elif i < len(target) and target[i] == item:
                yield from match(tail, i + 1, used, actions, vis)
            return
        if item in vis:
            yield from match([vis[item]] + tail, i, used, actions, vis)
            return
        for c, v in bins.items():
            n = used.get(c, 0)
            if n >= len(v) or c > 0 and (i >= len(target) or c != target[i]):
                continue
            yield from match(
                [c] + tail,
                i,
                used | {c: n + 1},
                actions + [v[n], item],
                vis | {item: c},
            )

    return next(match(groups[root], 0, {}, [], {}), [])
