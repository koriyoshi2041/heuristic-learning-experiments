import numpy as np
from vision import parts
from collections import defaultdict
import heapq

D = [1, -1, 32, -32]


def board(g):
    masks = np.zeros_like(g, bool)
    keys = {}
    for y, x, h, w, c, n in parts(g, [2]):
        if (h, w) not in [(7, 13), (13, 7), (5, 11), (11, 5)]:
            continue
        masks[y : y + h, x : x + w] = True
        l = (x + 3, y + 3)
        r = (x + w - 4, y + h - 4)
        if min(h, w) == 5:
            l, r = (x + 2, y + 2), (x + w - 3, y + h - 3)
        keys[int(g[y + 1, x + 1] if min(h, w) == 5 else g[y + 2, x + 2])] = (l, r)
    tiles = {}
    arms = {}
    targets = set()
    tips = set()
    rocks = set()
    for j in range(21):
        for i in range(21):
            p = j * 32 + i
            y, x = 3 * j + 1, 3 * i + 1
            a = g[y - 1 : y + 2, x - 1 : x + 2]
            if masks[y, x]:
                continue
            c = int(a[1, 1])
            if np.sum(a == 13) >= 4:
                targets.add(p)
            if c == 13:
                tips.add(p)
                c = int(a[0, 0])
                if c == 3:
                    c = int(a[2, 2])
            if c in (5, 13):
                continue
            if c in (1, 15) and c not in keys:
                if c == 1:
                    tiles[p] = 1
                else:
                    rocks.add(p)
            if c not in keys:
                continue
            tiles[p] = c
            for d, side in zip(D, [a[:, 0], a[:, -1], a[0], a[-1]]):
                if np.all(side == 3):
                    arms[p] = (d, c)
    arms2 = {}
    parent = {}
    for p, (d, c) in arms.items():
        n = 1
        while tiles.get(p + n * d) == c and p + n * d not in arms:
            n += 1
        arms2[p] = (c, d, n)
        if p + n * d in arms:
            parent[p + n * d] = p
    chains = []
    for p in arms2:
        if p in parent:
            continue
        q = p
        ls = []
        while q in arms2:
            c, d, n = arms2[q]
            ls.append((c, d, n))
            q += n * d
        rigid = []
        if tiles.get(q) == 1:
            stack = [q]
            filled = {q}
            while stack:
                a = stack.pop()
                for d in D:
                    if tiles.get(a + d) == 1 and a + d not in filled:
                        filled.add(a + d)
                        stack.append(a + d)
            rigid = [v - q for v in filled]
        chains.append((p, ls, rigid, q - ls[-1][1] in tips))
    return keys, targets, rocks, chains


def route(g):
    keys, targets, rocks, chains = board(g)
    if any(
        w == h == 7 and g[y + 3, x + 3] not in keys
        for y, x, h, w, c, n in parts(g, [2])
    ):
        yield from rotor(g, keys, targets, rocks, chains)
        return
    if any(w == h and w in (5, 7) for y, x, h, w, c, n in parts(g, [2])):
        yield from hinge(g, keys, targets, rocks, chains)
        return
    if not targets or not chains:
        return
    colors = sorted(keys)
    lengths = tuple(n for p, ls, _, _ in chains for c, d, n in ls)

    cols = [c for p, ls, _, _ in chains for c, d, n in ls]

    def cost(L):
        seen = set()
        t = []
        i = 0
        for p, ls, rigid, goal in chains:
            for c, d, _ in ls:
                for _ in range(L[i]):
                    if p in seen or p in rocks or p < 0 or p >= 21 * 32 or p % 32 >= 21:
                        return None
                    seen.add(p)
                    p += d
                i += 1
            for v in rigid:
                q = p + v
                if q in seen or q in rocks or q < 0 or q >= 21 * 32 or q % 32 >= 21:
                    return None
                seen.add(q)
            if goal:
                t.append(p - d)
        if len(t) != len(targets):
            return None
        return sum(
            min(abs(p // 32 - q // 32) + abs(p % 32 - q % 32) for q in targets)
            for p in t
        )

    q = [(0, 0, lengths)]
    prev = {lengths: None}
    while q and len(prev) < 60000:
        _, n, L = heapq.heappop(q)
        if cost(L) == 0:
            path = []
            while prev[L]:
                L, k = prev[L]
                path.append(k)
            for a in path[::-1]:
                yield a
            return
        for c in colors:
            for b in (0, 1):
                nxt = tuple(l + 2 * b - 1 if cc == c else l for l, cc in zip(L, cols))
                if min(nxt) < 1:
                    continue
                if nxt in prev:
                    continue
                h = cost(nxt)
                if h is None:
                    continue
                prev[nxt] = (L, keys[c][b])
                heapq.heappush(q, (n + 1 + 3 * h, n + 1, nxt))


def hinge(g, keys, targets, rocks, chains):
    turns = {
        int(g[y + h // 2, x + w // 2]): (x + w // 2, y + h // 2)
        for y, x, h, w, c, n in parts(g, [2])
        if h == w and w in (5, 7)
    }
    if len(chains) > 1:
        short = min(chains, key=lambda a: len(a[1]))
        start, links, _, _ = short
        for c, d, n in links:
            for j in range(n):
                rocks.add(start + j * d)
            start += n * d
        targets = targets - {start - d}
        for pivot in turns.keys() - keys.keys():
            cells = {
                j * 32 + i
                for j in range(15)
                for i in range(21)
                if g[1 + j * 3, 1 + i * 3] == pivot
            }
            if len(cells) < 2:
                continue
            base = next(p for p in cells if g[p // 32 * 3, p % 32 * 3 + 1] == 3)
            swept = set(range(base, base + len(cells)))
            parking = [start - d * (j + 1) for j in range(n)]
            retreat = max(
                (j + 1 for j, v in enumerate(parking) if v in swept), default=0
            )
            for _ in range(retreat):
                yield keys[c][0]
            for _ in range(2):
                yield turns[pivot]
            for _ in range(retreat):
                yield keys[c][1]
            rocks.update(base - 32 * j for j in range(len(cells)))
            rocks.update(parking)
        chains = [arm for arm in chains if arm != short]
    start, links, rigid, tip = chains[0]
    if not tip:
        return
    spin = {-32: -1, -1: 32, 32: 1, 1: -32}

    def estimate(state):
        p = start
        seen = set()
        for d, n in state:
            for _ in range(n):
                if p in seen or p in rocks or p < 0 or p >= 32 * 21 or p % 32 >= 21:
                    return None
                seen.add(p)
                p += d
        return min(
            abs((p - d) // 32 - q // 32) + abs((p - d) % 32 - q % 32) for q in targets
        )

    initial = tuple((d, n) for c, d, n in links)
    prev = {initial: None}
    q = [(0, 0, initial)]
    while q and len(prev) < 90000:
        _, n, L = heapq.heappop(q)
        if estimate(L) == 0:
            path = []
            while prev[L]:
                L, k = prev[L]
                path.append(k)
            for a in path[::-1]:
                yield a
            return
        for i, (c, _, _) in enumerate(links):
            d, l = L[i]
            opts = [
                (L[:i] + ((d, l + 2 * b - 1),) + L[i + 1 :], keys[c][b])
                for b in (0, 1)
                if b or l > 1
            ]
            if c in turns:
                rot = L
                for j in range(3):
                    rot = rot[:i] + tuple((spin[k], v) for k, v in rot[i:])
                    if not i or rot[i][0] != -rot[i - 1][0]:
                        opts.append((rot, turns[c]))
                        break
            for nxt, a in opts:
                if nxt in prev:
                    continue
                h = estimate(nxt)
                if h is None:
                    continue
                prev[nxt] = L, a
                heapq.heappush(q, (n + 1 + 2 * h, n + 1, nxt))


def rotor(g, keys, targets, rocks, chains):
    y, x, h, w, _, _ = next(t for t in parts(g, [2]) if t[2:4] == (7, 7))
    turn = (x + w // 2, y + h // 2)
    center = int(g[turn[1], turn[0]])
    arm = next(
        (j, i)
        for j in range(1, 20)
        for i in range(1, 20)
        if g[j * 3 + 1, i * 3 + 1] == center
        and g[j * 3, i * 3] == center
        and 3 in g[j * 3 - 2 : j * 3, i * 3 + 1]
    )
    j, i = arm
    hub = j * 32 + i
    spin = [1, -32, -1, 32]
    spokes = [
        int(g[j * 3 + 3 * dy, i * 3 + 1 + 3 * dx])
        for dx, dy in [(1, 0), (0, -1), (-1, 0), (0, 1)]
    ]
    keys = dict(sorted(keys.items()))
    active = next(p for p, ls, r, tip in chains if tip)
    target = next(iter(targets))
    lengths = {c: n for _, ls, _, _ in chains for c, d, n in ls}
    initial = (0,) + tuple(lengths.get(c, 1) for c in keys)

    def penalty(state):
        L = dict(zip(keys, state[1:]))
        seen = {hub}
        for idx, c in enumerate(spokes):
            d = spin[(idx + state[0]) % 4]
            for k in range(1, L[c] + 1):
                v = hub + d * k
                if v in rocks:
                    return None
                seen.add(v)
        for p, ls, rigid, tip in chains:
            for c, d, _ in ls:
                for _ in range(L[c]):
                    if p in rocks or p in seen or p < 0 or p >= 21 * 32 or p % 32 >= 21:
                        return None
                    seen.add(p)
                    p += d
            if tip:
                end = p - d
            for r in rigid:
                v = p + r
                if v in rocks or v in seen or v < 0 or v >= 21 * 32 or v % 32 >= 21:
                    return None
                seen.add(v)
        return (target - end) // 32 + 3 * sum(
            p in seen for p in range(end + 32, target + 1, 32)
        )

    q = [(0, 0, initial)]
    prev = {initial: None}
    while q and len(prev) < 150000:
        _, n, L = heapq.heappop(q)
        if penalty(L) == 0:
            path = []
            while prev[L]:
                L, k = prev[L]
                path.append(k)
            for a in path[::-1]:
                yield a
            return
        opts = [(((L[0] + 1) % 4,) + L[1:], turn)]
        for i, c in enumerate(keys, 1):
            for b in (0, 1):
                v = L[i] + 2 * b - 1
                if v >= 1:
                    opts.append((L[:i] + (v,) + L[i + 1 :], keys[c][b]))
        for st, a in opts:
            if st in prev:
                continue
            h = penalty(st)
            if h is None:
                continue
            prev[st] = L, a
            heapq.heappush(q, (n + 1 + 2 * h, n + 1, st))
