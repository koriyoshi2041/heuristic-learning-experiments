"""Parse tanks, pumps, lock levels and boat targets, then plan over water and boat positions."""

import numpy as np
from collections import deque
from vision import segments


def parse(g):
    r = max(range(4), key=lambda r: np.argwhere(np.rot90(g, r) == 9)[:, 0].mean())
    h = np.rot90(g, r)
    y, x = np.where(h == 9)
    base = int(y.max() + 1)
    walls = segments(h[base - 1] == 5)
    d = walls[0][1] - walls[0][0]
    caps = [(base - int(np.where(h[:, x] == 5)[0].min())) // d for x, _ in walls]
    bounds = [0] + [y for _, y in walls]
    end = [x for x, _ in walls] + [64]
    heights = []
    goals = []
    boats = []
    gates = []
    tanks = {}
    lo = []
    hi = []
    ops = []

    def xy(y, x):
        for _ in range(r):
            y, x = x, 63 - y
        return x, y

    for i, (l, u) in enumerate(zip(bounds, end)):
        # A horizontal shelf subdivides this column. The water surface is measured
        # from the common base even for elevated tanks.
        p = h[:base, l:u]
        cap = min(([64] + caps)[i], (caps + [64])[i])
        shelves = segments((p == 5).any(axis=1))
        for lower, upper in zip(
            [base] + [a for a, b in reversed(shelves)],
            [b for a, b in reversed(shelves)] + [base - cap * d],
        ):
            if lower <= upper:
                continue
            floor = (base - lower) // d
            z = h[upper:lower, l:u]
            idx = len(heights)
            lo.append(floor)
            hi.append((base - upper) // d)
            heights.append(floor + int((z == 0).sum(axis=0).max()) // d)
            for j in range(floor, hi[-1] + 1):
                tanks[i, j] = idx
            for c in np.unique(p):
                if c in (3, 0, 4, 5, 9, 7):
                    continue
                a, b = np.where(p == c)
                if not upper - 2 * d <= a.max() < lower:
                    continue
                if a.max() + 1 < upper and heights[-1] < hi[-1]:
                    continue
                targets = [
                    (j, (base - int(y) - 1) // d)
                    for j, (x, _) in enumerate(walls)
                    for y in np.where(h[:, x] == c)[0][-1:]
                ]
                if targets:
                    boats.append(idx)
                    goals.append(targets[0])
    for i, (l, u) in enumerate(walls):
        for y, v in segments(h[:, l - 1] == 9):
            k = (base - v) // d
            ops.append((tanks[i + 1, k], tanks[i, k], xy(y, l - 1)))
        for y, v in segments(h[:, u] == 9):
            k = (base - v) // d
            ops.append((tanks[i, k], tanks[i + 1, k], xy(y, u)))
        for a, b in segments(np.isin(h[:, l], [1, 12])):
            k = (base - b) // d
            if b - a >= d * 2:
                gates.append((tanks[i, k], tanks[i + 1, k], k, xy(b - 1, l)))
    return (
        tuple(heights),
        lo,
        hi,
        [({tanks.get((w, n)), tanks.get((w + 1, n))} - {None}, n) for w, n in goals],
        ops,
        tuple(boats),
        gates,
    )


def route(g):
    initial, low, caps, goals, ops, fleet, gates = parse(g)
    start = (initial, fleet)
    q = deque([start])
    seen = {start: None}
    while q and len(seen) < 600000:
        key = q.popleft()
        s, boats = key
        if goals and all(b in ok and s[b] == n for b, (ok, n) in zip(boats, goals)):
            path = []
            while seen[key]:
                key, a = seen[key]
                path.append(a)
            return path[::-1]
        for i, j, a in ops:
            if s[i] <= low[i] or s[j] >= caps[j]:
                continue
            t = list(s)
            t[i] -= 1
            t[j] += 1
            ns = tuple(t), boats
            if ns not in seen:
                seen[ns] = (key, a)
                q.append(ns)
        for i, j, h, a in gates:
            if s[i] == s[j] == h:
                ns = s, tuple(i + j - b if b in (i, j) else b for b in boats)
                if ns not in seen:
                    seen[ns] = (key, a)
                    q.append(ns)
    return []
