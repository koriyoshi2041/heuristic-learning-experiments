import numpy as np
from vision import parts
from collections import Counter, deque


def read(g):
    items = sorted(parts(g, [1, 2, 6, 7, 9, 10, 11, 12, 13, 15]))
    d = Counter(w for y, x, h, w, c, n in items if h == w and n == w * w).most_common(
        1
    )[0][0]
    slots = [(y, x) for y, x, h, w, c, n in items if w == h == d]
    goals = {}
    for i, (y, x) in enumerate(slots):
        k = int(g[y - 1, x - 1])
        if (
            k not in [3, 4]
            and k == g[y + d, x + d] == g[y - 1, x + d] == g[y + d, x - 1]
        ):
            goals[i] = k
    arrows = {
        c: sorted(
            (y + h // 2, x + w // 2)
            for y, x, h, w, k, n in parts(g, [c])
            if k == c and n > 1 and x > 0 and y > 3
        )
        for c in [8, 14]
    }
    if not arrows[8]:
        return slots, goals, [((b, a), None) for a, b in arrows[14]]
    return (
        slots,
        goals,
        [
            ((b, a), (s, r))
            for a, b in arrows[8]
            for r, s in [
                min(
                    arrows[14],
                    key=lambda z: (
                        a != z[0] and b != z[1],
                        abs(a - z[0]) + abs(b - z[1]),
                    ),
                )
            ]
        ],
    )


def probe(g, buttons, slots):
    start = [tuple(g[p] for p in slots)]
    for i in range(8):
        g = yield buttons[0]
        start.append(tuple(g[p] for p in slots))
        rows = list(zip(*start))
        src = {j for j, z in enumerate(rows) if len(set(z)) > 1}
        result = {}
        for j in sorted(src):
            choices = [k for k in src if rows[k][1:] == rows[j][:-1]]
            if len(choices) != 1:
                break
            result[j] = choices[0]
        else:
            if set(result.values()) == src and src and i >= 2:
                return g, tuple(result.get(i, i) for i in range(len(slots))), i + 1
    raise ValueError("incomplete permutation")


def search(s, t, moves, actions):
    # Breadth-first from the smaller frontier. Each move has its inverse.
    if s == t:
        return []
    l, r = {s: []}, {t: []}
    a, b = [s], [t]
    while a and b and len(l) + len(r) < 150000:
        rev = len(a) > len(b)
        if rev:
            l, r, a, b = r, l, b, a
        q = []
        for u in a:
            for i, m in enumerate(moves):
                if actions[i ^ int(rev)] is None:
                    continue
                v = tuple(m[j] for j in u)
                if v in l:
                    continue
                l[v] = l[u] + [i]
                q.append(v)
                if v in r:
                    p, w = (r[v], l[v]) if rev else (l[v], r[v])
                    return p + [j ^ 1 for j in w[::-1]]
        a = q
        if rev:
            l, r, a, b = r, l, b, a
    return []


def wheels(slots, goals, arrows, sources):
    from math import gcd

    d = gcd(*(abs(a - b) for a, _ in slots for b, _ in slots if a != b))
    axes = [(-1, 0), (-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1)]
    perm = list(range(len(slots)))
    moves = []
    actions = []
    for i in goals:
        closest = min(
            (j for j in perm if j not in goals),
            key=lambda j: sum((a - b) ** 2 for a, b in zip(slots[i], slots[j])),
        )
        perm[i], perm[closest] = closest, i
    extra = {p for p, _ in arrows}
    for y, x in slots:
        center = y + d, x
        if not all(
            (center[0] + r * d * i, x + r * d * j) in slots
            for i, j in axes
            for r in [1, 2, 3]
        ):
            continue
        star = [
            [slots.index((center[0] + r * d * i, x + r * d * j)) for i, j in axes]
            for r in [1, 2, 3]
        ]
        for dr, da in [(1, 0), (0, 1)]:
            t = list(range(len(slots)))
            p = min(
                extra,
                key=lambda p: abs(p[0] - x - 4 * d * dr)
                + abs(p[1] - center[0] - 4 * d * da),
            )
            extra.remove(p)
            for r in range(3):
                for j in range(8):
                    t[star[r][j]] = star[(r + dr) % 3][(j + da) % 8]
            actions.append(p)
            moves.append(t)
    if len(extra) != 1:
        return []
    actions.extend(extra)
    moves.append(perm)
    start = tuple(sorted(i for i, p in enumerate(slots) if p in sources))
    q = deque([(start, [])])
    seen = {start}
    while q:
        s, p = q.popleft()
        if s == tuple(sorted(goals)):
            return p
        for a, m in zip(actions, moves):
            t = tuple(sorted(m[i] for i in s))
            if t not in seen:
                q.append((t, p + [a]))
                seen.add(t)
    return []


def route(g):
    slots, goals, arrows = read(g)
    moves = []
    actions = []
    if arrows and arrows[0][1] is None:
        path = wheels(slots, goals, arrows, [p for p in slots if g[p] == 11])
        if path:
            for a in path:
                g = yield a
            return
    # Repeated crosses expose the same pair of global shifts.
    if (
        arrows
        and all(b is not None for a, b in arrows)
        and len({a[0] for a, b in arrows if a[1] == b[1]}) > 1
        and len({a[1] for a, b in arrows if a[0] == b[0]}) > 1
    ):
        arrows = [next((a, b) for a, b in arrows if a[i] == b[i]) for i in [0, 1]]
    for buttons in arrows:
        g, perm, probes = yield from probe(g, buttons, slots)
        moves.extend([perm, tuple(perm.index(i) for i in range(len(slots)))])
        actions.extend(buttons)
    from itertools import permutations, product

    colors = sorted(set(goals.values()))
    s = tuple(i for c in colors for i, p in enumerate(slots) if g[p] == c)
    targets = [
        list(permutations([j for j, k in goals.items() if k == c])) for c in colors
    ]
    paths = [search(s, sum(t, ()), moves, actions) for t in product(*targets)]
    path = min(filter(bool, paths), key=len, default=[])
    for a in path:
        g = yield actions[a]
