import numpy as np
import heapq
from collections import deque

directions = [
    [0, 0, 7, 1],
    [1, 2, 0, 1],
    [1, 3, 2, 2],
    [2, 3, 4, 3],
    [4, 4, 5, 3],
    [6, 5, 5, 4],
    [7, 5, 6, 6],
    [7, 6, 7, 0],
]
paths = {}
for i in range(8):
    q = deque([(i, [])])
    while q:
        j, u = q.popleft()
        if (i, j) in paths:
            continue
        paths[i, j] = u
        for k, b in enumerate(directions[j]):
            q.append((b, u + [k + 1]))


def mask(v):
    return sum(1 << n for n, w in enumerate(v.ravel()) if w)


def route(g):
    target = g[3:13, 3:13]
    palette = {
        int(g[4, x]): (x, 4)
        for x in range(2, 62)
        if g[4, x - 2] == 4 and g[4, x + 2] == 4 and g[3, x] == g[5, x] != 4 and x > 18
    }
    colours = {c: mask(target == c) for c in palette}
    if not set(np.unique(target)).issubset(palette):
        return
    orig = next((v for v, (x, y) in palette.items() if g[7, x] == 0), None)
    y, x = np.indices((10, 10))
    strokes = [(2 * i, 5, mask(np.rot90(y < 5, -i))) for i in range(4)] + [
        (2 * i + 1, 5, mask(np.rot90(y <= x, -i))) for i in range(4)
    ]
    for i, (a, b) in enumerate([(31, 19), (51, 38), (31, 58), (12, 38)]):
        if g[19, 31] == 0:
            strokes.append(
                (i * 2, (a, b), mask(np.rot90((y < 3) & (x >= 3) & (x <= 6), -i)))
            )
    heap = [(0, 0, (1 << 100) - 1, None, None, [])]
    serial = 0
    best = 100
    result = []
    seen = set()
    while heap:
        n, _, left, angle, colour, ops = heapq.heappop(heap)
        if n >= best:
            break
        if (left, angle, colour) in seen:
            continue
        seen.add((left, angle, colour))
        if left & ~colours[0] == 0:
            cost = n + len(paths[0, angle]) + (orig != colour)
            if cost < best:
                best, result = cost, ops
            continue
        for i, a, m in strokes:
            visible = left & m
            if not visible:
                continue
            c = int(target.flat[(visible & -visible).bit_length() - 1])
            if visible & ~colours[c]:
                continue
            serial += 1
            cost = (
                n
                + 1
                + (len(paths[i, angle]) + (c != colour) if angle is not None else 0)
            )
            heapq.heappush(
                heap, (cost, serial, left ^ visible, i, c, [(i, a, c)] + ops)
            )
    ang = 0
    for i, a, c in result:
        for d in paths[ang, i]:
            g = yield d
        if c != orig:
            g = yield palette[c]
        g = yield a
        ang, orig = i, c
