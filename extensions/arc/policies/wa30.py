import numpy as np
from heapq import heappush, heappop
from functools import lru_cache

D = (-16, 16, -1, 1)


def dist(x, y):
    return abs(x // 16 - y // 16) + abs(x % 16 - y % 16)


def route(g):
    if 15 in g and 12 in g and (g[:, 36] == 5).sum() > 20:
        yield from dispatch(g)
        return
    if 15 in g and 12 in g:
        yield from guards(g)
        return
    if 15 in g and g[0, 0] == 4:
        yield from intercept(g)
        return
    if 15 in g:
        yield from versus(g)
        return
    if 5 in g and g[0, 9 * 4] == 5:
        yield from traffic(g)
        return
    if 5 in g and 12 in g:
        yield from hub(g)
        return
    if len(np.where(g[::4, ::4] == 2)[0]) > 10:
        yield from transfer(g)
        return
    if 12 in g:
        yield from coop(g)
        return
    mid = g[1::4, 1::4].reshape(-1).tolist()
    face = g[::4, ::4].reshape(-1).tolist()
    if 14 not in mid:
        return
    p = mid.index(14)
    top, left = divmod(p, 16)
    c = g[top * 4 : top * 4 + 4, left * 4 : left * 4 + 4]
    d = next(
        (a for a, w in zip(D, (c[0], c[-1], c[:, 0], c[:, -1])) if (w == 0).all()), -16
    )
    tiles = tuple(i for i, m in enumerate(mid) if face[i] in (3, 4) and m == 9)
    goal = tuple(i for i, m in enumerate(mid) if m == 2)
    if len(goal) != len(tiles):
        return
    valid = {i for i, m in enumerate(mid) if m in (1, 2, 9, 14)}

    @lru_cache(None)
    def assign(t, g):
        if not t:
            return 0
        return min(
            dist(t[0], q) + assign(t[1:], g[:i] + g[i + 1 :]) for i, q in enumerate(g)
        )

    start = p, d, False, tiles
    costs = {start: 0}
    pr = {start: None}
    q = [(0, 0, start)]
    while q and len(pr) < 75000:
        _, n, state = heappop(q)
        if n != costs[state]:
            continue
        p, d, hold, B = state
        if B == goal and not hold:
            path = []
            while pr[state]:
                state, a = pr[state]
                path.append(a)
            for a in path[::-1]:
                yield a
            return

        def push(z, a):
            if costs.get(z, 10**6) <= n + 1:
                return
            x, f, h, T = z
            loss = assign(T, goal)
            approach = (
                0
                if h and x + f not in goal
                else min((dist(x, u) for u in T if u not in goal), default=0)
            )
            costs[z] = n + 1
            pr[z] = state, a
            heappush(q, (n + 1 + 3 * loss + 2 * approach + (0 if h else 1), n + 1, z))

        if p + d in B:
            push((p, d, not hold, B), 5)
        for a, t in enumerate(D, 1):
            x = p + t
            if dist(p, x) != 1:
                continue
            if not hold:
                push((x if x in valid and x not in B else p, t, False, B), a)
            else:
                R = set(B) - {p + d}
                v = x + d
                if x in valid - R and v in valid - R and dist(x, v) == 1:
                    push((x, d, True, tuple(sorted(R | {v}))), a)


def positions(g):
    c = g[1::4, 1::4].flatten().tolist()
    return (
        c.index(14),
        set(i for i, m in enumerate(c) if m == 9),
        set(i for i, m in enumerate(c) if m == 2),
        set(i for i, m in enumerate(c) if m == 12),
    )


def coop(g):
    from collections import deque

    p, B, goal, O = positions(g)
    d = -16
    held = False
    target = None
    for step in range(70):
        p, B, _, O = positions(g)
        if not B - goal:
            if held:
                g = yield 5
            else:
                g = yield 1
            continue
        if held and p + d not in B:
            held = False

        def plan():
            q = deque([(p, d, [])])
            visited = {(p, d)}
            R = B - {p + d} if held else B
            candidate = []
            avoid = set()
            for u in O:
                if B - goal:
                    avoid.add(min(B - goal, key=lambda b: (dist(u, b), b)))
            while q:
                x, f, seq = q.popleft()
                k = x + f
                if held and k in goal - R:
                    return seq + [5]
                if not held and k in B - goal:
                    cost = (
                        len(seq)
                        + min(dist(k, r) for r in goal - B)
                        + (30 if k in avoid else 0)
                    )
                    candidate.append((cost, seq + [5]))
                for a, t in enumerate(D, 1):
                    z = x + t
                    if z < 0 or z >= 240 or dist(x, z) != 1 or z in O:
                        continue
                    if held:
                        if (
                            z in R
                            or z + f in R | O
                            or not 0 <= z + f < 240
                            or dist(z, z + f) != 1
                        ):
                            continue
                        st = z, f
                    else:
                        st = (x if z in B else z, t)
                    if st not in visited:
                        visited.add(st)
                        q.append((*st, seq + [a]))
            if candidate:
                return min(candidate)[1]

        seq = plan()
        if not seq:
            return
        a = seq[0]
        if a == 5:
            held = not held
        elif not held:
            d = D[a - 1]
        g = yield a


def transfer(g):
    from collections import deque

    p, B, _, O = positions(g)
    wall = {i for i, c in enumerate(g[::4, ::4].reshape(-1)) if c == 2}
    x = max(range(16), key=lambda j: sum(u % 16 == j for u in wall))
    d = -16
    for _ in range(20):
        p, B, _, O = positions(g)
        want = [b for b in B if b % 16 < x]
        if not want:
            for _ in range(65):
                g = yield 3
            return

        def approach(b):
            dest = b - 1
            q = deque([(p, d, [])])
            seen = set()
            while q:
                i, f, seq = q.popleft()
                if i == dest and f == 1:
                    return seq
                if (i, f) in seen:
                    continue
                seen.add((i, f))
                for a, t in enumerate(D, 1):
                    j = i + t
                    if j < 0 or j >= 240 or j % 16 >= x or dist(i, j) != 1:
                        continue
                    q.append((j if j not in B else i, t, seq + [a]))

        options = []
        for b in want:
            seq = approach(b)
            if seq is None:
                continue
            if any(b + t in B for t in range(1, x - b % 16 + 1)):
                continue
            options.append((len(seq) + abs(b // 16 - 7), b, seq))
        if not options:
            return
        _, b, seq = min(options)
        for a in seq:
            g = yield a
        g = yield 5
        for _ in range(x - b % 16):
            g = yield 4
        d = 1
        g = yield 5


def hub(g):
    from collections import deque

    p, B, _, O = positions(g)
    wall = {i for i, c in enumerate(g[::4, ::4].reshape(-1)) if c == 2}
    region = {p}
    q = deque([p])
    while q:
        z = q.popleft()
        for t in D:
            u = z + t
            if u not in wall | region and 0 <= u < 256 and dist(z, u) == 1:
                region.add(u)
                q.append(u)
    delivered = {1: 0, -1: 0, 16: 0}
    d = -16
    while True:
        p, B, _, O = positions(g)
        todo = B & region
        if not todo:
            for _ in range(60):
                g = yield 1
            return
        paths = []
        q = deque([(p, d, 0, [])])
        seen = set()
        while q:
            z, h, k, path = q.popleft()
            if (z, h, k) in seen:
                continue
            seen.add((z, h, k))
            if k:
                if z + h in wall and delivered.get(h, 2) < 2:
                    paths.append(
                        (
                            len(path)
                            + 15 * (h == 16 and k // 16 < 8)
                            + 15 * (h != 16 and k // 16 >= 8)
                            + 9 * (h == 1 and k % 16 < 8)
                            + 9 * (h == -1 and k % 16 >= 8),
                            path + [5],
                            h,
                        )
                    )
            elif z + h in todo and delivered.get(h, 2) < 2:
                q.append((z, h, z + h, path + [5]))
            for a, t in enumerate(D, 1):
                u = z + t
                if u not in region and k:
                    continue
                if k:
                    if u in B - {k} or u + h in B - {k} or u + h not in wall | region:
                        continue
                    q.append((u, h, k, path + [a]))
                else:
                    q.append((u if u in region - todo else z, t, 0, path + [a]))
        if not paths:
            return
        _, seq, d = min(paths)
        delivered[d] += 1
        for a in seq:
            g = yield a


def traffic(g, depth=1, margin=1, centre=8, idle=1, targets=None):
    from collections import deque

    p, B, goal, O = positions(g)
    goal = {
        u
        for u in goal
        if 9 in g[4 * (u // 16) : 4 * (u // 16) + 4, 4 * (u % 16) : 4 * (u % 16) + 4]
    }
    if targets is not None:
        goal = targets
    walls = {i for i, c in enumerate(g[::4, ::4].reshape(-1)) if c == 5}
    d = -16
    held = False
    for step in range(185):
        p, B, _, O = positions(g)
        taken = {u for u in B if any(dist(o, u) == 1 for o in O)}

        def plan():
            q = deque([(p, d, p + d if held else 0, [])])
            seen = set()
            best = None
            while q:
                z, h, k, path = q.popleft()
                if (z, h, k) in seen:
                    continue
                seen.add((z, h, k))
                if k:
                    if z + h in goal and z + h not in B - {k}:
                        if depth == margin == 0:
                            return path + [5]
                        priority = (
                            len(path)
                            + depth * ((z + h) % 16)
                            + margin * abs((z + h) // 16 - centre)
                        )
                        if not best or priority < best[0]:
                            best = priority, path + [5]
                elif z + h in B - goal - taken and dist(z, z + h) == 1:
                    q.append((z, h, z + h, path + [5]))
                for a, t in enumerate(D, 1):
                    u = z + t
                    if not 0 <= u < 256 or dist(u, z) != 1 or u in walls | O:
                        continue
                    if k:
                        if (
                            u in B - {k}
                            or u + h in B - {k}
                            or u + h in walls | O
                            or not 0 <= u + h < 256
                            or dist(u, u + h) != 1
                        ):
                            continue
                        q.append((u, h, k, path + [a]))
                    else:
                        q.append((u if u not in B else z, t, 0, path + [a]))
            if best:
                return best[1]

        if not B - goal and not held:
            for _ in range(40):
                g = yield 1
            return
        path = plan()
        if path:
            a = path[0]
        elif held:
            a = 5
        else:
            a = idle
        if a == 5:
            held = not held
        elif not held:
            d = D[a - 1]
        g = yield a


def versus(g):
    from collections import deque

    for _ in range(50):
        m = g[1::4, 1::4].flatten().tolist()
        if 15 not in m and 11 not in m:
            break
        if 15 not in m:
            g = yield 3
            continue
        p = m.index(14)
        q = deque([(p, [])])
        seen = set()
        while q:
            x, path = q.popleft()
            if x in seen:
                continue
            seen.add(x)
            if m[x] == 15:
                break
            for a, t in enumerate(D, 1):
                j = x + t
                if 0 <= j < 256 and dist(x, j) == 1 and m[j] not in [9, 5]:
                    q.append((j, path + [a]))
        if not path:
            return
        g = yield path[0]
        if len(path) == 1:
            g = yield 5
    yield from traffic(g, 0, 0)


def intercept(g):
    p, B, _, O = positions(g)
    cells = g[1::4, 1::4].reshape(-1)
    stash = max(i % 16 for i, m in enumerate(cells) if m == 2)
    y = min(i // 16 for i, m in enumerate(cells) if m == 2 and i % 16 == stash)
    for _ in range(abs(y - p // 16)):
        g = yield (1 if y < p // 16 else 2)
    for _ in range(stash - 1 - p % 16):
        g = yield 4
    for _ in range(15):
        if 15 not in g:
            break
        g = yield 5
    yield from traffic(g, 0, 0)


def guards(g):
    cells = g[1::4, 1::4]
    p = positions(g)[0]
    rows = [y for y in range(16) if (cells[y] == 5).sum() > 10]
    if len(rows) != 2:
        return
    a, b = rows
    u, v = [next(x for x in range(16) if cells[y, x] != 5) for y in rows]
    for _ in range(u - p % 16):
        g = yield 4
    for _ in range(p // 16 - a):
        g = yield 1
    for _ in range(8):
        if 15 not in g[: 4 * a]:
            break
        g = yield 5
    # Go to the lower gate and intercept on the return lane.
    for _ in range(b - 1 - a):
        g = yield 2
    for _ in range(v - u):
        g = yield 4
    y = min(j for j in range(b + 1, 16) if 9 in cells[j])
    for _ in range(y - b + 1):
        g = yield 2
    for _ in range(8):
        p = positions(g)[0]
        if 15 not in g:
            break
        m = g[1::4, 1::4].reshape(-1)
        if m[p - 1] == 15:
            g = yield 5
        else:
            g = yield 3
    yield from traffic(g, -3, 0)


def dispatch(g):
    dest = {
        u
        for u in positions(g)[2]
        if 9 in g[4 * (u // 16) : 4 * (u // 16) + 4, 4 * (u % 16) : 4 * (u % 16) + 4]
    }
    from collections import deque

    cells = g[1::4, 1::4]
    blocked = {i for i, c in enumerate(cells.reshape(-1)) if c == 5}
    wall = {i for i, c in enumerate(g[::4, ::4].reshape(-1)) if c == 2}
    x = min(i % 16 for i in wall)
    goal = {
        i
        for i, c in enumerate(cells.reshape(-1))
        if c == 2 and i % 16 >= x and i not in wall
    }
    d = -16

    def path(targets, face=0):
        p, B, _, O = positions(g)
        q = deque([(p, d, 0, [])])
        seen = set()
        while q:
            z, h, k, seq = q.popleft()
            if (z, h, k) in seen:
                continue
            seen.add((z, h, k))
            if not face:
                if k and z + h in targets:
                    return seq + [5], h
                if (
                    not k
                    and z + h in B - goal - wall
                    and (z + h) % 16 >= x
                    and dist(z, z + h) == 1
                ):
                    q.append((z, h, z + h, seq + [5]))
            elif z in targets and h == face:
                return seq, h
            for a, t in enumerate(D, 1):
                u = z + t
                if not 0 <= u < 256 or dist(u, z) != 1:
                    continue
                if k:
                    if (
                        u in B - {k}
                        or u + h in B - {k}
                        or u in blocked | wall | O
                        or u + h in blocked | O
                        or dist(u, u + h) != 1
                    ):
                        continue
                    q.append((u, h, k, seq + [a]))
                else:
                    q.append(
                        (u if u not in B | wall | O | blocked else z, t, 0, seq + [a])
                    )

    for targets in (wall, wall, goal):
        result = path(targets)
        if not result:
            return
        seq, d = result
        for a in seq:
            g = yield a
    row = max(i // 16 for i in blocked if i // 16 < 11)
    gate = next(
        i
        for i in range(16 * row, 16 * row + 16)
        if i not in blocked and i - 1 in blocked and i + 1 in blocked
    )
    seq, d = path({gate - 14}, -1)
    for a in seq:
        g = yield a
    for _ in range(15):
        if 15 not in g:
            break
        g = yield 5
    yield from traffic(g, 0, 0, targets=dest)
