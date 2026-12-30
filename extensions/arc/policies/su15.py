import numpy as np
from vision import parts
from math import hypot

colors = [10, 6, 15, 11]


def objects(g):
    return [
        (x + w // 2, y + 10 + h // 2, colors.index(c))
        for y, x, h, w, c, n in parts(g[10:63], colors)
        if w == h and n == w * h
    ]


def sites(g):
    return [
        (x + w // 2, y + 10 + h // 2)
        for y, x, h, w, c, n in parts(g[10:63], [9])
        if h >= 7
    ]


def route(g):
    if 14 in g[1:8] or 13 in g[1:8]:
        yield from herd(g)
        return
    if 8 in g[10:63]:
        yield from feed(g)
        return
    if 7 in g[10:63]:
        yield from pursuit(g)
        return
    goals = sites(g)
    needs = sorted(
        [colors.index(c) for y, x, h, w, c, n in parts(g[:9, 17:], colors) if h <= 4]
    )
    if not goals or not needs:
        return
    prev = set()
    for _ in range(45):
        points = sorted(objects(g))
        if not points or tuple(points) in prev:
            return
        prev.add(tuple(points))
        best = None

        def offer(i, j, x, y, cost):
            nonlocal best
            if not 2 <= x <= 61 or not 11 <= y <= 60:
                return
            for k, (u, v, z) in enumerate(points):
                dx = max(0, u - x - (z + 1) // 2, x - u - z // 2)
                dy = max(0, v - y - (z + 1) // 2, y - v - z // 2)
                if (dx * dx + dy * dy <= 64) != (k == i or k == j):
                    return
            item = cost, (x, y)
            if best is None or item < best:
                best = item

        counts = [sum(z == i for u, v, z in points) for i in range(4)]
        done = {
            i: min(goals, key=lambda p: hypot(x - p[0], y - p[1]))
            for i, (x, y, c) in enumerate(points)
            if c in needs
            and counts[c] <= needs.count(c)
            and min(hypot(x - p[0], y - p[1]) for p in goals) < 3
        }
        for i, (x, y, c) in enumerate(points):
            if i in done:
                continue
            if c > max(needs):
                return
            candidates = [
                (j, u, v)
                for j, (u, v, z) in enumerate(points)
                if z == c and j != i and counts[c] > needs.count(c)
            ]
            if not candidates and c in needs:
                candidates = [
                    (i, u, v) for u, v in goals if (u, v) not in done.values()
                ]
            for j, u, v in candidates:
                d = hypot(u - x, v - y)
                if d < 19 and i < j:
                    for a in range((x + u) // 2 - 4, (x + u) // 2 + 5):
                        for b in range((y + v) // 2 - 4, (y + v) // 2 + 5):
                            val = (
                                -500
                                + c * 60
                                + d
                                + min(hypot(a - p, b - q) for p, q in goals) * 0.4
                            )
                            offer(i, j, a, b, val)
                for a in range(max(x - 9, 2), min(x + 10, 62)):
                    for b in range(max(y - 9, 11), min(y + 10, 61)):
                        dd = hypot(a - u, b - v)
                        if dd >= d:
                            continue
                        val = c * 25 + dd + (0 if i != j else 150)
                        if best is None or val < best[0]:
                            offer(i, i, a, b, val)
        if best is None:
            return
        g = yield best[1]


def distance(p, q):
    return hypot(p[0] - q[0], p[1] - q[1])


def reaches(point, p):
    u, v, z = point
    s = (1, 2, 3, 4, 5, 7)[z]
    x, y = p
    return (
        max(0, u - x - s // 2, x - u - (s - 1) // 2) ** 2
        + max(0, v - y - s // 2, y - v - (s - 1) // 2) ** 2
        <= 64
    )


def lens(points, a, b, dest):
    x, y, _ = a
    opts = [
        (i, j)
        for i in range(max(2, x - 11), min(62, x + 12))
        for j in range(max(11, y - 11), min(61, y + 12))
        if reaches(a, (i, j))
        and reaches(b, (i, j))
        and all(t == a or t == b or not reaches(t, (i, j)) for t in points)
    ]
    return min(opts, key=lambda p: distance(p, dest)) if opts else None


def pursuit(g):
    goal = sites(g)[0]
    init = objects(g)
    if not init:
        return
    groups = sorted([p for p in init if p[2] == max(u[2] for u in init)])
    if len(groups) not in (4, 8):
        return
    # Gather the exposed flank first. For each group of four, angle the
    # first two moves towards each other before the next merge.
    if len(groups) == 8:
        groups = groups[4:] + groups[:4]
    for j in range(0, len(groups), 4):
        piece = groups[j : j + 4]
        if len(groups) == 8:
            piece = sorted(piece, key=lambda p: p[1])
        for i in (0, 2):
            a, b = piece[i : i + 2]
            others = piece[2 - i : 4 - i]
            dest = (
                (sum(p[0] for p in others) / 2, sum(p[1] for p in others) / 2)
                if len(groups) == 8
                else goal
            )
            if len(groups) == 8:
                dest = (dest[0] - 7 if j == 0 else dest[0] + 2, dest[1])
            p = lens(objects(g), a, b, dest)
            if p is None:
                return
            g = yield p
        if len(groups) == 8:
            pts = [p for p in objects(g) if p[2] == 1]
            if len(pts) != 2:
                return
            t = (12, 38) if not j else (22, 37)
            p = lens(objects(g), *pts, t)
            if p is None:
                return
            g = yield p
    for _ in range(9):
        pts = objects(g)
        if not pts:
            return
        advanced = [u for u in pts if u[2] == max(p[2] for p in pts)]
        if len(advanced) == 2:
            a, b = advanced
            t = lens(pts, a, b, goal)
            if t is None:
                a, b = sorted(advanced, key=lambda x: -distance(x, goal))
                t = lens(pts, a, a, goal)
        elif len(advanced) == 1:
            t = lens(pts, advanced[0], advanced[0], goal)
        else:
            return
        if t is None:
            return
        g = yield t


def pieces(g):
    out = []
    for y, x, h, w, c, n in parts(g[10:63], [10, 6, 15, 11, 12, 8]):
        if n == h * w:
            out.append((x + w // 2, y + 10 + h // 2, [10, 6, 15, 11, 12, 8].index(c)))
    return sorted(out)


def feed(g):
    goals = sorted(sites(g))
    if len(goals) != 2:
        return
    wait = (1, 48)
    if len(pieces(g)) == 1:
        for _ in range(16):
            p = pieces(g)[0]
            if p[2] <= 3:
                break
            g = yield wait
        goal = min(goals, key=lambda q: distance(p, q))
        for _ in range(8):
            p = pieces(g)[0]
            g = yield (wait if distance(p, goal) < 3 else lens([p], p, p, goal))
    else:
        # Make one yellow square from four pairs on the left while
        # a second one is made by predation on the right.
        pts = pieces(g)
        a, b, c, d = [p for p in pts if p[2] == 1]
        for u, v in ((a, b), (c, d)):
            t = lens(pieces(g), u, v, goals[0])
            if t is None:
                return
            g = yield t
        a, b = [p for p in pieces(g) if p[2] == 2]
        p = lens(pieces(g), a, b, goals[0])
        if p is None:
            return
        g = yield p
        for goal in goals:
            for _ in range(6):
                pts = pieces(g)
                p = min(pts, key=lambda q: distance(q, goal))
                if distance(p, goal) < 3:
                    break
                t = lens(pts, p, p, goal)
                if t is None:
                    return
                g = yield t


def pink(g):
    return sorted((x + 1, y + 9) for y, x, h, w, c, n in parts(g[10:63], [7]) if w == 3)


def green(g):
    return sorted(
        (int(x), int(y) + 10)
        for y, x in np.argwhere(g[10:63] == 14)
        if g[y + 8, x] == 14 and g[y + 10, x - 2] == 14 and g[y + 10, x + 2] == 14
    )


def herd(g):
    # The left and right pairs of hunters have different uses: a bite
    # can decrease a block's size, and a union can satisfy a target.
    goals = sorted(sites(g))
    if len(goals) == 3:
        yield from crown(g, goals)
        return
    if len(goals) != 4:
        return
    a, b, red = pieces(g)
    upper, lower, right, _ = goals
    p = lens([a, b], a, b, lower)
    g = yield p
    g = yield lower
    # Bring the lowest hunter back towards the other two.
    x, y = max(pink(g), key=lambda p: p[1])
    g = yield x + 4, y - 2
    a, b = sorted(pink(g), key=lambda p: -p[1])[:2]
    g = yield max(a[0], b[0]) + 6, (a[1] + b[1] + 1) // 2
    x, y = green(g)[0]
    g = yield x + 6, y - 6
    orange = min(pieces(g), key=lambda p: distance(p, upper))
    g = yield lens([orange], orange, orange, upper)
    for _ in range(4):
        x, y = green(g)[0]
        g = yield lens([(x, y, 4)], (x, y, 4), (x, y, 4), right)


def crown(g, goals):
    # Push the upper hunter down first. Bring two pairs together while
    # leaving time for one bite before combining the two green hunters.
    _, left, right = goals
    a, b, red = pieces(g)
    g = yield lens([a, b], a, b, left)
    x, y = min(pink(g)[-2:], key=lambda p: p[1])
    g = yield x, y + 5
    x, y = min(pink(g)[:2], key=lambda p: p[1])
    g = yield x + 2, y + 2
    a, b = pink(g)
    g = yield min(a[0], b[0]) - 1, (a[1] + b[1]) // 2 - 1
    u, v = green(g)
    g = yield u[0] + 8, u[1] + 3
    u, v = green(g)
    g = yield u[0] + 3, u[1] + 6
    a, b = green(g)
    g = yield (a[0] + b[0]) // 2 - 2, (a[1] + b[1]) // 2 - 1
    for goal in (right, left):
        for _ in range(3):
            a = min(pieces(g), key=lambda q: distance(q, goal))
            if distance(a, goal) < 3:
                break
            g = yield lens([a], a, a, goal)
