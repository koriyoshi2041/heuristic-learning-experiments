"""Move the supports of a joint until its centre enters the matching ring."""

import numpy as np
from vision import parts


def read(g):
    anchors = {}
    if (g == 4).any():
        poles = [(int(x), int(y)) for y, x in zip(*np.where(g == 4))]
        return {4: poles}, next(p for p in poles if g[p[1], p[0] + 1] == 0)
    active = None
    for y, x, h, w, k, n in parts(g, [0, 3]):
        if h == w == 5 and g[y + 2, x + 2] not in (0, 1, 2, 3, 5) and n == 12:
            p = x + 2, y + 2
            anchors.setdefault(int(g[p[1], p[0]]), []).append(p)
            if k == 0:
                active = p
    return anchors, active


import itertools


def orders(g, rings, anchors, active):
    for c, A in sorted(anchors.items(), key=lambda p: active not in p[1]):
        if c != 4:
            x, y = np.mean(A, axis=0).astype(int)
            signature = frozenset(
                int(v) for v in g[y - 2 : y + 3, x - 2 : x + 3].ravel() if v >= 7
            )
            if signature in rings:
                yield c, A, [rings[signature]]
    if 4 not in anchors:
        return
    poles = [p for p in anchors[4] if g[p[1], p[0]] == 4]
    anchors[4] = poles
    hubs = []
    dyes = {}
    dy, dx = np.where(
        np.array([[x * x + y * y <= 5 for x in range(-2, 3)] for y in range(-2, 3)])
    )
    for y, x in zip(*np.where((g == 0) | (g >= 6))):
        if x < 2 or y < 2 or x > 61 or y > 61:
            continue
        colors = set(map(int, g[y - 2 + dy, x - 2 + dx]))
        if colors == {0}:
            hubs.append((x, y))
        elif 0 in colors and len(colors) == 2 and max(colors) >= 6:
            dyes[max(colors)] = np.array([x, y])
    for h in sorted(hubs, key=lambda p: np.linalg.norm(np.array(p) - active)):
        A = min(
            [
                list(ps)
                for i in range(2, 5)
                for ps in itertools.combinations(poles, i)
                if tuple(np.mean(ps, axis=0).astype(int)) == h
            ],
            key=lambda ps: sum(np.linalg.norm(np.array(p) - h) for p in ps),
        )
        for p in A:
            poles.remove(p)
        anchors[h] = A
        candidates = []
        for sig, d in rings.items():
            if len(sig) in (2, 3) and sig.issubset(dyes):
                for z in itertools.permutations(sig):
                    path = [dyes[x] for x in z] + [d]
                    candidates.append(
                        (
                            sum(
                                np.linalg.norm(p - q) for p, q in zip([h] + path, path)
                            ),
                            z,
                            path,
                        )
                    )
        if not candidates:
            return
        _, z, path = min(candidates)
        for x in z:
            del dyes[x]
        yield 4, A, path


def route(g):
    anchors, active = read(g)
    tx = np.arange(3, 62)
    X, Y = np.meshgrid(tx, tx)
    pts = np.stack((X.ravel(), Y.ravel()), axis=1)
    wall = np.logical_or.reduce(
        [
            np.roll(g == 2, (dy, dx), (0, 1))
            for dx in range(-2, 3)
            for dy in range(-2, 3)
        ]
    )
    sea = np.logical_or.reduce(
        [
            np.roll(g == 10, (dy, dx), (0, 1))
            for dx in range(-2, 3)
            for dy in range(-2, 3)
        ]
    )
    if (g == 10).sum() < 100:
        sea[:] = False
    rings = {}
    dy, dx = np.where(
        np.array(
            [
                [int(x * x + y * y in (8, 10)) for x in range(-3, 4)]
                for y in range(-3, 4)
            ]
        )
    )
    Y, X = np.where(g >= 6)
    for y, x in zip(Y + 3, X + 1):
        if x > 60 or y > 60 or x < 3:
            continue
        colors = frozenset(map(int, g[y + dy - 3, x + dx - 3]))
        if min(colors) >= 6:
            rings[colors] = np.array([x, y])
    for c, A, targets in orders(g.copy(), rings, anchors, active):
        for target in targets:
            bad = set()
            for n in range(22):
                P = np.array(A)
                S = P.sum(0)
                if np.linalg.norm(S // len(P) - target) <= 2:
                    break
                best = None
                for i, p in enumerate(A):
                    centres = (pts + S - p) // len(P)
                    dist = np.sum((centres - target) ** 2, axis=1) ** 0.5
                    costs = dist + 0.8 * (active != p)
                    costs += 2 * (g[pts[:, 1], pts[:, 0]] == 10)
                    costs += 1000 * (wall | sea)[centres[:, 1], centres[:, 0]]
                    costs += 1000 * wall[pts[:, 1], pts[:, 0]]
                    costs += 0.04 * np.linalg.norm(pts - centres, axis=1)
                    for q in sum(anchors.values(), []):
                        costs += 1000 * (np.max(abs(pts - q), 1) < 5)
                        if p != q:
                            costs += 3 * (np.max(abs(centres - q), 1) < 5)
                    costs += 3 * (np.max(abs(centres - pts), 1) < 5)
                    for u, v in bad:
                        if u == p:
                            costs[(v[1] - 3) * 59 + v[0] - 3] = 1e5
                    k = np.argmin(costs)
                    item = costs[k], i, tuple(map(int, pts[k]))
                    if best is None or item < best:
                        best = item
                _, i, d = best
                p = A[i]
                if p != active:
                    g = yield p
                    active = p
                g = yield d
                if g[d[1], d[0]] == c and g[d[1], d[0] + 1] == 0:
                    A[i] = active = d
                    bad.clear()
                else:
                    bad.add((p, d))
